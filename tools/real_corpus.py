#!/usr/bin/env python3
"""Real-image regression corpus for the native image judgements.

Raw device ZIPs and images stay outside Git.  This tool reads the received
run ZIPs (``test-126-<run>.zip``) from local directories, derives labels
only from facts the device recorded (an ACKed MOVE that the device saw
move or stay, and saved frames with no input between them), and measures a
native core against those labels plus the human labels kept in Git.

Usage::

    real_corpus.py derive ZIPDIR... > labels.json
    real_corpus.py check --labels tests/data/real_corpus_labels.json \
        --core patches/loopctrl/ngg2 [--baseline-core OTHER] ZIPDIR...

``check`` exits 1 when the core reads a confirmed still pair as a move, a
move in the wrong direction or amount, or flips a confirmed label that the
baseline core read correctly.
"""
import argparse
import ctypes as C
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TILE_COUNT = 230
SIGNATURE_LENGTH = 23296
MOVE, PAUSE, RESTART = 4, 2, 3
UNKNOWN, MOVED, BLOCKED, DOOR_OPENED, TERRAIN_OPENED, GATE_ENTERED, UNEXPECTED, TWEEN = range(8)
STILL_KINDS = (BLOCKED, DOOR_OPENED, TERRAIN_OPENED)
DIRECTIONS = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}
FLOOR_STATE = 2
RUN_ZIP = re.compile(r'test-126-([0-9a-f]{32})\.zip$')
AFTER_LIMIT = 3


class Scene(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('state', 'restart_label', 'gold_state', 'gold_peak', 'goods')] + [
        ('tiles', C.c_uint8 * TILE_COUNT), ('protected_cells', C.c_uint8 * TILE_COUNT),
        ('signature', C.c_uint8 * SIGNATURE_LENGTH), ('fingerprint', C.c_uint8 * 48),
        ('beat_valid', C.c_int32), ('beat_remaining', C.c_double),
        ('beat_spacing', C.c_double), ('beat_center', C.c_double)]


class Motion(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('kind', 'dx', 'dy')]


def build_core(core, out_dir):
    """Compile Perception/Navigation/Beat with the product's float profile."""
    core = Path(core)
    objects = []
    for name in ('NG2Perception.c', 'NG2Navigation.c', 'NG2Beat.c'):
        obj = Path(out_dir) / (Path(name).stem + '.o')
        subprocess.run(['cc', '-std=c99', '-O2', '-fno-fast-math', '-ffp-contract=off', '-Wall', '-Wextra',
                        '-Werror', '-pedantic', '-fPIC', '-c', str(core / name), '-o', str(obj)], check=True)
        objects.append(str(obj))
    library = Path(out_dir) / 'corpus_core.so'
    subprocess.run(['cc', '-shared', *objects, '-lm', '-o', str(library)], check=True)
    lib = C.CDLL(str(library))
    lib.ng2_analyze_rgba.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.POINTER(Scene)]
    lib.ng2_motion.argtypes = [C.POINTER(Scene), C.POINTER(Scene), C.c_int32, C.POINTER(Motion)]
    lib.ng2_passage_candidates.argtypes = [C.POINTER(Scene)]
    lib.ng2_passage_candidates.restype = C.c_uint32
    return lib


class Run:
    """One received run ZIP: frame metadata, events and lazily decoded images."""

    def __init__(self, path):
        self.path = Path(path)
        self.run_id = RUN_ZIP.search(self.path.name).group(1)
        raw = self.path.read_bytes()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        self.zip = zipfile.ZipFile(io.BytesIO(raw))
        self.images, self.frames, terminal = {}, {}, None
        for name in self.zip.namelist():
            match = re.search(r'/images/capture-(\d+)\.png$', name)
            if match:
                self.images[int(match.group(1))] = name
            elif re.search(r'/records/record-\d+-frame\.json$', name):
                record = json.loads(self.zip.read(name))
                self.frames[int(record['capture_id'])] = record
            elif re.search(r'/records/record-\d+-terminal\.json$', name):
                terminal = json.loads(self.zip.read(name))
        if terminal is None:
            raise ValueError('%s: no terminal record' % self.path.name)
        self.events = sorted(terminal['payload']['controller']['events'], key=lambda e: e['id'])

    def frame(self, capture):
        return self.frames[capture]['metadata']

    def rgba(self, capture):
        from PIL import Image
        image = Image.open(io.BytesIO(self.zip.read(self.images[capture])))
        raw = image.convert('RGBA').tobytes()
        expected = self.frames[capture].get('raw_sha256')
        if expected and hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('%s capture %d: pixels differ from raw_sha256' % (self.run_id, capture))
        return raw, image.size[0] * 4

    def saved(self):
        return sorted(c for c in self.images if c in self.frames)


