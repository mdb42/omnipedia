"""Bibliography lookup: resolve each work's identifiers and check that it exists.

    python tools/bibliography/lookup.py                # everything today's budget allows
    python tools/bibliography/lookup.py --offline      # rebuild the results from the cache only
    python tools/bibliography/lookup.py --skip-urls    # no website checks

Stage 2 of docs/design/bibliography.md ("Revisions after review 1"). For every work
of app/bibliography.py, in cost order:

  1. DOI: OpenAlex single work (free), then Crossref (free), then the doi.org
     handle service (does the DOI exist at all?).
  2. arXiv id: OpenAlex single work by its DataCite DOI 10.48550/arXiv.<id>
     (free), then the arXiv API.
  3. Books, articles, proceedings, chapters, theses and preprints without an
     identifier (or whose identifier failed): an OpenAlex title search
     ($0.001 each, while the daily budget lasts), then a Crossref
     bibliographic search (free), then for preprints an arXiv title search.
  4. Websites (and works found nowhere else that have a URL): does the URL
     respond? Never sent to OpenAlex.

A candidate record matches only if its normalised title is at least 0.9
similar, its year is within one of the cited year, and its first author's
surname is the cited first author's (when the entry names a person). Statuses:

  verified          an identifier resolves and its record matches
  matched-by-title  no identifier, but a title search found a matching record
  mismatch          an identifier resolves to a different title or author (both reported)
  needs-review      a near match: same title but the year or author differs, or a
                    similar title; nothing is accepted on a guess
  not-found         no matching record in OpenAlex, Crossref or arXiv (not proof
                    that the work does not exist: those indexes miss many books and reports)
  url-ok / url-dead / url-unknown   for websites: the URL responds, is gone (404, 410,
                    no such host), or cannot be judged (bot block, login page, timeout)

Every raw response is cached under tools/bibliography/cache/ (gitignored),
keyed by the request without the API key, so reruns cost nothing and a run
stopped by the budget resumes where it left off. Results go to
app/content/bibliography/enrichment.json (committed; no raw dumps) and a
report for the owner to tools/bibliography/out/lookup-report.md.

The OpenAlex key is read from OPENALEX_API_KEY (loaded with python-dotenv); it
is sent as the api_key parameter and never printed, cached or written.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import difflib
import hashlib
import importlib.util
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CACHE = Path(__file__).with_name('cache')
OUT = Path(__file__).with_name('out')
ENRICHMENT = REPO / 'app' / 'content' / 'bibliography' / 'enrichment.json'
USER_AGENT = 'omnipedia.tech bibliography tool'
OPENALEX = 'https://api.openalex.org'
CROSSREF = 'https://api.crossref.org'
ARXIV_API = 'https://export.arxiv.org/api/query'
SEARCH_COST = 0.001
RESERVE_USD = 0.005  # left unspent, so a run never tips over the daily budget

TITLE_MIN = 0.9
NEAR_MIN = 0.75  # below TITLE_MIN but worth showing the owner
MISMATCH_BELOW = 0.6  # an identifier's record this far from the cited title is a different work
SEARCH_TYPES = ('journal', 'proceedings', 'book', 'chapter', 'thesis', 'preprint', 'other', 'dataset')
VERIFIED = ('verified', 'matched-by-title')
STATUSES = ('verified', 'matched-by-title', 'mismatch', 'needs-review', 'not-found',
            'url-ok', 'url-dead', 'url-unknown')
OA_SELECT = 'id,doi,title,publication_year,authorships,primary_location,ids,type'


def load_app_module(name):
    """app/<name>.py as a module, without importing the `app` package (which builds the site)."""
    spec = importlib.util.spec_from_file_location(f'omnipedia_app_{name}', REPO / 'app' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load_app_module('bibliography')


# ---------------------------------------------------------------- matching (pure; tested without network)

def title_similarity(cited, found):
    """Similarity of two titles in [0, 1], after normalising (case, accents,
    punctuation, Markdown emphasis, a leading article). When exactly one side
    has a subtitle, the main titles (before the colon) are compared too, so
    "Deep Learning" matches "Deep Learning: Foundations"... only if the main
    title is at least four words (B.main_title), which keeps short titles strict."""
    # Bracketed descriptions are not part of a title: "Wine [Data set]", "[Letter]".
    cited, found = (re.sub(r'\s*\[[^\]]*\]', '', t or '') for t in (cited, found))
    a, b = B.norm_title(cited), B.norm_title(found)
    if not a or not b:
        return 0.0
    best = difflib.SequenceMatcher(None, a, b).ratio()
    has_sub = lambda t: bool(re.search(r':\s|\?\s(?=[A-Z])', t or ''))  # noqa: E731
    if has_sub(cited) != has_sub(found):
        ma, mb = B.main_title(cited), B.main_title(found)
        if ma != a or mb != b:
            best = max(best, difflib.SequenceMatcher(None, ma, mb).ratio())
    return round(best, 3)


def title_numbers(title):
    """The numbers in a title, outside parentheses and brackets ("(2nd ed.)" is not part of it)."""
    t = re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', title or '')
    return sorted(re.findall(r'\d+', t))


def _alnum(text):
    return re.sub(r'[^a-z0-9]', '', B.fold(text or ''))


def is_personal(author):
    """'Manning, C. D.' is a person; 'Anthropic' or 'NIST' is not."""
    return bool(re.match(r"^[^,]+, (?:[A-Z]|\w\.)", author or ''))


def surname_matches(cited_author, found_names):
    """Whether the first found author carries the cited first author's surname.
    found_names: display names ('Christopher D. Manning') or surnames ('Manning');
    the surname may be several words ('van der Maaten', 'Schmidt-Thieme')."""
    if not found_names or not found_names[0]:
        return False
    surname, _, initials = cited_author.partition(',')
    want = _alnum(surname)
    if not want:
        return False
    name = found_names[0]
    # "Draper, David" (inverted) or "Stefan Aeberhard, M. Forina" (several people in one field).
    forms = [name] + ([name.split(',')[0]] if ',' in name else [])
    for form in forms:
        toks = [_alnum(t) for t in re.split(r'[\s\-]+', B.fold(form)) if _alnum(t)]
        if any(''.join(toks[-k:]) == want for k in range(1, len(toks) + 1)):
            return True
        # Family name first ("Chen Yueh-Han" for Chen, Y.-H.): the given names must carry the cited initials.
        cited_init = re.sub(r'[^a-z]', '', B.fold(initials))
        if len(toks) > 1 and toks[0] == want and cited_init and ''.join(t[0] for t in toks[1:]) == cited_init:
            return True
    return False


def judge(work, cand):
    """Compare a cited work with a candidate record. Returns a dict:
    similarity, title_ok, year_ok, author_ok (None when not checkable), accepted, problems."""
    sim = title_similarity(work.get('title') or '', cand.get('title') or '')
    title_ok = sim >= TITLE_MIN
    numbers_differ = title_ok and title_numbers(work.get('title')) != title_numbers(cand.get('title'))
    if numbers_differ:  # "Okapi at TREC-3" is not "Okapi at TREC-4", however similar the strings
        title_ok = False
    in_entry = False
    if not title_ok:
        # The parser may have cut the title short ("Planning or Improvisation? Stress-Testing ..."):
        # a record whose whole title (four words or more) is written in the entry has the cited title.
        found = B.norm_title(re.sub(r'\s*\[[^\]]*\]', '', cand.get('title') or ''))
        in_entry = len(found.split()) >= 4 and any(
            f' {found} ' in f" {B.norm_title(v['raw'])} " for v in work.get('variants') or [])
        title_ok = in_entry
    year, cyear = work.get('year'), cand.get('year')
    year_ok = bool(year and cyear and abs(int(year) - int(cyear)) <= 1)
    authors = work.get('authors') or []
    if authors and is_personal(authors[0]):
        author_ok = surname_matches(authors[0], cand.get('authors') or [])
    else:
        author_ok = None  # a corporate or missing author: nothing to check against personal names
    problems = []
    if not title_ok:
        problems.append(f'title similarity {sim}' + (', but the numbers in the titles differ' if numbers_differ else ''))
    if not year_ok:
        problems.append('no cited year' if not year else f'year {year} vs {cyear}')
    position = None
    if author_ok is False:
        first = (cand.get('authors') or ['none listed'])[0]
        position = next((i + 1 for i, n in enumerate((cand.get('authors') or [])[1:], 1)
                         if surname_matches(authors[0], [n])), None)
        problems.append(f'first author {authors[0].split(",")[0]} vs {first}'
                        + (f' (the cited first author is listed at position {position})' if position else ''))
    accepted = title_ok and year_ok and author_ok is not False
    return {'similarity': sim, 'title_ok': title_ok, 'year_ok': year_ok, 'author_ok': author_ok,
            'accepted': accepted, 'problems': problems, 'title_in_entry': in_entry, 'author_position': position}


def _main_in_entry(work, cand):
    """Whether the record's main title (before a colon, two words or more) is written in the entry."""
    main = B.norm_title(re.split(r':\s|\?\s', cand.get('title') or '', maxsplit=1)[0])
    return len(main.split()) >= 2 and any(f' {main} ' in f" {B.norm_title(v['raw'])} "
                                          for v in work.get('variants') or [])


