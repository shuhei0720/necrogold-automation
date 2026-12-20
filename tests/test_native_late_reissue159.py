"""TEST159: a same view too close to the send time keeps the planned step.

TEST158 lap 1 (run aaffbd18) lost the beat at 3 of its 6 steps: a newer
frame that agreed with the reserved step (same decision, zero motion)
arrived 0.9 to 10.9 ms before the step's not_before.  The pre-send reissue
(TEST115/118/119) withdrew the ticket and made the same step again, but the
runtime publishes a reissue only at its next cycle, 2.7 to 19.2 ms after
the frame (183 reissues on every received trace, TEST150-158), and began
none published 6.1 ms or more after not_before (each one by 5.3 ms was).  So the beat was lost
(FR-158-LATE-SAME-REISSUE).  A frame closer to not_before than one
publication now leaves the planned ticket; an earlier one still reissues.

Public C calls on the TEST118 procedural walk; not a replay of the phone.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_preinput_refresh118 as preinput

PUBLICATION = 17_000_000


class NativeLateReissue159Tests(unittest.TestCase):
    setUpClass = classmethod(preinput.NativePreinputRefresh118Tests.setUpClass.__func__)
    tearDownClass = classmethod(preinput.NativePreinputRefresh118Tests.tearDownClass.__func__)
    configure_library = preinput.NativePreinputRefresh118Tests.configure_library

    for _name in ('setUp', 'scene', 'observe', 'tick', 'status', 'events', 'ack', 'fit',
                  'next_move', 'publish_procedural_candidate', 'fresh_engine', 'recovery',
                  'motion_wait', 'preparation_epoch', 'observed_result', 'continuous_walk',
                  'scene_changes'):
        locals()[_name] = getattr(native.NativeControllerTests, _name)
    for _name in ('observe_interval', 'normal_motion', 'assert_same_pending'):
        locals()[_name] = getattr(preinput.NativePreinputRefresh118Tests, _name)

    def same_view(self, terrain, old, before_not_before):
        """Deliver an independent same-position frame committed this long
        before the ticket's not_before (the TEST118 independent source)."""
        changed = deepcopy(terrain)
        changed.signature = bytes(min(255, value*11//10 + 3) for value in terrain.signature)
        self.assertEqual((2, 0, 0), self.normal_motion(terrain, changed, old.direction))
        commit = old.not_before_ns - before_not_before
        end = commit - 2_000_000
        start = end - 8_000_000
        self.assertGreaterEqual(start, old.source_start_ns + native.PERIOD//10,
                                'the frame is an independent source (TEST118 spacing)')
        self.assertEqual(1, self.observe_interval(changed, start=start, end=end, commit=commit))
        return changed

    def send_and_move(self, ticket, terrain):
        self.now = ticket.not_before_ns
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, ticket.id, self.now, 1, 0, 1))
        inputs, moves = self.status().inputs, self.status().moves
        self.now += 275_000_000
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, ticket.id, self.now, 1))
        self.prefix = ticket.id
        moved = native.translated(terrain, ticket.direction)
        start = self.now + 100_000_000
        self.assertEqual(1, self.observe_interval(moved, start=start,
            end=start+12_000_000, commit=start+22_000_000))
        self.assertEqual((inputs+1, moves+1, 0), (self.status().inputs, self.status().moves,
            self.status().input_state))

    def test_a_same_view_within_one_publication_keeps_and_sends_the_planned_step(self):
        # 0.9 and 10.9 ms are TEST158 lap 1's lost beats; the last is the
        # boundary one nanosecond inside one publication.
        for before in (900_000, 5_000_000, 10_900_000, PUBLICATION-1):
            with self.subTest(before_not_before_ns=before):
                self.fresh_engine()
                terrain, old = self.continuous_walk(moves=2, direction=1)
                epoch = self.preparation_epoch(old); count = len(self.events())
                changed = self.same_view(terrain, old, before)
                self.assert_same_pending(old, epoch, count)
                retained = next(event for event in self.events() if event.command.id == old.id)
                self.assertEqual((0, 0), (retained.outcome, retained.begin_ns),
                                 'the planned ticket is neither withdrawn nor begun yet')
                self.send_and_move(old, changed)

    def test_a_same_view_one_publication_or_more_ahead_still_reissues(self):
        for before in (PUBLICATION, 30_000_000):
            with self.subTest(before_not_before_ns=before):
                self.fresh_engine()
                terrain, old = self.continuous_walk(moves=2, direction=1)
                epoch = self.preparation_epoch(old)
                changed = self.same_view(terrain, old, before)
                accepted = self.number
                ready, new = self.tick()
                self.assertEqual((1, accepted), (ready, new.source_capture_id))
                self.assertGreater(new.id, old.id)
                self.assertEqual((old.ordinal, old.direction, old.target_ns, old.not_before_ns,
                    old.deadline_ns), (new.ordinal, new.direction, new.target_ns,
                    new.not_before_ns, new.deadline_ns))
                self.assertEqual(epoch, self.preparation_epoch(new))
                retired = next(event for event in self.events() if event.command.id == old.id)
                self.assertEqual((3, 0), (retired.outcome, retired.begin_ns))
                self.send_and_move(new, changed)

    def test_a_disagreeing_view_within_one_publication_does_not_send_the_step(self):
        """Only an agreeing frame keeps the ticket: a frame within one
        publication that moved, or that turns the destination into stone,
        is judged as before and the planned step is not begun."""
        for kind in ('moved', 'stone'):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain, old = self.continuous_walk(moves=2, direction=1)
                if kind == 'moved':
                    changed = native.translated(terrain, old.direction)
                else:
                    changed = deepcopy(terrain)
                    changed.tiles[(-1, 0)] = 'stone'
                commit = old.not_before_ns - 5_000_000
                end = commit - 2_000_000
                self.observe_interval(changed, start=end-8_000_000, end=end, commit=commit)
                self.now = old.not_before_ns
                self.assertNotEqual(1, self.lib.ng2_controller_begin(self.engine, old.id, self.now, 1, 0, 1))
                self.assertEqual(0, self.status().inputs - 2)


if __name__ == '__main__':
    unittest.main()
