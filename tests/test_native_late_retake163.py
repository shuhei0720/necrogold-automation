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
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_upper_cadence141 as cadence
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


if __name__ == '__main__':
    unittest.main()
