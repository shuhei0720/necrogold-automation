"""TEST148: the translucent pause icon over a shop sign at the top edge.

Received TEST147 run 5e085d32 (3rd loop, capture 159): the goods row stood at
the top edge, its SHOP sign and the item names under the translucent pause
icon. The icon bars over the yellow sign are not neutral grey, so the icon
proof failed, the image was not read as the floor and the hold stopped with
SCREEN. Of all received images (745 saved), the bottom HUD without the icon
occurs only in 4, all of them this overlap; the pause menu hides the bottom
HUD (77 images). The icon is a translucent white overlay: on most of its rows
each bar is bright and brighter than the gap between the bars, whatever lies
behind. A dimmed or missing icon (a screen transition) stays unread.

Procedural images through the public C entry and the Pillow reference, not
device images.
"""
import unittest

from PIL import Image

from tools.reference import gold_scan
from tests import test_native_perception as perception

LEFT, RIGHT, TOP = (435, 443), (451, 459), (12, 36)


def blend(color, alpha=.35):
    return tuple(int(round((1 - alpha) * c + alpha * 255)) for c in color)


def floor_without_icon(background=(210, 190, 15)):
    """The bottom HUD of a playing floor; the icon box painted as a sign."""
    image = Image.new('RGB', (896, 414))
    for name in ('footer', 'zone_one', 'floor_one'):
        perception.paint_template(image, name, (180, 180, 180))
    image.paste(background, (420, 0, 476, 50))
    return image


def bars(image, color, rows=TOP, which=(LEFT, RIGHT)):
    for x0, x1 in which:
        image.paste(color, (x0, rows[0], x1, rows[1]))
    return image


class NativePauseBars148Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        perception.NativePerceptionTests.setUpClass()
        cls.t = perception.NativePerceptionTests(methodName='test_synthetic_hud_thresholds_and_symmetry')

    @classmethod
    def tearDownClass(cls):
        perception.NativePerceptionTests.tearDownClass()

    def state(self, image):
        return self.t.assert_reference(image).state

    def test_translucent_bars_over_a_yellow_sign_read_as_the_floor(self):
        for background in ((210, 190, 15), (200, 160, 11), (139, 69, 0)):
            with self.subTest(background=background):
                image = bars(floor_without_icon(background), blend(background))
                neutral = getattr(gold_scan, '_matches_pause_icon_neutral', gold_scan._matches_pause_icon)
                self.assertFalse(neutral(image, image.convert('L')),
                                 'the old neutral proof alone refuses these bars')
                self.assertEqual(2, self.state(image))

    def test_missing_dimmed_uniform_or_single_bars_stay_unread(self):
        cases = {
            'missing': floor_without_icon(),
            'dimmed': bars(floor_without_icon((0, 0, 0)), (50, 50, 50)),
            'uniform': floor_without_icon((220, 220, 220)),
            'one_bar': bars(floor_without_icon(), blend((210, 190, 15)), which=(LEFT,)),
            'short': bars(floor_without_icon(), blend((210, 190, 15)), rows=(12, 26)),
        }
        for name, image in cases.items():
            with self.subTest(case=name):
                self.assertEqual(0, self.state(image))

    def test_the_bottom_hud_is_still_required(self):
        image = bars(floor_without_icon(), blend((210, 190, 15)))
        image.paste((0, 0, 0), (0, 380, 896, 414))
        self.assertNotEqual(2, self.state(image))


if __name__ == '__main__':
    unittest.main()
