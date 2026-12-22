"""TEST142: five controller suites on the product core, non-transitivity included.

TEST081 closed refresh, TEST098 side opening, TEST108 vantage replan,
TEST113 goods DATA retry and TEST114 current view each prove that two
adjacent BLOCKED pairs never make the original anchor and the last frame
BLOCKED.  Their frames blend 40-50% uniform noise into the anchor (30% and
50% for TEST113), a pair the earlier motion rules leave UNKNOWN.  The TEST142
block consensus reads that synthetic pair as the same picture (BLOCKED): a
correlation of at least 0.6 survives that much noise.  Real received images
need that threshold (0.7 or 0.8 lose the TEST142 run 1 and run 5 pairs), so
those five suites run unchanged on a core copy without the TEST142 rules
(tests/native_layers.py).

Here the same five suites run on the product core.  Every inherited test
runs as it is, except the one transitive-zero test of each suite, which is
replaced by the same controller check with stronger noise, chosen so that
the product rules also leave the anchor-to-last pair UNKNOWN while each
adjacent pair is BLOCKED.  TEST150's in-place rule (for no shift only the
blocks that match at some shift count towards the half) reads the TEST113 and
TEST114 anchors (contrast 20..240) blended with 80% of narrower noise
(20..100) as the same picture, so those two use noise of the anchors' own
contrast.  "Product core" means the product navigation here: the TEST081
suite also makes reissues with a far change, which the TEST151 one-press
rule keeps instead, so its class (inherited here) runs on the controller
without that rule (tests/native_layers.py; its product-core differences are
listed in tests/data/earlier_rules_on_product142.json).  Likewise the
TEST114 suite binds its goods on a step's own frame, which the TEST155
still-frame rule does not take, so its class here runs on the controller
without that rule (without_still_frame).  Procedural frames only; passing
this file is not iPhone acceptance.
"""
from copy import deepcopy
import os
import random
import unittest

from tests import test_native_closed_refresh081 as closed081
from tests import test_native_current_view114 as view114
from tests import test_native_goods113 as goods113
from tests import test_native_side_opening098 as side098
from tests import test_native_vantage_replan108 as vantage108
from tests import test_native_controller as fixture
from tests.native_layers import without_still_frame
from tests.native_layers import without_unsent_replan


def blend(source, noise, percent):
    """The integer blend of TEST081/TEST098 with ``percent`` noise."""
    out = deepcopy(source)
    out.signature = bytes(((100-percent)*a+percent*b+50)//100 for a, b in zip(source.signature, noise))
    return out


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_geometry_near_cells_and_all_protection_materials_bound_stone_scope',
    'test_original_horizons_current_hud_and_fifty_ms_preparation_remain_frozen',
    'test_product_direct_anchor_strict_proof_and_independent_current_prefix_are_required',
    'test_published_identity_source_and_old_refresh_scope_do_not_broaden')
class ProductClosedRefresh081Tests(closed081.NativeClosedRefresh081Tests):
    EARLIER_RULES_ONLY = False
    REPLACED = 'test_direct_anchor_strict_proof_and_independent_current_prefix_are_required'

    def test_product_direct_anchor_strict_proof_and_independent_current_prefix_are_required(self):
        for fault in ('unknown', 'moved', 'tween', 'wrong_prefix', 'unstable', 'overlap', 'transitive'):
            with self.subTest(fault=fault):
                self.fresh_engine(); anchor, old, retired, credit = self.retiring()
                changed = self.drift(anchor)
                if fault == 'unknown':
                    rng = random.Random(81081)
                    changed.signature = bytes(rng.randrange(20, 100) for _ in anchor.signature)
                elif fault in ('moved', 'tween'):
                    changed.signature = fixture.translated(anchor, 3, 9 if fault == 'moved' else 8).signature
                elif fault == 'transitive':
                    rng = random.Random(81081); noise = bytes(rng.randrange(20, 100) for _ in anchor.signature)
                    middle = blend(anchor, noise, 40)
                    changed.signature = blend(anchor, noise, 70).signature
                    self.assertEqual((2, 0, 0), self.motion(anchor, middle, 3))
                    self.assertEqual((2, 0, 0), self.motion(middle, changed, 3))
                    self.assertEqual((0, 0, 0), self.motion(anchor, changed, 3),
                                     'adjacent BLOCKED proofs do not establish original-anchor BLOCKED')
                    self.now += 4; self.observe_actual(self.scene(2, 2, middle, beat=True))
                    self.assertEqual(0, self.status().reason)
                previous = self.now; self.now += 4
                options = {'prefix': self.prefix-1} if fault == 'wrong_prefix' else \
                    {'stable': 0} if fault == 'unstable' else {'start': previous-1} if fault == 'overlap' else {}
                last = self.status().last_capture_id
                self.observe_actual(self.scene(2, 2, changed, beat=True), **options)
                if fault in ('wrong_prefix', 'unstable'):
                    self.assertEqual((0, last), (self.status().reason, self.status().last_capture_id))
                    self.assertNotEqual(4, self.tick()[1].kind)
                else:
                    self.assertEqual(17, self.status().reason)
                    self.assertNotEqual(4, self.tick()[1].kind)
                self.assertEqual(credit, self.credit())
                self.assertEqual(retired, bytes(next(row for row in self.events() if row.command.id == old.id)))


