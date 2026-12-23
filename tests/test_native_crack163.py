"""TEST163 (FR-163-CRACK-STOP): a cracked dirt wall or hardest wall ends the level.

The user, 2026-12-23: a crack on the hardest wall (brick look) or on a dirt
wall means the level is restarted whatever the gold wall says; a crack on a
stone-mixed wall (cobble look) goes on; a torch may cover part of the crack.
First version: the run stops and shows the reading so that it can be checked.

Two parts are pinned here.  The reading (``ng2_crack_scan_rgba``) on drawn
faces: the wall kind is read twice, from the crack's drawing and from the
wall's own colour, and only an agreeing dirt or hardest-wall reading is a
restart-class crack.  The real images are measured by ``tools/crack_corpus.py``
against ``tests/data/crack_labels.json``.  The controller entry point
(``ng2_controller_crack_at``): the report is taken only on the accepted floor
scene of a level in play, goods keep their priority, and a taken report stops
the run with reason ``crack`` through the ordinary finish (the game is held
with PAUSE, no other input).
"""
import ctypes as C
import re
import unittest
from copy import deepcopy
from pathlib import Path

from tests import test_native_controller as native
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view

CORE = Path(__file__).resolve().parents[1] / 'patches' / 'loopctrl' / 'ngg2'
W, H = 896, 414
DIRT, BRICK, COBBLE = 1, 2, 3
CRACK = 21
PAUSE, MOVE = 2, 4
# Wall colours as the received images show them (r, g, b): a dirt wall, the
# hardest wall and the two tones of a stone-mixed wall (stones on earth).
DIRT_RGB, BRICK_RGB, STONE_RGB = (150, 105, 45), (205, 195, 170), (190, 180, 160)
INK = (12, 8, 5)
FLAME = (250, 150, 30)


class Match(C.Structure):
    _fields_ = [(name, C.c_int32) for name in (
        'x', 'y', 'kind', 'restart', 'score', 'second', 'visible', 'tile', 'brightness', 'stone')] + [
        ('scores', C.c_int32 * 3)]


class Scan(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('found', 'kind', 'x', 'y', 'score', 'visible', 'seen', 'count')] + [
        ('matches', Match * 8)]


class Crack(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('valid', 'kind', 'x', 'y', 'score', 'phase')] + [
        (name, C.c_uint64) for name in ('capture_id', 'prefix', 'at_ns')]


def drawings():
    """The three drawings of the product source: {kind: 36 rows of bit masks}."""
    source = (CORE / 'NG2Perception.c').read_text()
    table = re.search(r'ng2_crack_ink\[3\]\[36\]=\{(.*?)\};', source, re.S).group(1)
    values = [int(value, 16) for value in re.findall(r'0x([0-9a-f]+)ULL', table)]
    assert len(values) == 108
    return {kind: values[36*(kind-1):36*kind] for kind in (DIRT, BRICK, COBBLE)}


