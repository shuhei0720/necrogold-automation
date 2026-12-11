"""TEST142 replay trace: what the product controller records, and replay.

The trace is diagnostic only.  These tests compile the product controller
through tools/replay_trace_shim.c, which includes NG2Controller.c unchanged
and only adds access to the saved state image.  The world replay uses the
TEST060 synthetic goal world (tests/test_native_goal_world.py): it is a host
run of the production C calls, not an iPhone recording.
"""
import base64
import contextlib
import ctypes as C
import hashlib
import heapq
import io
import json
import random
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
# The TEST060 world module imports its fixtures as top-level modules.
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
import replay_trace as rt  # noqa: E402
import test_native_goal_world as world  # noqa: E402
from test_native_controller import Scene  # noqa: E402

SECOND = 1_000_000_000
T0 = 5 * SECOND
RING = 6112
IRREGULAR = 288
SIGNATURE = 23296
SIGNATURE_OFFSET = 488


def scene(seed, state=2, goods=0):
    rng = random.Random(seed)
    s = Scene(abi_version=1, struct_size=C.sizeof(Scene), state=state, restart_label=1, goods=goods)
    for index in range(230):
        s.tiles[index] = rng.choice((1, 1, 1, 3, 4))
        s.protected_cells[index] = rng.random() < 0.05
    s.tiles[5 * 23 + 11] = 1
    s.signature[:] = bytes(rng.randrange(20, 100) for _ in range(SIGNATURE))
    s.fingerprint[:] = bytes(rng.randrange(256) for _ in range(48))
    s.beat_valid, s.beat_remaining, s.beat_spacing, s.beat_center = 1, rng.random(), 104.0, 446.0
    return s


def without_signature(s):
    data = bytes(s)
    return data[:SIGNATURE_OFFSET] + data[SIGNATURE_OFFSET + SIGNATURE:]


class ReplayTraceRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ng2-trace142-')
        cls.lib = rt.build(cls.temp.name, fp_contract='off')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.engine = self.lib.ng2_controller_create_cycle(T0)
        self.assertTrue(self.engine)
        self.addCleanup(self.lib.ng2_controller_destroy, self.engine)
        self.now = T0 + SECOND
        self.number = 0

    def trace(self, level=2, engine=None):
        return rt.Trace(rt.export(self.lib, engine or self.engine, level))

    def status(self, engine=None):
        out = rt.Status()
        self.lib.ng2_controller_status(engine or self.engine, C.byref(out))
        return bytes(out)

    def observe(self, s, engine=None):
        self.number += 1
        self.now += 70_000_000
        return self.lib.ng2_controller_observe(engine or self.engine, C.byref(s), self.number,
                                               self.now - 20_000_000, self.now - 1, 0, 1)

    def tick(self, engine=None):
        self.now += 5_000_000
        command = rt.Command()
        return self.lib.ng2_controller_tick(engine or self.engine, self.now, 1, 0, 1, C.byref(command))

    def test_each_state_changing_call_is_recorded_once_with_its_arguments_and_result(self):
        l, e = self.lib, self.engine
        ring, irregular = (C.c_uint8 * RING)(), (C.c_uint8 * IRREGULAR)()
        ring[0], irregular[0] = 7, 9
        s1, s2, s3, s4 = scene(1), scene(2), scene(3), scene(4)
        command = rt.Command()
        calls = [
            (4, lambda: l.ng2_controller_observe_at(e, C.byref(s1), 11, 101, 102, 0, 1, 103), (11, 101, 102, 0, 1, 103)),
            (3, lambda: l.ng2_controller_observe(e, C.byref(s2), 12, 104, 105, 0, -1), (12, 104, 105, 0, -1)),
            (5, lambda: l.ng2_controller_observe_irregular_at(e, C.byref(s3), irregular, 13, 106, 107, 1, 0, 108),
             (13, 106, 107, 1, 0, 108)),
            (6, lambda: l.ng2_controller_tick(e, T0 + 2 * SECOND, 1, 0, 1, C.byref(command)), (T0 + 2 * SECOND, 1, 0, 1)),
            (7, lambda: l.ng2_controller_begin(e, 21, T0 + 3 * SECOND, 0, 1, 1), (21, T0 + 3 * SECOND, 0, 1, 1)),
            (8, lambda: l.ng2_controller_complete(e, 22, T0 + 4 * SECOND, -2), (22, T0 + 4 * SECOND, -2)),
            (10, lambda: l.ng2_controller_cycle_worker_begin(e, 31, 32, 33, 34), (31, 32, 33, 34)),
            (11, lambda: l.ng2_controller_cycle_assess(e, 35, 36, 37, 38, ring), (35, 36, 37, 38)),
            (12, lambda: l.ng2_controller_cycle_durable(e, 39, 40, 41, 42), (39, 40, 41, 42)),
            (13, lambda: l.ng2_controller_cycle_intent_commit(e, 43, 44, 45, 46, 47), (43, 44, 45, 46, 47)),
            (14, lambda: l.ng2_controller_cycle_outcome_commit(e, 48, 49, 50, 51), (48, 49, 50, 51)),
            (15, lambda: l.ng2_controller_cycle_fail(e, 52, 53, -4), (52, 53, -4)),
            (16, lambda: l.ng2_controller_cycle_storage_failed(e, 54, 55), (54, 55)),
            (17, lambda: l.ng2_controller_irregular_ring_settled(e, 56, 57, 58, 59, ring, 60), (56, 57, 58, 59, 60)),
            (18, lambda: l.ng2_controller_irregular_durable(e, 61, 62, 63, 64), (61, 62, 63, 64)),
            (19, lambda: l.ng2_controller_irregular_intent_commit(e, 65, 66, 67, 68, 69), (65, 66, 67, 68, 69)),
            (20, lambda: l.ng2_controller_irregular_outcome_commit(e, 70, -3, 71, 72, 73, 74), (70, -3, 71, 72, 73, 74)),
            (21, lambda: l.ng2_controller_irregular_storage_failed(e, 75, 76), (75, 76)),
            (22, lambda: l.ng2_controller_enable_irregular(e), ()),
            (23, lambda: l.ng2_controller_enable_restart_yield(e), ()),
            (24, lambda: l.ng2_controller_restart_yield_goods(e, C.byref(s4), 77, 78, 79, 80, 81), (77, 78, 79, 80, 81)),
            (25, lambda: l.ng2_controller_restart_yield_permit(e, 82, 83, 84, 85), (82, 83, 84, 85)),
            (26, lambda: l.ng2_controller_enable_continuous(e, 2, 86), (2, 86)),
            (27, lambda: l.ng2_controller_enable_initial_restart(e), ()),
            (28, lambda: l.ng2_controller_continuous_finish(e, 87, 88, 89, 90), (87, 88, 89, 90)),
            (9, lambda: l.ng2_controller_cancel(e, T0 + 9 * SECOND, 17), (T0 + 9 * SECOND, 17)),
        ]
        results, afters = [], {}
        for kind, call, _ in calls:
            results.append(call())
            if kind in rt.SCENE_KINDS:
                afters[kind] = self.status()
        trace = self.trace()
        # CREATE is the first call of the world run (ReplayTraceWorldTests).
        self.assertEqual(set(rt.KINDS) - {1}, {row['kind'] for row in trace.calls})
        self.assertEqual((2, (T0,)), (trace.calls[0]['kind'], tuple(trace.calls[0]['a'][:1])))
        self.assertEqual(len(calls) + 1, len(trace.calls))
        scenes = {3: s2, 4: s1, 5: s3, 24: s4}
        for (kind, _, arguments), result, row in zip(calls, results, trace.calls[1:]):
            with self.subTest(kind=rt.KINDS[kind]):
                self.assertEqual(kind, row['kind'])
                self.assertEqual(tuple(arguments), tuple(rt.signed(v) for v in row['a'][:len(arguments)]))
                if kind not in rt.VOID_KINDS:
                    self.assertEqual(result, row['result'])
                if kind in scenes:
                    record = trace.scenes[row['scene'] - 1]
                    self.assertEqual((row['sequence'], kind), (record['call'], record['kind']))
                    self.assertEqual(without_signature(scenes[kind]), record['body'])
                    self.assertEqual(rt.fnv(bytes(scenes[kind].signature)), record['signature_hash'])
                    self.assertEqual(afters[kind], record['after'])
                else:
                    self.assertEqual(0, row['scene'])
                if kind in (5, 11, 17):
                    blob = trace.blobs[row['blob'] - 1]
                    self.assertEqual((row['sequence'], kind), (blob['call'], blob['kind']))
                    self.assertEqual(IRREGULAR if kind == 5 else RING, blob['size'])
                    self.assertEqual(9 if kind == 5 else 7, blob['data'][0])
                else:
                    self.assertEqual(0, row['blob'])
        self.assertEqual(0, self.lib.ng2_replay_trace_depth(e))

    def test_a_public_call_made_inside_another_is_not_recorded(self):
        self.lib.ng2_controller_observe(self.engine, C.byref(scene(5)), 1, T0 + 10, T0 + 20, 0, 1)
        self.lib.ng2_controller_enable_continuous(self.engine, 1, T0 + 100 * SECOND)
        kinds = [row['kind'] for row in self.trace().calls]
        self.assertEqual([2, 3, 26], kinds)
        self.assertEqual(0, self.lib.ng2_replay_trace_depth(self.engine))

    def test_rings_keep_the_newest_calls_and_scenes_and_count_every_call(self):
        for _ in range(600):
            self.observe(scene(6))
        for _ in range(9000):
            self.tick()
        trace = self.trace()
        h = trace.header
        self.assertEqual((9601, 8192, 9601 - 8192), (h['calls_total'], h['call_count'], h['first_call']))
        self.assertEqual(list(range(h['first_call'], 9601)), [row['sequence'] for row in trace.calls])
        self.assertEqual((600, 512, 88), (h['scenes_total'], h['scene_count'], h['first_scene']))
        self.assertEqual(list(range(88, 600)), sorted(trace.scenes))

    def test_the_saved_image_is_the_state_just_before_every_64th_scene(self):
        size = self.lib.ng2_replay_image_bytes()
        for index in range(130):
            if index in (0, 64, 128):
                before = (C.c_uint8 * size)()
                self.assertEqual(size, self.lib.ng2_replay_state(self.engine, before, size))
                expected = bytes(before)
            self.observe(scene(100 + index))
            self.tick()
            if index in (0, 64, 128):
                trace = self.trace(level=1)
                self.assertEqual((1, index, expected), (trace.header['image_present'],
                                                        trace.header['image_scene'], trace.image))
                observe = [row for row in trace.calls if row['kind'] == 3][-1]
                self.assertEqual(observe['sequence'], trace.header['image_call'])

    def test_each_level_uses_only_an_image_whose_later_inputs_are_all_kept(self):
        signatures = {}
        for index in range(130):
            s = scene(200 + index)
            signatures[index] = bytes(s.signature)
            self.observe(s)
        older, newer, none = self.trace(0), self.trace(1), self.trace(2)
        self.assertEqual((64, 66), (older.header['image_scene'], older.header['signature_count']))
        self.assertEqual((128, 2), (newer.header['image_scene'], newer.header['signature_count']))
        self.assertEqual((0, 0, None), (none.header['image_present'], none.header['signature_count'], none.image))
        self.assertEqual({k: signatures[k] for k in range(64, 130)}, older.signatures)
        for _ in range(8200):
            self.tick()
        for level in (0, 1):
            with self.subTest(level=level):
                self.assertEqual(0, self.trace(level).header['image_present'])
        # A structure input lost from its ring also retires an image.
        other = self.lib.ng2_controller_create_cycle(T0)
        self.addCleanup(self.lib.ng2_controller_destroy, other)
        self.observe(scene(7), engine=other)
        self.assertEqual(1, self.trace(1, other).header['image_present'])
        ring = (C.c_uint8 * RING)()
        for job in range(17):
            self.lib.ng2_controller_cycle_assess(other, job + 1, 1, 0, T0 + 2 * SECOND, ring)
        trace = self.trace(1, other)
        self.assertEqual((17, 16, 1, 0), (trace.header['blobs_total'], trace.header['blob_count'],
                                          trace.header['first_blob'], trace.header['image_present']))

    def test_export_reports_its_size_and_writes_only_into_enough_space(self):
        for index in range(3):
            self.observe(scene(300 + index))
            self.tick()
        export = self.lib.ng2_controller_trace_export
        size = export(self.engine, 0, None, 0)
        self.assertGreater(size, 128)
        short = (C.c_uint8 * size)(*([0xAA] * size))
        self.assertEqual(size, export(self.engine, 0, short, size - 1))
        self.assertEqual(bytes([0xAA] * size), bytes(short))
        full = (C.c_uint8 * size)()
        self.assertEqual(size, export(self.engine, 0, full, size))
        self.assertEqual(size, len(rt.export(self.lib, self.engine, 0)))
        rt.Trace(bytes(full))
        for level in (-1, 3):
            self.assertEqual(0, export(self.engine, level, None, 0))
        self.assertEqual(0, export(None, 0, None, 0))

    def test_a_controller_without_its_trace_gives_the_same_results(self):
        other = self.lib.ng2_controller_create_cycle(T0)
        self.addCleanup(self.lib.ng2_controller_destroy, other)
        self.assertEqual(1, self.lib.ng2_replay_drop_trace(other))
        saved = (self.now, self.number)
        for engine in (self.engine, other):
            self.now, self.number = saved
            rows = []
            for index in range(40):
                rows.append((self.observe(scene(400 + index % 3), engine), self.status(engine)))
                rows.append((self.tick(engine), self.status(engine)))
            if engine == self.engine:
                traced = rows
        self.assertEqual(traced, rows)
        self.assertEqual(0, self.lib.ng2_controller_trace_export(other, 0, None, 0))


