#!/usr/bin/env python3
"""The contract of the patched LoopCtrl's native parts, by running them.

    python3 check_ngg2.py UPSTREAM OUTPUT [--case NAME ...] [--fault NAME ...] [--part NAME ...]

UPSTREAM is LoopCtrl after ``apply_patch.py`` and ``apply_ngg2.py``.  Every part
builds the production source and runs its own cases:

* ticket: the pure Swift rules of a tap (generation, cancel, owner, foreground, lock, time);
* api: the owner of an authenticated call;
* raster: a screenshot becomes the 896x414 picture the core reads (CoreGraphics);
* perception: the strict O2 build of the app reads the same scene as the O0 build;
* runtime: the Runtime with the real C core, a drawn game and a clock of its own.
  Each case of the files in RUNTIME_TESTS runs in its own process, and every
  case that stages a step runs once more with a slow main thread;
* capture: the screenshot daemon's callbacks (Objective-C).

A check that cannot fail proves nothing.  ``FAULTS`` lists deliberate faults: one
change of the product, the case that must notice it and the line it must stop at.
A broken build runs that case alone.  The staged cases use threads, so a broken
build may stop at another line first; it is run again, at most ATTEMPTS times,
and every such stop is printed.  The unbroken product gets no second attempt.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import generate_drawn_shop as drawn_shop

HERE = Path(__file__).resolve().parent
PARTS = ('ticket', 'api', 'raster', 'perception', 'runtime', 'capture')
STRICT_FP = ['-fno-fast-math', '-ffp-contract=off']
# The files of the core, and the readers of the ring's picture in NG2RingKernel/.
NATIVE = ('NG2Beat.c', 'NG2Controller.c', 'NG2Navigation.c', 'NG2Perception.c', 'NG2Ring.c')
KERNEL = ('observe.c', 'icon.c', 'word.c')
CORE = (*NATIVE, *('NG2RingKernel/' + name for name in KERNEL))
RUNTIME_PASS = ('PASS production Runtime public API/capture/raster/real C/main-input/watchdog/drain integration; '
                'UIKit/XCTest/daemon faked')
SLOW_HOST = 'slow-host'
ATTEMPTS = 3
CASE_TIMEOUT = 300


def native_object_flags(name):
    """The app's own profile: Controller and Beat stay O0, the others are strict O2."""
    return ['-O0'] if name in ('NG2Beat.c', 'NG2Controller.c') else ['-O2', *STRICT_FP]


def run(command, output, label, timeout=300):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, errors='replace', timeout=timeout)
    (output / (label + '.txt')).write_text(done.stdout + done.stderr)
    return done


def build(command, output, label, timeout=300):
    done = run(command, output, label + '-compile', timeout)
    if done.returncode:
        raise SystemExit('%s does not compile\n%s' % (label, (done.stdout + done.stderr)[-4000:]))


def green(done, label, start='', end='', allowed=()):
    lines = done.stdout.strip().splitlines()
    errors = [line for line in done.stderr.strip().splitlines() if line not in allowed]
    if done.returncode or errors or not lines or not lines[0].startswith(start) or not lines[-1].endswith(end):
        raise SystemExit('%s: exit %s\n%s' % (label, done.returncode, (done.stdout + done.stderr)[-4000:]))
    return lines[-1]


def last_line(done):
    return (done.stdout.strip().splitlines() or [''])[-1]


def red(done, label, expected):
    if done.returncode != 1 or done.stderr or last_line(done) != 'FAIL ' + expected:
        raise SystemExit('the fault %s was not noticed at %s: exit %s\n%s'
                         % (label, expected, done.returncode, (done.stdout + done.stderr)[-2000:]))
    return last_line(done)


def replaced(source, old, new, label, count=1):
    if source.count(old) != count:
        raise SystemExit('the fault %s: its text is found %d time(s), not %d' % (label, source.count(old), count))
    return source.replace(old, new)


def part_of(source, begin, end, label):
    if source.count(begin) != 1 or source.count(end) != 1:
        raise SystemExit('%s: the marked part is not found once' % label)
    return source[source.index(begin):source.index(end) + len(end)]


# ticket ----------------------------------------------------------------------------------------

def ticket(upstream, output):
    stage = output / 'ticket'; stage.mkdir(parents=True)
    source = (upstream / 'LoopCtrlUITests/NG2Ticket.swift').read_text()

    def tests(text, label):
        (stage / 'NG2Ticket.swift').write_text(text)
        shutil.copyfile(HERE / 'ngg2_ticket_tests.swift', stage / 'main.swift')
        build(['swiftc', stage / 'NG2Ticket.swift', stage / 'main.swift', '-o', stage / label], output, label)
        return run([stage / label], output, label)

    result = {'green': green(tests(source, 'ticket'), 'ticket', 'PASS 26 pure Swift ticket/drain/heartbeat/authority contracts;')}
    for label, old, new, expected in (
            ('ticket-cancel', '&& !cancelled && ownerActive && foreground && !locked', '&& ownerActive && foreground && !locked',
             'cancelled_ticket_not_sent'),
            ('ticket-freshness', 'now - start <= 1_000_000_000', 'now - start < 1_000_000_000', 'authority_query_boundary_inclusive')):
        result[label] = red(tests(replaced(source, old, new, label), label), label, expected)
    return result


