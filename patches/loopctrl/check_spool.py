#!/usr/bin/env python3
"""The files a run leaves on the phone (``NG2CycleSpool.swift``) on a real file system.

    python3 check_spool.py OUTPUT [--only SUITE ...]

Each suite is one host program: its fixture files in this order as
``main.swift`` and the app's spool.  A case passes when it ends with 0, prints
no ``FAIL`` line and one ``PASS`` line.  What the app writes in a format of its
own (PNG, raw DEFLATE) is read back here by another implementation.  In the
suite ``startup`` the spool also counts what it opens and reads (``observed``);
nothing else about it is changed.  Neither a phone nor the game is involved.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import zlib

from PIL import Image

import check_ngg2 as shared

HERE = Path(__file__).resolve().parent
SPOOL = HERE / 'ngg2/NG2CycleSpool.swift'
HELPERS = 'ngg2_cycle_spool116_tests.swift'
HELPERS_END = 'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
ALL = ('all',)
# suite: its fixture files, its cases
SUITES = {
    'files': (('ngg2_cycle_spool_tests.swift',), ALL),
    'reservation': (('ngg2_cycle_spool110_tests.swift',), ALL),
    'campaign': ((HELPERS,), (
        'quota', 'slot', 'seal', 'export', 'fault', 'alias', 'recovered_quota', 'diagnostic_unknown', 'record_integrity',
        'preseal', 'alias_integrity', 'published_quota', 'orphan_accounting', 'orphan_quota', 'damaged_owner',
        'recovery_namespace')),
    'startup': ((HELPERS, 'ngg2_cycle_spool126_tests.swift'), (
        'work', 'retained', 'hash', 'snapshot_parity', 'hash_file_safety', 'hash_short', 'hash_growth',
        '116-published_quota', '116-damaged_owner', '116-orphan_quota', '116-orphan_accounting', '116-alias_integrity',
        '116-recovered_quota', '116-recovery_namespace')),
    'compressed_read': (('ngg2_handover128_fixture_helpers.swift', 'ngg2_handover130_spool_tests.swift'), (
        'compressed', 'identity', 'lease', 'mutations', 'zero', 'invalid')),
}
COUNTERS = '''
enum NG2DiscoveryMetrics126 {
    static var metadataLoads = 0
    static var liveSources = 0
    static var peakSources = 0
    static var hashDepth = 0
    static var hashScratchBytes = 0
    static var beforeArtifactHash: ((String,Int32) throws -> Void)?
    static var beforeRead: ((Int32,Int) -> Int?)?
    static func opened() { liveSources += 1; peakSources = max(peakSources, liveSources) }
    static func closed() { liveSources -= 1 }
    static func allocated(_ bytes: Int) {
        if hashDepth > 0 { hashScratchBytes = max(hashScratchBytes, bytes) }
    }
    static func reset() {
        metadataLoads = 0; peakSources = liveSources; hashScratchBytes = 0
        beforeArtifactHash = nil; beforeRead = nil
    }
}
'''
OBSERVED = (
    ('    private var directoryFD: Int32 = -1\n', '    private var measuredRecovery126 = false\n'),
    ('            if recover {\n', '                measuredRecovery126 = true; NG2DiscoveryMetrics126.opened()\n'),
    ('    deinit { ', 'if measuredRecovery126 { NG2DiscoveryMetrics126.closed() }; '),
    ('            directoryFD = -1\n',
     '            if measuredRecovery126 { measuredRecovery126 = false; NG2DiscoveryMetrics126.closed() }\n'),
    ('    private func loadRegistered(verifyRasters: Bool) throws {\n', '        NG2DiscoveryMetrics126.metadataLoads += 1\n'),
    ('    private func artifactEntries(hashes: Bool) throws -> [ArtifactRef] {\n',
     '        if hashes { NG2DiscoveryMetrics126.hashDepth += 1 }\n'
     '        defer { if hashes { NG2DiscoveryMetrics126.hashDepth -= 1 } }\n'),
    ('            if hashes { ', 'try NG2DiscoveryMetrics126.beforeArtifactHash?(name,directoryFD); '),
    ('    private static func readBytes(_ descriptor: Int32, _ buffer: UnsafeMutableRawPointer, _ count: Int) -> Int {\n',
     '        if let result=NG2DiscoveryMetrics126.beforeRead?(descriptor,count) { return result }\n'),
)


def observed(source):
    """The spool with a count after each of these lines and after every ``Data(count:)``."""
    for line, added in OBSERVED:
        if source.count(line) != 1:
            raise SystemExit('the spool: the line to observe is found %d time(s): %s' % (source.count(line), line))
        source = source.replace(line, line + added)
    source, found = re.subn(r'^([ \t]*)var (\w+) = Data\(count: [^\n]+\)[ \t]*$',
                            r'\g<0>\n\1NG2DiscoveryMetrics126.allocated(\2.count)', source, flags=re.MULTILINE)
    if not found:
        raise SystemExit('the spool: no buffer to observe')
    return source + COUNTERS


def main_file(suite):
    files = [(HERE / name).read_text() for name in SUITES[suite][0]]
    if len(files) > 1 and SUITES[suite][0][0] == HELPERS:
        if files[0].count(HELPERS_END) != 1:
            raise SystemExit(HELPERS + ': the end of its helpers is not found once')
        files[0] = files[0].split(HELPERS_END)[0]
    return '\n'.join(files)


def decoded(record):
    """One bounded answer of the compressed read, opened without the app's code."""
    count, encoded = record['plain_bytes'], base64.b64decode(record['data_base64'], validate=True)
    if not (0 <= count <= 1024 * 1024 and len(encoded) <= 256 * 1024 and 0 <= record['lease_remaining_ns'] <= 300_000_000_000):
        return False
    if record['encoding'] == 'identity':
        plain = encoded
    else:
        inflate = zlib.decompressobj(-15)
        plain = inflate.decompress(encoded, count + 1)
        if record['encoding'] != 'deflate-raw' or not 0 < len(encoded) < count or not inflate.eof or inflate.unused_data:
            return False
    return len(plain) == count and hashlib.sha256(plain).hexdigest() == record['expected_sha256']


