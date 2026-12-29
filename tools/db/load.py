"""Load the site's pages, bibliography, review ledger and search evaluation from git into the warehouse
(content.*, bib.*, review.* and search.*; migrations 0002 to 0006).

    .venv\\Scripts\\python.exe tools\\db\\load.py                   # load HEAD of this repository
    .venv\\Scripts\\python.exe tools\\db\\load.py --commit <sha>    # load another commit
    .venv\\Scripts\\python.exe tools\\db\\load.py --allow-mass-retire
    python tools/db/load.py --snapshot app/content/.warehouse-snapshot.json.gz   # parse only (no database)
    .venv\\Scripts\\python.exe tools\\db\\load.py --from-snapshot <file>   # apply a snapshot
    .venv\\Scripts\\python.exe tools\\db\\load.py --commit <older sha> --allow-rollback   # go back on purpose
    .venv\\Scripts\\python.exe tools\\db\\load.py --backfill-depth   # record the depth of earlier loads (0010)

The database is the one in DB_URL, or else APPSETTING_SQL_CONNECTION_STRING (see common.py).

A load has two halves. PARSE (this file) needs the git history; APPLY (app/warehouse_load.py) needs only
the database, and is deployed with the site, which applies the snapshot the deploy job writes with
--snapshot once per commit at startup. Run without --snapshot, this command does both, the parse passing
through the snapshot format in memory. A reconciling load (docs/design/warehouse-schema.md, decision 4):

1. Take the load lock (sp_getapplock), record the attempt in meta.load as 'running', and check
   meta.table_class: every table the load reconciles must be classed 'derived' or 'imported' (never
   'authoritative').
2. Parse the whole source at one commit, read from git objects, not the working tree, so uncommitted edits
   never leak in. Pages are parsed by the site's own loader (app/wiki.py), so the warehouse and the site
   cannot disagree. Identity comes from app/content/pages.lock.json at that commit; history from
   `git log --follow` per file, with a merge counted where its text of the page matches neither parent
   (file_history). Passages are cut by app/chunker.py. The bibliography is built by the
   site's own module (app/bibliography.py) from the same pages; the review ledger is read from
   docs/review-ledger.tsv at the same commit, and the search queries and judgments from tools/search/ (the
   query files, eval/judgment-sets.tsv, eval/qrels.tsv and the judging notes). Everything is validated
   before the database is touched.
3. Write the parse into stage.*, keyed by load_id.
4. In one transaction, reconcile content.*, bib.*, review.ledger and the imported search.* tables from stage
   with explicit INSERT, UPDATE and soft-retire statements (no MERGE), and mark the load 'succeeded'. Search
   runs (search.run, run_query, run_result) are authoritative and never touched; tools/db/record_run.py
   writes them. Rows that already match are not written, so loading
   the same commit twice changes nothing. Pages missing from the source are retired, never deleted;
   retiring more than 5% of the active pages needs --allow-mass-retire.

Any failure rolls the transaction back, leaving the last good state, and marks the load 'failed' with the
error.

The commit-depth watermark (migration 0010; app/warehouse_load.py, check_watermark): every load records its commit's
first-parent depth on main (`main_depth`; unknown for a commit not on main), and a load of a commit older than the
latest successful load's is refused, before anything is recorded. --allow-rollback loads it anyway (the explicit
rollback), and that load becomes the watermark. --backfill-depth fills the depth of earlier succeeded loads from git.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import html as htmllib
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import types
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import chunker  # noqa: E402
from update_page_lock import read_lock, slug_aliases  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SECTIONS = ('wiki', 'library')
LOCK_PATH = 'app/content/pages.lock.json'
# Column sizes from 0002_content_core.sql, checked before staging so a long value is reported by name.
LIMITS = {'title': 300, 'summary': 2000, 'course': 50, 'authors_text': 1000, 'source_url': 2000,
          'topic_slug': 200, 'slug': 200, 'heading': 500, 'raw_target': 400, 'anchor_text': 1000, 'tag': 100}
# Column sizes from 0004_bibliography.sql.
BIB_LIMITS = {'work_key': 200, 'old_key': 200, 'title': 1000, 'container': 1000, 'container_type': 20,
              'volume': 100, 'issue': 100, 'page_range': 100, 'edition': 100, 'doi': 300, 'arxiv': 20,
              'verification': 30, 'author': 400, 'url': 2000, 'entry_text': 4000, 'parse_error': 1000,
              'subsection': 500, 'locator': 400}
BIB_DIR = 'app/content/bibliography'
READ_STATUSES = {'not read', 'abstract only', 'secondary'}
LEDGER_PATH = 'docs/review-ledger.tsv'
LEDGER_FIELDS = ['date', 'page', 'pass', 'reviewer', 'checks', 'verdict', 'notes']   # tools/analysis/ledger.py
LEDGER_HASH_FIELD = 'content_sha256'
LEDGER_REVIEW_FIELD = 'review_sha256'     # release 2 of docs/design/tree-migration.md
LEDGER_HEADERS = (LEDGER_FIELDS, LEDGER_FIELDS + [LEDGER_HASH_FIELD],
                  LEDGER_FIELDS + [LEDGER_HASH_FIELD, LEDGER_REVIEW_FIELD])
VERDICTS = ('pass', 'revise', 'fail', 'skip')
# Search evaluation (0006): the query sets, the judgment sets and the judgments, as tools/search/eval reads them.
EVAL_DIR = 'tools/search/eval'
QUERY_FILES = {'known': f'{EVAL_DIR}/known_items.tsv', 'legacy': 'tools/search/queries.tsv',
               'topical': f'{EVAL_DIR}/topical.tsv'}
JUDGMENT_SETS_PATH = f'{EVAL_DIR}/judgment-sets.tsv'
QRELS_PATH = f'{EVAL_DIR}/qrels.tsv'
SEARCH_LIMITS = {'query_id': 10, 'stratum': 100, 'source': 100, 'target_slug': 200, 'query_text': 1000,
                 'need': 2000, 'name': 100, 'judge': 200, 'protocol': 2000, 'notes_path': 400,
                 'judgment_set_name': 100, 'page_slug': 200, 'reason': 2000}
_NOTE_LINE = re.compile(r'^(T\d+(?:/T\d+)*) (.+?): (.+)$')   # "T03 slug: reason" or "T47/T49 a / b: reason"
_HEX64 = re.compile(r'^[0-9a-f]{64}$')
_SLUG = re.compile(r'^[a-z0-9-]+$')
_MD_HEADING = re.compile(r'^(#{2,3})(?!#)[ \t]', re.M)   # the ATX h2/h3 headings the site splits at
_RAW = re.compile(r'^:\d+ \d+ [0-9a-f]{40} ([0-9a-f]{40}) [A-Z]\d*\t([^\t]+)(?:\t([^\t]+))?$')
# A merge's combined raw line: "::<modes> <one blob per parent> <result blob> <statuses>\t<path>" (the result's
# path last, after the parents' paths when git prints them).
_RAW_MERGE = re.compile(r'^:{2,}(?:\d+ )+(?:[0-9a-f]{40} )+([0-9a-f]{40}) [A-Z]+\t(?:[^\t]+\t)*([^\t]+)$')
_NULL_SHA = '0' * 40
_LOG_FORMAT = ('%x1e%H%x1f%an%x1f%aI%x1f%cI%x1f%(trailers:key=Written-by,valueonly,separator=%x1d)'
               '%x1f%(trailers:key=Reviewed-by,valueonly,separator=%x1d)%x1f%B%x1f')


_APP_PACKAGE = 'omnipedia_load_app'


def _app_module(name):
    """app/<name>.py of this checkout, without importing the `app` package (which builds the whole site).
    The modules are imported into a stand-in package whose path is app/ but which runs no __init__.py, so
    their relative imports (app/wiki.py's `from . import render_cache`) work. Imported once per process."""
    if _APP_PACKAGE not in sys.modules:
        package = types.ModuleType(_APP_PACKAGE)
        package.__path__ = [str(REPO / 'app')]
        sys.modules[_APP_PACKAGE] = package
    path = REPO / 'app' / f'{name}.py'
    module = importlib.import_module(f'{_APP_PACKAGE}.{name}')
    return module, hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:12]


