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
CASES = ('published_keep', 'full_namespace', 'unknown_preserved', 'campaign_keep', 'campaign_unpublished',
         'campaign_broken', 'consumed_uncreated', 'close_unknown', 'recovery_publication',
         'multiple_publications', 'recovery_unpublished', 'changed_metadata', 'changed_namespace', 'unresolved_keep', 'metadata_only', 'legacy_disarmed')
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
    args = parser.parse_args()
    if not shutil.which('swiftc'):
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
        compiler = subprocess.check_output(['swiftc', '--version'], text=True).strip()
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', *map(str, sources), '-o', str(stage / 'fixture')]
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
            qualified = result.returncode == 0 and not failures and markers == ['PASS TEST131 retention Spool ' + case]
            rows[key] = dict(returncode=result.returncode, failures=failures, markers=markers, qualified=qualified)
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST131 Spool assertion outcome:\n' + result.stdout + result.stderr)

        for case in CASES:
            run(case)
        for index, cut in enumerate(CUTS):
            root = stage / ('fresh-' + str(index))
            run('crash_seed', root, cut, label='seed-' + cut)
            run('crash_resume', root, cut, label='resume-' + cut)
        for index, cut in enumerate(STAGE_CUTS):
            root = stage / ('unaccepted-' + str(index))
            run('stage_seed', root, cut, label='stage-seed-' + cut)
            run('stage_resume', root, cut, label='stage-resume-' + cut)
    receipt = dict(schema='test131-retention-spool-v1', compiler=compiler, cases=rows,
        declared_cases=list(CASES), fresh_process_cuts=list(CUTS), unaccepted_process_cuts=list(STAGE_CUTS), native_sha256={name: sha(native / name) for name in ('NG2CycleWire.swift', 'NG2CycleSpool.swift')},
        fixture_sha256=sha(fixture), helper_sha256=sha(helper), recovery_helper_sha256=sha(recovery_helper), helper116_sha256=sha(old_helper),
        checker_sha256=sha(Path(__file__).resolve()), compiled_source_sha256=compiled, compile_commands=commands,
        device_test='not_run', historical_world_cases_executed=False,
        limitation='Actual Swift/filesystem procedural publication records; no iPhone acceptance or gameplay input.')
    (output / 'retention-spool131-evidence.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
