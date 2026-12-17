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
import copy
import ctypes as C
from pathlib import Path
import random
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
from tests import test_native_early_full116 as early_full
from tests import test_native_entered112 as entered
from tests import test_native_open_full108 as open_full
from tests import test_native_upper_cadence141 as cadence
from tests import test_native_upper_postunit_material125 as material
from tests import test_native_upper_postunit118 as postunit
from tests import test_native_upper_snapshot118 as snapshot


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


def reuse(base):
    """base's set-up and helpers, without its tests (they run in their own module).

    On the product core: base's own tests run without the still-frame rule
    (without_still_frame, tests/native_layers.py); these do not."""
    names = {n: None for n in dir(base) if n.startswith("test")}
    names["WITHOUT_STILL_FRAME"] = False
    return type(base.__name__, (base,), names)


def still_after_ack(h, owner=None):
    """Follow the first frame after each ACK with one still frame.

    The same Scene 40 ms later, so the frame that resolves the step is not the
    frame the goods are bound on (TEST155).  The ACK helper is h.ack, or
    owner.ack for the suites that ACK through their own helper.  Returns the
    single-frame original.
    """
    owner = h if owner is None else owner
    ack, single, acked = owner.ack, h.observe_actual, []

    def acked_ack(command, *args, **options):
        result = ack(command, *args, **options)
        acked.append(command.id)
        return result

    def still(scene, **options):
        result = single(scene, **options)
        if acked:
            acked.clear()
            h.now += 40_000_000
            single(scene, **{k: v for k, v in options.items() if k == "prefix"})
        return result
    owner.ack, h.observe_actual = acked_ack, still
    return single


# The bind identity (TEST155, user approved 2026-12-17): a check that ties a
# step to the frame its goods were bound on takes the still frame after the
# step's own frame (step_frame155 in NG2Controller.c).  One witness per check;
# each fails when that check alone keeps the step's own frame.


class EarlyFullStillFrame155Tests(reuse(early_full.NativeEarlyFull116Tests)):
    """cycle_cache_up_history (kind 1) and cycle_early_full_up_refresh.

    The TEST116 set-up (tests/test_native_early_full116.py): an UP step closed
    UNKNOWN by its early FULL frame, with one still frame after it.
    """
    def setUp(self):
        super().setUp()
        armed = self.p.armed

        def still_armed(*args, **options):
            value = armed(*args, **options)
            still_after_ack(value[0])
            return value
        self.p.armed = still_armed

    def test_a_late_unit_after_the_still_bound_early_full_is_credited(self):
        self.pending()
        event = next(e for e in self.h.events() if e.command.id == self.old.id)
        self.assertLess(event.observed_capture_id, self.root.capture_id,
                        "the goods were bound on the still frame after the step's own frame")
        self.assertEqual(1, self.observe(self.late))
        job = self.q.cycle()
        self.assertEqual((self.root.job_id + 1, self.h.number, self.root.prefix, 1),
                         (job.job_id, job.capture_id, job.prefix, job.pending),
                         "the late unit of the UP step needs a new DATA source")
        self.assertEqual((self.counts[0], self.counts[1] + 1),
                         (self.h.status().inputs, self.h.status().moves))


