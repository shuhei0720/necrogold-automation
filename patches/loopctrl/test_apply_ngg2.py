"""NG-G2の既存ソース・追加ソースを一緒に検証し、失敗では変更しない。"""
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ngg2_applier', HERE / 'apply_ngg2.py')
applier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(applier)
verify_spec = importlib.util.spec_from_file_location('ngg2_verify', HERE / 'verify_package.py')
verifier = importlib.util.module_from_spec(verify_spec)
verify_spec.loader.exec_module(verifier)




def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


class OwnNoticeTests(unittest.TestCase):
    def test_the_notice_that_the_service_runs_never_lies_over_the_game(self):
        added = [line[1:].strip() for line in (HERE / 'ngg2.patch').read_text().splitlines() if line.startswith('+')]
        self.assertIn('identifier: Self.serverReadyNotifID, silent: true)', added)
        self.assertIn('completionHandler(notification.request.content.sound == nil ? [.list] : [.banner, .sound])', added)


class NGG2ApplyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'upstream'
        self.root.mkdir()
        self.assets = Path(self.temp.name) / 'assets'
        self.assets.mkdir()
        self.name = 'LoopCtrlUITests/ActionHandler.swift'
        self.added = 'LoopCtrlUITests/NG2Runtime.swift'
        self.old = b'let version = "ngg1"\n'
        self.new = b'let version = "ngg2"\n'
        self.rpc = 'LoopCtrlKit/RPCMethod.swift'
        self.old_rpc = b'struct RPCMethod {\n    static let serverVersion = "1.98.14-ngg1"\n}\n'
        self.new_rpc = self.old_rpc.replace(b'1.98.14-ngg1', b'1.98.16-ngg2')
        for name, raw in ((self.name, self.old), (self.rpc, self.old_rpc)):
            target = self.root / name
            target.parent.mkdir()
            target.write_bytes(raw)
        (self.root / 'untouched.txt').write_text('preserve\n')
        self.extra = b'''// native fixture
    private func response(_ run: NG2Run) -> [String: JSONValue] {
        return ["api_version": .string("1.98.16-ngg2"), "report": .object(report)]
    }
    private func historical(_ snapshot: [String: JSONValue]) -> [String: JSONValue] {
        return snapshot
    }
'''
        (self.assets / 'NG2Runtime.swift').write_bytes(self.extra)
        self.patch_path = Path(self.temp.name) / 'ngg2.patch'
        self.patch_path.write_text(''.join(line for name, old, new in (
            (self.name, self.old, self.new), (self.rpc, self.old_rpc, self.new_rpc))
            for line in difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True),
                                             fromfile='a/' + name, tofile='b/' + name)))
        self.manifest = {
            'format_version': 1,
            'patch_sha256': sha(self.patch_path.read_bytes()),
            'files': {name: {'sha256': sha(old), 'blob': blob(old), 'patched_sha256': sha(new)}
                      for name, old, new in ((self.name, self.old, self.new), (self.rpc, self.old_rpc, self.new_rpc))},
            'additions': {self.added: {'source': 'NG2Runtime.swift', 'sha256': sha(self.extra)}},
        }

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes()
                for p in self.root.rglob('*') if p.is_file()}

    def apply(self):
        return applier.apply(self.root, self.manifest, self.patch_path, self.assets)

    def rejected(self, pattern=None):
        before = self.snapshot()
        with self.assertRaises((ValueError, OSError)) as caught:
            self.apply()
        if pattern:
            self.assertIn(pattern, str(caught.exception))
        self.assertEqual(before, self.snapshot())

    def test_changed_and_new_source_install_together(self):
        self.apply()
        self.assertEqual((self.root / self.name).read_bytes(), self.new)
        self.assertEqual((self.root / self.added).read_bytes(), self.extra)
        self.assertEqual((self.root / 'untouched.txt').read_text(), 'preserve\n')

    def test_last_asset_hash_mismatch_writes_nothing(self):
        (self.assets / 'NG2Runtime.swift').write_bytes(b'changed\n')
        self.rejected('asset_hash')

    def test_source_hash_mismatch_writes_nothing(self):
        (self.root / self.name).write_bytes(b'wrong\n')
        self.rejected('source_hash')

    def test_patch_hash_mismatch_writes_nothing(self):
        self.patch_path.write_text(self.patch_path.read_text() + '\n')
        self.rejected('patch_hash')

    def test_wrong_output_hash_writes_nothing(self):
        self.manifest['files'][self.name]['patched_sha256'] = '0' * 64
        self.rejected('patched_hash')

    def test_double_application_writes_nothing(self):
        self.apply()
        self.rejected()

    def test_existing_destination_writes_nothing(self):
        (self.root / self.added).write_bytes(b'old native file\n')
        self.rejected('destination_exists')

    def test_truncated_patch_writes_nothing(self):
        self.patch_path.write_text(self.patch_path.read_text()[:-6])
        self.manifest['patch_sha256'] = sha(self.patch_path.read_bytes())
        self.rejected('patch_rejected')

    def test_unexpected_target_writes_nothing(self):
        self.patch_path.write_text(self.patch_path.read_text() +
            '--- /dev/null\n+++ b/unexpected.txt\n@@ -0,0 +1 @@\n+bad\n')
        self.manifest['patch_sha256'] = sha(self.patch_path.read_bytes())
        self.rejected('patch_target')

    def test_parent_path_addition_writes_nothing(self):
        self.manifest['additions']['../escape'] = self.manifest['additions'].pop(self.added)
        self.rejected('unsafe')

    def test_symlink_source_and_asset_are_rejected(self):
        src = self.assets / 'NG2Runtime.swift'
        real = self.assets / 'outside'
        src.rename(real)
        src.symlink_to(real)
        self.rejected('symlink')

    def test_symlink_destination_directory_is_rejected(self):
        directory = self.root / 'LoopCtrlUITests'
        outside = self.root.parent / 'outside'
        directory.rename(outside)
        directory.symlink_to(outside, target_is_directory=True)
        self.rejected('symlink')

    def test_symlink_original_source_is_rejected(self):
        source = self.root / self.name
        outside = self.root.parent / 'outside.swift'
        outside.write_bytes(self.old)
        source.unlink()
        source.symlink_to(outside)
        self.rejected('symlink')

    def test_unsealed_extra_native_source_is_rejected(self):
        (self.assets / 'NG2Extra.c').write_text('int extra;\n')
        self.rejected('asset_inventory')

    def test_objective_c_asset_is_supported(self):
        raw = b'// Objective-C capture bridge fixture\n'
        (self.assets / 'NG2CaptureBridge.m').write_bytes(raw)
        self.manifest['additions']['LoopCtrlUITests/NG2CaptureBridge.m'] = {
            'source': 'NG2CaptureBridge.m', 'sha256': sha(raw)}
        self.apply()
        self.assertEqual((self.root / 'LoopCtrlUITests/NG2CaptureBridge.m').read_bytes(), raw)

    def ring_sources(self):
        directory = Path(self.temp.name) / 'ring_native'
        directory.mkdir()
        names = ('ring.h', 'features.h', 'feature_sha.h', 'observe.c', 'icon.c')
        sources = {}
        for name in names:
            raw = ('/* canonical shared source: ' + name + ' */\n').encode()
            (directory / name).write_bytes(raw)
            destination = 'LoopCtrlUITests/NG2RingKernel/' + name
            self.manifest['additions'][destination] = {
                'source': name, 'source_root': 'ring_native', 'sha256': sha(raw)}
            sources[destination] = raw
        return directory, sources

    def test_shared_ring_sources_install_exact_canonical_bytes(self):
        directory, sources = self.ring_sources()
        installed = False
        # A valid pre-existing installation path rejects the new source-root
        # contract; record that behavior as an assertion, not an import error.
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True):
            try:
                self.apply()
                installed = True
            except (ValueError, OSError):
                pass
        self.assertTrue(installed, 'shared_ring_canonical_source_root_is_supported')
        for destination, raw in sources.items():
            self.assertEqual(raw, (self.root / destination).read_bytes())
        self.assertEqual(self.new, (self.root / self.name).read_bytes())
        self.assertEqual(self.extra, (self.root / self.added).read_bytes())

    def test_shared_ring_source_hash_and_full_inventory_are_required(self):
        directory, _ = self.ring_sources()
        name = 'LoopCtrlUITests/NG2RingKernel/icon.c'
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True):
            raw = (directory / 'icon.c').read_bytes()
            (directory / 'icon.c').write_bytes(raw + b'changed')
            self.rejected('asset_hash_mismatch')
            (directory / 'icon.c').write_bytes(raw)
            self.manifest['additions'].pop(name)
            self.rejected('ring_asset_inventory_mismatch')

    def test_shared_ring_root_names_and_destinations_are_closed(self):
        directory, _ = self.ring_sources()
        name = 'LoopCtrlUITests/NG2RingKernel/icon.c'
        spec = self.manifest['additions'][name]
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True):
            for root in ('outside', '../ring_native'):
                spec['source_root'] = root
                self.rejected('unsafe_addition')
            spec['source_root'] = 'ring_native'
            spec['source'] = 'main.c'
            self.rejected('unsafe_addition')
            spec['source'] = 'icon.c'
            self.manifest['additions']['LoopCtrlUITests/icon.c'] = self.manifest['additions'].pop(name)
            self.rejected('unsafe_addition')

    def test_shared_ring_symlink_source_and_root_are_rejected(self):
        directory, _ = self.ring_sources()
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True):
            source = directory / 'icon.c'
            outside = directory.parent / 'outside.c'
            source.rename(outside)
            source.symlink_to(outside)
            self.rejected('symlink_source')
            source.unlink()
            outside.rename(source)
        alias = directory.parent / 'ring_alias'
        alias.symlink_to(directory, target_is_directory=True)
        with patch.object(applier, 'RING_ASSETS_ROOT', alias, create=True):
            self.rejected('invalid_source_root')

    def test_concurrent_shared_ring_edit_is_rejected_before_install(self):
        directory, _ = self.ring_sources()
        run_patch = applier.run_patch
        def change_source(stage, raw):
            run_patch(stage, raw)
            (directory / 'icon.c').write_bytes(b'concurrent source change\n')
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True), \
                patch.object(applier, 'run_patch', side_effect=change_source):
            self.rejected('asset_changed_during_staging')

    def test_failed_nested_ring_install_restores_files_and_new_directories(self):
        directory, _ = self.ring_sources()
        original = applier.os.replace
        calls = 0
        def replace(src, dst):
            nonlocal calls
            calls += 1
            if calls == 4:
                raise OSError('injected failure after first shared source')
            return original(src, dst)
        before = self.snapshot()
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True), \
                patch.object(applier.os, 'replace', side_effect=replace):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.root / 'LoopCtrlUITests/NG2RingKernel').exists())

    def test_package_provenance_records_every_shared_ring_source(self):
        directory, sources = self.ring_sources()
        with patch.object(applier, 'RING_ASSETS_ROOT', directory, create=True):
            driver = self.native_report_fixture()
        report = verifier.inspect_native_sources(self.root, driver)
        expected = {self.name: sha(self.new), self.rpc: sha(self.new_rpc), self.added: sha(self.extra)}
        expected.update({name: sha(raw) for name, raw in sources.items()})
        self.assertEqual(expected, report['native_source_sha256'])

    def seal_fixture(self, directory):
        here = Path(self.temp.name) / 'seal-tool'
        here.mkdir()
        (here / 'source-manifest.json').write_text(json.dumps({
            'files': {self.name: {'patched_sha256': sha(self.old)},
                      self.rpc: {'patched_sha256': sha(self.old_rpc)}}}))
        output = here / 'ngg2-manifest.json'
        def git_output(args, **kwargs):
            self.assertEqual(['git', 'rev-parse', 'HEAD'], args)
            value = applier.UPSTREAM_COMMIT + '\n'
            return value if kwargs.get('text') else value.encode()
        from contextlib import ExitStack
        stack = ExitStack()
        stack.enter_context(patch.object(applier, 'HERE', here))
        stack.enter_context(patch.object(applier, 'ASSETS_ROOT', self.assets))
        stack.enter_context(patch.object(applier, 'RING_ASSETS_ROOT', directory))
        stack.enter_context(patch.object(applier, 'PATCH_PATH', self.patch_path))
        stack.enter_context(patch.object(applier, 'MANIFEST_PATH', output))
        stack.enter_context(patch.object(applier.subprocess, 'check_output', side_effect=git_output))
        return stack, output

    def test_seal_pins_each_canonical_shared_source_without_repository_copies(self):
        directory, sources = self.ring_sources()
        stack, output = self.seal_fixture(directory)
        with stack:
            sealed = applier.seal(self.root)
        self.assertEqual(sealed, json.loads(output.read_text()))
        shared = {name: spec for name, spec in sealed['additions'].items()
                  if spec.get('source_root') == 'ring_native'}
        self.assertEqual(set(sources), set(shared))
        for name, raw in sources.items():
            self.assertEqual(sha(raw), shared[name]['sha256'])
            self.assertEqual(Path(name).name, shared[name]['source'])
        self.assertEqual({'NG2Runtime.swift'}, {path.name for path in self.assets.iterdir()})

    def test_seal_still_rejects_empty_native_assets_despite_shared_kernel(self):
        directory, _ = self.ring_sources()
        (self.assets / 'NG2Runtime.swift').unlink()
        stack, output = self.seal_fixture(directory)
        with stack, self.assertRaisesRegex(ValueError, 'no_native_sources'):
            applier.seal(self.root)
        self.assertFalse(output.exists())

    def test_a_source_of_the_app_goes_to_the_app_and_nowhere_else(self):
        raw = b'// a model\n'
        name = 'LoopCtrlApp/NG2LoopModel.swift'
        (self.root / 'LoopCtrlApp').mkdir()
        (self.assets / 'NG2LoopModel.swift').write_bytes(raw)
        self.manifest['additions'][name] = {'source': 'NG2LoopModel.swift', 'sha256': sha(raw)}
        self.apply()
        self.assertEqual((self.root / name).read_bytes(), raw)
        self.assertFalse((self.root / 'LoopCtrlUITests/NG2LoopModel.swift').exists())

    def test_a_source_of_the_app_cannot_enter_the_test_bundle(self):
        raw = b'// a model\n'
        (self.assets / 'NG2LoopModel.swift').write_bytes(raw)
        self.manifest['additions']['LoopCtrlUITests/NG2LoopModel.swift'] = {'source': 'NG2LoopModel.swift', 'sha256': sha(raw)}
        self.rejected('unsafe_addition')

    def test_install_failure_removes_added_and_restores_changed(self):
        original = applier.os.replace
        calls = 0
        def replace(src, dst):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('injected installation failure')
            return original(src, dst)
        before = self.snapshot()
        with patch.object(applier.os, 'replace', side_effect=replace):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(before, self.snapshot())

    def test_failure_after_addition_removes_it_and_restores_changed(self):
        raw = b'// header fixture\n'
        (self.assets / 'NG2Bridge.h').write_bytes(raw)
        self.manifest['additions']['LoopCtrlUITests/NG2Bridge.h'] = {
            'source': 'NG2Bridge.h', 'sha256': sha(raw)}
        original = applier.os.replace
        calls = 0
        def replace(src, dst):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise OSError('injected failure after native addition')
            return original(src, dst)
        before = self.snapshot()
        with patch.object(applier.os, 'replace', side_effect=replace):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(before, self.snapshot())

    def test_concurrent_original_edit_is_not_overwritten(self):
        run_patch = applier.run_patch
        def change_source(stage, raw):
            run_patch(stage, raw)
            (self.root / self.name).write_text('concurrent edit\n')
        with patch.object(applier, 'run_patch', side_effect=change_source):
            with self.assertRaisesRegex(ValueError, 'source_changed_during_staging'):
                self.apply()
        self.assertEqual((self.root / self.name).read_text(), 'concurrent edit\n')
        self.assertFalse((self.root / self.added).exists())

    def native_report_fixture(self, **changed):
        """The applied tree and a driver whose manifest names what is in it."""
        self.apply()
        driver = Path(self.temp.name) / 'driver'
        destination = driver / 'patches/loopctrl'
        destination.mkdir(parents=True)
        manifest = dict(self.manifest, upstream_commit=applier.UPSTREAM_COMMIT, api_version=verifier.API_VERSION, **changed)
        (destination / 'ngg2-manifest.json').write_text(json.dumps(manifest))
        (destination / 'ngg2.patch').write_bytes(self.patch_path.read_bytes())
        return driver

    def reseal(self, driver, name=None, raw=None, **fields):
        """Change a source or a field and let the manifest agree with it."""
        path = driver / 'patches/loopctrl/ngg2-manifest.json'
        manifest = json.loads(path.read_text())
        manifest.update(fields)
        if name:
            (self.root / name).write_bytes(raw)
            for group, key in (('files', 'patched_sha256'), ('additions', 'sha256')):
                if name in manifest[group]:
                    manifest[group][name][key] = sha(raw)
        path.write_text(json.dumps(manifest))

    def test_package_provenance_records_every_source(self):
        report = verifier.inspect_native_sources(self.root, self.native_report_fixture())
        self.assertEqual({self.name: sha(self.new), self.rpc: sha(self.new_rpc), self.added: sha(self.extra)},
                         report['native_source_sha256'])
        self.assertEqual(verifier.API_VERSION, report['api_version'])

    def test_package_provenance_rejects_a_changed_native_source(self):
        driver = self.native_report_fixture()
        (self.root / self.added).write_text('changed after sealed installation\n')
        with self.assertRaisesRegex(ValueError, 'native_source_hash'):
            verifier.inspect_native_sources(self.root, driver)

    def test_package_provenance_rejects_another_upstream_or_api_version(self):
        driver = self.native_report_fixture()
        for fields in ({'api_version': '1.98.15-ngg2'}, {'upstream_commit': '0' * 40}):
            self.reseal(driver, api_version=verifier.API_VERSION, upstream_commit=applier.UPSTREAM_COMMIT)
            self.reseal(driver, **fields)
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, 'native_manifest_identity'):
                verifier.inspect_native_sources(self.root, driver)

    def test_the_server_names_the_sealed_version_once(self):
        driver = self.native_report_fixture()
        line = b'    static let serverVersion = "1.98.16-ngg2"\n'
        stale = self.new_rpc.replace(b'1.98.16-ngg2', b'1.98.15-ngg2')
        for name, raw in (('stale', stale), ('stale with a comment', stale + b'// ' + line.strip() + b'\n'),
                          ('twice', self.new_rpc.replace(line, line * 2)), ('missing', self.new_rpc.replace(line, b''))):
            self.reseal(driver, self.rpc, raw)
            with self.subTest(name), self.assertRaisesRegex(ValueError, 'native_server_version'):
                verifier.inspect_native_sources(self.root, driver)

    def test_no_file_of_loopctrl_passes_an_outside_request_on_to_the_run(self):
        driver = self.native_report_fixture()
        for raw in (b'RPCMethodDef(name: "necro_native_start")\n', b'params["_necro_owner"] = .string(owner)\n',
                    b'"necrogold_native_v1",\n', b'NG2Runtime.shared.handle(method: method, params: params)\n',
                    b'if NG2Runtime.methods.contains(method) {}\n'):
            self.reseal(driver, self.name, self.new + raw)
            with self.subTest(raw), self.assertRaisesRegex(ValueError, 'native_outside_entry'):
                verifier.inspect_native_sources(self.root, driver)
        # the gate that keeps other operations away from a run is not an entry
        self.reseal(driver, self.name, self.new + b'if let blocked = NG2Runtime.shared.leaseError(method) { return }\n')
        verifier.inspect_native_sources(self.root, driver)

    def test_the_seal_and_the_product_identity_name_one_version(self):
        self.assertEqual(verifier.API_VERSION, json.loads((HERE / 'ngg2-manifest.json').read_text())['api_version'])
        identity = json.loads((HERE.parents[1] / 'release/product-identity.json').read_text())
        self.assertEqual({'api_version': verifier.API_VERSION}, identity['sealed'])

if __name__ == '__main__':
    unittest.main()
