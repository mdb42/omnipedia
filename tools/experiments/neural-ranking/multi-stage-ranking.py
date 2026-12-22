"""Numbers for the library article multi-stage-ranking.

1. Ceilings. For each depth n of BM25's (and the bi-encoder's) candidate list on Cranfield: recall@n (the
   recall ceiling of any re-ranker) and the oracle nDCG@10 (the best nDCG@10 any re-ordering of the
   candidates can reach), against what the cross-encoder reaches at that depth. Monotonicity of both
   ceilings checked query by query.
2. Depth against cost: cross-encoder passes per query against nDCG@10, n = 10, 20, 30, 50, 100.
3. Three stages: BM25's top 1,000 re-ordered by the bi-encoder, its top n passed to the cross-encoder,
   against BM25's top n passed directly, at equal cross-encoder cost.
4. Keeping the first stage's score: final score alpha * minmax(BM25) + (1 - alpha) * sigma(cross-encoder).
5. This site: re-ranking depth 10 against 20 pages (both inside the judged pool), and the number of
   passages per page the cross-encoder reads, chosen by the bi-encoder (1, 2, 3, 5 or all).
6. Pairwise and listwise stages in arithmetic: duoBERT's k1(k1 - 1) inferences, the sliding window of
   listwise re-ranking (number of windows; the theorem that one back-to-front pass with a perfect window
   ranker returns the true top w - s, checked by simulation with seeds 0..29).
7. Worked problems.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe); cross-encoder
scores come from xenc.py's cache (filled by cross-encoder-reranking.py and by this script's own pairs).
Deterministic apart from the seeded simulation and randomization tests. NR_DRAFT=1 reports mismatches with
the page instead of failing. Writes data/multi-stage-ranking.json.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import itertools  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr_common as nr  # noqa: E402
import xenc  # noqa: E402

SLUG = 'multi-stage-ranking'
chk = nr.Checks()
OUT = {}
R = {}
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title} ==', flush=True)


def gain(g):
    return 5 - g if g > 0 else 0


def oracle_ndcg(cands, judged, k=10):
    """Best nDCG@k over all orderings of the candidate set: sort it by gain (proved on the page)."""
    best = sorted(cands, key=lambda d: -gain(judged.get(d, 0)))
    return nr.ndcg_cran(best, judged, k)


C = nr.cran()
qids = nr.CRAN['qids']
J = nr.CRAN['judged']
DEPTHS = [10, 20, 30, 50, 100]

# =========================================================================================================
show('1-2. Ceilings and depth on Cranfield')
table = {}
per = {}
for first in ('bm25', 'dense'):
    for n in DEPTHS:
        rec, orc, ce, base = [], [], [], []
        for q in qids:
            full = nr.bm25_run(q) if first == 'bm25' else nr.dense_run(q)
            cand = full[:n]
            s = nr.cran_ce(q, cand)
            rr = nr.rerank(cand, s) + full[n:]
            rec.append(nr.recall_cran(full, J[q], n))
            orc.append(oracle_ndcg(cand, J[q]))
            ce.append(nr.ndcg_cran(rr, J[q], 10))
            base.append(nr.ndcg_cran(full, J[q], 10))
        table[(first, n)] = {'recall_n': nr.fmean(rec), 'oracle': nr.fmean(orc), 'ce': nr.fmean(ce), 'base': nr.fmean(base)}
        per[(first, n)] = {'recall_n': rec, 'oracle': orc, 'ce': ce, 'base': base}
        print(f'{first:5s} n={n:3d}: recall@n {nr.fmean(rec):.3f}  oracle nDCG@10 {nr.fmean(orc):.3f}  '
              f'CE nDCG@10 {nr.fmean(ce):.3f}  (first stage {nr.fmean(base):.3f})')
    # Proposition 2 on every query: no re-ranked run exceeds its oracle
    for n in DEPTHS:
        assert all(c <= o + 1e-12 for c, o in zip(per[(first, n)]['ce'], per[(first, n)]['oracle']))
        assert all(b <= o + 1e-12 for b, o in zip(per[(first, n)]['base'], per[(first, n)]['oracle']))
    # monotonicity of ceilings, query by query
    for a, b in zip(DEPTHS, DEPTHS[1:]):
        assert all(x <= y + 1e-12 for x, y in zip(per[(first, a)]['oracle'], per[(first, b)]['oracle']))
        assert all(x <= y + 1e-12 for x, y in zip(per[(first, a)]['recall_n'], per[(first, b)]['recall_n']))
        # the achieved value need not be monotone: count queries where it fell
        fell = sum(1 for x, y in zip(per[(first, a)]['ce'], per[(first, b)]['ce']) if y < x - 1e-12)
        rose = sum(1 for x, y in zip(per[(first, a)]['ce'], per[(first, b)]['ce']) if y > x + 1e-12)
        R[f'{first}_fell_{a}_{b}'] = fell
        R[f'{first}_rose_{a}_{b}'] = rose
        print(f'   {first} {a}->{b}: CE nDCG@10 fell on {fell} queries, rose on {rose}')
for (first, n), v in table.items():
    for k, x in v.items():
        R[f'{first}_{n}_{k}'] = x
# paired tests: depth 20 vs 50 vs 100 for BM25 -> CE
for a, b in ((20, 50), (50, 100), (10, 50)):
    t = nr.paired_t(per[('bm25', a)]['ce'], per[('bm25', b)]['ce'])
    t['p_rand'] = nr.randtest(per[('bm25', a)]['ce'], per[('bm25', b)]['ce'])
    R[f't_depth_{a}_{b}'] = t
    print(f'BM25->CE depth {b} - {a}: {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')
# the gap between the ceiling and what was reached
for n in DEPTHS:
    R[f'gap_{n}'] = table[('bm25', n)]['oracle'] - table[('bm25', n)]['ce']
# queries with no relevant abstract in the candidates
for n in (10, 50, 100):
    R[f'zero_rel_{n}'] = sum(1 for x in per[('bm25', n)]['recall_n'] if x == 0)
    print(f'queries with no relevant abstract in BM25 top {n}: {R[f"zero_rel_{n}"]}')
OUT['depth'] = {f'{a}_{n}': v for (a, n), v in table.items()}

# query 185 at each depth
for n in DEPTHS:
    i = qids.index('185')
    R[f'q185_{n}'] = (per[('bm25', n)]['recall_n'][i], per[('bm25', n)]['oracle'][i], per[('bm25', n)]['ce'][i])
    print('185', n, R[f'q185_{n}'])

# =========================================================================================================
# bi-encoder candidates against BM25 candidates, both re-ranked, at each depth (review finding 12)
for n in DEPTHS:
    tt_ = nr.paired_t(per[('bm25', n)]['ce'], per[('dense', n)]['ce'])
    R[f't_first_{n}'] = tt_
    print(f'dense candidates - BM25 candidates, re-ranked, depth {n}: {tt_["mean"]:+.4f} p {tt_["p"]:.4f}')
show('3. Three stages: BM25 1000 -> bi-encoder -> cross-encoder')
three = {}
for n in (20, 50):
    vals, direct = [], []
    for q in qids:
        b = nr.bm25_run(q)[:1000]
        cos = {d: nr.dense_cos(q, d) for d in b}
        mid = nr.rerank(b, cos)
        cand = mid[:n]
        s = nr.cran_ce(q, cand)
        vals.append(nr.ndcg_cran(nr.rerank(cand, s) + mid[n:], J[q], 10))
        direct.append(per[('bm25', n)]['ce'][qids.index(q)])
    three[n] = vals
    R[f'three_{n}'] = nr.fmean(vals)
    R[f'three_rec_{n}'] = nr.fmean(nr.recall_cran(nr.rerank(nr.bm25_run(q)[:1000], {d: nr.dense_cos(q, d) for d in nr.bm25_run(q)[:1000]}), J[q], n) for q in qids)
    t = nr.paired_t(direct, vals)
    t['p_rand'] = nr.randtest(direct, vals)
    R[f't_three_{n}'] = t
    print(f'n={n}: three-stage {R[f"three_{n}"]:.4f} (recall@{n} of the middle stage {R[f"three_rec_{n}"]:.3f}) vs two-stage '
          f'{nr.fmean(direct):.4f}; diff {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f}')

# =========================================================================================================
show('4. Keeping the first stage score (depth 50)')
alphas = [Fr(i, 10) for i in range(11)]


def bm25_scores(q):
    """BM25 scores of every abstract sharing a term with query q, by cranexp's formula (k1 1.2, b 0.75)."""
    C_ = nr.cran()
    k1, b = 1.2, 0.75
    sc = {}
    for t in C_.queries[q]:
        if t not in C_.postings:
            continue
        idf = math.log(1 + (C_.N - C_.df[t] + 0.5) / (C_.df[t] + 0.5))
        for d, c in C_.postings[t].items():
            sc[d] = sc.get(d, 0.0) + idf * c * (k1 + 1) / (c + k1 * (1 - b + b * C_.dlen[d] / C_.avgdl))
    return sc


