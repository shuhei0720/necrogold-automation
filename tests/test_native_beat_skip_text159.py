"""TEST159: the beat-skip text over the cells above the player is not evidence.

TEST158 lap 1 (run aaffbd18) opened the shop's door, decided to step into
the doorway, and missed the next beat while it judged the goods.  When a
beat passes without an input the game writes 「ビートスキップ」 in white over
the three cells above the player: the three captured onsets (TEST146-158)
lay 0.36 to 0.44 s after the time the input would have been sent and the
earliest frame with the text 0.316 s after it; it rises into row -2, fades
about 2.1 s after the beat, stays on the world after a step, and a further
beat without an input draws another.  On capture 143 it covered the
doorway, which then read as a closed door; the decided step was dropped and
the run stopped SCREEN (FR-158-BEAT-SKIP-TEXT).

So from the first beat after our last input plus 0.3 s until our next input
begins, the six cells x -1..1, y -1..-2 keep the reading of the last stable
frame taken before that time at the same position, except that item and
gold readings and protection are never taken away (review P1-2): the
frame's item and gold stay, and protection in either reading stays.  Every
other cell, the goods and the gold state read the frame as it is, and before
that time (or once the next input begins) the six cells are evidence as
before.

Public C calls on the TEST118 procedural walk; not a replay of the phone.
"""
from copy import deepcopy
import unittest

from necroprobe import shop_navigation as nav
from tests import test_native_controller as native
from tests import test_native_preinput_refresh118 as preinput
from tests.native_layers import without_unsent_replan

ONSET = 300_000_000
TEXT = {
    'row -1 reads door': {(x, -1): 'door' for x in (-1, 0, 1)},
    'row -2 reads dirt': {(x, -2): 'dirt' for x in (-1, 0, 1)},
    'both rows change': {**{(x, -1): 'door' for x in (-1, 0, 1)}, **{(x, -2): 'stone' for x in (-1, 0, 1)}},
}


def edited(terrain, cells):
    tiles = dict(terrain.tiles)
    tiles.update(cells)
    return nav.Scene(tiles, {p for p, kind in tiles.items() if kind == 'gold'}, terrain.goods,
                     set(terrain.protected), terrain.signature)


# TEST162: the tests named here end the run on a still picture with a step that
# was reserved and never sent (a changed reading, the re-issue cap, a missed
# send window, a route check that fails).  The product withdraws that step and
# plans again from the newest view (FR-161-UNSENT-REPLAN), so they run on the
# controller without that rule (tests/native_layers.py), fixtures and
# assertions unchanged; tests/test_native_unsent_replan162.py tests the rule.
@without_unsent_replan(
    'test_the_cells_stay_evidence_before_the_beat_and_outside_the_six',
    'test_without_a_frame_before_the_onset_the_cells_are_read_as_they_are')
