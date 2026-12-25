#!/usr/bin/env python3
"""TEST165: the one-tap loop, alone against a scripted native side and on the real Runtime.

    python3 check_loop165.py UPSTREAM OUTPUT

UPSTREAM is the checkout both patches were applied to.  Two host programs are
built from its files: the driver and the store alone (ngg2_loop165_tests.swift,
which also runs on Linux), and the same files on the production Runtime, spool
and exporter with faked screen, touches and foreground
(ngg2_loop_runtime165_tests.swift).  Neither is a phone or the game.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import check_runtime_cycle094 as shared

HERE = Path(__file__).resolve().parent
RUNTIME_CASES = ('goes_on_until_the_guard', 'a_pause_that_did_nothing', 'returns_after_the_own_pause',
                 'leaves_with_the_game', 'user_stop',
                 'left_over_of_another_client', 'ring_left_over', 'remote_pause', 'owner_boundary')
PAUSE = '''#include "NG2Core.h"
#include "NG2Templates.h"
#include <string.h>
static void label(uint8_t *out,const NG2Template *t) {
 for(int y=0;y<t->h;++y)for(int x=0;x<t->w;++x)
  if((t->mask[y*((t->w+7)/8)+x/8]>>(7-x%8))&1){
   size_t p=((t->y+y)*896u+t->x+x)*4u;out[p]=out[p+1]=out[p+2]=255;
  }
}
/* The pause menu without its restart label: nothing can be restarted from it. */
void ng2_test_pause(uint8_t *out,size_t length) {
 if(!out||length!=896u*414u*4u)return;
 memset(out,0,length);for(size_t i=3;i<length;i+=4)out[i]=255;
 label(out,&ng2_template_continue);
}
/* The pause menu as the game shows it, with the restart label. */
void ng2_test_pause_restart(uint8_t *out,size_t length) {
 if(!out||length!=896u*414u*4u)return;
 ng2_test_pause(out,length);label(out,&ng2_template_restart);
}
'''


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command, output, name, timeout):
    result = subprocess.run([str(part) for part in command], text=True, capture_output=True, timeout=timeout)
    (output / (name + '.txt')).write_text(result.stdout + result.stderr)
    return result


def compile_or_exit(command, output, name):
    result = run(command, output, name, 900)
    if result.returncode:
        raise SystemExit('A compile failure is not an assertion Red or Green (%s):\n%s%s'
                         % (name, result.stdout, result.stderr))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    native, kit = upstream / 'LoopCtrlUITests', upstream / 'LoopCtrlKit'
    driver, store = native / 'NG2LoopDriver.swift', kit / 'NG2LoopStore.swift'
    for path in (driver, store, native / 'NG2Runtime.swift'):
        if path.read_bytes() != (HERE / 'ngg2' / path.name).read_bytes():
            raise ValueError('Installed production source differs: ' + path.name)
    types = (kit / 'RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2:
        raise ValueError('Exact RPCTypes auth boundary changed')
    helpers = (HERE / 'ngg2_cycle_spool116_tests.swift').read_text()
    boundary = 'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    if helpers.count(boundary) != 1:
        raise ValueError('Exact unchanged TEST116 helper boundary differs')
    cases = {}
    with tempfile.TemporaryDirectory(prefix='loop165-') as temporary:
        stage = Path(temporary)
        alone, whole = stage / 'alone', stage / 'whole'
        alone.mkdir(); whole.mkdir()
        (stage / 'RPCTypes.swift').write_text(types[0])
        shutil.copyfile(HERE / 'ngg2_loop165_tests.swift', alone / 'main.swift')
        (whole / 'main.swift').write_text(helpers.split(boundary)[0]
            + (HERE / 'ngg2_retention131_fixture_helpers.swift').read_text()
            + (HERE / 'ngg2_loop_runtime165_tests.swift').read_text())
        (whole / 'Bridge.h').write_text('#include "NG2Controller.h"\n#include "NG2Ring.h"\n'
            '#include "ngg2_runtime_scene_fixtures.h"\nvoid ng2_test_pause(uint8_t *,size_t);\n'
            'void ng2_test_pause_restart(uint8_t *,size_t);\n')
        (whole / 'pause.c').write_text(PAUSE)
        sources = [native / name for name in shared.NATIVE] + [HERE / 'ngg2_runtime_scene_fixtures.c', whole / 'pause.c']
        objects = [whole / ('native-%d.o' % index) for index in range(len(sources))]
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(compile_or_exit, ['swiftc', '-O', '-swift-version', '5', stage / 'RPCTypes.swift',
                                                  store, driver, alone / 'main.swift', '-o', alone / 'fixture'],
                                output, 'alone-compile')]
            for index, (path, target) in enumerate(zip(sources, objects)):
                jobs.append(pool.submit(compile_or_exit, ['clang', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off',
                    '-I', native, '-I', HERE, '-c', path, '-o', target], output, 'c-%d-compile' % index))
            for job in jobs:
                job.result()
        compile_or_exit(['swiftc', '-Onone', '-swift-version', '5', '-D', 'NG2_RUNTIME_HOST_TEST',
            '-Xcc', '-I' + str(native), '-Xcc', '-I' + str(HERE), '-import-objc-header', whole / 'Bridge.h',
            stage / 'RPCTypes.swift', *(native / name for name in ('NG2Ticket.swift', 'NG2Raster.swift', 'NG2CycleWire.swift',
            'NG2CycleSpool.swift', 'NG2CycleExport.swift')), HERE / 'ngg2_runtime_fakes.swift', native / 'NG2Runtime.swift',
            store, driver, whole / 'main.swift', *objects, '-o', whole / 'fixture'], output, 'whole-compile')
        result = run([alone / 'fixture', output / 'alone-files'], output, 'alone', 300)
        print(result.stdout, end='')
        for line in result.stdout.splitlines():
            if line.startswith('PASS '):
                cases['loop/' + line[5:]] = {'qualified': True}
        failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
        if result.returncode or failures:
            failures.append('alone: exit %d' % result.returncode)
        shutil.rmtree(output / 'alone-files', ignore_errors=True)

        def one(name):
            files = output / 'files' / name
            files.mkdir(parents=True, exist_ok=True)
            return name, run([whole / 'fixture', name, 'unused', files], output, 'runtime-' + name, 280)
        with ThreadPoolExecutor(2) as pool:
            for name, result in pool.map(one, RUNTIME_CASES):
                print(result.stdout + result.stderr, end='')
                good = (result.returncode == 0 and 'FAIL' not in result.stdout
                        and result.stdout.splitlines()[-1:] == ['PASS loop165 ' + name])
                cases['runtime/' + name] = {'qualified': good}
                if not good:
                    failures.append('runtime: ' + name)
    # The files the user sends are the ones tools/device_data.py takes.
    share = output / 'files/goes_on_until_the_guard/share'
    names = sorted(path.name for path in share.glob('*.zip')) if share.is_dir() else []
    good = len(names) == 4 and sum(name.startswith('session-') for name in names) == 1
    for name in names:
        with zipfile.ZipFile(share / name) as archive:
            good = good and archive.testzip() is None and bool(archive.namelist())
    cases['runtime/files_to_send'] = {'qualified': good, 'files': names}
    if not good:
        failures.append('files to send: %s' % names)
    receipt = {'schema': 'test165-loop-v1', 'cases': cases, 'failures': failures,
               'source_sha256': {path.name: sha(path) for path in (driver, store, native / 'NG2Runtime.swift')},
               'checker_sha256': sha(__file__), 'device_test': 'not_run'}
    (output / 'loop165-evidence.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    if failures:
        raise SystemExit('\n'.join(failures))


if __name__ == '__main__':
    main()
