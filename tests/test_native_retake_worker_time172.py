"""TEST172 (TEST171 2a3285e3): the retake of a late full-view judgement has the worker's time.

On the device the player stood in the doorway with the whole shop in view.
The phone was slow for more than a second (heat state "serious"): a picture
took 90 to 145 ms from its capture to reach the controller (about 40 ms
otherwise), and the judgement about 50 ms more.  The first judgement was cut
at 150 ms from its capture.  It was taken again on the next picture of the
same still view, as TEST111 has it, but under the same 150 ms from that
picture's capture: the worker of the first retake began at 157 ms and was
refused, the second was cut at 150 ms again, the two retakes of the level
were used and the run ended late with every good in plain view.

Rule: 150 ms from the capture is the age at which a picture nobody has
compared may still be answered.  The picture of a retake has been compared:
it is the same still view as the one whose judgement ran out of time, and no
step follows its answer (a negative pauses and restarts, anything else is
held).  So the retake has the worker's time (100 ms from its start) and the
parent deadline, whatever the age of its picture when the worker starts.

The same holds for the other retake of a full view: the one after a judgement
that came in time and read "unknown" (TEST113).  It is the same kind of
re-reading (its picture has been compared, only a negative is adopted, no
step follows), bound by the same function.

A retake is answered only while every picture that arrived since is the same
still view; the review of TEST172 found the last retake of a level unwatched,
which the 150 ms had covered.

Unchanged: the first judgement's 150 ms, the worker's 100 ms, the parent, the
two retakes of a level, the still-view comparison before a retake, and the
retakes owned by a shop route (TEST163), after which a step can follow.

Generated views (TEST101's shop) on the product controller, not device frames.
"""
import ctypes as C
import unittest

from tests import test_native_classification111 as classification
from tests import test_native_goods113 as goods
from tests import test_native_offer_coverage104 as offer
from tests import test_native_single_offer108 as single

CAPTURE_BUDGET, WORKER_BUDGET = 150_000_000, 100_000_000


