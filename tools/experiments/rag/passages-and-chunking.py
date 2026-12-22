"""passages-and-chunking: the site's pages re-cut into passages of several kinds and sizes, and retrieval
measured on the site's evaluation queries with page judgments.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: NumPy, PyTorch CPU,
sentence-transformers) and tools/experiments/dense/encode.py (the pinned encoder of dense-passage-retrieval:
sentence-transformers/all-MiniLM-L6-v2 at 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, 256 word pieces).

    python passages-and-chunking.py --encode [NAME ...]   # encode the dense chunk sets that are not cached yet
                                                          # (heavy: about 10 to 25 minutes each on this machine)
    python passages-and-chunking.py                       # every measurement from the cache; writes
                                                          # data/passages-and-chunking.json and checks the page

Pages: the 679 pages of the frozen snapshot (encode.site_pages(), commit 643484d), so the passages never move.
Every chunk set is cut from the same plain text: the warehouse passages of encode.site_passages() (the site's
chunker, tools/db/chunker.py: runs of whole Markdown blocks of 150 to 400 words inside one h2/h3 section)
with the prefix 'title. heading. ' removed, put back in page order. A page's word stream is, section by
section, the heading's words and then the section's words.

Chunk sets (a chunk always belongs to one page):
    page                 the whole page as one chunk (dense: the encoder reads its first 256 word pieces)
    section              one chunk per h2/h3 section (text before the first heading is section 0)
    warehouse            the site's passages, about 150 to 400 words inside a section (the site's dense vectors)
    win-W-S              windows of W words starting every S words over the page's word stream, ignoring
                         sections; the last window ends at the page's end and may be shorter
Every chunk is indexed with the context prefix 'page title. ' (sections and warehouse passages also with
'section heading. '), as encode.py does, unless its name ends in '-bare' (the chunk's own words only).

Rankers: dense (cosine of the pinned encoder's unit vectors) and BM25 (k1 = 1.2, b = 0.75, idf
ln(1 + (N - n + 0.5)/(n + 0.5)), terms by app.search.analyze: the site's tokens, stop words, Porter stems),
each chunk a document. A page's score is its best chunk's score (MaxP).

Judgments: tools/search/eval/qrels.tsv, topical.tsv and known_items.tsv read from git at QRELS_COMMIT, so
that later grading does not move these numbers. Grades of several judges are averaged (metrics.qrels).
Judged pages outside the snapshot are dropped from a query's ideal ordering (no chunk set can retrieve them).
No query text is printed or written to the data file.
"""
import argparse
import importlib
import json
import math
import sys
import time
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DENSE = ROOT / 'tools' / 'experiments' / 'dense'
for p in (str(DENSE), str(ROOT / 'tools' / 'search' / 'eval')):
    if p not in sys.path:
        sys.path.insert(0, p)
import encode  # noqa: E402
import siteruns  # noqa: E402

encode.THREADS = 2                 # as fast as four on the shared machine (vectors do not depend on it)
M = importlib.import_module('metrics')
EVAL = ROOT / 'tools' / 'search' / 'eval'
QRELS_COMMIT = '3dcfc7e'          # pool of baseline, dense-minilm and hybrid-rrf, all pairs graded
SLUG = 'passages-and-chunking'
OUT = HERE / 'data' / 'passages-and-chunking.json'
LIBRARY_PAGE = ROOT / 'app' / 'content' / 'library' / 'passages-and-chunking.md'
K1, B = 1.2, 0.75
BUDGET = 1000                      # words of chunk text handed to a reader
DENSE_SETS = ['page', 'section', 'warehouse', 'warehouse-bare', 'texttiling', 'win-50-50', 'win-100-100',
              'win-200-200', 'win-100-50', 'win-100-100-bare']
LEX_SETS = ['page', 'section', 'warehouse', 'warehouse-bare', 'texttiling',
            'win-25-25', 'win-50-50', 'win-100-100', 'win-200-200', 'win-400-400',
            'win-50-25', 'win-100-50', 'win-200-100',
            'win-50-50-bare', 'win-100-100-bare', 'win-200-200-bare']
S = encode._app('search')


# ---- the pages as word streams ----------------------------------------------------------------------------
_streams = None


def streams():
    """{slug: {'title', 'sections': [(section_ordinal, heading or None, [words])]}} in page order, rebuilt from
    the warehouse passages (their encoded text minus the prefix)."""
    global _streams
    if _streams is not None:
        return _streams
    out = {}
    for p in encode.site_passages():
        prefix = p['title'] + '. ' + (p['heading'] + '. ' if p['heading'] else '')
        assert p['text'].startswith(prefix)
        words = p['text'][len(prefix):].split()
        page = out.setdefault(p['slug'], {'title': p['title'], 'sections': []})
        secs = page['sections']
        if secs and secs[-1][0] == p['section_ordinal']:
            secs[-1][2].extend(words)
        else:
            assert not secs or secs[-1][0] < p['section_ordinal']
            secs.append((p['section_ordinal'], p['heading'], list(words)))
    _streams = out
    return out


