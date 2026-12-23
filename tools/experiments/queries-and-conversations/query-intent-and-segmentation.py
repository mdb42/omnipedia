"""Every number of the library article query-intent-and-segmentation.

Needs the repository environment (the .venv: Python 3.11 with NumPy, SciPy, scikit-learn 1.5.2, NLTK and
ir_datasets). Run from anywhere:

    python query-intent-and-segmentation.py            # compute, print, check every shown number on the page
    QIS_DRAFT=1 python query-intent-and-segmentation.py  # report mismatches instead of failing

The design was frozen before the first run in prereg/query-intent-and-segmentation.md (its SHA-256 is recorded in
the JSON); seeds and settings are those of that file.

Data, downloaded once into the system temporary folder (never into the repository) and checked by hash:
- ORCAS-I gold (Alexander, Kusa and de Vries 2022; TU Wien research data, DOI 10.48436/pp7xz-n9a06, CC BY 4.0):
  1,000 ORCAS queries with the clicked URL and a label by two annotators. Only this file is used.
- English Wikipedia's namespace-0 titles, dump of 1 December 2026 (CC BY-SA 4.0), about 110 MB.
- Cranfield through ir_datasets, analyzed by ../cranfield/cranexp.py; the dependence model's features come from
  ../cranfield/term_dependence.py (imported, unchanged).

What it computes
----------------
E1. Cranfield: query segmentations (PMI threshold, Wikipedia titles, Hagen et al.'s naive score with Cranfield
    n-gram counts, a random control over 30 seeds) restricting the sequential dependence model's pair features;
    quoting segments as phrase filters on BM25 (all quoted, and the oracle over quoted versions). Every comparison
    on the 113 test queries of cranexp's split; the PMI threshold chosen on the 112 development queries.
E2. ORCAS-I gold: majority, Jansen et al.'s query characteristics, the click rule (Levenshtein ratio of query and
    clicked domain, ORCAS-I's 0.55; a threshold tuned per split as a secondary), logistic regression on the query
    and on query plus URL over 30 stratified splits; McNemar tests, bootstrap intervals, break-even ratios.
E3. This site's search (BM25F, no dense fusion on either side): the known-item queries of tools/search/queries.tsv
    with their Wikipedia-title and site-title segments quoted.

Writes data/query-intent-and-segmentation.json. Run time: a few minutes (see the JSON's "seconds").
"""
import collections
import gzip
import hashlib
import itertools
import json
import math
import os
import random
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRAN = ROOT / 'tools' / 'experiments' / 'cranfield'
PAGE = ROOT / 'app' / 'content' / 'library' / 'query-intent-and-segmentation.md'
OUT = HERE / 'data' / 'query-intent-and-segmentation.json'
PREREG = HERE / 'prereg' / 'query-intent-and-segmentation.md'
CACHE = Path(tempfile.gettempdir()) / 'omnipedia-query-intent'
DRAFT = bool(os.environ.get('QIS_DRAFT'))

GOLD_URL = 'https://researchdata.tuwien.ac.at/records/pp7xz-n9a06/files/ORCAS-I-gold.tsv?download=1'
GOLD_MD5 = 'd7634ed17e676afb015ae16d867a0809'
TITLES_URL = 'https://dumps.wikimedia.org/enwiki/20261201/enwiki-20261201-all-titles-in-ns0.gz'
TITLES_SHA256 = 'c35cbf711e062693ca31aa3a7802b0dac4a8b68d9865ca78cb069307ae141faf'

T0 = time.perf_counter()
SECONDS = {}
sys.path.insert(0, str(CRAN))
cwd = os.getcwd()
os.chdir(CRAN)
import cranexp as C  # noqa: E402
import term_dependence as TD  # noqa: E402
os.chdir(cwd)
SECONDS['load Cranfield and positional index'] = time.perf_counter() - T0


# ---- checks ------------------------------------------------------------------------------------------------
def half_up(x, places):
    """x rounded half up at the given decimals, from its exact value (a float at its exact binary value)."""
    q = Fr(x) * 10 ** places
    n = math.floor(q + Fr(1, 2)) if q >= 0 else -math.floor(-q + Fr(1, 2))
    s = f'{abs(n):0{places + 1}d}'
    out = (s[:-places] + '.' + s[-places:]) if places else s
    whole, _, frac = out.partition('.')
    out = f'{int(whole):,}' + ('.' + frac if frac else '')
    return ('-' if n < 0 else '') + out


SHOWN = []


def chk(value, shown, what=''):
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(value, places)
    if got != shown.replace('−', '-'):
        if DRAFT:
            print(f'   [draft] {what}: computed {got}, script says {shown}')
            return got
        raise AssertionError((what, got, shown))
    SHOWN.append((shown, what))
    return shown


def on_page():
    if not PAGE.exists():
        print(f'(page not written yet; {len(SHOWN)} values computed)')
        return
    text = PAGE.read_text(encoding='utf-8').replace('−', '-')
    missing = [(s, w) for s, w in SHOWN if s.replace('−', '-') not in text]
    if missing:
        msg = f'not on the page: {missing}'
        if DRAFT:
            print(msg)
            return
        raise AssertionError(msg)
    print(f'all {len(SHOWN)} checked values are on the page')


def fmean(xs):
    xs = list(xs)
    return math.fsum(xs) / len(xs)


