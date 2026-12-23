"""The cracked-wall label file and the corpus comparison (TEST163, FR-163-CRACK-STOP).

Generated rows only: the received images stay in the private store and are
measured locally with ``tools/crack_corpus.py``.  A release needs that
measurement to report no unlabelled restart-class reading (a false stop), no
labelled crack read as another kind and no labelled crack lost.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import crack_corpus as cc  # noqa: E402

RUN = 'a' * 32


def match(kind, x, y, restart, score=950):
    return dict(x=x, y=y, kind=kind, restart=restart, score=score, second=300, visible=1000, tile=4,
                brightness=150, stone=20, scores=[score, 300, 200])


def image(*matches, capture=5, state=2, **source):
    source = source or {'run_id': RUN, 'capture': capture}
    return dict(dict(state=state, found=None, seen=len(matches), matches=list(matches)), **source)


def label(kind, x, y, capture=5, **source):
    source = source or {'run_id': RUN, 'capture': capture}
    return dict(dict(kind=kind, x=x, y=y), **source)


class LabelFileTests(unittest.TestCase):
    def setUp(self):
        self.book = json.loads(cc.LABELS.read_text())

    def test_every_label_names_one_cell_of_one_received_image(self):
        keys = [cc.key(item) for item in self.book['cracks']]
        self.assertEqual(len(keys), len(set(keys)))
        for item in self.book['cracks']:
            self.assertIn(item['kind'], ('dirt', 'brick', 'cobble'))
            self.assertTrue(-11 <= item['x'] <= 11 and -5 <= item['y'] <= 4 and (item['x'] or item['y']))
            if 'run_id' in item:
                self.assertRegex(item['run_id'], r'^[0-9a-f]{32}$')
                self.assertGreater(item['capture'], 0)
                self.assertNotIn('file', item)
            else:
                self.assertRegex(item['file'], r'^[A-Za-z0-9_.-]+\.(png|jpe?g)$')
                self.assertRegex(item['sha256'], r'^[0-9a-f]{64}$')

    def test_the_users_four_screenshots_and_every_kind_are_labelled(self):
        # The user, 2026-12-23: IMG_8888 and IMG_8885 (the hardest wall, one under a torch),
        # IMG_8886 (a dirt wall) end the level; IMG_8887 (a stone-mixed wall) goes on.
        shots = {item['file']: item['kind'] for item in self.book['cracks'] if 'file' in item}
        self.assertEqual({'brick', 'dirt', 'cobble'}, set(shots.values()))
        self.assertEqual(4, len(shots))
        kinds = [item['kind'] for item in self.book['cracks']]
        self.assertGreaterEqual(kinds.count('dirt'), 50)
        self.assertGreaterEqual(kinds.count('brick'), 15)
        self.assertGreaterEqual(kinds.count('cobble'), 5)


class CompareTests(unittest.TestCase):
    def report(self, rows, labels):
        return cc.compare(rows, {'cracks': labels})

    def failed(self, report):
        return bool(report['unlabelled'] or report['wrong'] or report['missed'] or report['absent_sources'])

    def test_labelled_readings_and_a_listed_stone_mixed_crack_pass(self):
        rows = [image(match('dirt', 3, -1, 1), match('cobble', -2, 2, 0)),
                image(capture=6), image(match('brick', 0, 3, 1), file='shot.png', sha256='b' * 64)]
        labels = [label('dirt', 3, -1), label('cobble', -2, 2),
                  label('brick', 0, 3, file='shot.png', sha256='b' * 64)]
        report = self.report(rows, labels)
        self.assertFalse(self.failed(report), report)
        self.assertEqual((3, 3, 2, 3), (report['images'], report['floor'], report['restart_readings'],
                                        report['labels']))
        self.assertEqual({'dirt': 1, 'cobble': 1, 'brick': 1}, report['listed'])

    def test_a_restart_class_reading_without_a_label_is_a_false_stop(self):
        report = self.report([image(match('brick', 4, 0, 1, score=812))], [])
        self.assertEqual([dict(source=RUN, capture=5, x=4, y=0, kind='brick', score=812)], report['unlabelled'])
        self.assertTrue(self.failed(report))
        with self.subTest('a listed reading that is not restart-class needs no label'):
            self.assertFalse(self.failed(self.report([image(match('brick', 4, 0, 0), match('cobble', 1, 1, 0))], [])))

    def test_a_label_read_as_another_kind_is_wrong(self):
        report = self.report([image(match('brick', 3, -1, 1))], [label('dirt', 3, -1)])
        self.assertEqual([dict(source=RUN, capture=5, x=3, y=-1, label='dirt', read='brick')], report['wrong'])
        with self.subTest('a stone-mixed label read as restart-class'):
            report = self.report([image(match('dirt', -2, 2, 1))], [label('cobble', -2, 2)])
            self.assertTrue(report['wrong'] and report['missed'])

    def test_a_label_that_is_no_longer_read_is_missed(self):
        for kind, rows in (('dirt', [image()]), ('brick', [image(match('brick', 3, -1, 0))]),
                           ('cobble', [image()]), ('cobble', [image(match('brick', 3, -1, 0))])):
            with self.subTest(kind=kind):
                report = self.report(rows, [label(kind, 3, -1)])
                self.assertEqual([dict(source=RUN, capture=5, x=3, y=-1, kind=kind)], report['missed'])
                self.assertTrue(self.failed(report))

    def test_a_label_whose_image_was_not_measured_is_absent_not_missed(self):
        report = self.report([image(capture=6)], [label('dirt', 3, -1)])
        self.assertEqual(([], [RUN]), (report['missed'], report['absent_sources']))
        self.assertTrue(self.failed(report), 'the whole label file is measured before a release')

    def test_a_screenshot_that_differs_from_its_label_is_wrong(self):
        rows = [image(match('brick', 0, 3, 1), file='shot.png', sha256='c' * 64)]
        report = self.report(rows, [label('brick', 0, 3, file='shot.png', sha256='b' * 64)])
        self.assertEqual([dict(file='shot.png', reason='the file differs from its label')], report['wrong'])


if __name__ == '__main__':
    unittest.main()
