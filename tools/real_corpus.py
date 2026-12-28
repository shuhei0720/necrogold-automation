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
baseline core read correctly.  A pair is judged as the controller's step
check judges it at its last look: ``ng2_motion``, and where that leaves the
pair UNKNOWN, ``ng2_motion_settled`` (TEST164, a core that has it).

``chain`` measures a device-confirmed MOVE followed by the next confirmed
MOVE (the before frame follows the settling of earlier inputs, as in
``derive``): it takes the first frame on which the core credits the first
move as the reference and asks whether the next device result is still read
correctly from it.  This assumes the worst case: on the device a newer frame
that arrives before the next command is sent replaces the reference.  It is
a reach measure, not a release gate; it exits 1 only when some next result is
decided and wrong (``lost`` and ``not_credited`` are reported only).

    real_corpus.py chain --core CORE [--baseline-core OTHER] [--report FILE] ZIPDIR...

``scenes`` analyses every saved image of every run with two cores and compares
the whole Scene bytes and the return value, without labels.  It lists each
image that differs and exits 0 whether or not any does; it exits 1 when a
folder yields no image.  Runs and images that cannot be read are named and
counted.

    real_corpus.py scenes --core NEW --baseline-core OLD ZIPDIR...

``covers`` lists, for every run, the saved images that are a playing floor in
every respect except that something lies over the pause button (TEST171: a
notification banner of the phone; ``tools/reference/gold_scan.py, covered_floor``).
Such a run ended because of something outside the game, not because of the
reading.  It exits 0 whether or not any is found, 1 when a folder yields no
image.

    real_corpus.py covers ZIPDIR...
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

# python3 -I (used for untrusted ZIPs) leaves the local dependency folder off
# sys.path; PIL is kept there.
DEPS = Path(__file__).resolve().parents[1] / '.dev' / 'deps'
if DEPS.is_dir() and str(DEPS) not in sys.path:
    sys.path.append(str(DEPS))

TILE_COUNT = 230
SIGNATURE_LENGTH = 23296
MOVE, PAUSE, RESTART = 4, 2, 3
UNKNOWN, MOVED, BLOCKED, DOOR_OPENED, TERRAIN_OPENED, GATE_ENTERED, UNEXPECTED, TWEEN = range(8)
STILL_KINDS = (BLOCKED, DOOR_OPENED, TERRAIN_OPENED)
DIRECTIONS = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}
FLOOR_STATE = 2
TILE_FLOOR, TILE_WALLS = (1,), (2, 3, 4)  # FLOOR; GOLD, STONE, DIRT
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
    if hasattr(lib, 'ng2_motion_settled'):  # TEST164 and later
        lib.ng2_motion_settled.argtypes = lib.ng2_motion.argtypes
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


def run_zips(directory):
    return [path for path in sorted(Path(directory).rglob('*.zip'))
            if RUN_ZIP.search(path.name) and 'campaign' not in path.name]


def load_runs(directories):
    runs = {}
    for directory in directories:
        for path in run_zips(directory):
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


def expect_of(event):
    if event['motion'] == MOVED:
        return {'motion': 'moved', 'dx': event['dx'], 'dy': event['dy']}
    return {'motion': 'still'}


def chain_frames(run, first, nxt):
    """(before, first_frames, next_frames) around two consecutive ACKed moves."""
    saved = run.saved()
    start = {c: run.frame(c)['capture_start_ns'] for c in saved}
    end = {c: run.frame(c)['capture_end_ns'] for c in saved}
    later = [e['begin_ns'] for e in run.events if e.get('begin_ns') and e['begin_ns'] > nxt['begin_ns']]
    limit = min(later) if later else None
    # As in derive: the before frame must not predate the frame on which an
    # earlier input settled, or it spans more than the first move.
    earlier = [e for e in run.events if e.get('begin_ns') and e['begin_ns'] < first['begin_ns']]
    settled = max([e.get('observed_capture_id') or 0 for e in earlier] or [0])
    before = [c for c in saved if c >= settled and end[c] <= first['begin_ns']]
    first_frames = [c for c in saved if start[c] > first['begin_ns'] and end[c] <= nxt['begin_ns']]
    next_frames = [c for c in saved if start[c] > nxt['begin_ns'] and (limit is None or end[c] <= limit)]
    return (before[-1] if before else None), first_frames, next_frames


