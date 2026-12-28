"""When a run may pause the game.

The rule: the pause button is pressed only from a picture of the running game
that was taken after the last change of the screen had time to be drawn, and
only while nothing lies over the button.  A sheet over it (a notification, the
control centre) makes the picture unreadable: nothing is pressed.  The phone's
volume bar leaves the picture readable: the steps go on and the pause alone
waits, but never past the run's own limits.
"""
import unittest

from tests import native_levels as levels
from tests.native_world import MOVE, MS, NEGATIVE, PAUSE, RESTART, RESUME, SECOND, TARGET, UNKNOWN, WIDTH, Game, Level

SETTLED = 200 * MS


def bar(scene, left=83, right=141, level=.6, white=252, empty=57, rows=(2,), edge=()):
    """The volume bar in the picture: its white part, the edge, and its empty part."""
    split = left + round((right - left) * level)
    line = [white] * (split - left) + [empty] * (right - split)
    line[split - left:split - left + len(edge)] = edge
    for y in rows:
        scene.signature[y * WIDTH + left:y * WIDTH + right] = line[:right - left]


def between(change, start, end):
    """``see`` of a game: the running game's pictures of these seconds are changed."""
    def see(scene, game):
        if scene.state == 2 and start * SECOND <= game.now - game.started < end * SECOND:
            change(scene)
    return see


