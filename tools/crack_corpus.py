#!/usr/bin/env python3
"""Cracked-wall judgement on every received image (TEST163, FR-163-CRACK-STOP).

Raw device ZIPs and images stay outside Git.  This tool reads the saved
captures of the received run ZIPs (``test-126-<run>.zip``; of a run returned
as its records, the pictures kept with them) and the user's screenshots from
local directories, runs the native scene reading and the
cracked-wall scan on each, and compares every restart-class reading (a crack
on a dirt wall or on the hardest wall) with the labels kept in Git
(``tests/data/crack_labels.json``), which a person confirmed on the image.

Usage::

    crack_corpus.py --core patches/loopctrl/ngg2 [--rows FILE] PATH...

It exits 1 when the core reads a restart-class crack that is not labelled
(a false stop), reads a labelled crack as another kind, or no longer reads a
labelled restart-class crack.  ``--rows`` writes every reading, the
stone-mixed (continue) ones included; keep that file outside the repository.
"""
import argparse
import ctypes as C
import hashlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import real_corpus as rc  # noqa: E402  (adds .dev/deps for PIL)
import run_sources  # noqa: E402

LABELS = Path(__file__).resolve().parents[1] / 'tests' / 'data' / 'crack_labels.json'
KINDS = {1: 'dirt', 2: 'brick', 3: 'cobble'}
RESTART_KINDS = ('dirt', 'brick')
MATCHES = 8
RECORDS_ZIP = re.compile(r'test-126-([0-9a-f]{32})\.records\.zip$')


class Match(C.Structure):
    _fields_ = [(name, C.c_int32) for name in (
        'x', 'y', 'kind', 'restart', 'score', 'second', 'visible', 'tile', 'brightness', 'stone')] + [
        ('scores', C.c_int32 * 3), ('ink', C.c_int32), ('thick', C.c_int32), ('compared', C.c_int32)]


class Scan(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('found', 'kind', 'x', 'y', 'score', 'visible', 'seen', 'count')] + [
        ('matches', Match * MATCHES)]


def library(core, out_dir):
    lib = rc.build_core(core, out_dir)
    lib.ng2_crack_scan_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.POINTER(rc.Scene), C.POINTER(Scan)]
    lib.ng2_crack_scan_rgba.restype = C.c_int
    return lib


def read(lib, raw, stride):
    """The scene state and the crack readings of one 896x414 RGBA image."""
    scene, scan = rc.Scene(), Scan()
    buffer = C.create_string_buffer(raw, len(raw))
    lib.ng2_analyze_rgba(buffer, len(raw), stride, C.byref(scene))
    if lib.ng2_crack_scan_rgba(buffer, len(raw), stride, C.byref(scene), C.byref(scan)):
        raise ValueError('the crack scan refused the image')
    matches = [dict(x=m.x, y=m.y, kind=KINDS[m.kind], restart=m.restart, score=m.score, second=m.second,
                    visible=m.visible, tile=m.tile, brightness=m.brightness, stone=m.stone,
                    scores=list(m.scores), ink=m.ink, thick=m.thick, compared=m.compared)
               for m in scan.matches[:scan.count]]
    found = dict(kind=KINDS[scan.kind], x=scan.x, y=scan.y, score=scan.score) if scan.found else None
    return dict(state=scene.state, found=found, seen=scan.seen, matches=matches)


def run_images(run_id, source):
    """(run id, capture, RGBA bytes, stride) of every saved 896x414 capture of a run's archive."""
    from PIL import Image
    with run_sources.open_zip(source) as archive:
        for name in sorted(archive.namelist()):
            capture = re.search(r'/images/capture-(\d+)\.png$', name)
            if not capture:
                continue
            image = Image.open(io.BytesIO(archive.read(name)))
            if image.size != (896, 414):
                continue
            yield run_id, int(capture.group(1)), image.convert('RGBA').tobytes(), 896 * 4


def captures(paths):
    """(run id, capture, RGBA bytes, stride) of every saved capture under the paths, each run once.

    A run returned whole is read from that ZIP.  One returned as its records
    (loose, or inside a session ZIP) has the pictures its cracked-wall
    judgements were made on (TEST170).
    """
    whole, records = {}, {}
    for source in run_sources.find(paths):
        name = source.name
        if 'campaign' in name:
            continue
        if rc.RUN_ZIP.search(name):
            whole.setdefault(rc.RUN_ZIP.search(name).group(1), source)
        elif RECORDS_ZIP.search(name):
            records.setdefault(RECORDS_ZIP.search(name).group(1), source)
    for run_id, source in sorted(dict(records, **whole).items()):
        yield from run_images(run_id, source)


