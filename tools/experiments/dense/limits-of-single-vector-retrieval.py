"""Numbers of the library article limits-of-single-vector-retrieval.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy,
NLTK, ir_datasets and, for the two parts that encode new queries (4 and 5), the pinned model
through encode.py. Run from the repository root or from this folder:

    python tools/experiments/dense/limits-of-single-vector-retrieval.py

Parts
  1. Random projections of BM25 (Luan et al. 2021, section 2.1): the exact error probability of a Gaussian
     projection for one pair, P(T_m <= -eps sqrt(m / (1 - eps^2))), checked by simulation and against
     their bound 4 exp(-(m/2)(eps^2/2 - eps^3/3)); then Cranfield's own BM25 vectors projected to m
     dimensions, 30 seeds per m.
  2. The sphere-packing bound of Weller et al. (2026, Theorem 1) recomputed, for their table and for this site.
  3. Crowding: the chance that a random unit vector beats a relevant one (Reimers and Gurevych 2021), and
     the cosines of random pairs of this site's passage vectors.
  4. The site's known-item queries: BM25F against the dense model, by whether the query holds a rare term.
  5. A containing-passage test on the site's passages (after Luan et al., section 5), 30 seeds.
  6. BEIR's Table 2 (Thakur et al. 2021) retyped, and the counts and means the article quotes from it (the page
     shows only the rows it discusses).
  7. Worked problems.

Deterministic apart from the seeded parts (seeds stated where used). Writes data/limits.json for the
figure script tools/figures/limits-of-single-vector-retrieval.py.
"""
import json
import math
import os
import re
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import sparse, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode    # noqa: E402
import siteruns  # noqa: E402
from siteruns import fmean, half_up, median_iqr  # noqa: E402

SLUG = 'limits-of-single-vector-retrieval'
chk = siteruns.Checks()
OUT = {}
T0 = time.perf_counter()
SEEDS = list(range(1, 31))


def luan_bound(eps, m):
    return 4 * math.exp(-(m / 2) * (eps ** 2 / 2 - eps ** 3 / 3))


def exact_error(eps, m):
    """P(<Aq, Ad1> <= <Aq, Ad2>) for a Gaussian projection to m dimensions and normalized margin eps."""
    return float(stats.t.cdf(-eps * math.sqrt(m / (1 - eps ** 2)), df=m))


def min_m_exact(eps, beta):
    m = 1
    while exact_error(eps, m) > beta:
        m += 1
    return m


def min_m_bound(eps, beta):
    return math.ceil(2 / (eps ** 2 / 2 - eps ** 3 / 3) * math.log(4 / beta))


# ======================================================================================================
print('1. Random projections of BM25 on Cranfield')
C = siteruns.cran()
qids = sorted(C.queries, key=int)
vocab = sorted(C.postings)
tix = {t: i for i, t in enumerate(vocab)}
doc_ids = sorted(C.docs, key=int)
dix = {d: i for i, d in enumerate(doc_ids)}
V, N = len(vocab), len(doc_ids)
K1, B = 1.2, 0.75
D = np.zeros((N, V))
for t, post in C.postings.items():
    for d, c in post.items():
        D[dix[d], tix[t]] = c * (K1 + 1) / (c + K1 * (1 - B + B * C.dlen[d] / C.avgdl))
Q = np.zeros((len(qids), V))
for i, q in enumerate(qids):
    for t in C.queries[q]:                      # repeated query terms count again, as in cranexp.bm25
        if t in tix:
            Q[i, tix[t]] += math.log(1 + (N - C.df[t] + 0.5) / (C.df[t] + 0.5))
S = Q @ D.T                                     # BM25 as an inner product of two sparse vectors
# the inner product reproduces the BM25 ranking of cranexp.py (top ten of three queries)
for q in ('1', '185', '225'):
    mine = [doc_ids[j] for j in np.lexsort((np.arange(N), -S[qids.index(q)]))[:10]]
    assert mine == C.bm25(C.queries[q])[:10], q
print(f'   {N} abstracts, vocabulary V = {V:,} stems, {len(qids)} queries; inner product = cranexp.bm25 (checked)')
chk(V, f'{V:,}', 'vocabulary'); chk(N, '1,400')

i185 = qids.index('185')
order = np.lexsort((np.arange(N), -S[i185]))
d1 = order[0]
assert doc_ids[d1] == '856'


def margin(qv, a, b):
    diff = a - b
    return float(qv @ diff / (np.linalg.norm(qv) * np.linalg.norm(diff)))


print(f'   query 185: top abstract {doc_ids[d1]} with score {S[i185, d1]:.3f}')
rows185 = []
for r in (2, 10, 100):
    d2 = order[r - 1]
    eps = margin(Q[i185], D[d1], D[d2])
    rows185.append((r, doc_ids[d2], S[i185, d2], eps))
    print(f'     rank {r:3d}: abstract {doc_ids[d2]:>4s}  score {S[i185, d2]:7.3f}  normalized margin {eps:.4f}')
chk(S[i185, d1], '18.038'); chk(rows185[0][2], '16.564'); chk(rows185[0][3], '0.0294')
chk(rows185[1][2], '12.587'); chk(rows185[1][3], '0.0884'); chk(rows185[2][2], '3.820'); chk(rows185[2][3], '0.2124')
chk.text('857')

