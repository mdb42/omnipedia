"""Numbers for /library/federated-search.

Needs the repository's .venv Python (3.11: ir_datasets, NLTK, NumPy), because it imports the
Cranfield loader and BM25 of ../cranfield/cranexp.py. Run from this directory:

    <repo>/.venv/Scripts/python.exe federated-search.py

Testbed. The 1,400 Cranfield abstracts are split into S = 10 shards, each treated as a separate
search engine with its own BM25 statistics (its own N, df and average length). Two kinds of
split, 30 seeds each (seeds 1..30): TOPICAL (spherical k-means on unit TF-IDF vectors, seeded
start) and RANDOM (a seeded permutation cut into ten shards of 140). The reference is the single
merged index, cranexp.bm25, on all 225 queries.

Resource description. COMPLETE: every shard's df per term and its number of term occurrences
(cooperative). SAMPLED: query-based sampling as Callan (2000) and Si and Callan (2003) describe
it: random one-term queries, the top 4 documents of each, until 30 documents per shard (or the
whole shard if smaller). Sizes are estimated by sample-resample with 5 resample queries.

Resource selection. CORI (Callan 2000, eqs. 5.1-5.3, constants as published) on complete and on
sampled descriptions; ReDDE (Si and Callan 2003, eqs. 11-14) on the centralized sample index;
by size; at random; and the relevance-based ranking (the oracle). Measure: R_k (their eq. 15).

Merging. Each selected shard returns its 20 best documents with its own scores. Merges: raw
scores; round robin; the CORI weights on the shard's own scores (Callan 2000, eqs. 5.11-5.12);
the CORI normalized scores (eqs. 5.13-5.15, with D_max = (k1 + 1) * sum of the shard's idf and
D_min = 0 for BM25); a per-shard linear regression onto centralized-sample scores (Si and
Callan 2003b, the one-model-per-database version; here trained on every overlap document among
the 20 returned, a shard with fewer than 3 using the line pooled over the searched shards);
and scores computed with global statistics (the cooperative reference). The run takes about
9 minutes. EQP_CACHE=<file> (development only) reuses a finished run's results.

Every number the page shows is asserted here, and chk() also asserts that the string appears
on the page.
"""
import collections
import json
import math
import os
import random
import sys
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'cranfield'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'federated-search.md')
page = open(PAGE, encoding='utf-8').read() if os.path.exists(PAGE) else ''
missing = []

import cranexp as cx  # noqa: E402

S = 10
N_SAMP = 30
RETURN = 20
K1, B = 1.2, 0.75
DB = 0.4                       # CORI's default belief
SEEDS = range(1, 31)
QIDS = sorted(cx.queries, key=int)
DOCS = sorted(cx.docs, key=int)
TF = {d: collections.Counter(cx.docs[d]) for d in DOCS}
VOCAB = sorted(cx.postings)


def half_up(x, places):
    x = Fr(x)
    q = 10 ** places
    v = math.floor(x * q + Fr(1, 2))
    s = f'{v // q:,}'
    return s + ('.' + str(v % q).zfill(places) if places else '')


def chk(value, shown):
    places = len(shown.split('.')[1]) if '.' in shown else 0
    neg = shown.startswith('-')
    got = half_up(abs(Fr(value)), places)
    if neg or Fr(value) < 0:
        got = '-' + got
    if os.environ.get('EQP_DISCOVER') and got != shown:
        print(f'      !! chk: got {got}, page says {shown}')
        return
    assert got == shown, (got, shown)
    if shown.replace('-', '−') not in page and shown not in page:
        missing.append(shown)


def median_iqr(xs):
    c = sorted(Fr(x) for x in xs)

    def quant(q):
        pos = Fr(len(c) - 1) * q
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (pos - lo) * (c[hi] - c[lo])
    return quant(Fr(1, 2)), quant(Fr(1, 4)), quant(Fr(3, 4))


def fmt(m, p=3):
    return f'{float(m[0]):.{p}f} [{float(m[1]):.{p}f}, {float(m[2]):.{p}f}]'


def fmean(xs):
    return math.fsum(xs) / len(xs)


# ---------------------------------------------------------------------------- engines
class Engine:
    """A BM25 engine over a set of documents with its own statistics."""

    def __init__(self, doc_ids):
        self.docs = sorted(doc_ids, key=int)
        self.N = len(self.docs)
        self.post = collections.defaultdict(dict)
        for d in self.docs:
            for t, c in TF[d].items():
                self.post[t][d] = c
        self.df = {t: len(p) for t, p in self.post.items()}
        self.cw = sum(cx.dlen[d] for d in self.docs)             # term occurrences
        self.avgdl = self.cw / self.N if self.N else 0.0

    def idf(self, t, N=None, df=None):
        N = self.N if N is None else N
        df = self.df[t] if df is None else df
        return math.log(1 + (N - df + 0.5) / (df + 0.5))

    def scores(self, q, stats=None):
        """BM25 scores of the engine's documents; stats = (N, df dict, avgdl) overrides its own."""
        N, df, avgdl = stats if stats else (self.N, self.df, self.avgdl)
        sc = collections.defaultdict(float)
        for t in q:                                              # repeated query terms count again, as cranexp.bm25
            if t not in self.post:
                continue
            w = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            for d, c in self.post[t].items():
                sc[d] += w * c * (K1 + 1) / (c + K1 * (1 - B + B * cx.dlen[d] / avgdl))
        return sc

    def search(self, q, depth, stats=None):
        sc = self.scores(q, stats)
        return sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))[:depth]


CENTRAL = Engine(DOCS)
GLOBAL = (CENTRAL.N, CENTRAL.df, CENTRAL.avgdl)
for _q in QIDS[:25]:                                             # the engine reproduces cranexp's BM25
    assert [d for d, _ in CENTRAL.search(cx.queries[_q], 1000)] == cx.bm25(cx.queries[_q])[:1000]
REL = {q: {d for d, g in cx.qrels[q].items() if g > 0} for q in QIDS}
CENTRAL_TOP = {q: [d for d, _ in CENTRAL.search(cx.queries[q], 10)] for q in QIDS}


# ---------------------------------------------------------------------------- partitions
def tfidf_matrix():
    idx = {t: i for i, t in enumerate(VOCAB)}
    X = np.zeros((len(DOCS), len(VOCAB)))
    for r, d in enumerate(DOCS):
        for t, c in TF[d].items():
            X[r, idx[t]] = (1 + math.log10(c)) * math.log10(cx.N / cx.df[t])
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    norms[norms == 0] = 1.0                       # two Cranfield abstracts are empty; they keep a zero vector
    X /= norms
    return X


