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
import ctypes as C
import unittest

from tests import test_native_controller as native
from tests import test_native_gold_band152 as band
from tests import test_native_passage072 as passage
from tests import test_native_passage_reissue_unsent153 as reissue
from tests import test_native_passage_source119 as source
from tests import test_native_route_observation120 as route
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

    def public_state(self):
        """Every public value of the status, the recovery record and the event list."""
        status = self.status()
        fields = {name: getattr(status, name) for name, _ in status._fields_
                  if not hasattr(getattr(status, name), '_length_')}
        arrays = {name: bytes(getattr(status, name)) for name, _ in status._fields_
                  if hasattr(getattr(status, name), '_length_')}
        return fields, arrays, bytes(self.recovery()), [bytes(event) for event in self.events()]

    def test_TEST163_between_steps_with_nothing_reserved(self):
        for name, cell, kind in (('near', (0, 1), 'stone'), ('far door', (2, -2), 'door')):
            with self.subTest(change=name):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                self.assertEqual((0, 0), (self.status().input_state, self.status().current_command_id))
                discarded = self.status().discarded_frames
                before = self.public_state()
                self.assertEqual(0, self.later(self.uncertain(self.changed(terrain, cell, kind)),
                    amount=2_000_000))
                after = self.public_state()
                # Review of TEST163 (coverage, P1-9): the frame is counted and nothing else changes.
                self.assertEqual({'capture_count': 1, 'discarded_frames': 1},
                    {key: after[0][key]-before[0][key] for key in before[0] if after[0][key] != before[0][key]})
                self.assertEqual(before[1:], after[1:], 'the accepted scene, the recovery record and the events stay')
                self.quiet(1, 1)
                self.assertEqual(discarded+1, self.status().discarded_frames)
                following = self.next_move(terrain)
                self.assertEqual(1, following.direction)
                self.moved(terrain, following)
                self.quiet(2, 2)

    def begin(self, command, now):
        return self.lib.ng2_controller_begin(self.engine, command.id, now, 1, 0, 1)

    def waiting_for_the_slot(self, first, lead=130_000_000):
        """Nothing reserved, clear frames until `lead` before the step's send time."""
        terrain = self.fit_clear(passage.passage_room((-3, 0)))
        if not first:
            terrain = self.moved(terrain, self.next_move(terrain))
        for _ in range(200):
            self.assertEqual(0, self.tick()[0], 'no step is reserved this early')
            status = self.status()
            if status.next_target_ns:
                not_before = status.next_target_ns-status.lead_ns
                if not_before-self.now <= lead+10_000_000:
                    break
                self.now = min(self.now+30_000_000, not_before-lead)
            else:
                self.now += 30_000_000
            self.assertEqual(1, self.observe(terrain))
        else:
            self.fail('the slot was not planned')
        self.assertEqual((0, 0, 0), (self.status().reason, self.status().input_state,
                                     self.status().current_command_id))
        return terrain, not_before

    def reserved_step(self, until):
        """The first MOVE the ticks up to `until` return, or None."""
        while self.now <= until and not self.status().reason:
            ready, command = self.tick()
            if ready:
                return command
            self.now += 5_000_000
        return None

    def test_TEST163_no_step_is_reserved_from_the_older_frame_after_a_dropped_frame(self):
        # Review of TEST163, round 2 (safety, finding 1): the dropped frame read the step's
        # destination as a wall, and the next tick reserved the step from the frame before it,
        # which BEGIN then accepted.  "The next frame decides": until a later frame is accepted
        # or agrees, no step is reserved; the slot's own rule decides when it passes.
        for first in (True, False):
            with self.subTest(first=first):
                self.fresh_engine()
                terrain, not_before = self.waiting_for_the_slot(first)
                accepted = self.status().last_capture_id
                discarded = self.status().discarded_frames
                self.now += 10_000_000
                self.assertEqual(0, self.observe(self.uncertain(self.changed(terrain, (-1, 0), 'stone'))))
                self.assertEqual((0, discarded+1, accepted), (self.status().reason,
                    self.status().discarded_frames, self.status().last_capture_id))
                self.assertEqual(0, self.tick()[0])
                # Inside the window in which the step would be reserved.
                self.now = not_before-95_000_000
                before = self.public_state()
                ready, command = self.tick()
                self.assertEqual((0, 0), (ready, command.kind), 'the step waits for the next frame')
                self.assertEqual(before, self.public_state(), 'the tick that waits changes nothing')
                command = self.reserved_step(not_before+20_000_000)
                self.assertIsNone(command, 'no frame came: nothing is sent from the frame before the dropped one')
                self.assertEqual((0, 0), (self.status().inputs, self.status().input_state) if first
                    else (self.status().inputs-1, self.status().input_state))
                if first:
                    # The first step's slot passed unreserved: the existing re-acquisition.
                    self.assertEqual((0, 4, 0), (self.status().reason, self.status().phase,
                                                 self.status().beat_period_ns))
                    self.assertEqual(1, self.recovery().initial_reacquisitions)
                else:
                    # Between steps the existing rule of an unreserved slot ends the run.
                    self.assertEqual(9, self.status().reason)

    def test_TEST163_the_next_frame_decides_the_step_after_a_dropped_frame(self):
        for first in (True, False):
            for following in ('clear same', 'clear wall', 'band same', 'band wall again'):
                with self.subTest(first=first, following=following):
                    self.fresh_engine()
                    terrain, not_before = self.waiting_for_the_slot(first)
                    accepted = self.status().last_capture_id
                    wall = self.changed(terrain, (-1, 0), 'stone')
                    self.now += 10_000_000
                    self.assertEqual(0, self.observe(self.uncertain(wall)))
                    self.assertEqual(0, self.tick()[0])
                    self.now += 30_000_000
                    frame = wall if 'wall' in following else terrain
                    scene = self.uncertain(frame) if following.startswith('band') else self.scene(frame)
                    self.assertEqual(int(following.startswith('clear')), self.observe(scene))
                    command = self.reserved_step(not_before-60_000_000)
                    if following.endswith('same'):
                        self.assertIsNotNone(command, 'the newest frame agrees: the step is reserved')
                    if following == 'clear same':
                        self.assertEqual((4, 1, self.number), (command.kind, command.direction,
                                                               command.source_capture_id))
                        self.assertEqual(1, self.begin(command, command.not_before_ns))
                    elif following == 'band same':
                        # A band frame that keeps the still-view cells is no news (TEST152):
                        # the newest frame agrees with the accepted scene again.
                        self.assertEqual((4, 1, accepted), (command.kind, command.direction,
                                                            command.source_capture_id))
                        self.assertEqual(1, self.begin(command, command.not_before_ns))
                    elif following == 'clear wall':
                        self.assertTrue(command is None or (command.kind, command.direction) != (4, 1),
                            'the accepted frame shows the wall: no step into it')
                    else:
                        self.assertIsNone(command, 'the newest frame still disagrees')
                        self.assertEqual(0, self.status().reason)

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

    def test_TEST163_a_far_flicker_in_a_band_frame_stays_no_news(self):
        # Review of TEST163 (coverage, P2-1): the two "far flicker" cases of TEST152's P2-3 test
        # (tests.test_native_gold_band152, now on the copy without this rule) on the product.
        for reserved in (False, True):
            with self.subTest(reserved=reserved):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                if reserved:
                    self.assertEqual(1, self.next_move(terrain).direction)
                discarded = self.status().discarded_frames
                self.later(self.uncertain(self.changed(terrain, (2, -2), 'dirt')), amount=2_000_000)
                self.assertEqual((0, 1, 1, int(reserved), discarded+1),
                    (self.status().reason, self.status().inputs, self.status().moves, self.status().input_state,
                     self.status().discarded_frames))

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