def holm(ps):
    """Holm-adjusted p-values, in the input order."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        adj[i] = run
    return adj


def quartiles(v):
    v = np.asarray(v, dtype=float)
    return float(np.percentile(v, 25)), float(np.median(v)), float(np.percentile(v, 75))


# ---- data --------------------------------------------------------------------------------------------------
def fetch(url, path, algo, digest):
    CACHE.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print(f'downloading {url}')
        req = urllib.request.Request(url, headers={'User-Agent': 'research-script/1.0'})
        tmp = path.with_suffix(path.suffix + '.part')
        with urllib.request.urlopen(req) as r, open(tmp, 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        tmp.replace(path)
    h = hashlib.new(algo)
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    assert h.hexdigest() == digest, (path, h.hexdigest())
    return path


TOK = re.compile(r'[a-z0-9]+')


def toks(text):
    return TOK.findall(text.lower())


RESULT = {'prereg_sha256': hashlib.sha256(PREREG.read_bytes()).hexdigest() if PREREG.exists() else None}
print('prereg sha256', RESULT['prereg_sha256'])
# the frozen design must be the one registered on 2026-12-23T13:49:41Z
assert RESULT['prereg_sha256'] == 'bd8ddfb137ba2bb4574e31bd1ccdd72c6cb8f38b70b5399fb6e23ce324c49699', 'prereg/query-intent-and-segmentation.md changed'

# ============================================================================================================
# E1. Cranfield
# ============================================================================================================
t1 = time.perf_counter()
qids = sorted(C.queries, key=int)
rng7 = random.Random(7)
sh = qids[:]
rng7.shuffle(sh)
dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
assert len(dev) == 112 and len(test) == 113
texts = {q.query_id: q.text for q in C.ds.queries_iter()}
STOP = C.STOP
cf = {t: sum(p.values()) for t, p in C.postings.items()}
T = TD.T
assert T == sum(C.dlen.values())

surface, analyzed, qterms, pairs = {}, {}, {}, {}
for q in qids:
    w = toks(texts[q])
    surface[q] = w
    an = [(C.stem(x), i) for i, x in enumerate(w) if x not in STOP]       # (term, surface position)
    assert [t for t, _ in an] == C.queries[q], q
    analyzed[q] = an
    qt = [(t, i, k) for k, (t, i) in enumerate(an) if t in C.postings]   # in-vocabulary terms
    qterms[q] = qt
    pl = [(qt[j][0], qt[j + 1][0], qt[j][1], qt[j + 1][1], qt[j][2], qt[j + 1][2])
          for j in range(len(qt) - 1) if qt[j][0] != qt[j + 1][0]]
    assert [(a, b) for a, b, *_ in pl] == TD.query_pairs(C.queries[q]), q
    pairs[q] = pl
words_all = [len(surface[q]) for q in qids]
print(f'E1. Cranfield: {len(qids)} queries, {fmean(words_all):.1f} surface words on average '
      f'(median {np.median(words_all):.0f}, {min(words_all)} to {max(words_all)}); '
      f'{fmean(len(pairs[q]) for q in qids):.1f} adjacent analyzed pairs on average')

# per-query feature matrices: f_T per candidate document, f_O and f_U per pair and document
FEAT = {}
for q in qids:
    qt = TD.query_terms(C.queries[q])
    cand = set()
    for t in set(qt):
        cand |= set(C.postings[t])
    cand = sorted(cand, key=int)
    ln = np.array([C.dlen[d] for d in cand], dtype=float)
    fT = np.zeros(len(cand))
    for t in qt:
        p = C.postings[t]
        fT += np.array([TD.smoothed(p.get(d, 0), TD.pc[t] * T, C.dlen[d]) for d in cand])
    O = np.zeros((len(pairs[q]), len(cand)))
    U = np.zeros((len(pairs[q]), len(cand)))
    cfo_list = []
    for j, (a, b, *_) in enumerate(pairs[q]):
        o, cfo, u, cfu = TD.pair_stats(a, b, TD.WINDOW)
        cfo_list.append(cfo)
        if cfo:
            O[j] = [TD.smoothed(o.get(d, 0), cfo, C.dlen[d]) for d in cand]
        if cfu:
            U[j] = [TD.smoothed(u.get(d, 0), cfu, C.dlen[d]) for d in cand]
    FEAT[q] = (cand, np.array([int(d) for d in cand]), fT, O, U, cfo_list)


def rank_kept(q, mask, lam=TD.PAPER):
    cand, ids, fT, O, U, _ = FEAT[q]
    m = np.asarray(mask, dtype=float)
    sc = lam[0] * fT + lam[1] * (m @ O if len(m) else 0) + lam[2] * (m @ U if len(m) else 0)
    order = np.lexsort((ids, -sc))
    return [cand[i] for i in order[:1000]]


def ap_of(q, r):
    return C.ap(r[:1000], C.qrels[q])


def nd_of(q, r):
    return C.ndcg(r[:1000], C.qrels[q])


def run_mask(masks):
    return {q: (ap_of(q, r), nd_of(q, r)) for q in qids for r in [rank_kept(q, masks[q])]}


none_m = {q: [0] * len(pairs[q]) for q in qids}
all_m = {q: [1] * len(pairs[q]) for q in qids}
R_none, R_all = run_mask(none_m), run_mask(all_m)
# the restricted ranker reproduces term_dependence's rankings
for q in ('185', '1', '2'):
    s = TD.feature_sums(C.queries[q])
    assert [d for d in TD.rank_from(s, TD.PAPER)][:1000] == rank_kept(q, all_m[q]), q
    assert [d for d in TD.rank_from(s, (1, 0, 0))][:1000] == rank_kept(q, none_m[q], (1, 0, 0)), q
FI = {q: (ap_of(q, rank_kept(q, none_m[q], (1, 0, 0))),) for q in qids}
assert all(abs(FI[q][0] - R_none[q][0]) < 1e-12 for q in qids)   # no pairs = query likelihood


def MAP(R, qs, i=0):
    return fmean(R[q][i] for q in qs)


print(f'   FI (no pairs): MAP all {MAP(R_none, qids):.4f}, test {MAP(R_none, test):.4f}; '
      f'SDM (all pairs): all {MAP(R_all, qids):.4f}, test {MAP(R_all, test):.4f}')
assert half_up(MAP(R_all, qids), 4) == '0.2907' and half_up(MAP(R_none, qids), 4) == '0.2844'     # P1
assert half_up(MAP(R_all, test), 4) == '0.2937' and half_up(MAP(R_none, test), 4) == '0.2843'

# ---- segmenter 3: PMI threshold -------------------------------------------------------------------------
PMI = {}
for q in qids:
    v = []
    for a, b, *_ in pairs[q]:
        cfo = TD.pair_stats(a, b, TD.WINDOW)[1]
        v.append(math.log(cfo * T / (cf[a] * cf[b])) if cfo else None)
    PMI[q] = v
GRID = [0, 1, 2, 3, 4, 5, 6]
pmi_runs = {}
for th in GRID:
    masks = {q: [1 if (p is not None and p >= th) else 0 for p in PMI[q]] for q in qids}
    pmi_runs[th] = (masks, run_mask(masks))
dev_map = {th: MAP(pmi_runs[th][1], dev) for th in GRID}
theta = max(GRID, key=lambda th: (dev_map[th], -th))
pmi_m, R_pmi = pmi_runs[theta]
print('   PMI threshold, development MAP by theta: '
      + ', '.join(f'{th}: {dev_map[th]:.4f}' for th in GRID) + f'; chosen theta = {theta}')

# Proposition 2: each decision depends on its own pair only (recompute with the other words removed)
for q in qids:
    for j, (a, b, *_) in enumerate(pairs[q]):
        cfo = TD.pair_stats(a, b, TD.WINDOW)[1]
        alone = (math.log(cfo * T / (cf[a] * cf[b])) >= theta) if cfo else False
        assert alone == bool(pmi_m[q][j])

# ---- Wikipedia titles ------------------------------------------------------------------------------------
t_titles = time.perf_counter()
gold_path = fetch(GOLD_URL, CACHE / 'ORCAS-I-gold.tsv', 'md5', GOLD_MD5)
titles_path = fetch(TITLES_URL, CACHE / 'enwiki-20261201-all-titles-in-ns0.gz', 'sha256', TITLES_SHA256)

sys.path.insert(0, str(ROOT))
SITE_ROWS = [l.split('\t') for l in (ROOT / 'tools/search/queries.tsv').read_text(encoding='utf-8').splitlines()
             if l.strip() and not l.startswith('#')]
WANTED = set()
for ws in list(surface.values()) + [toks(r[0]) for r in SITE_ROWS]:
    for i in range(len(ws)):
        for L in range(2, 7):
            if i + L <= len(ws):
                WANTED.add(tuple(ws[i:i + L]))
TITLES = set()
n_lines = 0
with gzip.open(titles_path, 'rt', encoding='utf-8', errors='replace') as f:
    next(f)                                    # header "page_title"
    for line in f:
        n_lines += 1
        tt = tuple(TOK.findall(line.replace('_', ' ').lower()))
        if 2 <= len(tt) <= 6 and tt in WANTED:
            TITLES.add(tt)
SECONDS['stream Wikipedia titles'] = time.perf_counter() - t_titles
print(f'   Wikipedia titles: {n_lines:,} titles in the dump; {len(TITLES):,} match a span of a query')


def candidates(ws, titles):
    out = []
    for i in range(len(ws)):
        for L in range(2, 7):
            j = i + L
            if j <= len(ws) and tuple(ws[i:j]) in titles and ws[i] not in STOP and ws[j - 1] not in STOP:
                out.append((i, j))
    return out


def title_segments(ws, titles):
    """Non-overlapping title spans covering the most words, then fewest segments, then earliest starts.
    The DP value is checked against enumeration of every non-overlapping set of candidates."""
    cands = candidates(ws, titles)
    n = len(ws)
    best = [(0, 0)] * (n + 1)                  # (covered, -segments) for the prefix ws[:j]
    for j in range(1, n + 1):
        b = best[j - 1]
        for i, jj in cands:
            if jj == j:
                v = (best[i][0] + j - i, best[i][1] - 1)
                b = max(b, v)
        best[j] = b
    found = []

    def rec(k, start, chosen):
        if len(found) > 200000:
            raise RuntimeError('too many candidate sets')
        found.append(list(chosen))
        for c in range(k, len(cands)):
            i, j = cands[c]
            if i >= start:
                chosen.append((i, j))
                rec(c + 1, j, chosen)
                chosen.pop()
    rec(0, 0, [])
    key = lambda S: (sum(j - i for i, j in S), -len(S), [-i for i, _ in sorted(S)])
    top = max(found, key=key)
    assert (key(top)[0], key(top)[1]) == best[n]
    return sorted(top)


TSEG = {q: title_segments(surface[q], TITLES) for q in qids}


def mask_from_segments(q, segs):
    """Pairs whose two surface positions lie inside one segment."""
    return [1 if any(i <= ia < j and i <= ib < j for i, j in segs) else 0 for a, b, ia, ib, *_ in pairs[q]]


title_m = {q: mask_from_segments(q, TSEG[q]) for q in qids}
R_title = run_mask(title_m)

# ---- naive segmentation with Cranfield n-gram counts ------------------------------------------------------
_ng = {}


def ngram_count(seq):
    seq = tuple(seq)
    if seq not in _ng:
        docs_ = set(TD.positions[seq[0]])
        for t in seq[1:]:
            docs_ &= set(TD.positions[t])
        c = 0
        for d in docs_:
            sets = [set(TD.positions[t][d]) for t in seq]
            c += sum(1 for p in TD.positions[seq[0]][d] if all(p + k in sets[k] for k in range(1, len(seq))))
        _ng[seq] = c
    return _ng[seq]


def naive_dp(terms):
    n = len(terms)
    B = [0] * (n + 1)
    back = [None] * (n + 1)
    for j in range(1, n + 1):
        B[j], back[j] = B[j - 1], (j - 1, j)
        for L in range(2, 6):
            i = j - L
            if i < 0:
                break
            f = ngram_count(terms[i:j])
            if f > 0 and B[i] + L ** L * f > B[j]:
                B[j], back[j] = B[i] + L ** L * f, (i, j)
    segs, j = [], n
    while j > 0:
        i, _ = back[j]
        segs.append((i, j))
        j = i
    return B[n], sorted(segs)


def naive_enum(terms):
    n, best = len(terms), 0
    for cuts in itertools.product((0, 1), repeat=max(n - 1, 0)):
        segs, s = [], 0
        for k, c in enumerate(cuts, 1):
            if c:
                segs.append((s, k))
                s = k
        segs.append((s, n))
        score, ok = 0, True
        for i, j in segs:
            L = j - i
            if L >= 2:
                f = ngram_count(terms[i:j]) if L <= 5 else 0
                if f == 0:
                    ok = False
                    break
                score += L ** L * f
        if ok:
            best = max(best, score)
    return best


NSEG, n_enum = {}, 0
for q in qids:
    terms = [t for t, *_ in qterms[q]]
    val, segs = naive_dp(terms)
    if len(terms) <= 12:
        assert naive_enum(terms) == val, q
        n_enum += 1
    NSEG[q] = segs
naive_m = {q: [1 if any(i <= ka < j and i <= kb < j for i, j in
                        [(qterms[q][i][2], qterms[q][j - 1][2] + 1) for i, j in NSEG[q]]) else 0
               for a, b, ia, ib, ka, kb in pairs[q]] for q in qids}
R_naive = run_mask(naive_m)
print(f'   naive segmentation: DP equals enumeration on the {n_enum} queries of at most 12 analyzed terms')

# toronto blue jays (Hagen et al. 2011, section 4): the whole query against the better split
tbj = {'whole': 27 * 0.8e6, 'blue jays + 1': 4 * 1.4e6}
assert tbj['whole'] == 21.6e6 and abs(tbj['blue jays + 1'] - 5.6e6) < 1

# ---- random control -------------------------------------------------------------------------------------
RAND = []
for s in range(30):
    rng = random.Random(s)
    masks = {}
    for q in qids:
        k = sum(title_m[q])
        pick = set(rng.sample(range(len(pairs[q])), k))
        masks[q] = [1 if j in pick else 0 for j in range(len(pairs[q]))]
    RAND.append(run_mask(masks))
rand_maps = [MAP(R, test) for R in RAND]
rand_q = {q: fmean(R[q][0] for R in RAND) for q in qids}


def kept(masks, qs):
    return fmean(sum(masks[q]) for q in qs)


# ---- tests ----------------------------------------------------------------------------------------------
def AP(R, qs):
    return [R[q][0] for q in qs]


TESTS = {}
for name, R in (('PMI', R_pmi), ('titles', R_title), ('naive', R_naive)):
    for bname, B in (('all pairs', R_all), ('none', R_none)):
        TESTS[(name, bname)] = C.randtest(AP(B, test), AP(R, test))
keys = list(TESTS)
adj = dict(zip(keys, holm([TESTS[k] for k in keys])))
p_rand = C.randtest([rand_q[q] for q in test], AP(R_title, test))

E1 = {}
rows = [('none (query likelihood)', R_none, none_m), ('all pairs (SDM)', R_all, all_m),
        (f'PMI, theta = {theta}', R_pmi, pmi_m), ('Wikipedia titles', R_title, title_m),
        ('naive, Cranfield counts', R_naive, naive_m)]
print('\n   test half (113 queries): MAP, nDCG@10, kept pairs per query; Holm-adjusted p against all pairs / none')
for label, R, m in rows:
    key = {'PMI': 'PMI', 'Wik': 'titles', 'nai': 'naive'}.get(label[:3])
    pa = (adj[(key, 'all pairs')], adj[(key, 'none')]) if key else (None, None)
    raw = (TESTS[(key, 'all pairs')], TESTS[(key, 'none')]) if key else (None, None)
    E1[label] = {'map': MAP(R, test), 'ndcg10': MAP(R, test, 1), 'kept': kept(m, test), 'holm_vs_all': pa[0],
                 'holm_vs_none': pa[1], 'p_vs_all': raw[0], 'p_vs_none': raw[1],
                 'map_all225': MAP(R, qids), 'kept_all225': kept(m, qids)}
    print(f'   {label:26s} {MAP(R, test):.4f}  {MAP(R, test, 1):.4f}  {kept(m, test):5.2f}  '
          + (f'p {pa[0]:.4f} / {pa[1]:.4f} (raw {raw[0]:.4f} / {raw[1]:.4f})' if key else ''))
rq = quartiles(rand_maps)
below = sum(1 for v in rand_maps if v < MAP(R_title, test))
print(f'   random control (same number of pairs as titles, 30 seeds): MAP median {rq[1]:.4f} '
      f'(quartiles {rq[0]:.4f} to {rq[2]:.4f}); {below} of 30 seeds below titles; '
      f'titles against the per-query mean over seeds p {p_rand:.4f}')
n_with_seg = sum(1 for q in test if TSEG[q])
occ_pairs = [(q, j) for q in test for j in range(len(pairs[q])) if FEAT[q][5][j] > 0]
naive_join = sum(naive_m[q][j] for q, j in occ_pairs) / len(occ_pairs)
seg_len = [j - i for q in test for i, j in TSEG[q]]
print(f'   titles: {n_with_seg} of 113 test queries have a multiword title segment; '
      f'{len(seg_len)} segments, lengths {collections.Counter(seg_len)}')
print(f'   naive: joins {naive_join:.3f} of the {len(occ_pairs)} test pairs that occur in the collection')
E1['random'] = {'maps': rand_maps, 'q1': rq[0], 'median': rq[1], 'q3': rq[2], 'seeds_below_titles': below,
                'p_titles_vs_mean': p_rand}
E1['theta'] = theta
E1['dev_map_by_theta'] = dev_map
E1['titles_queries_with_segment'] = n_with_seg
E1['naive_join_share'] = naive_join
E1['occurring_pairs'] = len(occ_pairs)


def show_q(q):
    ws = surface[q]
    segs = ' | '.join(' '.join(ws[i:j]) for i, j in TSEG[q])
    print(f'   query {q}: {" ".join(ws)}')
    print(f'      title segments: {segs or "(none)"}')
    print(f'      pairs: ' + ', '.join(f'{a}-{b}' + ('*' if title_m[q][j] else '') + ('p' if pmi_m[q][j] else '')
                                       + ('n' if naive_m[q][j] else '') for j, (a, b, *_) in enumerate(pairs[q])))
    print(f'      PMI: ' + ', '.join('-' if v is None else f'{v:.2f}' for v in PMI[q]))
    print(f'      AP none {R_none[q][0]:.4f}, all {R_all[q][0]:.4f}, PMI {R_pmi[q][0]:.4f}, titles '
          f'{R_title[q][0]:.4f}, naive {R_naive[q][0]:.4f}')


print()
for q in ('185', '1'):
    show_q(q)
E1['examples'] = {q: {'surface': surface[q], 'title_segments': [' '.join(surface[q][i:j]) for i, j in TSEG[q]],
                      'pairs': [[a, b] for a, b, *_ in pairs[q]], 'title_mask': title_m[q], 'pmi_mask': pmi_m[q],
                      'naive_mask': naive_m[q], 'pmi': PMI[q],
                      'ap': {k: R[q][0] for k, R in (('none', R_none), ('all', R_all), ('pmi', R_pmi),
                                                       ('titles', R_title), ('naive', R_naive))}}
                  for q in ('185', '1')}

# ---- quoting segments as phrase filters on BM25 ----------------------------------------------------------
def has_phrase(d, seq):
    if any(d not in TD.positions.get(t, {}) for t in seq):
        return False
    sets = [set(TD.positions[t][d]) for t in seq]
    return any(all(p + k in sets[k] for k in range(1, len(seq))) for p in TD.positions[seq[0]][d])


BM = {q: C.bm25(C.queries[q])[:1000] for q in qids}


def segs_analyzed_from_titles(q):
    """Title segments as runs of indices into the analyzed query (stop words dropped), 2 or more terms."""
    out = []
    for i, j in TSEG[q]:
        ks = [k for k, (t, sp) in enumerate(analyzed[q]) if i <= sp < j]
        if len(ks) >= 2:
            out.append((ks[0], ks[-1] + 1))
    return out


def segs_from_pmi(q):
    """Maximal runs of joined pairs, as index ranges of the analyzed query."""
    out = []
    for j, (a, b, ia, ib, ka, kb) in enumerate(pairs[q]):
        if pmi_m[q][j]:
            if out and out[-1][1] - 1 == ka:
                out[-1] = (out[-1][0], kb + 1)
            else:
                out.append((ka, kb + 1))
    return out


def quoted_ap(q, segs):
    """AP of BM25 unquoted, all segments quoted, and the oracle over the 2^m quoted versions."""
    terms = C.queries[q]
    phr = [tuple(terms[i:j]) for i, j in segs]
    assert len(phr) <= 10
    ok = {d: [has_phrase(d, s) for s in phr] for d in BM[q]}
    vals = {}
    for sub in itertools.product((0, 1), repeat=len(phr)):
        r = [d for d in BM[q] if all(ok[d][k] for k in range(len(phr)) if sub[k])]
        vals[sub] = C.ap(r, C.qrels[q])
    allq = vals[tuple([1] * len(phr))]
    return vals[tuple([0] * len(phr))], allq, max(vals.values())


def random_segs(q, rng):
    n = len(C.queries[q])
    lens = [j - i for i, j in segs_analyzed_from_titles(q)]
    units = lens + [1] * (n - sum(lens))
    rng.shuffle(units)
    out, s = [], 0
    for L in units:
        if L >= 2:
            out.append((s, s + L))
        s += L
    return out


QT = {q: quoted_ap(q, segs_analyzed_from_titles(q)) for q in qids}
QP = {q: quoted_ap(q, segs_from_pmi(q)) for q in qids}
QR = []
for s in range(30):
    rng = random.Random(1000 + s)
    QR.append({q: quoted_ap(q, random_segs(q, rng)) for q in qids})
bm_map = fmean(QT[q][0] for q in test)
assert half_up(bm_map, 3) == '0.297' and half_up(fmean(C.ap(BM[q], C.qrels[q]) for q in qids), 3) == '0.307'
fail = tot = 0
for q in test:
    segs = segs_analyzed_from_titles(q)
    if not segs:
        continue
    phr = [tuple(C.queries[q][i:j]) for i, j in segs]
    for d, g in C.qrels[q].items():
        if g > 0:
            tot += 1
            fail += not all(has_phrase(d, p) for p in phr)
QUOTE = {
    'bm25': bm_map,
    'titles_all_quoted': fmean(QT[q][1] for q in test), 'titles_oracle': fmean(QT[q][2] for q in test),
    'pmi_all_quoted': fmean(QP[q][1] for q in test), 'pmi_oracle': fmean(QP[q][2] for q in test),
    'random_all_quoted': [fmean(R[q][1] for q in test) for R in QR],
    'random_oracle': [fmean(R[q][2] for q in test) for R in QR],
    'relevant_failing': fail, 'relevant_total': tot,
    'queries_with_title_phrase': sum(1 for q in test if segs_analyzed_from_titles(q)),
    'queries_with_pmi_phrase': sum(1 for q in test if segs_from_pmi(q)),
    'p_titles_all_quoted': C.randtest([QT[q][0] for q in test], [QT[q][1] for q in test]),
    'p_titles_oracle': C.randtest([QT[q][0] for q in test], [QT[q][2] for q in test]),
    'p_pmi_all_quoted': C.randtest([QP[q][0] for q in test], [QP[q][1] for q in test]),
}
# added after the first run (not in the registered design): title segments against random segments as filters,
# paired over test queries against the per-query mean of the 30 random seeds
QUOTE['p_titles_vs_random_all_quoted'] = C.randtest([fmean(R[q][1] for R in QR) for q in test], [QT[q][1] for q in test])
QUOTE['p_titles_vs_random_oracle'] = C.randtest([fmean(R[q][2] for R in QR) for q in test], [QT[q][2] for q in test])
QUOTE['seeds_below_titles_all_quoted'] = sum(1 for v in QUOTE['random_all_quoted'] if v < QUOTE['titles_all_quoted'])
QUOTE['seeds_below_titles_oracle'] = sum(1 for v in QUOTE['random_oracle'] if v < QUOTE['titles_oracle'])
print(f'   (added after the run) titles against random segments: all quoted p {QUOTE["p_titles_vs_random_all_quoted"]:.4f}, '
      f'{QUOTE["seeds_below_titles_all_quoted"]} of 30 seeds below; oracle p {QUOTE["p_titles_vs_random_oracle"]:.4f}, '
      f'{QUOTE["seeds_below_titles_oracle"]} of 30 seeds below')
ro, ra = quartiles(QUOTE['random_oracle']), quartiles(QUOTE['random_all_quoted'])
print(f'\n   quoting on BM25 (test half): unquoted {bm_map:.4f}; title segments all quoted '
      f'{QUOTE["titles_all_quoted"]:.4f} (p {QUOTE["p_titles_all_quoted"]:.4f}), oracle {QUOTE["titles_oracle"]:.4f} '
      f'(p {QUOTE["p_titles_oracle"]:.4f}); PMI segments all quoted {QUOTE["pmi_all_quoted"]:.4f} '
      f'(p {QUOTE["p_pmi_all_quoted"]:.4f}), oracle {QUOTE["pmi_oracle"]:.4f}')
print(f'   random segments of the title lengths (30 seeds): all quoted median {ra[1]:.4f} ({ra[0]:.4f} to {ra[2]:.4f}), '
      f'oracle median {ro[1]:.4f} ({ro[0]:.4f} to {ro[2]:.4f})')
print(f'   relevant abstracts failing the all-quoted title filter: {fail} of {tot} ({fail / tot:.3f}) over '
      f'{QUOTE["queries_with_title_phrase"]} queries with a quotable title segment')
E1['quoting'] = QUOTE
SECONDS['E1 Cranfield'] = time.perf_counter() - t1 - SECONDS['stream Wikipedia titles']

# ---- predictions P1 to P8 ---------------------------------------------------------------------------------
m_all, m_none, m_t = MAP(R_all, test), MAP(R_none, test), MAP(R_title, test)
PRED = {}
PRED['P1'] = half_up(MAP(R_all, qids), 4) == '0.2907'
PRED['P2'] = kept(title_m, test) <= 3
PRED['P3'] = (adj[('titles', 'all pairs')] > 0.05 and abs(m_t - m_all) < 0.005 and m_t >= (m_all + m_none) / 2)
PRED['P4'] = adj[('PMI', 'all pairs')] > 0.05 and abs(MAP(R_pmi, test) - m_all) < 0.005
PRED['P5'] = (m_t - rq[1] >= 0.002 and below >= 20)
PRED['P6'] = naive_join >= 0.80 and abs(MAP(R_naive, test) - m_all) < 0.003
PRED['P7'] = (bm_map - QUOTE['titles_all_quoted'] >= 0.05 and fail / tot >= 0.30)
PRED['P8'] = (QUOTE['titles_oracle'] > bm_map and ro[1] > bm_map
              and (ro[1] - bm_map) >= 0.5 * (QUOTE['titles_oracle'] - bm_map))

# ============================================================================================================
# E2. ORCAS-I gold
# ============================================================================================================
t2 = time.perf_counter()
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score, precision_recall_fscore_support  # noqa
from sklearn.model_selection import train_test_split  # noqa: E402
from scipy.sparse import hstack  # noqa: E402
import sklearn  # noqa: E402

lines = gold_path.read_text(encoding='utf-8').splitlines()
assert lines[0].split('\t') == ['qid', 'query', 'did', 'url', 'label_manual', 'data_split']
G = [l.split('\t') for l in lines[1:]]
assert len(G) == 1000
fine = collections.Counter(r[4] for r in G)
assert fine == {'Abstain': 364, 'Factual': 363, 'Navigational': 171, 'Instrumental': 59, 'Transactional': 43}
COLLAPSE = {'Abstain': 'inf', 'Factual': 'inf', 'Instrumental': 'inf', 'Navigational': 'nav', 'Transactional': 'trans'}
Q = [r[1] for r in G]
URL = [r[3] for r in G]
Y = np.array([COLLAPSE[r[4]] for r in G])
LABELS = ['inf', 'nav', 'trans']

SUFFIX = re.compile(r'[a-z0-9-]+\.(com|org|net|edu|gov|mil|int|info|biz|io|co|us|uk|ca|tv|me)\b')
TRANS = {'movie', 'movies', 'song', 'songs', 'lyrics', 'recipe', 'recipes', 'image', 'images', 'humor', 'porn',
         'download', 'downloads', 'software', 'audio', 'video', 'videos', 'pictures', 'games', 'buy', 'chat',
         'jpeg', 'zip', 'mp3'}


def nav_marker(q):
    ws = q.lower().split()
    return bool(SUFFIX.search(q.lower())) or 'www' in ws or 'http' in ws       # as registered


def trans_or_inf(q):
    return 'trans' if any(w in TRANS for w in q.lower().split()) else 'inf'


def jansen(q, length_rule=True):
    if nav_marker(q) or (length_rule and len(q.split()) < 3):
        return 'nav'
    return trans_or_inf(q)


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def lev_ratio(a, b):
    return (len(a) + len(b) - lev(a, b)) / (len(a) + len(b)) if (a or b) else 1.0


def domain_label(url):
    host = (urllib.parse.urlsplit(url).hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    parts = host.split('.')
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in {'co', 'com', 'org', 'net', 'ac', 'gov', 'edu'}:
        return parts[-3]
    return parts[-2] if len(parts) >= 2 else parts[0]


RATIO = np.array([lev_ratio(q.lower().replace(' ', ''), domain_label(u)) for q, u in zip(Q, URL)])
NAVM = np.array([nav_marker(q) for q in Q])
TOI = np.array([trans_or_inf(q) for q in Q])


def click_rule(tau, idx=None):
    idx = np.arange(len(Q)) if idx is None else idx
    return np.where((RATIO[idx] >= tau) | NAVM[idx], 'nav', TOI[idx])


def scores(y, p):
    pr, rc, f, _ = precision_recall_fscore_support(y, p, labels=LABELS, zero_division=0)
    return {'accuracy': accuracy_score(y, p), 'macro_f1': f1_score(y, p, labels=LABELS, average='macro',
                                                                   zero_division=0),
            'kappa': cohen_kappa_score(y, p, labels=LABELS),
            'precision': dict(zip(LABELS, pr)), 'recall': dict(zip(LABELS, rc)), 'f1': dict(zip(LABELS, f))}


def breakeven(y, p):
    y, p = np.asarray(y), np.asarray(p)
    pi_i, pi_n = np.mean(y == 'inf'), np.mean(y == 'nav')
    r = np.mean(p[y == 'inf'] == 'inf')
    f = np.mean(p[y == 'nav'] == 'inf')
    den = pi_n * (1 - f)
    return float(pi_i * (1 - r) / den) if den > 0 else float('inf')


def confusion(y, p):
    return {g: {k: int(np.sum((np.asarray(y) == g) & (np.asarray(p) == k))) for k in LABELS} for g in LABELS}


DET = {'majority': np.array(['inf'] * 1000), 'jansen': np.array([jansen(q) for q in Q]),
       'jansen_no_length': np.array([jansen(q, False) for q in Q]), 'click_0.55': click_rule(0.55)}
E2 = {'n': 1000, 'counts': {k: int(np.sum(Y == k)) for k in LABELS}, 'fine_counts': dict(fine),
      'sklearn': sklearn.__version__, 'deterministic': {}}
assert E2['counts'] == {'inf': 786, 'nav': 171, 'trans': 43}
bs = np.random.default_rng(1)
BOOT = [bs.integers(0, 1000, 1000) for _ in range(2000)]
print(f'\nE2. ORCAS-I gold: {E2["counts"]}; scikit-learn {sklearn.__version__}')
for name, p in DET.items():
    s = scores(Y, p)
    mf = [f1_score(Y[i], p[i], labels=LABELS, average='macro', zero_division=0) for i in BOOT]
    s['macro_f1_ci'] = (float(np.percentile(mf, 2.5)), float(np.percentile(mf, 97.5)))
    s['breakeven'] = breakeven(Y, p) if name != 'majority' else None
    s['confusion'] = confusion(Y, p)
    s['share_nav_predicted'] = float(np.mean(p == 'nav'))
    E2['deterministic'][name] = s
    print(f'   {name:17s} acc {s["accuracy"]:.3f} macro-F1 {s["macro_f1"]:.3f} '
          f'[{s["macro_f1_ci"][0]:.3f}, {s["macro_f1_ci"][1]:.3f}] kappa {s["kappa"]:.3f}  '
          f'nav P {s["precision"]["nav"]:.3f} R {s["recall"]["nav"]:.3f}  trans P {s["precision"]["trans"]:.3f} '
          f'R {s["recall"]["trans"]:.3f}  inf R {s["recall"]["inf"]:.3f}  break-even {s["breakeven"]}')
    print(f'      confusion (gold -> predicted): {s["confusion"]}')


def mcnemar(a, b):
    ca, cb = DET[a] == Y, DET[b] == Y
    n01, n10 = int(np.sum(ca & ~cb)), int(np.sum(~ca & cb))
    return n01, n10, stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0


MC = {('click_0.55', 'jansen'): mcnemar('click_0.55', 'jansen'),
      ('click_0.55', 'jansen_no_length'): mcnemar('click_0.55', 'jansen_no_length'),
      ('jansen', 'jansen_no_length'): mcnemar('jansen', 'jansen_no_length')}
mk = list(MC)
madj = dict(zip(mk, holm([MC[k][2] for k in mk])))
for k in mk:
    print(f'   McNemar {k[0]} against {k[1]}: only first right {MC[k][0]}, only second right {MC[k][1]}, '
          f'p {MC[k][2]:.3g}, Holm {madj[k]:.3g}')
E2['mcnemar'] = {f'{a} vs {b}': {'first_only': MC[(a, b)][0], 'second_only': MC[(a, b)][1], 'p': MC[(a, b)][2],
                                 'holm': madj[(a, b)]} for a, b in mk}

# examples of the click rule
ex_nav = [(Q[i], domain_label(URL[i]), RATIO[i], Y[i]) for i in range(1000) if RATIO[i] >= 0.55][:12]
for e in ex_nav:
    print('      ratio >= 0.55:', e)

# seeded methods over 30 stratified splits
TAU_GRID = [round(0.30 + 0.05 * k, 2) for k in range(13)]
SPL = {'lr_query': [], 'lr_query_url': [], 'click_tuned': [], 'click_0.55': [], 'tau': [],
       'be_lr_query': [], 'be_lr_query_url': [], 'be_click_0.55': [], 'lr_query_scores': [],
       'lr_query_url_scores': []}
url_text = [re.sub(r'^[a-z]+://', '', u.lower()) for u in URL]
for s in range(30):
    tr, te = train_test_split(np.arange(1000), test_size=0.5, stratify=Y, random_state=s)
    wv = TfidfVectorizer(analyzer='word', ngram_range=(1, 2))
    cv = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4))
    uv = TfidfVectorizer(token_pattern=r'[a-z0-9]+')
    Qa = np.array(Q, dtype=object)
    Xtr = hstack([wv.fit_transform(Qa[tr]), cv.fit_transform(Qa[tr])]).tocsr()
    Xte = hstack([wv.transform(Qa[te]), cv.transform(Qa[te])]).tocsr()
    Ua = np.array(url_text, dtype=object)
    Xtr2 = hstack([Xtr, uv.fit_transform(Ua[tr])]).tocsr()
    Xte2 = hstack([Xte, uv.transform(Ua[te])]).tocsr()
    preds = {}
    for name, (A, B) in (('lr_query', (Xtr, Xte)), ('lr_query_url', (Xtr2, Xte2))):
        clf = LogisticRegression(class_weight='balanced', C=1.0, solver='lbfgs', max_iter=2000)
        clf.fit(A, Y[tr])
        preds[name] = clf.predict(B)
    f_tr = {t: f1_score(Y[tr], click_rule(t, tr), labels=LABELS, average='macro', zero_division=0) for t in TAU_GRID}
    tau = max(TAU_GRID, key=lambda t: (f_tr[t], -abs(t - 0.55)))
    preds['click_tuned'] = click_rule(tau, te)
    preds['click_0.55'] = click_rule(0.55, te)
    SPL['tau'].append(tau)
    for k in ('lr_query', 'lr_query_url', 'click_tuned', 'click_0.55'):
        SPL[k].append(f1_score(Y[te], preds[k], labels=LABELS, average='macro', zero_division=0))
    for k in ('lr_query', 'lr_query_url', 'click_0.55'):
        SPL['be_' + k].append(breakeven(Y[te], preds[k]))
    for k in ('lr_query', 'lr_query_url'):
        SPL[k + '_scores'].append(scores(Y[te], preds[k]))
E2['splits'] = SPL
print('\n   30 stratified 50/50 splits, test halves: macro-F1 median (quartiles)')
SEEDED = {}
for k in ('lr_query', 'lr_query_url', 'click_tuned', 'click_0.55'):
    q1, md, q3 = quartiles(SPL[k])
    d = np.array(SPL[k]) - np.array(SPL['click_0.55'])
    w = stats.wilcoxon(d).pvalue if np.any(d != 0) else 1.0
    SEEDED[k] = {'q1': q1, 'median': md, 'q3': q3, 'above_click': int(np.sum(d > 0)), 'below_click': int(np.sum(d < 0)),
                 'wilcoxon_vs_click': w}
    print(f'   {k:13s} {md:.3f} ({q1:.3f} to {q3:.3f}); against click 0.55 on the same half: above in '
          f'{int(np.sum(d > 0))}, below in {int(np.sum(d < 0))}, Wilcoxon p {w:.3g}')
url_over_q = int(np.sum(np.array(SPL['lr_query_url']) > np.array(SPL['lr_query'])))
SEEDED['url_over_query_splits'] = url_over_q
SEEDED['wilcoxon_url_vs_query'] = stats.wilcoxon(np.array(SPL['lr_query_url']) - np.array(SPL['lr_query'])).pvalue
for k in ('lr_query', 'lr_query_url'):
    for part in ('precision', 'recall'):
        for c in LABELS:
            SEEDED[f'{k}_{part}_{c}'] = quartiles([s_[part][c] for s_ in SPL[k + '_scores']])
    SEEDED[f'{k}_kappa'] = quartiles([s_['kappa'] for s_ in SPL[k + '_scores']])
    SEEDED[f'{k}_accuracy'] = quartiles([s_['accuracy'] for s_ in SPL[k + '_scores']])
for k in ('lr_query', 'lr_query_url', 'click_0.55'):
    SEEDED['be_' + k] = quartiles(SPL['be_' + k])
SEEDED['tau_counts'] = dict(collections.Counter(SPL['tau']))
print(f'   query+URL above query-only in {url_over_q} of 30 splits (Wilcoxon p {SEEDED["wilcoxon_url_vs_query"]:.3g}); '
      f'tuned tau: {SEEDED["tau_counts"]}')
print('   break-even L/G (median over test halves): ' + ', '.join(f'{k} {SEEDED["be_" + k][1]:.3f}'
                                                              for k in ('lr_query', 'lr_query_url', 'click_0.55')))
for k in ('lr_query', 'lr_query_url'):
    print(f'   {k}: nav recall median {SEEDED[k + "_recall_nav"][1]:.3f}, nav precision median '
          f'{SEEDED[k + "_precision_nav"][1]:.3f}, trans recall {SEEDED[k + "_recall_trans"][1]:.3f}, kappa '
          f'{SEEDED[k + "_kappa"][1]:.3f}, accuracy {SEEDED[k + "_accuracy"][1]:.3f}')
E2['seeded'] = SEEDED
SECONDS['E2 ORCAS-I'] = time.perf_counter() - t2

dj, dc = E2['deterministic']['jansen'], E2['deterministic']['click_0.55']
PRED['P9'] = 0.65 <= dj['accuracy'] <= 0.80 and dj['macro_f1'] <= 0.60 and dj['precision']['nav'] <= 0.35
PRED['P10'] = (dc['recall']['nav'] >= 0.60 and dc['macro_f1'] - dj['macro_f1'] >= 0.10
               and madj[('click_0.55', 'jansen')] < 0.05)
PRED['P11'] = (0.55 <= SEEDED['lr_query']['median'] <= 0.70 and SEEDED['lr_query_url']['median'] >= 0.70
               and url_over_q >= 25)
PRED['P13'] = (E2['deterministic']['jansen']['breakeven'] > 1 and E2['deterministic']['jansen_no_length']['breakeven'] > 1
               and SEEDED['be_lr_query'][1] > 1 and dc['breakeven'] < 1)

# ============================================================================================================
# E3. This site's search
# ============================================================================================================
t3 = time.perf_counter()
os.chdir(ROOT)
import app.search as S  # noqa: E402
from app.routes import wiki  # noqa: E402
os.chdir(cwd)
INDEX = S.SearchIndex(wiki.all())
SECONDS['E3 site index build'] = time.perf_counter() - t3
t3b = time.perf_counter()
slugs = {d['slug'] for d in INDEX.docs}
assert all(t in slugs for _, t in SITE_ROWS)
SITE_TITLES = set()
for d in INDEX.docs:
    tt = tuple(toks(d['title']))
    if 2 <= len(tt) <= 6:
        SITE_TITLES.add(tt)


def rr(query, target):
    hits = INDEX.search(query, limit=1000, correct=False, snippets=False)['hits']
    for k, h in enumerate(hits, 1):
        if h['slug'] == target:
            return 1.0 / k, k
    return 0.0, None


def quoted_versions(query, segs):
    """The query string with each chosen segment's words wrapped in quotes (original characters kept)."""
    spans = [m.span() for m in TOK.finditer(query.lower())]
    out = {}
    for sub in itertools.product((0, 1), repeat=len(segs)):
        s, last = '', 0
        for k, (i, j) in enumerate(segs):
            if not sub[k]:
                continue
            a, b = spans[i][0], spans[j - 1][1]
            s += query[last:a] + '"' + query[a:b] + '"'
            last = b
        out[sub] = s + query[last:]
    return out


