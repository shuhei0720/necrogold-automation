"""TEST163 (FR-163-LATE-RETAKE): a late judgement under a shop route is taken again.

TEST162 lap 7 (05f98c7a, call 2054): after the last step of the upper route
the goods judgement of capture 167 returned 150.66 ms after the capture began,
0.66 ms past the 150 ms budget, with no positive hint.  The retake of a late
judgement (FR-111, cycle_retry_wait) leaves out a hold owned by a shop route,
so the run ended with LATE while about 2.2 s of the route's parent remained.

General rule: a judgement that only ran out of time is no answer about the
picture.  Under a shop route's judgement stage (upper, lower, entry) or the
framing data stage, it is taken again on the next frame of the same still
view through the owner's own bind.  The route keeps its state; only the job
is new.  The budgets (150 ms from the capture, 100 ms for the worker), the
parent deadline and the two retakes of a level are unchanged, a positive hint
is kept as a candidate as before, and a picture that changed ends as before.
"""
import ctypes as C
from copy import deepcopy
import types
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_full_data110 as full_data
from tests import test_native_still_frame155 as still155
from tests import test_native_upper_cadence141 as cadence
from tests import test_native_upper_projection124 as projection
from tests import test_native_upper_wait_time158 as wait158


class UpperLateRetake163Tests(wait158.UpperPhoneTime158Tests):
    """The upper route's final view (stage 5) at the phone cadence."""

    def final_view(self):
        source, _targets = self.walk(1)
        job = self.q.cycle()
        self.assertEqual((1, 6, 5), (job.pending, self.h.status().inputs, self.h.status().moves))
        return source, job

    def late(self, job, mutate=None, past=660_000, begin=True):
        """The worker's result arrives ``past`` ns after the capture budget."""
        h = self.h
        if begin:
            self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id,
                job.capture_id, job.prefix, h.now))
        value = cycle.Result(abi=1, size=C.sizeof(cycle.Result), outcome=0, coverage=1,
                             selected_row=-1, selected_partial=-1, started_ns=h.now,
                             finished_ns=job.deadline_ns+past-1)
        if mutate:
            mutate(value)
        h.now = job.deadline_ns+past
        return self.lib.ng2_controller_cycle_assess(h.engine, job.job_id, job.capture_id,
            job.prefix, h.now, C.byref(value))

    def next_frame(self, scene):
        self.h.now += cadence.FRAME_INTERVAL
        return self.phone_frame(scene)

    def test_TEST163_a_late_judgement_is_taken_again_on_the_next_still_frame(self):
        source, job = self.final_view()
        parent = job.continuation_deadline_ns
        self.late(job)
        waiting = self.q.cycle()
        self.assertEqual((1, 0, 0), (self.h.status().reason, self.h.status().terminal, waiting.pending),
            'a judgement that only ran out of time does not end the run')
        self.assertEqual(0, waiting.candidate_latched)
        self.next_frame(source)
        retaken = self.q.cycle()
        self.assertEqual((1, job.job_id+1), (retaken.pending, retaken.job_id))
        self.assertGreater(retaken.capture_id, job.capture_id)
        self.assertLessEqual(retaken.deadline_ns, retaken.capture_start_ns+150_000_000,
            'the retake has the same capture budget')
        self.assertLessEqual(retaken.continuation_deadline_ns, parent, 'the parent is not extended')
        self.assertEqual((6, 5), (self.h.status().inputs, self.h.status().moves), 'no input is added')
        self.complete(source)
        self.assertEqual((3, 0, 1), (self.q.cycle().outcome, self.q.cycle().status,
                                     self.q.cycle().completed_shops),
            'the retaken judgement is adopted as the route\'s own')

    def test_TEST163_a_positive_hint_is_kept_as_a_candidate_as_before(self):
        source, job = self.final_view()

        def hint(value):
            value.partial_count = 1
            value.partial[0].icon_score = value.partial[0].icon_upper_bound = .9
        self.late(job, hint)
        self.assertEqual((1, 1), (self.h.status().reason, self.q.cycle().candidate_latched))
        self.next_frame(source)
        self.assertEqual((0, job.job_id), (self.q.cycle().pending, self.q.cycle().job_id),
            'a possible target is never judged again')

    def test_TEST163_a_changed_picture_ends_as_before(self):
        for name in ('moved', 'item', 'player cell', 'protection'):
            with self.subTest(change=name):
                self.setUp()
                source, job = self.final_view()
                self.late(job)
                changed = deepcopy(source)
                if name == 'moved':
                    changed = native.translated(source, 4)
                elif name == 'item':
                    point = sorted(p for p, kind in source.tiles.items() if kind == 'item')[0]
                    changed.tiles[point] = 'floor'
                    changed.protected = self.cross({p for p, kind in changed.tiles.items() if kind == 'item'})
                elif name == 'player cell':
                    changed.tiles[(0, 0)] = 'stone'
                else:
                    point = sorted(p for p in source.protected)[0]
                    changed.protected = set(source.protected) - {point}
                self.next_frame(changed)
                self.assertEqual((9, job.job_id), (self.h.status().reason, self.q.cycle().job_id))

    def test_TEST163_an_unreadable_frame_waits_and_the_parent_still_ends_the_wait(self):
        source, job = self.final_view()
        self.late(job)
        self.h.now += cadence.FRAME_INTERVAL
        self.h.observe_actual(self.h.scene(state=0), start=self.h.now-cadence.CAPTURE_START_BEFORE_COMMIT,
                              end=self.h.now-cadence.CAPTURE_END_BEFORE_COMMIT)
        self.assertEqual((1, 0), (self.h.status().reason, self.q.cycle().pending))
        self.h.now = job.continuation_deadline_ns+1
        self.h.tick()
        self.assertEqual(9, self.h.status().reason, 'the route\'s parent is not extended')

    def test_TEST163_a_level_has_two_retakes(self):
        source, job = self.final_view()
        for expected in (1, 1, 9):
            self.late(job)
            self.assertEqual(expected, self.h.status().reason)
            if expected == 9:
                break
            self.next_frame(source)
            previous, job = job, self.q.cycle()
            self.assertEqual((1, previous.job_id+1), (job.pending, job.job_id))

    def test_TEST163_a_tick_past_the_budget_waits_for_the_running_worker(self):
        source, job = self.final_view()
        h = self.h
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id,
            job.capture_id, job.prefix, h.now))
        h.now = job.deadline_ns+100_000
        h.tick()
        self.assertEqual((1, 1), (h.status().reason, self.q.cycle().pending),
            'the worker still owns its source: nothing is retaken before it returns')
        self.late(job, past=660_000, begin=False)
        self.assertEqual((1, 0), (h.status().reason, self.q.cycle().pending))
        self.next_frame(source)
        self.assertEqual((1, job.job_id+1), (self.q.cycle().pending, self.q.cycle().job_id))

    def test_TEST163_a_worker_that_starts_past_the_budget_is_taken_again(self):
        source, job = self.final_view()
        h = self.h
        h.now = job.deadline_ns+1
        self.assertEqual(0, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id,
            job.capture_id, job.prefix, h.now))
        self.assertEqual((1, 0), (h.status().reason, self.q.cycle().pending))
        self.next_frame(source)
        self.assertEqual((1, job.job_id+1), (self.q.cycle().pending, self.q.cycle().job_id))


