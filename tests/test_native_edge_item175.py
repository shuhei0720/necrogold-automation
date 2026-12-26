"""TEST175 (TEST174 f984b105): the floor cell above goods just below the screen's last row.

On the device the shop lay below.  From the doorway the three goods stood one
row below the tile array's last row (their prices cut by the bottom edge), so
Perception protected the last row's cells above them and no ITEM was on the
array.  The judged picture read the floor cell above the rapier, half covered
by the flashing SHOP sign, as DIRT; the later pictures of the same still view
read it as FLOOR.  The one still-view cell rule (TEST149, TEST160) let a
protected cell change its terrain reading only beside an ITEM on the array, so
the decided step down waited 1.9 s for the judged reading to come back and the
run ended undecided.

Rule (FR-174-EDGE-ITEM, the hole that TEST160's FR-159-ITEM-NEIGHBOUR left):
Perception protects a cell only as an ITEM or as one of its 4 neighbours
(ng2_protect), so a protected cell at the array's edge with no ITEM beside it
on the array is the neighbour of an item just outside.  Its reading may change
among UNKNOWN, FLOOR, DIRT and STONE as that of any other item neighbour.

Unchanged: a cell that turns ITEM, GOLD or DOOR, a protection change, any
change in the 3x3 of the player and of the step's destination, and a protected
cell inside the array with no ITEM beside it (no picture gives that) are
changes of the view.

Generated entrances (TEST097, TEST172) on the product controller.  These are
not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_empty_walk172 as walk

OBSERVE_MORE, SEARCH, HELD = walk.OBSERVE_MORE, walk.SEARCH, walk.HELD
TERRAIN = ('unknown', 'floor', 'dirt', 'stone')
ABOVE_THE_RAPIER = (-3, 4)
#: One cell on each edge of the 23x10 array, and its neighbour outside.
EDGES = {'bottom': (-3, 4), 'top': (-3, -5), 'left': (-11, 2), 'right': (11, 2)}


def read(view, point, kind):
    if kind == 'unknown':
        view.tiles.pop(point, None)
    else:
        view.tiles[point] = kind


class NativeEdgeItem175Tests(unittest.TestCase):
    observe = walk.NativeEmptyWalk172Tests.observe
    at_the_door = walk.NativeEmptyWalk172Tests.at_the_door
    inside = walk.NativeEmptyWalk172Tests.inside
    not_released = walk.NativeEmptyWalk172Tests.not_released

    @classmethod
    def setUpClass(cls):
        walk.NativeEmptyWalk172Tests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        walk.NativeEmptyWalk172Tests.tearDownClass()

    setUp = walk.NativeEmptyWalk172Tests.setUp

    def judged(self, point, kind):
        """The doorway view of the device: no ITEM on the array, the cells beside the goods outside
        it protected, `point` read as `kind` in the judged picture; the judgement read nothing."""
        def goods_outside(view):
            view.tiles = {p: 'floor' if k == 'item' else k for p, k in view.tiles.items()}
            view.protected.clear()
            view.protected.add(point)
            read(view, point, kind)
        view, state = self.inside(change=goods_outside)
        self.assertEqual((OBSERVE_MORE, 0), (state.state, self.h.status().terminal), 'the walk is to go on')
        self.assertNotIn('item', view.tiles.values())
        return view, state

    def released(self, view, state):
        self.assertEqual((SEARCH, state.job_id, 0, 0),
                         (self.q.cycle().state, self.q.cycle().job_id, self.h.status().reason,
                          self.h.status().terminal), 'the same still view: the walk goes on')
        command = self.h.next_move(view)
        self.assertEqual((4, 4, 'floor'), (command.kind, command.direction, view.tiles[native.DIRS[4]]))
        self.h.ack(command)
        self.assertEqual((4, 2, 0), (self.h.status().inputs, self.h.status().moves, self.h.status().restarts))

    def test_f984b105_the_floor_above_an_item_below_the_last_row_does_not_hold_the_step(self):
        view, state = self.judged(ABOVE_THE_RAPIER, 'dirt')
        later = deepcopy(view)
        read(later, ABOVE_THE_RAPIER, 'floor')
        self.observe(later)
        self.released(later, state)

    def test_every_terrain_reading_on_every_edge_is_the_same_view(self):
        for edge, point in EDGES.items():
            for first in TERRAIN:
                for later in TERRAIN:
                    with self.subTest(edge=edge, judged=first, later=later):
                        self.setUp()
                        view, state = self.judged(point, first)
                        again = deepcopy(view)
                        read(again, point, later)
                        self.observe(again)
                        self.released(again, state)

    def test_an_item_a_gold_a_door_or_a_protection_change_is_a_changed_view(self):
        for edge, point in EDGES.items():
            for change in ('item', 'gold', 'door', 'no longer protected', 'newly protected'):
                with self.subTest(edge=edge, change=change):
                    self.setUp()
                    view, state = self.judged(point, 'dirt')
                    later = deepcopy(view)
                    if change == 'no longer protected':
                        read(later, point, 'floor')
                        later.protected.discard(point)
                    elif change == 'newly protected':
                        later.protected.add((point[0] + (0 if abs(point[0]) == 11 else 1),
                                             point[1] - (1 if abs(point[0]) == 11 else 0)))
                    else:
                        read(later, point, change)
                    self.observe(later)
                    expected = (OBSERVE_MORE, 1) if change in ('gold', 'door') else (HELD, 17)
                    self.assertEqual(expected, (self.q.cycle().state, self.h.status().reason),
                                     'a wall reading waits for the judged view; other goods end the run')
                    self.not_released()

    def test_a_protected_cell_inside_the_array_with_no_item_beside_it_is_a_changed_view(self):
        """One cell in from each edge every neighbour is on the array and none is an ITEM."""
        for point in ((-3, 3), (-3, -4), (-10, 2), (10, 2)):
            with self.subTest(point=point):
                self.setUp()
                view, state = self.judged(point, 'dirt')
                later = deepcopy(view)
                read(later, point, 'floor')
                self.observe(later)
                self.assertEqual(OBSERVE_MORE, self.q.cycle().state)
                self.not_released()
                self.observe(view)
                self.released(view, state)


if __name__ == '__main__':
    unittest.main()