E3 = {'queries': len(SITE_ROWS)}
for src, titles in (('wikipedia', TITLES), ('site', SITE_TITLES)):
    base, allq, orac, rows3 = [], [], [], []
    for query, target in SITE_ROWS:
        ws = toks(query)
        segs = title_segments(ws, titles)
        vers = quoted_versions(query, segs)
        res = {sub: rr(v, target) for sub, v in vers.items()}
        b = res[tuple([0] * len(segs))]
        a = res[tuple([1] * len(segs))]
        o = max(r[0] for r in res.values())
        base.append(b[0])
        allq.append(a[0])
        orac.append(o)
        rows3.append({'query': query, 'target': target, 'segments': [' '.join(ws[i:j]) for i, j in segs],
                      'quoted': vers[tuple([1] * len(segs))], 'rank_unquoted': b[1], 'rank_all_quoted': a[1],
                      'rr_oracle': o})
    changed = [r for r in rows3 if r['rank_unquoted'] != r['rank_all_quoted']]
    lost = [r for r in rows3 if r['rank_unquoted'] is not None and r['rank_all_quoted'] is None]
    E3[src] = {'mrr_unquoted': fmean(base), 'mrr_all_quoted': fmean(allq), 'mrr_oracle': fmean(orac),
               'with_segment': sum(1 for r in rows3 if r['segments']), 'changed': len(changed),
               'filtered_out': len(lost), 'p_all_quoted': C.randtest(base, allq),
               'p_oracle': C.randtest(base, orac), 'rows': rows3}
    print(f'\nE3. site search, {src} titles: {E3[src]["with_segment"]} of {len(SITE_ROWS)} queries with a multiword '
          f'segment; MRR unquoted {fmean(base):.4f}, all quoted {fmean(allq):.4f} (p {E3[src]["p_all_quoted"]:.4f}), '
          f'oracle {fmean(orac):.4f}; rank changed for {len(changed)}, target filtered out for {len(lost)}')
    for r in rows3:
        if r['segments']:
            print(f'      {r["quoted"]!r:45s} -> {r["target"]:38s} rank {r["rank_unquoted"]} -> {r["rank_all_quoted"]}')
