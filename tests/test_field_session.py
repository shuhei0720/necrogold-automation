"""The device-test session (run.sh): an outer layer around test_126_retained.sh.

Every test runs the real module against a throwaway folder with a stand-in
for test_126_retained.sh that prints, places prepared ZIPs in runtime/ and
exits as told.  Nothing here talks to a device.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from necroprobe import field_session  # noqa: E402

CHILD = r'''
import json, os, shutil, signal, subprocess, sys, time
root = os.path.dirname(os.path.abspath(__file__))
calls = os.path.join(root, 'calls')
number = int(open(calls).read()) + 1 if os.path.exists(calls) else 1
with open(calls, 'w') as handle:
    handle.write(str(number))
with open(os.path.join(root, 'argv-%d.json' % number), 'w') as handle:
    json.dump({'argv': sys.argv[1:], 'unbuffered': os.environ.get('PYTHONUNBUFFERED'),
               'stdin': [os.fstat(0).st_dev, os.fstat(0).st_ino]}, handle)
plan = json.load(open(os.path.join(root, 'plan.json')))
step = plan[number - 1] if number <= len(plan) else {'exit': 9}
def place():
    staged = os.path.join(root, 'staged', str(number))
    if os.path.isdir(staged):
        for base, _dirs, files in os.walk(staged):
            for name in files:
                source = os.path.join(base, name)
                relative = os.path.relpath(source, staged)
                target = os.path.join(root, relative)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.copyfile(source, target)
if step.get('trap'):
    def stop(_signal, _frame):
        with open(os.path.join(root, 'trapped'), 'w') as handle:
            handle.write('yes')
        time.sleep(step.get('collect', 0.3))
        place()
        print('処理を停止しました。', flush=True)
        sys.exit(130)
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
for line in step.get('print', []):
    print(line, flush=True)
if step.get('raw'):
    os.write(1, bytes.fromhex(step['raw']))
if step.get('stderr'):
    print(step['stderr'], file=sys.stderr, flush=True)
if step.get('orphan'):
    subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(%r)' % step['orphan']])
if step.get('trap'):
    with open(os.path.join(root, 'ready'), 'w') as handle:
        handle.write('yes')
    time.sleep(step.get('wait', 30))
place()
sys.exit(step.get('exit', 0))
'''

PNG = b'\x89PNG\r\n\x1a\n' + b'image' * 500


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def run_zip(run_id, *, images=2, reason=17, trace=True, crack=None, terminals=1, paused=1, terminal=None, pad=0):
    """Bytes of a run ZIP shaped like the ones the client publishes."""
    base = 'test-126/cycle-%s/' % run_id
    body = io.BytesIO()
    with zipfile.ZipFile(body, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(base + 'archive-journal.json', json.dumps({'run_id': run_id}))
        archive.writestr(base + 'native-manifest.json', json.dumps({'input_state': 0}))
        archive.writestr(base + 'records/record-0000-session.json',
                         json.dumps({'run_id': run_id, 'provenance': {'clock_id': 'c'}}))
        controller = {'reason': reason, 'trace': {'calls': list(range(50))} if trace else None}
        if crack is not None:
            controller['crack'] = crack
        if paused is not None:
            controller['paused'] = paused
        text = json.dumps({'payload': {'controller': controller}, 'pad': ' ' * pad}) if terminal is None else terminal
        for number in range(terminals):
            archive.writestr(base + 'records/record-%04d-terminal.json' % (2 + number), text)
        for number in range(images):
            archive.writestr(base + 'records/record-%04d-frame.json' % (513 + number), json.dumps({'capture_id': number}))
            archive.writestr(base + 'images/capture-%06d.png' % number, PNG + bytes([number]))
    return body.getvalue()


def row(run_id, index, raw, outcome, *, reason=17, moves=5, restarts=1, stop='unknown', verified=True,
        diagnostic=False):
    return {'run_id': run_id, 'index': index, 'predecessor_id': None, 'escrow_sha256': None,
            'archive_name': 'test-126-%s.zip' % run_id, 'archive_sha256': sha256(raw), 'archive_bytes': len(raw),
            'outcome': outcome, 'assessment_adopted': outcome in ('target', 'candidate', 'unknown'),
            'stop_reason': stop, 'controller_reason': reason, 'restarts': restarts, 'moves': moves,
            'verified': verified, 'diagnostic_only': diagnostic, 'verification_error': None,
            'diagnostic_collection': None}


def identifier(text):
    return hashlib.md5(text.encode()).hexdigest()


class Folder(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix='field-session-')
        self.addCleanup(self.holder.cleanup)
        self.root = Path(self.holder.name).resolve() / 'necrogold-automation'
        self.root.mkdir()
        self.spool = self.root / 'spool'  # the stand-in writes the client's campaign ledger here
        (self.root / 'fake_child.py').write_text(CHILD)
        (self.root / 'test_126_retained.sh').write_text(
            '#!/bin/sh\nexec %s "$(dirname "$0")/fake_child.py" "$@"\n' % sys.executable)
        (self.root / 'release').mkdir()
        (self.root / 'release/request.json').write_text(json.dumps({'test': 143, 'build': 5027}))
        self.plan = []
        self.said = []
        self.relay = io.BytesIO()
        # The session must set this itself; a developer's shell may already have it.
        inherited = os.environ.pop('PYTHONUNBUFFERED', None)
        if inherited is not None:
            self.addCleanup(os.environ.__setitem__, 'PYTHONUNBUFFERED', inherited)

    def ledger(self, name, rows=(), *, revision=30, stop='unknown', start_intent=True, collection_complete=True,
               recovery_ids=(), state='stopped', index_source='live', native=None):
        return {'schema': 'necroprobe-continuous-campaign126-v1', 'campaign_id': identifier(name),
                'revision': revision, 'mode': 'continuous_until_target', 'state': state,
                'start_intent': start_intent, 'cancel_intent': False, 'complete': collection_complete,
                'collection_complete': collection_complete, 'stop_reason': stop, 'native_status': native,
                'runs': list(rows), 'last_error': None, 'recovery_ids': list(recovery_ids), 'index_source': index_source}

    def leave_ledger(self, call, ledger):
        """The client's ledger as the child's call leaves it (call None: as it is before the session)."""
        target = self.spool if call is None else self.root / 'staged' / str(call) / 'spool'
        target.mkdir(parents=True, exist_ok=True)
        (target / 'continuous-campaign.json').write_text(json.dumps(ledger, sort_keys=True))

    def campaign(self, call, name, outcomes, *, revision=30, stop='unknown', place_runs=True, recovery_ids=(),
                 index_source='live', native=None, last=None, collection_complete=True, last_zip=None):
        """Stage a collected campaign for the child's call: run ZIPs, the bundle and the ledger it leaves."""
        campaign_id = identifier(name)
        staged = self.root / 'staged' / str(call) / 'runtime'
        staged.mkdir(parents=True, exist_ok=True)
        rows, bodies = [], {}
        for index, outcome in enumerate(outcomes):
            run_id = campaign_id if index == 0 else identifier('%s-%d' % (name, index))
            reason = 14 if outcome == 'negative' else 17
            if last_zip is not None and index == len(outcomes) - 1:
                reason = last_zip.get('reason', reason)
                raw = run_zip(run_id, **last_zip)
            else:
                raw = run_zip(run_id, reason=reason)
            bodies[run_id] = raw
            rows.append(row(run_id, index, raw, outcome, reason=reason,
                            stop='handoff_unavailable' if outcome == 'negative' else stop))
            if place_runs:
                (staged / ('test-126-%s.zip' % run_id)).write_bytes(raw)
        rows[-1].update(last or {})
        ledger = self.ledger(name, rows, revision=revision, stop=stop, recovery_ids=recovery_ids,
                             index_source=index_source, native=native, collection_complete=collection_complete)
        bundle = io.BytesIO()
        with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('campaign-index.json', json.dumps(ledger, sort_keys=True))
            archive.writestr('last-run/' + rows[-1]['archive_name'], bodies[rows[-1]['run_id']])
        (staged / ('test-126-campaign-%s-r%d.zip' % (campaign_id, revision))).write_bytes(bundle.getvalue())
        self.leave_ledger(call, ledger)
        return ledger, bodies

    def write_plan(self):
        (self.root / 'plan.json').write_text(json.dumps(self.plan))

    def session(self, answers, **options):
        self.write_plan()
        answers = list(answers)

        ended = []

        def ask(prompt):
            self.said.append(prompt)
            if not answers:
                ended.append(prompt)
                # A session that goes on after the end of input would start the game unattended, for ever.
                if len(ended) > 8:
                    raise AssertionError('the session keeps asking after the end of input: %r' % ended[-3:])
                return None  # end of input
            return answers.pop(0)

        self.left = answers
        options.setdefault('home', self.root.parent / 'home')
        return field_session.Session(self.root, ask=ask, say=self.said.append, relay=self.relay,
                                     spool=self.spool, clock=lambda: '20261212T113000Z', **options)

    def text(self):
        return '\n'.join(str(line) for line in self.said)

    def calls(self):
        path = self.root / 'calls'
        return int(path.read_text()) if path.exists() else 0

    def returned(self):
        return self.root / 'runtime/return/20261212T113000Z'

    def journal(self):
        return json.loads((self.root / 'runtime/session/20261212T113000Z/session.json').read_text())

    def session_zip(self):
        return zipfile.ZipFile(self.returned() / 'session-20261212T113000Z.zip')


