"""TEST142: the receiving side of the replay trace, without a C compiler.

The device deflates the controller's trace export with COMPRESSION_ZLIB (raw
DEFLATE), base64-encodes it into ``payload.controller.trace`` of the terminal
record, and records its lengths and SHA-256.  These tests build small traces
in the export's byte layout and check that ``tools/replay_trace.py`` restores
delta-coded signatures, and refuses a trace whose bytes, hash, encoding or
layout differ from what the device recorded.
"""
import base64
import contextlib
import hashlib
import io
import json
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import replay_trace as rt  # noqa: E402

SCENE_BYTES, SIGNATURE_OFFSET, SIGNATURE_BYTES, BLOB_BYTES, OBSERVATION_BYTES = 300, 40, 32, 24, 12
STATUS_BYTES = rt.C.sizeof(rt.Status)
RUN = '0123456789abcdef0123456789abcdef'


def scene(number):
    """A Scene of SCENE_BYTES whose signature differs from the previous one."""
    body = bytearray(SCENE_BYTES)
    struct.pack_into('<5i', body, 8, 2, 0, 1, 1, number % 2)
    for index in range(28, 28 + 230):
        body[index] = (index + number) % 7
    for index in range(SIGNATURE_BYTES):
        body[SIGNATURE_OFFSET + index] = (index * 3 + number * 11) & 255
    return bytes(body)


def make_trace(scene_count=3, kept_signatures=None, image=b'\x05' * 64, tamper_signature=False, decisions=None,
               tamper_decision=False):
    """Export bytes in the layout of ng2_controller_trace_export.

    Version 1 without ``decisions``; version 2 with a list of (Scene number, stored) pairs, the
    decision of position i being a PAUSE (even i) or a MOVE (odd i) after i restarts.
    """
    scenes = [scene(n) for n in range(scene_count)]
    kept = list(range(scene_count)) if kept_signatures is None else kept_signatures
    calls = []
    for n in range(scene_count):
        calls.append(rt.CALL.pack(n * 2, 3, 0, 1, n + 1, 0, 0, 7000 + n, 7001 + n, 7002 + n, 0, 1, 0, 0))
        calls.append(rt.CALL.pack(n * 2 + 1, 6, 0, 1, 0, 1, 0x5000 + n, 9000 + n, 1, 0, 0, 40 + n, 1, 2))
    status = bytearray(STATUS_BYTES)
    struct.pack_into('<II', status, 0, 1, STATUS_BYTES)
    records = []
    for n, data in enumerate(scenes):
        signature = data[SIGNATURE_OFFSET:SIGNATURE_OFFSET + SIGNATURE_BYTES]
        body = data[:SIGNATURE_OFFSET] + data[SIGNATURE_OFFSET + SIGNATURE_BYTES:]
        records.append(struct.pack('<IIQ', n * 2, 3, rt.fnv(signature)) + body + bytes(status)
                       + bytes([n + 1]) * OBSERVATION_BYTES)
    signatures = []
    previous = None
    for n in kept:
        current = scenes[n][SIGNATURE_OFFSET:SIGNATURE_OFFSET + SIGNATURE_BYTES]
        delta = previous is not None and previous[0] == n - 1
        stored = bytes((a - b) & 255 for a, b in zip(current, previous[1])) if delta else current
        if tamper_signature and n == kept[-1]:
            stored = bytes([stored[0] ^ 1]) + stored[1:]
        signatures.append(struct.pack('<II', n, 1 if delta else 0) + stored)
        previous = (n, current)
    blob = struct.pack('<IIII', 1, 6, BLOB_BYTES, 0) + bytes(range(BLOB_BYTES))
    scene_record = 16 + SCENE_BYTES - SIGNATURE_BYTES + STATUS_BYTES + OBSERVATION_BYTES
    decided = []
    for position, (number, stored) in enumerate(decisions or []):
        frame = scenes[number][SIGNATURE_OFFSET:SIGNATURE_OFFSET + SIGNATURE_BYTES]
        if tamper_decision and position == 0:
            frame = bytes([frame[0] ^ 1]) + frame[1:]
        decided.append(rt.DECISION.pack(number, number * 2 + 1, 40 + number, 4 if position % 2 else 2, position % 4,
                                        position, 1 if stored else 0, 7000 + number - position % 2, 7000 + number)
                       + records[number] + (frame if stored else b''))
    values = dict(version=1 if decisions is None else 2, decisions_total=len(decided) + (5 if decided else 0),
                  decision_count=len(decided),
                  decision_record=0 if decisions is None else rt.DECISION.size + scene_record,
                  header_bytes=rt.HEADER, level=0, image_bytes=len(image), scene_bytes=SCENE_BYTES,
                  signature_offset=SIGNATURE_OFFSET, signature_bytes=SIGNATURE_BYTES, status_bytes=STATUS_BYTES,
                  call_record=rt.CALL.size, scene_record=scene_record,
                  blob_bytes=BLOB_BYTES, calls_total=len(calls), scenes_total=scene_count, blobs_total=1,
                  images_total=1 if image else 0, first_call=0, call_count=len(calls), first_scene=0,
                  scene_count=scene_count, first_blob=0, blob_count=1, signature_count=len(kept),
                  image_present=1 if image else 0, image_call=0, image_scene=0, abi_version=1,
                  irregular_observation_bytes=OBSERVATION_BYTES)
    header = bytearray(rt.HEADER)
    header[:8] = rt.MAGIC
    struct.pack_into('<%dI' % len(rt.HEADER_FIELDS), header, 8, *(values[name] for name in rt.HEADER_FIELDS))
    raw = (bytes(header) + b''.join(calls) + b''.join(records) + b''.join(signatures) + blob + b''.join(decided)
           + image)
    return raw, scenes


