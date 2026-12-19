"""TEST156: a block voting for another whole-tile shift in a dark view.

TEST155 lap 1 (c30d5c52, MOVE 18 UP, frames 167 -> 173..185) stopped with
`movement` two cells below the shop door. The player really moved one cell
up (the received frames: the door is directly above from 174 on). In the
dark view three 9x9 blocks were comparable at the one-tile move and all three
agreed; the perceived tile maps registered at the move (29 walls and floors
known, none different; at every other shift of up to two tiles more than a
quarter differ). One more block, comparable only at a shift of two tiles to
the left, matched there (a repeating dirt texture). The TEST154 rule asked
that no other shift has a vote, so the motion stayed UNKNOWN on all eight
assessments.

General rule (TEST156, replaces that condition): the tile map registers at
one shift only when every other shift of up to two tiles differs in more than
a quarter of its known walls and floors, so it refutes a vote at any other
whole-tile shift. Such votes no longer keep a dark view UNKNOWN. A vote at a
part-tile shift (the camera between two cells) is not refuted by the tile map
and still keeps it UNKNOWN, as does a block that is comparable at the chosen
shift and does not agree, and the TEST142 bound that the chosen shift has at
least twice the votes of any other.

The tile maps are the perceived maps of the received frames 167 and 174 (row
0 at the top, the player at column 11 of row 5); the pixels are generated.
The received images are checked with tools/real_corpus.py (labels for 167 ->
174..185 in tests/data/real_corpus_labels.json).
"""
import ctypes as C
from pathlib import Path
import subprocess
import unittest

from tests import test_native_motion_consensus142 as consensus
from tests import test_native_dark_view_motion149 as dark
from tests import test_native_tile_registration154 as registration

UNKNOWN, MOVED, BLOCKED = 0, 1, 2
W = dark.W

# TEST155 lap 1 (c30d5c52, MOVE 18 UP, frames 167 -> 174).
LAP1_BEFORE = (
    '???????????????????????',
    '???????????????????????',
    '???????????????????????',
    '??????????GdG??????????',
    '??????????S.SD?????????',
    '??????????D..D?????????',
    '??????????DD.DDDD??????',
    '??????????D.....D??????',
    '??????????D.....S??????',
    '??????????D.....D??????')
LAP1_AFTER = registration.shift_rows(LAP1_BEFORE, 0, 1)

# A thin lit corridor (review of TEST156): the maps register at the move UP
# (27 walls and floors, none different), but two tiles sideways they overlap
# in only nine cells, fewer than the 16 a registration needs.
THIN_BEFORE = (
    '??????????D.D??????????',
    '??????????D.S??????????',
    '??????????S.S??????????',
    '??????????D.S??????????',
    '??????????S.S??????????',
    '??????????S.S??????????',
    '??????????S.D??????????',
    '??????????S.S??????????',
    '??????????D.D??????????',
    '??????????D.D??????????')
THIN_AFTER = registration.shift_rows(THIN_BEFORE, 0, 1)

# A vote window of the block grid (x 40..178, y 20..78, in steps of 9)
# outside the player's mask and away from dark.NEAR; at the one-tile move UP
# it faces the dark, so it is comparable only where its content is drawn.
OTHER = (157, 29)


def textured(seed, at=OTHER):
    return dark.fill(bytearray([3] * (W * dark.H)), (at,), seed)


def put_block(image, source, x0, y0, sx, sy):
    """Draw the 9x9 window (x0, y0) of ``source`` at (x0 + sx, y0 + sy)."""
    out = bytearray(image)
    for y in range(9):
        for x in range(9):
            out[(y0 + sy + y) * W + x0 + sx + x] = source[(y0 + y) * W + x0 + x]
    return out


REFUTES = 'return known>=16 && 4*disagree>known;'


