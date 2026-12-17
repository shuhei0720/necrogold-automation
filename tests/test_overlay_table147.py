"""TEST147: the fixed screen overlays have one definition.

`ng2_overlay_hit` in NG2ShopPriceGeometry.h is the table the image judgement,
the goods judgement, the price row and the controller use. The ring kernel
(tools/ring_native/observe.c, staged as NG2RingKernel/observe.c) is also the
shipped i386 helper, bound to the files of its own folder, so it keeps a copy
of the table, which must hold the same rectangles. The pixels an overlay may
hide (`ng2_overlay_unseen_hit`) add the band the beat markers cross. The
copies the plan replaced must not come back. TEST155 (FR-155-NO-HEART-NO-NAMES,
the user 2026-12-17): the beat heart is not shown in the game as the user sets
it, so no table holds it, and the table of drawn extents that differed only at
the heart is gone. Source text only, no game image.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
NGG2 = ROOT / 'patches/loopctrl/ngg2'


def rectangles(text):
    return [tuple(map(int, m)) for m in re.findall(r'\{(\d+),(\d+),(\d+),(\d+)\}', text)]


def table_after(source, marker):
    at = source.index(marker)
    start = source.index('{{', at)
    end = source.index('}}', start) + 2
    return rectangles(source[start:end])


HEART = (405, 321, 485, 414)


def touches_heart(box):
    return box[0] < HEART[2] and HEART[0] < box[2] and box[1] < 380 and HEART[1] < box[3]


class OverlayTable147Tests(unittest.TestCase):
    def test_one_definition_holds_the_six_overlays(self):
        shared = table_after((NGG2 / 'NG2ShopPriceGeometry.h').read_text(), 'static inline int ng2_overlay_hit(')
        self.assertEqual(6, len(shared))
        self.assertFalse([box for box in shared if touches_heart(box)], 'no beat heart (TEST155)')

    def test_the_ring_kernel_copy_holds_the_same_rectangles(self):
        header = (NGG2 / 'NG2ShopPriceGeometry.h').read_text()
        kernel = (ROOT / 'tools/ring_native/observe.c').read_text()
        self.assertEqual(table_after(header, 'static inline int ng2_overlay_hit('),
                         table_after(kernel, 'static int hud('))
        self.assertNotIn('#include "../', kernel, 'the helper is built from its own folder only')

    def test_unseen_is_the_table_and_the_beat_marker_band(self):
        header = (NGG2 / 'NG2ShopPriceGeometry.h').read_text()
        kernel = (ROOT / 'tools/ring_native/observe.c').read_text()
        self.assertIn('return ng2_overlay_hit(x0,y0,x1,y1)||(y1>352&&y0<414&&x0<896&&x1>0);', header)
        self.assertIn('return hud(x0,y0,x1,y1)||(y1>352&&y0<RING_HH&&x0<RING_W&&x1>0);', kernel)
        for text, name in ((header, 'ng2_overlay_drawn_hit'), (kernel, 'static int drawn(')):
            self.assertNotIn(name, text)

    def test_the_replaced_copies_do_not_come_back(self):
        for name in ('NG2Perception.c', 'NG2Ring.c', 'NG2Controller.c'):
            with self.subTest(name=name):
                self.assertNotIn('{405,321,485,414}', (NGG2 / name).read_text(),
                                 'use ng2_overlay_hit (NG2ShopPriceGeometry.h)')

    def test_TEST155_no_table_holds_the_beat_heart(self):
        # The product core, its ring kernel and the kernel's Python twin. The older Python walk
        # (necroprobe gold_scan, shop_navigation) is not used by run.sh and keeps its pinned helper.
        sources = [*NGG2.glob('*.c'), *NGG2.glob('*.h'), ROOT / 'tools/ring_native/observe.c',
                   ROOT / 'necroprobe/target_assessment.py']
        for path in sources:
            text = path.read_text()
            with self.subTest(path=path.name):
                for box in rectangles(text):
                    self.assertNotIn(box, ((405, 321, 485, 414), (429, 329, 477, 414), (418, 338, 429, 414)))
                self.assertIsNone(re.search(r'\(\s*405,\s*321,\s*485,\s*414\s*\)', text))

if __name__ == '__main__':
    unittest.main()
