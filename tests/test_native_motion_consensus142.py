"""TEST142: one camera shift agreed by most tile-sized blocks.

General rule: a camera move shifts the whole picture by the same amount.
Lighting changes, dark areas and newly revealed objects change only some of
the picture.  When every earlier motion rule leaves UNKNOWN, the shift that
most textured blocks independently agree on (each block compared with its
own mean and contrast) is the camera shift.

These Scenes are generated; they contain no phone pixels.  The received
real images are measured locally with ``tools/real_corpus.py``.
"""
import ctypes as C
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from tests.test_native_controller import Scene

CORE = Path(__file__).resolve().parents[1] / 'patches/loopctrl/ngg2'
W, H = 224, 104
UNKNOWN, MOVED, BLOCKED, DOOR_OPENED, TERRAIN_OPENED = 0, 1, 2, 3, 4
DIRS = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}


class Motion(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('kind', 'dx', 'dy')]


def cell(x, y):
    return (y + 5) * 23 + x + 11


def scene(signature):
    out = Scene(abi_version=1, struct_size=C.sizeof(Scene), state=2, gold_state=1)
    out.tiles[:] = [1] * 230
    out.signature[:] = bytes(signature)
    return out


def textured_world(seed, lit=None, columns=9):
    """Noise in the first ``columns`` of every 9x9 block inside ``lit``.

    The rest of a lit block is flat grey and everything else is dark, so a
    small ``columns`` gives a lit room with little texture.
    """
    rng = random.Random(seed)
    world = bytearray([3] * (W * H))
    for by in range(0, H // 9 + 1):
        for bx in range(0, W // 9 + 1):
            if lit is not None and (bx, by) not in lit:
                continue
            for y in range(by * 9, min(by * 9 + 9, H)):
                for x in range(bx * 9, min(bx * 9 + 9, W)):
                    world[y * W + x] = rng.randrange(40, 140) if x - bx * 9 < columns else 70
    return world


def shifted(world, sx, sy, fill=3):
    """The camera moved: content at (x, y) is drawn at (x + sx, y + sy)."""
    out = bytearray([fill] * (W * H))
    for y in range(H):
        for x in range(W):
            xx, yy = x + sx, y + sy
            if 0 <= xx < W and 0 <= yy < H:
                out[yy * W + xx] = world[y * W + x]
    return out


def relight(image, x0, x1, gain, offset, seed=None, reveal=()):
    """Brighten one vertical band and draw unrelated content in some blocks."""
    out = bytearray(image)
    for y in range(H):
        for x in range(x0, x1):
            out[y * W + x] = max(0, min(255, int(out[y * W + x] * gain) + offset))
    rng = random.Random(seed)
    for bx, by in reveal:
        for y in range(by * 9, by * 9 + 9):
            for x in range(bx * 9, bx * 9 + 9):
                out[y * W + x] = rng.randrange(20, 230)
    return out


LIT_FEW = {(bx, by) for bx in (6, 7, 8) for by in (3, 4)} | {(15, 3), (16, 3)}
# The screen brightens left of the player row and highlights clip at 255.
RELIGHT = dict(x0=40, x1=179, gain=2.2, offset=40)
REVEALED = ((5, 2), (6, 2), (5, 3), (6, 3), (7, 2), (7, 3))


class NativeMotionConsensus142Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='test142-consensus-')
        cls.libraries = {}
        source = Path(os.environ.get('NECRO142_NAVIGATION', CORE / 'NG2Navigation.c'))
        for name, flags in (('o0', ['-O0']), ('strict_o2', ['-O2', '-fno-fast-math', '-ffp-contract=off'])):
            path = Path(cls.temp.name) / (name + '.so')
            subprocess.run(['cc', '-std=c99', *flags, '-Wall', '-Wextra', '-Werror', '-pedantic',
                            '-I', str(CORE), '-fPIC', '-shared', str(source), '-lm', '-o', str(path)],
                           check=True, capture_output=True)
            lib = C.CDLL(str(path))
            lib.ng2_motion.argtypes = [C.POINTER(Scene), C.POINTER(Scene), C.c_int32, C.POINTER(Motion)]
            lib.ng2_motion.restype = C.c_int
            cls.libraries[name] = lib
        # The same core without the TEST142 rules: a negative below is only a
        # test of this rule when the earlier rules alone leave it UNKNOWN.
        from tests.native_layers import earlier_rules_core
        earlier = earlier_rules_core(CORE)
        path = Path(cls.temp.name) / 'earlier.so'
        subprocess.run(['cc', '-std=c99', '-O0', '-I', str(earlier), '-fPIC', '-shared',
                        str(earlier / 'NG2Navigation.c'), '-lm', '-o', str(path)], check=True, capture_output=True)
        cls.earlier = C.CDLL(str(path))
        cls.earlier.ng2_motion.argtypes = [C.POINTER(Scene), C.POINTER(Scene), C.c_int32, C.POINTER(Motion)]
        cls.earlier.ng2_motion.restype = C.c_int

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def motion(self, before, after, direction):
        results = set()
        for lib in self.libraries.values():
            out = Motion()
            self.assertEqual(lib.ng2_motion(C.byref(before), C.byref(after), direction, C.byref(out)), 1)
            results.add((out.kind, out.dx, out.dy))
        self.assertEqual(len(results), 1, 'O0 and strict O2 must agree')
        return results.pop()

    def earlier_motion(self, before, after, direction):
        out = Motion()
        self.assertEqual(self.earlier.ng2_motion(C.byref(before), C.byref(after), direction, C.byref(out)), 1)
        return (out.kind, out.dx, out.dy)

    def move(self, world, direction, amount=9):
        dx, dy = DIRS[direction]
        return shifted(world, -dx * amount, -dy * amount)

    # --- the real failures, as general geometry -------------------------

    def test_dark_room_move_with_few_textured_pixels_is_moved(self):
        # be12f492 152->160: decisive whole-picture match, but too little
        # texture for the old 300-pixel support rule.
        for direction in DIRS:
            world = textured_world(142 + direction, LIT_FEW, columns=3)
            got = self.motion(scene(world), scene(self.move(world, direction)), direction)
            self.assertEqual(got, (MOVED,) + DIRS[direction], direction)

    def test_move_while_part_of_the_screen_lights_up_is_moved(self):
        # 7a83a903 104->112 and dc813817: the shop or room lights up while the
        # camera moves one tile; the global gain no longer fits all pixels.
        for direction in DIRS:
            world = textured_world(1420 + direction)
            after = relight(self.move(world, direction), seed=direction, reveal=REVEALED, **RELIGHT)
            got = self.motion(scene(world), scene(after), direction)
            self.assertEqual(got, (MOVED,) + DIRS[direction], direction)

    def test_still_picture_while_part_of_the_screen_lights_up_is_blocked(self):
        # d56ff259 223->224: the camera stayed while the light changed.
        world = textured_world(14201)
        after = relight(world, seed=7, reveal=REVEALED, **RELIGHT)
        for direction in DIRS:
            self.assertEqual(self.motion(scene(world), scene(after), direction), (BLOCKED, 0, 0), direction)

    def test_still_dark_room_is_blocked_and_an_opened_door_keeps_its_kind(self):
        world = textured_world(14202, LIT_FEW, columns=3)
        before, after = scene(world), scene(world)
        self.assertEqual(self.motion(before, after, 1), (BLOCKED, 0, 0))
        before.tiles[cell(-1, 0)] = 5
        after.tiles[cell(-1, 0)] = 1
        after.tiles[cell(-1, -1)] = after.tiles[cell(-1, 1)] = 2
        self.assertEqual(self.motion(before, after, 1)[0], DOOR_OPENED)

    # --- what the rule must never accept --------------------------------

    def test_half_finished_camera_move_is_never_moved(self):
        for direction in DIRS:
            world = textured_world(14210 + direction, LIT_FEW)
            for amount in (3, 4, 5):
                kind, _, _ = self.motion(scene(world), scene(self.move(world, direction, amount)), direction)
                self.assertNotEqual(kind, MOVED, (direction, amount))
                self.assertNotEqual(kind, BLOCKED, (direction, amount))

    def test_move_in_another_direction_is_never_moved(self):
        for direction in DIRS:
            world = textured_world(14220 + direction, LIT_FEW)
            for actual in DIRS:
                if actual == direction:
                    continue
                kind, _, _ = self.motion(scene(world), scene(self.move(world, actual)), direction)
                self.assertNotIn(kind, (MOVED, BLOCKED), (direction, actual))

    def test_a_dark_room_shift_of_another_direction_or_amount_is_never_moved(self):
        # With little texture the earlier rules leave every pair UNKNOWN, so
        # the block vote decides: only exactly one tile in the commanded
        # direction is a move.
        for direction in DIRS:
            world = textured_world(14280 + direction, LIT_FEW, columns=3)
            for actual in DIRS:
                for amount in ((3, 4, 5, 8, 9, 18) if actual == direction else (9,)):
                    pair = scene(world), scene(self.move(world, actual, amount))
                    label = (direction, actual, amount)
                    self.assertEqual(self.earlier_motion(*pair, direction), (UNKNOWN, 0, 0), label)
                    expected = (MOVED,) + DIRS[direction] if (actual, amount) == (direction, 9) else (UNKNOWN, 0, 0)
                    self.assertEqual(self.motion(*pair, direction), expected, label)

    def test_agreement_of_fewer_than_half_of_the_textured_blocks_stays_unknown(self):
        # Only a strip around the player moved one tile; the rest of a dimly
        # textured room was replaced by unrelated content.  The strip wins
        # the vote by the margin, but most textured blocks agree with no
        # shift, so the picture as a whole has not shown a camera move.
        lit = {(bx, by) for bx in range(5, 20) for by in range(2, 9)}
        for direction in DIRS:
            world = textured_world(14290 + direction, lit, columns=3)
            moved = self.move(world, direction)
            after = textured_world(99000 + direction, lit, columns=3)
            for y in range(H):
                for x in range(85, 139):
                    after[y * W + x] = moved[y * W + x]
            pair = scene(world), scene(after)
            self.assertEqual(self.earlier_motion(*pair, direction), (UNKNOWN, 0, 0), direction)
            self.assertEqual(self.motion(*pair, direction), (UNKNOWN, 0, 0), direction)

    def test_repeating_tiles_do_not_turn_a_still_picture_into_a_move(self):
        # Every block equals its neighbours: the one-tile shift matches as
        # well as the zero shift, so no shift wins by the required margin.
        rng = random.Random(14230)
        tile = [rng.randrange(40, 140) for _ in range(81)]
        world = bytearray(W * H)
        for y in range(H):
            for x in range(W):
                world[y * W + x] = tile[(y % 9) * 9 + x % 9]
        for direction in DIRS:
            kind, _, _ = self.motion(scene(world), scene(world), direction)
            self.assertNotEqual(kind, MOVED, direction)

    def test_too_few_blocks_stay_unknown(self):
        lit = {(7, 3), (8, 3), (15, 3)}
        for direction in DIRS:
            world = textured_world(14240 + direction, lit)
            got = self.motion(scene(world), scene(self.move(world, direction)), direction)
            self.assertEqual(got, (UNKNOWN, 0, 0), direction)

    def test_a_move_into_anything_but_an_unprotected_floor_is_never_moved(self):
        # The player cannot walk into a wall, a door, an unseen cell or an
        # item, whatever the pixels say.
        for direction in DIRS:
            world = textured_world(14260 + direction, LIT_FEW, columns=3)
            dx, dy = DIRS[direction]
            for kind in (0, 2, 3, 4, 5, 6, 'protected'):
                before, after = scene(world), scene(self.move(world, direction))
                if kind == 'protected':
                    before.protected_cells[cell(dx, dy)] = 1
                else:
                    before.tiles[cell(dx, dy)] = kind
                got = self.motion(before, after, direction)
                self.assertNotEqual(got[0], MOVED, (direction, kind))

    def test_the_player_must_stand_on_an_unprotected_floor_in_both_frames(self):
        world = textured_world(14270, LIT_FEW, columns=3)
        for side in (0, 1):
            for kind in (0, 2, 3, 4, 5, 6, 'protected'):
                for direction, amount in ((1, 9), (1, 0)):
                    pair = [scene(world), scene(self.move(world, direction, amount))]
                    if kind == 'protected':
                        pair[side].protected_cells[cell(0, 0)] = 1
                    else:
                        pair[side].tiles[cell(0, 0)] = kind
                    self.assertEqual(self.motion(*pair, direction), (UNKNOWN, 0, 0), (side, kind, amount))

    def test_half_of_the_blocks_disagreeing_stays_unknown(self):
        # Left half moved one tile, right half stayed: no majority.
        for direction in (1, 2):
            world = textured_world(14250 + direction)
            moved = self.move(world, direction)
            after = bytearray(world)
            for y in range(H):
                for x in range(0, 110):
                    after[y * W + x] = moved[y * W + x]
            kind, _, _ = self.motion(scene(world), scene(after), direction)
            self.assertNotIn(kind, (MOVED, BLOCKED), direction)

    # --- the product: earlier rules first, then this rule ----------------

    def test_scenes_outside_an_earlier_rules_domain_get_the_constructed_answer(self):
        # Each earlier rule refuses these scenes on its own (its guard tests
        # compile tests/native_layers.py).  The scenes are built as one-tile
        # moves and still pictures; the product now reports what was built,
        # as on the received images where goods appeared (7a83a903 104->112)
        # or the gold state changed (be12f492 152->158) during a real move.
        from copy import deepcopy
        from tests.test_native_motion067 import procedural_pair
        from tests.test_native_static075 import stationary_pair
        for direction in DIRS:
            before, after = procedural_pair(direction)
            for side in (0, 1):
                for field, value in (('goods', 1), ('goods', 2), ('gold_state', 0), ('gold_state', 1)):
                    pair = [deepcopy(before), deepcopy(after)]
                    setattr(pair[side], field, value)
                    self.assertEqual(self.motion(*pair, direction), (MOVED,) + DIRS[direction],
                                     (direction, side, field, value))
                    still = stationary_pair()
                    setattr(still[side], field, value)
                    self.assertEqual(self.motion(*still, direction), (BLOCKED, 0, 0),
                                     (direction, side, field, value))

    def test_the_earlier_rules_switch_is_never_set_by_a_product_build(self):
        root = CORE.parents[2]
        from tests.native_layers import MACRO
        navigation = (CORE / 'NG2Navigation.c').read_text(encoding='utf-8')
        self.assertEqual(navigation.count('#ifdef %s\n' % MACRO), 1)
        self.assertNotIn('#define %s' % MACRO, navigation)
        for folder in ('patches', 'Scripts', '.github', 'tools'):
            for path in sorted((root / folder).rglob('*')) if (root / folder).exists() else ():
                if path.is_file() and path != CORE / 'NG2Navigation.c' and path.suffix in (
                        '.c', '.h', '.m', '.swift', '.py', '.sh', '.yml', '.yaml', '.json', '.pbxproj',
                        '.xcconfig', '.plist', '.txt'):
                    self.assertNotIn(MACRO, path.read_text(encoding='utf-8', errors='replace'), path)


if __name__ == '__main__':
    unittest.main()
