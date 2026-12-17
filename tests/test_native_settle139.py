"""TEST139 post-entry camera settle before the original ACK proves MOVED.

Procedural public C, not device replay. Device TEST139 run df877032
(capture 156 FULL UNKNOWN, 158/159 settle with the next-step cell flickering
FLOOR->DIRT, 160 original MOVED) and the received frames stay outside Git.
The settle frames only wait; they never grant input. The waitable path
discards the old fit for the later observation, so the original MOVED has no
next slot to schedule. That earlier discard is not a missed beat and must not
stop the one bounded DATA refresh, while every existing identity, material,
deadline and later-input guard of TEST119 stays unchanged.

Device TEST139 run 75265e9e (capture 316 first post-ACK FULL UNKNOWN with the
middle offer's price cell unclassified, 317 one-pixel settle with that cell
positive FLOOR and NEGATIVE) is modelled by the campaign current-data path:
the complete later image may own one new DATA epoch, never MOVE, zero or the
old certificate. Every other material, protection and bound still refuses.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_classification111 as classification
from tests import test_native_controller as native
from tests import test_native_current_view114 as current
from tests import test_native_cycle094 as cycle
from tests import test_native_entered_current119 as entered
from tests import test_native_full_framing101 as full
from tests import test_native_goods113 as goods
from tests import test_native_irregular110 as irregular
from tests.test_native_motion075 import Motion
from tests.test_native_stop099 import stop_detail
from tests.native_layers import without_still_frame

SIGNATURE_W, SIGNATURE_H = 224, 104


def settled_signature(signature):
    """Half a signature row of vertical camera settle: no direct zero remains."""
    out = bytearray(signature)
    for y in range(SIGNATURE_H):
        below = min(y + 1, SIGNATURE_H - 1)
        for x in range(SIGNATURE_W):
            out[y*SIGNATURE_W+x] = round(.5*signature[y*SIGNATURE_W+x]
                                         + .5*signature[below*SIGNATURE_W+x])
    return bytes(out)


@without_still_frame
class EnteredSettle139Tests(entered.NativeEnteredCurrent119Tests):
    """Every TEST119 lifecycle, with TEST139 settle frames before the late unit."""

    settle_frames = 2

    def settle(self):
        value = deepcopy(self.early)
        value.tiles[(-1, 0)] = 'dirt'
        return value

    def pending(self, *, assess=True, mutate=None):
        original = super().pending(assess=assess, mutate=mutate)
        if not assess:
            return original
        for _ in range(self.settle_frames):
            self.frame(self.settle())
            state = self.q.cycle()
            self.assertEqual((3, original.job_id, original.capture_id, 0),
                (state.state, state.job_id, state.capture_id, state.pending),
                'a waitable settle frame neither binds nor ends the early FULL hold')
            self.assertEqual((self.moves, self.inputs, 0, 0),
                (self.h.status().moves, self.h.status().inputs,
                 self.h.status().input_state, self.h.events()[-1].motion),
                'the settle frame is not the original MOVED proof')
            self.assertEqual(0, stop_detail(self.lib, self.h.engine).valid)
            self.assertEqual(0, self.h.tick()[0], 'a settle frame grants no input')
        self.original = self.q.cycle()
        return original

    def test_settled_original_unit_binds_data_without_a_stop(self):
        for yield_enabled in (False, True):
            with self.subTest(restart_yield=yield_enabled):
                self.fresh(yield_enabled=yield_enabled)
                self.refreshed()
                self.assertEqual(0, stop_detail(self.lib, self.h.engine).valid,
                    'TEST139 160 must not stop after its MOVED is proved')
                self.assertNotEqual(17, self.h.status().reason)


class CurrentRevealSettle139Tests(goods.NativeGoodsDataRetry113Tests):
    """TEST113 FULL UNKNOWN in the campaign profile with a settling price cell."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.ng2_controller_enable_irregular.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_enable_restart_yield.argtypes = [C.c_void_p]
        cls.lib.ng2_controller_observe_irregular_at.argtypes = [C.c_void_p,
            C.POINTER(native.Scene), C.POINTER(irregular.Observation)] + [C.c_uint64]*4 + [C.c_int32, C.c_uint64]
        cls.lib.ng2_controller_observe_irregular_at.restype = None

    def setUp(self):
        self.old = classification.NativeClassificationRetry111Tests(methodName='runTest')
        self.old.lib, self.old.ring = self.lib, self.ring
        q = cycle.NativeCycle094Tests(methodName='runTest')
        q.setUp()
        self.addCleanup(q.doCleanups)
        p = current.current_view_fixture(self.lib)
        self.addCleanup(p.doCleanups)
        self.old.q, self.old.p = q, p
        self.old.h = q.h = p.harness()
        self.h, self.q = self.old.h, q
        self.source = full.NativeFullFraming101Tests.full_source()
        self.source.tiles[(-1, -2)] = 'floor'
        self.source.tiles[(1, -1)] = 'stone'
        self.source.tiles.pop((-3, -1), None)  # the middle offer's price cell

    def settled(self, fault=None):
        value = deepcopy(self.source)
        value.tiles[(-3, -1)] = 'floor'
        value.tiles[(7, 3)] = 'dirt'
        value.signature = settled_signature(bytes(self.source.signature))
        if fault == 'item': value.tiles[(-4, -2)] = 'floor'
        elif fault == 'gold': value.tiles[(-6, -1)] = 'floor'
        elif fault == 'protection': value.protected.add((8, 3))
        elif fault == 'price_dirt': value.tiles[(-3, -1)] = 'dirt'
        elif fault == 'price_hidden': value.tiles.pop((-3, -1))
        elif fault == 'halo': value.tiles.pop((-3, -3))
        elif fault == 'origin': value.tiles[(0, 0)] = 'dirt'
        # (-1,0) is unprotected FLOOR; FLOOR->DIRT is otherwise allowed, so
        # only the player's five-cell neighbourhood rule can refuse it.
        elif fault == 'neighbor': value.tiles[(-1, 0)] = 'dirt'
        return value

    def assert_unproved_zero(self, value):
        before = self.h.scene(2, 2, self.source, beat=True)
        after = self.h.scene(2, 2, value, beat=True)
        still = Motion()
        self.assertEqual(1, self.lib.ng2_motion(C.byref(before), C.byref(after), 1, C.byref(still)))
        self.assertEqual((0, 0, 0), (still.kind, still.dx, still.dy),
                         'the TEST139 settle has no direct zero to the first FULL')

    def restart_from(self, value, counts):
        job = self.q.cycle()
        result = self.producer(value)
        self.assertEqual((3, 2), (result.outcome, result.coverage))
        self.commit(result, 36_000_000)
        self.assertEqual((3, 4), (self.q.cycle().outcome, self.q.cycle().state))
        self.assertEqual(counts, (self.h.status().inputs, self.h.status().moves))
        self.assertEqual(0, self.q.cycle().pause_capture_id, 'a fresh PAUSE image is still required')
        self.q.pause_observed()
        self.assertEqual(0, self.h.tick()[0], 'normal negative must be durably stored')
        self.assertEqual(1, self.q.durable())
        ready, restart = self.h.tick()
        self.assertEqual((1, 3), (ready, restart.kind))
        return job

    def assert_new_data(self, root, number):
        job = self.q.cycle()
        self.assertEqual((root.job_id+1, number, root.prefix, 1),
            (job.job_id, job.capture_id, job.prefix, job.pending),
            'the complete settled image owns one new DATA epoch')
        self.assertLessEqual(job.continuation_deadline_ns, root.continuation_deadline_ns)
        self.assertEqual(0, stop_detail(self.lib, self.h.engine).valid)
        self.assertEqual(0, self.h.tick()[0], 'DATA grants no PAUSE, RESTART or MOVE ticket')

    def test_settled_price_cell_after_unknown_owns_data_then_normal_restart(self):
        root = self.initial_unknown()
        self.waiting()
        value = self.settled()
        self.assert_unproved_zero(value)
        number = self.frame(value, root.capture_start_ns+125_000_000)
        self.assert_new_data(root, number)
        self.restart_from(value, self.counts)

    def test_inflight_settled_price_cell_owns_data_after_unknown_then_normal_restart(self):
        self.frame(self.source)
        self.root = root = self.q.cycle()
        counts = (self.h.status().inputs, self.h.status().moves)
        result = self.producer(self.source, unknown=True)
        self.assertEqual((0, 1), (result.outcome, result.coverage))
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(
            self.h.engine, root.job_id, root.capture_id, root.prefix, self.h.now))
        self.h.now += 20_000_000
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, self.settled(), beat=True)))
        number = self.h.number
        self.assertEqual((root.job_id, 1), (self.q.cycle().job_id, self.q.cycle().pending),
                         'the running worker keeps its own source')
        self.commit(result)
        self.assert_new_data(root, number)
        self.restart_from(self.settled(), counts)

    def test_any_other_change_or_bound_still_refuses_current_data(self):
        faults = ('item', 'gold', 'protection', 'price_dirt', 'price_hidden', 'halo',
                  'origin', 'neighbor', 'second_price', 'prefix', 'parent')
        for fault in faults:
            with self.subTest(fault=fault):
                self.setUp()
                if fault == 'second_price':
                    self.source.tiles.pop((-2, -1), None)
                root = self.initial_unknown()
                if fault == 'parent':
                    self.h.now = root.continuation_deadline_ns+1
                value = self.settled(fault if fault not in ('prefix', 'parent', 'second_price') else None)
                if fault == 'second_price':
                    value.tiles[(-2, -1)] = 'floor'
                start = self.h.now+10_000_000
                self.h.now = start+35_000_000
                kwargs = {'prefix': root.prefix+1} if fault == 'prefix' else {}
                self.h.observe_actual(self.h.scene(2, 2, value, beat=True),
                    start=start, end=start+12_000_000, **kwargs)
                self.assertEqual((root.job_id, 0), (self.q.cycle().job_id, self.q.cycle().pending))
                self.no_direction_or_restart()
                self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))


