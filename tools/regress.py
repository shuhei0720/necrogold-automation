"""Run test modules in parallel and compare every test with a recorded baseline.

Why: many older per-TEST modules no longer pass on the product core (a later
general rule replaced what they pinned) and CI runs only a selected subset.
Comparing "the failing set before and after" by hand is slow and easy to get
wrong.  This tool records the outcome of every test method (and failing
subTest) and reports only what differs from ``tests/baseline.json``:

    NEW      not passing now, passing (or absent) in the baseline  -> exit 1
    FIXED    passing now, not passing in the baseline               -> exit 0
    MISSING  in the baseline but the module/test no longer exists   -> exit 1

Usage (CPython 3.9 is the iSH target and what CI uses; see tools/dev_setup.sh):

    python3 tools/regress.py --python <python3.9>                 # everything
    python3 tools/regress.py --python <python3.9> --since origin/main
    python3 tools/regress.py --python <python3.9> --related patches/loopctrl/ngg2/NG2Ring.c
    python3 tools/regress.py --python <python3.9> tests.test_native_ring117 test_device_ci131
    python3 tools/regress.py --python <python3.9> --update-baseline   # after a reviewed change

A module is ``tests.<name>`` for tests/test_*.py and the bare ``<name>`` for
patches/loopctrl/test_*.py.  Each module runs in its own process with the
repository root, tests/ and patches/loopctrl/ on sys.path.  Fixture overrides
(NECRO*/NG2_TEST* environment variables) are removed, as in CI.  The baseline
is not a skip list: every listed test still runs, and a change in either
direction is reported.  The iPhone, the IPA build and macOS Swift tests are
not covered.
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'tests/baseline.json'
SCHEMA = 'regress-baseline-v1'
GROUPS = (('tests', 'tests.'), ('patches/loopctrl', ''))
OVERRIDE = re.compile(r'^(BASELINE_NAV$|NECRO_TEST|NECRO_NAV|NG2_TEST|NECRO[0-9]+_)')


# ---------------------------------------------------------------- child

class _Outcomes(unittest.TestResult):
    """One outcome per test id; failing subTests are kept by description."""

    def __init__(self):
        super().__init__()
        self.outcomes = {}
        self.texts = []

    def _name(self, test):
        return test.id()

    def _set(self, test, outcome, sub=None):
        row = self.outcomes.setdefault(self._name(test), {'outcome': 'ok', 'subtests': []})
        rank = {'ok': 0, 'skip': 1, 'xfail': 1, 'xpass': 2, 'fail': 3, 'error': 4}
        if rank[outcome] > rank[row['outcome']]:
            row['outcome'] = outcome
        if sub is not None:
            row['subtests'].append(sub)

    def startTest(self, test):
        super().startTest(test)
        self.outcomes.setdefault(self._name(test), {'outcome': 'ok', 'subtests': []})

    def _text(self, test, kind, err, sub=None):
        name = self._name(test) + ('' if sub is None else ' ' + sub)
        self.texts.append('%s: %s\n%s' % (kind.upper(), name, self._exc_info_to_string(err, test)))

    def addError(self, test, err):
        super().addError(test, err)
        self._set(test, 'error')
        self._text(test, 'error', err)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._set(test, 'fail')
        self._text(test, 'fail', err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._set(test, 'skip')

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._set(test, 'xfail')

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._set(test, 'xpass')

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            kind = 'fail' if issubclass(err[0], test.failureException) else 'error'
            self._set(test, kind, subtest._subDescription())
            self._text(test, kind, err, subtest._subDescription())


def child(module, out):
    """Run one module in this process and write its outcomes as JSON."""
    sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'patches/loopctrl')]
    os.chdir(str(ROOT))
    started = time.monotonic()
    result = _Outcomes()
    load_error = None
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(module)
    except Exception as error:  # an import error is a result, not a crash
        load_error = '%s: %s' % (type(error).__name__, error)
        suite = unittest.TestSuite()
    suite.run(result)
    tests = {}
    for name, row in result.outcomes.items():
        # setUpClass/module failures are reported on a synthetic _ErrorHolder.
        tests[name] = {'outcome': row['outcome'], 'subtests': sorted(set(row['subtests']))}
    for failed, _ in result.errors:
        if not isinstance(failed, unittest.TestCase):
            tests.setdefault(str(failed), {'outcome': 'error', 'subtests': []})
    Path(out).write_text(json.dumps({'module': module, 'load_error': load_error, 'tests': tests,
                                     'seconds': round(time.monotonic() - started, 1)}))
    # Tracebacks go next to the outcomes (never into the baseline): they are
    # what a person reads to tell a real regression from an environment gap.
    Path(str(out)[:-len('.json')] + '.failures.txt').write_text('\n'.join(result.texts))


# ---------------------------------------------------------------- parent

def all_modules():
    names = []
    for directory, prefix in GROUPS:
        for path in sorted((ROOT / directory).glob('test_*.py')):
            names.append(prefix + path.stem)
    return names


def module_path(module):
    for directory, prefix in GROUPS:
        if prefix and module.startswith(prefix):
            path = ROOT / directory / (module[len(prefix):] + '.py')
            if path.exists():
                return path
        if not prefix and '.' not in module:
            path = ROOT / directory / (module + '.py')
            if path.exists():
                return path
    return None


_LOCAL = None


def _local_sources():
    """stem -> path for every Python file a test may import from the repository."""
    global _LOCAL
    if _LOCAL is None:
        _LOCAL = {}
        for directory in ('tests', 'patches/loopctrl', 'tools', 'necroprobe'):
            for path in (ROOT / directory).glob('*.py'):
                _LOCAL.setdefault(path.stem, path)
    return _LOCAL


def closure(path, seen=None):
    """The file and every repository Python file it imports, transitively."""
    seen = set() if seen is None else seen
    if path in seen:
        return seen
    seen.add(path)
    text = path.read_text(encoding='utf-8', errors='replace')
    stems = set()
    for match in re.finditer(r'^\s*(?:from\s+([\w.]+)\s+import\s+([\w, ()\n]+)|import\s+([\w., ]+))', text, re.M):
        parts = (match.group(1) or '').split('.') + re.split(r'[,\s()]+', match.group(2) or '') \
            + re.split(r'[.,\s]+', match.group(3) or '')
        stems.update(part for part in parts if part)
    stems.update(re.findall(r"import_module\(\s*['\"](?:[\w.]*\.)?(\w+)['\"]", text))
    for stem in stems:
        target = _local_sources().get(stem)
        if target is not None:
            closure(target, seen)
    return seen


def related(paths):
    """Modules whose import closure mentions one of the changed files."""
    names = {Path(p).name for p in paths}
    stems = {Path(p).stem for p in paths if p.endswith('.py')}
    chosen = []
    for module in all_modules():
        files = closure(module_path(module))
        if any(f.stem in stems for f in files):
            chosen.append(module)
            continue
        text = '\n'.join(f.read_text(encoding='utf-8', errors='replace') for f in files)
        if any(name in text for name in names):
            chosen.append(module)
    return chosen


def changed_since(ref):
    out = subprocess.check_output(['git', 'diff', '--name-only', ref, '--'], cwd=str(ROOT), text=True)
    extra = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], cwd=str(ROOT), text=True)
    return [line for line in (out + extra).splitlines() if line and not line.startswith('docs/')]


def ccache_path(directory):
    """A PATH entry that routes cc/gcc/clang through ccache, or None."""
    tool = shutil.which('ccache')
    if tool is None:
        return None
    for name in ('cc', 'gcc', 'clang'):
        real = shutil.which(name)
        if real:
            # A script, not a symlink: some tests resolve the compiler path and
            # run the result, and a resolved symlink would be ccache itself.
            wrapper = Path(directory) / name
            wrapper.write_text('#!/bin/sh\nexec %s %s "$@"\n' % (shlex.quote(tool), shlex.quote(real)))
            wrapper.chmod(0o755)
    return str(directory)


def run_module(python, module, directory, env, timeout):
    out = Path(directory) / (module + '.json')
    log = Path(directory) / (module + '.log')
    started = time.monotonic()
    try:
        with open(str(log), 'wb') as stream:
            code = subprocess.run([python, '-B', str(Path(__file__).resolve()), '--child', module, str(out)],
                                  cwd=str(ROOT), env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        return {'module': module, 'run': 'timeout', 'tests': {}, 'seconds': round(time.monotonic() - started, 1)}
    if not out.exists():
        return {'module': module, 'run': 'crash(%d)' % code, 'tests': {},
                'seconds': round(time.monotonic() - started, 1)}
    data = json.loads(out.read_text())
    data['run'] = 'load-error' if data.pop('load_error') else 'ran'
    return data


def not_passing(result):
    """The baseline row of one module result, or None when everything passed."""
    tests = {name: row for name, row in result['tests'].items() if row['outcome'] != 'ok'}
    if result['run'] == 'ran' and not tests:
        return None
    return {'run': result['run'], 'tests': {name: tests[name] for name in sorted(tests)}}


def compare(results, baseline, selected):
    new, fixed, missing = [], [], []
    for module in selected:
        result = results.get(module)
        expect = baseline.get(module)
        if result is None:
            continue
        now = not_passing(result)
        if now is None:
            if expect is not None:
                fixed.append((module, 'module passes now'))
            continue
        if expect is None:
            new.append((module, '%s; %d not passing' % (now['run'], len(now['tests']))))
            continue
        if now['run'] != expect['run']:
            (new if now['run'] != 'ran' else fixed).append((module, 'run %s -> %s' % (expect['run'], now['run'])))
        for name, row in now['tests'].items():
            old = expect['tests'].get(name)
            if old is None:
                if expect['run'] == 'ran':
                    new.append((module, '%s: %s' % (name, row['outcome'])))
            elif (row['outcome'], row['subtests']) != (old['outcome'], old['subtests']):
                added = sorted(set(row['subtests']) - set(old['subtests']))
                gone = sorted(set(old['subtests']) - set(row['subtests']))
                if row['outcome'] != old['outcome'] or added:
                    new.append((module, '%s: %s -> %s %s' % (name, old['outcome'], row['outcome'],
                                                              ('+' + '; '.join(added)) if added else '')))
                elif gone:
                    fixed.append((module, '%s: subtests pass now: %s' % (name, '; '.join(gone))))
        for name in expect['tests']:
            if name not in now['tests']:
                if name in result['tests']:
                    fixed.append((module, name))
                elif result['run'] == 'ran':
                    missing.append((module, name))
    for module in baseline:
        if module_path(module) is None:
            missing.append((module, 'module file no longer exists'))
    return new, fixed, missing


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        child(sys.argv[2], sys.argv[3])
        return 0
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('modules', nargs='*', help='modules to run (default: all, or the --since/--related set)')
    parser.add_argument('--python', default=sys.executable, help='the Python to test with (CI/iSH: CPython 3.9)')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    parser.add_argument('--timeout', type=int, default=2400, help='seconds per module')
    parser.add_argument('--since', metavar='REF', help='run modules related to non-doc files changed since REF')
    parser.add_argument('--related', nargs='+', metavar='PATH', help='run modules related to these files')
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--update-baseline', action='store_true',
                        help='rewrite the baseline rows of the modules that ran (notes are kept)')
    parser.add_argument('--out', type=Path, help='keep logs and results in this directory')
    parser.add_argument('--no-ccache', action='store_true', help='do not route compilers through ccache')
    args = parser.parse_args()

    if args.modules:
        selected = list(dict.fromkeys(args.modules))
    elif args.related or args.since:
        paths = list(args.related or []) + (changed_since(args.since) if args.since else [])
        selected = related(paths)
        print('related to %d changed file(s): %d module(s)' % (len(paths), len(selected)), flush=True)
    else:
        selected = all_modules()
    unknown = [module for module in selected if module_path(module) is None]
    if unknown:
        parser.error('unknown module(s): ' + ', '.join(unknown))
    version = subprocess.run([args.python, '-c', 'import sys;print(sys.version.split()[0])'],
                             capture_output=True, text=True, check=True).stdout.strip()
    stored = json.loads(args.baseline.read_text()) if args.baseline.exists() else {'not_passing': {}}
    baseline = stored['not_passing']
    if stored.get('python') and stored['python'] != version.rsplit('.', 1)[0]:
        print('warning: baseline was recorded with Python %s, running %s' % (stored['python'], version), flush=True)

    env = {k: v for k, v in os.environ.items() if not OVERRIDE.match(k)}
    holder = tempfile.TemporaryDirectory(prefix='regress-')
    directory = args.out or Path(holder.name)
    directory.mkdir(parents=True, exist_ok=True)
    if not args.no_ccache:
        shim = Path(holder.name) / 'ccache-bin'
        shim.mkdir()
        entry = ccache_path(shim)
        if entry:
            env['PATH'] = entry + os.pathsep + env.get('PATH', '')
    print('python %s, %d module(s), %d job(s)%s' % (version, len(selected), args.jobs,
          ', ccache' if 'ccache-bin' in env.get('PATH', '') else ''), flush=True)

    started = time.monotonic()
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(run_module, args.python, module, directory, env, args.timeout): module
                   for module in selected}
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            results[result['module']] = result
            bad = not_passing(result)
            if bad is not None or index % 25 == 0 or index == len(selected):
                print('[%3d/%3d] %-52s %s' % (index, len(selected), result['module'],
                      'ok' if bad is None else '%s, %d not passing' % (bad['run'], len(bad['tests']))), flush=True)
    (directory / 'results.json').write_text(json.dumps(results, indent=1, sort_keys=True))

    new, fixed, missing = compare(results, baseline, selected)
    ran = sum(len(r['tests']) for r in results.values())
    bad_modules = sum(1 for r in results.values() if not_passing(r) is not None)
    print('\n%d module(s), %d test(s), %d module(s) not fully passing, %.0fs'
          % (len(results), ran, bad_modules, time.monotonic() - started))
    for title, rows in (('NEW (not in the baseline)', new), ('FIXED (baseline says not passing)', fixed),
                        ('MISSING (in the baseline, gone now)', missing)):
        if rows:
            print('\n%s: %d' % (title, len(rows)))
            for module, text in rows:
                print('  %s  %s' % (module, text))
    if args.update_baseline:
        for module in selected:
            row = not_passing(results[module])
            note = (baseline.get(module) or {}).get('note')
            if row is None:
                baseline.pop(module, None)
            else:
                if note:
                    row['note'] = note
                baseline[module] = row
        for module in [m for m in baseline if module_path(m) is None]:
            del baseline[module]
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=str(ROOT), text=True).strip()
        payload = {'schema': SCHEMA, 'python': version.rsplit('.', 1)[0], 'recorded_at_commit': commit,
                   'not_passing': {m: baseline[m] for m in sorted(baseline)}}
        args.baseline.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
        print('\nbaseline updated: %d module(s) not fully passing' % len(baseline))
        return 0
    if not new and not missing:
        print('\nno difference from the baseline' if not fixed else '\nonly improvements; update the baseline')
    return 1 if new or missing else 0


if __name__ == '__main__':
    sys.exit(main())