def read_gray_png(data):
    """(width, height, pixels) of an 8-bit grayscale PNG with unfiltered rows; every checksum is checked."""
    assert data[:8] == b'\x89PNG\r\n\x1a\n', data[:8]
    at, chunks = 8, []
    while at < len(data):
        length, kind = struct.unpack_from('>I4s', data, at)
        body = data[at + 8:at + 8 + length]
        assert zlib.crc32(kind + body) == struct.unpack_from('>I', data, at + 8 + length)[0], kind
        chunks.append((kind, body))
        at += 12 + length
    assert [kind for kind, _ in chunks] == [b'IHDR', b'IDAT', b'IEND'], chunks
    width, height, depth, colour, compression, filtering, interlace = struct.unpack('>IIBBBBB', chunks[0][1])
    assert (depth, colour, compression, filtering, interlace) == (8, 0, 0, 0, 0)
    rows = zlib.decompress(chunks[1][1])
    assert len(rows) == height * (width + 1)
    pixels = bytearray()
    for y in range(height):
        assert rows[y * (width + 1)] == 0
        pixels += rows[y * (width + 1) + 1:(y + 1) * (width + 1)]
    return width, height, bytes(pixels)


def entry(raw, **changes):
    """The ``controller.trace`` object the device writes for ``raw``."""
    deflater = zlib.compressobj(6, zlib.DEFLATED, -15)
    packed = deflater.compress(raw) + deflater.flush()
    value = {'schema': rt.SCHEMA, 'level': 0, 'encoding': 'deflate-raw', 'raw_bytes': len(raw),
             'raw_sha256': hashlib.sha256(raw).hexdigest(), 'compressed_bytes': len(packed),
             'limit_bytes': 512 * 1024, 'data_base64': base64.b64encode(packed).decode()}
    value.update(changes)
    return value


def terminal(trace):
    controller = {'terminal': 1, 'input_state': 0, 'current_command_id': 0}
    if trace is not None:
        controller['trace'] = trace
    return {'schema': 'ngg2-cycle-record-v1', 'run_id': RUN, 'sequence': 2, 'kind': 'terminal', 'cycle': 0,
            'previous': None, 'payload': {'cycle': {}, 'controller': controller}}


def run_zip(path, record):
    """A received run ZIP with the device's record layout."""
    with zipfile.ZipFile(path, 'w') as archive:
        prefix = 'test-126/cycle-%s/records/' % RUN
        archive.writestr(prefix + 'record-0000-session.json', '{}')
        archive.writestr(prefix + 'record-0002-terminal.json', json.dumps(record))
        archive.writestr(prefix + 'record-0513-frame.json', '{}')
    return path


