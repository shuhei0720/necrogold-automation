"""TEST131 exact source inventory and focused capability checks."""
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
NATIVE_BASELINE = '7d2713b682611677b1aa454111bc0df1a1fed65a'
REPOSITORY_BASELINE = NATIVE_BASELINE
BUILD5025 = 'f3935cc7b5987da3b77d8acf438cc9cd0520caf8'
EXPECTED_CHANGES_SINCE_5025 = frozenset({
    'LoopCtrlUITests/NG2Controller.c',
    'LoopCtrlUITests/NG2Ring.c',
    'LoopCtrlUITests/NG2Ring.h',
    'LoopCtrlUITests/NG2ShopPriceGeometry.h',
})
CAPABILITY = 'necrogold_native_storage_retention131_v1'
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_NATIVE_CHANGES = frozenset({
    'LoopCtrlKit/RPCMethod.swift',
    'LoopCtrlUITests/NG2Controller.c',
    'LoopCtrlUITests/NG2Controller.h',
    'LoopCtrlUITests/NG2CycleSpool.swift',
    'LoopCtrlUITests/NG2Navigation.c',
    'LoopCtrlUITests/NG2Ring.c',
    'LoopCtrlUITests/NG2Ring.h',
    'LoopCtrlUITests/NG2Runtime.swift',
    'LoopCtrlUITests/NG2ShopPriceGeometry.h',
})
EXPECTED_REPOSITORY_CHANGES = frozenset({
    'AGENTS.md',
    'patches/loopctrl/apply_ngg2.py',
    'patches/loopctrl/ngg2-manifest.json',
    'patches/loopctrl/ngg2.patch',
    'patches/loopctrl/ngg2/NG2Controller.c',
    'patches/loopctrl/ngg2/NG2Controller.h',
    'patches/loopctrl/ngg2/NG2CycleSpool.swift',
    'patches/loopctrl/ngg2/NG2Navigation.c',
    'patches/loopctrl/ngg2/NG2Ring.c',
    'patches/loopctrl/ngg2/NG2Ring.h',
    'patches/loopctrl/ngg2/NG2Runtime.swift',
    'patches/loopctrl/ngg2/NG2ShopPriceGeometry.h',
    'patches/loopctrl/verify_package.py',
    'tests/test_native_clear_stationary095.py',
    'tests/test_native_closed_refresh081.py',
    'tests/test_native_current_view114.py',
    'tests/test_native_goods113.py',
    'tests/test_native_left_observation106.py',
    'tests/test_native_motion067.py',
    'tests/test_native_motion074.py',
    'tests/test_native_navigation120.py',
    'tests/test_native_navigation121.py',
    'tests/test_native_observed_mouth104.py',
    'tests/test_native_occluded_corner097.py',
    'tests/test_native_refined_data124.py',
    'tests/test_native_revealed_domain113.py',
    'tests/test_native_route_observation120.py',
    'tests/test_native_side_opening098.py',
    'tests/test_native_singleton_dependency122.py',
    'tests/test_native_singleton_stationary095.py',
    'tests/test_native_static075.py',
    'tests/test_native_stationary_texture085.py',
    'tests/test_native_vantage_replan108.py',
})
NEW_PATHS = frozenset({
    '.github/workflows/test131-log-retention.yml',
    'necroprobe/log_retention.py',
    'patches/loopctrl/check_retention_runtime131.py',
    'patches/loopctrl/check_retention_runtime_gates131.py',
    'patches/loopctrl/check_retention_spool131.py',
    'patches/loopctrl/ngg2_retention131_fixture_helpers.swift',
    'patches/loopctrl/ngg2_retention131_recovery_fixture_helpers.swift',
    'patches/loopctrl/ngg2_retention131_runtime_gates.swift',
    'patches/loopctrl/ngg2_retention131_runtime_tests.swift',
    'patches/loopctrl/ngg2_retention131_spool_tests.swift',
    'patches/loopctrl/run_test131_host.py',
    'patches/loopctrl/run_test131_python39.py',
    'patches/loopctrl/test_device_ci131.py',
    'test_126_retained.sh',
    'tests/data/earlier_rules_on_product142.json',
    'tests/data/real_corpus_labels.json',
    'tests/native_layers.py',
    'tests/test_log_retention131.py',
    'tests/test_log_retention131_source_ci.py',
    'tests/test_native_device_stops140.py',
    'tests/test_native_earlier_rules_on_product142.py',
    'tests/test_native_full_shop_dirt141.py',
    'tests/test_native_motion_consensus142.py',
    'tests/test_native_nontransitive142.py',
    'tests/test_native_passage_rule142.py',
    'tests/test_native_price_line143.py',
    'tests/test_native_refined_lighting141.py',
    'tests/test_native_settle139.py',
    'tests/test_native_top_return143.py',
    'tests/test_native_upper_cadence141.py',
    'tests/test_native_upper_goods137.py',
    'tests/test_native_replay_trace142.py',
    'tests/test_real_corpus.py',
    'tests/test_replay_trace_tool142.py',
    'tests/test_retained_entry131.py',
    'tools/ci_host_local.py',
    'tools/real_corpus.py',
    'tools/replay_trace.py',
    'tools/replay_trace_shim.c',
})
CAPABILITY_METHODS = frozenset({
    'test_current_patch_adds_131_and_preserves_all_prior_claims',
    'test_sealing_requires_one_real_uncommented_131_array_entry',
    'test_package_reports_independent_131_and_preserves_api_profile',
    'test_resealed_131_metadata_patch_or_rpc_mismatch_is_rejected',
    'test_historical_130_manifest_keeps_status_recovery_without_new_claim',
    'test_131_requires_verified_128_but_not_optional_compressed_130',
})
SELECTOR_METHODS = frozenset({
    'test_checkout_matches_the_previous_release_delta_and_repository_scope',
    'test_exact_native_changes_and_all_retained_sources',
    'test_missing_extra_unrelated_or_unchanged_native_source_is_rejected',
    'test_repository_inventory_rejects_missing_extra_and_unrelated_paths',
    'test_pending_scope_and_historical_receipt_names_fail_closed',
    'test_workflow_has_exact_literal_scope_and_full_code_archive_modes',
})
EXPECTED_SELECTED_METHOD_COUNT = 12
MAC_CASE_GROUPS = (('check_retention_runtime131.py', ('published_cleanup',)), ('check_retention_runtime_gates131.py', ('stream_busy', 'legacy_return', 'reader_return', 'exclusive_return', 'capture_return', 'exporter_return', 'current_published', 'current_unpublished', 'multi_publication', 'resolver_close', 'retain_transient', 'retain_persistent', 'terminal_trace', 'startup_failed', 'startup_pending', 'startup_exclusive', 'startup_validation', 'startup_transient')), ('check_retention_spool131.py', ('published_keep', 'full_namespace', 'unknown_preserved', 'campaign_keep', 'campaign_unpublished', 'campaign_broken', 'consumed_uncreated', 'close_unknown', 'recovery_publication', 'multiple_publications', 'recovery_unpublished', 'changed_metadata', 'changed_namespace', 'unresolved_keep', 'metadata_only', 'legacy_disarmed', 'canonical_session_changed', 'terminal_trace_room', 'startup_published_continuous', 'startup_recovery_publication', 'startup_invalid_metadata', 'startup_unpublished_unknown', 'startup_namespace_failure', 'startup_explicit_recovery', 'diagnostic_active', 'diagnostic_quarantine', 'diagnostic_file_ctime', 'volume_quarantine', 'volume_active', 'volume_partial', 'volume_changed_file', 'volume_extra', 'volume_wrong_publication', 'volume_last_anchor_cut', 'volume_hold_intent_cut', 'volume_hold_rename_cut', 'volume_quarantine_wrong_manifest', 'volume_recovery', 'ctime_active_session', 'ctime_verified_payloads', 'ctime_quarantine_partial', 'ctime_active_altered_raw', 'ctime_partial_rename_cut', 'ctime_altered_raw_cut', 'ctime_changed_manifest', 'ctime_changed_receipt', 'ctime_refuse_size', 'race_read_receipt', 'race_read_raw', 'race_unlink_raw', 'race_before_unlink', 'race_active_receipt', 'race_unlink_size', 'same_device_held_resume', 'same_device_before_unlink', 'same_device_hold_size', 'seed-retention_after_intent_sync', 'resume-retention_after_intent_sync', 'seed-retention_after_tombstones_sync', 'resume-retention_after_tombstones_sync', 'seed-retention_after_directory_rename', 'resume-retention_after_directory_rename', 'seed-retention_after_unlink', 'resume-retention_after_unlink', 'seed-retention_before_directory_unlink', 'resume-retention_before_directory_unlink', 'seed-retention_after_directory_unlink', 'resume-retention_after_directory_unlink', 'seed-retention_after_completion_sync', 'resume-retention_after_completion_sync', 'stage-seed-retention_after_active_sync', 'stage-resume-retention_after_active_sync', 'stage-seed-retention_after_plan_sync', 'stage-resume-retention_after_plan_sync', 'stage-seed-retention_after_closed_sync', 'stage-resume-retention_after_closed_sync')), ('check_handover_spool128.py', ('expired_process_A', 'expired_process_B', 'full_pair', 'production_pair', 'full128', 'changed', 'mode_changed', 'ctime_changed', 'wrong_owner', 'wrong_proof', 'unpublished', 'unsafe', 'quota', 'expired', 'unsafe_hardlink', 'unsafe_entry', 'invalid_read', 'one_active', 'expired_cleanup', 'progress_resume', 'historical_owner', 'unreadable_token', 'unselected_A', 'unselected_B', 'unsealed_A', 'unsealed_B', 'resolver_A', 'resolver_B', 'grave_A', 'grave_B', 'grave_C', 'fault_A-handover_after_intent_sync', 'fault_B-handover_after_intent_sync', 'fault_A-handover_after_tombstones_sync', 'fault_B-handover_after_tombstones_sync', 'fault_A-handover_after_authorization_sync', 'fault_B-handover_after_authorization_sync', 'fault_A-handover_after_cycles_rename', 'fault_B-handover_after_cycles_rename', 'fault_A-handover_after_recovery_rename', 'fault_B-handover_after_recovery_rename', 'fault_A-handover_before_unlink', 'fault_B-handover_before_unlink', 'fault_A-handover_after_unlink', 'fault_B-handover_after_unlink', 'fault_A-handover_after_completion_sync', 'fault_B-handover_after_completion_sync', 'cleanup_A-handover_during_expired_scratch_cleanup', 'cleanup_B-handover_during_expired_scratch_cleanup', 'cleanup_A-handover_after_expired_scratch_cleanup', 'cleanup_B-handover_after_expired_scratch_cleanup', 'claim_A-handover_after_active_claim_sync', 'cleanup_B-handover_after_active_claim_sync', 'orphan_A-handover_after_queued_state_sync_before_active', 'orphan_B', 'resolver_cut_A-handover_after_closed_receipt_sync', 'resolver_B-handover_after_closed_receipt_sync', 'resolver_unsynced_A-handover_after_receipt_rename_before_parent_sync', 'resolver_B-handover_after_receipt_rename_before_parent_sync', 'durability_A-handover_after_retired_mkdir_before_parent_sync', 'durability_B-handover_after_retired_mkdir_before_parent_sync', 'durability_A-handover_after_retired_rename_before_parent_sync', 'durability_B-handover_after_retired_rename_before_parent_sync', 'durability_A-handover_after_receipt_rename_before_parent_sync', 'durability_B-handover_after_receipt_rename_before_parent_sync', 'read129_changed', 'read129_mode', 'read129_ctime', 'read129_replace', 'read129_symlink', 'read129_hardlink', 'read129_directory', 'read129_directory_symlink')), ('check_handover_runtime128.py', ('closed_wire', 'request_reader', 'persistence_return', 'owner_loss', 'deadline_before_worker', 'stream_busy', 'exporter_return', 'resident_cancel_io', 'main_return', 'noncampaign_capture_return', 'seen_preserved', 'poisoned_preserved', 'resolver_close', 'legacy_async_return', 'legacy_sync_return', 'retired_profiles', 'retired_corruption')))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(driver, *args):
    return subprocess.check_output(['git', *args], cwd=driver)


