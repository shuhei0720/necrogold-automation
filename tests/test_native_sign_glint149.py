"""TEST149 rule 3: the SHOP sign under interpolation, and an item's glint.

TEST148 lap 2 (918eaf95, captures 128-130): three offers and both signs were
in view, but the visible-evidence negative proof (policy 24) did not hold:

* The SHOP letters lay between two of the four reference phases. Each stroke
  had a half-dark edge (up to 3/4 of the face) and spread one pixel to one
  side, so the relative glyph match read IoU .892 (needs .94). A reference
  pixel that is dark or half-dark is now ink; beside the reference, on one
  side for the whole word, a dark pixel whose next pixel further out is not
  dark (a one-pixel spread that never closes the gap to the next stroke) and
  any half-dark pixel no longer count against the match.
* A five-pixel white glint of the middle item lay over its icon top, where a
  name covering the icon would be, so the proof asked for that item's own
  name line. White within one 4x4 box is the item's glint, not a name.

Procedural pixels (the TEST147 fixtures); the received images are checked with
tools/goods_corpus.py.
"""
import unittest

from tests import test_native_visible_evidence147 as visible
from tests.test_native_ring_bank094 import auth_data
from tests.test_native_shop_coverage102 import _put

LEFT, SY = visible.LEFT, visible.SY
WIDTH = visible.WIDTH
FACE, HALF, DARK = (220, 210, 10), (132, 126, 6), (0, 0, 0)


def glyph_rows():
    glyph = auth_data()['shop_glyphs'][0]
    return [[(int(row, 16) >> x) & 1 for x in range(glyph['width'])] for row in glyph['rows_hex']]


def redraw_sign(out, spread):
    """The left sign's SHOP letters (drawn at LEFT-12, SY-3) as interpolation
    leaves them: ``spread`` 1 gives each stroke a half-dark first pixel and
    one dark pixel past its end (never into the next stroke's gap); 2 makes
    every stroke one dark pixel wider on both sides."""
    ink = glyph_rows()
    x0, y0 = LEFT - 12, SY - 3
    for dy, row in enumerate(ink):
        width = len(row)
        for dx in range(-1, width + 1):
            _put(out, x0 + dx, y0 + dy, FACE)
        dx = 0
        while dx < width:
            if not row[dx]:
                dx += 1
                continue
            end = dx
            while end + 1 < width and row[end + 1]:
                end += 1
            for x in range(dx, end + 1):
                _put(out, x0 + x, y0 + dy, DARK)
            if spread == 1:
                _put(out, x0 + dx, y0 + dy, HALF)
                beyond = end + 2 < width and row[end + 2]
                if not (end + 1 < width and row[end + 1]) and not beyond:
                    _put(out, x0 + end + 1, y0 + dy, DARK)
            else:
                _put(out, x0 + dx - 1, y0 + dy, DARK)
                _put(out, x0 + end + 1, y0 + dy, DARK)
            dx = end + 1


def without_names(out):
    """The game option that hides item names: every name pixel (rows above the
    prices, which are white too) is floor again."""
    dx, dy = LEFT - 360, SY - 120
    for at in range(0, len(out), 4):
        if tuple(out[at:at + 3]) == (245, 245, 245):
            x, y = (at // 4) % WIDTH - dx, (at // 4) // WIDTH - dy
            if y >= 120 + 60:
                continue
            phase = (x // 6 + y // 6) % 3
            out[at:at + 3] = bytes((25 + 4 * phase, 17 + 2 * phase, 15 + 2 * phase))


class SignGlint149Tests(visible.VisibleEvidence147Tests):
    def test_TEST149_an_interpolated_shop_sign_still_anchors_the_proof(self):
        out = visible.pixels(missing_merchant=True)
        redraw_sign(out, 1)
        value, _ = self.negative(out)
        self.assertGreaterEqual(value.certificate.sign_iou[0], .94)

    def test_TEST149_a_sign_thickened_on_both_sides_does_not_anchor(self):
        out = visible.pixels(missing_merchant=True)
        redraw_sign(out, 2)
        self.not_negative(out, label='every stroke two pixels wider')

    def test_TEST149_a_glint_over_an_icon_is_not_a_name(self):
        """With names hidden, the middle item's own sprite shows three white
        pixels (a 3x1 glint) at the top of its icon area, as lap 2's 3x3."""
        out = visible.pixels(missing_merchant=True)
        without_names(out)
        cx = LEFT + 36
        white = [(x, y) for y in range(SY + 24, SY + 36) for x in range(cx - 18, cx + 18)
                 if min(out[4 * (y * WIDTH + x):4 * (y * WIDTH + x) + 3]) >= 200]
        self.assertTrue(white)
        self.assertLess(max(x for x, _ in white) - min(x for x, _ in white), 4)
        self.negative(out)
        x0, y0 = min(x for x, _ in white), max(y for _, y in white)
        for x, y in ((x0 + 1, y0 - 2), (x0, y0 - 1), (x0 + 1, y0 - 1)):
            _put(out, x, y, (245, 245, 245))  # Five more: lap 2's glint, still within 4x4.
        self.negative(out)

    def test_TEST149_a_streak_wider_than_a_glint_still_needs_the_name_line(self):
        out = visible.pixels(missing_merchant=True)
        without_names(out)
        cx = LEFT + 36
        for x in range(cx - 2, cx + 4):
            _put(out, x, SY + 31, (245, 245, 245))
        self.not_negative(out, label='six pixels in a row may be part of a name')


# Only the TEST149 cases run here; the TEST147 cases run in their own module.
for _name in [n for n in dir(visible.VisibleEvidence147Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(SignGlint149Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
