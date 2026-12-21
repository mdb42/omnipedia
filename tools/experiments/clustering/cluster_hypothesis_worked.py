"""Checks for the article "Clustering and the Cluster Hypothesis"
(app/content/library/cluster-hypothesis.md): the numbers in its body and its worked problems.
Same documents, vectors and queries as cluster_hypothesis.py and cluster_hypothesis_more.py.

  1. The chance baseline written out: the hypergeometric distribution for query 82.
  2. Why the per-query and pooled mean similarities differ (queries with many relevant documents).
  3. Cluster pruning (Manning, Raghavan and Schuetze 2008, section 7.1.6) on Cranfield: sqrt(N) random leaders, the
     b2 nearest leaders probed, compared with exhaustive cosine ranking. 30 seeds, median and IQR.
  4. Worked problems: the one-dimensional example of Exercise 16.2, the chance that two random
     documents share a cluster, and cluster-based smoothing of a document language model.
  5. Page numbers: the nearest-neighbor mean, its chance figure and ratio, the per-query cosine ratio, two
     document titles, and the stored k sweep, query 82 table, pair-test figures and k-means medians
     (cluster_hypothesis_more.json); the pruning median against half the exhaustive precision at 10.

Runs in under a minute. Run: python cluster_hypothesis_worked.py
"""
import collections, json, math, os
import numpy as np
from cranexp import docs, queries, qrels, postings, df, N, ds

print('\n== Reference pass (Nov 2026)')

ids = sorted(docs, key=int); pos = {d: i for i, d in enumerate(ids)}
vocab = sorted(postings); vi = {t: i for i, t in enumerate(vocab)}
X = np.zeros((len(ids), len(vocab)))
for d in ids:
    for t, c in collections.Counter(docs[d]).items():
        X[pos[d], vi[t]] = (1 + math.log10(c)) * math.log10(N / df[t])
X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
S = X @ X.T
np.fill_diagonal(S, -1)
order = np.argsort(-S, axis=1, kind="stable")
n = len(ids)
assert n == 1400

relsets = {}
for q in sorted(queries, key=int):
    rel = sorted(pos[d] for d, g in qrels[q].items() if g > 0 and d in pos)
    if len(rel) >= 2:
        relsets[q] = rel
tested = sum(len(r) for r in relsets.values())
assert tested == 1606

# ---------------------------------------------------------------------------------------------
print('\n-- 1. The chance baseline (hypergeometric)')
def hyper(j, pop, good, draws):
    """P(j good ones among `draws` drawn without replacement from `pop`, of which `good` are good)."""
    return math.comb(good, j) * math.comb(pop - good, draws - j) / math.comb(pop, draws)

# the example in the body: a query with 8 relevant documents
exp8 = sum(j * hyper(j, 1399, 7, 5) for j in range(6))      # expected relevant neighbors among five, from the distribution
assert abs(exp8 - 5 * 7 / 1399) < 1e-12 and round(exp8, 3) == 0.025
# mean number of other relevant documents per tested document = chance figure for k = 1 times 1,399
mean_others = sum(len(r) * (len(r) - 1) for r in relsets.values()) / tested
assert round(mean_others, 1) == 10.2 and round(mean_others / 1399, 5) == 0.00732

# query 82: five relevant documents, so four of the other 1,399 are relevant
rel82 = relsets['82']
assert [ids[r] for r in rel82] == ['205', '676', '677', '678', '679']
pmf = [hyper(j, 1399, 4, 5) for j in range(5)]
print('query 82, P(j relevant among five random neighbors), j = 0..4:', [f'{p:.3g}' for p in pmf])
assert abs(sum(pmf) - 1) < 1e-12
prod = (1395 / 1399) * (1394 / 1398) * (1393 / 1397) * (1392 / 1396) * (1391 / 1395)
assert abs(pmf[0] - prod) < 1e-12
assert round(pmf[0], 4) == 0.9858 and round(pmf[1], 4) == 0.0142 and round(1 - pmf[0], 4) == 0.0142
assert round(100 * pmf[0], 1) == 98.6 and round(100 * (1 - pmf[0]), 1) == 1.4
assert f'{pmf[2]:.1e}' == '6.1e-05'
mean82 = sum(j * p for j, p in enumerate(pmf))
assert abs(mean82 - 5 * 4 / 1399) < 1e-12 and round(mean82, 3) == 0.014
obs82 = [sum(1 for j in order[r, :5] if j in set(rel82)) for r in rel82]
print('observed counts for 205, 676, 677, 678, 679:', obs82, ' chance: expected number of the five with none',
      round(5 * pmf[0], 2))
