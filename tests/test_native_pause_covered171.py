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
the game never draws there: around the button, on the rows of the tap, a flat
neutral sheet that is not the dark of the game.  Of the 1,240 pixels left of,
between and right of the bars on rows 20 to 29, the 11 received banner
pictures read as a floor have 746 per mille or more such pixels, every other
received floor picture (2,216) 124 per mille or fewer; half is the limit.

Procedural pictures through the public C entry and the Pillow reference, not
device pictures.  The values of the sheet and of the bars under it follow the
received banners (sheet 130 to 143, bars about 167).
"""
import unittest

from PIL import Image

from tests import test_native_perception as perception
from tests.test_native_pause_bars148 import TOP, bars, floor_without_icon

BARS = ((436, 442), (452, 458))     # the columns of the two bars in the received pictures
BANNER = (165, 8, 730, 72)          # the banner of the received runs
NARROW = (384, 16, 512, 76)         # the short sign-in banner of `73fa4ca7`


def covered(box=BANNER, sheet=132, bar=167, background=(0, 0, 0)):
    """A playing floor with a flat sheet over the top and the bars showing through."""
    image = floor_without_icon(background)
    image.paste((sheet, sheet, sheet), box)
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
        # The ten rows of the tap: one row less is a floor.
        self.assertEqual(0, self.state(covered((165, 20, 730, 30))))
        self.assertEqual(2, self.state(covered((165, 20, 730, 24))))

    def test_the_pause_menu_under_a_banner_is_still_the_pause_menu(self):
        """Its taps (resume 448,117 and restart 448,270) do not lie under the banner."""
        image = Image.new('RGB', (896, 414))
        perception.paint_template(image, 'continue')
        perception.paint_template(image, 'restart')
        self.assertEqual(1, self.state(image))
        image.paste((132, 132, 132), BANNER)
        self.assertEqual(1, self.state(image))


if __name__ == '__main__':
    unittest.main()
