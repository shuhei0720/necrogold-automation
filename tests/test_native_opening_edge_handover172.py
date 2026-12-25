"""TEST172 (TEST171 bb2cc578): the step into a just-opened door keeps its conditions when it is handed over.

On the device the shop lay to the left.  The door opened, and from outside the
door the three goods and their prices were in view, but the right half of the
shop was still dark (one SHOP sign only), so the goods judgement could not
prove the row and answered "unknown".  The torch on the shop's far wall was
read as a single good at the left edge (cx 195): its search margin starts at
135, outside the central viewport, while its picture lies inside.

FR-109 (TEST109) already lets exactly this view step into the doorway: at a
direct opening, a single good whose margin is cut by the edge may stay, since
the step moves every visible pixel toward the centre.  During a campaign the
next still picture is first judged once more (TEST118's second reading) and
the step is handed over to that reading (TEST124).  The hand-over repeated the
shape test of the step without the direct opening's edge allowance, withdrew
the step, and the run ended undecided at the open door.

Rule: the handed-over step is tested with the conditions it was granted
under.  One shape test serves the grant and the hand-over, and the grant
records whether it came from a direct opening.  Nothing else changes: a row
or a single good outside the allowance, anything positive, an empty second
reading, and the step granted after an entry (no direct opening) are refused
as before.

The opening is TEST108's generated direct opening with TEST109's edge good,
on the product controller in campaign mode.  These are not device frames.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_current_view114 as current
from tests import test_native_cycle094 as cycle
from tests import test_native_full_halo_data122 as halo
from tests import test_native_irregular110 as irregular
from tests import test_native_open_edge109 as edge
from tests import test_native_open_full108 as opened

OBSERVE_MORE, HELD = 3, 7


class NativeOpeningEdgeHandover172Tests(unittest.TestCase):
    rotate = staticmethod(opened.NativeOpenFull108Tests.rotate)
    result = staticmethod(edge.NativeOpenEdge109Tests.result)
    start_worker = halo.NativeFullHaloData122Tests.start_worker
    commit = halo.NativeFullHaloData122Tests.commit

    @classmethod
    def setUpClass(cls):
        cycle.NativeCycle094Tests.setUpClass()  # the product controller, without a layer
        cls.lib = lib = cycle.NativeCycle094Tests.lib
        lib.ng2_controller_observe_at.argtypes = [*lib.ng2_controller_observe.argtypes, C.c_uint64]
        # The default c_int restype would cut a heap pointer above 4 GB.
        lib.ng2_controller_create_cycle.argtypes = [C.c_uint64]
        lib.ng2_controller_create_cycle.restype = C.c_void_p
        lib.ng2_controller_enable_irregular.argtypes = [C.c_void_p]
        lib.ng2_controller_enable_restart_yield.argtypes = [C.c_void_p]
        lib.ng2_controller_observe_irregular_at.argtypes = [
            C.c_void_p, C.POINTER(native.Scene), C.POINTER(irregular.Observation)] + [C.c_uint64]*4 + [
            C.c_int32, C.c_uint64]
        lib.ng2_controller_observe_irregular_at.restype = None

    @classmethod
    def tearDownClass(cls):
        cycle.NativeCycle094Tests.tearDownClass()

    def setUp(self):
        self.p = current.current_view_fixture(self.lib)  # a campaign: the second reading is on
        self.addCleanup(self.p.doCleanups)
        self.q = cycle.NativeCycle094Tests(methodName='runTest')
        self.q.lib = self.lib

    def judge(self, direction, *changes):
        value = cycle.Result(abi=1, size=C.sizeof(cycle.Result), outcome=0, coverage=1,
                             selected_row=-1, selected_partial=-1)
        self.result(value, direction)
        for change in changes:
            if change:
                change(value)
        self.commit(value)
        return self.q.cycle()

    def opening(self, direction=1, mutate=None):
        """TEST108's direct opening in a campaign: one step toward the door, the door opened,
        the row in full view in the opening's own response, judged unknown with TEST109's edge good."""
        h = self.h = self.q.h = self.p.harness()
        tiles = {(x, y): 'floor' for x in range(-6, 1) for y in range(-2, 3)}
        tiles.update({(-1, 0): 'door', (-1, -1): 'gold', (-1, 1): 'gold',
                      (-7, -2): 'gold', (-7, -1): 'gold', (-7, 0): 'gold', (-7, 1): 'gold', (-7, 2): 'gold',
                      (-8, -2): 'stone', (5, 2): 'stone', (8, 3): 'stone'})
        dx, dy = native.DIRS[direction]
        initial = {tuple(a+b for a, b in zip(self.rotate(direction, p), (dx, dy))): kind
                   for p, kind in tiles.items()}
        initial[(0, 0)] = 'floor'
        terrain = native.textured(initial)
        h.fit(terrain)
        first = h.next_move(terrain)
        self.assertEqual(direction, first.direction)
        h.ack(first)
        terrain = native.translated(terrain, direction)
        h.observed_result(first, terrain)
        opening = h.next_move(terrain)
        self.assertEqual(direction, opening.direction)
        h.ack(opening)
        source = deepcopy(terrain)
        source.tiles[(dx, dy)] = 'floor'
        source.goods = 'visible'
        source.protected.clear()
        for x, y in ([(-5, 1), (-4, 1), (-3, 1)] if direction == 1 else [(0, -2), (1, -2), (2, -2)]):
            source.tiles[(x, y)] = 'item'
            source.protected.update((x+a, y+b) for a, b in ((0, 0), *native.DIRS.values()))
        h.now = max(h.now+2, opening.target_ns+100_000_000)
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        event = h.events()[-1]
        self.assertEqual((opening.id, 2, 3, 0, 0), (event.command.id, event.outcome, event.motion, event.dx, event.dy),
                         'the source is the acknowledged opening itself, with no entry step yet')
        self.assertEqual((1, 0), (h.status().goods, self.q.cycle().capture_id),
                         'the opening\'s own response binds no goods (TEST155)')
        h.now += 40_000_000
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        self.assertNotEqual(0, self.q.cycle().capture_id, 'the next still picture is judged')
        return source, opening, self.judge(direction, mutate)

    def second_reading(self, direction=1, again=None):
        """The step is granted, the next still picture is bound for a second reading, and that
        reading is judged."""
        source, opening, granted = self.opening(direction)
        self.assertEqual((OBSERVE_MORE, 0, 1, 0, 0),
                         (granted.state, granted.partial, granted.full_seen, granted.completed_shops,
                          granted.candidate_latched), 'TEST109 grants the step at the direct opening')
        self.h.now += 40_000_000
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, source, beat=True)))
        bound = self.q.cycle()
        self.assertEqual((granted.job_id+1, 1, granted.prefix), (bound.job_id, bound.pending, bound.prefix),
                         'in a campaign the next still picture is read once more before the step')
        self.assertGreater(bound.capture_id, granted.capture_id)
        return source, opening, granted, self.judge(direction, again)

    def test_bb2cc578_the_handed_over_step_keeps_the_direct_openings_edge_allowance(self):
        for direction in (1,):  # as on the device; see test_a_rightward_opening_...
            with self.subTest(direction=direction):
                self.setUp()
                source, opening, granted, judged = self.second_reading(direction)
                self.assertEqual((OBSERVE_MORE, 0, 1, 0, 0),
                                 (judged.state, judged.outcome, judged.coverage, judged.completed_shops,
                                  judged.candidate_latched),
                                 'the second unknown reading leaves the granted step: undecided, not a counted shop')
                self.assertEqual((0, 0), (self.h.status().input_state, self.h.tick()[0]),
                                 'the reading alone sends nothing')
                # TEST124: two new still pictures of the handed-over view, then the step.
                self.h.now += 40_000_000
                self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, source, beat=True)))
                self.assertEqual(0, self.h.tick()[0], 'one still picture is not yet the step')
                self.h.now += 40_000_000
                self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, source, beat=True)))
                command = self.h.next_move(source)
                self.assertEqual((4, opening.direction), (command.kind, command.direction),
                                 'the step into the opened door on the next still picture')
                self.assertGreater(command.id, opening.id)
                self.assertGreater(command.source_capture_id, judged.capture_id)
                self.assertEqual((0, 0, 0), (self.h.status().restarts, self.q.cycle().completed_shops,
                                             self.q.cycle().candidate_latched))

    def test_a_rightward_opening_of_this_generator_takes_no_second_reading(self):
        # TEST108's rightward opening is the leftward one turned by a half turn: its row is
        # not the shop row the campaign's second reading asks for, so the step is released
        # at once, as TEST109 tests on its own, and no hand-over takes place.
        source, opening, granted = self.opening(2)
        self.assertEqual(OBSERVE_MORE, granted.state)
        self.h.now += 40_000_000
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, source, beat=True)))
        self.assertEqual((granted.job_id, 0), (self.q.cycle().job_id, self.q.cycle().pending))

    def test_outside_the_allowance_the_second_reading_ends_the_view_as_before(self):
        cases = {
            'a single good wholly outside': lambda value: setattr(value.partial[0], 'cx', 150),
            'a row past the edge': lambda value: setattr(value.rows[0], 'left', 240),
            'nothing read': lambda value: (setattr(value, 'row_count', 0), setattr(value, 'partial_count', 0)),
            # The allowance was granted to a row with an edge good beside it; the edge good alone
            # is not what the step was granted for (review of TEST172).
            'the edge good without the row': lambda value: (setattr(value, 'row_count', 0),
                                                              setattr(value, 'selected_row', -1)),
            'a positive icon': lambda value: setattr(value.partial[0], 'icon_upper_bound', .80),
        }
        for name, again in cases.items():
            with self.subTest(case=name):
                self.setUp()
                source, opening, granted, judged = self.second_reading(again=again)
                self.assertNotEqual(OBSERVE_MORE, judged.state, 'no step survives this second reading')
                ready, command = self.h.tick()
                self.assertFalse(ready and command.kind == 4, 'no step is sent')
                self.assertEqual(0, self.h.status().restarts)


if __name__ == '__main__':
    unittest.main()