assert obs82 == [1, 0, 0, 1, 2] and sum(obs82) == 4 and sum(obs82) / 5 == 0.8
assert round(5 * pmf[0], 2) == 4.93
assert sum(1 for c in obs82 if c == 0) == 2 and sum(1 for c in obs82 if c > 0) == 3
# chance of at least 3 of the 5 documents having a relevant neighbor, if the five were independent
p1 = 1 - pmf[0]
p3plus = sum(math.comb(5, m) * p1 ** m * (1 - p1) ** (5 - m) for m in (3, 4, 5))
print('for scale only (treats the five documents as independent): P(3 or more of 5 have one) =', f'{p3plus:.1e}')

# all 1,606 documents: observed and chance counts with j relevant among the five nearest
hist = np.zeros(6); chance = np.zeros(6)
for q, rel in relsets.items():
    rs = set(rel)
    for r in rel:
        hist[sum(1 for j in order[r, :5] if j in rs)] += 1
        chance += np.array([hyper(j, n - 1, len(rel) - 1, 5) if j <= len(rel) - 1 else 0.0 for j in range(6)])
print('all queries, observed:', hist.astype(int).tolist(), ' chance:', np.round(chance, 1).tolist())
assert hist.astype(int).tolist() == [506, 511, 300, 162, 99, 28]
assert np.round(chance, 1).tolist()[:3] == [1548.5, 56.3, 1.2]
assert round(100 * hist[0] / tested, 1) == 31.5 and round(100 * chance[0] / tested, 1) == 96.4
assert int(hist[3:].sum()) == 289 and chance[3:].sum() < 0.02
assert round(100 * (1 - hist[0] / tested), 1) == 68.5 and round(100 * (1 - chance[0] / tested), 1) == 3.6
stored = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cluster_hypothesis_more.json')))
assert np.allclose(stored['count5']['chance'], chance) and stored['count5']['observed'] == hist.tolist()

# ---------------------------------------------------------------------------------------------
print('\n-- 2. Per-query means against pooled means')
sizes, qmeans, pooled = [], [], []
for q, rel in relsets.items():
    v = S[np.ix_(rel, rel)][np.triu_indices(len(rel), 1)]
    sizes.append(len(rel)); qmeans.append(v.mean()); pooled.extend(v.tolist())
sizes, qmeans = np.array(sizes), np.array(qmeans)
assert round(float(qmeans.mean()), 3) == 0.153 and round(float(np.mean(pooled)), 3) == 0.120
assert len(pooled) == 8220
med = np.median(sizes)
small, large = qmeans[sizes <= med], qmeans[sizes > med]
print(f'queries {len(sizes)}, median number relevant {med:.0f}; mean R-R cosine of queries at or below the median '
      f'{small.mean():.3f} ({len(small)} queries), above it {large.mean():.3f} ({len(large)} queries)')
pairs = sizes * (sizes - 1) // 2
share_large = pairs[sizes > med].sum() / pairs.sum()
print(f'share of the pooled pairs that come from the queries above the median: {share_large:.3f}')
assert len(sizes) == 219 and med == 6 and len(small) == 124 and len(large) == 95
assert round(float(small.mean()), 3) == 0.168 and round(float(large.mean()), 3) == 0.134
assert round(100 * float(share_large)) == 90