# api -------------------------------------------------------------------------------------------

def rpc_types(upstream):
    types = (upstream / 'LoopCtrlKit/RPCTypes.swift').read_text().split('// MARK: - Auth Types\n', 1)
    if len(types) != 2:
        raise SystemExit('RPCTypes.swift: the boundary before the auth types is missing')
    return types[0]


def api(upstream, output):
    stage = output / 'api'; stage.mkdir(parents=True)
    helper = part_of((upstream / 'LoopCtrlKit/JSONRPCServer.swift').read_text(),
                     '// NG-G2 BEGIN authenticated owner projection (tested verbatim).',
                     '// NG-G2 END authenticated owner projection.', 'JSONRPCServer.swift')
    (stage / 'RPCTypes.swift').write_text(rpc_types(upstream))
    shutil.copyfile(HERE / 'ngg2_api_tests.swift', stage / 'main.swift')

    def tests(text, label):
        (stage / 'NG2AuthenticatedOwner.swift').write_text('import Foundation\n' + text + '\n')
        build(['swiftc', stage / 'RPCTypes.swift', stage / 'NG2AuthenticatedOwner.swift', stage / 'main.swift', '-o', stage / label],
              output, label)
        return run([stage / label], output, label)

    result = {'green': green(tests(helper, 'api'), 'api', 'PASS 22 production authenticated owner projection contracts;')}
    broken = tests(replaced(helper, 'native["_necro_owner"] = .string(owner)', '// fault: the owner is not passed on', 'api-owner'), 'api-owner')
    if broken.returncode != 1 or broken.stderr or not last_line(broken).startswith('FAIL authenticated_owner_'):
        raise SystemExit('the fault api-owner was not noticed\n' + broken.stdout + broken.stderr)
    result['api-owner'] = last_line(broken)
    return result


# the C objects of the app --------------------------------------------------------------------------

def native_objects(upstream, output):
    native, stage = upstream / 'LoopCtrlUITests', output / 'native'
    if stage.is_dir():
        return {path.name[:-2] + '.c': path for path in stage.glob('*.o')}
    if {path.name for path in native.glob('NG2*.c')} != set(NATIVE):
        raise SystemExit('the C sources of the app are not ' + ', '.join(NATIVE))
    stage.mkdir(parents=True)
    objects = {}
    for source in [native / name for name in NATIVE] + [native / 'NG2RingKernel' / name for name in KERNEL]:
        objects[source.name] = stage / (source.stem + '.o')
        build(['clang', '-std=c11', *native_object_flags(source.name), '-I', native, '-c', source, '-o', objects[source.name]],
              output, 'native-' + source.stem)
    return objects


# raster ----------------------------------------------------------------------------------------

def raster(upstream, output):
    native, stage = upstream / 'LoopCtrlUITests', output / 'raster'; stage.mkdir(parents=True)
    objects = native_objects(upstream, output)
    source = (native / 'NG2Raster.swift').read_text()
    reference = (HERE / 'ngg2_raster_reference.swift').read_text()
    frozen = reference[reference.index('import Foundation\n'):].replace('enum NG2RasterReference', 'enum NG2Raster')
    if hashlib.sha256(frozen.encode()).hexdigest() != '2c526132b673fa26a0b18390eee24cf76fe19756a7c24906fb0ad17b58e1a3b7':
        raise SystemExit('ngg2_raster_reference.swift is not the frozen reference')
    (stage / 'NG2RasterReference.swift').write_text(reference)
    shutil.copyfile(HERE / 'ngg2_raster_tests.swift', stage / 'main.swift')
    (stage / 'NG2RasterHost.h').write_text('#include "NG2Core.h"\nvoid ng2_raster_spy_reset(void);\nuint64_t ng2_raster_spy_calls(void);\n')
    # The turning function is renamed and called through a counter, in this executable only.
    perception = (native / 'NG2Perception.c').read_text()
    build(['clang', '-std=c11', '-O2', '-I', native, '-c', HERE / 'ngg2_raster_spy.c', '-o', stage / 'spy.o'], output, 'raster-spy')

    def tests(swift, c, label):
        (stage / 'NG2Raster.swift').write_text(swift)
        (stage / 'perception.c').write_text(c)
        build(['clang', '-std=c11', '-O2', *STRICT_FP, '-I', native, '-Dng2_orient_rgba=ng2_orient_rgba_real',
               '-c', stage / 'perception.c', '-o', stage / 'perception.o'], output, label + '-c')
        build(['swiftc', stage / 'NG2Raster.swift', stage / 'NG2RasterReference.swift', stage / 'main.swift',
               '-D', 'NG2_RASTER_HOST_TEST', '-Xcc', '-I' + str(native), '-import-objc-header', stage / 'NG2RasterHost.h',
               *[path for name, path in objects.items() if name != 'NG2Perception.c'], stage / 'perception.o', stage / 'spy.o',
               '-o', stage / label], output, label)
        return run([stage / label], output, label)

    # macOS runners print this line about a missing accelerator during ImageIO's work.
    result = {'green': green(tests(source, perception, 'raster'), 'raster', 'PASS production CoreGraphics',
                             allowed=('IOServiceMatchingfailed for: AppleM2ScalerParavirtDriver',))}
    copy = ('// NG-G2 BEGIN native orientation integer copy.', '// NG-G2 END native orientation integer copy.')
    part_of(source, *copy, 'NG2Raster.swift')
    begin, end = source.rfind('\n', 0, source.index(copy[0])) + 1, source.index('\n', source.index(copy[1])) + 1
    loop = reference[reference.index('        original.withUnsafeBytes { source in\n'):reference.index('        if orientedWidth == outputWidth')]
    loop = ''.join('    ' + line for line in loop.splitlines(keepends=True)) + '            copyPixels = UInt64(orientedWidth * orientedHeight)\n'
    for label, swift, c, expected in (
            ('raster-orientation', source, replaced(perception, 'case 6:sx=y;sy=height-1-x;break;', 'case 6:sx=y;sy=x;break;', 'raster-orientation'),
             'orientation_6_asymmetric_pixels'),
            ('raster-identity', replaced(source, '        if orientation != 1 {\n', '        if true {\n', 'raster-identity'), perception,
             'orientation_1_identity_avoids_pixel_copy actual=6 expected=0'),
            ('raster-backend', source[:begin] + loop + source[end:], perception, 'orientation_8_uses_native_C actual=0 expected=1')):
        result[label] = red(tests(swift, c, label), label, expected)
    return result


