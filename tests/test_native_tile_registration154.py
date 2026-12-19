"""TEST154: the tile map is a second registration of the camera.

TEST153 laps 1, 2 and 4 (95baf744, 3c215a8c, 20a43abc) stopped with
`movement` in dark views. Only two 9x9 blocks of the play area had enough
detail for the TEST142 block consensus; both agreed (lap 1 on the one-tile
move UP, laps 2 and 4 on no shift after the shop door opened), no other shift
had a vote, but the rule asked for four blocks (TEST149 allowed three, only
into a door). The perceived tile maps showed the same thing plainly: in lap 1
every known wall and floor had moved one row, in laps 2 and 4 every one stayed
(the door cell opened).

General rule: the tile map is read from the picture independently of the
block comparison. When fewer than four blocks agree, the shift is still
accepted when at least two blocks are comparable and every one of them agrees
(no other shift has a vote) and the tile map registers uniquely at the same
shift: at least 16 wall and floor cells are known in both frames at that
shift, at most a tenth of them differ, and at every other shift of up to two
tiles more than a quarter differ. Gold, doors and items are not compared (the
door opens, light changes the gold). This replaces the TEST149 three-block
exception for an input into a door. The scene must still allow what the
picture says (an unprotected floor under the player, a move only into an
unprotected floor).

The tile maps of the three stops are the perceived maps of the received
frames (row 0 at the top, the player at column 11 of row 5); the pixels are
generated. The received images are checked with tools/real_corpus.py.
"""
import unittest

from tests import test_native_motion_consensus142 as consensus
from tests import test_native_dark_view_motion149 as dark

UNKNOWN, MOVED, BLOCKED, DOOR_OPENED = 0, 1, 2, 3
DIRS = consensus.DIRS

# TEST153 lap 1 (95baf744, MOVE 10 UP, frames 96 -> 101..114).
LAP1_BEFORE = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '??????????D.DD?????????',
    '??????????D..D?????????',
    '?????????DDD.SDD???????',
    '?????????D.....D???????',
    '?????????S???..DDS?????',
    '?????????S???....D?????')
LAP1_AFTER = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '??????????D.DD?????????',
    '??????????D..D?????????',
    '?????????DDD.SDD???????',
    '?????????D???..D???????',
    '?????????S???..DDS?????')
# TEST153 lap 2 (3c215a8c, MOVE 18 UP into the iron door, 148 -> 153..166).
LAP2_BEFORE = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '??????????D.SD?????????',
    '??????????D..D?????????',
    '???????DSDDS.D?????????',
    '???????S..???D?????????',
    '???????S..???D?????????')
LAP2_AFTER = (
    '?????????.D?D.?????????',
    '????????IIIIIII????????',
    '??????????...??????????',
    '??????????D..??????????',
    '??????????G.G??????????',
    '??????????D.SD?????????',
    '??????????D..D?????????',
    '???????DSDDS.D?????????',
    '???????S..???D?????????',
    '???????D..???D?????????')
# TEST153 lap 4 (20a43abc, MOVE 13 UP into the door, 141 -> 146..160).
LAP4_BEFORE = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '?????????DS.D??????????',
    '?????????S..D??????????',
    '???????DDD.SDD?????????',
    '???????D..???D?????????',
    '???????S..???DDD???????')
LAP4_AFTER = (
    '??????????G?D.?????????',
    '??????????IIIII????????',
    '??????????G..??????????',
    '??????????G..??????????',
    '??????????G.G??????????',
    '?????????DS.D??????????',
    '?????????S..D??????????',
    '???????DDD.SDD?????????',
    '???????D..???D?????????',
    '???????S..???DDD???????')

TWO = dark.NEAR[:2]
with_tiles, room = dark.with_tiles, dark.room


def shift_rows(rows, tx, ty):
    """The tile map after the camera moved: the cell (x, y) shows at (x + tx, y + ty)."""
    out = [['?'] * 23 for _ in range(10)]
    for y in range(10):
        for x in range(23):
            if 0 <= x + tx < 23 and 0 <= y + ty < 10:
                out[y + ty][x + tx] = rows[y][x]
    return tuple(''.join(row) for row in out)