class UpperProductLateRetake163Tests(still155.reuse(cadence.NativeUpperCadence141Tests)):
    """Review of TEST163 (coverage, P0-1): the upper owner on the product core.

    UpperLateRetake163Tests above borrows the TEST158 phone harness, whose
    route binds the goods on each step's own frame (without_still_frame).  The
    product, and lap 7, bind them on the still frame after the step.  Here the
    whole route is walked that way (the walk of
    tests.test_native_still_frame155.UpperCadenceStillFrame155Tests) and the
    judgement after the last step is late.
    """
    late = UpperLateRetake163Tests.__dict__['late']

    def final_view(self, direction=1):
        h = self.h
        single = still155.still_after_ack(h, self.u)
        source, _base = self.u.pending(direction)
        h.observe_actual = single
        command = self.u.ticket(source)
        for index, wanted in enumerate((direction, direction, 4, 4, 4)):
            if index:
                command = self.phone_ticket(source, target)
            self.assertEqual(wanted, command.direction)
            target = command.target_ns
            self.phone_ack(command, source)
            latest = native.translated(source, wanted)
            if index < 4:
                latest.tiles[native.DIRS[(direction, 4, 4, 4)[index]]] = 'floor'
            latest.protected = self.u.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
            h.now = command.target_ns + cadence.MOVED_COMMIT_AFTER_TARGET
            before = self.q.cycle()
            self.phone_frame(latest)
            self.assertEqual(before.job_id, self.q.cycle().job_id, 'the step\'s own frame is not the source')
            h.now += cadence.FRAME_INTERVAL
            self.phone_frame(latest)
            source = latest
            if index < 4:
                self.u.assess(source)
        job = self.q.cycle()
        self.assertEqual((1, h.number, 7, 6), (job.pending, job.capture_id, h.status().inputs, h.status().moves))
        return source, job

    def next_frame(self, scene):
        self.h.now += cadence.FRAME_INTERVAL
        return self.phone_frame(scene)

    def test_TEST163_the_judgement_after_the_last_step_is_taken_again_on_the_next_still_frame(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, job = self.final_view(direction)
                parent = job.continuation_deadline_ns
                self.late(job)
                waiting = self.q.cycle()
                self.assertEqual((1, 0, 0, 0), (self.h.status().reason, self.h.status().terminal, waiting.pending,
                                                waiting.candidate_latched))
                self.next_frame(source)
                retaken = self.q.cycle()
                self.assertEqual((1, job.job_id+1, self.h.number), (retaken.pending, retaken.job_id, retaken.capture_id))
                self.assertLessEqual(retaken.deadline_ns, retaken.capture_start_ns+150_000_000)
                self.assertLessEqual(retaken.continuation_deadline_ns, parent, 'the parent is not extended')
                self.assertEqual((7, 6, 0), (self.h.status().inputs, self.h.status().moves, self.h.status().terminal),
                                 'no input is added')
                self.u.assess(source)
                self.assertEqual((0, 1), (self.q.cycle().status, self.q.cycle().completed_shops),
                                 'the retaken judgement is adopted as the route\'s own')

    def test_TEST163_two_retakes_and_then_the_late_end(self):
        source, job = self.final_view()
        for expected in (1, 1, 9):
            self.late(job)
            self.assertEqual(expected, self.h.status().reason)
            if expected == 9:
                break
            self.next_frame(source)
            previous, job = job, self.q.cycle()
            self.assertEqual((1, previous.job_id+1), (job.pending, job.job_id))

    def test_TEST163_a_changed_picture_and_a_possible_target_end_as_before(self):
        for name in ('moved', 'item', 'player cell'):
            with self.subTest(change=name):
                self.setUp()
                source, job = self.final_view()
                self.late(job)
                changed = deepcopy(source)
                if name == 'moved':
                    changed = native.translated(source, 4)
                elif name == 'item':
                    point = sorted(p for p, kind in source.tiles.items() if kind == 'item')[0]
                    changed.tiles[point] = 'floor'
                    changed.protected = self.u.cross({p for p, kind in changed.tiles.items() if kind == 'item'})
                else:
                    changed.tiles[(0, 0)] = 'stone'
                self.next_frame(changed)
                self.assertEqual((9, job.job_id), (self.h.status().reason, self.q.cycle().job_id))
        with self.subTest(change='a possible target in the late result'):
            self.setUp()
            source, job = self.final_view()

            def hint(value):
                value.partial_count = 1
                value.partial[0].icon_score = value.partial[0].icon_upper_bound = .9
            self.late(job, hint)
            self.assertEqual(1, self.q.cycle().candidate_latched)
            self.next_frame(source)
            self.assertEqual((0, job.job_id), (self.q.cycle().pending, self.q.cycle().job_id))


    # Review of TEST163 (coverage, P1-1 to P1-5): the conditions of the wait and of "the same still view".

    def frame(self, scene, start=None):
        """One phone frame of a ready-made Scene (no tick)."""
        h = self.h
        start = h.now-cadence.CAPTURE_START_BEFORE_COMMIT if start is None else start
        return h.observe_actual(scene, start=start, end=max(start+1, h.now-cadence.CAPTURE_END_BEFORE_COMMIT))

    def test_TEST163_a_frame_while_the_overdue_worker_still_runs_does_not_end_the_run(self):
        source, job = self.final_view()
        h = self.h
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id, job.capture_id,
                                                                    job.prefix, h.now))
        h.now = job.deadline_ns+100_000
        h.tick()
        self.assertEqual((1, 1), (h.status().reason, self.q.cycle().pending))
        self.next_frame(source)
        self.assertEqual((1, 1, job.job_id, 0), (h.status().reason, self.q.cycle().pending, self.q.cycle().job_id,
                                                 h.status().terminal), 'the worker keeps its source')
        self.late(job, past=60_000_000, begin=False)
        self.assertEqual((1, 0), (h.status().reason, self.q.cycle().pending))
        self.next_frame(source)
        self.assertEqual((1, job.job_id+1), (self.q.cycle().pending, self.q.cycle().job_id))

    def test_TEST163_only_the_same_still_view_is_taken_again(self):
        def moved_picture(source, _scene):
            shifted = deepcopy(source)
            shifted.signature = native.translated(source, 4).signature
            return self.h.scene(2, 2, shifted, beat=True)

        def other_goods(source, scene):
            scene.goods = 2 if scene.goods == 1 else 1
            return scene

        def other_gold(source, scene):
            scene.gold_state = 1 if scene.gold_state == 2 else 2
            return scene

        def pause_screen(source, _scene):
            return self.h.scene(state=1)

        def same_cells_not_the_floor(source, scene):
            scene.state = 1
            return scene

        def protected_player(source, scene):
            scene.protected_cells[5*23+11] = 1  # the player's cell (0,0), nothing else changed
            return scene

        for name, change in (('only the picture moved', moved_picture), ('the goods state', other_goods),
                             ('the gold state', other_gold), ('the pause screen', pause_screen),
                             ('the same cells on another screen', same_cells_not_the_floor),
                             ('the player cell is covered', protected_player)):
            with self.subTest(change=name):
                self.setUp()
                source, job = self.final_view()
                self.late(job)
                self.assertEqual((1, 0), (self.h.status().reason, self.q.cycle().pending))
                self.h.now += cadence.FRAME_INTERVAL
                self.frame(change(source, self.h.scene(2, 2, source, beat=True)))
                self.assertEqual((9, job.job_id), (self.h.status().reason, self.q.cycle().job_id))

    def test_TEST163_a_stale_frame_waits_and_a_frame_past_the_parent_ends(self):
        source, job = self.final_view()
        h = self.h
        self.late(job)
        h.now += cadence.FRAME_INTERVAL
        self.frame(h.scene(2, 2, source, beat=True), start=h.now-150_000_001)
        self.assertEqual((1, 0, job.job_id), (h.status().reason, self.q.cycle().pending, self.q.cycle().job_id),
                         'a frame older than the capture budget is not bound and does not end the run')
        self.next_frame(source)
        retaken = self.q.cycle()
        self.assertEqual((1, job.job_id+1), (retaken.pending, retaken.job_id))
        self.late(retaken)
        self.assertEqual((1, 0), (h.status().reason, self.q.cycle().pending))
        h.now = job.continuation_deadline_ns+1
        self.frame(h.scene(2, 2, source, beat=True))
        self.assertEqual(9, h.status().reason, 'a frame past the route\'s parent ends the wait')

    def test_TEST163_a_late_result_after_the_parent_ends_at_once(self):
        source, job = self.final_view()
        self.late(job, past=job.continuation_deadline_ns-job.deadline_ns+1)
        self.assertEqual((9, job.job_id, 0), (self.h.status().reason, self.q.cycle().job_id, self.q.cycle().pending))


