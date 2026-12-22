"""The real-image corpus tool: label derivation, verdicts and the label file.

These tests use generated records only.  The received phone images stay
outside Git and are measured locally with ``tools/real_corpus.py check``.
"""
import ctypes as C
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import real_corpus as rc  # noqa: E402

LABELS = ROOT / 'tests/data/real_corpus_labels.json'


class FakeRun:
    """Saved frame ``c`` is captured during [100c, 100c+10] ns."""

    def __init__(self, saved, events, run_id='a' * 32, sha='b' * 64):
        self.run_id, self.sha256, self._saved = run_id, sha, sorted(saved)
        self.events = sorted(events, key=lambda e: e['id'])

    def saved(self):
        return list(self._saved)

    def frame(self, capture):
        return {'capture_start_ns': 100 * capture, 'capture_end_ns': 100 * capture + 10}


def move(event_id, begin, motion, observed, direction=1, dx=-1, dy=0, outcome=2):
    return {'id': event_id, 'kind': rc.MOVE, 'outcome': outcome, 'begin_ns': begin, 'motion': motion,
            'observed_capture_id': observed, 'direction': direction, 'dx': dx, 'dy': dy}


class DeriveTests(unittest.TestCase):
    def labels(self, saved, events):
        run = FakeRun(saved, events)
        return rc.derive({run.sha256: run})

    def test_acked_move_gives_the_last_settled_frame_and_up_to_three_later_frames(self):
        got = self.labels([8, 10, 13, 14, 15, 16, 20],
                          [move(1, 1050, rc.MOVED, 13), move(2, 1950, rc.UNKNOWN, 21)])
        motion = [(l['before'], l['after'], l['expect']['motion'], l['expect']['dx']) for l in got
                  if l['kind'] == 'motion']
        self.assertEqual(motion, [(10, 13, 'moved', -1), (10, 14, 'moved', -1), (10, 15, 'moved', -1)])
        self.assertTrue(all(l['source'] == 'device' for l in got))

    def test_after_frames_stop_before_the_next_input(self):
        got = self.labels([10, 13, 14, 20], [move(1, 1050, rc.MOVED, 13), move(2, 1450, rc.UNKNOWN, 21)])
        self.assertEqual([l['after'] for l in got if l['kind'] == 'motion'], [13, 14])

    def test_blocked_and_opened_door_are_still_labels(self):
        got = self.labels([10, 13], [move(1, 1050, rc.BLOCKED, 13)])
        self.assertEqual([l['expect'] for l in got if l['kind'] == 'motion'], [{'motion': 'still'}])
        got = self.labels([10, 13], [move(1, 1050, rc.DOOR_OPENED, 13)])
        self.assertIn('DOOR_OPENED', [l['basis'] for l in got if l['kind'] == 'motion'][0])

    def test_unsent_or_unconfirmed_moves_give_no_motion_label(self):
        for event in (move(1, 1050, rc.MOVED, 13, outcome=3), move(1, 1050, rc.UNKNOWN, 13),
                      move(1, 1050, rc.TWEEN, 13), move(1, None, rc.MOVED, 13)):
            got = self.labels([10, 13], [event])
            self.assertEqual([l for l in got if l['kind'] == 'motion'], [], event)

    def test_still_pairs_need_no_input_between_and_a_settled_first_frame(self):
        got = self.labels([8, 10, 13, 14, 15, 16, 20, 21, 22],
                          [move(1, 1050, rc.MOVED, 13), move(2, 1950, rc.UNKNOWN, 21)])
        still = [(l['before'], l['after']) for l in got if l['kind'] == 'still']
        # (10,13) and (16,20) contain an input; (20,21) starts before input 2 settled.
        self.assertEqual(still, [(8, 10), (13, 14), (14, 15), (15, 16), (21, 22)])

    def test_an_input_that_never_settled_blocks_later_still_pairs(self):
        got = self.labels([10, 13, 14, 15], [move(1, 1050, rc.UNKNOWN, None)])
        self.assertEqual([l for l in got if l['kind'] == 'still'], [])


class StubEvaluator(rc.Evaluator):
    def __init__(self, motions, states=(rc.FLOOR_STATE, rc.FLOOR_STATE), mask=0, tiles=None):
        class Lib:
            @staticmethod
            def ng2_passage_candidates(_):
                return mask
        super().__init__(Lib(), {'s': None})
        self.motions, self.states, self.tiles = motions, states, tiles or {}

    def scene(self, sha, capture):
        scene = rc.Scene()
        scene.state = self.states[0] if capture == 1 else self.states[-1]
        for (x, y), value in self.tiles.items():
            scene.tiles[(y + 5) * 23 + x + 11] = value
        return scene

    def motion(self, sha, before, after, direction):
        return self.motions[direction]


