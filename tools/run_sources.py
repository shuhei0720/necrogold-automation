"""The received runs under given paths, the runs a returned session holds only as records included.

A returned folder of ``sh run.sh`` (necroprobe/field_session.py) holds the
last run of each campaign whole (``test-126-<id>.zip``) and every other run
as ``runs/test-126-<id>.records.zip`` inside ``session-<id>.zip``: the same
members without the images, except the pictures the cracked-wall judgements
were made on.  device_report, replay_trace and crack_corpus read both.
Nothing is extracted to disk; a nested ZIP is read into memory under a cap.
"""
import io
from pathlib import Path
import re
import zipfile

MAX_INNER = 256 * 1024 * 1024
INNER = re.compile(r'^runs/test-126-[0-9a-f]{32}\.records\.zip$')
SESSION = re.compile(r'^session-.*\.zip$')


class Inner:
    """A run's records ZIP inside a session ZIP."""

    def __init__(self, outer, member):
        self.outer, self.member = Path(outer), member
        self.name = member.rsplit('/', 1)[-1]
        self.suffix = '.zip'

    def __str__(self):
        return '%s!%s' % (self.outer, self.member)

    def key(self):
        return (str(self.outer.resolve()), self.member)

    def read(self):
        with zipfile.ZipFile(str(self.outer)) as archive:
            item = archive.getinfo(self.member)
            if item.file_size > MAX_INNER:
                raise ValueError('%s is larger than %d bytes' % (self, MAX_INNER))
            return archive.read(item)


def inner_runs(session):
    """The records ZIPs of the runs a session ZIP holds (none if it cannot be read)."""
    try:
        with zipfile.ZipFile(str(session)) as archive:
            return [Inner(session, name) for name in sorted(archive.namelist()) if INNER.match(name)]
    except (OSError, zipfile.BadZipFile):
        return []


def session_files(paths):
    """Every session ZIP under the paths, each once."""
    found = []
    for path in map(Path, paths):
        found += sorted(path.rglob('session-*.zip')) if path.is_dir() else [path] if SESSION.match(path.name) else []
    return sorted({str(path.resolve()): path for path in found}.values())


def find(paths):
    """Every run ZIP, terminal record and records ZIP of a session under the paths, each once."""
    found = []
    for path in map(Path, paths):
        if path.is_dir():
            found += sorted(path.rglob('test-126-*.zip')) + sorted(path.rglob('record-*-terminal.json'))
            for session in sorted(path.rglob('session-*.zip')):
                found += inner_runs(session)
        elif SESSION.match(path.name):
            found += inner_runs(path)
        else:
            found.append(path)
    unique, seen = [], set()
    for source in found:
        key = source.key() if isinstance(source, Inner) else str(source.resolve())
        if key not in seen:
            seen.add(key)
            unique.append(source)
    return unique


def open_zip(source):
    """A ZipFile of a run ZIP path or of an Inner records ZIP."""
    if isinstance(source, Inner):
        return zipfile.ZipFile(io.BytesIO(source.read()))
    return zipfile.ZipFile(str(source))
