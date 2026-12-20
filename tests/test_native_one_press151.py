"""TEST151: a route step is one key press, kept through a still frame.

TEST150 lap 1 (e515eca8, call 2397) and lap 2 (c557279e, call 2051) stopped
with `screen` on the way, after three steps, while a LEFT ticket waited for
its beat.  The cell to the left held a dark object on the floor whose
reading went back and forth between FLOOR and DIRT.  In e515eca8 the level's
ground memory (TEST144) already took the cell as FLOOR, so the chooser asked
for a walk onto it while the Scene read DIRT; the next frame differed only in
three far cells.  In c557279e the chooser asked for a dig (reason 6, the cell
read DIRT) and the next frame read the cell FLOOR.  Before the send, the
quiet gate kept only a walk whose destination read FLOOR in both frames
(TEST072) or a dig right before a closed gold door (TEST079).  The
revalidation then needs a FLOOR destination in both frames (safe_step), so
both runs stopped.

General rule (one press): walking onto FLOOR and digging DIRT toward the same
target are the same press of the same key; the actual displacement after the
ACK tells which happened (TEST079 counts the dig, a walk is a move).  A route
step outside an entrance (reasons 6, 7 and 8, onto FLOOR or DIRT) keeps its
ticket through any frame the TEST149 still-view cell rule calls still, its
destination reading FLOOR or DIRT in either frame, when the chooser makes the
same press from both frames (same direction and target; reasons 6 and 7
differ only in that material; reason 8's remote vantage may move, as in
same_continuous_action) and the motion is BLOCKED with no shift.  It replaces
the TEST072 vantage walk and the TEST079 dig.

Procedural Scenes through the public C callbacks (and one private shim of
the press relation); not a replay of the phone runs and not phone acceptance.
"""
import ctypes as C
from copy import deepcopy
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tests import test_native_controller as fixture
from tests import test_native_recovery as mechanics
from tests import test_native_dirt_ticket079 as dirt079
from tests import test_native_ground_memory144 as ground144
from tests import test_native_observation072 as observation


BASELINE = 'NECRO_TEST151_BASELINE_CONTROLLER'
SHIM = r'''
int test151_same_press(const NG2Decision*a,const NG2Decision*b){return same_press(a,b);}
void test151_shift_command_target(NG2Controller*p,int32_t dx){p->command_choice.target_x+=dx;}
'''


def gate_corridor(second_gate=None):
    """The continuous_walk corridor (its gate 8 cells LEFT), with a second
    gate below the corridor or a gate to the RIGHT behind a STONE."""
    tiles = {**{(x, 0): 'floor' for x in range(-7, 1)}, (-8, 0): 'door', (-8, -1): 'gold', (-8, 1): 'gold',
             (-4, -2): 'stone', (5, 1): 'stone'}
    if second_gate == 'below':
        tiles.pop((-4, -2))
        tiles.update({(-5, 1): 'floor', (-5, 2): 'floor', (-5, 3): 'door', (-6, 3): 'gold', (-4, 3): 'gold'})
    elif second_gate == 'right':
        tiles.pop((-4, -2)); tiles.pop((5, 1))
        tiles.update({(1, 0): 'floor', (2, 0): 'floor', (3, 0): 'floor', (4, 0): 'stone',
                      (5, 0): 'door', (5, -1): 'gold', (5, 1): 'gold'})
    return fixture.textured(tiles)


