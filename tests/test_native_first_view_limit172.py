"""TEST172 (TEST171 f668ae12, db7d6d97): a first view held for one reason for 4 s ends there, not at 12 s.

On the device the user moved the player by hand right after a floor appeared,
before the app had sent anything.  The app's first view of the floor (its
passage candidates, counted from the place the player started at) no longer
agreed with any later picture, so the view never settled:

* db7d6d97: every later picture was the same still view in which the first
  view's candidate was missing though no wall stood at its mouth;
* f668ae12: every later picture showed gold that lay in no cell.

With a candidate the walk clock was already running, so the wait lasted the
whole sync budget: the app stood still for 12 s and then ended the run.

A first view may be held for a while and still settle.  In four earlier
received runs a candidate's mouth came and went for 4 s to 8 s (TEST160
8cc23007, TEST163 fa9abf7f, TEST164 f3c7e223 and 9bd3d59a); each of those
holds was interrupted by a different picture after 1.66 s at most (0.44 s for
uncertain gold), 1,626 levels.  This was taken for an enemy walking on and
off; TEST177 looked at the pictures: it is the unlit mouth itself, flickering
(FR-176-FIRST-VIEW-FLICKER, test_native_first_view_flicker177).

Rule: when one of those two reasons has held every picture for the
state-transition limit (4 s), the wait is not a transition and ends there.
The run ends the way an unsettled first view ends without a candidate (the
screen could not be read), and the loop goes on with the next floor.

Unchanged: nothing is sent while the view is unsettled; a hold that another
picture interrupts is waited for as before, up to the sync budget; a view
that settles is walked as before; the 4 s limit without a candidate.

Generated rooms (TEST072's passage room after a restart, as on the device)
on the product controller, not device frames.
"""
import unittest

from tests import test_native_controller as fixture
from tests import test_native_passage072 as passage

SCREEN, BEAT, TRANSITION, SYNC, STEP = 17, 8, 4_000_000_000, 12_000_000_000, 100_000_000
MOUTH = (-3, 0)               # the candidate of the level that restarted_level() begins: the mouth in the left wall


def covered(room):
    """The room with something on the mouth: the cell reads as neither floor nor a wall."""
    tiles = dict(room.tiles)
    tiles[MOUTH] = 'door'
    return fixture.textured(tiles)


