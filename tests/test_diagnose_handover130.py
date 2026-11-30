"""The iSH diagnostic must only replay existing data and emit fixed metrics."""
import importlib.util
import io
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
import zipfile

from necroprobe import evidence_handover as subject
from necroprobe.validation import ProbeError
from necroprobe.crypto import Crypto
from test_evidence_handover128 import OPERATION, ArtifactClient, catalog_fixture, sha
from test_protocol import KEY, TOK
from test_rpc_diagnostics import decode_request, seal
from timer_support import TimerTestCase

SPEC = importlib.util.spec_from_file_location('diagnose_handover130',
    Path(__file__).resolve().parents[1]/'tools'/'diagnose_handover130.py')
diagnostic = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diagnostic)


class DiagnosticReadOnlyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.directory = self.home/'.necroprobe'/'storage-handover'/OPERATION
        self.directory.mkdir(parents=True, mode=0o700)
        for path in self.directory.parents:
            if path == self.home:
                break
            path.chmod(0o700)
        (self.home/'.necroprobe'/'restart.lock').touch(mode=0o600)
        raw, self.current, files = catalog_fixture((bytes(range(256))*512,))
        rows = [json.loads(line) for line in raw.splitlines()]
        rows[2].update(name='frame-0000000000000001.rgba', artifact_kind='raw',
            artifact_id=sha(b'frame-0000000000000001.rgba'))
        raw = b''.join(subject.cycle.canonical(row)+b'\n' for row in rows)
        self.current.update(inventory_sha256=sha(raw), inventory_bytes=len(raw))
        self.files = [(rows[1], rows[2], files[0][2])]
        self.write(self.directory/'inventory.ndjson', raw)
        self.write(self.directory.parent/'active-operation.json', subject.cycle.canonical(dict(
            schema='necroprobe-handover-selector-v1', operation_id=OPERATION)))
        self.journal = dict(schema='necroprobe-handover-journal-v1', operation_id=OPERATION,
            inventory_sha256=sha(raw), phase='transfer', volume_count=1,
            retire_intent=False, proof=None, last_error=None)
        self.write(self.directory/'journal.json', subject.cycle.canonical(self.journal))
        self.member = 'NGG2Cycles/'+rows[1]['directory']+'/'+rows[2]['name']
        self.archive(self.member)
        self.client = ArtifactClient(raw, self.current, self.files)
        original = self.client.call
        def call(method, params):
            reply = original(method, params)
            reply.timings = dict(zip(diagnostic.TIMES, (10, 20, 120, 150, 220, 250)))
            return reply
        self.client.call = call
        self.client.check_schema = lambda: None

    def write(self, path, raw):
        path.write_bytes(raw)
        path.chmod(0o600)

    def archive(self, member):
        path = self.directory/'volume-000000.zip'
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
            info = zipfile.ZipInfo(member)
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, self.files[0][2])
        path.chmod(0o600)

    def snapshot(self):
        return {str(path.relative_to(self.home)): (path.stat().st_mode, path.read_bytes())
            for path in self.home.rglob('*') if path.is_file()}

    def run_diagnostic(self):
        output = io.StringIO()
        crypto = SimpleNamespace(engine='python', xor=lambda key, nonce, data: data)
        def factory(*args, **kwargs):
            self.client.deadline_owner = kwargs['deadline_owner']
            return self.client
        with patch.object(diagnostic, 'readonly_client_type', return_value=factory), \
                patch.object(subject, 'Crypto', return_value=crypto), \
                patch.object(subject, 'load_pairing', return_value=(b'PRIVATE_KEY'*4, 'PRIVATE_TOKEN')), \
                redirect_stdout(output):
            result = diagnostic.diagnose(subject, self.home)
        text = output.getvalue()
        for private in ('PRIVATE_KEY', 'PRIVATE_TOKEN', OPERATION, self.member, str(self.home), 'data_base64'):
            self.assertNotIn(private, text)
        return result, text

    def test_only_three_offset_zero_reads_and_no_local_mutations(self):
        before = self.snapshot()
        result, output = self.run_diagnostic()
        self.assertEqual(0, result)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(['status', 'chunk', 'chunk', 'chunk'],
            [params['action'] for method, params in self.client.calls])
        self.assertTrue(all(params['offset'] == 0 for method, params in self.client.calls[1:]))
        self.assertEqual(3, output.count('request_crypto_ms='))
        self.assertIn('sample_deflate level=6 bytes=65536', output)
        self.assertIn('DIAG130 complete', output)

    def test_nonready_never_refreshes_or_reads_chunks(self):
        for state, phase, reason in (('queued', 'preview', 'none'), ('blocked', 'transfer', 'changed')):
            with self.subTest(state=state):
                self.current.update(state=state, phase=phase, reason=reason)
                self.client.calls.clear(); before = self.snapshot()
                result, output = self.run_diagnostic()
                self.assertEqual(2, result)
                self.assertIn('stop=not_ready', output)
                self.assertEqual(['status'], [params['action'] for method, params in self.client.calls])
                self.assertEqual(before, self.snapshot())

    def expired_transport(self, *, changed=False, chunk_error=False):
        self.current.update(state='blocked', phase='transfer', reason='expired')
        backend = self.client; calls = []
        def transport(body, timeout):
            nonce, request = decode_request(body)
            params = request['params']; calls.append(dict(params))
            if params['action'] == 'chunk' and chunk_error:
                return seal(body, dict(error=dict(code=-32096, message='PRIVATE_REMOTE_MESSAGE')))
            reply = backend.call(request['method'], params)
            if params['action'] == 'preview':
                reply.result['payload'].update(state='ready', phase='transfer', reason='none')
                if changed:
                    reply.result['payload']['inventory_sha256'] = 'b'*64
            return seal(body, dict(result=reply.result))
        self.client = diagnostic.readonly_client_type(subject)(transport, KEY, TOK, crypto=Crypto(native=False))
        self.client.check_schema = lambda: None
        self.client.calls = calls

    def test_initial_authenticated_expired_snapshot_refreshes_once_then_reads_three(self):
        self.expired_transport()
        before = self.snapshot()
        result, output = self.run_diagnostic()
        self.assertEqual(0, result)
        self.assertEqual(['status', 'preview', 'chunk', 'chunk', 'chunk'],
            [params['action'] for params in self.client.calls])
        self.assertEqual(1, output.count('DIAG130 fresh=once'))
        self.assertIn('summary engine=python fresh=1 bytes=65536', output)
        self.assertEqual(before, self.snapshot())

    def test_initial_expiry_changed_snapshot_or_expired_read_never_refreshes_twice(self):
        for option, actions in ((dict(changed=True), ['status', 'preview']),
                (dict(chunk_error=True), ['status', 'preview', 'chunk'])):
            with self.subTest(option=option):
                # Each variant gets a fresh backend, not a nested previous transport.
                raw = (self.directory/'inventory.ndjson').read_bytes()
                self.client = ArtifactClient(raw, self.current, self.files)
                self.expired_transport(**option)
                before = self.snapshot()
                result, output = self.run_diagnostic()
                self.assertEqual(2, result)
                self.assertEqual(actions, [params['action'] for params in self.client.calls])
                self.assertEqual(1, output.count('DIAG130 fresh=once'))
                self.assertEqual(before, self.snapshot())

    def test_incomplete_or_ineligible_expired_snapshot_never_previews(self):
        baseline = dict(self.current, state='blocked', phase='transfer', reason='expired')
        for changes in (dict(file_count=None), dict(inventory_bytes=None), dict(expires_at_ns=None),
                dict(pending_count=1), dict(restart_required=True), dict(phase='preview')):
            with self.subTest(changes=changes):
                self.current.clear(); self.current.update(baseline, **changes)
                self.client.calls.clear()
                result, output = self.run_diagnostic()
                self.assertEqual(2, result)
                self.assertEqual(['status'], [params['action'] for method, params in self.client.calls])
                self.assertIn('stop=not_ready', output)
                self.assertNotIn('fresh=once', output)

    def test_retire_intent_and_missing_volume_block_before_network(self):
        self.journal['retire_intent'] = True
        self.journal['phase'] = 'retire_unknown'
        self.journal['proof'] = dict(schema='ngg2-full-handover-proof-v1',
            verification='sha256-crc-fsync-v1', inventory_sha256=self.current['inventory_sha256'],
            bundle_index_sha256='a'*64, bundle_bytes=1024, volume_count=1, source_count=1,
            file_count=1, byte_count=self.current['byte_count'])
        self.write(self.directory/'journal.json', subject.cycle.canonical(self.journal))
        result, output = self.run_diagnostic()
        self.assertEqual(2, result)
        self.assertIn('stop=diagnostic_no_completed_volume', output)
        self.assertEqual([], self.client.calls)
        self.journal['retire_intent'] = False
        self.journal.update(phase='transfer', proof=None)
        self.write(self.directory/'journal.json', subject.cycle.canonical(self.journal))
        (self.directory/'volume-000000.zip').unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_diagnostic()
        self.assertEqual([], self.client.calls)

    def test_busy_lock_stops_without_rpc_or_writes(self):
        before = self.snapshot()
        with diagnostic.read_lock(subject, self.home):
            result, output = self.run_diagnostic()
        self.assertEqual(2, result)
        self.assertIn('stop=already_running', output)
        self.assertEqual([], self.client.calls)
        self.assertEqual(before, self.snapshot())

    def test_wrong_archive_member_cannot_be_used_as_read_authority(self):
        self.archive('PRIVATE_WRONG_MEMBER')
        result, output = self.run_diagnostic()
        self.assertEqual(2, result)
        self.assertIn('stop=handover_bundle_invalid', output)
        self.assertNotIn('PRIVATE_WRONG_MEMBER', output)
        self.assertEqual(['status'], [params['action'] for method, params in self.client.calls])

    def test_malformed_remote_chunk_is_rejected_without_data_output(self):
        original = self.client.call
        def corrupt(method, params):
            reply = original(method, params)
            if params['action'] == 'chunk':
                reply.result['payload']['data_base64'] = 'PRIVATE_MALFORMED_BASE64'
            return reply
        self.client.call = corrupt
        before = self.snapshot()
        result, output = self.run_diagnostic()
        self.assertEqual(2, result)
        self.assertIn('stop=handover_chunk_invalid', output)
        self.assertNotIn('PRIVATE_MALFORMED_BASE64', output)
        self.assertEqual(['status', 'chunk'], [params['action'] for method, params in self.client.calls])
        self.assertEqual(before, self.snapshot())

    def test_duplicate_selector_key_is_rejected_before_rpc(self):
        self.write(self.directory.parent/'active-operation.json',
            b'{"schema":"necroprobe-handover-selector-v1","operation_id":"'+OPERATION.encode()+
            b'","operation_id":"'+OPERATION.encode()+b'"}')
        self.assertEqual(2, self.run_diagnostic()[0])
        self.assertEqual([], self.client.calls)

    def test_client_rejects_mutations_nonzero_offsets_and_proof_status(self):
        client = diagnostic.readonly_client_type(subject)(lambda *args: b'')
        common = dict(run_id=OPERATION, mode=subject.MODE)
        for action in ('preview', 'retire', 'inventory'):
            with self.subTest(action=action), self.assertRaises(ProbeError):
                client._validate(subject.cycle.IRREGULAR_PROTOCOL.query, dict(common, action=action))
        with self.assertRaises(ProbeError):
            client._validate(subject.cycle.IRREGULAR_PROTOCOL.query, dict(common, action='status', proof={}))
        with self.assertRaises(ProbeError):
            client._validate(subject.cycle.IRREGULAR_PROTOCOL.query, dict(common, action='chunk',
                inventory_sha256='a'*64, source_id='b'*64, artifact_id='c'*64, offset=65536))
        with self.assertRaises(ProbeError):
            client._validate('device_info', {})
        client._validate(subject.cycle.IRREGULAR_PROTOCOL.query, dict(common, action='status'))

    def test_cli_parse_errors_do_not_echo_private_arguments(self):
        result = subprocess.run([sys.executable, '-B', str(Path(diagnostic.__file__)),
            '--source', 'PRIVATE_SOURCE_PATH', '--PRIVATE_UNKNOWN_ARGUMENT'], capture_output=True, text=True)
        self.assertEqual(2, result.returncode)
        self.assertEqual('DIAG130 stop=diagnostic_local_invalid\n', result.stdout)
        self.assertEqual('', result.stderr)


