"""The launch scripts compare the version that each module prints for --check
with a literal written in the shell.  If a module's version changes and the
shell is not updated, the device test refuses to start ("版が一致しません").
These tests run the real modules on the device interpreter's version (the
tests/ interpreter) and compare their output with every literal the scripts
hold, so the two cannot drift apart unnoticed.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# The shell runs `python3 -m <module> --check` and then compares the output
# with a quoted literal: `if [ "$var" != '<literal>' ]; then`.
CHECK = re.compile(r"(\w+)=\$\(python3 -m ([\w.]+) --check\)")
COMPARE = r'if \[ "\${0}" != \'([^\']*)\' \]'


def comparisons(path):
    """(module, literal) for each --check in the script, in order."""
    text = Path(path).read_text()
    found = []
    for match in CHECK.finditer(text):
        variable, module = match.groups()
        compare = re.compile(COMPARE.format(variable)).search(text, match.end())
        found.append((module, compare.group(1) if compare else None))
    return found


def printed(module):
    done = subprocess.run([sys.executable, '-m', module, '--check'], cwd=str(ROOT), capture_output=True, text=True)
    return done.returncode, done.stdout.rstrip('\n')


class EntryVersionTests(unittest.TestCase):
    def test_each_launch_script_compares_each_check_with_what_the_module_prints(self):
        expected = {'test_126.sh': ['necroprobe.test126'],
                    'test_126_retained.sh': ['necroprobe.log_retention', 'necroprobe.test126']}
        for script, modules in expected.items():
            rows = comparisons(ROOT / script)
            with self.subTest(script=script):
                self.assertEqual(modules, [module for module, _ in rows])
                for module, literal in rows:
                    self.assertIsNotNone(literal, '%s: no comparison after the --check of %s' % (script, module))
                    self.assertEqual((0, literal), printed(module), '%s: %s' % (script, module))

    def test_the_comparison_rule_reads_a_changed_literal(self):
        # The rule must see the literal itself, so that a stale one fails above.
        text = 'if ! v=$(python3 -m necroprobe.test126 --check); then\n  exit 1\nfi\n' \
               "if [ \"$v\" != 'old / 0' ]; then\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'entry.sh'
            path.write_text(text)
            self.assertEqual([('necroprobe.test126', 'old / 0')], comparisons(path))


if __name__ == '__main__':
    unittest.main()