def classify_identifier(work, cand):
    """Status for a record reached through the work's own DOI or arXiv id.
    Returns (status, judgement). A different title is a mismatch; so is the
    right title under a different first author. A title that is only similar,
    or whose main title the entry does contain, needs review."""
    j = judge(work, cand)
    if j['accepted']:
        return 'verified', j
    if (j['title_ok'] and j['author_ok'] is False and not j['author_position']) or (j['similarity'] < MISMATCH_BELOW and not _main_in_entry(work, cand)):
        if not j['title_ok'] and j['author_ok'] and j['year_ok']:
            j['problems'].append('same first author and year: possibly a retitled version')
        return 'mismatch', j
    return 'needs-review', j


def pick_title_match(work, cands):
    """The best candidate of a title search. Returns (status, candidate, judgement):
    matched-by-title for an accepted candidate (closest year, then most similar);
    needs-review when a candidate has the title but fails on year or author;
    not-found otherwise (candidate is the nearest title, if any is NEAR_MIN similar)."""
    judged = [(judge(work, c), c) for c in cands]
    ok = [(j, c) for j, c in judged if j['accepted']]
    if ok:
        j, c = min(ok, key=lambda jc: (abs(int(work['year']) - int(jc[1]['year'])), -jc[0]['similarity']))
        return 'matched-by-title', c, j
    near = [(j, c) for j, c in judged if j['title_ok']]
    if near:
        j, c = max(near, key=lambda jc: (jc[0]['author_ok'] is not False, jc[0]['year_ok'], jc[0]['similarity']))
        return 'needs-review', c, j
    close = [(j, c) for j, c in judged if j['similarity'] >= NEAR_MIN]
    if close:
        j, c = max(close, key=lambda jc: jc[0]['similarity'])
        return 'not-found', c, j
    return 'not-found', None, None


