"""tools/release.py: the declaration, the source checks and the publication.

Everything runs against a throwaway Git repository (RELEASE_ROOT) and a fake
GitHub, so the real repository, its tags and its Releases are never touched.
"""
import base64
import hashlib
import importlib.util
import json
import re
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

TOOL = Path(__file__).resolve().parents[1] / 'tools/release.py'
OLD = 'test142-build5025'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class Repository(unittest.TestCase):
    """A small repository with one published release and one change after it."""

    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix='release-tool-')
        self.root = Path(self.holder.name).resolve() / 'repo'
        self.root.mkdir()
        self.addCleanup(self.holder.cleanup)
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'test')
        self.write('necroprobe/client.py', 'VALUE = 1\n')
        self.write('patches/loopctrl/apply.py', 'pass\n')
        self.write('patches/loopctrl/test_apply.py', 'pass\n')
        self.write('run.sh', 'echo run\n')
        self.write('docs/note.md', 'note\n')
        self.write('tests/test_client.py', 'pass\n')
        self.write('tools/tool.py', 'pass\n')
        # The first documents of the release the tests declare (approve reads them).
        self.write('README.md', 'readme\n' + ''.join(
            'https://github.com/shuhei0720/necrogold-automation/releases/download/test143-build5026/%s\n' % name
            for name in ('LoopCtrl.ipa', 'source.zip')))
        self.write('docs/status.md', 'test143-build5026\n')
        self.old = self.commit('release 142')
        self.git('tag', OLD)
        self.write('necroprobe/client.py', 'VALUE = 2\n')
        self.commit('change the client')
        spec = importlib.util.spec_from_file_location('release_tool_under_test', str(TOOL))
        self.tool = importlib.util.module_from_spec(spec)
        previous = os.environ.get('RELEASE_ROOT')
        os.environ['RELEASE_ROOT'] = str(self.root)
        self.addCleanup(lambda: os.environ.pop('RELEASE_ROOT', None) if previous is None
                        else os.environ.__setitem__('RELEASE_ROOT', previous))
        spec.loader.exec_module(self.tool)

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=str(self.root), check=True, capture_output=True,
                              text=True).stdout.strip()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def run_tool(self, *args, env=None):
        base = {key: value for key, value in os.environ.items()
                if not key.startswith(('GITHUB_', 'NG2_TEST', 'NECRO'))}
        base['RELEASE_ROOT'] = str(self.root)
        base.update(env or {})
        return subprocess.run([sys.executable, '-B', str(TOOL), *args], cwd=str(self.root), env=base,
                              capture_output=True, text=True)

    def declare(self, *extra):
        done = self.run_tool('prepare', '--test', '143', '--previous-tag', OLD, *extra)
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.write('release/notes/test143.md', 'TEST143\n')
        return self.commit('declare 143'), done

    def request(self):
        return json.loads((self.root / 'release/request.json').read_text())


