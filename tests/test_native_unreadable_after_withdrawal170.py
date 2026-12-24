"""TEST170: an unreadable destination after the step was already withdrawn.

TEST161 made a frame whose destination cannot be read neither send nor stop
(FR-160-UNREADABLE-DEST): the unsent step is withdrawn, the walk waits at
most two beats, and a readable frame must prove the step again.  Its review
(P2-1) recorded one path the rule did not reach: the step the re-look issued
is not sent in its window, the missed-window recovery retires it (input
state 0, outcome 3), and the next frame happens to be an unreadable one.
Nothing is then in flight and the frame is evidence of nothing, exactly as
in TEST161, yet the walk ended with `screen` because the branch asked for a
still-reserved step to withdraw.

The rule is one rule: with a step reserved it withdraws it, with the step
already retired unsent there is nothing to withdraw; either way no step is
sent on that frame, the wait ends two beats after the first unreadable
frame, and every other change stops the walk as before.

Public C calls on procedural terrain and signatures; not a replay of the
phone's frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_unreadable_destination161 as dest161


class NativeUnreadableAfterWithdrawal170Tests(unittest.TestCase):
    _base = dest161.NativeUnreadableDestination161Tests
    setUpClass = classmethod(_base.setUpClass.__func__)
    tearDownClass = classmethod(_base.tearDownClass.__func__)
    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'scene_details', 'motion_wait', 'recovery', 'recovery_samples', 'all_public_bytes',
                  'reject_old_callbacks_without_mutation', 'ack', 'fit', 'next_move', 'fresh_engine',
                  'publish_procedural_candidate', 'preparation_epoch', 'observed_result', 'credit',
                  'choice', 'motion', 'observed_vantage', 'unreadable', 'stream_until_move', 'retired'):
        locals()[_name] = getattr(_base, _name)
    FAR = _base.FAR
    del _base, _name

    def retired_unsent(self, direction):
        """A re-look issued its step on a readable frame; the step missed its
        send window and the recovery retired it.  Nothing is in flight."""
        self.fresh_engine()
        terrain, _ = self.observed_vantage(direction)
        frame, readable = self.unreadable(terrain, direction)
        self.now += 2
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.now += 20_000_000
        self.observe_actual(self.scene(2, 2, readable, beat=True))
        issued = self.stream_until_move(readable, self.now + 2 * fixture.PERIOD)
        self.now = issued.deadline_ns + 1_000_000
        self.assertNotEqual(4, self.tick()[1].kind)
        self.assertEqual((0, 0, 0, 0), (self.status().reason, self.status().terminal,
                                        self.status().input_state, self.status().current_command_id))
        self.assertEqual((3, 0, 0), self.retired(issued), 'retired, never sent')
        return frame, readable, issued

    def test_an_unreadable_frame_after_the_withdrawal_is_no_stop(self):
        for direction in (1, 2, 3, 4):
            with self.subTest(direction=direction):
                frame, readable, issued = self.retired_unsent(direction)
                credit = self.credit()
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, frame, beat=True))
                self.assertEqual((0, 0, credit), (self.status().reason, self.status().terminal,
                    self.credit()), 'an unreadable destination is no stop')
                self.assertNotEqual(4, self.tick()[1].kind,
                                    'no step is sent while the destination is unreadable')
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, issued.id,
                                                                  issued.not_before_ns, 1, 0, 1))
                self.assertEqual((0, 0, credit), (self.status().reason, self.status().terminal,
                                                  self.credit()))
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, readable, beat=True))
                new = self.stream_until_move(readable, self.now + 2 * fixture.PERIOD)
                self.assertEqual((direction, 4), (new.direction, new.kind))
                self.assertGreater(new.id, issued.id)
                self.assertGreaterEqual(new.not_before_ns-self.now, 50_000_000)
                self.ack(new)
                self.observed_result(new, fixture.translated(readable, direction))
                self.assertEqual((0, credit[0]+1, credit[1]+1),
                    (self.status().reason, self.status().inputs, self.status().moves))

    def test_the_wait_ends_two_beats_after_the_first_unreadable_frame(self):
        frame, readable, issued = self.retired_unsent(3)
        credit = self.credit()
        self.now += 20_000_000
        first = self.now
        self.observe_actual(self.scene(2, 2, frame, beat=True))
        self.assertEqual(0, self.status().reason)
        ended = 0
        while self.now < first + 2 * fixture.PERIOD + 40_000_000 and not ended:
            self.now += 40_000_000
            self.observe_actual(self.scene(2, 2, frame, beat=True))
            self.assertNotEqual(4, self.tick()[1].kind)
            ended = self.status().reason
            if self.now < first + 2 * fixture.PERIOD - 40_000_000 and ended:
                # The missed-window recovery's own bound may end it earlier, never later.
                self.assertEqual(8, ended)
        self.assertEqual(8, ended, 'at most two beats without a readable frame')
        self.assertEqual(credit, self.credit())

    def test_other_changes_after_the_withdrawal_still_stop_the_walk(self):
        for fault in ('near_player', 'near_destination', 'far_door', 'far_gold', 'far_item',
                      'protected', 'moved'):
            with self.subTest(fault=fault):
                frame, readable, issued = self.retired_unsent(3)
                credit = self.credit()
                frame = deepcopy(frame)
                if fault == 'near_player':
                    frame.tiles[(1, 1)] = 'stone'
                elif fault == 'near_destination':
                    frame.tiles[(-1, -2)] = 'stone'
                elif fault in ('far_door', 'far_gold', 'far_item'):
                    frame.tiles[(7, 3)] = fault[4:]
                elif fault == 'protected':
                    frame.protected.add((7, 3))
                else:
                    frame.signature = fixture.translated(readable, 3, 9).signature
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, frame, beat=True))
                self.assertEqual(17, self.status().reason)
                self.assertNotEqual(4, self.tick()[1].kind)
                self.assertEqual(credit, self.credit())
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, issued.id,
                                                                  issued.not_before_ns, 1, 0, 1))


if __name__ == '__main__':
    unittest.main()
