"""Host-test copy of the native core without the TEST142 general rules.

Each earlier motion or passage rule (TEST067-TEST141) has tests of its own
guards: the scenes in which that rule alone must not decide.  In the product
the TEST142 general rules (block-consensus motion, passage wall gap) run
after all of them and may decide some of those scenes from the whole picture.
Tests of an earlier rule's guards compile this copy so they keep testing that
rule alone, with their fixtures and assertions unchanged.  Only guards that
are not facts of the general rule's own question are moved here.  For the
passage rule the safety guards (state, gold, goods, protection, a wall, door
or item in the mouth) hold for the general rule too and are tested on the
product core.  For motion the general rule reads only the camera shift: its
own guards are the FLOOR state of both frames, an unprotected FLOOR under
the player in both frames and an unprotected FLOOR target; an earlier motion
helper's goods, gold and remote-protection guards limit that helper alone,
and the controller still requires goods UNKNOWN, the same gold and the same
protection itself before it acts on a motion (safe_step, same_gold,
stationary_wait_scene, can_replan).  TEST150 added the in-place rule to the
block consensus (for no shift only the blocks that match at some shift count
towards the half); it reads the still lighting and palette pairs of the
TEST103-TEST117 stationary helpers as BLOCKED, so those helper suites run here
too.  The product never defines the macro; the general rules
are tested by tests/test_native_motion_consensus142.py and
tests/test_native_passage_rule142.py, by every other native test, and by
tools/real_corpus.py on the received images.

TEST151 added the one-press rule to the controller: a route step outside an
entrance keeps its unsent press through a frame that differs only in far
readings (quiet_gate_scene).  Many controller fixtures make a SAME or FRESH
reissue with exactly such a far change (a far STONE, DIRT cells beside the
walk) and then test the reissue: its budgets, deadlines, ownership, the
recovery after it.  Those tests compile a copy whose NG2Controller.c defines
WITHOUT_ONE_PRESS (without_one_press_core), with their fixtures and
assertions unchanged.  A class whose tests all start from such a reissue
runs on the copy as a whole; NativeControllerTests and the classes that
reuse its setUp move single tests (WITHOUT_ONE_PRESS_TESTS).  The two
switches are independent: a suite may need either or both.  The product
never defines either macro; tests/test_native_one_press151.py tests the
one-press rule, and tests/test_native_earlier_rules_on_product142.py runs
every separated test on the product core too.

TEST154 added two partial-goods rules to the controller: the partial
relation's far cells follow the one still-view cell rule, with the shop wall
of a partial row's box (FR-154-PARTIAL-STILL-VIEW), and the unsent step into
a just-opened door is kept through a still view with the same decision
(FR-154-DOORWAY-STEP, the user 2026-12-15/17).  The earlier partial suites
(TEST098-TEST125) test their own relations' guards with far reading changes
(a far FLOOR to DIRT, a new far STONE, a rail GOLD on the shop wall) or with
a view change beside a just-opened door; the product now keeps those views
or reaches the general re-judgement first.  Those suites compile a copy whose
NG2Controller.c defines WITHOUT_TEST154_PARTIAL (without_test154_partial_core),
with their fixtures and assertions unchanged.  Their set-ups build the
controller through NativeControllerTests, which reads
tests.test_native_controller.CORE: a class sets WITHOUT_TEST154_PARTIAL = True
and builds inside controller_layer(cls).  The product never defines the
macro; tests/test_native_partial_still_view154.py and
tests/test_native_doorway_step154.py test the new rules.

TEST155 judges goods only on a still frame (FR-155-STILL-FRAME, the user
2026-12-17): after a step the goods are bound on the first frame with no
input and no image motion, not on the frame the step resolved on.  The
controller suites of TEST094-TEST154 build their goods cycles on a step's own
frame (one frame after each step) and test their own guards there.  Those
classes compile a copy whose NG2Controller.c defines WITHOUT_STILL_FRAME
(without_still_frame_core), with their fixtures and assertions unchanged: the
class decorator without_still_frame marks a class and wraps its set-up.  The
layer is chosen by the outermost set-up only, the class unittest sets up (or
the class a set-up names with layer_of): set-ups borrowed inside it build on
that choice.  So a product test that borrows a marked harness stays on the
product core, and a non-marked suite that calls a marked harness's set-up
names itself with still_frame_layer(cls).  NativeCycle094Tests is the harness
of many product suites and is not marked: its own tests that start from a
step's frame move one by one (WITHOUT_STILL_FRAME_TESTS).  The product never
defines the macro; tests/test_native_still_frame155.py tests the rule.
"""
import atexit
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import tempfile

MACRO = 'NG2_TEST_EARLIER_RULES_ONLY'
WITHOUT_ONE_PRESS = 'NG2_TEST_WITHOUT_ONE_PRESS'
WITHOUT_TEST154_PARTIAL = 'NG2_TEST_WITHOUT_TEST154_PARTIAL'
WITHOUT_STILL_FRAME = 'NG2_TEST_WITHOUT_STILL_FRAME'
# Set only by tests/test_native_earlier_rules_on_product142.py in a child
# process: the separated modules then run on the product core unchanged, so
# that every case outside the listed calibration flips is still checked
# against the general rules.
ON_PRODUCT = 'NG2_TEST_EARLIER_RULES_ON_PRODUCT'
_copies = {}


