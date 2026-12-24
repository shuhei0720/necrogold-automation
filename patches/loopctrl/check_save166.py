#!/usr/bin/env python3
"""TEST166: a finished run is written down while the next one is played.

    python3 check_save166.py UPSTREAM OUTPUT

UPSTREAM is the checkout both patches were applied to.  One host program is
built from its files: the production Runtime, spool, exporter, loop driver and
store on the campaign world of TEST116, with faked screen, touches and
foreground (ngg2_save166_tests.swift).  It is neither a phone nor the game:
whether the saving delays a beat is measured on the iPhone.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

import check_loop165 as loop
import check_runtime115 as stages
import check_runtime116 as world
import check_runtime_cycle094 as shared

HERE = Path(__file__).resolve().parent
CASES = ('quota', 'alpha', 'limited', 'parallel', 'crack_pictures', 'during_play', 'refused_next', 'loop')
SWITCHES = ('NG2_RUNTIME_HOST_TEST', 'NG2_CYCLE_TEST094', 'NG2_PREPARATION_TEST058_GREEN',
            'NG2_IRREGULAR_TEST110_GREEN', 'NG2_RESTART_YIELD_TEST112_GREEN')


def fixture_source():
    """The declarations of the TEST116 fixture, unchanged, and this test's own cases."""
    source, boundary = world.fixture_source(), '\nlet root116 = '
    if source.count(boundary) != 1:
        raise ValueError('Exact unchanged TEST116 executable boundary differs')
    return source.split(boundary)[0] + '\n' + (HERE / 'ngg2_save166_tests.swift').read_text()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    native, kit = upstream / 'LoopCtrlUITests', upstream / 'LoopCtrlKit'
    production = [native / 'NG2Ticket.swift', native / 'NG2Raster.swift', *(native / name for name in shared.HELPERS),
                  native / 'NG2Runtime.swift', kit / 'NG2LoopStore.swift', native / 'NG2LoopDriver.swift']
    for path in production:
        if path.read_bytes() != (HERE / 'ngg2' / path.name).read_bytes():
            raise ValueError('Installed production source differs: ' + path.name)
    types = (kit / 'RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2:
        raise ValueError('Exact RPCTypes auth boundary changed')
    cases, failures = {}, []
    with tempfile.TemporaryDirectory(prefix='save166-') as temporary:
        stage = Path(temporary)
        (stage / 'RPCTypes.swift').write_text(types[0])
        (stage / 'main.swift').write_text(fixture_source())
        stages.stage_files(native, stage)
        import generate_upper112_pixels as upper_pixels
        upper_pixels.generate(stage / 'runtime112_upper_shop.h', output / 'upper-generation.json')
        sources = [native / name for name in shared.NATIVE] + [HERE / name for name in (
            'ngg2_runtime_scene_fixtures.c', 'ngg2_cycle_runtime_fixture.c', 'ngg2_runtime110_fixture.c',
            'ngg2_runtime112_upper_fixture.c', 'ngg2_runtime114_current_fixture.c', 'ngg2_runtime115_fixture.c',
            'ngg2_runtime115_begin_fixture.c')] + [stage / 'pause.c']
        objects = [stage / ('native-%d.o' % index) for index in range(len(sources))]
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(loop.compile_or_exit, ['clang', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off',
                *(['-Dng2_controller_begin=' + stages.CONTROLLER_BEGIN_ALIAS] if path.name == 'NG2Controller.c' else []),
                '-I', native, '-I', HERE, '-I', stage, '-c', path, '-o', target], output, 'c-%d-compile' % index)
                    for index, (path, target) in enumerate(zip(sources, objects))]
            for job in jobs:
                job.result()
        loop.compile_or_exit(['swiftc', '-Onone', '-swift-version', '5', *(part for name in SWITCHES for part in ('-D', name)),
            '-Xcc', '-I' + str(native), '-Xcc', '-I' + str(HERE), '-import-objc-header', stage / 'Bridge.h',
            stage / 'RPCTypes.swift', *production, HERE / 'ngg2_runtime_fakes.swift', stage / 'main.swift', *objects,
            '-o', stage / 'fixture'], output, 'swift-compile')

        def one(name):
            files = output / 'files' / name
            files.mkdir(parents=True, exist_ok=True)
            return name, loop.run([stage / 'fixture', files, name], output, 'case-' + name, 280)
        with ThreadPoolExecutor(2) as pool:
            for name, result in pool.map(one, CASES):
                print(result.stdout + result.stderr, end='')
                good = (result.returncode == 0 and 'FAIL' not in result.stdout
                        and result.stdout.splitlines()[-1:] == ['PASS save166 ' + name])
                cases[name] = {'qualified': good}
                if not good:
                    failures.append(name)
    receipt = {'schema': 'test166-save-v1', 'cases': cases, 'failures': failures,
               'source_sha256': {path.name: loop.sha(path) for path in production},
               'checker_sha256': loop.sha(__file__), 'device_test': 'not_run'}
    (output / 'save166-evidence.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    if failures:
        raise SystemExit('failed: ' + ', '.join(failures))


if __name__ == '__main__':
    main()
