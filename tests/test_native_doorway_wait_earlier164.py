"""TEST164: what the doorway step at the judgement wait changes in the earlier rules' tests.

FR-154-DOORWAY-STEP, second place: below a just-opened door the step goes on
where the judgement wait used to end the run.  Tests of earlier
partial-goods rules show their own guard by exactly that stop, so they run on
a copy without the rule (``without_doorway_wait``, tests/native_layers.py).
Such a test also holds cases that must not change: a candidate, a target, a
deadline, a cancel, another owner, a moved picture, another decision, a door
that was not opened.  This module runs each of them with the rule as well,
its other layers kept, and allows only the cases listed here to differ.

Every listed case is a still view below the opened door with the same step
where only the goods, their protection or the row above the step read
differently.  A case that newly differs, or a listed case that no longer
does, fails here so that someone looks at it before the list is changed.
"""
import importlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).stem
MARK = 'WITHOUT_DOORWAY_WAIT'

# module: {test: the cases (subTest descriptions) that the rule changes; '' is the test itself}
CHANGED = {
    'test_native_device_stops140': {
        'test_other_rows_materials_protection_and_unsafe_results_keep_the_old_stop': {"(case='protected')"}},
    'test_native_hold_flicker148': {
        'test_the_shield_needs_its_gold_and_the_goods_stay_exact': {"(fault='item')", "(fault='protection')"}},
    'test_native_partial_continuation125': {
        'test_contraction_keeps_support_lower_goods_masks_and_material_boundaries': {
            "(fault='source_rail')", "(fault='current_rail')", "(fault='lower_item')", "(fault='new_item')",
            "(fault='mask_loss')", "(fault='mask_growth')", "(fault='margin_material')",
            "(fault='unsupported_gold')"},
        # An unclear word was never a stop: on an unchanged view the same step already went on.
        'test_release_prefix_candidate_word_deadline_and_owner_still_bound_both': {"(empty=False, fault='word')"},
        'test_remote_permission_does_not_add_unknown_dirt_stone_or_local_floor': {
            "(empty=False, point=(7, 4), material='floor', protected=True)"}},
    'test_native_partial_entry097': {
        'test_nearby_or_protected_material_and_other_stone_destinations_are_not_quiet': {
            "(point=(1, -2), old='dirt', new='item', protected=False)",
            "(point=(8, 3), old='stone', new='item', protected=False)",
            "(point=(8, 3), old='stone', new='dirt', protected=True)",
            "(point=(1, -2), old='dirt', new='floor', protected=True)"},
        'test_partial_relation_still_requires_same_decision_and_independent_strict_zero': {"(fault='protected')"}},
    'test_native_partial_reacquire098': {
        'test_floor_loss_does_not_expand_unopened_wrong_direction_near_or_protected_authority': {
            "(fault='protected')", "(fault='item')"}},
    'test_native_partial_rebind100': {
        'test_reveal_requires_old_items_protection_and_remote_envelope': {
            "(fault='old_item')", "(fault='old_protection')", "(fault='extra_protection')",
            "(fault='other_material')"},
        'test_safe_new_result_uses_old_horizon_and_one_rebind_per_stationary_episode': {''}},
    'test_native_partial_refresh104': {
        'test_far_refresh_does_not_consume_or_restore_old_exposed_item_once_allowance': {''}},
    'test_native_partial_remote109': {
        'test_nearby_material_and_each_protected_role_cannot_use_remote_palette': {
            "(fault='item')", "(fault='protection')", "(fault='new_item')"}},
    'test_native_still_neighbour160': {
        'test_TEST160_an_item_cell_or_structure_in_the_halo_still_stops': {
            "(changes={(-1, -4): 'unknown'})", "(changes={(-1, -4): 'dirt'})"}},
    'test_native_unsent_replan162': {
        'test_changed_goods_evidence_or_a_moved_picture_ends_the_observation_as_before': {
            "(fault='item lost')", "(fault='protection gained')"}},
}


class Cases(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.failing, self.broken = set(), []

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.failing.add(subtest._subDescription())
            if not issubclass(err[0], test.failureException):
                self.broken.append((subtest.id(), repr(err[1])))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.failing.add('')

    def addError(self, test, err):
        super().addError(test, err)
        self.broken.append((str(test), repr(err[1])))


class EarlierRulesWithTheDoorwayWait164Tests(unittest.TestCase):
    maxDiff = None

    def cases(self, cls, name):
        """The failing cases of one test; anything but a failed assertion is a broken set-up."""
        result = Cases()
        cls(name).run(result)
        self.assertEqual(([], 1, []), (result.broken, result.testsRun, result.skipped), (cls.__name__, name))
        return result.failing

    def changed(self, module):
        """{test: the cases whose outcome differs when the rule is on}, over the module's own classes."""
        found = {}
        for cls in list(vars(module).values()):
            if not (isinstance(cls, type) and issubclass(cls, unittest.TestCase)
                    and cls.__module__ == module.__name__):
                continue
            names = [n for n in sorted(getattr(cls, MARK+'_TESTS', ())) if callable(getattr(cls, n, None))]
            if not names:
                continue
            # The twin mark makes the decorator run the test as it is: with the rule.
            product = type(cls.__name__, (cls,), {'__module__': cls.__module__, MARK+'_TWIN': True})
            cls.setUpClass()
            try:
                product.setUpClass()
                try:
                    for name in names:
                        self.assertNotIn(name, found)
                        found[name] = self.cases(product, name) ^ self.cases(cls, name)
                finally:
                    product.tearDownClass()
            finally:
                cls.tearDownClass()
        return found

    def test_the_list_names_every_module_that_uses_the_layer(self):
        users = {path.stem for path in (ROOT/'tests').glob('test_*.py')
                 if re.search(r'^@without_doorway_wait', path.read_text(encoding='utf-8'), re.M)}
        self.assertEqual(set(CHANGED), users)


def _module_test(name):
    def test(self):
        self.assertEqual(CHANGED[name], self.changed(importlib.import_module('tests.'+name)))
    test.__doc__ = 'Only the listed cases of %s differ with the rule.' % name
    return test


for _name in CHANGED:
    setattr(EarlierRulesWithTheDoorwayWait164Tests,
            'test_only_the_listed_cases_differ_in_'+_name[len('test_native_'):], _module_test(_name))


if __name__ == '__main__':
    unittest.main()
