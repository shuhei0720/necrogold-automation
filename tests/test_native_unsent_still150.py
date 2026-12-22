"""TEST150: a known-unsent walking ticket recovers under the still-view rule.

TEST149 lap 1 (f9c7b377, call 1104): a live MOVE ticket issued under the
observation refresh was never begun (the client dispatched 10.79 ms after
not_before, past its 10 ms window) and came back complete(0) after its
deadline.  The player stood still (motion 115->118 BLOCKED, zero shift) and
the decision was the same, but two far cells read differently ((-4,2) and
(4,4) dirt->stone, during the floor-start text).  The recovery demanded
identical tiles and the run stopped with CAPTURE.

The rule is the TEST149 still-view cell rule (still_view_tiles): the frames
of a player standing still may differ only in far terrain readings; the 3x3
of the player and of the step's destination, protection, GOLD, DOOR and ITEM
stay identical.  The recovery keeps all its own premises (unstarted ticket,
expired deadline, same choice, BLOCKED zero motion, budgets).

The primary positive case goes through the public entries: an observation
committed 2.3 ms after not_before (as on the phone) with a single far reading
keeps the ticket live, and the late complete(0) then recovers.  The C-state
fixture (test150_latest_scene) places a later frame directly into the
controller's latest Scene while the ticket is live; it is not a production
entry point and isolates one guard at a time (motion, destination 3x3).
Neither is a replay of the phone run.

The same recovery serves the passage ticket (TEST076) and the opened-entry
partial ticket (TEST093) with their own premises unchanged.
"""
import ctypes as C
from copy import deepcopy
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tests import test_native_controller as fixture
from tests import test_native_recovery as fixture_recovery
from tests import test_native_unsent_continuous as unsent
from tests import test_native_passage_unsent076 as passage076
from tests import test_native_opened_entry093 as opened093
from tests import test_native_observation072 as observation
from tests.test_native_one_press151 import gate_corridor
from tests.native_layers import without_unsent_replan


SHIM = r'''
int test150_latest_scene(NG2Controller*p,const NG2Scene*s){
    NG2ControllerEvent*e=event(p);
    /* A private fixture of the TEST149 lap-1 state, not a production entry. */
    if(!p||!s||!e||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||e->command.id!=p->command.id||e->begin_ns||e->outcome)return 0;
    p->scene=*s;return 1;
}
/* TEST152: a private fixture that turns the reserved decision of the live
 * ticket into a different press (another direction), not a production entry. */
void test152_turn_reserved_press(NG2Controller*p){
    p->command_choice.direction=p->command_choice.direction==3?1:3;
}
'''


class _Core150:
    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='unsent-still150-')
        directory = Path(cls.source_directory.name)
        for path in fixture_recovery.CORE.glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        controller = directory / 'NG2Controller.c'
        baseline = os.environ.get('NECRO_TEST150_BASELINE_CONTROLLER')
        if baseline:
            shutil.copyfile(baseline, controller)
        with controller.open('a') as output:
            output.write('\n' + SHIM)
        previous = fixture_recovery.CORE
        try:
            fixture_recovery.CORE = directory
            fixture_recovery.NativeRecoveryTests.setUpClass.__func__(cls)
        finally:
            fixture_recovery.CORE = previous
        cls.lib.test150_latest_scene.argtypes = [C.c_void_p, C.POINTER(fixture.Scene)]

    @classmethod
    def tearDownClass(cls):
        fixture_recovery.NativeRecoveryTests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST152_a_far_reading_that_changes_the_latest_press_is_not_recovered',
    'test_structure_or_a_near_change_is_not_a_still_view')