class NativeFirstViewLimit172Tests(unittest.TestCase):
    base = passage.NativePassage072Tests  # its helpers are borrowed; its tests are not run again from here
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if callable(value) and not name.startswith(('test', '__'))})

    def first_view(self):
        """The first picture of a floor after a restart: a candidate, the walk clock running, nothing sent."""
        self.fresh_engine()
        room = self.restarted_level()[0]
        status = self.status()
        self.assertEqual(MOUTH, next(cell for cell in ((-3, y) for y in range(-2, 3)) if room.tiles[cell] == 'floor'))
        self.assertNotEqual(0, status.walk_started_ns, 'a candidate has started the walk clock')
        self.assertEqual((0, 0), (status.reason, status.input_state))
        self.steps_before = status.moves     # the session's count: the steps of the level before
        return room

    def picture(self, terrain, gold=None):
        """A new picture of ``terrain`` at the present time (its beat is the present one)."""
        return self.scene(terrain, gold=gold)

    def show(self, terrain, seconds, gold=None):
        """``terrain`` for ``seconds``: nothing is sent and the run goes on."""
        for _ in range(round(seconds * 10)):
            self.now += STEP
            self.observe(self.picture(terrain, gold))
            ready, _ = self.tick()
            self.assertEqual((0, 0), (ready, self.status().reason), 'held, and still waiting')

    def unsettled(self, terrain, gold=None, limit=160):
        """Every further picture is ``terrain``.  Returns the time until the stop is stated, and the command that ends the run."""
        since, stopped = self.now, None
        for _ in range(limit):
            self.now += STEP
            self.observe(self.picture(terrain, gold))
            ready, command = self.tick()
            self.assertNotIn(command.kind if ready else 0, (3, 4), 'no step and no restart from an unsettled view')
            if stopped is None and self.status().reason:
                stopped = self.now - since
            if ready:
                return stopped, command
        self.fail('the unsettled first view never ended')

    def assert_ended_at_the_limit(self, waited, command):
        self.assertEqual((2, SCREEN, self.steps_before), (command.kind, self.status().reason, self.status().moves),
                         'the run ends: the screen was not read')
        self.assertLessEqual(waited, TRANSITION + 3 * STEP, 'at the state-transition limit, not at the sync budget')
        self.assertGreaterEqual(waited, TRANSITION, 'not before the limit')

    def test_db7d6d97_a_still_view_that_contradicts_the_first_ends_at_the_transition_limit(self):
        # Down on the device.  In this room it is a move to a side that takes the candidate away
        # without a wall in its place; a move up or down leaves a view that settles (the next test).
        for direction in (1, 2):
            with self.subTest(moved=direction):
                room = self.first_view()
                self.assert_ended_at_the_limit(*self.unsettled(fixture.translated(room, direction)))

    def test_a_view_moved_by_hand_that_settles_is_walked_from_where_the_player_is(self):
        # As before: the first view's candidate is gone with a wall in its place, the still view has
        # another one, and two pictures of it settle the view.
        for direction in (4, 3):
            with self.subTest(moved=direction):
                room = self.first_view()
                moved = fixture.translated(room, direction)
                self.fit_clear(moved)
                command = self.next_operation(moved)
                self.assertEqual((4, 0), (command.kind, self.status().reason))

    def test_f668ae12_gold_that_stays_uncertain_ends_at_the_transition_limit(self):
        self.first_view()
        # gold in view that lies in no cell, and no candidate
        self.assert_ended_at_the_limit(*self.unsettled(passage.passage_room(mouth=None), gold=2))

    def test_something_that_comes_and_goes_on_the_mouth_is_waited_for_as_before(self):
        # TEST163 fa9abf7f: the candidate was missing for up to 1.66 s at a time and came back; the
        # view settled 4.3 s after the floor appeared.  TEST164 9bd3d59a walked after 8 s.
        room = self.first_view()
        since = self.now
        for _ in range(4):                       # 4 x (1.7 s covered + one picture free) = 7.2 s
            self.show(covered(room), 1.7)
            self.show(room, 0.1)
        self.assertGreater(self.now - since, TRANSITION + TRANSITION // 2)
        self.fit_clear(room)
        command = self.next_move(room)
        self.assertEqual((1, 0), (command.direction, self.status().reason),
                         'the settled view is walked: left, to the mouth')

    def test_the_limit_counts_one_reason_from_its_first_picture(self):
        # 3 s of one reason and then the other: 4 s from the second one's first picture.
        room = self.first_view()
        self.show(passage.passage_room(mouth=None), 3.0, gold=2)
        self.assert_ended_at_the_limit(*self.unsettled(covered(room)))

    def test_a_hold_that_keeps_being_interrupted_ends_at_the_sync_budget_as_before(self):
        room = self.first_view()
        since, stopped, command = self.status().walk_started_ns, None, None
        for index in range(200):
            self.now += STEP
            self.observe(self.picture(covered(room) if index % 18 < 17 else room))
            ready, command = self.tick()
            self.assertNotIn(command.kind if ready else 0, (3, 4))
            if stopped is None and self.status().reason:
                stopped = self.now - since
            if ready:
                break
        self.assertEqual((2, BEAT), (command.kind, self.status().reason))
        self.assertGreaterEqual(stopped, SYNC - 3 * STEP)

    def test_a_first_view_that_settles_is_walked_as_before(self):
        room = self.first_view()
        self.fit_clear(room)
        command = self.next_move(room)
        self.assertEqual((1, 0), (command.direction, self.status().reason))

    def test_without_a_candidate_the_wait_ends_at_the_transition_limit_as_before(self):
        # No walk clock: 4 s from the floor's first picture, whatever the pictures were held for.
        self.fresh_engine()
        room = passage.passage_room(mouth=None)
        self.assertEqual(1, self.observe(room))
        self.assertEqual(0, self.status().walk_started_ns)
        since = self.now
        for _ in range(60):
            self.now += STEP
            self.observe(room)
            ready, command = self.tick()
            if ready:
                break
        self.assertLessEqual(self.now - since, TRANSITION + 2 * STEP)
        self.assertEqual(0, self.status().moves)


if __name__ == '__main__':
    unittest.main()