class _Core151:
    """The TEST079 dig fixture on this core (or on a baseline controller)."""

    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='one-press151-')
        directory = Path(cls.source_directory.name)
        for path in mechanics.CORE.glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        controller = directory / 'NG2Controller.c'
        cls.baseline = os.environ.get(BASELINE)
        if cls.baseline:
            shutil.copyfile(cls.baseline, controller)
        else:
            with controller.open('a') as output:
                output.write('\n' + SHIM)
        previous = mechanics.CORE
        try:
            mechanics.CORE = directory
            mechanics.NativeRecoveryTests.setUpClass.__func__(cls)
        finally:
            mechanics.CORE = previous
        cls.lib.ng2_choose.argtypes = [C.POINTER(fixture.Scene), C.c_int32, C.c_int32,
            C.POINTER(C.c_uint16), C.c_size_t, C.POINTER(observation.Entrance),
            C.POINTER(observation.Decision)]
        cls.lib.ng2_motion.argtypes = [C.POINTER(fixture.Scene), C.POINTER(fixture.Scene),
            C.c_int32, C.POINTER(observation.Motion)]
        if not cls.baseline:
            cls.lib.test151_same_press.argtypes = [C.POINTER(observation.Decision)] * 2
            cls.lib.test151_shift_command_target.argtypes = [C.c_void_p, C.c_int32]

    @classmethod
    def tearDownClass(cls):
        mechanics.NativeRecoveryTests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()

    T = dirt079.NativeDirtTicket079Tests
    setUp = T.setUp
    scene = T.scene
    observe = T.observe
    observe_actual = T.observe_actual
    tick = T.tick
    status = T.status
    events = T.events
    scene_details = T.scene_details
    motion_wait = T.motion_wait
    motion_references = T.motion_references
    recovery = T.recovery
    ack = T.ack
    fit = T.fit
    next_move = T.next_move
    fresh_engine = T.fresh_engine
    observed_result = T.observed_result
    publish_procedural_candidate = T.publish_procedural_candidate
    preparation_epoch = T.preparation_epoch
    choice = T.choice
    motion = T.motion
    credit = T.credit
    armed = T.armed
    drift = T.drift
    preserve = T.preserve
    del T

    def kept(self, command):
        return (self.status().reason, self.status().input_state,
                self.status().current_command_id) == (0, 1, command.id)

    def refused(self, command):
        """The changed frame does not keep the ticket, and it is never sent."""
        self.assertFalse(self.kept(command))
        self.assertEqual(0, self.lib.ng2_controller_begin(
            self.engine, command.id, command.not_before_ns, 1, 0, 1))


