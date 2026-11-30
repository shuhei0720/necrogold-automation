"""Compressed handover is optional and cannot replace the original custody capability."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CAPABILITY = 'necrogold_native_storage_handover130_v1'
FIELD = 'storage_handover130_capability'
PRIOR = 'necrogold_native_storage_handover128_v1'


def module(name):
    spec = importlib.util.spec_from_file_location('compressed130_'+name, HERE/(name+'.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def rpc_source(*, declared=True, block_comment=None):
    prior = module('test_device_ci128').rpc_source()
    line = ('        "'+CAPABILITY+'",\n').encode() if declared else b''
    if block_comment == 'entry':
        line = b'/*\n'+line+b'*/\n'
    elif block_comment == 'nested':
        line = b'/* outer /* nested */\n'+line+b'*/\n'
    raw = prior.replace(b'    ]\n', line+b'    ]\n')
    return b'/*\n'+raw+b'*/\n' if block_comment == 'array' else raw


class StorageHandoverCapability130Tests(unittest.TestCase):
    def metadata(self, patch, rpc):
        helper = getattr(module('apply_ngg2'), 'storage_handover130_metadata', lambda *_: {})
        return helper(patch, rpc)

    def fixture(self, directory, *, declared=True, metadata=CAPABILITY, patch_declared=True,
                block_comment=None, prior=True):
        upstream, driver, manifest = module('test_device_ci128').StorageHandoverCapability128Tests().fixture(directory)
        destination = driver/'patches/loopctrl'
        patch = (destination/'ngg2.patch').read_bytes()
        if patch_declared:
            patch += ('+        "'+CAPABILITY+'",\n').encode()
        rpc = rpc_source(declared=declared, block_comment=block_comment)
        if not prior:
            manifest.pop('storage_handover128_capability')
            patch = patch.replace(('+        "'+PRIOR+'",\n').encode(), b'')
            rpc = rpc.replace(('        "'+PRIOR+'",\n').encode(), b'')
        if metadata is not None:
            manifest[FIELD] = metadata
        manifest['patch_sha256'] = hashlib.sha256(patch).hexdigest()
        manifest['files']['LoopCtrlKit/RPCMethod.swift']['patched_sha256'] = hashlib.sha256(rpc).hexdigest()
        (upstream/'LoopCtrlKit/RPCMethod.swift').write_bytes(rpc)
        (destination/'ngg2.patch').write_bytes(patch)
        (destination/'ngg2-manifest.json').write_text(json.dumps(manifest))
        return upstream, driver, manifest

    def test_current_patch_adds_130_and_preserves_all_prior_claims(self):
        patch = (HERE/'ngg2.patch').read_bytes()
        old = module('test_device_ci128')
        for cap in (*[cap for _version,_field,cap in old.PRIOR_BINDINGS], PRIOR, CAPABILITY):
            self.assertEqual(1, patch.count(('+        "'+cap+'",').encode()))
        self.assertEqual({FIELD: CAPABILITY}, self.metadata(patch, rpc_source()))
        self.assertEqual({'storage_handover128_capability': PRIOR},
            module('apply_ngg2').storage_handover128_metadata(patch, rpc_source()))

    def test_sealing_requires_one_real_uncommented_130_array_entry(self):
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
            with self.subTest(patch=raw_patch, rpc=rpc), self.assertRaisesRegex(ValueError, 'storage_handover130'):
                self.metadata(raw_patch, rpc)
        self.assertEqual({FIELD: CAPABILITY}, self.metadata(patch, rpc_source()))
        self.assertEqual({}, self.metadata(b'// historical patch\n', rpc_source(declared=False)))

    def test_package_reports_independent_130_and_preserves_128_api_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary))
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertEqual(CAPABILITY, report.get(FIELD))
            self.assertEqual(PRIOR, report['storage_handover128_capability'])
            self.assertEqual(('1.98.16-ngg2', 'necrogold_native_v15', 3),
                (report['api_version'], report['client_capability'], report['compiler_profile_version']))

    def test_resealed_130_metadata_patch_or_rpc_mismatch_is_rejected(self):
        faults = ({'metadata': None}, {'metadata': 'wrong'}, {'declared': False}, {'patch_declared': False},
            {'block_comment': 'entry'}, {'block_comment': 'nested'}, {'block_comment': 'array'})
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                upstream, driver, _ = self.fixture(Path(temporary), **fault)
                error = 'device_fixes120' if 'block_comment' in fault else 'storage_handover130'
                with self.assertRaisesRegex(ValueError, error):
                    module('verify_package').inspect_native_sources(upstream, driver)

    def test_historical_128_manifest_keeps_status_recovery_without_new_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), declared=False, metadata=None, patch_declared=False)
            report = module('verify_package').inspect_native_sources(upstream, driver)
            self.assertNotIn(FIELD, report)
            self.assertEqual(PRIOR, report['storage_handover128_capability'])
            self.assertEqual({}, self.metadata((driver/'patches/loopctrl/ngg2.patch').read_bytes(),
                (upstream/'LoopCtrlKit/RPCMethod.swift').read_bytes()))

    def test_130_cannot_bypass_verified_128_prerequisite(self):
        with tempfile.TemporaryDirectory() as temporary:
            upstream, driver, _ = self.fixture(Path(temporary), prior=False)
            with self.assertRaisesRegex(ValueError, 'storage_handover130'):
                module('verify_package').inspect_native_sources(upstream, driver)


if __name__ == '__main__':
    unittest.main()
