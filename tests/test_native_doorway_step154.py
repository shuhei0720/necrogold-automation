"""TEST154 fix b (TEST153 lap 3, 987ee76b): enter an opened door, classify inside.

On the device the iron shop door opened (beat N), the goods row was PARTIAL
and the observation released the step into the doorway for beat N+2, the
earliest beat after the classification and the input lead. Just before that
step was sent, a far wall cell read differently; the changed partial view
asked for a new classification, which latched the goods and withdrew the
step. The next step came one beat later and the iron door had closed (an
iron door closes when it is not entered; the user, 2026-12-15).

Rule (user approved 2026-12-15/17, wooden doors too): after an acknowledged
door opening, while the credited step into that doorway has not been sent,
a still view (strict zero image motion against the classified source) with
the same decision keeps the step even when the partial view changed; the
goods are classified again after entering. A view that moved, another
decision, a FULL row (classified at once, as before) or a step that is not
into a just-opened door keeps the earlier behaviour.

The opening is TEST097's procedural UP entrance; these are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_partial_entry097 as entry
from tests.native_layers import without_still_frame
from tests.native_layers import without_unsent_replan


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_review_a_moved_picture_or_another_decision_is_not_kept')
@without_still_frame
class NativeDoorwayStep154Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry.NativePartialEntry097Tests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        entry.NativePartialEntry097Tests.tearDownClass()

    def setUp(self):
        self.p = entry.NativePartialEntry097Tests(methodName='runTest')
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.h, self.q = self.p.h, self.p.q

    def released(self, opened=True):
        """The observation released its credited step (not yet issued)."""
        terrain, _ = self.p.pending(opened=opened, extra={(-2, 4): 'stone'})
        original = self.q.cycle()
        changed = deepcopy(terrain)
        changed.tiles[(-2, 4)] = 'dirt'
        self.p.observe(changed)
        if opened:
            self.p.continued(original)
        else:
            current = self.q.cycle()
            self.assertEqual((0, 0, original.job_id), (current.state, self.h.status().reason,
                                                       current.job_id))
        return changed, original

    @staticmethod
    def new_wall(terrain):
        """A far wall newly read as GOLD: a changed partial view."""
        later = deepcopy(terrain)
        later.tiles[(5, -3)] = 'gold'
        return later

    def kept(self, command, original):
        self.assertEqual((command.id, 1), (self.h.status().current_command_id,
                                           self.h.status().input_state),
            'the step into the opened door stays issued')
        self.assertEqual((0, 0), (self.h.events()[-1].outcome, self.h.status().reason))
        self.assertEqual(original.job_id, self.q.cycle().job_id, 'no new classification yet')
        self.h.ack(command)
        self.assertEqual((3, 1), (self.h.status().inputs, self.h.status().moves))

    def test_lap3_a_changed_view_keeps_the_issued_doorway_step(self):
        changed, original = self.released()
        command = self.h.next_move(changed)
        self.assertEqual(3, command.direction)
        self.p.observe(self.new_wall(changed))
        self.kept(command, original)

    def test_a_changed_view_before_the_step_is_issued_does_not_delay_it(self):
        changed, original = self.released()
        later = self.new_wall(changed)
        self.p.observe(later)
        self.assertEqual(original.job_id, self.q.cycle().job_id)
        command = self.h.next_move(later)
        self.assertEqual(3, command.direction)
        self.kept(command, original)

    def test_without_an_opening_a_changed_view_is_classified_again(self):
        changed, original = self.released(opened=False)
        command = self.h.next_move(changed)
        self.p.observe(self.new_wall(changed))
        self.assertEqual(original.job_id + 1, self.q.cycle().job_id)
        self.assertNotEqual(0, self.h.events()[-1].outcome, 'the step is withdrawn')

    def test_a_moved_view_still_withdraws_the_step(self):
        changed, _ = self.released()
        command = self.h.next_move(changed)
        self.p.observe(native.translated(self.new_wall(changed), 3))
        self.assertTrue(self.h.events()[-1].outcome or self.h.status().reason,
            'a view that moved is no still view')
        self.assertNotEqual((command.id, 1), (self.h.status().current_command_id,
                                              self.h.status().input_state))

    def moved_picture(self, terrain):
        """Only the picture moved one tile (TEST097's 'motion' fault); the
        tiles read as before, so the route and the partial view agree."""
        later = self.new_wall(terrain)
        later.signature = native.translated(terrain, 3).signature
        return later

    def other_decision(self, terrain):
        """The opened door's left GOLD reads FLOOR beside a FLOOR: the route
        makes another decision that is still a valid partial step."""
        later = self.new_wall(terrain)
        later.tiles.update({(-1, 0): 'floor', (-1, -1): 'floor'})
        return later

    def test_review_a_moved_picture_or_another_decision_is_not_kept(self):
        """Review P1-2: the still camera and the same decision are the
        rule's own guards, before the step is issued and after."""
        for view in ('moved_picture', 'other_decision'):
            for stage in ('reserved', 'issued'):
                with self.subTest(view=view, stage=stage):
                    self.setUp()
                    changed, _ = self.released()
                    if stage == 'issued':
                        self.h.next_move(changed)
                    self.p.observe(getattr(self, view)(changed))
                    self.assertEqual((0, 0, 17), (self.h.status().current_command_id,
                                                  self.h.status().input_state, self.h.status().reason))

    def test_a_full_row_is_classified_at_once(self):
        changed, original = self.released()
        self.h.next_move(changed)
        full = self.new_wall(changed)
        full.goods = 'visible'
        self.p.observe(full)
        self.assertNotEqual(0, self.h.events()[-1].outcome)
        self.assertNotEqual(original.job_id, self.q.cycle().job_id)


if __name__ == '__main__':
    unittest.main()
