"""A small game for the product's Controller: levels drawn as text, played on a host clock.

The Controller sees what the app gives it (a reading of the picture, the time it
was taken, the answers to its taps) and nothing else.  The level, the player, the
beat and the shop's answer are this module's own: no decision, plan or position
of the Controller enters them.  The picture reading, the clock and the latencies
are made up; it is neither the phone nor the game.

A level is a list of rows.  One character is one cell::

    @ the player on floor   . floor   # stone   d dirt   G gold wall
    D door   g gold wall seen only from inside the shop
    , floor and I a priced item, seen only once the shop's door is open
    a space is a cell the picture does not show

``Game`` plays the levels one after the other.  ``see`` may change every
picture before the Controller gets it (``see(scene, game)``), ``touch`` what a
tap does (``touch(kind, direction, game)``; return False and nothing happens).
"""
import ctypes as C
import random

from tests import test_native_controller as native
from tests import test_native_cycle094 as cycle
from tests import test_native_irregular110 as irregular
from tests.test_native_ring094 import Result

MS = 1_000_000
SECOND = 1_000 * MS
BEAT = 520 * MS
LEAD = 150 * MS
LEFT, RIGHT, UP, DOWN = 1, 2, 3, 4
RESUME, PAUSE, RESTART, MOVE = 1, 2, 3, 4
FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = 1, 2, 3, 4, 5, 6
UNKNOWN_GOODS, PART, WHOLE = 0, 1, 2
UNKNOWN, CANDIDATE, TARGET, NEGATIVE = 0, 1, 2, 3
VECTORS = {LEFT: (-1, 0), RIGHT: (1, 0), UP: (0, -1), DOWN: (0, 1)}
TILES = {'@': FLOOR, '.': FLOOR, ',': FLOOR, '#': STONE, 'd': DIRT, 'G': GOLD, 'g': GOLD, 'D': DOOR, 'I': ITEM}
HIDDEN = ',Ig'
WIDTH, HEIGHT, CELL = 224, 104, 9
REASONS = {0: 'none', 1: 'goods', 2: 'cancelled', 3: 'foreground', 4: 'locked', 5: 'owner', 6: 'capture', 7: 'stale', 8: 'beat',
           9: 'late', 10: 'movement', 11: 'unknown input', 12: 'no path', 13: 'partial goods', 14: 'limit', 15: 'session',
           16: 'restart', 17: 'screen', 18: 'generation', 19: 'heartbeat', 20: 'geometry', 21: 'crack'}


def index(x, y):
    return (y + 5) * 23 + x + 11


class Level:
    def __init__(self, rows, seed=1, ring=False):
        self.cells, self.hidden, self.open, self.ring = {}, {}, False, ring
        for y, row in enumerate(rows):
            for x, mark in enumerate(row):
                if mark == '@':
                    self.player = self.start = (x, y)
                if mark != ' ':
                    (self.hidden if mark in HIDDEN else self.cells)[x, y] = TILES[mark]
        noise = random.Random(seed)
        self.margin = 20 * CELL
        self.stride = WIDTH + 2 * self.margin
        self.texture = bytes(noise.randrange(20, 100) for _ in range(self.stride * (HEIGHT + 2 * self.margin)))
        self.fingerprint = bytes(noise.randrange(256) for _ in range(48))
        self.bought = False

    def at(self, x, y):
        return self.cells.get((x, y), self.hidden.get((x, y), 0) if self.open else 0)

    def press(self, direction):
        """What one key press on the beat does."""
        dx, dy = VECTORS[direction]
        there = (self.player[0] + dx, self.player[1] + dy)
        found = self.at(*there)
        if found in (DOOR, DIRT):
            self.cells[there] = FLOOR
            self.open = self.open or any(self.cells.get((there[0] + a, there[1] + b)) == GOLD for a, b in VECTORS.values())
            return 'opened' if found == DOOR else 'dug'
        if found in (FLOOR, ITEM):
            self.bought = self.bought or found == ITEM
            self.player = there
            return 'moved'
        return 'blocked'

    def scene(self, now):
        px, py = self.player
        s = native.Scene(abi_version=1, struct_size=C.sizeof(native.Scene), state=2, gold_state=1, restart_label=0)
        items = []
        for y in range(-5, 5):
            for x in range(-11, 12):
                tile = self.at(px + x, py + y)
                s.tiles[index(x, y)] = tile
                if tile == GOLD:
                    s.gold_state = 2
                if tile == ITEM:
                    items.append((x, y))
        for x, y in items:
            for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                if -11 <= x + a <= 11 and -5 <= y + b <= 4:
                    s.protected_cells[index(x + a, y + b)] = 1
        whole = len(items) == 3 and all(-6 <= x <= 6 and -2 <= y <= 1 for x, y in items)
        s.goods = WHOLE if whole else PART if items else UNKNOWN_GOODS
        left, top = self.margin + px * CELL - self.start[0] * CELL, self.margin + py * CELL - self.start[1] * CELL
        rows = [self.texture[(top + row) * self.stride + left:(top + row) * self.stride + left + WIDTH] for row in range(HEIGHT)]
        s.signature[:] = b''.join(rows)
        s.fingerprint[:] = self.fingerprint
        s.beat_valid, s.beat_spacing, s.beat_center = 1, 104., 446.
        s.beat_remaining = (-now % BEAT) / BEAT
        return s


