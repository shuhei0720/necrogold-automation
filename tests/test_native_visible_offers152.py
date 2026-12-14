"""TEST152: the visible-evidence negative proof (policy 24) and its offers.

TEST151 lap 3 (668f5951, captures 136-138) and lap 5 (04a9b0d3, captures
130-136) showed three offers, their prices and the shop's sign or merchant in
full view, and stayed UNKNOWN. Three readings of the offers themselves stood
in for something else:

* A yellow offer (the scroll, slot 0) is a yellow component of sign size.
  It lies wholly in its own offer cell, which the sweep and the item witness
  already search, so it is explained by the offers and is not a foreign sign
  (R1). A yellow component anywhere else keeps the proof open.
* Only name line 0 (item 0's name) reaches the icon windows (rows sy+24 to
  sy+35); every name line has white in its top rows, which for line 0 are
  sy+21 to sy+23 on the received images (the band checked is sy+18 to sy+24
  for the row's placement). When that band is in view across the strip and
  holds no white, no name is shown over any icon, so white over an icon is
  the item's own (the shovel's top outline, slot 2). A band under an overlay
  or with any white keeps asking for the item's own name line (R2).
* A price is a white line of at least 18 pixels (the TEST143 price-row rule).
  The drum's two white stick tips (about 13 pixels) between two price
  columns were counted as a fourth, unmatched price. A white fragment of
  fewer than 18 pixels is not a price under any policy; policies 9, 11, 15,
  17 and 18 already said so (R3).

Procedural pixels (the TEST147 fixtures); the received images are checked
with tools/goods_corpus.py.
"""
import unittest

from tests import test_native_visible_evidence147 as visible
from tests import test_native_two_sign_goods123 as two
from tests.test_native_ring_bank094 import bank_data
from tests.test_native_shop_coverage102 import _put
from tests.test_native_sign_glint149 import without_names

LEFT, SY = visible.LEFT, visible.SY
WIDTH = visible.WIDTH
YELLOW, WHITE = (200, 190, 20), (245, 245, 245)


def yellow_offer(out, slot):
    """Slot ``slot``'s offer drawn in the sign's yellow (the scroll of lap 3)."""
    sprite = bank_data()['entries'][slot]['icons'][0]
    cx = LEFT + 36 * slot
    x0, y0 = cx - sprite['width'] // 2, SY + 35
    for x, y, _r, _g, _b in sprite['bright']:
        _put(out, x0 + x, y0 + y, YELLOW)
    return out


def yellow_box(out, x0, y0, width=24, height=20):
    for y in range(y0, y0 + height):
        for x in range(x0, x0 + width):
            _put(out, x, y, YELLOW)
    return out


def icon_white(out, slot):
    """White pixels inside slot ``slot``'s icon window (rows sy+24..sy+35)."""
    cx = LEFT + 36 * slot
    return [(x, y) for y in range(SY + 24, SY + 36) for x in range(cx - 18, cx + 18)
            if min(out[4 * (y * WIDTH + x):4 * (y * WIDTH + x) + 3]) > 140]


