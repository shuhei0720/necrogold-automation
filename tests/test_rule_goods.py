"""What follows the judgement of the three goods.

Requirements: the ring, or anything that may be it, is held on the pause screen
and nothing moves or restarts again; only a proven absence that is on disk
restarts; goods that cannot be judged are never an absence; no item is bought.
"""
import ctypes as C
import unittest
from unittest import mock

from tests import native_core as core
from tests import native_levels as levels
from tests.native_world import (CANDIDATE, LEFT, MOVE, NEGATIVE, PAUSE, RESTART, SECOND, TARGET, UNKNOWN, UP, WHOLE, Game,
                                Level, judged, readable)


class GoodsTests(unittest.TestCase):
    def game(self, name='left', ring=False, **wishes):
        return Game(self, Level(levels.SIGHT[name], ring=ring), Level(levels.SIGHT['left'], seed=9), first=False, **wishes)

    def test_the_ring_is_held_on_the_pause_screen(self):
        for name in levels.SIGHT:
            with self.subTest(name):
                game = self.game(name, ring=True).play(seconds=60)
                self.assertEqual('goods', game.end)
                self.assertEqual(TARGET, game.judgements[-1])
                self.assertEqual((TARGET, 1), (game.cycle().outcome, game.cycle().candidate_latched))
                self.assertEqual((0, True), (game.restarts, game.paused))
                self.assertEqual(PAUSE, game.log[-1][0])
                for _ in range(1000):
                    game.step()
                self.assertEqual((0, True, PAUSE), (game.restarts, game.paused, game.log[-1][0]))

    def test_a_candidate_is_held_whatever_a_later_picture_would_say(self):
        answers = iter([CANDIDATE] + [NEGATIVE] * 9)
        game = self.game(judge=lambda scene, g: next(answers)).play(seconds=60)
        self.assertEqual('goods', game.end)
        self.assertEqual([CANDIDATE], game.judgements)
        self.assertEqual(1, game.cycle().candidate_latched)
        self.assertEqual((0, True), (game.restarts, game.paused))

    def test_goods_that_cannot_be_judged_are_held_and_never_absent(self):
        """They are judged from every place on the way to them and twice more from the last one."""
        places = []

        def judge(scene, game):
            places.append(len(game.moves))
            return UNKNOWN
        game = self.game(judge=judge).play(seconds=60)
        self.assertEqual('goods', game.end)
        self.assertEqual({UNKNOWN}, set(game.judgements))
        self.assertGreater(len(set(places)), 1)  # a step toward the goods was taken
        self.assertEqual(2, len(places) - len(set(places)))
        self.assertEqual((0, True), (game.restarts, game.paused))

    def test_goods_on_the_floor_the_series_starts_on_are_judged_before_its_restart(self):
        """The game may stand before a shop when the user presses the start."""
        def alike(result):  # nothing decided, but one of the goods looks like the ring
            result.row_count, result.rows[0].word_slot = 1, -1
            for number, slot in enumerate(result.rows[0].slots):
                slot.slot = number
            result.rows[0].slots[0].icon_score = result.rows[0].slots[0].icon_upper_bound = .85
        for name, outcome, hint, held in (('the ring', TARGET, None, True), ('perhaps the ring', CANDIDATE, None, True),
                                          ('like the ring', UNKNOWN, alike, True), ('nothing like it', UNKNOWN, None, False)):
            shop = Level(levels.SIGHT['left'])
            for direction in (UP, LEFT, LEFT, LEFT):  # its door was opened by hand
                shop.press(direction)
            self.assertEqual(WHOLE, shop.scene(SECOND).goods)
            game = Game(self, shop, Level(levels.SIGHT['left'], seed=9), first=True, judge=lambda scene, g: outcome)
            game.paused = False

            def told(scene, started, answer, hint=hint, plain=judged):
                value = plain(scene, started, answer)
                if hint:
                    hint(value)
                return value
            with self.subTest(name), mock.patch('tests.native_world.judged', told):
                game.play(until=lambda g: g.number or g.end, seconds=30)
                self.assertGreater(len(game.judgements), 0)
                self.assertEqual((0, 1) if held else (1, 0), (game.restarts, game.cycle().candidate_latched))

    def test_an_absence_counts_as_on_disk_only_from_the_pause_screen(self):
        game = self.game()
        save, game.lib = game.lib.ng2_controller_cycle_durable, _Deaf(game.lib, 'ng2_controller_cycle_durable')
        game.play(until=lambda g: g.cycle().pause_capture_id)
        game.paused = False  # somebody goes on with the game
        game.play(until=lambda g, since=game.serial: g.serial > since + 2)
        now = game.cycle()
        self.assertEqual(0, save(game.engine, now.job_id, now.capture_id, now.prefix, game.now))
        self.assertEqual(0, game.restarts)

    def test_an_absence_restarts_once_and_only_from_the_pause_screen(self):
        game = self.game().play(seconds=60)
        self.assertTrue(game.qualified)
        kinds = [kind for kind, _, _ in game.log if kind != MOVE]
        self.assertEqual([PAUSE, RESTART], kinds)

    def test_an_absence_that_is_not_on_disk_restarts_nothing(self):
        game = self.game()
        game.lib = _Deaf(game.lib, 'ng2_controller_cycle_durable')
        game.play(seconds=30)
        self.assertEqual([NEGATIVE], game.judgements)
        self.assertEqual((0, True), (game.restarts, game.paused))

    def test_a_restart_that_is_not_announced_on_disk_is_not_sent(self):
        game = self.game()
        game.lib = _Deaf(game.lib, 'ng2_controller_cycle_intent_commit')
        game.play(seconds=30)
        self.assertEqual((0, True), (game.restarts, game.paused))

    def test_a_storage_fault_restarts_nothing(self):
        game = self.game().play(until=lambda g: g.judgements)
        self.assertEqual(1, game.lib.ng2_controller_cycle_storage_failed(game.engine, game.cycle().job_id, game.now))
        game.play(seconds=20)
        self.assertEqual(0, game.restarts)
        self.assertFalse(game.qualified)

    def test_no_forged_proof_is_an_absence(self):
        """The Controller checks the proof against the picture itself."""
        def change(proof):
            game = self.game().play(until=lambda g: g.worker)
            job, _, started, _ = game.worker
            scene = game.pictures[job.capture_id]
            self.assertTrue(readable(scene))
            value = judged(scene, started, NEGATIVE)
            proof(value, scene)
            game.now += 50 * 1_000_000
            game.lib.ng2_controller_cycle_assess(game.engine, job.job_id, job.capture_id, job.prefix, game.now, C.byref(value))
            game.worker = None
            return game

        self.assertEqual(NEGATIVE, change(lambda value, scene: None).cycle().outcome)
        forged = {
            'no row judged': lambda v, s: setattr(v, 'row_count', 0),
            'a part of the row': lambda v, s: setattr(v, 'coverage', 1),
            'one good not judged': lambda v, s: setattr(v.rows[0].slots[1], 'outcome', UNKNOWN),
            'one good like the ring': lambda v, s: setattr(v.rows[0].slots[2], 'outcome', CANDIDATE),
            'finished before it began': lambda v, s: setattr(v, 'finished_ns', v.started_ns - 1),
            'another build': lambda v, s: setattr(v, 'abi', 2),
            'another size': lambda v, s: setattr(v, 'size', 8),
        }
        for name, proof in forged.items():
            with self.subTest(name):
                game = change(proof)
                self.assertNotEqual(NEGATIVE, game.cycle().outcome)
                game.judge = lambda scene, g: UNKNOWN
                game.play(seconds=30)
                self.assertEqual(0, game.restarts)

    def test_an_absence_needs_all_three_goods_in_the_picture(self):
        """Fewer or more priced items, or goods seen in part: the same proof is refused."""
        def see(kind):
            def change(scene, game):
                items = [i for i, tile in enumerate(scene.tiles) if tile == 6]
                if scene.goods != WHOLE or not items:
                    return
                if kind == 'two':
                    scene.tiles[items[0]] = 1
                elif kind == 'four':
                    scene.tiles[items[0] - 1] = 6
                else:
                    scene.goods = 1
            return change
        for kind in ('two', 'four', 'part'):
            with self.subTest(kind):
                game = self.game(see=see(kind), judge=lambda scene, g: NEGATIVE)
                try:
                    game.play(seconds=30)
                except (IndexError, ValueError):
                    self.fail('the proof could not be written')
                self.assertEqual(0, game.restarts)
                self.assertFalse(game.qualified)

    def test_an_answer_for_another_picture_or_after_its_time_is_nothing(self):
        for name in ('job', 'picture', 'prefix', 'late'):
            with self.subTest(name):
                game = self.game().play(until=lambda g: g.worker)
                job, _, started, _ = game.worker
                game.worker = None
                value = judged(game.pictures[job.capture_id], started, NEGATIVE)
                now = game.now + (50 * 1_000_000 if name != 'late' else 60 * SECOND)
                game.lib.ng2_controller_cycle_assess(game.engine, job.job_id + (name == 'job'), job.capture_id + (name == 'picture'),
                                                     job.prefix + (name == 'prefix'), now, C.byref(value))
                self.assertNotEqual(NEGATIVE, game.cycle().outcome)


class _Deaf:
    """The product library, one of its functions never reached."""
    def __init__(self, lib, name):
        self._lib, self._name = lib, name

    def __getattr__(self, name):
        return (lambda *values: 0) if name == self._name else getattr(self._lib, name)


if __name__ == '__main__':
    unittest.main()