interp = {}
for a in alphas:
    vals = []
    for q in qids:
        full = nr.bm25_run(q)
        cand = full[:50]
        bs = bm25_scores(q)
        lo, hi = min(bs[d] for d in cand), max(bs[d] for d in cand)
        s = nr.cran_ce(q, cand)
        fin = {d: float(a) * ((bs[d] - lo) / (hi - lo) if hi > lo else 0.0) + (1 - float(a)) * float(xenc.sigma(s[d])) for d in cand}
        vals.append(nr.ndcg_cran(nr.rerank(cand, fin) + full[50:], J[q], 10))
    interp[a] = vals
    print(f'alpha {float(a):.1f}: nDCG@10 {nr.fmean(vals):.4f}')
    R[f'interp_{int(a * 10)}'] = nr.fmean(vals)
best_a = max(alphas, key=lambda a: nr.fmean(interp[a]))
R['interp_best_alpha'] = best_a
t = nr.paired_t(interp[Fr(0)], interp[best_a])
t['p_rand'] = nr.randtest(interp[Fr(0)], interp[best_a])
R['t_interp_best'] = t
print('best alpha', best_a, t)
# on the development / test split of Comparing Ranking Models (choose alpha on development queries, report on test)
dev, test = nr.siteruns.cran_split()
ix = {q: i for i, q in enumerate(qids)}
a_dev = max(alphas, key=lambda a: nr.fmean(interp[a][ix[q]] for q in dev))
R['interp_alpha_dev'] = a_dev
R['interp_test_at_dev'] = nr.fmean(interp[a_dev][ix[q]] for q in test)
R['interp_test_ce'] = nr.fmean(interp[Fr(0)][ix[q]] for q in test)
R['interp_test_bm25'] = nr.fmean(per[('bm25', 50)]['base'][ix[q]] for q in test)
tt = nr.paired_t([interp[Fr(0)][ix[q]] for q in test], [interp[a_dev][ix[q]] for q in test])
tt['p_rand'] = nr.randtest([interp[Fr(0)][ix[q]] for q in test], [interp[a_dev][ix[q]] for q in test])
R['t_interp_test'] = tt
print('alpha chosen on dev', a_dev, 'test: interp', R['interp_test_at_dev'], 'CE alone', R['interp_test_ce'], 'BM25', R['interp_test_bm25'], tt)

