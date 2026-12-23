"""TEST164 (FR-163-CRACK-STOP, second version): a cracked dirt wall or hardest wall restarts the level.

The user, 2026-12-23: "as soon as such a crack is found, restart at once
whatever the gold wall says", and after checking the three stops of TEST163:
"the cracked walls look right, so it may restart now".  A report that TEST163
took by stopping the run is now taken by leaving the level: the step that was
only reserved is retired, the game is paused and the level restarted, exactly
as a level with no candidate is left.  What a report needs to be taken is
unchanged and stays tested in tests/test_native_crack163.py.
"""
import ctypes as C
import unittest
from copy import deepcopy

from tests import test_native_controller as native
from tests import test_native_crack163 as crack
from tests import test_native_cycle094 as cycle
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view

DIRT, BRICK, COBBLE = crack.DIRT, crack.BRICK, crack.COBBLE
CRACK = 21
PAUSE, RESTART, MOVE = 2, 3, 4
PHASE_PAUSE, PHASE_FLOOR, PHASE_FINISH = 2, 1, 6
SETTLE = 200_000_002


def crack_records(lib, engine):
    """Every report taken, in order (ng2_controller_crack_record)."""
    read = lib.ng2_controller_crack_record
    read.argtypes, read.restype = [C.c_void_p, C.c_int32, C.POINTER(crack.Crack)], C.c_int32
    found = []
    for index in range(32):
        out = crack.Crack()
        if not read(engine, index, C.byref(out)):
            break
        found.append(out)
    return found


