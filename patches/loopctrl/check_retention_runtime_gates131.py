#!/usr/bin/env python3
"""Actual log-retention Runtime exclusions; no device/game suite."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import check_runtime_cycle094 as shared

HERE = Path(__file__).resolve().parent
BASELINE = {'NG2Runtime.swift': '123b005955af9fb9b0b0707fed186e551c6c96337411ab1dfc4c95f4c3940b07',
    'NG2CycleSpool.swift': '1766551391936c304be87ff2d1780e5770c81d5252bf6050ee3d1587e60e50e4',
    'NG2CycleExport.swift': 'd9316101dd16e912bc74cef417aea02207423de5073a426a1b8377f33b671ba6'}
STARTUP_RED_BASELINE = {'NG2Runtime.swift': '6c6fb097776bc467ee6a47fd4426f23b0f6e67aeeaf2043fac4ae3e3c09e247c',
    'NG2CycleSpool.swift': 'bdf56ed7d09f4c99c290741211e6be1887ab66625467f62164f8714954bac4f5',
    'NG2CycleExport.swift': 'd9316101dd16e912bc74cef417aea02207423de5073a426a1b8377f33b671ba6'}
CASES = ('stream_busy', 'legacy_return', 'reader_return', 'exclusive_return', 'capture_return', 'exporter_return',
    'current_published', 'current_unpublished', 'multi_publication', 'resolver_close', 'retain_transient', 'retain_persistent',
    'terminal_trace')
STARTUP_CASES = ('startup_failed', 'startup_pending', 'startup_exclusive', 'startup_validation', 'startup_transient')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--startup-only', action='store_true', help='Run only the focused TEST132 startup prepare cases')
    parser.add_argument('--expect-startup-red', action='store_true', help='Qualify only the immutable startup_failed busy-RPC counterexample')
    args = parser.parse_args()
    if args.expect_startup_red and not args.startup_only:
        parser.error('--expect-startup-red requires --startup-only')
    if not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift/Clang unavailable; no semantic assertion executed')
    native = args.upstream.resolve()/'LoopCtrlUITests'
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    for name in BASELINE:
        if (native/name).read_bytes() != (HERE/'ngg2'/name).read_bytes():
            raise ValueError('Installed production source differs: '+name)
    if args.expect_startup_red:
        for name, expected in STARTUP_RED_BASELINE.items():
            if sha(native/name) != expected:
                raise ValueError('Startup assertion Red requires immutable published build5008 source: '+name)
    compiler = {name: subprocess.check_output([name, '--version'], text=True).strip() for name in ('swiftc', 'clang')}
    fixture = HERE/'ngg2_retention131_runtime_gates.swift'
    counterexample = HERE/'ngg2_retention131_runtime_tests.swift'
    procedural = HERE/'ngg2_retention131_fixture_helpers.swift'
    recovery_helpers = HERE/'ngg2_retention131_recovery_fixture_helpers.swift'
    helpers = HERE/'ngg2_cycle_spool116_tests.swift'
    boundary = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
    raw = helpers.read_bytes()
    if raw.count(boundary) != 1:
        raise ValueError('Exact unchanged TEST116 helper boundary differs')
    commands, compiled, evidence = [], {}, {}
    with tempfile.TemporaryDirectory(prefix='retention131-runtime-') as temporary:
        stage = Path(temporary)
        types = (args.upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('Exact RPCTypes auth boundary changed')
        (stage/'RPCTypes.swift').write_text(types[0])
        read_boundary = b'let r131First = r131Call("cleanup")'
        prefix = counterexample.read_bytes()
        if prefix.count(read_boundary) != 1:
            raise ValueError('Immutable public TEST131 setup boundary differs')
        setup = prefix.split(read_boundary)[0]
        runtime_boundary = b'let r131Runtime = NG2Runtime.shared\n'
        scan_boundary = b'r131Wait("initial_metadata_scan_drained") {'
        if setup.count(runtime_boundary) != 1 or setup.count(scan_boundary) != 1:
            raise ValueError('Exact TEST131 Runtime/startup scan setup boundary differs')
        setup = setup.replace(runtime_boundary, b'let g132Startup = try g132SeedStartup()\n'+runtime_boundary
            + b'try g132RemoveStartupMarker(g132Startup)\n')
        before_scan, scan = setup.split(scan_boundary)
        # The old metadata prefix and reader_return test exercise ordinary
        # prepare admission. Explicit false is now the separate cached probe.
        scan_request = b'"mode": .string("prepare"), "request_authorization": .bool(false), "_necro_owner"'
        if scan.count(scan_request) != 1:
            raise ValueError('Exact TEST131 ordinary metadata-scan request differs')
        scan = scan.replace(scan_request, b'"mode": .string("prepare"), "_necro_owner"')
        setup = before_scan + b'if g132Startup == nil {\n' + scan_boundary + scan + b'}\n'
        (stage/'main.swift').write_bytes(raw.split(boundary)[0]+procedural.read_bytes()+recovery_helpers.read_bytes()
            +setup+fixture.read_bytes())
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
        headers = sorted(native.rglob('*.h')) + [HERE/'ngg2_runtime_scene_fixtures.h']
        for path in [*c_sources, *swift_sources, *headers, stage/'Bridge.h']:
            compiled[str(path)] = sha(path)
        installed = output/'installed-source'
        for path in [*c_sources, *swift_sources, *headers, stage/'Bridge.h']:
            if native in path.parents:
                destination = installed/'LoopCtrlUITests'/path.relative_to(native)
            elif path == stage/'RPCTypes.swift':
                destination = installed/'LoopCtrlKit/RPCTypes-prefix.swift'
            elif path.parent == stage:
                destination = output/'generated-source'/path.name
            else:
                destination = output/'fixture-source'/path.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
        selected = STARTUP_CASES[:1] if args.expect_startup_red else (STARTUP_CASES if args.startup_only else CASES + STARTUP_CASES)
        for case in selected:
            result = subprocess.run([str(stage/'fixture'), case, str(stage/case)], text=True, capture_output=True, timeout=120)
            (output/(case+'.txt')).write_text(result.stdout+result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            markers = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
            if args.expect_startup_red:
                required = 'EVIDENCE STARTUP132 startup_failed accepted_journal=true reconcile_failed=true rpc_error=-32094 state=none'
                good = result.returncode == 1 and failures == ['FAIL retention131_startup_failed_prepare_returns_cached_failed'] \
                    and not markers and result.stdout.splitlines().count(required) == 1
            else:
                good = result.returncode == 0 and not failures and markers == ['PASS TEST131 retention Runtime gates '+case]
            print(result.stdout, end='')
            if not good:
                raise SystemExit('Wrong TEST131 Runtime gate assertion outcome:\n'+result.stdout+result.stderr)
            evidence[case] = dict(returncode=result.returncode,failures=failures,markers=markers,qualified=good,
                expectation='startup_assertion_red' if args.expect_startup_red else 'green')
    receipt = dict(schema='test131-retention-runtime-gates-v1',counterexample_fixture_sha256=sha(counterexample),
        native_sha256={name:sha(native/name) for name in BASELINE},fixture_sha256=sha(fixture),helpers116_sha256=sha(helpers),
        procedural_helpers_sha256=sha(procedural),recovery_helpers_sha256=sha(recovery_helpers),checker_sha256=sha(Path(__file__).resolve()),compiler=compiler,
        compiled_source_sha256=compiled,compile_commands=commands,cases=evidence,startup_only=args.startup_only,
        expect_startup_red=args.expect_startup_red,device_test='not_run',
        limitation='Actual Swift/filesystem with faked UIKit/XCTest/daemon; no phone acceptance or world suite.')
    (output/'retention-runtime-gates131-evidence.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main()
