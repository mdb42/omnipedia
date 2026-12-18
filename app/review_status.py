"""Each page's review status, as the JSON API, the MCP server and the article footer give it: which reviews the
page has had, what they checked, whether it changed since the last one, and how many times it has been revised.

Built once at startup from three files, none of which is needed:
- docs/review-ledger.tsv: one row per page per review pass (tools/analysis/ledger.py writes it);
- docs/review-passes.tsv, the pass registry: one row per pass name with its `kind`, what it `checks`, the date
  it was first used (`since`) and the `source` that defines it. A row named `<pass>@<reviewer>` (for example
  `review-2@agent:orchestrator`) overrides its pass for the ledger rows with exactly that reviewer, where one pass
  name was used for work of a different scope. `ledger add` refuses a pass the registry does not define;
- app/content/.revisions.json, the revision counts app/lastmod.py writes at CI and deploy.

A missing or unreadable file logs one line and leaves its fields null; startup goes on.

Per page (`get(slug)`):
    reviews               one entry per kind, strongest first: kind, label, latest date, passes, the latest
                          row's verdict and what the latest pass checked
    last_reviewed         the date of the latest row
    changed_since_review  whether the page's text differs from the text the latest row reviewed: the row's
                          review_sha256 against the current file's review hash when both exist (`review_sha256`:
                          the file without its tree keys, so moving a page in the tree is not a change), else its
                          content_sha256 against the whole file's hash, computed the same way (CRLF read as LF, so
                          it equals the hash of the text git stores); None when that row has neither hash or the
                          file cannot be read, never False without a match
    revisions, first_published  from .revisions.json, or None
    summary               one plain sentence an agent can quote
    line                  the short footer line for the HTML page
"""
import csv
import hashlib
import sys
import time
from datetime import date as _date
from pathlib import Path

from . import tree_rules

APP_DIR = Path(__file__).parent
ROOT = APP_DIR.parent
LEDGER = ROOT / 'docs' / 'review-ledger.tsv'
REGISTRY = ROOT / 'docs' / 'review-passes.tsv'
REGISTRY_FIELDS = ['pass', 'kind', 'checks', 'since', 'source']

# Strongest first; a pass has exactly one kind.
KINDS = ('verified', 'source-checked', 'second-opinion', 'citations', 'editorial')
KIND_DEFINITIONS = {
    'verified': 'mathematics re-derived and numbers recomputed independently',
    'source-checked': 'claims and numbers checked against the cited sources',
    'second-opinion': 'a blind re-review of already reviewed pages',
    'citations': 'references and quotations checked',
    'editorial': 'prose, structure or links, with no verification',
}
LABELS = {   # (in a sentence, in the footer line)
    'verified': ('mathematics and numbers verified independently', 'verified'),
    'source-checked': ('checked against its sources', 'checked against sources'),
    'second-opinion': ('second-opinion review', 'second opinion'),
    'citations': ('citations checked', 'citations checked'),
    'editorial': ('editorial review', 'editorial review'),
}


def _log(msg):
    print(f'review status: {msg}', file=sys.stderr)


def _read_tsv(path):
    with Path(path).open(encoding='utf-8', newline='') as f:
        return [dict(r) for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)]


def read_registry(path=REGISTRY):
    """{pass name (or 'pass@reviewer'): row}. Raises ValueError on a malformed registry, OSError if unreadable."""
    rows = _read_tsv(path)
    out = {}
    for i, r in enumerate(rows, start=2):
        if any(not (r.get(k) or '').strip() for k in REGISTRY_FIELDS):
            raise ValueError(f'{path} line {i}: every column ({", ".join(REGISTRY_FIELDS)}) needs a value')
        if r['kind'] not in KINDS:
            raise ValueError(f'{path} line {i}: kind {r["kind"]!r} is not one of {", ".join(KINDS)}')
        _date.fromisoformat(r['since'])
        if r['pass'] in out:
            raise ValueError(f'{path} line {i}: pass {r["pass"]!r} defined twice')
        out[r['pass']] = {k: r[k].strip() for k in REGISTRY_FIELDS}
    return out


def pass_names(registry):
    """The pass names the registry defines (without the reviewer-specific overrides)."""
    return {k.split('@', 1)[0] for k in registry}


def definition(registry, pass_name, reviewer=''):
    """The registry row for a ledger row: the `pass@reviewer` override if there is one, else the pass's."""
    return registry.get(f'{pass_name}@{reviewer}') or registry.get(pass_name)


def text_sha256(data):
    """Hex SHA-256 of a page's bytes as git stores them (CRLF read as LF), as the ledger's content_sha256: the source
    hash, which is also the suppression key, the store's object key and the warehouse's revision identity."""
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()


