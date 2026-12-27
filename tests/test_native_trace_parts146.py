"""TEST146 the whole run in numbered parts: replay from the creation call.

User, 2026-12-13: keep a record that replays the whole run, not only the
last ~128 observations, and never lose part of it.  The controller hands out
its trace in numbered parts (every 4096 calls or 1 MiB), each
holding its calls, Scene records, signatures (the first of a part whole, the
rest as byte differences) and structure inputs.  Taken parts leave the
controller, so its memory does not grow with the run.  Joined in order they
replay the run from the creation call, with no saved state image.

Host runs of the production C calls (the TEST060 synthetic goal world and
direct calls); not an iPhone recording.
"""
import base64
import ctypes as C
import hashlib
import heapq
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
import replay_trace as rt  # noqa: E402
import test_native_goal_world as world  # noqa: E402
import test_native_replay_trace142 as trace142  # noqa: E402
import test_replay_trace_tool142 as tool142  # noqa: E402

SECOND = trace142.SECOND
T0 = trace142.T0
MIB = 1024 * 1024
# One call's most bytes in a part: its record, a Scene record with the
# difference flag and signature, and a structure record (16 + NG2RingResult).
LARGEST_CALL = 80 + 1064 + 4 + 23296 + 16 + 6112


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


RUN = 'c' * 32


def device_run_zip(path, parts, *, per_record=1024 * 1024, complete=True, change=None, keep_trace=None):
    """A received run ZIP holding the parts as the phone writes them.

    As NG2ReplayTrace.pack/recordGroups/recordPayload and the Runtime's
    storeTraceParts: each part raw-deflated alone and base64 coded, about
    1 MiB compressed per `trace_part` record, the records chained before the
    terminal record, and the terminal's controller.trace_parts naming them.
    """
    packed = []
    for raw in parts:
        deflater = zlib.compressobj(6, zlib.DEFLATED, -15)
        data = deflater.compress(raw) + deflater.flush()
        header = rt.Parts.part_header(raw)
        packed.append(dict(number=header['number'], final=header['final'], raw_bytes=len(raw),
                           raw_sha256=hashlib.sha256(raw).hexdigest(), compressed_bytes=len(data),
                           data_base64=base64.b64encode(data).decode()))
    groups, group, size = [], [], 0
    for part in packed:
        if group and size + part['compressed_bytes'] > per_record:
            groups.append(group)
            group, size = [], 0
        group.append(part)
        size += part['compressed_bytes']
    if group:
        groups.append(group)
    files, rows, previous = {}, [], None
    for sequence, group in enumerate(groups, 1):
        body = dict(schema='ngg2-cycle-record-v1', run_id=RUN, sequence=sequence, kind='trace_part', cycle=0,
                    previous=previous, payload=dict(schema='ngg2-trace-part-v1', encoding='deflate-raw',
                    first_number=group[0]['number'], count=len(group), parts=group))
        raw = json.dumps(body, sort_keys=True, separators=(',', ':')).encode()
        files[sequence] = ('trace_part', raw)
        previous = hashlib.sha256(raw).hexdigest()
        rows.append(dict(sequence=sequence, sha256=previous, first_number=group[0]['number'], count=len(group)))
    summary = dict(schema='ngg2-trace-parts-v1', complete=complete, parts=len(parts), taken=len(parts),
                   next_number=len(parts), streamed_calls=0, broken=False, failed=False, limit_stop=False,
                   raw_bytes=sum(len(p) for p in parts), compressed_bytes=sum(p['compressed_bytes'] for p in packed),
                   limit_bytes=64 * 1024 * 1024, records=rows)
    controller = {'terminal': 1, 'input_state': 0, 'current_command_id': 0, 'trace_parts': summary}
    if keep_trace is not None:
        controller['trace'] = keep_trace
    terminal = dict(schema='ngg2-cycle-record-v1', run_id=RUN, sequence=len(groups) + 1, kind='terminal', cycle=0,
                    previous=previous, payload={'cycle': {}, 'controller': controller})
    files[len(groups) + 1] = ('terminal', json.dumps(terminal, sort_keys=True, separators=(',', ':')).encode())
    if change is not None:
        change(files)
    with zipfile.ZipFile(path, 'w') as archive:
        prefix = 'test-126/cycle-%s/records/' % RUN
        archive.writestr(prefix + 'record-0000-session.json', '{}')
        for sequence, (kind, raw) in sorted(files.items()):
            archive.writestr(prefix + 'record-%04d-%s.json' % (sequence, kind), raw)
        archive.writestr(prefix + 'record-0513-frame.json', '{}')
    return path


