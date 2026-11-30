"""unsigned IPAの構成と来歴を確認する。端末上の起動成功は判定しない。"""
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import zipfile


def inspect_ipa(path):
    base = 'Payload/LoopCtrlAllInOne.app/'
    plugin = base + 'PlugIns/LoopCtrlUITests.xctest/'
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('duplicate_zip_entry')
        if any(name.endswith('.mobileprovision') for name in names):
            raise ValueError('provisioning_profile_present')

        def required(name):
            if name not in names or archive.getinfo(name).file_size == 0:
                raise ValueError('missing_or_empty: '+name)
            return archive.read(name)

        app_info = plistlib.loads(required(base+'Info.plist'))
        test_info = plistlib.loads(required(plugin+'Info.plist'))
        for directory, info in ((base, app_info), (plugin, test_info)):
            binary = info.get('CFBundleExecutable')
            if not isinstance(binary, str) or not binary or '/' in binary:
                raise ValueError('invalid_executable_name')
            required(directory+binary)
        required(plugin+'loopctrl')
        if app_info.get('CFBundleIdentifier') != 'top.ebato.loopctrl' or test_info.get('CFBundleIdentifier') != app_info['CFBundleIdentifier']:
            raise ValueError('bundle_id_mismatch')
    return {'bundle_id': app_info['CFBundleIdentifier'],
            'version': app_info.get('CFBundleShortVersionString'),
            'build': app_info.get('CFBundleVersion'),
            'nested_runner_and_cli': True, 'provisioning_profiles': False,
            'ipa_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def command(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, timeout=30).strip()


def require_runtime_response_api(source, expected):
    """Bind the actual response envelope to the reviewed manifest version.

    This is the package boundary, independent of focused checker execution.
    An unrelated version comment or a resealed stale response cannot pass.
    """
    beginnings = ('    private func response(_ run: NG2Run) -> [String: JSONValue] {\n',
        '    private func response(_ run: NG2Run, includeInitialRestart: Bool = false) -> [String: JSONValue] {\n')
    end = '    private func historical('
    if (sum(source.count(begin) for begin in beginnings) != 1
            or source.count('    private func response(') != 1 or source.count(end) != 1):
        raise ValueError('native_runtime_response_api')
    begin = next(value for value in beginnings if value in source)
    start, stop = source.index(begin)+len(begin), source.index(end)
    if stop <= start:
        raise ValueError('native_runtime_response_api')
    response = source[start:stop]
    if (response.count('"api_version"') != 1
            or response.count('"api_version": .string("' + expected + '")') != 1):
        raise ValueError('native_runtime_response_api')


def inspect_native_sources(upstream, driver):
    """The packaged native build must use every sealed production source."""
    manifest_path = driver / 'patches/loopctrl/ngg2-manifest.json'
    if not manifest_path.is_file():
        raise ValueError('native_manifest_missing')
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    if (manifest.get('upstream_commit') != '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767'
            or manifest.get('api_version') != '1.98.16-ngg2'
            or manifest.get('capability') != 'necrogold_native_v1'
            or manifest.get('client_capability', 'necrogold_native_v1')
               not in ('necrogold_native_v1', 'necrogold_native_v2', 'necrogold_native_v3', 'necrogold_native_v4', 'necrogold_native_v5', 'necrogold_native_v6', 'necrogold_native_v7', 'necrogold_native_v8', 'necrogold_native_v9', 'necrogold_native_v10', 'necrogold_native_v11', 'necrogold_native_v12', 'necrogold_native_v13', 'necrogold_native_v14', 'necrogold_native_v15')):
        raise ValueError('native_manifest_identity')
    patch = driver / 'patches/loopctrl/ngg2.patch'
    if hashlib.sha256(patch.read_bytes()).hexdigest() != manifest['patch_sha256']:
        raise ValueError('native_patch_hash')
    expected = {name: value['patched_sha256'] for name, value in manifest['files'].items()}
    expected.update({name: value['sha256'] for name, value in manifest['additions'].items()})
    for name, digest in expected.items():
        path = Path(name)
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('native_unsafe_path')
        source = upstream / path
        if source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise ValueError('native_source_hash: ' + name)
    if manifest.get('client_capability') in ('necrogold_native_v13', 'necrogold_native_v14', 'necrogold_native_v15'):
        runtime = 'LoopCtrlUITests/NG2Runtime.swift'
        if runtime not in expected:
            raise ValueError('native_runtime_response_api')
        require_runtime_response_api((upstream / runtime).read_text(), manifest['api_version'])
    cycle_fields = {}
    if 'LoopCtrlUITests/NG2CycleWire.swift' in expected:
        if (manifest.get('cycle_capability') != 'necrogold_native_cycle_v1'
                or manifest.get('cycle_profile') != 'normal-1-1-cycle-v1'
                or manifest.get('compiler_profile_version') != 3):
            raise ValueError('native_cycle_compiler_identity')
        cycle_fields = {key: manifest[key] for key in ('cycle_capability', 'cycle_profile', 'compiler_profile_version')}
    implementation = {}
    cap = b'necrogold_native_device_fixes118_v1'
    rpc = ((upstream/'LoopCtrlKit/RPCMethod.swift').read_bytes()
        if 'LoopCtrlKit/RPCMethod.swift' in expected else b'')
    raw_patch = patch.read_bytes()
    if 'device_fixes_capability' in manifest or cap in raw_patch or cap in rpc:
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap+b'",'
        if (manifest.get('device_fixes_capability') != cap.decode('ascii')
                or manifest.get('visible_goods_capability') != 'necrogold_native_visible_goods_v1'
                or manifest.get('initial_restart_start_flag') != 'initial_restart'
                or manifest.get('compiler_profile_version') != 3
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap+b'"') != 1):
            raise ValueError('native_device_fixes118_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes118_binding')
        implementation['device_fixes_capability'] = cap.decode('ascii')
    cap119 = b'necrogold_native_device_fixes119_v1'
    if 'device_fixes119_capability' in manifest or cap119 in raw_patch or cap119 in rpc:
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap119+b'",'
        if (manifest.get('device_fixes119_capability') != cap119.decode('ascii')
                or implementation.get('device_fixes_capability') != cap.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap119+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap119+b'"') != 1):
            raise ValueError('native_device_fixes119_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes119_binding')
        implementation['device_fixes119_capability'] = cap119.decode('ascii')
    cap120 = b'necrogold_native_device_fixes120_v1'
    if 'device_fixes120_capability' in manifest or cap120 in raw_patch or cap120 in rpc:
        # Match the new120 sealer's supported generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes120_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap120+b'",'
        if (manifest.get('device_fixes120_capability') != cap120.decode('ascii')
                or implementation.get('device_fixes119_capability') != cap119.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap120+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap120+b'"') != 1):
            raise ValueError('native_device_fixes120_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes120_binding')
        implementation['device_fixes120_capability'] = cap120.decode('ascii')
    cap121 = b'necrogold_native_device_fixes121_v1'
    if 'device_fixes121_capability' in manifest or cap121 in raw_patch or cap121 in rpc:
        # Match the new121 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes121_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap121+b'",'
        if (manifest.get('device_fixes121_capability') != cap121.decode('ascii')
                or implementation.get('device_fixes120_capability') != cap120.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap121+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap121+b'"') != 1):
            raise ValueError('native_device_fixes121_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes121_binding')
        implementation['device_fixes121_capability'] = cap121.decode('ascii')
    cap122 = b'necrogold_native_device_fixes122_v1'
    if 'device_fixes122_capability' in manifest or cap122 in raw_patch or cap122 in rpc:
        # Match the new122 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes122_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap122+b'",'
        if (manifest.get('device_fixes122_capability') != cap122.decode('ascii')
                or implementation.get('device_fixes121_capability') != cap121.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap122+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap122+b'"') != 1):
            raise ValueError('native_device_fixes122_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes122_binding')
        implementation['device_fixes122_capability'] = cap122.decode('ascii')
    cap123 = b'necrogold_native_device_fixes123_v1'
    if 'device_fixes123_capability' in manifest or cap123 in raw_patch or cap123 in rpc:
        # Match the new123 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes123_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap123+b'",'
        if (manifest.get('device_fixes123_capability') != cap123.decode('ascii')
                or implementation.get('device_fixes122_capability') != cap122.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap123+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap123+b'"') != 1):
            raise ValueError('native_device_fixes123_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes123_binding')
        implementation['device_fixes123_capability'] = cap123.decode('ascii')
    cap124 = b'necrogold_native_device_fixes124_v1'
    if 'device_fixes124_capability' in manifest or cap124 in raw_patch or cap124 in rpc:
        # Match the new124 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes124_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap124+b'",'
        if (manifest.get('device_fixes124_capability') != cap124.decode('ascii')
                or implementation.get('device_fixes123_capability') != cap123.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap124+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap124+b'"') != 1):
            raise ValueError('native_device_fixes124_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes124_binding')
        implementation['device_fixes124_capability'] = cap124.decode('ascii')
    cap125 = b'necrogold_native_device_fixes125_v1'
    if 'device_fixes125_capability' in manifest or cap125 in raw_patch or cap125 in rpc:
        # Match the new125 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes125_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap125+b'",'
        if (manifest.get('device_fixes125_capability') != cap125.decode('ascii')
                or implementation.get('device_fixes124_capability') != cap124.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap125+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap125+b'"') != 1):
            raise ValueError('native_device_fixes125_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes125_binding')
        implementation['device_fixes125_capability'] = cap125.decode('ascii')
    cap126 = b'necrogold_native_device_fixes126_v1'
    if 'device_fixes126_capability' in manifest or cap126 in raw_patch or cap126 in rpc:
        # Match the new126 sealer's strict generated RPC format.
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_device_fixes126_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap126+b'",'
        if (manifest.get('device_fixes126_capability') != cap126.decode('ascii')
                or implementation.get('device_fixes125_capability') != cap125.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap126+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap126+b'"') != 1):
            raise ValueError('native_device_fixes126_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_device_fixes126_binding')
        implementation['device_fixes126_capability'] = cap126.decode('ascii')
    cap127 = b'necrogold_native_storage_admission127_v1'
    if 'storage_admission127_capability' in manifest or cap127 in raw_patch or cap127 in rpc:
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_storage_admission127_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap127+b'",'
        if (manifest.get('storage_admission127_capability') != cap127.decode('ascii')
                or implementation.get('device_fixes126_capability') != cap126.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap127+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap127+b'"') != 1):
            raise ValueError('native_storage_admission127_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_storage_admission127_binding')
        implementation['storage_admission127_capability'] = cap127.decode('ascii')
    cap128 = b'necrogold_native_storage_handover128_v1'
    if 'storage_handover128_capability' in manifest or cap128 in raw_patch or cap128 in rpc:
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_storage_handover128_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap128+b'",'
        if (manifest.get('storage_handover128_capability') != cap128.decode('ascii')
                or implementation.get('storage_admission127_capability') != cap127.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap128+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap128+b'"') != 1):
            raise ValueError('native_storage_handover128_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_storage_handover128_binding')
        implementation['storage_handover128_capability'] = cap128.decode('ascii')
    cap130 = b'necrogold_native_storage_handover130_v1'
    if 'storage_handover130_capability' in manifest or cap130 in raw_patch or cap130 in rpc:
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_storage_handover130_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap130+b'",'
        if (manifest.get('storage_handover130_capability') != cap130.decode('ascii')
                or implementation.get('storage_handover128_capability') != cap128.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap130+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap130+b'"') != 1):
            raise ValueError('native_storage_handover130_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_storage_handover130_binding')
        implementation['storage_handover130_capability'] = cap130.decode('ascii')
    cap131 = b'necrogold_native_storage_retention131_v1'
    if 'storage_retention131_capability' in manifest or cap131 in raw_patch or cap131 in rpc:
        if b'/*' in rpc or b'*/' in rpc:
            raise ValueError('native_storage_retention131_binding')
        declaration = b'    static let capabilityTags: [String] = [\n'
        entry = b'        "'+cap131+b'",'
        if (manifest.get('storage_retention131_capability') != cap131.decode('ascii')
                or implementation.get('storage_handover128_capability') != cap128.decode('ascii')
                or raw_patch.count(b'+'+entry) != 1 or raw_patch.count(b'"'+cap131+b'"') != 1
                or rpc.count(declaration) != 1 or rpc.count(b'"'+cap131+b'"') != 1):
            raise ValueError('native_storage_retention131_binding')
        body = rpc.split(declaration, 1)[1]
        lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
        if b'\n    ]' not in body or lines.count(entry) != 1:
            raise ValueError('native_storage_retention131_binding')
        implementation['storage_retention131_capability'] = cap131.decode('ascii')
    return {**cycle_fields, **implementation, 'api_version': manifest['api_version'], 'capability': manifest['capability'],
        'client_capability': manifest.get('client_capability', 'necrogold_native_v1'),
        'native_manifest_sha256': hashlib.sha256(manifest_raw).hexdigest(),
        'native_source_sha256': expected}


