"""TEST149: the shop's walls never change (FR-149-SHOP-WALL).

User (2026-12-13): a shop has only one door; a wooden door stays open once
opened, an iron door closes after the player passes it. So while the player
holds in a shop, the shop's wall never really changes, except that the one
entry door may close behind the player.

Rule (one cell rule, still_view_cell, at every point where a shop-hold
refusal would end the run, and in the goods retry): a cell of the anchor's
shop wall (ng2_shop_box/ng2_shop_wall: the two side columns of the 7-wide box
and a top/bottom row that is a wall), other than the player's own cell and
the step's destination, may read any of UNKNOWN, GOLD, DOOR, DIRT and STONE,
and an open (FLOOR) wall cell may read closed. A wall cell newly reading
FLOOR, and any ITEM change, stay changes.

TEST148 lap 2 (918eaf95): the left wall cell (-6,3), dark before, read as a
door (two GOLD cells above and below make the gate rule call it a door).
Received shop holds read the wall 87 times differently (GOLD<->UNKNOWN/DIRT
most). Procedural Scenes, not phone arrival.
"""
import ctypes as C
from copy import deepcopy
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from necroprobe import shop_navigation
from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_offer_coverage104 as offer
from tests import test_native_ring117 as ring117
from tests import test_native_classification111 as deadline
from tests import test_native_full_framing101 as framing
from tests import test_native_goods113 as goods
from tests import test_native_shop_interior149 as interior
from tests import test_native_shop117 as shop117
from tests.native_layers import without_still_frame

ROOT = Path(__file__).resolve().parents[1]
NGG2 = ROOT / 'patches/loopctrl/ngg2'


class SharedWall149Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='shop-wall149-')
        cls.addClassCleanup(cls.tmp.cleanup)
        directory = Path(cls.tmp.name)
        source = directory / 'probe.c'
        source.write_text('#include "%s"\n#include "%s"\n'
                          'int probe(const uint8_t *tiles,int32_t state,int32_t goods,int *box)'
                          '{return ng2_shop_box(tiles,state,goods,box);}\n'
                          'int wall(const int *box,int x,int y){return ng2_shop_wall(box,x,y);}\n'
                          % (NGG2 / 'NG2Core.h', NGG2 / 'NG2ShopPriceGeometry.h'))
        library = directory / 'probe.so'
        subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-pedantic',
                        '-fPIC', '-shared', str(source), '-o', str(library)], check=True)
        cls.lib = C.CDLL(str(library))
        cls.lib.probe.argtypes = [C.c_char_p, C.c_int32, C.c_int32, C.POINTER(C.c_int)]
        cls.lib.wall.argtypes = [C.POINTER(C.c_int), C.c_int, C.c_int]

    def both(self, tiles, goods=2):
        box = (C.c_int * 6)()
        found = self.lib.probe(interior.as_bytes(tiles), 2, goods, box)
        twin = shop_navigation._shop_box(tiles, {0: 'unknown', 1: 'partial', 2: 'visible'}[goods])
        self.assertEqual(bool(found), twin is not None)
        if found:
            self.assertEqual(tuple(box), tuple(int(v) for v in twin))
            for x, y in interior.CELLS:
                self.assertEqual(bool(self.lib.wall(box, x, y)), shop_navigation._shop_wall(twin, x, y))
        return twin

    def test_the_wall_is_the_side_columns_and_wall_rows(self):
        box = self.both(interior.shop())
        self.assertEqual((-3, 3, -4, 2, True, True), box)
        self.assertTrue(shop_navigation._shop_wall(box, -3, 0))
        self.assertTrue(shop_navigation._shop_wall(box, 0, 2), 'the door in the bottom wall')
        self.assertFalse(shop_navigation._shop_wall(box, 0, 0))
        self.assertFalse(shop_navigation._shop_wall(box, 4, 0))
        no_top = {p: k for p, k in interior.shop().items() if not (p[1] == -4 and abs(p[0]) < 3)}
        box = self.both(no_top)
        self.assertEqual((False, True), box[4:])
        self.assertFalse(shop_navigation._shop_wall(box, 0, -4), 'not a wall row')

    def test_procedural_maps_agree(self):
        rng = random.Random(1490)
        kinds = [None, 'floor', 'gold', 'stone', 'dirt', 'door', 'item']
        for n in range(300):
            tiles = interior.shop() if n % 2 else {}
            for _ in range(rng.randrange(0, 30)):
                tiles[rng.choice(interior.CELLS)] = rng.choice(kinds)
            tiles = {p: k for p, k in tiles.items() if k is not None}
            with self.subTest(n=n):
                self.both(tiles, goods=n % 3)


