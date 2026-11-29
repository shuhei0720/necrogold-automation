#!/usr/bin/env python3
"""Actual public Runtime preview at128 strict published sources; no game replay."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import check_runtime_cycle094 as shared

HERE = Path(__file__).resolve().parent
BASELINE = {
    'NG2Runtime.swift': 'be7179983203a5d5b6756f0771055e4b8f8d15efb719ad37606dd1ac64a78ace',
    'NG2CycleSpool.swift': '532e8177290c67c1787cf4000a7165d7206fac3f6cd35455b5f10538274edd7a',
    'NG2CycleExport.swift': 'f2afe9459e2e83e2d433d542dbcd2d3d9d760b855c89118353a3f42d41bc9572',
}
CASES = ('preview128',)
RED_ASSERTION = 'FAIL handover128_preview_has_readonly_ready_catalog'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-red', action='store_true')
    for name in ('runtime', 'spool', 'exporter'):
        parser.add_argument('--baseline-'+name, type=Path)
    args = parser.parse_args()
    paths = [args.baseline_runtime, args.baseline_spool, args.baseline_exporter]
    if (args.expect_red and not all(paths)) or (not args.expect_red and any(paths)):
        parser.error('Red requires all three exact baseline sources; Green accepts none')
    if not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift/Clang unavailable; no semantic assertion executed')
    native = args.upstream.resolve()/'LoopCtrlUITests'
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    sources = dict(zip(BASELINE, [path.resolve() for path in paths])) if args.expect_red else {
        name: native/name for name in BASELINE}
    for name, path in sources.items():
        if args.expect_red and digest(path) != BASELINE[name]:
            raise ValueError('TEST128 Red differs from actual build2002: '+name)
        if not args.expect_red and path.read_bytes() != (HERE/'ngg2'/name).read_bytes():
            raise ValueError('Installed production source differs: '+name)
    compiler = {name: subprocess.check_output([name, '--version'], text=True).strip()
                for name in ('swiftc', 'clang')}
    fixture = HERE/'ngg2_storage_handover128_tests.swift'
    helpers = HERE/'ngg2_cycle_spool116_tests.swift'
    marker = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    helper_raw = helpers.read_bytes()
    if helper_raw.count(marker) != 1:
        raise ValueError('Exact unchanged TEST116 helper boundary differs')
    compiled, commands, rows = {}, [], {}
    with tempfile.TemporaryDirectory(prefix='handover128-') as temporary:
        stage = Path(temporary)
        types = (args.upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('Exact RPCTypes auth boundary changed')
        (stage/'RPCTypes.swift').write_text(types[0])
        (stage/'main.swift').write_bytes(helper_raw.split(marker)[0]+fixture.read_bytes())
        (stage/'Bridge.h').write_text('#include "NG2Controller.h"\n#include "NG2Ring.h"\n'
            '#include "ngg2_runtime_scene_fixtures.h"\nvoid ng2_test_pause(uint8_t *,size_t);\n')
        (stage/'pause.c').write_text('''#include "NG2Core.h"
#include "NG2Templates.h"
#include <string.h>
void ng2_test_pause(uint8_t *out,size_t length) {
 const NG2Template *t=&ng2_template_continue;
 if(!out||length!=896u*414u*4u)return;
 memset(out,0,length);for(size_t i=3;i<length;i+=4)out[i]=255;
 for(int y=0;y<t->h;++y)for(int x=0;x<t->w;++x)
  if((t->mask[y*((t->w+7)/8)+x/8]>>(7-x%8))&1){
   size_t p=((t->y+y)*896u+t->x+x)*4u;out[p]=out[p+1]=out[p+2]=255;
  }
}
''')
        objects = []
        c_sources = [native/name for name in shared.NATIVE]+[HERE/'ngg2_runtime_scene_fixtures.c', stage/'pause.c']
        for index, path in enumerate(c_sources):
            obj = stage/('native-'+str(index)+'.o')
            flags = ['-O0'] if path.name in ('NG2Controller.c', 'NG2Beat.c') else ['-O2', '-fno-fast-math', '-ffp-contract=off']
            command = ['clang', '-std=c11', *flags, '-I', str(native), '-I', str(HERE), '-c', str(path), '-o', str(obj)]
            result = subprocess.run(command, text=True, capture_output=True, timeout=120)
            (output/(path.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
            if result.returncode:
                raise SystemExit('C compile failure is not assertion Red:\n'+result.stdout+result.stderr)
            commands.append(command); objects.append(obj)
        swift_sources = [stage/'RPCTypes.swift', native/'NG2Ticket.swift', native/'NG2Raster.swift',
            native/'NG2CycleWire.swift', sources['NG2CycleSpool.swift'], sources['NG2CycleExport.swift'],
            HERE/'ngg2_runtime_fakes.swift', sources['NG2Runtime.swift'], stage/'main.swift']
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I'+str(native),
            '-Xcc', '-I'+str(HERE), '-import-objc-header', str(stage/'Bridge.h'),
            *map(str, swift_sources), *map(str, objects), '-o', str(stage/'fixture')]
        result = subprocess.run(command, text=True, capture_output=True, timeout=900)
        (output/'swift-compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not assertion Red:\n'+result.stdout+result.stderr)
        commands.append(command)
        for path in [*c_sources, *swift_sources, stage/'Bridge.h']:
            compiled[str(path)] = digest(path)
        for case in CASES:
            result = subprocess.run([str(stage/'fixture'), case], text=True, capture_output=True, timeout=600)
            (output/(case+'.txt')).write_text(result.stdout+result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            markers = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
            preconditions = [line for line in result.stdout.splitlines() if line.startswith('EVIDENCE HANDOVER128 baseline_count=128 ')]
            qualified = (result.returncode == 1 and failures == [RED_ASSERTION] and not markers
                and len(preconditions) == 1 and preconditions[0].endswith(' preview_error=-32602')
                if args.expect_red else result.returncode == 0 and not failures
                    and len(preconditions) == 1 and markers == ['PASS TEST128 handover '+case])
            rows[case] = dict(returncode=result.returncode, failures=failures, markers=markers,
                preconditions=preconditions, qualified=qualified)
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST128 assertion outcome:\n'+result.stdout+result.stderr)
    receipt = dict(schema='test128-public-storage-handover-v1', baseline_only=args.expect_red,
        baseline_commit='2c6830aaf5c4d825784c7a96b14454681e84b6bf',
        native_sha256={name:digest(path) for name,path in sources.items()},
        fixture_sha256=digest(fixture), helpers116_sha256=digest(helpers), checker_sha256=digest(Path(__file__).resolve()),
        compiler=compiler, cases=rows, compiled_source_sha256=compiled, compile_commands=commands,
        historical_world_cases_executed=False, original_namespace_limit=128, device_test='not_run',
        limitation='Actual Swift/FS and noninput public preview only; no transfer, retire or phone acceptance is claimed.')
    (output/'handover128-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')


if __name__ == '__main__':
    main()
