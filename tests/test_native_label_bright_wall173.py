"""TEST173: the label of the floor is read also in front of a bright wall.

Received run TEST172 `a7170a48` (the 33rd run of the first campaign): walking
to the shop, a lit stone wall came to stand behind the label at the bottom
right (zone 1, floor 1).  On captures 111 and 228 every pixel of the label was
there (225 of 226, 19 of 19, 19 of 19), but the bright grey pixels of the wall
between the letters counted against it (capture 111: 0.412, 0.247 and 0.253 of
0.65, 0.78 and 0.78; capture 228: only the 1 of the floor, 0.463), the picture
was no floor and the run ended with SCREEN.

The label is drawn translucent white over the game, so it is brighter than
whatever is behind it (capture 111, the 1 of the zone: 163 to 243, brightest
grey pixel beside it 159).  When the first reading is not enough, only pixels
brighter than the brightest grey pixel outside the label's shape are compared,
with the same shape and the same limit.  Another digit drawn in one brightness
has pixels outside the shape as bright as itself, so nothing is left to
compare.

Of the 3,047 received pictures the rule changes the two pictures of this run.
Procedural pictures through the public C entry and the Pillow reference, not
device pictures; the levels follow capture 111 (wall up to 159, label 163 up).
"""
import ctypes as C
import unittest
from unittest.mock import patch

from PIL import Image

from tools.reference import gold_scan
from tests import test_native_perception as perception
from tests.test_footer_state import tinted
from tests.test_gold_scan import floor
from tests.test_native_irregular_producer110 import Irregular
from tests.test_native_pause_bars148 import TOP, bars

BARS = ((436, 442), (452, 458))
LABELS = ('footer', 'zone_one', 'floor_one')
FOOTER = (752, 396, 856, 414)
FLOOR_DIGIT = (842, 399, 855, 414)
WALL, TEXT = 159, 163


def grey(value):
    return (value, value, value)


def picture(wall=WALL, text=TEXT, box=FOOTER, labels=LABELS):
    """A playing floor with a grey wall behind the box and the label over it."""
    image = Image.new('RGB', (896, 414))
    image.paste(grey(wall), box)
    for name in labels:
        perception.paint_template(image, name, grey(text))
    return bars(image, grey(180), rows=TOP, which=BARS)


def shape(name):
    """The pixels of a label, left to right and down."""
    box, _, _, mask = gold_scan._TEMPLATES[name]
    return [(box[0] + x, box[1] + y) for y in range(mask.height) for x in range(mask.width) if mask.getpixel((x, y))]


