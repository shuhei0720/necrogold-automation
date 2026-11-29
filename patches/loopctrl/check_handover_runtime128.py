#!/usr/bin/env python3
"""Actual Swift targeted handover Runtime boundaries; no phone/game world suite."""
import argparse
import hashlib
import json
import os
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
CORE_CASES = ('closed_wire','request_reader','persistence_return','owner_loss','deadline_before_worker',
    'stream_busy','exporter_return','resident_cancel_io','main_return','noncampaign_capture_return','seen_preserved','poisoned_preserved')
CASES = CORE_CASES + ('resolver_close',)
RESOLVER_RED_ASSERTION = 'FAIL runtime_handover128_resolver_authoritatively_closes_unaccepted_operation'
LEGACY_RED_ASSERTION = 'FAIL runtime_handover128_legacy_async_actual_return_prevents_preview'
LEGACY_SYNC_RED_ASSERTION = 'FAIL runtime_handover128_legacy_sync_dispatch_actual_return_prevents_late_main_race'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--expect-resolver-red', action='store_true')
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--expect-legacy-red', action='store_true')
    parser.add_argument('--expect-legacy-sync-red', action='store_true')
    parser.add_argument('--include-legacy', action='store_true')
    parser.add_argument('--retired-bridge', type=Path)
    args = parser.parse_args()
    if sum((args.expect_resolver_red,args.expect_legacy_red,args.expect_legacy_sync_red,args.core_only))>1:
        parser.error('Assertion Red and core-only are separate invocations')
    if (args.expect_legacy_red or args.expect_legacy_sync_red) and args.include_legacy:
        parser.error('Legacy Red stub and production legacy Green are separate')
    if not all(shutil.which(name) for name in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift/Clang unavailable; no semantic assertion executed')
    native = args.upstream.resolve()/'LoopCtrlUITests'
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    sources = {name: native/name for name in BASELINE}
    for name,path in sources.items():
        if path.read_bytes() != (HERE/'ngg2'/name).read_bytes():
            raise ValueError('Installed production source differs: '+name)
    compiler = {name: subprocess.check_output([name, '--version'], text=True).strip()
                for name in ('swiftc', 'clang')}
    fixture = HERE/'ngg2_handover128_runtime_tests.swift'
    procedural = HERE/'ngg2_handover128_fixture_helpers.swift'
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
        (stage/'main.swift').write_bytes(helper_raw.split(marker)[0]+procedural.read_bytes()+fixture.read_bytes())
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
        legacy_red = args.expect_legacy_red or args.expect_legacy_sync_red
        extra_macros = (['-D','NG2_HANDOVER_LEGACY_CASES'] if args.include_legacy or legacy_red else []) + (['-D','NG2_HANDOVER_LEGACY_RED'] if legacy_red else [])
        command = ['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', *extra_macros, '-Xcc', '-I'+str(native),
            '-Xcc', '-I'+str(HERE), '-import-objc-header', str(stage/'Bridge.h'),
            *map(str, swift_sources), *map(str, objects), '-o', str(stage/'fixture')]
        result = subprocess.run(command, text=True, capture_output=True, timeout=900)
        (output/'swift-compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not assertion Red:\n'+result.stdout+result.stderr)
        commands.append(command)
        for path in [*c_sources, *swift_sources, stage/'Bridge.h']:
            compiled[str(path)] = digest(path)
        selected = ('legacy_sync_return',) if args.expect_legacy_sync_red else ('legacy_async_return',) if args.expect_legacy_red else ('resolver_close',) if args.expect_resolver_red else CORE_CASES if args.core_only else CASES
        if args.include_legacy: selected = (*selected,'legacy_async_return','legacy_sync_return')
        for case in selected:
            result = subprocess.run([str(stage/'fixture'),case], text=True,capture_output=True,timeout=600)
            (output/(case+'.txt')).write_text(result.stdout+result.stderr)
            failures=[line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            markers=[line for line in result.stdout.splitlines() if line.startswith('PASS ')]
            preconditions=[line for line in result.stdout.splitlines() if line.startswith('EVIDENCE RUNTIME128 resolver_') or line.startswith('EVIDENCE RUNTIME128 legacy_')]
            if args.expect_legacy_sync_red:
                qualified=(result.returncode==1 and failures==[LEGACY_SYNC_RED_ASSERTION] and not markers
                    and preconditions==['EVIDENCE RUNTIME128 legacy_sync_item_perform_inflight=true maintenance_passed_main_fence=true late_main_during_exclusion=true'])
            elif args.expect_legacy_red:
                qualified=(result.returncode==1 and failures==[LEGACY_RED_ASSERTION] and not markers
                    and preconditions==['EVIDENCE RUNTIME128 legacy_actual_dispatch_item_inflight=true preview_state=queued'])
            elif args.expect_resolver_red:
                qualified=(result.returncode==1 and failures==[RESOLVER_RED_ASSERTION] and not markers
                    and len(preconditions)==1 and preconditions[0].endswith(' rpc_error=-32602'))
            else:
                qualified=result.returncode==0 and not failures and markers==['PASS TEST128 handover Runtime '+case]
            rows[case]=dict(returncode=result.returncode,failures=failures,markers=markers,
                preconditions=preconditions,qualified=qualified)
            print(result.stdout,end='')
            if not qualified:raise SystemExit('Wrong TEST128 Runtime assertion outcome:\n'+result.stdout+result.stderr)
        bridge_receipt=None
        if args.retired_bridge:
            if args.expect_resolver_red or legacy_red or args.core_only:
                raise ValueError('Fresh-retired bridge belongs to final Green only')
            bridge_path=args.retired_bridge.resolve();bridge=json.loads(bridge_path.read_bytes())
            if set(bridge)!={'schema','root','physical_ids','consumed_next_ids','operation_id','inventory_sha256','bundle_index_sha256'} or bridge['schema']!='test128-retired-runtime-bridge-v1':
                raise ValueError('Closed fresh-process bridge schema differs')
            relative=Path(bridge['root'])
            if relative.is_absolute() or '..' in relative.parts or relative.as_posix()!=bridge['root']:
                raise ValueError('Bridge original root is not a contained relative path')
            root=(bridge_path.parent/relative).resolve()
            if bridge_path.parent not in root.parents:raise ValueError('Bridge original root escaped its output')
            identities=bridge['physical_ids']+bridge['consumed_next_ids']
            if not bridge['physical_ids'] or not bridge['consumed_next_ids'] or len(identities)!=len(set(identities)):
                raise ValueError('Bridge must preserve physical and uncreated consumed UUIDs')
            if any(type(value) is not str or len(value)!=32 or any(c not in '0123456789abcdef' for c in value) for value in identities):
                raise ValueError('Bridge identity is not lower hex32')
            before={path.relative_to(root).as_posix():digest(path) for path in root.rglob('*') if path.is_file()}
            ids_path=stage/'retired-ids.json';ids_path.write_text(json.dumps(identities))
            for case in ('retired_profiles','retired_corruption'):
                selected_root=root
                if case=='retired_corruption':
                    selected_root=stage/'retired-corruption';shutil.copytree(root,selected_root)
                    identity=bridge['physical_ids'][0]
                    stone=selected_root/'NGG2Retired'/identity[:2]/(identity+'.json')
                    if not stone.is_file():raise ValueError('Expected direct UUID marker is unavailable')
                    stone.write_bytes(b'corrupt original marker copy')
                    ids_path.write_text(json.dumps([identity]))
                result=subprocess.run([str(stage/'fixture'),case,str(selected_root),str(ids_path)],text=True,capture_output=True,timeout=120)
                (output/(case+'.txt')).write_text(result.stdout+result.stderr)
                failures=[line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
                markers=[line for line in result.stdout.splitlines() if line.startswith('PASS ')]
                good=result.returncode==0 and not failures and markers==['PASS TEST128 handover Runtime '+case]
                rows[case]=dict(returncode=result.returncode,failures=failures,markers=markers,qualified=good)
                print(result.stdout,end='')
                if not good:raise SystemExit('Fresh-process retirement Runtime assertion failed')
            after={path.relative_to(root).as_posix():digest(path) for path in root.rglob('*') if path.is_file()}
            if before!=after:raise ValueError('Fresh-process read-only cases changed original bridge bytes')
            bridge_receipt=dict(descriptor_sha256=digest(bridge_path),original_files_sha256=before,
                physical_count=len(bridge['physical_ids']),consumed_next_count=len(bridge['consumed_next_ids']),
                actual_fresh_processes=2,corruption_only_on_copy=True)
    receipt = dict(schema='test128-handover-runtime-v1',resolver_assertion_red=args.expect_resolver_red,
        core_only=args.core_only,legacy_assertion_red=args.expect_legacy_red,legacy_sync_assertion_red=args.expect_legacy_sync_red,
        legacy_green_selected=args.include_legacy,
        legacy_red_adapter_scope='HOST-only signature supplies old untracked admission, excluded from Green' if legacy_red else None,
        native_sha256={name:digest(path) for name,path in sources.items()},
        fixture_sha256=digest(fixture),helpers116_sha256=digest(helpers),procedural_helpers_sha256=digest(procedural),
        checker_sha256=digest(Path(__file__).resolve()),compiler=compiler,cases=rows,
        compiled_source_sha256=compiled,compile_commands=commands,retired_bridge=bridge_receipt,
        historical_world_cases_executed=False,device_test='not_run',
        targeted_synthetic_unknown_case_executed='poisoned_preserved' in rows,
        full_byte_custody_validator='Actual Mac Python stdlib ZIP/SHA/CRC/fsync for procedural records only; product iSH helper is separate',
        limitation='Actual Swift/filesystem with faked UIKit/XCTest/daemon; no phone acceptance or world suite is claimed.')
    (output/'handover-runtime128-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')


if __name__ == '__main__':
    main()
