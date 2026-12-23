"""TEST164: a one-tile move seen on a settled view where much of the picture changed in place.

TEST163 lap 1 (82e9c2f7, the third step UP, frames 136 -> 144..) stopped with
``movement`` although the player had moved one cell up.  Of the 20 blocks of
the play area that had detail at that shift, 8 agreed and 12 had changed in
place: the description of the floor was fading out over the picture and
enemies had moved.  No other shift had a comparable vote and the perceived
tile map registered at the move, but the TEST142 rule asks that half of all
textured blocks agree.

For no shift TEST150 already counts the half among the blocks that match at
some shift, because a block that matches nowhere shows neither a still nor a
moved camera.  It kept the stricter count for a move because the camera may
be between two pixels (every block then matches a little less).  General rule
(TEST164): on the last look of the step check, a full beat after the first,
the camera has settled; the half is then counted the same way for the move,
where at least four blocks agree and the tile map registers at it.  Every
other bound is unchanged, and earlier looks use the strict count.

The pictures are generated; the received images are checked with
tools/real_corpus.py (the label for 82e9c2f7 in
tests/data/real_corpus_labels.json).
"""
import ctypes as C
from pathlib import Path
import unittest

from tests import test_native_controller as native
from tests import test_native_dark_view_motion149 as dark
from tests import test_native_motion_cadence as cadence
from tests import test_native_motion_consensus142 as consensus
from tests import test_native_tile_registration154 as registration

nav = native.nav
UNKNOWN, MOVED, BLOCKED = 0, 1, 2
DIRS = consensus.DIRS
W = consensus.W

# Vote windows of the block grid (x 40..178, y 20..78 in steps of 9) on both
# sides of the player, two apart in both directions so that a window moved by
# one tile meets no other and stays clear of the player's mask.
GRID = [(x, y) for y in (29, 47, 65) for x in (49, 67, 148, 166)]
AGREE = [(49, 29), (148, 29), (67, 47), (166, 47), (49, 65)]
CHANGED = [at for at in GRID if at not in AGREE]


def seen(seed, agree=AGREE, changed=CHANGED):
    return dark.dark_view(seed, tuple(agree) + tuple(changed))


def later(before, direction, seed, changed=CHANGED, amount=9):
    """The picture after a camera move of ``amount`` pixels; the changed windows show other content there."""
    dx, dy = DIRS[direction]
    out = consensus.shifted(before, -dx * amount, -dy * amount)
    return dark.fill(out, [(x - dx * amount, y - dy * amount) for x, y in changed], seed + 5000)


