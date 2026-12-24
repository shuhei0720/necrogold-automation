"""TEST168: a price is one line of digits; one clear row above and below its ink shows it whole.

TEST159 run da867cbe (captures 135-153, 17 images): the shop's goods stood on
the bottom row of the screen (the row at sy 261), a chest in the middle.  The
chest's price is drawn lower than the others and ended at y350; the beat
markers cross the screen from y354.  The goods judgement made no row and the
shop was not decided.  The run itself ended then on another cause (``screen``,
FR-159-ITEM-NEIGHBOUR), so the unread shop was found only when the saved
images were read again (2026-12-24).

Two rules refused the row:

* the evidence rule (TEST147) grew the ink of a price by 4 px in every
  direction before asking whether an overlay may hide it.  The 4 px are the
  gap between two digits of one price, which stand side by side; nothing of a
  price continues above or below its one line.  Grown 4 rows down, the
  chest's price (to y350) reached the band the beat markers cross (from y352,
  the markers themselves from y354), though one row before the band and
  three before the markers were clear.  Now the ink is grown 4 px across and
  one row up and down, and it is read over the rows the price-row rule reads
  (sy+69..sy+91), so the bottom of a lower price is itself checked;
* the row search (TEST167) took a SHOP sign for whole only when its box was
  29 rows high.  The received images show 30 rows more often than 29 (224
  signs to 109 in the labelled shop images); the one-sign proof has read both
  as whole since TEST121.  The row search now reads both.

The pictures are drawn; the received images are checked with
tools/goods_corpus.py.
"""
import ctypes as C
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from PIL import Image

from necroprobe import target_assessment as target
from tests import test_native_ring117 as ring117
from tests import test_native_ring_bank094 as bank
from tests import test_native_ring_price_row167 as price_row
from tests import test_native_two_sign_goods123 as two
from tests import test_native_visible_evidence147 as visible
from tests.test_native_ring094 import Result
from tests.test_native_shop_coverage102 import _put, normal_assess

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'patches/loopctrl/ngg2'
KERNEL = ROOT / 'tools/ring_native'
LEFT, BOTTOM = 301, 261  # the goods row at the bottom of the screen (da867cbe: sy 261)
FLOOR, INK = (27, 17, 15), (245, 245, 245)
BAND = 352               # the first row of the band the beat markers cross (they are drawn from y354)
THIRTY = (-15, -15, 30, 30)  # a SHOP sign 30 rows high, as most received signs are (da867cbe: y246-275 at sy 261)
LATE30 = (-15, -14, 30, 30)  # 30 rows with the extra row below: its centre, and its row, are one px lower


def white(pixels, x, y):
    r, g, b = pixels[4 * (y * 896 + x):4 * (y * 896 + x) + 3]
    return min(r, g, b) > 140 and max(r, g, b) - min(r, g, b) < 40


def bottom_shop(sy=BOTTOM, lower=1, top=82, anchor='glyph', faces=None):
    """The bank shop at (LEFT, sy); the price of slot ``lower`` is a chest's: 8 rows from sy+top.

    ``anchor``: what shows that this is the shop, the SHOP glyph of the sign or the merchant.
    ``faces``: the boxes of the left and right sign drawn instead (plain boards, so with the merchant).
    """
    pixels = visible.pixels(left=LEFT, sy=sy, missing_merchant=anchor != 'merchant',
                            missing_shop_glyph=anchor != 'glyph')
    if faces is not None:
        price_row.closed.single.draw_faces(pixels, LEFT, sy, faces)
    cx = LEFT + 36 * lower
    for y in range(sy + 67, min(414, sy + 96)):
        for x in range(cx - 14, cx + 15):
            if white(pixels, x, y):
                _put(pixels, x, y, FLOOR)
    for column in range(2):
        for y, row in enumerate(price_row.DIGIT):
            for x, bit in enumerate(row):
                if bit == '1':
                    _put(pixels, cx - 3 + 4 * column + x, sy + top + y, INK)
    return pixels