# perception -------------------------------------------------------------------------------------

def perception(upstream, output):
    """The app's strict O2 build against an O0 build of the same source, on drawn floors."""
    native, stage = upstream / 'LoopCtrlUITests', output / 'perception'; stage.mkdir(parents=True)
    source = (native / 'NG2Perception.c').read_text()
    public = re.findall(r'^(?!static )[a-z][\w ]*?\s\**(ng2_\w+)\(', source, flags=re.M)
    renames = ['-D%s=ref_%s' % (name, name) for name in public]

    def tests(text, label, reference=source):
        (stage / 'optimized.c').write_text(text); (stage / 'reference.c').write_text(reference)
        build(['clang', '-std=c11', '-O2', *STRICT_FP, '-I', native, '-c', stage / 'optimized.c', '-o', stage / 'optimized.o'], output, label + '-o2')
        build(['clang', '-std=c11', '-O0', *renames, '-I', native, '-c', stage / 'reference.c', '-o', stage / 'reference.o'], output, label + '-o0')
        build(['clang', '-std=c11', '-O2', *STRICT_FP, '-Wall', '-Wextra', '-Werror', '-pedantic', '-I', native, '-I', HERE,
               HERE / 'ngg2_perception_profile_tests.c', HERE / 'ngg2_runtime_scene_fixtures.c',
               stage / 'reference.o', stage / 'optimized.o', '-lm', '-o', stage / label], output, label)
        return run([stage / label], output, label)

    result = {'green': green(tests(source, 'perception'), 'perception', 'PASS strict O2 perception matches unchanged O0;')}
    scene = replaced(source, 'out->gold_peak=(int32_t)peak;', 'out->gold_peak=(int32_t)peak+1;', 'perception-scene')
    result['perception-scene'] = red(tests(scene, 'perception-scene'), 'perception-scene', 'strict_O2_and_unchanged_O0_entire_scene_bytes')
    # The known colours refuse a wrong floor boundary even when both builds agree on it.
    rule = replaced((native / 'NG2ShopPriceGeometry.h').read_text(), '55*r<=100*b+155', '55*r<=100*b', 'perception-floor')
    floor = replaced(source, '#include "NG2ShopPriceGeometry.h"\n', rule, 'perception-floor')
    result['perception-floor'] = red(tests(floor, 'perception-floor', floor), 'perception-floor', 'profile_floor_quantization_known_tile')
    return result


# runtime ---------------------------------------------------------------------------------------

RUNTIME_TESTS = ('ngg2_runtime_support.swift', 'ngg2_runtime_tests.swift', 'ngg2_startup_tests.swift', 'ngg2_cycle_tests.swift',
                 'ngg2_saving_tests.swift')
# The C fixture stands between the Runtime and these three functions of the core.
WATCHED = ('ng2_controller_begin', 'ng2_controller_tick', 'ng2_controller_stop_detail')


def runtime_tests():
    return '\n'.join((HERE / name).read_text() for name in RUNTIME_TESTS) + '\nrequire(ngg2CaseRan, "no_such_case")\nprint("%s")\n' % RUNTIME_PASS


def perception_masks(source):
    """The marks of a lost heart and of a foe's heart, as the core has them."""
    rows = [re.findall(r'static const uint(?:16|32)_t %s\[%d\]=\{[^{}]+\};' % size, source) for size in (('ng2_depleted_rows', 25), ('ng2_actor_heart_rows', 13))]
    if any(len(found) != 1 for found in rows):
        raise SystemExit('NG2Perception.c: the two heart marks are not found')
    return '#include <stdint.h>\n' + '\n'.join(found[0] for found in rows) + '\n'