# =========================================================================================================
show('5. This site: depth and passages per page')
S = nr.site()
sv = nr.encode.site_vectors()
pid_row = {p['pid']: i for i, p in enumerate(sv['passages'])}
Vp = sv['vectors'].astype(np.float64)
QV = {q['qid']: v.astype(np.float64) for q, v in zip(sv['queries'], sv['query_vectors'])}
site_res = {}
PP = [1, 2, 3, 5, None]
for depth in (10, 20):
    for pp in PP:
        vals, pairs_used = [], 0
        for q in S['topical']:
            judged = S['qrels'].get(q['qid'], {})
            slugs = nr.bm25f(q['query'], depth)
            sc = nr.site_ce(q['query'], slugs)
            page_score = {}
            for s in slugs:
                ps = S['by_slug'].get(s, [])
                if pp is None:
                    chosen = list(range(len(ps)))
                else:
                    cos = [float(Vp[pid_row[p['pid']]] @ QV[q['qid']]) for p in ps]
                    chosen = sorted(range(len(ps)), key=lambda i: (-cos[i], i))[:pp]
                pairs_used += len(chosen)
                page_score[s] = max((sc[s][i] for i in chosen), default=-1e9)
            vals.append(nr.ndcg10_site(nr.rerank(slugs, page_score), judged))
        site_res[(depth, pp)] = vals
        R[f'site_{depth}_{pp}'] = nr.fmean(vals)
        R[f'site_pairs_{depth}_{pp}'] = pairs_used
        print(f'depth {depth} passages/page {pp}: nDCG@10 {nr.fmean(vals):.4f}, pairs {pairs_used:,}')
