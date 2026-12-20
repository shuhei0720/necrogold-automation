"""TEST161: the first step's quiet check uses the one still-view cell rule.

TEST160 lap 3 (run fa33baea): the published first step LEFT waited for its
beat while green slimes bounced far to the right.  Their bodies and hearts
made far wall cells read DIRT, then STONE, then UNKNOWN, three frames in a
row, the player standing still (zero image motion, the same choice in every
frame).  The initial ticket's quiet check (TEST064 quiet_initial_observation)
accepted only UNKNOWN, FLOOR and DIRT changes, so each frame with a far
STONE re-planned the first step; after the two allowed re-plans the third
frame stopped the run with `screen` (FR-160-INITIAL-STILL-VIEW).  Every
other place that waits while the player stands still compares two views by
the TEST149 rule (FR-149-STILL-VIEW): protection unchanged, nothing changed
in the 3x3 of the player and of the destination, elsewhere only UNKNOWN,
FLOOR, DIRT and STONE readings.  The initial check now uses the same rule;
its own premises (publication window, same gold candidate, same protection,
the same choice in the frozen and the latest frame, zero image motion, safe
step in both) are unchanged.

Public C calls on procedural terrain; not a replay of the phone's frames.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_device061 as device061

MS = 1_000_000


class NativeInitialStillView161Tests(unittest.TestCase):
    setUpClass = classmethod(device061.NativeDevice061Tests.setUpClass.__func__)
    tearDownClass = classmethod(device061.NativeDevice061Tests.tearDownClass.__func__)
    setUp = device061.NativeDevice061Tests.setUp
    initial = device061.NativeDevice061Tests.initial
    observe_at = device061.NativeDevice061Tests.observe_at
    choice = device061.NativeDevice061Tests.choice
    assert_same_ticket = device061.NativeDevice061Tests.assert_same_ticket

    # Outside the 3x3 of the player (0,0) and of the destination (-1,0).
    FAR = ((10, -1), (9, 0), (-4, 2), (6, 3))

    def frozen(self):
        return (b''.join(bytes(e) for e in self.fx.events()), bytes(self.fx.motion_wait()))

    def test_far_stone_readings_keep_the_published_ticket_without_a_replan(self):
        # The fa33baea sequence: a far cell reads DIRT, STONE, UNKNOWN, STONE
        # in successive frames before the first beat.
        for cell in self.FAR:
            with self.subTest(cell=cell):
                self.fx.fresh_engine()
                terrain, command = self.initial()
                events, wait = self.frozen()
                offsets = (-90 * MS, -60 * MS, -30 * MS, -4 * MS)
                for offset, reading in zip(offsets, ('stone', None, 'dirt', 'stone')):
                    changed = deepcopy(terrain)
                    if reading is None:
                        changed.tiles.pop(cell, None)
                    else:
                        changed.tiles[cell] = reading
                    self.assertEqual(self.choice(terrain), self.choice(changed))
                    self.observe_at(changed, command.not_before_ns + offset)
                    self.assert_same_ticket(command, events, wait)
                    self.assertEqual([], self.fx.scene_changes(),
                                     'a far reading is no re-plan of the first step')
                    self.assertEqual((0, 0), (self.fx.tick()[0], self.fx.status().inputs))
                # The step itself still needs its ACK and a real unit move.
                self.fx.ack(command)
                self.assertEqual((1, 0), (self.fx.status().inputs, self.fx.status().moves),
                                 'ACK is not displacement')
                self.fx.observed_result(command, fixture.translated(changed, 1))
                self.assertEqual((1, 1, 1), (self.fx.status().inputs, self.fx.status().moves,
                                             self.fx.status().lead_confirmed))

    def test_changes_the_rule_refuses_still_leave_the_ticket(self):
        # The same rule's refusals: the 3x3 of the player and of the
        # destination, structure (GOLD, DOOR, ITEM), protection, a far STONE
        # that changes the route, and image motion.
        for case in ('near_player_stone', 'near_destination_stone', 'far_door', 'far_item',
                     'far_gold', 'protected', 'route_stone', 'moved'):
            with self.subTest(case=case):
                self.fx.fresh_engine()
                terrain, command = self.initial()
                changed = deepcopy(terrain)
                changed.tiles[(10, -1)] = 'stone'
                if case == 'near_player_stone':
                    changed.tiles[(1, 1)] = 'stone'
                elif case == 'near_destination_stone':
                    changed.tiles[(-2, 1)] = 'stone'
                elif case in ('far_door', 'far_item', 'far_gold'):
                    changed.tiles[(6, 3)] = case[4:]
                elif case == 'protected':
                    changed.protected.add((6, 3))
                elif case == 'route_stone':
                    changed.tiles[(-4, 0)] = 'stone'
                else:
                    changed.signature = fixture.translated(terrain, 1, 9).signature
                self.observe_at(changed, command.not_before_ns - 30 * MS)
                self.fx.tick()
                self.assertNotEqual(command.id, self.fx.status().current_command_id,
                    'a change the still-view rule refuses must not keep the old ticket')
                self.assertEqual(0, self.fx.lib.ng2_controller_begin(
                    self.fx.engine, command.id, command.not_before_ns, 1, 0, 1))
                self.assertEqual((0, 0), (self.fx.status().inputs, self.fx.status().moves))


if __name__ == '__main__':
    unittest.main()
