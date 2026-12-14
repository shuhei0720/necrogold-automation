"""TEST150: a still camera while part of the picture changes in place.

TEST149 laps 3 and 4 (04278dc3 captures 175->178, 69c439a0 captures 94->95..119):
at the start of every floor the game writes the mode description on the floor
of the start room and fades it out over a few seconds, and torches flicker.
The player stood still, yet only 9 of 20 and 14 of 32 textured blocks matched
the earlier picture at no shift; no other shift had more than 2 votes. The
TEST142 block consensus asks the winning shift for half of the textured
blocks, so the motion stayed UNKNOWN until the run stopped (`screen`, `beat`).

General rule: a block that matches the other picture at no shift at all is
changing in place (fading text, flickering light). It is evidence for no
camera shift and for no other shift. For the no-shift result, only blocks
that match at some shift count towards the half: the camera stayed when no
shift was found by the blocks that kept their content and they agree on none
but zero. A camera move still needs half of all textured blocks (the TEST142
guard: a picture mostly replaced by unrelated content has not shown a move).

Generated Scenes only; the received images are checked with
tools/real_corpus.py and the received traces with tools/replay_trace.py.
"""
import random
import unittest

from tests import test_native_motion_consensus142 as consensus

UNKNOWN, MOVED, BLOCKED = 0, 1, 2
DIRS = consensus.DIRS
W, H = consensus.W, consensus.H
LIT = {(bx, by) for bx in range(5, 20) for by in range(2, 9)}


def replaced(picture, other, x_range, y_range):
    """``picture`` with the pixels of ``x_range`` x ``y_range`` taken from ``other``."""
    out = bytearray(picture)
    for y in y_range:
        for x in x_range:
            out[y * W + x] = other[y * W + x]
    return out


def changing_in_place(world, seed):
    """All but the four left block columns of the play area redrawn with
    unrelated content: the world under it did not move, its look changed (as
    fading text does). Fewer than half of the textured blocks keep their
    content, as in lap 4 (14 of 32)."""
    return replaced(world, consensus.textured_world(seed, LIT), range(76, 179), range(20, 79))