base = [nr.ndcg10_site(nr.bm25f(q['query'], 20), S['qrels'].get(q['qid'], {})) for q in S['topical']]
R['site_bm25f'] = nr.fmean(base)
# oracle at each depth (best re-ordering of the judged pages among the candidates, gain 2^g - 1)
for depth in (10, 20):
    orc = []
    for q in S['topical']:
        judged = S['qrels'].get(q['qid'], {})
        slugs = nr.bm25f(q['query'], depth)
        orc.append(nr.ndcg10_site(sorted(slugs, key=lambda s: -judged.get(s, 0.0)), judged))
    R[f'site_oracle_{depth}'] = nr.fmean(orc)
    print('site oracle at depth', depth, R[f'site_oracle_{depth}'])
for a, b in (((10, None), (20, None)), ((20, 3), (20, None)), ((20, 1), (20, None))):
    t = nr.paired_t(site_res[a], site_res[b])
    t['p_rand'] = nr.randtest(site_res[a], site_res[b])
    R[f't_site_{a}_{b}'] = t
    print(f'site {b} - {a}: {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')

# =========================================================================================================
show('6. Pairwise and listwise stages')
R['duo_50'] = 50 * 49
R['duo_20'] = 20 * 19
R['duo_total_1000_50'] = 1000 + 50 * 49
R['duo_total_1000_20'] = 1000 + 20 * 19
R['duo_increase_20'] = Fr(20 * 19, 1000)


def windows(M, w, s):
    """Number of windows of one back-to-front pass over M candidates: start positions M - w, M - w - s, ...,
    down to 0 (the last window is clipped at the top of the list)."""
    if M <= w:
        return 1
    return math.ceil((M - w) / s) + 1


R['win_100_20_10'] = windows(100, 20, 10)
R['win_items_100_20_10'] = windows(100, 20, 10) * 20
R['readings_per_passage'] = Fr(R['win_items_100_20_10'], 100)


def sliding_pass(order, true_rank, w, s):
    """One back-to-front pass; each window sorted perfectly by true_rank (lower is better)."""
    order = list(order)
    M = len(order)
    start = max(M - w, 0)
    while True:
        win = order[start:start + w]
        order[start:start + w] = sorted(win, key=lambda d: true_rank[d])
        if start == 0:
            break
        start = max(start - s, 0)
    return order


sim = []
for seed in range(30):
    rng = random.Random(seed)
    M, w, s = 100, 20, 10
    items = list(range(M))
    true_rank = {d: d for d in items}          # item d is the (d+1)-th best
    order = items[:]
    rng.shuffle(order)
    out = sliding_pass(order, true_rank, w, s)
    exact_top = sum(1 for i in range(M) if out[i] == i and all(out[j] == j for j in range(i + 1)))
    assert out[:w - s] == list(range(w - s)), (seed, out[:w - s])
    sim.append(exact_top)
R['sim_exact_prefix_median'] = float(np.median(sim))
R['sim_exact_prefix_min'] = min(sim)
print('windows for M=100, w=20, s=10:', R['win_100_20_10'], '; exact prefix after one pass: median', R['sim_exact_prefix_median'], 'min', min(sim))
# the bound is tight: a construction where item w - s + 1 (rank 11) does not reach position 11
# (it ends where it started when it lies in the first window and better items ...). Search small cases.
tight = None
rng = random.Random(0)
for trial in range(20000):
    M, w, s = 12, 4, 2
    order = list(range(M))
    rng.shuffle(order)
    out = sliding_pass(order, {d: d for d in range(M)}, w, s)
    assert out[:w - s] == list(range(w - s))
    if out[w - s] != w - s and tight is None:
        tight = (order, out)
R['tight_example'] = tight
print('a case where the next item is not in place:', tight)

