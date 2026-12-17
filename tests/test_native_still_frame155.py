"""TEST155 fix 3: the goods are judged only on a still frame.

The user approved on 2026-12-17 (TEST154 lap 6, FR-155-STILL-FRAME): after a
step the camera scrolls for several frames.  In 22ca7858 frames 122 and 123
were both taken while the view still moved (123 started 284 ms after the
input); the controller bound the goods job to 123, whose shifted view read as
partial goods, and the run stopped undecided.  A frame is still when its image
has not moved since the previous frame the controller observed (zero image
motion: ng2_motion BLOCKED at 0,0).  While the camera moves, the goods hold
waits for the next frame; the first frame that has not moved is the source.
Synthetic clocks and Scenes, not iPhone acceptance.
"""
import ctypes as C
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import test_native_controller as native
from tests import test_native_visible_evidence147 as v147
from tests import test_native_cycle094 as c094
from tests import test_native_entry_episode102 as entry
from tests import test_native_full_framing101 as framing
from tests import test_native_lower_observation104 as lower
from tests import test_native_upper118 as upper


class StillFrame155Tests(unittest.TestCase):
    """The TEST094 cycle set-up (the cycle constructor and its status)."""
    setUpClass = classmethod(c094.NativeCycle094Tests.setUpClass.__func__)
    tearDownClass = classmethod(c094.NativeCycle094Tests.tearDownClass.__func__)
    setUp = c094.NativeCycle094Tests.setUp
    cycle = c094.NativeCycle094Tests.cycle
    goods = c094.NativeCycle094Tests.goods
    search_restart_first_goods = c094.NativeCycle094Tests.search_restart_first_goods

    def step_into_goods(self, amount):
        h = self.h
        terrain = h.fit()
        move = h.next_move(terrain)
        h.ack(move)
        view = native.translated(terrain, move.direction, amount)
        view.goods = "visible"
        h.observed_result(move, view)
        return terrain, move

    def frame(self, terrain, move, amount=9):
        h = self.h
        view = native.translated(terrain, move.direction, amount)
        view.goods = "visible"
        h.now += 40_000_000
        return h.observe(h.scene(2, 2, view, beat=True))

    def test_a_frame_taken_while_the_camera_scrolls_is_not_the_source(self):
        h = self.h
        terrain, move = self.step_into_goods(5)
        self.assertEqual((1, 0), (self.cycle().pending, self.cycle().capture_id))
        self.frame(terrain, move)
        self.assertEqual((1, 0), (self.cycle().pending, self.cycle().capture_id),
                         "the view moved again since the previous frame")
        self.frame(terrain, move)
        self.assertEqual((1, h.number), (self.cycle().pending, self.cycle().capture_id))

    def test_the_first_frame_after_a_step_waits_for_one_that_has_not_moved(self):
        h = self.h
        terrain, move = self.step_into_goods(9)
        self.assertEqual(0, self.cycle().capture_id, "compared with the frame before the step it moved")
        self.frame(terrain, move)
        self.assertEqual(h.number, self.cycle().capture_id)
        self.assertEqual((1, 2), (h.tick()[0], h.events()[-1].command.kind))

    def test_a_tick_between_the_moving_frame_and_the_still_frame_does_not_pause(self):
        # Review P0-1 (2026-12-17): the controller ticks between frames.  The
        # holding PAUSE must wait for the still frame; a PAUSE reserved on the
        # moving frame would leave only PAUSE frames, which never bind.
        h = self.h
        terrain, move = self.step_into_goods(9)
        self.assertEqual((1, 0), (self.cycle().pending, self.cycle().capture_id))
        h.now += 20_000_000
        result, command = h.tick()
        self.assertEqual((0, 0), (result, command.kind), "no PAUSE before the goods are bound")
        self.frame(terrain, move)
        self.assertEqual((1, h.number), (self.cycle().pending, self.cycle().capture_id))
        self.assertEqual((1, 2), (h.tick()[0], h.events()[-1].command.kind))

    def unmoved(self, terrain, goods):
        return native.nav.Scene(dict(terrain.tiles), set(terrain.gold), goods,
                                set(terrain.protected), terrain.signature)

    def test_the_frame_that_ends_the_step_wait_is_not_itself_a_still_frame(self):
        # Review P1-3: a still frame is compared with a frame taken after the
        # step's motion wait ended, never with one taken while it ran.  Here
        # goods come into view and end the wait; that frame is not compared
        # with the frame before it, the next one is.
        h = self.h
        terrain = h.fit()
        move = h.next_move(terrain)
        h.ack(move)
        h.now += 20_000_000
        h.observe(h.scene(2, 2, self.unmoved(terrain, "unknown"), beat=True))
        self.assertEqual(3, h.status().input_state, "the step still waits for its motion")
        h.now += 20_000_000
        h.observe(h.scene(2, 2, self.unmoved(terrain, "visible"), beat=True))
        self.assertEqual((0, 1), (h.status().input_state, h.status().reason), "the goods ended the wait")
        self.assertEqual((1, 0), (self.cycle().pending, self.cycle().capture_id))
        h.now += 20_000_000
        h.observe(h.scene(2, 2, self.unmoved(terrain, "visible"), beat=True))
        self.assertEqual(h.number, self.cycle().capture_id)

    def test_a_frame_taken_before_the_ack_is_not_the_frame_a_still_frame_is_compared_with(self):
        # Review P1-3: both frames of a still pair are taken after the step's
        # ACK.  A frame taken before the ACK but delivered after it (TEST154
        # 22ca7858 frame 122) may end the wait; the next frame is not still
        # against it.
        h = self.h
        terrain = h.fit()
        move = h.next_move(terrain)
        h.ack(move)
        ack = h.now
        view = native.translated(terrain, move.direction, 9)
        view.goods = "visible"
        h.now += 20_000_000
        h.observe(h.scene(2, 2, view, beat=True), start=ack - 30_000_000, end=ack - 10_000_000)
        self.assertEqual((0, 0), (h.status().input_state, self.cycle().capture_id))
        self.frame(terrain, move)
        self.assertEqual(0, self.cycle().capture_id, "compared with a frame taken before the ACK")
        self.frame(terrain, move)
        self.assertEqual(h.number, self.cycle().capture_id)

    def test_goods_after_a_pause_and_a_restart_bind_on_their_first_frame(self):
        # Review P1-3: only a MOVE scrolls the camera.  A PAUSE or a RESTART
        # makes no wait (also pinned by test_native_cycle094's search-restart
        # tests).
        first, restart = self.search_restart_first_goods(2)
        self.assertEqual((self.h.number, restart.id), (self.cycle().capture_id, self.cycle().prefix))

    def test_a_new_level_does_not_wait_for_the_old_level_step(self):
        # Review P2: the last step of a level whose frames never showed goods
        # leaves its wait open; a proven new level (reset_level) clears it, so
        # the new level's first goods frame binds.
        with tempfile.TemporaryDirectory(prefix="still155-") as directory:
            source = Path(directory) / "reset155.c"
            source.write_text('#include "' + str(v147.CORE / "NG2Controller.c") + '"\n'
                              "int reset155(void){static NG2Controller p;\n"
                              " p.step_unsettled155=7;p.still_wait155=2;reset_level(&p,1);\n"
                              " return (int)p.step_unsettled155*10+p.still_wait155;}\n")
            objects = []
            for path in (source, v147.CORE / "NG2Beat.c", v147.CORE / "NG2Navigation.c",
                         v147.CORE / "NG2Perception.c"):
                target = Path(directory) / (path.stem + ".o")
                subprocess.run(["cc", "-std=c11", "-O0", "-Wall", "-Wextra", "-Werror", "-fPIC",
                                "-I" + str(v147.CORE), "-c", str(path), "-o", str(target)],
                               check=True, capture_output=True)
                objects.append(str(target))
            library = Path(directory) / "reset155.so"
            subprocess.run(["cc", "-shared", *objects, "-lm", "-o", str(library)], check=True, capture_output=True)
            self.assertEqual(0, C.CDLL(str(library)).reset155())

    def test_goods_seen_without_a_step_bind_on_their_first_frame(self):
        h = self.h
        h.fit()
        h.now += 100_000_000
        self.goods()
        self.assertEqual(h.number, self.cycle().capture_id, "no step: the camera has not moved")


