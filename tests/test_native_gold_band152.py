"""TEST152: a gold reading in the indeterminate band is no evidence on the walk.

TEST151 lap 2 (ecc10bdc): a wall torch in front of a crate flickered on every
beat. On 1-5 frames of every 13 its yellow raised the gold peak from 72 to
112, inside the band (100-134) where the producer says neither CANDIDATE nor
CLEAR. While the controller waited for its beat fit at the start floor of an
observed passage, every such frame revoked the fit (FR-113) and spent one of
the two replans; the fit needs two seconds of samples, so the third band
frame stopped the run with SCREEN before the first step. The same torch stays
in view on the walk, where any band frame between steps stopped it at once.

General rule: on the passage walk, a proper new frame that only says "gold
uncertain" (FLOOR, goods UNKNOWN, gold UNKNOWN, peak 100-134, the player on
FLOOR, no GOLD/ITEM/protected cell) while no input has begun is discarded:
it grants nothing, revokes nothing, adds no beat sample and is not the
controller's scene. The decisions stand on the CLEAR frames around it. An
overlapping frame, a begun or acknowledged input, and any frame with gold,
items or protected cells keep their existing handling.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_initial_uncertain113 as initial113
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view
from tests.native_layers import without_idle_band_late_retake


# TEST163 (FR-163-IDLE-BAND) discards a band frame of a still picture with
# nothing reserved whatever its cells read; the two such cases of the P2-3
# test below keep testing TEST152's own cell rule on the copy without it.
@without_idle_band_late_retake('test_TEST152_a_band_frame_that_shows_news_is_not_discarded')
class NativeGoldBand152Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    settled = initial113.NativeInitialUncertain113Tests.settled
    uncertain = initial113.NativeInitialUncertain113Tests.uncertain
    later = initial113.NativeInitialUncertain113Tests.later

    def quiet(self, inputs=0, moves=0):
        self.assertEqual((0, inputs, moves), (self.status().reason,
            self.status().inputs, self.status().moves))

    def test_TEST152_band_frames_keep_the_settled_fit_and_the_first_move_follows(self):
        terrain = self.settled(fitted=True)
        epoch, started = self.status().walk_started_ns, self.status().started_ns
        accepted, discarded = self.status().accepted_frames, self.status().discarded_frames
        for _ in range(5):  # the torch stays lit for up to five frames
            self.assertEqual(0, self.later(self.uncertain(terrain)))
            self.quiet()
            self.assertEqual(native.PERIOD, self.status().beat_period_ns,
                'a band frame is no reason to revoke the fit made on CLEAR frames')
            self.assertEqual([], self.events())
        self.assertEqual((accepted, discarded+5),
            (self.status().accepted_frames, self.status().discarded_frames))
        self.later(terrain)
        clear = self.number
        command = self.next_move(terrain)
        self.assertEqual(1, command.direction)
        self.assertGreaterEqual(command.source_capture_id, clear)
        self.assertEqual((epoch, started), (self.status().walk_started_ns, self.status().started_ns))
        self.moved(terrain, command)
        self.quiet(1, 1)

    def test_TEST152_a_flickering_torch_does_not_stop_the_fit_before_the_first_step(self):
        terrain = self.settled()
        for index in range(40):  # 4 s at 10 fps; lit on every 13th frame
            self.now += 100_000_000
            frame = self.uncertain(terrain) if index % 13 == 5 else terrain
            self.observe(frame)
            self.quiet()
            self.assertEqual([], self.events())
        self.assertEqual(native.PERIOD, self.status().beat_period_ns,
            'the CLEAR frames around the band frames complete the fit')
        command = self.next_move(terrain)
        self.assertEqual(1, command.direction)
        self.moved(terrain, command)
        self.quiet(1, 1)

    def test_TEST152_band_frames_between_steps_and_under_a_reserved_step(self):
        terrain = self.fit_clear(passage.passage_room((-3, 0)))
        first = self.next_move(terrain)
        terrain = self.moved(terrain, first)
        self.assertEqual(0, self.later(self.uncertain(terrain)))
        self.quiet(1, 1)
        self.assertEqual([], [e for e in self.events() if e.command.id > first.id])
        following = self.next_move(terrain)
        self.assertEqual((1, following.id), (self.status().input_state,
            self.status().current_command_id))
        self.assertEqual(0, self.later(self.uncertain(terrain), amount=2_000_000))
        self.assertEqual((0, 1, following.id), (self.status().reason,
            self.status().input_state, self.status().current_command_id),
            'the reserved step stands on its CLEAR source; the band frame does not retire it')
        self.assertEqual([], [e for e in self.events() if e.command.id > first.id and e.outcome])
        self.moved(terrain, following)
        self.quiet(2, 2)

    def test_TEST152_overlap_gold_items_and_protection_keep_their_handling(self):
        for fault in ('overlap', 'item', 'protected', 'gold_tile'):
            with self.subTest(fault=fault):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                changed = deepcopy(terrain)
                options = {}
                if fault == 'overlap':
                    options = {'start': self.status().last_capture_end_ns-1}
                elif fault == 'item':
                    changed.tiles[(1, 1)] = 'item'
                elif fault == 'protected':
                    changed.protected.add((1, 1))
                elif fault == 'gold_tile':
                    changed.tiles[(1, 1)] = 'gold'
                self.later(self.uncertain(changed), **options)
                self.assertEqual(13 if fault in ('item', 'protected') else 17, self.status().reason,
                    'only a proper new frame that says nothing but "gold uncertain" is discarded;'
                    ' goods evidence stays PARTIAL_GOODS, anything else stays SCREEN')
                self.assertEqual((1, 1), (self.status().inputs, self.status().moves))

    def test_TEST152_a_band_frame_that_shows_news_is_not_discarded(self):
        # Review P2-3: the frame must say nothing new but "gold uncertain".
        # Its cells keep the still-view rule (TEST149) against the accepted
        # scene; any other change keeps the existing handling (SCREEN).
        cases = (('near', None, (0, 1), 'stone', 17),
                 ('far door', None, (2, -2), 'door', 17),
                 ('destination', 'reserved', (-2, 1), 'stone', 17),
                 ('far flicker', None, (2, -2), 'dirt', 0),
                 ('far flicker', 'reserved', (2, -2), 'dirt', 0))
        for name, reserved, cell, kind, reason in cases:
            with self.subTest(change=name, reserved=reserved):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                state = 0
                if reserved:
                    following = self.next_move(terrain)
                    self.assertEqual(1, following.direction)
                    state = 1
                self.assertNotEqual(kind, terrain.tiles.get(cell))
                changed = deepcopy(terrain)
                changed.tiles[cell] = kind
                self.later(self.uncertain(changed), amount=2_000_000)
                self.assertEqual(reason, self.status().reason)
                self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
                if not reason:
                    self.assertEqual(state, self.status().input_state)

    def test_TEST152_a_band_frame_under_the_first_step_ticket(self):
        # Review P2-3: before rule A the FR-091 path revoked this ticket.
        terrain = self.settled(fitted=True)
        command = self.next_move(terrain)
        self.assertEqual((1, command.id), (self.status().input_state,
            self.status().current_command_id))
        self.assertEqual(0, self.later(self.uncertain(terrain), amount=2_000_000))
        self.assertEqual((0, 1, command.id), (self.status().reason,
            self.status().input_state, self.status().current_command_id))
        self.assertEqual([], [e for e in self.events() if e.outcome])
        self.moved(terrain, command)
        self.quiet(1, 1)

    def test_TEST152_a_begun_input_keeps_the_acknowledgement_rules(self):
        terrain = self.fit_clear(passage.passage_room((-3, 0)))
        command = self.next_move(terrain)
        self.now = command.not_before_ns
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, command.id, self.now, 1, 0, 1))
        self.assertEqual(2, self.status().input_state)
        discarded = self.status().discarded_frames
        self.later(self.uncertain(terrain), amount=1_000_000)
        self.assertEqual((2, discarded+1), (self.status().input_state, self.status().discarded_frames),
            'a begun input discards every frame already, before this rule')
        self.now += 50_000_000
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, self.now, 1))
        self.prefix = command.id
        self.assertEqual(3, self.status().input_state)


for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'scene',
              'observe', 'fit_clear', 'next_operation', 'next_move', 'moved',
              'recovery', 'recovery_samples', 'all_public_bytes',
              'reject_old_callbacks_without_mutation', 'new_uptime'):
    setattr(NativeGoldBand152Tests, _name, getattr(view.NativeView074Tests, _name))


if __name__ == '__main__':
    unittest.main()