# ---------------------------------------------------------------------------------------------
print('\n-- 3. Cluster pruning on Cranfield (Manning, Raghavan and Schuetze 2008, section 7.1.6)')
qids = sorted(queries, key=int)
Q = np.zeros((len(qids), len(vocab)))
for i, q in enumerate(qids):
    for t, c in collections.Counter(t for t in queries[q] if t in vi).items():
        Q[i, vi[t]] = (1 + math.log10(c)) * math.log10(N / df[t])
Q /= np.maximum(np.linalg.norm(Q, axis=1, keepdims=True), 1e-12)
QS = Q @ X.T                                    # cosine of every query with every document
full = np.argsort(-QS, axis=1, kind="stable")[:, :10]
relq = [set(pos[d] for d, g in qrels[q].items() if g > 0 and d in pos) for q in qids]
p10_full = float(np.mean([len(set(full[i]) & relq[i]) / 10 for i in range(len(qids))]))
n_leaders = math.isqrt(n)                       # 37, the integer part of sqrt(1400) = 37.4
assert len(qids) == 225 and n_leaders == 37
np.fill_diagonal(S, 1.0)                        # a leader is its own nearest leader
B2 = (1, 2, 4, 8)
res = {b: collections.defaultdict(list) for b in B2}
for seed in range(30):
    rng = np.random.default_rng(seed)
    leaders = np.sort(rng.choice(n, n_leaders, replace=False))
    attach = S[:, leaders].argmax(1)            # each document's nearest leader (b1 = 1)
    assert (attach[leaders] == np.arange(n_leaders)).all()
    near = np.argsort(-QS[:, leaders], axis=1, kind="stable")
    for b in B2:
        ov, top1, scored, p10 = [], [], [], []
        for i in range(len(qids)):
            cand = np.flatnonzero(np.isin(attach, near[i, :b]))
            top = cand[np.argsort(-QS[i, cand], kind="stable")[:10]]
            ov.append(len(set(top) & set(full[i])) / 10)
            top1.append(full[i, 0] in set(cand))
            scored.append((n_leaders + len(cand) - b) / n)   # leaders, then followers of the probed leaders
            p10.append(len(set(top) & relq[i]) / 10)
        for k, v in (('overlap', ov), ('top1', top1), ('scored', scored), ('p10', p10)):
            res[b][k].append(float(np.mean(v)))
q3 = lambda v: [round(float(np.percentile(v, p)), 3) for p in (50, 25, 75)]
print(f'leaders {n_leaders}, 30 seeds, 225 queries; exhaustive P@10 {p10_full:.3f}')
table = {}
for b in B2:
    table[b] = {k: q3(v) for k, v in res[b].items()}
    print(f'b2={b}: share of the exhaustive top 10 found {table[b]["overlap"]}, top document found {table[b]["top1"]}, '
          f'share of collection scored {table[b]["scored"]}, P@10 {table[b]["p10"]}')
assert round(p10_full, 3) == 0.211
expected = {1: (0.245, 0.313, 0.059, 0.101), 2: (0.354, 0.427, 0.092, 0.133),
            4: (0.479, 0.558, 0.154, 0.156), 8: (0.619, 0.682, 0.270, 0.180)}
for b in B2:
    got = tuple(table[b][k][0] for k in ('overlap', 'top1', 'scored', 'p10'))
    assert got == expected[b], (b, got)
# interquartile ranges as printed in the article's table (collection scored, top 10 found, P@10)
iqr = {1: ((0.057, 0.061), (0.230, 0.255), (0.093, 0.109)), 2: ((0.089, 0.094), (0.339, 0.366), (0.124, 0.139)),
       4: ((0.150, 0.156), (0.456, 0.487), (0.150, 0.162)), 8: ((0.267, 0.280), (0.598, 0.631), (0.176, 0.184))}
for b in B2:
    got = tuple(tuple(table[b][k][1:]) for k in ('scored', 'overlap', 'p10'))
    assert got == iqr[b], (b, got)
assert table[1]['top1'] == [0.313, 0.281, 0.329]
assert round(100 * 2 * n_leaders / n, 1) == 5.3     # the estimate of section 7.1.6, 2 sqrt(N) documents