class PauseTests(unittest.TestCase):
    def closed(self, see=None, first=False, **wishes):
        """A level with nothing to walk to: it is left at once."""
        return Game(self, Level(levels.CLOSED), Level(levels.SIGHT['left'], seed=9), first=first, see=see, **wishes)

    def paused_at(self, game):
        game.play(until=lambda g: any(tap.kind == PAUSE for tap in g.taps), seconds=30)
        taps = [tap for tap in game.taps if tap.kind == PAUSE]
        return (game.now - game.started) / SECOND if taps else None

    def test_a_pause_never_comes_from_a_picture_of_a_screen_still_changing(self):
        seen = 0
        for name in ('left', 'corridor'):
            for first in (True, False):
                with self.subTest(level=name, first=first):
                    game = Game(self, *(Level(levels.CLOSED, seed=n) for n in range(3)), Level(levels.SIGHT[name], seed=9), first=first).play()
                    self.assertTrue(game.qualified)
                    events = [event for event in game.events() if event.end_ns]
                    for before, after in zip(events, events[1:]):
                        if after.command.kind == PAUSE and before.command.kind in (RESUME, RESTART):
                            seen += 1
                            self.assertGreaterEqual(after.command.source_start_ns - before.end_ns, SETTLED)
        self.assertGreater(seen, 7)

    def test_undecided_goods_are_looked_at_three_times_at_most_from_one_place_while_the_pause_waits(self):
        for answers in ([UNKNOWN] * 99, [UNKNOWN, NEGATIVE], [UNKNOWN, TARGET]):
            given, places = iter(answers), []

            def judge(scene, game, given=given, places=places):
                places.append(game.level.player)
                return next(given)
            game = Game(self, Level(levels.SIGHT['left'], ring=answers[1] == TARGET), Level(levels.SIGHT['left'], seed=9), first=False,
                        see=between(bar, 0, 99), judge=judge).play(until=lambda g: g.number or g.end)
            with self.subTest(answers=answers[:2]):
                self.assertEqual(answers[:len(places)], game.judgements)
                self.assertEqual(int(answers[1] == NEGATIVE), game.restarts)
                if answers[1] == UNKNOWN:
                    self.assertEqual(3, max(places.count(place) for place in places))

    def test_nothing_is_pressed_while_a_sheet_lies_over_the_button(self):
        covered = between(lambda scene: setattr(scene, 'state', 0), 0, 2.3)
        at = self.paused_at(self.closed(covered))
        self.assertGreaterEqual(at, 2.3)
        self.assertLess(at, 3.3)

    def test_a_sheet_that_stays_ends_the_run_without_a_pause(self):
        for since in (0, .5, 1, 1.5, 2, 2.4, 3):
            with self.subTest(since=since):
                game = Game(self, Level(levels.SIGHT['corridor']), first=False,
                            see=between(lambda scene: setattr(scene, 'state', 0), since, 99))
                game.play(until=lambda g: g.now - g.started >= (since + .3) * SECOND)
                pressed = len(game.taps) + int(bool(game.command))  # a step planned from a clear picture
                game.play()
                self.assertNotIn(PAUSE, [tap.kind for tap in game.taps])
                self.assertEqual('screen', game.end)
                self.assertLessEqual(len(game.taps), pressed)
                self.assertLess((game.now - game.started) / SECOND, since + 8)

    def test_a_sheet_that_comes_right_after_any_picture_only_delays_the_pause(self):
        """The sheet's own picture is the newest one when the pause would be planned."""
        class Covered(Game):
            after, seen = 0, 0

            def observe(self, taken):
                super().observe(taken)
                self.seen += 1
                if self.seen == self.after:
                    covered = self.level.scene(self.now)
                    covered.state = 0
                    start = max(self.now, taken[0] + self.PICTURE_TAKES + MS)
                    self.now = start + self.PICTURE_TAKES
                    super().observe((start, self.prefix, False, covered))

        for after in range(1, 9):
            with self.subTest(after=after):
                game = Covered(self, Level(levels.CLOSED), Level(levels.SIGHT['left'], seed=9), first=False)
                game.after = after
                self.paused_at(game)
                self.assertIn(PAUSE, [tap.kind for tap in game.taps])
                self.assertFalse([event.reason for event in game.events() if event.outcome == 3])

    def test_a_pause_planned_before_the_sheet_came_is_not_sent(self):
        game = self.closed().play(until=lambda g: g.command and g.command.kind == PAUSE)
        planned = game.command
        game.command = None
        covered = game.level.scene(game.now)
        covered.state = 0
        game.taking = (game.now, game.prefix, False, covered)
        game.now += game.PICTURE_TAKES
        game.observe(game.taking)
        game.taking = None
        now = max(game.now, planned.not_before_ns)
        self.assertEqual(0, game.lib.ng2_controller_begin(game.engine, planned.id, now, 1, 0, 1))

    def test_the_pause_waits_for_the_volume_bar(self):
        plain = self.paused_at(self.closed())
        self.assertLess(plain, 1.5)
        forms = {
            'full volume': dict(level=1.),
            'silent': dict(level=0.),
            'a third': dict(level=.33),
            'a blurred edge': dict(level=.5, edge=(150,)),
            'the empty part while it slides': dict(empty=82),
            'half out': dict(left=94, right=130),
            'the narrowest received': dict(left=95, right=130),
            'the row below': dict(rows=(3,)),
            'both rows': dict(rows=(2, 3)),
        }
        for name, form in forms.items():
            with self.subTest(form=name):
                at = self.paused_at(self.closed(between(lambda scene: bar(scene, **form), 0, 3)))
                self.assertGreaterEqual(at, 3)
                self.assertLess(at, 3.6)

    def test_what_the_game_draws_there_is_not_waited_for(self):
        def flat(left, right, value, row=2):
            """One even stretch, the dark of the game on both sides of it."""
            def change(scene):
                scene.signature[row * WIDTH + 80:row * WIDTH + 144] = [0] * 64
                scene.signature[row * WIDTH + left:row * WIDTH + right] = [value] * (right - left)
            return change
        cases = {
            'an even stretch of the longest received width': flat(104, 120, 90),
            'a wide one that ends on the button': flat(80, 114, 90),
            'a wide one right of the button': flat(110, 144, 90),
            'the dark': flat(80, 144, 20),
            'the bar lower in the picture': lambda scene: bar(scene, rows=(4,)),
            'a sheet across the top': flat(80, 144, 130),
        }
        plain = self.paused_at(self.closed())
        for name, change in cases.items():
            with self.subTest(case=name):
                self.assertAlmostEqual(plain, self.paused_at(self.closed(between(change, 0, 99))), delta=.1)

    def test_a_bar_that_stays_never_costs_a_run_its_end(self):
        """The level is left all the same, the goods are judged and the run ends by itself."""
        for name, game in {
            'nothing to walk to': self.closed(between(bar, 0, 999)),
            'the goods': Game(self, Level(levels.SIGHT['left']), first=False, see=between(bar, 0, 999)),
            'the first level': self.closed(between(bar, 0, 999), first=True),
        }.items():
            with self.subTest(name):
                game.play(seconds=80)
                self.assertIsNotNone(game.end)
                self.assertIn(PAUSE, [tap.kind for tap in game.taps])
                self.assertNotEqual('unknown input', game.end)
                self.assertTrue(game.paused or game.qualified)

    def test_the_steps_go_on_under_the_volume_bar(self):
        plain = Game(self, Level(levels.SIGHT['corridor']), first=False).play()
        under = Game(self, Level(levels.SIGHT['corridor']), first=False, see=between(bar, 1, 5)).play()
        self.assertTrue(under.qualified)
        self.assertEqual(plain.moves, under.moves)
        self.assertEqual([tap.target_ns for tap in plain.taps if tap.kind == MOVE],
                         [tap.target_ns for tap in under.taps if tap.kind == MOVE])


if __name__ == '__main__':
    unittest.main()