CRACK = {'kind': 'brick', 'x': 3, 'y': -1, 'score': 968, 'capture_id': 1, 'prefix': 4, 'at_ns': 123456789,
         'phase': 5}


def cracks(*records):
    return {'schema': 'ngg2-crack-v2', 'records': list(records)}


class CrackRestarts(Folder):
    """TEST164: every cracked wall a run left its level for is listed, and its judged image is returned."""

    def lap(self, last, reason=17):
        self.campaign(1, 'a', ['negative', 'unknown'], last_zip=dict(reason=reason, crack=last))
        self.plan.append({'print': ['TEST-126: 全周の保存・照合が完了しました。', '停止理由: unknown。']})
        self.assertEqual(0, self.session(['3', 'q']).run())
        return self.text()

    def readings(self, crack, **zipped):
        return field_session.crack_readings(self.archive(crack, **zipped))

    def archive(self, crack, **zipped):
        path = self.root / 'one.zip'
        path.write_bytes(run_zip(identifier('one'), crack=crack, **zipped))
        return path

    def test_every_restart_is_listed_with_the_wall_the_cell_and_the_image(self):
        text = self.lap(cracks(dict(CRACK, capture_id=9), dict(CRACK, kind='dirt', x=-2, y=0)))
        run = self.said.index('  2回目: 停止（理由 screen）（歩数5・リスタート1）')
        self.assertEqual(
            ['    割れた壁を見つけました（すぐリスタートする壁）: 1番硬い壁（自分のマスから右へ3マス・上へ1マス）、画像はZIPにありません',
             '    割れた壁を見つけました（すぐリスタートする壁）: 土壁（自分のマスから左へ2マス）、画像 capture-000001.png'],
            self.said[run + 1:run + 3])
        self.assertEqual(2, text.count('割れた壁'), 'a run without a crack has no line')
        self.assertNotIn('教えてください', text)

    def test_a_run_that_went_on_to_the_goods_is_listed_too(self):
        self.campaign(1, 'a', ['negative'], last_zip=dict(reason=14, crack=cracks(CRACK)))
        self.plan.append({'print': ['TEST-126: 全周の保存・照合が完了しました。', '停止理由: unknown。']})
        self.assertEqual(0, self.session(['', 'q']).run())
        run = self.said.index('  1回目: 商品を確認（対象なし）→ 次の回へ（歩数5・リスタート1）')
        self.assertIn('1番硬い壁（自分のマスから右へ3マス・上へ1マス）、画像 capture-000001.png', self.said[run + 1])

    def test_every_direction_and_both_wall_kinds(self):
        cases = ((dict(kind='dirt', x=-1, y=3), '土壁（自分のマスから左へ1マス・下へ3マス）'),
                 (dict(kind='brick', x=0, y=3), '1番硬い壁（自分のマスから下へ3マス）'),
                 (dict(kind='dirt', x=-11, y=0), '土壁（自分のマスから左へ11マス）'),
                 (dict(kind='brick', x=11, y=-5), '1番硬い壁（自分のマスから右へ11マス・上へ5マス）'))
        for change, expected in cases:
            with self.subTest(change=change):
                reading, = self.readings(cracks(dict(CRACK, **change)))
                self.assertEqual(expected, field_session.crack_place(reading))

    def one_entry(self, method, damage):
        """A ZIP whose only entry is a terminal record, stored with ``method`` and then damaged."""
        name = 'test-126/cycle-%s/records/record-0002-terminal.json' % identifier('one')
        body = io.BytesIO()
        with zipfile.ZipFile(body, 'w', method) as archive:
            archive.writestr(name, json.dumps({'payload': {'controller': {'crack': cracks(CRACK)}}}))
        path = self.root / 'damaged.zip'
        path.write_bytes(damage(bytearray(body.getvalue()), len(name)))
        return path

    def test_a_record_that_is_not_a_proper_reading_is_not_shown_as_one(self):
        self.assertEqual([], self.readings(None), 'an app from before the record')
        self.assertEqual([], self.readings(cracks()))
        self.assertEqual(48, len(self.readings(cracks(*[CRACK] * 48))))  # TEST166: 48 restarts
        cases = {'another schema': dict(cracks(CRACK), schema='ngg2-crack-v1'),
                 'no records': {'schema': 'ngg2-crack-v2'}, 'records not a list': dict(cracks(), records={}),
                 'more than the restarts of a run': cracks(*[CRACK] * 49), 'a record not an object': cracks([1]),
                 'not an object': [1, 2]}
        for name, change in {'a stone-mixed wall': dict(kind='cobble'), 'no kind': dict(kind=None),
                             'the player\'s cell': dict(x=0, y=0), 'right of the view': dict(x=12),
                             'below the view': dict(y=5), 'a boolean cell': dict(x=True), 'a text cell': dict(y='-1'),
                             'no capture': dict(capture_id=0), 'a boolean capture': dict(capture_id=True),
                             'a score above one': dict(score=1001), 'a score below zero': dict(score=-1),
                             'left of the view': dict(x=-12), 'above the view': dict(y=-6)}.items():
            cases[name] = cracks(CRACK, dict(CRACK, **change))
        for name, crack in cases.items():
            with self.subTest(case=name):
                self.assertIsNone(self.readings(crack))
        with self.subTest(case='two terminal records'):
            self.assertIsNone(self.readings(cracks(CRACK), terminals=2))
        with self.subTest(case='no terminal record'):
            self.assertIsNone(self.readings(cracks(CRACK), terminals=0))
        for name, text in (('not JSON', '{"payload": '), ('not UTF-8', b'\xff\xfe{}'), ('a list', '[]'),
                           ('no controller', '{"payload": {}}'), ('a controller that is a list', '{"payload": {"controller": []}}'),
                           ('nested too deep', '[' * 100000)):
            with self.subTest(case=name):
                self.assertIsNone(self.readings(cracks(CRACK), terminal=text))
        with self.subTest(case='a record above 16 MiB'):
            self.assertIsNotNone(self.readings(cracks(CRACK), pad=1024))
            self.assertIsNone(self.readings(cracks(CRACK), pad=field_session.MAX_TERMINAL))

        def unsupported(raw, name):
            central = raw.index(b'PK\x01\x02')
            raw[8:10] = raw[central + 10:central + 12] = b'\x63\x00'
            return bytes(raw)

        def broken_stream(raw, name):
            start = 30 + name
            raw[start:start + 8] = b'\xff' * 8
            return bytes(raw)

        # Review of TEST163 (reading and app, P2-3): these two escaped as RuntimeError and zlib.error.
        with self.subTest(case='a compression method that cannot be read'):
            self.assertIsNone(field_session.crack_readings(self.one_entry(zipfile.ZIP_STORED, unsupported)))
        with self.subTest(case='a damaged compressed stream'):
            self.assertIsNone(field_session.crack_readings(self.one_entry(zipfile.ZIP_DEFLATED, broken_stream)))
        with self.subTest(case='the undamaged one-entry ZIP is read'):
            self.assertIsNotNone(field_session.crack_readings(self.one_entry(zipfile.ZIP_STORED, lambda raw, name: bytes(raw))))
        with self.subTest(case='not a ZIP'):
            path = self.root / 'broken.zip'
            path.write_bytes(b'not a zip')
            self.assertIsNone(field_session.crack_readings(path))
            self.assertIsNone(field_session.crack_readings(self.root / 'absent.zip'))
        with self.subTest(case='the image is not in the ZIP'):
            reading, = self.readings(cracks(dict(CRACK, capture_id=7)))
            self.assertEqual((7, None), (reading['capture_id'], reading['image']))

    def test_an_unreadable_record_says_so_and_the_zip_is_still_returned(self):
        text = self.lap(cracks(dict(CRACK, kind='cobble')))
        self.assertIn('    割れた壁の記録を読めませんでした（ZIPはそのまま返却します）。', self.said)
        self.assertNotIn('割れた壁を見つけました', text)
        self.assertTrue((self.returned() / ('test-126-%s.zip' % identifier('a-1'))).is_file())

    def test_the_judged_images_of_a_run_returned_as_records_are_kept(self):
        """Only the last run of a lap is returned whole; the judged image of an earlier run is still needed."""
        raw = run_zip(identifier('b'), images=3, crack=cracks(CRACK))
        source = self.root / 'whole.zip'
        source.write_bytes(raw)
        whole = zipfile.ZipFile(io.BytesIO(raw))
        copy = zipfile.ZipFile(io.BytesIO(field_session.records_only(source)))
        judged = 'test-126/cycle-%s/images/capture-000001.png' % identifier('b')
        self.assertEqual([name for name in whole.namelist() if not name.endswith('.png') or name == judged],
                         copy.namelist())
        self.assertEqual(whole.read(judged), copy.read(judged))


