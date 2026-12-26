"""TEST160: two more readings that are the same still view.

TEST159 (build 5044) stopped three times with SCREEN while the player stood
still: one frame read one cell differently, and the goods and every other
cell were the same as the anchor's.

1. FR-159-ITEM-NEIGHBOUR. Lap 1 (da867cbe, call 1321): the upper route had
   reserved its next step; a beat bar at the bottom of the screen crossed the
   price cell under the dagger, (-4,4) FLOOR -> UNKNOWN. Lap 4 (da9e919e,
   call 1916): the partial goods observation below an opened bottom door; the
   cut top row above the items, (1,-5) UNKNOWN -> DIRT. Both cells are
   protected only as the 4-neighbour of an ITEM cell (Perception's
   protection is each ITEM cell and its 4 neighbours), and the one
   still-view cell rule (FR-149-STILL-VIEW) refused every change of a
   protected cell. Rule: a protected cell that is no ITEM in either frame,
   whose 4-neighbour is an ITEM in both frames, and that is outside the 3x3
   of the player and of the step's destination, may change between
   UNKNOWN, FLOOR, DIRT and STONE. An ITEM cell's change, a protected cell
   turning GOLD or DOOR, a protected cell with no ITEM beside it on screen
   and a protection change still refuse, and so does any change near the
   player or the destination. (TEST175: an edge cell protected by an item just
   outside the tile array is such a neighbour too.)
2. FR-159-PASSED-DOOR. Lap 2 (5706366f, call 1262): the player had opened
   the door at the top of the shop's right wall, walked through it and one
   cell into the shop, and the upper route had reserved a step DOWN. The
   passed door cell (1,0), beside the player, read DOOR on the anchor and
   FLOOR later (a wall torch's flame below it). An opened door's cell is
   floor and an iron door closes once passed (the user, 2026-12-13/15), so a
   cell the player has stood on in this level may read DOOR or FLOOR. Rule:
   such a cell's change between DOOR and FLOOR is the same view, also beside
   the player; the player's own cell and the step's destination keep
   refusing, and so does any other reading of it.

Procedural Scenes and public Controller calls, on the harnesses of the
upper route (TEST125), the partial goods (TEST154) and the FULL observation
(TEST101). The device traces are replayed outside the repository. Passing
this file is not iPhone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_one_press151 as one_press
from tests import test_native_partial_still_view154 as partial
from tests import test_native_still_view149 as still
from tests.native_layers import without_doorway_first, without_doorway_wait, without_still_frame
from tests.native_layers import without_unsent_replan


def other_terrain(kind):
    """A different terrain reading of a cell (None is UNKNOWN)."""
    return {None: 'dirt', 'floor': 'unknown', 'dirt': 'floor', 'stone': 'dirt'}[kind]


def drop_inherited(cls, base):
    for name in [n for n in dir(base) if n.startswith('test_')]:
        if not name.startswith('test_TEST160'):
            setattr(cls, name, None)


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST160_an_item_cell_structure_or_protection_change_still_stops')
@without_still_frame
class UpperNeighbour160Tests(still.UpperAfterRebind149Tests):
    """Lap 1: the upper route's reserved step after its single rebind. The
    items are the bottom row (0..-6,4); the step is LEFT, to (-1,0)."""

    NEIGHBOUR = (-4, 3)  # Above the ITEM (-4,4), as lap 1's price cell below its item.

    def changed(self, first, point, kind):
        second = deepcopy(first)
        if kind == 'unknown':
            second.tiles.pop(point, None)
        else:
            second.tiles[point] = kind
        self.assertNotEqual(first.tiles.get(point), second.tiles.get(point))
        return second

    def test_TEST160_lap1_an_item_neighbour_reading_keeps_and_sends_the_step(self):
        first, bound, command = self.reserved()
        point = self.NEIGHBOUR
        self.assertIn(point, first.protected)
        self.assertNotEqual('item', first.tiles.get(point))
        self.assertEqual('item', first.tiles[(-4, 4)])
        second = self.changed(first, point, other_terrain(first.tiles.get(point)))
        self.t.frame(second)
        status, current = self.h.status(), self.t.q.cycle()
        self.assertEqual((0, False), (status.terminal, status.reason == 17),
                         'an item neighbour read through an overlay does not stop the hold')
        self.assertEqual((bound.job_id, bound.capture_id, 0, 1),
                         (current.job_id, current.capture_id, current.pending, status.input_state),
                         'the reserved step stays reserved')
        self.assertEqual((1, 0, 2), still.send(self, self.h, self.lib, command,
                                               lambda advance: self.t.frame(second, advance)),
                         'the send check uses the same rule')

    def test_TEST160_each_terrain_reading_of_an_item_neighbour_is_the_same_view(self):
        for kind in ('unknown', 'floor', 'dirt', 'stone'):
            with self.subTest(kind=kind):
                self.setUp()
                first, bound, command = self.reserved()
                if first.tiles.get(self.NEIGHBOUR, 'unknown') == kind:
                    continue
                self.t.frame(self.changed(first, self.NEIGHBOUR, kind))
                self.assertEqual((0, 1), (self.h.status().reason, self.h.status().input_state), kind)

    def test_TEST160_an_item_cell_structure_or_protection_change_still_stops(self):
        for fault in ('item', 'gold', 'door', 'protection'):
            with self.subTest(fault=fault):
                self.setUp()
                first, bound, command = self.reserved()
                if fault == 'item':  # The ITEM cell itself is no neighbour reading.
                    second = self.changed(first, (-4, 4), 'floor')
                elif fault == 'protection':
                    second = self.changed(first, self.NEIGHBOUR, other_terrain(first.tiles.get(self.NEIGHBOUR)))
                    second.protected.discard(self.NEIGHBOUR)
                else:
                    second = self.changed(first, self.NEIGHBOUR, fault)
                self.t.frame(second)
                self.assertEqual(17, self.h.status().reason, fault)


drop_inherited(UpperNeighbour160Tests, still.UpperAfterRebind149Tests)


# TEST164: these show their rule's guard by the stop of the judgement wait below a
# just-opened door, which the product replaces by the doorway step (tests/native_layers.py).
@without_doorway_first('test_TEST160_protection_with_no_item_beside_it_on_screen_still_stops',
                       'test_TEST160_an_item_cell_or_structure_in_the_halo_still_stops')
@without_doorway_wait('test_TEST160_an_item_cell_or_structure_in_the_halo_still_stops')
@without_still_frame
class PartialNeighbour160Tests(partial.NativePartialStillView154Tests):
    """Lap 4: the partial goods observation below an opened door, the items
    in the row (-3..1,-4) and the cut top row (-5) above them protected."""

    def test_TEST160_lap4_the_cut_top_row_above_an_item_keeps_the_observation(self):
        for changes in ({(-1, -5): 'dirt'}, {(-1, -5): 'stone'}, {(-2, -5): 'floor'},
                        {(-3, -5): 'stone'}):
            with self.subTest(changes=changes):
                self.setUp()
                terrain = self.pending()
                point = next(iter(changes))
                self.assertIn(point, partial.HALO)
                self.assertNotIn(point, terrain.tiles, 'lap 4: the anchor read UNKNOWN')
                original = self.q.cycle()
                self.p.observe(self.later(terrain, changes))
                self.p.continued(original)

    def test_TEST160_the_item_row_end_and_the_price_row_are_neighbours_too(self):
        for changes in ({(-4, -4): 'dirt'}, {(-1, -3): 'unknown'}):
            with self.subTest(changes=changes):
                self.setUp()
                terrain = self.pending(extra={(-4, -4): 'floor', (-1, -3): 'floor'})
                original = self.q.cycle()
                self.p.observe(self.later(terrain, changes))
                self.p.continued(original)

    def test_TEST160_an_item_cell_or_structure_in_the_halo_still_stops(self):
        for changes in ({(-1, -4): 'unknown'}, {(-1, -4): 'dirt'}, {(-1, -5): 'gold'},
                        {(-1, -5): 'door'}):
            with self.subTest(changes=changes):
                self.setUp()
                terrain = self.pending()
                self.p.observe(self.later(terrain, changes))
                self.p.rejected()

    def test_TEST160_protection_with_no_item_beside_it_on_screen_still_stops(self):
        """A protected cell inside the array with no ITEM beside it is no
        item's neighbour.  (Until TEST175 this test used the edge cell (6,-5):
        such a cell is the neighbour of an item just outside the array, and
        its reading is now the same view, tests/test_native_edge_item175.py.)"""
        terrain, _ = self.p.pending(direction=3, side=1, initial='door',
                                    extra={**partial.LAP6, (6, -3): 'stone'},
                                    protected=partial.HALO | {(6, -3)})
        self.p.observe(self.later(terrain, {(6, -3): 'dirt'}))
        self.p.rejected()


drop_inherited(PartialNeighbour160Tests, partial.NativePartialStillView154Tests)


@without_still_frame
class FullNear160Tests(still.FullSend149Tests):
    """The FULL observation step LEFT, to (-1,0). The items are (-4..-2,-2)
    and their cross is protected; (-2,-1) is inside the destination's 3x3."""

    def test_TEST160_a_far_item_neighbour_in_the_full_observation_is_sent(self):
        for changes in ({(-3, -3): 'dirt'}, {(-4, -1): 'stone'}, {(-5, -2): 'unknown'}):
            with self.subTest(changes=changes):
                self.setUp()
                source, old, state, moves = self.admitted()
                point = next(iter(changes))
                self.assertIn(point, source.protected)
                self.assertNotEqual('item', source.tiles.get(point))
                far = self.far(source, changes)
                if changes[point] == 'unknown':
                    far.tiles.pop(point)
                self.h.now += 10_000_000
                self.h.observe_actual(self.h.scene(2, 2, far, beat=True))
                status, current = self.h.status(), self.q.cycle()
                self.assertEqual((0, 0, state.job_id), (status.terminal, status.reason, current.job_id),
                                 'the same view: no stop and no new job')
                command = self.h.next_move(far)
                self.assertEqual((4, 1), (command.kind, command.direction))

                def frame(advance):
                    self.h.now += advance
                    self.h.observe_actual(self.h.scene(2, 2, far, beat=True))
                self.assertEqual((1, 0, 2), still.send(self, self.h, self.lib, command, frame))

    def test_TEST160_a_protected_neighbour_near_the_destination_still_stops(self):
        source, old, state, moves = self.admitted()
        self.assertIn((-2, -1), source.protected)
        self.assertEqual('item', source.tiles[(-2, -2)])
        self.h.now += 10_000_000
        self.h.observe_actual(self.h.scene(2, 2, self.far(source, {(-2, -1): 'dirt'}), beat=True))
        self.assertEqual(17, self.h.status().reason, 'near the destination: not the same view')
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind == 4, 'no observation MOVE')


