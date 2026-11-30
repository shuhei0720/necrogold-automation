"""Actual CPython3.9: retained handover64 and frozen compressed-read cases."""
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
_spec = importlib.util.spec_from_file_location('test130_retained_handover', HERE/'run_test128_python39.py')
prior = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(prior)
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_RETAINED_METHOD_COUNT = 64
EXPECTED_NEW_METHOD_COUNT = 35
EXPECTED_SELECTED_METHOD_COUNT = 99
NEW_CASES = (
    ('tests.test_evidence_handover130', 'CompressedWire130Tests', 'compressed130-new', frozenset({
        'test_closed_fields_identity_size_lease_bounds_and_inventory_binding',
        'test_direct_empty_artifact_identity_preserves_old_zero_byte_protocol_compatibility',
        'test_identity_is_exactly_256k_and_final_compressed_tail_preserves_bytes',
        'test_inflate_rejects_truncated_concatenated_trailing_wrong_wrapper_and_overrun',
        'test_one_mebibyte_compressed_reply_is_validated_and_streamed_in_64k_parts',
    }), True),
    ('tests.test_evidence_handover130', 'CompressedRequest130Tests', 'compressed130-new', frozenset({
        'test_new_read_owned_timer_includes_crypto_with_eight_second_ceiling',
        'test_new_read_uses_authenticated_eight_second_path',
        'test_schema_records_optional_cap_without_requiring_it_for_old_status',
        'test_slash_escaped_256k_identity_fits_only_new_one_mebibyte_wire_ceiling',
        'test_wire_overflow_mac_id_and_closed_request_errors_are_not_retried',
    }), True),
    ('tests.test_evidence_handover130', 'CompressedLease130Tests', 'compressed130-new', frozenset({
        'test_forward_native_remaining_suppresses_periodic_200s_preview',
        'test_long_initial_resume_verification_uses_original_ready_anchor',
        'test_remaining_anchors_to_send_time_and_refreshes_at_nine_second_margin',
    }), True),
    ('tests.test_evidence_handover130', 'CompressedLifecycle130Tests', 'compressed130-new', frozenset({
        'test_cancel_during_bounded_inflate_keeps_original_and_removes_only_partial_volume',
        'test_changed_refresh_or_bad_remaining_never_retires_or_keeps_uncommitted_volume',
        'test_existing_level6_completed_volume_is_reused_byte_for_byte_with_new_level1_volume',
        'test_forward_transfer_past_200s_keeps_one_initial_and_one_final_preview',
        'test_missing_new_cap_stops_new_real_client_before_preview',
        'test_old_cap_durable_unknown_resolves_status_only_before_new_cap_gate',
        'test_replayed_ranges_get_one_needed_mid_transfer_same_inventory_refresh',
    }), True),
    ('tests.test_diagnose_handover130', 'DiagnosticReadOnlyTests', 'diagnostic130-retained', frozenset({
        'test_busy_lock_stops_without_rpc_or_writes',
        'test_cli_parse_errors_do_not_echo_private_arguments',
        'test_client_rejects_mutations_nonzero_offsets_and_proof_status',
        'test_duplicate_selector_key_is_rejected_before_rpc',
        'test_incomplete_or_ineligible_expired_snapshot_never_previews',
        'test_initial_authenticated_expired_snapshot_refreshes_once_then_reads_three',
        'test_initial_expiry_changed_snapshot_or_expired_read_never_refreshes_twice',
        'test_malformed_remote_chunk_is_rejected_without_data_output',
        'test_nonready_never_refreshes_or_reads_chunks',
        'test_only_three_offset_zero_reads_and_no_local_mutations',
        'test_retire_intent_and_missing_volume_block_before_network',
        'test_wrong_archive_member_cannot_be_used_as_read_authority',
    }), True),
    ('tests.test_diagnose_handover130', 'DiagnosticAuthenticatedRefreshTests', 'diagnostic130-retained', frozenset({
        'test_authenticated_expired_read_refreshes_once_and_replays_identical_request',
        'test_changed_inventory_never_replays_and_second_read_failure_never_refreshes_twice',
        'test_timeout_mac_and_malformed_error_never_authorize_preview',
    }), True),
)
CASES = prior.NEW_CASES + NEW_CASES
SOURCE_PATHS = tuple(dict.fromkeys(prior.SOURCE_PATHS + (
    '.github/workflows/test130-handover-compressed.yml',
    'patches/loopctrl/run_test130_host.py', 'patches/loopctrl/run_test130_python39.py',
    'tests/test_evidence_handover130.py', 'tests/test_diagnose_handover130.py',
    'tools/diagnose_handover130.py',
)))


