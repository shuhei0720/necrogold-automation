"""TEST143 price line: one shared price-row rule for producer and verifiers.

Procedural pixels reproduce the received geometry of e9430f70 capture 125
(left 267, sy 153): one price drawn lower than the other two (a taller
item such as a chest) and one white item-highlight pixel above it,
separated by blank rows. No phone pixels are embedded; this is not phone
acceptance.
"""
import ctypes as C
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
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


def lowered(slots=(0,), shift=5, speck=True, extend=0):
    """A lower price (sy+83..89) and one item highlight pixel at sy+74.

    ``extend`` copies the lowered price's bottom row that many rows further
    down, making the line taller than the received one."""
    pixels = bytearray(goods.relative_single_pixels())
    for slot in slots:
        ink = move_price(pixels, slot, shift)
        bottom = max(y for _, y, _ in ink)+shift
        for x, y, colour in ink:
            if y+shift == bottom:
                for k in range(1, extend+1):
                    _put(pixels, x, bottom+k, colour)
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

    def test_a_lower_price_on_the_last_price_line_reads_the_same_with_or_without_a_highlight(self):
        # sy+84..90 is a complete FR-117 lower line (a blank row sy+91 follows).
        # An unrelated highlight pixel above it must not change the outcome.
        for speck in (False, True):
            with self.subTest(highlight=speck):
                status, result = self.assess(lowered(shift=6, speck=speck))
                self.assertEqual((0, 3, 2, 19), (status, result.outcome, result.coverage,
                    result.certificate.policy_version))
                box = list(result.certificate.price_boxes[0])
                self.assertEqual((SY+84, 5), (box[1], box[3]),
                    'the box is the price line clipped by the unchanged sy+89 window')
                self.assertEqual((1, 1), self.certified(result))

    def test_a_producer_claim_its_own_certificate_rejects_leaves_the_earlier_result(self):
        # Two lower prices pass the per-price window but not the shared row
        # rule. The producer checks its own claim (like policy 137) instead of
        # leaving it to the final safety net, so later producers still run and
        # nothing is marked as a rejected certificate.
        status, result = self.assess(lowered(slots=(0, 1)))
        self.assertEqual((0, 0), (status, result.outcome))
        self.assertNotEqual(2, result.coverage)
        self.assertEqual(0, result.certificate.failure_flags & 2048,
            'the coverage121 producer never hands over a claim its certificate rejects')
        self.assertNotEqual(19, result.certificate.policy_version)

    def test_a_rejected_certificate_flag_is_an_ordinary_unknown_for_the_controller(self):
        # The final safety net marks NG2_RING_COV_CERTIFICATE on an
        # INCOMPLETE UNKNOWN result. It is diagnosis only: the controller
        # continues exactly as for the same result without the flag.
        status, unknown = self.assess(lowered(slots=(0, 1)))
        self.assertEqual((0, 0), (status, unknown.outcome))
        states = []
        for flags in (0, 2048):
            value = goods.Result.from_buffer_copy(bytes(unknown))
            value.certificate.failure_flags = flags
            lib = self.independent()
            goods.cycle_functions(lib)
            h = native.NativeControllerTests(methodName='runTest')
            h.lib = lib
            h.setUp()
            self.addCleanup(h.doCleanups)
            h.engine = lib.ng2_controller_create_cycle(native.SECOND)
            h.addCleanup(lib.ng2_controller_destroy, h.engine)
            q = cycle.NativeCycle094Tests(methodName='runTest')
            q.lib, q.h = lib, h
            self.assertEqual(1, h.observe(native.Scene.from_buffer_copy(bytes(goods.relative_single_scene()))))
            job = q.cycle()
            self.assertEqual(1, lib.ng2_controller_cycle_worker_begin(h.engine,
                job.job_id, job.capture_id, job.prefix, h.now))
            value.started_ns, value.finished_ns = h.now, h.now+1
            h.now += 2
            self.assertEqual(1, lib.ng2_controller_cycle_assess(h.engine,
                job.job_id, job.capture_id, job.prefix, h.now, C.byref(value)))
            ready, command = h.tick()
            states.append((bytes(q.cycle()), h.status().reason, h.status().terminal,
                           ready, command.kind if ready else 0))
        self.assertEqual(states[0], states[1])
        self.assertEqual(0, states[0][2], 'an unproved coverage is not a terminal failure')

    def test_the_same_rule_keeps_an_unexplained_or_incomplete_row_unknown(self):
        cases = {}
        below = bytearray(goods.relative_single_pixels())
        _put(below, LEFT+36+2, SY+87, WHITE)
        cases['white_below_a_price'] = bytes(below)
        cases['two_lower_prices'] = lowered(slots=(0, 1))
        cases['lower_price_cut_by_the_row_end'] = lowered(shift=8)
        cases['lower_price_not_below_the_baseline'] = lowered(shift=3)
        # sy+84..91: one row past the last line a lower price may use
        # (FR-117: rows sy+82..sy+90 with a blank row after it).
        cases['lower_price_past_the_last_price_line'] = lowered(shift=6, extend=1)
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
            'lower_line_far_below_the_image': (0, [x, 100000, 15, 7]),
            'two_lower_prices': (1, [base.certificate.price_boxes[1][0], SY+83, 15, 6]),
        }
        for name, (slot, box) in forgeries.items():
            with self.subTest(forgery=name):
                forged = goods.Result.from_buffer_copy(bytes(base))
                for k in range(4):
                    forged.certificate.price_boxes[slot][k] = box[k]
                self.assertEqual((0, 0), self.certified(forged))
        # A lower box shorter than a full line: with the band at sy+75..81 a
        # box at sy+84..85 is outside the band but never reaches row sy+88,
        # where every 7..9-row line starting at sy+82..84 ends.
        bx = [base.certificate.price_boxes[s][0] for s in range(3)]
        for name, lower, verdict in (('lower_line_shorter_than_a_full_line', [bx[0], SY+84, 15, 2], (0, 0)),
                                     ('lower_line_clipped_by_the_window', [bx[0], SY+84, 15, 5], (1, 1))):
            with self.subTest(band='sy+75', lower=name):
                forged = goods.Result.from_buffer_copy(bytes(base))
                for slot, box in ((0, lower), (1, [bx[1], SY+75, 15, 7]), (2, [bx[2], SY+75, 15, 7])):
                    for k in range(4):
                        forged.certificate.price_boxes[slot][k] = box[k]
                self.assertEqual(verdict, self.certified(forged))
        # A box that moves back inside the baseline band is the ordinary row the
        # earlier band rule already certified; the shared rule keeps accepting it.
        ordinary = goods.Result.from_buffer_copy(bytes(base))
        for k, v in enumerate([x, SY+82, 15, 3]):
            ordinary.certificate.price_boxes[0][k] = v
        self.assertEqual((1, 1), self.certified(ordinary))


if __name__ == '__main__':
    unittest.main()
