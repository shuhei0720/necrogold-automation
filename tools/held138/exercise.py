"""Verify an accepted hold if the file length changes just before or after relocation."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

from mount import command, mounted

exe, work, mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def inventory(path):
    return {p.name: (p.stat().st_ino,sha(p)) for p in path.iterdir() if p.is_file()}
def run(phase,root):
    res=subprocess.run([exe,phase,root,mode],text=True,capture_output=True,timeout=120)
    print(res.stdout+res.stderr,flush=True)
    assert res.returncode==0, res.returncode
    return res.stdout
def exercise(root,point,case,changed_dev):
    journal=root/'NGG2Retention/journal.json'
    record=json.loads(journal.read_bytes())
    qroot=journal.parent/'quarantine'/record['operation_id']
    row,=[r for r in record['directories'] if (qroot/r['source_id']).exists()]
    planpath=journal.parent/record['operation_id']/(row['source_id']+'.json')
    assert sha(planpath)==row['plan_sha256']
    expected={r['name']:r['attributes'] for r in json.loads(planpath.read_bytes())['files']}
    old_raw=sorted((qroot/row['source_id']).glob('*.rgba'))[0]
    src=qroot/row['source_id']
    held=root/'NGG2RetentionHeld'/record['operation_id']/row['source_id']/'payload'
    keep=root/'NGG2Cycles'/format(2,'032x')
    protected=inventory(keep)
    original=sha(old_raw)
    fstats=old_raw.stat()
    assert (fstats.st_dev!=expected[old_raw.name]['dev'])==changed_dev
    assert fstats.st_ino==expected[old_raw.name]['ino']
    old=old_raw.read_bytes()
    altered=bytes([old[0]^0xff])+old[1:]
    with old_raw.open('r+b') as fp:
        fp.write(altered); fp.flush(); os.fsync(fp.fileno())
    assert sha(old_raw)!=original and old_raw.stat().st_size==fstats.st_size
    assert old_raw.stat().st_ctime_ns!=expected[old_raw.name]['ctime_s']*10**9+expected[old_raw.name]['ctime_ns']
    serial={'point':point,'target':str(((src if 'intent' in point else held)/old_raw.name).relative_to(root))}
    (root/'fixture.json').write_text(json.dumps(serial))
    out=run('inject',root)
    result_raw=held/old_raw.name if held.exists() else src/old_raw.name
    assert sha(result_raw)==hashlib.sha256(altered+bytes([0xc1])).hexdigest()
    assert result_raw.stat().st_ino==fstats.st_ino and inventory(keep)==protected
    before=inventory(result_raw.parent)
    digest=sha(journal) if journal.exists() else None
    again=run('again',root)
    assert inventory(result_raw.parent)==before and inventory(keep)==protected
    if mode=='red':
        assert 'REVIEW138 inject ready none' in out and 'REVIEW138 again ready none' in again and not journal.exists()
        reclaimed=int(re.search(r'REVIEW138 reclaimed=(\d+)',out)[1])
        original_size=record['status']['retired_bytes']
        held_bytes=sum(p.stat().st_size for p in held.iterdir())
        assert reclaimed==original_size-held_bytes+1, (reclaimed,original_size,held_bytes)
        return dict(stage=point,case=case,stale_expected=original_size-held_bytes,stored=reclaimed)
    assert 'REVIEW138 inject failed ' in out and 'REVIEW138 again failed ' in again and digest and sha(journal)==digest
    return dict(stage=point,case=case,refused_first=True,refused_second=True,mutated_data_retained=True,
                chosen_inode_stable=True,kept_hashes=len(protected),reason=out.split('REVIEW138 inject failed ')[1].splitlines()[0])
def one(case,point):
    with tempfile.TemporaryDirectory(prefix='ct-retain138-') as temp:
        top=Path(temp).resolve()
        if case=='same':
            root=top/'root'; run('seed-quarantine',root); return exercise(root,point,case,False)
        disk,spacer=top/'data.sparseimage',top/'spacer.sparseimage'
        target,holder=top/'primary',top/'holder';target.mkdir();holder.mkdir()
        for im in (disk,spacer):
            command('hdiutil','create','-quiet','-size','2g','-type','SPARSE','-fs','APFS','-volname','held138',im)
        root=target/'root'
        with mounted(disk,target) as before:
            run('seed-quarantine',root)
        with mounted(spacer,holder),mounted(disk,target) as after:
            assert before[0]==after[0] and before[1]!=after[1]
            return exercise(root,point,case,True)
for case in (('remount',) if mode=='red' else ('same','remount')):
    for point in ('retention_after_hold_intent_sync','retention_after_hold_rename'):
        value=one(case,point)
        print(json.dumps(value),flush=True)
        (work/'results'/(case+'-'+point+'.json')).write_text(json.dumps(value,indent=2)+'\n')