def chains(runs):
    """Measurable pairs of consecutive ACKed moves, and the count without frames."""
    items, without_frames = [], 0
    for run in sorted(runs.values(), key=lambda r: r.run_id):
        acked = sorted((e for e in run.events
                        if e['kind'] == MOVE and e.get('outcome') == 2 and e.get('begin_ns')),
                       key=lambda e: e['begin_ns'])
        for first, nxt in zip(acked, acked[1:]):
            if first.get('motion') != MOVED or nxt.get('motion') not in (MOVED, BLOCKED, DOOR_OPENED):
                continue
            before, first_frames, next_frames = chain_frames(run, first, nxt)
            if before is None or not first_frames or not next_frames:
                without_frames += 1
                continue
            items.append({'zip_sha256': run.sha256, 'run_id': run.run_id,
                          'first_command': first['id'], 'next_command': nxt['id'],
                          'first_direction': first['direction'], 'first_dx': first['dx'], 'first_dy': first['dy'],
                          'next_direction': nxt['direction'], 'next_expect': expect_of(nxt),
                          'before': before, 'first_frames': first_frames, 'next_frames': next_frames,
                          'device_observed': first.get('observed_capture_id')})
    return items, without_frames


def reading(expect, result):
    """ok, unknown or violation for one motion result against an expect."""
    kind, dx, dy = result
    if expect['motion'] == 'moved':
        if kind == MOVED and (dx, dy) == (expect['dx'], expect['dy']):
            return 'ok'
        return 'unknown' if kind in (UNKNOWN, TWEEN) else 'violation'
    if kind in (MOVED, UNEXPECTED, TWEEN, GATE_ENTERED) or dx or dy:
        return 'violation'
    return 'unknown' if kind == UNKNOWN else 'ok'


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

    def motion(self, sha, before, after, direction, read=None):
        result = Motion()
        if not (read or self.lib.ng2_motion)(C.byref(self.scene(sha, before)), C.byref(self.scene(sha, after)),
                                             direction, C.byref(result)):
            return (UNKNOWN, 0, 0)
        return (result.kind, result.dx, result.dy)

    def last_look(self, sha, before, after, direction):
        """The result of the step check's last look (see the module text)."""
        result = self.motion(sha, before, after, direction)
        settled = getattr(self.lib, 'ng2_motion_settled', None)
        if result[0] == UNKNOWN and settled is not None:
            return self.motion(sha, before, after, direction, settled)
        return result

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
        if label['kind'] == 'tile':
            scene = self.scene(sha, label['capture'])
            if scene.state != FLOOR_STATE:
                return 'excluded', 'state %d' % scene.state
            value = scene.tiles[(label['y'] + 5) * 23 + label['x'] + 11]
            want = TILE_FLOOR if label['expect']['tile'] == 'floor' else TILE_WALLS
            if value in want:
                return 'ok', 'tile=%d' % value
            return ('unknown' if value == 0 else 'violation'), 'tile=%d' % value
        a, b = self.scene(sha, label['before']), self.scene(sha, label['after'])
        if a.state != FLOOR_STATE or b.state != FLOOR_STATE:
            return 'excluded', 'state %d/%d' % (a.state, b.state)
        expect = label['expect']
        if expect['motion'] == 'moved':
            kind, dx, dy = self.last_look(sha, label['before'], label['after'], label['direction'])
            verdict = reading(expect, (kind, dx, dy))
            if verdict == 'ok':
                return 'ok', 'MOVED'
            if verdict == 'unknown':
                return 'unknown', 'kind=%d' % kind
            return 'violation', 'kind=%d dx=%d dy=%d' % (kind, dx, dy)
        directions = [label['direction']] if label.get('direction') else list(DIRECTIONS)
        worst, detail = 'ok', []
        for direction in directions:
            result = self.last_look(sha, label['before'], label['after'], direction)
            detail.append('%d:%d' % (direction, result[0]))
            verdict = reading(expect, result)
            if verdict == 'violation':
                worst = 'violation'
            elif verdict == 'unknown' and worst == 'ok':
                worst = 'unknown'
        return worst, ' '.join(detail)

    def chain(self, item):
        """Return (verdict, detail): kept, wrong, lost, not_credited or unreadable."""
        sha = item['zip_sha256']
        try:
            state = self.scene(sha, item['before']).state
            if state != FLOOR_STATE:
                return 'unreadable', {'before_state': state}
            return self._chain(sha, item)
        except (KeyError, OSError, ValueError) as error:
            return 'unreadable', {'error': str(error)}

    def _chain(self, sha, item):
        moved = {'motion': 'moved', 'dx': item['first_dx'], 'dy': item['first_dy']}
        credited = next((c for c in item['first_frames']
                         if reading(moved, self.motion(sha, item['before'], c, item['first_direction'])) == 'ok'),
                        None)
        if credited is None:
            return 'not_credited', {'credited': None, 'early': False}
        observed = item.get('device_observed')
        detail = {'credited': credited, 'early': observed is not None and credited < observed}
        for capture in item['next_frames']:
            result = self.motion(sha, credited, capture, item['next_direction'])
            if result[0] in (UNKNOWN, TWEEN):
                continue
            detail.update(decided=capture, result=list(result))
            return ('kept' if reading(item['next_expect'], result) == 'ok' else 'wrong'), detail
        return 'lost', detail


