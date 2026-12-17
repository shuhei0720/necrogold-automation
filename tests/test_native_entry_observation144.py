"""The step into the shop is admitted by where the player stands, not by how the entry was judged.

Real run 7a83a903 (received with TEST142): the player stood in the right
door of the shop (GOLD above and below), all three offers and prices were
read and none was the target, but the floor cell right of the third offer
is hidden behind the wall corner from the door cell, so the row could not be
proved complete (failure_flags 16) and the run stopped with `goods`.  One
cell inside, the whole room is in view.  The one-use observation MOVE that
goes there (TEST101) was not taken, because its admission read the event
list literally:

* the event before the entry step had to be the opening itself -- on the
  device a reservation that was never sent (revoked by a remote change of
  the screen) stood between them;
* the entry step had to be visually UNKNOWN -- since the general motion rule
  of TEST142 the same step is confirmed as a real move, on real images.

User, 2026-12-13: "move to a position from which it is visible".  The door
on the upper side already takes both forms of the entry (its history kinds 1
and 2); the side doors now do the same.  Every other condition of the
observation MOVE is inherited unchanged and is run again here for both
forms: the door bracket, the exact goods protection, the potential regions
that must stay on screen, one use, the later stationary proof, the original
deadline, no input on a candidate, and no resend on an unknown input.
"""
import ctypes as C
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from tests import test_native_controller as native
from tests import test_native_full_framing101 as framing
from tests import test_native_offer_coverage104 as offer
from tests import test_native_ring_bank094 as bank
from tests import test_native_single_offer108 as single
from tests.native_layers import without_still_frame

ROOT = Path(__file__).resolve().parents[1]


def seen_one_cell_before(signature, direction):
    """The same view before a step in `direction`: the image the step shifts into `signature`."""
    dx, dy = native.DIRS[direction]
    image = Image.frombytes('L', (224, 104), signature)
    out = Image.new('L', image.size)
    out.paste(image, (dx * 9, dy * 9))
    return out.tobytes()


