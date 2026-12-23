"""TEST165: a step that was made is recognised (two general rules of the step check).

TEST164 stopped twice with ``movement`` although the player had moved one
cell.

1. Lap 2 (9fb29766, the step UP of command 15).  The step was planned on the
   frame 196, taken while the camera was still settling from the step before
   it.  At the real shift 8 of its 18 textured blocks at most agreed with the
   frames after the input.  The frame 199, taken before the input as well,
   agreed with them at once.  Rule: the picture before the input is not only
   the one the step was planned on.  The newest still view accepted before
   BEGIN shows the same place, so a proof from either of the two is a proof;
   UNKNOWN from the older one does not outweigh it.

2. Lap 5 (ccf0d9e0, the step DOWN of command 17).  17 of 22 blocks and the
   tile map (2 of 53 cells differ) agreed on the step, but the destination
   had been read DIRT before the input: a torch flame was drawn over it.
   Rule: one cell's reading does not outweigh the camera.  When the blocks
   show the sent step, the walls and floors of the two views agree at that
   shift, and they refute that the camera stayed, the player entered the
   cell whatever wall it was read as.

The pictures are generated; the received images are checked with
tools/real_corpus.py (the labels for 9fb29766 and ccf0d9e0 in
tests/data/real_corpus_labels.json).
"""
import ctypes as C
import unittest

from tests import test_native_controller as native
from tests import test_native_dark_view_motion149 as dark
from tests import test_native_motion_cadence as cadence
from tests import test_native_motion_consensus142 as consensus
from tests import test_native_settled_move164 as settled
from tests import test_native_tile_registration154 as registration

UNKNOWN, MOVED, BLOCKED, DOOR_OPENED, TERRAIN_OPENED = 0, 1, 2, 3, 4
FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = 1, 2, 3, 4, 5, 6
DIRS = consensus.DIRS


class NativeMisreadDestination165Tests(consensus.NativeMotionConsensus142Tests):
    """Rule 2 in the navigation; the TEST142 cases run again beside it."""

    def pair(self, seed, direction, kind=FLOOR, rows=None, after_rows=None, protect=False):
        """A lit room with 6 of 12 textured blocks on the step (the block rule alone decides it, no earlier rule)."""
        dx, dy = DIRS[direction]
        world = settled.seen(seed)
        rows = dark.room(seed) if rows is None else rows
        before = dark.toward(dark.with_tiles(consensus.scene(world), rows), direction, kind)
        after = dark.with_tiles(consensus.scene(settled.later(world, direction, seed, settled.CHANGED[1:])),
                                registration.shift_rows(rows, -dx, -dy) if after_rows is None else after_rows)
        after.tiles[consensus.cell(0, 0)] = FLOOR
        if protect:
            before.protected_cells[consensus.cell(dx, dy)] = 1
        return before, after

    def test_TEST165_a_wall_reading_of_the_entered_cell_does_not_outweigh_the_camera(self):
        for direction in DIRS:
            for kind in (DIRT, STONE, DOOR, 0):
                with self.subTest(direction=direction, kind=kind):
                    self.assertEqual((MOVED,) + DIRS[direction],
                                     self.motion(*self.pair(1650 + direction, direction, kind), direction))

    def test_TEST165_goods_gold_and_protected_cells_are_never_entered(self):
        for direction in DIRS:
            for kind in (ITEM, GOLD):
                with self.subTest(direction=direction, kind=kind):
                    self.assertEqual(UNKNOWN, self.motion(*self.pair(1650 + direction, direction, kind), direction)[0])
            for kind in (DIRT, FLOOR):
                self.assertEqual(UNKNOWN, self.motion(
                    *self.pair(1650 + direction, direction, kind, protect=True), direction)[0])

    def test_TEST165_the_walls_and_floors_must_agree_with_the_step(self):
        """A picture that moved over a map that did not (or that cannot tell) keeps the wall reading."""
        for direction in DIRS:
            rows = dark.room(1650 + direction)
            with self.subTest(direction=direction, map='stayed'):
                self.assertEqual(UNKNOWN, self.motion(
                    *self.pair(1650 + direction, direction, DIRT, after_rows=rows), direction)[0])
            with self.subTest(direction=direction, map='uniform'):
                flat = ('.' * 23,) * 10
                self.assertEqual(UNKNOWN, self.motion(
                    *self.pair(1650 + direction, direction, DIRT, rows=flat, after_rows=flat), direction)[0])

    def test_TEST165_the_bound_on_differing_cells_is_a_tenth(self):
        direction = 4
        for spoiled, expected in ((0, MOVED), (30, UNKNOWN)):
            with self.subTest(spoiled=spoiled):
                before, after = self.pair(1654, direction, DIRT)
                changed = 0
                for index in range(230):
                    if changed < spoiled and after.tiles[index] in (FLOOR, DIRT) and index != consensus.cell(0, 0):
                        after.tiles[index] = DIRT if after.tiles[index] == FLOOR else FLOOR
                        changed += 1
                self.assertEqual(spoiled, changed)
                self.assertEqual(expected, self.motion(before, after, direction)[0])

    def test_TEST165_no_step_and_another_step_are_not_the_sent_step(self):
        for direction in DIRS:
            before, _ = self.pair(1650 + direction, direction, DIRT)
            self.assertNotEqual(MOVED, self.motion(before, before, direction)[0])
            for actual in DIRS:
                if actual != direction:
                    before, after = self.pair(1650 + direction, actual, FLOOR)
                    dark.toward(before, direction, DIRT)
                    self.assertNotEqual(MOVED, self.motion(before, after, direction)[0], (direction, actual))


