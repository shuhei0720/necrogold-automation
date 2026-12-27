"""TEST152: one passage press keeps its target-free identity and its proof.

TEST151 lap 4 (9a0bbc99): on the passage walk an enemy moved the planner's
target from (-1,-1) to (-2,-1). The step stayed one press UP onto observed
FLOOR, yet the refined source proof compared whole decisions and stopped the
run as a changed screen. The vantage rule (reason 8) already lets its remote
target move (TEST072 same_continuous_action, TEST151 same_press); the passage
approach (reason 10) now does the same.

TEST151 lap 1 (bd314a8e): the begin of a refined passage ticket recomputed
the motion from the source anchor to the C-owned scene, which observe had
already computed for the same bytes. That took 4.5 ms on the device and the
input went out after its window. The result is now kept for the exact scene
bytes and direction (TEST176: in the one place that keeps every such result,
view_motion; tests/test_native_motion_once176.py).

Procedural scenes only (the TEST119 refined passage route); passing this file
is not iPhone acceptance.
"""
import ctypes as C
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import unittest

from tests import test_native_controller as native
from tests import test_native_observation072 as observation
from tests import test_native_passage072 as passage
from tests import test_native_passage_source119 as source119
from tests import test_native_recovery as fixture_recovery
from tests.test_native_blocked067 import Decision


RELATION_SHIM = r'''
int test152_same_step(const NG2Decision*a,const NG2Decision*b){return same_step(a,b);}
int test152_same_continuous(const NG2Decision*a,const NG2Decision*b){return same_continuous_action(a,b);}
int test152_memo_new_source(NG2Controller*p,const NG2Scene*a,const NG2Scene*b,const NG2Scene*s,
    int d,NG2Motion*first,NG2Motion*second){
    int r;p->passage_source.anchor=*a;r=view_motion(p,&p->passage_source.anchor,s,d,first);
    create_passage_source(p);p->passage_source.anchor=*b;
    return r*2+view_motion(p,&p->passage_source.anchor,s,d,second);
}
'''


class NativePassagePress152Tests(source119.NativePassageSource119Tests):
    core = source119.CORE
    motion_selection_wrapper = native.NativeControllerTests.motion_selection_wrapper

    def counted(self):
        """Use the motion-counting library (every call still runs the real matcher)."""
        original = self.lib
        self.motion_selection_wrapper()
        for name, function in list(vars(original).items()):
            if name.startswith('ng2_') and getattr(function, 'argtypes', None) is not None:
                replacement = getattr(self.lib, name)
                replacement.argtypes = function.argtypes
                replacement.restype = function.restype
        self.fresh_engine()

    def moved_target(self, refined, direction):
        moved = deepcopy(refined)
        del moved.tiles[(-1, 0)]  # an enemy over the cell the player came from
        before, after = self.choice(refined), self.choice(moved)
        self.assertEqual((before[0], 10, 1), (after[0], after[1], after[4]))
        self.assertNotEqual(before[2:4], after[2:4], 'only the remote target moves')
        self.assertEqual((2, 0, 0), self.direct_motion(refined, moved, direction))
        return moved

    def test_TEST152_a_moved_passage_target_keeps_the_unsent_press(self):
        _before, refined, _changed, _old, new = self.refined_route()
        moved = self.moved_target(refined, new.direction)
        self.now += 2
        self.observe(moved)
        self.assertEqual((0, 1, new.id), (self.status().reason,
            self.status().input_state, self.status().current_command_id))
        self.assertEqual([], [e for e in self.events() if e.command.id == new.id and e.outcome])
        self.ack(new)
        self.now = max(self.now, new.target_ns+80_000_002)
        self.observe(native.translated(moved, new.direction))
        self.assertEqual((0, 2, 2), (self.status().reason,
            self.status().inputs, self.status().moves))

    def test_TEST152_a_changed_press_still_leaves_the_ticket(self):
        _before, refined, changed, _old, new = self.refined_route()
        self.assertNotEqual(self.choice(refined)[0], self.choice(changed)[0])
        self.now += 2
        self.observe(changed)
        self.assertEqual((0, 0, 0), (self.status().reason,
            self.status().input_state, self.status().current_command_id),
            'a new direction is a different press: the ticket retires into the route wait')
        retired = next(e for e in self.events() if e.command.id == new.id)
        self.assertEqual((3, 0), (retired.outcome, retired.begin_ns))

    def test_TEST152_begin_reuses_the_exact_source_comparison(self):
        self.counted()
        _before, refined, _changed, _old, new = self.refined_route()
        self.now = max(self.now, new.not_before_ns)
        self.lib.test_motion_reset()
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, new.id, self.now, 1, 0, 1))
        self.assertEqual(0, self.lib.test_motion_calls(),
            'observe compared this exact scene with the anchor; begin reuses that result')

    def test_TEST152_a_new_scene_is_compared_again(self):
        self.counted()
        _before, refined, _changed, _old, new = self.refined_route()
        later = deepcopy(refined)
        later.signature = bytes(min(255, value+1) for value in refined.signature)
        self.assertEqual((2, 0, 0), self.direct_motion(refined, later, new.direction))
        self.lib.test_motion_reset()
        self.now += 2
        self.observe(later)
        self.assertGreaterEqual(self.lib.test_motion_calls(), 1, 'different bytes are a new comparison')
        self.assertEqual((0, 1), (self.status().reason, self.status().input_state))
        self.lib.test_motion_reset()
        self.now = max(self.now, new.not_before_ns)
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, new.id, self.now, 1, 0, 1))
        self.assertEqual(0, self.lib.test_motion_calls())


