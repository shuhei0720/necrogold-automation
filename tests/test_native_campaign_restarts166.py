"""TEST166 (TEST165 918e09f1): a run of the campaign does not end at its 12th restart.

Twelve levels without a gold wall or passage in a row are ordinary luck.  The
run ended there with ``limit``, the campaign ended with it, and the game stood
paused while the run was saved.  In the campaign profile the budget is 48
restarts (about 64 s of the 180 s session); every other profile keeps 12.
The things a run of 48 restarts must keep hold with it: every command in the
event list, the records of its cracked walls, and the proven hand-over at the
budget's own end.

Procedural frames and a scripted clock on the product core.
"""
import ctypes as C
import unittest

from tests import test_native_continuous116 as continuous
from tests import test_native_controller as native
from tests import test_native_crack163 as crack
from tests import test_native_crack_restart164 as restart164
from tests import test_native_handoff099 as handoff
from tests.test_native_passage072 import passage_room

PAUSE, RESTART, MOVE = 2, 3, 4
LIMIT = 14
CAMPAIGN, RUN = 48, 12


class NativeCampaignRestarts166Tests(unittest.TestCase):
    H = continuous.NativeContinuous116Tests
    setUpClass = classmethod(H.setUpClass.__wrapped__)
    tearDownClass = classmethod(H.tearDownClass.__func__)
    setUp, enable, base_engine = H.setUp, H.enable, H.engine
    cleanup, proof = handoff.NativeHandoff099Tests.cleanup, handoff.NativeHandoff099Tests.proof

    def engine(self, enabled=True, successor=True, deadline=None):
        return self.base_engine(enabled, successor, deadline)

    def events(self):
        out = (native.Event * 256)()
        return list(out[:self.lib.ng2_controller_events(self.h.engine, out, len(out))])

    def floor(self, terrain=None, fingerprint=0):
        scene = self.h.scene(2, 2 if terrain else 1, terrain or passage_room(mouth=None))
        for k in (0, 1, 2, 8, 9, 10):
            scene.fingerprint[k] = fingerprint
        return scene

    def restarts(self, count, last=None):
        """Leave ``count`` levels without a candidate; the last level is ``last``."""
        h = self.h
        done = h.status().restarts
        if not done:
            h.now += 2
            self.assertEqual(1, h.observe(self.floor()))
        for number in range(done + 1, done + count + 1):
            ready, pause = h.tick()
            self.assertEqual((1, PAUSE), (ready, pause.kind), number)
            h.ack(pause)
            h.now += 200_000_000
            h.observe(h.scene())
            ready, restart = h.tick()
            self.assertEqual((1, RESTART), (ready, restart.kind), number)
            h.ack(restart)
            for _ in range(2):  # the changed floor, and one frame past the settling of the screen
                h.now += 200_000_002
                h.observe(self.floor(last if number == done + count else None, 12 * (number % 2)))
            self.assertEqual((number, 0, 0), (h.status().restarts, h.status().terminal, h.status().reason))

    def test_TEST166_the_campaign_goes_on_after_the_twelfth_restart(self):
        self.restarts(RUN + 1)
        self.assertEqual((1, PAUSE), (self.h.tick()[0], self.events()[-1].command.kind))

    def test_TEST166_the_campaign_ends_at_its_own_budget_with_the_proven_hand_over(self):
        self.restarts(CAMPAIGN)
        self.assertEqual(0, self.h.tick()[0])
        self.assertEqual((LIMIT, CAMPAIGN), (self.h.status().reason, self.h.status().restarts))
        self.assertEqual((2, 0), (self.proof().kind, self.proof().allowed))
        self.cleanup()
        self.assertEqual((2, 1, LIMIT), (self.proof().kind, self.proof().allowed, self.proof().reason))
        events = self.events()
        self.assertEqual([PAUSE, RESTART] * CAMPAIGN + [PAUSE], [event.command.kind for event in events])
        self.assertEqual(list(range(1, 2 * CAMPAIGN + 2)), [event.command.id for event in events])
        self.assertLess(self.h.status().ended_ns - self.h.status().started_ns, 180 * native.SECOND)

    def test_TEST166_a_candidate_after_many_restarts_is_walked_with_the_whole_input_budget(self):
        gold = native.textured()
        self.restarts(CAMPAIGN - 1, last=gold)
        self.assertEqual((0, 0), (self.h.status().inputs, self.h.status().moves))
        self.h.fit(gold)
        self.assertEqual(MOVE, self.h.next_move(gold).kind)

    def test_TEST166_a_run_outside_a_campaign_keeps_twelve(self):
        self.engine(enabled=False)
        self.restarts(RUN)
        self.assertEqual(0, self.h.tick()[0])
        self.assertEqual((LIMIT, RUN), (self.h.status().reason, self.h.status().restarts))

    def test_TEST166_a_cracked_wall_after_the_twelfth_restart_is_left_and_recorded(self):
        report = self.lib.ng2_controller_crack_at
        report.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64] + [C.c_int32] * 4 + [C.c_uint64]
        closed = passage_room(mouth=None)
        cell = next(cell for cell, kind in sorted(closed.tiles.items()) if kind == 'dirt')
        self.restarts(RUN)
        for number in range(RUN, RUN + 14):
            self.assertEqual(1, report(self.h.engine, self.h.number, self.h.prefix, crack.DIRT, *cell, 900, self.h.now))
            self.restarts(1)
        self.assertEqual(14, len(restart164.crack_records(self.lib, self.h.engine)))
        self.assertEqual((RUN + 14, 0), (self.h.status().restarts, self.h.status().terminal))


if __name__ == '__main__':
    unittest.main()