SECONDS['E3 queries'] = time.perf_counter() - t3b
PRED['P14'] = all(E3[s]['changed'] <= 10 and abs(E3[s]['mrr_all_quoted'] - E3[s]['mrr_unquoted']) <= 0.03
                  and E3[s]['p_all_quoted'] > 0.05 for s in ('wikipedia', 'site'))
PRED['P15'] = any(E3[s]['filtered_out'] >= 1 for s in ('wikipedia', 'site'))   # cause read from the printed rows

print('\npredictions: ' + ', '.join(f'{k} {"held" if v else "failed"}' for k, v in PRED.items()))
SECONDS['total'] = time.perf_counter() - T0
print('seconds: ' + ', '.join(f'{k} {v:.0f}' for k, v in SECONDS.items()))
print(f'Python {sys.version.split()[0]}, NumPy {np.__version__}')

# ============================================================================================================
# page values
# ============================================================================================================
print('\npage values')
L_ = dict((label, R) for label, R, _ in rows)
T_ = {'none': R_none, 'all': R_all, 'pmi': R_pmi, 'titles': R_title, 'naive': R_naive}
M_ = {'none': none_m, 'all': all_m, 'pmi': pmi_m, 'titles': title_m, 'naive': naive_m}
# Cranfield table and text
chk(fmean(words_all), '17.4', 'mean surface words')
assert theta == 5
for k, (mp, nd) in {'none': ('0.2843', '0.3376'), 'all': ('0.2937', '0.3499'), 'pmi': ('0.2843', '0.3365'),
                    'titles': ('0.2836', '0.3378'), 'naive': ('0.2923', '0.3495')}.items():
    chk(MAP(T_[k], test), mp, f'MAP {k}')
    chk(MAP(T_[k], test, 1), nd, f'nDCG@10 {k}')
