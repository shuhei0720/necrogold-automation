"""Closed TEST131 source and delivery boundaries; old selectors stay frozen."""
import ast
import importlib.util
import io
import json
import re
import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('retention131_source_guard',
    ROOT/'patches/loopctrl/run_test131_host.py')
host = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(host)


class SourceSelection131Tests(unittest.TestCase):
    def native_maps(self):
        before = host.manifest_sources(json.loads(host.git(ROOT,'show',
            host.NATIVE_BASELINE+':patches/loopctrl/ngg2-manifest.json')))
        current = dict(before)
        for name in host.EXPECTED_NATIVE_CHANGES:
            current[name] = 'f'*64 if before[name] != 'f'*64 else 'e'*64
        return before, current

    def test_exact_native_changes_and_all_retained_sources(self):
        before, current = self.native_maps()
        changed, added = host.native_inventory(before,current)
        self.assertEqual(37,len(current))
        self.assertEqual(set(host.EXPECTED_NATIVE_CHANGES),changed)
        self.assertEqual({n:h for n,h in before.items() if n not in host.EXPECTED_NATIVE_CHANGES},
                         {n:h for n,h in current.items() if n not in changed})
        self.assertEqual(set(),added)

    def test_missing_extra_unrelated_or_unchanged_native_source_is_rejected(self):
        before,current = self.native_maps()
        retained = next(name for name in current if name not in host.EXPECTED_NATIVE_CHANGES)
        for mutation in ('missing','extra','unrelated','unchanged'):
            candidate = dict(current)
            if mutation == 'missing': candidate.pop(retained)
            if mutation == 'extra': candidate['LoopCtrlUITests/Other.swift'] = 'c'*64
            if mutation == 'unrelated': candidate[retained] = 'c'*64
            if mutation == 'unchanged': candidate[next(iter(host.EXPECTED_NATIVE_CHANGES))] = before[next(iter(host.EXPECTED_NATIVE_CHANGES))]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                host.native_inventory(before,candidate)

    def test_repository_inventory_rejects_missing_extra_and_unrelated_paths(self):
        baseline = set(host.EXPECTED_REPOSITORY_CHANGES)|{'necroprobe/test126.py','README.md'}
        differences = set(host.EXPECTED_REPOSITORY_CHANGES)|set(host.NEW_PATHS)|{'docs/new-record.md','README.md'}
        try:
            old,new = host.repository_inventory(baseline,differences)
        except ValueError as error:
            self.fail('Approved README/docs changes must preserve the exact product scope: '+str(error))
        self.assertEqual(set(host.EXPECTED_REPOSITORY_CHANGES),old)
        self.assertEqual(set(host.NEW_PATHS),new)
        for candidate in (differences-{next(iter(host.EXPECTED_REPOSITORY_CHANGES))},
                differences|{'necroprobe/test126.py'}, differences|{'tests/unrequested.py'}):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                host.repository_inventory(baseline,candidate)

    def test_checkout_matches_the_previous_release_delta_and_repository_scope(self):
        # The same comparisons source_identity makes on CI, run on this checkout,
        # so a release-to-release or scope update that was forgotten fails here
        # before a build is started.
        names = [name for name in vars(host) if re.fullmatch(r'BUILD50\d\d',name)]
        self.assertEqual(1,len(names),names)
        expected = getattr(host,'EXPECTED_CHANGES_SINCE_'+names[0][5:])
        path = 'patches/loopctrl/ngg2-manifest.json'
        current = host.manifest_sources(json.loads(host.git(ROOT,'show','HEAD:'+path)))
        previous = host.manifest_sources(json.loads(host.git(ROOT,'show',getattr(host,names[0])+':'+path)))
        self.assertEqual(set(previous),set(current))
        self.assertEqual(set(expected),{name for name in current if current[name] != previous[name]})
        baseline = {p.decode() for p in host.git(ROOT,'ls-tree','-r','--name-only','-z',
            host.REPOSITORY_BASELINE).split(b'\0') if p}
        differences = {p.decode() for p in host.git(ROOT,'diff','--no-renames','--name-only','-z',
            host.REPOSITORY_BASELINE,'HEAD','--').split(b'\0') if p}
        host.repository_inventory(baseline,differences)
        # The exact method selections main() makes before any check runs.
        host.ensure_scope()
        host.method_cases(SourceSelection131Tests,host.SELECTOR_METHODS,exact=True)
        sys.path.insert(0,str(ROOT/'patches/loopctrl'))
        try:
            capability = importlib.import_module('test_device_ci131')
        finally:
            sys.path.remove(str(ROOT/'patches/loopctrl'))
        host.method_cases(capability.StorageRetentionCapability131Tests,host.CAPABILITY_METHODS,exact=True)

    def test_pending_scope_and_historical_receipt_names_fail_closed(self):
        with patch.object(host,'SCOPE_FINALIZED',False), self.assertRaises(ValueError):
            host.ensure_scope()
        with tempfile.TemporaryDirectory() as directory:
            for name in ('test128-host-scope.json','test128-python39-scope.json','../other.json'):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    host.run_scope('unused',[],Path(directory),{},receipt_name=name)
            self.assertEqual([],list(Path(directory).iterdir()))

    def test_workflow_has_exact_literal_scope_and_full_code_archive_modes(self):
        text = (ROOT/'.github/workflows/test131-log-retention.yml').read_text()
        required = ('runs-on: ubuntu-latest', 'runs-on: macos-26',
            'app_build_number=$((5000 + GITHUB_RUN_NUMBER))',
            'run_test131_host.py', 'run_test131_python39.py',
            'check_retention_spool131.py', 'check_retention_runtime131.py',
            'check_retention_runtime_gates131.py',
            'len(sources) != 37', 'len(rows) != 9',
            '--compile-profile --profile-version 3', 'code-source-manifest.json',
            'artifact-file-manifest.json', 'staged-native-index.json')
        for marker in required:
            with self.subTest(marker=marker): self.assertIn(marker,text)
        for forbidden in ('macos-26-large','continue-on-error: true','run_test128_host.py driver'):
            self.assertNotIn(forbidden,text)
        condition = "        if: ${{ !cancelled() && steps.stage.outcome == 'success' }}\n"
        independent = ('Run real public retention Runtime semantic Green',
            'Run actual retention worker-return exclusion and UNKNOWN cases',
            'Run retained handover128 original-custody and fresh-process cases',
            'Run retained handover128 Runtime exclusion drain and identity cases')
        for name in independent:
            block = text.split('      - name: '+name+'\n',1)[1].split('\n      - ',1)[0]
            with self.subTest(independent=name): self.assertTrue(block.startswith(condition))
        self.assertEqual(4,text.count(condition))
        staged = text.split('      - name: Preserve every staged native source byte for the independent reader\n',1)[1]
        self.assertTrue(staged.startswith('        id: stage\n'))
        for name in ('Install build tools','Build and package unsigned IPA'):
            block = text.split('      - name: '+name+'\n',1)[1].split('\n      - ',1)[0]
            with self.subTest(required_success=name): self.assertNotIn('        if:',block)
        push_paths = text.split('    paths:\n',1)[1].split('  workflow_dispatch:\n',1)[0]
        expected_paths = sorted(host.EXPECTED_REPOSITORY_CHANGES|host.NEW_PATHS)
        self.assertEqual(''.join("      - '"+name+"'\n" for name in expected_paths),push_paths)
        block = text.split('      - name: Archive complete CODE source and inventory delivery files\n',1)[1]
        block = block.split("          python3 - <<'PY'\n",1)[1].split('\n          PY\n',1)[0]
        tree = ast.parse('\n'.join(line[10:] for line in block.splitlines()))
        classifier = next(node for node in tree.body if isinstance(node,ast.FunctionDef)
            and node.name == 'archive_mode')
        scope = {}
        exec(compile(ast.Module(body=[classifier],type_ignores=[]),'workflow-archive-mode','exec'),scope)
        classify = scope['archive_mode']
        modes = {}
        for record in host.git(ROOT,'ls-tree','-rz','HEAD').split(b'\0'):
            if record:
                metadata,name = record.split(b'\t',1)
                mode,kind,_oid = metadata.decode().split()
                self.assertEqual('blob',kind)
                modes[name.decode()] = mode
        representations = {}
        with zipfile.ZipFile(io.BytesIO(host.git(ROOT,'archive','--format=zip','HEAD'))) as archive:
            files = [info for info in archive.infolist() if not info.is_dir()]
            self.assertEqual(set(modes),{info.filename for info in files})
            for info in files:
                representation = classify(info,modes[info.filename])
                representations[representation] = representations.get(representation,0)+1
        self.assertGreater(representations.get('git100644_dos_omits_unix_mode',0),0)
        self.assertGreater(representations.get('explicit_unix_100755',0),0)
        for system,attributes,expected in ((0,0,'100755'), (0,32,'100644'),
                (3,0o100644<<16,'100755'), (3,(0o100755<<16)|1,'100755')):
            with self.subTest(system=system,attributes=attributes,expected=expected), self.assertRaises(ValueError):
                classify(SimpleNamespace(create_system=system,external_attr=attributes),expected)


if __name__ == '__main__': unittest.main()
