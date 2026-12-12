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

    def test_the_test_number_and_the_data_directory_are_checked(self):
        self.assertEqual(device_data.test_name('143'), 'test143')
        self.assertEqual(device_data.test_name('TEST143'), 'test143')
        for value in ('14', 'abc', '1433', 'test-143'):
            with self.subTest(value), self.assertRaises(device_data.DataError):
                device_data.test_name(value)
        with self.assertRaises(device_data.DataError):
            device_data.data_directory(str(self.work / 'absent'))


if __name__ == '__main__':
    unittest.main()
