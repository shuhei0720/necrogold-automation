"""Published-result retention: procedural protocol tests, no device acceptance.

Before the helper exists, exercise the unchanged public irregular allowlist.
The required new storage-only action must be accepted without game authority.
"""
import importlib
import importlib.util
import copy
from contextlib import contextmanager, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from necroprobe import native_cycle as cycle
from necroprobe.validation import ProbeError
from necroprobe.crypto import Crypto
from necroprobe.deadlines import OwnedRpcTimer
from necroprobe.protocol import HttpTransport
from test_protocol import KEY, TOK
from test_rpc_diagnostics import decode_request, seal


OPERATION = '0123456789abcdef0123456789abcdef'
RUN = '1'*32


def subject():
    name = 'necroprobe.log_retention'
    return importlib.import_module(name) if importlib.util.find_spec(name) else None


class RetentionTransport131Tests(unittest.TestCase):
    def test_readonly_prepare_accepts_false_only_and_preserves_two_second_rpc_limit(self):
        helper = subject(); validator = object.__new__(helper.RetentionClient)
        params = dict(run_id=OPERATION, mode='prepare', request_authorization=False)
        try:
            accepted = validator._validate(cycle.IRREGULAR_PROTOCOL.query, params)
        except ProbeError as error:
            self.fail('Read-only scan preparation must be accepted: '+error.code)
        self.assertIsNone(accepted)
        for change in ({'request_authorization': True}, {'request_authorization': 0},
                {'keep_run_id': None}, {'action': 'cleanup'}, {'mode': 'status'}):
            with self.subTest(change=change), self.assertRaisesRegex(ProbeError, 'method_not_allowed'):
                validator._validate(cycle.IRREGULAR_PROTOCOL.query, dict(params, **change))
        calls = []
        def transport(body, seconds):
            _nonce, request = decode_request(body); calls.append((request, seconds))
            return seal(body, dict(result=prepared(OPERATION)))
        with OwnedRpcTimer() as timer:
            client = helper.RetentionClient(transport, KEY, TOK, timeout=8,
                crypto=Crypto(native=False), deadline_owner=timer)
            value = cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, params)
            self.assertEqual('ready', cycle.prepare(value, OPERATION,
                protocol_spec=cycle.IRREGULAR_PROTOCOL)['recovery_scan'])
        self.assertEqual([(params, 2)], [(request['params'], seconds) for request, seconds in calls])

    def test_cleanup_accepts_only_the_new_storage_retention_request(self):
        helper = subject()
        client_type = helper.RetentionClient if helper else cycle.IrregularCycleClient
        client = object.__new__(client_type)
        for action in ('cleanup', 'status', 'resolve'):
            for keep in (None, RUN):
                params = dict(run_id=OPERATION, mode='storage_retention', action=action, keep_run_id=keep)
                try:
                    result = client._validate(cycle.IRREGULAR_PROTOCOL.query, params)
                except ProbeError as error:
                    self.fail('Required retention action rejected by the public allowlist: '+error.code)
                self.assertIsNone(result)

    def test_storage_only_allowlist_refuses_game_path_ids_and_unknown_actions(self):
        helper = subject(); client = object.__new__(helper.RetentionClient)
        valid = dict(run_id=OPERATION, mode=helper.MODE, action='cleanup', keep_run_id=None)
        requests = [(cycle.IRREGULAR_PROTOCOL.query, dict(valid, **change)) for change in (
            {'action': 'retire'}, {'action': 'chunk'}, {'path': '/tmp/old'},
            {'delete_ids': [RUN]}, {'keep_run_id': True}, {'keep_run_id': 'A'*32},
            {'run_id': '../x'}, {'mode': 'prepare'}, {'proof': {}})]
        requests += [('necro_native_start', {'run_id': RUN, 'profile': cycle.IRREGULAR_PROTOCOL.profile}),
            ('necro_native_cancel', {'run_id': RUN})]
        for method, params in requests:
            with self.subTest(params=params), self.assertRaisesRegex(ProbeError, 'method_not_allowed'):
                client._validate(method, params)

    def test_new_capability_is_required_by_actual_schema_gate_before_cleanup(self):
        helper = subject()
        class Transport(HttpTransport):
            def schema(self, timeout):
                self.seconds = timeout
                return cycle.canonical(dict(server_version=cycle.API_VERSION, protocol_version=1,
                    capability_tags=self.capabilities))
            def _exchange(self, *_args):
                raise AssertionError('schema gate must not send an RPC')
        transport = Transport(); transport.capabilities = [cycle.CAPABILITY, cycle.IRREGULAR_PROTOCOL.capability]
        with OwnedRpcTimer() as timer:
            client = helper.RetentionClient(transport, KEY, TOK, timeout=8,
                crypto=Crypto(native=False), deadline_owner=timer)
            with self.assertRaisesRegex(ProbeError, 'native_capability_missing'):
                client.check_schema()
            transport.capabilities.append(helper.CAPABILITY)
            client.check_schema()
            self.assertEqual(2, transport.seconds)

    def test_authenticated_retention_reply_preserves_mac_id_limits_and_single_request(self):
        for options, failure in (({}, None), ({'corrupt_mac': True}, 'response_mac_mismatch'),
                ({'wrong_id': True}, 'response_id_mismatch'), ({'overflow': True}, 'http_body_limit')):
            calls = []
            def transport(body, seconds):
                _nonce, request = decode_request(body); calls.append((request, seconds))
                if options.get('overflow'):
                    return b'x'*(cycle.MAX_WIRE+1)
                return seal(body, dict(result=envelope(retention_status())), **options)
            with self.subTest(options=options), OwnedRpcTimer() as timer:
                client = subject().RetentionClient(transport, KEY, TOK, timeout=8,
                    crypto=Crypto(native=False), deadline_owner=timer)
                params = dict(run_id=OPERATION, mode='storage_retention', action='cleanup', keep_run_id=None)
                if failure:
                    with self.assertRaisesRegex(ProbeError, failure):
                        cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, params)
                else:
                    reply = cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, params)
                    self.assertEqual(retention_status(), subject().read_status(reply, OPERATION, None))
            self.assertEqual(1, len(calls)); self.assertEqual(2, calls[0][1])
            self.assertEqual(params, calls[0][0]['params'])
            self.assertIs(transport, client.transport)


