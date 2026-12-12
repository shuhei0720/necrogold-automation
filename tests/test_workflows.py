"""Properties every GitHub workflow of this repository keeps.

- Jobs run only on the standard public runners `ubuntu-latest` and `macos-26`
  (AGENTS: no paid services or large runners).
- No step or job may fail without failing the run (`continue-on-error: true`).
- Every action is pinned to a full commit SHA, or is a workflow of this
  repository (`./.github/workflows/...`).
- Every checkout leaves no credentials in the work tree
  (`persist-credentials: false`).

The files are read line by line (no YAML library on the test interpreter);
the rules below rely only on the keys being written one per line, as GitHub
workflows are.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / '.github' / 'workflows'
RUNNERS = ('ubuntu-latest', 'macos-26')
PINNED = re.compile(r'^[\w.-]+/[\w./-]+@[0-9a-f]{40}$')


def indent(line):
    return len(line) - len(line.lstrip(' '))


def value(line):
    """The value after the first colon, without a trailing comment or quotes."""
    text = line.split(':', 1)[1].split(' #', 1)[0].strip()
    return text.strip('\'"')


def problems(text):
    """The rule each line breaks, as (line number, message)."""
    lines = text.split('\n')
    found = []
    for number, line in enumerate(lines, 1):
        body = line.strip()
        if body.startswith('#'):
            continue
        key = body[2:] if body.startswith('- ') else body
        if key.startswith('runs-on:') and value(key) not in RUNNERS:
            found.append((number, 'runner %s is not one of %s' % (value(key), ', '.join(RUNNERS))))
        if key.startswith('continue-on-error:') and value(key).lower() != 'false':
            found.append((number, 'continue-on-error is %s' % value(key)))
        if key.startswith('uses:'):
            action = value(key)
            if not (action.startswith('./.github/workflows/') or PINNED.match(action)):
                found.append((number, 'action %s is not pinned to a commit' % action))
            if action.startswith('actions/checkout@'):
                # The step is every following line indented deeper than its dash.
                dash = indent(line) if body.startswith('- ') else indent(line) - 2
                step = []
                for after in lines[number:]:
                    if after.strip() and indent(after) <= dash:
                        break
                    step.append(after.strip())
                if 'persist-credentials: false' not in step:
                    found.append((number, 'checkout keeps its credentials'))
    return found


GOOD = """jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          fetch-depth: 1
          persist-credentials: false
      - run: echo ok
  b:
    uses: ./.github/workflows/ci.yml
  c:
    runs-on: macos-26
    continue-on-error: false
    steps:
      - name: Check out
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          persist-credentials: false
"""


class WorkflowRuleTests(unittest.TestCase):
    def test_a_workflow_that_keeps_every_rule_has_no_problem(self):
        self.assertEqual([], problems(GOOD))

    def test_each_rule_is_read_from_one_changed_line(self):
        cases = {
            'runner': ('runs-on: macos-26', 'runs-on: macos-15-xlarge'),
            'runner list': ('runs-on: ubuntu-latest', 'runs-on: [self-hosted]'),
            'continue-on-error': ('continue-on-error: false', 'continue-on-error: true'),
            'tag instead of a commit': ('checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1',
                                        'checkout@v7'),
            'credentials': ('          fetch-depth: 1\n          persist-credentials: false',
                            '          fetch-depth: 1\n          persist-credentials: true'),
            'credentials of a named step': ('ba90b1\n        with:\n          persist-credentials: false',
                                            'ba90b1\n        with:\n          fetch-depth: 2'),
        }
        for name, (old, new) in cases.items():
            with self.subTest(name=name):
                self.assertIn(old, GOOD)
                self.assertEqual(1, len(problems(GOOD.replace(old, new, 1))), problems(GOOD.replace(old, new, 1)))


def other_repositories(text):
    """(repository, ref) of each checkout of another repository."""
    rows = []
    lines = text.split('\n')
    for number, line in enumerate(lines):
        if line.strip().startswith('repository:'):
            ref = next((value(after.strip()) for after in lines[number + 1:number + 6]
                        if after.strip().startswith('ref:')), None)
            rows.append((value(line.strip()), ref))
    return rows


class WorkflowTests(unittest.TestCase):
    def test_the_upstream_is_checked_out_as_release_product_identity_names_it(self):
        # One place names the upstream (release/product-identity.json); a workflow reads it with
        # `tools/release.py upstream` into the step `upstream`, never from a copy of its own.
        read = ('${{ steps.upstream.outputs.repository }}', '${{ steps.upstream.outputs.commit }}')
        seen = 0
        for path in sorted(WORKFLOWS.glob('*.yml')):
            text = path.read_text()
            for row in other_repositories(text):
                with self.subTest(workflow=path.name):
                    self.assertEqual(read, row)
                    self.assertIn('python3 tools/release.py upstream repository', text)
                    self.assertIn('python3 tools/release.py upstream commit', text)
                    seen += 1
        self.assertGreaterEqual(seen, 2)

    def test_every_workflow_of_the_repository_keeps_the_rules(self):
        files = sorted(WORKFLOWS.glob('*.yml')) + sorted(WORKFLOWS.glob('*.yaml'))
        self.assertTrue(files)
        for path in files:
            with self.subTest(workflow=path.name):
                self.assertEqual([], problems(path.read_text()))


if __name__ == '__main__':
    unittest.main()
