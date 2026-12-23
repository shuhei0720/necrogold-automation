"""TEST162: a step that was certainly never sent is withdrawn, not a stop.

TEST154-161 ended 13 runs with SCREEN and 1 with CAPTURE while a reserved
MOVE had sent nothing (none ended BEAT, LATE or STALE).  The four of TEST161:
05ef1d91 (the newest frame chose another step, ROUTE), 1794fe19 (the third
re-issue of one step, BUDGET), f94710bf (the late recovery refused a
complete(0) 0.145 ms past the deadline, CAPTURE) and 4c0d9b85 (the gold set
read differently, GOLD).  Each earlier fix accepted one more reading change,
one more late window or one more re-issue (FR-149 to FR-161, FR-150, FR-153).

General rule (FR-161-UNSENT-REPLAN, the user 2026-12-22): while the picture
is still and the screen is the floor, a refusal of an unsent step withdraws
that step; the plan is made again from the newest view, on a beat with the
normal preparation time, through every normal check.  The run still ends
when the picture moved with no input, on a screen that is not the floor, on
goods, and at the time bounds, which the rule neither resets nor extends.
An in-window complete(0) and everything after a permitted BEGIN stay outside
(contract section 4).

At the shop the same rule holds for the three routes (entry, lower, upper)
and for the step of a partial goods row.  A still frame that fails the
route's own check is not used: a reserved step is withdrawn, no step is
issued until a frame passes that check again, and the route's own deadline
still ends the wait.  A frame that changes the goods evidence (goods state,
a protected cell, an ITEM cell) or a moved picture ends the route as before.
The framing step, the step into a just-opened door and a running goods
judgement are not covered.

The product core by default; NECRO_TEST162_RULE_OFF=1 compiles the copy
without the rule (the Red check: the withdrawals below are stops there).
Procedural Scenes through the public C callbacks, with the TEST150 private
fixture for the frame a late callback sees; not a replay of the phone runs
and not phone acceptance.
"""
import ctypes as C
from copy import deepcopy
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tests import test_native_controller as fixture
from tests import test_native_entry_episode102 as episode102
from tests import test_native_lower_observation104 as lower104
from tests import test_native_partial_entry097 as partial097
from tests import test_native_partial_still_view154 as partial154
from tests import test_native_recovery as mechanics
from tests import test_native_unsent_continuous as unsent
from tests import test_native_unsent_still150 as still150
from tests import test_native_upper_wait_time158 as upper158
from tests.native_layers import (without_doorway_wait, without_still_frame, without_unsent_replan,
                                 without_unsent_replan_core)

SCREEN, CAPTURE, BEAT, GOODS, PARTIAL_GOODS = 17, 6, 8, 1, 13
SECOND = 1_000_000_000
MOVE, PAUSE = 4, 2
PREPARATION = 50_000_000
RULE_OFF = os.environ.get('NECRO_TEST162_RULE_OFF') == '1'


SHIM162 = r'''
int test162_waiting_scene(NG2Controller*p,const NG2Scene*s){
    NG2ControllerEvent*e=event(p);
    /* A private fixture, not a production entry: the newest frame while a
     * re-issue of an unsent step waits for its tick. */
    if(!p||!s||!e||p->s.input_state!=0||!p->continuous_pending
        ||e->command.id!=p->command.id||e->begin_ns||e->outcome!=3)return 0;
    p->scene=*s;return 1;
}
/* Private fixtures, not production entries: the walking rule asked directly,
 * and one fact of a step the rule leaves to its own rules. */
int test162_replan(NG2Controller*p,uint64_t now,int reason){return p?unsent_replan162(p,now,reason):-1;}
void test162_finish(NG2Controller*p,uint64_t now,int reason){if(p)finish(p,now,reason);}
int test162_leave(NG2Controller*p,int which,uint64_t now){
    if(!p)return 0;
    switch(which){
    case 1:p->cycle_full_framing=1;break;
    case 2:p->cycle_framing_credit=1;break;
    case 3:p->cycle_partial_credit=1;break;
    case 4:p->cycle.pending=1;break;
    case 5:p->opened_entry_parent=now+SECOND;break;
    case 6:p->passage_wait_kind=1;break;
    case 7:p->irregular.enabled=1;p->irregular_death_wait=1;break;
    case 8:p->irregular.enabled=1;p->irregular.stage=NG2_IRREGULAR_QUIESCE;break;
    case 9:p->upper.active=1;break;
    case 10:p->lower.active=1;break;
    case 11:p->entry.active=1;break;
    case 12:p->before.tiles[tile_index(0,0)]=NG2_TILE_DIRT;break;
    case 13:p->s.lead_confirmed=0;break;
    case 14:p->finish_requested=1;break;
    case 15:p->s.goods=1;break;
    case 16:p->before.goods=NG2_GOODS_PARTIAL;break;
    case 17:p->s.walk_started_ns=now;break;
    default:return 0;}
    return 1;
}
'''

LEFT_TO_ITS_OWN_RULES = (
    'full framing', 'framing credit', 'partial credit outside its step', 'goods job in flight',
    'the step into an opened door', 'a passage wait', 'irregular death wait', 'irregular checkpoint',
    'upper route', 'lower route', 'entry route', 'reserved from a non-floor cell',
    'no confirmed lead', 'a finish already asked', 'goods taken', 'reserved with goods partly in view')


