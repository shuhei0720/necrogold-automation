import argparse
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser()
for name in ('source','upstream','output'):
    p.add_argument(name,type=Path)
a = p.parse_args()
here = a.source.resolve()/'patches/loopctrl'
native = a.upstream.resolve()/'LoopCtrlUITests'
out = a.output.resolve()
out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(here))
from check_runtime_cycle094 import NATIVE

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def invoke(cmd):
    subprocess.run(list(map(str,cmd)),check=True)
types = (a.upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n',1)
assert len(types)==2
(out/'RPCTypes.swift').write_text(types[0])
s116=(here/'ngg2_cycle_spool116_tests.swift').read_text()
s131=(here/'ngg2_retention131_spool_tests.swift').read_text()
def section(source, start, end):
    assert source.count(start)==1 and source.count(end)==1
    return source[source.index(start):source.index(end)]
campaign=section(s131, 'func s131Campaign(', '// A cold-start disposition')
campaign = campaign.replace('s131Root','root').replace('s131Owner','owner')
parts=[(here/'ngg2_retention131_fixture_helpers.swift').read_text(),
    'let start116: UInt64 = 1000000000, deadline116: UInt64 = 2881000000000',
    section(s116,'func provenance116(', 'func make116('),section(s116,'func controller116(', 'func original116('),
    campaign,Path(__file__).with_name('public138.swift').read_text()]
(out/'main.swift').write_text('\n'.join(parts))
(out/'Bridge.h').write_text('#include "NG2Controller.h"\n#include "NG2Ring.h"\n#include "ngg2_runtime_scene_fixtures.h"\nvoid ng2_test_pause(uint8_t *,size_t);\n')
# Reuse the existing fake capture's C stub and unchanged native source flags.
gate = ast.parse((here/'check_retention_runtime_gates131.py').read_text())
pause, = [n.value for n in ast.walk(gate) if isinstance(n,ast.Constant) and isinstance(n.value,str)
          and n.value.startswith('#include "NG2Core.h"') and 'void ng2_test_pause(' in n.value]
(out/'pause.c').write_text(pause)
objects=[]
inputs={}
for index, c in enumerate([native/name for name in NATIVE]+[here/'ngg2_runtime_scene_fixtures.c',out/'pause.c']):
    obj=out/f'native-{index}.o'
    flags=['-O0'] if c.name in ('NG2Controller.c','NG2Beat.c') else ['-O2','-fno-fast-math','-ffp-contract=off']
    invoke(['clang','-std=c11',*flags,'-I',native,'-I',here,'-c',c,'-o',obj])
    inputs[c.name]=sha(c)
    objects.append(obj)
swift = [out/'RPCTypes.swift',native/'NG2Ticket.swift',native/'NG2Raster.swift',native/'NG2CycleWire.swift',
         native/'NG2CycleSpool.swift',native/'NG2CycleExport.swift',here/'ngg2_runtime_fakes.swift',native/'NG2Runtime.swift',out/'main.swift']
for path in swift:
    inputs[path.name]=sha(path)
    if path.parent==native:
        assert sha(path)==sha(here/'ngg2'/path.name)
invoke(['swiftc','-Onone','-D','NG2_RUNTIME_HOST_TEST','-Xcc','-I'+str(native),'-Xcc','-I'+str(here),
        '-import-objc-header',out/'Bridge.h',*swift,*objects,'-o',out/'runtime138.host'])
(out/'runtime-provenance.json').write_text(json.dumps({'sources':inputs,'binary':sha(out/'runtime138.host'),
    'code':subprocess.check_output(['git','-C',a.source,'rev-parse','HEAD'],text=True).strip()},indent=2)+'\n')
