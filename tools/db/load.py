"""Load the site's pages, bibliography, review ledger and search evaluation from git into the warehouse
(content.*, bib.*, review.* and search.*; migrations 0002 to 0006).

    .venv\\Scripts\\python.exe tools\\db\\load.py                   # load HEAD of this repository
    .venv\\Scripts\\python.exe tools\\db\\load.py --commit <sha>    # load another commit
    .venv\\Scripts\\python.exe tools\\db\\load.py --allow-mass-retire

The database is the one in DB_URL, or else APPSETTING_SQL_CONNECTION_STRING (see common.py).

A reconciling load (docs/db-schema-draft.md, decision 4):

1. Record the attempt in meta.load as 'running', and check meta.table_class: every table the load
   reconciles must be classed 'derived' or 'imported' (never 'authoritative').
2. Parse the whole source at one commit, read from git objects, not the working tree, so uncommitted edits
   never leak in. Pages are parsed by the site's own loader (app/wiki.py), so the warehouse and the site
   cannot disagree. Identity comes from app/content/pages.lock.json at that commit; history from
   `git log --follow` per file. Passages are cut by tools/db/chunker.py. The bibliography is built by the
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
"""
import argparse
import datetime as dt
import hashlib
import html as htmllib
import importlib.util
import re
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent))
import chunker  # noqa: E402
from update_page_lock import read_lock, slug_aliases  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SECTIONS = ('wiki', 'library')
LOCK_PATH = 'app/content/pages.lock.json'
RETIRE_LIMIT = 0.05
# The tables the load reconciles; each must be classed derived or imported in meta.table_class.
TABLES = [('content', t) for t in ('page', 'page_alias', 'page_revision', 'section', 'tag', 'page_tag', 'link',
                                   'passage')]
TABLES += [('bib', t) for t in ('work', 'work_author', 'work_url', 'work_alias', 'citation', 'citation_locator',
                               'note_source')]
TABLES += [('review', 'ledger')]
# search.run, run_query and run_result (0006) are authoritative and deliberately absent: the loader never
# writes them (tools/db/record_run.py does).
TABLES += [('search', t) for t in ('query', 'query_version', 'judgment_set', 'judgment')]
TABLES += [('stage', t) for t in ('page', 'page_tag', 'section', 'link', 'page_revision', 'page_alias', 'passage',
                                 'work', 'work_author', 'work_url', 'work_alias', 'citation', 'citation_locator',
                                 'note_source', 'ledger', 'query', 'judgment_set', 'judgment')]
STAGE_TABLES = ['stage.' + t for s, t in TABLES if s == 'stage']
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
_NULL_SHA = '0' * 40
_LOG_FORMAT = ('%x1e%H%x1f%an%x1f%aI%x1f%cI%x1f%(trailers:key=Written-by,valueonly,separator=%x1d)'
               '%x1f%(trailers:key=Reviewed-by,valueonly,separator=%x1d)%x1f%B%x1f')


class LoadError(Exception):
    pass


def _app_module(name):
    """app/<name>.py of this checkout, without importing the `app` package (which builds the whole site)."""
    path = REPO / 'app' / f'{name}.py'
    spec = importlib.util.spec_from_file_location(f'omnipedia_load_{name}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:12]


def _wiki_module():
    return _app_module('wiki')


def _file_hash(*paths):
    h = hashlib.sha256()
    for path in paths:
        h.update(Path(path).read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:12]


def parser_version():
    """Changes when the loader (with its chunker) or the site's parser changes, so a load records what
    parsed it. Short labels, because meta.load.parser_version is varchar(64)."""
    return (f'load {_file_hash(__file__, chunker.__file__)} wiki {_wiki_module()[1]} '
            f'bib {_app_module("bibliography")[1]}')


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
    """Every commit that changed the file, newest first, following renames (`git log --follow`)."""
    out = git(repo, 'log', '--follow', '--raw', '--no-abbrev', f'--format={_LOG_FORMAT}', commit, '--', path)
    revisions = []
    for record in out.decode('utf-8').split('\x1e')[1:]:
        *fields, raw = record.split('\x1f')
        sha, author, authored, committed, written, reviewed, message = fields
        for line in raw.strip().splitlines():
            m = _RAW.match(line)
            if not m:
                continue
            blob, source = m.group(1), m.group(3) or m.group(2)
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
    if header not in (LEDGER_FIELDS, LEDGER_FIELDS + [LEDGER_HASH_FIELD]):
        return [], [f'{LEDGER_PATH}: unexpected header {header!r}']
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        fields = line.split('\t')
        where = f'{LEDGER_PATH} line {number}'
        if len(fields) == len(LEDGER_FIELDS):
            fields.append('')                         # a row from before the hash column
        if len(fields) != len(LEDGER_FIELDS) + 1:
            problems.append(f'{where}: {len(fields)} fields')
            continue
        date, slug, pass_name, reviewer, checks, verdict, notes, digest = fields
        try:
            review_date = dt.date.fromisoformat(date)
        except ValueError:
            problems.append(f'{where}: date {date!r} is not YYYY-MM-DD')
            continue
        if verdict not in VERDICTS:
            problems.append(f'{where}: verdict {verdict!r}')
        if digest and not _HEX64.match(digest):
            problems.append(f'{where}: content_sha256 {digest!r} is not 64 lowercase hex digits')
        for name, value, limit in (('page', slug, 200), ('pass', pass_name, 100), ('reviewer', reviewer, 200)):
            if len(value) > limit:
                problems.append(f'{where}: {name} longer than {limit} characters')
        rows.append({'source_line': number, 'row_text': line, 'review_date': review_date, 'page_slug': slug,
                     'pass_name': pass_name, 'reviewer': reviewer, 'checks': checks, 'verdict': verdict,
                     'notes': notes,
                     'recorded_content_sha256': bytes.fromhex(digest) if _HEX64.match(digest) else None})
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


def parse(repo, commit):
    """The whole source at one commit, validated: a dict of rows for the stage tables."""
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
        try:
            articles = W.Wiki().articles
        except ValueError as e:
            raise LoadError(f'the site cannot load the pages: {e}')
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
            'title': a['title'], 'summary': a['summary'] or None, 'topic_slug': a['topic'] or None,
            'course': a['course'] or None, 'sort_order': int(order) if order.isdigit() else None,
            'note_date': note_date, 'authors_text': a['authors'] or None, 'source_url': a['source'] or None,
            'content_sha256': hashlib.sha256(content[files[path]]).digest(), 'blob': files[path], 'path': path,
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

    # History, one `git log --follow` per file; they are independent, so several run at once.
    with ThreadPoolExecutor(max_workers=8) as pool:
        histories = dict(zip([p['slug'] for p in pages],
                             pool.map(lambda p: file_history(repo, commit, p['path']), pages)))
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
                                  content_sha256=hashlib.sha256(blob_bytes[r['git_blob_sha']]).digest()))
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
# Database
# ---------------------------------------------------------------------------------------------------------