def screenshot(path):
    from PIL import Image
    image = Image.open(path).convert('RGBA')
    if image.size != (896, 414):
        image = image.resize((896, 414), Image.BOX)
    return image.tobytes(), 896 * 4


def judge(core, paths):
    rows = []
    with tempfile.TemporaryDirectory() as out:
        lib = library(core, out)
        shots = {}
        for folder in paths:
            folder = Path(folder)
            if folder.is_dir():
                for path in sorted(folder.rglob('*')):
                    if path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                        shots.setdefault(path.name, path)
        for run, capture, raw, stride in captures(paths):
            rows.append(dict(run_id=run, capture=capture, **read(lib, raw, stride)))
        for name, path in sorted(shots.items()):
            raw, stride = screenshot(path)
            rows.append(dict(file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             **read(lib, raw, stride)))
    return rows


def key(item):
    source = item['run_id'] if 'run_id' in item else item['file']
    return source, item.get('capture', 0), item['x'], item['y']


def compare(rows, book):
    """Every restart-class reading against the confirmed labels."""
    labels = {key(label): label for label in book['cracks']}
    hashes = {label['file']: label['sha256'] for label in book['cracks'] if 'file' in label}
    read_keys, unlabelled, wrong, images = set(), [], [], set()
    for row in rows:
        source = row['run_id'] if 'run_id' in row else row['file']
        images.add((source, row.get('capture', 0)))
        if 'file' in row and row['file'] in hashes and hashes[row['file']] != row['sha256']:
            wrong.append(dict(file=row['file'], reason='the file differs from its label'))
        for match in row['matches']:
            if not match['restart']:
                continue
            item = (source, row.get('capture', 0), match['x'], match['y'])
            read_keys.add(item)
            label = labels.get(item)
            if label is None:
                unlabelled.append(dict(source=source, capture=item[1], x=item[2], y=item[3],
                                       kind=match['kind'], score=match['score']))
            elif label['kind'] != match['kind']:
                wrong.append(dict(source=source, capture=item[1], x=item[2], y=item[3],
                                  label=label['kind'], read=match['kind']))
    missed = [dict(source=item[0], capture=item[1], x=item[2], y=item[3], kind=label['kind'])
              for item, label in sorted(labels.items())
              if label['kind'] in RESTART_KINDS and (item[0], item[1]) in images and item not in read_keys]
    # A labelled stone-mixed crack stays listed as one (and, above, never ends the level).
    continued = {(row['run_id'] if 'run_id' in row else row['file'], row.get('capture', 0), m['x'], m['y'])
                 for row in rows for m in row['matches'] if m['kind'] == 'cobble' and not m['restart']}
    missed += [dict(source=item[0], capture=item[1], x=item[2], y=item[3], kind=label['kind'])
               for item, label in sorted(labels.items())
               if label['kind'] not in RESTART_KINDS and (item[0], item[1]) in images and item not in continued]
    absent = sorted({item[0] for item in labels if (item[0], item[1]) not in images})
    listed = {}
    for row in rows:
        for match in row['matches']:
            listed[match['kind']] = listed.get(match['kind'], 0) + 1
    return dict(images=len(rows), floor=sum(1 for row in rows if row['state'] == rc.FLOOR_STATE),
                restart_readings=len(read_keys), listed=listed, labels=len(labels),
                unlabelled=unlabelled, wrong=wrong, missed=missed, absent_sources=absent)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--core', required=True)
    parser.add_argument('--labels', default=str(LABELS))
    parser.add_argument('--rows', help='write every reading here (keep it outside the repository)')
    parser.add_argument('paths', nargs='+')
    args = parser.parse_args(argv)
    book = json.loads(Path(args.labels).read_text())
    rows = judge(args.core, args.paths)
    if args.rows:
        Path(args.rows).write_text(json.dumps(rows, ensure_ascii=False) + '\n')
    report = compare(rows, book)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 1 if report['unlabelled'] or report['wrong'] or report['missed'] or report['absent_sources'] else 0


if __name__ == '__main__':
    sys.exit(main())
