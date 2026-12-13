"""TEST146 the whole run in numbered parts: replay from the creation call.

User, 2026-12-13: keep a record that replays the whole run, not only the
last ~128 observations, and never lose part of it.  The controller hands out
its trace in numbered parts (every 64 Scenes, 4096 calls or 1.5 MB), each
holding its calls, Scene records, signatures (the first of a part whole, the
rest as byte differences) and structure inputs.  Taken parts leave the
controller, so its memory does not grow with the run.  Joined in order they
replay the run from the creation call, with no saved state image.

Host runs of the production C calls (the TEST060 synthetic goal world and
direct calls); not an iPhone recording.
"""
import ctypes as C
import heapq
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
import replay_trace as rt  # noqa: E402
import test_native_goal_world as world  # noqa: E402
import test_native_replay_trace142 as trace142  # noqa: E402

SECOND = trace142.SECOND
T0 = trace142.T0


def take_all(lib, engine):
    parts = []
    while True:
        size = lib.ng2_controller_trace_part_take(engine, None, 0)
        if not size:
            return parts
        buffer = (C.c_uint8 * size)()
        written = lib.ng2_controller_trace_part_take(engine, buffer, size)
        assert written == size, (written, size)
        parts.append(bytes(buffer))


class PartedGoalRun(world.GoalRun):
    """The goal world run, taking parts as the phone does (after each observation)."""

    def __init__(self, lib, trace_lib, *args):
        self.trace_lib = trace_lib
        self.parts = []
        self.most_waiting = 0
        super().__init__(lib, *args)

    def run(self):
        try:
            while self.queue and self.now <= world.EPOCH + 16 * world.SECOND:
                self.now, _, kind, payload = heapq.heappop(self.queue)
                self.dispatch(kind, payload)
                waiting = self.trace_lib.ng2_controller_trace_part_waiting(self.engine)
                self.most_waiting = max(self.most_waiting, waiting)
                self.parts += take_all(self.trace_lib, self.engine)
                if self.status().terminal:
                    break
            self.trace_lib.ng2_controller_trace_part_close(self.engine)
            self.parts += take_all(self.trace_lib, self.engine)
            self.export = rt.export(self.trace_lib, self.engine, 0)
            final = rt.Status()
            self.trace_lib.ng2_controller_status(self.engine, C.byref(final))
            self.final_bytes = bytes(final)
            return self
        finally:
            self.lib.ng2_controller_destroy(self.engine)
            self.engine = None


class TracePartsWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ng2-parts146-world-')
        cls.lib, _, _ = world.compile_world(cls.temp.name, controller=rt.SHIM)
        cls.trace_lib = rt.bind(C.CDLL(cls.lib._name))
        cls.run_ = PartedGoalRun(cls.lib, cls.trace_lib, 3, 7, 60 * world.MS, 0).run()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_the_parts_join_into_every_call_scene_signature_and_structure(self):
        joined = rt.Parts(self.run_.parts)
        whole = rt.Trace(self.run_.export)
        self.assertGreater(len(self.run_.parts), 1, 'the run is long enough to need several parts')
        self.assertEqual(list(range(len(self.run_.parts))), [p['number'] for p in joined.headers])
        self.assertEqual(whole.header['calls_total'], len(joined.calls))
        self.assertEqual([c['sequence'] for c in joined.calls], list(range(len(joined.calls))))
        self.assertEqual(1 if joined.calls[0]['kind'] in (1, 2) else 0, 1, 'the first call is the creation')
        self.assertEqual(whole.header['scenes_total'], len(joined.scenes))
        self.assertEqual(sorted(joined.scenes), sorted(joined.signatures), 'every Scene keeps its signature')
        for number, data in whole.signatures.items():
            self.assertEqual(data, joined.signatures[number])
        for row in whole.calls:
            self.assertEqual(row, joined.calls[row['sequence']])
        self.assertTrue(joined.headers[-1]['final'])
        self.assertTrue(all(not h['final'] for h in joined.headers[:-1]))

    def test_the_whole_run_replays_from_the_creation_call(self):
        report = rt.replay_parts(self.trace_lib, rt.Parts(self.run_.parts))
        self.assertEqual([], report['differences'])
        self.assertEqual(len(rt.Parts(self.run_.parts).calls), report['replayed'])
        self.assertEqual(self.run_.final_bytes, report['final'])

    def test_parts_taken_after_each_observation_never_pile_up(self):
        self.assertLessEqual(self.run_.most_waiting, 1)

    def test_a_missing_reordered_or_changed_part_is_refused(self):
        parts = self.run_.parts
        with self.assertRaisesRegex(rt.TraceError, 'part'):
            rt.Parts(parts[:1] + parts[2:])
        with self.assertRaisesRegex(rt.TraceError, 'part'):
            rt.Parts([parts[1], parts[0]] + parts[2:])
        changed = bytearray(parts[0])
        changed[-1] ^= 1
        with self.assertRaises(rt.TraceError):
            rt.Parts([bytes(changed)] + parts[1:])
        with self.assertRaisesRegex(rt.TraceError, 'final'):
            rt.Parts(parts[:-1])


