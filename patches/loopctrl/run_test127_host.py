"""TEST127 storage-admission diagnostics: source-bound narrow host checks."""
import argparse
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
_spec = importlib.util.spec_from_file_location('test127_source_utils', HERE/'run_test116_host.py')
shared = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(shared)
sha, git, pinned_bytes = shared.sha, shared.git, shared.pinned_bytes
selected_cases, method_cases, manifest_sources = shared.selected_cases, shared.method_cases, shared.manifest_sources
_prior_spec = importlib.util.spec_from_file_location('test127_historical_scope', HERE/'run_test126_host.py')
prior = importlib.util.module_from_spec(_prior_spec); _prior_spec.loader.exec_module(prior)
NATIVE_BASELINE = '75d328237c3ed8a5bbb72cc22e43f69f930d4dd9'
REPOSITORY_BASELINE = '7757502659c1b33bff7c7ca8155133205b9b2c23'
SCOPE_FINALIZED = True
PENDING_SCOPE_ITEMS = ()
EXPECTED_NATIVE_CHANGES = frozenset({'LoopCtrlKit/RPCMethod.swift',
    'LoopCtrlUITests/NG2Runtime.swift', 'LoopCtrlUITests/NG2CycleSpool.swift'})
EXPECTED_NATIVE_ADDITIONS = frozenset()
EXPECTED_REPOSITORY_CHANGES = frozenset({
    'necroprobe/campaign116.py', 'necroprobe/rpc_diagnostics.py', 'necroprobe/test116.py',
    'patches/loopctrl/apply_ngg2.py', 'patches/loopctrl/verify_package.py',
    'patches/loopctrl/ngg2-manifest.json', 'patches/loopctrl/ngg2.patch',
    'patches/loopctrl/ngg2/NG2CycleSpool.swift', 'patches/loopctrl/ngg2/NG2Runtime.swift',
})
NEW_PATHS = frozenset({
    '.github/workflows/test127-storage-admission.yml',
    'necroprobe/storage_admission127.py', 'tests/test_storage_admission127.py',
    'patches/loopctrl/run_test127_host.py', 'patches/loopctrl/run_test127_python39.py',
    'patches/loopctrl/test_device_ci127.py', 'patches/loopctrl/check_storage_admission127.py',
    'patches/loopctrl/ngg2_storage_admission127_tests.swift',
})
CAPABILITY_METHODS = frozenset({
    'test_current_patch_adds_127_without_replacing_historical_118_through_126',
    'test_sealing_requires_one_real_uncommented_127_array_entry',
    'test_package_has_separate_127_field_and_unchanged_prior_api_and_profile',
    'test_resealed_mismatched_127_metadata_patch_or_rpc_is_rejected',
    'test_historical_126_manifest_gets_no_unrequested_127_field',
    'test_127_cannot_bypass_the_existing_126_package_binding',
})
SELECTOR_METHODS = frozenset({
    'test_native_inventory_accepts_exactly_runtime_spool_rpc_among37',
    'test_native_inventory_rejects_missing_added_or_unrelated_sources',
    'test_pending_author_scope_fails_closed',
    'test_python39_selects_exact_retained164_and_new15',
    'test_127_receipts_cannot_overwrite_126_or_each_other',
    'test_workflow_red_has_no_build_and_green_has_standard_profile_and_number',
})
EXPECTED_SELECTED_METHOD_COUNT = 12
STORAGE_CASES = ('namespace_count', 'namespace_collision', 'space_insufficient', 'support_missing',
    'namespace_invalid', 'paused_refusal', 'legacy_refusal', 'missing_namespace_allowed')
SPOOL_CASES = prior.SPOOL_CASES
NATIVE_INPUT_PATHS = ('patches/loopctrl/ngg2/NG2CycleSpool.swift',
    'patches/loopctrl/ngg2/NG2Runtime.swift',
    'patches/loopctrl/check_storage_admission127.py',
    'patches/loopctrl/ngg2_storage_admission127_tests.swift',
    'patches/loopctrl/check_cycle_spool126.py',
    'patches/loopctrl/ngg2_cycle_spool126_tests.swift',
    'patches/loopctrl/ngg2_cycle_spool116_tests.swift',
    'patches/loopctrl/ngg2_runtime_fakes.swift', 'patches/loopctrl/check_runtime_cycle094.py')