def _wiki_module():
    return _app_module('wiki')


# The APPLY half, from app/ (deployed with the site), loaded once so its LoadError is this module's.
WL, _ = _app_module('warehouse_load')
LoadError = WL.LoadError
TABLES, RETIRE_LIMIT = WL.TABLES, WL.RETIRE_LIMIT
MIGRATIONS_DIR = 'tools/db/migrations'


def _file_hash(*paths):
    h = hashlib.sha256()
    for path in paths:
        h.update(Path(path).read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:12]


def parser_version():
    """Changes when the loader (with its chunker and the review hash) or the site's parser changes, so a load
    records what parsed it. Short labels, because meta.load.parser_version is varchar(64)."""
    RS = _app_module('review_status')[0]
    return (f'load {_file_hash(__file__, chunker.__file__, WL.__file__, RS.__file__, RS.tree_rules.__file__)} '
            f'wiki {_wiki_module()[1]} bib {_app_module("bibliography")[1]}')


def review_digest(data):
    """The review hash of a page's bytes (app/review_status.py, review_sha256) as binary(32), or None when the
    file has none (a malformed frontmatter block or duplicate keys)."""
    h = _app_module('review_status')[0].review_sha256(data)
    return bytes.fromhex(h) if h else None


def git(repo, *args, input=None):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=repo, input=input,
                       capture_output=True)
    if r.returncode:
        raise LoadError(f'git {" ".join(args)}: {r.stderr.decode("utf-8", "replace").strip()}')
    return r.stdout


def blobs(repo, shas):
    """{blob sha: bytes} for the given blob SHAs, through one `git cat-file --batch`."""
    shas = sorted(set(shas))
    out = git(repo, 'cat-file', '--batch', input=''.join(s + '\n' for s in shas).encode())
    result, pos = {}, 0
    for sha in shas:
        end = out.index(b'\n', pos)
        header = out[pos:end].split()
        if len(header) != 3 or header[1] != b'blob':
            raise LoadError(f'not a blob: {sha}')
        size = int(header[2])
        result[sha] = out[end + 1:end + 1 + size]
        pos = end + 1 + size + 1
    return result


def file_history(repo, commit, path):
    """Every commit that changed the file, newest first, following renames (`git log --follow`).

    A merge commit counts only when its text of the file matches none of its parents: the merge combined or
    resolved changes from both sides (a branch that merged main), so that text first exists in the merge.
    The combined diff (`--diff-merges=combined`) lists a path for a merge exactly then, never for a merge
    that took one side's text as it was (such as a PR merged into main). Such a revision is attributed to
    the merge commit as it stands: its author, and its trailers if it has any."""
    out = git(repo, 'log', '--follow', '--diff-merges=combined', '--raw', '--no-abbrev',
              f'--format={_LOG_FORMAT}', commit, '--', path)
    revisions = []
    for record in out.decode('utf-8').split('\x1e')[1:]:
        *fields, raw = record.split('\x1f')
        sha, author, authored, committed, written, reviewed, message = fields
        for line in raw.strip().splitlines():
            m = _RAW.match(line)
            if m:
                blob, source = m.group(1), m.group(3) or m.group(2)
            elif m := _RAW_MERGE.match(line):
                blob, source = m.group(1), m.group(2)
            else:
                continue
            if blob == _NULL_SHA:          # the commit deleted the file: no text to record
                continue
            revisions.append({
                'git_commit_sha': sha, 'git_blob_sha': blob, 'source_path': source,
                # ODBC converts '2026-11-14 10:00:00-05:00' to datetimeoffset, but not the ISO 'T' form.
                'authored_at': authored.replace('T', ' '), 'committed_at': committed.replace('T', ' '),
                'author_name': author,
                'commit_message': message.strip(),
                'written_by': '; '.join(w.strip() for w in written.split('\x1d') if w.strip()) or None,
                'reviewed_by': '; '.join(w.strip() for w in reviewed.split('\x1d') if w.strip()) or None,
            })
            break
    return revisions


def _sections_and_links(W, article):
    """The page split at its h2/h3 headings, as app/wiki.py splits it for passages, and its [[links]],
    each placed in the section it appears in. Ordinal 0 (the text before the first heading) is always
    present. Links are found where the site resolves them: with code and math stashed away."""
    html = str(article['html'])
    sections, pos, heading, level = [], 0, None, 1
    for m in W._HEADING.finditer(html):
        sections.append((heading, level, html[pos:m.start()]))
        heading = htmllib.unescape(W._TAG.sub('', m.group(3))).strip()
        level, pos = int(m.group(1)), m.end()
    sections.append((heading, level, html[pos:]))
    out = []
    for ordinal, (heading, level, chunk) in enumerate(sections):
        passages = W._passages(chunk, heading or article['title'])   # the site's own text extraction
        words = sum(len(p['text'].split()) for p in passages)
        out.append({'ordinal': ordinal, 'heading': heading, 'level': level, 'word_count': words})

    body, _, _ = W._protect(article['body'])
    starts = [m.start() for m in _MD_HEADING.finditer(body)]
    if len(starts) != len(sections) - 1:
        raise LoadError(f'{article["slug"]}: {len(starts)} Markdown headings but {len(sections) - 1} '
                        'rendered h2/h3 headings; links cannot be placed in sections')
    links = []
    for i, m in enumerate(W._WIKILINK.finditer(body), start=1):
        links.append({'ordinal': i, 'section_ordinal': sum(1 for s in starts if s < m.start()),
                      'raw_target': m.group(1), 'anchor_text': m.group(2)})
    return out, links