_STAGE_COLUMNS = {
    'stage.page': ['page_uid', 'section', 'slug', 'type', 'title', 'summary', 'topic_slug', 'course',
                   'sort_order', 'note_date', 'authors_text', 'source_url', 'word_count', 'content_sha256',
                   'head_commit_sha'],
    'stage.page_tag': ['page_uid', 'tag_name'],
    'stage.section': ['page_uid', 'ordinal', 'heading', 'level', 'word_count'],
    'stage.link': ['page_uid', 'ordinal', 'section_ordinal', 'raw_target', 'anchor_text'],
    'stage.page_revision': ['page_uid', 'git_commit_sha', 'git_blob_sha', 'source_path', 'authored_at',
                            'committed_at', 'author_name', 'commit_message', 'written_by', 'reviewed_by',
                            'content_sha256'],
    'stage.page_alias': ['page_uid', 'old_route'],
    'stage.passage': ['page_uid', 'ordinal', 'section_ordinal', 'text', 'word_count', 'text_sha256',
                      'chunker_version', 'source_start_offset', 'source_end_offset'],
    'stage.work': ['work_key', 'title', 'year', 'container', 'container_type', 'volume', 'issue', 'page_range',
                   'edition', 'doi', 'arxiv', 'et_al', 'verification'],
    'stage.work_author': ['work_key', 'ordinal', 'author'],
    'stage.work_url': ['work_key', 'ordinal', 'url', 'url_sha256', 'norm_url_sha256'],
    'stage.work_alias': ['old_key', 'work_key'],
    'stage.citation': ['page_uid', 'ordinal', 'work_key', 'entry_text', 'read_status', 'is_note', 'parse_error',
                       'subsection', 'body_line'],
    'stage.citation_locator': ['page_uid', 'citation_ordinal', 'ordinal', 'locator'],
    'stage.note_source': ['page_uid', 'norm_url_sha256', 'arxiv', 'doi'],
    'stage.ledger': ['source_line', 'row_text', 'review_date', 'page_slug', 'pass_name', 'reviewer', 'checks',
                     'verdict', 'notes', 'recorded_content_sha256'],
    'stage.query': ['query_id', 'set_name', 'split', 'section', 'stratum', 'source', 'target_slug', 'query_text',
                    'need', 'definition_sha256'],
    'stage.judgment_set': ['name', 'judge', 'protocol', 'created', 'notes_path'],
    'stage.judgment': ['judgment_set_name', 'query_id', 'page_slug', 'grade', 'reason'],
}
_STAGE_SOURCE = {'stage.page': 'pages', 'stage.page_tag': 'tags', 'stage.section': 'sections',
                 'stage.link': 'links', 'stage.page_revision': 'revisions', 'stage.page_alias': 'aliases',
                 'stage.passage': 'passages', 'stage.work': 'works', 'stage.work_author': 'work_authors',
                 'stage.work_url': 'work_urls', 'stage.work_alias': 'work_aliases', 'stage.citation': 'citations',
                 'stage.citation_locator': 'citation_locators', 'stage.note_source': 'note_sources',
                 'stage.ledger': 'ledger', 'stage.query': 'queries', 'stage.judgment_set': 'judgment_sets',
                 'stage.judgment': 'judgments'}

# Text comparisons in the change checks below use a binary collation. The database's default collation is
# case-insensitive, so under it 'PageRank' = 'pagerank', and a heading whose only change is its case would
# never be updated. Slug lookups use it too, because the site's own lookup (a Python dict) is exact.
BIN = 'COLLATE Latin1_General_100_BIN2'

