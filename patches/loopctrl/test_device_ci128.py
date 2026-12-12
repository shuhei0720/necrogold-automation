"""Storage handover adds one capability; historical bindings stay exact."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CAPABILITY = 'necrogold_native_storage_handover128_v1'
PRIOR_BINDINGS = (
    (118, 'device_fixes_capability', 'necrogold_native_device_fixes118_v1'),
    (119, 'device_fixes119_capability', 'necrogold_native_device_fixes119_v1'),
    (120, 'device_fixes120_capability', 'necrogold_native_device_fixes120_v1'),
    (121, 'device_fixes121_capability', 'necrogold_native_device_fixes121_v1'),
    (122, 'device_fixes122_capability', 'necrogold_native_device_fixes122_v1'),
    (123, 'device_fixes123_capability', 'necrogold_native_device_fixes123_v1'),
    (124, 'device_fixes124_capability', 'necrogold_native_device_fixes124_v1'),
    (125, 'device_fixes125_capability', 'necrogold_native_device_fixes125_v1'),
    (126, 'device_fixes126_capability', 'necrogold_native_device_fixes126_v1'),
    (127, 'storage_admission127_capability', 'necrogold_native_storage_admission127_v1'),
)


def module(name):
    spec = importlib.util.spec_from_file_location('storage128_'+name, HERE/(name+'.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def rpc_source(*, declared=True, block_comment=None):
    line = '        "'+CAPABILITY+'",\n' if declared else ''
    if block_comment == 'entry':
        line = '/*\n'+line+'*/\n'
    elif block_comment == 'nested':
        line = '/* outer /* nested */\n'+line+'*/\n'
    raw = ('struct RPCMethod {\n'
        '    static let capabilityTags: [String] = [\n'
        '        "necrogold_native_visible_goods_v1",\n'
        + ''.join('        "'+cap+'",\n' for _version,_field,cap in PRIOR_BINDINGS)
        + line+'    ]\n}\n').encode()
    return b'/*\n'+raw+b'*/\n' if block_comment == 'array' else raw


class StorageHandoverCapability128Tests(unittest.TestCase):
    def metadata(self, patch, rpc):
        # Before implementation, a missing new claim is an assertion Red.
        helper = getattr(module('apply_ngg2'), 'storage_handover128_metadata', lambda *_: {})
        return helper(patch, rpc)

    def fixture(self, directory, *, declared=True, metadata=CAPABILITY, patch_declared=True,
                block_comment=None):
        upstream = directory/'upstream'
        driver = directory/'driver'
        destination = driver/'patches/loopctrl'
        destination.mkdir(parents=True)
        runtime = b'''    private func response(_ run: NG2Run, includeInitialRestart: Bool = false) -> [String: JSONValue] {
        return ["api_version": .string("1.98.16-ngg2"), "report": .object(report)]
    }
    private func historical(_ snapshot: [String: JSONValue]) -> [String: JSONValue] {
        return snapshot
    }
'''
        sources = {'LoopCtrlKit/RPCMethod.swift': rpc_source(declared=declared, block_comment=block_comment),
            'LoopCtrlUITests/NG2Runtime.swift': runtime,
            'LoopCtrlUITests/NG2CycleWire.swift': b'// procedural metadata fixture\n'}
        patch = (''.join('+        "'+cap+'",\n' for _version,_field,cap in PRIOR_BINDINGS)
            + ('+        "'+CAPABILITY+'",\n' if patch_declared else '')).encode()
        manifest = dict(upstream_commit='6e25cf6a9f65bc86c372cdce94bdb151d0cf6767',
            api_version='1.98.16-ngg2', capability='necrogold_native_v1', client_capability='necrogold_native_v15',
            cycle_capability='necrogold_native_cycle_v1', cycle_profile='normal-1-1-cycle-v1',
            compiler_profile_version=3, visible_goods_capability='necrogold_native_visible_goods_v1',
            initial_restart_start_flag='initial_restart',
            patch_sha256=hashlib.sha256(patch).hexdigest(), files={}, additions={})
        manifest.update({field:cap for _version,field,cap in PRIOR_BINDINGS})
        if metadata is not None:
            manifest['storage_handover128_capability'] = metadata
        for name, raw in sources.items():
            target = upstream/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            if name.startswith('LoopCtrlKit/'):
                manifest['files'][name] = dict(patched_sha256=hashlib.sha256(raw).hexdigest())
            else:
                manifest['additions'][name] = dict(sha256=hashlib.sha256(raw).hexdigest())
        (destination/'ngg2.patch').write_bytes(patch)
        (destination/'ngg2-manifest.json').write_text(json.dumps(manifest))
        return upstream, driver, manifest

    def test_current_patch_adds_128_without_replacing_historical_118_through_127(self):
        patch = (HERE/'ngg2.patch').read_bytes()
        for cap in (*[cap for _version,_field,cap in PRIOR_BINDINGS], CAPABILITY):
            self.assertEqual(1, patch.count(('+        "'+cap+'",').encode()))
        self.assertEqual({'storage_handover128_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        for version,field,cap in PRIOR_BINDINGS:
            self.assertEqual({field:cap},
                getattr(module('apply_ngg2'), 'storage_admission127_metadata' if version == 127 else 'device_fixes'+str(version)+'_metadata')(patch, rpc_source()))

    def test_sealing_requires_one_real_uncommented_128_array_entry(self):
        patch = ('+        "'+CAPABILITY+'",\n').encode()
        bad = (
            (patch, rpc_source(declared=False)),
            (patch, rpc_source(declared=False)+('// "'+CAPABILITY+'"\n').encode()),
            (patch, rpc_source().replace(('        "'+CAPABILITY+'",').encode(),
                ('        // "'+CAPABILITY+'",').encode())),
            (patch+patch, rpc_source()),
            (patch, rpc_source()+rpc_source()),
            (patch, rpc_source(block_comment='entry')),
            (patch, rpc_source(block_comment='nested')),
            (patch, rpc_source(block_comment='array')),
        )
        for raw_patch, rpc in bad:
            with self.subTest(patch=raw_patch, rpc=rpc), self.assertRaisesRegex(ValueError, 'storage_handover128'):
                self.metadata(raw_patch, rpc)
        self.assertEqual({'storage_handover128_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        self.assertEqual({}, self.metadata(b'// old patch\n', rpc_source(declared=False)))

    def test_package_has_separate_128_field_and_unchanged_prior_api_and_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary))
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertEqual(CAPABILITY, report.get('storage_handover128_capability'))
            for _version,field,cap in PRIOR_BINDINGS:
                self.assertEqual(cap, report[field])
            self.assertEqual(('1.98.16-ngg2', 'necrogold_native_v15', 3),
                (report['api_version'], report['client_capability'], report['compiler_profile_version']))

    def test_resealed_mismatched_128_metadata_patch_or_rpc_is_rejected(self):
        faults = ({'metadata': None}, {'metadata': 'wrong'}, {'declared': False}, {'patch_declared': False},
            {'block_comment': 'entry'}, {'block_comment': 'nested'}, {'block_comment': 'array'})
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                upstream, driver, _ = self.fixture(Path(temporary), **fault)
                # The retained120 prerequisite rejects block delimiters first.
                error = 'device_fixes120' if 'block_comment' in fault else 'storage_handover128'
                with self.assertRaisesRegex(ValueError, error):
                    module('verify_package').inspect_native_sources(upstream, driver)

    def test_historical_127_manifest_gets_no_unrequested_128_field(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), declared=False, metadata=None, patch_declared=False)
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertNotIn('storage_handover128_capability', report)
            for _version,field,cap in PRIOR_BINDINGS:
                self.assertEqual(cap, report[field])

    def test_128_cannot_bypass_the_existing_127_package_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, manifest = self.fixture(Path(temporary))
            del manifest['storage_admission127_capability']
            (driver/'patches/loopctrl/ngg2-manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'storage_admission127'):
                module('verify_package').inspect_native_sources(upstream, driver)


# These selectors inspect source/construct unittest objects; no native work runs.
import re
from unittest.mock import patch


def host_runner():
    return module('run_test128_host' if (HERE/'run_test128_host.py').exists() else 'run_test126_host')


def python39_runner():
    return module('run_test128_python39' if (HERE/'run_test128_python39.py').exists() else 'run_test126_python39')


def job_source(source, name):
    match = re.search(r'^  '+re.escape(name)+r':\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)', source, re.M | re.S)
    return match.group(1) if match else ''


class StorageHandoverSelection128Tests(unittest.TestCase):
    def inventory(self):
        host = host_runner()
        expected = {'LoopCtrlKit/RPCMethod.swift', 'LoopCtrlUITests/ActionHandler.swift', 'LoopCtrlUITests/NG2Runtime.swift',
            'LoopCtrlUITests/NG2CycleSpool.swift', 'LoopCtrlUITests/NG2CycleExport.swift'}
        names = sorted(expected) + ['retained-'+str(n) for n in range(32)]
        before = {name: 'before-'+name for name in names}
        current = dict(before)
        for name in expected:
            current[name] = 'after-'+name
        return host, expected, before, current

    def test_native_inventory_accepts_exactly_actionhandler_runtime_spool_exporter_rpc_among37(self):
        host, expected, before, current = self.inventory()
        self.assertEqual(expected, set(host.EXPECTED_NATIVE_CHANGES))
        changed, added = host.native_inventory(before, current)
        self.assertEqual(expected, changed)
        self.assertEqual(set(), added)

    def test_native_inventory_rejects_missing_added_or_unrelated_sources(self):
        host, _expected, before, current = self.inventory()
        mutations = (dict(current, extra='new'), {k:v for k,v in current.items() if k != 'retained-0'},
            dict(current, **{'retained-0': 'unrelated'}), dict(before))
        for mutated in mutations:
            with self.subTest(native_sources=len(mutated)), self.assertRaises(ValueError):
                host.native_inventory(before, mutated)

    def test_pending_author_scope_fails_closed(self):
        host = host_runner()
        for fields in ({'SCOPE_FINALIZED': False}, {'PENDING_SCOPE_ITEMS': ('unfrozen',)},
                {'EXPECTED_SELECTED_METHOD_COUNT': 0}):
            with self.subTest(fields=fields), patch.multiple(host, **fields), self.assertRaises(ValueError):
                host.ensure_scope()

    def test_python39_selects_exact_retained179_and_frozen_handover_cases(self):
        client = python39_runner()
        self.assertEqual(179, getattr(client, 'EXPECTED_RETAINED_METHOD_COUNT', 0))
        self.assertGreater(getattr(client, 'EXPECTED_HANDOVER_METHOD_COUNT', 0), 0)
        self.assertEqual(client.EXPECTED_RETAINED_METHOD_COUNT+client.EXPECTED_HANDOVER_METHOD_COUNT, client.EXPECTED_SELECTED_METHOD_COUNT)
        self.assertTrue(client.SCOPE_FINALIZED)
        self.assertEqual((), client.PENDING_SCOPE_ITEMS)
        self.assertIn('necroprobe/evidence_handover.py', client.SOURCE_PATHS)
        self.assertIn('tests/test_evidence_handover128.py', client.SOURCE_PATHS)

    def test_128_receipts_cannot_overwrite_127_or_each_other(self):
        host = host_runner()
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            sentinel = b'{"source_bound_host_receipt":true}\n'
            (output/'test128-host-scope.json').write_bytes(sentinel)
            for name in ('test127-host-scope.json', 'test127-python39-scope.json', '../test128-host-scope.json',
                    '/tmp/test128-host-scope.json', '', None, 0):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    host.run_scope('bad', [], output, {}, receipt_name=name)
            try:
                host.run_scope('client', [unittest.FunctionTestCase(lambda: None)], output, {},
                    receipt_name='test128-python39-scope.json')
            except ValueError as error:
                self.fail('the new128 receipt must be admitted independently: '+str(error))
            self.assertEqual(sentinel, (output/'test128-host-scope.json').read_bytes())
            self.assertEqual(1, json.loads((output/'test128-python39-scope.json').read_bytes())['client']['tests_run'])

    def test_workflow_red_has_no_build_and_green_has_standard_profile_and_number(self):
        path = HERE.parents[1]/'.github/workflows/test128-storage-handover.yml'
        source = (path if path.exists() else path.with_name('test126-startup-memory.yml')).read_text()
        self.assertIn('  push:\n    branches: [work/test128-storage-lifecycle]\n    paths:\n', source)
        self.assertNotIn("      - 'docs/", source)
        self.assertIn('  workflow_dispatch:', source)
        self.assertIn('options: [red, green]', source)
        self.assertEqual(1, source.count('runs-on: ubuntu-latest'))
        self.assertEqual(2, source.count('runs-on: macos-26'))
        self.assertIn('contents: read', source)
        self.assertNotIn('contents: write', source)
        red = job_source(source, 'test128-red')
        build = job_source(source, 'test128-build')
        self.assertIn("inputs.lane == 'red'", red)
        self.assertNotIn("github.event_name == 'push'", red)
        self.assertNotIn('make ipa', red)
        self.assertNotIn('package-release.sh', red)
        self.assertEqual('', job_source(source, 'test128-native-check'))
        self.assertIn("github.event_name == 'push' || inputs.lane == 'green'", build)
        self.assertIn('app_build_number=$((3000 + GITHUB_RUN_NUMBER))', build)
        self.assertIn('CURRENT_PROJECT_VERSION=$APP_BUILD_NUMBER', build)
        self.assertIn('check_perception_build.py --project --profile-version 3 upstream', build)
        self.assertIn('check_perception_build.py --compile-profile --profile-version 3 upstream', build)
        self.assertIn('verify_package.py upstream driver upstream/release/LoopCtrl.ipa', build)
        self.assertIn('--include-legacy --retired-bridge', build)
        self.assertLess(build.index('check_legacy_dispatch128.py'), build.index('make ipa'))
        self.assertIn('include-hidden-files: true', build)
        self.assertIn('test128-handover-spool/runtime-retired-bridge.json', build)
        self.assertIn('diagnostic15: Spool bridge unavailable', build)
        self.assertIn("if len(rows) != 9", build)
        self.assertNotIn('check_ngg2.py', source)
        self.assertNotIn('check_runtime', source)


class LegacyStorageCoupling128Tests(unittest.TestCase):
    def sources(self):
        import subprocess
        baseline = subprocess.check_output(['git', 'show',
            '2c6830aaf5c4d825784c7a96b14454681e84b6bf:patches/loopctrl/ngg2.patch'], cwd=HERE)
        return (HERE/'ngg2.patch').read_bytes(), (HERE/'ngg2/NG2Runtime.swift').read_bytes(), baseline

    def test_protected_timeout_and_timer_are_bound_to_actual_work_return(self):
        host = module('source_checks')
        inspect = getattr(host, 'legacy_storage_coupling', lambda *_: {})
        self.assertEqual({'timeout_work_registered_before_dispatch': True,
            'existing_body_preserved': True, 'maintenance_only_timer_guard': True,
            'retained_read_only_exceptions': ['logs','recent_logs','is_locked']}, inspect(*self.sources()))

    def test_missing_registration_timer_guard_or_extra_protected_work_is_rejected(self):
        host = module('source_checks')
        current, runtime, baseline = self.sources()
        mutations = (
            current.replace(b'method == "is_locked"', b'method == "tap"'),
            current.replace(b'NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork)', b'true'),
            current.replace(b'NG2Runtime.shared.storageMaintenanceBlocksLegacy', b'false'),
            current.replace(b'+        let nativeStorageWork = DispatchWorkItem {',
                b'+        let nativeStorageWork = DispatchWorkItem {\n+            work()'),
        )
        for mutated in mutations:
            with self.subTest(kind='protected coupling'), self.assertRaises(ValueError):
                host.legacy_storage_coupling(mutated, runtime, baseline)


if __name__ == '__main__':
    unittest.main()
