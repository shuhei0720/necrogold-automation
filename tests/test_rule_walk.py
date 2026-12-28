"""The walk to the shop: whole runs of the product's Controller on drawn levels.

Requirements: from the shop's sight to its door on every side, one step on every
beat, no item ever bought, and one misread picture never ends a run (the user's
2026-12-28 instruction: general rules in place of special cases).
"""
import unittest

from tests import native_levels as levels
from tests.native_world import BEAT, DIRT, DOWN, LEFT, MOVE, MS, NEGATIVE, RIGHT, SECOND, STONE, UP, Game, Level, index


def play(test, rows, seed=1, **wishes):
    game = Game(test, Level(rows, seed=seed), Level(levels.SIGHT['left'], seed=seed + 500), first=False, **wishes)
    return game.play(seconds=60)


class WalkTests(unittest.TestCase):
    def test_every_side_of_the_shop_is_reached_one_step_on_every_beat(self):
        for name, rows in levels.SIGHT.items():
            with self.subTest(name):
                game = play(self, rows)
                self.assertTrue(game.qualified, game.end)
                self.assertEqual(NEGATIVE, game.judgements[-1])  # goods seen in part are judged unknown on the way
                self.assertNotIn(NEGATIVE, game.judgements[:-1])
                self.assertEqual(1, game.restarts)
                self.assertTrue(set(result for _, result in game.moves) <= {'moved', 'dug', 'opened'}, game.moves)
                beats = [round((tap.target_ns - game.taps[0].target_ns) / BEAT, 1) for tap in game.taps if tap.kind == MOVE]
                self.assertEqual([float(n) for n in range(len(beats))], beats)

    def test_the_way_leads_to_the_shop_and_nowhere_else(self):
        for name, wanted in (('left', {LEFT, UP, DOWN}), ('right', {RIGHT, UP, DOWN}), ('up', {UP, LEFT, RIGHT}), ('down', {DOWN, LEFT, RIGHT})):
            with self.subTest(name):
                game = play(self, levels.SIGHT[name])
                self.assertTrue({direction for direction, _ in game.moves} <= wanted, game.moves)

    def test_a_floor_that_reads_as_dirt_now_and_then_is_a_floor_to_the_way(self):
        """FR-144-ROUTE-OSCILLATION: the way changed with every reading, and the run went to and fro."""
        corner = (7, 8)

        def see(scene, game):
            x, y = game.level.player
            if game.number == 0 and scene.state == 2 and len(game.moves) % 2 == 1 and y > 3 and (x, y) != corner:
                scene.tiles[index(corner[0] - x, corner[1] - y)] = DIRT
        game = play(self, levels.BEHIND, see=see)
        self.assertTrue(game.qualified, game.end)
        self.assertLessEqual(len(game.moves), 16)

    def test_a_run_makes_sixteen_steps_at_most(self):
        game = play(self, levels.WINDING)
        self.assertEqual('limit', game.end)
        self.assertEqual(16, len(game.moves))
        self.assertEqual([], game.judgements)
        self.assertFalse(game.qualified)

    def test_a_press_that_did_nothing_or_too_much_ends_the_run_and_is_not_made_again(self):
        """The phone's answer to a tap is no proof of a step: the pictures are."""
        def fault(what):
            count = [0]

            def touch(kind, direction, game):
                count[0] += kind == MOVE
                if kind == MOVE and count[0] == 2:
                    if what == 'nothing':
                        return False
                    game.level.press({'twice': direction, 'other way': {1: 2, 2: 1, 3: 4, 4: 3}[direction]}[what])
                    return what == 'twice'
                return None
            return touch
        for what in ('nothing', 'twice', 'other way'):
            with self.subTest(what):
                game = play(self, levels.SIGHT['corridor'], touch=fault(what))
                self.assertEqual('movement', game.end)
                self.assertEqual(2, len(game.moves))
                self.assertFalse(game.qualified)


class MisreadPictureTests(unittest.TestCase):
    """A tenth of the pictures is misread, or every third one."""

    def test_a_misread_picture_now_and_then_ends_no_run(self):
        """Two misread pictures of the goods one after the other hold them for the user, never as an absence."""
        for change in levels.MISREADINGS:
            for number, name in enumerate(('left', 'up', 'corridor', 'far left')):
                with self.subTest(change=change.__name__, level=name):
                    game = play(self, levels.SIGHT[name], seed=number + 1, see=levels.now_and_then(change, .1, 10 + number))
                    if game.end == 'goods':
                        self.assertIn(change, (levels.no_gold, levels.less_goods, levels.closed_mouths))
                        self.assertNotIn(NEGATIVE, game.judgements)
                        self.assertEqual(0, game.restarts)
                    else:
                        self.assertTrue(game.qualified, game.end)

    def test_a_misread_picture_after_a_press_that_only_opened_the_way_ends_no_run(self):
        """The first press digs the dirt wall and moves nobody; the step after it is planned once more."""
        rows = ['   GGGGGG', '   g,,,,G#########', '   gIII,G........#', '   g,,,,D.......d@#', '   g,,,,G#########', '   GGGGGG']
        for after in range(0, 600, 20):
            when, misread = [], []

            def see(scene, game, after=after, when=when, misread=misread):
                if not when and len(game.taps) == 1 and not game.tap and game.command and game.command.kind == MOVE:
                    when.append(game.now + after * MS)
                if when and not misread and game.now >= when[0] and scene.state == 2:
                    scene.tiles[index(-1, 0)] = STONE
                    misread.append(1)
                return scene
            with self.subTest(after=after):
                game = play(self, rows, see=see)
                self.assertEqual((LEFT, 'dug'), game.moves[0])
                self.assertTrue(game.qualified, game.end)

    def test_a_reading_that_changes_with_every_third_picture_ends_no_run(self):
        """FR-177-DOOR-STEP-FLICKER: the cell of the next step reads as a dirt wall now and then."""
        for change in (levels.dirt_ahead, levels.far_wall, levels.less_gold):
            for name in ('left', 'up', 'corridor'):
                with self.subTest(change=change.__name__, level=name):
                    game = play(self, levels.SIGHT[name], see=levels.every(change, 3))
                    self.assertTrue(game.qualified, game.end)

    def test_a_screen_that_stays_dark_ends_the_run(self):
        """The rule drops single pictures; it does not wait for ever."""
        def see(scene, game):
            if scene.state == 2 and len(game.moves) >= 2:
                levels.dark(scene, game)
        game = play(self, levels.SIGHT['corridor'], see=see)
        self.assertIn(game.end, ('screen', 'late'))
        self.assertLessEqual(len(game.moves), 3)
        self.assertLess(game.now - game.started, 12 * SECOND)

    def test_a_way_that_stays_closed_ends_the_run(self):
        def see(scene, game):
            if scene.state == 2 and len(game.moves) >= 2:
                for step in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    scene.tiles[levels.index(*step)] = levels.STONE
        game = play(self, levels.SIGHT['corridor'], see=see)
        self.assertIn(game.end, ('no path', 'movement'))
        self.assertLessEqual(len(game.moves), 3)


if __name__ == '__main__':
    unittest.main()