def _passages(W, article, blob, n_sections, page_uid):
    """The page's passages (chunker.py), with offsets into its file as committed. The body the site parses
    must be the file after its frontmatter, character for character, or the offsets would not hold."""
    text = blob.decode('utf-8')
    m = W._FRONTMATTER.match(text)
    offset = m.end() if m else 0
    if text[offset:] != article['body']:
        raise LoadError(f'{article["slug"]}: the body the site reads differs from the file after its '
                        'frontmatter (CRLF line endings?); passage offsets would not hold')
    try:
        cuts = chunker.chunk(article['body'], n_sections)
    except chunker.ChunkError as e:
        raise LoadError(f'{article["slug"]}: {e}; passages cannot be placed in sections')
    out = []
    for i, c in enumerate(cuts, start=1):
        start, end = offset + c['start'], offset + c['end']
        passage = text[start:end]
        out.append({'page_uid': page_uid, 'ordinal': i, 'section_ordinal': c['section_ordinal'],
                    'text': passage, 'word_count': c['word_count'],
                    'text_sha256': hashlib.sha256(passage.encode('utf-8')).digest(),
                    'chunker_version': chunker.CHUNKER_VERSION,
                    'source_start_offset': start, 'source_end_offset': end})
    return out


def _bibliography(repo, commit, articles, uids):
    """The bibliography exactly as the site builds it (app/bibliography.py, Bibliography), from the same
    pages and the overrides and id lock at the same commit, as rows for the stage tables, plus problems.
    No links are added to pages (link_pages only changes rendered HTML)."""
    B, _ = _app_module('bibliography')
    with tempfile.TemporaryDirectory() as tmp:
        paths = {}
        for name in ('overrides.json', 'ids.lock.json'):
            try:
                data = git(repo, 'show', f'{commit}:{BIB_DIR}/{name}')
            except LoadError:      # absent at this commit: the module treats a missing file as empty
                paths[name] = None
                continue
            paths[name] = Path(tmp) / name
            paths[name].write_bytes(data)
        try:
            bib = B.Bibliography(articles, overrides_path=paths['overrides.json'], lock_path=paths['ids.lock.json'])
        except Exception as e:
            raise LoadError(f'the site cannot build its bibliography: {type(e).__name__}: {e}')
    problems = []
    sha = lambda s: hashlib.sha256(s.encode('utf-8')).digest()  # noqa: E731
    text_or_none = lambda v: None if v in (None, '') else str(v)  # noqa: E731
    works, authors, urls = [], [], []
    for w in bib.works.values():
        works.append({'work_key': w['id'], 'title': w['title'] or '', 'year': w['year'],
                      'container': text_or_none(w['container']), 'container_type': w['container_type'],
                      'volume': text_or_none(w['volume']), 'issue': text_or_none(w['issue']),
                      'page_range': text_or_none(w['pages']), 'edition': text_or_none(w['edition']),
                      'doi': w['doi'] or None, 'arxiv': w['arxiv'] or None, 'et_al': bool(w['et_al']),
                      'verification': w['verification']})
        authors += [{'work_key': w['id'], 'ordinal': i, 'author': a} for i, a in enumerate(w['authors'], 1)]
        urls += [{'work_key': w['id'], 'ordinal': i, 'url': u, 'url_sha256': sha(u),
                  'norm_url_sha256': sha(B.norm_url(u))} for i, u in enumerate(w['urls'], 1)]
        if not _SLUG.match(w['id']):
            problems.append(f'bibliography: work id {w["id"]!r} holds characters outside a-z, 0-9 and -')
    aliases = [{'old_key': old, 'work_key': new} for old, new in sorted(bib.aliases.items()) if new in bib.works]
    citations, locators = [], []
    for slug, refs in bib.page_refs.items():
        for rec in refs:
            ordinal = rec['position'] + 1
            status = rec.get('read_status')
            if status is not None and status not in READ_STATUSES:
                problems.append(f'{slug}: References entry {ordinal} has read status {status!r}, '
                                f'not one of {sorted(READ_STATUSES)}')
            citations.append({'page_uid': uids.get(slug), 'ordinal': ordinal, 'work_key': rec.get('work'),
                              'entry_text': rec['raw'], 'read_status': status,
                              'is_note': rec['kind'] == 'note', 'parse_error': rec.get('error'),
                              'subsection': rec.get('subsection'), 'body_line': rec['line']})
            parts = [p.strip() for p in (rec.get('locator') or '').split(';')]
            locators += [{'page_uid': uids.get(slug), 'citation_ordinal': ordinal, 'ordinal': i, 'locator': p}
                         for i, p in enumerate([p for p in parts if p], 1)]
    # The keys Bibliography._match_notes indexes a page's source by, computed with the module's own patterns.
    sources = []
    for slug, a in articles.items():
        src = a.get('source') or ''
        if not src:
            continue
        m_arxiv, m_doi = B._ARXIV.search(src), B._DOI.search(src)
        sources.append({'page_uid': uids.get(slug), 'norm_url_sha256': sha(B.norm_url(src)),
                        'arxiv': m_arxiv.group(1) if m_arxiv else None,
                        'doi': B._strip_url_punct(m_doi.group(1)).lower() if m_doi else None})
    return {'works': works, 'work_authors': authors, 'work_urls': urls, 'work_aliases': aliases,
            'citations': citations, 'citation_locators': locators, 'note_sources': sources}, problems