class _Core162:
    @classmethod
    def setUpClass(cls):
        cls.source_directory = tempfile.TemporaryDirectory(prefix='unsent-replan162-')
        directory = Path(cls.source_directory.name)
        core = without_unsent_replan_core(mechanics.CORE) if RULE_OFF else mechanics.CORE
        for path in Path(core).glob('NG2*'):
            if path.suffix in ('.c', '.h'):
                shutil.copyfile(path, directory / path.name)
        with (directory / 'NG2Controller.c').open('a') as output:
            output.write('\n' + still150.SHIM + SHIM162)
        previous = mechanics.CORE
        try:
            mechanics.CORE = directory
            mechanics.NativeRecoveryTests.setUpClass.__func__(cls)
        finally:
            mechanics.CORE = previous
        cls.lib.test150_latest_scene.argtypes = [C.c_void_p, C.POINTER(fixture.Scene)]
        cls.lib.test162_waiting_scene.argtypes = [C.c_void_p, C.POINTER(fixture.Scene)]
        cls.lib.test162_replan.argtypes = [C.c_void_p, C.c_uint64, C.c_int]
        cls.lib.test162_leave.argtypes = [C.c_void_p, C.c_int, C.c_uint64]
        cls.lib.test162_finish.argtypes = [C.c_void_p, C.c_uint64, C.c_int]
        cls.lib.test162_finish.restype = None

    @classmethod
    def tearDownClass(cls):
        mechanics.NativeRecoveryTests.tearDownClass.__func__(cls)
        cls.source_directory.cleanup()

    for _name in ('setUp', 'scene', 'observe', 'observe_actual', 'tick', 'status', 'events',
                  'motion_wait', 'recovery', 'ack', 'fit', 'next_move', 'fresh_engine',
                  'publish_procedural_candidate', 'continuous_walk', 'scene_details',
                  'observed_result', 'armed', 'late_complete'):
        locals()[_name] = getattr(unsent.NativeUnsentContinuousTests, _name)
    del _name
    scene_changes = fixture.NativeControllerTests.scene_changes

    def row(self, command):
        return next(e for e in self.events() if e.command.id == command.id)

    def assert_withdrawn(self, command, reason, counts):
        """Nothing was sent, the run goes on, and the old ID is dead."""
        s = self.status()
        self.assertEqual((0, 0, counts), (s.reason, s.terminal, (s.inputs, s.moves)),
                         'a refused unsent step is withdrawn, not a stop')
        row = self.row(command)
        self.assertEqual((3, reason, 0), (row.outcome, row.reason, row.begin_ns))
        self.assertEqual(bytes(command), bytes(row.command))
        self.assertEqual(0, self.lib.ng2_controller_begin(
            self.engine, command.id, max(self.now, command.not_before_ns), 1, 0, 1))
        self.assertEqual(0, self.lib.ng2_controller_complete(self.engine, command.id, self.now, 1))

    def assert_stopped(self, reason, counts):
        s = self.status()
        self.assertEqual((reason, counts), (s.reason, (s.inputs, s.moves)))
        self.assertFalse([e for e in self.events() if e.command.kind == MOVE and e.begin_ns
                          and e.command.id > counts[0]], 'no step is sent after the stop')

    def next_ticket(self, terrain, limit=160):
        """The plan made again from live frames of ``terrain``."""
        for _ in range(limit):
            ready, command = self.tick()
            self.assertEqual(0, self.status().reason)
            if ready:
                self.assertEqual(MOVE, command.kind)
                self.assertGreaterEqual(command.not_before_ns - self.now, PREPARATION,
                                        'the new step has the normal preparation time')
                return command
            self.now += 20_000_000
            self.assertEqual(1, self.observe_actual(self.scene(2, 2, terrain, beat=True)))
        self.fail('no step was planned again')

    def send(self, command, terrain):
        """The new step is an ordinary step: it is sent and its move counts."""
        before = self.status()
        self.ack(command)
        moved = fixture.translated(terrain, command.direction)
        self.observed_result(command, moved)
        self.assertEqual((0, before.inputs+1, before.moves+1),
                         (self.status().reason, self.status().inputs, self.status().moves))
        return moved