# The reconciling statements, in order, run in one transaction with :lid = this load's id. Each UPDATE has
# a WHERE EXISTS (SELECT <current> EXCEPT SELECT <new>) test: EXCEPT treats two NULLs as equal, which
# `a <> b` does not, so this is the compact NULL-safe way to write "some column differs". Rows that match
# are not touched, which is what makes a second load of the same commit change nothing.
APPLY = [
    ('update changed pages (and reactivate restored ones)', f"""
UPDATE p
SET    section = s.section, slug = s.slug, type = s.type, title = s.title, summary = s.summary,
       course = s.course, sort_order = s.sort_order, note_date = s.note_date,
       authors_text = s.authors_text, source_url = s.source_url, word_count = s.word_count,
       content_sha256 = s.content_sha256, publication_status = 'active', last_load_id = :lid
FROM   content.page AS p
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  EXISTS (SELECT p.section, p.slug {BIN}, p.type, p.title {BIN}, p.summary {BIN}, p.course,
                      p.sort_order, p.note_date, p.authors_text {BIN}, p.source_url {BIN}, p.word_count,
                      p.content_sha256, p.publication_status
               EXCEPT
               SELECT s.section, s.slug {BIN}, s.type, s.title {BIN}, s.summary {BIN}, s.course,
                      s.sort_order, s.note_date, s.authors_text {BIN}, s.source_url {BIN}, s.word_count,
                      s.content_sha256, 'active')"""),
    ('insert new pages', """
INSERT INTO content.page (page_uid, section, slug, type, title, summary, course, sort_order, note_date,
                          authors_text, source_url, word_count, content_sha256, first_load_id, last_load_id)
SELECT s.page_uid, s.section, s.slug, s.type, s.title, s.summary, s.course, s.sort_order, s.note_date,
       s.authors_text, s.source_url, s.word_count, s.content_sha256, :lid, :lid
FROM   stage.page AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page AS p WHERE p.page_uid = s.page_uid)"""),
    ('retire pages missing from the source', """
UPDATE p
SET    publication_status = 'retired', last_load_id = :lid
FROM   content.page AS p
WHERE  p.publication_status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.page AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"""),
    ('insert new revisions', """
INSERT INTO content.page_revision (page_id, git_commit_sha, git_blob_sha, source_path, authored_at,
                                   committed_at, author_name, commit_message, written_by, reviewed_by,
                                   content_sha256)
SELECT p.page_id, r.git_commit_sha, r.git_blob_sha, r.source_path, r.authored_at, r.committed_at,
       r.author_name, r.commit_message, r.written_by, r.reviewed_by, r.content_sha256
FROM   stage.page_revision AS r
JOIN   content.page AS p ON p.page_uid = r.page_uid
WHERE  r.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_revision AS x
                   WHERE x.page_id = p.page_id AND x.git_commit_sha = r.git_commit_sha)"""),
    # A topic resolves only to an active page, as the site's breadcrumb does. Both columns are set after
    # the inserts above, because the topic page or the revision may be new in this load.
    ('set topic pages and current revisions', f"""
UPDATE p
SET    topic_page_id = t.page_id, current_revision_id = r.revision_id, last_load_id = :lid
FROM   content.page AS p
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
LEFT JOIN content.page AS t ON t.slug = s.topic_slug {BIN} AND t.publication_status = 'active'
LEFT JOIN content.page_revision AS r ON r.page_id = p.page_id AND r.git_commit_sha = s.head_commit_sha
WHERE  EXISTS (SELECT p.topic_page_id, p.current_revision_id EXCEPT SELECT t.page_id, r.revision_id)"""),
    ('insert new tags', """
INSERT INTO content.tag (name)
SELECT DISTINCT st.tag_name
FROM   stage.page_tag AS st
WHERE  st.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.tag AS t WHERE t.name = st.tag_name)"""),
    ('insert new page tags', """
INSERT INTO content.page_tag (page_id, tag_id)
SELECT p.page_id, t.tag_id
FROM   stage.page_tag AS st
JOIN   content.page AS p ON p.page_uid = st.page_uid
JOIN   content.tag AS t ON t.name = st.tag_name
WHERE  st.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_tag AS x WHERE x.page_id = p.page_id AND x.tag_id = t.tag_id)"""),
    ('delete removed page tags', """
DELETE pt
FROM   content.page_tag AS pt
JOIN   content.page AS p ON p.page_id = pt.page_id
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.page_tag AS st
                   JOIN content.tag AS t ON t.name = st.tag_name
                   WHERE st.load_id = :lid AND st.page_uid = p.page_uid AND t.tag_id = pt.tag_id)"""),
    ('delete unused tags', """
DELETE t FROM content.tag AS t
WHERE  NOT EXISTS (SELECT 1 FROM content.page_tag AS pt WHERE pt.tag_id = t.tag_id)"""),
    ('update changed sections', f"""
UPDATE c
SET    heading = s.heading, level = s.level, word_count = s.word_count
FROM   content.section AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.section AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal
WHERE  EXISTS (SELECT c.heading {BIN}, c.level, c.word_count
               EXCEPT
               SELECT s.heading {BIN}, s.level, s.word_count)"""),
    ('insert new sections', """
INSERT INTO content.section (page_id, ordinal, heading, level, word_count)
SELECT p.page_id, s.ordinal, s.heading, s.level, s.word_count
FROM   stage.section AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.section AS c WHERE c.page_id = p.page_id AND c.ordinal = s.ordinal)"""),
    ('update changed links', f"""
UPDATE l
SET    from_section_id = c.section_id, raw_target = s.raw_target, anchor_text = s.anchor_text
FROM   content.link AS l
JOIN   content.page AS p ON p.page_id = l.from_page_id
JOIN   stage.link AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = l.ordinal
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  EXISTS (SELECT l.from_section_id, l.raw_target {BIN}, l.anchor_text {BIN}
               EXCEPT
               SELECT c.section_id, s.raw_target {BIN}, s.anchor_text {BIN})"""),
    ('insert new links', """
INSERT INTO content.link (from_page_id, from_section_id, ordinal, raw_target, anchor_text)
SELECT p.page_id, c.section_id, s.ordinal, s.raw_target, s.anchor_text
FROM   stage.link AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.link AS l WHERE l.from_page_id = p.page_id AND l.ordinal = s.ordinal)"""),
    # Passages (0003) are reconciled like links, by (page, ordinal). The change test compares the text's hash
    # rather than the text: equal hashes mean equal text, and the hash is 32 bytes instead of a long string.
    ('update changed passages', """
UPDATE ps
SET    section_id = c.section_id, text = s.text, word_count = s.word_count, text_sha256 = s.text_sha256,
       chunker_version = s.chunker_version, source_start_offset = s.source_start_offset,
       source_end_offset = s.source_end_offset
FROM   content.passage AS ps
JOIN   content.page AS p ON p.page_id = ps.page_id
JOIN   stage.passage AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = ps.ordinal
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  EXISTS (SELECT ps.section_id, ps.word_count, ps.text_sha256, ps.chunker_version,
                      ps.source_start_offset, ps.source_end_offset
               EXCEPT
               SELECT c.section_id, s.word_count, s.text_sha256, s.chunker_version,
                      s.source_start_offset, s.source_end_offset)"""),
    ('insert new passages', """
INSERT INTO content.passage (page_id, section_id, ordinal, text, word_count, text_sha256, chunker_version,
                             source_start_offset, source_end_offset)
SELECT p.page_id, c.section_id, s.ordinal, s.text, s.word_count, s.text_sha256, s.chunker_version,
       s.source_start_offset, s.source_end_offset
FROM   stage.passage AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.passage AS x WHERE x.page_id = p.page_id AND x.ordinal = s.ordinal)"""),
    ('delete removed passages', """
DELETE ps
FROM   content.passage AS ps
JOIN   content.page AS p ON p.page_id = ps.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.passage AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = ps.ordinal)"""),
    # Links and passages before sections: their rows reference a section, so it can go only after them.
    ('delete removed links', """
DELETE l
FROM   content.link AS l
JOIN   content.page AS p ON p.page_id = l.from_page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.link AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = l.ordinal)"""),
    ('delete removed sections', """
DELETE c
FROM   content.section AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.section AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal)"""),
    # Every link, on every load: a link to an unwritten page starts resolving when the page appears, and a
    # link to a retired page stops (the site then shows it as plain text). The site strips the target.
    ('resolve link targets', f"""
UPDATE l
SET    to_page_id = t.page_id
FROM   content.link AS l
LEFT JOIN content.page AS t ON t.slug = LTRIM(RTRIM(l.raw_target)) {BIN} AND t.publication_status = 'active'
WHERE  EXISTS (SELECT l.to_page_id EXCEPT SELECT t.page_id)"""),
    ('delete aliases no longer derived', """
DELETE a
FROM   content.page_alias AS a
WHERE  NOT EXISTS (SELECT 1 FROM stage.page_alias AS s
                   JOIN content.page AS p ON p.page_uid = s.page_uid
                   WHERE s.load_id = :lid AND s.old_route = a.old_route AND p.page_id = a.page_id)"""),
    ('insert new aliases', """
INSERT INTO content.page_alias (page_id, old_route)
SELECT p.page_id, s.old_route
FROM   stage.page_alias AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_alias AS a WHERE a.old_route = s.old_route)"""),
    # The bibliography (0004). Works are matched by their public id, work_key, and retired rather than deleted
    # when no page cites them any more, so the id keeps its row. Their authors, URLs, citations and locators
    # are reconciled by (parent, ordinal), like sections and links.
    ('update changed works (and reactivate cited ones)', f"""
UPDATE w
SET    title = s.title, year = s.year, container = s.container, container_type = s.container_type,
       volume = s.volume, issue = s.issue, page_range = s.page_range, edition = s.edition, doi = s.doi,
       arxiv = s.arxiv, et_al = s.et_al, verification = s.verification, publication_status = 'active',
       last_load_id = :lid
FROM   bib.work AS w
JOIN   stage.work AS s ON s.load_id = :lid AND s.work_key = w.work_key
WHERE  EXISTS (SELECT w.title {BIN}, w.year, w.container {BIN}, w.container_type, w.volume {BIN},
                      w.issue {BIN}, w.page_range {BIN}, w.edition {BIN}, w.doi {BIN}, w.arxiv, w.et_al,
                      w.verification, w.publication_status
               EXCEPT
               SELECT s.title {BIN}, s.year, s.container {BIN}, s.container_type, s.volume {BIN},
                      s.issue {BIN}, s.page_range {BIN}, s.edition {BIN}, s.doi {BIN}, s.arxiv, s.et_al,
                      s.verification, 'active')"""),
    ('insert new works', """
INSERT INTO bib.work (work_key, title, year, container, container_type, volume, issue, page_range, edition,
                      doi, arxiv, et_al, verification, first_load_id, last_load_id)
SELECT s.work_key, s.title, s.year, s.container, s.container_type, s.volume, s.issue, s.page_range,
       s.edition, s.doi, s.arxiv, s.et_al, s.verification, :lid, :lid
FROM   stage.work AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work AS w WHERE w.work_key = s.work_key)"""),
    ('retire works no longer cited', """
UPDATE w
SET    publication_status = 'retired', last_load_id = :lid
FROM   bib.work AS w
WHERE  w.publication_status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.work AS s WHERE s.load_id = :lid AND s.work_key = w.work_key)"""),
    ('update changed work authors', f"""
UPDATE a
SET    author = s.author
FROM   bib.work_author AS a
JOIN   bib.work AS w ON w.work_id = a.work_id
JOIN   stage.work_author AS s ON s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = a.ordinal
WHERE  a.author <> s.author {BIN}"""),
    ('insert new work authors', """
INSERT INTO bib.work_author (work_id, ordinal, author)
SELECT w.work_id, s.ordinal, s.author
FROM   stage.work_author AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_author AS a WHERE a.work_id = w.work_id AND a.ordinal = s.ordinal)"""),
    ('delete removed work authors', """
DELETE a
FROM   bib.work_author AS a
JOIN   bib.work AS w ON w.work_id = a.work_id
JOIN   stage.work AS sw ON sw.load_id = :lid AND sw.work_key = w.work_key
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_author AS s
                   WHERE s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = a.ordinal)"""),
    ('update changed work URLs', f"""
UPDATE u
SET    url = s.url, url_sha256 = s.url_sha256, norm_url_sha256 = s.norm_url_sha256
FROM   bib.work_url AS u
JOIN   bib.work AS w ON w.work_id = u.work_id
JOIN   stage.work_url AS s ON s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = u.ordinal
WHERE  EXISTS (SELECT u.url_sha256, u.norm_url_sha256 EXCEPT SELECT s.url_sha256, s.norm_url_sha256)"""),
    ('insert new work URLs', """
INSERT INTO bib.work_url (work_id, ordinal, url, url_sha256, norm_url_sha256)
SELECT w.work_id, s.ordinal, s.url, s.url_sha256, s.norm_url_sha256
FROM   stage.work_url AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_url AS u WHERE u.work_id = w.work_id AND u.ordinal = s.ordinal)"""),
    ('delete removed work URLs', """
DELETE u
FROM   bib.work_url AS u
JOIN   bib.work AS w ON w.work_id = u.work_id
JOIN   stage.work AS sw ON sw.load_id = :lid AND sw.work_key = w.work_key
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_url AS s
                   WHERE s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = u.ordinal)"""),
    ('delete work aliases no longer derived', """
DELETE a
FROM   bib.work_alias AS a
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_alias AS s
                   JOIN bib.work AS w ON w.work_key = s.work_key
                   WHERE s.load_id = :lid AND s.old_key = a.old_key AND w.work_id = a.work_id)"""),
    ('insert new work aliases', """
INSERT INTO bib.work_alias (old_key, work_id)
SELECT s.old_key, w.work_id
FROM   stage.work_alias AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_alias AS a WHERE a.old_key = s.old_key)"""),
    # The work is looked up by key with a LEFT JOIN: a note (and an entry the parser failed on) has none.
    ('update changed citations', f"""
UPDATE c
SET    work_id = w.work_id, entry_text = s.entry_text, read_status = s.read_status, is_note = s.is_note,
       parse_error = s.parse_error, subsection = s.subsection, body_line = s.body_line
FROM   bib.citation AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.citation AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal
LEFT JOIN bib.work AS w ON w.work_key = s.work_key
WHERE  EXISTS (SELECT c.work_id, c.entry_text {BIN}, c.read_status, c.is_note, c.parse_error {BIN},
                      c.subsection {BIN}, c.body_line
               EXCEPT
               SELECT w.work_id, s.entry_text {BIN}, s.read_status, s.is_note, s.parse_error {BIN},
                      s.subsection {BIN}, s.body_line)"""),
    ('insert new citations', """
INSERT INTO bib.citation (page_id, ordinal, work_id, entry_text, read_status, is_note, parse_error,
                          subsection, body_line)
SELECT p.page_id, s.ordinal, w.work_id, s.entry_text, s.read_status, s.is_note, s.parse_error,
       s.subsection, s.body_line
FROM   stage.citation AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
LEFT JOIN bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.page_id = p.page_id AND c.ordinal = s.ordinal)"""),
    ('update changed citation locators', f"""
UPDATE l
SET    locator = s.locator
FROM   bib.citation_locator AS l
JOIN   bib.citation AS c ON c.citation_id = l.citation_id
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.citation_locator AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
                                  AND s.citation_ordinal = c.ordinal AND s.ordinal = l.ordinal
WHERE  l.locator <> s.locator {BIN}"""),
    ('insert new citation locators', """
INSERT INTO bib.citation_locator (citation_id, ordinal, locator)
SELECT c.citation_id, s.ordinal, s.locator
FROM   stage.citation_locator AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   bib.citation AS c ON c.page_id = p.page_id AND c.ordinal = s.citation_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.citation_locator AS l
                   WHERE l.citation_id = c.citation_id AND l.ordinal = s.ordinal)"""),
    # Locators before citations: a locator row references its citation.
    ('delete removed citation locators', """
DELETE l
FROM   bib.citation_locator AS l
JOIN   bib.citation AS c ON c.citation_id = l.citation_id
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.citation_locator AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid
                     AND s.citation_ordinal = c.ordinal AND s.ordinal = l.ordinal)"""),
    ('delete removed citations', """
DELETE c
FROM   bib.citation AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.citation AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal)"""),
    ('update changed note sources', f"""
UPDATE n
SET    norm_url_sha256 = s.norm_url_sha256, arxiv = s.arxiv, doi = s.doi
FROM   bib.note_source AS n
JOIN   content.page AS p ON p.page_id = n.page_id
JOIN   stage.note_source AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  EXISTS (SELECT n.norm_url_sha256, n.arxiv {BIN}, n.doi {BIN}
               EXCEPT
               SELECT s.norm_url_sha256, s.arxiv {BIN}, s.doi {BIN})"""),
    ('insert new note sources', """
INSERT INTO bib.note_source (page_id, norm_url_sha256, arxiv, doi)
SELECT p.page_id, s.norm_url_sha256, s.arxiv, s.doi
FROM   stage.note_source AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.note_source AS n WHERE n.page_id = p.page_id)"""),
    ('delete removed note sources', """
DELETE n
FROM   bib.note_source AS n
JOIN   content.page AS p ON p.page_id = n.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.note_source AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"""),
    # The review ledger (0005), imported from docs/review-ledger.tsv and keyed by line number. Rows are
    # updated when their line changed and deleted when the file no longer has the line.
    ('update changed ledger rows', f"""
UPDATE l
SET    row_text = s.row_text, review_date = s.review_date, page_slug = s.page_slug, pass_name = s.pass_name,
       reviewer = s.reviewer, checks = s.checks, verdict = s.verdict, notes = s.notes,
       recorded_content_sha256 = s.recorded_content_sha256
FROM   review.ledger AS l
JOIN   stage.ledger AS s ON s.load_id = :lid AND s.source_line = l.source_line
WHERE  EXISTS (SELECT l.row_text {BIN}, l.review_date, l.page_slug {BIN}, l.pass_name {BIN}, l.reviewer {BIN},
                      l.checks {BIN}, l.verdict, l.notes {BIN}, l.recorded_content_sha256
               EXCEPT
               SELECT s.row_text {BIN}, s.review_date, s.page_slug {BIN}, s.pass_name {BIN}, s.reviewer {BIN},
                      s.checks {BIN}, s.verdict, s.notes {BIN}, s.recorded_content_sha256)"""),
    ('insert new ledger rows', """
INSERT INTO review.ledger (source_line, row_text, review_date, page_slug, pass_name, reviewer, checks, verdict,
                           notes, recorded_content_sha256)
SELECT s.source_line, s.row_text, s.review_date, s.page_slug, s.pass_name, s.reviewer, s.checks, s.verdict,
       s.notes, s.recorded_content_sha256
FROM   stage.ledger AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM review.ledger AS l WHERE l.source_line = s.source_line)"""),
    ('delete ledger rows no longer in the file', """
DELETE l
FROM   review.ledger AS l
WHERE  NOT EXISTS (SELECT 1 FROM stage.ledger AS s WHERE s.load_id = :lid AND s.source_line = l.source_line)"""),
    # Which page and which revision each row reviewed, settled again on every load (like link targets), and
    # written only where the answer changed. The page: the one with the slug as written, else the page a
    # former route of that name now leads to (a renamed page). The revision, in order of preference:
    #   'content hash'  the row records a hash: the page's latest revision with exactly that content;
    #   'inferred'      no hash: the page's last revision committed on or before the review date, taking the
    #                   commit's date in its own time zone (CAST of a datetimeoffset to date keeps its local
    #                   date), as the reviewer's date was written in theirs;
    #   NULL            neither exists. Nothing is guessed: a recorded hash with no matching revision (the
    #                   text was reviewed before it was committed, then changed) gets no revision, though the
    #                   hash itself is kept as what was reviewed.
    # OUTER APPLY runs the TOP 1 subquery once per ledger row; it is the T-SQL way to join each row to
    # "the latest matching row" elsewhere, and keeps the ledger row when there is no match (like a LEFT JOIN).
    ('resolve reviewed pages and revisions', f"""
UPDATE l
SET    page_id = pg.page_id,
       reviewed_revision_id = rv.revision_id,
       reviewed_content_sha256 = COALESCE(l.recorded_content_sha256, rv.content_sha256),
       revision_match = rv.how
FROM   review.ledger AS l
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = l.page_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + l.page_slug, '/library/' + l.page_slug))
             ORDER BY CASE WHEN p.slug = l.page_slug {BIN} THEN 0 ELSE 1 END) AS pg
OUTER APPLY (SELECT TOP 1 r.revision_id, r.content_sha256,
                    CASE WHEN l.recorded_content_sha256 IS NULL THEN 'inferred' ELSE 'content hash' END AS how
             FROM   content.page_revision AS r
             WHERE  r.page_id = pg.page_id
               AND  (   (l.recorded_content_sha256 IS NULL AND CAST(r.committed_at AS date) <= l.review_date)
                     OR r.content_sha256 = l.recorded_content_sha256)
             ORDER BY r.committed_at DESC, r.git_commit_sha DESC) AS rv
WHERE  EXISTS (SELECT l.page_id, l.reviewed_revision_id, l.reviewed_content_sha256, l.revision_match
               EXCEPT
               SELECT pg.page_id, rv.revision_id, COALESCE(l.recorded_content_sha256, rv.content_sha256),
                      rv.how)"""),
    # Search evaluation (0006), imported from tools/search. Queries are keyed by their id and retired, never
    # deleted, when they leave their file: search.run_query (authoritative) references them. A query row is
    # inserted before its first version (the version's foreign key needs it), and its current version is set
    # after (the query's foreign key needs the version).
    ('insert new queries', """
INSERT INTO search.query (query_id, set_name, split, section, stratum, source, target_slug, first_load_id,
                          last_load_id)
SELECT s.query_id, s.set_name, s.split, s.section, s.stratum, s.source, s.target_slug, :lid, :lid
FROM   stage.query AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.query AS q WHERE q.query_id = s.query_id)"""),
    # A wording is new when no version of the query has its hash. Its number is one more than the query's
    # highest; ISNULL gives 0 for a query with no versions yet. Versions are never updated or deleted.
    ('insert new query versions', """
INSERT INTO search.query_version (query_id, version, query_text, need, definition_sha256, first_load_id)
SELECT s.query_id,
       ISNULL((SELECT MAX(v.version) FROM search.query_version AS v WHERE v.query_id = s.query_id), 0) + 1,
       s.query_text, s.need, s.definition_sha256, :lid
FROM   stage.query AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.query_version AS v
                   WHERE v.query_id = s.query_id AND v.definition_sha256 = s.definition_sha256)"""),
    ('update changed queries (and point them at their current wording)', f"""
UPDATE q
SET    set_name = s.set_name, split = s.split, section = s.section, stratum = s.stratum, source = s.source,
       target_slug = s.target_slug, current_version_id = v.query_version_id, status = 'active', last_load_id = :lid
FROM   search.query AS q
JOIN   stage.query AS s ON s.load_id = :lid AND s.query_id = q.query_id
JOIN   search.query_version AS v ON v.query_id = s.query_id AND v.definition_sha256 = s.definition_sha256
WHERE  EXISTS (SELECT q.set_name, q.split, q.section, q.stratum {BIN}, q.source {BIN}, q.target_slug {BIN},
                      q.current_version_id, q.status
               EXCEPT
               SELECT s.set_name, s.split, s.section, s.stratum {BIN}, s.source {BIN}, s.target_slug {BIN},
                      v.query_version_id, 'active')"""),
    ('retire queries missing from the files', """
UPDATE q
SET    status = 'retired', last_load_id = :lid
FROM   search.query AS q
WHERE  q.status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.query AS s WHERE s.load_id = :lid AND s.query_id = q.query_id)"""),
    # A known item's target page, found like a ledger row's page: by slug, else by a former route.
    ('resolve query targets', f"""
UPDATE q
SET    target_page_id = pg.page_id
FROM   search.query AS q
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = q.target_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + q.target_slug, '/library/' + q.target_slug))
             ORDER BY CASE WHEN p.slug = q.target_slug {BIN} THEN 0 ELSE 1 END) AS pg
WHERE  EXISTS (SELECT q.target_page_id EXCEPT SELECT pg.page_id)"""),
    ('update changed judgment sets', f"""
UPDATE js
SET    judge = s.judge, protocol = s.protocol, created = s.created, notes_path = s.notes_path
FROM   search.judgment_set AS js
JOIN   stage.judgment_set AS s ON s.load_id = :lid AND s.name = js.name
WHERE  EXISTS (SELECT js.judge {BIN}, js.protocol {BIN}, js.created, js.notes_path {BIN}
               EXCEPT
               SELECT s.judge {BIN}, s.protocol {BIN}, s.created, s.notes_path {BIN})"""),
    ('insert new judgment sets', """
INSERT INTO search.judgment_set (name, judge, protocol, created, notes_path)
SELECT s.name, s.judge, s.protocol, s.created, s.notes_path
FROM   stage.judgment_set AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.judgment_set AS js WHERE js.name = s.name)"""),
    # Judgments are keyed by (set, query, slug as written), the file's own key, so each set's rows are
    # reconciled against that set's lines only: one set's changes never touch another's judgments. A grade or
    # reason is updated in place; the version judged is never changed (see 0006).
    ('update changed judgments', f"""
UPDATE j
SET    grade = s.grade, reason = s.reason
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
JOIN   stage.judgment AS s ON s.load_id = :lid AND s.judgment_set_name = js.name AND s.query_id = j.query_id
                          AND s.page_slug = j.page_slug {BIN}
WHERE  EXISTS (SELECT j.grade, j.reason {BIN} EXCEPT SELECT s.grade, s.reason {BIN})"""),
    ('insert new judgments (against the current wording)', f"""
INSERT INTO search.judgment (judgment_set_id, query_id, query_version_id, page_slug, grade, reason)
SELECT js.judgment_set_id, s.query_id, q.current_version_id, s.page_slug, s.grade, s.reason
FROM   stage.judgment AS s
JOIN   search.judgment_set AS js ON js.name = s.judgment_set_name
JOIN   search.query AS q ON q.query_id = s.query_id
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.judgment AS j
                   WHERE j.judgment_set_id = js.judgment_set_id AND j.query_id = s.query_id
                     AND j.page_slug = s.page_slug {BIN})"""),
    ('delete judgments no longer in the file', f"""
DELETE j
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
WHERE  NOT EXISTS (SELECT 1 FROM stage.judgment AS s
                   WHERE s.load_id = :lid AND s.judgment_set_name = js.name AND s.query_id = j.query_id
                     AND s.page_slug = j.page_slug {BIN})"""),
    ('delete judgment sets no longer in the file', """
DELETE js
FROM   search.judgment_set AS js
WHERE  NOT EXISTS (SELECT 1 FROM stage.judgment_set AS s WHERE s.load_id = :lid AND s.name = js.name)"""),
    # The page each judgment names and the revision judged, settled on every load like the ledger's: the
    # page by slug or former route; the revision inferred as the page's last commit on or before the set's
    # date (in the commit's own time zone), NULL when there is none.
    ('resolve judged pages and revisions', f"""
UPDATE j
SET    page_id = pg.page_id, judged_revision_id = rv.revision_id,
       revision_match = CASE WHEN rv.revision_id IS NOT NULL THEN 'inferred' END
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = j.page_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + j.page_slug, '/library/' + j.page_slug))
             ORDER BY CASE WHEN p.slug = j.page_slug {BIN} THEN 0 ELSE 1 END) AS pg
OUTER APPLY (SELECT TOP 1 r.revision_id
             FROM   content.page_revision AS r
             WHERE  r.page_id = pg.page_id AND CAST(r.committed_at AS date) <= js.created
             ORDER BY r.committed_at DESC, r.git_commit_sha DESC) AS rv
WHERE  EXISTS (SELECT j.page_id, j.judged_revision_id, j.revision_match
               EXCEPT
               SELECT pg.page_id, rv.revision_id, CASE WHEN rv.revision_id IS NOT NULL THEN 'inferred' END)"""),
]

