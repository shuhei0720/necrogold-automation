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

TEST162 added two general rules to the controller (FR-161-UNSENT-REPLAN and
FR-161-MOUTH-FLOOR-BEYOND, the user 2026-12-22): a step that was certainly
never sent is withdrawn and planned again from the newest view instead of
ending the run, while the picture is still and the screen is the floor; and
a passage mouth read DIRT whose passage floor beyond is visible is pressed
once instead of being judged closed.  Many earlier suites test their own
rule's guards by the stop that followed a refused unsent step (SCREEN, LATE
or CAPTURE with nothing sent), or by the restart that followed a closed
mouth with floor outside.  Those tests compile a copy whose NG2Controller.c
defines WITHOUT_UNSENT_REPLAN (without_unsent_replan_core), with their
fixtures and assertions unchanged: the guard of the earlier rule is still
tested alone, and the product's answer to the same refusal is the withdrawal
that tests/test_native_unsent_replan162.py and
tests/test_native_mouth_floor_beyond162.py test.  A class is marked with the
decorator without_unsent_replan; a class whose other tests must stay on the
product names the tests to move, without_unsent_replan('test_a', 'test_b'):
those run on a twin of the class that is set up on the copy, under the same
test IDs.

TEST163 added two general rules to the controller (FR-163-IDLE-BAND and
FR-163-LATE-RETAKE, the user 2026-12-23): on the passage walk a band frame of
a picture that has not moved is discarded while nothing is reserved, whatever
its cells read; and a goods judgement that only ran out of time is taken
again on the next frame of the same still view under a shop route's
judgement stage, the framing data stage or the judgement after the framing
step.  Earlier suites that test their
own rule's guard by the stop these rules replace (SCREEN on a band frame
with a reading change and nothing reserved; LATE on a late judgement under a
route) compile a copy whose NG2Controller.c defines
WITHOUT_IDLE_BAND_LATE_RETAKE, with fixtures and assertions unchanged:
without_idle_band_late_retake marks a class or names its tests, as above.
tests/test_native_idle_band163.py and tests/test_native_late_retake163.py
test the new rules on the product.

TEST164 restarts a cracked level instead of stopping the run
(FR-163-CRACK-STOP, second version, the user 2026-12-23).  The tests of the
first version's stop (the PAUSE hold and the reason ``crack``) compile a copy
whose NG2Controller.c defines WITHOUT_CRACK_RESTART, with fixtures and
assertions unchanged (without_crack_restart, as above).  What a report needs
to be taken is the same in both versions and is tested on the product;
tests/test_native_crack_restart164.py tests the restart.

TEST164 also lets the step into a just-opened door go on where the judgement
wait used to end the run (FR-154-DOORWAY-STEP, second place).  Seven tests of
earlier partial-goods rules show their own rule's guard by that stop, on a
still view below a just-opened door with changed goods evidence.  They
compile a copy whose NG2Controller.c defines WITHOUT_DOORWAY_WAIT, with
fixtures and assertions unchanged (without_doorway_wait, as above);
tests/test_native_doorway_wait164.py tests the rule on the product.

TEST165 judges a sent step also from the last floor picture before the press
and lets a wall reading of the entered cell give way to the picture's own
displacement (FR-165-SECOND-VIEW and FR-165-ENTERED-READING).  A test that
shows an earlier rule by a step these rules now resolve compiles a copy whose
NG2Controller.c and NG2Navigation.c define WITHOUT_STEP_PROOF, with fixtures
and assertions unchanged (without_step_proof, as above);
tests/test_native_step_proof165.py tests the rules on the product.

TEST166 puts the step into a just-opened door before the wait for the judged
view (FR-154-DOORWAY-STEP, recurrence 2).  The one test that shows that the
wait came first compiles a copy whose NG2Controller.c defines
WITHOUT_DOORWAY_FIRST, with fixtures and assertions unchanged
(without_doorway_first, as above); tests/test_native_doorway_first166.py
tests the rule on the product.

