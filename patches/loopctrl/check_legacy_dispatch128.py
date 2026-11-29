#!/usr/bin/env python3
"""Actual installed wrapper, real NSException and unchanged caller mappings.

The production Runtime admission is tested separately. This probe isolates the
protected dispatch wrapper with a refusing/accepting work observer and verifies
real DispatchWorkItem completion plus both original Objective-C catch paths.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
WRAPPER_SHA256 = 'dfbb9b974e070743c375f9fff662190764eb1d26cfe405e2833327ece546ff37'
CATCHER_SHA256 = '1a5d5bd6bcd9daef98f2a37c6965ae73bbbc7438e78ae579aabe76178ad063e9'
CASES = ('top_level', 'nested_batch', 'original_thread', 'denied')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def between(raw, start, end):
    if raw.count(start) != 1:
        raise ValueError('TEST128 exact protected source start differs')
    suffix = raw.split(start, 1)[1]
    if end not in suffix:
        raise ValueError('TEST128 exact protected source end differs')
    return start+suffix.split(end, 1)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if not all(shutil.which(tool) for tool in ('swiftc', 'clang')):
        raise SystemExit('Actual Swift/ObjC unavailable; no exception behavior executed')
    native = args.upstream.resolve()/'LoopCtrlUITests'
    handler_path, callers_path = native/'ActionHandler.swift', native/'LoopCtrlUITests.swift'
    catcher_path, header_path = native/'ObjCException.m', native/'ObjCException.h'
    handler, callers, catcher_source, header = (path.read_bytes() for path in
        (handler_path, callers_path, catcher_path, header_path))
    wrapper = between(handler,
        b'    func dispatch(method: String, params: [String: JSONValue]?) -> ([String: JSONValue]?, JSONRPCError?) {\n',
        b'    private func dispatchLegacyStorageBody')
    catcher = between(catcher_source, b'+ (nullable NSString *)catching:(void (^)(void))block {',
        b'\n\n+ (nullable id)screenshotOf')
    if sha(wrapper) != WRAPPER_SHA256 or sha(catcher) != CATCHER_SHA256:
        raise ValueError('TEST128 reviewed installed wrapper or unchanged original catcher differs; no behavior executed')
    top = between(callers,
        b'                        let reason = ObjCException.catching {\n                            result = handler.dispatch(method: method, params: params)\n',
        b'                    } else {')
    batch = between(handler,
        b'                let reason = ObjCException.catching { result = self.dispatch(method: m, params: stepParams) }\n',
        b'            }\n            if LoopCtrlUITests.mainThreadMethods.contains(m)')
    fixture = HERE/'ngg2_legacy_dispatch128_exception_tests.swift'
    template = fixture.read_bytes()
    insertions = {b'    // H128_PRODUCTION_WRAPPER\n': wrapper,
        b'    // H128_ORIGINAL_TOP_MAPPING\n': top,
        b'            // H128_ORIGINAL_BATCH_MAPPING\n': batch}
    for marker, body in insertions.items():
        if template.count(marker) != 1:
            raise ValueError('TEST128 exception fixture marker differs')
        template = template.replace(marker, body)
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    compiler = {tool:subprocess.check_output([tool,'--version'],text=True).strip() for tool in ('swiftc','clang')}
    commands, results = [], {}
    with tempfile.TemporaryDirectory(prefix='legacy-exception128-') as temporary:
        stage = Path(temporary)
        types = (args.upstream/'LoopCtrlKit/RPCTypes.swift').read_bytes().split(b'// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('TEST128 unchanged RPCTypes boundary differs')
        (stage/'RPCTypes.swift').write_bytes(types[0]); (stage/'main.swift').write_bytes(template)
        (stage/'ObjCException.h').write_bytes(header)
        (stage/'Bridge.h').write_bytes(b'#import "ObjCException.h"\nvoid h128_raise_legacy_exception(void);\n')
        objc = (b'#import "ObjCException.h"\n@implementation ObjCException\n'+catcher+b'\n@end\n'
            b'void h128_raise_legacy_exception(void) { [NSException raise:NSGenericException format:@"fixture-legacy-exception"]; }\n')
        (stage/'catcher.m').write_bytes(objc)
        command = ['clang','-fobjc-arc','-fobjc-exceptions','-fblocks','-c',str(stage/'catcher.m'),'-o',str(stage/'catcher.o')]
        result = subprocess.run(command,text=True,capture_output=True,timeout=120)
        (output/'objc-compile.txt').write_text(result.stdout+result.stderr);commands.append(command)
        if result.returncode:
            raise SystemExit('Objective-C compile failure is not behavior qualification:\n'+result.stdout+result.stderr)
        command = ['swiftc','-Onone','-import-objc-header',str(stage/'Bridge.h'),
            str(stage/'RPCTypes.swift'),str(stage/'main.swift'),str(stage/'catcher.o'),'-o',str(stage/'fixture')]
        result = subprocess.run(command,text=True,capture_output=True,timeout=300)
        (output/'swift-compile.txt').write_text(result.stdout+result.stderr);commands.append(command)
        if result.returncode:
            raise SystemExit('Swift compile failure is not behavior qualification:\n'+result.stdout+result.stderr)
        for case in CASES:
            result = subprocess.run([str(stage/'fixture'),case],text=True,capture_output=True,timeout=30)
            (output/(case+'.txt')).write_text(result.stdout+result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            markers = [line for line in result.stdout.splitlines() if line.startswith('PASS ')]
            qualified = result.returncode == 0 and not failures and markers == ['PASS TEST128 legacy exception '+case]
            results[case] = dict(returncode=result.returncode,failures=failures,markers=markers,qualified=qualified)
            print(result.stdout,end='')
            if not qualified:
                raise SystemExit('TEST128 protected exception behavior failed:\n'+result.stdout+result.stderr)
        compile_paths = (stage/'RPCTypes.swift',stage/'main.swift',stage/'ObjCException.h',stage/'Bridge.h',stage/'catcher.m')
        compiled = {path.name:sha(path.read_bytes()) for path in compile_paths}
        for source in compile_paths:
            destination = output/'compiled-source'/source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
        installed_paths = (handler_path,callers_path,catcher_path,header_path,args.upstream.resolve()/'LoopCtrlKit/RPCTypes.swift')
        for source in installed_paths:
            destination = output/'installed-source'/source.relative_to(args.upstream.resolve())
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
    receipt = dict(schema='test128-protected-dispatch-exception-v1',cases=results,compiler=compiler,
        commands=commands,checker_sha256=sha(Path(__file__).read_bytes()),fixture_sha256=sha(fixture.read_bytes()),
        installed_source_sha256={str(path.relative_to(args.upstream.resolve())):sha(path.read_bytes()) for path in
            installed_paths},
        extracted_wrapper_sha256=sha(wrapper),original_catcher_sha256=sha(catcher),
        original_top_mapping_sha256=sha(top),original_batch_mapping_sha256=sha(batch),compiled_source_sha256=compiled,
        registry_scope='accept/deny work observer; production Runtime ownership tested separately',
        real_objective_c_exception=True,real_dispatch_work_item=True,ui_or_game_operations=False,device_test='not_run')
    (output/'legacy-dispatch128-evidence.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__ == '__main__':
    main()