class Declaration(Repository):
    def test_prepare_declares_the_next_build_and_lists_what_changed(self):
        head, done = self.declare()
        request = self.request()
        self.assertEqual({'schema': 'necrogold-release-request-v1', 'test': 143, 'build': 5026,
                          'previous': {'tag': OLD, 'commit': self.old},
                          'product': request['product'], 'notes': 'release/notes/test143.md',
                          'publish': False}, request)
        self.assertEqual('false', self.run_tool('field', 'publish').stdout.strip())
        self.assertIn('1 product file(s) differ from ' + OLD, done.stdout)
        self.assertIn('M necroprobe/client.py', done.stdout)
        checked = self.run_tool('check', '--release')
        self.assertEqual(0, checked.returncode, checked.stderr)
        self.assertEqual('test143-build5026', self.run_tool('field', 'tag').stdout.strip())
        self.assertEqual('5026', self.run_tool('field', 'build').stdout.strip())

    def test_a_repository_without_a_request_passes_the_everyday_check_only(self):
        # Before the first release under this flow CI must not be red; a release without a request is refused.
        everyday = self.run_tool('check')
        self.assertEqual(0, everyday.returncode, everyday.stderr)
        self.assertIn('no release is declared in this repository yet', everyday.stdout)
        release = self.run_tool('check', '--release')
        self.assertEqual(1, release.returncode)
        self.assertIn('release/request.json does not exist', release.stderr)
        self.assertEqual(1, self.run_tool('field', 'tag').returncode)
        # a request that exists but cannot be read is never treated as absent
        self.write('release/request.json', '{broken')
        broken = self.run_tool('check')
        self.assertEqual(1, broken.returncode)
        self.assertIn('is not JSON', broken.stderr)

    def test_an_explicit_build_number_is_kept(self):
        self.declare('--build', '5027')
        self.assertEqual(5027, self.request()['build'])

    def test_documents_tests_and_tools_do_not_change_the_product(self):
        self.declare()
        for name in ('docs/note.md', 'tests/test_client.py', 'tools/tool.py', 'README.md',
                     'patches/loopctrl/test_apply.py', 'release/notes/test143.md'):
            self.write(name, 'changed\n')
        self.write('docs/new.md', 'new\n')
        self.commit('documents only')
        self.assertEqual(0, self.run_tool('check', '--release').returncode)

    def test_a_product_change_after_the_declaration_stops_the_release_only(self):
        for name, change in (('necroprobe/client.py', 'VALUE = 3\n'), ('patches/loopctrl/apply.py', 'pass  \n'),
                             ('run.sh', 'echo ran\n'), ('new_top_level.txt', 'x\n'),
                             ('.github/workflows/release.yml', 'on: push\n')):
            with self.subTest(name=name):
                self.declare()
                self.write(name, change)
                self.commit('late change')
                done = self.run_tool('check', '--release')
                self.assertEqual(1, done.returncode)
                self.assertIn('product files differ from the declaration', done.stderr)
                self.assertEqual(0, self.run_tool('check').returncode)  # development after a release goes on
                self.git('reset', '-q', '--hard', self.old)
                self.write('necroprobe/client.py', 'VALUE = 2\n')
                self.commit('change the client')

    def test_a_file_mode_change_is_a_product_change(self):
        self.declare()
        (self.root / 'run.sh').chmod(0o755)
        self.commit('make it executable')
        self.assertEqual(1, self.run_tool('check', '--release').returncode)

    def test_prepare_refuses_uncommitted_product_files_but_not_documents(self):
        self.write('docs/note.md', 'draft\n')
        self.assertEqual(0, self.run_tool('prepare', '--test', '143', '--previous-tag', OLD).returncode)
        self.write('necroprobe/extra.py', 'pass\n')
        done = self.run_tool('prepare', '--test', '143', '--previous-tag', OLD)
        self.assertEqual(1, done.returncode)
        self.assertIn('commit the product changes first', done.stderr)

    def test_prepare_refuses_a_native_source_that_differs_from_its_seal(self):
        # The macOS build refuses a native source whose bytes differ from the
        # seal in the manifest (asset_hash_mismatch).  TEST159, TEST161 and
        # TEST162 each found that only in the rehearsal.
        names = ('patches/loopctrl/ngg2/NG2Controller.c', 'tools/ring_native/ring.h')
        seal = [hashlib.sha256(self.write(name, 'int a;\n').read_bytes()).hexdigest() for name in names]
        self.write('patches/loopctrl/ngg2-manifest.json', json.dumps({'additions': {
            'LoopCtrlUITests/NG2Controller.c': {'source': 'NG2Controller.c', 'sha256': seal[0]},
            'LoopCtrlUITests/NG2RingKernel/ring.h': {'source': 'ring.h', 'source_root': 'ring_native',
                                                     'sha256': seal[1]}}}))
        sealed = self.commit('sealed sources')
        self.assertEqual(0, self.run_tool('prepare', '--test', '143', '--previous-tag', OLD).returncode)
        for name in names:
            for change in ('edited', 'removed'):
                with self.subTest(name=name, change=change):
                    self.git('reset', '-q', '--hard', sealed)
                    if change == 'edited':
                        self.write(name, 'int b;\n')
                    else:
                        (self.root / name).unlink()
                    self.commit(change)
                    done = self.run_tool('prepare', '--test', '143', '--previous-tag', OLD)
                    self.assertEqual(1, done.returncode, done.stdout)
                    self.assertIn('differs from its seal', done.stderr)
                    self.assertIn(name, done.stderr)

    def test_the_declared_release_becomes_the_previous_one_only_once_it_is_tagged(self):
        head, _ = self.declare()
        self.write('necroprobe/client.py', 'VALUE = 4\n')
        self.commit('next change')
        self.assertEqual(0, self.run_tool('prepare', '--test', '144').returncode)
        self.assertEqual({'tag': OLD, 'commit': self.old}, self.request()['previous'])  # 5026 was never published
        self.assertEqual(5027, self.request()['build'])  # and its number is not used again
        self.git('checkout', '-q', '--', 'release/request.json')
        self.git('tag', 'test143-build5026', head)
        self.assertEqual(0, self.run_tool('prepare', '--test', '144').returncode)
        self.assertEqual({'tag': 'test143-build5026', 'commit': head}, self.request()['previous'])
        self.assertEqual(5027, self.request()['build'])

    def test_publication_is_not_asked_for_until_the_first_documents_name_the_release(self):
        # 2026-12-13: an approve commit whose docs/status.md did not name the
        # release reached main and failed the document check there.  approve
        # refuses it before anything is written.
        self.declare()
        declared = self.request()
        links = (self.root / 'README.md').read_text()
        named = (self.root / 'docs/status.md').read_text()
        for name, text, word in (('docs/status.md', 'the release before this one\n', 'docs/status.md does not name'),
                                 ('README.md', 'no links\n', 'README.md does not link')):
            with self.subTest(name=name):
                self.write(name, text)
                refused = self.run_tool('approve')
                self.assertEqual(1, refused.returncode, refused.stdout)
                self.assertIn(word, refused.stderr)
                self.assertIn('test143-build5026', refused.stderr)
                self.assertEqual(declared, self.request())
                self.write('README.md', links)
                self.write('docs/status.md', named)
        self.assertEqual(0, self.run_tool('approve').returncode)
        self.assertEqual(dict(declared, publish=True), self.request())

    def test_publication_is_asked_for_in_its_own_step_and_only_for_the_declared_product(self):
        self.declare()
        declared = self.request()
        asked = self.run_tool('approve')
        self.assertEqual(0, asked.returncode, asked.stderr)
        self.assertEqual(dict(declared, publish=True), self.request())
        self.assertEqual('true', self.run_tool('field', 'publish').stdout.strip())
        self.commit('ask for publication')
        self.assertEqual(0, self.run_tool('check', '--release').returncode)
        self.assertEqual(0, self.run_tool('approve').returncode)  # asked already: nothing to change
        self.assertEqual(dict(declared, publish=True), self.request())
        # A product change after the declaration cannot be published under it,
        # and the new declaration does not ask for publication.
        self.write('necroprobe/client.py', 'VALUE = 3\n')
        self.commit('change the client again')
        (self.root / 'release/request.json').write_text(json.dumps(declared))
        refused = self.run_tool('approve')
        self.assertEqual(1, refused.returncode)
        self.assertIn('product files differ', refused.stderr)
        self.assertEqual(declared, self.request())
        self.declare()
        self.assertIs(False, self.request()['publish'])

    def test_the_form_of_the_request_is_closed(self):
        self.declare()
        good = self.request()
        cases = {
            'an extra key': dict(good, extra=1),
            'a missing key': {key: value for key, value in good.items() if key != 'notes'},
            'another schema': dict(good, schema='other'),
            'a build that is not greater': dict(good, build=5025),
            'a lower test': dict(good, test=141, notes='release/notes/test141.md'),
            'a boolean build': dict(good, build=True),
            'a text build': dict(good, build='5026'),
            'notes of another test': dict(good, notes='release/notes/test142.md'),
            'a short product': dict(good, product='abc'),
            'a short commit': dict(good, previous={'tag': OLD, 'commit': self.old[:12]}),
            'a free-form tag': dict(good, previous={'tag': 'v1.0', 'commit': self.old}),
            'an extra previous key': dict(good, previous={'tag': OLD, 'commit': self.old, 'x': 1}),
            'a publish that is text': dict(good, publish='true'),
            'a publish that is a number': dict(good, publish=1),
            'no publish': {key: value for key, value in good.items() if key != 'publish'},
        }
        for name, request in cases.items():
            with self.subTest(name=name):
                (self.root / 'release/request.json').write_text(json.dumps(request))
                done = self.run_tool('check')
                self.assertEqual(1, done.returncode, name)
                self.assertTrue(done.stderr.startswith('refused: '), done.stderr)
        (self.root / 'release/request.json').write_text('{not json')
        self.assertEqual(1, self.run_tool('check').returncode)
        (self.root / 'release/request.json').unlink()
        removed = self.run_tool('check')  # declared once: its removal is not "no release yet"
        self.assertEqual(1, removed.returncode)
        self.assertIn('release/request.json does not exist', removed.stderr)
        self.commit('remove the request')
        self.assertEqual(1, self.run_tool('check').returncode)

    def test_the_previous_release_must_be_the_tagged_ancestor(self):
        self.declare()
        good = self.request()
        head = self.git('rev-parse', 'HEAD')
        (self.root / 'release/request.json').write_text(json.dumps(dict(good, previous={'tag': OLD, 'commit': head})))
        done = self.run_tool('check')
        self.assertIn('does not name previous.commit', done.stderr)
        (self.root / 'release/request.json').write_text(json.dumps(dict(good, previous={'tag': OLD, 'commit': 'a' * 40})))
        self.assertIn('not in this repository', self.run_tool('check').stderr)
        # A tag on a commit that is not in this history.
        self.git('checkout', '-q', '--orphan', 'elsewhere')
        self.git('commit', '-q', '--allow-empty', '-m', 'unrelated')
        other = self.git('rev-parse', 'HEAD')
        self.git('tag', 'test142-build5024', other)
        self.git('checkout', '-q', '-f', 'main')
        (self.root / 'release/request.json').write_text(json.dumps(
            dict(good, previous={'tag': 'test142-build5024', 'commit': other})))
        self.assertIn('not an ancestor', self.run_tool('check').stderr)

    def test_the_notes_must_be_in_the_commit(self):
        self.assertEqual(0, self.run_tool('prepare', '--test', '143', '--previous-tag', OLD).returncode)
        self.commit('declare without notes')
        self.assertIn('release/notes/test143.md is missing or empty', self.run_tool('check').stderr)

    def test_a_tag_on_another_commit_stops_the_release(self):
        head, _ = self.declare()
        self.git('tag', 'test143-build5026', head)
        self.assertEqual(0, self.run_tool('check', '--release').returncode)  # a rerun of the same commit
        self.git('tag', '-f', 'test143-build5026', self.old)
        done = self.run_tool('check', '--release')
        self.assertEqual(1, done.returncode)
        self.assertIn('already names another commit', done.stderr)
        self.assertIn('exists already', self.run_tool('prepare', '--test', '143', '--build', '5026',
                                                      '--previous-tag', OLD).stderr)

    def test_the_checkout_must_be_exactly_the_commit(self):
        head, _ = self.declare()
        self.assertEqual(0, self.run_tool('verify-checkout', env={'GITHUB_SHA': head}).returncode)
        self.assertEqual(1, self.run_tool('verify-checkout', env={'GITHUB_SHA': self.old}).returncode)
        self.write('docs/untracked.md', 'x\n')
        self.assertEqual(1, self.run_tool('verify-checkout').returncode)
        (self.root / 'docs/untracked.md').unlink()
        self.write('necroprobe/client.py', 'VALUE = 9\n')
        self.assertEqual(1, self.run_tool('verify-checkout').returncode)

    def test_the_source_archive_is_the_commit_byte_for_byte(self):
        (self.root / 'run.sh').chmod(0o755)
        head = self.commit('executable')
        out = Path(self.holder.name) / 'source.zip'
        receipt = self.tool.source_archive(out)
        tracked = set(self.git('ls-files').splitlines())
        self.assertEqual(tracked, set(receipt['files']))
        self.assertEqual(head, receipt['commit'])
        self.assertEqual(digest(out.read_bytes()), receipt['sha256'])
        with zipfile.ZipFile(str(out)) as archive:
            self.assertEqual({'necrogold-automation/' + name for name in tracked},
                             {item.filename for item in archive.infolist() if not item.is_dir()})
            self.assertEqual(b'VALUE = 2\n', archive.read('necrogold-automation/necroprobe/client.py'))
        self.assertEqual('100755', receipt['files']['run.sh']['mode'])