def product_fixed_new_anchor(self):
    _, latest, old, retired = self.trigger()
    rng = random.Random(98198); noise = bytes(rng.randrange(20, 100) for _ in latest.signature)
    middle, changed = blend(latest, noise, 40), blend(latest, noise, 70)
    self.assertEqual((2, 0, 0), self.motion(latest, middle, self.new_direction))
    self.assertEqual((2, 0, 0), self.motion(middle, changed, self.new_direction))
    self.assertEqual((0, 0, 0), self.motion(latest, changed, self.new_direction))
    self.now += 4; self.observe_actual(self.scene(2, 2, middle, beat=True))
    self.assertEqual(0, self.status().reason)
    self.now += 4; self.observe_actual(self.scene(2, 2, changed, beat=True))
    self.assertEqual(17, self.status().reason)
    self.assertNotEqual(4, self.tick()[1].kind)
    self.assertEqual(self.saved_credit, self.credit())
    self.assertEqual(retired, bytes(next(row for row in self.events() if row.command.id == old.id)))


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_original_ticket_and_recovery_horizons_cannot_be_extended',
    'test_trigger_rejects_extra_material_changes_gold_protection_goods_and_unsafe_floor')
class ProductSideOpening098Tests(side098.NativeSideOpening098Tests):
    EARLIER_RULES_ONLY = False
    REPLACED = 'test_fixed_new_anchor_cannot_be_replaced_by_transitive_zero_frames'
    test_product_fixed_new_anchor_cannot_be_replaced_by_transitive_zero_frames = product_fixed_new_anchor


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_frozen_original_deadlines_are_not_extended',
    'test_later_mode3_anchor_keeps_a_far_reading_but_not_a_near_or_structural_change',
    'test_old_full_decision_progress_once_and_session_count_cannot_be_bypassed',
    'test_only_one_remote_stone_loss_and_positive_route_opening_are_eligible')
class ProductVantageReplan108Tests(vantage108.NativeVantageReplan108Tests):
    EARLIER_RULES_ONLY = False
    REPLACED = 'test_nontransitive_zero_keeps_the_frozen_anchor'
    test_product_nontransitive_zero_keeps_the_frozen_anchor = product_fixed_new_anchor