# =========================================================================================================
show('7. Worked problems')
# Problem 2: the oracle for query 185 at depth 10, by hand
b10 = nr.bm25_run('185')[:10]
g10 = [gain(J['185'].get(d, 0)) for d in b10]
gs = sorted(g10, reverse=True)
dcg_or = math.fsum(g / math.log2(r + 1) for r, g in enumerate(gs, 1))
ideal = sorted((gain(g) for g in J['185'].values()), reverse=True)[:10]
idcg = math.fsum(g / math.log2(r + 1) for r, g in enumerate(ideal, 1))
R['p2_gains'], R['p2_sorted'], R['p2_dcg'], R['p2_ideal'], R['p2_idcg'] = g10, gs, dcg_or, ideal, idcg
R['p2_terms'] = [g / math.log2(r + 1) for r, g in enumerate(gs, 1)]
assert abs(dcg_or / idcg - R['q185_10'][1]) < 1e-12
print('P2 gains', g10, 'sorted', gs, 'DCG', dcg_or, 'ideal', ideal, 'IDCG', idcg, 'oracle', dcg_or / idcg)
# Problem 3: duoBERT's inference counts at k0 = 1000
R['p3_duo'] = {k1: 1000 + k1 * (k1 - 1) for k1 in (10, 20, 30, 40, 50)}
print('P3', R['p3_duo'])
# Problem 4: windows and guarantees
R['p4'] = {(w, s): (windows(100, w, s), windows(100, w, s) * w, w - s) for (w, s) in ((20, 10), (20, 5), (20, 15), (40, 20))}
print('P4 (windows, readings, guaranteed top)', R['p4'])
# a small explicit case where position t + 1 is wrong after one pass: smallest M with w = 4, s = 2
small = None
for M in range(5, 9):
    for perm in itertools.permutations(range(M)):
        out = sliding_pass(list(perm), {d: d for d in range(M)}, 4, 2)
        if out[2] != 2:
            small = (M, list(perm), out)
            break
    if small:
        break
R['p4_small'] = small
print('P4 smallest case', small)

print(f'\n{time.perf_counter() - T0:.0f} s')


def jsonable(x):
    if isinstance(x, Fr):
        return float(x)
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x


OUT['values'] = jsonable(R)
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(OUT, indent=0), encoding='utf-8')

assert nr.pinned_pool_rankers() == {'baseline': 1200}
CHECKS = []   # the table values, written out so that each is compared with the string the page shows
TABLE = {
    ('bm25', 10): ('0.397', '0.522', '0.378'), ('bm25', 20): ('0.503', '0.630', '0.384'), ('bm25', 30): ('0.564', '0.688', '0.384'),
    ('bm25', 50): ('0.642', '0.756', '0.383'), ('bm25', 100): ('0.737', '0.832', '0.384'),
    ('dense', 10): ('0.416', '0.541', '0.390'), ('dense', 20): ('0.530', '0.648', '0.399'), ('dense', 30): ('0.604', '0.716', '0.396'),
    ('dense', 50): ('0.686', '0.788', '0.396'), ('dense', 100): ('0.772', '0.847', '0.391'),
}
for (first, n), shown in TABLE.items():
    for key, s in zip(('recall_n', 'oracle', 'ce'), shown):
        CHECKS.append((R[f'{first}_{n}_{key}'], s, f'{first} {n} {key}'))
t20_50, t50_100, t10_50 = R['t_depth_20_50'], R['t_depth_50_100'], R['t_depth_10_50']
t3_20, t3_50 = R['t_three_20'], R['t_three_50']
ti, tt = R['t_interp_best'], R['t_interp_test']
s10_20, s3_all, s1_all = R['t_site_(10, None)_(20, None)'], R['t_site_(20, 3)_(20, None)'], R['t_site_(20, 1)_(20, None)']
PM = nr.pool_membership(20)
assert PM['pairs'] == 1200 and PM['in_pool_unjudged'] == 1 and PM['judged_outside_pool'] == 0 and PM['pool_size'] == 1200
# Holm's correction over the five depth tests
ps = sorted((R[f't_first_{n}']['p'], n) for n in DEPTHS)
holm_ok, still = [], True
for i, (pv, n) in enumerate(ps):
    still = still and pv * (len(ps) - i) < 0.05
    if still:
        holm_ok.append(n)
