"""Actual Python3.9: retained client164 plus storage-admission diagnostics15."""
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
EXPECTED_RETAINED_METHOD_COUNT = 164
EXPECTED_STORAGE_METHOD_COUNT = 15
EXPECTED_SELECTED_METHOD_COUNT = 179
CASES = (
    ('tests.test_start_admission126', 'StartAdmissionCampaign126Tests', 'storage127-retained', frozenset({
        'test_manual_next_invocation_rechecks_prepare_and_reuses_the_unconsumed_root',
        'test_old_client_keeps_generic_refusal_even_when_parser_knows_the_cause',
        'test_only_126_continuous_client_enables_start_admission_diagnostics',
        'test_pending_then_ready_refusal_stores_fixed_cause_without_repost_or_cancel',
        'test_uncertain_transport_start_still_recovers_the_original_root_without_repost',
        'test_unknown_refusal_and_unrecognized_injected_detail_remain_generic',
        'test_untrusted_refusal_cannot_clear_intent_even_with_a_known_injected_reason',
    }), True),
    ('tests.test_start_admission126', 'StartAdmissionEntry126Tests', 'storage127-retained', frozenset({
        'test_generic_diagnostic_refusal_explicitly_keeps_its_cause_unknown',
        'test_old_entry_advice_and_check_identity_are_unchanged',
        'test_storage_cause_is_explained_without_blind_retry_or_recovery_advice',
    }), True),
    ('tests.test_start_admission126', 'StartAdmissionProtocol126Tests', 'storage127-retained', frozenset({
        'test_authenticated_exact_native_messages_have_fixed_safe_reason_codes',
        'test_bad_mac_wrong_id_and_malformed_error_never_reveal_a_reason',
        'test_full_protocol_nonstart_rpc_keeps_its_original_generic_error',
        'test_only_exact_typed_initial_continuous_irregular_start_is_classified',
        'test_suffix_prefix_unknown_text_and_other_codes_have_no_specific_reason',
    }), True),
    ('tests.test_rpc_diagnostics', 'DiagnosticReportTests', 'storage127-retained', frozenset({
        'test_allowed_parent_and_cleanup_overrides_keep_prior_detail_and_unconfirmed_candidate',
        'test_completed_success_pending_and_inconsistent_event_injections_are_rejected',
        'test_encrypted_failure_collect_save_read_keeps_sanitized_detail_and_host_stage_end',
        'test_every_rpc_failure_is_terminal_and_other_stages_are_unclassified',
        'test_malformed_diagnostic_fields_unknown_keys_and_invalid_code_category_pairs_are_rejected',
        'test_report_roundtrips_malformed_and_unknown_remote_errors',
        'test_stage_timing_includes_checkpoint_io_before_send',
        'test_success_has_null_detail_and_same_safe_candidate_contract',
        'test_valid_diagnostic_schema_roundtrips',
    }), True),
    ('tests.test_rpc_diagnostics', 'DiagnosticRunTests', 'storage127-retained', frozenset({
        'test_cli_default_and_explicit_ids_and_invalid_id',
        'test_old_schema_is_rejected_without_rewriting_original',
        'test_parent_override_retains_prior_rpc_observation_and_prints_separately',
        'test_parent_rejects_checkpoint_swapped_to_other_run_identity_or_revision',
        'test_test012_parent_passes_and_displays_id_start_and_revision',
        'test_worker_rejects_mismatch_before_pairing_or_network',
        'test_worker_requires_expected_start_before_any_pairing',
        'test_wrapper_accepts_only_no_args_or_sole_python_crypto_at_preflight',
        'test_wrapper_rejects_overrides_before_python_keeper_or_network',
    }), True),
    ('tests.test_rpc_diagnostics', 'RpcDiagnosticTests', 'storage127-retained', frozenset({
        'test_ax_duration_grammar_accepts_only_one_to_three_decimal_digits',
        'test_bad_mac_and_wrong_id_remain_transport_errors_with_no_remote_detail',
        'test_code_alone_and_unknown_or_embedded_prefix_are_unclassified',
        'test_free_text_suffix_cannot_change_category',
        'test_invalid_error_schema_has_fixed_category_and_sanitized_optional_code',
        'test_invalid_json_and_http_failure_are_not_remote_errors',
        'test_known_source_prefixes_are_classified_without_retaining_remote_text',
        'test_non_find_rpc_never_gets_specific_find_category',
        'test_non_fixed_find_params_never_get_specific_category',
        'test_oversized_message_is_unclassified_but_shape_valid',
        'test_result_and_error_coexistence_is_malformed_even_with_valid_code',
        'test_success_dictionary_and_invalid_result_contract_remain_unchanged',
    }), True),
    ('tests.test_protocol', 'ProtocolTests', 'storage127-retained', frozenset({
        'test_authenticated_response_and_clock_boundaries',
        'test_bad_mac_wrong_id_and_error_are_rejected',
        'test_base64_decoded_size_boundary',
        'test_brackets_and_escaped_quotes_in_json_string',
        'test_crypto_matches_independent_hmac_counter_vector',
        'test_huge_integer_is_validation_error_not_overflow',
        'test_json_depth_nodes_duplicates_nonfinite_and_bytes_limits',
        'test_json_nodes_rejected_before_object_allocation',
        'test_launch_is_exact_game_only_and_never_retried',
        'test_pairing_only_unambiguous_existing_local_record',
        'test_rpc_error_does_not_expose_server_text',
        'test_screenshot_params_finite_and_bounded',
        'test_tap_is_rejected_before_any_network_call',
    }), True),
    ('tests.test_campaign_startup125', 'CampaignStartup125Tests', 'storage127-retained', frozenset({
        'test_actual_pending_then_scan_ready_starts_once_after_prepare',
        'test_cancellation_after_a_read_or_wait_never_admits_or_retries',
        'test_explicit_failure_states_are_not_all_notification_errors',
        'test_late_authenticated_unpublished_ids_still_enter_only_old_recovery',
        'test_late_explicit_failure_is_reported_before_admission_expiry',
        'test_malformed_ready_cannot_be_repaired_or_used_to_start',
        'test_only_125_continuous_client_opts_in_and_false_flag_keeps_single_query',
        'test_pending_stops_at_original_admission_deadline_without_a_journal_or_post',
        'test_read_connection_failure_is_not_replayed_and_does_not_write_start_intent',
        'test_ready_reply_at_or_after_original_deadline_never_admits_a_start',
        'test_recovery_only_waits_for_complete_scan_before_reporting_no_records',
        'test_sole_post_guard_reuses_the_first_prepare_deadline_after_durable_intent',
        'test_source_fix_banner_and_error_details_do_not_change_check_identity',
        'test_uncertain_post_after_prepare_wait_is_never_posted_again',
    }), True),
    ('tests.test_continuous_client126', 'ContinuousClient126Tests', 'storage127-retained', frozenset({
        'test_116_117_118_119_120_121_122_123_124_125_126_histories_remain_isolated_with_or_without_selector',
        'test_126_inherits_startup_wait_and_initial_restart_in_both_modes',
        'test_126_pending_scan_uses_the_inherited_wait_then_starts_once',
        'test_126_reports_inherited_scan_timeout_without_new_game',
        'test_126_schema_is_distinct_and_only_supported_numbers_are_admitted',
        'test_both_modes_require_126_implementation_without_changing_old_clients',
        'test_check_and_finite_entry_use_126_identity',
        'test_continuous_and_saved_recovery_entry_keep_126_namespace',
        'test_finite_mode_keeps_the_single_initial_restart_post',
        'test_live_chain_keeps_126_archives_and_posts_initial_restart_once',
        'test_old_ipa_is_blocked_before_either_pipeline_sends_native_requests',
        'test_shell_has_126_identity_and_rejects_conflicting_modes_before_device_use',
        'test_uncertain_start_recovers_same_root_without_a_second_post',
        'test_wrong_history_or_spool_makes_no_native_request',
    }), True),
    ('tests.test_continuous_client116', 'ContinuousClientEntry116Tests', 'storage127-retained', frozenset({
        'test_known_not_started_notice_requests_normal_retry_instead_of_recovery',
    }), True),
    ('tests.test_continuous_client116', 'ContinuousClientRun116Tests', 'storage127-retained', frozenset({
        'test_authenticated_not_admitted_resets_intent_without_reposting_and_rechecks_prepare',
        'test_cancel_between_durable_intent_and_transport_sends_no_start',
        'test_cancelled_last_child_may_retain_a_real_unused_qualified_snapshot',
        'test_collection_failure_resumes_original_children_without_new_start',
        'test_continuation_requires_the_real_negative_restart_and_epoch_chain',
        'test_first_floor_itself_and_parent_deadline_equality_remain_legal',
        'test_live_handoffs_export_nothing_then_collect_and_publish_every_child',
        'test_local_status_save_failure_still_cancels_the_live_root',
        'test_lost_selector_uses_durable_root_intent_instead_of_new_start',
        'test_missing_new_capability_never_posts_a_start',
        'test_native_restart_reconstructs_all_child_links_and_only_recovers',
        'test_no_continuous_opt_in_cannot_create_a_new_native_root',
        'test_orphan_native_namespaces_are_all_recovered_without_a_new_start',
        'test_qualified_zero_snapshot_cannot_verify_a_continued_child',
        'test_recovered_root_keeps_unknown_diagnostics_from_every_child',
        'test_root_deadline_cannot_be_extended_by_a_later_status_reply',
        'test_seal_clock_session_terminal_and_qualified_binding_cannot_be_forged',
        'test_uncertain_start_is_never_posted_again_and_recovery_has_no_keepalive',
        'test_unordered_orphan_namespaces_reconstruct_in_child_index_order',
        'test_unsealed_storage_failure_keeps_all_archives_and_incomplete_result',
        'test_untrusted_not_admitted_code_keeps_the_uncertain_original_intent',
        'test_unused_last_qualification_is_not_a_zero_or_unexplained_positive_stop',
        'test_wrong_frames_digest_cannot_complete_or_drop_any_child_archive',
    }), True),
    ('tests.test_continuous_client116', 'ContinuousClientWire116Tests', 'storage127-retained', frozenset({
        'test_continuous_start_is_explicit_without_the_old_yield_flag',
        'test_old_client_keeps_rejecting_new_flags_and_new_query',
        'test_root_status_has_only_the_root_identity_and_typed_keepalive',
        'test_root_status_rejects_duplicate_out_of_order_missing_and_mistyped_children',
        'test_running_and_stopped_root_statuses_keep_all_ordered_children',
        'test_start_refuses_false_untyped_flags_extra_fields_and_other_profiles',
    }), True),
    ('tests.test_native_cycle_client094', 'CycleClient094Tests', 'storage127-retained', frozenset({
        'test_ack_failure_retains_same_archive_and_retries_no_game_start',
        'test_authenticated_definitive_not_started_is_distinct_from_unknown_start',
        'test_cancel_after_durable_start_intent_never_posts_start',
        'test_changed_completed_archive_blocks_ack_and_preserves_destination',
        'test_changed_png_blocks_ack',
        'test_collection_recovers_all_records_and_batched_png_without_pixel_classifier',
        'test_durable_per_run_journal_survives_interruption_before_active_mirror',
        'test_envelope_requires_exact_schema_mode_profile_and_run',
        'test_fresh_session_starts_once_after_ready_and_keeps_heartbeat_before_terminal',
        'test_gameworker_drain_is_required_before_manifest',
        'test_interrupted_diagnostic_is_saved_but_never_claimed_normal_completion',
        'test_late_terminal_assessment_is_reported_as_unadopted_not_unexecuted_or_negative',
        'test_later_explicit_invocation_starts_new_id_only_after_prior_receipt_and_zip_verify',
        'test_malformed_not_started_error_cannot_clear_uncertain_input_intent',
        'test_manifest_hash_is_of_exact_utf8_not_python_reserialization',
        'test_manifest_registry_rejects_extra_fields_duplicate_ids_and_bool_lengths',
        'test_method_admission_rejects_oldprofile_unknownfields_and_arbitrary_input',
        'test_missing_frame_metadata_never_resolves_or_publishes',
        'test_missing_header_is_publishable_only_as_explicit_interrupted_diagnostic',
        'test_native_pending_deadline_and_cancellation_do_not_reissue_after_expiry',
        'test_native_unpublished_id_is_recovered_without_new_start',
        'test_new_profile_has_an_explicit_admitted_client_not_old_profile_fallback',
        'test_notification_preflight_failure_can_start_on_next_explicit_invocation',
        'test_only_authenticated_dedicated_pending_code_is_automatically_polled',
        'test_permission_denied_never_sends_start',
        'test_png_all_chunks_crc_and_rgba_geometry_are_verified',
        'test_published_ack_occurs_only_after_full_crc_sha_zip_and_destination_copy',
        'test_real_encrypted_pending_reply_is_polled_but_bad_mac_is_not',
        'test_return_zip_deflates_stored_recovery_png_and_preserves_all_bytes',
        'test_same_offset_retry_preserves_and_compares_uncheckpointed_suffix',
        'test_schema_requires_current_api_new_capability_and_integer_protocol',
        'test_start_admission_guard_runs_after_crypto_before_transport',
        'test_started_unknown_frozen_terminal_remains_exportable_without_new_input',
        'test_uncertain_start_is_sent_once_and_next_invocation_only_recovers_same_id',
    }), True),
    ('tests.test_startup_diagnostic125', 'StartupDiagnostic125Tests', 'storage127-retained', frozenset({
        'test_connection_failure_also_writes_a_diagnostic',
        'test_final_ready_sample_controls_exit_after_pending_samples',
        'test_later_rpc_failure_preserves_and_saves_first_sample',
        'test_main_ready_exit_and_save_error_are_one_shot_and_sanitized',
        'test_no_raw_identifiers_tokens_paths_or_exception_text_reach_outputs',
        'test_os_errors_and_unknown_transport_values_are_sanitized',
        'test_pairing_failure_does_not_send_prepare',
        'test_pending_denied_failed_scan_and_unpublished_are_distinct',
        'test_prepare_is_the_only_allowed_rpc_and_requires_authorization_false',
        'test_prepare_schema_is_validated_without_repairing_raw_packets',
        'test_ready_prepare_is_sampled_three_times_without_a_start',
        'test_real_125_schema_gate_precedes_pairing_and_authenticated_prepare',
        'test_report_file_is_exclusive_private_and_never_overwrites',
        'test_schema_refusal_reads_no_pairing_and_sends_no_rpc',
    }), True),
    ('tests.test_storage_admission127', 'StorageAdmissionCampaign127Tests', 'storage127-new', frozenset({
        'test_manual_next_invocation_has_no_stale_metadata_and_rechecks_prepare',
        'test_old_client_and_invalid_metadata_keep_existing_fallback',
        'test_ready_refusal_returns_current_diagnostic_without_post_or_cancel_replay',
        'test_storage_metadata_never_changes_ledger_schema_or_local_journal',
        'test_untrusted_or_other_refusals_cannot_attach_storage_metadata',
    }), True),
    ('tests.test_storage_admission127', 'StorageAdmissionEntry127Tests', 'storage127-new', frozenset({
        'test_invalid_stale_and_nonstorage_metadata_are_not_displayed',
        'test_namespace_count_line_shows128_and_original_limit',
        'test_storage_owner_validation_is_explained_without_misreporting_capacity',
        'test_unmeasured_values_are_never_printed_as_zero_or_inferred_from_phone',
    }), True),
    ('tests.test_storage_admission127', 'StorageAdmissionProtocol127Tests', 'storage127-new', frozenset({
        'test_authenticated_current_storage_failure_preserves_only_closed_diagnostic',
        'test_bad_mac_id_and_error_shape_keep_existing_unknown_handling',
        'test_constructor_copies_and_revalidates_safe_optional_property',
        'test_missing_old_and_future_data_keep_existing_storage_reason',
        'test_non_storage_refusals_and_request_mismatch_never_adopt_storage_metadata',
        'test_unknown_extra_missing_and_inconsistent_fields_drop_optional_diagnostic',
    }), True),
)
SOURCE_PATHS = (
    '.github/workflows/test127-storage-admission.yml',
    'diagnose_startup125.py',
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
    'necroprobe/input_path.py',
    'necroprobe/irregular.py',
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
    'patches/loopctrl/run_test127_host.py',
    'patches/loopctrl/run_test127_python39.py',
    'test_126.sh',
    'tests/input_path_support.py',
    'tests/test_campaign_startup125.py',
    'tests/test_capture.py',
    'tests/test_continuous_client116.py',
    'tests/test_continuous_client125.py',
    'tests/test_continuous_client126.py',
    'tests/test_initial_restart117.py',
    'tests/test_native_cycle_client094.py',
    'tests/test_native_irregular_client110.py',
    'tests/test_protocol.py',
    'tests/test_restart_yield112.py',
    'tests/test_rpc_diagnostics.py',
    'tests/test_source_geometry.py',
    'tests/test_start_admission126.py',
    'tests/test_startup_diagnostic125.py',
    'tests/test_storage_admission127.py',
    'tests/timer_support.py',
)