def key(label):
    if label['kind'] == 'tile':
        return '%s:tile:%s@%d,%d' % (label['run_id'][:8], label['capture'], label['x'], label['y'])
    return '%s:%s:%s>%s:%s' % (label['run_id'][:8], label['kind'], label.get('before', label.get('capture')),
                               label.get('after', ''), label.get('direction', ''))


def chain_key(item):
    return '%s:chain:%s>%s' % (item['run_id'][:8], item['first_command'], item['next_command'])


def evaluate(core, runs, labels):
    with tempfile.TemporaryDirectory() as temp:
        evaluator = Evaluator(build_core(core, temp), runs)
        return {key(label): evaluator.judge(label) for label in labels}


def evaluate_chains(core, runs, items):
    with tempfile.TemporaryDirectory() as temp:
        evaluator = Evaluator(build_core(core, temp), runs)
        return {chain_key(item): evaluator.chain(item) for item in items}


def chain_summary(results):
    table = {}
    for verdict, _ in results.values():
        table[verdict] = table.get(verdict, 0) + 1
    table['early'] = sum(1 for _, detail in results.values() if detail.get('early'))
    return table


def chain_report(run_count, chain_count, without_frames, current, baseline=None):
    """Return (report, exit code).  Only a decided misreading (wrong) fails."""
    report = {'runs': run_count, 'chains': chain_count, 'without_frames': without_frames,
              'summary': chain_summary(current),
              'not_kept': {k: [v, d] for k, (v, d) in sorted(current.items()) if v != 'kept'}}
    if baseline is not None:
        report['baseline_summary'] = chain_summary(baseline)
        report['lost_from_baseline'] = {k: [baseline[k][0], v, d] for k, (v, d) in sorted(current.items())
                                        if baseline[k][0] == 'kept' and v != 'kept'}
        report['gained_from_baseline'] = {k: [baseline[k][0], v, d] for k, (v, d) in sorted(current.items())
                                          if baseline[k][0] != 'kept' and v == 'kept'}
    return report, (1 if any(v == 'wrong' for v, _ in current.values()) else 0)


SCENE_GROUPS = (('cells', ('tiles',)), ('protected', ('protected_cells',)), ('goods', ('goods',)),
                ('state', ('state', 'restart_label', 'gold_state', 'gold_peak')))


def scene_difference(old, new):
    """None for equal Scene bytes; else what differs, nothing left out.

    ``cells`` and ``protected`` count cells, ``goods`` and ``state`` count
    fields, ``other`` counts the differing bytes of everything else (padding
    too) and ``fields`` names where they are.
    """
    if old == new:
        return None
    report, grouped = {}, set()
    for group, names in SCENE_GROUPS:
        report[group] = 0
        for name in names:
            field = getattr(Scene, name)
            grouped.update(range(field.offset, field.offset + field.size))
            width = 1 if field.size == TILE_COUNT else field.size
            report[group] += sum(old[at:at + width] != new[at:at + width]
                                 for at in range(field.offset, field.offset + field.size, width))
    other = [at for at in range(max(len(old), len(new))) if old[at:at + 1] != new[at:at + 1] and at not in grouped]
    where = {}
    for name, _ in Scene._fields_:
        field = getattr(Scene, name)
        where.update(dict.fromkeys(range(field.offset, field.offset + field.size), name))
    report['other'] = len(other)
    report['fields'] = list(dict.fromkeys(where.get(at, 'padding') for at in other))
    return report


def analyze(lib, raw, stride):
    """(return value, Scene bytes) of one image."""
    scene = Scene()
    returned = lib.ng2_analyze_rgba(C.create_string_buffer(raw, len(raw)), len(raw), stride, C.byref(scene))
    return returned, bytes(scene)


def difference_line(run_id, capture, old, new):
    """The line of one differing image, or None; old and new are results of analyze."""
    if old == new:
        return None
    found = scene_difference(old[1], new[1]) or dict.fromkeys(('cells', 'protected', 'goods', 'state', 'other'), 0)
    line = '%s capture %d: cells %d, protected %d, goods %d, state %d, other bytes %d' % (
        run_id[:8], capture, found['cells'], found['protected'], found['goods'], found['state'], found['other'])
    if found.get('fields'):
        line += ' (%s)' % ', '.join(found['fields'])
    if old[0] != new[0]:
        line += ', return value %d -> %d' % (old[0], new[0])
    return line