def page_words(page):
    ws = []
    for _, heading, words in page['sections']:
        if heading:
            ws.extend(heading.split())
        ws.extend(words)
    return ws


def windows(n, W, Sd):
    """[start, end) word ranges: a window of W words every Sd words, until one reaches the end."""
    out, s = [], 0
    while True:
        out.append((s, min(s + W, n)))
        if s + W >= n:
            return out
        s += Sd


TT_W, TT_K, TT_S, TT_GAP = 20, 10, 2, 3     # Hearst (1997): w = 20, k = 10, s = 2, n = 1; boundaries >= 3 apart


def texttiling(words):
    """TextTiling, block version (Hearst, 1997), on a page's word stream: token-sequences of TT_W words; at each
    gap the cosine of the term counts of the TT_K sequences on either side (terms by app.search.analyze, so stop
    words count toward a sequence's length but not its similarity); one pass of smoothing over TT_S + 1 values;
    depth score of every local minimum = (left peak - score) + (right peak - score); boundaries at minima whose
    depth exceeds mean - sd / 2 of the minima's depths (Hearst's conservative cutoff), deepest first, at least
    TT_GAP sequences apart. Paragraph breaks are not used (the stream has none). Returns [start, end) ranges."""
    seqs = [words[i:i + TT_W] for i in range(0, len(words), TT_W)]
    m = len(seqs)
    if m < 2 * TT_GAP:
        return [(0, len(words))]
    counts = []
    for s in seqs:
        c = defaultdict(int)
        for w in s:
            for t in _analyze(w):
                c[t] += 1
        counts.append(c)
    raw = []
    for i in range(m - 1):
        b1, b2 = defaultdict(int), defaultdict(int)
        for c in counts[max(0, i - TT_K + 1):i + 1]:
            for t, n in c.items():
                b1[t] += n
        for c in counts[i + 1:i + 1 + TT_K]:
            for t, n in c.items():
                b2[t] += n
        num = sum(n * b2.get(t, 0) for t, n in b1.items())
        den = math.sqrt(sum(n * n for n in b1.values()) * sum(n * n for n in b2.values()))
        raw.append(num / den if den else 0.0)
    h = TT_S // 2
    sc = [math.fsum(raw[max(0, g - h):g + h + 1]) / len(raw[max(0, g - h):g + h + 1]) for g in range(len(raw))]
    depths = []
    for g in range(len(sc)):
        if (g > 0 and sc[g - 1] < sc[g]) or (g < len(sc) - 1 and sc[g + 1] < sc[g]):
            continue
        l = g
        while l > 0 and sc[l - 1] >= sc[l]:
            l -= 1
        r = g
        while r < len(sc) - 1 and sc[r + 1] >= sc[r]:
            r += 1
        depths.append((sc[l] - sc[g] + sc[r] - sc[g], g))
    if not depths:
        return [(0, len(words))]
    ds = [d for d, _ in depths]
    mu = math.fsum(ds) / len(ds)
    sd = math.sqrt(math.fsum((d - mu) ** 2 for d in ds) / len(ds))
    cut = []
    for d, g in sorted(depths, key=lambda x: (-x[0], x[1])):
        if d > mu - sd / 2 and d > 0 and all(abs(g - c) >= TT_GAP for c in cut) and TT_GAP - 1 <= g <= m - 1 - TT_GAP:
            cut.append(g)
    edges = [0] + [(g + 1) * TT_W for g in sorted(cut)] + [len(words)]
    return list(zip(edges[:-1], edges[1:]))


_acache = {}


def _analyze(w):
    t = _acache.get(w)
    if t is None:
        t = _acache[w] = S.analyze(w)
    return t


def chunk_set(name):
    """[(slug, text, content_words)] for a chunk set, pages in slug order. content_words is the number of
    the chunk's own words (without the prefix)."""
    bare = name.endswith('-bare')
    base = name[:-5] if bare else name
    out = []
    if base == 'warehouse':
        for p in encode.site_passages():
            prefix = p['title'] + '. ' + (p['heading'] + '. ' if p['heading'] else '')
            own = p['text'][len(prefix):]
            out.append((p['slug'], own if bare else p['text'], len(own.split())))
        return out
    for slug, page in sorted(streams().items()):
        title = page['title'] + '. '
        if base == 'page':
            ws = page_words(page)
            out.append((slug, ('' if bare else title) + ' '.join(ws), len(ws)))
        elif base == 'section':
            for _, heading, words in page['sections']:
                ws = (heading.split() if heading else []) + words
                if not ws:
                    continue
                pre = '' if bare else title + (heading + '. ' if heading else '')
                out.append((slug, pre + ' '.join(words), len(words)))
        elif base == 'texttiling':
            ws = page_words(page)
            for a, b in texttiling(ws):
                out.append((slug, ('' if bare else title) + ' '.join(ws[a:b]), b - a))
        else:
            _, W, Sd = base.split('-')
            ws = page_words(page)
            for a, b in windows(len(ws), int(W), int(Sd)):
                out.append((slug, ('' if bare else title) + ' '.join(ws[a:b]), b - a))
    return out


# ---- queries and judgments, pinned ------------------------------------------------------------------------
_qj = None