for k, v in {'all': '11.05', 'pmi': '0.72', 'titles': '1.42', 'naive': '4.60'}.items():
    chk(kept(M_[k], test), v, f'pairs {k}')
chk(adj[('PMI', 'all pairs')], '0.4985', 'Holm PMI')
chk(adj[('titles', 'all pairs')], '0.0585', 'Holm titles')
chk(adj[('naive', 'all pairs')], '1.0000', 'Holm naive')
assert min(adj[(k, 'none')] for k in ('PMI', 'titles', 'naive')) > 0.05     # none differs from query likelihood
chk(100 * kept(naive_m, test) / kept(all_m, test), '42', 'naive share of pairs')
chk(100 * (MAP(R_naive, test) - m_none) / (m_all - m_none), '85', 'naive share of gain')
assert n_with_seg == 80 and len(seg_len) == 149 and seg_len.count(2) == 131
chk(rq[1], '0.2848', 'random median')
chk(rq[0], '0.2836', 'random q1')
chk(rq[2], '0.2865', 'random q3')
assert below == 8
chk(p_rand, '0.6417', 'titles vs random mean')
chk(min(dev_map.values()), '0.2856', 'dev MAP min')
chk(max(dev_map.values()), '0.2898', 'dev MAP max')
chk(dev_map[0], '0.2866', 'dev MAP theta 0')
assert max(dev_map, key=dev_map.get) == 5 and min(dev_map, key=dev_map.get) == 3
# query 1 and query 185, as described
assert E1['examples']['1']['title_segments'] == ['high speed'] and sum(pmi_m['1']) == 0
assert [f'{a} {b}' for j, (a, b, *_) in enumerate(pairs['1']) if naive_m['1'][j]] == [
    'similar law', 'aeroelast model', 'high speed']
