"""The checker of the Mac side cannot report a success or a noticed fault that was not there."""
import contextlib
import io
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import check_ngg2 as checker

HERE = Path(__file__).resolve().parent


def ended(code=0, out='', err=''):
    return subprocess.CompletedProcess(['tests'], code, out, err)


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tests = checker.runtime_tests()
        cls.names = checker.runtime_case_names(cls.tests)

    def test_every_fault_changes_the_present_source_and_names_a_case_and_a_line_of_it(self):
        sources = {name: (HERE / 'ngg2' / name).read_text() for name in (checker.R, checker.C)}
        # A part of a line that is put in while the case runs stands for anything.
        lines = [re.compile('.*'.join(re.escape(part) for part in re.split(r'\\\([^()]*(?:\([^()]*\)[^()]*)*\)', text)) + '.*')
                 for text in re.findall(r'"([a-zA-Z]\w{8,}(?:[^"\n]*))"', self.tests)]
        for name, (file, _, _, case, expected) in checker.FAULTS.items():
            with self.subTest(name):
                self.assertNotEqual(sources[file], checker.broken_source(name, sources)[1])
                self.assertIn(case, self.names)
                self.assertTrue(any(line.fullmatch(expected) for line in lines), 'no case says ' + expected)

    def test_a_fault_whose_text_is_gone_is_an_error(self):
        with self.assertRaisesRegex(SystemExit, 'found 0 time'):
            checker.replaced('source', 'gone', 'new', 'name')
        with self.assertRaisesRegex(SystemExit, 'changes nothing'), patch.dict(checker.FAULTS, {'none': (checker.R, 'a', 'a', '', '')}):
            checker.broken_source('none', {checker.R: 'a'})

    def test_a_case_without_a_literal_name_is_an_error(self):
        for source in ('', 'if runsCase(chosen) {', 'if runsCase("one") {}\nif runsCase(other) {}'):
            with self.subTest(source), self.assertRaises(SystemExit):
                checker.runtime_case_names(source)

    def test_every_case_that_stages_a_step_also_runs_with_a_slow_main_thread(self):
        slow = checker.slow_host_cases(self.tests)
        self.assertGreater(len(slow), 10)
        self.assertLess(set(slow), set(self.names))
        self.assertEqual(('direct', 'helped'), checker.slow_host_cases(
            'func help() {\n    admitFirstFixtureMove(id)\n}\nif runsCase("direct") {\nadmitFirstFixtureMove(id)\n}\n'
            'if runsCase("other") {\nplay()\n}\nif runsCase("helped") {\nhelp()\n}\n'))


class VerdictTests(unittest.TestCase):
    def test_a_success_is_exit_zero_with_its_last_line_and_nothing_on_the_error_stream(self):
        self.assertEqual('PASS all', checker.green(ended(out='PASS all\n'), 'part', 'PASS'))
        for done in (ended(1, 'PASS all\n'), ended(0, ''), ended(0, 'all\n'), ended(0, 'PASS all\n', 'warning')):
            with self.subTest(done), self.assertRaises(SystemExit):
                checker.green(done, 'part', 'PASS')

    def test_a_noticed_fault_is_exit_one_at_exactly_its_line(self):
        self.assertEqual('FAIL line', checker.red(ended(1, 'FAIL line\n'), 'fault', 'line'))
        for done in (ended(0, 'PASS\n'), ended(1, 'FAIL other\n'), ended(1, 'FAIL line\n', 'crash'), ended(-6, 'FAIL line\n')):
            with self.subTest(done), self.assertRaises(SystemExit):
                checker.red(done, 'fault', 'line')

    def test_a_source_that_does_not_compile_is_no_noticed_fault(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(checker.subprocess, 'run', return_value=ended(1, '', 'error: x')):
            with self.assertRaisesRegex(SystemExit, 'does not compile'):
                checker.build(['swiftc'], Path(folder), 'fault')


class RuntimeTests(unittest.TestCase):
    """The run of the cases and of the broken builds, with made-up programs."""
    FAULT = {'one': (checker.R, 'good', 'bad', 'first', 'the_line')}

    def judge(self, answers, faults=('one',)):
        """What the checker says when the programs end with ``answers``, in turn, by case or fault."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, text in ((checker.R, 'good'), (checker.C, 'c'), ('NG2Perception.c', '')):
                (root / 'LoopCtrlUITests').mkdir(exist_ok=True)
                (root / 'LoopCtrlUITests' / name).write_text(text)
            taken = {key: list(value) for key, value in answers.items()}

            def program(command, output, label, timeout=300):
                key = 'fault' if label.startswith('fault-') else label
                done = taken[key].pop(0)
                if isinstance(done, Exception):
                    raise done
                return done
            said = io.StringIO()
            with patch.multiple(checker, build=lambda *_: None, native_objects=lambda *_: {}, rpc_types=lambda _: '', perception_masks=lambda _: '',
                                runtime_tests=lambda: 'if runsCase("first") {}', run=program), \
                    patch.object(checker.drawn_shop, 'generate'), patch.dict(checker.FAULTS, self.FAULT), contextlib.redirect_stdout(said):
                try:
                    result = checker.runtime(root, root / 'out', None, list(faults))
                except SystemExit as error:
                    return str(error), said.getvalue()
            self.assertFalse(any(taken.values()), 'every answer is used')
            return result, said.getvalue()

    GOOD = ended(0, 'x\n' + checker.RUNTIME_PASS + '\n')
    OTHER, LINE = ended(1, 'FAIL other\n'), ended(1, 'FAIL the_line\n')

    def test_the_product_passes_and_the_fault_is_noticed(self):
        result, _ = self.judge({'case-first': [self.GOOD], 'fault': [self.LINE]})
        self.assertEqual({'cases': ['first'], 'faults': {'one': 'the_line'}}, result)

    def test_the_product_gets_no_second_attempt(self):
        for done in (self.OTHER, ended(0, 'PASS\n'), ended(0, checker.RUNTIME_PASS + '\n', 'race'), subprocess.TimeoutExpired('tests', 1)):
            with self.subTest(done):
                self.assertIn('1 failed: first', self.judge({'case-first': [done], 'fault': [self.LINE]})[0])

    def test_a_broken_build_that_stops_elsewhere_is_run_again_and_every_stop_is_printed(self):
        result, said = self.judge({'case-first': [self.GOOD], 'fault': [self.OTHER, self.OTHER, self.LINE]})
        self.assertEqual({'one': 'the_line'}, result['faults'])
        self.assertEqual(2, said.count('OFF-TARGET one'))
        self.assertIn('fault one', self.judge({'case-first': [self.GOOD], 'fault': [self.OTHER] * 3})[0])

    def test_a_broken_build_that_passes_crashes_or_hangs_is_not_noticed_and_not_run_again(self):
        for done in (self.GOOD, ended(-6, 'FAIL the_line\n'), ended(1, 'FAIL the_line\n', 'crash'), subprocess.TimeoutExpired('tests', 1)):
            with self.subTest(done):
                self.assertIn('fault one', self.judge({'case-first': [self.GOOD], 'fault': [done]})[0])


if __name__ == '__main__':
    unittest.main()
