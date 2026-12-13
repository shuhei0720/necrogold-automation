"""TEST148 stops in a still hold, through public C callbacks and procedural Scenes.

Received TEST147 run d4dade50 (2nd loop, build 5032): the player stood below
an opened UP shop door with the goods row at the top edge (PARTIAL). Against
the classified anchor (capture 159), capture 162 read the GOLD-shielded
diagonal (1,-2) FLOOR->DIRT and the far cell (-1,2) FLOOR->DIRT. The static
relation keeps the shielded diagonal but not a far FLOOR->DIRT; the
re-classification of a far change refused because the shielded diagonal lies
near the step. Each relation covered one difference, so the hold stopped with
SCREEN (call 1583). A cell the static relation keeps is no reason to refuse
the new classification that the far change asks for.

The procedural opening below is TEST097's (UP entrance, GOLD bracket at
(+-1,-1), shield at (side,-2)). These responses are not device frames.
"""
from copy import deepcopy
import unittest

from tests import test_native_partial_entry097 as entry


class NativeRebindComposition148Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry.NativePartialEntry097Tests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        entry.NativePartialEntry097Tests.tearDownClass()

    def setUp(self):
        self.p = entry.NativePartialEntry097Tests(methodName='runTest')
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.h, self.q = self.p.h, self.p.q

    FAR = (-1, 2)

    def pending(self, side, extra=None):
        terrain, opening = self.p.pending(direction=3, side=side, initial='floor',
                                          extra={self.FAR: 'floor', **(extra or {})})
        self.assertEqual('floor', terrain.tiles[self.p.shield])
        self.assertNotIn(self.FAR, terrain.protected)
        return terrain, opening

    def device_pair(self, terrain):
        """As capture 162 against 159: the shield and one far cell read DIRT."""
        latest = deepcopy(terrain)
        latest.tiles[self.p.shield] = 'dirt'
        latest.tiles[self.FAR] = 'dirt'
        return latest

    def test_shielded_diagonal_with_a_far_change_is_classified_again_not_stopped(self):
        for side in (-1, 1):
            with self.subTest(side=side):
                self.setUp()
                terrain, _ = self.pending(side)
                original = self.q.cycle()
                before = self.h.status()
                self.p.observe(self.device_pair(terrain))
                current, status = self.q.cycle(), self.h.status()
                self.assertEqual((0, 0), (status.terminal, status.reason == 17),
                                 'the reading flicker of a still view is not a screen change')
                self.assertEqual((original.job_id + 1, self.h.number, 1),
                                 (current.job_id, current.capture_id, current.pending),
                                 'the far change binds a new classification of the latest image')
                self.assertEqual(original.continuation_deadline_ns, current.continuation_deadline_ns,
                                 'the new classification keeps the original horizon')
                self.assertEqual((before.inputs, before.moves), (status.inputs, status.moves))
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind in (3, 4),
                                 'a new classification grants no input before its result')

    def test_near_changes_the_static_relation_refuses_still_refuse_the_new_classification(self):
        cases = (('near_floor', (1, 0), 'floor', 'dirt'),
                 ('next_floor', (0, -1), None, 'dirt'),
                 ('near_unknown', (-1, 0), None, 'dirt'))
        for name, point, old, new in cases:
            with self.subTest(case=name):
                self.setUp()
                terrain, _ = self.pending(1, {point: old} if old else None)
                self.assertNotEqual(new, terrain.tiles.get(point))
                latest = self.device_pair(terrain)
                latest.tiles[point] = new
                self.p.observe(latest)
                self.p.rejected()

    def test_the_shield_needs_its_gold_and_the_goods_stay_exact(self):
        for fault in ('gold', 'item', 'protection'):
            with self.subTest(fault=fault):
                self.setUp()
                terrain, _ = self.pending(1)
                latest = self.device_pair(terrain)
                if fault == 'gold':
                    latest.tiles[(1, -1)] = 'stone'
                elif fault == 'item':
                    latest.tiles[(8, 3)] = 'item'
                else:
                    latest.protected.add(self.FAR)
                self.p.observe(latest)
                self.p.rejected()


if __name__ == '__main__':
    unittest.main()
