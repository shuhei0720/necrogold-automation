"""TEST128 full-original handover: source-bound narrow host checks."""
import argparse
from collections import Counter
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('test128_source_utils', HERE/'run_test116_host.py')
shared = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(shared)
sha, git, pinned_bytes = shared.sha, shared.git, shared.pinned_bytes
selected_cases, method_cases, manifest_sources = shared.selected_cases, shared.method_cases, shared.manifest_sources
_prior_spec = importlib.util.spec_from_file_location('test128_historical_scope', HERE/'run_test127_host.py')
prior = importlib.util.module_from_spec(_prior_spec); _prior_spec.loader.exec_module(prior)
NATIVE_BASELINE = '2c6830aaf5c4d825784c7a96b14454681e84b6bf'
REPOSITORY_BASELINE = NATIVE_BASELINE
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_NATIVE_CHANGES = frozenset({'LoopCtrlKit/RPCMethod.swift', 'LoopCtrlUITests/ActionHandler.swift',
    'LoopCtrlUITests/NG2Runtime.swift', 'LoopCtrlUITests/NG2CycleSpool.swift', 'LoopCtrlUITests/NG2CycleExport.swift'})
EXPECTED_NATIVE_ADDITIONS = frozenset()
EXPECTED_REPOSITORY_CHANGES = frozenset({
    'README.md',
    'patches/loopctrl/apply_ngg2.py', 'patches/loopctrl/verify_package.py',
    'patches/loopctrl/ngg2-manifest.json', 'patches/loopctrl/ngg2.patch',
    'patches/loopctrl/ngg2/NG2CycleSpool.swift', 'patches/loopctrl/ngg2/NG2Runtime.swift',
    'patches/loopctrl/ngg2/NG2CycleExport.swift',
})
NEW_PATHS = frozenset({
    '.github/workflows/test128-storage-handover.yml',
    'patches/loopctrl/run_test128_host.py', 'patches/loopctrl/run_test128_python39.py',
    'patches/loopctrl/test_device_ci128.py', 'patches/loopctrl/check_storage_handover128.py',
    'patches/loopctrl/ngg2_storage_handover128_tests.swift',
    'patches/loopctrl/check_storage_handover128_green.py',
    'patches/loopctrl/check_legacy_dispatch128.py', 'patches/loopctrl/ngg2_legacy_dispatch128_exception_tests.swift',
    'patches/loopctrl/ngg2_handover128_fixture_helpers.swift',
    'patches/loopctrl/check_handover_spool128.py', 'patches/loopctrl/ngg2_handover128_spool_tests.swift',
    'patches/loopctrl/check_handover_runtime128.py', 'patches/loopctrl/ngg2_handover128_runtime_tests.swift',
    'necroprobe/evidence_handover.py', 'test_126_managed.sh',
    'tests/test_evidence_handover128.py', 'tests/test_managed_handover128.py',
})
CAPABILITY_METHODS = frozenset({
    'test_current_patch_adds_128_without_replacing_historical_118_through_127',
    'test_sealing_requires_one_real_uncommented_128_array_entry',
    'test_package_has_separate_128_field_and_unchanged_prior_api_and_profile',
    'test_resealed_mismatched_128_metadata_patch_or_rpc_is_rejected',
    'test_historical_127_manifest_gets_no_unrequested_128_field',
    'test_128_cannot_bypass_the_existing_127_package_binding',
})
SELECTOR_METHODS = frozenset({
    'test_native_inventory_accepts_exactly_actionhandler_runtime_spool_exporter_rpc_among37',
    'test_native_inventory_rejects_missing_added_or_unrelated_sources',
    'test_pending_author_scope_fails_closed',
    'test_python39_selects_exact_retained179_and_frozen_handover_cases',
    'test_128_receipts_cannot_overwrite_127_or_each_other',
    'test_workflow_red_has_no_build_and_green_has_standard_profile_and_number',
})
COUPLING_METHODS = frozenset({
    'test_protected_timeout_and_timer_are_bound_to_actual_work_return',
    'test_missing_registration_timer_guard_or_extra_protected_work_is_rejected',
})
EXPECTED_SELECTED_METHOD_COUNT = 14
STORAGE_CASES = prior.STORAGE_CASES
SPOOL_CASES = prior.SPOOL_CASES
PUBLIC_HANDOVER_CASES = ('preview128',)
HANDOVER_SPOOL_CASES = ('expired_process_A', 'expired_process_B', 'full_pair', 'production_pair', 'full128', 'changed', 'mode_changed', 'ctime_changed', 'wrong_owner', 'wrong_proof', 'unpublished', 'unsafe', 'quota', 'expired', 'unsafe_hardlink', 'unsafe_entry', 'invalid_read', 'one_active', 'expired_cleanup', 'progress_resume', 'historical_owner', 'unreadable_token', 'unselected_A', 'unselected_B', 'unsealed_A', 'unsealed_B', 'resolver_A', 'resolver_B', 'grave_A', 'grave_B', 'grave_C', 'read129_changed', 'read129_mode', 'read129_ctime', 'read129_replace', 'read129_symlink', 'read129_hardlink', 'read129_directory', 'read129_directory_symlink')
HANDOVER_SPOOL_FAULTS = ('handover_after_intent_sync', 'handover_after_tombstones_sync', 'handover_after_authorization_sync', 'handover_after_cycles_rename', 'handover_after_recovery_rename', 'handover_before_unlink', 'handover_after_unlink', 'handover_after_completion_sync')
HANDOVER_SPOOL_OUTCOMES = ('expired_process_A', 'expired_process_B', 'full_pair', 'production_pair', 'full128', 'changed', 'mode_changed', 'ctime_changed', 'wrong_owner', 'wrong_proof', 'unpublished', 'unsafe', 'quota', 'expired', 'unsafe_hardlink', 'unsafe_entry', 'invalid_read', 'one_active', 'expired_cleanup', 'progress_resume', 'historical_owner', 'unreadable_token', 'unselected_A', 'unselected_B', 'unsealed_A', 'unsealed_B', 'resolver_A', 'resolver_B', 'grave_A', 'grave_B', 'grave_C', 'fault_A-handover_after_intent_sync', 'fault_B-handover_after_intent_sync', 'fault_A-handover_after_tombstones_sync', 'fault_B-handover_after_tombstones_sync', 'fault_A-handover_after_authorization_sync', 'fault_B-handover_after_authorization_sync', 'fault_A-handover_after_cycles_rename', 'fault_B-handover_after_cycles_rename', 'fault_A-handover_after_recovery_rename', 'fault_B-handover_after_recovery_rename', 'fault_A-handover_before_unlink', 'fault_B-handover_before_unlink', 'fault_A-handover_after_unlink', 'fault_B-handover_after_unlink', 'fault_A-handover_after_completion_sync', 'fault_B-handover_after_completion_sync', 'cleanup_A-handover_during_expired_scratch_cleanup', 'cleanup_B-handover_during_expired_scratch_cleanup', 'cleanup_A-handover_after_expired_scratch_cleanup', 'cleanup_B-handover_after_expired_scratch_cleanup', 'claim_A-handover_after_active_claim_sync', 'cleanup_B-handover_after_active_claim_sync', 'orphan_A-handover_after_queued_state_sync_before_active', 'orphan_B', 'resolver_cut_A-handover_after_closed_receipt_sync', 'resolver_B-handover_after_closed_receipt_sync', 'resolver_unsynced_A-handover_after_receipt_rename_before_parent_sync', 'resolver_B-handover_after_receipt_rename_before_parent_sync', 'durability_A-handover_after_retired_mkdir_before_parent_sync', 'durability_B-handover_after_retired_mkdir_before_parent_sync', 'durability_A-handover_after_retired_rename_before_parent_sync', 'durability_B-handover_after_retired_rename_before_parent_sync', 'durability_A-handover_after_receipt_rename_before_parent_sync', 'durability_B-handover_after_receipt_rename_before_parent_sync', 'read129_changed', 'read129_mode', 'read129_ctime', 'read129_replace', 'read129_symlink', 'read129_hardlink', 'read129_directory', 'read129_directory_symlink')
HANDOVER_RUNTIME_CASES = ('closed_wire', 'request_reader', 'persistence_return', 'owner_loss', 'deadline_before_worker', 'stream_busy', 'exporter_return', 'resident_cancel_io', 'main_return', 'noncampaign_capture_return', 'seen_preserved', 'poisoned_preserved', 'resolver_close', 'legacy_async_return', 'legacy_sync_return', 'retired_profiles', 'retired_corruption')
LEGACY_DISPATCH_CASES = ('top_level','nested_batch','original_thread','denied')
NATIVE_INPUT_PATHS = ('patches/loopctrl/ngg2/NG2CycleSpool.swift',
    'patches/loopctrl/ngg2/NG2Runtime.swift', 'patches/loopctrl/ngg2/NG2CycleExport.swift',
    'patches/loopctrl/check_storage_handover128.py',
    'patches/loopctrl/ngg2_storage_handover128_tests.swift',
    'patches/loopctrl/check_storage_handover128_green.py',
    'patches/loopctrl/check_legacy_dispatch128.py', 'patches/loopctrl/ngg2_legacy_dispatch128_exception_tests.swift',
    'patches/loopctrl/ngg2_handover128_fixture_helpers.swift',
    'patches/loopctrl/check_handover_spool128.py', 'patches/loopctrl/ngg2_handover128_spool_tests.swift',
    'patches/loopctrl/check_handover_runtime128.py', 'patches/loopctrl/ngg2_handover128_runtime_tests.swift',
    'patches/loopctrl/check_storage_admission127.py', 'patches/loopctrl/ngg2_storage_admission127_tests.swift',
    'patches/loopctrl/check_cycle_spool126.py', 'patches/loopctrl/ngg2_cycle_spool126_tests.swift',
    'patches/loopctrl/ngg2_cycle_spool116_tests.swift', 'patches/loopctrl/ngg2_runtime_fakes.swift',
    'patches/loopctrl/ngg2_runtime_scene_fixtures.c', 'patches/loopctrl/ngg2_runtime_scene_fixtures.h',
    'patches/loopctrl/check_runtime_cycle094.py')