class Upstream(Repository):
    """The workflows check out the upstream that release/product-identity.json names, read with the tool."""

    def identity(self, **fields):
        value = {'schema': 'necrogold-product-identity-v1', 'upstream_repository': 'Souitou-iop/LoopCtrl',
                 'upstream_commit': '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767'}
        value.update(fields)
        self.write('release/product-identity.json', json.dumps(value))

    def test_the_repository_and_commit_are_printed_from_the_identity(self):
        self.identity()
        self.assertEqual((0, 'Souitou-iop/LoopCtrl\n'), self.output('upstream', 'repository'))
        self.assertEqual((0, '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767\n'), self.output('upstream', 'commit'))

    def test_a_commit_that_is_not_a_full_commit_id_or_an_odd_repository_is_refused(self):
        for fields, name in (({'upstream_commit': 'main'}, 'commit'), ({'upstream_commit': '6e25cf6a'}, 'commit'),
                             ({'upstream_repository': 'LoopCtrl'}, 'repository'),
                             ({'upstream_repository': 'a/b c'}, 'repository'), ({'schema': 'other'}, 'commit')):
            with self.subTest(fields=fields):
                self.identity(**fields)
                code, out = self.output('upstream', name)
                self.assertEqual((1, ''), (code, out))

    def output(self, *args):
        done = self.run_tool(*args)
        return done.returncode, done.stdout