def required_native_profile(capability):
    if capability == 'necrogold_native_cycle_v1':
        return 3
    if capability == 'necrogold_native_v6':
        return 1
    if capability in ('necrogold_native_v7', 'necrogold_native_v8', 'necrogold_native_v9', 'necrogold_native_v10', 'necrogold_native_v11', 'necrogold_native_v12', 'necrogold_native_v13', 'necrogold_native_v14', 'necrogold_native_v15'):
        return 2
    return None


def main():
    upstream, driver, ipa = map(Path, sys.argv[1:])
    report = inspect_ipa(ipa)
    report.update(inspect_native_sources(upstream, driver))
    required_version = required_native_profile(report.get('cycle_capability', report['client_capability']))
    if required_version is not None:
        from check_perception_build import read_compile_profile
        report['perception_build_profile'] = read_compile_profile(
            upstream, required_version=required_version)
    report.update({
        'upstream_commit': command('git', 'rev-parse', 'HEAD', cwd=upstream),
        'driver_commit': command('git', 'rev-parse', 'HEAD', cwd=driver),
        'patch_files_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in sorted((driver/'patches/loopctrl').glob('*.patch'))},
        'toolchain': {'xcode': command('xcodebuild', '-version'),
                      'swift': command('swiftc', '--version'),
                      'rust': command('rustc', '--version'),
                      'xcodegen': command('xcodegen', '--version')},
        'device_acceptance': 'not_run',
    })
    if report['upstream_commit'] != '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767' or not report['patch_files_sha256']:
        raise ValueError('source_provenance_mismatch')
    (ipa.parent/'build-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    (ipa.parent/'SHA256SUMS.txt').write_text(report['ipa_sha256']+'  '+ipa.name+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
