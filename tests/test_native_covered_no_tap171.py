"""TEST171: what the controller does with a covered pause button (procedural only).

A picture with a sheet over the pause button reads as no known screen
(tests/test_native_pause_covered171.py).  The controller is not changed for
it: these tests pin the existing rules the fix relies on, on the path of a
campaign that begins on a running floor.

- A pause reserved on a clear floor is refused at the moment of sending once
  a covered picture has arrived: it is withdrawn with `screen` and nothing is
  sent.  The run is then on its way to its end with `screen`: under the cover
  it ends after the transition time, and when the cover is gone nothing but
  a pause is issued any more (no step, no restart).  The loop begins the
  next run; the walk of this run is not taken up again.
- While nothing is reserved and the screen is unread, no input is issued;
  the run ends with `screen` after the transition time, with no input left
  on its way.  A cover that is gone again within that time changes nothing:
  the pause is issued from the next clear floor.

A reserved step that meets a screen that is not the floor ends the run in the
same way; that rule is older and is pinned by
tests/test_native_unsent_replan162.py
(test_a_picture_that_moved_or_is_not_the_floor_still_ends_the_run).
"""
import unittest

from tests import test_native_initial_restart_controller117 as initial

PAUSE, SCREEN, WITHDRAWN, TRANSITION = 2, 17, 3, 4_000_000_000


class NativeCoveredNoTap171Tests(unittest.TestCase):
    engine = initial.NativeInitialRestartController117Tests.engine
    enable = initial.NativeInitialRestartController117Tests.enable
    state = initial.NativeInitialRestartController117Tests.state
    setUpClass = classmethod(initial.NativeInitialRestartController117Tests.setUpClass.__func__)
    tearDownClass = classmethod(initial.NativeInitialRestartController117Tests.tearDownClass.__func__)
    setUp = initial.NativeInitialRestartController117Tests.setUp
    initial_enable = initial.NativeInitialRestartController117Tests.initial_enable
    observe = initial.NativeInitialRestartController117Tests.observe
    floor = initial.NativeInitialRestartController117Tests.floor
    hud = staticmethod(initial.NativeInitialRestartController117Tests.hud)

    def covered(self):
        """The reading of a covered picture: no known screen."""
        return self.h.scene(state=0)

    def sent(self):
        return [e.command.id for e in self.h.events() if e.begin_ns]

    def refused(self):
        """A pause reserved on a clear floor and refused under the cover."""
        self.assertEqual(1, self.observe(self.floor(candidate=False)))
        ready, pause = self.h.tick()
        self.assertEqual((1, PAUSE), (ready, pause.kind))
        self.h.now = max(self.h.now + 30_000_000, pause.not_before_ns)
        self.assertEqual(1, self.observe(self.covered()))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.h.engine, pause.id, self.h.now, 1, 0, 1))
        return pause

    def test_a_reserved_pause_is_not_sent_after_a_covered_picture(self):
        pause = self.refused()
        self.assertEqual([], self.sent())
        # The pause is withdrawn with `screen`, and the run is on its way to its end with that reason.
        event = self.h.events()[-1]
        self.assertEqual((pause.id, WITHDRAWN, SCREEN, 0), (event.command.id, event.outcome, event.reason, event.begin_ns))
        status = self.h.status()
        self.assertEqual((0, 0, SCREEN), (status.terminal, status.input_state, status.reason))
        self.assertEqual(0, self.h.tick()[0])

    def test_after_a_refusal_the_run_ends_with_screen_under_the_cover(self):
        self.refused()
        start = self.h.now
        while self.h.now - start < TRANSITION + 500_000_000 and not self.h.status().terminal:
            self.assertEqual(0, self.h.tick()[0])
            self.h.now += 100_000_000
            self.observe(self.covered())
        status = self.h.status()
        self.assertEqual((1, SCREEN, 0), (status.terminal, status.reason, status.input_state))
        self.assertEqual([], self.sent())

    def test_after_a_refusal_nothing_but_a_pause_is_issued_when_the_cover_is_gone(self):
        self.refused()
        start, issued = self.h.now, []
        while self.h.now - start < 2 * TRANSITION and not self.h.status().terminal:
            self.h.now += 100_000_000
            self.observe(self.floor(candidate=False))
            ready, command = self.h.tick()
            if ready:
                issued.append(command.kind)
                self.h.now = max(self.h.now, command.not_before_ns)
                if self.lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1):
                    self.h.now += 50_000_000
                    self.assertEqual(1, self.lib.ng2_controller_complete(self.h.engine, command.id, self.h.now, 1))
        status = self.h.status()
        self.assertEqual((1, SCREEN), (status.terminal, status.reason))
        self.assertEqual(set(), set(issued) - {PAUSE})       # no step and no restart: this run is over
        self.assertNotIn(status.input_state, (1, 2, 4))      # and nothing is left on its way

    def test_no_input_while_unread_and_the_run_ends_with_screen(self):
        self.assertEqual(1, self.observe(self.covered()))
        start = self.h.now
        while self.h.now - start < TRANSITION + 500_000_000 and not self.h.status().terminal:
            ready, command = self.h.tick()
            self.assertEqual(0, ready)
            self.h.now += 100_000_000
            self.observe(self.covered())
        status = self.h.status()
        self.assertEqual((1, SCREEN), (status.terminal, status.reason))
        self.assertGreaterEqual(self.h.now - start, TRANSITION)
        self.assertEqual([], self.sent())
        self.assertEqual(0, status.input_state)

    def test_a_cover_that_goes_away_in_time_changes_nothing(self):
        self.assertEqual(1, self.observe(self.covered()))
        for _ in range(20):                      # two seconds under the cover
            self.assertEqual(0, self.h.tick()[0])
            self.h.now += 100_000_000
            self.observe(self.covered())
        self.assertEqual(0, self.h.status().terminal)
        self.h.now += 100_000_000
        self.assertEqual(1, self.observe(self.floor(candidate=False)))
        ready, pause = self.h.tick()
        self.assertEqual((1, PAUSE), (ready, pause.kind))
        self.h.ack(pause)
        self.assertEqual([pause.id], self.sent())


if __name__ == '__main__':
    unittest.main()
