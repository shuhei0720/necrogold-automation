"""Where the next step leads: to the gold walls, through the shop's door, to where all goods are seen,
and, without gold in sight, through a passage of the first room.

``ng2_choose`` gives one step for one picture.  Here a level drawn as text is
walked with nothing but these answers, and single pictures pin the choices the
user decided: never onto an item or beside a price, no way back out of the
door, on to where the goods are seen whole.
"""
import ctypes as C
import random
import unittest

from tests import native_core as core
from tests import native_levels as levels
from tests.native_world import DIRT, DOOR, DOWN, FLOOR, GOLD, ITEM, LEFT, PART, RIGHT, SECOND, STONE, UP, VECTORS, WHOLE, Level, index

EDGE_DOWN = 3


class RouteCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = core.library()

    def choose(self, scene, at=(0, 0), visits=None, entrance=None):
        out = core.Decision()
        given = self.lib.ng2_choose(C.byref(scene), *at, visits or (C.c_uint16 * 1089)(), 1089,
                                    C.byref(entrance) if entrance else None, C.byref(out))
        self.assertEqual(bool(given), bool(out.direction))
        return out

    def picture(self, rows, **changes):
        scene = Level(rows).scene(100 * SECOND)
        for name, value in changes.items():
            setattr(scene, name, value)
        return scene

    def walk(self, level, steps=24, door_step=True, first=None):
        """The steps up to the whole goods; None when the way ends before."""
        visits, entrance, at, taken = (C.c_uint16 * 1089)(), None, (0, 0), []
        start = level.player
        for _ in range(steps):
            scene = level.scene(100 * SECOND)
            if scene.goods == WHOLE:
                return taken
            visits[(at[1] + 16) * 33 + at[0] + 16] += 1
            out = self.choose(scene, at, visits, entrance)
            if not out.direction:
                return None
            dx, dy = VECTORS[out.direction]
            self.assertIn(scene.tiles[index(dx, dy)], (FLOOR, DOOR, DIRT))
            self.assertFalse(scene.protected_cells[index(dx, dy)])
            result = level.press(out.direction)
            taken.append((out.direction, result))
            after = level.scene(101 * SECOND)
            gate = core.Entrance()
            if self.lib.ng2_entered_gate(C.byref(scene), C.byref(after), out.direction, *at, {'moved': 1, 'opened': 3, 'dug': 4}[result],
                                         C.byref(gate)) and door_step:
                entrance = gate
            at = (level.player[0] - start[0], level.player[1] - start[1])
        return None


class WalkTests(RouteCase):
    def test_every_shop_in_sight_is_reached_and_its_goods_seen_whole(self):
        for name, rows in levels.SIGHT.items():
            for door_step in (True, False):
                with self.subTest(level=name, door_step=door_step):
                    taken = self.walk(Level(rows), door_step=door_step)
                    self.assertIsNotNone(taken)
                    self.assertLessEqual(len(taken), 16)

    def test_shops_of_any_size_with_the_door_anywhere(self):
        """300 drawn shops: the way never touches a protected cell and always ends with the goods seen whole."""
        chance, walked = random.Random(178), 0
        for number in range(300):
            wide, high = chance.randrange(5, 9), chance.randrange(4, 8)
            side = chance.choice('left right up down'.split())
            items = chance.randrange(1, wide - 3), chance.randrange(1, high - 1)
            span = high if side in ('left', 'right') else wide
            door = chance.randrange(span)
            level = self.shop(wide, high, items, side, door, chance.randrange(1, 4), chance.randrange(-2, 3), number)
            if level is None:
                continue
            with self.subTest(number=number, side=side, door=door, size=(wide, high), items=items):
                self.assertIsNotNone(self.walk(level, steps=30))
                walked += 1
        self.assertGreater(walked, 200)

    @staticmethod
    def shop(wide, high, items, side, door, away, along, seed):
        """A shop with its door in one wall and an open floor before it; None when an item closes the door."""
        cells = {(x, y): '.' for x in range(-9, wide + 9) for y in range(-9, high + 9)}
        cells.update({(x, y): 'G' for x in range(-1, wide + 1) for y in range(-1, high + 1)})
        cells.update({(x, y): ',' for x in range(wide) for y in range(high)})
        goods = {(items[0] + n, items[1]) for n in range(3)}
        cells.update({place: 'I' for place in goods})
        place, out = {'left': ((-1, door), (-1, 0)), 'right': ((wide, door), (1, 0)),
                      'up': ((door, -1), (0, -1)), 'down': ((door, high), (0, 1))}[side]
        inside = place[0] - out[0], place[1] - out[1]
        if any(abs(inside[0] - x) + abs(inside[1] - y) <= 1 for x, y in goods):
            return None
        cells[place] = 'D'
        along = {'left': (0, along), 'right': (0, along), 'up': (along, 0), 'down': (along, 0)}[side]
        cells[place[0] + out[0] * away + along[0], place[1] + out[1] * away + along[1]] = '@'
        xs, ys = [x for x, _ in cells], [y for _, y in cells]
        rows = [''.join(cells.get((x, y), ' ') for x in range(min(xs), max(xs) + 1)) for y in range(min(ys), max(ys) + 1)]
        level = Level(rows, seed=seed)
        near = level.scene(100 * SECOND)
        return level if GOLD in near.tiles else None


