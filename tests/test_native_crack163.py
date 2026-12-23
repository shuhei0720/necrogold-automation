"""TEST163 (FR-163-CRACK-STOP): a cracked dirt wall or hardest wall ends the level.

The user, 2026-12-23: a crack on the hardest wall (brick look) or on a dirt
wall means the level is restarted whatever the gold wall says; a crack on a
stone-mixed wall (cobble look) goes on; a torch may cover part of the crack.
First version: the run stops and shows the reading so that it can be checked.

Two parts are pinned here.  The reading (``ng2_crack_scan_rgba``) on drawn
faces: the wall kind is read twice, from the crack's drawing and from the
wall's own colour, and only an agreeing dirt or hardest-wall reading is a
restart-class crack.  The real images are measured by ``tools/crack_corpus.py``
against ``tests/data/crack_labels.json``.  The controller entry point
(``ng2_controller_crack_at``): the report is taken only on the accepted floor
scene of a level in play, goods keep their priority, and a taken report stops
the run with reason ``crack`` through the ordinary finish (the game is held
with PAUSE, no other input).  TEST164 restarts the level instead: the tests of
the stop run on the core without that rule (tests/native_layers.py), the
restart is tested in tests/test_native_crack_restart164.py, and everything
else here holds for both versions.
"""
import ctypes as C
import hashlib
import re
import unittest
from copy import deepcopy
from pathlib import Path

from tests.native_layers import without_crack_restart
from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_initial_restart_controller117 as initial
from tests import test_native_passage072 as passage
from tests import test_native_restart_yield112 as restart_yield
from tests import test_native_still_frame155 as still155
from tests import test_native_upper_cadence141 as cadence
from tests import test_native_view074 as view

CORE = Path(__file__).resolve().parents[1] / 'patches' / 'loopctrl' / 'ngg2'
W, H = 896, 414
DIRT, BRICK, COBBLE = 1, 2, 3
CRACK = 21
PAUSE, MOVE = 2, 4
# Wall colours as the received images show them (r, g, b): a dirt wall, the
# hardest wall and the two tones of a stone-mixed wall (stones on earth).
DIRT_RGB, BRICK_RGB, STONE_RGB = (150, 105, 45), (205, 195, 170), (190, 180, 160)
INK = (12, 8, 5)
FLAME = (250, 150, 30)


class Match(C.Structure):
    _fields_ = [(name, C.c_int32) for name in (
        'x', 'y', 'kind', 'restart', 'score', 'second', 'visible', 'tile', 'brightness', 'stone')] + [
        ('scores', C.c_int32 * 3), ('ink', C.c_int32), ('thick', C.c_int32), ('compared', C.c_int32)]


class Scan(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('found', 'kind', 'x', 'y', 'score', 'visible', 'seen', 'count')] + [
        ('matches', Match * 8)]


class Crack(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('valid', 'kind', 'x', 'y', 'score', 'phase')] + [
        (name, C.c_uint64) for name in ('capture_id', 'prefix', 'at_ns')]


def drawings():
    """The three drawings of the product source: {kind: 36 rows of bit masks}."""
    source = (CORE / 'NG2Perception.c').read_text()
    table = re.search(r'ng2_crack_ink\[3\]\[36\]=\{(.*?)\};', source, re.S).group(1)
    values = [int(value, 16) for value in re.findall(r'0x([0-9a-f]+)ULL', table)]
    assert len(values) == 108
    return {kind: values[36*(kind-1):36*kind] for kind in (DIRT, BRICK, COBBLE)}


def points(rows):
    return {(x, y) for y, row in enumerate(rows) for x in range(36) if row >> x & 1}


def solid(ink):
    """How many pixels have their four neighbours set too (the stroke-width measure)."""
    return sum(1 for x, y in ink if {(x+1, y), (x-1, y), (x, y+1), (x, y-1)} <= ink)