class WalkingStep162Tests(_Core162, unittest.TestCase):
    def refused_frame(self, case, terrain):
        changed = deepcopy(terrain); changed.tiles[(-10, 4)] = 'stone'; gold = 2
        if case == 'gold_state': gold = 1
        elif case == 'remote_protected': changed.protected.add((-10, 4))
        elif case == 'near_protected': changed.protected.add((-2, 0))
        elif case == 'origin_protected': changed.protected.add((0, 0))
        else: raise AssertionError(case)
        return self.scene(2, gold, changed, beat=True)

    def test_a_refused_reading_on_a_still_picture_withdraws_the_step(self):
        # TEST161 4c0d9b85 (GOLD), 05ef1d91 (ROUTE): the frame before the send
        # read the gold state, or a protected cell, differently.
        for case, validation in (('gold_state', 8), ('remote_protected', 9), ('near_protected', 7)):
            with self.subTest(case=case):
                self.fresh_engine(); terrain, old = self.continuous_walk()
                self.now += 2; self.observe(self.refused_frame(case, terrain))
                self.assertEqual(validation, self.scene_details()[-1].validation)
                self.assert_withdrawn(old, SCREEN, (2, 2))
                self.assertEqual((2, 1), (self.recovery().mode, self.recovery().post_move_reacquisitions))
                new = self.next_ticket(terrain)
                self.assertGreater(new.id, old.id)
                self.assertGreaterEqual(new.target_ns, old.target_ns)
                self.assertEqual(old.direction, new.direction, 'the same view gives the same plan')
                self.send(new, terrain)

    def test_the_reissue_cap_withdraws_the_step_instead_of_ending_the_run(self):
        # TEST161 1794fe19: the third re-issue of one step (chain <= 2).
        terrain, old = self.continuous_walk(); current = terrain; live = old
        for attempt, cell in enumerate(((1, 1), (1, -1), (-1, 1)), 1):
            current = deepcopy(current); current.tiles[cell] = 'stone'
            self.now += 2; self.observe(self.scene(2, 2, current, beat=True))
            if attempt <= 2:
                ready, live = self.tick()
                self.assertEqual((1, MOVE, 0), (ready, live.kind, self.status().reason))
                self.assertEqual((old.target_ns, old.not_before_ns, old.deadline_ns, old.ordinal),
                                 (live.target_ns, live.not_before_ns, live.deadline_ns, live.ordinal))
        self.assertEqual([2, 2, 5], [d.validation for d in self.scene_details()])
        self.assertEqual([1, 2, 2], [d.chain_count for d in self.scene_details()],
                         'the cap itself is unchanged: no third re-issue of the same ticket')
        self.assert_withdrawn(live, SCREEN, (2, 2))
        new = self.next_ticket(current)
        self.assertGreater(new.id, live.id)
        self.assertEqual(4, len([e for e in self.events() if e.command.kind == MOVE and not e.begin_ns]))
        self.send(new, current)

    def test_the_first_step_cap_reacquires_instead_of_ending_the_run(self):
        # Contract section 4: the first step re-acquires; the cap of two
        # replans of one ticket stays, the third change no longer stops.
        terrain = self.fit(); old = self.next_move(); live = old
        for attempt in range(1, 4):
            terrain = deepcopy(terrain); terrain.tiles[fixture.INITIAL_REPLAN_CELLS[attempt-1]] = 'stone'
            self.now += 2; self.observe(self.scene(2, 2, terrain, beat=True))
            if attempt <= 2:
                ready, live = self.tick()
                self.assertEqual((1, MOVE), (ready, live.kind))
                self.assertEqual((old.target_ns, old.not_before_ns, old.ordinal, old.direction),
                                 (live.target_ns, live.not_before_ns, live.ordinal, live.direction))
        self.assertEqual([1, 2, 2], [c.replan_count for c in self.scene_changes()])
        self.assertEqual([1, 1, 0], [c.replan_allowed for c in self.scene_changes()])
        self.assert_withdrawn(live, SCREEN, (0, 0))
        self.assertEqual((1, 1, 4), (self.recovery().mode, self.recovery().initial_reacquisitions,
                                     self.status().phase))
        new = self.next_ticket(terrain)
        self.assertGreater(new.id, live.id)
        self.assertGreater(new.target_ns, old.target_ns, 'a first step re-acquires a new beat')
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, new.id, new.not_before_ns, 1, 0, 1))

    def test_a_late_window_with_a_changed_reading_withdraws_the_step(self):
        # TEST161 f94710bf: complete(0) just past the deadline while the
        # existing late recovery refuses the newest frame.
        for name, change in (('player 3x3', {(1, 1): 'stone'}), ('destination 3x3', {(1, -2): 'stone'}),
                             ('far gold', {(-7, 2): 'gold'}), ('far door', {(7, 2): 'door'})):
            with self.subTest(change=name):
                self.fresh_engine(); terrain, command = self.armed()
                later = deepcopy(terrain); later.tiles.update(change)
                frame = self.scene(2, 2, later, beat=True)
                self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
                self.assertEqual(1, self.late_complete(command, command.deadline_ns + 145_000))
                self.assert_withdrawn(command, CAPTURE, (2, 2))
                new = self.next_ticket(later)
                self.assertGreater(new.target_ns, command.target_ns)

    def test_a_late_window_while_a_reissue_waits_withdraws_the_step(self):
        # The step was taken back for a re-issue (SAME) and its window passed
        # before the tick could issue it, while the existing late recovery
        # refuses the newest frame: the same miss as a reserved step's.
        for name, change in (('far gold', {(-7, 2): 'gold'}), ('far door', {(7, 2): 'door'})):
            with self.subTest(change=name):
                self.fresh_engine(); terrain, old = self.continuous_walk()
                changed = deepcopy(terrain); changed.tiles[(1, 1)] = 'stone'
                self.now += 2; self.observe(self.scene(2, 2, changed, beat=True))
                self.assertEqual((2, 0, 0), (self.scene_details()[-1].validation,
                                             self.status().input_state, self.status().reason))
                later = deepcopy(changed); later.tiles.update(change)
                frame = self.scene(2, 2, later, beat=True)
                self.assertEqual(1, self.lib.test162_waiting_scene(self.engine, C.byref(frame)))
                self.now = old.deadline_ns + 145_000
                self.assertEqual(0, self.tick()[0])
                self.assert_withdrawn(old, SCREEN, (2, 2))
                new = self.next_ticket(later)
                self.assertGreater(new.id, old.id)
                self.assertGreater(new.target_ns, old.target_ns)

    def test_another_late_bound_while_a_reissue_waits_ends_the_run_as_before(self):
        # Only the tick's check of the waiting re-issue's own ticket withdraws
        # it.  A proof or schedule deadline of the re-acquisition that passes
        # meanwhile is a time bound and ends the run (LATE) as before.
        if RULE_OFF: self.skipTest('the rule itself is absent in the Red copy')
        terrain, old = self.continuous_walk()
        changed = deepcopy(terrain); changed.tiles[(1, 1)] = 'stone'
        self.now += 2; self.observe(self.scene(2, 2, changed, beat=True))
        self.assertEqual((2, 0, 0), (self.scene_details()[-1].validation,
                                     self.status().input_state, self.status().reason))
        frame = self.scene(2, 2, changed, beat=True)
        self.assertEqual(1, self.lib.test162_waiting_scene(self.engine, C.byref(frame)))
        self.lib.test162_finish(self.engine, old.deadline_ns + 145_000, 9)
        self.assertEqual((9, (2, 2)), (self.status().reason, (self.status().inputs, self.status().moves)))
        self.assertEqual((3, SCREEN, 0), (self.row(old).outcome, self.row(old).reason, self.row(old).begin_ns))

    def test_a_complete_zero_inside_the_window_still_ends_the_run(self):
        # Contract section 4: only a step past its own deadline is withdrawn.
        for at in ('not_before', 'deadline'):
            with self.subTest(at=at):
                self.fresh_engine(); terrain, command = self.armed()
                later = deepcopy(terrain); later.tiles[(1, 1)] = 'stone'
                frame = self.scene(2, 2, later, beat=True)
                self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
                self.assertEqual(1, self.late_complete(command, getattr(command, at + '_ns')))
                self.assert_stopped(CAPTURE, (2, 2))

    def test_a_step_whose_send_was_permitted_is_never_withdrawn(self):
        terrain, command = self.armed()
        self.now = command.not_before_ns
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, command.id, self.now, 1, 0, 1))
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, command.deadline_ns + 1, 0))
        self.assertEqual((CAPTURE, (2, 2)), (self.status().reason, (self.status().inputs, self.status().moves)))
        self.now = command.deadline_ns + 2
        self.assertNotEqual(MOVE, self.tick()[1].kind)
        self.assertEqual(3, len(self.events()) - len([e for e in self.events() if e.command.kind != MOVE]))

    def test_a_picture_that_moved_or_is_not_the_floor_still_ends_the_run(self):
        for case in ('moved', 'tween', 'unreadable', 'pause', 'unknown', 'partial goods'):
            with self.subTest(case=case):
                self.fresh_engine(); terrain, old = self.continuous_walk()
                changed = deepcopy(terrain); changed.tiles[(-10, 4)] = 'stone'; state = 2
                if case == 'moved': changed.signature = fixture.translated(terrain, 1).signature
                elif case == 'tween': changed.signature = fixture.translated(terrain, 1, amount=8).signature
                elif case == 'unreadable': changed.signature = bytes([40])*23296
                elif case == 'pause': state = 1
                elif case == 'unknown': state = 0
                else: changed.goods = 'partial'
                self.now += 2; self.observe(self.scene(state, 2, changed, beat=True))
                self.assert_stopped(SCREEN, (2, 2))
                self.assertNotEqual(MOVE, self.tick()[1].kind)
                self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, old.id, old.not_before_ns, 1, 0, 1))

    def asked(self, frame, now=None, reason=SCREEN):
        """The rule asked directly about the reserved step and ``frame``."""
        self.assertEqual(1, self.lib.test150_latest_scene(self.engine, C.byref(frame)))
        return self.lib.test162_replan(self.engine, self.now if now is None else now, reason)

    def assert_untouched(self, command):
        s = self.status()
        self.assertEqual((0, 1, command.id, (2, 2)),
                         (s.reason, s.input_state, s.current_command_id, (s.inputs, s.moves)))
        self.assertEqual((0, 0, 0), (self.row(command).outcome, self.row(command).reason,
                                     self.row(command).begin_ns))

    def test_the_steps_left_to_their_own_rules_are_not_withdrawn(self):
        # Contract, TEST162 section: the framing step, the step into a just
        # opened door, a running goods job, a passage wait, the irregular
        # observation and the shop routes keep their own rules; a step with
        # no confirmed lead is the first-step retake's (section 7).
        if RULE_OFF: self.skipTest('the rule itself is absent in the Red copy')
        terrain, old = self.continuous_walk()
        frame = self.refused_frame('gold_state', terrain)
        self.now += 2
        self.assertEqual(1, self.asked(frame), 'the plain walking step is withdrawn')
        self.assert_withdrawn(old, SCREEN, (2, 2))
        for which, name in enumerate(LEFT_TO_ITS_OWN_RULES, 1):
            with self.subTest(left=name):
                self.fresh_engine(); terrain, old = self.continuous_walk()
                frame = self.refused_frame('gold_state', terrain)
                self.now += 2
                self.assertEqual(1, self.lib.test162_leave(self.engine, which, self.now))
                if name == 'reserved with goods partly in view':
                    # Both views agree on the goods: only the walking rule's
                    # own expectation (no goods in view) refuses the step.
                    partly = deepcopy(terrain); partly.tiles[(-10, 4)] = 'stone'; partly.goods = 'partial'
                    frame = self.scene(2, 2, partly, beat=True)
                self.assertEqual(0, self.asked(frame))
                if name not in ('a finish already asked', 'goods taken'):
                    self.assert_untouched(old)

    def test_the_cell_under_the_player_must_read_floor(self):
        if RULE_OFF: self.skipTest('the rule itself is absent in the Red copy')
        for reading in ('dirt', 'stone', 'door'):
            with self.subTest(reading=reading):
                self.fresh_engine(); terrain, old = self.continuous_walk()
                changed = deepcopy(terrain); changed.tiles[(-10, 4)] = 'stone'
                changed.tiles[(0, 0)] = reading
                self.now += 2
                self.assertEqual(0, self.asked(self.scene(2, 2, changed, beat=True)))
                self.assert_untouched(old)

    def test_the_walk_and_session_bounds_are_not_passed_by_a_withdrawal(self):
        if RULE_OFF: self.skipTest('the rule itself is absent in the Red copy')
        for bound, origin, seconds in (('walk', 'walk_started_ns', 45), ('session', 'started_ns', 180)):
            for late in (1, 0):
                with self.subTest(bound=bound, reached=bool(late)):
                    self.fresh_engine(); terrain, old = self.continuous_walk()
                    frame = self.refused_frame('gold_state', terrain)
                    s = self.status()
                    # The session bound is asked alone: the walk began at it.
                    if bound == 'session':
                        self.assertEqual(1, self.lib.test162_leave(self.engine, 17, s.started_ns + 150*SECOND))
                    at = getattr(s, origin) + seconds*SECOND - (0 if late else 1)
                    self.assertEqual(0 if late else 1, self.asked(frame, now=at))
                    if late: self.assert_untouched(old)

    def test_goods_in_view_take_the_step_as_before(self):
        terrain, old = self.continuous_walk()
        changed = deepcopy(terrain); changed.goods = 'visible'
        self.now += 2; self.observe(self.scene(2, 2, changed, beat=True))
        self.assertEqual((GOODS, 1, (2, 2)), (self.status().reason, self.status().goods,
                                              (self.status().inputs, self.status().moves)))

    def test_the_new_plan_passes_every_normal_check(self):
        # The withdrawal sends nothing by itself: a view in which the planner
        # finds goods protection under the player ends the run as it always did.
        terrain, old = self.continuous_walk()
        self.now += 2; self.observe(self.refused_frame('origin_protected', terrain))
        self.assert_withdrawn(old, SCREEN, (2, 2))
        ready, command = self.tick()
        self.assertNotEqual(MOVE, command.kind)
        self.assert_stopped(PARTIAL_GOODS, (2, 2))

    def test_withdrawals_do_not_extend_the_sync_bound(self):
        # Sync 12 s counts from the last verified step, whatever is withdrawn.
        terrain, old = self.continuous_walk()
        verified = self.verified_capture_end
        refused = self.refused_frame('near_protected', terrain)
        withdrawn = 0; live = old
        while self.status().reason == 0 and self.now < verified + 13*fixture.SECOND:
            self.now += 2; self.observe_actual(refused) if withdrawn else self.observe(refused)
            if self.row(live).outcome == 3: withdrawn += 1
            for _ in range(40):
                ready, command = self.tick()
                if ready or self.status().reason: break
                self.now += 20_000_000
                self.observe_actual(self.scene(2, 2, terrain, beat=True))
            if not ready: break
            self.assertEqual(MOVE, command.kind); live = command
            self.now = max(self.now, command.not_before_ns - 30_000_000)
            refused = self.refused_frame('near_protected', terrain)
        self.assertGreaterEqual(withdrawn, 2)
        self.assertEqual((2, 2), (self.status().inputs, self.status().moves))
        self.assertIn(self.status().reason, (BEAT, 14), 'a time bound ends the run')
        self.assertLessEqual(self.now, verified + 12*fixture.SECOND + fixture.PERIOD)
        self.assertLessEqual(len(self.events()), 64)


