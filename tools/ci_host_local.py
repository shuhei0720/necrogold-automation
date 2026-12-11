"""Run the unittest steps of the CI host job on this checkout before a build.

The test131-host job of .github/workflows/test131-log-retention.yml runs
several ``-m unittest`` steps with CPython 3.9 and the retained-client
runner patches/loopctrl/run_test131_python39.py.  This tool reads those
steps from the workflow and runs each one here with the given Python, the
same modules in the same order, so a step that would fail in CI fails here
first.  The upstream source, the IPA build and the iPhone are not covered.

Usage:
    PYTHONPATH=<Pillow for 3.9> python3 tools/ci_host_local.py --python <python3.9>
"""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/test131-log-retention.yml'
RUNNER = 'patches/loopctrl/run_test131_python39.py'


def host_steps(text):
    """[(step name, [unittest names])] of the test131-host job, in order."""
    job = text.split('\n  test131-host:\n', 1)[1].split('\n  test131-build:\n', 1)[0]
    steps = []
    for block in job.split('\n      - name: ')[1:]:
        name = block.split('\n', 1)[0]
        if '-m unittest' not in block:
            continue
        body = block.split('-m unittest', 1)[1]
        names = re.findall(r'^\s+(tests\.[\w.]+) \\$', body, re.M)
        if not names:
            raise ValueError('no unittest names found in step: ' + name)
        steps.append((name, names))
    if not steps or RUNNER not in job:
        raise ValueError('the host job no longer has the expected unittest steps')
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--python', default=sys.executable, help='the Python to test with (CI: CPython 3.9)')
    args = parser.parse_args()
    env = {k: v for k, v in os.environ.items() if not re.match(r'NECRO\d+_', k) and not k.startswith('NG2_TEST')}
    version = subprocess.run([args.python, '-c', 'import sys;print(sys.version.split()[0])'],
                             capture_output=True, text=True, check=True).stdout.strip()
    print('python', version, flush=True)
    failed = []
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='ci-host-local-') as output:
        runs = [('Retained-log client runner', [args.python, RUNNER, str(ROOT), output])]
        runs += [(name, [args.python, '-B', '-m', 'unittest', *names])
                 for name, names in host_steps(WORKFLOW.read_text(encoding='utf-8'))]
        for name, command in runs:
            begin = time.monotonic()
            proc = subprocess.run(command, cwd=str(ROOT), env=env, capture_output=True, text=True)
            tail = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or ['']
            ok = proc.returncode == 0
            print('%s  %4.0fs  %s  (%s)' % ('PASS' if ok else 'FAIL', time.monotonic() - begin, name, tail[0]),
                  flush=True)
            if not ok:
                failed.append(name)
                print('\n'.join(line for line in (proc.stderr + proc.stdout).splitlines()
                                if line.startswith(('FAIL:', 'ERROR:')) or 'Error' in line)[-4000:], flush=True)
    print('total %.0fs, %d failed' % (time.monotonic() - started, len(failed)), flush=True)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