def runtime_case_names(tests):
    """Every case has one guard with its name: runsCase, cycleCase or savingCase."""
    code = re.sub(r'("(?:\\.|[^"\\\n])*")|//[^\n]*|/\*.*?\*/', lambda found: found.group(1) or '', tests, flags=re.S)
    names = tuple(dict.fromkeys(re.findall(r'\b(?:runsCase|cycleCase|savingCase)\("(\w+)"', code)))
    calls = len(re.findall(r'(?<!func )\b(?:runsCase|cycleCase|savingCase)\((?!name\))', code))
    if not names or calls != len(re.findall(r'\b(?:runsCase|cycleCase|savingCase)\("\w+"', code)):
        raise SystemExit('a case of the Runtime is not named by a literal')
    return names


def slow_host_cases(tests):
    """The cases that admit a staged step: by themselves, or through a helper that does."""
    helpers = {found.group(1) for found in re.finditer(r'^func (\w+)\(.*?^\}', tests, flags=re.M | re.S)
               if 'admitFirstFixtureMove(' in found.group() and 'runsCase(' not in found.group()}
    admits = re.compile(r'(?<!func )\b(?:%s)\(' % '|'.join(sorted(helpers | {'admitFirstFixtureMove'})))
    names, found, inside = (), set(), False
    for line in tests.splitlines():
        started = re.match(r'func (\w+)\(', line)
        if started:
            inside = started.group(1) in helpers
        if line.startswith('final class '):
            names = ()
        names = tuple(re.findall(r'\b(?:runsCase|cycleCase|savingCase)\("(\w+)"', line)) or names
        if not inside and admits.search(line):
            found.update(names)
        if line == '}':
            inside = False
    return tuple(name for name in runtime_case_names(tests) if name in found)


def slice_of(source, after, begin, end):
    at = source.index(begin, source.index(after))
    return source[at:source.index(end, at)]


def worker_analysis(source):
    """The picture is analysed on the control queue, not on the worker."""
    old = slice_of(source, 'private func ', '            let analysisRGBA = NG2RuntimeTestHooks.analysisRGBA?(decoded.rgba) ?? frameRGBA\n',
                   '            #else\n')
    call = slice_of(source, old, '            let analyzed = analysisRGBA.withUnsafeBytes {', 'scene) }\n') + 'scene) }\n'
    source = replaced(source, call, '            #if !NG2_RUNTIME_HOST_TEST\n' + call + '            #endif\n', 'worker-analysis')
    return source.replace(old, '            let scanFrame: () -> (Data, Int32) = {\n    ' + old
        + '    ' + call.replace('let analyzed = ', 'return (analysisRGBA, ').replace('scene) }\n', 'scene) })\n') + '            }\n'
        '            let (analysisRGBA, analyzed) = NG2RuntimeTestHooks.analysisRGBA != nil ? controlQueue.sync(execute: scanFrame) : scanFrame()\n')


def observe_placement(source):
    clock = '                    let observeStart = Self.now()\n'
    gate = '                let committed = run.lock.ng2Locked { () -> Bool in\n'
    source = replaced(source, clock, '', 'observe-start-placement')
    return replaced(source, gate, '                let observeStart = Self.now()\n' + gate, 'observe-start-placement')


def foreground_query(source):
    begin = source.index('            let authorityQueryStart = Self.now()', source.index('    private func prepare('))
    return begin, source.index('\n        }\n        return sample', begin)


def foreground_lock(source):
    begin, end = foreground_query(source)
    return (source[:begin] + '            run.lock.ng2Locked {\n'
            + ''.join('    ' + line for line in source[begin:end].splitlines(keepends=True)) + '\n            }' + source[end:])


def final_query(source):
    begin, end = foreground_query(source)
    query = source[begin:end].replace('            sample = AuthoritySample(', '            let authority = AuthoritySample(')
    return replaced(source[:begin] + source[end:], '            let foreground = authority.foreground\n', query + '\n', 'final-query')


def main_clock(source):
    """The clock of the main thread is read before the wait, for everything but a step."""
    begin = source.index('        DispatchQueue.main.sync {', source.index('    private func execute('))
    end = source.index('                run.inFlight = true', begin)
    gate = source[begin:end]
    stale = replaced(gate, '        DispatchQueue.main.sync {', '        DispatchQueue.main.sync {\n            let early = Self.now()', 'main-clock')
    stale = replaced(stale, 'locked: locked, now: now, notBefore: command.not_before_ns',
                     'locked: locked, now: command.kind == 4 ? now : early, notBefore: command.not_before_ns', 'main-clock')
    stale = replaced(stale, 'ng2_controller_begin(core, command.id, now, foreground ? 1 : 0',
                     'ng2_controller_begin(core, command.id, command.kind == 4 ? now : early, foreground ? 1 : 0', 'main-clock')
    return source[:begin] + stale + source[end:]


def final_generation(source):
    """Neither of the two last gates compares the generation."""
    source = replaced(source, 'run.mainCommandID == command.id && run.generation == generation', 'run.mainCommandID == command.id', 'final-generation')
    return replaced(source, 'expectedGeneration: generation, currentGeneration: run.generation',
                    'expectedGeneration: generation, currentGeneration: generation', 'final-generation', count=2)


def dispatch_record(source):
    begin = source.index('        run.dispatchFailure = [', source.index('    private func recordDispatchFailure('))
    return source[:begin] + source[source.index('\n    }', begin):]


