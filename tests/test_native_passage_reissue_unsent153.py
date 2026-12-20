"""TEST153: a reissued passage step that the app could not send is re-chosen.

TEST152 lap 1 (a11211e4, call 1448): on the way through a passage, a step was
retired before its window by a newer still frame and reissued (same ticket
time, chain 1). The app then missed the reissued step's 10 ms window, because
an observation ran across it, and reported complete(0) after the deadline. The
late recovery for passage steps (TEST076) refused only because the step had
been reissued (continuous_chain_count), so the run stopped with CAPTURE.

The general rule (FR-063-UNSENT, FR-150-UNSENT-STILL-VIEW): a certainly-unsent
step is retired and re-chosen on a new beat when the still view holds. The
reissue count does not change whether the step was sent. Its own budgets
(chain <= 2, run <= 8) keep limiting reissues; the recovery keeps the 12 second
sync budget and the original episode.

Past its deadline an unbegun passage step is the late recovery's to decide on
every entry (complete, tick, observe, begin), whichever reissue made it (SAME:
an identical still frame before the window, the device path; FRESH: the
TEST115 refinable source) and also while its reissue is still pending (the
review of TEST153, P1-1 and P2-2). The source proof of a refreshed step is a
send-time proof: it cannot hold after the deadline, when nothing is sent.

The maps, frames and clocks are procedural public-C fixtures (the TEST115
presend refresh), not the phone frames.
"""
from copy import deepcopy
import os
from pathlib import Path
import unittest

from tests import test_native_controller as native
from tests import test_native_passage115 as source115


PRODUCT = Path(os.environ.get('NECRO153_CORE', native.CORE))
UNKNOWN_INPUT = 11  # NG2_REASON_UNKNOWN_INPUT


HELPERS = ('setUp', 'scene', 'tick', 'status', 'events', 'ack', 'motion_wait',
           'preparation_epoch', 'fresh_engine', 'fit', 'publish_procedural_candidate',
           'next_move', 'credit', 'armed', 'next_operation', 'frame', 'observe',
           'direct_motion', 'pending_refresh')


class Reissued(source115.Passage115Base):
    """The TEST115 presend-refresh fixture (helpers only, not its tests) on
    the core named by CORE (product by default)."""

    CORE = PRODUCT
    locals().update({name: source115.NativePassageSource115Tests.__dict__.get(
        name, getattr(source115.NativePassageSource115Tests, name)) for name in HELPERS})

    @classmethod
    def setUpClass(cls):
        old_native, old_source = native.CORE, source115.CORE
        try:
            native.CORE = source115.CORE = cls.CORE
            source115.Passage115Base.setUpClass.__func__(cls)
        finally:
            native.CORE, source115.CORE = old_native, old_source

    def reissued(self):
        """A passage step retired by a still frame and reissued on its ticket."""
        _, changed, old = self.pending_refresh()
        self.now += 2
        self.assertEqual(1, self.observe(changed))
        retired = self.events()[-1]
        self.assertEqual((old.id, 3, 0), (retired.command.id, retired.outcome, retired.begin_ns))
        ready, new = self.tick()
        self.assertEqual((1, 4), (ready, new.kind))
        self.assertGreater(new.id, old.id)
        self.assertEqual((old.target_ns, old.not_before_ns, old.deadline_ns, old.direction),
            (new.target_ns, new.not_before_ns, new.deadline_ns, new.direction),
            'the reissue keeps the physical ticket')
        self.assertEqual((1, 1, 1, new.id),
            (self.status().inputs, self.status().moves, self.status().input_state,
             self.status().current_command_id))
        return changed, old, new

    def same_reissued(self):
        """A passage step reissued as SAME by an identical still frame before
        its window (TEST119 preinput_same_source, the a11211e4 path). On the
        device that frame came 8 ms before the window; since TEST159
        (FR-158-LATE-SAME-REISSUE) a same frame within one publication
        (17 ms) of the window keeps the planned ticket instead
        (test_native_late_reissue159), so here it comes 20 ms ahead: the
        reissue still happens and the app can still miss its window."""
        terrain, old = self.armed('passage')
        self.now = max(self.now + 2, old.not_before_ns - 20_000_000)
        self.assertEqual(1, self.observe(deepcopy(terrain)))
        ready, new = self.tick()
        self.assertEqual((1, 4), (ready, new.kind))
        self.assertGreater(new.id, old.id)
        self.assertEqual((old.target_ns, old.not_before_ns, old.deadline_ns, old.direction),
            (new.target_ns, new.not_before_ns, new.deadline_ns, new.direction))
        self.assertEqual((1, new.id), (self.status().input_state, self.status().current_command_id))
        return terrain, old, new

    def late_entry(self, entry, new, terrain):
        """Reach the expired, unbegun step through one controller entry."""
        self.now = new.deadline_ns + 1
        if entry == 'complete':
            self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, new.id, self.now, 0))
        elif entry == 'tick':
            ready, candidate = self.tick()
            self.assertEqual((0, 0), (ready, candidate.kind))
        elif entry == 'observe':
            self.assertEqual(1, self.observe(terrain))
        else:
            self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, new.id, self.now, 1, 0, 1),
                'an expired step is never begun')

    def assert_recovered(self, new, inputs):
        state = self.status()
        self.assertEqual((0, 0, 4, 0, 0),
            (state.reason, state.terminal, state.phase, state.input_state, state.current_command_id),
            'a certainly-unsent reissued passage step must be re-chosen, not stop CAPTURE/LATE')
        self.assertEqual(inputs, (state.inputs, state.moves), 'an unsent step is not an input')
        row = next(e for e in self.events() if e.command.id == new.id)
        self.assertEqual((3, 9, 0, 0), (row.outcome, row.reason, row.begin_ns, row.motion),
            'the missed step is retired as LATE, never begun')
        self.assertEqual(bytes(new), bytes(row.command), 'retirement keeps the issued ticket fields')

    def next_step(self, terrain):
        for _ in range(100):
            self.now += 20_000_000
            self.assertEqual(1, self.observe(terrain))
            ready, command = self.tick()
            self.assertEqual(0, self.status().reason)
            if ready:
                return command
        self.fail('the recovery needs a new future step or a stated stop')