class TraceParseTests(unittest.TestCase):
    def test_delta_coded_signatures_restore_every_scene(self):
        raw, scenes = make_trace()
        trace = rt.Trace(raw)
        self.assertEqual(trace.header['calls_total'], 6)
        self.assertEqual([c['kind'] for c in trace.calls], [3, 6, 3, 6, 3, 6])
        self.assertEqual([c['check'] for c in trace.calls], [0, 0x5000, 0, 0x5001, 0, 0x5002])
        self.assertEqual(sorted(trace.signatures), [0, 1, 2])
        for number, data in enumerate(scenes):
            self.assertEqual(trace.scene_bytes(number), data)
            self.assertEqual(trace.scenes[number]['observation'], bytes([number + 1]) * OBSERVATION_BYTES)
        self.assertEqual(trace.blobs[0]['data'], bytes(range(BLOB_BYTES)))
        self.assertEqual(trace.image, b'\x05' * 64)

    def test_a_scene_without_its_kept_signature_has_no_full_bytes(self):
        raw, scenes = make_trace(kept_signatures=[1, 2])
        trace = rt.Trace(raw)
        self.assertIsNone(trace.scene_bytes(0))
        self.assertEqual(trace.scene_bytes(2), scenes[2])

    def test_a_version_1_trace_has_no_decisions(self):
        raw, _ = make_trace()
        trace = rt.Trace(raw)
        self.assertEqual((1, 0, 0, []), (trace.header['version'], trace.header['decisions_total'],
                                         trace.header['decision_count'], trace.decisions))
        changed = bytearray(raw)
        struct.pack_into('<I', changed, 120, 1)
        with self.assertRaisesRegex(rt.TraceError, 'version 1 .*decisions'):
            rt.Trace(bytes(changed))

    def test_a_version_2_trace_gives_each_decision_with_its_command_record_and_frame(self):
        # Scene 0 is outside the kept signatures and carries its frame; Scene 2 is taken from them.
        raw, scenes = make_trace(scene_count=4, kept_signatures=[1, 2, 3], decisions=[(0, True), (2, False)])
        trace = rt.Trace(raw)
        self.assertEqual((2, 7, 2), (trace.header['version'], trace.header['decisions_total'],
                                     trace.header['decision_count']))
        fields = ('scene', 'call', 'command', 'kind', 'direction', 'restarts', 'stored', 'source_capture', 'capture')
        first, second = trace.decisions
        self.assertEqual((0, 1, 40, 2, 0, 0, 1, 7000, 7000), tuple(first[key] for key in fields))
        self.assertEqual((2, 5, 42, 4, 1, 1, 0, 7001, 7002), tuple(second[key] for key in fields))
        for decision in trace.decisions:
            number = decision['scene']
            self.assertEqual(scenes[number][SIGNATURE_OFFSET:SIGNATURE_OFFSET + SIGNATURE_BYTES], decision['signature'])
            self.assertEqual(trace.scenes[number], decision['record'])

    def test_a_decision_whose_frame_is_changed_missing_or_cut_is_refused(self):
        raw, _ = make_trace(scene_count=4, kept_signatures=[1, 2, 3], decisions=[(0, True)], tamper_decision=True)
        with self.assertRaisesRegex(rt.TraceError, 'decision 0: its frame does not match'):
            rt.Trace(raw)
        raw, _ = make_trace(scene_count=4, kept_signatures=[2, 3], decisions=[(1, False)])
        with self.assertRaisesRegex(rt.TraceError, 'decision 0: its frame is not among the kept signatures'):
            rt.Trace(raw)
        raw, _ = make_trace(scene_count=4, decisions=[(0, True)], image=b'')
        with self.assertRaisesRegex(rt.TraceError, 'length'):
            rt.Trace(raw[:-6])
        changed = bytearray(make_trace(scene_count=4, decisions=[(0, True)])[0])
        struct.pack_into('<I', changed, 124, rt.DECISION.size)
        with self.assertRaisesRegex(rt.TraceError, 'decision record size differs'):
            rt.Trace(bytes(changed))

    def test_a_frame_is_drawn_as_a_gray_png(self):
        frame = bytes(range(10, 18))  # 4 x 2
        self.assertEqual((4, 2, frame), read_gray_png(rt.gray_png(frame, 4, 2)))
        width, height, pixels = read_gray_png(rt.gray_png(frame, 4, 2, 3))
        self.assertEqual((12, 6), (width, height))
        self.assertEqual(bytes(value for row in (frame[:4], frame[4:]) for _ in range(3)
                               for value in row for _ in range(3)), pixels)
        with self.assertRaisesRegex(rt.TraceError, 'frame'):
            rt.gray_png(frame, 3, 2)

    def test_the_decisions_command_lists_them_and_says_what_it_cannot_draw(self):
        raw, _ = make_trace(scene_count=4, kept_signatures=[1, 2, 3], decisions=[(0, True), (2, False)])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'record-0001-terminal.json'
            path.write_text(json.dumps(terminal(entry(raw))))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = rt.main(['decisions', str(path), '--out', str(Path(folder) / 'drawn')])
            text = output.getvalue()
            self.assertEqual(0, code)
            self.assertIn('decisions: 2 kept of 7', text)
            self.assertIn('restarts 0: scene 0 (capture 7000), command 40 PAUSE', text)
            self.assertIn('restarts 1: scene 2 (capture 7002), command 42 MOVE direction 1, decided on capture 7001', text)
            # A frame of 32 bytes is not the 224x104 the phone records.
            self.assertEqual(2, text.count('not drawn'))
            self.assertEqual([], list((Path(folder) / 'drawn').glob('*')))
        raw, _ = make_trace()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'record-0001-terminal.json'
            path.write_text(json.dumps(terminal(entry(raw))))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = rt.main(['decisions', str(path)])
            self.assertEqual(0, code)
            self.assertIn('recorded before decisions were kept', output.getvalue())

    def test_a_signature_that_differs_from_its_scene_hash_is_refused(self):
        raw, _ = make_trace(tamper_signature=True)
        with self.assertRaisesRegex(rt.TraceError, 'does not match its Scene record'):
            rt.Trace(raw)

    def test_a_trace_whose_length_or_layout_differs_is_refused(self):
        raw, _ = make_trace()
        with self.assertRaisesRegex(rt.TraceError, 'length differs'):
            rt.Trace(raw + b'\x00')
        with self.assertRaisesRegex(rt.TraceError, 'NG2TRACE'):
            rt.Trace(b'NOTTRACE' + raw[8:])
        bad = bytearray(raw)
        struct.pack_into('<I', bad, 8, 3)
        with self.assertRaisesRegex(rt.TraceError, 'version'):
            rt.Trace(bytes(bad))


