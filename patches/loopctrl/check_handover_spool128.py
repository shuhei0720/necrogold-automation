#!/usr/bin/env python3
"""Actual Swift/FS handover Green cases plus an independent ZIP custody witness.

The fixture stages a small synthetic copy to let Python's independent ZipFile
reader prove its native-component inputs. Production host streaming is tested
separately; this checker does not claim that native inspected host ZIPs.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
CASES = ('expired_process_A', 'expired_process_B', 'full_pair', 'production_pair', 'full128', 'changed', 'mode_changed', 'ctime_changed',
         'wrong_owner', 'wrong_proof', 'unpublished', 'unsafe', 'quota', 'expired',
         'unsafe_hardlink', 'unsafe_entry', 'invalid_read', 'one_active',
         'expired_cleanup',
         'progress_resume', 'historical_owner', 'unreadable_token', 'unselected_A', 'unselected_B', 'unsealed_A', 'unsealed_B',
         'resolver_A', 'resolver_B', 'grave_A', 'grave_B', 'grave_C',
         'read129_changed', 'read129_mode', 'read129_ctime', 'read129_replace', 'read129_symlink',
         'read129_hardlink', 'read129_directory', 'read129_directory_symlink')
READ_PROBE_CASE = 'read129_scope'
READ_PROBE_BASELINE_SHA256 = '9be3a1c2182253257a89c2d2db31d072d7e9269e08eae4bb31a7e91c856ca159'
READ_PROBE_FAILURE = 'FAIL handover129_chunk_does_not_reread_any_sibling_original'
READ_PROBE_POSITIVE = 'EVIDENCE HANDOVER129 positive_correct_chunk_and_all_originals_unchanged'
READ_BYTES_ORIGINAL = b'''    private static func readBytes(_ descriptor: Int32, _ buffer: UnsafeMutableRawPointer, _ count: Int) -> Int {
        #if canImport(Darwin)
        return Darwin.read(descriptor, buffer, count)
        #else
        return Glibc.read(descriptor, buffer, count)
        #endif
    }
'''
READ_BYTES_OBSERVED = b'''    private static func readBytes(_ descriptor: Int32, _ buffer: UnsafeMutableRawPointer, _ count: Int) -> Int {
        #if canImport(Darwin)
        let amount = Darwin.read(descriptor, buffer, count)
        #else
        let amount = Glibc.read(descriptor, buffer, count)
        #endif
        #if NG2_HANDOVER129_READ_PROBE
        if amount > 0 { Handover129ReadProbe.observe(descriptor, amount) }
        #endif
        return amount
    }
'''
FAULTS = tuple('handover_'+name for name in (
    'after_intent_sync', 'after_tombstones_sync', 'after_authorization_sync',
    'after_cycles_rename', 'after_recovery_rename', 'before_unlink', 'after_unlink',
    'after_completion_sync'))
BLOCK = 64 * 1024
DURABILITY_FAULTS = ('handover_after_retired_mkdir_before_parent_sync',
                     'handover_after_retired_rename_before_parent_sync',
                     'handover_after_receipt_rename_before_parent_sync')


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(BLOCK), b''):
            digest.update(block)
    return digest.hexdigest()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def sync_ancestors(path):
    # This also covers ancestors first created by the Swift test collector.
    current = path.resolve()
    while True:
        sync_directory(current)
        if current.parent == current:
            break
        current = current.parent


def atomic(path, data):
    temporary = path.with_name(path.name+'.building')
    if path.exists() or temporary.exists():
        raise ValueError('fixture custody file already exists')
    with temporary.open('xb') as handle:
        os.fchmod(handle.fileno(), 0o600)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.rename(temporary, path)
    sync_ancestors(path.parent)


def read_catalog(path):
    raw = path.read_bytes()
    if not raw or raw.startswith(b'\xef\xbb\xbf') or not raw.endswith(b'\n'):
        raise ValueError('fixture catalog framing')
    header = None
    directory = None
    rows = []
    source_ids = set()
    names = set()
    byte_count = 0
    for line in raw.splitlines(keepends=True):
        if len(line) > 4096 or not line.endswith(b'\n'):
            raise ValueError('fixture catalog line bound')
        row = json.loads(line)
        kind = row.get('kind')
        if kind == 'header':
            if header is not None or rows or directory is not None:
                raise ValueError('fixture catalog header order')
            header = row
        elif kind == 'directory':
            if header is None or row['source_id'] in source_ids:
                raise ValueError('fixture catalog source identity')
            root, name = row['root'], row['directory']
            pattern = r'[0-9a-f]{32}' if root == 'NGG2Cycles' else r'[0-9a-f]{32}-[0-9a-f]{32}'
            if root not in ('NGG2Cycles', 'NGG2RecoveryExports') or re.fullmatch(pattern, name) is None:
                raise ValueError('fixture catalog source path')
            if hashlib.sha256((root+'/'+name).encode()).hexdigest() != row['source_id']:
                raise ValueError('fixture catalog source digest')
            source_ids.add(row['source_id'])
            directory = row
        elif kind == 'file':
            if directory is None or row['source_id'] != directory['source_id']:
                raise ValueError('fixture file source binding')
            name = row['name']
            if type(name) is not str or not name.isascii() or name in ('.', '..') or '/' in name or '\\' in name:
                raise ValueError('fixture file basename')
            if hashlib.sha256(name.encode()).hexdigest() != row['artifact_id']:
                raise ValueError('fixture artifact digest')
            relative = directory['root']+'/'+directory['directory']+'/'+name
            if relative in names:
                raise ValueError('fixture duplicate member')
            names.add(relative)
            row = dict(row, relative=relative)
            rows.append(row)
            byte_count += row['bytes']
        else:
            raise ValueError('fixture catalog row kind')
    if header is None or header['source_count'] != len(source_ids) or header['file_count'] != len(rows) or header['byte_count'] != byte_count:
        raise ValueError('fixture catalog totals')
    return raw, header, rows


def verify_volume(path, rows):
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != [row['relative'] for row in rows]:
            raise ValueError('fixture ZIP exact member set')
        for row in rows:
            info = archive.getinfo(row['relative'])
            if info.file_size != row['bytes'] or ((info.external_attr >> 16) & 0o7777) != row['mode']:
                raise ValueError('fixture ZIP original size/mode')
            digest = hashlib.sha256()
            count = 0
            with archive.open(info) as member:
                for block in iter(lambda: member.read(BLOCK), b''):
                    digest.update(block)
                    count += len(block)
            # Reading each member to EOF independently verifies the ZIP CRC.
            if count != row['bytes'] or digest.hexdigest() != row['sha256']:
                raise ValueError('fixture ZIP original byte digest')


def make_proof(catalog, host, proof_path):
    raw, header, rows = read_catalog(catalog)
    bundle = host/'bundle'
    bundle.mkdir(mode=0o700)
    sync_ancestors(bundle)
    groups, current, size = [], [], 0
    for row in rows:
        if current and (len(current) == 1024 or size+row['bytes'] > 64*1024*1024):
            groups.append(current); current, size = [], 0
        current.append(row); size += row['bytes']
    if current:
        groups.append(current)
    volumes = []
    for number, group in enumerate(groups, 1):
        name = 'originals-'+str(number).zfill(4)+'.zip'
        final = bundle/name
        temporary = final.with_name(final.name+'.building')
        with temporary.open('xb') as output:
            os.fchmod(output.fileno(), 0o600)
            with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
                for row in group:
                    source = host/'files'/row['relative']
                    if source.is_symlink() or stat.S_IMODE(source.stat().st_mode) != row['mode']:
                        raise ValueError('fixture host original mode')
                    if source.stat().st_size != row['bytes'] or sha(source) != row['sha256']:
                        raise ValueError('fixture host original digest')
                    info = zipfile.ZipInfo(row['relative'], date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info._compresslevel = 6
                    info.external_attr = (stat.S_IFREG | row['mode']) << 16
                    with source.open('rb') as original, archive.open(info, 'w') as member:
                        for block in iter(lambda: original.read(BLOCK), b''):
                            member.write(block)
            output.flush(); os.fsync(output.fileno())
        verify_volume(temporary, group)
        if final.exists():
            raise ValueError('fixture custody archive overwrite')
        os.rename(temporary, final)
        sync_ancestors(final.parent)
        volumes.append(dict(name=name, bytes=final.stat().st_size, sha256=sha(final), members=len(group)))
    with catalog.open('rb') as handle:
        os.fsync(handle.fileno())
    sync_ancestors(catalog.parent)
    index = dict(schema='test128-native-fixture-bundle-v1', operation_id=header['operation_id'],
        inventory_sha256=hashlib.sha256(raw).hexdigest(), inventory_bytes=len(raw),
        source_count=header['source_count'], file_count=header['file_count'], byte_count=header['byte_count'], volumes=volumes)
    index_path = bundle/'bundle-index.json'
    index_raw = canonical(index)
    atomic(index_path, index_raw)
    # Preserve the test's own durability witness before producing the ACK.
    atomic(bundle/'journal.json', canonical(dict(schema='test128-custody-witness-v1', index_sha256=hashlib.sha256(index_raw).hexdigest())))
    proof = dict(schema='ngg2-full-handover-proof-v1', inventory_sha256=hashlib.sha256(raw).hexdigest(),
        bundle_index_sha256=hashlib.sha256(index_raw).hexdigest(), bundle_bytes=sum(row['bytes'] for row in volumes),
        volume_count=len(volumes), source_count=header['source_count'], file_count=header['file_count'],
        byte_count=header['byte_count'], verification='sha256-crc-fsync-v1')
    atomic(proof_path, canonical(proof))
    verify_proof(catalog, host, proof_path)


def verify_proof(catalog, host, proof_path):
    raw, header, rows = read_catalog(catalog)
    proof = json.loads(proof_path.read_bytes())
    index_path = host/'bundle'/'bundle-index.json'
    index_raw = index_path.read_bytes()
    index = json.loads(index_raw)
    if hashlib.sha256(raw).hexdigest() != proof['inventory_sha256'] or hashlib.sha256(index_raw).hexdigest() != proof['bundle_index_sha256']:
        raise ValueError('fixture durable catalog/index digest')
    offset = 0
    for volume in index['volumes']:
        selected = rows[offset:offset+volume['members']]
        offset += volume['members']
        path = host/'bundle'/volume['name']
        if path.stat().st_size != volume['bytes'] or sha(path) != volume['sha256']:
            raise ValueError('fixture volume whole digest')
        verify_volume(path, selected)
    if offset != len(rows) or proof['source_count'] != header['source_count'] or proof['file_count'] != len(rows) or proof['byte_count'] != header['byte_count']:
        raise ValueError('fixture proof counts')
    if proof['volume_count'] != len(index['volumes']) or proof['bundle_bytes'] != sum(v['bytes'] for v in index['volumes']):
        raise ValueError('fixture proof volume sum')


def production_proof(catalog, host, proof_path, *, verify=False):
    """Actual host implementation over bytes collected by actual native chunks.

    The adapter is test-only. It reconstructs the fixed envelope from native
    staged bytes; this makes no HTTP, MAC transport, or phone claim.
    """
    sys.path.insert(0, str(HERE.parents[1]))
    from necroprobe import evidence_handover as handover
    from necroprobe import native_cycle as cycle
    catalog, host, proof_path = catalog.resolve(), host.resolve(), proof_path.resolve()
    raw, header, rows = read_catalog(catalog)
    current = json.loads((host/'native-ready.json').read_bytes())
    envelope = dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=header['operation_id'],
        profile=cycle.IRREGULAR_PROTOCOL.profile, mode='storage_handover', payload=current)
    current = handover.read_status(envelope, header['operation_id'])
    if current['inventory_sha256'] != hashlib.sha256(raw).hexdigest() or current['inventory_bytes'] != len(raw):
        raise ValueError('production fixture native status/catalog binding')
    directory = host/'production'
    if not verify:
        directory.mkdir(mode=0o700)
        sync_ancestors(directory)
        atomic(directory/'inventory.ndjson', raw)
    handover.validate_catalog(directory/'inventory.ndjson', header['operation_id'], current)
    files = {(row['source_id'], row['artifact_id']): row for row in rows}
    calls = []

    class NativeCollectedChunks:
        def call(self, method, params):
            if (method != cycle.IRREGULAR_PROTOCOL.query
                    or set(params) != {'run_id', 'mode', 'action', 'inventory_sha256', 'source_id', 'artifact_id', 'offset'}
                    or params['run_id'] != header['operation_id'] or params['mode'] != 'storage_handover'
                    or params['action'] != 'chunk' or params['inventory_sha256'] != current['inventory_sha256']):
                raise ValueError('production fixture adapter permits only bound native-collected chunks')
            row = files[(params['source_id'], params['artifact_id'])]
            offset = params['offset']
            if type(offset) is not int or offset < 0 or offset % BLOCK or offset >= row['bytes']:
                raise ValueError('production fixture native chunk offset')
            source = host/'files'/row['relative']
            descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(descriptor, 'rb') as original:
                if stat.S_IMODE(os.fstat(original.fileno()).st_mode) != row['mode']:
                    raise ValueError('production fixture native original mode')
                original.seek(offset)
                chunk = original.read(min(BLOCK, row['bytes']-offset))
            calls.append((params['source_id'], params['artifact_id'], offset))
            payload = dict(schema='ngg2-storage-artifact-chunk-v1', operation_id=header['operation_id'],
                inventory_sha256=current['inventory_sha256'], source_id=row['source_id'], artifact_id=row['artifact_id'],
                offset=offset, total_bytes=row['bytes'], sha256=row['sha256'], data_base64=base64.b64encode(chunk).decode(),
                next_offset=offset+len(chunk), eof=offset+len(chunk) == row['bytes'])
            return dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=header['operation_id'],
                profile=cycle.IRREGULAR_PROTOCOL.profile, mode='storage_handover', payload=payload)

    if not verify:
        handover.write_bundle(NativeCollectedChunks(), directory, current)
    proof = handover.verify_bundle(directory, current)
    # Independently reopen all production ZIPs and read every member to EOF,
    # checking whole SHA, CRC, original mode, and exact native path set.
    index = json.loads((directory/'bundle-index.json').read_bytes())
    first = 0
    for volume in index['volumes']:
        group = rows[first:first+volume['member_count']]
        verify_volume(directory/volume['name'], group)
        first += len(group)
    if first != len(rows):
        raise ValueError('production fixture independent complete original set')
    if verify:
        if json.loads(proof_path.read_bytes()) != proof:
            raise ValueError('production fixture proof changed')
    else:
        if not calls:
            raise ValueError('production helper did not consume native-collected chunks')
        atomic(proof_path, canonical(proof))
        atomic(host/'production-evidence.json', canonical(dict(
            schema='test128-production-host-coupling-v1', actual_native_chunks_precollected=True,
            production_parser_writer_verifier=True, chunk_calls=len(calls),
            native_catalog_sha256=hashlib.sha256(raw).hexdigest(), proof=proof,
            host_module_sha256=sha(Path(handover.__file__)), http_phone_tested=False,
            imported_repository_modules={str(Path(module.__file__).resolve().relative_to(HERE.parents[1])):
                sha(Path(module.__file__).resolve()) for module in tuple(sys.modules.values())
                if getattr(module, '__file__', None) and Path(module.__file__).resolve().is_file()
                and HERE.parents[1] in Path(module.__file__).resolve().parents})))
    print('PASS TEST128 production host parser/ZIP/CRC/SHA/mode/fsync -> exact native proof')


def read_probe_adapter(original):
    """Observe actual read(2) returns; never replace file bytes or an outcome.

    This copy is compiled only for the extra HOST probe. The existing native
    Green cases still compile the exact installed, uninstrumented production
    Spool, and production source is not edited by this adapter.
    """
    if (original.count(READ_BYTES_ORIGINAL) != 1 or READ_BYTES_OBSERVED in original
            or b'Handover129ReadProbe' in original or b'NG2_HANDOVER129_READ_PROBE' in original):
        raise ValueError('TEST129 exact source-only read observer boundary differs')
    observed = original.replace(READ_BYTES_ORIGINAL, READ_BYTES_OBSERVED)
    if observed.replace(READ_BYTES_OBSERVED, READ_BYTES_ORIGINAL) != original:
        raise ValueError('TEST129 read observer changed more than the single syscall wrapper')
    return observed


def run_read_probe(compiler, spool, executed_main, output, *, expect_red=False):
    original = spool.read_bytes()
    source_sha = hashlib.sha256(original).hexdigest()
    if expect_red and source_sha != READ_PROBE_BASELINE_SHA256:
        raise ValueError('TEST129 semantic Red requires exact shipped build3009 production Spool')
    observed = read_probe_adapter(original)
    with tempfile.TemporaryDirectory(prefix='handover129-read-probe-') as temporary:
        stage = Path(temporary).resolve()
        observed_path, main = stage/'NG2CycleSpool.read-probe.swift', stage/'main.swift'
        observed_path.write_bytes(observed); main.write_bytes(executed_main)
        executable = stage/'fixture'
        command = [compiler, '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-D', 'NG2_HANDOVER129_READ_PROBE',
                   str(observed_path), str(main), '-o', str(executable)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=300)
        (output/'handover129-read-probe-compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Compile failure is not TEST129 semantic Red or Green:\n'+result.stdout+result.stderr)
        retained = output/'read-probe-inputs'
        retained.mkdir(mode=0o700)
        actual_inputs = {str(observed_path): 'NG2CycleSpool.read-probe.swift', str(main): 'main.swift',
                         str(executable): 'fixture.host'}
        retained_sources = ((spool, 'NG2CycleSpool.production.swift'),
            (observed_path, 'NG2CycleSpool.read-probe.swift'), (main, 'main.swift'), (executable, 'fixture.host'),
            (HERE/'ngg2_handover128_fixture_helpers.swift', 'helpers.swift'),
            (HERE/'ngg2_handover128_spool_tests.swift', 'fixture.swift'),
            (Path(__file__).resolve(), 'checker.py'))
        for source, name in retained_sources:
            shutil.copy2(source, retained/name)
        manifest = dict(schema='test129-read-probe-inputs-v1', actual_command=command,
            actual_path_to_retained_name=actual_inputs,
            files={name: dict(bytes=(retained/name).stat().st_size, sha256=sha(retained/name))
                   for _, name in retained_sources})
        atomic(retained/'manifest.json', canonical(manifest))
        root = stage/'originals'
        argv = [str(executable), READ_PROBE_CASE, str(root), sys.executable, str(Path(__file__).resolve())]
        result = subprocess.run(argv, text=True, capture_output=True, timeout=900)
        (output/'handover129-read-probe.txt').write_text(result.stdout+result.stderr)
        lines = result.stdout.splitlines()
        failures = [line for line in lines if line.startswith('FAIL ')]
        positives = lines.count(READ_PROBE_POSITIVE)
        observations = [json.loads(line.split('=', 1)[1]) for line in lines
                        if line.startswith('EVIDENCE HANDOVER129 read_bytes=')]
        if expect_red:
            qualified = (result.returncode == 1 and failures == [READ_PROBE_FAILURE] and positives == 1
                and len(observations) == 1 and observations[0]['all_sibling_bytes'] > 0
                and observations[0]['selected_bytes'] >= observations[0]['expected_full_file_bytes'])
        else:
            qualified = (result.returncode == 0 and not failures and positives == 7 and len(observations) == 7
                and lines[-1:] == ['PASS TEST128 Spool '+READ_PROBE_CASE]
                and all(row['all_sibling_bytes'] == 0 and row['selected_bytes'] == row['expected_full_file_bytes']
                        for row in observations))
        receipt = dict(schema='test129-actual-read-probe-v1', case=READ_PROBE_CASE, expected_red=expect_red,
            qualified=qualified, returncode=result.returncode, failures=failures,
            positives_before_performance_assertion=positives, observations=observations,
            original_production_sha256=source_sha, observed_source_sha256=hashlib.sha256(observed).hexdigest(),
            exact_single_read_wrapper_adapter=True, adapter_original_sha256=hashlib.sha256(READ_BYTES_ORIGINAL).hexdigest(),
            adapter_observed_sha256=hashlib.sha256(READ_BYTES_OBSERVED).hexdigest(),
            compiler=subprocess.check_output([compiler, '--version'], text=True).strip(), compile_command=command,
            compiled_source_sha256={str(observed_path): sha(observed_path), str(main): sha(main)},
            retained_input_manifest='read-probe-inputs/manifest.json',
            retained_input_manifest_sha256=sha(retained/'manifest.json'),
            helper_sha256=sha(HERE/'ngg2_handover128_fixture_helpers.swift'),
            fixture_sha256=sha(HERE/'ngg2_handover128_spool_tests.swift'), checker_sha256=sha(Path(__file__).resolve()),
            production_source_unchanged=spool.read_bytes() == original, syscall_bytes_replaced=False,
            timing_threshold_used=False, phone_tested=False)
        (output/'handover129-read-probe-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')
        print(result.stdout, end='')
        if not qualified:
            raise SystemExit('Wrong TEST129 native read-volume outcome:\n'+result.stdout+result.stderr)
        return receipt


def main():
    if len(sys.argv) == 5 and sys.argv[1] in ('--make-production-proof', '--verify-production-proof'):
        production_proof(*(Path(value) for value in sys.argv[2:]), verify=sys.argv[1] == '--verify-production-proof')
        return
    if len(sys.argv) == 5 and sys.argv[1] in ('--make-proof', '--verify-proof'):
        function = make_proof if sys.argv[1] == '--make-proof' else verify_proof
        function(*(Path(value) for value in sys.argv[2:]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-latency-red', action='store_true')
    args = parser.parse_args()
    compiler = shutil.which('swiftc')
    if compiler is None:
        raise SystemExit('Actual Swift unavailable; no TEST128 native Green assertion executed')
    spool = args.upstream.resolve()/'LoopCtrlUITests'/'NG2CycleSpool.swift'
    if spool.read_bytes() != (HERE/'ngg2'/'NG2CycleSpool.swift').read_bytes():
        raise ValueError('TEST128 installed Spool differs from production source')
    helper = HERE/'ngg2_handover128_fixture_helpers.swift'
    fixture = HERE/'ngg2_handover128_spool_tests.swift'
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    if args.expect_latency_red:
        run_read_probe(compiler, spool, helper.read_bytes()+b'\n'+fixture.read_bytes(), output, expect_red=True)
        print('PASS TEST129 qualified shipped-source sibling-read assertion Red')
        return
    rows = {}
    with tempfile.TemporaryDirectory(prefix='handover128-spool-') as temporary:
        stage = Path(temporary).resolve()
        executed_main = helper.read_bytes()+b'\n'+fixture.read_bytes()
        executed_main_sha256 = hashlib.sha256(executed_main).hexdigest()
        (stage/'main.swift').write_bytes(executed_main)
        executable = stage/'fixture'
        command = [compiler, '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', str(spool), str(stage/'main.swift'), '-o', str(executable)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=300)
        (output/'compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Compile failure is not semantic Red or Green:\n'+result.stdout+result.stderr)
        compiled_source_sha256 = {str(path): sha(path) for path in (spool, stage/'main.swift')}
        if compiled_source_sha256[str(stage/'main.swift')] != executed_main_sha256:
            raise ValueError('TEST128 actual compiled main differs from exact helper/fixture join')
        grave = stage/'grave'
        def execute(case, root, fault=None, wanted=0):
            argv = [str(executable), case, str(root), sys.executable, str(Path(__file__).resolve())]
            if fault is not None:
                argv.append(fault)
            result = subprocess.run(argv, text=True, capture_output=True, timeout=900)
            label = case+('-'+fault if fault else '')
            (output/(label+'.txt')).write_text(result.stdout+result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            marker = 'PASS TEST128 Spool '+case
            crash = wanted == 87 and result.stdout.splitlines()[-1:] == ['CRASH TEST128 '+fault]
            qualified = result.returncode == wanted and not failures and (crash or (wanted == 0 and result.stdout.splitlines()[-1:] == [marker]))
            rows[label] = dict(returncode=result.returncode, failures=failures, qualified=qualified)
            if case == 'production_pair' and qualified:
                coupling = output/'production-host'
                shutil.copytree(root/'host'/'production', coupling)
                for name in ('native-ready.json', 'proof.json', 'production-evidence.json'):
                    shutil.copyfile(root/'host'/name, coupling/name)
                rows[label]['production_host'] = json.loads((coupling/'production-evidence.json').read_bytes())
                rows[label]['custody_files_sha256'] = {str(path.relative_to(coupling)): sha(path)
                    for path in sorted(coupling.rglob('*')) if path.is_file()}
            if case == 'grave_B' and qualified:
                # Preserve the actual fresh-process native graveyard before
                # grave_C intentionally corrupts its original test marker.
                bridge_root = output/'runtime-retired-root'
                if any(path.is_symlink() for path in root.rglob('*')):
                    raise ValueError('Retired native bridge contains a symlink')
                shutil.copytree(root, bridge_root)
                for path in sorted(bridge_root.rglob('*')):
                    if path.is_file():
                        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                        try:
                            os.fsync(descriptor)
                        finally:
                            os.close(descriptor)
                        sync_ancestors(path.parent)
                ids = json.loads((bridge_root/'test-identities.json').read_bytes())
                proof = json.loads((bridge_root/'host'/'proof.json').read_bytes())
                header = read_catalog(bridge_root/'host'/'catalog.ndjson')[1]
                descriptor = dict(schema='test128-retired-runtime-bridge-v1', root='runtime-retired-root',
                    physical_ids=ids['physical'], consumed_next_ids=ids['missing'],
                    operation_id=header['operation_id'], inventory_sha256=proof['inventory_sha256'],
                    bundle_index_sha256=proof['bundle_index_sha256'])
                atomic(output/'runtime-retired-bridge.json', canonical(descriptor))
                rows[label]['retired_bridge'] = descriptor
                rows[label]['retired_bridge_files_sha256'] = {str(path.relative_to(bridge_root)): sha(path)
                    for path in sorted(bridge_root.rglob('*')) if path.is_file()}
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST128 native outcome:\n'+result.stdout+result.stderr)
        for case in CASES:
            root = grave if case.startswith('grave_') else (stage/'expired-process' if case.startswith('expired_process_') else
                (stage/'unselected' if case.startswith('unselected_') else
                 (stage/'unsealed' if case.startswith('unsealed_') else
                  (stage/'resolver' if case.startswith('resolver_') else stage/case))))
            execute(case, root)
        for fault in FAULTS:
            root = stage/fault
            execute('fault_A', root, fault, wanted=87)
            execute('fault_B', root, fault)
        for fault in ('handover_during_expired_scratch_cleanup', 'handover_after_expired_scratch_cleanup'):
            cleanup = stage/fault
            execute('cleanup_A', cleanup, fault, wanted=87)
            execute('cleanup_B', cleanup, fault)
        claim = stage/'active-claim-cut'
        execute('claim_A', claim, 'handover_after_active_claim_sync', wanted=87)
        execute('cleanup_B', claim, 'handover_after_active_claim_sync')
        orphan = stage/'queued-before-active-cut'
        execute('orphan_A', orphan, 'handover_after_queued_state_sync_before_active', wanted=87)
        execute('orphan_B', orphan)
        closed = stage/'closed-receipt-cut'
        execute('resolver_cut_A', closed, 'handover_after_closed_receipt_sync', wanted=87)
        execute('resolver_B', closed, 'handover_after_closed_receipt_sync')
        unsynced = stage/'closed-receipt-unsynced'
        execute('resolver_unsynced_A', unsynced, 'handover_after_receipt_rename_before_parent_sync')
        execute('resolver_B', unsynced, 'handover_after_receipt_rename_before_parent_sync')
        for fault in DURABILITY_FAULTS:
            root = stage/fault
            execute('durability_A', root, fault)
            execute('durability_B', root, fault)
    latency_probe = run_read_probe(compiler, spool, executed_main, output)
    receipt = dict(schema='test128-spool-handover-v1', cases=rows, latency_probe=latency_probe,
        compiler=subprocess.check_output([compiler, '--version'], text=True).strip(), compile_command=command,
        compiled_source_sha256=compiled_source_sha256, executed_main_sha256=executed_main_sha256,
        source_sha256=sha(spool), helper_sha256=sha(helper), fixture_sha256=sha(fixture),
        checker_sha256=sha(Path(__file__).resolve()), historical_world_cases_executed=False, device_test='not_run',
        limitation='Native/FS plus independent ZIP witness and production helper over native-precollected chunks; HTTP/MAC transport and phone acceptance are separate.')
    (output/'handover128-spool-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')


if __name__ == '__main__':
    main()
