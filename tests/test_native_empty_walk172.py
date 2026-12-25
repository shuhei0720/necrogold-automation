"""TEST172 (TEST171 b00518a3): an empty goods judgement takes the ordinary next step.

On the device the shop lay below.  The step down opened the door, the
judgement at the open door read nothing and TEST167's rule released the step
into the doorway.  From the doorway the three goods were still five cells
below, their prices under the bottom edge of the screen behind the beat bar:
the judgement read nothing again (no row, no single good, nothing positive).
TEST167's rule asked for an opening as the last input, so the run ended
undecided one step inside the shop.

Rule (the user, 2026-12-20: with the goods out of sight the walk goes on until
they can be seen): an empty judgement of a view with goods partly in view says
only that nothing could be read from here.  It takes the step that the walk
toward goods partly in view takes anyway (a floor step to a floor cell that
keeps clear of every item and its surroundings), on a later still picture with
the same decision, and the goods are judged again from the next still view.
The judgement stays undecided and no shop is counted.  The opening is no
longer asked: the rule of TEST167 was this rule at one place.

Unchanged: anything read, a positive hint, a candidate, a late or failed
judgement; a view with no such step (an item in the way, a wall) ends
undecided as before.

The views are TEST097's generated entrance, turned to each direction, on the
product controller.  These are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_doorway_empty167 as doorway

OBSERVE_MORE, SEARCH, HELD = doorway.OBSERVE_MORE, doorway.SEARCH, doorway.HELD
NAMES, TURN = doorway.NAMES, doorway.TURN


class NativeEmptyWalk172Tests(unittest.TestCase):
    observe = doorway.NativeDoorwayEmpty167Tests.observe
    at_the_door = doorway.NativeDoorwayEmpty167Tests.at_the_door
    not_released = doorway.NativeDoorwayEmpty167Tests.not_released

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

    def inside(self, direction=4, outcome=0, mutate=None, coverage=1, change=None):
        """The device's order: the door opened, an empty judgement, the step into the doorway, and
        from there goods partly in view again, bound on the next still frame and judged once."""
        terrain, first = self.at_the_door(direction)
        self.observe(terrain)
        command = self.h.next_move(terrain)
        self.assertEqual((4, direction), (command.kind, command.direction))
        self.h.ack(command)
        inside = native.translated(terrain, direction)
        inside.goods = 'partial'
        if change:
            change(inside)
        self.h.observed_result(command, inside)
        self.observe(inside)
        self.assertEqual((first.job_id + 1, 1, 2), (self.q.cycle().job_id, self.q.cycle().pending,
                                                    self.h.status().moves))
        self.q.assess(outcome, coverage, mutate)
        return inside, self.q.cycle()

    def test_b00518a3_an_empty_judgement_from_inside_the_doorway_takes_the_next_step(self):
        for direction in (4, 1, 3):
            with self.subTest(door=NAMES[direction]):
                self.setUp()
                inside, judged = self.inside(direction)
                self.assertEqual((OBSERVE_MORE, 0, 1, 0, 0),
                                 (judged.state, judged.outcome, judged.coverage, judged.completed_shops,
                                  judged.candidate_latched), 'undecided, no shop counted, the walk goes on')
                self.assertEqual((0, 0, 0), (self.h.status().input_state, self.h.status().terminal,
                                             self.h.tick()[0]), 'the judgement alone sends nothing')
                self.observe(inside)
                now = self.q.cycle()
                self.assertEqual((SEARCH, 0, 0, judged.job_id),
                                 (now.state, self.h.status().reason, self.h.status().terminal, now.job_id),
                                 'a later still picture releases the step without another judgement')
                command = self.h.next_move(inside)
                self.assertEqual((4, direction, 'floor'),
                                 (command.kind, command.direction, inside.tiles[native.DIRS[direction]]),
                                 'the ordinary step: further in, onto floor')
                self.h.ack(command)
                self.assertEqual((4, 2, 0), (self.h.status().inputs, self.h.status().moves,
                                             self.h.status().restarts), 'the step is sent and acknowledged')

    def test_the_goods_are_judged_again_after_the_step_and_an_answer_ends_the_walk(self):
        inside, judged = self.inside()
        self.observe(inside)
        command = self.h.next_move(inside)
        self.h.ack(command)
        further = native.translated(inside, 4)
        further.goods = 'partial'
        self.h.observed_result(command, further)
        self.observe(further)
        now = self.q.cycle()
        self.assertEqual((judged.job_id + 1, 1, 3, 0), (now.job_id, now.pending, self.h.status().moves,
                                                        now.completed_shops),
                         'a new judgement on the still picture after the step')
        self.q.assess(1, 1, None)
        self.assertEqual((HELD, 1, 1), (self.q.cycle().state, self.q.cycle().candidate_latched,
                                        self.h.status().reason), 'a candidate is kept, never walked past')
        self.observe(further)
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind in (3, 4))

    def test_when_the_goods_leave_the_view_after_the_step_no_restart_follows(self):
        """The step gives no leave to restart (review of TEST172): goods that were seen in part and
        never judged are not skipped by this controller.  With nothing of the shop left in view the
        run ends without a path; with its walls still in view the walk waits."""
        for left, ending in (('nothing of the shop', [(2, 0)]), ('its gold walls', [])):
            with self.subTest(in_view=left):
                self.setUp()
                inside, judged = self.inside()
                self.observe(inside)
                command = self.h.next_move(inside)
                self.h.ack(command)
                further = native.translated(inside, command.direction)
                gone = ('item',) if left == 'its gold walls' else ('item', 'gold', 'door')
                further.tiles = {point: 'floor' if kind in gone else kind for point, kind in further.tiles.items()}
                further.protected.clear()
                further.goods = 'unknown'
                self.h.observed_result(command, further)
                sent = []
                for _ in range(8):
                    self.observe(further)
                    ready, command = self.h.tick()
                    if ready:
                        sent.append((command.kind, command.direction))
                        break
                self.assertEqual(ending, sent, 'a pause that ends the run, or nothing: never a restart or a step')
                self.assertEqual((0, 12 if sent else 0), (self.h.status().restarts, self.h.status().reason))

    def test_away_from_any_opening_an_empty_judgement_takes_the_ordinary_step_too(self):
        for direction in (4, 1, 2, 3):
            with self.subTest(view=NAMES[direction]):
                self.setUp()
                terrain, judged = self.at_the_door(direction, opened=False)
                self.assertEqual((OBSERVE_MORE, 0, 0), (judged.state, judged.completed_shops,
                                                        self.h.status().terminal))
                self.observe(terrain)
                command = self.h.next_move(terrain)
                self.assertEqual((4, 'floor'), (command.kind, terrain.tiles[native.DIRS[command.direction]]))

    def test_only_an_empty_undecided_judgement_walks_on(self):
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
                inside, judged = self.inside(**arguments)
                self.assertNotEqual(OBSERVE_MORE, judged.state, 'not this rule\'s wait')
                self.observe(inside)
                self.not_released()
        for outcome in (1, 2):
            with self.subTest(kept=outcome):
                self.setUp()
                _, judged = self.inside(outcome=outcome)
                self.assertEqual(1, judged.candidate_latched)

    def test_without_an_ordinary_step_the_view_ends_undecided_as_before(self):
        def item_ahead(view): view.tiles[native.DIRS[4]] = 'item'
        def wall_around(view):
            for cell in ((0, 1), (-1, 1), (1, 1)):
                view.tiles[cell] = 'stone'
        for name, change in (('an item in the next cell', item_ahead), ('walls ahead', wall_around)):
            with self.subTest(view=name):
                self.setUp()
                inside, judged = self.inside(change=change)
                self.assertEqual((HELD, 1, 0), (judged.state, self.h.status().reason, self.h.status().restarts))
                self.observe(inside)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind in (3, 4), 'no step and no restart')
                self.assertEqual((3, 2), (self.h.status().inputs, self.h.status().moves))

    def test_an_item_read_during_the_wait_is_never_stepped_onto(self):
        inside, judged = self.inside()
        later = deepcopy(inside)
        later.tiles[native.DIRS[4]] = 'item'
        self.observe(later)
        self.not_released()
        self.assertEqual((3, 2), (self.h.status().inputs, self.h.status().moves))


if __name__ == '__main__':
    unittest.main()
