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
    def __init__(self, motions, states=(rc.FLOOR_STATE, rc.FLOOR_STATE), mask=0):
        class Lib:
            @staticmethod
            def ng2_passage_candidates(_):
                return mask
        super().__init__(Lib(), {'s': None})
        self.motions, self.states = motions, states

    def scene(self, sha, capture):
        scene = rc.Scene()
        scene.state = self.states[0] if capture == 1 else self.states[-1]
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

    def test_missing_zip_is_reported(self):
        self.assertEqual(StubEvaluator(self.STILL).judge(dict(label({'motion': 'still'}), zip_sha256='x'))[0],
                         'missing')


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
