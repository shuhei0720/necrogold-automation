#!/usr/bin/env python3
"""Find the first commit at which a test stops passing (bisection over a linear history).

Usage:
  python3 tools/first_bad.py TEST... [--bad REV] [--jobs N] [--out FILE] [--overlay PATH...]
                             [--python PY] [--tool-python PY] [--deps DIR] [--tool-deps DIR]

A TEST is a name tools/regress.py reports: module.Class.method, or module.Class
for a class whose setUpClass fails.  The search for one test starts at the
commit that first wrote "def method(" ("class Class(") in the module's file and
ends at --bad (default HEAD), where the test is expected not to pass.

Each probe checks the commit out in a private worktree and runs, in one
process, the tests of one module whose interval holds that commit, on the
interpreter and package path tools/regress.py gives that side (tests/ on the
iSH target interpreter, patches/loopctrl/ on the tool interpreter), with a
private HOME and TMPDIR and the PYTHON* and NECRO* overrides of the caller
removed.  A test passes at a commit when every outcome is "ok" or "skip".

--overlay PATH puts the working-tree copy of PATH over every probe's checkout:
the question becomes "at which commit does the product make today's test
fail", for a test whose old copy cannot run any more (e.g. a pinned file
count).  Overlay only files whose own dependencies already existed at the
test's first commit; a probe that cannot import them counts as not passing.

A test that does not pass at its first commit is reported as "never passed
here".  Otherwise the result is the commit after the last passing probe; the
history between the two is assumed monotonic (a test that passed, failed and
passed again shows one of its changes).  The result names the commit, its
subject and the plans (docs/plans/*.md) it touched, which is what a person
needs to tell "a later general rule replaced this" from a regression.
"""
import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import regress  # noqa: E402  (the interpreters, groups and outcome collector of the baseline)

GOOD = ('ok', 'skip')


def git(repo, *args):
    return subprocess.run(['git', *args], cwd=str(repo), capture_output=True, text=True, check=True).stdout


def split(test):
    """(module, rest) of a test name: the module is the longest prefix that is a test file."""
    parts = test.split('.')
    for cut in range(len(parts) - 1, 0, -1):
        module = '.'.join(parts[:cut])
        path, role = regress.module_group(module)
        if path is not None:
            return module, parts[cut:], path, role
    raise SystemExit('not a test of this repository: %s' % test)


def start_of(repo, path, rest, bad):
    """The oldest commit (up to bad) whose file defines the method (or the class).

    A method the class inherits from another module is not written in this file:
    the search then starts where the file was added."""
    marker = ('def %s(' % rest[-1]) if len(rest) > 1 else ('class %s(' % rest[0])
    relative = str(Path(path).resolve().relative_to(Path(repo).resolve()))
    found = git(repo, 'log', '--reverse', '--format=%H', '-S', marker, bad, '--', relative).split()
    if not found:
        found = git(repo, 'log', '--reverse', '--format=%H', '--diff-filter=A', bad, '--', relative).split()
    if not found:
        raise SystemExit('no commit up to %s adds %s' % (bad, relative))
    return found[0]


def child(root, out, names):
    """Run the named tests of one commit in this process; write {name: outcome}."""
    sys.path[:0] = [str(root), str(Path(root) / 'tests'), str(Path(root) / 'patches/loopctrl')]
    os.chdir(str(root))
    outcomes = {}
    for name in names:
        result = regress._Outcomes()
        try:
            suite = unittest.defaultTestLoader.loadTestsFromName(name)
        except Exception:  # the test or its module does not exist at this commit
            outcomes[name] = 'absent'
            continue
        suite.run(result)
        seen = [row['outcome'] for row in result.outcomes.values()]
        seen += ['error' for failed, _ in result.errors if not isinstance(failed, unittest.TestCase)]
        if not seen:
            outcomes[name] = 'absent'
        else:
            outcomes[name] = max(seen, key=lambda outcome: regress.RANK.get(outcome, 4))
    Path(out).write_text(json.dumps(outcomes))
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)