def pinned_bytes(driver, name, code):
    path = driver/name
    if path.is_symlink():
        raise ValueError('TEST131 source symlink: '+name)
    raw = path.read_bytes()
    if raw != git(driver, 'show', code+':'+name):
        raise ValueError('TEST131 source differs from pinned CODE: '+name)
    return raw


def manifest_sources(manifest):
    return {**{name: row['patched_sha256'] for name,row in manifest['files'].items()},
        **{name: row['sha256'] for name,row in manifest['additions'].items()}}


def reject_fixture_overrides():
    if any(name == 'BASELINE_NAV' or name.startswith(('NECRO_TEST','NECRO_NAV','NG2_TEST'))
            or re.match(r'^NECRO[0-9]+_',name) for name in os.environ):
        raise ValueError('TEST131 fixture overrides are forbidden')


def ensure_scope():
    if not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS:
        raise ValueError('TEST131 scope is pending; no checks may execute')
    if (EXPECTED_SELECTED_METHOD_COUNT != len(CAPABILITY_METHODS)+len(SELECTOR_METHODS)
            or not all((EXPECTED_NATIVE_CHANGES,EXPECTED_REPOSITORY_CHANGES,NEW_PATHS,MAC_CASE_GROUPS))):
        raise ValueError('TEST131 source and method inventories are incomplete')
    groups = [checker for checker,cases in MAC_CASE_GROUPS]
    if len(groups) != len(set(groups)) or any(not cases or len(cases) != len(set(cases))
            for checker,cases in MAC_CASE_GROUPS):
        raise ValueError('TEST131 native case inventory is empty or duplicated')


