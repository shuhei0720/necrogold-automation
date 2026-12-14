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


SHIM = r'''
int test150_latest_scene(NG2Controller*p,const NG2Scene*s){
    NG2ControllerEvent*e=event(p);
    /* A private fixture of the TEST149 lap-1 state, not a production entry. */
    if(!p||!s||!e||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||e->command.id!=p->command.id||e->begin_ns||e->outcome)return 0;
    p->scene=*s;return 1;
}
'''


class NativeUnsentStill150Tests(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