# ---------------------------------------------------------------- candidate records from each source

def _arxiv_from_doi(doi):
    m = re.match(r'10\.48550/arxiv\.(.+)$', (doi or '').lower())
    return m.group(1) if m else None


def from_openalex(rec):
    doi = re.sub(r'^https?://doi\.org/', '', rec.get('doi') or '').lower() or None
    loc = rec.get('primary_location') or {}
    src = loc.get('source') or {}
    venue = src.get('display_name')
    if venue and 'arxiv' in venue.lower():
        venue = 'arXiv'
    arxiv = _arxiv_from_doi(doi)
    if not arxiv:
        for u in [loc.get('landing_page_url') or ''] + [(l or {}).get('landing_page_url') or ''
                                                       for l in rec.get('locations') or []]:
            m = B._ARXIV.search(u)
            if m:
                arxiv = m.group(1)
                break
    return {'source': 'openalex', 'openalex': (rec.get('id') or '').rsplit('/', 1)[-1] or None,
            'title': rec.get('title') or rec.get('display_name'), 'year': rec.get('publication_year'),
            'authors': [(a.get('author') or {}).get('display_name') or a.get('raw_author_name') or ''
                        for a in rec.get('authorships') or []],
            'venue': venue, 'doi': doi, 'arxiv': arxiv, 'type': rec.get('type')}


def _crossref_year(item):
    for key in ('published-print', 'published-online', 'issued', 'created'):
        parts = (item.get(key) or {}).get('date-parts') or [[None]]
        if parts and parts[0] and parts[0][0]:
            return parts[0][0]
    return None


def from_crossref(item):
    title = ' '.join(item.get('title') or [])
    sub = ' '.join(item.get('subtitle') or [])
    if sub and sub.lower() not in title.lower():
        title = f'{title}: {sub}'
    venue = ' '.join(item.get('container-title') or []) or item.get('publisher')
    doi = (item.get('DOI') or '').lower() or None
    return {'source': 'crossref', 'openalex': None, 'title': title, 'year': _crossref_year(item),
            'authors': [a.get('family') or a.get('name') or '' for a in item.get('author') or []],
            'venue': venue, 'doi': doi, 'arxiv': _arxiv_from_doi(doi), 'type': item.get('type')}


_ATOM = {'a': 'http://www.w3.org/2005/Atom', 'arxiv': 'http://arxiv.org/schemas/atom'}


def from_arxiv_feed(xml_text):
    """Records from an arXiv API Atom feed."""
    out = []
    root = ET.fromstring(xml_text)
    for e in root.findall('a:entry', _ATOM):
        eid = (e.findtext('a:id', '', _ATOM) or '')
        m = re.search(r'abs/([^v]+?)(v\d+)?$', eid)
        title = ' '.join((e.findtext('a:title', '', _ATOM) or '').split())
        if not m or not title or title == 'Error':
            continue
        pub = e.findtext('a:published', '', _ATOM) or ''
        doi = e.findtext('arxiv:doi', None, _ATOM)
        out.append({'source': 'arxiv', 'openalex': None, 'title': title,
                    'year': int(pub[:4]) if pub[:4].isdigit() else None,
                    'authors': [a.findtext('a:name', '', _ATOM) for a in e.findall('a:author', _ATOM)],
                    'venue': 'arXiv', 'doi': doi.lower() if doi else None, 'arxiv': m.group(1), 'type': 'preprint'})
    return out


# ---------------------------------------------------------------- HTTP with a cache and a budget

class BudgetExhausted(Exception):
    pass


class Offline(Exception):
    pass


def _today():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