def outline_top(out, slot, width=14):
    """A white top outline over slot ``slot``'s icon, as the shovel of lap 3
    (15 pixels in rows sy+32..sy+35): wider than a 4x4 glint."""
    cx = LEFT + 36 * slot
    for x in range(cx - width // 2, cx - width // 2 + width):
        _put(out, x, SY + 33, WHITE)
    _put(out, cx, SY + 32, WHITE)
    return out


def fragment(out, x0, count):
    """``count`` white pixels between slot 0's and slot 1's price columns, in
    the price rows (the drum's stick tips of lap 5)."""
    points = [(x0 + i % 6, SY + 71 + i // 6) for i in range(count)]
    for x, y in points:
        _put(out, x, y, WHITE)
    return out


class VisibleOffers152Tests(visible.VisibleEvidence147Tests):
    # R1: a yellow offer in its own cell.
    def test_TEST152_a_yellow_offer_in_its_own_cell_is_not_a_sign(self):
        for slot in (0, 2):
            with self.subTest(slot=slot):
                value, _ = self.negative(yellow_offer(visible.pixels(missing_merchant=True), slot))
                self.assertEqual(0, value.certificate.unmatched_boards)

    def test_TEST152_a_yellow_component_outside_the_offer_cells_still_opens_the_proof(self):
        cases = (
            ('beyond the row', LEFT + 150, SY + 40),
            ('across two offer cells', LEFT + 6, SY + 40),
            ('reaching above the icon rows', LEFT + 36 - 12, SY + 10),
            ('below the price rows', LEFT + 36 - 12, SY + 80),
        )
        for label, x0, y0 in cases:
            with self.subTest(label=label):
                self.not_negative(yellow_box(visible.pixels(missing_merchant=True), x0, y0), label=label)

    # R2: no name line shown.
    def test_TEST152_white_over_an_icon_with_no_name_shown_is_the_items_own(self):
        for slot in (1, 2):
            with self.subTest(slot=slot):
                out = visible.pixels(missing_merchant=True)
                without_names(out)
                outline_top(out, slot)
                white = icon_white(out, slot)
                self.assertGreaterEqual(max(x for x, _ in white) - min(x for x, _ in white), 4,
                                        'wider than the TEST149 glint box')
                self.negative(out)

    def test_TEST152_a_name_line_in_the_band_still_needs_the_items_own_line(self):
        """Item 0's name is shown (it has white in the band) and reaches over
        slot 1's icon; slot 1's own name is missing (TEST147)."""
        out = visible.pixels(missing_merchant=True, missing_name=1)
        self.assertTrue(icon_white(out, 1))
        self.not_negative(out, label='a shown name line covers an icon whose own name is missing')

    def test_TEST152_a_band_under_an_overlay_is_not_evidence_of_no_name(self):
        """The row beside the pause button (always on screen; its box is in the
        overlay table): the band's part under the button is not in view, so
        the empty band proves nothing there. With names hidden the row alone
        is absence; the same white over slot 1's icon keeps it open."""
        left, sy = 362, 22
        scene = two.shop_scene(left, sy)
        for streak in (False, True):
            out = visible.pixels(left=left, sy=sy, missing_merchant=True)
            dx, dy = left - 360, sy - 120
            for at in range(0, len(out), 4):
                if tuple(out[at:at + 3]) == WHITE:
                    x, y = (at // 4) % WIDTH - dx, (at // 4) // WIDTH - dy
                    if y < 120 + 60:
                        phase = (x // 6 + y // 6) % 3
                        out[at:at + 3] = bytes((25 + 4 * phase, 17 + 2 * phase, 15 + 2 * phase))
            for y in range(0, 45):
                for x in range(429, 465):
                    _put(out, x, y, (60, 60, 60))
            with self.subTest(streak=streak):
                if not streak:
                    self.negative(out, scene)
                    continue
                cx = left + 36
                for x in range(cx - 7, cx + 7):
                    _put(out, x, sy + 33, WHITE)
                value = self.not_negative(out, scene, label='the band is cut by the pause button')
                self.assertNotEqual(visible.POLICY, value.certificate.policy_version)

    # R3: a white fragment of fewer than 18 pixels is not a price.
    def test_TEST152_a_white_fragment_below_price_ink_is_not_a_fourth_price(self):
        value, _ = self.negative(fragment(visible.pixels(missing_merchant=True), LEFT + 15, 13))
        self.assertEqual((3, 0), (value.certificate.observed_prices, value.certificate.unmatched_prices))

    def test_TEST152_a_white_line_with_price_ink_is_still_a_fourth_price(self):
        self.not_negative(fragment(visible.pixels(missing_merchant=True), LEFT + 15, 18),
                          label='eighteen white pixels between two price columns')


# Only the TEST152 cases run here; the TEST147 cases run in their own module.
for _name in [n for n in dir(visible.VisibleEvidence147Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST152'):
        setattr(VisibleOffers152Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
