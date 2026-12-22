"""TEST162: a passage mouth with visible floor beyond it is not closed.

TEST161 lap 6 run 3 (67d13b37): from the cell next to the left passage mouth
the mouth read DIRT on both still views (the lit face of the wall above it),
the cell beyond it read FLOOR, the mouth was judged closed and the level was
restarted.  On every received level (TEST146-161) a real wall at a mouth had
nothing readable beyond it (254 levels, the cell beyond UNKNOWN in all); the
cell beyond read FLOOR only at mouths that were floor (5 levels).

General rule (FR-161-MOUTH-FLOOR-BEYOND): a wall hides what is behind it, so
a mouth whose passage floor beyond is visible is open.  The route chooser
takes a mouth read DIRT as FLOOR when the next cell along the passage reads
FLOOR, once per mouth per level: the press walks in, or digs the one cell if
it really was dirt.  A press that neither moves nor opens the cell is the
proof that the mouth is closed, and the existing closed-mouth result follows
(the next candidate, or the restart).  The user approved digging this one
cell without gold evidence (2026-12-22).

The exemption also asks for a confirmed lead; the player starts three cells
from every mouth's inboard neighbour, so no input sequence reaches a mouth
without it and no test can build that case through the public callbacks.

Procedural Scenes through the public C callbacks; not a replay of the phone
run and not phone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_ground_memory144 as ground144
from tests.test_native_passage_ground157 import _Passage157, WAYS

PAUSE, RESTART, MOVE = 2, 3, 4


class MouthFloorBeyond162Tests(_Passage157, unittest.TestCase):
    def at_mouth(self, direction, mouth):
        """Walk to the mouth's inboard neighbour; the mouth has read FLOOR so
        far (one FLOOR->DIRT change never makes ground memory)."""
        view = self.first_step(direction, mouth, remembered=False)
        ready, command = self.reserve(view)
        self.assertEqual((1, MOVE, direction), (ready, command.kind, command.direction))
        view = self.moved(view, command)
        dx, dy = fixture.DIRS[direction]
        self.assertEqual((2*dx, 2*dy), (self.status().x, self.status().y))
        self.assertEqual(('floor', 'floor'), (view.tiles[(dx, dy)], view.tiles[(2*dx, 2*dy)]))
        return view

    def press(self, frame, direction):
        ready, command = self.reserve(frame)
        self.assertEqual((1, MOVE, direction, 0),
            (ready, command.kind, command.direction, self.status().reason))
        self.later(frame)
        self.assertTrue(self.kept(command))
        self.ack(command)
        self.now = max(self.now, command.target_ns+80_000_002)
        return command

    def test_a_dirt_reading_mouth_with_floor_beyond_is_pressed_and_walked(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.at_mouth(direction, mouth)
                dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                old = self.status()
                self.press(dirt, direction)
                self.observe(fixture.translated(dirt, direction))
                self.assertEqual((0, old.moves+1, old.x+dx, old.y+dy, old.restarts),
                    (self.status().reason, self.status().moves, self.status().x, self.status().y,
                     self.status().restarts))

    def test_a_mouth_that_really_was_dirt_is_dug_once_and_then_walked(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.at_mouth(direction, mouth)
                dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                old = self.status()
                self.press(dirt, direction)
                self.observe(view)
                self.assertEqual((0, old.moves, old.terrain_changes+1),
                    (self.status().reason, self.status().moves, self.status().terrain_changes))
                ready, following = self.reserve(view)
                self.assertEqual((1, MOVE, direction), (ready, following.kind, following.direction))

    def test_a_press_that_neither_moves_nor_opens_closes_the_mouth_and_restarts(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.at_mouth(direction, mouth)
                dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                old = self.status()
                self.press(dirt, direction)
                self.observe(dirt)
                self.assertEqual((0, old.moves, old.inputs+1),
                    (self.status().reason, self.status().moves, self.status().inputs),
                    'a mouth press that did nothing is a closed mouth, not a movement stop')
                ready, command = self.reserve(dirt)
                self.assertEqual((1, PAUSE, 0), (ready, command.kind, self.status().reason),
                    'the only candidate is closed: the existing restart follows')
                moves = [e for e in self.events() if e.command.kind == MOVE]
                self.assertEqual(old.inputs+1, len([e for e in moves if e.begin_ns]),
                    'the mouth is pressed once')

    def test_without_floor_beyond_the_mouth_is_not_pressed(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            for beyond in ('unknown', 'dirt', 'stone', 'door', 'gold'):
                with self.subTest(direction=direction, beyond=beyond):
                    view = self.at_mouth(direction, mouth)
                    dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                    wall = ground144.read_as(dirt, beyond, point=(2*dx, 2*dy))
                    old = self.status()
                    ready, command = self.reserve(wall)
                    self.assertFalse(ready and command.kind == MOVE and command.direction == direction)
                    self.assertEqual(old.inputs, self.status().inputs)

    def test_only_a_dirt_reading_unprotected_mouth_is_taken_as_floor(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            changes = {
                'stone mouth': lambda v: ground144.read_as(v, 'stone', point=(dx, dy)),
                'door mouth': lambda v: ground144.read_as(v, 'door', point=(dx, dy)),
                'unknown mouth': lambda v: ground144.read_as(v, 'unknown', point=(dx, dy)),
                'protected mouth': lambda v: self.protect(ground144.read_as(v, 'dirt', point=(dx, dy)), (dx, dy)),
                'protected beyond': lambda v: self.protect(ground144.read_as(v, 'dirt', point=(dx, dy)),
                                                           (2*dx, 2*dy)),
            }
            for name, change in changes.items():
                with self.subTest(direction=direction, change=name):
                    view = self.at_mouth(direction, mouth)
                    old = self.status()
                    ready, command = self.reserve(change(view))
                    self.assertFalse(ready and command.kind == MOVE and command.direction == direction)
                    self.assertEqual(old.inputs, self.status().inputs)

    def test_a_dirt_cell_that_is_not_the_mouth_is_not_taken_as_floor(self):
        # One step before the mouth's neighbour: the room cell ahead reads
        # DIRT and the cell beyond it (the mouth) reads FLOOR.  Only the
        # mouth of the passage is exempt; a room cell keeps the TEST157 rule.
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.first_step(direction, mouth, remembered=False)
                self.assertEqual('floor', view.tiles[(2*dx, 2*dy)])
                old = self.status()
                ready, command = self.reserve(ground144.read_as(view, 'dirt', point=(dx, dy)))
                self.assertFalse(ready and command.kind == MOVE and command.direction == direction)
                self.assertEqual(old.inputs, self.status().inputs)

    @staticmethod
    def protect(terrain, point):
        out = deepcopy(terrain)
        out.protected = set(out.protected) | {point}
        return out


if __name__ == '__main__':
    unittest.main()
