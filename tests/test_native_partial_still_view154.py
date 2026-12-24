"""TEST154: the partial-goods observation uses the one still-view cell rule.

TEST153 lap 6 (f18f3d60): the player stood below an opened wooden shop door,
the goods row at the top partly lit (PARTIAL: two of the three items). The
anchor read the torch-lit wall cell (1,-2), beside the step's destination,
as a DOOR; the next frames read it as GOLD. The partial relation
(cycle_partial_quiet_cell) still used its own list of cell changes from
before TEST149, which knows no wall reading, so the observation ended with
SCREEN (call 1703).

General rule (FR-154-PARTIAL-STILL-VIEW): the partial relation accepts every
cell the one still-view cell rule (TEST149, still_view_cell_in) accepts; the
old list's far terrain cases are all inside that rule, and only the
GOLD-shielded diagonal (TEST097) stays as its own premise-bound case. A
partial row shows too little of the shop for the 7-wide box of
ng2_shop_box. A shop is 7 cells wide with GOLD side walls (TEST149), so when
the GOLD and ITEM cells span less than that and only one end column holds
GOLD, that column is a side wall and the shop reaches 6 cells from it
towards the other end; its wall cells are the shop's wall as in a full view.

The procedural opening is TEST097's (UP entrance, GOLD at (+-1,-1), the
shield at (1,-2)), with lap 6's partial row added: ITEM cells (-3..1,-4)
with their protected cross and the right wall's GOLD at (1,-3) and (1,-5).
These responses are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_partial_entry097 as entry
from tests.native_layers import without_doorway_first, without_still_frame

ITEMS = {(x, -4): 'item' for x in range(-3, 2)}
HALO = frozenset({(x, y) for x in range(-3, 2) for y in (-5, -4, -3)} | {(-4, -4), (2, -4)})
LAP6 = {(1, -3): 'gold', (1, -5): 'gold', **ITEMS}


@without_doorway_first('test_TEST154_a_lost_gold_the_destination_or_gold_outside_the_shop_still_stops',
                       'test_TEST154_without_a_side_wall_there_is_no_partial_shop',
                       'test_review_a_door_bracket_gold_is_not_a_side_wall',
                       'test_review_the_partial_box_refuses_what_the_full_box_refuses')
@without_still_frame
class NativePartialStillView154Tests(unittest.TestCase):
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

    def pending(self, initial='door', row=True, extra=None):
        tiles = dict(LAP6) if row else {}
        tiles.update(extra or {})
        terrain, _ = self.p.pending(direction=3, side=1, initial=initial, extra=tiles,
                                    protected=HALO if row else ())
        self.assertEqual(initial, terrain.tiles[(1, -2)])
        return terrain

    def later(self, terrain, changes):
        latest = deepcopy(terrain)
        latest.tiles.update(changes)
        return latest

    def test_TEST154_lap6_a_wall_read_as_a_door_then_as_gold_keeps_the_observation(self):
        terrain = self.pending()
        original = self.q.cycle()
        self.p.observe(self.later(terrain, {(1, -2): 'gold'}))
        self.p.continued(original)

    def test_TEST154_other_wall_readings_of_the_partial_shop_keep_the_observation(self):
        for changes in ({(1, -2): 'dirt'}, {(1, -2): 'stone'}, {(1, -2): 'unknown'}):
            with self.subTest(changes=changes):
                self.setUp()
                terrain = self.pending()
                original = self.q.cycle()
                self.p.observe(self.later(terrain, changes))
                self.p.continued(original)

    def test_TEST154_far_terrain_is_the_same_view(self):
        """A far FLOOR->DIRT was not in the old list; the one rule keeps it."""
        terrain = self.pending(extra={(-1, 2): 'floor', (6, 1): 'stone'})
        original = self.q.cycle()
        self.p.observe(self.later(terrain, {(-1, 2): 'dirt', (6, 1): 'unknown'}))
        self.p.continued(original)

    def test_TEST154_a_lost_gold_the_destination_or_gold_outside_the_shop_still_stops(self):
        for changes in ({(1, -3): 'door'}, {(-1, -1): 'dirt'}, {(0, -1): 'gold'},
                        {(5, -2): 'gold'}, {(-1, 0): 'dirt'}):
            with self.subTest(changes=changes):
                self.setUp()
                terrain = self.pending()
                self.p.observe(self.later(terrain, changes))
                self.p.rejected()

    def test_TEST154_without_a_side_wall_there_is_no_partial_shop(self):
        """Both end columns GOLD (the door's bracket only): no box, so the
        DOOR->GOLD reading beside the destination is not a wall reading."""
        terrain = self.pending(row=False)
        self.p.observe(self.later(terrain, {(1, -2): 'gold'}))
        self.p.rejected()

    # --- review P1-3 and P2-1: the partial box's own refusals ---------------
    def test_review_the_partial_box_refuses_what_the_full_box_refuses(self):
        """No partial shop, so the DOOR->GOLD reading beside the destination
        is not a wall reading: both end columns hold side-wall GOLD (the far
        one is then also strictly inside the box), GOLD strictly inside, or
        the span is wider than a shop."""
        for extra in ({(-3, -3): 'gold'}, {(-2, -3): 'gold'}, {(-6, -5): 'gold'}):
            with self.subTest(extra=extra):
                self.setUp()
                terrain = self.pending(extra=extra)
                self.p.observe(self.later(terrain, {(1, -2): 'gold'}))
                self.p.rejected()

    def test_review_a_door_bracket_gold_is_not_a_side_wall(self):
        """Review P2-1: the end column's only GOLD is the door's bracket in
        the bottom row. A side wall has GOLD on a row between the top and
        bottom rows (lap 6: (1,-3))."""
        terrain = self.pending(extra={(1, -3): 'floor', (1, -5): 'floor'})
        self.p.observe(self.later(terrain, {(1, -2): 'gold'}))
        self.p.rejected()

    def test_review_the_top_row_is_a_wall_only_with_three_gold(self):
        """A far top-row cell inside the box changing from STONE to DOOR is a
        wall reading only when that row holds three GOLD cells."""
        cases = (({}, False), ({(-2, -5): 'gold', (0, -5): 'gold'}, True))
        for extra, kept in cases:
            with self.subTest(top=sorted(extra), kept=kept):
                self.setUp()
                terrain = self.pending(extra={(-4, -5): 'stone', **extra})
                original = self.q.cycle()
                self.p.observe(self.later(terrain, {(-4, -5): 'door'}))
                if kept:
                    self.p.continued(original)
                else:
                    self.p.rejected()


if __name__ == '__main__':
    unittest.main()
