"""tools/device_report.py: one line per returned run, read from its terminal record.

The records here are synthetic and carry only the fields the report reads, in
the layout of a device run ZIP (test-126/cycle-<run>/records/...).
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import device_report as dr  # noqa: E402

SECOND = 1000000000
ENVIRONMENT = {'schema': 'ngg2-environment-v1', 'os': 'iOS 18.6', 'machine': 'iPhone16,2', 'processors': 6,
               'physical_memory': 8 * 1024 ** 3, 'uptime_ns': 5 * SECOND, 'thermal_state': 'fair',
               'low_power': False, 'bundle_version': '5027'}


def terminal(run, *, outcome='negative', reason='goods', restarts=2, moves=10, environment=True, trace=False,
             whole=None):
    start = 100 * SECOND
    controller = {'reason_name': reason, 'restarts': restarts, 'moves': moves, 'inputs': moves + restarts,
                  'goods': 1 if outcome != 'unknown' else 0, 'started_ns': start,
                  'walk_started_ns': start + 2 * SECOND, 'first_move_ns': start + 3 * SECOND,
                  'ended_ns': start + 23 * SECOND, 'capture_count': 120, 'accepted_frames': 110,
                  'discarded_frames': 10, 'stop_detail': {'stage': 'cycle_observe', 'valid': True},
                  'events': [{'kind': 4, 'begin_ns': start + i * SECOND, 'end_ns': start + i * SECOND + (i + 1) * 10000000}
                             for i in range(4)] + [{'kind': 3, 'begin_ns': start, 'end_ns': start + 300000000}]}
    if environment:
        controller['environment'] = dict(ENVIRONMENT)
    if trace:
        controller['trace'] = {'schema': 'ngg2-replay-trace-v1', 'raw_bytes': 10, 'compressed_bytes': 5}
    if whole is not None:
        controller['trace_parts'] = dict({'schema': 'ngg2-trace-parts-v1', 'complete': True, 'parts': 7,
                                          'broken': False, 'failed': False, 'limit_stop': False,
                                          'compressed_bytes': 300000, 'records': []}, **whole)
    return {'schema': 'ngg2-cycle-record-v1', 'kind': 'terminal', 'run_id': run,
            'payload': {'controller': controller, 'cycle': {'outcome': outcome, 'coverage': 'complete'}}}


def run_zip(folder, run, record, *, revision='native-irregular-v1', profile='normal-1-1-irregular-v1'):
    path = Path(folder) / ('test-126-%s.zip' % run)
    base = 'test-126/cycle-%s/' % run
    with zipfile.ZipFile(path, 'w') as archive:
        if record is not None:
            archive.writestr(base + 'records/record-0002-terminal.json', json.dumps(record))
        archive.writestr(base + 'archive-journal.json', json.dumps({'revision': revision, 'profile': profile}))
        archive.writestr(base + 'native-manifest.json', json.dumps({'profile': profile}))
    return path


class DeviceReportTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def test_a_run_reports_result_reason_counts_and_times(self):
        run = 'a' * 32
        row = dr.read_run(run_zip(self.root, run, terminal(run)))
        self.assertEqual(run, row['run_id'])
        self.assertEqual('negative', row['outcome'])
        self.assertEqual('goods', row['reason'])
        self.assertTrue(row['reached'])
        self.assertEqual((2, 10), (row['restarts'], row['moves']))
        self.assertAlmostEqual(23.0, row['seconds'])
        self.assertAlmostEqual(3.0, row['to_first_move'])
        self.assertAlmostEqual(2.1, row['seconds_per_move'])  # (23 - 2) s of walking / 10 moves
        self.assertAlmostEqual(0.025, row['move_ack_mean'])  # 10, 20, 30, 40 ms
        self.assertAlmostEqual(0.04, row['move_ack_max'])
        self.assertEqual((120, 10), (row['captures'], row['discarded']))
        self.assertEqual('5027', row['build'])
        self.assertEqual('iPhone16,2', row['environment']['machine'])

    def test_unknown_or_stopped_runs_do_not_count_as_reached(self):
        for outcome, reason in (('unknown', 'screen'), ('unknown', 'goods')):
            with self.subTest(outcome=outcome, reason=reason):
                run = ('b' if reason == 'screen' else 'c') * 32
                row = dr.read_run(run_zip(self.root, run, terminal(run, outcome=outcome, reason=reason)))
                self.assertFalse(row['reached'])
        run = 'd' * 32
        record = terminal(run)
        del record['payload']['cycle']
        self.assertEqual('none', dr.read_run(run_zip(self.root, run, record))['outcome'])

    def test_a_run_without_environment_is_marked_and_has_no_build(self):
        run = 'e' * 32
        row = dr.read_run(run_zip(self.root, run, terminal(run, environment=False)))
        self.assertIsNone(row['environment'])
        self.assertIsNone(row['build'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root)]))
        self.assertIn('environment', out.getvalue())
        self.assertIn('なし', out.getvalue())

    def test_differing_builds_or_revisions_are_warned_about(self):
        first, second = 'f' * 32, '1' * 32
        run_zip(self.root, first, terminal(first))
        other = terminal(second)
        other['payload']['controller']['environment']['bundle_version'] = '5025'
        run_zip(self.root, second, other)
        rows = dr.collect([self.root])
        self.assertEqual(sorted([first, second]), sorted(row['run_id'] for row in rows))
        warnings = dr.warnings(rows)
        self.assertTrue(any('5025' in line and '5027' in line for line in warnings), warnings)
        third = '2' * 32
        run_zip(self.root, third, terminal(third), revision='native-irregular-v2')
        self.assertTrue(any('native-irregular-v2' in line for line in dr.warnings(dr.collect([self.root]))))

    def test_the_summary_counts_reached_runs_and_totals(self):
        for run, outcome, reason in (('3' * 32, 'negative', 'goods'), ('4' * 32, 'target', 'goods'),
                                     ('5' * 32, 'unknown', 'screen')):
            run_zip(self.root, run, terminal(run, outcome=outcome, reason=reason))
        summary = dr.summary(dr.collect([self.root]))
        self.assertEqual((2, 3), (summary['reached'], summary['runs']))
        self.assertEqual({'goods': 2, 'screen': 1}, summary['reasons'])
        self.assertEqual(6, summary['restarts'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root), '--json']))
        data = json.loads(out.getvalue())
        self.assertEqual(3, len(data['runs']))
        self.assertEqual(2, data['summary']['reached'])

    def test_the_runs_a_returned_session_holds_only_as_records_are_rows_too(self):
        # Review of 2026-12-13: the runs that are not the last of a campaign are
        # inside session-<id>.zip as records; they were left out of the rate.
        last, other = 'a' * 32, 'b' * 32
        run_zip(self.root, last, terminal(last))
        with tempfile.TemporaryDirectory() as elsewhere:
            body = run_zip(elsewhere, other, terminal(other)).read_bytes()
        with zipfile.ZipFile(self.root / 'session-20261213-0900.zip', 'w') as archive:
            archive.writestr('runs/test-126-%s.records.zip' % other, body)
            archive.writestr('session.json', '{}')
        rows = dr.collect([self.root])
        self.assertEqual([last, other], sorted(row['run_id'] for row in rows))
        self.assertFalse([row for row in rows if row.get('error')], rows)

    def app_session(self, runs, pauses, folder=None, storage=None):
        """The session ZIP of the app: (run, when it was written down, during play or not)."""
        rows = [dict({'run_id': run, 'index': n}, **({} if saved is None else {'saved': saved, 'saved_during_play': aside}))
                for n, (run, saved, aside) in enumerate(runs)]
        path = Path(folder or self.root) / 'session-20261224T010203Z.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('session.json', json.dumps({'session': 's', 'executions': [
                {'number': 1, 'campaigns': [{'campaign_id': runs[0][0], 'runs': rows}]}]}))
            archive.writestr('loop/state.json', json.dumps({'pauses': pauses}))
            if storage is not None:
                archive.writestr('loop/storage.json', json.dumps(storage))
        return path

    def test_TEST173_the_storage_of_the_app_and_each_cleaning_are_shown(self):
        run = 'a' * 32
        run_zip(self.root, run, terminal(run))
        cleaning = {'state': 'completed', 'phase': 'done', 'reason': 'none', 'asks': 3, 'retiredRuns': 2,
                    'retiredDirectories': 2, 'retiredBytes': 74857187, 'preservedRuns': 1, 'preservedUnpublished': 0,
                    'preservedUnknown': 1}
        storage = {'schema': 'necro-loop-storage-v1', 'at': 1798000000, 'free': 4200000000, 'unread': 2, 'files': 13000,
                   'bytes': 20150000000, 'allocated': 20160000000, 'complete': True, 'folders': [
                       {'path': 'Library/Application Support/NGG2RetentionHeld', 'entries': 40, 'directories': 1500,
                        'files': 12000, 'bytes': 17800000000, 'allocated': 17800000000,
                        'kinds': {'rgba': {'files': 11900, 'bytes': 17700000000}, 'json': {'files': 100, 'bytes': 100000000}}},
                       {'path': 'Library/Application Support/NecroLoop', 'entries': 6, 'directories': 3, 'files': 300,
                        'bytes': 530000000, 'allocated': 531000000, 'kinds': {'zip': {'files': 105, 'bytes': 400000000}}}]}
        self.app_session([(run, [199.5, 201.5], True)],
                         [{'campaign': run, 'ended': 226.0, 'drained': 226.5, 'collected': 228.0, 'cleaned': 230.25,
                           'freeBefore': 5000000000, 'freeAfter': 4959000000, 'retention': cleaning},
                          {'campaign': run, 'ended': 326.0, 'drained': 326.5, 'collected': 328.0, 'cleaned': 330.25}],
                         storage=storage)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root), '--json']))
        row, = json.loads(out.getvalue())['sessions']
        # The three times of a pause stay what they were: the new facts are beside them.
        self.assertEqual([{'end': 0.5, 'records': 1.5, 'cleaning': 2.25}] * 2, row['pauses'])
        self.assertEqual([{'free_before': 5000000000, 'free_after': 4959000000, 'retention': cleaning}, None], row['cleanings'])
        self.assertEqual(storage, row['storage'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root)]))
        for part in ('掃除1: 空き 5.00GB→4.96GB（-41.0MB）・消した回2（74.9MB）・残した回1（保存前0・不明1）・completed/done/none・問い合わせ3回',
                     'LoopCtrlの中身 20.15GB・ファイル13000個（iPhoneの空き 4.20GB）・見られなかった所2',
                     '17.80GB  Library/Application Support/NGG2RetentionHeld  直下40・フォルダ1500・ファイル12000（rgba 11900個 17.70GB、json 100個 100.0MB）',
                     '530.0MB  Library/Application Support/NecroLoop  直下6・フォルダ3・ファイル300（zip 105個 400.0MB）'):
            self.assertIn(part, out.getvalue())
        self.assertNotIn('掃除2:', out.getvalue())   # the second pause has no such record

    def test_TEST174_a_cleaning_that_kept_what_it_should_have_deleted_says_so(self):
        # Up to build 5058 the answer counted the runs, and only the number of
        # directories told that their files had been put aside instead.
        run = 'a' * 32
        run_zip(self.root, run, terminal(run))
        cleaning = {'state': 'completed', 'phase': 'done', 'reason': 'none', 'asks': 3, 'retiredRuns': 5,
                    'retiredDirectories': 1, 'retiredBytes': 37400000, 'preservedRuns': 0, 'preservedUnpublished': 0,
                    'preservedUnknown': 0}
        self.app_session([(run, [199.5, 201.5], True)],
                         [{'campaign': run, 'ended': 226.0, 'drained': 226.5, 'collected': 228.0, 'cleaned': 230.25,
                           'freeBefore': 5000000000, 'freeAfter': 4959000000, 'retention': cleaning}])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root)]))
        self.assertIn('消した回1（37.4MB）・消さずに取り置いた回4以上・残した回0（保存前0・不明0）', out.getvalue())

    def test_TEST166_a_delay_by_the_saving_during_play_is_shown(self):
        first, second = 'a' * 32, 'b' * 32
        run_zip(self.root, first, terminal(first))
        record = terminal(second)
        controller, start = record['payload']['controller'], 200 * SECOND
        # Four moves of the second run, one a second; the first two while the first run is written down.
        controller['events'] = [{'kind': 4, 'not_before_ns': start + i * SECOND, 'end_ns': start + i * SECOND + 300000000,
                                 'begin_ns': start + i * SECOND + delay * 1000000} for i, delay in enumerate((4, 6, 1, 2))] + [
            {'kind': 4, 'not_before_ns': start + 9 * SECOND, 'begin_ns': 0, 'end_ns': start + 9 * SECOND}]  # never sent
        run_zip(self.root, second, record)
        self.app_session([(first, [199.5, 201.5], True), (second, [230.0, 231.0], False)],
                         [{'campaign': first, 'ended': 226.0, 'drained': 226.5, 'collected': 228.0, 'cleaned': 230.25}])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root), '--json']))
        row, = json.loads(out.getvalue())['sessions']
        self.assertEqual((1, 1, [2.0]), (row['saved_during_play'], row['saved_in_a_pause'], row['saving_seconds']))
        self.assertEqual((2, 0.006), (row['sends_while_saving']['count'], row['sends_while_saving']['max']))
        self.assertEqual((2, 0.002), (row['sends_otherwise']['count'], row['sends_otherwise']['max']))
        self.assertEqual([{'end': 0.5, 'records': 1.5, 'cleaning': 2.25}], row['pauses'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, dr.main([str(self.root)]))
        for part in ('遊んでいる間に保存1回（1回 2.0s、最長2.0s）・止まって保存1回', '保存中: 2歩 中央6.0ms 90%6.0ms 最大6.0ms',
                     'それ以外: 2歩 中央2.0ms', '周の間の待ち 4.2s（終わり0.5・記録1.5・掃除2.2）'):
            self.assertIn(part, out.getvalue())

    def test_TEST166_a_session_before_the_saving_during_play_has_no_such_lines(self):
        run = 'a' * 32
        run_zip(self.root, run, terminal(run))
        path = self.app_session([(run, None, None)], [])
        self.assertEqual([], dr.saving([self.root], dr.collect([self.root])))
        path.write_bytes(b'no zip')
        row, = dr.saving([path], [])
        self.assertIn('BadZipFile', row['error'])
        self.assertIn('読めない', dr.saving_text([row])[0])

    def test_the_tools_start_in_isolated_mode_as_untrusted_zips_are_read(self):
        # python3 -I leaves the script's folder off sys.path; the tools import
        # their sibling (run_sources) all the same.
        import subprocess
        for name in ('device_report.py', 'replay_trace.py'):
            with self.subTest(name):
                done = subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / name), '--help'],
                                      capture_output=True, text=True, cwd=str(self.root))
                self.assertEqual(0, done.returncode, done.stderr)

    def test_a_zip_without_terminal_record_is_reported_not_fatal(self):
        run_zip(self.root, '6' * 32, None)
        run = '7' * 32
        run_zip(self.root, run, terminal(run))
        rows = dr.collect([self.root])
        broken = [row for row in rows if row.get('error')]
        self.assertEqual(1, len(broken))
        self.assertIn('terminal', broken[0]['error'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(1, dr.main([str(self.root)]))
        self.assertIn('6' * 32, out.getvalue())

    def test_TEST164_the_cracked_walls_of_a_run_are_reported(self):
        run = '4' * 32
        record = terminal(run)
        crack = {'kind': 'brick', 'x': 1, 'y': 3, 'score': 912, 'phase': 1, 'capture_id': 124}
        record['payload']['controller']['crack'] = {
            'schema': 'ngg2-crack-v2', 'records': [crack, dict(crack, kind='dirt', x=-3, y=0, capture_id=310)]}
        row = dr.read_run(run_zip(self.root, run, record))
        self.assertEqual(['brick(1,3)@124', 'dirt(-3,0)@310'], row['cracks'])
        self.assertIn('割れ目=brick(1,3)@124 dirt(-3,0)@310', dr.text([row]))
        # The first version's record (TEST163) held one report beside its schema.
        record['payload']['controller']['crack'] = dict(crack, schema='ngg2-crack-v1', valid=True)
        row = dr.read_run(run_zip(self.root, run, record))
        self.assertEqual(['brick(1,3)@124'], row['cracks'])
        for odd in (None, [], {'records': [None]}, {'records': 3}):
            record['payload']['controller']['crack'] = odd
            row = dr.read_run(run_zip(self.root, run, record))
            self.assertEqual([], row['cracks'])
            self.assertNotIn('割れ目=', dr.text([row]))

    def test_trace_presence_is_reported(self):
        run = '8' * 32
        self.assertTrue(dr.read_run(run_zip(self.root, run, terminal(run, trace=True)))['trace'])
        run = '9' * 32
        self.assertFalse(dr.read_run(run_zip(self.root, run, terminal(run)))['trace'])


    def test_the_whole_run_record_is_reported(self):
        # TEST146: the terminal names the run's trace parts from the controller's creation.
        run = '1' * 32
        row = dr.read_run(run_zip(self.root, run, terminal(run, whole={})))
        self.assertEqual('完全(区切り7件)', row['whole'])
        self.assertIn('全体=完全(区切り7件)', dr.text([row]))
        self.assertEqual([], [line for line in dr.warnings([row]) if '全体' in line])

    def test_an_incomplete_whole_run_record_is_reported_and_warned(self):
        run = '2' * 32
        row = dr.read_run(run_zip(self.root, run, terminal(run, whole={'complete': False, 'failure': 'trace_no_room'})))
        self.assertEqual('不完全(trace_no_room)', row['whole'])
        self.assertTrue(any(run in line and '制御の記録（全体）が不完全' in line for line in dr.warnings([row])))

    def test_a_run_before_test146_has_no_whole_run_record(self):
        run = '3' * 32
        row = dr.read_run(run_zip(self.root, run, terminal(run, trace=True)))
        self.assertIsNone(row['whole'])
        self.assertIn('全体=なし', dr.text([row]))


if __name__ == '__main__':
    unittest.main()
