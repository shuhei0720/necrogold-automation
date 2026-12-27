"""TEST176 (TEST175 9d245fa7, 837efebc, c80107d1): one place keeps a motion answer.

ng2_motion compares two whole pictures: 4 to 10 ms on the iPhone.  Its answer
depends on the two pictures and the direction only.  The observation that
keeps a reserved step already compares the step's own picture with the newest
one; the send permission (ng2_controller_begin) asks the same question again.
A step may be sent for 10 ms, so a permission that compared again could end
after the window and the step was not sent (``capture``).  FR-117, FR-118,
FR-120 and FR-152 each kept the answer for one route, and the routes added
later (the upper route's still view, the step into a just-opened door) had
none.

Rule (FR-175-BEGIN-MOTION): the controller asks through one function
(view_motion), which keeps the last answers with the complete bytes of both
pictures and the direction.  Equal bytes give the kept answer, so it is the
answer a new comparison would give; any other byte is a new comparison.

Generated entrances (TEST125's upper route, TEST164's opened door) on the
product controller, with every real comparison counted.  These are not device
frames.
"""
import atexit
import ctypes as C
from copy import deepcopy
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tests import native_layers
from tests import test_native_controller as native
from tests import test_native_partial_begin120 as begin120
from tests import test_native_doorway_wait164 as doorway
from tests import test_native_still_view149 as still149
from tests import test_native_upper_begin118 as counter
from tests.native_layers import without_still_frame


def every_kind_of_picture():
    """Pairs that stand still, move by one cell each way, or cannot be told."""
    base = native.textured({(0, 0): 'floor', (0, -1): 'floor', (0, 1): 'floor', (1, 0): 'floor',
                            (-1, 0): 'floor', (3, 2): 'stone', (-4, 1): 'dirt', (5, -2): 'stone'})
    dark = deepcopy(base)
    dark.signature = bytes([40]) * 23296
    far = deepcopy(base)
    far.tiles[(6, -3)] = 'stone'
    other_state = deepcopy(base)
    other_state.tiles.pop((0, 0))
    return [base, far, dark, other_state] + [native.translated(base, d) for d in (1, 2, 3, 4)]