def parse_ledger(repo, commit):
    """docs/review-ledger.tsv at the commit, one dict per row, with its line number and exact text. A file
    absent at the commit has no rows. Every row must parse: a row that cannot is reported, not skipped, so
    no review is silently lost. Returns (rows, problems)."""
    try:
        data = git(repo, 'show', f'{commit}:{LEDGER_PATH}').decode('utf-8')
    except LoadError:
        return [], []
    lines = data.split('\n')
    if lines and lines[-1] == '':
        lines.pop()                                   # the newline that ends the last row
    problems = []
    header = lines[0].split('\t') if lines else []
    if header not in LEDGER_HEADERS:
        return [], [f'{LEDGER_PATH}: unexpected header {header!r}']
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        fields = line.split('\t')
        where = f'{LEDGER_PATH} line {number}'
        if len(fields) not in (len(LEDGER_FIELDS), len(LEDGER_FIELDS) + 1, len(LEDGER_FIELDS) + 2):
            problems.append(f'{where}: {len(fields)} fields')
            continue
        fields += [''] * (len(LEDGER_FIELDS) + 2 - len(fields))   # a row from before the hash columns
        date, slug, pass_name, reviewer, checks, verdict, notes, digest, review_hex = fields
        try:
            review_date = dt.date.fromisoformat(date)
        except ValueError:
            problems.append(f'{where}: date {date!r} is not YYYY-MM-DD')
            continue
        if verdict not in VERDICTS:
            problems.append(f'{where}: verdict {verdict!r}')
        if digest and not _HEX64.match(digest):
            problems.append(f'{where}: content_sha256 {digest!r} is not 64 lowercase hex digits')
        if review_hex and not _HEX64.match(review_hex):
            problems.append(f'{where}: review_sha256 {review_hex!r} is not 64 lowercase hex digits')
        if review_hex and not digest:
            problems.append(f'{where}: review_sha256 without a content_sha256')
        for name, value, limit in (('page', slug, 200), ('pass', pass_name, 100), ('reviewer', reviewer, 200)):
            if len(value) > limit:
                problems.append(f'{where}: {name} longer than {limit} characters')
        rows.append({'source_line': number, 'row_text': line, 'review_date': review_date, 'page_slug': slug,
                     'pass_name': pass_name, 'reviewer': reviewer, 'checks': checks, 'verdict': verdict,
                     'notes': notes,
                     'recorded_content_sha256': bytes.fromhex(digest) if _HEX64.match(digest) else None,
                     'recorded_review_sha256': bytes.fromhex(review_hex) if _HEX64.match(review_hex) else None})
    return rows, problems


def _tsv_at(repo, commit, path):
    """The rows of a TSV file at the commit as dicts, as metrics.read_tsv reads it (blank and # lines skipped,
    the first other line is the header); None when the file is absent."""
    try:
        data = git(repo, 'show', f'{commit}:{path}').decode('utf-8')
    except LoadError:
        return None
    lines = [line.rstrip('\r') for line in data.split('\n')]
    lines = [line for line in lines if line.strip() and not line.startswith('#')]
    if not lines:
        return []
    head = lines[0].split('\t')
    return [dict(zip(head, line.split('\t')), _fields=len(line.split('\t')), _width=len(head)) for line in lines[1:]]


def definition_sha256(query_text, need):
    """The hash that identifies a query's wording (search.query_version.definition_sha256)."""
    return hashlib.sha256(f'{query_text}\x1f{need or ""}'.encode('utf-8')).digest()


def parse_search(repo, commit):
    """The search evaluation files at the commit: queries (with their wording hashed), judgment sets and
    judgments (with reasons from each set's judging notes). Returns (rows, problems); absent files give no
    rows. The query ids and splits are the ones tools/search/eval/metrics.py gives."""
    problems, queries = [], []
    for set_name, path in QUERY_FILES.items():
        if set_name == 'legacy':
            # queries.tsv has no header: "query<TAB>slug" lines, the first half tune and the rest held.
            try:
                data = git(repo, 'show', f'{commit}:{path}').decode('utf-8')
            except LoadError:
                continue
            pairs = [line.rstrip('\r').split('\t') for line in data.split('\n')
                     if line.strip() and not line.startswith('#')]
            half = len(pairs) // 2
            for i, pair in enumerate(pairs):
                if len(pair) != 2:
                    problems.append(f'{path}: query {i + 1} has {len(pair)} fields')
                    continue
                queries.append({'query_id': f'L{i + 1:02d}', 'set_name': 'legacy',
                                'split': 'tune' if i < half else 'held', 'section': 'wiki', 'stratum': None,
                                'source': None, 'target_slug': pair[1], 'query_text': pair[0], 'need': None})
            continue
        rows = _tsv_at(repo, commit, path)
        for r in rows or []:
            if r['_fields'] != r['_width']:
                problems.append(f'{path}: {r.get("qid")!r} has {r["_fields"]} fields, not {r["_width"]}')
                continue
            queries.append({'query_id': r['qid'], 'set_name': set_name, 'split': r['split'],
                            'section': r.get('section') or None, 'stratum': r.get('stratum') or None,
                            'source': r.get('source') or None,
                            'target_slug': r.get('slug') if set_name == 'known' else None,
                            'query_text': r['query'], 'need': r.get('need') or None})
    seen = set()
    for q in queries:
        q['definition_sha256'] = definition_sha256(q['query_text'], q['need'])
        if q['query_id'] in seen:
            problems.append(f'query {q["query_id"]} appears twice')
        seen.add(q['query_id'])
        if q['split'] not in ('tune', 'held'):
            problems.append(f'query {q["query_id"]}: split {q["split"]!r}')
        if not q['query_text'].strip():
            problems.append(f'query {q["query_id"]}: empty query')

    sets = []
    for r in _tsv_at(repo, commit, JUDGMENT_SETS_PATH) or []:
        if r['_fields'] != r['_width'] or r['_width'] != 5:
            problems.append(f'{JUDGMENT_SETS_PATH}: {r.get("name")!r} has {r["_fields"]} fields; expected '
                            'name, judge, created, notes, protocol')
            continue
        try:
            created = dt.date.fromisoformat(r.get('created', ''))
        except ValueError:
            problems.append(f'{JUDGMENT_SETS_PATH}: {r.get("name")!r}: created {r.get("created")!r} is not YYYY-MM-DD')
            continue
        if not _SLUG.match(r.get('name', '')):
            problems.append(f'{JUDGMENT_SETS_PATH}: set name {r.get("name")!r} may hold only a-z, 0-9 and -')
        sets.append({'name': r['name'], 'judge': r['judge'], 'protocol': r['protocol'], 'created': created,
                     'notes_path': r.get('notes') or None})
    set_names = {s['name'] for s in sets}

    judgments, keys = [], {}
    for n, r in enumerate(_tsv_at(repo, commit, QRELS_PATH) or [], start=1):
        where = f'{QRELS_PATH} row {n}'
        judge, qid, slug = r.get('judge', ''), r.get('qid', ''), r.get('slug', '')
        if judge not in set_names:
            problems.append(f'{where}: judge {judge!r} has no row in {JUDGMENT_SETS_PATH}')
        if qid not in seen:
            problems.append(f'{where}: query {qid!r} is in no query file')
        if r.get('grade') not in ('0', '1', '2', '3'):
            problems.append(f'{where}: grade {r.get("grade")!r} is not 0, 1, 2 or 3')
            continue
        if (judge, qid, slug) in keys:
            problems.append(f'{where}: {judge} judged {qid} {slug} twice')
            continue
        keys[(judge, qid, slug)] = len(judgments)
        judgments.append({'judgment_set_name': judge, 'query_id': qid, 'page_slug': slug, 'grade': int(r['grade']),
                          'reason': None})

    # Reasons: a notes line names one or more queries and pages; the reason goes to each of those judgments
    # in the set. Lines that name no judgment of the set (method notes, groups such as "system cards") are
    # about the set as a whole and are left in the file.
    for s in sets:
        if not s['notes_path']:
            continue
        try:
            notes = git(repo, 'show', f'{commit}:{s["notes_path"]}').decode('utf-8')
        except LoadError:
            problems.append(f'{JUDGMENT_SETS_PATH}: {s["name"]}: notes file {s["notes_path"]} is missing')
            continue
        for line in notes.split('\n'):
            m = _NOTE_LINE.match(line.rstrip('\r').strip())
            if not m:
                continue
            for qid in m.group(1).split('/'):
                for slug in m.group(2).split(' / '):
                    i = keys.get((s['name'], qid, slug.strip()))
                    if i is not None:
                        old = judgments[i]['reason']
                        judgments[i]['reason'] = f'{old} {m.group(3)}' if old else m.group(3)

    for name, table in (('query', queries), ('judgment set', sets), ('judgment', judgments)):
        for row in table:
            for key, value in row.items():
                limit = SEARCH_LIMITS.get(key)
                if limit and isinstance(value, str) and len(value) > limit:
                    problems.append(f'search {name}: {key} longer than {limit} characters: {value[:60]!r}')
    return {'queries': queries, 'judgment_sets': sets, 'judgments': judgments}, problems