def judged(scene, started, outcome):
    """What the image judgement writes about ``scene``."""
    value = Result(abi=1, size=C.sizeof(Result), outcome=outcome, selected_row=-1, selected_partial=-1,
                   started_ns=started, finished_ns=started + 1)
    if outcome == NEGATIVE:
        value.coverage = 2
        cycle.absence_proof(value, scene)
    elif outcome in (TARGET, CANDIDATE):
        value.coverage, value.row_count, value.selected_row = 1, 1, 0
        value.rows[0].outcome, value.rows[0].word_slot = outcome, -1
        for number, slot in enumerate(value.rows[0].slots):
            slot.slot = number
        value.rows[0].slots[0].kind = value.rows[0].slots[0].outcome = 1
    return value


class Game:
    """One run of the app: the pictures, the taps and the judgement of the goods."""
    PICTURE_EVERY, PICTURE_TAKES, TAP_TAKES, TAP_ANSWER, JUDGE_TAKES = 40 * MS, 25 * MS, 30 * MS, 75 * MS, 50 * MS

    def __init__(self, test, *levels, first=True, see=None, touch=None, judge=None):
        """``first`` starts on the pause menu; otherwise on a level's floor, as every run after a shop does."""
        self.test, self.lib = test, library(test)
        self.levels, self.number = list(levels), 0
        self.see, self.touch, self.judge = see, touch, judge
        self.now = self.started = 100 * SECOND
        self.paused, self.first = first, first
        self.engine = self.lib.ng2_controller_create_cycle(self.now)
        test.assertTrue(self.engine)
        test.addCleanup(self.lib.ng2_controller_destroy, self.engine)
        if not first:
            test.assertEqual(1, self.lib.ng2_controller_enable_irregular(self.engine))
            test.assertEqual(1, self.lib.ng2_controller_enable_continuous(self.engine, 1, self.now + 2000 * SECOND))
        self.prefix = self.serial = 0
        self.next_picture, self.taking, self.pictures = self.now, None, {}
        self.command = self.tap = self.worker = None
        self.log, self.judgements, self.taps = [], [], []

    @property
    def level(self):
        return self.levels[min(self.number, len(self.levels) - 1)]

    def status(self):
        out = native.Status()
        self.lib.ng2_controller_status(self.engine, C.byref(out))
        return out

    def cycle(self):
        out = cycle.Cycle()
        self.lib.ng2_controller_cycle_status(self.engine, C.byref(out))
        return out

    def events(self):
        out = (native.Event * 64)()
        return list(out)[:self.lib.ng2_controller_events(self.engine, out, 64)]

    @property
    def end(self):
        status = self.status()
        return REASONS[status.reason] if status.terminal else None

    @property
    def qualified(self):
        """The shop held no ring, that is on disk, and the next level is there."""
        out = irregular_continuous(self)
        return bool(out)

    def picture(self):
        middle = self.now + self.PICTURE_TAKES // 2
        if self.paused:
            scene = native.Scene(abi_version=1, struct_size=C.sizeof(native.Scene), state=1, restart_label=1)
        else:
            scene = self.level.scene(middle)
        return (self.see(scene, self) or scene) if self.see else scene

    def observe(self, taken):
        start, prefix, busy, scene = taken
        self.serial += 1
        steady = int(prefix == self.prefix and not busy and not self.tap)
        self.pictures[self.serial] = scene
        self.pictures.pop(self.serial - 60, None)
        arguments = [self.engine, C.byref(scene)]
        times = [self.serial, start, start + self.PICTURE_TAKES, self.prefix, steady, self.now]
        if self.first:
            self.lib.ng2_controller_observe_at(*arguments, *times)
        else:
            self.lib.ng2_controller_observe_irregular_at(*arguments, C.byref(irregular.none()), *times)

    def act(self, kind, direction):
        if self.touch and self.touch(kind, direction, self) is False:
            return 'nothing'
        if kind == MOVE:
            late = (self.tap[1] + LEAD) % BEAT
            return self.level.press(direction) if min(late, BEAT - late) <= 60 * MS and not self.paused else 'off the beat'
        self.paused = kind == PAUSE
        if kind == RESTART:
            self.number += 1
        return 'done'

    def goods(self):
        value = self.cycle()
        if self.worker and self.now >= self.worker[1]:
            job, _, started = self.worker
            self.worker = None
            scene = self.pictures[job.capture_id]
            outcome = self.judge(scene, self) if self.judge else \
                (TARGET if self.level.ring else NEGATIVE) if scene.goods == WHOLE else UNKNOWN
            if self.lib.ng2_controller_cycle_assess(self.engine, job.job_id, job.capture_id, job.prefix, self.now,
                                                    C.byref(judged(scene, started, outcome))):
                self.judgements.append(outcome)
        elif not self.worker and value.pending and value.capture_id and not value.worker_started_ns \
                and self.lib.ng2_controller_cycle_worker_begin(self.engine, value.job_id, value.capture_id, value.prefix, self.now):
            self.worker = (value, self.now + self.JUDGE_TAKES, self.now)
        if value.pause_capture_id and not value.durable_ns:
            self.lib.ng2_controller_cycle_durable(self.engine, value.job_id, value.capture_id, value.prefix, self.now)
        if value.next_floor_capture_id and value.intent_ns and not value.outcome_ns:
            self.lib.ng2_controller_cycle_outcome_commit(self.engine, value.job_id, value.next_floor_capture_id, self.prefix, self.now)
        status = self.status()
        if not self.first and self.lib.ng2_controller_restart_yield_ready(self.engine, self.now):
            source = (status.last_capture_id, status.last_capture_start_ns, self.prefix, self.now)
            if self.lib.ng2_controller_restart_yield_permit(self.engine, *source):
                self.lib.ng2_controller_continuous_finish(self.engine, *source)

    def step(self):
        """Five milliseconds."""
        self.now += 5 * MS
        if self.taking and self.now >= self.taking[0] + self.PICTURE_TAKES:
            taken, self.taking = self.taking, None
            self.observe(taken)
        if not self.taking and self.now >= self.next_picture:
            self.taking = (self.now, self.prefix, bool(self.tap), self.picture())
            self.next_picture = self.now + self.PICTURE_EVERY
        if self.tap:
            command, begun, done = self.tap
            if not done and self.now >= begun + self.TAP_TAKES:
                result = self.act(command.kind, command.direction)
                self.tap = (command, begun, True)
                self.log.append((command.kind, command.direction, result))
            if self.now >= begun + self.TAP_ANSWER:
                self.tap = None
                self.prefix = command.id
                self.test.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, self.now, 1))
        self.goods()
        if self.command and not self.tap and self.now >= self.command.not_before_ns:
            command, self.command = self.command, None
            if command.kind == RESTART and self.cycle().restart_command_id == command.id:
                self.lib.ng2_controller_cycle_intent_commit(self.engine, self.cycle().job_id, command.id,
                                                            command.source_capture_id, self.prefix, self.now)
            if self.lib.ng2_controller_begin(self.engine, command.id, self.now, 1, 0, 1):
                self.tap = (command, self.now, False)
                self.taps.append(command)
        out = native.Command()
        if self.lib.ng2_controller_tick(self.engine, self.now, 1, 0, 1, C.byref(out)) == 1:
            self.command = out

    def play(self, until=None, seconds=40):
        """Until ``until(game)`` holds or the run ends."""
        limit = self.now + int(seconds * SECOND)
        while self.now < limit and not self.status().terminal and not (until and until(self)):
            self.step()
        self.test.assertFalse(any(level.bought for level in self.levels), 'an item was bought')
        return self

    @property
    def moves(self):
        return [(direction, result) for kind, direction, result in self.log if kind == MOVE]

    @property
    def restarts(self):
        return sum(kind == RESTART for kind, _, _ in self.log)


