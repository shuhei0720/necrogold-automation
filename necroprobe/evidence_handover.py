"""Explicit full-byte custody transfer. This client never starts a game."""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import time
import uuid
import zipfile
import zlib

from . import native_cycle as cycle
from .crypto import Crypto
from .deadlines import OwnedRpcTimer
from .protocol import HttpTransport, load_pairing
from .validation import ProbeError, b64, json_object, number

CAPABILITY = 'necrogold_native_storage_handover128_v1'
COMPRESSED_CAPABILITY = 'necrogold_native_storage_handover130_v1'
MODE = 'storage_handover'
CHUNK = 65536
MIB = 1024*1024
COMPRESSED_PLAIN = MIB
COMPRESSED_WIRE = 256*1024
MAX_LEASE_NS = 300_000_000_000
MAX_CATALOG = 129*MIB
MAX_FILE = 2*MIB
MAX_VOLUME_BYTES = 64*MIB
MAX_MEMBERS = 1024
MAX_SOURCES = 256
MAX_FILES = MAX_SOURCES*1024
MAX_BYTES = MAX_SOURCES*cycle.SLOT_BYTES
MAX_BUNDLE = MAX_BYTES+MAX_FILES*4096
ROOTS = ('NGG2Cycles', 'NGG2RecoveryExports')
STATUS_KEYS = frozenset(('schema', 'operation_id', 'state', 'phase', 'reason', 'inventory_sha256',
    'inventory_bytes', 'cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count',
    'pending_count', 'bundle_index_sha256', 'bundle_bytes', 'volume_count', 'restart_required', 'expires_at_ns'))
REASONS = frozenset(('none', 'busy', 'owner_inactive', 'unpublished', 'changed', 'expired',
    'quota', 'integrity', 'storage', 'conflict', 'not_found', 'not_accepted'))
JOURNAL_KEYS = frozenset(('schema', 'operation_id', 'inventory_sha256', 'phase', 'volume_count',
    'retire_intent', 'proof', 'last_error'))


def require(value, code):
    if not value:
        raise ProbeError(code)