class NativeUnsentStill150Tests(_Core150, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.ng2_choose.argtypes = [C.POINTER(fixture.Scene), C.c_int32, C.c_int32,
            C.POINTER(C.c_uint16), C.c_size_t, C.POINTER(observation.Entrance),
            C.POINTER(observation.Decision)]
        cls.lib.ng2_motion.argtypes = [C.POINTER(fixture.Scene), C.POINTER(fixture.Scene),
            C.c_int32, C.POINTER(observation.Motion)]

    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'motion_wait', 'recovery', 'ack', 'fit', 'next_move', 'fresh_engine',
                  'publish_procedural_candidate', 'continuous_walk', 'scene_details',
                  'observed_result', 'armed', 'late_complete', 'assert_retired',
                  'next_recovery_ticket'):
        locals()[_name] = getattr(unsent.NativeUnsentContinuousTests, _name)
    del _name
    choice = observation.NativeObservation072Tests.choice
    motion = observation.NativeObservation072Tests.motion

    def latest(self, terrain):
        frame = self.scene(2, 2, terrain, beat=True)
        self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))

    def assert_not_recovered(self, command, message):
        s = self.status()
        self.assertEqual((6, 6, 0), (s.reason, s.phase, self.recovery().post_move_reacquisitions),
                         message)
        row = next(e for e in self.events() if e.command.id == command.id)
        self.assertEqual(0, row.begin_ns)

    def test_far_terrain_readings_retire_the_unsent_ticket(self):
        # TEST149 lap 1: far dirt read as stone, and the reverse, while still.
        terrain, command = self.armed()
        later = deepcopy(terrain)
        later.tiles.update({(-4, -2): 'dirt', (5, 1): 'dirt', (-6, 3): 'stone', (8, -4): 'floor'})
        self.latest(later)
        self.assertEqual(1, self.late_complete(command))
        self.assert_retired(command)
        new = self.next_recovery_ticket(later)
        self.assertNotEqual(command.id, new.id)
        self.assertEqual((2, 2), (self.status().inputs, self.status().moves))

    def test_structure_or_a_near_change_is_not_a_still_view(self):
        for name, change in (
                ('player 3x3', {(1, 1): 'stone'}),
                ('destination 3x3', {(1, -2): 'stone'}),
                ('far gold', {(-7, 2): 'gold'}),
                ('far door', {(7, 2): 'door'}),
                ('far item', {(-8, -3): 'item'})):
            with self.subTest(change=name):
                self.fresh_engine(); terrain, command = self.armed()
                later = deepcopy(terrain); later.tiles.update(change)
                self.latest(later)
                self.late_complete(command)
                self.assert_not_recovered(command, f'{name} is a structure or near change')

    def test_lap1_public_path_far_reading_then_late_complete_recovers(self):
        # TEST149 lap 1 path through the public entries: the observation was
        # committed 2.3 ms after not_before, kept the ticket live, and the
        # ticket came back complete(0) after its deadline.  The old
        # controller stops here with CAPTURE (reason 6).
        for change in ({(-2, -3): 'dirt'}, {(2, 0): 'floor'}):
            with self.subTest(change=change):
                self.fresh_engine(); terrain, command = self.armed()
                later = deepcopy(terrain); later.tiles.update(change)
                self.now = command.not_before_ns + 2_300_000
                self.assertEqual(1, self.observe_actual(self.scene(2, 2, later, beat=True),
                    start=self.now - 34_000_000, end=self.now - 23_000_000))
                s = self.status()
                self.assertEqual((0, 1, command.id), (s.reason, s.input_state, s.current_command_id),
                                 'the far reading keeps the live ticket (as on the phone)')
                self.assertEqual(1, self.late_complete(command))
                self.assert_retired(command)
                new = self.next_recovery_ticket(later)
                self.assertNotEqual(command.id, new.id)
                self.assertEqual((2, 2), (self.status().inputs, self.status().moves))

    def test_TEST152_a_far_reading_that_changes_the_latest_press_is_not_recovered(self):
        # Review of the diff (P1-3): the recovery compares the press chosen on
        # the source frame with the latest frame's (same_step(&before,&latest)),
        # not only with the ticket's. Each far STONE reading is a still frame
        # (still-view rule, BLOCKED zero motion) on which the chooser picks
        # another gate target, another route rule or another direction (the
        # gate corridors of TEST151's review P1-2); the source frame's press
        # is the ticket's. A passage ticket cannot isolate this comparison:
        # its safe_step already demands the same direction, reason 10 and
        # FLOOR on both frames.
        cases = (('target', 'below', 2, (-4, 0)), ('route rule', None, 2, (-4, 0)),
                 ('direction', 'right', 1, (-6, 0)))
        for name, gate, moves, cell in cases:
            with self.subTest(change=name):
                self.fresh_engine()
                terrain, command = fixture.NativeControllerTests.continuous_walk(
                    self, moves=moves, terrain=gate_corridor(gate))
                later = deepcopy(terrain); later.tiles[cell] = 'stone'
                self.assertNotEqual(self.choice(terrain), self.choice(later))
                self.assertEqual((2, 0, 0), self.motion(terrain, later, command.direction))
                self.latest(later)
                self.late_complete(command)
                self.assert_not_recovered(command, f'{name}: the latest press differs')

    def test_a_moved_signature_alone_keeps_the_ticket_unrecovered(self):
        # Isolates the motion premise: the tiles pass the still-view rule
        # (one far reading), only the signature says the view moved.
        terrain, command = self.armed()
        later = deepcopy(terrain); later.tiles[(-2, -3)] = 'dirt'
        frame = self.scene(2, 2, later, beat=True)
        frame.signature[:] = bytes(self.scene(2, 2, fixture.translated(terrain, command.direction),
                                              beat=True).signature)
        self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
        self.late_complete(command)
        self.assert_not_recovered(command, 'a moved signature is not a still player')

    def test_a_moved_view_with_far_readings_is_not_recovered(self):
        terrain, command = self.armed()
        moved = fixture.translated(terrain, command.direction)
        moved.tiles.update({(-4, -1): 'dirt'})
        self.latest(moved)
        self.late_complete(command)
        self.assert_not_recovered(command, 'a moved view is not a still player')


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_a_destination_3x3_reading_keeps_the_passage_ticket_unrecovered',
    'test_a_reading_that_changes_the_decision_keeps_the_passage_ticket_unrecovered',
    'test_near_or_structure_change_keeps_the_passage_ticket_unrecovered')
