#!/usr/bin/env python3
"""Stored runs through the app's own Runtime: what is kept, cleaned up and refused.

    python3 check_stored_runs.py UPSTREAM OUTPUT [--only SUITE ...]

UPSTREAM is the checkout both patches were applied to.  Each suite is one host
program: its fixture files in this order as ``main.swift``, the app's Runtime,
spool and exporter as they are, and faked screen, touches and foreground.  A
case passes when it ends with 0, prints no ``FAIL`` line and one ``PASS`` line
with its own name.  Neither a phone nor the game is involved.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import tempfile

import check_ngg2 as shared

HERE = Path(__file__).resolve().parent
HELPERS_END = 'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
# suite: its fixture files after the helpers of the spool suite (None: without them), its cases
SUITES = {
    'admission': (None, ('ngg2_storage_admission127_tests.swift',), (
        'namespace_count', 'namespace_collision', 'space_insufficient', 'support_missing',
        'namespace_invalid', 'paused_refusal', 'missing_namespace_allowed')),
    'retention': (True, ('ngg2_retention131_fixture_helpers.swift', 'ngg2_retention131_recovery_fixture_helpers.swift',
                         'ngg2_retention131_runtime_tests.swift'), (
        'published_cleanup', 'stream_busy', 'legacy_return', 'reader_return', 'exclusive_return', 'capture_return',
        'exporter_return', 'current_published', 'current_unpublished', 'multi_publication', 'earlier_kind', 'resolver_close',
        'retain_transient', 'retain_persistent', 'terminal_trace', 'startup_failed', 'startup_pending',
        'startup_exclusive', 'startup_validation', 'startup_transient', 'main_return', 'cancel_io', 'owner_loss',
        'deadline_before_worker', 'seen_preserved', 'poisoned_preserved')),
}
INSTALLED = ('NG2Runtime.swift', 'NG2CycleSpool.swift', 'NG2CycleExport.swift')
BRIDGE = ''.join('#include "%s"\n' % name for name in ('NG2Controller.h', 'NG2Ring.h', 'ngg2_runtime_scene_fixtures.h'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main_file(suite):
    helpers, files, _ = SUITES[suite]
    text = ''.join((HERE / name).read_text() for name in files)
    if helpers:
        spool = (HERE / 'ngg2_cycle_spool116_tests.swift').read_text()
        if spool.count(HELPERS_END) != 1:
            raise SystemExit('ngg2_cycle_spool116_tests.swift: the end of its helpers is not found once')
        text = spool.split(HELPERS_END)[0] + text
    return text


def programs(upstream, stage, output, suites):
    """One executable per suite, all on the same C objects and the same product sources."""
    native = upstream / 'LoopCtrlUITests'
    objects = shared.native_objects(upstream, stage)
    (stage / 'RPCTypes.swift').write_text(shared.rpc_types(upstream))
    (stage / 'Bridge.h').write_text(BRIDGE)
    # What only a check can ask or set stands behind the Runtime, as in check_ngg2.py.
    runtime = stage / 'NG2Runtime.swift'
    runtime.write_text((native / 'NG2Runtime.swift').read_text() + (HERE / 'ngg2_runtime_host.swift').read_text())
    scenes = HERE / 'ngg2_runtime_scene_fixtures.c'
    objects[scenes.name] = stage / 'scenes.o'
    shared.build(['clang', '-std=c11', '-O2', '-I', native, '-I', HERE, '-c', scenes, '-o', objects[scenes.name]], output, scenes.stem)

    def one(suite):
        folder = stage / suite; folder.mkdir()
        (folder / 'main.swift').write_text(main_file(suite))
        shared.build(['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I' + str(native), '-Xcc', '-I' + str(HERE),
                      '-import-objc-header', stage / 'Bridge.h', stage / 'RPCTypes.swift',
                      *(native / name for name in ('NG2Ticket.swift', 'NG2Raster.swift', 'NG2CycleWire.swift', *INSTALLED[1:])),
                      HERE / 'ngg2_runtime_fakes.swift', runtime, folder / 'main.swift', *objects.values(),
                      '-o', folder / 'tests'], output, suite, 900)
        return folder / 'tests'

    with ThreadPoolExecutor(max(1, min(3, (os.cpu_count() or 1) - 1))) as pool:
        return dict(zip(suites, pool.map(one, suites)))


def one_case(program, output, suite, case, *arguments):
    label = '%s/%s' % (suite, case)
    done = shared.run([program, case, *arguments], output, '%s-%s' % (suite, case), 600)
    lines = done.stdout.splitlines()
    passed = [line for line in lines if line.startswith('PASS ')]
    good = (done.returncode == 0 and not any(line.startswith('FAIL ') for line in lines)
            and len(passed) == 1 and passed[0].split()[-1] == case)
    print('CASE %s %s%s' % (label, 'PASS' if good else 'FAIL',
                            '' if good else ' exit %s\n%s' % (done.returncode, (done.stdout + done.stderr)[-2000:])), flush=True)
    return label, good


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--only', nargs='+', choices=SUITES, default=list(SUITES))
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for name in INSTALLED:
        if (upstream / 'LoopCtrlUITests' / name).read_bytes() != (HERE / 'ngg2' / name).read_bytes():
            raise SystemExit('the installed source is not the product: ' + name)
    rows = []
    with tempfile.TemporaryDirectory(prefix='stored-runs-') as temporary:
        stage = Path(temporary)
        built = programs(upstream, stage, output, args.only)
        for suite in args.only:
            for case in SUITES[suite][2]:
                files = stage / ('files-%s-%s' % (suite, case))
                rows.append(one_case(built[suite], output, suite, case, files))
    receipt = dict(schema='stored-runs-v1', cases={name: {'qualified': good} for name, good in rows}, device_test='not_run',
                   source_sha256={name: sha((HERE / 'ngg2' / name).read_bytes()) for name in INSTALLED})
    (output / 'stored-runs-evidence.json').write_text(json.dumps(receipt, indent=2) + '\n')
    failed = [name for name, good in rows if not good]
    if failed:
        raise SystemExit('stored runs: %d failed: %s' % (len(failed), ', '.join(failed)))
    print('PASS stored runs, %d cases' % len(rows))


if __name__ == '__main__':
    main()
