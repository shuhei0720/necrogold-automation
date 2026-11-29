"""Actual CPython3.9: retained179 and frozen full-original handover cases."""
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
_spec=importlib.util.spec_from_file_location('test128_retained_python39',HERE/'run_test127_python39.py')
prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(prior)
SCOPE_FINALIZED = False
PENDING_SCOPE_ITEMS = ('handover_client_method_inventory', 'source_dependency_inventory')
EXPECTED_RETAINED_METHOD_COUNT = 179
EXPECTED_HANDOVER_METHOD_COUNT = 0
EXPECTED_SELECTED_METHOD_COUNT = 179
NEW_CASES = ()
CASES = prior.CASES + NEW_CASES
SOURCE_PATHS = prior.SOURCE_PATHS + (
    '.github/workflows/test128-storage-handover.yml',
    'patches/loopctrl/run_test128_host.py', 'patches/loopctrl/run_test128_python39.py',
)



def host_module():
    spec=importlib.util.spec_from_file_location('test128_python39_host',HERE/'run_test128_host.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def selected_suite(driver):
    if (not SCOPE_FINALIZED or PENDING_SCOPE_ITEMS or not CASES
            or EXPECTED_SELECTED_METHOD_COUNT != EXPECTED_RETAINED_METHOD_COUNT+EXPECTED_HANDOVER_METHOD_COUNT
            or EXPECTED_SELECTED_METHOD_COUNT != sum(len(row[3]) for row in CASES)):
        raise ValueError('TEST128 actual Python3.9 method scope is pending')
    host=host_module();host.ensure_scope();host.reject_fixture_overrides()
    selected=[]
    for name,klass,_label,methods,exact in CASES:
        module=importlib.import_module(name)
        if Path(module.__file__).resolve()!=driver/(name.replace('.','/')+'.py'):
            raise ValueError('TEST128 fixture escaped pinned driver')
        selected.extend(host.method_cases(getattr(module,klass),methods,exact=exact))
    selected=host.selected_cases(selected)
    if len(selected)!=EXPECTED_SELECTED_METHOD_COUNT:
        raise ValueError('TEST128 actual Python3.9 selected count differs')
    return host,selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('driver',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if sys.version_info[:3]!=(3,9,25) or platform.python_implementation()!='CPython' or hasattr(0,'bit_count'):
        raise SystemExit('Actual CPython3.9.25 is required')
    driver,output=args.driver.resolve(),args.output.resolve()
    sys.path[:0]=[str(driver),str(driver/'tests'),str(HERE)]
    host,selected=selected_suite(driver)
    code=host.git(driver,'rev-parse','HEAD').decode().strip()
    dependencies=set()
    for module in tuple(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path:
            try:relative=Path(path).resolve().relative_to(driver).as_posix()
            except ValueError:continue
            if relative.endswith('.py'):dependencies.add(relative)
    if len(SOURCE_PATHS)!=len(set(SOURCE_PATHS)) or not dependencies<=set(SOURCE_PATHS):
        raise ValueError('TEST128 source dependency escaped frozen inventory: '+repr(sorted(dependencies-set(SOURCE_PATHS))))
    before={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in SOURCE_PATHS}
    syntax=subprocess.run(['sh','-n',str(driver/'test_126.sh')],capture_output=True,text=True)
    check=subprocess.run([sys.executable,'-m','necroprobe.test126','--check'],cwd=driver,capture_output=True,text=True)
    entry_ok=syntax.returncode==0 and check.returncode==0 and check.stdout.strip()==(
        'native-device-failures-trial-v126 / 1.98.16-ngg2')
    output.mkdir(parents=True,exist_ok=True)
    import PIL
    evidence=dict(schema='test128-python39-scope-v1',driver_commit=code,
        scope='retained179 plus frozen full-original handover cases; TEST126 entry identity is unchanged',
        interpreter_version=sys.version,interpreter=platform.python_implementation(),
        interpreter_executable_sha256=hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest(),
        python_version=list(sys.version_info[:3]),pillow_version=PIL.__version__,source_sha256=before,
        shell_syntax=dict(returncode=syntax.returncode,stdout=syntax.stdout,stderr=syntax.stderr),
        entry_check=dict(returncode=check.returncode,stdout=check.stdout,stderr=check.stderr),
        not_run=['gameplay C/world suites','native checks run separately on actual Mac Swift','iPhone acceptance'],device_test='not_run')
    host.run_scope('test128-python39',selected,output,evidence,receipt_name='test128-python39-scope.json')
    after={name:hashlib.sha256(host.pinned_bytes(driver,name,code)).hexdigest() for name in before}
    evidence.update(sources_unchanged=before==after,product_pass=entry_ok and before==after)
    (output/'test128-python39-scope.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['product_pass']:raise SystemExit('TEST128 entry/source identity must pass')


if __name__=='__main__':main()
