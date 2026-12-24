"""TEST167: gold in sight outside the room is the outside evidence of a wall gap.

FR-142-PASSAGE-RULE, recurrence (TEST166 run 6c71684e, the first view): a
strip of the gold wall showed at the upper edge of the picture, above every
cell of the view, so no cell was GOLD and the gold could not be walked to.
The room's upper wall line had a dark gap at (-2,-3) with a wall on both
sides and an observed floor inside it, but the cells above the line were too
dark to read, and the TEST142 rule asked for a clear gold state and for a
wall read just outside the line.  No passage was a candidate and the run
ended on its first view without a route.

General rule (the user 2026-12-24): the wall-gap rule holds in every passage
view, as the earlier passage rules do (a clear gold state, or gold in sight
that lies in no cell).  Its outside evidence is a wall read beside the mouth
just outside the line, or that gold: something lit lies outside the room, so
the room has a way out.  Every other condition of the rule stays: the gap,
a wall on both sides, a real wall line, the dark corner, a reachable observed
floor, no goods, no item or protected cell, no GOLD cell (the gold is then
walked to).  The approach still walks on observed floors only.

The map is the tile classification of that first view; no phone pixels are
stored here.
"""
import ctypes as C
from copy import deepcopy
import unittest

from tests import test_native_passage_rule142 as rule142
from tests.test_native_passage_rule142 import (DIRT, DOOR, FLOOR, GOLD, ITEM, STONE, UNKNOWN, LEFT_UPPER,
                                               UPPER_LEFT, FRAME_227, get, offset, put, room, scene_from)

CORE = rule142.CORE
CANDIDATE, CLEAR = 2, 1

# 6c71684e capture 1, columns x=-11..11, rows y=-5..4 (classified tiles).
FIRST_VIEW = '''
? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D ? D D D D D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . . . ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . . D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? S . . @ . . D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . . . . . . ? D ? ? ? ? ? ?
? ? ? ? ? ? ? ? S . . D . . D D D ? ? ? ? ? ?
? ? ? ? ? ? ? ? D . D D D D D ? ? ? ? ? ? ? ?
? ? ? ? ? ? ? ? . ? ? ? ? ? ? ? ? ? ? ? ? ? ?
'''


def far_gold(scene, peak=158):
    """Gold in sight that lies in no cell (the image judgement's reading)."""
    scene.gold_state = CANDIDATE
    scene.gold_peak = peak
    return scene


def first_view():
    return far_gold(scene_from(FIRST_VIEW))


def dark_gap_room():
    """A lit room whose upper line has a dark gap at (-2,-3); nothing is read above the line."""
    out = room()
    put(out, -2, -3, UNKNOWN)
    return out


