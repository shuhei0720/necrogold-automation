#!/usr/bin/env python3
"""Private immutable5008 actual-FS diagnostic; no expected Red or latency assertion."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time

BASELINE = 'f61c34d453788a9bef51db905de7935fcc596df6'
SPOOL_SHA = 'bdf56ed7d09f4c99c290741211e6be1887ab66625467f62164f8714954bac4f5'
NATIVE_C = ('NG2Ring.c', 'NG2RingKernel/observe.c', 'NG2RingKernel/icon.c', 'NG2RingKernel/word.c')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline_driver', type=Path)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--process-timeout', type=int, default=1200,
                        help='Infrastructure cancellation limit only; timeout is inconclusive, never semantic Red')
    args = parser.parse_args()
    if platform.system() != 'Darwin' or not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Mac Swift/FS unavailable; no diagnostic assertion executed')
    baseline, upstream, output = (p.resolve() for p in (args.baseline_driver, args.upstream, args.output))
    if subprocess.check_output(['git', '-C', str(baseline), 'rev-parse', 'HEAD'], text=True).strip() != BASELINE:
        raise ValueError('Private diagnostic requires immutable published baseline checkout')
    here, native = baseline / 'patches/loopctrl', upstream / 'LoopCtrlUITests'
    manifest = json.loads((here / 'ngg2-manifest.json').read_bytes())
    expected = {**{name: row['patched_sha256'] for name, row in manifest['files'].items()},
                **{name: row['sha256'] for name, row in manifest['additions'].items()}}
    actual = {name: sha(upstream / name) for name in expected}
    if len(expected) != 37 or actual != expected or sha(native / 'NG2CycleSpool.swift') != SPOOL_SHA:
        raise ValueError('Installed all37 native source binding differs from immutable build5008')
    output.mkdir(parents=True, exist_ok=True)
    source_dir = output / 'compiled-source'
    source_dir.mkdir()
    fixture = Path(__file__).with_name('ngg2_retention_scale132.swift')
    helpers = [here / 'ngg2_cycle_spool116_tests.swift', here / 'ngg2_retention131_fixture_helpers.swift',
               here / 'ngg2_retention131_recovery_fixture_helpers.swift']
    old_raw = helpers[0].read_bytes()
    marker = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    if old_raw.count(marker) != 1:
        raise ValueError('Exact immutable TEST116 helper boundary changed')
    rows, commands, compiled, c_source_sha256, header_sha256 = {}, [], {}, {}, {}
    compiler = subprocess.check_output(['swiftc', '--version'], text=True).strip()
    clang_version = subprocess.check_output(['clang', '--version'], text=True).strip()
    with tempfile.TemporaryDirectory(prefix='private-retention-scale132-') as temporary:
        stage = Path(temporary)
        types = (upstream / 'LoopCtrlKit/RPCTypes.swift').read_bytes().split(b'// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('Exact immutable RPC types boundary changed')
        (stage / 'RPCTypes.swift').write_bytes(types[0])
        (stage / 'main.swift').write_bytes(old_raw.split(marker)[0] + helpers[1].read_bytes()
                                         + helpers[2].read_bytes() + fixture.read_bytes())
        sources = [stage / 'RPCTypes.swift', native / 'NG2CycleWire.swift', native / 'NG2CycleSpool.swift', stage / 'main.swift']
        for source in sources:
            shutil.copyfile(source, source_dir / source.name)
            compiled[source.name] = sha(source)
        shutil.copyfile(fixture, source_dir / fixture.name)
        shutil.copyfile(Path(__file__), source_dir / Path(__file__).name)
        for helper in helpers:
            shutil.copyfile(helper, source_dir / helper.name)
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
            source, obj = native / relative, stage / ('native-' + str(index) + '.o')
            destination = source_dir / 'native-c' / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            c_source_sha256[relative] = sha(source)
            command = ['clang', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-I', str(native),
                       '-c', str(source), '-o', str(obj)]
            commands.append(command)
            result = subprocess.run(command, text=True, capture_output=True, timeout=180)
            (output / ('c-' + str(index) + '-compile.txt')).write_text(result.stdout + result.stderr)
            if result.returncode:
                raise SystemExit('Native C compile failure is not semantic Red:\n' + result.stdout + result.stderr)
            objects.append(obj)
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I' + str(native),
                   '-import-objc-header', str(stage / 'Bridge.h'), *map(str, sources), *map(str, objects), '-o', str(stage / 'fixture')]
        commands.append(command)
        result = subprocess.run(command, text=True, capture_output=True, timeout=600)
        (output / 'compile.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not semantic Red:\n' + result.stdout + result.stderr)
        shutil.copyfile(stage / 'fixture', source_dir / 'fixture.host')
        transaction = stage / 'private-transaction'
        for case in ('scale_seed', 'scale_resume'):
            command = [str(stage / 'fixture'), case, str(transaction)]
            started = time.monotonic_ns()
            timed_out = False
            try:
                result = subprocess.run(command, text=True, capture_output=True, timeout=args.process_timeout)
                stdout, stderr, code = result.stdout, result.stderr, result.returncode
            except subprocess.TimeoutExpired as error:
                def decode(value):
                    return value.decode(errors='replace') if isinstance(value, bytes) else value or ''
                stdout, stderr, code = decode(error.stdout), decode(error.stderr), None
                timed_out = True
            (output / (case + '.txt')).write_text(stdout + stderr)
            metrics = [json.loads(line.removeprefix('METRICS RETENTION132_SCALE ')) for line in stdout.splitlines()
                       if line.startswith('METRICS RETENTION132_SCALE ')]
            failures = [line for line in stdout.splitlines() if line.startswith('FAIL ')]
            markers = [line for line in stdout.splitlines() if line.startswith('PASS ')]
            source_failures = [row for row in metrics if row.get('event') in ('source_failure', 'cut_observation_failed')]
            qualified = code == 0 and not failures and markers == ['PASS TEST132 retention scale ' + case]
            rows[case] = dict(command=command, returncode=code, elapsed_ns=time.monotonic_ns() - started,
                              infrastructure_timeout=timed_out, metrics=metrics, failures=failures, markers=markers,
                              source_failures=source_failures, completed_as_expected=qualified)
            print(stdout, end='')
            if not qualified:
                break
    completed = len(rows) == 2 and all(row['completed_as_expected'] for row in rows.values())
    outcome = ('completed' if completed else 'infrastructure_timeout_inconclusive'
               if any(row['infrastructure_timeout'] for row in rows.values()) else 'source_failure'
               if any(row['source_failures'] for row in rows.values()) else 'assertion_or_process_failure')
    receipt = dict(schema='test132-private-retention-scale-v1', diagnostic_outcome=outcome,
                   baseline_code=BASELINE, native_source_sha256=actual, compiler=compiler, clang_version=clang_version,
                   cases=rows, process_timeout_seconds=args.process_timeout, latency_assertion=False,
                   expected_source_runs=128, expected_source_files=12885, procedural_raw_bytes=128 * 896 * 414 * 4,
                   expected_seed_unlinks=257, expected_resume_unlinks=12885 - 257,
                   fixture_sha256=sha(fixture), checker_sha256=sha(Path(__file__)),
                   helper_sha256={p.name: sha(p) for p in helpers}, compiled_source_sha256=compiled,
                   c_source_sha256=c_source_sha256, header_sha256=header_sha256, compile_commands=commands,
                   product_instrumented=False, fsync_calls='not_instrumented', expected_red=False,
                   device_test='not_run', raw_artifacts_included=False,
                   limitation='Actual Mac procedural filesystem scale diagnostic; no iPhone storage latency or device-data reproduction.')
    (output / 'retention-scale132-evidence.json').write_text(json.dumps(receipt, indent=2) + '\n')
    if any(path.suffix in ('.rgba', '.png') for path in output.rglob('*')):
        raise ValueError('Diagnostic artifact must never contain raster files')
    print('DIAGNOSTIC RETENTION132_SCALE ' + outcome)
    if not completed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