drop_inherited(FullNear160Tests, still.FullSend149Tests)


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST160_the_cell_above_after_a_step_down_is_a_passed_cell',
    'test_TEST160_the_player_cell_the_destination_an_unvisited_cell_or_another_reading_still_stops')
@without_still_frame
class PassedDoor160Tests(still.UpperAfterRebind149Tests):
    """Lap 2: after H1 (into the opened doorway) and H2 (one cell further
    LEFT), the single rebind binds a frame that reads the passed door cell
    (1,0) as DOOR, as lap 2's capture 140, and the route reserves its step
    DOWN. (1,0) is in the shop's right wall: the wall rule (FR-149-SHOP-WALL)
    keeps a wall cell read as FLOOR and later as a wall, not a wall reading
    that later reads FLOOR."""

    def after_H2(self):
        source, world, state = self.classified_H1()
        self.t.frame(source)
        command = self.t.ticket(source)
        self.assertEqual(1, command.direction, 'H2')
        self.t.ack(command, source)
        source = native.translated(source, 1)
        source.tiles[(0, 1)] = 'floor'
        source.protected = self.t.cross({p for p, kind in source.tiles.items() if kind == 'item'})
        self.h.observe_actual(self.h.scene(2, 2, source, beat=True))
        event = self.h.events()[-1]
        self.assertEqual((1, -1, 0), (event.motion, event.dx, event.dy))
        self.p.safe_current(source)
        self.assertEqual(('floor', 'floor', 'floor'),
                         tuple(source.tiles.get((x, 0)) for x in (0, 1, 2)),
                         'the player, the passed door cell and the cell before H1')
        door = deepcopy(source)
        door.tiles[(1, 0)] = 'door'
        job = self.t.q.cycle().job_id
        self.t.frame(door)
        self.assertEqual((job + 1, 1), (self.t.q.cycle().job_id, self.t.q.cycle().pending),
                         'the single rebind (TEST125) binds the DOOR reading')
        self.p.safe_current(door)
        down = self.t.ticket(door)
        self.assertEqual(4, down.direction)
        self.assertEqual(1, self.h.status().input_state)
        return door, source, down

    def held(self, frame):
        self.t.frame(frame)
        status = self.h.status()
        return status.terminal, status.reason, status.input_state

    def test_TEST160_lap2_the_passed_door_cell_read_as_floor_keeps_and_sends_the_step(self):
        door, opened, down = self.after_H2()
        self.assertEqual((0, 0, 1), self.held(opened), 'a passed door cell may read open')
        self.assertEqual((1, 0, 2), still.send(self, self.h, self.lib, down,
                                               lambda advance: self.t.frame(opened, advance)))

    def test_TEST160_door_floor_door_is_the_same_view(self):
        door, opened, down = self.after_H2()
        for frame in (opened, door, opened):
            self.assertEqual((0, 0, 1), self.held(frame))

    def test_TEST160_a_visited_cell_outside_the_wall_may_read_door_too(self):
        """The cell before H1 (2,0), outside the shop: the same rule for any
        cell the player has stood on in this level."""
        door, opened, down = self.after_H2()
        closed = deepcopy(door)
        closed.tiles[(2, 0)] = 'door'
        self.assertEqual((0, 0, 1), self.held(closed))

    def test_TEST160_the_player_cell_the_destination_an_unvisited_cell_or_another_reading_still_stops(self):
        for point, kind in (((0, 0), 'door'), ((0, 1), 'door'), ((-1, 0), 'door'),
                            ((-1, 1), 'door'), ((2, 0), 'gold'), ((1, 0), 'item')):
            with self.subTest(point=point, kind=kind):
                self.setUp()
                door, opened, down = self.after_H2()
                changed = deepcopy(door)
                self.assertNotEqual(kind, changed.tiles.get(point))
                changed.tiles[point] = kind
                self.assertEqual(17, self.held(changed)[1], (point, kind))

    def after_D1(self):
        """D1, the reserved step DOWN, then the rebind after it binds a
        frame that reads the cell the player left, now (0,-1), as DOOR."""
        door, opened, down = self.after_H2()
        self.t.ack(down, door)
        source = native.translated(door, 4)
        source.tiles[(0, 1)] = 'floor'
        source.tiles[(2, 1)] = 'floor'  # Never stood on; its mirror (2,-1) was, before H1.
        source.protected = self.t.cross({p for p, kind in source.tiles.items() if kind == 'item'})
        self.h.observe_actual(self.h.scene(2, 2, source, beat=True))
        event = self.h.events()[-1]
        self.assertEqual((1, 0, 1), (event.motion, event.dx, event.dy))
        self.p.safe_current(source)
        self.assertEqual(('floor', 'door', 'floor', 'floor'),
                         tuple(source.tiles.get(p) for p in ((0, -1), (1, -1), (0, 0), (2, 1))))
        left = deepcopy(source)
        left.tiles[(0, -1)] = 'door'
        job = self.t.q.cycle().job_id
        self.t.frame(left)
        self.assertEqual((job + 1, 1), (self.t.q.cycle().job_id, self.t.q.cycle().pending))
        self.p.safe_current(left)
        command = self.t.ticket(left)
        self.assertEqual(1, self.h.status().input_state)
        return left, source, command

    def test_TEST160_the_cell_above_after_a_step_down_is_a_passed_cell(self):
        """Review P1-1: the visited cell is found by the player's world
        position on both axes; the cell below, never stood on, still stops."""
        left, source, command = self.after_D1()
        self.assertEqual((0, 0, 1), self.held(source), 'the cell left above reads FLOOR again')
        self.assertEqual(4, command.direction)
        below = deepcopy(left)
        below.tiles[(2, 1)] = 'door'
        self.assertEqual(17, self.held(below)[1], 'a cell below that the player never stood on')


