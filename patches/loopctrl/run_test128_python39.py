"""Actual CPython3.9: retained179 and frozen full-original handover cases."""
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
_spec=importlib.util.spec_from_file_location('test128_retained_python39',HERE/'run_test127_python39.py')
prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(prior)
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_RETAINED_METHOD_COUNT = 179
EXPECTED_HANDOVER_METHOD_COUNT = 64
EXPECTED_SELECTED_METHOD_COUNT = 243
NEW_CASES = (
    ('tests.test_evidence_handover128', 'EvidenceHandoverWire128Tests', 'handover128-new', frozenset({
        'test_closed_storage_preview_is_authenticated_without_any_game_method',
        'test_helper_transport_does_not_admit_game_methods_or_old_queries',
        'test_unknown_retire_resolution_accepts_only_the_same_closed_proof_shape',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverSchema128Tests', 'handover128-new', frozenset({
        'test_authoritative_not_accepted_keeps_original_catalog_and_has_no_bundle_acceptance',
        'test_catalog_keeps_exact_bytes_modes_and_per_source_artifact_identity',
        'test_catalog_rejects_paths_duplicate_rows_bad_modes_and_raw_sha_change',
        'test_inventory_and_artifact_chunks_bind_offsets_hashes_and_eof',
        'test_status_has_exact_18_keys_types_counts_and_operation_binding',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverVolumes128Tests', 'handover128-new', frozenset({
        'test_complete_volume_has_all_original_bytes_modes_and_durable_index',
        'test_directory_manifest_index_and_journal_fsync_complete_before_proof',
        'test_exact_owned_legacy_cache0755_is_durably_hardened_before_custody',
        'test_existing_private_ancestor_permissions_and_owner_are_not_silently_accepted',
        'test_final_zip_digest_keeps_the_same_frozen_volume_verification_deadline',
        'test_forward_chunk_progress_is_throttled_and_includes_final_source_bytes',
        'test_fsync_or_chunk_failure_keeps_originals_and_never_returns_a_proof',
        'test_index_boolean_counts_and_extra_volume_receipts_are_rejected',
        'test_missing_extra_or_wrong_mode_members_block_custody_proof',
        'test_resume_reverifies_completed_volumes_and_sends_no_duplicate_chunks',
        'test_six_completed_volume_checks_refresh_same_snapshot_before_unfinished_read',
        'test_slow_forward_chunks_use_idle_not_absolute_volume_write_deadline',
        'test_source_64mib_boundary_creates_two_volumes_without_raw_staging',
        'test_unsupported_directory_fsync_has_fixed_failure_and_no_custody_ack',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverLifecycle128Tests', 'handover128-new', frozenset({
        'test_changed_refresh_preserves_verified_volumes_and_never_retires',
        'test_completed_marker_without_its_durable_intent_is_rejected_before_rotation',
        'test_default_preview_has_no_chunks_custody_ack_or_game_calls',
        'test_empty_catalog_gets_verified_zero_volume_proof_and_releases_native_operation',
        'test_empty_retire_without_completed_receipt_retains_unknown_intent_and_never_succeeds',
        'test_explicit_handover_verifies_full_bundle_then_refreshes_before_one_retire',
        'test_host_cancellation_and_corrupt_completed_copy_never_send_retire',
        'test_host_custody_change_during_final_native_refresh_never_sends_retire',
        'test_long_preview_has_throttled_phase_heartbeat',
        'test_never_received_retire_is_atomically_closed_then_stops_until_next_explicit_invocation',
        'test_queued_restart_required_stops_without_waiting_for_status_or_reset',
        'test_resume_prunes_only_safe_current_operation_partials_after_matching_ready',
        'test_stop_during_durable_retire_intent_never_dispatches_the_request',
        'test_unknown_or_changed_catalog_preserves_every_uncommitted_partial',
        'test_unknown_resolution_restart_required_keeps_intent_and_stops_without_game',
        'test_unknown_resume_reverifies_custody_before_any_resolution_rpc',
        'test_unknown_retire_is_not_replayed_and_next_invocation_uses_status_only',
        'test_unpublished_and_restart_required_do_not_transfer_or_reset_input',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverEntry128Tests', 'handover128-new', frozenset({
        'test_check_is_local_and_does_not_change_normal126_required_capabilities',
        'test_cli_completed_pending_and_restart_outcomes_are_specific',
        'test_cli_errors_never_print_remote_text_tokens_or_private_paths',
        'test_closed_unaccepted_and_unconfirmed_retire_give_safe_next_invocation_guidance',
        'test_preview_is_default_and_uses_home_private_storage_without_game_calls',
    }), True),
    ('tests.test_managed_handover128', 'ManagedHandover128Tests', 'handover128-new', frozenset({
        'test_after_handover_failure_is_not_reported_as_overall_success',
        'test_conflicting_or_unknown_arguments_make_no_helper_or_game_calls',
        'test_failed_handover_before_normal_test_blocks_game_start',
        'test_failed_old_collection_is_not_followed_by_handover',
        'test_managed_entry_hands_over_before_and_only_after_completed_normal_test',
        'test_pending_before_uses_explicit_recovery_then_handover_and_stops',
        'test_pending_recovery_failure_preserves_records_and_never_falls_through_to_normal',
        'test_recovery_and_finite_modes_keep_original_arguments',
        'test_restart_required_instructs_full_restart_without_game_or_input_reset',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverTransport129Tests', 'handover128-new', frozenset({
        'test_inventory_and_chunk_keep_real_owned_timer_for_eight_seconds_including_crypto',
        'test_preview_status_retire_and_schema_keep_two_seconds',
        'test_read_override_preserves_mac_id_wire_cap_and_transport_after_failure',
        'test_read_timeout_caps_and_closed_method_validation_do_not_widen',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverEntry129Tests', 'handover128-new', frozenset({
        'test_real_entry_requests_read_capacity_eight_without_changing_preview_mode',
    }), True),
    ('tests.test_evidence_handover128', 'EvidenceHandoverLease129Tests', 'handover128-new', frozenset({
        'test_changed_inactive_or_unknown_refresh_sends_no_further_chunk_or_retire',
        'test_inventory_replay_refreshes_before_200_second_idle_boundary_without_rebinding_raw_catalog',
        'test_mid_volume_fresh_preview_retains_its_original_300_second_job_bound',
        'test_replayed_files_refresh_at_200_mid_volume_and_bind_ready_completion_to_same_proof',
        'test_unknown_retire_never_runs_time_based_preview_or_reposts_the_intent',
    }), True),
)
CASES = prior.CASES + NEW_CASES
SOURCE_PATHS = prior.SOURCE_PATHS + (
    '.github/workflows/test128-storage-handover.yml',
    'patches/loopctrl/run_test128_host.py', 'patches/loopctrl/run_test128_python39.py',
    'necroprobe/evidence_handover.py', 'test_126_managed.sh',
    'tests/test_evidence_handover128.py', 'tests/test_managed_handover128.py',
)



