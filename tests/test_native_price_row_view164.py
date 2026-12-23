"""TEST164: three goods are in view when their prices make the one price row, a chest's lower price included.

TEST163 lap 6 (2b501479, captures 121 and 122) and TEST154 (22ca7858, capture
123): a chest, two other goods and all three prices were on screen, but the
image judgement read the goods as partial and the run stopped with ``goods``.
A chest is taller, so its price is drawn about 8 px lower than the others
(FR-117), and the judgement looked for three prices in one common 9-row
window.  A supplement read the lower price only for a shop with exactly one
sign in view.  The ring judgement already has one general rule for the price
row (TEST143, FR-143-PRICE-LINE): every price is one line, the ordinary ones
share a band and at most one is lower.  The image judgement now uses the same
layout for every shop, and the one-sign supplement is gone.

The pictures are drawn; the received images are checked with
tools/goods_corpus.py.
"""
import unittest

from tests import test_goods_row_evidence147 as row
from tests import test_native_ring117 as ring117

PARTIAL, VISIBLE = 1, 2
INK, FLOOR = (200, 200, 200), None
LOWER = 91  # eight rows below the ordinary prices (top+83), as in both received pictures


def shop(lower=(), lower_top=LOWER, height=7, signs=1, left=338, top=200, width=4, missing=()):
    """The TEST147 shop with the prices of ``lower`` drawn as a taller line further down."""
    image = row.shop(left=left, top=top)
    if signs == 2:
        image.paste((200, 190, 10), (left + 72 - 6, top, left + 72 + 15, top + 21))
    for slot in range(3):
        if slot in lower or slot in missing:
            x = left + 36 * slot
            below = image.crop((x - 12, top + 100, x + 13, top + 106))
            image.paste(below, (x - 12, top + 82))
            if slot in lower:
                image.paste(INK, (x, top + lower_top, x + width, top + lower_top + height))
    return image


class NativePriceRowView164Tests(row.GoodsRowEvidenceTests):
    """The TEST147 cases run again beside the new ones."""

    def test_TEST164_one_lower_price_in_any_slot_is_a_full_row(self):
        for signs in (1, 2):
            for slot in range(3):
                for lower_top in (LOWER - 1, LOWER, LOWER + 1):
                    with self.subTest(signs=signs, slot=slot, lower_top=lower_top):
                        self.assertEqual(VISIBLE, self.goods(shop((slot,), lower_top, signs=signs)))

    def test_TEST164_the_ordinary_row_reads_as_before(self):
        for signs in (1, 2):
            self.assertEqual(VISIBLE, self.goods(shop(signs=signs)))

    def test_TEST164_what_is_not_the_price_row_stays_partial(self):
        cases = {'two lower prices': shop((0, 2)),
                 'three lower prices far below the ordinary place': shop((0, 1, 2), LOWER + 8),
                 'no third price': shop(missing=(1,)),
                 'no ordinary price beside the lower one': shop((1,), missing=(2,)),
                 'a lower price past the last price line': shop((1,), LOWER + 7),
                 'a line taller than a price': shop((1,), LOWER, height=10),
                 'too little ink for a price': shop((1,), LOWER, height=8, width=2)}
        below = shop((1,))
        below.paste(INK, (338 + 36 + 1, 200 + 99, 338 + 36 + 3, 200 + 100))
        cases['something white under the lower price'] = below
        for name, image in cases.items():
            with self.subTest(case=name):
                self.assertEqual(PARTIAL, self.goods(image))

    def test_TEST164_a_lower_price_that_an_overlay_may_hide_is_not_in_view(self):
        # The beat markers cross y 352 and below; the lower price of a row further down reaches them.
        self.assertEqual(VISIBLE, self.goods(shop((1,), left=150, top=248)))
        self.assertEqual(PARTIAL, self.goods(shop((1,), left=150, top=256)))
        self.assertEqual(VISIBLE, self.goods(shop(left=150, top=256)), 'the ordinary row there is clear')

    def test_TEST164_the_one_sign_shop_needs_no_rule_of_its_own(self):
        # The shop the supplement was made for (FR-117): one whole sign, the chest in the middle.
        shown = row.Image.frombytes('RGBA', (896, 414), ring117.separate_chest_price_pixels())
        image = row.synthetic_floor()
        image.paste(shown.crop((213, 130, 393, 250)).convert('RGB'), (213, 130))
        self.assertEqual(VISIBLE, self.goods(image))
        source = (row.CORE / 'NG2Perception.c').read_text(encoding='utf-8')
        self.assertNotIn('ng2_shop_lower_price_geometry', source)


if __name__ == '__main__':
    unittest.main()
