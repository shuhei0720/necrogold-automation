"""TEST149 rule 1: the shop interior has no dirt wall.

User (TEST141, again 2026-12-13): 「商店の中側に土壁ないぞ」. In 1-1 the GOLD
walls are the shop's walls and the shop is one rectangular room, 7 cells wide
with its two side walls (every received view with GOLD in both end columns of
its GOLD/ITEM cells is exactly that wide). With goods on screen, a DIRT
reading strictly inside the GOLD/ITEM bounding box of that width is the unlit
shop floor. One shared function (NG2ShopPriceGeometry.h) in Perception,
mirrored by necroprobe/shop_navigation.py. The controller takes the readings
as they come (every production Scene is Perception's).

TEST148 lap 3 (3f681f37) and TEST147 laps 1 and 4 flickered on such cells;
TEST141 5bd055a0 stopped on one (FR-141-SHOP-DIRT, now replaced). Procedural
tile maps and controller Scenes, not phone arrival.
"""
import ctypes as C
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from necroprobe import shop_navigation

ROOT = Path(__file__).resolve().parents[1]
NGG2 = ROOT / 'patches/loopctrl/ngg2'
KINDS = {'floor': 1, 'gold': 2, 'stone': 3, 'dirt': 4, 'door': 5, 'item': 6}
NAMES = {code: name for name, code in KINDS.items()}
CELLS = [(x, y) for y in range(-5, 5) for x in range(-11, 12)]


def shop(changes=None):
    """A shop seen from below its door: side walls x=-3 and x=3, top wall
    y=-4, bottom wall y=2 with the door at (0,2), three items on y=-2.
    Unlit interior cells (-2,0) and (1,-1) read as DIRT, (2,0) as STONE."""
    tiles = {(0, 0): 'floor'}
    for x in range(-2, 3):
        for y in range(-3, 2): tiles[(x, y)] = 'floor'
    for y in range(-4, 3):
        tiles[(-3, y)] = tiles[(3, y)] = 'gold'
    for x in range(-3, 4):
        tiles[(x, -4)] = tiles[(x, 2)] = 'gold'
    tiles[(0, 2)] = 'door'
    for x in (-1, 0, 1): tiles[(x, -2)] = 'item'
    tiles[(-2, 0)] = tiles[(1, -1)] = 'dirt'
    tiles[(2, 0)] = 'stone'
    tiles[(-6, 0)] = tiles[(5, 3)] = 'dirt'  # Outside the shop.
    tiles.update(changes or {})
    return {p: kind for p, kind in tiles.items() if kind is not None}


def as_bytes(tiles):
    return bytes(KINDS.get(tiles.get(p), 0) for p in CELLS)


def as_tiles(raw):
    return {p: NAMES[code] for p, code in zip(CELLS, raw) if code}


