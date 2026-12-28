"""From the picture to the reading: which goods are in sight, and what of them the walk must not touch.

Made-up pictures of the running game with a shop (``tests/shop_drawing.py``).
The rule of the price row is the same one as in the judgement of the goods
(``tests/test_rule_price.py``): three goods with their three prices in one row
are seen whole; anything less is seen in part, and the walk goes on.
"""
import ctypes as C
import unittest

from tests import native_core as core
from tests import shop_drawing as draw
from tests.native_world import GOLD, ITEM, PART, WHOLE
from tests.test_native_perception import drawn_shop

NEGATIVE, TARGET = 3, 2


class PictureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = core.library()

    def read(self, image):
        raw, out = image.convert('RGBA').tobytes(), core.Scene()
        self.assertEqual(0, self.lib.ng2_analyze_rgba(raw, len(raw), 896 * 4, C.byref(out)))
        return out

    def judge(self, image, scene):
        now, cancel = core.Clock(lambda _: 100), core.Cancelled(lambda _: 0)
        options = core.Options(abi=1, size=C.sizeof(core.Options), mode=2, deadline_ns=10 ** 9, now_ns=now, cancelled=cancel,
                               scene=C.addressof(scene), fast=1)
        raw, value = image.convert('RGBA').tobytes(), core.Result()
        self.assertEqual(0, self.lib.ng2_ring_assess_rgba(raw, len(raw), 896 * 4, C.byref(options), C.byref(value)))
        return value.outcome

    def test_a_shop_is_read_and_judged_from_the_same_picture(self):
        for name, wishes, outcome in (('ordinary goods', {}, NEGATIVE), ('a chest', {'items': (0, 'chest', 2)}, NEGATIVE),
                                      ('the ring', {'items': (0, 'ring', 2)}, TARGET)):
            with self.subTest(name):
                image = drawn_shop(**wishes)
                scene = self.read(image)
                self.assertEqual((2, 2, WHOLE), (scene.state, scene.gold_state, scene.goods))
                self.assertIn(GOLD, scene.tiles)
                self.assertEqual(outcome, self.judge(image, scene))

    def test_a_chest_with_its_lower_price_is_seen_whole(self):
        for place in range(3):
            for lower in (0, 4, 5, 6):
                items, tops = [0, 1, 2], [draw.PRICE_TOP] * 3
                items[place], tops[place] = 'chest', draw.PRICE_TOP + lower
                with self.subTest(place=place, lower=lower):
                    self.assertEqual(WHOLE, self.read(drawn_shop(items=items, price_tops=tops)).goods)

    def test_goods_without_all_three_prices_are_seen_in_part(self):
        for place in range(3):
            prices = ['100'] * 3
            prices[place] = None
            with self.subTest(place):
                self.assertEqual(PART, self.read(drawn_shop(prices=prices)).goods)

    def test_every_place_with_goods_or_a_price_is_kept_from_the_walk(self):
        scene = self.read(drawn_shop())
        items = [i for i in range(230) if scene.tiles[i] == ITEM]
        self.assertEqual(3, len(items))
        self.assertEqual([items[0], items[0] + 1, items[0] + 2], items)
        for item in items:
            for cell in (item, item - 1, item + 1, item - 23, item + 23):
                self.assertTrue(scene.protected_cells[cell], cell)

    def test_a_shop_without_goods_is_never_seen_whole(self):
        scene = self.read(drawn_shop(items=(None, None, None), prices=(None, None, None), merchant=False))
        self.assertNotEqual(WHOLE, scene.goods)

    def test_a_menu_or_a_sheet_over_the_game_shows_no_goods(self):
        image = drawn_shop()
        image.paste((60, 60, 60), (0, 0, 896, 60))
        scene = self.read(image)
        self.assertEqual((0, 0), (scene.state, scene.goods))
        self.assertEqual(bytes(230), bytes(scene.tiles))


if __name__ == '__main__':
    unittest.main()
