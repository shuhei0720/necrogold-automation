"""Optional storage refusal metadata; procedural transport, not phone acceptance."""
import copy
import inspect
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from necroprobe import campaign116 as campaign
from necroprobe import native_cycle as cycle
from necroprobe import test116 as shared_entry
from necroprobe import test125 as previous
from necroprobe import test126 as entry
from necroprobe.crypto import Crypto
from necroprobe.rpc_diagnostics import RemoteRpcError, remote_error
from necroprobe.validation import ProbeError
from test_campaign_startup125 import Clock, prepared
from test_protocol import KEY, TOK
from test_rpc_diagnostics import seal
import test_start_admission126 as prior
from timer_support import TimerTestCase


MESSAGE = 'Campaign storage quota is unavailable.'
PRIVATE = 'PRIVATE_STORAGE_PATH_TOKEN_UUID'
REQUIRED = 244*1024*1024  # one TEST146 slot (trace room 88 MiB added)


def diagnostic(**changes):
    value = dict(schema='ngg2-storage-admission-v1', stage='reservation',
        failure_kind='limit', failure_code='campaign-namespace',
        condition='quota_namespace_count', namespace_count=128, available_bytes=None)
    value.update(changes)
    return value


def outer(value):
    return dict(outcome='definitive_not_started', retry_safe=True, storage_admission=value)


def valid_cases():
    values = []
    for code, kind in (('support-unavailable', 'io'), ('campaign-identity', 'invalid'),
            ('campaign-support', 'io'), ('support', 'invalid'), ('unclassified', 'other')):
        values.append(diagnostic(stage='quota_create', condition='quota_create',
            failure_code=code, failure_kind=kind, namespace_count=None))
    values.append(diagnostic(condition='reservation_identity', failure_kind='invalid',
        failure_code='campaign-reservation-identity', namespace_count=None))
    values.append(diagnostic(condition='quota_slot_count', failure_code='escrow-quota', namespace_count=None))
    for code, kind in (('support', 'io'), ('support', 'invalid'), ('namespace', 'invalid'),
            ('root', 'io'), ('directory', 'invalid'), ('enumerate', 'io'),
            ('enumerate-read', 'io'), ('session-entry', 'invalid')):
        values.append(diagnostic(condition='namespace_inspection', failure_kind=kind,
            failure_code=code, namespace_count=None))
    values.append(diagnostic(condition='quota_namespace_collision', namespace_count=1))
    values.append(diagnostic())
    values.append(diagnostic(condition='quota_required_bytes', failure_code='escrow-quota', namespace_count=0))
    for code, kind in (('campaign-support', 'io'), ('support', 'invalid'), ('space', 'io')):
        values.append(diagnostic(condition='space_inspection', failure_kind=kind,
            failure_code=code, namespace_count=127))
    for available in (0, REQUIRED-1):
        values.append(diagnostic(condition='quota_available_bytes', failure_code='escrow-quota',
            namespace_count=0, available_bytes=available))
    return values


