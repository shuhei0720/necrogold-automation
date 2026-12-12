"""TEST118 implementation capability and closed, source-bound CI selection."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
CAPABILITY = 'necrogold_native_device_fixes118_v1'


def module(name):
    spec = importlib.util.spec_from_file_location('device118_'+name, HERE/(name+'.py'))
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def rpc_source(*, declared=True):
    line = '        "'+CAPABILITY+'",\n' if declared else ''
    return ('struct RPCMethod {\n'
        '    static let capabilityTags: [String] = [\n'
        '        "necrogold_native_visible_goods_v1",\n'+line+
        '    ]\n}\n').encode()


class DeviceImplementationCapability118Tests(unittest.TestCase):
    def metadata(self, patch, rpc):
        helper = getattr(module('apply_ngg2'), 'device_fixes118_metadata', lambda *_: {})
        return helper(patch, rpc)

    def fixture(self, directory, *, declared=True, metadata=CAPABILITY, patch_declared=True):
        upstream = directory/'upstream'; driver = directory/'driver'
        destination = driver/'patches/loopctrl'; destination.mkdir(parents=True)
        rpc = rpc_source(declared=declared)
        runtime = b'''    private func response(_ run: NG2Run, includeInitialRestart: Bool = false) -> [String: JSONValue] {
        return ["api_version": .string("1.98.16-ngg2"), "report": .object(report)]
    }
    private func historical(_ snapshot: [String: JSONValue]) -> [String: JSONValue] {
        return snapshot
    }
'''
        sources = {'LoopCtrlKit/RPCMethod.swift': rpc,
            'LoopCtrlUITests/NG2Runtime.swift': runtime,
            'LoopCtrlUITests/NG2CycleWire.swift': b'// procedural metadata fixture\n'}
        patch = ('+        "'+CAPABILITY+'",\n').encode() if patch_declared else b'// old patch\n'
        manifest = dict(upstream_commit='6e25cf6a9f65bc86c372cdce94bdb151d0cf6767',
            api_version='1.98.16-ngg2', capability='necrogold_native_v1', client_capability='necrogold_native_v15',
            cycle_capability='necrogold_native_cycle_v1', cycle_profile='normal-1-1-cycle-v1',
            compiler_profile_version=3, visible_goods_capability='necrogold_native_visible_goods_v1',
            initial_restart_start_flag='initial_restart', patch_sha256=hashlib.sha256(patch).hexdigest(),
            files={}, additions={})
        if metadata is not None:
            manifest['device_fixes_capability'] = metadata
        for name, raw in sources.items():
            target = upstream/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            if name.startswith('LoopCtrlKit/'):
                manifest['files'][name] = dict(patched_sha256=hashlib.sha256(raw).hexdigest())
            else:
                manifest['additions'][name] = dict(sha256=hashlib.sha256(raw).hexdigest())
        (destination/'ngg2.patch').write_bytes(patch)
        (destination/'ngg2-manifest.json').write_text(json.dumps(manifest))
        return upstream, driver, manifest

    def test_current_patch_advertises_the_exact_118_implementation(self):
        patch = (HERE/'ngg2.patch').read_bytes()
        self.assertEqual(1, patch.count(('+        "'+CAPABILITY+'",').encode()),
            'the new trial must not silently accept TEST117 under the same API number')
        self.assertEqual({'device_fixes_capability': CAPABILITY}, self.metadata(patch, rpc_source()))

    def test_sealing_metadata_requires_the_real_array_entry_not_comments_or_duplicates(self):
        patch = ('+        "'+CAPABILITY+'",\n').encode()
        self.assertEqual({'device_fixes_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        bad = (
            (patch, rpc_source(declared=False)),
            (patch, rpc_source(declared=False)+('// "'+CAPABILITY+'"\n').encode()),
            (patch, rpc_source().replace(('        "'+CAPABILITY+'",').encode(),
                ('        // "'+CAPABILITY+'",').encode())),
            (patch+patch, rpc_source()),
            (patch, rpc_source()+rpc_source()),
        )
        for raw_patch, rpc in bad:
            with self.subTest(patch=raw_patch, rpc=rpc), self.assertRaisesRegex(ValueError, 'device_fixes118'):
                self.metadata(raw_patch, rpc)
        self.assertEqual({}, self.metadata(b'// old patch\n', rpc_source(declared=False)))

    def test_package_records_118_binding_without_changing_API_or_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary))
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertEqual(CAPABILITY, report.get('device_fixes_capability'),
                'the packaged report must bind the new client gate to its compiled RPC source')
            self.assertEqual(('1.98.16-ngg2', 'necrogold_native_v15', 3),
                (report['api_version'], report['client_capability'], report['compiler_profile_version']))

    def test_resealed_mismatched_118_metadata_patch_and_rpc_are_rejected(self):
        faults = ({'metadata': None}, {'metadata': 'wrong'}, {'declared': False}, {'patch_declared': False})
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                upstream, driver, _ = self.fixture(Path(temporary), **fault)
                with self.assertRaisesRegex(ValueError, 'device_fixes118'):
                    module('verify_package').inspect_native_sources(upstream, driver)

    def test_prior_manifests_do_not_gain_an_unrequested_118_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), declared=False, metadata=None, patch_declared=False)
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertNotIn('device_fixes_capability', report)


if __name__ == '__main__':
    unittest.main()
