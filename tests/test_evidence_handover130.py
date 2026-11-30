"""Bounded compressed custody transfer; these are procedural protocol tests."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib
import zipfile

from necroprobe import evidence_handover as module
from necroprobe import native_cycle as cycle
from necroprobe.crypto import Crypto
from necroprobe.validation import ProbeError
from test_evidence_handover128 import (OPERATION, ArtifactClient, HostClock, LifecycleClient,
    catalog_fixture, envelope, sha, status)
from test_protocol import KEY, TOK
from test_rpc_diagnostics import decode_request, seal
from timer_support import TimerTestCase

CAPABILITY = 'necrogold_native_storage_handover130_v1'
PLAIN = 1024*1024
ENCODED = 256*1024
LEASE = 300_000_000_000


def compressed_payload(data, current, item, offset=0, *, encoding='deflate-raw', remaining=LEASE):
    plain = data[offset:offset+(PLAIN if encoding == 'deflate-raw' else ENCODED)]
    compressor = zlib.compressobj(1, zlib.DEFLATED, -15)
    encoded = compressor.compress(plain)+compressor.flush() if encoding == 'deflate-raw' else plain
    return dict(schema='ngg2-storage-compressed-chunk-v1', operation_id=OPERATION,
        inventory_sha256=current['inventory_sha256'], source_id=item['source_id'], artifact_id=item['artifact_id'],
        offset=offset, total_bytes=len(data), sha256=sha(data), data_base64=base64.b64encode(encoded).decode(),
        next_offset=offset+len(plain), eof=offset+len(plain) == len(data),
        encoding=encoding, plain_bytes=len(plain), lease_remaining_ns=remaining)


def decoded(payload, current, item, offset=0):
    function = getattr(module, 'artifact_compressed_chunk', None)
    if function is None:
        # The actual pre-change validator rejects the new closed schema.
        return module.artifact_chunk(envelope(payload), OPERATION, current['inventory_sha256'], item, offset), None
    parts, lease = function(envelope(payload), OPERATION, current['inventory_sha256'], item, offset)
    blocks = list(parts)
    if not all(type(block) is bytes and 0 < len(block) <= 65536 for block in blocks):
        raise AssertionError('decoded custody stream exceeded 64KiB pieces')
    return b''.join(blocks), lease


class CompressedWire130Tests(unittest.TestCase):
    def test_direct_empty_artifact_identity_preserves_old_zero_byte_protocol_compatibility(self):
        data = b''
        _catalog, current, files = catalog_fixture((data,)); item = files[0][1]
        payload = compressed_payload(data, current, item, encoding='identity')
        result = None; code = None
        try:
            result = decoded(payload, current, item)
        except ProbeError as error:
            code = error.code
        self.assertIsNone(code, 'direct empty identity must retain byte-for-byte compatibility, got '+str(code))
        self.assertEqual((b'', LEASE), result)
        for change in (dict(encoding='deflate-raw'), dict(offset=65536), dict(plain_bytes=1),
                dict(next_offset=1), dict(data_base64='YQ=='), dict(eof=False)):
            with self.subTest(change=tuple(change)), self.assertRaisesRegex(ProbeError, 'handover_compressed_chunk_invalid'):
                decoded(dict(payload, **change), current, item)

    def test_one_mebibyte_compressed_reply_is_validated_and_streamed_in_64k_parts(self):
        data = bytes(range(256))*4096
        catalog, current, files = catalog_fixture((data,))
        item = files[0][1]
        payload = compressed_payload(data, current, item)
        result = None; code = None
        try:
            result = decoded(payload, current, item)
        except ProbeError as error:
            code = error.code
        self.assertIsNone(code, 'compressed protocol must carry a bounded 1MiB slice, got '+str(code))
        self.assertEqual((data, LEASE), result)

    def test_identity_is_exactly_256k_and_final_compressed_tail_preserves_bytes(self):
        data = bytes(range(256))*6000
        _catalog, current, files = catalog_fixture((data,)); item = files[0][1]
        for encoding, offset in (('identity', 0), ('identity', PLAIN+ENCODED), ('deflate-raw', PLAIN)):
            with self.subTest(encoding=encoding, offset=offset):
                payload = compressed_payload(data, current, item, offset, encoding=encoding)
                raw, remaining = decoded(payload, current, item, offset)
                self.assertEqual(data[offset:payload['next_offset']], raw)
                self.assertEqual(LEASE, remaining)

    def test_closed_fields_identity_size_lease_bounds_and_inventory_binding(self):
        data = b'a'*PLAIN
        _catalog, current, files = catalog_fixture((data,)); item = files[0][1]
        good = compressed_payload(data, current, item)
        changes = [dict(extra='PRIVATE'), dict(encoding='gzip'), dict(plain_bytes=True),
            dict(plain_bytes=PLAIN-1), dict(next_offset=0), dict(offset=True), dict(total_bytes=True),
            dict(eof=1), dict(inventory_sha256='f'*64), dict(source_id='f'*64), dict(artifact_id='f'*64),
            dict(sha256='f'*64), dict(lease_remaining_ns=True), dict(lease_remaining_ns=-1),
            dict(lease_remaining_ns=LEASE+1), dict(data_base64=base64.b64encode(b'a'*(ENCODED+1)).decode()),
            dict(encoding='identity', plain_bytes=ENCODED, next_offset=ENCODED, eof=False)]
        for change in changes:
            with self.subTest(change=tuple(change)), self.assertRaisesRegex(ProbeError, 'handover_compressed_chunk_invalid'):
                decoded(dict(good, **change), current, item)

    def test_inflate_rejects_truncated_concatenated_trailing_wrong_wrapper_and_overrun(self):
        data = b'a'*PLAIN
        _catalog, current, files = catalog_fixture((data,)); item = files[0][1]
        good = compressed_payload(data, current, item)
        encoded = base64.b64decode(good['data_base64'])
        larger = zlib.compressobj(1, zlib.DEFLATED, -15)
        bomb = larger.compress(data+b'a')+larger.flush()
        short = zlib.compressobj(1, zlib.DEFLATED, -15)
        shorter = short.compress(data[:-1])+short.flush()
        for wrong in (encoded[:-1], encoded+encoded, encoded+b'x', zlib.compress(data), bomb, shorter, b''):
            with self.subTest(length=len(wrong)), self.assertRaisesRegex(ProbeError, 'handover_compressed_chunk_invalid'):
                decoded(dict(good, data_base64=base64.b64encode(wrong).decode()), current, item)


class CompressedRequest130Tests(TimerTestCase):
    def test_new_read_uses_authenticated_eight_second_path(self):
        calls = []
        def transport(body, timeout):
            nonce, request = decode_request(body)
            calls.append((request, timeout))
            return seal(body, dict(result=dict(accepted=True)))
        client = module.HandoverClient(transport, KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        params = dict(run_id=OPERATION, mode=module.MODE, action='compressed_chunk',
            inventory_sha256='a'*64, source_id='b'*64, artifact_id='c'*64, offset=0)
        reply = None; code = None
        try:
            reply = client.call(cycle.IRREGULAR_PROTOCOL.query, params)
        except ProbeError as error:
            code = error.code
        self.assertIsNone(code, 'new bounded read action must be allowed, got '+str(code))
        self.assertEqual(dict(accepted=True), reply.result)
        self.assertEqual(1, len(calls))
        self.assertEqual(8, calls[0][1])
        self.assertEqual(params, calls[0][0]['params'])

    def test_new_read_owned_timer_includes_crypto_with_eight_second_ceiling(self):
        params = dict(run_id=OPERATION, mode=module.MODE, action='compressed_chunk',
            inventory_sha256='a'*64, source_id='b'*64, artifact_id='c'*64, offset=0)
        for seconds, expected in ((3, None), (4.1, 'rpc_deadline')):
            clock = HostClock(); calls = []
            class DelayedCrypto(Crypto):
                def xor(self, key, nonce, data):
                    result = super().xor(key, nonce, data)
                    clock.sleep(seconds)
                    return result
            def transport(body, timeout):
                calls.append(timeout)
                return seal(body, dict(result=dict(accepted=True)))
            client = module.HandoverClient(transport, KEY, TOK, timeout=8,
                crypto=DelayedCrypto(native=False), deadline_owner=self.timer)
            code = None
            with patch('necroprobe.deadlines.time.monotonic', side_effect=lambda: clock()/1_000_000_000):
                try:
                    client.call(cycle.IRREGULAR_PROTOCOL.query, params)
                except ProbeError as error:
                    code = error.code
            self.assertEqual(expected, code)
            self.assertEqual([8], calls)

    def test_slash_escaped_256k_identity_fits_only_new_one_mebibyte_wire_ceiling(self):
        data = b'\xff'*ENCODED
        _catalog, current, files = catalog_fixture((data,)); item = files[0][1]
        payload = compressed_payload(data, current, item, encoding='identity')
        sizes = []; calls = []
        def transport(body, timeout):
            nonce, request = decode_request(body); calls.append(request)
            plain = json.dumps(dict(jsonrpc='2.0', id=request['id'], result=envelope(payload))).replace('/', '\\/').encode()
            wire = seal(body, {}, plain=plain); sizes.append(len(wire)); return wire
        client = module.HandoverClient(transport, KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        params = dict(run_id=OPERATION, mode=module.MODE, action='compressed_chunk',
            inventory_sha256=current['inventory_sha256'], source_id=item['source_id'], artifact_id=item['artifact_id'], offset=0)
        result = client.call(cycle.IRREGULAR_PROTOCOL.query, params)
        self.assertGreater(sizes[0], cycle.MAX_WIRE)
        self.assertLess(sizes[0], cycle.MAX_BULK_WIRE)
        self.assertEqual(data, decoded(result.result['payload'], current, item)[0])
        for action in ('inventory', 'chunk'):
            old = dict(params, action=action)
            if action == 'inventory':
                del old['source_id']; del old['artifact_id']
            with self.subTest(action=action), self.assertRaisesRegex(ProbeError, 'http_body_limit'):
                client.call(cycle.IRREGULAR_PROTOCOL.query, old)
        self.assertEqual(3, len(calls))

    def test_wire_overflow_mac_id_and_closed_request_errors_are_not_retried(self):
        params = dict(run_id=OPERATION, mode=module.MODE, action='compressed_chunk',
            inventory_sha256='a'*64, source_id='b'*64, artifact_id='c'*64, offset=0)
        for failure in ('oversize', 'mac', 'id', 'timeout'):
            calls = []
            def transport(body, timeout):
                calls.append(body)
                if failure == 'timeout':
                    raise ProbeError('rpc_deadline')
                if failure == 'oversize':
                    return b'x'*(cycle.MAX_BULK_WIRE+1)
                return seal(body, dict(result={}), corrupt_mac=failure == 'mac', wrong_id=failure == 'id')
            client = module.HandoverClient(transport, KEY, TOK, timeout=8,
                crypto=Crypto(native=False), deadline_owner=self.timer)
            with self.subTest(failure=failure), self.assertRaises(ProbeError):
                cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, params)
            self.assertEqual(1, len(calls))
            self.assertIs(transport, client.transport)
        for change in (dict(offset=True), dict(offset=1), dict(offset=2*PLAIN+65536), dict(path='PRIVATE'), dict(length=256)):
            calls = []
            client = module.HandoverClient(lambda *args: calls.append(args), KEY, TOK,
                crypto=Crypto(native=False), deadline_owner=self.timer)
            with self.subTest(change=tuple(change)), self.assertRaisesRegex(ProbeError, 'method_not_allowed'):
                client.call(cycle.IRREGULAR_PROTOCOL.query, dict(params, **change))
            self.assertEqual([], calls)

    def test_schema_records_optional_cap_without_requiring_it_for_old_status(self):
        class Transport(module.HttpTransport):
            def schema(self, timeout):
                self.seconds = timeout
                return cycle.canonical(dict(server_version=cycle.API_VERSION, protocol_version=1,
                    capability_tags=self.tags))
        for compressed in (False, True):
            transport = Transport(); transport.tags = [cycle.CAPABILITY, cycle.IRREGULAR_PROTOCOL.capability, module.CAPABILITY]
            if compressed:
                transport.tags.append(CAPABILITY)
            client = module.HandoverClient(transport, KEY, TOK, timeout=8,
                crypto=Crypto(native=False), deadline_owner=self.timer)
            self.assertEqual(cycle.API_VERSION, client.check_schema()['api_version'])
            self.assertIs(compressed, client.compressed_handover)
            self.assertEqual(2, transport.seconds)
            transport.tags.remove(module.CAPABILITY)
            with self.assertRaisesRegex(ProbeError, 'native_capability_missing'):
                client.check_schema()
            self.assertFalse(client.compressed_handover)


class CompressedLease130Tests(unittest.TestCase):
    def fixture(self):
        catalog, current, files = catalog_fixture()
        client = ArtifactClient(catalog, current, files); clock = HostClock()
        lease = module._CompressedReadLease(client, current, cancelled=lambda: False,
            clock=clock, sleep=clock.sleep, notice=lambda text: None, ready_at=0)
        return client, clock, lease

    def test_forward_native_remaining_suppresses_periodic_200s_preview(self):
        client, clock, lease = self.fixture()
        for second in range(0, 601, 50):
            clock.ns = second*1_000_000_000
            lease.record_read(clock(), LEASE)
            self.assertFalse(lease.before_range())
        self.assertEqual([], client.calls)

    def test_remaining_anchors_to_send_time_and_refreshes_at_nine_second_margin(self):
        client, clock, lease = self.fixture()
        clock.sleep(100); sent = clock(); clock.sleep(100)
        lease.record_read(sent, 150_000_000_000)
        self.assertEqual(250_000_000_000, lease.safe_until)
        clock.sleep(40)
        self.assertFalse(lease.before_range())
        clock.sleep(1)
        self.assertTrue(lease.before_range())
        self.assertEqual(['preview'], [params['action'] for method, params in client.calls])
        self.assertFalse(lease.before_range())

    def test_long_initial_resume_verification_uses_original_ready_anchor(self):
        client, clock, lease = self.fixture()
        clock.sleep(210)
        self.assertTrue(lease.before_range())
        self.assertEqual(['preview'], [params['action'] for method, params in client.calls])


class CompressedLifecycleClient(LifecycleClient):
    compressed_handover = True

    def __init__(self, *args, clock=None, replay=False, delay=0, corrupt=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.clock = clock or HostClock(); self.replay = replay; self.delay = delay
        self.expiry = self.clock()+LEASE; self.corrupt = corrupt

    def call(self, method, params):
        if params['action'] == 'preview':
            self.expiry = self.clock()+LEASE
        if params['action'] != 'compressed_chunk':
            return super().call(method, params)
        self.calls.append((method, dict(params)))
        if self.clock() >= self.expiry:
            raise ProbeError('fixture_native_expired')
        self.clock.sleep(self.delay)
        if not self.replay:
            self.expiry = self.clock()+LEASE
        _directory, item, data = next(row for row in self.files if row[1]['source_id'] == params['source_id']
            and row[1]['artifact_id'] == params['artifact_id'])
        payload = compressed_payload(data, self.current, item, params['offset'], remaining=self.expiry-self.clock())
        if self.corrupt:
            payload['lease_remaining_ns'] = True
        return SimpleNamespace(result=envelope(payload))


class CompressedLifecycle130Tests(unittest.TestCase):
    def transfer(self, client, base, clock):
        with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
            return module.run(client, base, reclaim=True, clock=clock, sleep=clock.sleep)

    def test_forward_transfer_past_200s_keeps_one_initial_and_one_final_preview(self):
        catalog, current, files = catalog_fixture(tuple(bytes([index])*2*PLAIN for index in range(6)))
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'forward'; clock = HostClock()
            client = CompressedLifecycleClient(catalog, current, files, base, clock=clock, delay=25)
            result = self.transfer(client, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual(300_000_000_000, clock())
            self.assertEqual(2, client.preview_count)
            self.assertEqual(12, sum(params['action'] == 'compressed_chunk' for method, params in client.calls))
            self.assertEqual(1, client.retire_count)
            proof = module.verify_bundle(base/OPERATION, current)
            self.assertEqual(client.proof, proof)

    def test_replayed_ranges_get_one_needed_mid_transfer_same_inventory_refresh(self):
        catalog, current, files = catalog_fixture(tuple(bytes([index])*2*PLAIN for index in range(6)))
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'replay'; clock = HostClock()
            client = CompressedLifecycleClient(catalog, current, files, base, clock=clock, replay=True, delay=25)
            result = self.transfer(client, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual(3, client.preview_count)
            self.assertEqual(current['inventory_sha256'], client.proof['inventory_sha256'])
            self.assertEqual(1, client.retire_count)

    def test_changed_refresh_or_bad_remaining_never_retires_or_keeps_uncommitted_volume(self):
        catalog, current, files = catalog_fixture(tuple(bytes([index])*2*PLAIN for index in range(6)))
        for changed in (True, False):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'failed'; clock = HostClock()
                client = CompressedLifecycleClient(catalog, current, files, base, clock=clock,
                    replay=True, delay=25, corrupt=not changed)
                client.refresh_changed = changed
                with self.assertRaisesRegex(ProbeError,
                        'handover_catalog_changed' if changed else 'handover_compressed_chunk_invalid'):
                    self.transfer(client, base, clock)
                self.assertEqual(0, client.retire_count)
                self.assertEqual([], list((base/OPERATION).glob('volume-*')))
                self.assertEqual(11 if changed else 1,
                    sum(params['action'] == 'compressed_chunk' for method, params in client.calls))

    def test_existing_level6_completed_volume_is_reused_byte_for_byte_with_new_level1_volume(self):
        data = bytes(range(256))*256
        catalog, current, files = catalog_fixture((data, data))
        with tempfile.TemporaryDirectory() as temporary, patch.object(module, 'MAX_VOLUME_BYTES', len(data)):
            directory = Path(temporary)/OPERATION
            directory.mkdir(mode=0o700)
            module.save_atomic(directory/'inventory.ndjson', catalog)
            old = ArtifactClient(catalog, current, files)
            module.write_bundle(old, directory, current)
            completed = directory/'volume-000000.zip'; before = completed.read_bytes()
            (directory/'volume-000001.zip').unlink()
            client = CompressedLifecycleClient(catalog, current, files, Path(temporary))
            module.write_bundle(client, directory, current)
            self.assertEqual(before, completed.read_bytes())
            self.assertEqual(1, len(client.calls))
            self.assertEqual(files[1][1]['source_id'], client.calls[0][1]['source_id'])
            with zipfile.ZipFile(directory/'volume-000001.zip') as archive:
                info = archive.infolist()[0]
                compressor = zlib.compressobj(1, zlib.DEFLATED, -15)
                self.assertEqual(len(compressor.compress(data)+compressor.flush()), info.compress_size)
                self.assertEqual(data, archive.read(info.filename))

    def test_missing_new_cap_stops_new_real_client_before_preview(self):
        class OldRealClient(module.HandoverClient):
            def check_schema(self):
                self.compressed_handover = False
        client = OldRealClient(lambda *args: self.fail('new transfer must not dispatch'), KEY, TOK)
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ProbeError, 'handover_compression_update_required'):
                self.transfer(client, Path(temporary)/'new', HostClock())

    def test_cancel_during_bounded_inflate_keeps_original_and_removes_only_partial_volume(self):
        data = b'a'*PLAIN
        catalog, current, files = catalog_fixture((data,))
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)/OPERATION; directory.mkdir(mode=0o700)
            module.save_atomic(directory/'inventory.ndjson', catalog)
            client = CompressedLifecycleClient(catalog, current, files, Path(temporary))
            cancelled = [False]; calls = [0]; original = zlib.decompressobj
            class Decoder:
                def __init__(self, *args):
                    self.decoder = original(*args)
                def __getattr__(self, name):
                    return getattr(self.decoder, name)
                def decompress(self, *args):
                    raw = self.decoder.decompress(*args); calls[0] += 1
                    if calls[0] == 2:
                        cancelled[0] = True
                    return raw
            with patch.object(module.zlib, 'decompressobj', side_effect=Decoder), \
                    self.assertRaisesRegex(ProbeError, 'handover_cancelled'):
                module.write_bundle(client, directory, current, cancelled=lambda: cancelled[0])
            self.assertEqual(data, client.files[0][2])
            self.assertEqual([], list(directory.glob('volume-*')))
            self.assertEqual(0, client.retire_count)
            self.assertEqual(2, calls[0])

    def test_old_cap_durable_unknown_resolves_status_only_before_new_cap_gate(self):
        catalog, current, files = catalog_fixture((b'a'*PLAIN,))
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'unknown'; clock = HostClock()
            backend = CompressedLifecycleClient(catalog, current, files, base, clock=clock)
            backend.uncertain_retire = True
            with self.assertRaisesRegex(ProbeError, 'connection_error'):
                self.transfer(backend, base, clock)
            self.assertEqual(1, backend.retire_count)
            backend.calls.clear()
            class OldRealClient(module.HandoverClient):
                def check_schema(self):
                    self.compressed_handover = False
                def call(self, method, params, *, timeout=None):
                    return backend.call(method, params)
            old = OldRealClient(lambda *args: self.fail('unexpected transport'), KEY, TOK)
            result = self.transfer(old, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual(['status'], [params['action'] for method, params in backend.calls])
            self.assertEqual(backend.proof, backend.calls[0][1]['proof'])
            self.assertEqual(1, backend.retire_count)


if __name__ == '__main__':
    unittest.main()
