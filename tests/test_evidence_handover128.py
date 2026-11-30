"""Full-byte custody handover; procedural replies, not iPhone acceptance.

Before the new helper exists, the existing public irregular transport is the
subject. Its real allowlist rejection supplies the initial behavioral Red.
"""
import importlib
import importlib.util
import base64
import errno
import io
import hashlib
import json
import os
from pathlib import Path
from contextlib import redirect_stdout
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from necroprobe import native_cycle as cycle
from necroprobe.crypto import Crypto
from necroprobe.validation import ProbeError
from test_protocol import KEY, TOK
from test_rpc_diagnostics import decode_request, seal
from timer_support import TimerTestCase


OPERATION = '0123456789abcdef0123456789abcdef'
PRIVATE = 'PRIVATE_OWNER_PATH_TOKEN'
MIB = 1024*1024


def _not_available(*args, **kwargs):
    raise ProbeError('handover_not_available')


def subject():
    name = 'necroprobe.evidence_handover'
    if importlib.util.find_spec(name) is not None:
        return importlib.import_module(name)
    # Explicit feature-absent fixture, never counted as an import failure.
    return SimpleNamespace(**{name: _not_available for name in (
        'read_status', 'inventory_page', 'artifact_chunk', 'validate_catalog',
        'write_bundle', 'verify_bundle', 'run', 'save_atomic', 'ensure_directory')})


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def envelope(payload):
    return dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=OPERATION,
        profile=cycle.IRREGULAR_PROTOCOL.profile, mode='storage_handover', payload=payload)


def status(**changes):
    result = dict(schema='ngg2-storage-handover-v1', operation_id=OPERATION,
        state='ready', phase='transfer', reason='none', inventory_sha256='a'*64,
        inventory_bytes=1, cycles_count=1, recovery_count=0, source_count=1,
        file_count=1, byte_count=3, pending_count=0, bundle_index_sha256=None,
        bundle_bytes=None, volume_count=None, restart_required=False, expires_at_ns=400_000_000_000)
    result.update(changes)
    return result


def catalog_fixture(contents=(b'abc',), *, directories=None):
    if directories is None:
        directories = [('NGG2Cycles', format(index+1, '032x')) for index in range(len(contents))]
    files = []; rows = []; source_count = len(contents)
    cycles = sum(root == 'NGG2Cycles' for root, _directory in directories)
    header = dict(kind='header', schema='ngg2-originals-catalog-v1', operation_id=OPERATION,
        cycles_count=cycles, recovery_count=source_count-cycles, source_count=source_count,
        file_count=len(contents), byte_count=sum(len(raw) for raw in contents), roots=[
            dict(root='NGG2Cycles', present=cycles > 0, mode=0o700 if cycles else None),
            dict(root='NGG2RecoveryExports', present=source_count > cycles,
                mode=0o500 if source_count > cycles else None)])
    for (root, directory), raw in zip(directories, contents):
        source_id = sha((root+'/'+directory).encode())
        name = 'session.json'; artifact_id = sha(name.encode())
        directory_row = dict(kind='directory', source_id=source_id, root=root, directory=directory,
            mode=0o700, snapshot_sha256='b'*64, file_count=1, byte_count=len(raw))
        file_row = dict(kind='file', source_id=source_id, artifact_id=artifact_id, name=name,
            artifact_kind='metadata', mode=0o600, bytes=len(raw), sha256=sha(raw))
        rows.extend((directory_row, file_row)); files.append((directory_row, file_row, raw))
    encoded = b''.join(cycle.canonical(row)+b'\n' for row in [header]+rows)
    current = status(inventory_sha256=sha(encoded), inventory_bytes=len(encoded),
        cycles_count=cycles, recovery_count=source_count-cycles, source_count=source_count,
        file_count=len(contents), byte_count=sum(len(raw) for raw in contents))
    return encoded, current, files


def empty_volume_prefix_fixture():
    files = []; rows = []; count = 6*1024+1
    header = dict(kind='header', schema='ngg2-originals-catalog-v1', operation_id=OPERATION,
        cycles_count=7, recovery_count=0, source_count=7, file_count=count, byte_count=1,
        roots=[dict(root='NGG2Cycles', present=True, mode=0o700),
            dict(root='NGG2RecoveryExports', present=False, mode=None)])
    for number in range(7):
        name = format(number+1, '032x'); source = sha(('NGG2Cycles/'+name).encode())
        directory = dict(kind='directory', source_id=source, root='NGG2Cycles', directory=name,
            mode=0o700, snapshot_sha256='b'*64, file_count=1024 if number < 6 else 1, byte_count=0 if number < 6 else 1)
        rows.append(directory)
        for index in range(directory['file_count']):
            token = format(index+1, '032x')
            artifact = ('.part-'+token[:8]+'-'+token[8:12]+'-'+token[12:16]+'-'+token[16:20]+'-'+token[20:]
                if number < 6 else 'session.json')
            data = b'' if number < 6 else b'z'
            item = dict(kind='file', source_id=source, artifact_id=sha(artifact.encode()), name=artifact,
                artifact_kind='uncommitted' if number < 6 else 'metadata', mode=0o400, bytes=len(data), sha256=sha(data))
            rows.append(item); files.append((directory, item, data))
    raw = b''.join(cycle.canonical(row)+b'\n' for row in [header]+rows)
    return raw, status(inventory_sha256=sha(raw), inventory_bytes=len(raw), cycles_count=7,
        source_count=7, file_count=count, byte_count=1), files


class HostClock:
    def __init__(self):
        self.ns = 0

    def __call__(self):
        return self.ns

    def sleep(self, seconds):
        self.ns += int(seconds*1_000_000_000)


class ArtifactClient:
    def __init__(self, raw_catalog, current, files):
        self.catalog = raw_catalog; self.current = current; self.files = files; self.calls = []

    def call(self, method, params):
        self.calls.append((method, dict(params)))
        assert method == cycle.IRREGULAR_PROTOCOL.query and params['mode'] == 'storage_handover'
        assert params['run_id'] == OPERATION
        action = params['action']
        if action in ('preview', 'status'):
            return SimpleNamespace(result=envelope(dict(self.current)))
        assert params['inventory_sha256'] == self.current['inventory_sha256']
        offset = params['offset']
        if action == 'inventory':
            raw = self.catalog[offset:offset+65536]
            payload = dict(schema='ngg2-storage-inventory-page-v1', operation_id=OPERATION,
                inventory_sha256=self.current['inventory_sha256'], offset=offset,
                total_bytes=len(self.catalog), data_base64=base64.b64encode(raw).decode(),
                next_offset=offset+len(raw), eof=offset+len(raw) == len(self.catalog))
        elif action == 'chunk':
            directory, item, data = next(row for row in self.files
                if row[0]['source_id'] == params['source_id'] and row[1]['artifact_id'] == params['artifact_id'])
            raw = data[offset:offset+65536]
            payload = dict(schema='ngg2-storage-artifact-chunk-v1', operation_id=OPERATION,
                inventory_sha256=self.current['inventory_sha256'], source_id=directory['source_id'],
                artifact_id=item['artifact_id'], offset=offset, total_bytes=len(data), sha256=sha(data),
                data_base64=base64.b64encode(raw).decode(), next_offset=offset+len(raw), eof=offset+len(raw) == len(data))
        else:
            raise AssertionError('unexpected fixture RPC '+action)
        return SimpleNamespace(result=envelope(payload))


class HandoverAssertions:
    def succeeds(self, name, *args, **kwargs):
        result = None; code = None
        try:
            result = getattr(subject(), name)(*args, **kwargs)
        except ProbeError as error:
            code = error.code
        self.assertIsNone(code, name+' must handle this bounded custody operation, got '+str(code))
        return result


def client_type():
    name = 'necroprobe.evidence_handover'
    if importlib.util.find_spec(name) is None:
        return cycle.IrregularCycleClient
    return importlib.import_module(name).HandoverClient


