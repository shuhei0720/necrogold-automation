"""tools/real_corpus.py scenes: the whole Scene of two cores on every saved image.

The run ZIPs and images are generated here.  The second core is a copy of the
product core, made in a temporary folder, that reads one cell differently on
an image marked by its first pixel.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import real_corpus as rc  # noqa: E402

CORE = ROOT / 'patches/loopctrl/ngg2'
MARK = 200


def write_run(folder, run_id, reds, broken=()):
    """A run ZIP with one plain opaque image per value of its first red byte."""
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(str(folder / ('test-126-%s.zip' % run_id)), 'w') as archive:
        for capture, red in enumerate(reds, 1):
            image = Image.new('RGBA', (896, 414), (0, 0, 0, 255))
            image.putpixel((0, 0), (red, 0, 0, 255))
            png = io.BytesIO()
            image.save(png, 'PNG')
            content = b'not a png' if capture in broken else png.getvalue()
            archive.writestr('run/images/capture-%d.png' % capture, content)
            archive.writestr('run/records/record-%d-frame.json' % capture, json.dumps(
                {'capture_id': capture, 'raw_sha256': hashlib.sha256(image.tobytes()).hexdigest(), 'metadata': {}}))
        archive.writestr('run/records/record-99-terminal.json', json.dumps({'payload': {'controller': {'events': []}}}))


class Scenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        holder = tempfile.TemporaryDirectory(prefix='scenes169-')
        cls.addClassCleanup(holder.cleanup)
        cls.temp = Path(holder.name)
        cls.other = cls.temp / 'other-core'
        shutil.copytree(str(CORE), str(cls.other))
        source = cls.other / 'NG2Perception.c'
        text = source.read_text()
        old = '    free(gray);\n    if(result){memset(out,0,sizeof(*out));out->abi_version=NG2_ABI_VERSION;'
        assert text.count(old) == 1
        source.write_text(text.replace(old, '    if(!result&&rgba[0]==%d)out->tiles[7]^=1;\n%s' % (MARK, old)))

    def run_tool(self, core, *folders):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = rc.main(['scenes', '--core', str(core), '--baseline-core', str(CORE), *map(str, folders)])
        return code, out.getvalue()

    def test_only_the_differing_image_is_listed(self):
        folder = self.temp / 'runs'
        write_run(folder / 'a', 'a' * 32, [0, MARK, 1])
        write_run(folder / 'b', 'b' * 32, [2])
        code, out = self.run_tool(self.other, folder)
        self.assertEqual(0, code, out)
        listed = [line for line in out.splitlines() if ' capture ' in line]
        self.assertEqual(['aaaaaaaa capture 2: cells 1, protected 0, goods 0, state 0, other bytes 0'], listed)
        self.assertIn('runs 2, images 4, unreadable 0', out)
        self.assertEqual('differing images: 1', out.splitlines()[-1])

    def test_the_same_core_twice_differs_nowhere_and_a_run_given_twice_counts_once(self):
        folder = self.temp / 'same'
        write_run(folder, 'a' * 32, [0, MARK])
        code, out = self.run_tool(CORE, folder, folder)
        self.assertEqual(0, code, out)
        self.assertIn('runs 1, images 2, unreadable 0', out)
        self.assertEqual('differing images: 0', out.splitlines()[-1])

    def test_a_folder_without_images_fails_also_beside_a_good_one(self):
        good, empty = self.temp / 'good', self.temp / 'empty'
        write_run(good, 'a' * 32, [0])
        empty.mkdir()
        for folders in ((empty,), (good, empty)):
            code, out = self.run_tool(CORE, *folders)
            self.assertEqual(1, code, out)
            self.assertIn('no image was read under ' + str(empty), out)

    def test_an_unreadable_folder_fails(self):
        damaged = self.temp / 'damaged'
        damaged.mkdir()
        (damaged / ('test-126-%s.zip' % ('c' * 32))).write_bytes(b'not a zip')
        for folder in (damaged, self.temp / 'absent'):
            code, out = self.run_tool(CORE, folder)
            self.assertEqual(1, code, out)
            self.assertIn('no image was read under ' + str(folder), out)

    def test_an_unreadable_image_is_named_and_counted(self):
        folder = self.temp / 'partly'
        write_run(folder, 'd' * 32, [0, 1], broken=(2,))
        code, out = self.run_tool(CORE, folder)
        self.assertEqual(0, code, out)
        self.assertIn('unreadable test-126-%s.zip capture 2' % ('d' * 32), out)
        self.assertIn('runs 1, images 1, unreadable 1', out)


class Difference(unittest.TestCase):
    def pair(self, change):
        old, new = rc.Scene(), rc.Scene()
        change(new)
        return rc.scene_difference(bytes(old), bytes(new))

    def test_equal_scenes_have_no_difference(self):
        self.assertIsNone(self.pair(lambda scene: None))

    def test_the_four_groups_are_counted(self):
        def change(scene):
            scene.tiles[0] = scene.tiles[229] = 1
            scene.protected_cells[5] = 1
            scene.goods = 3
            scene.state = scene.gold_peak = 1

        self.assertEqual({'cells': 2, 'protected': 1, 'goods': 1, 'state': 2, 'other': 0, 'fields': []},
                         self.pair(change))

    def test_a_difference_outside_the_groups_is_still_listed(self):
        def change(scene):
            scene.signature[10] = 1
            scene.beat_center = 1.0

        difference = self.pair(change)
        self.assertIsNotNone(difference)
        self.assertEqual((0, 0, 0, 0), tuple(difference[k] for k in ('cells', 'protected', 'goods', 'state')))
        self.assertEqual(3, difference['other'])
        self.assertEqual(['signature', 'beat_center'], difference['fields'])

    def test_padding_is_not_ignored(self):
        old = bytes(rc.Scene())
        offset = rc.Scene.beat_valid.offset + rc.Scene.beat_valid.size
        self.assertLess(offset, rc.Scene.beat_remaining.offset)
        new = old[:offset] + b'\x01' + old[offset + 1:]
        difference = rc.scene_difference(old, new)
        self.assertEqual((1, ['padding']), (difference['other'], difference['fields']) if difference else None)


if __name__ == '__main__':
    unittest.main()
