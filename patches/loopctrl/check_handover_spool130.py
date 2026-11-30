#!/usr/bin/env python3
"""Compile actual Spool and verify bounded compressed reads with Python zlib.

The fixture uses procedural files only. This checker does not run a phone or
claim that the full iSH custody transaction or game has been accepted.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
CASES = ('compressed', 'identity', 'lease', 'mutations', 'zero', 'invalid')
MAX_PLAIN = 1024 * 1024
MAX_ENCODED = 256 * 1024
MAX_LEASE = 300_000_000_000
RECORD_KEYS = frozenset(('encoding', 'data_base64', 'plain_bytes', 'expected_sha256', 'lease_remaining_ns'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strict_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('Duplicate fixture evidence key')
        value[key] = item
    return value


def verify_record(value):
    """Decode a bounded native response independently of Apple Compression."""
    if type(value) is not dict or set(value) != RECORD_KEYS:
        raise ValueError('Closed fixture response schema differs')
    count, remaining = value['plain_bytes'], value['lease_remaining_ns']
    if not (type(count) is int and 0 <= count <= MAX_PLAIN
            and type(remaining) is int and 0 <= remaining <= MAX_LEASE
            and type(value['expected_sha256']) is str
            and re.fullmatch('[0-9a-f]{64}', value['expected_sha256'])
            and type(value['data_base64']) is str
            and len(value['data_base64']) <= ((MAX_ENCODED + 2) // 3) * 4):
        raise ValueError('Fixture response bounds differ')
    encoded = base64.b64decode(value['data_base64'], validate=True)
    if len(encoded) > MAX_ENCODED:
        raise ValueError('Encoded fixture response exceeds bound')
    encoding = value['encoding']
    if encoding == 'identity':
        if count > MAX_ENCODED or len(encoded) != count:
            raise ValueError('Identity response length differs')
        plain = encoded
    elif encoding == 'deflate-raw':
        if not encoded or len(encoded) >= count:
            raise ValueError('Deflate response is not a smaller complete candidate')
        inflater = zlib.decompressobj(-15)
        plain = inflater.decompress(encoded, count + 1)
        if not inflater.eof or inflater.unused_data or inflater.unconsumed_tail:
            raise ValueError('Deflate response is truncated, concatenated, or oversized')
    else:
        raise ValueError('Unknown fixture encoding')
    if len(plain) != count or hashlib.sha256(plain).hexdigest() != value['expected_sha256']:
        raise ValueError('Decoded fixture bytes differ from independent original SHA')
    return dict(encoding=encoding, encoded_bytes=len(encoded), plain_bytes=count,
        decoded_sha256=hashlib.sha256(plain).hexdigest(), lease_remaining_ns=remaining,
        python_bounded_raw_inflate=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    compiler = shutil.which('swiftc')
    if compiler is None:
        raise SystemExit('Actual Swift unavailable; no TEST130 Spool assertion executed')
    spool = args.upstream.resolve()/'LoopCtrlUITests'/'NG2CycleSpool.swift'
    if spool.read_bytes() != (HERE/'ngg2'/'NG2CycleSpool.swift').read_bytes():
        raise ValueError('Installed TEST130 Spool differs from production source')
    helper = HERE/'ngg2_handover128_fixture_helpers.swift'
    fixture = HERE/'ngg2_handover130_spool_tests.swift'
    before = dict(spool=sha(spool), helper=sha(helper), fixture=sha(fixture))
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    rows = {}
    with tempfile.TemporaryDirectory(prefix='handover130-spool-') as temporary:
        stage = Path(temporary).resolve()
        main_file = stage/'main.swift'
        joined = helper.read_bytes()+b'\n'+fixture.read_bytes()
        main_file.write_bytes(joined)
        executable = stage/'fixture'
        command = [compiler, '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', str(spool), str(main_file), '-o', str(executable)]
        result = subprocess.run(command, text=True, capture_output=True, timeout=300)
        (output/'compile.txt').write_text(result.stdout+result.stderr)
        if result.returncode:
            raise SystemExit('Swift compile failure is not assertion Green:\n'+result.stdout+result.stderr)
        if sha(main_file) != hashlib.sha256(joined).hexdigest():
            raise ValueError('Actual compiled main differs from exact helper and fixture join')
        compiled = {str(path): sha(path) for path in (spool, main_file)}
        for case in CASES:
            root = stage/case
            invocation = [str(executable), case, str(root)]
            result = subprocess.run(invocation, text=True, capture_output=True, timeout=180)
            (output/(case+'.txt')).write_text(result.stdout+result.stderr)
            failures = [line for line in result.stdout.splitlines() if line.startswith('FAIL ')]
            marker = 'PASS TEST130 Spool '+case
            qualified = (result.returncode == 0 and not failures
                and result.stdout.splitlines()[-1:] == [marker])
            print(result.stdout, end='')
            if not qualified:
                raise SystemExit('Wrong TEST130 Spool assertion outcome:\n'+result.stdout+result.stderr)
            evidence = root/'compressed-fixture.json'
            raw = evidence.read_bytes()
            if len(raw) > 16 * 1024 * 1024:
                raise ValueError('Fixture evidence exceeds finite read bound')
            records = json.loads(raw, object_pairs_hook=strict_object)
            if (type(records) is not list or len(records) > 64
                    or (case not in ('mutations', 'invalid') and not records)):
                raise ValueError('Fixture evidence is not a bounded response list')
            checked = [verify_record(record) for record in records]
            (output/(case+'-responses.json')).write_bytes(raw)
            rows[case] = dict(returncode=result.returncode, failures=failures,
                qualified=True, response_evidence_sha256=hashlib.sha256(raw).hexdigest(),
                independent_decoded_responses=checked)
        retained = output/'compiled-sources'
        retained.mkdir()
        for source, name in ((spool, 'NG2CycleSpool.swift'), (helper, 'helpers.swift'),
                (fixture, 'fixture.swift'), (main_file, 'main.swift')):
            shutil.copyfile(source, retained/name)
    if before != dict(spool=sha(spool), helper=sha(helper), fixture=sha(fixture)):
        raise ValueError('Production or fixture inputs changed while checker executed')
    receipt = dict(schema='test130-spool-compressed-read-v1', cases=rows,
        compiler=subprocess.check_output([compiler, '--version'], text=True).strip(), compile_command=command,
        compiled_source_sha256=compiled, executed_main_sha256=hashlib.sha256(joined).hexdigest(),
        source_sha256=before['spool'], helper_sha256=before['helper'], fixture_sha256=before['fixture'],
        checker_sha256=sha(Path(__file__).resolve()), historical_world_cases_executed=False,
        device_test='not_run', transport_test='not_run',
        limitation='Actual Swift/filesystem on procedural originals with independent Python raw-DEFLATE validation; no phone, HTTP, or full custody acceptance.')
    (output/'handover-spool130-evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')


if __name__ == '__main__':
    main()