assert holm_ok == [50], holm_ok
diffs = [R[f't_first_{n}']['mean'] for n in DEPTHS]
assert all(x > 0 for x in diffs)
assert all(R[f't_first_{n}']['p'] < 0.05 for n in (20, 30, 50, 100)) and R['t_first_10']['p'] > 0.05
CHECKS += [
    (min(diffs), '0.007', 'smallest dense-minus-BM25 gain'), (max(diffs), '0.015', 'largest'),
    (min(R[f't_first_{n}']['p'] for n in (20, 30, 50, 100)), '0.009', ''), (max(R[f't_first_{n}']['p'] for n in (20, 30, 50, 100)), '0.037', ''),
    (R['t_first_10']['p'], '0.24', ''), (R['readings_per_passage'], '1.8', ''),
    (PM['judged'], '1,151', 'pairs judged at c057efe'), (PM['pairs'] - PM['judged'], '49', 'pairs without judgment'),
    (PM['not_in_pool'], '48', 'pairs outside the 13 November pool'), (nr.skim_kappa(), '0.85', 'kappa read from judgment-sets.tsv'),
    (R['bm25_50_base'], '0.368', 'BM25 alone'), (R['dense_50_base'], '0.382', 'dense alone'),
    (t20_50['mean'], '-0.001', ''), (t20_50['t'], '-0.17', ''), (t20_50['p'], '0.87', ''),
    (t50_100['mean'], '0.001', ''), (t50_100['p'], '0.77', ''), (t10_50['mean'], '0.005', ''), (t10_50['p'], '0.43', ''),
    (R['bm25_fell_10_20'], '85', ''), (R['bm25_rose_10_20'], '54', ''), (R['bm25_fell_50_100'], '20', ''), (R['bm25_rose_50_100'], '7', ''),
    (R['q185_10'][2], '0.815', ''), (R['q185_20'][2], '0.759', ''), (R['q185_20'][1], '1', ''),
    (R['zero_rel_100'], '7', ''),
    (R['three_20'], '0.400', ''), (t3_20['mean'], '0.016', ''), (t3_20['t'], '2.31', ''), (t3_20['p'], '0.022', ''), (t3_20['p_rand'], '0.020', ''),
    (R['three_rec_20'], '0.532', ''), (R['three_50'], '0.395', ''), (t3_50['p'], '0.011', ''), (R['three_rec_50'], '0.681', ''),
    (R['interp_0'], '0.383', ''), (R['interp_1'], '0.392', ''), (R['interp_2'], '0.392', ''), (R['interp_3'], '0.390', ''),
    (R['interp_5'], '0.388', ''), (R['interp_7'], '0.386', ''), (R['interp_9'], '0.374', ''), (R['interp_10'], '0.368', ''),
    (ti['mean'], '0.009', ''), (ti['t'], '1.64', ''), (ti['p'], '0.10', ''), (R['interp_best_alpha'], '0.2', ''),
    (R['interp_alpha_dev'], '0.2', ''), (tt['mean'], '0.008', ''), (tt['p'], '0.26', ''),
    (R['site_oracle_20'], '0.994', ''), (R['site_oracle_10'], '0.862', ''),
    (R['site_10_1'], '0.729', ''), (R['site_10_3'], '0.752', ''), (R['site_10_None'], '0.755', ''),
    (R['site_20_1'], '0.735', ''), (R['site_20_2'], '0.772', ''), (R['site_20_3'], '0.778', ''), (R['site_20_5'], '0.778', ''), (R['site_20_None'], '0.783', ''),
    (R['site_pairs_10_1'], '600', ''), (R['site_pairs_10_3'], '1,800', ''), (R['site_pairs_10_None'], '11,835', ''),
    (R['site_pairs_20_1'], '1,200', ''), (R['site_pairs_20_2'], '2,400', ''), (R['site_pairs_20_3'], '3,600', ''),
    (R['site_pairs_20_5'], '5,994', ''), (R['site_pairs_20_None'], '23,851', ''), (R['site_bm25f'], '0.753', ''),
    (s10_20['mean'], '0.027', ''), (s10_20['t'], '2.09', ''), (s10_20['p'], '0.041', ''), (s10_20['wins'], '39', ''), (s10_20['losses'], '18', ''),
    (100 * Fr(R['site_pairs_20_3'], R['site_pairs_20_None']), '15', 'percent of passes'),
    (s3_all['mean'], '0.005', ''), (s3_all['p'], '0.49', ''), (s1_all['mean'], '0.048', ''), (s1_all['t'], '3.29', ''), (s1_all['p'], '0.002', ''),
    (R['duo_increase_20'] * 100, '38', ''), (R['win_100_20_10'], '9', ''), (R['win_items_100_20_10'], '180', ''),
    (R['p2_dcg'], '9.171', ''), (R['p2_idcg'], '10.121', ''), (R['p2_dcg'] / R['p2_idcg'], '0.906', ''),
    (R['p2_terms'][1], '1.893', ''), (R['p2_terms'][3], '1.292', ''), (R['p2_terms'][4], '0.774', ''), (R['p2_terms'][5], '0.712', ''),
    (R['p4'][(20, 5)][0], '17', ''), (R['p4'][(20, 5)][1], '340', ''), (R['p4'][(20, 15)][0], '7', ''), (R['p4'][(20, 15)][1], '140', ''),
]
assert R['p2_gains'] == [2, 3, 3, 0, 3, 2, 0, 0, 3, 0] and R['p2_sorted'] == [3, 3, 3, 3, 2, 2, 0, 0, 0, 0]
assert 0.4 < R['bm25_100_ce'] / R['bm25_100_oracle'] < 0.55   # 'about half'
assert R['p3_duo'] == {10: 1090, 20: 1380, 30: 1870, 40: 2560, 50: 3450}
assert R['p4_small'] == (6, [3, 4, 0, 1, 2, 5], [0, 1, 3, 4, 2, 5])
assert R['q185_10'][0] == Fr(6, 9) or abs(R['q185_10'][0] - 6 / 9) < 1e-12
assert all(R[f'dense_{n}_ce'] > R[f'bm25_{n}_ce'] for n in DEPTHS)
# Added in the fix round (append only): values the page states that were printed or derived but not checked.
ratio_100 = R['bm25_100_ce'] / R['bm25_100_oracle']
assert ratio_100 < 0.5, ratio_100                     # closing: 'less than half of the oracle at depth 100'
assert 1 / ratio_100 > 2                              # body: 'more than twice what this one reached'
assert R['p3_duo'][50] - 1000 == 2450 and Fr(R['p3_duo'][50] - 1000, 1000) == Fr(245, 100)   # Problem 3: 245 percent
assert R['p3_duo'][50] / 1000 > 3                     # duoBERT: total 'more than three times' monoBERT's 1,000
i185 = qids.index('185')
p1_terms = [1 / math.log2(r) for r in (8, 9, 10)]     # Problem 2: the three gain-1 terms of the ideal DCG
print('fix round: oracle share at depth 100', ratio_100, '; duoBERT k1=50 increase', (R['p3_duo'][50] - 1000) / 1000,
      '; P1 recall@5 ceiling', 5 / 9, '; P2 ideal terms', p1_terms, '; q185 BM25 nDCG@10', per[('bm25', 10)]['base'][i185])
CHECKS += [
    (Fr(6, 9), '0.667', 'P1 recall@10'), (Fr(5, 9), '0.556', 'P1 recall@5 ceiling'),
    (p1_terms[0], '0.333', 'P2'), (p1_terms[1], '0.315', 'P2'), (p1_terms[2], '0.301', 'P2'),
    (100 * Fr(R['p3_duo'][50] - 1000, 1000), '245', 'P3 percent'),
    (per[('bm25', 10)]['base'][i185], '0.807', 'q185 BM25 nDCG@10'),
]
assert abs(math.fsum(p1_terms) - (R['p2_idcg'] - R['p2_dcg'])) < 1e-12   # ideal = oracle's six terms + these three
for value, shown, what in CHECKS:
    chk(value, shown, what)
# ---- cross-page checks (appended; one new output line): numbers computed here that another page prints ------
def _cross(slug, strings):
    text = (nr.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_n = _cross('cross-encoder-reranking', [f"({nr.half_up(R['site_10_3'])} against {nr.half_up(R['site_10_None'])})"])
print(f'cross-page checks passed: {_n}')
chk.done(SLUG)
