"""TEST158 upper side-door route: the wait after its one retake, and its time.

Device run b1253eaf (TEST157, run 11) opened the side door level with the
shopkeeper; the goods were partial (signs visible, item row dark), so the
four-step V1 route (two sideways, two down) was admitted.

1. FR-157-UPPER-WAIT-STILL-VIEW. The first far change spent the route's
   single retake, and the retake's own anchor (capture 191) had far
   misreadings at (5,2) and (8,2). Every later frame differed from it only at
   far cells, so the route waited 1.95 s for an exact match before its first
   step. The still-view rule (FR-149-STILL-VIEW) now also decides this wait:
   a frame whose only differences are far terrain readings is the same view.
   Near, protected and structure changes still wait and never gain a step.
2. FR-157-UPPER-TIME. On the phone every step after the first returns its
   MOVED frame, data job and still frame after the next beat's lead, so each
   step takes two beats (TEST141, measured on run 8e4398ed). V1 kept its
   admission-time parent sized for consecutive beats and was held after H1.
   In the campaign profile both variants now re-freeze their parent once, when
   the first step is sent, to that step's target plus two beats per step,
   inside the bounds fixed at admission. The first step's own budget is
   unchanged, and so is every budget already frozen: H1's own data job keeps
   the sync bound taken when H1 was reserved, so H2 is still reserved inside
   it (as FR-141 pins for V2). V2 keeps its FR-141 allocation unless H1 was
   sent later than that allocation's first target.

Procedural Scenes and public Controller calls only. The device trace replay
is recorded outside the repository. Passing this file is not iPhone
acceptance.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_irregular110 as irregular
from tests import test_native_upper_entry112 as entry
from tests import test_native_upper_cadence141 as cadence
from tests.test_native_stop099 import stop_detail
from tests.native_layers import without_still_frame


def near(point, direction):
    """The 3x3 of the player and of the next step's destination."""
    dx, dy = native.DIRS[direction]
    return any(abs(point[0]-cx) <= 1 and abs(point[1]-cy) <= 1 for cx, cy in ((0, 0), (dx, dy)))


def far_cells(source, direction, count=2):
    """Unprotected far cells that only read as terrain (existing first)."""
    cells = [(x, y) for y in range(-5, 5) for x in range(-11, 12)
             if not near((x, y), direction) and (x, y) not in source.protected
             and source.tiles.get((x, y)) in (None, 'floor', 'dirt', 'stone')
             and not any((x+a, y+b) in source.protected or source.tiles.get((x+a, y+b)) in
                         ('item', 'door', 'gold') for a in (-1, 0, 1) for b in (-1, 0, 1))]
    known = [p for p in cells if p in source.tiles]
    unknown = [p for p in cells if p not in source.tiles]
    return (known+unknown)[:count]


def misread(source, points):
    """As capture 191: a known far cell reads differently, an unread one reads stone."""
    view = deepcopy(source)
    for point in points:
        kind = view.tiles.get(point)
        if kind is None:
            view.tiles[point] = 'stone'
        elif kind == 'stone':
            view.tiles[point] = 'dirt'
        else:
            view.tiles.pop(point)
    return view