class Client:
    """Cached GETs. The cache key is the URL without the API key; responses
    that settle the question (200, 404, 410) are cached, others retried."""

    def __init__(self, key=None, offline=False, reserve=RESERVE_USD):
        self.key, self.offline, self.reserve = key, offline, reserve
        self.remaining_usd = None
        self.spent = 0.0
        self.searches = Counter()
        self.calls = Counter()
        self.lock = threading.Lock()
        self.host_locks = defaultdict(threading.Lock)
        self.host_last = {}
        CACHE.mkdir(parents=True, exist_ok=True)

    # -- cache
    @staticmethod
    def _path(kind, url):
        return CACHE / kind / (hashlib.sha1(url.encode('utf-8')).hexdigest() + '.json')

    def cached(self, kind, url):
        p = self._path(kind, url)
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding='utf-8'))
            except ValueError:
                return None
        return None

    def _store(self, kind, url, entry):
        p = self._path(kind, url)
        p.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(entry, ensure_ascii=False)
        if self.key and self.key in text:  # never let the key reach the disk
            text = text.replace(self.key, '***')
        p.write_text(text, encoding='utf-8')

    def _pace(self, host, gap):
        with self.host_locks[host]:
            wait = self.host_last.get(host, 0) + gap - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.host_last[host] = time.monotonic()

    def _open(self, url, method='GET', timeout=30):
        req = urllib.request.Request(url, method=method, headers={'User-Agent': USER_AGENT})
        return urllib.request.urlopen(req, timeout=timeout)

    # -- JSON and text APIs
    def get(self, kind, url, params=None, *, openalex=False, search=False, gap=0.0, as_text=False):
        """(status, body, fetched date). openalex adds the key; search spends budget."""
        full = url + ('?' + urllib.parse.urlencode(params) if params else '')
        hit = self.cached(kind, full)
        if hit is not None:
            return hit['status'], hit['body'], hit['fetched']
        if self.offline:
            raise Offline(full)
        if search:
            with self.lock:
                if self.remaining_usd is not None and self.remaining_usd - SEARCH_COST < self.reserve:
                    raise BudgetExhausted()
                if self.remaining_usd is not None:
                    self.remaining_usd -= SEARCH_COST  # held until the response says what it cost
        send = full
        if openalex and self.key:
            send += ('&' if '?' in send else '?') + urllib.parse.urlencode({'api_key': self.key})
        host = urllib.parse.urlsplit(url).netloc
        for attempt in range(5):
            if gap:
                self._pace(host, gap)
            try:
                with self._open(send) as r:
                    raw = r.read().decode('utf-8', 'replace')
                    status = r.status
                    headers = r.headers
            except urllib.error.HTTPError as e:
                status, raw, headers = e.code, e.read().decode('utf-8', 'replace'), e.headers
            except (urllib.error.URLError, socket.timeout, ConnectionError, TimeoutError):
                time.sleep(2 * (attempt + 1))
                continue
            if openalex:
                self._account(headers, search)
            if status in (429, 500, 502, 503, 504):
                time.sleep(min(30, 2 ** attempt + 1))
                continue
            break
        else:
            raise RuntimeError(f'{kind}: no answer from {url}')
        with self.lock:
            self.calls[kind] += 1
            if search:
                self.searches[kind] += 1
        body = raw
        if not as_text:
            try:
                body = json.loads(raw)
            except ValueError:
                body = None
        if status in (200, 404, 410):
            self._store(kind, full, {'status': status, 'body': body, 'fetched': _today()})
        return status, body, _today()

    def _account(self, headers, search):
        if headers is None:
            return
        rem, cost = headers.get('X-RateLimit-Remaining-USD'), headers.get('X-RateLimit-Cost-USD')
        with self.lock:
            if cost is not None:
                try:
                    self.spent += float(cost)
                except ValueError:
                    pass
            if rem is not None:
                try:
                    self.remaining_usd = float(rem)
                except ValueError:
                    pass

    def budget(self):
        """The OpenAlex rate-limit record (without the key), or None offline."""
        if self.offline or not self.key:
            return None
        url = f'{OPENALEX}/rate-limit?' + urllib.parse.urlencode({'api_key': self.key})
        with self._open(url) as r:
            data = json.loads(r.read())
        rl = data.get('rate_limit', {})
        self.remaining_usd = rl.get('daily_remaining_usd', self.remaining_usd)
        return {k: rl.get(k) for k in ('daily_budget_usd', 'daily_used_usd', 'daily_remaining_usd', 'resets_at')}

    # -- URL checks
    def check_url(self, url):
        """{'url', 'final_url', 'http_status', 'status', 'detail', 'checked'} for one web address."""
        url = url if url.startswith('http') else 'https://' + url
        hit = self.cached('url', url)
        if hit is not None:
            return hit['body']
        if self.offline:
            raise Offline(url)
        host = urllib.parse.urlsplit(url).netloc
        result = None
        for method in ('HEAD', 'GET'):
            self._pace(host, 1.0)
            try:
                with self._open(url, method=method, timeout=20) as r:
                    result = {'http_status': r.status, 'final_url': r.geturl()}
            except urllib.error.HTTPError as e:
                result = {'http_status': e.code, 'final_url': e.geturl() or url}
                if method == 'HEAD' and e.code not in (404, 410):
                    continue  # many servers refuse HEAD; ask again with GET
            except urllib.error.URLError as e:
                reason = e.reason
                if isinstance(reason, socket.gaierror):
                    result = {'http_status': None, 'final_url': url, 'error': 'no such host'}
                else:
                    result = {'http_status': None, 'final_url': url, 'error': str(reason)[:120]}
                    if method == 'HEAD':
                        continue
            except (socket.timeout, TimeoutError, ConnectionError, ValueError) as e:
                result = {'http_status': None, 'final_url': url, 'error': type(e).__name__}
                if method == 'HEAD':
                    continue
            break
        result.update(url=url, checked=_today())
        result['status'], result['detail'] = url_status(result)
        self.calls['url'] += 1
        if result['status'] != 'url-unknown' or result.get('http_status'):
            self._store('url', url, {'status': 200, 'body': result, 'fetched': _today()})
        return result


_LOGIN = re.compile(r'/(?:login|signin|sign-in|sign_in|auth|sso|accounts?/login|session)\b|[?&](?:next|returnTo|redirect)=', re.I)


def url_status(r):
    """(status, detail) for one URL check result. Dead only when the server or DNS
    says the page is gone; blocks, logins and errors are unknown."""
    code = r.get('http_status')
    if r.get('error') == 'no such host':
        return 'url-dead', 'no such host'
    if code in (404, 410):
        return 'url-dead', f'HTTP {code}'
    if code and 200 <= code < 300:
        if _LOGIN.search(urllib.parse.urlsplit(r.get('final_url') or '').path + '?' +
                         (urllib.parse.urlsplit(r.get('final_url') or '').query or '')):
            return 'url-unknown', 'redirects to a login page'
        return 'url-ok', f'HTTP {code}'
    if code:
        return 'url-unknown', f'HTTP {code}' + (' (blocked or needs login)' if code in (401, 403, 429) else '')
    return 'url-unknown', r.get('error') or 'no response'


