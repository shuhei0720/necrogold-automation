"""A cracked dirt wall or a cracked wall of the hardest kind ends the level.

The user, 2026-12-23: such a level is restarted whatever the gold wall says; a
crack on a stone-mixed wall goes on.  The reading of the wall is tested in
``tests/test_native_crack163.py``; here the level is left after a report, from
every place of a run, and goods in sight are judged first.
"""
import unittest

from tests import native_levels as levels
from tests import native_world as world
from tests.native_world import MOVE, NEGATIVE, PAUSE, RESTART, TARGET, Game, Level

DIRT, BRICK, COBBLE = 1, 2, 3


def wall_of(scene):
    """A wall cell of the picture."""
    return next((i % 23 - 11, i // 23 - 5) for i in range(230) if scene.tiles[i] in (world.STONE, world.DIRT))


def on_level(number, kind=DIRT, when=lambda game: True):
    """The cracked wall is seen on this level only."""
    def crack(scene, game):
        if game.number == number and scene.state == 2 and not game.paused and when(game):
            return (kind, *wall_of(scene))
    return crack


class CrackTests(unittest.TestCase):
    def play(self, first=False, crack=None, name='corridor', **wishes):
        game = Game(self, Level(levels.SIGHT[name]), Level(levels.SIGHT['left'], seed=9), first=first, crack=crack, **wishes)
        return game.play(seconds=60)

    def test_the_level_is_left_and_the_next_one_is_played(self):
        for kind in (DIRT, BRICK):
            with self.subTest(kind):
                game = self.play(crack=on_level(0, kind))
                self.assertEqual([(0, kind)], [crack[:2] for crack in game.cracks])
                self.assertEqual([PAUSE, RESTART], [tap.kind for tap in game.taps][:2])
                self.assertEqual([NEGATIVE], game.judgements)
                self.assertTrue(game.qualified)

    def test_a_stone_mixed_wall_goes_on(self):
        plain, game = self.play(), self.play(crack=on_level(0, COBBLE))
        self.assertEqual([], game.cracks)
        self.assertEqual(plain.moves, game.moves)

    def test_in_the_middle_of_a_walk(self):
        for steps in (1, 2, 4):
            with self.subTest(steps=steps):
                game = self.play(crack=on_level(0, when=lambda g: len(g.moves) >= steps))
                self.assertEqual(1, len(game.cracks))
                kinds = [tap.kind for tap in game.taps]
                self.assertIn(kinds[:kinds.index(PAUSE)], ([MOVE] * steps, [MOVE] * (steps + 1)))
                self.assertEqual(RESTART, kinds[kinds.index(PAUSE) + 1])
                self.assertTrue(game.qualified)

    def test_every_level_may_be_left_for_it_more_than_twelve_times(self):
        rooms = [Level(levels.SIGHT['corridor'], seed=20 + n) for n in range(15)]
        game = Game(self, *rooms, Level(levels.SIGHT['left'], seed=9), first=False,
                    crack=lambda scene, g: (DIRT, *wall_of(scene)) if g.number < 15 and scene.state == 2 and not g.paused else None)
        game.play(seconds=170)
        self.assertEqual(list(range(15)), [crack[0] for crack in game.cracks])
        self.assertEqual([NEGATIVE], game.judgements)
        self.assertTrue(game.qualified)

    def test_a_series_that_may_restart_no_more_plays_the_level(self):
        """Forty-eight restarts are the most of a run; the level after them is walked, cracked or not."""
        game = Game(self, *(Level(levels.CLOSED, seed=30 + n) for n in range(48)), Level(levels.SIGHT['left'], seed=9), first=False,
                     crack=lambda scene, g: (DIRT, *wall_of(scene)) if g.number >= 48 and scene.state == 2 and not g.paused else None)
        game.play(seconds=170)
        self.assertEqual(48, game.restarts)
        self.assertEqual([], game.cracks)
        self.assertEqual([NEGATIVE], game.judgements)

    def test_goods_in_sight_are_judged_first(self):
        """The ring may lie in the shop of a level with a cracked wall."""
        game = Game(self, Level(levels.SIGHT['left'], ring=True), Level(levels.SIGHT['left'], seed=9), first=False,
                    crack=lambda scene, g: (DIRT, *wall_of(scene)) if scene.goods else None).play()
        self.assertEqual([TARGET], game.judgements)
        self.assertEqual([], game.cracks)
        self.assertNotIn(RESTART, [tap.kind for tap in game.taps])
        self.assertTrue(game.paused)

    def test_a_report_of_something_that_is_no_wall_or_no_longer_there_is_not_taken(self):
        game = Game(self, Level(levels.SIGHT['corridor']), first=False).play(until=lambda g: g.status().moves == 1)
        report = game.lib.ng2_controller_crack_at
        wall = wall_of(game.level.scene(game.now))
        accepted = game.status().last_capture_id
        for name, given in {
            'an older picture': (accepted - 1, game.prefix, DIRT, *wall),
            'a picture not yet seen': (accepted + 1, game.prefix, DIRT, *wall),
            'before another tap': (accepted, game.prefix + 1, DIRT, *wall),
            'a floor cell': (accepted, game.prefix, DIRT, 0, 0),
            'outside the picture': (accepted, game.prefix, DIRT, 12, 0),
            'a kind that goes on': (accepted, game.prefix, COBBLE, *wall),
            'no kind': (accepted, game.prefix, 0, *wall),
        }.items():
            with self.subTest(name):
                self.assertEqual(0, report(game.engine, *given, 900, game.now))
        self.assertEqual(1, report(game.engine, accepted, game.prefix, DIRT, *wall, 900, game.now))
        self.assertEqual(0, report(game.engine, accepted, game.prefix, DIRT, *wall, 900, game.now), 'once for a level')


if __name__ == '__main__':
    unittest.main()
