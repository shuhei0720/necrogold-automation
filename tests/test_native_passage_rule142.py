"""TEST142: one rule for a passage mouth in the upper or left wall line.

General rule: the room's upper (y=-3) or left (x=-3) wall line is a real
wall line, one cell of it is not a wall (FLOOR, or UNKNOWN because it is
dark) and has a wall on both sides along the line, and a wall is observed
just outside the line beside that cell.  A wall outside a room is drawn only
when a floor next to it is seen, so that wall is the passage's own wall.
The mouth is then a candidate, and the existing approach walks only on
observed floors toward it; the dark cells stay UNKNOWN.

The first map is the tile classification of the image the user marked
(TEST142 run 044b302b capture 227); no phone pixels are stored here.
"""
import ctypes as C
from copy import deepcopy
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.native_layers import without_far_gold_gap
from tests.test_native_controller import Scene

CORE = Path(__file__).resolve().parents[1] / 'patches/loopctrl/ngg2'
UNKNOWN, FLOOR, GOLD, STONE, DIRT, DOOR, ITEM = range(7)
KIND = {'?': UNKNOWN, '.': FLOOR, 'G': GOLD, 'S': STONE, 'D': DIRT, '|': DOOR, 'I': ITEM, '@': FLOOR}
LEFT_UPPER = 1 << 5     # left wall line, mouth at y=-2
UPPER_LEFT = 1 << 0     # upper wall line, mouth at x=-2

# 044b302b capture 227, columns x=-11..11, rows y=-5..4 (classified tiles).
FRAME_227 = '''
? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? D D D D S D D D S ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? ? ? ? . . . . ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . . D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . @ . . S ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . . S ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . ? S ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . ? ? ? ? D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? . ? ? ? ? . S ? ? ? ? ? ? ? ?
'''


class Decision(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('direction', 'reason', 'target_x', 'target_y', 'obstacle')]


def offset(x, y):
    return (y + 5) * 23 + x + 11


def scene_from(text, gold_state=1):
    rows = [row.split() for row in text.strip().splitlines()]
    assert len(rows) == 10 and all(len(row) == 23 for row in rows)
    out = Scene(abi_version=1, struct_size=C.sizeof(Scene), state=2, gold_state=gold_state)
    out.tiles[:] = [KIND[c] for row in rows for c in row]
    return out


def get(scene, x, y):
    return scene.tiles[offset(x, y)]


def put(scene, x, y, kind):
    scene.tiles[offset(x, y)] = kind


def room():
    """A lit 5x5 room with complete dirt wall lines and dark surroundings."""
    out = Scene(abi_version=1, struct_size=C.sizeof(Scene), state=2, gold_state=1)
    for y in range(-2, 3):
        for x in range(-2, 3):
            put(out, x, y, FLOOR)
    for k in range(-3, 4):
        for x, y in ((k, -3), (k, 3), (-3, k), (3, k)):
            put(out, x, y, DIRT)
    return out


def upper_passage():
    """The upper twin of FRAME_227: dark mouth (-2,-3), outer wall (-3,-4)."""
    out = room()
    put(out, -2, -3, UNKNOWN)
    put(out, -2, -2, UNKNOWN)
    put(out, -3, -4, DIRT)
    return out


