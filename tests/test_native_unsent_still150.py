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

The C-state fixture places the later frame directly into the controller's
latest Scene while the ticket is live, as the device's observation refresh
did; it is not a production entry point and not a replay of the phone run.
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


SHIM = r'''
int test150_latest_scene(NG2Controller*p,const NG2Scene*s){
    NG2ControllerEvent*e=event(p);
    /* A private fixture of the TEST149 lap-1 state, not a production entry. */
    if(!p||!s||!e||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||e->command.id!=p->command.id||e->begin_ns||e->outcome)return 0;
    p->scene=*s;return 1;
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


class NativeUnsentStill150Tests(_Core150, unittest.TestCase):
    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'motion_wait', 'recovery', 'ack', 'fit', 'next_move', 'fresh_engine',
                  'publish_procedural_candidate', 'continuous_walk', 'scene_details',
                  'observed_result', 'armed', 'late_complete', 'assert_retired',
                  'next_recovery_ticket'):
        locals()[_name] = getattr(unsent.NativeUnsentContinuousTests, _name)
    del _name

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

    def test_a_moved_view_with_far_readings_is_not_recovered(self):
        terrain, command = self.armed()
        moved = fixture.translated(terrain, command.direction)
        moved.tiles.update({(-4, -1): 'dirt'})
        self.latest(moved)
        self.late_complete(command)
        self.assert_not_recovered(command, 'a moved view is not a still player')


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


if __name__ == '__main__':
    unittest.main()