class MotionOnce176Tests(unittest.TestCase):
    """The one function itself."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='motion-once176-')
        folder = Path(cls.tmp.name)
        probe = folder / 'probe.c'
        probe.write_text('''#include "NG2Core.h"
static unsigned asked;
static int counted(const NG2Scene *a,const NG2Scene *b,int32_t d,NG2Motion *out){++asked;return ng2_motion(a,b,d,out);}
#define ng2_motion counted
#include "NG2Controller.c"
#undef ng2_motion
unsigned once_asked(void){return asked;}
int once_view(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int32_t d,NG2Motion *out){return view_motion(p,a,b,d,out);}
int once_kept(void){return MOTION_KEPT;}
void once_forget(NG2Controller *p){free(p->motions);p->motions=NULL;}
''')
        library = folder / 'probe.so'
        subprocess.run(['cc', '-std=c99', '-O2', '-fno-fast-math', '-ffp-contract=off', '-Wall', '-Wextra', '-Werror',
                        '-pedantic', '-fPIC', '-shared', '-I' + str(native.CORE), str(probe),
                        *(str(native.CORE / (name + '.c')) for name in ('NG2Perception', 'NG2Navigation', 'NG2Beat')),
                        '-lm', '-o', str(library)], check=True)
        cls.lib = lib = C.CDLL(str(library))
        pair = [C.POINTER(native.Scene), C.POINTER(native.Scene), C.c_int32, C.POINTER(counter.Motion)]
        lib.ng2_motion.argtypes = pair
        lib.once_view.argtypes = [C.c_void_p, *pair]
        lib.once_asked.restype = C.c_uint
        lib.once_forget.argtypes = [C.c_void_p]
        lib.ng2_controller_create.argtypes = [C.c_uint64]
        lib.ng2_controller_create.restype = C.c_void_p
        lib.ng2_controller_destroy.argtypes = [C.c_void_p]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.engine = self.lib.ng2_controller_create(1_000_000_000)
        self.addCleanup(self.lib.ng2_controller_destroy, self.engine)
        self.scenes = [self.scene(t) for t in every_kind_of_picture()]

    @staticmethod
    def scene(terrain):
        return native.NativeControllerTests.scene(None, 2, 0, terrain)

    def answer(self, ask, a, b, d):
        out = counter.Motion()
        out.kind = out.dx = out.dy = 77  # an answer that is not written must not be invented either
        result = ask(C.byref(a), C.byref(b), d, C.byref(out))
        return result, bytes(out)

    def view(self, a, b, d):
        return self.answer(lambda *args: self.lib.once_view(self.engine, *args), a, b, d)

    def real(self, a, b, d):
        return self.answer(self.lib.ng2_motion, a, b, d)

    def test_every_answer_is_the_answer_of_a_new_comparison(self):
        pairs = [(i, j, d) for i in range(len(self.scenes)) for j in range(len(self.scenes)) for d in (0, 1, 2, 3, 4)]
        kinds = set()
        for order in (pairs, pairs[::-1], pairs[::7] * 2):
            for i, j, d in order:
                a, b = self.scenes[i], self.scenes[j]
                want = self.real(a, b, d)
                self.assertEqual(want, self.view(a, b, d), (i, j, d))
                self.assertEqual(want, self.view(a, b, d), (i, j, d, 'again'))
                kinds.add(want[0] and counter.Motion.from_buffer_copy(want[1]).kind)
        self.assertGreaterEqual(len(kinds), 3, 'still, moved and unknown pairs were compared')

    def test_the_same_question_is_compared_once(self):
        a, b = self.scenes[0], self.scenes[1]
        before = self.lib.once_asked()
        for _ in range(5):
            self.view(a, b, 1)
        copied = native.Scene.from_buffer_copy(bytes(b))
        self.view(a, copied, 1)
        self.assertEqual(1, self.lib.once_asked() - before, 'equal bytes are the same picture')

    def test_any_other_byte_or_direction_is_a_new_comparison(self):
        a, b = self.scenes[0], self.scenes[1]
        self.view(a, b, 1)
        size = C.sizeof(native.Scene)
        for offset in (0, size // 2, size - 1):
            for which in (0, 1):
                with self.subTest(offset=offset, which=which):
                    pair = [native.Scene.from_buffer_copy(bytes(a)), native.Scene.from_buffer_copy(bytes(b))]
                    C.cast(C.byref(pair[which]), C.POINTER(C.c_uint8))[offset] ^= 1
                    before = self.lib.once_asked()
                    self.view(*pair, 1)
                    self.assertEqual(1, self.lib.once_asked() - before)
        before = self.lib.once_asked()
        self.view(a, b, 2)
        self.view(b, a, 1)
        self.assertEqual(2, self.lib.once_asked() - before, 'direction and order are part of the question')

    def test_the_answer_used_last_is_kept_longest(self):
        kept = self.lib.once_kept()
        pictures = []
        for value in range(kept + 1):
            one = native.Scene.from_buffer_copy(bytes(self.scenes[1]))
            C.cast(C.byref(one), C.POINTER(C.c_uint8))[C.sizeof(native.Scene) - 1] ^= value
            pictures.append(one)
        a = self.scenes[0]
        for one in pictures[:kept]:
            self.view(a, one, 1)
        self.view(a, pictures[0], 1)
        self.view(a, pictures[kept], 1)
        before = self.lib.once_asked()
        self.view(a, pictures[0], 1)
        self.assertEqual(0, self.lib.once_asked() - before)
        self.view(a, pictures[1], 1)
        self.assertEqual(1, self.lib.once_asked() - before, 'the oldest question made room')

    def test_without_the_memory_every_question_is_compared(self):
        self.lib.once_forget(self.engine)
        a, b = self.scenes[0], self.scenes[1]
        before = self.lib.once_asked()
        self.assertEqual(self.real(a, b, 1), self.view(a, b, 1))
        self.view(a, b, 1)
        self.assertEqual(2, self.lib.once_asked() - before)


class MotionOnlyThere176Tests(unittest.TestCase):
    def test_the_controller_asks_through_the_one_function(self):
        """A route added later cannot forget the memory: it has no other way to ask."""
        source = (native.CORE / 'NG2Controller.c').read_text()
        code = re.sub(r'/\*.*?\*/', '', source, flags=re.S)
        asked = [m.start() for m in re.finditer(r'\bng2_motion\s*\(', code)]
        body = re.search(r'\nstatic int view_motion\(.*?\n\}\n', code, re.S)
        self.assertIsNotNone(body, 'the one function')
        self.assertTrue(asked)
        self.assertEqual([], [code[at:at + 60] for at in asked if not body.start() <= at < body.end()])


_counted = {}


def counted_core(core):
    """A copy of ``core`` whose controller counts its real comparisons."""
    core = Path(core).resolve()
    if core not in _counted:
        temp = tempfile.mkdtemp(prefix='ng2-counted176-')
        atexit.register(shutil.rmtree, temp, True)
        target = Path(temp) / core.name
        shutil.copytree(core, target)
        source = target / 'NG2Controller.c'
        source.write_text(source.read_text().replace('#include <string.h>\n', '''#include <string.h>
static unsigned compared176;
void ng2_compared176_reset(void);
unsigned ng2_compared176(void);
void ng2_compared176_reset(void){compared176=0;}
unsigned ng2_compared176(void){return compared176;}
static int count_motion176(const NG2Scene *a,const NG2Scene *b,int32_t d,NG2Motion *out){++compared176;return ng2_motion(a,b,d,out);}
#define ng2_motion count_motion176
''', 1))
        _counted[core] = target
    return _counted[core]


_layer, counted = native_layers._rule_layer(counted_core, 'COUNTED176', 'counted', 'TEST176')


@without_still_frame
class UpperPermission176Tests(still149.UpperAfterRebind149Tests):
    """9d245fa7, c80107d1: the upper route's step in a still view with one far
    reading.  The set-up of TEST118 counts the comparisons already."""

    def test_the_permission_compares_nothing_again(self):
        first, _bound, command = self.reserved()
        second = deepcopy(first)
        second.tiles[(6, -3)] = 'stone'
        self.t.frame(second)
        while self.h.now < command.not_before_ns:
            self.t.frame(second, min(20_000_000, command.not_before_ns - self.h.now))
        self.lib.ng2_begin118_count_reset()
        sent = self.lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1)
        self.assertEqual((1, 2, 0), (sent, self.h.status().input_state, self.lib.ng2_begin118_count()),
                         'the observation already compared these two pictures')


for _name in [n for n in dir(still149.UpperAfterRebind149Tests) if n.startswith('test_')]:
    setattr(UpperPermission176Tests, _name, None)


@counted
class DoorwayPermission176Tests(doorway.NativeDoorwayWait164Tests):
    """837efebc: the step into a just-opened door while the cut row reads differently."""

    def test_the_permission_compares_nothing_again(self):
        terrain, original = self.waiting()
        later = self.cut_signs(terrain)
        self.observe(later)
        self.assertEqual((doorway.SEARCH, original.job_id), (self.q.cycle().state, self.q.cycle().job_id))
        command = self.h.next_move(later)
        while self.h.now < command.not_before_ns:
            self.h.now += min(20_000_000, command.not_before_ns - self.h.now)
            self.h.observe(self.h.scene(2, 2, later, beat=True))
        lib = self.h.lib
        lib.ng2_compared176_reset()
        sent = lib.ng2_controller_begin(self.h.engine, command.id, self.h.now, 1, 0, 1)
        self.assertEqual((1, 2, 0), (sent, self.h.status().input_state, lib.ng2_compared176()),
                         'the observation already compared these two pictures')


for _name in [n for n in dir(doorway.NativeDoorwayWait164Tests) if n.startswith('test_')]:
    setattr(DoorwayPermission176Tests, _name, None)


class ChangedIdentity176Tests(begin120.NativePartialBegin120Tests):
    """The kept answer carries no permission: whatever identity, clock, route
    fact or picture changes before the send, the controller with the memory
    decides exactly what one that compares every time decides."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with native_layers.motion_memory_layer():
            cls.compared = type('Compared176Tests', (begin120.NativePartialBegin120Tests,), {})
            cls.compared.setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.compared.tearDownClass()
        super().tearDownClass()

    def decision(self, case, fault, direction):
        case.fresh()
        source, _, command = case.ready(direction=direction)
        if fault == 'discarded':
            case.frame(source, 1, stable=0)
        elif fault:
            case.lib.ng2_partial120_fault(case.h.engine, fault)
        case.reset_count()
        sent = case.begin(command)
        compared = case.count()
        return (sent, bytes(case.h.status()), [bytes(e) for e in case.h.events()],
                bytes(case.q.cycle())), compared

    def test_every_changed_identity_is_decided_as_without_the_memory(self):
        other = self.compared('runTest')
        self.addCleanup(other.doCleanups)
        saved = 0
        for direction in (1, 2):
            for fault in (0, *range(1, 19), 'discarded'):
                with self.subTest(direction=direction, fault=fault):
                    kept, asked = self.decision(self, fault, direction)
                    fresh, compared = self.decision(other, fault, direction)
                    self.assertEqual(fresh, kept)
                    self.assertLessEqual(asked, compared)
                    saved += compared - asked
                    if fault in (13, 14):
                        self.assertEqual(compared, asked, 'one changed byte is another picture')
        self.assertGreater(saved, 0, 'the two controllers differ in what they compare')


for _name in [n for n in dir(begin120.NativePartialBegin120Tests) if n.startswith('test_')]:
    setattr(ChangedIdentity176Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
