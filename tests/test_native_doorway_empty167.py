"""TEST167 (TEST166 de13aed2): an empty goods judgement at a just-opened door steps into the doorway.

FR-154-DOORWAY-STEP (the user, 2026-12-15 and 2026-12-17): after a door was
opened, the step into the doorway follows the door and the ground, not the
reading of the goods; the goods are judged again from inside.  An iron door
closes when it is not entered, and an opened door cell is always floor.

On the device the shop lay below.  The iron door below opened, the SHOP sign
and the shopkeeper were in view and the three goods were under the bottom edge
of the screen.  The image judgement read "goods partly in view", the goods
judgement found nothing to read (no row, no single good), and the run ended
undecided at the open door.  For a door above, an empty judgement already led
to one step into the doorway, bound to the picture of a row cut by the top
edge.  That was a rule for one direction.

Rule (the user, 2026-12-24): after an acknowledged door opening, an empty
judgement (nothing read, nothing positive) of a view with goods partly in
view releases the step into that door's cell, whatever the direction.  It is
the doorway step of TEST154, with its guards: the decided step is the one
into the opened door, a later still picture with the same decision.  The
judgement stays undecided and no shop is counted; the goods are judged again
from inside.  Without an opening, with anything read, with a positive hint,
or on a late or failed judgement nothing changes.

The opening is TEST097's generated entrance, turned to each direction, on the
product controller.  These are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_doorway_wait164 as wait
from tests import test_native_partial_entry097 as entry
from tests.native_layers import without_empty_walk

OBSERVE_MORE, SEARCH, HELD = wait.OBSERVE_MORE, wait.SEARCH, wait.HELD
TURN = {1: lambda x, y: (y, -x), 2: lambda x, y: (-y, x), 3: lambda x, y: (x, y), 4: lambda x, y: (-x, -y)}
NAMES = {1: 'left', 2: 'right', 3: 'up', 4: 'down'}


# TEST172 (FR-172-EMPTY-WALK) takes the ordinary step after an empty judgement
# wherever goods are partly in view.  The two tests of this rule's former
# limit (no step without an opening, none from inside the doorway) keep
# testing it on the copy without that rule; tests.test_native_empty_walk172
# pins the general rule on the product.
@without_empty_walk('test_without_an_opening_an_empty_judgement_releases_nothing',
                    'test_a_second_empty_judgement_from_inside_ends_undecided_without_another_step')
class NativeDoorwayEmpty167Tests(unittest.TestCase):
    observe = entry.NativePartialEntry097Tests.observe
    moved_picture = wait.NativeDoorwayWait164Tests.moved_picture
    new_wall = staticmethod(wait.NativeDoorwayWait164Tests.new_wall)

    @classmethod
    def setUpClass(cls):
        cycle.NativeCycle094Tests.setUpClass()  # the product controller, without a layer

    @classmethod
    def tearDownClass(cls):
        cycle.NativeCycle094Tests.tearDownClass()

    def setUp(self):
        self.q = cycle.NativeCycle094Tests(methodName='runTest')
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)
        self.h = self.q.h

    def at_the_door(self, direction=4, opened=True, outcome=0, mutate=None, coverage=1):
        """One step toward the door, the door opened, goods partly in view with no item read,
        bound on the next still frame and judged once."""
        h, turn = self.h, TURN[direction]
        tiles = {(0, 0): 'floor', (0, -1): 'floor', (0, -2): 'door' if opened else 'floor',
                 (-1, -2): 'gold', (1, -2): 'gold', (0, -3): 'floor', (-1, -3): 'floor', (1, -3): 'floor'}
        terrain = native.textured({turn(x, y): kind for (x, y), kind in tiles.items()})
        h.fit(terrain)
        last = h.next_move(terrain)
        self.assertEqual(direction, last.direction)
        h.ack(last)
        terrain = native.translated(terrain, direction)
        if opened:
            h.observed_result(last, terrain)
            last = h.next_move(terrain)
            self.assertEqual(direction, last.direction)
            h.ack(last)
            terrain = deepcopy(terrain)
            terrain.tiles[native.DIRS[direction]] = 'floor'
        terrain.tiles[turn(8, 3)] = 'stone'
        terrain.goods = 'partial'
        h.observed_result(last, terrain)
        self.assertEqual((1, int(opened), 0), (h.status().moves, h.status().door_changes, self.q.cycle().capture_id),
                         'the step\'s own frame binds no goods')
        self.observe(terrain)
        self.assertNotEqual(0, self.q.cycle().capture_id)
        self.q.assess(outcome, coverage, mutate)
        return terrain, self.q.cycle()

    def not_released(self):
        state = self.q.cycle()
        self.assertFalse(state.state == SEARCH and not self.h.status().reason, 'no step is released')
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind == 4, 'no step is sent')
        self.assertEqual(0, self.h.status().restarts)

    def test_de13aed2_an_empty_judgement_at_an_opened_door_steps_in_whatever_the_direction(self):
        for direction in (4, 1, 2, 3):
            with self.subTest(door=NAMES[direction]):
                self.setUp()
                terrain, judged = self.at_the_door(direction)
                self.assertEqual((OBSERVE_MORE, 0, 1, 0, 0),
                                 (judged.state, judged.outcome, judged.coverage, judged.completed_shops,
                                  judged.candidate_latched),
                                 'undecided and not counted as a shop: only the step into the door is allowed')
                self.assertEqual((0, 0, 0), (self.h.status().input_state, self.h.status().goods,
                                             self.h.tick()[0]), 'the judgement alone sends nothing')
                self.observe(terrain)
                now = self.q.cycle()
                self.assertEqual((SEARCH, 0, 0, judged.job_id),
                                 (now.state, self.h.status().reason, self.h.status().terminal, now.job_id),
                                 'a later still picture releases the step without another judgement')
                command = self.h.next_move(terrain)
                self.assertEqual((4, direction), (command.kind, command.direction))
                self.h.ack(command)
                self.assertEqual((3, 1), (self.h.status().inputs, self.h.status().moves))

    def test_the_step_keeps_through_a_changed_far_reading_as_the_doorway_step_does(self):
        terrain, judged = self.at_the_door()
        self.observe(terrain)
        command = self.h.next_move(terrain)
        self.observe(self.new_wall(terrain))
        self.assertEqual((command.id, 1, judged.job_id),
                         (self.h.status().current_command_id, self.h.status().input_state, self.q.cycle().job_id))
        self.assertEqual((0, 0), (self.h.events()[-1].outcome, self.h.status().reason))

    def test_without_an_opening_an_empty_judgement_releases_nothing(self):
        for direction in (4, 1, 2, 3):
            with self.subTest(door=NAMES[direction]):
                self.setUp()
                self.at_the_door(direction, opened=False)
                self.not_released()
                self.assertNotEqual(OBSERVE_MORE, self.q.cycle().state)

    def test_only_an_empty_undecided_judgement_is_the_rule(self):
        def row(value): value.row_count = 1
        def single(value): value.partial_count = 1
        def safe(value): value.partial_safe_no_positive = 1
        def late(value): value.status = 2
        def failed(value): value.status = 5
        cases = {'a candidate': dict(outcome=1), 'the target': dict(outcome=2),
                 'coverage not stated': dict(coverage=0), 'a row was read': dict(mutate=row),
                 'a single good was read': dict(mutate=single), 'no positive without a good': dict(mutate=safe),
                 'a late judgement': dict(mutate=late), 'a failed judgement': dict(mutate=failed)}
        for name, arguments in cases.items():
            with self.subTest(judgement=name):
                self.setUp()
                terrain, judged = self.at_the_door(**arguments)
                self.assertNotEqual(OBSERVE_MORE, judged.state, 'not this rule\'s wait')
                self.observe(terrain)
                self.not_released()
        for outcome in (1, 2):
            with self.subTest(kept=outcome):
                self.setUp()
                _, judged = self.at_the_door(outcome=outcome)
                self.assertEqual(1, judged.candidate_latched, 'a candidate is kept, never walked past')

    def test_a_moved_picture_or_another_decision_releases_nothing(self):
        def other_decision(terrain):
            """The opened door's cell no longer reads floor: the step into it is not decided."""
            later = deepcopy(terrain)
            later.tiles[native.DIRS[4]] = 'dirt'
            return later
        for name, view in (('moved picture', lambda terrain: self.moved_picture(terrain)),
                           ('another decision', other_decision)):
            with self.subTest(view=name):
                self.setUp()
                terrain, judged = self.at_the_door()
                self.observe(view(terrain))
                self.not_released()

    def test_the_goods_are_judged_again_from_inside(self):
        terrain, judged = self.at_the_door()
        self.observe(terrain)
        command = self.h.next_move(terrain)
        self.h.ack(command)
        inside = native.translated(terrain, 4)
        inside.goods = 'partial'
        self.h.observed_result(command, inside)
        self.observe(inside)
        now = self.q.cycle()
        self.assertEqual((judged.job_id + 1, 1, 2), (now.job_id, now.pending, self.h.status().moves),
                         'a new judgement is bound after the step, on its own still picture')
        self.assertEqual(judged.completed_shops, now.completed_shops)

    def test_a_second_empty_judgement_from_inside_ends_undecided_without_another_step(self):
        # The rule is the step into an opened door: from inside the last input is that step, not an opening.
        for direction in (4, 1, 3):
            with self.subTest(door=NAMES[direction]):
                self.setUp()
                terrain, judged = self.at_the_door(direction)
                self.observe(terrain)
                command = self.h.next_move(terrain)
                self.h.ack(command)
                inside = native.translated(terrain, direction)
                inside.goods = 'partial'
                self.h.observed_result(command, inside)
                self.observe(inside)
                self.q.assess(0, 1, None)
                now, status = self.q.cycle(), self.h.status()
                self.assertEqual((HELD, 1, 0), (now.state, status.reason, status.restarts),
                                 'undecided goods end the run for the person, as before')
                self.observe(inside)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind in (3, 4), 'no further step and no restart')
                self.assertEqual((3, 2), (self.h.status().inputs, self.h.status().moves))

    def test_an_item_read_during_the_wait_is_never_stepped_onto(self):
        for direction in (4, 3):
            turn = TURN[direction]
            with self.subTest(door=NAMES[direction], item='in the door cell'):
                self.setUp()
                terrain, judged = self.at_the_door(direction)
                later = deepcopy(terrain)
                later.tiles[native.DIRS[direction]] = 'item'
                self.observe(later)
                self.not_released()
                self.assertEqual((2, 1), (self.h.status().inputs, self.h.status().moves))
            with self.subTest(door=NAMES[direction], item='behind the door cell'):
                self.setUp()
                terrain, judged = self.at_the_door(direction)
                later = deepcopy(terrain)
                later.tiles[turn(0, -2)] = 'item'
                self.observe(later)
                command = self.h.next_move(later)
                self.assertEqual((4, direction, 'floor'),
                                 (command.kind, command.direction, later.tiles[native.DIRS[direction]]),
                                 'the step is the one into the opened door cell, beside the good and not onto it')


if __name__ == '__main__':
    unittest.main()