# The frontmatter keys that place a page in the tree rather than say anything a reviewer read
# (docs/design/tree-migration.md, release 2): moving a page, or the migration from `topic:` to `parent:`, leaves its
# review hash as it was.
TREE_KEYS = frozenset({'topic', 'parent', 'course', 'order'})
# Line boundaries str.splitlines() honours besides \n (app/wiki.py and app/tree_rules.py split the block with it): a
# block holding one has no review hash, since removing a "line" would then remove more than the parser's line.
_OTHER_LINE_BREAKS = frozenset('\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029')


def review_sha256(data):
    """Hex SHA-256 of a page's bytes (CRLF read as LF) with the lines of the keys in TREE_KEYS removed from its
    frontmatter block (between the first two `---` lines; the body is never touched): the review hash, which answers
    only "has the text a reviewer read changed?". Lines are split into `key: value` as app/tree_rules.frontmatter
    splits them. None for a file without a well-formed frontmatter block (none, an empty one, or one whose match runs
    past its first closing `---` line), with a line break other than \n inside the block, with duplicate frontmatter
    keys, or that is not UTF-8: such a file has no review hash, and callers fall back to the source hash
    (text_sha256)."""
    try:
        text = data.replace(b'\r\n', b'\n').decode('utf-8')
    except UnicodeDecodeError:
        return None
    m = tree_rules._FRONTMATTER.match(text)   # the block app/wiki.py and the tree validator find
    if not m:
        return None
    lines = m.group(1).split('\n')
    # The regex can pass over an empty block's closing line ("---\n---\n...") to a later `---`, taking body lines
    # for frontmatter; any delimiter line inside the match means the block is not what it seems.
    if not m.group(1).strip() or any(line.strip() == '---' for line in lines):
        return None
    if _OTHER_LINE_BREAKS.intersection(m.group(1)):
        return None
    kept, seen = [], set()
    for line in lines:
        if ':' in line:
            key = line.split(':', 1)[0].strip()
            if key in seen:
                return None
            seen.add(key)
            if key in TREE_KEYS:
                continue
        kept.append(line)
    out = text[:m.start(1)] + '\n'.join(kept) + text[m.end(1):]
    return hashlib.sha256(out.encode('utf-8')).hexdigest()


def changed(data, content_sha256, review_sha256_=None):
    """Whether a page's bytes differ from the text a ledger row recorded: by the review hash when the row has one and
    the file has one too, else by the source hash; None when the row records neither."""
    content_sha256, review_sha256_ = (content_sha256 or '').strip(), (review_sha256_ or '').strip()
    if review_sha256_:
        current = review_sha256(data)
        if current is not None:
            return current != review_sha256_
    if content_sha256:
        return text_sha256(data) != content_sha256
    return None


def _fmt(iso):
    try:
        d = _date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso
    return f'{d.day} {d:%b %Y}'


def _plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def describe(status):
    """(summary sentence, footer line) for a status dict."""
    n = status['revisions']
    if status['reviews'] is None:   # no ledger or no registry: say nothing about reviews
        count = _plural(n, 'revision') if n is not None else None
        return ('Review record unavailable' + (f'; {count}' if count else '') + '.',
                count[0].upper() + count[1:] if count else None)
    parts = [f'{LABELS[r["kind"]][0]} ({_fmt(r["date"])})' for r in status['reviews']]
    short = [f'{LABELS[r["kind"]][1]}, {_fmt(r["date"])}' for r in status['reviews']]
    changed = status['changed_since_review']
    if parts:
        s = '; '.join(parts)
        s = s[0].upper() + s[1:]
        s += ('; changed since its last review' if changed else '; unchanged since its last review'
              if changed is False else '; not known whether it changed since its last review')
    else:
        s = 'No review recorded in the site\'s review ledger'
    if n is not None:
        s += f'; {_plural(n, "revision")}'
    s += '.'
    line_parts = short + (['edited since'] if changed else []) + ([_plural(n, 'revision')] if n is not None else [])
    line = ('Reviewed: ' + ' · '.join(line_parts)) if short else ('Not yet reviewed' + (
        ' · ' + _plural(n, 'revision') if n is not None else ''))
    return s, line


