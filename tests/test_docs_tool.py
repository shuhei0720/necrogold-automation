"""tools/check_docs.py against a small throwaway repository."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'tools/check_docs.py'
RELEASE = 'https://github.com/shuhei0720/necrogold-automation/releases/download/test143-build5027/'


class DocsTool(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix='docs-tool-')
        self.root = Path(self.holder.name).resolve()
        self.addCleanup(self.holder.cleanup)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('AGENTS.md', 'Read [status](docs/status.md) and [context](docs/context.md).\n')
        self.write('docs/status.md', 'Current release: test143-build5027.\n')
        self.write('docs/context.md', 'See [the records](fix-records.md#section) and [README](../README.md).\n')
        self.write('README.md', '[IPA](%sLoopCtrl.ipa) [source](%ssource.zip) [web](https://example.invalid/x)\n'
                   % (RELEASE, RELEASE))
        self.write('docs/fix-records.md', '| ID | x |\n| --- | --- |\n| FR-001-A | a |\n| FR-002-B | b |\n')
        self.write('release/request.json', json.dumps({'test': 143, 'build': 5027, 'publish': True}))

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def check(self):
        subprocess.run(['git', 'add', '-A'], cwd=str(self.root), check=True)
        return subprocess.run([sys.executable, '-B', str(TOOL)], env=dict(os.environ, DOCS_ROOT=str(self.root)),
                              capture_output=True, text=True)

    def test_consistent_documents_pass(self):
        done = self.check()
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)

    def test_a_link_to_a_missing_file_is_reported_with_its_source(self):
        self.write('docs/plans/p.md', '[gone](../missing.md) [ok](../status.md) [anchor](#x) '
                   '[mail](mailto:a@example.invalid) ![image](missing.png)\n```\n[code](not-checked.md)\n```\n')
        done = self.check()
        self.assertEqual(1, done.returncode)
        self.assertIn('docs/plans/p.md: the link ../missing.md names no file', done.stdout)
        self.assertNotIn('not-checked.md', done.stdout)
        self.assertNotIn('missing.png', done.stdout)
        self.assertIn('1 problem(s)', done.stdout)

    def test_an_untracked_document_is_not_checked(self):
        self.write('scratch.md', '[gone](missing.md)\n')
        subprocess.run(['git', 'add', '-A'], cwd=str(self.root), check=True)
        subprocess.run(['git', 'rm', '-q', '--cached', 'scratch.md'], cwd=str(self.root), check=True)
        done = subprocess.run([sys.executable, '-B', str(TOOL)], env=dict(os.environ, DOCS_ROOT=str(self.root)),
                              capture_output=True, text=True)
        self.assertEqual(0, done.returncode, done.stdout)

    def test_the_first_reading_has_a_size_limit(self):
        self.write('docs/context.md', 'x' * (16 * 1024 - (self.root / 'AGENTS.md').stat().st_size
                                             - (self.root / 'docs/status.md').stat().st_size))
        self.assertEqual(0, self.check().returncode)
        self.write('docs/context.md', (self.root / 'docs/context.md').read_text() + 'x')
        done = self.check()
        self.assertEqual(1, done.returncode)
        self.assertIn('the first reading is 16385 bytes, over 16384', done.stdout)
        (self.root / 'docs/context.md').unlink()
        self.assertIn('the first reading is missing: docs/context.md', self.check().stdout)

    def test_the_first_documents_must_describe_the_release_that_is_asked_for(self):
        # A request that only builds and checks (a rehearsal) leaves the first documents on the
        # published release: its files do not exist yet.
        self.write('release/request.json', json.dumps({'test': 144, 'build': 5028, 'publish': False}))
        self.assertEqual(0, self.check().returncode, self.check().stdout)
        self.write('release/request.json', json.dumps({'test': 144, 'build': 5028, 'publish': True}))
        done = self.check()
        self.assertEqual(1, done.returncode)
        self.assertIn('README.md does not link https://github.com/shuhei0720/necrogold-automation/releases/'
                      'download/test144-build5028/LoopCtrl.ipa', done.stdout)
        self.assertIn('test144-build5028/source.zip', done.stdout)
        self.assertIn('docs/status.md does not name the declared release test144-build5028', done.stdout)

    def test_every_fix_record_is_in_exactly_one_family_once_the_index_exists(self):
        self.write('docs/fix-families.md', '## 拍\n- `FR-001-A` a\n\n## 未分類\n- `FR-002-B` b\n')
        self.assertEqual(0, self.check().returncode)
        self.write('docs/fix-records.md', (self.root / 'docs/fix-records.md').read_text() + '| FR-003-C | c |\n')
        done = self.check()
        self.assertEqual(1, done.returncode)
        self.assertIn('FR-003-C is in no family of docs/fix-families.md', done.stdout)
        self.write('docs/fix-families.md', '## 拍\n- `FR-001-A` a\n- `FR-003-C` c\n- `FR-001-A` again\n'
                   '## 未分類\n- `FR-002-B` b\n- `FR-009-Z` z\n')
        done = self.check()
        self.assertIn('FR-001-A is listed 2 times in docs/fix-families.md', done.stdout)
        self.assertIn('docs/fix-families.md lists FR-009-Z, which is not in docs/fix-records.md', done.stdout)


if __name__ == '__main__':
    unittest.main()