@without_still_frame
class FullObservationWall149Tests(framing.NativeFullFraming101Tests):
    """The TEST101 shop (walls x=-6 and x=0, bottom wall y=1, the player in
    the right wall's door) after its one-use observation is admitted."""

    def frame(self, changes):
        source, old, state, moves = self.admitted()
        latest = deepcopy(source)
        for point, kind in changes.items():
            if kind is None: latest.tiles.pop(point, None)
            else: latest.tiles[point] = kind
        self.h.now += 10_000_000
        self.h.observe_actual(self.h.scene(2, 2, latest, beat=True))
        return source, old, state, moves

    def test_TEST149_wall_readings_do_not_stop_the_observation(self):
        source, old, state, moves = self.frame({(0, -3): 'door', (0, -4): 'gold', (0, -2): 'dirt'})
        status = self.h.status()
        self.assertEqual((0, False), (status.terminal, status.reason == 17))
        command = self.h.next_move(source)
        self.assertEqual((4, 1), (command.kind, command.direction))
        self.assertEqual(moves, self.h.status().moves)

    def test_TEST149_a_lost_wall_an_item_a_near_change_or_a_door_outside_still_stops(self):
        """Each frame ends the run with SCREEN (review round 2, P1-1: not only
        no MOVE on that tick). A lost GOLD reading of the wall (to FLOOR,
        UNKNOWN, ITEM or DOOR), an ITEM in a non-GOLD wall cell (0,-3), a new
        DOOR outside the shop and a change in the player's 3x3 are changes.
        A wall cell that newly reads FLOOR away from the player and the
        destination is a far terrain reading (rule 2), as before TEST149."""
        for changes in ({(-6, -3): 'floor'}, {(-6, -3): None}, {(-6, -2): 'item'}, {(-3, 1): 'door'},
                        {(0, -3): 'item'}, {(4, -3): 'door'}, {(0, 1): 'floor'}, {(0, -1): 'dirt'}):
            with self.subTest(changes=changes):
                self.setUp()
                source, old, state, moves = self.frame(changes)
                status = self.h.status()
                self.assertEqual(17, status.reason)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4, 'no observation MOVE')
                self.assertEqual(moves, self.h.status().moves)


    def full_source(self):
        value = framing.NativeFullFraming101Tests.full_source()
        if getattr(self, 'OPEN_WALL', False):
            value.tiles[(-3, 1)] = 'floor'  # An open cell of the bottom wall: a passed door.
        return value

    def test_TEST149_an_open_wall_cell_closing_does_not_stop_the_observation(self):
        """An iron door closes once passed: the open wall cell reads closed."""
        for closed in ('door', 'gold'):
            with self.subTest(closed=closed):
                self.setUp()
                self.OPEN_WALL = True
                try:
                    source, old, state, moves = self.frame({(-3, 1): closed})
                finally:
                    self.OPEN_WALL = False
                self.assertEqual('floor', source.tiles[(-3, 1)])
                status = self.h.status()
                self.assertEqual((0, False), (status.terminal, status.reason == 17))
                command = self.h.next_move(source)
                self.assertEqual((4, 1), (command.kind, command.direction))


