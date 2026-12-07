"""Independently verify native startup, stored bytes and same-volume fd identity."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

exe = Path(sys.argv[1])
work = Path(sys.argv[2])
mode = sys.argv[3]
assert mode in ('red', 'green')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def invoke(stage, root):
    p = subprocess.run([exe, stage, root, mode], text=True, capture_output=True, timeout=90)
    print(p.stdout, end='', flush=True)
    if p.returncode:
        raise ValueError(str(p.returncode) + '/' + p.stderr)
    marker = ('SEEDED TEST138 ' if stage.startswith('seed-') else 'PASS TEST138 ' + stage)
    assert any(line.startswith(marker) for line in p.stdout.splitlines())
    return p.stdout
def attrs(p):
    v=p.stat()
    s,n=divmod(v.st_ctime_ns, 1000000000)
    return dict(dev=v.st_dev, ino=v.st_ino, mode=stat.S_IMODE(v.st_mode), bytes=v.st_size, ctime_s=s, ctime_ns=n, uid=v.st_uid, nlink=v.st_nlink)
def inventory(p):
    return {f.name: (f.stat().st_ino, digest(f)) for f in p.iterdir() if f.is_file()}
def report(case):
    root=work/case
    quarantine = not case.startswith('active-')
    partial = case.startswith('tail-')
    unsafe = case in ('unsafe-mode','unsafe-link')
    invoke('seed-quarantine' if quarantine else 'seed-active', root)
    journal=root/'NGG2Retention'/'journal.json'
    journal_digest=digest(journal)
    j=json.loads(journal.read_bytes())
    rows=[r for r in j['directories'] if r['root']=='NGG2Cycles']
    assert len(rows)==2
    held_root=root/'NGG2RetentionHeld'/j['operation_id']
    quarantine_root=journal.parent/'quarantine'/j['operation_id']
    row=next(r for r in rows if (quarantine_root/r['source_id']).is_dir()) if quarantine else rows[0]
    held=held_root/row['source_id']/'payload'
    source=(quarantine_root/row['source_id']) if quarantine else root/row['root']/row['directory']
    planpath=journal.parent/j['operation_id']/(row['source_id']+'.json')
    assert digest(planpath)==row['plan_sha256']
    plan=json.loads(planpath.read_bytes())
    saved={r['name']:r['attributes'] for r in plan['files']}
    assert all(attrs(source/k)==v for k,v in saved.items())
    if partial:
        # Model already-unlinked published siblings. This cut leaves session.json
        # alone, physically inside the accepted and unchanged quarantine inode.
        for name in saved:
            if name != 'session.json':
                (source/name).unlink()
        target=source/'session.json'
    else:
        target=sorted(source.glob('*.rgba'))[0]
    keep=root/'NGG2Cycles'/format(2,'032x')
    keep_before=inventory(keep)
    original=digest(target)
    time.sleep(1.15)
    if case.endswith('-bytes'):
        with target.open('r+b') as f:
            byte=f.read(1)
            f.seek(0)
            f.write(bytes([byte[0]^1]))
            f.flush()
            os.fsync(f.fileno())
        assert digest(target)!=original
    elif case == 'unsafe-mode':
        target.chmod(0o400)
    elif case == 'unsafe-link':
        os.link(target,root/'guarded-link')
    else:
        target.chmod(0o400)
        target.chmod(0o600)
        assert digest(target)==original
    before=inventory(source)
    attrs2=attrs(target)
    diff=sum(1<<i for i,k in enumerate(('dev','ino','mode','bytes','ctime_s','ctime_ns','uid','nlink')) if attrs2[k]!=saved[target.name][k])
    assert diff==(0x34 if case=='unsafe-mode' else 0xb0 if case=='unsafe-link' else 0x30), (case,diff)
    assert len(keep_before)>2 and len(before)>=(1 if partial else 3)
    initial_dir=source.stat().st_ino
    target_name=target.name
    qdir=quarantine_root/row['source_id']
    def check_refusal():
        surviving = source if source.is_dir() else qdir
        assert surviving.is_dir() and surviving.stat().st_ino==initial_dir
        existing=inventory(surviving)
        assert existing.get(target_name)==before[target_name]
        assert all(before.get(k)==v for k,v in existing.items())
        assert digest(journal)==journal_digest and inventory(keep)==keep_before
        if case=='unsafe-link':
            assert digest(root/'guarded-link')==original and (root/'guarded-link').stat().st_ino==before[target_name][0]
        assert not (root/'NGG2Cycles'/format(700137,'032x')).exists()
        return existing
    out=invoke('unsafe' if unsafe else 'first', root)
    if mode=='red' or unsafe:
        assert 'scan=failed' in out
        old=check_refusal()
        if not unsafe:
            assert 'reason=recovery_scan_failed_invalid_retention_file_diff_30' in out
        again=invoke('unsafe' if unsafe else 'again',root)
        assert 'scan=failed' in again and check_refusal()==old
        retained={k:v for k,v in old.items() if k==target_name}
    else:
        assert 'scan=ready' in out and not journal.exists() and not source.exists() and not qdir.exists()
        assert inventory(keep)==keep_before
        retained=inventory(held) if held.is_dir() else {}
        if partial:
            assert retained==before
        elif case.endswith('-bytes'):
            assert retained.get(target_name)==before[target_name]
            assert all(before.get(k)==v for k,v in retained.items())
            assert len(retained)>1 and any(k.startswith('export-') or k.endswith('-published.json') for k in retained)
        else:
            assert not retained, "All changed files have verified published digests."
        receipt=root/'NGG2RetentionOps'/j['operation_id'][:2]/(j['operation_id']+'.json')
        stored=json.loads(receipt.read_bytes())['status']
        held_bytes=sum((held/name).stat().st_size for name in retained)
        assert stored['retired_bytes']==j['status']['retired_bytes']-held_bytes
        assert stored['retired_directories']==len(j['directories'])-int(bool(retained))
        assert len(j['directories'])==2
        receipt_digest=digest(receipt)
        again=invoke('again',root)
        assert 'scan=ready' in again and not journal.exists() and (inventory(held) if held.is_dir() else {})==retained
        assert (root/'NGG2Cycles'/format(700137,'032x')/'session.json').is_file() and digest(receipt)==receipt_digest
    assert inventory(keep)==keep_before
    return dict(case=case,mask=f'{diff:02x}',target_hash_before_drift=original,target_hash_after_drift=before[target_name][1],
        published_two_run_chain=True,remaining_projected_files=len(retained),original_files=len(before),protected_inode_hashes=len(keep_before),
        target_inode_and_hash_preserved=target_name in retained, matched_published_file_reclaimed=(not retained and mode=='green'),
        fresh_processes=2,new_initial_restart_durable=mode=='green' and not unsafe,unsafe_input_refused=unsafe)
cases=['quarantine-metadata','quarantine-bytes','active-metadata','active-bytes','tail-bytes','unsafe-mode','unsafe-link']
results=[]
for c in cases:
    results.append(report(c))
    (work/'results/physical-cases.json').write_text(json.dumps(results,indent=2)+'\n')
