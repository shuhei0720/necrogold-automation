"""TEST176 (TEST175 5e4d30ed, 68db3499): the last two places without the one-cell rule.

While the player stands still, a far cell may be read differently from one
picture to the next (FR-149-STILL-VIEW): protection the same, nothing changed
in the 3x3 of the player and of the step's destination, elsewhere only
UNKNOWN, FLOOR, DIRT and STONE changing into each other.  Two places still
asked for all 230 cells to read the same or acted before they asked:

* The wait after a door was opened (the step's window was missed, so the next
  beat is waited for).  5e4d30ed: the far (7,4) turned STONE to DIRT and the
  run ended with ``screen``.
* The upper route's reserved step.  68db3499: an enemy's heart over the far
  (9,1) turned it UNKNOWN to FLOOR 37 ms before the send; the step was
  withdrawn, the goods were judged again, and the rest of the route no longer
  fitted its time.

Rule (FR-175-STILL-VIEW-REST): both use the one-cell rule.  A picture the rule
refuses is handled as before, and so is a changed reading before the upper
route has reserved a step: the goods are judged again on the newer view.

Generated entrances (TEST093's opened door, TEST118's upper route) on the
product controller.  These are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_opened_entry093 as opened093
from tests import test_native_upper_begin118 as begin118
from tests.native_layers import without_still_frame

SCREEN = 17
TERRAIN = ('unknown', 'floor', 'dirt', 'stone')


def read(view, point, kind):
    if kind == 'unknown':
        view.tiles.pop(point, None)
    else:
        view.tiles[point] = kind


def reads(view, point):
    return view.tiles.get(point, 'unknown')


class NativeOpenedWait176Tests(opened093.NativeOpenedEntry093Tests):
    """The wait for the next beat in front of the door that was just opened."""
    FAR = (8, 1)

    def waiting(self):
        """The step into the opened door missed its window without being sent."""
        terrain, old = self.opened()
        changed = self.changed(terrain)
        new, state = self.revalidate(terrain, changed, old)
        self.now = new.deadline_ns + 1
        self.tick()
        self.assertEqual((0, 0), (self.status().reason, self.status().input_state))
        self.assertNotIn(self.FAR, changed.protected)
        return changed, new, state

    def look(self, view):
        self.now += 1_000_000
        self.observe_actual(self.scene(2, 2, view, beat=True))
        return self.status().reason

    def test_a_far_reading_does_not_end_the_wait(self):
        for old in TERRAIN:
            for latest in TERRAIN:
                if old == latest:
                    continue
                with self.subTest(old=old, latest=latest):
                    self.fresh_engine()
                    changed, missed, state = self.waiting()
                    read(changed, self.FAR, old)
                    first = self.look(changed)
                    later = deepcopy(changed)
                    read(later, self.FAR, latest)
                    self.assertEqual((0, 0), (first, self.look(later)), 'only the reading of one far cell changed')
                    following = self.next_move(later)
                    self.assertEqual((4, missed.direction), (following.kind, following.direction))
                    self.assertGreater(following.target_ns, missed.target_ns)
                    self.ack(following)
                    self.observed_result(following, native.translated(later, following.direction))
                    self.assertEqual((state.inputs + 1, state.moves + 1), (self.status().inputs, self.status().moves))

    def test_any_other_change_still_ends_the_wait(self):
        for fault in ('beside', 'beside the destination', 'gold', 'door', 'item', 'gold lost', 'protection', 'moved'):
            with self.subTest(fault=fault):
                self.fresh_engine()
                changed, _missed, state = self.waiting()
                self.assertEqual(0, self.look(changed))
                later = deepcopy(changed)
                if fault == 'beside':
                    read(later, (1, 0), 'dirt' if reads(changed, (1, 0)) != 'dirt' else 'stone')
                elif fault == 'beside the destination':
                    read(later, (1, -2), 'dirt' if reads(changed, (1, -2)) != 'dirt' else 'stone')
                elif fault in ('gold', 'door', 'item'):
                    later.tiles[self.FAR] = fault
                elif fault == 'gold lost':
                    later.tiles[next(p for p, k in sorted(changed.tiles.items()) if k == 'gold')] = 'floor'
                elif fault == 'protection':
                    later.protected.add(self.FAR)
                else:
                    later.signature = native.translated(changed, 3).signature
                self.assertEqual(SCREEN, self.look(later))
                self.assertEqual((state.inputs, state.moves), (self.status().inputs, self.status().moves))


for _name in [n for n in dir(opened093.NativeOpenedEntry093Tests) if n.startswith('test_')]:
    setattr(NativeOpenedWait176Tests, _name, None)


@without_still_frame
class NativeUpperReserved176Tests(begin118.NativeUpperBegin118Tests):
    """The upper route's reserved step, before its one new judgement was used."""
    FAR = {1: (6, -3), 2: (-6, -3)}

    def reserved(self, direction=1, moved=0):
        source, command = self.ready(direction, moved)
        self.assertEqual((1, command.id), (self.h.status().input_state, self.h.status().current_command_id))
        self.assertNotIn(self.FAR[direction], source.protected)
        return source, command, self.t.q.cycle()

    def test_a_far_reading_keeps_the_reserved_step(self):
        for direction, moved in ((d, m) for d in (1, 2) for m in (0, 1, 2)):
            for latest in TERRAIN:
                with self.subTest(direction=direction, moved=moved, latest=latest):
                    self.setUp()
                    source, command, bound = self.reserved(direction, moved)
                    point = self.FAR[direction]
                    if reads(source, point) == latest:
                        continue
                    later = deepcopy(source)
                    read(later, point, latest)
                    self.t.frame(later, 1)
                    status, current = self.h.status(), self.t.q.cycle()
                    self.assertEqual((command.id, 1, 0, bound.job_id, 0),
                                     (status.current_command_id, status.input_state, status.reason,
                                      current.job_id, current.pending), 'the goods are not judged again')
                    self.assertEqual(1, self.lib.ng2_controller_begin(
                        self.h.engine, command.id, self.h.now, 1, 0, 1), 'the step goes in its own beat')

    def test_any_other_change_still_withdraws_the_reserved_step(self):
        for fault in ('beside', 'beside the destination', 'door', 'gold', 'protection', 'goods', 'moved'):
            with self.subTest(fault=fault):
                self.setUp()
                # After the first step: before it the route also accepts the
                # wall readings of TEST122 beside the player.
                source, command, bound = self.reserved(moved=1)
                later = deepcopy(source)
                if fault == 'beside':
                    read(later, (1, 1), 'stone' if reads(source, (1, 1)) != 'stone' else 'dirt')
                elif fault == 'beside the destination':
                    read(later, (-2, 1), 'stone' if reads(source, (-2, 1)) != 'stone' else 'dirt')
                elif fault in ('door', 'gold'):
                    later.tiles[self.FAR[1]] = fault
                elif fault == 'protection':
                    later.protected.add(self.FAR[1])
                elif fault == 'goods':
                    later.goods = 'visible'
                else:
                    read(later, self.FAR[1], 'stone' if reads(source, self.FAR[1]) != 'stone' else 'dirt')
                    later.signature = native.translated(source, 1).signature
                self.t.frame(later, 1)
                self.assertNotEqual((command.id, 1), (self.h.status().current_command_id, self.h.status().input_state))
                self.assertEqual(0, self.lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1))
                self.assertEqual(bound.job_id + 1, self.t.q.cycle().job_id, 'judged again on the newer view')

    def test_a_far_reading_before_a_step_is_reserved_is_judged_again(self):
        source, _base = self.t.pending(1)
        self.t.ack(self.t.ticket(source), source)
        source = native.translated(source, 1)
        source.tiles[native.DIRS[1]] = 'floor'
        source.protected = self.t.cross({p for p, kind in source.tiles.items() if kind == 'item'})
        self.h.observe_actual(self.h.scene(2, 2, source, beat=True))
        self.t.assess(source)
        bound = self.t.q.cycle()
        self.assertEqual((0, 0), (self.h.status().input_state, bound.pending))
        later = deepcopy(source)
        read(later, self.FAR[1], 'stone' if reads(source, self.FAR[1]) != 'stone' else 'dirt')
        self.t.frame(later)
        self.assertEqual((bound.job_id + 1, 1), (self.t.q.cycle().job_id, self.t.q.cycle().pending))


for _name in [n for n in dir(begin118.NativeUpperBegin118Tests) if n.startswith('test_')]:
    setattr(NativeUpperReserved176Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
