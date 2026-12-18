"""Review ledger: docs/review-ledger.tsv, one row per page per review pass.

Columns (tab-separated, header row first):
    date      YYYY-MM-DD the review finished
    page      page slug (app/content/<section>/<slug>.md)
    pass      name of the review pass, e.g. prose-1, citations-1, figures-1
    reviewer  'agent' or 'human', optionally with a name: agent:claude-opus-5.5, human:mdb
    checks    what was checked, semicolon-separated (free text)
    verdict   pass | revise | fail | skip
    notes     free text
    content_sha256
              SHA-256 (hex) of the page's file as reviewed, CRLF read as LF, so
              it equals the hash of the text git stores (content_sha256 of the
              page and its revisions in the warehouse, tools/db). Written by
              `add`; empty in rows from before the column existed.
    review_sha256
              the review hash of the same file (app/review_status.py,
              review_sha256): the file without its tree keys (topic,
              parent, course, order) in the frontmatter, so moving a page in
              the tree does not count as a change since its review. Written
              by `add`; filled in for older rows by rehash_ledger.py from the
              blob in git with the row's content_sha256; empty where none
              matched or the page has no review hash.

Every pass must be defined in the pass registry, docs/review-passes.tsv (columns
pass, kind, checks, since, source; parsed by app/review_status.py, which also
turns the ledger into each page's review status): `add` refuses a pass the
registry does not name.

The file is plain text so people and agents can both edit it and git can diff
it; `add` appends a validated row, and `coverage` reports which pages a pass
has not reached. Tabs and newlines inside fields are replaced by spaces.

The hash columns were added last, so the rows written before them (seven or
eight fields) stay valid as they are: csv.DictReader gives them None for the
missing columns, and the warehouse loader (tools/db/load.py) reads every shape.
`add` rewrites only the header line of an older file, to name the new columns.
"""
import csv
import datetime
import hashlib
import re
from collections import defaultdict
from pathlib import Path

from .corpus import REPO, load_app_module

LEDGER = REPO / 'docs' / 'review-ledger.tsv'
REGISTRY = REPO / 'docs' / 'review-passes.tsv'
FIELDS = ['date', 'page', 'pass', 'reviewer', 'checks', 'verdict', 'notes', 'content_sha256', 'review_sha256']
OLD_FIELDS = FIELDS[:7]   # the header before content_sha256
OLD_HEADERS = (FIELDS[:7], FIELDS[:8])   # before content_sha256, before review_sha256
VERDICTS = ('pass', 'revise', 'fail', 'skip')


def page_slugs(repo=REPO):
    """slug -> section for every content page, from the file names (no rendering needed)."""
    out = {}
    for section in ('wiki', 'library'):
        for p in sorted((Path(repo) / 'app' / 'content' / section).glob('*.md')):
            out[p.stem] = section
    return out


def ensure(path=LEDGER):
    """Create the file with its header, or name the hash columns in an older header (rows are untouched)."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\t'.join(FIELDS) + '\n', encoding='utf-8', newline='\n')
        return
    data = path.read_bytes()
    first, sep, rest = data.partition(b'\n')
    if first.rstrip(b'\r').decode('utf-8').split('\t') in OLD_HEADERS:
        cr = b'\r' if first.endswith(b'\r') else b''   # keep the file's line ending (CRLF in a Windows checkout)
        path.write_bytes('\t'.join(FIELDS).encode('utf-8') + cr + sep + rest)


def _page_bytes(page, section, repo=REPO):
    return (Path(repo) / 'app' / 'content' / section / f'{page}.md').read_bytes()


def content_sha256(page, section, repo=REPO):
    """Hex SHA-256 of the page's file as git stores it (CRLF line endings read as LF)."""
    return hashlib.sha256(_page_bytes(page, section, repo).replace(b'\r\n', b'\n')).hexdigest()


def review_sha256(page, section, repo=REPO):
    """The page's review hash (app/review_status.py, review_sha256), or '' when it has none."""
    return load_app_module('review_status').review_sha256(_page_bytes(page, section, repo)) or ''


def read(path=LEDGER):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding='utf-8', newline='') as f:
        return [dict(r) for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)]