def retention_status(operation=OPERATION, keep=None, **changes):
    result = dict(schema='ngg2-storage-retention-v1', operation_id=operation, keep_run_id=keep,
        state='completed', phase='done', reason='none', retired_runs=0, retired_directories=0,
        retired_bytes=0, preserved_runs=0, preserved_unpublished=0, preserved_unknown=0,
        restart_required=False)
    result.update(changes)
    return result


def envelope(payload, mode='storage_retention'):
    return dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=payload['operation_id'],
        profile=cycle.IRREGULAR_PROTOCOL.profile, mode=mode, payload=payload)


def prepared(operation, scan='ready', **changes):
    payload = dict(ready=False, notification_authorization='denied', recovery_scan=scan,
        unpublished_run_ids=[RUN], reason='unpublished_cycle' if scan == 'ready' else 'recovery_scan_'+scan)
    payload.update(changes)
    return dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=operation,
        profile=cycle.IRREGULAR_PROTOCOL.profile, mode='prepare', payload=payload)


class Clock:
    def __init__(self):
        self.ns = 1

    def __call__(self):
        return self.ns

    def sleep(self, seconds):
        self.ns += int(seconds*1_000_000_000)


class Server:
    def __init__(self, responder=None, prepare_responder=None):
        self.calls = []; self.events = []; self.responder = responder
        self.prepare_calls = []; self.trace = []; self.prepare_responder = prepare_responder

    def check_schema(self):
        self.events.append('cap131')
        self.trace.append('cap131')

    def check_legacy_schema(self):
        self.events.append('cap128')
        self.trace.append('cap128')

    def call(self, method, params):
        validator = object.__new__(subject().RetentionClient)
        validator._validate(method, params)
        if params['mode'] == 'prepare':
            self.prepare_calls.append(copy.deepcopy(params)); self.trace.append('prepare')
            result = self.prepare_responder(params) if self.prepare_responder is not None else None
            if isinstance(result, Exception):
                raise result
            return prepared(params['run_id']) if result is None else result
        self.events.append(params['mode']+':'+params['action'])
        self.trace.append(params['mode']+':'+params['action'])
        self.calls.append(copy.deepcopy(params))
        if self.responder is not None:
            result = self.responder(params)
            if isinstance(result, Exception):
                raise result
            if result is not None:
                return result
        return envelope(retention_status(params['run_id'], params['keep_run_id']))