def shop(cls):
    """The shop harnesses bind goods on the step's own frame (as their own
    suites do, tests/native_layers.py); the Red check also drops the rule."""
    cls = without_still_frame(cls)
    return without_unsent_replan(cls) if RULE_OFF else cls


class _Route162:
    """A shop harness (``self.t``) and the facts every route test reads."""
    HARNESS = None

    @classmethod
    def setUpClass(cls):
        cls.HARNESS.setUpClass()
        cls.lib = getattr(cls.HARNESS, 'lib', None) or partial097.NativePartialEntry097Tests.lib

    @classmethod
    def tearDownClass(cls):
        cls.HARNESS.tearDownClass()

    def fresh(self):
        self.t = self.HARNESS(methodName='runTest')
        self.t.lib = self.lib
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.h, self.q = self.t.h, self.t.q

    setUp = fresh

    def row(self, command):
        return next(e for e in self.h.events() if e.command.id == command.id)

    def counts(self):
        return self.h.status().inputs, self.h.status().moves

    def assert_withdrawn(self, command, reason, counts):
        s, state = self.h.status(), self.q.cycle()
        self.assertEqual((0, 0, 0, counts), (s.terminal, s.input_state, s.current_command_id, self.counts()))
        self.assertNotEqual(7, state.state, 'the route is not ended')
        self.assertEqual(0, state.status)
        row = self.row(command)
        self.assertEqual((3, reason, 0), (row.outcome, row.reason, row.begin_ns))
        self.assertEqual(0, self.lib.ng2_controller_begin(
            self.h.engine, command.id, max(self.h.now, command.not_before_ns), 1, 0, 1))

    def assert_ended(self, counts, reason=SCREEN):
        self.assertEqual((7, reason, counts), (self.q.cycle().state, self.h.status().reason, self.counts()))
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind == MOVE)

    def assert_stopped_unsent(self, command, counts):
        """The run ends with the capture reason and sends nothing more."""
        s = self.h.status()
        self.assertEqual((CAPTURE, 0, counts), (s.reason, s.input_state, self.counts()))
        row = self.row(command)
        self.assertEqual((3, CAPTURE, 0), (row.outcome, row.reason, row.begin_ns))
        for _ in range(4):
            self.h.now += 20_000_000
            ready, later = self.h.tick()
            self.assertFalse(ready and later.kind == MOVE)

    def waits(self, view, frames=3):
        """The failing frame persists: nothing is issued and nothing ends."""
        for _ in range(frames):
            self.observe(view)
            ready, command = self.h.tick()
            self.assertFalse(ready and command.kind == MOVE, 'no step on a frame that fails the check')
            self.assertNotEqual(7, self.q.cycle().state)
            self.assertEqual(0, self.h.status().terminal)

    def next_step(self, view, direction, old, parent, limit=120):
        """A frame that passes the route's check gives a new step in time."""
        for _ in range(limit):
            self.observe(view)
            ready, command = self.h.tick()
            self.assertNotEqual(7, self.q.cycle().state)
            if ready:
                self.assertEqual((MOVE, direction), (command.kind, command.direction))
                self.assertGreater(command.id, old.id)
                self.assertGreater(command.ordinal, old.ordinal)
                self.assertGreaterEqual(command.not_before_ns - self.h.now, PREPARATION)
                self.assertLessEqual(command.deadline_ns, parent, 'the route deadline is not extended')
                return command
        self.fail('no step after a passing frame')

    def past(self, command):
        self.h.now = command.deadline_ns + 1

    def refuse_late(self, command):
        self.past(command)
        self.assertEqual(0, self.lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1))

    def unsent_late(self, command):
        """The app's own late path: its ticket guard refuses past the
        deadline before C BEGIN is asked, and it reports complete(0)."""
        self.past(command)
        self.assertEqual(1, self.lib.ng2_controller_complete(self.h.engine, command.id, self.h.now, 0))

    def unsent_in_window(self, command):
        self.h.now = max(self.h.now, command.not_before_ns)
        self.assertLessEqual(self.h.now, command.deadline_ns)
        self.assertEqual(1, self.lib.ng2_controller_complete(self.h.engine, command.id, self.h.now, 0))


