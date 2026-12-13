"""TEST149: the replay tool can give recorded Scenes as the current Perception reads them.

``replay_trace.py corpus --reread`` applies the TEST149 shop-interior rule
(ng2_shop_interior_floor, Python twin shop_navigation._shop_interior_floor)
to every recorded Scene, so a run recorded before the rule shows where the
new reading changes it. Procedural Scene bytes only.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import replay_trace as rt  # noqa: E402


def scene(tiles, state=2, goods=2):
    raw = bytearray(28 + 230 + 230)
    struct.pack_into('<5i', raw, 8, state, 0, 2, 200, goods)
    for (x, y), kind in tiles.items():
        raw[28 + (y + 5) * 23 + x + 11] = rt.TILE_CODES[kind]
    return bytes(raw) + bytes(64)


SHOP = {**{(-3, y): 'gold' for y in range(-4, 3)}, **{(3, y): 'gold' for y in range(-4, 3)},
        (-1, -2): 'item', (0, -2): 'item', (1, -2): 'item', (-2, 0): 'dirt', (5, 0): 'dirt',
        (2, 1): 'stone'}


class Reread149Tests(unittest.TestCase):
    def tearDown(self):
        rt.REREAD = False

    def test_off_by_default_and_on_with_the_flag(self):
        raw = scene(SHOP)
        self.assertEqual(raw, rt.reread(raw))
        rt.REREAD = True
        after = rt.reread(raw)
        cell = lambda data, x, y: data[28 + (y + 5) * 23 + x + 11]
        self.assertEqual((1, 4, 3), (cell(after, -2, 0), cell(after, 5, 0), cell(after, 2, 1)),
                         'only the DIRT inside the shop becomes FLOOR')
        self.assertEqual(raw[:28] + raw[258:], after[:28] + after[258:], 'nothing but tiles changes')
        self.assertEqual(after, rt.reread(after))

    def test_pause_unknown_goods_and_missing_scene_pass_through(self):
        rt.REREAD = True
        for raw in (scene(SHOP, state=1), scene(SHOP, goods=0), None):
            self.assertEqual(raw, rt.reread(raw))

    def test_corpus_accepts_the_flag(self):
        with self.assertRaises(SystemExit) as raised:
            rt.main(['corpus', '--help'])
        self.assertEqual(0, raised.exception.code)


if __name__ == '__main__':
    unittest.main()
