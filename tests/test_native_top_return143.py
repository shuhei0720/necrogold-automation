"""TEST143 clipped top row: a return to an already classified view is no change.

Received run 9866e2dc (captures 195/197/199) stopped with SCREEN after the
shop door opened. The real merchandise row (y=-4) and every other cell stayed
the same; only the clipped top row (y=-5) above it flickered between two
shifted copies. 195 was classified by job 1, 197 by job 2 (the one-use
rebind), and 199 showed 195's top row again. These procedural public
C/worker callbacks reproduce that order. No phone pixels are embedded; this
is not phone acceptance.
"""
import ctypes as C
from copy import deepcopy
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import test_native_partial_refresh104 as refresh
from tests.test_native_controller import CORE
from tests.native_layers import without_still_frame


ROW = range(-1, 4)


@without_still_frame
class NativeTopReturn143Tests(unittest.TestCase):
    # TEST154: the earlier partial relations' guards run without the TEST154
    # partial rules (tests/native_layers.py).
    WITHOUT_TEST154_PARTIAL = True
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


PROBE = r"""
#include <stdlib.h>
NG2Controller *t143_new(void){return (NG2Controller*)calloc(1,sizeof(NG2Controller));}
void t143_free(NG2Controller *p){free(p);}
/* A classified PARTIAL UNKNOWN anchor (the state every same-position rebind
 * replaces) with top-row ITEM columns lo..hi, at a fixed identity. */
void t143_anchor(NG2Controller *p,int lo,int hi){
    int x;memset(&p->cycle_anchor,0,sizeof(p->cycle_anchor));
    p->s.started_ns=11;p->cycle.level_id=3;p->s.inputs=2;p->s.moves=1;p->s.restarts=4;
    p->cycle.pending=0;p->cycle.status=NG2_RING_OK;p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.coverage=NG2_RING_COVERAGE_INCOMPLETE;p->cycle.partial=1;p->cycle.full_seen=0;
    p->cycle.candidate_latched=0;p->cycle_anchor.state=NG2_FLOOR;p->cycle_anchor.goods=NG2_GOODS_PARTIAL;
    for(x=lo;x<=hi;++x)p->cycle_anchor.tiles[(x+11)]=NG2_TILE_ITEM;
}
uint32_t t143_note(NG2Controller *p){cycle_top_seen_note(p);return cycle_top_seen_mask(p);}
uint32_t t143_mask(const NG2Controller *p){return cycle_top_seen_mask(p);}
uint32_t t143_raw(const NG2Controller *p){return p->cycle_top_seen;}
/* field: 0 inputs, 1 moves, 2 restarts, 3 level, 4 owner (identity) and
 * 10.. the anchor classification (not classified / not PARTIAL UNKNOWN). */
void t143_change(NG2Controller *p,int field){
    switch(field){
    case 0:++p->s.inputs;break;case 1:++p->s.moves;break;case 2:++p->s.restarts;break;
    case 3:++p->cycle.level_id;break;case 4:++p->s.started_ns;break;
    case 10:p->cycle.pending=1;break;case 11:p->cycle.status=NG2_RING_KERNEL;break;
    case 12:p->cycle.outcome=NG2_RING_CANDIDATE;break;case 13:p->cycle.coverage=NG2_RING_COVERAGE_COMPLETE;break;
    case 14:p->cycle.partial=0;break;case 15:p->cycle.full_seen=1;break;
    case 16:p->cycle.candidate_latched=1;break;case 17:p->cycle_anchor.goods=NG2_GOODS_VISIBLE;break;
    default:p->cycle_anchor.state=NG2_PAUSE;break;}
}
/* One verified UP move credited by the controller's own bookkeeping. */
int t143_move(NG2Controller *p){
    NG2Scene before,after;NG2Motion moved;
    memset(&before,0,sizeof(before));memset(&after,0,sizeof(after));
    moved.kind=NG2_MOVED;moved.dx=dx[NG2_UP];moved.dy=dy[NG2_UP];
    return credit_unit_move(p,&before,&after,NG2_UP,&moved,NULL,0);
}
"""