def combine_urls(results):
    """One status for a work's URLs: dead if any is dead, ok if every other one is ok."""
    statuses = [r['status'] for r in results]
    if 'url-dead' in statuses:
        return 'url-dead'
    if statuses and all(s == 'url-ok' for s in statuses):
        return 'url-ok'
    return 'url-unknown'


# ---------------------------------------------------------------- lookups

def openalex_work(client, ident):
    """A single OpenAlex work by 'doi:...' (free). Returns (candidate, fetched) or (None, fetched)."""
    status, body, fetched = client.get('openalex', f'{OPENALEX}/works/{ident}', {'select': OA_SELECT},
                                       openalex=True)
    return (from_openalex(body) if status == 200 and body else None), fetched


def crossref_work(client, doi):
    status, body, fetched = client.get('crossref', f'{CROSSREF}/works/{urllib.parse.quote(doi, safe="/")}', gap=0.2)
    return (from_crossref(body['message']) if status == 200 and body and body.get('message') else None), fetched


def doi_registered(client, doi):
    status, body, fetched = client.get('doi-handle', f'https://doi.org/api/handles/{urllib.parse.quote(doi, safe="/")}', gap=0.2)
    return bool(status == 200 and body and body.get('responseCode') == 1)


def arxiv_records(client, ids):
    """{arxiv id: candidate} from the arXiv API, in batches."""
    out = {}
    ids = sorted(set(ids))
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        status, text, fetched = client.get('arxiv', ARXIV_API, {'id_list': ','.join(chunk), 'max_results': len(chunk)},
                                           gap=3.0, as_text=True)
        if status == 200 and text:
            for c in from_arxiv_feed(text):
                c['fetched'] = fetched
                out[c['arxiv']] = c
    return out


def arxiv_version(client, ax, ver):
    """One version of an arXiv paper (its title as of that version), or None."""
    status, text, fetched = client.get('arxiv', ARXIV_API, {'id_list': ax + ver, 'max_results': 1}, gap=3.0, as_text=True)
    recs = from_arxiv_feed(text) if status == 200 and text else []
    if recs:
        recs[0]['fetched'] = fetched
        return recs[0]
    return None


def _query_words(title, n=14):
    return ' '.join(B.norm_title(title).split()[:n])


def openalex_search(client, work):
    words = _query_words(work['title'])
    if len(words) < 4:
        return [], None
    status, body, fetched = client.get('openalex', f'{OPENALEX}/works',
                                       {'filter': f'title.search:{words}', 'per_page': 10, 'select': OA_SELECT},
                                       openalex=True, search=True)
    return ([from_openalex(r) for r in (body or {}).get('results', [])] if status == 200 else []), fetched


def crossref_search(client, work):
    q = B.norm_title(work['title'])
    if len(q) < 4:
        return [], None
    params = {'query.bibliographic': q[:300], 'rows': 10,
              'select': 'DOI,title,subtitle,author,issued,published-print,published-online,created,container-title,publisher,type'}
    if work.get('authors') and is_personal(work['authors'][0]):
        params['query.author'] = work['authors'][0].split(',')[0]
    status, body, fetched = client.get('crossref', f'{CROSSREF}/works', params, gap=0.5)
    items = ((body or {}).get('message') or {}).get('items', []) if status == 200 else []
    return [from_crossref(i) for i in items], fetched


def arxiv_search(client, work):
    words = B.norm_title(work['title']).split()[:12]
    if len(words) < 3:
        return [], None
    q = ' AND '.join(f'ti:{w}' for w in words if w not in B.STOP_TITLE)
    status, text, fetched = client.get('arxiv', ARXIV_API, {'search_query': q, 'max_results': 10}, gap=3.0, as_text=True)
    return (from_arxiv_feed(text) if status == 200 and text else []), fetched


def _canonical(c):
    return {k: c.get(k) for k in ('title', 'year', 'venue')} | {
        'first_author': (c.get('authors') or [None])[0]}


def _ids(c):
    return {k: c.get(k) for k in ('openalex', 'doi', 'arxiv') if c.get(k)}


def record_from(status, cand, j, fetched, how, cited=None):
    rec = {'status': status, 'method': how}
    if cand:
        rec['identifiers'] = _ids(cand)
        rec['canonical'] = _canonical(cand)
        rec['source'] = cand['source']
        rec['fetched'] = fetched or cand.get('fetched')
    if j:
        rec['similarity'] = j['similarity']
        if j['problems'] and status in VERIFIED:
            rec['notes'] = j['problems']
        elif j['problems']:
            rec['discrepancy'] = {'problems': j['problems'], 'cited': cited}
    return rec


def _cited(work):
    return {'title': work.get('title'), 'year': work.get('year'),
            'first_author': (work.get('authors') or [None])[0], 'doi': work.get('doi'), 'arxiv': work.get('arxiv')}