def native_inventory(before, current):
    changed = {name for name in set(before)&set(current) if before[name] != current[name]}
    if (len(before) != 37 or len(current) != 37 or set(before) != set(current)
            or changed != set(EXPECTED_NATIVE_CHANGES)):
        raise ValueError('TEST131 exact changed and retained native source inventory differs')
    return changed,set()


def repository_inventory(baseline, differences):
    existing = {name for name in differences&baseline if name != 'README.md' and not name.startswith('docs/')}
    added = {name for name in differences-baseline if name != 'README.md' and not name.startswith('docs/')}
    if existing != set(EXPECTED_REPOSITORY_CHANGES) or added != set(NEW_PATHS):
        raise ValueError('TEST131 exact changed/new repository paths differ')
    return existing,added


def source_identity(driver, sealed, upstream):
    ensure_scope();reject_fixture_overrides()
    code = git(driver,'rev-parse','HEAD').decode().strip()
    if os.environ.get('GITHUB_SHA',code) != code:
        raise ValueError('TEST131 checkout differs from requested CODE')
    path = 'patches/loopctrl/ngg2-manifest.json'
    raw = pinned_bytes(driver,path,code);manifest = json.loads(raw)
    before_manifest = json.loads(git(driver,'show',NATIVE_BASELINE+':'+path))
    current = sealed['native_source_sha256'];before = manifest_sources(before_manifest)
    changed,added_native = native_inventory(before,current)
    build5025 = manifest_sources(json.loads(git(driver,'show',BUILD5025+':'+path)))
    delta = {name for name in current if current[name] != build5025.get(name)}
    if set(build5025) != set(current) or delta != EXPECTED_CHANGES_SINCE_5025:
        raise ValueError('TEST143 native source changes differ from the reviewed build5025 comparison')
    ordinary = set(before_manifest)-{'patch_sha256','files','additions'}
    if (set(manifest) != set(before_manifest)|{'storage_retention131_capability'}
            or any(manifest[key] != before_manifest[key] for key in ordinary)
            or manifest_sources(manifest) != current
            or manifest['storage_retention131_capability'] != CAPABILITY
            or sealed.get('storage_retention131_capability') != CAPABILITY
            or sealed.get('storage_handover128_capability') != before_manifest['storage_handover128_capability']
            or sealed.get('api_version') != '1.98.16-ngg2' or sealed.get('compiler_profile_version') != 3):
        raise ValueError('TEST131 source/API16/profile3/historical capability identity differs')
    for name,expected in current.items():
        source = upstream/name
        if source.is_symlink() or sha(source.read_bytes()) != expected:
            raise ValueError('TEST131 staged native source differs: '+name)
    pinned_bytes(driver,'patches/loopctrl/apply_ngg2.py',code)
    spec = importlib.util.spec_from_file_location('test131_additions',driver/'patches/loopctrl/apply_ngg2.py')
    applier = importlib.util.module_from_spec(spec);spec.loader.exec_module(applier)
    additions = {}
    for name,row in manifest['additions'].items():
        source = applier.addition_source(driver/'patches/loopctrl/ngg2',name,row)
        logical = source.relative_to(driver).as_posix();digest = sha(pinned_bytes(driver,logical,code))
        if digest != current[name]:raise ValueError('TEST131 compiler addition differs: '+logical)
        additions[logical] = dict(native_path=name,driver_sha256=digest,sealed_sha256=digest)
    baseline = {p.decode() for p in git(driver,'ls-tree','-r','--name-only','-z',REPOSITORY_BASELINE).split(b'\0') if p}
    differences = {p.decode() for p in git(driver,'diff','--no-renames','--name-only','-z',REPOSITORY_BASELINE,code,'--').split(b'\0') if p}
    existing,added = repository_inventory(baseline,differences)
    if git(driver,'diff','--no-ext-diff','--name-only',code,'--').strip():
        raise ValueError('TEST131 working source differs from pinned CODE')
    unknown = {p.decode() for p in git(driver,'ls-files','--others','--exclude-standard','-z').split(b'\0') if p}
    if any(not name.startswith('docs/') for name in unknown):raise ValueError('TEST131 unpinned working source exists')
    preserved = {}
    for name in sorted(baseline-set(EXPECTED_REPOSITORY_CHANGES)):
        if name == 'README.md' or name.startswith('docs/'):continue
        data = pinned_bytes(driver,name,code)
        if data != git(driver,'show',REPOSITORY_BASELINE+':'+name):
            raise ValueError('TEST131 preserved source changed: '+name)
        preserved[name] = sha(data)
    ring = json.loads(pinned_bytes(driver,'necroprobe/ring_native_manifest.json',code))
    r12 = json.loads(pinned_bytes(driver,'docs/r12-source-manifest.json',code))
    if len(ring['sources']) != 15 or len(r12['files']) != 40:
        raise ValueError('TEST131 canonical Ring15/R1240 inventory differs')
    return dict(schema='test131-production-source-binding-v1',driver_commit=code,
        native_baseline=NATIVE_BASELINE,repository_baseline=REPOSITORY_BASELINE,
        native_manifest_sha256=sha(raw),changed_native_sources=sorted(changed),native_added=sorted(added_native),
        preserved_native_source_sha256={name:value for name,value in current.items() if name not in changed},
        fixture_source_sha256={name:sha(pinned_bytes(driver,name,code)) for name in sorted(NEW_PATHS)},
        product_sha256={name:sha(pinned_bytes(driver,name,code)) for name in sorted(EXPECTED_REPOSITORY_CHANGES)},
        fixture_compile_source_binding=additions,preserved_source_sha256=preserved,
        changed_repository_paths=sorted(existing),new_repository_paths=sorted(added),
        mac_case_groups=[dict(checker=checker,cases=list(cases)) for checker,cases in MAC_CASE_GROUPS],
        previous_release_source=BUILD5025,changed_native_since_5025=sorted(delta),
        preserved_native_since_5025_sha256={name:current[name] for name in sorted(set(current)-delta)},
        limitation='Actual phone cleanup, complete result custody and gameplay remain separate acceptance.')


