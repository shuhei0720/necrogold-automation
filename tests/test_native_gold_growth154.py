"""TEST154 lap 5 (bfa745a8): a GOLD wait whose later views only add gold.

On the device the first view with gold showed one shop wall cell; every later
still view showed that cell, a second gold cell and the shop door between
them.  The wait compared each later view with the first one, never found the
same gold, and ended in NO_PATH after three seconds without a step.

Rule (user approved 2026-12-15): a still view that keeps every gold cell of
the anchor and only adds gold on wall readings (unknown, dirt or stone) is the
same place seen better.  A later still view with exactly its gold ends the
wait, as a later view with the anchor's gold does, and the agreed view
becomes the anchor; the original deadline stays.  The anchor's own gold still
ends the wait, so one view of flickering gold replaces nothing (review P1-1).
A view that loses a gold cell, or shows new gold on a floor, door or
protected cell, is not a better view.

The scenes are procedural (tests.test_native_controller.textured): the image
signature is unchanged, so every view is still; only the tile readings
differ.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view
from tests import test_native_initial_gold107 as gold107


def with_tiles(scene, **changes):
    """``scene`` with tiles set (kind) or cleared (None) by ``name=(x, y, kind)``."""
    out = deepcopy(scene)
    for x, y, kind in changes.values():
        if kind is None:
            out.tiles.pop((x, y), None)
        else:
            out.tiles[(x, y)] = kind
    out.gold = {p for p, k in out.tiles.items() if k == 'gold'}
    return out


class NativeGoldGrowth154Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)
    setUp = view.NativeView074Tests.setUp
    status = view.NativeView074Tests.status
    events = view.NativeView074Tests.events
    tick = view.NativeView074Tests.tick
    ack = view.NativeView074Tests.ack
    fresh_engine = view.NativeView074Tests.fresh_engine
    scene = view.NativeView074Tests.scene
    observe = view.NativeView074Tests.observe
    fit_clear = view.NativeView074Tests.fit_clear
    next_operation = view.NativeView074Tests.next_operation
    next_move = view.NativeView074Tests.next_move
    moved = view.NativeView074Tests.moved
    reject_old_callbacks_without_mutation = view.NativeView074Tests.reject_old_callbacks_without_mutation
    detail = gold107.NativeInitialGold107Tests.detail
    later = gold107.NativeInitialGold107Tests.later

    def gold_wait(self, scene=None):
        """A GOLD wait anchored on the first still view with gold, before any step."""
        old = self.next_operation(self.fit_clear(passage.passage_room(mouth=None)))
        self.assertEqual(2, old.kind)
        scene = scene or native.textured()
        self.later(scene)
        first = self.detail()
        self.assertEqual((3, self.number, 0, 0), (first.wait_kind, first.anchor_capture_id,
            self.status().inputs, self.status().moves))
        return scene, old, first

    def test_lap5_two_views_with_added_gold_on_wall_readings_end_the_wait(self):
        bright, old, first = self.gold_wait()
        better = with_tiles(bright, a=(2, -3, 'gold'), b=(-2, -3, 'gold'))
        self.later(better)
        changed = self.detail()
        self.assertEqual(first.anchor_capture_id, changed.anchor_capture_id,
            'one better view does not replace the anchor')
        self.assertEqual(first.deadline_ns, changed.deadline_ns,
            "the wait's bound stays (the long horizon until a beat model)")
        self.assertEqual(3, changed.wait_kind, 'one view alone does not end the wait')
        self.assertEqual(0, self.tick()[0])
        self.later(better)
        self.assertEqual(0, self.detail().wait_kind,
            'the next view with the same gold ends the wait')
        for _ in range(100):
            # The first step waits for the beat model, as on the device.
            if self.status().beat_period_ns:
                break
            self.later(better, amount=40_000_000)
        command = self.next_move(better)
        self.assertEqual(4, command.kind)
        self.assertGreater(command.id, old.id)
        self.assertEqual((0, 0), (self.status().reason, self.status().moves))

    def test_added_gold_on_dirt_or_stone_readings_also_counts(self):
        for kind in ('dirt', 'stone'):
            with self.subTest(kind=kind):
                self.fresh_engine()
                walled, _, first = self.gold_wait(with_tiles(native.textured(), a=(3, -3, kind)))
                better = with_tiles(walled, a=(3, -3, 'gold'))
                self.later(better)
                self.assertEqual((3, first.anchor_capture_id),
                    (self.detail().wait_kind, self.detail().anchor_capture_id))
                self.later(better)
                self.assertEqual(0, self.detail().wait_kind)

    def test_a_lost_gold_cell_does_not_replace_the_anchor(self):
        bright, _, first = self.gold_wait()
        moved_gold = with_tiles(bright, a=(1, -3, None), b=(2, -3, 'gold'))
        self.later(moved_gold)
        self.later(moved_gold)
        self.assertEqual((3, first.anchor_capture_id),
            (self.detail().wait_kind, self.detail().anchor_capture_id),
            'a view that lost an anchor gold cell is not the same place seen better')

    def test_new_gold_on_floor_or_door_readings_does_not_replace_the_anchor(self):
        for x, y, kind in ((0, -2, 'floor'), (0, -3, 'door')):
            with self.subTest(kind=kind):
                self.fresh_engine()
                bright, _, first = self.gold_wait()
                self.assertEqual(kind, bright.tiles[(x, y)])
                floor_gold = with_tiles(bright, a=(x, y, 'gold'))
                self.later(floor_gold)
                self.later(floor_gold)
                self.assertEqual((3, first.anchor_capture_id),
                    (self.detail().wait_kind, self.detail().anchor_capture_id),
                    'new gold on a floor or door reading is not a better view')

    def test_review_a_one_view_gold_flicker_still_ends_on_the_anchor_gold(self):
        """Review P1-1: gold readings flicker (FR-151).  One still view with
        an extra gold cell, then the anchor's gold again: the anchor's gold
        ends the wait, as before TEST154."""
        bright, _, first = self.gold_wait()
        self.later(with_tiles(bright, a=(2, -3, 'gold')))
        self.assertEqual(3, self.detail().wait_kind)
        self.later(bright)
        self.assertEqual(0, self.detail().wait_kind,
            "a one-view flicker must not keep the wait from the anchor's own gold")

    def test_review_a_flicker_after_the_growth_still_ends_on_two_grown_views(self):
        bright, _, first = self.gold_wait()
        better = with_tiles(bright, a=(2, -3, 'gold'))
        self.later(better)
        self.later(with_tiles(better, b=(-2, -3, 'gold')))  # One view with one more gold.
        self.assertEqual(3, self.detail().wait_kind)
        self.later(better)
        self.assertEqual(3, self.detail().wait_kind, 'one view alone does not end the wait')
        self.later(better)
        self.assertEqual(0, self.detail().wait_kind,
            'two still views with the same grown gold end the wait')

    def test_new_gold_on_a_protected_cell_does_not_replace_the_anchor(self):
        bright, _, first = self.gold_wait()
        better = with_tiles(bright, a=(2, -3, 'gold'))
        better.protected = {(2, -3)}
        self.later(better)
        self.later(better)
        self.assertEqual((3, first.anchor_capture_id),
            (self.detail().wait_kind, self.detail().anchor_capture_id))


if __name__ == '__main__':
    unittest.main()
