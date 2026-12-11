"""Host-test copy of the native core without the TEST142 block-consensus rule.

Each earlier motion rule (TEST067-TEST140) has tests of its own guards: the
scenes in which that rule alone must not decide.  In the product the
block-consensus rule runs after all of them and may decide some of those
scenes from the whole picture.  Tests of an earlier rule's guards compile
this copy so they keep testing that rule alone, with their fixtures and
assertions unchanged.  The product never defines the macro; both rules
together are tested by tests/test_native_motion_consensus142.py, by every
other native test, and by tools/real_corpus.py on the received images.
"""
import atexit
from pathlib import Path
import shutil
import tempfile

MACRO = 'NG2_TEST_WITHOUT_BLOCK_CONSENSUS'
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
        if text.count('#ifndef %s\n' % MACRO) != 1:
            raise RuntimeError('NG2Navigation.c no longer has exactly one %s switch' % MACRO)
        source.write_text('#define %s 1\n%s' % (MACRO, text), encoding='utf-8')
        _copies[core] = target
    return _copies[core]
