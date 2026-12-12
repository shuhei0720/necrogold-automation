"""TEST143 clipped top row: a return to an already classified view is no change.

Received run 9866e2dc (captures 195/197/199) stopped with SCREEN after the
shop door opened. The real merchandise row (y=-4) and every other cell stayed
the same; only the clipped top row (y=-5) above it flickered between two
shifted copies. 195 was classified by job 1, 197 by job 2 (the one-use
rebind), and 199 showed 195's top row again. These procedural public
C/worker callbacks reproduce that order. No phone pixels are embedded; this
is not phone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_partial_refresh104 as refresh


ROW = range(-1, 4)


class NativeTopReturn143Tests(unittest.TestCase):
    setUpClass = classmethod(refresh.NativePartialRefresh104Tests.setUpClass.__func__)
    tearDownClass = classmethod(refresh.NativePartialRefresh104Tests.tearDownClass.__func__)
    setUp = refresh.NativePartialRefresh104Tests.setUp
    fresh = refresh.NativePartialRefresh104Tests.fresh
    choice = refresh.NativePartialRefresh104Tests.choice
    motion = refresh.NativePartialRefresh104Tests.motion
    counts = refresh.NativePartialRefresh104Tests.counts
    no_move = refresh.NativePartialRefresh104Tests.no_move
    safe = staticmethod(refresh.NativePartialRefresh104Tests.safe)
    cross = staticmethod(refresh.NativePartialRefresh104Tests.cross)
    assert_fresh = refresh.NativePartialRefresh104Tests.assert_fresh

    def cells(self, top, others):
        """Row -4 ITEM x=-1..3, row -5 ITEM at ``top``, other top kinds."""
        items = {(x, -4) for x in ROW} | {(x, -5) for x in top}
        cells = {point: 'item' for point in items}
        cells.update({(x, -5): kind for x, kind in others.items()})
        cells[(5, 3)] = 'dirt'
        mask = set().union(*(self.cross(point) for point in items))
        return cells, {(x, y) for x, y in mask if -5 <= y <= 4}

    def view(self, before, top, others):
        latest = deepcopy(before)
        cells, mask = self.cells(top, others)
        for x in ROW:
            latest.tiles.pop((x, -5), None)
        latest.tiles.update(cells)
        latest.protected = set(p for p in before.protected if p[1] != -5 and (p[1] != -4 or p[0] in ROW))
        latest.protected |= mask
        latest.gold = {p for p, kind in latest.tiles.items() if kind == 'gold'}
        return latest

    # 195: the right copy; 197: the left copy; 199: the right copy again.
    RIGHT = ({1, 2, 3}, {-1: 'floor', 0: 'dirt'})
    LEFT = ({0, 1, 2}, {-1: 'floor', 3: 'floor'})

    def classified_pair(self):
        cells, mask = self.cells(*self.RIGHT)
        first, _ = self.p.pending(direction=3, extra=cells, protected=mask)
        self.assertEqual((3, 5, 0, -1, 1), self.choice(first))
        self.assertEqual((3, 0, 0), (self.q.cycle().state, self.q.cycle().pending, self.q.cycle().status))
        self.p.observe(first)
        ticket = self.h.next_move(first)
        second = self.view(first, *self.LEFT)
        self.assertEqual(self.choice(first), self.choice(second))
        self.assertEqual((2, 0, 0), self.motion(first, second, 3))
        old, counts = self.q.cycle(), self.counts()
        self.assertEqual(1, self.p.observe(second))
        fresh = self.assert_fresh(old, counts)
        self.assertEqual(0, self.lib.ng2_controller_begin(self.h.engine, ticket.id, self.h.now, 1, 0, 1))
        self.q.assess(0, 1, self.safe)
        self.assertEqual((fresh.job_id, 3), (self.q.cycle().job_id, self.q.cycle().state))
        return first, second, fresh, counts

    def test_return_to_the_first_classified_top_row_keeps_the_job_and_moves_up(self):
        first, second, fresh, counts = self.classified_pair()
        again = self.view(second, *self.RIGHT)
        self.assertEqual(self.choice(second), self.choice(again))
        self.assertEqual((2, 0, 0), self.motion(second, again, 3))
        self.p.observe(again)
        # The same continuation as a contraction (TEST107): the job stays,
        # the cycle returns to SEARCH with its static proof, no stop reason.
        self.assertEqual((fresh.job_id, 0, 0, 0),
            (self.q.cycle().job_id, self.q.cycle().state, self.h.status().reason, self.h.status().terminal),
            'a top row already classified from this standing position is not new merchandise')
        self.assertEqual(counts, self.counts())
        command = self.h.next_move(again)
        self.assertEqual((4, 3), (command.kind, command.direction))
        self.assertLessEqual(command.deadline_ns, fresh.continuation_deadline_ns)

    def test_a_top_cell_never_classified_here_still_needs_new_evidence(self):
        first, second, fresh, counts = self.classified_pair()
        top, others = self.RIGHT
        never = self.view(second, top | {-1}, {0: 'dirt'})
        self.assertEqual((2, 0, 0), self.motion(second, never, 3))
        self.p.observe(never)
        self.assertEqual(fresh.job_id, self.q.cycle().job_id,
            'the one-use reclassification is not restored by a return elsewhere in the row')
        self.no_move()
        self.assertEqual(counts, self.counts())

    def test_without_a_classified_earlier_view_growth_still_binds_a_new_job(self):
        cells, mask = self.cells(*self.LEFT)
        first, _ = self.p.pending(direction=3, extra=cells, protected=mask)
        self.p.observe(first)
        self.h.next_move(first)
        grown = self.view(first, *self.RIGHT)
        self.assertEqual((2, 0, 0), self.motion(first, grown, 3))
        old, counts = self.q.cycle(), self.counts()
        self.assertEqual(1, self.p.observe(grown))
        self.assert_fresh(old, counts)


if __name__ == '__main__':
    unittest.main()
