"""TEST147 policy 24: absence of the target from visible evidence only.

Procedural pixels from the bank fixture (real item sprites, the SHOP glyph,
the merchant, the names at their game layout); they are not phone accuracy.
The received images (TEST146 4a082f99 239-263 and 964ac68b 123/124, the
user's target screenshot) are measured with tools/goods_corpus.py.
"""
import ctypes as C
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import test_native_ring_bank094 as bank
from tests import test_native_two_sign_goods123 as two
from tests.test_native_perception import NativeScene
from tests.test_native_ring094 import Result
from tests.test_native_ring_bank094 import auth_data, bank_data, complete_shop
from tests.test_native_shop_coverage102 import _put, normal_assess, set_tile
from tests.test_target_assessment087 import FEATURES, HEIGHT, WIDTH

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'patches/loopctrl/ngg2'
LEFT, SY = 301, 117
POLICY, LAYOUT = 24, 7


def pixels(left=LEFT, sy=SY, right_face=False, **kwargs):
    """The bank shop moved to (left, sy); the right SIGN place is dark unless right_face."""
    source = complete_shop(bank_data()['entries'][:3], auth=auth_data(), **kwargs)
    out = bytearray(bytes((0, 0, 0, 255)) * (WIDTH * HEIGHT))
    dx, dy = left - 360, sy - 120
    x0, x1 = max(0, -dx), min(WIDTH, WIDTH - dx)
    for y in range(max(0, -dy), min(HEIGHT, HEIGHT - dy)):
        out[4 * ((y + dy) * WIDTH + x0 + dx):4 * ((y + dy) * WIDTH + x1 + dx)] = \
            source[4 * (y * WIDTH + x0):4 * (y * WIDTH + x1)]
    if not right_face:
        for y in range(sy - 20, sy + 20):
            for x in range(left + 72 - 18, left + 72 + 18):
                _put(out, x, y, (0, 0, 0))
    return out


def put_target(out, cx, sy, lift=0):
    sprite = FEATURES['icons'][0]
    x0, y0 = cx - sprite['width'] // 2, sy + 35 - lift
    for y in range(y0, y0 + sprite['height']):
        for x in range(x0, x0 + sprite['width']):
            _put(out, x, y, (27, 17, 12))
    for x, y, r, g, b in sprite['bright']:
        _put(out, x0 + x, y0 + y, (r, g, b))
    for x, y in sprite['dark']:
        _put(out, x0 + x, y0 + y, (0, 0, 0))


def draw_word(out, cx, y0, rows_hex, width, outline=2):
    """A name as the game draws it: white ink, centred on cx, with a black outline."""
    start, ink = cx - width // 2, set()
    for dy, row in enumerate(rows_hex):
        bits = int(row, 16)
        for dx in range(width):
            if bits >> dx & 1:
                ink.add((start + dx, y0 + dy))
    for x, y in ink:
        for ox in range(-outline, outline + 1):
            for oy in range(-outline, outline + 1):
                if (x + ox, y + oy) not in ink:
                    _put(out, x + ox, y + oy, (0, 0, 0))
    for x, y in ink:
        _put(out, x, y, (245, 245, 245))


