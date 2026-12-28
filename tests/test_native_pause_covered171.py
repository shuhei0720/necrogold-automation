"""TEST171: a sheet of another program over the pause button is not a floor.

Received runs TEST154 `73fa4ca7` (capture 47 and 106 to 113) and TEST163
`da732dcc` (captures 89 and 91): a notification banner of the phone lay over
the top centre of the screen.  The banner is translucent, so the two bars of
the pause button still showed through it, the picture was read as a playing
floor and the pause was tapped onto the banner (the game did not pause; in
`73fa4ca7` the phone's own overlay opened).

The pause button is the one tap of the loop that lies under such a banner
(landscape 448, 24).  A playing floor is a picture the loop may act on: the
button is seen and nothing lies over it.  What lies over it is told by what
the game never draws there: around the button, on the rows of the tap, a smooth
neutral sheet that is not the dark of the game.  Of the 1,240 pixels left of,
between and right of the bars on rows 20 to 29, the 11 received banner
pictures read as a floor have 659 per mille or more such pixels, every other
received floor picture (2,216) 73 per mille or fewer; half is the limit.

Smooth is within 1 of the left neighbour.  The first form of the rule allowed
4, and the stone of the test worlds (grey with a noise of 4 either way,
ng2_fixture_shop_rgba) then read as a cover: 12 tests of the world suites
stopped before their last pause.  The received banners are blurred sheets
(at 4: 746 against 124 per mille; at 1: 659 against 73).

Procedural pictures through the public C entry and the Pillow reference, not
device pictures.  The values of the sheet and of the bars under it follow the
received banners (sheet 130 to 143, bars about 167).
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

from tools.reference import gold_scan
from tests import test_native_perception as perception
from tests.test_native_pause_bars148 import TOP, bars, floor_without_icon

BARS = ((436, 442), (452, 458))     # the columns of the two bars in the received pictures
BANNER = (165, 8, 730, 72)          # the banner of the received runs
NARROW = (384, 16, 512, 76)         # the short sign-in banner of `73fa4ca7`


def covered(box=BANNER, sheet=132, bar=167, background=(0, 0, 0)):
    """A playing floor with a flat sheet over the top and the bars showing through."""
    image = floor_without_icon(background)
    image.paste((sheet, sheet, sheet) if isinstance(sheet, int) else sheet, box)
    return bars(image, (bar, bar, bar), rows=TOP, which=BARS)


def clear(background=(0, 0, 0), bar=180):
    """A playing floor with nothing over the button."""
    return bars(floor_without_icon(background), (bar, bar, bar), rows=TOP, which=BARS)


class NativePauseCovered171Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        perception.NativePerceptionTests.setUpClass()
        cls.t = perception.NativePerceptionTests(methodName='test_synthetic_hud_thresholds_and_symmetry')

    @classmethod
    def tearDownClass(cls):
        perception.NativePerceptionTests.tearDownClass()

    def state(self, image):
        return self.t.assert_reference(image).state

    def test_a_sheet_over_the_button_is_not_a_floor(self):
        cases = {
            'the banner of the received runs': covered(),
            'the short banner': covered(NARROW),
            'a three line banner': covered((165, 8, 730, 105)),
            'a light sheet': covered(sheet=200, bar=240),
            'a dark sheet': covered(sheet=40, bar=90),
            'over a lit floor': covered(background=(96, 70, 40)),
            'ending right of the tap': covered((165, 8, 456, 72)),
            'starting left of the tap': covered((440, 8, 730, 72)),
        }
        for name, image in cases.items():
            with self.subTest(case=name):
                self.assertEqual(0, self.state(image))

    def test_the_bars_alone_never_made_these_pictures_unread(self):
        """The same bars without the sheet are a floor: only the sheet decides."""
        for sheet, bar in ((132, 167), (200, 240), (40, 90)):
            with self.subTest(bar=bar):
                self.assertEqual(2, self.state(clear(bar=bar)))

    def test_a_clear_button_stays_a_floor(self):
        stone = clear()
        for y in range(0, 50):
            for x in range(370, 530):
                if not any(a <= x < b for a, b in BARS) or not TOP[0] <= y < TOP[1]:
                    value = 70 + 9 * ((3 * x + 5 * y) % 7)
                    stone.putpixel((x, y), (value, value, value))
        left_only = clear()
        left_only.paste((132, 132, 132), (165, 8, 441, 72))
        right_only = clear()
        right_only.paste((132, 132, 132), (459, 8, 730, 72))
        above = clear()
        above.paste((132, 132, 132), (165, 0, 730, 12))
        below = clear()
        below.paste((132, 132, 132), (165, 40, 730, 105))
        cases = {
            'the dark of the game': clear(),
            'a dim flat dark': clear(background=(20, 20, 20)),
            'a wall of dirt': clear(background=(96, 70, 40)),
            'a sign': clear(background=(210, 190, 15), bar=226),
            'a wall of stone': stone,
            'a sheet left of the tap': left_only,
            'a sheet right of the tap': right_only,
            'a sheet above the tap': above,
            'a sheet below the button': below,
        }
        for name, image in cases.items():
            with self.subTest(case=name):
                self.assertEqual(2, self.state(image))

    def test_the_limit_is_half_of_the_strip(self):
        """620 of the 1,240 pixels: one column less is a floor."""
        # Columns 380 to 435 left of the bars (56) and 442 to 447 between them (6): 62 of 124.
        self.assertEqual(0, self.state(covered((380, 8, 448, 72))))
        self.assertEqual(2, self.state(covered((381, 8, 448, 72))))
        # The same at the right end: columns 448 to 451 (447 has the dark on its left) and 458 to 515.
        self.assertEqual(0, self.state(covered((447, 8, 516, 72))))
        self.assertEqual(2, self.state(covered((447, 8, 515, 72))))

    def test_the_limit_to_the_pixel(self):
        """620 pixels are a cover and 619 are not; the strip ends with column 515."""
        # Columns 449 to 451 (448 has the dark on its left) and 458 to 515: 61 columns, 610 pixels.
        base = (448, 8, 516, 72)
        self.assertEqual(2, self.state(covered(base)))
        for width, state in ((10, 0), (9, 2)):
            with self.subTest(width=width):
                image = covered(base)
                image.paste((132, 132, 132), (380, 20, 380 + width, 21))    # one row at the left end
                self.assertEqual(state, self.state(image))
        # A sheet that goes on to the right of column 515 adds nothing; one column more on its left does.
        self.assertEqual(2, self.state(covered((448, 8, 530, 72))))
        self.assertEqual(0, self.state(covered((447, 8, 530, 72))))

    def test_the_columns_of_the_bars_are_not_counted(self):
        """Bars one step brighter than the sheet: the column of a bar next to the sheet is not part of the strip."""
        # Columns 380 to 435 and 442 to 446: 61 columns, with the sheet right up to the left bar.
        self.assertEqual(2, self.state(covered((380, 8, 447, 72), sheet=84, bar=85)))
        self.assertEqual(0, self.state(covered((380, 8, 448, 72), sheet=84, bar=85)))
        # Columns 449 to 451 and 458 to 515: 61 columns, with the sheet right up to the right bar.
        self.assertEqual(2, self.state(covered((448, 8, 516, 72), sheet=84, bar=85)))
        self.assertEqual(0, self.state(covered((447, 8, 516, 72), sheet=84, bar=85)))

    def test_the_rows_of_the_tap_are_twenty_to_twenty_nine(self):
        """Five of the ten rows are half of the strip; rows outside them do not count."""
        self.assertEqual(0, self.state(covered((165, 20, 730, 30))))
        for rows, state in (((20, 25), 0), ((20, 24), 2), ((25, 30), 0), ((26, 30), 2),
                            ((10, 25), 0), ((10, 24), 2), ((25, 40), 0), ((26, 40), 2)):
            with self.subTest(rows=rows):
                self.assertEqual(state, self.state(covered((165, rows[0], 730, rows[1]))))

    def test_what_a_flat_pixel_is(self):
        """Neutral within 24, not darker than 24, within 1 of its left neighbour."""
        self.assertEqual(0, self.state(covered(sheet=(132, 132, 156))))
        self.assertEqual(2, self.state(covered(sheet=(132, 132, 157))))
        self.assertEqual(0, self.state(covered(sheet=24, bar=90)))
        self.assertEqual(2, self.state(covered(sheet=23, bar=90)))
        for step, state in ((1, 0), (2, 2)):
            with self.subTest(step=step):
                image = covered()
                for x in range(165, 730):
                    if x % 2 and not any(a <= x < b for a, b in BARS):
                        image.paste((132 + step,) * 3, (x, 8, x + 1, 72))
                bars(image, (167, 167, 167), rows=TOP, which=BARS)
                self.assertEqual(state, self.state(image))

    def test_a_texture_is_not_a_sheet(self):
        """Grey with a noise of 4 either way, as the stone of the test worlds, behind the button."""
        image = clear()
        for y in range(0, 50):
            for x in range(370, 530):
                if not any(a <= x < b for a, b in BARS) or not TOP[0] <= y < TOP[1]:
                    value = (x * 0x9e3779b9 ^ y * 0x85ebca6b) & 0xffffffff
                    value ^= value >> 16
                    value = value * 0x7feb352d & 0xffffffff
                    value ^= value >> 15
                    image.putpixel((x, y), (76 + value % 9,) * 3)
        self.assertEqual(2, self.state(image))
        # The same picture under the received banner's sheet is a cover.
        image.paste((132, 132, 132), BANNER)
        self.assertEqual(0, self.state(bars(image, (167, 167, 167), rows=TOP, which=BARS)))

    def test_the_pause_menu_under_a_banner_is_still_the_pause_menu(self):
        """Its taps (resume 448,117 and restart 448,270) do not lie under the banner."""
        image = Image.new('RGB', (896, 414))
        perception.paint_template(image, 'continue')
        perception.paint_template(image, 'restart')
        self.assertEqual(1, self.state(image))
        image.paste((132, 132, 132), BANNER)
        self.assertEqual(1, self.state(image))


class CoveredFloorTests(unittest.TestCase):
    """Naming the pictures of a returned run that only a cover left unread."""

    def test_only_a_floor_under_a_cover_is_named(self):
        self.assertTrue(gold_scan.covered_floor(covered()))
        self.assertTrue(gold_scan.covered_floor(covered(NARROW)))
        self.assertFalse(gold_scan.covered_floor(clear()))
        self.assertFalse(gold_scan.covered_floor(Image.new('RGB', (896, 414), (132, 132, 132))))
        without_hud = covered()
        without_hud.paste((0, 0, 0), (0, 380, 896, 414))
        self.assertFalse(gold_scan.covered_floor(without_hud))
        menu = Image.new('RGB', (896, 414))
        perception.paint_template(menu, 'continue')
        menu.paste((132, 132, 132), BANNER)
        self.assertFalse(gold_scan.covered_floor(menu))
        self.assertFalse(gold_scan.covered_floor(Image.new('RGB', (10, 10))))

    def test_the_corpus_tool_lists_them_by_run(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
        import real_corpus as rc
        run = 'c' * 32

        def png(image):
            data = io.BytesIO()
            image.save(data, 'PNG')
            return data.getvalue()

        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(Path(folder) / ('test-126-%s.zip' % run), 'w') as archive:
                for capture, image in ((1, clear()), (2, covered()), (3, covered(NARROW)), (4, clear())):
                    archive.writestr('r/images/capture-%06d.png' % capture, png(image))
                archive.writestr('r/records/record-0001-terminal.json',
                                 json.dumps({'kind': 'terminal', 'payload': {'controller': {'events': []}}}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(0, rc.main(['covers', folder]))
            empty = Path(folder) / 'empty'
            empty.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1, rc.main(['covers', str(empty)]))
        lines = out.getvalue().splitlines()
        self.assertEqual(['%s covered captures 2 3 (last saved capture 4)' % run,
                          'runs 1, images 4, unreadable 0', 'covered images: 2'], lines)


if __name__ == '__main__':
    unittest.main()
