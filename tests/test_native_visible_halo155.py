"""TEST155 fix 1: policy 24 does not ask the cells beside and below the goods row to read as floor.

The user approved on 2026-12-17 (TEST154 laps 1, 2 and 6, FR-155-HALO-READING):
the cells under the three offers and the two cells at the ends of the row are
dark or covered in the received images (8e515475 350: the cell under the torch
reads unknown; 9c97445d 248: the right end cell reads unknown; 22ca7858 122:
the end cells read DIRT while the camera settles).  What the policy proves
stands on the pixels: the anchor (sign or merchant), the three items, the
three prices, the two searched cells beyond the row and the target bound.  The
scene check keeps the exact three ITEM cells and the protected halo; a cell's
reading there is not evidence about the offers.  FR-148-THREE-PRICED-OFFERS
already relaxed the image side the same way; this is the map side (the Ring
and the controller's witness).  The received images are measured with
tools/goods_corpus.py.
"""
import ctypes as C
from pathlib import Path
import tempfile
import unittest

from tests import test_native_ring_bank094 as bank
from tests import test_native_two_sign_goods123 as two
from tests import test_native_visible_evidence147 as v147
from tests.test_native_ring094 import Result
from tests.test_native_shop_coverage102 import set_tile

CORE = v147.CORE
LEFT, SY = v147.LEFT, v147.SY
UNKNOWN, FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = range(7)


class VisibleHalo155Tests(unittest.TestCase):
    """The TEST147 set-up and checks: the Ring library and the controller's witness."""
    assess = v147.VisibleEvidence147Tests.assess
    negative = v147.VisibleEvidence147Tests.negative
    not_negative = v147.VisibleEvidence147Tests.not_negative

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='visible155-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.lib = bank.NativeRingBank094Tests.build_library(CORE / 'NG2Ring.c', Path(cls.tmp.name) / 'ring.so')
        cls.lib.ng2_ring_negative_certificate.argtypes = [C.POINTER(Result)]
        cls.lib.ng2_ring_negative_certificate.restype = C.c_int
        cls.consumer = v147.consumer_library(Path(cls.tmp.name))

    @staticmethod
    def cells():
        return round((LEFT - 448) / 36), round((SY + 48 - 207) / 36)

    def test_cells_under_the_offers_need_not_read_as_floor(self):
        ax, ay = self.cells()
        for kind in (UNKNOWN, DIRT, STONE):
            for x in range(ax, ax + 3):
                with self.subTest(cell=x - ax, reading=kind):
                    scene = two.shop_scene(LEFT, SY)
                    set_tile(scene, x, ay + 1, kind)
                    self.negative(scene=scene)
        scene = two.shop_scene(LEFT, SY)
        for x in range(ax, ax + 3):
            set_tile(scene, x, ay + 1, UNKNOWN)
        with self.subTest(cells='all three unknown'):
            self.negative(scene=scene)

    def test_end_cells_of_the_row_need_not_read_as_floor(self):
        ax, ay = self.cells()
        for side in (ax - 1, ax + 3):
            for kind in (UNKNOWN, DIRT):
                with self.subTest(side=side - ax, reading=kind):
                    scene = two.shop_scene(LEFT, SY)
                    set_tile(scene, side, ay, kind)
                    self.negative(scene=scene)
        scene = two.shop_scene(LEFT, SY)
        set_tile(scene, ax - 1, ay, DIRT)
        set_tile(scene, ax + 3, ay, DIRT)
        with self.subTest(sides='both DIRT, as 22ca7858 122'):
            self.negative(scene=scene)

    def test_the_scene_still_holds_exactly_the_three_offers(self):
        ax, ay = self.cells()
        value, _ = self.negative()
        for name in ('item_below', 'item_beside', 'halo', 'no_item', 'goods', 'no_gold'):
            scene = two.shop_scene(LEFT, SY)
            if name == 'item_below': set_tile(scene, ax + 1, ay + 1, ITEM)
            elif name == 'item_beside': set_tile(scene, ax + 3, ay, ITEM)
            elif name == 'halo': scene.protected_cells[(ay + 1 + 5) * 23 + ax + 1 + 11] = 0
            elif name == 'no_item': set_tile(scene, ax + 1, ay, UNKNOWN)
            elif name == 'goods': scene.goods = 1
            else:
                for i in range(len(scene.tiles)):
                    if scene.tiles[i] == GOLD:
                        scene.tiles[i] = STONE
            with self.subTest(scene=name):
                self.not_negative(v147.pixels(missing_merchant=True), scene)
            # Review P1-3: the controller's own witness refuses the same scene
            # for a certificate the Ring issued on the unchanged scene.
            with self.subTest(scene=name, verifier='controller'):
                self.assertEqual(0, self.consumer.goods147_consumer(C.byref(scene), C.byref(value)))


if __name__ == '__main__':
    unittest.main()
