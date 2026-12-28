"""The rule suites notice when a rule of the core is broken.

Each fault below changes one line of a copy of the core; the named test of the
rule suites must then fail.  A fault whose line is no longer in the source, or
that nothing notices, fails here.
"""
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest import mock

from tests import native_core as core

CONTROLLER, WALK, RING = 'NG2Controller.c', 'NG2Navigation.c', 'NG2Ring.c'
FAULTS = {
    'the owner, the lock and the foreground are not asked before a tap': (
        CONTROLLER, 'reason=guards(front,locked,owner);\n    if(!reason&&p->no_screen)', 'reason=0*(front+locked+owner);\n    if(!reason&&p->no_screen)',
        'test_rule_input.InputTests.test_nothing_is_tapped_once_the_app_says_stop'),
    'a tap goes out after its time': (
        CONTROLLER, 'if(!reason&&(now<p->command.not_before_ns||now>p->command.deadline_ns))reason=NG2_REASON_LATE;', '',
        'test_rule_input.InputTests.test_a_planned_tap_goes_out_once_and_only_in_its_time'),
    'an answer that is not known is taken as done': (
        CONTROLLER, 'if(outcome==-1){e->outcome=4;', 'if(0){e->outcome=4;',
        'test_rule_input.InputTests.test_an_answer_that_is_not_known_freezes_the_run'),
    'a press counts as a step without the ground moving': (
        CONTROLLER, 'if(motion.kind==NG2_MOVED){', 'if(motion.kind==NG2_MOVED||motion.kind==NG2_BLOCKED){\n'
                    'motion.kind=NG2_MOVED;motion.dx=dx[direction];motion.dy=dy[direction];',
        'test_rule_input'),
    'the ring does not hold the run': (
        CONTROLLER, 'if(result->outcome==NG2_RING_TARGET||result->outcome==NG2_RING_CANDIDATE){\n        restart_yield_invalidate(p);',
        'if(0){\n        restart_yield_invalidate(p);', 'test_rule_goods'),
    'the absence is believed without its proof': (
        CONTROLLER, 'const int32_t *m=w->merchant_box;\n', 'const int32_t *m=w->merchant_box;if(result->outcome==NG2_RING_NEGATIVE)return 1;\n',
        'test_rule_goods'),
    'one unreadable picture ends the run': (
        CONTROLLER, 'if(says_nothing(p,scene)){', 'if(says_nothing(p,scene)&&0){', 'test_rule_walk'),
    'a single misread cell takes the step back': (
        CONTROLLER, 'return view_motion(p,a,b,d,still)&&!still->dx&&!still->dy',
        'return !memcmp(a->tiles,b->tiles,sizeof(a->tiles))&&view_motion(p,a,b,d,still)&&!still->dx&&!still->dy', 'test_rule_walk'),
    'the pause is planned under a sheet': (
        CONTROLLER, 'p->scene.state!=NG2_FLOOR||p->no_screen', 'p->scene.state!=NG2_FLOOR',
        'test_rule_pause.PauseTests.test_a_sheet_that_comes_right_after_any_picture_only_delays_the_pause'),
    'a tap goes out while something lies over the game': (
        CONTROLLER, 'if(!reason&&p->no_screen)reason=NG2_REASON_SCREEN;', '',
        'test_rule_input.InputTests.test_nothing_is_tapped_while_the_newest_picture_shows_no_known_screen'),
    'the pause does not wait for the volume bar': (
        CONTROLLER, 'return now<latest&&p->have_scene&&p->scene.state==NG2_FLOOR&&pause_button_hidden(&p->scene);', 'return now<latest&&p->have_scene&&p->scene.state==NG2_FLOOR&&pause_button_hidden(&p->scene)&&0;',
        'test_rule_pause.PauseTests.test_the_pause_waits_for_the_volume_bar'),
    'a crack in a stone-mixed wall ends the level': (
        CONTROLLER, '||(kind!=NG2_CRACK_DIRT&&kind!=NG2_CRACK_BRICK)', '||(kind<NG2_CRACK_DIRT||kind>NG2_CRACK_COBBLE)', 'test_rule_crack'),
    'the way leads beside goods and prices': (
        WALK, 'if (next<0 || protected_at(s,x,y) ||', 'if (next<0 ||', 'test_rule_route'),
    'partly seen goods are approached only after a known door step': (
        WALK, 'if(framing_vantage(s,x,y,visits,passed,out))return 1;', 'if(entrance&&entrance->valid&&framing_vantage(s,x,y,visits,passed,out))return 1;',
        'test_rule_route'),
    'a passage is walked with goods in sight': (
        WALK, 'if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;\n    path_search', ';\n    path_search', 'test_rule_route'),
}


class FaultTests(unittest.TestCase):
    def broken(self, folder, name, file, old, new):
        copy = Path(folder) / 'patches/loopctrl/ngg2'
        shutil.copytree(core.CORE, copy)
        text = (copy / file).read_text()
        self.assertEqual(1, text.count(old), 'the line of %r is not in the source once' % name)
        (copy / file).write_text(text.replace(old, new))
        return core.library(copy)

    def test_each_fault_is_noticed(self):
        for name, (file, old, new, watcher) in FAULTS.items():
            with self.subTest(name), tempfile.TemporaryDirectory(prefix='fault-') as folder:
                library = self.broken(folder, name, file, old, new)
                with mock.patch.object(core, 'library', lambda *_: library):
                    found = unittest.TestResult()
                    found.failfast = True
                    unittest.defaultTestLoader.loadTestsFromName('tests.' + watcher).run(found)
                self.assertGreater(found.testsRun, 0)
                self.assertEqual([], [text for _, text in found.errors if not re.search('OSError', text)][:1])
                self.assertTrue(found.failures, 'nothing noticed it')


if __name__ == '__main__':
    unittest.main()