class NativeBeatSkipText159Tests(unittest.TestCase):
    setUpClass = classmethod(preinput.NativePreinputRefresh118Tests.setUpClass.__func__)
    tearDownClass = classmethod(preinput.NativePreinputRefresh118Tests.tearDownClass.__func__)
    configure_library = preinput.NativePreinputRefresh118Tests.configure_library

    for _name in ('setUp', 'scene', 'observe', 'tick', 'status', 'events', 'ack', 'fit',
                  'next_move', 'publish_procedural_candidate', 'fresh_engine', 'recovery',
                  'motion_wait', 'preparation_epoch', 'observed_result', 'continuous_walk'):
        locals()[_name] = getattr(native.NativeControllerTests, _name)

    def last_begun(self):
        return [event for event in self.events() if event.begin_ns][-1]

    def missed_beat(self, direction, terrain=None):
        """Walk two steps, let the reserved third step miss its window (the
        runtime sent nothing on that beat), and return the step the
        controller then decided for a later beat."""
        self.fresh_engine()
        terrain, old = self.continuous_walk(moves=2, direction=direction, terrain=terrain)
        last = self.last_begun()
        self.assertEqual(old.not_before_ns, last.begin_ns + native.PERIOD, 'the next beat')
        self.now = old.deadline_ns + 1
        self.assertEqual(1, self.observe(self.scene(2, 2, terrain, beat=True)))
        for _ in range(60):
            self.now += 20_000_000
            self.assertEqual(1, self.observe(self.scene(2, 2, terrain, beat=True)))
            ready, step = self.tick()
            if ready:
                break
        else:
            self.fail('no step after the missed beat')
        self.assertEqual((4, direction, 0), (step.kind, step.direction, self.status().reason))
        self.assertGreaterEqual(self.now, last.begin_ns + native.PERIOD, 'a beat passed without an input')
        self.assertLess(self.now, step.not_before_ns)
        self.assertEqual((1, step.id), (self.status().input_state, self.status().current_command_id))
        self.onset = last.begin_ns + native.PERIOD + ONSET
        self.assertLess(self.onset + 45_000_000, step.not_before_ns, 'the text can show before the send')
        return terrain, step

    def assert_kept(self, step):
        state = self.status()
        self.assertEqual((0, 0, 1, step.id), (state.reason, state.terminal, state.input_state,
                                              state.current_command_id),
                         'the decided step is neither dropped nor reissued')
        self.assertEqual(0, self.tick()[0], 'no other ticket')

    def send(self, step):
        self.now = step.not_before_ns
        self.assertEqual(1, self.lib.ng2_controller_begin(self.engine, step.id, self.now, 1, 0, 1))
        self.now += 50_000_000
        self.assertEqual(1, self.lib.ng2_controller_complete(self.engine, step.id, self.now, 1))
        self.prefix = step.id

    def test_a_beat_without_input_keeps_the_six_cells_and_sends_the_decided_step(self):
        for direction in (1, 2, 3, 4):
            for label, cells in TEXT.items():
                with self.subTest(direction=direction, text=label):
                    terrain, step = self.missed_beat(direction)
                    # Frames from the onset up to 45 ms before the send: a
                    # plain frame closer than that is the TEST118 pre-send
                    # refresh, which reissues the same ticket with or
                    # without text.
                    self.now = max(self.now, self.onset - 1)
                    spacing = (step.not_before_ns - 45_000_000 - self.now)//3
                    self.assertGreater(spacing, 2)
                    for _ in range(3):
                        self.now += spacing
                        self.assertEqual(1, self.observe(self.scene(2, 2, edited(terrain, cells), beat=True)))
                        self.assert_kept(step)
                    inputs, moves = self.status().inputs, self.status().moves
                    self.send(step)
                    if direction in (1, 2):
                        moved = native.translated(terrain, direction)
                        self.observed_result(step, moved)
                        self.assertEqual((inputs+1, moves+1, 0), (self.status().inputs,
                            self.status().moves, self.status().reason), 'the step is credited')

    def test_the_cells_stay_evidence_before_the_beat_and_outside_the_six(self):
        # Before the beat passes, the same change is evidence as before.
        for direction, stopped in ((1, False), (3, True)):
            with self.subTest(case='before the beat', direction=direction):
                self.fresh_engine()
                terrain, old = self.continuous_walk(moves=2, direction=direction)
                self.now = old.not_before_ns - 30_000_000
                self.assertEqual(1, self.observe(self.scene(2, 2, edited(terrain, TEXT['row -1 reads door']),
                                                            beat=True)))
                state = self.status()
                self.assertNotEqual((1, old.id), (state.input_state, state.current_command_id),
                                    'the planned step is not kept on a changed view')
                self.assertEqual(17 if stopped else 0, state.reason)
        # After the beat but before the text's onset, the six cells are
        # evidence too: a door that shows there and stays is not masked.
        for direction in (3,):
            with self.subTest(case='shown before the onset', direction=direction):
                self.fresh_engine()
                terrain, old = self.continuous_walk(moves=2, direction=direction)
                onset = self.last_begun().begin_ns + native.PERIOD + ONSET
                changed = edited(terrain, TEXT['row -1 reads door'])
                self.now = old.deadline_ns + 1
                ready = 0
                while not ready and not self.status().terminal and self.now < onset + 500_000_000:
                    shown = self.now >= onset - 150_000_000
                    self.assertEqual(1, self.observe(self.scene(2, 2, changed if shown else terrain, beat=True)))
                    ready, step = self.tick()
                    self.now += 20_000_000
                self.assertTrue(self.status().terminal or ready)
                outcome = (self.status().reason, ready and (step.kind, step.direction))
                self.assertNotEqual((0, (4, direction)), outcome, 'not the step of the plain view')
        # In the window, every cell outside the six is read as it is.
        for direction, cells, stopped in ((1, {(-1, 0): 'stone'}, False), (1, {(-2, -1): 'door'}, False),
                                          (1, {(0, 1): 'door'}, False), (3, {(2, -1): 'door'}, True),
                                          (3, {(-2, -2): 'door'}, True), (3, {(0, 1): 'door'}, True)):
            with self.subTest(case='outside the six', direction=direction, cells=sorted(cells)):
                terrain, step = self.missed_beat(direction)
                self.now = max(self.now + 20_000_000, self.onset)
                self.assertEqual(1, self.observe(self.scene(2, 2, edited(terrain, cells), beat=True)))
                state = self.status()
                self.assertNotEqual((1, step.id), (state.input_state, state.current_command_id))
                self.assertEqual(17 if stopped else 0, state.reason)

    def test_the_next_input_ends_the_window(self):
        terrain, step = self.missed_beat(1)
        self.send(step)
        moved = native.translated(terrain, 1)
        self.observed_result(step, moved)
        self.assertEqual((3, 0), (self.status().moves, self.status().reason))
        ready, following = self.tick()
        if not ready:
            self.publish_procedural_candidate(moved)
            ready, following = self.tick()
        self.assertEqual((1, 4, 1), (ready, following.kind, following.direction))
        self.assertLess(self.now, step.not_before_ns + native.PERIOD, 'no beat has passed since the input')
        self.now = following.not_before_ns - 30_000_000
        self.assertEqual(1, self.observe(self.scene(2, 2, edited(moved, TEXT['row -1 reads door']), beat=True)))
        state = self.status()
        self.assertNotEqual((1, following.id), (state.input_state, state.current_command_id),
                            'after the input the six cells are evidence again')

    def test_item_gold_and_protection_in_the_six_cells_are_never_taken_away(self):
        """Review P1-2: an item, gold or protection the frame shows in the six
        cells stays evidence in the window; the step up onto it is not kept."""
        for label, cells, guard in (('item', {(0, -1): 'item'}, set()),
                                    ('gold', {(0, -1): 'gold'}, set()),
                                    ('protection', {}, {(0, -1)})):
            with self.subTest(evidence=label):
                terrain, step = self.missed_beat(3)
                shown = edited(terrain, cells)
                shown = nav.Scene(shown.tiles, shown.gold, shown.goods, set(shown.protected) | guard,
                                  shown.signature)
                self.now = max(self.now + 20_000_000, self.onset)
                self.assertEqual(1, self.observe(self.scene(2, 2, shown, beat=True)))
                state = self.status()
                self.assertNotEqual((1, step.id), (state.input_state, state.current_command_id),
                                    'the step onto the item, gold or protected cell is not kept')

    def test_protection_the_text_hides_stays_protection(self):
        """Fix confirmation P2: protection the frame before the onset shows in
        the six cells stays when the text hides it in the window; the cell is
        not read as changed and the decided step is sent."""
        transforms = {1: lambda x, y: (x, y), 2: lambda x, y: (-x, -y), 3: lambda x, y: (-y, x)}
        cell = (-1, -2)
        for direction in (1, 2, 3):
            with self.subTest(direction=direction):
                # The terrain continuous_walk builds, with the cell that ends at
                # ``cell`` after the two steps protected from the start.
                length = 3 if direction == 3 else 8
                tiles = {**{(x, 0): 'floor' for x in range(1-length, 1)}, (-length, 0): 'door',
                         (-length, -1): 'gold', (-length, 1): 'gold', (-4, -2): 'stone', (5, 1): 'stone'}
                plain = native.textured({transforms[direction](x, y): kind for (x, y), kind in tiles.items()})
                dx, dy = native.DIRS[direction]
                start = (cell[0] + 2*dx, cell[1] + 2*dy)
                guarded = nav.Scene(plain.tiles, plain.gold, plain.goods, set(plain.protected) | {start},
                                    plain.signature)
                terrain, step = self.missed_beat(direction, guarded)
                self.assertIn(cell, terrain.protected)
                self.now = max(self.now + 20_000_000, self.onset)
                hidden = nav.Scene(terrain.tiles, terrain.gold, terrain.goods, set(terrain.protected) - {cell},
                                   terrain.signature)
                self.assertEqual(1, self.observe(self.scene(2, 2, hidden, beat=True)))
                self.assert_kept(step)

    def test_a_kept_reading_belongs_to_its_input(self):
        """Review P1-3: the reading kept after one input is never used after
        the next input, even when that input keeps none of its own."""
        # Steps left: the six cells read the same (not seen) at both
        # positions, so the first input's reading would hide the doors.
        self.fresh_engine()
        terrain, old = self.continuous_walk(moves=1, direction=1)
        first = self.last_begun()
        # A stable frame after the first input's motion and before its window:
        # its six cells are kept for the first input.  Within 17 ms of the
        # send it does not reissue the planned step (rule A).
        self.now = old.not_before_ns - 10_000_000
        self.assertLess(self.now, first.begin_ns + native.PERIOD + ONSET)
        self.assertEqual(1, self.observe(self.scene(2, 2, terrain, beat=True)))
        self.assertEqual((1, old.id), (self.status().input_state, self.status().current_command_id))
        self.ack(old)
        moved = native.translated(terrain, 1)
        last = self.last_begun()
        self.assertEqual(old.id, last.command.id)
        self.observed_result(old, moved, offset=last.begin_ns + native.PERIOD + ONSET + 20_000_000 - old.target_ns)
        self.assertEqual((2, 0), (self.status().moves, self.status().reason))
        ready, step = self.tick()
        if not ready:
            for _ in range(60):
                self.now += 20_000_000
                self.assertEqual(1, self.observe(self.scene(2, 2, moved, beat=True)))
                ready, step = self.tick()
                if ready:
                    break
        self.assertEqual((1, 4), (ready, step.kind))
        self.now += 20_000_000
        self.assertLess(self.now, step.not_before_ns)
        self.assertEqual(1, self.observe(self.scene(2, 2, edited(moved, {(x, -1): 'door' for x in (-1, 1)}),
                                                    beat=True)))
        state = self.status()
        self.assertNotEqual((1, step.id), (state.input_state, state.current_command_id),
                            'the first input\'s reading does not mask the frame after the second')

    def test_without_a_frame_before_the_onset_the_cells_are_read_as_they_are(self):
        """The input's motion was resolved only on a frame taken after the
        text's onset: no frame of this position before the onset, so nothing
        to keep."""
        self.fresh_engine()
        terrain, old = self.continuous_walk(moves=1, direction=3)
        self.ack(old)
        moved = native.translated(terrain, 3)
        last = self.last_begun()
        self.observed_result(old, moved, offset=last.begin_ns + native.PERIOD + ONSET + 20_000_000 - old.target_ns)
        self.assertEqual((2, 0), (self.status().moves, self.status().reason))
        ready, step = self.tick()
        if not ready:
            for _ in range(60):
                self.now += 20_000_000
                self.assertEqual(1, self.observe(self.scene(2, 2, moved, beat=True)))
                ready, step = self.tick()
                if ready:
                    break
        self.assertEqual((1, 4), (ready, step.kind))
        self.now += 20_000_000
        self.assertLess(self.now, step.not_before_ns)
        self.assertEqual(1, self.observe(self.scene(2, 2, edited(moved, {(x, -1): 'door' for x in (-1, 1)}),
                                                    beat=True)))
        state = self.status()
        self.assertNotEqual((1, step.id), (state.input_state, state.current_command_id))
        self.assertEqual(17, state.reason)


if __name__ == '__main__':
    unittest.main()