class NativeStillInPlace150Tests(consensus.NativeMotionConsensus142Tests):
    def test_TEST150_half_the_picture_changing_in_place_keeps_the_camera_still(self):
        for direction in DIRS:
            world = consensus.textured_world(15000 + direction, LIT)
            after = changing_in_place(world, 16000 + direction)
            pair = consensus.scene(world), consensus.scene(after)
            self.assertEqual(self.earlier_motion(*pair, direction), (UNKNOWN, 0, 0), direction)
            self.assertEqual(self.motion(*pair, direction), (BLOCKED, 0, 0), direction)

    def test_TEST150_a_move_with_half_the_picture_changing_in_place_is_never_still(self):
        """The same in-place change while the camera moved one tile: the
        blocks that kept their content agree on the move, never on zero."""
        for direction in DIRS:
            world = consensus.textured_world(15100 + direction, LIT)
            moved = changing_in_place(self.move(world, direction), 16100 + direction)
            got = self.motion(consensus.scene(world), consensus.scene(moved), direction)
            self.assertNotEqual(got[0], BLOCKED, direction)
            self.assertIn(got, ((UNKNOWN, 0, 0), (MOVED,) + DIRS[direction]), direction)

    def test_TEST150_three_blocks_kept_with_the_rest_changing_stays_unknown(self):
        """Zero still needs four agreeing blocks (the TEST142 minimum)."""
        for direction in DIRS:
            world = consensus.textured_world(15200 + direction, LIT)
            other = consensus.textured_world(16200 + direction, LIT)
            after = bytearray(other)
            for x0, y0 in ((58, 20), (67, 20), (76, 20)):  # Three blocks keep their content.
                for y in range(y0, y0 + 9):
                    for x in range(x0, x0 + 9):
                        after[y * W + x] = world[y * W + x]
            got = self.motion(consensus.scene(world), consensus.scene(after), direction)
            self.assertEqual(got, (UNKNOWN, 0, 0), direction)

    def test_TEST150_a_move_over_a_tile_periodic_wall_is_never_still(self):
        """Review 1 P1-2 (a): a moved view can give zero many votes. Rows of
        identical tiles (a brick wall) match at no shift and at the one-tile
        move alike (received 4a082f99 command 16, captures 183->193: 17 of
        35 blocks voted for zero after a confirmed move). Here the other rows
        change in place. The zero result keeps "twice the votes of any other
        shift", so the tie of zero and the move is never read as still."""
        for direction in DIRS:
            for seed in range(6):
                with self.subTest(direction=direction, seed=seed):
                    world = periodic_wall(7000 + 10 * direction + seed)
                    moved = self.move(world, direction)
                    after = replaced(moved, consensus.textured_world(9100 + seed),
                                     range(40, 179), [y for y in range(20, 79) if (y // 9) % 2])
                    got = self.motion(consensus.scene(world), consensus.scene(after), direction)
                    self.assertNotEqual(got[0], BLOCKED)
                    self.assertIn(got, ((UNKNOWN, 0, 0), (MOVED,) + DIRS[direction]))

    def test_TEST150_zero_needs_half_of_the_blocks_that_kept_their_content(self):
        """Review 1 P1-2 (b): four blocks agree on no shift and every other
        shift has two votes, so zero has twice the votes of any other shift.
        But ten blocks that kept their content agree on five other shifts:
        the picture shows no single camera shift, and zero has fewer than
        half of the 14 blocks that matched at some shift. UNKNOWN."""
        for direction in DIRS:
            with self.subTest(direction=direction):
                world = consensus.textured_world(17000 + direction)
                after = bytearray(consensus.textured_world(17100 + direction))
                for x0, y0 in ZERO_BLOCKS:
                    paste(after, world, x0, y0, 0, 0)
                for (x0, y0), (sx, sy) in SHIFTED_BLOCKS:
                    paste(after, world, x0, y0, sx, sy)
                pair = consensus.scene(world), consensus.scene(after)
                self.assertEqual(self.earlier_motion(*pair, direction), (UNKNOWN, 0, 0))
                self.assertEqual(self.motion(*pair, direction), (UNKNOWN, 0, 0))


def periodic_wall(seed):
    """A textured world whose even 9-pixel rows repeat one tile across."""
    rng = random.Random(seed)
    tile = [rng.randrange(40, 140) for _ in range(81)]
    world = consensus.textured_world(seed + 1)
    for y in range(20, 79):
        if (y // 9) % 2 == 0:
            for x in range(W):
                world[y * W + x] = tile[(y % 9) * 9 + x % 9]
    return world


def paste(after, world, x0, y0, sx, sy):
    """The 9x9 block of ``world`` at (x0, y0) drawn at (x0 + sx, y0 + sy)."""
    for y in range(y0, y0 + 9):
        for x in range(x0, x0 + 9):
            after[(y + sy) * W + x + sx] = world[y * W + x]


# Blocks of the consensus grid (x0 40+9k, y0 20+9k) inside the play area.
ZERO_BLOCKS = ((40, 20), (58, 20), (76, 20), (148, 20))
SHIFTED_BLOCKS = (((40, 38), (9, 0)), ((40, 56), (9, 0)),
                  ((67, 38), (-9, 0)), ((67, 56), (-9, 0)),
                  ((157, 38), (0, 9)), ((166, 38), (0, 9)),
                  ((157, 65), (0, -9)), ((166, 65), (0, -9)),
                  ((139, 20), (18, 0)), ((139, 29), (18, 0)))


# Only the TEST150 cases run here; the TEST142 cases run in their own module.
for _name in [n for n in dir(consensus.NativeMotionConsensus142Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST150'):
        setattr(NativeStillInPlace150Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