def load_runs(directories):
    runs = {}
    for directory in directories:
        for path in sorted(Path(directory).rglob('*.zip')):
            if RUN_ZIP.search(path.name) and 'campaign' not in path.name:
                run = Run(path)
                runs.setdefault(run.sha256, run)
    return runs


def derive(runs):
    """Labels from device facts only.  Each label names its basis."""
    labels = []
    for run in sorted(runs.values(), key=lambda r: r.run_id):
        saved = run.saved()
        begins = [e for e in run.events if e.get('begin_ns')]

        def inputs_between(first, second):
            low, high = run.frame(first)['capture_end_ns'], run.frame(second)['capture_start_ns']
            return [e for e in begins if low < e['begin_ns'] <= high]

        def base(kind, before, after):
            return {'kind': kind, 'zip_sha256': run.sha256, 'run_id': run.run_id,
                    'before': before, 'after': after, 'source': 'device'}

        for index, event in enumerate(run.events):
            if event['kind'] != MOVE or event.get('outcome') != 2 or not event.get('begin_ns'):
                continue
            if event.get('motion') not in (MOVED, BLOCKED, DOOR_OPENED):
                continue
            previous = [e for e in begins if e['begin_ns'] < event['begin_ns']]
            settled = max([e.get('observed_capture_id') or 0 for e in previous] or [0])
            before = [c for c in saved if c >= settled and run.frame(c)['capture_end_ns'] <= event['begin_ns']]
            later = [e for e in begins if e['begin_ns'] > event['begin_ns']]
            limit = later[0]['begin_ns'] if later else None
            after = [c for c in saved if c >= event['observed_capture_id']
                     and (limit is None or run.frame(c)['capture_end_ns'] <= limit)]
            if not before or not after:
                continue
            for capture in after[:AFTER_LIMIT]:
                label = base('motion', before[-1], capture)
                label['command_id'] = event['id']
                label['direction'] = event['direction']
                if event['motion'] == MOVED:
                    label['expect'] = {'motion': 'moved', 'dx': event['dx'], 'dy': event['dy']}
                    label['basis'] = 'device: ACKed MOVE %d confirmed MOVED at %d' % (event['id'], event['observed_capture_id'])
                else:
                    label['expect'] = {'motion': 'still'}
                    label['basis'] = 'device: ACKed MOVE %d confirmed %s at %d' % (
                        event['id'], 'BLOCKED' if event['motion'] == BLOCKED else 'DOOR_OPENED',
                        event['observed_capture_id'])
                labels.append(label)
        for first, second in zip(saved, saved[1:]):
            if inputs_between(first, second):
                continue
            # The camera keeps moving after an input begins.  A still pair
            # starts only at or after the frame the device used to settle the
            # latest earlier input.
            earlier = [e for e in begins if e['begin_ns'] <= run.frame(first)['capture_end_ns']]
            if earlier and (earlier[-1].get('observed_capture_id') or first + 1) > first:
                continue
            label = base('still', first, second)
            label['expect'] = {'motion': 'still'}
            label['basis'] = 'device: no input began between the two saved frames'
            labels.append(label)
    return labels


