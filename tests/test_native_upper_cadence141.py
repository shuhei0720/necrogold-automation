"""TEST141 upper V2 route at the phone's measured post-unit cadence.

Device run 8e4398ed (TEST141 lap 3, run 1) admitted the V2 side-door route
and moved H1, but its phone pipeline returned the MOVED frame 330.337ms after
the target and the next static frame 376.098ms after it.  That frame missed
the next physical beat's 150ms lead (370ms here), so the second step had to
take the beat after it.  The old allocation (base + one period) assumed
consecutive beats and held the route after H1 without seeing the goods.

Only procedural scenes and public Controller calls are used.  The original
PNG/report timing is recorded outside the repository.  Passing this file is
not iPhone acceptance.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_irregular110 as irregular
from tests import test_native_upper118 as upper
from tests import test_native_upper_observation125 as observation
from tests import test_native_upper_postunit_material125 as material
from tests import test_native_upper_projection124 as projection
from tests import test_native_upper_snapshot118 as snapshot
from tests.native_layers import without_still_frame


# Measured on run 8e4398ed (ns, relative to the H1 command).
BEGIN_AFTER_NOT_BEFORE = 1_603_000
ACK_AFTER_BEGIN = 277_784_000
MOVED_COMMIT_AFTER_TARGET = 330_337_000
STATIC_COMMIT_AFTER_TARGET = 376_098_000
FRAME_INTERVAL = 46_600_000
CAPTURE_START_BEFORE_COMMIT = 42_076_000
CAPTURE_END_BEFORE_COMMIT = 27_747_000
WORKER = 17_537_000
# Production runs are campaign runs; this root never binds before the
# controller's own 180 s session bound.
CAMPAIGN_ROOT = 2000*native.SECOND


@without_still_frame
class NativeUpperCadence141Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot.NativeUpperSnapshot118Tests.setUpClass()
        cls.lib = snapshot.NativeUpperSnapshot118Tests.lib
        cls.lib.ng2_controller_enable_continuous.argtypes = [C.c_void_p, C.c_int32, C.c_uint64]

    @classmethod
    def tearDownClass(cls):
        snapshot.NativeUpperSnapshot118Tests.tearDownClass()

    def setUp(self, campaign=True, root=CAMPAIGN_ROOT):
        # snapshot118's setup with the production campaign profile:
        # irregular + continuous campaign (which also enables restart_yield).
        # campaign=False keeps snapshot118's own restart_yield-only profile.
        self.u = upper.NativeUpper118Tests(methodName='runTest')
        self.u.lib = self.lib
        self.u.setUp()
        self.addCleanup(self.u.doCleanups)
        self.h = h = self.u.h
        self.assertEqual(1, self.lib.ng2_controller_enable_irregular(h.engine))
        if campaign:
            self.assertEqual(1, self.lib.ng2_controller_enable_continuous(h.engine, 0, root))
        else:
            self.assertEqual(1, self.lib.ng2_controller_enable_restart_yield(h.engine))
        companion = irregular.NativeIrregular110Tests(methodName='runTest')
        companion.lib, companion.h, companion.has_irregular = self.lib, h, True
        h.observe = lambda scene, **kwargs: companion.observe(scene, irregular.none(), **kwargs)
        h.observe_actual = h.observe
        h.observe_actual(h.scene(state=1))
        ready, resume = h.tick()
        self.assertEqual((1, 1), (ready, resume.kind))
        h.ack(resume)
        h.now += 210_000_000
        self.u.WORKER = WORKER
        self.q = self.u.q

    def phone_frame(self, scene):
        """Observe with the phone's capture/commit offsets, then tick."""
        h = self.h
        h.observe_actual(h.scene(2, 2, scene, beat=True),
                         start=h.now-CAPTURE_START_BEFORE_COMMIT,
                         end=h.now-CAPTURE_END_BEFORE_COMMIT)
        return h.tick()

    def phone_ack(self, command, source):
        h = self.h
        while h.now+FRAME_INTERVAL < command.not_before_ns:
            h.now += FRAME_INTERVAL
            ready, _ = self.phone_frame(source)
            self.assertFalse(ready)
        h.now = command.not_before_ns+BEGIN_AFTER_NOT_BEFORE
        self.assertEqual(1, self.lib.ng2_controller_begin(h.engine, command.id, h.now, 1, 0, 1))
        h.now += ACK_AFTER_BEGIN
        self.assertEqual(1, self.lib.ng2_controller_complete(h.engine, command.id, h.now, 1))
        h.prefix = command.id

    def phone_ticket(self, source, after_target):
        """Static frames start where the phone's first post-unit frame did."""
        h = self.h
        h.now = max(h.now+1, after_target+STATIC_COMMIT_AFTER_TARGET)
        for _ in range(60):
            ready, command = self.phone_frame(source)
            if ready:
                self.assertEqual(4, command.kind)
                return command
            self.assertFalse(h.status().terminal, 'the route stopped before its next safe step')
            self.assertEqual(0, self.q.cycle().completed_shops, 'the route was held before its next step')
            h.now += FRAME_INTERVAL
        self.fail('no next upper step at the phone cadence')

    def test_TEST141_phone_cadence_side_door_route_reaches_all_five_moves(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, base = self.u.pending(direction)
                allocated = self.q.cycle().continuation_deadline_ns
                period = self.h.status().beat_period_ns
                command = self.u.ticket(source)
                targets = []
                for index, wanted in enumerate((direction, direction, 4, 4, 4)):
                    if index:
                        command = self.phone_ticket(source, targets[-1])
                    self.assertEqual(wanted, command.direction)
                    targets.append(command.target_ns)
                    self.phone_ack(command, source)
                    latest = native.translated(source, wanted)
                    if index < 4:
                        latest.tiles[native.DIRS[(direction, 4, 4, 4)[index]]] = 'floor'
                    latest.protected = self.u.cross(
                        {p for p, kind in latest.tiles.items() if kind == 'item'})
                    self.h.now = command.target_ns+MOVED_COMMIT_AFTER_TARGET
                    self.phone_frame(latest)
                    event = self.h.events()[-1]
                    self.assertEqual((command.id, 2, 1, *native.DIRS[wanted]),
                                     (event.command.id, event.outcome, event.motion, event.dx, event.dy),
                                     'each phone-timed unit must still be an observed MOVED')
                    self.assertLessEqual(self.q.cycle().continuation_deadline_ns, allocated,
                                         'jobs may shorten but never renew the route parent')
                    source = latest
                    self.u.assess(source)
                for previous, current in zip(targets, targets[1:]):
                    self.assertGreater(current-previous, period+period//2,
                                       'this fixture reproduces the skipped post-unit beat')
                self.assertEqual((7, 6), (self.h.status().inputs, self.h.status().moves))
                self.assertLessEqual(self.h.now, allocated)
                self.h.now += FRAME_INTERVAL
                ready, command = self.phone_frame(source)
                self.assertFalse(ready and command.kind == 4, 'a sixth upper step has no authority')
                self.assertNotEqual(3, self.q.cycle().outcome, 'five moves alone are not absence')

    def test_TEST141_allocation_stays_frozen_and_bounded(self):
        """The larger route parent is allocated once and never renewed."""
        source, base = self.u.pending(1)
        allocated = self.q.cycle().continuation_deadline_ns
        period = self.h.status().beat_period_ns
        command = self.u.ticket(source)
        self.assertGreater(allocated, base.continuation_deadline_ns+period,
                           'the phone cadence needs more than the consecutive-beat period')
        self.assertLessEqual(allocated, command.target_ns+10*period,
                             'five two-beat steps plus the last visual/assessment beat at most')
        self.phone_ack(command, source)
        latest = native.translated(source, 1)
        latest.tiles[native.DIRS[1]] = 'floor'
        latest.protected = self.u.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
        self.h.now = command.target_ns+MOVED_COMMIT_AFTER_TARGET
        self.phone_frame(latest)
        self.u.assess(latest)
        self.assertLessEqual(self.q.cycle().continuation_deadline_ns, allocated)
        later = deepcopy(latest)
        self.phone_ticket(later, command.target_ns)
        self.assertLessEqual(self.q.cycle().continuation_deadline_ns, allocated,
                             'later jobs and models cannot renew the route allocation')

    def first_step_or_hold(self, campaign, beats, direction):
        """Observe unchanged static frames for `beats` periods without a tick,
        then tick: either the first horizontal step or the route's hold."""
        self.setUp(campaign=campaign)
        source, _base = self.u.pending(direction)
        admitted = self.h.now
        period = self.h.status().beat_period_ns
        while self.h.now+20_000_000 < admitted+beats*period:
            self.u.frame(source)
        for _ in range(3*period//20_000_000+4):
            self.u.frame(source)
            ready, command = self.h.tick()
            if ready:
                self.assertEqual(4, command.kind)
                return command.direction, (command.target_ns-admitted)//period
            if self.q.cycle().state == 7:
                return 'held', self.h.status().reason
            self.assertFalse(self.h.status().terminal)
        self.fail('neither the first step nor the route hold')

    def test_TEST141_first_step_keeps_the_consecutive_beat_budget(self):
        """The larger allocation is for H2..D3 only. H1 has exactly the old
        base+period authority, so a late H1 is held as before (review P1-1)."""
        for direction in (1, 2):
            for beats in (1, 2, 5):
                with self.subTest(direction=direction, beats=beats):
                    old = self.first_step_or_hold(False, beats, direction)
                    new = self.first_step_or_hold(True, beats, direction)
                    self.assertEqual(old, new, 'campaign H1 must match the old profile')
                    if beats == 1:
                        self.assertEqual((direction, 1), new)
                    else:
                        self.assertEqual(('held', 1), new, 'a late H1 gains no extra beats')

    def test_TEST141_campaign_root_still_clamps_the_route_allocation(self):
        source, base = self.u.pending(1)
        wide = self.q.cycle().continuation_deadline_ns
        period = self.h.status().beat_period_ns
        floor = base.continuation_deadline_ns+period
        self.assertGreater(wide, floor+2)
        root = (floor+wide)//2
        self.setUp(root=root)
        source, base = self.u.pending(1)
        self.assertEqual(floor, base.continuation_deadline_ns+period, 'same declared fixture')
        self.assertEqual(root, self.q.cycle().continuation_deadline_ns,
                         'the campaign root clamps the cadence allocation')
        command = self.u.ticket(source)
        self.assertEqual((4, 1), (command.kind, command.direction))
        self.assertLessEqual(command.target_ns, floor, 'H1 keeps its old budget under the clamp')

    def test_TEST141_each_job_still_bounds_the_next_step_inside_the_larger_parent(self):
        """reserve() keeps every upper MOVE inside the current job's own
        continuation, which may be shorter than the frozen route parent."""
        h = self.h
        source, _base = self.u.pending(1)
        parent = self.q.cycle().continuation_deadline_ns
        command = self.u.ticket(source)
        self.phone_ack(command, source)
        latest = native.translated(source, 1)
        latest.tiles[native.DIRS[1]] = 'floor'
        latest.protected = self.u.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
        h.now = command.target_ns+MOVED_COMMIT_AFTER_TARGET
        self.phone_frame(latest)
        self.u.assess(latest)
        job = self.q.cycle()
        self.assertLess(job.continuation_deadline_ns, parent)
        counts = h.status().inputs, h.status().moves
        # Phone frames keep the beat model fresh; no tick until the job ends.
        while h.now+FRAME_INTERVAL <= job.continuation_deadline_ns:
            h.now += FRAME_INTERVAL
            h.observe_actual(h.scene(2, 2, latest, beat=True),
                             start=h.now-CAPTURE_START_BEFORE_COMMIT,
                             end=h.now-CAPTURE_END_BEFORE_COMMIT)
        for _ in range(4):
            h.now += FRAME_INTERVAL
            ready, late = self.phone_frame(latest)
            self.assertFalse(ready and late.kind == 4, 'no step after the job continuation')
        self.assertLess(h.now, parent)
        self.assertEqual(counts, (h.status().inputs, h.status().moves))
        self.assertEqual(7, h.status().reason, 'the expired job ends the route as STALE')

    def test_TEST141_non_campaign_profile_keeps_the_consecutive_beat_parent(self):
        """Only the campaign profile changes; the older profile is untouched."""
        self.setUp(campaign=False)
        source, base = self.u.pending(1)
        allocated = self.q.cycle().continuation_deadline_ns
        period = self.h.status().beat_period_ns
        self.assertEqual(base.continuation_deadline_ns+period, allocated)
        self.setUp(campaign=True)
        source, base = self.u.pending(1)
        self.assertGreater(self.q.cycle().continuation_deadline_ns, allocated)


def campaign_setup(lib, setup):
    """Run an existing fixture setup with the production campaign profile.

    snapshot118.setup_case enables restart_yield before its first frame;
    enable_continuous enables that same restart_yield and the campaign root,
    so only the profile changes and the fixture keeps every other step.
    """
    lib.ng2_controller_enable_continuous.argtypes = [C.c_void_p, C.c_int32, C.c_uint64]
    original = lib.ng2_controller_enable_restart_yield
    lib.ng2_controller_enable_restart_yield = (
        lambda engine: lib.ng2_controller_enable_continuous(engine, 0, CAMPAIGN_ROOT))
    try:
        setup()
    finally:
        lib.ng2_controller_enable_restart_yield = original


class CampaignProjection(projection.NativeUpperProjection124Tests):
    """projection124's actual-H1 fixture under the campaign profile."""

    def setUp(self):
        campaign_setup(self.lib, super().setUp)

    def actual_H1_new_projection(self, direction=1, extra=True):
        # projection124's helper, with one change: in the campaign profile the
        # H1 job's own continuation (its capture/model clocks) is shorter than
        # the frozen route parent. It may shorten, never renew, that parent.
        d = native.DIRS[direction][0]
        source, _base = self.t.pending(direction)
        first = self.earned(); original_world = self.world()
        self.assertEqual((1, 1, 1, 2, 0, 0, 0, 5), first[:8])
        self.parent = self.t.q.cycle().continuation_deadline_ns
        command = self.t.ticket(source)
        self.assertEqual(direction, command.direction)
        self.t.ack(command, source)
        latest = native.translated(source, direction)
        latest.tiles[(d, 0)] = 'floor'
        if extra:
            latest.tiles[(d, 4)] = latest.tiles[(0, 4)] = 'item'
        latest.protected = self.t.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
        self.h.observe_actual(self.h.scene(2, 2, latest, beat=True))
        event = self.h.events()[-1]
        self.assertEqual((2, 1, d, 0), (event.outcome, event.motion, event.dx, event.dy))
        self.assertEqual((3, 2, 1), (self.h.status().inputs, self.h.status().moves,
                                     self.h.status().door_changes))
        self.assertEqual((1, 1, 0, 5), self.earned()[4:8])
        self.assertEqual(original_world, self.world())
        state = self.t.q.cycle()
        self.assertEqual((1, 1, command.id), (state.pending, state.partial, state.prefix))
        self.assertEqual(event.observed_capture_id, state.capture_id)
        self.assertLess(state.continuation_deadline_ns, self.parent,
                        'the campaign H1 job is bounded by its own clocks below the route parent')
        return latest, original_world, command


@without_still_frame
class NativeUpperCampaignObservation141Tests(observation.NativeUpperObservation125Tests):
    """TEST125 weak-probe observation with a job shorter than the route parent."""

    def setUp(self):
        self.p = CampaignProjection(methodName='runTest')
        self.p.lib = self.lib
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.t, self.h = self.p.t, self.p.h

    def test_TEST141_campaign_rebound_weak_probe_keeps_observation(self):
        observation.NativeUpperObservation125Tests.\
            test_earned_H1_rebound_weak_probe_can_keep_observation_without_NEG_or_MOVE(self)
        self.assertLess(self.t.q.cycle().continuation_deadline_ns, self.p.parent)

    def test_TEST141_campaign_malformed_or_positive_probe_still_never_grants_observation(self):
        observation.NativeUpperObservation125Tests.\
            test_malformed_or_positive_probe_never_grants_observation(self)

    def test_TEST141_campaign_late_assessment_never_grants_observation(self):
        source, world, state = self.rebound_after_actual_H1()
        self.assertLess(state.continuation_deadline_ns, self.p.parent)
        value = self.packet(source)
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(self.h.engine,
            state.job_id, state.capture_id, state.prefix, self.h.now))
        value.started_ns = self.h.now+1
        value.finished_ns = self.h.now+self.t.WORKER
        # After the job's own continuation, yet inside the larger route parent.
        self.h.now = state.continuation_deadline_ns+1
        self.lib.ng2_controller_cycle_assess(self.h.engine,
            state.job_id, state.capture_id, state.prefix, self.h.now, C.byref(value))
        self.assertNotEqual(3, self.t.q.cycle().state,
                            'a late job result cannot use the larger route parent')
        self.assert_no_move()
        self.assertEqual(world, self.p.world())


@without_still_frame
class NativeUpperCampaignMaterial141Tests(material.NativeUpperPostunitMaterial125Tests):
    """TEST125 remote palette keep-job rule with a job shorter than the route parent."""

    def setUp(self):
        self.p = CampaignProjection(methodName='runTest')
        self.p.lib = self.lib
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.t, self.h = self.p.t, self.p.h

    def test_TEST141_campaign_known_far_palette_keeps_the_H1_job(self):
        material.NativeUpperPostunitMaterial125Tests.\
            test_actual_H1_known_far_palette_keeps_job_and_earns_independent_current(self)
        self.assertLess(self.t.q.cycle().continuation_deadline_ns, self.p.parent)


def _only_test141_cases():
    """Only the TEST141 campaign cases run here. The inherited TEST124/125
    cases run under their own profile in their own modules, and the
    projection fixture subclass is a helper, not a test case."""
    for base, case in ((projection.NativeUpperProjection124Tests, CampaignProjection),
                       (observation.NativeUpperObservation125Tests, NativeUpperCampaignObservation141Tests),
                       (material.NativeUpperPostunitMaterial125Tests, NativeUpperCampaignMaterial141Tests)):
        for name in [n for n in dir(base) if n.startswith('test_')]:
            setattr(case, name, None)


_only_test141_cases()


if __name__ == '__main__':
    unittest.main()