class OnePress151Tests(_Core151, unittest.TestCase):
    def test_a_dig_toward_any_gate_keeps_its_press_through_far_readings(self):
        # The TEST079 dig right before a closed gold door is one case of the
        # rule; a gate further away (the dig is the first of two steps) and
        # an opened gate (gold on both sides of a floor) are others.  These
        # two were TEST079's own limits (its unit test refused them).
        for config in ('distant_gate', 'opened_gate'):
            for direction in (1, 2, 3, 4):
                with self.subTest(config=config, direction=direction):
                    self.fresh_engine()
                    terrain, command = self.armed(direction, distant_gate=config == 'distant_gate',
                                                  gate_kind='floor' if config == 'opened_gate' else 'door')
                    changed = self.drift(terrain)
                    self.preserve(terrain, changed, command)
                    old = self.status()
                    self.ack(command)
                    self.assertEqual(command.not_before_ns, self.events()[-1].begin_ns)
                    opened = deepcopy(changed); opened.tiles[fixture.DIRS[direction]] = 'floor'
                    self.observed_result(command, opened)
                    self.assertEqual((0, old.inputs + 1, old.moves, 1, old.x, old.y),
                        (self.status().reason, self.status().inputs, self.status().moves,
                         self.status().terrain_changes, self.status().x, self.status().y))

    def test_a_dig_whose_cell_then_reads_floor_is_the_same_press(self):
        # c557279e: the chooser asked for a dig (reason 6), the next frame
        # read the cell FLOOR (reason 7 toward the same target).  Pressed,
        # the key walks onto the cell if it is a floor (the move is counted)
        # or digs it if it is a wall (the opening is counted, TEST079).
        for direction in (1, 2, 3, 4):
            for far, result in ((False, 'moved'), (True, 'moved'), (True, 'dug')):
                with self.subTest(direction=direction, far=far, result=result):
                    self.fresh_engine()
                    terrain, command = self.armed(direction)
                    dx, dy = fixture.DIRS[direction]
                    changed = self.drift(terrain) if far else deepcopy(terrain)
                    changed.tiles[(dx, dy)] = 'floor'
                    self.assertEqual((direction, 6, dx, dy, 4), self.choice(terrain))
                    self.assertEqual((direction, 7, dx, dy, 1), self.choice(changed))
                    # The camera stays; the motion relation names the
                    # destination's DIRT->FLOOR an opening, which before any
                    # input can only be a reading.
                    self.assertEqual((4, 0, 0), self.motion(terrain, changed, direction))
                    old = self.status()
                    self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                    self.assertTrue(self.kept(command), 'the same press keeps its ticket')
                    self.ack(command)
                    self.assertEqual(command.not_before_ns, self.events()[-1].begin_ns)
                    if result == 'moved':
                        self.observed_result(command, fixture.translated(changed, direction))
                        expected = (0, old.inputs + 1, old.moves + 1, 0, old.x + dx, old.y + dy)
                    else:
                        self.observed_result(command, changed)   # the DIRT of the source frame is open
                        expected = (0, old.inputs + 1, old.moves, 1, old.x, old.y)
                    self.assertEqual(expected,
                        (self.status().reason, self.status().inputs, self.status().moves,
                         self.status().terrain_changes, self.status().x, self.status().y))

    def test_a_walk_whose_cell_then_reads_dirt_is_the_same_press(self):
        # The other way round (e515eca8's reading): a walk toward the gate
        # (reason 7), the next frame reads the cell DIRT (reason 6).  The cell
        # is the floor of the source frame: pressed, the key walks onto it.
        for direction in (1, 2, 3, 4):
            with self.subTest(direction=direction):
                self.fresh_engine()
                terrain, command = self.armed(direction, target_kind='floor')
                dx, dy = fixture.DIRS[direction]
                changed = self.drift(terrain); changed.tiles[(dx, dy)] = 'dirt'
                self.assertEqual((direction, 7, dx, dy, 1), self.choice(terrain))
                self.assertEqual((direction, 6, dx, dy, 4), self.choice(changed))
                old = self.status()
                self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                self.assertTrue(self.kept(command), 'the same press keeps its ticket')
                self.ack(command)
                self.observed_result(command, fixture.translated(changed, direction))
                self.assertEqual((0, old.inputs + 1, old.moves + 1, 0, old.x + dx, old.y + dy),
                    (self.status().reason, self.status().inputs, self.status().moves,
                     self.status().terrain_changes, self.status().x, self.status().y))

    def test_the_destination_reading_anything_else_is_a_change(self):
        # Only FLOOR and DIRT are the same press.  A STONE, an UNKNOWN or a
        # DOOR in the destination, any change of another cell of the
        # player's or the destination's 3x3, a protected cell's structure and
        # GOLD stay changes (the still-view rule), as for TEST079.  TEST160
        # (FR-159-ITEM-NEIGHBOUR): the remote protected cell beside an ITEM
        # (armed's (8,2) and (9,2)) may read another terrain (it was DIRT here
        # before TEST160);
        # its DOOR is still a change (test_native_still_neighbour160 keeps
        # the press through its DIRT).
        cases = ('stone', 'unknown', 'door', 'near_player', 'near_destination', 'protected', 'gold')
        for target_kind in ('dirt', 'floor'):
            for case in cases:
                with self.subTest(target_kind=target_kind, case=case):
                    self.fresh_engine()
                    terrain, command = self.armed(3, target_kind=target_kind, protected_remote=True)
                    changed = self.drift(terrain)
                    if case == 'unknown': changed.tiles.pop((0, -1), None)
                    elif case in ('stone', 'door'): changed.tiles[(0, -1)] = case
                    elif case == 'near_player': changed.tiles[(1, 1)] = 'dirt'
                    elif case == 'near_destination':
                        changed.tiles[(1, -1)] = 'floor' if terrain.tiles.get((1, -1)) == 'dirt' else 'dirt'
                    elif case == 'protected':
                        point = next(p for p in terrain.protected)
                        changed.tiles[point] = 'door'
                    elif case == 'gold': changed.tiles[(8, -3)] = 'gold'
                    changed.gold = {p for p, kind in changed.tiles.items() if kind == 'gold'}
                    self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                    self.refused(command)

    def test_a_moved_view_is_not_kept(self):
        # A shifted camera (motion other than BLOCKED zero) is never a still
        # frame, with the destination read FLOOR or DIRT.
        for latest in ('dirt', 'floor'):
            for amount in (8, 9):
                with self.subTest(latest=latest, amount=amount):
                    self.fresh_engine()
                    terrain, command = self.armed(3)
                    changed = self.drift(terrain); changed.tiles[(0, -1)] = latest
                    changed.signature = fixture.translated(terrain, 3, amount).signature
                    self.assertNotEqual((2, 0, 0), self.motion(terrain, changed, 3))
                    self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                    self.refused(command)

    def test_a_still_frame_that_changes_the_press_is_not_kept(self):
        # Review P1-2: the gate compares the chooser's press on both frames
        # (same_press), not only the cells.  Each far STONE reading below is
        # a still frame with a blocked, unshifted camera, yet the chooser
        # then picks another gate target, another route rule, or another
        # direction: the ticket is not kept and is never sent.
        cases = (('target', 'below', 2, (-4, 0), (1, 7, -5, 0, 1), (1, 7, -3, 2, 1)),
                 ('route_rule', None, 2, (-4, 0), (1, 7, -5, 0, 1), (1, 8, -3, 0, 1)),
                 ('direction', 'right', 1, (-6, 0), (1, 7, -6, 0, 1), (2, 8, 4, 0, 1)))
        for name, gate, moves, cell, before, after in cases:
            with self.subTest(name=name):
                self.fresh_engine()
                terrain, command = fixture.NativeControllerTests.continuous_walk(
                    self, moves=moves, terrain=gate_corridor(gate))
                changed = deepcopy(terrain); changed.tiles[cell] = 'stone'
                self.assertEqual(before, self.choice(terrain))
                self.assertEqual(after, self.choice(changed))
                self.assertEqual((2, 0, 0), self.motion(terrain, changed, command.direction))
                self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                self.refused(command)

    def test_the_press_is_compared_with_the_ticket_too(self):
        # Review P1-2: the gate compares the press re-chosen from the source
        # frame with the ticket's own decision (command_choice) as well as
        # with the latest frame's.  A ticket whose stored gate target differs
        # from the source frame's choice (a fixed state, as in the TEST150
        # isolation tests) is not kept through a far reading; unchanged, the
        # same frame keeps it.
        if self.baseline:
            self.skipTest('the shim is new in TEST151 (baseline controller)')
        for direction in (1, 2, 3, 4):
            for shifted in (False, True):
                with self.subTest(direction=direction, shifted=shifted):
                    self.fresh_engine()
                    terrain, command = self.armed(direction, target_kind='floor')
                    changed = self.drift(terrain)
                    if not shifted:
                        self.preserve(terrain, changed, command)
                        continue
                    self.lib.test151_shift_command_target(self.engine, 1)
                    self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                    self.refused(command)

    def test_a_near_reading_still_reissues_the_same_press(self):
        # The keep is for still frames only.  A reading next to the player is
        # not still (TEST149), so that frame goes to the revalidation, which
        # reissues the same press (SAME) as before TEST151.
        for cell, kind in (((1, 1), 'stone'), ((1, -1), 'stone'), ((-1, 1), 'stone'), ((0, 1), 'stone'),
                           ((1, 1), 'dirt')):
            with self.subTest(cell=cell, kind=kind):
                self.fresh_engine()
                terrain, command = fixture.NativeControllerTests.continuous_walk(self)
                changed = deepcopy(terrain); changed.tiles[cell] = kind
                self.assertEqual(self.choice(terrain), self.choice(changed))
                self.assertEqual((2, 0, 0), self.motion(terrain, changed, command.direction))
                self.now += 2; self.observe_actual(self.scene(2, 2, changed, beat=True))
                self.assertFalse(self.kept(command))
                ready, new = self.tick()
                self.assertEqual((1, 4, command.direction), (ready, new.kind, new.direction))
                self.assertNotEqual(command.id, new.id)
                self.assertEqual([2], [row.validation for row in self.scene_details()])

    def test_same_press_relation(self):
        if self.baseline:
            self.skipTest('the relation is new in TEST151 (baseline controller)')
        D = observation.Decision

        def press(direction, reason, tx, ty, obstacle):
            return D(direction, reason, tx, ty, obstacle)

        def same(a, b):
            return self.lib.test151_same_press(C.byref(a), C.byref(b))

        walk, dig = press(1, 7, -2, 0, 1), press(1, 6, -2, 0, 4)
        self.assertEqual((1, 1, 1, 1), (same(walk, dig), same(dig, walk), same(walk, walk), same(dig, dig)))
        self.assertEqual(0, same(walk, press(2, 7, -2, 0, 1)), 'another direction')
        self.assertEqual(0, same(walk, press(1, 7, -3, 0, 1)), 'another gate target')
        self.assertEqual(0, same(walk, press(1, 8, -2, 0, 1)), 'another route rule')
        for obstacle in (0, 2, 3, 5, 6):
            self.assertEqual(0, same(walk, press(1, 7, -2, 0, obstacle)), 'material %d' % obstacle)
        self.assertEqual(0, same(press(1, 5, -1, 0, 1), press(1, 5, -1, 0, 1)), 'an entrance step')
        vantage = press(3, 8, 2, -4, 1)
        self.assertEqual(1, same(vantage, press(3, 8, -1, -4, 1)), 'the vantage may move (TEST072)')
        self.assertEqual(0, same(vantage, press(1, 8, 2, -4, 1)))


