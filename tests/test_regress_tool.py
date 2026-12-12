"""tools/regress.py against a small throwaway repository.

The tool is the gate that says "nothing that passed before fails now", so its
own verdicts are pinned here: every kind of difference, the split run, the
isolation of modules from each other, and the rule that the baseline can only
be changed by an explicit update that keeps the reviewer's notes.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'tools/regress.py'

PASSING = '''
import unittest
class T(unittest.TestCase):
    def test_one(self): pass
    def test_two(self): pass
'''
MIXED = '''
import unittest
class T(unittest.TestCase):
    def test_good(self): pass
    def test_bad(self): self.assertEqual(1, 2)
    def test_parts(self):
        for value in (1, 2, 3):
            with self.subTest(value=value):
                self.assertNotEqual(value, 2)
'''


class RegressTool(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix='regress-tool-')
        self.root = Path(self.holder.name) / 'repo'
        (self.root / 'tests').mkdir(parents=True)
        (self.root / 'patches/loopctrl').mkdir(parents=True)
        self.write('tests/test_alpha.py', PASSING)
        self.write('tests/test_beta.py', MIXED)
        self.write('patches/loopctrl/test_gamma.py', PASSING)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                        'commit', '-q', '--allow-empty', '-m', 'start'], check=True)
        self.addCleanup(self.holder.cleanup)

    def write(self, name, text):
        (self.root / name).write_text(textwrap.dedent(text))

    def run_tool(self, *args, expect=None):
        env = dict(os.environ, REGRESS_ROOT=str(self.root))
        done = subprocess.run([sys.executable, '-B', str(TOOL), '--no-ccache', '--jobs', '2', *args],
                              env=env, capture_output=True, text=True, cwd=str(self.root))
        if expect is not None:
            self.assertEqual(expect, done.returncode, done.stdout + done.stderr)
        return done

    def baseline(self):
        return json.loads((self.root / 'tests/baseline.json').read_text())

    def record(self):
        self.run_tool('--update-baseline', expect=0)

    def test_first_run_lists_every_module_as_unlisted_and_fails(self):
        done = self.run_tool(expect=1)
        self.assertIn('UNLISTED (no baseline row): 3', done.stdout)
        self.assertFalse((self.root / 'tests/baseline.json').exists())

    def test_recorded_baseline_keeps_only_what_does_not_pass(self):
        self.record()
        rows = self.baseline()['modules']
        self.assertEqual({'tests.test_alpha', 'tests.test_beta', 'test_gamma'}, set(rows))
        self.assertEqual({'tests': 2, 'ids': rows['tests.test_alpha']['ids']}, rows['tests.test_alpha'])
        bad = rows['tests.test_beta']['not_passing']
        self.assertEqual({'tests.test_beta.T.test_bad', 'tests.test_beta.T.test_parts'}, set(bad))
        self.assertEqual(['(value=2)'], bad['tests.test_beta.T.test_parts']['subtests'])
        self.assertIn('no difference from the baseline', self.run_tool(expect=0).stdout)

    def test_a_test_that_stops_passing_is_new_and_fails(self):
        self.record()
        self.write('tests/test_alpha.py', PASSING.replace('def test_two(self): pass',
                                                          'def test_two(self): self.fail("x")'))
        done = self.run_tool(expect=1)
        self.assertIn('NEW (passing in the baseline): 1', done.stdout)
        self.assertIn('tests.test_alpha.T.test_two: fail', done.stdout)

    def test_one_more_failing_subtest_of_a_known_failure_is_new(self):
        self.record()
        self.write('tests/test_beta.py', MIXED.replace('self.assertNotEqual(value, 2)', 'self.assertEqual(value, 1)'))
        done = self.run_tool(expect=1)
        self.assertIn('more failing subTests: (value=3)', done.stdout)

    def test_a_failure_that_turns_into_an_error_is_new(self):
        self.record()
        self.write('tests/test_beta.py', MIXED.replace('self.assertEqual(1, 2)', 'raise RuntimeError("x")'))
        done = self.run_tool(expect=1)
        self.assertIn('tests.test_beta.T.test_bad: fail -> error', done.stdout)

    def test_a_skip_in_place_of_a_pass_is_new(self):
        self.record()
        self.write('tests/test_alpha.py', PASSING.replace('def test_two(self): pass',
                                                          'def test_two(self): self.skipTest("later")'))
        self.assertIn('tests.test_alpha.T.test_two: skip', self.run_tool(expect=1).stdout)

    def test_a_fix_passes_until_strict_and_must_be_recorded(self):
        self.record()
        self.write('tests/test_beta.py', MIXED.replace('self.assertEqual(1, 2)', 'pass'))
        done = self.run_tool(expect=0)
        self.assertIn('FIXED (not passing in the baseline): 1', done.stdout)
        self.assertIn('only improvements', done.stdout)
        self.run_tool('--strict', expect=1)

    def test_removed_renamed_and_added_tests_are_inventory(self):
        self.record()
        self.write('tests/test_alpha.py', PASSING.replace('test_two', 'test_renamed'))
        done = self.run_tool(expect=1)
        self.assertIn('INVENTORY (the set of tests changed): 1', done.stdout)
        self.write('tests/test_alpha.py', PASSING + '    def test_three(self): pass\n')
        self.assertIn('tests 2 -> 3', self.run_tool(expect=1).stdout)
        self.write('tests/test_beta.py', MIXED.replace('    def test_bad(self): self.assertEqual(1, 2)\n', ''))
        self.assertIn('gone: tests.test_beta.T.test_bad', self.run_tool(expect=1).stdout)

    def test_deleted_and_new_module_files_are_missing_and_unlisted(self):
        self.record()
        (self.root / 'tests/test_alpha.py').unlink()
        self.write('tests/test_delta.py', PASSING)
        done = self.run_tool(expect=1)
        self.assertIn('MISSING (in the baseline, no file): 1', done.stdout)
        self.assertIn('UNLISTED (no baseline row): 1', done.stdout)

    def test_a_module_that_cannot_be_imported_or_dies_is_a_run_state(self):
        self.record()
        self.write('tests/test_alpha.py', 'import nothing_like_this\n')
        done = self.run_tool(expect=1)
        self.assertIn('NEW (passing in the baseline): 1', done.stdout)
        self.assertIn('_FailedTest.test_alpha: error', done.stdout)
        self.write('tests/test_alpha.py', 'import os\nos._exit(7)\n')
        self.assertIn('run: ran -> crash(7)', self.run_tool(expect=1).stdout)
        self.record()
        self.assertEqual('crash(7)', self.baseline()['modules']['tests.test_alpha']['run'])
        self.write('tests/test_alpha.py', PASSING)
        self.assertIn('run: crash(7) -> ran', self.run_tool('--strict', expect=1).stdout)

    def test_update_keeps_kind_and_note_and_touches_only_the_modules_that_ran(self):
        self.record()
        data = self.baseline()
        data['modules']['tests.test_beta'].update(kind='frozen', note='pins TEST001')
        data['kinds'] = {'frozen': 'pins a past state'}
        before_gamma = dict(data['modules']['test_gamma'])
        (self.root / 'tests/baseline.json').write_text(json.dumps(data))
        self.write('tests/test_beta.py', MIXED.replace('self.assertEqual(1, 2)', 'pass'))
        self.write('patches/loopctrl/test_gamma.py', PASSING + '    def test_three(self): pass\n')
        self.run_tool('tests.test_beta', '--update-baseline', expect=0)
        after = self.baseline()
        self.assertEqual(('frozen', 'pins TEST001'), (after['modules']['tests.test_beta']['kind'],
                                                       after['modules']['tests.test_beta']['note']))
        self.assertNotIn('tests.test_beta.T.test_bad', after['modules']['tests.test_beta']['not_passing'])
        self.assertEqual({'frozen': 'pins a past state'}, after['kinds'])
        self.assertEqual(before_gamma, after['modules']['test_gamma'])

    def test_split_runs_cover_every_module_once_and_compare_like_one_run(self):
        self.record()
        self.write('tests/test_alpha.py', PASSING.replace('def test_two(self): pass',
                                                          'def test_two(self): self.fail("x")'))
        parts = []
        seen = []
        for index in (1, 2):
            out = Path(self.holder.name) / ('part%d' % index)
            self.run_tool('--shard', '%d/2' % index, '--results-only', '--out', str(out), expect=0)
            seen += list(json.loads((out / 'results.json').read_text())['modules'])
            parts.append(str(out))
        self.assertEqual(sorted(['tests.test_alpha', 'tests.test_beta', 'test_gamma']), sorted(seen))
        done = self.run_tool('--compare', *parts, '--strict', expect=1)
        self.assertIn('tests.test_alpha.T.test_two: fail', done.stdout)
        self.assertNotIn('NOT RUN', done.stdout)

    def test_a_lost_part_of_a_split_run_fails_the_comparison(self):
        self.record()
        out = Path(self.holder.name) / 'part1'
        self.run_tool('--shard', '1/2', '--results-only', '--out', str(out), expect=0)
        done = self.run_tool('--compare', str(out), expect=1)
        self.assertIn('NOT RUN (a module file without a result)', done.stdout)
        twice = self.run_tool('--compare', str(out), str(out))
        self.assertNotEqual(0, twice.returncode)
        self.assertIn('more than one result set', twice.stdout + twice.stderr)

    def test_results_only_never_compares_and_cannot_update(self):
        out = Path(self.holder.name) / 'only'
        done = self.run_tool('--results-only', '--out', str(out), expect=0)
        self.assertNotIn('UNLISTED', done.stdout)
        self.assertNotEqual(0, self.run_tool('--results-only', '--out', str(out), '--update-baseline').returncode)

    def test_each_module_has_its_own_home_and_fixture_overrides_are_removed(self):
        probe = '''
        import os, unittest
        from pathlib import Path
        class T(unittest.TestCase):
            def test_home_is_empty_and_private(self):
                mark = Path.home() / 'mark'
                self.assertFalse(mark.exists())
                mark.write_text(__name__)
                self.assertEqual([mark], list(Path.home().iterdir()))
            def test_overrides_are_gone(self):
                self.assertNotIn('NG2_TEST_FIXTURE', os.environ)
                self.assertNotIn('NECRO143_PATH', os.environ)
        '''
        self.write('tests/test_alpha.py', probe)
        self.write('tests/test_beta.py', probe)
        os.environ['NG2_TEST_FIXTURE'] = 'x'
        os.environ['NECRO143_PATH'] = 'x'
        self.addCleanup(os.environ.pop, 'NG2_TEST_FIXTURE', None)
        self.addCleanup(os.environ.pop, 'NECRO143_PATH', None)
        out = Path(self.holder.name) / 'homes'
        self.run_tool('--results-only', '--out', str(out), expect=0)
        results = json.loads((out / 'results.json').read_text())['modules']
        for module in ('tests.test_alpha', 'tests.test_beta'):
            self.assertEqual({'ok'}, {row['outcome'] for row in results[module]['tests'].values()}, module)
        self.assertEqual([], list((out / 'home').iterdir()))

    def test_each_module_has_its_own_temporary_directory(self):
        probe = '''
        import tempfile, unittest
        from pathlib import Path
        class T(unittest.TestCase):
            def test_fixed_name_in_the_temporary_directory(self):
                shared = Path(tempfile.gettempdir()) / 'evidence'
                self.assertFalse(shared.exists())
                shared.mkdir()
                (shared / 'kept.txt').write_text(__name__)
                self.assertEqual(__name__, Path(tempfile.gettempdir()).name)
        '''
        self.write('tests/test_alpha.py', probe)
        self.write('tests/test_beta.py', probe)
        out = Path(self.holder.name) / 'temporary'
        self.run_tool('--results-only', '--out', str(out), expect=0)
        results = json.loads((out / 'results.json').read_text())['modules']
        for module in ('tests.test_alpha', 'tests.test_beta'):
            self.assertEqual({'ok'}, {row['outcome'] for row in results[module]['tests'].values()}, module)
        self.assertEqual([], list((out / 'tmp').iterdir()))

    def flaky_module(self):
        # Fails in the first process that runs it and passes in every later one.
        return '''
        import unittest
        from pathlib import Path
        MARK = Path(%r)
        class T(unittest.TestCase):
            def test_one(self): pass
            def test_busy(self):
                first = not MARK.exists()
                MARK.write_text('ran')
                self.assertFalse(first, 'the machine was busy')
        ''' % str(Path(self.holder.name) / 'ran-once')

    def test_a_test_that_passes_alone_is_flaky_and_one_that_fails_again_is_new(self):
        self.record()
        self.write('tests/test_alpha.py', self.flaky_module().replace('def test_busy', 'def test_two'))
        out = Path(self.holder.name) / 'flaky'
        done = self.run_tool('--out', str(out), expect=0)
        self.assertIn('FLAKY (not passing while the machine was busy, passing alone): 1', done.stdout)
        self.assertIn('tests.test_alpha  tests.test_alpha.T.test_two: fail', done.stdout)
        self.assertNotIn('NEW (', done.stdout)
        self.assertIn('the machine was busy', (out / 'first-run.tests.test_alpha.failures.txt').read_text())
        self.assertEqual({'tests.test_alpha': ['tests.test_alpha.T.test_two: fail']},
                         json.loads((out / 'results.json').read_text())['flaky'])
        # The same module without the second chance.
        (Path(self.holder.name) / 'ran-once').unlink()
        done = self.run_tool('--no-retry', expect=1)
        self.assertIn('NEW (passing in the baseline): 1', done.stdout)
        # A test that fails alone as well stays NEW, and the retry does not hide it.
        self.write('tests/test_alpha.py', PASSING.replace('def test_two(self): pass', 'def test_two(self): self.fail()'))
        done = self.run_tool(expect=1)
        self.assertIn('NEW (passing in the baseline): 1', done.stdout)
        self.assertNotIn('FLAKY', done.stdout)

    def test_the_traceback_of_a_new_failure_is_printed_also_for_a_split_run(self):
        self.record()
        self.write('tests/test_alpha.py', PASSING.replace(
            'def test_two(self): pass', 'def test_two(self): self.assertEqual("left", "right")'))
        self.write('patches/loopctrl/test_gamma.py', 'import os\nprint("last words", flush=True)\nos._exit(9)\n')
        done = self.run_tool(expect=1)
        self.assertIn("AssertionError: 'left' != 'right'", done.stdout)
        self.assertIn('last words', done.stdout)
        self.assertNotIn('1 != 2', done.stdout)  # test_beta fails as recorded: not shown
        parts = []
        for index in (1, 2):
            parts.append(str(Path(self.holder.name) / ('trace%d' % index)))
            self.run_tool('--shard', '%d/2' % index, '--results-only', '--out', parts[-1], expect=0)
        done = self.run_tool('--compare', *parts, expect=1)
        self.assertIn("AssertionError: 'left' != 'right'", done.stdout)
        self.assertIn('last words', done.stdout)

    def test_a_flaky_failure_is_not_recorded_and_is_carried_through_a_split_run(self):
        self.write('tests/test_alpha.py', self.flaky_module())
        self.record()  # no row yet: the first, busy result must not become the baseline
        self.assertNotIn('not_passing', self.baseline()['modules']['tests.test_alpha'])
        (Path(self.holder.name) / 'ran-once').unlink()
        parts = []
        for index in (1, 2):
            parts.append(str(Path(self.holder.name) / ('part%d' % index)))
            self.run_tool('--shard', '%d/2' % index, '--results-only', '--out', parts[-1], expect=0)
        done = self.run_tool('--compare', *parts, '--strict', expect=0)
        self.assertIn('FLAKY (not passing while the machine was busy, passing alone): 1', done.stdout)
        self.assertIn('no difference from the baseline', done.stdout)


if __name__ == '__main__':
    unittest.main()