def _clean(value):
    return re.sub(r'[\t\r\n]+', ' ', str(value or '')).strip()


def registry(path=REGISTRY):
    """The pass registry: {pass name or 'pass@reviewer': {pass, kind, checks, since, source}}."""
    return load_app_module('review_status').read_registry(path)


def check_pass(pass_name, path=REGISTRY):
    """Raise ValueError unless the registry defines the pass."""
    rs = load_app_module('review_status')
    if pass_name not in rs.pass_names(rs.read_registry(path)):
        raise ValueError(
            f'unknown pass {pass_name!r}: define it first with one row in the pass registry ({path}), with the '
            f'columns pass, kind, checks, since, source; kind is one of {", ".join(rs.KINDS)} (the strongest that '
            'the evidence supports; "editorial" with "scope not recorded" when it cannot be determined)')


def add(page, pass_name, reviewer, verdict, checks='', notes='', date=None, path=LEDGER, repo=REPO,
        registry_path=REGISTRY):
    """Validate and append one row. Returns the row written."""
    slugs = page_slugs(repo)
    if page not in slugs:
        raise ValueError(f'unknown page {page!r}')
    if not re.match(r'^(agent|human)(:\S+)?$', reviewer):
        raise ValueError("reviewer must be 'agent' or 'human', optionally followed by ':name'")
    if verdict not in VERDICTS:
        raise ValueError(f'verdict must be one of {", ".join(VERDICTS)}')
    if not re.match(r'^[a-z0-9][a-z0-9._-]*$', pass_name):
        raise ValueError('pass name: lowercase letters, digits, dot, dash, underscore')
    check_pass(pass_name, registry_path)
    date = date or datetime.date.today().isoformat()
    datetime.date.fromisoformat(date)
    data = _page_bytes(page, slugs[page], repo)     # read once: both hashes describe the same text
    row = {'date': date, 'page': page, 'pass': pass_name, 'reviewer': reviewer,
           'checks': _clean(checks), 'verdict': verdict, 'notes': _clean(notes),
           'content_sha256': hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest(),
           'review_sha256': load_app_module('review_status').review_sha256(data) or ''}
    ensure(path)
    with Path(path).open('a', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(row[k] for k in FIELDS) + '\n')
    return row


def coverage(pass_name=None, path=LEDGER, repo=REPO):
    """Per pass: pages reviewed (latest verdict each) and pages never reviewed."""
    slugs = page_slugs(repo)
    rows = read(path)
    passes = sorted({r['pass'] for r in rows}) if pass_name is None else [pass_name]
    out = {}
    for p in passes:
        latest = {}
        for r in rows:
            if r['pass'] == p and r['page'] in slugs:
                if r['page'] not in latest or r['date'] >= latest[r['page']]['date']:
                    latest[r['page']] = r
        verdicts = defaultdict(int)
        for r in latest.values():
            verdicts[r['verdict']] += 1
        missing = sorted(s for s in slugs if s not in latest)
        out[p] = {
            'reviewed': len(latest), 'pages': len(slugs), 'verdicts': dict(sorted(verdicts.items())),
            'needs_revision': sorted(s for s, r in latest.items() if r['verdict'] in ('revise', 'fail')),
            'never_reviewed': {'wiki': [s for s in missing if slugs[s] == 'wiki'],
                               'library': [s for s in missing if slugs[s] == 'library']},
        }
    unknown = sorted({r['page'] for r in rows if r['page'] not in slugs})
    return {'passes': out, 'rows': len(rows), 'unknown_pages': unknown}


def coverage_text(report):
    if not report['passes']:
        return f"The ledger has {report['rows']} rows; no passes recorded yet.\n"
    L = []
    for p, x in report['passes'].items():
        never = x['never_reviewed']
        L.append(f"{p}: {x['reviewed']} of {x['pages']} pages reviewed; verdicts {x['verdicts'] or '{}'}; "
                 f"never reviewed: {len(never['wiki'])} wiki, {len(never['library'])} library")
        if x['needs_revision']:
            L.append('  needs revision: ' + ', '.join(x['needs_revision']))
    if report['unknown_pages']:
        L.append('rows for pages that no longer exist: ' + ', '.join(report['unknown_pages']))
    return '\n'.join(L) + '\n'
