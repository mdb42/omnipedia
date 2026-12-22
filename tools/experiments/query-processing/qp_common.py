"""Shared code for the scripts behind the Efficient Query Processing pages (/library/efficient-query-processing
and its articles): the two test indexes, the exhaustive evaluation, and MaxScore, WAND and Block-Max WAND
with counters.

Not run on its own (python qp_common.py runs a self-test on random lists). Imported by
dynamic-pruning-with-maxscore-and-wand.py, block-max-indexes.py and modern-postings-compression.py.

Two indexes
-----------
reuters_index()   Reuters-21578 (NLTK's ApteMod copy) through tools/experiments/indexing/reuters_data.py:
                  10,788 stories, docIDs 1..N in Reuters-ID order, lowercase letters-only tokens, no stop
                  list, no stemming. Scored with BM25 (k1 = 1.2, b = 0.75, Lucene's IDF, with the factor
                  k1 + 1), as in /library/implementing-bm25. Needs NLTK and NLTK_DATA_DIR pointing at the
                  directory that holds corpora/reuters. Runs under either Python.
site_index()      This site's own search index (app/search.py), built from the pages as they were at a
                  fixed commit (SITE_COMMIT), read with `git archive`, so that the numbers do not move as
                  pages are added. Scored with the site's BM25F term scores. Needs the repository's
                  virtual environment (markupsafe, markdown) and git. Only the pages are pinned: they
                  are indexed by the app/search.py of the working tree, so a change to the search code
                  can move the counts; site_check() stops with an explanation when it does.

Scores are integers
-------------------
Every contribution s_t(d) is rounded to four decimals and held as an integer number of ten-thousandths
(SCALE = 10**4), the rounding app/search.py applies to the weights it exports to the browser. Sums of
integers are exact, so the exhaustive and the pruned evaluations compute the same score for a document
whatever order they add in, and the safety proofs on the pages (which assume exact arithmetic) apply to
this code as it stands.

Lists and results
-----------------
A postings list is a TermList: docs (increasing docIDs), imps (the integer contributions), U (their
maximum). A result is a list of (score, docID), best first: higher score first, ties by smaller docID.
Every evaluation returns (result, stats); stats counts are machine-independent:
  scored        contributions s_t(d) read and added ("postings scored")
  candidates    documents for which at least one contribution was added
  inserted      documents that entered the top-k heap
  moves         cursor movements (single steps and next_geq calls)
  decoded       blocks the cursors landed in ("blocks decoded"), for blocks of `block` postings
  decoded_postings  postings in those blocks
"""
import heapq
import io
import os
import re
import subprocess
import sys
import tarfile
import types
from bisect import bisect_left
from collections import Counter
from math import log
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# The tables contain characters (the minus sign, <=, the en dash) that a Windows console in cp1252 cannot
# print: write UTF-8 whatever the console is, so that PYTHONIOENCODING need not be set.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')
SCALE = 10 ** 4
INF = float('inf')
NEG = -1                      # a threshold below every score (scores are >= 0)
SITE_COMMIT = '643484d'       # the commit whose pages site_index() reads


class TermList:
    __slots__ = ('term', 'docs', 'imps', 'U', 'n')

    def __init__(self, term, docs, imps):
        self.term, self.docs, self.imps = term, docs, imps
        self.n = len(docs)
        self.U = max(imps) if imps else 0


def fmt(units, places=4):
    """An integer number of ten-thousandths as a decimal string."""
    return f'{units / SCALE:.{places}f}'


# ---------------------------------------------------------------------------------------------
# Reuters
# ---------------------------------------------------------------------------------------------
K1, B_PARAM = 1.2, 0.75
_reuters = None


