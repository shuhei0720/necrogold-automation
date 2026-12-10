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
        return value

    def test_TEST141_unlit_shop_floor_read_as_dirt_takes_one_observation_move(self):
        source, _, old, state, moves, command = self.moved()
        self.assertEqual((4, 1), (command.kind, command.direction),
                         'the observation step enters the shop on the door row')
        self.assertEqual('dirt', source.tiles[(-1, 0)])
        self.assertEqual(moves + 1, self.h.status().moves)
        self.assertLessEqual(self.q.cycle().continuation_deadline_ns,
                             state.continuation_deadline_ns)

    def test_TEST141_changed_destination_material_still_refuses_the_ticket(self):
        source, _, _, _ = self.admitted()
        latest = framing.deepcopy(source)
        latest.tiles[(-1, 0)] = 'stone'
        self.h.now += 10_000_000
        self.h.observe_actual(self.h.scene(2, 2, latest, beat=True))
        self.assertNotEqual(4, self.h.tick()[1].kind)

    def test_TEST141_protection_unknown_stone_open_row_bracket_and_far_item_are_refused(self):
        for fault in ('protected_dirt', 'stone_on_row', 'unknown_on_row', 'open_row',
                      'no_lower_bracket', 'item_beyond_wall'):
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
