#!/usr/bin/env python3
"""Keep the device ZIPs the user returns in the private data repository.

Raw device recordings never go into this (public) repository.  They are kept
in a separate private repository (shuhei0720/necrogold-device-data, approved by
the user on 2026-12-12 JST) so that a new development session can run the
real-image corpus and the replay of every received run again without asking
the user to upload old files.  This tool is the only writer of that store:

    device_data.py add --test 143 --build 5025 [--note TEXT] FILE.zip|FOLDER...   # received files
    device_data.py verify                                    # re-hash everything
    device_data.py list                                      # one line per run

``--test`` is the number of the receipt in docs/device-tests/README.md
(「TEST143受領」) and ``--build`` the build the iPhone ran.  ``--data DIR`` names
the checkout of the data repository; the default is the ``NECROGOLD_DATA``
environment variable, then ``../necrogold-device-data``.

Layout of the store::

    runs/test143/test-126-<run id>.zip        a run ZIP, bytes exactly as received
    campaigns/test143/<campaign id>-r<N>.json the campaign-index.json of a campaign ZIP
    sessions/test143/session-<id>.zip         the session ZIP of a returned folder (sh run.sh), as received
    index.json                                what is stored, with SHA-256 and a short summary
    README.md                                 the same as a table (generated)

A returned folder (runtime/return/<session>/ of ``sh run.sh``) is given as the
folder: its run ZIPs are stored as runs and its session ZIP (the session
record, the console text, the campaign indexes and the records of the other
runs) as it is.  A campaign ZIP holds its index and a copy of its last run ZIP.  The copy is
stored as a run only when that run was not received on its own; when it was,
the two must be byte-identical.  ``add`` is idempotent, and refuses a run id
that is already stored with different bytes.

After ``add``: commit and push the data repository, then use
``tools/real_corpus.py check ... <data>/runs`` and
``tools/device_report.py <data>/runs/test143`` on the stored files.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'necrogold-device-data-v1'
# An uploaded file can arrive with a prefix and without its extension.
RUN_NAME = re.compile(r'(?:^|[^0-9a-z])test-126-([0-9a-f]{32})(?:\.zip)?$')
CAMPAIGN_NAME = re.compile(r'(?:^|[^0-9a-z])test-126-campaign-([0-9a-f]{32})-r(\d+)(?:\.zip)?$')
LAST_RUN = re.compile(r'^last-run/test-126-([0-9a-f]{32})\.zip$')
SESSION_NAME = re.compile(r'(?:^|[^0-9a-z])session-([0-9]{8}T[0-9]{6}Z(?:-[0-9]{1,3})?)(?:\.zip)?$')
SESSION_SCHEMA = 'necrogold-field-session-v1'
# GitHub refuses a file over 100 MiB; a TEST146 run ZIP also holds its trace parts.
MAX_ZIP = 95 * 1024 * 1024
JST = datetime.timezone(datetime.timedelta(hours=9))


class DataError(ValueError):
    pass


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def data_directory(value=None):
    chosen = value or os.environ.get('NECROGOLD_DATA') or str(ROOT.parent / 'necrogold-device-data')
    path = Path(chosen)
    if not path.is_dir():
        raise DataError('no data directory: %s (clone the private data repository or pass --data)' % path)
    resolved, public = path.resolve(), ROOT.resolve()
    if resolved == public or public in resolved.parents:
        raise DataError('%s is inside this public repository; raw device data goes only to the private '
                        'data repository (shuhei0720/necrogold-device-data)' % path)
    return path


def test_name(value):
    match = re.fullmatch(r'(?:test)?(\d{3})', str(value).strip().lower())
    if not match:
        raise DataError('--test takes a three digit TEST number, for example 143')
    return 'test' + match.group(1)


def open_zip(raw, label):
    if len(raw) > MAX_ZIP:
        raise DataError('%s: larger than %d bytes' % (label, MAX_ZIP))
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
        bad = archive.testzip()
    except zipfile.BadZipFile as error:
        raise DataError('%s: not a ZIP (%s)' % (label, error))
    if bad is not None:
        raise DataError('%s: CRC failure in %s' % (label, bad))
    return archive


def run_summary(raw, run_id, label):
    """Facts read from one run ZIP; raises when it is not a complete run ZIP."""
    archive = open_zip(raw, label)
    names = archive.namelist()
    terminals = [n for n in names if re.search(r'/records/record-\d+-terminal\.json$', n)]
    sessions = [n for n in names if re.search(r'/records/record-\d+-session\.json$', n)]
    if len(terminals) != 1 or len(sessions) != 1:
        raise DataError('%s: expected one session and one terminal record' % label)
    session = json.loads(archive.read(sessions[0]))
    if session.get('run_id') != run_id:
        raise DataError('%s: the session record names run %s' % (label, session.get('run_id')))
    payload = json.loads(archive.read(terminals[0])).get('payload') or {}
    controller = payload.get('controller') or {}
    cycle = payload.get('cycle') or {}
    provenance = session.get('provenance') or {}
    campaign = provenance.get('continuous_campaign') or {}
    return {
        'images': sum(1 for n in names if re.search(r'/images/capture-\d+\.png$', n)),
        'captures': controller.get('capture_count'),
        'reason': controller.get('reason_name'),
        'inputs': controller.get('inputs'), 'moves': controller.get('moves'),
        'restarts': controller.get('restarts'), 'goods': controller.get('goods'),
        'completed_shops': cycle.get('completed_shops'),
        'trace': bool(controller.get('trace')),
        'campaign_root': campaign.get('root_id'), 'campaign_index': campaign.get('index'),
        'started_ns': provenance.get('accepted_started_ns'),
    }


def load_index(data):
    path = data / 'index.json'
    if not path.exists():
        return {'schema': SCHEMA, 'tests': {}, 'runs': {}, 'campaigns': {}, 'sessions': {}}
    index = json.loads(path.read_text())
    if index.get('schema') != SCHEMA:
        raise DataError('%s is not a %s file' % (path, SCHEMA))
    index.setdefault('sessions', {})
    return index


def readme(index):
    lines = ['# necrogold device data (private)', '',
             'Device test ZIPs received from the iPhone for shuhei0720/necrogold-automation.',
             'Raw recordings: this repository must stay private.  Written only by',
             '`tools/device_data.py` of necrogold-automation; do not edit by hand.', '']
    for test in sorted(index['tests']):
        row = index['tests'][test]
        lines += ['## %s (received %s%s)' % (test.upper(), row.get('received', '?'),
                  ', device build %s' % row['build'] if row.get('build') else ''), '']
        if row.get('note'):
            lines += [row['note'], '']
        lines += ['| run | campaign / index | reason | moves | restarts | goods | images | trace | bytes |',
                  '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
        runs = [(run_id, r) for run_id, r in index['runs'].items() if r['test'] == test]
        for run_id, r in sorted(runs, key=lambda item: (item[1].get('started_ns') or 0, item[0])):
            lines.append('| %s | %s / %s | %s | %s | %s | %s | %s | %s | %d |' % (
                run_id[:8], (r.get('campaign_root') or '')[:8], r.get('campaign_index'), r.get('reason'),
                r.get('moves'), r.get('restarts'), r.get('goods'), r.get('images'),
                'yes' if r.get('trace') else 'no', r['bytes']))
        lines.append('')
        sessions = sorted((name, r) for name, r in index.get('sessions', {}).items() if r['test'] == test)
        for name, r in sessions:
            lines.append('- session %s: closed by %s, %d run(s), build %s' % (
                name, r.get('closed_by'), len(r.get('runs') or []), (r.get('client') or {}).get('build')))
        if sessions:
            lines.append('')
    return '\n'.join(lines)


def save_index(data, index):
    index['runs'] = {k: index['runs'][k] for k in sorted(index['runs'])}
    index['campaigns'] = {k: index['campaigns'][k] for k in sorted(index['campaigns'])}
    index['sessions'] = {k: index['sessions'][k] for k in sorted(index.get('sessions', {}))}
    index['tests'] = {k: index['tests'][k] for k in sorted(index['tests'])}
    (data / 'index.json').write_text(json.dumps(index, indent=1, ensure_ascii=False, sort_keys=True) + '\n')
    (data / 'README.md').write_text(readme(index))


def store_run(writes, index, test, run_id, raw, origin, report):
    digest = sha256(raw)
    known = index['runs'].get(run_id)
    if known is not None:
        if known['sha256'] != digest:
            raise DataError('run %s is already stored with other bytes (%s, now %s from %s)'
                            % (run_id, known['sha256'][:12], digest[:12], origin))
        report.append('same   run %s (%s)' % (run_id[:8], origin))
        return
    summary = run_summary(raw, run_id, origin)
    relative = 'runs/%s/test-126-%s.zip' % (test, run_id)
    writes[relative] = raw
    index['runs'][run_id] = dict(summary, test=test, file=relative, sha256=digest, bytes=len(raw), origin=origin)
    report.append('stored run %s %s' % (run_id[:8], relative))


def store_session(writes, index, test, name, raw, label, report):
    """A session ZIP of a returned folder, stored whole with what its record says."""
    archive = open_zip(raw, label)
    if 'session.json' not in archive.namelist():
        raise DataError('%s: a session ZIP holds session.json' % label)
    record = json.loads(archive.read('session.json'))
    if type(record) is not dict or record.get('schema') != SESSION_SCHEMA or record.get('session') != name:
        raise DataError('%s: session.json is not the %s record of session %s' % (label, SESSION_SCHEMA, name))
    runs = {}
    for execution in record.get('executions') or []:
        for campaign in execution.get('campaigns') or []:
            for run in campaign.get('runs') or []:
                runs[run.get('run_id')] = {'run_id': run.get('run_id'), 'outcome': run.get('outcome'),
                                           'returned': run.get('returned')}
    relative = 'sessions/%s/session-%s.zip' % (test, name)
    row = {'test': test, 'file': relative, 'sha256': sha256(raw), 'bytes': len(raw), 'client': record.get('client'),
           'closed_by': record.get('closed_by'), 'runs': list(runs.values())}
    known = index['sessions'].get(name)
    if known is not None:
        if known['sha256'] != row['sha256']:
            raise DataError('session %s is already stored with other bytes' % name)
        report.append('same   session %s' % name)
        return
    writes[relative] = raw
    index['sessions'][name] = row
    report.append('stored session %s %s' % (name, relative))


RECEIVED_LIST = ROOT / 'necroprobe' / 'received.json'


def add(data, test, files, note=None, received=None, build=None, received_list=None):
    """Store received files; returns the report lines.

    Every file is checked first; nothing is written when one is refused.
    """
    index = load_index(data)
    report = []
    writes = {}
    pending = []  # campaign ZIPs wait until every separately received run is stored
    expanded = []
    for path in map(Path, files):
        # a returned folder: every file directly in it
        expanded += sorted(item for item in path.iterdir() if item.is_file()) if path.is_dir() else [path]
    for path in expanded:
        raw = path.read_bytes()
        campaign = CAMPAIGN_NAME.search(path.name)
        run = RUN_NAME.search(path.name)
        session = SESSION_NAME.search(path.name)
        if session:
            store_session(writes, index, test, session.group(1), raw, path.name, report)
        elif campaign:
            pending.append((path, raw, campaign.group(1), int(campaign.group(2))))
        elif run:
            store_run(writes, index, test, run.group(1), raw, 'run ZIP ' + sha256(raw)[:12], report)
        else:
            raise DataError('%s: neither test-126-<run>.zip, test-126-campaign-<id>-r<N>.zip nor session-<id>.zip'
                            % path.name)
    for path, raw, campaign_id, revision in pending:
        archive = open_zip(raw, path.name)
        names = archive.namelist()
        inner = [n for n in names if LAST_RUN.match(n)]
        if 'campaign-index.json' not in names or len(inner) > 1 or len(names) != 1 + len(inner):
            raise DataError('%s: expected campaign-index.json and at most one last-run ZIP' % path.name)
        body = archive.read('campaign-index.json')
        listing = json.loads(body)
        if listing.get('campaign_id') != campaign_id or listing.get('revision') != revision:
            raise DataError('%s: the index names another campaign or revision' % path.name)
        last = None
        if inner:
            last = LAST_RUN.match(inner[0]).group(1)
            store_run(writes, index, test, last, archive.read(inner[0]),
                      'last run of campaign ZIP ' + sha256(raw)[:12], report)
        key = '%s-r%d' % (campaign_id, revision)
        relative = 'campaigns/%s/%s.json' % (test, key)
        row = {'test': test, 'file': relative, 'sha256': sha256(body), 'zip_sha256': sha256(raw),
               'zip_bytes': len(raw), 'last_run': last, 'state': listing.get('state'),
               'stop_reason': listing.get('stop_reason'),
               'runs': [{'run_id': r.get('run_id'), 'index': r.get('index'), 'outcome': r.get('outcome'),
                         'controller_reason': r.get('controller_reason'), 'moves': r.get('moves'),
                         'restarts': r.get('restarts')} for r in listing.get('runs') or []]}
        known = index['campaigns'].get(key)
        if known is not None and known != row:
            raise DataError('campaign %s is already stored with other content' % key)
        writes[relative] = body
        index['campaigns'][key] = row
        report.append('%s campaign %s (%d run(s) listed)' % ('same  ' if known else 'stored', key, len(row['runs'])))
    for relative, body in writes.items():
        target = data / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    entry = index['tests'].setdefault(test, {})
    entry.setdefault('received', received or datetime.datetime.now(JST).strftime('%Y-%m-%d'))
    if received:
        entry['received'] = received
    if note:
        entry['note'] = note
    if build is not None:
        entry['build'] = int(build)
    save_index(data, index)
    if build is not None and received_list is not None:
        # The iSH session removes the folders of received builds (user, 2026-12-13):
        # the shipped list only moves forward, and only from a stored receipt.
        listed = Path(received_list)
        current = json.loads(listed.read_text())
        if int(build) > current['through_build']:
            current['through_build'] = int(build)
            listed.write_text(json.dumps(current, indent=1) + '\n')
            report.append('received list: through build %d (%s); commit it with the next release' % (int(build), listed))
    return report


def verify(data):
    """Every stored file against the index; returns the list of problems."""
    index = load_index(data)
    problems = []
    listed = set()
    for kind in ('runs', 'campaigns', 'sessions'):
        for key, row in index[kind].items():
            listed.add(row['file'])
            path = data / row['file']
            if not path.is_file():
                problems.append('%s: missing' % row['file'])
            elif sha256(path.read_bytes()) != row['sha256']:
                problems.append('%s: bytes differ from the index' % row['file'])
            elif kind == 'runs':
                try:
                    run_summary(path.read_bytes(), key, row['file'])
                except DataError as error:
                    problems.append(str(error))
    for folder in ('runs', 'campaigns', 'sessions'):
        for path in sorted((data / folder).rglob('*')) if (data / folder).is_dir() else []:
            if path.is_file() and path.relative_to(data).as_posix() not in listed:
                problems.append('%s: not in the index' % path.relative_to(data).as_posix())
    if (data / 'README.md').exists() and (data / 'README.md').read_text() != readme(index):
        problems.append('README.md: differs from the index')
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', help='checkout of the private data repository')
    sub = parser.add_subparsers(dest='command', required=True)
    adder = sub.add_parser('add')
    adder.add_argument('--test', required=True)
    adder.add_argument('--build', type=int, help='the build the iPhone ran, for example 5025')
    adder.add_argument('--note', help='what the user reported with these files')
    adder.add_argument('--received', help='YYYY-MM-DD (JST); default: today')
    adder.add_argument('files', nargs='+')
    sub.add_parser('verify')
    sub.add_parser('list')
    args = parser.parse_args(argv)
    try:
        data = data_directory(args.data)
        if args.command == 'add':
            for line in add(data, test_name(args.test), args.files, args.note, args.received, args.build,
                            received_list=RECEIVED_LIST):
                print(line)
            print('index and README updated; commit and push the data repository')
            return 0
        if args.command == 'verify':
            problems = verify(data)
            for line in problems:
                print(line)
            index = load_index(data)
            print('%d run(s), %d campaign index(es), %d problem(s)'
                  % (len(index['runs']), len(index['campaigns']), len(problems)))
            return 1 if problems else 0
        index = load_index(data)
        for run_id, row in sorted(index['runs'].items(), key=lambda item: (item[1]['test'], item[1].get('started_ns') or 0)):
            print('%s %s reason=%s moves=%s restarts=%s goods=%s images=%s trace=%s %s' % (
                row['test'], run_id, row.get('reason'), row.get('moves'), row.get('restarts'), row.get('goods'),
                row.get('images'), 'yes' if row.get('trace') else 'no', row['file']))
        return 0
    except DataError as error:
        print('device_data: %s' % error, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