@without_still_frame
class UpperWaitStillView158Tests(entry.NativeUpperEntry112Tests):
    """The V1 route before its first step, after its single retake."""

    def retaken(self, direction):
        source, opening, parent = self.pending(direction)
        state = self.q.cycle()
        self.assertEqual((0, 1), (state.pending, state.partial))
        points = far_cells(source, direction)
        self.assertEqual(2, len(points))
        anchor = misread(source, points)
        self.assertEqual(1, self.independent(anchor))
        retake = self.q.cycle()
        self.assertEqual((state.job_id+1, 1), (retake.job_id, retake.pending),
                         'the first far change spends the single retake')
        self.unknown(anchor)
        self.assertEqual(0, self.h.status().inputs - 2, 'no upper step yet')
        return source, anchor, points

    def first_step(self, frames, limit=3*native.SECOND):
        """Observe frames in turn and tick; the first upper MOVE, if any."""
        h, start, inputs = self.h, self.h.now, self.h.status().inputs
        index = 0
        while h.now < start+limit:
            h.now += 20_000_000
            h.observe_actual(h.scene(2, 2, frames[index % len(frames)], beat=True))
            index += 1
            ready, command = h.tick()
            if ready and command.kind == 4:
                return command
            status = h.status()
            if status.terminal or status.reason or self.q.cycle().state == 7:
                break
        self.assertEqual(inputs, h.status().inputs)
        return None

    def test_TEST157_far_readings_against_the_retake_anchor_are_the_same_view(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, anchor, points = self.retaken(direction)
                # As calls 1734-2249: the true reading, then each misreading alone.
                frames = [source, misread(source, points[:1]), misread(source, points[1:])]
                command = self.first_step(frames, limit=600_000_000)
                self.assertIsNotNone(command, 'a far reading never holds the first step')
                self.assertEqual(direction, command.direction)
                self.assertEqual((1, 0), (self.h.status().input_state, self.h.status().reason))

    def test_TEST157_near_protected_or_structure_change_after_the_retake_gains_no_step(self):
        for fault in ('player', 'destination', 'protected', 'door', 'gold'):
            with self.subTest(fault=fault):
                self.setUp()
                direction = 1
                source, anchor, points = self.retaken(direction)
                view = deepcopy(anchor)
                dx, dy = native.DIRS[direction]
                if fault == 'player':
                    view.tiles[(0, -1)] = 'stone' if view.tiles.get((0, -1)) != 'stone' else 'dirt'
                elif fault == 'destination':
                    point = (2*dx, -1)
                    view.tiles[point] = 'stone' if view.tiles.get(point) != 'stone' else 'dirt'
                elif fault == 'protected':
                    view.protected.add(points[0])
                else:
                    view.tiles[points[1]] = fault
                self.assertIsNone(self.first_step([view]), fault)
                self.assertEqual(2, self.h.status().inputs, 'no upper step was sent')

    def test_TEST158_a_moved_image_with_far_only_readings_gains_no_step(self):
        """The still view also needs zero image motion (upper_normal_zero):
        the true tiles over a moved image never gain the first step."""
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, anchor, points = self.retaken(direction)
                view = deepcopy(source)
                view.signature = native.translated(source, direction).signature
                self.assertIsNone(self.first_step([view], limit=600_000_000))
                self.assertEqual(2, self.h.status().inputs, 'no upper step was sent')


@without_still_frame
class UpperPhoneTime158Tests(entry.NativeUpperEntry112Tests):
    """The V1 route in the production campaign profile at the phone cadence."""

    phone_frame = cadence.NativeUpperCadence141Tests.phone_frame
    phone_ack = cadence.NativeUpperCadence141Tests.phone_ack
    phone_ticket = cadence.NativeUpperCadence141Tests.phone_ticket

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.ng2_controller_enable_continuous.argtypes = [C.c_void_p, C.c_int32, C.c_uint64]
        cls.lib.ng2_controller_enable_irregular.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_enable_restart_yield.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_observe_irregular_at.argtypes = [C.c_void_p,
            C.POINTER(native.Scene), C.POINTER(irregular.Observation)] + [C.c_uint64]*4 + [C.c_int32, C.c_uint64]
        cls.lib.ng2_controller_observe_irregular_at.restype = None

    def setUp(self, campaign=True, root=cadence.CAMPAIGN_ROOT):
        super().setUp()
        create = self.p.harness

        def harness(*args, **kwargs):
            # cadence141's production profile: irregular + continuous campaign.
            h = create(*args, **kwargs)
            self.assertEqual(1, self.lib.ng2_controller_enable_irregular(h.engine))
            if campaign:
                self.assertEqual(1, self.lib.ng2_controller_enable_continuous(h.engine, 0, root))
            else:
                self.assertEqual(1, self.lib.ng2_controller_enable_restart_yield(h.engine))
            companion = irregular.NativeIrregular110Tests(methodName='runTest')
            companion.lib, companion.h, companion.has_irregular = self.lib, h, True
            h.observe = lambda scene, **kw: companion.observe(scene, irregular.none(), **kw)
            h.observe_actual = h.observe
            h.observe_actual(h.scene(state=1))
            ready, resume = h.tick()
            self.assertEqual((1, 1), (ready, resume.kind))
            h.ack(resume)
            h.now += 210_000_000
            return h
        self.p.harness = harness

    def walk(self, direction, first_delay=0):
        """H1 from its ticket, then each later step at the phone's two-beat
        cadence. Returns the targets, or stops where no next step came."""
        source, _opening, admitted = self.pending(direction)
        self.admitted = self.q.cycle()
        self.period = self.h.status().beat_period_ns
        if first_delay:
            self.h.now += first_delay
        command = self.ticket(source)
        self.first = command
        targets = []
        for index, wanted in enumerate((direction, direction, 4, 4)):
            if index:
                command = self.phone_ticket(source, targets[-1])
            self.assertEqual(wanted, command.direction)
            targets.append(command.target_ns)
            self.phone_ack(command, source)
            latest = native.translated(source, wanted)
            if index == 0:
                latest.tiles[native.DIRS[wanted]] = 'floor'
            if index == 1:
                keep = {(-3, 3), (-2, 3), (-1, 3)} if direction == 1 else {(3, 3), (2, 3), (1, 3)}
                for point, kind in list(latest.tiles.items()):
                    if kind == 'item' and point not in keep:
                        latest.tiles[point] = 'floor'
                for point in keep:
                    latest.tiles[point] = 'item'
                latest.protected = self.cross(keep)
            if index == 3:
                latest.goods = 'visible'
            self.h.now = command.target_ns+cadence.MOVED_COMMIT_AFTER_TARGET
            self.phone_frame(latest)
            event = self.h.events()[-1]
            self.assertEqual((command.id, 2, 1, *native.DIRS[wanted]),
                             (event.command.id, event.outcome, event.motion, event.dx, event.dy),
                             'each phone-timed step is an observed MOVED')
            source = latest
            if index < 3:
                self.undecided(source, direction, slots=index >= 1)
        return source, targets

    def undecided(self, source, direction, slots):
        """entry112.unknown with the returned probes on the route's own side
        (that helper picks x<0, the LEFT route's side, for both directions)."""
        def fill(value):
            if not slots:
                return
            items = sorted(point for point, kind in source.tiles.items() if kind == 'item')
            side = [(x, y) for x, y in items if (x < 0 if direction == 1 else x > 0)]
            visible = (side if direction == 1 else side[::-1])[:2]
            value.partial_safe_no_positive = int(source.goods == 'partial')
            value.partial_count = len(visible)
            value.selected_partial = 0 if visible else -1
            for i, (x, y) in enumerate(visible):
                slot = value.partial[i]
                slot.cx, slot.sy = 448 + 36*x, 207 + 36*y - 48
                slot.icon_score = slot.icon_upper_bound = .1
                slot.icon_box[:] = (slot.cx-16, slot.sy+24, 32, 28)
        return self.q.assess(0, 1, fill)

    def test_TEST157_phone_cadence_V1_route_reaches_the_final_view(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, targets = self.walk(direction)
                for previous, current in zip(targets, targets[1:]):
                    self.assertGreater(current-previous, self.period+self.period//2,
                                       'this fixture reproduces the two-beat phone cadence')
                self.assertEqual((6, 5), (self.h.status().inputs, self.h.status().moves))
                state = self.q.cycle()
                self.assertEqual(1, state.pending, 'the final view is bound to a data job')
                self.assertLessEqual(state.continuation_deadline_ns,
                                     targets[0]+8*self.period, 'two beats per step from H1, no more')
                self.assertLess(self.h.now, state.continuation_deadline_ns)
                if direction == 1:
                    # entry112's pixel shop is the LEFT route's (the device's) layout.
                    self.complete(source)
                    self.assertEqual((3, 0, 1), (self.q.cycle().outcome, self.q.cycle().status,
                                                 self.q.cycle().completed_shops))

    def parent(self):
        """The route's frozen parent (the live stop detail's cycle deadline)."""
        return stop_detail(self.lib, self.h.engine).deadline_ns

    def test_TEST158_parent_is_refrozen_once_when_the_first_step_is_sent(self):
        source, _opening, admitted = self.pending(1)
        base = self.parent()
        self.assertEqual(self.q.cycle().continuation_deadline_ns, base, 'V1 admits its base parent')
        command = self.ticket(source)
        self.assertEqual(base, self.parent(), 'reserving H1 changes nothing')
        self.phone_ack(command, source)
        period = self.h.status().beat_period_ns  # The live model when H1 was sent.
        refrozen = self.parent()
        self.assertEqual(command.target_ns+8*period, refrozen, 'H1 target plus two beats per step')
        self.assertGreater(refrozen, base)
        latest = native.translated(source, 1)
        latest.tiles[native.DIRS[1]] = 'floor'
        self.h.now = command.target_ns+cadence.MOVED_COMMIT_AFTER_TARGET
        self.phone_frame(latest)
        self.undecided(latest, 1, slots=False)
        self.assertEqual(base, self.q.cycle().continuation_deadline_ns,
                         "H1's own job keeps the sync bound frozen when H1 was reserved")
        second = self.phone_ticket(latest, command.target_ns)
        self.phone_ack(second, latest)
        self.assertEqual(refrozen, self.parent(), 'a later step never renews the parent')

    def first_step_or_hold(self, campaign, beats, direction=1):
        """cadence141's probe for V1: unchanged frames for `beats` periods,
        then the first sideways step or the route's hold."""
        self.setUp(campaign=campaign)
        source, _opening, _admitted = self.pending(direction)
        admitted, period = self.h.now, self.h.status().beat_period_ns
        while self.h.now+20_000_000 < admitted+beats*period:
            self.independent(source, 20_000_000)
        for _ in range(3*period//20_000_000+4):
            self.independent(source, 20_000_000)
            ready, command = self.h.tick()
            if ready and command.kind == 4:
                return command.direction, (command.target_ns-admitted)//period
            if ready or self.q.cycle().state == 7 or self.h.status().reason:
                return 'held', self.h.status().reason, ready and command.kind
            self.assertFalse(self.h.status().terminal)
        self.fail('neither the first step nor the route hold')

    def test_TEST158_the_first_step_keeps_its_own_budget(self):
        """The re-freeze happens only when H1 is sent: H1 itself is reserved
        and checked against the same parent in both profiles."""
        for beats in (1, 2, 5):
            with self.subTest(beats=beats):
                old = self.first_step_or_hold(False, beats)
                new = self.first_step_or_hold(True, beats)
                self.assertEqual(old, new, 'campaign H1 matches the restart-yield profile')

    def test_TEST158_independent_bound_still_clamps_the_refrozen_parent(self):
        source, _opening, _admitted = self.pending(1)
        base = self.parent()
        command = self.ticket(source)
        self.phone_ack(command, source)
        wide = self.parent()
        self.assertGreater(wide, base+2)
        root = (base+wide)//2
        self.setUp(root=root)
        source, _opening, _admitted = self.pending(1)
        self.assertEqual(base, self.parent(), 'same declared fixture')
        command = self.ticket(source)
        self.phone_ack(command, source)
        self.assertEqual(root, self.parent(), 'the campaign root clamps the re-freeze')

    def test_TEST158_restart_yield_profile_keeps_the_base_parent(self):
        """Only the campaign profile re-freezes; the older profile is untouched."""
        self.setUp(campaign=False)
        source, _opening, _admitted = self.pending(1)
        base = self.parent()
        command = self.ticket(source)
        self.phone_ack(command, source)
        self.assertEqual(base, self.parent())


class UpperV2Time158Tests(cadence.NativeUpperCadence141Tests):
    """V2 (five steps) in the campaign profile: its one re-freeze at H1."""

    def sent(self, delay):
        """Unchanged frames for `delay`, then H1 from its ticket, acknowledged."""
        source, _base = self.u.pending(1)
        allocated = self.q.cycle().continuation_deadline_ns
        self.assertEqual(allocated, stop_detail(self.lib, self.h.engine).deadline_ns)
        first = allocated-10*self.h.status().beat_period_ns  # FR-141, unclamped here.
        end = self.h.now+delay
        while self.h.now+20_000_000 < end:
            self.u.frame(source)
        command = self.u.ticket(source)
        self.assertEqual((4, 1), (command.kind, command.direction))
        self.phone_ack(command, source)
        return allocated, first, command, self.h.status().beat_period_ns

    def test_TEST158_V2_parent_is_never_lowered(self):
        allocated, first, command, period = self.sent(0)
        self.assertEqual(first, command.target_ns, 'H1 at the allocation\'s first target')
        self.assertLess(command.target_ns+10*period, allocated, 'the live period is shorter at H1')
        self.assertEqual(allocated, stop_detail(self.lib, self.h.engine).deadline_ns)

    def test_TEST158_V2_parent_follows_a_later_first_step(self):
        allocated, first, command, period = self.sent(300_000_000)
        self.assertEqual(first+(allocated-first)//10, command.target_ns,
                         'H1 one admission period after the first target')
        self.assertGreater(command.target_ns+10*period, allocated)
        self.assertEqual(command.target_ns+10*period, stop_detail(self.lib, self.h.engine).deadline_ns,
                         'two beats per step from H1, as V1')


for _name in [n for n in dir(entry.NativeUpperEntry112Tests) if n.startswith('test_')]:
    setattr(UpperWaitStillView158Tests, _name, None)
    setattr(UpperPhoneTime158Tests, _name, None)
for _name in [n for n in dir(cadence.NativeUpperCadence141Tests) if n.startswith('test_')]:
    setattr(UpperV2Time158Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