class CycleProfileIdleBand163Tests(NativeIdleBand163Tests):
    """Review of TEST163 (coverage, P1-7): the rule on the controller the app runs
    (the cycle profile).  A band frame that shows an item, a protected cell or a gold
    tile is not dropped there either; the same frame without them is."""

    def fresh_engine(self):
        self.now = native.SECOND+100_000_000
        self.number = self.prefix = 0
        create = self.lib.ng2_controller_create_cycle
        create.argtypes, create.restype = [C.c_uint64], C.c_void_p
        self.engine = create(native.SECOND)
        self.assertTrue(self.engine)
        self.addCleanup(self.lib.ng2_controller_destroy, self.engine)

    def setUp(self):
        self.fresh_engine()

    def test_TEST163_items_protection_and_gold_are_not_dropped_on_the_cycle_profile(self):
        for fault, dropped in (('none', 1), ('item', 0), ('protected', 0), ('gold_tile', 0)):
            with self.subTest(fault=fault):
                self.fresh_engine()
                terrain = self.fit_clear(passage.passage_room((-3, 0)))
                first = self.next_move(terrain)
                terrain = self.moved(terrain, first)
                frame = self.changed(terrain, (0, 1), 'stone')
                if fault == 'item':
                    frame.tiles[(1, 1)] = 'item'
                elif fault == 'protected':
                    frame.protected.add((1, 1))
                elif fault == 'gold_tile':
                    frame.tiles[(1, 1)] = 'gold'
                discarded = self.status().discarded_frames
                self.later(self.uncertain(frame), amount=2_000_000)
                self.assertEqual((0 if dropped else 17, dropped, 1, 1),
                    (self.status().reason, self.status().discarded_frames-discarded,
                     self.status().inputs, self.status().moves))