def still_results(h):
    """Follow each set-up step's resolving frame with one still frame.

    The earlier fixtures bind on the frame that resolves a step; with the
    TEST155 rule the bind is on the next, still frame, which this adds (the
    same Scene 40 ms later).  Returns the single-frame original.
    """
    single = h.observed_result

    def still(command, terrain, offset=80_000_002):
        single(command, terrain, offset)
        h.now += 40_000_000
        h.observe(h.scene(2, 2, terrain, beat=True))
    h.observed_result = still
    return single


class EntryStillFrame155Tests(unittest.TestCase):
    """Review P1-1: the entry episode's UP step binds its goods on a still frame.

    The TEST102 entry episode set-up (tests/test_native_entry_episode102.py).
    """
    setUpClass = classmethod(entry.NativeEntryEpisode102Tests.setUpClass.__func__)
    tearDownClass = classmethod(entry.NativeEntryEpisode102Tests.tearDownClass.__func__)
    setUp = entry.NativeEntryEpisode102Tests.setUp
    fresh = entry.NativeEntryEpisode102Tests.fresh
    origin = entry.NativeEntryEpisode102Tests.origin
    ticket = entry.NativeEntryEpisode102Tests.ticket
    waiting = entry.NativeEntryEpisode102Tests.waiting
    bounded = entry.NativeEntryEpisode102Tests.bounded

    def test_the_frame_that_resolves_the_up_step_is_not_the_source(self):
        h, q = self.h, self.q
        single = still_results(h)
        terrain = self.origin()
        command = self.ticket(terrain)
        h.observed_result = single
        h.ack(command)
        latest = native.translated(terrain, 3)
        latest.goods = "partial"
        h.observed_result(command, latest)
        event = next(e for e in h.events() if e.command.id == command.id)
        self.assertEqual((1, 0, -1), (event.motion, event.dx, event.dy))
        self.assertEqual(0, q.cycle().pending, "the resolving frame moved since the frame before")
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((1, h.number, command.id, 1), (job.pending, job.capture_id, job.prefix, job.partial))