@shop
class EntryRoute162Tests(_Route162, unittest.TestCase):
    """The upward entry route (TEST102) below a shop row."""
    HARNESS = episode102.NativeEntryEpisode102Tests

    def fresh(self):
        self.t = self.HARNESS(methodName='runTest')
        self.t.lib = self.lib
        self.t.fresh()
        self.addCleanup(self.t.doCleanups)
        self.h, self.q = self.t.h, self.t.q

    setUp = fresh

    def observe(self, view):
        return self.t.p.observe(view)

    def reserved(self):
        terrain = self.t.origin()
        command = self.t.ticket(terrain)
        return terrain, command, self.t.parent.continuation_deadline_ns

    @staticmethod
    def failing(terrain, fault):
        view = deepcopy(terrain)
        if fault == 'beside the player': view.tiles[(1, 0)] = 'stone'
        elif fault == 'unread destination': view.tiles.pop((0, -1), None)
        elif fault == 'item lost': view.tiles[min(p for p, k in terrain.tiles.items() if k == 'item')] = 'floor'
        elif fault == 'protection lost': view.protected.remove(min(p for p, k in terrain.tiles.items() if k == 'item'))
        elif fault == 'protection gained': view.protected.add((7, 0))
        elif fault == 'moved picture': view.signature = fixture.translated(terrain, 3).signature
        else: raise AssertionError(fault)
        return view

    def test_a_failing_still_frame_withdraws_the_reserved_step(self):
        for fault in ('beside the player', 'unread destination'):
            with self.subTest(fault=fault):
                self.fresh(); terrain, old, parent = self.reserved(); counts = self.counts()
                view = self.failing(terrain, fault)
                self.observe(view)
                self.assert_withdrawn(old, SCREEN, counts)
                self.waits(view)
                new = self.next_step(terrain, 3, old, parent)
                self.t.moved(terrain, new)
                self.assertEqual((counts[0]+1, counts[1]+1), self.counts())

    def test_a_missed_window_or_a_refused_send_withdraws_the_reserved_step(self):
        for how in ('tick', 'begin', 'complete'):
            with self.subTest(how=how):
                self.fresh(); terrain, old, parent = self.reserved(); counts = self.counts()
                if how == 'tick':
                    self.past(old); self.assertEqual(0, self.h.tick()[0])
                elif how == 'begin':
                    self.refuse_late(old)
                else:
                    self.unsent_late(old)
                self.assert_withdrawn(old, CAPTURE if how == 'complete' else 9, counts)
                self.next_step(terrain, 3, old, parent)

    def test_an_unsent_report_inside_the_window_ends_the_route_as_before(self):
        # Contract section 4: only a step past its own deadline is withdrawn.
        terrain, old, parent = self.reserved(); counts = self.counts()
        self.unsent_in_window(old)
        self.assert_stopped_unsent(old, counts)

    def test_changed_goods_evidence_or_a_moved_picture_ends_the_route_as_before(self):
        for fault in ('item lost', 'protection lost', 'protection gained', 'moved picture'):
            with self.subTest(fault=fault):
                self.fresh(); terrain, old, parent = self.reserved(); counts = self.counts()
                self.observe(self.failing(terrain, fault))
                self.assert_ended(counts)
                self.assertEqual(0, self.lib.ng2_controller_begin(
                    self.h.engine, old.id, max(self.h.now, old.not_before_ns), 1, 0, 1))

    def test_the_route_deadline_ends_the_wait(self):
        terrain, old, parent = self.reserved(); counts = self.counts()
        view = self.failing(terrain, 'beside the player')
        self.observe(view)
        self.assert_withdrawn(old, SCREEN, counts)
        while self.h.now <= parent and self.q.cycle().state != 7:
            self.h.now += 40_000_000
            self.observe(view)
            ready, command = self.h.tick()
            self.assertFalse(ready and command.kind == MOVE)
        self.assertEqual((7, counts), (self.q.cycle().state, self.counts()))
        self.assertLessEqual(self.h.now, parent + 80_000_000)

    def test_a_missed_window_after_the_route_deadline_still_ends(self):
        terrain, old, parent = self.reserved(); counts = self.counts()
        self.h.now = parent + 1
        self.h.tick()
        self.assert_ended(counts, reason=9)