PRODUCT_PATHS = prior.PRODUCT_PATHS + ('necroprobe/evidence_handover.py', 'test_126_managed.sh')
PRESERVED_PATHS = tuple(name for name in prior.PRESERVED_PATHS
    if name not in ('patches/loopctrl/ngg2/NG2Runtime.swift', 'patches/loopctrl/ngg2/NG2CycleExport.swift')) + (
    'patches/loopctrl/ngg2_storage_admission127_tests.swift', 'patches/loopctrl/check_storage_admission127.py',
    'patches/loopctrl/ngg2_cycle_spool126_tests.swift', 'patches/loopctrl/check_cycle_spool126.py',
    'tests/test_storage_admission127.py', '.github/workflows/test127-storage-admission.yml',
    'necroprobe/storage_admission127.py',)
EXPECTED_API = dict(prior.EXPECTED_API,
    storage_handover128_capability='necrogold_native_storage_handover128_v1')
REPORTED_API_FIELDS = prior.REPORTED_API_FIELDS + ('storage_handover128_capability',)


def reject_fixture_overrides():
    if any(name == 'BASELINE_NAV' or name.startswith(('NECRO_TEST', 'NECRO_NAV', 'NG2_TEST'))
            or re.match(r'^NECRO[0-9]+_', name) for name in os.environ):
        raise ValueError('TEST128 fixture overrides are forbidden')


