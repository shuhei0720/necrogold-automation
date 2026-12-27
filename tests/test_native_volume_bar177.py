"""TEST177 (TEST176 546998b9): only the pause waits while the phone's volume bar lies over its button.

The user changed the volume during a run.  iOS draws the volume bar at the top
centre of the landscape screen, over the game's pause button, and takes it
away about 2.2 s after the last press.  The level was to be left just then:
the pause was tapped onto the bar, the game did not pause, and 4 s later the
run ended with ``capture``.

Rule (FR-176-VOLUME-BAR-PAUSE): while the bar lies over the button, the pause
is not tapped.  It is tapped when the bar is gone, or, whatever is seen, once
the waiting time is over (12 s for the restart of an ordinary level, 1 s
before their own limits for the other pauses), as before this rule.  Steps
touch the sides of the screen and are not affected.

The bar in a scene is what its signature holds of it: the grey of every fourth
pixel, here row 2 (y 8).  The widths and greys follow the received pictures
(x 334 to 562; white 249 to 255, the empty part 57 to 82; 35 to 59 samples
while it slides in and out); the pictures themselves are generated.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_cycle094 as cycle094
from tests import test_native_initial_restart_controller117 as initial117
from tests import test_native_irregular110 as irregular110
from tests import test_native_passage072 as passage

SECOND = 1_000_000_000
STEP = 100_000_000
PAUSE, MOVE, SCREEN = 2, 4, 17
WIDTH = 224
SHOWN = (83, 141)            # the whole bar: 58 samples


def draw(signature, span=SHOWN, level=.6, white=252, empty=57, rows=(2,), edge=()):
    """The bar over ``signature``: its white part, the edge, and its empty part."""
    left, right = span
    split = left + round((right - left) * level)
    row = [white] * (split - left) + [empty] * (right - split)
    row[split - left:split - left + len(edge)] = edge
    for y in rows:
        signature[y * WIDTH + left:y * WIDTH + right] = bytes(row[:right - left])
    return signature


def barred(terrain, **kwargs):
    """The same terrain with the bar in its picture."""
    view = deepcopy(terrain)
    view.signature = bytes(draw(bytearray(view.signature), **kwargs))
    return view


def bar(scene, **kwargs):
    """The same scene with the bar in its picture."""
    out = type(scene).from_buffer_copy(bytes(scene))
    out.signature[:] = bytes(draw(bytearray(out.signature), **kwargs))
    return out


class NativeVolumeBarLevel177Tests(unittest.TestCase):
    """The restart of a level without a candidate, the steps, and the end of a run."""
    base = passage.NativePassage072Tests  # its helpers are borrowed; its tests are not run again from here
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if callable(value) and not name.startswith(('test', '__'))})

    def left(self):
        """A level with nothing to walk to."""
        self.fresh_engine()
        return passage.passage_room(mouth=None)

    def step(self, terrain):
        self.now += STEP
        self.assertEqual(1, self.observe(terrain))
        return self.tick()

    def wait(self, terrain, seconds):
        """``terrain`` for ``seconds``: no pause, and the run goes on."""
        for _ in range(round(seconds * SECOND / STEP)):
            ready, command = self.step(terrain)
            self.assertEqual((0, 0, 0), (ready, self.status().reason, self.status().inputs),
                             'no pause under the bar')

    def assert_pause(self, terrain):
        ready, command = self.step(terrain)
        self.assertEqual((1, PAUSE), (ready, command.kind))
        return command

    def test_546998b9_the_restart_waits_for_the_bar_and_goes_on_when_it_is_gone(self):
        room = self.left()
        self.wait(barred(room), 2.2)
        pause = self.assert_pause(room)
        self.assertEqual((390, 448), (pause.x, pause.y))
        self.ack(pause)
        self.now += 210_000_000
        self.observe(self.scene(room, state=1))
        ready, command = self.tick()
        self.assertEqual((1, 3, 0), (ready, command.kind, self.status().reason), 'the level is left as usual')

    def test_without_the_bar_the_pause_is_immediate_as_before(self):
        self.assert_pause(self.left())

    def test_every_form_of_the_received_bar_is_waited_for(self):
        forms = {
            'full volume': dict(level=1.),
            'silent': dict(level=0.),
            'a third': dict(level=.33),
            'a blurred edge': dict(level=.5, edge=(150,)),
            'the empty part while it slides': dict(empty=82),
            'half out': dict(span=(94, 130)),
            'the narrowest received': dict(span=(95, 130)),
            'the row below': dict(rows=(3,)),
            'both rows': dict(rows=(2, 3)),
        }
        for name, form in forms.items():
            with self.subTest(form=name):
                room = self.left()
                self.wait(barred(room, **form), .5)
                self.assert_pause(room)

    def test_what_the_game_draws_there_is_not_waited_for(self):
        def flat(left, right, value, row=2):
            """One even stretch, the dark of the game on both sides of it."""
            view = bytearray(room.signature)
            view[row * WIDTH + 80:row * WIDTH + 144] = bytes(64)
            view[row * WIDTH + left:row * WIDTH + right] = bytes([value]) * (right - left)
            return view
        room = passage.passage_room(mouth=None)
        steps = bytearray(room.signature)
        for x in range(80, 144):
            steps[2 * WIDTH + x] = 60 + 20 * (x // 8 % 2)
        cases = {
            'an even stretch of the longest received width': flat(104, 120, 90),
            'one of 23 samples': flat(100, 123, 90),
            'a wide one that ends on the button': flat(80, 114, 90),
            'a wide one right of the button': flat(110, 144, 90),
            'the dark': flat(80, 144, 20),
            'a texture with several edges': steps,
            'the bar lower in the picture': draw(bytearray(room.signature), rows=(4,)),
            'an even picture': bytearray([80]) * len(room.signature),
            'a sheet across the top': flat(80, 144, 130),
            'a sheet from the left edge': draw(bytearray(room.signature), span=(60, 141), level=0., empty=130),
            'a sheet to the right': draw(bytearray(room.signature), span=(83, 170), level=0., empty=130),
        }
        for name, signature in cases.items():
            with self.subTest(case=name):
                view = self.left()
                view.signature = bytes(signature)
                self.assert_pause(view)

    def test_a_bar_that_never_goes_delays_the_restart_for_12_s_at_most(self):
        room = barred(self.left())
        self.wait(room, 11.9)
        for _ in range(3):
            ready, command = self.step(room)
            if ready:
                break
        self.assertEqual((1, PAUSE, 0), (ready, command.kind, self.status().reason))

    def test_in_a_later_level_the_restart_is_tried_before_the_level_s_own_limit(self):
        # A level after a walked one has the 12 s of the first step from its first picture on; the
        # wait ends before them (review of TEST177), so that the pause is still tried.
        for shown in (2.2, 60.):
            with self.subTest(shown=shown):
                self.fresh_engine()
                old, _, _, restart = self.paused_after_inspection()
                self.ack(restart)
                self.now += 2
                self.observe(self.scene(old, fingerprint=bytes([80]) * 48))
                room = passage.passage_room(mouth=None)
                since = self.now
                for _ in range(140):
                    self.now += STEP
                    view = barred(room) if self.now - since < shown * SECOND else room
                    self.observe(self.scene(view, fingerprint=bytes([160]) * 48))
                    ready, command = self.tick()
                    if ready:
                        break
                self.assertEqual((1, PAUSE, 0), (ready, command.kind, self.status().reason))
                waited = (self.now - since) / SECOND
                self.assertGreaterEqual(waited, min(shown, 10.) - .11)
                self.assertLess(waited, 11.2)

    def test_each_restart_of_a_level_waits_for_its_own_bar(self):
        # The restart was ready and waited; then a passage was seen and walked to.  The next restart
        # is another one: its wait does not begin with the first one's (review of TEST177).
        room = self.left()
        self.wait(barred(room), 8.)
        terrain = passage.passage_room()
        for _ in range(3):
            self.now += STEP
            self.observe(terrain)
            self.assertEqual(0, self.tick()[0])
        self.fit_clear(terrain)
        for _ in range(4):
            command = self.next_move(terrain)
            terrain = self.moved(terrain, command)
        for _ in range(15):
            self.now += STEP
            self.observe(barred(terrain))
            self.assertEqual((0, 0), (self.tick()[0], self.status().reason))
        self.assertEqual(PAUSE, self.next_operation(terrain).kind)

    def test_steps_go_on_under_the_bar(self):
        self.fresh_engine()
        room = passage.passage_room()
        hidden = barred(room)
        self.fit_clear(hidden)
        command = self.next_move(hidden)
        self.assertEqual(3, command.direction)
        self.ack(command)
        self.now = max(self.now, command.target_ns + 80_000_002)
        self.assertEqual(1, self.observe(barred(fixture.translated(room, command.direction))))
        self.assertEqual((1, 0), (self.status().moves, self.status().reason))

    def ending(self):
        """A run that has to end: goods partly in view and no gold."""
        self.fresh_engine()
        room = passage.passage_room(mouth=None)
        partial = deepcopy(room)
        partial.goods = 'partial'
        self.now += STEP
        self.observe(partial)
        self.assertNotEqual(0, self.status().reason)
        return room

    def test_the_pause_that_ends_a_run_waits_until_1_s_before_its_limit(self):
        for shown in (1., 2.2, 10.):
            with self.subTest(shown=shown):
                room = self.ending()
                since, reason, command = self.now, self.status().reason, None
                for _ in range(45):
                    view = barred(room) if self.now + STEP - since < shown * SECOND else room
                    ready, command = self.step(view)
                    if ready:
                        break
                self.assertEqual((1, PAUSE, reason), (ready, command.kind, self.status().reason))
                self.assertAlmostEqual(min(shown, 3.), (self.now - since) / SECOND, delta=.11)
                self.assertEqual(0, self.status().terminal)


class NativeVolumeBarInitial177Tests(unittest.TestCase):
    """The first pause of a run (the loop starts it on a floor)."""
    base = initial117.NativeInitialRestartController117Tests
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if not name.startswith(('test', '__', 'setUpClass', 'tearDownClass'))})

    def first_pause(self, shown):
        """The time from the first floor to the pause, the bar shown for ``shown`` seconds."""
        floor = self.floor(candidate=False)
        since = self.h.now
        for _ in range(60):
            view = bar(floor) if self.h.now - since < shown * SECOND else floor
            self.assertEqual(1, self.observe(view))
            ready, command = self.h.tick()
            if ready:
                self.assertEqual((PAUSE, 0), (command.kind, self.h.status().reason))
                return (self.h.now - since) / SECOND
            self.assertEqual(0, self.h.status().reason)
            self.h.now += STEP
        self.fail('the run never paused')

    def test_the_first_pause_is_immediate_without_the_bar(self):
        self.assertEqual(0, self.first_pause(0))

    def test_the_first_pause_waits_for_the_bar(self):
        self.assertAlmostEqual(1.5, self.first_pause(1.5), delta=.11)

    def test_the_first_pause_is_tried_1_s_before_its_limit(self):
        waited = self.first_pause(10)
        self.assertGreater(waited, 1.5)
        self.assertLess(waited, 3.)


class NativeVolumeBarHold177Tests(unittest.TestCase):
    """The pause in front of goods."""
    base = cycle094.NativeCycle094Tests
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if not name.startswith(('test', '__', 'setUpClass', 'tearDownClass'))})

    def hold(self, shown):
        h = self.h
        goods = h.scene(state=2, gold=2, terrain=fixture.textured())
        goods.goods = 2
        since = h.now
        for _ in range(60):
            view = bar(goods) if h.now - since < shown * SECOND else goods
            self.assertEqual(1, h.observe(view))
            ready, command = h.tick()
            if ready:
                self.assertEqual((PAUSE, 0), (command.kind, h.status().terminal))
                return (h.now - since) / SECOND
            self.assertEqual(0, h.status().terminal)
            h.now += STEP
        self.fail('the goods were never paused at')

    def test_the_pause_at_the_goods_is_immediate_without_the_bar(self):
        self.assertEqual(0, self.hold(0))

    def test_the_pause_at_the_goods_waits_for_the_bar(self):
        self.assertAlmostEqual(2.2, self.hold(2.2), delta=.11)

    def test_the_pause_at_the_goods_is_tried_1_s_before_its_limit(self):
        self.assertAlmostEqual(3., self.hold(10), delta=.11)


class NativeVolumeBarIrregular177Tests(unittest.TestCase):
    """The pause after an enemy held the player on the spot twice."""
    base = irregular110.NativeIrregular110Tests
    setUpClass = classmethod(base.setUpClass.__func__)
    tearDownClass = classmethod(base.tearDownClass.__func__)
    locals().update({name: value for name, value in vars(base).items()
                     if not name.startswith(('test', '__', 'setUpClass', 'tearDownClass'))})

    def held(self, shown):
        """Seconds from the trigger to the pause, and the seconds the trigger's own limit gives."""
        terrain, _, state = self.stalled_checkpoint()
        since = self.h.now
        for _ in range(60):
            self.advance(STEP)
            view = self.h.scene(2, 2, terrain, beat=True)
            self.observe(bar(view) if self.h.now - since < shown * SECOND else view, irregular110.none())
            ready, command = self.h.tick()
            if ready:
                self.assertEqual((PAUSE, 0), (command.kind, self.h.status().terminal))
                return (self.h.now - since) / SECOND, (state.parent_deadline_ns - since) / SECOND
            self.assertEqual(0, self.h.status().terminal)
        self.fail('the pause was never tried')

    def test_the_pause_after_a_held_step_is_immediate_without_the_bar(self):
        self.assertAlmostEqual(.1, self.held(0)[0])

    def test_the_pause_after_a_held_step_waits_for_the_bar(self):
        self.assertAlmostEqual(1.5, self.held(1.5)[0], delta=.11)

    def test_the_pause_after_a_held_step_is_tried_1_s_before_its_limit(self):
        waited, limit = self.held(60)
        self.assertGreater(waited, 1.5)
        self.assertAlmostEqual(limit - 1, waited, delta=.11)


if __name__ == '__main__':
    unittest.main()