@shop
class LowerRoute162Tests(_Route162, unittest.TestCase):
    """The downward route to a lower shop row (TEST104)."""
    HARNESS = lower104.NativeLowerObservation104Tests

    def observe(self, view):
        return self.t.f.p.observe(view)

    def placed(self, reserve):
        lower, _, _, job = self.t.reach_lower()
        self.t.assess_partial(lower)
        parent = job.continuation_deadline_ns
        return lower, (self.t.down_ticket(lower, parent) if reserve else None), parent

    @staticmethod
    def failing(lower, fault):
        view = deepcopy(lower)
        if fault == 'player cell': view.tiles[(0, 0)] = 'dirt'
        elif fault == 'destination': view.tiles[(0, 1)] = 'dirt'
        elif fault == 'unread destination': view.tiles.pop((0, 1))
        elif fault == 'beside the player': view.tiles[(1, 0)] = 'stone'
        elif fault == 'player protected': view.protected.add((0, 0))
        elif fault == 'protection lost': view.protected.discard((-3, 2))
        elif fault == 'item lost': view.tiles[(-1, 2)] = 'floor'
        elif fault == 'moved picture': view.signature = bytes(255 - v for v in lower.signature)
        else: raise AssertionError(fault)
        return view

    def test_a_failing_still_frame_withdraws_the_reserved_step(self):
        for fault in ('player cell', 'destination', 'unread destination', 'beside the player'):
            with self.subTest(fault=fault):
                self.fresh(); lower, old, parent = self.placed(True); counts = self.counts()
                view = self.failing(lower, fault)
                self.observe(view)
                self.assert_withdrawn(old, SCREEN, counts)
                self.waits(view)
                new = self.next_step(lower, 4, old, parent)
                self.t.move(lower, new)
                self.assertEqual((counts[0]+1, counts[1]+1), self.counts())

    def test_a_failing_still_frame_before_any_step_waits(self):
        for fault in ('destination', 'unread destination', 'beside the player'):
            with self.subTest(fault=fault):
                self.fresh(); lower, _, parent = self.placed(False); counts = self.counts()
                view = self.failing(lower, fault)
                self.waits(view)
                self.assertEqual(counts, self.counts())
                command = self.t.down_ticket(lower, parent)
                self.assertEqual((MOVE, 4), (command.kind, command.direction))

    def test_a_missed_window_or_a_refused_send_withdraws_the_reserved_step(self):
        for how in ('tick', 'begin', 'complete'):
            with self.subTest(how=how):
                self.fresh(); lower, old, parent = self.placed(True); counts = self.counts()
                if how == 'tick':
                    self.past(old); self.assertEqual(0, self.h.tick()[0])
                elif how == 'begin':
                    self.refuse_late(old)
                else:
                    self.unsent_late(old)
                self.assert_withdrawn(old, CAPTURE if how == 'complete' else 9, counts)
                self.next_step(lower, 4, old, parent)

    def test_an_unsent_report_inside_the_window_ends_the_route_as_before(self):
        lower, old, parent = self.placed(True); counts = self.counts()
        self.unsent_in_window(old)
        self.assert_stopped_unsent(old, counts)

    def test_changed_goods_evidence_or_a_moved_picture_ends_the_route_as_before(self):
        for fault in ('player protected', 'protection lost', 'item lost', 'moved picture'):
            for reserve in (False, True):
                with self.subTest(fault=fault, reserve=reserve):
                    self.fresh(); lower, old, parent = self.placed(reserve); counts = self.counts()
                    self.observe(self.failing(lower, fault))
                    self.assert_ended(counts)

    def test_the_route_deadline_ends_the_wait(self):
        lower, old, parent = self.placed(True); counts = self.counts()
        view = self.failing(lower, 'beside the player')
        self.observe(view)
        self.assert_withdrawn(old, SCREEN, counts)
        while self.h.now <= parent and self.q.cycle().state != 7:
            self.h.now += 40_000_000
            self.observe(view)
            ready, command = self.h.tick()
            self.assertFalse(ready and command.kind == MOVE)
        self.assertEqual((7, counts), (self.q.cycle().state, self.counts()))
        self.assertLessEqual(self.h.now, parent + 80_000_000)