class RetentionProtocol131Tests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name); self.clock = Clock()
        original = cycle.device_lock
        self.lease = patch.object(cycle, 'device_lock', lambda: original(self.root/'device.lock'))
        self.lease.start(); self.addCleanup(self.lease.stop)

    def run_retention(self, server, **options):
        return subject().run(server, self.root/'storage-retention', clock=self.clock,
            sleep=self.clock.sleep, **options)

    def test_cold_first_request_waits_for_scan_in_both_restart_flag_regimes(self):
        for initial_restart in (False, True):
            with self.subTest(initial_restart=initial_restart):
                waiting = [True]; notices = []
                base = self.root/('cold-'+str(initial_restart))
                def prepare(params):
                    self.assertFalse((base/'active-operation.json').exists())
                    if len(server.prepare_calls) < 3:
                        return prepared(params['run_id'], 'pending')
                    waiting[0] = False
                    return prepared(params['run_id'])
                def storage(params):
                    if waiting[0]:
                        return envelope(retention_status(params['run_id'], params['keep_run_id'],
                            state='blocked', phase='scan', reason='busy', restart_required=initial_restart))
                server = Server(storage, prepare)
                try:
                    result = subject().run(server, base, clock=self.clock, sleep=self.clock.sleep,
                        notice=notices.append)
                except ProbeError as error:
                    self.fail('Cold first request must wait and complete: '+error.code)
                self.assertEqual('completed', result['state'])
                self.assertEqual(['cap131', 'prepare', 'prepare', 'prepare', 'storage_retention:cleanup'], server.trace)
                self.assertEqual(['cleanup'], [p['action'] for p in server.calls])
                self.assertEqual(['保存記録の確認が完了するのを待っています。'], notices)
                self.assertTrue(all(p['request_authorization'] is False for p in server.prepare_calls))

    def test_scan_wait_preserves_unknown_journal_then_queries_same_operation(self):
        helper = subject(); base = self.root/'storage-retention'; base.mkdir(mode=0o700)
        helper._save(base/'active-operation.json', OPERATION, RUN, 'unknown')
        before = (base/'active-operation.json').read_bytes()
        def prepare(params):
            self.assertEqual(before, (base/'active-operation.json').read_bytes())
            return prepared(params['run_id'], 'pending' if len(server.prepare_calls) == 1 else 'ready')
        server = Server(prepare_responder=prepare)
        result = self.run_retention(server, keep_run_id=RUN)
        self.assertEqual(OPERATION, result['operation_id'])
        self.assertEqual(['cap131', 'prepare', 'prepare', 'storage_retention:status'], server.trace)
        self.assertEqual([OPERATION], [p['run_id'] for p in server.calls])

    def test_scan_wait_cancel_and_deadline_preserve_current_and_legacy_journals(self):
        helper = subject()
        for outcome in ('retention_cancelled', 'retention_deadline'):
            for legacy_pending in (False, True):
                with self.subTest(outcome=outcome, legacy_pending=legacy_pending):
                    base = self.root/('wait-'+outcome+str(legacy_pending)); base.mkdir(mode=0o700)
                    helper._save(base/'active-operation.json', OPERATION, RUN, 'unknown')
                    paths = [base/'active-operation.json']; options = {}; stopped = [False]
                    if legacy_pending:
                        legacy_base, directory, _proof = self.legacy_intent()
                        paths.extend(p for p in directory.iterdir()); options['legacy_base'] = legacy_base
                    before = {p: p.read_bytes() for p in paths}
                    def prepare(params):
                        self.assertEqual(before, {p: p.read_bytes() for p in paths})
                        if outcome == 'retention_cancelled':
                            stopped[0] = True
                        else:
                            self.clock.ns += 300_000_000_000
                        return prepared(params['run_id'], 'pending')
                    server = Server(lambda _p: self.fail('Maintenance sent before scan wait ended'), prepare)
                    with self.assertRaisesRegex(ProbeError, outcome):
                        helper.run(server, base, clock=self.clock, sleep=self.clock.sleep,
                            cancelled=lambda: stopped[0], **options)
                    self.assertEqual([], server.calls)
                    self.assertEqual(before, {p: p.read_bytes() for p in paths})

    def test_failed_or_malformed_prepare_never_sends_maintenance(self):
        for change in ({'recovery_scan': 'failed', 'reason': 'recovery_scan_failed_io_retention_plan'}, {'extra': 1}, {'ready': 1},
                {'unpublished_run_ids': [RUN, RUN]}, {'recovery_scan': 'closed'}):
            with self.subTest(change=change):
                server = Server(prepare_responder=lambda p: prepared(p['run_id'], **change))
                notices = []
                with self.assertRaises(ProbeError):
                    self.run_retention(server, notice=notices.append)
                if change.get('recovery_scan') == 'failed':
                    self.assertTrue(any(change['reason'] in text for text in notices))
                self.assertEqual([], server.calls)
                self.assertFalse((self.root/'storage-retention/active-operation.json').exists())
        server = Server(prepare_responder=lambda _p: prepared(OPERATION))
        with self.assertRaises(ProbeError):
            self.run_retention(server)
        self.assertEqual([], server.calls)

    def test_prepare_retries_only_authenticated_storage_busy(self):
        forged = ProbeError('rpc_error'); forged.rpc_code = -32094; forged.error_shape_valid = True
        errors = [cycle.RemoteRpcError(-32094, 'unclassified', True),
            cycle.RemoteRpcError(-32094, 'malformed_remote_error', False),
            cycle.RemoteRpcError(-32004, 'unclassified', True), forged,
            ProbeError('rpc_deadline'), ProbeError('response_mac_mismatch')]
        for index, error in enumerate(errors):
            with self.subTest(error=index):
                server = Server(prepare_responder=lambda p: error if len(server.prepare_calls) == 1 else prepared(p['run_id']))
                base = self.root/('error-'+str(index))
                if index == 0:
                    result = subject().run(server, base, clock=self.clock, sleep=self.clock.sleep)
                    self.assertEqual('completed', result['state'])
                    self.assertEqual(2, len(server.prepare_calls))
                    self.assertEqual(['cleanup'], [p['action'] for p in server.calls])
                else:
                    with self.assertRaises(ProbeError) as caught:
                        subject().run(server, base, clock=self.clock, sleep=self.clock.sleep)
                    self.assertIs(error, caught.exception)
                    self.assertEqual(1, len(server.prepare_calls)); self.assertEqual([], server.calls)

    def test_scan_and_maintenance_share_one_deadline_including_legacy(self):
        for legacy_pending in (False, True):
            with self.subTest(legacy_pending=legacy_pending):
                self.clock = Clock(); options = {}
                if legacy_pending:
                    legacy_base, directory, _proof = self.legacy_intent(); options['legacy_base'] = legacy_base
                    before = (directory/'journal.json').read_bytes()
                def prepare(params):
                    return prepared(params['run_id'], 'pending' if len(server.prepare_calls) == 1 else 'ready')
                def storage(params):
                    if params['mode'] == 'storage_handover':
                        from test_evidence_handover128 import status as old_status
                        return envelope(old_status(state='queued', phase='verify'), 'storage_handover')
                    return envelope(retention_status(params['run_id'], params['keep_run_id'], state='running', phase='scan'))
                server = Server(storage, prepare)
                def sleep(_seconds):
                    self.clock.ns += 200_000_000_000
                with self.assertRaisesRegex(ProbeError, 'retention_deadline'):
                    subject().run(server, self.root/('shared-'+str(legacy_pending)), clock=self.clock,
                        sleep=sleep, **options)
                self.assertEqual(1, len(server.calls))
                if legacy_pending:
                    self.assertEqual(before, (directory/'journal.json').read_bytes())
                    self.assertNotIn('cap131', server.trace)

    def test_real_restart_requirement_is_preserved_after_scan_ready(self):
        server = Server(lambda p: envelope(retention_status(p['run_id'], p['keep_run_id'],
            state='blocked', phase='scan', reason='busy', restart_required=True)))
        current = self.run_retention(server)
        self.assertEqual(['cap131', 'prepare', 'storage_retention:cleanup'], server.trace)
        self.assertTrue(current['restart_required'])
        self.assertEqual(['cleanup'], [p['action'] for p in server.calls])

    def test_closed_payload_rejects_extra_keys_wrong_ids_types_and_count_overflow(self):
        helper = subject()
        changes = ({'extra': 1}, {'operation_id': RUN}, {'keep_run_id': RUN}, {'retired_runs': True},
            {'retired_runs': 257}, {'retired_directories': 257}, {'retired_bytes': helper.MAX_BYTES+1},
            {'preserved_runs': -1}, {'preserved_unpublished': False}, {'preserved_unknown': 257},
            {'restart_required': 1}, {'state': []}, {'phase': []}, {'reason': []},
            {'phase': 'reclaim'}, {'reason': 'changed'}, {'state': 'closed'},
            {'state': 'unavailable'})
        for change in changes:
            with self.subTest(change=change), self.assertRaisesRegex(ProbeError, 'retention_status_invalid'):
                helper.read_status(envelope(retention_status(**change)), OPERATION, None)
        maximum = retention_status(retired_runs=256, retired_directories=256,
            retired_bytes=helper.MAX_BYTES, preserved_runs=256, preserved_unpublished=256, preserved_unknown=256)
        self.assertEqual(maximum, helper.read_status(envelope(maximum), OPERATION, None))

    def test_cleanup_once_then_status_poll_preserves_keep_and_durable_intent(self):
        def responder(params):
            if params['action'] == 'cleanup':
                saved = subject()._load(self.root/'storage-retention'/'active-operation.json')
                self.assertEqual('unknown', saved['phase'])
                self.assertEqual(params['run_id'], saved['operation_id'])
                self.assertEqual(RUN, saved['keep_run_id'])
                return envelope(retention_status(params['run_id'], RUN, state='running', phase='scan'))
        server = Server(responder)
        current = self.run_retention(server, keep_run_id=RUN)
        self.assertEqual('completed', current['state'])
        self.assertEqual(['cleanup', 'status'], [p['action'] for p in server.calls])
        self.assertEqual(1, len({p['run_id'] for p in server.calls}))
        self.assertTrue(all(p['keep_run_id'] == RUN for p in server.calls))

    def test_uncertain_cleanup_resumes_same_operation_without_resending(self):
        first = Server(lambda _p: ProbeError('rpc_deadline'))
        with self.assertRaisesRegex(ProbeError, 'rpc_deadline'):
            self.run_retention(first, keep_run_id=RUN)
        pending = subject()._load(self.root/'storage-retention'/'active-operation.json')
        self.assertEqual('unknown', pending['phase'])
        resumed = Server()
        current = self.run_retention(resumed, keep_run_id=RUN)
        self.assertEqual(pending['operation_id'], current['operation_id'])
        self.assertEqual(['status'], [p['action'] for p in resumed.calls])
        self.assertEqual('completed', subject()._load(self.root/'storage-retention'/'active-operation.json')['phase'])

    def test_changed_keep_waits_for_old_terminal_before_new_cleanup(self):
        with self.assertRaises(ProbeError):
            self.run_retention(Server(lambda _p: ProbeError('rpc_deadline')), keep_run_id=RUN)
        old = subject()._load(self.root/'storage-retention'/'active-operation.json')
        server = Server()
        current = self.run_retention(server, keep_run_id=None)
        self.assertEqual(['status', 'cleanup'], [p['action'] for p in server.calls])
        self.assertEqual((old['operation_id'], RUN), (server.calls[0]['run_id'], server.calls[0]['keep_run_id']))
        self.assertNotEqual(old['operation_id'], current['operation_id'])
        self.assertIsNone(current['keep_run_id'])

    def test_unknown_unaccepted_operation_is_closed_before_fresh_operation(self):
        with self.assertRaises(ProbeError):
            self.run_retention(Server(lambda _p: ProbeError('rpc_deadline')), keep_run_id=RUN)
        old = subject()._load(self.root/'storage-retention'/'active-operation.json')
        def responder(params):
            if params['run_id'] != old['operation_id']:
                return None
            if params['action'] == 'status':
                return envelope(retention_status(params['run_id'], RUN, state='unavailable', phase='none', reason='not_found'))
            self.assertEqual('resolve', params['action'])
            return envelope(retention_status(params['run_id'], RUN, state='closed', phase='none', reason='not_accepted'))
        server = Server(responder)
        current = self.run_retention(server, keep_run_id=RUN)
        self.assertEqual(['status', 'resolve', 'cleanup'], [p['action'] for p in server.calls])
        self.assertEqual([old['operation_id']]*2, [p['run_id'] for p in server.calls[:2]])
        self.assertNotEqual(old['operation_id'], current['operation_id'])

    def test_unresolved_or_cancelled_operation_never_creates_another_cleanup(self):
        stopped = [False]
        def responder(params):
            stopped[0] = True
            return envelope(retention_status(params['run_id'], RUN, state='running', phase='reclaim'))
        server = Server(responder)
        with self.assertRaisesRegex(ProbeError, 'retention_cancelled'):
            self.run_retention(server, keep_run_id=RUN, cancelled=lambda: stopped[0])
        self.assertEqual(['cleanup'], [p['action'] for p in server.calls])
        resumed = Server(lambda p: envelope(retention_status(p['run_id'], RUN,
            state='failed', phase='reclaim', reason='changed')))
        with self.assertRaisesRegex(ProbeError, 'retention_unconfirmed'):
            self.run_retention(resumed, keep_run_id=None)
        self.assertEqual(['status', 'resolve'], [p['action'] for p in resumed.calls])
        self.assertEqual('unknown', subject()._load(self.root/'storage-retention'/'active-operation.json')['phase'])

    def legacy_intent(self, *, intent=True):
        from necroprobe import evidence_handover as legacy
        base = legacy.ensure_directory(self.root/'storage-handover')
        directory = legacy.ensure_directory(base/OPERATION, private_root=base)
        proof = dict(schema='ngg2-full-handover-proof-v1', inventory_sha256='a'*64,
            bundle_index_sha256='b'*64, bundle_bytes=3, volume_count=1,
            source_count=1, file_count=1, byte_count=3, verification='sha256-crc-fsync-v1')
        current = dict(operation_id=OPERATION, inventory_sha256=proof['inventory_sha256'])
        legacy.save_atomic(base/'active-operation.json', cycle.canonical(dict(
            schema='necroprobe-handover-selector-v1', operation_id=OPERATION)))
        legacy._journal(directory, current, 'retire_unknown' if intent else 'transfer', 1,
            proof if intent else None, intent)
        (directory/'volume-000000.zip').write_bytes(b'keep this completed custody volume')
        (directory/'volume-000001.zip.building-fixture').write_bytes(b'keep unfinished volume')
        return base, directory, proof

    def test_legacy_accepted_intent_uses_only_bounded_sameproof_status_before_cap131(self):
        from test_evidence_handover128 import status as old_status
        from necroprobe import evidence_handover as legacy
        base, directory, proof = self.legacy_intent()
        before = {p.name: p.read_bytes() for p in directory.iterdir() if p.name.startswith('volume-')}
        def responder(params):
            if params['mode'] != legacy.MODE:
                return None
            self.assertEqual('status', params['action']); self.assertEqual(proof, params['proof'])
            payload = old_status(state='completed', phase='done', bundle_index_sha256=proof['bundle_index_sha256'],
                bundle_bytes=3, volume_count=1)
            return envelope(payload, legacy.MODE)
        server = Server(responder)
        with patch.object(legacy, 'run', side_effect=AssertionError('fullcopy invoked')), \
                patch.object(legacy, '_resume_custody', side_effect=AssertionError('volume reopened')):
            self.run_retention(server, legacy_base=base)
        self.assertEqual(['cap128', 'storage_handover:status', 'cap131', 'storage_retention:cleanup'], server.events)
        self.assertEqual(['cap128', 'prepare', 'storage_handover:status', 'cap131', 'prepare',
            'storage_retention:cleanup'], server.trace)
        self.assertEqual('completed', legacy._load_journal(directory, OPERATION)['phase'])
        self.assertEqual(before, {p.name: p.read_bytes() for p in directory.iterdir() if p.name.startswith('volume-')})

    def test_legacy_unaccepted_copy_is_not_resumed_and_no_existing_volume_is_changed(self):
        from necroprobe import evidence_handover as legacy
        base, directory, _proof = self.legacy_intent(intent=False)
        originals = {p.name: p.read_bytes() for p in directory.iterdir()}
        server = Server()
        with patch.object(legacy, 'run', side_effect=AssertionError('fullcopy invoked')), \
                patch.object(legacy, '_resume_custody', side_effect=AssertionError('volume reopened')):
            self.run_retention(server, legacy_base=base)
        self.assertEqual(['cap131', 'storage_retention:cleanup'], server.events)
        self.assertEqual(originals, {p.name: p.read_bytes() for p in directory.iterdir()})

    def test_legacy_unknown_failure_blocks_cap131_gate_and_new_cleanup(self):
        base, directory, proof = self.legacy_intent()
        server = Server(lambda _p: ProbeError('rpc_deadline'))
        with self.assertRaisesRegex(ProbeError, 'rpc_deadline'):
            self.run_retention(server, legacy_base=base)
        self.assertEqual(['cap128', 'storage_handover:status'], server.events)
        saved = json.loads((directory/'journal.json').read_bytes())
        self.assertTrue(saved['retire_intent']); self.assertEqual(proof, saved['proof'])

    def test_legacy_intent_resolves_even_when_new_capability_gate_then_rejects_old_ipa(self):
        from test_evidence_handover128 import status as old_status
        base, directory, proof = self.legacy_intent()
        def responder(_params):
            payload = old_status(state='completed', phase='done', bundle_index_sha256=proof['bundle_index_sha256'],
                bundle_bytes=3, volume_count=1)
            return envelope(payload, 'storage_handover')
        server = Server(responder)
        def reject():
            server.events.append('cap131'); raise ProbeError('native_capability_missing')
        server.check_schema = reject
        with self.assertRaisesRegex(ProbeError, 'native_capability_missing'):
            self.run_retention(server, legacy_base=base)
        self.assertEqual(['cap128', 'storage_handover:status', 'cap131'], server.events)
        self.assertEqual('completed', json.loads((directory/'journal.json').read_bytes())['phase'])


