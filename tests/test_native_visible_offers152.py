"""TEST152: the visible-evidence negative proof (policy 24) and its offers.

TEST151 lap 3 (668f5951, captures 136-138) and lap 5 (04a9b0d3, captures
130-136) showed three offers, their prices and the shop's sign or merchant in
full view, and stayed UNKNOWN. Three readings of the offers themselves stood
in for something else:

* A yellow offer (the scroll, slot 0) is a yellow component of sign size.
  It lies wholly in its own offer cell, which the sweep and the item witness
  already search, so it is explained by the offers and is not a foreign sign
  (R1). A yellow component anywhere else keeps the proof open, and a flat
  yellow shape may hide the target (below).
* Item names are not shown: the user set the game so at TEST148 lap 4
  (2026-12-13) and repeated it on 2026-12-14 ("商品の名前はひょうじしない").
  White over an icon is that item's own pixels (the shovel's top outline,
  slot 2), judged with the rest of the icon by the sweep and the witnesses;
  no name line is searched and the certificate holds no name box (R2). This
  replaces the TEST147 name proof with its TEST149 4x4 glint and an empty
  name band tried first for this receipt. The target's own white keeps the
  target (pinned below).
* White or sign-yellow drawn over the target (an enemy such as a white
  skeleton, the beat-skip text with its dark outline) hides part of it. The
  absence claim holds only with those pixels at their worst (the TEST147
  rule for pixels that may be hidden): filled with the target's own value,
  no target pose where an offer stands may reach the candidate bound .80
  (review of the diff, P1-1).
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
YELLOW, WHITE, INK = (200, 190, 20), (245, 245, 245), (120, 60, 20)


def yellow_offer(out, slot, writing=True):
    """Slot ``slot``'s offer drawn in the sign's yellow. With ``writing`` it is
    the scroll of lap 3: yellow paper with broken dark lines of writing (every
    third row, 4 of each 6 px); without, one flat yellow shape."""
    sprite = bank_data()['entries'][slot]['icons'][0]
    cx = LEFT + 36 * slot
    x0, y0 = cx - sprite['width'] // 2, SY + 35
    for x, y, _r, _g, _b in sprite['bright']:
        line = writing and y % 3 == 1 and x % 6 < 4
        _put(out, x0 + x, y0 + y, INK if line else YELLOW)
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


def cover_block(out, x0, y0, width, height, colour):
    for y in range(y0, y0 + height):
        for x in range(x0, x0 + width):
            _put(out, x, y, colour)
    return out


# Blocks drawn over the target whose top is at ``top``: (label, x offset from
# the centre, y offset from the top, width, height, colour).
COVERS = (
    ('white 8x6 over the top', -4, 0, 8, 6, WHITE),
    ('white 6x4 near the top', -3, 2, 6, 4, WHITE),
    ('white 6x4 in the middle', -3, 12, 6, 4, WHITE),
    ('white 6x4 low', -3, 22, 6, 4, WHITE),
    ('white 16x10 in the middle', -8, 9, 16, 10, WHITE),
    ('yellow 24x20', -12, 4, 24, 20, YELLOW),
    ('yellow 12x10', -6, 8, 12, 10, YELLOW),
)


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
        """The scroll of lap 3 in slot 0: its yellow paper is one component of
        sign size (the build 5036 core leaves this image UNKNOWN for it), and
        its writing is the item's own detail that the target does not have."""
        value, _ = self.negative(yellow_offer(visible.pixels(missing_merchant=True), 0))
        self.assertEqual(0, value.certificate.unmatched_boards)

    def test_TEST152_a_flat_yellow_shape_may_hide_the_target(self):
        """Premise change (review of the diff, P1-1; this was the case above
        without writing): a flat yellow shape over a cell is as a yellow block
        over the target. Filled with the target's own value, it reaches the
        candidate bound, so the proof stays open."""
        for slot in (0, 2):
            with self.subTest(slot=slot):
                self.not_negative(yellow_offer(visible.pixels(missing_merchant=True), slot, writing=False),
                                  label='a flat yellow shape')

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

    # R2: item names are not shown; no name line is searched.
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

    def test_TEST152_white_in_the_name_band_is_not_a_name(self):
        """Premise change (was ..._a_name_line_in_the_band_still_needs_the_items_own_line):
        the fixture's white in the band and over slot 1's icon (drawn where a
        shown name would stand) is the items' own; no name box is kept."""
        out = visible.pixels(missing_merchant=True, missing_name=1)
        self.assertTrue(icon_white(out, 1))
        value, _ = self.negative(out)
        for k in range(3):
            self.assertEqual([0] * 4, list(value.certificate.name_boxes[k]))

    def test_TEST152_white_over_an_icon_beside_the_pause_button_is_the_items_own(self):
        """Premise change (was ..._a_band_under_an_overlay_is_not_evidence_of_no_name):
        the row beside the pause button (always on screen; its box is in the
        overlay table). No name band is read, so the same white over slot 1's
        icon is that item's own there too."""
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
                if streak:
                    cx = left + 36
                    for x in range(cx - 7, cx + 7):
                        _put(out, x, sy + 33, WHITE)
                self.negative(out, scene)

    def test_TEST152_the_targets_own_glint_keeps_the_target(self):
        """White within the target's icon, a 4x4 glint at its top, at every bob
        height: the target stays the target (no name proof guards it now)."""
        cx = LEFT + 36
        for lift in range(10):
            with self.subTest(lift=lift):
                out = visible.pixels(missing_merchant=True)
                without_names(out)
                visible.put_target(out, cx, SY, lift)
                for x, y in ((cx - 2, SY + 28), (cx + 1, SY + 28), (cx - 2, SY + 31), (cx + 1, SY + 31)):
                    _put(out, x, y, WHITE)
                value = self.not_negative(out)
                self.assertIn(value.outcome, (1, 2))

    def test_TEST152_white_or_yellow_over_the_target_is_not_absence(self):
        """Review of the diff (P1-1): at every bob height, in both rows (the
        second beside the pause button), a white or yellow block or white
        text with its dark outline over part of the target keeps the proof
        open. Before the fill rule the 8x6, 6x4 (top), 16x10 and yellow
        blocks certified absence at every lift, and the text at lifts 8-9."""
        for left, sy in ((LEFT, SY), (362, 22)):
            scene = two.shop_scene(left, sy)
            cx = left + 36
            for lift in range(10):
                top = sy + 35 - lift
                for label, dx, dy, width, height, colour in COVERS:
                    with self.subTest(row=(left, sy), lift=lift, cover=label):
                        out = visible.names_over_target(left, sy, lift, names=False)
                        cover_block(out, cx + dx, top + dy, width, height, colour)
                        self.not_negative(out, scene, label)
                with self.subTest(row=(left, sy), lift=lift, cover='white text with its outline'):
                    self.not_negative(visible.names_over_target(left, sy, lift, own_name=False), scene)

    def test_TEST152_both_verifiers_reject_a_name_box(self):
        """No name line is searched, so a policy-24 certificate holds no name
        box. A box the TEST147 proof would have kept (slot 1's own line, in
        view and centred on the item) is refused by the Ring's certificate
        check and by the controller's witness."""
        base, scene = self.negative()
        value = visible.Result.from_buffer_copy(bytes(base))
        cx = LEFT + 36
        value.certificate.name_boxes[1][:] = (cx - 30, SY + 7, 61, 15)
        self.rejected(value, scene)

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