def host_module():
    spec = importlib.util.spec_from_file_location('test130_python39_host', HERE/'run_test130_host.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def selected_suite(driver):
    if (not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS or not NEW_CASES
            or EXPECTED_SELECTED_METHOD_COUNT != EXPECTED_RETAINED_METHOD_COUNT+EXPECTED_NEW_METHOD_COUNT
            or EXPECTED_RETAINED_METHOD_COUNT != sum(len(row[3]) for row in prior.NEW_CASES)
            or EXPECTED_NEW_METHOD_COUNT != sum(len(row[3]) for row in NEW_CASES)):
        raise ValueError('TEST130 Python3.9 method inventory is pending')
    host = host_module(); host.ensure_scope(); host.reject_fixture_overrides()
    cases = []
    for module_name, class_name, _label, methods, exact in CASES:
        module = importlib.import_module(module_name)
        if Path(module.__file__).resolve() != driver/(module_name.replace('.','/')+'.py'):
            raise ValueError('TEST130 fixture escaped pinned driver')
        cases.extend(host.method_cases(getattr(module,class_name), methods, exact=exact))
    cases = host.selected_cases(cases)
    if len(cases) != EXPECTED_SELECTED_METHOD_COUNT:
        raise ValueError('TEST130 selected Python3.9 method count differs')
    return host, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('driver', type=Path); parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if sys.version_info[:3] != (3,9,25) or platform.python_implementation() != 'CPython' or hasattr(0,'bit_count'):
        raise SystemExit('Actual CPython3.9.25 is required')
    driver, output = args.driver.resolve(), args.output.resolve()
    sys.path[:0] = [str(driver), str(driver/'tests'), str(HERE)]
    host = host_module(); code = host.git(driver,'rev-parse','HEAD').decode().strip()
    before = {name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in SOURCE_PATHS}
    host, cases = selected_suite(driver)
    dependencies = set()
    for module in tuple(sys.modules.values()):
        path = getattr(module,'__file__',None)
        if path:
            try: relative = Path(path).resolve().relative_to(driver).as_posix()
            except ValueError: continue
            if relative.endswith('.py'): dependencies.add(relative)
    if len(SOURCE_PATHS) != len(set(SOURCE_PATHS)) or not dependencies <= set(SOURCE_PATHS):
        raise ValueError('TEST130 source dependency escaped frozen inventory: '+repr(sorted(dependencies-set(SOURCE_PATHS))))
    syntax = subprocess.run(['sh','-n',str(driver/'test_126.sh')], capture_output=True, text=True)
    managed = subprocess.run(['sh','-n',str(driver/'test_126_managed.sh')], capture_output=True, text=True)
    entry = subprocess.run([sys.executable,'-m','necroprobe.test126','--check'], cwd=driver, capture_output=True, text=True)
    handover = subprocess.run([sys.executable,'-m','necroprobe.evidence_handover','--check'], cwd=driver, capture_output=True, text=True)
    entry_ok = (syntax.returncode == managed.returncode == entry.returncode == handover.returncode == 0
        and entry.stdout.strip() == 'native-device-failures-trial-v126 / 1.98.16-ngg2'
        and handover.stdout.strip() == 'native-storage-handover-v1 / 1.98.16-ngg2')
    output.mkdir(parents=True,exist_ok=True)
    import PIL
    evidence = dict(schema='test130-python39-scope-v1',driver_commit=code,
        scope='retained handover64 plus compressed-read cases; ordinary TEST126 entry unchanged',
        python_version=list(sys.version_info[:3]),interpreter=platform.python_implementation(),
        interpreter_version=sys.version,
        interpreter_executable_sha256=hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        pillow_version=PIL.__version__,source_sha256=before,
        shell_syntax=dict(returncode=syntax.returncode,stdout=syntax.stdout,stderr=syntax.stderr),
        managed_shell_syntax=dict(returncode=managed.returncode,stdout=managed.stdout,stderr=managed.stderr),
        entry_check=dict(returncode=entry.returncode,stdout=entry.stdout,stderr=entry.stderr),
        handover_entry_check=dict(returncode=handover.returncode,stdout=handover.stdout,stderr=handover.stderr),
        device_test='not_run',not_run=['gameplay/world suites','native checks run on actual Mac separately','iPhone acceptance'])
    host.run_scope('test130-python39',cases,output,evidence,receipt_name='test130-python39-scope.json')
    after = {name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in before}
    evidence.update(sources_unchanged=before==after,product_pass=entry_ok and before==after)
    (output/'test130-python39-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['product_pass']: raise SystemExit('TEST130 entry and pinned source identity must pass')


if __name__ == '__main__': main()
