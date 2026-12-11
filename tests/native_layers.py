"""Host-test copy of the native core without the TEST142 general rules.

Each earlier motion or passage rule (TEST067-TEST141) has tests of its own
guards: the scenes in which that rule alone must not decide.  In the product
the TEST142 general rules (block-consensus motion, passage wall gap) run
after all of them and may decide some of those scenes from the whole picture.
Tests of an earlier rule's guards compile this copy so they keep testing that
rule alone, with their fixtures and assertions unchanged.  Only calibration
guards are moved here; safety guards (state, gold, goods, protection, a
wall, door or item in the mouth) hold for the general rules too and are tested
on the product core.  The product never defines the macro; the general rules
are tested by tests/test_native_motion_consensus142.py and
tests/test_native_passage_rule142.py, by every other native test, and by
tools/real_corpus.py on the received images.
"""
import atexit
from pathlib import Path
import shutil
import tempfile

MACRO = 'NG2_TEST_EARLIER_RULES_ONLY'
_copies = {}


def earlier_rules_core(core):
    """Return a temporary copy of ``core`` whose NG2Navigation.c defines MACRO."""
    core = Path(core).resolve()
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
