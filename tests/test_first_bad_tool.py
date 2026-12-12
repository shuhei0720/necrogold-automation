"""tools/first_bad.py finds the commit at which a test stops passing, in a small repository."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'tools/first_bad.py'

TEST_FILE = '''import unittest
import lib

class Value(unittest.TestCase):
    def test_value(self):
        self.assertEqual(1, lib.VALUE)

    def test_broken(self):
        self.assertEqual(1, 2)
%s'''

LATE = '''
class Late(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert lib.COUNT == 3, 'three wanted'

    def test_present(self):
        pass
'''


class FirstBad(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.repo = Path(self.folder.name) / 'repo'
        (self.repo / 'tests').mkdir(parents=True)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(('GIT_', 'PYTHON'))}
        self.env.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid', GIT_COMMITTER_NAME='t',
                        GIT_COMMITTER_EMAIL='t@example.invalid', HOME=self.folder.name)
        self.git('init', '--quiet', '--initial-branch=main')
        self.commits = {}

    def tearDown(self):
        self.folder.cleanup()

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=str(self.repo), env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, name, files):
        for path, text in files.items():
            target = self.repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        self.git('add', '-A')
        self.git('commit', '--quiet', '-m', name)
        self.commits[name] = self.git('rev-parse', 'HEAD')

    def run_tool(self, *tests):
        out = Path(self.folder.name) / 'out.json'
        env = dict(self.env, REGRESS_ROOT=str(self.repo))
        done = subprocess.run([sys.executable, '-B', str(TOOL), *tests, '--jobs', '2', '--out', str(out),
                               '--python', sys.executable, '--tool-python', sys.executable],
                              cwd=str(self.repo), env=env, capture_output=True, text=True, timeout=300)
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        return json.loads(out.read_text()), done.stdout

    def history(self):
        self.commit('start', {'lib.py': 'VALUE = 1\nCOUNT = 3\n', 'tests/test_demo.py': TEST_FILE % ''})
        self.commit('unrelated', {'notes.txt': 'a\n',
                                  'tests/test_child.py': 'from test_demo import Value\n\n\nclass Child(Value):\n    pass\n'})
        self.commit('change', {'lib.py': 'VALUE = 2\nCOUNT = 3\n', 'docs/plans/change.md': '# plan\n'})
        self.commit('late class', {'tests/test_demo.py': TEST_FILE % LATE})
        self.commit('unrelated 2', {'notes.txt': 'b\n'})
        self.commit('count', {'lib.py': 'VALUE = 2\nCOUNT = 4\n'})
        self.commit('unrelated 3', {'notes.txt': 'c\n'})

    def test_the_commit_that_broke_a_test_is_found_with_its_plan(self):
        self.history()
        found, _ = self.run_tool('tests.test_demo.Value.test_value')
        row = found['tests.test_demo.Value.test_value']
        self.assertEqual((False, self.commits['change'], self.commits['unrelated']),
                         (row['never_passed'], row['first_bad'], row['last_good']))
        self.assertEqual(['docs/plans/change.md'], row['plans'])
        self.assertIn('change', row['subject'])

    def test_a_test_that_never_passed_is_named_so(self):
        self.history()
        found, text = self.run_tool('tests.test_demo.Value.test_broken')
        row = found['tests.test_demo.Value.test_broken']
        self.assertEqual((True, self.commits['start'], 'fail'), (row['never_passed'], row['start'], row['outcome']))
        self.assertIn('never passed here', text)

    def test_a_class_starts_where_it_was_written_and_its_set_up_counts(self):
        self.history()
        found, _ = self.run_tool('tests.test_demo.Late', 'tests.test_demo.Value.test_value')
        late = found['tests.test_demo.Late']
        self.assertEqual((False, self.commits['count'], self.commits['unrelated 2'], 'error'),
                         (late['never_passed'], late['first_bad'], late['last_good'], late['outcome']))
        self.assertEqual(self.commits['change'], found['tests.test_demo.Value.test_value']['first_bad'])

    def test_an_inherited_method_starts_where_its_file_was_added(self):
        self.history()
        found, _ = self.run_tool('tests.test_child.Child.test_value')
        row = found['tests.test_child.Child.test_value']
        self.assertEqual((False, self.commits['change'], self.commits['unrelated']),
                         (row['never_passed'], row['first_bad'], row['last_good']))

    def test_an_overlay_asks_which_commit_makes_todays_test_fail(self):
        self.history()
        # Today's copy of test_broken asks about COUNT, which the commit "count" changed.
        (self.repo / 'tests/test_demo.py').write_text(
            (TEST_FILE % LATE).replace('self.assertEqual(1, 2)', 'self.assertEqual(3, lib.COUNT)'))
        found, _ = self.run_tool('tests.test_demo.Value.test_broken')
        self.assertTrue(found['tests.test_demo.Value.test_broken']['never_passed'])
        found, _ = self.run_tool('tests.test_demo.Value.test_broken', '--overlay', 'tests/test_demo.py')
        row = found['tests.test_demo.Value.test_broken']
        self.assertEqual((False, self.commits['count'], self.commits['unrelated 2']),
                         (row['never_passed'], row['first_bad'], row['last_good']))

    def test_a_test_that_passes_at_the_bad_commit_is_named_so_and_blames_nothing(self):
        # Review of 2026-12-13: --bad was assumed to fail and was blamed even
        # when the test passed there (one test run alone, not its module).
        self.history()
        self.commit('restore', {'lib.py': 'VALUE = 1\nCOUNT = 4\n'})
        found, text = self.run_tool('tests.test_demo.Value.test_value')
        row = found['tests.test_demo.Value.test_value']
        self.assertEqual((None, True, False, 'ok'),
                         (row.get('first_bad'), row.get('passes_at_bad'), row['never_passed'], row['outcome']))
        self.assertIn('passes at the bad commit', text)

    def test_the_worktrees_are_removed(self):
        self.history()
        self.run_tool('tests.test_demo.Value.test_value')
        self.assertEqual(1, len(self.git('worktree', 'list').splitlines()))


if __name__ == '__main__':
    unittest.main()