# The wait for the next frame runs on both controllers; the other cases above run on the plain one.
_ON_BOTH = ('test_TEST163_no_step_is_reserved_from_the_older_frame_after_a_dropped_frame',
            'test_TEST163_the_next_frame_decides_the_step_after_a_dropped_frame')
for _name in dir(NativeIdleBand163Tests):
    if _name.startswith('test_TEST163') and _name in vars(NativeIdleBand163Tests) and _name not in _ON_BOTH:
        setattr(CycleProfileIdleBand163Tests, _name, None)
del _name


class WithdrawnStepIdleBand163Tests(reissue.Reissued):
    """Review of TEST163 (safety, F1): a withdrawn step that waits to be issued again is not "nothing".

    TEST115's presend refresh retires a reserved, unsent passage step on a
    changed still frame and issues it again on its ticket from that frame.
    Between the two the input state is 0 and no command is current, so the
    first version of the TEST163 rule dropped a band frame there as well: the
    next tick then issued the step from the older frame although the dropped
    frame read its destination as a wall.  The drop is for a wait in which no
    step holds any authority; here the earlier rule decides as before TEST163.
    """

    def band(self, terrain):
        scene = self.scene(2, 0, terrain, beat=True)
        scene.gold_state, scene.gold_peak = 0, 100
        return scene

    def test_TEST163_a_band_frame_while_a_withdrawn_step_waits_is_not_dropped(self):
        for name, cell in (('the destination reads a wall', None), ('a cell beside the player changed', (1, 1))):
            with self.subTest(change=name):
                self.fresh_engine()
                _, changed, old = self.pending_refresh()
                self.now += 2
                self.assertEqual(1, self.observe(changed))
                self.assertEqual((0, 0, 0), (self.status().input_state, self.status().current_command_id,
                                             self.status().reason))
                frame = deepcopy(changed)
                cell = native.DIRS[old.direction] if cell is None else cell
                self.assertEqual('floor', frame.tiles.get(cell))
                frame.tiles[cell] = 'stone'
                discarded, moves = self.status().discarded_frames, self.status().moves
                self.now += 2
                self.observe(self.band(frame))
                self.assertEqual((17, discarded), (self.status().reason, self.status().discarded_frames),
                                 'the frame is judged by the rule in force before TEST163')
                ready, command = self.tick()
                self.assertNotEqual(4, command.kind if ready else 0, 'no step is issued from the older frame')
                self.assertEqual(moves, self.status().moves)

    def test_TEST163_the_same_band_frame_with_unchanged_cells_keeps_the_withdrawn_step(self):
        # TEST152's rule (still-view cells) is the one that stays in force here.
        _, changed, old = self.pending_refresh()
        self.now += 2
        self.assertEqual(1, self.observe(changed))
        discarded = self.status().discarded_frames
        self.now += 2
        self.observe(self.band(deepcopy(changed)))
        self.assertEqual((0, discarded+1), (self.status().reason, self.status().discarded_frames))
        ready, new = self.tick()
        self.assertEqual((1, 4, old.direction, old.target_ns), (ready, new.kind, new.direction, new.target_ns))


