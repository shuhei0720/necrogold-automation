"""TEST161: a frame whose destination is unreadable neither sends nor stops.

TEST160 lap 2 (run 32b51ff3, call 1167): the walk was about to step LEFT
onto observed floor (reason 8).  A wall torch's flame below that floor made
the one cell read UNKNOWN for a frame; the player stood still and the rest of
the view changed only in far wall readings.  The unsent step failed its
continuous check (7, the destination not floor) and every re-look required
the destination to read FLOOR, so the run stopped with `screen`
(FR-160-UNREADABLE-DEST).  A frame cannot show that the destination changed
when it shows nothing there.  Such a frame (the destination FLOOR in the
anchor reads UNKNOWN; with that one cell read as FLOOR it is a still view of
the anchor by the TEST149 rule, the same choice, zero image motion) is no
evidence either way: the unsent step is withdrawn and never sent on it, the
walk waits at most two beats, and a later frame that reads the destination
again must prove the step as every re-look does.

Public C calls on procedural terrain and signatures; not a replay of the
phone's frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_observation072 as walk
from tests.native_layers import without_unsent_replan


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_a_later_unreadable_frame_must_still_be_a_still_view',
    'test_other_changes_and_readings_still_stop_the_walk')
class NativeUnreadableDestination161Tests(unittest.TestCase):
    setUpClass = classmethod(walk.NativeObservation072Tests.setUpClass.__func__)
    tearDownClass = classmethod(walk.NativeObservation072Tests.tearDownClass.__func__)

    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'scene_details', 'motion_wait', 'recovery', 'recovery_samples', 'all_public_bytes',
                  'reject_old_callbacks_without_mutation', 'ack', 'fit', 'next_move', 'fresh_engine',
                  'publish_procedural_candidate', 'preparation_epoch', 'observed_result', 'credit',
                  'choice', 'motion', 'observed_vantage'):
        locals()[_name] = getattr(walk.NativeObservation072Tests, _name)

    # Outside the 3x3 of the player and of the destination for every direction.
    FAR = (-6, 3)

    def unreadable(self, terrain, direction):
        """The lap-2 frame: the destination UNKNOWN, a far wall read STONE."""
        frame = deepcopy(terrain)
        del frame.tiles[fixture.DIRS[direction]]
        frame.tiles[self.FAR] = 'stone'
        readable = deepcopy(frame)
        readable.tiles[fixture.DIRS[direction]] = 'floor'
        self.assertEqual(self.choice(terrain), self.choice(readable))
        self.assertEqual((2, 0, 0), self.motion(terrain, frame, direction))
        return frame, readable

    def stream_until_move(self, terrain, limit):
        """Frames every 40 ms, as the phone sends them, until a step is issued."""
        while self.now < limit:
            ready, command = self.tick()
            if ready and command.kind == 4:
                return command
            self.assertEqual(0, self.status().reason)
            self.now += 40_000_000
            self.observe_actual(self.scene(2, 2, terrain, beat=True))
        self.fail('no step was issued')

    def retired(self, command):
        row = next(row for row in self.events() if row.command.id == command.id)
        return (row.outcome, row.begin_ns, row.motion)

    def test_unreadable_destination_waits_and_the_readable_frame_continues_the_walk(self):
        for direction in (1, 2, 3, 4):
            with self.subTest(direction=direction):
                self.fresh_engine()
                terrain, command = self.observed_vantage(direction)
                credit = self.credit()
                frame, readable = self.unreadable(terrain, direction)
                self.now += 2
                self.observe_actual(self.scene(2, 2, frame, beat=True))
                self.assertEqual((0, 0, credit), (self.status().reason, self.status().terminal,
                    self.credit()), 'an unreadable destination is no stop')
                self.assertEqual((3, 0, 0), self.retired(command),
                                 'the unsent step is withdrawn, not sent')
                self.assertEqual(0, self.status().input_state)
                self.assertNotEqual(4, self.tick()[1].kind,
                                    'no step is sent while the destination is unreadable')
                self.reject_old_callbacks_without_mutation(command)
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, readable, beat=True))
                new = self.stream_until_move(readable, self.now + 2 * fixture.PERIOD)
                self.assertEqual((direction, 4), (new.direction, new.kind))
                self.assertGreater(new.id, command.id)
                self.assertEqual(command.ordinal, new.ordinal)
                self.assertGreaterEqual(new.target_ns, command.target_ns)
                self.assertGreaterEqual(new.not_before_ns-self.now, 50_000_000)
                self.ack(new)
                self.assertEqual((credit[0]+1, credit[1]), (self.status().inputs, self.status().moves),
                                 'ACK is not displacement')
                self.observed_result(new, fixture.translated(readable, direction))
                self.assertEqual((0, credit[0]+1, credit[1]+1),
                    (self.status().reason, self.status().inputs, self.status().moves))

    def test_an_issued_step_is_withdrawn_when_the_destination_becomes_unreadable_again(self):
        self.fresh_engine()
        terrain, command = self.observed_vantage(3)
        credit = self.credit()
        frame, readable = self.unreadable(terrain, 3)
        self.now += 2
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.now += 20_000_000
        self.observe_actual(self.scene(2, 2, readable, beat=True))
        issued = self.stream_until_move(readable, self.now + 2 * fixture.PERIOD)
        self.assertEqual(4, issued.kind)
        # Before it is pressed, the destination is unreadable again.
        self.now += 20_000_000
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.assertEqual((0, 0, credit), (self.status().reason, self.status().terminal, self.credit()))
        self.assertEqual((3, 0, 0), self.retired(issued))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, issued.id,
                                                          issued.not_before_ns, 1, 0, 1))
        self.assertEqual((0, 0, credit), (self.status().reason, self.status().terminal, self.credit()))
        self.assertNotEqual(4, self.tick()[1].kind)
        self.now += 20_000_000
        self.observe_actual(self.scene(2, 2, readable, beat=True))
        new = self.stream_until_move(readable, self.now + 2 * fixture.PERIOD)
        self.assertEqual((3, 4), (new.direction, new.kind))
        self.assertGreater(new.id, issued.id)
        self.assertGreaterEqual(new.not_before_ns-self.now, 50_000_000)
        self.ack(new)
        self.observed_result(new, fixture.translated(readable, 3))
        self.assertEqual((0, credit[0]+1, credit[1]+1),
            (self.status().reason, self.status().inputs, self.status().moves))

    def test_the_wait_ends_after_two_beats_without_a_step(self):
        self.fresh_engine()
        terrain, command = self.observed_vantage(3)
        credit = self.credit()
        frame, _ = self.unreadable(terrain, 3)
        self.now += 2
        start = self.now
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        while self.now < start + 2 * fixture.PERIOD - 40_000_000:
            self.now += 40_000_000
            self.observe_actual(self.scene(2, 2, frame, beat=True))
            self.assertEqual(0, self.status().reason)
            self.assertNotEqual(4, self.tick()[1].kind)
        self.now = start + 2 * fixture.PERIOD
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.assertEqual(8, self.status().reason, 'two beats without a readable frame end the walk')
        self.assertNotEqual(4, self.tick()[1].kind)
        self.assertEqual(credit, self.credit())

    def readable_refresh(self, direction=3):
        """A re-look started by readable frames: the same-step chain runs out
        while a near cell flickers (validation 5), so the walk re-looks on a
        readable anchor whose own deadline is far (seconds) away."""
        terrain, command = self.observed_vantage(direction)
        for _ in range(3):
            terrain = deepcopy(terrain)
            if (1, 0) in terrain.tiles:
                del terrain.tiles[(1, 0)]
            else:
                terrain.tiles[(1, 0)] = 'dirt'
            self.now += 2
            self.observe_actual(self.scene(2, 2, terrain, beat=True))
            self.tick()
        self.assertEqual((0, 0, 1), (self.status().reason, self.status().input_state,
                                     self.recovery().post_move_reacquisitions))
        return terrain

    def test_unreadable_frames_inside_another_re_look_also_end_after_two_beats(self):
        # Review P1-1: the two-beat wait holds however the re-look began; an
        # unreadable destination only ever shortens the re-look's deadline.
        self.fresh_engine()
        anchor = self.readable_refresh()
        credit = self.credit()
        frame = deepcopy(anchor)
        del frame.tiles[fixture.DIRS[3]]
        self.now += 40_000_000
        first = self.now
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.assertEqual(0, self.status().reason, 'an unreadable destination is no stop')
        while self.now < first + 2 * fixture.PERIOD - 40_000_000:
            self.now += 40_000_000
            self.observe_actual(self.scene(2, 2, frame, beat=True))
            self.assertEqual(0, self.status().reason)
            self.assertNotEqual(4, self.tick()[1].kind)
        self.now = first + 2 * fixture.PERIOD
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.assertEqual(8, self.status().reason,
                         'two beats after the first unreadable frame the walk ends')
        self.assertNotEqual(4, self.tick()[1].kind)
        self.assertEqual(credit, self.credit())

    def test_a_later_unreadable_frame_must_still_be_a_still_view(self):
        # During the wait another unreadable frame is tolerated only as a
        # still view of the walk's own anchor (review P2-2: the motion check).
        for fault in ('moved', 'near_player'):
            with self.subTest(fault=fault):
                self.fresh_engine()
                terrain, command = self.observed_vantage(3)
                credit = self.credit()
                frame, readable = self.unreadable(terrain, 3)
                self.now += 2
                self.observe_actual(self.scene(2, 2, frame, beat=True))
                self.assertEqual(0, self.status().reason)
                later = deepcopy(frame)
                if fault == 'moved':
                    later.signature = fixture.translated(terrain, 3, 9).signature
                else:
                    later.tiles[(1, 1)] = 'stone'
                self.now += 40_000_000
                self.observe_actual(self.scene(2, 2, later, beat=True))
                self.assertEqual(17, self.status().reason)
                self.assertNotEqual(4, self.tick()[1].kind)
                self.assertEqual(credit, self.credit())

    def test_other_changes_and_readings_still_stop_the_walk(self):
        for fault in ('near_player', 'near_destination', 'destination_dirt', 'destination_stone',
                      'far_door', 'far_gold', 'far_item', 'protected', 'moved', 'readable_dirt'):
            with self.subTest(fault=fault):
                self.fresh_engine()
                terrain, command = self.observed_vantage(3)
                credit = self.credit()
                frame, readable = self.unreadable(terrain, 3)
                later = None
                if fault == 'near_player':
                    frame.tiles[(1, 1)] = 'stone'
                elif fault == 'near_destination':
                    frame.tiles[(-1, -2)] = 'stone'
                elif fault in ('destination_dirt', 'destination_stone'):
                    frame.tiles[(0, -1)] = fault[12:]
                elif fault in ('far_door', 'far_gold', 'far_item'):
                    frame.tiles[(7, 3)] = fault[4:]
                elif fault == 'protected':
                    frame.protected.add((7, 3))
                elif fault == 'moved':
                    frame.signature = fixture.translated(terrain, 3, 9).signature
                else:
                    # The next readable frame must still prove the step.
                    later = deepcopy(readable)
                    later.tiles[(0, -1)] = 'dirt'
                self.now += 2
                self.observe_actual(self.scene(2, 2, frame, beat=True))
                if later is not None:
                    self.assertEqual(0, self.status().reason)
                    self.now += 20_000_000
                    self.observe_actual(self.scene(2, 2, later, beat=True))
                if fault.startswith('destination_'):
                    # A wall read where the floor was is a real reading: the
                    # walk is re-judged as before TEST161, never stepped onto.
                    self.assertEqual(12, self.scene_details()[-1].validation)
                    ready, step = self.tick()
                    self.assertNotEqual((1, 4, 3), (ready, step.kind, step.direction))
                else:
                    self.assertEqual(17, self.status().reason)
                    self.assertNotEqual(4, self.tick()[1].kind)
                self.assertEqual(credit, self.credit())
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, command.id,
                                                                  command.not_before_ns, 1, 0, 1))


if __name__ == '__main__':
    unittest.main()
