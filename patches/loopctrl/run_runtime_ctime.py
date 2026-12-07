"""Fresh normal-start Runtime against a genuinely remounted 5012 quarantine."""
import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from test_ctime_apfs135 import command, mounted, seed, sha, stats

p = argparse.ArgumentParser()
for name in ('old','runtime','output'):
    p.add_argument(name,type=Path)
a = p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='runtime135-') as temp:
    loc = Path(temp).resolve()
    disk = loc/'target.sparseimage'; spacer = loc/'other.sparseimage'
    dest = loc/'target'; hold = loc/'holder'; dest.mkdir(); hold.mkdir()
    root = dest/'test'
    for path in (disk,spacer):
        command('hdiutil','create','-quiet','-size','2g','-type','SPARSE','-fs','APFS','-volname','runtime135',path)
    with mounted(disk,dest) as before:
        tracker = seed(root, a.old.resolve())
    with mounted(spacer,hold), mounted(disk,dest) as after:
        assert before[0] == after[0] and before[1] != after[1]
        raw=tracker['raw']
        original=tracker['files'][raw.name]
        time.sleep(max(0,original['ctime_s']+1.25-time.time()))
        with raw.open('r+b') as f:
            first=f.read(1); f.seek(0); f.write(bytes([first[0]^255])); f.flush(); os.fsync(f.fileno())
        assert {k for k,v in stats(raw).items() if original[k]!=v}=={'dev','ctime_s','ctime_ns'}
        changed_sha=sha(raw); assert changed_sha!=tracker['digests'][raw.name]
        assert sha(tracker['journal'])==tracker['journal_sha'] and sha(tracker['plan'])==tracker['plan_sha']
        assert len(set(tracker['digests'])-set([raw.name]))>0
        test=subprocess.run([str(a.runtime.resolve()),str(root)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        (a.output/'runtime-start.log').write_bytes(test.stdout)
        print(test.stdout.decode(errors='replace'),end='',flush=True)
        assert test.returncode==0
        assert test.stdout.splitlines().count(b'PASS RUNTIME135 public_startup_prepare_and_start')==1
        saved=tracker['held']/raw.name
        assert saved.stat().st_ino==original['ino'] and sha(saved)==changed_sha
        assert not tracker['journal'].exists() and not tracker['quarantine'].exists()
        assert {x.name:(x.stat().st_ino,sha(x)) for x in tracker['keep'].iterdir()} == tracker['protected']
        result={'same_volume':True,'file_diff':'31','old_accepted_journal':True,'protected_files':len(tracker['protected']),
                'changed_raw_retained':True,'public_cached_prepare_ready':True,'public_retention_status_completed':True,
                'public_new_initial_restart_campaign_accepted':True,'host_ui_fakes':True,'iPhone_gameplay_tested':False}
        (a.output/'runtime-start.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result))