class TraceDecodeTests(unittest.TestCase):
    def setUp(self):
        self.raw, _ = make_trace()

    def test_the_device_entry_decodes_to_its_recorded_bytes(self):
        self.assertEqual(rt.decode(entry(self.raw)), self.raw)

    def test_a_changed_hash_length_or_encoding_is_refused(self):
        with self.assertRaisesRegex(rt.TraceError, 'recorded hash'):
            rt.decode(entry(self.raw, raw_sha256='0' * 64))
        with self.assertRaisesRegex(rt.TraceError, 'recorded hash'):
            rt.decode(entry(self.raw, raw_bytes=len(self.raw) + 1))
        with self.assertRaisesRegex(rt.TraceError, 'compressed trace length'):
            rt.decode(entry(self.raw, compressed_bytes=1))
        with self.assertRaisesRegex(rt.TraceError, 'encoding'):
            rt.decode(entry(self.raw, encoding='zlib'))

    def test_zlib_framing_truncation_and_trailing_bytes_are_refused(self):
        wrapped = zlib.compress(self.raw)
        with self.assertRaises(rt.TraceError):
            rt.decode(entry(self.raw, data_base64=base64.b64encode(wrapped).decode(), compressed_bytes=len(wrapped)))
        good = base64.b64decode(entry(self.raw)['data_base64'])
        for packed in (good[:-4], good + b'\x00\x01'):
            with self.assertRaises(rt.TraceError):
                rt.decode(entry(self.raw, data_base64=base64.b64encode(packed).decode(), compressed_bytes=len(packed)))
        with self.assertRaisesRegex(rt.TraceError, 'base64'):
            rt.decode(entry(self.raw, data_base64='not base64!'))

    def test_an_omitted_trace_reports_why(self):
        omitted = {'schema': rt.SCHEMA, 'level': 3, 'omitted': 'no-room', 'limit_bytes': 1000,
                   'candidates': [{'level': 0, 'raw_bytes': 9, 'compressed_bytes': 0}]}
        with self.assertRaisesRegex(rt.TraceError, 'no-room'):
            rt.decode(omitted)