# the exact law, checked by simulation with real projection matrices on the real pair (rank 1 against rank 10)
eps10 = rows185[1][3]
qv, a, b = Q[i185], D[d1], D[order[9]]
nzc = np.flatnonzero((qv != 0) | (a != 0) | (b != 0))        # only these coordinates matter
rng = np.random.default_rng(185)
sim = {}
for m in (64, 256):
    err = 0
    trials = 20_000
    for _ in range(trials // 200):
        A = rng.standard_normal((200, m, len(nzc))) / math.sqrt(m)
        pq, pa, pb = A @ qv[nzc], A @ a[nzc], A @ b[nzc]
        err += int(((pq * pa).sum(1) <= (pq * pb).sum(1)).sum())
    sim[m] = err / trials
    se = math.sqrt(exact_error(eps10, m) * (1 - exact_error(eps10, m)) / trials)
    print(f'     m = {m:4d}: simulated error {sim[m]:.4f} ({trials:,} Gaussian matrices, seed 185), '
          f'exact t law {exact_error(eps10, m):.4f} (+-{se:.4f}), Luan bound {luan_bound(eps10, m):.3f}')
    assert abs(sim[m] - exact_error(eps10, m)) < 4 * se
chk(exact_error(eps10, 64), '0.240'); chk(sim[64], '0.239'); chk(exact_error(eps10, 256), '0.078'); chk(sim[256], '0.078')
chk(luan_bound(eps10, 64), '3.556'); chk(luan_bound(eps10, 256), '2.498')
chk(luan_bound(eps10, 2048), '0.093'); chk(exact_error(eps10, 2048) * 1e6, '30.6', 'exact error at 2048, per million')

print('   dimension needed for a pairwise error of at most 0.05:')
need = {}
for r, _, _, eps in rows185:
    need[r] = (min_m_exact(eps, 0.05), min_m_bound(eps, 0.05), math.ceil(12 / eps ** 2 * math.log(80)))
    print(f'     margin {eps:.4f} (rank {r}): exact {need[r][0]:,}; Lemma 1 {need[r][1]:,}; Corollary 1 {need[r][2]:,}')
chk(need[2][0], '3,124'); chk(need[2][1], '20,649'); chk(need[2][2], '60,730')
chk(need[10][0], '346'); chk(need[10][1], '2,383'); chk(need[10][2], '6,728')
chk(need[100][0], '60'); chk(need[100][1], '453'); chk(need[100][2], '1,166')
ratio = [need[r][1] / need[r][0] for r in need]
print(f'     Lemma 1 over exact: {min(ratio):.1f} to {max(ratio):.1f}')
chk(min(ratio), '6.6'); chk(max(ratio), '7.5')
z = stats.norm.ppf(0.95)
print(f'     large-m approximation z^2 (1 - eps^2) / eps^2 with z = {z:.3f}: {z * z:.2f} / eps^2; Lemma 1 for small eps: '
      f'{4 * math.log(80):.2f} / eps^2; Corollary 1: {12 * math.log(80):.2f} / eps^2')
chk(z * z, '2.71'); chk(4 * math.log(80), '17.53'); chk(12 * math.log(80), '52.58')

# Lemma 2 for query 185: sufficient m for recall@10 of abstract 856 with probability 0.95
margins185 = np.array([margin(Q[i185], D[d1], D[j]) for j in range(N) if j != d1])
assert (margins185 > 0).all()
for r0 in (1, 10):
    eps = float(np.sort(margins185)[r0 - 1])
    m_suff = math.ceil(2 / (eps ** 2 / 2 - eps ** 3 / 3) * math.log(4 * (N - 1 - r0 + 1) / 0.05))
    print(f'     Lemma 2, r0 = {r0}: {r0}th smallest margin {eps:.4f}, |D| = {N - 1}, sufficient m = {m_suff:,}')
    if r0 == 1:
        chk(eps, '0.0294'); chk(m_suff, '54,780')
    else:
        chk(eps, '0.0904'); chk(m_suff, '6,053')

# all 225 queries: real Gaussian projections of the real BM25 vectors, 30 seeds per m
nzq = np.flatnonzero(Q.any(axis=1))
top1 = np.array([np.lexsort((np.arange(N), -S[i]))[0] for i in nzq])
gap_margin = []
for i, t in zip(nzq, top1):
    o = np.lexsort((np.arange(N), -S[i]))
    gap_margin.append(margin(Q[i], D[o[0]], D[o[1]]))
print(f'   {len(nzq)} queries; normalized margin between BM25 ranks 1 and 2: median {np.median(gap_margin):.4f}, '
      f'quartiles {np.percentile(gap_margin, 25):.4f} to {np.percentile(gap_margin, 75):.4f}')
chk(len(nzq), '225'); chk(float(np.median(gap_margin)), '0.0219')
chk(float(np.percentile(gap_margin, 25)), '0.0086'); chk(float(np.percentile(gap_margin, 75)), '0.0538')
Ds = sparse.csr_matrix(D)
Qs = sparse.csr_matrix(Q[nzq])
MS = [32, 64, 128, 256, 384, 512, 1024, 2048, 4096]
proj = {}
for m in MS:
    at1, at10 = [], []
    for seed in SEEDS:
        A = np.random.default_rng([seed, m]).standard_normal((V, m)).astype(np.float32) / math.sqrt(m)
        P = (Qs @ A) @ (Ds @ A).T
        better = (P > P[np.arange(len(nzq)), top1][:, None]).sum(axis=1)   # documents now above BM25's first
        at1.append(float((better == 0).mean()))
        at10.append(float((better < 10).mean()))
    proj[m] = (median_iqr(at1), median_iqr(at10))
    print(f'     m = {m:5d}: BM25 top abstract still first {proj[m][0][0]:.3f} [{proj[m][0][1]:.3f}, {proj[m][0][2]:.3f}]; '
          f'in the top 10 {proj[m][1][0]:.3f} [{proj[m][1][1]:.3f}, {proj[m][1][2]:.3f}]')
OUT['projection'] = {str(m): {'at1': proj[m][0], 'at10': proj[m][1]} for m in MS}
OUT['vocabulary'] = V
OUT['margins185'] = [[eps, f'rank {r}: margin {eps:.3f}'] for r, _, _, eps in rows185]
for m, a1, a10 in ((64, '0.089', '0.300'), (384, '0.451', '0.829'), (1024, '0.624', '0.956'), (4096, '0.791', '1.000')):
    chk(proj[m][0][0], a1, f'top1 kept at m={m}'); chk(proj[m][1][0], a10, f'top10 at m={m}')
chk(proj[384][0][1], '0.436'); chk(proj[384][0][2], '0.477')

# Corollary 2 for Boolean overlap on Cranfield
LQ = max(len(set(C.queries[q])) for q in qids)
LD = max(len(set(t)) for t in C.docs.values())
L185 = len(set(C.queries['185']))
print(f'   Boolean overlap: longest query {LQ} distinct stems, query 185 has {L185}, longest abstract {LD} distinct stems; '
      f'24 L_Q L_D ln(4/0.05) = {24 * L185 * LD * math.log(80):,.0f} for query 185')
chk(L185, '4'); chk(LD, '212'); chk(24 * L185 * LD * math.log(80), '89,183')

# ======================================================================================================
print('\n2. Sphere-packing bound (Weller et al. 2026, Theorem 1): m >= ln C(n, k) / ln(1 + 1/gamma)')


def lnbinom(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def weller(n, k, gamma=0.1):
    return math.ceil(lnbinom(n, k) / math.log(1 + 1 / gamma) - 1e-9)


paper = {2: [4, 6, 8, 10, 12, 14, 16, 17, 19, 21], 10: [13, 23, 33, 42, 52, 61, 71, 81, 90, 100]}
for k, row in paper.items():
    mine = [weller(10 ** e, k) for e in range(2, 12)]
    assert mine == row, (k, mine, row)
assert [weller(10 ** e, 100) for e in range(3, 12)] == [135, 233, 329, 425, 521, 617, 713, 809, 905]
print('   their Table 1 (gamma = 0.1) reproduced for k = 2, 10 and 100')
NP = len(encode.site_passages())
for k in (2, 10, 100):
    print(f'   this site, n = {NP:,} passages, k = {k}: m >= {weller(NP, k)}')
chk(NP, '11,264'); chk(weller(NP, 2), '8'); chk(weller(NP, 10), '33'); chk(weller(NP, 100), '238')
chk(weller(10 ** 6, 10), '52'); chk(weller(10 ** 9, 100), '713')
# exact small case for the worked problem: n = 4, k = 2, gamma = 1/2
chk(Fr(math.comb(4, 2)), '6'); b42 = math.log(6) / math.log(3)
print(f'   n = 4, k = 2, gamma = 1/2: ln 6 / ln 3 = {b42:.3f}, so m >= 2')
chk(b42, '1.631')

# ======================================================================================================
print('\n3. Crowding')


def cap(c, m):
    """P(cos(q, x) > c) for x uniform on the unit sphere of R^m (Reimers and Gurevych 2021, eq. 1)."""
    return 0.5 * float(special.betainc((m - 1) / 2, 0.5, 1 - c * c))


caps = {}
for m in (32, 64, 128, 384, 768):
    caps[m] = [cap(c, m) for c in (0.3, 0.5)]
    print(f'   m = {m:4d}: P(cos > 0.3) = {caps[m][0]:.3e}   P(cos > 0.5) = {caps[m][1]:.3e}')
# check against simulation in a case large enough to see
g = np.random.default_rng(7).standard_normal((400_000, 32))
g /= np.linalg.norm(g, axis=1, keepdims=True)
simcap = float((g[:, 0] > 0.3).mean())
assert abs(simcap - caps[32][0]) < 4 * math.sqrt(caps[32][0] / 400_000), (simcap, caps[32][0])
chk(caps[32][0], '0.045'); chk(caps[32][0] * 10 ** 6, '44,920')
chk(caps[64][0] * 10 ** 6, '7,592', 'expected among a million, m=64'); chk(caps[128][0] * 10 ** 6, '276.1')
chk(caps[384][0] * 10 ** 6, '0.0009', 'expected among a million, m=384')
sv = encode.site_vectors()
Vp, passages = sv['vectors'].astype(np.float64), sv['passages']
rng = np.random.default_rng(20261117)
ia, ib = rng.integers(0, NP, 200_000), rng.integers(0, NP, 200_000)
keep = ia != ib
cosr = np.einsum('ij,ij->i', Vp[ia[keep]], Vp[ib[keep]])
mu_c, sd_c = float(cosr.mean()), float(cosr.std())
print(f'   site passage vectors (m = 384): cosine of random pairs mean {mu_c:.3f}, sd {sd_c:.3f}; '
      f'a uniform sphere would give mean 0, sd {1 / math.sqrt(384):.3f}; share above 0.3: {float((cosr > 0.3).mean()):.4f}; '
      f'above 0.5: {float((cosr > 0.5).mean()):.4f}')
chk(mu_c, '0.160'); chk(sd_c, '0.124'); chk(1 / math.sqrt(384), '0.051')
chk(float((cosr > 0.3).mean()), '0.134'); chk(float((cosr > 0.5).mean()), '0.011'); chk(float((cosr > 0.5).mean()), '0.0115')
assert round(float((cosr > 0.5).mean()) * NP, -1) == 130
OUT['random_pair_cosine'] = {'mean': mu_c, 'sd': sd_c}

# ======================================================================================================
print('\n4. Known-item queries on this site: BM25F against the dense model')
index = siteruns.site_index()
S_app = encode._app('search')
known, n_all = siteruns.known_items()
print(f'   {len(known)} of {n_all} known-item queries have their target in the snapshot of {len(encode.site_pages())} pages')
qv = encode.encode([r['query'] for r in known])
rows = []
for r, v in zip(known, qv):
    lex = siteruns.rank_of(siteruns.bm25f(index, r['query']), r['slug'])
    den = siteruns.rank_of(siteruns.dense_pages(v.astype(np.float64), Vp, passages), r['slug'])
    stems = [S_app.stem(t) for t in S_app.tokens(r['query']) if t not in S_app.STOP]
    dfs = [index.df.get(s, 0) for s in stems]
    rare = any(0 < x <= 10 for x in dfs)
    digit = bool(re.search(r'\d', r['query']))
    rows.append({'qid': r['qid'], 'query': r['query'], 'slug': r['slug'], 'lex': lex, 'den': den,
                 'rare': rare, 'digit': digit, 'mindf': min([x for x in dfs if x > 0], default=0)})


def hit(x, k=10):
    return x is not None and x <= k


def rr(x):
    return 1 / x if x else 0.0


def summarize(rs, label):
    n = len(rs)
    out = {'n': n, 'lex_s1': sum(hit(r['lex'], 1) for r in rs) / n, 'den_s1': sum(hit(r['den'], 1) for r in rs) / n,
           'lex_s10': sum(hit(r['lex']) for r in rs) / n, 'den_s10': sum(hit(r['den']) for r in rs) / n,
           'lex_mrr': fmean(rr(r['lex']) for r in rs), 'den_mrr': fmean(rr(r['den']) for r in rs)}
    print(f'   {label:34s} n = {n:3d}  BM25F: MRR {out["lex_mrr"]:.3f}  S@1 {out["lex_s1"]:.3f}  S@10 {out["lex_s10"]:.3f}   '
          f'dense: MRR {out["den_mrr"]:.3f}  S@1 {out["den_s1"]:.3f}  S@10 {out["den_s10"]:.3f}')
    return out


allk = summarize(rows, 'all known-item queries')
rare_k = summarize([r for r in rows if r['rare']], 'with a term in at most 10 pages')
common_k = summarize([r for r in rows if not r['rare']], 'without such a term')
digit_k = summarize([r for r in rows if r['digit']], 'with a digit')
cells = {'both': 0, 'lex_only': 0, 'den_only': 0, 'neither': 0}
for r in rows:
    key = ('both' if hit(r['den']) else 'lex_only') if hit(r['lex']) else ('den_only' if hit(r['den']) else 'neither')
    cells[key] += 1
print(f'   target in the top 10: {cells}')
d_mrr = siteruns.paired_boot([rr(r['den']) for r in rows], [rr(r['lex']) for r in rows])
p_mrr = siteruns.randtest([rr(r['den']) for r in rows], [rr(r['lex']) for r in rows])
print(f'   MRR, BM25F minus dense: {d_mrr[0]:.3f} [{d_mrr[1]:.3f}, {d_mrr[2]:.3f}], randomization p = {p_mrr:.4f}')
OUT['known'] = {'all': allk, 'rare': rare_k, 'common': common_k, 'digit': digit_k, 'cells': cells}
print('   BM25F first, dense outside the top 10 (largest dense ranks first):')
lex_wins = sorted([r for r in rows if hit(r['lex'], 1) and not hit(r['den'])], key=lambda r: -(r['den'] or 10 ** 6))
for r in lex_wins[:12]:
    print(f'     {r["qid"]} dense rank {r["den"]}  min df {r["mindf"]:3d}  {r["query"]}  -> {r["slug"]}')
print('   dense in the top 3, BM25F outside the top 10:')
den_wins = sorted([r for r in rows if hit(r['den'], 3) and not hit(r['lex'])], key=lambda r: r['den'])
for r in den_wins[:12]:
    print(f'     {r["qid"]} dense rank {r["den"]}  BM25F rank {r["lex"]}  {r["query"]}  -> {r["slug"]}')
print(f'   counts: BM25F first and dense outside the top 10: {len(lex_wins)}; dense top 3 and BM25F outside the top 10: {len(den_wins)}')
first = {'both': 0, 'lex_only': 0, 'den_only': 0, 'neither': 0}
for r in rows:
    key = ('both' if hit(r['den'], 1) else 'lex_only') if hit(r['lex'], 1) else ('den_only' if hit(r['den'], 1) else 'neither')
    first[key] += 1
print(f'   target at rank 1: {first}')
better = sum((r['den'] or 999) < (r['lex'] or 999) for r in rows)
worse = sum((r['den'] or 999) > (r['lex'] or 999) for r in rows)
print(f'   dense rank better than BM25F rank on {better} queries, worse on {worse}, equal on {len(rows) - better - worse}')
print('   BM25F not first, dense first:')
for r in [r for r in rows if not hit(r['lex'], 1) and hit(r['den'], 1)]:
    print(f'     {r["qid"]} BM25F rank {r["lex"]}  {r["query"]}  -> {r["slug"]}')
print('   the four known-item misses that the search evaluation classed as vocabulary mismatch (failure-analysis.md):')
for r in rows:
    if r['qid'] in ('K106', 'K107', 'K162', 'K176'):
        print(f'     {r["qid"]}: BM25F rank {r["lex"]}, dense rank {r["den"]}  -> {r["slug"]}')
nodigit = [r for r in rows if not r['digit']]
nd_k = summarize(nodigit, 'without a digit')
OUT['known'].update({'first': first, 'better': better, 'worse': worse, 'nodigit': nd_k})
OUT['known_rows'] = rows

# the 60 topical queries (pooled judgments: unjudged pages count as grade 0)
topical, qrels = encode.site_topical()
tv = sv['query_vectors'].astype(np.float64)
trow = []
for q, v in zip(topical, tv):
    j = qrels.get(q['qid'], {})
    lex = siteruns.bm25f(index, q['query'])
    den = siteruns.dense_pages(v, Vp, passages)
    trow.append({'qid': q['qid'], 'query': q['query'], 'lex': siteruns.ndcg10_site(lex, j), 'den': siteruns.ndcg10_site(den, j),
                 'jl': sum(s in j for s in lex[:10]) / 10, 'jd': sum(s in j for s in den[:10]) / 10,
                 'overlap': len(set(lex[:10]) & set(den[:10]))})
dt = siteruns.paired_boot([r['lex'] for r in trow], [r['den'] for r in trow])
print(f'   topical, dense minus BM25F nDCG@10: {dt[0]:.3f} [{dt[1]:.3f}, {dt[2]:.3f}]; dense higher on '
      f'{sum(r["den"] > r["lex"] + 1e-12 for r in trow)} queries, lower on {sum(r["den"] < r["lex"] - 1e-12 for r in trow)}')
for r in sorted(trow, key=lambda r: r['lex'] - r['den'])[:6]:
    print(f'     dense ahead: {r["qid"]} BM25F {r["lex"]:.3f} dense {r["den"]:.3f} judged {r["jd"]:.1f}  {r["query"]}')
for r in sorted(trow, key=lambda r: r['den'] - r['lex'])[:6]:
    print(f'     BM25F ahead: {r["qid"]} BM25F {r["lex"]:.3f} dense {r["den"]:.3f} judged {r["jd"]:.1f}  {r["query"]}')
full = [r for r in trow if r['jd'] >= 0.9 and r['jl'] >= 0.9]
print(f'   the {len(full)} queries whose two top tens are both at least 90% judged: BM25F {fmean(r["lex"] for r in full):.3f}, dense {fmean(r["den"] for r in full):.3f}')
print(f'   topical: nDCG@10 BM25F {fmean(r["lex"] for r in trow):.3f}, dense {fmean(r["den"] for r in trow):.3f}; '
      f'judged share of the top 10: BM25F {fmean(r["jl"] for r in trow):.3f}, dense {fmean(r["jd"] for r in trow):.3f}; '
      f'mean overlap of the two top tens {fmean(r["overlap"] for r in trow):.2f} pages')
OUT['topical'] = {'lex': fmean(r['lex'] for r in trow), 'den': fmean(r['den'] for r in trow),
                  'jl': fmean(r['jl'] for r in trow), 'jd': fmean(r['jd'] for r in trow),
                  'overlap': fmean(r['overlap'] for r in trow)}

# ======================================================================================================
print('\n5. Containing-passage test on the site\'s passages (after Luan et al. 2021, section 5)')
tok = lambda s: re.findall(r'[a-z0-9]+', s.lower())
ptoks = [tok(p['text']) for p in passages]
pv = sorted({t for ts in ptoks for t in ts})
pix = {t: i for i, t in enumerate(pv)}
plen = np.array([len(ts) for ts in ptoks], dtype=float)
indptr, indices, data = [0], [], []
for ts in ptoks:
    cnt = {}
    for t in ts:
        cnt[pix[t]] = cnt.get(pix[t], 0) + 1
    indices.extend(cnt)
    data.extend(cnt.values())
    indptr.append(len(indices))
TF = sparse.csr_matrix((np.array(data, dtype=float), indices, indptr), shape=(NP, len(pv)))
dfp = np.asarray((TF > 0).sum(axis=0)).ravel()
idf = np.log(1 + (NP - dfp + 0.5) / (dfp + 0.5))
TFc = TF.tocoo()
w = TFc.data * (K1 + 1) / (TFc.data + K1 * (1 - B + B * plen[TFc.row] / plen.mean()))
BM = sparse.csr_matrix((w * idf[TFc.col], (TFc.row, TFc.col)), shape=TF.shape).T.tocsr()   # terms x passages

m_st = encode.model()
enc_tok = m_st.tokenizer
bodies = []
for p in passages:
    prefix_len = len(p['text']) - len(p['text'].split('. ', 2 if p['heading'] else 1)[-1])
    bodies.append(prefix_len)
PER_SEED, SPAN = 400, (5, 12)
bins = [(0, 150), (150, 300), (300, 10 ** 6)]
blabel = ['under 150 words', '150 to 299 words', '300 words or more']
res_seed = []
MISS = {'n': 0, 'same_text': 0}
trunc_share = None
for seed in SEEDS:
    rng = np.random.default_rng([20261117, seed])
    picks = rng.choice(NP, PER_SEED, replace=False)
    qtexts, targets = [], []
    for pi in picks:
        text = passages[pi]['text']
        e = enc_tok(text, truncation=True, max_length=encode.MAX_LEN, return_offsets_mapping=True)
        end = max(o[1] for o in e['offset_mapping'])                   # last character the encoder reads
        words = [(mm.start(), mm.end()) for mm in re.finditer(r'\S+', text) if mm.start() >= bodies[pi] and mm.end() <= end]
        n = int(rng.integers(SPAN[0], SPAN[1] + 1))
        if len(words) < n:
            continue
        s = int(rng.integers(0, len(words) - n + 1))
        qtexts.append(text[words[s][0]:words[s + n - 1][1]])
        targets.append(int(pi))
    targets = np.array(targets)
    qvecs = encode.encode(qtexts).astype(np.float64)       # cached: 30 small files in the temp cache
    dscore = qvecs @ Vp.T
    drank = (dscore > dscore[np.arange(len(targets)), targets][:, None]).sum(axis=1) + 1
    lrank = []
    for qt, tg in zip(qtexts, targets):
        ids = [pix[t] for t in tok(qt) if t in pix]
        sc = np.asarray(BM[ids].sum(axis=0)).ravel() if ids else np.zeros(NP)
        lrank.append(int((sc > sc[tg]).sum()) + 1)
        if lrank[-1] > 1:                       # a BM25 miss: does the winning passage hold the same run of words?
            MISS['n'] += 1
            MISS['same_text'] += int(qt in passages[int(sc.argmax())]['text'])
    lrank = np.array(lrank)
    words_t = np.array([passages[t]['words'] for t in targets])
    r = {'n': len(targets)}
    for name, rk in (('dense', drank), ('bm25', lrank)):
        r[name] = {'all': (float((rk == 1).mean()), float(np.where(rk <= 10, 1 / rk, 0).mean()))}
        for (lo, hi), lab in zip(bins, blabel):
            sel = (words_t >= lo) & (words_t < hi)
            r[name][lab] = (float((rk[sel] == 1).mean()), float(np.where(rk[sel] <= 10, 1 / rk[sel], 0).mean()), int(sel.sum()))
    res_seed.append(r)
print(f'   {len(SEEDS)} seeds, {PER_SEED} passages drawn per seed, spans of {SPAN[0]} to {SPAN[1]} words from the part of the passage '
      f'the encoder reads; {NP:,} candidates; mean spans per seed {fmean(r["n"] for r in res_seed):.1f}')
print(f'   BM25 misses over all seeds: {MISS["n"]:,}; the winning passage contains the same run of words in {MISS["same_text"]:,} '
      f'({MISS["same_text"] / MISS["n"]:.3f})')
OUT['ict_bm25_misses'] = dict(MISS)
chk(MISS['n'], '2,542'); chk(MISS['same_text'], '206')
ict = {}
for name in ('bm25', 'dense'):
    for lab in ['all'] + blabel:
        r1 = median_iqr([r[name][lab][0] for r in res_seed])
        mr = median_iqr([r[name][lab][1] for r in res_seed])
        ict[(name, lab)] = (r1, mr)
        extra = '' if lab == 'all' else f'  (median {np.median([r[name][lab][2] for r in res_seed]):.0f} spans per seed)'
        print(f'     {name:5s} {lab:18s} recall@1 {r1[0]:.3f} [{r1[1]:.3f}, {r1[2]:.3f}]   MRR@10 {mr[0]:.3f} [{mr[1]:.3f}, {mr[2]:.3f}]{extra}')
OUT['ict'] = {f'{k[0]}|{k[1]}': v for k, v in ict.items()}
# how many passages does the encoder read only in part?
lens = [len(enc_tok(p['text'], truncation=False)['input_ids']) for p in passages]
trunc_share = sum(n > encode.MAX_LEN for n in lens) / NP
print(f'   passages longer than {encode.MAX_LEN} word pieces (read only in part): {sum(n > encode.MAX_LEN for n in lens):,} of {NP:,} '
      f'({trunc_share:.3f}); median length {np.median(lens):.0f} word pieces')
OUT['truncated_share'] = trunc_share

# ======================================================================================================
print('\n6. BEIR, Table 2 of Thakur et al. (2021), nDCG@10, the 18 zero-shot datasets')
BEIR = {  # dataset: BM25, DeepCT, SPARTA, docT5query, DPR, ANCE, TAS-B, GenQ, ColBERT, BM25+CE
    'TREC-COVID': (0.656, 0.406, 0.538, 0.713, 0.332, 0.654, 0.481, 0.619, 0.677, 0.757),
    'BioASQ': (0.465, 0.407, 0.351, 0.431, 0.127, 0.306, 0.383, 0.398, 0.474, 0.523),
    'NFCorpus': (0.325, 0.283, 0.301, 0.328, 0.189, 0.237, 0.319, 0.319, 0.305, 0.350),
    'NQ': (0.329, 0.188, 0.398, 0.399, 0.474, 0.446, 0.463, 0.358, 0.524, 0.533),
    'HotpotQA': (0.603, 0.503, 0.492, 0.580, 0.391, 0.456, 0.584, 0.534, 0.593, 0.707),
    'FiQA-2018': (0.236, 0.191, 0.198, 0.291, 0.112, 0.295, 0.300, 0.308, 0.317, 0.347),
    'Signal-1M (RT)': (0.330, 0.269, 0.252, 0.307, 0.155, 0.249, 0.289, 0.281, 0.274, 0.338),
    'TREC-NEWS': (0.398, 0.220, 0.258, 0.420, 0.161, 0.382, 0.377, 0.396, 0.393, 0.431),
    'Robust04': (0.408, 0.287, 0.276, 0.437, 0.252, 0.392, 0.427, 0.362, 0.391, 0.475),
    'ArguAna': (0.315, 0.309, 0.279, 0.349, 0.175, 0.415, 0.429, 0.493, 0.233, 0.311),
    'Touche-2020': (0.367, 0.156, 0.175, 0.347, 0.131, 0.240, 0.162, 0.182, 0.202, 0.271),
    'CQADupStack': (0.299, 0.268, 0.257, 0.325, 0.153, 0.296, 0.314, 0.347, 0.350, 0.370),
    'Quora': (0.789, 0.691, 0.630, 0.802, 0.248, 0.852, 0.835, 0.830, 0.854, 0.825),
    'DBPedia': (0.313, 0.177, 0.314, 0.331, 0.263, 0.281, 0.384, 0.328, 0.392, 0.409),
    'SCIDOCS': (0.158, 0.124, 0.126, 0.162, 0.077, 0.122, 0.149, 0.143, 0.145, 0.166),
    'FEVER': (0.753, 0.353, 0.596, 0.714, 0.562, 0.669, 0.700, 0.669, 0.771, 0.819),
    'Climate-FEVER': (0.213, 0.066, 0.082, 0.201, 0.148, 0.198, 0.228, 0.175, 0.184, 0.253),
    'SciFact': (0.665, 0.630, 0.582, 0.675, 0.318, 0.507, 0.643, 0.644, 0.671, 0.688),
}
COLS = ['BM25', 'DeepCT', 'SPARTA', 'docT5query', 'DPR', 'ANCE', 'TAS-B', 'GenQ', 'ColBERT', 'BM25+CE']
assert len(BEIR) == 18
wins = {}
for j, c in enumerate(COLS[1:], 1):
    above = sum(v[j] > v[0] for v in BEIR.values())
    mean_rel = fmean((v[j] - v[0]) / v[0] for v in BEIR.values())
    wins[c] = above
    print(f'   {c:11s} above BM25 on {above:2d} of 18; mean relative difference {100 * mean_rel:+.1f}%; mean nDCG@10 {fmean(v[j] for v in BEIR.values()):.3f}')
print(f'   BM25 mean nDCG@10 {fmean(v[0] for v in BEIR.values()):.3f}')
# the paper's prose counts against the table as printed in arXiv version 4
print(f"   counted from the table: BM25+CE above BM25 on {wins['BM25+CE']} (prose: 16), ColBERT {wins['ColBERT']} (prose: 9), "
      f"docT5query {wins['docT5query']} (prose: 11); TAS-B above ANCE on {sum(v[6] > v[5] for v in BEIR.values())} (prose: 14), "
      f"TAS-B above DPR on {sum(v[6] > v[4] for v in BEIR.values())} (prose: 17)")
rel = {c: 100 * fmean((v[j] - v[0]) / v[0] for v in BEIR.values()) for j, c in enumerate(COLS)}
printed = {'DeepCT': -27.9, 'SPARTA': -20.3, 'docT5query': 1.6, 'DPR': -47.7, 'ANCE': -7.4, 'TAS-B': -2.8, 'GenQ': -3.6,
           'ColBERT': 2.5, 'BM25+CE': 11.0}
print('   the last row of the table, "Avg. Performance vs. BM25", as printed, against the mean relative difference recomputed here:')
print('     ' + '; '.join(f'{c} {printed[c]:+.1f}% / {rel[c]:+.1f}%' for c in printed))
chk(wins['DPR'], '1'); chk(wins['ANCE'], '4'); chk(wins['TAS-B'], '8'); chk(wins['GenQ'], '6')
chk(fmean(v[0] for v in BEIR.values()), '0.423'); chk(fmean(v[6] for v in BEIR.values()), '0.415'); chk(fmean(v[5] for v in BEIR.values()), '0.389')
chk(fmean(v[4] for v in BEIR.values()), '0.237'); chk(fmean(v[9] for v in BEIR.values()), '0.476')
for name in ('BioASQ', 'Touche-2020', 'Quora', 'ArguAna'):
    v = BEIR[name]
    print(f'   {name}: BM25 {v[0]:.3f}, DPR {v[4]:.3f}, ANCE {v[5]:.3f}, TAS-B {v[6]:.3f}')

# ======================================================================================================
print('\n7. Worked problems')
# Problem 1: normalized margin and the exact error for a toy pair. q = (1,1,0,0), d1 = (1,1,1,0), d2 = (1,0,1,1)
q_, a_, b_ = np.array([1, 1, 0, 0.]), np.array([1, 1, 1, 0.]), np.array([1, 0, 1, 1.])
eps_t = margin(q_, a_, b_)
assert abs(eps_t - 0.5) < 1e-12
for m in (4, 16, 64):
    print(f'   toy pair, margin 1/2, m = {m:3d}: exact error {exact_error(0.5, m):.4f}, Luan bound {min(1, luan_bound(0.5, m)):.4f}')
chk(exact_error(0.5, 4), '0.156'); chk(exact_error(0.5, 16), '0.017'); chk(exact_error(0.5, 64) * 10 ** 6, '9.6', 'toy m=64 per million')
chk(luan_bound(0.5, 64), '0.278'); chk(min_m_exact(0.5, 0.05), '10'); chk(min_m_bound(0.5, 0.05), '106')
# Problem 3: a regular tetrahedron realizes every pair of four passages in three dimensions
T4 = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) / math.sqrt(3)
assert np.allclose(T4 @ T4.T, np.where(np.eye(4) == 1, 1.0, -1 / 3))
gaps = []
for i in range(4):
    for j in range(i + 1, 4):
        u = T4[i] + T4[j]
        u /= np.linalg.norm(u)
        sc = T4 @ u
        inside, outside = sc[[i, j]].min(), np.delete(sc, [i, j]).max()
        gaps.append(inside - outside)
        assert abs(inside - 1 / math.sqrt(3)) < 1e-12 and abs(outside + 1 / math.sqrt(3)) < 1e-12
print(f'   tetrahedron: all 6 pairs realized with score gap {min(gaps):.4f}, margin gamma = {min(gaps) / 2:.4f}')
# four points on a circle: only neighbouring pairs can be a top-2 set
ang = np.array([0.3, 1.4, 2.9, 4.6])
pts = np.stack([np.cos(ang), np.sin(ang)], axis=1)
seen = set()
for th in np.linspace(0, 2 * math.pi, 20_000, endpoint=False):
    sc = pts @ np.array([math.cos(th), math.sin(th)])
    seen.add(tuple(sorted(np.argsort(-sc)[:2])))
print(f'   four points on a circle: top-2 sets seen over 20,000 query directions: {sorted(seen)}')
assert seen == {(0, 1), (1, 2), (2, 3), (0, 3)}
# Problem 3: expected random false positives
for n_docs in (11_264, 10 ** 6, 10 ** 8):
    print(f'   expected uniform-random vectors with cosine above 0.5 among {n_docs:,}: m = 32: {n_docs * cap(0.5, 32):.3g}; '
          f'm = 64: {n_docs * cap(0.5, 64):.3g}; m = 128: {n_docs * cap(0.5, 128):.3g}')
chk(cap(0.5, 32) * 10 ** 6, '1,524', 'per million at 0.5, m=32'); chk(cap(0.5, 64) * 10 ** 6, '11.1')
# ---- the numbers of parts 4 and 5 as the page shows them ------------------------------------------------
for v, shown in ((allk['lex_mrr'], '0.942'), (allk['den_mrr'], '0.795'), (allk['lex_s1'], '0.905'), (allk['den_s1'], '0.705'),
                 (allk['lex_s10'], '1.000'), (allk['den_s10'], '0.950'), (d_mrr[0], '0.147'), (d_mrr[1], '0.102'), (d_mrr[2], '0.192'),
                 (rare_k['lex_s1'], '0.958'), (rare_k['den_s1'], '0.823'), (common_k['lex_s1'], '0.856'), (common_k['den_s1'], '0.596'),
                 (digit_k['den_s10'], '0.872'), (nd_k['den_s10'], '0.969'), (digit_k['n'], '39'),
                 (first['both'], '136'), (first['lex_only'], '45'), (first['den_only'], '5'), (first['neither'], '14'),
                 (better, '7'), (worse, '53'), (len(lex_wins), '8'),
                 (OUT['topical']['lex'], '0.753'), (OUT['topical']['den'], '0.626'), (100 * OUT['topical']['jl'], '97.8'),
                 (100 * OUT['topical']['jd'], '61.0'), (OUT['topical']['overlap'], '4.6'), (len(full), '12'),
                 (fmean(r['lex'] for r in full), '0.896'), (fmean(r['den'] for r in full), '0.828'),
                 (len(known), '200'), (len(topical), '60'), (100 * trunc_share, '59.7'), (float(np.median(lens)), '293'),
                 (sum(n > encode.MAX_LEN for n in lens), '6,721')):
    chk(v, shown)
by_qid = {r['qid']: r for r in rows}
for qid, den in (('K052', 55), ('K116', 26), ('K007', 25), ('K113', 22), ('K069', 16), ('K023', 14), ('K075', 12), ('K096', 12)):
    assert by_qid[qid]['lex'] == 1 and by_qid[qid]['den'] == den, qid
    chk.text(qid)
for qid, lex in (('K169', 4), ('K172', 6), ('K173', 2), ('K175', 2), ('K176', 2)):
    assert by_qid[qid]['den'] == 1 and by_qid[qid]['lex'] == lex, qid
    chk.text(qid)
assert [(by_qid[k]['den'], by_qid[k]['lex']) for k in ('K106', 'K107', 'K162', 'K176')] == [(4, 10), (3, 2), (3, 8), (1, 2)]
tq = {r['qid']: r for r in trow}
chk(tq['T56']['den'], '0.843'); chk(tq['T56']['lex'], '0.573'); chk(tq['T48']['den'], '0.782'); chk(tq['T48']['lex'], '0.529')
ICT_PAGE = {('bm25', 'all'): ('0.786 [0.773, 0.807]', '0.845 [0.837, 0.863]'),
            ('bm25', 'under 150 words'): ('0.880 [0.867, 0.897]', '0.915 [0.911, 0.931]'),
            ('bm25', '150 to 299 words'): ('0.794 [0.774, 0.803]', '0.850 [0.835, 0.861]'),
            ('bm25', '300 words or more'): ('0.699 [0.671, 0.730]', '0.778 [0.760, 0.798]'),
            ('dense', 'all'): ('0.165 [0.152, 0.170]', '0.219 [0.206, 0.229]'),
            ('dense', 'under 150 words'): ('0.215 [0.197, 0.243]', '0.279 [0.251, 0.302]'),
            ('dense', '150 to 299 words'): ('0.130 [0.109, 0.153]', '0.176 [0.164, 0.206]'),
            ('dense', '300 words or more'): ('0.133 [0.117, 0.147]', '0.197 [0.191, 0.222]')}
for key, shown in ICT_PAGE.items():
    for (med, q1, q3), s in zip(ict[key], shown):
        got = f'{half_up(med)} [{half_up(q1)}, {half_up(q3)}]'
        assert got == s or os.environ.get('DENSE_DRAFT'), (key, got, s)
        chk.text(s)
for m in (64, 128, 384, 1024, 4096):          # the projection table, cell by cell
    for (med, q1, q3) in proj[m]:
        chk.text(f'{half_up(med)} [{half_up(q1)}, {half_up(q3)}]')

# ---- values on the page that the parts above print or imply without checking (added in review) -------
# opening: recall@1 of the containing-passage test, and the projection result at 384 dimensions
chk(100 * ict[('dense', 'all')][0][0], '16.5', 'dense recall@1, percent'); chk(100 * ict[('bm25', 'all')][0][0], '79', 'BM25 recall@1, percent')
chk(100 * proj[384][0][0], '45', 'top abstract kept at m=384, percent')
# "about six and a half": Lemma 1's large-m constant over the exact law's
assert 6.4 <= 4 * math.log(80) / (z * z) <= 6.6, 4 * math.log(80) / (z * z)
# known-item MRR difference: randomization p below 0.0001 (randtest gives (b + 1) / (B + 1))
assert p_mrr < 1e-4, p_mrr
# BEIR: counts and means from the full table, and the recomputed mean relative differences
chk(wins['ColBERT'], '9'); chk(wins['BM25+CE'], '16'); chk(fmean(v[8] for v in BEIR.values()), '0.431')
chk(-rel['DPR'], '42.2'); chk(-rel['ANCE'], '7.2');  # the page prints a minus sign (U+2212)
chk(rel['TAS-B'], '0.6')
# Problem 1: q = (1, 1, 0, 0), d1 = (1, 1, 1, 0), d2 = (1, 0, 1, 1)
q1, a1v, b1v = np.array([1., 1, 0, 0]), np.array([1., 1, 1, 0]), np.array([1., 0, 1, 1])
eps_p1 = (q1 @ a1v - q1 @ b1v) / (np.linalg.norm(q1) * np.linalg.norm(a1v - b1v))
assert abs(eps_p1 - 0.5) < 1e-12
for m, shown in ((4, '-1.155'), (16, '-2.309'), (64, '-4.619')):
    chk(-eps_p1 * math.sqrt(m / (1 - eps_p1 ** 2)), shown, f'Problem 1 point at m={m}')
chk(24 * math.log(80), '105.2'); chk(48 * math.log(80), '210.3')
assert math.floor(48 * math.log(80)) + 1 == 211; chk.text('211')
# Problem 2: Corollary 2 for query 185 under the Boolean score
assert 24 * L185 * LD == 20352; chk.text('20{,}352')
chk(math.log(80), '4.382'); chk((2 * L185 * LD) ** -0.5, '0.0243')
need_p2 = z * z * (2 * L185 * LD)              # large-m form z^2 / eps^2 with eps^2 = 1 / (2 L_Q L_D)
assert round(need_p2, -2) == 4600, need_p2; chk.text('4{,}600')
# Problem 5: ANCE against BM25 on BioASQ and Quora
for name, pct, whole in (('BioASQ', '-34.2', '34'), ('Quora', '8.0', '8')):
    v = BEIR[name]
    chk(100 * (v[5] - v[0]) / v[0], pct, f'Problem 5 {name}'); chk(abs(100 * (v[5] - v[0]) / v[0]), whole)

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'limits.json').write_text(json.dumps(OUT, indent=1, sort_keys=True) + '\n', encoding='utf-8')
print(f'\nwrote data/limits.json; {time.perf_counter() - T0:.0f} s')
chk.done(SLUG)