def resolve_identifiers(client, work, arxiv_cache):
    """Status from the work's own DOI or arXiv id, or None when it has neither.
    Returns a record (dict) or None."""
    attempts = []
    if work.get('doi'):
        doi = work['doi']
        found = []
        c, f = openalex_work(client, 'doi:' + doi)
        if c:
            found.append((c, f))
        if not c or not classify_identifier(work, c)[0] == 'verified':
            c2, f2 = crossref_work(client, doi)
            if c2:
                found.append((c2, f2))
        if found:
            pref = {'verified': 0, 'needs-review': 1, 'mismatch': 2}
            ranked = sorted(((classify_identifier(work, c), c, f) for c, f in found),
                            key=lambda t: pref[t[0][0]])
            (status, j), c, f = ranked[0]
            attempts.append(record_from(status, c, j, f, 'doi', _cited(work)))
        elif doi_registered(client, doi):
            attempts.append({'status': 'needs-review', 'method': 'doi',
                             'discrepancy': {'problems': ['DOI is registered but neither OpenAlex nor Crossref has its record'],
                                             'cited': _cited(work)}})
        else:
            attempts.append({'status': 'not-found', 'method': 'doi',
                             'discrepancy': {'problems': [f'DOI {doi} does not resolve'], 'cited': _cited(work)}})
    if work.get('arxiv') and not (attempts and attempts[0]['status'] == 'verified'):
        ax = work['arxiv']
        c, f = openalex_work(client, f'doi:10.48550/arXiv.{ax}')
        if not c or classify_identifier(work, c)[0] != 'verified':
            c2 = arxiv_cache.get(ax)
            if c2:
                c, f = c2, c2.get('fetched')
        if c:
            status, j = classify_identifier(work, c)
            if status != 'verified':
                # arXiv returns the latest version's title; the page may cite an earlier version.
                cited_versions = {m for v in work.get('variants') or []
                                  for m in re.findall(re.escape(ax) + r'(v\d+)', v['raw'])}
                for ver in sorted(cited_versions | {'v1'}):
                    old = arxiv_version(client, ax, ver)
                    if old and classify_identifier(work, old)[0] == 'verified':
                        latest = c.get('title')
                        c, f = old, old.get('fetched')
                        status, j = classify_identifier(work, c)
                        j['problems'].append(f'title of {ver}; the current version is titled "{latest}"')
                        break
            attempts.append(record_from(status, c, j, f, 'arxiv', _cited(work)))
        else:
            attempts.append({'status': 'not-found', 'method': 'arxiv',
                             'discrepancy': {'problems': [f'arXiv:{ax} does not resolve'], 'cited': _cited(work)}})
    if not attempts:
        return None
    order = ('verified', 'needs-review', 'mismatch', 'not-found')
    best = min(attempts, key=lambda r: order.index(r['status']))
    if len(attempts) > 1 and best['status'] == 'verified':
        other = [a for a in attempts if a is not best][0]
        if other['status'] in ('mismatch', 'not-found'):
            best.setdefault('notes', []).append(f"its {other['method']} identifier: {other['status']}: "
                                                + '; '.join(other.get('discrepancy', {}).get('problems', [])))
    return best


def title_lookup(client, work, use_openalex=True):
    """Search by title: OpenAlex (budget permitting), Crossref, and arXiv for preprints.
    Returns a record."""
    tried, results = [], []
    sources = []
    if use_openalex:
        sources.append(('openalex', openalex_search))
    sources.append(('crossref', crossref_search))
    if work.get('container_type') == 'preprint' or 'arxiv' in (work.get('container') or '').lower():
        sources.append(('arxiv', arxiv_search))
    for name, fn in sources:
        try:
            cands, fetched = fn(client, work)
        except BudgetExhausted:
            client.budget_hit = True
            continue
        tried.append(name)
        status, c, j = pick_title_match(work, cands)
        results.append((status, c, j, fetched))
        if status == 'matched-by-title':
            break
    if not results:
        return None
    order = ('matched-by-title', 'needs-review', 'not-found')
    status, c, j, fetched = min(results, key=lambda r: (order.index(r[0]), -(r[2] or {}).get('similarity', 0)))
    rec = record_from(status, c, j, fetched, 'title', _cited(work))
    rec['searched'] = tried
    if status == 'not-found' and c:
        rec['nearest'] = rec.pop('canonical')
        rec['nearest']['similarity'] = rec.pop('similarity', None)
        rec.pop('identifiers', None)
        rec.pop('source', None)
        rec.pop('discrepancy', None)
        rec['discrepancy'] = {'problems': ['no record with a matching title'], 'cited': _cited(work)}
    elif status == 'not-found':
        rec['discrepancy'] = {'problems': ['no record with a matching title'], 'cited': _cited(work)}
    return rec


def web_urls(work):
    return [u for u in work.get('urls') or [] if 'doi.org/' not in u and 'arxiv.org/' not in u]


# ---------------------------------------------------------------- the run

