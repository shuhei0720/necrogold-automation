"""tools/device_data.py: the store of received device ZIPs (synthetic files only)."""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import device_data  # noqa: E402

RUN_A = 'a' * 32
RUN_B = 'b' * 32


def run_zip(run_id, moves=3, trace=True, images=2, session_run=None):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        base = 'test-126/cycle-%s/' % run_id
        archive.writestr(base + 'records/record-0000-session.json', json.dumps({
            'run_id': session_run or run_id,
            'provenance': {'accepted_started_ns': 100 + moves,
                           'continuous_campaign': {'root_id': run_id, 'index': 0}}}))
        controller = {'reason_name': 'capture', 'inputs': 5, 'moves': moves, 'restarts': 1, 'goods': 0,
                      'capture_count': 40}
        if trace:
            controller['trace'] = {'schema': 'ngg2-replay-trace-v1'}
        archive.writestr(base + 'records/record-0002-terminal.json',
                         json.dumps({'payload': {'controller': controller, 'cycle': {'completed_shops': 0}}}))
        for number in range(images):
            archive.writestr(base + 'images/capture-%06d.png' % (number + 1), b'png%d' % number)
    return stream.getvalue()


def campaign_zip(campaign_id, revision, last=None, runs=()):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('campaign-index.json', json.dumps({
            'campaign_id': campaign_id, 'revision': revision, 'state': 'stopped', 'stop_reason': 'unknown',
            'runs': [{'run_id': r, 'index': i, 'outcome': 'unknown', 'controller_reason': 6, 'moves': 3,
                      'restarts': 1} for i, r in enumerate(runs)]}))
        if last is not None:
            archive.writestr('last-run/test-126-%s.zip' % last[0], last[1])
    return stream.getvalue()


SESSION = '20261212T113000Z'


def session_zip(name=SESSION, schema='necrogold-field-session-v1', runs=((RUN_A, 'unknown', 'whole'),)):
    """The session ZIP of a returned folder (necroprobe/field_session.py)."""
    record = {'schema': schema, 'session': name, 'client': {'test': 144, 'build': 5027, 'product': 'ab' * 32},
              'closed_by': 'user', 'executions': [{'number': 1, 'campaigns': [{
                  'campaign_id': RUN_A, 'revision': 7,
                  'runs': [{'run_id': r, 'outcome': o, 'returned': m} for r, o, m in runs]}]}]}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('console/console-01.txt', 'TEST-126: ...\n')
        archive.writestr('campaigns/%s-r7.json' % RUN_A, json.dumps({'campaign_id': RUN_A, 'revision': 7}))
        archive.writestr('session.json', json.dumps(record))
    return stream.getvalue()


