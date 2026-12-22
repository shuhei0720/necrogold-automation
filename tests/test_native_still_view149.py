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
only differences pass this rule is the same view. The send checks of a
reserved step (the upper route, the FULL observation and its transferred
view) use the same rule: a far reading that lasts until the send would
otherwise only move the stop to the send (review P1-1).

TEST148 lap 3 (3f681f37): after the upper route's single rebind, the far
(8,2) FLOOR->UNKNOWN (with two shop-interior cells, now read as floor by rule
1) stopped the run with SCREEN. Procedural Scenes, not phone arrival.
"""
from copy import deepcopy
import unittest

from tests import test_native_current_data118 as current
from tests import test_native_entry_episode102 as entry
from tests import test_native_full_framing101 as framing
from tests import test_native_transferred_view124 as transferred
from tests import test_native_upper_postunit_material125 as material
from tests.native_layers import without_still_frame
from tests.native_layers import without_unsent_replan


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST149_near_or_structure_change_still_refuses_the_entry')
@without_still_frame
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


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_TEST149_near_or_protection_change_after_the_single_rebind_still_stops',
    'test_TEST149_structure_after_the_single_rebind_still_stops')
@without_still_frame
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

    def test_TEST149_a_far_reading_that_lasts_until_the_send_is_sent(self):
        """Lap 3 replayed past 1432: the far reading continued (frames
        138->139 equal), so the reserved step's send saw it too."""
        first, bound, command = self.reserved()
        second = deepcopy(first)
        second.tiles[(6, -3)] = 'stone'
        self.t.frame(second)
        while self.h.now < command.not_before_ns:
            self.t.frame(second, min(20_000_000, command.not_before_ns - self.h.now))
        sent = self.lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1)
        status = self.h.status()
        self.assertEqual((1, 0, 2), (sent, status.reason, status.input_state),
                         'the send check uses the same still-view rule')

    def test_TEST149_near_or_protection_change_after_the_single_rebind_still_stops(self):
        """Review P2-6: the player's 3x3, the destination's 3x3 (the step is
        LEFT, to (-1,0)) and protection are never a far reading."""
        for fault in ('player', 'destination', 'diagonal', 'protected'):
            with self.subTest(fault=fault):
                self.setUp()
                first, bound, command = self.reserved()
                second = deepcopy(first)
                if fault == 'protected':
                    point = next(p for p in sorted(first.tiles) if abs(p[0]) >= 4 and p not in first.protected)
                    second.protected.add(point)
                else:
                    point = {'player': (1, 1), 'destination': (-2, 0), 'diagonal': (-2, -1)}[fault]
                    second.tiles[point] = 'stone' if first.tiles.get(point) != 'stone' else 'dirt'
                self.t.frame(second)
                self.assertEqual(17, self.h.status().reason, fault)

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


def send(case, h, lib, command, frame):
    """Keep observing `frame` until the step may be sent, then send it."""
    while h.now < command.not_before_ns:
        frame(min(20_000_000, command.not_before_ns - h.now))
    sent = lib.ng2_controller_begin(h.engine, command.id, h.now, 1, 0, 1)
    status = h.status()
    return sent, status.reason, status.input_state


@without_still_frame
class CurrentSend149Tests(current.NativeCurrentData118Tests):
    """The current view after its result (TEST118): a far reading in both
    proofs reserves the observation step, and the step is sent."""

    def test_TEST149_a_far_reading_in_both_proofs_is_sent(self):
        p = self.pending_current()
        self.start_worker()
        value = p.producer(p.current, left=375, sy=44, unknown=True)
        p.frame(p.current)
        p.commit(value)
        far = self.distant_material(p)
        p.frame(far)
        p.frame(far)
        command = self.h.next_move(far)
        self.assertEqual((4, 3), (command.kind, command.direction))
        self.assertEqual((1, 0, 2), send(self, self.h, self.lib, command,
                                         lambda advance: p.frame(far, advance=advance)))


