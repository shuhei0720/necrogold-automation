"""Summarise returned device runs: one line per run, read from its terminal record.

    python3 tools/device_report.py PATH... [--json]

PATH is a run ZIP (test-126-<run>.zip), a folder holding run ZIPs (searched
recursively, e.g. a returned session folder or runs/test143 of the private
device-data repository) or a terminal record (record-NNNN-terminal.json).

For each run: the result (the shop's outcome;商品確認まで = negative, target or
candidate), the stop reason and stage, restarts and moves, the time from the
start to the first move and to the end, seconds per move while walking, the
time from sending a move to its ACK (the last controller events only), the
captures and discarded captures, whether the phone's state
(controller.environment) and the controller trace were recorded, the build of
the IPA, and the cracked walls a level was left for (wall kind, cell relative
to the player, capture; necroprobe/field_session.py checks the same record
strictly).  Warnings name runs whose build, client revision or native profile
differ from the others, so a mixed return is noticed before it is analysed.

Exit status: 0, or 1 when a run could not be read (it is listed with the reason).
Read untrusted ZIPs with ``python3 -I``.
"""
import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

# python3 -I (used for untrusted ZIPs) leaves this folder off sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_sources  # noqa: E402

REACHED = ('negative', 'target', 'candidate')  # necroprobe/field_session.py
MOVE, RESTART = 4, 3  # NG2_ACTION_* of patches/loopctrl/ngg2/NG2Controller.h
FIELDS = ('run_id', 'path', 'error', 'outcome', 'reason', 'stage', 'reached', 'restarts', 'moves', 'seconds',
          'to_first_move', 'seconds_per_move', 'move_ack_mean', 'move_ack_max', 'captures', 'discarded',
          'build', 'revision', 'profile', 'environment', 'trace', 'whole', 'cracks')
TERMINAL = re.compile(r'(^|/)records/record-\d+-terminal\.json$')
MAX_RECORD = 64 * 1024 * 1024


def seconds(later, earlier):
    if isinstance(later, int) and isinstance(earlier, int) and later >= earlier > 0:
        return (later - earlier) / 1e9
    return None


def whole_run(summary):
    """TEST146: the terminal's list of the run's trace parts, from the controller's creation, in a few words.

    The parts themselves are checked and replayed by tools/replay_trace.py."""
    if not isinstance(summary, dict):
        return None
    if summary.get('complete') is True:
        return '完全(区切り%s件)' % summary.get('parts')
    reasons = [key for key in ('broken', 'failed', 'limit_stop') if summary.get(key) is True]
    if summary.get('failure'):
        reasons.append(str(summary['failure']))
    return '不完全(%s)' % ('・'.join(reasons) or '理由なし')


def cracked_walls(value):
    """The crack reports of a terminal record: a list (TEST164) or the single one of TEST163."""
    value = value if isinstance(value, dict) else {}
    records = value.get('records') if 'records' in value else [value] if value.get('valid') is True else []
    return ['%s(%s,%s)@%s' % tuple(crack.get(key) for key in ('kind', 'x', 'y', 'capture_id'))
            for crack in (records if isinstance(records, list) else []) if isinstance(crack, dict)]


def from_records(row, record, journal):
    payload = record.get('payload') or {}
    controller = payload.get('controller') or {}
    cycle = payload.get('cycle') or {}
    row['run_id'] = row['run_id'] or record.get('run_id')
    row['outcome'] = cycle.get('outcome') or 'none'
    row['reason'] = controller.get('reason_name')
    row['stage'] = (controller.get('stop_detail') or {}).get('stage')
    row['reached'] = row['outcome'] in REACHED
    row['restarts'] = controller.get('restarts')
    row['moves'] = controller.get('moves')
    started, ended = controller.get('started_ns'), controller.get('ended_ns')
    row['seconds'] = seconds(ended, started)
    row['to_first_move'] = seconds(controller.get('first_move_ns'), started)
    walking = seconds(ended, controller.get('walk_started_ns'))
    if walking is not None and controller.get('moves'):
        row['seconds_per_move'] = walking / controller['moves']
    acks = [seconds(e.get('end_ns'), e.get('begin_ns')) for e in controller.get('events') or []
            if isinstance(e, dict) and e.get('kind') == MOVE]
    acks = [value for value in acks if value is not None]
    if acks:
        row['move_ack_mean'] = sum(acks) / len(acks)
        row['move_ack_max'] = max(acks)
    row['captures'] = controller.get('capture_count')
    row['discarded'] = controller.get('discarded_frames')
    environment = controller.get('environment')
    row['environment'] = environment if isinstance(environment, dict) else None
    row['build'] = (row['environment'] or {}).get('bundle_version')
    row['trace'] = isinstance(controller.get('trace'), dict)
    row['whole'] = whole_run(controller.get('trace_parts'))
    row['cracks'] = cracked_walls(controller.get('crack'))
    row['revision'] = journal.get('revision')
    row['profile'] = journal.get('profile')
    return row