class StorageAdmissionProtocol127Tests(TimerTestCase):
    def encrypted_error(self, data, *, message=MESSAGE, method='necro_native_start',
            params=None, code=-32095, fields=None, **options):
        payload = dict(error=dict(code=code, message=message, data=data))
        payload.update(fields or {})
        client = entry.DeviceClient126(lambda body, timeout: seal(body, payload, **options),
            KEY, TOK, crypto=Crypto(native=False), deadline_owner=self.timer)
        with self.assertRaises(ProbeError) as caught:
            client.call(method, prior.start_params() if params is None else params)
        return caught.exception

    def test_authenticated_current_storage_failure_preserves_only_closed_diagnostic(self):
        for value in valid_cases():
            with self.subTest(value=value):
                error = self.encrypted_error(outer(value))
                self.assertEqual(value, getattr(error, 'start_storage_diagnostic', None),
                    'the actual pre-admission storage condition must survive the authenticated response')
                self.assertEqual('cycle_start_storage_unavailable', error.admission_reason)
                self.assertEqual('unclassified', error.category)
                self.assertEqual('rpc_error', error.code)
                self.assertNotIn(MESSAGE, repr(vars(error)))

    def test_unknown_extra_missing_and_inconsistent_fields_drop_optional_diagnostic(self):
        cases = [dict(diagnostic(), extra=PRIVATE)]
        for key in diagnostic():
            value = diagnostic(); del value[key]; cases.append(value)
        for key, values in (
                ('schema', ('future', None)), ('stage', ('future', None)),
                ('failure_kind', ('future', None)), ('failure_code', (PRIVATE, None)),
                ('condition', ('future', None)),
                ('namespace_count', (True, -1, 129, 1.0, PRIVATE, [], {})),
                ('available_bytes', (True, -1, 2**63, 1.0, PRIVATE, [], {}))):
            cases.extend(diagnostic(**{key: value}) for value in values)
        cases += [diagnostic(namespace_count=None), diagnostic(namespace_count=127),
            diagnostic(available_bytes=1), diagnostic(stage='quota_create'),
            diagnostic(failure_kind='io'), diagnostic(failure_code='escrow-quota'),
            diagnostic(condition='quota_namespace_collision', namespace_count=0),
            diagnostic(condition='space_inspection', failure_kind='io', failure_code='space', namespace_count=128),
            diagnostic(condition='quota_available_bytes', failure_code='escrow-quota', namespace_count=0, available_bytes=REQUIRED),
            diagnostic(condition='quota_available_bytes', failure_code='escrow-quota', namespace_count=0, available_bytes=None),
            diagnostic(stage='quota_create', condition='quota_create', failure_kind='invalid',
                failure_code='support', namespace_count=0)]
        cases.extend(diagnostic(stage='quota_create', condition='quota_create', failure_kind=kind,
            failure_code='unclassified', namespace_count=None) for kind in ('invalid', 'io', 'limit'))
        for value in cases:
            with self.subTest(value=value):
                error = self.encrypted_error(outer(value))
                self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))
                self.assertEqual('cycle_start_storage_unavailable', error.admission_reason)
                self.assertNotIn(PRIVATE, repr(vars(error))+str(error))

    def test_non_storage_refusals_and_request_mismatch_never_adopt_storage_metadata(self):
        for message in (prior.MESSAGES[0][1], prior.MESSAGES[3][1], MESSAGE+' '+PRIVATE, PRIVATE):
            with self.subTest(message=message):
                error = self.encrypted_error(outer(diagnostic()), message=message)
                self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))
        for method, params in (('necro_native_cancel', dict(run_id=prior.ROOT)),
                ('necro_native_start', dict(prior.start_params(), initial_restart=1)),
                ('necro_native_start', dict(prior.start_params(), extra=True))):
            error = remote_error(dict(error=dict(code=-32095, message=MESSAGE, data=outer(diagnostic()))), method, params)
            self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))
        error = self.encrypted_error(outer(diagnostic()), code=-32004)
        self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))

    def test_bad_mac_id_and_error_shape_keep_existing_unknown_handling(self):
        for options, expected in (({'corrupt_mac': True}, 'response_mac_mismatch'),
                ({'wrong_id': True}, 'response_id_mismatch')):
            with self.subTest(options=options):
                error = self.encrypted_error(outer(diagnostic()), **options)
                self.assertEqual(expected, error.code)
                self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))
                self.assertFalse(hasattr(error, 'rpc_code'))
        error = self.encrypted_error(outer(diagnostic()), fields={'result': {}})
        self.assertIs(False, error.error_shape_valid)
        self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))

    def test_missing_old_and_future_data_keep_existing_storage_reason(self):
        cases = (None, {}, dict(outcome='definitive_not_started', retry_safe=True),
            dict(outer(diagnostic()), private=PRIVATE), dict(outer(diagnostic()), retry_safe=1),
            dict(outer(diagnostic()), outcome='not_sent'), outer(None))
        for data in cases:
            with self.subTest(data=data):
                error = self.encrypted_error(data)
                self.assertIsNone(getattr(error, 'start_storage_diagnostic', None))
                self.assertEqual('cycle_start_storage_unavailable', error.admission_reason)

    def test_constructor_copies_and_revalidates_safe_optional_property(self):
        value = diagnostic()
        options = ({'start_storage_diagnostic': value}
            if 'start_storage_diagnostic' in inspect.signature(RemoteRpcError).parameters else {})
        error = RemoteRpcError(-32095, 'unclassified', True,
            admission_reason='cycle_start_storage_unavailable', **options)
        self.assertEqual(value, getattr(error, 'start_storage_diagnostic', None))
        value['namespace_count'] = 1
        self.assertEqual(128, error.start_storage_diagnostic['namespace_count'])


