"""TEST144 below an opened upper door: the clipped goods row is seen from one cell further.

Received with build5029 (2026-12-13 JST), two runs stopped one cell below
the shop door they had just opened upward.  In both, the goods row stood four
cells above the player (y=-4) with the shop sign above it cut by the top of
the screen, so the Scene read the goods as PARTIAL.

* 28b37d05 (capture 124): the classifier anchored nothing (empty UNKNOWN,
  flags SCENE).  The one-input UP framing credit (TEST097) was refused
  because its witness asked for a hypothesised ITEM in the very top row
  (y=-5); here every one stood in y=-4.  The run held with `goods`.
* ca5cf993 (captures 243..245): the classifier read two slots, none
  positive, and the run waited for an independent still frame.  On 245 the
  cut sign was read as ITEM across the top row (never classified from this
  position: a new job is due, once) while two far cells changed their
  ground reading -- (-2,-4) UNKNOWN->DIRT and (10,1) FLOOR->DIRT.  Those two
  readings alone refused both the still relation and the new job.  The run
  stopped with `screen`.

General rules (docs/plans/test145-upper-view.md):

* the two top rows are the clipped zone: a row whose every hypothesised
  ITEM stands at y<=-4 (protection at y<=-3) is the framing witness, with
  or without a copy in y=-5;
* a still view that changed is classified again, never a reason to stop
  (TEST104).  The reasons add up: the top row growing, contracting or
  returning, and a material reading far from the step, may come in the
  same image.

Procedural Scenes through the public C callbacks; no phone pixels are
embedded and this is not phone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_partial_framing097 as framing
from tests import test_native_partial_refresh104 as refresh
from tests import test_native_partial_top_wall123 as top_wall
from tests.native_layers import without_still_frame


ROW = range(0, 5)        # the five hypothesised ITEM cells of both runs
GROUND = ('unknown', 'floor', 'dirt', 'stone')


def row_cells(top=False):
    items = {(x, -4) for x in ROW} | ({(x, -5) for x in ROW} if top else set())
    return framing.NativePartialFraming097Tests.envelope(items)


@without_still_frame
class NativeUpperFraming144Tests(framing.NativePartialFraming097Tests):
    """28b37d05: nothing anchored, the row entirely in y=-4."""

    def test_TEST144_a_row_in_the_second_row_alone_gets_the_framing_input(self):
        terrain, opening = self.pending(items={(x, -4) for x in ROW})
        original = self.admitted()
        self.assertEqual(1, self.p.observe(terrain))
        current = self.q.cycle()
        self.assertEqual((0, 0, 0, 1, 0), (current.state, current.outcome, current.status,
                                           current.coverage, current.completed_shops),
                         'still UNKNOWN and incomplete: the step is taken to see, nothing is certified')
        self.assertEqual((original.job_id, original.continuation_deadline_ns),
                         (current.job_id, current.continuation_deadline_ns))
        command = self.h.next_move(terrain)
        self.assertEqual((4, 3), (command.kind, command.direction), 'one cell up, into the door cell')
        self.assertGreater(command.id, opening.id)
        before = self.h.status()
        self.h.ack(command)
        self.h.observed_result(command, native.translated(terrain, 3))
        self.assertEqual((before.moves + 1, 0), (self.h.status().moves, self.h.status().restarts))

    def test_TEST144_the_row_limits_and_the_exact_protection_still_refuse(self):
        cases = {
            'an ITEM below the two top rows': dict(items={(x, -4) for x in ROW} | {(2, -3)}),
            'protection below row -3 that no ITEM explains': dict(items={(x, -4) for x in ROW},
                                                              protected_extra={(2, -2)}),
            'no ITEM at all': dict(items=set()),
            'an ITEM that is not protected': dict(items={(x, -4) for x in ROW}, remove_protected={(2, -4)}),
        }
        for name, options in cases.items():
            with self.subTest(case=name):
                self.setUp()
                terrain, _ = self.pending(**options)
                self.held()
                self.p.observe(terrain)
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4, 'no framing MOVE after an independent frame')


@without_still_frame
class NativeUpperGround144Tests(unittest.TestCase):
    # TEST154: the earlier partial relations' guards run without the TEST154
    # partial rules (tests/native_layers.py).
    WITHOUT_TEST154_PARTIAL = True
    """ca5cf993: two slots read, none positive; far ground readings change while it waits."""
    setUpClass = classmethod(refresh.NativePartialRefresh104Tests.setUpClass.__func__)
    tearDownClass = classmethod(refresh.NativePartialRefresh104Tests.tearDownClass.__func__)
    setUp = refresh.NativePartialRefresh104Tests.setUp
    fresh = refresh.NativePartialRefresh104Tests.fresh
    choice = refresh.NativePartialRefresh104Tests.choice
    motion = refresh.NativePartialRefresh104Tests.motion
    counts = refresh.NativePartialRefresh104Tests.counts
    safe = staticmethod(refresh.NativePartialRefresh104Tests.safe)
    assert_fresh = refresh.NativePartialRefresh104Tests.assert_fresh

    def source(self, extra=None):
        cells, mask = row_cells()
        cells.update({(10, 1): 'floor', (5, 3): 'dirt'})
        cells.update(extra or {})
        first, opening = self.p.pending(direction=3, extra=cells, protected=mask)
        self.assertEqual((3, 5, 0, -1, 1), self.choice(first))
        self.assertEqual((3, 0, 0), (self.q.cycle().state, self.q.cycle().pending, self.q.cycle().status))
        return first, opening

    def test_TEST144_the_sign_read_as_goods_binds_one_new_job_despite_far_ground_readings(self):
        first, opening = self.source()
        self.assertNotIn((-2, -4), first.tiles, 'the cell left of the row begins UNKNOWN')
        latest = deepcopy(first)
        cells, mask = row_cells(top=True)
        latest.tiles.update(cells)
        latest.protected |= mask
        latest.tiles[(-2, -4)] = 'dirt'      # 243 -> 245: UNKNOWN -> DIRT
        latest.tiles[(10, 1)] = 'dirt'       # 243 -> 245: FLOOR -> DIRT
        self.assertEqual(self.choice(first), self.choice(latest))
        self.assertEqual((2, 0, 0), self.motion(first, latest, 3), 'the image itself has not moved')
        old, counts = self.q.cycle(), self.counts()
        self.assertEqual(1, self.p.observe(latest))
        fresh = self.assert_fresh(old, counts)
        self.q.assess(0, 1, self.safe)
        self.assertEqual((fresh.job_id, 3), (self.q.cycle().job_id, self.q.cycle().state))
        self.released(latest, opening, old.continuation_deadline_ns)

    def released(self, latest, opening, parent):
        """An independent still frame of the classified view, then one cell up."""
        self.assertEqual(1, self.p.observe(latest))
        self.assertEqual((0, 0, 0), (self.q.cycle().state, self.h.status().reason, self.h.status().terminal))
        command = self.h.next_move(latest)
        self.assertEqual((4, 3), (command.kind, command.direction))
        self.assertGreater(command.id, opening.id)
        self.assertLessEqual(command.deadline_ns, parent)

    def test_TEST144_a_far_ground_reading_never_stops_the_run(self):
        # Kept (the old quiet readings) or classified again (TEST104): both go on.
        for old in GROUND:
            for new in GROUND:
                if old == new:
                    continue
                for point in ((10, 1), (-9, 3), (7, -2)):
                    with self.subTest(old=old, new=new, point=point):
                        self.fresh()
                        first, opening = self.source({point: old} if old != 'unknown' else None)
                        if old == 'unknown':
                            first.tiles.pop(point, None)
                        latest = deepcopy(first)
                        if new == 'unknown':
                            latest.tiles.pop(point, None)
                        else:
                            latest.tiles[point] = new
                        if self.choice(first) != self.choice(latest):
                            continue    # a reading that changes the route is not this relation
                        self.assertEqual((2, 0, 0), self.motion(first, latest, 3))
                        original = self.q.cycle()
                        self.assertEqual(1, self.p.observe(latest))
                        current = self.q.cycle()
                        self.assertEqual((0, 0), (self.h.status().terminal, int(current.state == 7)))
                        if current.job_id != original.job_id:
                            self.assertEqual((original.job_id + 1, 1, 1), (current.job_id, current.pending, current.state))
                            self.q.assess(0, 1, self.safe)
                            self.released(latest, opening, original.continuation_deadline_ns)
                        else:
                            command = self.h.next_move(latest)
                            self.assertEqual((4, 3), (command.kind, command.direction))

    def test_TEST144_a_classified_top_row_that_goes_and_returns_with_far_readings(self):
        # After the one new job for the top row, the sign reading goes away
        # and comes back while far cells keep changing: never new goods.
        first, opening = self.source()
        grown = deepcopy(first)
        cells, mask = row_cells(top=True)
        grown.tiles.update(cells)
        grown.protected |= mask
        old, counts = self.q.cycle(), self.counts()
        self.assertEqual(1, self.p.observe(grown))
        fresh = self.assert_fresh(old, counts)
        self.q.assess(0, 1, self.safe)
        gone = deepcopy(first)
        gone.tiles[(10, 1)] = 'dirt'         # FLOOR -> DIRT, not one of the old quiet readings
        self.assertEqual((2, 0, 0), self.motion(grown, gone, 3))
        self.assertEqual(1, self.p.observe(gone))
        second = self.q.cycle()
        self.assertEqual((0, fresh.job_id + 1, 1), (self.h.status().terminal, second.job_id, second.pending),
                         'the far reading asks for a classification; the contracted top row does not stop it')
        self.q.assess(0, 1, self.safe)
        back = deepcopy(grown)
        back.tiles[(-9, 3)] = 'stone'        # UNKNOWN -> STONE
        self.assertEqual(1, self.p.observe(back))
        third = self.q.cycle()
        self.assertEqual((0, second.job_id + 1, 1), (self.h.status().terminal, third.job_id, third.pending),
                         'the top row was classified from this position before: it returns, it is not new')
        self.q.assess(0, 1, self.safe)
        self.released(back, opening, old.continuation_deadline_ns)

    def test_TEST144_a_change_at_the_step_or_of_the_goods_still_holds_the_step(self):
        cases = {
            'beside the player': ((1, 0), 'dirt', 'floor', False),
            'a far cell under protection': ((10, 1), 'floor', 'dirt', True),
            'far gold is lost': ((9, 2), 'gold', 'floor', False),
        }
        for name, (point, old, new, protect) in cases.items():
            with self.subTest(case=name):
                self.fresh()
                first, _ = self.source({point: old})
                latest = deepcopy(first)
                cells, mask = row_cells(top=True)    # with the top row read as goods, as on the phone
                latest.tiles.update(cells)
                latest.protected |= mask
                latest.tiles[point] = new
                latest.gold = {p for p, kind in latest.tiles.items() if kind == 'gold'}
                if protect:
                    latest.protected.add(point)
                job = self.q.cycle().job_id
                self.p.observe(latest)
                self.assertEqual(job, self.q.cycle().job_id, 'no new classification is bound')
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4)
                self.assertEqual(0, self.h.status().restarts)


@without_still_frame
class NativeUpperFramingFlicker144Tests(top_wall.NativePartialTopWall123Tests):
    """Rule 3: after the framing credit, the cut sign read as goods is classified again.

    The TEST115/123 profile of the phone (restart yield, irregular observer)
    is enabled by the parent fixture; its own tests are not rerun here.
    """
    # The parent class runs without the TEST154 partial rules (its own
    # relations' guards); this class tests a later rule on the product core.
    WITHOUT_TEST154_PARTIAL = False

    def credited(self):
        cells, mask = row_cells()
        terrain, opening = self.p.p.pending(direction=3, extra=cells, protected=mask, safe_slots=False)
        current = self.q.cycle()
        self.assertEqual((3, 0, 0, 1), (current.state, current.outcome, current.status, current.coverage),
                         'the empty UNKNOWN row-4 view has the one-input framing credit')
        return terrain, opening, current

    def test_TEST144_the_top_row_read_as_goods_after_the_credit_is_classified_again(self):
        terrain, opening, original = self.credited()
        latest = deepcopy(terrain)
        cells, mask = row_cells(top=True)
        latest.tiles.update(cells)
        latest.protected |= mask
        latest.tiles[(10, 1)] = 'dirt'       # and a far reading, as on the phone
        self.assertEqual(1, self.p.p.observe(latest))
        current = self.q.cycle()
        self.assertEqual((original.job_id + 1, 1, 1, 0), (current.job_id, current.pending, current.state,
                                                          self.h.status().terminal),
                         'a new classification of the changed view, never a stop')
        self.assertLessEqual(current.continuation_deadline_ns, original.continuation_deadline_ns)
        self.assertEqual(1, self.earned()[0], 'one of the shared DATA allowance is used')
        self.q.assess(0, 1)
        self.assertEqual(3, self.q.cycle().state, 'empty again: the one-input framing credit')

    def test_TEST144_after_the_credit_other_changes_still_hold(self):
        cases = ('beside the player', 'an ITEM below the two top rows', 'GOLD in the top row')
        for name in cases:
            with self.subTest(case=name):
                self.fresh()
                terrain, _, original = self.credited()
                latest = deepcopy(terrain)
                if name == 'beside the player':
                    latest.tiles[(1, 0)] = 'stone'
                elif name == 'an ITEM below the two top rows':
                    latest.tiles[(2, -3)] = 'item'
                    latest.protected |= {(2, -3), (1, -3), (3, -3), (2, -2)}
                else:
                    latest.tiles[(0, -5)] = 'gold'
                latest.gold = {p for p, kind in latest.tiles.items() if kind == 'gold'}
                self.p.p.observe(latest)
                self.assertEqual(original.job_id, self.q.cycle().job_id, 'no new classification')
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4)



for _name in dir(framing.NativePartialFraming097Tests):
    if _name.startswith('test_') and 'TEST144' not in _name:
        setattr(NativeUpperFraming144Tests, _name, None)


for _name in dir(top_wall.NativePartialTopWall123Tests):
    if _name.startswith('test_') and 'TEST144' not in _name:
        setattr(NativeUpperFramingFlicker144Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