class Continuous(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32), ('enabled', C.c_int32),
                ('successor_floor', C.c_int32), ('qualified', C.c_int32), ('rest', C.c_byte * 256)]


def irregular_continuous(game):
    out = Continuous()
    game.lib.ng2_controller_continuous_status(game.engine, C.byref(out))
    return out.qualified


def library(test):
    """The product's core; ``test.lib`` is another one where a check breaks it on purpose."""
    lib = getattr(test, 'lib', None)
    if lib is None:
        irregular.NativeIrregular110Tests.setUpClass()
        test.addCleanup(irregular.NativeIrregular110Tests.tearDownClass)
        lib = irregular.NativeIrregular110Tests.lib
    prepare(lib)
    return lib


def prepare(lib):
    pointer, u64, i32 = C.c_void_p, C.c_uint64, C.c_int32
    lib.ng2_controller_create_cycle.argtypes, lib.ng2_controller_create_cycle.restype = [u64], pointer
    lib.ng2_controller_enable_irregular.argtypes = [pointer]
    lib.ng2_controller_enable_continuous.argtypes = [pointer, i32, u64]
    lib.ng2_controller_restart_yield_ready.argtypes = [pointer, u64]
    lib.ng2_controller_restart_yield_permit.argtypes = [pointer] + [u64] * 4
    lib.ng2_controller_continuous_finish.argtypes = [pointer] + [u64] * 4
    lib.ng2_controller_continuous_status.argtypes = [pointer, C.POINTER(Continuous)]
    lib.ng2_controller_observe_at.argtypes = [pointer, C.POINTER(native.Scene)] + [u64] * 4 + [i32, u64]