class TopSeenProbe143Tests(unittest.TestCase):
    """White-box: the private already-classified top-row columns.

    The probe compiles the unchanged product controller source and only adds
    accessors. It pins the safety boundary of the RETURN role: the columns are
    known only for the classified anchor of this standing position, and any
    verified move, input, restart, level or owner change forgets them."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='top143-')
        cls.addClassCleanup(cls.tmp.cleanup)
        directory = Path(cls.tmp.name)
        source = directory/'probe.c'
        source.write_text('#include "'+str(CORE/'NG2Controller.c')+'"\n'+PROBE)
        library = directory/'probe.so'
        subprocess.run(['cc', '-std=c99', '-O0', '-Wall', '-Wextra', '-Werror', '-pedantic', '-fPIC',
                        '-ffp-contract=off', '-shared', '-I', str(CORE), str(source),
                        *map(str, (CORE/name for name in ('NG2Perception.c', 'NG2Navigation.c', 'NG2Beat.c'))),
                        '-lm', '-o', str(library)], check=True)
        cls.lib = lib = C.CDLL(str(library))
        lib.t143_new.restype = C.c_void_p
        for name in ('t143_free', 't143_anchor', 't143_note', 't143_mask', 't143_raw', 't143_change', 't143_move'):
            getattr(lib, name).argtypes = [C.c_void_p]+([C.c_int, C.c_int] if name == 't143_anchor'
                                                        else [C.c_int] if name == 't143_change' else [])
        for name in ('t143_note', 't143_mask', 't143_raw'):
            getattr(lib, name).restype = C.c_uint32
        lib.t143_move.restype = C.c_int

    def setUp(self):
        self.p = self.lib.t143_new()
        self.addCleanup(self.lib.t143_free, self.p)

    @staticmethod
    def bits(lo, hi):
        return sum(1 << (x+11) for x in range(lo, hi+1))

    def test_a_classified_anchor_adds_its_columns_while_the_observer_stands_still(self):
        self.lib.t143_anchor(self.p, 1, 3)
        self.assertEqual(self.bits(1, 3), self.lib.t143_note(self.p))
        self.lib.t143_anchor(self.p, 0, 2)
        self.assertEqual(self.bits(0, 3), self.lib.t143_note(self.p),
            'each classified view from this position adds its own columns')

    def test_a_verified_move_forgets_every_column(self):
        self.lib.t143_anchor(self.p, 1, 3)
        self.assertEqual(self.bits(1, 3), self.lib.t143_note(self.p))
        self.assertEqual(1, self.lib.t143_move(self.p))
        self.assertEqual((0, 0), (self.lib.t143_raw(self.p), self.lib.t143_mask(self.p)),
            'columns seen before a move are new evidence after it')

    def test_any_new_input_restart_level_or_owner_forgets_every_column(self):
        for field, name in enumerate(('inputs', 'moves', 'restarts', 'level', 'owner')):
            with self.subTest(changed=name):
                self.lib.t143_anchor(self.p, 1, 3)
                self.lib.t143_note(self.p)
                self.lib.t143_change(self.p, field)
                self.assertEqual(0, self.lib.t143_mask(self.p))
                # A later classified anchor starts again from its own columns.
                self.lib.t143_anchor(self.p, 0, 0)
                self.lib.t143_change(self.p, field)
                self.assertEqual(self.bits(0, 0), self.lib.t143_note(self.p))

    def test_an_anchor_that_is_not_a_classified_partial_unknown_adds_nothing(self):
        for field in range(10, 19):
            with self.subTest(field=field):
                p = self.lib.t143_new()
                self.addCleanup(self.lib.t143_free, p)
                self.lib.t143_anchor(p, 1, 3)
                self.lib.t143_change(p, field)
                self.assertEqual((0, 0), (self.lib.t143_note(p), self.lib.t143_raw(p)))


if __name__ == '__main__':
    unittest.main()