def names_over_target(left, sy, lift, own_name=True, pause=False, outline=2, line0=22, names=True):
    """The target in the middle slot, lifted under the left item's long name (design review of
    the diff, 2026-12-13): every name redrawn with its outline on top of the icons. ``names``
    False is the game as the user sets it since TEST148 lap 4 (item names not shown)."""
    entries = bank_data()['entries']
    out = pixels(left=left, sy=sy, missing_merchant=True)
    cx1 = left + 36

    def floor(x, y):
        phase = ((x - left + 360) // 6 + (y - sy + 120) // 6) % 3
        _put(out, x, y, (25 + 4 * phase, 17 + 2 * phase, 15 + 2 * phase))
    for y in range(max(0, sy - 4), sy + 66):
        for x in range(left - 70, left + 150):
            at = 4 * (y * WIDTH + x)
            if (y >= sy + 24 and cx1 - 18 <= x < cx1 + 18) or (y < sy + 36 and min(out[at:at + 3]) > 140):
                floor(x, y)
    put_target(out, cx1, sy, lift)
    if not names:
        own_name = False
    wide = entries[2]['word']
    if names:
        draw_word(out, left, sy + line0, wide['rows_hex'], wide['width'], outline)
    if own_name:
        draw_word(out, cx1, sy + 10, FEATURES['word']['rows_hex'], 84, outline)
    if names:
        draw_word(out, left + 72, sy - 3, wide['rows_hex'], wide['width'], outline)
    if pause:
        for y in range(0, 45):
            for x in range(429, 465):
                _put(out, x, y, (60, 60, 60))
    return out


def consumer_library(directory):
    source = directory / 'consumer147.c'
    source.write_text('#include "' + str(CORE / 'NG2Controller.c') + '"\n'
                      'int goods147_consumer(const NG2Scene*s,const NG2RingResult*r){\n'
                      ' NG2Controller p={0};p.cycle.full_seen=1;p.cycle_anchor=*s;\n'
                      ' return cycle_visible_witness147(&p,r);}\n')
    objects = []
    for path in (source, CORE / 'NG2Beat.c', CORE / 'NG2Navigation.c', CORE / 'NG2Perception.c'):
        target = directory / (path.stem + '.o')
        flags = ['-O0'] if path.stem in ('consumer147', 'NG2Beat') else [
            '-O2', '-fno-fast-math', '-ffp-contract=off', '-frounding-math']
        subprocess.run(['cc', '-std=c11', *flags, '-Wall', '-Wextra', '-Werror', '-pedantic', '-fPIC',
                        '-I' + str(CORE), '-c', str(path), '-o', str(target)], check=True, capture_output=True)
        objects.append(str(target))
    library = directory / 'consumer147.so'
    subprocess.run(['cc', '-shared', *objects, '-lm', '-o', str(library)], check=True, capture_output=True)
    lib = C.CDLL(str(library))
    lib.goods147_consumer.argtypes = [C.POINTER(NativeScene), C.POINTER(Result)]
    lib.goods147_consumer.restype = C.c_int
    return lib


class VisibleEvidence147Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='visible147-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.lib = bank.NativeRingBank094Tests.build_library(CORE / 'NG2Ring.c', Path(cls.tmp.name) / 'ring.so')
        cls.lib.ng2_ring_negative_certificate.argtypes = [C.POINTER(Result)]
        cls.lib.ng2_ring_negative_certificate.restype = C.c_int
        cls.consumer = consumer_library(Path(cls.tmp.name))

    def assess(self, out, scene=None):
        scene = two.shop_scene(LEFT, SY) if scene is None else scene
        status, value = normal_assess(self.lib, bytes(out), scene)
        self.assertEqual(0, status)
        return value, scene

    def negative(self, out=None, scene=None):
        value, scene = self.assess(pixels(missing_merchant=True) if out is None else out, scene)
        w = value.certificate
        self.assertEqual((3, 2, POLICY, LAYOUT, POLICY), (value.outcome, value.coverage, w.policy_version,
                                                          w.layout_version, w.board_mode))
        self.assertEqual(1, self.lib.ng2_ring_negative_certificate(C.byref(value)))
        self.assertEqual(1, self.consumer.goods147_consumer(C.byref(scene), C.byref(value)))
        return value, scene

    def not_negative(self, out, scene=None, label=''):
        value, _scene = self.assess(out, scene)
        self.assertNotEqual(3, value.outcome, label)
        return value

    def rejected(self, value, scene):
        with self.subTest(verifier='ring'):
            self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))
        with self.subTest(verifier='controller'):
            self.assertEqual(0, self.consumer.goods147_consumer(C.byref(scene), C.byref(value)))

    def test_one_shop_face_with_its_glyph_and_names_shown_proves_absence(self):
        value, _ = self.negative()
        w = value.certificate
        self.assertEqual([(LEFT, SY)], [(r.left, r.sy) for r in value.rows[:value.row_count]])
        self.assertIn((w.board_boxes[0][2], w.board_boxes[0][3]), ((29, 29), (30, 29), (29, 30), (30, 30)))
        self.assertEqual([0] * 4, list(w.board_boxes[1]))
        self.assertGreaterEqual(w.sign_iou[0], .94)
        self.assertEqual((0.0, 0.0), (w.merchant_score, w.merchant_coverage))
        # TEST152 premise change: item names are not shown in the user's game (since TEST148
        # lap 4, 2026-12-13; user 2026-12-14 "商品の名前はひょうじしない"). No name line is
        # searched, so the certificate holds no name box (it held slots 0 and 1 before); the
        # fixture's white over the icons is judged as those items' own pixels.
        for k in range(3):
            self.assertEqual([0] * 4, list(w.name_boxes[k]))
        self.assertEqual((3, 3, 0), (w.observed_items, w.non_target_items, w.unmatched_boards))

    def test_the_merchant_is_the_other_anchor(self):
        value, _ = self.negative(pixels(missing_shop_glyph=True))
        w = value.certificate
        self.assertGreaterEqual(w.merchant_score, .94)
        self.assertEqual(([0] * 4, [0] * 4), (list(w.board_boxes[0]), list(w.board_boxes[1])))

    def test_without_an_anchor_or_with_a_foreign_sign_there_is_no_proof(self):
        self.not_negative(pixels(missing_shop_glyph=True, missing_merchant=True), label='no anchor')
        out = pixels(missing_merchant=True)
        for y in range(40, 69):
            for x in range(600, 629):
                _put(out, x, y, (220, 210, 10))
        self.not_negative(out, label='a sign component outside both sign places')

    def test_the_target_in_any_searched_cell_stays_a_candidate(self):
        for cell in (-1, 0, 1, 2, 3):
            for lift in (0, 6):
                with self.subTest(cell=cell, lift=lift):
                    out = pixels(missing_merchant=True)
                    put_target(out, LEFT + 36 * cell, SY, lift)
                    value = self.not_negative(out)
                    self.assertIn(value.outcome, (1, 2))

    def test_white_over_a_non_target_icon_is_that_items_own(self):
        # TEST152 premise change (was test_a_name_over_an_icon_without_that_items_own_line_is_unknown,
        # UNKNOWN under the TEST147 name proof): item names are not shown, so white over an icon
        # is that item's own, wherever the fixture's white stands; the three items are not the
        # target. The target under white is pinned below and in test_native_visible_offers152.
        self.negative(pixels(missing_merchant=True, missing_name=1))
        # A bank name line off its item is a conflict for the earlier word reading (policy 2,
        # failure flags), before policy 24; unchanged.
        self.not_negative(pixels(missing_merchant=True, wrong_name_slot=True))

    def test_the_target_beside_the_pause_button_is_not_absence(self):
        # Design review of the diff (2026-12-13): beside the pause button {429,0,465,45} at the
        # lifts where a cut name once let policy 24 certify. TEST152 premise change: item names
        # are not shown (user, since TEST148 lap 4), so the target is drawn without names; it
        # stays the target and no visible-evidence proof is made.
        left, sy = 362, 22
        scene = two.shop_scene(left, sy)
        for lift in (6, 7, 8, 9):
            with self.subTest(lift=lift):
                value = self.not_negative(names_over_target(left, sy, lift, pause=True, names=False), scene)
                self.assertIn(value.outcome, (1, 2))
                self.assertNotEqual(POLICY, value.certificate.policy_version)

    def test_the_target_at_every_bob_height_stays_the_target(self):
        # TEST152 premise change (was test_a_name_over_the_target_at_every_bob_height_never_proves_absence,
        # with names drawn over the target): item names are not shown, so at every bob height,
        # in both rows and beside the pause button, the lifted target is the target.
        for left, sy in ((LEFT, SY), (362, 22)):
            scene = two.shop_scene(left, sy)
            for lift in range(10):
                for pause in (False, True):
                    with self.subTest(row=(left, sy), lift=lift, pause=pause):
                        value = self.not_negative(names_over_target(left, sy, lift, pause=pause, names=False),
                                                  scene)
                        self.assertIn(value.outcome, (1, 2), 'the target keeps the target')

    def test_a_fourth_item_beside_the_row_is_not_absence(self):
        for cx in (LEFT - 36, LEFT + 108):
            with self.subTest(cx=cx):
                out = pixels(missing_merchant=True)
                sprite = bank_data()['entries'][3]['icons'][0]
                x0, y0 = cx - sprite['width'] // 2, SY + 35
                for x, y, r, g, b in sprite['bright']:
                    _put(out, x0 + x, y0 + y, (r, g, b))
                for x, y in sprite['dark']:
                    _put(out, x0 + x, y0 + y, (0, 0, 0))
                self.not_negative(out)

    def test_a_dim_offer_is_not_absence(self):
        out = pixels(missing_merchant=True)
        for y in range(SY + 24, SY + 66):
            for x in range(LEFT + 36 - 17, LEFT + 36 + 18):
                at = 4 * (y * WIDTH + x)
                out[at:at + 3] = bytes(v * 35 // 100 for v in out[at:at + 3])
        self.not_negative(out, label='a dim middle offer')

    @staticmethod
    def unlit_end(out, cx=LEFT + 108):
        for y in range(SY + 36, SY + 61):
            for x in range(cx - 12, cx + 13):
                _put(out, x, y, (0, 0, 0))
        return out

    def test_TEST148_an_unlit_end_cell_beside_three_priced_offers_is_absence(self):
        """3b91ed43 captures 289/290: the cell beyond the row by the door is unlit.
        A shop holds three items and each is sold with its price; the three
        offers are proven by their three prices, so the end cell cannot hold a
        fourth, lit or not (TEST147 asked for a lit floor there)."""
        for side in (LEFT - 36, LEFT + 108):
            with self.subTest(end=side):
                value, _ = self.negative(self.unlit_end(pixels(missing_merchant=True), side))
                cap = value.certificate.endcaps[0 if side < LEFT else 1]
                self.assertEqual(0, cap.floor_full, 'the end cell is not read as lit floor')

    def test_TEST148_an_end_cell_showing_an_item_or_a_price_is_not_absence(self):
        out = self.unlit_end(pixels(missing_merchant=True))
        for y in range(SY + 44, SY + 50):
            for x in range(LEFT + 108 - 3, LEFT + 108 + 3):
                _put(out, x, y, (230, 200, 120))
        self.not_negative(out, label='bright item pixels in the end cell')
        out = self.unlit_end(pixels(missing_merchant=True))
        for y in range(SY + 74, SY + 82):
            for x in range(LEFT + 108 - 6, LEFT + 108 + 5):
                _put(out, x, y, (230, 230, 230))
        self.not_negative(out, label='a fourth price under the end cell')

    def test_the_scene_must_hold_exactly_the_three_offers(self):
        # TEST155 (the user 2026-12-17): the cells below and beside the row may read as
        # anything but an item; tests/test_native_visible_halo155.py holds those cases.
        for name in ('extra_item', 'halo', 'goods'):
            scene = two.shop_scene(LEFT, SY)
            ax, ay = round((LEFT - 448) / 36), round((SY + 48 - 207) / 36)
            if name == 'extra_item': set_tile(scene, 8, 3, 6)
            elif name == 'halo': scene.protected_cells[0] = 1
            else: scene.goods = 1
            with self.subTest(scene=name):
                self.not_negative(pixels(missing_merchant=True), scene)

    def test_an_overlay_over_a_searched_item_area_is_not_absence(self):
        # Move the row so the third offer's item area reaches the beat marker band.
        left, sy = 301, 300
        out = pixels(left=left, sy=sy, missing_merchant=True)
        scene = two.shop_scene(left, sy)
        self.not_negative(out, scene)

    def test_both_verifiers_reject_changed_certificates(self):
        base, scene = self.negative()
        for change in ('row', 'name', 'face', 'cap', 'cell', 'partial', 'merchant', 'gold', 'aliases'):
            value = Result.from_buffer_copy(bytes(base))
            w = value.certificate
            if change == 'row': value.rows[0].sy += 7; w.row[1] += 7
            elif change == 'name': w.name_boxes[0][0] += 20
            elif change == 'face': w.board_boxes[0][0] += 3
            elif change == 'cap': w.endcaps[1].bright_count = 24
            elif change == 'cell': value.rows[0].slots[1].icon_upper_bound = value.rows[0].slots[1].icon_score = .81
            elif change == 'partial': value.partial[1].cx += 36
            elif change == 'merchant': w.merchant_score = w.merchant_coverage = .97; w.merchant_box[:] = (LEFT + 18, SY - 36, 36, 36)
            elif change == 'gold': w.actual_gold_cells += 1
            else:
                value.row_count = 2
                value.rows[1] = value.rows[0]
                value.rows[1].sy += 9
                value.partial_count = 4
            with self.subTest(change=change):
                if change == 'gold':
                    self.assertEqual(0, self.consumer.goods147_consumer(C.byref(scene), C.byref(value)))
                else:
                    self.rejected(value, scene)
        other = two.shop_scene(LEFT, SY)
        set_tile(other, 8, 3, 6)
        self.assertEqual(0, self.consumer.goods147_consumer(C.byref(other), C.byref(base)),
                         "the controller's own scene must hold exactly the three offers")


if __name__ == '__main__':
    unittest.main()