PRODUCT_PATHS = ('necroprobe/campaign116.py', 'necroprobe/rpc_diagnostics.py',
    'necroprobe/test116.py', 'necroprobe/test126.py',
    'necroprobe/start_admission126.py', 'necroprobe/storage_admission127.py',
    'necroprobe/native_cycle.py', 'necroprobe/protocol.py', 'test_126.sh')
PRESERVED_PATHS = tuple(name for name in prior.PRESERVED_PATHS
    if name != 'patches/loopctrl/ngg2/NG2Runtime.swift') + (
    '.github/workflows/test126-startup-memory.yml', 'necroprobe/test126.py', 'test_126.sh',
    'necroprobe/start_admission126.py', 'tests/test_start_admission126.py')
EXPECTED_API = dict(prior.EXPECTED_API,
    storage_admission127_capability='necrogold_native_storage_admission127_v1')
REPORTED_API_FIELDS = prior.REPORTED_API_FIELDS + ('storage_admission127_capability',)


def reject_fixture_overrides():
    if any(name == 'BASELINE_NAV' or name.startswith(('NECRO_TEST', 'NECRO_NAV', 'NG2_TEST'))
            or re.match(r'^NECRO[0-9]+_', name) for name in os.environ):
        raise ValueError('TEST127 fixture overrides are forbidden')


def ensure_scope():
    if not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS:
        raise ValueError('TEST127 author inventories are pending; no tests may execute')
    if EXPECTED_SELECTED_METHOD_COUNT != len(CAPABILITY_METHODS)+len(SELECTOR_METHODS) or not all((
            EXPECTED_NATIVE_CHANGES, EXPECTED_REPOSITORY_CHANGES, NEW_PATHS, STORAGE_CASES, SPOOL_CASES)):
        raise ValueError('TEST127 source/method inventory is incomplete')


def native_inventory(old, current):
    changed = {name for name in set(old)&set(current) if old[name] != current[name]}
    added = set(current)-set(old)
    if (len(old) != 37 or len(current) != 37 or set(old) != set(current)
            or changed != set(EXPECTED_NATIVE_CHANGES) or added):
        raise ValueError('TEST127 requires exactly three changed and 34 retained native sources')
    return changed, added


