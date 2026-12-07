"""Fresh-process storage replay across a real APFS remount on synthetic test-only images."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import plistlib
import stat
import subprocess
import tempfile
import time


def command(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, timeout=120).stdout


@contextlib.contextmanager
def mounted(image, location):
    data = command('hdiutil', 'attach', '-plist', '-nobrowse', '-owners', 'on', '-mountpoint', location, image)
    entities = plistlib.loads(data)['system-entities']
    device = next(entity['dev-entry'] for entity in entities if entity.get('mount-point') == str(location))
    try:
        info = plistlib.loads(command('diskutil', 'info', '-plist', device))
        yield info['VolumeUUID'], location.stat().st_dev
    finally:
        command('hdiutil', 'detach', entities[0]['dev-entry'])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stats(path):
    value = path.lstat()
    seconds, nanos = divmod(value.st_ctime_ns, 1_000_000_000)
    assert stat.S_ISREG(value.st_mode)
    return dict(dev=value.st_dev, ino=value.st_ino, mode=stat.S_IMODE(value.st_mode), bytes=value.st_size,
                ctime_s=seconds, ctime_ns=nanos, uid=value.st_uid, nlink=value.st_nlink)


def seed(root, executable):
    log = command(executable, 'crash_seed', root, 'retention_after_unlink').decode().splitlines()
    assert 'EVIDENCE RETENTION131 accepted_crash_cut=retention_after_unlink' in log
    assert log[-1] == 'PASS TEST131 retention Spool crash_seed'
    journal = root / 'NGG2Retention/journal.json'
    record = json.loads(journal.read_bytes())
    row, = record['directories']
    maintenance = root / 'NGG2Retention'
    operation, source = record['operation_id'], row['source_id']
    plan = maintenance / operation / (source + '.json')
    assert sha(plan) == row['plan_sha256']
    descriptor = json.loads(plan.read_bytes())
    quarantine = maintenance / 'quarantine' / operation / source
    held = root / 'NGG2RetentionHeld' / operation / source / 'payload'
    files = {f['name']:f['attributes'] for f in descriptor['files']}
    remaining = {p.name:p for p in quarantine.iterdir()}
    assert remaining and remaining.keys() < files.keys()
    # First legacy unlink consumed the manifest; the independent receipt stays in the directory.
    assert any(n.startswith('export-') for n in files) and not any(n.startswith('export-') for n in remaining)
    assert any(n.endswith('-published.json') for n in remaining)
    raw, = [p for p in remaining.values() if p.suffix == '.rgba']
    assert all(stats(p) == files[n] for n,p in remaining.items())
    keep = root / 'NGG2Cycles' / format(2, '032x')
    protected = {p.name:(p.stat().st_ino,sha(p)) for p in keep.iterdir()}
    return dict(journal=journal, plan=plan, journal_sha=sha(journal), plan_sha=sha(plan), keep=keep, protected=protected,
                remaining=remaining, digests={n:sha(p) for n,p in remaining.items()}, raw=raw, files=files,
                expected_directory=descriptor['attributes'], quarantine=quarantine, held=held, retired_bytes=record['status']['retired_bytes'])


def replay(scenario, root, item, executable, output, green):
    for path,expected in ((item['journal'],item['journal_sha']),(item['plan'],item['plan_sha'])):
        assert sha(path) == expected
    files, paths, raw = item['files'], item['remaining'], item['raw']
    witness = item['quarantine'].stat()
    directory = item['expected_directory']
    assert [witness.st_ino, stat.S_IMODE(witness.st_mode)] == [directory['ino'], directory['mode']]
    assert witness.st_dev != directory['dev']
    assert all(sha(p)==item['digests'][n] for n,p in paths.items())
    old = files[raw.name]
    time.sleep(max(0, old['ctime_s'] + 1.2 - time.time()))
    if scenario == 'same-content':
        raw.chmod(0o400)
        raw.chmod(old['mode'])
    else:
        with raw.open('r+b') as stream:
            old_byte = stream.read(1)
            stream.seek(0)
            stream.write(bytes([old_byte[0]^255]))
            stream.flush()
            os.fsync(stream.fileno())
    assert (sha(raw)==item['digests'][raw.name]) == (scenario=='same-content')
    digests = {n:sha(p) for n,p in paths.items()}
    for n,p in paths.items():
        now = stats(p)
        differences = {k for k in files[n] if now[k]!=files[n][k]}
        assert differences == ({'dev','ctime_s','ctime_ns'} if p==raw else {'dev'}), (n,differences)
    assert sha(item['journal'])==item['journal_sha'] and sha(item['plan'])==item['plan_sha']
    result = subprocess.run([str(executable),'volume_resume',str(root),'progress'],capture_output=True,timeout=120)
    (output/(scenario+'.log')).write_bytes(result.stdout + result.stderr)
    lines = result.stdout.decode().splitlines()
    payload, = [json.loads(x[len('EVIDENCE RETENTION134 '):]) for x in lines if x.startswith('EVIDENCE RETENTION134 ')]
    markers = [x for x in lines if x.startswith(('FAIL ','PASS '))]
    assert {p.name:(p.stat().st_ino,sha(p)) for p in item['keep'].iterdir()} == item['protected']
    if not green:
        assert result.returncode==1 and markers==['FAIL retention131_volume134_expected_recovery']
        assert payload['reason']=='retention_file_diff_31' and not payload['admitted'] and not payload['completed']
        assert sha(item['journal'])==item['journal_sha'] and sha(item['plan'])==item['plan_sha']
        assert all(p.stat().st_ino == files[n]['ino'] and sha(p)==digests[n] for n,p in paths.items())
        held_bytes=0
    else:
        assert result.returncode==0 and markers==['PASS TEST131 retention Spool volume_resume'], result.stdout
        assert payload['reason']=='none' and payload['admitted'] and payload['completed']
        assert not item['journal'].exists() and not item['quarantine'].exists()
        held = item['held']
        retained = {p.name:p for p in held.iterdir()} if held.is_dir() else {}
        assert set(retained)<=paths.keys()
        for n,p in retained.items():
            assert p.stat().st_ino==files[n]['ino'] and sha(p)==digests[n]
        # Different bytes cannot be disposed of even if a small publication ACK still matches.
        assert scenario=='same-content' or raw.name in retained
        held_bytes=sum(p.stat().st_size for p in retained.values())
        assert payload['retired_runs']==1 and payload['retired_bytes']==item['retired_bytes']-held_bytes
    return dict(scenario=scenario, verified_real_mask='31', original_journal_immutable=True, same_apfs_uuid=True,
                real_dev_changed=True, protected_files=len(item['protected']), survivors=len(paths), held_bytes=held_bytes,
                observed=payload, markers=markers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('old',type=Path); parser.add_argument('candidate',type=Path); parser.add_argument('output',type=Path)
    parser.add_argument('--green',action='store_true')
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='retention-ctime135-') as stage:
        base=Path(stage).resolve()
        target=base/'target'; spacer=base/'spacer'
        target.mkdir(); spacer.mkdir()
        image=base/'target.sparseimage'; placeholder=base/'hold.sparseimage'
        for img in (image, placeholder):
            command('hdiutil','create','-quiet','-size','256m','-type','SPARSE','-fs','APFS','-volname','retention135',img)
        with mounted(image,target) as before:
            items = {case:seed(target/case,args.old.resolve()) for case in ('same-content','replaced-byte')}
        with mounted(placeholder,spacer), mounted(image,target) as after:
            assert before[0]==after[0] and before[1]!=after[1]
            evidence=[replay(case,target/case,item,args.candidate.resolve(),out,args.green) for case,item in items.items()]
    (out/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(evidence),flush=True)


if __name__=='__main__':
    main()