def fixture_of(base):
    """base's set-up and helpers without its tests (they run in their own module)."""
    return type(base.__name__, (base,), {name: None for name in dir(base) if name.startswith('test')})


class WithdrawnWaitIdleBand163Tests:
    """A wait in which a withdrawn step's replacement is being authorised is not "nothing" either.

    A reserved, unsent step that a changed frame retired waits for "a later
    independent pair" of frames (the bounded route wait of TEST119, the
    stationary hand-off of TEST120).  Once that proof is in, a tick issues the
    replacement, so a band frame that contradicts the wait's anchor has to
    reach the wait's own rule, as before TEST163.  The same band frame with
    unchanged cells is discarded by TEST152's rule, also as before.
    """

    def band_frame(self, terrain):
        raise NotImplementedError

    def waiting(self):
        raise NotImplementedError

    def test_TEST163_a_changed_band_frame_in_the_wait_is_judged_as_before(self):
        anchor = self.waiting()
        self.assertEqual((0, 0, 0), (self.status().input_state, self.status().current_command_id,
                                     self.status().reason))
        frame = deepcopy(anchor)
        cell = next(c for c, kind in sorted(frame.tiles.items())
                    if kind == 'floor' and abs(c[0])+abs(c[1]) == 1)
        frame.tiles[cell] = 'stone'
        discarded = self.status().discarded_frames
        self.now += 40_000_000
        native.NativeControllerTests.observe(self, self.band_frame(frame))
        self.assertEqual((17, discarded), (self.status().reason, self.status().discarded_frames))
        self.assertNotEqual(4, self.tick()[1].kind)

    def test_TEST163_the_same_band_frame_with_unchanged_cells_is_discarded_as_before(self):
        anchor = self.waiting()
        discarded = self.status().discarded_frames
        self.now += 40_000_000
        native.NativeControllerTests.observe(self, self.band_frame(deepcopy(anchor)))
        self.assertEqual((0, discarded+1), (self.status().reason, self.status().discarded_frames))
        self.assertEqual(0, self.tick()[0])


class RouteWaitIdleBand163Tests(WithdrawnWaitIdleBand163Tests, fixture_of(source.NativePassageSource119Tests)):
    """TEST119's bounded route wait (passage_wait_kind)."""

    def band_frame(self, terrain):
        frame = self.scene(2, 0, terrain, beat=True)
        frame.gold_state, frame.gold_peak = 0, 100
        return frame

    def waiting(self):
        changed, _old, _new = self.enter_route_wait()
        return changed


class StationaryHandoffIdleBand163Tests(WithdrawnWaitIdleBand163Tests,
                                        fixture_of(route.NativeRouteObservation120Tests)):
    """TEST120's stationary hand-off (the stationary wait with its gate refresh)."""

    def band_frame(self, terrain):
        frame = self.frame(terrain)
        frame.gold_state, frame.gold_peak = 0, 100
        return frame

    def waiting(self):
        anchor, _old = self.route_wait('stationary')
        return anchor


for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'scene',
              'observe', 'fit_clear', 'next_operation', 'next_move', 'moved',
              'recovery', 'recovery_samples', 'all_public_bytes',
              'reject_old_callbacks_without_mutation', 'new_uptime'):
    setattr(NativeIdleBand163Tests, _name, getattr(view.NativeView074Tests, _name))


if __name__ == '__main__':
    unittest.main()
