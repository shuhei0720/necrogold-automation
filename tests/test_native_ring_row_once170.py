"""TEST170: one goods row is offered once, however its two signs are measured.

TEST166 (e8279711, capture 112): the shop stood still with its three goods
and prices in view; the frames before and after (110, 111, 113) were judged
"no ring" with all goods seen.  In frame 112 the right SHOP sign's yellow
face measured 29 columns instead of 30 (its last column fell just under the
colour bound for that frame), so its centre was one pixel to the left.  The
price-row rule (TEST167) offers the row from the sign at either end, "each
once", but compared the two places exactly: 267 from the left sign and 266
from the right sign counted as two rows, and a judgement that needs exactly
one accepted row left the shop undecided for that frame.

Two measurements of one sign position within two pixels are the same
position everywhere else in the goods judgement (the sign-pair test, the
row's own sign test).  The rule now uses the same bound: a place within two
pixels of a place already offered is that row.  The first measurement (the
larger sign's) is kept.  Places three or more pixels apart stay two places.

The pictures are drawn; the received images are checked with
tools/goods_corpus.py (capture 112 above is one of its labelled images).
"""
import ctypes as C
import unittest

from tests import test_native_ring_price_row167 as rows167
from tests.test_native_ring_price_row167 import LEFT, SY, WHOLE, closed, ring117, shop


def second_sign(pixels, box):
    closed.single.draw_faces(pixels, LEFT, SY, (WHOLE, box))
    return pixels


# The right sign as frame 112 had it (one column narrower), and drawn one or two pixels aside.
NARROW = (WHOLE[0], WHOLE[1], WHOLE[2] - 1, WHOLE[3])
SAME_ROW = {'narrow': NARROW, 'left 1': (WHOLE[0] - 1,) + WHOLE[1:], 'left 2': (WHOLE[0] - 2,) + WHOLE[1:],
            'right 1': (WHOLE[0] + 1,) + WHOLE[1:], 'right 2': (WHOLE[0] + 2,) + WHOLE[1:]}


class NativeRingRowOnce170Tests(rows167.NativeRingPriceRow167Tests):
    # The TEST167 tests themselves run in their own module.
    for _name in [name for name in dir(rows167.NativeRingPriceRow167Tests) if name.startswith('test_')]:
        locals()[_name] = None
    del _name

    def test_TEST170_two_measurements_of_one_sign_position_offer_the_row_once(self):
        for name, box in SAME_ROW.items():
            for chest in range(3):
                with self.subTest(sign=name, chest=chest):
                    found = self.rows(second_sign(shop(chest), box))
                    self.assertEqual(1, len(found), 'one row of goods is one row')
                    self.assertLessEqual(abs(found[0][0] - LEFT), 2)
                    self.assertEqual(SY, found[0][1])

    def test_TEST170_the_shop_is_decided_as_with_exact_signs(self):
        for name, box in SAME_ROW.items():
            with self.subTest(sign=name):
                pixels = second_sign(shop(1), box)
                value = self.judged(pixels, ring117.separate_price_scene())
                self.assertEqual((3, 2, 1), (value.outcome, value.coverage,
                                             self.lib.ng2_ring_negative_certificate(C.byref(value))),
                                 'all three goods in view and none the target')
                partial = self.judged(pixels)
                self.assertEqual((0, 1, 0), (partial.outcome, partial.coverage,
                                             self.lib.ng2_ring_negative_certificate(C.byref(partial))),
                                 'goods in part stay undecided')

    def test_TEST170_the_target_is_found_at_the_one_row(self):
        for name, box in SAME_ROW.items():
            for scene in (ring117.separate_price_scene(), ring117.partial_five_scene()):
                with self.subTest(sign=name, goods=scene.goods):
                    value = self.judged(second_sign(shop(chest=2, target=True), box), scene)
                    self.assertEqual((2, 0), (value.outcome, self.lib.ng2_ring_negative_certificate(C.byref(value))))

    def test_TEST170_places_three_pixels_apart_stay_two_places(self):
        for offset in (3, -3, 4, -4):
            with self.subTest(offset=offset):
                found = self.rows(second_sign(shop(1), (WHOLE[0] + offset,) + WHOLE[1:]))
                self.assertEqual(2, len(found), 'not the same sign position: nothing is merged')
                self.assertIn((LEFT, SY), found)
                self.assertGreaterEqual(abs(found[0][0] - found[1][0]), 3)


if __name__ == '__main__':
    unittest.main()
