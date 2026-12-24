"""tools/regress.py started where SIGINT is ignored (a background shell job).

A module of a throwaway repository looks at the disposition it was given and
sends SIGINT to a child of its own, as the Ctrl-C tests of this repository do.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'tools/regress.py'

PROBE = '''
import os, signal, subprocess, sys, unittest
class T(unittest.TestCase):
    def test_the_disposition_is_the_default(self):
        self.assertIs(signal.default_int_handler, signal.getsignal(signal.SIGINT))
    def test_sigint_reaches_a_child(self):
        code = 'import os, signal, time; os.kill(os.getpid(), signal.SIGINT); time.sleep(0.2); print("survived")'
        done = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertNotIn('survived', done.stdout)
        self.assertIn('KeyboardInterrupt', done.stderr)
'''


class Sigint(unittest.TestCase):
    def test_a_run_started_with_sigint_ignored_gives_the_tests_the_default(self):
        with tempfile.TemporaryDirectory(prefix='regress-sigint-') as holder:
            root = Path(holder) / 'repo'
            (root / 'tests').mkdir(parents=True)
            (root / 'patches/loopctrl').mkdir(parents=True)
            (root / 'tests/test_probe.py').write_text(textwrap.dedent(PROBE))
            out = Path(holder) / 'out'
            done = subprocess.run(
                [sys.executable, '-B', str(TOOL), '--no-ccache', '--jobs', '1', '--results-only', '--out', str(out)],
                env=dict(os.environ, REGRESS_ROOT=str(root)), capture_output=True, text=True, cwd=str(root),
                preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_IGN), timeout=120)
            self.assertEqual(0, done.returncode, done.stdout + done.stderr)
            results = json.loads((out / 'results.json').read_text())['modules']['tests.test_probe']
            self.assertEqual('ran', results['run'])
            self.assertEqual({'tests.test_probe.T.test_sigint_reaches_a_child': 'ok',
                              'tests.test_probe.T.test_the_disposition_is_the_default': 'ok'},
                             {name: row['outcome'] for name, row in results['tests'].items()})


if __name__ == '__main__':
    unittest.main()