@without_still_frame
class UnissuedReveal139Tests(entered.NativeEnteredCurrent119Tests):
    """Review P1: the revealed price cell never consumes an unissued TEST119/124 ACK."""

    def red_pending(self):
        original_source = full.NativeFullFraming101Tests.full_source

        def red_source():
            value = original_source()
            value.tiles.pop((-3, -1), None)  # the middle offer's price cell
            return value

        full.NativeFullFraming101Tests.full_source = staticmethod(red_source)
        try:
            return self.pending()
        finally:
            full.NativeFullFraming101Tests.full_source = staticmethod(original_source)

    def test_unissued_reveal_keeps_original_ack_unconsumed_and_grants_no_data(self):
        for yield_enabled in (False, True):
            with self.subTest(restart_yield=yield_enabled):
                self.fresh(yield_enabled=yield_enabled)
                original = self.red_pending()
                self.assertEqual(3, original.state)
                revealed = deepcopy(self.early)
                revealed.tiles[(-3, -1)] = 'floor'
                self.assertEqual((0, 0, 0), self.h.motion(self.before, revealed, 1),
                                 'the revealed image cannot prove the original move')
                self.frame(revealed)
                state = self.q.cycle()
                event = next(value for value in self.h.events() if value.command.id == self.old.id)
                self.assertEqual((original.job_id, 0), (state.job_id, state.pending),
                                 'no DATA epoch while the original ACK is unissued')
                self.assertEqual((self.moves, self.inputs, 0),
                                 (self.h.status().moves, self.h.status().inputs, event.motion),
                                 'the original ACK is neither MOVED nor consumed as DATA')
                self.assertNotIn(self.h.tick()[1].kind, (3, 4),
                                 'no RESTART or MOVE ticket; the stop may only PAUSE')
                # Unchanged fail-closed result of this combined, device-unobserved case.
                self.assertEqual(1, stop_detail(self.lib, self.h.engine).valid)
                self.assertEqual(17, self.h.status().reason)


# The inherited non-campaign TEST113 cases run in their own module.
for _name in dir(goods.NativeGoodsDataRetry113Tests):
    if _name.startswith('test_') and _name not in CurrentRevealSettle139Tests.__dict__:
        setattr(CurrentRevealSettle139Tests, _name, None)
# The inherited TEST119 lifecycles already run in EnteredSettle139Tests.
for _name in dir(entered.NativeEnteredCurrent119Tests):
    if _name.startswith('test_') and _name not in UnissuedReveal139Tests.__dict__:
        setattr(UnissuedReveal139Tests, _name, None)

if __name__ == '__main__':
    unittest.main()