def read_back(suite, case, files, lines):
    """What the case wrote, or said it counted, as another reader sees it."""
    if suite == 'files':
        raw = files.with_suffix('.rgba').read_bytes()
        with Image.open(files.with_suffix('.png')) as image:
            return image.size == (896, 414) and image.mode == 'RGBA' and image.tobytes() == raw
    if suite == 'startup':
        return sum(line.startswith('METRICS126 ') for line in lines) == 1
    if suite == 'compressed_read':
        records = json.loads((files / 'compressed-fixture.json').read_bytes())
        return (bool(records) or case in ('mutations', 'invalid')) and all(map(decoded, records))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', type=Path)
    parser.add_argument('--only', nargs='+', choices=SUITES, default=list(SUITES))
    args = parser.parse_args()
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    failed, count = [], 0
    with tempfile.TemporaryDirectory(prefix='spool-') as temporary:
        stage = Path(temporary).resolve()

        def program(suite):
            folder = stage / suite; folder.mkdir()
            source = SPOOL.read_text()
            (folder / SPOOL.name).write_text(observed(source) if suite == 'startup' else source)
            (folder / 'main.swift').write_text(main_file(suite))
            shared.build(['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', folder / SPOOL.name, folder / 'main.swift',
                          '-o', folder / 'tests'], output, suite, 600)
            return folder / 'tests'

        with ThreadPoolExecutor(max(1, min(3, (os.cpu_count() or 1) - 1))) as pool:
            built = dict(zip(args.only, pool.map(program, args.only)))
        for suite in args.only:
            for case in SUITES[suite][1]:
                files = stage / ('files-%s-%s' % (suite, case))
                os.environ['NG2_SPOOL_PNG_OUTPUT'] = str(files)
                done = shared.run([built[suite], case, files], output, '%s-%s' % (suite, case), 300)
                lines = done.stdout.splitlines()
                good = (done.returncode == 0 and not any(line.startswith('FAIL ') for line in lines)
                        and sum(line.startswith('PASS ') for line in lines) == 1 and read_back(suite, case, files, lines))
                count += 1
                print('CASE %s/%s %s' % (suite, case, 'PASS' if good else 'FAIL exit %s\n%s' % (
                    done.returncode, (done.stdout + done.stderr)[-2000:])), flush=True)
                if not good:
                    failed.append('%s/%s' % (suite, case))
    if failed:
        raise SystemExit('spool: %d of %d failed: %s' % (len(failed), count, ', '.join(failed)))
    print('PASS spool, %d cases' % count)


if __name__ == '__main__':
    main()