class EvidenceHandoverWire128Tests(TimerTestCase):
    def client_for(self, calls):
        def transport(body, timeout):
            _nonce, request = decode_request(body)
            calls.append((request['method'], request['params']))
            return seal(body, dict(result=dict(schema=cycle.IRREGULAR_PROTOCOL.schema,
                run_id=OPERATION, profile=cycle.IRREGULAR_PROTOCOL.profile,
                mode='storage_handover', payload={})))
        return client_type()(transport, KEY, TOK, crypto=Crypto(native=False), deadline_owner=self.timer)

    def test_closed_storage_preview_is_authenticated_without_any_game_method(self):
        calls = []; client = self.client_for(calls)
        params = dict(run_id=OPERATION, mode='storage_handover', action='preview')
        error = None; reply = None
        try:
            reply = client.call(cycle.IRREGULAR_PROTOCOL.query, params)
        except ProbeError as failure:
            error = failure.code
        self.assertIsNone(error,
            'the storage-only helper must send its closed preview, old allowlist returned '+str(error))
        self.assertEqual([(cycle.IRREGULAR_PROTOCOL.query, params)], calls)
        self.assertEqual('storage_handover', reply.result['mode'])

    def test_helper_transport_does_not_admit_game_methods_or_old_queries(self):
        cases = (
            ('necro_native_start', dict(run_id=OPERATION, profile=cycle.IRREGULAR_PROTOCOL.profile)),
            ('necro_native_cancel', dict(run_id=OPERATION)),
            (cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION, mode='prepare', request_authorization=False)),
            (cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION, mode='status', keepalive=False)),
            (cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION, mode='manifest')),
            ('tap', dict(x=0, y=0)),
        )
        for method, params in cases:
            with self.subTest(method=method, params=params):
                calls = []; client = self.client_for(calls)
                with self.assertRaises(ProbeError):
                    client.call(method, params)
                self.assertEqual([], calls)

    def test_unknown_retire_resolution_accepts_only_the_same_closed_proof_shape(self):
        calls = []; client = self.client_for(calls)
        proof = dict(schema='ngg2-full-handover-proof-v1', inventory_sha256='a'*64,
            bundle_index_sha256='b'*64, bundle_bytes=123, volume_count=1,
            source_count=1, file_count=1, byte_count=3, verification='sha256-crc-fsync-v1')
        error = None
        try:
            client.call(cycle.IRREGULAR_PROTOCOL.query,
                dict(run_id=OPERATION, mode='storage_handover', action='status', proof=proof))
        except ProbeError as failure:
            error = failure.code
        self.assertIsNone(error, 'UNKNOWN resolution must carry the durable same proof')
        self.assertEqual(proof, calls[0][1]['proof'])
        for invalid in (dict(proof, extra=PRIVATE), dict(proof, file_count=True), None):
            with self.subTest(invalid=invalid), self.assertRaises(ProbeError):
                client.call(cycle.IRREGULAR_PROTOCOL.query,
                    dict(run_id=OPERATION, mode='storage_handover', action='status', proof=invalid))


class EvidenceHandoverSchema128Tests(HandoverAssertions, unittest.TestCase):
    def test_status_has_exact_18_keys_types_counts_and_operation_binding(self):
        self.assertEqual(status(), self.succeeds('read_status', envelope(status()), OPERATION))
        for changes in (dict(operation_id='0'*32), dict(source_count=2), dict(pending_count=1),
                dict(restart_required=1), dict(file_count=True), dict(inventory_bytes=129*MIB+1),
                dict(extra=PRIVATE), dict(state='future'), dict(reason=PRIVATE)):
            with self.subTest(changes=changes), self.assertRaisesRegex(ProbeError, 'handover_status_invalid'):
                subject().read_status(envelope(status(**changes)), OPERATION)

    def test_catalog_keeps_exact_bytes_modes_and_per_source_artifact_identity(self):
        raw, current, _files = catalog_fixture((b'abc', b'def'))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'inventory.ndjson'; path.write_bytes(raw)
            path.chmod(0o600)
            result = self.succeeds('validate_catalog', path, OPERATION, current)
            self.assertEqual(2, result['source_count'])
            self.assertEqual(2, result['file_count'])
            self.assertEqual(raw, path.read_bytes())
            self.assertIn(b'"mode":448', raw)
        # Both sources deliberately use the same SHA(name) artifact id.
        self.assertEqual(2, raw.count(sha(b'session.json').encode()))

    def test_catalog_rejects_paths_duplicate_rows_bad_modes_and_raw_sha_change(self):
        raw, current, _files = catalog_fixture()
        rows = [json.loads(line) for line in raw.splitlines()]
        mutated = []
        for change in (dict(name='../'+PRIVATE), dict(mode=0o644), dict(source_id='c'*64),
                dict(bytes=True), dict(sha256='bad'), dict(extra=PRIVATE)):
            values = [dict(row) for row in rows]; values[-1].update(change)
            mutated.append(b''.join(cycle.canonical(row)+b'\n' for row in values))
        mutated.extend((raw.rstrip(b'\n'), raw+b'\n', raw+raw.splitlines(keepends=True)[-1]))
        for data in mutated:
            with self.subTest(data=data[-80:]), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary)/'inventory.ndjson'; path.write_bytes(data)
                path.chmod(0o600)
                updated = dict(current, inventory_sha256=sha(data), inventory_bytes=len(data))
                with self.assertRaisesRegex(ProbeError, 'handover_catalog_invalid'):
                    subject().validate_catalog(path, OPERATION, updated)

    def test_inventory_and_artifact_chunks_bind_offsets_hashes_and_eof(self):
        raw, current, files = catalog_fixture()
        client = ArtifactClient(raw, current, files)
        wire = client.call(cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION,
            mode='storage_handover', action='inventory', inventory_sha256=sha(raw), offset=0)).result
        self.assertEqual(raw, self.succeeds('inventory_page', wire, OPERATION, sha(raw), 0, len(raw)))
        item = files[0][1]
        wire = client.call(cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION,
            mode='storage_handover', action='chunk', inventory_sha256=sha(raw),
            source_id=item['source_id'], artifact_id=item['artifact_id'], offset=0)).result
        self.assertEqual(b'abc', self.succeeds('artifact_chunk', wire, OPERATION, sha(raw), item, 0))
        for changes in (dict(next_offset=2), dict(eof=False), dict(sha256='d'*64), dict(offset=True),
                dict(source_id='e'*64), dict(total_bytes=4), dict(extra=PRIVATE)):
            value = envelope(dict(wire['payload'], **changes))
            with self.subTest(changes=changes), self.assertRaisesRegex(ProbeError, 'handover_chunk_invalid'):
                subject().artifact_chunk(value, OPERATION, sha(raw), item, 0)

    def test_authoritative_not_accepted_keeps_original_catalog_and_has_no_bundle_acceptance(self):
        closed = status(state='failed', phase='none', reason='not_accepted', expires_at_ns=None)
        self.assertEqual(closed, self.succeeds('read_status', envelope(closed), OPERATION))
        for changes in (dict(state='ready'), dict(phase='preview'), dict(expires_at_ns=1),
                dict(bundle_index_sha256='b'*64, bundle_bytes=123, volume_count=1)):
            with self.subTest(changes=changes), self.assertRaisesRegex(ProbeError, 'handover_status_invalid'):
                subject().read_status(envelope(dict(closed, **changes)), OPERATION)


