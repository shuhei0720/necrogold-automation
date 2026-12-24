"""The cracked-wall corpus reads the pictures kept with a run's records (TEST170).

From TEST165 an ordinary run is returned as its records
(``test-126-<id>.records.zip``, loose or inside the session ZIP).  From
TEST170 such an archive holds the pictures its cracked-wall judgements were
made on, and ``tools/crack_corpus.py`` measures them like the pictures of a
whole run.  Generated pictures only.
"""
import io
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import crack_corpus as cc  # noqa: E402

WHOLE, INSIDE, LOOSE, BOTH = 'a' * 32, 'b' * 32, 'c' * 32, 'd' * 32


def png(shade, size=(896, 414)):
    from PIL import Image
    body = io.BytesIO()
    Image.new('RGBA', size, (shade, shade, shade, 255)).save(body, 'PNG')
    return body.getvalue()


def run_zip(run, pictures, records=True):
    body = io.BytesIO()
    with zipfile.ZipFile(body, 'w') as archive:
        if records:
            archive.writestr('test-126/cycle-%s/records/record-0002-terminal.json' % run, '{}')
        for capture, data in pictures.items():
            archive.writestr('test-126/cycle-%s/images/capture-%06d.png' % (run, capture), data)
    return body.getvalue()


class RecordsArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def found(self, *paths):
        return [(run, capture, raw[:4], stride) for run, capture, raw, stride in cc.captures(paths or [self.root])]

    def session(self, members):
        with zipfile.ZipFile(self.root / 'session-20270101T000000Z.zip', 'w') as archive:
            for name, data in members.items():
                archive.writestr(name, data)

    def test_the_pictures_of_a_whole_run_are_read_as_before(self):
        (self.root / ('test-126-%s.zip' % WHOLE)).write_bytes(run_zip(WHOLE, {5: png(10), 7: png(20)}))
        self.assertEqual([(WHOLE, 5, bytes([10, 10, 10, 255]), 896 * 4), (WHOLE, 7, bytes([20, 20, 20, 255]), 896 * 4)],
                         self.found())

    def test_the_pictures_kept_with_the_records_inside_a_session_are_read(self):
        self.session({'runs/test-126-%s.records.zip' % INSIDE: run_zip(INSIDE, {3: png(30)}),
                      'runs/test-126-%s.records.zip' % LOOSE: run_zip(LOOSE, {})})
        self.assertEqual([(INSIDE, 3, bytes([30, 30, 30, 255]), 896 * 4)], self.found())
        with self.subTest('the session ZIP named itself'):
            self.assertEqual([(INSIDE, 3, bytes([30, 30, 30, 255]), 896 * 4)],
                             self.found(self.root / 'session-20270101T000000Z.zip'))

    def test_the_pictures_of_a_loose_records_archive_are_read(self):
        (self.root / ('test-126-%s.records.zip' % LOOSE)).write_bytes(run_zip(LOOSE, {4: png(40)}))
        self.assertEqual([(LOOSE, 4, bytes([40, 40, 40, 255]), 896 * 4)], self.found())

    def test_a_run_returned_whole_and_as_records_is_measured_once_from_the_whole_one(self):
        (self.root / ('test-126-%s.zip' % BOTH)).write_bytes(run_zip(BOTH, {2: png(50), 6: png(60)}))
        self.session({'runs/test-126-%s.records.zip' % BOTH: run_zip(BOTH, {2: png(50)})})
        self.assertEqual([(BOTH, 2), (BOTH, 6)], [row[:2] for row in self.found()])

    def test_a_picture_of_another_size_is_not_measured(self):
        self.session({'runs/test-126-%s.records.zip' % INSIDE: run_zip(INSIDE, {3: png(30, (448, 207)), 8: png(80)})})
        self.assertEqual([(INSIDE, 8)], [row[:2] for row in self.found()])

    def test_runs_come_in_the_order_of_their_names_whatever_holds_them(self):
        (self.root / ('test-126-%s.zip' % LOOSE)).write_bytes(run_zip(LOOSE, {1: png(1)}))
        self.session({'runs/test-126-%s.records.zip' % INSIDE: run_zip(INSIDE, {1: png(2)}),
                      'runs/test-126-%s.records.zip' % BOTH: run_zip(BOTH, {1: png(3)})})
        (self.root / ('test-126-%s.zip' % WHOLE)).write_bytes(run_zip(WHOLE, {1: png(4)}))
        self.assertEqual([WHOLE, INSIDE, LOOSE, BOTH], [row[0] for row in self.found()])


if __name__ == '__main__':
    unittest.main()