class NativeCrackRestart164Tests(unittest.TestCase):
    S = crack.NativeCrackStop163Tests
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    setUp, status, events, tick, ack, fresh_engine = S.setUp, S.status, S.events, S.tick, S.ack, S.fresh_engine
    all_public_bytes, recovery, recovery_samples = S.all_public_bytes, S.recovery, S.recovery_samples
    motion_wait, scene, observe, fit_clear = S.motion_wait, S.scene, S.observe, S.fit_clear
    next_operation, next_move, moved = S.next_operation, S.next_move, S.moved
    report, record, walking, refused = S.report, S.record, S.walking, S.refused

    def records(self):
        return crack_records(self.lib, self.engine)

    def new_floor(self, terrain, fingerprint):
        out = self.scene(terrain)
        for k in (0, 1, 2, 8, 9, 10):
            out.fingerprint[k] = fingerprint
        return out

    def leave(self, terrain, following, fingerprint=12):
        """PAUSE, RESTART and the new floor: nothing else is sent, and the run goes on."""
        before = self.status()
        pause = self.next_operation(terrain)
        self.assertEqual((PAUSE, 0), (pause.kind, self.status().reason), 'the level is left through the pause screen')
        self.ack(pause)
        self.now += 2
        self.observe(self.scene(terrain, state=1))
        self.assertEqual((0, PHASE_PAUSE), (self.status().terminal, self.status().phase))
        self.now += SETTLE
        self.observe(self.scene(terrain, state=1))
        ready, restart = self.tick()
        self.assertEqual((1, RESTART), (ready, restart.kind))
        self.ack(restart)
        self.now += SETTLE
        self.observe(self.new_floor(following, fingerprint))
        status = self.status()
        self.assertEqual((before.restarts+1, 0, 0, before.inputs, before.moves, 0, 0),
            (status.restarts, status.terminal, status.reason, status.inputs, status.moves, status.x, status.y))

    def test_TEST164_a_report_restarts_the_level_instead_of_stopping(self):
        for kind, cell in ((DIRT, (3, -1)), (BRICK, (3, 1))):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain = self.walking()
                status = self.status()
                capture, prefix = status.last_capture_id, status.last_completed_id
                self.assertEqual(1, self.report(kind=kind, cell=cell, score=968))
                status, record = self.status(), self.record()
                self.assertEqual((0, 0, PHASE_FLOOR, 0, 0),
                    (status.reason, status.terminal, status.phase, status.input_state, status.current_command_id),
                    'the report itself sends nothing and gives no stop reason')
                self.assertEqual((1, C.sizeof(crack.Crack), 1, kind, cell[0], cell[1], 968, capture, prefix, self.now),
                    (record.abi_version, record.struct_size, record.valid, record.kind, record.x, record.y,
                     record.score, record.capture_id, record.prefix, record.at_ns))
                self.leave(terrain, passage.passage_room((-3, 0)))
                self.assertEqual([(kind, cell[0], cell[1], capture)],
                                 [(r.kind, r.x, r.y, r.capture_id) for r in self.records()],
                                 'the record outlives the level it was read on')

    def test_TEST164_the_gold_wall_does_not_keep_the_level(self):
        terrain = native.textured()
        terrain.tiles[(5, -2)] = 'dirt'
        self.assertTrue(terrain.gold)
        for _ in range(27):
            self.now += 100_000_000
            self.observe(self.scene(terrain))
        self.assertEqual((0, 0), (self.status().reason, self.status().terminal))
        self.assertEqual(1, self.report(cell=(5, -2)))
        self.leave(terrain, passage.passage_room((-3, 0)))

    def test_TEST164_a_step_that_was_only_reserved_is_retired(self):
        terrain = self.walking()
        command = self.next_move(terrain)
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        self.assertEqual(1, self.report())
        self.assertEqual((0, 0, 0, 0), (self.status().input_state, self.status().current_command_id,
                                        self.status().inputs, self.status().reason))
        retired = next(e for e in self.events() if e.command.id == command.id)
        self.assertEqual((3, CRACK, 0), (retired.outcome, retired.reason, retired.begin_ns))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, command.id, command.not_before_ns, 1, 0, 1),
            'the retired step cannot be sent')
        self.leave(terrain, passage.passage_room((-3, 0)))
        self.assertEqual(0, len([e for e in self.events() if e.command.kind == MOVE and e.outcome == 2]))

    def test_TEST164_between_two_steps_of_a_walk(self):
        terrain = self.walking()
        terrain = self.moved(terrain, self.next_move(terrain))
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        wall = next(cell for cell, kind in sorted(terrain.tiles.items()) if kind == 'dirt' and cell != (0, 0))
        self.assertEqual(1, self.report(cell=wall))
        self.leave(terrain, passage.passage_room((-3, 0)))

    def test_TEST164_nothing_seen_while_waiting_brings_the_level_back(self):
        """Gold and a passage cancel a restart of a level with no candidate; a cracked level is left all the same."""
        for change in ('gold', 'gold in doubt', 'gold not located', 'passage closed', 'another wall reading'):
            with self.subTest(change=change):
                self.fresh_engine()
                terrain = self.walking()
                self.assertEqual(1, self.report())
                later = deepcopy(terrain)
                if change == 'gold':
                    later.tiles[(-2, -3)] = 'gold'
                    later.gold = {(-2, -3)}
                elif change == 'passage closed':
                    later.tiles[(-3, 0)] = 'dirt'
                elif change == 'another wall reading':
                    later.tiles[(3, -1)] = 'stone'
                frame = self.scene(later)
                if change == 'gold in doubt':
                    frame.gold_state = 0
                elif change == 'gold not located':
                    # Gold colour with no cell to put it on: a walk stops there with NO_PATH.
                    frame.gold_state, frame.gold_peak = 2, 200
                self.now += 10_000_000
                self.observe(frame)
                self.assertEqual((0, 0), (self.status().reason, self.status().terminal))
                self.leave(later, passage.passage_room((-3, 0)))

    def test_TEST164_the_beat_is_not_waited_for_on_a_level_being_left(self):
        with self.subTest('reported at the end of the wait for a beat'):
            terrain = passage.passage_room((-3, 0))
            for step in range(1, 121):  # 12 s with no beat bar to read
                self.now += 99_900_000
                frame = self.scene(terrain)
                frame.beat_valid = 0
                self.observe(frame)
            self.assertEqual((0, 0), (self.status().reason, self.status().terminal))
            self.assertEqual(1, self.report())
            self.now += 50_000_000
            self.observe(self.scene(terrain))
            self.leave(terrain, terrain)
        with self.subTest('reported at the end of the wait after a step'):
            self.fresh_engine()
            terrain = self.walking()
            terrain = self.moved(terrain, self.next_move(terrain))
            for step in range(1, 121):  # the beat is lost: 12 s from the step itself
                self.now += 99_900_000
                frame = self.scene(terrain)
                frame.beat_valid = 0
                self.observe(frame)
                if step <= 6:
                    self.tick()
            self.assertEqual((2, 0, 0, 0), (self.recovery().mode, self.status().input_state,
                                            self.status().reason, self.status().terminal))
            wall = next(cell for cell, kind in sorted(terrain.tiles.items()) if kind == 'dirt' and cell != (0, 0))
            self.assertEqual(1, self.report(cell=wall))
            self.now += 1_000_000_000
            self.observe(self.scene(terrain))
            self.leave(terrain, passage.passage_room((-3, 0)))
        with self.subTest('a beat bar that jumps about'):
            self.fresh_engine()
            terrain = self.walking()
            self.assertEqual(1, self.report())
            for step in range(30):
                self.now += 100_000_000
                frame = self.scene(terrain)
                if step > 14:
                    frame.beat_remaining = frame.beat_spacing*(step*7 % 10)/10
                self.observe(frame)
            self.assertEqual((0, 0), (self.status().reason, self.status().terminal))
            self.leave(terrain, terrain)

    def test_TEST164_one_report_per_level_and_every_level_may_be_reported(self):
        terrain = self.walking()
        self.assertEqual(1, self.report(cell=(3, -1), score=951))
        before = self.all_public_bytes()
        self.assertEqual(0, self.report(cell=(3, -2), score=990), 'the level is being left already')
        self.assertEqual(before, self.all_public_bytes())
        following = passage.passage_room((-3, 0))
        self.leave(terrain, following)
        self.now += SETTLE
        self.observe(self.new_floor(following, 12))
        self.assertEqual(1, self.report(kind=BRICK, cell=(3, -2), score=990), 'the new level is read afresh')
        self.leave(following, passage.passage_room((0, -3)), fingerprint=0)
        self.assertEqual([(1, DIRT, 3, -1, 951), (1, BRICK, 3, -2, 990)],
                         [(r.valid, r.kind, r.x, r.y, r.score) for r in self.records()])
        self.assertEqual(990, self.record().score, 'the single query gives the latest')

    def test_TEST164_the_new_level_is_walked_as_usual(self):
        terrain = self.walking()
        self.assertEqual(1, self.report())
        following = passage.passage_room((-3, 0))
        self.leave(terrain, following)
        self.fit_clear(following)
        command = self.next_operation(following)
        self.assertEqual((MOVE, 1), (command.kind, command.direction))

    def test_TEST164_a_report_after_the_twelfth_restart_is_not_taken(self):
        closed = passage.passage_room(mouth=None)
        fingerprint = 0
        self.observe(self.scene(closed))
        for _ in range(12):
            ready, pause = self.tick()
            self.assertEqual((1, PAUSE), (ready, pause.kind))
            self.ack(pause)
            self.now += SETTLE
            self.observe(self.scene(closed, state=1))
            ready, restart = self.tick()
            self.assertEqual((1, RESTART), (ready, restart.kind))
            self.ack(restart)
            fingerprint = 12-fingerprint
            last = self.status().restarts == 11
            following = passage.passage_room((-3, 0)) if last else closed
            for _ in range(2):  # the changed floor, and one frame past the settling of the screen
                self.now += SETTLE
                self.observe(self.new_floor(following, fingerprint))
        self.assertEqual((12, 0, 0), (self.status().restarts, self.status().reason, self.status().terminal))
        self.refused()
        self.assertEqual([], self.records())
        self.fit_clear(following)
        self.assertEqual(MOVE, self.next_operation(following).kind, 'the level is played as before')

    def test_TEST164_records_are_read_only_and_bounded(self):
        terrain = self.walking()
        read = self.lib.ng2_controller_crack_record
        self.assertEqual([], self.records())
        self.assertEqual(1, self.report())
        before = self.all_public_bytes()
        out = crack.Crack()
        C.memset(C.byref(out), 0xa5, C.sizeof(out))
        for index in (-1, 1, 12, 2**31-1):
            with self.subTest(index=index):
                self.assertEqual(0, read(self.engine, index, C.byref(out)))
        self.assertEqual(0, read(None, 0, C.byref(out)))
        self.assertEqual(0, read(self.engine, 0, None))
        self.assertEqual(1, read(self.engine, 0, C.byref(out)))
        self.assertEqual(before, self.all_public_bytes())
        del terrain