def integer(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _proof(value, inventory=None):
    keys = {'schema', 'inventory_sha256', 'bundle_index_sha256', 'bundle_bytes', 'volume_count',
        'source_count', 'file_count', 'byte_count', 'verification'}
    if (type(value) is not dict or set(value) != keys or value['schema'] != 'ngg2-full-handover-proof-v1'
            or value['verification'] != 'sha256-crc-fsync-v1'
            or not all(cycle.digest(value[key]) for key in ('inventory_sha256', 'bundle_index_sha256'))
            or not all(integer(value[key], maximum) for key, maximum in (
                ('bundle_bytes', MAX_BUNDLE), ('volume_count', MAX_FILES), ('source_count', MAX_SOURCES),
                ('file_count', MAX_FILES), ('byte_count', MAX_BYTES)))):
        return False
    if value['file_count'] == 0:
        valid = value['volume_count'] == value['bundle_bytes'] == 0
    else:
        valid = 1 <= value['volume_count'] <= value['file_count'] and value['bundle_bytes'] > 0
    return valid and (inventory is None or all(value[key] == inventory[key] for key in
        ('inventory_sha256', 'source_count', 'file_count', 'byte_count')))


class HandoverClient(cycle.CycleClient):
    protocol_spec = cycle.IRREGULAR_PROTOCOL
    required_capabilities = frozenset((CAPABILITY,))
    compressed_handover = False

    def check_schema(self):
        # Retain the existing required128 contract so a durable old retire
        # intent can still resolve through its same-proof status-only path.
        require(isinstance(self.transport, HttpTransport), 'cycle_schema_unavailable')
        require(self.deadline_owner is not None, 'timer_owner_required')
        self.compressed_handover = False
        with self.deadline_owner.deadline(min(2, self.timeout)):
            value = json_object(self.transport.schema(min(2, self.timeout)), cycle.MAX_WIRE)
        require(value.get('server_version') == cycle.API_VERSION, 'native_capability_missing')
        capabilities = value.get('capability_tags')
        require(type(capabilities) is list and len(capabilities) <= 256
            and all(type(item) is str and len(item) <= 128 for item in capabilities)
            and cycle.CAPABILITY in capabilities and self.protocol_spec.capability in capabilities
            and self.required_capabilities <= set(capabilities)
            and type(value.get('protocol_version')) is int and value['protocol_version'] == 1,
            'native_capability_missing')
        self.compressed_handover = COMPRESSED_CAPABILITY in capabilities
        return {'api_version': cycle.API_VERSION, 'capability': self.protocol_spec.capability}

    def call(self, method, params=None, *, timeout=None):
        if not (type(params) is dict and params.get('mode') == MODE
                and params.get('action') in ('inventory', 'chunk', 'compressed_chunk')):
            return super().call(method, params, timeout=timeout)
        ceiling = min(self.timeout, 8)
        timeout = ceiling if timeout is None else number(timeout, .001, ceiling)
        transport = self.transport
        maximum = cycle.MAX_BULK_WIRE if params['action'] == 'compressed_chunk' else cycle.MAX_WIRE
        def bounded(body, seconds):
            if isinstance(transport, HttpTransport):
                return transport._exchange('POST', '/rpc', body, seconds, maximum)
            raw = transport(body, seconds)
            require(type(raw) is bytes and len(raw) <= maximum, 'http_body_limit')
            return raw
        self.transport = bounded
        try:
            # Retain the ordinary authenticated protocol and owned timer;
            # bypass only CycleClient's two-second small-query ceiling.
            return cycle.Client.call(self, method, params, timeout=timeout)
        finally:
            self.transport = transport

    def _validate(self, method, params):
        code = 'method_not_allowed'
        require(method == cycle.IRREGULAR_PROTOCOL.query and type(params) is dict, code)
        require(cycle.identifier(params.get('run_id')) and params.get('mode') == MODE, code)
        action = params.get('action')
        extras = {'preview': set(), 'status': set(), 'inventory': {'inventory_sha256', 'offset'},
            'chunk': {'inventory_sha256', 'source_id', 'artifact_id', 'offset'},
            'compressed_chunk': {'inventory_sha256', 'source_id', 'artifact_id', 'offset'}, 'retire': {'proof'}}
        if action == 'status' and 'proof' in params:
            extras['status'] = {'proof'}
        require(type(action) is str and action in extras
            and set(params) == {'run_id', 'mode', 'action'} | extras[action], code)
        if action in ('inventory', 'chunk', 'compressed_chunk'):
            require(cycle.digest(params['inventory_sha256']) and integer(params['offset'], MAX_CATALOG)
                and params['offset'] % CHUNK == 0, code)
        if action in ('chunk', 'compressed_chunk'):
            require(all(cycle.digest(params[key]) for key in ('source_id', 'artifact_id'))
                and params['offset'] <= MAX_FILE, code)
        if action == 'retire' or action == 'status' and 'proof' in params:
            require(_proof(params['proof']), code)


def _payload(value, operation, code):
    try:
        return cycle.envelope(value, operation, MODE, protocol_spec=cycle.IRREGULAR_PROTOCOL)
    except ProbeError:
        raise ProbeError(code) from None


def read_status(value, operation):
    code = 'handover_status_invalid'; p = _payload(value, operation, code)
    require(set(p) == STATUS_KEYS and p['schema'] == 'ngg2-storage-handover-v1'
        and p['operation_id'] == operation, code)
    require(p['state'] in ('queued', 'ready', 'retiring', 'completed', 'blocked', 'failed', 'unavailable')
        and p['phase'] in ('preview', 'transfer', 'verify', 'commit', 'reclaim', 'done', 'none')
        and type(p['reason']) is str and p['reason'] in REASONS and type(p['restart_required']) is bool, code)
    limits = dict(inventory_bytes=MAX_CATALOG, cycles_count=128, recovery_count=128, source_count=MAX_SOURCES,
        file_count=MAX_FILES, byte_count=MAX_BYTES, pending_count=128, bundle_bytes=MAX_BUNDLE,
        volume_count=MAX_FILES, expires_at_ns=2**63-1)
    require(all(p[key] is None or integer(p[key], maximum) for key, maximum in limits.items()), code)
    require(all(p[key] is None or cycle.digest(p[key]) for key in ('inventory_sha256', 'bundle_index_sha256')), code)
    if all(p[key] is not None for key in ('cycles_count', 'recovery_count', 'source_count')):
        require(p['cycles_count']+p['recovery_count'] == p['source_count'], code)
    catalog = ('inventory_sha256', 'inventory_bytes', 'cycles_count', 'recovery_count',
        'source_count', 'file_count', 'byte_count', 'pending_count')
    bundle = ('bundle_index_sha256', 'bundle_bytes', 'volume_count')
    require(all(p[key] is None for key in bundle) or all(p[key] is not None for key in bundle), code)
    if p['state'] == 'ready':
        require(p['phase'] == 'transfer' and p['reason'] == 'none' and p['pending_count'] == 0
            and all(p[key] is not None for key in catalog) and p['inventory_bytes'] > 0
            and all(p[key] is None for key in bundle) and p['expires_at_ns'] is not None, code)
    if p['state'] == 'completed':
        require(p['phase'] == 'done' and p['reason'] == 'none'
            and all(p[key] is not None for key in catalog+bundle), code)
        require(_proof(dict(schema='ngg2-full-handover-proof-v1', verification='sha256-crc-fsync-v1',
            **{key: p[key] for key in ('inventory_sha256', 'bundle_index_sha256', 'bundle_bytes',
                'volume_count', 'source_count', 'file_count', 'byte_count')})), code)
    if p['state'] == 'unavailable':
        require(p['phase'] == 'none' and p['reason'] == 'not_found', code)
    if p['reason'] == 'not_accepted':
        require(p['state'] == 'failed' and p['phase'] == 'none' and p['expires_at_ns'] is None
            and all(p[key] is not None for key in catalog) and p['inventory_bytes'] > 0
            and p['pending_count'] == 0 and all(p[key] is None for key in bundle), code)
    return dict(p)


def _slice(p, operation, sha, offset, total, keys, schema, code):
    require(set(p) == keys and p['schema'] == schema and p['operation_id'] == operation
        and p['inventory_sha256'] == sha and type(p['offset']) is int and p['offset'] == offset
        and type(p['total_bytes']) is int and p['total_bytes'] == total and type(p['eof']) is bool, code)
    try:
        raw = b64(p['data_base64'], CHUNK)
    except ProbeError:
        raise ProbeError(code) from None
    require(0 <= offset < total and len(raw) == min(CHUNK, total-offset)
        and type(p['next_offset']) is int and p['next_offset'] == offset+len(raw)
        and p['eof'] is (offset+len(raw) == total), code)
    return raw


def inventory_page(value, operation, sha, offset, total):
    code = 'handover_inventory_invalid'
    return _slice(_payload(value, operation, code), operation, sha, offset, total,
        {'schema', 'operation_id', 'inventory_sha256', 'offset', 'total_bytes', 'data_base64', 'next_offset', 'eof'},
        'ngg2-storage-inventory-page-v1', code)


def artifact_chunk(value, operation, sha, item, offset):
    code = 'handover_chunk_invalid'; p = _payload(value, operation, code)
    require(p.get('source_id') == item['source_id'] and p.get('artifact_id') == item['artifact_id']
        and p.get('sha256') == item['sha256'], code)
    return _slice(p, operation, sha, offset, item['bytes'], {'schema', 'operation_id', 'inventory_sha256',
        'source_id', 'artifact_id', 'offset', 'total_bytes', 'sha256', 'data_base64', 'next_offset', 'eof'},
        'ngg2-storage-artifact-chunk-v1', code)


def artifact_compressed_chunk(value, operation, sha, item, offset):
    """Validate one closed reply, then yield at most64KiB per inflate step."""
    code = 'handover_compressed_chunk_invalid'; p = _payload(value, operation, code)
    require(set(p) == {'schema', 'operation_id', 'inventory_sha256', 'source_id', 'artifact_id',
        'offset', 'total_bytes', 'sha256', 'data_base64', 'next_offset', 'eof',
        'encoding', 'plain_bytes', 'lease_remaining_ns'}
        and p['schema'] == 'ngg2-storage-compressed-chunk-v1' and p['operation_id'] == operation
        and p['inventory_sha256'] == sha and p['source_id'] == item['source_id']
        and p['artifact_id'] == item['artifact_id'] and p['sha256'] == item['sha256']
        and type(p['offset']) is int and p['offset'] == offset
        and (0 <= offset < item['bytes'] or offset == item['bytes'] == 0)
        and type(p['total_bytes']) is int and p['total_bytes'] == item['bytes']
        and type(p['encoding']) is str and p['encoding'] in ('identity', 'deflate-raw')
        and integer(p['lease_remaining_ns'], MAX_LEASE_NS), code)
    expected = min(COMPRESSED_PLAIN if p['encoding'] == 'deflate-raw' else COMPRESSED_WIRE, item['bytes']-offset)
    require(type(p['plain_bytes']) is int and p['plain_bytes'] == expected
        and type(p['next_offset']) is int and p['next_offset'] == offset+expected
        and type(p['eof']) is bool and p['eof'] is (offset+expected == item['bytes']), code)
    try:
        encoded = b64(p['data_base64'], COMPRESSED_WIRE)
    except ProbeError:
        raise ProbeError(code) from None
    require((len(encoded) == expected if p['encoding'] == 'identity' else 0 < len(encoded) < expected), code)

    def pieces():
        if p['encoding'] == 'identity':
            for start in range(0, len(encoded), CHUNK):
                yield encoded[start:start+CHUNK]
            return
        decompressor = zlib.decompressobj(-15); pending = encoded; total = 0
        try:
            while True:
                before = len(pending)
                raw = decompressor.decompress(pending, min(CHUNK, expected-total+1))
                pending = decompressor.unconsumed_tail; total += len(raw)
                require(total <= expected, code)
                if raw:
                    yield raw
                if decompressor.eof:
                    require(total == expected and not pending and not decompressor.unused_data, code)
                    break
                require(raw or len(pending) < before, code)
        except zlib.error:
            raise ProbeError(code) from None
    return pieces(), p['lease_remaining_ns']


def _sync_directory(path):
    fd = os.open(str(path), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _fsync(fd)
    finally:
        os.close(fd)


def _fsync(descriptor):
    try:
        os.fsync(descriptor)
    except OSError as error:
        code = ('handover_durability_unsupported' if error.errno in
            (errno.EINVAL, errno.ENOTSUP, errno.ENOSYS) else 'handover_durability_failed')
        raise ProbeError(code) from None


def ensure_directory(path, *, private_root=None):
    path = Path(path).absolute(); cursor = Path(path.anchor)
    legacy = Path.home().absolute()/'.necroprobe'
    try:
        path.relative_to(legacy)
        boundary = legacy
    except ValueError:
        boundary = Path(private_root).absolute() if private_root is not None else path
    require(boundary == path or boundary in path.parents, 'handover_local_invalid')
    for component in path.parts[1:]:
        require(component not in ('.', '..'), 'handover_local_invalid')
        parent = cursor; cursor = cursor/component
        try:
            os.mkdir(cursor, 0o700)
        except FileExistsError:
            pass
        value = cursor.lstat()
        require(stat.S_ISDIR(value.st_mode) and not cursor.is_symlink(), 'handover_local_invalid')
        if cursor == boundary or boundary in cursor.parents:
            require(value.st_uid == os.getuid(), 'handover_private_directory_invalid')
            if cursor == legacy and stat.S_IMODE(value.st_mode) == 0o755:
                # Compatibility exception for the exact project cache created
                # by older clients. Never chmod HOME, foreign owners or0777.
                fd = os.open(str(cursor), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    opened = os.fstat(fd)
                    require((opened.st_dev, opened.st_ino, opened.st_uid) ==
                        (value.st_dev, value.st_ino, os.getuid()) and stat.S_IMODE(opened.st_mode) == 0o755,
                        'handover_private_directory_invalid')
                    os.fchmod(fd, 0o700); _fsync(fd); _sync_directory(parent)
                    value = os.fstat(fd)
                finally:
                    os.close(fd)
            require(stat.S_IMODE(value.st_mode) == 0o700, 'handover_private_directory_invalid')
        _sync_directory(parent)
    value = path.lstat()
    require(value.st_uid == os.getuid() and value.st_mode & 0o077 == 0, 'handover_local_invalid')
    _sync_directory(path)
    return path


def _open_file(path, maximum):
    fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW)
    try:
        value = os.fstat(fd)
        require(stat.S_ISREG(value.st_mode) and value.st_uid == os.getuid() and value.st_nlink == 1
            and value.st_mode & 0o077 == 0 and 0 <= value.st_size <= maximum, 'handover_local_invalid')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def _read(path, maximum):
    with _open_file(path, maximum) as source:
        raw = source.read(maximum+1)
    require(len(raw) <= maximum, 'handover_local_invalid')
    return raw


def save_atomic(path, raw):
    path = Path(path); require(type(raw) is bytes, 'handover_local_invalid')
    if path.exists() or path.is_symlink():
        with _open_file(path, MAX_CATALOG):
            pass
    temporary = path.with_name('.'+path.name+'.tmp-'+uuid.uuid4().hex)
    fd = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb') as target:
            target.write(raw); target.flush(); _fsync(target.fileno())
        os.replace(temporary, path); _sync_directory(path.parent)
    finally:
        if temporary.exists():
            temporary.unlink()


def _mode(value):
    return integer(value, 0o7777) and value & 0o077 == 0


def _artifact_kind(name):
    if type(name) is not str or not name.isascii():
        return None
    if name == 'session.json':
        return 'metadata'
    if name == '.publication-pending' or re.fullmatch(r'\.part-[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}', name):
        return 'uncommitted'
    if re.fullmatch(r'frame-[0-9a-f]{16}\.(json|rgba)', name):
        return 'raw' if name.endswith('.rgba') else 'metadata'
    if re.fullmatch(r'png-[0-9a-f]{16}\.(json|png)', name):
        return 'png' if name.endswith('.png') else 'metadata'
    if re.fullmatch(r'record-[0-9]{4}-trace_part\.json', name):
        return 'trace'  # TEST146: the run's controller trace parts, in their own room
    if re.fullmatch(r'export-[0-9a-f]{32}\.json', name) or re.fullmatch(r'record-[0-9]{4}-[a-z0-9_]{1,64}\.json', name):
        return 'metadata'
    return None


def _catalog_rows(path):
    with _open_file(path, MAX_CATALOG) as source:
        while True:
            line = source.readline(4097)
            if not line:
                break
            require(len(line) <= 4096 and line.endswith(b'\n') and not line.startswith(b'\xef\xbb\xbf'),
                'handover_catalog_invalid')
            try:
                yield line, json_object(line, 4096)
            except ProbeError:
                raise ProbeError('handover_catalog_invalid') from None


def validate_catalog(path, operation, current):
    code = 'handover_catalog_invalid'; hasher = hashlib.sha256(); length = 0
    header = None; directory = None; previous = None; sources = set(); counters = [0, 0]
    total_files = total_bytes = local_files = local_bytes = 0; last_name = ''; usage = {}
    def finish():
        if directory is not None:
            require(local_files == directory['file_count'] and local_bytes == directory['byte_count'], code)
    for raw, row in _catalog_rows(path):
        hasher.update(raw); length += len(raw)
        kind = row.get('kind')
        if header is None:
            require(kind == 'header' and set(row) == {'kind', 'schema', 'operation_id', 'cycles_count',
                'recovery_count', 'source_count', 'file_count', 'byte_count', 'roots'}
                and row['schema'] == 'ngg2-originals-catalog-v1' and row['operation_id'] == operation, code)
            require(all(row[key] == current[key] and type(row[key]) is int for key in
                ('cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count')), code)
            require(type(row['roots']) is list and len(row['roots']) == 2, code)
            for root, value in zip(ROOTS, row['roots']):
                require(type(value) is dict and set(value) == {'root', 'present', 'mode'} and value['root'] == root
                    and type(value['present']) is bool and (_mode(value['mode']) if value['present'] else value['mode'] is None), code)
            header = row; continue
        if kind == 'directory':
            finish()
            require(set(row) == {'kind', 'source_id', 'root', 'directory', 'mode', 'snapshot_sha256', 'file_count', 'byte_count'}
                and row['root'] in ROOTS and type(row['directory']) is str, code)
            index = ROOTS.index(row['root']); name = row['directory']
            require(re.fullmatch('[0-9a-f]{32}' if index == 0 else '[0-9a-f]{32}-[0-9a-f]{32}', name)
                and row['source_id'] == digest((row['root']+'/'+name).encode()) and row['source_id'] not in sources
                and _mode(row['mode']) and cycle.digest(row['snapshot_sha256'])
                and integer(row['file_count'], 1024) and integer(row['byte_count'], cycle.SLOT_BYTES)
                and header['roots'][index]['present'] and (previous is None or (index, name) > previous), code)
            sources.add(row['source_id']); counters[index] += 1
            require(len(sources) <= MAX_SOURCES and counters[index] <= 128, code)
            previous = (index, name); directory = row; local_files = local_bytes = 0; last_name = ''; usage = {}
        elif kind == 'file':
            require(directory is not None and set(row) == {'kind', 'source_id', 'artifact_id', 'name',
                'artifact_kind', 'mode', 'bytes', 'sha256'} and row['source_id'] == directory['source_id']
                and type(row['name']) is str and row['name'] > last_name
                and row['artifact_id'] == digest(row['name'].encode()) and _artifact_kind(row['name']) == row['artifact_kind']
                and row['artifact_kind'] in ('raw', 'png', 'metadata', 'uncommitted', 'trace') and _mode(row['mode'])
                and integer(row['bytes'], MAX_FILE) and cycle.digest(row['sha256']), code)
            last_name = row['name']; local_files += 1; total_files += 1
            local_bytes += row['bytes']; total_bytes += row['bytes']
            usage[row['artifact_kind']] = usage.get(row['artifact_kind'], 0)+row['bytes']
            require(local_files <= 1024 and total_files <= MAX_FILES and total_bytes <= MAX_BYTES
                and usage[row['artifact_kind']] <= {'raw': 64, 'png': 88, 'metadata': 2, 'uncommitted': 2,
                                                'trace': 88}[row['artifact_kind']]*MIB, code)
        else:
            raise ProbeError(code)
    finish()
    require(header is not None and hasher.hexdigest() == current['inventory_sha256'] and length == current['inventory_bytes']
        and counters == [header['cycles_count'], header['recovery_count']]
        and len(sources) == header['source_count'] and total_files == header['file_count'] and total_bytes == header['byte_count'], code)
    return header


def _files(path):
    directory = None
    for _raw, row in _catalog_rows(path):
        if row['kind'] == 'directory':
            directory = row
        elif row['kind'] == 'file':
            yield dict(row, member=directory['root']+'/'+directory['directory']+'/'+row['name'])


def _groups(path):
    group = []; size = 0
    for item in _files(path):
        if group and (len(group) == MAX_MEMBERS or size+item['bytes'] > MAX_VOLUME_BYTES):
            yield group; group = []; size = 0
        group.append(item); size += item['bytes']
    if group:
        yield group


def _check(cancelled, clock, deadline):
    require(not cancelled(), 'handover_cancelled')
    require(clock() < deadline, 'handover_deadline')


class _ByteProgress:
    def __init__(self, notice, clock, label):
        self.notice = notice; self.clock = clock; self.label = label; self.last = clock()

    def emit(self, done, total, *, force=False):
        now = self.clock()
        if force or now-self.last >= 5_000_000_000:
            target = (total+1023)//1024
            received = target if done == total else done//1024
            self.notice(self.label+': '+str(received)+'/'+str(target)+' KiB')
            self.last = now


def _file_digest(path, *, sync=False, cancelled, clock, deadline, notice):
    size = 0; hasher = hashlib.sha256()
    reporter = _ByteProgress(notice, clock, '控え確定')
    with _open_file(path, MAX_VOLUME_BYTES+MAX_MEMBERS*4096) as source:
        total = os.fstat(source.fileno()).st_size
        while True:
            _check(cancelled, clock, deadline)
            raw = source.read(CHUNK)
            _check(cancelled, clock, deadline)
            if not raw:
                break
            size += len(raw); hasher.update(raw)
            reporter.emit(size, total)
        if sync:
            _fsync(source.fileno())
        _check(cancelled, clock, deadline)
    return size, hasher.hexdigest()


def _verify_volume(path, group, *, cancelled=lambda: False, clock=time.monotonic_ns, notice=lambda text: None):
    deadline = clock()+300_000_000_000
    reporter = _ByteProgress(notice, clock, '控え照合'); verified = 0
    expected_bytes = sum(item['bytes'] for item in group)
    try:
        with _open_file(path, MAX_VOLUME_BYTES+MAX_MEMBERS*4096) as source, zipfile.ZipFile(source) as archive:
            require(archive.namelist() == [item['member'] for item in group], 'handover_bundle_invalid')
            for item, info in zip(group, archive.infolist()):
                _check(cancelled, clock, deadline)
                require(info.file_size == item['bytes'] and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    and not info.flag_bits & 1 and stat.S_IMODE(info.external_attr >> 16) == item['mode']
                    and stat.S_ISREG(info.external_attr >> 16), 'handover_bundle_invalid')
                size = 0; hasher = hashlib.sha256()
                with archive.open(info) as entry:
                    while True:
                        _check(cancelled, clock, deadline)
                        raw = entry.read(min(CHUNK, item['bytes']+1-size))
                        if not raw:
                            break
                        size += len(raw); hasher.update(raw)
                        reporter.emit(verified+size, expected_bytes)
                        require(size <= item['bytes'], 'handover_bundle_invalid')
                require(size == item['bytes'] and hasher.hexdigest() == item['sha256'], 'handover_bundle_invalid')
                verified += size
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError):
        raise ProbeError('handover_bundle_invalid') from None
    return _file_digest(path, sync=True, cancelled=cancelled, clock=clock, deadline=deadline, notice=notice)


def _journal(directory, current, phase, count, proof=None, intent=False, error=None):
    value = dict(schema='necroprobe-handover-journal-v1', operation_id=current['operation_id'],
        inventory_sha256=current.get('inventory_sha256'), phase=phase, volume_count=count,
        retire_intent=intent, proof=proof, last_error=error)
    save_atomic(directory/'journal.json', cycle.canonical(value))


def write_bundle(client, directory, current, *, cancelled=lambda: False, clock=time.monotonic_ns,
        sleep=time.sleep, notice=lambda text: None, read_lease=None):
    read_lease = read_lease or _ReadLease(client, current, cancelled=cancelled,
        clock=clock, sleep=sleep, notice=notice)
    compressed = getattr(client, 'compressed_handover', False) is True
    if compressed:
        read_lease = _CompressedReadLease(client, current, cancelled=cancelled,
            clock=clock, sleep=sleep, notice=notice, ready_at=read_lease.ready_at)
    compression_level = 1 if compressed else 6
    directory = ensure_directory(directory, private_root=Path(directory).parent); operation = current['operation_id']
    validate_catalog(directory/'inventory.ndjson', operation, current)
    receipts = []; first = received = 0
    reporter = _ByteProgress(notice, clock, '控え受信')
    for number, group in enumerate(_groups(directory/'inventory.ndjson')):
        require(not cancelled(), 'handover_cancelled')
        name = 'volume-'+format(number, '06d')+'.zip'; final = directory/name
        if final.exists() or final.is_symlink():
            size, sha = _verify_volume(final, group, cancelled=cancelled, clock=clock, notice=notice)
        else:
            temporary = directory/(name+'.building-'+uuid.uuid4().hex)
            descriptor = os.open(str(temporary), os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            deadline = clock()+300_000_000_000
            try:
                with os.fdopen(descriptor, 'w+b') as target:
                    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED,
                            compresslevel=compression_level, allowZip64=True) as archive:
                        for item in group:
                            _check(cancelled, clock, deadline)
                            info = zipfile.ZipInfo(item['member'], date_time=(1980, 1, 1, 0, 0, 0))
                            info.create_system = 3; info.compress_type = zipfile.ZIP_DEFLATED
                            info.external_attr = (stat.S_IFREG | item['mode']) << 16; info._compresslevel = compression_level
                            offset = 0; hasher = hashlib.sha256()
                            with archive.open(info, 'w') as member:
                                while offset < item['bytes']:
                                    _check(cancelled, clock, deadline)
                                    if read_lease.before_range():
                                        deadline = clock()+300_000_000_000
                                    params = dict(run_id=operation, mode=MODE,
                                        action='compressed_chunk' if compressed else 'chunk',
                                        inventory_sha256=current['inventory_sha256'], source_id=item['source_id'],
                                        artifact_id=item['artifact_id'], offset=offset)
                                    sent_at = clock()
                                    value = cycle._call(client, cycle.IRREGULAR_PROTOCOL.query, params)
                                    if compressed:
                                        pieces, remaining = artifact_compressed_chunk(value,
                                            operation, current['inventory_sha256'], item, offset)
                                    else:
                                        pieces = (artifact_chunk(value, operation, current['inventory_sha256'], item, offset),)
                                    for raw in pieces:
                                        _check(cancelled, clock, deadline)
                                        member.write(raw); hasher.update(raw); offset += len(raw)
                                    if compressed:
                                        read_lease.record_read(sent_at, remaining)
                                    deadline = clock()+300_000_000_000
                                    reporter.emit(received+offset, current['byte_count'])
                            require(hasher.hexdigest() == item['sha256'], 'handover_chunk_invalid')
                            received += offset
                            deadline = clock()+300_000_000_000
                    target.flush(); _fsync(target.fileno())
                size, sha = _verify_volume(temporary, group, cancelled=cancelled, clock=clock, notice=notice)
                require(not final.exists() and not final.is_symlink(), 'handover_local_invalid')
                os.rename(temporary, final); _sync_directory(directory)
            finally:
                if temporary.exists():
                    temporary.unlink()
        receipts.append(dict(name=name, bytes=size, sha256=sha, first_file=first,
            member_count=len(group), source_bytes=sum(item['bytes'] for item in group)))
        received = sum(row['source_bytes'] for row in receipts)
        first += len(group)
        _journal(directory, current, 'transfer', len(receipts))
        notice('控え保存: '+str(first)+' / '+str(current['file_count']))
    index = dict(schema='necroprobe-originals-bundle-v1', operation_id=operation,
        inventory_sha256=current['inventory_sha256'], inventory_bytes=current['inventory_bytes'],
        source_count=current['source_count'], file_count=current['file_count'], byte_count=current['byte_count'], volumes=receipts)
    save_atomic(directory/'bundle-index.json', cycle.canonical(index))
    proof = verify_bundle(directory, current, cancelled=cancelled, clock=clock, notice=notice)
    _journal(directory, current, 'verified', len(receipts), proof)
    reporter.emit(current['byte_count'], current['byte_count'], force=True)
    return index


def verify_bundle(directory, current, *, cancelled=lambda: False, clock=time.monotonic_ns, notice=lambda text: None):
    directory = ensure_directory(directory, private_root=Path(directory).parent)
    validate_catalog(directory/'inventory.ndjson', current['operation_id'], current)
    try:
        raw = _read(directory/'bundle-index.json', 2*MIB); index = json_object(raw, 2*MIB)
        require(set(index) == {'schema', 'operation_id', 'inventory_sha256', 'inventory_bytes', 'source_count',
            'file_count', 'byte_count', 'volumes'} and index['schema'] == 'necroprobe-originals-bundle-v1'
            and index['operation_id'] == current['operation_id'] and raw == cycle.canonical(index)
            and all(index[key] == current[key] for key in ('inventory_sha256', 'inventory_bytes', 'source_count', 'file_count', 'byte_count'))
            and all(type(index[key]) is int for key in ('inventory_bytes', 'source_count', 'file_count', 'byte_count'))
            and type(index['volumes']) is list and len(index['volumes']) <= MAX_FILES, 'handover_bundle_invalid')
        count = total = seen_volumes = 0
        for number, group in enumerate(_groups(directory/'inventory.ndjson')):
            require(number < len(index['volumes']), 'handover_bundle_invalid')
            row = index['volumes'][number]; name = 'volume-'+format(number, '06d')+'.zip'
            require(type(row) is dict and set(row) == {'name', 'bytes', 'sha256', 'first_file', 'member_count', 'source_bytes'}
                and row['name'] == name and type(row['first_file']) is int and row['first_file'] == count
                and type(row['member_count']) is int and row['member_count'] == len(group)
                and type(row['source_bytes']) is int and row['source_bytes'] == sum(item['bytes'] for item in group), 'handover_bundle_invalid')
            size, sha = _verify_volume(directory/name, group, cancelled=cancelled, clock=clock, notice=notice)
            require(type(row['bytes']) is int and row['bytes'] == size and row['sha256'] == sha, 'handover_bundle_invalid')
            count += len(group); total += size; seen_volumes += 1
        require(count == current['file_count'] and (not index['volumes'] or count > 0)
            and seen_volumes == len(index['volumes']), 'handover_bundle_invalid')
        proof = dict(schema='ngg2-full-handover-proof-v1', inventory_sha256=current['inventory_sha256'],
            bundle_index_sha256=digest(raw), bundle_bytes=total, volume_count=len(index['volumes']),
            source_count=current['source_count'], file_count=count, byte_count=current['byte_count'], verification='sha256-crc-fsync-v1')
        require(_proof(proof, current), 'handover_bundle_invalid')
        _sync_directory(directory)
        return proof
    except (OSError, ValueError, zipfile.BadZipFile):
        raise ProbeError('handover_bundle_invalid') from None


def _load_journal(directory, operation):
    value = json_object(_read(directory/'journal.json', 64*1024), 64*1024)
    require(set(value) == JOURNAL_KEYS and value['schema'] == 'necroprobe-handover-journal-v1'
        and value['operation_id'] == operation and value['phase'] in
        ('preview', 'transfer', 'verified', 'retire_unknown', 'completed', 'closed', 'blocked', 'failed')
        and type(value['retire_intent']) is bool and integer(value['volume_count'], MAX_FILES)
        and (value['inventory_sha256'] is None or cycle.digest(value['inventory_sha256']))
        and (value['last_error'] is None or type(value['last_error']) is str
            and re.fullmatch('[a-z_0-9]{1,64}', value['last_error']) is not None)
        and (value['proof'] is None or _proof(value['proof'])), 'handover_journal_invalid')
    if value['proof'] is not None:
        require(value['inventory_sha256'] == value['proof']['inventory_sha256']
            and value['volume_count'] == value['proof']['volume_count'], 'handover_journal_invalid')
    if value['phase'] in ('completed', 'closed', 'retire_unknown'):
        require(value['retire_intent'] is True and value['proof'] is not None, 'handover_journal_invalid')
    if value['phase'] == 'closed':
        require(value['last_error'] == 'not_accepted', 'handover_journal_invalid')
    if value['retire_intent']:
        require(value['proof'] is not None and value['inventory_sha256'] == value['proof']['inventory_sha256']
            and value['phase'] in ('retire_unknown', 'completed', 'closed'), 'handover_journal_invalid')
    return value


def _request(client, operation, action, **extra):
    return cycle._call(client, cycle.IRREGULAR_PROTOCOL.query,
        dict(run_id=operation, mode=MODE, action=action, **extra))


def _poll(client, operation, value, *, cancelled, clock, sleep, notice=lambda text: None, proof=None):
    deadline = clock()+300_000_000_000
    current = read_status(value, operation)
    began = clock(); last_notice = began-5_000_000_000; last_phase = None
    while current['state'] in ('queued', 'retiring'):
        if current['restart_required']:
            return current
        now = clock()
        if current['phase'] != last_phase or now-last_notice >= 5_000_000_000:
            label = {'preview': '原本確認', 'transfer': '控え保存', 'verify': '再照合',
                'commit': '整理準備', 'reclaim': '重複整理', 'done': '完了', 'none': '待機'}[current['phase']]
            notice(label+'中: '+str((now-began)//1_000_000_000)+'秒')
            last_notice = now; last_phase = current['phase']
        _check(cancelled, clock, deadline)
        sleep(.25)
        _check(cancelled, clock, deadline)
        extra = {} if proof is None else dict(proof=proof)
        current = read_status(_request(client, operation, 'status', **extra), operation)
        _check(cancelled, clock, deadline)
    return current


def _refresh_ready(client, current, *, cancelled, clock, sleep, notice=lambda text: None):
    fresh = _poll(client, current['operation_id'], _request(client, current['operation_id'], 'preview'),
        cancelled=cancelled, clock=clock, sleep=sleep, notice=notice)
    require(not fresh['restart_required'], 'handover_restart_required')
    require(fresh['state'] == 'ready',
        'handover_catalog_changed' if fresh['reason'] == 'changed' else 'handover_revalidation_failed')
    require(all(fresh[key] == current[key] for key in ('inventory_sha256', 'inventory_bytes',
        'cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count')), 'handover_catalog_changed')
    return fresh


class _ReadLease:
    def __init__(self, client, current, *, cancelled, clock, sleep, notice, ready_at=None):
        self.client = client; self.current = dict(current); self.cancelled = cancelled
        self.clock = clock; self.sleep = sleep; self.notice = notice
        self.ready_at = clock() if ready_at is None else ready_at

    def before_range(self):
        # Successful replayed ranges may sit below native highwater and do not
        # renew its idle lease. Only an explicitly revalidated READY is a safe
        # shared anchor; native expires_at_ns uses a different machine clock.
        if self.clock()-self.ready_at < 200_000_000_000:
            return False
        _refresh_ready(self.client, self.current, cancelled=self.cancelled,
            clock=self.clock, sleep=self.sleep, notice=self.notice)
        self.ready_at = self.clock()
        return True


class _CompressedReadLease(_ReadLease):
    """Use native remaining duration without comparing different clocks."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Before the first measured reply retain the old100-second margin
        # after freshREADY, including time spent checking completed volumes.
        self.safe_until = self.ready_at+200_000_000_000

    def before_range(self):
        if self.clock()+9_000_000_000 < self.safe_until:
            return False
        _refresh_ready(self.client, self.current, cancelled=self.cancelled,
            clock=self.clock, sleep=self.sleep, notice=self.notice)
        self.ready_at = self.clock()
        self.safe_until = self.ready_at+200_000_000_000
        return True

    def record_read(self, sent_at, remaining):
        require(integer(sent_at, 2**63-1) and integer(remaining, MAX_LEASE_NS),
            'handover_compressed_chunk_invalid')
        # Native samples remaining only after successful advance/save.
        # Anchoring at requestSEND is conservative even with slow replies.
        self.safe_until = sent_at+remaining


def _download_catalog(client, directory, current, *, cancelled, clock, read_lease):
    path = directory/'inventory.ndjson'
    if path.exists() or path.is_symlink():
        validate_catalog(path, current['operation_id'], current)
        return None
    temporary = directory/('inventory.building-'+uuid.uuid4().hex)
    fd = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    deadline = clock()+300_000_000_000; offset = 0; hasher = hashlib.sha256(); activity = clock()
    try:
        with os.fdopen(fd, 'wb') as target:
            while offset < current['inventory_bytes']:
                _check(cancelled, clock, deadline)
                if read_lease.before_range():
                    deadline = clock()+300_000_000_000
                value = _request(client, current['operation_id'], 'inventory',
                    inventory_sha256=current['inventory_sha256'], offset=offset)
                raw = inventory_page(value, current['operation_id'], current['inventory_sha256'], offset, current['inventory_bytes'])
                target.write(raw); hasher.update(raw); offset += len(raw)
                # This host IO deadline is independent of the native lease:
                # a replayed page succeeds without advancing native highwater.
                activity = clock(); deadline = activity+300_000_000_000
            target.flush(); _fsync(target.fileno())
        require(hasher.hexdigest() == current['inventory_sha256'], 'handover_catalog_invalid')
        validate_catalog(temporary, current['operation_id'], current)
        require(not path.exists() and not path.is_symlink(), 'handover_local_invalid')
        os.rename(temporary, path); _sync_directory(directory)
        return activity
    finally:
        if temporary.exists():
            temporary.unlink()


def _new_operation(base):
    operation = uuid.uuid4().hex; directory = base/operation
    require(not directory.exists() and not directory.is_symlink(), 'handover_operation_conflict')
    ensure_directory(directory, private_root=base)
    _journal(directory, dict(operation_id=operation, inventory_sha256=None), 'preview', 0)
    save_atomic(base/'active-operation.json', cycle.canonical(dict(
        schema='necroprobe-handover-selector-v1', operation_id=operation)))
    return operation, directory, _load_journal(directory, operation)


def _resume_custody(directory, operation, journal, *, cancelled, clock, notice):
    # Recover the original binding from the exact saved catalog, independently
    # of any new server reply. Every unfinished volume must pass again before
    # a proof-bearing UNKNOWN resolver request can leave this host.
    header = next(_catalog_rows(directory/'inventory.ndjson'), (None, {}))[1]
    keys = ('cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count')
    require(all(key in header for key in keys), 'handover_bundle_invalid')
    with _open_file(directory/'inventory.ndjson', MAX_CATALOG) as source:
        length = os.fstat(source.fileno()).st_size
    current = dict(operation_id=operation, inventory_sha256=journal['inventory_sha256'],
        inventory_bytes=length, pending_count=0, **{key: header[key] for key in keys})
    proof = verify_bundle(directory, current, cancelled=cancelled, clock=clock, notice=notice)
    require(proof == journal['proof'], 'handover_receipt_changed')
    return current, proof


def _custody_witness(directory, proof):
    # Full CRC/SHA verification happens before the potentially long native
    # revalidation. These short identity checks bind that verified custody
    # across the wait without spending the renewed TTL on another full read.
    def attributes(path, maximum):
        with _open_file(path, maximum) as source:
            opened = os.fstat(source.fileno()); located = path.lstat()
            fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
            value = tuple(getattr(opened, key) for key in fields)
            require(value == tuple(getattr(located, key) for key in fields), 'handover_custody_changed')
            return value
    try:
        require(not directory.is_symlink() and stat.S_ISDIR(directory.lstat().st_mode), 'handover_custody_changed')
        raw = _read(directory/'bundle-index.json', 2*MIB)
        require(digest(raw) == proof['bundle_index_sha256'], 'handover_custody_changed')
        index = json_object(raw, 2*MIB)
        require(type(index.get('volumes')) is list and len(index['volumes']) == proof['volume_count'],
            'handover_custody_changed')
        return (attributes(directory/'inventory.ndjson', MAX_CATALOG),
            attributes(directory/'bundle-index.json', 2*MIB), tuple(attributes(
                directory/('volume-'+format(number, '06d')+'.zip'), MAX_VOLUME_BYTES+MAX_MEMBERS*4096)
                for number in range(proof['volume_count'])))
    except (ProbeError, OSError, ValueError):
        raise ProbeError('handover_custody_changed') from None


def _partial_limit(name):
    if re.fullmatch(r'inventory\.building-[0-9a-f]{32}', name):
        return MAX_CATALOG
    match = re.fullmatch(r'volume-([0-9]{6})\.zip\.building-[0-9a-f]{32}', name)
    if match is not None and int(match.group(1)) < MAX_FILES:
        return MAX_VOLUME_BYTES+MAX_MEMBERS*4096
    if re.fullmatch(r'\.bundle-index\.json\.tmp-[0-9a-f]{32}', name):
        return 2*MIB
    if re.fullmatch(r'\.journal\.json\.tmp-[0-9a-f]{32}', name):
        return 64*1024
    return None


def _prune_partials(directory, current, *, cancelled, clock):
    # The fresh native READY proves the original bytes still exist. Cleanup is
    # limited to uncommitted scratch in this one verified private operation;
    # UNKNOWN intent and every completed file remain outside this path.
    operation = current['operation_id']; journal = _load_journal(directory, operation)
    require(directory.name == operation and cycle.identifier(operation) and current['state'] == 'ready'
        and journal['retire_intent'] is False and journal['inventory_sha256'] == current['inventory_sha256'],
        'handover_journal_invalid')
    folder = os.open(str(directory), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    deadline = clock()+300_000_000_000; removed = False
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    def identity(value):
        return tuple(getattr(value, key) for key in fields)
    try:
        opened = os.fstat(folder); located = directory.lstat()
        require((opened.st_dev, opened.st_ino) == (located.st_dev, located.st_ino)
            and stat.S_ISDIR(opened.st_mode) and opened.st_uid == os.getuid()
            and stat.S_IMODE(opened.st_mode) == 0o700, 'handover_private_directory_invalid')
        with os.scandir(folder) as entries:
            for entry in entries:
                _check(cancelled, clock, deadline)
                maximum = _partial_limit(entry.name)
                if maximum is None:
                    continue
                try:
                    value = os.stat(entry.name, dir_fd=folder, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if not (stat.S_ISREG(value.st_mode) and value.st_uid == os.getuid() and value.st_nlink == 1
                        and stat.S_IMODE(value.st_mode) == 0o600 and 0 <= value.st_size <= maximum):
                    continue
                descriptor = os.open(entry.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=folder)
                try:
                    if identity(os.fstat(descriptor)) != identity(value):
                        continue
                    if identity(os.stat(entry.name, dir_fd=folder, follow_symlinks=False)) != identity(value):
                        continue
                    os.unlink(entry.name, dir_fd=folder); removed = True
                finally:
                    os.close(descriptor)
                _check(cancelled, clock, deadline)
    finally:
        try:
            if removed:
                _fsync(folder)
        finally:
            os.close(folder)


def run(client, base, *, reclaim=False, cancelled=lambda: False, clock=time.monotonic_ns,
        sleep=time.sleep, notice=lambda text: None):
    require(type(reclaim) is bool, 'handover_mode_invalid')
    require(not cancelled(), 'handover_cancelled')
    client.check_schema()
    base = ensure_directory(base)
    with cycle.device_lock():
        selector = base/'active-operation.json'
        if selector.exists() or selector.is_symlink():
            selected = json_object(_read(selector, 4096), 4096)
            require(set(selected) == {'schema', 'operation_id'} and selected['schema'] == 'necroprobe-handover-selector-v1'
                and cycle.identifier(selected['operation_id']), 'handover_journal_invalid')
            operation = selected['operation_id']; directory = ensure_directory(base/operation, private_root=base)
            journal = _load_journal(directory, operation)
            if journal['phase'] in ('completed', 'closed'):
                operation, directory, journal = _new_operation(base)
        else:
            operation, directory, journal = _new_operation(base)
        require(not cancelled(), 'handover_cancelled')
        if journal['retire_intent']:
            original, proof = _resume_custody(directory, operation, journal,
                cancelled=cancelled, clock=clock, notice=notice)
            current = _poll(client, operation, _request(client, operation, 'status', proof=proof),
                cancelled=cancelled, clock=clock, sleep=sleep, notice=notice, proof=proof)
            if current['restart_required']:
                return current
            require(all(current[key] == original[key] for key in ('inventory_sha256', 'inventory_bytes',
                'cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count', 'pending_count')),
                'handover_receipt_changed')
            if current['state'] == 'completed':
                require(all(current[key] == proof[key] for key in
                    ('inventory_sha256', 'bundle_index_sha256', 'bundle_bytes', 'volume_count', 'source_count', 'file_count', 'byte_count')),
                    'handover_receipt_changed')
                _journal(directory, current, 'completed', proof['volume_count'], proof, True)
            elif current['reason'] == 'not_accepted':
                _journal(directory, current, 'closed', proof['volume_count'], proof, True, 'not_accepted')
            else:
                raise ProbeError('handover_retire_unconfirmed')
            return current
        if reclaim and isinstance(client, HandoverClient):
            require(client.compressed_handover is True, 'handover_compression_update_required')
        current = _poll(client, operation, _request(client, operation, 'preview'),
            cancelled=cancelled, clock=clock, sleep=sleep, notice=notice)
        ready_at = clock()
        if current['state'] != 'ready' or current['restart_required']:
            return current
        if not reclaim:
            return current
        read_lease = _ReadLease(client, current, cancelled=cancelled, clock=clock,
            sleep=sleep, notice=notice, ready_at=ready_at)
        if journal['inventory_sha256'] is not None:
            require(journal['inventory_sha256'] == current['inventory_sha256'], 'handover_catalog_changed')
            _prune_partials(directory, current, cancelled=cancelled, clock=clock)
        _journal(directory, current, 'transfer', journal['volume_count'])
        _download_catalog(client, directory, current, cancelled=cancelled, clock=clock, read_lease=read_lease)
        index = write_bundle(client, directory, current, cancelled=cancelled, clock=clock, sleep=sleep,
            notice=notice, read_lease=read_lease)
        custody = _custody_witness(directory, dict(bundle_index_sha256=digest(cycle.canonical(index)),
            volume_count=len(index['volumes'])))
        proof = verify_bundle(directory, current, cancelled=cancelled, clock=clock, notice=notice)
        require(_custody_witness(directory, proof) == custody, 'handover_custody_changed')
        _journal(directory, current, 'verified', proof['volume_count'], proof)
        # Long host verification does not renew native TTL. A read-only full
        # revalidation of this same operation is explicit and cannot replace
        # its original inventory binding.
        fresh = _poll(client, operation, _request(client, operation, 'preview'),
            cancelled=cancelled, clock=clock, sleep=sleep, notice=notice)
        if fresh['state'] != 'ready' or fresh['restart_required']:
            return fresh
        require(all(fresh[key] == current[key] for key in ('inventory_sha256', 'inventory_bytes',
            'cycles_count', 'recovery_count', 'source_count', 'file_count', 'byte_count')), 'handover_catalog_changed')
        require(_custody_witness(directory, proof) == custody, 'handover_custody_changed')
        require(not cancelled(), 'handover_cancelled')
        _journal(directory, current, 'retire_unknown', proof['volume_count'], proof, True)
        require(not cancelled(), 'handover_cancelled')
        # A timeout, malformed response, or disconnect after this durable point
        # leaves the same operation status-only on every later invocation.
        completed = _poll(client, operation, _request(client, operation, 'retire', proof=proof),
            cancelled=cancelled, clock=clock, sleep=sleep, notice=notice)
        if completed['state'] == 'completed':
            require(all(completed[key] == proof[key] for key in ('inventory_sha256', 'bundle_index_sha256',
                'bundle_bytes', 'volume_count', 'source_count', 'file_count', 'byte_count')), 'handover_receipt_changed')
            _journal(directory, completed, 'completed', proof['volume_count'], proof, True)
        elif not completed['restart_required']:
            raise ProbeError('handover_retire_unconfirmed')
        return completed


def main(argv=None):
    parser = argparse.ArgumentParser(description='原本の控えを照合して保存します。既定は確認だけです。')
    parser.add_argument('--handover-and-reclaim', action='store_true')
    parser.add_argument('--python-crypto', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    if args.check:
        print('native-storage-handover-v1 / '+cycle.API_VERSION)
        return 0
    stopped = [False]
    def stop(_signal, _frame):
        stopped[0] = True
    previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        print('原本を確認します。', flush=True)
        print('全ての控えの照合後に重複分を整理します。' if args.handover_and_reclaim
            else '今回は確認だけ行います。', flush=True)
        key, token = load_pairing(Path.home()/'.loopctrl'/'token.json')
        with OwnedRpcTimer() as timer:
            client = HandoverClient(HttpTransport(), key, token, timeout=8,
                crypto=Crypto(native=not args.python_crypto), deadline_owner=timer)
            current = run(client, Path.home()/'.necroprobe'/'storage-handover',
                reclaim=args.handover_and_reclaim, cancelled=lambda: stopped[0], notice=lambda text: print(text, flush=True))
        if current['restart_required']:
            print('LoopCtrlを完全終了し、再起動してください。')
            print('再起動後に管理付きコマンドを実行してください。')
            return 4
        if current['reason'] == 'unpublished':
            print('未回収の原本があります。先に通常の回収を行います。')
            return 3
        if current['reason'] == 'not_accepted':
            print('整理要求は未受理と確認しました。控えを保持します。')
            print('通常試験は開始しません。次回の管理付きコマンドで再確認します。')
            return 2
        if current['state'] == 'completed':
            print('全原本の控えを照合し、重複分を整理しました。')
            return 0
        if current['state'] == 'ready':
            print('原本: '+str(current['source_count'])+'件 / '+str(current['byte_count'])+' bytes')
            if not args.handover_and_reclaim:
                print('確認だけで終了しました。原本は変更していません。')
            if args.handover_and_reclaim:
                print('整理は未完了です。同じ要求の結果を次回確認します。')
                return 2
            return 0
        print('整理は未完了: '+current['reason'])
        return 2
    except (ProbeError, OSError, ValueError, zipfile.BadZipFile) as error:
        code = error.code if isinstance(error, ProbeError) else 'handover_local_storage_failed'
        code = code if type(code) is str and re.fullmatch('[a-z_0-9]{1,64}', code) else 'handover_failed'
        if code == 'handover_restart_required':
            print('LoopCtrlを完全終了し、再起動してください。')
            print('再起動後に管理付きコマンドを実行してください。')
            return 4
        print('原本と控えを保持しています。')
        print('引渡し未完了: '+code)
        if code == 'handover_compression_update_required':
            print('圧縮転送に対応するLoopCtrlへ上書き更新し、完全終了して再起動してください。')
        if code == 'handover_retire_unconfirmed':
            print('次回も同じ整理要求の結果だけを確認します。')
        return 130 if stopped[0] else 2
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == '__main__':
    raise SystemExit(main())
