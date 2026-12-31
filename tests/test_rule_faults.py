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
    'a picture begun before the answer completes a menu tap': (
        CONTROLLER, '}else if(start>=p->ack_ns){', '}else if(start){',
        'test_rule_input.InputTests.test_a_menu_tap_is_done_only_on_a_picture_begun_after_its_answer'),
    'pictures of before the last answer are taken': (
        CONTROLLER, 'return !stable||prefix!=p->s.last_completed_id||', 'return !stable||(prefix&&!p)||',
        'test_rule_input.InputTests.test_a_picture_of_before_the_answer_proves_no_step'),
    'old pictures are taken': (
        CONTROLLER, '(start<p->last_now&&p->last_now-start>FRESH)', '0',
        'test_rule_input.InputTests.test_a_picture_that_is_old_or_was_taken_before_the_last_one_is_dropped'),
    'a picture of the same time is taken again': (
        CONTROLLER, '||(p->seen_id&&(start<=p->seen_start||end<=p->seen_end))', '',
        'test_rule_input.InputTests.test_a_picture_that_is_old_or_was_taken_before_the_last_one_is_dropped'),
    'a tap on its way counts as never sent when the run is cancelled': (
        CONTROLLER, 'if(p->s.input_state==2){e=event(p);e->outcome=4;', 'if(0){e=event(p);e->outcome=4;',
        'test_rule_input.InputTests.test_nothing_is_tapped_once_the_app_says_stop'),
    'a refusal by the owner, the lock or the foreground does not end the run at once': (
        CONTROLLER, 'if(guards(front,locked,owner))terminal(p,now,reason);\n        else finish', 'if(0)terminal(p,now,reason);\n        else finish',
        'test_rule_input.InputTests.test_a_planned_tap_goes_out_once_and_only_in_its_time'),
    'a player moved by hand is not noticed': (
        CONTROLLER, '&&(seen.kind==NG2_MOVED||seen.dx||seen.dy);', '&&0;',
        'test_rule_input.InputTests.test_a_player_moved_by_hand_is_never_somewhere_else_for_the_run'),
    'the first step is tried with one lead only': (
        CONTROLLER, 'if(p->lead_index>=6){', 'if(p->lead_index>=0){',
        'test_rule_input.InputTests.test_the_first_steps_are_tried_with_another_lead_whatever_a_misread_picture_shows'),
    'the series goes on after its end': (
        CONTROLLER, 'return minimum(p->s.started_ns+180*SECOND,p->campaign.root_deadline_ns);', 'return p->s.started_ns+180*SECOND;', 'test_rule_limits'),
    'a run goes on after its fourth shop': (CONTROLLER, 'p->cycle.completed_shops>=4||', '', 'test_rule_limits'),
    'a level without a way is restarted without end': (CONTROLLER, '#define RUN_RESTARTS 48', '#define RUN_RESTARTS 60', 'test_rule_limits'),
    'a walk goes on after its end': (CONTROLLER, 'p->s.walk_started_ns+45*SECOND', 'p->s.walk_started_ns+95*SECOND', 'test_rule_limits'),
    'a dark screen after the pause ends nothing': (
        CONTROLLER, 'if(p->scene.state==NG2_UNKNOWN){if(now-p->transition_ns>=TRANSITION)terminal(p,now,NG2_REASON_SCREEN);return 0;}',
        'if(p->scene.state==NG2_UNKNOWN)return 0;', 'test_rule_limits'),
    'the pictures that said nothing before a stop are not named': (
        CONTROLLER, 'if(p->unreadable&&!out->anchor_capture_id)out->anchor_capture_id=p->unreadable_first_id;', '', 'test_rule_limits'),
    'a whole view that waited for a long judgement ends the run': (
        CONTROLLER, 'cycle_bind(p,&p->cycle_queued_scene,id,start,prefix);\n        return 1;',
        'cycle_bind(p,&p->cycle_queued_scene,id,start,prefix);\n'
        '        if(now>p->cycle.deadline_ns)cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);\n        return 1;',
        'test_rule_limits.LimitTests.test_a_whole_view_that_waited_for_a_long_judgement_is_judged'),
    'a judgement goes on after the time of its level': (
        CONTROLLER, 'p->cycle.worker_started_ns=now;p->cycle.deadline_ns=p->cycle.continuation_deadline_ns;',
        'p->cycle.worker_started_ns=now;p->cycle.deadline_ns=p->cycle.continuation_deadline_ns+60*SECOND;', 'test_rule_limits'),
    'the work on a fresh picture is thrown away after a tenth of a second': (
        CONTROLLER, 'p->cycle.worker_started_ns=now;p->cycle.deadline_ns=p->cycle.continuation_deadline_ns;',
        'p->cycle.worker_started_ns=now;p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,now+SECOND/10);', 'test_rule_limits'),
    'a restart that shows the same level counts': (
        CONTROLLER, '&&scene->goods==NG2_GOODS_UNKNOWN\n                &&ng2_fingerprint_changed(p->restart_fingerprint,scene->fingerprint)){',
        '&&scene->goods==NG2_GOODS_UNKNOWN){', 'test_rule_limits'),
    'the restart does not look for its entry': (
        CONTROLLER, 'return p->scene.state==NG2_PAUSE&&p->scene.restart_label&&fresh(p,now)', 'return p->scene.state==NG2_PAUSE&&fresh(p,now)',
        'test_rule_limits'),
    'a planned restart is pressed without another look': (
        CONTROLLER, 'if(!reason&&p->command.kind==NG2_ACTION_RESTART&&!restart_ui_ready(p,now))reason=NG2_REASON_SCREEN;', '', 'test_rule_limits'),
    'a finished run is handed over on an old picture': (
        CONTROLLER, '||!ng2_controller_restart_yield_ready(p,now)||p->s.input_state', '||p->s.input_state', 'test_rule_limits'),
    'something like the ring on the floor of the start is restarted away': (
        CONTROLLER, '    if(hint){\n        initial->stage=NG2_INITIAL_HELD;restart_yield_invalidate(p);',
        '    if(hint&&0){\n        initial->stage=NG2_INITIAL_HELD;restart_yield_invalidate(p);', 'test_rule_goods'),
    'an absence is on disk without the pause screen': (
        CONTROLLER, '||p->s.input_state||p->scene.state!=NG2_PAUSE||!fresh(p,now)\n        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;\n'
                    '    p->last_now=now;p->cycle.durable_ns=now;',
        '||p->s.input_state||!fresh(p,now)\n        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;\n'
        '    p->last_now=now;p->cycle.durable_ns=now;', 'test_rule_goods'),
    'a cracked wall takes a restart that is not there': (
        CONTROLLER, 'if(p->s.restarts>=RUN_RESTARTS)return 0;\n    taken=', 'taken=', 'test_rule_crack'),
    'a door that was not passed counts as passed': (
        WALK, 'rx*ddx[d]+ry*ddy[d]>0) { out->reason=4;return 0; }', '0) { out->reason=4;return 0; }', 'test_rule_route'),
    'a ground that is only a little alike is the same ground': (
        WALK, '25*cov*cov>=9*va*vb', '25*cov*cov>=1*va*vb', 'test_rule_motion'),
    'the goods are looked at again without end': (
        CONTROLLER, '||p->cycle_looks>=2||now>', '||now>', 'test_rule_pause'),
    'a death is followed by a restart that is not there': (
        CONTROLLER, 'else if(p->s.restarts>=RUN_RESTARTS||p->s.inputs>=16||episodes>12||now>=parent)', 'else if(0)', 'test_native_irregular110'),
    'a closed mouth is pressed whatever it is made of': (
        CONTROLLER, 'if(view->tiles[k]!=NG2_TILE_DIRT||scene->tiles[beyond]', 'if(view->tiles[k]==NG2_TILE_FLOOR||scene->tiles[beyond]', 'test_rule_first_view'),
    'a closed mouth is pressed without a floor behind it': (
        CONTROLLER, '||scene->tiles[beyond]!=NG2_TILE_FLOOR)return view;', '||!scene->tiles[beyond])return view;', 'test_rule_first_view'),
    'a floor that reads as dirt now and then is not remembered': (
        CONTROLLER, 'p->ground_confirmed[w]=1;', 'p->ground_confirmed[w]=0;', 'test_rule_walk'),
    'two movements in one picture are one step': (
        WALK, 'votes[best]<2*other || ', '', 'test_rule_motion'),
    'a step into a protected cell is a step': (
        WALK, 'return !protected_at(before,dx,dy) && kind!=NG2_TILE_GOLD', 'return kind!=NG2_TILE_GOLD', 'test_rule_motion'),
    'a covered ring is absent': (
        RING, 'if(visible_filled_bound152(rgba,cover,x0,y0,width,sp,x,y)>=.80)', 'if(visible_filled_bound152(rgba,cover,x0,y0,width,sp,x,y)>=80)',
        'test_rule_price.PriceTests.test_a_ring_behind_something_white_is_never_absent'),
    'goods that are not lit are seen': (
        RING, 'out->observed_items+=count>=12;', 'out->observed_items+=1;',
        'test_rule_price.PriceTests.test_a_text_over_the_black_shape_of_the_ring_is_not_goods'),
    'the grey at the edge of a text is the goods': (
        RING, 'for(int v=y-1;v<=y+1;v++)for(int u=x-1;u<=x+1;u++)', 'for(int v=y;v<=y;v++)for(int u=x;u<=x;u++)',
        'test_rule_price.PriceTests.test_a_text_over_the_black_shape_of_the_ring_is_not_goods'),
    'white over an item of a short price keeps the shop open': (
        RING, 'if(visible_short_price180(rgba,cx,rows[i].sy))continue;', 'if(0&&visible_short_price180(rgba,cx,rows[i].sy))continue;',
        'test_rule_price.PriceTests.test_white_over_an_item_of_a_two_digit_price_hides_no_ring'),
    'a ring under cover has to show pixel for pixel': (
        RING, 'possible+=abs(q[0]+q[1]+q[2]-(p->r+p->g+p->b))<=84&&abs(q[1]-p->g)<=84;',
        'possible+=abs(q[0]+q[1]+q[2]-(p->r+p->g+p->b))<=8&&abs(q[1]-p->g)<=8;',
        'test_rule_price.PriceTests.test_a_ring_behind_something_white_is_never_absent'),
    'a price that begins left of two digits is a price of two digits': (
        RING, '||box[0]<cx-5||box[0]+box[2]-1>cx+6)return 0;', '||box[0]+box[2]-1>cx+6)return 0;',
        'test_rule_price.PriceTests.test_a_part_of_a_longer_price_is_not_a_price_of_two_digits'),
    'a price that ends right of two digits is a price of two digits': (
        RING, '||box[0]<cx-5||box[0]+box[2]-1>cx+6)return 0;', '||box[0]<cx-5)return 0;',
        'test_rule_price.PriceTests.test_a_part_of_a_longer_price_is_not_a_price_of_two_digits'),
    'one digit in the middle is a price of two digits': (
        RING, 'return !(ink[0]&&ink[1]);', 'return 1;',
        'test_rule_price.PriceTests.test_a_part_of_a_longer_price_is_not_a_price_of_two_digits'),
    'all three goods in view that decide nothing are seen completely': (
        RING, '||(options->scene->goods==NG2_GOODS_VISIBLE&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)', '',
        'test_rule_price.PriceTests.test_goods_in_view_that_decide_nothing_are_seen_incompletely'),
    'something like the ring is called the ring': (
        RING, '||ng2_ring_round9(slot->icon_score)<.94', '||ng2_ring_round9(slot->icon_score)<.80',
        'test_rule_price.PriceTests.test_a_ring_that_is_only_much_alike_is_a_candidate'),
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
        (Path(folder) / 'tools').symlink_to(core.ROOT / 'tools')
        return core.library(copy, core.KERNEL)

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