def label(expect, direction=None, kind='motion'):
    out = {'kind': kind, 'zip_sha256': 's', 'run_id': 'r' * 32, 'before': 1, 'after': 2, 'expect': expect}
    if direction:
        out['direction'] = direction
    return out


class JudgeTests(unittest.TestCase):
    STILL = {d: (rc.BLOCKED, 0, 0) for d in rc.DIRECTIONS}

    def test_still_pair_read_as_still_in_every_direction_is_ok(self):
        self.assertEqual(StubEvaluator(self.STILL).judge(label({'motion': 'still'}))[0], 'ok')

    def test_still_pair_read_as_any_move_is_a_violation(self):
        for kind in (rc.MOVED, rc.UNEXPECTED, rc.TWEEN, rc.GATE_ENTERED):
            motions = dict(self.STILL)
            motions[3] = (kind, 0, -1 if kind == rc.MOVED else 0)
            self.assertEqual(StubEvaluator(motions).judge(label({'motion': 'still'}))[0], 'violation', kind)

    def test_still_pair_left_unknown_is_unknown_not_a_violation(self):
        motions = dict(self.STILL)
        motions[1] = (rc.UNKNOWN, 0, 0)
        self.assertEqual(StubEvaluator(motions).judge(label({'motion': 'still'}))[0], 'unknown')

    def test_device_still_label_checks_only_its_input_direction(self):
        motions = dict(self.STILL)
        motions[2] = (rc.MOVED, 1, 0)
        self.assertEqual(StubEvaluator(motions).judge(label({'motion': 'still'}, direction=1))[0], 'ok')

    def test_move_must_have_the_labelled_direction_and_amount(self):
        expect = {'motion': 'moved', 'dx': -1, 'dy': 0}
        cases = {(rc.MOVED, -1, 0): 'ok', (rc.UNKNOWN, 0, 0): 'unknown', (rc.TWEEN, 0, 0): 'unknown',
                 (rc.MOVED, 1, 0): 'violation', (rc.BLOCKED, 0, 0): 'violation', (rc.UNEXPECTED, 0, -1): 'violation'}
        for result, verdict in cases.items():
            self.assertEqual(StubEvaluator({1: result}).judge(label(expect, direction=1))[0], verdict, result)

    def test_non_floor_screens_are_excluded(self):
        evaluator = StubEvaluator(self.STILL, states=(rc.FLOOR_STATE, 7))
        self.assertEqual(evaluator.judge(label({'motion': 'still'}))[0], 'excluded')

    def test_passage_candidate_missed_is_unknown_and_false_alarm_is_violation(self):
        passage = {'kind': 'passage', 'zip_sha256': 's', 'run_id': 'r' * 32, 'capture': 1}
        self.assertEqual(StubEvaluator({}, mask=0).judge(dict(passage, expect={'candidate': True}))[0], 'unknown')
        self.assertEqual(StubEvaluator({}, mask=32).judge(dict(passage, expect={'candidate': True}))[0], 'ok')
        self.assertEqual(StubEvaluator({}, mask=32).judge(dict(passage, expect={'candidate': False}))[0], 'violation')

    def test_tile_label_is_ok_when_the_cell_reads_as_labelled(self):
        tile = {'kind': 'tile', 'zip_sha256': 's', 'run_id': 'r' * 32, 'capture': 1, 'x': -3, 'y': -2}
        cases = {('floor', 1): 'ok', ('floor', 4): 'violation', ('floor', 3): 'violation', ('floor', 0): 'unknown',
                 ('wall', 4): 'ok', ('wall', 3): 'ok', ('wall', 2): 'ok', ('wall', 1): 'violation',
                 ('wall', 0): 'unknown', ('wall', 5): 'violation', ('floor', 5): 'violation'}
        for (want, reading), verdict in cases.items():
            evaluator = StubEvaluator({}, tiles={(-3, -2): reading})
            self.assertEqual(evaluator.judge(dict(tile, expect={'tile': want}))[0], verdict, (want, reading))

    def test_tile_label_on_a_non_floor_screen_is_excluded(self):
        tile = {'kind': 'tile', 'zip_sha256': 's', 'run_id': 'r' * 32, 'capture': 1, 'x': 0, 'y': 1,
                'expect': {'tile': 'floor'}}
        self.assertEqual(StubEvaluator({}, states=(7, 7), tiles={(0, 1): 1}).judge(tile)[0], 'excluded')

    def test_tile_labels_of_one_frame_have_distinct_keys_and_their_own_summary_group(self):
        first = {'kind': 'tile', 'zip_sha256': 's', 'run_id': 'r' * 32, 'capture': 1, 'x': -3, 'y': -2,
                 'expect': {'tile': 'floor'}}
        second = dict(first, x=-3, y=-3, expect={'tile': 'wall'})
        self.assertNotEqual(rc.key(first), rc.key(second))
        results = {rc.key(first): ('ok', ''), rc.key(second): ('violation', '')}
        self.assertEqual(rc.summary(results, [first, second]),
                         {'tile/floor': {'ok': 1}, 'tile/wall': {'violation': 1}})

    def test_missing_zip_is_reported(self):
        self.assertEqual(StubEvaluator(self.STILL).judge(dict(label({'motion': 'still'}), zip_sha256='x'))[0],
                         'missing')