HISTORY_FORMAT = 1


def touched_paths(repo, base, commit):
    """Every path under app/content/ that a commit in base..commit lists, with the flags `file_history` reads
    history with (`--diff-merges=combined`: a merge lists a path only when its text matches no parent), both sides of
    a rename included."""
    out = git(repo, 'log', '--diff-merges=combined', '--raw', '--no-abbrev', '--format=', f'{base}..{commit}',
              '--', 'app/content/').decode('utf-8')
    return {path for line in out.splitlines() if line.startswith(':') for path in line.split('\t')[1:]}


def page_histories(repo, commit, pages, cache=None):
    """{slug: file_history} for the pages, reusing a cached history wherever it must be the same.

    `git log --follow commit -- path` lists the commits reachable from `commit` that change the file. When the cached
    commit P is an ancestor of `commit`, those are P's own plus any in P..commit; a path that no commit in P..commit
    lists (touched_paths) has none there, so its history at `commit` is its history at P. Every other page, and every
    page when the cache is missing, unreadable, of another parser version or not an ancestor, is read again with one
    `git log --follow` per file, several at once. parse() still checks that each history's newest revision holds the
    page's current text."""
    path = Path(cache) / 'history.json.gz' if cache else None
    key = hashlib.sha256((parser_version() + _LOG_FORMAT).encode('utf-8')).hexdigest()[:16]
    reuse = {}
    if path is not None and path.exists():
        try:
            with gzip.open(path, 'rt', encoding='utf-8') as f:
                data = json.load(f)
            if data.get('format') == HISTORY_FORMAT and data.get('key') == key:
                base = data['commit']
                if base == commit:
                    reuse = data['pages']
                else:
                    git(repo, 'merge-base', '--is-ancestor', base, commit)   # raises when it is not
                    touched = touched_paths(repo, base, commit)
                    reuse = {p: h for p, h in data['pages'].items() if p not in touched}
        except (OSError, ValueError, KeyError, TypeError, AttributeError, LoadError) as e:
            print(f'history cache: not used ({type(e).__name__})')
            reuse = {}
    todo = [p for p in pages if not isinstance(reuse.get(p['path']), list)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        computed = dict(zip([p['slug'] for p in todo], pool.map(lambda p: file_history(repo, commit, p['path']), todo)))
    histories = {p['slug']: computed[p['slug']] if p['slug'] in computed else reuse[p['path']] for p in pages}
    if path is not None:
        print(f'  history: {len(pages) - len(todo)} pages from the cache, {len(todo)} read from git')
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + '.tmp')
            with gzip.open(tmp, 'wt', encoding='utf-8', compresslevel=6) as f:
                json.dump({'format': HISTORY_FORMAT, 'key': key, 'commit': commit,
                           'pages': {p['path']: histories[p['slug']] for p in pages}}, f, separators=(',', ':'))
            os.replace(tmp, path)
        except OSError as e:   # the cache only saves time
            print(f'history cache: not written ({type(e).__name__})')
    return histories


