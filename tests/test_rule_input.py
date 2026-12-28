"""The input safety of a run: who may tap, when, and what an unclear answer means.

Requirements (docs/contracts/native-control.md): the owner, the foreground, the
lock and a cancel win over everything at any moment; a tap goes out once, inside
its own time; an answer that is not known is never sent again and freezes the run.
"""
import ctypes as C
import unittest

from tests import native_core as core
from tests import native_levels as levels
from tests.native_world import MOVE, MS, PAUSE, REASONS, RESTART, SECOND, Game, Level

REASON = {name: number for number, name in REASONS.items()}


class InputTests(unittest.TestCase):
    def game(self, name='corridor', first=False, **wishes):
        return Game(self, Level(levels.SIGHT[name]), Level(levels.SIGHT['left'], seed=9), first=first, **wishes)

    MOMENTS = {
        'the first pictures': lambda g: len(g.pictures) >= 2,
        'a step planned': lambda g: g.command and g.command.kind == MOVE,
        'the third step answered': lambda g: len(g.moves) == 3 and not g.tap,
        'the goods': lambda g: g.worker,
        'the pause on its way': lambda g: g.command and g.command.kind == PAUSE,
        'the pause screen': lambda g: g.paused and not g.tap,
        'the restart on its way': lambda g: g.command and g.command.kind == RESTART,
    }

    def test_nothing_is_tapped_once_the_app_says_stop(self):
        stops = {
            'foreground': lambda g: setattr(g, 'foreground', 0),
            'locked': lambda g: setattr(g, 'locked', 1),
            'owner': lambda g: setattr(g, 'owner', 0),
            'cancelled': lambda g: g.lib.ng2_controller_cancel(g.engine, g.now, REASON['cancelled']),
        }
        for moment, reached in self.MOMENTS.items():
            for name, stop in stops.items():
                with self.subTest(moment=moment, stop=name):
                    game = self.game().play(until=reached)
                    self.assertFalse(game.status().terminal)
                    sent = len(game.taps)
                    stop(game)
                    game.play(seconds=20)
                    later = [tap.kind for tap in game.taps[sent:]]
                    self.assertTrue(set(later) <= ({PAUSE} if name == 'cancelled' else set()), later)
                    self.assertIsNotNone(game.end)
                    self.assertFalse(game.qualified)

    def test_nothing_is_tapped_while_the_newest_picture_shows_no_known_screen(self):
        """A sheet, a banner or a dark screen lies over the game: whatever was planned is not sent."""
        for moment in ('a step planned', 'the pause screen'):
            for after in range(0, 520 if moment == 'a step planned' else 200, 40):
                since = []

                def see(scene, game, reached=self.MOMENTS[moment], after=after, since=since):
                    if not since and reached(game):
                        since.append(game.now + after * MS)
                    if since and game.now >= since[0]:
                        scene.state = scene.restart_label = scene.goods = scene.beat_valid = 0
                    return scene
                game = self.game(see=see).play(seconds=30)
                with self.subTest(moment, after=after):
                    # the picture taken at that moment is the first the Controller could know
                    late = [tap.kind for tap in game.taps if tap.not_before_ns > since[0] + 60 * MS]
                    self.assertEqual([], late)
                    self.assertIsNotNone(game.end)

    def test_an_answer_that_is_not_known_freezes_the_run(self):
        for kind in (MOVE, PAUSE, RESTART):
            with self.subTest(kind):
                game = self.game()

                def touch(what, direction, g, kind=kind):
                    if what == kind:
                        g.answer = -1
                game.touch = touch
                game.play(seconds=40)
                self.assertEqual('unknown input', game.end)
                self.assertEqual(kind, game.taps[-1].kind)
                self.assertEqual(1, [tap.kind for tap in game.taps].count(kind) if kind != MOVE else len(game.taps))

    def test_a_planned_tap_goes_out_once_and_only_in_its_time(self):
        def planned():
            game = self.game().play(until=lambda g: g.command and g.command.kind == MOVE)
            return game, game.command, max(game.now, game.command.not_before_ns)
        game, ticket, now = planned()
        begin = game.lib.ng2_controller_begin
        self.assertNotEqual(1, begin(game.engine, ticket.id, ticket.not_before_ns - 1, 1, 0, 1), 'a nanosecond early')
        game, ticket, now = planned()
        self.assertNotEqual(1, begin(game.engine, ticket.id + 1, now, 1, 0, 1), 'another tap')
        self.assertEqual(1, begin(game.engine, ticket.id, ticket.deadline_ns, 1, 0, 1), 'the last moment is still in time')
        self.assertNotEqual(1, begin(game.engine, ticket.id, ticket.deadline_ns, 1, 0, 1), 'a second time')
        game, ticket, now = planned()
        self.assertNotEqual(1, begin(game.engine, ticket.id, ticket.deadline_ns + 1, 1, 0, 1), 'a nanosecond late')
        for state in ((0, 0, 1), (1, 1, 1), (1, 0, 0)):
            game, ticket, now = planned()
            self.assertNotEqual(1, begin(game.engine, ticket.id, now, *state), state)

    def test_a_tap_planned_from_an_old_picture_is_not_sent(self):
        """No picture for three seconds: the run ends and the plan is worth nothing."""
        game = self.game().play(until=lambda g: g.command and g.command.kind == MOVE)
        game.command = None  # the app was too slow
        game.next_picture = game.now + 60 * SECOND
        sent = len(game.taps)
        game.play(seconds=20)
        self.assertEqual('stale', game.end)
        self.assertEqual(sent, len(game.taps))

    def test_a_picture_of_before_the_answer_proves_no_step(self):
        """A picture that is not steady, from another prefix, or older than the last one is dropped."""
        game = self.game().play(until=lambda g: len(g.moves) == 2 and not g.tap and not g.taking)
        before = game.status()
        scene, seen = game.level.scene(game.now), core.none()
        seen.hud_mask = 15
        observe = game.lib.ng2_controller_observe_irregular_at
        for name, values in {
            'not steady': (game.serial + 5, game.now - 30 * MS, game.now, game.prefix, 0, game.now),
            'another prefix': (game.serial + 6, game.now - 30 * MS, game.now, game.prefix - 1, 1, game.now),
            'an old number': (before.last_capture_id, game.now - 30 * MS, game.now, game.prefix, 1, game.now),
        }.items():
            with self.subTest(name):
                observe(game.engine, C.byref(scene), C.byref(seen), *values)
                after = game.status()
                self.assertEqual((before.x, before.y, before.inputs, before.input_state), (after.x, after.y, after.inputs, after.input_state))

    def test_a_tap_the_game_did_not_take_is_no_step(self):
        missed = []

        def touch(kind, direction, game):
            if kind == MOVE and len(game.moves) == 3 and not missed:
                missed.append(game.now)
                return False
        game = self.game(touch=touch)
        start = game.level.player
        while not game.end and not game.tap or len(game.moves) < 7 and not game.end:
            game.step()
            status = game.status()
            if status.input_state == 0:
                self.assertEqual((game.level.player[0] - start[0], game.level.player[1] - start[1]), (status.x, status.y))
        self.assertEqual(1, len(missed))

    def test_no_run_lasts_longer_than_three_minutes(self):
        def see(scene, game):  # always something new, never a shop, never a passage
            if scene.state == 2:
                scene.gold_state = 0 if game.serial % 60 < 30 else 1
        game = Game(self, Level(levels.CLOSED), first=False, see=see)
        game.play(seconds=300)
        self.assertIsNotNone(game.end)
        self.assertLessEqual(game.now - game.started, 181 * SECOND)

    def test_every_tap_is_told_from_begin_to_answer(self):
        game = self.game().play(seconds=60)
        self.assertTrue(game.qualified)
        told = {event.command.id: event for event in game.events() if event.begin_ns}
        self.assertEqual([tap.id for tap in game.taps], sorted(told))
        self.assertTrue(all(event.outcome == 2 and event.end_ns > event.begin_ns for event in told.values()))


if __name__ == '__main__':
    unittest.main()
