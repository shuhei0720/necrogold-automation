"""The time limits of a run, and what a run does that nothing can be read in.

Requirements (docs/contracts/native-control.md): a run ends after 180 seconds, a walk
after 45, both without another step; the series ends all its runs; without a picture, or
without a known screen, nothing is pressed and the run ends after four seconds; the
work on a picture of the goods has the time of its level.
"""
import unittest

from tests import native_case as case
from tests import native_levels as levels
from tests.native_world import MOVE, MS, NEGATIVE, PART, PAUSE, RESTART, SECOND, TARGET, UNKNOWN, WHOLE, Game, Level


class LimitTests(unittest.TestCase):
    def game(self, name='corridor', first=False, **wishes):
        rows = levels.CLOSED if name == 'closed' else levels.SIGHT[name]
        return Game(self, Level(rows), Level(levels.SIGHT['left'], seed=9), first=first, **wishes)

    def lasted(self, game):
        return (game.now - game.started) / SECOND

    def test_the_end_of_the_series_ends_the_run_at_every_moment(self):
        for lasts in (.02, .5, 1.5, 3, 4.5):
            with self.subTest(lasts=lasts):
                game = self.game(lasts=int(lasts * SECOND)).play()
                self.assertIn(game.end, ('session', 'stale'))  # a step that would end after it is not planned
                self.assertAlmostEqual(lasts, self.lasted(game), delta=.05 if game.end == 'session' else .6)
                self.assertLess(self.lasted(game), lasts + .05)
                self.assertTrue(all(tap.not_before_ns <= game.started + lasts * SECOND for tap in game.taps))

    def test_without_any_picture_the_run_ends_after_four_seconds(self):
        for first in (True, False):
            with self.subTest(first=first):
                game = self.game(first=first)
                game.next_picture = game.now + 60 * SECOND
                game.play()
                self.assertEqual(('screen', []), (game.end, game.taps))
                self.assertAlmostEqual(4, self.lasted(game), delta=.1)

    def test_a_pause_screen_that_turns_dark_ends_the_run_after_four_seconds(self):
        since = []

        def see(scene, game):
            if game.paused and not since:
                since.append(game.now)
            if since and game.now >= since[0] + 80 * MS:
                scene.state = scene.restart_label = 0
        game = self.game('closed', see=see).play()
        self.assertEqual([PAUSE], [tap.kind for tap in game.taps])
        self.assertEqual('screen', game.end)
        self.assertLess((game.now - since[0]) / SECOND, 4.5)

    def test_a_run_judges_four_shops_that_need_no_step(self):
        """A shop reached by walking ends the run; one in view at once is judged and left where the run stands."""
        def series(shops):
            before = [Level(levels.SIGHT['side deep'], seed=seed + 1) for seed in range(shops)]
            for level in before:
                level.open = True
            return Game(self, *before, Level(levels.SIGHT['left'], seed=9), first=False).play(seconds=60)
        three, four = series(3), series(4)
        self.assertEqual([NEGATIVE] * 4, three.judgements)  # the fourth was walked to
        self.assertEqual([PAUSE, RESTART] * 3 + [MOVE] * 4, [tap.kind for tap in three.taps][:10])
        self.assertEqual(('limit', [NEGATIVE] * 4), (four.end, four.judgements))
        self.assertEqual([PAUSE, RESTART] * 3 + [PAUSE], [tap.kind for tap in four.taps])

    def test_forty_eight_restarts_are_the_most_of_a_run(self):
        """Levels without any way to a shop: the forty-ninth is not restarted any more."""
        rooms = [Level(levels.CLOSED, seed=30 + number) for number in range(50)]
        game = Game(self, *rooms, first=False).play(seconds=170)
        self.assertEqual((48, 48, 'limit'), (game.restarts, game.number, game.end))
        self.assertEqual([], game.judgements)
        self.assertEqual([], game.moves)

    def test_a_walk_ends_after_forty_five_seconds(self):
        """An app that is slow to send: one step in ten seconds, the others are planned again."""
        class Slow(Game):
            def step(self):
                if self.command and self.command.kind == MOVE and self.taps and self.now - self.taps[-1].target_ns < 10 * SECOND:
                    self.command = None
                super().step()
        game = Slow(self, Level(levels.SIGHT['corridor']), first=False).play(seconds=100)
        self.assertIn(game.end, ('limit', 'stale'))  # a step that would end after it is not planned
        self.assertAlmostEqual(45, (game.now - game.status().walk_started_ns) / SECOND, delta=1)

    def test_a_judgement_has_the_time_of_the_level(self):
        """TEST180 (93faadfb, a hot phone about three times slower): the work on a picture that was fresh when
        it began is not thrown away after a tenth of a second; it ends with the level's own three seconds."""
        for took, judged in ((95, True), (105, True), (300, True), (1500, True), (3500, False)):
            with self.subTest(took=took):
                game = self.game('left')
                game.JUDGE_TAKES = took * MS
                game.play()
                self.assertEqual(judged, NEGATIVE in game.judgements and game.qualified)
                self.assertEqual(judged, RESTART in [tap.kind for tap in game.taps])
                self.assertEqual(1, game.cycle().job_id)  # the one picture is judged once
                if not judged:
                    self.assertEqual('late', game.end)

    def test_a_whole_view_that_waited_for_a_long_judgement_is_judged(self):
        """Review of TEST180: goods seen partly are judged first and the whole view that came meanwhile waits.
        When the first answer took longer than a picture stays fresh, the next picture is judged instead."""
        for took in (50, 90, 160, 300, 1000):
            with self.subTest(took=took):
                begun = []

                def see(scene, game):
                    if scene.goods == WHOLE and not begun:
                        if game.worker:  # the part is being judged: from now on the goods show wholly
                            begun.append(game.now)
                        else:
                            scene.goods = PART
                game = self.game('left', see=see)
                game.JUDGE_TAKES = took * MS
                game.play()
                self.assertEqual([UNKNOWN, NEGATIVE], game.judgements)
                self.assertTrue(game.qualified)

    def test_a_ring_that_is_seen_late_is_held_and_never_restarted_away(self):
        for took in (105, 300, 900, 3500):  # the last answer comes after the level's time
            with self.subTest(took=took):
                game = Game(self, Level(levels.SIGHT['left'], ring=True), Level(levels.SIGHT['left'], seed=9), first=False)
                game.JUDGE_TAKES = took * MS
                game.play()
                self.assertEqual(1, game.cycle().candidate_latched)
                self.assertEqual('goods', game.end)
                self.assertNotIn(NEGATIVE, game.judgements)
                self.assertNotIn(RESTART, [tap.kind for tap in game.taps])

    def test_a_run_that_ends_on_pictures_that_say_nothing_names_the_first_and_the_last_of_them(self):
        """TEST179 (4fb48c3c, 7e86e37d: about three seconds of pictures that could not be read, none of them in
        the record): the app keeps the pictures the stop names, so the first is named while they last."""
        class Blind(Game):
            def observe(self, taken):
                super().observe(taken)
                if taken[3].state == 0:
                    self.blind.append(self.serial)
                    self.blind_ns.append(self.now)

        def blind(start, end):
            def see(scene, game):
                if scene.state == 2 and start * SECOND <= game.now - game.started < end * SECOND:
                    scene.state = 0
            game = Blind(self, Level(levels.SIGHT['corridor']), first=False, see=see)
            game.blind, game.blind_ns = [], []
            return game

        game = blind(2, 99).play(until=lambda g: len(g.blind) >= 3)
        seen = case.stop_detail(game.lib, game.engine)
        self.assertEqual((0, game.blind[0], game.blind[0] - 1), (seen.valid, seen.anchor_capture_id, seen.observed_capture_id))
        game.play()
        seen = case.stop_detail(game.lib, game.engine)
        self.assertEqual('screen', game.end)
        last = max(number for number, at in zip(game.blind, game.blind_ns) if at <= seen.at_ns)  # one more may follow the stop
        self.assertEqual((1, game.blind[0], last), (seen.valid, seen.anchor_capture_id, seen.observed_capture_id))
        self.assertGreater(last, game.blind[0] + 20)
        game = blind(2, 2.5).play(until=lambda g: g.now - g.started >= 3 * SECOND)
        seen = case.stop_detail(game.lib, game.engine)
        self.assertGreater(len(game.blind), 3)
        self.assertEqual((0, 0, None), (seen.valid, seen.anchor_capture_id, game.end))  # the game came back: nothing is named

    def test_a_restart_that_shows_the_same_level_is_no_new_level(self):
        """The menu may close without a restart: the same level is not walked as a new one."""
        game = Game(self, Level(levels.CLOSED, seed=3), Level(levels.SIGHT['left'], seed=3), first=False).play()
        self.assertEqual([PAUSE, RESTART], [tap.kind for tap in game.taps])
        self.assertEqual('restart', game.end)

    def test_only_the_restart_entry_of_the_pause_screen_is_pressed(self):
        def see(scene, game):
            if scene.state == 1:
                scene.restart_label = 0
        for name, first in (('closed', False), ('left', False), ('left', True)):
            with self.subTest(level=name, first=first):
                game = self.game(name, first=first, see=see).play(seconds=60)
                self.assertNotIn(RESTART, [tap.kind for tap in game.taps])
                self.assertIsNotNone(game.end)

    def test_a_planned_restart_is_not_pressed_once_its_entry_is_gone(self):
        for name, first in (('closed', False), ('left', False), ('left', True)):
            entry = [1]

            def see(scene, game, entry=entry):
                if scene.state == 1:
                    scene.restart_label = entry[0]
            with self.subTest(level=name, first=first):
                game = self.game(name, first=first, see=see).play(until=lambda g: g.command and g.command.kind == RESTART)
                ticket, game.command, entry[0] = game.command, None, 0
                game.play(until=lambda g, since=game.serial: g.serial >= since + 3)
                game.lib.ng2_controller_cycle_intent_commit(game.engine, game.cycle().job_id, ticket.id, ticket.source_capture_id,
                                                            game.prefix, game.now)
                self.assertLess(game.now, ticket.deadline_ns)
                self.assertNotEqual(1, game.lib.ng2_controller_begin(game.engine, ticket.id, game.now, 1, 0, 1))
                self.assertNotIn(RESTART, [tap.kind for tap in game.play().taps])

    def test_a_finished_run_is_not_handed_over_on_an_old_picture(self):
        game = self.game('left')
        finish, handed = game.lib.ng2_controller_continuous_finish, []
        game.lib = _With(game.lib, ng2_controller_continuous_finish=lambda *source: handed.append(source) or 0)
        game.play(until=lambda g: handed)
        engine, capture, start, prefix, now = handed[0]
        self.assertEqual(0, finish(engine, capture, start, prefix, now + 5 * SECOND))
        self.assertFalse(game.qualified)


class _With:
    """The product library with some functions replaced."""
    def __init__(self, lib, **functions):
        self.__dict__.update(functions, _lib=lib)

    def __getattr__(self, name):
        return getattr(self._lib, name)


if __name__ == '__main__':
    unittest.main()