def parse(repo, commit, cache=None):
    """The whole source at one commit, validated: a dict of rows for the stage tables. `cache`: a directory kept
    between runs (the publishing job's, pipeline redesign change 5) for the render cache and the page histories;
    either only saves time, and a missing or unusable one gives the same rows."""
    W, _ = _wiki_module()
    problems = []
    tree = git(repo, 'ls-tree', '-r', commit, '--', *[f'app/content/{s}/' for s in SECTIONS]).decode()
    files = {}
    for line in tree.splitlines():
        meta, path = line.split('\t', 1)
        parts = path.split('/')
        if len(parts) == 4 and parts[3].endswith('.md') and parts[2] in SECTIONS:
            files[path] = meta.split()[2]
    try:
        lock = read_lock(git(repo, 'show', f'{commit}:{LOCK_PATH}').decode('utf-8'))
    except LoadError:
        raise LoadError(f'{LOCK_PATH} is missing at {commit}')
    try:
        aliases = slug_aliases(git(repo, 'show', f'{commit}:app/routes.py').decode('utf-8'))
    except LoadError:
        aliases = {}
    content = blobs(repo, files.values())

    with tempfile.TemporaryDirectory() as tmp:
        for path, blob in files.items():
            target = Path(tmp) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content[blob])
        W.SECTIONS = {s: Path(tmp) / 'app' / 'content' / s for s in SECTIONS}
        render = Path(cache) / 'render.json.gz' if cache else None
        try:
            wiki = W.Wiki(cache=render)
        except ValueError as e:
            raise LoadError(f'the site cannot load the pages: {e}')
        articles = wiki.articles
        if render is not None:
            try:
                W.render_cache.write_pages(wiki, render)
            except Exception as e:   # noqa: BLE001 - the cache only saves time
                print(f'render cache: not written ({type(e).__name__})', file=sys.stderr)
        raw_meta = {slug: W._parse((Path(tmp) / f'app/content/{a["section"]}/{slug}.md')
                                   .read_text(encoding='utf-8'))[0] for slug, a in articles.items()}

    uids = {}
    for slug in articles:
        entry = lock.get(slug)
        if entry is None or entry.get('retired'):
            problems.append(f'{slug}: no active entry in {LOCK_PATH} (run tools/db/update_page_lock.py)')
        else:
            uids[slug] = str(uuid.UUID(entry['uid']))
    if len(set(uids.values())) != len(uids):
        problems.append(f'two pages share a uid in {LOCK_PATH}')

    pages, tags, sections, links, passages = [], [], [], [], []
    for slug, a in articles.items():
        meta = raw_meta[slug]
        path = f'app/content/{a["section"]}/{slug}.md'
        try:
            note_date = dt.date.fromisoformat(a['date']) if a['date'] else None
        except ValueError:
            problems.append(f'{slug}: date {a["date"]!r} is not YYYY-MM-DD')
            note_date = None
        order = meta.get('order', '')
        page = {
            'page_uid': uids.get(slug), 'section': a['section'], 'slug': slug, 'type': a['type'],
            # topic_slug holds the page's parent (the column predates `parent:`); course is no longer written.
            'title': a['title'], 'summary': a['summary'] or None, 'topic_slug': a['parent'] or None,
            'course': None, 'sort_order': int(order) if order.isdigit() else None,
            'note_date': note_date, 'authors_text': a['authors'] or None, 'source_url': a['source'] or None,
            'content_sha256': hashlib.sha256(content[files[path]]).digest(),
            'review_sha256': review_digest(content[files[path]]), 'blob': files[path], 'path': path,
        }
        if not _SLUG.match(slug):
            problems.append(f'{slug}: a slug may hold only a-z, 0-9 and -')
        if a['type'] not in ('article', 'topic'):
            problems.append(f'{slug}: unknown type {a["type"]!r}')
        try:
            secs, lks = _sections_and_links(W, a)
        except LoadError as e:
            problems.append(str(e))
            continue
        page['word_count'] = sum(s['word_count'] for s in secs)
        try:
            passages += _passages(W, a, content[files[path]], len(secs), page['page_uid'])
        except LoadError as e:
            problems.append(str(e))
            continue
        pages.append(page)
        tags += [{'page_uid': page['page_uid'], 'tag_name': t} for t in dict.fromkeys(a['tags'])]
        sections += [dict(s, page_uid=page['page_uid']) for s in secs]
        links += [dict(link, page_uid=page['page_uid']) for link in lks]
    for row in pages + sections + links + tags:
        for key, value in row.items():
            limit = LIMITS.get('tag' if key == 'tag_name' else key)
            if limit and isinstance(value, str) and len(value) > limit:
                problems.append(f'{row.get("slug") or row["page_uid"]}: {key} longer than {limit} characters')
    bib_rows, bib_problems = _bibliography(repo, commit, articles, uids)
    problems += bib_problems
    ledger, ledger_problems = parse_ledger(repo, commit)
    problems += ledger_problems
    search_rows, search_problems = parse_search(repo, commit)
    problems += search_problems
    for name, table in bib_rows.items():
        for row in table:
            for key, value in row.items():
                limit = BIB_LIMITS.get(key)
                if limit and isinstance(value, str) and len(value) > limit:
                    problems.append(f'bibliography {name}: {key} longer than {limit} characters: {value[:60]!r}')
    if problems:
        raise LoadError('validation failed:\n  ' + '\n  '.join(problems))

    histories = page_histories(repo, commit, pages, cache)
    blob_bytes = blobs(repo, {r['git_blob_sha'] for h in histories.values() for r in h})
    revisions, routes = [], {}
    for p in pages:
        history = histories[p['slug']]
        if not history or history[0]['git_blob_sha'] != p['blob']:
            problems.append(f'{p["slug"]}: the last commit in its history does not hold its current text')
            continue
        p['head_commit_sha'] = history[0]['git_commit_sha']
        for r in history:
            revisions.append(dict(r, page_uid=p['page_uid'],
                                  content_sha256=hashlib.sha256(blob_bytes[r['git_blob_sha']]).digest(),
                                  review_sha256=review_digest(blob_bytes[r['git_blob_sha']])))
        # Former routes from the file's own history (oldest first, so the newest claim wins below).
        for r in reversed(history):
            parts = r['source_path'].split('/')
            if len(parts) == 4 and parts[:2] == ['app', 'content'] and parts[3].endswith('.md'):
                routes[f'/{parts[2]}/{parts[3][:-3]}'] = p['page_uid']
    if problems:
        raise LoadError('validation failed:\n  ' + '\n  '.join(problems))
    by_slug = {p['slug']: p for p in pages}
    for old, new in aliases.items():         # renamed slugs from app/routes.py
        if new in by_slug:
            routes[f'/{by_slug[new]["section"]}/{old}'] = by_slug[new]['page_uid']
    live = {f'/{p["section"]}/{p["slug"]}' for p in pages}
    page_aliases = [{'old_route': r, 'page_uid': u} for r, u in sorted(routes.items()) if r not in live]
    return {'pages': pages, 'tags': tags, 'sections': sections, 'links': links, 'passages': passages,
            'revisions': revisions, 'aliases': page_aliases, **bib_rows, 'ledger': ledger, **search_rows}


# ---------------------------------------------------------------------------------------------------------
# The snapshot (the parse, as app/warehouse_load.py applies it) and the load
# ---------------------------------------------------------------------------------------------------------

def schema_version(repo, commit):
    """The number of the latest migration at the commit the snapshot's rows need (0 for a repository without
    migrations, such as the tests' small ones)."""
    names = git(repo, 'ls-tree', '--name-only', commit, '--', f'{MIGRATIONS_DIR}/').decode().split()
    ids = [int(Path(n).name[:4]) for n in names if Path(n).name[:4].isdigit() and n.endswith('.sql')]
    # A migration the rows do not need (WL.OPTIONAL_SCHEMA: 0010, the watermark, switches on when it is applied) does
    # not hold the load back: a deploy before it is applied still loads, as before.
    return max([i for i in ids if i not in WL.OPTIONAL_SCHEMA], default=0)


def compatibility_version(repo, commit):
    """The commit's app/content/COMPATIBILITY (app/manifest.py; 1 without the file), recorded in the snapshot so a
    loader whose code supports less refuses it (app/warehouse_load.py, incompatible)."""
    try:
        names = git(repo, 'ls-tree', '--name-only', commit, '--', 'app/content/COMPATIBILITY').decode().split()
        if not names:
            return 1
        return int(git(repo, 'show', f'{commit}:app/content/COMPATIBILITY').decode('ascii').strip())
    except LoadError:
        raise
    except (OSError, ValueError) as e:   # git missing, or a malformed file (UnicodeDecodeError is a ValueError)
        raise LoadError(f'app/content/COMPATIBILITY at {commit[:7]} cannot be read: {type(e).__name__}: {e}') from None