class Evaluator:
    def __init__(self, lib, runs):
        self.lib, self.runs, self.cache = lib, runs, {}

    def scene(self, sha, capture):
        key = (sha, capture)
        if key not in self.cache:
            raw, stride = self.runs[sha].rgba(capture)
            scene = Scene()
            self.lib.ng2_analyze_rgba(C.create_string_buffer(raw, len(raw)), len(raw), stride, C.byref(scene))
            self.cache[key] = scene
        return self.cache[key]

    def motion(self, sha, before, after, direction):
        result = Motion()
        if not self.lib.ng2_motion(C.byref(self.scene(sha, before)), C.byref(self.scene(sha, after)),
                                   direction, C.byref(result)):
            return (UNKNOWN, 0, 0)
        return (result.kind, result.dx, result.dy)

    def judge(self, label):
        """Return (verdict, detail).  verdicts: ok, unknown, violation, excluded."""
        sha = label['zip_sha256']
        if sha not in self.runs:
            return 'missing', 'zip not supplied'
        if label['kind'] == 'passage':
            scene = self.scene(sha, label['capture'])
            mask = self.lib.ng2_passage_candidates(C.byref(scene))
            want = label['expect']['candidate']
            if bool(mask) == want:
                return 'ok', 'mask=%d' % mask
            return ('unknown' if want else 'violation'), 'mask=%d' % mask
        a, b = self.scene(sha, label['before']), self.scene(sha, label['after'])
        if a.state != FLOOR_STATE or b.state != FLOOR_STATE:
            return 'excluded', 'state %d/%d' % (a.state, b.state)
        expect = label['expect']
        if expect['motion'] == 'moved':
            kind, dx, dy = self.motion(sha, label['before'], label['after'], label['direction'])
            if kind == MOVED and (dx, dy) == (expect['dx'], expect['dy']):
                return 'ok', 'MOVED'
            if kind in (UNKNOWN, TWEEN):
                return 'unknown', 'kind=%d' % kind
            return 'violation', 'kind=%d dx=%d dy=%d' % (kind, dx, dy)
        directions = [label['direction']] if label.get('direction') else list(DIRECTIONS)
        worst, detail = 'ok', []
        for direction in directions:
            kind, dx, dy = self.motion(sha, label['before'], label['after'], direction)
            detail.append('%d:%d' % (direction, kind))
            if kind in (MOVED, UNEXPECTED, TWEEN, GATE_ENTERED) or dx or dy:
                worst = 'violation'
            elif kind == UNKNOWN and worst == 'ok':
                worst = 'unknown'
        return worst, ' '.join(detail)


def key(label):
    return '%s:%s:%s>%s:%s' % (label['run_id'][:8], label['kind'], label.get('before', label.get('capture')),
                               label.get('after', ''), label.get('direction', ''))


def evaluate(core, runs, labels):
    with tempfile.TemporaryDirectory() as temp:
        evaluator = Evaluator(build_core(core, temp), runs)
        return {key(label): evaluator.judge(label) for label in labels}


def summary(results, labels):
    table = {}
    for label in labels:
        verdict = results[key(label)][0]
        group = '%s/%s' % (label['kind'], label['expect'].get('motion', label['expect'].get('candidate')))
        table.setdefault(group, {}).setdefault(verdict, 0)
        table[group][verdict] += 1
    return table


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    d = sub.add_parser('derive')
    d.add_argument('zipdirs', nargs='+')
    c = sub.add_parser('check')
    c.add_argument('--labels', required=True)
    c.add_argument('--core', required=True)
    c.add_argument('--baseline-core')
    c.add_argument('--report')
    c.add_argument('zipdirs', nargs='+')
    args = parser.parse_args(argv)
    runs = load_runs(args.zipdirs)
    if args.command == 'derive':
        json.dump({'schema': 'necrogold-real-corpus-v1', 'labels': derive(runs)}, sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0
    labels = json.loads(Path(args.labels).read_text(encoding='utf-8'))['labels']
    current = evaluate(args.core, runs, labels)
    baseline = evaluate(args.baseline_core, runs, labels) if args.baseline_core else None
    failures = [k for k, (verdict, _) in current.items() if verdict == 'violation']
    flips = []
    if baseline:
        flips = [k for k in current if baseline[k][0] == 'ok' and current[k][0] != 'ok']
    report = {'runs': len(runs), 'labels': len(labels), 'summary': summary(current, labels),
              'violations': {k: current[k][1] for k in failures},
              'flips_from_baseline': {k: [baseline[k][1], current[k][1]] for k in flips}}
    if baseline:
        report['baseline_summary'] = summary(baseline, labels)
        report['gained_from_baseline'] = {k: [baseline[k][1], current[k][1]] for k in current
                                          if baseline[k][0] != 'ok' and current[k][0] == 'ok'}
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if args.report:
        Path(args.report).write_text(text + '\n', encoding='utf-8')
    print(text)
    return 1 if failures or flips else 0


if __name__ == '__main__':
    sys.exit(main())
