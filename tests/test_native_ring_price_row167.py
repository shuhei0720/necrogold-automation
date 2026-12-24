"""TEST167: the goods judgement finds the goods row by the one price-row rule, whatever the number of signs.

TEST166 (e8279711, captures 110-113): a chest 75, a scroll 3 and chest armour
125 stood in view with all three prices, seen from the door on the right with
both SHOP signs on screen.  The image judgement read the three goods as fully
visible (TEST164: the shared price-row rule, a chest's price drawn lower), but
the goods judgement made no row and the run ended undecided (``goods``).  Its
row search looked for three prices in one common 9-row window; the chest's
lower price was read only in a shop with exactly one sign in view (FR-117),
the supplement TEST164 removed from the image judgement.  It is the fifth stop
of the family "the price-row rule differs from place to place".

The goods judgement now asks the image judgement's question with the image
judgement's rule: at the place of a whole SHOP sign, three lit goods whose
evidence is in view and whose prices make the one price row are a row, for
any number of signs.  The whole-screen search that served one sign only is
gone.

The pictures are drawn; the received images are checked with
tools/goods_corpus.py.
"""
import ctypes as C
import os
from pathlib import Path
import re
import tempfile
import unittest

from tests import test_native_closed_price106 as closed
from tests import test_native_offer_coverage104 as offer
from tests import test_native_ring117 as ring117
from tests import test_native_ring_bank094 as bank
from tests.test_native_ring094 import Result

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'patches/loopctrl/ngg2'
LEFT, SY = 267, 153
WHOLE = (-15, -14, 30, 29)
FLOOR, INK = (27, 17, 15), (245, 245, 245)
DIGIT = ('111', '101', '101', '101', '101', '101', '111', '111')
ORDINARY, LOWER = 228, 235  # the tops of the price lines, as in tests/test_native_ring117.py


def shop(chest=1, signs=2, lower_top=LOWER, missing=(), also_lower=(), sign=WHOLE, target=False):
    """Three goods under ``signs`` whole signs; the chest's price is its own line, drawn lower."""
    pixels = bytearray(closed.shop_pixels(slot=chest, price_height=8, target=target, target_name=False))
    closed.single.draw_faces(pixels, LEFT, SY, (sign, sign if signs == 2 else None))
    for slot in range(3):
        cx, low = LEFT + 36 * slot, slot == chest or slot in also_lower
        # The closed body ends at y235: clear only the old price below it, never the body.
        for y in range(235 if slot == chest else 222, 250):
            for x in range(cx - 11, cx + 12):
                closed.single._put(pixels, x, y, FLOOR)
        if slot in missing:
            continue
        top = lower_top if low else ORDINARY
        for column in range(2 if slot == chest else 1):
            for y, row in enumerate(DIGIT):
                for x, bit in enumerate(row):
                    if bit == '1':
                        closed.single._put(pixels, cx - 3 + 4 * column + x, top + y, INK)
    return pixels


def lowered(pixels, rows):
    """The same picture ``rows`` further down the screen."""
    stride, blank = 896 * 4, bytes((0, 0, 0, 255)) * 896
    return bytearray(blank * rows + bytes(pixels[:len(pixels) - stride * rows]))


