"""unsigned IPAの構成と来歴を確認する。端末上の起動成功は判定しない。"""
import hashlib
import json
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import zipfile

UPSTREAM_COMMIT = '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767'
API_VERSION = '1.98.16-ngg2'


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


def require_server_version(rpc):
    """LoopCtrl names the sealed version, once and as its own plain line."""
    lines = re.findall(r'(?m)^    static let serverVersion = "([^"\n]*)"$', rpc)
    if lines != [API_VERSION] or rpc.count('static let serverVersion') != 1:
        raise ValueError('native_server_version')


# What an outside caller would need: a name to call, the identity the server
# would write into the call, or the call itself.
OUTSIDE = re.compile(rb'necro_native|_necro_owner|necrogold_native|NG2Runtime\.shared\.handle|NG2Runtime\.methods')


def require_app_only(files):
    """The run is started by the app itself; no file of LoopCtrl's own passes a request on to it."""
    for name, raw in files.items():
        if OUTSIDE.search(raw):
            raise ValueError('native_outside_entry: ' + name)


def inspect_native_sources(upstream, driver):
    """The packaged native build must use every sealed production source."""
    manifest_path = driver / 'patches/loopctrl/ngg2-manifest.json'
    if not manifest_path.is_file():
        raise ValueError('native_manifest_missing')
    manifest_raw = manifest_path.read_bytes()
    manifest = json.loads(manifest_raw)
    if manifest.get('upstream_commit') != UPSTREAM_COMMIT or manifest.get('api_version') != API_VERSION:
        raise ValueError('native_manifest_identity')
    patch = (driver / 'patches/loopctrl/ngg2.patch').read_bytes()
    if hashlib.sha256(patch).hexdigest() != manifest['patch_sha256']:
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
    for name in ('LoopCtrlKit/RPCMethod.swift', 'LoopCtrlUITests/NG2Runtime.swift'):
        if name not in expected:
            raise ValueError('native_source_missing: ' + name)
    require_server_version((upstream / 'LoopCtrlKit/RPCMethod.swift').read_text())
    require_app_only({name: (upstream / name).read_bytes() for name in manifest['files']})
    return {'api_version': API_VERSION,
        'native_manifest_sha256': hashlib.sha256(manifest_raw).hexdigest(),
        'native_source_sha256': expected}


def main():
    upstream, driver, ipa = map(Path, sys.argv[1:])
    report = inspect_ipa(ipa)
    report.update(inspect_native_sources(upstream, driver))
    from check_perception_build import read_compile_profile
    report['perception_build_profile'] = read_compile_profile(upstream)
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
    if report['upstream_commit'] != UPSTREAM_COMMIT or not report['patch_files_sha256']:
        raise ValueError('source_provenance_mismatch')
    (ipa.parent/'build-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    (ipa.parent/'SHA256SUMS.txt').write_text(report['ipa_sha256']+'  '+ipa.name+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