def other(event_id, begin, kind=rc.PAUSE, outcome=3):
    return {'id': event_id, 'kind': kind, 'outcome': outcome, 'begin_ns': begin}


class ChainTests(unittest.TestCase):
    def chains(self, saved, events):
        run = FakeRun(saved, events)
        return rc.chains({run.sha256: run})

    def test_consecutive_acked_moves_give_a_chain_with_its_frame_windows(self):
        # Frame 10 ends at 1010 (before move 1 at 1050); frame 14 starts at 1400
        # (after 1050) and ends at 1410 (before move 2 at 1450); frame 15 starts at
        # 1500 and ends before the pause at 1550.  Frame 16 starts after the pause.
        items, without = self.chains(
            [8, 10, 14, 15, 16],
            [move(1, 1050, rc.MOVED, 14, direction=1, dx=-1, dy=0),
             move(2, 1450, rc.MOVED, 15, direction=4, dx=0, dy=1), other(3, 1550)])
        self.assertEqual(without, 0)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual((item['first_command'], item['next_command']), (1, 2))
        self.assertEqual((item['before'], item['first_frames'], item['next_frames']), (10, [14], [15]))
        self.assertEqual((item['first_direction'], item['first_dx'], item['first_dy']), (1, -1, 0))
        self.assertEqual(item['next_direction'], 4)
        self.assertEqual(item['next_expect'], {'motion': 'moved', 'dx': 0, 'dy': 1})
        self.assertEqual(item['device_observed'], 14)
        self.assertEqual((item['zip_sha256'], item['run_id']), ('b' * 64, 'a' * 32))
        json.dumps(items)

    def test_a_frame_overlapping_an_input_belongs_to_neither_side(self):
        # Frame 10 spans [1000, 1010]: move 1 at 1005 begins inside it, so it is
        # neither the before frame nor a first frame.  Frame 14 overlaps move 2.
        items, _ = self.chains([9, 10, 12, 14, 16],
                               [move(1, 1005, rc.MOVED, 12), move(2, 1405, rc.BLOCKED, 16)])
        self.assertEqual((items[0]['before'], items[0]['first_frames'], items[0]['next_frames']),
                         (9, [12], [16]))
        self.assertEqual(items[0]['next_expect'], {'motion': 'still'})

    def test_next_frames_have_no_upper_limit_without_a_later_event(self):
        items, _ = self.chains([10, 14, 15, 30, 40], [move(1, 1050, rc.MOVED, 14), move(2, 1450, rc.DOOR_OPENED, 15)])
        self.assertEqual(items[0]['next_frames'], [15, 30, 40])

    def test_next_frames_stop_at_any_later_event_even_unsent(self):
        items, _ = self.chains([10, 14, 15, 16, 30],
                               [move(1, 1050, rc.MOVED, 14), move(2, 1450, rc.MOVED, 15),
                                move(3, 1550, rc.MOVED, 16, outcome=3)])
        self.assertEqual(items[0]['next_frames'], [15])

    def test_unsent_or_unconfirmed_moves_do_not_end_a_chain(self):
        for middle in (move(2, 1250, rc.MOVED, 13, outcome=3), move(2, None, rc.MOVED, 13), other(2, 1250)):
            items, _ = self.chains([10, 14, 15], [move(1, 1050, rc.MOVED, 14), middle, move(3, 1450, rc.MOVED, 15)])
            self.assertEqual([(i['first_command'], i['next_command']) for i in items], [(1, 3)], middle)

    def test_the_first_move_must_be_moved_and_the_next_confirmed(self):
        for first, nxt in ((rc.BLOCKED, rc.MOVED), (rc.MOVED, rc.UNKNOWN), (rc.MOVED, rc.TWEEN)):
            items, without = self.chains([10, 14, 15], [move(1, 1050, first, 14), move(2, 1450, nxt, 15)])
            self.assertEqual((items, without), ([], 0), (first, nxt))

    def test_the_before_frame_must_follow_the_settling_of_earlier_inputs(self):
        # Move 1 settled at 12; frame 10 predates that settling, so it cannot
        # show the screen just before move 2.  Frame 13 can.
        events = [move(1, 1050, rc.MOVED, 12), move(2, 1450, rc.MOVED, 16), move(3, 1750, rc.MOVED, 19)]
        items, without = self.chains([10, 16, 19], events)
        self.assertEqual(([(i['first_command'], i['next_command']) for i in items], without), ([], 2))
        items, without = self.chains([10, 13, 16, 19], events)
        self.assertEqual(([(i['first_command'], i['before']) for i in items], without), ([(1, 10), (2, 13)], 0))

    def test_a_pair_missing_a_frame_window_is_counted_without_frames(self):
        cases = ([14, 15], [10, 15], [10, 14])  # no before, no first frame, no next frame
        for saved in cases:
            items, without = self.chains(saved, [move(1, 1050, rc.MOVED, 14), move(2, 1450, rc.MOVED, 15)])
            self.assertEqual((items, without), ([], 1), saved)


