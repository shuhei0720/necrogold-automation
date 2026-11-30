"""TEST130 compressed handover: an independent, exact source inventory."""
import argparse
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
NATIVE_BASELINE = '7fe396316c195d8a45130a770e97f7be33f85ff9'
REPOSITORY_BASELINE = '500f4bcd67a75479e0665129e0783b43dacd4d78'
CAPABILITY = 'necrogold_native_storage_handover130_v1'
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_NATIVE_CHANGES = frozenset({'LoopCtrlKit/RPCMethod.swift',
    'LoopCtrlUITests/NG2CycleSpool.swift', 'LoopCtrlUITests/NG2Runtime.swift'})
EXPECTED_REPOSITORY_CHANGES = frozenset({
    'necroprobe/evidence_handover.py', 'patches/loopctrl/apply_ngg2.py',
    'patches/loopctrl/verify_package.py', 'patches/loopctrl/ngg2-manifest.json',
    'patches/loopctrl/ngg2.patch', 'patches/loopctrl/ngg2/NG2CycleSpool.swift',
    'patches/loopctrl/ngg2/NG2Runtime.swift',
})
NEW_PATHS = frozenset({
    '.github/workflows/test130-handover-compressed.yml',
    'patches/loopctrl/run_test130_host.py', 'patches/loopctrl/run_test130_python39.py',
    'patches/loopctrl/test_device_ci130.py', 'tests/test_handover130_source_ci.py',
    'tests/test_evidence_handover130.py',
    'patches/loopctrl/check_handover_runtime130.py',
    'patches/loopctrl/ngg2_handover130_runtime_tests.swift',
    'patches/loopctrl/check_handover_runtime_gates130.py',
    'patches/loopctrl/ngg2_handover130_runtime_gates.swift',
    'patches/loopctrl/check_handover_spool130.py',
    'patches/loopctrl/ngg2_handover130_spool_tests.swift',
})
CAPABILITY_METHODS = frozenset({
    'test_current_patch_adds_130_and_preserves_all_prior_claims',
    'test_sealing_requires_one_real_uncommented_130_array_entry',
    'test_package_reports_independent_130_and_preserves_128_api_profile',
    'test_resealed_130_metadata_patch_or_rpc_mismatch_is_rejected',
    'test_historical_128_manifest_keeps_status_recovery_without_new_claim',
    'test_130_cannot_bypass_verified_128_prerequisite',
})
SELECTOR_METHODS = frozenset({
    'test_exact_three_of37_native_sources_are_allowed',
    'test_missing_extra_or_unrelated_native_sources_are_rejected',
    'test_repository_inventory_rejects_missing_extra_and_unrelated_paths',
    'test_pending_scope_and_historical_receipt_names_fail_closed',
    'test_new_workflow_uses_distinct_build_and_preserves_required_evidence',
})
EXPECTED_SELECTED_METHOD_COUNT = 11
MAC_CASE_GROUPS = (('check_handover_runtime_gates130.py', ('stream_busy', 'legacy_return', 'read_exclusive')),
 ('check_handover_spool130.py',
  ('compressed', 'identity', 'lease', 'mutations', 'zero', 'invalid')),
 ('check_handover_runtime130.py', ('compressed_read',)),
 ('check_handover_spool128.py',
  ('expired_process_A',
   'expired_process_B',
   'full_pair',
   'production_pair',
   'full128',
   'changed',
   'mode_changed',
   'ctime_changed',
   'wrong_owner',
   'wrong_proof',
   'unpublished',
   'unsafe',
   'quota',
   'expired',
   'unsafe_hardlink',
   'unsafe_entry',
   'invalid_read',
   'one_active',
   'expired_cleanup',
   'progress_resume',
   'historical_owner',
   'unreadable_token',
   'unselected_A',
   'unselected_B',
   'unsealed_A',
   'unsealed_B',
   'resolver_A',
   'resolver_B',
   'grave_A',
   'grave_B',
   'grave_C',
   'fault_A-handover_after_intent_sync',
   'fault_B-handover_after_intent_sync',
   'fault_A-handover_after_tombstones_sync',
   'fault_B-handover_after_tombstones_sync',
   'fault_A-handover_after_authorization_sync',
   'fault_B-handover_after_authorization_sync',
   'fault_A-handover_after_cycles_rename',
   'fault_B-handover_after_cycles_rename',
   'fault_A-handover_after_recovery_rename',
   'fault_B-handover_after_recovery_rename',
   'fault_A-handover_before_unlink',
   'fault_B-handover_before_unlink',
   'fault_A-handover_after_unlink',
   'fault_B-handover_after_unlink',
   'fault_A-handover_after_completion_sync',
   'fault_B-handover_after_completion_sync',
   'cleanup_A-handover_during_expired_scratch_cleanup',
   'cleanup_B-handover_during_expired_scratch_cleanup',
   'cleanup_A-handover_after_expired_scratch_cleanup',
   'cleanup_B-handover_after_expired_scratch_cleanup',
   'claim_A-handover_after_active_claim_sync',
   'cleanup_B-handover_after_active_claim_sync',
   'orphan_A-handover_after_queued_state_sync_before_active',
   'orphan_B',
   'resolver_cut_A-handover_after_closed_receipt_sync',
   'resolver_B-handover_after_closed_receipt_sync',
   'resolver_unsynced_A-handover_after_receipt_rename_before_parent_sync',
   'resolver_B-handover_after_receipt_rename_before_parent_sync',
   'durability_A-handover_after_retired_mkdir_before_parent_sync',
   'durability_B-handover_after_retired_mkdir_before_parent_sync',
   'durability_A-handover_after_retired_rename_before_parent_sync',
   'durability_B-handover_after_retired_rename_before_parent_sync',
   'durability_A-handover_after_receipt_rename_before_parent_sync',
   'durability_B-handover_after_receipt_rename_before_parent_sync',
   'read129_changed',
   'read129_mode',
   'read129_ctime',
   'read129_replace',
   'read129_symlink',
   'read129_hardlink',
   'read129_directory',
   'read129_directory_symlink')),
 ('check_handover_runtime128.py',
  ('closed_wire',
   'request_reader',
   'persistence_return',
   'owner_loss',
   'deadline_before_worker',
   'stream_busy',
   'exporter_return',
   'resident_cancel_io',
   'main_return',
   'noncampaign_capture_return',
   'seen_preserved',
   'poisoned_preserved',
   'resolver_close',
   'legacy_async_return',
   'legacy_sync_return',
   'retired_profiles',
   'retired_corruption')))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(driver, *args):
    return subprocess.check_output(['git', *args], cwd=driver)