class ReviewStatus:
    def __init__(self, pages, ledger=LEDGER, registry=REGISTRY, revisions=None, aliases=None, source_only=False):
        """pages: {slug: path of its Markdown file}. revisions: {repo path or slug: {'revisions', 'first'}}
        (app/lastmod.load_revisions()), keyed as `path_key` gives; None or {} for none. aliases: old slug ->
        slug, so ledger rows for a renamed page count for it. source_only: ignore the review hashes and compare
        source hashes only (as before release 2; for acceptance checks)."""
        t0 = time.perf_counter()
        self.source_only = source_only
        self.ok = {'ledger': True, 'registry': True, 'revisions': bool(revisions)}
        try:
            rows = _read_tsv(ledger)
        except Exception as e:  # noqa: BLE001 - never stop startup
            _log(f'no ledger ({type(e).__name__}: {e}); review fields are null')
            rows, self.ok['ledger'] = [], False
        try:
            reg = read_registry(registry)
        except Exception as e:  # noqa: BLE001
            _log(f'no pass registry ({type(e).__name__}: {e}); review kinds unknown')
            reg, self.ok['registry'] = {}, False
        aliases = aliases or {}
        by_page = {}
        for i, r in enumerate(rows):
            slug = aliases.get(r.get('page'), r.get('page'))
            if slug in pages and r.get('date'):
                by_page.setdefault(slug, []).append((r['date'], i, r))
        self.status = {}
        unknown = set()
        for slug, path in pages.items():
            page_rows = sorted(by_page.get(slug, []), key=lambda t: (t[0], t[1]))
            rev = (revisions or {}).get(path_key(path))
            st = {'reviews': [], 'last_reviewed': None, 'changed_since_review': None,
                  'revisions': rev['revisions'] if rev else None, 'first_published': rev['first'] if rev else None}
            if not (self.ok['ledger'] and self.ok['registry']):
                st['reviews'] = None
            if page_rows:
                kinds = {}
                for d, _, r in page_rows:
                    reg_row = definition(reg, r['pass'], r.get('reviewer') or '')
                    if reg_row is None:
                        unknown.add(r['pass'])
                        continue    # an undefined pass counts for nothing (never guessed upward)
                    k = kinds.setdefault(reg_row['kind'], {'passes': []})
                    if r['pass'] not in k['passes']:
                        k['passes'].append(r['pass'])
                    k.update(date=d, verdict=r['verdict'], checks=reg_row['checks'])
                if st['reviews'] is not None:
                    st['reviews'] = [{'kind': kind, 'label': LABELS[kind][0], 'date': kinds[kind]['date'],
                                      'passes': kinds[kind]['passes'], 'verdict': kinds[kind]['verdict'],
                                      'checks': kinds[kind]['checks']} for kind in KINDS if kind in kinds]
                last = page_rows[-1][2]
                st['last_reviewed'] = page_rows[-1][0]
                if (last.get('content_sha256') or last.get('review_sha256') or '').strip():
                    try:
                        st['changed_since_review'] = changed(Path(path).read_bytes(), last.get('content_sha256'),
                                                             None if self.source_only else last.get('review_sha256'))
                    except OSError:
                        st['changed_since_review'] = None
            st['summary'], st['line'] = describe(st)
            self.status[slug] = st
        if unknown:
            _log(f'ledger passes missing from the registry, not counted: {", ".join(sorted(unknown))}')
        self.seconds = time.perf_counter() - t0
        _log(f'{len(self.status)} pages, {sum(1 for s in self.status.values() if s["reviews"])} reviewed, '
             f'{len(rows)} ledger rows, {len(reg)} registry entries, revision counts '
             f'{"loaded" if revisions else "missing"}, {self.seconds * 1000:.0f} ms')

    def get(self, slug):
        """The status of a page (a dict), or None."""
        return self.status.get(slug)

    def public(self, slug):
        """The status as the API serves it (without the footer line)."""
        st = self.status.get(slug)
        return None if st is None else {k: v for k, v in st.items() if k != 'line'}


def path_key(path):
    """'app/content/<section>/<slug>.md' for a page file, the key app/lastmod.py writes."""
    p = Path(path)
    return f'app/content/{p.parent.name}/{p.name}'


def build(articles, aliases=None, ledger=LEDGER, registry=REGISTRY, revisions=None, content=APP_DIR / 'content'):
    """The status of every loaded page (articles: app/wiki.Wiki().articles). Never raises: on an unexpected error
    it logs one line and returns None, and callers serve null."""
    try:
        if revisions is None:
            from . import lastmod
            revisions = lastmod.load_revisions()
            if not revisions:
                _log('no revision counts (app/content/.revisions.json is built by app/lastmod.py)')
        pages = {s: Path(content) / a['section'] / f'{s}.md' for s, a in articles.items()}
        return ReviewStatus(pages, ledger, registry, revisions, aliases)
    except Exception as e:  # noqa: BLE001 - the status is optional; the site must start
        _log(f'not built ({type(e).__name__}: {e}); review fields are null')
        return None
