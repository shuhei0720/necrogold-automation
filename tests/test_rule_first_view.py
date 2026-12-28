"""The first pictures of a level: walk to the shop in sight, else to the passage of the room, else restart.

Requirements: gold in sight is the shop; without it only a passage in the
room's upper or left wall is worth the walk; a room without one is restarted at
once, and so is a passage that leads nowhere.
"""
import unittest

from tests import native_levels as levels
from tests.native_world import DIRT, FLOOR, LEFT, MOVE, NEGATIVE, RESTART, SECOND, STONE, UNKNOWN, UP, Game, Level, index

NEXT = levels.SIGHT['left']


def play(test, rows, seed=1, first=False, **wishes):
    return Game(test, Level(rows, seed=seed), Level(NEXT, seed=seed + 500), first=first, **wishes).play(seconds=60)


class FirstViewTests(unittest.TestCase):
    def test_the_passage_of_the_upper_or_left_wall_leads_to_the_shop(self):
        for name, directions in (('up', {UP}), ('left', {LEFT}), ('corner', {LEFT, UP})):
            with self.subTest(name):
                game = play(self, levels.PASSAGE[name])
                self.assertTrue(game.qualified, game.end)
                self.assertEqual(directions, {direction for direction, _ in game.moves})
                self.assertEqual(1, game.restarts)
                self.assertEqual(NEGATIVE, game.judgements[-1])

    def test_a_room_without_a_passage_is_restarted_without_a_step(self):
        game = play(self, levels.CLOSED)
        self.assertEqual(RESTART, [kind for kind, _, _ in game.log if kind in (RESTART, MOVE)][0])
        self.assertTrue(game.qualified, game.end)  # on the next level
        self.assertEqual(2, game.restarts)

    def test_a_mouth_that_turns_to_dirt_is_pressed_once_and_only_with_floor_behind_it(self):
        """The user, 2026-12-22: the lit face of the wall above can hide the open mouth, or one dirt
        wall closes it.  Seen from the cell before it, one press shows which; any other closed
        mouth is left alone."""
        rows = levels.PASSAGE['up'][:5] + ['    #.#'] * 6 + levels.PASSAGE['up'][7:]  # no gold in sight from the room
        mouth, before, ahead, beyond = (5, 11), (5, 12), index(0, -1), index(0, -2)
        looks = {  # what the mouth is, what it looks like from the cell before it, what comes of it
            'a floor under the lit face': (FLOOR, {ahead: DIRT}, False, ['moved']),
            'one dirt wall': (DIRT, {}, False, ['dug', 'moved']),
            'a wall that looks like dirt': (STONE, {ahead: DIRT}, False, ['blocked']),
            'a stone wall': (STONE, {}, False, []),
            'dirt with a wall behind it': (DIRT, {beyond: STONE}, False, []),
            'dirt with nothing known behind it': (DIRT, {beyond: 0}, False, []),
            'dirt beside goods': (DIRT, {}, True, []),
        }
        for name, (what, seen, protected, presses) in looks.items():
            level, pressed = Level(rows), []
            level.cells[mouth] = what

            def see(scene, game):
                if game.level is level and scene.state == 2:
                    scene.tiles[index(mouth[0] - level.player[0], mouth[1] - level.player[1])] = FLOOR  # from far away
                    if level.player == before and level.cells[mouth] == what:
                        scene.tiles[ahead] = what
                        for cell, tile in seen.items():
                            scene.tiles[cell] = tile
                        scene.protected_cells[ahead] = int(protected)

            def touch(kind, direction, game):
                if kind == MOVE and game.level is level and level.player == before and direction == UP:
                    pressed.append({FLOOR: 'moved', DIRT: 'dug', STONE: 'blocked'}[level.cells[mouth]])
            with self.subTest(name):
                game = Game(self, level, Level(NEXT, seed=9), first=False, see=see, touch=touch).play(seconds=60)
                self.assertEqual(presses, pressed)
                self.assertEqual(not protected, game.qualified, game.end)

    def test_a_passage_that_leads_nowhere_is_restarted(self):
        game = play(self, levels.EMPTY)
        before = [kind for kind, _, _ in game.log]
        self.assertLessEqual(before.index(RESTART), 6)
        self.assertTrue(game.qualified, game.end)

    def test_the_first_run_restarts_the_level_it_finds(self):
        """Whatever the user left on the screen is not judged and not walked on."""
        game = play(self, levels.PASSAGE['up'], first=True)
        self.assertEqual(RESTART, game.log[0][0])
        self.assertTrue(game.qualified, game.end)

    def test_a_misread_first_picture_changes_nothing(self):
        """FR-176-FIRST-VIEW-FLICKER, FR-177-DOOR-STEP-FLICKER: no single reading takes the passage back."""
        for change in (levels.dark, levels.no_gold, levels.closed_mouths, levels.far_wall, levels.dirt_around):
            for name in ('up', 'left', 'corner'):
                with self.subTest(change=change.__name__, level=name):
                    game = play(self, levels.PASSAGE[name], see=levels.now_and_then(change, .1, 3))
                    self.assertEqual({'up': 3, 'left': 1, 'corner': 1}[name], game.moves[0][0])
                    self.assertIn(game.judgements[0], (UNKNOWN, NEGATIVE))  # the shop was reached
                    self.assertLessEqual(game.restarts, 1)

    def test_an_unreadable_level_is_given_up_in_time(self):
        def see(scene, game):
            if scene.state == 2:
                levels.no_gold(scene, game)
        game = play(self, levels.PASSAGE['up'], see=see)
        self.assertIsNotNone(game.end)
        self.assertEqual([], game.moves)
        self.assertLess(game.now - game.started, 14 * SECOND)


if __name__ == '__main__':
    unittest.main()
