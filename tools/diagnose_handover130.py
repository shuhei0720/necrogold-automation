"""Read-only iSH timing diagnostic; never starts or retires a handover."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import importlib
import os
from pathlib import Path
import re
import stat
import statistics
import sys
import time
import zipfile
import zlib

sys.dont_write_bytecode = True
HELPER_SHA = '0d1f1f8a5f221969911182f43edcdea0f138359a87f72326bf5b25437801ab52'
STAGES = ('request_crypto', 'http', 'response_json', 'response_auth', 'response_crypto', 'result_json', 'complete')
TIMES = ('request_start_ns', 'http_start_ns', 'http_end_ns', 'decrypt_start_ns', 'decrypt_end_ns', 'response_end_ns')


def emit(text):
    print('DIAG130 '+text, flush=True)


def load_subject(source):
    source = source.resolve(strict=True)
    helper = source/'necroprobe'/'evidence_handover.py'
    if helper.is_symlink() or hashlib.sha256(helper.read_bytes()).hexdigest() != HELPER_SHA:
        raise ValueError('source_invalid')
    sys.path.insert(0, str(source))
    subject = importlib.import_module('necroprobe.evidence_handover')
    if Path(subject.__file__).resolve() != helper:
        raise ValueError('source_invalid')
    return subject


@contextmanager
def read_lock(subject, home):
    """Use only the existing lock; do not mkdir, create, chmod or truncate."""
    info = (home/'.necroprobe').lstat()
    subject.require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
        and info.st_mode & 0o077 == 0, 'diagnostic_directory_invalid')
    path = home/'.necroprobe'/'restart.lock'
    descriptor = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(descriptor)
        subject.require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and info.st_nlink == 1, 'diagnostic_lock_invalid')
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise subject.ProbeError('already_running') from None
        yield
    finally:
        os.close(descriptor)


def readonly_client_type(subject):
    class ReadOnlyClient(subject.HandoverClient):
        def _validate(self, method, params):
            super()._validate(method, params)
            preview = params['action'] == 'preview' and getattr(self, '_diagnostic_preview_once', False) is True
            if preview:
                self._diagnostic_preview_once = False
            subject.require((params['action'] in ('status', 'chunk') or preview) and 'proof' not in params
                and (params['action'] != 'chunk' or params['offset'] == 0), 'method_not_allowed')
    return ReadOnlyClient


def local_context(subject, home):
    base = home/'.necroprobe'/'storage-handover'
    info = base.lstat()
    subject.require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
        and info.st_mode & 0o077 == 0, 'diagnostic_directory_invalid')
    selector = subject.json_object(subject._read(base/'active-operation.json', 4096), 4096)
    subject.require(set(selector) == {'schema', 'operation_id'}
        and selector['schema'] == 'necroprobe-handover-selector-v1'
        and subject.cycle.identifier(selector['operation_id']), 'diagnostic_selector_invalid')
    operation = selector['operation_id']; directory = base/operation
    info = directory.lstat()
    subject.require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
        and info.st_mode & 0o077 == 0, 'diagnostic_directory_invalid')
    journal = subject._load_journal(directory, operation)
    subject.require(not journal['retire_intent'] and journal['volume_count'] >= 1
        and journal['phase'] not in ('completed', 'closed', 'retire_unknown'), 'diagnostic_no_completed_volume')
    with subject._open_file(directory/'volume-000000.zip', subject.MAX_VOLUME_BYTES+subject.MAX_MEMBERS*4096):
        pass
    return operation, directory, journal


def local_sample(subject, directory, operation, current, journal, timer):
    catalog = directory/'inventory.ndjson'
    subject.require(journal['inventory_sha256'] == current['inventory_sha256'], 'diagnostic_inventory_changed')
    subject.validate_catalog(catalog, operation, current)
    group = next(subject._groups(catalog), [])
    item = next((item for item in group if item['artifact_kind'] == 'raw' and item['bytes'] >= subject.CHUNK), None)
    subject.require(item is not None, 'diagnostic_no_raw_sample')
    with subject._open_file(directory/'volume-000000.zip', subject.MAX_VOLUME_BYTES+subject.MAX_MEMBERS*4096) as source:
        with zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            subject.require(archive.namelist() == [row['member'] for row in group], 'handover_bundle_invalid')
            for row, info in zip(group, infos):
                subject.require(info.file_size == row['bytes'] and info.compress_type in (0, 8)
                    and not info.flag_bits & 1 and stat.S_ISREG(info.external_attr >> 16)
                    and stat.S_IMODE(info.external_attr >> 16) == row['mode'], 'handover_bundle_invalid')
            for kind in ('raw', 'png', 'metadata', 'uncommitted'):
                matching = [info for row, info in zip(group, infos) if row['artifact_kind'] == kind]
                emit('zip kind=%s raw_bytes=%d compressed_bytes=%d' %
                    (kind, sum(info.file_size for info in matching), sum(info.compress_size for info in matching)))
            with timer.deadline(8):
                start = time.monotonic_ns(); raw = archive.read(item['member'])
                subject.require(len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256'],
                    'handover_bundle_invalid')
                emit('zip_read_verify bytes=%d ms=%.3f' % (len(raw), (time.monotonic_ns()-start)/1e6))
    return item, raw[:subject.CHUNK]


def print_timings(subject, number, timings):
    points = [timings.get(key) for key in TIMES]
    subject.require(all(type(value) is int and 0 <= value < 2**63 for value in points)
        and points == sorted(points), 'diagnostic_timings_invalid')
    deltas = [(points[index+1]-points[index])/1e6 for index in range(5)]
    emit(('read=%d request_crypto_ms=%.3f http_ms=%.3f response_auth_ms=%.3f '
        'local_decrypt_ms=%.3f response_parse_ms=%.3f total_ms=%.3f') %
        tuple([number]+deltas+[(points[-1]-points[0])/1e6]))
    return deltas+[(points[-1]-points[0])/1e6]


def refresh_once(subject, client, current):
    subject.require(not getattr(client, '_diagnostic_refresh_used', False), 'diagnostic_refresh_limit')
    client._diagnostic_refresh_used = True
    emit('fresh=once')
    def notice(text):
        match = re.fullmatch('[^:]{1,8}中: ([0-9]{1,4})秒', text)
        if match:
            emit('fresh_wait seconds='+match.group(1))
    client._diagnostic_preview_once = True
    try:
        subject._refresh_ready(client, current, cancelled=lambda: False,
            clock=time.monotonic_ns, sleep=time.sleep, notice=notice)
    finally:
        client._diagnostic_preview_once = False


def first_read(subject, client, params, current):
    """Only an authenticated, well-formed expired-read error permits one refresh."""
    try:
        return client.call(subject.cycle.IRREGULAR_PROTOCOL.query, params), 0
    except subject.ProbeError as error:
        if not (isinstance(error, subject.cycle.RemoteRpcError) and error.rpc_code == -32096
                and error.error_shape_valid is True):
            raise
    refresh_once(subject, client, current)
    return client.call(subject.cycle.IRREGULAR_PROTOCOL.query, params), 1


def expired_snapshot(subject, current):
    fields = ('inventory_sha256', 'inventory_bytes', 'cycles_count', 'recovery_count',
        'source_count', 'file_count', 'byte_count', 'pending_count')
    return (current['state'] == 'blocked' and current['phase'] == 'transfer' and current['reason'] == 'expired'
        and not current['restart_required'] and current['pending_count'] == 0
        and all(current[key] is not None for key in fields) and current['inventory_bytes'] > 0
        and all(current[key] is None for key in ('bundle_index_sha256', 'bundle_bytes', 'volume_count'))
        and subject.integer(current['expires_at_ns'], 2**63-1))


def diagnose(subject, home):
    client = None
    try:
        with read_lock(subject, home):
            operation, directory, journal = local_context(subject, home)
            with subject.OwnedRpcTimer() as timer:
                crypto = subject.Crypto()
                subject.require(crypto.engine in ('python', 'native_i386'), 'diagnostic_engine_invalid')
                emit('crypto_engine='+crypto.engine)
                for number in range(1, 4):
                    with timer.deadline(8):
                        start = time.monotonic_ns()
                        crypto.xor(bytes(range(32)), bytes(range(16)), bytes(128*1024))
                        emit('synthetic_prf trial=%d bytes=131072 ms=%.3f' %
                            (number, (time.monotonic_ns()-start)/1e6))
                key, token = subject.load_pairing(home/'.loopctrl'/'token.json')
                client = readonly_client_type(subject)(subject.HttpTransport(), key, token,
                    crypto=crypto, timeout=8, deadline_owner=timer)
                client.check_schema()
                params = dict(run_id=operation, mode=subject.MODE, action='status')
                current = subject.read_status(client.call(subject.cycle.IRREGULAR_PROTOCOL.query, params).result, operation)
                emit('status state=%s phase=%s reason=%s' % (current['state'], current['phase'], current['reason']))
                if current['state'] != 'ready' and not expired_snapshot(subject, current):
                    emit('stop=not_ready'); return 2
                item, expected = local_sample(subject, directory, operation, current, journal, timer)
                fresh = 0
                if current['state'] != 'ready':
                    refresh_once(subject, client, current); fresh = 1
                params.update(action='chunk', inventory_sha256=current['inventory_sha256'],
                    source_id=item['source_id'], artifact_id=item['artifact_id'], offset=0)
                metrics = []; compression = []
                for number in range(1, 4):
                    if number == 1 and not fresh:
                        reply, fresh = first_read(subject, client, params, current)
                    else:
                        reply = client.call(subject.cycle.IRREGULAR_PROTOCOL.query, params)
                    raw = subject.artifact_chunk(reply.result, operation, current['inventory_sha256'], item, 0)
                    subject.require(raw == expected, 'diagnostic_sample_mismatch')
                    metrics.append(print_timings(subject, number, reply.timings))
                for level in (6, 1):
                    with timer.deadline(8):
                        start = time.monotonic_ns(); compressor = zlib.compressobj(level, zlib.DEFLATED, -15)
                        compressed = compressor.compress(raw)+compressor.flush()
                        compression.append((len(compressed)/len(raw), (time.monotonic_ns()-start)/1e6))
                        emit('sample_deflate level=%d bytes=%d compressed_bytes=%d ratio=%.3f ms=%.3f' %
                            (level, len(raw), len(compressed), len(compressed)/len(raw), (time.monotonic_ns()-start)/1e6))
                medians = [statistics.median(values) for values in zip(*metrics)]
                emit('summary engine=%s fresh=%d bytes=65536' % (crypto.engine, fresh))
                emit('median_ms request_crypto=%.3f http=%.3f auth=%.3f' % tuple(medians[:3]))
                emit('median_ms decrypt=%.3f parse=%.3f total=%.3f' % tuple(medians[3:]))
                emit('deflate6 ratio=%.3f ms=%.3f deflate1 ratio=%.3f ms=%.3f' %
                    (compression[0]+compression[1]))
                emit('complete'); return 0
    except subject.ProbeError as error:
        code = error.code if type(error.code) is str and re.fullmatch('[a-z_0-9]{1,64}', error.code) else 'diagnostic_failed'
        failure = getattr(client, 'last_failure', None) or {}
        stage = failure.get('stage')
        emit('stop=%s stage=%s' % (code, stage if stage in STAGES else 'local'))
        return 2


def main():
    try:
        class SafeParser(argparse.ArgumentParser):
            def error(self, message):
                raise ValueError('diagnostic_arguments_invalid')
        parser = SafeParser(prog='diagnose_handover130', description=__doc__)
        parser.add_argument('--source', type=Path, required=True)
        args = parser.parse_args()
        return diagnose(load_subject(args.source), Path.home())
    except KeyboardInterrupt:
        emit('stop=interrupted'); return 2
    except Exception:
        emit('stop=diagnostic_local_invalid'); return 2


if __name__ == '__main__':
    sys.exit(main())
