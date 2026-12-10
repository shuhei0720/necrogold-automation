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
from tests import test_native_upper_snapshot118 as snapshot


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


class NativeUpperCadence141Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot.NativeUpperSnapshot118Tests.setUpClass()
        cls.lib = snapshot.NativeUpperSnapshot118Tests.lib
        cls.lib.ng2_controller_enable_continuous.argtypes = [C.c_void_p, C.c_int32, C.c_uint64]

    @classmethod
    def tearDownClass(cls):
        snapshot.NativeUpperSnapshot118Tests.tearDownClass()

    def setUp(self, campaign=True):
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
            self.assertEqual(1, self.lib.ng2_controller_enable_continuous(h.engine, 0, CAMPAIGN_ROOT))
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


if __name__ == '__main__':
    unittest.main()
