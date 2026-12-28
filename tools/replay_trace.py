#!/usr/bin/env python3
"""Decode and replay the TEST142 controller trace of a received run.

Each run's terminal record carries ``payload.controller.trace``: every call
that changed the native controller (arguments, result, Scene and structure
inputs), the Scene of every observation with the controller status right
after it (and an irregular frame's observation), and, when it fitted, a
saved controller state image with every later signature.  A version 2 trace
(TEST143) also keeps, for the whole run, the frame on which the controller
decided about each level: the latest Scene at its first command there and at
each PAUSE.  ``replay`` refuses a trace whose struct sizes differ from the
controller it compiles.  The data are diagnostic only; nothing on the device
reads them.  Raw run ZIPs stay outside Git.

Usage::

    replay_trace.py timeline SOURCE [--ticks]
    replay_trace.py decisions SOURCE [--out DIR]
    replay_trace.py replay SOURCE [--core DIR] [--fp-contract on|off]
    replay_trace.py corpus PATH... [--core DIR] [--fp-contract on|off]
    replay_trace.py explain SOURCE [--call N] [--core DIR] [--fp-contract on|off]

``corpus`` replays every trace found under the PATHs (run ZIPs, folders of
them, terminal records) with one core and prints, per run, ``same`` or the
first call that differs; run it on every received trace with the recorded
core (expect ``same``) and with a changed core (the first difference should be
the intended one).  ``explain`` names the lines of NG2Controller.c executed by
one call (default: the call after which the controller first reports
terminal), with the lines that set the stop reason first.  It compiles the
core with ``gcc --coverage`` and replays twice in child processes, up to the
call before and up to the call, and subtracts the line counts of ``gcov``.

``decisions`` lists the kept decisions and, with ``--out``, draws each frame
(the quarter-size gray picture the controller compares, three times enlarged)
as a PNG; the capture number names the full picture in the run's ``images/``
when the phone kept it.

SOURCE is a received run ZIP (``test-126-<run>.zip``), a directory holding
one, or a terminal record JSON.  ``replay`` compiles the controller with
``tools/replay_trace_shim.c``, loads the saved image, gives it the same calls
in the same order and reports the first call whose result, issued command or
following status differs from the record.  The phone builds NG2Controller.c
and NG2Beat.c at -O0 with the compiler's default floating-point contraction;
``--fp-contract on`` (the default) compiles them the same way here and adds
``-mfma`` on x86-64 so that a contracted multiply-add is fused as on arm64.
Whether this matches the phone bit for bit is checked by the replay itself.
"""
import argparse
import base64
import ctypes as C
import hashlib
import io
import json
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

# python3 -I (used for untrusted ZIPs) leaves this folder off sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_sources  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'patches/loopctrl/ngg2'
SHIM = Path(__file__).resolve().parent / 'replay_trace_shim.c'
SCHEMA = 'ngg2-replay-trace-v1'
MAGIC = b'NG2TRACE'
HEADER = 128
CALL = struct.Struct('<IHHiIII7Q')
KINDS = {1: 'CREATE', 2: 'CREATE_CYCLE', 3: 'OBSERVE', 4: 'OBSERVE_AT', 5: 'OBSERVE_IRREGULAR_AT',
         6: 'TICK', 7: 'BEGIN', 8: 'COMPLETE', 9: 'CANCEL', 10: 'CYCLE_WORKER_BEGIN',
         11: 'CYCLE_ASSESS', 12: 'CYCLE_DURABLE', 13: 'CYCLE_INTENT_COMMIT',
         14: 'CYCLE_OUTCOME_COMMIT', 15: 'CYCLE_FAIL', 16: 'CYCLE_STORAGE_FAILED',
         17: 'IRREGULAR_RING_SETTLED', 18: 'IRREGULAR_DURABLE', 19: 'IRREGULAR_INTENT_COMMIT',
         20: 'IRREGULAR_OUTCOME_COMMIT', 21: 'IRREGULAR_STORAGE_FAILED', 22: 'ENABLE_IRREGULAR',
         23: 'ENABLE_RESTART_YIELD', 24: 'RESTART_YIELD_GOODS', 25: 'RESTART_YIELD_PERMIT',
         26: 'ENABLE_CONTINUOUS', 27: 'ENABLE_INITIAL_RESTART', 28: 'CONTINUOUS_FINISH',
         29: 'CRACK_AT'}
SCENE_KINDS = (3, 4, 5, 24)
VOID_KINDS = (5, 9)
LAYOUT_FIELDS = ('image_bytes', 'scene_bytes', 'signature_offset', 'signature_bytes', 'status_bytes',
                 'call_record', 'scene_record', 'blob_bytes', 'abi_version', 'irregular_observation_bytes')
HEADER_FIELDS = ('version', 'header_bytes', 'level', 'image_bytes', 'scene_bytes', 'signature_offset',
                 'signature_bytes', 'status_bytes', 'call_record', 'scene_record', 'blob_bytes',
                 'calls_total', 'scenes_total', 'blobs_total', 'images_total', 'first_call', 'call_count',
                 'first_scene', 'scene_count', 'first_blob', 'blob_count', 'signature_count',
                 'image_present', 'image_call', 'image_scene', 'abi_version', 'irregular_observation_bytes',
                 'decisions_total', 'decision_count', 'decision_record')
# A decision: Scene number, TICK sequence, command id, kind, direction, restarts, stored (1: its frame
# follows the Scene record), the command's source capture, the Scene's capture.
DECISION = struct.Struct('<IIQiiIIQQ')
ACTIONS = {0: 'NONE', 1: 'RESUME', 2: 'PAUSE', 3: 'RESTART', 4: 'MOVE', 5: 'DEATH_CONTINUE'}
PHASES = {0: 'SEARCH', 1: 'FLOOR', 2: 'PAUSE', 3: 'RESTART', 4: 'SYNC', 5: 'WALK', 6: 'FINISH', 7: 'DONE'}
# The signature the phone records: the 896x416 analysis frame at one quarter.
FRAMES = {23296: (224, 104)}
STATUS_FIELDS = (
    [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)]
    + [(name, C.c_int32) for name in ('phase', 'reason', 'terminal', 'goods', 'paused', 'input_state', 'inputs',
                                      'moves', 'door_changes', 'terrain_changes', 'restarts', 'x', 'y',
                                      'lead_confirmed')]
    + [(name, C.c_uint64) for name in ('started_ns', 'walk_started_ns', 'ended_ns', 'first_move_ns',
                                       'last_capture_id', 'last_capture_start_ns', 'last_capture_end_ns',
                                       'last_completed_id', 'current_command_id', 'last_ordinal',
                                       'next_target_ns', 'lead_ns', 'capture_count', 'accepted_frames',
                                       'discarded_frames', 'beat_period_ns')])


class Status(C.Structure):
    _fields_ = STATUS_FIELDS


class Command(C.Structure):
    _fields_ = ([(name, C.c_uint64) for name in ('id', 'ordinal', 'target_ns', 'not_before_ns', 'deadline_ns',
                                                 'source_capture_id', 'source_start_ns', 'phase_sample_ns')]
                + [(name, C.c_int32) for name in ('kind', 'direction', 'x', 'y')])


class TraceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise TraceError(message)