class PassageUnsentStill150Tests(_Core150, unittest.TestCase):
    """The TEST076 passage ticket under the same rule.

    A passage ticket's in-time observation already continues through far
    terrain readings (quiet_passage_observation, TEST072). Its late recovery
    demanded identical tiles; it now uses the one still-view cell rule too,
    with the passage premises (passage floor, safe step, no protected cell or
    ITEM, the same choice, BLOCKED zero motion) unchanged.
    """
    for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'motion_wait',
                  'recovery', 'scene', 'observe', 'fit_clear', 'next_operation', 'next_move',
                  'moved', 'armed', 'late', 'assert_retired', 'next_recovery'):
        locals()[_name] = getattr(passage076.NativePassageUnsent076Tests, _name)
    del _name

    def test_far_terrain_reading_retires_the_unsent_passage_ticket(self):
        for entry in ('complete', 'observe'):
            with self.subTest(entry=entry):
                self.fresh_engine()
                terrain, command = self.armed()
                later = deepcopy(terrain)
                later.tiles[(-10, 4)] = 'stone'
                if entry == 'complete':
                    self.now += 2
                    self.assertEqual(1, self.observe(later))
                    self.assertEqual(0, self.status().reason, 'the in-time observation is quiet')
                    self.assertEqual(1, self.late(command))
                else:
                    self.assertEqual(1, self.late(command, 'observe', scene=later))
                self.assert_retired(command, (1, 1))
                new = self.next_recovery(later)
                self.assertGreater(new.id, command.id)
                self.assertEqual((command.direction, 1, 1),
                    (new.direction, self.status().inputs, self.status().moves))

    def test_a_destination_3x3_reading_keeps_the_passage_ticket_unrecovered(self):
        # Isolates the destination 3x3 of the still-view rule: the cells
        # (-1,-2)/(1,-2) are next to the step's destination (0,-1), outside
        # the player's 3x3, and far readings elsewhere would be allowed.
        for change in ({(1, -2): 'stone'}, {(-1, -2): 'stone'}, {(1, -2): 'floor'}):
            with self.subTest(change=change):
                self.fresh_engine()
                terrain, command = self.armed()
                later = deepcopy(terrain); later.tiles.update(change)
                frame = self.scene(later)
                self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
                self.late(command)
                s = self.status()
                self.assertEqual((6, 0, 1, 1), (s.reason, self.recovery().post_move_reacquisitions,
                                                s.inputs, s.moves))

    def test_a_reading_that_changes_the_decision_keeps_the_passage_ticket_unrecovered(self):
        # Isolates the same-press premise: (0,-3), the passage beyond its
        # mouth (0,-2), lies outside both 3x3s, so the still-view rule allows
        # its reading to differ.
        # TEST152 premise change: that reading moves only the remote target of
        # the same press UP onto FLOOR (reason 10), which is the same press
        # (same_passage_press) and recovers (next test). The decision change
        # this test refuses is now a different press: the fixture turns the
        # ticket's reserved decision to another direction. (The comparison
        # with the latest frame's press is pinned on the walking ticket:
        # NativeUnsentStill150Tests, review of the diff P1-3.)
        self.lib.test152_turn_reserved_press.argtypes = [C.c_void_p]
        for kind in ('dirt', 'stone', None):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain, command = self.armed()
                later = deepcopy(terrain)
                if kind is None:
                    del later.tiles[(0, -3)]
                else:
                    later.tiles[(0, -3)] = kind
                frame = self.scene(later)
                self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
                self.lib.test152_turn_reserved_press(self.engine)
                self.late(command)
                s = self.status()
                self.assertEqual((6, 0, 1, 1), (s.reason, self.recovery().post_move_reacquisitions,
                                                s.inputs, s.moves))

    def test_TEST152_a_reading_that_moves_only_the_target_recovers_the_passage_ticket(self):
        # TEST151 lap 4 (9a0bbc99) on the late path: the reading of (0,-3)
        # moves the passage target from (0,-3) to (0,-2) while the step stays
        # one press UP onto FLOOR (reason 10). The press is the same, so the
        # unsent ticket recovers like a far reading (still-view rule, BLOCKED
        # zero motion and the other premises unchanged).
        for kind in ('dirt', 'stone', None):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain, command = self.armed()
                later = deepcopy(terrain)
                if kind is None:
                    del later.tiles[(0, -3)]
                else:
                    later.tiles[(0, -3)] = kind
                frame = self.scene(later)
                self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
                self.assertEqual(1, self.late(command))
                self.assert_retired(command, (1, 1))
                new = self.next_recovery(later)
                self.assertGreater(new.id, command.id)
                self.assertEqual((command.direction, 1, 1),
                    (new.direction, self.status().inputs, self.status().moves))

    def test_near_or_structure_change_keeps_the_passage_ticket_unrecovered(self):
        # An in-time far DOOR already withdraws the live ticket at that
        # observation (old and new controllers alike); its late case is the
        # expired observation itself.
        for name, change, entries in (('player 3x3', {(1, 1): 'stone'}, ('complete', 'observe')),
                                      ('far door', {(-10, 4): 'door'}, ('observe',))):
            for entry in entries:
                with self.subTest(change=name, entry=entry):
                    self.fresh_engine()
                    terrain, command = self.armed()
                    later = deepcopy(terrain)
                    later.tiles.update(change)
                    if entry == 'complete':
                        self.now += 2
                        self.observe(later)
                        self.late(command)
                    else:
                        self.late(command, 'observe', scene=later)
                    self.assertEqual((0, 1, 1),
                        (self.recovery().post_move_reacquisitions,
                         self.status().inputs, self.status().moves))
                    self.assertNotEqual(0, self.status().reason)



