"""TEST149 rule 2: a far terrain reading never stops a still hold.

While the player stands still (each relation still proves zero image motion
itself), a later frame may read terrain differently from its anchor. One cell
rule (FR-149-STILL-VIEW, still_view_cell) says which differences are only the
reading: protection identical and no protected cell changed; nothing changed
in the 3x3 of the player or of the step's destination; elsewhere only UNKNOWN,
FLOOR, DIRT and STONE changing into each other. GOLD, DOOR and ITEM changes
are structure, never a flicker.

Where a refusal re-classifies the frame (a new DATA job, the upper route's
single rebind, the lower route's far refresh), it still does: that is not a
stop. Where a refusal would end the run (the UP entry's static proof, the
upper route after its single rebind, the current view after its data
downgrade, the FULL observation after its wait and data paths), a frame whose
only differences pass this rule is the same view.

TEST148 lap 3 (3f681f37): after the upper route's single rebind, the far
(8,2) FLOOR->UNKNOWN (with two shop-interior cells, now read as floor by rule
1) stopped the run with SCREEN. Procedural Scenes, not phone arrival.
"""
from copy import deepcopy
import unittest

from tests import test_native_entry_episode102 as entry
from tests import test_native_upper_postunit_material125 as material


class EntryStillView149Tests(entry.NativeEntryEpisode102Tests):
    """The UP entry episode (TEST102): its static proof refusal ends the run."""

    def changed_after_first_move(self):
        self.fresh()
        latest, _ = self.first_move()
        self.assess_unknown(latest, nonempty=True)
        changed = deepcopy(latest)
        return latest, changed

    def test_TEST149_far_terrain_reading_keeps_the_entry_ticket(self):
        for point, kind in (((6, 2), 'dirt'), ((-7, 3), 'stone'), (None, None)):
            with self.subTest(point=point, kind=kind):
                latest, changed = self.changed_after_first_move()
                if point is None:  # A far read cell now unread.
                    point = next(p for p, k in sorted(latest.tiles.items())
                                 if k in ('floor', 'dirt', 'stone') and abs(p[0]) >= 3
                                 and p not in latest.protected)
                    changed.tiles.pop(point)
                else:
                    self.assertNotIn(point, latest.protected)
                    self.assertNotEqual(kind, latest.tiles.get(point))
                    changed.tiles[point] = kind
                self.assertEqual((4, 3), (self.ticket(changed).kind, self.issued[-1].direction),
                                 'a far terrain reading is the same still view')

    def test_TEST149_near_or_structure_change_still_refuses_the_entry(self):
        for fault in ('near_floor', 'near_stone', 'far_gold', 'far_door'):
            with self.subTest(fault=fault):
                latest, changed = self.changed_after_first_move()
                if fault == 'near_floor': changed.tiles[(-1, -1)] = 'dirt'
                elif fault == 'near_stone': changed.tiles[(1, 1)] = 'stone'
                elif fault == 'far_gold': changed.tiles[(6, 2)] = 'gold'
                else: changed.tiles[(6, 2)] = 'door'
                self.assertNotEqual(latest.tiles, changed.tiles)
                self.p.observe(changed)
                self.held()


for _name in [n for n in dir(entry.NativeEntryEpisode102Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(EntryStillView149Tests, _name, None)


class UpperAfterRebind149Tests(material.NativeUpperPostunitMaterial125Tests):
    """The upper route after its actual first unit (TEST125 harness)."""

    def reserved(self):
        """After the single rebind (TEST125: a far DIRT now unread) and its
        safe result, the next step's ticket is reserved, as in lap 3."""
        source, world, state = self.classified_H1()
        first = deepcopy(source)
        first.tiles.pop((-4, 2))
        self.t.frame(first)
        rebound = self.t.q.cycle()
        self.assertEqual((state.job_id + 1, 1), (rebound.job_id, rebound.pending))
        self.p.safe_current(first)
        command = self.t.ticket(first)
        self.assertEqual(1, command.direction)
        self.assertEqual(1, self.h.status().input_state)
        return first, self.t.q.cycle(), command

    def test_TEST149_far_terrain_after_the_single_rebind_is_the_same_view(self):
        first, bound, command = self.reserved()
        second = deepcopy(first)
        self.assertNotIn((6, -3), first.tiles)
        second.tiles[(6, -3)] = 'stone'  # As lap 3's far (8,2): a far reading.
        self.t.frame(second)
        status, current = self.h.status(), self.t.q.cycle()
        self.assertEqual((0, False), (status.terminal, status.reason == 17),
                         'a far terrain reading does not stop the hold')
        self.assertEqual((bound.job_id, bound.capture_id, 0, 1),
                         (current.job_id, current.capture_id, current.pending, status.input_state),
                         'the reserved step stays reserved')

    def test_TEST149_structure_after_the_single_rebind_still_stops(self):
        for kind in ('door', 'gold'):
            with self.subTest(kind=kind):
                self.setUp()
                first, bound, command = self.reserved()
                second = deepcopy(first)
                second.tiles[(6, -3)] = kind
                self.t.frame(second)
                self.assertEqual(17, self.h.status().reason, 'structure is never a reading flicker')


for _name in [n for n in dir(material.NativeUpperPostunitMaterial125Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(UpperAfterRebind149Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
