"""Reproduce two observation races while the normal Runtime recovers a real APFS volume."""
import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

from apfs136_seed import command, mounted, seed, sha

p = argparse.ArgumentParser()
for name in ('seed', 'runtime', 'output'):
    p.add_argument(name, type=Path)
p.add_argument('mode', choices=('red', 'green'))
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
for scenario in ('race-receipt', 'late-raw'):
    with tempfile.TemporaryDirectory(prefix='remount136-') as temp:
        loc = Path(temp).resolve()
        disk, spacer = loc/'target.sparseimage', loc/'spacer.sparseimage'
        dest, holder = loc/'target', loc/'holder'
        dest.mkdir()
        holder.mkdir()
        root = dest/'test'
        for image in (disk, spacer):
            command('hdiutil','create','-quiet','-size','2g','-type','SPARSE','-fs','APFS','-volname','race136',image)
        with mounted(disk, dest) as before:
            item = seed(root, a.seed.resolve())
        with mounted(spacer, holder), mounted(disk, dest) as after:
            assert before[0] == after[0] and before[1] != after[1]
            assert sha(item['journal']) == item['journal_sha'] and sha(item['plan']) == item['plan_sha']
            chosen = item['raw'] if scenario == 'late-raw' else next(p for p in item['remaining'].values() if p.name.endswith('-published.json'))
            old = item['files'][chosen.name]
            data = chosen.read_bytes()
            digest = hashlib.sha256(bytes([data[0]^255])+data[1:]).hexdigest()
            time.sleep(max(0, old['ctime_s']+1.25-time.time()))
            if scenario == 'race-receipt':
                chosen.chmod(0o400)
                chosen.chmod(old['mode'])
                assert chosen.stat().st_ctime_ns > old['ctime_s'] * 1_000_000_000 + old['ctime_ns']
                time.sleep(0.1)
            result = subprocess.run([str(a.runtime.resolve()),str(root),scenario,a.mode],capture_output=True,timeout=120)
            output = result.stdout + result.stderr
            (a.output/(scenario+'.log')).write_bytes(output)
            print(output.decode(errors='replace'), flush=True)
            assert output.count(('EVIDENCE RUNTIME136 real_mutation='+scenario).encode()) == 1
            red = a.mode == 'red'
            if red:
                assert result.returncode == 1
                assert b'prepare_scan=failed reason=recovery_scan_failed_invalid_retention_remount_file_changed' in output
                assert b'FAIL RUNTIME136 automatic_recovery_and_game_admission' in output
                assert item['journal'].exists() and sha(item['plan']) == item['plan_sha']
                saved = chosen
            else:
                assert result.returncode == 0 and b'PASS RUNTIME136 public_startup_prepare_and_start' in output
                assert not item['journal'].exists() and not item['quarantine'].exists()
                saved = item['held']/chosen.name
            assert saved.stat().st_ino == old['ino'] and sha(saved) == digest
            protected = {f.name:(f.stat().st_ino,sha(f)) for f in item['keep'].iterdir()}
            assert protected == item['protected']
            proof = dict(scenario=scenario,mode=a.mode,volume_uuid_unchanged=True,device_number_changed=True,
                         modified_same_inode_preserved=True,modified_bytes_preserved=True,protected_files=len(protected),
                         old_accepted_journal=True,normal_prepare_ready=not red,new_initial_restart_session_durable=not red,
                         reason='recovery_scan_failed_invalid_retention_remount_file_changed' if red else 'none',
                         host_ui_fakes=True,iPhone_gameplay_tested=False)
            (a.output/(scenario+'.json')).write_text(json.dumps(proof,indent=2)+'\n')
            print('CASE136 '+scenario+' '+a.mode, flush=True)