class NativeSettledMove164Tests(consensus.NativeMotionConsensus142Tests):
    """The navigation rule; the TEST142 cases run again beside it."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lib in cls.libraries.values():
            lib.ng2_motion_settled.argtypes = lib.ng2_motion.argtypes
            lib.ng2_motion_settled.restype = C.c_int

    def settled(self, before, after, direction):
        results = set()
        for lib in self.libraries.values():
            out = consensus.Motion()
            self.assertEqual(lib.ng2_motion_settled(C.byref(before), C.byref(after), direction, C.byref(out)), 1)
            results.add((out.kind, out.dx, out.dy))
        self.assertEqual(len(results), 1, 'O0 and strict O2 must agree')
        return results.pop()

    def pair(self, seed, direction, before, after, rows=None):
        dx, dy = DIRS[direction]
        rows = dark.room(seed) if rows is None else rows
        return (dark.with_tiles(consensus.scene(before), rows),
                dark.with_tiles(consensus.scene(after), registration.shift_rows(rows, -dx, -dy)))

    def test_TEST164_a_move_where_most_blocks_changed_in_place(self):
        self.assertGreater(len(CHANGED), len(AGREE))
        for direction in DIRS:
            with self.subTest(direction=direction):
                before = seen(1640 + direction)
                pair = self.pair(1640 + direction, direction, before, later(before, direction, direction))
                self.assertEqual((UNKNOWN, 0, 0), self.motion(*pair, direction), 'an earlier look keeps the strict half')
                self.assertEqual((MOVED,) + DIRS[direction], self.settled(*pair, direction))

    def test_TEST164_what_the_earlier_look_decides_stays_the_same(self):
        for direction in DIRS:
            world = consensus.textured_world(1650 + direction)
            moved = consensus.scene(self.move(world, direction))
            still = consensus.scene(world)
            self.assertEqual((MOVED,) + DIRS[direction], self.settled(still, moved, direction))
            self.assertEqual((BLOCKED, 0, 0), self.settled(still, consensus.scene(world), direction))

    def test_TEST164_the_tile_map_must_register_at_the_move(self):
        before = seen(1661)
        after = later(before, 3, 1)
        moved = self.pair(1661, 3, before, after)
        self.assertEqual((MOVED, 0, -1), self.settled(*moved, 3), 'the control')
        flat = (consensus.scene(before), consensus.scene(after))
        self.assertEqual((UNKNOWN, 0, 0), self.settled(*flat, 3), 'an all-floor map registers nowhere')
        stayed = self.pair(1661, 3, before, after)
        stayed[1].tiles[:] = stayed[0].tiles[:]
        self.assertEqual((UNKNOWN, 0, 0), self.settled(*stayed, 3), 'the walls did not move')

    def test_TEST164_a_camera_between_two_cells_stays_unknown(self):
        for direction in DIRS:
            for amount in (3, 4, 5, 8):
                with self.subTest(direction=direction, amount=amount):
                    before = seen(1670 + direction)
                    pair = self.pair(1670 + direction, direction, before,
                                     later(before, direction, amount, amount=amount))
                    self.assertNotEqual(MOVED, self.settled(*pair, direction)[0])

    def test_TEST164_three_agreeing_blocks_are_too_few(self):
        for count, expected in ((3, UNKNOWN), (4, MOVED)):
            with self.subTest(count=count):
                agree = AGREE[:count]
                before = seen(1681, agree)
                pair = self.pair(1681, 3, before, later(before, 3, 1))
                self.assertEqual(expected, self.settled(*pair, 3)[0])

    def test_TEST164_blocks_that_match_at_another_shift_count_against_the_move(self):
        """Blocks that stayed at no shift (screen-fixed content) are not in-place changes."""
        for fixed, expected in ((2, MOVED), (3, UNKNOWN)):
            with self.subTest(fixed=fixed):
                before = seen(1691)
                after = later(before, 3, 1)
                for x, y in CHANGED[:fixed]:
                    for row in range(y, y + 9):
                        after[row * W + x:row * W + x + 9] = before[row * W + x:row * W + x + 9]
                pair = self.pair(1691, 3, before, after)
                self.assertEqual(expected, self.settled(*pair, 3)[0])

    def test_TEST164_a_move_in_another_direction_is_not_the_step(self):
        before = seen(1701)
        for direction in DIRS:
            for actual in DIRS:
                if actual != direction:
                    pair = self.pair(1701, actual, before, later(before, actual, 1))
                    self.assertNotEqual(MOVED, self.settled(*pair, direction)[0], (direction, actual))


def corridor():
    """A gold shop straight up a corridor in a room of mixed walls (more than 16 known walls and floors)."""
    rows = [list(row) for row in dark.room(1711)]
    for y in range(0, 6):
        rows[y][11] = '.'
    for x in range(8, 15):
        rows[0][x] = rows[1][x] = '?'
    rows[2][10:13] = ['G', 'd', 'G']
    names = {'.': 'floor', 'G': 'gold', 'S': 'stone', 'D': 'dirt', 'd': 'door', 'I': 'item'}
    tiles = {(x - 11, y - 5): names[kind] for y, row in enumerate(rows) for x, kind in enumerate(row) if kind != '?'}
    return nav.Scene(tiles, {p for p, k in tiles.items() if k == 'gold'}, 'unknown', set(), bytes(seen(1711)))


class SettledStepCheck164Tests(unittest.TestCase):
    """The step check of the controller uses the rule on its last look only."""
    F = cadence.NativeMotionCadenceTests
    setUpClass = classmethod(F.setUpClass.__func__)
    tearDownClass = classmethod(F.tearDownClass.__func__)
    setUp, scene, observe, observe_actual, tick = F.setUp, F.scene, F.observe, F.observe_actual, F.tick
    status, events, motion_wait, recovery, ack = F.status, F.events, F.motion_wait, F.recovery, F.ack
    fit, next_move, fresh_engine, frame = F.fit, F.next_move, F.fresh_engine, F.frame

    def step(self):
        before = self.fit(corridor())
        command = self.next_move()
        self.assertEqual(3, command.direction)
        self.ack(command)
        after = native.translated(before, 3)
        after.signature = bytes(later(bytearray(before.signature), 3, 1))
        return before, after, command, max(self.now + 2, command.target_ns + 80_000_000)

    def test_TEST164_the_last_look_credits_the_step(self):
        before, after, command, start = self.step()
        for look in range(7):
            self.frame(after, start + look * (cadence.PERIOD // 8))
            self.assertEqual((look + 1, 0, 0, 3),
                (self.motion_wait().attempts, self.motion_wait().last_motion, self.status().reason,
                 self.status().input_state), 'the first seven looks keep the strict half')
        self.frame(after, start + 7 * (cadence.PERIOD // 8))
        self.assertEqual((7, 3), (self.motion_wait().attempts, self.status().input_state),
                         'the last look waits for the full beat after the first')
        self.frame(after, start + cadence.PERIOD)
        self.assertEqual((8, 1, 1, 0, 0, 0, -1),
            (self.motion_wait().attempts, self.motion_wait().last_motion, self.status().moves, self.status().reason,
             self.status().input_state, self.status().x, self.status().y))
        self.assertEqual(1, len([e for e in self.events() if e.command.kind == 4]), 'one input, one step')

    def test_TEST164_a_view_that_stayed_is_not_credited(self):
        before, after, command, start = self.step()
        stayed = native.nav.Scene(dict(before.tiles), set(before.gold), before.goods, set(), after.signature)
        for look in range(7):
            self.frame(stayed, start + look * (cadence.PERIOD // 8))
        self.frame(stayed, start + cadence.PERIOD)
        self.assertEqual((8, 0, 10), (self.motion_wait().attempts, self.status().moves, self.status().reason))


if __name__ == '__main__':
    unittest.main()