class RetentionSelection131Tests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(); self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name); self.base = self.root/'test-126'; self.base.mkdir(mode=0o700)

    def record(self, run=RUN, *, published=True):
        record = cycle.fresh_record(run, protocol_spec=cycle.IRREGULAR_PROTOCOL)
        record.update(start_intent=True)
        if published:
            record.update(resolved=True, state='completed', published=True, export_id='2'*32,
                manifest_sha256='a'*64, archive_sha256='b'*64)
        cycle._journal(self.base, record)
        return record

    def closed_campaign(self):
        from necroprobe import campaign116 as campaign
        from test_continuous_client116 import status_wire
        root = '3'*32; child = '4'*32
        native = status_wire(terminal=True, second=True)['payload']
        native.update(root_id=root, active_run_id=child)
        native['children'][0].update(run_id=root)
        native['children'][1].update(run_id=child, predecessor_id=root)
        rows = []
        for descriptor in native['children']:
            run = descriptor['run_id']
            rows.append(dict(run_id=run, index=descriptor['index'], predecessor_id=descriptor['predecessor_id'],
                escrow_sha256=descriptor['escrow_sha256'], archive_name='test-126-'+run+'.zip',
                archive_sha256='a'*64, archive_bytes=99, outcome='unknown', assessment_adopted=False,
                stop_reason='unknown', controller_reason=17, restarts=0, moves=0, verified=True,
                diagnostic_only=False, verification_error=None, diagnostic_collection=None))
        ledger = campaign._fresh(root, test_number='126')
        ledger.update(start_intent=True, complete=True, collection_complete=True, state='stopped',
            stop_reason='unknown', native_status=native, runs=rows, index_source='live')
        campaign._save(self.base, ledger)
        self.record(child)
        return ledger

    def test_published_before_releases_all_past_and_after_keeps_last_child_for_entire_campaign(self):
        ledger = self.closed_campaign()
        with patch('necroprobe.test069._digest', side_effect=AssertionError('old ZIP read')):
            before = subject().selection(self.base)
            after = subject().selection(self.base, after=True)
            explicit = subject().selection(self.base, recovery_only=True)
        self.assertIsNone(before['keep_run_id']); self.assertFalse(before['recovery_required'])
        self.assertEqual(ledger['runs'][-1]['run_id'], after['keep_run_id'])
        self.assertEqual(after['keep_run_id'], explicit['keep_run_id'])

    def test_pending_campaign_keeps_root_and_requests_only_recovery(self):
        from necroprobe import campaign116 as campaign
        ledger = self.closed_campaign()
        ledger.update(collection_complete=False, complete=False, state='pending')
        campaign._save(self.base, ledger)
        selected = subject().selection(self.base)
        self.assertTrue(selected['recovery_required'])
        self.assertEqual(ledger['campaign_id'], selected['keep_run_id'])
        with self.assertRaisesRegex(ProbeError, 'retention_collection_incomplete'):
            subject().selection(self.base, after=True)

    def test_authoritative_per_run_journal_wins_over_stale_selector_published_boolean(self):
        self.record(published=True)
        selector = (self.base/'active-cycle.json').read_bytes()
        self.record(published=False)
        (self.base/'active-cycle.json').write_bytes(selector)
        selected = subject().selection(self.base)
        self.assertTrue(selected['recovery_required']); self.assertEqual(RUN, selected['keep_run_id'])

    def test_closed_prior_with_missing_archives_can_prepare_without_reading_any_old_zip(self):
        from necroprobe import campaign116 as campaign
        ledger = self.closed_campaign(); selected = subject().selection(self.base)
        history = self.base/'continuous-campaigns'/(ledger['campaign_id']+'.json')
        old_bytes = history.read_bytes()
        with patch.object(campaign.forensic, 'verify_closed_collection', side_effect=AssertionError('old ZIP checked')), \
                patch('necroprobe.test069._digest', side_effect=AssertionError('old ZIP read')):
            subject().prepare_next(self.base, selected, retention_status())
        fresh = campaign._load(self.base, test_number='126')
        self.assertFalse(fresh['start_intent']); self.assertFalse(fresh['collection_complete'])
        self.assertNotEqual(ledger['campaign_id'], fresh['campaign_id'])
        self.assertEqual(old_bytes, history.read_bytes())

    def test_prepared_selector_uses_ordinary_new_start_without_requiring_old_archive_presence(self):
        from necroprobe import campaign116 as campaign
        from test_continuous_client126 import ContinuousServer126
        from test_continuous_client116 import ContinuousClientRun116Tests
        self.closed_campaign(); selected = subject().selection(self.base)
        subject().prepare_next(self.base, selected, retention_status())
        server = ContinuousServer126(self.base)
        with patch.object(campaign.forensic, 'verify_closed_collection', side_effect=AssertionError('old ZIP checked')):
            result = ContinuousClientRun116Tests().run_client(server, self.base, self.root, test_number='126')
        self.assertTrue(result['ledger']['collection_complete'])
        self.assertEqual(1, len(server.start_requests))

    def test_new_history_before_selector_crash_keeps_old_authority_and_can_retry(self):
        from necroprobe import campaign116 as campaign
        ledger = self.closed_campaign(); selected = subject().selection(self.base)
        old = (self.base/'continuous-campaign.json').read_bytes()
        original = campaign.cycle._atomic
        def fail_selector(path, raw):
            if path.name == 'continuous-campaign.json':
                raise OSError('crash before selector replacement')
            original(path, raw)
        with patch.object(campaign.cycle, '_atomic', side_effect=fail_selector), self.assertRaises(OSError):
            subject().prepare_next(self.base, selected, retention_status())
        self.assertEqual(old, (self.base/'continuous-campaign.json').read_bytes())
        self.assertEqual(ledger, campaign._load(self.base, test_number='126'))
        subject().prepare_next(self.base, subject().selection(self.base), retention_status())
        self.assertFalse(campaign._load(self.base, test_number='126')['start_intent'])

    def test_pending_explicit_recovery_and_noncompleted_cleanup_never_prepare_a_new_root(self):
        self.closed_campaign()
        for selected, current in ((subject().selection(self.base, recovery_only=True), retention_status()),
                (subject().selection(self.base), retention_status(state='running', phase='scan')),
                (subject().selection(self.base), retention_status(preserved_unpublished=1)),
                (subject().selection(self.base), retention_status(preserved_unknown=1))):
            with self.subTest(current=current), self.assertRaisesRegex(ProbeError, 'retention_prepare_not_authorized'):
                subject().prepare_next(self.base, selected, current)

    def test_lost_or_corrupt_authoritative_selector_fails_closed_without_guessing_from_history(self):
        self.closed_campaign()
        (self.base/'continuous-campaign.json').unlink()
        with self.assertRaisesRegex(ProbeError, 'retention_campaign_selector_missing'):
            subject().selection(self.base)

    def test_finite_pending_fields_are_protected_even_with_inconsistent_running_state(self):
        from necroprobe import campaign099
        self.record()
        ledger = campaign099._new(False)
        ledger.update(state='running', pending_run_id=RUN, pending_publication=True)
        campaign099._save(self.base, ledger)
        selected = subject().selection(self.base)
        self.assertTrue(selected['recovery_required']); self.assertEqual(RUN, selected['keep_run_id'])

    def test_finite_published_pending_run_keeps_identity_when_active_selector_is_lost(self):
        from necroprobe import campaign099
        self.record()
        ledger = campaign099._new(False)
        ledger.update(state='pending', pending_run_id=RUN, pending_publication=True)
        campaign099._save(self.base, ledger)
        (self.base/'active-cycle.json').unlink()
        self.assertTrue((self.base/('cycle-'+RUN)/'journal.json').exists())
        selected = subject().selection(self.base)
        self.assertEqual(RUN, selected['keep_run_id']); self.assertTrue(selected['recovery_required'])
        ledger['pending_run_id'] = None
        campaign099._save(self.base, ledger)
        with self.assertRaisesRegex(ProbeError, 'retention_pending_identity_missing'):
            subject().selection(self.base)