class ChoiceTests(RouteCase):
    def test_goods_seen_whole_end_the_walk(self):
        scene = self.picture(levels.SIGHT['left'])
        scene.goods = WHOLE
        self.assertEqual((0, 1), (self.choose(scene).direction, self.choose(scene).reason))

    def test_without_gold_there_is_no_step(self):
        self.assertEqual((0, 3), (self.choose(self.picture(levels.CLOSED)).direction, self.choose(self.picture(levels.CLOSED)).reason))

    def test_nothing_is_done_beside_an_item_or_a_price(self):
        for cell in [(0, 0), *VECTORS.values()]:
            scene = self.picture(levels.SIGHT['left'])
            scene.protected_cells[index(*cell)] = 1
            self.assertEqual((0, 2), (self.choose(scene).direction, self.choose(scene).reason))

    def test_the_way_never_leads_through_an_item_or_a_price(self):
        """A row of prices across the whole way: the step goes up to it, to look, and the target lies before it."""
        room = ['GGG........', 'G,D.......@', 'GGG........']
        way = self.choose(self.picture(room))
        self.assertEqual((LEFT, 7, -7), (way.direction, way.reason, way.target_x))
        for far in range(2, 8):
            closed = self.picture(room)
            for y in (-1, 0, 1):
                closed.protected_cells[index(-far, y)] = 1
            way = self.choose(closed)
            self.assertEqual((LEFT, 8), (way.direction, way.reason))
            self.assertGreater(way.target_x, -far)

    def test_gold_below_the_picture_leads_one_step_down(self):
        room = [' #####', ' #...#', ' #.@.#', ' #...#', ' #...#']
        scene = self.picture(room, gold_state=EDGE_DOWN)
        self.assertEqual(DOWN, self.choose(scene).direction)
        self.assertEqual(0, self.choose(scene, at=(0, 1)).direction)  # once, from the start only
        scene.tiles[index(0, 1)] = STONE
        self.assertEqual(0, self.choose(scene).direction)

    def test_a_dirt_wall_is_dug_where_the_way_round_is_longer(self):
        near = ['GGG....', 'G,Dd@..', 'GGG....', '   ....']
        self.assertEqual(LEFT, self.choose(self.picture(near)).direction)
        self.assertIsNotNone(self.walk(Level(levels.SIGHT['dirt'])))

    def test_the_first_step_is_never_back_out_of_the_door(self):
        """Behind the door only what lies further inside counts."""
        for name in ('deep', 'side deep', 'far left'):
            level = Level(levels.SIGHT[name])
            taken = self.walk(level)
            opened = taken.index(next(step for step in taken if step[1] == 'opened'))
            inward = taken[opened][0]
            back = {LEFT: RIGHT, RIGHT: LEFT, UP: DOWN, DOWN: UP}[inward]
            with self.subTest(level=name):
                self.assertNotIn(back, [direction for direction, _ in taken[opened:]])

    def test_goods_partly_in_sight_are_walked_to_until_they_are_whole(self):
        """The user, TEST155: walk to where they are seen; never turn away from them."""
        rows = [' GGGGGGGGGGGGG', ' g,,,,,,,,,,,g', ' g,III,,,,,,@g', ' g,,,,,,,,,,,g', ' GGGGGGGGGGGGG']
        level = Level(rows)
        level.open = True
        self.assertEqual(PART, level.scene(100 * SECOND).goods)
        for door_step in (None, core.Entrance(1, 1, 0, LEFT)):
            with self.subTest(door_step=bool(door_step)):
                out = self.choose(level.scene(100 * SECOND), entrance=door_step)
                self.assertEqual(LEFT, out.direction)
        self.assertEqual([LEFT] * 3, [direction for direction, _ in self.walk(level)])

    def test_a_door_that_was_not_yet_passed_is_no_door_step(self):
        scene = self.picture(levels.SIGHT['left'])
        self.assertNotEqual(0, self.choose(scene, entrance=core.Entrance(1, 1, 0, LEFT)).direction)
        self.assertEqual((0, 4), (lambda out: (out.direction, out.reason))(self.choose(scene, entrance=core.Entrance(1, -1, 0, LEFT))))

    def test_the_answer_does_not_change_the_picture_and_needs_a_sound_one(self):
        scene, visits, out = self.picture(levels.SIGHT['left']), (C.c_uint16 * 1089)(), core.Decision()
        before = bytes(scene)
        self.choose(scene)
        self.assertEqual(before, bytes(scene))
        broken = type(scene).from_buffer_copy(before)
        broken.struct_size -= 1
        for given in ((None, 0, 0, visits, 1089), (C.byref(broken), 0, 0, visits, 1089), (C.byref(scene), 17, 0, visits, 1089),
                      (C.byref(scene), 0, 0, visits, 1088), (C.byref(scene), 0, 0, None, 1089)):
            self.assertEqual(0, self.lib.ng2_choose(*given, None, C.byref(out)))