class Rounds(Folder):
    def test_one_round_is_numbered_and_every_run_is_listed_with_the_reach_rate(self):
        ledger, bodies = self.campaign(1, 'a', ['negative', 'negative', 'unknown'])
        self.plan.append({'print': ['TEST-126: 全周の保存・照合が完了しました。', '停止理由: unknown。']})
        code = self.session(['3', 'q']).run()
        self.assertEqual(0, code)
        self.assertEqual(1, self.calls())
        text = self.text()
        self.assertIn('1周目を開始します', text)
        self.assertIn('1周目の結果', text)
        for line in ('1回目: 商品を確認（対象なし）→ 次の回へ', '2回目: 商品を確認（対象なし）→ 次の回へ',
                     '3回目: 停止（理由 screen）'):
            self.assertIn(line, text)
        self.assertIn('歩数5・リスタート1', text)
        self.assertIn('商品確認まで進んだ回: 2/3', text)
        self.assertIn('TEST143 / build5027', text)
        journal = self.journal()
        self.assertEqual('necrogold-field-session-v1', journal['schema'])
        self.assertEqual({'test': 143, 'build': 5027, 'product': None}, journal['client'])
        self.assertEqual({ledger['campaign_id']: 1}, journal['rounds'])
        self.assertEqual(1, len(journal['executions']))
        first = journal['executions'][0]
        self.assertEqual((1, 0, [3], ledger['campaign_id']),
                         (first['number'], first['exit'], first['scene']['choices'], first['started_campaign']))
        self.assertEqual([r['run_id'] for r in ledger['runs']],
                         [r['run_id'] for r in first['campaigns'][0]['runs']])
        self.assertEqual(['same'] * 3, [r['archive'] for r in first['campaigns'][0]['runs']])
        self.assertEqual(1, first['campaigns'][0]['round'])
        self.assertEqual((None, True), (first['ledger']['before'], first['ledger']['after']['start_intent']))
        # the child's own lines went to the screen and to the copy, unchanged
        self.assertIn('停止理由: unknown。'.encode(), self.relay.getvalue())
        self.assertIn('停止理由: unknown。', (self.root / 'runtime/session/20261212T113000Z/console-01.txt').read_text())

    def test_the_next_round_starts_only_after_enter_and_is_numbered_two(self):
        self.campaign(1, 'a', ['unknown'])
        self.campaign(2, 'b', ['negative', 'target'], stop='target')
        self.plan += [{'print': ['first']}, {'print': ['second']}]
        code = self.session(['2', '', '', 'q']).run()
        self.assertEqual(0, code)
        self.assertEqual(2, self.calls())
        journal = self.journal()
        self.assertEqual([1, 2], [r['number'] for r in journal['executions']])
        self.assertEqual([[2], []], [r['scene']['choices'] for r in journal['executions']])
        text = self.text()
        self.assertLess(text.index('1周目の結果'), text.index('2周目を開始します'))
        self.assertIn('2回目: のろいのゆびわを確認して停止', text)
        self.assertIn('商品確認まで進んだ回: 2/3', text)  # negative and target reached the goods, the first stop did not
        self.assertIn('ゲームを通常1-1のポーズ画面に戻してからEnter', text)
        self.assertEqual('second\n', (self.root / 'runtime/session/20261212T113000Z/console-02.txt').read_text())
        self.assertEqual('user', journal['closed_by'])

    def test_the_end_of_input_closes_the_session_after_the_round(self):
        self.campaign(1, 'a', ['candidate'], stop='candidate')
        self.plan.append({})
        code = self.session([]).run()  # no terminal: one round, no questions answered
        self.assertEqual(0, code)
        self.assertEqual(1, self.calls())
        self.assertIn('1回目: 指輪の候補を保持して停止', self.text())
        self.assertTrue((self.returned() / 'session-20261212T113000Z.zip').is_file())

    def test_after_a_failure_nothing_runs_until_enter_and_the_round_is_completed_by_the_recovery(self):
        ledger, bodies = self.campaign(2, 'a', ['negative', 'unknown'])
        # call 1: the game ran, the collection did not finish; call 2 (after Enter): the client's own recovery
        self.leave_ledger(1, self.ledger('a', collection_complete=False, state='pending'))
        self.plan += [{'print': ['回収は未完了です。今回と未回収の記録を保持しています。'], 'exit': 2},
                      {'print': ['未回収の記録を回収します。今回は新しいゲームを開始しません。']}]
        code = self.session(['4', '', 'q']).run()
        self.assertEqual(0, code)
        self.assertEqual(2, self.calls())
        text = self.text()
        self.assertIn('1周目の記録はまだ回収できていません', text)
        self.assertIn('自動では次へ進みません', text)
        self.assertIn('未回収の記録の回収から始めます', text)
        self.assertIn('1周目の記録を回収しました', text)
        self.assertNotIn('2周目', text)
        self.assertIn('商品確認まで進んだ回: 1/2', text)
        journal = self.journal()
        self.assertEqual([1, None], [e['number'] for e in journal['executions']])
        self.assertEqual([2, 0], [e['exit'] for e in journal['executions']])
        self.assertEqual([4], journal['executions'][0]['scene']['choices'])  # asked once, for the round that was watched
        self.assertIsNone(journal['executions'][1]['scene'])
        self.assertEqual(1, journal['executions'][1]['campaigns'][0]['round'])
        last = ledger['runs'][-1]['run_id']
        self.assertEqual(bodies[last], (self.returned() / ('test-126-%s.zip' % last)).read_bytes())

    def test_a_failure_the_user_does_not_retry_ends_with_the_code_and_returns_the_screen_text(self):
        self.plan += [{'print': ['TEST-126: 未完了 / cycle_prepare_timeout。'], 'exit': 2}, {}]
        code = self.session(['q']).run()
        self.assertEqual(2, code)
        self.assertEqual(1, self.calls())
        text = self.text()
        self.assertIn('完了していません', text)
        self.assertIn('自動では次へ進みません', text)
        self.assertNotIn('止まった場面', text)  # no game was started: nothing to describe
        journal = self.journal()
        self.assertEqual(([None], 'user'), ([e['number'] for e in journal['executions']], journal['closed_by']))
        with self.session_zip() as archive:
            self.assertIn('cycle_prepare_timeout', archive.read('console/console-01.txt').decode())
        self.assertEqual(['session-20261212T113000Z.zip'], [p.name for p in self.returned().iterdir()])

    def test_the_restart_request_of_the_client_is_explained(self):
        self.plan += [{'exit': 4}]
        self.session(['q']).run()
        self.assertIn('LoopCtrlの再起動が必要です', self.text())

    def test_a_refused_start_is_not_a_round_and_the_same_ledger_started_later_is(self):
        # call 1: the start is refused, the ledger stays prepared; call 2 starts the same campaign id
        self.leave_ledger(1, self.ledger('a', start_intent=False, collection_complete=False, state='prepared'))
        ledger, _bodies = self.campaign(2, 'a', ['unknown'])
        self.plan += [{'print': ['TEST-126: ゲームは開始していません。']}, {}]
        code = self.session(['', '2', 'q']).run()
        self.assertEqual(0, code)
        journal = self.journal()
        self.assertEqual([None, 1], [e['number'] for e in journal['executions']])
        self.assertEqual({ledger['campaign_id']: 1}, journal['rounds'])
        text = self.text()
        self.assertIn('この実行では新しい周回の記録がありません', text)
        self.assertEqual(1, text.count('止まった場面'))
        self.assertIn('商品確認まで進んだ回: 0/1', text)

    def test_records_left_from_before_the_session_are_recovered_and_not_counted(self):
        old, old_bodies = self.campaign(1, 'old', ['negative', 'unknown'])
        self.leave_ledger(None, self.ledger('old', collection_complete=False, state='pending'))
        self.campaign(2, 'new', ['unknown'])
        self.plan += [{'print': ['未回収の記録を回収します。今回は新しいゲームを開始しません。']}, {}]
        code = self.session(['', '4', 'q']).run()
        self.assertEqual(0, code)
        journal = self.journal()
        self.assertEqual([None, 1], [e['number'] for e in journal['executions']])
        self.assertIsNone(journal['executions'][0]['campaigns'][0]['round'])
        text = self.text()
        self.assertLess(text.index('未回収の記録の回収から始めます'), text.index('前回までの未回収分を回収しました'))
        self.assertEqual(1, text.count('1周目の結果'))
        self.assertLess(text.index('前回までの未回収分'), text.index('1周目の結果'))
        self.assertNotIn('2周目', text)
        # recovered runs are returned too, but they are not part of this session's rate
        self.assertIn('商品確認まで進んだ回: 0/1', text)
        self.assertNotIn('1/3', text)
        with self.session_zip() as archive:
            self.assertIn('campaigns/%s-r30.json' % identifier('old'), archive.namelist())
        self.assertIn('test-126-%s.zip' % old['runs'][-1]['run_id'], [p.name for p in self.returned().iterdir()])

    def test_records_the_device_still_held_are_a_recovery_even_with_a_new_ledger(self):
        self.campaign(1, 'device', ['unknown'], recovery_ids=[identifier('device')])
        self.plan.append({'print': ['端末の未回収記録を確認しました。新しいゲームは開始しません。']})
        self.session(['q']).run()
        journal = self.journal()
        self.assertEqual([None], [e['number'] for e in journal['executions']])
        self.assertIn('前回までの未回収分を回収しました', self.text())
        self.assertNotIn('止まった場面', self.text())

    def test_records_of_an_app_that_has_since_restarted_are_a_recovery_not_a_round(self):
        # LoopCtrl keeps its campaigns in memory only.  Records it left before
        # a restart are found at prepare, the status call answers -32097 and
        # the index is read back read-only: the ledger then has the same shape
        # as a round whose app restarted.  Only the child's own words tell the
        # two apart: here it says that it starts no game.
        self.campaign(1, 'device', ['unknown'], recovery_ids=[identifier('device')],
                      index_source='recovered_readonly')
        self.plan.append({'print': [field_session.RECOVERY_ONLY_NOTICE]})
        self.session(['q']).run()
        journal = self.journal()
        self.assertEqual([None], [e['number'] for e in journal['executions']])
        self.assertIn('前回までの未回収分を回収しました', self.text())
        self.assertNotIn('止まった場面', self.text())

    def test_the_recovery_only_notice_is_the_one_the_campaign_prints(self):
        source = (ROOT / 'necroprobe/campaign116.py').read_text(encoding='utf-8')
        self.assertEqual(1, source.count("notice('%s')" % field_session.RECOVERY_ONLY_NOTICE))

    def test_a_round_whose_app_restarted_during_the_campaign_is_still_a_round(self):
        # Review of 2026-12-13: when LoopCtrl restarts during a campaign (-32097),
        # the client adds the unpublished runs to recovery_ids of the campaign's
        # own ledger and reads the index back read-only.  The game was started:
        # the round is numbered, its scene is asked and its runs are in the rate.
        self.campaign(1, 'a', ['negative', 'unknown'], recovery_ids=[identifier('a')],
                      index_source='recovered_readonly')
        self.plan.append({})
        self.session(['', 'q']).run()
        journal = self.journal()
        self.assertEqual([1], [e['number'] for e in journal['executions']])
        self.assertIn('止まった場面', self.text())
        self.assertNotIn('ゲームは新しく開始していません', self.text())
        self.assertIn('商品確認まで進んだ回: 1/2', self.text())

    def test_without_a_readable_ledger_a_new_bundle_is_taken_as_the_round(self):
        self.campaign(1, 'a', ['negative', 'unknown'])
        (self.root / 'staged/1/spool/continuous-campaign.json').unlink()
        self.plan.append({})
        self.session(['', 'q']).run()
        journal = self.journal()
        self.assertEqual([1], [e['number'] for e in journal['executions']])
        self.assertEqual({'before': None, 'after': None}, journal['executions'][0]['ledger'])
        self.assertIn('商品確認まで進んだ回: 1/2', self.text())

    def test_a_campaign_seen_twice_is_returned_once_in_its_newest_revision(self):
        # call 1 collects one run and stays incomplete; call 2 (recovery) completes the same campaign
        first, first_bodies = self.campaign(1, 'a', ['negative'], revision=30)
        self.leave_ledger(1, self.ledger('a', first['runs'], revision=30, collection_complete=False, state='pending'))
        second, second_bodies = self.campaign(2, 'a', ['negative', 'unknown'], revision=41)
        self.plan += [{'exit': 2}, {}]
        self.session(['', '', 'q']).run()
        journal = self.journal()
        self.assertEqual([1, None], [e['number'] for e in journal['executions']])
        self.assertIn('商品確認まで進んだ回: 1/2', self.text())  # counted once, from the newest revision
        self.assertNotIn('2/3', self.text())
        last = second['runs'][-1]['run_id']
        self.assertEqual(sorted(['session-20261212T113000Z.zip', 'test-126-%s.zip' % last]),
                         sorted(p.name for p in self.returned().iterdir()))
        with self.session_zip() as archive:
            names = archive.namelist()
            self.assertEqual(len(names), len(set(names)))
            self.assertEqual(['campaigns/%s-r41.json' % second['campaign_id']],
                             [n for n in names if n.startswith('campaigns/')])
            self.assertEqual(['runs/test-126-%s.records.zip' % second['runs'][0]['run_id']],
                             [n for n in names if n.startswith('runs/')])

    def test_only_the_newest_revision_of_a_campaign_is_used(self):
        self.campaign(1, 'a', ['unknown'], revision=30)
        self.campaign(1, 'a', ['negative', 'unknown'], revision=41)
        self.plan.append({})
        self.session(['', 'q']).run()
        campaigns = self.journal()['executions'][0]['campaigns']
        self.assertEqual([41], [c['revision'] for c in campaigns])
        self.assertEqual(2, len(campaigns[0]['runs']))

    def test_python_crypto_is_passed_on_and_other_options_are_refused_before_anything_runs(self):
        self.plan.append({})
        self.session(['q'], options=['--python-crypto']).run()
        seen = json.loads((self.root / 'argv-1.json').read_text())
        self.assertEqual(['--until-target', '--python-crypto'], seen['argv'])
        self.assertEqual('1', seen['unbuffered'])
        # The child keeps the caller's input (whatever it is here: a terminal, a file or the runner's pipe);
        # only its output is copied.
        self.assertEqual([os.fstat(0).st_dev, os.fstat(0).st_ino], seen['stdin'])
        self.write_plan()
        for bad in (['--recovery'], ['--until-target'], ['x'], ['--python-crypto', '--python-crypto']):
            done = subprocess.run([sys.executable, '-B', '-m', 'necroprobe.field_session', *bad], cwd=str(self.root),
                                  env=dict(os.environ, PYTHONPATH=str(ROOT)), capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL)
            self.assertEqual(2, done.returncode, bad)
        self.assertEqual(1, self.calls())
        self.assertEqual(['20261212T113000Z'], sorted(p.name for p in (self.root / 'runtime/session').iterdir()))


