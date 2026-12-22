"""TEST159: a running re-look compares its anchor by the one still-view rule.

TEST158 lap 2 (run f317c1db, call 693): a one-frame misreading of the dark
floor beside the player chose a step back; the next frame read it as floor,
the unsent step was withdrawn and a re-look of the new route began (mode 3,
a side opening with one far STONE).  Three frames later a far wall read
STONE instead of DIRT and the re-look, which demanded an exact match with
its anchor, stopped with `screen` (FR-158-REFRESH-STILL-VIEW).  Every other
place that waits while the player stands still compares two views by the
TEST149 rule (FR-149-STILL-VIEW): protection unchanged, nothing changed in
the 3x3 of the player and of the destination, elsewhere only UNKNOWN, FLOOR,
DIRT and STONE readings.  The re-look now does the same; the same choice and
zero image motion still hold.

Public C calls on procedural terrain and signatures (the TEST111 composite
side opening); not a replay of the phone's frames.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_side_opening098 as side
from tests import test_native_unissued111 as composite
from tests.native_layers import without_unsent_replan


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_near_structure_protection_and_motion_still_stop_the_relook')
class NativeRefreshStillView159Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        side.NativeSideOpening098Tests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        side.NativeSideOpening098Tests.tearDownClass.__func__(cls)

    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'motion_wait', 'ack', 'fit', 'next_move', 'publish_procedural_candidate',
                  'fresh_engine', 'recovery', 'recovery_samples', 'all_public_bytes',
                  'reject_old_callbacks_without_mutation', 'observed_result', 'credit',
                  'choice', 'motion', 'preparation_epoch', 'trigger'):
        locals()[_name] = getattr(side.NativeSideOpening098Tests, _name)
    armed = composite.NativeCompositeUnissued111Tests.armed

    def relook(self, turns, side_sign):
        """Start the mode-3 re-look of TEST111 and return its fixed anchor."""
        _, latest, old, retired = self.trigger(turns, side_sign)
        return latest, old, retired

    def far(self):
        # Outside the 3x3 of the player and of the new destination in every
        # orientation, and inside the 23x10 view.
        return self.rotate(-3, 3)

    def test_far_readings_keep_the_relook_and_issue_the_new_route(self):
        for turns in range(4):
            for side_sign in (-1, 1):
                for reading in ('remote_back_to_dirt', 'remote_unknown', 'far_new_stone', 'far_new_dirt',
                                'both'):
                    with self.subTest(turns=turns, side=side_sign, reading=reading):
                        self.fresh_engine()
                        anchor, old, retired = self.relook(turns, side_sign)
                        later = deepcopy(anchor)
                        if reading in ('remote_back_to_dirt', 'both'):
                            later.tiles[self.remote] = 'dirt'
                        if reading in ('far_new_stone', 'both'):
                            later.tiles[self.far()] = 'stone'
                        if reading == 'far_new_dirt':
                            later.tiles[self.far()] = 'dirt'
                        if reading == 'remote_unknown':
                            del later.tiles[self.remote]
                        self.assertEqual(self.choice(anchor), self.choice(later))
                        self.assertEqual((2, 0, 0), self.motion(anchor, later, self.new_direction))
                        self.now += 20_000_000
                        self.observe_actual(self.scene(2, 2, later, beat=True))
                        self.assertEqual((0, 0, self.saved_credit),
                            (self.status().reason, self.status().terminal, self.credit()),
                            'a far reading is no stop for a running re-look (TEST149 rule)')
                        new = self.next_move(later)
                        self.assertEqual((self.new_direction, 4), (new.direction, new.kind))
                        self.assertGreater(new.id, old.id)
                        self.assertGreater(new.target_ns, old.target_ns)
                        self.assertEqual(old.ordinal, new.ordinal)
                        self.assertGreaterEqual(new.not_before_ns-self.now, 50_000_000)
                        self.assertEqual(retired, bytes(next(
                            row for row in self.events() if row.command.id == old.id)))
                        self.reject_old_callbacks_without_mutation(old)
                        self.ack(new)
                        self.assertEqual((2, 1), (self.status().inputs, self.status().moves),
                                         'ACK is not displacement')
                        self.observed_result(new, fixture.translated(later, new.direction))
                        self.assertEqual((0, 2, 2), (self.status().reason,
                            self.status().inputs, self.status().moves))

    def test_near_structure_protection_and_motion_still_stop_the_relook(self):
        for fault in ('near_player', 'near_destination', 'destination', 'far_door', 'far_gold',
                      'far_item', 'far_protected', 'moved'):
            with self.subTest(fault=fault):
                self.fresh_engine()
                anchor, old, retired = self.relook(0, -1)
                later = deepcopy(anchor)
                later.tiles[self.far()] = 'stone'
                if fault == 'near_player':
                    later.tiles[self.rotate(1, 1)] = 'stone'
                elif fault == 'near_destination':
                    later.tiles[self.rotate(-2, 1)] = 'stone'
                elif fault == 'destination':
                    later.tiles[self.opening] = 'dirt'
                elif fault in ('far_door', 'far_gold', 'far_item'):
                    later.tiles[self.far()] = fault[4:]
                elif fault == 'far_protected':
                    later.protected.add(self.far())
                elif fault == 'moved':
                    later.signature = fixture.translated(anchor, self.new_direction, 9).signature
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, later, beat=True))
                self.assertEqual(17, self.status().reason)
                self.assertNotEqual(4, self.tick()[1].kind)
                self.assertEqual(self.saved_credit, self.credit())
                self.assertEqual(retired, bytes(next(
                    row for row in self.events() if row.command.id == old.id)))
                self.reject_old_callbacks_without_mutation(old)


if __name__ == '__main__':
    unittest.main()