# TEST167: gold in sight that lies in no cell now lets the gap be read as a
# mouth (tests/test_native_passage_far_gold167.py); the guard below shows the
# earlier rule on a copy without it.
@without_far_gold_gap('test_protection_gold_goods_or_an_unknown_gold_state_stop_the_rule')
class NativePassageRule142Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='test142-passage-')
        cls.libraries = {}
        for name, flags in (('o0', ['-O0']), ('strict_o2', ['-O2', '-fno-fast-math', '-ffp-contract=off'])):
            path = Path(cls.temp.name) / (name + '.so')
            subprocess.run(['cc', '-std=c99', *flags, '-Wall', '-Wextra', '-Werror', '-pedantic', '-I', str(CORE),
                            '-fPIC', '-shared', str(CORE / 'NG2Navigation.c'), '-lm', '-o', str(path)],
                           check=True, capture_output=True)
            lib = C.CDLL(str(path))
            lib.ng2_passage_candidates.argtypes = [C.POINTER(Scene)]
            lib.ng2_passage_candidates.restype = C.c_uint32
            lib.ng2_choose_passage.argtypes = [C.POINTER(Scene), C.c_int32, C.c_int32, C.c_int32, C.c_int32,
                                               C.POINTER(Decision)]
            lib.ng2_choose_passage.restype = C.c_int
            cls.libraries[name] = lib

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def candidates(self, scene):
        results = set()
        for lib in self.libraries.values():
            before = bytes(scene)
            results.add(lib.ng2_passage_candidates(C.byref(scene)))
            self.assertEqual(before, bytes(scene))
        self.assertEqual(len(results), 1, 'O0 and strict O2 must agree')
        return results.pop()

    def choose(self, scene, mouth):
        results = set()
        for lib in self.libraries.values():
            out = Decision(99, 99, 99, 99, 99)
            length = lib.ng2_choose_passage(C.byref(scene), 0, 0, mouth[0], mouth[1], C.byref(out))
            results.add((length, tuple(getattr(out, n) for n, _ in out._fields_)))
        self.assertEqual(len(results), 1)
        return results.pop()

    # --- positives -------------------------------------------------------

    def test_the_marked_frame_has_a_left_passage_with_a_dark_mouth(self):
        scene = scene_from(FRAME_227)
        self.assertEqual(get(scene, -3, -2), UNKNOWN)
        self.assertTrue(self.candidates(scene) & LEFT_UPPER)

    def test_the_approach_walks_on_observed_floor_toward_the_dark_mouth(self):
        scene = scene_from(FRAME_227)
        length, (direction, _, tx, ty, obstacle) = self.choose(scene, (-3, -2))
        self.assertGreater(length, 0)
        self.assertEqual(obstacle, FLOOR)
        self.assertEqual(get(scene, tx, ty), FLOOR, 'the target is an observed floor')
        self.assertEqual(get(scene, *{1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}[direction]), FLOOR,
                         'the first step enters an observed floor')

    def test_the_upper_wall_line_follows_the_same_rule(self):
        self.assertTrue(self.candidates(upper_passage()) & UPPER_LEFT)

    def test_an_observed_floor_mouth_with_a_dark_inboard_follows_the_same_rule(self):
        scene = scene_from(FRAME_227)
        put(scene, -3, -2, FLOOR)
        self.assertTrue(self.candidates(scene) & LEFT_UPPER)

    def test_earlier_rules_calibration_negatives_that_are_passage_mouths_now_get_their_bit(self):
        # Each earlier rule refused these scenes only because they lack that
        # rule's own fixed support (an orientation, a roof reaching the other
        # half, an opaque mouth, every inside floor).  Each scene is a wall
        # line gap with walls on both sides and the passage's own outer wall,
        # so the general rule reads it as the mouth.  The earlier rules alone
        # still give what their own modules assert.
        from tests import test_native_left_observation106 as left106
        from tests import test_native_navigation120 as cap120
        from tests import test_native_navigation121 as roof121
        from tests import test_native_observed_mouth104 as upper104
        from tests import test_native_occluded_corner097 as corner097
        from tests.native_layers import earlier_rules_core
        def short_inside():
            scene = roof121.split_roof_mouth121(); put(scene, -2, -1, UNKNOWN); return scene
        def short_roof121():
            scene = roof121.split_roof_mouth121(); put(scene, 1, -3, UNKNOWN); return scene
        def dark_capped_mouth():
            scene = cap120.capped_left120(); put(scene, -3, -2, UNKNOWN); return scene
        cases = (
            ('TEST121 split roof, one inside floor dark', short_inside, LEFT_UPPER),
            ('TEST121 split roof, roof end missing', short_roof121, LEFT_UPPER),
            ('TEST120 cap over a dark mouth (the marked 227 shape)', dark_capped_mouth, LEFT_UPPER),
            ('TEST104 upper mouth mirrored to the right', lambda: corner097.transform097(
                upper104.observed_mouth104(), lambda x, y: (-x, y)), 1 << 4),
            ('TEST104 upper mouth transposed to the left line', lambda: corner097.transform097(
                upper104.observed_mouth104(), lambda x, y: (y, x)), LEFT_UPPER),
            ('TEST104 upper mouth one cell right (the 574d16dc 243 shape)', lambda: corner097.transform097(
                upper104.observed_mouth104(), lambda x, y: (x + 1, y)), 1 << 1),
            ('TEST106 left mouth mirrored to the lower half', lambda: left106.transform(
                left106.terrain(False), lambda x, y: (x, -y)), 1 << 9),
            ('TEST097 upper shadow with a roof only in its own half', lambda: corner097.upper_shadow097(
                ((-1, -3), (0, -3)), ((-3, -3), (-3, -2))), UPPER_LEFT),
        )
        earlier = Path(tempfile.mkdtemp(dir=self.temp.name)) / 'earlier.so'
        source = earlier_rules_core(CORE)
        subprocess.run(['cc', '-std=c99', '-O0', '-I', str(source), '-fPIC', '-shared',
                        str(source / 'NG2Navigation.c'), '-lm', '-o', str(earlier)], check=True, capture_output=True)
        old = C.CDLL(str(earlier))
        old.ng2_passage_candidates.argtypes = [C.POINTER(Scene)]
        old.ng2_passage_candidates.restype = C.c_uint32
        for label, build, bit in cases:
            scene = Scene.from_buffer_copy(bytes(build()))
            self.assertEqual(0, old.ng2_passage_candidates(C.byref(scene)), label)
            self.assertEqual(bit, self.candidates(scene), label)

    # --- what is not a passage mouth ------------------------------------

    def test_a_gap_without_an_outer_wall_is_not_a_mouth(self):
        # A dark cell in a wall line is as likely a wall in shadow.
        scene = scene_from(FRAME_227)
        put(scene, -4, -3, UNKNOWN)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER)
        scene = upper_passage()
        put(scene, -3, -4, UNKNOWN)
        self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_the_mouth_needs_a_wall_on_both_sides_along_the_line(self):
        for flank in ((-3, -3), (-3, -1)):
            scene = scene_from(FRAME_227)
            put(scene, *flank, UNKNOWN)
            self.assertFalse(self.candidates(scene) & LEFT_UPPER, flank)

    def test_a_wall_door_item_or_gold_in_the_mouth_or_straight_outside_is_not_a_mouth(self):
        for kind in (GOLD, STONE, DIRT, DOOR, ITEM):
            scene = scene_from(FRAME_227)
            put(scene, -3, -2, kind)
            self.assertFalse(self.candidates(scene) & LEFT_UPPER, ('mouth', kind))
            scene = scene_from(FRAME_227)
            put(scene, -4, -2, kind)
            self.assertFalse(self.candidates(scene) & LEFT_UPPER, ('outside', kind))

    def test_a_dark_corner_that_may_belong_to_the_other_wall_line_adds_no_second_mouth(self):
        # The marked TEST095 split roof is an upper passage whose dark corner
        # also touches the left wall line.  The dark gap alone cannot say
        # which line the passage leaves through.
        scene = scene_from(FRAME_227)
        put(scene, -2, -3, UNKNOWN)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER, 'the corner may open upward instead')
        scene = upper_passage()
        put(scene, -3, -2, UNKNOWN)
        put(scene, -4, -3, DIRT)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER, 'no left alias of an upper corner passage')

    def test_a_short_wall_line_is_not_a_room_boundary(self):
        scene = scene_from(FRAME_227)
        for y in (0, 1, 2, 3):
            put(scene, -3, y, UNKNOWN)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER)

    def test_without_a_reachable_observed_floor_beside_the_inboard_nothing_is_approached(self):
        scene = scene_from(FRAME_227)
        put(scene, -2, -1, UNKNOWN)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER)
        # The floor beside the inboard is observed but walled off from the
        # player: there is nothing to walk on toward the mouth.
        scene = scene_from(FRAME_227)
        put(scene, -1, -1, STONE)
        put(scene, -2, 0, STONE)
        self.assertEqual(get(scene, -2, -1), FLOOR)
        self.assertFalse(self.candidates(scene) & LEFT_UPPER, 'observed floor that cannot be reached')

    def test_protection_gold_goods_or_an_unknown_gold_state_stop_the_rule(self):
        source = scene_from(FRAME_227)
        # Goods come first: an item or a protected cell anywhere on screen
        # stops this hypothesis, as it stops every earlier passage rule.
        for x, y in ((-3, -2), (-2, -2), (-4, -2), (0, 0), (-2, 1), (8, 1), (-9, 3)):
            scene = deepcopy(source)
            scene.protected_cells[offset(x, y)] = 1
            self.assertFalse(self.candidates(scene) & LEFT_UPPER, ('protected', x, y))
        for x, y in ((8, 1), (-9, 3), (2, -4)):
            scene = deepcopy(source)
            put(scene, x, y, ITEM)
            self.assertFalse(self.candidates(scene) & LEFT_UPPER, ('item', x, y))
        for field, value in (('goods', 1), ('goods', 2), ('gold_state', 0), ('gold_state', 3), ('state', 1)):
            scene = deepcopy(source)
            setattr(scene, field, value)
            self.assertEqual(self.candidates(scene), 0, (field, value))
        # A gold candidate with a bright peak is admitted as a passage view
        # by the earlier rules, but a gold wall may still be in sight: only a
        # clear gold state lets the wall line be read as a passage mouth.
        scene = deepcopy(source)
        scene.gold_state = 2
        scene.gold_peak = 200
        self.assertFalse(self.candidates(scene) & LEFT_UPPER, 'gold candidate with a bright peak')
        scene = deepcopy(source)
        put(scene, 8, 1, GOLD)
        self.assertEqual(self.candidates(scene), 0, 'a visible gold wall comes first')


if __name__ == '__main__':
    unittest.main()