def selected_cases(cases):
    cases = list(cases)
    if not cases or len({case.id() for case in cases}) != len(cases):
        raise ValueError('TEST131 missing or duplicate cases')
    return cases


def method_cases(kind, methods, *, exact=False):
    available = set(unittest.defaultTestLoader.getTestCaseNames(kind))
    if not methods or not set(methods) <= available or (exact and set(methods) != available):
        raise ValueError('TEST131 selected method inventory differs: '+kind.__name__)
    return selected_cases(kind(method) for method in sorted(methods))


def run_scope(name, cases, output, evidence, *, receipt_name='test131-host-scope.json'):
    if receipt_name not in ('test131-host-scope.json','test131-python39-scope.json'):
        raise ValueError('TEST131 cannot overwrite historical scope receipts')
    cases = selected_cases(cases);stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.TestSuite(cases))
    log = stream.getvalue();(output/(name+'.txt')).write_text(log);print(log,end='',flush=True)
    evidence[name] = dict(selected=[case.id() for case in cases],tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),expected_failures=len(result.expectedFailures))
    (output/receipt_name).write_text(json.dumps(evidence,indent=2)+'\n')
    if result.testsRun != len(cases) or not result.wasSuccessful() or result.skipped or result.expectedFailures:
        raise RuntimeError(name+': every selected method must execute Green')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('driver','upstream','output'):parser.add_argument(name,type=Path)
    parser.add_argument('--source-only',action='store_true')
    args = parser.parse_args();ensure_scope()
    driver,upstream,output = (getattr(args,name).resolve() for name in ('driver','upstream','output'))
    sys.path[:0] = [str(driver),str(driver/'tests'),str(HERE)]
    verifier = importlib.import_module('verify_package')
    sealed = verifier.inspect_native_sources(upstream,driver);binding = source_identity(driver,sealed,upstream)
    output.mkdir(parents=True,exist_ok=True)
    evidence = dict(schema='test131-host-scope-v1',source_identity=sealed,production_source_binding=binding,
        device_test='not_run',not_run=['gameplay/world collections','iPhone cleanup and result custody acceptance'])
    (output/'test131-source-identity.json').write_text(json.dumps(binding,indent=2)+'\n')
    if args.source_only:return
    cap = importlib.import_module('test_device_ci131');selector = importlib.import_module('test_log_retention131_source_ci')
    run_scope('test131-capability',method_cases(cap.StorageRetentionCapability131Tests,CAPABILITY_METHODS,exact=True),output,evidence)
    run_scope('test131-selector',method_cases(selector.SourceSelection131Tests,SELECTOR_METHODS,exact=True),output,evidence)
    if verifier.inspect_native_sources(upstream,driver) != sealed or source_identity(driver,sealed,upstream) != binding:
        raise ValueError('TEST131 tests changed sealed source')
    evidence['sealed_sources_unchanged_after_tests'] = True
    (output/'test131-host-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')


if __name__ == '__main__':main()