# As the client recorded the campaign that ended at twelve restarts without a
# candidate (044b302b, received with TEST142): the native side stopped with its
# input settled, and the client verified the handoff of the last run.
SETTLED = {'terminal': True, 'workers_drained': True, 'input_state': 0, 'native_inflight': False,
           'ui_frozen': False, 'stop_reason': 'native_limit', 'state': 'stopped'}
LIMIT_RUN = {'outcome': 'unassessed', 'assessment_adopted': False, 'stop_reason': 'handoff',
             'controller_reason': 14, 'restarts': 12, 'moves': 0}


class Boundaries(Folder):
    """User, 2026-12-13: no limit on restarts.  A round that ended only at a
    budget boundary goes on by itself; anything a person should look at still stops."""

    def limit_round(self, call, name, **changes):
        options = {'stop': 'native_limit', 'native': dict(SETTLED), 'last': dict(LIMIT_RUN)}
        options.update(changes)
        return self.campaign(call, name, ['unassessed'], **options)

    def test_a_round_that_ended_at_the_restart_limit_goes_on_without_a_question_or_enter(self):
        first, _ = self.limit_round(1, 'a')
        second, _ = self.limit_round(2, 'b')
        self.campaign(3, 'c', ['negative', 'target'], stop='target')
        self.plan += [{'print': ['one']}, {'print': ['two']}, {'print': ['three']}]
        code = self.session(['7', 'q']).run()
        self.assertEqual(0, code)
        self.assertEqual(3, self.calls())
        self.assertEqual([], self.left)  # the scene of the third round and the end; nothing was asked before
        journal = self.journal()
        self.assertEqual([1, 2, 3], [entry['number'] for entry in journal['executions']])
        self.assertEqual(['native_limit', 'native_limit', None], [entry['continued'] for entry in journal['executions']])
        self.assertEqual([None, None, [7]], [entry['scene'] and entry['scene']['choices']
                                             for entry in journal['executions']])
        text = self.text()
        self.assertEqual(1, text.count('止まった場面を番号で選んでください'))
        self.assertNotIn('ポーズ画面に戻してからEnter', text[:text.index('3周目の結果')])
        self.assertEqual(2, text.count('自動で次の周を始めます'))
        self.assertIn('1回目: リスタートの上限の区切り（リスタート12）', text)
        # every round is returned, the automatic ones too
        names = sorted(path.name for path in self.returned().iterdir())
        for ledger in (first, second):
            self.assertIn('test-126-%s.zip' % ledger['campaign_id'], names)

    def test_the_limits_of_the_campaign_itself_go_on_after_a_last_shop_without_the_target(self):
        for stop in ('run_limit', 'escrow_quota', 'session'):
            with self.subTest(stop=stop):
                self.setUp()
                self.campaign(1, 'a', ['negative', 'negative'], stop=stop, native=dict(SETTLED, stop_reason=stop))
                self.campaign(2, 'b', ['unknown'])
                self.plan += [{'print': ['one']}, {'print': ['two']}]
                self.assertEqual(0, self.session(['', 'q']).run())
                self.assertEqual(2, self.calls())
                self.assertEqual([stop, None], [entry['continued'] for entry in self.journal()['executions']])
                # only LoopCtrl's own count of run names needs the app started again
                self.assertEqual(stop == 'run_limit', 'LoopCtrlを完全終了して開き直し' in self.text())

    def test_only_the_last_run_of_a_round_may_end_without_a_shop_result(self):
        self.campaign(1, 'a', ['unassessed', 'unassessed'], stop='native_limit', native=dict(SETTLED), last=dict(LIMIT_RUN))
        self.limit_round(2, 'b')
        self.plan += [{'print': ['one']}, {'print': ['two']}]
        self.assertEqual(0, self.session(['', 'q']).run())
        self.assertEqual(1, self.calls())
        first, = self.journal()['executions']
        self.assertIsNone(first['continued'])

    def test_anything_a_person_should_look_at_still_stops_and_asks(self):
        cases = {
            'another stop': {'stop': 'unknown'},
            'storage': {'stop': 'storage'},
            'a handoff the client did not verify': {'last': dict(LIMIT_RUN, stop_reason='handoff_unavailable')},
            'a run that is not verified': {'last': dict(LIMIT_RUN, verified=False)},
            'a diagnostic record': {'last': dict(LIMIT_RUN, diagnostic_only=True)},
            'an unknown input': {'native': dict(SETTLED, input_state=3)},
            'an input in flight': {'native': dict(SETTLED, native_inflight=True)},
            'a frozen screen': {'native': dict(SETTLED, ui_frozen=True)},
            'workers still running': {'native': dict(SETTLED, workers_drained=False)},
            'no native status': {'native': None},
            'a collection that is not complete': {'collection_complete': False},
            'a round without a restart or a step': {'last': dict(LIMIT_RUN, restarts=0)},
            'a run archive that is missing': {'place_runs': False},
            'a goods result that is not negative': {'last': dict(LIMIT_RUN, outcome='unknown')},
        }
        for name, changes in cases.items():
            with self.subTest(name=name):
                self.setUp()
                self.limit_round(1, 'a', **changes)
                self.limit_round(2, 'b')
                self.plan += [{'print': ['one']}, {'print': ['two']}]
                self.assertEqual(0, self.session(['', 'q']).run())
                self.assertEqual(1, self.calls())
                first, = self.journal()['executions']
                self.assertIsNone(first['continued'])
                self.assertEqual([], first['scene']['choices'])

    def test_a_child_that_failed_is_never_followed_by_an_automatic_round(self):
        self.limit_round(1, 'a')
        self.limit_round(2, 'b')
        self.plan += [{'print': ['one'], 'exit': 2}, {'print': ['two']}]
        self.assertEqual(2, self.session(['', 'q']).run())
        self.assertEqual(1, self.calls())
        self.assertIsNone(self.journal()['executions'][0]['continued'])

    def test_ctrl_c_between_automatic_rounds_ends_the_session_and_returns_the_files(self):
        self.limit_round(1, 'a')
        self.plan += [{'print': ['one']}, {'trap': True, 'wait': 30}]
        session = self.session([])
        original = session.once

        def once(number):
            if number == 2:
                raise KeyboardInterrupt
            return original(number)
        session.once = once
        session.run()
        self.assertEqual(1, self.calls())
        self.assertEqual('cancelled', self.journal()['closed_by'])
        self.assertTrue(self.returned().is_dir())