class NativeLabelBrightWall173Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        perception.NativePerceptionTests.setUpClass()
        cls.t = perception.NativePerceptionTests(methodName='test_synthetic_hud_thresholds_and_symmetry')

    @classmethod
    def tearDownClass(cls):
        perception.NativePerceptionTests.tearDownClass()

    def state(self, image):
        return self.t.assert_reference(image).state

    def first_reading(self, image, name):
        """The share of the label's shape by the first reading: every grey pixel of 90 or more."""
        box, _, _, mask = gold_scan._TEMPLATES[name]
        light, seen = image.convert('L'), set()
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                colour = image.getpixel((x, y))
                if light.getpixel((x, y)) >= 90 and 2 * min(colour) >= max(colour):
                    seen.add((x, y))
        want = set(shape(name))
        return len(seen & want) / len(seen | want)

    def test_the_label_over_a_bright_wall_is_the_floor(self):
        image = picture()
        for name, limit in (('footer', .65), ('zone_one', .78), ('floor_one', .78)):
            self.assertLess(self.first_reading(image, name), limit, name)
        self.assertEqual(2, self.state(image))

    def test_the_grey_back_of_the_first_look_is_read(self):
        """The picture of TEST030 (tests/test_footer_state.py) that the first look alone refuses."""
        image = tinted(floor(), grey(160), background=True)
        with patch.object(gold_scan, '_matches_over_wall', return_value=False):
            self.assertEqual('unknown', gold_scan.analyze_image(image)['state'])
        self.assertEqual(2, self.state(image))

    def test_only_the_last_digit_over_the_wall(self):
        """Capture 228: the wall stood behind the 1 of the floor alone (footer 0.714, zone 0.950, floor 0.463)."""
        image = picture(box=(842, 399, 855, 407))
        self.assertGreaterEqual(self.first_reading(image, 'footer'), .65)
        self.assertGreaterEqual(self.first_reading(image, 'zone_one'), .78)
        self.assertLess(self.first_reading(image, 'floor_one'), .78)
        self.assertEqual(2, self.state(image))

    def test_the_irregular_reading_sees_the_same_label(self):
        """One reading of the label for both readers of a picture."""
        for name, image in (('wall', picture()), ('dark', picture(wall=0))):
            with self.subTest(case=name):
                raw = image.convert('RGBA').tobytes()
                out, read = Irregular(), self.t.native.ng2_analyze_irregular_rgba
                read.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.c_uint32, C.POINTER(Irregular)]
                self.assertEqual(0, read(raw, len(raw), 896 * 4, 0, C.byref(out)))
                self.assertEqual(15, out.hud_mask)

    def test_a_label_not_brighter_than_the_wall_stays_unread(self):
        for wall, text in ((WALL, WALL), (200, 180), (255, 255), (163, 163)):
            with self.subTest(wall=wall, text=text):
                self.assertEqual(0, self.state(picture(wall, text)))

    def test_one_step_brighter_is_enough(self):
        self.assertEqual(2, self.state(picture(159, 160)))
        self.assertEqual(0, self.state(picture(160, 160)))

    def test_the_wall_alone_is_no_label(self):
        for wall in (90, WALL, 255):
            with self.subTest(wall=wall):
                self.assertEqual(0, self.state(picture(wall, labels=())))

    def test_a_missing_part_stays_unread(self):
        for labels in (('footer',), ('zone_one', 'floor_one')):
            with self.subTest(labels=labels):
                image = picture(labels=labels)
                if labels == ('footer',):       # the two digits are rubbed out
                    image.paste(grey(WALL), (791, 399, 804, 414))
                    image.paste(grey(WALL), FLOOR_DIGIT)
                self.assertEqual(0, self.state(image))

    def test_another_digit_stays_unread(self):
        """A digit with pixels beside the 1 (as 2, 3, 4 and 7 have) over the wall and over the dark."""
        for wall in (0, WALL):
            for box in ((791, 399, 804, 414), FLOOR_DIGIT):
                for name, rows in (('2', ((3, 5), (11, 13))), ('7', ((2, 5),))):
                    with self.subTest(wall=wall, box=box, digit=name):
                        image = picture(wall)
                        for top, end in rows:
                            image.paste(grey(TEXT), (box[0] + 1, box[1] + top, box[2] - 1, box[1] + end))
                        self.assertEqual(0, self.state(image))

    def test_the_limit_of_the_shape_is_the_same(self):
        """The 1 has 19 pixels and 0.78 of them are 15: four may be lost in the wall, five may not."""
        self.assertEqual(19, len(shape('floor_one')))
        for lost, state in ((4, 2), (5, 0)):
            with self.subTest(lost=lost):
                image = picture()
                for x, y in shape('floor_one')[:lost]:
                    image.putpixel((x, y), grey(WALL))
                self.assertEqual(state, self.state(image))

    def test_one_pixel_as_bright_as_the_label_beside_it(self):
        """What is as bright as the label belongs to the picture: the limit is the brightest pixel beside it."""
        image = picture()
        x, y = next((x, y) for y in range(399, 414) for x in range(842, 855) if (x, y) not in shape('floor_one'))
        image.putpixel((x, y), grey(TEXT))
        self.assertEqual(0, self.state(image))
        coloured = (255, 200, 60)                   # brighter than the label, but not part of a white one
        self.assertGreater(Image.new('RGB', (1, 1), coloured).convert('L').getpixel((0, 0)), TEXT)
        image.putpixel((x, y), coloured)
        self.assertEqual(2, self.state(image))

    def test_the_first_reading_still_decides_alone(self):
        """A dark back with a few bright pixels beside the label stays read (the first reading allows them)."""
        image = picture(0, 200)
        free = [(x, y) for y in range(399, 414) for x in range(842, 855) if (x, y) not in shape('floor_one')]
        for x, y in free[:5]:
            image.putpixel((x, y), grey(255))
        self.assertEqual(2, self.state(image))      # 19 of 24 is 0.79
        image.putpixel(free[5], grey(255))
        self.assertEqual(0, self.state(image))      # 19 of 25 is 0.76

    def test_other_screens_stay_other_screens(self):
        """The label over a wall changes nothing on the pause menu, the death prompt or without the button."""
        menu = picture()
        perception.paint_template(menu, 'continue')
        self.assertEqual(1, self.state(menu))
        death = picture()
        perception.paint_template(death, 'death')
        self.assertEqual(0, self.state(death))
        hidden = picture()
        hidden.paste((0, 0, 0), (420, 0, 476, 50))
        self.assertEqual(0, self.state(hidden))
        covered = picture()
        covered.paste(grey(132), (165, 8, 730, 72))
        self.assertEqual(0, self.state(bars(covered, grey(167), rows=TOP, which=BARS)))


if __name__ == '__main__':
    unittest.main()