class NativeRetakeWorkerTime172Tests(unittest.TestCase):
    base = classification.NativeClassificationRetry111Tests  # borrowed, not run again from this module
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    setUp, frame, initial, timeout = base.setUp, base.frame, base.initial, base.timeout

    def begin(self, job):
        return self.lib.ng2_controller_cycle_worker_begin(self.h.engine, job.job_id, job.capture_id, job.prefix,
                                                          self.h.now)

    def retake(self, handed_over=145_000_000):
        """The first judgement runs out of time; the next picture of the same still view reaches the
        controller ``handed_over`` after its capture began and is bound as the retake."""
        state = self.initial()
        self.timeout(state)
        start = state.capture_start_ns + 117_360_833
        capture = self.frame(self.source, start, handed_over)
        job = self.q.cycle()
        self.assertEqual((state.job_id + 1, capture, 1, start), (job.job_id, job.capture_id, job.pending,
                                                              job.capture_start_ns))
        return state, job

    def negative(self):
        status, result = offer.normal_assess(self.ring, single.shop_pixels(), self.h.scene(2, 2, self.source, beat=True))
        self.assertEqual((0, 3), (status, result.outcome))
        return result

    def test_2a3285e3_the_retake_is_judged_though_its_picture_is_older_than_150ms(self):
        for begun_at, work in ((157_000_000, 60_000_000), (101_000_000, 95_000_000), (149_000_000, 100_000_000)):
            with self.subTest(worker_begins_ms=begun_at // 1_000_000, work_ms=work // 1_000_000):
                self.setUp()
                root, job = self.retake(min(begun_at - 12_000_000, 145_000_000))
                self.h.now = job.capture_start_ns + begun_at
                self.assertEqual(1, self.begin(job), 'the worker starts whatever the age of the compared picture')
                running = self.q.cycle()
                self.assertEqual(min(self.h.now + WORKER_BUDGET, root.continuation_deadline_ns), running.deadline_ns,
                                 'the worker\'s 100 ms, inside the parent')
                result = self.negative()
                result.started_ns = self.h.now
                self.h.now += work
                result.finished_ns = self.h.now
                self.assertGreater(self.h.now, job.capture_start_ns + CAPTURE_BUDGET)
                self.assertEqual(1, self.lib.ng2_controller_cycle_assess(
                    self.h.engine, job.job_id, job.capture_id, job.prefix, self.h.now, C.byref(result)))
                judged = self.q.cycle()
                self.assertEqual((3, 0, 4, 0, 0), (judged.outcome, judged.status, judged.state,
                                                   self.h.status().moves, self.h.status().terminal),
                                 'the negative is adopted: the hold pauses and restarts as after any negative')

    def test_the_first_judgement_keeps_150ms_from_its_capture(self):
        for age, admitted in ((150_000_000, 1), (150_000_001, 0)):
            with self.subTest(age=age):
                self.setUp()
                start = self.h.now + 20_000_000
                self.frame(self.source, start, age)
                state = self.q.cycle()
                self.assertEqual(start + CAPTURE_BUDGET, state.deadline_ns)
                self.assertEqual(admitted, self.begin(state))

    def test_the_retake_keeps_the_workers_100ms(self):
        root, job = self.retake()
        self.h.now = job.capture_start_ns + 157_000_000
        self.assertEqual(1, self.begin(job))
        running = self.q.cycle()
        result = self.negative()
        result.started_ns = self.h.now
        self.h.now = running.deadline_ns + 1
        result.finished_ns = self.h.now
        self.assertEqual(1, self.lib.ng2_controller_cycle_assess(
            self.h.engine, job.job_id, job.capture_id, job.prefix, self.h.now, C.byref(result)))
        late = self.q.cycle()
        self.assertEqual((3, 0, 2, 0), (late.state, late.pending, late.status, self.h.status().terminal),
                         'a result past the worker\'s time is no answer: the second retake waits')
        second = self.frame(self.source, job.capture_start_ns + 300_000_000, 60_000_000)
        again = self.q.cycle()
        self.assertEqual((job.job_id + 1, second, 1), (again.job_id, again.capture_id, again.pending))
        self.h.now = again.capture_start_ns + 160_000_000
        self.assertEqual(1, self.begin(again))
        self.timeout(self.q.cycle())
        self.assertEqual((7, 0, again.job_id), (self.q.cycle().state, self.q.cycle().pending, self.q.cycle().job_id),
                         'two retakes of a level, then the late end as before')
        self.assertEqual(9, self.h.status().reason)

    def second_retake(self):
        """Both retakes of the level are used: the first one's worker ran out of its time, too."""
        root, job = self.retake()
        self.h.now = job.capture_start_ns + 157_000_000
        self.assertEqual(1, self.begin(job))
        self.timeout(self.q.cycle())
        second = self.frame(self.source, job.capture_start_ns + 300_000_000, 60_000_000)
        again = self.q.cycle()
        self.assertEqual((job.job_id + 1, second, 1), (again.job_id, again.capture_id, again.pending))
        return again

    def test_a_retake_is_answered_only_while_every_newer_picture_is_the_same_still_view(self):
        """The worker of a retake may start long after its picture, so the picture's age no longer says
        that it is the present view.  What says so is every picture that arrived since: one that is not
        the same still view ends the retake unanswered -- for the last retake of the level as for the
        first (the review of TEST172 found the last one unwatched)."""
        changed = classification.deepcopy(self.source)
        changed.tiles[(1, 0)], changed.tiles[(3, 1)] = 'item', 'gold'
        for retake, bound in (('first', lambda: self.retake()[1]), ('second', self.second_retake)):
            for newer, view, expected in (('same', self.source, (4, 3, 0, 0)), ('changed', changed, (7, 0, 17, 0))):
                with self.subTest(retake=retake, newer=newer):
                    self.setUp()
                    job = bound()
                    self.h.now += 200_000_000
                    self.h.observe_actual(self.h.scene(2, 2, view, beat=True))
                    self.h.now += 800_000_000
                    self.assertEqual(1, self.begin(job))
                    result = self.negative()
                    result.started_ns = self.h.now
                    self.h.now += 60_000_000
                    result.finished_ns = self.h.now
                    self.assertEqual(1, self.lib.ng2_controller_cycle_assess(
                        self.h.engine, job.job_id, job.capture_id, job.prefix, self.h.now, C.byref(result)))
                    judged = self.q.cycle()
                    self.assertEqual(expected, (judged.state, judged.outcome if judged.state == 4 else 0,
                                                self.h.status().reason if judged.state == 7 else 0,
                                                self.h.status().moves),
                                     'a negative is the answer only of the view that is still there')

    def test_the_parent_still_ends_the_retake(self):
        root, job = self.retake()
        self.assertEqual(root.continuation_deadline_ns, job.continuation_deadline_ns, 'the parent is not extended')
        self.assertLessEqual(job.deadline_ns, root.continuation_deadline_ns)
        self.h.now = root.continuation_deadline_ns + 1
        self.assertEqual(0, self.begin(job), 'past the parent the worker does not start')

    def test_a_picture_that_is_not_the_same_still_view_is_not_retaken(self):
        state = self.initial()
        self.timeout(state)
        moved = classification.deepcopy(self.source)
        moved.tiles[(1, 0)] = 'item'
        self.h.now = state.capture_start_ns + 117_360_833 + 60_000_000
        self.h.observe_actual(self.h.scene(2, 2, moved, beat=True), start=state.capture_start_ns + 117_360_833,
                              end=state.capture_start_ns + 129_360_833)
        self.assertEqual((state.job_id, 0), (self.q.cycle().job_id, self.q.cycle().pending))


class NativeUnknownRetakeWorkerTime172Tests(unittest.TestCase):
    """The retake after an on-time unknown judgement (TEST113), on the product controller."""
    # TEST113's helpers, borrowed; its tests are not run again from this module, and neither is the
    # layered ``run`` its class carries for the copy without this rule.
    locals().update({name: value for owner in (goods.Goods113Base, goods.NativeGoodsDataRetry113Tests)
                     for name, value in vars(owner).items()
                     if (callable(value) or isinstance(value, classmethod))
                     and not name.startswith(('test', '__')) and name != 'run'})
    EARLIER_RULES_ONLY = False

    def retake(self, handed_over):
        root = self.initial_unknown()
        self.waiting()
        start = root.capture_start_ns + 125_000_000
        fresh = self.frame(self.source, start, handed_over)
        job = self.q.cycle()
        self.assertEqual((root.job_id + 1, fresh, 1, start), (job.job_id, job.capture_id, job.pending,
                                                             job.capture_start_ns))
        return root, job

    def begin(self, job):
        return self.lib.ng2_controller_cycle_worker_begin(self.h.engine, job.job_id, job.capture_id, job.prefix,
                                                          self.h.now)

    def test_the_retake_after_an_unknown_judgement_has_the_workers_time_too(self):
        root, job = self.retake(145_000_000)
        self.h.now = job.capture_start_ns + 157_000_000
        self.assertEqual(1, self.begin(job), 'the worker starts whatever the age of the compared picture')
        self.assertEqual(min(self.h.now + WORKER_BUDGET, root.continuation_deadline_ns), self.q.cycle().deadline_ns)
        value = self.producer(self.source)
        self.assertEqual((3, 2), (value.outcome, value.coverage))
        self.commit(value, 60_000_000)
        self.assertGreater(self.h.now, job.capture_start_ns + CAPTURE_BUDGET)
        self.assertEqual((3, 4), (self.q.cycle().outcome, self.q.cycle().state), 'the negative is adopted')
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))

    def test_it_is_answered_only_while_every_newer_picture_is_the_same_still_view(self):
        changed = classification.deepcopy(self.source)
        changed.tiles[(1, 0)], changed.tiles[(3, 1)] = 'item', 'gold'
        for newer, view, expected in (('same', self.source, (4, 3, 0)), ('changed', changed, (7, 0, 17))):
            with self.subTest(newer=newer):
                self.setUp()
                root, job = self.retake(60_000_000)
                self.h.now += 200_000_000
                self.h.observe_actual(self.h.scene(2, 2, view, beat=True))
                self.h.now += 800_000_000
                self.assertEqual(1, self.begin(job))
                self.commit(self.producer(self.source), 60_000_000)
                judged = self.q.cycle()
                self.assertEqual(expected, (judged.state, judged.outcome if judged.state == 4 else 0,
                                            self.h.status().reason if judged.state == 7 else 0))
                self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))


if __name__ == '__main__':
    unittest.main()