COMMIT = 'guard run.generation == analysisGeneration, run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }'
FAILED = 'guard run.generation == failureGeneration, run.cancelReason == 0, !run.stopped, self.ownerActive(run) else { return false }'
REJECTED = 'guard run.mainCommandID == command.id, run.generation == generation, run.cancelReason == 0 else { return }'
MANIFEST = 'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == id else {'
CHUNK = 'guard exportEligibleLocked(run, generation: generation), run.exportCache?.id == exportID else {'
BYTES = 'if bytes.count > 512 * 1024 || total + bytes.count > run.maximumExportBytes { continue }'
ELIGIBLE = 'return allowed && (generation == nil || generation == run.generation)'
R, C = 'NG2Runtime.swift', 'NG2Controller.c'
PAGED, EVIDENCE, SLOT = 'testPagedResultsPublic', 'testStopEvidenceRetentionPublic', 'testInitialSlotPreparationPublic'
# name: (file, the text or a function that changes the source, its replacement, the case, the line it stops at)
FAULTS = {
    # nothing is captured, kept or sent after the run lost its permission
    'capture-admission': (R, 'guard !run.stopped, run.cancelReason == 0, self.ownerActive(run) else { return nil }', '',
                          'capture_admission_race', 'cancel_between_loop_and_admission_no_capture'),
    'analysis-commit': (R, COMMIT, '', 'analysis_commit_revoked', 'revoked_analysis_never_observed_or_retained_cancel'),
    'analysis-owner': (R, COMMIT, COMMIT.replace(', self.ownerActive(run)', ''),
                       'analysis_commit_revoked', 'revoked_analysis_never_observed_or_retained_owner'),
    'final-lock': (R, '            let locked = LockStateMonitor.shared().isLocked', '            let locked = false',
                   'authority_loss', 'final_authority_loss_no_synth_or_cleanup_lock'),
    'final-generation': (R, final_generation, None, 'final_generation_revocation', 'final_generation_only_revocation_prevents_synth'),
    'authority-origin': (R, 'start: authority.start, end: authority.end, now: now)', 'start: authority.end, end: authority.end, now: now)',
                         'old_authority', 'authority_sample_over_1s_no_synth_query'),
    # a tap is sent once, in its window, and never while something waits under a lock
    'main-admission': (R, '            guard permitted else { return }', '', 'stale_main_clock', 'expired_during_main_admission_no_synth'),
    'main-clock': (R, main_clock, None, 'stale_main_clock', 'expired_during_main_admission_no_synth'),
    'foreground-lock': (R, foreground_lock, None, 'held_foreground_query', 'foreground_IPC_hold_keeps_status_cancel_nonblocking'),
    'final-query': (R, final_query, None, 'prepared_move_final_callback', 'move_foreground_prepared_before_final_callback_is_offered'),
    'move-input': (R, 'result = run.fast?.fastGesture([[(point: point, t: 0.0), (point: point, t: 0.05)]]) ?? (nil, .internalError)',
                   'result = run.fast?.fastTap(x: Double(command.x), y: Double(command.y)) ?? (nil, .internalError)',
                   'prepared_move_final_callback', 'prepared_move_final_has_no_AX_and_one_50ms_gesture'),
    'prepare-token': (R, '        return sample\n', '        run.lock.ng2Locked { run.mainCallbacks.remove(command.id) }\n        return sample\n',
                      'prepared_move_final_callback', 'prepared_move_pipeline_retains_lease_between_prepare_and_final'),
    'worker-analysis': (R, worker_analysis, None, 'pure_analysis_hold', 'pure_analysis_hold_does_not_block_final_MOVE'),
    # a step that was taken back touches nothing when its callback comes late
    'stale-entry': (R, '        guard ownsTicket(run, command, generation: generation) else { return }', '',
                    'replan_stale_callback', 'replan_stale_callback_skips_final_authority_hook'),
    'stale-cleanup': (R, 'run.lock.ng2Locked { run.mainCallbacks.remove(command.id) }',
                      'run.lock.ng2Locked { run.mainCallbacks.remove(command.id); run.mainCommandID = 0 }',
                      'replan_stale_callback', 'replan_replacement_only_one_input'),
    'callback-drain': (R, 'mainOutstanding: run.mainOutstanding, legacyCaptures: legacy)', 'mainOutstanding: false, legacyCaptures: legacy)',
                       'replan_stale_callback', 'replan_queued_stale_callback_keeps_core_and_lease'),
    'legacy-pending': (R, 'if NG2CaptureBridge.pendingRequests != 0 {', 'if false {',
                       'legacy_actual_reply', 'legacy_timeout_actual_request_blocks_native_run'),
    # what the core is told, and when
    'motion-clock': (R, 'ng2_controller_tick(core, Self.now(), run.foreground',
                     'ng2_controller_tick(core, status.input_state == 3 && status.inputs > 0 ? now : Self.now(), run.foreground',
                     'motion_deadline_late', 'motion_deadline_rechecked_after_analysis_before_next_tick'),
    'observe-start-connection': (R, '"observe_start_ns": number(sample.observeStart),', '',
                                 'observe_start_committed_boundary', 'MISSING_observe_start_ns'),
    'observe-start-placement': (R, observe_placement, None, 'observe_start_committed_boundary', 'observe_start_actual_committed_C_entry'),
    'initial-slot-early-publication': (C, 'if(p->initial_slot_not_before-now>INITIAL_PUBLICATION)return 0;', '',
                                       SLOT, 'startup_publication_waits_for_latest_three_changes_without_replan_budget'),
    'initial-slot-missing-preparation-margin': (C, 'p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);',
                                                'p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns);',
                                                SLOT, 'startup_first_slot_reserves_foreground_preparation_margin'),
    # the first failure is what the record says
    'capture-failure-connection': (R, 'commitCaptureFailure(run, generation: before.3, id: before.0, start: start, end: captureEnd, failure: failure)', '',
                                   'capture_failure_nil_reply', 'capture_failure_actual_nil_reply_is_reported'),
    'capture-failure-generation': (R, FAILED, FAILED.replace('run.generation == failureGeneration, ', ''),
                                   'old_failure_generation', 'capture_failure_generation_only_revocation_does_not_publish'),
    'capture-failure-first': (R, 'guard run.captureFailure == nil else { return false }', '',
                              'first_failure_wins', 'capture_failure_first_record_is_immutable'),
    'capture-failure-orientation': (R, 'orientation: frame.diagnosticOrientation))', 'orientation: trace.orientation))',
                                    'invalid_analysis', 'capture_failure_real_C_analysis_rejection_is_reported'),
    'dispatch-failure-connection': (R, dispatch_record, None, 'dispatch_failure_codes',
                                    'dispatch_failure_actual_producer_exact_schema_and_reason_foreground'),
    'dispatch-failure-query-start': (R, '"query_start_ns": authority.start == 0 ? .null : number(authority.start)',
                                     '"query_start_ns": authority.start == 0 ? .null : number(authority.end)', 'dispatch_failure_codes',
                                     'dispatch_failure_actual_producer_exact_schema_and_reason_foreground'),
    'dispatch-failure-first': (R, 'guard command.kind == 4, run.dispatchFailure == nil else { return }', 'guard command.kind == 4 else { return }',
                               'competing_dispatch_record', 'dispatch_failure_first_record_is_immutable'),
    'dispatch-failure-generation': (R, REJECTED, REJECTED.replace(', run.generation == generation', ''),
                                    'competing_dispatch_record', 'dispatch_failure_stale_generation_does_not_publish'),
    'dispatch-failure-command': (R, REJECTED, REJECTED.replace('run.mainCommandID == command.id, ', ''),
                                 'competing_dispatch_record', 'dispatch_failure_stale_command_does_not_publish'),
    # the pictures that explain a stop are kept, and the export is one unchanging copy
    'difference-reference': (R, '                required.insert(change.source_capture_id); required.insert(change.observed_capture_id)\n', '',
                             'rejected_difference_pins', 'rejected_difference_frames_pinned_beyond_recent_window'),
    'raster-trace': (R, 'run.rasterSamples.append(NG2RasterSample(id: frame.id, trace: frame.rasterTrace))', '',
                     'raster_trace', 'raster_trace_first_and_latest_retention_31'),
    'stop-evidence-pin-priority': (R, '            let priority = priorityCaptureIDs(run)',
                                   '            let priority = [run.terminalCaptureID, run.found?.id, run.initial?.id].compactMap { $0 }',
                                   EVIDENCE, 'stop_evidence_latest_scene_comparisons_survive_pin_saturation'),
    'stop-evidence-selection-priority': (R, '        let priority = needed.compactMap { available[$0] }',
                                         '        let priority = [run.images.last, run.found, run.initial].compactMap { $0 }',
                                         EVIDENCE, 'stop_evidence_latest_comparisons_precede_selection_and_4MiB_budget'),
    'export-manifest-reply-owner': (R, MANIFEST, 'guard current === run, run.exportCache?.id == id else {',
                                    PAGED, 'paged_cached_manifest_reply_rechecks_auth_owner'),
    'export-manifest-reply-current': (R, MANIFEST, 'guard (current !== run ? (ownerActive(run) && generation == run.generation) : '
                                      '(exportEligibleLocked(run, generation: generation) && run.exportCache?.id == id)) else {',
                                      PAGED, 'paged_cached_manifest_reply_rechecks_current_run'),
    'export-chunk-reply-owner': (R, CHUNK, 'guard current === run, run.exportCache?.id == exportID else {',
                                 PAGED, 'paged_cached_chunk_reply_rechecks_auth_owner'),
    'export-chunk-reply-current': (R, CHUNK, 'guard (current !== run ? (ownerActive(run) && generation == run.generation) : '
                                   '(exportEligibleLocked(run, generation: generation) && run.exportCache?.id == exportID)) else {',
                                   PAGED, 'paged_cached_chunk_reply_rechecks_current_run'),
    'export-chunk-offset': (R, '"capture_id": .int(captureID), "offset": .int(offset)', '"capture_id": .int(captureID), "offset": .int(0)',
                            PAGED, 'paged_chunk_identity_offset_and_digest_bound'),
    'export-parallel-build': (R, 'guard run.exportBuildID == nil else { return .busy }', '',
                              PAGED, 'paged_parallel_build_and_new_run_do_not_amplify_cache'),
    'export-per-image-boundary': (R, BYTES, BYTES.replace('bytes.count > 512', 'bytes.count >= 512'),
                                  PAGED, 'paged_exact_per_image_aggregate_and_image_count_budget_524288'),
    'export-total-boundary': (R, BYTES, BYTES.replace('total + bytes.count > run', 'total + bytes.count >= run'),
                              PAGED, 'paged_exact_per_image_aggregate_and_image_count_budget_524288'),
    'export-selection-count': (R, 'return Array(frames.prefix(evidencePinLimit(run)))', 'return Array(frames.prefix(evidencePinLimit(run) + 1))',
                               PAGED, 'paged_24_retained_frames_select_only_original_20_image_budget'),
    'export-manifest-immutable': (R, 'return (manifest, nil)',
                                  'var refreshed = manifest; if (run.report["moves"]?.intValue ?? 0) == 0 { var snapshot = manifest["report"]?.objectValue ?? [:]; '
                                  'snapshot["device_now_ns"] = number(Self.now()); refreshed["report"] = .object(snapshot) }; return (refreshed, nil)',
                                  PAGED, 'paged_cached_manifest_is_immutable_including_report'),
    'export-stale-generation-cache': (R, ELIGIBLE, 'if generation != nil && generation != run.generation { run.exportCache = nil }; ' + ELIGIBLE,
                                      PAGED, 'paged_late_old_generation_reply_preserves_new_export_cache'),
    'export-retired-raw-storage': (R, 'old.images.removeAll(); old.pinned.removeAll()\n                        '
                                   'old.initial = nil; old.found = nil; old.latest = nil', '',
                                   PAGED, 'paged_replacement_retires_previous_raw_and_encoded_storage'),
    # a run of several shops lets go only when its judgement and its writer have returned
    'cycle-drain': (R, '                    && !(run.cycle?.workerBusy ?? false) && (run.cycle == nil || run.cycle!.terminalPersisted)', '',
                    'worker_cancel_drain', 'cycle094_cancel_holds_lease_until_worker_and_main_return'),
    'cycle-unknown-projection': (R, '"native_inflight": .bool(run.inFlight && !drained)', '"native_inflight": .bool(run.inFlight)',
                                 'started_unknown_completion', 'cycle094_unknown_synth_actual_drain_projection'),
}