for _name in [n for n in dir(framing.NativeFullFraming101Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(FullObservationWall149Tests, _name, None)


class RetryWall149Tests(goods.NativeGoodsDataRetry113Tests):
    """The FULL UNKNOWN goods retry (TEST113) on the product core."""
    EARLIER_RULES_ONLY = False

    def retry(self, changes):
        root = self.initial_unknown()
        self.waiting()
        latest = deepcopy(self.source)
        for point, kind in changes.items():
            latest.tiles[point] = kind
        fresh = self.frame(latest, root.capture_start_ns+125_000_000)
        return root, fresh, self.q.cycle()

    def test_TEST149_a_wall_read_as_a_door_is_retried_not_stopped(self):
        self.assertNotIn((0, -3), self.source.tiles)
        root, fresh, job = self.retry({(0, -3): 'door', (0, -4): 'gold'})
        self.assertEqual((root.job_id+1, fresh, 1), (job.job_id, job.capture_id, job.pending))
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))
        self.no_direction_or_restart()

    def test_TEST149_a_wall_read_as_floor_a_lost_wall_or_an_item_still_blocks_the_retry(self):
        for changes in ({(-6, -3): 'floor'}, {(-6, -2): 'item'}, {(-6, -3): 'dirt'}):
            with self.subTest(changes=changes):
                self.setUp()
                self.assertEqual('gold', self.source.tiles[(-6, -3)])
                root, fresh, job = self.retry(changes)
                self.assertNotEqual((root.job_id+1, fresh, 1), (job.job_id, job.capture_id, job.pending))


