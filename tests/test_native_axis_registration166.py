"""TEST166 (TEST165 addb62c1): the tile map is compared along one axis only.

The step (command 12, left) moved the player one cell in a dark room.  Only
three blocks of the picture had detail; all three agreed on the one-tile
move, and 34 of 36 walls and floors agreed with it.  FR-154-TILE-REGISTRATION
also asks that the tile map fits at no other shift of up to two tiles, and
it counted diagonal shifts.  At (1, 1) only 29 cells overlapped and 5
differed (17%, the rule asks for more than 25%), so the step stayed UNKNOWN
eight times and the run ended with ``movement``.

General rule: the other shifts are the ones a camera that follows one step
can show.  One press moves the player along one axis, by one cell, and the
camera follows along that axis; the block comparison has never looked at a
diagonal shift.  Shifts of one and two tiles along both axes, and no shift,
still have to differ.

The tile maps are the perceived maps of the received frames (117 before the
press, 126 after it); the pixels are generated.  The received images are
checked with tools/real_corpus.py.
"""
import unittest

from tests import test_native_dark_view_motion149 as dark
from tests import test_native_motion_consensus142 as consensus
from tests import test_native_tile_registration154 as tiles

UNKNOWN, MOVED = 0, 1
LEFT = 1

BEFORE = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '?????????G?????????????',
    '?????????D.DD??????????',
    '?????????D..D??????????',
    '????????DSD.DDD????????',
    '????????D.....D????????',
    '????????D.....D????????',
    '????????D.....D????????')
AFTER = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '??????????D.DD?????????',
    '??????????D..D?????????',
    '?????????DSD.DDD???????',
    '?????????D.....D???????',
    '?????????D.....D???????',
    '?????????D.....D???????')


def differences(before, after, tx, ty):
    known = [(before[y][x], after[y + ty][x + tx]) for y in range(10) for x in range(23)
             if 0 <= x + tx < 23 and 0 <= y + ty < 10]
    known = [(a, b) for a, b in known if a in '.SD' and b in '.SD']
    return len(known), sum(a != b for a, b in known)


class NativeAxisRegistration166Tests(tiles.NativeTileRegistration154Tests):
    def test_TEST166_the_received_step_is_shown_by_its_blocks_and_the_tile_map(self):
        known, different = differences(BEFORE, AFTER, 1, 1)
        self.assertLessEqual(4 * different, known, 'the diagonal shift that kept it UNKNOWN')
        for blocks in (dark.NEAR, tiles.TWO):
            world = dark.dark_view(1661, blocks)
            pair = self.pair(world, self.move(world, LEFT), BEFORE, AFTER)
            self.assertEqual(self.earlier_motion(*pair, LEFT), (UNKNOWN, 0, 0))
            self.assertEqual(self.motion(*pair, LEFT), (MOVED, -1, 0))

    def test_TEST166_a_map_that_fits_at_another_shift_along_an_axis_stays_unknown(self):
        """Rows of one kind each: a sideways step, or none, fits beside every other sideways shift."""
        rows = tuple(('.' if y in (4, 5, 6) else 'DS'[y % 2]) * 23 for y in range(10))
        world = dark.dark_view(1662, tiles.TWO)
        for direction in (1, 2):
            with self.subTest(direction=direction):
                pair = self.pair(world, self.move(world, direction), rows, rows)
                self.assertEqual(self.motion(*pair, direction), (UNKNOWN, 0, 0))
                self.assertEqual(self.motion(*self.pair(world, world, rows, rows), direction), (UNKNOWN, 0, 0))

    def test_TEST166_the_received_room_turned_to_every_direction(self):
        cells = {(x - 11, y - 5): code for y, row in enumerate(BEFORE) for x, code in enumerate(row) if code != '?'}
        turned = {1: lambda x, y: (x, y), 2: lambda x, y: (-x, y), 3: lambda x, y: (y, x), 4: lambda x, y: (y, -x)}
        for direction, turn in turned.items():
            dx, dy = consensus.DIRS[direction]
            with self.subTest(direction=direction):
                self.assertEqual((dx, dy), turn(-1, 0))
                rows = tiles.cells_rows({turn(x, y): code for (x, y), code in cells.items()
                                         if -5 <= turn(x, y)[1] <= 4})
                world = dark.dark_view(1663, dark.NEAR)
                moved = self.pair(world, self.move(world, direction), rows, tiles.shift_rows(rows, -dx, -dy))
                self.assertEqual(self.motion(*moved, direction), (MOVED, dx, dy))

    def test_TEST166_the_tile_map_of_another_step_does_not_confirm_the_blocks(self):
        world = dark.dark_view(1664, dark.NEAR)
        for tx, ty in ((0, 0), (0, 1), (0, -1), (-1, 0), (2, 0), (1, 1)):
            with self.subTest(tile_map=(tx, ty)):
                pair = self.pair(world, self.move(world, LEFT), BEFORE, tiles.shift_rows(BEFORE, tx, ty))
                self.assertEqual(self.motion(*pair, LEFT), (UNKNOWN, 0, 0))


# Only the TEST166 cases run here; the earlier cases run in their own modules.
for _name in [n for n in dir(tiles.NativeTileRegistration154Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST166'):
        setattr(NativeAxisRegistration166Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