class NativeCompetingVote156Tests(registration.NativeTileRegistration154Tests):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The product core with a tile map that never refutes (fix check of
        # the review): a case below tests the refutation only where the
        # competing vote exists, so this copy keeps it UNKNOWN.
        text = (consensus.CORE / 'NG2Navigation.c').read_text(encoding='utf-8')
        if text.count(REFUTES) != 1:
            raise RuntimeError('NG2Navigation.c must have one tile_map_refutes condition')
        source = Path(cls.temp.name) / 'unrefuted' / 'NG2Navigation.c'
        source.parent.mkdir()
        source.write_text(text.replace(REFUTES, 'return 0*known*disagree;'), encoding='utf-8')
        path = source.parent / 'unrefuted.so'
        subprocess.run(['cc', '-std=c99', '-O0', '-I', str(consensus.CORE), '-fPIC', '-shared', str(source),
                        '-lm', '-o', str(path)], check=True, capture_output=True)
        cls.unrefuted = C.CDLL(str(path))
        cls.unrefuted.ng2_motion.argtypes = [C.POINTER(consensus.Scene), C.POINTER(consensus.Scene), C.c_int32,
                                             C.POINTER(consensus.Motion)]
        cls.unrefuted.ng2_motion.restype = C.c_int

    def unrefuted_motion(self, before, after, direction):
        out = consensus.Motion()
        self.assertEqual(self.unrefuted.ng2_motion(C.byref(before), C.byref(after), direction, C.byref(out)), 1)
        return (out.kind, out.dx, out.dy)

    def lap1_pair(self, seed, other_shift, rows=(LAP1_BEFORE, LAP1_AFTER), other_at=OTHER):
        """Three blocks follow the one-tile move UP; the block at ``other_at``
        shows its content at ``other_shift`` in the later frame (or nowhere)."""
        world = dark.dark_view(seed, dark.NEAR)
        other = textured(seed + 1, other_at)
        before = bytearray(max(a, b) for a, b in zip(world, other))
        after = self.move(world, 3)
        if other_shift is not None:
            after = put_block(after, other, *other_at, *other_shift)
        return self.pair(before, after, *rows)

    def test_TEST156_lap1_a_block_matching_two_tiles_left_does_not_keep_the_move_unknown(self):
        pair = self.lap1_pair(1561, (-18, 0))
        self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1))

    def test_TEST156_the_same_view_without_that_block_moves_as_before(self):
        pair = self.lap1_pair(1562, None)
        self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1))

    def test_TEST156_every_whole_tile_shift_the_tile_map_refutes(self):
        """Each vote exists (the core without the refutation keeps it
        UNKNOWN). At OTHER a block two tiles right is not comparable, so that
        shift uses a block one tile down and left of it."""
        cases = [(OTHER, shift) for shift in ((-9, 0), (9, 0), (-18, 0), (0, -9), (0, 18), (0, 0))]
        for other_at, shift in cases + [((148, 38), (18, 0))]:
            pair = self.lap1_pair(1563, shift, other_at=other_at)
            self.assertEqual(self.unrefuted_motion(*pair, 3), (UNKNOWN, 0, 0), shift)
            self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1), shift)

    def test_TEST156_a_vote_where_the_tile_map_overlaps_fifteen_cells_keeps_it_unknown(self):
        """Two tiles up from a block one tile below OTHER: there the lap-1
        maps overlap in 15 walls and floors, one fewer than a registration."""
        pair = self.lap1_pair(1563, (0, -18), other_at=(157, 38))
        self.assertEqual(self.motion(*pair, 3), (UNKNOWN, 0, 0))
        self.assertEqual(self.motion(*self.lap1_pair(1563, None, other_at=(157, 38)), 3), (MOVED, 0, -1))

    def test_TEST156_a_vote_at_a_part_tile_shift_keeps_it_unknown(self):
        """The camera between two cells: the tile map cannot refute it."""
        for shift in ((-4, 0), (5, 0), (0, -4), (13, 0), (-13, 0)):
            pair = self.lap1_pair(1564, shift)
            self.assertEqual(self.motion(*pair, 3), (UNKNOWN, 0, 0), shift)

    def test_TEST156_a_thin_tile_map_does_not_refute_a_vote_two_tiles_sideways(self):
        """The tile map refutes a shift only with as many cells as it needs
        to register one (the TEST140 rule for a competitor)."""
        pair = self.lap1_pair(1568, (-18, 0), (THIN_BEFORE, THIN_AFTER))
        self.assertEqual(self.motion(*pair, 3), (UNKNOWN, 0, 0))
        pair = self.lap1_pair(1568, None, (THIN_BEFORE, THIN_AFTER))
        self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1))
        pair = self.lap1_pair(1568, (9, 0), (THIN_BEFORE, THIN_AFTER))
        self.assertEqual(self.unrefuted_motion(*pair, 3), (UNKNOWN, 0, 0), 'the vote one tile sideways exists')
        self.assertEqual(self.motion(*pair, 3), (MOVED, 0, -1), 'one tile sideways overlaps 18 cells')

    def test_TEST156_two_dissenting_blocks_against_three_keep_it_unknown(self):
        """At least twice the votes of any other shift (TEST142) still holds."""
        world = dark.dark_view(1565, dark.NEAR[:2])
        others = ((157, 29), (166, 20))
        noise = dark.fill(bytearray([3] * (W * dark.H)), others, 1566)
        before = bytearray(max(a, b) for a, b in zip(world, noise))
        after = self.move(world, 3)
        for x0, y0 in others:
            after = put_block(after, noise, x0, y0, -18, 0)
        pair = self.pair(before, after, LAP1_BEFORE, LAP1_AFTER)
        self.assertEqual(self.motion(*pair, 3), (UNKNOWN, 0, 0))

    def test_TEST156_still_view_with_a_block_one_tile_up_is_still(self):
        """The TEST154 review case: three blocks, the third block's content
        one tile up. Two still blocks agree, the tile map registers at no
        shift and refutes one tile up."""
        rows = dark.room(1551)
        world = dark.dark_view(1551, dark.NEAR)
        after = bytearray(world)
        x0, y0 = dark.NEAR[2]
        for y in range(9):
            for x in range(9):
                after[(y0 - 9 + y) * W + x0 + x] = world[(y0 + y) * W + x0 + x]
                after[(y0 + y) * W + x0 + x] = 3
        self.assertEqual(self.motion(*self.pair(world, after, rows, rows), 3), (BLOCKED, 0, 0))

    def test_TEST156_a_comparable_block_that_disagrees_keeps_it_unknown(self):
        """Every block comparable at the chosen shift must agree (TEST154)."""
        world = dark.dark_view(1567, dark.NEAR)
        after = dark.light_up(self.move(world, 3), ((dark.NEAR[2][0], dark.NEAR[2][1] + 9),), 9)
        pair = self.pair(world, after, LAP1_BEFORE, LAP1_AFTER)
        self.assertEqual(self.motion(*pair, 3), (UNKNOWN, 0, 0))


# Only the TEST156 cases run here; the earlier cases run in their own modules.
for _name in [n for n in dir(registration.NativeTileRegistration154Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST156'):
        setattr(NativeCompetingVote156Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
