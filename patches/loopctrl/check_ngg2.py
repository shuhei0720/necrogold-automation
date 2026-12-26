"""Compile production NG-G2 helpers and require executable behavior evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STRICT_PERCEPTION_FP = ['-fno-fast-math', '-ffp-contract=off']
TEST049_RUNTIME_COMMIT = 'bbdff15852cc4070392c54cc039b00d49cacd77c'
TEST049_RUNTIME_SHA256 = 'c41bc2ca168518775b73851a40ba055bc566d7c29ac13e7c4ded0573ec2e6fd9'
TEST050_RUNTIME_COMMIT = '53f722c6d925e0df5c84d377acc59b2e32cf8135'
TEST050_RUNTIME_SHA256 = '1938af7edd09a6b6689363cd9ad03d93148425e56256a2dc18bcab3b973115ab'
TEST055_RUNTIME_COMMIT = '2d77c02665c27d0e1e813c8d6bb65ec980d26b2b'
TEST055_RUNTIME_SHA256 = 'b83c19d30294228abb6aeae9a339917d3c9afde8f5a57d01b1575a2e3b76d261'
TEST058_RED_FIXTURE_COMMIT = 'd936ab92e63568f87fe37955325a1bc3bcf34493'
TEST058_RED_FIXTURE_SHA256 = '1d17bcf7a5c4c3b0eca981de7cb6f161827fcfbbcbb71be180cfdf952f5f2c10'
TEST057_RUNTIME_COMMIT = 'e72e4d1f3787ca3198d02092c87e4257cd2f2aa3'
TEST057_RUNTIME_SHA256 = '35a23af11c4d1c4419d3f59b55a6f7498c434934e4a275584063060ee76cf667'
TEST070_RUNTIME_COMMIT = '6180eacf3bec8c9ecb0e65c889339f9483ef383d'
TEST070_RUNTIME_SHA256 = 'f37ddcd1c2de303496fd7d19f8e399c512258dfac4b3075487aed6f00180ce9e'
TEST070_BOUNDARY_CASES = ('prefix', 'cancel', 'controller', 'deadline_equal')
TEST056_PERCEPTION_COMMIT = '5638dc2aa9744b73cfc5a204d17cdfe75bb9cb03'
TEST056_PERCEPTION_SHA256 = 'eda7134a56f3bc43baed5de75933de0a4d72f92da7497ea972787c4b979648c3'
EXPECTED_TEST056_MUTATIONS = frozenset(('stop-evidence-pin-priority', 'stop-evidence-selection-priority'))


EXPECTED_RUNTIME_MUTATIONS = frozenset((
    'analysis-commit',
    'analysis-owner',
    'authority-origin',
    'callback-drain',
    'capture-admission',
    'capture-failure-connection',
    'capture-failure-first',
    'capture-failure-generation',
    'capture-failure-orientation',
    'continuous-callback-drain',
    'continuous-command-id',
    'continuous-details-connection',
    'continuous-return-bookkeeping',
    'difference-reference',
    'dispatch-failure-command',
    'dispatch-failure-connection',
    'dispatch-failure-first',
    'dispatch-failure-generation',
    'dispatch-failure-query-start',
    'export-chunk-offset',
    'export-chunk-reply-current',
    'export-chunk-reply-owner',
    'export-manifest-immutable',
    'export-manifest-reply-current',
    'export-manifest-reply-owner',
    'export-parallel-build',
    'export-per-image-boundary',
    'export-retired-raw-storage',
    'export-selection-count',
    'export-stale-generation-cache',
    'export-total-boundary',
    'final-generation',
    'final-lock',
    'final-query',
    'foreground-lock',
    'fresh-old-direction-reused',
    'fresh-revalidation-disabled',
    'initial-slot-early-publication',
    'initial-slot-missing-preparation-margin',
    'legacy-pending',
    'main-admission',
    'main-clock',
    'motion-clock',
    'motion-reference',
    'motion-reference-fallback-disabled',
    'motion-reference-original-discarded',
    'motion-reference-producer-disconnected',
    'move-input',
    'observe-start-connection',
    'observe-start-placement',
    'prepare-token',
    'raster-trace',
    'stale-cleanup',
    'stale-entry',
    'target-drift-after-action',
    'target-drift-pending-action',
    'worker-analysis',
))


def native_object_flags(name, *, test049=False):
    # Match the app's per-source profile. Controller and Beat stay Debug O0.
    strict = (name == 'NG2Perception.c' or (name == 'NG2Navigation.c' and not test049)
              or name in ('NG2Ring.c', 'observe.c', 'icon.c', 'word.c'))
    return ['-O2', *STRICT_PERCEPTION_FP] if strict else ['-O0']

EXPECTED_TEST061_RUNTIME_MUTATIONS = frozenset(('recovery-actual-commit', 'recovery-records-connection', 'recovery-stale-callback'))
EXPECTED_TEST061_C_MUTATIONS = frozenset(('recovery-unsent-complete0',))
TEST061_PUBLIC_ENTRYPOINTS = ('test061RecoveryPublic',)
TEST061_PUBLIC_PASS = 'PASS production Runtime public API/TEST061 recovery and actual commit fixtures'
TEST061_NATIVE_SOURCES = frozenset(('NG2Beat.c', 'NG2Controller.c', 'NG2Navigation.c', 'NG2Perception.c'))


def test061_public_fixture_source(tests):
    """Select the shared helper declarations and only the new executable fixture."""
    marker = '// This public request is intentionally runnable'
    if tests.count(marker) != 1:
        raise ValueError('runtime_test061_public_fixture_boundary')
    fixture = (HERE / 'ngg2_recovery_tests.swift').read_text()
    calls = re.findall(r'^(test\w+)\(\)$', fixture, flags=re.MULTILINE)
    if (calls != list(TEST061_PUBLIC_ENTRYPOINTS)
        or any(fixture.count('func ' + name + '(') != 1 for name in TEST061_PUBLIC_ENTRYPOINTS)
        or 'require(' not in fixture
        or fixture.count('print("' + TEST061_PUBLIC_PASS + '")') != 1):
        raise ValueError('runtime_test061_public_fixture_body')
    return tests.split(marker)[0] + fixture


def test061_runtime_mutations():
    return {
        'recovery-actual-commit': (
            'ng2_controller_observe_at(core, scene, frame.id, frame.start, frame.end, frame.prefix, frame.stable ? 1 : 0, observeStart)',
            'ng2_controller_observe_at(core, scene, frame.id, frame.start, frame.end, frame.prefix, frame.stable ? 1 : 0, frame.end)',
            'FAIL test061_actual_commit_after_visual_deadline_rejects_all_motion_credit_moved'),
        'recovery-records-connection': (
            '"recovery": encodeRecovery(snapshot.recovery, records: snapshot.recoveryRecords)',
            '"recovery": encodeRecovery(snapshot.recovery, records: [])',
            'FAIL test061_unsent_retirement_records_actual_tick_and_frozen_old_ticket'),
        'recovery-stale-callback': (
            '        guard ownsTicket(run, command, generation: generation) else { return }',
            '        // TEST061 fault: stale callback reaches final authority hooks',
            'FAIL test061_stale_callback_skips_authority'),
    }


def test061_runtime_mutation_reds(source, sources, stage, output, extra):
    mutations = test061_runtime_mutations()
    if set(mutations) != EXPECTED_TEST061_RUNTIME_MUTATIONS:
        raise RuntimeError('runtime_test061_exact_fault_inventory_required')
    reds, hashes = {}, {}
    try:
        for label, (old, new, expected) in mutations.items():
            if source.count(old) != 1:
                raise ValueError('runtime_test061_mutation_target: ' + label)
            mutated = source.replace(old, new)
            (stage / 'NG2Runtime.swift').write_text(mutated)
            print('Runtime TEST061 mutation: ' + label, flush=True)
            result = compile_run(sources, stage / (label + '-tests'), output,
                'runtime-test061-' + label + '-mutation-red', extra, run_timeout=300, expected=expected)
            require_red(result, expected)
            reds[label] = result.stdout.strip()
            hashes[label] = hashlib.sha256(mutated.encode()).hexdigest()
    finally:
        (stage / 'NG2Runtime.swift').write_text(source)
    return {'mutation_red': reds, 'mutation_count': len(reds), 'mutation_runtime_sha256': hashes,
            'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
            'fixture_sha256': hashlib.sha256((stage / 'main.swift').read_bytes()).hexdigest(),
            'compiled': True, 'entrypoints': list(TEST061_PUBLIC_ENTRYPOINTS), 'device_test': 'not_run',
            'scope': 'only focused TEST061 public fixture against three new actual Runtime boundary faults; synthetic frames and clock'}


def test061_controller_mutation():
    return ('initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);return 1;',
            'finish(p,now,NG2_REASON_LATE);return 1;',
            'FAIL test061_unsent_deadline_complete0_reacquires')


def test061_controller_mutation_red(native, sources, stage, output, extra):
    source = (native / 'NG2Controller.c').read_text()
    old, new, expected = test061_controller_mutation()
    if source.count(old) != 1:
        raise ValueError('runtime_test061_C_mutation_target')
    original_objects = [value for value in extra if Path(str(value)).name == 'NG2Controller.o']
    if len(original_objects) != 1:
        raise ValueError('runtime_test061_single_controller_object_required')
    mutated = source.replace(old, new)
    path = stage / 'NG2Controller-test061-unsent.c'; path.write_text(mutated)
    target = stage / 'NG2Controller-test061-unsent.o'
    flags = native_object_flags('NG2Controller.c')
    built = subprocess.run(['clang', '-std=c11', *flags, '-I', str(native), '-c', str(path),
        '-o', str(target)], capture_output=True, text=True, timeout=120)
    (output / 'runtime-test061-recovery-unsent-complete0-compile.txt').write_text(built.stdout + built.stderr)
    checked(built)
    mutated_extra = [target if value == original_objects[0] else value for value in extra]
    result = compile_run(sources, stage / 'recovery-unsent-complete0-tests', output,
        'runtime-test061-recovery-unsent-complete0-mutation-red', mutated_extra, run_timeout=300, expected=expected)
    require_red(result, expected)
    return {'mutation_red': {'recovery-unsent-complete0': result.stdout.strip()},
            'mutation_C_sha256': {'recovery-unsent-complete0': hashlib.sha256(mutated.encode()).hexdigest()},
            'mutation_C_flags': flags}


def test061_mutation_reds(source, native, sources, stage, output, extra):
    report = test061_runtime_mutation_reds(source, sources, stage, output, extra)
    c_report = test061_controller_mutation_red(native, sources, stage, output, extra)
    report['mutation_red'].update(c_report['mutation_red'])
    if set(report['mutation_red']) != EXPECTED_TEST061_RUNTIME_MUTATIONS | EXPECTED_TEST061_C_MUTATIONS:
        raise RuntimeError('runtime_test061_exact_four_fault_inventory_required')
    report.update({key: value for key, value in c_report.items() if key != 'mutation_red'})
    report.update(mutation_count=len(report['mutation_red']), runtime_mutation_count=3, controller_mutation_count=1,
                  scope='only focused TEST061 public fixture against three Runtime boundary faults and one C unsent retirement fault; synthetic frames and clock')
    return report


def test061_producer_reports(stdout, output):
    tags = {'REPORT test061_recovery_unsent ': 3, 'REPORT test061_recovery_late ': 2}
    selected = {tag: [line.removeprefix(tag) for line in stdout.splitlines() if line.startswith(tag)]
                for tag in tags}
    if any(len(selected[tag]) != count for tag, count in tags.items()):
        raise RuntimeError('runtime_test061_exact_five_producer_reports_required')
    rows = [line for tag in tags for line in selected[tag]]
    def reject_nonfinite(value):
        raise ValueError('runtime_test061_nonfinite_producer: ' + value)
    reports = [json.loads(line, parse_constant=reject_nonfinite) for line in rows]
    if any(not isinstance(report, dict) or not isinstance(report.get('recovery'), dict) for report in reports):
        raise RuntimeError('runtime_test061_actual_producer_recovery_required')
    if any(type(report.get('terminal')) is not int or report['terminal'] != 1
           or type(report.get('paused')) is not int or report['paused'] != 1
           or report.get('workers_drained') is not True for report in reports):
        raise RuntimeError('runtime_test061_actual_paused_terminal_drained_producers_required')
    groups = [report['recovery'].get('records') for report in reports]
    if any(not isinstance(group, list) or any(not isinstance(record, dict) for record in group) for group in groups):
        raise RuntimeError('runtime_test061_actual_producer_records_required')
    records = [record for group in groups for record in group]
    if any(type(record.get('clock')) is not int for record in records):
        raise RuntimeError('runtime_test061_actual_producer_clock_type')
    clocks = {record['clock'] for record in records}
    snapshots = [record for record in records if isinstance(record.get('model'), dict)
                 and type(record['model'].get('period_ns')) is int and record['model']['period_ns'] > 0
                 and isinstance(record.get('samples'), list) and record['samples']]
    if not {1, 2}.issubset(clocks) or len(snapshots) < 2:
        raise RuntimeError('runtime_test061_retained_capture_and_tick_models_samples_required')
    data = ('[\n' + ',\n'.join(rows) + '\n]\n').encode()
    target = output / 'runtime-test061-recovery-reports.json'; target.write_bytes(data)
    return {'producer_reports': len(reports), 'producer_report_clocks': sorted(clocks),
            'retained_model_sample_snapshots': len(snapshots), 'producer_reports_file': target.name,
            'producer_reports_sha256': hashlib.sha256(data).hexdigest()}


def require_test061_runtime_api(source):
    beginnings = ('    private func response(_ run: NG2Run) -> [String: JSONValue] {\n',
        '    private func response(_ run: NG2Run, includeInitialRestart: Bool = false) -> [String: JSONValue] {\n')
    end = '    private func historical('
    if (sum(source.count(begin) for begin in beginnings) != 1
            or source.count('    private func response(') != 1 or source.count(end) != 1):
        raise ValueError('runtime_test061_response_api16_required')
    begin = next(value for value in beginnings if value in source)
    start, stop = source.index(begin)+len(begin), source.index(end)
    if stop <= start:
        raise ValueError('runtime_test061_response_api16_required')
    response = source[start:stop]
    if (response.count('"api_version"') != 1
        or response.count('"api_version": .string("1.98.16-ngg2")') != 1):
        raise ValueError('runtime_test061_response_api16_required')


def require_test061_green(result):
    checked(result)
    if (not result.stdout.strip().endswith(TEST061_PUBLIC_PASS) or result.stderr
        or re.search(r'(?im)^\s*skip(?:ped)?(?:\s|$)', result.stdout)):
        raise RuntimeError('runtime_test061_public_contract_missing')


def test061_native_objects(native, output):
    """Compile the actual patched app sources, independent of previous raster output."""
    sources = sorted(native.glob('NG2*.c'))
    expected = set(TEST061_NATIVE_SOURCES)
    if (native / 'NG2Ring.c').exists():
        expected.add('NG2Ring.c')
    if {source.name for source in sources} != expected:
        raise ValueError('native_C_source_set')
    if 'NG2Ring.c' in expected:
        sources += [native / 'NG2RingKernel' / name for name in ('observe.c', 'icon.c', 'word.c')]
    stage = output / 'test061-native'; stage.mkdir(exist_ok=True)
    objects, provenance = [], {}
    for source in sources:
        target = stage / (source.stem + '.o')
        flags = native_object_flags(source.name)
        built = subprocess.run(['clang', '-std=c11', *flags, '-I', str(native),
            '-c', str(source), '-o', str(target)], capture_output=True, text=True, timeout=120)
        (output / ('test061-' + source.stem + '-compile.txt')).write_text(built.stdout + built.stderr)
        checked(built)
        objects.append(target)
        provenance[source.name] = {'flags': flags, 'source': str(source),
                                  'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
    return objects, provenance


EXPECTED_RED = 'FAIL cancelled_ticket_not_sent'
# The original permits() stub was successfully compiled and produced this
# assertion Red in Actions run42332613748 / commit9995371259135f33919df7ef50d538c46d7f985d.
# Later helper signatures are inert compatibility stubs so that the expanded
# same test executable can reproduce the original first assertion.
BASELINE = '''import Foundation
enum NG2TicketGuard {
    static func permits(expectedGeneration: UInt64, currentGeneration: UInt64,
                        cancelled: Bool, ownerActive: Bool, foreground: Bool,
                        locked: Bool, now: UInt64, notBefore: UInt64,
                        deadline: UInt64) -> Bool { return true }
    static func canReleaseLease(captureWorkerDone: Bool, captureOutstanding: Bool,
                                mainOutstanding: Bool, legacyCaptures: Int) -> Bool { return false }
    static func renewsHeartbeat(keepalive: Bool = false, ownerActive: Bool, cancelled: Bool) -> Bool { return false }
    static func authoritySampleIsFresh(start: UInt64, end: UInt64, now: UInt64) -> Bool { return false }
}
'''


def checked(result):
    """Keep compiler and unexpected assertion diagnostics visible in CI logs."""
    if result.returncode:
        print(result.stdout, end='', file=sys.stderr)
        print(result.stderr, end='', file=sys.stderr)
    result.check_returncode()


def execute(source, destination, label):
    destination.mkdir(parents=True, exist_ok=True)
    staged = destination / label
    staged.mkdir(exist_ok=True)
    (staged / 'NG2Ticket.swift').write_text(source)
    shutil.copyfile(HERE / 'ngg2_ticket_tests.swift', staged / 'main.swift')
    executable = staged / 'ticket-tests'
    built = subprocess.run(['swiftc', str(staged / 'NG2Ticket.swift'),
        str(staged / 'main.swift'), '-o', str(executable)],
        capture_output=True, text=True, timeout=120)
    (destination / (label + '-compile.txt')).write_text(built.stdout + built.stderr)
    checked(built)
    result = subprocess.run([str(executable.resolve())], capture_output=True,
                            text=True, timeout=30)
    (destination / (label + '-tests.txt')).write_text(result.stdout + result.stderr)
    return result


def require_red(result, expected=EXPECTED_RED):
    lines = result.stdout.strip().splitlines()
    if result.returncode != 1 or not lines or lines[-1] != expected or result.stderr:
        print(result.stdout, end='', file=sys.stderr)
        print(result.stderr, end='', file=sys.stderr)
        raise RuntimeError('compiled_behavioral_red_not_observed')


# A deliberately broken build (a label that ends in -mutation-red) runs every
# case in one process and must fail at one line: the assertion that is expected
# to detect its fault.  The Runtime fixture stages its walking scenarios
# against the host's real clock and against the order in which its threads
# happen to run, so such a run can stop earlier, at a line that has nothing to
# do with the fault.  Seen on the shared macOS runner, each time with the 52
# cases of the unbroken product passing in the same run:
#   FAIL fixture_current_move_not_late_before_admission   (TEST170: 4428191 and
#     the first release rehearsal; a staged MOVE has 10 ms before its deadline)
#   FAIL continuous_revalidation_two_MOVED_then_replacement   (TEST171, the
#     release run of cc49143: the staged MOVE was withdrawn before the
#     fixture had held its ticket, and the replacement it waits for never came)
# and on a loaded Linux machine a third line of the same scenario,
#   FAIL continuous_revalidation_actual_detail_producer   (5 of 60 runs).
# A run that stopped somewhere else did not show whether the fault is
# detected.  It is run again, at most OFF_TARGET_ATTEMPTS times in all; every
# such stop is reported (OFF-TARGET ...), every attempt that is run again keeps
# its output (LABEL-tests.attemptN.txt), and only the last attempt is judged.
# No line is named: the rule is the expected line itself.
#
# What stays as it was: a broken build is a red only when a run of it ends at
# exactly its expected line.  A run that passes, that ends with an error of
# the runner, that does not end with a failure line or that does not end
# within its time limit is not run again and fails the check at once.
# What it gives up:
# - a broken build that fails at another assertion used to fail the check at
#   once and now fails it after three such runs;
# - a broken build that reaches its expected line only in some runs is a red
#   when one of three runs does (before: when the first run does);
# - one broken build can take three times its time limit.  When that adds up
#   to more than the job allows, the job fails; it does not pass.
# What a red does not prove, now as before: that the fault was the reason.
# Where the expected line is itself a line of a staged scenario
# (continuous-details-connection expects ..._actual_detail_producer), a stop
# of the staging ends at the same line.  That build cannot pass the assertion
# either way (it removes the details the assertion counts).
# The unbroken product is not run again: its 52 cases run one per process and
# get no second attempt, so a product whose dispatch became slow, or whose
# staged scenario really stops, still fails there.
# A broken build that is run without saying what it is judged by is refused
# (it would get one run without anybody noticing); expected=None says that it
# is judged by something else than one line, and gets one run.
OFF_TARGET_ATTEMPTS = 3
OFF_TARGET_LABEL = '-mutation-red'
NO_EXPECTED_LINE_GIVEN = object()


def off_target_stop(result, expected):
    lines = result.stdout.strip().splitlines()
    return (result.returncode == 1 and not result.stderr and bool(lines)
            and lines[-1].startswith('FAIL ') and lines[-1] != expected)


def compile_run(sources, executable, output, label, extra=(), *, run_timeout=60, expected=NO_EXPECTED_LINE_GIVEN):
    broken = label.endswith(OFF_TARGET_LABEL)
    if expected is NO_EXPECTED_LINE_GIVEN:
        if broken:
            raise ValueError('broken_build_without_expected_line')
        expected = None
    built = subprocess.run(['swiftc', *map(str, sources), *map(str, extra), '-o', str(executable)],
                           capture_output=True, text=True, timeout=180)
    (output / (label + '-compile.txt')).write_text(built.stdout + built.stderr)
    checked(built)
    attempts = OFF_TARGET_ATTEMPTS if expected is not None and broken else 1
    for attempt in range(1, attempts + 1):
        result = subprocess.run([str(executable.resolve())], capture_output=True, text=True, timeout=run_timeout)
        (output / (label + '-tests.txt')).write_text(result.stdout + result.stderr)
        if attempts == 1 or not off_target_stop(result, expected):
            break
        again = attempt < attempts
        if again:
            (output / ('%s-tests.attempt%d.txt' % (label, attempt))).write_text(result.stdout + result.stderr)
        print('OFF-TARGET %s attempt %d of %d stopped at %s, not at %s; %s'
              % (label, attempt, attempts, result.stdout.strip().splitlines()[-1], expected,
                 'run again' if again else 'not run again'), flush=True)
    return result


# The whole fixture's closing line; a case passes only when its process reaches it.
RUNTIME_PASS = ('PASS production Runtime public API/capture/raster/real C/main-input/watchdog/drain integration; '
                'UIKit/XCTest/daemon faked')
CASE_TIMEOUT = 300
# Cases that test a rule a later general rule replaced run on a second binary,
# built from the earlier-rules layer copy of the core that tests/native_layers.py
# makes (their assertions are unchanged). TEST054 original motion reference: the
# latest before/after pair it needs to be UNKNOWN is read as MOVED by the
# TEST142 general motion rules.
EARLIER_LAYER_SOURCE = 'NG2Navigation.c'
EARLIER_LAYER_CASES = ('testOriginalMotionReferencePixelProof', 'testOriginalMotionReferenceCallbacksPublic')
EARLIER_LAYER_NAME = 'earlier motion rules (tests/native_layers.py copy of NG2Navigation.c)'


def runtime_case_names(tests):
    block = re.search(r'^let ngg2Cases = \[\n(.*?)^\]\n', tests, flags=re.MULTILINE | re.DOTALL)
    names = re.findall(r'"(\w+)"', block.group(1)) if block else []
    # Code only: string literals are kept, comments are dropped. Every guard
    # names a listed case and every listed case has a guard; a guard that is not
    # listed would be skipped silently by every per-case process.
    code = re.sub(r'("(?:\\.|[^"\\\n])*")|//[^\n]*|/\*.*?\*/', lambda found: found.group(1) or '',
                  tests, flags=re.DOTALL)
    calls = code.count('runsCase(') - code.count('func runsCase(')
    guards = re.findall(r'(?<!func )runsCase\("(\w+)"\)', code)
    if not names or len(set(names)) != len(names) or len(guards) != calls or set(guards) != set(names):
        raise ValueError('runtime_case_inventory: unlisted=%s unguarded=%s' % (
            sorted(set(guards) - set(names)), sorted(set(names) - set(guards))))
    return tuple(names)


# The argument that makes the fixture's main thread slow before it admits a
# staged MOVE (TEST174): the order that a slow runner produced once must not
# decide a case, so every case that stages a MOVE itself runs that way as well.
SLOW_HOST = 'slow-host'


def slow_host_cases(tests):
    """The cases that admit a staged MOVE themselves: the names of the guard before each such line."""
    names, found = (), set()
    for line in tests.splitlines():
        names = tuple(re.findall(r'runsCase\("(\w+)"\)', line)) or names
        if 'admitFirstFixtureMove(' in line:
            found.update(names)
    return tuple(name for name in runtime_case_names(tests) if name in found)


def earlier_rules_extra(folder, native, output, extra):
    """The link arguments with the one C object built from the layer copy."""
    sys.path.insert(0, str(HERE.parents[1]))
    try:
        from tests.native_layers import earlier_rules_core
    finally:
        sys.path.pop(0)
    layer = earlier_rules_core(native)
    stem = Path(EARLIER_LAYER_SOURCE).stem
    target = folder / (stem + '-earlier-rules.o')
    built = subprocess.run(['clang', '-std=c11', *native_object_flags(EARLIER_LAYER_SOURCE), '-I', str(layer),
        '-c', str(layer / EARLIER_LAYER_SOURCE), '-o', str(target)], capture_output=True, text=True, timeout=120)
    (output / 'runtime-earlier-rules-compile.txt').write_text(built.stdout + built.stderr)
    checked(built)
    original = [value for value in extra if Path(str(value)).name == stem + '.o']
    if len(original) != 1:
        raise ValueError('runtime_case_layer_single_object_required')
    (output / 'runtime-earlier-rules-layer.json').write_text(json.dumps({'layer': EARLIER_LAYER_NAME,
        'source': EARLIER_LAYER_SOURCE, 'cases': list(EARLIER_LAYER_CASES),
        'source_sha256': hashlib.sha256((layer / EARLIER_LAYER_SOURCE).read_bytes()).hexdigest()}, indent=2) + '\n')
    return [target if value == original[0] else value for value in extra]


def layer_executable(sources, executable, native, output, extra):
    """The same Swift sources, linked against the earlier-rules layer."""
    layered = executable.parent / (executable.name + '-earlier-rules')
    built = subprocess.run(['swiftc', *map(str, sources),
        *map(str, earlier_rules_extra(executable.parent, native, output, extra)), '-o', str(layered)],
        capture_output=True, text=True, timeout=180)
    (output / 'runtime-earlier-rules-swift-compile.txt').write_text(built.stdout + built.stderr)
    checked(built)
    return layered


def run_runtime_cases(sources, executable, native, output, extra, names):
    """Run every case in its own process and name all that fail."""
    built = subprocess.run(['swiftc', *map(str, sources), *map(str, extra), '-o', str(executable)],
                           capture_output=True, text=True, timeout=180)
    (output / 'runtime-production-green-compile.txt').write_text(built.stdout + built.stderr)
    checked(built)
    unknown = set(EARLIER_LAYER_CASES) - set(names)
    if unknown:
        raise ValueError('runtime_case_layer_unknown: ' + ', '.join(sorted(unknown)))
    layered = layer_executable(sources, executable, native, output, extra)
    fixture, = [Path(str(path)) for path in sources if Path(str(path)).name == 'main.swift']
    runs = [(case,) for case in names] + [(case, SLOW_HOST) for case in slow_host_cases(fixture.read_text())]
    failed, outputs = [], []
    for arguments in runs:
        case = arguments[0]
        earlier = case in EARLIER_LAYER_CASES
        program = layered if earlier else executable
        label = ''.join(' [%s]' % text for text in (*arguments[1:], *([EARLIER_LAYER_NAME] if earlier else [])))
        try:
            result = subprocess.run([str(program.resolve()), *arguments], capture_output=True, text=True,
                                    errors='replace', timeout=CASE_TIMEOUT)
            stdout, stderr, returncode = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as expired:
            stdout, stderr = (value.decode(errors='replace') if isinstance(value, bytes) else (value or '')
                              for value in (expired.stdout, expired.stderr))
            returncode = 'timeout'
        (output / ('runtime-case-' + '-'.join(arguments) + '-tests.txt')).write_text(stdout + stderr)
        if not arguments[1:]:
            outputs.append(stdout)      # the reports of the green run are counted; the slow run repeats them
        lines = stdout.splitlines()
        passed = returncode == 0 and not stderr and bool(lines) and lines[-1] == RUNTIME_PASS
        detail = '' if passed else ' returncode=%s %s' % (returncode,
            next((line for line in reversed(lines) if line.startswith('FAIL ')), '')
            or (stderr.strip().splitlines() or [''])[-1][:300])
        print('CASE %s %s%s%s' % (case, 'PASS' if passed else 'FAIL', label, detail), flush=True)
        if not passed:
            failed.append(' '.join(arguments))
    (output / 'runtime-production-green-tests.txt').write_text(''.join(outputs))
    if failed:
        raise RuntimeError('runtime_cases_failed %d/%d: %s' % (len(failed), len(runs), ', '.join(failed)))
    return subprocess.CompletedProcess([str(executable)], 0, RUNTIME_PASS + '\n' + ''.join(outputs), '')


def test051_public_fixture_source(tests):
    prefix_marker = '// TEST051 MANIFEST FIXTURE END.\n'
    begin, end = '// TEST051 PUBLIC FIXTURES BEGIN.\n', '// TEST051 PUBLIC FIXTURES END.\n'
    if any(tests.count(marker) != 1 for marker in (prefix_marker, begin, end)):
        raise ValueError('runtime_test051_public_fixture_boundary')
    return (tests.split(prefix_marker)[0]+prefix_marker+tests.split(begin)[1].split(end)[0]+
        '\ntestContinuousRevalidationCallbacksPublic()\ntestPagedResultsPublic()\n'
        'print("PASS production Runtime public API/TEST051 continuous callback and bounded image export fixtures")\n')


def test052_public_fixture_source(tests):
    prefix_marker = '// TEST051 MANIFEST FIXTURE END.\n'
    markers = ('// TEST051 PUBLIC FIXTURES BEGIN.\n', '// TEST051 PUBLIC FIXTURES END.\n',
               '// TEST052 PUBLIC FIXTURES BEGIN.\n', '// TEST052 PUBLIC FIXTURES END.\n')
    if any(tests.count(marker) != 1 for marker in (prefix_marker, *markers)):
        raise ValueError('runtime_test052_public_fixture_boundary')
    return (tests.split(prefix_marker)[0]+prefix_marker+
        tests.split(markers[0])[1].split(markers[1])[0]+
        tests.split(markers[2])[1].split(markers[3])[0]+
        '\ntestTargetDriftPlannerProof()\ntestTargetDriftRevalidationCallbacksPublic()\n'
        'print("PASS production Runtime public API/TEST052 reason8 target drift and original callback ownership fixtures")\n')


def test053_public_fixture_source(tests):
    prefix_marker = '// TEST051 MANIFEST FIXTURE END.\n'
    begin, end = '// TEST053 PUBLIC FIXTURES BEGIN.\n', '// TEST053 PUBLIC FIXTURES END.\n'
    if any(tests.count(marker) != 1 for marker in (prefix_marker, begin, end)):
        raise ValueError('runtime_test053_public_fixture_boundary')
    return (tests.split(prefix_marker)[0]+prefix_marker+tests.split(begin)[1].split(end)[0]+
        '\ntestStartupRemotePixelProof()\ntestInitialSlotPreparationPublic()\n'
        'print("PASS production Runtime public API/TEST053 frozen initial slot, measured authority preparation and original-window rejection fixtures")\n')



def test054_public_fixture_source(tests):
    prefix_marker = '// TEST051 MANIFEST FIXTURE END.\n'
    markers = ('// TEST051 PUBLIC FIXTURES BEGIN.\n', '// TEST051 PUBLIC FIXTURES END.\n',
               '// TEST054 PUBLIC FIXTURES BEGIN.\n', '// TEST054 PUBLIC FIXTURES END.\n')
    if any(tests.count(marker) != 1 for marker in (prefix_marker, *markers)):
        raise ValueError('runtime_test054_public_fixture_boundary')
    return (tests.split(prefix_marker)[0]+prefix_marker+
        tests.split(markers[0])[1].split(markers[1])[0]+
        tests.split(markers[2])[1].split(markers[3])[0]+
        '\ntestOriginalMotionReferencePixelProof()\ntestOriginalMotionReferenceCallbacksPublic()\n'
        'print("PASS production Runtime public API/TEST054 bounded original motion reference and connected diagnostics fixtures")\n')


def test055_public_fixture_source(tests):
    prefix_marker = '// TEST051 MANIFEST FIXTURE END.\n'
    markers = ('// TEST051 PUBLIC FIXTURES BEGIN.\n', '// TEST051 PUBLIC FIXTURES END.\n',
               '// TEST055 PUBLIC FIXTURES BEGIN.\n', '// TEST055 PUBLIC FIXTURES END.\n')
    if any(tests.count(marker) != 1 for marker in (prefix_marker, *markers)):
        raise ValueError('runtime_test055_public_fixture_boundary')
    return (tests.split(prefix_marker)[0]+prefix_marker+
        tests.split(markers[0])[1].split(markers[1])[0]+
        tests.split(markers[2])[1].split(markers[3])[0]+
        '\ntestFreshRevalidationPixelProof()\ntestFreshRevalidationCallbacksPublic()\n'
        'print("PASS production Runtime public API/TEST055 latest Decision, original window, callback ownership and actual diagnostics fixtures")\n')


def test056_public_fixture_source(tests):
    prefix = '// TEST051 MANIFEST FIXTURE END.\n'
    markers = ('// TEST051 PUBLIC FIXTURES BEGIN.\n', '// TEST051 PUBLIC FIXTURES END.\n',
               '// TEST056 PUBLIC FIXTURES BEGIN.\n', '// TEST056 PUBLIC FIXTURES END.\n')
    if any(tests.count(marker) != 1 for marker in (prefix, *markers)):
        raise ValueError('runtime_test056_public_fixture_boundary')
    return (tests.split(prefix)[0]+prefix+
        tests.split(markers[0])[1].split(markers[1])[0]+
        tests.split(markers[2])[1].split(markers[3])[0]+
        '\ntestStopEvidenceRetentionPublic()\n')


def test058_public_fixture_source(tests, *, baseline=False):
    marker = '// This public request is intentionally runnable'
    if tests.count(marker) != 1:
        raise ValueError('runtime_test058_public_fixture_boundary')
    if baseline:
        tests = subprocess.check_output(['git','show',TEST058_RED_FIXTURE_COMMIT+
            ':patches/loopctrl/ngg2_runtime_tests.swift'],cwd=HERE).decode()
        fixture = subprocess.check_output(['git','show',TEST058_RED_FIXTURE_COMMIT+
            ':patches/loopctrl/ngg2_dispatch_preparation_tests.swift'],cwd=HERE).decode()
    else:
        fixture = (HERE/'ngg2_dispatch_preparation_tests.swift').read_text()
    if not fixture.strip() or fixture.count('test058PreparedContinuousDeadlinePublic()') != 2:
        raise ValueError('runtime_test058_public_fixture_body')
    combined = tests.split(marker)[0] + fixture
    if baseline and hashlib.sha256(combined.encode()).hexdigest() != TEST058_RED_FIXTURE_SHA256:
        raise ValueError('runtime_test058_observed_red_fixture_hash')
    return test058_baseline_release_barrier(test058_baseline_capture_clock_barrier(combined)) if baseline else combined


def test070_public_fixture_source(tests, *, baseline=False):
    marker = '// This public request is intentionally runnable'
    fixture = (HERE/'ngg2_dispatch070_tests.swift').read_text()
    if tests.count(marker) != 1 or fixture.count('func test070DeferredEvidenceDispatchPublic()') != 1:
        raise ValueError('runtime_test070_public_fixture_boundary')
    declarations = ''
    calls = '\ntest070DeferredEvidenceDispatchPublic()\n'
    if not baseline:
        old_fixture = (HERE/'ngg2_dispatch_preparation_tests.swift').read_text()
        old_runner = '\ntest058PreparedContinuousDeadlinePublic()\n'
        if old_fixture.count(old_runner) != 1:
            raise ValueError('runtime_test070_old_boundary_fixture_body')
        declarations = old_fixture.split(old_runner)[0]
        for case in TEST070_BOUNDARY_CASES:
            calls += ('test058PreparedContinuousCase('+json.dumps(case)+')\n'
                'print("PASS TEST070 selected old boundary '+case+'")\n')
        calls += ('test058EveryPreparationIdentityField()\n'
            'print("PASS TEST070 selected old preparation identity matrix")\n')
    return (tests.split(marker)[0]+declarations+fixture+calls+
        'print("PASS TEST070 deferred evidence public Runtime deadline boundary")\n')


def test070_entrypoint_calls(*, baseline=False):
    return (['test070DeferredEvidenceDispatchPublic()'] if baseline else
        ['test070DeferredEvidenceDispatchPublic()',
         *['test058PreparedContinuousCase('+json.dumps(case)+')' for case in TEST070_BOUNDARY_CASES],
         'test058EveryPreparationIdentityField()'])


def test070_baseline_retention_seam():
    source = subprocess.check_output(['git','show',TEST070_RUNTIME_COMMIT+
        ':patches/loopctrl/ngg2/NG2Runtime.swift'], cwd=HERE).decode()
    if hashlib.sha256(source.encode()).hexdigest() != TEST070_RUNTIME_SHA256:
        raise ValueError('runtime_test070_fixed_baseline_hash')
    # The only baseline instrumentation exposes the actual image retention
    # operation outside its lock. It changes no production work or authority.
    changes = (
        ('    static var beforeDueDispatch: ((UInt64) -> Void)?\n',
         '    static var beforeDueDispatch: ((UInt64) -> Void)?\n'
         '    static var beforeEvidenceRetention: ((UInt64) -> Void)?\n'),
        ('        run.lock.ng2Locked {\n            var required = Set<UInt64>()\n',
         '        #if NG2_RUNTIME_HOST_TEST\n'
         '        NG2RuntimeTestHooks.beforeEvidenceRetention?(s.current_command_id)\n'
         '        #endif\n'
         '        run.lock.ng2Locked {\n            var required = Set<UInt64>()\n'))
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('runtime_test070_baseline_retention_seam')
        source = source.replace(old, new)
    # Version metadata is the only non-HOST change to this fixed baseline.
    source = source.replace('"api_version": .string("1.98.15-ngg2")',
        '"api_version": .string("1.98.16-ngg2")')
    return source


def test058_baseline_capture_clock_barrier(source):
    """Keep the fixed fixture's clock on its one intended changed capture.

    Older frames may already be queued for observe when the capture boundary
    arms. Neither these frames nor a second request may consume its 5.017ms.
    """
    changes = (
        ('    var actualObserveEnd: UInt64 = 0\n',
         '    var actualObserveEnd: UInt64 = 0\n    var expectedObserveEnd: UInt64 = 0\n'),
        ('        if armedObservation {\n',
         '        if armedObservation && NG2Fake.virtualClock() >= expectedObserveEnd {\n'),
        ('                NG2Fake.advance(captureStart-now)\n',
         '                NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests+1; NG2Fake.lock.unlock()\n'
         '                stateLock.lock(); expectedObserveEnd = deadline-observedRemainder; stateLock.unlock()\n'
         '                NG2Fake.advance(captureStart-now)\n'))
    if 'var expectedObserveEnd:' in source:
        raise ValueError('runtime_test058_baseline_capture_clock_reinjection')
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('runtime_test058_baseline_capture_clock_anchor')
        source = source.replace(old, new)
    return source


def test058_baseline_release_barrier(source):
    """Wait for the fixed old Runtime's callback publication before releasing it.

    The original observed Red source is hashed before this HOST harness-only
    insertion. No production source, timing value or assertion is replaced.
    """
    anchor = '    NG2Fake.releaseTicket(replacement)\n'
    barrier = '''    pump("test058_baseline_replacement_callback_is_held_before_release") {
        NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
        return NG2Fake.heldTickets[replacement] != nil
    }
'''
    if source.count(anchor) != 1 or 'test058_baseline_replacement_callback_is_held_before_release' in source:
        raise ValueError('runtime_test058_baseline_release_barrier_anchor')
    return source.replace(anchor, barrier+anchor)


def test058_shop_fixture_source(tests):
    marker = '// This public request is intentionally runnable'
    if tests.count(marker) != 1:
        raise ValueError('runtime_test058_shop_fixture_boundary')
    fixture = (HERE/'ngg2_shop_world_tests.swift').read_text()
    if fixture.count('func testShopWorld058Public()') != 1:
        raise ValueError('runtime_test058_shop_fixture_body')
    return tests.split(marker)[0] + fixture + '\ntestShopWorld058Public()\n'


def test056_host_fixture_seam(source, fixture_runtime_source):
    """Add identical HOST-only fixture setup, preserving the old pin/selection bytes."""
    blocks = []
    for label, indent in (('METHOD', '    '), ('SNAPSHOT', '        ')):
        begin = indent+'// TEST056 HOST '+label+' BEGIN.\n'
        end = indent+'// TEST056 HOST '+label+' END.\n'
        if fixture_runtime_source.count(begin) != 1 or fixture_runtime_source.count(end) != 1:
            raise ValueError('runtime_test056_fixture_seam_boundary')
        start, finish = fixture_runtime_source.index(begin), fixture_runtime_source.index(end)+len(end)
        if start >= finish:
            raise ValueError('runtime_test056_fixture_seam_order')
        blocks.append(fixture_runtime_source[start:finish])
    declarations = (
        'count = events.withUnsafeMutableBufferPointer { ng2_controller_events(core, $0.baseAddress, $0.count) }',
        'changeCount = changes.withUnsafeMutableBufferPointer { ng2_controller_scene_changes(core, $0.baseAddress, $0.count) }')
    source_markers = ['// TEST056 HOST '+label+' '+edge+'.'
                      for label in ('METHOD', 'SNAPSHOT') for edge in ('BEGIN', 'END')]
    if any(marker in source for marker in source_markers):
        if any(source.count(marker) != 1 for marker in source_markers) or any(source.count(block) != 1 for block in blocks):
            raise ValueError('runtime_test056_fixture_seam_existing')
        for block in blocks:
            source = source.replace(block, '', 1)
        for declaration in declarations:
            source = source.replace('var '+declaration, 'let '+declaration)
    original = source
    selection_start = source.index('    private func selectedExportFrames(')
    selection_end = source.index('    private func imageMetadata(', selection_start)
    split_pin = '    private func retainEvidenceLocked('
    legacy_pin = '        run.lock.ng2Locked {\n            var required = Set<UInt64>()'
    pin_start = source.index(split_pin if split_pin in source else legacy_pin)
    pin_end = source.index('    private func controllerReport(' if split_pin in source
        else '        let encoded = events.', pin_start)
    old_selection, old_pin = source[selection_start:selection_end], source[pin_start:pin_end]
    for declaration in declarations:
        if source.count('let '+declaration) != 1:
            raise ValueError('runtime_test056_fixture_seam_count')
        source = source.replace('let '+declaration, 'var '+declaration)
    snapshot_anchor = ('        let snapshot = NG2ControllerSnapshot(status: s,'
                       if split_pin in source else legacy_pin)
    for anchor, block in zip(('    static var testFrameStride:', snapshot_anchor), blocks):
        if source.count(anchor) != 1:
            raise ValueError('runtime_test056_fixture_seam_anchor')
        source = source.replace(anchor, block+anchor, 1)
    if source.count(old_selection) != 1 or source.count(old_pin) != 1:
        raise ValueError('runtime_test056_old_pin_selection_bytes_changed')
    restored = source
    for block in blocks:
        restored = restored.replace(block, '', 1)
    for declaration in declarations:
        restored = restored.replace('var '+declaration, 'let '+declaration)
    if restored != original:
        raise ValueError('runtime_test056_nonfixture_bytes_changed')
    return source


def test056_runtime_mutation_reds(source, sources, stage, output, extra, tests):
    mutations = {
        'stop-evidence-pin-priority': (
            '            let priority = priorityCaptureIDs(run)',
            '            let priority = [run.terminalCaptureID, run.found?.id, run.initial?.id].compactMap { $0 }',
            'FAIL stop_evidence_latest_scene_comparisons_survive_pin_saturation'),
        'stop-evidence-selection-priority': (
            '        let priority = needed.compactMap { available[$0] }',
            '        let priority = [run.images.last, run.found, run.initial].compactMap { $0 }',
            'FAIL stop_evidence_latest_comparisons_precede_selection_and_4MiB_budget'),
    }
    if set(mutations) != EXPECTED_TEST056_MUTATIONS:
        raise RuntimeError('runtime_exact_two_test056_fault_inventory_required')
    reds, hashes = {}, {}
    (stage/'main.swift').write_text(test056_public_fixture_source(tests))
    try:
        for label, (old, new, expected) in mutations.items():
            if source.count(old) != 1:
                raise ValueError('runtime_test056_mutation_target: '+label)
            mutated = source.replace(old, new)
            (stage/'NG2Runtime.swift').write_text(mutated)
            print('Runtime mutation: '+label, flush=True)
            result = compile_run(sources, stage/(label+'-tests'), output,
                'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
            require_red(result, expected); reds[label] = result.stdout.strip()
            hashes[label] = hashlib.sha256(mutated.encode()).hexdigest()
            print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
    finally:
        (stage/'NG2Runtime.swift').write_text(source)
        (stage/'main.swift').write_text(tests)
    return reds, hashes


def api_contract(upstream, output):
    stage = output / 'api'; stage.mkdir(exist_ok=True)
    server = (upstream / 'LoopCtrlKit/JSONRPCServer.swift').read_text()
    begin = '// NG-G2 BEGIN authenticated owner projection (tested verbatim).'
    end = '// NG-G2 END authenticated owner projection.'
    if server.count(begin) != 1 or server.count(end) != 1:
        raise ValueError('owner_projection_boundary')
    helper = server[server.index(begin):server.index(end)+len(end)]
    types = (upstream / 'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2: raise ValueError('rpc_types_boundary')
    (stage / 'RPCTypes.swift').write_text(types[0])
    (stage / 'NG2AuthenticatedOwner.swift').write_text('import Foundation\n'+helper+'\n')
    shutil.copyfile(HERE / 'ngg2_api_tests.swift', stage / 'main.swift')
    sources = [stage / 'RPCTypes.swift', stage / 'NG2AuthenticatedOwner.swift', stage / 'main.swift']
    green = compile_run(sources, stage / 'api-tests', output, 'api-production-green')
    checked(green)
    if not green.stdout.startswith('PASS 22 production authenticated owner projection contracts;') or green.stderr:
        raise RuntimeError('api_production_contract_missing')
    old = 'native["_necro_owner"] = .string(owner)'
    if helper.count(old) != 1: raise ValueError('api_mutation_target')
    (stage / 'NG2AuthenticatedOwner.swift').write_text('import Foundation\n'+helper.replace(old, '// owner projection removed')+'\n')
    # Judged by the start of its failure line, not by one line: one run.
    red = compile_run(sources, stage / 'api-mutated-tests', output, 'api-mutation-red', expected=None)
    if red.returncode != 1 or 'FAIL authenticated_owner_' not in red.stdout or red.stderr:
        raise RuntimeError('api_mutation_red_missing')
    return {'production_green': green.stdout.strip(), 'mutation_red': red.stdout.strip(), 'compiled': True}


def raster_contract(upstream, output, *, expect_red=False, expect_native_red=False):
    output.mkdir(parents=True, exist_ok=True)
    stage = output / 'raster'; stage.mkdir(exist_ok=True)
    native = HERE / 'ngg2' if expect_red or expect_native_red else upstream / 'LoopCtrlUITests'
    objects = []
    expected = {'NG2Beat.c', 'NG2Controller.c', 'NG2Navigation.c', 'NG2Perception.c'}
    if (native/'NG2Ring.c').exists():
        expected.add('NG2Ring.c')
    if {path.name for path in native.glob('NG2*.c')} != expected:
        raise ValueError('native_C_source_set')
    native_sources = sorted(native.glob('NG2*.c'))
    if 'NG2Ring.c' in expected:
        ring = native/'NG2RingKernel'
        if not ring.is_dir() and native.resolve() == (HERE/'ngg2').resolve():
            ring = HERE.parents[1]/'tools'/'ring_native'
        native_sources += [ring/name for name in ('observe.c', 'icon.c', 'word.c')]
    for source in native_sources:
        stem = source.stem if source.name.startswith('NG2') else 'NG2RingKernel_' + source.stem
        target = stage / (stem + '.o')
        result = subprocess.run(['clang', '-std=c11', *native_object_flags(source.name),
                                '-I', str(native), '-c', str(source), '-o', str(target)],
                                capture_output=True, text=True, timeout=120)
        (output / (source.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
        checked(result); objects.append(target)
    if len(objects) != (8 if 'NG2Ring.c' in expected else 4): raise ValueError('native_C_source_set')
    source = (native / 'NG2Raster.swift').read_text()
    (stage / 'NG2Raster.swift').write_text(source)
    reference = (HERE / 'ngg2_raster_reference.swift').read_text()
    frozen = reference[reference.index('import Foundation\n'):].replace('enum NG2RasterReference', 'enum NG2Raster')
    if hashlib.sha256(frozen.encode()).hexdigest() != '2c526132b673fa26a0b18390eee24cf76fe19756a7c24906fb0ad17b58e1a3b7':
        raise ValueError('raster_frozen_reference_hash')
    (stage / 'NG2RasterReference.swift').write_text(reference)
    shutil.copyfile(HERE / 'ngg2_raster_tests.swift', stage / 'main.swift')
    sources = [stage / 'NG2Raster.swift', stage / 'NG2RasterReference.swift', stage / 'main.swift']
    # Only this Raster executable replaces the Perception object with a renamed
    # implementation and a thin call-count wrapper. Runtime keeps the four
    # original production NG2*.o objects, without the spy or any global counter.
    (stage/'NG2RasterHost.h').write_text('#include "NG2Core.h"\nvoid ng2_raster_spy_reset(void);\nuint64_t ng2_raster_spy_calls(void);\n')
    spy_objects = []
    for path,target,flags in [(native/'NG2Perception.c',stage/'perception-native.o',
            ['-Dng2_orient_rgba=ng2_orient_rgba_real']),
            (HERE/'ngg2_raster_spy.c',stage/'orientation-spy.o',[])]:
        built = subprocess.run(['clang','-std=c11','-O2',
            *(STRICT_PERCEPTION_FP if path.name == 'NG2Perception.c' else []),'-I',str(native),*flags,
            '-c',str(path),'-o',str(target)],capture_output=True,text=True,timeout=120)
        (output/(target.stem+'-compile.txt')).write_text(built.stdout+built.stderr)
        checked(built);spy_objects.append(target)
    extra = ['-D','NG2_RASTER_HOST_TEST','-Xcc','-I'+str(native),'-import-objc-header',stage/'NG2RasterHost.h',
             *[o for o in objects if o.name!='NG2Perception.o'],*spy_objects]
    label = ('raster-baseline-red' if expect_red else
             'raster-native-baseline-red' if expect_native_red else 'raster-production-green')
    green = compile_run(sources, stage / 'raster-tests', output, label, extra, run_timeout=180)
    if expect_red:
        require_red(green, 'FAIL orientation_1_identity_avoids_pixel_copy actual=6 expected=0')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'returncode': 1,
                'scope': 'public normalizeProfiled with unchanged pixel loop and real copy accounting'}
    if expect_native_red:
        require_red(green,'FAIL orientation_8_uses_native_C actual=0 expected=1')
        detailed = subprocess.run([str((stage/'raster-tests').resolve()),'--decode-failure-contract'],
            capture_output=True,text=True,timeout=30)
        (output/'raster-detailed-baseline-red-tests.txt').write_text(detailed.stdout+detailed.stderr)
        require_red(detailed,'FAIL detailed_empty_failure_stage_and_code')
        return {'baseline_red':green.stdout.strip(),'detailed_baseline_red':detailed.stdout.strip(),
                'compiled':True,'returncode':1,'scope':'public native-call spy and executable typed decode stub'}
    checked(green)
    # macOS hosted arm runners can emit this unavailable accelerator notice
    # during real ImageIO JPEG work. Retain it in evidence, allow only this
    # exact line, and still reject every other stderr diagnostic.
    warnings = green.stderr.strip().splitlines()
    if (not green.stdout.startswith('PASS production CoreGraphics')
        or any(line != 'IOServiceMatchingfailed for: AppleM2ScalerParavirtDriver' for line in warnings)):
        raise RuntimeError('raster_production_contract_missing')
    perception = (native/'NG2Perception.c').read_text()
    old = 'case 6:sx=y;sy=height-1-x;break;'
    if perception.count(old)!=1:raise ValueError('raster_C_orientation_mutation_target')
    mutation_source=stage/'perception-mutation.c'
    mutation_source.write_text(perception.replace(old,'case 6:sx=y;sy=x;break;'))
    original_spy_object=(stage/'perception-native.o').read_bytes()
    try:
        built=subprocess.run(['clang','-std=c11','-O2',*STRICT_PERCEPTION_FP,'-I',str(native),
            '-Dng2_orient_rgba=ng2_orient_rgba_real','-c',str(mutation_source),
            '-o',str(stage/'perception-native.o')],capture_output=True,text=True,timeout=120)
        (output/'raster-C-orientation-mutation-compile.txt').write_text(built.stdout+built.stderr)
        checked(built)
        red=compile_run(sources,stage/'raster-mutated-tests',output,'raster-mutation-red',extra,run_timeout=180, expected='FAIL orientation_6_asymmetric_pixels')
        require_red(red,'FAIL orientation_6_asymmetric_pixels')
    finally:
        (stage/'perception-native.o').write_bytes(original_spy_object)
    old = '        if orientation != 1 {\n'
    if source.count(old) != 1: raise ValueError('raster_identity_mutation_target')
    (stage / 'NG2Raster.swift').write_text(source.replace(old, '        if true {\n'))
    identity_red = compile_run(sources, stage / 'raster-identity-tests', output,
        'raster-identity-mutation-red', extra, run_timeout=180, expected='FAIL orientation_1_identity_avoids_pixel_copy actual=6 expected=0')
    require_red(identity_red, 'FAIL orientation_1_identity_avoids_pixel_copy actual=6 expected=0')
    begin='// NG-G2 BEGIN native orientation integer copy.'
    end='// NG-G2 END native orientation integer copy.'
    if source.count(begin)!=1 or source.count(end)!=1:raise ValueError('raster_native_copy_boundary')
    copy_start=source.rfind('\n',0,source.index(begin))+1
    copy_end=source.index('\n',source.index(end))+1
    old_loop=reference[reference.index('        original.withUnsafeBytes { source in\n'):
                       reference.index('        if orientedWidth == outputWidth')]
    old_loop=''.join('    '+line for line in old_loop.splitlines(keepends=True))
    old_loop+='            copyPixels = UInt64(orientedWidth * orientedHeight)\n'
    (stage/'NG2Raster.swift').write_text(source[:copy_start]+old_loop+source[copy_end:])
    backend_red=compile_run(sources,stage/'raster-backend-tests',output,
        'raster-native-backend-mutation-red',extra,run_timeout=180, expected='FAIL orientation_8_uses_native_C actual=0 expected=1')
    require_red(backend_red,'FAIL orientation_8_uses_native_C actual=0 expected=1')
    return {'production_green': green.stdout.strip(), 'mutation_red': red.stdout.strip(),
            'identity_mutation_red': identity_red.stdout.strip(),
            'native_backend_mutation_red':backend_red.stdout.strip(),
            'environment_warnings': warnings, 'compiled': True}


def perception_profile_contract(upstream, output, *, compiler='clang'):
    """Apple Clang compares complete outputs, using the unchanged O0 reference."""
    stage = output / 'perception-profile'; stage.mkdir(exist_ok=True)
    native = upstream / 'LoopCtrlUITests'
    reference_object = stage / 'reference.o'
    renames = ['-Dng2_analyze_rgba=ref_ng2_analyze_rgba',
               '-Dng2_fingerprint_changed=ref_ng2_fingerprint_changed',
               '-Dng2_orient_rgba=ref_ng2_orient_rgba',
               # Later public entry points: renamed only so both objects link.
               '-Dng2_analyze_irregular_rgba=ref_ng2_analyze_irregular_rgba',
               '-Dng2_crack_scan_rgba=ref_ng2_crack_scan_rgba']
    reference_command = [compiler, '-std=c11', '-O0', '-I', str(native), *renames,
                         '-c', str(native/'NG2Perception.c'), '-o', str(reference_object)]
    built = subprocess.run(reference_command, capture_output=True, text=True, timeout=120)
    (output/'perception-profile-reference-compile.txt').write_text(built.stdout+built.stderr)
    checked(built)
    production_object = output/'raster/NG2Perception.o'
    if not production_object.is_file():
        raise ValueError('perception_profile_production_object_missing')

    def run(label, object_path, reference_path=reference_object):
        executable = stage/(label+'-tests')
        command = [compiler, '-std=c11', '-O2', *STRICT_PERCEPTION_FP,
            '-Wall', '-Wextra', '-Werror', '-pedantic', '-I', str(native), '-I', str(HERE),
            str(HERE/'ngg2_perception_profile_tests.c'), str(HERE/'ngg2_runtime_scene_fixtures.c'),
            str(reference_path), str(object_path), '-lm', '-o', str(executable)]
        built = subprocess.run(command, capture_output=True, text=True, timeout=120)
        (output/('perception-profile-'+label+'-compile.txt')).write_text(built.stdout+built.stderr)
        checked(built)
        result = subprocess.run([str(executable.resolve())], capture_output=True, text=True, timeout=120)
        (output/('perception-profile-'+label+'-tests.txt')).write_text(result.stdout+result.stderr)
        return result

    green = run('production-green', production_object)
    checked(green)
    if not green.stdout.startswith('PASS strict O2 perception matches unchanged O0;') or green.stderr:
        raise RuntimeError('perception_profile_production_contract_missing')
    # A one-field difference exercises the whole-Scene comparison, even while
    # basic state and movement thresholds remain unchanged. Runtime's four
    # production objects are never overwritten by this profile-only mutant.
    original = (native/'NG2Perception.c').read_text()
    old = 'out->gold_peak=(int32_t)peak;'
    if original.count(old) != 1:
        raise ValueError('perception_profile_whole_scene_mutation_target')
    mutation_source = stage/'perception-mutated.c'
    mutation_source.write_text(original.replace(old, 'out->gold_peak=(int32_t)peak+1;'))
    mutation_object = stage/'perception-mutated.o'
    built = subprocess.run([compiler, '-std=c11', '-O2', *STRICT_PERCEPTION_FP,
        '-I', str(native), '-c', str(mutation_source), '-o', str(mutation_object)],
        capture_output=True, text=True, timeout=120)
    (output/'perception-profile-whole-scene-mutation-compile.txt').write_text(built.stdout+built.stderr)
    checked(built)
    red = run('whole-scene-mutation-red', mutation_object)
    require_red(red, 'FAIL strict_O2_and_unchanged_O0_entire_scene_bytes')
    # The known-colour expectations must reject the TEST056 floor boundary even
    # when its O0/O2 outputs agree exactly. TEST057's classifier has changed
    # since, so the fault is that boundary put back into the current tile
    # classifier (ng2_tiles) rather than the whole frozen TEST056 file, whose
    # hash is still recorded as the origin of the fault.
    baseline = subprocess.check_output(['git', 'show', TEST056_PERCEPTION_COMMIT+
        ':patches/loopctrl/ngg2/NG2Perception.c'], cwd=HERE)
    if hashlib.sha256(baseline).hexdigest() != TEST056_PERCEPTION_SHA256:
        raise ValueError('test057_fixed_perception_baseline_hash')
    boundary = '55*r<=100*b+155'
    head, marker, tiles = original.partition('static void ng2_tiles(')
    if (not marker or tiles.split('\nstatic ', 1)[0].count(boundary) != 1
            or boundary.encode() in baseline):
        raise ValueError('test057_floor_boundary_mutation_target')
    baseline_source = stage/'perception-test056-floor-boundary.c'
    baseline_source.write_text(head + marker + tiles.replace(boundary, '55*r<=100*b', 1))
    baseline_objects = []
    for label, flags in (('o0', ['-O0', *renames]),
                         ('strict-o2', ['-O2', *STRICT_PERCEPTION_FP])):
        target = stage/('test056-baseline-'+label+'.o')
        built = subprocess.run([compiler, '-std=c11', *flags, '-I', str(native),
            '-c', str(baseline_source), '-o', str(target)],
            capture_output=True, text=True, timeout=120)
        (output/('perception-test056-baseline-'+label+'-compile.txt')).write_text(built.stdout+built.stderr)
        checked(built); baseline_objects.append(target)
    baseline_red = run('test057-fixed-colour-baseline-red', baseline_objects[1], baseline_objects[0])
    require_red(baseline_red, 'FAIL profile_floor_quantization_known_tile')
    return {'production_green': green.stdout.strip(), 'mutation_red': red.stdout.strip(),
            'test057_baseline_red': baseline_red.stdout.strip(),
            'test057_baseline_returncode': baseline_red.returncode,
            'test057_baseline_stderr': baseline_red.stderr,
            'test057_baseline_commit': TEST056_PERCEPTION_COMMIT,
            'test057_baseline_sha256': TEST056_PERCEPTION_SHA256,
            'test057_floor_boundary_reintroduced_in_current_source': True,
            'compiled': True, 'reference_flags': ['-O0'],
            'optimized_flags': ['-O2', *STRICT_PERCEPTION_FP],
            'compiler': subprocess.check_output([compiler, '--version'], text=True, timeout=30).strip(),
            'architecture': platform.machine(),
            'source_sha256': hashlib.sha256((native/'NG2Perception.c').read_bytes()).hexdigest(),
            'test_source_sha256': {name: hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                for name in ('ngg2_perception_profile_tests.c', 'ngg2_runtime_scene_fixtures.c',
                             'ngg2_runtime_scene_fixtures.h')},
            'scope': 'same production C file, unchanged O0 and strict O2 complete synthetic Scene/RGBA output parity'}


def navigation_profile_contract(upstream, output, *, compiler='clang'):
    """Compare whole Navigation outputs and static scores with untouched O0."""
    stage = output/'navigation-profile'; stage.mkdir(exist_ok=True)
    native = upstream/'LoopCtrlUITests'
    probe = HERE/'ngg2_navigation_profile_tests.c'
    base = [compiler, '-std=c99', '-Wall', '-Wextra', '-Werror', '-pedantic', '-I', str(native)]
    reference_object = stage/'reference.o'
    static_object = stage/'strict-static-probes.o'
    commands = {
        'reference': [*base, '-O0', '-DNG2_NAVIGATION_PROFILE_WRAPPER=1',
            '-DNG2_PROFILE_REFERENCE=1', '-c', str(probe), '-o', str(reference_object)],
        'static-probes': [*base, '-O2', *STRICT_PERCEPTION_FP,
            '-DNG2_NAVIGATION_PROFILE_WRAPPER=1', '-c', str(probe), '-o', str(static_object)],
    }
    for label, command in commands.items():
        built = subprocess.run(command, capture_output=True, text=True, timeout=120)
        (output/('navigation-profile-'+label+'-compile.txt')).write_text(built.stdout+built.stderr)
        checked(built)
    production_object = output/'raster/NG2Navigation.o'
    if not production_object.is_file():
        raise ValueError('navigation_profile_production_object_missing')

    def run(label, object_path):
        executable = stage/(label+'-tests')
        command = [*base, '-O0', str(probe), str(reference_object), str(static_object),
            str(object_path), '-lm', '-o', str(executable)]
        built = subprocess.run(command, capture_output=True, text=True, timeout=120)
        (output/('navigation-profile-'+label+'-compile.txt')).write_text(built.stdout+built.stderr)
        checked(built)
        result = subprocess.run([str(executable.resolve())], capture_output=True, text=True, timeout=120)
        (output/('navigation-profile-'+label+'-tests.txt')).write_text(result.stdout+result.stderr)
        return result

    green = run('production-green', production_object)
    checked(green)
    if not green.stdout.startswith('PASS strict O2 Navigation matches unchanged O0;') or green.stderr:
        raise RuntimeError('navigation_profile_production_contract_missing')
    source = (native/'NG2Navigation.c').read_text()
    old = 'out->target_y=y;'
    if source.count(old) != 1:
        raise ValueError('navigation_profile_whole_decision_mutation_target')
    mutation_source = stage/'NG2Navigation-mutated.c'
    mutation_source.write_text(source.replace(old, 'out->target_y=y+1;'))
    mutation_object = stage/'navigation-mutated.o'
    built = subprocess.run([*base, '-O2', *STRICT_PERCEPTION_FP,
        '-c', str(mutation_source), '-o', str(mutation_object)], capture_output=True, text=True, timeout=120)
    (output/'navigation-profile-whole-decision-mutation-compile.txt').write_text(built.stdout+built.stderr)
    checked(built)
    red = run('whole-decision-mutation-red', mutation_object)
    require_red(red, 'FAIL strict_O2_and_unchanged_O0_entire_Decision_bytes')
    return {'production_green': green.stdout.strip(), 'mutation_red': red.stdout.strip(),
            'compiled': True, 'reference_flags': ['-O0'],
            'optimized_flags': ['-O2', *STRICT_PERCEPTION_FP],
            'compiler': subprocess.check_output([compiler, '--version'], text=True, timeout=30).strip(),
            'architecture': platform.machine(),
            'source_sha256': hashlib.sha256((native/'NG2Navigation.c').read_bytes()).hexdigest(),
            'test_source_sha256': hashlib.sha256(probe.read_bytes()).hexdigest(),
            'compile_commands': commands,
            'scope': 'actual production strict Navigation public API, unchanged O0, complete views/73-score bytes/Motion/Decision/Entrance/boundary and input parity'}


def runtime_contract(upstream, output, *, expect_capture_red=False, expect_dispatch_red=False, expect_observe_red=False, expect_manifest_red=False, baseline_native=None, public051_only=False, new051_mutations_only=False, selected_mutations=None, public052_only=False, new052_mutations_only=False, public053_only=False, new053_mutations_only=False, public054_only=False, new054_mutations_only=False, public055_only=False, new055_mutations_only=False, expect_evidence_red=False, public056_only=False, new056_mutations_only=False, expect_preparation_red=False, public058_only=False, public058_shop_only=False, green_only=False, new058_mutations_only=False, public061_only=False, new061_mutations_only=False, public070_only=False, expect_retention_red=False, native_objects=None):
    stage = output / 'runtime'; stage.mkdir(exist_ok=True)
    native = HERE/'ngg2' if expect_capture_red or expect_dispatch_red or expect_observe_red or expect_manifest_red else upstream / 'LoopCtrlUITests'
    if baseline_native is not None:
        native = baseline_native
    (stage / 'NG2RuntimeFixture.h').write_text('#include "NG2Core.h"\n#include "NG2Controller.h"\n'
        + ('#include "NG2Ring.h"\n' if (native/'NG2Ring.h').is_file() else '')
        + '#include "ngg2_runtime_scene_fixtures.h"\nvoid ng2_test_pause(uint8_t *, size_t);\n')
    (stage / 'fixture.c').write_text('''#include "NG2Core.h"
#include "NG2Templates.h"
#include <string.h>
void ng2_test_pause(uint8_t *out,size_t length) {
    const NG2Template *t=&ng2_template_continue; int x,y;
    if(!out||length!=896u*414u*4u)return;
    memset(out,0,length);
    for(size_t i=3;i<length;i+=4)out[i]=255;
    for(y=0;y<t->h;++y)for(x=0;x<t->w;++x)
        if((t->mask[y*((t->w+7)/8)+x/8]>>(7-x%8))&1) {
            size_t p=((t->y+y)*896u+t->x+x)*4u;
            out[p]=out[p+1]=out[p+2]=255;
        }
}
''')
    built = subprocess.run(['clang', '-std=c11', '-O2', '-I', str(native), '-c', str(stage/'fixture.c'),
                            '-o', str(stage/'fixture.o')], capture_output=True, text=True, timeout=60)
    (output/'runtime-fixture-compile.txt').write_text(built.stdout+built.stderr); checked(built)
    scene_object = stage/'scene-fixtures.o'
    fixture_build = subprocess.run(['clang', '-std=c11', '-O2', '-I', str(native),
        '-c', str(HERE/'ngg2_runtime_scene_fixtures.c'), '-o', str(scene_object)],
        capture_output=True, text=True, timeout=60)
    (output/'runtime-scene-fixtures-compile.txt').write_text(fixture_build.stdout+fixture_build.stderr)
    checked(fixture_build)
    shutil.copyfile(HERE/'ngg2_runtime_fakes.swift', stage/'Fakes.swift')
    shutil.copyfile(HERE/'ngg2_runtime_tests.swift', stage/'main.swift')
    source = (native/'NG2Runtime.swift').read_text()
    if public070_only or expect_retention_red:
        (stage/'main.swift').write_text(test070_public_fixture_source(
            (HERE/'ngg2_runtime_tests.swift').read_text(), baseline=expect_retention_red))
        if expect_retention_red:
            source = test070_baseline_retention_seam()
    if public061_only or new061_mutations_only:
        (stage/'main.swift').write_text(test061_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if expect_preparation_red or public058_only or new058_mutations_only:
        (stage/'main.swift').write_text(test058_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text(), baseline=expect_preparation_red))
    if public058_shop_only:
        (stage/'main.swift').write_text(test058_shop_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if public051_only or new051_mutations_only:
        (stage/'main.swift').write_text(test051_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if public052_only or new052_mutations_only:
        (stage/'main.swift').write_text(test052_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if public053_only or new053_mutations_only:
        (stage/'main.swift').write_text(test053_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if public054_only or new054_mutations_only:
        (stage/'main.swift').write_text(test054_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if public055_only or new055_mutations_only:
        (stage/'main.swift').write_text(test055_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if expect_evidence_red or public056_only or new056_mutations_only:
        (stage/'main.swift').write_text(test056_public_fixture_source((HERE/'ngg2_runtime_tests.swift').read_text()))
    if expect_preparation_red:
        source = subprocess.check_output(['git', 'show', TEST057_RUNTIME_COMMIT+
            ':patches/loopctrl/ngg2/NG2Runtime.swift'], cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest() != TEST057_RUNTIME_SHA256:
            raise ValueError('runtime_test058_fixed_baseline_hash')
    if expect_evidence_red:
        source = subprocess.check_output(['git', 'show', TEST055_RUNTIME_COMMIT+
            ':patches/loopctrl/ngg2/NG2Runtime.swift'], cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest() != TEST055_RUNTIME_SHA256:
            raise ValueError('runtime_stop_evidence_baseline_source_hash')
        source = test056_host_fixture_seam(source, (HERE/'ngg2/NG2Runtime.swift').read_text())
    if expect_manifest_red:
        source = subprocess.check_output(['git', 'show', TEST050_RUNTIME_COMMIT+
            ':patches/loopctrl/ngg2/NG2Runtime.swift'], cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest() != TEST050_RUNTIME_SHA256:
            raise ValueError('runtime_manifest_baseline_source_hash')
        tests = (HERE/'ngg2_runtime_tests.swift').read_text()
        marker = '// TEST051 MANIFEST FIXTURE END.\n'
        if tests.count(marker) != 1:
            raise ValueError('runtime_manifest_baseline_boundary')
        (stage/'main.swift').write_text(tests.split(marker)[0]+marker+
            'testPagedResultsManifestPublicBaseline()\n')
    if expect_capture_red:
        baseline = '31b428bab258b7a1a3d948379c0b2e55d9dd9e24'
        source = subprocess.check_output(['git','show',baseline+':patches/loopctrl/ngg2/NG2Runtime.swift'],cwd=HERE).decode()
        fakes = subprocess.check_output(['git','show',baseline+':patches/loopctrl/ngg2_runtime_fakes.swift'],cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest()!='5d99106b8ba08af2dc867a137b8dd2f112d16e0595676b5d06002f37859b8c93':
            raise ValueError('runtime_failure_baseline_source_hash')
        if hashlib.sha256(fakes.encode()).hexdigest()!='d73f682ee7b2f12287658b5c67cd404c942df185477f750f8e9937c819060116':
            raise ValueError('runtime_failure_baseline_fakes_hash')
        # Current source defines a shared walking-fixture helper that is not
        # called by this historical nil-capture baseline. Keep that declaration
        # compilable with the hash-checked original fake; the inert extension
        # changes neither its capture behavior nor the fixed production bytes.
        (stage/'Fakes.swift').write_text(fakes+'\nextension NG2Fake { static func useFixedCaptureClock() {} }\n')
        tests = (HERE/'ngg2_runtime_tests.swift').read_text()
        marker = '// TEST047 RUNTIME FAILURE BASELINE END.\n'
        if tests.count(marker)!=1:raise ValueError('runtime_failure_baseline_boundary')
        (stage/'main.swift').write_text(tests.split(marker)[0]+marker)
    if expect_dispatch_red:
        baseline = '20912df2efd2f84245e02464baf5c4a177799cb4'
        source = subprocess.check_output(['git','show',baseline+':patches/loopctrl/ngg2/NG2Runtime.swift'],cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest()!='c11fd45d52f5884f71b5ef29ec4b3692b72570e4bca448fff9fc640254bab09f':
            raise ValueError('runtime_dispatch_baseline_source_hash')
        marker = '// TEST048 RUNTIME DISPATCH BASELINE END.\n'
        tests = (HERE/'ngg2_runtime_tests.swift').read_text()
        if tests.count(marker)!=1:raise ValueError('runtime_dispatch_baseline_boundary')
        (stage/'main.swift').write_text(tests.split(marker)[0]+marker)
    if expect_observe_red:
        # The source bytes are fixed in Git, even after the app producer changes.
        # New fixture hooks remain unused by this exact previous Runtime.
        source = subprocess.check_output(['git', 'show', TEST049_RUNTIME_COMMIT+
            ':patches/loopctrl/ngg2/NG2Runtime.swift'], cwd=HERE).decode()
        if hashlib.sha256(source.encode()).hexdigest() != TEST049_RUNTIME_SHA256:
            raise ValueError('runtime_observe_baseline_source_hash')
        tests = (HERE/'ngg2_runtime_tests.swift').read_text()
        marker = '// TEST050 OBSERVE FIXTURE END.\n'
        if tests.count(marker) != 1:
            raise ValueError('runtime_observe_baseline_boundary')
        (stage/'main.swift').write_text(tests.split(marker)[0]+marker+
            'testObserveStartAtCommittedCBoundary()\n')
    (stage/'NG2Runtime.swift').write_text(source)
    sources = [output/'api/RPCTypes.swift', native/'NG2Ticket.swift', native/'NG2Raster.swift',
               stage/'Fakes.swift', stage/'NG2Runtime.swift', stage/'main.swift']
    if 'NG2CycleWire' in source:
        sources[3:3] = [native/name for name in ('NG2CycleWire.swift', 'NG2CycleSpool.swift', 'NG2CycleExport.swift')]
    objects = (list(native_objects) if native_objects is not None else sorted((output/'raster').glob('NG2*.o'))) + [stage/'fixture.o', scene_object]
    extra = ['-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I'+str(native), '-Xcc', '-I'+str(HERE), '-import-objc-header', stage/'NG2RuntimeFixture.h', *objects]
    if expect_capture_red:
        # Fixed TEST047 predates afterWatchdogCheck. Its selected fixture does
        # not use the later owner fence; preserve its original Runtime bytes.
        extra += ['-D', 'NG2_RUNTIME_LEGACY_CAPTURE_BASELINE']
    if public058_only or new058_mutations_only or public070_only:
        extra += ['-D', 'NG2_PREPARATION_TEST058_GREEN']
    if new061_mutations_only:
        return test061_mutation_reds(source, native, sources, stage, output, extra)
    if new058_mutations_only:
        mutations={
            'preparation-reuse-disabled': ('        if let reusable { return reusable }',
                '        if let reusable, false { return reusable }',
                'FAIL MISSING_prepared_continuous_reissue_sends_within_original_frozen_deadline'),
            'preparation-json-before-dispatch': ('                    cache(run, observedStatus)',
                '                    cache(run, observedStatus)\n                    flushReport(run)',
                'FAIL test058_full_JSON_waits_until_timed_callback_has_entered_main')}
        reds,hashes={},{}
        try:
            for label,(old,new,expected) in mutations.items():
                if source.count(old)!=1:raise ValueError('runtime_test058_mutation_target: '+label)
                mutated=source.replace(old,new)
                (stage/'NG2Runtime.swift').write_text(mutated)
                result=compile_run(sources,stage/(label+'-tests'),output,
                    'runtime-'+label+'-mutation-red',extra,run_timeout=180, expected=expected)
                require_red(result,expected)
                reds[label]=result.stdout.strip();hashes[label]=hashlib.sha256(mutated.encode()).hexdigest()
        finally:
            (stage/'NG2Runtime.swift').write_text(source)
        if set(reds)!=set(mutations):raise RuntimeError('runtime_test058_exact_two_faults_required')
        return {'mutation_red':reds,'mutation_count':2,'mutation_runtime_sha256':hashes,
                'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'compiled':True,
                'device_test':'not_run','scope':'actual Runtime qualified preparation reuse and diagnostic priority faults; synthetic timing'}
    # The unreduced fixture on unreplaced sources is the Green over every case:
    # one process per case, so every failing case is named at once.
    full_fixture = ((stage/'main.swift').read_bytes() == (HERE/'ngg2_runtime_tests.swift').read_bytes()
        and not any((expect_capture_red, expect_dispatch_red, expect_observe_red, expect_manifest_red,
                     expect_retention_red, expect_evidence_red, expect_preparation_red)))
    if public054_only or new054_mutations_only:
        # The whole fixture is the TEST054 pair, which tests the earlier rules.
        extra = earlier_rules_extra(stage, native, output, extra)
    green = run_runtime_cases(sources, stage/'runtime-tests', native, output, extra,
        runtime_case_names((stage/'main.swift').read_text())) if full_fixture else compile_run(
        sources, stage/'runtime-tests', output,
        'runtime-test070-retention-baseline-red' if expect_retention_red else
        'runtime-preparation-baseline-red' if expect_preparation_red else
        'runtime-stop-evidence-baseline-red' if expect_evidence_red else
        'runtime-manifest-baseline-red' if expect_manifest_red else
        'runtime-observe-baseline-red' if expect_observe_red else
        'runtime-dispatch-baseline-red' if expect_dispatch_red else
        'runtime-failure-baseline-red' if expect_capture_red else 'runtime-production-green', extra, run_timeout=300 if public058_shop_only or public061_only else 120)
    if expect_retention_red:
        require_red(green, 'FAIL MISSING_test070_due_reissue_prepares_before_evidence_retention')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'device_test': 'not_run',
                'source_commit': TEST070_RUNTIME_COMMIT, 'source_sha256': TEST070_RUNTIME_SHA256,
                'host_instrumented_source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'fixture_sha256': hashlib.sha256((stage/'main.swift').read_bytes()).hexdigest(),
                'entrypoint_calls': test070_entrypoint_calls(baseline=True), 'boundary_cases': [],
                'scope': 'fixed Runtime with HOST-only retention cost seam; actual C and synthetic capture/clock'}
    if public070_only:
        checked(green)
        old_passes = [line for line in green.stdout.splitlines() if line.startswith('PASS TEST070 selected old ')]
        expected_passes = ['PASS TEST070 selected old boundary '+case for case in TEST070_BOUNDARY_CASES]
        expected_passes.append('PASS TEST070 selected old preparation identity matrix')
        if (not green.stdout.strip().endswith('PASS TEST070 deferred evidence public Runtime deadline boundary')
            or old_passes != expected_passes or green.stderr):
            raise RuntimeError('runtime_test070_retention_contract_missing')
        return {'production_green': green.stdout.strip(), 'compiled': True, 'device_test': 'not_run',
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'fixture_sha256': hashlib.sha256((stage/'main.swift').read_bytes()).hexdigest(),
                'entrypoint_calls': test070_entrypoint_calls(),
                'boundary_cases': list(TEST070_BOUNDARY_CASES), 'preparation_identity_matrix': True,
                'scope': 'focused public Runtime preparation, diagnostic retention and frozen dispatch boundary'}
    if public061_only:
        require_test061_green(green)
        return {'production_green': green.stdout.strip(), 'compiled': True, 'device_test': 'not_run',
                'fixture_sha256': hashlib.sha256((stage/'main.swift').read_bytes()).hexdigest(),
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'entrypoints': list(TEST061_PUBLIC_ENTRYPOINTS),
                **test061_producer_reports(green.stdout, output),
                'scope': 'focused public Runtime/actual patched C recovery and commit-clock fixtures; synthetic frames and clock'}
    if expect_preparation_red:
        require_red(green, 'FAIL MISSING_prepared_continuous_reissue_sends_within_original_frozen_deadline')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'returncode': green.returncode,
                'stderr': green.stderr, 'source_commit': TEST057_RUNTIME_COMMIT,
                'source_sha256': TEST057_RUNTIME_SHA256,
                'fixture_sha256': hashlib.sha256((stage/'main.swift').read_bytes()).hexdigest(),
                'original_observed_fixture_sha256': TEST058_RED_FIXTURE_SHA256,
                'host_release_barrier': True,
                'host_capture_clock_barrier': True,
                'scope': 'fixed unchanged TEST057 Runtime/native sources; public synthetic lead-in and received057 timing intervals; not complete device replay'}
    if public058_shop_only:
        checked(green)
        if not green.stdout.strip().endswith('PASS production Runtime public API/TEST058 independent synthetic shop world16') or green.stderr:
            raise RuntimeError('runtime_test058_shop_contract_missing')
        tag='REPORT test058_shop '
        rows=[line.removeprefix(tag) for line in green.stdout.splitlines() if line.startswith(tag)]
        reports=[json.loads(line) for line in rows]
        expected={'N-W':(4,3),'N-I':(4,3),'E-W':(4,3),'E-I':(4,3),'S-W':(4,3),'S-I':(4,3),
                  'W-W':(4,3),'W-I':(4,3),'DN':(7,5),'DE':(7,5),'DS':(7,5),'DW':(7,5),
                  'PF':(4,3),'PA':(0,0),'CA':(0,0),'UN':(1,1)}
        if len(reports)!=16 or len({r['case_id'] for r in reports})!=16:
            raise RuntimeError('runtime_test058_exact_sixteen_world_records_required')
        actual={r['case_id']:(len(r['world']['operations']),r['world']['moves']) for r in reports}
        if actual!=expected:
            raise RuntimeError('runtime_test058_world_records_do_not_match_frozen_cases')
        data=('[\n'+',\n'.join(rows)+'\n]\n').encode()
        (output/'runtime-test058-shop-reports.json').write_bytes(data)
        return {'production_green':green.stdout.strip(),'compiled':True,'device_test':'not_run',
                'world_reports':16,'world_case_ids':list(expected),
                'world_reports_sha256':hashlib.sha256(data).hexdigest(),
                'scope':'independent synthetic world consumes gestures; actual C/Runtime; not real game E2E'}
    if public058_only:
        checked(green)
        if not green.stdout.strip().endswith('PASS TEST058 prepared continuous deadline public baseline') or green.stderr:
            raise RuntimeError('runtime_test058_preparation_contract_missing')
        return {'production_green': green.stdout.strip(), 'compiled': True, 'device_test': 'not_run',
                'scope': 'public synthetic current Runtime/real C qualified reissue deadline fixture'}
    if expect_evidence_red:
        require_red(green, 'FAIL stop_evidence_latest_scene_comparisons_survive_pin_saturation')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'returncode': 1,
                'stderr': green.stderr, 'source_commit': TEST055_RUNTIME_COMMIT,
                'source_sha256': TEST055_RUNTIME_SHA256,
                'host_fixture_source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'old_pin_selection_bytes_unchanged': True,
                'scope': 'Fixed TEST055 Runtime with identical HOST-only retained-raster/synthetic diagnostic snapshot setup; real cache retention and PNG export; no controller decision or game progress asserted'}
    if expect_manifest_red:
        require_red(green, 'FAIL MISSING_paged_results_manifest')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'returncode': 1,
                'stderr': green.stderr, 'source_commit': TEST050_RUNTIME_COMMIT,
                'source_sha256': TEST050_RUNTIME_SHA256,
                'scope': 'fixed TEST050 Runtime, real C, public terminal/drained manifest request; no new C detail dependency'}
    if expect_observe_red:
        require_red(green, 'FAIL MISSING_observe_start_ns')
        return {'baseline_red': green.stdout.strip(), 'compiled': True, 'returncode': 1,
                'stderr': green.stderr, 'source_commit': TEST049_RUNTIME_COMMIT,
                'source_sha256': TEST049_RUNTIME_SHA256,
                'scope': 'fixed TEST049 Runtime, real C, public committed capture/results with independent C-boundary clock'}
    if expect_dispatch_red:
        require_red(green,'FAIL move_foreground_prepared_before_final_callback_is_offered')
        return {'baseline_red':green.stdout.strip(),'compiled':True,'returncode':1,
                'scope':'fixed TEST047 production Runtime, real C and public held MOVE callback'}
    if expect_capture_red:
        require_red(green,'FAIL capture_failure_actual_nil_reply_is_reported')
        return {'baseline_red':green.stdout.strip(),'compiled':True,'returncode':1,
                'scope':'previous production Runtime and public nil-reply results fixture'}
    checked(green)
    if not green.stdout.startswith('PASS production Runtime public API/') or green.stderr:
        raise RuntimeError('runtime_production_contract_missing')
    if green_only:
        return {'production_green':green.stdout.strip(), 'compiled':True, 'device_test':'not_run',
                'green_only':True, 'scope':'all existing public Runtime fixtures; named mutations not run in this lane'}
    reference_reports = [json.loads(line.removeprefix('REPORT test054_native '))
        for line in green.stdout.splitlines() if line.startswith('REPORT test054_native ')]
    reference_reports_digest = None
    if reference_reports:
        encoded_reports = (json.dumps(reference_reports, indent=2)+'\n').encode()
        (output/'runtime-test054-native-reports.json').write_bytes(encoded_reports)
        reference_reports_digest = hashlib.sha256(encoded_reports).hexdigest()
    fresh_report_lines = [line.removeprefix('REPORT test055_native ')
        for line in green.stdout.splitlines() if line.startswith('REPORT test055_native ')]
    fresh_reports = [json.loads(line) for line in fresh_report_lines]
    fresh_reports_digest = None
    if fresh_reports:
        # Preserve every producer JSON object's exact stdout bytes in the array.
        encoded_reports = ('[\n'+',\n'.join(fresh_report_lines)+'\n]\n').encode()
        (output/'runtime-test055-native-reports.json').write_bytes(encoded_reports)
        fresh_reports_digest = hashlib.sha256(encoded_reports).hexdigest()
    if (public055_only or new055_mutations_only) and len(fresh_reports) != 2:
        raise RuntimeError('runtime_test055_two_actual_native_reports_missing')
    if public056_only:
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'scope': 'Synthetic latest diagnostic snapshot through production cache retention, legacy/paged PNG bytes, original export bounds; no game progress asserted'}
    if new056_mutations_only:
        evidence_reds, evidence_hashes = test056_runtime_mutation_reds(
            source, sources, stage, output, extra, (HERE/'ngg2_runtime_tests.swift').read_text())
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'mutation_red': evidence_reds, 'test056_mutation_count': len(evidence_reds),
                'test056_mutation_runtime_sha256': evidence_hashes, 'mutation_selection': 'test056_only',
                'scope': 'Production diagnostic pin and selection faults detected independently with synthetic snapshots; no game progress asserted'}
    if public055_only:
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'test055_controller_sha256': hashlib.sha256((native/'NG2Controller.c').read_bytes()).hexdigest(),
                'test055_actual_native_report_count': len(fresh_reports),
                'test055_actual_native_reports_sha256': fresh_reports_digest,
                'scope': 'TEST055 procedural PNG/Raster/production C latest LEFT DIRT choice, actual callback orders and fresh AX, original slot, lease/drain/pinned export; cancelled after ACK, no future game progress asserted'}
    if public051_only:
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'scope': 'TEST051 production Runtime public revalidation/callback/drain and paged image producer contracts'}
    if public052_only:
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'controller_sha256': hashlib.sha256((native/'NG2Controller.c').read_bytes()).hexdigest(),
                'scope': 'TEST052 real Perception/Navigation reason8 target drift, public Runtime callback/lease/drain contracts'}
    if public053_only:
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'controller_sha256': hashlib.sha256((native/'NG2Controller.c').read_bytes()).hexdigest(),
                'scope': 'TEST053 actual first-slot arming, three remote changes, AX/main costs, original ticket and slow-AX rejection with full callback drain'}
    if public054_only:
        if len(reference_reports) != 3:
            raise RuntimeError('runtime_test054_three_actual_native_reports_missing')
        return {'production_green': green.stdout.strip(), 'compiled': True,
                'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                'controller_sha256': hashlib.sha256((native/'NG2Controller.c').read_bytes()).hexdigest(),
                'actual_native_report_count': len(reference_reports),
                'actual_native_reports_sha256': reference_reports_digest,
                'scope': 'TEST054 real PNG/Raster/C original-reference fallback, public status/results diagnostics, goods priority and actual callback isolation/drain'}
    all_tests = (HERE/'ngg2_runtime_tests.swift').read_text()
    new_calls = '\ntestContinuousRevalidationCallbacksPublic()\ntestPagedResultsPublic()\n'
    target_calls = 'testTargetDriftPlannerProof()\ntestTargetDriftRevalidationCallbacksPublic()\n'
    startup_calls = 'testStartupRemotePixelProof()\ntestInitialSlotPreparationPublic()\n'
    reference_calls = 'testOriginalMotionReferencePixelProof()\ntestOriginalMotionReferenceCallbacksPublic()\n'
    fresh_calls = 'testFreshRevalidationPixelProof()\ntestFreshRevalidationCallbacksPublic()\n'
    evidence_calls = 'testStopEvidenceRetentionPublic()\n'
    if all_tests.count(new_calls) != 1 or all_tests.count(target_calls) != 1 or all_tests.count(startup_calls) != 1 or all_tests.count(reference_calls) != 1 or all_tests.count(fresh_calls) != 1:
        raise ValueError('runtime_test051_public_calls_boundary')
    if selected_mutations is not None:
        if selected_mutations != 'stale-entry':
            raise ValueError('runtime_selected_mutation_not_supported')
        # Run the complete production Green above, then the exact established
        # fault with all original preceding fixtures and its named assertion.
        # This is a real selected execution, never a synthetic Red substitute.
        (stage/'main.swift').write_text(all_tests.replace(new_calls, '\n').replace(target_calls, '\n').replace(startup_calls, '\n').replace(reference_calls, '\n').replace(fresh_calls, '\n').replace(evidence_calls, '\n'))
        ownership = '        guard ownsTicket(run, command, generation: generation) else { return }'
        if source.count(ownership) != 1:
            raise ValueError('runtime_stale_entry_mutation_target')
        (stage/'NG2Runtime.swift').write_text(source.replace(ownership, '// mutation: stale callback early ownership removed'))
        print('Runtime mutation: stale-entry', flush=True)
        result = compile_run(sources, stage/'stale-entry-tests', output, 'runtime-stale-entry-mutation-red', extra, run_timeout=120, expected='FAIL replan_stale_callback_skips_final_authority_hook')
        require_red(result, 'FAIL replan_stale_callback_skips_final_authority_hook')
        print('Runtime mutation observed: stale-entry / '+result.stdout.strip().splitlines()[-1], flush=True)
        (stage/'NG2Runtime.swift').write_text(source)
        (stage/'main.swift').write_text(all_tests)
        return {'production_green': green.stdout.strip(), 'mutation_red': {'stale-entry': result.stdout.strip()},
                'compiled': True, 'baseline_mutation_count': 1, 'test051_mutation_count': 0,
                'mutation_selection': ['stale-entry'],
                'native_object_flags': {path.name: native_object_flags(path.name) for path in sorted(native.glob('NG2*.c'))},
                'scope': 'Full production Runtime Green and exact selected established stale-entry mutation; all preceding fixtures retained'}
    reds = {}
    if not new051_mutations_only and not new052_mutations_only and not new053_mutations_only and not new054_mutations_only and not new055_mutations_only:
        # Established faults retain their original fixtures/assertions. Execute
        # new public fixtures once in production Green and for their own faults,
        # avoiding dozens of unrelated repeated PNG boundary stress runs.
        (stage/'main.swift').write_text(all_tests.replace(new_calls, '\n').replace(target_calls, '\n').replace(startup_calls, '\n').replace(reference_calls, '\n').replace(fresh_calls, '\n').replace(evidence_calls, '\n'))
        reds = {}
        clock_begin = source.index('        DispatchQueue.main.sync {', source.index('    private func execute('))
        clock_end = source.index('                run.inFlight = true', clock_begin)
        clock_gate = source[clock_begin:clock_end]
        if clock_gate.count('                let now = Self.now()') != 1:
            raise ValueError('runtime_clock_mutation_target')
        # The UI RESUME fixture crosses its deadline after main entry. Keep MOVE
        # clocks real so their independent not-before alignment remains setup,
        # rather than becoming an earlier rejection that masks this fault.
        stale_clock_gate = clock_gate.replace('        DispatchQueue.main.sync {',
            '        DispatchQueue.main.sync {\n            let admissionClockSnapshot = Self.now()', 1).replace(
            'locked: locked, now: now, notBefore: command.not_before_ns',
            'locked: locked, now: command.kind == 4 ? now : admissionClockSnapshot, notBefore: command.not_before_ns', 1).replace(
            'ng2_controller_begin(core, command.id, now, foreground ? 1 : 0',
            'ng2_controller_begin(core, command.id, command.kind == 4 ? now : admissionClockSnapshot, foreground ? 1 : 0', 1)
        prepare_begin = source.index('    private func prepare(')
        query_begin = source.index('            let authorityQueryStart = Self.now()', prepare_begin)
        query_end = source.index('\n        }\n        return sample', query_begin)
        query_block = source[query_begin:query_end]
        query_inside_lock = ('            run.lock.ng2Locked {\n'
            + ''.join('    '+line for line in query_block.splitlines(keepends=True)) + '\n            }')
        final_query_block = query_block.replace(
            '            sample = AuthoritySample(', '            let authority = AuthoritySample(')
        final_query_source = source[:query_begin] + '// mutation: foreground query delayed until final dispatch\n' + source[query_end:]
        final_foreground = '            let foreground = authority.foreground\n'
        if final_query_source.count(final_foreground)!=1:raise ValueError('runtime_final_query_mutation_target')
        final_query_source = final_query_source.replace(final_foreground,final_query_block+'\n')
        mutations = {
            'capture-admission': ('guard !run.stopped, run.cancelReason == 0, self.ownerActive(run) else { return nil }',
                                  '// mutation: capture admission recheck removed',
                                  'FAIL cancel_between_loop_and_admission_no_capture'),
            'main-admission': ('            guard permitted else { return }',
                               '            // mutation: synth proceeds without a successful begin gate',
                               'FAIL expired_during_main_admission_no_synth'),
            'analysis-commit': ('guard run.generation == analysisGeneration, run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }',
                                '// mutation: revoked analysis commit exclusion removed',
                                'FAIL revoked_analysis_never_observed_or_retained_cancel'),
            'analysis-owner': ('guard run.generation == analysisGeneration, run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }',
                               'guard run.generation == analysisGeneration, run.cancelReason == 0, !run.stopped else { return false }',
                               'FAIL revoked_analysis_never_observed_or_retained_owner'),
            'foreground-lock': (query_block, query_inside_lock,
                                'FAIL foreground_IPC_hold_keeps_status_cancel_nonblocking'),
            'main-clock': (clock_gate, stale_clock_gate, 'FAIL expired_during_main_admission_no_synth'),
            'move-input': ('result = run.fast?.fastGesture([[(point: point, t: 0.0), (point: point, t: 0.05)]]) ?? (nil, .internalError)',
                           'result = run.fast?.fastTap(x: Double(command.x), y: Double(command.y)) ?? (nil, .internalError)',
                           'FAIL prepared_move_final_has_no_AX_and_one_50ms_gesture'),
            'legacy-pending': ('if NG2CaptureBridge.pendingRequests != 0 {',
                               'if false { // mutation: legacy pending start exclusion removed',
                               'FAIL legacy_timeout_actual_request_blocks_native_run'),
            'stale-cleanup': ('run.lock.ng2Locked { run.mainCallbacks.remove(command.id) }',
                              'run.lock.ng2Locked { run.mainCallbacks.remove(command.id); run.mainCommandID = 0 }',
                              # TEST061: with no input the run now reacquires instead of ending,
                              # so the wait for the replacement's input is what fails.
                              'FAIL replan_replacement_only_one_input'),
            'callback-drain': ('mainOutstanding: run.mainOutstanding, legacyCaptures: legacy)',
                               'mainOutstanding: false, legacyCaptures: legacy)',
                               'FAIL replan_queued_stale_callback_keeps_core_and_lease'),
            'difference-reference': ('''            for change in changes {
                required.insert(change.source_capture_id); required.insert(change.observed_capture_id)
            }''', '// mutation: rejected scene difference image references removed',
                                     'FAIL rejected_difference_frames_pinned_beyond_recent_window'),
            # Keep the earlier initial-alignment fixture's clock barrier intact;
            # regress the real callsite's clock specifically while an ACK waits.
            'motion-clock': ('ng2_controller_tick(core, Self.now(), run.foreground',
                             'ng2_controller_tick(core, status.input_state == 3 && status.inputs > 0 ? now : Self.now(), run.foreground',
                             'FAIL motion_deadline_rechecked_after_analysis_before_next_tick'),
            'raster-trace': ('run.rasterSamples.append(NG2RasterSample(id: frame.id, trace: frame.rasterTrace))',
                             '// mutation: committed raster trace propagation removed',
                             'FAIL raster_trace_first_and_latest_retention_31'),
            'capture-failure-connection': (
                'commitCaptureFailure(run, generation: before.3, id: before.0, start: start, end: captureEnd, failure: failure)',
                '// mutation: actual capture failure diagnostic connection removed',
                'FAIL capture_failure_actual_nil_reply_is_reported'),
            'capture-failure-generation': (
                'guard run.generation == failureGeneration, run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }',
                'guard run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }',
                'FAIL capture_failure_generation_only_revocation_does_not_publish'),
            'capture-failure-first': (
                'guard run.captureFailure == nil else { return false }',
                '// mutation: first capture failure immutability removed',
                'FAIL capture_failure_first_record_is_immutable'),
            'capture-failure-orientation': (
                'orientation: frame.diagnosticOrientation))',
                'orientation: trace.orientation))',
                'FAIL capture_failure_real_C_analysis_rejection_is_reported'),
            'observe-start-connection': (
                '"observe_start_ns": number(sample.observeStart),',
                '',
                'FAIL MISSING_observe_start_ns'),
        }
        mutations.update({
            'authority-origin': ('start: authority.start, end: authority.end, now: now)',
                                 'start: authority.end, end: authority.end, now: now)',
                                 'FAIL authority_sample_over_1s_no_synth_query'),
            'final-lock': ('            let locked = LockStateMonitor.shared().isLocked',
                           '            let locked = false // mutation: final live lock is not sampled',
                           'FAIL final_authority_loss_no_synth_or_cleanup_lock'),
            'prepare-token': ('        return sample\n',
                              '        run.lock.ng2Locked { run.mainCallbacks.remove(command.id) }\n        return sample\n',
                              'FAIL prepared_move_pipeline_retains_lease_between_prepare_and_final'),
        })
        dispatch_begin = source.index('        run.dispatchFailure = [',source.index('    private func recordDispatchFailure('))
        dispatch_end = source.index('\n    }',dispatch_begin)
        dispatch_storage = source[dispatch_begin:dispatch_end]
        mutations.update({
            'dispatch-failure-connection': (dispatch_storage,
                '        // mutation: live MOVE rejection diagnostic is not stored',
                'FAIL dispatch_failure_actual_producer_exact_schema_and_reason_foreground'),
            'dispatch-failure-first': ('guard command.kind == 4, run.dispatchFailure == nil else { return }',
                'guard command.kind == 4 else { return }',
                'FAIL dispatch_failure_first_record_is_immutable'),
            'dispatch-failure-generation': ('guard run.mainCommandID == command.id, run.generation == generation, run.cancelReason == 0 else { return }',
                'guard run.mainCommandID == command.id, run.cancelReason == 0 else { return }',
                'FAIL dispatch_failure_stale_generation_does_not_publish'),
            'dispatch-failure-command': ('guard run.mainCommandID == command.id, run.generation == generation, run.cancelReason == 0 else { return }',
                'guard run.generation == generation, run.cancelReason == 0 else { return }',
                'FAIL dispatch_failure_stale_command_does_not_publish'),
            'dispatch-failure-query-start': ('"query_start_ns": authority.start == 0 ? .null : number(authority.start)',
                '"query_start_ns": authority.start == 0 ? .null : number(authority.end)',
                'FAIL dispatch_failure_actual_producer_exact_schema_and_reason_foreground'),
        })
        observe_clock = '                    let observeStart = Self.now()\n'
        observe_gate = '                let committed = run.lock.ng2Locked { () -> Bool in\n'
        if source.count(observe_clock) != 1 or source.count(observe_gate) != 1:
            raise ValueError('runtime_observe_start_placement_mutation_target')
        # Moving the real producer sample ahead of the commit guard observes the
        # gate clock (+100), while the independent C boundary enters at +200.
        misplaced_observe = source.replace(observe_clock, '').replace(observe_gate,
            '                let observeStart = Self.now()\n'+observe_gate)
        mutations['observe-start-placement'] = (source, misplaced_observe,
            'FAIL observe_start_actual_committed_C_entry')
        # The controlled analysis hook and the pure analysis call it feeds. The
        # buffer stays in scope for the later crack and companion scans.
        scan = ('            let analysisRGBA = NG2RuntimeTestHooks.analysisRGBA?(decoded.rgba) ?? frameRGBA\n'
            '            #else\n'
            '            let frameRGBA = decoded.rgba\n'
            '            let analysisRGBA = decoded.rgba\n'
            '            #endif\n'
            '            let analyzed = analysisRGBA.withUnsafeBytes { ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress,\n'
            '                analysisRGBA.count, NG2Raster.stride, scene) }\n')
        if source.count(scan)!=1:
            raise ValueError('runtime_worker_analysis_mutation_target')
        # Activate this fault only for the controlled analysis hook. Earlier
        # MOVE setup still scans on its worker, so it cannot deadlock the capture
        # boundary used to align an unrelated fixture's original dispatch time.
        synchronous_scan = ('            let scanFrame: () -> (Data, Int32) = {\n'
            '                let analysisRGBA = NG2RuntimeTestHooks.analysisRGBA?(decoded.rgba) ?? frameRGBA\n'
            '                return (analysisRGBA, analysisRGBA.withUnsafeBytes { ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress,\n'
            '                    analysisRGBA.count, NG2Raster.stride, scene) })\n'
            '            }\n'
            '            let (analysisRGBA, analyzed) = NG2RuntimeTestHooks.analysisRGBA != nil ? controlQueue.sync(execute: scanFrame) : scanFrame()\n'
            '            #else\n'
            '            let frameRGBA = decoded.rgba\n'
            '            let analysisRGBA = decoded.rgba\n'
            '            let analyzed = analysisRGBA.withUnsafeBytes { ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress,\n'
            '                analysisRGBA.count, NG2Raster.stride, scene) }\n'
            '            #endif\n')
        mutations['worker-analysis'] = (scan,synchronous_scan,'FAIL pure_analysis_hold_does_not_block_final_MOVE')
        # Exercise the new placement proof and the cases not completed by the
        # previous Mac run before the remaining established mutant inventory.
        first_mutations = ['observe-start-placement', 'dispatch-failure-first',
            'dispatch-failure-generation', 'dispatch-failure-command',
            'dispatch-failure-query-start', 'motion-clock', 'worker-analysis']
        for label in first_mutations:
            old, new, expected = mutations.pop(label)
            print('Runtime mutation: '+label, flush=True)
            if source.count(old)!=1: raise ValueError('runtime_mutation_target: '+label)
            (stage/'NG2Runtime.swift').write_text(source.replace(old,new))
            result = compile_run(sources, stage/(label+'-tests'), output, 'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
            require_red(result, expected); reds[label]=result.stdout.strip()
            print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        ownership = '        guard ownsTicket(run, command, generation: generation) else { return }'
        if source.count(ownership) != 1: raise ValueError('runtime_stale_entry_mutation_target')
        (stage/'NG2Runtime.swift').write_text(source.replace(ownership, '// mutation: stale callback early ownership removed'))
        print('Runtime mutation: stale-entry', flush=True)
        result = compile_run(sources, stage/'stale-entry-tests', output, 'runtime-stale-entry-mutation-red', extra, run_timeout=120, expected='FAIL replan_stale_callback_skips_final_authority_hook')
        require_red(result, 'FAIL replan_stale_callback_skips_final_authority_hook')
        reds['stale-entry'] = result.stdout.strip()
        print('Runtime mutation observed: stale-entry / '+result.stdout.strip().splitlines()[-1], flush=True)
        print('Runtime mutation: final-query', flush=True)
        (stage/'NG2Runtime.swift').write_text(final_query_source)
        result = compile_run(sources, stage/'final-query-tests', output, 'runtime-final-query-mutation-red', extra, run_timeout=120, expected='FAIL move_foreground_prepared_before_final_callback_is_offered')
        require_red(result, 'FAIL move_foreground_prepared_before_final_callback_is_offered')
        reds['final-query'] = result.stdout.strip()
        print('Runtime mutation observed: final-query / '+result.stdout.strip().splitlines()[-1], flush=True)
        # Both final-stage exclusions independently stop a generation-only stale
        # callback. Remove them together to exercise the actual no-synth contract.
        generation_owner = 'run.mainCommandID == command.id && run.generation == generation'
        generation_gate = 'expectedGeneration: generation, currentGeneration: run.generation'
        # Two send gates compare the generation: before the C begin, and again
        # for a MOVE after native validation. The fault removes both.
        if source.count(generation_owner)!=1 or source.count(generation_gate)!=2:
            raise ValueError('runtime_final_generation_mutation_target')
        generation_mutation = source.replace(generation_owner, 'run.mainCommandID == command.id').replace(
            generation_gate,'expectedGeneration: generation, currentGeneration: generation')
        print('Runtime mutation: final-generation', flush=True)
        (stage/'NG2Runtime.swift').write_text(generation_mutation)
        result = compile_run(sources, stage/'final-generation-tests', output,
            'runtime-final-generation-mutation-red', extra, run_timeout=120, expected='FAIL final_generation_only_revocation_prevents_synth')
        require_red(result, 'FAIL final_generation_only_revocation_prevents_synth')
        reds['final-generation'] = result.stdout.strip()
        print('Runtime mutation observed: final-generation / '+result.stdout.strip().splitlines()[-1], flush=True)
        # Mutate the actual core assessment reference while retaining production
        # Runtime behavior. Only staged code and its existing staged object change;
        # restoring the exact original object also keeps later contracts independent.
        (stage/'NG2Runtime.swift').write_text(source)
        controller = (native/'NG2Controller.c').read_text()
        old = 'if(e){e->observed_capture_id=id;e->motion=motion.kind;'
        new = ('if(e){if(motion.kind!=NG2_MOTION_UNKNOWN&&motion.kind!=NG2_TWEEN)'
               'e->observed_capture_id=id;e->motion=motion.kind;')
        if controller.count(old) != 1: raise ValueError('runtime_motion_reference_mutation_target')
        controller_objects = [path for path in objects if path.name == 'NG2Controller.o']
        if len(controller_objects) != 1: raise ValueError('runtime_controller_object_target')
        controller_object = controller_objects[0]
        original_object = controller_object.read_bytes()
        (stage/'NG2Controller.c').write_text(controller.replace(old, new))
        print('Runtime mutation: motion-reference', flush=True)
        try:
            built = subprocess.run(['clang', '-std=c11', *native_object_flags('NG2Controller.c'), '-I', str(native),
                '-c', str(stage/'NG2Controller.c'), '-o', str(controller_object)],
                capture_output=True, text=True, timeout=120)
            (output/'runtime-motion-reference-C-compile.txt').write_text(built.stdout+built.stderr)
            checked(built)
            result = compile_run(sources, stage/'motion-reference-tests', output,
                'runtime-motion-reference-mutation-red', extra, run_timeout=120, expected='FAIL motion_first_UNKNOWN_event_reference_matches_assessment')
            require_red(result, 'FAIL motion_first_UNKNOWN_event_reference_matches_assessment')
            reds['motion-reference'] = result.stdout.strip()
            print('Runtime mutation observed: motion-reference / '+result.stdout.strip().splitlines()[-1], flush=True)
        finally:
            controller_object.write_bytes(original_object)
        for label,(old,new,expected) in mutations.items():
            print('Runtime mutation: '+label, flush=True)
            if source.count(old)!=1: raise ValueError('runtime_mutation_target: '+label)
            (stage/'NG2Runtime.swift').write_text(source.replace(old,new))
            result = compile_run(sources, stage/(label+'-tests'), output, 'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
            require_red(result, expected); reds[label]=result.stdout.strip()
            print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        if len(reds) != 32:
            raise RuntimeError('runtime_expected_32_named_mutation_reds')
    baseline_count = len(reds)
    # TEST051 faults use only their public fixtures. Their entry conditions
    # include two actual MOVEs and exact image budgets; earlier fixtures must
    # not mask a broken continuous callback or cached-reply gate.
    (stage/'main.swift').write_text(test051_public_fixture_source(all_tests))
    new_mutations = {
        'continuous-command-id': (
            'run.lock.ng2Locked { run.mainCommandID == command.id && run.generation == generation }',
            'run.lock.ng2Locked { (run.report["moves"]?.intValue ?? 0) >= 2 || (run.mainCommandID == command.id && run.generation == generation) }',
            'FAIL continuous_old_command_skips_authority_and_touches'),
        'continuous-return-bookkeeping': (
            'run.lock.ng2Locked { run.mainCallbacks.remove(command.id) }',
            'run.lock.ng2Locked { run.mainCallbacks.remove(command.id); if command.ordinal >= 3 && command.id != run.mainCommandID && (run.report["moves"]?.intValue ?? 0) >= 2 && (run.report["events"]?.arrayValue ?? []).contains(where: { $0.objectValue?["id"]?.intValue == Int(command.id) && $0.objectValue?["outcome"]?.intValue == 3 && $0.objectValue?["begin_ns"]?.intValue == 0 }) { run.mainCommandID = 0 } }',
            'FAIL continuous_old_return_keeps_replacement_ownership'),
        'continuous-callback-drain': (
            'mainOutstanding: run.mainOutstanding, legacyCaptures: legacy)',
            'mainOutstanding: (run.report["moves"]?.intValue ?? 0) >= 2 ? false : run.mainOutstanding, legacyCaptures: legacy)',
            'FAIL continuous_stale_callback_retains_lease_and_blocks_manifest'),
        'continuous-details-connection': (
            '"scene_change_details": .array(encodedDetails)',
            '"scene_change_details": .array([])',
            'FAIL continuous_revalidation_actual_detail_producer'),
        'export-manifest-reply-owner': (
            'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == id else {',
            'guard current === run, run.exportCache?.id == id else {',
            'FAIL paged_cached_manifest_reply_rechecks_auth_owner'),
        'export-manifest-reply-current': (
            'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == id else {',
            'guard (current !== run ? (ownerActive(run) && generation == run.generation) : (exportEligibleLocked(run, generation: generation) && run.exportCache?.id == id)) else {',
            'FAIL paged_cached_manifest_reply_rechecks_current_run'),
        'export-chunk-reply-owner': (
            'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == exportID else {',
            'guard current === run, run.exportCache?.id == exportID else {',
            'FAIL paged_cached_chunk_reply_rechecks_auth_owner'),
        'export-chunk-reply-current': (
            'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == exportID else {',
            'guard (current !== run ? (ownerActive(run) && generation == run.generation) : (exportEligibleLocked(run, generation: generation) && run.exportCache?.id == exportID)) else {',
            'FAIL paged_cached_chunk_reply_rechecks_current_run'),
        'export-chunk-offset': (
            '"capture_id": .int(captureID), "offset": .int(offset)',
            '"capture_id": .int(captureID), "offset": .int(0)',
            'FAIL paged_chunk_identity_offset_and_digest_bound'),
        'export-parallel-build': (
            'guard run.exportBuildID == nil else { return .busy }',
            '// mutation: an overlapping manifest build may replace the active token',
            'FAIL paged_parallel_build_and_new_run_do_not_amplify_cache'),
        'export-per-image-boundary': (
            'if bytes.count > 512 * 1024 || total + bytes.count > run.maximumExportBytes { continue }',
            'if bytes.count >= 512 * 1024 || total + bytes.count > run.maximumExportBytes { continue }',
            'FAIL paged_exact_per_image_aggregate_and_image_count_budget_524288'),
        'export-total-boundary': (
            'if bytes.count > 512 * 1024 || total + bytes.count > run.maximumExportBytes { continue }',
            'if bytes.count > 512 * 1024 || total + bytes.count >= run.maximumExportBytes { continue }',
            'FAIL paged_exact_per_image_aggregate_and_image_count_budget_524288'),
        'export-selection-count': (
            'return Array(frames.prefix(evidencePinLimit(run)))',
            'return Array(frames.prefix(evidencePinLimit(run) + 1))',
            'FAIL paged_24_retained_frames_select_only_original_20_image_budget'),
        'export-manifest-immutable': (
            'return (manifest, nil)',
            'var refreshed = manifest; if (run.report["moves"]?.intValue ?? 0) == 0 { var snapshot = manifest["report"]?.objectValue ?? [:]; snapshot["device_now_ns"] = number(Self.now()); refreshed["report"] = .object(snapshot) }; return (refreshed, nil)',
            'FAIL paged_cached_manifest_is_immutable_including_report'),
        'export-stale-generation-cache': (
            'return allowed && (generation == nil || generation == run.generation)',
            'if generation != nil && generation != run.generation { run.exportCache = nil }; return allowed && (generation == nil || generation == run.generation)',
            'FAIL paged_late_old_generation_reply_preserves_new_export_cache'),
        'export-retired-raw-storage': (
            'old.images.removeAll(); old.pinned.removeAll()\n                        old.initial = nil; old.found = nil; old.latest = nil',
            '// mutation: old rasters remain retained across replacement',
            'FAIL paged_replacement_retires_previous_raw_and_encoded_storage'),
    }
    if new052_mutations_only or new053_mutations_only or new054_mutations_only or new055_mutations_only:
        new_mutations = {}
    for label, (old, new, expected) in new_mutations.items():
        print('Runtime mutation: '+label, flush=True)
        if source.count(old) != 1:
            raise ValueError('runtime_test051_mutation_target: '+label)
        (stage/'NG2Runtime.swift').write_text(source.replace(old, new))
        result = compile_run(sources, stage/(label+'-tests'), output,
            'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
        require_red(result, expected); reds[label] = result.stdout.strip()
        print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
    if len(reds) != baseline_count + len(new_mutations):
        raise RuntimeError('runtime_expected_baseline_and_test051_named_mutation_reds')
    target_mutations = {} if new051_mutations_only or new053_mutations_only or new054_mutations_only or new055_mutations_only else {
        'target-drift-after-action': (
            '!same_continuous_action(&before,&after)', '!same_choice(&before,&after)',
            # FRESH can accept this conservative remote change. The existing
            # detail assertion still requires the original SAME policy (2),
            # so its named failure catches the now-observable policy drift.
            'FAIL target_drift_revalidation_actual_detail_producer'),
        'target-drift-pending-action': (
            'same_continuous_action(&choice,&p->command_choice)', 'same_choice(&choice,&p->command_choice)',
            # The retired third move is now waited on instead of ending the run,
            # so the wait for the replacement ticket is what fails.
            'FAIL target_drift_revalidation_two_MOVED_then_replacement'),
    }
    controller = (native/'NG2Controller.c').read_text()
    target_mutation_sources = {}
    if target_mutations:
        (stage/'main.swift').write_text(test052_public_fixture_source(all_tests))
        (stage/'NG2Runtime.swift').write_text(source)
        controller_objects = [path for path in objects if path.name == 'NG2Controller.o']
        if len(controller_objects) != 1:
            raise ValueError('runtime_test052_controller_object_target')
        controller_object = controller_objects[0]
        original_object = controller_object.read_bytes()
        try:
            for label, (old, new, expected) in target_mutations.items():
                if controller.count(old) != 1:
                    raise ValueError('runtime_test052_action_mutation_target: '+label)
                mutated_controller = controller.replace(old, new)
                (stage/'NG2Controller.c').write_text(mutated_controller)
                print('Runtime mutation: '+label, flush=True)
                built = subprocess.run(['clang', '-std=c11', *native_object_flags('NG2Controller.c'),
                    '-I', str(native), '-c', str(stage/'NG2Controller.c'), '-o', str(controller_object)],
                    capture_output=True, text=True, timeout=120)
                (output/('runtime-'+label+'-C-compile.txt')).write_text(built.stdout+built.stderr)
                checked(built)
                result = compile_run(sources, stage/(label+'-tests'), output,
                    'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
                require_red(result, expected); reds[label] = result.stdout.strip()
                target_mutation_sources[label] = hashlib.sha256(mutated_controller.encode()).hexdigest()
                print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        finally:
            controller_object.write_bytes(original_object)
    if len(reds) != baseline_count + len(new_mutations) + len(target_mutations):
        raise RuntimeError('runtime_expected_baseline_test051_test052_named_mutation_reds')
    startup_mutations = {} if new051_mutations_only or new052_mutations_only or new054_mutations_only or new055_mutations_only else {
        'initial-slot-early-publication': (
            'if(p->initial_slot_not_before-now>INITIAL_PUBLICATION)return 0;',
            '/* mutation: initial ticket published before its bounded preparation window */',
            'FAIL startup_publication_waits_for_latest_three_changes_without_replan_budget'),
        'initial-slot-missing-preparation-margin': (
            'p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);',
            'p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns);',
            'FAIL startup_first_slot_reserves_foreground_preparation_margin'),
    }
    startup_mutation_sources = {}
    if startup_mutations:
        (stage/'main.swift').write_text(test053_public_fixture_source(all_tests))
        (stage/'NG2Runtime.swift').write_text(source)
        controller_objects = [path for path in objects if path.name == 'NG2Controller.o']
        if len(controller_objects) != 1:
            raise ValueError('runtime_test053_controller_object_target')
        controller_object = controller_objects[0]
        original_object = controller_object.read_bytes()
        try:
            for label, (old, new, expected) in startup_mutations.items():
                if controller.count(old) != 1:
                    raise ValueError('runtime_test053_initial_slot_mutation_target: '+label)
                mutated_controller = controller.replace(old, new)
                (stage/'NG2Controller.c').write_text(mutated_controller)
                print('Runtime mutation: '+label, flush=True)
                built = subprocess.run(['clang', '-std=c11', *native_object_flags('NG2Controller.c'),
                    '-I', str(native), '-c', str(stage/'NG2Controller.c'), '-o', str(controller_object)],
                    capture_output=True, text=True, timeout=120)
                (output/('runtime-'+label+'-C-compile.txt')).write_text(built.stdout+built.stderr)
                checked(built)
                result = compile_run(sources, stage/(label+'-tests'), output,
                    'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
                require_red(result, expected); reds[label] = result.stdout.strip()
                startup_mutation_sources[label] = hashlib.sha256(mutated_controller.encode()).hexdigest()
                print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        finally:
            controller_object.write_bytes(original_object)
    if len(reds) != baseline_count + len(new_mutations) + len(target_mutations) + len(startup_mutations):
        raise RuntimeError('runtime_expected_baseline_test051_test052_test053_named_mutation_reds')
    reference_mutations = {} if new051_mutations_only or new052_mutations_only or new053_mutations_only or new055_mutations_only else {
        'motion-reference-fallback-disabled': (
            'if(motion.kind==NG2_MOTION_UNKNOWN&&eligible){',
            'if(motion.kind==NG2_MOTION_UNKNOWN&&eligible&&0){',
            'FAIL motion_reference_original_source_confirms_actual_third_move'),
        'motion-reference-original-discarded': (
            'if(!reissuing)create_motion_reference(p);',
            'create_motion_reference(p);',
            'FAIL motion_reference_original_source_confirms_actual_third_move'),
    }
    reference_mutation_sources = {}
    # Their fixture is the TEST054 pair, which runs on the earlier-rules layer.
    reference_extra = (earlier_rules_extra(stage, native, output, extra)
        if reference_mutations and not (public054_only or new054_mutations_only) else extra)
    if reference_mutations:
        (stage/'main.swift').write_text(test054_public_fixture_source(all_tests))
        (stage/'NG2Runtime.swift').write_text(source)
        controller_objects = [path for path in objects if path.name == 'NG2Controller.o']
        if len(controller_objects) != 1:
            raise ValueError('runtime_test054_controller_object_target')
        controller_object = controller_objects[0]
        original_object = controller_object.read_bytes()
        try:
            for label, (old, new, expected) in reference_mutations.items():
                if controller.count(old) != 1:
                    raise ValueError('runtime_test054_reference_mutation_target: '+label)
                mutated_controller = controller.replace(old, new)
                (stage/'NG2Controller.c').write_text(mutated_controller)
                print('Runtime mutation: '+label, flush=True)
                built = subprocess.run(['clang', '-std=c11', *native_object_flags('NG2Controller.c'),
                    '-I', str(native), '-c', str(stage/'NG2Controller.c'), '-o', str(controller_object)],
                    capture_output=True, text=True, timeout=120)
                (output/('runtime-'+label+'-C-compile.txt')).write_text(built.stdout+built.stderr)
                checked(built)
                result = compile_run(sources, stage/(label+'-tests'), output,
                    'runtime-'+label+'-mutation-red', reference_extra, run_timeout=120, expected=expected)
                require_red(result, expected); reds[label] = result.stdout.strip()
                reference_mutation_sources[label] = hashlib.sha256(mutated_controller.encode()).hexdigest()
                print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        finally:
            controller_object.write_bytes(original_object)
    reference_producer_mutations = {} if new051_mutations_only or new052_mutations_only or new053_mutations_only or new055_mutations_only else {
        'motion-reference-producer-disconnected': (
            '"motion_references": .array(encodedMotionReferences)', '"motion_references": .array([])',
            'FAIL motion_reference_actual_status_and_results_diagnostic_producer'),
    }
    if reference_producer_mutations:
        (stage/'main.swift').write_text(test054_public_fixture_source(all_tests))
        for label, (old, new, expected) in reference_producer_mutations.items():
            if source.count(old) != 1:
                raise ValueError('runtime_test054_producer_mutation_target: '+label)
            (stage/'NG2Runtime.swift').write_text(source.replace(old, new))
            print('Runtime mutation: '+label, flush=True)
            result = compile_run(sources, stage/(label+'-tests'), output,
                'runtime-'+label+'-mutation-red', reference_extra, run_timeout=120, expected=expected)
            require_red(result, expected); reds[label] = result.stdout.strip()
            print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
    if len(reds) != baseline_count + len(new_mutations) + len(target_mutations) + len(startup_mutations) + len(reference_mutations) + len(reference_producer_mutations):
        raise RuntimeError('runtime_expected_baseline_test051_test052_test053_test054_named_mutation_reds')
    fresh_mutations = {} if new051_mutations_only or new052_mutations_only or new053_mutations_only or new054_mutations_only else {
        'fresh-revalidation-disabled': (
            'if(strict)return NG2_REVALIDATE_FRESH_ALLOWED;',
            'if(strict)return NG2_REVALIDATE_ROUTE;',
            # TEST061: the refused third move is now reacquired instead of ending
            # the run, so the wait for the replacement ticket is what fails.
            'FAIL fresh_revalidation_two_MOVED_then_replacement'),
        'fresh-old-direction-reused': (
            'p->command.direction=direction; /* Latest action; frozen ticket supplies time only. */',
            'p->command.direction=p->continuous_ticket.direction; /* Latest action; frozen ticket supplies time only. */',
            'FAIL fresh_revalidation_latest_LEFT_direction_and_coordinates'),
    }
    fresh_mutation_sources = {}
    if fresh_mutations:
        (stage/'main.swift').write_text(test055_public_fixture_source(all_tests))
        (stage/'NG2Runtime.swift').write_text(source)
        controller_objects = [path for path in objects if path.name == 'NG2Controller.o']
        if len(controller_objects) != 1:
            raise ValueError('runtime_test055_controller_object_target')
        controller_object = controller_objects[0]
        original_object = controller_object.read_bytes()
        try:
            for label, (old, new, expected) in fresh_mutations.items():
                if controller.count(old) != 1:
                    raise ValueError('runtime_test055_fresh_mutation_target: '+label)
                mutated_controller = controller.replace(old, new)
                (stage/'NG2Controller.c').write_text(mutated_controller)
                print('Runtime mutation: '+label, flush=True)
                built = subprocess.run(['clang', '-std=c11', *native_object_flags('NG2Controller.c'),
                    '-I', str(native), '-c', str(stage/'NG2Controller.c'), '-o', str(controller_object)],
                    capture_output=True, text=True, timeout=120)
                (output/('runtime-'+label+'-C-compile.txt')).write_text(built.stdout+built.stderr)
                checked(built)
                result = compile_run(sources, stage/(label+'-tests'), output,
                    'runtime-'+label+'-mutation-red', extra, run_timeout=120, expected=expected)
                require_red(result, expected); reds[label] = result.stdout.strip()
                fresh_mutation_sources[label] = hashlib.sha256(mutated_controller.encode()).hexdigest()
                print('Runtime mutation observed: '+label+' / '+result.stdout.strip().splitlines()[-1], flush=True)
        finally:
            controller_object.write_bytes(original_object)
    if len(reds) != baseline_count + len(new_mutations) + len(target_mutations) + len(startup_mutations) + len(reference_mutations) + len(reference_producer_mutations) + len(fresh_mutations):
        raise RuntimeError('runtime_expected_baseline_test051_test052_test053_test054_test055_named_mutation_reds')
    selection = ('test051_only' if new051_mutations_only else 'test052_only' if new052_mutations_only else
        'test053_only' if new053_mutations_only else 'test054_only' if new054_mutations_only else
        'test055_only' if new055_mutations_only else 'all_57')
    if selection == 'all_57':
        if set(reds) != EXPECTED_RUNTIME_MUTATIONS or len(reference_reports) != 3 or len(fresh_reports) != 2:
            raise RuntimeError('runtime_exact_57_fault_inventory_and_five_actual_producer_reports_required')
    elif selection == 'test055_only' and set(reds) != {'fresh-revalidation-disabled', 'fresh-old-direction-reused'}:
        raise RuntimeError('runtime_exact_two_test055_fault_inventory_required')
    evidence_reds, evidence_hashes = {}, {}
    if selection == 'all_57':
        evidence_reds, evidence_hashes = test056_runtime_mutation_reds(source, sources, stage, output, extra, all_tests)
        reds.update(evidence_reds); selection = 'all_59'
        if set(reds) != EXPECTED_RUNTIME_MUTATIONS | EXPECTED_TEST056_MUTATIONS:
            raise RuntimeError('runtime_exact_59_fault_inventory_required')
    (stage/'NG2Runtime.swift').write_text(source)
    (stage/'main.swift').write_text(all_tests)
    return {'production_green':green.stdout.strip(),'mutation_red':reds,'compiled':True,
            'baseline_mutation_count': baseline_count, 'test051_mutation_count': len(new_mutations),
            'test052_mutation_count': len(target_mutations),
            'test053_mutation_count': len(startup_mutations),
            'test055_mutation_count': len(fresh_mutations),
            'test056_mutation_count': len(evidence_reds),
            'test056_mutation_runtime_sha256': evidence_hashes,
            'test055_controller_sha256': hashlib.sha256(controller.encode()).hexdigest(),
            'test055_mutation_controller_sha256': fresh_mutation_sources,
            'test055_actual_native_report_count': len(fresh_reports),
            'test055_actual_native_reports_sha256': fresh_reports_digest,
            'test054_mutation_count': len(reference_mutations) + len(reference_producer_mutations),
            'test054_controller_sha256': hashlib.sha256(controller.encode()).hexdigest(),
            'test054_mutation_controller_sha256': reference_mutation_sources,
            'test054_actual_native_report_count': len(reference_reports),
            'test054_actual_native_reports_sha256': reference_reports_digest,
            'test053_controller_sha256': hashlib.sha256(controller.encode()).hexdigest(),
            'test053_mutation_controller_sha256': startup_mutation_sources,
            'test052_controller_sha256': hashlib.sha256(controller.encode()).hexdigest(),
            'test052_mutation_controller_sha256': target_mutation_sources,
            'mutation_selection': selection,
            'native_object_flags': {path.name: native_object_flags(path.name) for path in sorted(native.glob('NG2*.c'))},
            'scope':'Actual Runtime public API, raster, real C, main ticket and lifecycle with UIKit/XCTest/daemon fakes'}


def capture_contract(upstream, output):
    stage=output/'daemon';stage.mkdir(exist_ok=True)
    native=upstream/'LoopCtrlUITests'
    shutil.copyfile(HERE/'ngg2_capture_host.h',stage/'NG2CaptureHostTest.h')
    shutil.copyfile(HERE/'ngg2_capture_tests.m',stage/'main.m')
    original=(native/'ObjCException.m').read_text()
    bridge=(native/'NG2CaptureBridge.m').read_text()
    (stage/'ObjCException.m').write_text(original)
    (stage/'NG2CaptureBridge.m').write_text(bridge)
    def run(label):
        target=stage/(label+'-tests')
        built=subprocess.run(['clang','-fobjc-arc','-fblocks','-DNG2_CAPTURE_HOST_TEST=1','-I',str(stage),'-I',str(native),
            str(stage/'ObjCException.m'),str(stage/'NG2CaptureBridge.m'),str(stage/'main.m'),
            '-framework','Foundation','-framework','CoreGraphics','-o',str(target)],capture_output=True,text=True,timeout=120)
        (output/(label+'-compile.txt')).write_text(built.stdout+built.stderr);checked(built)
        result=subprocess.run([str(target.resolve())],capture_output=True,text=True,timeout=30)
        (output/(label+'-tests.txt')).write_text(result.stdout+result.stderr);return result
    green=run('daemon-production-green');checked(green)
    if not green.stdout.startswith('PASS production legacy timeout and native daemon callback exclusion;') or green.stderr:
        raise RuntimeError('daemon_production_contract_missing')
    reds={}
    old='[NG2CaptureBridge legacyRequestEnded];'
    if original.count(old)!=1:raise ValueError('legacy_callback_mutation_target')
    (stage/'ObjCException.m').write_text(original.replace(old,'// mutation: actual legacy callback release removed'))
    result=run('legacy-callback-mutation-red');require_red(result,'FAIL legacy_actual_reply_releases_pending');reds['legacy']=result.stdout.strip()
    (stage/'ObjCException.m').write_text(original)
    old='[self legacyRequestEnded];'
    if bridge.count(old)!=1:raise ValueError('native_callback_mutation_target')
    (stage/'NG2CaptureBridge.m').write_text(bridge.replace(old,'// mutation: actual native callback release removed'))
    result=run('native-callback-mutation-red');require_red(result,'FAIL native_actual_reply_releases_pending');reds['native']=result.stdout.strip()
    return {'production_green':green.stdout.strip(),'mutation_red':reds,'compiled':True,
            'scope':'Actual ObjC legacy timeout and direct async callback bodies, fake private daemon classes'}


def test061_contract(upstream, output, *, mutations_only=False):
    native = upstream / 'LoopCtrlUITests'
    require_test061_runtime_api((native / 'NG2Runtime.swift').read_text())
    output.mkdir(parents=True, exist_ok=True)
    (output / 'api').mkdir(exist_ok=True)
    types = (upstream / 'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2:
        raise ValueError('rpc_types_boundary')
    (output / 'api/RPCTypes.swift').write_text(types[0])
    objects, provenance = test061_native_objects(native, output)
    report = {'runtime': runtime_contract(upstream, output, public061_only=not mutations_only,
                  new061_mutations_only=mutations_only, native_objects=objects),
              'native_sources': provenance, 'device_test': 'not_run'}
    (output / 'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def test070_contract(upstream, output):
    native = upstream/'LoopCtrlUITests'
    require_test061_runtime_api((native/'NG2Runtime.swift').read_text())
    output.mkdir(parents=True, exist_ok=True)
    objects, provenance = test061_native_objects(native, output)
    types = (upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2:
        raise ValueError('rpc_types_boundary')
    reports = {}
    # Execute the fixed previous Runtime first. Its stage and artifacts stay
    # separate from the sealed current app source and the following Green.
    for label, baseline in (('baseline', True), ('production', False)):
        stage = output/label; stage.mkdir(exist_ok=True)
        (stage/'api').mkdir(exist_ok=True)
        (stage/'api'/'RPCTypes.swift').write_text(types[0])
        reports[label] = runtime_contract(upstream, stage, public070_only=not baseline,
            expect_retention_red=baseline, native_objects=objects)
    report = {'runtime': reports, 'native_sources': provenance, 'device_test': 'not_run'}
    (output/'ngg2-test070-runtime-contract.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--red-only', action='store_true')
    parser.add_argument('--raster-red-only', action='store_true')
    parser.add_argument('--test047-red-only', action='store_true')
    parser.add_argument('--test048-red-only', action='store_true')
    parser.add_argument('--test050-red-only', action='store_true')
    parser.add_argument('--test051-red-only', action='store_true')
    parser.add_argument('--test051-public-only', action='store_true')
    parser.add_argument('--test051-runtime-only', action='store_true')
    parser.add_argument('--test051-new-mutations-only', action='store_true')
    parser.add_argument('--test051-selected-mutations', choices=['stale-entry'])
    parser.add_argument('--test052-public-only', action='store_true')
    parser.add_argument('--test052-new-mutations-only', action='store_true')
    parser.add_argument('--test053-public-only', action='store_true')
    parser.add_argument('--test053-new-mutations-only', action='store_true')
    parser.add_argument('--test054-public-only', action='store_true')
    parser.add_argument('--test054-new-mutations-only', action='store_true')
    parser.add_argument('--test055-public-only', action='store_true')
    parser.add_argument('--test055-new-mutations-only', action='store_true')
    parser.add_argument('--test056-red-only', action='store_true')
    parser.add_argument('--test056-public-only', action='store_true')
    parser.add_argument('--test056-new-mutations-only', action='store_true')
    parser.add_argument('--test058-red-only', action='store_true')
    parser.add_argument('--test058-public-only', action='store_true')
    parser.add_argument('--test058-shop-only', action='store_true')
    parser.add_argument('--test058-runtime-green-only', action='store_true')
    parser.add_argument('--test058-new-mutations-only', action='store_true')
    parser.add_argument('--test061-public-only', action='store_true')
    parser.add_argument('--test061-new-mutations-only', action='store_true')
    parser.add_argument('--test070-public-only', action='store_true')
    parser.add_argument('paths', nargs='+', type=Path)
    args = parser.parse_args()
    if args.test070_public_only:
        other_modes = [value for name, value in vars(args).items()
                       if name not in ('paths', 'test070_public_only')]
        if any(other_modes) or len(args.paths) != 2:
            parser.error('TEST070 standalone mode requires patched upstream and output directory')
        report = test070_contract(*args.paths)
        print(report['runtime']['production']['production_green'])
        return
    if args.test061_public_only or args.test061_new_mutations_only:
        other_modes = [value for name, value in vars(args).items()
                       if name not in ('paths', 'test061_public_only', 'test061_new_mutations_only')]
        if (sum((args.test061_public_only, args.test061_new_mutations_only)) != 1
            or any(other_modes) or len(args.paths) != 2):
            parser.error('TEST061 standalone mode requires patched upstream and output directory')
        upstream, output = args.paths
        report = test061_contract(upstream, output, mutations_only=args.test061_new_mutations_only)
        print(report['runtime'].get('production_green', report['runtime'].get('mutation_red')))
        return
    if args.test051_red_only or args.test051_public_only or args.test051_runtime_only or args.test051_new_mutations_only or args.test051_selected_mutations is not None or args.test052_public_only or args.test052_new_mutations_only or args.test053_public_only or args.test053_new_mutations_only or args.test054_public_only or args.test054_new_mutations_only or args.test055_public_only or args.test055_new_mutations_only or args.test056_red_only or args.test056_public_only or args.test056_new_mutations_only or args.test058_red_only or args.test058_public_only or args.test058_shop_only or args.test058_runtime_green_only or args.test058_new_mutations_only:
        if sum((args.test051_red_only, args.test051_public_only, args.test051_runtime_only, args.test051_new_mutations_only, args.test051_selected_mutations is not None, args.test052_public_only, args.test052_new_mutations_only, args.test053_public_only, args.test053_new_mutations_only, args.test054_public_only, args.test054_new_mutations_only, args.test055_public_only, args.test055_new_mutations_only, args.test056_red_only, args.test056_public_only, args.test056_new_mutations_only, args.test058_red_only, args.test058_public_only, args.test058_shop_only, args.test058_runtime_green_only, args.test058_new_mutations_only)) != 1 or args.red_only or args.raster_red_only or args.test047_red_only or args.test048_red_only or args.test050_red_only or len(args.paths) != 2:
            parser.error('TEST051 standalone mode requires fixed upstream and output directory')
        upstream, output = args.paths
        output.mkdir(parents=True, exist_ok=True)
        (output/'api').mkdir(exist_ok=True)
        (output/'raster').mkdir(exist_ok=True)
        types = (upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('rpc_types_boundary')
        (output/'api/RPCTypes.swift').write_text(types[0])
        native = upstream/'LoopCtrlUITests' if args.test058_shop_only else HERE/'ngg2'
        if args.test051_red_only:
            native = output/'test050-native-baseline'
            native.mkdir(exist_ok=True)
            # Freeze C/header/helpers too, avoiding an old/new hybrid proof.
            for name in ('NG2Core.h', 'NG2Controller.h', 'NG2Templates.h', 'NG2Perception.c',
                         'NG2Navigation.c', 'NG2Beat.c', 'NG2Controller.c', 'NG2Ticket.swift',
                         'NG2Raster.swift', 'NG2Runtime.swift'):
                data = subprocess.check_output(['git', 'show', TEST050_RUNTIME_COMMIT+
                    ':patches/loopctrl/ngg2/'+name], cwd=HERE)
                (native/name).write_bytes(data)
        if args.test056_red_only:
            native = output/'test055-native-baseline'
            native.mkdir(exist_ok=True)
            for name in ('NG2Core.h', 'NG2Controller.h', 'NG2Templates.h', 'NG2Perception.c',
                         'NG2Navigation.c', 'NG2Beat.c', 'NG2Controller.c', 'NG2Ticket.swift',
                         'NG2Raster.swift', 'NG2Runtime.swift'):
                data = subprocess.check_output(['git', 'show', TEST055_RUNTIME_COMMIT+
                    ':patches/loopctrl/ngg2/'+name], cwd=HERE)
                (native/name).write_bytes(data)
        if args.test058_red_only:
            native = output/'test057-native-baseline'
            native.mkdir(exist_ok=True)
            for name in ('NG2Core.h', 'NG2Controller.h', 'NG2Templates.h', 'NG2Perception.c',
                         'NG2Navigation.c', 'NG2Beat.c', 'NG2Controller.c', 'NG2Ticket.swift',
                         'NG2Raster.swift', 'NG2Runtime.swift'):
                data = subprocess.check_output(['git', 'show', TEST057_RUNTIME_COMMIT+
                    ':patches/loopctrl/ngg2/'+name], cwd=HERE)
                (native/name).write_bytes(data)
        flags = {}
        for source in sorted(native.glob('NG2*.c')):
            flags[source.name] = native_object_flags(source.name)
            result = subprocess.run(['clang', '-std=c11', *flags[source.name],
                '-I', str(native), '-c', str(source),
                '-o', str(output/'raster'/(source.stem+'.o'))], capture_output=True, text=True, timeout=120)
            (output/(source.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
            checked(result)
        if len(flags) != 4:
            raise ValueError('native_C_source_set')
        report = {'runtime': runtime_contract(upstream, output, expect_manifest_red=args.test051_red_only,
                      public051_only=args.test051_public_only, new051_mutations_only=args.test051_new_mutations_only,
                      selected_mutations=args.test051_selected_mutations, baseline_native=native,
                      public052_only=args.test052_public_only, new052_mutations_only=args.test052_new_mutations_only,
                      public053_only=args.test053_public_only, new053_mutations_only=args.test053_new_mutations_only,
                      public054_only=args.test054_public_only, new054_mutations_only=args.test054_new_mutations_only,
                      public055_only=args.test055_public_only, new055_mutations_only=args.test055_new_mutations_only,
                      expect_evidence_red=args.test056_red_only, public056_only=args.test056_public_only,
                      new056_mutations_only=args.test056_new_mutations_only,
                      expect_preparation_red=args.test058_red_only, public058_only=args.test058_public_only, public058_shop_only=args.test058_shop_only, green_only=args.test058_runtime_green_only, new058_mutations_only=args.test058_new_mutations_only),
                  'native_object_flags': flags, 'device_test': 'not_run'}
        (output/'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['runtime'].get('baseline_red', report['runtime'].get('production_green')))
        return
    elif args.test050_red_only:
        if args.red_only or args.raster_red_only or args.test047_red_only or args.test048_red_only or len(args.paths) != 2:
            parser.error('--test050-red-only requires fixed upstream and output directory')
        upstream, output = args.paths
        output.mkdir(parents=True, exist_ok=True)
        (output/'api').mkdir(exist_ok=True)
        (output/'raster').mkdir(exist_ok=True)
        types = (upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
        if len(types) != 2:
            raise ValueError('rpc_types_boundary')
        (output/'api/RPCTypes.swift').write_text(types[0])
        native = HERE/'ngg2'
        flags = {}
        for source in sorted(native.glob('NG2*.c')):
            flags[source.name] = native_object_flags(source.name, test049=True)
            result = subprocess.run(['clang', '-std=c11', *flags[source.name],
                '-I', str(native), '-c', str(source),
                '-o', str(output/'raster'/(source.stem+'.o'))], capture_output=True, text=True, timeout=120)
            (output/(source.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
            checked(result)
        if len(flags) != 4:
            raise ValueError('native_C_source_set')
        report = {'runtime': runtime_contract(upstream, output, expect_observe_red=True),
                  'native_object_flags': flags, 'device_test': 'not_run'}
        (output/'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['runtime']['baseline_red'])
        return
    elif args.test048_red_only:
        if args.red_only or args.raster_red_only or args.test047_red_only or len(args.paths)!=2:
            parser.error('--test048-red-only requires fixed upstream and output directory')
        upstream,output=args.paths
        output.mkdir(parents=True,exist_ok=True)
        (output/'api').mkdir(exist_ok=True)
        (output/'raster').mkdir(exist_ok=True)
        types=(upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n',1)
        if len(types)!=2:raise ValueError('rpc_types_boundary')
        (output/'api/RPCTypes.swift').write_text(types[0])
        native=HERE/'ngg2'
        for source in sorted(native.glob('NG2*.c')):
            result=subprocess.run(['clang','-std=c11','-O2',
                *(STRICT_PERCEPTION_FP if source.name == 'NG2Perception.c' else []),'-I',str(native),'-c',str(source),
                '-o',str(output/'raster'/(source.stem+'.o'))],capture_output=True,text=True,timeout=120)
            (output/(source.stem+'-compile.txt')).write_text(result.stdout+result.stderr)
            checked(result)
        report={'runtime':runtime_contract(upstream,output,expect_dispatch_red=True),'device_test':'not_run'}
        (output/'ngg2-swift-contract.json').write_text(json.dumps(report,indent=2)+'\n')
        print(report['runtime']['baseline_red'])
        return
    elif args.test047_red_only:
        if args.red_only or args.raster_red_only or len(args.paths)!=2:
            parser.error('--test047-red-only requires fixed upstream and output directory')
        upstream,output=args.paths
        output.mkdir(parents=True,exist_ok=True)
        (output/'api').mkdir(exist_ok=True)
        types=(upstream/'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n',1)
        if len(types)!=2:raise ValueError('rpc_types_boundary')
        (output/'api/RPCTypes.swift').write_text(types[0])
        report={'raster':raster_contract(None,output,expect_native_red=True),
                'runtime':runtime_contract(upstream,output,expect_capture_red=True),'device_test':'not_run'}
        (output/'ngg2-swift-contract.json').write_text(json.dumps(report,indent=2)+'\n')
        print(report['raster']['baseline_red'])
        print(report['raster']['detailed_baseline_red'])
        print(report['runtime']['baseline_red'])
        return
    elif args.raster_red_only:
        if args.red_only or len(args.paths) != 1:
            parser.error('--raster-red-only requires output directory')
        output = args.paths[0]
        report = raster_contract(None, output, expect_red=True)
        report['device_test'] = 'not_run'
        (output / 'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['baseline_red'])
        return
    elif args.red_only:
        if len(args.paths) != 1:
            parser.error('--red-only requires output directory')
        output = args.paths[0]
        observed = execute(BASELINE, output, 'baseline-red')
        require_red(observed)
        report = {'baseline_red': {'compiled': True, 'returncode': 1,
                  'observed': observed.stdout.strip()}, 'device_test': 'not_run'}
    else:
        if len(args.paths) != 2:
            parser.error('requires patched upstream and output directory')
        upstream, output = args.paths
        output.mkdir(parents=True, exist_ok=True)
        baseline = execute(BASELINE, output, 'baseline-red')
        require_red(baseline)
        source = (upstream / 'LoopCtrlUITests/NG2Ticket.swift').read_text()
        observed = execute(source, output, 'production-green')
        checked(observed)
        if not observed.stdout.startswith('PASS 26 pure Swift ticket/drain/heartbeat/authority contracts;') or observed.stderr:
            raise RuntimeError('missing_production_green')
        old = '&& !cancelled && ownerActive && foreground && !locked'
        if source.count(old) != 1: raise ValueError('ticket_mutation_target')
        mutation = execute(source.replace(old, '&& ownerActive && foreground && !locked'), output, 'ticket-mutation-red')
        require_red(mutation)
        boundary = 'now - start <= 1_000_000_000'
        if source.count(boundary) != 1: raise ValueError('authority_freshness_mutation_target')
        authority_mutation = execute(source.replace(boundary, 'now - start < 1_000_000_000'), output, 'authority-boundary-mutation-red')
        require_red(authority_mutation, 'FAIL authority_query_boundary_inclusive')
        report = {'production_green': {'compiled': True, 'returncode': 0,
                  'observed': observed.stdout.strip()}, 'baseline_red': baseline.stdout.strip(),
                  'ticket_mutation_red': mutation.stdout.strip(),
                  'authority_freshness_mutation_red': authority_mutation.stdout.strip(),
                  'api': api_contract(upstream, output), 'raster': raster_contract(upstream, output),
                  'perception_profile': perception_profile_contract(upstream, output),
                  'navigation_profile': navigation_profile_contract(upstream, output),
                  'runtime': runtime_contract(upstream, output), 'daemon':capture_contract(upstream, output),
                  'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted((upstream/'LoopCtrlUITests').glob('NG2*')) if p.is_file()},
                  'device_test': 'not_run'}
    (output / 'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2)+'\n')
    print(observed.stdout, end='')


if __name__ == '__main__':
    main()
