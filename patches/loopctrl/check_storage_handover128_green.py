#!/usr/bin/env python3
"""Explicit Green-only correction of two wire fields and one host event-loop wait.

The original assertion Red and its files remain byte-identical. The final wire
contract stores total bundle bytes, not an index length. Only the two exact
quoted field tokens in that one frozen fixture are corrected for compilation.
Its one main-thread wait pumps the real run loop so the new FIFO drain can
return. Every assertion and the actual compiler/FS checks execute unchanged.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CHECKER_NAME = 'check_storage_handover128.py'
FIXTURE_NAME = 'ngg2_storage_handover128_tests.swift'
HELPER_NAME = 'ngg2_cycle_spool116_tests.swift'
CHECKER_SHA256 = 'f5cd7c5d210293a348c515cae450968ee89bbde1c55f35e4521b66a18250e540'
FIXTURE_SHA256 = 'f0148a2f3dddd938b8c878ac73b60922e5b3550a540e602f5241cd5731a9f953'
HELPER_SHA256 = 'd8611d6d55099d52d36c90ad445736c55783c87a9a416b5ad74a32b0e1ac86c5'
OLD = b'"bundle_index_bytes"'
NEW = b'"bundle_bytes"'
OCCURRENCES = 2
OLD_WAIT = b'Thread.sleep(forTimeInterval: 0.02)'
NEW_WAIT = b'RunLoop.current.run(until: Date().addingTimeInterval(0.02))'
HELPER_BOUNDARY = b'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def correction(original):
    if sha(original) != FIXTURE_SHA256 or original.count(OLD) != OCCURRENCES or NEW in original:
        raise ValueError('TEST128 frozen preview fixture or exact field correction differs')
    if original.count(OLD_WAIT) != 1 or NEW_WAIT in original:
        raise ValueError('TEST128 frozen main-thread poll expression differs')
    executed = original.replace(OLD, NEW).replace(OLD_WAIT, NEW_WAIT)
    if (executed.count(NEW) != OCCURRENCES or executed.count(NEW_WAIT) != 1
            or executed.replace(NEW_WAIT, OLD_WAIT).replace(NEW, OLD) != original):
        raise ValueError('TEST128 correction changed more than two wire keys and one poll expression')
    return executed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()  # Red/baseline override flags are not accepted.
    checker, fixture, helper = (HERE/name for name in (CHECKER_NAME, FIXTURE_NAME, HELPER_NAME))
    if any(path.is_symlink() or not path.is_file() for path in (checker, fixture, helper)):
        raise ValueError('TEST128 frozen public sources must be regular files')
    original_read = Path.read_bytes
    checker_raw, fixture_raw, helper_raw = (original_read(path) for path in (checker, fixture, helper))
    if sha(checker_raw) != CHECKER_SHA256 or sha(helper_raw) != HELPER_SHA256:
        raise ValueError('TEST128 original checker or unchanged TEST116 helpers differ from qualified Red')
    executed_fixture = correction(fixture_raw)
    if helper_raw.count(HELPER_BOUNDARY) != 1:
        raise ValueError('TEST128 unchanged helper boundary differs')
    executed_main = helper_raw.split(HELPER_BOUNDARY)[0]+executed_fixture
    spec = importlib.util.spec_from_file_location('handover128_frozen_public_checker', checker)
    prior = importlib.util.module_from_spec(spec); spec.loader.exec_module(prior)
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    error = None
    target = fixture.absolute()

    def read_one_fixture(path):
        return executed_fixture if path.absolute() == target else original_read(path)

    Path.read_bytes = read_one_fixture
    try:
        prior.main()
    except BaseException as failure:
        error = failure
    finally:
        Path.read_bytes = original_read

    originals_unchanged = (sha(original_read(checker)) == CHECKER_SHA256
        and sha(original_read(fixture)) == FIXTURE_SHA256 and sha(original_read(helper)) == HELPER_SHA256)
    inner_path = output/'handover128-evidence.json'
    inner_raw = original_read(inner_path) if inner_path.is_file() and not inner_path.is_symlink() else None
    inner = json.loads(inner_raw) if inner_raw is not None else None
    main_rows = ({path:digest for path,digest in inner.get('compiled_source_sha256', {}).items()
        if Path(path).name == 'main.swift'} if isinstance(inner, dict) else {})
    qualified = (error is None and originals_unchanged and isinstance(inner, dict)
        and inner.get('baseline_only') is False and inner.get('checker_sha256') == CHECKER_SHA256
        and inner.get('fixture_sha256') == sha(executed_fixture)
        and inner.get('helpers116_sha256') == HELPER_SHA256
        and len(main_rows) == 1 and set(main_rows.values()) == {sha(executed_main)}
        and set(inner.get('cases', {})) == {'preview128'}
        and inner['cases']['preview128'].get('qualified') is True
        and inner['cases']['preview128'].get('returncode') == 0)
    receipt = dict(schema='test128-public-handover-green-adapter-v1',
        adapter_sha256=sha(original_read(Path(__file__).resolve())),
        original_checker=dict(path='patches/loopctrl/'+CHECKER_NAME,sha256=CHECKER_SHA256),
        original_fixture=dict(path='patches/loopctrl/'+FIXTURE_NAME,sha256=FIXTURE_SHA256),
        helpers116=dict(path='patches/loopctrl/'+HELPER_NAME,sha256=HELPER_SHA256),
        correction=dict(old_quoted_field=OLD.decode(),new_quoted_field=NEW.decode(),occurrences=OCCURRENCES),
        poll_wait_correction=dict(old_expression=OLD_WAIT.decode(),new_expression=NEW_WAIT.decode(),occurrences=1),
        executed_fixture_sha256=sha(executed_fixture),executed_main_sha256=sha(executed_main),
        original_files_unchanged=originals_unchanged,inner_receipt='handover128-evidence.json',
        inner_receipt_sha256=sha(inner_raw) if inner_raw is not None else None,
        qualified=qualified,device_test='not_run',
        limitation='Two wire fields and one host event-loop wait corrected; no identical-fixture Green or phone acceptance claim.')
    (output/'handover128-green-adapter.json').write_text(json.dumps(receipt,indent=2)+'\n')
    if error is not None:
        raise error
    if not qualified:
        raise SystemExit('TEST128 bounded public Green adapter evidence is not qualified')
    print('PASS TEST128 explicit two-key and one-poll correction; original assertion Red preserved')


if __name__ == '__main__':
    main()