def reuters_index():
    """dict with N, lengths, avgdl, lists {term: TermList}, titles {docID: headline tokens},
    df {term: document frequency}."""
    global _reuters
    if _reuters is not None:
        return _reuters
    sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'indexing'))
    import reuters_data as R
    fids = sorted(R.reuters.fileids(), key=lambda f: int(f.split('/')[1]))
    N = len(fids)
    post, lengths, titles = {}, {}, {}
    for d, f in enumerate(fids, 1):
        raw = R.reuters.raw(f)
        toks = R.tokens(raw)
        lengths[d] = len(toks)
        titles[d] = R.tokens(raw.split('\n')[0])
        for t, tf in Counter(toks).items():
            post.setdefault(t, []).append((d, tf))
    total = 0
    for d in range(1, N + 1):
        total += lengths[d]
    avgdl = total / N
    norm = {d: K1 * (1 - B_PARAM + B_PARAM * lengths[d] / avgdl) for d in lengths}
    lists = {}
    for t, p in post.items():
        idf = log(1 + (N - len(p) + 0.5) / (len(p) + 0.5))
        docs = [d for d, _ in p]
        imps = [int(round(idf * tf * (K1 + 1) / (tf + norm[d]) * SCALE)) for d, tf in p]
        lists[t] = TermList(t, docs, imps)
    _reuters = dict(N=N, lengths=lengths, avgdl=avgdl, lists=lists, titles=titles,
                    df={t: l.n for t, l in lists.items()}, tokens=total)
    return _reuters


def reuters_queries(seed, n=100):
    """n headline queries: the distinct headline tokens of stories drawn with random.Random(seed),
    keeping headlines with at least two distinct tokens. Returns [(docID of the story, [terms])]."""
    import random
    R = reuters_index()
    rng = random.Random(seed)
    out = []
    for d in rng.sample(range(1, R['N'] + 1), 2 * n):
        terms = list(dict.fromkeys(R['titles'][d]))
        if len(terms) >= 2:
            out.append((d, terms))
        if len(out) == n:
            break
    return out


# ---------------------------------------------------------------------------------------------
# The site's index at a fixed commit
# ---------------------------------------------------------------------------------------------
def _git_files(commit, *paths):
    """{path: text} for the files under the given repository paths at the commit. Line ends are
    normalized to a newline, as reading a checked-out file in text mode does (git archive can deliver
    carriage returns, which would change what the site's tokenizer sees)."""
    tar = subprocess.run(['git', '-C', str(ROOT), 'archive', '--format=tar', commit, *paths],
                         check=True, capture_output=True).stdout
    out = {}
    with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
        for m in tf.getmembers():
            if m.isfile():
                out[m.name] = tf.extractfile(m).read().decode('utf-8').replace('\r\n', '\n')
    return out


def _app_modules():
    """app.search and app.wiki without running app/__init__.py (which loads and renders every page)."""
    if 'app' not in sys.modules:
        pkg = types.ModuleType('app')
        pkg.__path__ = [str(ROOT / 'app')]
        sys.modules['app'] = pkg
    import app.search as S
    import app.wiki as W
    return S, W


_site = None


def site_index(commit=SITE_COMMIT):
    """dict with N, lists {term: TermList} (docIDs 1..N in the order app/search.py numbers pages, by
    title), index (the SearchIndex), queries [(set name, query text, [index terms])], postings."""
    global _site
    if _site is not None:
        return _site
    S, W = _app_modules()
    files = _git_files(commit, 'app/content/wiki', 'app/content/library', 'tools/search/queries.tsv',
                       'tools/search/eval/topical.tsv', 'tools/search/eval/known_items.tsv')
    articles = []
    for path in sorted(files):
        m = re.fullmatch(r'app/content/(wiki|library)/([^/]+)\.md', path)
        if not m:
            continue
        meta, body = W._parse(files[path])
        slug = m.group(2)
        articles.append({'slug': slug, 'section': m.group(1), 'url': f'/{m.group(1)}/{slug}',
                         'title': meta.get('title', slug.replace('-', ' ').title()),
                         'summary': meta.get('summary', ''), 'tags': meta['tags'],
                         'type': meta.get('type', 'article'), 'body': body})
    articles.sort(key=lambda a: a['title'].lower())          # the order of Wiki.all()
    index = S.SearchIndex(articles)
    lists, postings = {}, 0
    for t in index.postings:
        docs = sorted(index._docs_with(t))
        imps = [int(round(round(index._bm25f([t], d), 4) * SCALE)) for d in docs]
        lists[t] = TermList(t, [d + 1 for d in docs], imps)
        postings += len(docs)
    queries = []

    def add(name, text):
        tree, _ = S.parse_query(text)
        terms = list(dict.fromkeys(index.positive_terms(tree))) if tree else []
        terms = [t for t in terms if t in lists]
        if terms:
            queries.append((name, text, terms))

    for line in files['tools/search/queries.tsv'].splitlines():
        if line.strip() and not line.startswith('#'):
            add('title', line.split('\t')[0])
    for name, key in (('known-item', 'tools/search/eval/known_items.tsv'),
                      ('topical', 'tools/search/eval/topical.tsv')):
        rows = [l.split('\t') for l in files[key].splitlines() if l.strip() and not l.startswith('#')]
        col = rows[0].index('query')
        for r in rows[1:]:
            add(name, r[col])
    _site = dict(N=index.N, lists=lists, index=index, queries=queries, postings=postings, commit=commit)
    return _site


