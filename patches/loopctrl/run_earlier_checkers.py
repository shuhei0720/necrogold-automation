#!/usr/bin/env python3
"""Run the checkers of this list on macOS, each on its own, and say which passed.

The main job of ``.github/workflows/native.yml`` names the checkers of the
stored runs and of the one-tap loop one by one.  The others run here, one
after the other on one patched upstream, and every one has to pass: the
patches themselves, the spool, the export, the handover of stored runs, and
``check_ngg2``, the one checker of the Runtime's behaviour.
``patches/loopctrl/mac-cases.json`` declares the same names, and
``tools/release.py mac-cases run_earlier_checkers.py OUTPUT`` compares.

Usage::

    run_earlier_checkers.py UPSTREAM OUTPUT --stage STAGE [--only NAME ...] [--without NAME ...]

A checker is run on the upstream in the state it was written for: the G1
baseline before any patch (``unpatched``), the G1 geometry after
``apply_patch.py`` alone (``g1``), every other one after ``apply_ngg2.py``
too (``g2``).  The workflow calls this script once per stage; each call adds
its results to ``OUTPUT/earlier-evidence.json``.  The first two stages are
called with ``--defer``: the last stage fails for a failure of any stage, so
one failing checker does not hide the results of the others.

A checker belongs to a rule, not to a version.  When a rule changes, its cases
are changed with it, and cases of a rule that is gone are deleted.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOTH, OUTPUT, NOTHING = 'upstream and output', 'output', 'nothing'
STAGES = ('unpatched', 'g1', 'g2')
# name, what it is given, further arguments; the stage is 'g2' unless STAGE_OF names another
CHECKERS = (
    ('check_baseline', BOTH, ()),
    ('check_cycle_api094', BOTH, ()),
    ('check_cycle_export094', BOTH, ()),
    ('check_cycle_spool094', NOTHING, ()),
    ('check_cycle_spool110', OUTPUT, ()),
    ('check_cycle_spool116', OUTPUT, ()),
    ('check_cycle_spool126', OUTPUT, ()),
    ('check_geometry', BOTH, ()),
    ('check_handover_runtime130', BOTH, ()),
    ('check_handover_runtime_gates130', BOTH, ()),
    ('check_handover_spool130', BOTH, ()),
    ('check_legacy_dispatch128', BOTH, ()),
    ('check_ngg2', BOTH, ()),
    ('check_ngg2_rpc', BOTH, ()),
    ('check_storage_admission127', BOTH, ()),
    ('check_storage_handover128_green', BOTH, ()),
)
STAGE_OF = {'check_baseline': 'unpatched', 'check_geometry': 'g1'}
LIMIT = 1500
# check_ngg2 builds the whole Runtime again for each of its deliberate faults.
# It has a limit of its own, and native.yml runs it in a job of its own
# (--only check_ngg2) beside the job of all the others (--without check_ngg2).
LIMITS = {'check_ngg2': 4800}


def arguments(name, given, extra, upstream, output):
    folder = output / name
    if given == BOTH:
        return [str(upstream), str(folder), *extra]
    if given == OUTPUT:
        return [str(folder), *extra]
    return list(extra)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--stage', choices=STAGES, required=True)
    parser.add_argument('--only', nargs='+', default=None)
    parser.add_argument('--without', nargs='+', default=(), help='checkers that another job runs')
    parser.add_argument('--defer', action='store_true',
                        help='record a failure and leave the verdict to the last stage, which fails for every stage')
    args = parser.parse_args(argv)
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    known = [name for name, _, _ in CHECKERS]
    unknown = sorted((set(args.only or ()) | set(args.without)) - set(known))
    if unknown:
        parser.error('not a checker of this list: ' + ', '.join(unknown))
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join(
        [str(ROOT), str(ROOT / 'tests')] + [part for part in [os.environ.get('PYTHONPATH')] if part]))
    evidence = output / 'earlier-evidence.json'
    cases = json.loads(evidence.read_text())['cases'] if evidence.exists() else {}
    for name, given, extra in CHECKERS:
        if STAGE_OF.get(name, 'g2') != args.stage or (args.only is not None and name not in args.only) \
                or name in args.without:
            continue
        command = [sys.executable, str(HERE / (name + '.py')), *arguments(name, given, extra, upstream, output)]
        started = time.time()
        try:
            done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMITS.get(name, LIMIT),
                                  env=environment, cwd=str(ROOT))
            code, text = done.returncode, done.stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired as error:
            code, text = 'timeout', (error.stdout or b'').decode('utf-8', 'replace')
        seconds, good = int(time.time() - started), code == 0
        (output / (name + '.txt')).write_text(text)
        cases[name] = {'qualified': good, 'exit': code, 'seconds': seconds}
        lines = text.splitlines()
        print('::group::%s %s exit %s (%d s)' % ('PASS' if good else 'FAIL', name, code, seconds))
        print('\n'.join(lines[-8:] if good else lines[-120:]))
        print('::endgroup::', flush=True)
    failed = [name for name, row in cases.items() if not row['qualified']]
    for name, row in cases.items():
        print('EARLIER %-36s %s %4d s' % (name, 'pass' if row['qualified'] else 'FAIL exit %s' % row['exit'], row['seconds']))
    evidence.write_text(json.dumps(
        {'schema': 'necrogold-earlier-checkers-v1', 'cases': cases, 'failures': failed, 'device_test': 'not_run'},
        indent=2) + '\n')
    if failed and not args.defer:
        raise SystemExit('failed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