def source_identity(driver, sealed, upstream):
    ensure_scope(); reject_fixture_overrides()
    code = git(driver, 'rev-parse', 'HEAD').decode().strip()
    if os.environ.get('GITHUB_SHA', code) != code:
        raise ValueError('TEST127 checkout differs from requested CODE')
    path = 'patches/loopctrl/ngg2-manifest.json'
    raw = pinned_bytes(driver, path, code); manifest = json.loads(raw)
    old = manifest_sources(json.loads(git(driver, 'show', NATIVE_BASELINE+':'+path)))
    current = sealed['native_source_sha256']; changed, added = native_inventory(old, current)
    if (manifest_sources(manifest) != current
            or any(manifest.get(key) != value for key, value in EXPECTED_API.items())
            or any(sealed.get(key) != EXPECTED_API[key] for key in REPORTED_API_FIELDS)):
        raise ValueError('TEST127 installed source/API16/profile3/capability identity differs')
    pinned_bytes(driver, 'patches/loopctrl/apply_ngg2.py', code)
    spec = importlib.util.spec_from_file_location('test127_addition_roots', driver/'patches/loopctrl/apply_ngg2.py')
    applier = importlib.util.module_from_spec(spec); spec.loader.exec_module(applier)
    compile_binding = {}
    for name, row in manifest['additions'].items():
        source = applier.addition_source(driver/'patches/loopctrl/ngg2', name, row)
        logical = source.relative_to(driver).as_posix(); digest = sha(pinned_bytes(driver, logical, code))
        if digest != current[name] or sha((upstream/name).read_bytes()) != digest:
            raise ValueError('TEST127 compile addition differs from sealed source: '+logical)
        compile_binding[logical] = dict(native_path=name, driver_sha256=digest, sealed_sha256=digest)
    baseline = {p.decode() for p in git(driver, 'ls-tree', '-r', '--name-only', '-z', REPOSITORY_BASELINE).split(b'\0') if p}
    differences = {p.decode() for p in git(driver, 'diff', '--no-renames', '--name-only', '-z', REPOSITORY_BASELINE, code, '--').split(b'\0') if p}
    existing = {p for p in differences&baseline if not p.startswith('docs/')}
    new = {p for p in differences-baseline if not p.startswith('docs/')}
    if existing != set(EXPECTED_REPOSITORY_CHANGES) or new != set(NEW_PATHS):
        raise ValueError('TEST127 exact changed/new repository paths differ')
    if git(driver, 'diff', '--no-ext-diff', '--name-only', code, '--').strip():
        raise ValueError('TEST127 working source differs from pinned CODE')
    unknown = {p.decode() for p in git(driver, 'ls-files', '--others', '--exclude-standard', '-z').split(b'\0') if p}
    if any(not p.startswith('docs/') for p in unknown):
        raise ValueError('TEST127 unpinned working source exists')
    ring_path = 'necroprobe/ring_native_manifest.json'; ring_raw = pinned_bytes(driver, ring_path, code)
    if ring_raw != git(driver, 'show', REPOSITORY_BASELINE+':'+ring_path):
        raise ValueError('TEST127 canonical Ring manifest changed')
    ring = json.loads(ring_raw); r12 = sorted(p for p in baseline if p.startswith('legacy/r12/'))
    if len(ring['sources']) != 15 or len(r12) != 40:
        raise ValueError('TEST127 canonical Ring15/R1240 inventory differs')
    selectors = sorted(p for p in baseline if p.startswith('patches/loopctrl/')
        and ((p.startswith('patches/loopctrl/run_test') and p.endswith(('_host.py', '_python39.py')))
             or p.startswith('patches/loopctrl/test_device_ci')))
    preserved = {}
    for name in dict.fromkeys((*ring['sources'], *r12, *PRESERVED_PATHS, *selectors)):
        data = pinned_bytes(driver, name, code)
        if data != git(driver, 'show', REPOSITORY_BASELINE+':'+name):
            raise ValueError('TEST127 preserved source changed: '+name)
        preserved[name] = sha(data)
    fixtures = set(NATIVE_INPUT_PATHS) | {p for p in NEW_PATHS if p.endswith(('.py', '.swift', '.yml'))}
    return dict(schema='test127-production-source-binding-v1', driver_commit=code,
        native_baseline=NATIVE_BASELINE, repository_baseline=REPOSITORY_BASELINE,
        native_manifest_sha256=sha(raw), changed_native_sources=sorted(changed), native_added=sorted(added),
        preserved_native_source_sha256={n:v for n,v in current.items() if n not in changed},
        fixture_source_sha256={p:sha(pinned_bytes(driver,p,code)) for p in sorted(fixtures)},
        product_sha256={p:sha(pinned_bytes(driver,p,code)) for p in PRODUCT_PATHS},
        fixture_compile_source_binding=compile_binding, preserved_source_sha256=preserved,
        changed_repository_paths=sorted(existing), new_repository_paths=sorted(new),
        mac_case_groups=[dict(checker='check_storage_admission127.py',cases=list(STORAGE_CASES)),
            dict(checker='check_cycle_spool126.py',cases=list(SPOOL_CASES))],
        historical_runtime_replayed=False, historical_spool_reuse=False,
        scope='storage refusal diagnostics only; prior gameplay C sources remain byte-identical',
        limitation='Software checks do not establish actual phone quota cause, startup or gameplay success.')


def run_scope(name, cases, output, evidence, *, receipt_name='test127-host-scope.json'):
    if type(receipt_name) is not str or receipt_name not in ('test127-host-scope.json','test127-python39-scope.json'):
        raise ValueError('TEST127 scope receipt name is not permitted')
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
    evidence=dict(schema='test127-host-scope-v1',scope='storage-admission capability/package source boundary',
        source_identity=sealed,production_source_binding=binding,device_test='not_run',
        not_run=['gameplay C suites','full Runtime/fault/world collections','iPhone acceptance'])
    (output/'test127-source-identity.json').write_text(json.dumps(binding,indent=2)+'\n')
    if args.source_only:return
    module=importlib.import_module('test_device_ci127')
    run_scope('test127-capability',method_cases(module.StorageAdmissionCapability127Tests,CAPABILITY_METHODS,exact=True),output,evidence)
    run_scope('test127-selector',method_cases(module.StorageAdmissionSelection127Tests,SELECTOR_METHODS,exact=True),output,evidence)
    if verifier.inspect_native_sources(upstream,driver)!=sealed or source_identity(driver,sealed,upstream)!=binding:
        raise ValueError('TEST127 tests changed sealed source')
    evidence['sealed_sources_unchanged_after_tests']=True
    (output/'test127-host-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('PASS TEST127 source-bound storage diagnostic checks; device acceptance is separate')


if __name__ == '__main__':main()