class SecondView165Tests(unittest.TestCase):
    """Rule 1 in the controller's step check."""
    F = cadence.NativeMotionCadenceTests
    setUpClass = classmethod(F.setUpClass.__func__)
    tearDownClass = classmethod(F.tearDownClass.__func__)
    setUp, scene, observe, observe_actual, tick = F.setUp, F.scene, F.observe, F.observe_actual, F.tick
    status, events, motion_wait, recovery, ack = F.status, F.events, F.motion_wait, F.recovery, F.ack
    fit, next_move, fresh_engine, frame = F.fit, F.next_move, F.fresh_engine, F.frame

    UNSETTLED = 1771     # The picture the step was planned on: the same tiles, other pixels.

    def step(self, newest):
        """A step planned on an unsettled picture; ``newest`` is the signature seen before the input, if any."""
        world = settled.corridor()
        clear = bytes(world.signature)
        world.signature = bytes(settled.seen(self.UNSETTLED))
        before = self.fit(world)
        command = self.next_move()
        self.assertEqual(3, command.direction)
        planned = self.status().last_capture_id
        if newest is not None:
            again = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), newest(clear))
            self.assertEqual(1, self.frame(again, self.now + 1))
            self.assertGreater(self.status().last_capture_id, planned)
            self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id),
                             'the step planned on the older picture stays reserved')
        self.assertEqual(planned, command.source_capture_id)
        self.ack(command)
        after = native.translated(before, 3)
        after.signature = bytes(consensus.shifted(bytearray(clear), 0, 9))
        return before, after, clear, command, max(self.now + 2, command.target_ns + 80_000_000)

    def looks(self, scene, start):
        """The seven looks before the last one: the first picture alone decides, as before."""
        for look in range(7):
            self.frame(scene, start + look * (cadence.PERIOD // 8))
            self.assertEqual((look + 1, 0, 0, 0, 3), (self.motion_wait().attempts, self.motion_wait().last_motion,
                             self.status().moves, self.status().reason, self.status().input_state))

    def test_TEST165_the_newest_picture_before_the_input_proves_the_step(self):
        before, after, clear, command, start = self.step(lambda clear: clear)
        self.looks(after, start)
        self.frame(after, start + cadence.PERIOD)
        self.assertEqual((8, 1, 1, 0, 0, 0, -1),
            (self.motion_wait().attempts, self.motion_wait().last_motion, self.status().moves, self.status().reason,
             self.status().input_state, self.status().x, self.status().y))
        self.assertEqual(1, len([e for e in self.events() if e.command.kind == 4]), 'one input, one step')

    def test_TEST165_without_a_newer_picture_the_check_is_unchanged(self):
        before, after, clear, command, start = self.step(None)
        for look in range(7):
            self.frame(after, start + look * (cadence.PERIOD // 8))
        self.assertEqual((7, 0, 0, 3), (self.motion_wait().attempts, self.motion_wait().last_motion,
                                        self.status().reason, self.status().input_state))
        self.frame(after, start + cadence.PERIOD)
        self.assertEqual((8, 0, 10), (self.motion_wait().attempts, self.status().moves, self.status().reason))

    def test_TEST165_a_view_that_stayed_is_not_credited_and_never_retried(self):
        """The newer picture may show that nothing moved: that is no proof of the step and adds no input."""
        before, after, clear, command, start = self.step(lambda clear: clear)
        stayed = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), clear)
        for look in range(7):
            self.frame(stayed, start + look * (cadence.PERIOD // 8))
            self.assertEqual((0, 0, 3), (self.motion_wait().last_motion, self.status().moves, self.status().input_state))
        self.frame(stayed, start + cadence.PERIOD)
        self.assertEqual((8, 0, 10), (self.motion_wait().attempts, self.status().moves, self.status().reason))
        self.assertEqual(1, len([e for e in self.events() if e.command.kind == 4]))

    def test_TEST165_a_step_in_another_direction_is_not_credited(self):
        before, after, clear, command, start = self.step(lambda clear: clear)
        aside = native.translated(before, 1)
        aside.signature = bytes(consensus.shifted(bytearray(clear), 9, 0))
        for look in range(7):
            self.frame(aside, start + look * (cadence.PERIOD // 8))
        self.frame(aside, start + cadence.PERIOD)
        self.assertEqual((0, 10), (self.status().moves, self.status().reason))

    def test_TEST165_an_opened_door_is_proved_by_the_newer_picture_too(self):
        clear = bytes(settled.seen(1711))
        before = native.textured({(0, 0): 'floor', (0, -1): 'door', (-1, -1): 'gold', (1, -1): 'gold', (0, -2): 'floor'})
        before.signature = bytes(settled.seen(self.UNSETTLED))
        self.fit(before)
        command = self.next_move()
        self.assertEqual(3, command.direction)
        again = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), clear)
        self.assertEqual(1, self.frame(again, self.now + 1))
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        self.ack(command)
        opened = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), clear)
        opened.tiles[(0, -1)] = 'floor'
        start = max(self.now + 2, command.target_ns + 80_000_000)
        self.looks(opened, start)
        self.frame(opened, start + cadence.PERIOD)
        self.assertEqual((DOOR_OPENED, 1, 0, 0), (self.motion_wait().last_motion, self.status().door_changes,
                                                  self.status().moves, self.status().reason))

    def test_TEST165_the_picture_of_an_earlier_step_proves_nothing(self):
        """The second step runs into something: against the first step's picture that would look like one cell moved."""
        before, after, clear, command, start = self.step(lambda clear: clear)
        self.looks(after, start)
        self.frame(after, start + cadence.PERIOD)
        self.assertEqual((1, 0), (self.status().moves, self.status().reason))
        moved = bytes(after.signature)
        after.signature = bytes(settled.seen(self.UNSETTLED))
        second = None
        for _ in range(12):
            self.frame(after, self.now + 40_000_000)
            ready, second = self.tick()
            if ready:
                break
        self.assertEqual((4, 3), (second.kind, second.direction))
        self.assertNotEqual(command.id, second.id)
        self.assertEqual(self.status().last_capture_id, second.source_capture_id, 'no newer picture')
        self.ack(second)
        after.signature = moved
        start = max(self.now + 2, second.target_ns + 80_000_000)
        for look in range(7):
            self.frame(after, start + look * (cadence.PERIOD // 8))
        self.frame(after, start + cadence.PERIOD)
        self.assertEqual((8, 1, 10), (self.motion_wait().attempts, self.status().moves, self.status().reason))

    def test_TEST165_a_dug_wall_is_proved_by_the_newer_picture_too(self):
        clear = bytes(settled.seen(1711))
        before = native.textured({(0, 0): 'floor', (0, -1): 'dirt', (-1, -1): 'gold', (1, -1): 'gold', (0, -2): 'floor'})
        before.signature = bytes(settled.seen(self.UNSETTLED))
        self.fit(before)
        command = self.next_move()
        self.assertEqual(3, command.direction)
        again = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), clear)
        self.assertEqual(1, self.frame(again, self.now + 1))
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        self.ack(command)
        dug = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), clear)
        dug.tiles[(0, -1)] = 'floor'
        start = max(self.now + 2, command.target_ns + 80_000_000)
        self.looks(dug, start)
        self.frame(dug, start + cadence.PERIOD)
        self.assertEqual((TERRAIN_OPENED, 1, 0, 0), (self.motion_wait().last_motion, self.status().terrain_changes,
                                                     self.status().moves, self.status().reason))


if __name__ == '__main__':
    unittest.main()