_FINISH = """
UPDATE meta.[load]
SET    status = 'succeeded', finished_at = SYSUTCDATETIME(),
       pages_seen    = (SELECT COUNT(*) FROM stage.page WHERE load_id = :lid),
       pages_changed = (SELECT COUNT(*) FROM content.page WHERE last_load_id = :lid AND publication_status = 'active'),
       pages_retired = (SELECT COUNT(*) FROM content.page WHERE last_load_id = :lid AND publication_status = 'retired')
WHERE  load_id = :lid"""


def check_authority(conn):
    rows = dict(((s, t), a) for s, t, a in conn.execute(text(
        'SELECT schema_name, table_name, authority FROM meta.table_class')))
    bad = [f'{s}.{t} ({rows.get((s, t), "not classified")})' for s, t in TABLES
           if rows.get((s, t)) not in ('derived', 'imported')]
    if bad:
        raise LoadError('refusing to touch tables that are not derived or imported: ' + ', '.join(bad))


def stage(eng, load_id, src):
    with eng.begin() as conn:
        for table in STAGE_TABLES:      # clear earlier loads; at most one load's rows stay for inspection
            conn.execute(text(f'DELETE FROM {table} WHERE load_id <> :lid'), {'lid': load_id})
        cursor = conn.connection.cursor()
        cursor.fast_executemany = True  # one round trip per batch instead of one per row
        for table, columns in _STAGE_COLUMNS.items():
            rows = [(load_id, *[r[c] for c in columns]) for r in src[_STAGE_SOURCE[table]]]
            if rows:
                marks = ', '.join('?' * (len(columns) + 1))
                cursor.executemany(f'INSERT INTO {table} (load_id, {", ".join(columns)}) VALUES ({marks})', rows)