class Worktree:
    """A private checkout of the repository; one probe at a time."""

    def __init__(self, repo, place, environment, timeout, overlay=()):
        self.repo, self.place, self.timeout = repo, Path(place), timeout
        self.overlay = [(Path(repo) / path, self.place / path) for path in overlay]
        self.environment = environment
        git(repo, 'worktree', 'add', '--detach', '--force', str(self.place), 'HEAD')

    def probe(self, commit, python, packages, names):
        git(self.place, 'checkout', '--quiet', '--detach', '--force', commit)
        git(self.place, 'clean', '--quiet', '-fdx')
        for source, target in self.overlay:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(source), str(target))
        private = Path(tempfile.mkdtemp(prefix='probe-', dir=str(self.place.parent)))
        out = private / 'outcomes.json'
        (private / 'home').mkdir()
        (private / 'tmp').mkdir()
        env = dict(self.environment, HOME=str(private / 'home'), TMPDIR=str(private / 'tmp'))
        if packages:
            env['PYTHONPATH'] = packages
        try:
            subprocess.run([python, '-B', str(Path(__file__).resolve()), '--child', str(self.place), str(out), *names],
                           cwd=str(self.place), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=self.timeout)
            found = json.loads(out.read_text()) if out.exists() else {}
        except subprocess.TimeoutExpired:
            found = {}
        finally:
            shutil.rmtree(str(private), ignore_errors=True)
        return {name: found.get(name, 'crash') for name in names}

    def close(self):
        subprocess.run(['git', 'worktree', 'remove', '--force', str(self.place)], cwd=str(self.repo),
                       capture_output=True)


