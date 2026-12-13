#!/usr/bin/env python3
"""The goods judgement of a core against the labelled received goods images (TEST147).

    python3 tools/goods_corpus.py --core patches/loopctrl/ngg2 [--baseline-core DIR] ZIPDIR...

Each image of ``tests/data/goods_view_labels.json`` (received run ZIPs and
phone screenshots, found under the given folders) is read by the core's image judgement and then by
its goods judgement (NG2Ring, the app's options: target only, fast, the
Scene). A violation is a negative (no target) where the label says the target
is there or the row is not fully visible (a shop always holds 3 items), and a screenshot with
the target that is not judged candidate or target: the automation would restart past a
target it had not seen. The report also counts the images labelled fully
visible without the target that the core leaves undecided (the stops TEST147
removes). Every saved capture that the image judgement (of either core) reads
as goods must have a label, so the shop images of each new receipt are labelled
before the next change is judged. Exit 1 on a violation, on a new negative where
the label is not fully visible without the target, on an image that cannot be
found, or on an unlabelled goods image. The baseline
core comes with the ring kernel of its own source tree. Images stay in the private store.
"""
import argparse
import ctypes as C
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tests'), str(ROOT)]
import real_corpus as rc  # noqa: E402
import test_native_ring094 as ring  # noqa: E402

LABELS = ROOT / 'tests/data/goods_view_labels.json'
OUTCOMES = {0: 'unknown', 1: 'candidate', 2: 'target', 3: 'negative'}


def kernel_of(core):
    """The ring kernel of the same source tree as ``core`` (``<tree>/patches/loopctrl/ngg2``)."""
    kernel = Path(core).resolve().parents[2] / 'tools/ring_native'
    return kernel if (kernel / 'observe.c').is_file() else ROOT / 'tools/ring_native'


def ring_library(core, out_dir):
    path = Path(out_dir) / 'goods_ring.so'
    kernel = kernel_of(core)
    subprocess.run(['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-frounding-math', '-shared',
                    '-fPIC', str(Path(core) / 'NG2Ring.c'),
                    *[str(kernel / name) for name in ('observe.c', 'icon.c', 'word.c')],
                    '-lm', '-o', str(path)], check=True)
    lib = C.CDLL(str(path))
    lib.ng2_ring_assess_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.POINTER(ring.Options),
                                         C.POINTER(ring.Result)]
    lib.ng2_ring_assess_rgba.restype = C.c_int
    return lib


def screenshot_rgba(path, label):
    from PIL import Image
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != label['sha256']:
        raise ValueError('%s: the file differs from its label' % path)
    image = Image.open(io.BytesIO(raw)).convert('RGBA').resize((896, 414), Image.BOX)
    return image.tobytes(), 896 * 4


def goods_seen(perception, runs):
    """Every saved capture of the runs that the image judgement reads as goods (partly or fully)."""
    seen = set()
    for run in runs.values():
        for capture in run.saved():
            raw, stride = run.rgba(capture)
            scene = rc.Scene()
            perception.ng2_analyze_rgba(C.create_string_buffer(raw, len(raw)), len(raw), stride, C.byref(scene))
            if scene.goods:
                seen.add((run.run_id, capture))
    return seen


def judge(core, runs, labels, shots):
    """Each label's outcome, and the captures read as goods (the label set must cover them)."""
    with tempfile.TemporaryDirectory(prefix='goods-corpus-') as directory:
        perception = rc.build_core(Path(core), directory)
        lib = ring_library(Path(core), directory)
        seen = goods_seen(perception, runs)
        out = []
        for label in labels:
            if 'file' in label:
                path = shots.get(Path(label['file']).name)
                if path is None:
                    out.append(dict(label, outcome='missing'))
                    continue
                raw, stride = screenshot_rgba(path, label)
            else:
                run = runs.get(label['run_id'])
                if run is None or label['capture'] not in run.images:
                    out.append(dict(label, outcome='missing'))
                    continue
                raw, stride = run.rgba(label['capture'])
            pixels = C.create_string_buffer(raw, len(raw))
            scene = rc.Scene()
            perception.ng2_analyze_rgba(pixels, len(raw), stride, C.byref(scene))
            now, cancelled = ring.Clock(lambda _c: 100), ring.Cancelled(lambda _c: 0)
            options = ring.Options(abi=1, size=C.sizeof(ring.Options), mode=2, deadline_ns=10 ** 12, now_ns=now,
                                   cancelled=cancelled, scene=C.addressof(scene), fast=1)
            result = ring.Result()
            status = lib.ng2_ring_assess_rgba(pixels, len(raw), stride, C.byref(options), C.byref(result))
            out.append(dict(label, scene_goods=scene.goods, status=status,
                            outcome=OUTCOMES.get(result.outcome, str(result.outcome)) if status == 0 else 'error'))
        return out, seen


def name(row):
    return row['file'] if 'file' in row else (row['test'], row['run_id'][:8], row['capture'])


def violated(row):
    if 'file' in row and row['target']:
        return row['outcome'] not in ('candidate', 'target')
    return row['outcome'] == 'negative' and (row['target'] or not row['full'])


def summary(rows):
    count = lambda test: sum(1 for row in rows if test(row))  # noqa: E731
    violations = [row for row in rows if violated(row)]
    return dict(images=len(rows), missing=count(lambda r: r['outcome'] == 'missing'),
                negative=count(lambda r: r['outcome'] == 'negative'),
                candidate_or_target=count(lambda r: r['outcome'] in ('candidate', 'target')),
                undecided_full_without_target=count(lambda r: r['full'] and not r['target']
                                                    and r['outcome'] in ('unknown', 'error')),
                violations=[name(r) for r in violations])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--core', required=True)
    parser.add_argument('--baseline-core')
    parser.add_argument('--labels', default=str(LABELS))
    parser.add_argument('--rows', help='write each image\'s outcome here (keep it outside the repository)')
    parser.add_argument('zipdirs', nargs='+')
    args = parser.parse_args(argv)
    book = json.loads(Path(args.labels).read_text())
    labels = book['labels'] + book.get('screenshots', [])
    runs, shots = {}, {}
    for folder in args.zipdirs:
        for path in sorted(Path(folder).rglob('*.png')):
            shots.setdefault(path.name, path)
        for path in sorted(Path(folder).rglob('test-126-*.zip')):
            try:
                run = rc.Run(path)
            except (ValueError, KeyError):
                continue
            runs.setdefault(run.run_id, run)
    labelled = {(label['run_id'], label['capture']) for label in labels if 'run_id' in label}
    rows, seen = judge(args.core, runs, labels, shots)
    report = dict(current=summary(rows))
    if args.baseline_core:
        base, base_seen = judge(args.baseline_core, runs, labels, shots)
        seen |= base_seen
        report['baseline'] = summary(base)
        report['new_negatives'] = [name(r) for r, b in zip(rows, base)
                                   if r['outcome'] == 'negative' and b['outcome'] != 'negative']
        report['changed'] = [(name(r), b['outcome'], r['outcome'])
                             for r, b in zip(rows, base) if r['outcome'] != b['outcome']]
    report['unlabelled'] = sorted((run_id[:8], capture) for run_id, capture in seen - labelled)
    failed = bool(report['current']['violations'] or report['current']['missing'] or report['unlabelled'])
    if args.baseline_core:
        failed = failed or any(not (r.get('full') and not r['target']) for r, b in zip(rows, base)
                               if r['outcome'] == 'negative' and b['outcome'] != 'negative')
    if args.rows:
        Path(args.rows).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
