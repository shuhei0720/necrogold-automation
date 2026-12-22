"""TEST141 stop A: a refined passage ticket whose current frame only drifts in lighting.

Device run 370077dc (TEST141 lap 1, run 1): after two LEFT units the UP
passage tickets were retired before sending, and the run stopped at capture
84 with `screen`. Anchor 81 -> current 84 stayed UNKNOWN only because of
lighting drift: every terrain label was equal, and 83 -> 84 was a strict zero.
TEST124 retired a same-direction refined ticket into independent DATA only
when the remote material changed both DIRT->FLOOR and DIRT->STONE.

A label-equal pair may now retire as well. A one-sided material change is
still refused, and a current frame without its own direct zero still stops.
The inherited TEST124 cases run in their own module and are not changed.
Procedural scenes only; passing this file is not iPhone acceptance.
"""
import random
import unittest

from tests import test_native_refined_data124 as refined
from tests.native_layers import without_unsent_replan


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST141_one_sided_material_change_still_stops')
class NativeRefinedLighting141Tests(refined.NativeRefinedData124Tests):
    CURRENT = 'mixed'

    def refined_chain(self):
        anchor, source, current, old, fresh, same = super().refined_chain()
        if self.CURRENT == 'mixed':
            return anchor, source, current, old, fresh, same
        # Undo TEST124's remote materials: the 370077dc labels did not change.
        current.tiles[(4, 0)] = source.tiles[(4, 0)]
        current.tiles[(1, 2)] = source.tiles[(1, 2)]
        if self.CURRENT == 'floor_only':
            current.tiles[(1, 2)] = 'floor'
        self.assertEqual(('dirt', 'dirt' if self.CURRENT == 'labels' else 'floor'),
                         (current.tiles[(4, 0)], current.tiles[(1, 2)]))
        self.assertEqual((0, 0, 0), self.motion(anchor, current), 'the immutable source stays UNKNOWN')
        self.assertEqual((2, 0, 0), self.motion(source, current), 'only the current source has direct zero')
        self.assertEqual(self.choice(source), self.choice(current))
        return anchor, source, current, old, fresh, same

    def test_TEST141_label_unchanged_lighting_drift_retires_ticket_and_earns_one_normal_unit(self):
        self.CURRENT = 'labels'
        current, old = self.enter_data()
        self.ready_pair(current)
        self.confirm_next_unit(current, old)

    def test_TEST141_label_unchanged_drift_without_current_zero_still_stops(self):
        self.CURRENT = 'labels'
        _anchor, source, current, _old, _fresh, same = self.refined_chain()
        noise = random.Random(141141)
        current.signature = bytes(noise.randrange(20, 100) for _ in current.signature)
        self.assertEqual(0, self.motion(source, current)[0], 'no direct current zero')
        self.now += 2
        self.observe(current)
        self.assertEqual(17, self.status().reason)
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        retired = next(event for event in self.events() if event.command.id == same.id)
        self.assertEqual(0, retired.begin_ns)

    def test_TEST141_one_sided_material_change_still_stops(self):
        self.CURRENT = 'floor_only'
        _anchor, _source, current, _old, _fresh, same = self.refined_chain()
        self.now += 2
        self.observe(current)
        self.assertEqual(17, self.status().reason,
                         'a material change still needs both remote DIRT->FLOOR and DIRT->STONE')
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        retired = next(event for event in self.events() if event.command.id == same.id)
        self.assertEqual(0, retired.begin_ns)


# Only the TEST141 cases run here; the inherited TEST124 cases run in their own module.
for _name in [n for n in dir(refined.NativeRefinedData124Tests) if n.startswith('test_')]:
    setattr(NativeRefinedLighting141Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
