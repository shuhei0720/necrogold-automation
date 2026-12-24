"""Declare, check and publish one release.

A release is declared by one file, ``release/request.json``:

    {"schema": "necrogold-release-request-v1", "test": 143, "build": 5027,
     "previous": {"tag": "test142-build5025", "commit": "<40 hex>"},
     "product": "<sha256 of the product files>", "notes": "release/notes/test143.md"}

A push that changes this file starts ``.github/workflows/release.yml``: it
checks the declaration, runs every test, builds the unsigned IPA with the
declared build number and, on ``main`` only, publishes the IPA and the complete
source as a fixed GitHub Release ``test<test>-build<build>``.  There are no
hand-kept lists of changed files and no per-release workflow.

``product`` is a SHA-256 over the Git mode, object id and path of every file
that is not documentation, a test or a development tool (see ``is_product``):
the files that decide what runs on the phone and in iSH, and the build recipe.
``prepare`` writes it and lists the product files that differ from the previous
release; the release workflow computes it again from the commit it builds, so
a product change made after the declaration stops the release.

Commands (run from the repository root):

    python3 tools/release.py prepare --test 143 [--build N] [--previous-tag T]
    python3 tools/release.py check [--release]
    python3 tools/release.py product [--since REF]
    python3 tools/release.py field {test,build,tag,notes,previous-tag,previous-commit}
    python3 tools/release.py verify-checkout
    python3 tools/release.py verify-sources UPSTREAM [--receipt FILE] [--stage DIR]
    python3 tools/release.py mac-cases CHECKER OUTPUT_DIR
    python3 tools/release.py package RELEASE_DIR          (the build job, after the IPA is built)
    python3 tools/release.py inventory DIR... --artifact NAME [--root DIR] [--out FILE]
    python3 tools/release.py publish PACKAGE_DIR          (the release workflow only)
    python3 tools/release.py published [--from DIR]      (after the publication)

``published`` checks the three public files of the declared release: fetched
without any token (or read from --from DIR), they must agree with
SHA256SUMS.txt, the declared build number and, file for file, the commit of the
local tag, whose own request must ask for that publication.

``verify-sources`` takes a checkout of the pinned upstream LoopCtrl commit to
which patches/loopctrl/apply_patch.py and apply_ngg2.py were applied.
"""
import argparse
import base64
import hashlib
import http.client
import importlib.util
import io
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(os.environ.get('RELEASE_ROOT') or Path(__file__).resolve().parents[1]).resolve()
REQUEST = 'release/request.json'
IDENTITY = 'release/product-identity.json'
MAC_CASES = 'patches/loopctrl/mac-cases.json'
NATIVE_MANIFEST = 'patches/loopctrl/ngg2-manifest.json'
SCHEMA = 'necrogold-release-request-v1'
IDENTITY_SCHEMA = 'necrogold-product-identity-v1'
MAC_CASES_SCHEMA = 'necrogold-mac-cases-v1'
FILES_SCHEMA = 'necrogold-artifact-files-v1'
REPOSITORY = 'shuhei0720/necrogold-automation'
TRUNK = 'main'
TAG = re.compile(r'test([1-9][0-9]{0,4})-build([1-9][0-9]{0,6})')
HEX40 = re.compile(r'[0-9a-f]{40}')
HEX64 = re.compile(r'[0-9a-f]{64}')
OVERRIDE = re.compile(r'^(BASELINE_NAV$|NECRO_TEST|NECRO_NAV|NG2_TEST|NECRO[0-9]+_)')
MACHO_MAGICS = frozenset(bytes.fromhex(value) for value in (
    'feedface', 'cefaedfe', 'feedfacf', 'cffaedfe', 'cafebabe', 'bebafeca', 'cafebabf', 'bfbafeca'))
ASSETS = {'LoopCtrl.ipa': 'LoopCtrl.ipa', 'source.zip': 'code-source.zip'}
PUBLISHED = (*ASSETS, 'SHA256SUMS.txt')
SOURCE_PREFIX = 'necrogold-automation/'


class Refused(Exception):
    """The declaration, the checkout or the remote state is not what a release needs."""


def require(condition, message):
    if not condition:
        raise Refused(message)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args, cwd=None):
    return subprocess.check_output(['git', *args], cwd=str(cwd or ROOT))