def refuse_incompatible(sha, compatibility):
    """Raise LoadError when this code may not load content of that compatibility (app/warehouse_load.py, incompatible):
    one rule for a manual load of a commit and of a snapshot."""
    why = WL.incompatible({'compatibility_version': compatibility})
    if why:
        raise LoadError(f'{sha[:7]} refused: {why}')


# The oldest content this parser reads from source. Compatibility 1 (before the tree migration, release 3) placed pages
# by `topic:` and `course:`, which app/wiki.py no longer reads: parsed here they would lose their place silently.
MIN_SOURCE_COMPATIBILITY = 2


def refuse_unparseable(sha, compatibility):
    """Raise LoadError when this parser cannot read the commit's content faithfully (older than
    MIN_SOURCE_COMPATIBILITY). Snapshots already made of such a commit still load (load_snapshot)."""
    if isinstance(compatibility, int) and compatibility < MIN_SOURCE_COMPATIBILITY:
        raise LoadError(f'{sha[:7]} refused: its content is compatibility {compatibility} (pages placed by topic: and '
                        f'course:), which this parser no longer reads (it needs {MIN_SOURCE_COMPATIBILITY}); load the '
                        "snapshot its deploy made (--from-snapshot), or parse it with that commit's tools/db/load.py")


def hash_predecessors(repo, commit):
    """The commit's app/content/hash-predecessors.json ({new hash: previous hash}, app/suppression.py); {} without
    the file."""
    sup, _ = _app_module('suppression')
    names = git(repo, 'ls-tree', '--name-only', commit, '--', sup.PREDECESSORS).decode().split()
    if not names:
        return {}
    try:
        return sup.parse_predecessors(git(repo, 'show', f'{commit}:{sup.PREDECESSORS}'), sup.PREDECESSORS)
    except ValueError as e:
        raise LoadError(f'{e} at {commit[:7]}') from None


MAIN_REFS = ('origin/main', 'main')


def main_depth(repo, commit):
    """The commit's first-parent depth on main (`git rev-list --count --first-parent`, as the deploy's .commit-depth
    and the published pointer count it), or None when the commit is not on the first-parent line of any main ref this
    repository has (a branch commit, merged or not, or a local one: its count would not be comparable with main's) or
    git cannot answer."""
    for ref in MAIN_REFS:
        try:
            line = git(repo, 'rev-list', '--first-parent', f'{ref}^{{commit}}', '--').decode().split()
        except LoadError:   # no such ref here
            continue
        if commit in line:
            return len(line) - line.index(commit)   # rev-list lists newest first; the root commit counts 1
    return None


