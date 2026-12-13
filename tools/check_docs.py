"""Check the documents that people and agents read first.

    python3 tools/check_docs.py

1. Links.  Every relative link of a tracked Markdown file names an existing
   file (anchors and external URLs are not followed).
2. First reading.  AGENTS.md, docs/status.md and docs/context.md together stay
   within 16 KiB: they are read at the start of every session.
3. The current release.  Once release/request.json asks for publication,
   README.md links the IPA and the complete source of that release and
   docs/status.md names it, so the commit that publishes a release also moves
   the first documents to it.  A request that only builds and checks leaves
   them on the published release.
4. Fix records.  When docs/fix-families.md exists, every ID of
   docs/fix-records.md is listed there exactly once and nothing else is: a new
   fix record has to be put into a family (or under 未分類) before it can land.

Exit status 1 with one line per problem.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = Path(os.environ.get('DOCS_ROOT') or Path(__file__).resolve().parents[1]).resolve()
FIRST = ('AGENTS.md', 'docs/status.md', 'docs/context.md')
FIRST_LIMIT = 16 * 1024
RECORDS = 'docs/fix-records.md'
FAMILIES = 'docs/fix-families.md'
REQUEST = 'release/request.json'
REPOSITORY = 'shuhei0720/necrogold-automation'
LINK = re.compile(r'(?<!\!)\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
FENCE = re.compile(r'(?ms)^(```|~~~).*?^\1[ \t]*$')
RECORD_ID = re.compile(r'(?m)^\| (FR-[A-Za-z0-9-]+) \|')
FAMILY_ID = re.compile(r'`(FR-[A-Za-z0-9-]+)`')


def tracked_markdown():
    out = subprocess.check_output(['git', 'ls-files', '-z', '--', '*.md'], cwd=str(ROOT))
    return [name.decode('utf-8', 'surrogateescape') for name in out.split(b'\0') if name]


def broken_links(names):
    problems = []
    for name in names:
        path = ROOT / name
        if not path.exists():
            continue  # deleted in the working tree
        text = FENCE.sub('', path.read_text(encoding='utf-8', errors='replace'))
        for match in LINK.finditer(text):
            target = match.group(1)
            if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', target) or target.startswith('#'):
                continue
            relative = unquote(target.split('#', 1)[0])
            if relative and not (path.parent / relative).exists():
                problems.append('%s: the link %s names no file' % (name, target))
    return problems


def first_reading():
    missing = [name for name in FIRST if not (ROOT / name).is_file()]
    if missing:
        return ['the first reading is missing: ' + ', '.join(missing)]
    sizes = {name: (ROOT / name).stat().st_size for name in FIRST}
    total = sum(sizes.values())
    if total > FIRST_LIMIT:
        return ['the first reading is %d bytes, over %d: %s'
                % (total, FIRST_LIMIT, ', '.join('%s %d' % row for row in sizes.items()))]
    return []


def current_release(request=None):
    """The problems of rule 3 for the request on disk, or for ``request`` (tools/release.py approve)."""
    path = ROOT / REQUEST
    if request is None:
        if not path.exists():
            return []
        request = json.loads(path.read_bytes())
    if request.get('publish') is not True:
        return []
    tag = 'test%d-build%d' % (request['test'], request['build'])
    problems = []
    def text(name):
        target = ROOT / name
        return target.read_text(encoding='utf-8', errors='replace') if target.is_file() else ''
    readme = text('README.md')
    for asset in ('LoopCtrl.ipa', 'source.zip'):
        url = 'https://github.com/%s/releases/download/%s/%s' % (REPOSITORY, tag, asset)
        if url not in readme:
            problems.append('README.md does not link %s' % url)
    if tag not in text('docs/status.md'):
        problems.append('docs/status.md does not name the declared release %s' % tag)
    return problems


def fix_families():
    if not (ROOT / FAMILIES).exists():
        return []
    records = RECORD_ID.findall((ROOT / RECORDS).read_text(encoding='utf-8', errors='replace'))
    listed = FAMILY_ID.findall((ROOT / FAMILIES).read_text(encoding='utf-8', errors='replace'))
    problems = []
    for identifier in sorted({value for value in records if records.count(value) > 1}):
        problems.append('%s has the ID %s more than once' % (RECORDS, identifier))
    for identifier in sorted(set(records) - set(listed)):
        problems.append('%s is in no family of %s' % (identifier, FAMILIES))
    for identifier in sorted({value for value in listed if listed.count(value) > 1}):
        problems.append('%s is listed %d times in %s' % (identifier, listed.count(identifier), FAMILIES))
    for identifier in sorted(set(listed) - set(records)):
        problems.append('%s lists %s, which is not in %s' % (FAMILIES, identifier, RECORDS))
    return problems


def main():
    names = tracked_markdown()
    problems = broken_links(names) + first_reading() + current_release() + fix_families()
    for line in problems:
        print(line)
    if problems:
        print('\n%d problem(s) in the documents' % len(problems))
        return 1
    print('%d Markdown files: links, first reading (%d of %d bytes), current release and fix-record index are consistent'
          % (len(names), sum((ROOT / name).stat().st_size for name in FIRST), FIRST_LIMIT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