def queries_and_judgments():
    global _qj
    if _qj is None:
        snap = {a['slug'] for a in encode.site_pages()}
        topical = M.read_tsv(EVAL / 'topical.tsv', at=QRELS_COMMIT)
        known = [r for r in M.read_tsv(EVAL / 'known_items.tsv', at=QRELS_COMMIT) if r['slug'] in snap]
        qrels = M.qrels(at=QRELS_COMMIT)
        judged = {q['qid']: {s: g for s, g in qrels.get(q['qid'], {}).items() if s in snap} for q in topical}
        _qj = (topical, known, judged)
    return _qj


# ---- rankers ----------------------------------------------------------------------------------------------
class BM25:
    def __init__(self, chunks):
        self.slugs = [c[0] for c in chunks]
        self.n = len(chunks)
        post = defaultdict(lambda: defaultdict(int))
        lens = np.zeros(self.n)
        cache = {}
        for i, (_, text, _) in enumerate(chunks):
            terms = []
            for w in text.split():
                t = cache.get(w)
                if t is None:
                    t = cache[w] = S.analyze(w)
                terms.extend(t)
            lens[i] = len(terms)
            for t in terms:
                post[t][i] += 1
        self.avg = float(lens.mean())
        self.norm = K1 * (1 - B + B * lens / self.avg)
        self.post = {t: (np.fromiter(d.keys(), dtype=np.int64), np.fromiter(d.values(), dtype=float))
                     for t, d in post.items()}

    def scores(self, query):
        sc = np.zeros(self.n)
        for t in sorted(set(S.analyze(query))):
            if t not in self.post:
                continue
            ids, tf = self.post[t]
            idf = math.log(1 + (self.n - len(ids) + 0.5) / (len(ids) + 0.5))
            sc[ids] += idf * tf * (K1 + 1) / (tf + self.norm[ids])
        return sc


def dense_vectors(name, encode_now=False):
    texts = [c[1] for c in chunk_set(name)]
    path = encode.cache_path(texts)
    if not path.exists() and not encode_now:
        raise SystemExit(f'{name}: vectors not cached; run with --encode {name}')
    return encode.encode(texts)


def truncated_share(name):
    """Share of the chunks whose encoder input is longer than 256 word pieces (special tokens included)."""
    tok = encode.model().tokenizer
    texts = [c[1] for c in chunk_set(name)]
    n = 0
    for i in range(0, len(texts), 2000):
        enc = tok(texts[i:i + 2000], add_special_tokens=True, truncation=False)['input_ids']
        n += sum(len(e) > encode.MAX_LEN for e in enc)
    return n, len(texts)