class DeviceDataToolTests(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory()
        self.addCleanup(self.holder.cleanup)
        self.work = Path(self.holder.name)
        self.data = self.work / 'data'
        self.data.mkdir()
        self.inbox = self.work / 'in'
        self.inbox.mkdir()

    def put(self, name, raw):
        path = self.inbox / name
        path.write_bytes(raw)
        return path

    def test_a_run_and_its_campaign_copy_are_stored_once_with_a_summary(self):
        raw = run_zip(RUN_A)
        files = [self.put('1234abcd-test-126-campaign-%s-r7' % RUN_A, campaign_zip(RUN_A, 7, (RUN_A, raw), [RUN_A])),
                 self.put('test-126-%s.zip' % RUN_A, raw)]
        report = device_data.add(self.data, 'test143', files, note='first shop', received='2026-12-12', build=5025)
        index = json.loads((self.data / 'index.json').read_text())
        row = index['runs'][RUN_A]
        self.assertEqual((row['file'], row['sha256'], row['bytes']),
                         ('runs/test143/test-126-%s.zip' % RUN_A, device_data.sha256(raw), len(raw)))
        self.assertEqual((row['moves'], row['restarts'], row['reason'], row['trace'], row['images']),
                         (3, 1, 'capture', True, 2))
        self.assertEqual((self.data / row['file']).read_bytes(), raw)
        campaign = index['campaigns'][RUN_A + '-r7']
        self.assertEqual((campaign['last_run'], [r['run_id'] for r in campaign['runs']]), (RUN_A, [RUN_A]))
        self.assertEqual(index['tests']['test143'], {'received': '2026-12-12', 'note': 'first shop', 'build': 5025})
        self.assertEqual(sum('stored run' in line for line in report), 1)
        self.assertEqual(device_data.verify(self.data), [])
        text = (self.data / 'README.md').read_text()
        self.assertIn(RUN_A[:8], text)
        self.assertIn('## TEST143 (received 2026-12-12, device build 5025)', text)

    def test_a_received_build_moves_the_shipped_received_list_forward_only(self):
        listed = self.work / 'received.json'
        listed.write_text(json.dumps({'schema': 'necrogold-received-v1', 'through_build': 5025,
                                      'through_test_without_build': 138}))
        raw = run_zip(RUN_A)
        device_data.add(self.data, 'test144', [self.put('test-126-%s.zip' % RUN_A, raw)], build=5029,
                        received_list=listed)
        self.assertEqual(5029, json.loads(listed.read_text())['through_build'])
        device_data.add(self.data, 'test144', [self.put('test-126-%s.zip' % RUN_A, raw)], build=5017,
                        received_list=listed)
        self.assertEqual({'schema': 'necrogold-received-v1', 'through_build': 5029, 'through_test_without_build': 138},
                         json.loads(listed.read_text()), 'an older build never moves it back')

    def test_adding_the_same_files_again_changes_nothing(self):
        files = [self.put('test-126-%s.zip' % RUN_A, run_zip(RUN_A))]
        device_data.add(self.data, 'test143', files, received='2026-12-12')
        before = {p.relative_to(self.data).as_posix(): p.read_bytes() for p in self.data.rglob('*') if p.is_file()}
        report = device_data.add(self.data, 'test143', files)
        after = {p.relative_to(self.data).as_posix(): p.read_bytes() for p in self.data.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(report, ['same   run %s (run ZIP %s)' % (RUN_A[:8], device_data.sha256(files[0].read_bytes())[:12])])

    def test_a_campaign_whose_last_run_was_not_received_alone_supplies_the_run(self):
        raw = run_zip(RUN_B, trace=False)
        device_data.add(self.data, 'test142', [self.put('test-126-campaign-%s-r3.zip' % RUN_B,
                                                        campaign_zip(RUN_B, 3, (RUN_B, raw), [RUN_B]))])
        row = json.loads((self.data / 'index.json').read_text())['runs'][RUN_B]
        self.assertEqual((row['sha256'], row['trace']), (device_data.sha256(raw), False))
        self.assertTrue(row['origin'].startswith('last run of campaign ZIP '))

    def test_other_bytes_for_a_stored_run_or_a_wrong_file_are_refused_without_writing(self):
        device_data.add(self.data, 'test143', [self.put('test-126-%s.zip' % RUN_A, run_zip(RUN_A))])
        before = (self.data / 'index.json').read_bytes()
        cases = {
            'other bytes': self.put('x-test-126-%s.zip' % RUN_A, run_zip(RUN_A, moves=9)),
            'campaign copy differs': self.put('test-126-campaign-%s-r2.zip' % RUN_A,
                                              campaign_zip(RUN_A, 2, (RUN_A, run_zip(RUN_A, moves=8)), [RUN_A])),
            'session names another run': self.put('test-126-%s.zip' % RUN_B, run_zip(RUN_B, session_run=RUN_A)),
            'not a zip': self.put('test-126-%s.zip' % ('c' * 32), b'plain'),
            'unknown name': self.put('notes.zip', run_zip(RUN_A)),
            'campaign id differs': self.put('test-126-campaign-%s-r2.zip' % ('d' * 32), campaign_zip(RUN_A, 2)),
        }
        for name, path in cases.items():
            with self.subTest(name):
                with self.assertRaises(device_data.DataError):
                    device_data.add(self.data, 'test143', [path])
                self.assertEqual((self.data / 'index.json').read_bytes(), before)
        self.assertEqual(sorted(p.name for p in (self.data / 'runs/test143').iterdir()), ['test-126-%s.zip' % RUN_A])

    def test_one_refused_file_in_a_batch_leaves_the_store_untouched(self):
        good = self.put('test-126-%s.zip' % RUN_A, run_zip(RUN_A))
        bad = self.put('test-126-campaign-%s-r2.zip' % RUN_B, campaign_zip(RUN_A, 2))
        with self.assertRaises(device_data.DataError):
            device_data.add(self.data, 'test143', [good, bad])
        self.assertEqual([p for p in self.data.rglob('*') if p.is_file()], [])

    def test_verify_reports_changed_missing_and_unlisted_files(self):
        device_data.add(self.data, 'test143', [self.put('test-126-%s.zip' % RUN_A, run_zip(RUN_A)),
                                                self.put('test-126-%s.zip' % RUN_B, run_zip(RUN_B))])
        (self.data / ('runs/test143/test-126-%s.zip' % RUN_A)).write_bytes(run_zip(RUN_A, moves=7))
        (self.data / ('runs/test143/test-126-%s.zip' % RUN_B)).unlink()
        (self.data / 'runs/test143/extra.bin').write_bytes(b'x')
        problems = device_data.verify(self.data)
        self.assertEqual(sorted(problem.split(': ', 1)[1] for problem in problems),
                         ['bytes differ from the index', 'missing', 'not in the index'])

    def returned_folder(self, session=None):
        folder = self.inbox / SESSION
        folder.mkdir()
        (folder / ('test-126-%s.zip' % RUN_A)).write_bytes(run_zip(RUN_A))
        (folder / ('session-%s.zip' % SESSION)).write_bytes(session or session_zip(
            runs=((RUN_B, 'negative', 'records'), (RUN_A, 'unknown', 'whole'))))
        return folder

    def test_a_returned_folder_stores_its_run_zips_and_its_session_archive(self):
        folder = self.returned_folder()
        try:
            report = device_data.add(self.data, 'test144', [folder], received='2026-12-14')
        except Exception as error:  # a folder is one of the things add takes
            report = error
        self.assertIsInstance(report, list, report)
        index = json.loads((self.data / 'index.json').read_text())
        self.assertEqual([RUN_A], sorted(index['runs']))
        raw = (folder / ('session-%s.zip' % SESSION)).read_bytes()
        row = index['sessions'][SESSION]
        self.assertEqual({'test': 'test144', 'file': 'sessions/test144/session-%s.zip' % SESSION,
                          'sha256': device_data.sha256(raw), 'bytes': len(raw),
                          'client': {'test': 144, 'build': 5027, 'product': 'ab' * 32}, 'closed_by': 'user',
                          'runs': [{'run_id': RUN_B, 'outcome': 'negative', 'returned': 'records'},
                                   {'run_id': RUN_A, 'outcome': 'unknown', 'returned': 'whole'}]}, row)
        self.assertEqual(raw, (self.data / row['file']).read_bytes())
        self.assertIn('stored session %s %s' % (SESSION, row['file']), report)
        self.assertEqual([], device_data.verify(self.data))
        self.assertIn(SESSION, (self.data / 'README.md').read_text())
        self.assertIn('same   session %s' % SESSION, device_data.add(self.data, 'test144', [folder]))
        (self.data / 'sessions/test144/extra.zip').write_bytes(b'x')
        self.assertEqual(['sessions/test144/extra.zip: not in the index'], device_data.verify(self.data))

    def test_a_session_archive_that_is_not_one_is_refused_without_writing(self):
        cases = {'another schema': session_zip(schema='other'), 'another session': session_zip(name='20261212T120000Z'),
                 'no record': campaign_zip(RUN_A, 7)}
        for name, raw in cases.items():
            with self.subTest(name):
                folder = self.returned_folder(raw)
                try:
                    device_data.add(self.data, 'test144', [folder])
                    raised = None
                except Exception as error:
                    raised = error
                finally:
                    for path in folder.iterdir():
                        path.unlink()
                    folder.rmdir()
                self.assertIsInstance(raised, device_data.DataError)
                self.assertIn('session', str(raised))
                self.assertEqual([], [p for p in self.data.rglob('*') if p.is_file()])

    def test_the_test_number_and_the_data_directory_are_checked(self):
        self.assertEqual(device_data.test_name('143'), 'test143')
        self.assertEqual(device_data.test_name('TEST143'), 'test143')
        for value in ('14', 'abc', '1433', 'test-143'):
            with self.subTest(value), self.assertRaises(device_data.DataError):
                device_data.test_name(value)
        with self.assertRaises(device_data.DataError):
            device_data.data_directory(str(self.work / 'absent'))

    def test_a_data_directory_inside_this_public_repository_is_refused(self):
        # Review of 2026-12-13: --data . (or NECROGOLD_DATA into the checkout)
        # would have written raw device ZIPs into the public repository.
        for inside in (ROOT, ROOT / 'docs', ROOT / 'tools'):
            with self.subTest(str(inside)), self.assertRaises(device_data.DataError) as caught:
                device_data.data_directory(str(inside))
            self.assertIn('public repository', str(caught.exception))
        self.assertEqual(self.data, device_data.data_directory(str(self.data)))


class ZipSizeTests(unittest.TestCase):
    def test_a_run_zip_larger_than_64_mib_is_read_and_one_github_refuses_is_not(self):
        # TEST146 adds the run's trace parts to its ZIP. GitHub refuses a
        # file over 100 MiB, so a ZIP is kept only below that.
        try:
            device_data.open_zip(b'x' * (70 * 1024 * 1024), 'big')
        except device_data.DataError as error:
            self.assertNotIn('larger than', str(error))
        with self.assertRaisesRegex(device_data.DataError, 'larger than'):
            device_data.open_zip(b'x' * (100 * 1024 * 1024), 'too big')


if __name__ == '__main__':
    unittest.main()
