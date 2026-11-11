"""Review ledger: docs/review-ledger.tsv, one row per page per review pass.

Columns (tab-separated, header row first):
    date      YYYY-MM-DD the review finished
    page      page slug (app/content/<section>/<slug>.md)
    pass      name of the review pass, e.g. prose-1, citations-1, figures-1
    reviewer  'agent' or 'human', optionally with a name: agent:claude-opus-5.5, human:mdb
    checks    what was checked, semicolon-separated (free text)
    verdict   pass | revise | fail | skip
    notes     free text

The file is plain text so people and agents can both edit it and git can diff
it; `add` appends a validated row, and `coverage` reports which pages a pass
has not reached. Tabs and newlines inside fields are replaced by spaces.
"""
import csv
import datetime
import re
from collections import defaultdict
from pathlib import Path

from .corpus import REPO

LEDGER = REPO / 'docs' / 'review-ledger.tsv'
FIELDS = ['date', 'page', 'pass', 'reviewer', 'checks', 'verdict', 'notes']
VERDICTS = ('pass', 'revise', 'fail', 'skip')


def page_slugs(repo=REPO):
    """slug -> section for every content page, from the file names (no rendering needed)."""
    out = {}
    for section in ('wiki', 'library'):
        for p in sorted((Path(repo) / 'app' / 'content' / section).glob('*.md')):
            out[p.stem] = section
    return out


def ensure(path=LEDGER):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\t'.join(FIELDS) + '\n', encoding='utf-8', newline='\n')


def read(path=LEDGER):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding='utf-8', newline='') as f:
        return [dict(r) for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)]


def _clean(value):
    return re.sub(r'[\t\r\n]+', ' ', str(value or '')).strip()


def add(page, pass_name, reviewer, verdict, checks='', notes='', date=None, path=LEDGER, repo=REPO):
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
    date = date or datetime.date.today().isoformat()
    datetime.date.fromisoformat(date)
    row = {'date': date, 'page': page, 'pass': pass_name, 'reviewer': reviewer,
           'checks': _clean(checks), 'verdict': verdict, 'notes': _clean(notes)}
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
