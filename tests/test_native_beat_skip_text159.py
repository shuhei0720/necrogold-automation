"""TEST159: the beat-skip text over the cells above the player is not evidence.

TEST158 lap 1 (run aaffbd18) opened the shop's door, decided to step into
the doorway, and missed the next beat while it judged the goods.  When a
beat passes without an input the game writes 「ビートスキップ」 in white over
the three cells above the player: on every received episode (TEST146-158)
it appears in row -1 0.36 to 0.44 s after the time the input would have been
sent, rises into row -2 and fades within about 1.7 s, and it is drawn again
after each further beat without an input.  On capture 143 it covered the
doorway, which then read as a closed door; the decided step was dropped and
the run stopped SCREEN (FR-158-BEAT-SKIP-TEXT).

So from the text's onset (the first beat after our last input plus 0.3 s;
no frame showed the text before 0.36 s) until our next input begins, the six
cells x -1..1, y -1..-2 keep the reading of the last stable frame taken
before that onset at the same position.  Every other cell, the goods, the
motion and every guard read the frame as it is, and before the onset (or
once the next input begins) the six cells are evidence as before.

Public C calls on the TEST118 procedural walk; not a replay of the phone.
"""
from copy import deepcopy
import unittest

from necroprobe import shop_navigation as nav
from tests import test_native_controller as native
from tests import test_native_preinput_refresh118 as preinput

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

    def missed_beat(self, direction):
        """Walk two steps, let the reserved third step miss its window (the
        runtime sent nothing on that beat), and return the step the
        controller then decided for a later beat."""
        self.fresh_engine()
        terrain, old = self.continuous_walk(moves=2, direction=direction)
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