@without_still_frame
class ProductCurrentView114Tests(view114.NativeCurrentView114Tests):
    EARLIER_RULES_ONLY = False
    REPLACED = 'test_two_pairwise_zeros_do_not_bridge_the_immutable_current_anchor'

    @classmethod
    def setUpClass(cls):
        # NECRO114_CURRENT_CORE selects another core for TEST114 itself; this
        # class always runs on the product navigation (its controller without
        # the TEST155 still-frame rule, see the module docstring).
        saved = os.environ.pop('NECRO114_CURRENT_CORE', None)
        try:
            super().setUpClass()
        finally:
            if saved is not None:
                os.environ['NECRO114_CURRENT_CORE'] = saved

    def test_product_two_pairwise_zeros_do_not_bridge_the_immutable_current_anchor(self):
        self.queue_current(); self.current_result()
        rng = random.Random(114440)
        # TEST150: noise with the anchor's own contrast (20..240), so that the
        # in-place rule also leaves the anchor-to-last pair UNKNOWN.
        other = bytes(rng.randrange(20, 240) for _ in self.current.signature)
        middle, later = deepcopy(self.current), deepcopy(self.current)
        middle.signature = bytes(round(a*.5+b*.5) for a, b in zip(self.current.signature, other))
        later.signature = bytes(round(a*.2+b*.8) for a, b in zip(self.current.signature, other))
        self.assertEqual((2, 0, 0), self.motion(self.current, middle))
        self.assertEqual((2, 0, 0), self.motion(middle, later))
        self.assertEqual((0, 0, 0), self.motion(self.current, later))
        job = self.q.cycle().job_id
        self.frame(middle); self.no_move_or_restart()
        self.frame(later); self.no_move_or_restart()
        self.frame(self.current); self.frame(self.current)
        self.assertEqual(job, self.q.cycle().job_id)
        self.no_move_or_restart(); self.assert_no_old_credit()


class ProductGoodsDataRetry113Tests(goods113.NativeGoodsDataRetry113Tests):
    EARLIER_RULES_ONLY = False
    REPLACED = 'test_two_pairwise_zeros_cannot_replace_direct_original_full_proof'

    @classmethod
    def setUpClass(cls):
        # NECRO113_GOODS_CORE selects another core for TEST113 itself; this
        # class always runs on the product core.
        saved = os.environ.pop('NECRO113_GOODS_CORE', None)
        try:
            super().setUpClass()
        finally:
            if saved is not None:
                os.environ['NECRO113_GOODS_CORE'] = saved

    def test_product_two_pairwise_zeros_cannot_replace_direct_original_full_proof(self):
        rng = random.Random(113440)
        # TEST150: noise with the anchor's own contrast (20..240), so that the
        # in-place rule also leaves the anchor-to-last pair UNKNOWN.
        other = bytes(rng.randrange(20, 240) for _ in self.source.signature)
        middle, later = deepcopy(self.source), deepcopy(self.source)
        middle.signature = bytes(round(a*.5+b*.5) for a, b in zip(self.source.signature, other))
        later.signature = bytes(round(a*.2+b*.8) for a, b in zip(self.source.signature, other))
        scenes = [self.h.scene(2, 2, value, beat=True) for value in (self.source, middle, later)]
        for first, second, expected in ((0, 1, 2), (1, 2, 2), (0, 2, 0)):
            result = goods113.Motion()
            self.assertEqual(1, self.lib.ng2_motion(goods113.C.byref(scenes[first]),
                                                  goods113.C.byref(scenes[second]), 1, goods113.C.byref(result)))
            self.assertEqual((expected, 0, 0), (result.kind, result.dx, result.dy),
                             'the procedural example must expose zero non-transitivity')
        self.initial_unknown()
        self.waiting()
        self.frame(middle)
        fresh = self.q.cycle()
        self.commit(self.producer(middle, unknown=True))
        self.frame(later)
        self.assertEqual((fresh.job_id, 0), (self.q.cycle().job_id, self.q.cycle().pending),
                         'the latest pairwise zero cannot replace direct original FULL proof')
        self.no_direction_or_restart()
        self.immutable_parent(self.root)


PRODUCT_SUITES = (ProductClosedRefresh081Tests, ProductSideOpening098Tests,
                  ProductVantageReplan108Tests, ProductCurrentView114Tests,
                  ProductGoodsDataRetry113Tests)


def load_tests(loader, standard_tests, pattern):
    suite = unittest.TestSuite()
    for case in PRODUCT_SUITES:
        names = loader.getTestCaseNames(case)
        if case.REPLACED not in names:
            raise AssertionError('%s no longer has %s' % (case.__name__, case.REPLACED))
        suite.addTests(case(name) for name in names if name != case.REPLACED)
    return suite


if __name__ == '__main__':
    unittest.main()