class NativePriceInkRows168Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='ink168-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.lib = bank.NativeRingBank094Tests.build_library(CORE / 'NG2Ring.c', Path(cls.tmp.name) / 'ring.so')
        cls.lib.ng2_ring_negative_certificate.argtypes = [C.POINTER(Result)]
        cls.lib.ng2_ring_negative_certificate.restype = C.c_int
        cls.consumer = visible.consumer_library(Path(cls.tmp.name))

    def judged(self, pixels, scene):
        status, value = normal_assess(self.lib, bytes(pixels), scene)
        self.assertEqual(0, status)
        return value

    def rows(self, value):
        return [(value.rows[i].left, value.rows[i].sy) for i in range(value.row_count)]

    def test_TEST168_a_chests_price_three_rows_above_the_beat_markers_is_read(self):
        # da867cbe: the chest's price ends at y350 (sy+89); one clear row, then the band from y352.
        for sy in (BOTTOM - 1, BOTTOM):
            for lower in range(3):
                for anchor in ('glyph', 'merchant'):
                    with self.subTest(sy=sy, lower=lower, anchor=anchor):
                        pixels = bottom_shop(sy, lower, anchor=anchor)
                        self.assertLess(sy + 82 + 7 + 1, BAND, 'the row below the price is outside the band')
                        scene = two.shop_scene(LEFT, sy)
                        value = self.judged(pixels, scene)
                        self.assertEqual([(LEFT, sy)], self.rows(value))
                        self.assertEqual((3, 2, 24), (value.outcome, value.coverage, value.certificate.policy_version),
                                         'three goods in view and none the target: the shop is decided')
                        self.assertEqual(1, self.lib.ng2_ring_negative_certificate(C.byref(value)))
                        self.assertEqual(1, self.consumer.goods147_consumer(C.byref(scene), C.byref(value)),
                                         'the controller reads the same proof')

    def target_is_never_absent(self, faces=None, sy=BOTTOM):
        for cell in range(3):
            for lift in (0, 6):
                with self.subTest(target_cell=cell, lift=lift):
                    pixels = bottom_shop(sy, anchor='merchant', faces=faces)
                    visible.put_target(pixels, LEFT + 36 * cell, sy, lift)
                    value = self.judged(pixels, two.shop_scene(LEFT, sy))
                    self.assertIn(value.outcome, (1, 2))
                    self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))

    def test_TEST168_signs_of_thirty_rows_decide_the_bottom_row(self):
        # da867cbe as it was: the bottom row, a chest's price, and signs 30 rows high.
        whole = price_row.WHOLE
        scene = two.shop_scene(LEFT, BOTTOM)
        for faces in ((THIRTY, None), (None, THIRTY), (THIRTY, THIRTY), (whole, THIRTY), (THIRTY, whole)):
            with self.subTest(faces=faces):
                value = self.judged(bottom_shop(anchor='merchant', faces=faces), scene)
                self.assertEqual([(LEFT, BOTTOM)], self.rows(value))
                self.assertEqual((3, 2, 24, 1, 1),
                                 (value.outcome, value.coverage, value.certificate.policy_version,
                                  self.lib.ng2_ring_negative_certificate(C.byref(value)),
                                  self.consumer.goods147_consumer(C.byref(scene), C.byref(value))))
                self.target_is_never_absent(faces)

    def test_TEST168_two_signs_of_different_height_still_decide_and_never_hide_the_target(self):
        # A 29-row and a 30-row sign can now both offer the row, one px apart (as two signs drawn
        # 1-2 px apart do, TEST167). Both places are judged: the shop is decided, the target is found.
        whole = price_row.WHOLE
        scene = two.shop_scene(LEFT, BOTTOM)
        for faces in ((whole, LATE30), (LATE30, whole)):
            with self.subTest(faces=faces):
                value = self.judged(bottom_shop(anchor='merchant', faces=faces), scene)
                self.assertEqual([(LEFT, BOTTOM + 1), (LEFT, BOTTOM)], self.rows(value))
                self.assertEqual((3, 2, 24, 1, 1),
                                 (value.outcome, value.coverage, value.certificate.policy_version,
                                  self.lib.ng2_ring_negative_certificate(C.byref(value)),
                                  self.consumer.goods147_consumer(C.byref(scene), C.byref(value))))
                self.target_is_never_absent(faces)
        # Signs that put the row one px lower than the goods stand: whatever is decided, never an absent target.
        for faces in ((LATE30, None), (LATE30, LATE30)):
            with self.subTest(faces=faces):
                self.assertEqual([(LEFT, BOTTOM + 1)],
                                 self.rows(self.judged(bottom_shop(anchor='merchant', faces=faces), scene)))
                self.target_is_never_absent(faces)

    def test_TEST168_the_target_on_the_bottom_row_is_never_read_as_absent(self):
        for sy in (BOTTOM - 1, BOTTOM):
            for cell in range(3):
                for lift in (0, 6):
                    with self.subTest(sy=sy, cell=cell, lift=lift):
                        pixels = bottom_shop(sy)
                        visible.put_target(pixels, LEFT + 36 * cell, sy, lift)
                        value = self.judged(pixels, two.shop_scene(LEFT, sy))
                        self.assertEqual([(LEFT, sy)], self.rows(value))
                        self.assertIn(value.outcome, (1, 2))
                        self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))

    def test_TEST168_goods_in_part_or_no_shop_anchor_stay_undecided(self):
        scene = two.shop_scene(LEFT, BOTTOM)
        scene.goods = 1
        for name, pixels, judged_scene in (('the Scene shows goods in part', bottom_shop(), scene),
                                           ('neither the glyph nor the merchant', bottom_shop(anchor=None),
                                            two.shop_scene(LEFT, BOTTOM))):
            with self.subTest(case=name):
                value = self.judged(pixels, judged_scene)
                self.assertEqual([(LEFT, BOTTOM)], self.rows(value), 'the row is found; it is no proof')
                self.assertEqual((0, 1, 0), (value.outcome, value.coverage,
                                             self.lib.ng2_ring_negative_certificate(C.byref(value))))

    def test_TEST168_a_price_whose_next_row_is_the_band_is_not_read(self):
        for name, sy, top in (('the same picture one row lower', BOTTOM + 1, 82),
                              ('a lower price that ends one row later', BOTTOM, 83),
                              ('two rows lower', BOTTOM + 2, 82),
                              ('inside the band', BOTTOM + 12, 82)):
            with self.subTest(case=name):
                value = self.judged(bottom_shop(sy, top=top), two.shop_scene(LEFT, sy))
                self.assertEqual([], self.rows(value))
                self.assertNotEqual(3, value.outcome)
                self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))
        # The lower price may end at sy+90 (TEST167); one row higher on the screen it is clear again.
        value = self.judged(bottom_shop(BOTTOM - 1, top=83), two.shop_scene(LEFT, BOTTOM - 1))
        self.assertEqual(([(LEFT, BOTTOM - 1)], 3), (self.rows(value), value.outcome))

    def test_TEST168_a_sign_thirty_rows_high_is_a_whole_sign_for_the_row_search(self):
        # The TEST167 picture (a chest's lower price under two signs), where only the price-row rule finds the row.
        for rows in (72, 100):
            for chest in range(3):
                for sign in (price_row.WHOLE, THIRTY, (-15, -15, 31, 30)):
                    with self.subTest(rows=rows, chest=chest, sign=sign):
                        pixels = price_row.lowered(price_row.shop(chest, sign=sign), rows)
                        value = self.judged(pixels, ring117.partial_five_scene())
                        self.assertEqual([(price_row.LEFT, price_row.SY + rows)], self.rows(value))
            for name, sign in (('31 rows', (-15, -16, 30, 31)), ('28 rows', (-15, -14, 30, 28)),
                               ('cut at the top', (-15, -5, 30, 20))):
                with self.subTest(rows=rows, sign=name):
                    pixels = price_row.lowered(price_row.shop(sign=sign), rows)
                    self.assertEqual([], self.rows(self.judged(pixels, ring117.partial_five_scene())))


