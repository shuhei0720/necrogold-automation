"""The plain Python reading of cells and goods (tools/reference/shop_navigation.py) on made-up pictures."""
import random
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from tools.reference import shop_navigation as nav


def terrain():
    rng = random.Random(16016)
    image = Image.new("RGB", (896, 414))
    pixels = image.load()
    for y in range(70, 320):
        for x in range(180, 710):
            r = rng.randrange(12, 35)
            pixels[x, y] = (r, r * 3 // 5, r * 3 // 5)
    return image


def tile(image, point, color):
    x, y = 448 + 36 * point[0], 207 + 36 * point[1]
    image.paste(color, (x - 17, y - 17, x + 18, y + 18))


def shop_image():
    image = terrain()
    draw = ImageDraw.Draw(image)
    # A sign over each outer merchandise slot, three sprites and price labels.
    for x in (268, 340):
        draw.rectangle((x - 14, 114, x + 14, 142), fill=(190, 180, 12))
        draw.text((x - 10, 121), "SHOP", fill=(20, 20, 10))
    for x in (268, 304, 340):
        draw.ellipse((x - 9, 167, x + 9, 188), fill=(70, 150, 210))
        draw.text((x - 9, 201), "100", fill=(245, 245, 245))
    return image


class ShopNavigationTests(unittest.TestCase):
    def test_01_native_grid_dark_floor_gold_and_invalid_geometry(self):
        image = terrain()
        tile(image, (-5, -1), (160, 130, 45))
        tile(image, (-5, 1), (160, 130, 45))
        tile(image, (-5, 0), (65, 44, 22))
        tile(image, (2, 0), (70, 70, 65))
        tile(image, (1, 1), (50, 32, 15))
        with patch.object(Image.Image, "resize", side_effect=AssertionError("resize")), \
             patch.object(Image.Image, "rotate", side_effect=AssertionError("rotate")):
            actual = nav.scan(image)
        self.assertEqual("floor", actual.tiles[(-1, 0)])
        self.assertEqual({(-5, -1), (-5, 1)}, actual.gold)
        self.assertEqual("door", actual.tiles[(-5, 0)])
        self.assertNotEqual("floor", actual.tiles[(2, 0)])
        self.assertNotEqual("floor", actual.tiles[(1, 1)])
        self.assertNotEqual("floor", actual.tiles.get((-10, 0)))
        self.assertEqual({}, nav.scan(Image.new("RGB", (414, 896))).tiles)

    def test_03_partial_goods_never_mean_absent(self):
        image = shop_image()
        actual = nav.scan(image)
        self.assertEqual("visible", actual.goods)
        self.assertTrue(actual.protected)
        partial = image.copy()
        partial.paste((0, 0, 0), (326, 197, 357, 220))
        actual = nav.scan(partial)
        self.assertEqual("partial", actual.goods)
        self.assertTrue(actual.protected)
        hidden_prices = image.copy()
        hidden_prices.paste((0, 0, 0), (250, 197, 360, 225))
        actual = nav.scan(hidden_prices)
        self.assertEqual("partial", actual.goods)
        self.assertTrue(actual.protected)
        self.assertNotEqual("visible", nav.scan(terrain()).goods)

    def test_06_bright_floor_keeps_stone_dirt_and_unknown_blocked(self):
        def patch_cell(image, color, texture=True):
            cell=Image.new('RGB',(25,25))
            cell.putdata([tuple(max(0,min(255,c+(0 if i==624 else -3 if i%2 else 3))) for c in color)
                          if texture else color for i in range(625)])
            image.paste(cell,(400,195))  # player-relative (-1,0)
        for color in ((39,24,22),(40,25,23),(45,30,30),(52,35,29)):
            with self.subTest(floor=color):
                image=terrain();patch_cell(image,color)
                self.assertEqual('floor',nav.scan(image).tiles.get((-1,0)))
        for color in ((50,36,30),(50,25,25),(45,32,29),(53,33,31),(70,70,65),(50,32,15)):
            with self.subTest(blocked=color):
                image=terrain();patch_cell(image,color)
                self.assertNotEqual('floor',nav.scan(image).tiles.get((-1,0)))
        image=terrain();patch_cell(image,(40,25,23),False)
        self.assertNotEqual('floor',nav.scan(image).tiles.get((-1,0)))


if __name__ == "__main__":
    unittest.main()
