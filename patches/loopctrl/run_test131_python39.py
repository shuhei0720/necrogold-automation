"""Actual CPython3.9: exact retention/client entry and direct custody regressions."""
import argparse
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_SELECTED_METHOD_COUNT = 52
CASES = (
    ('tests.test_log_retention131', 'RetentionTransport131Tests', frozenset({
        'test_authenticated_retention_reply_preserves_mac_id_limits_and_single_request',
        'test_cleanup_accepts_only_the_new_storage_retention_request',
        'test_new_capability_is_required_by_actual_schema_gate_before_cleanup',
        'test_readonly_prepare_accepts_false_only_and_preserves_two_second_rpc_limit',
        'test_storage_only_allowlist_refuses_game_path_ids_and_unknown_actions',
    }), True),
    ('tests.test_log_retention131', 'RetentionProtocol131Tests', frozenset({
        'test_changed_keep_waits_for_old_terminal_before_new_cleanup',
        'test_cleanup_once_then_status_poll_preserves_keep_and_durable_intent',
        'test_closed_payload_rejects_extra_keys_wrong_ids_types_and_count_overflow',
        'test_cold_first_request_waits_for_scan_in_both_restart_flag_regimes',
        'test_failed_or_malformed_prepare_never_sends_maintenance',
        'test_legacy_accepted_intent_uses_only_bounded_sameproof_status_before_cap131',
        'test_legacy_intent_resolves_even_when_new_capability_gate_then_rejects_old_ipa',
        'test_legacy_unaccepted_copy_is_not_resumed_and_no_existing_volume_is_changed',
        'test_legacy_unknown_failure_blocks_cap131_gate_and_new_cleanup',
        'test_prepare_retries_only_authenticated_storage_busy',
        'test_real_restart_requirement_is_preserved_after_scan_ready',
        'test_scan_and_maintenance_share_one_deadline_including_legacy',
        'test_scan_wait_cancel_and_deadline_preserve_current_and_legacy_journals',
        'test_scan_wait_preserves_unknown_journal_then_queries_same_operation',
        'test_uncertain_cleanup_resumes_same_operation_without_resending',
        'test_unknown_unaccepted_operation_is_closed_before_fresh_operation',
        'test_unresolved_or_cancelled_operation_never_creates_another_cleanup',
    }), True),
    ('tests.test_log_retention131', 'RetentionSelection131Tests', frozenset({
        'test_authoritative_per_run_journal_wins_over_stale_selector_published_boolean',
        'test_closed_prior_with_missing_archives_can_prepare_without_reading_any_old_zip',
        'test_finite_pending_fields_are_protected_even_with_inconsistent_running_state',
        'test_finite_published_pending_run_keeps_identity_when_active_selector_is_lost',
        'test_lost_or_corrupt_authoritative_selector_fails_closed_without_guessing_from_history',
        'test_new_history_before_selector_crash_keeps_old_authority_and_can_retry',
        'test_pending_campaign_keeps_root_and_requests_only_recovery',
        'test_pending_explicit_recovery_and_noncompleted_cleanup_never_prepare_a_new_root',
        'test_prepared_selector_uses_ordinary_new_start_without_requiring_old_archive_presence',
        'test_published_before_releases_all_past_and_after_keeps_last_child_for_entire_campaign',
    }), True),
    ('tests.test_log_retention131', 'RetentionMain131Tests', frozenset({
        'test_explicit_recovery_keeps_original_ledger_without_preparing_new_root',
        'test_pending_before_routes_recovery_without_preparing_any_new_root',
        'test_selection_cleanup_and_prepared_selector_share_one_device_lease',
        'test_unknown_or_unfinished_cleanup_never_prepares_new_start',
    }), True),
    ('tests.test_retained_entry131', 'RetainedEntry131Tests', frozenset({
        'test_explicit_recovery_and_finite_arguments_keep_existing_entry_semantics',
        'test_failed_final_cleanup_never_reports_overall_success',
        'test_failed_or_interrupted_cleanup_blocks_game_start',
        'test_failed_trial_or_collection_never_runs_after_cleanup',
        'test_incomplete_recovery_is_not_followed_by_cleanup_or_a_new_start',
        'test_invalid_arguments_never_invoke_cleanup_or_game',
        'test_new_entry_cleans_before_and_keeps_current_after_completed_trial_without_fullcopy',
        'test_pending_collection_routes_existing_recovery_then_stops_without_new_game',
        'test_restart_required_is_reported_without_start_or_reset',
        'test_termination_during_child_stops_without_post_collection_cleanup',
    }), True),
    ('tests.test_continuous_client126', 'ContinuousClient126Tests', frozenset({
        'test_continuous_and_saved_recovery_entry_keep_126_namespace',
        'test_live_chain_keeps_126_archives_and_posts_initial_restart_once',
        'test_uncertain_start_recovers_same_root_without_a_second_post',
    }), False),
    ('tests.test_native_cycle_client095', 'CycleClient095Tests', frozenset({
        'test_095_zip_prefix_filename_receipt_and_all_registered_bytes',
    }), False),
    ('tests.test_evidence_handover128', 'EvidenceHandoverLifecycle128Tests', frozenset({
        'test_unknown_retire_is_not_replayed_and_next_invocation_uses_status_only',
    }), False),
    ('tests.test_evidence_handover130', 'CompressedLifecycle130Tests', frozenset({
        'test_old_cap_durable_unknown_resolves_status_only_before_new_cap_gate',
    }), False),
)
SOURCE_PATHS = (
    '.github/workflows/test131-log-retention.yml',
    'necroprobe/__init__.py',
    'necroprobe/__main__.py',
    'necroprobe/campaign099.py',
    'necroprobe/campaign116.py',
    'necroprobe/campaign_diagnostics114.py',
    'necroprobe/campaign_forensic116.py',
    'necroprobe/capture.py',
    'necroprobe/crypto.py',
    'necroprobe/cycle_publication.py',
    'necroprobe/deadlines.py',
    'necroprobe/evidence_handover.py',
    'necroprobe/input_path.py',
    'necroprobe/irregular.py',
    'necroprobe/log_retention.py',
    'necroprobe/native_cycle.py',
    'necroprobe/native_walk.py',
    'necroprobe/protocol.py',
    'necroprobe/rpc_diagnostics.py',
    'necroprobe/session.py',
    'necroprobe/start_admission126.py',
    'necroprobe/storage_admission127.py',
    'necroprobe/test069.py',
    'necroprobe/test099.py',
    'necroprobe/test111.py',
    'necroprobe/test112.py',
    'necroprobe/test113.py',
    'necroprobe/test114.py',
    'necroprobe/test115.py',
    'necroprobe/test116.py',
    'necroprobe/test117.py',
    'necroprobe/test118.py',
    'necroprobe/test119.py',
    'necroprobe/test120.py',
    'necroprobe/test121.py',
    'necroprobe/test122.py',
    'necroprobe/test123.py',
    'necroprobe/test124.py',
    'necroprobe/test125.py',
    'necroprobe/test126.py',
    'necroprobe/trial_evidence099.py',
    'necroprobe/validation.py',
    'patches/loopctrl/run_test131_host.py',
    'patches/loopctrl/run_test131_python39.py',
    'test_126.sh',
    'test_126_managed.sh',
    'test_126_retained.sh',
    'tests/input_path_support.py',
    'tests/test_campaign099.py',
    'tests/test_capture.py',
    'tests/test_continuous_client116.py',
    'tests/test_continuous_client126.py',
    'tests/test_evidence_handover128.py',
    'tests/test_evidence_handover130.py',
    'tests/test_initial_restart117.py',
    'tests/test_log_retention131.py',
    'tests/test_native_cycle_client094.py',
    'tests/test_native_cycle_client095.py',
    'tests/test_native_irregular_client110.py',
    'tests/test_protocol.py',
    'tests/test_restart_yield112.py',
    'tests/test_retained_entry131.py',
    'tests/test_rpc_diagnostics.py',
    'tests/test_source_geometry.py',
    'tests/timer_support.py',
)


