"""A floor cell under a wall is read from the rows the wall's face leaves clear.

TEST162 / FR-161-WALL-FACE-FLOOR. A wall is drawn taller than its cell: its
front face covers about the top half of the cell below, and the raised top of
a wall below covers the last rows. The pixels here are procedural; the row
layout (face rows 0-18, clear rows 19-30, raised top rows 31-35 of the 36 px
cell) was measured on received colour frames, which stay outside Git.
"""
import ctypes as C
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_native_perception import NativeScene, synthetic_floor

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT/'patches/loopctrl/ngg2'
UNKNOWN, FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = range(7)
FLOOR_LOW, FLOOR_HIGH = (31, 19, 18), (74, 43, 36)
DIRT_LOW, DIRT_HIGH = (100, 58, 25), (110, 64, 28)
STONE_LOW, STONE_HIGH = (80, 65, 52), (90, 70, 58)
FACE_LOW, FACE_HIGH = (62, 36, 28), (95, 55, 40)


def offset(cell):
    return (cell[1]+5)*23+cell[0]+11


def rows(image, cell, first, last, low, high=None, share=4):
    """Fill rows first..last (0 = top row of the 36 px cell) of a cell."""
    left, top = 448+36*cell[0]-18, 207+36*cell[1]-18
    for y in range(first, last+1):
        for x in range(36):
            colour = high if high is not None and (x+y) % share == 0 else low
            image.putpixel((left+x, top+y), colour)


def wall(image, cell, low=DIRT_LOW, high=DIRT_HIGH):
    rows(image, cell, 0, 35, low, high)


def floor(image, cell):
    rows(image, cell, 0, 35, FLOOR_LOW, FLOOR_HIGH)


def faced_floor(image, cell, *, band=(FLOOR_LOW, FLOOR_HIGH), raised=True):
    """A floor cell whose upper rows show the front face of the wall above."""
    rows(image, cell, 0, 18, FACE_LOW, FACE_HIGH)
    rows(image, cell, 19, 30, band[0], band[1])
    if raised:
        rows(image, cell, 31, 35, DIRT_LOW, DIRT_HIGH)
    else:
        rows(image, cell, 31, 35, band[0], band[1])


def room(cell=(-3, -2), above='dirt', **options):
    image = synthetic_floor().convert('RGBA')
    for y in range(-3, 4):
        for x in range(-5, 6):
            floor(image, (x, y))
    up = (cell[0], cell[1]-1)
    if above == 'dirt':
        wall(image, up)
    elif above == 'stone':
        wall(image, up, STONE_LOW, STONE_HIGH)
    faced_floor(image, cell, **options)
    return image


class NativeWallFaceFloor162Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='wall-face162-')
        target = Path(cls.temp.name)/'perception.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off',
                        '-frounding-math', '-Wall', '-Wextra', '-Werror', '-pedantic',
                        '-fPIC', '-shared', '-I'+str(CORE), str(CORE/'NG2Perception.c'),
                        '-lm', '-o', str(target)], check=True, capture_output=True)
        cls.lib = C.CDLL(str(target))
        cls.lib.ng2_analyze_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t,
                                             C.POINTER(NativeScene)]
        cls.lib.ng2_analyze_rgba.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def scene(self, image):
        raw = image.convert('RGBA').tobytes()
        scene = NativeScene()
        self.assertEqual(0, self.lib.ng2_analyze_rgba(raw, len(raw), 3584, C.byref(scene)))
        self.assertEqual(2, scene.state)
        return scene

    def tile(self, image, cell):
        return self.scene(image).tiles[offset(cell)]

    def test_floor_under_a_dirt_wall_face_reads_floor(self):
        for cell in ((-3, -2), (2, 1), (-5, 0), (4, -3)):
            with self.subTest(cell=cell):
                scene = self.scene(room(cell))
                self.assertEqual(DIRT, scene.tiles[offset((cell[0], cell[1]-1))])
                self.assertEqual(FLOOR, scene.tiles[offset(cell)])

    def test_floor_under_a_stone_wall_face_reads_floor(self):
        scene = self.scene(room((-3, -2), above='stone'))
        self.assertEqual(STONE, scene.tiles[offset((-3, -3))])
        self.assertEqual(FLOOR, scene.tiles[offset((-3, -2))])

    def test_no_raised_top_below_reads_floor_too(self):
        self.assertEqual(FLOOR, self.tile(room((-3, -2), raised=False), (-3, -2)))

    def test_a_real_wall_under_a_wall_stays_a_wall(self):
        image = room((-3, -2))
        wall(image, (-3, -2))
        self.assertEqual(DIRT, self.tile(image, (-3, -2)))
        image = room((-3, -2), above='stone')
        wall(image, (-3, -2), STONE_LOW, STONE_HIGH)
        self.assertEqual(STONE, self.tile(image, (-3, -2)))

    def test_clear_rows_that_are_not_floor_keep_the_wall_reading(self):
        for name, band in (('dirt', (DIRT_LOW, DIRT_HIGH)), ('face', (FACE_LOW, FACE_HIGH)),
                           ('too_dark', ((12, 7, 7), (15, 9, 8))),
                           ('flat', (FLOOR_LOW, None))):
            with self.subTest(band=name):
                self.assertEqual(DIRT, self.tile(room((-3, -2), band=band), (-3, -2)))

    def test_without_a_wall_above_the_reading_is_unchanged(self):
        self.assertEqual(DIRT, self.tile(room((-3, -2), above='floor'), (-3, -2)))

    def test_only_the_cell_under_the_wall_changes(self):
        base = room((-3, -2))
        before = self.scene(base)
        wall(base, (-3, -2))
        changed = self.scene(base)
        differing = [i for i in range(230) if before.tiles[i] != changed.tiles[i]]
        self.assertEqual([offset((-3, -2))], differing)
        self.assertEqual((before.goods, before.gold_state, bytes(before.protected_cells)),
                         (changed.goods, changed.gold_state, bytes(changed.protected_cells)))


if __name__ == '__main__':
    unittest.main()