@shop
class UpperRoute162Tests(upper158.UpperWaitStillView158Tests):
    """The sideways upper route (TEST112/158) with its first step reserved."""
    for _name in [n for n in dir(upper158.UpperWaitStillView158Tests) if n.startswith('test_')]:
        locals()[_name] = None
    del _name

    row = _Route162.row
    counts = _Route162.counts
    assert_withdrawn = _Route162.assert_withdrawn
    assert_ended = _Route162.assert_ended
    past = _Route162.past
    refuse_late = _Route162.refuse_late
    unsent_late = _Route162.unsent_late
    unsent_in_window = _Route162.unsent_in_window
    assert_stopped_unsent = _Route162.assert_stopped_unsent

    def reserved(self, direction=1):
        source, anchor, points = self.retaken(direction)
        command = self.first_step([source], limit=600_000_000)
        self.assertIsNotNone(command)
        self.assertEqual((direction, 1), (command.direction, self.h.status().input_state))
        return source, anchor, points, command

    def show(self, view):
        self.h.now += 20_000_000
        self.h.observe_actual(self.h.scene(2, 2, view, beat=True))

    def test_a_failing_still_frame_withdraws_the_reserved_step(self):
        for direction in (1, 2):
            for fault in ('above the player', 'beside the destination', 'far door', 'far gold'):
                with self.subTest(direction=direction, fault=fault):
                    self.setUp()
                    source, anchor, points, old = self.reserved(direction); counts = self.counts()
                    view = deepcopy(anchor); dx, _ = fixture.DIRS[direction]
                    if fault == 'above the player':
                        view.tiles[(0, -1)] = 'stone' if view.tiles.get((0, -1)) != 'stone' else 'dirt'
                    elif fault == 'beside the destination':
                        view.tiles[(2*dx, -1)] = 'stone' if view.tiles.get((2*dx, -1)) != 'stone' else 'dirt'
                    else:
                        view.tiles[points[1]] = fault.split()[1]
                    self.show(view)
                    self.assert_withdrawn(old, SCREEN, counts)
                    self.assertIsNone(self.first_step([view], limit=200_000_000), 'no step on the failing view')
                    self.assertNotEqual(7, self.q.cycle().state)
                    new = self.first_step([source], limit=1_500_000_000)
                    self.assertIsNotNone(new, 'a passing frame gives the step again')
                    self.assertEqual(direction, new.direction)
                    self.assertGreater(new.id, old.id)
                    self.assertGreaterEqual(new.not_before_ns - self.h.now, PREPARATION)

    def test_a_missed_window_or_a_refused_send_withdraws_the_reserved_step(self):
        for how in ('tick', 'begin', 'complete'):
            with self.subTest(how=how):
                self.setUp()
                source, anchor, points, old = self.reserved(); counts = self.counts()
                if how == 'tick':
                    self.past(old); self.assertEqual(0, self.h.tick()[0])
                elif how == 'begin':
                    self.refuse_late(old)
                else:
                    self.unsent_late(old)
                self.assert_withdrawn(old, CAPTURE if how == 'complete' else 9, counts)
                new = self.first_step([source], limit=1_500_000_000)
                self.assertIsNotNone(new)
                self.assertGreater(new.id, old.id)

    def test_an_unsent_report_inside_the_window_ends_the_route_as_before(self):
        source, anchor, points, old = self.reserved(); counts = self.counts()
        self.unsent_in_window(old)
        self.assert_stopped_unsent(old, counts)

    def test_a_protected_change_or_a_moved_picture_ends_the_route_as_before(self):
        for fault in ('protected', 'moved picture'):
            with self.subTest(fault=fault):
                self.setUp()
                source, anchor, points, old = self.reserved(); counts = self.counts()
                view = deepcopy(anchor)
                if fault == 'protected':
                    view.protected.add(points[0])
                else:
                    view = deepcopy(source); view.signature = fixture.translated(source, 1).signature
                self.show(view)
                self.assert_ended(counts)


