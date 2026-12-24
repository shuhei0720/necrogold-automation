"""TEST166 (TEST165 fcc9ed37): the doorway step goes before the wait for the judged view.

FR-154-DOORWAY-STEP (the user, 2026-12-15 and 2026-12-17): after a door was
opened, the step into the doorway follows the door and the ground, not the
reading of the goods.  TEST164 used the rule in the judgement wait only where
TEST162's wait for the judged view had refused.  On the device two floors of
the opened shop, beside the doorway, became readable just after the judged
picture and stayed readable.  The view that was waited for never came back,
and the run ended with ``late`` after 2.55 s, three goods in plain view.

The wait is for a step whose view matters.  Below a just-opened door the
step's own relation (a still picture, the same decision, the opened door)
already holds, so it is released at once.  Without the opening the wait of
TEST162 stays, and a picture that moved or another decision releases nothing.

The opening is the generated TEST097 entrance of
tests/test_native_doorway_wait164.py on the product controller.
"""
from copy import deepcopy
import unittest

from tests import test_native_doorway_wait164 as wait

OBSERVE_MORE, SEARCH = wait.OBSERVE_MORE, wait.SEARCH
DARK = ((1, -2), (1, -3))  # the received form: two floors beside the doorway, not read at first


class NativeDoorwayFirst166Tests(wait.NativeDoorwayWait164Tests):
    def dark_and_lit(self):
        """The judged view without the two floors, and the view after they lit up."""
        terrain, original = self.waiting(without=DARK)
        self.assertFalse(set(DARK) & set(terrain.tiles))
        later = deepcopy(terrain)
        later.tiles.update({cell: 'floor' for cell in DARK})
        return terrain, later, original

    def test_TEST166_floors_beside_the_doorway_that_light_up_for_good_do_not_hold_the_step(self):
        _, later, original = self.dark_and_lit()
        self.observe(later)
        self.released(later, original)

    def test_TEST166_any_still_change_beside_the_doorway_releases_the_step_at_once(self):
        for reading in (None, 'stone', 'floor'):
            with self.subTest(beside_the_step=reading):
                self.setUp()
                terrain, original = self.waiting()
                later = deepcopy(terrain)
                del later.tiles[(1, -2)]
                if reading:
                    later.tiles[(1, -2)] = reading
                self.observe(later)
                self.released(later, original)

    def test_TEST166_without_an_opening_the_changed_view_is_still_waited_for(self):
        terrain, original = self.waiting(opened=False)
        later = deepcopy(terrain)
        later.tiles[(1, -2)] = 'stone'
        self.observe(later)
        self.assertEqual((OBSERVE_MORE, original.job_id, 0),
                         (self.q.cycle().state, self.q.cycle().job_id, self.h.status().terminal))
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind == 4)

    def test_TEST166_a_moved_picture_or_another_decision_beside_a_change_releases_nothing(self):
        for view in ('moved_picture', 'other_decision'):
            with self.subTest(view=view):
                self.setUp()
                _, later, original = self.dark_and_lit()
                self.observe(getattr(self, view)(later))
                self.assertFalse(self.q.cycle().state == SEARCH and self.q.cycle().job_id == original.job_id
                                 and not self.h.status().reason)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4)


# Only the TEST166 cases run here; the TEST164 cases run in their own module.
for _name in [n for n in dir(wait.NativeDoorwayWait164Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST166'):
        setattr(NativeDoorwayFirst166Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