class NativeRingPriceRow167Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='ring167-')
        cls.addClassCleanup(cls.tmp.cleanup)
        source = Path(os.environ.get('NECRO167_RING_SOURCE', str(CORE / 'NG2Ring.c')))
        cls.lib = bank.NativeRingBank094Tests.build_library(source, Path(cls.tmp.name) / 'ring.so')
        cls.lib.ng2_ring_negative_certificate.argtypes = [C.POINTER(Result)]
        cls.lib.ng2_ring_negative_certificate.restype = C.c_int

    def judged(self, pixels, scene=None):
        status, value = offer.normal_assess(self.lib, bytes(pixels), scene or ring117.partial_five_scene())
        self.assertEqual(0, status)
        return value

    def rows(self, pixels):
        value = self.judged(pixels)
        return [(value.rows[i].left, value.rows[i].sy) for i in range(value.row_count)]

    def test_TEST167_a_chests_lower_price_makes_the_row_with_two_signs(self):
        for chest in range(3):
            for lower_top in (LOWER, LOWER + 1):  # an 8-row line that starts lower ends past the last price row
                with self.subTest(chest=chest, lower_top=lower_top):
                    self.assertEqual([(LEFT, SY)], self.rows(shop(chest, lower_top=lower_top)),
                                     'three goods and three prices in view are a row, as the image judgement reads them')

    def test_TEST167_one_sign_on_either_side_makes_the_same_row(self):
        self.assertEqual([(LEFT, SY)], self.rows(shop(signs=1)))
        right = shop(signs=1)
        closed.single.draw_faces(right, LEFT, SY, (None, WHOLE))
        self.assertEqual([(LEFT, SY)], self.rows(right))

    def test_TEST167_the_row_alone_never_says_the_target_is_absent(self):
        value = self.judged(shop())
        self.assertEqual((0, 1, 1), (value.outcome, value.coverage, value.partial_safe_no_positive),
                         'the Scene shows goods in part: finding the row is no proof of absence')
        self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))

    def test_TEST167_the_one_sign_shop_keeps_its_proof(self):
        # FR-117: one whole sign, the chest in the middle, three separate price lines.
        value = self.judged(ring117.separate_chest_price_pixels(), ring117.separate_price_scene())
        self.assertEqual((3, 7, 3), (value.outcome, value.certificate.policy_version,
                                     value.certificate.layout_version))
        self.assertEqual(1, self.lib.ng2_ring_negative_certificate(C.byref(value)))

    def test_TEST167_the_target_beside_a_chest_is_still_found(self):
        for signs in (1, 2):
            with self.subTest(signs=signs):
                self.assertIn(self.judged(shop(chest=2, signs=signs, target=True)).outcome, (1, 2))

    def test_TEST167_signs_a_pixel_or_two_apart_decide_the_same_shop(self):
        # Two signs offer the same row from either side; drawn 1-2 px apart they offer two placements of it.
        for offset in (0, 1, 2, -1):
            second = (WHOLE[0] + offset,) + WHOLE[1:]
            for chest in range(3):
                with self.subTest(offset=offset, chest=chest):
                    pixels = shop(chest)
                    closed.single.draw_faces(pixels, LEFT, SY, (WHOLE, second))
                    value = self.judged(pixels, ring117.separate_price_scene())
                    self.assertEqual((3, 2, 1), (value.outcome, value.coverage,
                                                 self.lib.ng2_ring_negative_certificate(C.byref(value))),
                                     'all three goods in view and none the target: the shop is decided')
                    partial = self.judged(pixels)
                    self.assertEqual((0, 1, 0), (partial.outcome, partial.coverage,
                                                 self.lib.ng2_ring_negative_certificate(C.byref(partial))),
                                     'goods in part stay undecided however many placements are offered')
            with self.subTest(offset=offset, target=True):
                pixels = shop(chest=2, target=True)
                closed.single.draw_faces(pixels, LEFT, SY, (WHOLE, second))
                for scene in (ring117.separate_price_scene(), ring117.partial_five_scene()):
                    value = self.judged(pixels, scene)
                    self.assertEqual((2, 0), (value.outcome, self.lib.ng2_ring_negative_certificate(C.byref(value))),
                                     'the target is found in every placement')

    def test_TEST167_what_is_not_the_price_row_makes_no_row(self):
        dark = shop()
        for y in range(SY + 24, SY + 66):
            for x in range(LEFT + 72 - 17, LEFT + 72 + 18):
                closed.single._put(dark, x, y, (20, 12, 10))
        cases = {'two lower prices': shop(also_lower=(0,)),
                 'no third price': shop(missing=(2,)),
                 'no price under the chest': shop(missing=(1,)),
                 'a lower price that ends past the last price row': shop(lower_top=LOWER + 2),
                 'a lower price far below': shop(lower_top=LOWER + 8),
                 'a good that is not lit': dark,
                 'a sign cut at the top': shop(sign=(-15, -5, 30, 20)),
                 'prices behind the beat markers': lowered(shop(), 120)}
        self.assertEqual([(LEFT, SY + 100)], self.rows(lowered(shop(), 100)), 'the row further down is in view')
        for name, pixels in cases.items():
            with self.subTest(case=name):
                self.assertEqual([], self.rows(pixels))

    def test_TEST167_the_search_for_one_sign_only_is_gone_from_the_product(self):
        # It stays only for the tests of the earlier rule's own guards (tests/test_native_price_geometry117.py).
        earlier = re.compile(r'^#ifdef NG2_TEST_WITHOUT_RING_PRICE_ROW\n.*?^#(?:else|endif)\n', re.M | re.S)
        for name in ('NG2Ring.c', 'NG2ShopPriceGeometry.h', 'NG2Perception.c'):
            source = (CORE / name).read_text(encoding='utf-8')
            self.assertNotIn('ng2_shop_lower_price_geometry(', earlier.sub('', source), name)
        self.assertNotIn('define NG2_TEST_WITHOUT_RING_PRICE_ROW',
                         ''.join(path.read_text(encoding='utf-8') for path in CORE.iterdir() if path.suffix in ('.c', '.h')))


if __name__ == '__main__':
    unittest.main()
