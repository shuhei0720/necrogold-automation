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
tap does (``touch(kind, direction, game)``; return False and nothing happens),
``crack`` the cracked wall the picture reading reports (``crack(scene, game)``:
kind, x, y or None).
"""
import ctypes as C
import random

from tests import native_core as core

MS = 1_000_000
SECOND = 1_000 * MS
BEAT = 520 * MS
LEAD = 150 * MS
LEFT, RIGHT, UP, DOWN = 1, 2, 3, 4
PAUSE, RESTART, MOVE = 2, 3, 4
FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = 1, 2, 3, 4, 5, 6
UNKNOWN_GOODS, PART, WHOLE = 0, 1, 2
UNKNOWN, CANDIDATE, TARGET, NEGATIVE = 0, 1, 2, 3
VECTORS = {LEFT: (-1, 0), RIGHT: (1, 0), UP: (0, -1), DOWN: (0, 1)}
TILES = {'@': FLOOR, '.': FLOOR, ',': FLOOR, '#': STONE, 'd': DIRT, 'G': GOLD, 'g': GOLD, 'D': DOOR, 'I': ITEM}
HIDDEN = ',Ig'
GREYS = bytes(20 + value % 80 for value in range(256))
WIDTH, HEIGHT, CELL = 224, 104, 9
REASONS = {0: 'none', 1: 'goods', 2: 'cancelled', 3: 'foreground', 4: 'locked', 5: 'owner', 6: 'capture', 7: 'stale', 8: 'beat',
           9: 'late', 10: 'movement', 11: 'unknown input', 12: 'no path', 13: 'partial goods', 14: 'limit', 15: 'session',
           16: 'restart', 17: 'screen', 18: 'generation', 19: 'heartbeat', 20: 'geometry', 21: 'crack'}


def index(x, y):
    return (y + 5) * 23 + x + 11


class Level:
    def __init__(self, rows, seed=1, ring=False):
        self.rows, self.seed = rows, seed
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
        self.texture = noise.randbytes(self.stride * (HEIGHT + 2 * self.margin)).translate(GREYS)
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
        s = core.Scene(abi_version=1, struct_size=C.sizeof(core.Scene), state=2, gold_state=1, restart_label=0)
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
        whole = len(items) == 3 and all(-6 <= x <= 6 and -2 <= y <= 2 for x, y in items)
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
    value = core.Result(abi=1, size=C.sizeof(core.Result), outcome=outcome, coverage=1, selected_row=-1, selected_partial=-1,
                   started_ns=started, finished_ns=started + 1)
    if outcome == NEGATIVE:
        value.coverage = 2
        core.absence_proof(value, scene)
    elif outcome in (TARGET, CANDIDATE):
        value.row_count, value.selected_row = 1, 0
        value.rows[0].outcome, value.rows[0].word_slot = outcome, -1
        for number, slot in enumerate(value.rows[0].slots):
            slot.slot = number
        value.rows[0].slots[0].kind = value.rows[0].slots[0].outcome = 1
    return value


def readable(scene):
    """The judgement calls the ring absent only with three items in one row and gold in sight."""
    items = [i for i in range(230) if scene.tiles[i] == ITEM]
    return scene.gold_state >= 2 and GOLD in scene.tiles and items == list(range(items[0], items[0] + 3))


class Game:
    """One run of the app: the pictures, the taps and the judgement of the goods."""
    PICTURE_EVERY, PICTURE_TAKES, TAP_TAKES, TAP_ANSWER, JUDGE_TAKES = 40 * MS, 25 * MS, 30 * MS, 75 * MS, 50 * MS

    def __init__(self, test, *levels, first=True, see=None, touch=None, judge=None, crack=None, lasts=2000 * SECOND):
        """The app's run.  The first of a series restarts the level it finds before
        anything else (``first``); each later one begins on the level the last shop left.
        The series ends after ``lasts``."""
        self.test = test
        self.lib = getattr(test, 'lib', None) or core.library()  # test.lib: a core broken on purpose
        self.levels, self.number = list(levels), 0
        self.see, self.touch, self.judge, self.crack = see, touch, judge, crack
        self.now = self.started = 100 * SECOND
        self.paused = first
        self.engine = self.lib.ng2_controller_create_cycle(self.now)
        test.assertTrue(self.engine)
        test.addCleanup(self.lib.ng2_controller_destroy, self.engine)
        test.assertEqual(1, self.lib.ng2_controller_enable_irregular(self.engine))
        test.assertEqual(1, self.lib.ng2_controller_enable_continuous(self.engine, int(not first), self.now + lasts))
        if first:
            test.assertEqual(1, self.lib.ng2_controller_enable_initial_restart(self.engine))
        self.prefix = self.serial = 0
        self.next_picture, self.taking, self.pictures = self.now, None, {}
        self.command = self.tap = self.worker = None
        self.log, self.judgements, self.taps, self.begun, self.cracks = [], [], [], [], []
        self.foreground, self.locked, self.owner, self.answer = 1, 0, 1, 1  # what the app tells with every call

    @property
    def level(self):
        while self.number >= len(self.levels):  # the last one again, drawn anew
            self.levels.append(Level(self.levels[-1].rows, self.levels[-1].seed + 1000, self.levels[-1].ring))
        return self.levels[self.number]

    def status(self):
        out = core.Status()
        self.lib.ng2_controller_status(self.engine, C.byref(out))
        return out

    def cycle(self):
        out = core.Cycle()
        self.lib.ng2_controller_cycle_status(self.engine, C.byref(out))
        return out

    def events(self):
        out = (core.Event * 64)()
        return list(out)[:self.lib.ng2_controller_events(self.engine, out, 64)]

    @property
    def end(self):
        status = self.status()
        return REASONS[status.reason] if status.terminal else None

    @property
    def qualified(self):
        """The shop held no ring, that is on disk, and the next level is there."""
        out = core.Continuous()
        self.lib.ng2_controller_continuous_status(self.engine, C.byref(out))
        return bool(out.qualified)

    def picture(self):
        middle = self.now + self.PICTURE_TAKES // 2
        if self.paused:
            scene = core.Scene(abi_version=1, struct_size=C.sizeof(core.Scene), state=1, restart_label=1)
        else:
            scene = self.level.scene(middle)
        return (self.see(scene, self) or scene) if self.see else scene

    def observe(self, taken):
        start, prefix, busy, scene = taken
        self.serial += 1
        steady = int(prefix == self.prefix and not busy and not self.tap)
        self.pictures[self.serial] = scene
        self.pictures.pop(self.serial - 60, None)
        seen = getattr(scene, 'companion', None) or core.none()
        if scene.state == 2 and not seen.kind:
            seen.hud_mask = 15
        self.lib.ng2_controller_observe_irregular_at(self.engine, C.byref(scene), C.byref(seen), self.serial, start,
                                                     start + self.PICTURE_TAKES, self.prefix, steady, self.now)
        found = self.crack(scene, self) if self.crack else None
        if found and self.lib.ng2_controller_crack_at(self.engine, self.serial, self.prefix, *found, 900, self.now):
            self.cracks.append((self.number, *found))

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
            job, _, started, scene = self.worker
            self.worker = None
            outcome = self.judge(scene, self) if self.judge else \
                UNKNOWN if scene.goods != WHOLE else TARGET if self.level.ring else NEGATIVE if readable(scene) else UNKNOWN
            if self.lib.ng2_controller_cycle_assess(self.engine, job.job_id, job.capture_id, job.prefix, self.now,
                                                    C.byref(judged(scene, started, outcome))):
                self.judgements.append(outcome)
        elif not self.worker and value.pending and value.capture_id and not value.worker_started_ns \
                and self.lib.ng2_controller_cycle_worker_begin(self.engine, value.job_id, value.capture_id, value.prefix, self.now):
            self.worker = (value, self.now + self.JUDGE_TAKES, self.now, self.pictures[value.capture_id])  # the work keeps its picture
        if value.pause_capture_id and not value.durable_ns:
            self.lib.ng2_controller_cycle_durable(self.engine, value.job_id, value.capture_id, value.prefix, self.now)
        if value.next_floor_capture_id and value.intent_ns and not value.outcome_ns:
            self.lib.ng2_controller_cycle_outcome_commit(self.engine, value.job_id, value.next_floor_capture_id, self.prefix, self.now)
        status = self.status()
        if self.lib.ng2_controller_restart_yield_ready(self.engine, self.now):
            source = (status.last_capture_id, status.last_capture_start_ns, self.prefix, self.now)
            if self.lib.ng2_controller_restart_yield_permit(self.engine, *source):
                self.lib.ng2_controller_continuous_finish(self.engine, *source)

    def show(self, scene, start, end, steady=1, number=None):
        """One picture by hand; whether the Controller took it."""
        seen, before = core.none(), self.status().accepted_frames
        seen.hud_mask = 15 if scene.state == 2 else 0
        self.serial += 1
        self.lib.ng2_controller_observe_irregular_at(self.engine, C.byref(scene), C.byref(seen), number or self.serial,
                                                     start, end, self.prefix, steady, self.now)
        return self.status().accepted_frames > before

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
                self.test.assertEqual(1, self.lib.ng2_controller_complete(self.engine, command.id, self.now, self.answer))
        self.goods()
        if self.command and not self.tap and self.now >= self.command.not_before_ns:
            command, self.command = self.command, None
            if command.kind == RESTART and self.cycle().restart_command_id == command.id:
                self.lib.ng2_controller_cycle_intent_commit(self.engine, self.cycle().job_id, command.id,
                                                            command.source_capture_id, self.prefix, self.now)
            if self.lib.ng2_controller_begin(self.engine, command.id, self.now, self.foreground, self.locked, self.owner):
                self.tap = (command, self.now, False)
                self.taps.append(command)
                self.begun.append(self.now)
        out = core.Command()
        if self.worker:  # the app asks for nothing while a judgement is at work (waitForCycleAssessmentBeforePause)
            return
        if self.lib.ng2_controller_tick(self.engine, self.now, self.foreground, self.locked, self.owner, C.byref(out)) == 1:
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