class TracePartsRecordTests(trace142.ReplayTraceRecordTests):
    """Direct calls: part limits, the unchanged export and state, memory."""

    def drive(self, scenes):
        for seed in range(scenes):
            self.observe(trace142.scene(seed))
            self.tick()

    def test_a_part_closes_at_64_scenes_and_the_next_begins_where_it_ended(self):
        self.drive(130)
        parts = take_all(self.lib, self.engine)
        self.assertEqual(2, len(parts), 'two closed parts of 64 Scenes; the rest is still open')
        joined = rt.Parts(parts, final=False)
        self.assertEqual([64, 64], [h['scene_count'] for h in joined.headers])
        self.assertEqual(joined.headers[1]['first_call'], joined.headers[0]['first_call'] + joined.headers[0]['call_count'])
        self.lib.ng2_controller_trace_part_close(self.engine)
        rest = take_all(self.lib, self.engine)
        self.assertEqual(1, len(rest))
        joined = rt.Parts(parts + rest)
        self.assertEqual(130, len(joined.scenes))

    def test_the_first_signature_of_a_part_is_whole_and_the_others_are_differences(self):
        self.drive(70)
        part = take_all(self.lib, self.engine)[0]
        flags = rt.Parts.signature_flags(part)
        self.assertEqual([0] + [1] * 63, flags)

    def test_taking_parts_changes_nothing_the_controller_keeps(self):
        self.drive(70)
        state = (C.c_uint8 * self.lib.ng2_replay_image_bytes())()
        before = bytes(state[:self.lib.ng2_replay_state(self.engine, state, len(state))])
        export = rt.export(self.lib, self.engine, 0)
        take_all(self.lib, self.engine)
        self.lib.ng2_controller_trace_part_close(self.engine)
        take_all(self.lib, self.engine)
        after = bytes(state[:self.lib.ng2_replay_state(self.engine, state, len(state))])
        self.assertEqual(before, after)
        self.assertEqual(export, rt.export(self.lib, self.engine, 0), 'the old export is unchanged')

    def test_the_saved_state_keeps_its_size(self):
        self.assertEqual(731288, self.lib.ng2_replay_image_bytes(),
                         'parts live beside the trace rings, not in the controller image')

    def test_taken_parts_leave_the_controller(self):
        self.drive(200)
        self.assertEqual(3, self.lib.ng2_controller_trace_part_waiting(self.engine))
        take_all(self.lib, self.engine)
        self.assertEqual(0, self.lib.ng2_controller_trace_part_waiting(self.engine))

    def test_a_controller_without_its_trace_has_no_parts(self):
        self.lib.ng2_replay_drop_trace(self.engine)
        self.drive(5)
        self.assertEqual(0, self.lib.ng2_controller_trace_part_take(self.engine, None, 0))
        self.lib.ng2_controller_trace_part_close(self.engine)


for _name in dir(trace142.ReplayTraceRecordTests):
    if _name.startswith('test_') and _name not in vars(TracePartsRecordTests):
        setattr(TracePartsRecordTests, _name, None)


if __name__ == '__main__':
    unittest.main()