class OnePressGround151Tests(unittest.TestCase):
    """e515eca8: the level's confirmed floor reads DIRT under the ticket."""

    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='one-press-ground151-')
        directory = Path(cls.source_directory.name)
        for path in fixture.CORE.glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        if os.environ.get(BASELINE):
            shutil.copyfile(os.environ[BASELINE], directory / 'NG2Controller.c')
        previous = fixture.CORE
        try:
            fixture.CORE = directory
            ground144.NativeGroundMemory144Tests.setUpClass.__func__(cls)
        finally:
            fixture.CORE = previous

    @classmethod
    def tearDownClass(cls):
        ground144.NativeGroundMemory144Tests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()

    setUp = ground144.NativeGroundMemory144Tests.setUp
    choice = ground144.NativeGroundMemory144Tests.choice
    observe = ground144.NativeGroundMemory144Tests.observe

    def confirmed_step(self):
        terrain = ground144.layout()
        dirt = ground144.read_as(terrain, 'dirt')
        self.h.fit(terrain)
        for frame in (dirt, terrain, dirt, terrain):      # it flickers, as on the phone
            self.observe(frame)
        self.observe(dirt)
        up = self.h.next_move(dirt)
        self.h.ack(up)
        self.h.observed_result(up, fixture.translated(terrain, 3))
        latest = ground144.read_as(fixture.translated(terrain, 3), 'dirt', point=(-1, 0))
        step = self.h.next_move(latest)
        self.assertEqual((4, 1), (step.kind, step.direction), 'LEFT onto the confirmed floor')
        return latest, step

    def test_a_confirmed_floor_read_as_dirt_keeps_the_step_through_far_readings(self):
        for far in ((5, 3), (-6, 2)):
            with self.subTest(far=far):
                self.setUp()
                latest, step = self.confirmed_step()
                old = self.h.status()
                changed = ground144.read_as(latest, 'unknown' if far in latest.tiles else 'floor', point=far)
                self.observe(changed)
                status = self.h.status()
                self.assertEqual((0, 1, step.id), (status.reason, status.input_state, status.current_command_id),
                                 'a far reading does not stop the walk onto the confirmed floor')
                self.h.ack(step)
                self.h.observed_result(step, fixture.translated(changed, 1))
                self.assertEqual((0, old.moves + 1, old.x - 1, old.y),
                    (self.h.status().reason, self.h.status().moves, self.h.status().x, self.h.status().y))

    def test_a_near_change_still_refuses_the_confirmed_floor_step(self):
        latest, step = self.confirmed_step()
        changed = ground144.read_as(latest, 'dirt', point=(1, 1))
        self.observe(changed)
        status = self.h.status()
        self.assertNotEqual((0, 1, step.id), (status.reason, status.input_state, status.current_command_id))


if __name__ == '__main__':
    unittest.main()
