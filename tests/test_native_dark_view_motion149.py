"""TEST149 rule 4: a dark view where only three blocks have detail.

TEST148 lap 1 (0e738230): the player stood below a closed UP shop door in a
dark corridor. After the door-opening input the shop above lit up, and the
motion judgement read UNKNOWN on every later frame (calls 1020..1197), so the
run ended with `movement`. In the frame before the input only three blocks of
the play area had enough detail (TEST142 block consensus: at least 40 pixels
above 6 and a contrast); all three agreed on no shift, no other shift had a
single vote, but the rule asked for four blocks.

General rule (TEST149): for an input into a closed door (the camera never
moves), the camera staying still is also shown by three comparable blocks when
all three agree on no shift and no other shift has any vote. Toward any other
cell the player may have moved and three blocks of screen-fixed content would
agree on no shift (review P2-8), so four blocks were needed.

TEST154 replaced that exception with a general one: fewer than four blocks
show a shift when at least two are comparable, all agree, and the tile map
registers at the same shift (tests/test_native_tile_registration154.py). The
cases here that expect a decision therefore stand in a room of walls and
floors (``room``); on the all-floor tile map of the other generated scenes
every shift fits and the blocks alone decide nothing below four. Generated
Scenes only; the received images are checked with tools/real_corpus.py.
"""
import unittest

from tests import test_native_motion_consensus142 as consensus

UNKNOWN, MOVED, BLOCKED, DOOR_OPENED = 0, 1, 2, 3
DIRS = consensus.DIRS
W, H = consensus.W, consensus.H


def fill(image, windows, seed, low=40, high=140):
    """Noise in each 9x9 vote window (x0, y0) of the TEST142 block grid."""
    out = bytearray(image)
    rng = consensus.random.Random(seed)
    for x0, y0 in windows:
        for y in range(y0, y0 + 9):
            for x in range(x0, x0 + 9):
                out[y * W + x] = rng.randrange(low, high)
    return out


def dark_view(seed, windows):
    """Everything dark (3) except ``windows``."""
    return fill(bytearray([3] * (W * H)), windows, seed)


def light_up(image, windows, seed):
    """Windows that were dark before now show unrelated lit content."""
    return fill(image, windows, seed, 40, 200)


# Three textured vote windows on both sides of the player (the play-area grid
# starts at x 40, y 20 in steps of 9; the player's area x 90..138, y >= 36 is
# masked), and the shop above that lights up.
NEAR = ((58, 38), (148, 47), (67, 56))
SHOP = tuple((x0, y0) for x0 in range(76, 158, 9) for y0 in (20, 29))


CODES = {'?': 0, '.': 1, 'G': 2, 'S': 3, 'D': 4, 'd': 5, 'I': 6}


def room(seed):
    """A distinctive lit room (TEST154): walls of dirt and stone around
    floor, the player and the four cells beside the player on floor."""
    rng = consensus.random.Random(seed)
    grid = [['?'] * 23 for _ in range(10)]
    for y in range(1, 10):
        for x in range(4, 19):
            grid[y][x] = rng.choice('..DDS')
    for x, y in ((11, 5), (10, 5), (12, 5), (11, 4), (11, 6)):
        grid[y][x] = '.'
    return tuple(''.join(row) for row in grid)


def with_tiles(scene, rows):
    assert len(rows) == 10 and all(len(row) == 23 for row in rows)
    scene.tiles[:] = [CODES[c] for row in rows for c in row]
    return scene


def toward(scene, direction, kind):
    """``scene`` with the step's destination cell read as ``kind``."""
    dx, dy = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}[direction]
    scene.tiles[consensus.cell(dx, dy)] = kind
    return scene


class NativeDarkViewMotion149Tests(consensus.NativeMotionConsensus142Tests):
    def test_TEST149_three_unanimous_blocks_show_the_camera_stayed(self):
        """An input into a closed door never moves the camera."""
        world = dark_view(1491, NEAR)
        for direction in DIRS:
            before = toward(with_tiles(consensus.scene(world), room(1491)), direction, 5)
            after = toward(with_tiles(consensus.scene(light_up(world, SHOP, 7)), room(1491)), direction, 5)
            pair = (before, after)
            self.assertEqual(self.earlier_motion(*pair, direction), (UNKNOWN, 0, 0), direction)
            self.assertEqual(self.motion(*pair, direction), (BLOCKED, 0, 0), direction)

    def test_TEST149_three_blocks_toward_a_floor_stay_unknown(self):
        """Review P2-8: toward a floor the player may have moved, and three
        blocks of screen-fixed content would vote for no shift. On the
        all-floor tile map the tile map cannot confirm no shift (TEST154)."""
        world = dark_view(1491, NEAR)
        for direction in DIRS:
            for kind in (1, 0, 4):
                before = toward(consensus.scene(world), direction, kind)
                after = toward(consensus.scene(light_up(world, SHOP, 7)), direction, kind)
                self.assertEqual(self.motion(before, after, direction), (UNKNOWN, 0, 0), (direction, kind))

    def test_TEST149_the_opened_door_keeps_its_kind(self):
        world = dark_view(1492, NEAR)
        before = with_tiles(consensus.scene(world), room(1492))
        after = with_tiles(consensus.scene(light_up(world, SHOP, 8)), room(1492))
        before.tiles[consensus.cell(0, -1)] = 5
        after.tiles[consensus.cell(0, -1)] = 1
        after.tiles[consensus.cell(-1, -1)] = after.tiles[consensus.cell(1, -1)] = 2
        self.assertEqual(self.motion(before, after, 3)[0], DOOR_OPENED)

    def test_TEST149_three_blocks_never_show_a_move(self):
        """Not on an all-floor tile map, which registers at every shift
        (TEST154: with a room the tile map can confirm the move)."""
        for direction in DIRS:
            world = dark_view(1493 + direction, NEAR)
            moved = consensus.scene(self.move(world, direction))
            self.assertEqual(self.motion(consensus.scene(world), moved, direction)[0], UNKNOWN, direction)

    def test_TEST149_two_blocks_or_a_dissenting_block_stay_unknown(self):
        world = dark_view(1494, NEAR[:2])
        self.assertEqual(self.motion(toward(consensus.scene(world), 3, 5),
                                     toward(consensus.scene(world), 3, 5), 3), (UNKNOWN, 0, 0))
        world = dark_view(1495, NEAR)
        after = light_up(world, (NEAR[2],), 9)  # One of the three blocks changed.
        self.assertEqual(self.motion(toward(consensus.scene(world), 3, 5),
                                     toward(consensus.scene(after), 3, 5), 3), (UNKNOWN, 0, 0))


# Only the TEST149 cases run here; the TEST142 cases run in their own module.
for _name in [n for n in dir(consensus.NativeMotionConsensus142Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(NativeDarkViewMotion149Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
