"""The picture reading in C against an independent reading in Python, on made-up pictures.

The received pictures are measured with ``tools/real_corpus.py`` and ``tools/goods_corpus.py``.
"""
import ctypes as C
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from unittest.mock import patch
from PIL import Image
from tests import shop_drawing
from necroprobe import beat_sync, gold_scan, navigation_stats, native_scan, shop_navigation

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "patches/loopctrl/ngg2"
KINDS = {"floor": 1, "gold": 2, "stone": 3, "dirt": 4, "door": 5, "item": 6}




HEART = (405, 321, 485, 414)


@contextmanager
def without_heart():
    """The Python reading without the beat heart, which is never shown (the user's setting)."""
    excluded = tuple(box for box in gold_scan._EXCLUDED if box != HEART)
    hud = tuple(box for box in shop_navigation._HUD if box != HEART)
    if len(excluded) != len(gold_scan._EXCLUDED) - 1 or len(hud) != len(shop_navigation._HUD) - 1:
        raise AssertionError('each old table has the heart box exactly once')
    with patch.object(gold_scan, '_EXCLUDED', excluded), patch.object(shop_navigation, '_HUD', hud):
        yield


def synthetic_floor():
    image = Image.new("RGB", (896,414))
    for name in ("icon", "footer", "zone_one", "floor_one"):
        box, _, _, mask = gold_scan._TEMPLATES[name]
        image.paste(Image.new("RGB", mask.size, (180,180,180)), box[:2], mask)
    return image


def drawn_shop(**wishes):
    """The running game with a shop (tests/shop_drawing.py)."""
    image = Image.frombytes("RGBA", (896, 414), bytes(shop_drawing.shop(**wishes))).convert("RGB")
    for name in ("icon", "footer", "zone_one", "floor_one"):
        box, _, _, mask = gold_scan._TEMPLATES[name]
        image.paste(0, (box[0], box[1], box[0] + mask.size[0], box[1] + mask.size[1]))
        paint_template(image, name, (180, 180, 180))
    return image


def paint_template(image, name, color=(200,200,200)):
    box, _, _, mask = gold_scan._TEMPLATES[name]
    image.paste(Image.new("RGB", mask.size, color), box[:2], mask)

class NativeScene(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in ("abi_version", "struct_size")] + [
        (name, C.c_int32) for name in ("state", "restart_label", "gold_state", "gold_peak", "goods")] + [
        ("tiles", C.c_uint8 * 230), ("protected_cells", C.c_uint8 * 230),
        ("signature", C.c_uint8 * 23296), ("fingerprint", C.c_uint8 * 48),
        ("beat_valid", C.c_int32), ("beat_remaining", C.c_double),
        ("beat_spacing", C.c_double), ("beat_center", C.c_double)]

class NativePerceptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix="ngg2-perception-")
        output = Path(cls.directory.name) / "perception.so"
        subprocess.run(["cc", "-std=c99", "-O2", "-fno-fast-math", "-ffp-contract=off",
                        "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
                        str(CORE / "NG2Perception.c"), "-lm", "-o", str(output)], check=True)
        cls.native = C.CDLL(str(output))
        cls.native.ng2_analyze_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.POINTER(NativeScene)]
        cls.native.ng2_analyze_rgba.restype = C.c_int
        cls.native.ng2_fingerprint_changed.argtypes = [C.c_void_p, C.c_void_p]
        cls.native.ng2_fingerprint_changed.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def analyze(self, image, padding=0):
        raw = image.convert("RGBA").tobytes()
        if padding:
            raw = b"".join(raw[y*3584:(y+1)*3584] + bytes([13])*padding for y in range(414))
        out = NativeScene()
        self.assertEqual(self.native.ng2_analyze_rgba(raw, len(raw), 896*4+padding, C.byref(out)), 0)
        self.assertEqual(out.abi_version, 1)
        self.assertEqual(out.struct_size, C.sizeof(NativeScene))
        return out

    def assert_reference(self, image, padding=0):
        out = self.analyze(image, padding)
        # Force independent Pillow paths rather than the old native artifacts.
        # TEST155 premise change (FR-155-NO-HEART-NO-NAMES): the beat heart
        # is never shown (the user's setting); the old Python reading is
        # compared with the same tables, the heart box left out.
        with patch.object(native_scan, "_native", None), patch.object(navigation_stats, "_native", None), \
                without_heart():
            basic = gold_scan.analyze_image(image)
            self.assertEqual(out.state, {"unknown": 0, "pause": 1, "floor": 2}[basic["state"]])
            self.assertEqual(out.restart_label, basic["restart_label"])
            self.assertEqual(out.gold_state, {"unknown": 0, "clear": 1, "candidate": 2}[basic["gold"]])
            self.assertEqual(out.gold_peak, basic["gold_peak"])
            self.assertEqual(bytes(out.fingerprint), bytes(basic["fingerprint"] or [0]*48))
            if out.state != 2:
                self.assertEqual(bytes(out.tiles), bytes(230))
                self.assertEqual(out.goods, 0)
                self.assertEqual(out.beat_valid, 0)
                return out
            scene = shop_navigation.scan(image)
            expected_tiles = bytes(KINDS.get(scene.tiles.get((i, j)), 0)
                                   for j in range(-5, 5) for i in range(-11, 12))
            self.assertEqual(bytes(out.tiles), expected_tiles)
            self.assertEqual(bytes(out.protected_cells), bytes((i,j) in scene.protected
                             for j in range(-5, 5) for i in range(-11, 12)))
            self.assertEqual(out.goods, {"unknown": 0, "partial": 1, "visible": 2}[scene.goods])
            self.assertEqual(bytes(out.signature), scene.signature)
            feature = beat_sync.extract(image)
            self.assertEqual(out.beat_valid, feature is not None)
            if feature:
                for value, key in ((out.beat_remaining, "remaining"), (out.beat_spacing, "spacing_px"),
                                   (out.beat_center, "center_px")):
                    self.assertAlmostEqual(value, feature[key], places=13)
        return out

    def test_floor_quantization_integer_band_boundaries(self):
        """SHOP-02: preserve observed dark floor without admitting warm walls.

        Fixed RGB8 medians represent the reviewed TEST056 floor colours and
        exact integer boundaries, rather than a second copy of the classifier.
        The white challenge overlay is not required for the positive evidence.
        """
        cases = (
            ("observed_floor_44_27_24", (44, 27, 24), 1),
            ("new_lower_equal", (41, 25, 21), 1),
            ("new_lower_inside_by_five", (50, 30, 26), 1),
            ("new_lower_outside_by_five", (52, 31, 27), 4),
            ("new_lower_outside_blue_unit", (41, 25, 20), 4),
            ("unchanged_dark_red38", (38, 23, 17), 1),
            ("bright_red39", (39, 24, 20), 1),
            ("bright_red52", (52, 31, 28), 1),
            ("excluded_red53", (53, 33, 29), 4),
            ("green_lower_equal", (40, 18, 21), 1),
            ("green_lower_outside", (40, 17, 21), 4),
            ("green_upper_equal", (50, 34, 29), 1),
            ("green_upper_outside", (50, 35, 29), 3),
            ("blue_upper_equal", (40, 26, 28), 1),
            ("blue_upper_outside", (40, 26, 29), 0),
            ("green_blue_difference_equal", (50, 32, 26), 1),
            ("green_blue_difference_outside", (50, 33, 26), 4),
            ("warm_dirt_stays_blocked", (50, 25, 25), 4),
            ("brown_dirt_stays_blocked", (50, 32, 15), 4),
            ("stone_stays_blocked", (50, 36, 30), 3),
            ("unbracketed_wood_stays_unknown", (63, 19, 0), 0),
            ("unknown_stays_unknown", (5, 3, 3), 0),
        )
        for name, color, expected in cases:
            with self.subTest(boundary=name, rgb=color):
                image = synthetic_floor()
                values = [tuple(max(0, min(255, channel +
                          (0 if i == 624 else -3 if i % 2 else 3)))
                          for channel in color) for i in range(625)]
                cell = Image.new("RGB", (25, 25)); cell.putdata(values)
                image.paste(cell, (400, 195))  # relative(-1,0), outside HUD
                result = self.assert_reference(image)
                self.assertEqual(expected, result.tiles[5*23+10], name)
                self.assertEqual(0, sum(result.protected_cells))
        image = synthetic_floor()
        image.paste((41, 25, 21), (400, 195, 425, 220))
        self.assertNotEqual(1, self.assert_reference(image).tiles[5*23+10],
                            "flat colour must not become floor")
        image = synthetic_floor()
        image.paste((41, 25, 21), (112, 87, 137, 112))
        self.assertEqual(0, self.assert_reference(image).tiles[2*23+2],
                         "HUD overlap must remain unknown")
        image = synthetic_floor()
        cell = Image.new("RGB", (25, 25))
        cell.putdata([(199, 164, 63) if i < 280 else
                      tuple(c + (-3 if i % 2 else 3) for c in (41, 25, 21))
                      for i in range(625)])
        image.paste(cell, (400, 195))
        self.assertEqual(2, self.assert_reference(image).tiles[5*23+10],
                         "280 gold pixels must precede dark-floor evidence")

    def test_padding_ignored(self):
        image = drawn_shop()
        first = self.analyze(image)
        for padding in (1, 7, 4096):
            with self.subTest(padding=padding):
                self.assertEqual(bytes(first), bytes(self.analyze(image, padding)))

    def test_invalid_input_clears_output(self):
        raw = Image.new("RGBA", (896,414), (0,0,0,255)).tobytes()
        variants = [(None,len(raw),3584), (raw,len(raw)-1,3584), (raw,len(raw)+1,3584),
                    (raw,len(raw),0), (raw,len(raw),3583), (raw,len(raw),7681),
                    (raw,len(raw),2**63), (raw[:3]+b"\xfe"+raw[4:],len(raw),3584),
                    (raw[:-1]+b"\x00",len(raw),3584)]
        for data,length,stride in variants:
            with self.subTest(length=length, stride=stride):
                out = NativeScene()
                C.memset(C.byref(out), 0xaa, C.sizeof(out))
                self.assertEqual(self.native.ng2_analyze_rgba(data,length,stride,C.byref(out)), -1)
                self.assertEqual(out.abi_version, 1)
                self.assertEqual(out.struct_size, C.sizeof(out))
                expected = NativeScene(abi_version=1, struct_size=C.sizeof(out))
                self.assertEqual(bytes(out), bytes(expected))
        self.assertEqual(self.native.ng2_analyze_rgba(raw,len(raw),3584,None), -1)

    def test_fingerprint_thresholds(self):
        a = bytes(48)
        for indices, delta in ((range(6),12), ((0,1,2,8,9,10),11),
                               ((0,1,2,8,9,10),12), ((0,1,2,8,9,10),13),
                               ((0,1,8,9,16,17),12)):
            b = bytes(delta if i in indices else 0 for i in range(48))
            self.assertEqual(bool(self.native.ng2_fingerprint_changed(a,b)),gold_scan.changed(list(a),list(b)))
        self.assertEqual(self.native.ng2_fingerprint_changed(None,a), 0)

    def test_synthetic_state_neutral_and_vertical_guards(self):
        base = synthetic_floor()
        self.assertEqual(self.assert_reference(base).state, 2)
        for name in ("continue", "restart", "death"):
            with self.subTest(template=name):
                image = base.copy()
                if name == "restart":
                    paint_template(image, "continue")
                paint_template(image, name)
                self.assertEqual(self.assert_reference(image).state, 0 if name == "death" else 1)
        for name in ("icon", "footer", "zone_one", "floor_one"):
            with self.subTest(missing=name):
                image = base.copy()
                box = gold_scan._TEMPLATES[name][0]
                image.paste(0,box)
                self.assertEqual(self.assert_reference(image).state, 0)
            with self.subTest(coloured=name):
                image = base.copy()
                image.paste(0,box)
                paint_template(image,name,(255,80,80))
                self.assertEqual(self.assert_reference(image).state, 0)
        for cutoff in (54,55,84,85):
            with self.subTest(icon_cutoff=cutoff):
                image = base.copy()
                image.paste(0,gold_scan._TEMPLATES["icon"][0])
                paint_template(image,"icon",(cutoff,)*3)
                self.assertEqual(self.assert_reference(image).state, 2 if cutoff>=55 else 0)
        image = base.copy()
        # Short neutral lettering makes raw IoU fail; the 13px opening retains
        # the two observed vertical bars without filling a missing pixel.
        for y in range(6,42,8):
            image.paste((180,180,180),(429,y,441,min(y+3,42)))
        self.assert_reference(image)
        for image in (Image.new("RGB",(896,414)),Image.new("RGB",(896,414),(255,255,255))):
            self.assertEqual(self.assert_reference(image).state,0)

    def test_synthetic_tile_integer_thresholds(self):
        values = [-2]*310 + [2]*310 + [-3,3,-1,1,0]
        colors = ((38,22,24),(39,22,24),(52,30,34),(53,30,34),(41,29,22),
                  (63,19,0),(35,8,0),(140,40,20),(141,40,20),(6,3,3),(5,3,3))
        for color in colors:
            with self.subTest(color=color):
                image = synthetic_floor()
                for n,delta in enumerate(values):
                    image.putpixel((256+n%25,123+n//25),tuple(max(0,min(255,c+delta)) for c in color))
                self.assert_reference(image)
        for count in (279,280,281):
            with self.subTest(gold_pixels=count):
                image=synthetic_floor()
                image.paste((20,12,12),(256,123,281,148))
                for n in range(count):
                    image.putpixel((256+n%25,123+n//25),(199,164,63))
                scene=self.assert_reference(image)
                self.assertEqual(scene.tiles[3*23+6]==2,count>=280)

    def test_grayscale_and_fingerprint_ties_even(self):
        for lower in (10,11):
            image=synthetic_floor()
            image.paste((lower,)*3,(224,70,280,118))
            image.paste((lower+1,)*3,(224,70,252,118))
            scene=self.assert_reference(image)
            self.assertEqual(scene.fingerprint[0],round(lower+.5))
        image=synthetic_floor()
        for y in range(70,118):
            for x in range(224,280):
                image.putpixel((x,y),((x*17)%256,(y*19)%256,((x+y)*23)%256))
        self.assert_reference(image)

    def test_gold_peak_thresholds_edges_and_colour_inequalities(self):
        for width,height,peak in ((19,15,99),(15,19,100),(16,24,134),(24,16,135)):
            with self.subTest(peak=peak):
                image=synthetic_floor()
                image.paste((210,170,30),(300,100,300+width,100+height))
                scene=self.assert_reference(image)
                self.assertEqual(scene.gold_peak,peak)
                self.assertEqual(scene.gold_state,1 if peak<100 else 2 if peak>=135 else 0)
        for box in ((300,0,335,5),(100,0,145,50),(650,0,700,50),(390,310,440,350),
                    (700,300,750,350),(300,365,335,400)):
            with self.subTest(box=box):
                image=synthetic_floor()
                image.paste((210,170,30),box)
                self.assert_reference(image)
        for color in ((52,42,15),(53,42,15),(200,137,30),(200,138,30),
                      (200,183,30),(200,184,30),(200,160,11),(200,160,12),
                      (200,160,92),(200,160,93)):
            with self.subTest(color=color):
                image=synthetic_floor()
                image.paste(color,(300,100,340,140))
                self.assert_reference(image)

    def test_synthetic_hud_thresholds_and_symmetry(self):
        for color,height in (((20,180,160),18),((20,180,160),17),((40,75,66),18),
                             ((40,76,66),18),((40,76,65),18),((0,255,255),37)):
            for width in (1,2,10,11):
                with self.subTest(color=color,height=height,width=width):
                    image=synthetic_floor()
                    for x in (42,146,250,354,538,642,746,850):
                        image.paste(color,(x,350,x+width,350+height))
                    out=self.assert_reference(image)
                    if color==(20,180,160) and height==18 and width==2:
                        self.assertEqual(out.beat_valid,1)
                        self.assertEqual(out.beat_spacing,104)
                        self.assertEqual(out.beat_center,446.5)
        image=synthetic_floor()
        for x in (42,146,250,354,538,642,758,862):
            image.paste((20,180,160),(x,350,x+2,368))
        self.assertEqual(self.assert_reference(image).beat_valid,0)

    def test_synthetic_goods_unknown_partial_and_exact_counts(self):
        image=synthetic_floor()
        self.assertEqual(self.assert_reference(image).goods,0)
        for color,expected in (((57,50,1),0),((58,51,1),1),((200,190,10),1)):
            with self.subTest(sign=color):
                image=synthetic_floor()
                image.paste(color,(190,90,211,111))
                self.assertEqual(self.assert_reference(image).goods,expected)
        for price_pixels in (17,18,19):
            for item_pixels in (23,24,25):
                for price_color in ((140,)*3,(141,)*3,(141,180,141),(141,181,141)):
                    with self.subTest(price_pixels=price_pixels,item_pixels=item_pixels,color=price_color):
                        image=synthetic_floor()
                        image.paste((200,190,10),(190,90,211,111))
                        # This21x21 sign gives the fixed first density peak196,96.
                        for x in (196,232,268):
                            image.paste((56,)*3,(x-12,136,x-12+item_pixels,137))
                            image.paste(price_color,(x-11,165,x-11+price_pixels,166))
                        scene=self.assert_reference(image)
                        expected=(price_pixels>=18 and item_pixels>=24 and min(price_color)>140
                                  and max(price_color)-min(price_color)<40)
                        self.assertEqual(scene.goods,2 if expected else 1)
                        self.assertTrue(any(scene.protected_cells))

    def test_sanitized_pictures_and_buffer_boundaries(self):
        harness = r'''
#include "NG2Core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void) {
    const size_t packed=896u*4u*414u, padded=7680u*414u;
    unsigned char *raw=(unsigned char*)malloc(padded);
    NG2Scene *out=(NG2Scene*)malloc(sizeof(*out));
    int count=0,y;
    if(!raw||!out)return 20;
    while(fread(raw,1,packed,stdin)==packed){
        if(ng2_analyze_rgba(raw,packed,3584,out))return 21;
        if(ng2_analyze_rgba(raw,packed-1,3584,out)!=-1||out->state)return 22;
        raw[packed-1]=0;
        if(ng2_analyze_rgba(raw,packed,3584,out)!=-1||out->state)return 23;
        raw[packed-1]=255;
        for(y=413;y>=0;--y){
            memmove(raw+(size_t)y*7680,raw+(size_t)y*3584,3584);
            memset(raw+(size_t)y*7680+3584,17,4096);
        }
        if(ng2_analyze_rgba(raw,padded,7680,out))return 24;
        ++count;
    }
    if(ng2_analyze_rgba(NULL,packed,3584,out)!=-1)return 25;
    if(ng2_analyze_rgba(raw,packed,3584,NULL)!=-1)return 26;
    free(out);free(raw);printf("%d\n",count);return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix="ngg2-sanitized-") as directory:
            directory=Path(directory)
            source=directory/"harness.c"
            source.write_text(harness)
            executable=directory/"harness"
            subprocess.run(["cc","-std=c99","-O1","-g","-Wall","-Wextra","-Werror",
                            "-fsanitize=address,undefined","-fno-omit-frame-pointer","-no-pie",
                            "-I",str(CORE),str(source),str(CORE/"NG2Perception.c"),"-lm","-o",str(executable)],check=True)
            data=directory/"fixtures.rgba"
            count=0
            with data.open("wb") as stream:
                for image in (drawn_shop(), synthetic_floor(), Image.new("RGB", (896,414)), Image.effect_noise((896,414), 90)):
                    stream.write(image.convert("RGBA").tobytes())
                    count+=1
            with data.open("rb") as stream:
                result=subprocess.run([str(executable)],stdin=stream,capture_output=True,text=True,
                                      # This managed host uses ptrace, unsupported by
                                      # LeakSanitizer. Address/UB checks remain active.
                                      env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0:halt_on_error=1",
                                           "UBSAN_OPTIONS":"halt_on_error=1:print_stacktrace=1"},check=False)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout.strip(),str(count))

if __name__ == "__main__":
    unittest.main()
