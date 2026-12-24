"""TEST164 (TEST163 lap 7, 4b912638): the doorway step is released while the judgement waits.

FR-154-DOORWAY-STEP (the user, 2026-12-15 and 2026-12-17): after a door was
opened, the step into the doorway follows the door and the ground, not the
reading of the goods; the goods are judged again from inside.  The rule was
used once the step had been released.  On the device the door opened, the
goods row was cut by the top edge of the screen, and while the first
judgement waited for its next look (OBSERVE_MORE) the reading of the cut
SHOP signs changed from frame to frame.  The step was never released and the
run stopped with ``screen``.  Where the judgement wait would end the run,
it now uses the same rule: a still view with the same decision releases the
step.  A change that is judged again or waited for, a moved picture, another
decision, a full row and a view without a just-opened door are handled as
before.

The opening is TEST097's procedural UP entrance on the product controller:
the goods are bound on the still frame after the opening's own frame
(TEST155).  These are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_doorway_step154 as doorway
from tests import test_native_partial_entry097 as entry
from tests.native_layers import without_doorway_first

OBSERVE_MORE, SEARCH, HELD = 3, 0, 7
SCREEN = 17
ROW = {(x, y) for x in (-1, 0, 1) for y in (-4, -5)}  # above the doorway, at the top edge


# TEST166: the step now goes before that wait (tests/test_native_doorway_first166.py).
@without_doorway_first('test_a_change_that_can_be_waited_for_is_waited_for_first')
class NativeDoorwayWait164Tests(unittest.TestCase):
    D = doorway.NativeDoorwayStep154Tests
    new_wall = staticmethod(D.new_wall)
    moved_picture, other_decision, kept = D.moved_picture, D.other_decision, D.kept

    observe = entry.NativePartialEntry097Tests.observe

    @classmethod
    def setUpClass(cls):
        cycle.NativeCycle094Tests.setUpClass()  # the product controller, without a layer

    @classmethod
    def tearDownClass(cls):
        cycle.NativeCycle094Tests.tearDownClass()

    def setUp(self):
        self.q = cycle.NativeCycle094Tests(methodName='runTest')
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)
        self.h = self.q.h

    def waiting(self, opened=True, extra=(), judged=None, without=()):
        """One step up, the door opened, a partial row bound on the next still frame and judged once."""
        h = self.h
        tiles = {(0, 0): 'floor', (0, -1): 'floor', (0, -2): 'door' if opened else 'floor',
                 (-1, -2): 'gold', (1, -2): 'gold', (0, -3): 'floor', (-1, -3): 'floor', (1, -3): 'floor'}
        terrain = native.textured(tiles)
        h.fit(terrain)
        last = h.next_move(terrain)
        self.assertEqual(3, last.direction)
        h.ack(last)
        terrain = native.translated(terrain, 3)
        if opened:
            h.observed_result(last, terrain)
            last = h.next_move(terrain)
            h.ack(last)
            terrain = deepcopy(terrain)
            terrain.tiles[(0, -1)] = 'floor'
        terrain.tiles.update({(1, -2): 'dirt', (8, 3): 'stone', (-2, 4): 'stone'})
        terrain.tiles.update(dict(extra))
        for cell in without:
            terrain.tiles.pop(cell, None)
        terrain.protected.update(ROW)
        terrain.goods = 'partial'
        h.observed_result(last, terrain)
        self.assertEqual((1, int(opened), 0), (h.status().moves, h.status().door_changes, self.q.cycle().capture_id),
                         'the step\'s own frame binds no goods')
        self.observe(terrain)
        self.assertNotEqual(0, self.q.cycle().capture_id)

        (judged or self.judged_safe)()
        self.assertEqual((OBSERVE_MORE, 0), (self.q.cycle().state, h.status().input_state))
        return terrain, self.q.cycle()

    def judged_safe(self):
        def safe(value):
            value.partial_safe_no_positive = value.partial_count = 1
            value.partial[0].icon_score = value.partial[0].icon_upper_bound = .1
            value.partial[0].icon_score_exact = 1
        self.q.assess(0, 1, safe)

    @staticmethod
    def cut_signs(terrain, turn=0):
        """The reading of the row cut by the top edge changes: other cells are protected."""
        later = deepcopy(terrain)
        later.protected = (set(later.protected) - ROW) | {(x + (-1, 1, 2)[turn % 3], y) for x, y in ROW}
        return later

    def released(self, later, original):
        self.assertEqual((SEARCH, 0, 0, original.job_id),
                         (self.q.cycle().state, self.h.status().reason, self.h.status().terminal,
                          self.q.cycle().job_id), 'the wait ends without another judgement or a stop')
        command = self.h.next_move(later)
        self.assertEqual(3, command.direction)
        self.kept(command, original)

    def test_a_flickering_row_releases_the_step(self):
        for turn in range(3):
            with self.subTest(turn=turn):
                self.setUp()
                terrain, original = self.waiting()
                later = self.cut_signs(terrain, turn)
                self.observe(later)
                self.released(later, original)

    def goods_change(self, terrain, change):
        later = deepcopy(terrain)
        if change == 'an item appears beside the step': later.tiles[(1, -2)] = 'item'
        elif change == 'an item appears in the row': later.tiles[(1, -4)] = 'item'
        elif change == 'an item appears far away': later.tiles[(8, 3)] = 'item'
        elif change == 'an item is no longer read': later.tiles[(1, -4)] = 'floor'
        elif change == 'the top row is no longer read': later.protected -= {(x, -5) for x in (-1, 0, 1)}
        else: later.protected.add((5, 0))
        return later
    GOODS_CHANGES = ('an item appears beside the step', 'an item appears in the row', 'an item appears far away',
                     'an item is no longer read', 'the top row is no longer read', 'a far cell reads as goods')

    def test_goods_that_read_differently_release_the_step_only_after_an_opening(self):
        """The step follows the door and the ground; without the door the run ends as before."""
        for change in self.GOODS_CHANGES:
            extra = {(1, -4): 'item'} if change == 'an item is no longer read' else {}
            for opened in (True, False):
                with self.subTest(change=change, opened=opened):
                    self.setUp()
                    terrain, original = self.waiting(opened, extra)
                    later = self.goods_change(terrain, change)
                    self.observe(later)
                    if opened:
                        self.released(later, original)
                    else:
                        self.assertEqual((HELD, SCREEN), (self.q.cycle().state, self.h.status().reason))

    def test_a_row_cut_by_the_edge_ends_the_run_without_an_opening(self):
        terrain, _ = self.waiting(opened=False)
        self.observe(self.cut_signs(terrain))
        self.assertEqual((HELD, SCREEN), (self.q.cycle().state, self.h.status().reason))

    def test_a_step_that_only_frames_the_goods_keeps_its_own_view(self):
        """No goods were read at all: the one framing step (TEST101) needs the view it was admitted on.

        A change far from the step is judged again (TEST144); one beside the
        row's own cells ends the run as before."""
        top = {(x, -5): 'item' for x in (-1, 0, 1)}
        terrain, _ = self.waiting(extra=top, judged=lambda: self.q.assess(0, 1, lambda value: None))
        later = self.goods_change(terrain, 'an item appears in the row')
        self.observe(later)
        self.assertEqual((HELD, SCREEN), (self.q.cycle().state, self.h.status().reason))

    def test_a_change_that_can_be_waited_for_is_waited_for_first(self):
        """TEST162: a still view that keeps the goods waits for an agreeing frame, then the step goes on."""
        for reading in ('unknown', 'stone'):
            with self.subTest(beside_the_step=reading):
                self.setUp()
                terrain, original = self.waiting()
                later = deepcopy(terrain)
                later.tiles[(1, -2)] = reading
                self.observe(later)
                self.assertEqual((OBSERVE_MORE, original.job_id, original.continuation_deadline_ns, 0),
                    (self.q.cycle().state, self.q.cycle().job_id, self.q.cycle().continuation_deadline_ns,
                     self.h.status().terminal))
                self.observe(terrain)
                self.released(terrain, original)

    def test_a_far_wall_that_reads_differently_is_judged_again_as_before(self):
        """The rule replaces a stop only: a view that can be judged afresh still is."""
        terrain, original = self.waiting()
        later = self.new_wall(terrain)
        self.observe(later)
        state = self.q.cycle()
        self.assertEqual((original.job_id + 1, 1), (state.job_id, state.pending))
        self.assertLessEqual(state.continuation_deadline_ns, original.continuation_deadline_ns)
        self.assertEqual(0, self.h.status().terminal)

    def test_a_second_far_change_after_the_new_judgement_releases_the_step(self):
        """The one new judgement of a stand is spent: the run stopped here, now it steps in."""
        terrain, _ = self.waiting()
        later = self.new_wall(terrain)
        self.observe(later)
        fresh = self.q.cycle()
        self.judged_safe()
        self.assertEqual(OBSERVE_MORE, self.q.cycle().state)
        self.observe(self.cut_signs(later))
        self.released(self.cut_signs(later), fresh)

    def test_an_unchanged_view_releases_the_step_as_before(self):
        terrain, original = self.waiting()
        self.observe(terrain)
        self.released(terrain, original)

    def test_a_moved_picture_or_another_decision_does_not_release_it(self):
        for view in ('moved_picture', 'other_decision'):
            with self.subTest(view=view):
                self.setUp()
                terrain, original = self.waiting()
                self.observe(getattr(self, view)(self.cut_signs(terrain)))
                self.assertFalse(self.q.cycle().state == SEARCH and self.q.cycle().job_id == original.job_id
                                 and not self.h.status().reason)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4)

    def test_a_full_row_is_judged_at_once(self):
        terrain, original = self.waiting()
        full = self.cut_signs(terrain)
        full.goods = 'visible'
        self.observe(full)
        self.assertNotEqual(original.job_id, self.q.cycle().job_id)
        self.assertNotEqual(SEARCH, self.q.cycle().state)

    def test_without_an_opening_the_changed_view_is_judged_again(self):
        terrain, original = self.waiting(opened=False)
        self.observe(self.new_wall(terrain))
        self.assertEqual(original.job_id + 1, self.q.cycle().job_id)


if __name__ == '__main__':
    unittest.main()