def picture(boxes):
    """White boxes (x0, y0, x1, y1, all inclusive) on a dark floor, and the same as rows of bits."""
    image = Image.new('RGB', (896, 414), (40, 30, 20))
    bits = [0] * 414
    for x0, y0, x1, y1 in boxes:
        image.paste((200, 200, 200), (x0, y0, x1 + 1, y1 + 1))
        for y in range(y0, y1 + 1):
            bits[y] |= ((1 << (x1 - x0 + 1)) - 1) << x0
    return image.convert('RGBA').tobytes(), bits


def prices(left, rows, columns=None):
    """One block of ink per slot: rows[slot] = (first, last); columns[slot] = (first, last), else 4 px at the centre."""
    boxes = []
    for slot in range(3):
        x0, x1 = (columns or {}).get(slot, (left + 36 * slot - 2, left + 36 * slot + 1))
        boxes.append((x0, rows[slot][0], x1, rows[slot][1]))
    return boxes


class PriceInkRule168Tests(unittest.TestCase):
    """The one rule in its three copies: the shared definition, the kernel's copy and the Python twin."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='inkrule168-')
        cls.addClassCleanup(cls.tmp.cleanup)
        harness = Path(cls.tmp.name) / 'copies.c'
        harness.write_text('#include "%s"\n#include "%s"\n'
                           'int kernel_copy(const unsigned char *rgba,int left,int sy){return row_seen(rgba,left,sy);}\n'
                           'int shared(const unsigned char *rgba,int left,int sy){\n'
                           ' return ng2_goods_row_seen(rgba,896*4,left,sy);}\n'
                           % (KERNEL / 'observe.c', CORE / 'NG2ShopPriceGeometry.h'))
        library = Path(cls.tmp.name) / 'copies.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-fPIC',
                        '-shared', str(harness), '-o', str(library)], check=True)
        cls.copies = C.CDLL(str(library))
        for name in ('kernel_copy', 'shared'):
            getattr(cls.copies, name).argtypes = [C.c_char_p, C.c_int, C.c_int]

    def seen(self, boxes, left, sy):
        raw, bits = picture(boxes)
        answers = (self.copies.shared(raw, left, sy), self.copies.kernel_copy(raw, left, sy),
                   int(target._row_seen(bits, left, sy)))
        self.assertEqual(1, len(set(answers)), 'shared, kernel, twin: %r at %r' % (answers, (left, sy)))
        return answers[0]

    def test_TEST168_the_bits_are_the_twins_own_reading(self):
        raw, bits = picture(prices(303, ((336, 342), (343, 350), (336, 342))) + [(700, 20, 760, 60)])
        own, _rows = target._observations(raw, lambda: False)
        self.assertEqual(list(own), bits)

    def test_TEST168_one_clear_row_below_the_ink(self):
        ordinary = (336, 342)
        # da867cbe: sy 261, the chest's price on rows 343-350, the band from 352.
        self.assertEqual(1, self.seen(prices(303, (ordinary, (343, 350), ordinary)), 303, 261))
        self.assertEqual(0, self.seen(prices(303, (ordinary, (344, 351), ordinary)), 303, 261),
                         'the row below the ink is the band')
        self.assertEqual(0, self.seen(prices(303, (ordinary, (345, 352), ordinary)), 303, 261))
        for slot in range(3):
            with self.subTest(lower=slot):
                rows = [ordinary] * 3
                rows[slot] = (343, 350)
                self.assertEqual(1, self.seen(prices(303, rows), 303, 261))
                rows[slot] = (344, 351)
                self.assertEqual(0, self.seen(prices(303, rows), 303, 261))

    def test_TEST168_the_ink_is_read_down_to_the_last_price_row(self):
        # A lower price may end at sy+90 (ng2_goods_price_line). Its last rows are part of the ink:
        # ink that reaches the band is not passed over because the reading stopped above it.
        ordinary = (336, 342)
        self.assertEqual(1, self.seen(prices(303, (ordinary, (343, 350), ordinary)), 303, 260))
        self.assertEqual(0, self.seen(prices(303, (ordinary, (346, 352), ordinary)), 303, 262),
                         'sy+84..sy+90: the last row is inside the band')
        self.assertEqual(0, self.seen(prices(303, (ordinary, (346, 353), ordinary)), 303, 262),
                         'sy+84..sy+91')
        self.assertEqual(0, self.seen(prices(303, (ordinary, (344, 351), ordinary)), 303, 260),
                         'ink on sy+91, the last row read, with the band next to it')

    def test_TEST168_four_pixels_across_as_before(self):
        # The buttons at the bottom right ({717,315,896,414}); the third price beside them.
        rows = ((330, 336),) * 3
        self.assertEqual(1, self.seen(prices(633, rows, {2: (709, 712)}), 633, 249))
        self.assertEqual(0, self.seen(prices(633, rows, {2: (710, 713)}), 633, 249),
                         'a digit 4 px further right could stand under the buttons')

    def test_TEST168_one_clear_row_before_a_fixed_overlay_below(self):
        # The same price above the buttons: its line ends one clear row above them. (The row above
        # the ink cannot decide anything with today's overlays: whatever ends just above a price
        # has already met the item area, which is wider than the grown ink.)
        self.assertEqual(1, self.seen(prices(633, ((307, 313),) * 3, {2: (710, 713)}), 633, 236))
        self.assertEqual(0, self.seen(prices(633, ((308, 314),) * 3, {2: (710, 713)}), 633, 236))

    def test_TEST168_no_ink_is_not_in_view(self):
        self.assertEqual(0, self.seen(prices(303, ((336, 342),) * 3)[:2], 303, 261))
        self.assertEqual(0, self.seen([], 303, 261))

    def test_TEST168_the_three_copies_agree_anywhere(self):
        rng = random.Random(168)
        answers = set()
        for _case in range(30):
            boxes = []
            for _ in range(70):
                x, y = rng.randrange(280, 880), rng.randrange(230, 400)
                boxes.append((x, y, min(895, x + rng.randrange(0, 4)), min(413, y + rng.randrange(0, 7))))
            raw, bits = picture(boxes)
            for _ in range(60):
                left, sy = rng.randrange(290, 720), rng.randrange(200, 330)
                values = (self.copies.shared(raw, left, sy), self.copies.kernel_copy(raw, left, sy),
                          int(target._row_seen(bits, left, sy)))
                self.assertEqual(1, len(set(values)), (values, left, sy))
                answers.add(values[0])
        self.assertEqual({0, 1}, answers)


if __name__ == '__main__':
    unittest.main()