class Scenes(unittest.TestCase):
    def test_numbers_free_text_and_omission(self):
        count = len(field_session.SCENES)
        self.assertGreaterEqual(count, 6)
        self.assertEqual({'line': '3', 'choices': [3], 'text': ''}, field_session.parse_scene('3'))
        self.assertEqual({'line': ' 2,5 ', 'choices': [2, 5], 'text': ''}, field_session.parse_scene(' 2,5 '))
        self.assertEqual([2, 5], field_session.parse_scene('2 5 2')['choices'])
        self.assertEqual({'line': '', 'choices': [], 'text': ''}, field_session.parse_scene(''))
        self.assertEqual({'line': None, 'choices': [], 'text': ''}, field_session.parse_scene(None))
        told = field_session.parse_scene('扉の前で固まった')
        self.assertEqual(([], '扉の前で固まった'), (told['choices'], told['text']))
        mixed = field_session.parse_scene('3 2回目は金壁が見えていた')
        self.assertEqual(([3], '2回目は金壁が見えていた'), (mixed['choices'], mixed['text']))
        beyond = field_session.parse_scene(str(count + 1))  # not on the list: kept as the user's words
        self.assertEqual(([], str(count + 1)), (beyond['choices'], beyond['text']))
        wide = field_session.parse_scene('３')  # full-width digits from the Japanese keyboard
        self.assertEqual([3], wide['choices'])
        long = field_session.parse_scene('あ' * 5000)
        self.assertLessEqual(len(long['text']), 1000)

    def test_every_scene_has_a_number_and_a_distinct_label(self):
        labels = [label for _key, label in field_session.SCENES]
        self.assertEqual(len(labels), len(set(labels)))
        keys = [key for key, _label in field_session.SCENES]
        self.assertEqual(len(keys), len(set(keys)))
        for key in keys:
            self.assertRegex(key, r'^[a-z_]+$')