def legacy_storage_coupling(current_patch, runtime_source, baseline_patch):
    """Bound the protected seam without removing any previous work body."""
    def component(raw):
        start = b'--- a/LoopCtrlUITests/ActionHandler.swift\n'
        if raw.count(start) != 1:
            raise ValueError('TEST128 protected ActionHandler patch target differs')
        body = raw.split(start, 1)[1].split(b'\n--- a/', 1)[0]
        added, removed, projected = [], [], []
        for line in body.decode().splitlines():
            if line.startswith(('+++ ', '--- ', '@@')):
                continue
            if line.startswith(('+', '-', ' ')):
                text = line[1:].split('//', 1)[0].strip()
                if text:
                    if line[0] == '+': added.append(text)
                    if line[0] == '-': removed.append(text)
                    if line[0] != '-': projected.append(text)
        return Counter(added), Counter(removed), '\n'.join(projected)
    before_added, before_removed, _ = component(baseline_patch)
    added, removed, code = component(current_patch)
    new_lines = Counter((
        'if method == "logs" || method == "recent_logs" || method == "is_locked" {',
        'return dispatchLegacyStorageBody(method: method, params: params)', '}',
        'var nativeStorageResult: ([String: JSONValue]?, JSONRPCError?) = (nil, .internalError)',
        'var nativeStorageException: String? = nil',
        'let nativeStorageDispatch = DispatchWorkItem {',
        'nativeStorageException = ObjCException.catching {',
        'nativeStorageResult = self.dispatchLegacyStorageBody(method: method, params: params)',
        '}', '}', '}', '}', '}',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageDispatch) else {',
        'return (nil, NG2Runtime.shared.leaseError(method) ?? JSONRPCError(code: -32004,',
        'message: "Native storage maintenance owns legacy dispatch.",',
        'data: ["outcome": .string("not_sent"), "retry_safe": .bool(false)]))',
        'nativeStorageDispatch.perform()',
        'if let reason = nativeStorageException {',
        'NSException(name: .internalInconsistencyException, reason: reason, userInfo: nil).raise()',
        'return nativeStorageResult',
        'private func dispatchLegacyStorageBody(method: String, params: [String: JSONValue]?) -> ([String: JSONValue]?, JSONRPCError?) {',
        'let nativeStorageWork = DispatchWorkItem {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork) else { return false }',
        'DispatchQueue.global(qos: .userInitiated).async(execute: nativeStorageWork)',
        'if NG2Runtime.shared.storageMaintenanceBlocksLegacy {',
        'keepAwakeSkippedLocked += 1', 'return', '}',
    ))
    old_async = 'DispatchQueue.global(qos: .userInitiated).async {'
    if added != before_added+new_lines or removed != before_removed+Counter((old_async,)):
        raise ValueError('TEST128 protected seam is missing or changes unrelated existing work')
    required = (
        'let nativeStorageWork = DispatchWorkItem {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork) else { return false }',
        'DispatchQueue.global(qos: .userInitiated).async(execute: nativeStorageWork)',
        'if sem.wait(timeout: .now() + seconds) == .success { return true }',
    )
    positions = [code.find(text) for text in required]
    if any(code.count(text) != 1 for text in required) or positions != sorted(positions):
        raise ValueError('TEST128 timed work must register before dispatch and before the original wait')
    synchronous = ('let nativeStorageDispatch = DispatchWorkItem {',
        'nativeStorageException = ObjCException.catching {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageDispatch) else {',
        'nativeStorageDispatch.perform()',
        'NSException(name: .internalInconsistencyException, reason: reason, userInfo: nil).raise()')
    if any(code.count(text) != 1 for text in synchronous) or [code.index(text) for text in synchronous] != sorted(code.index(text) for text in synchronous):
        raise ValueError('TEST128 synchronous body must be owned and finish its inner exception catch before outer re-raise')
    timer_guard = 'if NG2Runtime.shared.storageMaintenanceBlocksLegacy {'
    lock_guard = 'if LockStateMonitor.shared().isLocked {'
    if code.count(timer_guard) != 1 or code.count(lock_guard) != 1 or code.index(timer_guard) >= code.index(lock_guard):
        raise ValueError('TEST128 timer maintenance guard must precede its original key path')
    runtime = runtime_source.decode()
    gate = re.search(r'var storageMaintenanceBlocksLegacy:\s*Bool\s*\{(.*?)\n    \}', runtime, re.S)
    if (not gate or not all(name in gate.group(1) for name in ('handoverWork', 'handoverRecoveryBlocked'))
            or any(name in gate.group(1) for name in ('hasLease', 'poisoned', 'current'))
            or 'func registerLegacyStorageWork(_ item: DispatchWorkItem) -> Bool' not in runtime
            or 'wait(timeout: .now())' not in runtime):
        raise ValueError('TEST128 registry must observe actual work return and preserve normal keep-awake')
    return dict(timeout_work_registered_before_dispatch=True,existing_body_preserved=True,
        retained_read_only_exceptions=['logs','recent_logs','is_locked'],
        maintenance_only_timer_guard=True)