def broken_source(name, sources):
    file, old, new, _, _ = FAULTS[name]
    text = old(sources[file]) if callable(old) else replaced(sources[file], old, new or '// fault: ' + name + '\n' * old.endswith('\n'), name)
    if text == sources[file]:
        raise SystemExit('the fault %s changes nothing' % name)
    return file, text


def runtime(upstream, output, cases=None, faults=None):
    native, stage = upstream / 'LoopCtrlUITests', output / 'runtime'; stage.mkdir(parents=True)
    objects = native_objects(upstream, output)
    (stage / 'Bridge.h').write_text(''.join('#include "%s"\n' % name for name in (
        'NG2Core.h', 'NG2Controller.h', 'NG2Ring.h', 'ngg2_runtime_scene_fixtures.h', 'ngg2_cycle_runtime_fixture.h')))
    (stage / 'perception_masks.h').write_text(perception_masks((native / 'NG2Perception.c').read_text()))
    drawn_shop.generate(stage / 'drawn_shop.h')
    for name in ('ngg2_runtime_scene_fixtures', 'ngg2_cycle_runtime_fixture'):
        build(['clang', '-std=c11', '-O2', '-Wall', '-Wextra', '-I', HERE, '-I', stage, '-I', native, '-c', HERE / (name + '.c'), '-o', stage / (name + '.o')],
              output, 'runtime-' + name)

    def controller(source, target, label):
        build(['clang', '-std=c11', *native_object_flags(C), *['-D%s=%s_actual' % (name, name) for name in WATCHED], '-I', native, '-c', source, '-o', target],
              output, label)

    controller(native / C, stage / 'controller.o', 'runtime-controller')
    objects[C] = stage / 'controller.o'
    tests = runtime_tests()
    names = runtime_case_names(tests)
    (stage / 'RPCTypes.swift').write_text(rpc_types(upstream))
    (stage / 'main.swift').write_text(tests)
    sources = {name: (native / name).read_text() for name in (R, C)}

    def compiled(label, changed=None):
        """One executable; `changed` is one source with a fault in it."""
        folder = stage / label; folder.mkdir()
        linked, texts = dict(objects), dict(sources)
        if changed:
            texts[changed[0]] = changed[1]
        (folder / R).write_text(texts[R] + (HERE / 'ngg2_runtime_host.swift').read_text())
        if changed and changed[0] == C:
            (folder / C).write_text(changed[1])
            linked[C] = folder / 'changed.o'
            controller(folder / C, linked[C], 'runtime-%s-c' % label)
        build(['swiftc', stage / 'RPCTypes.swift', native / 'NG2Ticket.swift', native / 'NG2Raster.swift', native / 'NG2CycleWire.swift',
               native / 'NG2CycleSpool.swift', native / 'NG2CycleExport.swift', upstream / 'LoopCtrlKit/NG2LoopStore.swift',
               native / 'NG2LoopDriver.swift', folder / R, HERE / 'ngg2_runtime_fakes.swift', stage / 'main.swift',
               '-D', 'NG2_RUNTIME_HOST_TEST', '-Xcc', '-I' + str(native), '-Xcc', '-I' + str(HERE), '-import-objc-header', stage / 'Bridge.h',
               *linked.values(), *stage.glob('ngg2_*.o'), '-o', folder / 'tests'], output, 'runtime-' + label, 900)
        return folder / 'tests'

    def attempt(program, label, *arguments):
        try:
            return run([program, *arguments], output, label, CASE_TIMEOUT)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess([str(program)], 'timeout', '', '')

    broken = sorted(FAULTS) if faults is None else faults
    with ThreadPoolExecutor(max(1, min(3, (os.cpu_count() or 1) - 1))) as pool:
        product = pool.submit(compiled, 'product')
        built = {name: pool.submit(compiled, name, broken_source(name, sources)) for name in broken}
        product, built = product.result(), {name: one.result() for name, one in built.items()}
    result, failed = {'cases': [], 'faults': {}}, []
    chosen = names if cases is None else cases
    for arguments in [(name,) for name in chosen] + [(name, SLOW_HOST) for name in slow_host_cases(tests) if name in chosen]:
        label = ' '.join(arguments)
        done = attempt(product, 'case-' + '-'.join(arguments), *arguments)
        good = done.returncode == 0 and not done.stderr and last_line(done) == RUNTIME_PASS
        print('CASE %s %s%s' % (label, 'PASS' if good else 'FAIL',
              '' if good else ' exit %s %s %s' % (done.returncode, last_line(done)[:300], done.stderr[-300:])), flush=True)
        (result['cases'] if good else failed).append(label)
    for name in broken:
        case, expected = FAULTS[name][3:]
        for count in range(1, ATTEMPTS + 1):
            done = attempt(built[name], 'fault-%s-%d' % (name, count), case)
            stopped = done.returncode == 1 and not done.stderr and last_line(done).startswith('FAIL ')
            if not stopped or last_line(done) == 'FAIL ' + expected:
                break
            print('OFF-TARGET %s attempt %d of %d stopped at %s' % (name, count, ATTEMPTS, last_line(done)), flush=True)
        good = stopped and last_line(done) == 'FAIL ' + expected
        print('FAULT %s %s' % (name, 'noticed' if good else 'NOT NOTICED at %s: exit %s %s' % (expected, done.returncode, last_line(done)[:300])), flush=True)
        if good:
            result['faults'][name] = expected
        else:
            failed.append('fault ' + name)
    if failed:
        raise SystemExit('runtime: %d failed: %s' % (len(failed), ', '.join(failed)))
    return result