class EvidenceHandoverVolumes128Tests(HandoverAssertions, unittest.TestCase):
    def prepare(self, root, contents=(b'abc',)):
        raw, current, files = catalog_fixture(contents)
        directory = root/OPERATION; directory.mkdir(mode=0o700)
        (directory/'inventory.ndjson').write_bytes(raw)
        (directory/'inventory.ndjson').chmod(0o600)
        return directory, current, ArtifactClient(raw, current, files)

    def test_complete_volume_has_all_original_bytes_modes_and_durable_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, client = self.prepare(Path(temporary), (b'raw\0'+bytes(range(256)), b''))
            index = self.succeeds('write_bundle', client, directory, current)
            self.assertEqual(1, len(index['volumes']))
            proof = self.succeeds('verify_bundle', directory, current)
            self.assertEqual('ngg2-full-handover-proof-v1', proof['schema'])
            self.assertEqual(current['inventory_sha256'], proof['inventory_sha256'])
            self.assertEqual(2, proof['file_count'])
            self.assertEqual(current['byte_count'], proof['byte_count'])
            self.assertEqual(proof['bundle_bytes'], sum((directory/row['name']).stat().st_size for row in index['volumes']))
            self.assertEqual(sha((directory/'bundle-index.json').read_bytes()), proof['bundle_index_sha256'])
            with zipfile.ZipFile(directory/index['volumes'][0]['name']) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual([row[2] for row in client.files], [archive.read(name) for name in archive.namelist()])
                self.assertTrue(all(stat.S_IMODE(info.external_attr >> 16) == 0o600 for info in archive.infolist()))
            self.assertFalse(any(params['action'] == 'chunk' and params['source_id'] == client.files[1][0]['source_id']
                for _method, params in client.calls))

    def test_source_64mib_boundary_creates_two_volumes_without_raw_staging(self):
        block = b'x'*(2*MIB)
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, client = self.prepare(Path(temporary), (block,)*33)
            index = self.succeeds('write_bundle', client, directory, current)
            self.assertEqual([64*MIB, 2*MIB], [row['source_bytes'] for row in index['volumes']])
            self.assertEqual(2, self.succeeds('verify_bundle', directory, current)['volume_count'])
            self.assertFalse(any(path.suffix in ('.rgba', '.raw') for path in directory.rglob('*')))
            self.assertFalse(any(path.name.startswith('originals') for path in directory.iterdir()))

    def test_resume_reverifies_completed_volumes_and_sends_no_duplicate_chunks(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, client = self.prepare(Path(temporary))
            first = self.succeeds('write_bundle', client, directory, current)
            client.calls.clear()
            second = self.succeeds('write_bundle', client, directory, current)
            self.assertEqual(first, second)
            self.assertEqual([], client.calls)
            volume = directory/first['volumes'][0]['name']
            data = bytearray(volume.read_bytes()); data[len(data)//2] ^= 1; volume.write_bytes(data)
            with self.assertRaisesRegex(ProbeError, 'handover_bundle_invalid'):
                subject().write_bundle(client, directory, current)
            self.assertEqual([], client.calls)

    def test_missing_extra_or_wrong_mode_members_block_custody_proof(self):
        for mutation in ('missing', 'extra', 'mode'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                directory, current, client = self.prepare(Path(temporary))
                index = self.succeeds('write_bundle', client, directory, current)
                volume = directory/index['volumes'][0]['name']
                name = client.files[0][0]['root']+'/'+client.files[0][0]['directory']+'/session.json'
                with zipfile.ZipFile(volume, 'w') as archive:
                    if mutation != 'missing':
                        info = zipfile.ZipInfo(name); info.create_system = 3
                        info.external_attr = (stat.S_IFREG | (0o400 if mutation == 'mode' else 0o600)) << 16
                        archive.writestr(info, b'abc')
                    if mutation == 'extra':
                        archive.writestr('unexpected', b'not in native catalog')
                with self.assertRaisesRegex(ProbeError, 'handover_bundle_invalid'):
                    subject().verify_bundle(directory, current)

    def test_directory_manifest_index_and_journal_fsync_complete_before_proof(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'home'/'.necroprobe'/'storage-handover'/OPERATION
            events = []; original = os.fsync
            def sync(descriptor):
                events.append((stat.S_ISDIR(os.fstat(descriptor).st_mode), os.readlink('/proc/self/fd/'+str(descriptor))))
                return original(descriptor)
            with patch.object(os, 'fsync', sync):
                self.succeeds('ensure_directory', base)
                for name in ('inventory.ndjson', 'bundle-index.json', 'journal.json'):
                    self.succeeds('save_atomic', base/name, b'{}\n')
            directory_syncs = {path for is_directory, path in events if is_directory}
            for child in (base, base.parent, base.parent.parent, base.parent.parent.parent):
                self.assertIn(str(child.parent), directory_syncs,
                    'each created directory entry must be synced in its parent before custody ACK')
            self.assertGreaterEqual(sum(is_directory and path == str(base) for is_directory, path in events), 3)
            self.assertEqual(3, sum(not is_directory for is_directory, _path in events))

    def test_fsync_or_chunk_failure_keeps_originals_and_never_returns_a_proof(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, client = self.prepare(Path(temporary))
            with patch.object(os, 'fsync', side_effect=OSError('private failure text')):
                with self.assertRaises((OSError, ProbeError)):
                    subject().write_bundle(client, directory, current)
            self.assertEqual(b'abc', client.files[0][2])
            self.assertFalse((directory/'bundle-index.json').exists())
            self.assertFalse(any(params['action'] == 'retire' for _method, params in client.calls))

    def test_index_boolean_counts_and_extra_volume_receipts_are_rejected(self):
        for change in ('boolean', 'extra'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                directory, current, client = self.prepare(Path(temporary))
                index = self.succeeds('write_bundle', client, directory, current)
                if change == 'boolean':
                    index['source_count'] = True
                else:
                    index['volumes'].append(dict(index['volumes'][0], member_count=0))
                subject().save_atomic(directory/'bundle-index.json', cycle.canonical(index))
                with self.assertRaisesRegex(ProbeError, 'handover_bundle_invalid'):
                    subject().verify_bundle(directory, current)

    def test_unsupported_directory_fsync_has_fixed_failure_and_no_custody_ack(self):
        with tempfile.TemporaryDirectory() as temporary:
            error_code = None
            with patch.object(os, 'fsync', side_effect=OSError(errno.EINVAL, PRIVATE)):
                try:
                    subject().ensure_directory(Path(temporary)/'custody')
                except (OSError, ProbeError) as error:
                    error_code = getattr(error, 'code', None)
            self.assertEqual('handover_durability_unsupported', error_code)

    def test_existing_private_ancestor_permissions_and_owner_are_not_silently_accepted(self):
        for mode, wrong_owner in ((0o777, False), (0o700, True)):
            with self.subTest(mode=mode, wrong_owner=wrong_owner), tempfile.TemporaryDirectory() as temporary:
                home = Path(temporary)/'home'; private = home/'.necroprobe'
                private.mkdir(parents=True, mode=mode); private.chmod(mode)
                destination = private/'storage-handover'/OPERATION
                original = Path.lstat
                def metadata(path):
                    value = original(path)
                    if wrong_owner and path == private:
                        return SimpleNamespace(st_mode=value.st_mode, st_uid=os.getuid()+1)
                    return value
                code = None
                with patch.object(Path, 'home', return_value=home), patch.object(Path, 'lstat', metadata):
                    try:
                        subject().ensure_directory(destination)
                    except ProbeError as error:
                        code = error.code
                self.assertEqual('handover_private_directory_invalid', code)
                self.assertEqual(mode, stat.S_IMODE(original(private).st_mode))

    def test_exact_owned_legacy_cache0755_is_durably_hardened_before_custody(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)/'home'; private = home/'.necroprobe'
            private.mkdir(parents=True, mode=0o755); private.chmod(0o755)
            destination = private/'storage-handover'/OPERATION
            events = []; original = os.fsync
            def sync(fd):
                events.append(os.readlink('/proc/self/fd/'+str(fd)))
                return original(fd)
            with patch.object(Path, 'home', return_value=home), patch.object(os, 'fsync', sync):
                self.succeeds('ensure_directory', destination)
            self.assertEqual(0o700, stat.S_IMODE(private.stat().st_mode))
            self.assertIn(str(private), events)
            self.assertIn(str(home), events)
            self.assertLess(events.index(str(private)), events.index(str(destination)))

    def test_slow_forward_chunks_use_idle_not_absolute_volume_write_deadline(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, base_client = self.prepare(Path(temporary), (b'x'*(2*MIB),))
            clock = HostClock()
            class SlowClient:
                def call(self, method, params):
                    if params['action'] == 'chunk':
                        clock.sleep(60)
                    return base_client.call(method, params)
            self.succeeds('write_bundle', SlowClient(), directory, current, clock=clock)
            self.assertEqual(32, sum(params['action'] == 'chunk' for _method, params in base_client.calls))
            self.assertGreater(clock.ns, 300_000_000_000)

    def test_six_completed_volume_checks_refresh_same_snapshot_before_unfinished_read(self):
        raw, current, files = empty_volume_prefix_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)/OPERATION; directory.mkdir(mode=0o700)
            (directory/'inventory.ndjson').write_bytes(raw); (directory/'inventory.ndjson').chmod(0o600)
            initial = ArtifactClient(raw, current, files)
            index = self.succeeds('write_bundle', initial, directory, current)
            self.assertEqual([1024]*6+[1], [row['member_count'] for row in index['volumes']])
            (directory/index['volumes'][-1]['name']).unlink()
            clock = HostClock()
            class ExpiringClient(ArtifactClient):
                deadline = 300_000_000_000
                def call(self, method, params):
                    if params['action'] == 'preview':
                        self.deadline = clock()+300_000_000_000
                    if params['action'] == 'chunk' and clock() >= self.deadline:
                        raise ProbeError('handover_read_expired')
                    return super().call(method, params)
            client = ExpiringClient(raw, current, files)
            original = subject()._verify_volume
            def verified(*args, **kwargs):
                result = original(*args, **kwargs); clock.sleep(60); return result
            with patch.object(subject(), '_verify_volume', verified):
                self.succeeds('write_bundle', client, directory, current, clock=clock)
            self.assertGreaterEqual(clock.ns, 360_000_000_000)
            self.assertEqual(['preview', 'chunk'], [params['action'] for _method, params in client.calls])
            self.assertTrue(all(params.get('source_id') == files[-1][0]['source_id']
                for _method, params in client.calls if params['action'] == 'chunk'))

    def test_forward_chunk_progress_is_throttled_and_includes_final_source_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, base_client = self.prepare(Path(temporary), (b'x'*(2*MIB),))
            clock = HostClock(); messages = []
            class ProgressClient:
                def call(self, method, params):
                    if params['action'] == 'chunk':
                        clock.sleep(1)
                    return base_client.call(method, params)
            self.succeeds('write_bundle', ProgressClient(), directory, current, clock=clock, notice=messages.append)
            progress = [line for line in messages if 'KiB' in line]
            self.assertGreaterEqual(len(progress), 5)
            self.assertLessEqual(len(progress), 10, 'do not print one line per64KiB chunk')
            self.assertIn('2048/2048 KiB', progress[-1])
            self.assertTrue(all(OPERATION not in line and PRIVATE not in line for line in messages))

    def test_final_zip_digest_keeps_the_same_frozen_volume_verification_deadline(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory, current, client = self.prepare(Path(temporary))
            self.succeeds('write_bundle', client, directory, current)
            module = subject(); clock = HostClock(); path = directory/'volume-000000.zip'
            group = next(module._groups(directory/'inventory.ndjson'))
            original = module._open_file; opens = [0]
            class SlowRead:
                def __init__(self, source):
                    self.source = source
                def __getattr__(self, name):
                    return getattr(self.source, name)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return self.source.__exit__(*args)
                def read(self, size=-1):
                    raw = self.source.read(size)
                    if raw:
                        clock.sleep(301)
                    return raw
            def slow_digest_read(target, maximum):
                source = original(target, maximum)
                if target == path:
                    opens[0] += 1
                    if opens[0] == 2:
                        return SlowRead(source)
                return source
            code = None
            with patch.object(module, '_open_file', side_effect=slow_digest_read):
                try:
                    module._verify_volume(path, group, clock=clock)
                except ProbeError as error:
                    code = error.code
            self.assertEqual('handover_deadline', code)


class LifecycleClient(ArtifactClient):
    def __init__(self, raw_catalog, current, files, base):
        super().__init__(raw_catalog, current, files)
        self.base = base; self.retire_count = 0; self.proof = None
        self.uncertain_retire = False; self.refresh_changed = False; self.preview_count = 0

    def check_schema(self):
        return dict(capability='necrogold_native_storage_handover128_v1')

    def call(self, method, params):
        action = params['action']
        if action == 'preview':
            self.preview_count += 1
            if self.refresh_changed and self.preview_count > 1:
                self.calls.append((method, dict(params)))
                return SimpleNamespace(result=envelope(dict(self.current, state='blocked', phase='preview', reason='changed')))
        if action == 'retire':
            self.calls.append((method, dict(params))); self.retire_count += 1
            self.proof = dict(params['proof'])
            journal = json.loads((self.base/OPERATION/'journal.json').read_bytes())
            assert journal['retire_intent'] is True and journal['proof'] == self.proof
            assert sha((self.base/OPERATION/'bundle-index.json').read_bytes()) == self.proof['bundle_index_sha256']
            if self.uncertain_retire:
                self.uncertain_retire = False
                raise ProbeError('connection_error')
            return SimpleNamespace(result=envelope(self.completed()))
        if action == 'status' and self.proof is not None:
            self.calls.append((method, dict(params)))
            return SimpleNamespace(result=envelope(self.completed()))
        return super().call(method, params)

    def completed(self):
        return dict(self.current, state='completed', phase='done', expires_at_ns=None,
            bundle_index_sha256=self.proof['bundle_index_sha256'], bundle_bytes=self.proof['bundle_bytes'],
            volume_count=self.proof['volume_count'])


class EvidenceHandoverLifecycle128Tests(HandoverAssertions, unittest.TestCase):
    def prepare(self, root):
        raw, current, files = catalog_fixture()
        return LifecycleClient(raw, current, files, root)

    def run_with_identity(self, client, base, **options):
        with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
            return self.succeeds('run', client, base, **options)

    def test_default_preview_has_no_chunks_custody_ack_or_game_calls(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base)
            result = self.run_with_identity(client, base)
            self.assertEqual('ready', result['state'])
            self.assertEqual(['preview'], [params['action'] for _method, params in client.calls])
            self.assertEqual(0, client.retire_count)

    def test_explicit_handover_verifies_full_bundle_then_refreshes_before_one_retire(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base)
            result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('completed', result['state'])
            actions = [params['action'] for _method, params in client.calls]
            self.assertEqual(['preview', 'inventory', 'chunk', 'preview', 'retire'], actions)
            self.assertEqual(1, client.retire_count)
            self.assertTrue((base/OPERATION/'bundle-index.json').exists())
            self.assertTrue(all(method == cycle.IRREGULAR_PROTOCOL.query for method, _params in client.calls))

    def test_unknown_retire_is_not_replayed_and_next_invocation_uses_status_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); client.uncertain_retire = True
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaisesRegex(ProbeError, 'connection_error'):
                subject().run(client, base, reclaim=True)
            self.assertEqual(1, client.retire_count)
            client.calls.clear()
            result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('completed', result['state'])
            self.assertEqual(['status'], [params['action'] for _method, params in client.calls])
            self.assertEqual(1, client.retire_count)

    def test_changed_refresh_preserves_verified_volumes_and_never_retires(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); client.refresh_changed = True
            result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('blocked', result['state'])
            self.assertEqual('changed', result['reason'])
            self.assertEqual(0, client.retire_count)
            self.assertTrue((base/OPERATION/'bundle-index.json').exists())
            self.assertEqual(b'abc', client.files[0][2])

    def test_host_custody_change_during_final_native_refresh_never_sends_retire(self):
        cases = [(stage, name) for stage in ('native_refresh', 'verified_journal')
            for name in ('volume-000000.zip', 'inventory.ndjson', 'bundle-index.json')]
        for stage, basename in cases:
            with self.subTest(stage=stage, basename=basename), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'handover'; raw, current, files = catalog_fixture()
                def mutate():
                    target = base/OPERATION/basename
                    target.write_bytes(target.read_bytes()+b'changed')
                class ChangedCustody(LifecycleClient):
                    def call(self, method, params):
                        if params['action'] == 'retire':
                            self.retire_count += 1; self.proof = dict(params['proof'])
                            return SimpleNamespace(result=envelope(self.completed()))
                        reply = super().call(method, params)
                        if stage == 'native_refresh' and params['action'] == 'preview' and self.preview_count == 2:
                            mutate()
                        return reply
                client = ChangedCustody(raw, current, files, base); code = None; verified = [0]
                original = subject()._journal
                def journal_then_mutate(*args, **kwargs):
                    result = original(*args, **kwargs)
                    if args[2] == 'verified':
                        verified[0] += 1
                        if stage == 'verified_journal' and verified[0] == 2:
                            mutate()
                    return result
                with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), \
                        patch.object(subject(), '_journal', side_effect=journal_then_mutate):
                    try:
                        subject().run(client, base, reclaim=True)
                    except ProbeError as error:
                        code = error.code
                self.assertEqual('handover_custody_changed', code)
                self.assertEqual(0, client.retire_count)
                journal = json.loads((base/OPERATION/'journal.json').read_bytes())
                self.assertIs(False, journal['retire_intent'])

    def test_stop_during_durable_retire_intent_never_dispatches_the_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); stopped = [False]
            module = subject(); original = module._journal
            def journal_then_stop(*args, **kwargs):
                result = original(*args, **kwargs)
                if args[2] == 'retire_unknown':
                    stopped[0] = True
                return result
            code = None
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), \
                    patch.object(module, '_journal', side_effect=journal_then_stop):
                try:
                    module.run(client, base, reclaim=True, cancelled=lambda: stopped[0])
                except ProbeError as error:
                    code = error.code
            self.assertEqual('handover_cancelled', code)
            self.assertEqual(0, client.retire_count)
            journal = json.loads((base/OPERATION/'journal.json').read_bytes())
            self.assertIs(True, journal['retire_intent'])
            self.assertEqual('retire_unknown', journal['phase'])

    def test_resume_prunes_only_safe_current_operation_partials_after_matching_ready(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); module = subject()
            self.run_with_identity(client, base)
            directory = base/OPERATION
            module.save_atomic(directory/'inventory.ndjson', client.catalog)
            module.write_bundle(client, directory, client.current)
            original_volume = (directory/'volume-000000.zip').read_bytes()
            original_index = (directory/'bundle-index.json').read_bytes()
            removed = []
            for name, size in (('volume-000001.zip.building-'+'1'*32, 64*MIB),
                    ('volume-000002.zip.building-'+'2'*32, 64*MIB),
                    ('inventory.building-'+'3'*32, 123),
                    ('.bundle-index.json.tmp-'+'4'*32, 123),
                    ('.journal.json.tmp-'+'5'*32, 123)):
                path = directory/name
                with path.open('wb') as target:
                    target.truncate(size)
                path.chmod(0o600); removed.append(path)
            preserved = []
            for name, mode in (('unknown-original.bin', 0o600),
                    ('volume-000003.zip.building-'+'6'*32, 0o644),
                    ('volume-000004.zip.building-'+'A'*32, 0o600)):
                path = directory/name; path.write_bytes(b'keep'); path.chmod(mode); preserved.append(path)
            outside = Path(temporary)/'outside'; outside.write_bytes(b'original'); outside.chmod(0o600)
            link = directory/('volume-000005.zip.building-'+'7'*32); link.symlink_to(outside)
            hardlink = directory/('volume-000006.zip.building-'+'8'*32); os.link(outside, hardlink)
            oversize = directory/('volume-000007.zip.building-'+'9'*32)
            with oversize.open('wb') as target:
                target.truncate(module.MAX_VOLUME_BYTES+module.MAX_MEMBERS*4096+1)
            oversize.chmod(0o600); preserved.append(oversize)
            history = base/('f'*32); history.mkdir(mode=0o700)
            historical_partial = history/removed[0].name
            historical_partial.write_bytes(b'history'); historical_partial.chmod(0o600)
            client.calls.clear(); syncs = []; original_sync = module._sync_directory
            def synced(path):
                if Path(path) == directory and all(not item.exists() for item in removed):
                    syncs.append(True)
                return original_sync(path)
            with patch.object(module, '_sync_directory', side_effect=synced):
                result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('completed', result['state'])
            self.assertTrue(all(not path.exists() for path in removed), 'safe unfinished current-op copies must not accumulate')
            self.assertTrue(syncs, 'partial removal must fsync the current operation directory')
            self.assertTrue(all(path.exists() for path in preserved))
            self.assertTrue(link.is_symlink()); self.assertTrue(hardlink.exists())
            self.assertEqual(b'original', outside.read_bytes())
            self.assertEqual(b'history', historical_partial.read_bytes())
            self.assertEqual(original_volume, (directory/'volume-000000.zip').read_bytes())
            self.assertEqual(original_index, (directory/'bundle-index.json').read_bytes())
            self.assertEqual('preview', client.calls[0][1]['action'])
            self.assertFalse(any(params['action'] == 'chunk' for _method, params in client.calls))

    def test_unknown_or_changed_catalog_preserves_every_uncommitted_partial(self):
        for unknown in (False, True):
            with self.subTest(unknown=unknown), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'handover'; client = self.prepare(base); module = subject()
                if unknown:
                    client.uncertain_retire = True
                    with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaises(ProbeError):
                        module.run(client, base, reclaim=True)
                else:
                    self.run_with_identity(client, base)
                    module._journal(base/OPERATION, client.current, 'transfer', 0)
                    client.refresh_changed = True
                partial = base/OPERATION/('volume-000001.zip.building-'+'a'*32)
                partial.write_bytes(b'preserve'); partial.chmod(0o600); client.calls.clear()
                result = self.run_with_identity(client, base, reclaim=True)
                self.assertEqual('completed' if unknown else 'changed', result['state'] if unknown else result['reason'])
                self.assertEqual(b'preserve', partial.read_bytes())
                self.assertEqual(['status'] if unknown else ['preview'], [params['action'] for _method, params in client.calls])

    def test_unpublished_and_restart_required_do_not_transfer_or_reset_input(self):
        for pending in (True, False):
            with self.subTest(pending=pending), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'handover'; client = self.prepare(base)
                client.current.update(dict(state='blocked', phase='preview', reason='unpublished', pending_count=1)
                    if pending else dict(restart_required=True))
                result = self.run_with_identity(client, base, reclaim=True)
                self.assertIs(not pending, result['restart_required'])
                self.assertEqual(['preview'], [params['action'] for _method, params in client.calls])
                self.assertEqual(0, client.retire_count)

    def test_host_cancellation_and_corrupt_completed_copy_never_send_retire(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base)
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaisesRegex(ProbeError, 'handover_cancelled'):
                subject().run(client, base, reclaim=True, cancelled=lambda: True)
            self.assertEqual([], client.calls)

    def test_empty_catalog_gets_verified_zero_volume_proof_and_releases_native_operation(self):
        raw, current, files = catalog_fixture(())
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = LifecycleClient(raw, current, files, base)
            result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('completed', result['state'])
            self.assertEqual(1, client.retire_count)
            self.assertEqual(0, client.proof['volume_count'])
            self.assertEqual(0, client.proof['bundle_bytes'])
            self.assertEqual(['preview', 'inventory', 'preview', 'retire'],
                [params['action'] for _method, params in client.calls])

    def test_empty_retire_without_completed_receipt_retains_unknown_intent_and_never_succeeds(self):
        for changes in ({}, dict(state='blocked', phase='preview', reason='unpublished', pending_count=1),
                dict(state='failed', phase='none', reason='quota')):
            with self.subTest(changes=changes), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'handover'; raw, current, files = catalog_fixture(())
                class UnconfirmedRetire(LifecycleClient):
                    def call(self, method, params):
                        if params['action'] == 'retire':
                            self.calls.append((method, dict(params))); self.retire_count += 1
                            return SimpleNamespace(result=envelope(dict(self.current, **changes)))
                        return super().call(method, params)
                client = UnconfirmedRetire(raw, current, files, base); code = None
                with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
                    try:
                        subject().run(client, base, reclaim=True)
                    except ProbeError as error:
                        code = error.code
                self.assertEqual('handover_retire_unconfirmed', code)
                self.assertEqual(1, client.retire_count)
                journal = json.loads((base/OPERATION/'journal.json').read_bytes())
                self.assertIs(True, journal['retire_intent'])
                self.assertEqual('retire_unknown', journal['phase'])

    def test_completed_marker_without_its_durable_intent_is_rejected_before_rotation(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base)
            self.run_with_identity(client, base, reclaim=True)
            path = base/OPERATION/'journal.json'; value = json.loads(path.read_bytes())
            value['retire_intent'] = False
            subject().save_atomic(path, cycle.canonical(value))
            code = None; client.calls.clear()
            with patch.object(subject(), '_new_operation', side_effect=ProbeError('unexpected_new_operation')):
                try:
                    subject().run(client, base, reclaim=True)
                except ProbeError as error:
                    code = error.code
            self.assertEqual('handover_journal_invalid', code)
            self.assertEqual([], client.calls)

    def test_long_preview_has_throttled_phase_heartbeat(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; raw, current, files = catalog_fixture()
            clock = HostClock(); messages = []
            class QueuedClient(LifecycleClient):
                polls = 0
                def call(self, method, params):
                    if params['action'] == 'status':
                        self.polls += 1
                        if self.polls >= 48:
                            self.current.update(state='ready', phase='transfer')
                    return super().call(method, params)
            client = QueuedClient(raw, dict(current, state='queued', phase='preview'), files, base)
            result = self.run_with_identity(client, base, clock=clock, sleep=clock.sleep, notice=messages.append)
            self.assertEqual('ready', result['state'])
            self.assertGreaterEqual(len(messages), 3)
            self.assertLessEqual(len(messages), 5)
            self.assertTrue(all('秒' in line and OPERATION not in line for line in messages))

    def test_queued_restart_required_stops_without_waiting_for_status_or_reset(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); clock = HostClock()
            client.current.update(state='queued', phase='preview', restart_required=True)
            result = self.run_with_identity(client, base, reclaim=True, clock=clock, sleep=clock.sleep)
            self.assertTrue(result['restart_required'])
            self.assertEqual(['preview'], [params['action'] for _method, params in client.calls])

    def test_unknown_resume_reverifies_custody_before_any_resolution_rpc(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); client.uncertain_retire = True
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaises(ProbeError):
                subject().run(client, base, reclaim=True)
            index = json.loads((base/OPERATION/'bundle-index.json').read_bytes())
            volume = base/OPERATION/index['volumes'][0]['name']
            volume.unlink(); client.calls.clear()
            with self.assertRaisesRegex(ProbeError, 'handover_bundle_invalid'):
                subject().run(client, base, reclaim=True)
            self.assertEqual([], client.calls)
            self.assertEqual(1, client.retire_count)

    def test_unknown_resolution_restart_required_keeps_intent_and_stops_without_game(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; client = self.prepare(base); client.uncertain_retire = True
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaises(ProbeError):
                subject().run(client, base, reclaim=True)
            original = client.call
            def restart_reply(method, params):
                if params['action'] == 'status':
                    client.calls.append((method, dict(params)))
                    return SimpleNamespace(result=envelope(dict(client.current, restart_required=True)))
                return original(method, params)
            client.calls.clear()
            with patch.object(client, 'call', side_effect=restart_reply):
                result = self.run_with_identity(client, base, reclaim=True)
            self.assertTrue(result['restart_required'])
            self.assertEqual(['status'], [params['action'] for _method, params in client.calls])
            journal = json.loads((base/OPERATION/'journal.json').read_bytes())
            self.assertIs(True, journal['retire_intent'])
            self.assertEqual('retire_unknown', journal['phase'])

    def test_never_received_retire_is_atomically_closed_then_stops_until_next_explicit_invocation(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'handover'; raw, current, files = catalog_fixture()
            class UnreceivedClient(LifecycleClient):
                closed = False
                def call(self, method, params):
                    if params['action'] == 'retire':
                        self.retire_count += 1; self.calls.append((method, dict(params)))
                        raise ProbeError('connection_error')
                    if params['action'] == 'status':
                        self.calls.append((method, dict(params)))
                        if 'proof' in params:
                            self.closed = True
                            return SimpleNamespace(result=envelope(dict(self.current,
                                state='failed', phase='none', reason='not_accepted', expires_at_ns=None)))
                        return SimpleNamespace(result=envelope(dict(self.current)))
                    return super().call(method, params)
            client = UnreceivedClient(raw, current, files, base)
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaisesRegex(ProbeError, 'connection_error'):
                subject().run(client, base, reclaim=True)
            client.calls.clear()
            result = self.run_with_identity(client, base, reclaim=True)
            self.assertEqual('not_accepted', result['reason'])
            self.assertTrue(client.closed)
            self.assertEqual(['status'], [params['action'] for _method, params in client.calls])
            journal = json.loads((base/OPERATION/'journal.json').read_bytes())
            self.assertEqual('closed', journal['phase'])
            self.assertEqual(journal['proof'], client.calls[0][1]['proof'])
            self.assertEqual(1, client.retire_count)
            # A separate explicit invocation may create a new operation only
            # after the durable not-accepted marker; this call does not do so.
            code = None
            with patch.object(subject(), '_new_operation', side_effect=ProbeError('explicit_new_operation_allowed')):
                try:
                    subject().run(client, base, reclaim=True)
                except ProbeError as error:
                    code = error.code
            self.assertEqual('explicit_new_operation_allowed', code)


class EvidenceHandoverEntry128Tests(unittest.TestCase):
    def invoke(self, value=None, error=None, args=()):
        module = subject(); output = io.StringIO()
        fake_client = SimpleNamespace(check_schema=lambda: None)
        with tempfile.TemporaryDirectory() as temporary, patch.object(Path, 'home', return_value=Path(temporary)), \
                patch.object(module, 'load_pairing', return_value=(KEY, TOK)), \
                patch.object(module, 'Crypto', return_value=Crypto(native=False)), \
                patch.object(module, 'HandoverClient', return_value=fake_client), \
                patch.object(module, 'run', return_value=value, side_effect=error) as run, redirect_stdout(output):
            code = module.main(list(args))
            options = run.call_args.kwargs if run.called else None
        return code, output.getvalue(), options

    def test_preview_is_default_and_uses_home_private_storage_without_game_calls(self):
        code, text, options = self.invoke(status())
        self.assertEqual(0, code)
        self.assertIs(False, options['reclaim'])
        self.assertIn('確認だけ', text)
        self.assertNotIn('整理しました', text)
        self.assertNotIn(OPERATION, text)

    def test_cli_completed_pending_and_restart_outcomes_are_specific(self):
        cases = ((status(state='completed', phase='done', expires_at_ns=None,
            bundle_index_sha256='b'*64, bundle_bytes=123, volume_count=1), 0, '整理しました'),
            (status(state='blocked', phase='preview', reason='unpublished', pending_count=1), 3, '未回収'),
            (status(restart_required=True), 4, '完全終了'),
            (status(source_count=0, cycles_count=0, file_count=0, byte_count=0), 2, '未完了'))
        for value, expected, label in cases:
            with self.subTest(expected=expected):
                code, text, options = self.invoke(value, args=('--handover-and-reclaim', '--python-crypto'))
                self.assertEqual(expected, code)
                self.assertIn(label, text)
                self.assertIs(True, options['reclaim'])
                self.assertNotIn(OPERATION, text)
                self.assertNotIn('config', text)

    def test_cli_errors_never_print_remote_text_tokens_or_private_paths(self):
        for error in (OSError(PRIVATE), ProbeError('rpc_error'), ProbeError(PRIVATE+' /private/path')):
            with self.subTest(error=type(error).__name__):
                code, text, _options = self.invoke(error=error)
                self.assertEqual(2, code)
                self.assertNotIn(PRIVATE, text)
                self.assertNotIn('/private/path', text)
                self.assertIn('保持', text)

    def test_closed_unaccepted_and_unconfirmed_retire_give_safe_next_invocation_guidance(self):
        closed = status(state='failed', phase='none', reason='not_accepted', expires_at_ns=None)
        code, text, _options = self.invoke(closed, args=('--handover-and-reclaim',))
        self.assertEqual(2, code)
        self.assertIn('受理', text)
        self.assertIn('次回', text)
        code, text, _options = self.invoke(error=ProbeError('handover_retire_unconfirmed'))
        self.assertEqual(2, code)
        self.assertIn('同じ', text)

    def test_check_is_local_and_does_not_change_normal126_required_capabilities(self):
        module = subject(); output = io.StringIO()
        with patch.object(module, 'load_pairing', side_effect=AssertionError('check must be local')), redirect_stdout(output):
            self.assertEqual(0, module.main(['--check']))
        self.assertEqual('native-storage-handover-v1 / '+cycle.API_VERSION+'\n', output.getvalue())
        from necroprobe.test125 import DeviceClient125
        from necroprobe.test126 import DeviceClient126, IMPLEMENTATION_CAPABILITY
        self.assertEqual(DeviceClient125.required_capabilities | frozenset((IMPLEMENTATION_CAPABILITY,)),
            DeviceClient126.required_capabilities)


class EvidenceHandoverTransport129Tests(TimerTestCase):
    """Real crypto/auth/timer path; synthetic clock latency is not phone speed."""
    def params(self, action, **extra):
        value = dict(run_id=OPERATION, mode='storage_handover', action=action)
        if action in ('inventory', 'chunk'):
            value.update(inventory_sha256='a'*64, offset=0)
        if action == 'chunk':
            value.update(source_id='b'*64, artifact_id='c'*64)
        value.update(extra)
        return value

    def proof(self):
        return dict(schema='ngg2-full-handover-proof-v1', inventory_sha256='a'*64,
            bundle_index_sha256='b'*64, bundle_bytes=123, volume_count=1,
            source_count=1, file_count=1, byte_count=3, verification='sha256-crc-fsync-v1')

    def test_inventory_and_chunk_keep_real_owned_timer_for_eight_seconds_including_crypto(self):
        for action in ('inventory', 'chunk'):
            with self.subTest(action=action):
                clock = HostClock(); calls = []
                class DelayedCrypto(Crypto):
                    def xor(self, key, nonce, data):
                        result = super().xor(key, nonce, data)
                        clock.sleep(3)
                        return result
                def transport(body, seconds):
                    _nonce, request = decode_request(body)
                    calls.append((request['method'], request['params'], seconds))
                    return seal(body, dict(result=envelope(dict(authenticated=True))))
                client = client_type()(transport, KEY, TOK, timeout=8,
                    crypto=DelayedCrypto(native=False), deadline_owner=self.timer)
                error = None; reply = None
                with patch('necroprobe.deadlines.time.monotonic', side_effect=lambda: clock()/1_000_000_000):
                    try:
                        reply = client.call(cycle.IRREGULAR_PROTOCOL.query, self.params(action))
                    except ProbeError as failure:
                        error = failure.code
                self.assertIsNone(error, 'six synthetic crypto seconds must fit the handover read budget')
                self.assertTrue(reply.result['payload']['authenticated'])
                self.assertEqual([(cycle.IRREGULAR_PROTOCOL.query, self.params(action), 8)], calls)
                self.assertEqual(6_000_000_000, clock())

    def test_preview_status_retire_and_schema_keep_two_seconds(self):
        calls = []
        def transport(body, seconds):
            _nonce, request = decode_request(body); calls.append((request['params'], seconds))
            return seal(body, dict(result=envelope({})))
        client = client_type()(transport, KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        for params in (self.params('preview'), self.params('status'),
                self.params('status', proof=self.proof()), self.params('retire', proof=self.proof())):
            client.call(cycle.IRREGULAR_PROTOCOL.query, params)
            self.assertEqual(2, calls[-1][1])
        module = subject(); schema_budgets = []
        class SchemaTransport(module.HttpTransport):
            def schema(self, seconds):
                schema_budgets.append(seconds)
                return cycle.canonical(dict(server_version=cycle.API_VERSION, protocol_version=1,
                    capability_tags=[cycle.CAPABILITY, cycle.IRREGULAR_PROTOCOL.capability, module.CAPABILITY]))
        client = client_type()(SchemaTransport(), KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        client.check_schema()
        self.assertEqual([2], schema_budgets)

    def test_read_override_preserves_mac_id_wire_cap_and_transport_after_failure(self):
        for action in ('inventory', 'chunk'):
            for options, expected in ((dict(corrupt_mac=True), 'response_mac_mismatch'),
                    (dict(wrong_id=True), 'response_id_mismatch'), (dict(overflow=True), 'http_body_limit')):
                with self.subTest(action=action, options=options):
                    calls = []
                    def transport(body, seconds):
                        calls.append(seconds)
                        return b'x'*(cycle.MAX_WIRE+1) if options.get('overflow') else seal(
                            body, dict(result=envelope({})), **options)
                    client = client_type()(transport, KEY, TOK, timeout=8,
                        crypto=Crypto(native=False), deadline_owner=self.timer)
                    with self.assertRaisesRegex(ProbeError, expected):
                        cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, self.params(action))
                    self.assertEqual([8], calls, 'a failed authenticated read must not be retried')
                    self.assertIs(transport, client.transport)
        limits = []; module = subject()
        class BoundedHttp(module.HttpTransport):
            def _exchange(self, method, path, body, seconds, maximum):
                limits.append((method, path, seconds, maximum))
                raise ProbeError('http_body_limit')
        client = client_type()(BoundedHttp(), KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        with self.assertRaisesRegex(ProbeError, 'http_body_limit'):
            client.call(cycle.IRREGULAR_PROTOCOL.query, self.params('chunk'))
        self.assertEqual([('POST', '/rpc', 8, 512*1024)], limits)

    def test_read_timeout_caps_and_closed_method_validation_do_not_widen(self):
        calls = []
        def transport(body, seconds):
            calls.append(seconds); return seal(body, dict(result=envelope({})))
        for capacity, explicit, expected in ((8, None, 8), (8, 2, 2), (8, 4, 4), (1, None, 1)):
            with self.subTest(capacity=capacity, explicit=explicit):
                client = client_type()(transport, KEY, TOK, timeout=capacity,
                    crypto=Crypto(native=False), deadline_owner=self.timer)
                error = None
                try:
                    client.call(cycle.IRREGULAR_PROTOCOL.query, self.params('chunk'), timeout=explicit)
                except ProbeError as failure:
                    error = failure.code
                self.assertIsNone(error)
                self.assertEqual(expected, calls[-1])
        client = client_type()(transport, KEY, TOK, timeout=8,
            crypto=Crypto(native=False), deadline_owner=self.timer)
        calls.clear()
        for seconds in (8.01, True, 0, float('inf'), float('nan')):
            with self.subTest(seconds=seconds), self.assertRaises(ProbeError):
                client.call(cycle.IRREGULAR_PROTOCOL.query, self.params('chunk'), timeout=seconds)
        bad = ((cycle.IRREGULAR_PROTOCOL.query, self.params('chunk', offset=True)),
            (cycle.IRREGULAR_PROTOCOL.query, self.params('chunk', extra=PRIVATE)),
            (cycle.IRREGULAR_PROTOCOL.query, dict(run_id=OPERATION, mode='chunk', offset=0)),
            ('necro_native_start', self.params('chunk')), ('necro_native_cancel', dict(run_id=OPERATION)))
        for method, params in bad:
            with self.subTest(method=method, params=params), self.assertRaises(ProbeError):
                client.call(method, params)
        with self.assertRaises(ProbeError):
            client.call(cycle.IRREGULAR_PROTOCOL.query, self.params('preview'), timeout=4)
        self.assertEqual([], calls)


class EvidenceHandoverEntry129Tests(unittest.TestCase):
    def test_real_entry_requests_read_capacity_eight_without_changing_preview_mode(self):
        module = subject(); output = io.StringIO()
        with tempfile.TemporaryDirectory() as temporary, patch.object(Path, 'home', return_value=Path(temporary)), \
                patch.object(module, 'load_pairing', return_value=(KEY, TOK)), \
                patch.object(module, 'Crypto', return_value=Crypto(native=False)), \
                patch.object(module, 'HandoverClient') as factory, \
                patch.object(module, 'run', return_value=status()) as run, redirect_stdout(output):
            self.assertEqual(0, module.main([]))
            self.assertEqual(8, factory.call_args.kwargs['timeout'])
            self.assertFalse(run.call_args.kwargs['reclaim'])


class ReplayLeaseClient129(LifecycleClient):
    """Native highwater predates host checkpoint; all old ranges are replay.

    Native time is represented in the host test clock for this fixture only.
    Production must never compare native expires_at_ns with host monotonic time.
    """
    def __init__(self, raw, current, files, base, clock, *, inventory_delay=0, chunk_delay=10,
            refresh_delay=0, failure=None):
        super().__init__(raw, current, files, base)
        self.clock = clock; self.inventory_delay = inventory_delay; self.chunk_delay = chunk_delay
        self.refresh_delay = refresh_delay; self.failure = failure; self.pending_preview = None
        self.expiry = clock()+300_000_000_000
        self.inventory_highwater = len(raw); self.file_ordinal = len(files); self.file_offset = 0
        self.preview_trace = []; self.range_trace = []; self.advances = 0; self.hanging = False

    def call(self, method, params):
        action = params['action']
        if action == 'preview' and self.preview_count > 0:
            if self.failure == 'unknown':
                self.calls.append((method, dict(params))); raise ProbeError('rpc_deadline')
            if self.failure in ('changed', 'owner_inactive'):
                self.calls.append((method, dict(params)))
                return SimpleNamespace(result=envelope(dict(self.current, state='blocked', phase='preview', reason=self.failure)))
            if self.failure == 'hang' or self.refresh_delay:
                self.calls.append((method, dict(params))); self.preview_count += 1
                self.pending_preview = (self.clock(), len(self.range_trace))
                self.hanging = self.failure == 'hang'
                return SimpleNamespace(result=envelope(dict(self.current, state='queued', phase='preview')))
        if action == 'status' and self.pending_preview is not None:
            self.calls.append((method, dict(params)))
            if self.hanging or self.clock() < self.pending_preview[0]+int(self.refresh_delay*1_000_000_000):
                return SimpleNamespace(result=envelope(dict(self.current, state='queued', phase='preview')))
            began, count = self.pending_preview; self.pending_preview = None
            self.expiry = self.clock()+300_000_000_000
            self.preview_trace.append((began, self.clock(), count))
            return SimpleNamespace(result=envelope(dict(self.current)))
        if action == 'preview':
            result = super().call(method, params)
            self.expiry = self.clock()+300_000_000_000
            self.preview_trace.append((self.clock(), self.clock(), len(self.range_trace)))
            return result
        if action in ('inventory', 'chunk'):
            if self.clock() >= self.expiry:
                raise ProbeError('handover_read_expired')
            self.range_trace.append((action, self.clock(), params['offset']))
            self.clock.sleep(self.inventory_delay if action == 'inventory' else self.chunk_delay)
            # Preserved native inventory/file highwater is ahead of every
            # requested range. Success therefore does NOT renew expiry.
        return super().call(method, params)


class EvidenceHandoverLease129Tests(HandoverAssertions, unittest.TestCase):
    def transfer(self, client, base, clock):
        with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
            return self.succeeds('run', client, base, reclaim=True, clock=clock, sleep=clock.sleep)

    def test_replayed_files_refresh_at_200_mid_volume_and_bind_ready_completion_to_same_proof(self):
        raw, current, files = catalog_fixture((b'a'*MIB, b'b'*MIB))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); control_base = root/'control'
            control = LifecycleClient(raw, current, files, control_base)
            self.transfer(control, control_base, HostClock())
            base = root/'resume'; clock = HostClock()
            client = ReplayLeaseClient129(raw, current, files, base, clock, refresh_delay=250)
            result = self.transfer(client, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual([(0, 0, 0), (200_000_000_000, 450_000_000_000, 21),
                (570_000_000_000, 820_000_000_000, 33)], client.preview_trace)
            self.assertEqual(32, sum(kind == 'chunk' for kind, _time, _offset in client.range_trace))
            self.assertEqual((len(raw), len(files), 0),
                (client.inventory_highwater, client.file_ordinal, client.file_offset))
            self.assertEqual(0, client.advances)
            self.assertEqual(control.proof, client.proof)
            self.assertEqual(1, client.retire_count)

    def test_inventory_replay_refreshes_before_200_second_idle_boundary_without_rebinding_raw_catalog(self):
        raw, current, files = empty_volume_prefix_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'resume'; clock = HostClock()
            client = ReplayLeaseClient129(raw, current, files, base, clock, inventory_delay=20, chunk_delay=0)
            result = self.transfer(client, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual(raw, (base/OPERATION/'inventory.ndjson').read_bytes())
            inventory = [row for row in client.range_trace if row[0] == 'inventory']
            self.assertGreater(len(inventory), 15)
            self.assertIn((200_000_000_000, 200_000_000_000, 10), client.preview_trace)
            self.assertEqual(1, client.retire_count)
            self.assertEqual(current['inventory_sha256'], client.proof['inventory_sha256'])

    def test_changed_inactive_or_unknown_refresh_sends_no_further_chunk_or_retire(self):
        raw, current, files = catalog_fixture((b'a'*MIB, b'b'*MIB))
        for failure, expected in (('changed', 'handover_catalog_changed'),
                ('owner_inactive', 'handover_revalidation_failed'), ('unknown', 'rpc_deadline')):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)/'resume'; clock = HostClock()
                client = ReplayLeaseClient129(raw, current, files, base, clock, failure=failure)
                code = None
                with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
                    try:
                        subject().run(client, base, reclaim=True, clock=clock, sleep=clock.sleep)
                    except ProbeError as error:
                        code = error.code
                self.assertEqual(expected, code)
                self.assertEqual(20, sum(kind == 'chunk' for kind, _time, _offset in client.range_trace))
                self.assertEqual(0, client.retire_count)
                journal = json.loads((base/OPERATION/'journal.json').read_bytes())
                self.assertFalse(journal['retire_intent'])
                self.assertEqual((b'a'*MIB, b'b'*MIB), tuple(row[2] for row in client.files))

    def test_mid_volume_fresh_preview_retains_its_original_300_second_job_bound(self):
        raw, current, files = catalog_fixture((b'a'*MIB, b'b'*MIB))
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'resume'; clock = HostClock()
            client = ReplayLeaseClient129(raw, current, files, base, clock, failure='hang'); code = None
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)):
                try:
                    subject().run(client, base, reclaim=True, clock=clock, sleep=clock.sleep)
                except ProbeError as error:
                    code = error.code
            self.assertEqual('handover_deadline', code)
            self.assertEqual(500_000_000_000, clock())
            self.assertEqual(20, sum(kind == 'chunk' for kind, _time, _offset in client.range_trace))
            self.assertEqual(0, client.retire_count)

    def test_unknown_retire_never_runs_time_based_preview_or_reposts_the_intent(self):
        raw, current, files = catalog_fixture((b'a'*MIB, b'b'*MIB))
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)/'resume'; clock = HostClock()
            client = ReplayLeaseClient129(raw, current, files, base, clock); client.uncertain_retire = True
            with patch('uuid.uuid4', return_value=SimpleNamespace(hex=OPERATION)), self.assertRaisesRegex(ProbeError, 'connection_error'):
                subject().run(client, base, reclaim=True, clock=clock, sleep=clock.sleep)
            clock.sleep(400); client.calls.clear()
            result = self.transfer(client, base, clock)
            self.assertEqual('completed', result['state'])
            self.assertEqual(['status'], [params['action'] for _method, params in client.calls])
            self.assertEqual(client.proof, client.calls[0][1]['proof'])
            self.assertEqual(1, client.retire_count)