TEST167 releases the step into a just-opened door after an empty goods
judgement in every direction (FR-167-DOORWAY-EMPTY, the user 2026-12-24).
The tests of the earlier rule for a door above (TEST097's framing step),
whose premise is that such a judgement without that rule's own picture ends
the run undecided, compile a copy whose NG2Controller.c defines
WITHOUT_DOORWAY_EMPTY, with fixtures and assertions unchanged
(without_doorway_empty, as above); tests/test_native_doorway_empty167.py
tests the rule on the product.

TEST167 also lets gold in sight that lies in no cell stand as the outside
evidence of a wall gap (FR-167-FAR-GOLD-GAP, the user 2026-12-24).  The one
test of TEST142's guard that the gap rule needs a clear gold state compiles a
copy whose NG2Navigation.c defines WITHOUT_FAR_GOLD_GAP, with fixtures and
assertions unchanged (without_far_gold_gap, as above);
tests/test_native_passage_far_gold167.py tests the rule on the product.

TEST172 takes the ordinary next step after an empty goods judgement wherever
goods are partly in view (FR-172-EMPTY-WALK), lets a retake of goods in full
view (after a late judgement or after one that read "unknown" in time) run
for the worker's time whatever the age of its picture
(FR-172-RETAKE-WORKER-TIME), and ends a first-view wait once one reason has
held every judged picture for the state-transition limit, also when a
candidate had started the walk clock (FR-172-FIRST-VIEW-LIMIT).  A test
whose premise is the earlier stop, bound or wait compiles a copy whose
NG2Controller.c defines
WITHOUT_EMPTY_WALK, WITHOUT_RETAKE_WORKER_TIME or WITHOUT_FIRST_VIEW_LIMIT,
with fixtures and assertions unchanged (without_empty_walk,
without_retake_worker_time, without_first_view_limit, as above);
tests/test_native_empty_walk172.py, tests/test_native_retake_worker_time172.py
and tests/test_native_first_view_limit172.py test the rules on the product.

TEST176: the product controller keeps the last answers of ng2_motion in one
place, by the bytes of the two pictures and the direction
(FR-175-BEGIN-MOTION).  A test that counts the comparisons made without an
earlier route's own proof compiles a copy whose NG2Controller.c defines
WITHOUT_MOTION_MEMORY, with fixtures and assertions unchanged
(without_motion_memory, as above); tests/test_native_motion_once176.py tests
the memory on the product.

TEST177: once two agreeing pictures have shown the passages of a level's
first view, a picture without motion in which a passage's mouth is unreadable
or reads as a wall once does not withdraw it (FR-176-FIRST-VIEW-FLICKER).  A
test whose premise is that one such picture withdraws the reserved first step
compiles a copy whose NG2Controller.c defines WITHOUT_FIRST_VIEW_FLICKER, with
fixtures and assertions unchanged (without_first_view_flicker, as above);
tests/test_native_first_view_flicker177.py tests the rule on the product.
"""
import atexit
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import sys
import tempfile

MACRO = 'NG2_TEST_EARLIER_RULES_ONLY'
WITHOUT_ONE_PRESS = 'NG2_TEST_WITHOUT_ONE_PRESS'
WITHOUT_TEST154_PARTIAL = 'NG2_TEST_WITHOUT_TEST154_PARTIAL'
WITHOUT_STILL_FRAME = 'NG2_TEST_WITHOUT_STILL_FRAME'
WITHOUT_UNSENT_REPLAN = 'NG2_TEST_WITHOUT_UNSENT_REPLAN'
WITHOUT_IDLE_BAND_LATE_RETAKE = 'NG2_TEST_WITHOUT_IDLE_BAND_LATE_RETAKE'
WITHOUT_CRACK_RESTART = 'NG2_TEST_WITHOUT_CRACK_RESTART'
WITHOUT_DOORWAY_WAIT = 'NG2_TEST_WITHOUT_DOORWAY_WAIT'
WITHOUT_STEP_PROOF = 'NG2_TEST_WITHOUT_STEP_PROOF'
WITHOUT_DOORWAY_FIRST = 'NG2_TEST_WITHOUT_DOORWAY_FIRST'
WITHOUT_DOORWAY_EMPTY = 'NG2_TEST_WITHOUT_DOORWAY_EMPTY'
WITHOUT_FAR_GOLD_GAP = 'NG2_TEST_WITHOUT_FAR_GOLD_GAP'
WITHOUT_EMPTY_WALK = 'NG2_TEST_WITHOUT_EMPTY_WALK'
WITHOUT_RETAKE_WORKER_TIME = 'NG2_TEST_WITHOUT_RETAKE_WORKER_TIME'
WITHOUT_FIRST_VIEW_LIMIT = 'NG2_TEST_WITHOUT_FIRST_VIEW_LIMIT'
WITHOUT_MOTION_MEMORY = 'NG2_TEST_WITHOUT_MOTION_MEMORY'
WITHOUT_FIRST_VIEW_FLICKER = 'NG2_TEST_WITHOUT_FIRST_VIEW_FLICKER'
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


def without_unsent_replan_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_UNSENT_REPLAN.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_UNSENT_REPLAN)


def without_idle_band_late_retake_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_IDLE_BAND_LATE_RETAKE.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_IDLE_BAND_LATE_RETAKE)


def without_crack_restart_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_CRACK_RESTART.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_CRACK_RESTART)


def without_doorway_wait_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_DOORWAY_WAIT.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_DOORWAY_WAIT)


def without_doorway_first_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_DOORWAY_FIRST.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_DOORWAY_FIRST)


def without_doorway_empty_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_DOORWAY_EMPTY.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_DOORWAY_EMPTY)


def without_empty_walk_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_EMPTY_WALK.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_EMPTY_WALK)


def without_retake_worker_time_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_RETAKE_WORKER_TIME.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_RETAKE_WORKER_TIME)


def without_first_view_limit_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_FIRST_VIEW_LIMIT.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_FIRST_VIEW_LIMIT)


def without_motion_memory_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_MOTION_MEMORY.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_MOTION_MEMORY)


def without_first_view_flicker_core(core):
    """Return a copy of ``core`` whose NG2Controller.c defines
    WITHOUT_FIRST_VIEW_FLICKER.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Controller.c', WITHOUT_FIRST_VIEW_FLICKER)


def without_far_gold_gap_core(core):
    """Return a copy of ``core`` whose NG2Navigation.c defines
    WITHOUT_FAR_GOLD_GAP.  It composes with the other switches."""
    return _switched_copy(core, 'NG2Navigation.c', WITHOUT_FAR_GOLD_GAP)


def without_step_proof_core(core):
    """Return a copy of ``core`` whose NG2Controller.c and NG2Navigation.c
    define WITHOUT_STEP_PROOF.  It composes with the other switches."""
    return _switched_copy(_switched_copy(core, 'NG2Controller.c', WITHOUT_STEP_PROOF),
                          'NG2Navigation.c', WITHOUT_STEP_PROOF)


_MISSING = object()


def _class_state(modules):
    """Every attribute of every class of ``modules``, by class and name.

    A set-up often stores its library on a helper class of another module
    (test_native_cycle094.NativeCycle094Tests), which later tests read."""
    state = {}
    for module_name, module in modules.items():
        for value in list(vars(module).values()):
            if isinstance(value, type) and value.__module__ == module_name:
                for attribute, content in list(vars(value).items()):
                    if not attribute.startswith('__'):
                        state[value, attribute] = content
    return state


def _put(state):
    for (cls, attribute), content in state.items():
        if content is not _MISSING:
            setattr(cls, attribute, content)
        elif attribute in vars(cls):
            delattr(cls, attribute)


def _test_modules():
    return {name: module for name, module in sys.modules.items() if name.startswith('tests.')}


def _put_modules(modules):
    """Make the loaded test modules exactly ``modules``, also as attributes of the package."""
    package = vars(sys.modules['tests'])
    for name, module in _test_modules().items():
        if modules.get(name) is not module:
            del sys.modules[name]
            if package.get(name[len('tests.'):]) is module:
                del package[name[len('tests.'):]]
    for name, module in modules.items():
        if sys.modules.get(name) is not module:
            sys.modules[name] = module
            if '.' not in name[len('tests.'):]:
                package[name[len('tests.'):]] = module


@contextmanager
def _apart(kept):
    """Run a block on the state in ``kept`` (what earlier such blocks changed),
    keep what it changes there, and put the state before it back (TEST164):
    the copy of one named test must not serve the tests after it.

    The state is the class attributes of the loaded test modules.  A module
    first loaded in the block (a test may import one) belongs to the block as
    a whole: outside it is loaded again when a test needs it."""
    modules = _test_modules()
    before = _class_state(modules)
    _put_modules({**modules, **kept.get('modules', {})})
    _put(kept.get('state', {}))
    try:
        yield
    finally:
        now = _class_state(modules)
        known = {cls for cls, _ in before}
        changed = [key for key in set(before) | set(now) if key[0] in known
                   and before.get(key, _MISSING) is not now.get(key, _MISSING)]
        kept['modules'] = {name: module for name, module in _test_modules().items()
                           if modules.get(name) is not module}
        kept['state'] = {key: now.get(key, _MISSING) for key in changed}
        _put_modules(modules)
        _put({key: before.get(key, _MISSING) for key in changed})


def _rule_layer(core_of, tag, name, rule):
    """The layer and the class decorator of one controller switch.

    ``core_of`` returns the copy without the rule, ``tag`` names the class
    attributes (TAG, TAG_TESTS, TAG_TWIN) and ``name`` the decorator."""
    @contextmanager
    def layer():
        """Point CORE of every loaded test module at its copy without the
        rule, and restore it.  Whatever a set-up or a test compiles inside the
        block (also lazily, also through another module's set-up) is that
        layer; the copies compose with the other switches."""
        changed = []
        if os.environ.get(ON_PRODUCT) != '1':
            for module_name, module in list(sys.modules.items()):
                if module_name.startswith('tests.'):
                    core = vars(module).get('CORE')
                    if isinstance(core, Path) and (core / 'NG2Controller.c').is_file():
                        module.CORE = core_of(core)
                        changed.append((module, core))
        try:
            yield
        finally:
            for module, core in changed:
                module.CORE = core

    def decorator(*names):
        def whole(cls):
            setattr(cls, tag, True)
            inner = cls.setUpClass.__func__
            run = cls.run

            def setUpClass(klass, *args, **kwargs):
                with layer():
                    inner(klass, *args, **kwargs)

            def layered_run(self, result=None):
                with layer():
                    return run(self, result)
            setUpClass.__wrapped__ = inner
            cls.setUpClass = classmethod(setUpClass)
            cls.run = layered_run
            return cls

        def some(cls):
            setattr(cls, tag+'_TESTS', frozenset(names) | frozenset(getattr(cls, tag+'_TESTS', ())))
            missing = sorted(test for test in names if not callable(getattr(cls, test, None)))
            if missing:
                raise RuntimeError('%s has no test %s' % (cls.__name__, ', '.join(missing)))
            twins, state = {}, {}
            run = cls.run
            teardown = cls.tearDownClass.__func__

            def twin_of(klass):
                if klass not in twins:
                    twin = type(klass.__name__, (klass,), {'__module__': klass.__module__,
                                                           '__qualname__': klass.__qualname__,
                                                           tag+'_TWIN': True})
                    twin.setUpClass()
                    twins[klass] = twin
                return twins[klass]

            def kept_of(klass):
                return state.setdefault(klass, {})

            def layered_run(self, result=None):
                # A class and its base may both name tests: the outermost run
                # makes the twin, the inherited ones run it as it is.
                klass = type(self)
                if (self._testMethodName not in getattr(klass, tag+'_TESTS')
                        or os.environ.get(ON_PRODUCT) == '1'
                        or getattr(klass, tag+'_TWIN', False)):
                    return run(self, result)
                with _apart(kept_of(klass)), layer():
                    self.__class__ = twin_of(klass)
                    try:
                        return run(self, result)
                    finally:
                        self.__class__ = klass

            def tearDownClass(klass):
                twin, kept = twins.pop(klass, None), state.pop(klass, {})
                if twin is not None:
                    with _apart(kept):
                        teardown(twin)
                teardown(klass)
            cls.run = layered_run
            cls.tearDownClass = classmethod(tearDownClass)
            return cls
        if len(names) == 1 and isinstance(names[0], type):
            return whole(names[0])
        if not names or not all(isinstance(test, str) for test in names):
            raise TypeError('%s takes a class or test names' % name)
        return some
    layer.__name__ = name.replace('without_', '')+'_layer'
    decorator.__name__ = name
    decorator.__doc__ = """Class decorator (%s).  Bare, the whole class is set up and run on
    the copy without the rules.  With test names, only those tests are: each
    runs on a twin of its class (same module and name, so the same test ID)
    that is set up on the copy when the first of them runs.  The class state
    of the twin is kept apart from that of the other tests (_apart).""" % rule
    return layer, decorator


unsent_replan_layer, without_unsent_replan = _rule_layer(
    without_unsent_replan_core, 'WITHOUT_UNSENT_REPLAN', 'without_unsent_replan', 'TEST162')
idle_band_late_retake_layer, without_idle_band_late_retake = _rule_layer(
    without_idle_band_late_retake_core, 'WITHOUT_IDLE_BAND_LATE_RETAKE',
    'without_idle_band_late_retake', 'TEST163')
crack_restart_layer, without_crack_restart = _rule_layer(
    without_crack_restart_core, 'WITHOUT_CRACK_RESTART', 'without_crack_restart', 'TEST164')
doorway_wait_layer, without_doorway_wait = _rule_layer(
    without_doorway_wait_core, 'WITHOUT_DOORWAY_WAIT', 'without_doorway_wait', 'TEST164')
step_proof_layer, without_step_proof = _rule_layer(
    without_step_proof_core, 'WITHOUT_STEP_PROOF', 'without_step_proof', 'TEST165')
doorway_first_layer, without_doorway_first = _rule_layer(
    without_doorway_first_core, 'WITHOUT_DOORWAY_FIRST', 'without_doorway_first', 'TEST166')
doorway_empty_layer, without_doorway_empty = _rule_layer(
    without_doorway_empty_core, 'WITHOUT_DOORWAY_EMPTY', 'without_doorway_empty', 'TEST167')
far_gold_gap_layer, without_far_gold_gap = _rule_layer(
    without_far_gold_gap_core, 'WITHOUT_FAR_GOLD_GAP', 'without_far_gold_gap', 'TEST167')
empty_walk_layer, without_empty_walk = _rule_layer(
    without_empty_walk_core, 'WITHOUT_EMPTY_WALK', 'without_empty_walk', 'TEST172')
retake_worker_time_layer, without_retake_worker_time = _rule_layer(
    without_retake_worker_time_core, 'WITHOUT_RETAKE_WORKER_TIME', 'without_retake_worker_time', 'TEST172')
first_view_limit_layer, without_first_view_limit = _rule_layer(
    without_first_view_limit_core, 'WITHOUT_FIRST_VIEW_LIMIT', 'without_first_view_limit', 'TEST172')
motion_memory_layer, without_motion_memory = _rule_layer(
    without_motion_memory_core, 'WITHOUT_MOTION_MEMORY', 'without_motion_memory', 'TEST176')
first_view_flicker_layer, without_first_view_flicker = _rule_layer(
    without_first_view_flicker_core, 'WITHOUT_FIRST_VIEW_FLICKER', 'without_first_view_flicker', 'TEST177')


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