def lookup_all(bib, client, *, urls=True, search=True, workers=6, log=print):
    works = list(bib.works.values())
    records = {}
    # 1. identifiers (free)
    with_ids = [w for w in works if w.get('doi') or w.get('arxiv')]
    log(f'identifiers: {len(with_ids)} works')
    arxiv_cache = {}
    try:
        arxiv_cache = arxiv_records(client, [w['arxiv'] for w in with_ids if w.get('arxiv')])
    except Offline:
        pass
    except Exception as exc:  # the arXiv API is only a fallback
        log(f'  arXiv API unavailable: {exc!r}')

    def one_id(w):
        try:
            return w['id'], resolve_identifiers(client, w, arxiv_cache)
        except Offline:
            return w['id'], None
        except RuntimeError as exc:
            log(f'  {w["id"]}: {exc}')
            return w['id'], None

    with cf.ThreadPoolExecutor(workers) as ex:
        for wid, rec in ex.map(one_id, with_ids):
            if rec:
                records[wid] = rec
    # 2. title searches, most-cited first within each type
    client.budget_hit = False
    if search:
        todo = [w for w in works if w.get('container_type') in SEARCH_TYPES and w.get('title')
                and (w['id'] not in records or records[w['id']]['status'] in ('mismatch', 'not-found'))]
        todo.sort(key=lambda w: (SEARCH_TYPES.index(w['container_type']), -len(w['citing_pages']), w['id']))
        log(f'title searches: {len(todo)} works')
        done = 0
        for i in range(0, len(todo), workers):
            batch = todo[i:i + workers]

            def one_title(w):
                try:
                    return w, title_lookup(client, w, use_openalex=not client.budget_hit)
                except Offline:
                    return w, None
                except RuntimeError as exc:
                    log(f'  {w["id"]}: {exc}')
                    return w, None
            with cf.ThreadPoolExecutor(workers) as ex:
                for w, rec in ex.map(one_title, batch):
                    if rec is None:
                        continue
                    done += 1
                    prev = records.get(w['id'])
                    if prev is None:
                        records[w['id']] = rec
                    else:  # the identifier failed: keep that status, note what the title search found
                        prev['title_search'] = {k: rec.get(k) for k in ('status', 'identifiers', 'canonical', 'nearest', 'source')
                                                if rec.get(k) is not None}
            if done and done % 60 < workers:
                log(f'  {done}/{len(todo)} searched; OpenAlex budget left ${client.remaining_usd}')
    # 3. URLs: websites, and works no index found that have a web address
    if urls:
        url_works = [w for w in works if (w.get('container_type') == 'website' or w['id'] not in records
                                          or records[w['id']]['status'] == 'not-found') and web_urls(w)]
        log(f'URL checks: {len(url_works)} works')

        def one_url(w):
            try:
                return w, [client.check_url(u) for u in web_urls(w)]
            except Offline:
                return w, None
            except Exception as exc:  # one odd URL must not stop the run
                log(f'  {w["id"]}: URL check failed: {exc!r}')
                return w, None
        with cf.ThreadPoolExecutor(8) as ex:
            for w, res in ex.map(one_url, url_works):
                if not res:
                    continue
                ustatus = combine_urls(res)
                info = [{k: r.get(k) for k in ('url', 'final_url', 'http_status', 'status', 'detail', 'checked')}
                        for r in res]
                prev = records.get(w['id'])
                if prev is None or (prev['status'] == 'not-found' and ustatus == 'url-ok' and prev.get('method') == 'title'):
                    rec = {'status': ustatus, 'method': 'url', 'urls': info}
                    if prev is not None:
                        rec['title_search'] = {'status': 'not-found', 'searched': prev.get('searched')}
                    records[w['id']] = rec
                else:
                    prev['urls'] = info
    return records


def write_enrichment(records, bib, path=ENRICHMENT, keep=None):
    """enrichment.json: one line per work, sorted; records from an earlier run are
    kept for works this run did not reach (budget), dropped for works that no longer exist."""
    keep = keep or {}
    merged = {wid: rec for wid, rec in keep.items() if wid in bib.works and wid not in records}
    merged.update(records)
    nl = '\n'
    head = ('  "_about": "Lookup results for each work (tools/bibliography/lookup.py): status, identifiers found, '
            'the canonical title/year/venue from the source, the source and fetch date, and any discrepancy. '
            'Applied by app/bibliography.py with precedence overrides > enrichment > parsed text. Regenerate; do not edit by hand.",')
    body = (',' + nl).join(f'    {json.dumps(k)}: {json.dumps(merged[k], ensure_ascii=False, sort_keys=True)}'
                           for k in sorted(merged))
    path.write_text('{' + nl + head + nl + '  "works": {' + nl + body + nl + '  }' + nl + '}' + nl,
                    encoding='utf-8', newline='\n')
    return merged


# ---------------------------------------------------------------- report

