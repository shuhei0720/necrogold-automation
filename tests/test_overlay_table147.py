"""TEST147: the fixed screen overlays have one definition.

`ng2_overlay_hit` in NG2ShopPriceGeometry.h is the table the image judgement,
the goods judgement, the price row and the controller use. The ring kernel
(tools/ring_native/observe.c, staged as NG2RingKernel/observe.c) is also the
shipped i386 helper, bound to the files of its own folder, so it keeps copies
of both tables, which must hold the same rectangles. The table of drawn
extents (`ng2_overlay_drawn_hit`) differs only at the beat heart; the
pixels an overlay may hide (`ng2_overlay_unseen_hit`) add the band the beat
markers cross. The copies the plan replaced must not come back. Source text
only, no game image.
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


class OverlayTable147Tests(unittest.TestCase):
    def test_one_definition_holds_the_seven_overlays(self):
        shared = table_after((NGG2 / 'NG2ShopPriceGeometry.h').read_text(), 'static inline int ng2_overlay_hit(')
        self.assertEqual(7, len(shared))
        self.assertIn((405, 321, 485, 414), shared, 'the beat heart')

    def test_the_ring_kernel_copies_hold_the_same_rectangles(self):
        header = (NGG2 / 'NG2ShopPriceGeometry.h').read_text()
        kernel = (ROOT / 'tools/ring_native/observe.c').read_text()
        self.assertEqual(table_after(header, 'static inline int ng2_overlay_hit('),
                         table_after(kernel, 'static int hud('))
        self.assertEqual(table_after(header, 'static inline int ng2_overlay_drawn_hit('),
                         table_after(kernel, 'static int drawn('))
        self.assertNotIn('#include "../', kernel, 'the helper is built from its own folder only')

    def test_the_drawn_table_is_the_cell_table_with_the_heart_drawn(self):
        header = (NGG2 / 'NG2ShopPriceGeometry.h').read_text()
        cells = table_after(header, 'static inline int ng2_overlay_hit(')
        drawn = table_after(header, 'static inline int ng2_overlay_drawn_hit(')
        expected = []
        for box in cells:
            expected.extend([(429, 329, 477, 414), (418, 338, 429, 414)] if box == (405, 321, 485, 414) else [box])
        self.assertEqual(expected, drawn, 'the heart where it is drawn')
        self.assertIn('return ng2_overlay_drawn_hit(x0,y0,x1,y1)||(y1>352&&y0<414&&x0<896&&x1>0);', header,
                      'the pixels an overlay may hide add the beat marker band')

    def test_the_replaced_copies_do_not_come_back(self):
        for name in ('NG2Perception.c', 'NG2Ring.c', 'NG2Controller.c'):
            with self.subTest(name=name):
                self.assertNotIn('{405,321,485,414}', (NGG2 / name).read_text(),
                                 'use ng2_overlay_hit (NG2ShopPriceGeometry.h)')


if __name__ == '__main__':
    unittest.main()
