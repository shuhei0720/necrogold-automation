"""Run test modules in parallel: every test passes, and none has gone.

The rule is one sentence: every test of every module passes.  A failure, an
error, a skip and an expected failure are all "not passing", and none can be
recorded as accepted.  ``tests/baseline.json`` holds only the list of tests, so
that a test that was removed, renamed or never loaded shows up as well:

    FAILED     a test (or a whole module) that did not pass
    INVENTORY  the module's set of tests changed (added, removed or renamed)
    MISSING    a module of the baseline has no file any more
    UNLISTED   a module file has no row in the baseline
    UNSTEADY   not passing in the full run, passing alone, not a listed timed test
    INTERPRETER  a side ran on another interpreter than the baseline was recorded with

Any of these (INTERPRETER only with --strict) makes the exit status 1.  A
changed set of tests is recorded with --update-baseline in the same commit,
where the diff of the baseline shows it to the reviewer.

Usage (see tools/dev_setup.sh for the interpreters):

    python3 tools/regress.py                          # everything
    python3 tools/regress.py --since origin/main      # modules related to changed files
    python3 tools/regress.py --related patches/loopctrl/ngg2/NG2Ring.c
    python3 tools/regress.py tests.test_native_ring117 test_perception_build
    python3 tools/regress.py --update-baseline        # after a reviewed change

A module is ``tests.<name>`` for tests/test_*.py and the bare ``<name>`` for
patches/loopctrl/test_*.py.  tests/ runs on the iSH target interpreter (CPython
3.9, --python); patches/loopctrl/ holds tests of the build tooling and runs on
the tool interpreter (--tool-python, 3.10 or newer).  tools/dev_setup.sh pins
both, each with its own Pillow, under .dev/; the baseline names the exact
interpreters it was recorded with ("CPython 3.9.25, Pillow 11.3.0"), a strict
run on anything else fails, and the baseline takes another interpreter only
when every module of that side is recorded again (--accept-interpreter).  Each
module runs in its own process with the repository root, tests/ and
patches/loopctrl/ on sys.path, and with its own empty HOME and TMPDIR: some
modules take the client's lock file, keep a compiled engine under ~/.necroprobe
or write evidence to a fixed name in the temporary directory, and with shared
directories two modules (or two users) fail each other.  Fixture overrides
(NECRO*/NG2_TEST* environment variables) and the caller's PYTHON* variables are
removed, as in CI.
The iPhone, the IPA build and the macOS Swift tests are not covered.

A few tests measure real time (a 0.75 s budget against a 0.4 s sleep) and can
fail while every core is busy.  A module that does not pass is therefore run
once more alone; what still fails is FAILED.  What passes
alone is forgiven (FLAKY, reported) only for the tests the baseline lists
under "timed" with the reason; for any other test it is UNSTEADY and fails
the run, because a test that depends on what runs beside it hides regressions.

CI splits the run over several machines and compares once:

    python3 tools/regress.py --shard 2/4 --results-only out/2
    python3 tools/regress.py --compare out/1 out/2 out/3 out/4 --strict
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

# REGRESS_ROOT points the tool at another checkout of this repository.
ROOT = Path(os.environ.get('REGRESS_ROOT') or Path(__file__).resolve().parents[1]).resolve()
BASELINE = ROOT / 'tests/baseline.json'
DEV = ROOT / '.dev'
SCHEMA = 'regress-baseline-v4'
RESULTS = 'regress-results-v2'
# directory, module prefix, interpreter role
GROUPS = (('tests', 'tests.', 'target'), ('patches/loopctrl', '', 'tool'))
OVERRIDE = re.compile(r'^(BASELINE_NAV$|NECRO_TEST|NECRO_NAV|NG2_TEST|NECRO[0-9]+_)')
RANK = {'ok': 0, 'skip': 1, 'xfail': 1, 'xpass': 2, 'fail': 3, 'error': 4}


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
        if RANK[outcome] > RANK[row['outcome']]:
            row['outcome'] = outcome
        if sub is not None:
            row['subtests'].append(sub)

    def _text(self, test, kind, err, sub=None):
        name = self._name(test) + ('' if sub is None else ' ' + sub)
        self.texts.append('%s: %s\n%s' % (kind.upper(), name, self._exc_info_to_string(err, test)))

    def startTest(self, test):
        super().startTest(test)
        self.outcomes.setdefault(self._name(test), {'outcome': 'ok', 'subtests': []})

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
    # Tracebacks go next to the outcomes (never into the baseline): they are
    # what a person reads to tell a real regression from an environment gap.
    Path(str(out)[:-len('.json')] + '.failures.txt').write_text('\n'.join(result.texts))
    Path(out).write_text(json.dumps({'module': module, 'load_error': load_error, 'tests': tests,
                                     'seconds': round(time.monotonic() - started, 1)}))
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)  # a test that leaves a thread behind must not hold the run


# ---------------------------------------------------------------- modules

def all_modules():
    names = []
    for directory, prefix, _ in GROUPS:
        for path in sorted((ROOT / directory).glob('test_*.py')):
            names.append(prefix + path.stem)
    return names


def module_group(module):
    """(path, role) of a module name, or (None, None)."""
    for directory, prefix, role in GROUPS:
        if prefix and module.startswith(prefix):
            path = ROOT / directory / (module[len(prefix):] + '.py')
        elif not prefix and '.' not in module:
            path = ROOT / directory / (module + '.py')
        else:
            continue
        if path.exists():
            return path, role
    return None, None


def module_path(module):
    return module_group(module)[0]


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


# ---------------------------------------------------------------- running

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


IDENTITY = (
    'import platform, sys\n'
    'try:\n'
    '    import PIL\n'
    '    pillow = "Pillow " + PIL.__version__\n'
    'except Exception:\n'
    '    pillow = "no Pillow"\n'
    'print("%s %d.%d.%d, %s" % ((platform.python_implementation(),) + tuple(sys.version_info[:3]) + (pillow,)))\n')


def interpreter_identity(python, env, directory):
    """What decides a result besides the sources, e.g. "CPython 3.9.25, Pillow 11.3.0"."""
    return subprocess.run([python, '-B', '-c', IDENTITY], capture_output=True, text=True, check=True,
                          env=env, cwd=str(directory)).stdout.strip()


def other_interpreters(stored, python, selected):
    """Sides of the selection that ran on another interpreter than the baseline's: [(role, used, recorded)]."""
    rows = []
    for role in sorted(python):
        recorded = stored.get('python', {}).get(role)
        if recorded and recorded != python[role] and any(module_group(module)[1] == role for module in selected):
            rows.append((role, python[role], recorded))
    return rows