def read_run(path):
    """One row for a run ZIP, a run's records ZIP inside a session ZIP, or a terminal record.

    'error' says why a row is incomplete."""
    if not isinstance(path, run_sources.Inner):
        path = Path(path)
    row = dict.fromkeys(FIELDS)
    row['path'] = str(path)
    match = re.search(r'([0-9a-f]{32})', path.name)
    row['run_id'] = match.group(1) if match else None
    try:
        journal = {}
        if path.suffix == '.zip':
            with run_sources.open_zip(path) as archive:
                names = [n for n in archive.namelist() if TERMINAL.search(n)]
                if len(names) != 1:
                    row['error'] = 'no terminal record' if not names else 'more than one terminal record'
                    return row
                if archive.getinfo(names[0]).file_size > MAX_RECORD:
                    row['error'] = 'terminal record larger than %d bytes' % MAX_RECORD
                    return row
                record = json.loads(archive.read(names[0]))
                journals = [n for n in archive.namelist() if n.endswith('/archive-journal.json')]
                if len(journals) == 1:
                    journal = json.loads(archive.read(journals[0]))
        else:
            record = json.loads(path.read_text())
        if not isinstance(record, dict) or record.get('kind') != 'terminal':
            row['error'] = 'not a terminal record'
            return row
        return from_records(row, record, journal if isinstance(journal, dict) else {})
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        row['error'] = '%s: %s' % (type(error).__name__, error)
        return row


def collect(paths):
    """A row for every run under the paths, the runs a returned session holds only as records included."""
    return [read_run(source) for source in run_sources.find(paths)]


def warnings(rows):
    lines = []
    for key, label in (('build', 'IPAのbuild'), ('revision', 'iSH側の版'), ('profile', 'nativeのprofile')):
        values = Counter(row[key] for row in rows if not row.get('error') and row.get(key) is not None)
        if len(values) > 1:
            lines.append('%sが混在: %s' % (label, ', '.join('%s (%d回)' % (value, count)
                                                         for value, count in sorted(values.items()))))
    broken = [row['run_id'] for row in rows if not row.get('error') and (row.get('whole') or '').startswith('不完全')]
    if broken:
        lines.append('制御の記録（全体）が不完全な回がある（配布を止める欠陥）: %s' % ', '.join(map(str, broken)))
    missing = [row['run_id'] for row in rows if not row.get('error') and row.get('environment') is None]
    if missing and len(missing) < len([row for row in rows if not row.get('error')]):
        lines.append('environmentの無い回がある: %s' % ', '.join(str(value) for value in missing))
    return lines


def summary(rows):
    good = [row for row in rows if not row.get('error')]
    return {'runs': len(good), 'reached': sum(1 for row in good if row['reached']),
            'reasons': dict(Counter(row['reason'] for row in good)),
            'restarts': sum(row['restarts'] or 0 for row in good),
            'unreadable': len(rows) - len(good)}


def number(value, digits=1):
    return '-' if value is None else ('%.*f' % (digits, value))


def text(rows):
    out = []
    for row in rows:
        if row.get('error'):
            out.append('%s  読めない: %s (%s)' % (row['run_id'] or '-', row['error'], row['path']))
            continue
        environment = row['environment']
        machine = ('%s %s 発熱=%s 省電力=%s' % (environment.get('machine'), environment.get('os'),
                                             environment.get('thermal_state'), environment.get('low_power'))
                   if environment else 'なし')
        out.append('%s  %s%s  理由=%s 段階=%s  リスタート%s 歩%s  全体%ss 最初の歩%ss 1歩%ss ACK平均%sms 最大%sms  '
                   '取得%s(捨て%s)  build=%s  trace=%s  全体=%s  environment=%s'
                   % (row['run_id'], row['outcome'], '（商品確認）' if row['reached'] else '', row['reason'],
                      row['stage'], row['restarts'], row['moves'], number(row['seconds']),
                      number(row['to_first_move']), number(row['seconds_per_move'], 2),
                      number(None if row['move_ack_mean'] is None else row['move_ack_mean'] * 1000, 0),
                      number(None if row['move_ack_max'] is None else row['move_ack_max'] * 1000, 0),
                      row['captures'], row['discarded'], row['build'] or '-', 'あり' if row['trace'] else 'なし',
                      row['whole'] or 'なし', machine)
                   + ('  割れ目=%s' % ' '.join(row['cracks']) if row['cracks'] else ''))
    total = summary(rows)
    out.append('商品確認まで %d/%d回、リスタート計%d、停止理由 %s%s'
               % (total['reached'], total['runs'], total['restarts'],
                  ', '.join('%s=%d' % item for item in sorted(total['reasons'].items(), key=str)),
                  ('、読めない %d件' % total['unreadable']) if total['unreadable'] else ''))
    out += ['警告: ' + line for line in warnings(rows)]
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('paths', nargs='+', metavar='PATH')
    parser.add_argument('--json', action='store_true', help='print the rows, the summary and the warnings as JSON')
    args = parser.parse_args(argv)
    rows = collect(args.paths)
    if args.json:
        print(json.dumps({'runs': rows, 'summary': summary(rows), 'warnings': warnings(rows)},
                         ensure_ascii=False, indent=1))
    else:
        print(text(rows))
    return 1 if any(row.get('error') for row in rows) else 0


if __name__ == '__main__':
    sys.exit(main())