class Returned(Folder):
    def test_the_folder_holds_each_last_run_once_and_the_session_archive(self):
        first, first_bodies = self.campaign(1, 'a', ['negative', 'negative', 'unknown'])
        second, second_bodies = self.campaign(2, 'b', ['unknown'])
        self.plan += [{'print': ['one']}, {'print': ['two']}]
        self.session(['1', '', '6 落ちた', 'q']).run()
        last_first = first['runs'][-1]['run_id']
        last_second = second['runs'][-1]['run_id']
        names = sorted(p.name for p in self.returned().iterdir())
        self.assertEqual(sorted(['session-20261212T113000Z.zip', 'test-126-%s.zip' % last_first,
                                 'test-126-%s.zip' % last_second]), names)
        self.assertEqual(first_bodies[last_first], (self.returned() / ('test-126-%s.zip' % last_first)).read_bytes())
        with self.session_zip() as archive:
            self.assertIsNone(archive.testzip())
            members = sorted(archive.namelist())
            success = [r['run_id'] for r in first['runs'][:-1]]
            self.assertEqual(sorted(
                ['session.json', 'console/console-01.txt', 'console/console-02.txt',
                 'campaigns/%s-r30.json' % first['campaign_id'], 'campaigns/%s-r30.json' % second['campaign_id']]
                + ['runs/test-126-%s.records.zip' % run for run in success]), members)
            # the index is the bundle's own bytes
            self.assertEqual(first, json.loads(archive.read('campaigns/%s-r30.json' % first['campaign_id'])))
            # success runs: every record, no image, the same bytes as in the run ZIP
            for run in success:
                inner = zipfile.ZipFile(io.BytesIO(archive.read('runs/test-126-%s.records.zip' % run)))
                original = zipfile.ZipFile(io.BytesIO(first_bodies[run]))
                kept = inner.namelist()
                self.assertTrue(kept)
                self.assertFalse([n for n in kept if '/images/' in n or n.endswith('.png')])
                self.assertEqual(sorted(n for n in original.namelist() if '/images/' not in n), sorted(kept))
                for name in kept:
                    self.assertEqual(original.read(name), inner.read(name))
            record = json.loads(archive.read('session.json'))
            self.assertEqual('user', record['closed_by'])
            self.assertEqual([[1], [6]], [r['scene']['choices'] for r in record['executions']])
            self.assertEqual('落ちた', record['executions'][1]['scene']['text'])
            listed = {f['name']: f for f in record['returned']}
            self.assertEqual({'test-126-%s.zip' % last_first, 'test-126-%s.zip' % last_second}, set(listed))
            for name, item in listed.items():
                raw = (self.returned() / name).read_bytes()
                self.assertEqual((len(raw), sha256(raw)), (item['bytes'], item['sha256']))
        text = self.text()
        self.assertIn('runtime/return/20261212T113000Z', text)
        self.assertIn('3個', text)

    def test_a_run_archive_that_differs_from_the_index_is_marked_and_still_returned(self):
        ledger, bodies = self.campaign(1, 'a', ['negative', 'unknown'])
        self.plan.append({})
        session = self.session(['', 'q'])
        staged = self.root / 'staged/1/runtime'
        last = ledger['runs'][-1]['run_id']
        (staged / ('test-126-%s.zip' % last)).write_bytes(bodies[last] + b'x')  # not the bytes the index names
        (staged / ('test-126-%s.zip' % ledger['runs'][0]['run_id'])).unlink()   # and one is not there at all
        session.run()
        runs = self.journal()['executions'][0]['campaigns'][0]['runs']
        self.assertEqual(['absent', 'changed'], [r['archive'] for r in runs])
        text = self.text()
        self.assertIn('索引と一致しません', text)
        self.assertIn('見つかりません', text)
        # the differing file is still returned as it is, the index says what it should have been
        self.assertEqual(bodies[last] + b'x', (self.returned() / ('test-126-%s.zip' % last)).read_bytes())
        with self.session_zip() as archive:
            self.assertFalse([n for n in archive.namelist() if n.startswith('runs/')])

    def test_files_that_were_in_runtime_are_neither_changed_nor_removed(self):
        runtime = self.root / 'runtime'
        runtime.mkdir()
        old = {'test-126-%s.zip' % identifier('old'): run_zip(identifier('old')),
               'test-126-campaign-%s-r9.zip' % identifier('old'): b'old bundle', 'note.txt': b'keep'}
        for name, raw in old.items():
            (runtime / name).write_bytes(raw)
            os.utime(str(runtime / name), (1_700_000_000, 1_700_000_000))
        self.campaign(1, 'a', ['negative', 'unknown'])
        self.plan.append({})
        self.session(['', 'q']).run()
        for name, raw in old.items():
            self.assertEqual(raw, (runtime / name).read_bytes())
            self.assertEqual(1_700_000_000, int((runtime / name).stat().st_mtime))
        # nothing of an earlier test is returned with this session
        self.assertNotIn('test-126-%s.zip' % identifier('old'), [p.name for p in self.returned().iterdir()])
        staged = {p.name: p.read_bytes() for p in (self.root / 'staged/1/runtime').iterdir()}
        for name, raw in staged.items():
            self.assertEqual(raw, (runtime / name).read_bytes())

    def test_an_unfinished_session_is_closed_by_the_next_start(self):
        ledger, bodies = self.campaign(1, 'a', ['unknown'])
        self.plan += [{}, {}]
        first = self.session(['', ''])
        # the process dies while the second round runs: the journal has round one, nothing was returned yet
        original = field_session.Session.close
        field_session.Session.close = lambda *_args, **_kwargs: (_ for _ in ()).throw(SystemExit(99))
        try:
            with self.assertRaises(SystemExit):
                first.run()
        finally:
            field_session.Session.close = original
        self.assertFalse(self.returned().exists())
        self.said.clear()
        answers = ['q']
        second = field_session.Session(self.root, ask=lambda prompt: answers.pop(0) if answers else None,
                                       say=self.said.append, relay=self.relay, spool=self.spool,
                                       clock=lambda: '20261212T120000Z')
        second.run()
        self.assertIn('前回のセッション 20261212T113000Z を閉じました', self.text())
        self.assertTrue((self.returned() / 'session-20261212T113000Z.zip').is_file())
        self.assertEqual(bodies[ledger['campaign_id']],
                         (self.returned() / ('test-126-%s.zip' % ledger['campaign_id'])).read_bytes())
        record = json.loads(zipfile.ZipFile(self.returned() / 'session-20261212T113000Z.zip').read('session.json'))
        self.assertEqual('next_start', record['closed_by'])
        self.assertTrue((self.root / 'runtime/return/20261212T120000Z').is_dir())

    def test_a_second_session_in_the_same_second_gets_its_own_folder(self):
        self.plan += [{}, {}]
        self.session(['q']).run()
        self.session(['q']).run()
        names = sorted(p.name for p in (self.root / 'runtime/return').iterdir())
        self.assertEqual(2, len(names))
        self.assertEqual('20261212T113000Z', names[0])
        self.assertTrue(names[1].startswith('20261212T113000Z-'), names)