# TEST164: these show their rule's guard by the stop of the judgement wait below a
# just-opened door, which the product replaces by the doorway step (tests/native_layers.py).
@without_doorway_wait('test_changed_goods_evidence_or_a_moved_picture_ends_the_observation_as_before')
@shop
class PartialGoodsStep162Tests(_Route162, unittest.TestCase):
    """The step under a partly visible goods row (TEST097/154)."""
    HARNESS = partial154.NativePartialStillView154Tests

    def fresh(self):
        self.t = self.HARNESS(methodName='runTest')
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.h, self.q = self.t.h, self.t.q

    setUp = fresh

    def observe(self, view):
        return self.t.p.observe(view)

    CHANGES = {'lost wall gold': {(1, -3): 'door'}, 'beside the destination': {(-1, -1): 'dirt'},
               'destination reads gold': {(0, -1): 'gold'}, 'beside the player': {(-1, 0): 'dirt'}}

    def test_a_failing_still_frame_before_any_step_waits(self):
        for name, changes in self.CHANGES.items():
            with self.subTest(change=name):
                self.fresh(); terrain = self.t.pending(); original = self.q.cycle(); counts = self.counts()
                view = self.t.later(terrain, changes)
                self.waits(view)
                state = self.q.cycle()
                self.assertEqual((original.job_id, original.continuation_deadline_ns, original.prefix, counts),
                                 (state.job_id, state.continuation_deadline_ns, state.prefix, self.counts()),
                                 'the wait refreshes nothing')
                for _ in range(80):
                    self.observe(terrain)
                    ready, command = self.h.tick()
                    if ready: break
                self.assertEqual((1, MOVE, 3), (ready, command.kind, command.direction))
                self.assertLessEqual(command.deadline_ns, original.continuation_deadline_ns)

    def test_a_reading_that_changes_the_plan_withdraws_the_reserved_step(self):
        for name in ('beside the destination', 'destination reads gold'):
            with self.subTest(change=name):
                self.fresh(); terrain = self.t.pending(); original = self.q.cycle()
                for _ in range(80):
                    self.observe(terrain)
                    ready, old = self.h.tick()
                    if ready: break
                self.assertEqual((1, MOVE, 3), (ready, old.kind, old.direction))
                counts = self.counts()
                view = self.t.later(terrain, self.CHANGES[name])
                self.observe(view)
                self.assert_withdrawn(old, SCREEN, counts)
                self.waits(view, frames=40)
                self.assertEqual(1, len([e for e in self.h.events() if e.command.kind == MOVE and not e.begin_ns]),
                                 'nothing is reserved on a frame its send would refuse')

    def test_a_missed_window_withdraws_the_reserved_step(self):
        for how in ('tick', 'begin', 'complete'):
            with self.subTest(how=how):
                self.fresh(); terrain = self.t.pending(); original = self.q.cycle()
                for _ in range(80):
                    self.observe(terrain)
                    ready, old = self.h.tick()
                    if ready: break
                self.assertEqual((1, MOVE, 3), (ready, old.kind, old.direction))
                counts = self.counts()
                if how == 'tick':
                    self.past(old); self.assertEqual(0, self.h.tick()[0])
                elif how == 'begin':
                    self.refuse_late(old)
                else:
                    self.unsent_late(old)
                self.assert_withdrawn(old, CAPTURE if how == 'complete' else 9, counts)
                for _ in range(120):
                    self.observe(terrain)
                    ready, new = self.h.tick()
                    self.assertNotEqual(7, self.q.cycle().state)
                    if ready: break
                self.assertEqual((1, MOVE, 3), (ready, new.kind, new.direction))
                self.assertGreater(new.id, old.id)
                self.assertLessEqual(new.deadline_ns, original.continuation_deadline_ns)

    def test_changed_goods_evidence_or_a_moved_picture_ends_the_observation_as_before(self):
        for fault in ('item lost', 'protection gained', 'moved picture'):
            with self.subTest(fault=fault):
                self.fresh(); terrain = self.t.pending(); counts = self.counts()
                view = deepcopy(terrain)
                if fault == 'item lost':
                    view.tiles[(-3, -4)] = 'floor'; view.protected.discard((-4, -4))
                elif fault == 'protection gained': view.protected.add((5, 0))
                else: view.signature = fixture.translated(terrain, 3).signature
                self.observe(view)
                self.assert_ended(counts)

    def test_the_continuation_deadline_ends_the_wait(self):
        terrain = self.t.pending(); original = self.q.cycle(); counts = self.counts()
        view = self.t.later(terrain, self.CHANGES['beside the destination'])
        while self.h.now <= original.continuation_deadline_ns and self.q.cycle().state != 7:
            self.h.now += 40_000_000
            self.observe(view)
            ready, command = self.h.tick()
            self.assertFalse(ready and command.kind == MOVE)
        self.assertEqual((7, counts), (self.q.cycle().state, self.counts()))
        self.assertLessEqual(self.h.now, original.continuation_deadline_ns + 80_000_000)


if __name__ == '__main__':
    unittest.main()