def host_module():
    spec = importlib.util.spec_from_file_location('test131_python39_host', HERE/'run_test131_host.py')
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def selected_suite(driver):
    if (not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS or not CASES
            or EXPECTED_SELECTED_METHOD_COUNT != sum(len(row[2]) for row in CASES)):
        raise ValueError('TEST131 Python3.9 method inventory is pending')
    host = host_module();host.ensure_scope();host.reject_fixture_overrides()
    cases = []
    for module_name,class_name,methods,exact in CASES:
        module = importlib.import_module(module_name)
        if Path(module.__file__).resolve() != driver/(module_name.replace('.','/')+'.py'):
            raise ValueError('TEST131 fixture escaped pinned driver')
        cases.extend(host.method_cases(getattr(module,class_name),methods,exact=exact))
    cases = host.selected_cases(cases)
    if len(cases) != EXPECTED_SELECTED_METHOD_COUNT:raise ValueError('TEST131 exact method count differs')
    return host,cases


def imported_sources(driver):
    dependencies = set()
    for module in tuple(sys.modules.values()):
        path = getattr(module,'__file__',None)
        if path:
            try:relative = Path(path).resolve().relative_to(driver).as_posix()
            except ValueError:continue
            if relative.endswith('.py'):dependencies.add(relative)
    return dependencies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('driver',type=Path);parser.add_argument('output',type=Path)
    args = parser.parse_args()
    if sys.version_info[:3] != (3,9,25) or platform.python_implementation() != 'CPython' or hasattr(0,'bit_count'):
        raise SystemExit('Actual CPython3.9.25 is required')
    driver,output = args.driver.resolve(),args.output.resolve()
    sys.path[:0] = [str(driver),str(driver/'tests'),str(HERE)]
    host = host_module();code = host.git(driver,'rev-parse','HEAD').decode().strip()
    before = {name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in SOURCE_PATHS}
    if len(SOURCE_PATHS) != len(set(SOURCE_PATHS)):raise ValueError('Duplicate Python source declaration')
    host,cases = selected_suite(driver)
    syntax = subprocess.run(['sh','-n',str(driver/'test_126_retained.sh')],capture_output=True,text=True)
    entry = subprocess.run([sys.executable,'-m','necroprobe.test126','--check'],cwd=driver,capture_output=True,text=True)
    retained = subprocess.run([sys.executable,'-m','necroprobe.log_retention','--check'],cwd=driver,capture_output=True,text=True)
    entry_ok = (syntax.returncode == entry.returncode == retained.returncode == 0
        and entry.stdout.strip() == 'native-device-failures-trial-v126 / 1.98.16-ngg2'
        and retained.stdout.strip() == 'native-storage-retention-v131 / 1.98.16-ngg2')
    output.mkdir(parents=True,exist_ok=True)
    import PIL
    evidence = dict(schema='test131-python39-scope-v1',driver_commit=code,
        scope='retention46 plus6 directly related entry/custody cases; normal TEST126 source unchanged',
        python_version=list(sys.version_info[:3]),interpreter=platform.python_implementation(),interpreter_version=sys.version,
        interpreter_executable_sha256=hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        pillow_version=PIL.__version__,source_sha256=before,
        shell_syntax=dict(returncode=syntax.returncode,stdout=syntax.stdout,stderr=syntax.stderr),
        entry_check=dict(returncode=entry.returncode,stdout=entry.stdout,stderr=entry.stderr),
        retained_entry_check=dict(returncode=retained.returncode,stdout=retained.stdout,stderr=retained.stderr),
        device_test='not_run',not_run=['gameplay/world suites','native checks run on actual Mac separately','iPhone acceptance'])
    host.run_scope('test131-python39',cases,output,evidence,receipt_name='test131-python39-scope.json')
    dependencies = imported_sources(driver)
    if not dependencies <= set(SOURCE_PATHS):
        raise ValueError('TEST131 executed import escaped frozen source inventory: '+repr(sorted(dependencies-set(SOURCE_PATHS))))
    after = {name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in before}
    evidence.update(sources_unchanged=before==after,product_pass=entry_ok and before==after,
        executed_imported_source_paths=sorted(dependencies))
    (output/'test131-python39-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['product_pass']:raise SystemExit('TEST131 entry and pinned source identity must pass')


if __name__ == '__main__':main()