def scenes(core, baseline_core, directories):
    """Compare the two cores on every saved image; one run is in memory at a time."""
    seen, images, differing, unreadable, empty = {}, 0, 0, 0, []
    with tempfile.TemporaryDirectory() as new_dir, tempfile.TemporaryDirectory() as old_dir:
        new, old = build_core(core, new_dir), build_core(baseline_core, old_dir)
        for directory in directories:
            read = 0
            for path in run_zips(directory):
                # Whatever a damaged download raises, it is named and counted, never dropped.
                try:
                    run = Run(path)
                except Exception as error:
                    unreadable += 1
                    print('unreadable %s: %s' % (path.name, error))
                    continue
                if run.sha256 not in seen:
                    seen[run.sha256] = 0
                    for capture in sorted(run.images):
                        try:
                            raw, stride = run.rgba(capture)
                        except Exception as error:
                            unreadable += 1
                            print('unreadable %s capture %d: %r' % (path.name, capture, error))
                            continue
                        seen[run.sha256] += 1
                        images += 1
                        line = difference_line(run.run_id, capture, analyze(old, raw, stride),
                                               analyze(new, raw, stride))
                        if line:
                            differing += 1
                            print(line, flush=True)
                read += seen[run.sha256]
            if not read:
                empty.append(directory)
    for directory in empty:
        print('no image was read under %s' % directory)
    print('runs %d, images %d, unreadable %d' % (len(seen), images, unreadable))
    print('differing images: %d' % differing)
    return 1 if empty or not images else 0


def covers(directories):
    """Name the saved images a sheet over the pause button alone left unread."""
    from PIL import Image
    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.append(root)
    from tools.reference import gold_scan
    seen, images, found, unreadable, empty = {}, 0, 0, 0, []
    for directory in directories:
        read = 0
        for path in run_zips(directory):
            try:
                run = Run(path)
            except Exception as error:
                unreadable += 1
                print('unreadable %s: %s' % (path.name, error))
                continue
            if run.sha256 not in seen:
                seen[run.sha256] = 0
                hits = []
                for capture in sorted(run.images):
                    try:
                        with Image.open(io.BytesIO(run.zip.read(run.images[capture]))) as image:
                            covered = gold_scan.covered_floor(image)
                    except Exception as error:
                        unreadable += 1
                        print('unreadable %s capture %d: %r' % (path.name, capture, error))
                        continue
                    seen[run.sha256] += 1
                    images += 1
                    if covered:
                        hits.append(capture)
                if hits:
                    found += len(hits)
                    print('%s covered captures %s (last saved capture %d)'
                          % (run.run_id, ' '.join(map(str, hits)), max(run.images)), flush=True)
            read += seen[run.sha256]
        if not read:
            empty.append(directory)
    for directory in empty:
        print('no image was read under %s' % directory)
    print('runs %d, images %d, unreadable %d' % (len(seen), images, unreadable))
    print('covered images: %d' % found)
    return 1 if empty or not images else 0


def write_report(report, path):
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if path:
        Path(path).write_text(text + '\n', encoding='utf-8')
    print(text)


def summary(results, labels):
    table = {}
    for label in labels:
        verdict = results[key(label)][0]
        expect = label['expect']
        group = '%s/%s' % (label['kind'], expect.get('motion', expect.get('tile', expect.get('candidate'))))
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
    h = sub.add_parser('chain')
    h.add_argument('--core', required=True)
    h.add_argument('--baseline-core')
    h.add_argument('--report')
    h.add_argument('zipdirs', nargs='+')
    s = sub.add_parser('scenes')
    s.add_argument('--core', required=True)
    s.add_argument('--baseline-core', required=True)
    s.add_argument('zipdirs', nargs='+')
    v = sub.add_parser('covers')
    v.add_argument('zipdirs', nargs='+')
    args = parser.parse_args(argv)
    if args.command == 'scenes':
        return scenes(args.core, args.baseline_core, args.zipdirs)
    if args.command == 'covers':
        return covers(args.zipdirs)
    runs = load_runs(args.zipdirs)
    if args.command == 'derive':
        json.dump({'schema': 'necrogold-real-corpus-v1', 'labels': derive(runs)}, sys.stdout, indent=1)
        sys.stdout.write('\n')
        return 0
    if args.command == 'chain':
        items, without_frames = chains(runs)
        current = evaluate_chains(args.core, runs, items)
        baseline = evaluate_chains(args.baseline_core, runs, items) if args.baseline_core else None
        report, code = chain_report(len(runs), len(items), without_frames, current, baseline)
        write_report(report, args.report)
        return code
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