class Sources(Repository):
    """verify-sources around stand-ins of the retained verifier and applier."""

    def setUp(self):
        super().setUp()
        self.upstream = Path(self.holder.name) / 'upstream'
        (self.upstream / 'Kit').mkdir(parents=True)
        (self.upstream / 'Kit/Patched.swift').write_text('patched\n')
        (self.upstream / 'Kit/Added.c').write_text('added\n')
        subprocess.run(['git', 'init', '-q'], cwd=str(self.upstream), check=True)
        subprocess.run(['git', '-c', 'user.email=t@example.invalid', '-c', 'user.name=t', 'commit', '-q',
                        '--allow-empty', '-m', 'pinned'], cwd=str(self.upstream), check=True)
        pinned = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=str(self.upstream), text=True).strip()
        self.write('patches/loopctrl/ngg2/Added.c', 'added\n')
        self.manifest = {'upstream_commit': pinned, 'api_version': '1-test',
                         'files': {'Kit/Patched.swift': {'patched_sha256': digest(b'patched\n')}},
                         'additions': {'Kit/Added.c': {'source': 'Added.c', 'sha256': digest(b'added\n')}}}
        self.write('patches/loopctrl/ngg2-manifest.json', json.dumps(self.manifest))
        # Stand-ins with the two functions the tool uses.  The real ones need the real upstream.
        self.write('patches/loopctrl/verify_package.py', '''
import hashlib, json
def inspect_native_sources(upstream, driver):
    manifest = json.loads((driver / 'patches/loopctrl/ngg2-manifest.json').read_bytes())
    expected = {name: row['patched_sha256'] for name, row in manifest['files'].items()}
    expected.update({name: row['sha256'] for name, row in manifest['additions'].items()})
    for name, value in expected.items():
        if hashlib.sha256((upstream / name).read_bytes()).hexdigest() != value:
            raise ValueError('native_source_hash: ' + name)
    return {'api_version': manifest['api_version'], 'native_manifest_sha256': 'x', 'native_source_sha256': expected}
''')
        self.write('patches/loopctrl/apply_ngg2.py', '''
def addition_source(assets_root, name, expected):
    return assets_root / expected['source']
''')
        self.write('ring/a.c', 'ring\n')
        self.write('necroprobe/ring_native_manifest.json', json.dumps({'sources': {'ring/a.c': digest(b'ring\n')}}))
        self.write('legacy/r12/kept.txt', 'kept\n')
        self.write('docs/r12-source-manifest.json', json.dumps({'files': {'kept.txt': digest(b'kept\n')}}))
        self.identity = {'schema': 'necrogold-product-identity-v1', 'upstream_commit': pinned, 'native_sources': 2,
                         'ring_sources': 1, 'r12_files': 1, 'macho_files': 2, 'sealed': {'api_version': '1-test'}}
        self.write('release/product-identity.json', json.dumps(self.identity))
        self.commit('sources')

    def verify(self, **env):
        return self.run_tool('verify-sources', str(self.upstream), env=env)

    def test_the_sealed_sources_pass_and_are_staged(self):
        stage = Path(self.holder.name) / 'stage'
        receipt = Path(self.holder.name) / 'receipt.json'
        done = self.run_tool('verify-sources', str(self.upstream), '--stage', str(stage), '--receipt', str(receipt))
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertEqual('patched\n', (stage / 'Kit/Patched.swift').read_text())
        self.assertEqual('added\n', (stage / 'Kit/Added.c').read_text())
        data = json.loads(receipt.read_text())
        self.assertEqual({'Kit/Patched.swift', 'Kit/Added.c'}, set(data['native_sources']))
        self.assertEqual({'Kit/Added.c': 'patches/loopctrl/ngg2/Added.c'}, data['added_from'])

    def test_one_changed_staged_byte_is_refused(self):
        (self.upstream / 'Kit/Patched.swift').write_text('patched \n')
        done = self.verify()
        self.assertEqual(1, done.returncode)
        self.assertIn('Kit/Patched.swift', done.stderr)
        self.assertNotIn('Traceback', done.stderr)

    def test_a_staged_symlink_is_refused(self):
        real = Path(self.holder.name) / 'elsewhere.c'
        real.write_text('added\n')
        (self.upstream / 'Kit/Added.c').unlink()
        (self.upstream / 'Kit/Added.c').symlink_to(real)
        done = self.verify()
        self.assertEqual(1, done.returncode)
        self.assertIn('not a regular file', done.stderr)

    def test_another_number_of_sources_is_refused(self):
        self.write('release/product-identity.json', json.dumps(dict(self.identity, native_sources=37)))
        self.commit('identity')
        self.assertIn('expected 37 native sources, the manifest has 2', self.verify().stderr)

    def test_a_changed_sealed_fact_is_refused_and_named(self):
        self.write('release/product-identity.json', json.dumps(dict(self.identity, sealed={'api_version': '2-test'})))
        self.commit('identity')
        done = self.verify()
        self.assertEqual(1, done.returncode)
        self.assertIn("['api_version']", done.stderr)

    def test_another_upstream_commit_is_refused(self):
        subprocess.run(['git', '-c', 'user.email=t@example.invalid', '-c', 'user.name=t', 'commit', '-q',
                        '--allow-empty', '-m', 'moved'], cwd=str(self.upstream), check=True)
        self.assertIn('not the pinned commit', self.verify().stderr)

    def test_a_changed_added_source_in_the_repository_is_refused(self):
        self.write('patches/loopctrl/ngg2/Added.c', 'added!\n')
        self.assertIn('the added source differs from the manifest: Kit/Added.c', self.verify().stderr)

    def test_changed_ring_and_preserved_files_are_refused(self):
        self.write('ring/a.c', 'ring!\n')
        self.assertIn('ring engine source differs: ring/a.c', self.verify().stderr)
        self.write('ring/a.c', 'ring\n')
        self.write('legacy/r12/kept.txt', 'kept!\n')
        self.assertIn('preserved R12 file differs: kept.txt', self.verify().stderr)
        self.write('legacy/r12/kept.txt', 'kept\n')
        self.write('legacy/r12/more.txt', 'more\n')
        self.commit('one more preserved file')
        self.assertIn('the preserved R12 file list changed', self.verify().stderr)

    def test_fixture_override_variables_are_refused(self):
        for name in ('NG2_TEST_CORE', 'NECRO_TEST_X', 'NECRO142_FIXTURE', 'BASELINE_NAV'):
            with self.subTest(name=name):
                done = self.verify(**{name: '1'})
                self.assertEqual(1, done.returncode)
                self.assertIn(name, done.stderr)

    def test_the_swift_checker_must_run_exactly_the_declared_cases(self):
        self.write('patches/loopctrl/mac-cases.json', json.dumps({'schema': 'necrogold-mac-cases-v1', 'checkers': [
            {'checker': 'check_one.py', 'evidence': 'one.json', 'cases': ['a', 'b']}]}))
        output = Path(self.holder.name) / 'checker'
        output.mkdir()

        def ran(cases):
            (output / 'one.json').write_text(json.dumps({'cases': cases}))
            return self.run_tool('mac-cases', 'check_one.py', str(output))

        self.assertEqual(0, ran({'a': {'qualified': True}, 'b': {'qualified': True}}).returncode)
        self.assertIn("cases not run: ['b']", ran({'a': {'qualified': True}}).stderr)
        self.assertIn("cases not declared: ['c']", ran({'a': {'qualified': True}, 'b': {'qualified': True},
                                                        'c': {'qualified': True}}).stderr)
        self.assertIn("without a qualified result: ['b']", ran({'a': {'qualified': True},
                                                                'b': {'qualified': False}}).stderr)
        self.assertIn("without a qualified result: ['b']", ran({'a': {'qualified': True}, 'b': {}}).stderr)
        self.assertEqual(1, self.run_tool('mac-cases', 'check_other.py', str(output)).returncode)

    def test_every_mach_o_file_is_listed_and_counted(self):
        ipa = Path(self.holder.name) / 'app.ipa'
        with zipfile.ZipFile(str(ipa), 'w') as archive:
            archive.writestr('Payload/App.app/App', bytes.fromhex('cffaedfe') + b'one')
            archive.writestr('Payload/App.app/PlugIns/T.xctest/T', bytes.fromhex('cafebabe') + b'two')
            archive.writestr('Payload/App.app/Info.plist', b'not a binary')
        listing = self.tool.macho_inventory(ipa)
        self.assertEqual(['Payload/App.app/App', 'Payload/App.app/PlugIns/T.xctest/T'],
                         [row['path'] for row in listing['files']])
        self.assertEqual(digest(bytes.fromhex('cffaedfe') + b'one'), listing['files'][0]['sha256'])
        self.write('release/product-identity.json', json.dumps(dict(self.identity, macho_files=3)))
        with self.assertRaises(self.tool.Refused):
            self.tool.macho_inventory(ipa)