def search_code_hash():
    """First 12 hex digits of the SHA-256 of app/search.py, app/porter.py and app/query.py, concatenated in
    that order (line ends read as newlines, so that a checkout with carriage returns gives the same hash)."""
    import hashlib
    h = hashlib.sha256()
    for name in ('search.py', 'porter.py', 'query.py'):
        h.update((ROOT / 'app' / name).read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:12]


def site_check(S, N, terms, postings):
    """Print which search code built the site index, and check its size against the counts a page shows.

    The pages are pinned at SITE_COMMIT, but the search code is the working tree's, so a change to the
    tokenizer or the index (for example the letter folding of commit 601ed5c2, which took the postings from
    472,166 to 472,168) moves these counts and, with them, possibly every number of the site sections. On a
    mismatch this stops with that explanation; under QP_DRAFT=1 it reports and goes on."""
    print(f'site index built with search code {search_code_hash()} (sha256 of app/search.py, app/porter.py, '
          f'app/query.py)')
    got = dict(N=S['N'], terms=len(S['lists']), postings=S['postings'])
    want = dict(N=N, terms=terms, postings=postings)
    diff = {k: (got[k], want[k]) for k in want if got[k] != want[k]}
    if not diff:
        return
    msg = ('the site index does not have the size the page shows: '
           + ', '.join(f'{k} {g:,} (page: {w:,})' for k, (g, w) in diff.items())
           + f'.\nThe pages are pinned at commit {SITE_COMMIT}, but they are indexed by the search code of this '
             'working tree (app/search.py, app/porter.py, app/query.py), which has changed since the page was '
             'written.\nRerun with QP_DRAFT=1 to see every number that moved, update the pages (and these counts '
             'in the script), and say on the page which search code the numbers come from.')
    if os.environ.get('QP_DRAFT'):
        print('  SITE ' + msg.replace('\n', '\n  SITE '))
        return
    raise SystemExit(msg)


# ---------------------------------------------------------------------------------------------
# Top k
# ---------------------------------------------------------------------------------------------
class TopK:
    """The k best (score, docID) seen: higher score first, ties to the smaller docID. theta is the
    k-th best score, NEG until k documents are held."""

    def __init__(self, k):
        self.k, self.heap, self.theta, self.inserted = k, [], NEG, 0

    def offer(self, score, d):
        item = (score, -d)
        if len(self.heap) < self.k:
            heapq.heappush(self.heap, item)
        elif item > self.heap[0]:
            heapq.heapreplace(self.heap, item)
        else:
            return False
        self.inserted += 1
        if len(self.heap) == self.k:
            self.theta = self.heap[0][0]
        return True

    def result(self):
        return [(s, -nd) for s, nd in sorted(self.heap, key=lambda x: (-x[0], -x[1]))]