def ensure_scope():
    if not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS:
        raise ValueError('TEST128 author inventories are pending; no tests may execute')
    if EXPECTED_SELECTED_METHOD_COUNT != len(CAPABILITY_METHODS)+len(SELECTOR_METHODS)+len(COUPLING_METHODS) or not all((
            EXPECTED_NATIVE_CHANGES, EXPECTED_REPOSITORY_CHANGES, NEW_PATHS, STORAGE_CASES, SPOOL_CASES,
            PUBLIC_HANDOVER_CASES, HANDOVER_SPOOL_CASES, HANDOVER_SPOOL_FAULTS, HANDOVER_RUNTIME_CASES)):
        raise ValueError('TEST128 source/method inventory is incomplete')


def native_inventory(old, current):
    changed = {name for name in set(old)&set(current) if old[name] != current[name]}
    added = set(current)-set(old)
    if (len(old) != 37 or len(current) != 37 or set(old) != set(current)
            or changed != set(EXPECTED_NATIVE_CHANGES) or added):
        raise ValueError('TEST128 requires exactly five changed and 32 retained native sources')
    return changed, added


def source_identity(driver, sealed, upstream):
    ensure_scope(); reject_fixture_overrides()
    code = git(driver, 'rev-parse', 'HEAD').decode().strip()
    if os.environ.get('GITHUB_SHA', code) != code:
        raise ValueError('TEST128 checkout differs from requested CODE')
    path = 'patches/loopctrl/ngg2-manifest.json'
    raw = pinned_bytes(driver, path, code); manifest = json.loads(raw)
    coupling = legacy_storage_coupling(pinned_bytes(driver,'patches/loopctrl/ngg2.patch',code),
        pinned_bytes(driver,'patches/loopctrl/ngg2/NG2Runtime.swift',code),
        git(driver,'show',REPOSITORY_BASELINE+':patches/loopctrl/ngg2.patch'))
    old = manifest_sources(json.loads(git(driver, 'show', NATIVE_BASELINE+':'+path)))
    current = sealed['native_source_sha256']; changed, added = native_inventory(old, current)
    if (manifest_sources(manifest) != current
            or any(manifest.get(key) != value for key, value in EXPECTED_API.items())
            or any(sealed.get(key) != EXPECTED_API[key] for key in REPORTED_API_FIELDS)):
        raise ValueError('TEST128 installed source/API16/profile3/capability identity differs')
    pinned_bytes(driver, 'patches/loopctrl/apply_ngg2.py', code)
    spec = importlib.util.spec_from_file_location('test128_addition_roots', driver/'patches/loopctrl/apply_ngg2.py')
    applier = importlib.util.module_from_spec(spec); spec.loader.exec_module(applier)
    compile_binding = {}
    for name, row in manifest['additions'].items():
        source = applier.addition_source(driver/'patches/loopctrl/ngg2', name, row)
        logical = source.relative_to(driver).as_posix(); digest = sha(pinned_bytes(driver, logical, code))
        if digest != current[name] or sha((upstream/name).read_bytes()) != digest:
            raise ValueError('TEST128 compile addition differs from sealed source: '+logical)
        compile_binding[logical] = dict(native_path=name, driver_sha256=digest, sealed_sha256=digest)
    baseline = {p.decode() for p in git(driver, 'ls-tree', '-r', '--name-only', '-z', REPOSITORY_BASELINE).split(b'\0') if p}
    differences = {p.decode() for p in git(driver, 'diff', '--no-renames', '--name-only', '-z', REPOSITORY_BASELINE, code, '--').split(b'\0') if p}
    existing = {p for p in differences&baseline if not p.startswith('docs/')}
    new = {p for p in differences-baseline if not p.startswith('docs/')}
    if existing != set(EXPECTED_REPOSITORY_CHANGES) or new != set(NEW_PATHS):
        raise ValueError('TEST128 exact changed/new repository paths differ')
    if git(driver, 'diff', '--no-ext-diff', '--name-only', code, '--').strip():
        raise ValueError('TEST128 working source differs from pinned CODE')
    unknown = {p.decode() for p in git(driver, 'ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if p}
    if any(not p.startswith('docs/') for p in unknown):
        raise ValueError('TEST128 unpinned working source exists')
    ring_path = 'necroprobe/ring_native_manifest.json'; ring_raw = pinned_bytes(driver, ring_path, code)
    if ring_raw != git(driver, 'show', REPOSITORY_BASELINE+':'+ring_path):
        raise ValueError('TEST128 canonical Ring manifest changed')
    ring = json.loads(ring_raw); r12 = sorted(p for p in baseline if p.startswith('legacy/r12/'))
    if len(ring['sources']) != 15 or len(r12) != 40:
        raise ValueError('TEST128 canonical Ring15/R1240 inventory differs')
    selectors = sorted(p for p in baseline if p.startswith('patches/loopctrl/')
        and ((p.startswith('patches/loopctrl/run_test') and p.endswith(('_host.py', '_python39.py')))
             or p.startswith('patches/loopctrl/test_device_ci')))
    preserved = {}
    for name in dict.fromkeys((*ring['sources'], *r12, *PRESERVED_PATHS, *selectors)):
        data = pinned_bytes(driver, name, code)
        if data != git(driver, 'show', REPOSITORY_BASELINE+':'+name):
            raise ValueError('TEST128 preserved source changed: '+name)
        preserved[name] = sha(data)
    fixtures = set(NATIVE_INPUT_PATHS) | {p for p in NEW_PATHS if p not in PRODUCT_PATHS and p.endswith(('.py', '.swift', '.yml'))}
    return dict(schema='test128-production-source-binding-v1', driver_commit=code,
        native_baseline=NATIVE_BASELINE, repository_baseline=REPOSITORY_BASELINE,
        native_manifest_sha256=sha(raw), changed_native_sources=sorted(changed), native_added=sorted(added),
        preserved_native_source_sha256={n:v for n,v in current.items() if n not in changed},
        fixture_source_sha256={p:sha(pinned_bytes(driver,p,code)) for p in sorted(fixtures)},
        product_sha256={p:sha(pinned_bytes(driver,p,code)) for p in PRODUCT_PATHS},
        protected_legacy_storage_coupling=coupling,
        fixture_compile_source_binding=compile_binding, preserved_source_sha256=preserved,
        changed_repository_paths=sorted(existing), new_repository_paths=sorted(new),
        mac_case_groups=[dict(checker='check_cycle_spool126.py',cases=list(SPOOL_CASES)),
            dict(checker='check_storage_admission127.py',cases=list(STORAGE_CASES)),
            dict(checker='check_storage_handover128_green.py',cases=list(PUBLIC_HANDOVER_CASES),
                frozen_checker='check_storage_handover128.py', wire_correction='two exact quoted bundle field names and one polling wait expression'),
            dict(checker='check_handover_spool128.py',cases=list(HANDOVER_SPOOL_CASES),faults=list(HANDOVER_SPOOL_FAULTS),outcomes=list(HANDOVER_SPOOL_OUTCOMES)),
            dict(checker='check_handover_runtime128.py',cases=list(HANDOVER_RUNTIME_CASES)),
            dict(checker='check_legacy_dispatch128.py',cases=list(LEGACY_DISPATCH_CASES))],
        historical_runtime_replayed=False, historical_spool_reuse=False,
        scope='noninput verified full-original handover; gameplay C remains byte-identical',
        limitation='Count128 cause is confirmed; software does not establish phone handover, restart or gameplay success.')


def run_scope(name, cases, output, evidence, *, receipt_name='test128-host-scope.json'):
    if type(receipt_name) is not str or receipt_name not in ('test128-host-scope.json','test128-python39-scope.json'):
        raise ValueError('TEST128 scope receipt name is not permitted')
    cases=selected_cases(cases); stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.TestSuite(cases))
    log=stream.getvalue(); (output/(name+'.txt')).write_text(log); print(log,end='',flush=True)
    evidence[name]=dict(selected=[c.id() for c in cases],tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
        expected_failures=len(result.expectedFailures))
    (output/receipt_name).write_text(json.dumps(evidence,indent=2)+'\n')
    if result.testsRun != len(cases) or not result.wasSuccessful() or result.skipped or result.expectedFailures:
        raise RuntimeError(name+': selected methods must all execute Green')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('driver','upstream','output'):parser.add_argument(name,type=Path)
    parser.add_argument('--source-only',action='store_true')
    args=parser.parse_args(); ensure_scope()
    driver,upstream,output=(getattr(args,n).resolve() for n in ('driver','upstream','output'))
    sys.path[:0]=[str(driver),str(driver/'tests'),str(HERE)]
    verifier=importlib.import_module('verify_package')
    sealed=verifier.inspect_native_sources(upstream,driver); binding=source_identity(driver,sealed,upstream)
    output.mkdir(parents=True,exist_ok=True)
    evidence=dict(schema='test128-host-scope-v1',scope='noninput storage-handover capability/package source boundary',
        source_identity=sealed,production_source_binding=binding,device_test='not_run',
        not_run=['gameplay C suites','full Runtime/fault/world collections','iPhone acceptance'])
    (output/'test128-source-identity.json').write_text(json.dumps(binding,indent=2)+'\n')
    if args.source_only:return
    module=importlib.import_module('test_device_ci128')
    run_scope('test128-capability',method_cases(module.StorageHandoverCapability128Tests,CAPABILITY_METHODS,exact=True),output,evidence)
    run_scope('test128-selector',method_cases(module.StorageHandoverSelection128Tests,SELECTOR_METHODS,exact=True),output,evidence)
    run_scope('test128-protected-coupling',method_cases(module.LegacyStorageCoupling128Tests,COUPLING_METHODS,exact=True),output,evidence)
    if verifier.inspect_native_sources(upstream,driver)!=sealed or source_identity(driver,sealed,upstream)!=binding:
        raise ValueError('TEST128 tests changed sealed source')
    evidence['sealed_sources_unchanged_after_tests']=True
    (output/'test128-host-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('PASS TEST128 source-bound full-original handover checks; device acceptance is separate')


if __name__ == '__main__':main()