class FakeGitHub:
    """The repository state the publication reads and changes."""

    def __init__(self, status='identical'):
        self.status = status
        self.tags = {}
        self.releases = {}
        self.log = []
        self.identifier = 100
        self.before_publish = None
        self.published = {OLD}
        self.trunk = None  # the release/request.json of main; None: the request being published
        self.paged_refs = False
        self.ref_calls = 0
        self.loses_tag = None  # 'edit' / 'publish': the tag is lost there even when the edit names it

    def _next(self):
        self.identifier += 1
        return self.identifier

    def call(self, path, method='GET', body=None, missing_ok=False):
        self.log.append((method, path))
        if path == 'contents/release/request.json?ref=main':
            raw = json.dumps(self.trunk).encode()
            return {'type': 'file', 'encoding': 'base64', 'content': base64.b64encode(raw).decode()}
        if path.split('?')[0] == 'git/matching-refs/tags/test':
            # As the service answers today (checked 2026-12-13 with 89 tags): every
            # matching row, whatever per_page and page say.  ``paged_refs`` models a
            # service that honours them, so that the tool is right either way.
            self.ref_calls += 1
            assert self.ref_calls <= 10, 'the tag list is asked for again and again'
            rows = [{'ref': 'refs/tags/' + tag, 'object': {'type': 'commit', 'sha': sha}}
                    for tag, sha in sorted(self.tags.items()) if tag.startswith('test')]
            if not self.paged_refs:
                return rows
            query = dict(item.split('=') for item in path.split('?')[1].split('&')) if '?' in path else {}
            size, page = int(query.get('per_page', 30)), int(query.get('page', 1))
            return rows[(page - 1) * size:page * size]
        if path.startswith('compare/'):
            return {'status': self.status, 'behind_by': 0 if self.status in ('identical', 'ahead') else 1}
        if path.startswith('git/ref/tags/'):
            tag = path.split('/', 3)[3]
            if tag not in self.tags:
                if missing_ok:
                    return None
                raise AssertionError('missing tag read without missing_ok')
            return {'ref': 'refs/tags/' + tag, 'object': {'type': 'commit', 'sha': self.tags[tag]}}
        if path == 'git/refs' and method == 'POST':
            tag = body['ref'][len('refs/tags/'):]
            assert tag not in self.tags
            self.tags[tag] = body['sha']
            return {'ref': body['ref'], 'object': {'type': 'commit', 'sha': body['sha']}}
        if path.startswith('releases/tags/'):
            tag = path.split('/', 2)[2]
            public = [row for row in self.releases.values() if row['tag_name'] == tag and not row['draft']]
            if public:
                return self._view(public[0])
            if tag not in self.published:
                if missing_ok:
                    return None
                raise AssertionError('missing release read without missing_ok')
            return {'tag_name': tag, 'draft': False}
        if path.startswith('releases?'):
            return [self._view(row) for row in self.releases.values()] if path.endswith('page=1') else []
        if path == 'releases' and method == 'POST':
            row = dict(body, id=self._next(), assets={})
            self.releases[row['id']] = row
            return self._view(row)
        if path.startswith('releases/assets/') and method == 'DELETE':
            asset = int(path.rsplit('/', 1)[1])
            for row in self.releases.values():
                row['assets'] = {name: value for name, value in row['assets'].items() if value['id'] != asset}
            return None
        if path.startswith('releases/'):
            row = self.releases[int(path.split('/')[1])]
            if method == 'PATCH':
                if body.get('draft') is False and self.before_publish:
                    self.before_publish(self)
                # As the service did on 2026-12-13 (run 49051915013, test143-build5027):
                # a draft edited without its tag_name was made public under a tag
                # of the service's own, untagged-..., which the service also created.
                publishing = row['draft'] and body.get('draft') is False
                kept = 'tag_name' in body and self.loses_tag != ('publish' if publishing else 'edit')
                row.update({key: value for key, value in body.items() if key != 'make_latest'})
                if row['draft'] or publishing:
                    if not kept:
                        row['tag_name'] = 'untagged-%d' % row['id']
                if publishing:
                    self.tags.setdefault(row['tag_name'], row['target_commitish'])
            return self._view(row)
        raise AssertionError('unexpected call: %s %s' % (method, path))

    def _view(self, row):
        return {'id': row['id'], 'name': row['name'], 'tag_name': row['tag_name'],
                'target_commitish': row['target_commitish'],
                'draft': row['draft'], 'prerelease': row['prerelease'], 'body': row['body'],
                'html_url': 'https://example.invalid/' + row['tag_name'],
                'assets': [dict(value, name=name) for name, value in sorted(row['assets'].items())]}

    def upload(self, tag, path):
        self.log.append(('UPLOAD', Path(path).name))
        row, = [row for row in self.releases.values() if row['tag_name'] == tag]
        assert row['draft'], 'an upload to a public release'
        raw = Path(path).read_bytes()
        row['assets'][Path(path).name] = {'id': self._next(), 'state': 'uploaded', 'size': len(raw),
                                          'digest': 'sha256:' + digest(raw)}

    def add_release(self, tag, commit, draft, assets):
        row = {'id': self._next(), 'name': tag, 'tag_name': tag, 'target_commitish': commit, 'draft': draft,
               'prerelease': True, 'body': 'old', 'assets': {}}
        for name, raw in assets.items():
            row['assets'][name] = {'id': self._next(), 'state': 'uploaded', 'size': len(raw),
                                   'digest': 'sha256:' + digest(raw)}
        self.releases[row['id']] = row
        return row