class Trace:
    """The parsed export: header, calls, Scene records, signatures, structures, image."""

    def __init__(self, raw):
        require(len(raw) >= HEADER and raw[:8] == MAGIC, 'not an NG2TRACE export')
        self.raw = bytes(raw)
        values = struct.unpack_from('<%dI' % len(HEADER_FIELDS), raw, 8)
        self.header = dict(zip(HEADER_FIELDS, values))
        h = self.header
        require(h['version'] in (1, 2) and h['header_bytes'] == HEADER and h['call_record'] == CALL.size,
                'unsupported trace version or layout')
        require(h['scene_record'] == 16 + h['scene_bytes'] - h['signature_bytes'] + h['status_bytes']
                + h['irregular_observation_bytes'], 'Scene record size differs')
        require(h['status_bytes'] == C.sizeof(Status), 'status size differs from this tool')
        if h['version'] == 1:
            require(not (h['decisions_total'] or h['decision_count'] or h['decision_record']),
                    'a version 1 trace cannot hold decisions')
        else:
            require(h['decision_record'] == DECISION.size + h['scene_record'], 'decision record size differs')
        at = HEADER
        self.calls = []
        for _ in range(h['call_count']):
            sequence, kind, _, result, scene, blob, check, *args = CALL.unpack_from(raw, at)
            self.calls.append(dict(sequence=sequence, kind=kind, result=result, scene=scene, blob=blob,
                                   check=check, a=args))
            at += CALL.size
        self.scenes = {}
        rest = h['scene_bytes'] - h['signature_bytes']

        def scene_record(at):
            require(at + h['scene_record'] <= len(raw), 'trace length differs from its header')
            call, kind, digest = struct.unpack_from('<IIQ', raw, at)
            body = raw[at + 16:at + 16 + rest]
            after = raw[at + 16 + rest:at + 16 + rest + h['status_bytes']]
            observation = raw[at + 16 + rest + h['status_bytes']:at + h['scene_record']]
            return dict(call=call, kind=kind, signature_hash=digest, body=body, after=after, observation=observation)

        for index in range(h['scene_count']):
            self.scenes[h['first_scene'] + index] = scene_record(at)
            at += h['scene_record']
        self.signatures = {}
        previous = None
        for _ in range(h['signature_count']):
            number, delta = struct.unpack_from('<II', raw, at)
            data = raw[at + 8:at + 8 + h['signature_bytes']]
            if delta:
                require(previous is not None and previous[0] == number - 1, 'signature delta without its base')
                data = bytes((a + b) & 255 for a, b in zip(data, previous[1]))
            require(fnv(data) == self.scenes.get(number, {}).get('signature_hash'),
                    'signature %d does not match its Scene record' % number)
            self.signatures[number] = data
            previous = (number, data)
            at += 8 + h['signature_bytes']
        self.blobs = {}
        for _ in range(h['blob_count']):
            call, kind, size, number = struct.unpack_from('<IIII', raw, at)
            self.blobs[number] = dict(call=call, kind=kind, size=size,
                                      data=raw[at + 16:at + 16 + h['blob_bytes']])
            at += 16 + h['blob_bytes']
        self.decisions = []
        for index in range(h['decision_count']):
            require(at + DECISION.size <= len(raw), 'trace length differs from its header')
            number, call, command, kind, direction, restarts, stored, source, capture = DECISION.unpack_from(raw, at)
            record = scene_record(at + DECISION.size)
            at += h['decision_record']
            if stored:
                signature = raw[at:at + h['signature_bytes']]
                require(len(signature) == h['signature_bytes'], 'trace length differs from its header')
                at += h['signature_bytes']
            else:
                signature = self.signatures.get(number)
                require(signature is not None, 'decision %d: its frame is not among the kept signatures' % index)
            require(fnv(signature) == record['signature_hash'],
                    'decision %d: its frame does not match its Scene record' % index)
            self.decisions.append(dict(scene=number, call=call, command=command, kind=kind, direction=direction,
                                       restarts=restarts, stored=stored, source_capture=source, capture=capture,
                                       record=record, signature=signature))
        self.image = None
        if h['image_present']:
            self.image = raw[at:at + h['image_bytes']]
            at += h['image_bytes']
        require(at == len(raw), 'trace length differs from its header')

    def scene_bytes(self, number):
        """The full NG2Scene, with its signature when the trace kept it."""
        h, record = self.header, self.scenes[number]
        signature = self.signatures.get(number)
        if signature is None:
            return None
        offset = h['signature_offset']
        return reread(record['body'][:offset] + signature + record['body'][offset:])


def gray_png(pixels, width, height, scale=1):
    """An 8-bit grayscale PNG of ``pixels``, each repeated ``scale`` times in both directions."""
    require(width > 0 and height > 0 and len(pixels) == width * height, 'frame bytes differ from %dx%d' % (width, height))
    rows = bytearray()
    for y in range(height):
        row = bytes(value for value in pixels[y * width:(y + 1) * width] for _ in range(scale))
        rows += (b'\0' + row) * scale

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width * scale, height * scale, 8, 0, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(rows), 9)) + chunk(b'IEND', b''))


def decisions(trace, folder=None, out=None):
    """List the kept decisions; with ``folder``, draw each frame there."""
    out = out or sys.stdout
    h = trace.header
    if h['version'] < 2:
        print('this trace was recorded before decisions were kept (version %d)' % h['version'], file=out)
        return
    print('decisions: %d kept of %d (the frame behind the first command of each level and behind each PAUSE)'
          % (h['decision_count'], h['decisions_total']), file=out)
    for index, row in enumerate(trace.decisions):
        after = status(row['record']['after'])
        state, _, gold, peak, goods = struct.unpack_from('<5i', row['record']['body'], 8)
        line = 'restarts %d: scene %d (capture %s), command %d %s' % (
            row['restarts'], row['scene'], row['capture'] or '?', row['command'],
            ACTIONS.get(row['kind'], str(row['kind'])))
        if row['kind'] == 4:
            line += ' direction %d' % row['direction']
        if row['source_capture'] != row['capture']:
            line += ', decided on capture %d' % row['source_capture']
        line += ' | scene state=%d gold=%d/%d goods=%d | phase=%s xy=(%d,%d) moves=%d' % (
            state, gold, peak, goods, PHASES.get(after.phase, str(after.phase)), after.x, after.y, after.moves)
        if folder is not None:
            size = FRAMES.get(len(row['signature']))
            if size is None:
                line += ' | not drawn (a frame of %d bytes has no known size)' % len(row['signature'])
            else:
                folder = Path(folder)
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / ('decision-%02d-restarts-%02d-scene-%06d.png' % (index, row['restarts'], row['scene']))
                path.write_bytes(gray_png(row['signature'], size[0], size[1], 3))
                line += ' | %s' % path
        print(line, file=out)