def earlier_rules_core(core):
    """Return a temporary copy of ``core`` whose NG2Navigation.c defines MACRO."""
    core = Path(core).resolve()
    if os.environ.get(ON_PRODUCT) == '1':
        return core
    if core not in _copies:
        temp = tempfile.mkdtemp(prefix='ng2-earlier-rules-')
        atexit.register(shutil.rmtree, temp, True)
        target = Path(temp) / core.name
        shutil.copytree(core, target)
        source = target / 'NG2Navigation.c'
        text = source.read_text(encoding='utf-8')
        switches = text.count('#ifdef %s\n' % MACRO)
        if switches > 1 or (not switches and MACRO in text):
            raise RuntimeError('NG2Navigation.c must have at most one %s switch' % MACRO)
        if switches:
            source.write_text('#define %s 1\n%s' % (MACRO, text), encoding='utf-8')
        # A core without the switch predates TEST142 (an older shipped core
        # given to a Red check), so it already has the earlier rules only.
        _copies[core] = target
    return _copies[core]


def _defines(text, macro):
    """Whether the leading switch lines of a source define ``macro``."""
    for line in text.splitlines():
        if not line.startswith('#define NG2_TEST_'):
            return False
        if line == '#define %s 1' % macro:
            return True
    return False


def _switched_copy(core, source_name, macro):
    """A temporary copy of ``core`` whose ``source_name`` defines ``macro``."""
    core = Path(core).resolve()
    if os.environ.get(ON_PRODUCT) == '1':
        return core
    key = (core, source_name, macro)
    if key not in _copies:
        temp = tempfile.mkdtemp(prefix='ng2-layer-')
        atexit.register(shutil.rmtree, temp, True)
        target = Path(temp) / core.name
        shutil.copytree(core, target)
        source = target / source_name
        text = source.read_text(encoding='utf-8')
        if _defines(text, macro):
            # Already a copy with this switch (a layer inside the same layer).
            shutil.rmtree(temp, True)
            _copies[key] = core
            return core
        switches = text.count('#ifdef %s\n' % macro)
        if switches > 1 or (not switches and macro in text):
            raise RuntimeError('%s must have at most one %s switch' % (source_name, macro))
        if switches:
            source.write_text('#define %s 1\n%s' % (macro, text), encoding='utf-8')
        # A core without the switch predates the rule (an older controller
        # given to a Red check), so it already has the earlier rules only.
        _copies[key] = target
    return _copies[key]


def without_one_press_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines WITHOUT_ONE_PRESS.

    ``core`` may itself be a copy from earlier_rules_core: the two switches
    compose."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_ONE_PRESS)


def without_test154_partial_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_TEST154_PARTIAL.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_TEST154_PARTIAL)


def without_still_frame_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_STILL_FRAME.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_STILL_FRAME)


_still_frame_chosen = []


@contextmanager
def still_frame_layer(cls):
    """Choose the still-frame layer for ``cls``'s set-up (TEST155).

    Only the outermost set-up chooses: inside another set-up the core stays as
    that one chose it.  A class marked WITHOUT_STILL_FRAME builds on
    without_still_frame_core(tests.test_native_controller.CORE); any other
    class builds on CORE as it is."""
    from tests import test_native_controller as native
    if _still_frame_chosen:
        yield
        return
    previous = native.CORE
    if getattr(cls, 'WITHOUT_STILL_FRAME', False):
        native.CORE = without_still_frame_core(previous)
    _still_frame_chosen.append(cls)
    try:
        yield
    finally:
        _still_frame_chosen.pop()
        native.CORE = previous


def without_still_frame(cls):
    """Class decorator: mark ``cls`` WITHOUT_STILL_FRAME and build its set-up
    inside still_frame_layer.  A set-up called with layer_of names the class
    that chooses."""
    cls.WITHOUT_STILL_FRAME = True
    inner = cls.setUpClass.__func__

    def setUpClass(klass, *args, **kwargs):
        with still_frame_layer(kwargs.get('layer_of') or klass):
            inner(klass, *args, **kwargs)
    setUpClass.__wrapped__ = inner
    cls.setUpClass = classmethod(setUpClass)
    return cls


@contextmanager
def controller_layer(cls):
    """Point tests.test_native_controller.CORE at the layer ``cls`` asks for
    (WITHOUT_TEST154_PARTIAL = True) while its set-up builds the controller,
    then restore it.  A class without the attribute builds on CORE."""
    from tests import test_native_controller as native
    previous = native.CORE
    if getattr(cls, 'WITHOUT_TEST154_PARTIAL', False):
        native.CORE = without_test154_partial_core(previous)
    try:
        yield
    finally:
        native.CORE = previous