class ArmedProjectionLate163Tests(type('Projection124', (projection.NativeUpperProjection124Tests,),
        {name: None for name in dir(projection.NativeUpperProjection124Tests) if name.startswith('test')})):
    """Review of TEST163 (safety, F4): the first-step judgement that proves TEST124's projection is not retaken.

    That judgement's job, capture and time are the projection's proof identity
    (upper_projection_arm124).  A retake binds another job, the next on-time
    undecided result then failed the proof, and the route ended held with a
    counted shop: a stop for a candidate that was never seen.  While the
    projection is armed a late judgement ends with LATE, as before TEST163.
    The fixture is TEST124's own (a goods bind on the step's frame, its layer).
    """

    def test_TEST163_a_late_judgement_of_the_armed_projection_ends_as_before(self):
        latest, _unit, _command = self.actual_H1_new_projection()
        h, job = self.h, self.t.q.cycle()
        self.assertEqual(1, job.pending)
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id, job.capture_id,
                                                                    job.prefix, h.now))
        value = cycle.Result(abi=1, size=C.sizeof(cycle.Result), outcome=0, coverage=1, selected_row=-1,
                             selected_partial=-1, started_ns=h.now, finished_ns=job.deadline_ns+1)
        h.now = job.deadline_ns+2
        self.lib.ng2_controller_cycle_assess(h.engine, job.job_id, job.capture_id, job.prefix, h.now, C.byref(value))
        self.assertEqual((9, 0, job.job_id), (h.status().reason, self.t.q.cycle().pending, self.t.q.cycle().job_id))
        self.assertEqual(0, self.t.q.cycle().completed_shops)
        h.now += 40_000_000
        h.observe_actual(h.scene(2, 2, latest, beat=True))
        self.assertEqual((9, job.job_id, 0), (h.status().reason, self.t.q.cycle().job_id,
                                              self.t.q.cycle().completed_shops), 'nothing is bound again')