for _name in [n for n in dir(current.NativeCurrentData118Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(CurrentSend149Tests, _name, None)


@without_still_frame
class FullSend149Tests(framing.NativeFullFraming101Tests):
    """The FULL UNKNOWN observation (TEST101): the frame after the admission
    reads the shop's right wall above the door differently and a far cell
    outside the shop (a far terrain reading alone is a new DATA job here:
    cycle_full_waitable and cycle_full_data_relation re-classify it)."""

    FAR = {(0, -3): 'door', (5, -3): 'stone'}

    def far(self, source, changes):
        value = deepcopy(source)
        for point, kind in changes.items():
            value.tiles[point] = kind
        return value

    def test_TEST149_a_far_reading_in_the_full_observation_is_sent(self):
        source, old, state, moves = self.admitted()
        far = self.far(source, self.FAR)
        self.h.now += 10_000_000
        self.h.observe_actual(self.h.scene(2, 2, far, beat=True))
        status = self.h.status()
        self.assertEqual((0, False), (status.terminal, status.reason == 17))
        command = self.h.next_move(far)
        self.assertEqual((4, 1), (command.kind, command.direction))

        def frame(advance):
            self.h.now += advance
            self.h.observe_actual(self.h.scene(2, 2, far, beat=True))
        self.assertEqual((1, 0, 2), send(self, self.h, self.lib, command, frame))

    def test_TEST149_structure_outside_the_shop_still_stops_the_full_observation(self):
        for changes in ({(5, -3): 'gold'}, {(5, -3): 'door'}):
            with self.subTest(changes=changes):
                self.setUp()
                source, old, state, moves = self.admitted()
                self.h.now += 10_000_000
                self.h.observe_actual(self.h.scene(2, 2, self.far(source, changes), beat=True))
                self.assertEqual(17, self.h.status().reason, 'the run stops')
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4, 'no observation MOVE')

    def test_TEST149_a_near_terrain_change_never_grants_the_observation_step(self):
        """Terrain near the player or the destination waits for the view to
        be still again (TEST110 cycle_full_waitable, as before TEST149); it
        is never the same view, however many frames show it."""
        for changes in ({(-1, -1): 'dirt'}, {(-2, 0): 'stone'}):
            with self.subTest(changes=changes):
                self.setUp()
                source, old, state, moves = self.admitted()
                near = self.far(source, changes)
                for _ in range(4):
                    self.h.now += 10_000_000
                    self.h.observe_actual(self.h.scene(2, 2, near, beat=True))
                    ready, command = self.h.tick()
                    self.assertFalse(ready and command.kind == 4, 'no observation MOVE')
                self.assertEqual((moves, 0), (self.h.status().moves, self.h.status().input_state))


for _name in [n for n in dir(framing.NativeFullFraming101Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(FullSend149Tests, _name, None)


@without_still_frame
class TransferredSend149Tests(transferred.NativeTransferredView124Tests):
    """The transferred one view (TEST124): its two current proofs and the
    reservation see a far reading, and the step is sent."""

    def test_TEST149_a_far_reading_in_the_transferred_view_is_sent(self):
        latest, job = self.current_unknown('B')
        far = deepcopy(latest)
        point = next(p for p in sorted(set((x, y) for x in range(-11, 12) for y in range(-5, 5)))
                     if abs(p[0]) >= 4 and p not in latest.tiles and p not in latest.protected)
        far.tiles[point] = 'stone'
        f = self.f
        self.assertEqual(1, f.observe(far))
        self.assertEqual(1, f.observe(far))
        command = f.h.next_move(far)
        self.assertEqual((4, 1), (command.kind, command.direction))
        self.assertEqual((1, 0, 2), send(self, f.h, f.lib, command,
                                         lambda advance: f.observe(far, advance=advance)))


for _name in [n for n in dir(transferred.NativeTransferredView124Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST149'):
        setattr(TransferredSend149Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
