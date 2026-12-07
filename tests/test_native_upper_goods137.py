"""Complete stock at an open upper shop entrance, on procedural images."""
import ctypes as C
from pathlib import Path
import tempfile
import unittest

from tests import test_native_controller as native
from tests import test_native_offer_coverage104 as offer
from tests import test_native_ring_bank094 as bank
from tests import test_native_single_offer108 as single
from tests import test_native_two_sign_goods123 as two_sign
from tests.test_native_ring094 import Result
from tests.test_native_shop_coverage102 import _put, normal_assess
from tests.test_target_assessment087 import WIDTH, HEIGHT

LEFT, SY = 303, 261
ROOT = Path(__file__).resolve().parents[1]


def geometry(mirror=False, ax=-4, opening=1):
    ay = 3
    scene = offer.shop_scene(ax=ax, ay=ay)
    for i, kind in enumerate(scene.tiles):
        if kind == 2:
            scene.tiles[i] = 0
    direction = -1 if mirror else 1
    side = ax + (4 if mirror else -2)
    gate = side + 6 * direction
    supports = {(side, y) for y in range(ay-5, ay+2)}
    supports.update((side+direction*n, ay-5) for n in range(1, 6))
    supports.update(((gate, ay-4), (gate, ay-2)))
    for x, y in supports:
        offer.set_tile(scene, x, y, 2)
    offer.set_tile(scene, gate, ay-3, opening)
    offer.set_tile(scene, gate-direction, ay, 0)
    offer.set_tile(scene, gate-2*direction, ay+1, 0)
    return scene, supports


def shop_pixels(*, mirror=False, left=LEFT):
    data = bank.auth_data()
    available = bank.bank_data()['entries']
    entries = [available[i] for i in (0, 1, 3)]
    base = bank.complete_shop([dict(entry, word=None) for entry in entries], auth=data)
    pixels = bytearray(bytes((0, 0, 0, 255)) * (WIDTH * HEIGHT))
    dx, dy = left - 360, SY - 120
    for y in range(HEIGHT - dy):
        target = ((y+dy)*WIDTH)*4
        start = (y*WIDTH-dx)*4
        width = (WIDTH+dx)*4
        pixels[target:target+width] = base[start:start+width]
    for cx in (left, left+72):
        for y in range(SY-15, SY+15):
            for x in range(cx-15, cx+15):
                _put(pixels, x, y, (220, 210, 10))
        glyph = data['shop_glyphs'][0]
        for y, row in enumerate(glyph['rows_hex']):
            for x in range(glyph['width']):
                if int(row, 16) & (1 << x):
                    _put(pixels, cx-12+x, SY-6+y, (0, 0, 0))
    # Established bank icons and full names are independent of the new
    # two-stock calibration. Stagger the labels while keeping SHOP legible.
    for k, entry in enumerate(entries):
        word = entry['word']
        start = left+36*k-word['width']//2
        for y, row in enumerate(word['rows_hex']):
            for x in range(word['width']):
                if int(row, 16) & (1 << x):
                    _put(pixels, start+x, SY+(6 if k == 1 else 19)+y, (245, 245, 245))
    far = left + (-36 if mirror else 108)
    for y in range(SY+48, SY+91):
        for x in range(far-18, far+18):
            _put(pixels, x, y, (0, 0, 0))
    if mirror:
        # The synthetic calibration board paints gold behind both far ends.
        # Only the solid-wall side of this scene has an off-row gold source.
        for y in range(SY-22, SY+106):
            for x in range(left-90, left-54):
                _put(pixels, x, y, (0, 0, 0))
    return pixels


class CompleteUpperStockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        directory = Path(cls.tmp.name)
        cls.lib = bank.NativeRingBank094Tests.build_library(
            ROOT/'patches/loopctrl/ngg2/NG2Ring.c', directory/'ring.so')
        cls.consumer = two_sign.consumer_library(directory)
        cls.lib.ng2_ring_negative_certificate.argtypes = [C.POINTER(Result)]
        cls.lib.ng2_ring_negative_certificate.restype = C.c_int
        cls.pixels = bytes(shop_pixels())

    def verdict(self, scene, pixels=None):
        return normal_assess(self.lib, self.pixels if pixels is None else bytes(pixels), scene)[1]

    def test_complete_row_with_partial_outside_floor(self):
        scene, _ = geometry()
        value = self.verdict(scene)
        self.assertEqual((0, 3, 2, 23, 6), (value.status, value.outcome,
            value.coverage, value.certificate.policy_version, value.certificate.layout_version))
        self.assertEqual(1, self.lib.ng2_ring_negative_certificate(C.byref(value)))
        self.assertEqual(1, self.consumer.goods123_consumer(C.byref(scene), C.byref(value)))
        self.assertEqual((3, 3, 0), (value.certificate.observed_prices,
            value.certificate.non_target_items, value.certificate.ignored_containers))
        self.assertEqual([1, 2, 4], [x.non_target_id for x in value.rows[0].slots])

    def test_each_wall_and_three_item_halos_must_be_observed_by_both_owners(self):
        scene, supports = geometry()
        value = self.verdict(scene)
        self.assertEqual(3, value.outcome)
        for x, y in sorted(supports | {(0, 0), (-5, 3), (-4, 4), (-3, 4),
                                      (-4, 3), (-3, 3), (-2, 3)}):
            with self.subTest(cell=(x, y)):
                wrong = type(scene).from_buffer_copy(bytes(scene))
                offer.set_tile(wrong, x, y, 0)
                if (x, y) in supports:
                    offer.set_tile(wrong, 9, -5, 2)
                self.assertNotEqual(3, self.verdict(wrong).outcome)
                self.assertEqual(0, self.consumer.goods123_consumer(C.byref(wrong), C.byref(value)))
        for i in (0, 8*23+7):
            wrong = type(scene).from_buffer_copy(bytes(scene))
            wrong.protected_cells[i] ^= 1
            self.assertNotEqual(3, self.verdict(wrong).outcome)
            self.assertEqual(0, self.consumer.goods123_consumer(C.byref(wrong), C.byref(value)))

    def test_mirrored_upper_gate_uses_the_observed_side(self):
        left = LEFT-36
        for opening in (1, 5):
            scene, _ = geometry(mirror=True, ax=-5, opening=opening)
            pixels = shop_pixels(mirror=True, left=left)
            accepted = self.verdict(scene, pixels)
            with self.subTest(opening=opening):
                self.assertEqual(3, accepted.outcome)
                self.assertEqual((0, 1), tuple(x.floor_full for x in accepted.certificate.endcaps))
                self.assertEqual(1, self.consumer.goods123_consumer(C.byref(scene), C.byref(accepted)))

    def test_missing_authentication_and_additional_sign_hold(self):
        scene, _ = geometry()
        for cx, y0, y1 in ((LEFT, SY-6, SY+5), (LEFT+72, SY-6, SY+5),
                          (LEFT+36, SY-39, SY-20)):
            pixels = bytearray(self.pixels)
            for y in range(y0, y1):
                for x in range(cx-15, cx+15):
                    _put(pixels, x, y, (210, 205, 6) if y0 == SY-6 else (0, 0, 0))
            with self.subTest(center=cx):
                self.assertNotEqual(3, self.verdict(scene, pixels).outcome)
        shifted = bytearray(self.pixels)
        for dy in range(-15, 15):
            for dx in range(-15, 15):
                s = ((SY+dy)*WIDTH+LEFT+dx)*4
                _put(shifted, 580+dx, 150+dy, self.pixels[s:s+3])
        self.assertNotEqual(3, self.verdict(scene, shifted).outcome)

    def test_both_numeric_validators_reject_incomplete_or_misassociated_certificates(self):
        scene, _ = geometry()
        original = self.verdict(scene)
        self.assertEqual(3, original.outcome)
        mutations = {
            'scope': lambda r: r.certificate.strip_box.__setitem__(2, 180),
            'missing_check': lambda r: setattr(r, 'partial_count', 1),
            'far_floor': lambda r: setattr(r.certificate.endcaps[1], 'floor_lower', 1),
            'sign': lambda r: r.certificate.sign_coverage.__setitem__(1, .99),
            'price': lambda r: r.certificate.price_boxes[0].__setitem__(2, 0),
            'body': lambda r: r.certificate.item_boxes[1].__setitem__(3, 7),
            'outer_target': lambda r: setattr(r.partial[1], 'icon_upper_bound', .80),
            'invalid_score': lambda r: setattr(r.rows[0].slots[1], 'icon_score', float('nan')),
        }
        for kind, mutate in mutations.items():
            value = Result.from_buffer_copy(bytes(original))
            mutate(value)
            with self.subTest(kind=kind):
                self.assertEqual(0, self.lib.ng2_ring_negative_certificate(C.byref(value)))
                self.assertEqual(0, self.consumer.goods123_consumer(C.byref(scene), C.byref(value)))

    def test_partial_body_or_price_and_an_extra_target_cannot_clear(self):
        scene, _ = geometry()
        for slot in range(3):
            cx = LEFT+36*slot
            for top, bottom in ((SY+25, SY+67), (SY+69, SY+90)):
                pixels = bytearray(self.pixels)
                for y in range(top, bottom):
                    for x in range(cx-18, cx+18):
                        _put(pixels, x, y, (12, 8, 7))
                with self.subTest(slot=slot, top=top):
                    self.assertNotEqual(3, self.verdict(scene, pixels).outcome)
        for cx in (LEFT-36, LEFT, LEFT+18, LEFT+36, LEFT+72, LEFT+108):
            pixels = bytearray(self.pixels)
            two_sign.put_target(pixels, cx, SY)
            with self.subTest(target_x=cx):
                self.assertNotEqual(3, self.verdict(scene, pixels).outcome)

    def test_occluded_ring_and_stock_with_price_are_held(self):
        scene, _ = geometry()
        for k in range(3):
            cx = LEFT+36*k
            for ring in (False, True):
                for fill in ((0, 0, 0), (123, 62, 29)):
                    pixels = bytearray(self.pixels)
                    if ring:
                        two_sign.put_target(pixels, cx, SY)
                    # The full displayed name and the price underneath it
                    # survive. The two sides of the icon are independent.
                    for y in range(SY+35, SY+70):
                        for x in range(cx-18, cx):
                            _put(pixels, x, y, fill)
                    with self.subTest(slot=k, ring=ring, fill=fill):
                        self.assertNotEqual(3, self.verdict(scene, pixels).outcome)

    def test_unknown_or_conflicting_offer_name_cannot_authorize_restart(self):
        scene, _ = geometry()
        for shifted in (False, True):
            pixels = bytearray(self.pixels)
            for y in range(SY+19, SY+31):
                for x in range(LEFT-32, LEFT+28):
                    _put(pixels, x, y, (27, 17, 12))
            if shifted:
                word = bank.bank_data()['entries'][1]['word']
                for dy, row in enumerate(word['rows_hex']):
                    for dx in range(word['width']):
                        if int(row, 16) & (1 << dx):
                            _put(pixels, LEFT-word['width']//2+dx, SY+19+dy, (245, 245, 245))
            with self.subTest(wrong_name=shifted):
                self.assertNotEqual(3, self.verdict(scene, pixels).outcome)

    def test_durability_and_restart_use_the_adopted_capture_and_prefix(self):
        harness = single.NativeSingleOfferController108Tests()
        harness.setUpClass()
        self.addCleanup(harness.tearDownClass)
        harness.setUp()
        self.addCleanup(harness.doCleanups)
        scene, _ = geometry()
        value = self.verdict(scene)
        self.assertEqual(3, value.outcome)
        h, q, lib = harness.h, harness.q, harness.lib
        self.assertEqual(1, h.observe(native.Scene.from_buffer_copy(bytes(scene))))
        job = q.cycle()
        self.assertEqual(1, lib.ng2_controller_cycle_worker_begin(
            h.engine, job.job_id, job.capture_id, job.prefix, h.now))
        value.started_ns, value.finished_ns = h.now, h.now+1
        h.now += 2
        self.assertEqual(1, lib.ng2_controller_cycle_assess(h.engine, job.job_id,
            job.capture_id, job.prefix, h.now, C.byref(value)))
        self.assertEqual((3, 0, 4), (q.cycle().outcome, q.cycle().status, q.cycle().state))
        q.pause_observed()
        self.assertEqual(0, h.tick()[0])
        self.assertEqual(1, q.durable())
        ready, restart = h.tick()
        self.assertEqual((1, 3), (ready, restart.kind))
        self.assertEqual(1, q.intent(restart))
        q.next_floor(restart)
        pending = q.cycle()
        self.assertEqual(1, lib.ng2_controller_cycle_outcome_commit(h.engine,
            pending.job_id, pending.next_floor_capture_id, h.prefix, h.now))
        self.assertEqual(job.level_id+1, q.cycle().level_id)