# ---------------------------------------------------------------------------------------------
print('\n-- 4. Worked problems')
# Problem 2 (Exercise 16.2): six points on a line, two clusters
A, B = [0, 1, 2], [4, 5, 9]
ca, cb = sum(A) / 3, sum(B) / 3
assert (ca, cb) == (1, 6)
# the clustering is a fixed point of k-means: every point is nearer its own centroid
assert all(abs(x - ca) < abs(x - cb) for x in A) and all(abs(x - cb) < abs(x - ca) for x in B)
qx = 3.4
assert round(abs(qx - ca), 1) == 2.4 and round(abs(qx - cb), 1) == 2.6
best_cluster = min(A, key=lambda x: abs(x - qx)); best_all = min(A + B, key=lambda x: abs(x - qx))
assert best_cluster == 2 and round(abs(qx - 2), 1) == 1.4
assert best_all == 4 and round(abs(qx - 4), 1) == 0.6
# every query strictly between 3 and 3.5 is answered wrongly; outside that interval the answer is right
for k in range(-2000, 12001):
    x = k / 1000
    if x in (3.0, 3.5):
        continue                                # ties
    cl = A if abs(x - ca) < abs(x - cb) else B
    wrong = min(cl, key=lambda p: abs(p - x)) != min(A + B, key=lambda p: (abs(p - x), p)) and \
        min(abs(p - x) for p in cl) > min(abs(p - x) for p in A + B)
    assert wrong == (3.0 < x < 3.5), x
print('Exercise 16.2: centroids', ca, cb, '; query 3.4 goes to cluster A (2.4 < 2.6), returns 2 at 1.4, nearest is 4 at 0.6')

# Problem 3: chance that two random documents share a cluster
def same(sizes_):
    m = sum(sizes_)
    return sum(s * (s - 1) for s in sizes_) / (m * (m - 1))
