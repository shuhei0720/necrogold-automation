"""Optional storage diagnostics add one capability; historical bindings stay exact."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CAPABILITY = 'necrogold_native_storage_admission127_v1'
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
)


def module(name):
    spec = importlib.util.spec_from_file_location('storage127_'+name, HERE/(name+'.py'))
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


class StorageAdmissionCapability127Tests(unittest.TestCase):
    def metadata(self, patch, rpc):
        # Before implementation, a missing new claim is an assertion Red.
        helper = getattr(module('apply_ngg2'), 'storage_admission127_metadata', lambda *_: {})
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
            manifest['storage_admission127_capability'] = metadata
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

    def test_current_patch_adds_127_without_replacing_historical_118_through_126(self):
        patch = (HERE/'ngg2.patch').read_bytes()
        for cap in (*[cap for _version,_field,cap in PRIOR_BINDINGS], CAPABILITY):
            self.assertEqual(1, patch.count(('+        "'+cap+'",').encode()))
        self.assertEqual({'storage_admission127_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        for version,field,cap in PRIOR_BINDINGS:
            self.assertEqual({field:cap},
                getattr(module('apply_ngg2'), 'device_fixes'+str(version)+'_metadata')(patch, rpc_source()))

    def test_sealing_requires_one_real_uncommented_127_array_entry(self):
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
            with self.subTest(patch=raw_patch, rpc=rpc), self.assertRaisesRegex(ValueError, 'storage_admission127'):
                self.metadata(raw_patch, rpc)
        self.assertEqual({'storage_admission127_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        self.assertEqual({}, self.metadata(b'// old patch\n', rpc_source(declared=False)))

    def test_package_has_separate_127_field_and_unchanged_prior_api_and_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary))
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertEqual(CAPABILITY, report.get('storage_admission127_capability'))
            for _version,field,cap in PRIOR_BINDINGS:
                self.assertEqual(cap, report[field])
            self.assertEqual(('1.98.16-ngg2', 'necrogold_native_v15', 3),
                (report['api_version'], report['client_capability'], report['compiler_profile_version']))

    def test_resealed_mismatched_127_metadata_patch_or_rpc_is_rejected(self):
        faults = ({'metadata': None}, {'metadata': 'wrong'}, {'declared': False}, {'patch_declared': False},
            {'block_comment': 'entry'}, {'block_comment': 'nested'}, {'block_comment': 'array'})
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                upstream, driver, _ = self.fixture(Path(temporary), **fault)
                # The retained120 prerequisite rejects block delimiters first.
                error = 'device_fixes120' if 'block_comment' in fault else 'storage_admission127'
                with self.assertRaisesRegex(ValueError, error):
                    module('verify_package').inspect_native_sources(upstream, driver)

    def test_historical_126_manifest_gets_no_unrequested_127_field(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), declared=False, metadata=None, patch_declared=False)
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertNotIn('storage_admission127_capability', report)
            for _version,field,cap in PRIOR_BINDINGS:
                self.assertEqual(cap, report[field])

    def test_127_cannot_bypass_the_existing_126_package_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, manifest = self.fixture(Path(temporary))
            del manifest['device_fixes126_capability']
            (driver/'patches/loopctrl/ngg2-manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'device_fixes126'):
                module('verify_package').inspect_native_sources(upstream, driver)


# These selectors inspect source/construct unittest objects; no native work runs.
from unittest.mock import patch


if __name__ == '__main__':
    unittest.main()