class LowerStillFrame155Tests(unittest.TestCase):
    """Review P1-1: the lower observation's local DOWN binds its goods on a still frame.

    The TEST104 lower observation set-up (tests/test_native_lower_observation104.py).
    """
    @classmethod
    def setUpClass(cls):
        lower.refresh.NativePartialRefresh104Tests.setUpClass(layer_of=cls)
        cls.lib = lower.refresh.NativePartialRefresh104Tests.lib

    tearDownClass = classmethod(lower.NativeLowerObservation104Tests.tearDownClass.__func__)
    setUp = lower.NativeLowerObservation104Tests.setUp
    exact_mask = lower.NativeLowerObservation104Tests.exact_mask
    lower_source = lower.NativeLowerObservation104Tests.lower_source
    assess_partial = lower.NativeLowerObservation104Tests.assess_partial
    move = lower.NativeLowerObservation104Tests.move

    def test_the_frame_that_resolves_the_local_down_is_not_the_source(self):
        h, q, f = self.h, self.q, self.f
        single = still_results(h)
        source, opening = self.lower_source()
        self.assertEqual(1, f.p.observe(source))
        at_gate = f.actual_move(source, h.next_move(source))
        self.assess_partial(at_gate)
        self.assertEqual(1, f.p.observe(at_gate))
        interior = f.actual_move(at_gate, h.next_move(at_gate))
        self.assess_partial(interior)
        self.assertEqual(1, f.p.observe(interior))
        lower_view = self.move(interior, h.next_move(interior))
        self.assess_partial(lower_view)
        self.assertEqual(1, f.p.observe(lower_view))
        further = h.next_move(lower_view)
        self.assertEqual((4, 4), (further.kind, further.direction))
        before = q.cycle()
        h.observed_result = single
        latest = native.translated(lower_view, further.direction)
        latest.protected = self.exact_mask({p for p, k in latest.tiles.items() if k == 'item'})
        latest.goods = 'visible'
        h.ack(further)
        h.observed_result(further, latest)
        event = next(e for e in h.events() if e.command.id == further.id)
        self.assertEqual((1, 0, 1), (event.motion, event.dx, event.dy))
        self.assertEqual(before.job_id, q.cycle().job_id, "the resolving frame moved since the frame before")
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((before.job_id + 1, 1, h.number, further.id),
                         (job.job_id, job.pending, job.capture_id, job.prefix))