# Fifteen walls and floors around the player that fit only at no shift
# (every other shift of up to two tiles differs in more than a quarter).
FIFTEEN = {(-2, -1): 'D', (-1, -1): 'S', (0, -1): '.', (1, -1): 'S', (2, -1): 'S',
           (-2, 0): 'S', (-1, 0): '.', (0, 0): '.', (1, 0): '.', (2, 0): '.',
           (-2, 1): 'S', (-1, 1): 'D', (0, 1): '.', (1, 1): 'S', (2, 1): '.'}


def cells_rows(cells):
    grid = [['?'] * 23 for _ in range(10)]
    for (x, y), code in cells.items():
        grid[y + 5][x + 11] = code
    return tuple(''.join(row) for row in grid)


def put(rows, x, y, code):
    grid = [list(row) for row in rows]
    grid[y + 5][x + 11] = code
    return tuple(''.join(row) for row in grid)


class NativeTileRegistration154Tests(consensus.NativeMotionConsensus142Tests):
    def pair(self, before_world, after_world, before_rows, after_rows):
        return (with_tiles(consensus.scene(before_world), before_rows),
                with_tiles(consensus.scene(after_world), after_rows))

    # --- the received stops -------------------------------------------------
    def test_TEST154_lap1_two_blocks_and_the_tile_map_show_the_move(self):
        world = dark.dark_view(1541, TWO)
        pair = self.pair(world, self.move(world, 3), LAP1_BEFORE, LAP1_AFTER)
        self.assertEqual(self.earlier_motion(*pair, 3), (UNKNOWN, 0, 0))
        self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1))

    def test_TEST154_laps2_and_4_two_blocks_and_the_tile_map_show_the_opened_door(self):
        for before_rows, after_rows in ((LAP2_BEFORE, LAP2_AFTER), (LAP4_BEFORE, LAP4_AFTER)):
            world = dark.dark_view(1542, TWO)
            pair = self.pair(world, dark.light_up(world, dark.SHOP, 7), before_rows, after_rows)
            self.assertEqual(self.earlier_motion(*pair, 3), (UNKNOWN, 0, 0))
            self.assertEqual(self.motion(*pair, 3), (DOOR_OPENED, 0, 0))

    # --- the general rule ---------------------------------------------------
    def test_TEST154_every_direction_moves_and_stays_with_two_blocks(self):
        for direction, (dx, dy) in DIRS.items():
            rows = room(1543 + direction)
            world = dark.dark_view(1543, TWO)
            moved = self.pair(world, self.move(world, direction), rows, shift_rows(rows, -dx, -dy))
            self.assertEqual(self.motion(*moved, direction), (MOVED, dx, dy), direction)
            still = self.pair(world, dark.light_up(world, dark.SHOP, 9), rows, rows)
            self.assertEqual(self.motion(*still, direction), (BLOCKED, 0, 0), direction)
            # Three blocks (the TEST149 case) into a closed door as well.
            world = dark.dark_view(1491, dark.NEAR)
            door = put(rows, dx, dy, 'd')
            still = self.pair(world, dark.light_up(world, dark.SHOP, 7), door, door)
            self.assertEqual(self.motion(*still, direction), (BLOCKED, 0, 0), direction)

    def test_TEST154_a_tile_map_that_cannot_tell_the_shift_stays_unknown(self):
        """All floor (the generated TEST142/TEST149 scenes): every shift fits."""
        uniform = tuple('.' * 23 for _ in range(10))
        world = dark.dark_view(1544, TWO)
        self.assertEqual(self.motion(*self.pair(world, self.move(world, 3), uniform, uniform), 3),
                         (UNKNOWN, 0, 0))
        self.assertEqual(self.motion(*self.pair(world, world, uniform, uniform), 3), (UNKNOWN, 0, 0))
        # Rows of one kind each: a sideways shift fits as well as none.
        stripes = tuple(('.' if y in (4, 5, 6) else 'DS'[y % 2]) * 23 for y in range(10))
        self.assertEqual(self.motion(*self.pair(world, world, stripes, stripes), 3), (UNKNOWN, 0, 0))

    def test_TEST154_the_tile_map_and_the_blocks_must_agree(self):
        rows = room(1545)
        world = dark.dark_view(1545, TWO)
        # The blocks show the move, the tile map shows no shift.
        self.assertEqual(self.motion(*self.pair(world, self.move(world, 3), rows, rows), 3), (UNKNOWN, 0, 0))
        # The blocks show no shift, the tile map shows the move.
        self.assertEqual(self.motion(*self.pair(world, world, rows, shift_rows(rows, 0, 1)), 3),
                         (UNKNOWN, 0, 0))

    def test_TEST154_one_block_or_a_dissenting_block_stays_unknown(self):
        rows = room(1546)
        world = dark.dark_view(1546, dark.NEAR[:1])
        self.assertEqual(self.motion(*self.pair(world, self.move(world, 3), rows, shift_rows(rows, 0, 1)), 3),
                         (UNKNOWN, 0, 0))
        world = dark.dark_view(1547, dark.NEAR)
        after = dark.light_up(world, (dark.NEAR[2],), 9)  # One of three blocks changed.
        self.assertEqual(self.motion(*self.pair(world, after, rows, rows), 3), (UNKNOWN, 0, 0))

    def test_TEST154_too_few_known_cells_or_too_many_differences_stay_unknown(self):
        world = dark.dark_view(1548, TWO)
        rows = room(1548)
        few = tuple(''.join(c if abs(x - 11) <= 1 and abs(y - 5) <= 2 else '?' for x, c in enumerate(row))
                    for y, row in enumerate(rows))
        self.assertEqual(self.motion(*self.pair(world, world, few, few), 3), (UNKNOWN, 0, 0))
        # More than a tenth of the known walls and floors read differently.
        changed, flipped = list(rows), 0
        for y in (1, 2, 8, 9):
            row = list(changed[y])
            for x in range(4, 19, 2):
                row[x] = {'.': 'D', 'D': 'S', 'S': '.'}[row[x]]
                flipped += 1
            changed[y] = ''.join(row)
        self.assertGreater(flipped, 12)
        self.assertEqual(self.motion(*self.pair(world, world, rows, tuple(changed)), 3), (UNKNOWN, 0, 0))

    def test_TEST154_a_move_needs_an_unprotected_floor_and_a_player_on_floor(self):
        rows = room(1549)
        world = dark.dark_view(1549, TWO)
        for code in 'DSdG?':
            before = put(rows, 0, -1, code)
            pair = self.pair(world, self.move(world, 3), before, shift_rows(before, 0, 1))
            self.assertNotEqual(self.motion(*pair, 3)[0], MOVED, code)
        pair = self.pair(world, self.move(world, 3), rows, shift_rows(rows, 0, 1))
        pair[0].protected_cells[consensus.cell(0, -1)] = 1
        self.assertNotEqual(self.motion(*pair, 3)[0], MOVED)

    # --- review P2-3: the rule's own guards ------------------------------------
    def test_TEST154_review_a_block_voting_for_another_shift_keeps_it_unknown(self):
        """Three unanimous blocks show no shift (BLOCKED); when one block's
        content shows four pixels up instead (the camera between two cells),
        the two still blocks stay unanimous among the comparable ones, but
        another shift has a vote.

        TEST156 changed the premise: TEST154 used one tile up, a whole-tile
        shift the tile map refutes, which TEST156 no longer counts (that case
        is BLOCKED in tests/test_native_competing_vote156.py). A vote at a
        part-tile shift still keeps it UNKNOWN."""
        rows = room(1551)
        world = dark.dark_view(1551, dark.NEAR)
        self.assertEqual(self.motion(*self.pair(world, world, rows, rows), 3), (BLOCKED, 0, 0))
        after = bytearray(world)
        x0, y0 = dark.NEAR[2]
        for y in range(9):
            for x in range(9):
                after[(y0 + y) * dark.W + x0 + x] = 3
        for y in range(9):
            for x in range(9):
                after[(y0 - 4 + y) * dark.W + x0 + x] = world[(y0 + y) * dark.W + x0 + x]
        self.assertEqual(self.motion(*self.pair(world, after, rows, rows), 3), (UNKNOWN, 0, 0))

    def test_TEST154_review_fifteen_known_cells_never_register(self):
        """A map that fits only at no shift still needs 16 known cells."""
        world = dark.dark_view(1552, TWO)
        few = cells_rows(FIFTEEN)
        self.assertEqual(self.motion(*self.pair(world, world, few, few), 3), (UNKNOWN, 0, 0))
        enough = cells_rows({**FIFTEEN, (-3, -2): '.'})
        self.assertEqual(self.motion(*self.pair(world, world, enough, enough), 3), (BLOCKED, 0, 0))


# Only the TEST154 cases run here; the TEST142 cases run in their own module.
for _name in [n for n in dir(consensus.NativeMotionConsensus142Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST154'):
        setattr(NativeTileRegistration154Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
