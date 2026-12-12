"""TEST120 capability is additional to the unchanged TEST119 package gate."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CAPABILITY = 'necrogold_native_device_fixes120_v1'
PREVIOUS_CAPABILITY = 'necrogold_native_device_fixes119_v1'
HISTORICAL_CAPABILITY = 'necrogold_native_device_fixes118_v1'


def module(name):
    spec = importlib.util.spec_from_file_location('device120_'+name, HERE/(name+'.py'))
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
        '        "'+HISTORICAL_CAPABILITY+'",\n'
        '        "'+PREVIOUS_CAPABILITY+'",\n'+line+
        '    ]\n}\n').encode()
    return b'/*\n'+raw+b'*/\n' if block_comment == 'array' else raw


class DeviceImplementationCapability120Tests(unittest.TestCase):
    def metadata(self, patch, rpc):
        # The unchanged 119 helper is deliberately runnable before 120 exists:
        # its absent 120 claim produces an assertion failure, not ImportError.
        helper = getattr(module('apply_ngg2'), 'device_fixes120_metadata', lambda *_: {})
        return helper(patch, rpc)

    def fixture(self, directory, *, declared=True, metadata=CAPABILITY, patch_declared=True,
                block_comment=None):
        upstream = directory/'upstream'
        driver = directory/'driver'
        destination = driver/'patches/loopctrl'
        destination.mkdir(parents=True)
        rpc = rpc_source(declared=declared, block_comment=block_comment)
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
        patch = ('+        "'+HISTORICAL_CAPABILITY+'",\n'
            '+        "'+PREVIOUS_CAPABILITY+'",\n'
            + ('+        "'+CAPABILITY+'",\n' if patch_declared else '')).encode()
        manifest = dict(upstream_commit='6e25cf6a9f65bc86c372cdce94bdb151d0cf6767',
            api_version='1.98.16-ngg2', capability='necrogold_native_v1', client_capability='necrogold_native_v15',
            cycle_capability='necrogold_native_cycle_v1', cycle_profile='normal-1-1-cycle-v1',
            compiler_profile_version=3, visible_goods_capability='necrogold_native_visible_goods_v1',
            initial_restart_start_flag='initial_restart', device_fixes_capability=HISTORICAL_CAPABILITY,
            device_fixes119_capability=PREVIOUS_CAPABILITY,
            patch_sha256=hashlib.sha256(patch).hexdigest(), files={}, additions={})
        if metadata is not None:
            manifest['device_fixes120_capability'] = metadata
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

    def test_current_patch_adds_120_without_replacing_119(self):
        patch = (HERE/'ngg2.patch').read_bytes()
        for capability in (HISTORICAL_CAPABILITY, PREVIOUS_CAPABILITY, CAPABILITY):
            self.assertEqual(1, patch.count(('+        "'+capability+'",').encode()))
        self.assertEqual({'device_fixes120_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
        self.assertEqual({'device_fixes_capability': HISTORICAL_CAPABILITY},
            module('apply_ngg2').device_fixes118_metadata(patch, rpc_source()))
        self.assertEqual({'device_fixes119_capability': PREVIOUS_CAPABILITY},
            module('apply_ngg2').device_fixes119_metadata(patch, rpc_source()))

    def test_sealing_requires_one_real_120_array_entry(self):
        patch = ('+        "'+CAPABILITY+'",\n').encode()
        self.assertEqual({'device_fixes120_capability': CAPABILITY}, self.metadata(patch, rpc_source()))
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
            with self.subTest(patch=raw_patch, rpc=rpc), self.assertRaisesRegex(ValueError, 'device_fixes120'):
                self.metadata(raw_patch, rpc)
        self.assertEqual({}, self.metadata(b'// old patch\n', rpc_source(declared=False)))

    def test_package_has_separate_120_field_and_unchanged_119_API_and_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary))
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertEqual(CAPABILITY, report.get('device_fixes120_capability'))
            self.assertEqual(HISTORICAL_CAPABILITY, report['device_fixes_capability'])
            self.assertEqual(PREVIOUS_CAPABILITY, report['device_fixes119_capability'])
            self.assertEqual(('1.98.16-ngg2', 'necrogold_native_v15', 3),
                (report['api_version'], report['client_capability'], report['compiler_profile_version']))

    def test_resealed_mismatched_120_metadata_patch_or_rpc_is_rejected(self):
        faults = ({'metadata': None}, {'metadata': 'wrong'}, {'declared': False}, {'patch_declared': False},
            {'block_comment': 'entry'}, {'block_comment': 'nested'}, {'block_comment': 'array'})
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                upstream, driver, _ = self.fixture(Path(temporary), **fault)
                with self.assertRaisesRegex(ValueError, 'device_fixes120'):
                    module('verify_package').inspect_native_sources(upstream, driver)

    def test_historical_119_manifest_gets_no_unrequested_120_field(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), declared=False, metadata=None, patch_declared=False)
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertNotIn('device_fixes120_capability', report)
            self.assertEqual(HISTORICAL_CAPABILITY, report['device_fixes_capability'])
            self.assertEqual(PREVIOUS_CAPABILITY, report['device_fixes119_capability'])

    def test_120_cannot_bypass_the_existing_119_package_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, manifest = self.fixture(Path(temporary))
            del manifest['device_fixes119_capability']
            (driver/'patches/loopctrl/ngg2-manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'device_fixes119'):
                module('verify_package').inspect_native_sources(upstream, driver)


if __name__ == '__main__':
    unittest.main()


# Selector checks only construct procedural unittest objects. They do not run
# a native matcher, compile C, or claim an iPhone/gameplay result.
from unittest.mock import patch


if __name__ == '__main__':
    unittest.main()
