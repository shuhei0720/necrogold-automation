"""TEST147: a goods row beside a fixed overlay is judged by its evidence pixels.

TEST146 run 4a082f99 (captures 239-266) stopped late: the dagger 63, the
regeneration ring 150 and the scroll 3 were all on screen, but the row's
outer box (left-18..left+90) touched the beat heart's box, so the image
judgement read the goods as partial and the ring kernel found no row. The
general rule: each item area, and the ink of each price grown by 4 px,
must be clear of where the overlays are drawn; the beat heart is drawn inside
{429,329,477,414} and {418,338,429,414} (its red grown by 3 px for the
outline, over every received image) and the beat markers move across {0,352,896,414} (y 354-386).
The older proofs and the controller's re-check of them keep the cell boxes;
the drawn table and the marker band serve the goods row and the
visible-evidence proof (policy 24), which have no row bound of their own. The images here are synthetic, laid out like capture 239.
"""
import ctypes as C
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from necroprobe import target_assessment as target  # noqa: E402
from test_native_perception import NativeScene, synthetic_floor  # noqa: E402

CORE = ROOT / 'patches/loopctrl/ngg2'
KERNEL = ROOT / 'tools/ring_native'
HEART = ((429, 329, 477, 414), (418, 338, 429, 414))
BAND = (0, 352, 896, 414)


class Observation(C.Structure):
    _fields_ = [('white', (C.c_uint64 * 14) * 414), ('rows', (C.c_int * 2) * 4), ('count', C.c_int)]


def shop(price_x=(0, 0, 0), heart=True, left=338, top=250):
    """A sign whose image-judgement peak is (left, top+6) and whose kernel row is (left+4, top+10).

    Each item (30 bright pixels) and each price (a 4x5 white digit at the
    slot's centre, rows 333-337) lies inside the windows of both judgements.
    """
    image = synthetic_floor()
    image.paste((200, 190, 10), (left - 6, top, left + 15, top + 21))
    for slot in range(3):
        cx = left + 36 * slot
        image.paste((56, 56, 56), (cx - 3, top + 50, cx + 12, top + 52))
        x = cx + price_x[slot]
        image.paste((200, 200, 200), (x, top + 83, x + 4, top + 88))
    if heart:
        image.paste((220, 40, 20), (424, 338, 471, 399))
    return image


class GoodsRowEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='goods-row-evidence-')
        cls.addClassCleanup(cls.tmp.cleanup)
        perception = Path(cls.tmp.name) / 'perception.so'
        subprocess.run(['cc', '-std=c99', '-O2', '-fno-fast-math', '-ffp-contract=off', '-Wall', '-Wextra',
                        '-Werror', '-pedantic', '-fPIC', '-shared', str(CORE / 'NG2Perception.c'), '-lm',
                        '-o', str(perception)], check=True)
        cls.perception = C.CDLL(str(perception))
        cls.perception.ng2_analyze_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.POINTER(NativeScene)]
        kernel = Path(cls.tmp.name) / 'observe.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-frounding-math', '-Wall',
                        '-Wextra', '-Werror', '-fPIC', '-shared', str(KERNEL / 'observe.c'), '-o', str(kernel)],
                       check=True)
        cls.kernel = C.CDLL(str(kernel))
        cls.kernel.ring_observe.argtypes = [C.c_char_p, C.POINTER(Observation)]

    def goods(self, image):
        raw = image.convert('RGBA').tobytes()
        scene = NativeScene()
        self.assertEqual(self.perception.ng2_analyze_rgba(raw, len(raw), 896 * 4, C.byref(scene)), 0)
        self.assertEqual(scene.state, 2)
        return scene.goods

    def rows(self, image):
        raw = image.convert('RGBA').tobytes()
        out = Observation()
        self.assertEqual(self.kernel.ring_observe(raw, C.byref(out)), 0)
        native = [tuple(out.rows[i]) for i in range(out.count)]
        _white, python = target._observations(raw, lambda: False)
        self.assertEqual(native, [tuple(row) for row in python])
        return native

    def test_a_row_whose_evidence_is_clear_of_the_heart_is_visible(self):
        # Capture 239: the scroll's price "3" ends 5 px left of the drawn heart.
        image = shop()
        self.assertEqual(self.goods(image), 2)
        self.assertIn((342, 260), self.rows(image))

    def test_the_same_row_without_the_heart_is_visible_too(self):
        image = shop(heart=False)
        self.assertEqual(self.goods(image), 2)
        self.assertIn((342, 260), self.rows(image))

    def test_price_ink_within_four_pixels_of_the_heart_is_not_seen(self):
        # The last digit may continue under the heart (digits can stand 4 px apart): the price
        # is not proven whole.
        for shift in (1, 2, 3):
            with self.subTest(shift=shift):
                image = shop(price_x=(0, 0, shift))
                self.assertEqual(self.goods(image), 1)
                self.assertNotIn((342, 260), self.rows(image))

    def test_an_item_area_reaching_an_overlay_is_not_seen(self):
        # The bottom-right buttons ({717,315,896,414}) cover the third item area's lower right
        # corner; the prices stay clear.
        image = shop(left=632, heart=False)
        self.assertEqual(self.goods(image), 1)
        self.assertNotIn((636, 260), self.rows(image))

    def test_an_item_area_on_the_beat_marker_band_is_not_seen(self):
        # The beat markers move across the screen at y 354-386 (every received capture); the
        # drawn table holds the band {0,352,896,414}. Away from the heart and the buttons.
        image = shop(left=150, top=285, heart=False)
        self.assertEqual(self.goods(image), 1)
        self.assertNotIn((154, 295), self.rows(image))
        image = shop(left=150, top=250, heart=False)
        self.assertEqual(self.goods(image), 2)
        self.assertIn((154, 260), self.rows(image))

    def test_the_older_proofs_and_the_controller_keep_the_cell_boxes(self):
        # Step 3a first moved every evidence box onto the drawn table; six proof tests that
        # keep a strip crossing the heart's cell box unproven then flipped, and the new proof
        # (policy 24) does not need it. So the older proofs and the controller's re-check of
        # them keep ng2_overlay_hit; the drawn table serves the goods row and policy 24.
        harness = Path(self.tmp.name) / 'boxes.c'
        harness.write_text('#include "%s"\n'
                           'int ring_box(int x,int y,int w,int h){int32_t b[4]={x,y,w,h};return box_valid(b);}\n'
                           % (CORE / 'NG2Ring.c'))
        library = Path(self.tmp.name) / 'boxes.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-frounding-math', '-fPIC',
                        '-shared', '-I' + str(CORE), str(harness),
                        *[str(KERNEL / name) for name in ('observe.c', 'icon.c', 'word.c')], '-lm',
                        '-o', str(library)], check=True)
        ring_box = C.CDLL(str(library)).ring_box
        controller = Path(self.tmp.name) / 'cycle.c'
        controller.write_text('#include "%s"\n'
                              'int controller_box(int x,int y,int w,int h){int32_t b[4]={x,y,w,h};return cycle_box(b);}\n'
                              % (CORE / 'NG2Controller.c'))
        objects = []
        for path in (controller, CORE / 'NG2Beat.c', CORE / 'NG2Navigation.c', CORE / 'NG2Perception.c'):
            target_object = Path(self.tmp.name) / (path.stem + '.o')
            subprocess.run(['cc', '-std=c11', '-O0', '-fPIC', '-I' + str(CORE), '-c', str(path), '-o',
                            str(target_object)], check=True)
            objects.append(str(target_object))
        subprocess.run(['cc', '-shared', *objects, '-lm', '-o', str(Path(self.tmp.name) / 'cycle.so')], check=True)
        controller_box = C.CDLL(str(Path(self.tmp.name) / 'cycle.so')).controller_box
        for box, valid in (((406, 322, 10, 5), 0),   # inside the heart's cell box
                           ((430, 330, 4, 4), 0),    # where the heart is drawn
                           ((100, 350, 10, 5), 1),   # the beat marker band
                           ((100, 380, 10, 5), 0),   # the bottom bar
                           ((200, 140, 20, 20), 1)):
            with self.subTest(box=box):
                self.assertEqual(ring_box(*box), valid)
                self.assertEqual(controller_box(*box), valid)

    def test_the_kernel_copy_agrees_with_the_shared_definition(self):
        # The kernel is also the shipped i386 helper and keeps its own copy.
        harness = Path(self.tmp.name) / 'agree.c'
        harness.write_text('#include "%s"\n#include "%s"\n'
                           'int agree(const unsigned char *rgba,int left,int sy){\n'
                           ' return 2*row_seen(rgba,left,sy)+ng2_goods_row_seen(rgba,896*4,left,sy);}\n'
                           % (KERNEL / 'observe.c', CORE / 'NG2ShopPriceGeometry.h'))
        library = Path(self.tmp.name) / 'agree.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-fPIC',
                        '-shared', str(harness), '-o', str(library)], check=True)
        agree = C.CDLL(str(library)).agree
        agree.argtypes = [C.c_char_p, C.c_int, C.c_int]
        rng = random.Random(147)
        outcomes = set()
        for case in range(40):
            image = Image.new('RGB', (896, 414), (40, 30, 20))
            for _ in range(60):
                x, y = rng.randrange(300, 896), rng.randrange(200, 414)
                image.paste((200, 200, 200), (x, y, x + rng.randrange(1, 5), y + rng.randrange(1, 7)))
            raw = image.convert('RGBA').tobytes()
            for _ in range(40):
                left, sy = rng.randrange(300, 700), rng.randrange(200, 300)
                value = agree(raw, left, sy)
                self.assertIn(value, (0, 3), (case, left, sy))
                outcomes.add(value)
        self.assertEqual(outcomes, {0, 3})

    def test_the_drawn_overlays_are_the_cell_boxes_with_the_heart_drawn_and_unseen_adds_the_band(self):
        header = (CORE / 'NG2ShopPriceGeometry.h').read_text()
        self.assertTrue('{429,329,477,414},{418,338,429,414}' in header and 'y1>352' in header)
        drawn = []
        for box in target.HUD:
            drawn.extend(HEART if box == (405, 321, 485, 414) else (box,))
        self.assertEqual(target.DRAWN, tuple(drawn))
        self.assertEqual(target.UNSEEN, target.DRAWN + (BAND,))
        # Every received image's heart (red grown by 3 px for its outline) starts at y>=330 only
        # from x>=432, at y>=339 for x 427-428 and at y>=354 further left, inside x 420-475.
        upper, lower = HEART
        self.assertTrue(upper[0] <= 429 and upper[1] <= 330 - 1 and upper[2] > 475 and upper[3] == 414)
        self.assertTrue(lower[0] <= 420 and lower[1] <= 339 - 1 and lower[2] == upper[0])
        # The beat markers' rows in every received capture (354-386), with 2 px.
        self.assertTrue(BAND[1] <= 354 - 2 and BAND[3] == 414)


if __name__ == '__main__':
    unittest.main()