def host_module():
    spec=importlib.util.spec_from_file_location('test127_python39_host',HERE/'run_test127_host.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def selected_suite(driver):
    if (not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS or not CASES
            or EXPECTED_SELECTED_METHOD_COUNT != EXPECTED_RETAINED_METHOD_COUNT+EXPECTED_STORAGE_METHOD_COUNT
            or EXPECTED_SELECTED_METHOD_COUNT != sum(len(row[3]) for row in CASES)):
        raise ValueError('TEST127 actual Python3.9 method scope is pending')
    host=host_module();host.ensure_scope();host.reject_fixture_overrides()
    selected=[]
    for name,klass,_label,methods,exact in CASES:
        module=importlib.import_module(name)
        if Path(module.__file__).resolve()!=driver/(name.replace('.','/')+'.py'):
            raise ValueError('TEST127 fixture escaped pinned driver')
        selected.extend(host.method_cases(getattr(module,klass),methods,exact=exact))
    selected=host.selected_cases(selected)
    if len(selected)!=EXPECTED_SELECTED_METHOD_COUNT:
        raise ValueError('TEST127 actual Python3.9 selected count differs')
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
        raise ValueError('TEST127 source dependency escaped frozen inventory: '+repr(sorted(dependencies-set(SOURCE_PATHS))))
    before={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in SOURCE_PATHS}
    syntax=subprocess.run(['sh','-n',str(driver/'test_126.sh')],capture_output=True,text=True)
    check=subprocess.run([sys.executable,'-m','necroprobe.test126','--check'],cwd=driver,capture_output=True,text=True)
    entry_ok=syntax.returncode==0 and check.returncode==0 and check.stdout.strip()==(
        'native-device-failures-trial-v126 / 1.98.16-ngg2')
    output.mkdir(parents=True,exist_ok=True)
    import PIL
    evidence=dict(schema='test127-python39-scope-v1',driver_commit=code,
        scope='retained164 plus storage-admission15; TEST126 entry identity is unchanged',
        interpreter_version=sys.version,interpreter=platform.python_implementation(),
        interpreter_executable_sha256=hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        python_version=list(sys.version_info[:3]),pillow_version=PIL.__version__,source_sha256=before,
        shell_syntax=dict(returncode=syntax.returncode,stdout=syntax.stdout,stderr=syntax.stderr),
        entry_check=dict(returncode=check.returncode,stdout=check.stdout,stderr=check.stderr),
        not_run=['gameplay C/world suites','native checks run separately on actual Mac Swift','iPhone acceptance'],device_test='not_run')
    host.run_scope('test127-python39',selected,output,evidence,receipt_name='test127-python39-scope.json')
    after={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in before}
    evidence.update(sources_unchanged=before==after,product_pass=entry_ok and before==after)
    (output/'test127-python39-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['product_pass']:raise SystemExit('TEST127 entry/source identity must pass')


if __name__=='__main__':main()
