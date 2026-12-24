"""TEST167: what the two new rules change in the earlier rules' tests.

FR-167-DOORWAY-EMPTY: an empty goods judgement at a just-opened door releases
the step into the door in every direction.  Tests of the earlier rule for a
door above (TEST097's framing step) show that rule's own picture by the stop
of a view without it, so they run on a copy without the new rule
(``without_doorway_empty``, tests/native_layers.py).  The listed cases are
all a door that was really opened in the step's direction and a judgement
that read nothing: no item, an item or a protected cell where that picture
does not expect one, or a newly shown item judged empty.  Not in the list,
and so still held by the product: a candidate, a target, a changed item.

FR-167-FAR-GOLD-GAP: gold in sight that lies in no cell is the outside
evidence of a wall gap.  The one test of TEST142's guard (the gap rule needs
a clear gold state) runs on a copy without the rule
(``without_far_gold_gap``); only that guard differs, and every other
refusal of the test holds on the product as well.

As in test_native_doorway_wait_earlier164, each layered test runs on the
product too, and only the cases listed here may differ.
"""
import importlib
from pathlib import Path
import re
import unittest

from tests import test_native_doorway_wait_earlier164 as wait

# decorator: (mark, {module: {test: the cases (subTest descriptions) the rule changes; '' is the test itself}})
RULES = {
    'without_doorway_empty': ('WITHOUT_DOORWAY_EMPTY', {
        'test_native_device_stops140': {
            'test_test097_witness_and_fringe_refusals_hold_through_an_independent_frame': {
                "(fault='no_item')", "(fault='unprotected_item')", "(fault='low_item')",
                "(fault='low_protection')", "(fault='fringe_left')", "(fault='fringe_right')"},
            'test_unexplained_low_or_changed_offset_rows_stay_held': {
                "(fault='unexplained')", "(fault='low_item')", "(fault='low_protection')",
                "(fault='low_exact_item')"}},
        'test_native_partial_rebind100': {
            'test_new_candidate_or_unsafe_unknown_is_held_without_movement_or_restart': {'(outcome=0)'}},
    }),
    'without_far_gold_gap': ('WITHOUT_FAR_GOLD_GAP', {
        'test_native_passage_rule142': {
            'test_protection_gold_goods_or_an_unknown_gold_state_stop_the_rule': {''}},
    }),
}


class EarlierRulesWithTheRulesOfTEST167Tests(unittest.TestCase):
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
        setattr(EarlierRulesWithTheRulesOfTEST167Tests,
                'test_only_the_listed_cases_differ_in_%s_%s' % (_name[len('test_native_'):], _decorator),
                _module_test(_decorator, _name))


if __name__ == '__main__':
    unittest.main()