def timed_tests(stored):
    """The closed list of tests that may fail while the machine is busy: {test id: reason}."""
    timed = stored.get('timed', {})
    if type(timed) is not dict or any(type(key) is not str or type(value) is not str or not value.strip()
                                      for key, value in timed.items()):
        raise ValueError('"timed" maps a test id to the reason it depends on real time')
    return timed


def run_module(python, module, directory, env, timeout):
    out = Path(directory) / (module + '.json')
    log = Path(directory) / (module + '.log')
    home = Path(directory) / 'home' / module
    temporary = Path(directory) / 'tmp' / module
    # A kept --out holds the files of the last run: a child that dies before
    # writing must not be read as that run's result.
    for old in (out, log, Path(str(out)[:-len('.json')] + '.failures.txt')):
        if old.exists():
            old.unlink()
    for private in (home, temporary):
        shutil.rmtree(str(private), ignore_errors=True)
        private.mkdir(parents=True)
    env = dict(env, HOME=str(home), TMPDIR=str(temporary), REGRESS_ROOT=str(ROOT))
    started = time.monotonic()
    try:
        with open(str(log), 'wb') as stream:
            code = subprocess.run([python, '-B', str(Path(__file__).resolve()), '--child', module, str(out)],
                                  cwd=str(ROOT), env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        return {'module': module, 'run': 'timeout', 'tests': {}, 'seconds': round(time.monotonic() - started, 1)}
    finally:
        for private in (home, temporary):
            shutil.rmtree(str(private), ignore_errors=True)
    if code != 0 or not out.exists():
        return {'module': module, 'run': 'crash(%d)' % code, 'tests': {},
                'seconds': round(time.monotonic() - started, 1)}
    data = json.loads(out.read_text())
    data['run'] = 'load-error' if data.pop('load_error') else 'ran'
    return data


# ---------------------------------------------------------------- baseline

def ids_digest(tests):
    return hashlib.sha256('\n'.join(sorted(tests)).encode()).hexdigest()[:12]


def row_of(result):
    """The baseline row of one module result: its list of tests."""
    return {'tests': len(result['tests']), 'ids': ids_digest(result['tests'])}


def not_passing(result):
    """Every reason why this module does not pass, as text that begins with the test id."""
    rows = [] if result['run'] == 'ran' else ['run: %s' % result['run']]
    for name, row in sorted(result['tests'].items()):
        if row['outcome'] != 'ok':
            rows.append(' '.join(['%s: %s' % (name, row['outcome'])] + row['subtests']))
    return rows


def compare(results, modules):
    """What does not pass, and the modules whose set of tests is not the recorded one."""
    failed, inventory = [], []
    for module in sorted(results):
        result, expect = results[module], modules.get(module)
        failed += [(module, text) for text in not_passing(result)]
        if expect is not None and result['run'] == 'ran' and ids_digest(result['tests']) != expect.get('ids'):
            inventory.append((module, 'tests %s -> %d' % (expect.get('tests'), len(result['tests']))))
    return failed, inventory


def execute(selected, args, stored):
    """Run the selected modules; returns ({module: result}, interpreters, flaky, unsteady, directory, holder)."""
    def pinned(given, name, binary):
        return given or (str(DEV / name / 'bin' / binary) if (DEV / name / 'bin' / binary).exists()
                         else sys.executable)

    pythons = {'target': pinned(args.python, 'python', 'python3.9'),
               'tool': pinned(args.tool_python, 'tool-python', 'python3.13')}
    packages = {'target': args.deps or (str(DEV / 'deps') if (DEV / 'deps').is_dir() else None),
                'tool': args.tool_deps or (str(DEV / 'tool-deps') if (DEV / 'tool-deps').is_dir() else None)}

    base_env = {k: v for k, v in os.environ.items() if not OVERRIDE.match(k)}
    holder = None
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        directory = args.out.resolve()
    else:
        holder = tempfile.TemporaryDirectory(prefix='regress-')
        directory = Path(holder.name)
    cached = False
    if not args.no_ccache:
        shim = Path(tempfile.mkdtemp(prefix='ccache-bin-', dir=str(directory)))
        entry = ccache_path(shim)
        if entry:
            base_env['PATH'] = entry + os.pathsep + base_env.get('PATH', '')
            # Named here because every module gets its own HOME.
            base_env.setdefault('CCACHE_DIR', str(DEV / 'ccache') if DEV.is_dir()
                                else str(Path.home() / '.cache' / 'ccache'))
            cached = True
    envs = {}
    for role in pythons:
        # Each side sees only its own packages: a binary wheel is built for one interpreter.
        # The caller's PYTHON* variables (PYTHONWARNINGS, PYTHONOPTIMIZE, ...) change how a test runs and
        # CI has none: only the PYTHONPATH of the side's own packages is given.
        envs[role] = {key: value for key, value in base_env.items() if not key.startswith('PYTHON')}
        if packages[role]:
            envs[role]['PYTHONPATH'] = packages[role]
    versions = {role: interpreter_identity(pythons[role], envs[role], directory) for role in pythons}
    print('tests/ on %s; patches/loopctrl/ on %s; %d module(s), %d job(s)%s'
          % (versions['target'], versions['tool'], len(selected), args.jobs, ', ccache' if cached else ''),
          flush=True)

    started = time.monotonic()
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {}
        for module in selected:
            role = module_group(module)[1]
            futures[pool.submit(run_module, pythons[role], module, directory, envs[role], args.timeout)] = module
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            results[result['module']] = result
            bad = not_passing(result)
            if bad or index % 25 == 0 or index == len(selected):
                print('[%3d/%3d] %-52s %s' % (index, len(selected), result['module'],
                      '%s, %d not passing' % (result['run'], len(bad)) if bad else 'ok'), flush=True)
    flaky, unsteady = {}, {}
    timed = timed_tests(stored)
    for module in sorted(results) if not args.no_retry else ():
        first = set(not_passing(results[module]))
        if not first:
            continue
        for name in (module + '.json', module + '.log', module + '.failures.txt'):
            if (directory / name).exists():
                (directory / name).replace(directory / ('first-run.' + name))
        role = module_group(module)[1]
        again = run_module(pythons[role], module, directory, envs[role], args.timeout)
        second = set(not_passing(again))
        if second < first:  # something passes alone and nothing else stopped passing
            alone = sorted(first - second)
            forgiven = [text for text in alone if text.split(': ', 1)[0] in timed]
            if forgiven:
                flaky[module] = forgiven
            if len(forgiven) < len(alone):
                unsteady[module] = [text for text in alone if text not in forgiven]
            results[module] = again
        print('[  alone  ] %-52s %s' % (module, 'passes alone: %d' % len(first - second) if second < first
                                         else 'the same alone'), flush=True)
    (directory / 'results.json').write_text(json.dumps(
        {'schema': RESULTS, 'python': versions, 'seconds': round(time.monotonic() - started),
         'modules': results, 'flaky': flaky, 'unsteady': unsteady}, indent=1, sort_keys=True))
    return results, versions, flaky, unsteady, directory, holder


def show_tracebacks(failed, directories, limit=600):
    """Print what a person needs to judge each FAILED row: its traceback, or the end of the log.

    A CI run may be readable only through its job log, so this goes to stdout.
    """
    printed = 0
    for module in sorted({module for module, _ in failed}):
        names = [text.split(': ', 1)[0] for owner, text in failed if owner == module]
        found = [Path(directory) / (module + suffix) for directory in directories
                 for suffix in ('.failures.txt', '.log') if (Path(directory) / (module + suffix)).exists()]
        blocks = []
        for path in found:
            text = path.read_text(encoding='utf-8', errors='replace')
            if path.name.endswith('.failures.txt'):
                for block in re.split(r'(?m)^(?=(?:FAIL|ERROR): )', text):
                    head = block.split('\n', 1)[0]
                    if any(name != 'run' and name in head for name in names):
                        blocks.append(block.rstrip('\n').split('\n')[:60])
            elif 'run' in names:
                blocks.append(['end of %s:' % path.name] + text.rstrip('\n').split('\n')[-40:])
        for lines in blocks:
            if printed >= limit:
                print('  ... more tracebacks are in the result files')
                return
            print('\n--- %s' % module)
            print('\n'.join('  ' + line for line in lines))
            printed += len(lines)


def gather(directories):
    """The results of earlier --results-only runs, each module exactly once."""
    results, python, flaky, unsteady = {}, {}, {}, {}
    for directory in directories:
        data = json.loads((Path(directory) / 'results.json').read_text())
        if data.get('schema') != RESULTS:
            raise SystemExit('%s/results.json is not a %s file' % (directory, RESULTS))
        for role, value in data['python'].items():
            if python.setdefault(role, value) != value:
                raise SystemExit('the results were made with different %s interpreters' % role)
        for module, result in data['modules'].items():
            if module in results:
                raise SystemExit('module %s is in more than one result set' % module)
            results[module] = result
        flaky.update(data['flaky'])
        unsteady.update(data['unsteady'])
    return results, python, flaky, unsteady


def main():
    # A background shell job starts with SIGINT ignored, and every process it
    # starts inherits that: the tests that send Ctrl-C to their own children fail.
    if signal.getsignal(signal.SIGINT) == signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        child(sys.argv[2], sys.argv[3])
        return 0
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('modules', nargs='*', help='modules to run (default: all, or the --since/--related set)')
    parser.add_argument('--python', help='interpreter for tests/ (the iSH target, CPython 3.9); '
                        'default .dev/python/bin/python3.9 when tools/dev_setup.sh made it')
    parser.add_argument('--tool-python', help='interpreter for patches/loopctrl/ (3.10 or newer); default '
                        '.dev/tool-python/bin/python3.13 when tools/dev_setup.sh made it, else this one')
    parser.add_argument('--deps', help='directory put on PYTHONPATH for tests/ (Pillow); default .dev/deps')
    parser.add_argument('--tool-deps', help='the same for patches/loopctrl/; default .dev/tool-deps')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    parser.add_argument('--timeout', type=int, default=2400, help='seconds per module')
    parser.add_argument('--since', metavar='REF', help='run modules related to non-doc files changed since REF')
    parser.add_argument('--related', nargs='+', metavar='PATH', help='run modules related to these files')
    parser.add_argument('--shard', metavar='I/N', help='run the I-th of N parts of the selection (1-based)')
    parser.add_argument('--results-only', action='store_true',
                        help='run and keep the results in --out without comparing (one part of a split run)')
    parser.add_argument('--compare', nargs='+', type=Path, metavar='DIR',
                        help='do not run: compare the results kept in these directories with the baseline; '
                        'every module file must have a result')
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--update-baseline', action='store_true',
                        help='record the set of tests of the modules that ran; every one of them must pass')
    parser.add_argument('--accept-interpreter', action='store_true',
                        help='with --update-baseline: record a side on another interpreter than before; '
                        'every module of that side must be in the run')
    parser.add_argument('--strict', action='store_true', help='another interpreter than the recorded one fails (CI)')
    parser.add_argument('--out', type=Path, help='keep logs, outcomes and tracebacks in this directory')
    parser.add_argument('--no-ccache', action='store_true', help='do not route compilers through ccache')
    parser.add_argument('--no-retry', action='store_true',
                        help='do not run a module that does not pass once more alone')
    args = parser.parse_args()

    if args.compare and (args.modules or args.related or args.since or args.shard or args.results_only):
        parser.error('--compare takes only result directories')
    if args.results_only and (not args.out or args.update_baseline):
        parser.error('--results-only needs --out and does not update the baseline')
    stored = json.loads(args.baseline.read_text()) if args.baseline.exists() else {}
    if stored and stored.get('schema') != SCHEMA:
        parser.error('%s is not a %s file' % (args.baseline, SCHEMA))
    try:
        timed = timed_tests(stored)
    except ValueError as error:
        parser.error('%s: %s' % (args.baseline, error))
    modules = stored.get('modules', {})
    files = set(all_modules())

    started = time.monotonic()
    holder = None
    if args.compare:
        results, python, flaky, unsteady = gather(args.compare)
        selected = sorted(results)
        whole = True
        places = list(args.compare)
    else:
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
        whole = set(selected) == files
        if args.shard:
            match = re.fullmatch(r'([1-9][0-9]*)/([1-9][0-9]*)', args.shard)
            if not match or int(match.group(1)) > int(match.group(2)):
                parser.error('--shard is I/N with 1 <= I <= N')
            selected = sorted(selected)[int(match.group(1)) - 1::int(match.group(2))]
            whole = False
        results, python, flaky, unsteady, directory, holder = execute(selected, args, stored)
        places = [directory]
    ran = sum(len(r['tests']) for r in results.values())
    passing = sum(1 for r in results.values() for value in r['tests'].values() if value['outcome'] == 'ok')
    print('\n%d module(s), %d test(s), %d passing, %d module(s) not fully passing, %.0fs'
          % (len(results), ran, passing, sum(1 for r in results.values() if not_passing(r)),
             time.monotonic() - started))
    for title, rows in (('FLAKY (a timed test not passing while the machine was busy, passing alone)', flaky),
                        ('UNSTEADY (not passing in the full run, passing alone, not listed as timed)', unsteady)):
        if rows:
            print('\n%s: %d' % (title, sum(len(texts) for texts in rows.values())))
            for module in sorted(rows):
                for text in rows[module]:
                    print('  %s  %s' % (module, text))
    if args.results_only:
        print('results kept in %s' % args.out)
        return 0

    failed, inventory = compare(results, modules)
    for test in sorted(timed):
        module = test.rsplit('.', 2)[0]
        if module in results and results[module]['run'] == 'ran' and test not in results[module]['tests']:
            inventory.append((module, 'timed test %s is not in the module' % test))
    interpreters = other_interpreters(stored, python, selected)
    if interpreters:
        print('\nINTERPRETER (not the one the baseline was recorded with): %d' % len(interpreters))
        for role, used, recorded in interpreters:
            print('  %s  %s (baseline: %s)' % (role, used, recorded))
    missing = sorted(module for module in modules if module not in files)
    unlisted = sorted(module for module in files if module not in modules)
    # A split run that lost a part must not look like a whole run that passed.
    not_run = sorted(files - set(results)) if args.compare else []
    stale = sorted(set(results) - files)

    if args.update_baseline:
        if args.compare and (not_run or stale):
            parser.error('the result sets do not cover the module files exactly')
        for role, used, recorded in interpreters:
            rest = sorted(module for module in files if module_group(module)[1] == role and module not in results)
            if not args.accept_interpreter or rest:
                parser.error('the %s side of the baseline was recorded with %s and this run used %s: run '
                             'sh tools/dev_setup.sh, or record every module of that side again with '
                             '--accept-interpreter%s'
                             % (role, recorded, used, (' (not in this run: %d)' % len(rest)) if rest else ''))
        if failed or unsteady:
            print('\nnothing recorded: every test has to pass, also beside the others. A test that measures '
                  'real time is listed under "timed" in the baseline with the reason.')
            for module, text in failed:
                print('  %s  %s' % (module, text))
            return 1
        for module in selected:
            modules[module] = row_of(results[module])
        for module in missing:
            del modules[module]
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=str(ROOT), text=True).strip()
        recorded = dict(stored.get('python', {}))
        for role, value in python.items():
            if any(module_group(m)[1] == role for m in selected):
                recorded[role] = value
        payload = {'schema': SCHEMA, 'recorded_at_commit': commit, 'python': recorded}
        if timed:
            payload['timed'] = timed
        payload['modules'] = {m: modules[m] for m in sorted(modules)}
        args.baseline.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
        total = sum(row['tests'] for row in modules.values())
        left = sorted(module for module in files if module not in modules)
        print('\nbaseline updated: %d module(s), %d test(s)%s'
              % (len(modules), total, ('; still unlisted: ' + ', '.join(left)) if left else ''))
        return 0

    for title, rows in (('FAILED', failed),
                        ('INVENTORY (the set of tests changed)', inventory),
                        ('MISSING (in the baseline, no file)', [(m, '') for m in missing]),
                        ('UNLISTED (no baseline row)', [(m, '') for m in unlisted]),
                        ('NOT RUN (a module file without a result)', [(m, '') for m in not_run]),
                        ('STALE (a result without a module file)', [(m, '') for m in stale])):
        if rows:
            print('\n%s: %d' % (title, len(rows)))
            for module, text in rows:
                print('  %s  %s' % (module, text))
    show_tracebacks(failed, places)
    wrong = bool(failed or inventory or missing or unlisted or not_run or stale or unsteady
                 or (interpreters and args.strict))
    if not wrong:
        print('\nno difference from the baseline' + ('' if whole else ' in the modules that ran'))
    elif not (failed or missing or not_run or stale or unsteady or interpreters):
        print('\nrecord the reviewed change with --update-baseline')
    del holder
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
