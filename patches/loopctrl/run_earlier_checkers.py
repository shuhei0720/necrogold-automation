#!/usr/bin/env python3
"""Run the checkers of earlier versions on macOS, each on its own, and say which passed.

The main job of ``.github/workflows/native.yml`` names the checkers of the
newest features one by one.  The checkers below belong to earlier versions;
until TEST170 no workflow ran them.  Each still checks the product (the
Runtime's callbacks, the spool, the export, the handover of stored runs), so
they run here, one after the other on one patched upstream, and every one has
to pass.  ``patches/loopctrl/mac-cases.json`` declares the same names, and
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

A checker whose expectation a later version changed on purpose is kept only
if it was brought to the current rule; the ones that were removed, and why,
are listed in docs/plans/test170-remaining-items.md.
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
    ('check_continuous_admission', OUTPUT, ()),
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
    ('check_initial_evidence081', BOTH, ('--green-only',)),
    ('check_initial_rejection091', BOTH, ('--green-only',)),
    ('check_legacy_dispatch128', BOTH, ()),
    ('check_next_slot', OUTPUT, ()),
    ('check_ngg2', BOTH, ()),
    ('check_ngg2_rpc', BOTH, ()),
    ('check_runtime099', BOTH, ()),
    ('check_runtime110', BOTH, ()),
    ('check_runtime111', BOTH, ()),
    ('check_runtime112', BOTH, ()),
    ('check_runtime113', BOTH, ()),
    ('check_runtime114', BOTH, ()),
    ('check_runtime115', BOTH, ()),
    ('check_runtime116', BOTH, ()),
    ('check_runtime117', BOTH, ()),
    ('check_runtime118', BOTH, ()),
    ('check_runtime119', BOTH, ()),
    ('check_runtime120', BOTH, ()),
    ('check_runtime_cycle094', BOTH, ()),
    ('check_runtime_observation101', BOTH, ('--green-only',)),
    ('check_runtime_partial100', BOTH, ('--green-only',)),
    ('check_runtime_pause096', BOTH, ()),
    ('check_runtime_target_only095', BOTH, ()),
    ('check_startup092', BOTH, ('--green-only',)),
    ('check_storage_admission127', BOTH, ()),
    ('check_storage_handover128_green', BOTH, ()),
    # Reads what check_runtime116 wrote: after it.
    ('check_crossbind116', 'the exports of check_runtime116', ()),
)
STAGE_OF = {'check_baseline': 'unpatched', 'check_geometry': 'g1'}
LIMIT = 1500
# check_ngg2 builds the whole Runtime again for each of its 59 deliberate
# faults (about 40 s each on the macOS runner: 35 of them were through when
# the common limit ended the first complete run).  It has a limit of its own,
# and native.yml runs it in a job of its own (--only check_ngg2) beside the
# job of all the others (--without check_ngg2).
LIMITS = {'check_ngg2': 4800}
# These three drive the Swift Runtime against the host's real clock (a 10 ms
# begin window, a worker's 100 ms bound), so a slow moment of a shared runner
# can fail a case that the same sources pass.  One of them that fails is run
# again, at most ATTEMPTS times in all; every failed attempt keeps its output
# (NAME.attemptN.txt and the folder NAME.attemptN) and is counted in the
# evidence, and tools/release.py mac-cases names it in the release log.
HOST_TIMED = ('check_runtime117', 'check_runtime118', 'check_runtime120')
ATTEMPTS = 3


def arguments(name, given, extra, upstream, output):
    folder = output / name
    if given == BOTH:
        return [str(upstream), str(folder), *extra]
    if given == OUTPUT:
        return [str(folder), *extra]
    if given == NOTHING:
        return list(extra)
    made = output / 'check_runtime116'
    chains = sorted({path.parent.parent.parent for path in made.rglob('normal_chain_child*/*/receipt.json')})
    chain = chains[0] if chains else made / 'synthetic-runtime-exports' / 'normal_chain'
    return [str(chain), '--runtime-proof', str(made / 'runtime116-result.json'), '--output', str(output / 'crossbind116.json')]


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
        started, failed_attempts = time.time(), []
        for attempt in range(1, (ATTEMPTS if name in HOST_TIMED else 1) + 1):
            try:
                done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMITS.get(name, LIMIT),
                                      env=environment, cwd=str(ROOT))
                code, text = done.returncode, done.stdout.decode('utf-8', 'replace')
            except subprocess.TimeoutExpired as error:
                code, text = 'timeout', (error.stdout or b'').decode('utf-8', 'replace')
            if code == 0:
                break
            failed_attempts.append(code)
            (output / ('%s.attempt%d.txt' % (name, attempt))).write_text(text)
            # A failed attempt keeps its whole folder, and the next attempt
            # starts in a fresh one (a checker may require an empty folder).
            folder = output / name
            if folder.is_dir() and name in HOST_TIMED and attempt < ATTEMPTS:
                folder.rename(output / ('%s.attempt%d' % (name, attempt)))
        seconds = int(time.time() - started)
        (output / (name + '.txt')).write_text(text)
        good = code == 0
        cases[name] = {'qualified': good, 'exit': code, 'seconds': seconds, 'failed_attempts': failed_attempts}
        lines = text.splitlines()
        print('::group::%s %s exit %s (%d s%s)' % ('PASS' if good else 'FAIL', name, code, seconds,
              ', after %d failed attempt(s): %s' % (len(failed_attempts), failed_attempts) if good and failed_attempts else ''))
        print('\n'.join(lines[-8:] if good else lines[-120:]))
        print('::endgroup::', flush=True)
    failed = [name for name, row in cases.items() if not row['qualified']]
    for name, row in cases.items():
        again = len(row.get('failed_attempts') or ())
        print('EARLIER %-36s %s %4d s%s' % (name, 'pass' if row['qualified'] else 'FAIL exit %s' % row['exit'], row['seconds'],
              '  (%d failed attempt(s) before)' % again if again and row['qualified'] else ''))
    evidence.write_text(json.dumps(
        {'schema': 'necrogold-earlier-checkers-v1', 'cases': cases, 'failures': failed, 'device_test': 'not_run'},
        indent=2) + '\n')
    if failed and not args.defer:
        raise SystemExit('failed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