class CycleCrackRestart164Tests(unittest.TestCase):
    """The profile the phone runs: goods keep their priority while a cracked level is being left."""
    S = cycle.NativeCycle094Tests
    setUpClass = classmethod(S.setUpClass.__func__)
    tearDownClass = classmethod(S.tearDownClass.__func__)
    setUp, cycle, assess = S.setUp, S.cycle, S.assess

    def waiting(self):
        h = self.h
        terrain = passage.passage_room((-3, 0))
        for _ in range(3):
            h.now += 100_000_000
            self.assertEqual(1, h.observe(h.scene(state=2, gold=1, terrain=terrain, beat=True)))
        self.assertEqual(1, crack.report_at(self, (3, -1)))
        return terrain

    def test_TEST164_the_level_is_left_on_the_phones_profile(self):
        h = self.h
        terrain = self.waiting()
        level = self.cycle().level_id
        ready, pause = h.tick()
        self.assertEqual((1, PAUSE, 0), (ready, pause.kind, h.status().reason))
        h.ack(pause)
        h.now += SETTLE
        h.observe(h.scene(state=1))
        ready, restart = h.tick()
        self.assertEqual((1, RESTART), (ready, restart.kind))
        h.ack(restart)
        h.now += SETTLE
        floor = h.scene(state=2, gold=1, terrain=terrain, beat=True)
        for k in (0, 1, 2, 8, 9, 10):
            floor.fingerprint[k] = 12
        h.observe(floor)
        self.assertEqual((1, 0, 0, level+1),
            (h.status().restarts, h.status().reason, h.status().terminal, self.cycle().level_id))
        # A crack and gold with no cell to put it on, both on the new level.
        self.assertEqual(1, crack.report_at(self, (3, -1)))
        unplaced = h.scene(state=2, gold=2, terrain=terrain, beat=True)
        unplaced.gold_peak = 200
        for k in (0, 1, 2, 8, 9, 10):
            unplaced.fingerprint[k] = 12
        h.now += 20_000_000
        h.observe(unplaced)
        ready, command = h.tick()
        self.assertEqual((0, 0), (h.status().reason, h.status().terminal))
        self.assertEqual((1, PAUSE), (ready, command.kind))

    def test_TEST164_goods_that_come_into_view_are_judged_first(self):
        h = self.h
        self.waiting()
        shown = h.scene(state=2, gold=1)
        shown.goods = 2
        h.now += 10_000_000
        h.observe(shown)
        self.assertEqual((1, 1), (self.cycle().pending, h.status().goods))
        ready, command = h.tick()
        self.assertFalse(ready and command.kind == RESTART)
        self.assertEqual(0, h.status().restarts)
        self.assertEqual(0, len([e for e in h.events() if e.command.kind == RESTART]))

    def test_TEST164_a_walk_toward_goods_goes_on_as_usual_after_the_judgement(self):
        """Goods partly in view end the leaving: the walk to see the rest reads the beat and steps again."""
        h = self.h
        terrain, retired = h.continuous_walk(moves=1, direction=1)
        self.assertEqual(1, crack.report_at(self, (-3, -2)))
        self.assertEqual(0, h.status().input_state)
        terrain.goods = 'partial'
        h.now += 2
        self.assertEqual(1, h.observe(h.scene(state=2, gold=2, terrain=terrain, beat=True)))

        def safe(value):
            value.partial_safe_no_positive = value.partial_count = 1
            value.partial[0].icon_score = value.partial[0].icon_upper_bound = .1
            value.partial[0].icon_score_exact = 1
        self.assess(0, 1, safe)
        self.assertEqual(3, self.cycle().state)
        ready = 0
        for _ in range(28):  # the walk toward the goods has 3 s
            h.now += 100_000_000
            h.observe(h.scene(state=2, gold=2, terrain=terrain, beat=True))
            ready, command = h.tick()
            self.assertEqual((0, 0), (h.status().reason, h.status().terminal))
            if ready:
                break
        self.assertEqual((1, MOVE, 0), (ready, command.kind, h.status().restarts))
        self.assertNotEqual(retired.id, command.id)


if __name__ == '__main__':
    unittest.main()