class Kept(Folder):
    """Behaviours each held by one line of field_session.py (each test fails when that line is changed)."""

    def test_only_runs_whose_zip_is_the_one_the_index_names_have_their_records_returned(self):
        ledger, bodies = self.campaign(1, 'a', ['negative', 'negative', 'unknown'])
        first, second = ledger['runs'][0]['run_id'], ledger['runs'][1]['run_id']
        staged = self.root / 'staged/1/runtime'
        (staged / ('test-126-%s.zip' % first)).write_bytes(run_zip(first, images=1))  # another run ZIP than indexed
        self.plan.append({})
        self.session(['', 'q']).run()
        with self.session_zip() as archive:
            self.assertEqual(['runs/test-126-%s.records.zip' % second],
                             sorted(n for n in archive.namelist() if n.startswith('runs/')))

    def test_a_cancelled_round_ends_the_session_without_asking_for_the_next(self):
        self.campaign(1, 'a', ['unknown'])
        self.plan += [{'print': ['処理を停止しました。'], 'exit': 130}, {}]
        code = self.session(['', '', 'q']).run()
        self.assertEqual(130, code)
        self.assertEqual(1, self.calls())
        self.assertNotIn('ゲームを通常1-1のポーズ画面に戻してからEnter', self.text())
        self.assertEqual('cancelled', self.journal()['closed_by'])

    def test_a_bundle_that_was_there_unchanged_before_the_round_is_not_read_again(self):
        self.campaign(1, 'a', ['unknown'])
        staged = self.root / 'staged/1/runtime'
        runtime = self.root / 'runtime'
        runtime.mkdir()
        for path in staged.iterdir():
            raw = path.read_bytes()
            (runtime / path.name).write_bytes(raw)
        before = field_session.snapshot(runtime)
        session = self.session([])
        self.assertEqual([], session.analyse(before, field_session.snapshot(runtime)))
        bundle = next(name for name in before if field_session.BUNDLE.match(name))
        changed = dict(before)
        changed[bundle] = (before[bundle][0], before[bundle][1] + 1)
        self.assertEqual([identifier('a')], [c['campaign_id'] for c in session.analyse(changed, before)])

    def test_a_session_archive_that_does_not_read_back_is_not_returned(self):
        # The user is told, the session ends with its own code, and the next start makes the folder again.
        self.campaign(1, 'a', ['unknown'])
        self.plan.append({})
        original = zipfile.ZipFile.testzip
        zipfile.ZipFile.testzip = lambda _archive: 'session.json'
        try:
            code = self.session(['', 'q']).run()
        except zipfile.BadZipFile as error:  # the session must not end with a traceback
            code = error
        finally:
            zipfile.ZipFile.testzip = original
        self.assertEqual(field_session.RETURN_FAILED, code)
        self.assertNotIn(code, field_session.EXITS)
        self.assertFalse(self.returned().exists())
        self.assertIn('返却フォルダを作れませんでした', self.text())
        self.assertIn('次に sh run.sh を実行すると作り直します', self.text())
        self.assertTrue((self.root / 'runtime/session/20261212T113000Z/session.json').is_file())

    def test_the_first_reason_a_session_was_closed_for_is_kept(self):
        self.plan.append({})
        session = self.session(['q'])
        session.open()
        session.record['closed_by'] = 'cancelled'
        session.close('next_start', quiet=True)
        self.assertEqual('cancelled', self.journal()['closed_by'])


    def test_each_run_says_what_of_it_was_returned_and_the_record_is_the_last_member(self):
        ledger, bodies = self.campaign(1, 'a', ['negative', 'negative', 'unknown'])
        first = ledger['runs'][0]['run_id']
        (self.root / 'staged/1/runtime' / ('test-126-%s.zip' % first)).write_bytes(run_zip(first, images=1))
        self.plan.append({})
        self.session(['', 'q']).run()
        with self.session_zip() as archive:
            self.assertEqual('session.json', archive.namelist()[-1])
            record = json.loads(archive.read('session.json'))
            inner = archive.read('runs/test-126-%s.records.zip' % ledger['runs'][1]['run_id'])
        # the records are compressed (review of 2026-12-13: a ZipInfo kept ZIP_STORED)
        with zipfile.ZipFile(io.BytesIO(inner)) as records:
            self.assertTrue(records.infolist())
            self.assertEqual({zipfile.ZIP_DEFLATED}, {item.compress_type for item in records.infolist()})
        runs = record['executions'][0]['campaigns'][0]['runs']
        # the changed ZIP is neither returned nor summarised; the others are, as the folder holds them
        self.assertEqual([None, 'records', 'whole'], [run['returned'] for run in runs])
        self.assertEqual(record, self.journal())

    def test_the_record_names_the_product_the_folder_was_made_from(self):
        (self.root / 'release/request.json').write_text(json.dumps({'test': 143, 'build': 5027, 'product': 'ab' * 32}))
        self.plan.append({})
        self.session(['q']).run()
        self.assertEqual({'test': 143, 'build': 5027, 'product': 'ab' * 32}, self.journal()['client'])


