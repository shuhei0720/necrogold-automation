#!/usr/bin/env python3
"""Actual public compressed-read assertion Red/Green; no device/game suite."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib

import check_runtime_cycle094 as shared

HERE = Path(__file__).resolve().parent
BASELINE = {'NG2Runtime.swift': '1553abc6282da1b288f42640a8f62fc98f76b861433e83c5e78f266520c58404',
    'NG2CycleSpool.swift': 'abb285670a5281db6a793017060b6afb260d831a4cd9712cef5eb8ee4a97dbe9',
    'NG2CycleExport.swift': 'd9316101dd16e912bc74cef417aea02207423de5073a426a1b8377f33b671ba6'}
RED = 'FAIL runtime_handover130_compressed_read_admitted'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-red', action='store_true')
    args = parser.parse_args()
    if not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift/Clang unavailable; no semantic assertion executed')
    native = args.upstream.resolve()/'LoopCtrlUITests'
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    for name, expected in BASELINE.items():
        if args.expect_red:
            if sha(native/name) != expected:
                raise ValueError('Red baseline bytes differ: '+name)
        elif (native/name).read_bytes() != (HERE/'ngg2'/name).read_bytes():
            raise ValueError('Installed production source differs: '+name)
    compiler = {name: subprocess.check_output([name, '--version'], text=True).strip() for name in ('swiftc', 'clang')}
    fixture = HERE/'ngg2_handover130_runtime_tests.swift'
    procedural = HERE/'ngg2_handover128_fixture_helpers.swift'
    helpers = HERE/'ngg2_cycle_spool116_tests.swift'
    boundary = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    raw = helpers.read_bytes()
    if raw.count(boundary) != 1:
        raise ValueError('Exact unchanged TEST116 helper boundary differs')
    commands, compiled, evidence = [], {}, {}
    with tempfile.TemporaryDirectory(prefix='handover130-runtime-') as temporary:
        stage = Path(temporary)
        types = (args.upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('Exact RPCTypes auth boundary changed')
        (stage/'RPCTypes.swift').write_text(types[0])
        (stage/'main.swift').write_bytes(raw.split(boundary)[0]+procedural.read_bytes()+fixture.read_bytes())
        (stage/'Bridge.h').write_text('#include "NG2Controller.h"\n#include "NG2Ring.h"\n#include "ngg2_runtime_scene_fixtures.h"\nvoid ng2_test_pause(uint8_t *,size_t);\n')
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
            target = stage/('native-'+str(index)+'.o')
            flags = ['-O0'] if path.name in ('NG2Controller.c', 'NG2Beat.c') else ['-O2', '-fno-fast-math', '-ffp-contract=off']
            command = ['clang', '-std=c11', *flags, '-I', str(native), '-I', str(HERE), '-c', str(path), '-o', str(target)]
            result = subprocess.run(command, text=True, capture_output=True, timeout=120)
            (output/(path.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
            if result.returncode:
                raise SystemExit('C compile failure is not assertion Red or Green:\n'+result.stdout+result.stderr)
            commands.append(command); objects.append(target)
        swift_sources = [stage/'RPCTypes.swift', native/'NG2Ticket.swift', native/'NG2Raster.swift', native/'NG2CycleWire.swift',
            native/'NG2CycleSpool.swift', native/'NG2CycleExport.swift', HERE/'ngg2_runtime_fakes.swift', native/'NG2Runtime.swift', stage/'main.swift']
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I'+str(native), '-Xcc', '-I'+str(HERE),
            '-import-objc-header', str(stage/'Bridge.h'), *map(str, swift_sources), *map(str, objects), '-o', str(stage/'fixture')]
        result = subprocess.run(command, text=True, capture_output=True, timeout=900)
        (output/'swift-compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not assertion Red or Green:\n'+result.stdout+result.stderr)
        commands.append(command)
        for path in [*c_sources, *swift_sources, stage/'Bridge.h']:
            compiled[str(path)] = sha(path)
        root = stage/'originals'
        result = subprocess.run([str(stage/'fixture'), 'compressed_read', str(root)], text=True, capture_output=True, timeout=120)
        (output/'compressed_read.txt').write_text(result.stdout+result.stderr)
        failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
        markers = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
        preconditions = [line for line in result.stdout.splitlines() if line.startswith('EVIDENCE RUNTIME130 ')]
        if args.expect_red:
            good = result.returncode == 1 and failures == [RED] and not markers and preconditions == [
                'EVIDENCE RUNTIME130 published_original_ready=true old_raw_sha_valid=true rpc_error=-32602']
        else:
            good = result.returncode == 0 and not failures and markers == ['PASS TEST130 handover Runtime compressed_read']
            if good:
                value = json.loads((root/'compressed-fixture.json').read_bytes())
                wire = base64.b64decode(value['data_base64'], validate=True)
                inflate = zlib.decompressobj(-15)
                plain = inflate.decompress(wire, value['plain_bytes']+1)
                good = (inflate.eof and not inflate.unused_data and not inflate.unconsumed_tail
                    and len(plain) == value['plain_bytes'] and hashlib.sha256(plain).hexdigest() == value['expected_sha256'])
                evidence['python_raw_inflate'] = good
                evidence['compressed_bytes'] = len(wire)
                evidence['plain_bytes'] = len(plain)
        print(result.stdout, end='')
        if not good:
            raise SystemExit('Wrong TEST130 Runtime assertion outcome:\n'+result.stdout+result.stderr)
        evidence.update(returncode=result.returncode,failures=failures,markers=markers,preconditions=preconditions,qualified=good)
    receipt = dict(schema='test130-handover-runtime-v1',assertion_red=args.expect_red,
        native_sha256={name:sha(native/name) for name in BASELINE},fixture_sha256=sha(fixture),helpers116_sha256=sha(helpers),
        procedural_helpers_sha256=sha(procedural),checker_sha256=sha(Path(__file__).resolve()),compiler=compiler,
        compiled_source_sha256=compiled,compile_commands=commands,cases=evidence,device_test='not_run',
        limitation='Actual Swift/filesystem with faked UIKit/XCTest/daemon; no phone acceptance or world suite.')
    (output/'handover-runtime130-evidence.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main()