def host_module():
    spec=importlib.util.spec_from_file_location('test128_python39_host',HERE/'run_test128_host.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def selected_suite(driver):
    if (not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS or not CASES
            or EXPECTED_SELECTED_METHOD_COUNT != EXPECTED_RETAINED_METHOD_COUNT+EXPECTED_HANDOVER_METHOD_COUNT
            or EXPECTED_SELECTED_METHOD_COUNT != sum(len(row[3]) for row in CASES)):
        raise ValueError('TEST128 actual Python3.9 method scope is pending')
    host=host_module();host.ensure_scope();host.reject_fixture_overrides()
    selected=[]
    for name,klass,_label,methods,exact in CASES:
        module=importlib.import_module(name)
        if Path(module.__file__).resolve()!=driver/(name.replace('.','/')+'.py'):
            raise ValueError('TEST128 fixture escaped pinned driver')
        selected.extend(host.method_cases(getattr(module,klass),methods,exact=exact))
    selected=host.selected_cases(selected)
    if len(selected)!=EXPECTED_SELECTED_METHOD_COUNT:
        raise ValueError('TEST128 actual Python3.9 selected count differs')
    return host,selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('driver',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if sys.version_info[:3]!=(3,9,25) or platform.python_implementation()!='CPython' or hasattr(0,'bit_count'):
        raise SystemExit('Actual CPython3.9.25 is required')
    driver,output=args.driver.resolve(),args.output.resolve()
    sys.path[:0]=[str(driver),str(driver/'tests'),str(HERE)]
    host,selected=selected_suite(driver)
    code=host.git(driver,'rev-parse','HEAD').decode().strip()
    dependencies=set()
    for module in tuple(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path:
            try:relative=Path(path).resolve().relative_to(driver).as_posix()
            except ValueError:continue
            if relative.endswith('.py'):dependencies.add(relative)
    if len(SOURCE_PATHS)!=len(set(SOURCE_PATHS)) or not dependencies<=set(SOURCE_PATHS):
        raise ValueError('TEST128 source dependency escaped frozen inventory: '+repr(sorted(dependencies-set(SOURCE_PATHS))))
    before={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in SOURCE_PATHS}
    syntax=subprocess.run(['sh','-n',str(driver/'test_126.sh')],capture_output=True,text=True)
    check=subprocess.run([sys.executable,'-m','necroprobe.test126','--check'],cwd=driver,capture_output=True,text=True)
    managed_syntax=subprocess.run(['sh','-n',str(driver/'test_126_managed.sh')],capture_output=True,text=True)
    handover_check=subprocess.run([sys.executable,'-m','necroprobe.evidence_handover','--check'],cwd=driver,capture_output=True,text=True)
    entry_ok=syntax.returncode==0 and check.returncode==0 and check.stdout.strip()==(
        'native-device-failures-trial-v126 / 1.98.16-ngg2') and managed_syntax.returncode==0 and (
        handover_check.returncode==0 and handover_check.stdout.strip()=='native-storage-handover-v1 / 1.98.16-ngg2')
    output.mkdir(parents=True,exist_ok=True)
    import PIL
    evidence=dict(schema='test128-python39-scope-v1',driver_commit=code,
        scope='retained179 plus frozen full-original handover cases; TEST126 entry identity is unchanged',
        interpreter_version=sys.version,interpreter=platform.python_implementation(),
        interpreter_executable_sha256=hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        python_version=list(sys.version_info[:3]),pillow_version=PIL.__version__,source_sha256=before,
        shell_syntax=dict(returncode=syntax.returncode,stdout=syntax.stdout,stderr=syntax.stderr),
        entry_check=dict(returncode=check.returncode,stdout=check.stdout,stderr=check.stderr),
        managed_shell_syntax=dict(returncode=managed_syntax.returncode,stdout=managed_syntax.stdout,stderr=managed_syntax.stderr),
        handover_entry_check=dict(returncode=handover_check.returncode,stdout=handover_check.stdout,stderr=handover_check.stderr),
        not_run=['gameplay C/world suites','native checks run separately on actual Mac Swift','iPhone acceptance'],device_test='not_run')
    host.run_scope('test128-python39',selected,output,evidence,receipt_name='test128-python39-scope.json')
    after={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in before}
    evidence.update(sources_unchanged=before==after,product_pass=entry_ok and before==after)
    (output/'test128-python39-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['product_pass']:raise SystemExit('TEST128 entry/source identity must pass')


if __name__=='__main__':main()
