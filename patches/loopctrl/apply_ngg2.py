"""固定NG-G1取得元へ、検証済みNG-G2差分とnativeソースを導入する。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
UPSTREAM_COMMIT = '6e25cf6a9f65bc86c372cdce94bdb151d0cf6767'
PATCH_PATH = HERE / 'ngg2.patch'
MANIFEST_PATH = HERE / 'ngg2-manifest.json'
ASSETS_ROOT = HERE / 'ngg2'
RING_ASSETS_ROOT = HERE.parents[1] / 'tools/ring_native'
RING_SHARED_SOURCES = frozenset({
    'ring.h', 'features.h', 'word_features.h', 'feature_sha.h', 'observe.c', 'icon.c', 'word.c',
})
RING_DESTINATION = 'LoopCtrlUITests/NG2RingKernel/'
ALLOWED_TARGETS = {
    'LoopCtrlUITests/ActionHandler.swift',
    'LoopCtrlUITests/LoopCtrlUITests.swift',
    'LoopCtrlUITests/ScreenStream.swift',
    'LoopCtrlUITests/ObjCException.m',
    'LoopCtrlUITests/XCTestPrivate-Bridging-Header.h',
    'LoopCtrlKit/RPCMethod.swift', 'LoopCtrlKit/JSONRPCServer.swift',
    'LoopCtrlKit/RemoteSession.swift',
    'LoopCtrlApp/LoopCtrlApp.swift',
    'project.yml',
}
# Where an added source goes when it is not part of the test bundle alone:
# LoopCtrlKit is compiled into the app and the test bundle, LoopCtrlApp into
# the app (TEST165).
DESTINATIONS = {
    'NG2RPCContractsTests.swift': 'Tests/LoopCtrlKitTests/',
    'NG2LoopStore.swift': 'LoopCtrlKit/',
    'NG2LoopModel.swift': 'LoopCtrlApp/',
    'NG2LoopView.swift': 'LoopCtrlApp/',
}


def destination_directory(source):
    return DESTINATIONS.get(source, 'LoopCtrlUITests/')
DEVICE_FIXES118_CAPABILITY = b'necrogold_native_device_fixes118_v1'
DEVICE_FIXES119_CAPABILITY = b'necrogold_native_device_fixes119_v1'
DEVICE_FIXES120_CAPABILITY = b'necrogold_native_device_fixes120_v1'
DEVICE_FIXES121_CAPABILITY = b'necrogold_native_device_fixes121_v1'
DEVICE_FIXES122_CAPABILITY = b'necrogold_native_device_fixes122_v1'
DEVICE_FIXES123_CAPABILITY = b'necrogold_native_device_fixes123_v1'
DEVICE_FIXES124_CAPABILITY = b'necrogold_native_device_fixes124_v1'
DEVICE_FIXES125_CAPABILITY = b'necrogold_native_device_fixes125_v1'
DEVICE_FIXES126_CAPABILITY = b'necrogold_native_device_fixes126_v1'
STORAGE_ADMISSION127_CAPABILITY = b'necrogold_native_storage_admission127_v1'
STORAGE_HANDOVER128_CAPABILITY = b'necrogold_native_storage_handover128_v1'
STORAGE_HANDOVER130_CAPABILITY = b'necrogold_native_storage_handover130_v1'
STORAGE_RETENTION131_CAPABILITY = b'necrogold_native_storage_retention131_v1'


def device_fixes118_metadata(patch_bytes, rpc_source):
    """Bind the opt-in implementation tag to its actual RPC array entry."""
    cap = DEVICE_FIXES118_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes118_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes118_capability_binding')
    return {'device_fixes_capability': cap.decode('ascii')}


def device_fixes119_metadata(patch_bytes, rpc_source):
    """Bind the additional 119 tag without replacing the historical 118 field."""
    cap = DEVICE_FIXES119_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes119_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes119_capability_binding')
    return {'device_fixes119_capability': cap.decode('ascii')}


def device_fixes120_metadata(patch_bytes, rpc_source):
    """Bind the additional 120 tag while preserving both historical fields."""
    cap = DEVICE_FIXES120_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # The generated RPC format has no block comments. Fail closed rather than
    # treating a commented declaration or nested commented tag as active.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes120_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes120_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes120_capability_binding')
    return {'device_fixes120_capability': cap.decode('ascii')}


def device_fixes121_metadata(patch_bytes, rpc_source):
    """Bind the additional 121 tag without changing any historical binding."""
    cap = DEVICE_FIXES121_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes121_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes121_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes121_capability_binding')
    return {'device_fixes121_capability': cap.decode('ascii')}


def device_fixes122_metadata(patch_bytes, rpc_source):
    """Bind the additional 122 tag without changing any historical binding."""
    cap = DEVICE_FIXES122_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes122_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes122_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes122_capability_binding')
    return {'device_fixes122_capability': cap.decode('ascii')}


def device_fixes123_metadata(patch_bytes, rpc_source):
    """Bind the additional 123 tag without changing any historical binding."""
    cap = DEVICE_FIXES123_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes123_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes123_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes123_capability_binding')
    return {'device_fixes123_capability': cap.decode('ascii')}


def device_fixes124_metadata(patch_bytes, rpc_source):
    """Bind the additional 124 tag without changing any historical binding."""
    cap = DEVICE_FIXES124_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes124_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes124_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes124_capability_binding')
    return {'device_fixes124_capability': cap.decode('ascii')}


def device_fixes125_metadata(patch_bytes, rpc_source):
    """Bind the additional 125 tag without changing any historical binding."""
    cap = DEVICE_FIXES125_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes125_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes125_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes125_capability_binding')
    return {'device_fixes125_capability': cap.decode('ascii')}


def device_fixes126_metadata(patch_bytes, rpc_source):
    """Bind the additional 126 tag without changing any historical binding."""
    cap = DEVICE_FIXES126_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    # Keep the strict generated RPC format used by the120 binding.
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('device_fixes126_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('device_fixes126_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('device_fixes126_capability_binding')
    return {'device_fixes126_capability': cap.decode('ascii')}


def storage_admission127_metadata(patch_bytes, rpc_source):
    """Bind optional storage refusal diagnostics; keep historical claims exact."""
    cap = STORAGE_ADMISSION127_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('storage_admission127_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('storage_admission127_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('storage_admission127_capability_binding')
    return {'storage_admission127_capability': cap.decode('ascii')}


def storage_handover128_metadata(patch_bytes, rpc_source):
    """Bind the noninput full-original handover; preserve historical claims exactly."""
    cap = STORAGE_HANDOVER128_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('storage_handover128_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('storage_handover128_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('storage_handover128_capability_binding')
    return {'storage_handover128_capability': cap.decode('ascii')}


def storage_handover130_metadata(patch_bytes, rpc_source):
    """Bind compressed reads independently; retain the original custody capability."""
    cap = STORAGE_HANDOVER130_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('storage_handover130_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('storage_handover130_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('storage_handover130_capability_binding')
    return {'storage_handover130_capability': cap.decode('ascii')}


def storage_retention131_metadata(patch_bytes, rpc_source):
    """Bind optional published-result retention independently of compressed reads."""
    cap = STORAGE_RETENTION131_CAPABILITY
    if cap not in patch_bytes and cap not in rpc_source:
        return {}
    if b'/*' in rpc_source or b'*/' in rpc_source:
        raise ValueError('storage_retention131_capability_binding')
    entry = b'        "'+cap+b'",'
    declaration = b'    static let capabilityTags: [String] = [\n'
    if (patch_bytes.count(b'+'+entry) != 1 or patch_bytes.count(b'"'+cap+b'"') != 1
            or rpc_source.count(declaration) != 1 or rpc_source.count(b'"'+cap+b'"') != 1):
        raise ValueError('storage_retention131_capability_binding')
    body = rpc_source.split(declaration, 1)[1]
    lines = [line.split(b'//', 1)[0].rstrip() for line in body.split(b'\n    ]', 1)[0].splitlines()]
    if b'\n    ]' not in body or lines.count(entry) != 1:
        raise ValueError('storage_retention131_capability_binding')
    return {'storage_retention131_capability': cap.decode('ascii')}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def safe_path(root, name, *, exists=True):
    relative = Path(name)
    if (not name or relative.is_absolute() or '..' in relative.parts
            or '.' in relative.parts or relative.as_posix() != name):
        raise ValueError('unsafe_manifest_path: ' + name)
    candidate = root
    for part in relative.parts:
        candidate /= part
        if candidate.is_symlink():
            raise ValueError('symlink_source: ' + name)
    if exists and not candidate.is_file():
        raise ValueError('missing_source: ' + name)
    if not exists and candidate.exists():
        raise ValueError('destination_exists: ' + name)
    return candidate


def headers(patch_bytes):
    lines = [line for line in patch_bytes.decode('utf-8').splitlines()
             if line.startswith(('--- ', '+++ '))]
    names = []
    if not lines or len(lines) % 2:
        raise ValueError('patch_target_mismatch')
    for old, new in zip(lines[::2], lines[1::2]):
        if not old.startswith('--- a/') or not new.startswith('+++ b/'):
            raise ValueError('patch_target_mismatch')
        name = old[6:]
        if new[6:] != name or name not in ALLOWED_TARGETS or name in names:
            raise ValueError('patch_target_mismatch')
        names.append(name)
    return names


def run_patch(stage, raw):
    for options in (['--check'], []):
        result = subprocess.run(['git', 'apply', '--no-index', *options, '-'],
            input=raw, cwd=stage, capture_output=True, timeout=30)
        if result.returncode:
            raise ValueError('patch_rejected: ' + result.stderr.decode('utf-8', errors='replace').strip())


def valid_addition(name, source, source_root='ngg2'):
    path = Path(name)
    if source_root == 'ring_native':
        return source in RING_SHARED_SOURCES and name == RING_DESTINATION + source
    if source_root != 'ngg2':
        return False
    return (name == destination_directory(source) + source and path.name == source
            and path.name.startswith('NG2') and path.suffix in ('.swift', '.c', '.h', '.m'))


def addition_source(assets_root, name, expected):
    source_root = expected.get('source_root', 'ngg2')
    if not valid_addition(name, expected['source'], source_root):
        raise ValueError('unsafe_addition: ' + name)
    directory = RING_ASSETS_ROOT if source_root == 'ring_native' else assets_root
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('invalid_source_root')
    return safe_path(directory, expected['source'])


def apply(root, manifest=None, patch_path=None, assets_root=None):
    """Validate everything before replacement; roll back replacement errors.

    Installation is per-file atomic, not a power-loss-proof filesystem
    transaction. CI always starts with a disposable fixed-commit checkout.
    """
    production = manifest is None
    if production:
        manifest = json.loads(MANIFEST_PATH.read_text())
    patch_path = PATCH_PATH if patch_path is None else Path(patch_path)
    assets_root = ASSETS_ROOT if assets_root is None else Path(assets_root)
    root = Path(root).absolute()
    if root.is_symlink() or not root.is_dir() or assets_root.is_symlink() or not assets_root.is_dir():
        raise ValueError('invalid_source_root')
    if manifest.get('format_version') != 1:
        raise ValueError('manifest_format')
    if production:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
        if commit != UPSTREAM_COMMIT or manifest.get('upstream_commit') != UPSTREAM_COMMIT:
            raise ValueError('upstream_commit_mismatch')
    raw_patch = patch_path.read_bytes()
    if digest(raw_patch) != manifest['patch_sha256']:
        raise ValueError('patch_hash_mismatch')
    files, additions = manifest['files'], manifest['additions']
    if headers(raw_patch) != list(files):
        raise ValueError('patch_target_mismatch')
    original, sources = {}, {}
    for name, expected in files.items():
        source = safe_path(root, name)
        raw = source.read_bytes()
        if digest(raw) != expected['sha256'] or git_blob(raw) != expected['blob']:
            raise ValueError('source_hash_mismatch: ' + name)
        sources[name], original[name] = source, raw
    assets, destinations = {}, {}
    for name, expected in additions.items():
        # Validate paths before checking the fixed destination policy.
        destination = safe_path(root, name, exists=False)
        source = addition_source(assets_root, name, expected)
        raw = source.read_bytes()
        if digest(raw) != expected['sha256']:
            raise ValueError('asset_hash_mismatch: ' + name)
        assets[name], destinations[name] = raw, destination
    inventory = {p.name for p in assets_root.iterdir()
                 if p.name.startswith('NG2') and p.suffix in ('.swift', '.c', '.h', '.m')}
    if inventory != {spec['source'] for spec in additions.values()
                     if spec.get('source_root', 'ngg2') == 'ngg2'}:
        raise ValueError('asset_inventory_mismatch')
    shared = {spec['source'] for spec in additions.values()
              if spec.get('source_root') == 'ring_native'}
    if shared and shared != RING_SHARED_SOURCES:
        raise ValueError('ring_asset_inventory_mismatch')
    with tempfile.TemporaryDirectory(prefix='.ngg2-stage-', dir=root) as temporary:
        stage = Path(temporary)
        for name, raw in original.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        run_patch(stage, raw_patch)
        if {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} != set(files):
            raise ValueError('unexpected_staged_files')
        for name, expected in files.items():
            if digest((stage / name).read_bytes()) != expected['patched_sha256']:
                raise ValueError('patched_hash_mismatch: ' + name)
        for name, raw in assets.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        # A concurrent edit must not be overwritten, including a newly created
        # native destination or an asset changed while patching.
        for name, raw in original.items():
            if safe_path(root, name).read_bytes() != raw:
                raise ValueError('source_changed_during_staging: ' + name)
        for name, expected in additions.items():
            safe_path(root, name, exists=False)
            if addition_source(assets_root, name, expected).read_bytes() != assets[name]:
                raise ValueError('asset_changed_during_staging: ' + name)
        backup = stage / '.rollback'
        backup.mkdir()
        for index, name in enumerate(files):
            (backup / str(index)).write_bytes(original[name])
        installed, created_directories = [], []
        try:
            for index, name in enumerate([*files, *additions]):
                destination = sources.get(name, destinations.get(name))
                missing = []
                directory = destination.parent
                while directory != root and not directory.exists():
                    missing.append(directory)
                    directory = directory.parent
                for directory in reversed(missing):
                    directory.mkdir()
                    created_directories.append(directory)
                safe_path(root, name, exists=name in files)
                os.replace(stage / name, destination)
                installed.append((index, name, destination))
        except (OSError, ValueError):
            for index, name, destination in reversed(installed):
                if name in original:
                    os.replace(backup / str(index), destination)
                else:
                    destination.unlink()
            for directory in reversed(created_directories):
                # Preserve a concurrent writer's files; only directories made
                # by this attempted installation and still empty may go away.
                try:
                    directory.rmdir()
                except OSError:
                    pass
            raise
    return {name: expected['patched_sha256'] for name, expected in files.items()} | {
        name: expected['sha256'] for name, expected in additions.items()}


def seal(root):
    """Developer command: pin patch outputs and every added production source.

    Input must be the fixed upstream commit with exactly the NG-G1 source bytes
    in the three NG-G1 files. This command is never run by build CI.
    """
    root = Path(root).absolute()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    if commit != UPSTREAM_COMMIT:
        raise ValueError('upstream_commit_mismatch')
    ngg1 = json.loads((HERE / 'source-manifest.json').read_text())['files']
    raw_patch = PATCH_PATH.read_bytes()
    files = {}
    with tempfile.TemporaryDirectory(prefix='ngg2-seal-') as temporary:
        stage = Path(temporary)
        for name in headers(raw_patch):
            raw = safe_path(root, name).read_bytes()
            expected = (ngg1[name]['patched_sha256'] if name in ngg1 else
                digest(subprocess.check_output(['git', 'show', UPSTREAM_COMMIT + ':' + name], cwd=root)))
            if digest(raw) != expected:
                raise ValueError('seal_baseline_mismatch: ' + name)
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            files[name] = {'sha256': digest(raw), 'blob': git_blob(raw)}
        run_patch(stage, raw_patch)
        for name in files:
            files[name]['patched_sha256'] = digest((stage / name).read_bytes())
        rpc_source = ((stage/'LoopCtrlKit/RPCMethod.swift').read_bytes()
            if 'LoopCtrlKit/RPCMethod.swift' in files else b'')
    additions = {}
    for source in sorted(ASSETS_ROOT.iterdir()):
        if source.name.startswith('NG2') and source.suffix in ('.swift', '.c', '.h', '.m'):
            raw = safe_path(ASSETS_ROOT, source.name).read_bytes()
            additions[destination_directory(source.name) + source.name] = {'source': source.name, 'sha256': digest(raw)}
    if not additions:
        raise ValueError('no_native_sources')
    if RING_ASSETS_ROOT.is_symlink() or not RING_ASSETS_ROOT.is_dir():
        raise ValueError('invalid_source_root')
    for name in sorted(RING_SHARED_SOURCES):
        raw = safe_path(RING_ASSETS_ROOT, name).read_bytes()
        additions[RING_DESTINATION + name] = {
            'source': name, 'source_root': 'ring_native', 'sha256': digest(raw)}
    manifest = {'format_version': 1, 'upstream_commit': UPSTREAM_COMMIT,
        'api_version': '1.98.16-ngg2', 'capability': 'necrogold_native_v1',
        'client_capability': 'necrogold_native_v15',
        'patch_sha256': digest(raw_patch), 'files': files, 'additions': additions}
    if 'LoopCtrlUITests/NG2CycleWire.swift' in additions:
        manifest.update(cycle_capability='necrogold_native_cycle_v1',
                        cycle_profile='normal-1-1-cycle-v1', compiler_profile_version=3)
    if ('LoopCtrlUITests/NG2Ring.c' in additions
            and b'exposed_cursering_image_price_v3' in safe_path(ASSETS_ROOT, 'NG2Ring.c').read_bytes()
            and b'necrogold_native_image_price_v1' in raw_patch):
        manifest['image_price_capability'] = 'necrogold_native_image_price_v1'
    if ('LoopCtrlUITests/NG2Ring.c' in additions
            and 'LoopCtrlUITests/NG2ShopPriceGeometry.h' in additions
            and b'lower_entry=w->policy_version==17' in safe_path(ASSETS_ROOT, 'NG2Ring.c').read_bytes()
            and b'ng2_single_gold_dirt_motion_zero(' in safe_path(ASSETS_ROOT, 'NG2Core.h').read_bytes()
            and b'ng2_controller_enable_initial_restart(' in safe_path(ASSETS_ROOT, 'NG2Controller.h').read_bytes()
            and b'"initial_restart"' in safe_path(ASSETS_ROOT, 'NG2Runtime.swift').read_bytes()
            and b'necrogold_native_visible_goods_v1' in raw_patch):
        manifest.update(visible_goods_capability='necrogold_native_visible_goods_v1',
                        initial_restart_start_flag='initial_restart')
    if ('LoopCtrlUITests/NG2Core.h' in additions
            and b'ng2_analyze_irregular_rgba(' in safe_path(ASSETS_ROOT, 'NG2Core.h').read_bytes()):
        manifest.update(irregular_capability='necrogold_native_irregular_v1',
                        irregular_profile='normal-1-1-irregular-v1')
    if ('LoopCtrlUITests/NG2Controller.h' in additions
            and 'LoopCtrlUITests/NG2Runtime.swift' in additions
            and b'ng2_controller_enable_restart_yield(' in safe_path(ASSETS_ROOT, 'NG2Controller.h').read_bytes()
            and b'let yieldAfterRestart: Bool' in safe_path(ASSETS_ROOT, 'NG2Runtime.swift').read_bytes()
            and b'"yield_after_restart"' in safe_path(ASSETS_ROOT, 'NG2Runtime.swift').read_bytes()
            and b'necrogold_native_restart_yield_v1' in raw_patch):
        manifest.update(restart_yield_capability='necrogold_native_restart_yield_v1',
                        restart_yield_start_flag='yield_after_restart')
    if ('LoopCtrlUITests/NG2Controller.h' in additions
            and b'ng2_controller_enable_continuous(' in safe_path(ASSETS_ROOT, 'NG2Controller.h').read_bytes()
            and b'"continuous_campaign"' in safe_path(ASSETS_ROOT, 'NG2Runtime.swift').read_bytes()
            and b'necrogold_native_continuous_campaign_v1' in raw_patch):
        manifest.update(continuous_campaign_capability='necrogold_native_continuous_campaign_v1',
                        continuous_campaign_start_flag='continuous_campaign')
    implementation = device_fixes118_metadata(raw_patch, rpc_source)
    if implementation and (manifest.get('visible_goods_capability') != 'necrogold_native_visible_goods_v1'
            or manifest.get('initial_restart_start_flag') != 'initial_restart'
            or manifest.get('compiler_profile_version') != 3):
        raise ValueError('device_fixes118_prerequisites')
    manifest.update(implementation)
    implementation119 = device_fixes119_metadata(raw_patch, rpc_source)
    if implementation119 and manifest.get('device_fixes_capability') != DEVICE_FIXES118_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes119_prerequisites')
    manifest.update(implementation119)
    implementation120 = device_fixes120_metadata(raw_patch, rpc_source)
    if implementation120 and manifest.get('device_fixes119_capability') != DEVICE_FIXES119_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes120_prerequisites')
    manifest.update(implementation120)
    implementation121 = device_fixes121_metadata(raw_patch, rpc_source)
    if implementation121 and manifest.get('device_fixes120_capability') != DEVICE_FIXES120_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes121_prerequisites')
    manifest.update(implementation121)
    implementation122 = device_fixes122_metadata(raw_patch, rpc_source)
    if implementation122 and manifest.get('device_fixes121_capability') != DEVICE_FIXES121_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes122_prerequisites')
    manifest.update(implementation122)
    implementation123 = device_fixes123_metadata(raw_patch, rpc_source)
    if implementation123 and manifest.get('device_fixes122_capability') != DEVICE_FIXES122_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes123_prerequisites')
    manifest.update(implementation123)
    implementation124 = device_fixes124_metadata(raw_patch, rpc_source)
    if implementation124 and manifest.get('device_fixes123_capability') != DEVICE_FIXES123_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes124_prerequisites')
    manifest.update(implementation124)
    implementation125 = device_fixes125_metadata(raw_patch, rpc_source)
    if implementation125 and manifest.get('device_fixes124_capability') != DEVICE_FIXES124_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes125_prerequisites')
    manifest.update(implementation125)
    implementation126 = device_fixes126_metadata(raw_patch, rpc_source)
    if implementation126 and manifest.get('device_fixes125_capability') != DEVICE_FIXES125_CAPABILITY.decode('ascii'):
        raise ValueError('device_fixes126_prerequisites')
    manifest.update(implementation126)
    storage127 = storage_admission127_metadata(raw_patch, rpc_source)
    if storage127 and manifest.get('device_fixes126_capability') != DEVICE_FIXES126_CAPABILITY.decode('ascii'):
        raise ValueError('storage_admission127_prerequisites')
    manifest.update(storage127)
    handover128 = storage_handover128_metadata(raw_patch, rpc_source)
    if handover128 and manifest.get('storage_admission127_capability') != STORAGE_ADMISSION127_CAPABILITY.decode('ascii'):
        raise ValueError('storage_handover128_prerequisites')
    manifest.update(handover128)
    handover130 = storage_handover130_metadata(raw_patch, rpc_source)
    if handover130 and manifest.get('storage_handover128_capability') != STORAGE_HANDOVER128_CAPABILITY.decode('ascii'):
        raise ValueError('storage_handover130_prerequisites')
    manifest.update(handover130)
    retention131 = storage_retention131_metadata(raw_patch, rpc_source)
    if retention131 and manifest.get('storage_handover128_capability') != STORAGE_HANDOVER128_CAPABILITY.decode('ascii'):
        raise ValueError('storage_retention131_prerequisites')
    manifest.update(retention131)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seal', action='store_true', help='pin reviewed sources; developer use only')
    parser.add_argument('upstream', type=Path)
    args = parser.parse_args()
    if args.seal:
        print(json.dumps(seal(args.upstream), indent=2))
    else:
        print(json.dumps({'api_version': '1.98.16-ngg2', 'files': apply(args.upstream)}, indent=2))


if __name__ == '__main__':
    main()