class StorageStartupServer127(prior.StartupServer126):
    def __init__(self, base, sequence, **options):
        super().__init__(base, sequence, **options)
        self.storage_data = outer(diagnostic())
        self.forced_storage = None

    def call(self, method, params):
        def refusal(message, *, params=None, method='necro_native_start', code=-32095, malformed=False):
            response = dict(error=dict(code=code, message=message, data=self.storage_data))
            if malformed:
                response['result'] = {}
            error = remote_error(response, method, params)
            if self.forced_storage is not None:
                error.start_storage_diagnostic = self.forced_storage
            return error
        with patch.object(prior, 'refusal', refusal):
            return super().call(method, params)


class StorageAdmissionCampaign127Tests(unittest.TestCase):
    run_campaign = prior.StartAdmissionCampaign126Tests.run_campaign

    def test_ready_refusal_returns_current_diagnostic_without_post_or_cancel_replay(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary); base = destination/'test-126'; base.mkdir()
            server = StorageStartupServer127(base, [prepared(notification='pending'), prepared(ready=True, scan='ready')])
            result = self.run_campaign(server, base, destination, Clock())
            self.assertEqual(diagnostic(), result.get('start_storage_diagnostic'))
            self.assertEqual('cycle_start_storage_unavailable', result['stop_reason'])
            self.assertFalse(result['ledger']['start_intent'])
            self.assertFalse(result['ledger']['cancel_intent'])
            self.assertEqual(1, len(server.start_requests))
            self.assertEqual(2, server.prepares)
            self.assertFalse(any(method == 'necro_native_cancel' for method, _ in server.calls))

    def test_storage_metadata_never_changes_ledger_schema_or_local_journal(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary); base = destination/'test-126'; base.mkdir()
            server = StorageStartupServer127(base, [prepared(ready=True, scan='ready')])
            result = self.run_campaign(server, base, destination, Clock())
            self.assertEqual(diagnostic(), result.get('start_storage_diagnostic'))
            self.assertEqual(campaign.LEDGER_KEYS, set(result['ledger']))
            for path in (base/'continuous-campaign.json',
                    base/'continuous-campaigns'/(result['ledger']['campaign_id']+'.json')):
                saved = json.loads(path.read_bytes())
                self.assertEqual(campaign.LEDGER_KEYS, set(saved))
                self.assertNotIn('storage_admission', path.read_text())
            self.assertEqual([], list(base.glob('*diagnostic*')))

    def test_manual_next_invocation_has_no_stale_metadata_and_rechecks_prepare(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary); base = destination/'test-126'; base.mkdir()
            server = StorageStartupServer127(base, [prepared(ready=True, scan='ready')])
            first = self.run_campaign(server, base, destination, Clock())
            root = first['ledger']['campaign_id']; server.calls.clear()
            second = self.run_campaign(server, base, destination, Clock())
            self.assertEqual(diagnostic(), first.get('start_storage_diagnostic'))
            self.assertIsNone(second.get('start_storage_diagnostic'))
            self.assertEqual(root, second['ledger']['campaign_id'])
            self.assertEqual('schema', server.calls[0][0])
            self.assertEqual('prepare', server.calls[1][1]['mode'])
            self.assertEqual(2, len(server.start_requests))

    def test_untrusted_or_other_refusals_cannot_attach_storage_metadata(self):
        for malformed, message in ((True, MESSAGE), (False, prior.MESSAGES[0][1])):
            with self.subTest(malformed=malformed), tempfile.TemporaryDirectory() as temporary:
                destination = Path(temporary); base = destination/'test-126'; base.mkdir()
                server = StorageStartupServer127(base, [prepared(ready=True, scan='ready')], message=message)
                server.malformed_refusal = malformed; server.forced_storage = diagnostic()
                result = self.run_campaign(server, base, destination, Clock())
                self.assertIsNone(result.get('start_storage_diagnostic'))
                self.assertIs(malformed, result['ledger']['start_intent'])
                self.assertEqual(1, len(server.start_requests))

    def test_old_client_and_invalid_metadata_keep_existing_fallback(self):
        for selected, value, number in ((previous.DeviceClient125, diagnostic(), '125'),
                (entry.DeviceClient126, dict(diagnostic(), extra=PRIVATE), '126')):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as temporary:
                destination = Path(temporary); base = destination/('test-'+number); base.mkdir()
                server = StorageStartupServer127(base, [prepared(ready=True, scan='ready')], selected=selected)
                server.forced_storage = value
                result = self.run_campaign(server, base, destination, Clock(), test_number=number)
                self.assertIsNone(result.get('start_storage_diagnostic'))
                self.assertFalse(result['ledger']['start_intent'])
                self.assertEqual('cycle_start_storage_unavailable' if number == '126' else
                    'cycle_start_not_admitted', result['stop_reason'])