class Picture:
    """An opaque 896x414 picture and the scene reading that goes with it."""

    def __init__(self):
        self.pixels = bytearray(bytes((20, 14, 10, 255)) * (W * H))
        self.scene = native.Scene(abi_version=1, struct_size=C.sizeof(native.Scene), state=2, gold_state=1)
        self.scene.tiles[5*23+11] = 1

    def put(self, x, y, colour):
        if 0 <= x < W and 0 <= y < H:
            at = 4 * (y * W + x)
            self.pixels[at:at+3] = bytes(colour)

    def wall(self, cell, colour, tile, second=None):
        """A lit top face (and the cell's reading); ``second`` chequers a stone-mixed wall."""
        x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
        for y in range(36):
            for x in range(36):
                tone = second if second and (x // 6 + y // 6) % 2 else colour
                self.put(x0+x, y0+y, tone)
        self.scene.tiles[(cell[1]+5)*23 + cell[0]+11] = tile
        return self

    def crack(self, cell, rows, dx=0, dy=0, keep=lambda x, y: True):
        x0, y0 = 448 + 36*cell[0] - 18 + dx, 207 + 36*cell[1] - 23 + dy
        for y, row in enumerate(rows):
            for x in range(36):
                if row >> x & 1 and keep(x, y):
                    self.put(x0+x, y0+y, INK)
        return self

    def torch(self, cell, left=11, right=19, top=-8, bottom=10):
        """A flame over the upper middle of the face (its holder hangs below it)."""
        x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
        for y in range(top, bottom):
            for x in range(left, right):
                self.put(x0+x, y0+y, FLAME)
        return self


class NativeCrackReading163Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)

    @classmethod
    def scan_of(cls, picture, scene=None):
        cls.lib.ng2_crack_scan_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t,
                                                 C.POINTER(native.Scene), C.POINTER(Scan)]
        out = Scan()
        raw = bytes(picture.pixels)
        result = cls.lib.ng2_crack_scan_rgba(C.create_string_buffer(raw, len(raw)), len(raw), W*4,
                                             C.byref(picture.scene if scene is None else scene), C.byref(out))
        return result, out

    def found(self, picture):
        result, out = self.scan_of(picture)
        self.assertEqual(0, result)
        return (out.found, out.kind, out.x, out.y) if out.found else None

    def listed(self, picture):
        _result, out = self.scan_of(picture)
        return [(m.kind, m.x, m.y, m.restart) for m in out.matches[:out.count]]

    def test_TEST163_a_crack_on_a_dirt_wall_and_on_the_hardest_wall_is_restart_class(self):
        ink = drawings()
        for kind, colour, tile in ((DIRT, DIRT_RGB, 4), (BRICK, BRICK_RGB, 3)):
            for cell in ((3, -1), (-6, 2), (0, 3), (10, 2)):
                with self.subTest(kind=kind, cell=cell):
                    picture = Picture().wall(cell, colour, tile).crack(cell, ink[kind])
                    self.assertEqual((1, kind, cell[0], cell[1]), self.found(picture))
                    _result, out = self.scan_of(picture)
                    self.assertEqual((1, C.sizeof(Scan), 1000), (out.abi_version, out.struct_size, out.score))
                    self.assertEqual((1, 1000), (out.matches[0].restart, out.matches[0].visible))

    def test_TEST163_a_crack_on_a_stone_mixed_wall_goes_on(self):
        ink = drawings()
        cell = (2, 1)
        for tile in (4, 3):
            with self.subTest(tile=tile):
                picture = Picture().wall(cell, STONE_RGB, tile, second=DIRT_RGB).crack(cell, ink[COBBLE])
                self.assertIsNone(self.found(picture))
                self.assertEqual([(COBBLE, 2, 1, 0)], self.listed(picture))

    def test_TEST163_the_drawing_and_the_wall_colour_must_name_the_same_kind(self):
        ink = drawings()
        cell = (4, 0)
        cases = (
            ('the hardest wall\'s drawing on a stone-mixed wall', BRICK, STONE_RGB, DIRT_RGB),
            ('the dirt drawing on a stone-mixed wall', DIRT, STONE_RGB, DIRT_RGB),
            ('the hardest wall\'s drawing on a dirt wall', BRICK, DIRT_RGB, None),
            ('the dirt drawing on the hardest wall', DIRT, BRICK_RGB, None),
            ('the stone-mixed drawing on a dirt wall', COBBLE, DIRT_RGB, None),
            ('the stone-mixed drawing on the hardest wall', COBBLE, BRICK_RGB, None))
        for name, kind, colour, second in cases:
            with self.subTest(case=name):
                picture = Picture().wall(cell, colour, 4, second=second).crack(cell, ink[kind])
                self.assertIsNone(self.found(picture))
                self.assertTrue(all(not restart for _k, _x, _y, restart in self.listed(picture)))

    def test_TEST163_a_wall_without_a_crack_and_a_partial_drawing_are_no_crack(self):
        ink = drawings()
        cell = (3, -1)
        for kind, colour in ((DIRT, DIRT_RGB), (BRICK, BRICK_RGB)):
            with self.subTest(kind=kind, case='plain wall'):
                self.assertIsNone(self.found(Picture().wall(cell, colour, 4)))
            with self.subTest(kind=kind, case='upper half only'):
                picture = Picture().wall(cell, colour, 4).crack(cell, ink[kind], keep=lambda x, y: y < 15)
                self.assertIsNone(self.found(picture))
            with self.subTest(kind=kind, case='much other dark'):
                picture = Picture().wall(cell, colour, 4).crack(cell, ink[kind])
                x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
                for y in range(4, 12):
                    for x in range(4, 30):
                        picture.put(x0+x, y0+y, INK)
                self.assertIsNone(self.found(picture))

    def test_TEST163_one_pixel_off_is_read_and_three_are_not(self):
        ink = drawings()
        cell = (3, -1)
        for shift, expected in (((1, 0), True), ((-1, 1), True), ((0, -1), True), ((3, 0), False), ((0, 3), False)):
            with self.subTest(shift=shift):
                picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK], *shift)
                self.assertEqual((1, BRICK, 3, -1) if expected else None, self.found(picture))

    def test_TEST163_a_torch_over_part_of_the_crack(self):
        ink = drawings()
        cell = (0, 3)
        picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK]).torch(cell)
        self.assertEqual((1, BRICK, 0, 3), self.found(picture))
        _result, out = self.scan_of(picture)
        self.assertLess(out.visible, 700, 'the flame and its holder hide part of the drawing')
        self.assertGreaterEqual(out.visible, 250)
        with self.subTest(case='a flame from the wall below'):
            picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT]).torch(cell, top=28, bottom=36)
            self.assertEqual((1, DIRT, 0, 3), self.found(picture))
        with self.subTest(case='too little of the drawing in view'):
            picture = Picture().wall(cell, BRICK_RGB, 3).crack(cell, ink[BRICK]).torch(cell, left=4, right=32,
                                                                                  top=-8, bottom=24)
            self.assertIsNone(self.found(picture))
        with self.subTest(case='a gold wall above is no flame'):
            picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT])
            x0, y0 = 448 + 36*cell[0] - 18, 207 + 36*cell[1] - 23
            for y in range(-12, 1):
                for x in range(36):
                    picture.put(x0+x, y0+y, (235, 200, 60))
            _result, out = self.scan_of(picture)
            self.assertEqual((1, 1000), (out.found, out.visible))

    def test_TEST163_only_a_lit_wall_cell_of_a_floor_scene_is_judged(self):
        ink = drawings()
        cell = (3, -1)
        with self.subTest(case='a dark wall'):
            dark = tuple(v // 4 for v in DIRT_RGB)
            self.assertIsNone(self.found(Picture().wall(cell, dark, 4).crack(cell, ink[DIRT])))
        for tile in (0, 1, 2, 5, 6):
            with self.subTest(case='not a wall reading', tile=tile):
                self.assertIsNone(self.found(Picture().wall(cell, DIRT_RGB, tile).crack(cell, ink[DIRT])))
        with self.subTest(case='the player\'s cell'):
            self.assertIsNone(self.found(Picture().wall((0, 0), DIRT_RGB, 4).crack((0, 0), ink[DIRT])))
        with self.subTest(case='under the fixed overlays'):
            self.assertIsNone(self.found(Picture().wall((-10, -4), DIRT_RGB, 4).crack((-10, -4), ink[DIRT])))
        for state in (0, 1):
            with self.subTest(case='not a floor scene', state=state):
                picture = Picture().wall(cell, DIRT_RGB, 4).crack(cell, ink[DIRT])
                picture.scene.state = state
                self.assertEqual((0, 0), (self.scan_of(picture)[0], self.scan_of(picture)[1].found))

    def test_TEST163_the_strongest_restart_class_crack_and_invalid_input(self):
        ink = drawings()
        picture = Picture().wall((3, -1), DIRT_RGB, 4).crack((3, -1), ink[DIRT]) \
            .wall((-4, 2), BRICK_RGB, 3).crack((-4, 2), ink[BRICK], keep=lambda x, y: (x, y) != (20, 14)) \
            .wall((6, 1), STONE_RGB, 4, second=DIRT_RGB).crack((6, 1), ink[COBBLE])
        _result, out = self.scan_of(picture)
        self.assertEqual((1, DIRT, 3, -1, 3, 3), (out.found, out.kind, out.x, out.y, out.seen, out.count))
        self.assertEqual([1, 1, 0], [m.restart for m in out.matches[:3]])
        raw = bytes(picture.pixels)
        buffer = C.create_string_buffer(raw, len(raw))
        scan = self.lib.ng2_crack_scan_rgba
        out = Scan()
        self.assertEqual(-1, scan(buffer, len(raw)-4, W*4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual((0, C.sizeof(Scan)), (out.found, out.struct_size))
        self.assertEqual(-1, scan(buffer, len(raw), W*4-4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual(-1, scan(None, len(raw), W*4, C.byref(picture.scene), C.byref(out)))
        self.assertEqual(-1, scan(buffer, len(raw), W*4, None, C.byref(out)))
        self.assertEqual(-1, scan(buffer, len(raw), W*4, C.byref(picture.scene), None))
        wrong = native.Scene.from_buffer_copy(bytes(picture.scene))
        wrong.struct_size -= 1
        self.assertEqual(-1, scan(buffer, len(raw), W*4, C.byref(wrong), C.byref(out)))


class NativeCrackStop163Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    setUp = native.NativeControllerTests.setUp
    status = native.NativeControllerTests.status
    events = native.NativeControllerTests.events
    tick = native.NativeControllerTests.tick
    ack = native.NativeControllerTests.ack
    fresh_engine = native.NativeControllerTests.fresh_engine
    all_public_bytes = view.NativeView074Tests.all_public_bytes
    recovery = view.NativeView074Tests.recovery
    recovery_samples = view.NativeView074Tests.recovery_samples
    motion_wait = passage.NativePassage072Tests.motion_wait
    scene = passage.NativePassage072Tests.scene
    observe = passage.NativePassage072Tests.observe
    fit_clear = passage.NativePassage072Tests.fit_clear
    next_operation = passage.NativePassage072Tests.next_operation
    next_move = passage.NativePassage072Tests.next_move
    moved = passage.NativePassage072Tests.moved

    def report(self, kind=DIRT, cell=(3, -1), score=950, capture=None, prefix=None, now=None):
        lib, status = self.lib, self.status()
        lib.ng2_controller_crack_at.argtypes = [C.c_void_p, C.c_uint64, C.c_uint64, C.c_int32, C.c_int32,
                                                C.c_int32, C.c_int32, C.c_uint64]
        return lib.ng2_controller_crack_at(self.engine,
            status.last_capture_id if capture is None else capture,
            status.last_completed_id if prefix is None else prefix, kind, cell[0], cell[1], score,
            self.now if now is None else now)

    def record(self):
        self.lib.ng2_controller_crack.argtypes = [C.c_void_p, C.POINTER(Crack)]
        out = Crack()
        self.lib.ng2_controller_crack(self.engine, C.byref(out))
        return out

    def walking(self):
        """A passage room with a dirt wall at (3,*) and a stone wall cell, fitted and ready to walk."""
        terrain = passage.passage_room((-3, 0))
        terrain.tiles[(3, 1)] = 'stone'
        return self.fit_clear(terrain)

    def refused(self, **kwargs):
        before = self.all_public_bytes()
        self.assertEqual(0, self.report(**kwargs))
        self.assertEqual(before, self.all_public_bytes(), 'a refused report changes nothing')
        self.assertEqual(0, self.record().valid)

    def stop(self, terrain):
        """The ordinary finish: the game is held with PAUSE and the run ends with the reason."""
        inputs = self.status().inputs
        pause = self.next_operation(terrain)
        self.assertEqual(PAUSE, pause.kind, 'a stop holds the game with PAUSE and sends nothing else')
        self.ack(pause)
        self.now += 2
        self.observe(self.scene(terrain, state=1))
        for _ in range(8):
            if self.status().terminal:
                break
            self.now += 10_000_000
            self.tick()
        status = self.status()
        self.assertEqual((1, CRACK, 0, inputs), (status.terminal, status.reason, status.goods, status.inputs),
            'the holding PAUSE is not a game input')
        self.assertEqual(PAUSE, self.events()[-1].command.kind)
        name = self.lib.ng2_reason_name
        name.argtypes, name.restype = [C.c_int32], C.c_char_p
        self.assertEqual((b'crack', b'geometry', b'unknown'), (name(status.reason), name(20), name(22)))

    def test_TEST163_a_report_on_the_accepted_floor_stops_the_run_with_the_crack_reason(self):
        for kind, cell in ((DIRT, (3, -1)), (BRICK, (3, 1))):
            with self.subTest(kind=kind):
                self.fresh_engine()
                terrain = self.walking()
                status = self.status()
                capture, prefix, inputs, moves = (status.last_capture_id, status.last_completed_id,
                                                  status.inputs, status.moves)
                self.assertEqual((0, 0), (status.reason, status.terminal))
                self.assertEqual(1, self.report(kind=kind, cell=cell, score=968))
                status, record = self.status(), self.record()
                self.assertEqual((CRACK, 6, 0, inputs, moves),
                    (status.reason, status.phase, status.terminal, status.inputs, status.moves),
                    'the report itself sends nothing: the run is finishing with the crack reason')
                self.assertEqual((1, C.sizeof(Crack), 1, kind, cell[0], cell[1], 968, capture, prefix, self.now),
                    (record.abi_version, record.struct_size, record.valid, record.kind, record.x, record.y,
                     record.score, record.capture_id, record.prefix, record.at_ns))
                self.assertEqual(0, self.report(kind=kind, cell=cell), 'one report is taken')
                self.stop(terrain)
                self.assertEqual(0, self.report(kind=kind, cell=cell))
                self.assertEqual((1, 968), (self.record().valid, self.record().score))

    def test_TEST163_a_reserved_step_that_was_never_sent_is_retired_by_the_stop(self):
        terrain = self.walking()
        command = self.next_move(terrain)
        self.assertEqual((1, command.id), (self.status().input_state, self.status().current_command_id))
        self.assertEqual(1, self.report())
        status = self.status()
        self.assertEqual((0, 0, 0, CRACK), (status.input_state, status.current_command_id, status.inputs,
                                            status.reason))
        self.assertEqual(0, self.lib.ng2_controller_begin(self.engine, command.id, command.not_before_ns, 1, 0, 1),
            'the retired step cannot be sent')
        self.assertEqual(3, self.events()[-1].outcome)
        self.stop(terrain)
        self.assertEqual(0, self.status().moves)

    def test_TEST163_between_steps_of_a_walk(self):
        terrain = self.walking()
        terrain = self.moved(terrain, self.next_move(terrain))
        self.assertEqual((1, 1), (self.status().inputs, self.status().moves))
        wall = next(cell for cell, kind in sorted(terrain.tiles.items()) if kind == 'dirt' and cell != (0, 0))
        self.assertEqual(1, self.report(cell=wall))
        self.assertEqual((wall[0], wall[1]), (self.record().x, self.record().y))
        self.stop(terrain)

    def test_TEST163_only_the_accepted_scene_and_a_wall_cell_of_it(self):
        self.walking()
        status = self.status()
        cases = (
            ('an older capture', dict(capture=status.last_capture_id-1)),
            ('a capture not yet observed', dict(capture=status.last_capture_id+1)),
            ('another prefix', dict(prefix=status.last_completed_id+1)),
            ('a stone-mixed crack', dict(kind=COBBLE)),
            ('no kind', dict(kind=0)),
            ('an unknown kind', dict(kind=4)),
            ('the player\'s cell', dict(cell=(0, 0))),
            ('a floor cell', dict(cell=(1, 0))),
            ('an unread cell', dict(cell=(8, 0))),
            ('outside the view', dict(cell=(12, 0))),
            ('outside the view below', dict(cell=(0, 5))),
            ('a negative score', dict(score=-1)),
            ('a score above one', dict(score=1001)),
            ('a time before the frame', dict(now=1)),
            ('a time out of range', dict(now=2**63)))
        for name, arguments in cases:
            with self.subTest(case=name):
                self.refused(**arguments)
        self.assertEqual(0, self.lib.ng2_controller_crack_at(None, 1, 0, DIRT, 3, -1, 900, self.now))
        self.assertEqual(1, self.report(), 'the same scene still takes a proper report')

    def test_TEST163_goods_in_view_keep_their_priority(self):
        for goods in ('partial', 'visible'):
            with self.subTest(goods=goods):
                self.fresh_engine()
                terrain = self.walking()
                shown = deepcopy(terrain)
                shown.goods = goods
                self.now += 100_000_000
                self.observe(shown)
                self.assertEqual(0, self.report())
                self.assertEqual(0, self.record().valid)
                self.assertNotEqual(CRACK, self.status().reason)

    def test_TEST163_a_pause_screen_and_a_menu_input_take_no_report(self):
        terrain = self.walking()
        self.now += 100_000_000
        self.observe(self.scene(terrain, state=1))
        with self.subTest(case='the accepted scene is the pause screen'):
            self.assertEqual(0, self.report())
            self.assertEqual(0, self.record().valid)
        self.fresh_engine()
        terrain = self.fit_clear(passage.passage_room(mouth=None))
        operation = self.next_operation(terrain)
        self.assertEqual(PAUSE, operation.kind, 'a closed room with no gold is restarted')
        with self.subTest(case='a PAUSE is reserved'):
            self.refused()
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, operation.id, self.now, 1, 0, 1))
        with self.subTest(case='a PAUSE is being sent'):
            self.refused()

    def test_TEST163_a_stopped_run_takes_no_report(self):
        terrain = self.walking()
        self.lib.ng2_controller_cancel(self.engine, self.now, 2)
        self.assertEqual(2, self.status().reason)
        self.assertEqual(0, self.report())
        self.assertEqual((0, 2), (self.record().valid, self.status().reason))
        del terrain


if __name__ == '__main__':
    unittest.main()