class Child(Folder):
    def test_bytes_that_are_not_text_pass_through_unchanged(self):
        self.plan.append({'raw': 'fffe00e38182', 'stderr': 'to stderr'})
        self.session(['q']).run()
        console = (self.root / 'runtime/session/20261212T113000Z/console-01.txt').read_bytes()
        self.assertIn(bytes.fromhex('fffe00e38182'), console)
        self.assertIn(b'to stderr', console)
        self.assertEqual(console, self.relay.getvalue())

    def test_a_process_that_keeps_the_output_open_does_not_hold_the_session(self):
        self.plan.append({'print': ['done'], 'orphan': 20})
        started = time.monotonic()
        self.session(['q']).run()
        self.assertLess(time.monotonic() - started, 10)
        self.assertIn(b'done', self.relay.getvalue())

    def test_a_child_killed_by_a_signal_is_reported_like_a_shell_would(self):
        self.assertEqual(143, field_session.exit_status(-15))
        self.assertEqual(130, field_session.exit_status(-2))
        self.assertEqual(3, field_session.exit_status(3))

    def launch(self):
        self.write_plan()
        return subprocess.Popen([sys.executable, '-B', '-m', 'necroprobe.field_session'], cwd=str(self.root),
                                env=dict(os.environ, PYTHONPATH=str(ROOT), HOME=str(Path(self.holder.name) / 'home')),
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)

    def wait_for(self, name, process):
        deadline = time.monotonic() + 20
        while not (self.root / name).exists():
            self.assertIsNone(process.poll(), process.stdout.read().decode(errors='replace')
                              if process.poll() is not None else '')
            self.assertLess(time.monotonic(), deadline, 'the stand-in never wrote ' + name)
            time.sleep(0.05)

    def finished(self, process):
        try:
            output = process.communicate(timeout=30)[0].decode(errors='replace')
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            self.fail('the session did not end')
        return output

    def shell_child(self):
        """A stand-in written like test_126_retained.sh: a shell that traps INT and TERM around a waited child.

        A shell cannot trap a signal that was already ignored when it started, so this (not a Python
        stand-in) shows that the session leaves the signals of its child untouched.
        """
        (self.root / 'test_126_retained.sh').write_text(
            '#!/bin/sh\n'
            'cd "$(dirname "$0")"\n'
            'echo 1 > calls\n'
            'sleep 30 &\n'
            'pid=$!\n'
            'stop() {\n'
            "    trap '' INT TERM\n"
            '    echo yes > trapped\n'
            '    kill -TERM "$pid" 2>/dev/null || true\n'
            '    wait "$pid" 2>/dev/null || true\n'
            '    sleep 0.5\n'
            '    if [ -d staged/1 ]; then cp -R staged/1/. .; fi\n'
            "    echo '処理を停止しました。'\n"
            '    exit 130\n'
            '}\n'
            'trap stop INT TERM\n'
            'echo running\n'
            'echo yes > ready\n'
            'wait "$pid"\n')

    def test_ctrl_c_reaches_the_child_and_the_session_waits_for_it_before_returning_files(self):
        ledger, bodies = self.campaign(1, 'a', ['unknown'])
        self.shell_child()
        process = self.launch()
        self.wait_for('ready', process)
        os.killpg(process.pid, signal.SIGINT)  # the terminal sends Ctrl-C to the whole foreground group
        output = self.finished(process)
        self.assertEqual(130, process.returncode, output)
        self.assertEqual('yes', (self.root / 'trapped').read_text().strip())  # the child's own trap ran
        self.assertIn('処理を停止しました。', output)
        sessions = list((self.root / 'runtime/return').iterdir())
        self.assertEqual(1, len(sessions), output)
        names = sorted(p.name for p in sessions[0].iterdir())
        # what the child saved while it stopped is part of the returned files
        self.assertIn('test-126-%s.zip' % ledger['campaign_id'], names)
        record = json.loads(zipfile.ZipFile(sessions[0] / ('session-%s.zip' % sessions[0].name)).read('session.json'))
        self.assertEqual((130, 'cancelled'), (record['executions'][0]['exit'], record['closed_by']))
        self.assertTrue(record['executions'][0]['interrupted'])
        self.assertEqual(1, self.calls())

    def test_a_termination_request_is_passed_to_the_child(self):
        self.shell_child()
        process = self.launch()
        self.wait_for('ready', process)
        os.kill(process.pid, signal.SIGTERM)  # only the session itself is told to stop
        output = self.finished(process)
        self.assertEqual(130, process.returncode, output)
        self.assertEqual('yes', (self.root / 'trapped').read_text().strip())
        self.assertEqual(1, len(list((self.root / 'runtime/return').iterdir())), output)

    def test_ctrl_c_while_waiting_for_the_user_still_returns_the_files(self):
        ledger, bodies = self.campaign(1, 'a', ['unknown'])
        self.plan.append({'print': ['stopped by itself']})
        self.write_plan()
        reader, writer = os.pipe()  # an input that stays open: the session waits at its question
        try:
            process = subprocess.Popen(
                [sys.executable, '-B', '-m', 'necroprobe.field_session'], cwd=str(self.root),
                env=dict(os.environ, PYTHONPATH=str(ROOT), HOME=str(Path(self.holder.name) / 'home')),
                stdin=reader, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
            deadline = time.monotonic() + 20
            while not list((self.root / 'runtime').glob('session/*/console-01.txt')) or self.calls() < 1:
                self.assertLess(time.monotonic(), deadline)
                time.sleep(0.05)
            time.sleep(1.0)  # the child has ended; the session is at "止まった場面"
            os.killpg(process.pid, signal.SIGINT)
            output = self.finished(process)
        finally:
            os.close(reader)
            os.close(writer)
        sessions = list((self.root / 'runtime/return').iterdir())
        self.assertEqual(1, len(sessions), output)
        self.assertIn('test-126-%s.zip' % ledger['campaign_id'], [p.name for p in sessions[0].iterdir()])
        self.assertNotIn('Traceback', output)


class Tidy(unittest.TestCase):
    """User, 2026-12-13: the folders of earlier versions whose results were received may go.

    Only the developer knows what was received: the list ships in the source
    (necroprobe/received.json). The current folder, newer folders, anything
    not named like a test folder, files and symbolic links stay.
    """

    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix='field-tidy-')
        self.addCleanup(self.holder.cleanup)
        self.home = Path(self.holder.name).resolve()
        self.elsewhere = self.home / 'elsewhere'
        self.elsewhere.mkdir()
        (self.elsewhere / 'keep.txt').write_text('x')
        for name in ('necro-test139-build5017', 'necro-test144-build5029', 'necro-test145-build5030',
                     'necro-test146-build5031', 'necro-test120', 'necro-test150', 'keepme'):
            (self.home / name / 'necrogold-automation' / 'runtime').mkdir(parents=True)
            (self.home / name / 'necrogold-automation' / 'runtime' / 'test-126-x.zip').write_bytes(b'z' * 1000)
        (self.home / 'necro-test140-build5019').symlink_to(self.elsewhere)
        (self.home / 'necro-test141-build5020').write_text('a file')
        self.current = self.home / 'necro-test145-build5030' / 'necrogold-automation'
        self.received = {'schema': 'necrogold-received-v1', 'through_build': 5029, 'through_test_without_build': 138}

    def left(self):
        return sorted(path.name for path in self.home.iterdir())

    def test_received_folders_are_removed_and_everything_else_stays(self):
        said = []
        removed = field_session.tidy(self.home, self.current, self.received, say=said.append)
        self.assertEqual(['necro-test120', 'necro-test139-build5017', 'necro-test144-build5029'],
                         sorted(path.name for path in removed))
        self.assertEqual(['elsewhere', 'keepme', 'necro-test140-build5019', 'necro-test141-build5020',
                          'necro-test145-build5030', 'necro-test146-build5031', 'necro-test150'], self.left())
        self.assertTrue((self.elsewhere / 'keep.txt').exists(), 'a link is never followed')
        text = '\n'.join(said)
        for name in ('necro-test120', 'necro-test139-build5017', 'necro-test144-build5029'):
            self.assertIn(name, text)
        self.assertIn('受け取り済み', text)

    def test_the_current_folder_stays_even_when_its_build_was_received(self):
        self.current = self.home / 'necro-test144-build5029' / 'necrogold-automation'
        removed = field_session.tidy(self.home, self.current, self.received, say=lambda *_: None)
        self.assertNotIn('necro-test144-build5029', [path.name for path in removed])
        self.assertIn('necro-test144-build5029', self.left())

    def test_without_a_valid_list_nothing_is_removed(self):
        for received in (None, {}, {'schema': 'other', 'through_build': 5029, 'through_test_without_build': 138},
                         {'schema': 'necrogold-received-v1', 'through_build': '5029', 'through_test_without_build': 138}):
            with self.subTest(received=received):
                self.assertEqual([], field_session.tidy(self.home, self.current, received, say=lambda *_: None))
        self.assertIn('necro-test139-build5017', self.left())

    def test_a_session_tidies_its_home_at_the_start(self):
        # The session's own home (never the developer's in a test).
        session = field_session.Session(self.current, ask=lambda prompt: None, say=lambda *_: None,
                                        spool=self.home / 'spool', home=self.home)
        self.assertEqual(self.home, session.home)

    def test_the_shipped_list_names_the_last_received_build(self):
        shipped = json.loads((Path(field_session.__file__).parent / 'received.json').read_text())
        self.assertEqual('necrogold-received-v1', shipped['schema'])
        self.assertGreaterEqual(shipped['through_build'], 5029)
        self.assertEqual(138, shipped['through_test_without_build'])


class Entry(unittest.TestCase):
    def test_run_sh_only_changes_directory_and_starts_the_module(self):
        script = (ROOT / 'run.sh').read_text()
        self.assertEqual(0, subprocess.run(['sh', '-n', str(ROOT / 'run.sh')]).returncode)
        lines = [line for line in script.splitlines() if line and not line.startswith('#')]
        self.assertEqual(['set -eu', 'cd "$(dirname "$0")"', 'exec python3 -m necroprobe.field_session "$@"'], lines)

    def test_the_wrapped_entry_is_the_retained_one_with_its_options(self):
        self.assertEqual(['sh', 'test_126_retained.sh', '--until-target'], field_session.COMMAND)
        retained = (ROOT / 'test_126_retained.sh').read_text()
        for option in ('--until-target)', '--python-crypto)'):
            self.assertIn(option, retained)

    def test_the_module_needs_only_the_standard_library(self):
        code = ('import sys; import necroprobe.field_session; '
                'print(sorted(m for m in sys.modules if m.startswith("necroprobe.")))')
        done = subprocess.run([sys.executable, '-B', '-c', code], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual("['necroprobe.field_session']", done.stdout.strip(), done.stderr)

    def test_the_reason_names_are_the_ones_of_the_controller(self):
        source = (ROOT / 'patches/loopctrl/ngg2/NG2Controller.c').read_text()
        table = re.search(r'const char \*ng2_reason_name\(int32_t reason\)\{\s*static const char \*const names\[\]=\{(.*?)\};',
                          source, re.S)
        self.assertIsNotNone(table)
        self.assertEqual(tuple(re.findall(r'"([a-z_]+)"', table.group(1))), field_session.REASONS)

    def test_check_names_the_version_without_starting_anything(self):
        done = subprocess.run([sys.executable, '-B', '-m', 'necroprobe.field_session', '--check'], cwd=str(ROOT),
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(0, done.returncode, done.stderr)
        self.assertTrue(done.stdout.startswith('necrogold-field-session-v1'), done.stdout)
        self.assertFalse((ROOT / 'runtime/session').exists())


if __name__ == '__main__':
    unittest.main()