assert len(pairs['1']) == 12 and ('what', 'similar') == pairs['1'][0][:2] and ('must', 'obei') == pairs['1'][3][:2]
assert E1['examples']['185']['title_segments'] == ['experimental studies'] and sum(pmi_m['185']) == 0
assert ('high', 'speed', 'aircraft') not in TITLES and ('panel', 'flutter') not in TITLES
assert ('experimental', 'studies') in TITLES
# quoting
chk(bm_map, '0.2974', 'BM25 test MAP')
chk(QUOTE['titles_all_quoted'], '0.1803', 'titles all quoted')
chk(QUOTE['pmi_all_quoted'], '0.2139', 'PMI all quoted')
chk(QUOTE['titles_oracle'], '0.3164', 'titles oracle')
chk(ro[1], '0.3054', 'random oracle median')
chk(ro[0], '0.3033', 'random oracle q1')
chk(ro[2], '0.3071', 'random oracle q3')
chk(ra[1], '0.1168', 'random all quoted median')
assert fail == 438 and tot == 551 and QUOTE['queries_with_title_phrase'] == 80
for k in ('p_titles_all_quoted', 'p_titles_oracle', 'p_pmi_all_quoted'):
    chk(QUOTE[k], '0.00005', k)
chk(bm_map - QUOTE['titles_all_quoted'], '0.117', 'MAP lost by quoting')
assert QUOTE['titles_all_quoted'] / bm_map < 2 / 3                       # "more than a third"
assert QUOTE['titles_oracle'] > ro[1] and QUOTE['titles_all_quoted'] > ra[1]   # titles beat random spans as filters
chk(QUOTE['p_titles_vs_random_all_quoted'], '0.00005', 'titles vs random, all quoted (added after the run)')
chk(QUOTE['p_titles_vs_random_oracle'], '0.0040', 'titles vs random, oracle (added after the run)')
assert QUOTE['seeds_below_titles_all_quoted'] == 30 and QUOTE['seeds_below_titles_oracle'] == 30
# predictions
chk(MAP(R_all, qids), '0.2907', 'SDM all 225')
chk(m_all - m_t, '0.0101', 'titles below SDM')
chk(100 * naive_join, '67.1', 'naive joins')
assert len(occ_pairs) == 775
chk(m_all - MAP(R_naive, test), '0.0014', 'naive below SDM')
chk(ro[1] - bm_map, '0.0080', 'random oracle gain')
chk(QUOTE['titles_oracle'] - bm_map, '0.0190', 'titles oracle gain')
assert m_t < m_none                                                    # "keeping none of the gain"
# ORCAS-I
D_ = E2['deterministic']
for name, vals in {'majority': ('0.786', '0.293', '0.000', None, '0.000'),
                   'jansen': ('0.624', '0.457', '0.167', '0.265', '0.556'),
                   'jansen_no_length': ('0.818', '0.516', '0.291', '1.000', '0.222'),
                   'click_0.55': ('0.761', '0.552', '0.378', '0.439', '0.649')}.items():
    d = D_[name]
    chk(d['accuracy'], vals[0], f'{name} accuracy')
    chk(d['macro_f1'], vals[1], f'{name} macro-F1')
    chk(d['kappa'], vals[2], f'{name} kappa')
    if vals[3]:
        chk(d['precision']['nav'], vals[3], f'{name} nav precision')
    chk(d['recall']['nav'], vals[4], f'{name} nav recall')