def pinned_bytes(driver, name, code):
    path = driver/name
    if path.is_symlink():
        raise ValueError('TEST130 source symlink: '+name)
    raw = path.read_bytes()
    if raw != git(driver, 'show', code+':'+name):
        raise ValueError('TEST130 source differs from pinned CODE: '+name)
    return raw


def manifest_sources(manifest):
    return {**{name: row['patched_sha256'] for name, row in manifest['files'].items()},
        **{name: row['sha256'] for name, row in manifest['additions'].items()}}


def reject_fixture_overrides():
    if any(name == 'BASELINE_NAV' or name.startswith(('NECRO_TEST', 'NECRO_NAV', 'NG2_TEST'))
            or re.match(r'^NECRO[0-9]+_', name) for name in os.environ):
        raise ValueError('TEST130 fixture overrides are forbidden')


def ensure_scope():
    if not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS:
        raise ValueError('TEST130 scope is pending; no checks may execute')
    if (EXPECTED_SELECTED_METHOD_COUNT != len(CAPABILITY_METHODS)+len(SELECTOR_METHODS)
            or not all((EXPECTED_NATIVE_CHANGES, EXPECTED_REPOSITORY_CHANGES, NEW_PATHS, MAC_CASE_GROUPS))):
        raise ValueError('TEST130 source and method inventories are incomplete')
    groups = [checker for checker, cases in MAC_CASE_GROUPS]
    if len(groups) != len(set(groups)) or any(not cases or len(cases) != len(set(cases))
            for checker, cases in MAC_CASE_GROUPS):
        raise ValueError('TEST130 native case inventory is empty or duplicated')


def native_inventory(before, current):
    changed = {name for name in set(before)&set(current) if before[name] != current[name]}
    if (len(before) != 37 or len(current) != 37 or set(before) != set(current)
            or changed != set(EXPECTED_NATIVE_CHANGES)):
        raise ValueError('TEST130 requires exactly three changed and34 retained native sources')
    return changed, set()


def repository_inventory(baseline, differences):
    existing = {name for name in differences&baseline if not name.startswith('docs/')}
    added = {name for name in differences-baseline if not name.startswith('docs/')}
    if existing != set(EXPECTED_REPOSITORY_CHANGES) or added != set(NEW_PATHS):
        raise ValueError('TEST130 exact changed/new repository paths differ')
    return existing, added