drop_inherited(PassedDoor160Tests, still.UpperAfterRebind149Tests)


class OnePressNeighbour160Tests(one_press.OnePress151Tests):
    """The TEST079/TEST151 press toward a gate with the remote protected
    cell beside an ITEM (armed: (8,2) and (9,2), one row lower after the
    first step): before TEST160 its DIRT reading refused the
    ticket (test_native_one_press151 and test_native_dirt_ticket079 now
    check its DOOR reading instead)."""

    def test_TEST160_the_press_keeps_through_a_far_item_neighbour_reading(self):
        for target_kind in ('dirt', 'floor'):
            for kind in ('dirt', 'stone', 'unknown'):
                with self.subTest(target_kind=target_kind, kind=kind):
                    self.fresh_engine()
                    terrain, command = self.armed(3, target_kind=target_kind, protected_remote=True)
                    (point,) = terrain.protected  # (8,2) before the first step, (8,3) after it
                    item = (point[0] + 1, point[1])
                    self.assertEqual(('floor', 'item'), (terrain.tiles[point], terrain.tiles[item]))
                    changed = self.drift(terrain)
                    if kind == 'unknown':
                        changed.tiles.pop(point)
                    else:
                        changed.tiles[point] = kind
                    old = self.status()
                    self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                    self.assertTrue(self.kept(command), 'the same press keeps its ticket')
                    self.ack(command)
                    self.assertEqual(command.not_before_ns, self.events()[-1].begin_ns)
                    if target_kind == 'floor':
                        self.observed_result(command, native.translated(changed, 3))
                        self.assertEqual((0, old.inputs + 1, old.moves + 1),
                                         (self.status().reason, self.status().inputs, self.status().moves))
                    else:
                        self.assertEqual((0, old.inputs + 1), (self.status().reason, self.status().inputs))

    def test_TEST160_a_protected_cell_with_no_item_beside_it_still_refuses(self):
        """Review P2-1: the same remote protected cell with no ITEM beside
        it: its DIRT reading is a change, as before TEST160."""
        fit = self.fit

        def no_item(terrain):
            del terrain.tiles[(9, 2)]
            return fit(terrain)
        for target_kind in ('dirt', 'floor'):
            with self.subTest(target_kind=target_kind):
                self.fresh_engine()
                self.fit = no_item
                terrain, command = self.armed(3, target_kind=target_kind, protected_remote=True)
                (point,) = terrain.protected
                self.assertNotIn('item', terrain.tiles.values())
                changed = self.drift(terrain)
                changed.tiles[point] = 'dirt'
                self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                self.refused(command)


drop_inherited(OnePressNeighbour160Tests, one_press.OnePress151Tests)


if __name__ == '__main__':
    unittest.main()