class TracedGoalRun(world.GoalRun):
    """The TEST060 goal world run, exporting the trace before its engine ends."""

    def __init__(self, lib, trace_lib, *args):
        self.trace_lib = trace_lib
        super().__init__(lib, *args)

    def run(self):
        try:
            while self.queue and self.now <= world.EPOCH + 16 * world.SECOND:
                self.now, _, kind, payload = heapq.heappop(self.queue)
                self.dispatch(kind, payload)
                if self.status().terminal:
                    break
            self.exports = {level: rt.export(self.trace_lib, self.engine, level) for level in (0, 1, 2)}
            final = rt.Status()
            self.trace_lib.ng2_controller_status(self.engine, C.byref(final))
            self.final_bytes = bytes(final)
            return self
        finally:
            self.lib.ng2_controller_destroy(self.engine)
            self.engine = None


class ReplayTraceWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ng2-trace142-world-')
        cls.lib, _, _ = world.compile_world(cls.temp.name, controller=rt.SHIM)
        cls.trace_lib = rt.bind(C.CDLL(cls.lib._name))
        cls.run_ = TracedGoalRun(cls.lib, cls.trace_lib, 3, 7, 60 * world.MS, 0).run()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_the_world_run_is_whole_in_its_trace(self):
        trace = rt.Trace(self.run_.exports[0])
        h = trace.header
        kinds = {row['kind'] for row in trace.calls}
        self.assertEqual((0, h['calls_total']), (h['first_call'], h['call_count']))
        self.assertTrue({1, 3, 6, 7, 8} <= kinds, kinds)
        self.assertEqual((1, 0), (h['image_present'], h['image_scene']))
        self.assertEqual(h['scenes_total'], h['signature_count'])
        self.assertEqual(1, rt.status(self.run_.final_bytes).goods)

    def test_replay_from_the_saved_image_gives_every_result_command_and_status(self):
        trace = rt.Trace(self.run_.exports[0])
        report = rt.replay(self.trace_lib, trace)
        self.assertEqual([], report['differences'])
        self.assertEqual(trace.header['calls_total'] - trace.header['image_call'], report['replayed'])
        self.assertEqual(self.run_.final_bytes, report['final'])

    def test_the_device_record_of_the_run_replays_from_its_zip(self):
        # The device form: raw deflate, base64, lengths and hash, inside the
        # terminal record of a received run ZIP; the CLI builds its own core.
        raw = self.run_.exports[0]
        deflater = zlib.compressobj(6, zlib.DEFLATED, -15)
        packed = deflater.compress(raw) + deflater.flush()
        trace = {'schema': rt.SCHEMA, 'level': 0, 'encoding': 'deflate-raw', 'raw_bytes': len(raw),
                 'raw_sha256': hashlib.sha256(raw).hexdigest(), 'compressed_bytes': len(packed),
                 'limit_bytes': 512 * 1024, 'data_base64': base64.b64encode(packed).decode()}
        record = {'schema': 'ngg2-cycle-record-v1', 'kind': 'terminal', 'sequence': 1,
                  'payload': {'controller': {'terminal': 1, 'trace': trace}}}
        run_id = '0' * 31 + '1'
        path = Path(self.temp.name) / ('test-126-%s.zip' % run_id)
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('test-126/cycle-%s/records/record-0001-terminal.json' % run_id, json.dumps(record))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = rt.main(['replay', str(path), '--fp-contract', 'off'])
        report = json.loads(output.getvalue())
        self.assertEqual((0, []), (code, report['differences']))
        self.assertEqual(1, report['final']['goods'])

    def test_replay_reports_a_missing_call(self):
        trace = rt.Trace(self.run_.exports[0])
        begin = next(index for index, row in enumerate(trace.calls) if row['kind'] == 7 and row['result'] == 1)
        del trace.calls[begin]
        self.assertTrue(rt.replay(self.trace_lib, trace)['differences'])

    def test_replay_reports_a_changed_scene(self):
        trace = rt.Trace(self.run_.exports[0])
        number = max(trace.scenes)
        record = trace.scenes[number]
        body = bytearray(record['body'])
        body[8:12] = struct.pack('<i', 1 if body[8] != 1 else 2)
        record['body'] = bytes(body)
        self.assertTrue(rt.replay(self.trace_lib, trace)['differences'])


if __name__ == '__main__':
    unittest.main()
