"""R138-01: same-volume ctime drift after build5016's in-order partial unlink, and on every file.

build5016 unlinked the accepted quarantine files in plan order and stopped with
retention_file_diff_30 at the first file whose ctime differed. This models the
states the phone can be left in (already-unlinked prefix, possibly including the
publication manifest) and drift on every file, then drives the public cold start
twice in fresh processes. Expectations come from the retention contract: never
unlink content that cannot be authenticated, keep changed or unverifiable bytes
with their inode, account held bytes, and admit the next initial-restart session.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import traceback

exe = Path(sys.argv[1])
work = Path(sys.argv[2])
mode = sys.argv[3]
assert mode in ('red', 'green')
results_dir = work / 'results'
results_dir.mkdir(parents=True, exist_ok=True)
FIELDS = ('dev', 'ino', 'mode', 'bytes', 'ctime_s', 'ctime_ns', 'uid', 'nlink')
SELECT = {
    'rgba': lambda n: n.endswith('.rgba'),
    'pngjson': lambda n: n.startswith('png-') and n.endswith('.json'),
    'record': lambda n: n.startswith('record-') and not n.endswith('-published.json'),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(stage, root):
    p = subprocess.run([exe, stage, root, mode], text=True, capture_output=True, timeout=90)
    print(p.stdout, end='', flush=True)
    if p.returncode:
        raise ValueError(stage + ' exited ' + str(p.returncode) + ': ' + p.stderr[-2000:])
    marker = ('SEEDED TEST138 ' if stage.startswith('seed-') else 'PASS TEST138 ' + stage)
    assert any(line.startswith(marker) for line in p.stdout.splitlines()), stage
    return p.stdout


def attrs(p):
    v = p.stat()
    s, n = divmod(v.st_ctime_ns, 1000000000)
    return dict(dev=v.st_dev, ino=v.st_ino, mode=stat.S_IMODE(v.st_mode), bytes=v.st_size,
                ctime_s=s, ctime_ns=n, uid=v.st_uid, nlink=v.st_nlink)


def mask(actual, expected):
    return sum(1 << i for i, k in enumerate(FIELDS) if actual[k] != expected[k])


def inventory(p):
    return {f.name: (f.stat().st_ino, digest(f)) for f in p.iterdir() if f.is_file()}


def touch_ctime(path):
    # Change only ctime: same bytes, same final mode, same inode.
    original = stat.S_IMODE(path.stat().st_mode)
    path.chmod(0o400)
    path.chmod(original)


def flip_first_byte(path):
    with path.open('r+b') as f:
        byte = f.read(1)
        f.seek(0)
        f.write(bytes([byte[0] ^ 1]))
        f.flush()
        os.fsync(f.fileno())


def report(case):
    root = work / case
    invoke('seed-quarantine', root)
    journal = root / 'NGG2Retention' / 'journal.json'
    journal_digest = digest(journal)
    j = json.loads(journal.read_bytes())
    rows = [r for r in j['directories'] if r['root'] == 'NGG2Cycles']
    assert len(rows) == 2
    quarantine_root = journal.parent / 'quarantine' / j['operation_id']
    row = next(r for r in rows if (quarantine_root / r['source_id']).is_dir())
    source = quarantine_root / row['source_id']
    held = root / 'NGG2RetentionHeld' / j['operation_id'] / row['source_id'] / 'payload'
    planpath = journal.parent / j['operation_id'] / (row['source_id'] + '.json')
    assert digest(planpath) == row['plan_sha256']
    plan = json.loads(planpath.read_bytes())
    plan_order = [r['name'] for r in plan['files']]
    saved = {r['name']: r['attributes'] for r in plan['files']}
    assert len(saved) == len(plan_order) and all(attrs(source / k) == v for k, v in saved.items())
    keep = root / 'NGG2Cycles' / format(2, '032x')
    keep_before = inventory(keep)
    assert len(keep_before) > 2
    time.sleep(1.15)
    if case.startswith('prefix-'):
        kind = case.split('-')[1]
        indexes = [i for i, n in enumerate(plan_order) if SELECT[kind](n)]
        assert indexes and indexes[0] > 0, (case, plan_order)
        k = indexes[0]
        for name in plan_order[:k]:
            (source / name).unlink()
        targets = [plan_order[k]]
    else:
        k = 0
        targets = list(plan_order)
    deleted_before = plan_order[:k]
    manifest_deleted = any(n.startswith('export-') for n in deleted_before)
    original = {t: digest(source / t) for t in targets}
    for t in targets:
        (flip_first_byte if case.endswith('-bytes') else touch_ctime)(source / t)
    for t in targets:
        m = mask(attrs(source / t), saved[t])
        assert m == 0x30, (case, t, hex(m))
        assert (digest(source / t) != original[t]) if case.endswith('-bytes') else (digest(source / t) == original[t])
    before = inventory(source)
    changed = set(targets)
    assert set(before) == set(plan_order[k:])
    assert all(attrs(source / n) == saved[n] for n in set(before) - changed)
    initial_dir = source.stat().st_ino

    def check_refusal():
        assert source.is_dir() and source.stat().st_ino == initial_dir
        assert inventory(source) == before
        assert digest(journal) == journal_digest and inventory(keep) == keep_before
        assert not (root / 'NGG2Cycles' / format(700137, '032x')).exists()

    out = invoke('first', root)
    evidence = [line for line in out.splitlines() if line.startswith('EVIDENCE TEST138 ')]
    result = dict(case=case, mode=mode, plan_files=len(plan_order), plan_sorted=plan_order == sorted(plan_order),
                  first_plan_name=plan_order[0], unlinked_prefix=len(deleted_before), manifest_unlinked=manifest_deleted,
                  changed=sorted(changed) if len(changed) < 8 else len(changed),
                  changed_kind=('bytes' if case.endswith('-bytes') else 'ctime_only'), mask='30', first_evidence=evidence)
    if mode == 'red':
        assert 'scan=failed' in out and 'reason=recovery_scan_failed_invalid_retention_file_diff_30' in out
        check_refusal()
        again = invoke('again', root)
        assert 'scan=failed' in again and 'reason=recovery_scan_failed_invalid_retention_file_diff_30' in again
        check_refusal()
        result.update(refused_twice=True, survivors_and_journal_unchanged=True)
        return result
    assert 'scan=ready' in out and not journal.exists() and not source.exists()
    assert inventory(keep) == keep_before
    retained = inventory(held) if held.is_dir() else {}
    # Held bytes are the original inode and content of a surviving file.
    assert all(before.get(name) == value for name, value in retained.items()), 'held file differs from survivor'
    if case.endswith('-bytes') or manifest_deleted:
        # Content changed, or the publication manifest that carries per-file digests is gone.
        assert changed <= set(retained), ('changed or unverifiable file was not held', sorted(changed - set(retained)))
    receipt = root / 'NGG2RetentionOps' / j['operation_id'][:2] / (j['operation_id'] + '.json')
    stored = json.loads(receipt.read_bytes())['status']
    held_bytes = sum(saved[name]['bytes'] for name in retained)
    assert held_bytes == sum((held / name).stat().st_size for name in retained)
    assert stored['retired_bytes'] == j['status']['retired_bytes'] - held_bytes
    assert stored['retired_directories'] == len(j['directories']) - int(bool(retained))
    receipt_digest = digest(receipt)
    again = invoke('again', root)
    assert 'scan=ready' in again and not journal.exists()
    assert (inventory(held) if held.is_dir() else {}) == retained and digest(receipt) == receipt_digest
    assert (root / 'NGG2Cycles' / format(700137, '032x') / 'session.json').is_file()
    assert inventory(keep) == keep_before
    result.update(held_files=sorted(retained), held_bytes=held_bytes,
                  reclaimed_changed=sorted(changed - set(retained)) if len(changed) < 8 else len(changed - set(retained)),
                  reclaimed_unchanged_survivors=len(set(before) - changed - set(retained)),
                  retired_bytes=stored['retired_bytes'], planned_retired_bytes=j['status']['retired_bytes'],
                  retired_directories=stored['retired_directories'], fresh_processes=2,
                  new_initial_restart_durable=True, protected_inode_hashes=len(keep_before))
    return result


cases = ['prefix-rgba-metadata', 'prefix-pngjson-metadata', 'prefix-record-metadata', 'prefix-rgba-bytes', 'all-metadata']
results = []
failed = []
for c in cases:
    try:
        results.append(report(c))
    except Exception as error:
        traceback.print_exc()
        failed.append(c)
        results.append(dict(case=c, mode=mode, error=repr(error)[:4000]))
    (results_dir / ('partial-' + mode + '.json')).write_text(json.dumps(results, indent=2) + '\n')
print(json.dumps(dict(mode=mode, passed=[r['case'] for r in results if 'error' not in r], failed=failed)))
sys.exit(1 if failed else 0)