class ChainStub(rc.Evaluator):
    """Motion read from a table keyed by (before, after); UNKNOWN otherwise."""

    def __init__(self, motions, state=rc.FLOOR_STATE):
        super().__init__(None, {'s': None})
        self.motions, self.state = motions, state

    def scene(self, sha, capture):
        scene = rc.Scene()
        scene.state = self.state
        return scene

    def motion(self, sha, before, after, direction):
        return self.motions.get((before, after, direction), (rc.UNKNOWN, 0, 0))


def chain_item(expect, observed=3):
    return {'zip_sha256': 's', 'run_id': 'r' * 32, 'first_command': 1, 'next_command': 2,
            'first_direction': 1, 'first_dx': -1, 'first_dy': 0, 'next_direction': 4, 'next_expect': expect,
            'before': 1, 'first_frames': [2, 3], 'next_frames': [5, 6], 'device_observed': observed}


class ChainVerdictTests(unittest.TestCase):
    MOVED_DOWN = {'motion': 'moved', 'dx': 0, 'dy': 1}

    def test_next_move_read_from_the_credited_frame_is_kept(self):
        motions = {(1, 2, 1): (rc.MOVED, -1, 0), (2, 5, 4): (rc.TWEEN, 0, 0), (2, 6, 4): (rc.MOVED, 0, 1)}
        verdict, detail = ChainStub(motions).chain(chain_item(self.MOVED_DOWN))
        self.assertEqual(verdict, 'kept')
        self.assertEqual((detail['credited'], detail['early'], detail['decided']), (2, True, 6))

    def test_next_still_result_is_kept_and_a_credit_on_the_device_frame_is_not_early(self):
        motions = {(1, 2, 1): (rc.MOVED, 0, -1), (1, 3, 1): (rc.MOVED, -1, 0), (3, 5, 4): (rc.BLOCKED, 0, 0)}
        verdict, detail = ChainStub(motions).chain(chain_item({'motion': 'still'}))
        self.assertEqual(verdict, 'kept')
        self.assertEqual((detail['credited'], detail['early']), (3, False))

    def test_no_decided_next_result_is_lost(self):
        motions = {(1, 2, 1): (rc.MOVED, -1, 0), (2, 5, 4): (rc.TWEEN, 0, 0)}
        self.assertEqual(ChainStub(motions).chain(chain_item(self.MOVED_DOWN))[0], 'lost')

    def test_first_move_never_read_as_the_device_move_is_not_credited(self):
        motions = {(1, 2, 1): (rc.TWEEN, 0, 0), (1, 3, 1): (rc.MOVED, 1, 0), (3, 5, 4): (rc.MOVED, 0, 1)}
        self.assertEqual(ChainStub(motions).chain(chain_item(self.MOVED_DOWN))[0], 'not_credited')

    def test_a_decided_misreading_is_wrong(self):
        for result in ((rc.BLOCKED, 0, 0), (rc.MOVED, 0, -1), (rc.UNEXPECTED, 0, 0)):
            motions = {(1, 2, 1): (rc.MOVED, -1, 0), (2, 5, 4): result}
            verdict, detail = ChainStub(motions).chain(chain_item(self.MOVED_DOWN))
            self.assertEqual((verdict, detail['decided']), ('wrong', 5), result)
        motions = {(1, 2, 1): (rc.MOVED, -1, 0), (2, 5, 4): (rc.MOVED, 0, 1)}
        self.assertEqual(ChainStub(motions).chain(chain_item({'motion': 'still'}))[0], 'wrong')

    def test_a_non_floor_before_frame_is_unreadable(self):
        motions = {(1, 2, 1): (rc.MOVED, -1, 0), (2, 5, 4): (rc.MOVED, 0, 1)}
        self.assertEqual(ChainStub(motions, state=7).chain(chain_item(self.MOVED_DOWN))[0], 'unreadable')

    def test_chain_key_names_the_run_and_both_commands(self):
        self.assertEqual(rc.chain_key(chain_item(self.MOVED_DOWN)), 'rrrrrrrr:chain:1>2')