for name, (lo, hi) in {'jansen': ('0.403', '0.506'), 'jansen_no_length': ('0.456', '0.567'),
                       'click_0.55': ('0.495', '0.604')}.items():
    chk(D_[name]['macro_f1_ci'][0], lo, f'{name} CI low')
    chk(D_[name]['macro_f1_ci'][1], hi, f'{name} CI high')
for name, v in {'jansen': '2.80', 'jansen_no_length': '0.42', 'click_0.55': '1.31'}.items():
    chk(D_[name]['breakeven'], v, f'{name} break-even')
cf_ = {n: D_[n]['confusion'] for n in D_}
assert cf_['jansen']['inf']['nav'] == 252
skip = {n: (786 - cf_[n]['inf']['inf'], 171 - cf_[n]['nav']['inf']) for n in ('jansen', 'jansen_no_length', 'click_0.55')}
assert skip == {'jansen': (266, 95), 'jansen_no_length': (16, 38), 'click_0.55': (145, 111)}
assert all(abs(D_[n]['breakeven'] - a / b) < 1e-12 for n, (a, b) in skip.items())      # the count form
chk(100 * D_['jansen_no_length']['recall']['nav'], '22.2', 'no-length nav recall %')
assert MC[('click_0.55', 'jansen')][:2] == (219, 82) and MC[('click_0.55', 'jansen_no_length')][:2] == (73, 130)
chk(madj[('click_0.55', 'jansen')] / 1e-15, '2.9', 'McNemar click vs Jansen (x 1e-15)')
chk(madj[('click_0.55', 'jansen_no_length')] / 1e-5, '7.7', 'McNemar click vs no-length (x 1e-5)')
assert madj[('jansen', 'jansen_no_length')] < 0.05
assert SEEDED['tau_counts'][0.65] == 27
chk(SEEDED['click_tuned']['median'], '0.597', 'tuned click median')
chk(SEEDED['click_0.55']['median'], '0.543', 'click 0.55 median on halves')
chk(SEEDED['lr_query']['median'], '0.662', 'LR query median')
chk(SEEDED['lr_query']['q1'], '0.640', 'LR query q1')
chk(SEEDED['lr_query']['q3'], '0.693', 'LR query q3')
chk(SEEDED['lr_query_recall_nav'][1], '0.363', 'LR query nav recall')
chk(SEEDED['lr_query_precision_nav'][1], '0.726', 'LR query nav precision')
chk(SEEDED['lr_query_url']['median'], '0.677', 'LR URL median')
chk(SEEDED['lr_query_url']['q1'], '0.659', 'LR URL q1')
chk(SEEDED['lr_query_url']['q3'], '0.698', 'LR URL q3')
chk(SEEDED['lr_query_url_recall_nav'][1], '0.597', 'LR URL nav recall')
assert url_over_q == 20
chk(SEEDED['wilcoxon_url_vs_query'], '0.0427', 'Wilcoxon URL vs query')
assert SEEDED['lr_query']['above_click'] == 30 and SEEDED['lr_query_url']['above_click'] == 30
chk(SEEDED['be_lr_query'][1], '0.43', 'LR query break-even')
chk(SEEDED['be_lr_query_url'][1], '0.82', 'LR URL break-even')
chk(dc['macro_f1'] - dj['macro_f1'], '0.095', 'click minus Jansen macro-F1')
# the example paragraph
ri = {Q[i]: (RATIO[i], Y[i]) for i in range(1000)}
chk(ri['cariboo coffee'][0], '0.962', 'cariboo ratio')
chk(ri['best crossbow for deer hunting'][0], '0.625', 'crossbow ratio')
assert ri['cariboo coffee'][1] == 'nav' and ri['best crossbow for deer hunting'][1] == 'inf'
assert DET['click_0.55'][Q.index('cariboo coffee')] == 'nav' == DET['click_0.55'][Q.index('best crossbow for deer hunting')]
# this site's search
W_, S_ = E3['wikipedia'], E3['site']
assert W_['with_segment'] == 29 and W_['changed'] == 2 and W_['filtered_out'] == 2 and S_['with_segment'] == 12
assert S_['changed'] == 0 and len(SITE_ROWS) == 58
chk(W_['mrr_unquoted'], '0.9626', 'MRR unquoted')
chk(W_['mrr_all_quoted'], '0.9397', 'MRR all quoted')
chk(W_['p_all_quoted'], '0.4944', 'MRR test')
assert W_['mrr_oracle'] == W_['mrr_unquoted'] and S_['mrr_all_quoted'] == S_['mrr_unquoted']
assert sorted(r['target'] for r in W_['rows'] if r['rank_unquoted'] != r['rank_all_quoted']) == [
    'monitoring-websites', 'relevance-feedback']
# worked problem 3 (Cranfield counts) and the arithmetic of worked problems 1, 2 and 4
o, cfo, u, cfu = TD.pair_stats('panel', 'flutter', TD.WINDOW)
assert (T, cf['panel'], cf['flutter'], cfo) == (156309, 231, 282, 32)
assert cfo * T == 5001888 and cf['panel'] * cf['flutter'] == 65142
chk(cfo * T / (cf['panel'] * cf['flutter']), '76.78', 'panel flutter ratio')
chk(math.log(cfo * T / (cf['panel'] * cf['flutter'])), '4.34', 'PMI panel flutter')
chk(math.log2(cfo * T / (cf['panel'] * cf['flutter'])), '6.26', 'PMI bits')
assert abs(PMI['185'][2] - math.log(cfo * T / (cf['panel'] * cf['flutter']))) < 1e-12
chk(Fr(70, 150), '0.467', 'WP1 break-even')
assert Fr(150 * 3 - 70 * 2, 100000) == Fr(31, 10000) and Fr(630 * 2 - 50 * 3, 100000) == Fr(111, 10000)
assert Fr(700 * 2 - 200 * 3, 100000) == Fr(111 - 31, 10000)
assert 27 * 50 == 1350 and 4 * 300 == 1200 and 4 * 40 == 160 and 27 * 44 < 1200 < 27 * 45
chk(Fr(1200, 27), '44.4', 'WP2 threshold')
chk(100 * Fr(4, 27), '15', 'WP2 four in 27')

# ---- fix round (appended; every line above is unchanged) -------------------------------------------------------
# The registration did not define "word" for the www/http test. The registered tokenizer elsewhere is [a-z0-9]+,
# so that reading is the primary, registered one; the whitespace reading used above was chosen after the first run.
print('\nfix round: Jansen\'s rules under the registered tokenizer ([a-z0-9]+ words; primary) and under whitespace '
      'words (chosen after the run, the rows above)')


def nav_marker_tok(q):
    ws = TOK.findall(q.lower())
    return bool(SUFFIX.search(q.lower())) or 'www' in ws or 'http' in ws


NAVM_T = np.array([nav_marker_tok(q) for q in Q])
differ = [Q[i] for i in range(1000) if NAVM_T[i] != NAVM[i]]
print(f'   queries whose marker differs between the readings: {differ}')
assert sorted(differ) == sorted(['www.bdo online banking', 'www,craiglist', 'www,wellsfargocom'])
DET_T = {'jansen_tok': np.array([('nav' if (NAVM_T[i] or len(Q[i].split()) < 3) else TOI[i]) for i in range(1000)]),
         'jansen_no_length_tok': np.array([('nav' if NAVM_T[i] else TOI[i]) for i in range(1000)]),
         'click_0.55_tok': np.where((RATIO >= 0.55) | NAVM_T, 'nav', TOI)}