def git_ok(*args):
    return subprocess.run(['git', *args], cwd=str(ROOT), stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def head_commit():
    return git('rev-parse', 'HEAD').decode().strip()


# ---------------------------------------------------------------- product

def is_product(path):
    """False for documentation, tests and development tools; True for everything else.

    New top-level files and directories are product until they are listed here.
    """
    if path in ('README.md', 'AGENTS.md', '.gitignore'):
        return False
    if path.startswith(('docs/', 'tests/', 'tools/', 'release/')):
        return False
    return re.fullmatch(r'patches/loopctrl/test_[^/]*\.py', path) is None


def product_rows(commit):
    """Sorted (path, mode, type, object id) of the product files of a commit."""
    rows = []
    for record in git('ls-tree', '-r', '-z', commit).split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        mode, kind, oid = meta.decode().split()
        path = path.decode('utf-8', 'surrogateescape')
        if is_product(path):
            rows.append((path, mode, kind, oid))
    return sorted(rows)


def product_digest(commit):
    digest = hashlib.sha256()
    for path, mode, kind, oid in product_rows(commit):
        digest.update(('%s %s %s\t%s\n' % (mode, kind, oid, path)).encode('utf-8', 'surrogateescape'))
    return digest.hexdigest()


def product_changes(old, new):
    """Sorted (status, path) of the product files that differ between two commits."""
    rows = []
    parts = git('diff', '--no-renames', '--name-status', '-z', old, new, '--').split(b'\0')
    for status, path in zip(parts[0::2], parts[1::2]):
        path = path.decode('utf-8', 'surrogateescape')
        if is_product(path):
            rows.append((status.decode(), path))
    return sorted(rows, key=lambda row: row[1])


# ---------------------------------------------------------------- request

def tag_of(request):
    return 'test%d-build%d' % (request['test'], request['build'])


def validate_form(request):
    """The declaration's own shape; nothing about Git or the remote."""
    require(isinstance(request, dict)
            and set(request) == {'schema', 'test', 'build', 'previous', 'product', 'notes', 'publish'},
            'the request must have exactly: schema, test, build, previous, product, notes, publish')
    require(type(request['publish']) is bool, 'publish must be true or false')
    require(request['schema'] == SCHEMA, 'the request schema must be ' + SCHEMA)
    for key in ('test', 'build'):
        require(type(request[key]) is int and request[key] > 0, key + ' must be a positive integer')
    require(TAG.fullmatch(tag_of(request)), 'test or build is out of range')
    previous = request['previous']
    require(isinstance(previous, dict) and set(previous) == {'tag', 'commit'},
            'previous must have exactly: tag, commit')
    match = isinstance(previous['tag'], str) and TAG.fullmatch(previous['tag'])
    require(match, 'previous.tag must look like test142-build5025')
    require(isinstance(previous['commit'], str) and HEX40.fullmatch(previous['commit']),
            'previous.commit must be a full commit id')
    require(request['build'] > int(match.group(2)), 'build must be greater than the previous build')
    require(request['test'] >= int(match.group(1)), 'test must not be lower than the previous test')
    require(isinstance(request['product'], str) and HEX64.fullmatch(request['product']),
            'product must be a SHA-256')
    require(request['notes'] == 'release/notes/test%d.md' % request['test'],
            'notes must be release/notes/test%d.md' % request['test'])
    return request


def load_request(commit=None):
    """The request of the working tree, or of a commit."""
    try:
        raw = (ROOT / REQUEST).read_bytes() if commit is None else git('show', commit + ':' + REQUEST)
    except (OSError, subprocess.CalledProcessError):
        raise Refused(REQUEST + ' does not exist')
    try:
        return validate_form(json.loads(raw))
    except ValueError as error:
        raise Refused('%s is not JSON: %s' % (REQUEST, error))


def tag_commit(tag):
    """The commit a local tag names, or None."""
    done = subprocess.run(['git', 'rev-parse', '-q', '--verify', 'refs/tags/%s^{commit}' % tag],
                          cwd=str(ROOT), capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def check(request, head, release=False):
    """The declaration against the repository; with release, against the commit to build."""
    previous = request['previous']
    require(git_ok('cat-file', '-e', previous['commit'] + '^{commit}'),
            'previous.commit is not in this repository (fetch the full history and the tags)')
    require(tag_commit(previous['tag']) == previous['commit'],
            'the tag %s does not name previous.commit' % previous['tag'])
    require(git_ok('merge-base', '--is-ancestor', previous['commit'], head),
            'the previous release is not an ancestor of this commit')
    notes = subprocess.run(['git', 'show', '%s:%s' % (head, request['notes'])], cwd=str(ROOT),
                           capture_output=True)
    require(notes.returncode == 0 and notes.stdout.strip(), request['notes'] + ' is missing or empty in the commit')
    if release:
        actual = product_digest(head)
        require(request['product'] == actual,
                'the product files differ from the declaration (declared %s, this commit %s): '
                'run tools/release.py prepare again' % (request['product'][:12], actual[:12]))
        existing = tag_commit(tag_of(request))
        require(existing in (None, head),
                'the tag %s already names another commit (%s): declare a new build number'
                % (tag_of(request), existing))
    return request


SEAL = 'patches/loopctrl/ngg2-manifest.json'
SEALED_ROOTS = {'ngg2': 'patches/loopctrl/ngg2', 'ring_native': 'tools/ring_native'}


def unsealed_sources(commit):
    """The native sources of a commit whose bytes differ from their seal in the manifest.

    The macOS build refuses such a source (asset_hash_mismatch).  prepare asks
    here, before a rehearsal is spent on it: TEST159, TEST161 and TEST162 each
    found it only there.
    """
    shown = subprocess.run(['git', 'show', '%s:%s' % (commit, SEAL)], cwd=str(ROOT), capture_output=True)
    if shown.returncode:
        return []
    differing = []
    for entry in json.loads(shown.stdout).get('additions', {}).values():
        path = '%s/%s' % (SEALED_ROOTS.get(entry.get('source_root', 'ngg2')), entry.get('source'))
        raw = subprocess.run(['git', 'show', '%s:%s' % (commit, path)], cwd=str(ROOT), capture_output=True)
        if raw.returncode or hashlib.sha256(raw.stdout).hexdigest() != entry.get('sha256'):
            differing.append(path)
    return sorted(differing)


def prepare(args):
    head = head_commit()
    dirty = [line[3:] for line in git('status', '--porcelain', '--untracked-files=all').decode().splitlines()
             if is_product(line[3:].strip('"'))]
    require(not dirty, 'commit the product changes first: ' + ', '.join(dirty[:8]))
    unsealed = unsealed_sources(head)
    require(not unsealed, 'a native source differs from its seal in %s (record its SHA-256 there and commit): %s'
            % (SEAL, ', '.join(unsealed[:8])))
    current = None
    if (ROOT / REQUEST).exists():
        current = load_request()
    if args.previous_tag:
        previous_tag = args.previous_tag
    else:
        require(current is not None, 'the first request needs --previous-tag')
        # The current request names the previous release once its tag exists.
        previous_tag = tag_of(current) if tag_commit(tag_of(current)) else current['previous']['tag']
    match = TAG.fullmatch(previous_tag)
    require(match, 'the previous tag must look like test142-build5025')
    commit = tag_commit(previous_tag)
    require(commit, 'the tag %s is not in this repository (git fetch --tags)' % previous_tag)
    build = args.build
    if build is None:
        build = max(int(match.group(2)), current['build'] if current else 0) + 1
    request = {'schema': SCHEMA, 'test': args.test, 'build': build,
               'previous': {'tag': previous_tag, 'commit': commit},
               'product': product_digest(head), 'notes': 'release/notes/test%d.md' % args.test,
               'publish': False}
    validate_form(request)
    require(tag_commit(tag_of(request)) is None, 'the tag %s exists already' % tag_of(request))
    (ROOT / REQUEST).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / REQUEST).write_text(json.dumps(request, indent=1) + '\n')
    changes = product_changes(commit, head)
    print('%s: build %d, product %s' % (tag_of(request), build, request['product'][:12]))
    print('%d product file(s) differ from %s:' % (len(changes), previous_tag))
    for status, path in changes:
        print('  %s %s' % (status, path))
    if not (ROOT / request['notes']).exists():
        print('write %s (the Release text), then commit it with %s' % (request['notes'], REQUEST))
    print('this request builds and checks only; tools/release.py approve asks for the publication')
    return 0


def approve():
    """Ask for the publication of the declared build: the one step that makes a push to the trunk public."""
    request = check(load_request(), head_commit(), release=True)
    if request['publish']:
        print('%s: the request asks for publication already' % tag_of(request))
        return 0
    request['publish'] = True
    # The commit that asks for the publication must pass the document check of
    # CI (README links the release, docs/status.md names it): asked for here,
    # a failure there is found only after the push to the trunk.
    spec = importlib.util.spec_from_file_location('check_docs', str(Path(__file__).resolve().parent / 'check_docs.py'))
    documents = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(documents)
    documents.ROOT = ROOT
    problems = documents.current_release(request)
    require(not problems, '%s is not asked for yet: %s' % (tag_of(request), '; '.join(problems)))
    (ROOT / REQUEST).write_text(json.dumps(request, indent=1) + '\n')
    print('%s: the request now asks for publication; commit %s and push it to %s'
          % (tag_of(request), REQUEST, TRUNK))
    return 0


# ---------------------------------------------------------------- checkout and sources

def verify_checkout():
    """The working tree is exactly the commit CI was asked to build."""
    head = head_commit()
    require(os.environ.get('GITHUB_SHA', head) == head, 'the checkout is not the commit this run was started for')
    changed = git('status', '--porcelain', '--untracked-files=all').decode().splitlines()
    require(not changed, 'the working tree differs from the commit: ' + ', '.join(changed[:8]))
    return head


def reject_overrides():
    names = sorted(name for name in os.environ if OVERRIDE.match(name))
    require(not names, 'fixture override variables are set: ' + ', '.join(names))


def load_identity():
    identity = json.loads((ROOT / IDENTITY).read_bytes())
    require(identity.get('schema') == IDENTITY_SCHEMA, IDENTITY + ' has an unknown schema')
    return identity


UPSTREAM = {'repository': re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+'), 'commit': re.compile(r'[0-9a-f]{40}')}


def upstream(name):
    """The upstream repository or commit the product is built on (the workflows check it out)."""
    value = load_identity().get('upstream_' + name)
    require(isinstance(value, str) and UPSTREAM[name].fullmatch(value),
            '%s: upstream_%s is not a %s' % (IDENTITY, name,
                                             'full commit id' if name == 'commit' else 'GitHub owner/name'))
    return value


def _module(name):
    path = ROOT / 'patches/loopctrl' / (name + '.py')
    spec = importlib.util.spec_from_file_location('release_' + name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plain_file(path):
    require(path.is_file() and not path.is_symlink(), 'not a regular file: %s' % path)
    return path.read_bytes()


def verify_sources(upstream, stage=None):
    """The staged native sources are exactly the sealed, reviewed ones.

    Returns the receipt.  Every expectation that is not a hash is read from
    release/product-identity.json, so a change of the API version, compiler
    profile or a capability is one visible line there.
    """
    reject_overrides()
    upstream = Path(upstream).resolve()
    identity = load_identity()
    manifest_raw = _plain_file(ROOT / NATIVE_MANIFEST)
    manifest = json.loads(manifest_raw)
    try:
        sealed = _module('verify_package').inspect_native_sources(upstream, ROOT)
    except (ValueError, OSError) as error:
        raise Refused('the staged native sources are not the sealed ones: %s' % error)
    sources = {name: row['patched_sha256'] for name, row in manifest['files'].items()}
    sources.update({name: row['sha256'] for name, row in manifest['additions'].items()})
    require(len(sources) == len(manifest['files']) + len(manifest['additions']),
            'a native source is listed as both patched and added')
    require(sources == sealed['native_source_sha256'], 'the sealed source list differs from the manifest')
    require(len(sources) == identity['native_sources'],
            'expected %d native sources, the manifest has %d' % (identity['native_sources'], len(sources)))
    for name, digest in sorted(sources.items()):
        path = Path(name)
        require(not path.is_absolute() and '..' not in path.parts, 'unsafe native path: ' + name)
        require(sha256(_plain_file(upstream / path)) == digest, 'staged native source differs: ' + name)
    facts = {key: value for key, value in sealed.items()
             if key not in ('native_source_sha256', 'native_manifest_sha256')}
    require(facts == identity['sealed'],
            'the sealed identity differs from %s: %s' % (IDENTITY, sorted(
                key for key in set(facts) | set(identity['sealed']) if facts.get(key) != identity['sealed'].get(key))))
    commit = git('rev-parse', 'HEAD', cwd=upstream).decode().strip()
    require(commit == identity['upstream_commit'] == manifest.get('upstream_commit'),
            'the upstream checkout is not the pinned commit')
    applier = _module('apply_ngg2')
    additions = {}
    for name, row in sorted(manifest['additions'].items()):
        try:
            source = applier.addition_source(ROOT / 'patches/loopctrl/ngg2', name, row)
        except ValueError as error:
            raise Refused('the added source %s is not usable: %s' % (name, error))
        require(sha256(_plain_file(source)) == sources[name], 'the added source differs from the manifest: ' + name)
        additions[name] = source.resolve().relative_to(ROOT).as_posix()
    ring = json.loads(_plain_file(ROOT / 'necroprobe/ring_native_manifest.json'))
    require(len(ring['sources']) == identity['ring_sources'], 'the ring engine source list changed')
    for name, digest in sorted(ring['sources'].items()):
        require(sha256(_plain_file(ROOT / name)) == digest, 'ring engine source differs: ' + name)
    r12 = json.loads(_plain_file(ROOT / 'docs/r12-source-manifest.json'))['files']
    tracked = {path.decode('utf-8', 'surrogateescape')
               for path in git('ls-files', '-z', 'legacy/r12').split(b'\0') if path}
    require(len(r12) == identity['r12_files'] and tracked == {'legacy/r12/' + name for name in r12},
            'the preserved R12 file list changed')
    for name, digest in sorted(r12.items()):
        require(sha256(_plain_file(ROOT / 'legacy/r12' / name)) == digest, 'preserved R12 file differs: ' + name)
    if stage is not None:
        stage = Path(stage)
        for name in sorted(sources):
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(upstream / name), str(destination))
            require(sha256(destination.read_bytes()) == sources[name], 'the staged copy differs: ' + name)
    return {'schema': 'necrogold-native-sources-v1', 'commit': head_commit(), 'upstream_commit': commit,
            'native_manifest_sha256': sha256(manifest_raw), 'sealed': facts, 'native_sources': sources,
            'added_from': additions, 'ring_sources': len(ring['sources']), 'r12_files': len(r12)}


def mac_cases(checker, output):
    """The Swift checker ran exactly the declared cases, each of them qualified."""
    declared = json.loads((ROOT / MAC_CASES).read_bytes())
    require(declared.get('schema') == MAC_CASES_SCHEMA, MAC_CASES + ' has an unknown schema')
    rows = [row for row in declared['checkers'] if row['checker'] == checker]
    require(len(rows) == 1, 'no single entry for %s in %s' % (checker, MAC_CASES))
    row = rows[0]
    require(row['cases'] and len(set(row['cases'])) == len(row['cases']), 'the declared cases are empty or repeated')
    evidence = json.loads((Path(output) / row['evidence']).read_bytes())
    ran = evidence.get('cases')
    require(isinstance(ran, dict), 'the evidence of %s has no cases' % checker)
    missing = sorted(set(row['cases']) - set(ran))
    extra = sorted(set(ran) - set(row['cases']))
    require(not missing and not extra, '%s: cases not run: %s; cases not declared: %s' % (checker, missing, extra))
    failed = sorted(name for name, value in ran.items()
                    if not isinstance(value, dict) or value.get('qualified') is not True)
    require(not failed, '%s: cases without a qualified result: %s' % (checker, failed))
    for name, value in sorted(ran.items()):
        # A pass after failed attempts is a pass, but never a silent one.
        if value.get('failed_attempts'):
            print('%s: %s passed after %d failed attempt(s): %s'
                  % (checker, name, len(value['failed_attempts']), value['failed_attempts']))
    return len(ran)


# ---------------------------------------------------------------- package

def ipa_versions(path):
    """CFBundleVersion of the app and of the embedded test runner."""
    base = 'Payload/LoopCtrlAllInOne.app/'
    with zipfile.ZipFile(str(path)) as archive:
        return [plistlib.loads(archive.read(base + name)).get('CFBundleVersion')
                for name in ('Info.plist', 'PlugIns/LoopCtrlUITests.xctest/Info.plist')]


def macho_inventory(ipa):
    """Every Mach-O file of the IPA with its SHA-256, without running any."""
    rows = []
    with zipfile.ZipFile(str(ipa)) as archive:
        require(archive.testzip() is None, 'the IPA has a CRC error')
        for info in archive.infolist():
            if info.is_dir():
                continue
            with archive.open(info) as member:
                magic = member.read(4)
                if magic not in MACHO_MAGICS:
                    continue
                digest = hashlib.sha256(magic)
                for block in iter(lambda: member.read(65536), b''):
                    digest.update(block)
            rows.append({'path': info.filename, 'bytes': info.file_size, 'sha256': digest.hexdigest(),
                         'magic': magic.hex()})
    expected = load_identity()['macho_files']
    require(len(rows) == expected and len({row['path'] for row in rows}) == expected,
            'expected %d Mach-O files in the IPA, found %d' % (expected, len(rows)))
    return {'schema': 'necrogold-ipa-macho-v1', 'ipa_sha256': sha256(Path(ipa).read_bytes()), 'files': rows}


def _archive_mode(info, expected):
    if expected == '100644' and info.create_system == 0 and info.external_attr == 0:
        return 'git100644_dos_omits_unix_mode'
    if (expected in ('100644', '100755') and info.create_system == 3 and info.external_attr & 0xffff == 0
            and info.external_attr >> 16 == int(expected, 8)):
        return 'explicit_unix_' + expected
    raise Refused('a file mode in the source archive differs from Git: ' + info.filename)


def commit_blobs(code):
    """{path: (mode, object id, bytes)} of every file of a commit, which holds regular files only."""
    files = {}
    for record in git('ls-tree', '-r', '-z', code).split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        mode, kind, oid = meta.decode().split()
        require(kind == 'blob' and mode in ('100644', '100755'),
                'the source must hold only regular files: ' + path.decode('utf-8', 'replace'))
        files[path.decode()] = (mode, oid)
    process = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=str(ROOT), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE)
    raw, _ = process.communicate(('\n'.join(oid for _, oid in files.values()) + '\n').encode())
    require(process.returncode == 0, 'reading the Git blobs failed')
    cursor = 0
    for path, (mode, oid) in files.items():
        end = raw.index(b'\n', cursor)
        header = raw[cursor:end].decode().split()
        require(header[:2] == [oid, 'blob'], 'reading the Git blobs failed: ' + path)
        size = int(header[2])
        files[path] = (mode, oid, raw[end + 1:end + 1 + size])
        cursor = end + 2 + size
    require(cursor == len(raw), 'unexpected data after the Git blobs')
    return files


def source_archive(out):
    """git archive of HEAD, checked byte for byte against the Git blobs."""
    code = head_commit()
    out = Path(out).resolve()
    git('archive', '--format=zip', '--prefix=' + SOURCE_PREFIX, '--output=' + str(out), code)
    blobs = commit_blobs(code)
    files, modes = {}, {}
    with zipfile.ZipFile(str(out)) as archive:
        require(archive.testzip() is None, 'the source archive has a CRC error')
        members = [item for item in archive.infolist() if not item.is_dir()]
        require(len(members) == len(blobs) and {item.filename for item in members}
                == {SOURCE_PREFIX + p for p in blobs},
                'the source archive does not hold exactly the files of the commit')
        for path, (mode, oid, original) in blobs.items():
            member = archive.getinfo(SOURCE_PREFIX + path)
            require(archive.read(member) == original, 'a file of the source archive differs from Git: ' + path)
            kind = _archive_mode(member, mode)
            modes[kind] = modes.get(kind, 0) + 1
            files[path] = {'mode': mode, 'git_blob': oid, 'bytes': len(original), 'sha256': sha256(original)}
    return {'schema': 'necrogold-source-archive-v1', 'commit': code, 'archive': out.name,
            'sha256': sha256(out.read_bytes()), 'files': files, 'mode_representations': modes}


def run_identity():
    """What ties a file list to one CI run (empty outside CI)."""
    identity = {'commit': head_commit()}
    for key, name in (('run_id', 'GITHUB_RUN_ID'), ('run_attempt', 'GITHUB_RUN_ATTEMPT')):
        if os.environ.get(name):
            identity[key] = int(os.environ[name])
    return identity


def inventory(directories, artifact, root=None, build=None):
    """Size and SHA-256 of every regular file below the directories."""
    directories = [Path(directory).resolve() for directory in directories]
    root = Path(root).resolve() if root else (directories[0] if len(directories) == 1 else None)
    require(root is not None, 'several directories need --root')
    files = {}
    for directory in directories:
        for path in sorted(directory.rglob('*')):
            if path.is_file() and not path.is_symlink() and path.name != 'artifact-files.json':
                raw = path.read_bytes()
                files[path.relative_to(root).as_posix()] = {'bytes': len(raw), 'sha256': sha256(raw)}
    require(files, 'no files to list')
    listing = {'schema': FILES_SCHEMA, 'artifact': artifact, **run_identity(), 'files': files}
    if build is not None:
        listing['build'] = build
    return listing


def package(directory):
    """Complete the directory that holds the built IPA into the package the release publishes.

    Adds the Mach-O list, the complete source of this commit and the file list
    that ties everything to this commit, build number and CI run.
    """
    directory = Path(directory).resolve()
    code = verify_checkout()
    request = check(load_request(), code, release=True)
    ipa = directory / 'LoopCtrl.ipa'
    built = json.loads(_plain_file(directory / 'build-manifest.json'))
    require(built.get('driver_commit') == code, 'the IPA was built from another commit')
    require(built.get('upstream_commit') == load_identity()['upstream_commit'],
            'the IPA was built from another upstream commit')
    require(built.get('ipa_sha256') == sha256(_plain_file(ipa)), 'the build record describes another IPA')
    versions = ipa_versions(ipa)
    require(versions == [str(request['build'])] * 2 and str(built.get('build')) == str(request['build']),
            'the IPA carries build %s, the request declares %d' % (versions, request['build']))
    macho = macho_inventory(ipa)
    (directory / 'ipa-macho-inventory.json').write_text(json.dumps(macho, indent=1) + '\n')
    source = source_archive(directory / 'code-source.zip')
    (directory / 'code-source-manifest.json').write_text(json.dumps(source, indent=1) + '\n')
    listing = inventory([directory], 'package', build=request['build'])
    (directory / 'artifact-files.json').write_text(json.dumps(listing, indent=1) + '\n')
    return {'tag': tag_of(request), 'commit': code, 'build': request['build'],
            'ipa': {'bytes': ipa.stat().st_size, 'sha256': macho['ipa_sha256']},
            'source': {'bytes': (directory / 'code-source.zip').stat().st_size, 'sha256': source['sha256'],
                       'files': len(source['files'])},
            'macho': {row['path']: row['sha256'] for row in macho['files']},
            'package_files': sorted(listing['files'])}


# ---------------------------------------------------------------- published

def asset_request(tag, name):
    """The anonymous request for one file of a public release: no token, no Authorization header."""
    return urllib.request.Request('https://github.com/%s/releases/download/%s/%s' % (REPOSITORY, tag, name),
                                  headers={'User-Agent': 'necrogold-release-check'})


def fetch(request):
    """The bytes a request answers, redirects followed."""
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def check_sums(assets):
    require('SHA256SUMS.txt' in assets, 'the SHA-256 of the files was not checked: no SHA256SUMS.txt')
    lines = assets['SHA256SUMS.txt'].decode('ascii', 'replace').split('\n')
    ended = lines.pop() == ''
    rows = [re.fullmatch(r'([0-9a-f]{64})  (.+)', line) for line in lines]
    require(ended and all(rows) and sorted(row.group(2) for row in rows) == sorted(ASSETS),
            'SHA256SUMS.txt must hold exactly one line for LoopCtrl.ipa and one for source.zip, '
            'it holds: %r' % lines)
    differing = ['%s differs from its SHA-256 in SHA256SUMS.txt' % row.group(2) for row in rows
                 if row.group(2) in assets and sha256(assets[row.group(2)]) != row.group(1)]
    require(not differing, '; '.join(differing))
    absent = sorted(set(ASSETS) - set(assets))
    require(not absent, 'the SHA-256 of %s was not checked: not read' % ', '.join(absent))
    return 'SHA256SUMS.txt: one line each for LoopCtrl.ipa and source.zip, both SHA-256 agree'


def check_ipa(raw, build):
    with tempfile.TemporaryDirectory(prefix='published-') as holder:
        path = Path(holder) / 'LoopCtrl.ipa'
        path.write_bytes(raw)
        try:
            versions = ipa_versions(path)
        except Exception as error:  # whatever is wrong with the file, it is not the declared IPA
            raise Refused('the build number of LoopCtrl.ipa cannot be read: %r' % error)
    require(versions == [str(build)] * 2, 'LoopCtrl.ipa carries CFBundleVersion %s, the declaration says %d'
            % (versions, build))
    return 'LoopCtrl.ipa: CFBundleVersion %d (app and test runner)' % build


def check_tagged_request(tag, commit, request):
    """The request of the tagged commit declares this release and asks for its publication."""
    try:
        declared = load_request(commit)
    except Refused as error:
        raise Refused('at the tag %s: %s' % (tag, error))
    problems = []
    if (declared['test'], declared['build']) != (request['test'], request['build']):
        problems.append('declares test %d build %d, not test %d build %d'
                        % (declared['test'], declared['build'], request['test'], request['build']))
    if declared['publish'] is not True:
        problems.append('does not ask for publication')
    require(not problems, 'the request at the tag %s %s' % (tag, ' and '.join(problems)))
    return 'tag %s is commit %s: its request declares this release and asks for publication' % (tag, commit)


def check_source(raw, commit):
    """source.zip holds exactly the files of the commit, byte for byte and with Git's file modes, below one folder.

    A folder entry is accepted only as an empty parent folder of a file of the commit.
    """
    blobs = commit_blobs(commit)
    folders = {SOURCE_PREFIX + path[:cut + 1] for path in blobs for cut in range(len(path)) if path[cut] == '/'}
    folders.add(SOURCE_PREFIX)
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            held, extra, different, modes = set(), [], [], []
            for member in archive.infolist():
                inside = member.filename.startswith(SOURCE_PREFIX)
                path = member.filename[len(SOURCE_PREFIX):] if inside else member.filename
                if member.is_dir():
                    kind = stat.S_IFMT(member.external_attr >> 16)
                    if (member.filename not in folders or member.file_size or archive.read(member)
                            or kind not in (0, stat.S_IFDIR)):
                        extra.append(path)
                    continue
                if not inside or path not in blobs or path in held:
                    extra.append(path)
                    continue
                held.add(path)
                if archive.read(member) != blobs[path][2]:
                    different.append(path)
                try:
                    _archive_mode(member, blobs[path][0])
                except Refused:
                    modes.append(path)
    except Refused:
        raise
    except Exception as error:  # a damaged archive is not the source of the commit
        raise Refused('source.zip cannot be read: %r' % error)
    wrong = ['%s: %s' % (label, ', '.join(sorted(paths)[:8]) + (' (%d in all)' % len(paths) if len(paths) > 8 else ''))
             for label, paths in (('missing', set(blobs) - held), ('extra', extra), ('different', different),
                                  ('with another file mode', modes))
             if paths]
    require(not wrong, 'source.zip differs from the commit %s; %s' % (commit[:12], '; '.join(wrong)))
    return 'source.zip holds exactly the %d files of that commit, byte for byte and with the same file modes' % len(blobs)


def published(directory=None):
    """Check the public files of the release HEAD declares; every failed check is reported."""
    request = load_request(head_commit())
    tag = tag_of(request)
    assets, passed, problems = {}, [], []
    for name in PUBLISHED:
        source = asset_request(tag, name) if directory is None else Path(directory) / name
        try:
            assets[name] = fetch(source) if directory is None else source.read_bytes()
        except (OSError, ValueError, http.client.HTTPException) as error:
            problems.append('%s could not be read from %s: %s'
                            % (name, source.full_url if directory is None else source, error))

    def checked(check_of, *args):
        try:
            passed.append(check_of(*args))
        except Refused as error:
            problems.append(str(error))

    checked(check_sums, assets)
    if 'LoopCtrl.ipa' in assets:
        checked(check_ipa, assets['LoopCtrl.ipa'], request['build'])
    commit = tag_commit(tag)
    if commit is None:
        problems.append('the tag %s is not in this repository (the tagged request and source.zip were not '
                        'checked): run git fetch origin tag %s --no-tags' % (tag, tag))
    else:
        checked(check_tagged_request, tag, commit, request)
        if 'source.zip' in assets:
            checked(check_source, assets['source.zip'], commit)
    require(not problems, '%s: %d check(s) failed\n  - %s' % (tag, len(problems), '\n  - '.join(problems)))
    for line in passed:
        print('ok  ' + line)
    for name in PUBLISHED:
        print('%s  %d bytes  sha256 %s' % (name, len(assets[name]), sha256(assets[name])))
    return 0


# ---------------------------------------------------------------- publish

class GitHub:
    """The few GitHub calls a release needs, through the gh command."""

    def __init__(self, repository):
        self.repository = repository

    def call(self, path, method='GET', body=None, missing_ok=False):
        command = ['gh', 'api', 'repos/%s/%s' % (self.repository, path)]
        if method != 'GET':
            command[2:2] = ['--method', method]
        if body is not None:
            command[2:2] = ['--input', '-']
        done = subprocess.run(command, input=None if body is None else json.dumps(body).encode(),
                              capture_output=True)
        if done.returncode:
            text = (done.stdout + done.stderr).decode(errors='replace')
            if missing_ok and 'Not Found' in text:
                return None
            raise Refused('%s %s: %s' % (method, path, text[-800:]))
        return json.loads(done.stdout) if done.stdout.strip() else None

    def upload(self, tag, path):
        subprocess.run(['gh', 'release', 'upload', tag, str(path), '--repo', self.repository], check=True)


def verify_package(package, request, code):
    """The package directory is the one this run built: {asset name: bytes}."""
    package = Path(package)
    listing = json.loads(_plain_file(package / 'artifact-files.json'))
    require(listing.get('schema') == FILES_SCHEMA and listing.get('artifact') == 'package',
            'the package has no file list of its own')
    require(listing.get('commit') == code, 'the package was built from another commit')
    require(listing.get('build') == request['build'], 'the package was built with another build number')
    if os.environ.get('GITHUB_RUN_ID'):
        require(listing.get('run_id') == int(os.environ['GITHUB_RUN_ID']), 'the package is from another run')
    present = {path.relative_to(package).as_posix() for path in package.rglob('*')
               if path.is_file() and path.name != 'artifact-files.json'}
    require(present == set(listing['files']), 'the package does not hold exactly its listed files')
    for name, row in listing['files'].items():
        raw = _plain_file(package / name)
        require(len(raw) == row['bytes'] and sha256(raw) == row['sha256'], 'a package file differs: ' + name)
    assets = {name: (package / origin).read_bytes() for name, origin in ASSETS.items()}
    require(ipa_versions(package / ASSETS['LoopCtrl.ipa']) == [str(request['build'])] * 2,
            'the IPA does not carry the declared build number')
    built = json.loads(_plain_file(package / 'build-manifest.json'))
    require(built.get('driver_commit') == code and built.get('ipa_sha256') == sha256(assets['LoopCtrl.ipa'])
            and str(built.get('build')) == str(request['build']), 'the build record does not describe this IPA')
    source = json.loads(_plain_file(package / 'code-source-manifest.json'))
    require(source.get('commit') == code and source.get('sha256') == sha256(assets['source.zip']),
            'the source record does not describe this source archive')
    table = ''.join('%s  %s\n' % (sha256(assets[name]), name) for name in ASSETS).encode('ascii')
    assets['SHA256SUMS.txt'] = table
    return assets


REGRESS_RESULTS = 'regress-results-v2'


def forgiven(parts):
    """{module: [test: outcome]} of the timed tests forgiven (FLAKY) in the CI parts (tools/regress.py)."""
    rows = {}
    for part in parts:
        data = json.loads((Path(part) / 'results.json').read_text())
        require(data.get('schema') == REGRESS_RESULTS, '%s/results.json is not a %s file' % (part, REGRESS_RESULTS))
        for module, texts in data.get('flaky', {}).items():
            rows.setdefault(module, []).extend(texts)
    return rows


def release_body(notes, request, code, assets, changes, flaky=None):
    lines = [notes.rstrip('\n'), '', '---', '',
             '- 版: TEST%d / build %d（`CFBundleVersion`）' % (request['test'], request['build']),
             '- ソースのコミット: `%s`' % code,
             '- 前の版: `%s`（`%s`）' % (request['previous']['tag'], request['previous']['commit'][:12]), '',
             '| ファイル | bytes | SHA-256 |', '| --- | ---: | --- |']
    for name in sorted(assets):
        lines.append('| `%s` | %d | `%s` |' % (name, len(assets[name]), sha256(assets[name])))
    if flaky is None:
        lines += ['', '- 時間を測る試験の許容（FLAKY）: 不明（試験の結果を渡していない）']
    elif not flaky:
        lines += ['', '- 時間を測る試験の許容（FLAKY）: なし']
    else:
        lines += ['', '- 時間を測る試験の許容（FLAKY）: %d件（並列では不合格、単独で合格）'
                  % sum(len(texts) for texts in flaky.values())]
        lines += ['  - `%s` %s' % (module, text) for module in sorted(flaky) for text in sorted(flaky[module])]
    lines += ['', '<details><summary>前の版から変わった製品ファイル: %d</summary>' % len(changes), '']
    lines += ['- `%s` %s' % (status, path) for status, path in changes]
    lines += ['', '</details>', '']
    return '\n'.join(lines)


def publish(github, request, code, assets, body, workdir, log=print):
    """Tag the commit, upload the assets to a draft, check them and make it public.

    Nothing that is already public is changed: a public release with this tag
    is accepted only if it holds exactly these assets.
    """
    require(request.get('publish') is True,
            'the request does not ask for publication (tools/release.py approve)')
    tag = tag_of(request)
    hashes = {name: sha256(raw) for name, raw in assets.items()}

    def on_trunk():
        difference = github.call('compare/%s...%s' % (code, TRUNK))
        require(difference['status'] in ('identical', 'ahead') and difference['behind_by'] == 0,
                'the commit is not on %s' % TRUNK)

    def holds(view, complete):
        rows = {row['name']: row for row in view['assets']}
        require(len(rows) == len(view['assets']) and set(rows) <= set(hashes),
                'the release holds an unexpected file')
        for name, row in rows.items():
            require(row['state'] == 'uploaded' and row['digest'] == 'sha256:' + hashes[name]
                    and row['size'] == len(assets[name]), 'a release file differs: ' + name)
        require(not complete or set(rows) == set(hashes), 'the release does not hold every file')
        return rows

    on_trunk()
    # A re-run of an older approve run executes that commit again: it publishes
    # only while main still asks for exactly this request, and never a build at
    # or below one already tagged.
    found = github.call('contents/release/request.json?ref=' + TRUNK)
    require(found.get('encoding') == 'base64', 'cannot read the request on %s' % TRUNK)
    require(json.loads(base64.b64decode(found['content'])) == request,
            'the request on %s is no longer this one: this run is superseded' % TRUNK)
    # The service answered this list whole, whatever per_page and page said,
    # when this was written (89 tags).  Should it page one day, the pages are
    # read to the end; a page that brings no new tag ends the reading, so a
    # service that keeps answering the whole list cannot hold this loop.
    seen, page = set(), 1
    while True:
        rows = github.call('git/matching-refs/tags/test?per_page=100&page=%d' % page) or []
        fresh = [row['ref'] for row in rows if row['ref'] not in seen]
        for ref in fresh:
            match = re.fullmatch(r'refs/tags/test\d+-build(\d+)', ref)
            if match and ref != 'refs/tags/' + tag:
                require(int(match.group(1)) < request['build'],
                        'build %d is not above the tagged %s' % (request['build'], ref[len('refs/tags/'):]))
        seen.update(fresh)
        if not fresh or len(rows) < 100:
            break
        page += 1
    # A draft has no tag of its own: a release found by its tag is public.
    previous = github.call('releases/tags/' + request['previous']['tag'], missing_ok=True)
    require(previous is not None and not previous.get('draft'),
            'the previous release %s is not public' % request['previous']['tag'])
    reference = github.call('git/ref/tags/' + tag, missing_ok=True)
    matches, page = [], 1
    while True:
        rows = github.call('releases?per_page=100&page=%d' % page)
        matches += [row for row in rows if row['tag_name'] == tag]
        for row in rows:
            require(row.get('name') != tag or row['tag_name'] == tag,
                    'a release named %s sits under another tag (%s): give it its tag by hand'
                    % (tag, row['tag_name']))
        if len(rows) < 100:
            break
        page += 1
    require(len(matches) <= 1, 'more than one release has the tag ' + tag)
    if matches and not matches[0]['draft']:
        require(reference is not None and reference['object']['sha'] == code, 'the public release names another commit')
        holds(matches[0], complete=True)
        log('already public with exactly these files: ' + tag)
        return matches[0]
    if reference is None:
        reference = github.call('git/refs', 'POST', {'ref': 'refs/tags/' + tag, 'sha': code})
    require(reference['ref'] == 'refs/tags/' + tag and reference['object']['type'] == 'commit'
            and reference['object']['sha'] == code, 'the tag %s names another commit' % tag)
    if not matches:
        matches = [github.call('releases', 'POST', {'tag_name': tag, 'target_commitish': code, 'name': tag,
                                                    'body': body, 'draft': True, 'prerelease': True})]
    identifier = matches[0]['id']

    def draft():
        on_trunk()
        current = github.call('git/ref/tags/' + tag)
        require(current['object']['type'] == 'commit' and current['object']['sha'] == code,
                'the tag moved while publishing')
        view = github.call('releases/%d' % identifier)
        require(view['id'] == identifier and view['tag_name'] == tag and view['target_commitish'] == code
                and view['draft'] and view['prerelease'], 'the draft release changed while publishing')
        return view

    # A draft is not public: a file left there by an interrupted earlier attempt
    # is replaced, never trusted.
    for row in draft()['assets']:
        if (row['name'] not in hashes or row['state'] != 'uploaded'
                or row['digest'] != 'sha256:' + hashes[row['name']]):
            log('removing a stale draft file: ' + row['name'])
            github.call('releases/assets/%d' % row['id'], 'DELETE')
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    for name in sorted(hashes):
        if name not in holds(draft(), complete=False):
            (workdir / name).write_bytes(assets[name])
            github.upload(tag, workdir / name)
    # The service makes a draft that was edited without its tag_name public
    # under a tag of its own (untagged-...), where no link of the declared tag
    # finds it: the first publication by this tool ended so (2026-12-13,
    # test143-build5027).  Every edit names the tag, the draft is read again
    # before it becomes public, and the public release is the one the tag finds.
    view = draft()
    before = holds(view, complete=True)
    if view.get('body') != body:
        github.call('releases/%d' % identifier, 'PATCH', {'tag_name': tag, 'body': body})
        require({name: row['id'] for name, row in holds(draft(), complete=True).items()}
                == {name: row['id'] for name, row in before.items()}, 'the release files changed while publishing')
    result = github.call('releases/%d' % identifier, 'PATCH',
                         {'tag_name': tag, 'draft': False, 'prerelease': True, 'make_latest': 'false'})
    found = github.call('releases/tags/' + tag, missing_ok=True)
    require(result['id'] == identifier and result['tag_name'] == tag and not result['draft']
            and result['prerelease'] and result['target_commitish'] == code
            and found is not None and found['id'] == identifier and not found['draft'],
            'the release did not become public as declared')
    after = holds(found, complete=True)
    require({name: row['id'] for name, row in after.items()} == {name: row['id'] for name, row in before.items()},
            'the release files changed while publishing')
    log(json.dumps({'tag': tag, 'commit': code, 'release_id': identifier, 'url': result.get('html_url'),
                    'sha256': hashes, 'bytes': {name: len(raw) for name, raw in assets.items()}}, indent=1))
    return result


# ---------------------------------------------------------------- command line

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    sub = commands.add_parser('prepare', help='write release/request.json for the current commit')
    sub.add_argument('--test', type=int, required=True)
    sub.add_argument('--build', type=int, help='default: one more than the previous or the current request')
    sub.add_argument('--previous-tag', help='default: the current request once it is published')
    sub = commands.add_parser('check', help='check the request (with --release: against the commit to build)')
    sub.add_argument('--release', action='store_true')
    sub = commands.add_parser('product', help='print the product SHA-256 of HEAD')
    sub.add_argument('--since', metavar='REF', help='also list the product files that differ from REF')
    sub = commands.add_parser('field', help='print one value of the request')
    sub.add_argument('name', choices=('test', 'build', 'tag', 'notes', 'previous-tag', 'previous-commit', 'publish'))
    sub = commands.add_parser('upstream', help='print the upstream repository or commit of the product')
    sub.add_argument('name', choices=sorted(UPSTREAM))
    commands.add_parser('approve', help='ask for the publication of the declared build')
    commands.add_parser('verify-checkout', help='the working tree is exactly the commit to build')
    sub = commands.add_parser('verify-sources', help='the patched upstream holds exactly the sealed sources')
    sub.add_argument('upstream', type=Path)
    sub.add_argument('--receipt', type=Path)
    sub.add_argument('--stage', type=Path, help='copy the checked native sources here')
    sub = commands.add_parser('mac-cases', help='a Swift checker ran exactly its declared cases')
    sub.add_argument('checker')
    sub.add_argument('output', type=Path)
    sub = commands.add_parser('package', help='add the Mach-O list, the source and the file list to the built IPA')
    sub.add_argument('directory', type=Path)
    sub = commands.add_parser('inventory', help='write artifact-files.json for directories')
    sub.add_argument('directories', nargs='+', type=Path)
    sub.add_argument('--artifact', required=True)
    sub.add_argument('--root', type=Path)
    sub.add_argument('--out', type=Path, help='default: artifact-files.json in the root')
    sub.add_argument('--build', type=int)
    sub = commands.add_parser('publish', help='publish the package of this run (release workflow)')
    sub.add_argument('package', type=Path)
    sub.add_argument('--body-only', type=Path, metavar='FILE',
                     help='check the package and write the Release text, publish nothing')
    sub.add_argument('--results', type=Path, nargs='+', metavar='DIR',
                     help='the CI parts (tools/regress.py --results-only) whose forgiven tests the text lists')
    sub = commands.add_parser('published', help='check the published files of the declared release')
    sub.add_argument('--from', dest='directory', type=Path, help='read the three files from DIR, fetch nothing')
    args = parser.parse_args(argv)
    try:
        if args.command == 'published':
            return published(args.directory)
        if args.command == 'prepare':
            return prepare(args)
        if args.command == 'approve':
            return approve()
        if args.command == 'check':
            if (not args.release and not os.path.lexists(str(ROOT / REQUEST))
                    and not git('log', '-1', '--format=%H', 'HEAD', '--', REQUEST).strip()):
                # Everyday CI before the first release of this flow.  A release itself needs the
                # request, and a request that was declared once cannot be removed.
                print('no release is declared in this repository yet (%s never existed)' % REQUEST)
                return 0
            request = check(load_request(), head_commit(), release=args.release)
            print('%s: the request is consistent%s' % (tag_of(request), ' with this commit' if args.release else ''))
        elif args.command == 'product':
            print(product_digest('HEAD'))
            if args.since:
                for status, path in product_changes(args.since, 'HEAD'):
                    print('%s %s' % (status, path))
        elif args.command == 'field':
            request = load_request()
            if args.name.startswith('previous-'):
                print(request['previous'][args.name[len('previous-'):]])
            elif args.name == 'publish':
                print('true' if request['publish'] else 'false')
            else:
                print(tag_of(request) if args.name == 'tag' else request[args.name])
        elif args.command == 'upstream':
            print(upstream(args.name))
        elif args.command == 'verify-checkout':
            print('checkout is exactly ' + verify_checkout())
        elif args.command == 'verify-sources':
            receipt = verify_sources(args.upstream, args.stage)
            if args.receipt:
                args.receipt.parent.mkdir(parents=True, exist_ok=True)
                args.receipt.write_text(json.dumps(receipt, indent=1) + '\n')
            print('%d native sources, %d ring sources and %d preserved R12 files are the sealed ones'
                  % (len(receipt['native_sources']), receipt['ring_sources'], receipt['r12_files']))
        elif args.command == 'mac-cases':
            print('%s: %d declared case(s) ran' % (args.checker, mac_cases(args.checker, args.output)))
        elif args.command == 'package':
            print(json.dumps(package(args.directory), indent=1))
        elif args.command == 'inventory':
            listing = inventory(args.directories, args.artifact, args.root, args.build)
            out = args.out or (Path(args.root or args.directories[0]) / 'artifact-files.json')
            out.write_text(json.dumps(listing, indent=1) + '\n')
            print('%s: %d file(s) listed in %s' % (args.artifact, len(listing['files']), out))
        elif args.command == 'publish':
            code = verify_checkout()
            request = check(load_request(), code, release=True)
            assets = verify_package(args.package, request, code)
            body = release_body((ROOT / request['notes']).read_text(encoding='utf-8'), request, code, assets,
                                product_changes(request['previous']['commit'], code),
                                forgiven(args.results) if args.results else None)
            if args.body_only:
                args.body_only.write_text(body, encoding='utf-8')
                print('the package is the one this commit declares; nothing was published')
                return 0
            require(os.environ.get('GITHUB_REF') == 'refs/heads/' + TRUNK, 'a release is published from %s only' % TRUNK)
            publish(GitHub(os.environ.get('GITHUB_REPOSITORY', REPOSITORY)), request, code, assets, body,
                    Path(os.environ.get('RUNNER_TEMP', '.')) / 'release-assets')
    except Refused as error:
        print('refused: %s' % error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
