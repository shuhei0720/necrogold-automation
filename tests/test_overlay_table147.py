"""TEST147: the fixed screen overlays have one definition.

`ng2_overlay_hit` in NG2ShopPriceGeometry.h is the table the image judgement,
the goods judgement, the price row and the controller use. The ring kernel
(tools/ring_native/observe.c, staged as NG2RingKernel/observe.c) is built
without that header and keeps a copy; it must hold the same rectangles. The
copies the plan replaced must not come back. Source text only, no game
image.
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

    def test_the_ring_kernel_copy_holds_the_same_rectangles(self):
        shared = table_after((NGG2 / 'NG2ShopPriceGeometry.h').read_text(), 'static inline int ng2_overlay_hit(')
        kernel = table_after((ROOT / 'tools/ring_native/observe.c').read_text(), 'static int hud(')
        self.assertEqual(shared, kernel)

    def test_the_replaced_copies_do_not_come_back(self):
        for name in ('NG2Perception.c', 'NG2Ring.c', 'NG2Controller.c'):
            with self.subTest(name=name):
                self.assertNotIn('{405,321,485,414}', (NGG2 / name).read_text(),
                                 'use ng2_overlay_hit (NG2ShopPriceGeometry.h)')


if __name__ == '__main__':
    unittest.main()