class TraceLoadTests(unittest.TestCase):
    def test_a_received_run_zip_or_its_folder_gives_the_terminal_trace(self):
        raw, _ = make_trace()
        with tempfile.TemporaryDirectory() as directory:
            path = run_zip(Path(directory) / ('test-126-%s.zip' % RUN), terminal(entry(raw)))
            for source in (path, Path(directory)):
                record, trace = rt.load(source)
                self.assertEqual(record['kind'], 'terminal')
                self.assertEqual(rt.decode(trace), raw)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(rt.main(['timeline', str(path)]), 0)
            self.assertIn('trace level 0: calls 0..5 of 6', output.getvalue())
            # Arguments keep their positions: a zero between two values is shown.
            self.assertIn(' a=7000,7001,7002,0,1 ', output.getvalue())

    def test_a_run_from_before_the_trace_is_named_as_such(self):
        with tempfile.TemporaryDirectory() as directory:
            path = run_zip(Path(directory) / ('test-126-%s.zip' % RUN), terminal(None))
            with self.assertRaisesRegex(rt.TraceError, 'before TEST142'):
                rt.load(path)


class GrownLayoutTests(unittest.TestCase):
    """TEST144: a controller that only appended members can replay an older trace (``--grown``)."""

    class FakeLib:
        """The replay calls without a compiler: the build's layout is the trace's, with a longer image."""
        def __init__(self, header, extra):
            self.header, self.extra, self.restored = header, extra, None

        def ng2_replay_layout(self, ref):
            built = ref._obj
            for index, field in enumerate(rt.LAYOUT_FIELDS):
                built[index] = self.header[field] + (self.extra if field == 'image_bytes' else 0)

        def ng2_controller_create_cycle(self, _):
            return 1

        def ng2_replay_restore(self, engine, image, size):
            self.restored = image.raw[:size]
            return 1

        def ng2_controller_status(self, engine, out):
            pass

        def ng2_controller_destroy(self, engine):
            pass

    def setUp(self):
        raw, _ = make_trace()
        self.trace = rt.Trace(raw)
        self.addCleanup(setattr, rt, 'GROWN', False)
        # The made trace's image is a few bytes long.
        self.addCleanup(setattr, rt, 'GROWN_FROM', rt.GROWN_FROM)
        rt.GROWN_FROM = 0

    def test_an_image_from_before_a_member_was_removed_is_refused(self):
        rt.GROWN = True
        rt.GROWN_FROM = self.trace.header['image_bytes'] + 1
        with self.assertRaisesRegex(rt.TraceError, 'image_bytes'):
            rt.replay(self.FakeLib(self.trace.header, 16), self.trace, limit=0)
        rt.GROWN_FROM = self.trace.header['image_bytes']
        rt.replay(self.FakeLib(self.trace.header, 16), self.trace, limit=0)

    def test_a_longer_image_in_the_build_is_refused_by_default(self):
        lib = self.FakeLib(self.trace.header, 16)
        with self.assertRaisesRegex(rt.TraceError, 'image_bytes'):
            rt.replay(lib, self.trace, limit=0)

    def test_grown_restores_the_old_image_as_a_prefix_and_zero_fills_the_rest(self):
        rt.GROWN = True
        lib = self.FakeLib(self.trace.header, 16)
        rt.replay(lib, self.trace, limit=0)
        self.assertEqual(self.trace.image + bytes(16), lib.restored)

    def test_grown_does_not_accept_a_shorter_image_or_another_changed_field(self):
        rt.GROWN = True
        with self.assertRaisesRegex(rt.TraceError, 'image_bytes'):
            rt.replay(self.FakeLib(self.trace.header, -8), self.trace, limit=0)
        header = dict(self.trace.header)
        header['scene_bytes'] += 4
        lib = self.FakeLib(header, 16)
        with self.assertRaisesRegex(rt.TraceError, 'scene_bytes'):
            rt.replay(lib, self.trace, limit=0)


if __name__ == '__main__':
    unittest.main()