for K, low, obs in ((10, 0.0994, 0.126), (25, 0.0393, 0.056), (50, 0.0193, 0.030)):
    eq = same([n // K] * K)
    assert n % K == 0 and abs(eq - (n / K - 1) / (n - 1)) < 1e-15
    assert round(eq, 4) == low and obs > eq
    print(f'K={K}: equal clusters of {n // K} give {eq:.4f} = {n // K - 1}/1399; observed median {obs}')
    r = np.random.default_rng(K)                # the bound on random unequal sizes
    for _ in range(2000):
        cut = np.sort(r.choice(np.arange(1, n), K - 1, replace=False))
        sz = np.diff(np.concatenate(([0], cut, [n])))
        assert sz.sum() == n and same(sz.tolist()) >= eq - 1e-15
assert [n // K - 1 for K in (10, 25, 50)] == [139, 55, 27] and n - 1 == 1399
km_all = [stored['kmeans'][i]['allpairs'][0] for i in range(3)]
km_co = [stored['kmeans'][i]['corelevant'][0] for i in range(3)]
assert [stored['kmeans'][i]['K'] for i in range(3)] == [10, 25, 50]
assert [round(m, 3) for m in km_all] == [0.126, 0.056, 0.030] and round(km_co[0], 3) == 0.448 and round(km_co[2], 3) == 0.230
assert round(km_all[0] / km_all[2]) == 4 and round(km_co[0] / km_co[2]) == 2   # the falls quoted in the article, from the stored medians
# a lopsided example: sizes 500, 100 x 9 (sum 1400)
lop = [500] + [100] * 9
assert sum(lop) == n == 1400 and sum(s * (s - 1) for s in lop) == 338600 and n * (n - 1) == 1958600
assert round(same(lop), 3) == 0.173

# Problem 4: cluster-based smoothing (Liu and Croft, 2004, equation 5)
lam, beta = 0.7, 0.8
p_d, p_cl, p_coll = 0 / 50, 30 / 1000, 200 / 100000
assert (p_cl, p_coll) == (0.03, 0.002)
inner = beta * p_cl + (1 - beta) * p_coll
p_cbdm = lam * p_d + (1 - lam) * inner
p_jm = lam * p_d + (1 - lam) * p_coll
print(f'smoothing: cluster model {inner:.4f}, cluster-based estimate {p_cbdm:.5f}, collection-only {p_jm:.4f}, '
      f'ratio {p_cbdm / p_jm:.1f}')
assert round(inner, 4) == 0.0244 and round(p_cbdm, 5) == 0.00732 and round(p_jm, 4) == 0.0006
assert round(p_cbdm / p_jm, 1) == 12.2 and round(p_cl / p_coll) == 15
# a term the document does contain: "wing", 2 of 50 tokens; cluster 40/1000; collection 1500/100000
w_d, w_cl, w_coll = 2 / 50, 40 / 1000, 1500 / 100000
w_inner = beta * w_cl + (1 - beta) * w_coll
w_cbdm = lam * w_d + (1 - lam) * w_inner
w_jm = lam * w_d + (1 - lam) * w_coll
print(f'           wing: cluster model {w_inner:.4f}, cluster-based {w_cbdm:.4f}, collection-only {w_jm:.4f}')
assert round(w_inner, 3) == 0.035 and round(w_cbdm, 4) == 0.0385 and round(w_jm, 4) == 0.0325
assert round(w_cbdm / w_jm, 1) == 1.2
# the three weights of the mixture sum to one
assert abs(lam + (1 - lam) * beta + (1 - lam) * (1 - beta) - 1) < 1e-12
assert (round(lam, 2), round((1 - lam) * beta, 2), round((1 - lam) * (1 - beta), 2)) == (0.7, 0.24, 0.06)
# ---------------------------------------------------------------------------------------------
print('\n-- 5. Page numbers from the nearest-neighbor test, the stored runs and the pruning medians')
# the nearest-neighbor test: mean count among the five nearest, its chance figure and their ratio
mean_obs = sum(j * c for j, c in enumerate(hist)) / tested
mean_chance = sum(len(r) * 5 * (len(r) - 1) / (n - 1) for r in relsets.values()) / tested
print(f'mean relevant among five nearest {mean_obs:.4f} ({int(sum(j * c for j, c in enumerate(hist)))}/{tested}), '
      f'chance {mean_chance:.4f}, ratio {mean_obs / mean_chance:.2f}')
assert int(sum(j * c for j, c in enumerate(hist))) == 2133
assert round(mean_obs, 3) == 1.328 and round(mean_obs, 2) == 1.33
assert round(mean_chance, 4) == 0.0366 and round(mean_chance, 3) == 0.037
assert round(mean_obs / mean_chance, 1) == 36.3 and round(mean_obs / mean_chance) == 36
# per-query mean cosines: relevant-relevant against relevant-nonrelevant ("about three and a half")
rn_q = []
for q, rel in relsets.items():
    non = np.setdiff1d(np.arange(n), rel)
    rn_q.append(float(S[np.ix_(rel, non)].mean()))   # disjoint index sets, so the diagonal is never read
rr_mean_q, rn_mean_q = float(qmeans.mean()), float(np.mean(rn_q))
print(f'per-query means: R-R {rr_mean_q:.4f}, R-N {rn_mean_q:.4f}, ratio {rr_mean_q / rn_mean_q:.3f}')
assert round(rn_mean_q, 3) == 0.044 and round(rr_mean_q / rn_mean_q, 2) == 3.48
# titles of two non-relevant neighbors of query 82's relevant documents
title = {x.doc_id: ' '.join(x.title.split()) for x in ds.docs_iter()}
print('674:', title['674']); print('204:', title['204'])
assert title['674'].startswith('the shapes and lift-dependent drags on some sweptback wings')
assert title['204'].startswith('a study of the application of airfoil section data to the estimation of the high subsonic')
assert ' swept wings' in title['204']
# the k sweep (stored by cluster_hypothesis_more.py)
ks = {r['k']: r for r in stored['ksweep']}
assert [round(ks[k]['observed'], 3) for k in (1, 5, 10, 20)] == [0.382, 1.328, 2.044, 2.965]
assert [round(ks[k]['precision'], 3) for k in (1, 5, 10, 20)] == [0.382, 0.266, 0.204, 0.148]
assert [round(ks[k]['chance'], 3) for k in (1, 5, 10, 20)] == [0.007, 0.037, 0.073, 0.146]
assert [round(ks[k]['observed'] / ks[k]['chance']) for k in (1, 5, 10, 20)] == [52, 36, 28, 20]
assert [round(100 * ks[k]['any'], 1) for k in (1, 5, 10, 20)] == [38.2, 68.5, 78.6, 87.0]
assert abs(ks[5]['observed'] - mean_obs) < 1e-12 and abs(ks[5]['chance'] - mean_chance) < 1e-12
# query 82's neighbor table (stored)
ex = stored['example']
assert ex['query'] == '82'
nn82 = {t['doc']: [(d, s) for d, s, _ in t['nn']] for t in ex['trace']}
assert nn82 == {
    '205': [('1290', 0.239), ('679', 0.235), ('793', 0.229), ('204', 0.225), ('674', 0.201)],
    '676': [('783', 0.257), ('247', 0.249), ('203', 0.247), ('287', 0.209), ('674', 0.207)],
    '677': [('1280', 0.246), ('1342', 0.176), ('637', 0.167), ('204', 0.165), ('704', 0.153)],
    '678': [('247', 0.215), ('1343', 0.192), ('676', 0.187), ('794', 0.185), ('287', 0.181)],
    '679': [('674', 0.254), ('205', 0.235), ('513', 0.214), ('675', 0.195), ('676', 0.184)]}
# van Rijsbergen's pair test, pooled (stored)
sd = stored['simdist']
assert sd['rr_n'] == 8220 and round(sd['rn_n'] / 1e6, 1) == 2.2
assert (round(sd['rr_mean'], 3), round(sd['rr_median'], 3), round(sd['rn_mean'], 3), round(sd['rn_median'], 3)) == \
    (0.120, 0.105, 0.045, 0.039)
assert round(100 * sd['rr_above02'], 1) == 13.2 and round(100 * sd['rn_above02'], 1) == 0.3
rr_tail, rn_tail = sd['rr_above02'] * sd['rr_n'], sd['rn_above02'] * sd['rn_n']
print(f'pairs above 0.2: R-R {rr_tail:.0f}, R-N {rn_tail:.0f}, ratio {rn_tail / rr_tail:.2f}')
assert round(rr_tail) == 1082 and round(rn_tail) == 5929 and 5 < rn_tail / rr_tail < 6   # "several times as many"
# k-means: co-relevant and random pairs in one cluster (stored medians and IQRs, in percent)
pct = lambda v: [round(100 * x, 1) for x in v]
km = {r['K']: r for r in stored['kmeans']}
assert pct(km[10]['corelevant']) == [44.8, 42.5, 48.3] and pct(km[10]['allpairs']) == [12.6, 11.6, 13.3]
assert pct(km[25]['corelevant']) == [33.2, 31.3, 34.8] and pct(km[25]['allpairs']) == [5.6, 5.3, 6.4]
assert pct(km[50]['corelevant']) == [23.0, 22.0, 24.3] and pct(km[50]['allpairs']) == [3.0, 2.8, 3.2]
assert [round(km[K]['ratio'][0], 1) for K in (10, 25, 50)] == [3.6, 5.8, 7.7]
ncop = len({(rel[i], rel[j]) for rel in relsets.values() for i in range(len(rel)) for j in range(i + 1, len(rel))})
assert ncop == 6484
# cluster pruning with one leader probed: the median precision at 10 is about half the exhaustive value
med_p10 = float(np.median(res[1]['p10']))
print(f'b2=1: median P@10 {med_p10:.4f} against exhaustive {p10_full:.4f}, share {med_p10 / p10_full:.3f}')
assert 0.45 < med_p10 / p10_full < 0.5   # the median only; the IQR (0.093 to 0.109) straddles half

print('\nall checks passed')
