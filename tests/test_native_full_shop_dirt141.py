"""TEST141 stop B: an unlit shop floor cell classified as DIRT.

Real run 5bd055a0 (capture 148): the player stands in the right door of the
shop, GOLD above (0,-1) and below (0,1). The next cell inside the shop
(-1,0) is unlit floor, but Perception reads it as DIRT, as it does (-3,0).
The shop row is closed by the opposite GOLD wall at (-6,0), and every ITEM
lies between the door and that wall. The shop interior has no dirt wall, so
this geometry may take the same one-use FULL observation MOVE as a FLOOR
destination. Protection, UNKNOWN, STONE and an open row are never relaxed.
"""
import unittest

from tests import test_native_full_framing101 as framing


class NativeFullShopDirt141Tests(framing.NativeFullFraming101Tests):
    FAULT = None

    def full_source(self):
        value = framing.NativeFullFraming101Tests.full_source()
        # As read in capture 148: two unlit interior floor cells on row 0.
        value.tiles[(-1, 0)] = 'dirt'
        value.tiles[(-3, 0)] = 'dirt'
        fault = self.FAULT
        if fault == 'protected_dirt': value.protected.add((-1, 0))
        elif fault == 'stone_on_row': value.tiles[(-3, 0)] = 'stone'
        elif fault == 'unknown_on_row': value.tiles.pop((-4, 0), None)
        elif fault == 'open_row':
            # No opposite GOLD wall closes the destination row.
            for x in range(-11, -5): value.tiles[(x, 0)] = 'floor'
        elif fault == 'no_lower_bracket': value.tiles[(0, 1)] = 'floor'
        elif fault == 'item_beyond_wall':
            value.tiles[(-8, -2)] = 'item'
            value.protected.update({(-8, -2), (-9, -2), (-7, -2), (-8, -3), (-8, -1)})
        elif fault == 'item_behind_near_wall':
            # A nearer GOLD wall closes the row at x=-3, so the items at
            # x=-4 and x=-3 are not between the door and that wall.
            value.tiles[(-3, 0)] = 'gold'
        elif fault in ('destination_stone', 'destination_door', 'destination_gold'):
            value.tiles[(-1, 0)] = fault.split('_')[1]
        elif fault == 'destination_unknown': value.tiles.pop((-1, 0))
        return value

    def test_TEST141_unlit_shop_floor_read_as_dirt_takes_one_observation_move(self):
        source, _, old, state, moves, command = self.moved()
        self.assertEqual((4, 1), (command.kind, command.direction),
                         'the observation step enters the shop on the door row')
        self.assertEqual('dirt', source.tiles[(-1, 0)])
        self.assertEqual(moves + 1, self.h.status().moves)
        self.assertLessEqual(self.q.cycle().continuation_deadline_ns,
                             state.continuation_deadline_ns)

    def test_TEST141_remote_material_frame_starts_only_a_data_job(self):
        """Capture 149: after admission a remote-only palette change, with the
        player still BLOCKED in the door, binds a new DATA job and no input."""
        source, _, original, moves = self.admitted()
        latest = framing.deepcopy(source)
        self.assertNotIn((-5, -3), source.protected)
        latest.tiles[(-5, -3)] = 'dirt'  # Outside both 3x3 footprints.
        self.h.now += 10_000_000
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, latest, beat=True)))
        job = self.q.cycle()
        self.assertEqual((original.job_id + 1, self.h.number, 1, 0),
                         (job.job_id, job.capture_id, job.pending, job.completed_shops))
        self.assertEqual(original.prefix, job.prefix)
        self.assertLessEqual(job.continuation_deadline_ns, original.continuation_deadline_ns)
        self.assertEqual((0, moves), (self.h.status().input_state, self.h.status().moves))
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind in (3, 4), 'a DATA job owns no input')

    def test_TEST141_changed_destination_material_still_refuses_the_ticket(self):
        source, _, _, _ = self.admitted()
        latest = framing.deepcopy(source)
        latest.tiles[(-1, 0)] = 'stone'
        self.h.now += 10_000_000
        self.h.observe_actual(self.h.scene(2, 2, latest, beat=True))
        self.assertNotEqual(4, self.h.tick()[1].kind)

    def test_TEST141_protection_unknown_stone_open_row_bracket_far_item_and_destination_are_refused(self):
        for fault in ('protected_dirt', 'stone_on_row', 'unknown_on_row', 'open_row',
                      'no_lower_bracket', 'item_beyond_wall', 'item_behind_near_wall',
                      'destination_stone', 'destination_unknown', 'destination_door',
                      'destination_gold'):
            with self.subTest(fault=fault):
                self.setUp()
                self.FAULT = fault
                try:
                    terrain, _, state, _ = self.pending()
                finally:
                    self.FAULT = None
                for _ in range(3):
                    state = self.q.cycle()
                    if state.state == 7:
                        break
                    self.assertEqual(0, self.h.status().input_state)
                    ready, command = self.h.tick()
                    self.assertEqual((0, 0), (ready, command.kind),
                                     'a refused geometry never mints the observation MOVE')
                    self.h.now += 10_000_000
                    self.h.observe_actual(self.h.scene(2, 2, terrain, beat=True))
                    if self.q.cycle().pending:
                        self.q.assess(0, 1, self.result)
                self.assertEqual(7, self.q.cycle().state)
                self.assertNotEqual(4, self.h.tick()[1].kind)


# Only the TEST141 cases run here; the inherited FULL cases run in their own module.
for _name in [n for n in dir(framing.NativeFullFraming101Tests) if n.startswith('test_')]:
    if not _name.startswith('test_TEST141'):
        setattr(NativeFullShopDirt141Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