class UpperStillFrame155Tests(unittest.TestCase):
    """Review P1-1: the upper observation's step binds its goods on a still frame.

    The TEST118 upper set-up (tests/test_native_upper118.py), on the product core.
    """
    U = upper.NativeUpper118Tests
    WORKER, CALLBACK, SYNTH, RESPONSE = U.WORKER, U.CALLBACK, U.SYNTH, U.RESPONSE
    setUpClass = classmethod(U.setUpClass.__func__)
    tearDownClass = classmethod(U.tearDownClass.__func__)
    setUp = U.setUp
    point = staticmethod(U.point)
    cross = staticmethod(U.cross)
    frame, ticket, ack, pending, assess = U.frame, U.ticket, U.ack, U.pending, U.assess

    def test_the_frame_that_resolves_the_upper_step_is_not_the_source(self):
        h, q = self.h, self.q
        single, acked = h.observe_actual, []

        def ack(command, source):
            self.U.ack(self, command, source)
            acked.append(command.id)

        def still(scene, **options):
            # Only the frame after an ACK resolves a step; it gets its still frame.
            result = single(scene, **options)
            if acked:
                acked.clear()
                h.now += 40_000_000
                single(scene, **options)
            return result
        self.ack, h.observe_actual = ack, still
        source, base = self.pending(1)
        command = self.ticket(source)
        self.assertEqual(1, command.direction)
        self.ack(command, source)
        latest = native.translated(source, 1)
        latest.tiles[native.DIRS[1]] = 'floor'
        latest.protected = self.cross({p for p, kind in latest.tiles.items() if kind == 'item'})
        h.observe_actual = single
        before = q.cycle()
        single(h.scene(2, 2, latest, beat=True))
        event = h.events()[-1]
        self.assertEqual((1, *native.DIRS[1]), (event.motion, event.dx, event.dy))
        self.assertEqual(before.job_id, q.cycle().job_id, "the resolving frame moved since the frame before")
        h.now += 40_000_000
        single(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((before.job_id + 1, 1, h.number, command.id),
                         (job.job_id, job.pending, job.capture_id, job.prefix))
        self.assess(latest)


class FullFramingStillFrame155Tests(unittest.TestCase):
    """Review P1-1: the full framing step binds its goods on a still frame.

    The TEST101 full framing set-up (tests/test_native_full_framing101.py),
    with one still frame after the source frame of its set-up.
    """
    F = framing.NativeFullFraming101Tests
    setUpClass = classmethod(F.setUpClass.__func__)
    tearDownClass = classmethod(F.tearDownClass.__func__)
    setUp = F.setUp
    full_source = staticmethod(F.full_source)
    result = staticmethod(F.result)
    admitted, ticket = F.admitted, F.ticket

    def pending(self):
        h, terrain, old, _ = self.p.armed(direction=1, actual_opening=True)
        self.h = self.q.h = h
        before = h.status()
        h.ack(old)
        source = self.full_source()
        # The set-up's source frame keeps its time; the frame 40 ms before it
        # ends the step's wait, so the source frame is the still frame.
        h.now = max(h.now + 2, old.target_ns + 60_000_000)
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        h.now += 40_000_000
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, source, beat=True)))
        self.q.assess(0, 1, self.result)
        return source, old, self.q.cycle(), before.moves

    def test_the_frame_that_resolves_the_framing_step_is_not_the_source(self):
        source, old, state, moves, command = self.ticket()
        h, q = self.h, self.q
        h.ack(command)
        latest = native.translated(source, command.direction)
        latest.goods = 'visible'
        h.observed_result(command, latest)
        self.assertEqual((moves + 1, state.job_id), (h.status().moves, q.cycle().job_id),
                         "the resolving frame moved since the frame before")
        h.now += 40_000_000
        h.observe(h.scene(2, 2, latest, beat=True))
        job = q.cycle()
        self.assertEqual((state.job_id + 1, 1, h.number), (job.job_id, job.pending, job.capture_id))
        self.assertLessEqual(job.continuation_deadline_ns, state.continuation_deadline_ns)


if __name__ == "__main__":
    unittest.main()
