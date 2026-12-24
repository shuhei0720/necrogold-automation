"""TEST167: with gold at the edge of the view the run walks to the wall gap.

FR-167-FAR-GOLD-GAP at the public Controller (TEST166 run 6c71684e): the
first view showed a strip of gold above every cell and a dark gap in the
room's upper wall line, with nothing read above the line.  The run ended on
that view without a route.  The gap is now a passage candidate
(tests/test_native_passage_far_gold167.py), so the existing passage walk
starts: observed floors only, one step per beat, and the gold wall takes the
walk over as soon as it is read in a cell.

Procedural rooms and native clocks; no phone pixels.  A room without any gap
still gets no step and no restart, as TEST092 requires: gold in sight is
never an absent shop.
"""
import ctypes as C
import unittest

from tests import test_native_passage072 as passage
from tests import test_native_unlocalized_passage092 as clipped

CORE = clipped.CORE
LEFT, UP = 1, 3


def gap_room(gap=(-2, -3)):
    """A lit closed room whose wall line has one dark cell; nothing is read outside; gold at the edge."""
    terrain = passage.passage_room(None)
    del terrain.tiles[gap]
    terrain.unlocalized_gold = True
    terrain.gold_peak = 158
    return terrain


class NativePassageFarGoldController167Tests(unittest.TestCase):
    setUpClass = classmethod(clipped.NativeUnlocalizedPassage092Tests.setUpClass.__func__)
    tearDownClass = classmethod(clipped.view.NativeView074Tests.tearDownClass.__func__)
    for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'observe', 'fit_clear',
                  'next_operation', 'next_move', 'resumed', 'after_first_floor', 'independent', 'new_uptime',
                  'scene', 'moved'):
        locals()[_name] = getattr(clipped.NativeUnlocalizedPassage092Tests, _name)
    del _name

    def test_the_first_view_starts_the_walk_instead_of_ending_without_a_route(self):
        for gap, directions in (((-2, -3), (LEFT, UP)), ((-3, -2), (LEFT, UP))):
            with self.subTest(gap=gap):
                self.fresh_engine()
                terrain, _, _ = self.resumed(gap_room(gap))
                self.assertEqual(0, self.tick()[0], 'the first image after the pause is not a walking permission')
                self.after_first_floor(terrain)
                self.assertEqual(0, self.status().reason, 'the gap is a route to try')
                self.assertGreater(self.status().walk_started_ns, 0)
                self.fit_clear(terrain)
                command = self.next_move(terrain)
                self.assertIn(command.direction, directions)
                frame = self.scene(terrain)
                self.assertEqual((2, 0), (frame.gold_state, sum(kind == 2 for kind in frame.tiles)),
                                 'the gold stays in sight and in no cell')
                terrain = self.moved(terrain, command)
                self.assertEqual((1, 1, 0, 0), (self.status().inputs, self.status().moves,
                                                self.status().restarts, self.status().reason))

    def test_the_gold_wall_takes_the_walk_over_when_it_is_read_in_a_cell(self):
        terrain = self.fit_clear(gap_room())
        first = self.next_move(terrain)
        dx, dy = {LEFT: (-1, 0), UP: (0, -1)}[first.direction]
        # After the step the gap is lit and the shop's wall shows behind it.
        mouth = (-2 - dx, -3 - dy)
        reveal = {mouth: 'floor', (mouth[0], mouth[1]-1): 'door',
                  (mouth[0]-1, mouth[1]-1): 'gold', (mouth[0]+1, mouth[1]-1): 'gold'}
        terrain = self.moved(terrain, first, reveal, hint=False)
        following = self.next_move(terrain)
        self.assertEqual((4, 0, 0), (following.kind, self.status().restarts, self.status().reason))
        self.assertGreater(following.id, first.id)
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        self.assertTrue(self.scene(terrain).gold_state == 2 and terrain.gold)

    def test_a_gap_that_reads_as_wall_from_nearby_ends_without_a_route_and_never_restarts(self):
        # The dark cell was an unlit wall: the hypothesis is used up, and gold in sight is still no absent shop.
        steps = {LEFT: (-1, 0), 2: (1, 0), UP: (0, -1), 4: (0, 1)}
        for gap in ((-2, -3), (-3, -2)):
            with self.subTest(gap=gap):
                self.fresh_engine()
                terrain = self.fit_clear(gap_room(gap))
                first = self.next_move(terrain)
                dx, dy = steps[first.direction]
                terrain = self.moved(terrain, first, {(gap[0] - dx, gap[1] - dy): 'dirt'})
                self.assertEqual(0, self.lib.ng2_passage_candidates(C.byref(self.scene(terrain))))
                for _ in range(80):
                    self.now += 100_000_000
                    self.observe(terrain)
                    ready, command = self.tick()
                    self.assertNotEqual(3, command.kind, 'no restart while gold is in sight')
                    if ready and command.kind == 4:
                        terrain = self.moved(terrain, command)
                    if self.status().reason:
                        break
                status = self.status()
                self.assertEqual((12, 0), (status.reason, status.restarts), 'no route: the run ends for the person')
                self.assertLessEqual(status.inputs, 6, 'the walk to the one hypothesis is short and is not repeated')

    def test_a_room_without_a_gap_gets_no_step_and_no_restart(self):
        for case in ('closed', 'no_wall_beside_the_dark_cell'):
            with self.subTest(case=case):
                self.fresh_engine()
                terrain = passage.passage_room(None)
                if case == 'no_wall_beside_the_dark_cell':
                    del terrain.tiles[(-2, -3)]
                    del terrain.tiles[(-1, -3)]
                terrain.unlocalized_gold = True
                terrain.gold_peak = 158
                self.assertEqual(0, self.lib.ng2_passage_candidates(C.byref(self.scene(terrain))))
                terrain, _, _ = self.resumed(terrain)
                self.after_first_floor(terrain)
                for _ in range(60):
                    self.now += 100_000_000
                    self.observe(terrain)
                    ready, command = self.tick()
                    self.assertNotIn(command.kind, (3, 4), 'gold in sight without a gap grants no step and no restart')
                    if ready or self.status().reason:
                        break
                self.assertNotEqual(0, self.status().reason, 'the run ends as before')
                self.assertEqual((0, 0, 0), (self.status().inputs, self.status().moves, self.status().restarts))


if __name__ == '__main__':
    unittest.main()