class TracePartsRunZipTests(unittest.TestCase):
    """The tool reads the parts from a received run ZIP and replays the whole run."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ng2-parts146-zip-')
        cls.lib, _, _ = world.compile_world(cls.temp.name, controller=rt.SHIM)
        cls.trace_lib = rt.bind(C.CDLL(cls.lib._name))
        cls.run_ = PartedGoalRun(cls.lib, cls.trace_lib, 3, 7, 60 * world.MS, 0).run()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def zip(self, name, **options):
        return device_run_zip(Path(self.temp.name) / name, self.run_.parts, **options)

    def test_the_parts_come_back_from_the_records_the_phone_writes(self):
        path = self.zip('whole.zip', per_record=20_000)
        _, summary, parts = rt.load_parts(path)
        self.assertTrue(summary['complete'])
        self.assertGreater(len(summary['records']), 1, 'the parts span several records')
        self.assertEqual(self.run_.parts, parts)

    def test_corpus_replays_the_whole_run_from_its_creation(self):
        path = self.zip('corpus.zip', keep_trace={'schema': rt.SCHEMA, 'omitted': 'no-room'})
        rows = rt.corpus_rows(self.trace_lib, rt.load_traces([path]))
        self.assertEqual(1, len(rows))
        self.assertEqual('same', rows[0]['result'], rows[0])
        self.assertEqual('whole run', rows[0]['scope'])
        self.assertEqual(len(rt.Parts(self.run_.parts).calls), rows[0]['replayed'])

    def test_a_record_other_than_the_terminal_names_is_refused(self):
        def changed(files):
            kind, raw = files[1]
            files[1] = (kind, raw.replace(b'"cycle":0', b'"cycle":1', 1))
        path = self.zip('changed.zip', change=changed)
        with self.assertRaisesRegex(rt.TraceError, 'terminal'):
            rt.load_parts(path)
        rows = rt.corpus_rows(self.trace_lib, rt.load_traces([path]))
        self.assertEqual('unreadable', rows[0]['result'])

    def test_a_part_whose_bytes_differ_from_its_digest_is_refused(self):
        def changed(files):
            kind, raw = files[1]
            body = json.loads(raw)
            body['payload']['parts'][0]['raw_sha256'] = '0' * 64
            files[1] = (kind, json.dumps(body, sort_keys=True, separators=(',', ':')).encode())
            terminal = json.loads(files[max(files)][1])
            terminal['payload']['controller']['trace_parts']['records'][0]['sha256'] = \
                hashlib.sha256(files[1][1]).hexdigest()
            files[max(files)] = ('terminal', json.dumps(terminal).encode())
        with self.assertRaisesRegex(rt.TraceError, 'hash'):
            rt.load_parts(self.zip('digest.zip', change=changed))

    def test_a_run_the_phone_marks_incomplete_is_reported_and_replayed_as_far_as_it_goes(self):
        def cut(files):
            last = max(files)
            terminal = json.loads(files[last][1])
            listed = terminal['payload']['controller']['trace_parts']
            listed['records'] = listed['records'][:1]
            listed.update(complete=False, failure='trace_no_room')
            for sequence in [s for s in files if s not in (1, last)]:
                del files[sequence]
            files[last] = ('terminal', json.dumps(terminal).encode())
        path = self.zip('cut.zip', per_record=20_000, change=cut)
        rows = rt.corpus_rows(self.trace_lib, rt.load_traces([path]))
        self.assertEqual('incomplete', rows[0]['result'], rows[0])
        self.assertIn('trace_no_room', rows[0]['reason'])
        self.assertGreater(rows[0]['replayed'], 0)
        self.assertEqual(0, rows[0]['differences'])

    def test_parts_without_a_terminal_record_are_replayed_and_called_incomplete(self):
        # Review P0-2: the app stopped after the parts; they still replay from the creation.
        path = self.zip('no-terminal.zip', per_record=20_000, change=lambda files: files.pop(max(files)))
        terminal, summary, parts = rt.load_parts(path)
        self.assertIsNone(terminal)
        self.assertFalse(summary['complete'])
        self.assertEqual(self.run_.parts, parts)
        rows = rt.corpus_rows(self.trace_lib, rt.load_traces([path]))
        self.assertEqual('incomplete', rows[0]['result'], rows[0])
        self.assertIn('no terminal record', rows[0]['reason'])
        self.assertEqual(0, rows[0]['differences'])

    def test_a_run_before_test146_still_replays_its_last_calls(self):
        path = tool142.run_zip(Path(self.temp.name) / 'old.zip', tool142.terminal(None))
        rows = rt.corpus_rows(self.trace_lib, rt.load_traces([path]))
        self.assertEqual('no trace', rows[0]['result'])

    @unittest.skipUnless(rt.require_gcov(), 'gcov is not installed')
    def test_explain_walks_the_whole_run(self):
        path = self.zip('explain.zip')
        results = rt.explain(path, core=rt.CORE)
        self.assertTrue(results)
        self.assertIsNone(results[0]['warning'])
        self.assertTrue(results[0]['lines'])


class TracePartsRecordTests(trace142.ReplayTraceRecordTests):
    """Direct calls: part limits, the unchanged export and state, memory."""

    def drive(self, scenes):
        for seed in range(scenes):
            self.observe(trace142.scene(seed))
            self.tick()

    def test_a_part_closes_when_it_reaches_1_mib_and_the_next_begins_where_it_ended(self):
        # A part stays one record on the phone: 1 MiB plus one call, as
        # base64 with its record, is under the 2 MiB record limit.
        self.drive(130)
        parts = take_all(self.lib, self.engine)
        self.assertEqual(3, len(parts), 'three closed parts of 43 Scenes; the rest is still open')
        self.assertTrue(all(MIB <= len(part) < MIB + LARGEST_CALL for part in parts), [len(p) for p in parts])
        joined = rt.Parts(parts, final=False)
        self.assertEqual([43, 43, 43], [h['scene_count'] for h in joined.headers])
        for before, after in zip(joined.headers, joined.headers[1:]):
            self.assertEqual(after['first_call'], before['first_call'] + before['call_count'])
        self.lib.ng2_controller_trace_part_close(self.engine)
        rest = take_all(self.lib, self.engine)
        self.assertEqual(1, len(rest))
        joined = rt.Parts(parts + rest)
        self.assertEqual(130, len(joined.scenes))

    def test_a_run_whose_last_call_closes_a_part_still_ends_with_its_last_part(self):
        # Review P1-1: the 43rd observation fills the first part; closing the
        # run right after must still hand out a part marked as the last.
        self.drive(42)
        self.observe(trace142.scene(42))
        parts = take_all(self.lib, self.engine)
        self.assertEqual(1, len(parts), 'the 43rd observation closed the first part')
        self.lib.ng2_controller_trace_part_close(self.engine)
        parts += take_all(self.lib, self.engine)
        joined = rt.Parts(parts)
        self.assertTrue(joined.headers[-1]['final'])
        self.assertEqual(0, joined.headers[-1]['call_count'])
        self.assertEqual(43, len(joined.scenes))

    def test_a_part_closes_at_4096_calls(self):
        for _ in range(4100):
            self.tick()
        parts = take_all(self.lib, self.engine)
        self.assertEqual(1, len(parts))
        self.assertEqual(4096, rt.Parts.part_header(parts[0])['call_count'])

    def test_the_part_state_counts_parts_and_streamed_calls(self):
        self.drive(50)
        parts = take_all(self.lib, self.engine)
        state = (C.c_uint32 * 3)()
        self.lib.ng2_controller_trace_part_state(self.engine, state)
        joined = rt.Parts(parts, final=False)
        self.assertEqual([1, len(joined.calls) + 0, 0][0], state[0])
        self.assertGreater(state[1], len(joined.calls), 'the open part holds the calls after the first')
        self.assertEqual(0, state[2])

    def test_the_first_signature_of_a_part_is_whole_and_the_others_are_differences(self):
        self.drive(70)
        part = take_all(self.lib, self.engine)[0]
        flags = rt.Parts.signature_flags(part)
        self.assertEqual([0] + [1] * 42, flags)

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
        # TEST152 premise change: the controller keeps the passage source's
        # motion for one exact scene (passage_source_motion), one NG2Scene
        # and one NG2Motion appended before the trace member (731288 before).
        # TEST154 premise change: the passage wait keeps the latest grown
        # gold view (update_passage_wait), three uint64 and one NG2Scene
        # appended before the trace member (755176 before).
        # TEST155 premise change: goods are judged only on a still frame
        # (still_note155), the previous observed frame, its number and
        # start, and the unsettled MOVE (three uint64, one int and one
        # NG2Scene), then the step-then-bind path that waits for a still
        # frame and its full-framing bounds (one int and three uint64),
        # appended before the trace member (779064 before).
        # TEST158 premise change: the upper route keeps the independent bound
        # fixed at its admission for its one re-freeze (upper_refreeze158),
        # one uint64 appended before the trace member (802992 before).
        # TEST159 premise change: the six cells under the beat-skip text keep
        # the reading taken before the text's onset (skip_view159), two
        # uint8[6], two uint64 and one int appended before the trace member
        # (803000 before).
        # TEST162 premise change: the frame an observation is judging (one
        # pointer, cleared when the observation returns) and the passage
        # mouths pressed once on this level with that press's command ID
        # (one uint32 and one uint64), appended before the trace member
        # (803040 before).
        # TEST163 premise change: the late goods judgement that is being
        # retaken and its route's bridge (two ints), and the one accepted
        # cracked-wall report (NG2ControllerCrack, 56 bytes), and the accepted
        # capture the newest dropped still frame disagreed with (one int and
        # one uint64, review round 2), appended before the trace member
        # (803064 before).
        # TEST164 premise change: the cracked-wall reports of a run, one per
        # level left and so at most twelve (NG2ControllerCrack, 56 bytes
        # each, in place of the one of TEST163), their count and the mark
        # that the level is being left (two ints), before the trace member
        # (803144 before).
        # TEST166 premise change: a run may restart 48 times instead of 12
        # (user approved 2026-12-24), so 36 more cracked-wall reports (56
        # bytes each) and an event list of 128 instead of 64 (128 bytes
        # each): 2016 + 8192 (827640 before).
        # TEST172 premise change: whether the granted step with the row in
        # full view (and the one handed over) came from a direct opening (two
        # ints), and the reason and start of the first view's present hold
        # (one uint64 and one int), appended before the trace member (837848
        # before).
        # TEST176 premise change: the answers of ng2_motion are kept in one
        # place after the trace member, outside the image, so the ordinary
        # partial route's proof and the passage source's memory are gone from
        # it (837872 before).
        # TEST177 premise change: whether the first view's passages are sure
        # (an int in the former padding) and when the restart's pause was
        # first ready (one uint64), appended before the trace member (766040
        # before).
        self.assertEqual(766048, self.lib.ng2_replay_image_bytes(),
                         'parts live beside the trace rings, not in the controller image')

    def test_taken_parts_leave_the_controller(self):
        self.drive(200)
        self.assertEqual(4, self.lib.ng2_controller_trace_part_waiting(self.engine))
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
