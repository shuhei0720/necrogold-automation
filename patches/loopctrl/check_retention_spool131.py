#!/usr/bin/env python3
"""Actual Swift/FS TEST131 publication disposition; no phone or full game suite."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
NATIVE_C = ('NG2Ring.c', 'NG2RingKernel/observe.c', 'NG2RingKernel/icon.c', 'NG2RingKernel/word.c')
METADATA_BASELINE_SPOOL_SHA = '7d9232bdbc991459adbca7c260f2f25922e2c7f69333ab1ba25c7bfb44946ed6'
METADATA_RED_FAIL = 'FAIL retention131_canonical_changed_session_is_unknown_and_preserved'
METADATA_RED_PRECONDITION = 'EVIDENCE RETENTION131 canonical_session_changed acknowledged_session_sha_differs=true source_still_canonical=true state=completed retired_runs=1'
STARTUP_BASELINE_SPOOL_SHA = 'bdf56ed7d09f4c99c290741211e6be1887ab66625467f62164f8714954bac4f5'
STARTUP_RED_CASE = 'startup_published_continuous'
STARTUP_RED_FAIL = 'FAIL retention131_startup_published_continuous_metadata_only'
STARTUP_RED_PRECONDITION = 'EVIDENCE RETENTION132 startup_published_continuous continuous=true own_publication=true recovery_root_empty=true raster_read_attempted=true scan_failed=true'
DIAGNOSTIC_BASELINE_SPOOL_SHA = '9f0a3244fc21a763b35ea2d67893e0d55bac7ac5f5f44fcf8e9a80708ae72156'
DIAGNOSTIC_CASES = ('diagnostic_active', 'diagnostic_quarantine', 'diagnostic_file_ctime')
CASES = ('published_keep', 'full_namespace', 'unknown_preserved', 'campaign_keep', 'campaign_unpublished',
         'campaign_broken', 'consumed_uncreated', 'close_unknown', 'recovery_publication',
         'multiple_publications', 'recovery_unpublished', 'changed_metadata', 'changed_namespace', 'unresolved_keep', 'metadata_only', 'legacy_disarmed', 'canonical_session_changed',
         'terminal_trace_room', 'terminal_environment_room', 'trace_parts_room', 'previous_slot_reservation')
STARTUP_CASES = ('startup_published_continuous', 'startup_recovery_publication', 'startup_invalid_metadata',
                 'startup_unpublished_unknown', 'startup_namespace_failure', 'startup_explicit_recovery')
STAGE_CUTS = ('retention_after_active_sync', 'retention_after_plan_sync', 'retention_after_closed_sync')
CUTS = ('retention_after_intent_sync', 'retention_after_tombstones_sync',
        'retention_after_directory_rename', 'retention_after_unlink',
        'retention_before_directory_unlink', 'retention_after_directory_unlink',
        'retention_after_completion_sync')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# TEST134 models a legacy volume number on real v1 accepted journal/plan data.
# No production read/stat call is replaced. All other attributes are OS values.
VOLUME_CASES = ('volume_quarantine', 'volume_active', 'volume_partial', 'volume_changed_file', 'volume_extra', 'volume_wrong_publication')
VOLUME_RED_CASES = VOLUME_CASES[:3]
VOLUME_CASES += ('volume_last_anchor_cut', 'volume_hold_intent_cut', 'volume_hold_rename_cut',
                 'volume_quarantine_wrong_manifest', 'volume_recovery', 'volume_altered_publication', 'volume_recovery_altered_session')
VOLUME_RECOVERY = ('volume_recovery', 'volume_recovery_altered_session')
VOLUME_PROGRESS = VOLUME_RED_CASES + ('volume_last_anchor_cut', 'volume_hold_intent_cut', 'volume_hold_rename_cut', 'volume_recovery',
                                      'volume_quarantine_wrong_manifest')
VOLUME_BASELINE = '9ebf3f99dd494cabc2f707f672e237f5834699647e0c0cef62a4a2515447322d'


CTIME_CASES = ('ctime_active_session', 'ctime_verified_payloads', 'ctime_quarantine_partial', 'ctime_active_altered_raw', 'ctime_partial_rename_cut', 'ctime_altered_raw_cut', 'ctime_changed_manifest', 'ctime_changed_receipt', 'ctime_unconverted', 'ctime_unconverted_altered', 'ctime_refuse_size')
CTIME_EVERY_PAYLOAD = ('ctime_verified_payloads', 'ctime_unconverted')
CTIME_PROGRESS = CTIME_CASES[:-1]
CTIME_PUBLICATION_REPLACEMENTS = {
    'ctime_changed_manifest': 'export-*.json',
    'ctime_changed_receipt': 'record-*-published.json',
}


RACE_CASES = ('race_read_receipt', 'race_read_raw', 'race_unlink_raw', 'race_before_unlink', 'race_active_receipt', 'race_active_manifest', 'race_unlink_size')
RACE_PROGRESS = RACE_CASES[:-1]
# TEST174: nothing is read once the directory is ours, and before that the
# receipt only when the manifest is not the published one.
RACE_ACTIVE = ('race_active_receipt', 'race_active_manifest')
RACE_UNREAD = ('race_read_receipt', 'race_read_raw', 'race_active_receipt')
SAME_DEVICE_CASES = ('same_device_held_resume', 'same_device_before_unlink', 'same_device_hold_size', 'same_device_time_only',
                     'same_device_other_file', 'same_device_second_link')
SAME_DEVICE_REFUSED = {'same_device_hold_size': 'retention_file_diff_', 'same_device_other_file': 'retention_file_diff_',
                       'same_device_second_link': 'retention-entry'}
# TEST174: up to build 5058 a cleaning whose files had a new change time was not
# finished: what was left was moved here and never removed.  The states are the
# ones that version left behind; the names were compared with its own output.
SET_ASIDE_INTENT, SET_ASIDE_RENAMED = 'volume_hold_intent_cut', ('volume_hold_rename_cut', 'ctime_partial_rename_cut')
SET_ASIDE_CASES = ('set_aside_discarded', 'set_aside_interrupted', 'set_aside_unproven')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def set_aside(root, journal, row, renamed=True):
    """What build 5058 left of one directory of an accepted cleaning."""
    operation, source = journal['operation_id'], row['source_id']
    retired = root / 'NGG2Retention/quarantine' / operation / source
    slot = root / 'NGG2RetentionHeld' / operation / source
    size = sum(p.stat().st_size for p in retired.iterdir())
    claim = dict(schema='ngg2-retention-held-v1', operation_id=operation, owner_sha256=journal['owner_sha256'],
                 source_id=source, plan_sha256=row['plan_sha256'],
                 surviving_names=sorted(p.name for p in retired.iterdir()), retained_bytes=size)
    for directory in (slot.parent.parent, slot.parent, slot, slot / ('hold-%d-%s' % (size, hashlib.sha256(canonical(claim)).hexdigest()))):
        if not directory.exists():
            directory.mkdir(mode=0o700)
    if renamed:
        retired.rename(slot / 'payload')
    return slot


def volume_case(fixture, root, output, case, expect_red):
    import stat

    partial = case in ('volume_partial', 'volume_hold_intent_cut', 'volume_hold_rename_cut')
    quarantined = partial or case in ('volume_quarantine', 'volume_quarantine_wrong_manifest', 'volume_last_anchor_cut')
    if case in ('ctime_quarantine_partial', 'ctime_partial_rename_cut'):
        partial = True
    if partial or case in CTIME_PUBLICATION_REPLACEMENTS or case in CTIME_EVERY_PAYLOAD + ('ctime_refuse_size',):
        quarantined = True
    if case in RACE_CASES:
        quarantined = case not in RACE_ACTIVE
    recovery = case in VOLUME_RECOVERY

    cut = 'retention_after_directory_rename' if quarantined else 'retention_after_intent_sync'
    seed = subprocess.run([str(fixture), 'volume_recovery_seed' if recovery else 'crash_seed', str(root), cut] + ['unconverted'] * case.startswith('ctime_unconverted'), text=True, capture_output=True, timeout=180)
    (output / (case + '-seed.txt')).write_text(seed.stdout + seed.stderr)
    if seed.returncode or ('EVIDENCE RETENTION131 accepted_crash_cut=' + cut) not in seed.stdout.splitlines():
        raise ValueError('A failure to seed accepted TEST134 data is not a behavioral Red')

    def attrs(path):
        value = path.lstat()
        seconds, nanos = divmod(value.st_ctime_ns, 1_000_000_000)
        return dict(dev=value.st_dev, ino=value.st_ino, mode=stat.S_IMODE(value.st_mode), bytes=value.st_size,
                    ctime_s=seconds, ctime_ns=nanos, uid=value.st_uid, nlink=value.st_nlink)

    def inventory(directory):
        return {(p.stat().st_dev, p.stat().st_ino): sha(p) for p in directory.rglob('*') if p.is_file()}

    journal_path = root / 'NGG2Retention/journal.json'
    journal = json.loads(journal_path.read_bytes())
    assert canonical(journal) == journal_path.read_bytes()
    (row,) = [row for row in journal['directories'] if row['root'] == 'NGG2Cycles']
    assert len(journal['directories']) == (3 if recovery else 1)
    op = journal['operation_id']
    source = row['source_id']
    descriptor = root / 'NGG2Retention' / op / (source + '.json')
    plan = json.loads(descriptor.read_bytes())
    assert canonical(plan) == descriptor.read_bytes() and sha(descriptor) == row['plan_sha256']
    active = root / row['root'] / row['directory']
    retired = root / 'NGG2Retention/quarantine' / op / source
    src = retired if quarantined else active
    held = root / 'NGG2RetentionHeld' / op / source / 'payload'
    aside = root / 'NGG2RetentionHeld'
    keep = root / 'NGG2Cycles' / format(2, '032x')
    keep_bytes = inventory(keep)
    cur_dev = src.stat().st_dev
    assert cur_dev == root.stat().st_dev == plan['attributes']['dev']
    assert all(attrs(src / f['name']) == f['attributes'] for f in plan['files'])
    old_dev = cur_dev ^ 1
    existing = {f['name']: f for f in plan['files']}
    if partial:
        # Real unlink ordering may leave only session.json after both
        # publication witnesses have been consumed.
        assert sorted(existing)[-1] == 'session.json'
        for name in sorted(existing)[:-1]:
            (src / name).unlink()
    elif case == 'volume_extra':
        (src / 'unexpected.txt').write_bytes(b'extra owned data')
        (src / 'unexpected.txt').chmod(0o600)
    elif case == 'volume_changed_file':
        # Last file in ordinary order exercises refusal before reclaim touches any candidate.
        (src / 'session.json').chmod(0o400)
    elif case in ('volume_wrong_publication', 'volume_quarantine_wrong_manifest'):
        # Other run's authentic publication, under this run's accepted names.
        # Current-device stat of both candidate anchors can match the modeled
        # plan perfectly. Only their journal-bound content distinguishes them.
        for name in existing:
            if not (name.startswith('export-') or name.endswith('-published.json')):
                continue
            if case == 'volume_quarantine_wrong_manifest' and not name.startswith('export-'):
                continue
            pattern = 'export-*.json' if name.startswith('export-') else 'record-*-published.json'
            other, = keep.glob(pattern)
            target = src / name
            old_hash = sha(target)
            target.write_bytes(other.read_bytes())
            assert sha(target) != old_hash and target.stat().st_size == existing[name]['attributes']['bytes']
            existing[name]['attributes'] = attrs(target)
        assert any(n.startswith('export-') for n in existing) and any(n.endswith('-published.json') for n in existing)
    elif case in ('volume_altered_publication', 'volume_recovery_altered_session'):
        # One digit of a hash or an identity, on the same inode: still a well-formed
        # document of this run, and only its digest says that it is not the published one.
        def alter(target, change):
            value = json.loads(target.read_bytes())
            assert canonical(value) == target.read_bytes()
            change(value)
            assert canonical(value) != target.read_bytes() and len(canonical(value)) == target.stat().st_size
            target.write_bytes(canonical(value))

        def turn(value, key):
            value[key] = value[key][:-1] + ('0' if value[key][-1] != '0' else '1')
        if recovery:
            alter(src / 'session.json', lambda value: turn(value['provenance'], 'clock_id'))
        else:
            manifest, = src.glob('export-*.json')
            receipt, = src.glob('record-*-published.json')
            alter(manifest, lambda value: turn(value['images'][0], 'raw_sha256'))
            alter(receipt, lambda value: turn(value, 'previous'))
    # Model the historical timestamps without changing a production stat call.
    # The separate APFS lane measures genuine second/nanosecond and device drift
    # against the original accepted descriptor without rewriting any plan.
    ctime_masks = {}
    altered_payload = None
    if case in CTIME_CASES:
        raw = None
        if not partial:
            raw, = src.glob('*.rgba')
        if case in ('ctime_active_altered_raw', 'ctime_altered_raw_cut', 'ctime_unconverted_altered'):
            manifest, = src.glob('export-*.json')
            if case == 'ctime_unconverted_altered':
                # No picture is listed: the frame's own document names the digest.
                assert json.loads(manifest.read_bytes())['images'] == [] and not list(src.glob('*.png'))
                document, = src.glob('frame-*.json')
                published_image = json.loads(document.read_bytes())
            else:
                published_image, = json.loads(manifest.read_bytes())['images']
            assert sha(raw) == published_image['raw_sha256']
            data = bytearray(raw.read_bytes())
            data[0] ^= 1
            raw.write_bytes(data)
            assert raw.stat().st_size == existing[raw.name]['attributes']['bytes']
            assert sha(raw) == hashlib.sha256(data).hexdigest() != published_image['raw_sha256']
            altered_payload = raw.name
        if case in CTIME_PUBLICATION_REPLACEMENTS:
            pattern = CTIME_PUBLICATION_REPLACEMENTS[case]
            target, = src.glob(pattern)
            other, = keep.glob(pattern)
            expected_digest = sha(target)
            other_bytes = other.read_bytes()
            assert len(other_bytes) == existing[target.name]['attributes']['bytes']
            target.write_bytes(other_bytes)
            assert sha(target) == sha(other) != expected_digest
            altered_payload = target.name
        if case == 'ctime_refuse_size':
            with raw.open('ab') as out:
                out.write(b'X')
        if partial:
            altered_payload = 'session.json'
        if case in CTIME_EVERY_PAYLOAD:
            altered_names = [p.name for p in src.iterdir() if p.name == 'session.json'
                or p.suffix in ('.rgba', '.png') or p.name.startswith(('record-', 'frame-', 'export-'))]
            assert {'session.json', raw.name} <= set(altered_names) and len(altered_names) >= 5 + (case == 'ctime_verified_payloads')
        elif case == 'ctime_active_session' or partial:
            altered_names = ['session.json']
        elif case in CTIME_PUBLICATION_REPLACEMENTS:
            altered_names = [altered_payload]
        else:
            altered_names = [raw.name]
        for name in altered_names:
            saved = existing[name]['attributes']
            now = attrs(src / name)
            seconds = case not in CTIME_EVERY_PAYLOAD or name.endswith(('.rgba', '.png'))
            nanos = case != 'ctime_active_session'
            saved['ctime_s'] = now['ctime_s'] - int(seconds)
            saved['ctime_ns'] = (now['ctime_ns'] + int(nanos)) % 1_000_000_000
            assert saved['ctime_s'] >= 0
            fields = ('dev', 'ino', 'mode', 'bytes', 'ctime_s', 'ctime_ns', 'uid', 'nlink')
            delta = 1 | sum(1 << i for i, k in enumerate(fields) if now[k] != saved[k])
            expected_mask = 1 | (0x10 if seconds else 0) | (0x20 if nanos else 0)
            if case == 'ctime_refuse_size':
                expected_mask |= 8
            assert delta == expected_mask
            ctime_masks[name] = format(delta, '02x')
    race_args = []
    if case in RACE_CASES:
        if case == 'race_active_manifest':
            target, = src.glob('export-*.json')
        elif case == 'race_before_unlink':
            # The sorted plan starts with the manifest: the first unlink.
            target = src / plan['files'][0]['name']
            assert target.name.startswith('export-')
        elif case in ('race_read_receipt', 'race_active_receipt'):
            target, = src.glob('record-*-published.json')
        else:
            target, = src.glob('*.rgba')
        original_bytes = target.read_bytes()
        changed_bytes = (original_bytes + b'X' if case == 'race_unlink_size'
                         else bytes([original_bytes[0] ^ 1]) + original_bytes[1:])
        changed_hash = hashlib.sha256(changed_bytes).hexdigest()
        target_key = (cur_dev, target.stat().st_ino)
        assert sha(target) != changed_hash
        if case.startswith('race_read') or case in RACE_ACTIVE:
            # Force authentication on the old-device path. Swift will then
            # change actual bytes on the same inode between stat and read.
            existing[target.name]['attributes']['ctime_s'] -= 1
        race_args = [case, str(target)]
    for f in plan['files']:
        f['attributes']['dev'] = old_dev
    plan['attributes']['dev'] = old_dev
    descriptor.write_bytes(canonical(plan))
    row['plan_sha256'] = sha(descriptor)
    for sibling in journal['directories']:
        if sibling is row:
            continue
        assert recovery and sibling['root'] == 'NGG2RecoveryExports'
        path = descriptor.with_name(sibling['source_id'] + '.json')
        live = root / sibling['root'] / sibling['directory']
        checked = json.loads(path.read_bytes())
        assert canonical(checked) == path.read_bytes() and sha(path) == sibling['plan_sha256']
        assert checked['attributes']['dev'] == cur_dev and all(attrs(live / f['name']) == f['attributes'] for f in checked['files'])
        checked['attributes']['dev'] = old_dev
        for f in checked['files']:
            f['attributes']['dev'] = old_dev
        path.write_bytes(canonical(checked))
        sibling['plan_sha256'] = sha(path)
    journal_path.write_bytes(canonical(journal))
    before = inventory(src)
    if recovery:
        # All three representations belong to the run. Only the recovery
        # siblings have the publication, and they too have the old device.
        assert not list(src.glob('export-*.json')) and not list(src.glob('record-*-published.json'))
        before.update(inventory(root / 'NGG2RecoveryExports'))
    file_count = len(before)
    journal_hash = sha(journal_path)
    assert old_dev != cur_dev and file_count > 0
    point = 'retention_after_unlink' if case == 'ctime_altered_raw_cut' else None
    if case == 'volume_last_anchor_cut':
        # Ended between the last unlink and the removal of the directory.
        for path in list(src.iterdir()):
            path.unlink()
    elif case == SET_ASIDE_INTENT or case in SET_ASIDE_RENAMED:
        # Ended with the marker written, or with the directory moved as well.
        set_aside(root, journal, row, renamed=case in SET_ASIDE_RENAMED)
        marker, = held.parent.glob('hold-*')
        assert marker.is_dir() and not list(marker.iterdir())
        assert (held.is_dir(), retired.is_dir()) == ((True, False) if case in SET_ASIDE_RENAMED else (False, True))
        assert inventory(held if case in SET_ASIDE_RENAMED else retired) == before
    if point:
        stopped = subprocess.run([str(fixture), 'volume_interrupt', str(root), point], text=True, capture_output=True, timeout=180)
        (output / (case + '-interrupt.txt')).write_text(stopped.stdout + stopped.stderr)
        assert stopped.returncode == 0 and stopped.stdout.splitlines()[-2:] == [
            'EVIDENCE RETENTION134 cut=' + point, 'PASS TEST131 retention Spool volume_interrupt']
        assert sha(journal_path) == journal_hash and inventory(keep) == keep_bytes
        assert retired.is_dir() and (retired / altered_payload).is_file()
        assert sha(retired / altered_payload) == before[(cur_dev, (retired / altered_payload).stat().st_ino)]
    result = subprocess.run([str(fixture), 'volume_resume', str(root), 'progress' if case in VOLUME_PROGRESS + CTIME_PROGRESS + RACE_PROGRESS else 'refuse', *race_args], text=True, capture_output=True, timeout=180)
    (output / (case + '-resume.txt')).write_text(result.stdout + result.stderr)
    prefix = 'EVIDENCE RETENTION134 '
    evidence, = [json.loads(line[len(prefix):]) for line in result.stdout.splitlines() if line.startswith(prefix)]
    failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
    passes = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
    if expect_red:
        process_ok = result.returncode == 1 and failures == ['FAIL retention131_volume134_expected_recovery'] and not passes
    else:
        process_ok = result.returncode == 0 and not failures and passes == ['PASS TEST131 retention Spool volume_resume']
    if not process_ok:
        raise ValueError('Unexpected TEST134 actual Swift outcome: ' + result.stdout + result.stderr)
    assert inventory(keep) == keep_bytes
    all_files = inventory(root)
    surviving = {key for key, digest in before.items() if all_files.get(key) == digest}
    journal_preserved = journal_path.exists() and sha(journal_path) == journal_hash
    progressed = evidence['reason'] == 'none' and evidence['completed'] and evidence['admitted']
    refused = evidence['reason'] != 'none' and not evidence['completed'] and not evidence['admitted']
    # TEST174: a file of the accepted plan is the same file when everything but
    # its change time is.  The record of the run had been received before, so
    # what the file holds is not read again, and nothing is set aside.
    finished = (progressed and not journal_path.exists() and not active.exists() and not retired.exists() and not aside.exists()
                and not surviving and evidence['retired_runs'] == 1
                and evidence['retired_directories'] == len(journal['directories'])
                and evidence['retired_bytes'] == journal['status']['retired_bytes'])
    if case in RACE_CASES:
        injected = result.stdout.splitlines().count('EVIDENCE RETENTION136 injected=' + case)
        assert injected == (0 if case in RACE_UNREAD else 1)
        # The writer operates on the existing inode only. Check its new digest
        # offline, not just the fixture's success marker or the original bytes.
        changed_preserved = all_files.get(target_key) == changed_hash
        if case in RACE_PROGRESS:
            correct = finished and not changed_preserved
        else:
            correct = (refused and journal_preserved and changed_preserved and (retired / target.name).is_file())
    elif case in CTIME_PROGRESS + VOLUME_PROGRESS:
        correct = finished
    else:
        correct = refused and journal_preserved and surviving == before.keys()
    actual_red = (case in VOLUME_PROGRESS and refused and journal_preserved and surviving == before.keys()
                  and evidence['reason'] == ('retention_quarantine_diff_01' if quarantined else 'retention_active_diff_01'))
    if case in RACE_PROGRESS:
        actual_red = (refused and journal_preserved and changed_preserved
                      and evidence['reason'] == 'retention-remount-file-changed')
    qualified = (not correct and actual_red) if expect_red else correct
    summary = dict(case=case, fresh_process=True, cut=cut, legacy_device_modeled=True,
                   old_dev_differs=True, keep_preserved=True, file_count=file_count, surviving=len(surviving),
                   journal_preserved=journal_preserved, semantic_expectation_met=correct, interrupted_at=point,
                   set_aside=sum(p.stat().st_size for p in aside.rglob('*') if p.is_file()) if aside.exists() else 0, **evidence)
    if case in CTIME_CASES:
        summary.update(file_masks=ctime_masks, altered_payload=altered_payload)
    if case in RACE_CASES:
        summary.update(changed_inode_preserved=changed_preserved, changed_sha256=changed_hash)
    print('EVIDENCE RETENTION134 ' + json.dumps(summary, sort_keys=True))
    if not qualified:
        raise ValueError('Unexpected TEST134 semantic outcome: ' + json.dumps(summary))
    return dict(returncode=result.returncode, failures=failures, markers=passes, preconditions=[summary], qualified=qualified)



def same_device_case(fixture, root, output, case):
    """Use the original signed-off plan and real in-place changes on its own volume."""
    def run(label, *arguments):
        process = subprocess.run([str(fixture), *map(str, arguments)], text=True, capture_output=True, timeout=180)
        (output / (case + '-' + label + '.txt')).write_text(process.stdout + process.stderr)
        if process.returncode:
            raise ValueError(case + ' ' + label + ': ' + process.stdout + process.stderr)
        return process.stdout.splitlines()

    def files(path):
        return {f.name: (f.stat().st_ino, f.stat().st_size, sha(f)) for f in path.iterdir()}

    cut = 'retention_after_directory_rename'
    seed = run('seed', 'crash_seed', root, cut)
    assert 'EVIDENCE RETENTION131 accepted_crash_cut=' + cut in seed
    journal_path = root / 'NGG2Retention/journal.json'
    journal_hash = sha(journal_path)
    journal = json.loads(journal_path.read_bytes())
    row, = journal['directories']
    op, source = journal['operation_id'], row['source_id']
    retired = root / 'NGG2Retention/quarantine' / op / source
    held = root / 'NGG2RetentionHeld' / op / source / 'payload'
    descriptor = root / 'NGG2Retention' / op / (source + '.json')
    assert sha(descriptor) == row['plan_sha256']
    plan = json.loads(descriptor.read_bytes())
    device = retired.stat().st_dev
    assert device == plan['attributes']['dev'] == root.stat().st_dev
    assert all(f['attributes']['dev'] == device for f in plan['files'])
    keep = root / 'NGG2Cycles' / format(2, '032x')
    protected = files(keep)
    assert protected
    before = files(retired)
    manifest, = retired.glob('export-*.json')
    receipt, = retired.glob('record-*-published.json')
    raw, = retired.glob('*.rgba')
    published, = json.loads(manifest.read_bytes())['images']
    assert published['raw_sha256'] == sha(raw)
    arguments = []
    expected = dict(before)
    if case == 'same_device_time_only':
        # The phone of TEST173: between the plan and the unlink every file got a
        # new change time, by nobody of ours, and nothing else was different.
        arguments = [case, retired]
        target, name = raw, raw.name
    elif case == 'same_device_before_unlink':
        name = plan['files'][0]['name']
        target = retired / name
        arguments = ['race_before_unlink', target]
    else:
        target = raw
        name = raw.name
    original = target.read_bytes()
    modified = bytes([original[0] ^ 1]) + original[1:]
    if case == 'same_device_other_file':
        # The same bytes, size, mode and name, but not the file of the plan.
        target.with_name('copy').write_bytes(original)
        target.with_name('copy').chmod(0o600)
        target.with_name('copy').rename(target)
        assert target.stat().st_ino != before[name][0]
        expected = files(retired)
    elif case == 'same_device_second_link':
        (root / 'second-name').hardlink_to(target)
    elif case not in ('same_device_before_unlink', 'same_device_time_only'):
        target.write_bytes(modified)
        assert target.stat().st_ino == before[name][0]
        observed = target.stat()
        witness, = (f['attributes'] for f in plan['files'] if f['name'] == name)
        assert divmod(observed.st_ctime_ns, 1000000000) != (witness['ctime_s'], witness['ctime_ns'])
    progress = case not in SAME_DEVICE_REFUSED
    if case in ('same_device_held_resume', 'same_device_hold_size'):
        # An older version had moved it aside and was ended before its answer.
        cut = 'set_aside_by_build5058'
        slot = set_aside(root, journal, row)
        assert files(slot / 'payload') == dict(before, **{name: (before[name][0], len(modified), hashlib.sha256(modified).hexdigest())})
        assert sha(journal_path) == journal_hash and files(keep) == protected
    if case == 'same_device_hold_size':
        with (held / name).open('ab') as out:
            out.write(b'X')
        modified += b'X'
        expected[name] = (before[name][0], len(modified), hashlib.sha256(modified).hexdigest())
    lines = run('resume', 'volume_resume', root, 'progress' if progress else 'refuse', *arguments)
    assert lines[-1] == 'PASS TEST131 retention Spool volume_resume'
    if arguments:
        assert lines.count('EVIDENCE RETENTION136 injected=' + arguments[0]) == 1
    prefix = 'EVIDENCE RETENTION134 '
    outcome, = [json.loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    assert files(keep) == protected
    assert outcome['completed'] is progress and outcome['admitted'] is progress
    if progress:
        actual = {}
        assert outcome['reason'] == 'none' and not journal_path.exists() and not retired.exists()
        assert not (root / 'NGG2RetentionHeld').exists(), sorted(str(p) for p in (root / 'NGG2RetentionHeld').rglob('*'))
        assert outcome['retired_bytes'] == journal['status']['retired_bytes']
        assert outcome['retired_runs'] == 1 and outcome['retired_directories'] == 1
    else:
        # Another size, inode or link count is another file: everything stays, and the start is refused.
        actual = files(retired if retired.exists() else held)
        assert actual == expected and retired.exists() != held.exists()
        assert outcome['reason'].startswith(SAME_DEVICE_REFUSED[case]) and sha(journal_path) == journal_hash
    evidence = dict(case=case, same_device=True, fresh_process=True, interrupted_at=cut, keep_preserved=True,
                    survivors=len(actual), journal_preserved=journal_path.exists(), **outcome)
    print('EVIDENCE RETENTION138 ' + json.dumps(evidence, sort_keys=True))
    return dict(returncode=0, failures=[], markers=[lines[-1]], preconditions=[evidence], qualified=True)


def set_aside_case(fixture, root, output, case):
    """The folder of the phone: cleanings that had completed, and what they left."""
    def run(label, *arguments):
        process = subprocess.run([str(fixture), *map(str, arguments)], text=True, capture_output=True, timeout=180)
        (output / (case + '-' + label + '.txt')).write_text(process.stdout + process.stderr)
        if process.returncode:
            raise ValueError(case + ' ' + label + ': ' + process.stdout + process.stderr)
        return process.stdout.splitlines()

    def tree(base):
        return {p.relative_to(base).as_posix(): sha(p) if p.is_file() else None for p in base.rglob('*')}

    run('seed', 'crash_seed', root, 'retention_after_completion_sync')
    run('settle', 'volume_resume', root, 'progress')
    keep = root / 'NGG2Cycles' / format(2, '032x')
    receipt, = (root / 'NGG2RetentionOps').rglob('*.json')
    aside = root / 'NGG2RetentionHeld'
    aside.mkdir(mode=0o700)
    slots = []
    for index in range(14):
        # Two directories to a cleaning: the odd one of a pair must not keep the other.
        operation = format(0x174000 + index // 2, '032x')
        value = json.loads(receipt.read_bytes())
        value['operation_id'] = value['status']['operation_id'] = operation
        shard = root / 'NGG2RetentionOps' / operation[:2]
        shard.mkdir(mode=0o700, exist_ok=True)
        (shard / (operation + '.json')).write_bytes(canonical(value))
        (shard / (operation + '.json')).chmod(0o600)
        slot = aside / operation / (str(index % 2) + hashlib.sha256(str(index).encode()).hexdigest()[1:])
        slot.parent.mkdir(mode=0o700, exist_ok=True)
        slot.mkdir(mode=0o700)
        (slot / ('hold-1-' + 64 * 'a')).mkdir(mode=0o700)
        (slot / 'payload').mkdir(mode=0o700)
        for path in keep.iterdir():
            shutil.copyfile(path, slot / 'payload' / path.name)
            (slot / 'payload' / path.name).chmod(0o600)
        slots.append(slot)
    left = set()
    if case == 'set_aside_unproven':
        # Without the receipt of a completed cleaning, or of another form: a link,
        # a name that is not one of a run, a file with a second name, a marker that
        # is a file or holds something.
        def receipt_of(slot):
            return root / 'NGG2RetentionOps' / slot.parent.name[:2] / (slot.parent.name + '.json')
        receipt_of(slots[0]).unlink()
        value = json.loads(receipt_of(slots[2]).read_bytes())
        value['status'].update(state='closed', phase='none', reason='not_accepted')
        receipt_of(slots[2]).write_bytes(canonical(value))
        (slots[4] / 'payload').rename(root / 'elsewhere')
        (slots[4] / 'payload').symlink_to(root / 'elsewhere')
        (slots[6] / 'payload/somebody-elses.txt').write_bytes(b'not ours')
        (root / 'second-name').hardlink_to(slots[8] / 'payload/session.json')
        marker, = slots[10].glob('hold-*')
        marker.rmdir()
        marker.write_bytes(b'')
        marker, = slots[12].glob('hold-*')
        (marker / 'session.json').write_bytes(b'not empty')
        left = {*slots[:4], *slots[4:14:2]}
    others = {name: value for name, value in tree(root).items() if not name.startswith('NGG2RetentionHeld')}
    kept = {slot: tree(slot) for slot in left}
    if case == 'set_aside_interrupted':
        lines = run('interrupt', 'volume_interrupt', root, 'retention_after_discard')
        assert lines[-2:] == ['EVIDENCE RETENTION134 cut=retention_after_discard', 'PASS TEST131 retention Spool volume_interrupt']
        assert len(list(aside.glob('*/*/payload'))) == len(slots) - 1
    lines = run('resume', 'startup_only', root)
    assert lines[-1] == 'PASS TEST131 retention Spool startup_only'
    after = {name: value for name, value in tree(root).items() if not name.startswith('NGG2RetentionHeld')}
    assert after == others, 'the kept run, the receipts and the identities are untouched'
    remaining = set(aside.glob('*/*'))
    if remaining != left or aside.exists() != bool(left) or {p.name for p in aside.glob('*')} != {slot.parent.name for slot in left} or {slot: tree(slot) for slot in left} != kept:
        raise ValueError(case + ': set aside and still there: ' + str(sorted(p.name for p in remaining - left)))
    evidence = dict(case=case, set_aside_directories=len(slots), left=len(remaining), others_unchanged=True)
    print('EVIDENCE RETENTION174 ' + json.dumps(evidence, sort_keys=True))
    return dict(returncode=0, failures=[], markers=[lines[-1]], preconditions=[evidence], qualified=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-metadata-red', action='store_true')
    parser.add_argument('--startup-only', action='store_true', help='Run the six closed cold-start Spool cases only')
    parser.add_argument('--expect-startup-red', action='store_true', help='Require the one cold-start assertion failure on immutable build5008')
    parser.add_argument('--diagnostic-only', action='store_true')
    parser.add_argument('--expect-diagnostic-red', action='store_true')
    parser.add_argument('--volume-only', action='store_true')
    parser.add_argument('--expect-volume-red', action='store_true')
    args = parser.parse_args()
    if args.expect_volume_red and not args.volume_only:
        parser.error('--expect-volume-red requires --volume-only')
    if args.volume_only and any((args.diagnostic_only, args.expect_metadata_red, args.expect_startup_red, args.startup_only, args.expect_diagnostic_red)):
        parser.error('Volume recovery selector cannot be combined with historical selectors')
    if args.expect_diagnostic_red and not args.diagnostic_only:
        parser.error('--expect-diagnostic-red requires --diagnostic-only')
    if args.diagnostic_only and (args.startup_only or args.expect_startup_red or args.expect_metadata_red):
        parser.error('Diagnostic and earlier Red selectors are distinct')
    if args.expect_startup_red and not args.startup_only:
        parser.error('--expect-startup-red requires --startup-only')
    if args.expect_metadata_red and (args.startup_only or args.expect_startup_red):
        parser.error('Metadata and startup assertion Red selectors are distinct')
    if not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift unavailable; no semantic Spool assertion executed')
    native = args.upstream.resolve() / 'LoopCtrlUITests'
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source_dir = output / 'compiled-source'
    source_dir.mkdir()
    fixture = HERE / 'ngg2_retention131_spool_tests.swift'
    helper = HERE / 'ngg2_retention131_fixture_helpers.swift'
    recovery_helper = HERE / 'ngg2_retention131_recovery_fixture_helpers.swift'
    old_helper = HERE / 'ngg2_cycle_spool116_tests.swift'
    old_raw = old_helper.read_bytes()
    marker = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    if old_raw.count(marker) != 1:
        raise ValueError('Exact TEST116 helper boundary changed')
    rows, commands, compiled = {}, [], {}
    c_source_sha256, header_sha256 = {}, {}
    with tempfile.TemporaryDirectory(prefix='retention131-spool-') as temporary:
        stage = Path(temporary)
        types = (args.upstream / 'LoopCtrlKit/RPCTypes.swift').read_bytes().split(b'// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('Exact RPC types boundary changed')
        (stage / 'RPCTypes.swift').write_bytes(types[0])
        (stage / 'main.swift').write_bytes(old_raw.split(marker)[0] + helper.read_bytes() + recovery_helper.read_bytes() + fixture.read_bytes())
        sources = [stage / 'RPCTypes.swift', native / 'NG2CycleWire.swift', native / 'NG2CycleSpool.swift', stage / 'main.swift']
        for source in sources:
            if source.parent == native and source.read_bytes() != (HERE / 'ngg2' / source.name).read_bytes():
                raise ValueError('Installed production source differs: ' + source.name)
            shutil.copyfile(source, source_dir / source.name)
            compiled[source.name] = sha(source)
        (stage / 'Bridge.h').write_text('#include "NG2Controller.h"\n#include "NG2Ring.h"\n')
        shutil.copyfile(stage / 'Bridge.h', source_dir / 'Bridge.h')
        compiled['Bridge.h'] = sha(stage / 'Bridge.h')
        for header in sorted(native.rglob('*.h')):
            relative = header.relative_to(native).as_posix()
            destination = source_dir / 'headers' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(header, destination)
            header_sha256[relative] = sha(header)
        objects = []
        for index, relative in enumerate(NATIVE_C):
            source = native / relative
            repository_source = (HERE.parent.parent / 'tools/ring_native' / Path(relative).name
                                 if relative.startswith('NG2RingKernel/') else HERE / 'ngg2' / relative)
            if source.read_bytes() != repository_source.read_bytes():
                raise ValueError('Installed native C source differs: ' + relative)
            destination = source_dir / 'native-c' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            c_source_sha256[relative] = sha(source)
            obj = stage / ('native-' + str(index) + '.o')
            command = ['clang', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-I', str(native), '-c', str(source), '-o', str(obj)]
            result = subprocess.run(command, text=True, capture_output=True, timeout=180)
            commands.append(command)
            (output / ('c-' + str(index) + '-compile.txt')).write_text(result.stdout + result.stderr)
            if result.returncode:
                raise SystemExit('Native C compile failure is not assertion Red:\n' + result.stdout + result.stderr)
            objects.append(obj)
        compiler = subprocess.check_output(['swiftc', '--version'], text=True).strip()
        clang_version = subprocess.check_output(['clang', '--version'], text=True).strip()
        startup_flags = ([] if args.expect_startup_red or args.expect_metadata_red or args.expect_diagnostic_red
                         else ['-D', 'NG2_STARTUP_DISPOSITION132_GREEN'])
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', *startup_flags, '-Xcc', '-I' + str(native),
                   '-import-objc-header', str(stage / 'Bridge.h'), *map(str, sources), *map(str, objects), '-o', str(stage / 'fixture')]
        commands.append(command)
        result = subprocess.run(command, text=True, capture_output=True, timeout=600)
        (output / 'compile.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not assertion Red:\n' + result.stdout + result.stderr)
        shutil.copyfile(stage / 'fixture', source_dir / 'fixture.host')

        def run(case, *extras, label=None):
            result = subprocess.run([str(stage / 'fixture'), case, *map(str, extras)], text=True, capture_output=True, timeout=180)
            key = label or case
            (output / (key + '.txt')).write_text(result.stdout + result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            markers = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
            prefix = ('EVIDENCE RETENTION132 startup_published_continuous ' if args.startup_only
                      else 'EVIDENCE RETENTION131 canonical_session_changed ')
            preconditions = [line for line in result.stdout.splitlines() if line.startswith(prefix)]
            if args.expect_metadata_red:
                qualified = result.returncode == 1 and failures == [METADATA_RED_FAIL] and not markers and preconditions == [METADATA_RED_PRECONDITION]
            elif args.expect_startup_red:
                qualified = result.returncode == 1 and failures == [STARTUP_RED_FAIL] and not markers and preconditions == [STARTUP_RED_PRECONDITION]
            else:
                qualified = result.returncode == 0 and not failures and markers == ['PASS TEST131 retention Spool ' + case]
            rows[key] = dict(returncode=result.returncode, failures=failures, markers=markers, preconditions=preconditions, qualified=qualified)
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST131 Spool assertion outcome:\n' + result.stdout + result.stderr)

        def diagnostic(case, index):
            kind = case.removeprefix('diagnostic_')
            root = stage / ('diagnostic-' + str(index))
            def phase(name, argv):
                result = subprocess.run([str(stage / 'fixture'), *map(str, argv)], text=True, capture_output=True, timeout=180)
                (output / (case + '-' + name + '.txt')).write_text(result.stdout + result.stderr)
                lines = result.stdout.splitlines()
                evidence = [json.loads(line[len('EVIDENCE RETENTION133 '):]) for line in lines if line.startswith('EVIDENCE RETENTION133 ')]
                if len(evidence) != 1:
                    raise SystemExit('TEST133 requires exactly one measured '+name+' evidence row:\n'+result.stdout+result.stderr)
                return result, dict(returncode=result.returncode, failures=[line for line in lines if line.startswith('FAIL ')],
                    markers=[line for line in lines if line.startswith('PASS ')], evidence=evidence[0])
            seed_result, seed = phase('seed', ['diagnostic_seed', root, kind])
            evidence = seed['evidence']
            keys = ('dev', 'ino', 'mode', 'bytes', 'ctime_s', 'ctime_ns', 'uid', 'nlink')
            before, after = evidence['before'], evidence['after']
            if set(before) != set(keys) or set(after) != set(keys) or any(type(v) is not int for d in (before, after) for v in d.values()):
                raise SystemExit('TEST133 measured attribute evidence shape invalid')
            expected_mask = sum(1 << i for i,key in enumerate(keys) if (kind == 'file_ctime' or i < 3) and before[key] != after[key])
            valid_mask = expected_mask in (0x10, 0x20, 0x30) if kind == 'file_ctime' else expected_mask == 0x04
            expected_code = 'retention_' + ('file' if kind == 'file_ctime' else kind) + '_diff_' + format(expected_mask,'02x')
            seed_ok = (seed_result.returncode == 0 and not seed['failures'] and seed['markers'] == ['PASS TEST131 retention Spool diagnostic_seed']
                and evidence['phase'] == 'seed' and evidence['kind'] == kind and evidence['accepted'] is True and evidence['payload_unchanged'] is True
                and valid_mask and evidence['mask'] == expected_mask and evidence['expected_code'] == expected_code
                and evidence['cut'] == ('retention_after_intent_sync' if kind == 'active' else 'retention_after_directory_rename'))
            if not seed_ok:
                raise SystemExit('TEST133 seed setup failure is not assertion Red:\n'+seed_result.stdout+seed_result.stderr)
            result, resume = phase('resume', [case, root] + (['--legacy-diagnostic'] if args.expect_diagnostic_red else []))
            current = resume['evidence']
            matched = (current['phase'] == 'resume' and current['kind'] == kind
                       and current['mask'] == expected_mask and current['expected_code'] == expected_code)
            preserved = (matched and current['new_source_blocked'] is True and current.get('originals_preserved') is True
                         and current['accepted_journal_preserved'] is True)
            if args.expect_diagnostic_red:
                qualified = (preserved and result.returncode == 1 and resume['failures'] == ['FAIL retention131_diagnostic133_'+kind+'_fixed_condition']
                    and not resume['markers'] and current['observed_code'] == 'retention-changed')
            elif kind == 'file_ctime':
                qualified = (matched and result.returncode == 0 and not resume['failures']
                    and resume['markers'] == ['PASS TEST131 retention Spool '+case] and current['observed_code'] == 'no_error'
                    and current['new_source_blocked'] is False and current['accepted_journal_preserved'] is False
                    and current['keep_preserved'] is True and current['reclaimed_verified_unchanged_source'] is True)
            else:
                qualified = (preserved and result.returncode == 0 and not resume['failures']
                    and resume['markers'] == ['PASS TEST131 retention Spool '+case] and current['observed_code'] == expected_code)
            rows[case] = dict(returncode=result.returncode, failures=[] if not args.expect_diagnostic_red else resume['failures'],
                markers=resume['markers'], preconditions=[evidence,current], qualified=qualified, seed=seed, resume=resume,
                expected_mask=expected_mask, expected_code=expected_code, measured_bit_order=list(keys), fresh_process=True)
            print(seed_result.stdout, end=''); print(result.stdout,end='')
            if not qualified:
                raise SystemExit('Wrong TEST133 diagnostic assertion outcome:\n'+result.stdout+result.stderr)

        if args.expect_diagnostic_red and sha(native / 'NG2CycleSpool.swift') != DIAGNOSTIC_BASELINE_SPOOL_SHA:
            raise ValueError('Diagnostic assertion Red requires immutable published build5010 Spool')
        if args.expect_volume_red and sha(native / 'NG2CycleSpool.swift') != VOLUME_BASELINE:
            raise ValueError('Volume assertion Red requires immutable build5011')
        if args.diagnostic_only or args.volume_only:
            pass
        elif args.expect_startup_red:
            if sha(native / 'NG2CycleSpool.swift') != STARTUP_BASELINE_SPOOL_SHA:
                raise ValueError('Startup assertion Red requires immutable build5008 Spool')
            run(STARTUP_RED_CASE)
        elif args.expect_metadata_red:
            if sha(native / 'NG2CycleSpool.swift') != METADATA_BASELINE_SPOOL_SHA:
                raise ValueError('Metadata assertion Red requires immutable pre-fix Spool')
            run('canonical_session_changed')
        else:
            for case in STARTUP_CASES if args.startup_only else CASES + STARTUP_CASES:
                run(case)
        if args.volume_only or not (args.expect_metadata_red or args.startup_only or args.diagnostic_only):
            for case in (VOLUME_RED_CASES if args.expect_volume_red else VOLUME_CASES):
                rows[case] = volume_case(stage / 'fixture', stage / case, output, case, args.expect_volume_red)
        if not (args.expect_metadata_red or args.startup_only or args.diagnostic_only or args.volume_only):
            for case in CTIME_CASES + RACE_CASES:
                rows[case] = volume_case(stage / 'fixture', stage / case, output, case, False)
            for case in SAME_DEVICE_CASES:
                rows[case] = same_device_case(stage / 'fixture', stage / case, output, case)
            for case in SET_ASIDE_CASES:
                rows[case] = set_aside_case(stage / 'fixture', stage / case, output, case)
        if args.diagnostic_only or (not args.expect_metadata_red and not args.startup_only and not args.volume_only):
            for index, case in enumerate(DIAGNOSTIC_CASES):
                diagnostic(case, index)
        for index, cut in enumerate(() if args.expect_metadata_red or args.startup_only or args.diagnostic_only or args.volume_only else CUTS):
            root = stage / ('fresh-' + str(index))
            run('crash_seed', root, cut, label='seed-' + cut)
            run('crash_resume', root, cut, label='resume-' + cut)
        for index, cut in enumerate(() if args.expect_metadata_red or args.startup_only or args.diagnostic_only or args.volume_only else STAGE_CUTS):
            root = stage / ('unaccepted-' + str(index))
            run('stage_seed', root, cut, label='stage-seed-' + cut)
            run('stage_resume', root, cut, label='stage-resume-' + cut)
    receipt = dict(set_aside_declared_cases=list(SET_ASIDE_CASES), same_device_declared_cases=list(SAME_DEVICE_CASES), race_declared_cases=list(RACE_CASES), ctime_declared_cases=list(CTIME_CASES), volume_assertion_red=args.expect_volume_red, volume_only=args.volume_only,
        volume_declared_cases=list(VOLUME_CASES), volume_baseline_spool_sha256=VOLUME_BASELINE, diagnostic_assertion_red=args.expect_diagnostic_red, diagnostic_only=args.diagnostic_only,
        diagnostic_declared_cases=list(DIAGNOSTIC_CASES), diagnostic_baseline_spool_sha256=DIAGNOSTIC_BASELINE_SPOOL_SHA,
        schema='test131-retention-spool-v1', compiler=compiler, clang_version=clang_version, cases=rows,
        metadata_assertion_red=args.expect_metadata_red, startup_assertion_red=args.expect_startup_red, startup_only=args.startup_only,
        startup_disposition_green=bool(startup_flags),
        startup_probe_entrypoint=('testStartupUnpublishedRunIDs' if startup_flags else 'testUnpublishedRunIDs'),
        c_source_sha256=c_source_sha256, header_sha256=header_sha256,
        declared_cases=list(CASES), fresh_process_cuts=list(CUTS), unaccepted_process_cuts=list(STAGE_CUTS), native_sha256={name: sha(native / name) for name in ('NG2CycleWire.swift', 'NG2CycleSpool.swift')},
        startup_declared_cases=list(STARTUP_CASES), startup_red_case=STARTUP_RED_CASE if args.expect_startup_red else None,
        fixture_sha256=sha(fixture), helper_sha256=sha(helper), recovery_helper_sha256=sha(recovery_helper), helper116_sha256=sha(old_helper),
        checker_sha256=sha(Path(__file__).resolve()), compiled_source_sha256=compiled, compile_commands=commands,
        device_test='not_run', historical_world_cases_executed=False,
        limitation='Actual Swift/filesystem procedural publication records; no iPhone acceptance or gameplay input.')
    receipt_name = ('retention-volume-red134-evidence.json' if args.expect_volume_red else
                    'retention-volume-spool134-evidence.json' if args.volume_only else
                    'retention-diagnostic-red133-evidence.json' if args.expect_diagnostic_red else
                    'retention-diagnostic-spool133-evidence.json' if args.diagnostic_only else
                    'retention-startup-red132-evidence.json' if args.expect_startup_red else
                    'retention-metadata-red131-evidence.json' if args.expect_metadata_red else
                    'retention-startup-spool132-evidence.json' if args.startup_only else 'retention-spool131-evidence.json')
    (output / receipt_name).write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