class EnteredStillFrame155Tests(reuse(entered.NativeEntered112Tests)):
    """cycle_full_entered_refresh (and cycle_full_history before it).

    The TEST112 set-up (tests/test_native_entered112.py): a side-door step
    closed UNKNOWN by its FULL frame, with one still frame after it.  The
    set-up's FULL frame has no texture (bytes 80), and two such frames never
    show that the view has not moved; here it has its own texture, unrelated
    to the frames before and after it, as a real frame would.
    """
    def pending(self):
        h, _, _, _ = self.f.p.armed(reserve=False)
        self.h = self.f.h = self.f.q.h = h
        self.q = self.f.q
        late = framing.NativeFullFraming101Tests.full_source()
        late.tiles[(-1, -2)] = "floor"
        late.tiles[(1, 0)] = "floor"
        before = native.translated(late, 2)
        for point in list(before.tiles):
            if before.tiles[point] == "item":
                del before.tiles[point]
        before.tiles[(0, 0)] = "floor"
        before = native.textured(before.tiles)
        before.goods = "unknown"
        h.now += 10_000_000
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, before, beat=True)))
        old = h.next_move(before)
        self.assertEqual(1, old.direction)
        late.signature = native.translated(before, 1).signature
        early = copy.deepcopy(late)
        early.tiles.pop((-1, -2))
        rng = random.Random(155112)
        early.signature = bytes(rng.randrange(20, 240) for _ in range(23296))
        self.assertEqual(((0, 0, 0), (2, 0, 0), (0, 0, 0), (1, -1, 0)),
                         (h.motion(before, early, 1), h.motion(early, early, 1),
                          h.motion(early, late, 1), h.motion(before, late, 1)))
        still = still_after_ack(h)
        h.ack(old)
        h.now = max(h.now + 2, old.target_ns + 100_000_000)
        self.assertEqual(1, h.observe_actual(h.scene(2, 2, early, beat=True)))
        h.observe_actual = still
        self.assertEqual(0, h.status().input_state)
        self.old, self.late = old, late
        self.moves, self.inputs = h.status().moves, h.status().inputs
        self.q.assess(0, 1, framing.NativeFullFraming101Tests.result)
        return self.q.cycle()

    def test_a_late_unit_refreshes_the_still_bound_full_source(self):
        old = self.pending()
        self.assertEqual(3, old.state, "the framing is admitted on the still frame")
        event = next(e for e in self.h.events() if e.command.id == self.old.id)
        self.assertEqual((2, 0), (event.outcome, event.motion))
        self.assertLess(event.observed_capture_id, old.capture_id)
        self.assertEqual(1, self.observe())
        new = self.q.cycle()
        self.assertEqual((old.job_id + 1, self.h.number, 1, 1),
                         (new.job_id, new.capture_id, new.pending, new.state),
                         "the later MOVED frame of the step admits fresh FULL data")
        self.assertEqual((self.moves + 1, self.inputs, 0),
                         (self.h.status().moves, self.h.status().inputs, self.h.status().input_state))