def _blocks(n, block):
    return -(-n // block)


class Cursor:
    """A forward-only cursor over a TermList that counts moves and the blocks it lands in. `d` is the
    docID under the cursor (INF past the end). With `log` (a list), every position the cursor rests on
    is appended to it, so that the blocks decoded can be counted afterwards for any block size
    (decoded_postings)."""
    __slots__ = ('l', 'pos', 'd', 'block', 'last_block', 'st', 'log')

    def __init__(self, l, block, st, log=None):
        self.l, self.pos, self.block, self.last_block, self.st, self.log = l, 0, block, -1, st, log
        self._touch()

    def _touch(self):
        if self.pos < self.l.n:
            self.d = self.l.docs[self.pos]
            if self.log is not None:
                self.log.append(self.pos)
            b = self.pos // self.block
            if b != self.last_block:
                self.last_block = b
                self.st['decoded'] += 1
                self.st['decoded_postings'] += min(self.block, self.l.n - b * self.block)
        else:
            self.d = INF

    def doc(self):
        return self.d

    def score(self):
        self.st['scored'] += 1
        return self.l.imps[self.pos]

    def step(self):
        self.pos += 1
        self.st['moves'] += 1
        self._touch()

    def next_geq(self, d):
        """Move to the first posting with docID >= d (no move if already there)."""
        if self.d < d:
            self.pos = bisect_left(self.l.docs, d, self.pos + 1)
            self.st['moves'] += 1
            self._touch()

    def to_end(self):
        self.pos = self.l.n
        self.st['moves'] += 1
        self._touch()


def decoded_postings(n, positions, block):
    """Postings in the blocks (of `block` postings) that hold the given resting positions of a cursor
    over a list of n postings."""
    return sum(min(block, n - b * block) for b in {p // block for p in positions})


def _stats():
    return dict(scored=0, candidates=0, inserted=0, moves=0, decoded=0, decoded_postings=0)


# ---------------------------------------------------------------------------------------------
# Exhaustive evaluation
# ---------------------------------------------------------------------------------------------
def exhaustive(lists, k, block=64):
    """Score every document that contains a query term. Term at a time with a dict: the scores are
    integers, so the order of addition does not matter."""
    acc = {}
    st = _stats()
    for l in lists:
        for d, s in zip(l.docs, l.imps):
            acc[d] = acc.get(d, 0) + s
        st['scored'] += l.n
        st['moves'] += l.n
        st['decoded'] += _blocks(l.n, block)
        st['decoded_postings'] += l.n
    st['candidates'] = len(acc)
    top = heapq.nsmallest(k, ((-s, d) for d, s in acc.items()))
    st['inserted'] = len(top)
    return [(-ns, d) for ns, d in top], st


# ---------------------------------------------------------------------------------------------
# MaxScore (Turtle and Flood 1995), document at a time, as set out on the page
# ---------------------------------------------------------------------------------------------
def maxscore(lists, k, block=64, trace=None, logs=None):
    st = _stats()
    order = sorted(lists, key=lambda l: (l.U, l.term))        # increasing upper bound
    m = len(order)
    cur = [Cursor(l, block, st, None if logs is None else logs.setdefault(l.term, [])) for l in order]
    P = [0] * (m + 1)                                          # P[j] = U of the j smallest bounds
    for j in range(m):
        P[j + 1] = P[j] + order[j].U
    top = TopK(k)
    e = 0                                                      # lists order[0..e-1] are non-essential
    while True:
        while e < m and P[e + 1] <= top.theta:
            e += 1
        if e == m:
            break
        d = min([c.d for c in cur[e:]])
        if d == INF:
            break
        st['candidates'] += 1
        score, parts = 0, []
        for j in range(e, m):
            c = cur[j]
            if c.d == d:
                s = c.score()
                score += s
                parts.append((order[j].term, s))
                c.step()
        complete = True
        for j in range(e - 1, -1, -1):
            if score + P[j + 1] <= top.theta:
                complete = False
                break
            c = cur[j]
            c.next_geq(d)
            if c.d == d:
                s = c.score()
                score += s
                parts.append((order[j].term, s))
        theta_before = top.theta
        entered = complete and top.offer(score, d)
        if trace is not None:
            trace.append(dict(d=d, essential=[l.term for l in order[e:]], parts=parts, score=score,
                              complete=complete, entered=entered, theta_before=theta_before,
                              theta_after=top.theta, bound_left=None if complete else P[j + 1]))
    st['inserted'] = top.inserted
    return top.result(), st


# ---------------------------------------------------------------------------------------------
# WAND (Broder et al. 2003), as set out on the page
# ---------------------------------------------------------------------------------------------
def _pivot(order, cur, lists, theta):
    acc = 0
    for idx, i in enumerate(order):
        acc += lists[i].U
        if acc > theta:
            return idx
    return None


def wand(lists, k, block=64, trace=None, logs=None):
    st = _stats()
    m = len(lists)
    cur = [Cursor(l, block, st, None if logs is None else logs.setdefault(l.term, [])) for l in lists]
    top = TopK(k)
    while True:
        order = sorted([i for i in range(m) if cur[i].d != INF], key=lambda i: (cur[i].d, i))
        p = _pivot(order, cur, lists, top.theta)
        if p is None:
            break
        pivot = cur[order[p]].doc()
        cursors = [c.doc() for c in cur] if trace is not None else None
        if cur[order[0]].doc() == pivot:
            st['candidates'] += 1
            score, parts = 0, []
            for i in order:
                if cur[i].doc() != pivot:
                    break
                s = cur[i].score()
                score += s
                parts.append((lists[i].term, s))
                cur[i].step()
            theta_before = top.theta
            entered = top.offer(score, pivot)
            if trace is not None:
                trace.append(dict(kind='score', pivot=pivot, pivot_term=lists[order[p]].term, parts=parts,
                                  score=score, entered=entered, theta_before=theta_before,
                                  theta_after=top.theta, cursors=cursors))
        else:
            j = p - 1
            while cur[order[j]].doc() == pivot:
                j -= 1
            i = order[j]
            before = cur[i].doc()
            cur[i].next_geq(pivot)
            if trace is not None:
                trace.append(dict(kind='move', pivot=pivot, pivot_term=lists[order[p]].term,
                                  moved=lists[i].term, before=before, after=cur[i].doc(),
                                  theta_before=top.theta, cursors=cursors))
    st['inserted'] = top.inserted
    return top.result(), st


# ---------------------------------------------------------------------------------------------
# Block-Max WAND (Ding and Suel 2011), as set out on the page
# ---------------------------------------------------------------------------------------------
class BlockMeta:
    """Per-block metadata of a list: the last docID and the largest contribution of each block."""
    __slots__ = ('last', 'bmax')

    def __init__(self, l, block):
        self.last = [l.docs[min(i + block, l.n) - 1] for i in range(0, l.n, block)]
        self.bmax = [max(l.imps[i:i + block]) for i in range(0, l.n, block)]


def block_max_wand(lists, k, block=64, metas=None, trace=None):
    st = _stats()
    st.update(shallow=0, block_fail=0)
    m = len(lists)
    if metas is None:
        metas = [BlockMeta(l, block) for l in lists]
    cur = [Cursor(l, block, st) for l in lists]
    top = TopK(k)
    while True:
        order = sorted([i for i in range(m) if cur[i].d != INF], key=lambda i: (cur[i].d, i))
        p = _pivot(order, cur, lists, top.theta)
        if p is None:
            break
        pivot = cur[order[p]].doc()
        while p + 1 < len(order) and cur[order[p + 1]].doc() == pivot:
            p += 1
        cursors = [c.doc() for c in cur] if trace is not None else None
        bsum, nextb = 0, INF
        for i in order[:p + 1]:
            mt = metas[i]
            j = bisect_left(mt.last, pivot)          # the block that would hold the pivot document
            st['shallow'] += 1
            if j < len(mt.last):
                bsum += mt.bmax[j]
                nextb = min(nextb, mt.last[j] + 1)
        if bsum > top.theta:
            if cur[order[0]].doc() == pivot:
                st['candidates'] += 1
                score = 0
                for i in order[:p + 1]:
                    score += cur[i].score()
                    cur[i].step()
                entered = top.offer(score, pivot)
                if trace is not None:
                    trace.append(dict(kind='score', pivot=pivot, bsum=bsum, score=score, entered=entered,
                                      theta_after=top.theta, cursors=cursors))
            else:
                j = p - 1
                while cur[order[j]].doc() == pivot:
                    j -= 1
                cur[order[j]].next_geq(pivot)
                if trace is not None:
                    trace.append(dict(kind='move', pivot=pivot, bsum=bsum, moved=lists[order[j]].term,
                                      cursors=cursors))
        else:
            st['block_fail'] += 1
            target = nextb
            if p + 1 < len(order):
                target = min(target, cur[order[p + 1]].doc())
            i = max(order[:p + 1], key=lambda i: (lists[i].U, -i))
            if trace is not None:
                trace.append(dict(kind='skip', pivot=pivot, bsum=bsum, moved=lists[i].term, target=target,
                                  theta=top.theta, cursors=cursors))
            if target == INF:
                cur[i].to_end()
            else:
                cur[i].next_geq(target)
    st['inserted'] = top.inserted
    return top.result(), st


def block_meta_bits(l, block, doc_bits, score_bits=32):
    """Bits of block metadata for a list: one last docID and one maximum per block."""
    return _blocks(l.n, block) * (doc_bits + score_bits)


# ---------------------------------------------------------------------------------------------
# Exact rounding, quartiles over seeds, and the check that a page shows what a script computed
# ---------------------------------------------------------------------------------------------
from fractions import Fraction as Fr  # noqa: E402


def half_up(x, places=0):
    """A Fraction rounded half up to `places` decimals, as a string with thousands separators."""
    q = 10 ** places
    n = (abs(x) * q * 2 + 1) // 2
    sign = '-' if x < 0 and n else ''
    whole, frac = divmod(int(n), q)
    return f'{sign}{whole:,}' + (f'.{frac:0{places}d}' if places else '')


def pct(num, den, places=1):
    """num/den as a percentage string, rounded half up from exact arithmetic."""
    return half_up(Fr(num, den) * 100, places)


def median_iqr(values):
    """Median, first and third quartile of a list of Fractions (linear interpolation, as numpy.percentile)."""
    c = sorted(values)

    def quantile(q):
        pos = Fr(len(c) - 1) * q
        lo = int(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (pos - lo) * (c[hi] - c[lo])

    return quantile(Fr(1, 2)), quantile(Fr(1, 4)), quantile(Fr(3, 4))


class Page:
    """Collects the strings a script computed for a page and checks that the page shows them."""

    def __init__(self, slug):
        self.path = ROOT / 'app' / 'content' / 'library' / f'{slug}.md'
        self.text = self.path.read_text(encoding='utf-8') if self.path.exists() else None
        self.missing, self.count = [], 0

    def row(self, *cells):
        """A Markdown table row: printed, and required to appear on the page exactly."""
        line = '| ' + ' | '.join(str(c) for c in cells) + ' |'
        print(line)
        self.need(line)
        return line

    def need(self, shown):
        self.count += 1
        if self.text is not None and shown not in self.text:
            self.missing.append(shown)

    def chk(self, value, shown):
        """value (a string, or a Fraction or number formatted like `shown`) must equal `shown`,
        and the page must show it."""
        if isinstance(value, str):
            got = value
        else:
            places = len(shown.split('.')[1]) if '.' in shown else 0
            got = half_up(Fr(value), places)
        if os.environ.get('QP_DRAFT'):                 # drafting: report instead of stopping
            if got != shown:
                print(f'  CHK got {got}, script expects {shown}')
            return
        assert got == shown, (got, shown)
        self.need(shown)

    def done(self):
        if self.text is None:
            print(f'(no page at {self.path.name} yet: {self.count} strings computed, none checked)')
            return
        assert not self.missing, 'not on the page: ' + ' ;; '.join(self.missing)
        print(f'all {self.count} checked strings appear on {self.path.name}')


def cross_done(*pages):
    """Finish the checks a script makes on other pages that quote its numbers (Page objects for those pages):
    one line of output."""
    missing = [f'{p.path.name}: {s}' for p in pages for s in p.missing]
    assert not missing, 'not on the page that quotes it: ' + ' ;; '.join(missing)
    print(f"cross-page checks passed: {sum(p.count for p in pages)} ({', '.join(p.path.name for p in pages)})")


# ---------------------------------------------------------------------------------------------
# Self-test on random lists
# ---------------------------------------------------------------------------------------------
if __name__ == '__main__':
    import random
    rng = random.Random(5)
    checked = 0
    for case in range(4000):
        N = rng.choice([8, 30, 200])
        m = rng.randint(1, 6)
        hi = rng.choice([1, 3, 50])
        ls = []
        for t in range(m):
            df = rng.randint(1, N)
            docs = sorted(rng.sample(range(1, N + 1), df))
            imps = [rng.randint(0, hi) for _ in docs]
            ls.append(TermList(f't{t}', docs, imps))
        k = rng.choice([1, 2, 3, 10])
        blk = rng.choice([1, 2, 4, 64])
        ref, s0 = exhaustive(ls, k, blk)
        for fn in (maxscore, wand, block_max_wand):
            got, s = fn(ls, k, blk)
            assert got == ref, (case, fn.__name__, got, ref)
            assert s['scored'] <= s0['scored'] and s['decoded'] <= s0['decoded']
        checked += 1
    print(f'qp_common self-test: {checked} random queries, MaxScore, WAND and Block-Max WAND equal the '
          f'exhaustive top k on every one (ties included)')