class ChainReportTests(unittest.TestCase):
    def verdicts(self, **by_key):
        return {k: (v, {'credited': 2, 'early': k == 'a'}) for k, v in by_key.items()}

    def test_baseline_comparison_lists_lost_and_gained_chains(self):
        current = self.verdicts(a='kept', b='lost', c='kept', d='not_credited')
        baseline = self.verdicts(a='kept', b='kept', c='lost', d='not_credited')
        report, code = rc.chain_report(2, 4, 1, current, baseline)
        self.assertEqual(code, 0)
        self.assertEqual((report['runs'], report['chains'], report['without_frames']), (2, 4, 1))
        self.assertEqual(report['summary'], {'kept': 2, 'lost': 1, 'not_credited': 1, 'early': 1})
        self.assertEqual(report['baseline_summary'], {'kept': 2, 'lost': 1, 'not_credited': 1, 'early': 1})
        self.assertEqual(sorted(report['not_kept']), ['b', 'd'])
        self.assertEqual(report['lost_from_baseline'], {'b': ['kept', 'lost', current['b'][1]]})
        self.assertEqual(sorted(report['gained_from_baseline']), ['c'])
        json.dumps(report)

    def test_only_a_wrong_verdict_fails(self):
        for verdict, code in (('wrong', 1), ('lost', 0), ('not_credited', 0), ('unreadable', 0), ('kept', 0)):
            report, got = rc.chain_report(1, 1, 0, self.verdicts(x=verdict))
            self.assertEqual(got, code, verdict)
            self.assertNotIn('lost_from_baseline', report)


class LabelFileTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(LABELS.read_text(encoding='utf-8'))

    def test_schema_and_unique_keys(self):
        self.assertEqual(self.data['schema'], 'necrogold-real-corpus-v1')
        keys = [rc.key(l) for l in self.data['labels']]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_label_names_its_source_and_basis(self):
        for item in self.data['labels']:
            self.assertIn(item['source'], ('device', 'image', 'user'), item)
            self.assertTrue(item['basis'].strip(), item)
            self.assertRegex(item['zip_sha256'], r'^[0-9a-f]{64}$')
            self.assertRegex(item['run_id'], r'^[0-9a-f]{32}$')
            if item['kind'] == 'passage':
                self.assertIsInstance(item['expect']['candidate'], bool)
            elif item['kind'] == 'tile':
                self.assertIn(item['expect']['tile'], ('floor', 'wall'))
                self.assertTrue(-11 <= item['x'] <= 11 and -5 <= item['y'] <= 4, item)
            else:
                self.assertIn(item['expect']['motion'], ('moved', 'still'))
                if item['expect']['motion'] == 'moved':
                    self.assertEqual(abs(item['expect']['dx']) + abs(item['expect']['dy']), 1, item)
                    self.assertEqual(rc.DIRECTIONS[item['direction']], (item['expect']['dx'], item['expect']['dy']))

    def test_no_raw_pixels_or_paths_are_kept(self):
        text = LABELS.read_text(encoding='utf-8')
        for forbidden in ('/root/', '/home/', '/Users/', 'base64', '.png"'):
            self.assertNotIn(forbidden, text)


class ScenesMatchTheProductAbi(unittest.TestCase):
    def test_scene_layout_matches_the_controller_tests(self):
        from tests.test_native_controller import Scene
        self.assertEqual(C.sizeof(rc.Scene), C.sizeof(Scene))
        self.assertEqual([f[0] for f in rc.Scene._fields_], [f[0] for f in Scene._fields_])


if __name__ == '__main__':
    unittest.main()