class StorageAdmissionEntry127Tests(unittest.TestCase):
    def output(self, value, *, reason='cycle_start_storage_unavailable', started=False):
        ledger = campaign._fresh(test_number='126')
        ledger.update(state='pending', start_intent=started, last_error=reason)
        result = dict(ledger=ledger, campaign_archive=None, stop_reason=reason, record=None,
            start_storage_diagnostic=value)
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as temporary, patch.object(Path, 'home', return_value=Path(temporary)), \
                patch.object(shared_entry, 'load_pairing', return_value=(KEY, TOK)), \
                patch.object(campaign, 'run', return_value=result), redirect_stdout(output):
            self.assertEqual(2, entry.main(['--until-target', '--python-crypto']))
        return output.getvalue()

    def test_namespace_count_line_shows128_and_original_limit(self):
        output = self.output(diagnostic())
        self.assertIn('128', output)
        self.assertIn('保存件数', output)
        self.assertIn('上限', output)
        self.assertIn('ゲームは開始していません', output)
        self.assertNotIn('通常コマンドを再実行', output)
        self.assertNotIn('--recovery', output)

    def test_storage_owner_validation_is_explained_without_misreporting_capacity(self):
        output = self.output(diagnostic(stage='quota_create', condition='quota_create',
            failure_kind='invalid', failure_code='support', namespace_count=None))
        self.assertIn('所有者', output)
        self.assertIn('検証', output)
        self.assertNotIn('空き容量不足です', output)

    def test_unmeasured_values_are_never_printed_as_zero_or_inferred_from_phone(self):
        output = self.output(diagnostic(stage='quota_create', condition='quota_create',
            failure_kind='io', failure_code='campaign-support', namespace_count=None))
        self.assertIn('未計測', output)
        self.assertNotIn('5820', output)
        self.assertNotIn('保存件数: 0', output)
        self.assertNotIn('空き容量: 0', output)

    def test_invalid_stale_and_nonstorage_metadata_are_not_displayed(self):
        baseline = self.output(None)
        for value in (dict(diagnostic(), extra=PRIVATE), dict(diagnostic(), namespace_count=True)):
            with self.subTest(value=value):
                output = self.output(value)
                self.assertEqual(baseline, output)
                self.assertNotIn(PRIVATE, output)
        for reason, started in (('cycle_start_owner_paused', False), ('rpc_error', True)):
            with self.subTest(reason=reason, started=started):
                self.assertEqual(self.output(None, reason=reason, started=started),
                    self.output(diagnostic(), reason=reason, started=started))


if __name__ == '__main__':
    unittest.main()
