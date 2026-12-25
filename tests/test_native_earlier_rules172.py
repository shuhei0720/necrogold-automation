"""TEST172: what the three new rules change in the earlier rules' tests.

FR-172-EMPTY-WALK: an empty judgement of a goods view that is partly in sight
takes the ordinary next step wherever it happens.  TEST167 released that step
only at a just-opened door; its two tests of that limit (no step without an
opening, none from inside the doorway) run on a copy without the new rule
(``without_empty_walk``, tests/native_layers.py).

FR-172-RETAKE-WORKER-TIME: the retake of a late judgement of goods in full
view is bound by the worker's time and the parent, not by 150 ms from its
own picture.  The two tests that state the 150 ms for a retake run on a copy
without the rule (``without_retake_worker_time``); every other assertion of
them holds on the product as well.

FR-172-FIRST-VIEW-LIMIT: a first view held for one reason for the
state-transition limit ends there.  The one case that waits the whole sync
budget on gold that stays uncertain runs on a copy without the rule
(``without_first_view_limit``).

As in test_native_earlier_rules167, each layered test runs on the product
too, and only the cases listed here may differ.
"""
import importlib
from pathlib import Path
import re
import unittest

from tests import test_native_doorway_wait_earlier164 as wait

FAULTS = {"(fault='no_open')", "(fault='wrong_axis')", "(fault='away')", "(fault='unknown_next')",
          "(fault='hud_partial')"}

# decorator: (mark, {module: {test: the cases (subTest descriptions) the rule changes; '' is the test itself}})
RULES = {
    'without_empty_walk': ('WITHOUT_EMPTY_WALK', {
        'test_native_doorway_empty167': {
            'test_without_an_opening_an_empty_judgement_releases_nothing': {
                "(door='down')", "(door='left')", "(door='right')", "(door='up')"},
            'test_a_second_empty_judgement_from_inside_ends_undecided_without_another_step': {
                "(door='down')", "(door='left')", "(door='up')"}},
    }),
    'without_retake_worker_time': ('WITHOUT_RETAKE_WORKER_TIME', {
        'test_native_full_framing101': {
            'test_real_opening_axis_known_floor_protection_and_safe_potential_roi_are_required': FAULTS},
        'test_native_goods113': {
            'test_safe_full_unknown_waits_for_new_normal_negative_without_any_input': {''}},
    }),
    'without_first_view_limit': ('WITHOUT_FIRST_VIEW_LIMIT', {
        'test_native_view074': {
            'test_initial_wait_retains_original_sync_session_and_unknown_input_limits': {"(fault='uncertain_sync')"}},
    }),
}


class EarlierRulesWithTheRulesOfTEST172Tests(unittest.TestCase):
    maxDiff = None
    cases = wait.EarlierRulesWithTheDoorwayWait164Tests.cases
    changed = wait.EarlierRulesWithTheDoorwayWait164Tests.changed

    def test_the_lists_name_every_module_that_uses_a_layer(self):
        for decorator, (_, modules) in RULES.items():
            users = {path.stem for path in Path(__file__).resolve().parent.glob('test_*.py')
                     if re.search(r'^@%s\b' % decorator, path.read_text(encoding='utf-8'), re.M)}
            self.assertEqual(set(modules), users, decorator)


def _module_test(decorator, name):
    def test(self):
        mark, modules = RULES[decorator]
        self.assertEqual(modules[name], self.changed(importlib.import_module('tests.'+name), mark, (mark,)))
    test.__doc__ = 'Only the listed cases of %s differ with the rule (%s).' % (name, decorator)
    return test


for _decorator, (_, _modules) in RULES.items():
    for _name in _modules:
        setattr(EarlierRulesWithTheRulesOfTEST172Tests,
                'test_only_the_listed_cases_differ_in_%s_%s' % (_name[len('test_native_'):], _decorator),
                _module_test(_decorator, _name))


if __name__ == '__main__':
    unittest.main()