class OtherOwnersLateRetake163Tests(unittest.TestCase):
    """The same rule under the other owners of a judgement after a step.

    The set-ups are the product-core ones of tests.test_native_still_frame155:
    the entry episode's UP step, the lower observation's local DOWN and the
    framing step, each with its goods bound on the still frame after the step.
    """

    def late(self, job, past=660_000):
        h = self.h
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id,
            job.capture_id, job.prefix, h.now))
        value = cycle.Result(abi=1, size=C.sizeof(cycle.Result), outcome=0, coverage=1,
                             selected_row=-1, selected_partial=-1, started_ns=h.now,
                             finished_ns=job.deadline_ns+past-1)
        h.now = job.deadline_ns+past
        return self.lib.ng2_controller_cycle_assess(h.engine, job.job_id, job.capture_id,
            job.prefix, h.now, C.byref(value))

    def retaken(self, case, job, latest):
        """A late judgement of ``job`` is taken again on the next still frame of ``latest``."""
        h, q = self.h, self.q
        before = h.status()
        parent = job.continuation_deadline_ns
        self.late(job)
        waiting = q.cycle()
        self.assertEqual((0, 0, 0, job.job_id), (h.status().terminal, waiting.pending, waiting.candidate_latched,
                                                waiting.job_id), 'a judgement that only ran out of time does not end the run')
        self.assertNotEqual(9, h.status().reason)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        again = q.cycle()
        self.assertEqual((1, job.job_id+1, h.number, job.prefix),
                         (again.pending, again.job_id, again.capture_id, again.prefix))
        self.assertLessEqual(again.deadline_ns, again.capture_start_ns+150_000_000)
        self.assertLessEqual(again.continuation_deadline_ns, parent, 'the parent is not extended')
        self.assertEqual((before.inputs, before.moves, 0), (h.status().inputs, h.status().moves, h.status().terminal),
                         'no input is added')
        # The second retake is the last of the level: a third late judgement ends as before.
        self.late(again)
        self.assertNotEqual(9, h.status().reason)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        last = q.cycle()
        self.assertEqual((1, again.job_id+1), (last.pending, last.job_id))
        self.late(last)
        self.assertEqual((9, case), (h.status().reason, case))
        return again