def build_snapshot(repo=REPO, commit='HEAD', say=print, cache=None):
    """Parse a commit: (header, rows) as the snapshot file holds them."""
    if git(repo, 'rev-parse', '--is-shallow-repository').decode().strip() == 'true':
        raise LoadError('shallow clone: page histories would be cut short (fetch the full history)')
    sha = git(repo, 'rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip()
    compatibility = compatibility_version(repo, sha)
    refuse_unparseable(sha, compatibility)
    t0 = time.perf_counter()
    src = parse(repo, sha, cache)
    say(f'  parsed {len(src["pages"])} pages, {len(src["sections"])} sections, {len(src["links"])} links, '
        f'{len(src["passages"])} passages, {len(src["revisions"])} revisions, {len(src["works"])} works, '
        f'{len(src["citations"])} References entries, {len(src["ledger"])} ledger rows, '
        f'{len(src["queries"])} search queries, {len(src["judgments"])} judgments '
        f'in {time.perf_counter() - t0:.1f} s')
    rows = WL.tables(src)
    # The rows need this loader's columns (WL.MIN_SCHEMA) even for a commit from before its latest migration.
    return WL.header(sha, parser_version(), max(schema_version(repo, sha), WL.MIN_SCHEMA), rows,
                     compatibility, mechanical_commits(repo, sha), hash_predecessors(repo, sha),
                     main_depth(repo, sha)), rows


def mechanical_commits(repo, commit):
    """The commits listed in the commit's app/content/.mechanical-commits (app/lastmod.py): their revisions are marked
    mechanical. Empty without the file."""
    LM = _app_module('lastmod')[0]
    names = git(repo, 'ls-tree', '--name-only', commit, '--', LM.MECHANICAL).decode().split()
    if not names:
        return frozenset()
    try:
        return LM.parse_mechanical(git(repo, 'show', f'{commit}:{LM.MECHANICAL}').decode('utf-8'))
    except ValueError as e:
        raise LoadError(str(e)) from None


def suppression_record(repo=REPO, path=None, environ=None):
    """(version, hashes) the load refuses (app/warehouse_load.py, without_redacted): the record file `path`, else the
    repository's git mirror, united with the authoritative blob record when a store is configured (STORE_SAS_URL or
    STORE_DIR in the environment; tools/redact.py records there). Raises LoadError when either cannot be read."""
    import os
    environ = os.environ if environ is None else environ
    sup, _ = _app_module('suppression')
    record = WL.suppressed_hashes(Path(path) if path else Path(repo) / 'app' / 'content' / 'suppressed.json')
    if environ.get('STORE_SAS_URL') or environ.get('STORE_DIR'):
        BP, _ = _app_module('blob_provider')
        try:
            store = BP.explicit_store(environ)   # whatever STORE says: never the mirror alone when a store is set
            data = store.get(BP.RECORD)[0]
            blob = sup.parse(data, BP.RECORD) if data is not None else None
        except (OSError, ValueError) as e:   # never the URL in the message
            raise LoadError(f'the blob suppression record cannot be read ({type(e).__name__})') from None
        if blob is not None:
            record = sup.cover(record, blob)
    return record


def _locked_run(eng, sha, pv, source, allow_mass_retire, fail_hook, say, repo=REPO, record=None, mechanical=None,
                predecessors=None, depth=None, allow_rollback=False):
    # Redacted pages' text is refused (app/warehouse_load.py, without_redacted); the load records the suppression
    # version with its parser version (WL.keyed), as the site's loads do, so a site never repeats it.
    version, suppressed = record if record is not None else suppression_record(repo)
    WL.require_schema(eng)      # refused before a load is recorded
    with WL.applock(eng, WL.LOCAL_LOCK_WAIT_MS) as got:
        if not got:
            raise LoadError(f'another load held the load lock for {WL.LOCAL_LOCK_WAIT_MS // 60000} minutes')
        return WL.run(eng, sha, WL.keyed(pv, version), source, allow_mass_retire, fail_hook, say,
                      suppressed=suppressed, mechanical=mechanical, predecessors=predecessors, commit_depth=depth,
                      allow_rollback=allow_rollback)


def load(eng, repo=REPO, commit='HEAD', allow_mass_retire=False, fail_hook=None, quiet=False, allow_rollback=False):
    """Load one commit: parse it, pass the parse through the snapshot format (as a deploy does), and apply it.
    Returns the meta.load row as a dict; raises LoadError (after recording it)."""
    say = (lambda *a: None) if quiet else print
    sha = git(repo, 'rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip()
    compatibility = compatibility_version(repo, sha)
    refuse_incompatible(sha, compatibility)
    refuse_unparseable(sha, compatibility)

    def source():
        head, rows = build_snapshot(repo, sha, say)
        return WL.read_snapshot_bytes(WL.snapshot_bytes(head, rows))[1]
    return _locked_run(eng, sha, parser_version(), source, allow_mass_retire, fail_hook, say, repo=repo,
                       mechanical=mechanical_commits(repo, sha), predecessors=hash_predecessors(repo, sha),
                       depth=main_depth(repo, sha), allow_rollback=allow_rollback)


def load_snapshot(eng, path, allow_mass_retire=False, quiet=False, allow_rollback=False, repo=REPO):
    """Apply a snapshot file (as the site does at startup, but always, and waiting for the lock). Its commit depth is
    the header's, else counted in `repo` (a snapshot written before headers carried it)."""
    say = (lambda *a: None) if quiet else print
    head = WL.read_header(path)
    refuse_incompatible(head['git_sha'], head.get('compatibility_version', 1))
    rows = WL.read_snapshot(path)[1]     # a layout this code cannot read is refused before a load is recorded
    depth = WL.snapshot_depth(head)
    if depth is None:
        depth = main_depth(repo, head['git_sha'])
    return _locked_run(eng, head['git_sha'], head['parser_version'], lambda: rows, allow_mass_retire, None, say,
                       mechanical=head.get('mechanical_commits'), predecessors=head.get('hash_predecessors'),
                       depth=depth, allow_rollback=allow_rollback)


def backfill_depth(eng, repo=REPO, say=print):
    """Record the commit depth (`main_depth`) of succeeded loads that have none (those made before 0010, or by an older
    loader since), under the load lock. A commit not on main stays NULL (unknown). Returns how many rows were set."""
    from sqlalchemy import text
    WL.require_schema(eng, WL.WATERMARK_SCHEMA)
    with WL.applock(eng, WL.LOCAL_LOCK_WAIT_MS) as got:
        if not got:
            raise LoadError(f'another load held the load lock for {WL.LOCAL_LOCK_WAIT_MS // 60000} minutes')
        with eng.connect() as conn:
            todo = conn.execute(text("SELECT load_id, git_sha FROM meta.[load] WHERE status = 'succeeded' "
                                     'AND commit_depth IS NULL ORDER BY load_id')).all()
        depths = {}
        for _, sha in todo:
            if sha not in depths:
                depths[sha] = main_depth(repo, sha)
        n = 0
        with eng.begin() as conn:
            for load_id, sha in todo:
                if depths[sha] is not None:
                    n += conn.execute(text('UPDATE meta.[load] SET commit_depth = :d WHERE load_id = :lid '
                                           'AND commit_depth IS NULL'), {'d': depths[sha], 'lid': load_id}).rowcount
    unknown = sorted({sha[:7] for sha, d in depths.items() if d is None})
    say(f'commit depth recorded for {n} of {len(todo)} succeeded loads'
        + (f'; not on main (left unknown): {", ".join(unknown)}' if unknown else ''))
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--commit', default='HEAD')
    ap.add_argument('--repo', default=str(REPO))
    ap.add_argument('--allow-mass-retire', action='store_true',
                    help=f'allow a load to retire more than {RETIRE_LIMIT * 100:.0f}%% of the active pages')
    ap.add_argument('--snapshot', metavar='FILE', help='parse only: write the snapshot to FILE (no database)')
    ap.add_argument('--cache', metavar='DIR', help='with --snapshot: a directory kept between runs for the render '
                                                   'cache and the page histories (only saves time)')
    ap.add_argument('--from-snapshot', metavar='FILE', help='apply the snapshot in FILE instead of parsing')
    ap.add_argument('--allow-rollback', action='store_true',
                    help='load even a commit older than the latest successful load (the commit-depth watermark)')
    ap.add_argument('--backfill-depth', action='store_true',
                    help='record the commit depth of earlier succeeded loads that have none (after migration 0010)')
    ap.add_argument('--suppressed', metavar='FILE',
                    help="the suppression record whose pages' text is left out (default: the repository's mirror, "
                         'with the blob record when a store is configured)')
    args = ap.parse_args(argv)
    try:
        if args.snapshot:
            t0 = time.perf_counter()
            head, rows = build_snapshot(args.repo, args.commit, cache=args.cache)
            # Redacted text never enters a snapshot (the publisher stores it as a blob); APPLY refuses it again.
            # A rewritten page's text is refused too when its previous text is redacted (hash_predecessors).
            # (the commit's map united with this checkout's: an older commit may lack it; WL.refusal_set)
            refused = WL.refusal_set(suppression_record(args.repo, args.suppressed)[1],
                                     head.get('hash_predecessors'))
            rows, gone = WL.without_redacted(rows, refused)
            if gone:
                head = WL.header(head['git_sha'], head['parser_version'], head['schema_version'], rows,
                                 head['compatibility_version'], head.get('mechanical_commits'),
                                 head.get('hash_predecessors'), head.get('commit_depth'))   # counts
                print(f'  {len(gone)} redacted pages: their text left out')
            size = WL.write_snapshot(args.snapshot, head, rows)
            print(f'snapshot: {head["git_sha"]} (schema {head["schema_version"]:04d}, {head["parser_version"]}) '
                  f'in {args.snapshot}: {size // 1024} KB, {time.perf_counter() - t0:.1f} s')
            return 0
        from common import engine
        if args.backfill_depth:
            backfill_depth(engine(), args.repo)
        elif args.from_snapshot:
            load_snapshot(engine(), args.from_snapshot, args.allow_mass_retire, allow_rollback=args.allow_rollback,
                          repo=args.repo)
        else:
            load(engine(), args.repo, args.commit, args.allow_mass_retire, allow_rollback=args.allow_rollback)
    except WL.NotNewer as e:   # the watermark: nothing recorded
        print(f'load refused ({e.status}): {e}')
        return 1
    except LoadError as e:
        print(f'load failed: {e}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())


