"""TEST148 stops in a still hold, through public C callbacks and procedural Scenes.

Received TEST147 run d4dade50 (2nd loop, build 5032): the player stood below
an opened UP shop door with the goods row at the top edge (PARTIAL). Against
the classified anchor (capture 159), capture 162 read the GOLD-shielded
diagonal (1,-2) FLOOR->DIRT and the far cell (-1,2) FLOOR->DIRT. The static
relation keeps the shielded diagonal but not a far FLOOR->DIRT; the
re-classification of a far change refused because the shielded diagonal lies
near the step. Each relation covered one difference, so the hold stopped with
SCREEN (call 1583). A cell the static relation keeps is no reason to refuse
the new classification that the far change asks for.

The procedural opening below is TEST097's (UP entrance, GOLD bracket at
(+-1,-1), shield at (side,-2)). These responses are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_partial_entry097 as entry
from tests.native_layers import without_doorway_first, without_doorway_wait, without_still_frame


# TEST164: these show their rule's guard by the stop of the judgement wait below a
# just-opened door, which the product replaces by the doorway step (tests/native_layers.py).
@without_doorway_first('test_near_changes_the_static_relation_refuses_still_refuse_the_new_classification')
@without_doorway_wait('test_the_shield_needs_its_gold_and_the_goods_stay_exact')
@without_still_frame
class NativeRebindComposition148Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry.NativePartialEntry097Tests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        entry.NativePartialEntry097Tests.tearDownClass()

    def setUp(self):
        self.p = entry.NativePartialEntry097Tests(methodName='runTest')
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.h, self.q = self.p.h, self.p.q

    FAR = (-1, 2)

    def pending(self, side, extra=None):
        terrain, opening = self.p.pending(direction=3, side=side, initial='floor',
                                          extra={self.FAR: 'floor', **(extra or {})})
        self.assertEqual('floor', terrain.tiles[self.p.shield])
        self.assertNotIn(self.FAR, terrain.protected)
        return terrain, opening

    def device_pair(self, terrain):
        """As capture 162 against 159: the shield and one far cell read DIRT."""
        latest = deepcopy(terrain)
        latest.tiles[self.p.shield] = 'dirt'
        latest.tiles[self.FAR] = 'dirt'
        return latest

    def test_shielded_diagonal_with_a_far_change_is_not_stopped(self):
        """TEST154: the far FLOOR->DIRT is a far terrain reading of the one
        still-view cell rule, which the partial relation now accepts, so
        the observation continues on its classification (before TEST154 it
        bound a new classification of the latest image; either way it is
        not stopped)."""
        for side in (-1, 1):
            with self.subTest(side=side):
                self.setUp()
                terrain, _ = self.pending(side)
                original = self.q.cycle()
                before = self.h.status()
                self.p.observe(self.device_pair(terrain))
                current, status = self.q.cycle(), self.h.status()
                self.assertEqual((0, 0), (status.terminal, status.reason == 17),
                                 'the reading flicker of a still view is not a screen change')
                self.p.continued(original)
                self.assertEqual(original.continuation_deadline_ns, current.continuation_deadline_ns,
                                 'the observation keeps the original horizon')
                self.assertEqual((before.inputs, before.moves), (status.inputs, status.moves))

    def test_shielded_diagonal_with_a_far_new_wall_is_classified_again_not_stopped(self):
        """The TEST148 composition with a far change the static relation
        refuses (TEST154 keeps far terrain readings as the same view): a
        newly observed far GOLD wall asks for a new classification, and the
        shielded diagonal near the step is no reason to refuse it."""
        for side in (-1, 1):
            with self.subTest(side=side):
                self.setUp()
                terrain, _ = self.pending(side)
                original = self.q.cycle()
                before = self.h.status()
                latest = self.device_pair(terrain)
                latest.tiles[self.FAR] = 'floor'
                latest.tiles[(5, -3)] = 'gold'
                self.p.observe(latest)
                current, status = self.q.cycle(), self.h.status()
                self.assertEqual((0, 0), (status.terminal, status.reason == 17))
                self.assertEqual((original.job_id + 1, self.h.number, 1),
                                 (current.job_id, current.capture_id, current.pending),
                                 'the far change binds a new classification of the latest image')
                self.assertEqual(original.continuation_deadline_ns, current.continuation_deadline_ns,
                                 'the new classification keeps the original horizon')
                self.assertEqual((before.inputs, before.moves), (status.inputs, status.moves))
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind in (3, 4),
                                 'a new classification grants no input before its result')

    def test_near_changes_the_static_relation_refuses_still_refuse_the_new_classification(self):
        cases = (('near_floor', (1, 0), 'floor', 'dirt'),
                 ('next_floor', (0, -1), None, 'dirt'),
                 ('near_unknown', (-1, 0), None, 'dirt'))
        for name, point, old, new in cases:
            with self.subTest(case=name):
                self.setUp()
                terrain, _ = self.pending(1, {point: old} if old else None)
                self.assertNotEqual(new, terrain.tiles.get(point))
                latest = self.device_pair(terrain)
                latest.tiles[point] = new
                self.p.observe(latest)
                self.p.rejected()

    def test_the_shield_needs_its_gold_and_the_goods_stay_exact(self):
        for fault in ('gold', 'item', 'protection'):
            with self.subTest(fault=fault):
                self.setUp()
                terrain, _ = self.pending(1)
                latest = self.device_pair(terrain)
                if fault == 'gold':
                    latest.tiles[(1, -1)] = 'stone'
                elif fault == 'item':
                    latest.tiles[(8, 3)] = 'item'
                else:
                    latest.protected.add(self.FAR)
                self.p.observe(latest)
                self.p.rejected()



from tests import test_native_controller as native  # noqa: E402
from tests import test_native_cycle094 as cycle  # noqa: E402
from tests import test_native_goods113 as goods  # noqa: E402
from tests import test_native_current_view114 as current  # noqa: E402
from tests import test_native_irregular110 as irregular  # noqa: E402
import ctypes as C  # noqa: E402


@without_still_frame
class NativeNegativeSameGoods148Tests(goods.Goods113Base):
    """Received TEST147 run 71e04293 (1st loop, names shown): capture 177 was a
    complete NEGATIVE; capture 178 arrived while it was classified, with the
    same three offers, protection, GOLD walls and door, no movement, and only
    other terrain readings changed (the shop floor diagonal to the player
    read DIRT/FLOOR, far walls DIRT/STONE). 178 was classified again, came out
    UNKNOWN (names over the sign) and the run stopped with goods UNKNOWN. No
    step follows a negative, so such a frame does not contradict it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()  # the product core (TEST114's own class runs earlier rules)
        cls.lib.ng2_controller_create_cycle.argtypes = [C.c_uint64]
        cls.lib.ng2_controller_create_cycle.restype = C.c_void_p
        cls.lib.ng2_controller_enable_irregular.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_enable_restart_yield.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_observe_irregular_at.argtypes = [C.c_void_p,
            C.POINTER(native.Scene), C.POINTER(irregular.Observation)] + [C.c_uint64] * 4 + [C.c_int32, C.c_uint64]
        cls.lib.ng2_controller_observe_irregular_at.restype = None

    def setUp(self):
        self.t = current.NativeCurrentView114Tests(methodName='runTest')
        self.t.lib, self.t.ring = self.lib, self.ring
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)

    def pending(self):
        t = self.t
        t.p.yield_enabled = True
        self.h, _, old, _ = t.p.armed(direction=3, actual_opening=True)
        t.h = self.h
        self.q = t.q = cycle.NativeCycle094Tests(methodName='runTest')
        self.q.lib, self.q.h = self.lib, self.h
        self.h.ack(old)
        self.h.now = max(self.h.now + 2, old.target_ns + 100_000_000)
        self.anchor = goods.NativeGoodsUpView113Tests.source()
        self.anchor.tiles[(-4, -1)] = 'gold'
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, self.anchor, beat=True)))
        self.root = self.q.cycle()
        self.counts = self.h.status().inputs, self.h.status().moves
        self.negative = t.producer(self.anchor, left=375, sy=44)
        self.assertEqual((3, 2), (self.negative.outcome, self.negative.coverage))
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(self.h.engine,
            self.root.job_id, self.root.capture_id, self.root.prefix, self.h.now))

    def later(self, *changes):
        value = deepcopy(self.anchor)
        for point, kind in (item for cells in changes for item in cells.items()):
            value.tiles[point] = kind
        return value

    DEVICE = {(1, 1): 'dirt', (-3, 1): 'stone'}  # a diagonal floor and a far floor

    def test_TEST148_a_terrain_only_frame_does_not_reclassify_a_negative(self):
        self.pending()
        latest = self.later(self.DEVICE)
        self.assertEqual((2, 0, 0), self.t.motion(self.anchor, latest))
        self.t.frame(latest)
        self.assertEqual((self.root.job_id, 1), (self.q.cycle().job_id, self.q.cycle().pending))
        self.t.commit(self.negative)
        state = self.q.cycle()
        self.assertEqual((self.root.job_id, 3, 0, 4), (state.job_id, state.outcome, state.status, state.state),
                         'the negative of the same goods stands; the later frame is not classified again')
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))
        self.q.pause_observed()
        self.assertEqual(1, self.q.durable())
        ready, restart = self.h.tick()
        self.assertEqual((1, 3), (ready, restart.kind))

    def test_a_new_gold_wall_or_movement_still_classifies_the_later_frame_again(self):
        """The frames the previous controller classified again (they keep the
        offers but may not be the same still view) are still classified again;
        frames with other offers, protection, doors or a changed local floor
        never were (they are not a pair of the same row) and are not touched."""
        for name in ('gold', 'motion'):
            with self.subTest(fault=name):
                self.setUp()
                self.pending()
                latest = self.later(self.DEVICE, {(-3, 1): 'gold'} if name == 'gold' else {})
                if name == 'motion':
                    latest.signature = native.translated(self.anchor, 3).signature
                self.t.frame(latest)
                self.t.commit(self.negative)
                state = self.q.cycle()
                self.assertEqual((self.root.job_id + 1, 1), (state.job_id, state.pending),
                                 'a new GOLD wall or a possible move makes the latest frame classified again')
                self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))


    def test_a_later_move_or_gold_after_a_terrain_only_frame_still_classifies_again(self):
        """Review P1-1: a terrain-only frame must not stop later frames from being
        checked; a moved or new-GOLD frame after it is classified again, as it is
        without the terrain-only frame before it."""
        for name in ('gold', 'motion'):
            with self.subTest(second=name):
                self.setUp()
                self.pending()
                self.t.frame(self.later(self.DEVICE))
                second = self.later(self.DEVICE, {(-3, 1): 'gold'} if name == 'gold' else {})
                if name == 'motion':
                    second.signature = native.translated(self.anchor, 3).signature
                self.t.frame(second)
                self.t.commit(self.negative)
                state = self.q.cycle()
                self.assertEqual((self.root.job_id + 1, 1), (state.job_id, state.pending),
                                 'the later moved or new-GOLD frame is classified again')
                self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))


if __name__ == '__main__':
    unittest.main()