def source_identity(driver, sealed, upstream):
    ensure_scope(); reject_fixture_overrides()
    code = git(driver, 'rev-parse', 'HEAD').decode().strip()
    if os.environ.get('GITHUB_SHA', code) != code:
        raise ValueError('TEST130 checkout differs from requested CODE')
    name = 'patches/loopctrl/ngg2-manifest.json'
    raw = pinned_bytes(driver, name, code); manifest = json.loads(raw)
    baseline_manifest = json.loads(git(driver, 'show', NATIVE_BASELINE+':'+name))
    before = manifest_sources(baseline_manifest); current = sealed['native_source_sha256']
    changed, added_native = native_inventory(before, current)
    ordinary = set(baseline_manifest)-{'patch_sha256', 'files', 'additions'}
    if (set(manifest) != set(baseline_manifest)|{'storage_handover130_capability'}
            or any(manifest[key] != baseline_manifest[key] for key in ordinary)
            or manifest_sources(manifest) != current
            or manifest['storage_handover130_capability'] != CAPABILITY
            or sealed.get('storage_handover130_capability') != CAPABILITY
            or sealed.get('api_version') != '1.98.16-ngg2'
            or sealed.get('compiler_profile_version') != 3):
        raise ValueError('TEST130 source/API16/profile3/historical capability identity differs')
    for native_name, expected in current.items():
        path = upstream/native_name
        if path.is_symlink() or sha(path.read_bytes()) != expected:
            raise ValueError('TEST130 staged native source differs: '+native_name)
    pinned_bytes(driver, 'patches/loopctrl/apply_ngg2.py', code)
    spec = importlib.util.spec_from_file_location('test130_additions', driver/'patches/loopctrl/apply_ngg2.py')
    applier = importlib.util.module_from_spec(spec); spec.loader.exec_module(applier)
    binding = {}
    for native_name, row in manifest['additions'].items():
        source = applier.addition_source(driver/'patches/loopctrl/ngg2', native_name, row)
        logical = source.relative_to(driver).as_posix(); digest = sha(pinned_bytes(driver, logical, code))
        if digest != current[native_name]:
            raise ValueError('TEST130 compiler addition differs: '+logical)
        binding[logical] = dict(native_path=native_name, driver_sha256=digest, sealed_sha256=digest)
    baseline = {p.decode() for p in git(driver, 'ls-tree', '-r', '--name-only', '-z', REPOSITORY_BASELINE).split(b'\0') if p}
    differences = {p.decode() for p in git(driver, 'diff', '--no-renames', '--name-only', '-z', REPOSITORY_BASELINE, code, '--').split(b'\0') if p}
    existing, added = repository_inventory(baseline, differences)
    if git(driver, 'diff', '--no-ext-diff', '--name-only', code, '--').strip():
        raise ValueError('TEST130 working source differs from pinned CODE')
    unknown = {p.decode() for p in git(driver, 'ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if p}
    if any(not path.startswith('docs/') for path in unknown):
        raise ValueError('TEST130 unpinned working source exists')
    ring_path = 'necroprobe/ring_native_manifest.json'; ring_raw = pinned_bytes(driver, ring_path, code)
    if ring_raw != git(driver, 'show', REPOSITORY_BASELINE+':'+ring_path):
        raise ValueError('TEST130 canonical Ring manifest changed')
    ring = json.loads(ring_raw); r12 = sorted(p for p in baseline if p.startswith('legacy/r12/'))
    if len(ring['sources']) != 15 or len(r12) != 40:
        raise ValueError('TEST130 canonical Ring15/R1240 inventory differs')
    preserved = {}
    protected = set(ring['sources'])|set(r12)|{ring_path, 'necroprobe/bin/ring-i386',
        'test_126.sh', 'test_126_managed.sh', 'necroprobe/test126.py'}
    protected |= {path for path in baseline if path.startswith('patches/loopctrl/')
        and (path.startswith(('patches/loopctrl/run_test', 'patches/loopctrl/test_device_ci'))
            or path.endswith(('ngg2_handover128_spool_tests.swift', 'ngg2_handover128_runtime_tests.swift')))}
    for path in sorted(protected):
        data = pinned_bytes(driver, path, code)
        if data != git(driver, 'show', REPOSITORY_BASELINE+':'+path):
            raise ValueError('TEST130 preserved source changed: '+path)
        preserved[path] = sha(data)
    if len(pinned_bytes(driver, 'necroprobe/bin/ring-i386', code)) != ring['binary_bytes'] or (
            preserved['necroprobe/bin/ring-i386'] != ring['binary_sha256']):
        raise ValueError('TEST130 canonical Ring binary identity differs')
    fixtures = {p for p in NEW_PATHS if p.endswith(('.py', '.swift', '.yml'))}
    return dict(schema='test130-production-source-binding-v1', driver_commit=code,
        native_baseline=NATIVE_BASELINE, repository_baseline=REPOSITORY_BASELINE,
        native_manifest_sha256=sha(raw), changed_native_sources=sorted(changed), native_added=sorted(added_native),
        preserved_native_source_sha256={n:v for n,v in current.items() if n not in changed},
        fixture_source_sha256={p:sha(pinned_bytes(driver,p,code)) for p in sorted(fixtures)},
        product_sha256={p:sha(pinned_bytes(driver,p,code)) for p in sorted(EXPECTED_REPOSITORY_CHANGES)},
        fixture_compile_source_binding=binding, preserved_source_sha256=preserved,
        changed_repository_paths=sorted(existing), new_repository_paths=sorted(added),
        mac_case_groups=[dict(checker=checker, cases=list(cases)) for checker,cases in MAC_CASE_GROUPS],
        normal_gameplay_sources_unchanged=True,
        limitation='Actual phone transfer speed, complete custody and gameplay remain separate acceptance.')


def selected_cases(cases):
    cases = list(cases)
    if not cases or len({case.id() for case in cases}) != len(cases):
        raise ValueError('TEST130 missing or duplicate cases')
    return cases


def method_cases(case_type, methods, *, exact=False):
    available = set(unittest.defaultTestLoader.getTestCaseNames(case_type))
    if not methods or not set(methods) <= available or (exact and set(methods) != available):
        raise ValueError('TEST130 selected method inventory differs: '+case_type.__name__)
    return selected_cases(case_type(method) for method in sorted(methods))


def run_scope(name, cases, output, evidence, *, receipt_name='test130-host-scope.json'):
    if receipt_name not in ('test130-host-scope.json', 'test130-python39-scope.json'):
        raise ValueError('TEST130 cannot overwrite historical scope receipts')
    cases = selected_cases(cases); stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(cases))
    log = stream.getvalue(); (output/(name+'.txt')).write_text(log); print(log, end='', flush=True)
    evidence[name] = dict(selected=[case.id() for case in cases], tests_run=result.testsRun,
        failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
        expected_failures=len(result.expectedFailures))
    (output/receipt_name).write_text(json.dumps(evidence, indent=2)+'\n')
    if result.testsRun != len(cases) or not result.wasSuccessful() or result.skipped or result.expectedFailures:
        raise RuntimeError(name+': every selected method must execute Green')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('driver', 'upstream', 'output'): parser.add_argument(name, type=Path)
    parser.add_argument('--source-only', action='store_true')
    args = parser.parse_args(); ensure_scope()
    driver, upstream, output = (getattr(args,n).resolve() for n in ('driver','upstream','output'))
    sys.path[:0] = [str(driver), str(driver/'tests'), str(HERE)]
    verifier = importlib.import_module('verify_package')
    sealed = verifier.inspect_native_sources(upstream, driver); binding = source_identity(driver, sealed, upstream)
    output.mkdir(parents=True, exist_ok=True)
    evidence = dict(schema='test130-host-scope-v1', source_identity=sealed,
        production_source_binding=binding, device_test='not_run',
        not_run=['gameplay C/world collections', 'iPhone speed and custody acceptance'])
    (output/'test130-source-identity.json').write_text(json.dumps(binding, indent=2)+'\n')
    if args.source_only: return
    cap = importlib.import_module('test_device_ci130')
    selector = importlib.import_module('test_handover130_source_ci')
    run_scope('test130-capability', method_cases(cap.StorageHandoverCapability130Tests, CAPABILITY_METHODS, exact=True), output, evidence)
    run_scope('test130-selector', method_cases(selector.SourceSelection130Tests, SELECTOR_METHODS, exact=True), output, evidence)
    if verifier.inspect_native_sources(upstream, driver) != sealed or source_identity(driver, sealed, upstream) != binding:
        raise ValueError('TEST130 tests changed sealed source')
    evidence['sealed_sources_unchanged_after_tests'] = True
    (output/'test130-host-scope.json').write_text(json.dumps(evidence, indent=2)+'\n')
    print('PASS TEST130 source-bound compressed handover; phone acceptance is separate')


if __name__ == '__main__': main()