for _name in [n for n in dir(source119.NativePassageSource119Tests) if n.startswith('test_')]:
    setattr(NativePassagePress152Tests, _name, None)


class PassagePressRelation152Tests(unittest.TestCase):
    """same_step, the relation every re-check of an unsent passage press uses,
    the continuous SAME relation, and the kept source comparison."""

    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='passage-press152-')
        directory = Path(cls.source_directory.name)
        for path in fixture_recovery.CORE.glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        with (directory / 'NG2Controller.c').open('a') as output:
            output.write('\n' + RELATION_SHIM)
        previous = fixture_recovery.CORE
        try:
            fixture_recovery.CORE = directory
            fixture_recovery.NativeRecoveryTests.setUpClass.__func__(cls)
        finally:
            fixture_recovery.CORE = previous
        cls.lib.test152_same_step.argtypes = [C.POINTER(Decision)] * 2
        cls.lib.test152_same_continuous.argtypes = [C.POINTER(Decision)] * 2
        scene, motion = C.POINTER(native.Scene), C.POINTER(observation.Motion)
        cls.lib.ng2_motion.argtypes = [scene, scene, C.c_int, motion]
        cls.lib.test152_memo_new_source.argtypes = [C.c_void_p, scene, scene, scene, C.c_int,
                                                     motion, motion]

    @classmethod
    def tearDownClass(cls):
        fixture_recovery.NativeRecoveryTests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()

    def same(self, a, b):
        return self.lib.test152_same_step(C.byref(Decision(*a)), C.byref(Decision(*b)))

    def continuous(self, a, b):
        return self.lib.test152_same_continuous(C.byref(Decision(*a)), C.byref(Decision(*b)))

    def frame(self, terrain):
        self.now = native.SECOND + 100_000_000
        return native.NativeControllerTests.scene(self, 2, 1, terrain, beat=True)

    def test_TEST152_same_step_relation(self):
        floor, dirt = 1, 4
        approach = (3, 10, 0, -3, floor)
        self.assertEqual((1, 1), (self.same(approach, (3, 10, -2, -1, floor)),
                                  self.same((3, 10, -2, -1, floor), approach)),
                         'a passage approach onto FLOOR may follow its moving target')
        self.assertEqual(0, self.same(approach, (1, 10, 0, -3, floor)), 'another direction')
        self.assertEqual(0, self.same(approach, (3, 8, 0, -3, floor)), 'another route rule')
        self.assertEqual(0, self.same((3, 8, 0, -3, floor), (3, 8, 0, -2, floor)),
                         'only the passage approach drops its target here')
        self.assertEqual(0, self.same((3, 10, 0, -3, dirt), (3, 10, 0, -2, dirt)), 'not onto FLOOR')
        self.assertEqual(0, self.same(approach, (3, 10, 0, -2, dirt)), 'another material')
        for decision in (approach, (3, 8, 0, -3, floor), (1, 6, -2, 0, dirt), (2, 5, 1, 0, floor)):
            self.assertEqual(1, self.same(decision, decision), 'an identical decision')

    def test_TEST152_a_new_passage_source_forgets_the_kept_comparison(self):
        # Review P2-1: the kept comparison belongs to one anchor. A new
        # passage source (another anchor) asks again about the same bytes.
        engine = self.lib.ng2_controller_create(native.SECOND)
        self.assertTrue(engine)
        self.addCleanup(self.lib.ng2_controller_destroy, engine)
        room = passage.passage_room((-3, 0))
        anchor = self.frame(room)
        later = self.frame(native.translated(room, 1))
        first, second, direct = (observation.Motion() for _ in range(3))
        self.assertEqual(1, self.lib.ng2_motion(C.byref(later), C.byref(later), 1, C.byref(direct)))
        self.assertEqual((2, 0, 0), (direct.kind, direct.dx, direct.dy))
        self.assertEqual(3, self.lib.test152_memo_new_source(engine, C.byref(anchor), C.byref(later),
            C.byref(later), 1, C.byref(first), C.byref(second)))
        self.assertNotEqual((2, 0, 0), (first.kind, first.dx, first.dy),
            'the first anchor sees the player moved')
        self.assertEqual((2, 0, 0), (second.kind, second.dx, second.dy),
            'the new anchor is the same image: the comparison is made again')

    def test_TEST152_same_continuous_action_relation(self):
        # Review P2-1: the continuous SAME relation keeps one passage press.
        floor, dirt = 1, 4
        approach = (3, 10, 0, -3, floor)
        self.assertEqual(1, self.continuous(approach, (3, 10, -2, -1, floor)),
                         'a passage approach onto FLOOR may follow its moving target')
        self.assertEqual(1, self.continuous((3, 8, 0, -3, floor), (3, 8, -2, -1, floor)),
                         'the vantage step (TEST072) as before')
        self.assertEqual(0, self.continuous(approach, (1, 10, 0, -3, floor)), 'another direction')
        self.assertEqual(0, self.continuous((3, 10, 0, -3, dirt), (3, 10, 0, -2, dirt)), 'not onto FLOOR')
        self.assertEqual(0, self.continuous((3, 6, 0, -3, floor), (3, 6, 0, -2, floor)),
                         'other rules keep their target')


if __name__ == '__main__':
    unittest.main()