assert all(DET_T['jansen_tok'][i] == jansen(Q[i]) for i in range(1000) if Q[i] not in differ)
REG = {}
for name, p_ in DET_T.items():
    s_ = scores(Y, p_)
    mf = [f1_score(Y[i], p_[i], labels=LABELS, average='macro', zero_division=0) for i in BOOT]
    s_['macro_f1_ci'] = (float(np.percentile(mf, 2.5)), float(np.percentile(mf, 97.5)))
    s_['breakeven'] = breakeven(Y, p_)
    s_['confusion'] = confusion(Y, p_)
    REG[name] = s_
    print(f'   {name:21s} acc {s_["accuracy"]:.3f} macro-F1 {s_["macro_f1"]:.3f} '
          f'[{s_["macro_f1_ci"][0]:.3f}, {s_["macro_f1_ci"][1]:.3f}] kappa {s_["kappa"]:.3f}  '
          f'nav P {s_["precision"]["nav"]:.3f} R {s_["recall"]["nav"]:.3f}  break-even {s_["breakeven"]:.3f}')
click_same = bool(np.all(DET_T['click_0.55_tok'] == DET['click_0.55']))
print(f'   click rule identical under both readings: {click_same}')


def mcnemar_t(pa, pb):
    ca, cb = pa == Y, pb == Y
    n01, n10 = int(np.sum(ca & ~cb)), int(np.sum(~ca & cb))
    return n01, n10, stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0


CT = DET_T['click_0.55_tok']
MCT = {('click', 'jansen_tok'): mcnemar_t(CT, DET_T['jansen_tok']),
       ('click', 'jansen_no_length_tok'): mcnemar_t(CT, DET_T['jansen_no_length_tok']),
       ('jansen_tok', 'jansen_no_length_tok'): mcnemar_t(DET_T['jansen_tok'], DET_T['jansen_no_length_tok'])}
mkt = list(MCT)
madj_t = dict(zip(mkt, holm([MCT[k][2] for k in mkt])))
for k in mkt:
    print(f'   McNemar {k[0]} against {k[1]}: {MCT[k][0]} / {MCT[k][1]}, p {MCT[k][2]:.3g}, Holm {madj_t[k]:.3g}')
rj, rn, rc = REG['jansen_tok'], REG['jansen_no_length_tok'], REG['click_0.55_tok']


def click_rule_t(tau, idx):
    return np.where((RATIO[idx] >= tau) | NAVM_T[idx], 'nav', TOI[idx])


SPT = {'click_0.55': [], 'click_tuned': [], 'tau': [], 'be_click_0.55': []}
for s in range(30):
    tr, te = train_test_split(np.arange(1000), test_size=0.5, stratify=Y, random_state=s)
    f_tr = {t: f1_score(Y[tr], click_rule_t(t, tr), labels=LABELS, average='macro', zero_division=0) for t in TAU_GRID}
    tau = max(TAU_GRID, key=lambda t: (f_tr[t], -abs(t - 0.55)))
    SPT['tau'].append(tau)
    SPT['click_tuned'].append(f1_score(Y[te], click_rule_t(tau, te), labels=LABELS, average='macro', zero_division=0))
    SPT['click_0.55'].append(f1_score(Y[te], click_rule_t(0.55, te), labels=LABELS, average='macro', zero_division=0))
    SPT['be_click_0.55'].append(breakeven(Y[te], click_rule_t(0.55, te)))
SEEDT = {k: quartiles(SPT[k]) for k in ('click_0.55', 'click_tuned', 'be_click_0.55')}
SEEDT['tau_counts'] = dict(collections.Counter(SPT['tau']))
SEEDT['lr_query_above_click'] = int(np.sum(np.array(SPL['lr_query']) > np.array(SPT['click_0.55'])))
SEEDT['lr_query_url_above_click'] = int(np.sum(np.array(SPL['lr_query_url']) > np.array(SPT['click_0.55'])))
print(f'   click rule over the 30 splits (registered reading): 0.55 median {SEEDT["click_0.55"][1]:.3f}, tuned median '
      f'{SEEDT["click_tuned"][1]:.3f}, tau {SEEDT["tau_counts"]}; regressions above it in '
      f'{SEEDT["lr_query_above_click"]} and {SEEDT["lr_query_url_above_click"]} of 30; break-even median '
      f'{SEEDT["be_click_0.55"][1]:.3f}')
PRED_REG = {
    'P9': 0.65 <= rj['accuracy'] <= 0.80 and rj['macro_f1'] <= 0.60 and rj['precision']['nav'] <= 0.35,
    'P10': (rc['recall']['nav'] >= 0.60 and rc['macro_f1'] - rj['macro_f1'] >= 0.10
            and madj_t[('click', 'jansen_tok')] < 0.05),
    'P13': rj['breakeven'] > 1 and rn['breakeven'] > 1 and SEEDED['be_lr_query'][1] > 1 and rc['breakeven'] < 1}
print('   predictions on the registered reading: ' + ', '.join(f'{k} {"held" if v else "failed"}'
                                                         for k, v in PRED_REG.items()))
E2['registered_reading'] = {'differ': differ, 'methods': REG, 'click_identical': click_same, 'splits': SPT, 'seeded': SEEDT,
                            'mcnemar': {f'{a} vs {b}': {'first_only': MCT[(a, b)][0], 'second_only': MCT[(a, b)][1],
                                                        'p': MCT[(a, b)][2], 'holm': madj_t[(a, b)]} for a, b in mkt},
                            'predictions': PRED_REG}
# worked problem 4
assert abs((0.40 - 0.33) - 0.07) < 1e-12 and abs((0.33 - 0.10) - 0.23) < 1e-12

# (page checks of the registered reading follow)
for name, vals in {'jansen_tok': ('0.624', '0.457', '0.168', '0.265', '0.556', '0.403', '0.506', '2.80'),
                   'jansen_no_length_tok': ('0.820', '0.521', '0.304', '0.976', '0.234', '0.462', '0.573', '0.40'),
                   'click_0.55_tok': ('0.761', '0.552', '0.379', '0.437', '0.649', '0.494', '0.604', '1.31')}.items():
    d = REG[name]
    chk(d['accuracy'], vals[0], f'{name} accuracy')
    chk(d['macro_f1'], vals[1], f'{name} macro-F1')
    chk(d['kappa'], vals[2], f'{name} kappa')
    chk(d['precision']['nav'], vals[3], f'{name} nav precision')
    chk(d['recall']['nav'], vals[4], f'{name} nav recall')
    chk(d['macro_f1_ci'][0], vals[5], f'{name} CI low')
    chk(d['macro_f1_ci'][1], vals[6], f'{name} CI high')
    chk(d['breakeven'], vals[7], f'{name} break-even')
chk(100 * rn['recall']['nav'], '23.4', 'registered no-length nav recall %')
cft = {n: REG[n]['confusion'] for n in REG}
assert cft['jansen_tok']['inf']['nav'] == 252
assert (786 - cft['jansen_no_length_tok']['inf']['inf'], 171 - cft['jansen_no_length_tok']['nav']['inf']) == (16, 40)
assert (786 - cft['click_0.55_tok']['inf']['inf'], 171 - cft['click_0.55_tok']['nav']['inf']) == (145, 111)
assert (786 - cft['jansen_tok']['inf']['inf'], 171 - cft['jansen_tok']['nav']['inf']) == (266, 95)
assert MCT[('click', 'jansen_tok')][:2] == (219, 82) and MCT[('click', 'jansen_no_length_tok')][:2] == (71, 130)
chk(madj_t[('click', 'jansen_tok')] / 1e-15, '2.9', 'registered McNemar click vs Jansen (x 1e-15)')
chk(madj_t[('click', 'jansen_no_length_tok')] / 1e-5, '3.8', 'registered McNemar click vs no-length (x 1e-5)')
assert madj_t[('jansen_tok', 'jansen_no_length_tok')] < 0.05
assert SEEDT['tau_counts'][0.65] == 26 and SEEDT['lr_query_above_click'] == 30 and SEEDT['lr_query_url_above_click'] == 30
chk(SEEDT['click_tuned'][1], '0.594', 'registered tuned click median')
chk(SEEDT['click_0.55'][1], '0.543', 'registered click 0.55 median on halves')
assert PRED_REG == {'P9': False, 'P10': False, 'P13': False} and not PRED['P9'] and not PRED['P10'] and not PRED['P13']
chk(rc['macro_f1'] - rj['macro_f1'], '0.095', 'registered click minus Jansen macro-F1')
chk(0.40 - 0.33, '0.07', 'WP4 oracle difference')
chk(0.33 - 0.10, '0.23', 'WP4 all-quoted difference')
on_page()

RESULT.update({'E1': {k if isinstance(k, str) else str(k): v for k, v in E1.items()}, 'E2': E2, 'E3': E3,
               'predictions': PRED, 'seconds': SECONDS, 'titles_sha256': TITLES_SHA256, 'gold_md5': GOLD_MD5,
               'titles_lines': n_lines, 'python': sys.version.split()[0], 'numpy': np.__version__})


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, float) and math.isinf(o):
        return 'inf'
    return o


OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(clean(RESULT), indent=1, ensure_ascii=False), encoding='utf-8')
print(f'wrote {OUT.relative_to(ROOT)}')
