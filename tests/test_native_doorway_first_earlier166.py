"""TEST166: what the doorway step before the wait changes in the earlier rules' tests.

FR-154-DOORWAY-STEP, third place: below a just-opened door the step goes
first, and the wait for the judged view is left for the views its relation
refuses.  Tests of earlier partial-goods rules show their own guard by that
wait, so they run on a copy without the rule (``without_doorway_first``,
tests/native_layers.py).  As test_native_doorway_wait_earlier164 does for the
second place, this module runs each of them on the product and allows only the
cases listed here to differ: always a still view below the opened door with
the same step, where cells other than the destination read differently: a
wall (GOLD of the shop too), the floor beside the player, the row above the
step, an item or a protected cell.  A module that carries the layer of the
second place as well is compared without both, so its list holds what either
place changes.  Not in the list, and so still refused by the product: a door
that was not opened or was opened the other way, a destination that is no
floor, another decision, a moved picture, a candidate or a target.
"""
import importlib
from pathlib import Path
import re
import unittest

from tests import test_native_doorway_wait_earlier164 as wait

MARK = 'WITHOUT_DOORWAY_FIRST'

# module: {test: the cases (subTest descriptions) that the rule changes; '' is the test itself}
CHANGED = {
    'test_native_doorway_wait164': {
        'test_a_change_that_can_be_waited_for_is_waited_for_first': {
            "(beside_the_step='unknown')", "(beside_the_step='stone')"}},
    'test_native_hold_flicker148': {
        'test_near_changes_the_static_relation_refuses_still_refuse_the_new_classification': {
            "(case='near_floor')", "(case='near_unknown')"}},
    'test_native_partial_entry097': {
        'test_shield_permission_requires_actual_same_direction_opening_and_unchanged_gold': {
            "(fault='forward_axis')", "(fault='other_near')"},
        'test_nearby_or_protected_material_and_other_stone_destinations_are_not_quiet': {
            "(point=(1, -2), old='dirt', new='%s', protected=False)" % new
            for new in ('unknown', 'stone', 'gold', 'door', 'item')} | {
            "(point=(1, -2), old='dirt', new='floor', protected=True)",
            "(point=(1, 0), old='stone', new='dirt', protected=False)",
            "(point=(0, -2), old='stone', new='dirt', protected=False)",
            "(point=(8, 3), old='stone', new='item', protected=False)",
            "(point=(8, 3), old='stone', new='dirt', protected=True)"}},
    'test_native_partial_still_view154': {
        'test_TEST154_a_lost_gold_the_destination_or_gold_outside_the_shop_still_stops': {
            "(changes={(1, -3): 'door'})", "(changes={(-1, 0): 'dirt'})"},
        'test_TEST154_without_a_side_wall_there_is_no_partial_shop': {''},
        'test_review_a_door_bracket_gold_is_not_a_side_wall': {''},
        'test_review_the_partial_box_refuses_what_the_full_box_refuses': {
            "(extra={(-3, -3): 'gold'})", "(extra={(-2, -3): 'gold'})", "(extra={(-6, -5): 'gold'})"}},
    'test_native_still_neighbour160': {
        'test_TEST160_protection_with_no_item_beside_it_on_screen_still_stops': {''},
        'test_TEST160_an_item_cell_or_structure_in_the_halo_still_stops': {
            "(changes={(-1, -4): 'unknown'})", "(changes={(-1, -4): 'dirt'})", "(changes={(-1, -5): 'door'})"}},
}


class EarlierRulesWithTheDoorwayFirst166Tests(unittest.TestCase):
    maxDiff = None
    cases = wait.EarlierRulesWithTheDoorwayWait164Tests.cases
    changed = wait.EarlierRulesWithTheDoorwayWait164Tests.changed

    def test_the_list_names_every_module_that_uses_the_layer(self):
        users = {path.stem for path in Path(__file__).resolve().parent.glob('test_*.py')
                 if re.search(r'^@without_doorway_first', path.read_text(encoding='utf-8'), re.M)}
        self.assertEqual(set(CHANGED), users)


def _module_test(name):
    def test(self):
        self.assertEqual(CHANGED[name], self.changed(importlib.import_module('tests.'+name),
                                                     MARK, (MARK, wait.MARK)))
    test.__doc__ = 'Only the listed cases of %s differ with the rule.' % name
    return test


for _name in CHANGED:
    setattr(EarlierRulesWithTheDoorwayFirst166Tests,
            'test_only_the_listed_cases_differ_in_'+_name[len('test_native_'):], _module_test(_name))


if __name__ == '__main__':
    unittest.main()
