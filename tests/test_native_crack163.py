"""TEST163 (FR-163-CRACK-STOP): a cracked dirt wall or hardest wall ends the level.

The user, 2026-12-23: a crack on the hardest wall (brick look) or on a dirt
wall means the level is restarted whatever the gold wall says; a crack on a
stone-mixed wall (cobble look) goes on; a torch may cover part of the crack.
First version: the run stops and shows the reading so that it can be checked.

The reading (``ng2_crack_scan_rgba``) on drawn faces: the wall kind is read
twice, from the crack's drawing and from the wall's own colour, and only an
agreeing dirt or hardest-wall reading is a restart-class crack.  The real
images are measured by ``tools/crack_corpus.py`` against
``tests/data/crack_labels.json``; what the controller does with a report is
tested in ``tests/test_rule_crack.py``.
"""
import ctypes as C
import hashlib
import re
import unittest
from copy import deepcopy
from pathlib import Path

from tests import native_case as native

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


class NativeCrackReading163Tests(native.ControllerCase):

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


if __name__ == '__main__':
    unittest.main()
