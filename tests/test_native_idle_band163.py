"""TEST163 (FR-163-IDLE-BAND): a band frame of a still picture with nothing reserved.

TEST162 lap 5 (c8c92c89, call 1540): the controller waited for its beat at the
start floor of a left passage with no step reserved.  One frame (capture 152)
had a gold peak of exactly 100, inside the band (100-134) where the producer
says neither CANDIDATE nor CLEAR, and in the same frame the cell (1,1) beside
the player read DIRT instead of FLOOR.  TEST152's rule discards a band frame
only when the cells keep the still-view rule (the player's 3x3 unchanged), so
this frame ended the run with SCREEN.  TEST162's withdrawal covers a reserved
unsent step; here there was no step at all.

General rule: on the passage walk, while nothing is reserved or in flight, a
proper new band frame of a picture that has not moved is discarded whatever
its cells read: it is no evidence, and the next frame decides under every
normal rule.  A picture that moved, gold, items, protection, an overlapping
frame, a reserved step and a begun input keep their existing handling, and
the time bounds are neither reset nor extended.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_gold_band152 as band
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view


class NativeIdleBand163Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    settled = band.NativeGoldBand152Tests.settled
    uncertain = band.NativeGoldBand152Tests.uncertain
    later = band.NativeGoldBand152Tests.later
    quiet = band.NativeGoldBand152Tests.quiet

    def changed(self, terrain, cell, kind):
        self.assertNotEqual(kind, terrain.tiles.get(cell))
        out = deepcopy(terrain)
        out.tiles[cell] = kind
        return out

    def test_TEST163_before_the_first_step_a_near_reading_change_in_a_band_frame_is_dropped(self):
        # c8c92c89: (1,1) FLOOR->DIRT, a far DIRT->FLOOR and a far DIRT->STONE in one band frame.
        for fitted in (False, True):
            with self.subTest(fitted=fitted):
                self.fresh_engine()
                terrain = self.settled(fitted=fitted)
                frame = self.changed(self.changed(self.changed(terrain, (1, 1), 'dirt'),
                    (-3, 2), 'floor'), (3, -1), 'stone')
                accepted, discarded = self.status().accepted_frames, self.status().discarded_frames
                epoch, started = self.status().walk_started_ns, self.status().started_ns
                self.assertEqual(0, self.later(self.uncertain(frame)))
                self.quiet()
                self.assertEqual((accepted, discarded+1),
                    (self.status().accepted_frames, self.status().discarded_frames),
                    'the frame is no evidence: it is not the scene and it ends nothing')
                self.assertEqual([], self.events())
                if fitted:
                    self.assertEqual(native.PERIOD, self.status().beat_period_ns)
                if not fitted:
                    self.fit_clear(terrain)
                else:
                    self.later(terrain)
                command = self.next_move(terrain)
                self.assertEqual(1, command.direction)
                self.assertEqual((epoch, started),
                    (self.status().walk_started_ns, self.status().started_ns))
                self.moved(terrain, command)
                self.quiet(1, 1)

    def test_TEST163_between_steps_with_nothing_reserved(self):
        for name, cell, kind in (('near', (0, 1), 'stone'), ('far door', (2, -2), 'door')):
            with self.subTest(change=name):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                self.assertEqual((0, 0), (self.status().input_state, self.status().current_command_id))
                discarded = self.status().discarded_frames
                self.assertEqual(0, self.later(self.uncertain(self.changed(terrain, cell, kind)),
                    amount=2_000_000))
                self.quiet(1, 1)
                self.assertEqual(discarded+1, self.status().discarded_frames)
                following = self.next_move(terrain)
                self.assertEqual(1, following.direction)
                self.moved(terrain, following)
                self.quiet(2, 2)

    def test_TEST163_a_picture_that_moved_keeps_its_handling(self):
        terrain = self.fit_clear(passage.passage_room((-3, 0)))
        first = self.next_move(terrain)
        terrain = self.moved(terrain, first)
        shifted = passage.fixture.translated(terrain, 1)
        self.later(self.uncertain(shifted), amount=2_000_000)
        self.assertEqual(17, self.status().reason,
            'a band frame whose picture moved with nothing sent is not a still view')

    def test_TEST163_gold_items_protection_and_overlap_keep_their_handling(self):
        for fault, reason in (('overlap', 17), ('item', 13), ('protected', 13), ('gold_tile', 17)):
            with self.subTest(fault=fault):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                frame, options = self.changed(terrain, (0, 1), 'stone'), {}
                if fault == 'overlap':
                    options = {'start': self.status().last_capture_end_ns-1}
                elif fault == 'item':
                    frame.tiles[(1, 1)] = 'item'
                elif fault == 'protected':
                    frame.protected.add((1, 1))
                elif fault == 'gold_tile':
                    frame.tiles[(1, 1)] = 'gold'
                self.later(self.uncertain(frame), **options)
                self.assertEqual(reason, self.status().reason)

    def test_TEST163_a_reserved_step_keeps_the_destination_rule(self):
        # The reserved case stays with TEST152's still-view cells and TEST162's withdrawal.
        terrain = self.fit_clear(passage.passage_room((-3, 0)))
        first = self.next_move(terrain)
        terrain = self.moved(terrain, first)
        following = self.next_move(terrain)
        self.assertEqual(1, self.status().input_state)
        self.later(self.uncertain(self.changed(terrain, (-2, 1), 'stone')), amount=2_000_000)
        self.assertEqual(17, self.status().reason)
        self.assertEqual(following.id, self.events()[-1].command.id)

    def test_TEST163_band_frames_that_never_end_meet_the_existing_bound(self):
        # Discarded frames are not the scene: as under TEST152's rule, the
        # accepted scene goes stale after 3 s (FRESH) and the run ends there.
        ends = []
        for near in (False, True):
            self.fresh_engine()
            terrain = self.settled()
            frame = self.uncertain(self.changed(terrain, (1, 1), 'dirt') if near else terrain)
            started = self.now
            for _ in range(140):  # up to 14 s of band frames only
                self.now += 100_000_000
                self.observe(frame)
                self.tick()
                if self.status().reason:
                    break
            ends.append((self.status().reason, self.now-started,
                self.status().inputs, self.status().moves))
        self.assertEqual(ends[0], ends[1],
            'the bound is the one TEST152\'s band rule already meets; nothing is reset or extended')
        self.assertEqual((7, 0, 0), (ends[1][0],)+ends[1][2:])
        self.assertLessEqual(ends[1][1], 3_200_000_000)


for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'scene',
              'observe', 'fit_clear', 'next_operation', 'next_move', 'moved',
              'recovery', 'recovery_samples', 'all_public_bytes',
              'reject_old_callbacks_without_mutation', 'new_uptime'):
    setattr(NativeIdleBand163Tests, _name, getattr(view.NativeView074Tests, _name))


if __name__ == '__main__':
    unittest.main()