# ---- cross-page checks: numbers computed here that other pages of the part print ------------------------------
# (appended after chk.done, so every line above prints as before). Each string is built from the unrounded values.
def _cross(slug, strings):
    text = (siteruns.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_over = sum(n > encode.MAX_LEN for n in lens)
_nq, _tc, _to = BEIR['NQ'], BEIR['Touche-2020'], BEIR['TREC-COVID']    # columns: 0 BM25, 5 ANCE
assert _to[5] < _to[0]                                                 # "ANCE from 0.654, slightly below BM25"
_n = _cross('evaluating-embedding-models', [
    f"{_over:,} of this site's {NP:,} passages, {half_up(100 * trunc_share, 1)}%, are longer than {encode.MAX_LEN}",
    f'ANCE scores {half_up(_nq[5])} in nDCG@10 on NQ, where BM25 scores {half_up(_nq[0])}, and {half_up(_tc[5])} on '
    f"Touché-2020, where BM25 scores {half_up(_tc[0])}; the table's summary row puts it {half_up(-printed['ANCE'], 1)}% below BM25",
    f'BM25 rose from {half_up(_to[0])} to', f'ANCE from {half_up(_to[5])}, slightly below BM25'])
_n += _cross('dense-passage-retrieval', [                              # the judged shares of the topical top tens
    f"So {half_up(100 * OUT['topical']['jl'], 1)}% of BM25F's top-ten results have a judgment",
    f"only {half_up(100 * OUT['topical']['jd'], 1)}% are judged"])
# pages of Neural Ranking and Hybrid Retrieval (added December 2026; one new output line)
_m = _cross('cross-encoder-reranking', [f"above BM25 on {wins['BM25+CE']} of {len(BEIR)} collections"])
_m += _cross('late-interaction-and-colbert', [f"above BM25 on {wins['ColBERT']} of {len(BEIR)} datasets"])
print(f'cross-page checks, pages of Neural Ranking and Hybrid Retrieval: {_m}')
print(f'cross-page checks passed: {_n}')
