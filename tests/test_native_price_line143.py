"""TEST143 price line: one shared price-row rule for producer and verifiers.

Procedural pixels reproduce the received geometry of e9430f70 capture 125
(left 267, sy 153): one price drawn lower than the other two (a taller
item such as a chest) and one white item-highlight pixel above it,
separated by blank rows. No phone pixels are embedded; this is not phone
acceptance.
"""
import ctypes as C
import unittest

from tests import test_native_goods_coverage121 as goods
from tests.test_native_shop_coverage102 import normal_assess, _put
from tests.test_target_assessment087 import FEATURES

WIDTH = 896
LEFT, SY = 267, 153
BACKGROUND = (29, 19, 17)
WHITE = (245, 245, 245)


def white(pixels, x, y):
    r, g, b = pixels[4*(y*WIDTH+x):4*(y*WIDTH+x)+3]
    return min(r, g, b) > 140 and max(r, g, b)-min(r, g, b) < 40


def move_price(pixels, slot, shift):
    """Move one slot's whole price glyph row down by ``shift`` pixels."""
    cx = LEFT+36*slot
    ink = [(x, y, tuple(pixels[4*(y*WIDTH+x):4*(y*WIDTH+x)+3]))
           for y in range(SY+69, SY+91) for x in range(cx-11, cx+12) if white(pixels, x, y)]
    assert len(ink) >= 18, 'fixture price must be complete'
    for x, y, _ in ink:
        _put(pixels, x, y, BACKGROUND)
    for x, y, colour in ink:
        _put(pixels, x, y+shift, colour)
    return ink


def lowered(slots=(0,), shift=5, speck=True):
    """A lower price (sy+83..89) and one item highlight pixel at sy+74."""
    pixels = bytearray(goods.relative_single_pixels())
    for slot in slots:
        move_price(pixels, slot, shift)
    if speck:
        _put(pixels, LEFT-4, SY+74, WHITE)
    return bytes(pixels)


class NativePriceLine143Tests(unittest.TestCase):
    setUpClass = classmethod(goods.NativeGoodsCoverage121Tests.setUpClass.__func__)
    independent = classmethod(goods.NativeGoodsCoverage121Tests.independent.__func__)

    def assess(self, pixels):
        scene = goods.relative_single_scene()
        return normal_assess(self.lib, pixels, scene)

    def certified(self, result):
        scene = goods.relative_single_scene()
        return (self.lib.ng2_ring_negative_certificate(C.byref(result)),
                self.independent().goods121_consumer(C.byref(scene), C.byref(result)))

    def test_lower_price_with_item_highlight_above_is_a_complete_negative_row(self):
        status, result = self.assess(lowered())
        self.assertEqual((0, 3, 2, 19), (status, result.outcome, result.coverage,
            result.certificate.policy_version),
            'a lower price and an item pixel above it are one ordinary complete offer row')
        self.assertEqual((3, 3, 0), (result.certificate.observed_items,
            result.certificate.observed_prices, result.certificate.unmatched_prices))
        box = list(result.certificate.price_boxes[0])
        self.assertEqual((SY+83, 6), (box[1], box[3]),
            'the price box is the price line only, not the highlight nine rows above; '
            'the measuring window still ends at sy+89 as before')
        for slot in (1, 2):
            self.assertEqual((SY+78, 7), (result.certificate.price_boxes[slot][1],
                result.certificate.price_boxes[slot][3]))
        self.assertEqual((1, 1), self.certified(result),
            'the Ring certificate and the independent C witness use the same row rule')

    def test_the_same_rule_keeps_an_unexplained_or_incomplete_row_unknown(self):
        cases = {}
        below = bytearray(goods.relative_single_pixels())
        _put(below, LEFT+36+2, SY+87, WHITE)
        cases['white_below_a_price'] = bytes(below)
        cases['two_lower_prices'] = lowered(slots=(0, 1))
        cases['lower_price_cut_by_the_row_end'] = lowered(shift=8)
        cases['lower_price_not_below_the_baseline'] = lowered(shift=3)
        double = bytearray(lowered())
        cx = LEFT
        for x, y, colour in [(x, y, tuple(double[4*(y*WIDTH+x):4*(y*WIDTH+x)+3]))
                             for y in range(SY+83, SY+90) for x in range(cx-11, cx+12)
                             if white(double, x, y)]:
            _put(double, x, y-12, colour)
        cases['two_price_lines_in_one_column'] = bytes(double)
        for name, pixels in cases.items():
            with self.subTest(case=name):
                status, result = self.assess(pixels)
                self.assertEqual(0, status, 'a price layout outside the rule is not a kernel failure')
                self.assertEqual(0, result.outcome)
                self.assertNotEqual(2, result.coverage)
                self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(result)))

    def test_a_target_in_the_lower_price_slot_still_vetoes_absence(self):
        sprite = FEATURES['icons'][0]
        pixels = bytearray(lowered())
        top, sx = SY+35, LEFT-sprite['width']//2
        for y in range(top, top+sprite['height']):
            for x in range(sx, sx+sprite['width']):
                _put(pixels, x, y, (27, 17, 12))
        for x, y, r, g, b in sprite['bright']:
            _put(pixels, sx+x, top+y, (r, g, b))
        for x, y in sprite['dark']:
            _put(pixels, sx+x, top+y, (0, 0, 0))
        status, result = self.assess(bytes(pixels))
        self.assertEqual(0, status)
        self.assertIn(result.outcome, (1, 2), 'the target search is independent of prices')
        self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(result)))

    def test_forged_price_rows_are_rejected_by_the_ring_and_the_independent_witness(self):
        status, base = self.assess(lowered())
        self.assertEqual((0, 3), (status, base.outcome))
        x = base.certificate.price_boxes[0][0]
        forgeries = {
            'lower_top_inside_the_baseline_gap': (0, [x, SY+81, 15, 7]),
            'lower_starting_two_lines_down': (0, [x, SY+91, 15, 7]),
            'lower_past_the_row_end': (0, [x, SY+86, 15, 7]),
            'lower_starting_below_a_full_line': (0, [x, SY+85, 15, 4]),
            'price_taller_than_one_line': (0, [x, SY+79, 15, 10]),
            'two_lower_prices': (1, [base.certificate.price_boxes[1][0], SY+83, 15, 6]),
        }
        for name, (slot, box) in forgeries.items():
            with self.subTest(forgery=name):
                forged = goods.Result.from_buffer_copy(bytes(base))
                for k in range(4):
                    forged.certificate.price_boxes[slot][k] = box[k]
                self.assertEqual((0, 0), self.certified(forged))
        # A box that moves back inside the baseline band is the ordinary row the
        # earlier band rule already certified; the shared rule keeps accepting it.
        ordinary = goods.Result.from_buffer_copy(bytes(base))
        for k, v in enumerate([x, SY+82, 15, 3]):
            ordinary.certificate.price_boxes[0][k] = v
        self.assertEqual((1, 1), self.certified(ordinary))


if __name__ == '__main__':
    unittest.main()
