"""TEST144 a floor cell that is read as DIRT on some frames keeps the route.

Received f0e3d501 (build5029): on the way to a shop, the unlit floor cell
above a wall torch, world (1,-4), was read FLOOR and DIRT on alternate
frames (more than ten changes).  The route decision (reason 8, toward the
floor nearest the gold wall) changed its target with every change, the run
walked back and forth for 15 steps, and a DIRT->FLOOR change of that cell
finally stopped it with `screen`.  The user, from the screen: no wall has
to be dug there; it is floor.

General rule: within one level the ground does not turn from FLOOR into
DIRT unless the player digs, and a dig happens once.  A cell whose reading
went back and forth between FLOOR and DIRT at least three times, and was read
FLOOR on at least two frames and on at least a third of its readings, while
the player's cell was known, is FLOOR for the route choice for the rest of
the level.  The Scene itself (comparisons, motion, safety checks), ITEM,
GOLD, STONE, DOOR, UNKNOWN and protection are kept as read.  A new level
(restart) forgets it.

Procedural Scenes through the public C callbacks; not phone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle094
from tests import test_native_observation072 as observation


FLICKER = (-1, -1)


def layout():
    return native.textured({
        (0, 0): 'floor', (0, -1): 'floor', FLICKER: 'floor', (-1, -2): 'floor', (-2, -3): 'gold',
        (-1, 0): 'dirt', (1, 0): 'floor', (2, 0): 'floor', (2, -1): 'floor', (-2, -1): 'dirt',
        (0, -2): 'dirt', (1, -1): 'stone', (5, 2): 'stone'})


def read_as(terrain, material, point=FLICKER):
    latest = deepcopy(terrain)
    if material == 'unknown':
        latest.tiles.pop(point, None)
    else:
        latest.tiles[point] = material
    latest.gold = {p for p, kind in latest.tiles.items() if kind == 'gold'}
    return latest


class NativeGroundMemory144Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cycle094.NativeCycle094Tests.setUpClass()
        cls.lib = cycle094.NativeCycle094Tests.lib

    @classmethod
    def tearDownClass(cls):
        cycle094.NativeCycle094Tests.tearDownClass()

    def setUp(self):
        self.q = cycle094.NativeCycle094Tests(methodName='runTest')
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)
        self.h = self.q.h

    def choice(self, terrain):
        return observation.NativeObservation072Tests.choice(self.h, terrain)

    def reserved(self, terrain):
        self.h.fit(terrain)
        ticket = self.h.next_move(terrain)
        self.assertEqual((4, 3), (ticket.kind, ticket.direction))
        return ticket

    def observe(self, terrain):
        self.h.now += 2
        return self.h.observe(self.h.scene(2, 2, terrain, beat=True))

    def test_TEST144_the_flicker_changes_the_bare_route_decision(self):
        terrain = layout()
        self.assertNotEqual(self.choice(terrain), self.choice(read_as(terrain, 'dirt')),
                            'precondition: on its own, the DIRT reading picks another target')

    def test_TEST144_a_dirt_reading_of_a_floor_seen_twice_keeps_the_route(self):
        # The DIRT frame is still a changed frame (the first step is planned
        # again from it, TEST045), but the decision made from it is the one
        # made from the FLOOR frames: same direction, same target.
        terrain = layout()
        floor_choice = self.choice(terrain)
        dirt = read_as(terrain, 'dirt')
        self.h.fit(terrain)
        for frame in (dirt, terrain, dirt, terrain):      # it flickers, as on the phone
            self.observe(frame)
        self.observe(dirt)
        self.assertEqual((0, 0), (self.h.status().terminal, self.h.status().reason))
        again = self.h.next_move(dirt)
        self.assertEqual((4, floor_choice[0]), (again.kind, again.direction))
        self.h.ack(again)
        self.h.observed_result(again, native.translated(terrain, 3))
        moved = next(e for e in self.h.events() if e.command.id == again.id)
        self.assertEqual((2, 1, 0, -1), (moved.outcome, moved.motion, moved.dx, moved.dy))
        # From the next cell the route still leads to the same target cell.
        latest = read_as(native.translated(terrain, 3), 'dirt', point=(-1, 0))
        step = self.h.next_move(latest)
        self.assertEqual((4, 1), (step.kind, step.direction),
                         'LEFT onto the confirmed floor, as from the FLOOR reading')

    def test_TEST144_other_readings_of_a_confirmed_floor_are_kept_as_read(self):
        # The cell is confirmed by the flicker first; a STONE, GOLD or
        # UNKNOWN reading of it is not taken as FLOOR (only DIRT is).
        terrain = layout()
        dirt = read_as(terrain, 'dirt')
        for material in ('stone', 'gold', 'unknown'):
            with self.subTest(material=material):
                self.setUp()
                self.h.fit(terrain)
                for frame in (dirt, terrain, dirt, terrain):
                    self.observe(frame)
                other = read_as(terrain, material)
                self.observe(other)
                if self.h.status().terminal or self.h.status().reason:
                    continue    # the changed frame stops the step, as before
                step = self.h.next_move(other)
                self.assertEqual(self.choice(other)[0], step.direction,
                                 'the route follows the %s reading, not the memory' % material)

    def test_TEST144_a_single_change_is_not_a_flicker(self):
        # FLOOR on every frame, then DIRT for good (one change): the route
        # follows the new reading, as before.
        terrain = layout()
        dirt = read_as(terrain, 'dirt')
        self.h.fit(terrain)
        self.observe(dirt)
        self.observe(dirt)
        step = self.h.next_move(dirt)
        self.assertEqual(self.choice(dirt)[0], step.direction)
        self.assertNotEqual(self.choice(terrain)[2:4], self.choice(dirt)[2:4],
                            'precondition: the two readings lead to different targets')

    def test_TEST144_a_floor_read_once_is_not_yet_confirmed(self):
        # DIRT on every fit frame, one FLOOR frame, DIRT again: two switches
        # and one FLOOR reading do not confirm the cell, so the step is planned
        # on the DIRT reading and the next FLOOR frame still changes the
        # decision, as before.
        dirt = read_as(layout(), 'dirt')
        floor = read_as(dirt, 'floor')
        self.h.fit(dirt)
        self.observe(floor)
        self.observe(dirt)
        ticket = self.h.next_move(dirt)
        self.assertEqual((4, 3), (ticket.kind, ticket.direction))
        self.observe(floor)
        status = self.h.status()
        kept = status.input_state == 1 and status.current_command_id == ticket.id and not status.reason
        self.assertFalse(kept, 'the step planned on the DIRT reading is not kept through the FLOOR change')

    def test_TEST144_a_new_level_forgets_the_ground(self):
        # Static check only (see the plan): the memory is cleared by the level
        # reset and its owner is one start and one restart count.
        source = native.Path(native.__file__).resolve().parents[1] / 'patches/loopctrl/ngg2/NG2Controller.c'
        text = source.read_text()
        self.assertIn('p->ground_restarts!=p->s.restarts', text)
        self.assertIn('p->ground_owner=0;   /* TEST144: a new level forgets the ground memory */', text)


if __name__ == '__main__':
    unittest.main()
