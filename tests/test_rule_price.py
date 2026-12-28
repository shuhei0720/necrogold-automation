"""The judgement of the three goods: the one rule of the price row and of the absence.

Made-up pictures (``tests/shop_drawing.py``); the received pictures are measured
with ``tools/goods_corpus.py``.  Requirements: the ring, or anything that may be
it, is never called absent; the absence needs the shop itself (a sign or the
merchant), all three goods lit and not the ring, and their three prices in one
row; what is not seen is unknown.
"""
import ctypes as C
import random
import unittest

from tests import native_core as core
from tests import shop_drawing as draw

LEFT, SY = 301, 117
UNKNOWN, CANDIDATE, TARGET, NEGATIVE = 0, 1, 2, 3
WHITE = (245, 245, 245)


def picture_scene(left=LEFT, sy=SY):
    """What the picture reading says about the drawn shop."""
    ax, ay = round((left - 448) / 36), round((sy + 48 - 207) / 36)
    scene = core.Scene(abi_version=1, struct_size=C.sizeof(core.Scene), state=2, gold_state=2, goods=2)
    for y in range(-5, 5):
        for x in range(-11, 12):
            edge = x in (ax - 2, ax + 4) or y in (ay - 3, ay + 3)
            inside = ax - 2 <= x <= ax + 4 and ay - 3 <= y <= ay + 3
            scene.tiles[core_index(x, y)] = 2 if inside and edge else 1
    core.offers(scene, ax, ay)
    return scene


def core_index(x, y):
    return (y + 5) * 23 + x + 11


class PriceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = core.library()

    def assess(self, pixels, scene=None):
        scene = scene or picture_scene()
        now, cancel = core.Clock(lambda _: 100), core.Cancelled(lambda _: 0)
        options = core.Options(abi=1, size=C.sizeof(core.Options), mode=2, deadline_ns=1000000000, now_ns=now,
                               cancelled=cancel, scene=C.addressof(scene), fast=1)
        value, data = core.Result(), C.create_string_buffer(bytes(pixels), len(pixels))
        self.assertEqual(0, self.lib.ng2_ring_assess_rgba(data, len(pixels), draw.WIDTH * 4, C.byref(options), C.byref(value)))
        return value

    def absent(self, pixels, scene=None):
        value = self.assess(pixels, scene)
        self.assertEqual((NEGATIVE, 2), (value.outcome, value.coverage))
        self.assertEqual((24, 7, 24), (value.certificate.policy_version, value.certificate.layout_version, value.certificate.board_mode))
        self.assertEqual(1, self.lib.ng2_ring_negative_certificate(C.byref(value)))
        return value

    def test_three_ordinary_goods_are_no_ring_with_a_sign_or_the_merchant(self):
        for name, wishes in {'sign': {'merchant': False}, 'merchant': {'glyph': False}, 'both': {}, 'other sign': {'signs': (2,)}}.items():
            for items in ((0, 1, 2), (2, 0, 1)):
                with self.subTest(anchor=name, items=items):
                    self.absent(draw.shop(items=items, **wishes))

    def test_a_chest_and_its_lower_price_are_one_of_the_goods(self):
        for place in range(3):
            items = [0, 1, 2]
            items[place] = 'chest'
            for lower in (0, 4, 5, 6):
                tops = [draw.PRICE_TOP] * 3
                tops[place] += lower
                with self.subTest(place=place, lower=lower):
                    self.absent(draw.shop(items=items, price_tops=tops))

    def test_the_ring_is_found_in_every_place_and_at_every_height(self):
        for place in range(3):
            items = [0, 1, 2]
            items[place] = 'ring'
            with self.subTest(place):
                self.assertEqual(TARGET, self.assess(draw.shop(items=items)).outcome)
            for lift in range(10):  # the goods move up and down
                pixels = draw.shop(items=[None if n == place else n for n in range(3)])
                icon = draw.DATA['ring'][0]
                draw.sprite(pixels, LEFT + 36 * place - icon['width'] // 2, SY + draw.ITEM_TOP - lift, icon)
                with self.subTest(place=place, lift=lift):
                    self.assertIn(self.assess(pixels).outcome, (CANDIDATE, TARGET))

    def test_a_ring_behind_something_white_is_never_absent(self):
        for wide, high, right, down in ((8, 6, 0, 0), (8, 6, -12, 12), (8, 10, -6, 6), (16, 14, 0, 6), (24, 18, 0, 0)):
            pixels = draw.shop(items=(0, 'ring', 2))
            draw.box(pixels, LEFT + 36 + right - wide // 2, SY + draw.ITEM_TOP + down, wide, high, WHITE)
            with self.subTest(wide=wide, high=high, right=right, down=down):
                self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome)

    def test_a_ring_that_is_only_much_alike_is_a_candidate(self):
        for noise, outcome in ((20, TARGET), (40, CANDIDATE), (50, CANDIDATE)):
            pixels, draws = draw.shop(items=(0, 'ring', 2)), random.Random(noise)
            for y in range(SY + draw.ITEM_TOP, SY + draw.ITEM_TOP + 24):
                for x in range(LEFT + 36 - 14, LEFT + 36 + 15):
                    at = 4 * (y * draw.WIDTH + x)
                    pixels[at:at + 3] = bytes(max(0, min(255, v + draws.randint(-noise, noise))) for v in pixels[at:at + 3])
            with self.subTest(noise=noise):
                self.assertEqual(outcome, self.assess(pixels).outcome)

    def test_the_ring_beside_the_row_is_not_overlooked(self):
        for place in (-1, 3):
            pixels = draw.shop()
            draw.goods(pixels, LEFT + 36 * place, SY, 'ring')
            with self.subTest(place):
                self.assertIn(self.assess(pixels).outcome, (CANDIDATE, TARGET))

    def test_white_of_an_item_right_above_its_price_changes_nothing(self):
        """FR-177-ITEM-ON-PRICE: the white rim of a tall item moves up and down just above, and into, the digits."""
        for place in range(3):
            for gap in range(4):
                pixels = draw.shop()
                draw.box(pixels, LEFT + 36 * place - 10, SY + draw.PRICE_TOP - 1 - gap, 20, 1, WHITE)
                with self.subTest(place=place, rows_between=gap):
                    self.absent(pixels)

    def test_a_missing_or_hidden_price_is_not_absence(self):
        for place in range(3):
            prices = ['100'] * 3
            prices[place] = None
            with self.subTest(missing=place):
                self.assertNotEqual(NEGATIVE, self.assess(draw.shop(prices=prices)).outcome)
            pixels = draw.shop()
            draw.box(pixels, LEFT + 36 * place - 8, SY + draw.PRICE_TOP, 16, 5, draw.FLOOR)
            with self.subTest(hidden=place):
                self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome)

    def test_a_part_of_a_price_is_no_price(self):
        """A price is one line of at least seven rows, for the certificate and for its own check."""
        for rows in range(1, 7):
            for top in (0, 8 - rows):
                pixels = draw.shop()
                for place in range(3):
                    column = LEFT + 36 * place - 11
                    draw.box(pixels, column, SY + draw.PRICE_TOP, 23, top, draw.FLOOR)
                    draw.box(pixels, column, SY + draw.PRICE_TOP + top + rows, 23, 8 - rows - top, draw.FLOOR)
                with self.subTest(rows=rows, first=top):
                    value = self.assess(pixels)
                    self.assertNotEqual(NEGATIVE, value.outcome)
                    self.assertEqual(0, value.certificate.observed_prices)

    def test_prices_that_stand_in_no_row_are_not_absence(self):
        for shift in (-12, 12, 30):
            with self.subTest(shift):
                tops = (draw.PRICE_TOP, draw.PRICE_TOP + shift, draw.PRICE_TOP)
                self.assertNotEqual(NEGATIVE, self.assess(draw.shop(price_tops=tops)).outcome)

    def test_an_empty_or_dark_place_is_not_absence(self):
        for place in range(3):
            items = [0, 1, 2]
            items[place] = None
            with self.subTest(empty=place):
                self.assertNotEqual(NEGATIVE, self.assess(draw.shop(items=items)).outcome)
            pixels = draw.shop()
            for y in range(SY + 24, SY + 66):
                for x in range(LEFT + 36 * place - 17, LEFT + 36 * place + 18):
                    at = 4 * (y * draw.WIDTH + x)
                    pixels[at:at + 3] = bytes(v * 35 // 100 for v in pixels[at:at + 3])
            with self.subTest(dark=place):
                self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome)

    def test_a_fourth_item_or_price_beside_the_row_is_not_absence(self):
        for place in (-1, 3):
            cx = LEFT + 36 * place
            pixels = draw.shop()
            draw.goods(pixels, cx, SY, 3)
            with self.subTest(item=place):
                self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome)
            pixels = draw.shop()
            draw.price(pixels, cx, SY + draw.PRICE_TOP)
            with self.subTest(price=place):
                self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome)

    def test_one_row_of_goods_is_one_row_however_its_two_signs_are_measured(self):
        """The two signs of a shop measured up to two pixels apart are one place; further apart, two."""
        for aside in range(-4, 5):
            pixels = draw.shop(signs=())
            draw.sign(pixels, LEFT, SY)
            draw.sign(pixels, LEFT + 72 + aside, SY)
            with self.subTest(aside=aside):
                if abs(aside) <= 2:
                    self.absent(pixels)
                else:
                    self.assertEqual(UNKNOWN, self.assess(pixels).outcome)

    def test_without_the_shop_itself_there_is_no_absence(self):
        self.assertNotEqual(NEGATIVE, self.assess(draw.shop(glyph=False, merchant=False)).outcome)
        pixels = draw.shop(merchant=False)
        draw.box(pixels, 600, 40, 29, 29, draw.FACE)
        self.assertNotEqual(NEGATIVE, self.assess(pixels).outcome, 'a sign that belongs to no shop')

    def test_the_picture_reading_must_show_exactly_the_three_goods(self):
        ax, ay = round((LEFT - 448) / 36), round((SY + 48 - 207) / 36)
        changes = {
            'a fourth item': lambda s: s.tiles.__setitem__(core_index(8, 3), 6),
            'two items': lambda s: s.tiles.__setitem__(core_index(ax, ay), 1),
            'goods in part': lambda s: setattr(s, 'goods', 1),
            'gold not read': lambda s: setattr(s, 'gold_state', 0),
            'a pause screen': lambda s: setattr(s, 'state', 1),
        }
        for name, change in changes.items():
            scene = picture_scene()
            change(scene)
            with self.subTest(name):
                self.assertNotEqual(NEGATIVE, self.assess(draw.shop(), scene).outcome)

    def test_the_ring_beside_the_pause_button_is_not_overlooked(self):
        left, sy = 362, 22
        for lift in range(10):
            pixels = draw.shop(left=left, sy=sy, items=(0, None, 2))
            icon = draw.DATA['ring'][0]
            draw.sprite(pixels, left + 36 - icon['width'] // 2, sy + draw.ITEM_TOP - lift, icon)
            draw.box(pixels, 429, 0, 36, 45, (60, 60, 60))
            with self.subTest(lift=lift):
                self.assertIn(self.assess(pixels, picture_scene(left, sy)).outcome, (CANDIDATE, TARGET))

    def test_a_changed_proof_is_refused(self):
        whole = self.absent(draw.shop())
        changes = {
            'row': lambda v, w: (setattr(v.rows[0], 'sy', v.rows[0].sy + 7), w.row.__setitem__(1, w.row[1] + 7)),
            'name': lambda v, w: w.name_boxes[0].__setitem__(0, 20),
            'sign': lambda v, w: w.board_boxes[0].__setitem__(0, w.board_boxes[0][0] + 3),
            'end of the row': lambda v, w: setattr(w.endcaps[1], 'bright_count', 24),
            'an item like the ring': lambda v, w: (setattr(v.rows[0].slots[1], 'icon_score', .81), setattr(v.rows[0].slots[1], 'icon_upper_bound', .81)),
            'an end cell': lambda v, w: setattr(v.partial[1], 'cx', v.partial[1].cx + 36),
            'price': lambda v, w: w.price_boxes[1].__setitem__(1, w.price_boxes[1][1] + 20),
            'no item judged': lambda v, w: setattr(w, 'non_target_items', 2),
            'rule': lambda v, w: setattr(w, 'policy_version', 19),
        }
        for name, change in changes.items():
            value = core.Result.from_buffer_copy(bytes(whole))
            change(value, value.certificate)
            with self.subTest(name):
                self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))


if __name__ == '__main__':
    unittest.main()
