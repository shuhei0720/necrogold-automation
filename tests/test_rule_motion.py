"""What two pictures say about one press: moved, blocked, a door or dirt wall opened, or not known.

The movement is read from the texture of the ground, never from the reading of
single cells; a press counts as a step only when the ground moved one cell in
its direction.  ``Level.scene`` draws a textured ground that moves with the player.
"""
import ctypes as C
import unittest

from tests import native_core as core
from tests.native_world import DIRT, DOOR, GOLD, HEIGHT, LEFT, RIGHT, SECOND, VECTORS, WIDTH, Level, index

NOT_KNOWN, MOVED, BLOCKED, DOOR_OPENED, DUG, GATE, OTHER = range(7)
ROOM = ['###########'] + ['#.........#'] * 4 + ['#....@....#'] + ['#.........#'] * 4 + ['###########']
HALL = ['#######################', '#..........@..........#', '#######################']


class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = core.library()

    def motion(self, before, after, direction):
        out = core.Motion()
        self.lib.ng2_motion(C.byref(before), C.byref(after), direction, C.byref(out))
        return out.kind, out.dx, out.dy

    def pictures(self, direction, cells=1, rows=ROOM, seed=3):
        """The ground before and after ``cells`` steps."""
        level = Level(rows, seed=seed)
        before = level.scene(100 * SECOND)
        dx, dy = VECTORS[direction]
        level.player = (level.player[0] + cells * dx, level.player[1] + cells * dy)
        return before, level.scene(101 * SECOND)

    def test_one_step_in_each_direction(self):
        for rows in (ROOM, HALL):
            for direction in (LEFT, RIGHT) if rows is HALL else VECTORS:
                for seed in range(4):
                    with self.subTest(direction=direction, seed=seed, hall=rows is HALL):
                        self.assertEqual((MOVED, *VECTORS[direction]),
                                         self.motion(*self.pictures(direction, rows=rows, seed=seed), direction))

    def test_no_step_is_blocked(self):
        for direction in VECTORS:
            with self.subTest(direction=direction):
                self.assertEqual((BLOCKED, 0, 0), self.motion(*self.pictures(direction, cells=0), direction))

    def test_another_step_than_the_pressed_one_is_never_the_step(self):
        for pressed in VECTORS:
            for direction, cells in [(other, 1) for other in VECTORS if other != pressed] + [(pressed, 2)]:
                with self.subTest(pressed=pressed, direction=direction, cells=cells):
                    self.assertIn(self.motion(*self.pictures(direction, cells), pressed)[0], (OTHER, NOT_KNOWN))

    def test_half_a_step_is_not_a_step_yet(self):
        for direction in VECTORS:
            for part in (2, 4, 6):
                with self.subTest(direction=direction, part=part):
                    level = Level(ROOM)
                    before = level.scene(100 * SECOND)
                    dx, dy = VECTORS[direction]
                    after = level.scene(101 * SECOND)
                    left, top = level.margin + dx * part, level.margin + dy * part
                    after.signature[:] = b''.join(level.texture[(top + y) * level.stride + left:][:WIDTH] for y in range(HEIGHT))
                    self.assertNotIn(self.motion(before, after, direction)[0], (MOVED, BLOCKED))

    def test_a_ground_without_texture_says_nothing(self):
        for value in (0, 40, 255):
            before, after = self.pictures(LEFT)
            for scene in (before, after):
                scene.signature[:] = bytes([value]) * (WIDTH * HEIGHT)
            self.assertEqual(NOT_KNOWN, self.motion(before, after, LEFT)[0])

    def test_the_step_is_read_through_a_changed_or_dark_part_of_the_picture(self):
        """An enemy, a flame, a sheet or the dark over a part of the ground."""
        areas = {
            'a dark half': (range(HEIGHT), range(WIDTH // 2, WIDTH), 0),
            'the upper third': (range(HEIGHT // 3), range(WIDTH), 90),
            'one big thing': (range(20, 60), range(90, 140), 200),
        }
        for name, (rows, columns, value) in areas.items():
            for direction in VECTORS:
                for cells, expected in ((1, MOVED), (0, BLOCKED)):
                    with self.subTest(name, direction=direction, cells=cells):
                        before, after = self.pictures(direction, cells)
                        for y in rows:
                            for x in columns:
                                after.signature[y * WIDTH + x] = value
                        self.assertEqual(expected, self.motion(before, after, direction)[0])

    def test_two_pictures_of_different_places_are_not_known(self):
        for direction in VECTORS:
            before, _ = self.pictures(direction, seed=3)
            _, after = self.pictures(direction, seed=4)
            self.assertNotIn(self.motion(before, after, direction)[0], (MOVED, BLOCKED))

    def test_a_picture_of_two_movements_is_not_known(self):
        """The larger part must be twice the other one."""
        for share, known in ((.45, False), (.55, False), (.95, True)):
            before, moved = self.pictures(LEFT)
            _, other = self.pictures(LEFT, cells=0)
            for scene in (before, moved):
                scene.tiles[:] = [0] * len(scene.tiles)
                scene.tiles[index(0, 0)] = scene.tiles[index(-1, 0)] = 1
            edge = int(WIDTH * share)
            for y in range(HEIGHT):
                moved.signature[y * WIDTH + edge:(y + 1) * WIDTH] = other.signature[y * WIDTH + edge:(y + 1) * WIDTH]
            with self.subTest(share=share):
                self.assertEqual(MOVED if known else NOT_KNOWN, self.motion(before, moved, LEFT)[0])

    def test_a_ground_that_is_only_a_little_alike_is_not_known(self):
        for own, known in ((.35, False), (.8, True)):
            before, after = self.pictures(LEFT)
            _, other = self.pictures(LEFT, seed=8)
            for scene in (before, after):
                scene.tiles[:] = [0] * len(scene.tiles)
                scene.tiles[index(0, 0)] = scene.tiles[index(-1, 0)] = 1
            after.signature[:] = bytes(int(own * a + (1 - own) * b) for a, b in zip(after.signature, other.signature))
            with self.subTest(own=own):
                self.assertEqual(MOVED if known else NOT_KNOWN, self.motion(before, after, LEFT)[0])

    def test_a_step_beside_goods_is_never_the_step(self):
        before, after = self.pictures(LEFT)
        self.assertEqual(MOVED, self.motion(before, after, LEFT)[0])
        before.protected_cells[index(-1, 0)] = 1
        self.assertEqual(NOT_KNOWN, self.motion(before, after, LEFT)[0])

    def test_a_few_things_that_stay_on_the_screen_are_no_same_place(self):
        """Parts drawn over the game stay where they are while the ground is another one."""
        for parts in range(1, 7):
            before, _ = self.pictures(LEFT, seed=3)
            _, after = self.pictures(LEFT, seed=4)
            for scene in (before, after):  # the cells say nothing: a dark view
                scene.tiles[:] = [0] * len(scene.tiles)
                scene.tiles[index(0, 0)] = 1
            for part in range(parts):
                for y in range(20, 38):
                    for x in range(45 + 18 * part, 54 + 18 * part):
                        after.signature[y * WIDTH + x] = before.signature[y * WIDTH + x]
            with self.subTest(parts=parts):
                self.assertEqual(NOT_KNOWN, self.motion(before, after, LEFT)[0])

    def test_what_stood_there_opened(self):
        for direction, (dx, dy) in VECTORS.items():
            for tile, expected in ((DOOR, DOOR_OPENED), (DIRT, DUG)):
                with self.subTest(direction=direction, tile=tile):
                    before, after = self.pictures(direction, cells=0)
                    before.tiles[index(dx, dy)] = tile
                    for side in ((dy, dx), (-dy, -dx)):
                        for scene in (before, after):
                            scene.tiles[index(dx + side[0], dy + side[1])] = GOLD
                    self.assertEqual(expected, self.motion(before, after, direction)[0])
                    after.tiles[index(dx, dy)] = tile
                    self.assertEqual(BLOCKED, self.motion(before, after, direction)[0])

    def test_goods_or_their_surroundings_are_no_dirt_that_was_dug(self):
        before, after = self.pictures(LEFT, cells=0)
        before.tiles[index(-1, 0)] = DIRT
        for scene in (before, after):
            scene.protected_cells[index(-1, 0)] = 1
        self.assertEqual(BLOCKED, self.motion(before, after, LEFT)[0])

    def test_the_door_step_is_known_only_after_a_step_between_two_shop_walls(self):
        for direction, (dx, dy) in VECTORS.items():
            level = Level(ROOM)
            for side in ((dy, dx), (-dy, -dx)):
                level.cells[level.player[0] + dx + side[0], level.player[1] + dy + side[1]] = GOLD
            before = level.scene(100 * SECOND)
            standing = level.scene(101 * SECOND)
            level.player = (level.player[0] + dx, level.player[1] + dy)
            after = level.scene(101 * SECOND)
            entrance = core.Entrance()
            enter = lambda a, b, kind: self.lib.ng2_entered_gate(C.byref(a), C.byref(b), direction, 4, 7, kind, C.byref(entrance))
            with self.subTest(direction=direction):
                self.assertEqual(1, enter(before, after, MOVED))
                self.assertEqual((1, 4 + dx, 7 + dy, direction), (entrance.valid, entrance.x, entrance.y, entrance.direction))
                for kind in (NOT_KNOWN, BLOCKED, DOOR_OPENED, DUG, OTHER):
                    self.assertEqual(0, enter(before, standing, kind))
                before.protected_cells[index(dx, dy)] = 1
                self.assertEqual(0, enter(before, after, MOVED))


if __name__ == '__main__':
    unittest.main()
