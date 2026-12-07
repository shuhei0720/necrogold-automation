#!/usr/bin/env python3
"""Host-only APFS remount reproducer for an unmodified accepted retention journal.

The caller supplies separately compiled seed and resume fixtures with their
production Spool. Both images and all data used here are created in a temporary
directory. No externally supplied device is detached.
"""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import os
import plistlib
import stat
import subprocess
import tempfile


def command(argv):
    completed = subprocess.run([str(v) for v in argv], capture_output=True, timeout=120)
    if completed.returncode:
        raise RuntimeError(completed.stderr.decode(errors='replace'))
    return completed.stdout


@contextlib.contextmanager
def mounted(image, mountpoint):
    args = ['hdiutil', 'attach', '-plist', '-nobrowse', '-owners', 'on', '-mountpoint', mountpoint, image]
    entities = plistlib.loads(command(args))['system-entities']
    volume = next(entity for entity in entities if entity.get('mount-point') == str(mountpoint))
    try:
        info = plistlib.loads(command(['diskutil', 'info', '-plist', volume['dev-entry']]))
        yield dict(uuid=info['VolumeUUID'], dev=mountpoint.stat().st_dev)
    finally:
        # The whole virtual disk returned by attach belongs to this image.
        command(['hdiutil', 'detach', entities[0]['dev-entry']])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def witness(path, *, directory=False):
    value = path.lstat()
    assert (stat.S_ISDIR if directory else stat.S_ISREG)(value.st_mode)
    attrs = dict(dev=value.st_dev, ino=value.st_ino, mode=stat.S_IMODE(value.st_mode))
    if not directory:
        sec, ns = divmod(value.st_ctime_ns, 1_000_000_000)
        attrs.update(bytes=value.st_size, ctime_s=sec, ctime_ns=ns, uid=value.st_uid, nlink=value.st_nlink)
    return attrs


def evidence(root):
    journal = root / 'NGG2Retention/journal.json'
    data = json.loads(journal.read_bytes())
    assert len(data['directories']) == 1
    row = data['directories'][0]
    op = data['operation_id']
    source_id = row['source_id']
    descriptor = root / 'NGG2Retention' / op / (source_id + '.json')
    assert digest(descriptor) == row['plan_sha256']
    plan = json.loads(descriptor.read_bytes())
    quarantine = root / 'NGG2Retention/quarantine' / op / source_id
    assert quarantine.is_dir()
    remaining = {path.name for path in quarantine.iterdir()}
    assert remaining and remaining < {f['name'] for f in plan['files']}
    payloads = {f['name']: digest(quarantine / f['name']) for f in plan['files'] if f['name'] in remaining}
    pairs = [(witness(quarantine, directory=True), {k: plan['attributes'][k] for k in ('dev', 'ino', 'mode')})]
    pairs.extend((witness(quarantine / file['name']), file['attributes']) for file in plan['files'] if file['name'] in remaining)
    diffs = [{k for k in a if a[k] != b[k]} for a, b in pairs]
    return dict(journal=digest(journal), plan=row['plan_sha256'], payloads=payloads,
                differences=[sorted(keys) for keys in diffs], old_dev=plan['attributes']['dev'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed_fixture', type=Path)
    parser.add_argument('resume_fixture', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--resume-case', default='volume_resume')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='retention-volume134-') as location:
        stage = Path(location).resolve()
        mountpoint = stage / 'target'
        distractor = stage / 'placeholder'
        mountpoint.mkdir()
        distractor.mkdir()
        disk = stage / 'target.sparseimage'
        placeholder = stage / 'placeholder.sparseimage'
        for image in (disk, placeholder):
            command(['hdiutil', 'create', '-quiet', '-size', '256m', '-type', 'SPARSE', '-fs', 'APFS',
                     '-volname', 'retention134', image])
        with mounted(disk, mountpoint) as before:
            root = mountpoint / 'store'
            seed = command([args.seed_fixture.resolve(), 'crash_seed', root, 'retention_after_unlink'])
            assert b'EVIDENCE RETENTION131 accepted_crash_cut=retention_after_unlink' in seed
            assert b'PASS TEST131 retention Spool crash_seed' in seed
            original = evidence(root)
            assert not any(original['differences'])
        with mounted(placeholder, distractor):
            with mounted(disk, mountpoint) as after:
                assert before['uuid'] == after['uuid'] and before['dev'] != after['dev'], (
                    'Runner did not supply the same APFS volume under a different dev_t', before, after)
                current = evidence(root)
                for key in ('journal', 'plan', 'payloads', 'old_dev'):
                    assert current[key] == original[key]
                assert all(delta == ['dev'] for delta in current['differences'])
                reproduction = dict(same_volume=True, different_dev=True, no_fixture_rewrites=True,
                                    partially_reclaimed=True, retained_payloads=len(current['payloads']),
                                    every_remaining_file_matches_other_fields=True)
                (args.output / 'remount-evidence.json').write_text(json.dumps(reproduction, indent=2)+'\n')
                print(json.dumps(reproduction), flush=True)
                result = subprocess.run([str(args.resume_fixture.resolve()), args.resume_case, str(root)],
                                        capture_output=True, timeout=120)
                (args.output / 'resume.txt').write_bytes(result.stdout + result.stderr)
                print(result.stdout.decode(errors='replace'), end='')
                return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