class EntryLateRetake163Tests(OtherOwnersLateRetake163Tests):
    S = still155.EntryStillFrame155Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp = S.setUp
    fresh, origin, ticket, waiting, bounded = S.fresh, S.origin, S.ticket, S.waiting, S.bounded

    def test_TEST163_the_entry_step_judgement_is_taken_again(self):
        h, q = self.h, self.q
        single = still155.still_results(h)
        terrain = self.origin()
        command = self.ticket(terrain)
        h.observed_result = single
        h.ack(command)
        latest = native.translated(terrain, 3)
        latest.goods = 'partial'
        h.observed_result(command, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((1, h.number, command.id), (job.pending, job.capture_id, job.prefix))
        self.retaken('entry', job, latest)


class LowerLateRetake163Tests(OtherOwnersLateRetake163Tests):
    S = still155.LowerStillFrame155Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp = S.setUp
    exact_mask, lower_source, assess_partial, move = S.exact_mask, S.lower_source, S.assess_partial, S.move

    def test_TEST163_the_lower_step_judgement_is_taken_again(self):
        h, q, f = self.h, self.q, self.f
        single = still155.still_results(h)
        source, _opening = self.lower_source()
        self.assertEqual(1, f.p.observe(source))
        at_gate = f.actual_move(source, h.next_move(source))
        self.assess_partial(at_gate)
        self.assertEqual(1, f.p.observe(at_gate))
        interior = f.actual_move(at_gate, h.next_move(at_gate))
        self.assess_partial(interior)
        self.assertEqual(1, f.p.observe(interior))
        lower_view = self.move(interior, h.next_move(interior))
        self.assess_partial(lower_view)
        self.assertEqual(1, f.p.observe(lower_view))
        further = h.next_move(lower_view)
        h.observed_result = single
        latest = native.translated(lower_view, further.direction)
        latest.protected = self.exact_mask({p for p, k in latest.tiles.items() if k == 'item'})
        latest.goods = 'visible'
        h.ack(further)
        h.observed_result(further, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((1, h.number, further.id), (job.pending, job.capture_id, job.prefix))
        self.retaken('lower', job, latest)


class FramingLateRetake163Tests(OtherOwnersLateRetake163Tests):
    S = still155.FullFramingStillFrame155Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp = S.setUp
    full_source, result = staticmethod(S.full_source), staticmethod(S.result)
    admitted, ticket, pending = S.admitted, S.ticket, S.pending

    def test_TEST163_the_judgement_after_the_framing_step_is_taken_again(self):
        source, _old, _state, moves, command = self.ticket()
        h, q = self.h, self.q
        h.ack(command)
        latest = native.translated(source, command.direction)
        latest.goods = 'visible'
        h.observed_result(command, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((1, h.number, moves+1), (job.pending, job.capture_id, h.status().moves))
        self.retaken('framing', job, latest)

    def test_TEST163_with_the_holding_pause_reserved_a_late_judgement_ends_as_before(self):
        # Review of TEST163 (safety, F3): goods in full view reserve the
        # holding PAUSE on the first tick after the bind.  A retake with that
        # PAUSE in flight would need another design, so the rule leaves this
        # case out: it ends with LATE as before TEST163 (recorded as remaining;
        # the one received late judgement was the upper route's).
        source, _old, _state, moves, command = self.ticket()
        h, q = self.h, self.q
        h.ack(command)
        latest = native.translated(source, command.direction)
        latest.goods = 'visible'
        h.observed_result(command, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        ready, pause = h.tick()
        self.assertEqual((1, 2), (ready, pause.kind), 'the holding PAUSE is reserved')
        self.late(job)
        self.assertEqual((9, job.job_id), (h.status().reason, q.cycle().job_id))


class DataStageLateRetake163Tests(OtherOwnersLateRetake163Tests):
    """The framing data stage (TEST110): a remote change starts a data-only job.

    The set-up of tests.test_native_full_data110 on the product core, with the
    framing set-up's still frame (tests.test_native_still_frame155).
    """
    D = still155.reuse(full_data.NativeFullData110Tests)
    setUpClass = classmethod(D.setUpClass.__func__)
    tearDownClass = classmethod(D.tearDownClass.__func__)
    admitted, observe, begin = D.admitted, D.observe, D.begin
    changed = staticmethod(D.changed)

    def setUp(self):
        self.D.setUp(self)
        self.f.pending = types.MethodType(still155.FullFramingStillFrame155Tests.pending, self.f)

    def test_TEST163_a_late_data_stage_judgement_is_taken_again(self):
        source, _opening, original, moves = self.admitted()
        latest = self.changed(source)
        self.observe(latest)
        job = self.q.cycle()
        self.assertEqual((1, original.job_id+1, self.h.number), (job.pending, job.job_id, job.capture_id),
                         'the remote change started a data-only job')
        again = self.retaken('data stage', job, latest)
        self.assertLessEqual(again.continuation_deadline_ns, original.continuation_deadline_ns)
        self.assertEqual(moves, self.h.status().moves)

    def test_TEST163_a_data_stage_that_a_frame_has_invalidated_is_not_retaken(self):
        # Review of TEST163 (safety, F5): a frame outside the data relation
        # marks the stage (the bound worker may still return a target first).
        # The retake's bind cleared that mark, so the invalidation was lost.
        source, _opening, original, _moves = self.admitted()
        latest = self.changed(source)
        self.observe(latest)
        job = self.q.cycle()
        self.assertEqual((1, original.job_id+1), (job.pending, job.job_id))
        self.observe(native.translated(latest, 1))
        self.assertEqual((1, job.job_id), (self.q.cycle().pending, self.q.cycle().job_id),
                         'the worker keeps its source; the stage is only marked')
        self.late(job)
        self.assertEqual((9, job.job_id), (self.h.status().reason, self.q.cycle().job_id))
        self.h.now += 40_000_000
        self.observe(latest)
        self.assertEqual((9, job.job_id), (self.h.status().reason, self.q.cycle().job_id))


del OtherOwnersLateRetake163Tests


if __name__ == '__main__':
    unittest.main()