class SharedRule149Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='shop-interior149-')
        cls.addClassCleanup(cls.tmp.cleanup)
        directory = Path(cls.tmp.name)
        source = directory / 'probe.c'
        source.write_text('#include "%s"\n#include "%s"\n'
                          'int probe(uint8_t *tiles,int32_t state,int32_t goods)'
                          '{return ng2_shop_interior_floor(tiles,state,goods);}\n'
                          % (NGG2 / 'NG2Core.h', NGG2 / 'NG2ShopPriceGeometry.h'))
        library = directory / 'probe.so'
        subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-pedantic',
                        '-fPIC', '-shared', str(source), '-o', str(library)], check=True)
        cls.lib = C.CDLL(str(library))
        cls.lib.probe.argtypes = [C.c_char_p, C.c_int32, C.c_int32]
        cls.lib.probe.restype = C.c_int

    def native(self, tiles, state=2, goods=2):
        raw = C.create_string_buffer(as_bytes(tiles), 230)
        changed = self.lib.probe(raw, state, goods)
        return changed, as_tiles(raw.raw)

    def twin(self, tiles, goods='visible'):
        value = dict(tiles)
        changed = shop_navigation._shop_interior_floor(value, goods)
        return changed, value

    def both(self, tiles, state=2, goods=2):
        native = self.native(tiles, state, goods)
        if state == 2:
            twin = self.twin(tiles, {0: 'unknown', 1: 'partial', 2: 'visible'}[goods])
            self.assertEqual(native, twin, 'Perception and the Python twin read the same tiles')
        return native

    def test_dirt_strictly_inside_the_shop_box_is_floor(self):
        tiles = shop()
        changed, after = self.both(tiles)
        self.assertEqual(2, changed)
        self.assertEqual(('floor', 'floor'), (after[(-2, 0)], after[(1, -1)]))
        expected = dict(tiles)
        expected[(-2, 0)] = expected[(1, -1)] = 'floor'
        self.assertEqual(expected, after, 'only the interior DIRT changes')
        self.assertEqual((0, after), self.both(after), 'applying it again changes nothing')

    def test_TEST149_the_shopkeeper_column_above_the_items_is_kept(self):
        """Review P1-3: the shopkeeper stands in the middle column two rows
        above the items, his hearts one row above him; received images read
        both as DIRT (every TEST146-148 run with a shop). A step into him is
        an attack, so the middle column above the lowest item row is never
        made FLOOR. The other interior DIRT still is."""
        tiles = shop({(0, -3): 'dirt'})
        changed, after = self.both(tiles)
        self.assertEqual(('dirt', 'floor', 'floor'), (after[(0, -3)], after[(-2, 0)], after[(1, -1)]))
        self.assertEqual(2, changed)
        below = shop({(0, 0): 'dirt', (0, 1): 'dirt'})
        self.assertEqual(('floor', 'floor'), tuple(self.both(below)[1][p] for p in ((0, 0), (0, 1))),
                         'below the items the middle column is the way to the door')

    def test_TEST149_without_item_cells_the_whole_middle_column_is_kept(self):
        tiles = shop({(-1, -2): None, (0, -2): None, (1, -2): None, (0, -3): 'dirt', (0, 1): 'dirt'})
        self.assertNotIn('item', tiles.values())
        changed, after = self.both(tiles, goods=1)
        self.assertEqual(('dirt', 'dirt', 'floor'), (after[(0, -3)], after[(0, 1)], after[(-2, 0)]))

    def test_partial_goods_also_place_the_shop(self):
        self.assertEqual(2, self.both(shop(), goods=1)[0])

    def test_stone_door_unknown_wall_and_outside_cells_stay(self):
        tiles = shop({(-3, 0): 'dirt', (0, 1): 'door', (-1, 1): 'stone'})
        tiles.pop((2, -1))
        _, after = self.both(tiles)
        self.assertEqual('stone', after[(2, 0)])
        self.assertEqual('stone', after[(-1, 1)])
        self.assertEqual('door', after[(0, 1)])
        self.assertNotIn((2, -1), after, 'UNKNOWN is never made FLOOR')
        self.assertEqual('dirt', after[(-3, 0)], 'a wall cell read as DIRT is on the box border')
        self.assertEqual(('dirt', 'dirt'), (after[(-6, 0)], after[(5, 3)]), 'outside the shop')

    def test_box_border_rows_and_columns_are_not_interior(self):
        # Without the top and bottom walls the box spans y=-4..2 by the side
        # walls; DIRT on the border row stays, DIRT one row inside changes.
        tiles = {p: k for p, k in shop().items()
                 if not (k in ('gold', 'door') and p[1] in (-4, 2) and abs(p[0]) < 3)}
        tiles[(-1, -4)] = 'dirt'
        tiles[(1, 1)] = 'dirt'
        _, after = self.both(tiles)
        self.assertEqual('dirt', after[(-1, -4)])
        self.assertEqual('floor', after[(1, 1)])

    def test_no_goods_or_no_floor_state_changes_nothing(self):
        tiles = shop()
        self.assertEqual((0, tiles), self.both(tiles, goods=0))
        self.assertEqual((0, tiles), self.native(tiles, state=1))
        self.assertEqual((0, tiles), self.native(tiles, state=0))

    def test_a_box_not_exactly_seven_wide_changes_nothing(self):
        # The right wall one column nearer: GOLD columns x=-3 and x=2.
        narrow = {p: k for p, k in shop().items() if p[0] < 2}
        for y in range(-4, 3): narrow[(2, y)] = 'gold'
        self.assertEqual(6, max(x for (x, _), k in narrow.items() if k in ('gold', 'item'))
                         - min(x for (x, _), k in narrow.items() if k in ('gold', 'item')) + 1)
        self.assertEqual(0, self.both(narrow)[0], 'six wide')
        wide = shop({(4, -1): 'gold'})
        self.assertEqual(0, self.both(wide)[0], 'a GOLD cell beyond a wall: eight wide')

    def test_both_end_columns_need_gold(self):
        tiles = {p: k for p, k in shop().items() if not (p[0] == 3 and k == 'gold')}
        tiles[(2, -2)] = tiles[(3, -2)] = 'item'  # An ITEM, not a wall, closes the box.
        self.assertEqual(0, self.both(tiles)[0])
        tiles = {p: k for p, k in shop().items() if not (p[0] == -3 and k == 'gold')}
        tiles[(-3, -2)] = 'item'
        self.assertEqual(0, self.both(tiles)[0])

    def test_gold_strictly_inside_the_box_contradicts_the_room(self):
        self.assertEqual(0, self.both(shop({(-1, 0): 'gold'}))[0])
        self.assertEqual(2, self.both(shop({(-3, 0): 'door'}))[0], 'a door in a wall is on the border')

    def test_procedural_maps_agree_between_native_and_twin(self):
        rng = random.Random(149)
        kinds = [None, 'floor', 'gold', 'stone', 'dirt', 'door', 'item']
        for n in range(400):
            tiles = shop() if n % 2 else {}
            for _ in range(rng.randrange(0, 40)):
                tiles[rng.choice(CELLS)] = rng.choice(kinds)
            if n % 4 == 1:  # Keep a 7-wide box with GOLD at both ends.
                tiles[(-3, -1)] = tiles[(3, 1)] = 'gold'
                for p in [p for p, k in tiles.items() if k in ('gold', 'item') and abs(p[0]) > 3]:
                    tiles[p] = 'dirt'
            tiles = {p: k for p, k in tiles.items() if k is not None}
            with self.subTest(n=n):
                self.both(tiles, goods=n % 3)


class TwinWiring149Tests(unittest.TestCase):
    def test_perception_and_scan_apply_the_rule_after_all_tiles_are_read(self):
        source = (NGG2 / 'NG2Perception.c').read_text()
        body = source[source.index('int ng2_analyze_rgba('):]
        body = body[:body.index('\n}\n')]
        self.assertRegex(body, r'ng2_lower_fringe\(rgba,stride,out\);\s*(?:/\*[^*]*\*/\s*)?'
                               r'ng2_shop_interior_floor\(out->tiles,out->state,out->goods\);')
        scan = (ROOT / 'necroprobe/shop_navigation.py').read_text()
        scan = scan[scan.index('def scan(image):'):]
        scan = scan[:scan.index('\ndef ')]
        self.assertLess(scan.index('tiles[point] = "item"'),
                        scan.index('_shop_interior_floor(tiles, goods)'))


if __name__ == '__main__':
    unittest.main()
