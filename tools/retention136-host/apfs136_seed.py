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