def load(eng, repo=REPO, commit='HEAD', allow_mass_retire=False, fail_hook=None, quiet=False):
    """Load one commit. Returns the meta.load row as a dict; raises LoadError (after recording it)."""
    say = (lambda *a: None) if quiet else print
    sha = git(repo, 'rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip()
    t0 = time.perf_counter()
    with eng.begin() as conn:
        load_id = conn.execute(text(
            'INSERT INTO meta.[load] (git_sha, parser_version) OUTPUT inserted.load_id VALUES (:sha, :pv)'),
            {'sha': sha, 'pv': parser_version()}).scalar()
    say(f'load {load_id}: {sha}')
    try:
        with eng.connect() as conn:
            check_authority(conn)
        src = parse(repo, sha)
        say(f'  parsed {len(src["pages"])} pages, {len(src["sections"])} sections, {len(src["links"])} links, '
            f'{len(src["passages"])} passages, {len(src["revisions"])} revisions, {len(src["works"])} works, '
            f'{len(src["citations"])} References entries, {len(src["ledger"])} ledger rows, '
            f'{len(src["queries"])} search queries, {len(src["judgments"])} judgments '
            f'in {time.perf_counter() - t0:.1f} s')
        stage(eng, load_id, src)
        with eng.begin() as conn:
            active = conn.execute(text(
                "SELECT COUNT(*) FROM content.page WHERE publication_status = 'active'")).scalar()
            leaving = conn.execute(text(
                "SELECT COUNT(*) FROM content.page AS p WHERE p.publication_status = 'active' AND NOT EXISTS "
                "(SELECT 1 FROM stage.page AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"),
                {'lid': load_id}).scalar()
            if leaving > RETIRE_LIMIT * active and not allow_mass_retire:
                raise LoadError(f'this load would retire {leaving} of {active} active pages (more than '
                                f'{RETIRE_LIMIT:.0%}); pass --allow-mass-retire if that is intended')
            for name, sql in APPLY:
                n = conn.execute(text(sql), {'lid': load_id}).rowcount
                if n:
                    say(f'  {name}: {n}')
            if fail_hook:
                fail_hook(conn)
            conn.execute(text(_FINISH), {'lid': load_id})
    except Exception as e:
        with eng.begin() as conn:
            conn.execute(text("UPDATE meta.[load] SET status = 'failed', finished_at = SYSUTCDATETIME(), "
                              'error = :e WHERE load_id = :lid'),
                         {'e': f'{type(e).__name__}: {e}', 'lid': load_id})
        raise
    with eng.connect() as conn:
        row = conn.execute(text('SELECT * FROM meta.[load] WHERE load_id = :lid'), {'lid': load_id}).mappings().one()
    say(f'  {row["status"]}: {row["pages_seen"]} pages seen, {row["pages_changed"]} changed, '
        f'{row["pages_retired"]} retired, {time.perf_counter() - t0:.1f} s')
    return dict(row)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--commit', default='HEAD')
    ap.add_argument('--repo', default=str(REPO))
    ap.add_argument('--allow-mass-retire', action='store_true',
                    help=f'allow a load to retire more than {RETIRE_LIMIT * 100:.0f}%% of the active pages')
    args = ap.parse_args(argv)
    from common import engine
    try:
        load(engine(), args.repo, args.commit, args.allow_mass_retire)
    except LoadError as e:
        print(f'load failed: {e}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