class NativePassageReissueUnsent153Tests(Reissued):
    def test_TEST153_late_complete_of_a_reissued_passage_step_is_re_chosen(self):
        for entry in ('complete', 'tick', 'observe', 'begin'):
            with self.subTest(reissue='FRESH', entry=entry):
                self.fresh_engine()
                changed, old, new = self.reissued()
                self.late_entry(entry, new, changed)
                self.assert_recovered(new, (1, 1))
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, new.id, self.now, 1, 0, 1),
                    'the retired step can never begin')
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, old.id, self.now, 1, 0, 1))
                step = self.next_step(changed)
                self.assertEqual(4, step.kind)
                self.assertGreater(step.id, new.id)
                self.assertGreater(step.not_before_ns, new.deadline_ns, 'the new step is on a new beat')
                self.assertEqual(new.direction, step.direction, 'the still view keeps the same choice')

    def test_TEST153_late_same_reissue_is_re_chosen_on_every_entry(self):
        """The device path (a11211e4): an identical still frame reissued the
        step as SAME, and the app then missed its window."""
        for entry in ('complete', 'tick', 'observe', 'begin'):
            with self.subTest(reissue='SAME', entry=entry):
                self.fresh_engine()
                terrain, old, new = self.same_reissued()
                self.late_entry(entry, new, deepcopy(terrain))
                self.assert_recovered(new, (1, 1))
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, new.id, self.now, 1, 0, 1))
                step = self.next_step(deepcopy(terrain))
                self.assertGreater(step.not_before_ns, new.deadline_ns, 'the new step is on a new beat')
                self.assertEqual(new.direction, step.direction)

    def test_TEST153_a_pending_passage_reissue_past_its_deadline_is_re_chosen(self):
        """A retired passage step waiting for its reissue (state 0, pending
        FRESH) whose deadline passes before the tick is re-chosen, as outside
        passages (FR-065-PENDING), instead of stopping LATE."""
        self.fresh_engine()
        _, changed, old = self.pending_refresh()
        self.now += 2
        self.assertEqual(1, self.observe(changed))
        state = self.status()
        self.assertEqual((0, 0, 0), (state.input_state, state.current_command_id, state.reason))
        retired = self.events()[-1]
        self.assertEqual((old.id, 3, 0), (retired.command.id, retired.outcome, retired.begin_ns))
        self.now = old.deadline_ns + 1
        ready, candidate = self.tick()
        self.assertEqual((0, 0), (ready, candidate.kind))
        state = self.status()
        self.assertEqual((0, 0, 4, 0, 0),
            (state.reason, state.terminal, state.phase, state.input_state, state.current_command_id),
            'a pending passage reissue past its deadline must be re-chosen, not stop LATE')
        self.assertEqual(retired.reason, next(e for e in self.events() if e.command.id == old.id).reason,
            'the pending step keeps its retirement; nothing new is retired')
        step = self.next_step(changed)
        self.assertGreater(step.id, old.id)
        self.assertGreater(step.not_before_ns, old.deadline_ns, 'the new step is on a new beat')

    def test_TEST153_a_reissued_step_that_began_or_ended_unknown_is_not_re_chosen(self):
        """Only a certainly-unsent step is re-chosen (UNKNOWN is never resent)."""
        self.fresh_engine()
        _, _, new = self.reissued()
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, new.id, new.not_before_ns, 1, 0, 1))
        self.now = new.deadline_ns + 1
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, new.id, self.now, -1))
        state = self.status()
        self.assertEqual((1, 4, UNKNOWN_INPUT), (state.terminal, state.input_state, state.reason))

    def test_TEST153_a_moved_view_still_stops_after_a_reissue(self):
        """The still view is still required: a moved frame keeps the old stop."""
        self.fresh_engine()
        changed, _, new = self.reissued()
        moved = native.translated(changed, new.direction)
        self.now = new.deadline_ns + 1
        self.assertEqual(1, self.observe(moved))
        self.assertNotEqual(0, self.status().reason, 'a moved view is not a still unsent step')
        self.assertEqual(0, self.status().input_state)


if __name__ == '__main__':
    unittest.main()
