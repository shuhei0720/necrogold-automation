#!/usr/bin/env python3
"""Stored runs through the app's own Runtime: what is kept, handed over, cleaned up and refused.

    python3 check_stored_runs.py UPSTREAM OUTPUT [--only SUITE ...] [--retired-bridge FILE]

UPSTREAM is the checkout both patches were applied to.  Each suite is one host
program: its fixture files in this order as ``main.swift``, the app's Runtime,
spool and exporter as they are, and faked screen, touches and foreground.  A
case passes when it ends with 0, prints no ``FAIL`` line and one ``PASS`` line
with its own name.  Neither a phone nor the game is involved.

``--retired-bridge`` is the file ``check_handover_spool128.py`` leaves: the
suite ``handover`` then also asks a new process about the runs retired there.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib

import check_ngg2 as shared

HERE = Path(__file__).resolve().parent
HELPERS_END = 'let selected116 = CommandLine.arguments.dropFirst().first ?? "all"'
RETIRED = ('retired_profiles', 'retired_corruption')
# suite: its fixture files after the helpers of the spool suite (None: without them), its cases
SUITES = {
    'admission': (None, ('ngg2_storage_admission127_tests.swift',), (
        'namespace_count', 'namespace_collision', 'space_insufficient', 'support_missing',
        'namespace_invalid', 'paused_refusal', 'legacy_refusal', 'missing_namespace_allowed')),
    'preview': (True, ('ngg2_storage_handover128_tests.swift',), ('preview128',)),
    'handover': (True, ('ngg2_handover128_fixture_helpers.swift', 'ngg2_handover128_runtime_tests.swift'), (
        'closed_wire', 'request_reader', 'persistence_return', 'owner_loss', 'deadline_before_worker', 'stream_busy',
        'exporter_return', 'resident_cancel_io', 'main_return', 'noncampaign_capture_return', 'seen_preserved',
        'poisoned_preserved', 'resolver_close', 'legacy_async_return', 'legacy_sync_return')),
    'compressed_read': (True, ('ngg2_handover128_fixture_helpers.swift', 'ngg2_handover130_runtime_tests.swift'), (
        'compressed_read', 'stream_busy', 'legacy_return', 'read_exclusive')),
    'retention': (True, ('ngg2_retention131_fixture_helpers.swift', 'ngg2_retention131_recovery_fixture_helpers.swift',
                         'ngg2_retention131_runtime_tests.swift'), (
        'published_cleanup', 'stream_busy', 'legacy_return', 'reader_return', 'exclusive_return', 'capture_return',
        'exporter_return', 'current_published', 'current_unpublished', 'multi_publication', 'resolver_close',
        'retain_transient', 'retain_persistent', 'terminal_trace', 'startup_failed', 'startup_pending',
        'startup_exclusive', 'startup_validation', 'startup_transient')),
}
INSTALLED = ('NG2Runtime.swift', 'NG2CycleSpool.swift', 'NG2CycleExport.swift')
PAUSE = '''#include "NG2Core.h"
#include "NG2Templates.h"
#include <string.h>
/* The pause menu: the words that go on with the game, on black. */
void ng2_test_pause(uint8_t *out,size_t length) {
 const NG2Template *t=&ng2_template_continue;
 if(!out||length!=896u*414u*4u)return;
 memset(out,0,length);for(size_t i=3;i<length;i+=4)out[i]=255;
 for(int y=0;y<t->h;++y)for(int x=0;x<t->w;++x)
  if((t->mask[y*((t->w+7)/8)+x/8]>>(7-x%8))&1){
   size_t p=((t->y+y)*896u+t->x+x)*4u;out[p]=out[p+1]=out[p+2]=255;
  }
}
'''
BRIDGE = ''.join('#include "%s"\n' % name for name in ('NG2Controller.h', 'NG2Ring.h', 'ngg2_runtime_scene_fixtures.h')) \
    + 'void ng2_test_pause(uint8_t *,size_t);\n'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main_file(suite):
    helpers, files, _ = SUITES[suite]
    text = ''.join((HERE / name).read_text() for name in files)
    if helpers:
        spool = (HERE / 'ngg2_cycle_spool116_tests.swift').read_text()
        if spool.count(HELPERS_END) != 1:
            raise SystemExit('ngg2_cycle_spool116_tests.swift: the end of its helpers is not found once')
        text = spool.split(HELPERS_END)[0] + text
    return text


def programs(upstream, stage, output, suites):
    """One executable per suite, all on the same C objects and the same product sources."""
    native = upstream / 'LoopCtrlUITests'
    objects = shared.native_objects(upstream, stage)
    (stage / 'RPCTypes.swift').write_text(shared.rpc_types(upstream))
    (stage / 'Bridge.h').write_text(BRIDGE)
    (stage / 'pause.c').write_text(PAUSE)
    for source in (HERE / 'ngg2_runtime_scene_fixtures.c', stage / 'pause.c'):
        objects[source.name] = stage / (source.stem + '.o')
        shared.build(['clang', '-std=c11', '-O2', '-I', native, '-I', HERE, '-c', source, '-o', objects[source.name]], output, source.stem)

    def one(suite):
        folder = stage / suite; folder.mkdir()
        (folder / 'main.swift').write_text(main_file(suite))
        shared.build(['swiftc', '-Onone', '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I' + str(native), '-Xcc', '-I' + str(HERE),
                      '-import-objc-header', stage / 'Bridge.h', stage / 'RPCTypes.swift',
                      *(native / name for name in ('NG2Ticket.swift', 'NG2Raster.swift', 'NG2CycleWire.swift', *INSTALLED[1:])),
                      HERE / 'ngg2_runtime_fakes.swift', native / 'NG2Runtime.swift', folder / 'main.swift', *objects.values(),
                      '-o', folder / 'tests'], output, suite, 900)
        return folder / 'tests'

    with ThreadPoolExecutor(max(1, min(3, (os.cpu_count() or 1) - 1))) as pool:
        return dict(zip(suites, pool.map(one, suites)))


def one_case(program, output, suite, case, *arguments):
    label = '%s/%s' % (suite, case)
    done = shared.run([program, case, *arguments], output, '%s-%s' % (suite, case), 600)
    lines = done.stdout.splitlines()
    passed = [line for line in lines if line.startswith('PASS ')]
    good = (done.returncode == 0 and not any(line.startswith('FAIL ') for line in lines)
            and len(passed) == 1 and passed[0].split()[-1] == case)
    print('CASE %s %s%s' % (label, 'PASS' if good else 'FAIL',
                            '' if good else ' exit %s\n%s' % (done.returncode, (done.stdout + done.stderr)[-2000:])), flush=True)
    return label, good


def inflates(record):
    """The compressed answer, opened by another implementation than the app's, is the original's bytes."""
    value = json.loads(record.read_bytes())
    inflate = zlib.decompressobj(-15)
    plain = inflate.decompress(base64.b64decode(value['data_base64'], validate=True), value['plain_bytes'] + 1)
    return (inflate.eof and not inflate.unused_data and not inflate.unconsumed_tail
            and len(plain) == value['plain_bytes'] and sha(plain) == value['expected_sha256'])


def retired_cases(program, output, stage, descriptor):
    """A new process knows the retired runs of the spool checker, refuses a damaged marker and changes nothing."""
    descriptor = descriptor.resolve()
    bridge = json.loads(descriptor.read_bytes())
    root = (descriptor.parent / bridge['root']).resolve()
    if descriptor.parent not in root.parents:
        raise SystemExit('the retired runs lie outside the output of check_handover_spool128.py')
    identities = bridge['physical_ids'] + bridge['consumed_next_ids']
    if not bridge['physical_ids'] or not bridge['consumed_next_ids'] or len(set(identities)) != len(identities):
        raise SystemExit('the retired runs are not the ones the spool checker names')

    def files():
        return {path.relative_to(root).as_posix(): sha(path.read_bytes()) for path in root.rglob('*') if path.is_file()}

    before, names = files(), stage / 'retired-ids.json'
    names.write_text(json.dumps(identities))
    rows = [one_case(program, output, 'handover', RETIRED[0], root, names)]
    copy, first = stage / 'retired-corruption', bridge['physical_ids'][0]
    shutil.copytree(root, copy)
    (copy / 'NGG2Retired' / first[:2] / (first + '.json')).write_bytes(b'corrupt original marker copy')
    names.write_text(json.dumps([first]))
    rows.append(one_case(program, output, 'handover', RETIRED[1], copy, names))
    return rows + [('handover/retired_unchanged', files() == before)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--only', nargs='+', choices=SUITES, default=list(SUITES))
    parser.add_argument('--retired-bridge', type=Path)
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for name in INSTALLED:
        if (upstream / 'LoopCtrlUITests' / name).read_bytes() != (HERE / 'ngg2' / name).read_bytes():
            raise SystemExit('the installed source is not the product: ' + name)
    rows = []
    with tempfile.TemporaryDirectory(prefix='stored-runs-') as temporary:
        stage = Path(temporary)
        built = programs(upstream, stage, output, args.only)
        for suite in args.only:
            for case in SUITES[suite][2]:
                files = stage / ('files-%s-%s' % (suite, case))
                rows.append(one_case(built[suite], output, suite, case, files))
                if (suite, case) == ('compressed_read', 'compressed_read') and rows[-1][1]:
                    rows.append(('compressed_read/inflates', inflates(files / 'compressed-fixture.json')))
            if suite == 'handover' and args.retired_bridge:
                rows += retired_cases(built[suite], output, stage, args.retired_bridge)
    receipt = dict(schema='stored-runs-v1', cases={name: {'qualified': good} for name, good in rows}, device_test='not_run',
                   source_sha256={name: sha((HERE / 'ngg2' / name).read_bytes()) for name in INSTALLED})
    (output / 'stored-runs-evidence.json').write_text(json.dumps(receipt, indent=2) + '\n')
    failed = [name for name, good in rows if not good]
    if failed:
        raise SystemExit('stored runs: %d failed: %s' % (len(failed), ', '.join(failed)))
    print('PASS stored runs, %d cases' % len(rows))


if __name__ == '__main__':
    main()