def fnv(data):
    value = 14695981039346656037
    for byte in data:
        value = ((value ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return value


def check(data):
    """FNV-1a 32 of an issued command, never 0, as the controller records it."""
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value or 1


def status(data):
    return Status.from_buffer_copy(data)


def decode(entry):
    """The raw export of a ``controller.trace`` object; lengths and hash are checked.

    The device deflates with Apple's COMPRESSION_ZLIB, which writes raw
    DEFLATE (RFC 1951) without a zlib header.
    """
    require(type(entry) is dict and entry.get('schema') == SCHEMA, 'no %s object' % SCHEMA)
    require('data_base64' in entry, 'trace omitted on the device: %s (room %s bytes, candidates %s)'
            % (entry.get('omitted'), entry.get('limit_bytes'), entry.get('candidates')))
    require(entry.get('encoding') == 'deflate-raw', 'unknown trace encoding %r' % entry.get('encoding'))
    try:
        packed = base64.b64decode(entry['data_base64'], validate=True)
    except (TypeError, ValueError) as error:
        raise TraceError('trace data is not base64: %s' % error) from None
    require(len(packed) == entry.get('compressed_bytes'), 'compressed trace length differs from its record')
    inflater = zlib.decompressobj(-15)
    try:
        raw = inflater.decompress(packed) + inflater.flush()
    except zlib.error as error:
        raise TraceError('trace data is not raw deflate: %s' % error) from None
    require(inflater.eof and not inflater.unused_data, 'trace deflate stream is truncated or has trailing bytes')
    require(len(raw) == entry.get('raw_bytes') and hashlib.sha256(raw).hexdigest() == entry.get('raw_sha256'),
            'trace bytes differ from their recorded hash')
    return raw


def load(source):
    """(terminal record, trace entry) from a run ZIP, a directory or a JSON file."""
    if not isinstance(source, run_sources.Inner):
        source = Path(source)
    if not isinstance(source, run_sources.Inner) and source.is_dir():
        candidates = sorted(source.rglob('test-126-*.zip')) or sorted(source.rglob('record-*-terminal.json'))
        require(len(candidates) == 1, 'expected one run ZIP or terminal record in %s' % source)
        source = candidates[0]
    if source.suffix == '.zip':
        with run_sources.open_zip(source) as archive:
            names = [n for n in archive.namelist() if re.search(r'/records/record-\d+-terminal\.json$', n)]
            require(len(names) == 1, 'expected one terminal record in %s' % source.name)
            terminal = json.loads(archive.read(names[0]))
    else:
        terminal = json.loads(source.read_text())
    controller = terminal.get('payload', {}).get('controller') or {}
    require('trace' in controller, 'this run has no controller trace (built before TEST142)')
    return terminal, controller['trace']


PARTS_SCHEMA = 'ngg2-trace-parts-v1'
PART_RECORD_SCHEMA = 'ngg2-trace-part-v1'
PART_RECORD = re.compile(r'(?:^|/)record-(\d{4})-trace_part\.json$')
TERMINAL_RECORD = re.compile(r'(?:^|/)record-(\d{4})-terminal\.json$')


def decode_part(entry):
    """The raw bytes of one part of a `trace_part` record; lengths and hash are checked."""
    require(type(entry) is dict and type(entry.get('data_base64')) is str, 'a trace part without its data')
    try:
        packed = base64.b64decode(entry['data_base64'], validate=True)
    except (TypeError, ValueError) as error:
        raise TraceError('trace part data is not base64: %s' % error) from None
    require(len(packed) == entry.get('compressed_bytes'), 'trace part %s: compressed length differs' % entry.get('number'))
    inflater = zlib.decompressobj(-15)
    try:
        raw = inflater.decompress(packed) + inflater.flush()
    except zlib.error as error:
        raise TraceError('trace part data is not raw deflate: %s' % error) from None
    require(inflater.eof and not inflater.unused_data, 'trace part deflate stream is truncated or has trailing bytes')
    require(len(raw) == entry.get('raw_bytes') and hashlib.sha256(raw).hexdigest() == entry.get('raw_sha256'),
            'trace part %s bytes differ from their recorded hash' % entry.get('number'))
    return raw


def _record_files(source):
    """{sequence: (kind, bytes)} of the records of a run ZIP, records ZIP or records directory."""
    if not isinstance(source, run_sources.Inner):
        source = Path(source)
    if not isinstance(source, run_sources.Inner) and source.is_dir():
        candidates = sorted(source.rglob('test-126-*.zip')) or sorted(source.rglob('record-*-terminal.json'))
        require(len(candidates) == 1, 'expected one run ZIP or terminal record in %s' % source)
        source = candidates[0]
    files = {}
    if source.suffix == '.zip':
        with run_sources.open_zip(source) as archive:
            for name in archive.namelist():
                for kind, pattern in (('trace_part', PART_RECORD), ('terminal', TERMINAL_RECORD)):
                    found = pattern.search(name)
                    if found and '/records/' in '/' + name:
                        require(int(found.group(1)) not in files, 'two records numbered %s' % found.group(1))
                        files[int(found.group(1))] = (kind, archive.read(name))
    else:
        for path in sorted(source.parent.iterdir()):
            for kind, pattern in (('trace_part', PART_RECORD), ('terminal', TERMINAL_RECORD)):
                found = pattern.search(path.name)
                if found:
                    files[int(found.group(1))] = (kind, path.read_bytes())
    return files


def load_parts(source):
    """TEST146: (terminal record, the terminal's trace_parts list, the raw parts in order) of a run.

    The `trace_part` records must be exactly those the terminal names, with
    their SHA, before it; each part's bytes must match its digest.  A run
    built before TEST146 gives (terminal, None, []).
    """
    files = _record_files(source)
    terminals = [number for number, (kind, _) in files.items() if kind == 'terminal']
    require(len(terminals) <= 1, 'more than one terminal record in %s' % source)
    numbers = sorted(number for number, (kind, _) in files.items() if kind == 'trace_part')
    if not terminals:
        # The app stopped after writing the parts: keep what follows on.
        require(numbers, 'expected one terminal record in %s' % source)
        listed = [dict(sequence=number, sha256=hashlib.sha256(files[number][1]).hexdigest()) for number in numbers]
        summary = dict(schema=PARTS_SCHEMA, complete=False, failure='no terminal record', records=listed)
        return None, summary, _parts_of(files, listed, None)
    terminal = json.loads(files[terminals[0]][1])
    payload = terminal.get('payload') or {}
    controller = payload.get('controller') or {}
    summary = controller.get('trace_parts') if 'trace_parts' in controller else payload.get('trace_parts')
    if summary is None:
        require(not numbers, 'trace part records without the terminal list of them')
        return terminal, None, []
    require(type(summary) is dict and summary.get('schema') == PARTS_SCHEMA and type(summary.get('records')) is list,
            'the terminal list of trace parts is not %s' % PARTS_SCHEMA)
    listed = summary['records']
    require([row.get('sequence') for row in listed] == numbers,
            'the trace part records %s are not those the terminal names %s' % (numbers, [r.get('sequence') for r in listed]))
    return terminal, summary, _parts_of(files, listed, terminals[0])


def _parts_of(files, listed, terminal):
    parts, expected = [], 0
    for row in listed:
        raw = files[row['sequence']][1]
        require(hashlib.sha256(raw).hexdigest() == row.get('sha256'),
                'trace part record %d differs from the terminal list' % row['sequence'])
        require(terminal is None or row['sequence'] < terminal,
                'trace part record %d comes after the terminal' % row['sequence'])
        payload = json.loads(raw).get('payload') or {}
        require(payload.get('schema') == PART_RECORD_SCHEMA and payload.get('encoding') == 'deflate-raw'
                and payload.get('first_number') == expected and type(payload.get('parts')) is list,
                'trace part record %d is not the next of the run' % row['sequence'])
        for entry in payload['parts']:
            require(entry.get('number') == expected, 'trace part %d is missing' % expected)
            parts.append(decode_part(entry))
            expected += 1
    return parts


def incomplete_reason(summary):
    reasons = [key for key in ('broken', 'failed', 'limit_stop') if summary.get(key) is True]
    if summary.get('failure'):
        reasons.append(str(summary['failure']))
    return 'incomplete on the phone (%s)' % (', '.join(reasons) or 'no reason given')


def compiler():
    return shutil.which('clang') or shutil.which('cc')


def build(directory, core=CORE, fp_contract='on'):
    """Compile the controller with the replay shim and the other native files."""
    return bind(C.CDLL(str(compile_library(directory, core, fp_contract))))


def compile_library(directory, core=CORE, fp_contract='on', coverage=False):
    """The path of the shared library; with coverage, the shim (and so NG2Controller.c) counts lines."""
    directory, core = Path(directory), Path(core)
    cc = shutil.which('gcc') if coverage else compiler()
    require(cc, 'explain needs gcc and gcov' if coverage else 'no C compiler')
    controller_flags = ['-O0']
    if fp_contract == 'on':
        controller_flags += ['-ffp-contract=on']
        if platform.machine() in ('x86_64', 'AMD64'):
            controller_flags += ['-mfma']
    else:
        controller_flags += ['-ffp-contract=off']
    strict = ['-O2', '-fno-fast-math', '-ffp-contract=off']
    sources = [(SHIM, controller_flags), (core / 'NG2Beat.c', controller_flags),
               (core / 'NG2Navigation.c', strict), (core / 'NG2Perception.c', strict)]
    objects = []
    instrument = ['--coverage'] if coverage else []
    for source, flags in sources:
        obj = directory / (source.stem + '.o')
        extra = instrument if source == SHIM else []
        subprocess.run([cc, '-std=c99', *flags, *extra, '-fPIC', '-I', str(core), '-c', str(source), '-o', str(obj)],
                       check=True, capture_output=True)
        objects.append(str(obj))
    library = directory / 'replay.so'
    subprocess.run([cc, '-shared', *instrument, *objects, '-lm', '-o', str(library)], check=True, capture_output=True)
    return library


def bind(lib):
    p, u64, i32, ptr = C.c_void_p, C.c_uint64, C.c_int32, C.c_void_p
    signatures = {
        'create': ([u64], p), 'create_cycle': ([u64], p), 'destroy': ([p], None),
        'observe': ([p, ptr, u64, u64, u64, u64, i32], i32),
        'observe_at': ([p, ptr, u64, u64, u64, u64, i32, u64], i32),
        'observe_irregular_at': ([p, ptr, ptr, u64, u64, u64, u64, i32, u64], None),
        'tick': ([p, u64, i32, i32, i32, C.POINTER(Command)], i32),
        'begin': ([p, u64, u64, i32, i32, i32], i32), 'complete': ([p, u64, u64, i32], i32),
        'cancel': ([p, u64, i32], None),
        'cycle_worker_begin': ([p, u64, u64, u64, u64], i32),
        'cycle_assess': ([p, u64, u64, u64, u64, ptr], i32),
        'cycle_durable': ([p, u64, u64, u64, u64], i32),
        'cycle_intent_commit': ([p, u64, u64, u64, u64, u64], i32),
        'cycle_outcome_commit': ([p, u64, u64, u64, u64], i32),
        'cycle_fail': ([p, u64, u64, i32], i32), 'cycle_storage_failed': ([p, u64, u64], i32),
        'irregular_ring_settled': ([p, u64, u64, u64, u64, ptr, u64], i32),
        'irregular_durable': ([p, u64, u64, u64, u64], i32),
        'irregular_intent_commit': ([p, u64, u64, u64, u64, u64], i32),
        'irregular_outcome_commit': ([p, u64, i32, u64, u64, u64, u64], i32),
        'irregular_storage_failed': ([p, u64, u64], i32),
        'enable_irregular': ([p], i32), 'enable_restart_yield': ([p], i32),
        'restart_yield_goods': ([p, ptr, u64, u64, u64, u64, u64], i32),
        'restart_yield_permit': ([p, u64, u64, u64, u64], i32),
        'enable_continuous': ([p, i32, u64], i32), 'enable_initial_restart': ([p], i32),
        'continuous_finish': ([p, u64, u64, u64, u64], i32),
        'status': ([p, C.POINTER(Status)], None),
        'trace_export': ([p, i32, ptr, C.c_size_t], C.c_size_t),
    }
    if hasattr(lib, 'ng2_controller_trace_part_take'):  # TEST146 and later
        signatures.update({'trace_part_take': ([p, ptr, C.c_size_t], C.c_size_t),
                           'trace_part_close': ([p], None), 'trace_part_waiting': ([p], C.c_uint32),
                           'trace_part_state': ([p, C.POINTER(C.c_uint32 * 3)], None)})
    if hasattr(lib, 'ng2_controller_crack_at'):  # TEST163 and later
        signatures['crack_at'] = ([p, u64, u64, i32, i32, i32, i32, u64], i32)
    for name, (argtypes, restype) in signatures.items():
        function = getattr(lib, 'ng2_controller_' + name)
        function.argtypes, function.restype = argtypes, restype
    lib.ng2_replay_image_bytes.restype = C.c_size_t
    lib.ng2_replay_layout.argtypes = [C.POINTER(C.c_uint32 * len(LAYOUT_FIELDS))]
    lib.ng2_replay_layout.restype = None
    lib.ng2_replay_restore.argtypes = [p, ptr, C.c_size_t]
    lib.ng2_replay_state.argtypes = [p, ptr, C.c_size_t]
    lib.ng2_replay_state.restype = C.c_size_t
    lib.ng2_replay_drop_trace.argtypes = [p]
    lib.ng2_replay_trace_depth.argtypes = [p]
    lib.ng2_replay_trace_depth.restype = C.c_uint32
    if hasattr(lib, 'ng2_replay_decision'):  # not in the shim of a controller from before trace version 2
        lib.ng2_replay_set_restarts.argtypes, lib.ng2_replay_set_restarts.restype = [p, i32], None
        lib.ng2_replay_decision.argtypes, lib.ng2_replay_decision.restype = [p, u64, i32, i32, u64], None
    return lib


def export(lib, engine, level):
    size = lib.ng2_controller_trace_export(engine, level, None, 0)
    buffer = (C.c_uint8 * size)()
    written = lib.ng2_controller_trace_export(engine, level, buffer, size)
    require(written == size, 'export wrote %d of %d bytes' % (written, size))
    return bytes(buffer)


def signed(value):
    return value - (1 << 64) if value >= 1 << 63 else value


def apply(lib, engine, trace, call, buffers):
    """Give one recorded call to ``engine``; returns (result, command or None)."""
    k, a = call['kind'], call['a']
    i = [signed(v) for v in a]

    def scene():
        data = trace.scene_bytes(call['scene'] - 1) if call['scene'] else None
        require(data is not None or not call['scene'], 'call %d: its Scene signature was not kept' % call['sequence'])
        if data is None:
            return None
        buffer = C.create_string_buffer(data, len(data))
        buffers.append(buffer)
        return buffer

    def blob():
        if not call['blob']:
            return None
        row = trace.blobs.get(call['blob'] - 1)
        require(row is not None, 'call %d: its structure input was not kept' % call['sequence'])
        buffer = C.create_string_buffer(row['data'], len(row['data']))
        buffers.append(buffer)
        return buffer

    f = lambda name: getattr(lib, 'ng2_controller_' + name)
    if k == 3:
        return f('observe')(engine, scene(), a[0], a[1], a[2], a[3], i[4]), None
    if k == 4:
        return f('observe_at')(engine, scene(), a[0], a[1], a[2], a[3], i[4], a[5]), None
    if k == 5:
        # The observation travels in the Scene record of the same call. A call
        # without a Scene kept none. The controller stores the observation,
        # observe_at refuses the NULL Scene, and the controller then puts the
        # previous observation back; nothing reads it in between, so a NULL
        # observation replays the call exactly. A NULL observation with a
        # Scene is recorded as zeros, which the controller refuses as it
        # refuses NULL (ABI version 0).
        observation = None
        if call['scene']:
            require(call['scene'] - 1 in trace.scenes, 'call %d: its irregular observation was not kept' % call['sequence'])
            observation = C.create_string_buffer(trace.scenes[call['scene'] - 1]['observation'])
            buffers.append(observation)
        f('observe_irregular_at')(engine, scene(), observation, a[0], a[1], a[2], a[3], i[4], a[5])
        return None, None
    if k == 6:
        command = Command()
        return f('tick')(engine, a[0], i[1], i[2], i[3], C.byref(command)), command
    if k == 7:
        return f('begin')(engine, a[0], a[1], i[2], i[3], i[4]), None
    if k == 8:
        return f('complete')(engine, a[0], a[1], i[2]), None
    if k == 9:
        f('cancel')(engine, a[0], i[1])
        return None, None
    table = {10: ('cycle_worker_begin', lambda: (a[0], a[1], a[2], a[3])),
             11: ('cycle_assess', lambda: (a[0], a[1], a[2], a[3], blob())),
             12: ('cycle_durable', lambda: (a[0], a[1], a[2], a[3])),
             13: ('cycle_intent_commit', lambda: (a[0], a[1], a[2], a[3], a[4])),
             14: ('cycle_outcome_commit', lambda: (a[0], a[1], a[2], a[3])),
             15: ('cycle_fail', lambda: (a[0], a[1], i[2])),
             16: ('cycle_storage_failed', lambda: (a[0], a[1])),
             17: ('irregular_ring_settled', lambda: (a[0], a[1], a[2], a[3], blob(), a[4])),
             18: ('irregular_durable', lambda: (a[0], a[1], a[2], a[3])),
             19: ('irregular_intent_commit', lambda: (a[0], a[1], a[2], a[3], a[4])),
             20: ('irregular_outcome_commit', lambda: (a[0], i[1], a[2], a[3], a[4], a[5])),
             21: ('irregular_storage_failed', lambda: (a[0], a[1])),
             22: ('enable_irregular', lambda: ()), 23: ('enable_restart_yield', lambda: ()),
             24: ('restart_yield_goods', lambda: (scene(), a[0], a[1], a[2], a[3], a[4])),
             25: ('restart_yield_permit', lambda: (a[0], a[1], a[2], a[3])),
             26: ('enable_continuous', lambda: (i[0], a[1])), 27: ('enable_initial_restart', lambda: ()),
             28: ('continuous_finish', lambda: (a[0], a[1], a[2], a[3])),
             29: ('crack_at', lambda: (a[0], a[1], i[2], i[3], i[4], i[5], a[6]))}
    require(k in table, 'call %d: kind %d cannot be replayed' % (call['sequence'], k))
    name, arguments = table[k]
    return f(name)(engine, *arguments()), None


PART_MAGIC = b'NG2PART\0'
PART_HEADER = 96
PART_FIELDS = ('version', 'header_bytes', 'number', 'flags', 'first_call', 'call_count', 'first_scene',
               'scene_count', 'first_blob', 'blob_count', 'scene_bytes', 'signature_offset', 'signature_bytes',
               'status_bytes', 'call_record', 'scene_record', 'blob_bytes', 'abi_version',
               'irregular_observation_bytes', 'image_bytes', 'payload_bytes')


class Parts:
    """TEST146: the parts of one run joined in order (calls, Scene records, every signature, structures).

    Refuses a part that is missing, out of order, changed (a signature that
    does not match its Scene record, a length that differs) or, with
    ``final``, a run whose last part is not marked as the last.
    """

    def __init__(self, parts, final=True):
        require(parts, 'no trace part')
        self.incomplete = None  # the phone's reason when it reported the run's parts incomplete
        self.headers, self.calls, self.scenes, self.signatures, self.blobs = [], [], {}, {}, {}
        self.header = None
        for index, raw in enumerate(parts):
            h = self.part_header(raw)
            require(h['number'] == index, 'trace part %d is missing or out of order (found part %d)' % (index, h['number']))
            require(h['first_call'] == len(self.calls) and h['first_scene'] == len(self.scenes)
                    and h['first_blob'] == len(self.blobs), 'trace part %d does not continue part %d' % (index, index - 1))
            if self.header is None:
                self.header = {k: h[k] for k in ('scene_bytes', 'signature_offset', 'signature_bytes', 'status_bytes',
                                                 'call_record', 'scene_record', 'blob_bytes', 'abi_version',
                                                 'irregular_observation_bytes', 'image_bytes')}
            require(all(h[k] == v for k, v in self.header.items()), 'trace part %d has another layout' % index)
            self._read(raw, h)
            self.headers.append(h)
        self.raw = b''.join(parts)
        for h in self.headers[:-1]:
            require(not h['final'], 'trace part %d is marked final but more parts follow' % h['number'])
        if final:
            require(self.headers[-1]['final'], 'the last trace part is not marked final: the run is not complete')

    @staticmethod
    def split(blob):
        """The parts of their concatenation (each part's header gives its length)."""
        parts, at = [], 0
        while at < len(blob):
            require(len(blob) - at >= PART_HEADER and blob[at:at + 8] == PART_MAGIC, 'not an NG2PART trace part')
            payload = struct.unpack_from('<I', blob, at + 88)[0]
            parts.append(bytes(blob[at:at + PART_HEADER + payload]))
            at += PART_HEADER + payload
        return parts

    @staticmethod
    def part_header(raw):
        require(len(raw) >= PART_HEADER and raw[:8] == PART_MAGIC, 'not an NG2PART trace part')
        h = dict(zip(PART_FIELDS, struct.unpack_from('<%dI' % len(PART_FIELDS), raw, 8)))
        require(h['version'] == 1 and h['header_bytes'] == PART_HEADER and h['call_record'] == CALL.size,
                'unsupported trace part version or layout')
        require(h['payload_bytes'] == len(raw) - PART_HEADER, 'trace part %d length differs from its header' % h['number'])
        require(h['status_bytes'] == C.sizeof(Status), 'status size differs from this tool')
        h['final'] = bool(h['flags'] & 1)
        return h

    @classmethod
    def signature_flags(cls, raw):
        """The whole (0) / difference (1) flag of each signature in one part, in order."""
        h = cls.part_header(raw)
        flags, at = [], PART_HEADER
        for _ in range(h['call_count']):
            _, _, _, _, scene, blob, _, *_ = CALL.unpack_from(raw, at)
            at += CALL.size
            if scene:
                at += h['scene_record']
                flags.append(struct.unpack_from('<I', raw, at)[0])
                at += 4 + h['signature_bytes']
            if blob:
                at += 16 + h['blob_bytes']
        return flags

    def _read(self, raw, h):
        at, rest, previous = PART_HEADER, h['scene_bytes'] - h['signature_bytes'], None
        for _ in range(h['call_count']):
            require(at + CALL.size <= len(raw), 'trace part %d length differs from its header' % h['number'])
            sequence, kind, _, result, scene, blob, check, *args = CALL.unpack_from(raw, at)
            at += CALL.size
            require(sequence == len(self.calls), 'trace part %d: call %d out of order' % (h['number'], sequence))
            self.calls.append(dict(sequence=sequence, kind=kind, result=result, scene=scene, blob=blob,
                                   check=check, a=args))
            if scene:
                number = scene - 1
                require(number == len(self.scenes), 'trace part %d: Scene %d out of order' % (h['number'], number))
                require(at + h['scene_record'] + 4 + h['signature_bytes'] <= len(raw),
                        'trace part %d length differs from its header' % h['number'])
                call, skind, digest = struct.unpack_from('<IIQ', raw, at)
                body = raw[at + 16:at + 16 + rest]
                after = raw[at + 16 + rest:at + 16 + rest + h['status_bytes']]
                observation = raw[at + 16 + rest + h['status_bytes']:at + h['scene_record']]
                at += h['scene_record']
                delta = struct.unpack_from('<I', raw, at)[0]
                data = raw[at + 4:at + 4 + h['signature_bytes']]
                at += 4 + h['signature_bytes']
                if delta:
                    require(previous is not None, 'trace part %d: a signature difference without its base' % h['number'])
                    data = bytes((a + b) & 255 for a, b in zip(data, previous))
                require(fnv(data) == digest, 'trace part %d: signature %d does not match its Scene record'
                        % (h['number'], number))
                previous = data
                self.scenes[number] = dict(call=call, kind=skind, signature_hash=digest, body=body, after=after,
                                           observation=observation)
                self.signatures[number] = data
            if blob:
                number = blob - 1
                require(number == len(self.blobs), 'trace part %d: structure %d out of order' % (h['number'], number))
                call, bkind, size, recorded = struct.unpack_from('<IIII', raw, at)
                require(recorded == number, 'trace part %d: structure number differs' % h['number'])
                self.blobs[number] = dict(call=call, kind=bkind, size=size, data=raw[at + 16:at + 16 + h['blob_bytes']])
                at += 16 + h['blob_bytes']
        require(at == len(raw), 'trace part %d length differs from its header' % h['number'])

    def scene_bytes(self, number):
        record, signature = self.scenes[number], self.signatures.get(number)
        if signature is None:
            return None
        offset = self.header['signature_offset']
        return reread(record['body'][:offset] + signature + record['body'][offset:])


def replay_parts(lib, parts, limit=None, observe=None):
    """Replay a whole run from its creation call; the report has the shape of ``replay``."""
    built = (C.c_uint32 * len(LAYOUT_FIELDS))()
    lib.ng2_replay_layout(C.byref(built))
    layout = dict(zip(LAYOUT_FIELDS, built))
    for field in ('scene_bytes', 'signature_offset', 'signature_bytes', 'status_bytes', 'call_record',
                  'scene_record', 'blob_bytes', 'abi_version', 'irregular_observation_bytes'):
        require(parts.header[field] == layout[field], 'controller layout differs: %s is %d in the trace, %d in this build'
                % (field, parts.header[field], layout[field]))
    first = parts.calls[0]
    require(first['kind'] in (1, 2), 'the first call of the parts is not the creation')
    engine = (lib.ng2_controller_create if first['kind'] == 1 else lib.ng2_controller_create_cycle)(first['a'][0])
    require(engine, 'create failed')
    differences, replayed = [], 1
    try:
        for call in parts.calls[1:limit]:
            buffers = []
            result, command = apply(lib, engine, parts, call, buffers)
            replayed += 1
            name = KINDS.get(call['kind'], str(call['kind']))
            if call['kind'] not in VOID_KINDS and result != call['result']:
                differences.append(dict(call=call['sequence'], kind=name, field='result',
                                        recorded=call['result'], replayed=result))
            if call['kind'] == 6 and result == 1:
                issued = (command.id, command.kind, command.direction, check(bytes(command)))
                recorded = (call['a'][4], signed(call['a'][5]), signed(call['a'][6]), call['check'])
                if issued != recorded:
                    differences.append(dict(call=call['sequence'], kind=name, field='command',
                                            recorded=recorded, replayed=issued))
            if call['kind'] in SCENE_KINDS and call['scene']:
                after = Status()
                lib.ng2_controller_status(engine, C.byref(after))
                recorded = status(parts.scenes[call['scene'] - 1]['after'])
                for field, _ in STATUS_FIELDS:
                    if getattr(after, field) != getattr(recorded, field):
                        differences.append(dict(call=call['sequence'], kind=name, field='status.' + field,
                                                recorded=getattr(recorded, field), replayed=getattr(after, field)))
            if observe is not None:
                observe(call, engine)
        final = Status()
        lib.ng2_controller_status(engine, C.byref(final))
        return dict(image_call=0, image_scene=0, replayed=replayed, differences=differences, final=bytes(final))
    finally:
        lib.ng2_controller_destroy(engine)


GROWN = False
# TEST176 took members out of the controller: an image shorter than that
# layout was saved by an older one and is not a prefix of today's.  The
# images of TEST155 to TEST175 are of the older layout too and are longer
# (779064 to 837872): raise this when a member is added that passes 779064.
GROWN_FROM = 766040
REREAD = False
TILE_NAMES = {1: 'floor', 2: 'gold', 3: 'stone', 4: 'dirt', 5: 'door', 6: 'item'}
TILE_CODES = {name: code for code, name in TILE_NAMES.items()}


def reread(scene):
    """With REREAD (``--reread``), a recorded Scene as the current Perception
    reads it: the TEST149 shop-interior rule (DIRT inside the 7-wide shop is
    the unlit floor; ng2_shop_interior_floor, Python twin in shop_navigation).
    A Scene recorded by a build that already applies it is unchanged."""
    if not REREAD or scene is None:
        return scene
    from tools.reference import shop_navigation
    state, goods = struct.unpack_from('<i', scene, 8)[0], struct.unpack_from('<i', scene, 24)[0]
    if state != 2 or goods not in (1, 2):
        return scene
    tiles = {(i % 23 - 11, i // 23 - 5): TILE_NAMES[code]
             for i, code in enumerate(scene[28:258]) if code in TILE_NAMES}
    if not shop_navigation._shop_interior_floor(tiles, ('partial', 'visible')[goods - 1]):
        return scene
    raw = bytearray(scene)
    for (x, y), kind in tiles.items():
        raw[28 + (y + 5) * 23 + x + 11] = TILE_CODES[kind]
    return bytes(raw)


def replay(lib, trace, limit=None, observe=None):
    """Replay from the saved image; returns a report of every difference.

    observe(call, engine), when given, is called after each replayed call.
    With GROWN (``--grown``), a build whose controller only appended members
    at its end restores the older, shorter image as its prefix and zero-fills
    the rest: that is the state of a controller that had never used them.
    An image from before the last removal of a member (GROWN_FROM) is refused.
    Every other layout field must still match.
    """
    h = trace.header
    require(trace.image is not None, 'the trace has no saved state image (level %d)' % h['level'])
    built = (C.c_uint32 * len(LAYOUT_FIELDS))()
    lib.ng2_replay_layout(C.byref(built))
    image_bytes = h['image_bytes']
    for field, value in zip(LAYOUT_FIELDS, built):
        if field == 'image_bytes' and GROWN and GROWN_FROM <= h[field] < value:
            image_bytes = value
            continue
        require(h[field] == value, 'controller layout differs: %s is %d in the trace, %d in this build'
                % (field, h[field], value))
    require(len(trace.image) == h['image_bytes'], 'the saved image is cut short')
    calls = [c for c in trace.calls if c['sequence'] >= h['image_call']]
    require(calls and calls[0]['sequence'] == h['image_call'], 'the calls after the image are incomplete')
    engine = lib.ng2_controller_create(1)
    require(engine, 'create failed')
    differences = []
    replayed = 0
    try:
        saved = trace.image + bytes(image_bytes - len(trace.image))
        image = C.create_string_buffer(saved, len(saved))
        require(lib.ng2_replay_restore(engine, image, len(saved)) == 1, 'restore failed')
        for call in calls[:limit]:
            buffers = []
            result, command = apply(lib, engine, trace, call, buffers)
            replayed += 1
            name = KINDS.get(call['kind'], str(call['kind']))
            if call['kind'] not in VOID_KINDS and result != call['result']:
                differences.append(dict(call=call['sequence'], kind=name, field='result',
                                        recorded=call['result'], replayed=result))
            if call['kind'] == 6 and result == 1:
                issued = (command.id, command.kind, command.direction, check(bytes(command)))
                recorded = (call['a'][4], signed(call['a'][5]), signed(call['a'][6]), call['check'])
                if issued != recorded:
                    differences.append(dict(call=call['sequence'], kind=name, field='command',
                                            recorded=recorded, replayed=issued))
            if call['kind'] in SCENE_KINDS and call['scene']:
                after = Status()
                lib.ng2_controller_status(engine, C.byref(after))
                recorded = status(trace.scenes[call['scene'] - 1]['after'])
                for field, _ in STATUS_FIELDS:
                    if getattr(after, field) != getattr(recorded, field):
                        differences.append(dict(call=call['sequence'], kind=name, field='status.' + field,
                                                recorded=getattr(recorded, field), replayed=getattr(after, field)))
            if observe is not None:
                observe(call, engine)
        final = Status()
        lib.ng2_controller_status(engine, C.byref(final))
        return dict(image_call=h['image_call'], image_scene=h['image_scene'], replayed=replayed,
                    differences=differences, final=bytes(final))
    finally:
        lib.ng2_controller_destroy(engine)


def timeline(trace, ticks=False, out=None):
    out = out or sys.stdout
    h = trace.header
    print('trace level %d: calls %d..%d of %d, scenes %d..%d of %d, signatures %d, image %s'
          % (h['level'], h['first_call'], h['first_call'] + h['call_count'] - 1, h['calls_total'],
             h['first_scene'], h['first_scene'] + h['scene_count'] - 1, h['scenes_total'], h['signature_count'],
             'at call %d / Scene %d' % (h['image_call'], h['image_scene']) if h['image_present'] else 'none'),
          file=out)
    previous = None
    for call in trace.calls:
        k = call['kind']
        if k == 6 and not ticks and call['result'] != 1:
            continue
        name = KINDS.get(k, str(k))
        values = list(call['a'])
        while values and not values[-1]:
            values.pop()
        line = '%6d %-24s r=%-3s a=%s' % (call['sequence'], name, call['result'],
                                          ','.join(str(signed(v)) for v in values))
        if call['scene'] and call['scene'] - 1 in trace.scenes:
            record = trace.scenes[call['scene'] - 1]
            body = record['body']
            state, label, gold, peak, goods = struct.unpack_from('<5i', body, 8)
            tiles = body[28:28 + 230]
            changed = sum(x != y for x, y in zip(tiles, previous)) if previous is not None else 0
            previous = tiles
            s = status(record['after'])
            line += ' | scene state=%d gold=%d/%d goods=%d tiles_changed=%d | phase=%d reason=%d xy=(%d,%d) moves=%d' % (
                state, gold, peak, goods, changed, s.phase, s.reason, s.x, s.y, s.moves)
        print(line, file=out)


def sources(paths):
    """Every run ZIP, terminal record and records ZIP of a returned session under the paths, each once."""
    return run_sources.find(paths)


def corpus_rows(lib, items):
    """items: (name, Trace or None, error). One row per item: same, different (first difference), or why not."""
    rows = []
    for name, trace, error in items:
        whole = isinstance(trace, Parts)
        row = dict(source=name, result=None, replayed=0, first=None, differences=0, reason=error,
                   scope='whole run' if whole else 'last calls')
        if trace is None:
            row['result'] = 'no trace' if error is None else 'unreadable'
            rows.append(row)
            continue
        try:
            report = replay_parts(lib, trace) if whole else replay(lib, trace)
        except TraceError as failure:
            row.update(result='not replayable', reason=str(failure))
        else:
            row.update(replayed=report['replayed'], differences=len(report['differences']),
                       first=report['differences'][0] if report['differences'] else None,
                       result='different' if report['differences'] else 'same')
            if whole and trace.incomplete:
                # Replayed as far as the parts go; the run is not whole.
                row.update(result='incomplete', reason=trace.incomplete)
        rows.append(row)
    return rows


def load_whole(path):
    """Parts of a TEST146 run (an incomplete one with ``incomplete`` set), or None for an older run."""
    _, summary, raws = load_parts(path)
    if summary is None:
        return None
    if summary.get('complete') is True:
        parts = Parts(raws)
        parts.incomplete = None
        return parts
    require(raws, incomplete_reason(summary) + ': no part was kept')
    parts = Parts(raws, final=False)
    parts.incomplete = incomplete_reason(summary)
    return parts


def load_traces(paths):
    items = []
    for path in sources(paths):
        try:
            whole = load_whole(path)
        except TraceError as failure:
            items.append((str(path), None, str(failure)))
            continue
        except (OSError, ValueError, zipfile.BadZipFile, struct.error) as failure:
            items.append((str(path), None, '%s: %s' % (type(failure).__name__, failure)))
            continue
        if whole is not None:
            items.append((str(path), whole, None))
            continue
        try:
            _, entry = load(path)
        except TraceError as failure:
            items.append((str(path), None, None if 'no controller trace' in str(failure) else str(failure)))
            continue
        except (OSError, ValueError, zipfile.BadZipFile) as failure:
            items.append((str(path), None, '%s: %s' % (type(failure).__name__, failure)))
            continue
        try:
            items.append((str(path), Trace(decode(entry)), None))
        except (TraceError, ValueError, struct.error) as failure:  # a header that disagrees with its length
            items.append((str(path), None, str(failure)))
    return items


# A line that stores a stop reason, or passes one (a name or the stored one) to a call on the controller.
REASON_LINE = re.compile(r'\bs\.reason\s*=[^=]|\bs\.terminal\s*=[^=]'
                         r'|\b(?!(?:if|while|for|switch|return|sizeof)\b)\w+\(p\b[^;]*?(?:\bNG2_REASON_\w+|\bs\.reason\b)')
CONTROLLER = 'NG2Controller.c'


def stop_calls(rows):
    """rows: (sequence, terminal, reason) after each call.  (the call that last changed the reason before the
    run ended, the first call after which it is terminal); a run that never ends gives (None, None)."""
    previous, changed = 0, None
    for sequence, terminal, reason in rows:
        if reason != previous:
            previous, changed = reason, sequence
        if terminal:
            return (changed if changed is not None else sequence), sequence
    return None, None


def child(library, raw, limit):
    """Run in a child process: replay up to limit calls (-1: all, printing the first terminal call)."""
    lib = bind(C.CDLL(library))
    data = Path(raw).read_bytes()
    if data[:8] == PART_MAGIC:
        trace = Parts(Parts.split(data), final=False)
        run = lambda **options: replay_parts(lib, trace, **options)  # noqa: E731
    else:
        trace = Trace(data)
        run = lambda **options: replay(lib, trace, **options)  # noqa: E731
    rows = []

    def observe(call, engine):
        if not rows or not rows[-1][1]:
            now = Status()
            lib.ng2_controller_status(engine, C.byref(now))
            rows.append((call['sequence'], now.terminal, now.reason))
    if limit < 0:
        differences = run(observe=observe)['differences']
        reason_call, terminal_call = stop_calls(rows)
        print(json.dumps({'terminal_call': terminal_call, 'reason_call': reason_call,
                          'last_call': trace.calls[-1]['sequence'] if trace.calls else None,
                          'differences': len(differences),
                          'first': differences[0] if differences else None}))
    else:
        after = status(run(limit=limit)['final'])
        print(json.dumps({'terminal': after.terminal, 'reason': after.reason}))
    return 0


def reason_names(core):
    """{code: name} of the stop reasons declared in the core's NG2Controller.h."""
    header = Path(core) / 'NG2Controller.h'
    text = header.read_text(errors='replace') if header.exists() else ''
    return {int(code): name for name, code in re.findall(r'\bNG2_REASON_(\w+)\s*=\s*(\d+)', text)}


def line_counts(directory):
    """{line: count} of NG2Controller.c from the gcda of the last child run."""
    out = subprocess.run(['gcov', '--json-format', '--stdout', 'replay_trace_shim.gcda'], cwd=str(directory),
                         check=True, capture_output=True, text=True).stdout
    counts, names = {}, {}
    decoder = json.JSONDecoder()
    position = 0
    while position < len(out):
        while position < len(out) and out[position].isspace():
            position += 1
        if position >= len(out):
            break
        document, position = decoder.raw_decode(out, position)
        for entry in document.get('files', []):
            if Path(entry['file']).name == CONTROLLER:
                for line in entry['lines']:
                    counts[line['line_number']] = counts.get(line['line_number'], 0) + line['count']
                    if line.get('function_name'):
                        names[line['line_number']] = line['function_name']
    return counts, names


def difference_text(first, count):
    return 'first difference at call %s (%s %s: recorded %s, replayed %s), %d in all' % (
        first['call'], first['kind'], first['field'], first['recorded'], first['replayed'], count)


def explain(source, call=None, core=CORE, fp_contract='on', trace=None, even_if_different=False):
    """The lines of NG2Controller.c executed by each explained call, the stop-reason lines first.

    Without ``call``: the call that set the stop reason and the first call after which the controller is
    terminal (one call when they are the same; the last call when the run never ended).  A list, one per call.
    """
    if trace is None:
        trace = load_whole(source)
        if trace is not None and trace.incomplete:
            # The parts stop short of the end: the end of the run is in the
            # older trace of the terminal record, when it has one.
            try:
                _, entry = load(source)
                trace = Trace(decode(entry))
            except TraceError:
                pass
    if trace is None:
        _, entry = load(source)
        trace = Trace(decode(entry))
    require(require_gcov(), 'explain needs gcov')
    names = reason_names(core)
    text = (Path(core) / CONTROLLER).read_text(errors='replace').split('\n')
    image_call = 0 if isinstance(trace, Parts) else trace.header['image_call']
    kept = [row['sequence'] for row in trace.calls if row['sequence'] >= image_call]
    results = []
    with tempfile.TemporaryDirectory(prefix='ng2-explain-') as directory:
        directory = Path(directory)
        library = compile_library(directory, core, fp_contract, coverage=True)
        raw = directory / 'trace.bin'
        raw.write_bytes(trace.raw)
        gcda = directory / 'replay_trace_shim.gcda'

        def run(limit):
            if gcda.exists():
                gcda.unlink()
            done = subprocess.run([sys.executable, str(Path(__file__).resolve()), 'child', str(library), str(raw),
                                   str(limit)] + (['--grown'] if GROWN else []),
                                  cwd=str(directory), capture_output=True, text=True)
            require(done.returncode == 0, 'the replay child failed: ' + done.stderr.strip()[-400:])
            return done.stdout
        if call is not None:
            require(call in kept, 'call %s is not among the replayed calls %s-%s' % (
                call, kept[0] if kept else '-', kept[-1] if kept else '-'))
        found = json.loads(run(-1))
        # explain builds with gcc (gcov) and the phone with clang: the lines of a
        # replay that went another way than the device are not the device's.
        warning = None
        if found['differences']:
            warning = 'the replay differs from the device run: ' + difference_text(found['first'],
                                                                                found['differences'])
            require(even_if_different, warning + ' (--even-if-different explains it anyway)')
        if call is not None:
            wanted = [call]
        elif found['terminal_call'] is None:
            wanted = [found['last_call']]
        else:
            wanted = sorted({found['reason_call'], found['terminal_call']})
        for number in wanted:
            position = kept.index(number)
            run(position)
            before, _ = line_counts(directory)
            ended = json.loads(run(position + 1))
            after, owners = line_counts(directory)
            results.append(explained(trace, text, names, number, found, ended, before, after, owners))
            results[-1]['warning'] = warning
    return results


def explained(trace, text, names, call, found, ended, before, after, owners):
    """One call's part of explain."""
    executed = sorted(line for line, count in after.items() if count > before.get(line, 0))
    functions = {}
    for line in executed:
        functions.setdefault(owners.get(line) or function_of(text, line), []).append(line)
    # gcov counts lines, so a line such as ``if(late)finish(p,now,NG2_REASON_BEAT);`` counts
    # whether or not it stopped; the reason after the call tells which of them did.
    reason = names.get(ended['reason'], str(ended['reason'])) if ended['reason'] else None
    mark = re.compile(r'\bNG2_REASON_%s\b' % reason) if reason else None
    candidates = [(line, text[line - 1].strip()) for line in executed
                  if 0 < line <= len(text) and REASON_LINE.search(text[line - 1])]
    roles = []
    if call == found['terminal_call']:
        roles.append('the first call after which the controller is terminal')
    if call == found['reason_call']:
        roles.append('the call that set its stop reason')
    kind = next(KINDS.get(row['kind'], str(row['kind'])) for row in trace.calls if row['sequence'] == call)
    return dict(call=call, kind=kind, roles=roles, lines=executed, functions=functions,
                terminal=ended['terminal'], reason=reason, reason_code=ended['reason'],
                named_lines=[row for row in candidates if mark and mark.search(row[1])],
                other_lines=[row for row in candidates if not (mark and mark.search(row[1]))])


def require_gcov():
    return shutil.which('gcov') is not None


def function_of(text, line):
    """The name of the C function whose body holds the line (the nearest definition above it)."""
    pattern = re.compile(r'^(?:static\s+)?(?:inline\s+)?[A-Za-z_][\w \*]*?\b([A-Za-z_]\w*)\s*\([^;]*$')
    for number in range(min(line, len(text)) - 1, -1, -1):
        match = pattern.match(text[number])
        if match and not text[number].startswith((' ', '\t')):
            return match.group(1)
    return '?'


def ranges(lines):
    parts, start, last = [], None, None
    for line in lines:
        if start is None:
            start = last = line
        elif line == last + 1:
            last = line
        else:
            parts.append(str(start) if start == last else '%d-%d' % (start, last))
            start = last = line
    if start is not None:
        parts.append(str(start) if start == last else '%d-%d' % (start, last))
    return ', '.join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    show = sub.add_parser('timeline')
    show.add_argument('source')
    show.add_argument('--ticks', action='store_true')
    listed = sub.add_parser('decisions')
    listed.add_argument('source')
    listed.add_argument('--out')
    run = sub.add_parser('replay')
    run.add_argument('source')
    run.add_argument('--core', default=str(CORE))
    run.add_argument('--fp-contract', choices=('on', 'off'), default='on')
    run.add_argument('--grown', action='store_true',
                     help='the controller only appended members at its end since the trace: restore the old image as a prefix '
                          '(a member inserted elsewhere misaligns the state and shows as differences)')
    many = sub.add_parser('corpus')
    many.add_argument('paths', nargs='+')
    many.add_argument('--core', default=str(CORE))
    many.add_argument('--fp-contract', choices=('on', 'off'), default='on')
    many.add_argument('--grown', action='store_true',
                     help='the controller only appended members at its end since the trace: restore the old image as a prefix '
                          '(a member inserted elsewhere misaligns the state and shows as differences)')
    many.add_argument('--reread', action='store_true',
                      help='give the controller each recorded Scene as the current Perception reads it '
                           '(TEST149 shop interior); a difference then shows where that reading changes the run')
    why = sub.add_parser('explain')
    why.add_argument('source')
    why.add_argument('--call', type=int)
    why.add_argument('--core', default=str(CORE))
    why.add_argument('--fp-contract', choices=('on', 'off'), default='on')
    why.add_argument('--grown', action='store_true',
                     help='the controller only appended members at its end since the trace: restore the old image as a prefix '
                          '(a member inserted elsewhere misaligns the state and shows as differences)')
    why.add_argument('--even-if-different', action='store_true',
                     help='explain a replay that differs from the device run, under a warning')
    inner = sub.add_parser('child')  # used by explain; not for direct use
    inner.add_argument('library')
    inner.add_argument('raw')
    inner.add_argument('limit', type=int)
    inner.add_argument('--grown', action='store_true')
    args = parser.parse_args(argv)
    global GROWN, REREAD
    GROWN = bool(getattr(args, 'grown', False))
    REREAD = bool(getattr(args, 'reread', False))
    if args.command == 'child':
        return child(args.library, args.raw, args.limit)
    if args.command == 'corpus':
        items = load_traces(args.paths)
        with tempfile.TemporaryDirectory(prefix='ng2-corpus-') as directory:
            lib = build(directory, args.core, args.fp_contract)
            rows = corpus_rows(lib, items)
        for row in rows:
            if row['result'] == 'different':
                first = row['first']
                detail = difference_text(first, row['differences'])
            elif row['result'] == 'same':
                detail = '%d calls, %s' % (row['replayed'], row['scope'])
            elif row['result'] == 'incomplete':
                detail = '%s; %d calls replayed from the creation, %d differences' % (
                    row['reason'], row['replayed'], row['differences'])
            else:
                detail = row['reason'] or ''
            print('%-14s %s  %s' % (row['result'], row['source'], detail))
        counts = {}
        for row in rows:
            counts[row['result']] = counts.get(row['result'], 0) + 1
        print(', '.join('%s %d' % item for item in sorted(counts.items())))
        return 1 if any(row['result'] in ('different', 'not replayable', 'unreadable', 'incomplete')
                        for row in rows) else 0
    if args.command == 'explain':
        for index, result in enumerate(explain(args.source, args.call, args.core, args.fp_contract,
                                               even_if_different=args.even_if_different)):
            if index:
                print()
            if result['warning'] and not index:
                print('warning: ' + result['warning'])
            print('call %d (%s)%s%s: %d lines of %s in %d functions' % (
                result['call'], result['kind'],
                ' = ' + ', and '.join(result['roles']) if result['roles'] else '',
                '; stop reason after the call: %s (%d)' % (result['reason'], result['reason_code'])
                if result['reason'] else '', len(result['lines']), CONTROLLER, len(result['functions'])))
            for title, rows in (('executed lines that name this reason:', result['named_lines']),
                                ('other executed lines that can set a reason (a condition on the same line'
                                 ' may have been false):', result['other_lines'])):
                if rows:
                    print(title)
                    for line, source_text in rows:
                        print('  %6d  %s' % (line, source_text[:160]))
            print('functions (in source order):')
            for name, lines in sorted(result['functions'].items(), key=lambda item: item[1][0]):
                print('  %-40s %s' % (name, ranges(lines)))
        return 0
    if args.command == 'replay':
        whole = load_whole(args.source)
        if whole is not None:
            with tempfile.TemporaryDirectory(prefix='ng2-replay-') as directory:
                lib = build(directory, args.core, args.fp_contract)
                report = replay_parts(lib, whole)
            report['scope'] = 'whole run'
            report['incomplete'] = whole.incomplete
            report['parts'] = len(whole.headers)
            report['final'] = {field: getattr(status(report['final']), field) for field, _ in STATUS_FIELDS}
            report['differences'] = report['differences'][:50]
            print(json.dumps(report, indent=2, default=str))
            return 1 if report['differences'] or whole.incomplete else 0
    _, entry = load(args.source)
    trace = Trace(decode(entry))
    if args.command == 'timeline':
        timeline(trace, ticks=args.ticks)
        return 0
    if args.command == 'decisions':
        decisions(trace, args.out)
        return 0
    with tempfile.TemporaryDirectory(prefix='ng2-replay-') as directory:
        lib = build(directory, args.core, args.fp_contract)
        report = replay(lib, trace)
    report['final'] = {field: getattr(status(report['final']), field) for field, _ in STATUS_FIELDS}
    report['differences'] = report['differences'][:50]
    print(json.dumps(report, indent=2, default=str))
    return 1 if report['differences'] else 0


if __name__ == '__main__':
    sys.exit(main())
