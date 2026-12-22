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
import ctypes as C
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import unittest

from tests import test_native_controller as fixture
from tests import test_native_ground_memory144 as ground144
from tests import test_native_passage072 as passage
from tests.test_native_passage_ground157 import _Passage157, WAYS

PAUSE, RESTART, MOVE = 2, 3, 4
NO_PATH = 12
# passage_mouth(): bits 0-4 are the upper wall's mouths (x = bit-2, y = -3),
# bits 5-9 the left wall's (x = -3, y = bit-7).
BIT = {(-3, 0): 7, (0, -3): 2}
SHIM = r'''
/* Private fixtures, not production entries: what the route chooser is shown
 * for one mouth from one position, and the per-level record of pressed
 * mouths. */
int test162_mouth_floor(NG2Controller*p,const NG2Scene*s,int x,int y,int mx,int my){
    NG2Scene out;
    return mouth_scene162(p,s,s,x,y,mx,my,&out)!=s;
}
unsigned test162_mouths_pressed(NG2Controller*p,int set,unsigned mask){
    if(set)p->mouth_pressed162=mask;
    return p->mouth_pressed162;
}
'''


class MouthFloorBeyond162Tests(_Passage157, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='mouth162-')
        directory = Path(cls.source_directory.name)
        for path in Path(passage.CORE).glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        with (directory / 'NG2Controller.c').open('a') as output:
            output.write('\n' + SHIM)
        previous = passage.CORE
        try:
            passage.CORE = directory
            passage.NativePassage072Tests.setUpClass.__func__(cls)
        finally:
            passage.CORE = previous
        cls.lib.test162_mouth_floor.argtypes = [C.c_void_p, C.POINTER(fixture.Scene)] + [C.c_int]*4
        cls.lib.test162_mouths_pressed.argtypes = [C.c_void_p, C.c_int, C.c_uint]
        cls.lib.test162_mouths_pressed.restype = C.c_uint

    @classmethod
    def tearDownClass(cls):
        passage.NativePassage072Tests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()

    def shown_as_floor(self, terrain, position, mouth):
        frame = self.scene(terrain)
        return self.lib.test162_mouth_floor(self.engine, C.byref(frame), position[0], position[1],
                                            mouth[0], mouth[1])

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

    def test_a_dug_mouth_that_reads_dirt_again_is_not_pressed_a_second_time(self):
        # The rule is one press per mouth per level.  After that press dug
        # the cell, a frame that reads the mouth DIRT again gets the result a
        # DIRT mouth had before the rule (no path), not another press.
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.at_mouth(direction, mouth)
                dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                self.assertEqual(0, self.lib.test162_mouths_pressed(self.engine, 0, 0))
                self.press(dirt, direction)
                self.assertEqual(1 << BIT[mouth], self.lib.test162_mouths_pressed(self.engine, 0, 0),
                                 'the press is recorded for this mouth only')
                self.observe(view)
                old = self.status()
                self.assertEqual((0, 1), (old.reason, old.terrain_changes))
                ready, command = self.reserve(dirt, budget=200)
                self.assertFalse(ready and command.kind == MOVE, 'no second press toward the mouth')
                self.assertEqual((NO_PATH, old.inputs), (self.status().reason, self.status().inputs))

    def test_a_new_level_forgets_the_pressed_mouths(self):
        direction, mouth = WAYS[0]
        dx, dy = fixture.DIRS[direction]
        view = self.at_mouth(direction, mouth)
        dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
        self.press(dirt, direction)
        self.observe(dirt)
        self.assertEqual(1 << BIT[mouth], self.lib.test162_mouths_pressed(self.engine, 0, 0))
        ready, pause = self.reserve(dirt)
        self.assertEqual((1, PAUSE, 0), (ready, pause.kind, self.status().reason))
        self.ack(pause)
        self.now += 2
        self.observe(self.scene(dirt, state=1))
        self.now += 200_000_000
        for _ in range(100):
            ready, restart = self.tick()
            if ready: break
            self.now += 10_000_000
        self.assertEqual((1, RESTART, 0), (ready, restart.kind, self.status().reason))
        self.assertEqual(1 << BIT[mouth], self.lib.test162_mouths_pressed(self.engine, 0, 0))
        self.ack(restart)
        self.now += 100_000_000
        self.observe(self.scene(passage.passage_room(mouth), fingerprint=bytes([160])*48))
        self.assertEqual((1, 0, 0, 0), (self.status().restarts, self.status().x, self.status().y,
                                        self.status().reason))
        self.assertEqual(0, self.lib.test162_mouths_pressed(self.engine, 0, 0))

    def test_the_record_of_a_pressed_mouth_decides(self):
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.at_mouth(direction, mouth)
                dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                here = (self.status().x, self.status().y)
                self.assertEqual(1, self.shown_as_floor(dirt, here, mouth))
                others = 0x3ff & ~(1 << BIT[mouth])
                self.assertEqual(others, self.lib.test162_mouths_pressed(self.engine, 1, others))
                self.assertEqual(1, self.shown_as_floor(dirt, here, mouth), 'other mouths do not use this one up')
                self.lib.test162_mouths_pressed(self.engine, 1, 1 << BIT[mouth])
                self.assertEqual(0, self.shown_as_floor(dirt, here, mouth))
                self.assertEqual(0, self.shown_as_floor(view, here, mouth), 'a FLOOR reading needs no rule')

    def test_the_mouth_is_taken_as_floor_only_from_its_inboard_cell(self):
        # The press is counted from the inboard cell in the passage's own
        # direction, and the closed-mouth judgement is made there (FR-080);
        # from any other cell the mouth keeps its reading, so the mouth is
        # never entered (and dug) sideways or planned through from afar.
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            self.at_mouth(direction, mouth)
            inboard = (mouth[0]-dx, mouth[1]-dy)
            self.assertEqual(inboard, (self.status().x, self.status().y))
            places = {'inboard': inboard,
                      'beside the mouth': (mouth[0]+dy, mouth[1]+dx),
                      'other side of the mouth': (mouth[0]-dy, mouth[1]-dx),
                      'two cells inboard': (mouth[0]-2*dx, mouth[1]-2*dy),
                      'diagonal': (inboard[0]+dy, inboard[1]+dx)}
            for name, place in places.items():
                with self.subTest(direction=direction, place=name):
                    # A frame as seen from ``place``: its floor, the mouth
                    # reading DIRT and the passage floor beyond it.
                    rel = (mouth[0]-place[0], mouth[1]-place[1])
                    terrain = fixture.textured({(0, 0): 'floor', rel: 'dirt', (rel[0]+dx, rel[1]+dy): 'floor'})
                    self.assertEqual(1 if name == 'inboard' else 0, self.shown_as_floor(terrain, place, mouth))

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