X_TFIDF = tfidf_matrix()


def topical_partition(seed):
    """Spherical k-means, S clusters, seeded start (S distinct documents), at most 50 rounds."""
    rng = np.random.default_rng(seed)
    start = np.argsort(rng.random(len(DOCS)), kind='stable')[:S]
    cent = X_TFIDF[start].copy()
    assign = None
    for _ in range(50):
        new = np.argmax(X_TFIDF @ cent.T, axis=1)
        if assign is not None and np.array_equal(new, assign):
            break
        assign = new
        for j in range(S):
            members = X_TFIDF[assign == j]
            if len(members):
                c = members.mean(axis=0)
                cent[j] = c / np.linalg.norm(c)
    # an empty cluster (rare) takes the half of the largest cluster that is least similar to its centroid
    while True:
        counts = np.bincount(assign, minlength=S)
        empty = np.flatnonzero(counts == 0)
        if not len(empty):
            break
        big = int(np.argmax(counts))
        members = np.flatnonzero(assign == big)
        sims = X_TFIDF[members] @ cent[big]
        move = members[np.argsort(sims, kind='stable')[:len(members) // 2]]
        assign[move] = empty[0]
    # shards numbered by decreasing size (ties by smallest document number)
    groups = [[DOCS[i] for i in np.flatnonzero(assign == j)] for j in range(S)]
    assert all(groups) and len(groups) == S
    groups.sort(key=lambda g: (-len(g), int(g[0])))
    return groups


def random_partition(seed):
    rng = np.random.default_rng(seed)
    order = np.argsort(rng.random(len(DOCS)), kind='stable')
    size = len(DOCS) // S
    return [[DOCS[i] for i in order[j * size:(j + 1) * size]] for j in range(S)]


# ---------------------------------------------------------------------------- resource description
def query_based_sample(engine, rng):
    """Random one-term queries, top 4 documents each, until N_SAMP documents (Callan 2000, sec. 6:
    first term from another resource, here the whole vocabulary; later terms from the documents
    sampled so far). Returns (sampled documents, number of queries sent)."""
    target = min(N_SAMP, engine.N)
    got, seen_terms, queries = [], [], 0
    have = set()
    while len(got) < target and queries < 2000:
        if not got:
            t = VOCAB[rng.randrange(len(VOCAB))]
        else:
            t = seen_terms[rng.randrange(len(seen_terms))]
        queries += 1
        for d, _ in engine.search([t], 4):
            if d not in have and len(got) < target:
                have.add(d)
                got.append(d)
                seen_terms = sorted(set(seen_terms) | set(TF[d]))
    return got, queries


def sample_resample(engine, sample_engine, rng, probes=5):
    """Si and Callan (2003), eq. 8: N-hat = df(shard) * n_samp / df(sample), mean over probes."""
    terms = sorted(sample_engine.df)
    est = []
    for _ in range(probes):
        t = terms[rng.randrange(len(terms))]
        est.append(Fr(engine.df[t] * sample_engine.N, sample_engine.df[t]))
    return sum(est) / len(est)


class Testbed:
    def __init__(self, groups, seed):
        self.shards = [Engine(g) for g in groups]
        self.S = len(self.shards)
        self.home = {d: j for j, e in enumerate(self.shards) for d in e.docs}
        rng = random.Random(seed)
        self.samples, self.sample_eng, self.size_est, self.qbs_queries = [], [], [], []
        for e in self.shards:
            got, nq = query_based_sample(e, rng)
            se = Engine(got)
            self.samples.append(got)
            self.sample_eng.append(se)
            self.qbs_queries.append(nq)
            self.size_est.append(sample_resample(e, se, rng))
        self.csi = Engine([d for g in self.samples for d in g])     # centralized sample index
        self.in_csi = set(self.csi.docs)
        # CORI statistics
        self.cf = collections.Counter(t for e in self.shards for t in e.df)
        self.cf_s = collections.Counter(t for e in self.sample_eng for t in e.df)
        self.avg_cw = fmean([e.cw for e in self.shards])
        self.avg_cw_s = fmean([e.cw for e in self.sample_eng])


# ---------------------------------------------------------------------------- resource selection
def cori_belief(df, cw, avg_cw, cf, n_res):
    T = df / (df + 50 + 150 * cw / avg_cw)
    I = math.log((n_res + 0.5) / cf) / math.log(n_res + 1.0)
    return DB + (1 - DB) * T * I


def cori_scores(tb, q, sampled=False):
    """Mean belief over the query terms (the #sum operator). A term in no description gives the
    default belief everywhere."""
    engs = tb.sample_eng if sampled else tb.shards
    cf = tb.cf_s if sampled else tb.cf
    avg = tb.avg_cw_s if sampled else tb.avg_cw
    out = []
    for e in engs:
        bel = []
        for t in q:
            if cf.get(t):
                bel.append(cori_belief(e.df.get(t, 0), e.cw, avg, cf[t], tb.S))
            else:
                bel.append(DB)
        out.append(fmean(bel))
    return out


def cori_range(tb, q, sampled=False):
    """R_min and R_max of Callan (2000): the scores with T = 0 and T = 1 for every query term."""
    cf = tb.cf_s if sampled else tb.cf
    hi = [DB + (1 - DB) * math.log((tb.S + 0.5) / cf[t]) / math.log(tb.S + 1.0) if cf.get(t) else DB for t in q]
    return DB, fmean(hi)


def redde_scores(tb, q, ratio, sizes):
    """Si and Callan (2003), eqs. 11-14. sizes: the (estimated) number of documents per shard."""
    n_all = sum(sizes)
    ranked = tb.csi.search(q, len(tb.csi.docs))
    out = [Fr(0)] * tb.S
    central_rank = Fr(0)                                  # estimated documents ranked above this one
    for d, _ in ranked:
        if central_rank >= ratio * n_all:
            break
        j = tb.home[d]
        w = Fr(sizes[j]) / len(tb.samples[j])
        out[j] += w
        central_rank += w
    tot = sum(out)
    return [x / tot if tot else Fr(0) for x in out]


def order_by(scores, tiebreak=None):
    """Shard numbers by decreasing score; ties by tiebreak (a list), then by shard number."""
    tb = tiebreak or [0] * len(scores)
    return sorted(range(len(scores)), key=lambda j: (-scores[j], -tb[j], j))


def r_k(order, rel_counts, k):
    best = sorted(rel_counts, reverse=True)
    den = sum(best[:k])
    return Fr(sum(rel_counts[j] for j in order[:k]), den) if den else None


# ---------------------------------------------------------------------------- merging
def merge_raw(lists):
    return [d for d, _ in sorted((x for _, lst in lists for x in lst), key=lambda x: (-x[1], int(x[0])))]


def merge_round_robin(lists):
    out, depth = [], max((len(lst) for _, lst in lists), default=0)
    for i in range(depth):
        for _, lst in lists:
            if i < len(lst):
                out.append(lst[i][0])
    return out


def shard_weight(j, shard_score, rmin, rmax):
    """(1 + 0.4 R') / 1.4 with R' = (R - R_min) / (R_max - R_min): Callan (2000), eqs. 5.11-5.12."""
    rp = (shard_score[j] - rmin) / (rmax - rmin) if rmax > rmin else 0.0
    return (1 + 0.4 * rp) / 1.4


def dmax_local(engine, q):
    """The largest BM25 score the engine could give a document for this query: every query term it
    holds at saturation, (k1 + 1) * idf. This is D_max of Callan (2000), eq. 5.14; D_min is 0."""
    return math.fsum((K1 + 1) * engine.idf(t) for t in q if t in engine.df)


def by_score(pairs):
    return [d for d, _ in sorted(pairs, key=lambda x: (-x[1], int(x[0])))]


def merge_cori_weighted(lists, shard_score, rmin, rmax):
    """D'' = (D + 0.4 D R') / 1.4 on the shard's own scores (eqs. 5.11-5.12)."""
    return by_score([(d, sc * shard_weight(j, shard_score, rmin, rmax)) for j, lst in lists for d, sc in lst])


def merge_cori_normalized(tb, q, lists, shard_score, rmin, rmax):
    """D' = D / D_max of the shard, then D'' = (D' + 0.4 D' R') / 1.4 (eqs. 5.13-5.15). Needs each
    engine to report D_max, the largest score it could give for the query."""
    out = []
    for j, lst in lists:
        dm = dmax_local(tb.shards[j], q)
        out += [(d, sc / dm * shard_weight(j, shard_score, rmin, rmax)) for d, sc in lst]
    return by_score(out)


def fit_line(pts):
    """Least-squares line y = a x + c through at least 3 points with distinct x and a > 0, or None."""
    xs = [p[0] for p in pts]
    if len(pts) < 3 or max(xs) == min(xs):
        return None
    mx, my = fmean(xs), fmean([p[1] for p in pts])
    a = math.fsum((x - mx) * (y - my) for x, y in pts) / math.fsum((x - mx) ** 2 for x in xs)
    return (a, my - a * mx) if a > 0 else None


def merge_ssl(tb, q, lists, stat):
    """Si and Callan (2003b), the version with one model per database: a least-squares line from
    the shard's score to the centralized-sample score, fitted on the returned documents that are
    also in the centralized sample index. A shard with fewer than 3 such documents (or a line
    that does not rise) uses the line fitted to the overlap documents of all the searched shards
    together; if that fails too its scores are used as they are."""
    csi_sc = tb.csi.scores(q)
    pts = {j: [(sc, csi_sc[d]) for d, sc in lst if d in tb.in_csi] for j, lst in lists}
    pooled = fit_line([p for v in pts.values() for p in v])
    out = []
    for j, lst in lists:
        if not lst:
            continue
        stat['lists'] += 1
        line = fit_line(pts[j])
        if line:
            stat['fitted'] += 1
        else:
            line = pooled or (1.0, 0.0)
        out += [(d, line[0] * sc + line[1]) for d, sc in lst]
    return by_score(out)


def evaluate(run, q):
    judged = cx.qrels[q]
    return cx.ndcg(run, judged), cx.p_at(run, judged), cx.ap(run[:100], judged)


# ---------------------------------------------------------------------------- one testbed
SEL = ['oracle', 'cori', 'cori-sampled', 'redde', 'redde-true-sizes', 'redde-0.003', 'redde-0.01', 'redde-0.05', 'size', 'random']
MERGES = ['global', 'raw', 'round-robin', 'cori-weighted', 'cori-normalized', 'ssl']
RATIO = Fr(2, 100)


def run_testbed(tb, seed):
    rng = random.Random(10000 + seed)
    rk = {s: {k: [] for k in (1, 2, 3, 5)} for s in SEL}
    eff = collections.defaultdict(list)                   # (selection, k shards, merge) -> per-query (ndcg, p10, ap)
    stat = collections.Counter()
    sizes_true = [e.N for e in tb.shards]
    for q in QIDS:
        terms = cx.queries[q]
        rel_counts = [sum(1 for d in e.docs if d in REL[q]) for e in tb.shards]
        cs = cori_scores(tb, terms)
        css = cori_scores(tb, terms, sampled=True)
        orders = {
            'oracle': order_by(rel_counts),
            'cori': order_by(cs),
            'cori-sampled': order_by(css),
            'redde': order_by(redde_scores(tb, terms, RATIO, tb.size_est)),
            'redde-true-sizes': order_by(redde_scores(tb, terms, RATIO, sizes_true)),
            'redde-0.003': order_by(redde_scores(tb, terms, Fr(3, 1000), tb.size_est)),
            'redde-0.01': order_by(redde_scores(tb, terms, Fr(1, 100), tb.size_est)),
            'redde-0.05': order_by(redde_scores(tb, terms, Fr(5, 100), tb.size_est)),
            'size': order_by(sizes_true),
            'random': sorted(range(tb.S), key=lambda j: rng.random()),
        }
        for s in SEL:
            for k in rk[s]:
                rk[s][k].append(r_k(orders[s], rel_counts, k))
        local = {j: e.search(terms, RETURN) for j, e in enumerate(tb.shards)}
        glob = {j: e.search(terms, RETURN, GLOBAL) for j, e in enumerate(tb.shards)}
        rmin, rmax = cori_range(tb, terms)
        for s, k in (('all', S), ('oracle', 3), ('cori', 3), ('cori-sampled', 3), ('redde', 3), ('random', 3),
                     ('cori', 1), ('redde', 1), ('oracle', 1), ('cori', 5), ('redde', 5), ('oracle', 5)):
            chosen = orders['cori'][:k] if s == 'all' else orders[s][:k]
            lists = [(j, local[j]) for j in chosen]
            runs = {'global': merge_raw([(j, glob[j]) for j in chosen])}
            if s == 'all' or k == 3:
                runs['raw'] = merge_raw(lists)
                runs['round-robin'] = merge_round_robin(lists)
                runs['cori-weighted'] = merge_cori_weighted(lists, cs, rmin, rmax)
                runs['cori-normalized'] = merge_cori_normalized(tb, terms, lists, cs, rmin, rmax)
                st = stat if s == 'all' else collections.Counter()
                runs['ssl'] = merge_ssl(tb, terms, lists, st)
            if s == 'all':                                  # Theorem 2 of the page, on every query
                assert runs['global'][:10] == CENTRAL_TOP[q]
            for m, run in runs.items():
                eff[(s, k, m)].append(evaluate(run, q))
    out = {'rk': {s: {k: fmean([float(x) for x in v]) for k, v in d.items()} for s, d in rk.items()},
           'eff': {key: tuple(fmean([x[i] for x in v]) for i in range(3)) for key, v in eff.items()},
           'overlap_fit': stat['fitted'] / stat['lists'],
           'size_err': fmean([abs(float(est) - e.N) / e.N for est, e in zip(tb.size_est, tb.shards)]),
           'sizes': sizes_true, 'qbs': fmean(tb.qbs_queries)}
    return out


# ---------------------------------------------------------------------------- query 185 in detail
D185 = {}


def detail_185(tb, terms, rel_counts, cs, orders, local, glob, rmin, rmax):
    print()
    print('   Query 185 on the topical split of seed 1:', ' '.join(terms))
    print('   cf (shards holding the term):', {t: tb.cf[t] for t in terms}, ' avg_cw', tb.avg_cw)
    for j, e in enumerate(tb.shards):
        print(f'      {j + 1:2d}: {e.N:4d} docs, {e.cw:6d} occurrences, {rel_counts[j]} relevant, CORI {cs[j]:.4f}, '
              f'df ' + ', '.join(f'{t} {e.df.get(t, 0)}' for t in terms)
              + f'; sample {len(tb.samples[j])}, size estimate {float(tb.size_est[j]):.1f}')
    for s in orders:
        print(f'      {s:17s} order {[j + 1 for j in orders[s]]}')
    print(f'      R_min {rmin:.4f}, R_max {rmax:.4f}')
    red = redde_scores(tb, terms, RATIO, tb.size_est)
    n_all = sum(tb.size_est)
    print(f'      ReDDE: estimated total {float(n_all):.1f}, cutoff {float(RATIO * n_all):.2f}; distribution',
          [round(float(x), 3) for x in red])
    cum = Fr(0)
    for d, sc in tb.csi.search(terms, 12):
        j = tb.home[d]
        w = Fr(tb.size_est[j]) / len(tb.samples[j])
        print(f'         sample doc {d:>5s} shard {j + 1:2d} score {sc:7.3f} weight {float(w):6.3f} rank before {float(cum):7.2f} '
              f'{"REL" if d in REL["185"] else ""}')
        cum += w
    for t in ('flutter', 'panel', 'experiment', 'studi'):
        print(f'      idf {t}: global {CENTRAL.idf(t):.3f}; ' + ', '.join(
            f'shard {j + 1} {tb.shards[j].idf(t):.3f}' for j in orders['cori'][:3] if t in tb.shards[j].df))
    chosen = orders['cori'][:3]
    gl = CENTRAL.scores(terms)
    for j in chosen:
        print(f'      shard {j + 1}: D_max {dmax_local(tb.shards[j], terms):.3f}, weight {shard_weight(j, cs, rmin, rmax):.4f}; top 5 (doc, local score, global score)')
        for d, sc in local[j][:5]:
            print(f'         {d:>5s} {sc:7.3f} {gl[d]:7.3f} {"REL" if d in REL["185"] else ""}')
    lists = [(j, local[j]) for j in chosen]
    runs = {'global': merge_raw([(j, glob[j]) for j in chosen]), 'raw': merge_raw(lists),
            'round-robin': merge_round_robin(lists), 'cori-weighted': merge_cori_weighted(lists, cs, rmin, rmax),
            'cori-normalized': merge_cori_normalized(tb, terms, lists, cs, rmin, rmax),
            'ssl': merge_ssl(tb, terms, lists, collections.Counter())}
    central = [d for d, _ in CENTRAL.search(terms, 1000)]
    runs['single index'] = central
    for m, run in runs.items():
        marks = ' '.join(f'{d}{"*" if d in REL["185"] else ""}({tb.home[d] + 1})' for d in run[:10])
        print(f'      {m:16s} nDCG@10 {cx.ndcg(run, cx.qrels["185"]):.3f}: {marks}')
    D185.update(tb=tb, terms=terms, rel=rel_counts, cs=cs, orders=orders, local=local, glob=glob, rmin=rmin, rmax=rmax,
                runs=runs, red=red)


def trace_185():
    """The running example: query 185 on the topical split of seed 1."""
    tb = Testbed(topical_partition(1), 1)
    terms = cx.queries['185']
    rel_counts = [sum(1 for d in e.docs if d in REL['185']) for e in tb.shards]
    cs = cori_scores(tb, terms)
    sizes_true = [e.N for e in tb.shards]
    orders = {
        'oracle': order_by(rel_counts),
        'cori': order_by(cs),
        'cori-sampled': order_by(cori_scores(tb, terms, sampled=True)),
        'redde': order_by(redde_scores(tb, terms, RATIO, tb.size_est)),
        'redde-true-sizes': order_by(redde_scores(tb, terms, RATIO, sizes_true)),
    }
    local = {j: e.search(terms, RETURN) for j, e in enumerate(tb.shards)}
    glob = {j: e.search(terms, RETURN, GLOBAL) for j, e in enumerate(tb.shards)}
    rmin, rmax = cori_range(tb, terms)
    detail_185(tb, terms, rel_counts, cs, orders, local, glob, rmin, rmax)


# ---------------------------------------------------------------------------- main experiment
def experiment():
    cache = os.environ.get('EQP_CACHE')                    # development only: reuse a finished run
    if cache and os.path.exists(cache):
        import pickle
        with open(cache, 'rb') as fh:
            return pickle.load(fh)
    out = experiment_run()
    if cache:
        import pickle
        with open(cache, 'wb') as fh:
            pickle.dump(out, fh)
    return out


def experiment_run():
    ref = [evaluate([d for d, _ in CENTRAL.search(cx.queries[q], 1000)], q) for q in QIDS]
    ref = tuple(fmean([x[i] for x in ref]) for i in range(3))
    print(f'Single merged index (BM25): nDCG@10 {ref[0]:.4f}, P@10 {ref[1]:.4f}, MAP@100 {ref[2]:.4f}')
    results = {}
    for kind, make in (('topical', topical_partition), ('random', random_partition)):
        rows = []
        for seed in SEEDS:
            tb = Testbed(make(seed), seed)
            rows.append(run_testbed(tb, seed))
            # the cooperative merge over all shards IS the single index, on every query
            assert all(abs(a - b) < 1e-12 for a, b in zip(rows[-1]['eff'][('all', S, 'global')][:2], ref[:2]))
        results[kind] = rows
        print(f'\n== {kind} split, 30 seeds; median [Q1, Q3] over seeds of the mean over 225 queries')
        sizes = [r['sizes'] for r in rows]
        print(f'   shard sizes: smallest {min(min(s) for s in sizes)}, largest {max(max(s) for s in sizes)}; '
              f'median largest {fmt(median_iqr([max(s) for s in sizes]), 0)}, median smallest {fmt(median_iqr([min(s) for s in sizes]), 0)}; '
              f'shards {sorted(set(len(s) for s in sizes))}')
        print(f'   size estimate, mean absolute error ratio: {fmt(median_iqr([Fr(r["size_err"]) for r in rows]))}; '
              f'sampling queries per shard {fmt(median_iqr([Fr(r["qbs"]) for r in rows]), 1)}')
        print('   R_k')
        for s in SEL:
            print(f'      {s:17s} ' + '  '.join(f'k={k}: {fmt(median_iqr([Fr(r["rk"][s][k]) for r in rows]))}' for k in (1, 2, 3, 5)))
        print('   effectiveness (nDCG@10 | P@10 | MAP@100)')
        for key in sorted(rows[0]['eff'], key=lambda x: (x[1], x[0], x[2])):
            print(f'      {key[0]:13s} k={key[1]:2d} {key[2]:12s} ' + ' | '.join(
                fmt(median_iqr([Fr(r['eff'][key][i]) for r in rows])) for i in range(3)))
        print(f'   share of returned lists with a fitted regression (all shards searched): '
              f'{fmt(median_iqr([Fr(r["overlap_fit"]) for r in rows]))}')
    return ref, results


def med(results, kind, f):
    return median_iqr([Fr(f(r)) for r in results[kind]])


# ---------------------------------------------------------------------------- checks against the page
def checks(ref, results):
    print('\nChecks')
    chk(ref[0], '0.368')
    T = 'topical'

    def rk(kind, s, k):
        return med(results, kind, lambda r: r['rk'][s][k])

    def eff(kind, s, k, m):
        return med(results, kind, lambda r: r['eff'][(s, k, m)][0])

    # ---- selection table
    sel = {'cori': ('0.801', '0.843', '0.882', '0.949'), 'cori-sampled': ('0.708', '0.758', '0.818', '0.914'),
           'redde': ('0.680', '0.747', '0.807', '0.892'), 'redde-true-sizes': ('0.699', '0.758', '0.811', '0.895'),
           'size': ('0.244', '0.347', '0.472', '0.683'), 'random': ('0.148', '0.218', '0.300', '0.491')}
    widest_sel = Fr(0)
    for s, shown in sel.items():
        for k, sh in zip((1, 2, 3, 5), shown):
            m = rk(T, s, k)
            chk(m[0], sh)
            widest_sel = max(widest_sel, m[2] - m[1])
    assert widest_sel <= Fr(9, 100), float(widest_sel)
    chk(rk(T, 'cori', 1)[0] - rk(T, 'cori-sampled', 1)[0], '0.09')
    chk(rk(T, 'cori-sampled', 1)[0] - rk(T, 'redde', 1)[0], '0.03')
    chk(rk(T, 'cori-sampled', 2)[0] - rk(T, 'redde', 2)[0], '0.01')
    chk(rk(T, 'cori-sampled', 3)[0] - rk(T, 'redde', 3)[0], '0.01')
    chk(rk(T, 'redde-true-sizes', 1)[0] - rk(T, 'redde', 1)[0], '0.02')
    chk(rk(T, 'redde-0.003', 1)[0], '0.678')
    chk(rk(T, 'redde-0.003', 3)[0], '0.735')
    chk(rk(T, 'redde-0.05', 1)[0], '0.657')
    chk(rk(T, 'redde-0.05', 3)[0], '0.814')
    chk(med(results, T, lambda r: r['size_err'])[0], '0.279')
    chk(med(results, T, lambda r: r['qbs'])[0], '16.7')
    # ---- ReDDE against CORI, split by split (added after the independent review)
    rows = results[T]
    for other, want in (('cori-sampled', (23, 21, 17, 22)), ('cori', (30, 30, 30, 30))):
        lower = tuple(sum(1 for r in rows if r['rk']['redde'][k] < r['rk'][other][k]) for k in (1, 2, 3, 5))
        print(f'   ReDDE below {other} at R_1, R_2, R_3, R_5 on {lower} of 30 splits')
        assert lower == want, lower
    for needle in ('23 of the 30 splits', 'at $R_2$ on 21', 'at $R_3$ on 17', 'at $R_5$ on 22', 'on all 30 splits'):
        if needle not in page:
            missing.append(needle)
    # ---- three shards chosen by CORI on SAMPLED descriptions
    for mname, sh in (('global', '0.348'), ('ssl', '0.315'), ('cori-normalized', '0.298'), ('cori-weighted', '0.296'),
                      ('raw', '0.291'), ('round-robin', '0.242')):
        chk(eff(T, 'cori-sampled', 3, mname)[0], sh)
    # ---- effectiveness with shared statistics
    widest_eff = Fr(0)
    for (s, k), sh in {('cori', 1): '0.321', ('cori', 3): '0.364', ('cori', 5): '0.368', ('redde', 1): '0.267',
                       ('redde', 3): '0.343', ('redde', 5): '0.359', ('oracle', 1): '0.384', ('oracle', 3): '0.396',
                       ('oracle', 5): '0.384', ('random', 3): '0.144', ('all', S): '0.368'}.items():
        m = eff(T, s, k, 'global')
        chk(m[0], sh)
        widest_eff = max(widest_eff, m[2] - m[1])
    # ---- merging table
    for mname, a, b in (('ssl', '0.316', '0.293'), ('cori-normalized', '0.315', '0.261'), ('cori-weighted', '0.301', '0.254'),
                        ('raw', '0.297', '0.247'), ('round-robin', '0.257', '0.157')):
        m3, m10 = eff(T, 'cori', 3, mname), eff(T, 'all', S, mname)
        chk(m3[0], a)
        chk(m10[0], b)
        widest_eff = max(widest_eff, m3[2] - m3[1], m10[2] - m10[1])
        assert m10[0] < m3[0]                                   # worse with all ten shards than with three
        assert eff(T, 'cori', 3, 'global')[0] - m3[0] > Fr(4, 100)
    assert widest_eff < Fr(3, 100), float(widest_eff)
    chk(eff(T, 'cori', 3, 'global')[0] - eff(T, 'cori', 3, 'raw')[0], '0.067')
    assert 0 < Fr(ref[0]) - eff(T, 'cori', 3, 'global')[0] < Fr(1, 100)
    assert 0 < eff(T, 'cori', 3, 'cori-weighted')[0] - eff(T, 'cori', 3, 'raw')[0] < Fr(1, 100)
    chk(med(results, T, lambda r: r['overlap_fit'])[0], '0.77')
    # ---- the random split
    chk(rk('random', 'cori', 1)[0], '0.434')
    chk(rk('random', 'random', 1)[0], '0.326')
    chk(eff('random', 'all', S, 'raw')[0], '0.361')
    chk(eff('random', 'all', S, 'global')[0], '0.368')

    # ---- query 185 on the topical split of seed 1
    D = D185
    tb, terms, cs = D['tb'], D['terms'], D['cs']
    assert terms == ['experiment', 'studi', 'panel', 'flutter']
    assert [e.N for e in tb.shards] == [223, 217, 202, 174, 156, 149, 81, 75, 70, 53]
    assert D['rel'] == [0, 0, 2, 7, 0, 0, 0, 0, 0, 0]
    s3, s4, s9 = tb.shards[2], tb.shards[3], tb.shards[8]
    assert (s3.df['flutter'], s3.df['panel'], s4.df['flutter'], s4.df['panel'], s9.df['flutter'], s9.df['panel']) == (4, 12, 33, 14, 2, 11)
    others = [e for j, e in enumerate(tb.shards) if j not in (2, 3, 8)]
    assert sum(e.N for e in others) == 954 and sum(e.df.get('flutter', 0) for e in others) == 17
    assert sum(e.df.get('panel', 0) for e in others) == 8 and CENTRAL.df['flutter'] == 56
    assert [tb.cf[t] for t in terms] == [10, 10, 6, 7]
    assert (s4.cw, s9.cw) == (22589, 7039)
    chk(tb.avg_cw, '15,630.9')
    chk(CENTRAL.idf('flutter'), '3.211')
    chk(s4.idf('flutter'), '1.653')
    chk(s3.idf('flutter'), '3.809')
    # CORI beliefs
    k4 = 50 + 150 * s4.cw / tb.avg_cw
    k9 = 50 + 150 * s9.cw / tb.avg_cw
    chk(k4, '266.77')
    chk(k9, '117.55')
    I = {t: math.log((S + 0.5) / tb.cf[t]) / math.log(S + 1.0) for t in terms}
    chk(I['flutter'], '0.1691')
    chk(I['panel'], '0.2334')
    chk(I['experiment'], '0.0203')
    chk(33 / (33 + k4), '0.1101')
    chk(14 / (14 + k4), '0.0499')
    b4 = [cori_belief(s4.df[t], s4.cw, tb.avg_cw, tb.cf[t], S) for t in terms]
    b9 = [cori_belief(s9.df[t], s9.cw, tb.avg_cw, tb.cf[t], S) for t in terms]
    for v, sh in zip(b4, ('0.4017', '0.4012', '0.4070', '0.4112')):
        chk(v, sh)
    for v, sh in zip(b9, ('0.4016', '0.4015', '0.4120', '0.4017')):
        chk(v, sh)
    for df, sh in zip((18, 17, 11, 2), ('0.1328', '0.1263', '0.0856', '0.0167')):
        chk(df / (df + k9), sh)
    assert abs(fmean(b4) - cs[3]) < 1e-12 and abs(fmean(b9) - cs[8]) < 1e-12
    chk(cs[3], '0.4053')
    chk(cs[8], '0.4042')
    chk(cs[2], '0.4032')
    chk(min(cs), '0.4007')
    chk(D['rmax'], '0.4665')
    assert D['rmin'] == DB
    assert [j + 1 for j in D['orders']['cori'][:3]] == [4, 9, 3] and max(cs) == cs[3]
    assert [r_k(D['orders']['cori'], D['rel'], k) for k in (1, 2, 3)] == [1, Fr(7, 9), 1]
    assert [j + 1 for j in D['orders']['redde'][:4]] == [4, 7, 5, 9]
    assert [r_k(D['orders']['redde'], D['rel'], k) for k in (1, 2, 3)] == [1, Fr(7, 9), Fr(7, 9)]
    assert [j + 1 for j in D['orders']['redde-true-sizes'][:5]] == [4, 7, 5, 9, 8]
    # ReDDE trace
    assert len(tb.csi.docs) == 300
    n_all = sum(tb.size_est)
    chk(n_all, '1,100')
    top = tb.csi.search(terms, 9)
    assert [d for d, _ in top] == ['899', '729', '753', '1290', '686', '202', '725', '444', '1387']
    assert [tb.home[d] + 1 for d, _ in top] == [7, 9, 5, 4, 4, 7, 9, 8, 3]
    assert not any(d in REL['185'] for d, _ in top[:7])
    w = [Fr(tb.size_est[tb.home[d]]) / 30 for d, _ in top]
    for v, sh in zip(w[:5], ('3.10', '1.20', '4.19', '6.66', '6.66')):
        chk(v, sh)
    before = [sum(w[:i]) for i in range(9)]
    for v, sh in zip(before[1:7], ('3.10', '4.30', '8.49', '15.15', '21.81', '24.91')):
        chk(v, sh)
    assert before[5] < RATIO * n_all <= before[6]
    chk(RATIO * n_all, '22')
    chk(2 * w[3], '13.32')
    chk(2 * w[0], '6.20')
    red = D['red']
    for j, sh in ((3, '0.535'), (6, '0.249'), (4, '0.168'), (8, '0.048')):
        chk(red[j], sh)
    assert all(red[j] == 0 for j in (0, 1, 2, 5, 7, 9))
    # the same with true sizes (worked problem 2)
    wt = [Fr(tb.shards[tb.home[d]].N, 30) for d, _ in top]
    bt = [sum(wt[:i]) for i in range(9)]
    for v, sh in zip(bt[1:], ('2.70', '5.03', '10.23', '16.03', '21.83', '24.53', '26.87', '29.37')):
        chk(v, sh)
    assert bt[7] < Fr(2, 100) * 1400 == 28 <= bt[8]
    for v, sh in ((2 * wt[3], '11.60'), (2 * wt[0], '5.40'), (wt[2], '5.20'), (2 * wt[1], '4.67'), (wt[7], '2.50'),
                  (wt[0], '2.70'), (wt[1], '2.33'), (wt[3], '5.80')):
        chk(v, sh)
    # the raw-score table and the merges (worked problem 3)
    gl = CENTRAL.scores(terms)
    loc = D['local']
    six = [('856', 3), ('857', 3), ('864', 2), ('627', 2), ('658', 8), ('914', 8)]
    own = {d: dict(loc[j])[d] for d, j in six}
    for (d, j), o, g in zip(six, ('13.461', '12.262', '12.279', '11.413', '10.257', '8.049'),
                            ('18.038', '16.564', '12.669', '12.029', '13.427', '10.122')):
        chk(own[d], o)
        chk(gl[d], g)
        assert [x for x, _ in loc[j][:2]] == [x for x, jj in six if jj == j]
    assert [d in REL['185'] for d, _ in six] == [True, True, False, False, False, False]
    dm = {j: dmax_local(tb.shards[j], terms) for j in (3, 2, 8)}
    for j, sh in ((3, '16.096'), (2, '22.094'), (8, '17.407')):
        chk(dm[j], sh)
    wj = {j: shard_weight(j, cs, D['rmin'], D['rmax']) for j in (3, 2, 8)}
    for j, sh in ((3, '0.7369'), (8, '0.7324'), (2, '0.7279')):
        chk(wj[j], sh)
    chk((cs[3] - DB) / (D['rmax'] - DB), '0.0791')
    chk(D['rmax'] - DB, '0.0665')
    weighted = {d: own[d] * wj[j] for d, j in six}
    dprime = {d: own[d] / dm[j] for d, j in six}
    normal = {d: dprime[d] * wj[j] for d, j in six}
    for (d, j), a, b, c in zip(six, ('9.920', '9.036', '8.938', '8.308', '7.512', '5.895'),
                               ('0.836', '0.762', '0.556', '0.517', '0.589', '0.462'),
                               ('0.616', '0.561', '0.405', '0.376', '0.432', '0.339')):
        chk(weighted[d], a)
        chk(dprime[d], b)
        chk(normal[d], c)

    def order6(sc):
        return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
    assert order6(own) == ['856', '864', '857', '627', '658', '914']
    assert order6(weighted) == ['856', '857', '864', '627', '658', '914']
    assert order6(normal) == ['856', '857', '658', '864', '627', '914'] == order6({d: gl[d] for d, _ in six})
    rr = merge_round_robin([(j, loc[j][:2]) for j in D['orders']['cori'][:3]])
    assert rr == ['856', '658', '864', '857', '914', '627']
    for mname, sh in (('round-robin', '0.540'), ('raw', '0.663'), ('cori-weighted', '0.709'), ('cori-normalized', '0.826'),
                      ('global', '0.830'), ('single index', '0.807')):
        chk(cx.ndcg(D['runs'][mname], cx.qrels['185']), sh)
    assert D['runs']['single index'][3] == '390' and '390' not in REL['185']
    assert tb.home['390'] not in D['orders']['cori'][:3]

    # ---- Theorem 1 (hypergeometric), exact
    def hyper(N, n, a):
        pmf = {x: Fr(math.comb(a, x) * math.comb(N - a, n - x), math.comb(N, n)) for x in range(0, min(a, n) + 1)}
        mean = sum(x * p for x, p in pmf.items())
        var = sum(x * x * p for x, p in pmf.items()) - mean ** 2
        return pmf, mean, var
    for N, n, a in ((174, 30, 7), (202, 30, 2), (50, 10, 5), (12, 12, 3)):
        pmf, mean, var = hyper(N, n, a)
        assert Fr(N, n) * mean == a
        assert Fr(N, n) ** 2 * var == Fr(N, n) ** 2 * n * Fr(a, N) * (1 - Fr(a, N)) * Fr(N - n, N - 1)
    pmf, mean, var = hyper(174, 30, 7)
    chk(mean, '1.21')
    chk(math.sqrt(Fr(174, 30) ** 2 * var), '5.70')
    chk(pmf[0], '0.259')
    pmf, mean, var = hyper(202, 30, 2)
    assert pmf[0] == Fr(172 * 171, 202 * 201)
    chk(pmf[0], '0.724')
    chk(Fr(202, 30) ** 2, '45.338')
    chk(var, '0.2517')
    chk(Fr(202, 30) ** 2 * var, '11.41')
    chk(math.sqrt(Fr(202, 30) ** 2 * var), '3.38')
    chk(Fr(202, 30), '6.7')
    # ---- round robin: ceiling of ceil(10/m)/10 when one of m engines holds everything relevant
    for m in (2, 3, 5, 10):
        lists = [(0, [(f'r{i}', 0) for i in range(10)])] + [(j, [(f'n{j}_{i}', 0) for i in range(10)]) for j in range(1, m)]
        got = sum(1 for d in merge_round_robin(lists)[:10] if d.startswith('r'))
        assert got == math.ceil(10 / m)
    # the ceiling needs the other engines to return enough documents: two of three engines with 2 each
    lists = [(0, [(f'r{i}', 0) for i in range(10)]), (1, [('a0', 0), ('a1', 0)]), (2, [('b0', 0), ('b1', 0)])]
    assert sum(1 for d in merge_round_robin(lists)[:10] if d.startswith('r')) == 6 > math.ceil(10 / 3)
    # the samples of shards 3 and 4 hold no abstract relevant to query 185
    assert not (set(tb.samples[2]) | set(tb.samples[3])) & REL['185']
    assert not any(d in REL['185'] for d in ('1290', '686')) and tb.home['1290'] == tb.home['686'] == 3
    assert tb.csi.search(terms, 9)[8][0] == '1387' and tb.home['1387'] == 2      # shard 3's best sample abstract: past the cutoff
    # reciprocal rank fusion of disjoint lists is round robin (ties in list order)
    lists = [(j, [(f'{j}_{i}', 0) for i in range(5)]) for j in range(3)]
    fused = sorted(((1 / (60 + r), -j, d) for j, lst in lists for r, (d, _) in enumerate(lst, 1)), reverse=True)
    assert [d for _, _, d in fused] == merge_round_robin(lists)


# ---------------------------------------------------------------------------- split-by-split counts (fix round)
def sign_p(wins, n):
    """Exact two-sided sign test: probability of a split at least as uneven as wins of n under 1/2."""
    t = min(wins, n - wins)
    return min(Fr(1), 2 * Fr(sum(math.comb(n, i) for i in range(t + 1)), 2 ** n))


def checks_splits(ref, results):
    print('\nSplit-by-split counts (30 topical splits) and other values added in the fix round')
    T = 'topical'
    rows = results[T]

    def e(r, s, k, m):
        return r['eff'][(s, k, m)][0]

    def count(f):
        return sum(1 for r in rows if f(r))

    def need(s):
        if s not in page:
            missing.append(s)
    # the single index against three CORI shards with shared statistics
    w = count(lambda r: ref[0] > e(r, 'cori', 3, 'global'))
    print(f'   single index above three CORI shards (shared statistics) on {w} of 30; sign p {float(sign_p(w, 30)):.4f}')
    assert w == 21 and count(lambda r: ref[0] < e(r, 'cori', 3, 'global')) == 9
    chk(sign_p(21, 30), '0.043')
    need('ahead on 21 of the 30 splits')
    # shared statistics against raw scores, and selection weights against raw scores, three shards
    assert count(lambda r: e(r, 'cori', 3, 'global') > e(r, 'cori', 3, 'raw')) == 30
    assert count(lambda r: e(r, 'cori', 3, 'cori-weighted') > e(r, 'cori', 3, 'raw')) == 30
    need('beat raw scores on all 30 splits')
    need('on every one of the 30 splits')
    # regression against normalization: three shards, then all ten
    w3 = count(lambda r: e(r, 'cori', 3, 'ssl') > e(r, 'cori', 3, 'cori-normalized'))
    l3 = count(lambda r: e(r, 'cori', 3, 'ssl') < e(r, 'cori', 3, 'cori-normalized'))
    print(f'   regression above normalization, three shards, on {w3} of 30, below on {l3}; sign p {float(sign_p(w3, 30)):.4f}')
    assert (w3, l3) == (19, 11)
    chk(sign_p(19, 30), '0.2')
    need('ahead on 19 of the 30 splits and behind on 11')
    gap = med(results, T, lambda r: e(r, 'all', S, 'ssl'))[0] - med(results, T, lambda r: e(r, 'all', S, 'cori-normalized'))[0]
    chk(gap, '0.032')
    assert count(lambda r: e(r, 'all', S, 'ssl') > e(r, 'all', S, 'cori-normalized')) == 30
    need('by 0.032, on all 30 splits')
    # every merge lower with all ten shards than with three, on every split
    for m in ('ssl', 'cori-normalized', 'cori-weighted', 'raw', 'round-robin'):
        assert count(lambda r: e(r, 'cori', 3, m) > e(r, 'all', S, m)) == 30, m
    need('than with three, on each of the 30 splits')
    # CORI on samples against ReDDE, three shards, shared statistics
    w = count(lambda r: e(r, 'cori-sampled', 3, 'global') > e(r, 'redde', 3, 'global'))
    print(f'   CORI (samples) above ReDDE, three shards, shared statistics, on {w} of 30')
    assert w == 24
    need('CORI ahead on 24 of the 30 splits')
    # selection: complete against sampled CORI; true against estimated sizes for ReDDE
    for k in (1, 2, 3, 5):
        assert count(lambda r: r['rk']['cori'][k] > r['rk']['cori-sampled'][k]) == 30
    need('ahead on all 30 splits at every cutoff')
    w1 = count(lambda r: r['rk']['redde-true-sizes'][1] > r['rk']['redde'][1])
    w5 = count(lambda r: r['rk']['redde-true-sizes'][5] > r['rk']['redde'][5])
    print(f'   ReDDE with true sizes above estimated sizes at R_1 on {w1} of 30, at R_5 on {w5}')
    assert (w1, w5) == (24, 14)
    need('ahead on 24 of the 30 splits at $R_1$, on 14 at $R_5$')
    # the random split: raw merge of all ten shards against the single index
    chk(Fr(ref[0]) - med(results, 'random', lambda r: e(r, 'all', S, 'raw'))[0], '0.007')
    # median largest and smallest topical shard
    chk(median_iqr([max(r['sizes']) for r in rows])[0], '242')
    chk(median_iqr([min(r['sizes']) for r in rows])[0], '52')
    # query 185: shard 4's size estimate; the regression's first ten equal raw scores'; abstract 390's shard;
    # the ratio 0.003 cutoff on the running example
    D = D185
    tb = D['tb']
    chk(tb.size_est[3], '199.8')
    assert D['runs']['ssl'][:10] == D['runs']['raw'][:10]
    assert tb.home['390'] + 1 == 5
    need('abstract 390, a nonrelevant one from shard 5')
    cut = Fr(3, 1000) * sum(tb.size_est)
    print(f'   ratio 0.003 on the running example: cutoff {float(cut):.2f} estimated documents')
    assert 3 <= cut < Fr(7, 2)
    need('the cutoff is about three estimated documents')


if __name__ == '__main__':
    import time
    t0 = time.time()
    ref, results = experiment()
    print(f'({time.time() - t0:.0f} s)')
    trace_185()
    checks(ref, results)
    checks_splits(ref, results)
    if page:
        print('\nstrings asserted but not found on the page:', sorted(set(missing)) or 'none')
        assert not missing, sorted(set(missing))
    else:
        print('\n(page not written yet: values asserted, page strings not checked)')
    print('all checks passed')