# capture ---------------------------------------------------------------------------------------

def capture(upstream, output):
    native, stage = upstream / 'LoopCtrlUITests', output / 'capture'; stage.mkdir(parents=True)
    shutil.copyfile(HERE / 'ngg2_capture_host.h', stage / 'NG2CaptureHostTest.h')
    shutil.copyfile(HERE / 'ngg2_capture_tests.m', stage / 'main.m')
    sources = {name: (native / name).read_text() for name in ('ObjCException.m', 'NG2CaptureBridge.m')}

    def tests(label, **changed):
        for name, text in sources.items():
            (stage / name).write_text(changed.get(Path(name).stem, text))
        build(['clang', '-fobjc-arc', '-fblocks', '-DNG2_CAPTURE_HOST_TEST=1', '-I', stage, '-I', native, *[stage / name for name in sources],
               stage / 'main.m', '-framework', 'Foundation', '-framework', 'CoreGraphics', '-o', stage / label], output, label)
        return run([stage / label], output, label)

    result = {'green': green(tests('capture'), 'capture', 'PASS production legacy timeout and native daemon callback exclusion;')}
    for label, name, old, expected in (
            ('capture-legacy', 'ObjCException', '[NG2CaptureBridge legacyRequestEnded];', 'legacy_actual_reply_releases_pending'),
            ('capture-native', 'NG2CaptureBridge', '[self legacyRequestEnded];', 'native_actual_reply_releases_pending')):
        text = replaced(sources[name + '.m'], old, '// fault: the reply does not end the request', label)
        result[label] = red(tests(label, **{name: text}), label, expected)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--part', nargs='+', choices=PARTS, default=PARTS)
    parser.add_argument('--case', nargs='*', help='only these cases of the Runtime')
    parser.add_argument('--fault', nargs='*', choices=sorted(FAULTS), help='only these faults of the Runtime')
    args = parser.parse_args(argv)
    upstream, output = args.upstream.resolve(), args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit('the output folder is not empty')
    output.mkdir(parents=True, exist_ok=True)
    report = {'device_test': 'not_run', 'parts': {}}
    for name in args.part:
        print('PART ' + name, flush=True)
        report['parts'][name] = (runtime(upstream, output, args.case, args.fault) if name == 'runtime'
                                 else globals()[name](upstream, output))
    report['source_sha256'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                               for path in sorted((upstream / 'LoopCtrlUITests').glob('NG2*')) if path.is_file()}
    (output / 'ngg2-swift-contract.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS check_ngg2: ' + ', '.join(args.part))


if __name__ == '__main__':
    main()
