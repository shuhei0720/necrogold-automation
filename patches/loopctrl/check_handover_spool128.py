#!/usr/bin/env python3
"""Actual Swift/FS handover Green cases plus an independent ZIP custody witness.

The fixture stages a small synthetic copy to let Python's independent ZipFile
reader prove its native-component inputs. Production host streaming is tested
separately; this checker does not claim that native inspected host ZIPs.
"""
import argparse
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
CASES = ('full_pair', 'full128', 'changed', 'mode_changed', 'ctime_changed',
         'wrong_owner', 'wrong_proof', 'unpublished', 'unsafe', 'quota', 'expired',
         'unsafe_hardlink', 'unsafe_entry', 'invalid_read', 'one_active',
         'expired_cleanup', 'expired_process_A', 'expired_process_B',
         'progress_resume', 'historical_owner', 'unselected_A', 'unselected_B', 'unsealed_A', 'unsealed_B',
         'grave_A', 'grave_B', 'grave_C')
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


def main():
    if len(sys.argv) == 5 and sys.argv[1] in ('--make-proof', '--verify-proof'):
        function = make_proof if sys.argv[1] == '--make-proof' else verify_proof
        function(*(Path(value) for value in sys.argv[2:]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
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
    rows = {}
    with tempfile.TemporaryDirectory(prefix='handover128-spool-') as temporary:
        stage = Path(temporary)
        (stage/'main.swift').write_bytes(helper.read_bytes()+b'\n'+fixture.read_bytes())
        executable = stage/'fixture'
        command = [compiler, '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', str(spool), str(stage/'main.swift'), '-o', str(executable)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=300)
        (output/'compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Compile failure is not semantic Red or Green:\n'+result.stdout+result.stderr)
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
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST128 native outcome:\n'+result.stdout+result.stderr)
        for case in CASES:
            root = grave if case.startswith('grave_') else (stage/'expired-process' if case.startswith('expired_process_') else
                (stage/'unselected' if case.startswith('unselected_') else
                 (stage/'unsealed' if case.startswith('unsealed_') else stage/case)))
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
        for fault in DURABILITY_FAULTS:
            root = stage/fault
            execute('durability_A', root, fault)
            execute('durability_B', root, fault)
    receipt = dict(schema='test128-spool-handover-v1', cases=rows,
        compiler=subprocess.check_output([compiler, '--version'], text=True).strip(), compile_command=command,
        source_sha256=sha(spool), helper_sha256=sha(helper), fixture_sha256=sha(fixture),
        checker_sha256=sha(Path(__file__).resolve()), historical_world_cases_executed=False, device_test='not_run',
        limitation='Native/FS plus independent synthetic custody ZIPs; production host streaming and Runtime authority are tested separately.')
    (output/'handover128-spool-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')


if __name__ == '__main__':
    main()