class RetentionMain131Tests(unittest.TestCase):
    def invoke(self, args, selected, current):
        helper = subject(); held = [False]; events = []
        @contextmanager
        def lease():
            self.assertFalse(held[0]); held[0] = True; events.append('lock')
            try:
                yield
            finally:
                held[0] = False; events.append('unlock')
        def select(*_args, **_kwargs):
            self.assertTrue(held[0]); events.append('selection'); return selected
        def run(*_args, **kwargs):
            self.assertTrue(held[0]); self.assertTrue(kwargs['_lease_held'])
            self.assertEqual(selected['keep_run_id'], kwargs['keep_run_id'])
            events.append('cleanup'); return current
        def prepare(*_args):
            self.assertTrue(held[0]); events.append('prepare')
        with patch.object(helper.cycle, 'device_lock', lease), patch.object(helper, 'selection', select), \
                patch.object(helper, 'run', run), patch.object(helper, 'prepare_next', prepare), \
                patch.object(helper, 'load_pairing', return_value=(KEY, TOK)), \
                patch.object(helper, 'RetentionClient', return_value=Server()), redirect_stdout(io.StringIO()):
            result = helper.main(args)
        return result, events

    def test_selection_cleanup_and_prepared_selector_share_one_device_lease(self):
        selected = dict(keep_run_id=None, recovery_required=False, ledger={})
        code, events = self.invoke(['--before', '--until-target'], selected, retention_status())
        self.assertEqual(0, code)
        self.assertEqual(['lock', 'selection', 'cleanup', 'prepare', 'unlock'], events)

    def test_pending_before_routes_recovery_without_preparing_any_new_root(self):
        selected = dict(keep_run_id=RUN, recovery_required=True, ledger={})
        code, events = self.invoke(['--before', '--until-target'], selected,
            retention_status(keep=RUN, preserved_unpublished=1))
        self.assertEqual(3, code); self.assertNotIn('prepare', events)

    def test_unknown_or_unfinished_cleanup_never_prepares_new_start(self):
        selected = dict(keep_run_id=None, recovery_required=False, ledger={})
        for current in (retention_status(preserved_unknown=1),
                retention_status(state='closed', phase='none', reason='not_accepted')):
            with self.subTest(current=current):
                code, events = self.invoke(['--before', '--until-target'], selected, current)
                self.assertEqual(2, code); self.assertNotIn('prepare', events)

    def test_explicit_recovery_keeps_original_ledger_without_preparing_new_root(self):
        selected = dict(keep_run_id=RUN, recovery_required=False, ledger={})
        code, events = self.invoke(['--before', '--recovery'], selected, retention_status(keep=RUN))
        self.assertEqual(0, code); self.assertNotIn('prepare', events)


if __name__ == '__main__':
    unittest.main()
