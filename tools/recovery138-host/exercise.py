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
    assert len(keep_before)>2 and len(before)>2
    out=invoke('unsafe' if unsafe else 'first', root)
    if mode=='red' or unsafe:
        assert 'scan=failed' in out and digest(journal)==journal_digest and before==inventory(source)
        if not unsafe:
            assert 'reason=recovery_scan_failed_invalid_retention_file_diff_30' in out
        if case=='unsafe-link':
            assert digest(root/'guarded-link')==original and (root/'guarded-link').stat().st_ino==target.stat().st_ino
        again=invoke('unsafe' if unsafe else 'again',root)
        assert 'scan=failed' in again and before==inventory(source) and digest(journal)==journal_digest
        assert not (root/'NGG2Cycles'/format(700137,'032x')).exists()
    else:
        assert 'scan=ready' in out and not journal.exists() and not source.exists()
        assert inventory(held)==before and inventory(keep)==keep_before
        again=invoke('again',root)
        assert 'scan=ready' in again and inventory(held)==before and not journal.exists()
        assert (root/'NGG2Cycles'/format(700137,'032x')/'session.json').is_file()
    assert inventory(keep)==keep_before
    return dict(case=case,mask=f'{diff:02x}',matches_original_digest=digest((source if source.exists() else held)/target.name)==original,
        published_two_run_chain=True,held_inode_hashes=len(before),protected_inode_hashes=len(keep_before),
        fresh_processes=2,new_initial_restart_durable=mode=='green' and not unsafe,unsafe_input_refused=unsafe)
cases=['quarantine-metadata','quarantine-bytes','active-metadata','active-bytes','unsafe-mode','unsafe-link']
results=[report(c) for c in cases]
(work/'results/physical-cases.json').write_text(json.dumps(results,indent=2)+'\n')