def report(records, bib, client, budget_before, budget_after, path):
    works = bib.works
    by = Counter(r['status'] for r in records.values())
    missing = [w for w in works if w not in records]
    types = sorted({w['container_type'] or 'other' for w in works.values()})
    table = defaultdict(Counter)
    for wid, w in works.items():
        table[w['container_type'] or 'other'][records.get(wid, {}).get('status', 'not checked')] += 1
    cols = list(STATUSES) + ['not checked']
    lines = [f'# Bibliography lookup report ({_today()})', '',
             f'{len(works)} works; {len(records)} with a lookup result; {len(missing)} not reached.', '',
             'Statuses: verified (an identifier resolves and matches), matched-by-title (found by title search), '
             'mismatch (an identifier resolves to a different work), needs-review (a near match), not-found '
             '(no matching record in OpenAlex, Crossref or arXiv; not proof the work does not exist), '
             'url-ok / url-dead / url-unknown (websites).', '',
             '## Counts', '', '| type | ' + ' | '.join(cols) + ' | total |', '|' + '---|' * (len(cols) + 2)]
    for t in types:
        row = table[t]
        lines.append(f'| {t} | ' + ' | '.join(str(row[c] or '') for c in cols) + f' | {sum(row.values())} |')
    lines.append('| **all** | ' + ' | '.join(str(sum(table[t][c] for t in types)) for c in cols) + f' | {len(works)} |')
    lines += ['', f'Indexable work pages (verified or matched-by-title): {by["verified"] + by["matched-by-title"]}.', '',
              '## Budget', '',
              f'- OpenAlex before: {json.dumps(budget_before)}', f'- OpenAlex after: {json.dumps(budget_after)}',
              f'- Spent this run (from response headers): ${client.spent:.4f}; new requests: {dict(client.calls)}; '
              f'searches: {dict(client.searches)}',
              f'- The budget stopped OpenAlex title searches: {"yes" if getattr(client, "budget_hit", False) else "no"} '
              '(Crossref took over).', '']

    def library(wid):
        return any(bib.articles[p].get('section') == 'library' for p in works[wid]['citing_pages'])

    def cite_line(wid):
        w = works[wid]
        pages = ', '.join(f"{p}{' (library)' if bib.articles[p].get('section') == 'library' else ''}"
                          for p in w['citing_pages'])
        return pages

    def item(wid):
        r, w = records[wid], works[wid]
        out = [f"- **{wid}** ({w['container_type']}): {w['variants'][0]['raw'][:300]}",
               f"  - cited on: {cite_line(wid)}"]
        for p in (r.get('discrepancy') or {}).get('problems', []):
            out.append(f'  - {p}')
        if r.get('canonical'):
            c = r['canonical']
            out.append(f"  - found ({r.get('source')}): {c.get('first_author')} ({c.get('year')}). {c.get('title')}. "
                       f"{c.get('venue') or ''} {json.dumps(r.get('identifiers', {}))}")
        if r.get('nearest'):
            c = r['nearest']
            out.append(f"  - nearest title ({c.get('similarity')}): {c.get('first_author')} ({c.get('year')}). {c.get('title')}")
        if r.get('title_search'):
            out.append(f"  - title search: {json.dumps(r['title_search'], ensure_ascii=False)}")
        for u in r.get('urls') or []:
            out.append(f"  - URL {u['url']}: {u['status']} ({u['detail']})")
        return out

    nonweb = lambda wid: works[wid]['container_type'] != 'website'  # noqa: E731
    for status, title, blurb in (
            ('mismatch', 'Mismatches (all types)', 'The cited identifier resolves to a different title or author. Each is a '
             'likely citation error.'),
            ('not-found', 'Not found (non-website works)', 'No matching record anywhere. Some are books, reports and '
             'standards the indexes do not hold; the rest may be citation errors.'),
            ('needs-review', 'Needs review (non-website works)', 'A record with the title was found, but the year '
             'or author differs, or the identifier record is only similar.')):
        ids = sorted((wid for wid, r in records.items() if r['status'] == status and (status == 'mismatch' or nonweb(wid))
                      and not B.reviewed_by_hand(works[wid])),
                     key=lambda wid: (not library(wid), wid))
        lines += [f'## {title} ({len(ids)}; {sum(map(library, ids))} cited by library notes)', '', blurb, '']
        for wid in ids:
            lines += item(wid)
        lines.append('')
    reviewed = sorted(wid for wid in records if wid in works and B.reviewed_by_hand(works[wid]))
    lines += [f'## Verified by hand ({len(reviewed)})', '',
              'Checked against the source because the indexes miss or misdate them ("verified" in overrides.json); '
              "the site shows them as verified. The lookup status is the index's.", '']
    for wid in reviewed:
        lines.append(f"- **{wid}** (lookup: {records[wid]['status']}): {B.reviewed_by_hand(works[wid])['source']}")
    lines.append('')
    dead = sorted(wid for wid, r in records.items() if r['status'] == 'url-dead')
    lines += [f'## Dead URLs ({len(dead)})', '']
    for wid in dead:
        lines += item(wid)
    if missing:
        lines += ['', f'## Not reached ({len(missing)})', '', ', '.join(missing[:200]) + (' ...' if len(missing) > 200 else '')]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def build_bib():
    wiki = load_app_module('wiki').Wiki()
    return B.Bibliography(wiki.articles, enrichment_path=None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--offline', action='store_true', help='use only cached responses')
    ap.add_argument('--skip-urls', action='store_true')
    ap.add_argument('--skip-search', action='store_true')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--reserve', type=float, default=RESERVE_USD, help='OpenAlex budget (USD) to leave unspent')
    args = ap.parse_args(argv)
    key = None
    if not args.offline:
        try:
            from dotenv import find_dotenv, load_dotenv
            load_dotenv(find_dotenv(usecwd=True))
        except ImportError:
            pass
        key = os.environ.get('OPENALEX_API_KEY') or None
        if not key:
            print('OPENALEX_API_KEY is not set: title searches use Crossref only.')
    client = Client(key=key, offline=args.offline, reserve=args.reserve)
    before = client.budget()
    print('OpenAlex budget before:', before)
    bib = build_bib()
    print(f'{len(bib.works)} works')
    records = lookup_all(bib, client, urls=not args.skip_urls, search=not args.skip_search, workers=args.workers)
    after = client.budget()
    print('OpenAlex budget after:', after)
    keep = B.load_enrichment(ENRICHMENT)
    merged = write_enrichment(records, bib, keep=keep)
    report(merged, bib, client, before, after, OUT / 'lookup-report.md')
    print(Counter(r['status'] for r in merged.values()))
    print(f'wrote {ENRICHMENT.relative_to(REPO)} and {(OUT / "lookup-report.md").relative_to(REPO)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