class DiagnosticAuthenticatedRefreshTests(TimerTestCase):
    def client_for(self, *, failure='expired', changed=False, fail_again=False):
        self.calls = []; self.reads = 0
        catalog, self.current, files = catalog_fixture((b'x'*65536,))
        self.item = files[0][1]
        artifact = ArtifactClient(catalog, self.current, files)
        def transport(body, timeout):
            nonce, request = decode_request(body)
            params = request['params']; self.calls.append(dict(params))
            if params['action'] == 'chunk':
                self.reads += 1
                if self.reads == 1 or fail_again:
                    if failure == 'timeout':
                        raise ProbeError('rpc_deadline')
                    fields = dict(error=dict(code=-32096, message='PRIVATE_REMOTE_MESSAGE'))
                    if failure == 'malformed':
                        fields['error']['message'] = 1
                    return seal(body, fields, corrupt_mac=failure == 'mac')
                result = artifact.call(request['method'], params).result
                return seal(body, dict(result=result))
            self.assertEqual('preview', params['action'])
            current = dict(self.current)
            if changed:
                current['inventory_sha256'] = 'b'*64
            result = artifact.call(request['method'], params).result
            result['payload'] = current
            return seal(body, dict(result=result))
        client = diagnostic.readonly_client_type(subject)(transport, KEY, TOK,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        params = dict(run_id=OPERATION, mode=subject.MODE, action='chunk',
            inventory_sha256=self.current['inventory_sha256'], source_id=self.item['source_id'],
            artifact_id=self.item['artifact_id'], offset=0)
        return client, params

    def test_authenticated_expired_read_refreshes_once_and_replays_identical_request(self):
        client, params = self.client_for()
        with redirect_stdout(io.StringIO()):
            reply, fresh = diagnostic.first_read(subject, client, params, self.current)
        self.assertEqual(1, fresh)
        self.assertEqual(['chunk', 'preview', 'chunk'], [row['action'] for row in self.calls])
        self.assertEqual(self.calls[0], self.calls[2])
        self.assertEqual(b'x'*65536, subject.artifact_chunk(reply.result, OPERATION,
            self.current['inventory_sha256'], self.item, 0))
        with self.assertRaises(ProbeError):
            client._validate(subject.cycle.IRREGULAR_PROTOCOL.query,
                dict(run_id=OPERATION, mode=subject.MODE, action='preview'))

    def test_changed_inventory_never_replays_and_second_read_failure_never_refreshes_twice(self):
        for options, actions in ((dict(changed=True), ['chunk', 'preview']),
                (dict(fail_again=True), ['chunk', 'preview', 'chunk'])):
            with self.subTest(options=options):
                client, params = self.client_for(**options)
                with redirect_stdout(io.StringIO()), self.assertRaises(ProbeError):
                    diagnostic.first_read(subject, client, params, self.current)
                self.assertEqual(actions, [row['action'] for row in self.calls])

    def test_timeout_mac_and_malformed_error_never_authorize_preview(self):
        for failure in ('timeout', 'mac', 'malformed'):
            with self.subTest(failure=failure):
                client, params = self.client_for(failure=failure)
                with redirect_stdout(io.StringIO()), self.assertRaises(ProbeError):
                    diagnostic.first_read(subject, client, params, self.current)
                self.assertEqual(['chunk'], [row['action'] for row in self.calls])


if __name__ == '__main__':
    unittest.main()
