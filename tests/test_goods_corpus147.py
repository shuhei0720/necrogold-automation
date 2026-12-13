"""The goods label file and the goods corpus verdicts (TEST147).

Generated rows only: the received images stay in the private store and are
measured locally with ``tools/goods_corpus.py``.
"""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import goods_corpus as gc  # noqa: E402


def row(outcome, full=True, target=False, **extra):
    return dict(dict(test='test146', run_id='a' * 32, capture=1, full=full, items=3, target=target,
                     outcome=outcome), **extra)


class LabelFileTests(unittest.TestCase):
    def setUp(self):
        self.book = json.loads(gc.LABELS.read_text())

    def test_every_label_names_one_received_image(self):
        self.assertEqual(self.book['schema'], 'necrogold-goods-view-labels-v1')
        keys = [(label['run_id'], label['capture']) for label in self.book['labels']]
        self.assertEqual(len(keys), len(set(keys)))
        for label in self.book['labels']:
            self.assertRegex(label['run_id'], r'^[0-9a-f]{32}$')
            self.assertRegex(label['raw_sha256'], r'^[0-9a-f]{64}$')
            self.assertRegex(label['test'], r'^test\d{3}$')
            self.assertIn(label['full'], (True, False))
            self.assertIn(label['target'], (True, False))
            self.assertTrue(label['why'])

    def test_a_shop_always_holds_three_items(self):
        # User 2026-12-13: two items shown means the player is not near enough yet.
        for label in self.book['labels'] + self.book['screenshots']:
            self.assertLessEqual(label['items'], 3)
            if label['items'] < 3:
                self.assertFalse(label['full'], label)

    def test_the_target_screenshot_is_labelled_by_its_hash(self):
        shot, = [s for s in self.book['screenshots'] if s['target']]
        self.assertRegex(shot['sha256'], r'^[0-9a-f]{64}$')
        self.assertTrue(re.match(r'^screenshots/[^/]+\.png$', shot['file']))
        self.assertTrue(shot['full'])


class VerdictTests(unittest.TestCase):
    def test_negative_is_a_violation_unless_fully_visible_without_the_target(self):
        self.assertFalse(gc.violated(row('negative')))
        self.assertTrue(gc.violated(row('negative', target=True)))
        self.assertTrue(gc.violated(row('negative', full=False)))
        for outcome in ('unknown', 'candidate', 'target', 'error'):
            self.assertFalse(gc.violated(row(outcome, full=False)))

    def test_a_target_screenshot_must_stay_candidate_or_target(self):
        shot = dict(file='screenshots/x.png', full=True, items=3, target=True)
        for outcome, bad in (('candidate', False), ('target', False), ('unknown', True), ('negative', True)):
            self.assertEqual(gc.violated(dict(shot, outcome=outcome)), bad, outcome)

    def test_summary_counts_the_stops_to_remove(self):
        rows = [row('negative'), row('unknown'), row('unknown', full=False), row('candidate', target=True),
                row('missing'), row('negative', full=False, capture=7)]
        got = gc.summary(rows)
        self.assertEqual((got['images'], got['missing'], got['negative'], got['candidate_or_target'],
                          got['undecided_full_without_target']), (6, 1, 2, 1, 1))
        self.assertEqual(got['violations'], [('test146', 'a' * 8, 7)])


if __name__ == '__main__':
    unittest.main()