for _name in [n for n in dir(goods.NativeGoodsDataRetry113Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(RetryWall149Tests, _name, None)


class DeadlineRetryWall149Tests(deadline.NativeClassificationRetry111Tests):
    """The DEADLINE retry wait (TEST111, cycle_retry_relation) on the TEST101
    shop: while it waits without a job, a refused frame stops the run
    (review round 2, P1-2: the same stop as TEST148 lap 2 on this path)."""

    def wall_frame(self, changes):
        state = self.initial()
        self.timeout(state)
        latest = deepcopy(self.source)
        for point, kind in changes.items():
            if kind is None: latest.tiles.pop(point, None)
            else: latest.tiles[point] = kind
        self.frame(latest, state.capture_start_ns + 117_360_833, 68_418_750)
        return state, self.h.status(), self.q.cycle()

    def test_TEST149_a_wall_read_as_a_door_is_retried_not_stopped(self):
        for changes in ({(0, -3): 'door'}, {(0, -3): 'door', (0, -4): 'gold'}):
            with self.subTest(changes=changes):
                self.setUp()
                self.assertNotIn((0, -3), self.source.tiles)
                state, status, job = self.wall_frame(changes)
                self.assertEqual((0, 1), (status.terminal, status.reason))
                self.assertEqual((state.job_id + 1, 1), (job.job_id, job.pending), 'a retry job of the frame')

    def test_TEST149_a_lost_wall_an_item_or_a_new_door_outside_still_stops_the_retry(self):
        for changes in ({(-6, -3): 'floor'}, {(-6, -3): None}, {(-6, -2): 'item'}, {(0, -3): 'item'},
                        {(4, -3): 'door'}):
            with self.subTest(changes=changes):
                self.setUp()
                state, status, job = self.wall_frame(changes)
                self.assertEqual(17, status.reason)
                self.assertEqual(state.job_id, job.job_id)


for _name in [n for n in dir(deadline.NativeClassificationRetry111Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(DeadlineRetryWall149Tests, _name, None)


@without_still_frame
class CurrentDataWall149Tests(shop117.NativeFullCurrentData117Tests):
    """TEST117's price shop (walls x=-7 and x=-1) while a classification
    runs (review round 3, P1-1/P1-2). A later frame whose only difference is
    the shop's wall (-7,-1) newly read as GOLD is the same view: the frame is
    retried later instead of classified at once (TEST117, kept in
    test_native_shop117 with a GOLD outside the shop), and a NEGATIVE already
    proved on the earlier frame stands. Before TEST149 the wall reading made
    the latest frame classified again."""

    OUTSIDE = (3 + 5) * 23 + 5 + 11  # (5,3), the outside GOLD shop117 adds

    def wall_only(self):
        self.b.tiles[self.OUTSIDE] = self.a.tiles[self.OUTSIDE]
        self.assertEqual([(-7 + 11) + (-1 + 5) * 23],
                         [i for i in range(230) if self.a.tiles[i] != self.b.tiles[i]])

    def resubmitted_old_result_is_refused(self):
        self.assertEqual(0, self.lib.ng2_controller_cycle_assess(self.h.engine,
            self.root.job_id, self.root.capture_id, self.root.prefix, self.h.now, C.byref(self.old_result)))

    def test_TEST149_an_unknown_result_of_a_wall_only_frame_is_retried_on_a_later_frame(self):
        self.source('price')
        self.wall_only()
        self.frame(self.b)
        self.commit_result(self.old_result)
        fresh = self.assert_current()
        self.commit_result(deepcopy(self.old_result))
        self.assertEqual((0, 3, 0), (self.q.cycle().outcome, self.q.cycle().state, self.q.cycle().pending),
                         'the wall reading is no reason to hold')
        for _ in range(3):
            self.frame(self.b)
            ready, command = self.h.tick()
            self.assertFalse(ready and command.kind in (3, 4))
            self.assertEqual(0, self.q.cycle().outcome, 'an unknown result is never absence')
        self.assertEqual((fresh.job_id + 1, 1), (self.q.cycle().job_id, self.q.cycle().pending))
        self.assertLessEqual(self.q.cycle().continuation_deadline_ns, self.root.continuation_deadline_ns)
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))

    def test_TEST149_a_wall_only_frame_retires_the_prepared_pause_and_retries_later(self):
        self.source('price', prepared=True)
        self.wall_only()
        old_pause = self.pause
        self.frame(self.b)
        self.commit_result(self.old_result)
        retired = next(e for e in self.h.events() if e.command.id == old_pause.id)
        self.assertEqual((0, 3), (retired.begin_ns, retired.outcome))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.h.engine,
            old_pause.id, max(self.h.now, old_pause.not_before_ns), 1, 0, 1))
        self.assertEqual(self.root.job_id, self.q.cycle().job_id, 'not classified again at once')
        self.frame(self.b)
        fresh = self.q.cycle()
        self.assertEqual((self.root.job_id + 1, self.h.number, 1), (fresh.job_id, fresh.capture_id, fresh.pending))
        self.assertLessEqual(fresh.continuation_deadline_ns, self.root.continuation_deadline_ns)
        self.resubmitted_old_result_is_refused()
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))

    def negative_source(self):
        """The same price shop proved NEGATIVE (its left wall lit), the
        classification still running."""
        self.h, _, old, _ = self.p.armed(direction=1)
        self.q = cycle.NativeCycle094Tests(methodName='runTest')
        self.q.lib, self.q.h = self.lib, self.h
        self.h.ack(old)
        self.h.now = max(self.h.now + 2, old.target_ns + 100_000_000)
        self.a = native.Scene.from_buffer_copy(bytes(ring117.separate_price_scene()))
        self.a.signature[:] = goods.NativeGoodsUpView113Tests.source().signature
        offer.set_tile(self.a, 0, 0, 1)
        self.pixels = ring117.separate_chest_price_pixels()
        status, self.old_result = offer.normal_assess(self.ring, self.pixels, self.a)
        self.assertEqual((0, 3), (status, self.old_result.outcome))
        self.assertEqual(1, self.h.observe_actual(self.a))
        self.root = self.q.cycle()
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(self.h.engine,
            self.root.job_id, self.root.capture_id, self.root.prefix, self.h.now))
        self.counts = self.h.status().inputs, self.h.status().moves

    def test_TEST149_a_proved_negative_stands_on_a_shop_wall_reading(self):
        for point in ((-1, -2), (-1, 2)):
            with self.subTest(point=point):
                self.setUp()
                self.negative_source()
                b = native.Scene.from_buffer_copy(bytes(self.a))
                offer.set_tile(b, point[0], point[1], 2)  # The right wall newly lit.
                self.frame(b)
                self.commit_result(self.old_result)
                self.assertEqual((self.root.job_id, 0, 4, 3), (self.q.cycle().job_id, self.q.cycle().pending,
                                 self.q.cycle().state, self.q.cycle().outcome))
                self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))

    def test_TEST149_a_new_gold_outside_the_shop_still_classifies_the_latest_frame(self):
        self.negative_source()
        b = native.Scene.from_buffer_copy(bytes(self.a))
        offer.set_tile(b, 5, 3, 2)
        self.frame(b)
        self.commit_result(self.old_result)
        self.assertEqual((self.root.job_id + 1, 1), (self.q.cycle().job_id, self.q.cycle().pending))
        self.assertEqual(self.counts, (self.h.status().inputs, self.h.status().moves))


for _name in [n for n in dir(shop117.NativeFullCurrentData117Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(CurrentDataWall149Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