class PartialUnsentStill150Tests(_Core150, unittest.TestCase):
    """The TEST093 opened-entry partial ticket under the same rule.

    After the revalidated partial entry, an in-time observation with a far
    terrain reading keeps the ticket live; at its deadline the recovery used
    to demand identical tiles and stopped with LATE.  It now uses the one
    still-view cell rule (with its TEST149 shop-wall clause); the partial
    premises (PARTIAL goods in both frames, opened-entry floor, same choice,
    BLOCKED zero motion) and the requirement of a capture begun after the
    retirement before any new input are unchanged.
    """
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lib.ng2_choose.argtypes = [C.POINTER(fixture.Scene), C.c_int32, C.c_int32,
            C.POINTER(C.c_uint16), C.c_size_t, C.POINTER(observation.Entrance),
            C.POINTER(observation.Decision)]
        cls.lib.ng2_motion.argtypes = [C.POINTER(fixture.Scene), C.POINTER(fixture.Scene),
            C.c_int32, C.POINTER(observation.Motion)]

    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'motion_wait', 'recovery', 'ack', 'fit', 'next_move', 'fresh_engine', 'observed_result',
                  'publish_procedural_candidate', 'preparation_epoch', 'choice', 'motion',
                  'opened', 'project_top', 'changed', 'revalidate', 'scene_details'):
        locals()[_name] = getattr(opened093.NativeOpenedEntry093Tests, _name)
    del _name

    def opened_shop(self, dirt=()):
        """opened() inside a shop box (ng2_shop_box: GOLD side walls x=-3/3,
        seven wide, and a GOLD bottom row with the door); ``dirt`` names wall
        cells (before the first step) that read as dirt."""
        textured = fixture.textured
        def walls(tiles, *args, **kwargs):
            tiles = dict(tiles)
            for y in range(-6, -1):
                tiles[(-3, y)] = tiles[(3, y)] = 'gold'
            tiles[(-2, -2)] = tiles[(2, -2)] = 'gold'
            tiles.update({cell: 'dirt' for cell in dirt})
            return textured(tiles, *args, **kwargs)
        fixture.textured = walls
        try:
            return self.opened()
        finally:
            fixture.textured = textured

    def live_after_revalidation(self, change, opened=None):
        self.fresh_engine()
        terrain, old = (opened or self.opened)()
        changed = self.changed(terrain)
        new, state = self.revalidate(terrain, changed, old)
        latest = deepcopy(changed)
        for cell, kind in change.items():
            if kind is None:
                latest.tiles.pop(cell, None)
            else:
                latest.tiles[cell] = kind
        self.now = new.deadline_ns - 30_000_000
        self.assertEqual(1, self.observe_actual(self.scene(2, 2, latest, beat=True)))
        return latest, new, state

    def expire(self, change, opened=None):
        latest, new, state = self.live_after_revalidation(change, opened)
        s = self.status()
        self.assertEqual((0, 1, new.id), (s.reason, s.input_state, s.current_command_id),
                         'the far reading keeps the live partial ticket')
        self.now = new.deadline_ns + 1
        self.tick()
        return latest, new, state

    def test_far_reading_retires_the_expired_partial_entry(self):
        # (-4,2) and (5,1) are unread cells away from both 3x3s.
        for change in ({(-4, 2): 'dirt'}, {(-4, 2): 'dirt', (5, 1): 'stone'}):
            with self.subTest(change=change):
                latest, new, state = self.expire(change)
                s = self.status()
                self.assertEqual((0, 0, 1), (s.reason, s.input_state,
                                             self.recovery().post_move_reacquisitions),
                                 'an expired unsent partial entry withdraws into reacquisition')
                self.assertEqual((state.inputs, state.moves), (s.inputs, s.moves))
                self.assertNotEqual(4, self.tick()[1].kind, 'no new input before a fresh capture')
                self.now += 1_000_000
                self.observe_actual(self.scene(2, 2, latest, beat=True))
                following = self.next_move(latest)
                self.assertGreater(following.target_ns, new.target_ns)
                self.assertEqual(new.ordinal, following.ordinal)
                self.assertEqual((state.inputs, state.moves), (self.status().inputs, self.status().moves))

    def test_shop_wall_reading_retires_the_expired_partial_entry(self):
        # FR-149-SHOP-WALL on this path: in a shop box a wall cell read as
        # dirt may read as GOLD, STONE or unknown in the latest frame.  The
        # old controller stops with LATE.  Cells after the first step:
        # (3,-4)/(-3,-2) side walls, (2,-1) the bottom row beside the door
        # frame; the frame cells (+-1,-1) must read GOLD for the door.
        for before, after, kind in (((3, -5), (3, -4), 'gold'), ((3, -5), (3, -4), 'stone'),
                                    ((-3, -3), (-3, -2), None), ((2, -2), (2, -1), 'gold')):
            with self.subTest(cell=after, kind=kind):
                opened = lambda: self.opened_shop((before,))  # noqa: E731
                latest, new, state = self.expire({after: kind}, opened)
                s = self.status()
                self.assertEqual((0, 0, 1), (s.reason, s.input_state,
                                             self.recovery().post_move_reacquisitions))
                self.assertEqual((state.inputs, state.moves), (s.inputs, s.moves))

    def test_shop_wall_read_as_a_door_is_not_a_still_view(self):
        # A second door is a change (one shop door, TEST149); the in-time
        # observation already stops (old and new controllers alike).
        latest, new, state = self.live_after_revalidation(
            {(3, -4): 'door'}, lambda: self.opened_shop(((3, -5),)))
        self.now = new.deadline_ns + 1
        self.tick()
        s = self.status()
        self.assertEqual((17, 0), (s.reason, self.recovery().post_move_reacquisitions))
        self.assertEqual((state.inputs, state.moves), (s.inputs, s.moves))

    def test_far_structure_reading_keeps_the_partial_entry_late(self):
        latest, new, state = self.expire({(-7, 2): 'gold'})
        s = self.status()
        self.assertEqual((9, 0), (s.reason, self.recovery().post_move_reacquisitions),
                         'a GOLD reading is a structure change, not a still view')
        self.assertEqual((state.inputs, state.moves), (s.inputs, s.moves))

if __name__ == '__main__':
    unittest.main()