def page_ranking(scores, slugs, limit=100):
    best = {}
    for s, slug in zip(scores.tolist(), slugs):
        if slug not in best or s > best[slug]:
            best[slug] = s
    return [slug for slug, _ in sorted(best.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def budget(scores, chunks, judged):
    """Fill BUDGET words with the best chunks in score order (the last one cut to fit). Returns (share of the
    budget's words from pages graded 2 or more, share from judged pages, distinct pages)."""
    order = np.lexsort((np.arange(len(scores)), -scores))
    left, rel, jud, pages = BUDGET, 0, 0, set()
    for i in order:
        slug, _, w = chunks[i]
        take = min(w, left)
        if take <= 0:
            break
        pages.add(slug)
        if judged.get(slug, 0.0) >= M.REL:
            rel += take
        if slug in judged:
            jud += take
        left -= take
        if left == 0:
            break
    used = BUDGET - left
    return Fraction(rel, used), Fraction(jud, used), len(pages)


def condensed_ndcg(slugs, judged):
    return siteruns.ndcg10_site([s for s in slugs if s in judged], judged)


def evaluate(kind, name, cache):
    topical, known, judged = queries_and_judgments()
    chunks = chunk_set(name)
    slugs = [c[0] for c in chunks]
    if kind == 'dense':
        V = dense_vectors(name)
        qv = encode.encode([q['query'] for q in topical])
        kv = encode.encode([r['query'] for r in known])
        score_t = [V @ qv[i] for i in range(len(topical))]
        score_k = [V @ kv[i] for i in range(len(known))]
    else:
        idx = BM25(chunks)
        score_t = [idx.scores(q['query']) for q in topical]
        score_k = [idx.scores(r['query']) for r in known]
    per = {'ndcg': [], 'j10': [], 'cndcg': [], 'rr': [], 'bud_rel': [], 'bud_jud': [], 'bud_pages': []}
    for q, sc in zip(topical, score_t):
        jq = judged[q['qid']]
        ranked = page_ranking(sc, slugs)
        per['ndcg'].append(siteruns.ndcg10_site(ranked, jq))
        per['j10'].append(Fraction(sum(s in jq for s in ranked[:10]), 10))
        per['cndcg'].append(condensed_ndcg(ranked, jq))
        r, j, n = budget(np.asarray(sc, dtype=float), chunks, jq)
        per['bud_rel'].append(r)
        per['bud_jud'].append(j)
        per['bud_pages'].append(n)
    for r, sc in zip(known, score_k):
        ranked = page_ranking(sc, slugs)
        rk = siteruns.rank_of(ranked, r['slug'])
        per['rr'].append(Fraction(1, rk) if rk else Fraction(0))
    words = [c[2] for c in chunks]
    res = {'kind': kind, 'name': name, 'chunks': len(chunks), 'words_indexed': sum(words),
           'median_words': float(np.median(words)), 'per_query': per}
    cache[(kind, name)] = res
    return res


def mean(xs):
    xs = list(xs)
    if all(isinstance(x, (Fraction, int)) for x in xs):
        return Fraction(sum(xs, Fraction(0)), len(xs))
    return math.fsum(float(x) for x in xs) / len(xs)


def worked(chk):
    """Worked problems: window counts, split probabilities, the budget bound, a TextTiling cutoff by hand."""
    F = Fraction
    # Problem 1: n = 1,000, W = 100, S = 50 and S = 100
    for S_, J_, cnt, words in ((50, 18, 19, 1900), (100, 9, 10, 1000)):
        J = -((100 - 1000) // S_)
        assert J == J_ and J + 1 == cnt and J * 100 + 1000 - J * S_ == words
        assert len(windows(1000, 100, S_)) == cnt and sum(b - a for a, b in windows(1000, 100, S_)) == words
    cover = [0] * 1000
    for a, b in windows(1000, 100, 50):
        for i in range(a, b):
            cover[i] += 1
    assert [i for i in range(1000) if cover[i] == 1] == list(range(50)) + list(range(950, 1000))
    assert all(cover[i] == 2 for i in range(50, 950))
    # Proposition 2's tightness in general: on a page of n >= W + 1 words the span S - 1 .. W (W - S + 2 words)
    # lies in no window, and every span of W - S + 1 words lies in one (all S <= W <= 12, pages of W + 1 to 40)
    for W in range(1, 13):
        for S_ in range(1, W + 1):
            for n in range(W + 1, 41):
                ws = windows(n, W, S_)
                assert not any(a <= S_ - 1 and W + 1 <= b for a, b in ws)
                L = W - S_ + 1
                assert all(any(a <= s0 and s0 + L <= b for a, b in ws) for s0 in range(n - L + 1))
    # Problem 2: split probability and the largest stride that keeps 60-word spans whole
    assert F(30 - 1, 100) == F(29, 100) and 100 - 60 + 1 == 41
    for L in (30, 60):
        for S_ in (41, 42, 50, 100):
            whole = all(any(a <= s0 and s0 + L <= b for a, b in windows(1000, 100, S_)) for s0 in range(0, 1000 - L + 1))
            assert whole == (L <= 100 - S_ + 1), (L, S_)
    # Problem 4: a TextTiling cutoff on ten smoothed similarities
    sc = [F(62, 100), F(55, 100), F(31, 100), F(40, 100), F(58, 100), F(60, 100), F(52, 100), F(45, 100),
          F(50, 100), F(57, 100)]
    depths = []
    for g in range(len(sc)):
        if (g > 0 and sc[g - 1] < sc[g]) or (g < len(sc) - 1 and sc[g + 1] < sc[g]):
            continue
        l = g
        while l > 0 and sc[l - 1] >= sc[l]:
            l -= 1
        r = g
        while r < len(sc) - 1 and sc[r + 1] >= sc[r]:
            r += 1
        depths.append((sc[l] - sc[g] + sc[r] - sc[g], g))
    assert depths == [(F(60, 100), 2), (F(27, 100), 7)]
    mu = (depths[0][0] + depths[1][0]) / 2
    sd = abs(depths[0][0] - depths[1][0]) / 2          # population sd of two values
    assert mu == F(435, 1000) and sd == F(165, 1000)
    chk(mu - sd / 2, '0.3525', 'P4 conservative cutoff')
    assert mu - sd == F(27, 100)                         # liberal cutoff equals the second depth: not exceeded

    def boundaries(ds, cut):
        out = []
        for d, g in sorted(ds, key=lambda x: (-x[0], x[1])):
            if d > cut and d > 0 and all(abs(g - c) >= TT_GAP for c in out):   # depth 0: not eligible
                out.append(g)
        return sorted(g + 1 for g in out)          # gaps counted from 1, as on the page
    assert boundaries(depths, mu - sd / 2) == [3] and boundaries(depths, mu - sd) == [3]
    # Hearst's reading: a depth at every gap
    every = []
    for g in range(len(sc)):
        l = g
        while l > 0 and sc[l - 1] >= sc[l]:
            l -= 1
        r = g
        while r < len(sc) - 1 and sc[r + 1] >= sc[r]:
            r += 1
        every.append((sc[l] - sc[g] + sc[r] - sc[g], g))
    assert [d for d, _ in every] == [F(x, 100) for x in (0, 7, 60, 20, 2, 0, 8, 27, 7, 0)]
    m2 = sum(d for d, _ in every) / 10
    sd2 = math.sqrt(sum((d - m2) ** 2 for d, _ in every) / 10)
    chk(m2, '0.131', 'P4 every-gap mean')
    chk(sd2, '0.178', 'P4 every-gap sd')
    chk(float(m2) - sd2 / 2, '0.042', 'P4 every-gap conservative')
    chk(-(float(m2) - sd2), '0.047', 'P4 every-gap liberal (negative)')
    assert float(m2) - sd2 < 0
    assert boundaries(every, float(m2) - sd2 / 2) == [3, 8] and boundaries(every, float(m2) - sd2) == [3, 8]
    ssd = math.sqrt(float(sum((d - mu) ** 2 for d, _ in depths)) / 1)
    chk(ssd, '0.233', 'P4 sample sd')
    chk(float(mu) - ssd, '0.202', 'P4 sample liberal')
    assert boundaries(depths, float(mu) - ssd) == [3, 8]
    chk(float(mu) - ssd / 2, '0.318', 'P4 sample conservative')
    assert boundaries(depths, float(mu) - ssd / 2) == [3]
    # the third reading: valleys keep their depths, every other gap 0, statistics over all ten gaps
    third = [(next((d for d, gg in depths if gg == g), F(0)), g) for g in range(10)]
    m3 = sum(d for d, _ in third) / 10
    sd3 = math.sqrt(sum((d - m3) ** 2 for d, _ in third) / 10)
    chk(m3, '0.087', 'P4 third mean')
    chk(sd3, '0.189', 'P4 third sd')
    chk(-(float(m3) - sd3 / 2), '0.008', 'P4 third conservative (negative)')
    chk(-(float(m3) - sd3), '0.102', 'P4 third liberal (negative)')
    assert float(m3) - sd3 / 2 < 0
    assert boundaries(third, float(m3) - sd3 / 2) == [3, 8] and boundaries(third, float(m3) - sd3) == [3, 8]


# ---- main -------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--encode', nargs='*')
    args = ap.parse_args()
    if args.encode is not None:
        for name in (args.encode or DENSE_SETS):
            t0 = time.time()
            texts = [c[1] for c in chunk_set(name)]
            if encode.cache_path(texts).exists():
                print(name, 'cached', flush=True)
                continue
            encode.encode(texts)
            print(f'{name}: {len(texts)} chunks encoded in {time.time() - t0:.0f} s', flush=True)
        return
    t0 = time.time()
    topical, known, judged = queries_and_judgments()
    print(f'pages {len(streams())}; topical queries {len(topical)}; known items in the snapshot {len(known)}; '
          f'judged pairs on snapshot pages {sum(len(v) for v in judged.values())}')
    # Proposition 1 on the pages: J + 1 windows per page, J = ceil((n - W)/S), holding J W + n - J S words
    for name in [n for n in LEX_SETS if n.startswith('win-')]:
        _, W, Sd = name.replace('-bare', '').split('-')
        W, Sd = int(W), int(Sd)
        count = words = 0
        for page in streams().values():
            n = len(page_words(page))
            J = max(0, -((W - n) // Sd)) if n > W else 0
            count += J + 1
            words += J * W + n - J * Sd if n > W else n
        cs = chunk_set(name)
        assert count == len(cs) and words == sum(c[2] for c in cs), name
    print('Proposition 1 holds for every window set')
    cache = {}
    rows = []
    for kind, names in (('dense', DENSE_SETS), ('bm25', LEX_SETS)):
        for name in names:
            try:
                r = evaluate(kind, name, cache)
            except SystemExit as e:
                print('  skip', e)
                continue
            per = r['per_query']
            row = {'kind': kind, 'name': name, 'chunks': r['chunks'], 'words_indexed': r['words_indexed'],
                   'median_words': r['median_words'],
                   'ndcg10': mean(per['ndcg']), 'j10': float(mean(per['j10'])), 'cndcg10': mean(per['cndcg']),
                   'mrr': float(mean(per['rr'])), 'budget_rel': float(mean(per['bud_rel'])),
                   'budget_judged': float(mean(per['bud_jud'])), 'budget_pages': float(mean(per['bud_pages']))}
            rows.append(row)
            print(f"{kind:5} {name:18} chunks {r['chunks']:6} med {r['median_words']:6.1f}  nDCG {row['ndcg10']:.3f} "
                  f"J {row['j10']:.3f} cnDCG {row['cndcg10']:.3f} MRR {row['mrr']:.3f}  budget rel {row['budget_rel']:.3f} "
                  f"jud {row['budget_judged']:.3f} pages {row['budget_pages']:.2f}", flush=True)
    # paired comparisons against the warehouse passages of the same ranker
    comps = []
    for (kind, name), r in sorted(cache.items()):
        ref = cache.get((kind, 'warehouse'))
        if not ref or name == 'warehouse':
            continue
        for metric in ('ndcg', 'rr', 'cndcg'):
            a = [float(x) for x in ref['per_query'][metric]]
            b = [float(x) for x in r['per_query'][metric]]
            d, lo, hi, p = siteruns.paired_boot(a, b)
            comps.append({'kind': kind, 'name': name, 'metric': metric, 'diff': d, 'lo': lo, 'hi': hi, 'p_le0': p})
            print(f'  {kind:5} {name:18} {metric:5} minus warehouse {d:+.3f} [{lo:+.3f}, {hi:+.3f}] P(<=0) {p:.3f}')
    # the context prefix and the overlap, each against the same windows without it
    pairs = [('warehouse', 'warehouse-bare'), ('win-50-50', 'win-50-50-bare'), ('win-100-100', 'win-100-100-bare'),
             ('win-200-200', 'win-200-200-bare'), ('win-50-50', 'win-50-25'), ('win-100-100', 'win-100-50'),
             ('win-200-200', 'win-200-100')]
    for kind in ('bm25', 'dense'):
        for a_name, b_name in pairs:
            ra, rb = cache.get((kind, a_name)), cache.get((kind, b_name))
            if not ra or not rb:
                continue
            for metric in ('ndcg', 'rr', 'cndcg', 'bud_rel'):
                a = [float(x) for x in ra['per_query'][metric]]
                b = [float(x) for x in rb['per_query'][metric]]
                d, lo, hi, p = siteruns.paired_boot(a, b)
                comps.append({'kind': kind, 'name': b_name, 'base': a_name, 'metric': metric, 'diff': d,
                              'lo': lo, 'hi': hi, 'p_le0': p})
                print(f'  {kind:5} {b_name:18} {metric:7} minus {a_name:12} {d:+.3f} [{lo:+.3f}, {hi:+.3f}]')
    trunc = {}
    for name in DENSE_SETS:
        n, tot = truncated_share(name)
        trunc[name] = [n, tot]
        print(f'  truncated at 256 word pieces: {name:18} {n}/{tot} = {n / tot:.3f}')
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({'qrels_commit': QRELS_COMMIT, 'snapshot_commit': encode.SNAPSHOT_COMMIT,
                               'rows': rows, 'comparisons': comps, 'truncated': trunc}, indent=1), encoding='utf-8')
    if all((k, n) in cache for k, ns in (('dense', DENSE_SETS), ('bm25', LEX_SETS)) for n in ns):
        page_checks(rows, comps, trunc)
    print(f'done in {time.time() - t0:.0f} s')


def page_checks(rows, comps, trunc):
    chk = siteruns.Checks()
    R = {(r['kind'], r['name']): r for r in rows}
    main = ('ndcg10', 'j10', 'cndcg10', 'mrr')
    budget = ('budget_pages', 'budget_rel', 'budget_judged')
    shown = {}
    for n in ('page', 'section', 'warehouse', 'texttiling', 'win-25-25', 'win-50-50', 'win-100-100', 'win-200-200',
              'win-400-400'):
        shown[('bm25', n)] = list(main)
    for n in ('page', 'section', 'warehouse', 'texttiling', 'win-50-50', 'win-100-100', 'win-200-200',
              'warehouse-bare', 'win-100-100-bare', 'win-100-50'):
        shown[('dense', n)] = list(main)
    for n in ('win-50-25', 'win-100-50', 'win-200-100'):
        shown[('bm25', n)] = ['ndcg10', 'mrr', 'budget_pages']
    for n in ('win-50-50', 'win-100-100', 'win-200-200'):
        shown[('bm25', n)] += ['budget_pages', 'budget_rel']
    for n in ('win-50-50-bare', 'win-100-100-bare', 'win-200-200-bare', 'warehouse-bare'):
        shown[('bm25', n)] = ['ndcg10', 'budget_rel']
    shown[('bm25', 'warehouse')] += ['budget_rel']
    for k, n in (('bm25', 'page'), ('bm25', 'warehouse'), ('bm25', 'win-50-50'), ('bm25', 'win-400-400'),
                 ('dense', 'page'), ('dense', 'warehouse'), ('dense', 'win-50-50'), ('dense', 'win-200-200')):
        shown[(k, n)] = list(dict.fromkeys(shown[(k, n)] + list(budget)))
    shown[('dense', 'warehouse-bare')] += ['budget_pages', 'budget_rel']
    shown[('dense', 'win-100-50')] += ['budget_pages']
    shown[('dense', 'win-100-100')] += ['budget_pages']
    for (kind, name), keys in shown.items():
        r = R[(kind, name)]
        for key in keys:
            places = 2 if key == 'budget_pages' else 3
            chk(r[key], siteruns.half_up(r[key], places), f'{kind} {name} {key}')
        if 'j10' in keys:
            chk.text(f"{r['chunks']:,}")
    for name, (n, tot) in trunc.items():
        chk(Fraction(n, tot), siteruns.half_up(Fraction(n, tot), 3), f'trunc {name}')
    assert trunc['win-50-50'][0] == 8
    # each shown comparison as a whole phrase, with its signs: '$-0.037$ [$-0.070$, $-0.003$]' where the page
    # writes signs, or magnitudes '0.127 [0.090, 0.165]' only when the whole interval lies on one side of zero
    # (the page's words then give the direction, checked by reading)
    def sgn(x):
        t = siteruns.half_up(x, 3)
        return t if t.startswith('-') else '+' + t
    text = (LIBRARY_PAGE).read_text(encoding='utf-8')
    found = set()
    for c in comps:
        key = (c['kind'], c['name'], c.get('base', 'warehouse'), c['metric'])
        if key not in SHOWN_COMPS or key in found:
            continue
        d, lo, hi = c['diff'], c['lo'], c['hi']
        signed = f"${sgn(d)}$ [${sgn(lo)}$, ${sgn(hi)}$]"
        if signed in text:
            chk.text(signed)
        else:
            assert (lo > 0 and hi > 0 and d > 0) or (lo < 0 and hi < 0 and d < 0), key
            a, b = sorted((abs(lo), abs(hi)))
            mag = f"{siteruns.half_up(abs(d), 3)} [{siteruns.half_up(a, 3)}, {siteruns.half_up(b, 3)}]"
            assert mag in text, (key, signed, mag)
            chk.text(mag)
        found.add(key)
    assert found == SHOWN_COMPS, SHOWN_COMPS - found
    # the judgments at QRELS_COMMIT: five model batches and the owner's 150, averaged where a pair has several
    rows_q = M.read_tsv(EVAL / 'qrels.tsv', at=QRELS_COMMIT)
    from collections import Counter
    cnt = Counter(r['judge'] for r in rows_q)
    assert cnt == {'claude-sonnet-5-5-skim': 1199, 'claude-sonnet-5-5-hybrid': 681, 'claude-sonnet-5-5-full': 150,
                   'mdb': 150, 'claude-sonnet-5-5-refresh': 95, 'claude-sonnet-5-5-wave2': 9}, cnt
    judges = {}
    for r in rows_q:
        judges.setdefault((r['qid'], r['slug']), set()).add(r['judge'])
    multi = [v for v in judges.values() if len(v) > 1]
    assert len(multi) == 150 and all(v == {'mdb', 'claude-sonnet-5-5-skim', 'claude-sonnet-5-5-full'} for v in multi)
    sets = {r['name'] for r in M.read_tsv(EVAL / 'judgment-sets.tsv', at=QRELS_COMMIT)}
    assert set(cnt) <= sets
    for x in ('1,199', '681', '150', '95', '2,271,270'):
        chk.text(x)
    for s in ('2,301,250', '4,551,050', '3,189'):
        chk.text(s)
    assert R[('bm25', 'win-100-50')]['words_indexed'] == 4_551_050 and R[('bm25', 'page')]['words_indexed'] == 2_301_250
    assert R[('bm25', 'page')]['median_words'] == 3189 and R[('bm25', 'texttiling')]['median_words'] == 240
    worked(chk)
    n_extra = extra_checks(chk, R, comps, trunc)
    print(f'universals and wording checked: {n_extra}')
    chk.done(SLUG)


def extra_checks(chk, R, comps, trunc):
    """Checks added in the fix round: percent forms, medians, the bootstrap's settings, and the general statements
    the page makes about the whole printed output (overlap, prefix, boundaries, monotone MRR, budget ranges)."""
    import inspect
    n = 0

    def comp(kind, name, base, metric):
        hits = [c for c in comps if c['kind'] == kind and c['name'] == name and c.get('base', 'warehouse') == base
                and c['metric'] == metric]
        assert len(hits) >= 1, (kind, name, base, metric)
        return hits[0]

    def zero_in(c):
        return c['lo'] <= 0 <= c['hi']
    # percent forms of two truncation shares
    for name, shown in (('win-200-200', '82.9'), ('texttiling', '78.3')):
        k, tot = trunc[name]
        chk(Fraction(100 * k, tot), shown, f'trunc % {name}')
        chk.text(shown + '%')
        n += 1
    # medians of sections and warehouse passages (TextTiling's 240 is asserted above)
    assert R[('bm25', 'section')]['median_words'] == 201 and R[('bm25', 'warehouse')]['median_words'] == 198
    assert R[('dense', 'section')]['median_words'] == 201 and R[('dense', 'warehouse')]['median_words'] == 198
    chk.text('(240 and 201 words against 198)')
    n += 1
    # the bootstrap's settings as the page states them
    sig = inspect.signature(siteruns.paired_boot).parameters
    assert sig['resamples'].default == 10_000
    src = inspect.getsource(siteruns.paired_boot)
    assert 'np.percentile(means, [2.5, 97.5])' in src
    chk.text('95% percentile bootstrap interval from 10,000 resamples')
    n += 1
    # overlap: every page-measure interval of overlapped windows against the same windows without overlap has zero
    for kind, a, b in (('bm25', 'win-50-50', 'win-50-25'), ('bm25', 'win-100-100', 'win-100-50'),
                       ('bm25', 'win-200-200', 'win-200-100'), ('dense', 'win-100-100', 'win-100-50')):
        for metric in ('ndcg', 'cndcg', 'rr'):
            assert zero_in(comp(kind, b, a, metric)), (kind, b, metric)
            n += 1
    # overlap: fewer pages in the budget at every size
    for kind, a, b in (('bm25', 'win-50-50', 'win-50-25'), ('bm25', 'win-100-100', 'win-100-50'),
                       ('bm25', 'win-200-200', 'win-200-100'), ('dense', 'win-100-100', 'win-100-50')):
        assert R[(kind, b)]['budget_pages'] < R[(kind, a)]['budget_pages'], (kind, b)
        n += 1
    # BM25 prefix: every nDCG and budget-share loss excludes zero; for windows, known-item differences include zero;
    # the losses are largest for the smallest windows
    for a in ('warehouse', 'win-50-50', 'win-100-100', 'win-200-200'):
        for metric in ('ndcg', 'bud_rel'):
            assert comp('bm25', a + '-bare', a, metric)['hi'] < 0, (a, metric)
            n += 1
    for a in ('win-50-50', 'win-100-100', 'win-200-200'):
        assert zero_in(comp('bm25', a + '-bare', a, 'rr')), a
        n += 1
    for metric in ('ndcg', 'bud_rel'):
        d = [comp('bm25', a + '-bare', a, metric)['diff'] for a in ('win-50-50', 'win-100-100', 'win-200-200')]
        assert d[0] < d[1] < d[2] < 0, (metric, d)
        n += 1
    # the kind of boundary: no detectable topical difference, either retriever
    for kind in ('bm25', 'dense'):
        for name in ('section', 'texttiling', 'win-200-200'):
            for metric in ('ndcg', 'cndcg'):
                assert zero_in(comp(kind, name, 'warehouse', metric)), (kind, name, metric)
                n += 1
    # dense 200-word windows: known-item MRR not detectably below the warehouse passages
    assert zero_in(comp('dense', 'win-200-200', 'warehouse', 'rr'))
    n += 1
    # known-item MRR rises with every step in window size (BM25 then whole pages; dense windows)
    seq = [R[('bm25', f'win-{w}-{w}')]['mrr'] for w in (25, 50, 100, 200, 400)] + [R[('bm25', 'page')]['mrr']]
    assert all(x < y for x, y in zip(seq, seq[1:])), seq
    seq = [R[('dense', f'win-{w}-{w}')]['mrr'] for w in (50, 100, 200)]
    assert all(x < y for x, y in zip(seq, seq[1:])), seq
    n += 2
    # condensed nDCG@10 of the BM25 table's rows spans 0.685 to 0.717
    table = ('page', 'section', 'warehouse', 'texttiling', 'win-25-25', 'win-50-50', 'win-100-100', 'win-200-200',
             'win-400-400')
    vals = [R[('bm25', x)]['cndcg10'] for x in table]
    chk(min(vals), '0.685', 'cndcg min')
    chk(max(vals), '0.717', 'cndcg max')
    chk.text('spans only 0.685 to 0.717 across the sets of the table')
    n += 1
    # budget shares from pages graded 2 or more: with and without the prefix, every set of either retriever
    pre = [r['budget_rel'] for k, r in R.items() if not k[1].endswith('-bare')]
    bare = [r['budget_rel'] for k, r in R.items() if k[1].endswith('-bare')]
    chk(min(pre), '0.664', 'budget prefix min')
    chk(max(pre), '0.757', 'budget prefix max')
    chk(min(bare), '0.510', 'budget bare min')
    chk(max(bare), '0.655', 'budget bare max')
    chk.text('ran from 0.664 to 0.757 for the sets with the prefix and from 0.510 to 0.655 for those without')
    n += 1
    # most pages are longer than 1,000 words
    long_pages = sum(len(page_words(p)) > 1000 for p in streams().values())
    assert 2 * long_pages > len(streams()), long_pages
    n += 1
    return n


SHOWN_BUDGET = {('bm25', n) for n in ('page', 'warehouse', 'win-50-50', 'win-400-400', 'win-50-25', 'win-100-100',
                                      'win-100-50', 'win-200-200', 'win-200-100', 'win-50-50-bare',
                                      'win-100-100-bare', 'win-200-200-bare', 'warehouse-bare', 'win-25-25')} | \
               {('dense', n) for n in ('page', 'warehouse', 'win-50-50', 'win-200-200', 'warehouse-bare')}
SHOWN_COMPS = {('bm25', n, 'warehouse', m) for n, m in (
    ('win-25-25', 'ndcg'), ('win-50-50', 'ndcg'), ('win-400-400', 'ndcg'), ('win-200-100', 'ndcg'), ('page', 'rr'),
    ('section', 'ndcg'), ('texttiling', 'ndcg'), ('win-200-200', 'ndcg'), ('texttiling', 'rr'), ('section', 'rr'),
    ('warehouse-bare', 'ndcg'), ('warehouse-bare', 'rr'))} | {('dense', n, 'warehouse', m) for n, m in (
    ('page', 'ndcg'), ('page', 'cndcg'), ('page', 'rr'), ('win-100-100', 'cndcg'), ('texttiling', 'rr'),
    ('warehouse-bare', 'ndcg'), ('warehouse-bare', 'bud_rel'))} | {
    ('dense', 'win-100-50', 'win-100-100', 'ndcg'), ('dense', 'win-100-50', 'win-100-100', 'rr'),
    ('dense', 'win-100-50', 'win-100-100', 'bud_rel'), ('dense', 'win-100-100-bare', 'win-100-100', 'ndcg'),
    ('dense', 'win-100-100-bare', 'win-100-100', 'bud_rel')}


if __name__ == '__main__':
    main()