class NativePassageFarGold167Tests(unittest.TestCase):
    setUpClass = classmethod(rule142.NativePassageRule142Tests.setUpClass.__func__)
    tearDownClass = classmethod(rule142.NativePassageRule142Tests.tearDownClass.__func__)
    candidates = rule142.NativePassageRule142Tests.candidates
    choose = rule142.NativePassageRule142Tests.choose

    # --- positives -------------------------------------------------------

    def test_the_received_first_view_has_its_upper_left_mouth(self):
        scene = first_view()
        self.assertEqual((get(scene, -2, -3), get(scene, -3, -3), get(scene, -1, -3), get(scene, -2, -2)),
                         (UNKNOWN, DIRT, DIRT, FLOOR))
        self.assertEqual([get(scene, x, -4) for x in range(-3, 0)], [UNKNOWN]*3, 'nothing is read above the line')
        self.assertFalse(any(kind == GOLD for kind in scene.tiles), 'the gold lies in no cell')
        self.assertEqual(self.candidates(scene), UPPER_LEFT)

    def test_the_approach_walks_on_observed_floor_toward_that_mouth(self):
        scene = first_view()
        length, (direction, reason, tx, ty, obstacle) = self.choose(scene, (-2, -3))
        self.assertGreater(length, 0)
        self.assertEqual((reason, obstacle), (10, FLOOR))
        self.assertEqual(get(scene, tx, ty), FLOOR, 'the target is an observed floor')
        self.assertEqual(get(scene, *{1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}[direction]), FLOOR,
                         'the first step enters an observed floor')

    def test_the_left_wall_line_follows_the_same_rule(self):
        scene = room()
        put(scene, -3, -2, UNKNOWN)
        self.assertEqual(self.candidates(deepcopy(scene)), 0, 'a clear view needs the wall outside')
        self.assertEqual(self.candidates(far_gold(scene)), LEFT_UPPER)

    def test_a_floor_mouth_and_a_dark_inboard_follow_the_same_rule(self):
        scene = far_gold(dark_gap_room())
        put(scene, -2, -3, FLOOR)
        put(scene, -2, -2, UNKNOWN)
        self.assertTrue(self.candidates(scene) & UPPER_LEFT)

    def test_the_marked_frame_of_TEST142_keeps_its_mouth_with_gold_in_sight(self):
        self.assertTrue(self.candidates(far_gold(scene_from(FRAME_227))) & LEFT_UPPER)

    # --- the gold replaces only the wall outside ---------------------------

    def test_without_gold_in_sight_the_wall_outside_is_still_needed(self):
        for state, peak in ((CLEAR, 0), (CLEAR, 99)):
            with self.subTest(state=state, peak=peak):
                scene = scene_from(FIRST_VIEW, gold_state=state)
                scene.gold_peak = peak
                self.assertEqual(self.candidates(scene), 0)
        scene = scene_from(FIRST_VIEW)
        put(scene, -3, -4, DIRT)
        self.assertEqual(self.candidates(scene), UPPER_LEFT, 'the TEST142 evidence still works by itself')

    def test_a_weak_or_unknown_gold_reaction_is_no_evidence(self):
        for state, peak in ((CANDIDATE, 134), (0, 110), (0, 158), (3, 158)):
            with self.subTest(state=state, peak=peak):
                scene = far_gold(scene_from(FIRST_VIEW), peak)
                scene.gold_state = state
                self.assertEqual(self.candidates(scene), 0)

    def test_gold_in_a_cell_goods_or_another_state_come_first(self):
        scene = first_view()
        put(scene, 8, 1, GOLD)
        self.assertEqual(self.candidates(scene), 0, 'a gold cell is walked to')
        for field, value in (('goods', 1), ('goods', 2), ('state', 1)):
            with self.subTest(field=field, value=value):
                scene = first_view()
                setattr(scene, field, value)
                self.assertEqual(self.candidates(scene), 0)
        for x, y in ((-2, -2), (0, 0), (8, 1), (-9, 3)):
            with self.subTest(protected=(x, y)):
                scene = first_view()
                scene.protected_cells[offset(x, y)] = 1
                self.assertEqual(self.candidates(scene), 0)
        for x, y in ((8, 1), (-9, 3), (2, -4)):
            with self.subTest(item=(x, y)):
                scene = first_view()
                put(scene, x, y, ITEM)
                self.assertEqual(self.candidates(scene), 0)

    def test_the_other_refusals_of_TEST121_hold_on_the_product_with_gold_in_sight(self):
        # tests/test_native_navigation121.py asserts for its split-roof room that a gold reaction gives no
        # candidate.  On the product that one assertion now differs (the room's gap is a candidate, listed in
        # tests/data/earlier_rules_on_product142.json) and its method stops there.  The refusals that follow it
        # are asserted here, without and with gold in sight.
        from tests import test_native_navigation121 as split
        nav = split.nav

        def view(scene, sight):
            if sight:
                scene.gold_state, scene.gold_peak = CANDIDATE, 200
            self.assertEqual(C.sizeof(rule142.Scene), C.sizeof(scene))
            return rule142.Scene.from_buffer_copy(bytes(scene))

        self.assertEqual((32, 32), (self.candidates(view(split.split_roof_mouth121(), False)),
                                    self.candidates(view(split.split_roof_mouth121(), True))),
                         'the room of TEST121 keeps its mouth, with gold in sight too')
        for sight in (False, True):
            for field, value in (('state', 0), ('state', 1), ('state', 3), ('abi_version', 2),
                                 ('struct_size', C.sizeof(nav.Scene)-1), ('goods', 1), ('goods', 2)):
                with self.subTest(sight=sight, field=field, value=value):
                    scene = split.split_roof_mouth121(); setattr(scene, field, value)
                    self.assertEqual(0, self.candidates(view(scene, sight)))
            for kind in (nav.GOLD, nav.ITEM, 7):
                with self.subTest(sight=sight, kind=kind):
                    scene = split.split_roof_mouth121(); nav.set_cell(scene, 8, 1, kind)
                    self.assertEqual(0, self.candidates(view(scene, sight)))
            for index in range(230):
                scene = split.split_roof_mouth121(); scene.protected_cells[index] = 1
                self.assertEqual(0, self.candidates(view(scene, sight)), (sight, index))
            scene = split.split_roof_mouth121(); scene.protected_cells[0] = 2
            self.assertEqual(0, self.candidates(view(scene, sight)))
            for points in ((split.MOUTH,), split.WALLS, tuple(p for p in split.FLOORS if p != split.MOUTH), ()):
                with self.subTest(sight=sight, family=len(points)):
                    scene = nav.Scene(abi_version=1, struct_size=C.sizeof(nav.Scene), state=2, gold_state=1)
                    nav.set_cell(scene, 0, 0, nav.FLOOR)
                    for point in points:
                        nav.set_cell(scene, *point, nav.DIRT if point in split.WALLS else nav.FLOOR)
                    self.assertEqual(0, self.candidates(view(scene, sight)), 'a single evidence family is insufficient')
        for state in (0, 3):
            with self.subTest(gold_state=state):
                scene = split.split_roof_mouth121(); scene.gold_state, scene.gold_peak = state, 200
                self.assertEqual(0, self.candidates(view(scene, False)))

    def test_the_gap_still_needs_a_wall_on_both_sides(self):
        for x in (-3, -1):
            with self.subTest(side=x):
                scene = first_view()
                put(scene, x, -3, UNKNOWN)
                self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_a_wall_door_item_or_gold_in_the_mouth_or_straight_outside_is_no_mouth(self):
        for x, y in ((-2, -3), (-2, -4)):
            for kind in (DIRT, STONE, DOOR):
                with self.subTest(cell=(x, y), kind=kind):
                    scene = first_view()
                    put(scene, x, y, kind)
                    self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_a_short_wall_line_is_no_room_boundary(self):
        scene = first_view()
        for x in range(0, 4):
            put(scene, x, -3, UNKNOWN)
        self.assertEqual(sum(get(scene, x, -3) in (DIRT, STONE) for x in range(-3, 4)), 2)
        self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_a_dark_corner_that_may_belong_to_the_other_line_is_not_decided(self):
        scene = first_view()
        put(scene, -3, -2, UNKNOWN)
        self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_without_a_reachable_observed_floor_beside_the_inboard_nothing_is_approached(self):
        scene = first_view()
        for x, y in ((-2, -2), (-1, -2), (-2, -1)):
            put(scene, x, y, UNKNOWN)
        self.assertFalse(self.candidates(scene) & UPPER_LEFT)

    def test_a_closed_room_with_gold_in_sight_has_no_candidate(self):
        self.assertEqual(self.candidates(far_gold(room())), 0)


if __name__ == '__main__':
    unittest.main()
