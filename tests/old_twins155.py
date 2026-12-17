"""The old Python readings, compared with the native core without the heart.

TEST155 (FR-155-NO-HEART-NO-NAMES, the user 2026-12-17): the beat heart is
never shown, so the native gold reading (NG2Perception.c ``ng2_gold``) and the
fixed overlays (NG2ShopPriceGeometry.h ``ng2_overlay_hit``) no longer exclude
its box.  The old Python pipeline (``necroprobe.gold_scan``,
``necroprobe.shop_navigation``) is not used by the product and is kept as it
was; the tests that compare the native core with it as a reference patch the
two tables of that reference to the same boxes, the heart box left out.
"""
from contextlib import contextmanager
from unittest.mock import patch

from necroprobe import gold_scan, shop_navigation

HEART = (405, 321, 485, 414)


@contextmanager
def without_heart():
    """The old gold exclusion and overlay tables without the heart box."""
    excluded = tuple(box for box in gold_scan._EXCLUDED if box != HEART)
    hud = tuple(box for box in shop_navigation._HUD if box != HEART)
    if len(excluded) != len(gold_scan._EXCLUDED) - 1 or len(hud) != len(shop_navigation._HUD) - 1:
        raise AssertionError('each old table has the heart box exactly once')
    with patch.object(gold_scan, '_EXCLUDED', excluded), patch.object(shop_navigation, '_HUD', hud):
        yield
