"""TEST142: the separated earlier-rule modules, run on the product core too.

``tests/native_layers.py`` runs some earlier-rule modules on a copy of the
core without the TEST142 general rules.  This test runs the same modules in a
child process on the product core.  Only the cases listed in
``tests/data/earlier_rules_on_product142.json`` may differ there.  Each one is
either a calibration negative of an earlier rule that the general rule now
decides from the whole picture, or a controller test whose fixture needs a
pair the earlier rules leave UNKNOWN; see
``docs/plans/test142-generalization.md`` section 5.1.

Since TEST151 the list also names the controller suites and test methods
that run without the one-press rule (``without_one_press_core``): they make a
SAME or FRESH reissue with a far change, which the product keeps instead, so
they stop at that premise on the product core; see
``docs/plans/test151-one-press.md`` section 4.

Since TEST154 it also names the earlier partial-goods suites that run without
the TEST154 partial rules (``without_test154_partial_core``): they test their
own relations' guards with a far reading change, a GOLD on the shop wall or a
change beside a just-opened door, which the product keeps as the same view,
re-judges by the general relation first, or enters; see
``docs/plans/test154-dark-view-and-doorway.md`` section 4.

Since TEST155 it also names the controller suites and test methods that run
without the still-frame rule (``without_still_frame``): they bind their goods
on a step's own frame, where the product waits for the first still frame
after the step and binds there; see
``docs/plans/test155-still-frame-and-visible-row.md`` section 5.

Since TEST162 it also names the controller test methods that run without the
unsent re-plan and mouth rules (``without_unsent_replan``): their premise is
that a still picture with a reserved unsent step ends the run, makes no
recovery or sends no further step, or that a mouth read DIRT with floor
beyond is closed.  The product withdraws that step and plans again, or
presses the mouth once; see
``docs/plans/test162-unsent-replan-mouth-wall-face.md`` section 4.

Since TEST167 it also names one calibration negative of the TEST121 rule:
"a gold reaction gives no passage candidate".  On the product, gold in sight
that lies in no cell is the outside evidence of a wall gap, so that room's
gap is a candidate; the refusals that follow in that method are asserted on
the product by tests/test_native_passage_far_gold167.py; see
``docs/plans/test167-doorway-price-row-far-gold.md`` section 3.

Since TEST177 it also names one case of closed_mouth080 that runs without the
rule for a flickering mouth (``without_first_view_flicker``): its premise is
that one picture withdraws the reserved first step.  What it states after
that premise is asserted on the product by
tests/test_native_first_view_flicker177.py; see
``docs/plans/test177-volume-bar-first-view-flicker.md`` section 4.

Every other case of these modules must still pass on the product core.  A
case that newly differs, or a listed case that now passes, fails this test so
that someone looks at it before the list is changed.  A test method stops at
its first failing assertion, so the assertions after a listed failure are not
run here; the general rules' own tests cover those negatives on the product
core (tests/test_native_motion_consensus142.py and
tests/test_native_passage_rule142.py).
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

from tests.native_layers import ON_PRODUCT

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'tests/data/earlier_rules_on_product142.json'
MARK = 'EARLIER-RULES-ON-PRODUCT-RESULT '
CHILD = r'''
import json, sys, unittest
class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.differing = {}
    def note(self, key):
        self.differing[key] = self.differing.get(key, 0) + 1
    def addFailure(self, test, err):
        super().addFailure(test, err); self.note(test.id())
    def addError(self, test, err):
        super().addError(test, err); self.note(test.id())
    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.note(subtest.id())
suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
result = Result()
suite.run(result)
print(%r + json.dumps({'ran': result.testsRun, 'skipped': len(result.skipped),
                       'differing': result.differing}, sort_keys=True))
''' % MARK


def run_on_product(modules):
    env = {k: v for k, v in os.environ.items() if not re.match(r'NECRO\d+_', k)}
    env[ON_PRODUCT] = '1'
    # The child imports the modules the way this process can: a runner that
    # put tests/ on sys.path itself (tools/regress.py) did not put it in the
    # environment, and a module that imports a sibling by its bare name would
    # not load there.
    env['PYTHONPATH'] = os.pathsep.join(entry for entry in sys.path if entry)
    proc = subprocess.run([sys.executable, '-c', CHILD, *modules], cwd=str(ROOT), env=env,
                          capture_output=True, text=True, timeout=3600)
    rows = [line for line in proc.stdout.splitlines() if line.startswith(MARK)]
    if proc.returncode or len(rows) != 1:
        raise AssertionError('child run failed: %s' % (proc.stderr[-2000:] or proc.stdout[-2000:]))
    return json.loads(rows[0][len(MARK):])


class EarlierRulesOnProduct142Tests(unittest.TestCase):
    def test_only_the_listed_cases_differ_on_the_product_core(self):
        data = json.loads(DATA.read_text(encoding='utf-8'))
        self.assertEqual('necrogold-earlier-rules-on-product-v1', data['schema'])
        got = run_on_product(data['modules'])
        self.assertEqual(0, got['skipped'])
        self.assertEqual(data['ran'], got['ran'])
        expected = data['differing']
        unexpected = sorted(set(got['differing']) - set(expected))
        now_passing = sorted(set(expected) - set(got['differing']))
        self.assertEqual([], unexpected, 'cases that newly differ on the product core')
        self.assertEqual([], now_passing, 'listed cases that now pass on the product core')
        self.assertEqual(expected, got['differing'])

    def test_an_open_weakness_is_a_listed_difference_with_its_reason(self):
        # ``open`` marks listed differences that are not intended: a weakness
        # of the product core that is still to be fixed.  Each one must be a
        # listed difference, so that it leaves both lists when it is fixed.
        data = json.loads(DATA.read_text(encoding='utf-8'))
        self.assertEqual([], sorted(set(data['open']) - set(data['differing'])))
        for case, reason in data['open'].items():
            self.assertGreater(len(reason.strip()), 20, case)

    def test_the_switch_is_honoured_only_when_set_exactly(self):
        from tests.native_layers import (earlier_rules_core, without_one_press_core,
                                         without_still_frame_core, without_test154_partial_core,
                                         without_unsent_replan_core,
                                         without_idle_band_late_retake_core,
                                         without_crack_restart_core,
                                         without_doorway_wait_core,
                                         without_doorway_first_core,
                                         without_doorway_empty_core,
                                         without_first_view_flicker_core,
                                         without_far_gold_gap_core)
        core = ROOT / 'patches/loopctrl/ngg2'
        layers = ((earlier_rules_core, 'NG2Navigation.c', '#define NG2_TEST_EARLIER_RULES_ONLY 1\n'),
                  (without_one_press_core, 'NG2Controller.c', '#define NG2_TEST_WITHOUT_ONE_PRESS 1\n'),
                  (without_test154_partial_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_TEST154_PARTIAL 1\n'),
                  (without_still_frame_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_STILL_FRAME 1\n'),
                  (without_unsent_replan_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_UNSENT_REPLAN 1\n'),
                  (without_idle_band_late_retake_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_IDLE_BAND_LATE_RETAKE 1\n'),
                  (without_crack_restart_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_CRACK_RESTART 1\n'),
                  (without_doorway_wait_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_DOORWAY_WAIT 1\n'),
                  (without_doorway_first_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_DOORWAY_FIRST 1\n'),
                  (without_doorway_empty_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_DOORWAY_EMPTY 1\n'),
                  (without_first_view_flicker_core, 'NG2Controller.c',
                   '#define NG2_TEST_WITHOUT_FIRST_VIEW_FLICKER 1\n'),
                  (without_far_gold_gap_core, 'NG2Navigation.c',
                   '#define NG2_TEST_WITHOUT_FAR_GOLD_GAP 1\n'))
        prior = os.environ.pop(ON_PRODUCT, None)
        try:
            for layer, name, define in layers:
                for value in (None, '0', 'yes', ''):
                    if value is not None:
                        os.environ[ON_PRODUCT] = value
                    copy = layer(core)
                    self.assertNotEqual(core.resolve(), copy, value)
                    self.assertTrue((copy / name).read_text(encoding='utf-8').startswith(define), value)
                    os.environ.pop(ON_PRODUCT, None)
                os.environ[ON_PRODUCT] = '1'
                self.assertEqual(core.resolve(), layer(core))
                os.environ.pop(ON_PRODUCT, None)
        finally:
            os.environ.pop(ON_PRODUCT, None)
            if prior is not None:
                os.environ[ON_PRODUCT] = prior


if __name__ == '__main__':
    unittest.main()
