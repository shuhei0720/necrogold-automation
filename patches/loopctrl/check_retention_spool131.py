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
CASES = ('published_keep', 'full_namespace', 'unknown_preserved', 'campaign_keep', 'campaign_unpublished',
         'campaign_broken', 'consumed_uncreated', 'close_unknown', 'recovery_publication',
         'multiple_publications', 'recovery_unpublished', 'changed_metadata', 'changed_namespace', 'unresolved_keep', 'metadata_only', 'legacy_disarmed', 'canonical_session_changed')
STARTUP_CASES = ('startup_published_continuous', 'startup_recovery_publication', 'startup_invalid_metadata',
                 'startup_unpublished_unknown', 'startup_namespace_failure', 'startup_explicit_recovery')
STAGE_CUTS = ('retention_after_active_sync', 'retention_after_plan_sync', 'retention_after_closed_sync')
CUTS = ('retention_after_intent_sync', 'retention_after_tombstones_sync',
        'retention_after_directory_rename', 'retention_after_unlink',
        'retention_before_directory_unlink', 'retention_after_directory_unlink',
        'retention_after_completion_sync')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-metadata-red', action='store_true')
    parser.add_argument('--startup-only', action='store_true', help='Run the six closed cold-start Spool cases only')
    parser.add_argument('--expect-startup-red', action='store_true', help='Require the one cold-start assertion failure on immutable build5008')
    args = parser.parse_args()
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
        startup_flags = ([] if args.expect_startup_red or args.expect_metadata_red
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

        if args.expect_startup_red:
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
        for index, cut in enumerate(() if args.expect_metadata_red or args.startup_only else CUTS):
            root = stage / ('fresh-' + str(index))
            run('crash_seed', root, cut, label='seed-' + cut)
            run('crash_resume', root, cut, label='resume-' + cut)
        for index, cut in enumerate(() if args.expect_metadata_red or args.startup_only else STAGE_CUTS):
            root = stage / ('unaccepted-' + str(index))
            run('stage_seed', root, cut, label='stage-seed-' + cut)
            run('stage_resume', root, cut, label='stage-resume-' + cut)
    receipt = dict(schema='test131-retention-spool-v1', compiler=compiler, clang_version=clang_version, cases=rows,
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
    receipt_name = ('retention-startup-red132-evidence.json' if args.expect_startup_red else
                    'retention-metadata-red131-evidence.json' if args.expect_metadata_red else
                    'retention-startup-spool132-evidence.json' if args.startup_only else 'retention-spool131-evidence.json')
    (output / receipt_name).write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