@without_still_frame
class NativeCreditedEntryObservation144Tests(framing.NativeFullFraming101Tests):
    """The entry step is confirmed as a real move of one cell."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory(prefix='entry-observation144-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.ring = bank.NativeRingBank094Tests.build_library(
            ROOT / 'patches/loopctrl/ngg2/NG2Ring.c', Path(cls.tmp.name) / 'ring.so')

    def classified(self, pixels, source):
        """What the real classifier makes of these pixels and this view."""
        status, produced = offer.normal_assess(self.ring, pixels, self.h.scene(2, 2, source, beat=True))
        self.assertEqual((0, 0), (status, produced.status))

        def build(value):
            started, finished = value.started_ns, value.finished_ns
            C.memmove(C.byref(value), C.byref(produced), C.sizeof(value))
            value.started_ns, value.finished_ns = started, finished
        return produced, build

    def test_TEST144_door_view_inside_view_and_restart_with_the_real_classifier(self):
        # From the door cell the cap right of the third offer is not in the
        # view (UNKNOWN in the Scene): the classifier reads the row and cannot
        # prove its end.  One cell inside the cap is plain lit floor.
        def from_the_door(value):
            produced, build = self.classified(single.shop_pixels(), self.full_source())
            self.assertEqual((0, 1, 1, 0), (produced.outcome, produced.coverage, produced.row_count,
                                            produced.partial_safe_no_positive), 'read, but not proved complete')
            build(value)
        self.result = from_the_door
        source, _, _, state, moves, command = self.moved(reveal_cap=True)
        inside = native.translated(source, command.direction)
        inside.tiles[(0, -2)] = 'floor'
        produced, build = self.classified(single.shop_pixels(left=340), inside)
        self.assertEqual((3, 2, 0), (produced.outcome, produced.coverage, produced.certificate.failure_flags),
                         'from inside the whole row is in view: no target, complete')
        self.q.assess(3, 2, build)
        self.assertEqual((3, 0, 1), (self.q.cycle().outcome, self.q.cycle().status, self.q.cycle().completed_shops))
        self.q.pause_observed()
        self.assertEqual(1, self.q.durable())
        ready, restart = self.h.tick()
        self.assertEqual((1, 3), (ready, restart.kind), 'the shop without the target is left by a restart')
        self.assertEqual(moves + 1, self.h.status().moves)

    def pending(self, *, opening=True, old_direction=1, mutate=None):
        h, terrain, _, _ = self.p.armed(direction=old_direction, actual_opening=opening, reserve=False)
        self.h = self.q.h = h
        source = self.full_source()
        terrain = deepcopy(terrain)
        terrain.signature = seen_one_cell_before(source.signature, old_direction)
        h.now += 10_000_000
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, terrain, beat=True)))
        old = h.next_move(terrain)
        self.assertEqual((4, old_direction), (old.kind, old.direction))
        before = h.status()
        h.ack(old)
        h.now = max(h.now + 2, old.target_ns + 100_000_000)
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        event = h.events()[-1]
        self.assertEqual((old.id, 2, 1, native.DIRS[old_direction][0], 0),
                         (event.command.id, event.outcome, event.motion, event.dx, event.dy),
                         'the entry step is confirmed as one real cell')
        self.assertEqual(before.moves + 1, h.status().moves)

        def build(value):
            self.result(value)
            if mutate:
                mutate(value)
        self.q.assess(0, 1, build)
        return source, old, self.q.cycle(), h.status().moves

    def test_TEST144_the_row_as_the_phone_read_it_takes_the_observation_move(self):
        # Capture 112 of 7a83a903: row at (302, 81), one potential slot on each
        # side, the right one over the hidden cell; only the end is unproved.
        def as_read(value):
            value.certificate.failure_flags = 16
            value.certificate.policy_version = value.certificate.board_mode = 11
            value.certificate.row[:] = (302, 81)
            row = value.rows[0]
            row.left = 302
            for index, slot in enumerate(row.slots):
                slot.cx = 302 + 36 * index
            value.partial[0].cx, value.partial[1].cx = 266, 410
        source, _, state, moves = self.pending(mutate=as_read)
        self.assertEqual((3, 0, 1, 0), (state.state, state.partial, state.full_seen, state.completed_shops))
        self.h.now += 10_000_000
        self.assertEqual(1, self.h.observe_actual(self.h.scene(2, 2, source, beat=True)))
        command = self.h.next_move(source)
        self.assertEqual((4, 1), (command.kind, command.direction), 'one cell further into the shop')
        self.h.ack(command)
        self.h.observed_result(command, native.translated(source, command.direction))
        self.assertEqual((moves + 1, state.job_id + 1, 1),
                         (self.h.status().moves, self.q.cycle().job_id, self.q.cycle().pending),
                         'the view from inside is classified as a new job')


@without_still_frame
class NativeUnsentReservationObservation144Tests(framing.NativeFullFraming101Tests):
    """The device sequence: opening, a reservation that was never sent, the uncredited entry."""

    def pending(self, *, opening=True, old_direction=1, mutate=None):
        h, terrain, old, _ = self.p.armed(direction=old_direction, actual_opening=opening)
        self.h = self.q.h = h
        # A change far from the player while the entry step is only reserved
        # (103 -> 104 on the device) takes the reservation back unsent.
        changed = deepcopy(terrain)
        changed.tiles[(6, -3)] = 'gold'
        h.now += 10_000_000
        h.observe_actual(h.scene(2, 2, changed, beat=True))
        unsent = h.events()[-1]
        self.assertEqual((old.id, 3, 0, 0), (unsent.command.id, unsent.outcome, unsent.begin_ns, h.status().input_state),
                         'the reservation is taken back without having been sent')
        old = h.next_move(changed)
        self.assertEqual((4, old_direction), (old.kind, old.direction))
        before = h.status()
        h.ack(old)
        source = self.full_source()
        h.now = max(h.now + 2, old.target_ns + 100_000_000)
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        events = h.events()
        self.assertEqual((old.id, 2, 0, 0, 0), (events[-1].command.id, events[-1].outcome, events[-1].motion,
                                                events[-1].dx, events[-1].dy))
        self.assertEqual((3, 0), (events[-2].outcome, events[-2].begin_ns),
                         'the unsent reservation stands between the opening and the entry step')
        self.assertEqual(before.moves, h.status().moves)

        def build(value):
            self.result(value)
            if mutate:
                mutate(value)
        self.q.assess(0, 1, build)
        return source, old, self.q.cycle(), before.moves


if __name__ == '__main__':
    unittest.main()
