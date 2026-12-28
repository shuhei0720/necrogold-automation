"""tools/release.py published: the public files of the declared release against its commit.

The repository, the IPA, the source archive and the checksum table are all
made here; the fetch function is replaced, so nothing reaches the network.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import plistlib
import unittest
from unittest import mock
import urllib.error
import zipfile

from tests.test_release_tool import OLD, Repository, digest

TAG = 'test143-build5026'
NAMES = ('LoopCtrl.ipa', 'source.zip', 'SHA256SUMS.txt')
BASE = 'https://github.com/shuhei0720/necrogold-automation/releases/download/test143-build5026/'
PREFIX = 'necrogold-automation/'


def ipa(build):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as archive:
        for name in ('Info.plist', 'PlugIns/LoopCtrlUITests.xctest/Info.plist'):
            archive.writestr('Payload/LoopCtrlAllInOne.app/' + name, plistlib.dumps({'CFBundleVersion': build}))
    return out.getvalue()


def rezip(raw, change, mode=None):
    """The archive with its {name: bytes} changed; every kept member keeps its stored mode.

    A name ending in / is a folder entry.  ``mode`` gives {name: Unix mode} to store instead.  git archive
    stores an ordinary file without a mode; zipfile cannot write that, so it is written as the explicit 100644.
    """
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = {i.filename: i for i in archive.infolist()}
        files = {name: archive.read(info) for name, info in infos.items()}
    change(files)
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as archive:
        for name, content in files.items():
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            if name in infos and infos[name].external_attr:
                info.create_system, info.external_attr = infos[name].create_system, infos[name].external_attr
            else:
                info.create_system, info.external_attr = 3, (0o40755 if name.endswith('/') else 0o100644) << 16
            if mode and name in mode:
                info.create_system, info.external_attr = 3, mode[name] << 16
            archive.writestr(info, content)
    return out.getvalue()


def table(assets):
    return ''.join('%s  %s\n' % (digest(assets[name]), name) for name in NAMES[:2]).encode()


class Published(Repository):
    def setUp(self):
        super().setUp()
        self.declare()
        self.tag_request()
        self.assets = {'LoopCtrl.ipa': ipa('5026'), 'source.zip': self.archive()}
        self.assets['SHA256SUMS.txt'] = table(self.assets)
        self.folder = Path(self.holder.name) / 'assets'
        self.folder.mkdir()

    def tag_request(self, **changes):
        """Tag a commit whose request is the published one with changes; HEAD keeps the published one."""
        head = dict(self.request(), publish=True)
        self.write('release/request.json', json.dumps(dict(head, **changes)) + '\n')
        self.commit('the tagged request')
        self.git('tag', '-f', TAG)
        if changes:
            self.write('release/request.json', json.dumps(head) + '\n')
            self.commit('the declared request')

    def archive(self):
        out = Path(self.holder.name) / 'archive.zip'
        self.git('archive', '--format=zip', '--prefix=' + PREFIX, '--output=' + str(out), TAG)
        return out.read_bytes()

    def verify(self):
        for name in NAMES:
            path = self.folder / name
            if name in self.assets:
                path.write_bytes(self.assets[name])
            elif path.exists():
                path.unlink()
        return self.run_tool('published', '--from', str(self.folder))

    def refused(self, *reasons):
        done = self.verify()
        self.assertEqual(1, done.returncode, done.stdout + done.stderr)
        self.assertIn('refused:', done.stderr)
        for reason in reasons:
            self.assertIn(reason, done.stderr)
        return done

    def change_source(self, change, mode=None):
        self.assets['source.zip'] = rezip(self.assets['source.zip'], change, mode)
        self.assets['SHA256SUMS.txt'] = table(self.assets)

    def test_an_agreeing_set_passes_and_prints_the_ledger_values(self):
        done = self.verify()
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        for name in NAMES:
            self.assertIn('%s  %d bytes  sha256 %s' % (name, len(self.assets[name]), digest(self.assets[name])),
                          done.stdout)
        for text in ('SHA256SUMS.txt', 'CFBundleVersion 5026', 'asks for publication', 'source.zip holds exactly'):
            self.assertIn(text, done.stdout)

    def test_a_wrong_sha_of_the_ipa(self):
        self.assets['SHA256SUMS.txt'] = self.assets['SHA256SUMS.txt'].replace(
            digest(self.assets['LoopCtrl.ipa']).encode(), b'0' * 64)
        self.refused('LoopCtrl.ipa differs from its SHA-256')

    def test_a_missing_line(self):
        self.assets['SHA256SUMS.txt'] = self.assets['SHA256SUMS.txt'].split(b'\n')[0] + b'\n'
        self.refused('exactly one line for LoopCtrl.ipa and one for source.zip')

    def test_an_extra_line(self):
        for extra in (b'0' * 64 + b'  other.bin\n', self.assets['SHA256SUMS.txt'].split(b'\n')[0] + b'\n', b'\n'):
            with self.subTest(extra=extra):
                self.assets['SHA256SUMS.txt'] = table(self.assets) + extra
                self.refused('SHA256SUMS.txt')

    def test_one_source_file_differs(self):
        self.change_source(lambda files: files.__setitem__(PREFIX + 'setup.sh', b'echo ran\n'))
        self.refused('differs from the commit', 'different: setup.sh')

    def test_one_source_file_is_missing(self):
        self.change_source(lambda files: files.pop(PREFIX + 'setup.sh'))
        self.refused('missing: setup.sh')

    def test_one_source_file_is_extra(self):
        for name in (PREFIX + 'extra.py', 'outside.py'):
            with self.subTest(name=name):
                self.assets['source.zip'] = self.archive()
                self.change_source(lambda files: files.__setitem__(name, b'pass\n'))
                self.refused('extra: ' + name.replace(PREFIX, ''))

    def test_a_file_stored_with_another_mode(self):
        # the same bytes stored as a symbolic link, or with the executable bit the commit does not have
        for stored in (0o120777, 0o100755):
            with self.subTest(mode=oct(stored)):
                self.assets['source.zip'] = self.archive()
                self.change_source(lambda files: None, {PREFIX + 'README.md': stored})
                self.refused('differs from the commit', 'with another file mode: README.md')

    def test_a_folder_entry_that_is_not_an_empty_parent_folder(self):
        for name, content in ((PREFIX + 'hidden.py/', b'import os\n'), ('../../escape/', b'data'), (PREFIX + 'unknown/', b''),
                              (PREFIX + 'release/', b'data')):
            with self.subTest(name=name, content=content):
                self.assets['source.zip'] = self.archive()
                self.change_source(lambda files: files.__setitem__(name, content))
                self.refused('differs from the commit', 'extra: ' + name.replace(PREFIX, ''))

    def test_the_folder_entries_of_the_archive_are_accepted(self):
        with zipfile.ZipFile(io.BytesIO(self.assets['source.zip'])) as archive:
            self.assertIn(PREFIX + 'release/', archive.namelist())
        self.change_source(lambda files: None)  # rewritten member by member, folders and modes kept
        done = self.verify()
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)

    def test_another_ipa_build_number(self):
        self.assets['LoopCtrl.ipa'] = ipa('5025')
        self.assets['SHA256SUMS.txt'] = table(self.assets)
        self.refused('5025', 'the declaration says 5026')

    def test_the_tagged_request_declares_another_build(self):
        self.tag_request(build=5027)
        self.assets['source.zip'] = self.archive()
        self.assets['SHA256SUMS.txt'] = table(self.assets)
        self.refused('declares test 143 build 5027')

    def test_the_tagged_request_does_not_ask_for_publication(self):
        self.tag_request(publish=False)
        self.assets['source.zip'] = self.archive()
        self.assets['SHA256SUMS.txt'] = table(self.assets)
        self.refused('does not ask for publication')

    def test_the_tag_is_not_present(self):
        self.git('tag', '-d', TAG)
        self.refused('git fetch origin tag test143-build5026 --no-tags')

    def test_every_failed_check_is_reported_and_a_missing_file_is_named(self):
        del self.assets['LoopCtrl.ipa']
        self.assets['source.zip'] = rezip(self.assets['source.zip'], lambda files: files.pop(PREFIX + 'setup.sh'))
        self.refused('LoopCtrl.ipa could not be read', 'source.zip differs from its SHA-256', 'missing: setup.sh')

    def run_fetched(self, fetch):
        out, err = io.StringIO(), io.StringIO()
        self.tool.fetch = fetch
        with mock.patch.dict(os.environ, {'GH_TOKEN': 'secret-token', 'GITHUB_TOKEN': 'secret-token'}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.tool.main(['published'])
        return code, out.getvalue(), err.getvalue()

    def test_the_three_files_are_asked_for_by_the_declared_tag_without_a_token(self):
        requests = []

        def fetch(request):
            requests.append(request)
            return self.assets[request.full_url.rsplit('/', 1)[1]]

        code, out, err = self.run_fetched(fetch)
        self.assertEqual([BASE + name for name in NAMES], [r.full_url for r in requests])
        self.assertEqual(0, code, out + err)
        for request in requests:
            self.assertEqual('GET', request.get_method())
            headers = dict(request.header_items())
            self.assertEqual(['User-agent'], sorted(headers))
            self.assertNotIn('secret-token', json.dumps(headers) + request.full_url)

    def test_a_404_is_refused_naming_the_file_and_its_address(self):
        def fetch(request):
            if request.full_url.endswith('source.zip'):
                raise urllib.error.HTTPError(request.full_url, 404, 'Not Found', {}, None)
            return self.assets[request.full_url.rsplit('/', 1)[1]]

        code, out, err = self.run_fetched(fetch)
        self.assertEqual(1, code, out + err)
        self.assertIn('source.zip could not be read from ' + BASE + 'source.zip', err)
        self.assertIn('404', err)

    def test_the_fetch_function_sends_the_request_as_it_is(self):
        seen = []

        def urlopen(request, **kwargs):
            seen.append(request)
            return io.BytesIO(b'body')

        request = object()
        with mock.patch('urllib.request.urlopen', urlopen):
            self.assertEqual(b'body', self.tool.fetch(request))
        self.assertEqual([request], seen)


if __name__ == '__main__':
    unittest.main()