class PassageTests(RouteCase):
    """Bits 0 to 4: the passage at x = -2..2 of the upper wall; 5 to 9: at y = -2..2 of the left wall."""
    def room(self, *gaps, beyond=2):
        """The first room, three cells to each wall, with these gaps in it and the corridor behind them."""
        cells = {(x, y): '#' for x in range(-3, 4) for y in range(-3, 4)}
        cells.update({(x, y): '.' for x in range(-2, 3) for y in range(-2, 3)})
        for x, y in gaps:
            out = (0, -1) if y == -3 else (-1, 0)
            for step in range(beyond + 1):
                cells[x + out[0] * step, y + out[1] * step] = '.'
                if step:
                    for side in ((out[1], out[0]), (-out[1], -out[0])):
                        cells.setdefault((x + out[0] * step + side[0], y + out[1] * step + side[1]), '#')
        cells[0, 0] = '@'
        xs, ys = [x for x, _ in cells], [y for _, y in cells]
        return self.picture([''.join(cells.get((x, y), ' ') for x in range(min(xs), max(xs) + 1)) for y in range(min(ys), max(ys) + 1)])

    def candidates(self, scene):
        found = self.lib.ng2_passage_candidates(C.byref(scene))
        return [(k - 2, -3) if k < 5 else (-3, k - 7) for k in range(10) if found >> k & 1]

    def test_a_gap_in_the_upper_or_left_wall_is_a_passage(self):
        gaps = [(k, -3) for k in range(-1, 3)] + [(-3, k) for k in range(-1, 3)]
        for gap in gaps:
            with self.subTest(gap=gap):
                self.assertEqual([gap], self.candidates(self.room(gap)))
        self.assertEqual([(1, -3), (-3, 1)], self.candidates(self.room((1, -3), (-3, 1))))

    def test_a_closed_room_has_none(self):
        self.assertEqual([], self.candidates(self.room()))

    def test_a_dark_wall_beside_the_gap_is_still_a_wall(self):
        scene = self.room((1, -3))
        scene.tiles[index(2, -3)] = 0
        self.assertEqual([(1, -3)], self.candidates(scene))

    def test_gaps_to_the_right_and_below_are_none(self):
        """The shop is above or to the left of the first room when its gold is not in sight."""
        scene = self.room()
        for cell in ((3, 0), (0, 3)):
            scene.tiles[index(*cell)] = FLOOR
        self.assertEqual([], self.candidates(scene))

    def test_with_goods_in_sight_no_passage_is_walked(self):
        for change in (lambda s: s.tiles.__setitem__(index(6, 2), ITEM), lambda s: s.protected_cells.__setitem__(index(6, 2), 1)):
            scene = self.room((1, -3))
            change(scene)
            self.assertEqual([], self.candidates(scene))

    def test_the_way_to_each_passage(self):
        """``ng2_choose_passage`` leads to the place from which the passage is seen, over floor only."""
        for gap in [(k, -3) for k in range(-1, 3)] + [(-3, k) for k in range(-1, 3)]:
            scene, out = self.room(gap), core.Decision()
            with self.subTest(gap=gap):
                length = self.lib.ng2_choose_passage(C.byref(scene), 0, 0, *gap, C.byref(out))
                self.assertGreater(length, 0)
                self.assertEqual(FLOOR, scene.tiles[index(*VECTORS[out.direction])])
                self.assertGreaterEqual(length, abs(out.target_x) + abs(out.target_y))


if __name__ == '__main__':
    unittest.main()
