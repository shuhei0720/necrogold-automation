"""The input safety of a run: who may tap, when, and what an unclear answer means.

Requirements (docs/contracts/native-control.md): the owner, the foreground, the
lock and a cancel win over everything at any moment; a tap goes out once, inside
its own time; an answer that is not known is never sent again and freezes the run.
"""
import ctypes as C
import unittest
from unittest import mock

from tests import native_core as core
from tests import native_levels as levels
from tests.native_world import DIRT, MOVE, MS, PAUSE, REASONS, RESTART, RESUME, SECOND, VECTORS, Game, Level

REASON = {name: number for number, name in REASONS.items()}


class InputTests(unittest.TestCase):
    def game(self, name='corridor', first=False, **wishes):
        return Game(self, Level(levels.SIGHT[name]), Level(levels.SIGHT['left'], seed=9), first=first, **wishes)

    MOMENTS = {
        'the first pictures': lambda g: len(g.pictures) >= 2,
        'a step planned': lambda g: g.command and g.command.kind == MOVE,
        'a step on its way': lambda g: g.tap and g.tap[0].kind == MOVE,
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
                    if moment == 'a step on its way' and name == 'cancelled':
                        self.assertEqual('unknown input', game.end)

    def test_nothing_is_tapped_while_the_newest_picture_shows_no_known_screen(self):
        """A sheet, a banner or a dark screen lies over the game: whatever was planned is not sent."""
        for moment in ('a step planned', 'the pause screen'):
            for after in range(0, 520 if moment == 'a step planned' else 200, 40):
                since, covered = [], []

                def see(scene, game, reached=self.MOMENTS[moment], after=after, since=since, covered=covered):
                    if not since and reached(game):
                        since.append(game.now + after * MS)
                    if since and game.now >= since[0]:
                        covered.append(game.now)
                        scene.state = scene.restart_label = scene.goods = scene.beat_valid = 0
                    return scene
                game = self.game(see=see).play(seconds=30)
                with self.subTest(moment, after=after):
                    known = covered[0] + game.PICTURE_TAKES + 5 * MS  # the Controller has the first covered picture
                    late = [tap.kind for tap, begun in zip(game.taps, game.begun) if begun > known]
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
        for reason, state in {'foreground': (0, 0, 1), 'locked': (1, 1, 1), 'owner': (1, 0, 0)}.items():
            game, ticket, now = planned()
            self.assertNotEqual(1, begin(game.engine, ticket.id, now, *state), state)
            self.assertEqual(reason, game.end)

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
        for name, (number, prefix, steady) in {
            'not steady': (game.serial + 5, game.prefix, 0),
            'another prefix': (game.serial + 6, game.prefix - 1, 1),
            'an old number': (before.last_capture_id, game.prefix, 1),
        }.items():
            game.now += 40 * MS
            with self.subTest(name):
                observe(game.engine, C.byref(scene), C.byref(seen), number, game.now - 30 * MS, game.now, prefix, steady, game.now)
                after = game.status()
                self.assertEqual((before.x, before.y, before.inputs, before.input_state), (after.x, after.y, after.inputs, after.input_state))
                self.assertEqual((before.accepted_frames, before.last_capture_id), (after.accepted_frames, after.last_capture_id))

    def test_a_picture_that_is_old_or_was_taken_before_the_last_one_is_dropped(self):
        for name, times in {
            'taken more than three seconds ago': lambda g: (g.now - 3100 * MS, g.now),
            'begun with the last one': lambda g: (g.status().last_capture_start_ns, g.now),
            'ended with the last one': lambda g: (g.status().last_capture_end_ns - MS, g.status().last_capture_end_ns),
        }.items():
            with self.subTest(name):
                if 'seconds' in name:
                    game = self.game()
                    game.next_picture = game.now + 60 * SECOND
                    game.play(until=lambda g: g.now - g.started >= 3200 * MS)
                else:
                    game = self.game().play(until=lambda g: len(g.pictures) == 3 and not g.taking)
                self.assertIsNone(game.end)
                game.now += 60 * MS
                self.assertFalse(game.show(game.level.scene(game.now), *times(game)))
                self.assertTrue(game.show(game.level.scene(game.now), game.now - 20 * MS, game.now))

    def test_a_menu_tap_is_done_only_on_a_picture_begun_after_its_answer(self):
        for kind, first, name in ((RESUME, True, 'the pause'), (PAUSE, False, 'closed'), (RESTART, False, 'closed'),
                                  (PAUSE, False, 'left'), (RESTART, False, 'left')):
            with self.subTest(kind=kind, level=name):
                level = Level(levels.CLOSED if name == 'closed' else levels.SIGHT['left'])
                game = Game(self, level, Level(levels.SIGHT['left'], seed=9), first=first)
                if first:  # an app of before the first restart: it goes on from the pause
                    game.engine = self.plain(game)
                game.play(until=lambda g: g.log and g.log[-1][0] == kind and not g.tap)
                self.assertEqual(3, game.status().input_state)
                scene, answered = game.picture(), game.now
                game.now += 5 * MS
                game.show(scene, answered - 1, game.now)
                self.assertEqual(3, game.status().input_state)
                game.now += 40 * MS
                game.show(scene, game.now - 30 * MS, game.now)
                self.assertEqual(0, game.status().input_state)

    def plain(self, game):
        engine = game.lib.ng2_controller_create_cycle(game.now)
        self.addCleanup(game.lib.ng2_controller_destroy, engine)
        return engine

    def test_a_player_moved_by_hand_is_never_somewhere_else_for_the_run(self):
        """Something else moves the player while a step is planned.  Once a picture shows it,
        no step is sent that counts from the old place."""
        seen = 0
        for steps in (1, 2, 3):
            for direction in VECTORS:
                for wait in (0, 30, 60):
                    game = self.game().play(until=lambda g: len(g.moves) == steps and g.command and g.command.kind == MOVE)
                    game.play(until=lambda g, since=game.now: g.now >= since + wait * MS or g.tap)
                    start, player = game.level.start, game.level.player
                    dx, dy = VECTORS[direction]
                    if game.tap or game.level.at(player[0] + dx, player[1] + dy) != 1:
                        continue
                    game.level.player, moved = (player[0] + dx, player[1] + dy), game.now
                    with self.subTest(steps=steps, direction=direction, wait=wait):
                        while not game.end and game.number == 0:
                            sent, known = len(game.taps), game.status().last_capture_start_ns >= moved
                            game.step()
                            if len(game.taps) > sent and known and game.taps[-1].kind == MOVE:
                                at, status = game.level.player, game.status()
                                self.assertEqual((at[0] - start[0], at[1] - start[1]), (status.x, status.y))
                        seen += 1
        self.assertGreater(seen, 12)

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

    def test_the_first_steps_are_tried_with_another_lead_whatever_a_misread_picture_shows(self):
        """The game takes the press at another moment than expected: the player stays, and the next
        lead is tried.  Cells that read differently in one picture do not end the run."""
        def misread(scene, game):
            if scene.state == 2 and game.serial % 5 == 4:
                for x, y in VECTORS.values():
                    scene.tiles[(y + 5) * 23 + x + 11] = 0 if game.serial % 2 else DIRT
        for lead in (25, 75, 225, 300, 375, 450):
            for see in (None, misread):
                with self.subTest(lead=lead, misread=bool(see)), mock.patch('tests.native_world.LEAD', lead * MS):
                    game = self.game(see=see).play(seconds=60)
                    self.assertTrue(game.qualified, game.end)

    def test_every_tap_is_told_from_begin_to_answer(self):
        game = self.game().play(seconds=60)
        self.assertTrue(game.qualified)
        told = {event.command.id: event for event in game.events() if event.begin_ns}
        self.assertEqual([tap.id for tap in game.taps], sorted(told))
        self.assertTrue(all(event.outcome == 2 and event.end_ns > event.begin_ns for event in told.values()))


if __name__ == '__main__':
    unittest.main()
