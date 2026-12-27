"""TEST177 (TEST176 f4899f6b): a settled passage of the first view survives a flickering reading of its mouth.

On the device a room had a dark passage in its left wall, three cells from the
player.  Nothing moved, and the mouth's cell was read FLOOR, UNKNOWN, DIRT and
STONE in turn.  The first view had been settled by two agreeing pictures, but
every later picture whose candidates differed withdrew the reserved first step
and asked for two agreeing pictures again.  Three reserved steps were
withdrawn, about 0.1 s before each was due, and after 6.4 s two pictures in a
row read the mouth as STONE: the level was left without a look into the
passage.  It was the only one of 894 levels (TEST172 to 176) that stood still
for more than 2 s.

Rule (FR-176-FIRST-VIEW-FLICKER): once two pictures have settled the passages
of the first view, a picture that shows no motion does not take one away
because its mouth is unreadable, or is read as a wall once.  Two agreeing
pictures in a row that read the mouth as a wall take it away, as before.

Unchanged: how the first view is settled, any picture that moved, what the
reserved step itself has to prove before it is sent, and a level without a
passage.

Generated rooms (TEST072's passage room, the mouth unlit behind) on the
product controller, not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_passage072 as passage

MOUTH = (-3, 0)
SCREEN, WITHDRAWN = 17, 3
STEP = 20_000_000
FLICKER = ('unknown', 'dirt', 'stone')


def read(room, kind, point=MOUTH):
    """The same picture with one cell read as ``kind``."""
    view = deepcopy(room)
    if kind == 'unknown':
        view.tiles.pop(point, None)
    else:
        view.tiles[point] = kind
    return view


class NativeFirstViewFlicker177Tests(unittest.TestCase):
    base = passage.NativePassage072Tests  # its helpers are borrowed; its tests are not run again from here
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if callable(value) and not name.startswith(('test', '__'))})

    def settled(self):
        """A room with a dark passage to the left, seen long enough to know the beat."""
        self.fresh_engine()
        return self.fit_clear(passage.passage_room(MOUTH, outside=False))

    def reserved(self):
        """The first step (left, towards the mouth) is reserved and not sent."""
        room = self.settled()
        command = self.next_move(room)
        self.assertEqual(1, command.direction)
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        return room, command

    def show(self, terrain, step=STEP):
        self.now += step
        self.assertEqual(1, self.observe(terrain))

    def assert_kept(self, command):
        status = self.status()
        self.assertEqual((0, 1, command.id), (status.reason, status.input_state, status.current_command_id),
                         'the decided step stays reserved')
        self.assertEqual(0, self.events()[-1].outcome)

    def assert_withdrawn(self, command):
        self.assertEqual((0, 0), (self.status().input_state, self.status().current_command_id))
        self.assertEqual((command.id, WITHDRAWN, SCREEN, 0),
                         tuple(getattr(self.events()[-1], name) if name != 'id' else self.events()[-1].command.id
                               for name in ('id', 'outcome', 'reason', 'begin_ns')))

    def assert_sent(self, room, command):
        """The step is sent at its own time and its motion is seen."""
        self.assertEqual((0, 0), (self.status().inputs, self.status().moves))
        self.moved(room, command)
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))

    def test_f4899f6b_one_other_reading_of_the_mouth_keeps_the_reserved_step_and_it_is_sent(self):
        for kind in FLICKER:
            with self.subTest(read=kind):
                room, command = self.reserved()
                self.show(read(room, kind))
                self.assert_kept(command)
                self.assert_sent(room, command)

    def test_a_mouth_that_stays_unreadable_keeps_the_reserved_step(self):
        room, command = self.reserved()
        for _ in range(4):
            self.show(read(room, 'unknown'), STEP // 2)
            self.assert_kept(command)
        self.assert_sent(room, command)

    def test_a_mouth_covered_by_a_door_for_good_is_walked_to(self):
        # No wall: the passage stays, the reserved step is decided anew and the player goes to look
        # (before: 4 s of waiting and the end of the run, TEST172's limit).
        room, command = self.reserved()
        covered, since = read(room, 'door'), self.now
        self.show(covered)
        again = self.next_move(covered)
        self.assertEqual(1, again.direction)
        self.assertLess(again.target_ns - since, 2_500_000_000)
        self.moved(covered, again)

    def test_the_readings_of_the_device_in_turn_keep_the_reserved_step(self):
        room, command = self.reserved()
        for kind in ('unknown', 'dirt', 'unknown', 'floor', 'stone', 'floor', 'stone', 'dirt'):
            self.show(read(room, kind), STEP // 4)
            self.assert_kept(command)
        self.assert_sent(room, command)

    def test_a_flicker_while_the_beat_is_learnt_does_not_delay_the_first_step(self):
        def first_step(views):
            self.fresh_engine()
            room = passage.passage_room(MOUTH, outside=False)
            for _ in range(3):
                self.show(room, 100_000_000)
            for index in range(24):
                self.show(read(room, views[index % len(views)]), 100_000_000)
            return self.next_move(room).target_ns
        steady = first_step(('floor',))
        self.assertEqual(steady, first_step(('unknown', 'unknown', 'unknown', 'dirt', 'floor')))

    def test_a_mouth_read_as_a_wall_twice_in_a_row_is_no_passage_as_before(self):
        for kind in ('dirt', 'stone'):
            with self.subTest(read=kind):
                room, command = self.reserved()
                closed = read(room, kind)
                self.show(closed)
                self.assert_kept(command)
                self.show(closed)
                self.assert_withdrawn(command)
                self.show(closed)
                left = self.next_operation(closed)
                self.assertEqual((2, 0, 0), (left.kind, self.status().reason, self.status().moves),
                                 'the level is left for the next one')

    def test_a_withdrawn_step_cannot_be_sent_and_is_no_look_into_the_passage(self):
        # What test_native_closed_mouth080 states for one picture, on the product for two.
        room, command = self.reserved()
        closed = read(room, 'dirt')
        self.show(closed)
        self.show(closed)
        self.assert_withdrawn(command)
        self.assertEqual((0, 0, 0), (self.status().moves, self.status().inputs, self.status().restarts))
        self.assertNotIn(self.tick()[1].kind, (3, 4))
        self.reject_old_callbacks_without_mutation(command)

    def test_an_input_of_unknown_outcome_is_never_repeated_whatever_the_mouth_reads(self):
        for kind in ('floor', *FLICKER, 'door'):
            with self.subTest(read=kind):
                room, command = self.reserved()
                self.now = command.not_before_ns
                self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, command.id, self.now, 1, 0, 1))
                self.now += 2
                self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, self.now, -1))
                before = self.all_public_bytes()
                for _ in range(3):
                    self.now += 100_000_000
                    self.observe(read(room, kind))
                    self.assertEqual(before, self.all_public_bytes())
                    self.assertEqual((4, 0), (self.status().input_state, self.status().restarts))
                    self.assertNotIn(self.tick()[1].kind, (3, 4))

    def test_two_wall_readings_with_the_mouth_seen_between_are_not_in_a_row(self):
        room, command = self.reserved()
        for kind in ('dirt', 'floor', 'dirt', 'unknown', 'dirt', 'stone', 'dirt'):
            self.show(read(room, kind), STEP // 4)
            self.assert_kept(command)

    def test_one_more_passage_seen_once_keeps_the_reserved_step(self):
        room, command = self.reserved()
        more = read(room, 'floor', (0, -3))
        self.show(more)
        self.assert_kept(command)
        self.show(room)
        self.assert_kept(command)
        self.show(more)
        self.assert_kept(command)

    def test_two_unlit_mouths_that_flicker_in_turn_keep_the_reserved_step(self):
        # TEST173 0acb5938: two dark passages in one wall, now the one, now the other to be seen.
        room, command = self.reserved()
        other = read(read(room, 'unknown'), 'floor', (0, -3))
        for view in (other, room, other, room):
            self.show(view, STEP // 2)
            self.assert_kept(command)

    def test_a_wall_there_and_another_passage_withdraws_the_step_at_once_as_before(self):
        for kind in ('dirt', 'stone'):
            with self.subTest(read=kind):
                room, command = self.reserved()
                self.show(read(read(room, kind), 'floor', (0, -3)))
                self.assert_withdrawn(command)

    def test_a_picture_that_moved_is_judged_as_before(self):
        for direction in (2, 3, 4):
            with self.subTest(moved=direction):
                room, command = self.reserved()
                self.show(fixture.translated(read(room, 'unknown'), direction))
                self.assert_withdrawn(command)

    def test_the_first_view_of_a_new_level_is_settled_by_two_agreeing_pictures_as_before(self):
        self.fresh_engine()
        room = self.restarted_level()[0]
        steps = self.status().moves
        for index in range(30):          # never two agreeing pictures in a row
            self.show(read(room, ('dirt', 'floor')[index % 2]), 100_000_000)
            self.assertEqual(0, self.tick()[0])
        self.assertEqual((0, 0, steps), (self.status().reason, self.status().next_target_ns, self.status().moves))
        self.show(room)                  # the second of two agreeing pictures
        self.fit_clear(room)
        self.assertEqual(1, self.next_move(room).direction)


if __name__ == '__main__':
    unittest.main()