class OpenFullStillFrame155Tests(reuse(open_full.NativeOpenFull108Tests)):
    """cycle_full_opening_history.

    The TEST108 set-up (tests/test_native_open_full108.py): the door opening's
    own frame shows the goods, with one still frame after it.
    """
    def setUp(self):
        super().setUp()
        harness = self.p.harness

        def still_harness(*args, **options):
            h = harness(*args, **options)
            still_results(h)
            return h
        self.p.harness = still_harness

    def test_the_opening_admits_the_entry_step_on_its_still_frame(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                source, opening, state, moves, command = self.ticket(direction=direction)
                event = next(e for e in self.h.events() if e.command.id == opening.id)
                self.assertLess(event.observed_capture_id, state.capture_id)


class UpperCadenceStillFrame155Tests(reuse(cadence.NativeUpperCadence141Tests)):
    """The whole upper route on still frames (not a single check's witness).

    The TEST141 phone cadence route (tests/test_native_upper_cadence141.py):
    after each step the phone's next frame (46.6 ms later) is the still frame,
    and the route still reaches all five moves.
    """
    def test_the_route_reaches_all_five_moves_on_still_frames(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.setUp()
                h = self.h
                single = still_after_ack(h, self.u)
                source, base = self.u.pending(direction)
                h.observe_actual = single
                command = self.u.ticket(source)
                for index, wanted in enumerate((direction, direction, 4, 4, 4)):
                    if index:
                        command = self.phone_ticket(source, target)
                    self.assertEqual(wanted, command.direction)
                    target = command.target_ns
                    self.phone_ack(command, source)
                    latest = native.translated(source, wanted)
                    if index < 4:
                        latest.tiles[native.DIRS[(direction, 4, 4, 4)[index]]] = "floor"
                    latest.protected = self.u.cross(
                        {p for p, kind in latest.tiles.items() if kind == "item"})
                    h.now = command.target_ns + cadence.MOVED_COMMIT_AFTER_TARGET
                    before = self.q.cycle()
                    self.phone_frame(latest)
                    self.assertEqual((command.id, 2, 1), (h.events()[-1].command.id,
                                     h.events()[-1].outcome, h.events()[-1].motion))
                    self.assertEqual(before.job_id, self.q.cycle().job_id,
                                     "the step's own frame is not the source")
                    h.now += cadence.FRAME_INTERVAL
                    self.phone_frame(latest)
                    self.assertEqual((before.job_id + 1, h.number), (self.q.cycle().job_id,
                                     self.q.cycle().capture_id))
                    source = latest
                    self.u.assess(source)
                self.assertEqual((7, 6), (h.status().inputs, h.status().moves))


class UpperMaterialStillFrame155Tests(reuse(material.NativeUpperPostunitMaterial125Tests)):
    """upper_postunit_material125.

    The TEST125 set-up (tests/test_native_upper_postunit_material125.py): the
    actual H1 step with one still frame after its own frame, then a known
    remote palette change.
    """
    def test_a_known_far_palette_keeps_the_still_bound_H1_job(self):
        t, h = self.t, self.h
        self.direction = 1
        single = still_after_ack(h, t)
        source, _base = t.pending(1)
        h.observe_actual = single
        command = t.ticket(source)
        self.assertEqual(1, command.direction)
        t.ack(command, source)
        d = native.DIRS[1][0]
        latest = native.translated(source, 1)
        latest.tiles[(d, 0)] = "floor"
        latest.tiles[(d, 4)] = latest.tiles[(0, 4)] = "item"
        latest.protected = t.cross({p for p, kind in latest.tiles.items() if kind == "item"})
        h.observe_actual(h.scene(2, 2, latest, beat=True))
        h.now += 40_000_000
        h.observe_actual(h.scene(2, 2, latest, beat=True))
        state = t.q.cycle()
        self.assertEqual((1, 1, command.id, h.number),
                         (state.pending, state.partial, state.prefix, state.capture_id))
        self.assertLess(h.events()[-1].observed_capture_id, state.capture_id)
        self.p.safe_current(latest)
        state = t.q.cycle()
        self.assertEqual((3, 0, 1, 0), (state.state, state.pending, state.partial, state.candidate_latched))
        t.frame(self.known_palette(latest))
        current = t.q.cycle()
        self.assertEqual((state.job_id, state.capture_id, state.prefix, 0),
                         (current.job_id, current.capture_id, current.prefix, current.pending),
                         "a known remote palette keeps the still-bound H1 job")


class UpperPostunitStillFrame155Tests(reuse(postunit.NativeUpperPostunit118Tests)):
    """upper_postunit_slot.

    The TEST118 post-unit set-up (tests/test_native_upper_postunit118.py,
    one prior move, the CI260 clocks): the unit's own frame, then a still
    frame that ends 20 ms later and moves the later clocks by 20 ms.  The
    unissued next physical beat is still kept.
    """
    def test_the_next_beat_is_kept_after_the_still_bound_unit(self):
        shift = 20_000_000
        fixture = snapshot.NativeUpperSnapshot118Tests(methodName="runTest")
        fixture.lib = self.lib
        fixture.setup_case()
        self.addCleanup(fixture.doCleanups)
        self.t, self.h = t, h = fixture.t, fixture.h
        single = still_after_ack(h, t)
        source, _ = t.pending(1)
        h.observe_actual = single
        parent = t.q.cycle().continuation_deadline_ns
        command = t.ticket(source)
        self.assertEqual(1, command.direction)
        while h.now < command.not_before_ns:
            t.frame(source, min(20_000_000, command.not_before_ns - h.now))
        h.now = command.not_before_ns + 1_481_500
        self.assertEqual(1, self.lib.ng2_controller_begin(h.engine, command.id, h.now, 1, 0, 1))
        h.now += 351_364_917
        self.assertEqual(1, self.lib.ng2_controller_complete(h.engine, command.id, h.now, 1))
        h.prefix = command.id
        source = native.translated(source, 1)
        source.tiles[native.DIRS[1]] = "floor"
        source.protected = t.cross({p for p, k in source.tiles.items() if k == "item"})
        ack = h.events()[-1].end_ns
        before = t.q.cycle()
        self.observe(source, ack + 14_255_417, ack + 47_304_750, ack + 63_880_292)
        self.assertEqual((before.job_id, 1), (t.q.cycle().job_id, h.events()[-1].motion),
                         "the unit's own frame is not the source")
        self.observe(source, ack + 47_304_751, ack + 47_304_750 + shift, ack + 63_880_292 + shift)
        state = t.q.cycle()
        self.assertEqual((before.job_id + 1, 1, h.number), (state.job_id, state.pending, state.capture_id))
        self.assertLess(h.events()[-1].observed_capture_id, state.capture_id)
        self.unit_end = ack + 47_304_750
        self.assess(source, ack + 66_703_667 + shift, ack + 79_506_208 + shift)
        self.observe(copy.deepcopy(source), ack + 83_432_292 + shift, ack + 100_480_708 + shift,
                     ack + 117_839_333 + shift)
        h.now = ack + 121_304_292 + shift
        nominal = command.target_ns + native.PERIOD - h.status().lead_ns
        self.assertGreater(nominal, h.now)
        self.assertLess(nominal - h.now, 50_000_000)
        counts = h.status().inputs, h.status().moves
        ready, latest = h.tick()
        self.assertEqual((1, 4, 1), (ready, latest.kind, latest.direction),
                         "a proved post-unit next physical beat is still unissued and future")
        self.assertLessEqual(abs(latest.target_ns - (command.target_ns + native.PERIOD)), native.PERIOD * .08)
        self.assertEqual(counts, (h.status().inputs, h.status().moves))
        self.assertEqual(parent, t.q.cycle().continuation_deadline_ns)


if __name__ == "__main__":
    unittest.main()