def beside(drawing):
    """The pixels next to a drawing, inside the part of the face that is read."""
    around = {(x+dx, y+dy) for x, y in drawing for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    return sorted(p for p in around - drawing if 3 <= p[0] <= 32 and 3 <= p[1] <= 32)


def thinned(drawing, count):
    """``count`` pixels of a drawing that still touch every pixel of it."""
    ink = set(drawing)
    for pixel in sorted(drawing):
        rest = ink - {pixel}
        if len(ink) > count and all(any((x+dx, y+dy) in rest for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                                    for x, y in drawing):
            ink = rest
    assert len(ink) == count
    return ink


def thickened(drawing, count):
    """A drawing grown to ``count`` pixels without one solid pixel more."""
    ink = set(drawing)
    for pixel in beside(drawing):
        if len(ink) < count and solid(ink | {pixel}) == solid(drawing):
            ink.add(pixel)
    assert len(ink) == count
    return ink


def fattened(drawing, more):
    """A drawing with ``more`` solid pixels more than it has."""
    ink = set(drawing)
    while solid(ink) - solid(drawing) < more:
        spare = [p for p in beside(drawing) if p not in ink]
        ink.add(next((p for p in spare if solid(ink | {p}) == solid(ink) + 1), spare[0]))
    assert solid(ink) - solid(drawing) == more
    return ink


def in_view(drawing, box):
    """The most pixels of a drawing inside a box (left, right, top, bottom) at the nine placements."""
    left, right, top, bottom = box
    return max(sum(1 for x, y in drawing if 3 <= x <= 32 and 3 <= y <= 32
                   and left <= x+dx <= right and top <= y+dy <= bottom)
               for dx in (-1, 0, 1) for dy in (-1, 0, 1))


class Picture:
    """An opaque 896x414 picture and the scene reading that goes with it."""

    def __init__(self):
        self.pixels = bytearray(bytes((20, 14, 10, 255)) * (W * H))
        self.scene = native.Scene(abi_version=1, struct_size=C.sizeof(native.Scene), state=2, gold_state=1)
        self.scene.tiles[5*23+11] = 1

    def put(self, x, y, colour):
        if 0 <= x < W and 0 <= y < H:
            at = 4 * (y * W + x)
            self.pixels[at:at+3] = bytes(colour)

    def wall(self, cell, colour, tile, second=None):
        """A lit top face (and the cell's reading); ``second`` chequers a stone-mixed wall."""
        x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
        for y in range(36):
            for x in range(36):
                tone = second if second and (x // 6 + y // 6) % 2 else colour
                self.put(x0+x, y0+y, tone)
        self.scene.tiles[(cell[1]+5)*23 + cell[0]+11] = tile
        return self

    def crack(self, cell, rows, dx=0, dy=0, keep=lambda x, y: True, colour=INK):
        x0, y0 = 448 + 36*cell[0] - 18 + dx, 207 + 36*cell[1] - 23 + dy
        for y, row in enumerate(rows):
            for x in range(36):
                if row >> x & 1 and keep(x, y):
                    self.put(x0+x, y0+y, colour)
        return self

    def spots(self, cell, pixels, colour=INK):
        x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
        for x, y in pixels:
            self.put(x0+x, y0+y, colour)
        return self

    def cover_all_but(self, cell, box):
        """Flames whose cover (4 px to each side, 2 rows up, 10 rows down) leaves only a box in view."""
        left, right, top, bottom = box
        return self.spots(cell, [(x, y) for y in range(-12, 37) for x in range(-5, 41)
                                 if x+4 < left or x-4 > right or y+10 < top or y-2 > bottom], FLAME)

    def torch(self, cell, left=11, right=19, top=-8, bottom=10):
        """A flame over the upper middle of the face (its holder hangs below it)."""
        x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
        for y in range(top, bottom):
            for x in range(left, right):
                self.put(x0+x, y0+y, FLAME)
        return self


class NativeCrackReading163Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)

    @classmethod
    def scan_of(cls, picture, scene=None):
        cls.lib.ng2_crack_scan_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t,
                                                 C.POINTER(native.Scene), C.POINTER(Scan)]
        out = Scan()
        raw = bytes(picture.pixels)
        result = cls.lib.ng2_crack_scan_rgba(C.create_string_buffer(raw, len(raw)), len(raw), W*4,
                                             C.byref(picture.scene if scene is None else scene), C.byref(out))
        return result, out

    def found(self, picture):
        result, out = self.scan_of(picture)
        self.assertEqual(0, result)
        return (out.found, out.kind, out.x, out.y) if out.found else None

    def listed(self, picture):
        _result, out = self.scan_of(picture)
        return [(m.kind, m.x, m.y, m.restart) for m in out.matches[:out.count]]

    def test_TEST163_a_crack_on_a_dirt_wall_and_on_the_hardest_wall_is_restart_class(self):
        ink = drawings()
        for kind, colour, tile in ((DIRT, DIRT_RGB, 4), (BRICK, BRICK_RGB, 3)):
            for cell in ((3, -1), (-6, 2), (0, 3), (10, 2)):
                with self.subTest(kind=kind, cell=cell):
                    picture = Picture().wall(cell, colour, tile).crack(cell, ink[kind])
                    self.assertEqual((1, kind, cell[0], cell[1]), self.found(picture))
                    _result, out = self.scan_of(picture)
                    self.assertEqual((1, C.sizeof(Scan), 1000), (out.abi_version, out.struct_size, out.score))
                    self.assertEqual((1, 1000), (out.matches[0].restart, out.matches[0].visible))

    def test_TEST163_a_crack_on_a_stone_mixed_wall_goes_on(self):
        ink = drawings()
        cell = (2, 1)
        for tile in (4, 3):
            with self.subTest(tile=tile):
                picture = Picture().wall(cell, STONE_RGB, tile, second=DIRT_RGB).crack(cell, ink[COBBLE])
                self.assertIsNone(self.found(picture))
                self.assertEqual([(COBBLE, 2, 1, 0)], self.listed(picture))

    def test_TEST163_the_drawing_and_the_wall_colour_must_name_the_same_kind(self):
        ink = drawings()
        cell = (4, 0)
        cases = (
            ('the hardest wall\'s drawing on a stone-mixed wall', BRICK, STONE_RGB, DIRT_RGB),
            ('the dirt drawing on a stone-mixed wall', DIRT, STONE_RGB, DIRT_RGB),
            ('the hardest wall\'s drawing on a dirt wall', BRICK, DIRT_RGB, None),
            ('the dirt drawing on the hardest wall', DIRT, BRICK_RGB, None),
            ('the stone-mixed drawing on a dirt wall', COBBLE, DIRT_RGB, None),
            ('the stone-mixed drawing on the hardest wall', COBBLE, BRICK_RGB, None))
        for name, kind, colour, second in cases:
            with self.subTest(case=name):
                picture = Picture().wall(cell, colour, 4, second=second).crack(cell, ink[kind])
                self.assertIsNone(self.found(picture))
                self.assertTrue(all(not restart for _k, _x, _y, restart in self.listed(picture)))

    def test_TEST163_a_wall_without_a_crack_and_a_partial_drawing_are_no_crack(self):
        ink = drawings()
        cell = (3, -1)
        for kind, colour in ((DIRT, DIRT_RGB), (BRICK, BRICK_RGB)):
            with self.subTest(kind=kind, case='plain wall'):
                self.assertIsNone(self.found(Picture().wall(cell, colour, 4)))
            with self.subTest(kind=kind, case='upper half only'):
                picture = Picture().wall(cell, colour, 4).crack(cell, ink[kind], keep=lambda x, y: y < 15)
                self.assertIsNone(self.found(picture))
            with self.subTest(kind=kind, case='much other dark'):
                picture = Picture().wall(cell, colour, 4).crack(cell, ink[kind])
                x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
                for y in range(4, 12):
                    for x in range(4, 30):
                        picture.put(x0+x, y0+y, INK)
                self.assertIsNone(self.found(picture))

    def test_TEST163_one_pixel_off_is_read_and_three_are_not(self):
        ink = drawings()
        cell = (3, -1)
        for shift, expected in (((1, 0), True), ((-1, 1), True), ((0, -1), True), ((3, 0), False), ((0, 3), False)):
            with self.subTest(shift=shift):
                picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK], *shift)
                self.assertEqual((1, BRICK, 3, -1) if expected else None, self.found(picture))

    def test_TEST163_a_torch_over_part_of_the_crack(self):
        ink = drawings()
        cell = (0, 3)
        picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK]).torch(cell)
        self.assertEqual((1, BRICK, 0, 3), self.found(picture))
        _result, out = self.scan_of(picture)
        self.assertLess(out.visible, 700, 'the flame and its holder hide part of the drawing')
        self.assertGreaterEqual(out.visible, 250)
        with self.subTest(case='a flame from the wall below'):
            picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).torch(cell, top=28, bottom=36)
            self.assertEqual((1, DIRT, 0, 3), self.found(picture))
        with self.subTest(case='too little of the drawing in view'):
            picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK]).torch(cell, left=4, right=32,
                                                                                  top=-8, bottom=24)
            self.assertIsNone(self.found(picture))
        with self.subTest(case='a gold wall above is no flame'):
            picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT])
            x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
            for y in range(-12, 1):
                for x in range(36):
                    picture.put(x0+x, y0+y, (235, 200, 60))
            _result, out = self.scan_of(picture)
            self.assertEqual((1, 1000), (out.found, out.visible))

    def test_TEST163_only_a_lit_wall_cell_of_a_floor_scene_is_judged(self):
        ink = drawings()
        cell = (3, -1)
        with self.subTest(case='a dark wall'):
            dark = tuple(v // 4 for v in DIRT_RGB)
            self.assertIsNone(self.found(Picture().wall(cell, dark, 4).crack(cell, ink[DIRT])))
        for tile in (0, 1, 2, 5, 6):
            with self.subTest(case='not a wall reading', tile=tile):
                self.assertIsNone(self.found(Picture().wall(cell, DIRT_RGB, tile).crack(cell, ink[DIRT])))
        with self.subTest(case='the player\'s cell'):
            self.assertIsNone(self.found(Picture().wall((0, 0), DIRT_RGB, 4).crack((0, 0), ink[DIRT])))
        with self.subTest(case='under the fixed overlays'):
            self.assertIsNone(self.found(Picture().wall((-10, -4), DIRT_RGB, 4).crack((-10, -4), ink[DIRT])))
        for state in (0, 1):
            with self.subTest(case='not a floor scene', state=state):
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT])
                picture.scene.state = state
                self.assertEqual((0, 0), (self.scan_of(picture)[0], self.scan_of(picture)[1].found))

    def spot(self, picture, cell, pixels, colour=INK):
        return picture.spots(cell, pixels, colour)

    def box(self, left, top, width, height):
        return [(x, y) for y in range(top, top+height) for x in range(left, left+width)]

    def test_TEST163_a_dark_blob_on_a_wall_is_no_crack(self):
        # Review of TEST163 (reading, P1-1): a solid dark shape over the middle
        # of a dirt wall covered and "explained" the thin dirt drawing within
        # the 1 px tolerance (4x10 px scored 0.80, 5x12 px 0.83).  A crack is
        # drawn in thin strokes; a blob is not.
        cell = (3, -1)
        for colour, tile in ((DIRT_RGB, 4), (BRICK_RGB, 3)):
            for left, top, width, height in ((14, 14, 4, 10), (15, 15, 5, 12), (13, 13, 6, 12), (14, 12, 7, 14)):
                with self.subTest(colour=colour, blob=(left, top, width, height)):
                    picture = self.spot(Picture().wall(cell, colour, tile), cell, self.box(left, top, width, height))
                    self.assertIsNone(self.found(picture))
                    self.assertTrue(all(not restart for _k, _x, _y, restart in self.listed(picture)))

    def test_TEST163_a_few_dark_specks_are_no_crack(self):
        # Review of TEST163 (reading, P1-2): each dark pixel "found" up to nine
        # pixels of a drawing, so five specks scored 0.87 on a dirt wall and two
        # specks beside a torch 0.86.  A crack shows about as much ink as its
        # drawing has in view.
        cell = (3, -1)
        cases = (
            ('dirt, five specks', DIRT_RGB, 4, [(15, 19), (18, 24), (18, 15), (12, 12), (13, 16)], None),
            ('dirt, two specks beside a torch', DIRT_RGB, 4, [(18, 24), (15, 19)], (14, 17, -2, 9)),
            ('hardest, three specks beside a torch', BRICK_RGB, 3, [(18, 24), (8, 28), (21, 25)], (9, 24, 7, 13)))
        for name, colour, tile, specks, flame in cases:
            with self.subTest(case=name):
                picture = Picture().wall(cell, colour, tile)
                if flame:
                    picture.torch(cell, *flame)
                self.spot(picture, cell, specks)
                self.assertIsNone(self.found(picture))
                self.assertTrue(all(not restart for _k, _x, _y, restart in self.listed(picture)))

    def test_TEST163_a_stone_mixed_crack_mostly_under_a_torch_is_not_read_as_the_hardest_wall(self):
        # Review of TEST163 (reading, P2-1): with the stone-mixed drawing mostly
        # hidden it was not compared at all, and its visible strokes scored 0.87
        # on the hardest wall's drawing when the wall left in view was all stone.
        ink = drawings()
        cell = (0, 3)
        picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[COBBLE]).torch(cell, 1, 16, 8, 25)
        self.assertIsNone(self.found(picture))
        self.assertTrue(all(not restart for _k, _x, _y, restart in self.listed(picture)))

    def test_TEST163_the_stone_mixed_drawing_is_compared_where_the_selected_drawing_scored(self):
        # Review of TEST163, round 2 (reading, P1): "compared" was collected over all nine
        # placements.  Under this torch the stone-mixed drawing has too little in view where
        # the hardest wall's drawing scores best (22 of the 24 pixels it needs) and enough only
        # one pixel to the right, where it scores low: the crack read as the hardest wall's.
        ink = drawings()
        cell = (3, -1)
        picture = Picture().wall(cell, (205, 195, 170), 3).crack(cell, ink[COBBLE], dx=-1, dy=-1)
        picture.torch(cell, 2, 15, 6, 28)
        match = self.reading(picture)
        self.assertEqual((BRICK, 866, 1000), (match.kind, match.score, match.stone),
            'the stone-coloured wall left in view and the strokes left in view fit the hardest wall')
        self.assertEqual(0, match.compared & 4,
            'the stone-mixed drawing was not comparable at the placement of that score')
        self.assertEqual(0, match.restart)
        self.assertIsNone(self.found(picture))

    def reading(self, picture):
        _result, out = self.scan_of(picture)
        self.assertEqual(1, out.count)
        return out.matches[0]

    def test_TEST163_the_three_drawings_are_the_ones_measured_on_the_received_images(self):
        ink = drawings()
        self.assertEqual({DIRT: 30, BRICK: 64, COBBLE: 96}, {kind: len(points(rows)) for kind, rows in ink.items()})
        text = ' '.join('%09x' % value for kind in (DIRT, BRICK, COBBLE) for value in ink[kind])
        self.assertEqual('7dded42a67575a7b9c22d51c328ae37c5f35959bf54540517947b8f1609d7425',
                         hashlib.sha256(text.encode()).hexdigest())

    def test_TEST163_bounds_of_the_wall_brightness_and_of_what_counts_as_ink(self):
        ink = drawings()
        cell = (3, -1)
        for top, expected in ((60, True), (59, False)):
            with self.subTest(case='a wall is judged from brightness 60', top=top):
                picture = Picture().wall(cell, (top, top*7//10, top*3//10), 4).crack(cell, ink[DIRT], colour=(8, 5, 3))
                self.assertEqual((1, DIRT, 3, -1) if expected else None, self.found(picture))
        for dark, expected in ((27, True), (28, False)):
            with self.subTest(case='ink is at most 18% of the wall brightness (150: 27)', dark=dark):
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT], colour=(dark, 20, 10))
                self.assertEqual((1, DIRT, 3, -1) if expected else None, self.found(picture))
        for dark, expected in ((10, True), (11, False)):
            with self.subTest(case='on the dimmest judged wall (60: 10)', dark=dark):
                picture = Picture().wall(cell, (60, 42, 18), 4).crack(cell, ink[DIRT], colour=(dark, 5, 3))
                self.assertEqual((1, DIRT, 3, -1) if expected else None, self.found(picture))

    def test_TEST163_the_outer_three_pixels_of_a_face_are_not_read(self):
        # The shade of the neighbouring walls falls on the rim of a face.
        ink = drawings()
        cell = (3, -1)
        rim = [(x, y) for y in range(36) for x in range(36) if min(x, y, 35-x, 35-y) < 3]
        cases = (('a dark rim three pixels wide', rim, True),
                 ('dark columns 3 and 32', [(x, y) for y in range(5, 31) for x in (3, 32)], False),
                 ('dark rows 3 and 32', [(x, y) for x in range(5, 31) for y in (3, 32)], False))
        for name, dark, expected in cases:
            with self.subTest(case=name):
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).spots(cell, dark)
                self.assertEqual((1, DIRT, 3, -1) if expected else None, self.found(picture))
                if expected:
                    match = self.reading(picture)
                    self.assertEqual((1000, 1000), (match.score, match.ink))

    def test_TEST163_bound_of_the_score(self):
        # Seven dark pixels away from the 30 px drawing leave 30/37 = 0.810 of
        # the ink explained, eight 30/38 = 0.789: the bound is 0.800.
        ink = drawings()
        cell = (3, -1)
        away = [(5+4*n, 5) for n in range(7)] + [(5, 30)]
        for count, expected in ((7, True), (8, False)):
            with self.subTest(count=count):
                match = self.reading(Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).spots(cell, away[:count]))
                self.assertEqual((1000*30//(30+count), expected), (match.score, bool(match.restart)))
        # A reading is listed for the audit from 0.500: 30 px away leave 30/60, 31 px 30/61.
        far = [(x, y) for x in (29, 31) for y in range(4, 32, 2)] + [(27, y) for y in range(12, 23, 2)]
        for count, listed in ((30, [(DIRT, 500, 0)]), (31, [])):
            with self.subTest(count=count):
                _result, out = self.scan_of(Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).spots(cell, far[:count]))
                self.assertEqual(listed, [(m.kind, m.score, m.restart) for m in out.matches[:out.count]])

    def test_TEST163_bounds_of_the_ink_amount_and_of_the_stroke_width(self):
        ink = drawings()
        cell = (3, -1)
        dirt = points(ink[DIRT])
        cases = (
            ('18 of the 30 pixels, every stroke still touched', thinned(dirt, 18), 600, 0, True),
            ('17 of the 30 pixels', thinned(dirt, 17), 566, 0, False),
            ('48 pixels along the strokes', thickened(dirt, 48), 1600, 0, True),
            ('49 pixels along the strokes', thickened(dirt, 49), 1633, 0, False),
            ('five solid pixels more than the drawing', fattened(dirt, 5), None, 5, True),
            ('six solid pixels more than the drawing', fattened(dirt, 6), None, 6, False))
        for name, pixels, amount, thick, expected in cases:
            with self.subTest(case=name):
                match = self.reading(Picture().wall(cell, DIRT_RGB, 4).spots(cell, pixels))
                self.assertEqual((DIRT, 1000, thick), (match.kind, match.score, match.thick))
                self.assertEqual(1000*len(pixels)//30 if amount is None else amount, match.ink)
                self.assertTrue(600 <= match.ink <= 1600 or thick == 0)
                self.assertEqual(expected, bool(match.restart))
        brick = points(ink[BRICK])
        for more, expected in ((5, True), (6, False)):
            with self.subTest(case='the hardest wall', more=more):
                match = self.reading(Picture().wall(cell, BRICK_RGB, 3).spots(cell, fattened(brick, more)))
                self.assertEqual((BRICK, more, expected), (match.kind, match.thick, bool(match.restart)))

    def test_TEST163_bounds_of_the_wall_colour(self):
        # The share of stone-coloured pixels among the wall pixels in view:
        # a dirt wall up to 0.250, the hardest wall from 0.800.
        ink = drawings()
        cell = (3, -1)
        cases = ((DIRT, DIRT_RGB, BRICK_RGB, 4, ((218, 250, True), (219, 251, False))),
                 (BRICK, BRICK_RGB, DIRT_RGB, 3, ((167, 800, True), (168, 799, False))))
        for kind, wall, other, tile, counts in cases:
            drawing = points(ink[kind])
            spare = [(x, y) for y in range(3, 33) for x in range(3, 33) if (x, y) not in drawing]
            for count, stone, expected in counts:
                with self.subTest(kind=kind, count=count):
                    match = self.reading(Picture().wall(cell, wall, tile).crack(cell, ink[kind])
                                         .spots(cell, spare[:count], other))
                    self.assertEqual((kind, 1000, stone, expected),
                                     (match.kind, match.score, match.stone, bool(match.restart)))

    def test_TEST163_the_wall_colour_is_read_on_a_third_of_the_face_or_not_at_all(self):
        # Review of TEST163 (reading, P2-2): with little of the wall in view
        # the colour was read from what was left, and from nothing as "dirt".
        ink = drawings()
        cell = (3, -1)
        speck = [(10, 28)]
        cases = (('300 wall pixels in view', (9, 23, 9, 30), [], 0, True),
                 ('299 wall pixels in view', (9, 23, 9, 30), speck, -1, False),
                 ('the same speck with a row more in view', (9, 23, 9, 31), speck, 0, True))
        for name, box, extra, stone, expected in cases:
            with self.subTest(case=name):
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).spots(cell, extra)
                match = self.reading(picture.cover_all_but(cell, box))
                self.assertEqual((DIRT, stone, expected), (match.kind, match.stone, bool(match.restart)))
                self.assertGreaterEqual(match.score, 800)

    def test_TEST163_what_a_flame_covers(self):
        # One flame pixel covers 4 px to each side, 2 rows above and 10 rows
        # below it.  Stone-coloured pixels on the ring around that cover and
        # dirt-coloured ones under it: the stone share is exact only when the
        # cover is exactly that box.
        ink = drawings()
        cell = (3, -1)
        cases = (('a flame on the face', (27, 20), (23, 31, 18, 30)),
                 ('a flame above the face', (16, -5), (12, 20, 3, 5)),
                 ('a flame below the face', (16, 34), (12, 20, 32, 32)))
        for name, flame, (left, right, top, bottom) in cases:
            with self.subTest(case=name):
                ring = [(x, y) for y in range(top-1, bottom+2) for x in range(left-1, right+2)
                        if 3 <= x <= 32 and 3 <= y <= 32 and not (left <= x <= right and top <= y <= bottom)]
                covered = (right-left+1) * (bottom-top+1)
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).spots(cell, ring, BRICK_RGB)
                match = self.reading(picture.spots(cell, [flame], FLAME))
                self.assertEqual((1000, 1000*len(ring)//(900-covered-30)), (match.visible, match.stone))

    def test_TEST163_bounds_of_the_part_of_a_drawing_in_view(self):
        # A drawing is compared with at least a quarter of its pixels and at
        # least 14 of them in view: 14 of the dirt drawing's 30, 16 of the
        # hardest wall's 64, 24 of the stone-mixed wall's 96.
        ink = drawings()
        cell = (3, -1)
        cases = ((DIRT, DIRT_RGB, (3, 16, 3, 18), 14, True), (DIRT, DIRT_RGB, (3, 15, 3, 19), 13, False),
                 (BRICK, BRICK_RGB, (3, 13, 3, 21), 16, True), (BRICK, BRICK_RGB, (3, 13, 10, 21), 15, False),
                 (COBBLE, STONE_RGB, (3, 9, 3, 31), 24, True), (COBBLE, STONE_RGB, (3, 9, 3, 28), 23, False))
        for kind, wall, box, count, expected in cases:
            with self.subTest(kind=kind, count=count):
                self.assertEqual(count, in_view(points(ink[kind]), box))
                picture = Picture().wall(cell, wall, 4).crack(cell, ink[kind]).cover_all_but(cell, box)
                _result, out = self.scan_of(picture)
                # A drawing with too little in view is not scored at any placement.
                scored = [m.scores[kind-1] > 0 for m in out.matches[:out.count]]
                self.assertEqual([True] if expected else [False] * out.count, scored)
                self.assertEqual(0, out.found, 'too little of the wall is in view to read its colour')

    def test_TEST163_the_strongest_restart_class_crack_whatever_the_scan_order(self):
        # Rows are scanned from the top, cells from the left.
        ink = drawings()
        away = [(5+4*n, 5) for n in range(5)]
        for weaker, stronger in (((3, -2), (-4, 2)), ((-4, 2), (3, -2)), ((2, 1), (6, 1)), ((6, 1), (2, 1))):
            with self.subTest(weaker=weaker, stronger=stronger):
                picture = Picture().wall(weaker, DIRT_RGB, 4).crack(weaker, ink[DIRT]).spots(weaker, away) \
                    .wall(stronger, BRICK_RGB, 3).crack(stronger, ink[BRICK])
                _result, out = self.scan_of(picture)
                self.assertEqual((1, BRICK, stronger[0], stronger[1], 1000), (out.found, out.kind, out.x, out.y, out.score))
                self.assertEqual([(BRICK, 1000, 1), (DIRT, 857, 1)],
                                 [(m.kind, m.score, m.restart) for m in out.matches[:out.count]])

    def test_TEST163_the_strongest_restart_class_crack_and_invalid_input(self):
        ink = drawings()
        picture = Picture().wall((3, -1), DIRT_RGB, 4).crack((3, -1), ink[DIRT]) \
            .wall((-4, 2), BRICK_RGB, 3).crack((-4, 2), ink[BRICK], keep=lambda x, y: (x, y) != (20, 14)) \
            .wall((6, 1), STONE_RGB, 4, second=DIRT_RGB).crack((6, 1), ink[COBBLE])
        _result, out = self.scan_of(picture)
        self.assertEqual((1, DIRT, 3, -1, 3, 3), (out.found, out.kind, out.x, out.y, out.seen, out.count))
        self.assertEqual([1, 1, 0], [m.restart for m in out.matches[:3]])
        raw = bytes(picture.pixels)
        buffer = C.create_string_buffer(raw, len(raw))
        scan = self.lib.ng2_crack_scan_rgba
        out = Scan()
        self.assertEqual(-1, scan(buffer, len(raw)-4, W*4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual((0, C.sizeof(Scan)), (out.found, out.struct_size))
        self.assertEqual(-1, scan(buffer, len(raw), W*4-4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual(-1, scan(None, len(raw), W*4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual(-1, scan(buffer, len(raw), W*4, None, C.byref(out)))
        self.assertEqual(-1, scan(buffer, len(raw), W*4, C.byref(picture.scene), None))
        wrong = native.Scene.from_buffer_copy(bytes(picture.scene))
        wrong.struct_size -= 1
        self.assertEqual(-1, scan(buffer, len(raw), W*4, C.byref(wrong), C.byref(out)))


class InitialRestartCrack163Tests(type('Initial117', (initial.NativeInitialRestartController117Tests,),
        {name: None for name in dir(initial.NativeInitialRestartController117Tests) if name.startswith('test')})):
    """Review of TEST163 (safety, F2): the floor before the designated first restart takes no report.

    A run starts from the pause screen of a level in play and restarts it
    first (the user, 2026-11-18).  That floor is left by the restart anyway; a
    stop on it would end the run before the first level it was started for.
    """

    def test_TEST163_the_floor_before_the_first_restart_takes_no_report(self):
        report = self.lib.ng2_controller_crack_at
        report.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_int32, C.c_int32, C.c_int32, C.c_int32,
                           C.c_uint64]
        for candidate in (False, True):
            with self.subTest(candidate=candidate):
                self.setUp()
                scene = self.floor(candidate=candidate)
                self.assertEqual(1, self.observe(scene))
                status = self.h.status()
                walls = [(i % 23 - 11, i // 23 - 5) for i in range(230)
                         if scene.tiles[i] in (3, 4) and i != 5*23+11]
                self.assertTrue(walls)
                for x, y in walls[:4]:
                    self.assertEqual(0, report(self.h.engine, status.last_capture_id, status.last_completed_id,
                                               DIRT, x, y, 900, self.h.now))
                self.assertEqual((0, 0), (self.h.status().reason, self.h.status().terminal))


def report_at(test, cell, kind=DIRT):
    """Report a crack at ``cell`` for the scene the controller holds (h harness)."""
    h, report = test.h, test.lib.ng2_controller_crack_at
    report.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_int32, C.c_int32, C.c_int32, C.c_int32, C.c_uint64]
    status = h.status()
    return report(h.engine, status.last_capture_id, status.last_completed_id, kind, cell[0], cell[1], 900, h.now)


def crack_record(test):
    test.lib.ng2_controller_crack.argtypes = [C.c_void_p, C.POINTER(Crack)]
    out = Crack()
    test.lib.ng2_controller_crack(test.h.engine, C.byref(out))
    return out


class GoodsPriorityCrack163Tests(unittest.TestCase):
    """Review of TEST163 (coverage, P0-2): goods in view keep their priority on the phone's profile.

    The stop tests below use the plain controller, which ends a run itself as
    soon as goods are read.  The phone runs the cycle profile: goods start a
    judgement job and the run goes on.  With a job pending, on a frame whose
    goods are partly or fully in view, a report is refused, changes nothing,
    and the job is judged as usual.  The set-ups are the product-core ones of
    tests.test_native_still_frame155 (goods bound on the still frame).
    """


    def refused_then_judged(self, latest, goods):
        h, q = self.h, self.q
        job = q.cycle()
        self.assertEqual((1, h.number, goods), (job.pending, job.capture_id, h._last_fixture_scene.goods))
        walls = [cell for cell, kind in sorted(latest.tiles.items()) if kind in ('dirt', 'stone') and cell != (0, 0)]
        self.assertTrue(walls)
        before = (bytes(h.status()), bytes(q.cycle()))
        for cell in walls[:3]:
            for kind in (DIRT, BRICK):
                self.assertEqual(0, report_at(self, cell, kind))
        self.assertEqual(before, (bytes(h.status()), bytes(q.cycle())), 'a refused report changes nothing')
        self.assertEqual(0, crack_record(self).valid)
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, job.job_id, job.capture_id,
                                                                    job.prefix, h.now))
        value = cycle.Result(abi=1, size=C.sizeof(cycle.Result), outcome=0, coverage=1, selected_row=-1,
                             selected_partial=-1, started_ns=h.now, finished_ns=h.now+1)
        h.now += 2
        self.assertEqual(1, self.lib.ng2_controller_cycle_assess(h.engine, job.job_id, job.capture_id, job.prefix,
                                                                h.now, C.byref(value)))
        self.assertEqual((0, job.job_id), (q.cycle().pending, q.cycle().job_id), 'the job is judged as usual')
        self.assertNotEqual(CRACK, h.status().reason)



class PartialGoodsPriorityCrack163Tests(GoodsPriorityCrack163Tests):
    S = still155.EntryStillFrame155Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp = S.setUp
    fresh, origin, ticket, waiting, bounded = S.fresh, S.origin, S.ticket, S.waiting, S.bounded

    def test_TEST163_goods_partly_in_view_under_a_pending_job(self):
        h = self.h
        single = still155.still_results(h)
        terrain = self.origin()
        command = self.ticket(terrain)
        h.observed_result = single
        h.ack(command)
        latest = native.translated(terrain, 3)
        latest.goods = 'partial'
        h.observed_result(command, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        self.refused_then_judged(latest, 1)



class FullGoodsPriorityCrack163Tests(GoodsPriorityCrack163Tests):
    S = still155.LowerStillFrame155Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp = S.setUp
    exact_mask, lower_source, assess_partial, move = S.exact_mask, S.lower_source, S.assess_partial, S.move

    def test_TEST163_goods_fully_in_view_under_a_pending_job(self):
        h, f = self.h, self.f
        single = still155.still_results(h)
        source, _opening = self.lower_source()
        self.assertEqual(1, f.p.observe(source))
        at_gate = f.actual_move(source, h.next_move(source))
        self.assess_partial(at_gate)
        self.assertEqual(1, f.p.observe(at_gate))
        interior = f.actual_move(at_gate, h.next_move(at_gate))
        self.assess_partial(interior)
        self.assertEqual(1, f.p.observe(interior))
        lower_view = self.move(interior, h.next_move(interior))
        self.assess_partial(lower_view)
        self.assertEqual(1, f.p.observe(lower_view))
        further = h.next_move(lower_view)
        h.observed_result = single
        latest = native.translated(lower_view, further.direction)
        latest.protected = self.exact_mask({p for p, k in latest.tiles.items() if k == 'item'})
        latest.goods = 'visible'
        # The shop views of the fixtures have gold walls only: one stone wall cell far from the goods.
        far = next(cell for cell in ((10, 4), (-10, 4), (10, -4), (-10, -4)) if cell not in latest.tiles)
        latest.tiles[far] = 'stone'
        h.ack(further)
        h.observed_result(further, latest)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        self.refused_then_judged(latest, 2)


del GoodsPriorityCrack163Tests


class ShopRouteCrack163Tests(still155.reuse(cadence.NativeUpperCadence141Tests)):
    """Review of TEST163 (coverage, P0-3): a shop route between its steps takes no report.

    Between two steps of the upper route the goods are partly in view and the
    route owns the next step.  A report there would end the run in front of a
    shop.  (The walk is the product-core one of
    tests.test_native_still_frame155.UpperCadenceStillFrame155Tests.  In this
    state and with a pending job the hold itself already refuses a report; the
    goods and owner conditions of the report are a second guard behind it.
    Only the restart yield below is refused by its owner condition alone.)
    """

    def test_TEST163_between_two_steps_of_the_upper_route(self):
        h = self.h
        single = still155.still_after_ack(h, self.u)
        source, _base = self.u.pending(1)
        h.observe_actual = single
        command = self.u.ticket(source)
        self.phone_ack(command, source)
        latest = native.translated(source, 1)
        latest.tiles[native.DIRS[1]] = 'floor'
        latest.protected = self.u.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
        far = next(cell for cell in ((10, 4), (-10, 4), (10, -4), (-10, -4)) if cell not in latest.tiles)
        latest.tiles[far] = 'stone'
        h.now = command.target_ns + cadence.MOVED_COMMIT_AFTER_TARGET
        self.phone_frame(latest)
        h.now += cadence.FRAME_INTERVAL
        self.phone_frame(latest)
        self.u.assess(latest)
        status = h.status()
        self.assertEqual((0, 0, 0), (status.terminal, status.input_state, status.goods))
        before = (bytes(status), bytes(self.q.cycle()))
        for kind in (DIRT, BRICK):
            self.assertEqual(0, report_at(self, far, kind))
        self.assertEqual(before, (bytes(h.status()), bytes(self.q.cycle())))
        self.assertEqual(0, crack_record(self).valid)
        following = self.phone_ticket(latest, command.target_ns)
        self.assertEqual((4, 1), (following.kind, following.direction), 'the route issues its next step')


class RestartYieldCrack163Tests(type('Yield112', (restart_yield.NativeRestartYield112Tests,),
        {name: None for name in dir(restart_yield.NativeRestartYield112Tests) if name.startswith('test')})):
    """Review of TEST163 (coverage, P0-3): a pending restart yield owns the new floor.

    After a restart the yield holds the first floor of the new level until
    its permit is given or refused (TEST112).  That frame has no goods in
    view, so only the owner clause of the report refuses here.  The fixture is
    TEST112's own (its walk binds goods on a step's frame, its layer).
    """

    def test_TEST163_a_pending_restart_yield_takes_no_report(self):
        _old, _restart, floor, _capture, _start = self.new_floor()
        self.assertEqual((1, 0), (self.state().pending, floor.goods))
        walls = [(i % 23 - 11, i // 23 - 5) for i in range(230) if floor.tiles[i] in (3, 4) and i != 5*23+11]
        self.assertTrue(walls)
        before = (bytes(self.h.status()), bytes(self.q.cycle()), bytes(self.state()))
        for cell in walls[:3]:
            self.assertEqual(0, report_at(self, cell))
        self.assertEqual(before, (bytes(self.h.status()), bytes(self.q.cycle()), bytes(self.state())))
        self.assertEqual(0, crack_record(self).valid)
        self.assertEqual(1, self.permit(), 'the yield goes on as before')


@without_crack_restart('test_TEST163_a_report_on_the_accepted_floor_stops_the_run_with_the_crack_reason',
                       'test_TEST163_a_reserved_step_that_was_never_sent_is_retired_by_the_stop',
                       'test_TEST163_between_steps_of_a_walk')
class NativeCrackStop163Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    setUp = native.NativeControllerTests.setUp
    status = native.NativeControllerTests.status
    events = native.NativeControllerTests.events
    tick = native.NativeControllerTests.tick
    ack = native.NativeControllerTests.ack
    fresh_engine = native.NativeControllerTests.fresh_engine
    all_public_bytes = view.NativeView074Tests.all_public_bytes
    recovery = view.NativeView074Tests.recovery
    recovery_samples = view.NativeView074Tests.recovery_samples
    motion_wait = passage.NativePassage072Tests.motion_wait
    scene = passage.NativePassage072Tests.scene
    observe = passage.NativePassage072Tests.observe
    fit_clear = passage.NativePassage072Tests.fit_clear
    next_operation = passage.NativePassage072Tests.next_operation
    next_move = passage.NativePassage072Tests.next_move
    moved = passage.NativePassage072Tests.moved

    def report(self, kind=DIRT, cell=(3, -1), score=950, capture=None, prefix=None, now=None):
        lib, status = self.lib, self.status()
        lib.ng2_controller_crack_at.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_int32, C.c_int32,
                                                C.c_int32, C.c_int32, C.c_uint64]
        return lib.ng2_controller_crack_at(self.engine,
            status.last_capture_id if capture is None else capture,
            status.last_completed_id if prefix is None else prefix, kind, cell[0], cell[1], score,
            self.now if now is None else now)

    def record(self):
        self.lib.ng2_controller_crack.argtypes = [C.c_void_p, C.POINTER(Crack)]
        out = Crack()
        self.lib.ng2_controller_crack(self.engine, C.byref(out))
        return out

    def walking(self):
        """A passage room with a dirt wall at (3,*) and a stone wall cell, fitted and ready to walk."""
        terrain = passage.passage_room((-3, 0))
        terrain.tiles[(3, 1)] = 'stone'
        return self.fit_clear(terrain)

    def refused(self, **kwargs):
        before = self.all_public_bytes()
        self.assertEqual(0, self.report(**kwargs))
        self.assertEqual(before, self.all_public_bytes(), 'a refused report changes nothing')
        self.assertEqual(0, self.record().valid)

    def stop(self, terrain):
        """The ordinary finish: the game is held with PAUSE and the run ends with the reason."""
        inputs = self.status().inputs
        pause = self.next_operation(terrain)
        self.assertEqual(PAUSE, pause.kind, 'a stop holds the game with PAUSE and sends nothing else')
        self.ack(pause)
        self.now += 2
        self.observe(self.scene(terrain, state=1))
        for _ in range(8):
            if self.status().terminal:
                break
            self.now += 10_000_000
            self.tick()
        status = self.status()
        self.assertEqual((1, CRACK, 0, inputs), (status.terminal, status.reason, status.goods, status.inputs),
            'the holding PAUSE is not a game input')
        self.assertEqual(PAUSE, self.events()[-1].command.kind)
        name = self.lib.ng2_reason_name
        name.argtypes, name.restype = [C.c_int32], C.c_char_p
        self.assertEqual((b'crack', b'geometry', b'unknown'), (name(status.reason), name(20), name(22)))

    def test_TEST163_a_report_on_the_accepted_floor_stops_the_run_with_the_crack_reason(self):
        for kind, cell in ((DIRT, (3, -1)), (BRICK, (3, 1))):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain = self.walking()
                status = self.status()
                capture, prefix, inputs, moves = (status.last_capture_id, status.last_completed_id,
                                                  status.inputs, status.moves)
                self.assertEqual((0, 0), (status.reason, status.terminal))
                self.assertEqual(1, self.report(kind=kind, cell=cell, score=968))
                status, record = self.status(), self.record()
                self.assertEqual((CRACK, 6, 0, inputs, moves),
                    (status.reason, status.phase, status.terminal, status.inputs, status.moves),
                    'the report itself sends nothing: the run is finishing with the crack reason')
                self.assertEqual((1, C.sizeof(Crack), 1, kind, cell[0], cell[1], 968, capture, prefix, self.now),
                    (record.abi_version, record.struct_size, record.valid, record.kind, record.x, record.y,
                     record.score, record.capture_id, record.prefix, record.at_ns))
                self.assertEqual(0, self.report(kind=kind, cell=cell), 'one report is taken')
                self.stop(terrain)
                self.assertEqual(0, self.report(kind=kind, cell=cell))
                self.assertEqual((1, 968), (self.record().valid, self.record().score))

    def test_TEST163_a_reserved_step_that_was_never_sent_is_retired_by_the_stop(self):
        terrain = self.walking()
        command = self.next_move(terrain)
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        self.assertEqual(1, self.report())
        status = self.status()
        self.assertEqual((0, 0, 0, CRACK), (status.input_state, status.current_command_id, status.inputs,
                                            status.reason))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, command.id, command.not_before_ns, 1, 0, 1),
            'the retired step cannot be sent')
        self.assertEqual(3, self.events()[-1].outcome)
        self.stop(terrain)
        self.assertEqual(0, self.status().moves)

    def test_TEST163_a_step_that_has_begun_takes_no_report_until_it_is_resolved(self):
        # Review of TEST163 (reading and app, P1-3b): with a step under way the
        # player stands one cell further on by the time the game is paused,
        # and the cell shown would look wrong.  The next frames report again.
        terrain = self.walking()
        command = self.next_move(terrain)
        self.now = max(self.now, command.not_before_ns)
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, command.id, self.now, 1, 0, 1))
        self.assertEqual(2, self.status().input_state)
        with self.subTest(case='the step is being sent'):
            self.refused()
        self.now += 1
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, self.now, 1))
        self.prefix = command.id
        self.assertEqual(3, self.status().input_state)
        with self.subTest(case='the step is acknowledged and not yet seen'):
            self.refused()
            self.refused(prefix=command.id)
        moved = native.translated(terrain, command.direction)
        self.now = max(self.now+2, command.target_ns+80_000_002)
        self.assertEqual(1, self.observe(moved))
        self.assertEqual((0, 1), (self.status().input_state, self.status().moves))
        wall = next(cell for cell, kind in sorted(moved.tiles.items()) if kind == 'dirt' and cell != (0, 0))
        with self.subTest(case='the step is resolved'):
            self.assertEqual(1, self.report(cell=wall))
            self.assertEqual((wall[0], wall[1], self.status().last_capture_id),
                             (self.record().x, self.record().y, self.record().capture_id))

    def test_TEST163_a_report_is_not_dated_before_the_controller_clock(self):
        # Review of TEST163 (safety, F7): every entry point refuses a time before the last one it saw.
        self.walking()
        self.now += 50_000_000
        self.tick()
        self.assertGreater(self.now-1, self.status().last_capture_end_ns)
        self.refused(now=self.now-1)
        self.assertEqual(1, self.report(now=self.now))

    def test_TEST163_between_steps_of_a_walk(self):
        terrain = self.walking()
        terrain = self.moved(terrain, self.next_move(terrain))
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        wall = next(cell for cell, kind in sorted(terrain.tiles.items()) if kind == 'dirt' and cell != (0, 0))
        self.assertEqual(1, self.report(cell=wall))
        self.assertEqual((wall[0], wall[1]), (self.record().x, self.record().y))
        self.stop(terrain)

    def test_TEST163_only_the_accepted_scene_and_a_wall_cell_of_it(self):
        self.walking()
        status = self.status()
        cases = (
            ('an older capture', dict(capture=status.last_capture_id-1)),
            ('a capture not yet observed', dict(capture=status.last_capture_id+1)),
            ('another prefix', dict(prefix=status.last_completed_id+1)),
            ('a stone-mixed crack', dict(kind=COBBLE)),
            ('no kind', dict(kind=0)),
            ('an unknown kind', dict(kind=4)),
            ('the player\'s cell', dict(cell=(0, 0))),
            ('a floor cell', dict(cell=(1, 0))),
            ('an unread cell', dict(cell=(8, 0))),
            ('outside the view', dict(cell=(12, 0))),
            ('outside the view below', dict(cell=(0, 5))),
            ('a negative score', dict(score=-1)),
            ('a score above one', dict(score=1001)),
            ('a time before the frame', dict(now=1)),
            ('a time out of range', dict(now=2**63)))
        for name, arguments in cases:
            with self.subTest(case=name):
                self.refused(**arguments)
        self.assertEqual(0, self.lib.ng2_controller_crack_at(None, 1, 0, DIRT, 3, -1, 900, self.now))
        self.assertEqual(1, self.report(), 'the same scene still takes a proper report')

    def test_TEST163_goods_in_view_keep_their_priority(self):
        for goods in ('partial', 'visible'):
            with self.subTest(goods=goods):
                self.fresh_engine()
                terrain = self.walking()
                shown = deepcopy(terrain)
                shown.goods = goods
                self.now += 100_000_000
                self.observe(shown)
                self.refused()
                self.assertNotEqual(CRACK, self.status().reason)

    def test_TEST163_a_pause_screen_and_a_menu_input_take_no_report(self):
        terrain = self.walking()
        self.now += 100_000_000
        self.observe(self.scene(terrain, state=1))
        with self.subTest(case='the accepted scene is the pause screen'):
            self.refused()
        self.fresh_engine()
        terrain = self.fit_clear(passage.passage_room(mouth=None))
        operation = self.next_operation(terrain)
        self.assertEqual(PAUSE, operation.kind, 'a closed room with no gold is restarted')
        with self.subTest(case='a PAUSE is reserved'):
            self.refused()
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, operation.id, self.now, 1, 0, 1))
        with self.subTest(case='a PAUSE is being sent'):
            self.refused()

    def test_TEST163_a_stopped_run_takes_no_report(self):
        terrain = self.walking()
        self.lib.ng2_controller_cancel(self.engine, self.now, 2)
        self.assertEqual(2, self.status().reason)
        self.refused()
        self.assertEqual(2, self.status().reason)
        del terrain

    def test_TEST163_only_a_report_ends_a_run_with_the_crack_reason(self):
        # Review of TEST163 (coverage, P2-3): a caller cannot name reason 21 itself.
        # cancel keeps its limit of 20 (geometry) and falls back to "cancelled".
        for reason, expected in ((20, 20), (CRACK, 2), (22, 2)):
            with self.subTest(reason=reason):
                self.fresh_engine()
                self.walking()
                self.lib.ng2_controller_cancel(self.engine, self.now, reason)
                self.assertEqual((expected, 0), (self.status().reason, self.record().valid))


if __name__ == '__main__':
    unittest.main()
