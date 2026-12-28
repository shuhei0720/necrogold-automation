import importlib.util
import json
from pathlib import Path
import plistlib
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


HERE = Path(__file__).resolve().parent


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PackageTests(unittest.TestCase):
    def inspect(self, missing=None, profile=False, wrong_id=False):
        spec = importlib.util.spec_from_file_location('verify_package', Path(__file__).with_name('verify_package.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        base = 'Payload/LoopCtrlAllInOne.app/'
        plugin = base + 'PlugIns/LoopCtrlUITests.xctest/'
        entries = {
            base+'Info.plist': plistlib.dumps({'CFBundleIdentifier':'top.ebato.loopctrl', 'CFBundleExecutable':'LoopCtrlAllInOne', 'CFBundleShortVersionString':'0.3.4', 'CFBundleVersion':'1'}),
            base+'LoopCtrlAllInOne': b'fixture-main',
            plugin+'Info.plist': plistlib.dumps({'CFBundleIdentifier':'wrong' if wrong_id else 'top.ebato.loopctrl', 'CFBundleExecutable':'LoopCtrlUITests'}),
            plugin+'LoopCtrlUITests': b'fixture-runner',
            plugin+'loopctrl': b'fixture-cli',
        }
        if missing:
            del entries[plugin+missing]
        if profile:
            entries[plugin+'embedded.mobileprovision'] = b'fixture-profile'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'fixture.ipa'
            with zipfile.ZipFile(path, 'w') as archive:
                for name, data in entries.items():
                    archive.writestr(name, data)
            return module.inspect_ipa(path)

    def test_complete_package(self):
        self.assertEqual(self.inspect()['bundle_id'], 'top.ebato.loopctrl')

    def test_missing_cli(self):
        with self.assertRaisesRegex(ValueError, 'missing_or_empty'):
            self.inspect(missing='loopctrl')

    def test_missing_test_binary(self):
        with self.assertRaisesRegex(ValueError, 'missing_or_empty'):
            self.inspect(missing='LoopCtrlUITests')

    def test_nested_profile_rejected(self):
        with self.assertRaisesRegex(ValueError, 'provisioning_profile'):
            self.inspect(profile=True)

    def test_plugin_identity_must_match(self):
        with self.assertRaisesRegex(ValueError, 'bundle_id_mismatch'):
            self.inspect(wrong_id=True)


class NativePackageProfileTests(unittest.TestCase):
    """The package is written only with the compile profile of its real sources."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='native-package-profile-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.upstream = self.base / 'upstream'
        self.driver = self.base / 'driver'
        (self.driver / 'patches/loopctrl').mkdir(parents=True)
        (self.driver / 'patches/loopctrl/ngg2.patch').write_text('fixture patch\n')
        self.package = load_module('native_package', 'verify_package.py')
        self.checker = load_module('native_package_build_checker', 'check_perception_build.py')
        self.names = self.checker.STRICT_SOURCES + self.checker.OTHER_C
        for name in self.names:
            source = self.upstream / self.checker.native_source_relative(name)
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text('/* package proof ' + name + ' */\n')
        self.report_path = self.base / 'build-manifest.json'

    def write_profile(self):
        objects = {
            'ROOT': {'isa': 'PBXGroup', 'path': '', 'sourceTree': 'SOURCE_ROOT', 'children': []},
            'TARGET': {'isa': 'PBXNativeTarget', 'name': self.checker.TARGET, 'buildPhases': ['SOURCES']},
            'SOURCES': {'isa': 'PBXSourcesBuildPhase', 'files': []},
        }
        commands = []
        for index, name in enumerate(self.names):
            ref, build = 'REF' + str(index), 'BUILD' + str(index)
            strict = name in self.checker.STRICT_SOURCES
            objects['ROOT']['children'].append(ref)
            objects['SOURCES']['files'].append(build)
            objects[ref] = {'isa': 'PBXFileReference', 'path': self.checker.native_source_relative(name),
                            'sourceTree': 'SOURCE_ROOT'}
            objects[build] = {'isa': 'PBXBuildFile', 'fileRef': ref}
            if strict:
                objects[build]['settings'] = {'COMPILER_FLAGS': list(self.checker.FLAGS)}
            output = self.upstream / ('build/LoopCtrl.build/Debug-iphoneos/'
                'LoopCtrlUITests.build/Objects-normal/arm64/' + Path(name).stem + '.o')
            commands.append(shlex.join(['/usr/bin/clang', '-target', 'arm64-apple-ios16.0',
                *(self.checker.FLAGS if strict else ['-O0']), '-c',
                str(self.upstream / self.checker.native_source_relative(name)), '-o', str(output)]))
        for module in sorted(self.checker.SWIFT_TARGETS):
            commands.append(shlex.join(['/usr/bin/swiftc', '-module-name', module,
                '-target', 'arm64-apple-ios16.0', '-Onone']))
        project_path = self.upstream / 'LoopCtrl.xcodeproj/project.pbxproj'
        project_path.parent.mkdir(exist_ok=True)
        project_path.write_text(json.dumps({'objects': objects}))
        log = self.base / 'build.log'
        log.write_text('\n'.join(commands) + '\n')
        # The PBX graph itself is validated normally; only Apple's plutil
        # serialization adapter is replaced for this portable host fixture.
        with patch.object(self.checker, 'read_project', side_effect=lambda path: json.loads(Path(path).read_text())):
            profile = self.checker.inspect_compile_log(self.upstream, log, self.base / 'proof')
        self.save_profile(profile)
        return profile

    def save_profile(self, profile):
        path = self.upstream / 'release/native-perception-profile.json'
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(profile))

    def run_package(self):
        with patch.dict(sys.modules, {'check_perception_build': self.checker}), \
                patch.object(sys, 'argv', ['verify_package.py', str(self.upstream),
                                          str(self.driver), str(self.base / 'app.ipa')]), \
                patch.object(self.package, 'inspect_ipa', return_value={'ipa_sha256': '1' * 64}), \
                patch.object(self.package, 'inspect_native_sources', return_value={'api_version': 'fixture'}), \
                patch.object(self.package, 'command', return_value=self.package.UPSTREAM_COMMIT), \
                patch.object(self.checker, 'read_project', side_effect=lambda path: json.loads(Path(path).read_text())), \
                patch('builtins.print'):
            self.package.main()
        return json.loads(self.report_path.read_text())

    def test_the_package_needs_the_compiler_proof_before_it_is_written(self):
        with self.assertRaisesRegex(self.checker.ProfileError, 'compile_profile_missing'):
            self.run_package()
        self.assertFalse(self.report_path.exists())

    def test_the_package_records_the_proof_of_every_strict_source(self):
        profile = self.write_profile()
        self.assertEqual(self.run_package()['perception_build_profile'], profile)
        for rows in (profile['perception_compiles'], profile['navigation_compiles'], *profile['ring_compiles'].values()):
            self.assertEqual(['-O2'], [row['optimization'] for row in rows])

    def test_the_package_checks_the_saved_proof_again(self):
        def optimization(row):
            for key in ('arguments', 'raw_arguments'):
                row[key].append('-O0')
            row['optimization'] = '-O0'

        def unsafe(row):
            for key in ('arguments', 'raw_arguments'):
                row[key].append('-ffast-math')

        def source(row):
            row['source_sha256'] = '0' * 64

        for change, reason in ((optimization, 'effective_optimization'), (unsafe, 'unsafe_fp_option'),
                               (source, 'compile_profile_record')):
            profile = self.write_profile()
            change(profile['navigation_compiles'][0])
            self.save_profile(profile)
            with self.subTest(reason), self.assertRaisesRegex(self.checker.ProfileError, reason):
                self.run_package()
            self.assertFalse(self.report_path.exists())


if __name__ == '__main__':
    unittest.main()