def search(worktree, order, index, tests, python, packages, log=print):
    """Bisect every test of one module, sharing the probes; returns {test: result}."""
    known = {}  # (commit, test) -> outcome
    state = {}
    for test, start in tests.items():
        state[test] = {'lo': index[start], 'hi': len(order) - 1, 'checked_lo': False}

    def run(commit):
        names = [test for test, row in state.items()
                 if not row.get('done') and row['lo'] <= index[commit] <= row['hi']
                 and (commit, test) not in known]
        if names:
            found = worktree.probe(commit, python, packages, names)
            for name, outcome in found.items():
                known[(commit, name)] = outcome
            log('  %s  %s' % (commit[:10], ', '.join('%s=%s' % (n.rsplit('.', 1)[-1], o) for n, o in found.items())))

    while True:
        pending = [(test, row) for test, row in state.items() if not row.get('done')]
        if not pending:
            break
        test, row = pending[0]
        if not row['checked_lo']:
            commit = order[row['lo']]
            if (commit, test) not in known:
                run(commit)
            row['checked_lo'] = True
            outcome = known[(commit, test)]
            if outcome not in GOOD:
                row.update(done=True, never=True, outcome=outcome)
            continue
        if not row.get('checked_hi'):
            # --bad is probed, not assumed: one test run alone can pass where
            # its whole module did not (order, shared state, environment).
            commit = order[row['hi']]
            if (commit, test) not in known:
                run(commit)
            row['checked_hi'] = True
            outcome = known[(commit, test)]
            if outcome in GOOD:
                row.update(done=True, passes=True, outcome=outcome)
            continue
        if row['hi'] - row['lo'] <= 1:
            row['done'] = True
            continue
        middle = order[(row['lo'] + row['hi']) // 2]
        if (middle, test) not in known:
            run(middle)
        for name, other in state.items():
            if other.get('done') or not other['checked_lo'] or not other.get('checked_hi') or (middle, name) not in known:
                continue
            if other['lo'] < index[middle] < other['hi']:
                if known[(middle, name)] in GOOD:
                    other['lo'] = index[middle]
                else:
                    other['hi'] = index[middle]
    results = {}
    for test, row in state.items():
        if row.get('never'):
            results[test] = {'never_passed': True, 'start': order[row['lo']], 'outcome': row['outcome']}
        elif row.get('passes'):
            results[test] = {'never_passed': False, 'passes_at_bad': True, 'start': None,
                             'bad': order[row['hi']], 'outcome': row['outcome']}
        else:
            bad = order[row['hi']]
            results[test] = {'never_passed': False, 'start': None, 'last_good': order[row['lo']],
                             'first_bad': bad, 'outcome': known.get((bad, test))}
    return results


def describe(repo, commit):
    subject = git(repo, 'show', '-s', '--format=%h %ad %s', '--date=format:%Y-%m-%d %H:%M', commit).strip()
    files = git(repo, 'show', '--format=', '--name-only', commit).split()
    plans = [name for name in files if name.startswith('docs/plans/')]
    return subject, plans, len(files)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('tests', nargs='+')
    parser.add_argument('--bad', default='HEAD')
    parser.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument('--timeout', type=int, default=1800, help='seconds for one probe')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--overlay', action='append', default=[],
                        help='a repository path whose working-tree copy is put over every probe')
    parser.add_argument('--python')
    parser.add_argument('--tool-python')
    parser.add_argument('--deps')
    parser.add_argument('--tool-deps')
    args = parser.parse_args(argv)
    repo = regress.ROOT
    bad = git(repo, 'rev-parse', args.bad).strip()
    order = git(repo, 'rev-list', '--reverse', '--first-parent', bad).split()
    index = {commit: number for number, commit in enumerate(order)}

    def pinned(given, name, binary):
        return given or (str(regress.DEV / name / 'bin' / binary) if (regress.DEV / name / 'bin' / binary).exists()
                         else sys.executable)
    pythons = {'target': pinned(args.python, 'python', 'python3.9'),
               'tool': pinned(args.tool_python, 'tool-python', 'python3.13')}
    packages = {'target': args.deps or (str(regress.DEV / 'deps') if (regress.DEV / 'deps').is_dir() else None),
                'tool': args.tool_deps or (str(regress.DEV / 'tool-deps') if (regress.DEV / 'tool-deps').is_dir()
                                           else None)}
    modules = {}
    for test in args.tests:
        module, rest, path, role = split(test)
        modules.setdefault((module, role), {})[test] = start_of(repo, path, rest, bad)

    holder = tempfile.mkdtemp(prefix='first-bad-')
    environment = {k: v for k, v in os.environ.items()
                   if not regress.OVERRIDE.match(k) and not k.startswith('PYTHON')}
    shim = Path(holder) / 'ccache-bin'
    shim.mkdir()
    entry = regress.ccache_path(shim)
    if entry:
        environment['PATH'] = entry + os.pathsep + environment.get('PATH', '')
        environment.setdefault('CCACHE_DIR', str(regress.DEV / 'ccache') if regress.DEV.is_dir()
                               else str(Path.home() / '.cache' / 'ccache'))

    def one(item):
        number, ((module, role), tests) = item
        lines = []
        worktree = Worktree(repo, Path(holder) / ('wt-%d' % number), environment, args.timeout, args.overlay)
        try:
            found = search(worktree, order, index, tests, pythons[role], packages[role], log=lines.append)
        finally:
            worktree.close()
        return module, found, lines

    results = {}
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for module, found, lines in pool.map(one, enumerate(sorted(modules.items()))):
                print('%s' % module)
                for line in lines:
                    print(line)
                for test, row in sorted(found.items()):
                    if row['never_passed']:
                        subject, plans, files = describe(repo, row['start'])
                        print('  %s: never passed here (%s at %s)' % (test, row['outcome'], subject))
                    elif row.get('passes_at_bad'):
                        subject, plans, files = describe(repo, row['bad'])
                        print('  %s: passes at the bad commit when run alone (%s at %s); '
                              'run its whole module (tools/regress.py)' % (test, row['outcome'], subject))
                    else:
                        subject, plans, files = describe(repo, row['first_bad'])
                        print('  %s: first not passing at %s (%d files%s)'
                              % (test, subject, files, (', plans ' + ' '.join(plans)) if plans else ''))
                    row.update(subject=subject, plans=plans, files=files)
                    results[test] = row
                sys.stdout.flush()
    finally:
        subprocess.run(['git', 'worktree', 'prune'], cwd=str(repo), capture_output=True)
        shutil.rmtree(holder, ignore_errors=True)
    if args.out:
        args.out.write_text(json.dumps(results, indent=1, ensure_ascii=False) + '\n')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(sys.argv[2], sys.argv[3], sys.argv[4:])
    sys.exit(main())