class Publication(Repository):
    def setUp(self):
        super().setUp()
        self.declare()
        self.assertEqual(0, self.run_tool('approve').returncode)
        self.head = self.commit('ask for publication')
        self.request_value = self.request()
        self.tag = 'test143-build5026'
        self.assets = {'LoopCtrl.ipa': b'ipa bytes', 'source.zip': b'source bytes', 'SHA256SUMS.txt': b'sums\n'}
        self.work = Path(self.holder.name) / 'work'

    def publish(self, github):
        if github.trunk is None:
            github.trunk = self.request_value
        return self.tool.publish(github, self.request_value, self.head, self.assets, 'the text', self.work,
                                 log=lambda text: None)

    def test_a_run_whose_request_main_no_longer_holds_publishes_nothing(self):
        # Review of 2026-12-13: a re-run of an old approve run (superseded by a
        # later prepare/approve on main) would have tagged and published it.
        github = FakeGitHub()
        github.trunk = dict(self.request_value, build=self.request_value['build'] + 1)
        with self.assertRaisesRegex(self.tool.Refused, 'superseded'):
            self.publish(github)
        self.assertEqual(({}, {}), (github.tags, github.releases))

    def test_a_build_not_above_every_published_build_publishes_nothing(self):
        github = FakeGitHub()
        github.tags['test143-build%d' % (self.request_value['build'] + 1)] = self.old
        with self.assertRaisesRegex(self.tool.Refused, 'not above'):
            self.publish(github)
        self.assertEqual({}, github.releases)
        self.assertNotIn(self.tag, github.tags)

    def test_a_published_build_beyond_the_first_page_of_tags_still_counts(self):
        for paged in (False, True):
            for count in (130, 199, 200):  # 200 with the newer tag: a last page of exactly one
                with self.subTest(paged=paged, count=count):
                    github = FakeGitHub()
                    github.paged_refs = paged
                    for number in range(count):
                        github.tags['test100-build%d' % (1000 + number)] = self.old
                    github.tags['test999-build%d' % (self.request_value['build'] + 1)] = self.old
                    with self.assertRaisesRegex(self.tool.Refused, 'not above'):
                        self.publish(github)
                    self.assertEqual({}, github.releases)
                    self.assertNotIn(self.tag, github.tags)

    def test_many_tags_end_the_reading_whether_or_not_the_service_pages(self):
        for paged in (False, True):
            for count in (99, 100, 130, 200):
                with self.subTest(paged=paged, count=count):
                    github = FakeGitHub()
                    github.paged_refs = paged
                    for number in range(count):
                        github.tags['test100-build%d' % (1000 + number)] = self.old
                    self.publish(github)
                    self.assertIn(self.tag, github.tags)
                    self.assertLessEqual(github.ref_calls, count // 100 + 2)

    def test_a_new_release_is_tagged_filled_checked_and_made_public(self):
        github = FakeGitHub()
        self.publish(github)
        self.assertEqual({self.tag: self.head}, github.tags)
        row, = github.releases.values()
        self.assertFalse(row['draft'])
        self.assertTrue(row['prerelease'])
        self.assertEqual('the text', row['body'])
        self.assertEqual(self.head, row['target_commitish'])
        self.assertEqual({name: 'sha256:' + digest(raw) for name, raw in self.assets.items()},
                         {name: value['digest'] for name, value in row['assets'].items()})
        uploads = [entry for entry in github.log if entry[0] == 'UPLOAD']
        self.assertEqual(3, len(uploads))
        # Every upload happened while the release was still a draft.
        self.assertLess(max(github.log.index(entry) for entry in uploads),
                        max(index for index, entry in enumerate(github.log) if entry[0] == 'PATCH'))

    def test_the_public_release_is_the_one_found_under_the_declared_tag(self):
        # 2026-12-13: the first publication by this tool ended "public" under
        # untagged-..., so that no link of the declared tag led anywhere.
        for stale in (False, True):  # True: a draft of an earlier attempt, its text is replaced
            with self.subTest(stale=stale):
                github = FakeGitHub()
                if stale:
                    github.tags[self.tag] = self.head
                    github.add_release(self.tag, self.head, True, self.assets)
                self.publish(github)
                row, = github.releases.values()
                self.assertEqual((self.tag, False, 'the text'), (row['tag_name'], row['draft'], row['body']))
                self.assertEqual({self.tag: self.head}, github.tags)
                self.assertEqual(row['id'], github.call('releases/tags/' + self.tag)['id'])

    def test_a_draft_that_lost_its_tag_is_not_made_public(self):
        github = FakeGitHub()
        github.loses_tag = 'edit'
        github.tags[self.tag] = self.head
        github.add_release(self.tag, self.head, True, self.assets)
        with self.assertRaisesRegex(self.tool.Refused, 'draft release changed'):
            self.publish(github)
        row, = github.releases.values()
        self.assertTrue(row['draft'])
        self.assertEqual({self.tag: self.head}, github.tags)

    def test_a_release_made_public_under_another_tag_fails_the_publication(self):
        github = FakeGitHub()
        github.loses_tag = 'publish'
        with self.assertRaisesRegex(self.tool.Refused, 'did not become public as declared'):
            self.publish(github)
        # ... and the next run does not add a second release beside it.
        before = dict(github.releases)
        github.loses_tag = None
        with self.assertRaisesRegex(self.tool.Refused, 'sits under another tag'):
            self.publish(github)
        self.assertEqual(before, github.releases)

    def test_a_request_that_does_not_ask_for_publication_makes_no_remote_call(self):
        github = FakeGitHub()
        self.request_value = dict(self.request_value, publish=False)
        with self.assertRaisesRegex(self.tool.Refused, 'does not ask for publication'):
            self.publish(github)
        self.assertEqual(({}, {}, []), (github.tags, github.releases, github.log))

    def test_the_previous_release_must_be_public(self):
        github = FakeGitHub()
        github.published = set()
        with self.assertRaisesRegex(self.tool.Refused, 'previous release %s is not public' % OLD):
            self.publish(github)
        self.assertEqual(({}, {}), (github.tags, github.releases))
        self.assertEqual({'GET'}, {method for method, _ in github.log})

    def test_a_commit_that_is_not_on_the_trunk_changes_nothing(self):
        for status in ('behind', 'diverged'):
            with self.subTest(status=status):
                github = FakeGitHub(status)
                with self.assertRaises(self.tool.Refused):
                    self.publish(github)
                self.assertEqual(({}, {}), (github.tags, github.releases))

    def test_a_tag_on_another_commit_changes_nothing(self):
        github = FakeGitHub()
        github.tags[self.tag] = self.old
        with self.assertRaises(self.tool.Refused):
            self.publish(github)
        self.assertEqual({}, github.releases)
        self.assertEqual({self.tag: self.old}, github.tags)

    def test_a_public_release_with_the_same_files_is_accepted_unchanged(self):
        github = FakeGitHub()
        github.tags[self.tag] = self.head
        github.add_release(self.tag, self.head, False, self.assets)
        self.publish(github)
        self.assertFalse([entry for entry in github.log if entry[0] in ('UPLOAD', 'PATCH', 'POST', 'DELETE')])

    def test_a_public_release_with_other_files_is_never_changed(self):
        for assets in (dict(self.assets, **{'LoopCtrl.ipa': b'another build'}),
                       {name: raw for name, raw in self.assets.items() if name != 'source.zip'},
                       dict(self.assets, extra=b'x')):
            github = FakeGitHub()
            github.tags[self.tag] = self.head
            github.add_release(self.tag, self.head, False, assets)
            with self.assertRaises(self.tool.Refused):
                self.publish(github)
            self.assertFalse([entry for entry in github.log if entry[0] in ('UPLOAD', 'PATCH', 'POST', 'DELETE')])

    def test_an_interrupted_draft_is_completed_and_stale_files_are_replaced(self):
        github = FakeGitHub()
        github.tags[self.tag] = self.head
        github.add_release(self.tag, self.head, True, {'LoopCtrl.ipa': b'half an upload', 'source.zip': b'source bytes',
                                                      'leftover.txt': b'x'})
        self.publish(github)
        row, = github.releases.values()
        self.assertFalse(row['draft'])
        self.assertEqual({name: 'sha256:' + digest(raw) for name, raw in self.assets.items()},
                         {name: value['digest'] for name, value in row['assets'].items()})
        self.assertEqual([('UPLOAD', 'LoopCtrl.ipa'), ('UPLOAD', 'SHA256SUMS.txt')],
                         [entry for entry in github.log if entry[0] == 'UPLOAD'])
        self.assertEqual(2, len([entry for entry in github.log if entry[0] == 'DELETE']))

    def test_a_draft_for_another_commit_is_refused(self):
        github = FakeGitHub()
        github.add_release(self.tag, self.old, True, {})
        with self.assertRaises(self.tool.Refused):
            self.publish(github)
        self.assertFalse([entry for entry in github.log if entry[0] == 'UPLOAD'])

    def test_a_file_that_changes_before_publication_stops_it(self):
        def tamper(github):
            row, = github.releases.values()
            row['assets']['LoopCtrl.ipa']['id'] += 1000  # replaced by someone else
        github = FakeGitHub()
        github.before_publish = tamper
        with self.assertRaises(self.tool.Refused):
            self.publish(github)

    def test_the_text_lists_the_files_and_the_product_changes(self):
        body = self.tool.release_body('TEST143\n', self.request_value, self.head, self.assets,
                                      [('M', 'necroprobe/client.py')])
        self.assertTrue(body.startswith('TEST143\n'))
        for name, raw in self.assets.items():
            self.assertIn('| `%s` | %d | `%s` |' % (name, len(raw), digest(raw)), body)
        self.assertIn(self.head, body)
        self.assertIn('build 5026', body)
        self.assertIn('- `M` necroprobe/client.py', body)


    def test_the_text_says_which_timed_tests_were_forgiven(self):
        # A timed test that failed beside others and passed alone is forgiven (FLAKY); the
        # release says so, and says when the results were not given to it.
        def body(flaky):
            return self.tool.release_body('TEST143\n', self.request_value, self.head, self.assets, [], flaky)
        self.assertIn('- 時間を測る試験の許容（FLAKY）: なし\n', body({}))
        listed = body({'tests.test_b': ['test_y: FAIL'], 'tests.test_a': ['test_x: FAIL', 'test_z: ERROR']})
        self.assertIn('- 時間を測る試験の許容（FLAKY）: 3件（並列では不合格、単独で合格）\n'
                      '  - `tests.test_a` test_x: FAIL\n  - `tests.test_a` test_z: ERROR\n'
                      '  - `tests.test_b` test_y: FAIL\n', listed)
        self.assertIn('- 時間を測る試験の許容（FLAKY）: 不明（試験の結果を渡していない）\n', body(None))

    def test_the_forgiven_tests_are_read_from_every_part_of_the_ci_results(self):
        parts = []
        for index, flaky in enumerate(({'tests.test_a': ['test_x: FAIL']}, {})):
            folder = Path(self.holder.name) / ('regress-%d' % index)
            folder.mkdir()
            (folder / 'results.json').write_text(json.dumps({'schema': 'regress-results-v2', 'flaky': flaky}))
            parts.append(folder)
        self.assertEqual({'tests.test_a': ['test_x: FAIL']}, self.tool.forgiven(parts))
        (parts[1] / 'results.json').write_text(json.dumps({'schema': 'other', 'flaky': {}}))
        with self.assertRaises(self.tool.Refused):
            self.tool.forgiven(parts)


class Package(Repository):
    """The package of a build: completed by the build job, checked again by the publish job."""

    UPSTREAM = 'c' * 40

    def setUp(self):
        super().setUp()
        self.write('release/product-identity.json', json.dumps({
            'schema': 'necrogold-product-identity-v1', 'upstream_commit': self.UPSTREAM, 'macho_files': 2}))
        self.commit('identity')
        self.head, _ = self.declare()
        self.package = Path(self.holder.name) / 'package'

    def built(self, number=5026, plugin=None, commit=None, upstream=None, binaries=2):
        """What the build leaves behind: the IPA and its build record."""
        shutil.rmtree(str(self.package), ignore_errors=True)
        self.package.mkdir()
        base = 'Payload/LoopCtrlAllInOne.app/'
        with zipfile.ZipFile(str(self.package / 'LoopCtrl.ipa'), 'w') as archive:
            archive.writestr(base + 'Info.plist', plistlib.dumps({'CFBundleVersion': str(number)}))
            archive.writestr(base + 'PlugIns/LoopCtrlUITests.xctest/Info.plist',
                             plistlib.dumps({'CFBundleVersion': str(plugin or number)}))
            for index in range(binaries):
                archive.writestr(base + 'binary%d' % index, bytes.fromhex('cffaedfe') + bytes([index]))
        (self.package / 'build-manifest.json').write_text(json.dumps({
            'driver_commit': commit or self.head, 'upstream_commit': upstream or self.UPSTREAM, 'build': str(number),
            'ipa_sha256': digest((self.package / 'LoopCtrl.ipa').read_bytes())}))
        return self.run_tool('package', str(self.package))

    def complete(self):
        done = self.built()
        self.assertEqual(0, done.returncode, done.stderr)
        return json.loads(done.stdout)

    def assets(self):
        return self.tool.verify_package(self.package, self.request(), self.head)

    def test_the_build_job_completes_the_package_and_prints_what_it_holds(self):
        summary = self.complete()
        self.assertEqual('test143-build5026', summary['tag'])
        self.assertEqual(self.head, summary['commit'])
        self.assertEqual(digest((self.package / 'LoopCtrl.ipa').read_bytes()), summary['ipa']['sha256'])
        self.assertEqual(digest((self.package / 'code-source.zip').read_bytes()), summary['source']['sha256'])
        self.assertEqual(2, len(summary['macho']))
        self.assertEqual(['LoopCtrl.ipa', 'build-manifest.json', 'code-source-manifest.json', 'code-source.zip',
                          'ipa-macho-inventory.json'], summary['package_files'])
        with zipfile.ZipFile(str(self.package / 'code-source.zip')) as archive:
            self.assertEqual(json.dumps(self.request(), indent=1) + '\n',
                             archive.read('necrogold-automation/release/request.json').decode())

    def test_the_build_job_refuses_an_ipa_that_is_not_the_declared_build(self):
        for name, arguments, message in (
                ('another build number', {'number': 5027}, 'the request declares 5026'),
                ('another number in the test runner', {'plugin': 5025}, 'the request declares 5026'),
                ('another commit', {'commit': self.old}, 'built from another commit'),
                ('another upstream', {'upstream': 'd' * 40}, 'another upstream commit'),
                ('a missing binary', {'binaries': 1}, 'expected 2 Mach-O files')):
            with self.subTest(name=name):
                done = self.built(**arguments)
                self.assertEqual(1, done.returncode)
                self.assertIn(message, done.stderr)
                self.assertFalse((self.package / 'artifact-files.json').exists())
        self.write('necroprobe/client.py', 'VALUE = 5\n')
        self.assertIn('working tree differs', self.built().stderr)

    def test_the_package_of_this_commit_gives_the_three_release_files(self):
        self.complete()
        assets = self.assets()
        self.assertEqual({'LoopCtrl.ipa', 'source.zip', 'SHA256SUMS.txt'}, set(assets))
        self.assertEqual((self.package / 'code-source.zip').read_bytes(), assets['source.zip'])
        self.assertEqual('%s  LoopCtrl.ipa\n%s  source.zip\n' % (digest(assets['LoopCtrl.ipa']),
                                                                 digest(assets['source.zip'])),
                         assets['SHA256SUMS.txt'].decode())

    def test_a_changed_added_or_removed_package_file_is_refused(self):
        self.complete()
        (self.package / 'code-source.zip').write_bytes(b'source bytez')
        with self.assertRaises(self.tool.Refused):
            self.assets()
        self.complete()
        (self.package / 'extra.txt').write_text('x')
        with self.assertRaises(self.tool.Refused):
            self.assets()
        self.complete()
        (self.package / 'build-manifest.json').unlink()
        with self.assertRaises(self.tool.Refused):
            self.assets()

    def test_a_package_of_another_commit_or_run_is_refused(self):
        self.complete()
        with self.assertRaisesRegex(self.tool.Refused, 'another commit'):
            self.tool.verify_package(self.package, self.request(), self.old)
        with self.assertRaisesRegex(self.tool.Refused, 'another build number'):
            self.tool.verify_package(self.package, dict(self.request(), build=5027), self.head)
        os.environ['GITHUB_RUN_ID'] = '77'
        self.addCleanup(os.environ.pop, 'GITHUB_RUN_ID', None)
        with self.assertRaisesRegex(self.tool.Refused, 'another run'):
            self.assets()

    def test_publish_refuses_outside_the_trunk_before_any_remote_call(self):
        self.complete()
        done = self.run_tool('publish', str(self.package), env={'GITHUB_REF': 'refs/heads/claude/try',
                                                               'GITHUB_SHA': self.head})
        self.assertEqual(1, done.returncode)
        self.assertIn('published from main only', done.stderr)
        body = Path(self.holder.name) / 'body.md'
        done = self.run_tool('publish', str(self.package), '--body-only', str(body),
                             env={'GITHUB_REF': 'refs/heads/claude/try', 'GITHUB_SHA': self.head})
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertIn('TEST143', body.read_text())
        self.assertIn('`M` necroprobe/client.py', body.read_text())

    def test_publish_on_the_trunk_needs_a_request_that_asks_for_it(self):
        self.complete()
        done = self.run_tool('publish', str(self.package), env={'GITHUB_REF': 'refs/heads/main',
                                                               'GITHUB_SHA': self.head})
        self.assertEqual(1, done.returncode)
        self.assertIn('does not ask for publication', done.stderr)


class Workflow(unittest.TestCase):
    """The release workflow orders the tool's steps; what decides a publication is pinned here."""

    def job(self, name):
        text = (TOOL.parents[1] / '.github/workflows/release.yml').read_text()
        match = re.search(r'^  %s:\n(.*?)(?=^  [a-z_-]+:\n|\Z)' % name, text, re.S | re.M)
        self.assertIsNotNone(match, name)
        return match.group(1)

    def condition(self, name):
        return re.search(r'^    if: (.*)$', self.job(name), re.M).group(1)

    def test_only_a_request_that_asks_for_it_is_published_and_only_from_the_trunk(self):
        declaration = self.job('declaration')
        self.assertIn('      publish: ${{ steps.request.outputs.publish }}\n', declaration)
        self.assertIn('echo "publish=$(python3 tools/release.py field publish)" >> "$GITHUB_OUTPUT"', declaration)
        # Only the push of the approve commit publishes; a manual run of main
        # rehearses (review of 2026-12-13).  "Re-run failed jobs" keeps push.
        self.assertEqual("github.event_name == 'push' && github.ref == 'refs/heads/main'"
                         " && github.repository == 'shuhei0720/necrogold-automation'"
                         " && needs.declaration.outputs.publish == 'true'", self.condition('publish'))
        self.assertEqual("github.event_name != 'push' || github.ref != 'refs/heads/main'"
                         " || needs.declaration.outputs.publish != 'true'",
                         self.condition('rehearse'))
        self.assertIn('--body-only', self.job('rehearse'))
        self.assertNotIn('--body-only', self.job('publish'))

    def test_nothing_is_published_or_rehearsed_before_every_test_the_swift_checkers_and_the_build(self):
        # The Swift checkers live in native.yml (also run by hand); the release calls them.
        self.assertIn('    uses: ./.github/workflows/native.yml\n', self.job('swift'))
        for name in ('publish', 'rehearse'):
            self.assertIn('    needs: [declaration, tests, swift, build]\n', self.job(name))
        for name in ('publish', 'rehearse'):
            # The text lists the timed tests the CI parts of this run forgave.
            self.assertIn('pattern: regress-*', self.job(name))
            self.assertIn('--results "$RUNNER_TEMP"/parts/regress-*', self.job(name))
        native = (TOOL.parents[1] / '.github/workflows/native.yml').read_text()
        self.assertIn('\n  workflow_call:\n', native)
        self.assertIn('\n  workflow_dispatch:\n', native)

    def test_only_the_publish_job_may_write_to_the_repository(self):
        text = (TOOL.parents[1] / '.github/workflows/release.yml').read_text()
        self.assertEqual(1, text.count('contents: write'))
        self.assertIn('      contents: write\n', self.job('publish'))
        self.assertIn('\npermissions:\n  contents: read\n', text)


if __name__ == '__main__':
    unittest.main()
