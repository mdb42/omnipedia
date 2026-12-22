"""Experiments and page checks for the library article nearest-neighbor-search-in-high-dimensions.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, plus
the dense experiments' encoder cache for the two small sets (tools/experiments/dense/encode.py). Data: the
shared GloVe set of the vector search articles through vecdata.py (399,000 unit vectors, 100 dimensions, 1,000 queries, exact truth).

Parts (each prints its results; the slow ones are saved to data/<slug>.json):

  example   The running query "neighborhood": its ten nearest words and distances.
  scan      The exact scan: arithmetic per query and wall-clock time on this machine (GloVe, the
            site's passages, Cranfield).
  kdtree    kdtree.py (Friedman, Bentley and Finkel's optimized k-d tree, exact search, k = 10):
            share of the vectors whose distance is computed, on uniform data in the unit cube
            (N = 20,000, 100 queries, m = 2..32, 30 seeds) and on GloVe (first 100 queries) and the
            site's passages; then the same tree stopped after a fixed number of leaves on GloVe
            (recall@10 and the distance ratio of what it returns).
  contrast  Distance concentration: DMAX/DMIN and the median distance over DMIN for uniform data in
            the unit cube as m grows (N = 10,000, 100 queries, 30 seeds); the variance of the squared
            distance against 7m/180; the Chebyshev bound of the page; then GloVe and the site's
            passages against uniform data and random unit vectors of the same N and m.
  jl        Johnson-Lindenstrauss: the tail bounds of the lemma against simulation; the dimension
            the theorem asks for; a set of 1,000 points in 5,000 dimensions projected to the
            theorem's dimension and below it (30 seeds); GloVe projected to fewer dimensions
            (recall@10 of an exact search in the projection, with and without re-ranking, 30 seeds).
  checks    Every number on the page.

Run:  .venv python tools/experiments/vectors/nearest-neighbor-search-in-high-dimensions.py
      ... --reuse   (read the slow parts from the JSON; the page checks still run)
"""
import vecdata  # noqa: I001  (first: caps BLAS threads before NumPy loads)

import json
import math
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

import kdtree
import vsx
from vsx import med_iqr

T0 = time.time()
SLUG = 'nearest-neighbor-search-in-high-dimensions'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / f'{SLUG}.json'
REUSE = '--reuse' in sys.argv
SEEDS = list(vsx.SEEDS)
ck = vsx.Checker(SLUG)
chk = ck.chk
R = json.loads(OUT.read_text(encoding='utf-8')) if (REUSE and OUT.exists()) else {}


def save():
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(R, separators=(',', ':')), encoding='utf-8', newline='\n')


def fr(x):
    """A float as the exact Fraction it holds (so that medians over seeds are exact)."""
    return Fr(float(x))


def mi(values):
    m_, a, b = med_iqr([fr(v) for v in values])
    return float(m_), float(a), float(b)


ds = vecdata.dataset()
N, M = ds.base.shape
NQ = len(ds.queries)
small = vsx.small_sets()
print(f'{ds.name}: N = {N:,}, m = {M}, {NQ} queries; small sets from {small["model"]}')

# ---- example ----------------------------------------------------------------------------------------
QW = 'neighborhood'
qi = ds.query_words.index(QW)
ex_ids = ds.gt_ids[qi, :10]
ex_words = [ds.base_words[i] for i in ex_ids]
ex_dist = ds.gt_dist[qi, :10]
print(f'\nexample query "{QW}" (query {qi}); nearest words and Euclidean distances:')
print('  ' + ', '.join(f'{w} {d:.3f}' for w, d in zip(ex_words, ex_dist)))
dq = np.sqrt(np.maximum(2 - 2 * (ds.base.astype(np.float64) @ ds.queries[qi].astype(np.float64)), 0))
ex_all = (float(dq.min()), float(np.median(dq)), float(dq.max()))
print(f'  distances from "{QW}" to all {N:,} base vectors: min {ex_all[0]:.3f}, median {ex_all[1]:.3f}, '
      f'max {ex_all[2]:.3f} ("{ds.base_words[int(dq.argmax())]}"); within 1.0: {(dq <= 1.0).sum()}')

# ---- scan --------------------------------------------------------------------------------------------
def time_scan(base, queries, k=10, reps=3):
    best = float('inf')
    for _ in range(reps):
        t = time.perf_counter()
        for q in queries:
            s = base @ q
            top = np.argpartition(-s, k)[:k]
            top[np.argsort(-s[top])]
        best = min(best, (time.perf_counter() - t) / len(queries))
    return best * 1000


# Timings are measured in a full run (or by --reuse when the JSON holds none) and STORED; --reuse reads them
# back, so that the page states exactly what the committed JSON holds. They are not reproducible: the
# machine is shared with other jobs, and the page gives the range over the runs on record (checks below).
if 'timing' not in R:
    TIM = {'glove': time_scan(ds.base, ds.queries[:200]),
           'site': time_scan(small['site'][0], small['site'][1]),
           'cranfield': time_scan(small['cranfield'][0], small['cranfield'][1][:60])}
    t = time.perf_counter()
    (ds.queries[:200] @ ds.base.T).argpartition(-10, axis=1)
    TIM['glove_batch'] = (time.perf_counter() - t) / 200 * 1000
    R['timing'] = TIM
    save()
TIM = R['timing']
print('\nexact scan: multiplications per query '
      f'GloVe {N * M:,}, site {small["site"][0].size:,}, Cranfield {small["cranfield"][0].size:,}')
print('  milliseconds per query on this machine (float32, at most 4 threads): '
      + ', '.join(f'{k_} {v:.3f}' for k_, v in TIM.items()))
print(f'  memory of the raw vectors: GloVe {ds.base.nbytes / 1e6:.1f} MB, site '
      f'{small["site"][0].nbytes / 1e6:.1f} MB, Cranfield {small["cranfield"][0].nbytes / 1e6:.2f} MB')

# ---- k-d tree ----------------------------------------------------------------------------------------
KD_M = (2, 4, 8, 12, 16, 24, 32)
KD_N, KD_Q = 20000, 100
if 'kd_uniform' not in R:
    t = time.time()
    R['kd_uniform'] = {}
    for m in KD_M:
        rows = []
        for seed in SEEDS:
            rng = np.random.default_rng([seed, m])
            X = rng.random((KD_N, m)).astype(np.float32)
            Q = rng.random((KD_Q, m)).astype(np.float32)
            tree = kdtree.build(X, leaf_size=16)
            ids = tree.search(Q, 10)
            if seed == 0:                                   # the tree is exact
                want, _ = vecdata.exact_search(X, Q, 10)
                assert np.array_equal(ids, want), m
            rows.append((int(tree.dist_comps.sum()), int(tree.leaves_visited.sum()), tree.n_leaves,
                         tree.depth))
        R['kd_uniform'][str(m)] = rows
    R['kd_uniform_seconds'] = time.time() - t
    save()
print(f'\nk-d tree, uniform data in the unit cube, N = {KD_N:,}, {KD_Q} queries, exact 10 nearest, 30 seeds:')
KDU = {}
for m in KD_M:
    rows = R['kd_uniform'][str(m)]
    share = med_iqr([Fr(c, KD_N * KD_Q) for c, _, _, _ in rows])
    KDU[m] = share
    print(f'  m = {m:2d}: share of vectors examined, median {float(share[0]):.4f} '
          f'(IQR {float(share[1]):.4f}-{float(share[2]):.4f}); = {float(share[0]) * KD_N:8.1f} vectors; '
          f'leaves {rows[0][2]}, depth {rows[0][3]}')

if 'kd_real' not in R:
    t = time.time()
    out = {}
    tree = kdtree.build(ds.base, leaf_size=16)
    out['glove_build_s'] = time.time() - t
    q100 = ds.queries[:100]
    ids = tree.search(q100, 10)
    assert np.array_equal(ids, ds.gt_ids[:100, :10])
    out['glove'] = (int(tree.dist_comps.sum()), int(tree.leaves_visited.sum()), tree.n_leaves, tree.depth,
                    int(tree.dist_comps.min()), tree.nbytes())
    # how far the cells are: squared distance from each query to a leaf's cell cannot exceed the sum
    # over at most `depth` coordinates; record the budgeted searches too
    bud = {}
    for leaves in (1, 10, 100, 1000, 10000):
        ids = tree.search(ds.queries[:200], 10, max_leaves=leaves)
        rec = vecdata.recall_per_query(ids, ds.gt_ids[:200], 10)
        dd = np.sqrt(np.maximum(2 - 2 * np.einsum(
            'qkj,qj->qk', ds.base[ids].astype(np.float64), ds.queries[:200].astype(np.float64)), 0))
        ratio = dd / ds.gt_dist[:200, :10]
        bud[str(leaves)] = (int(round(rec.sum() * 10)), int(tree.dist_comps.sum()),
                            float(ratio.mean()), float(ratio[:, 0].mean()),
                            [int(v) for v in ids[qi]] if qi < 200 else None)
    out['glove_budget'] = bud
    del tree
    sb, sq = small['site']
    tree = kdtree.build(sb, leaf_size=16)
    ids = tree.search(sq, 10)
    want, _ = vecdata.exact_search(sb, sq, 10)
    assert np.array_equal(ids, want)
    out['site'] = (int(tree.dist_comps.sum()), int(tree.leaves_visited.sum()), tree.n_leaves, tree.depth,
                   int(tree.dist_comps.min()), tree.nbytes())
    del tree
    out['seconds'] = time.time() - t
    R['kd_real'] = out
    save()
KR = R['kd_real']
g = KR['glove']
print(f'k-d tree on GloVe (first 100 queries): depth {g[3]}, {g[2]:,} leaves, {g[5] / 1e6:.1f} MB; vectors '
      f'examined per query: mean {g[0] / 100:,.1f} = {g[0] / 100 / N:.4f} of N (fewest for any query '
      f'{g[4]:,}); leaves opened {g[1] / 100:,.1f}')
s_ = KR['site']
NS = len(small['site'][0])
print(f'k-d tree on the site passages ({len(small["site"][1])} queries): depth {s_[3]}, {s_[2]:,} leaves; '
      f'examined mean {s_[0] / 60:,.1f} = {s_[0] / 60 / NS:.4f} of N = {NS:,}')
print('k-d tree on GloVe stopped after a number of leaves (first 200 queries):')
for leaves, (rec10, comps, ratio, ratio1, ex) in KR['glove_budget'].items():
    print(f'  {int(leaves):6d} leaves: {comps / 200:10.1f} vectors examined ({comps / 200 / N:.4f} of N), '
          f'recall@10 {rec10 / 2000:.4f}, mean distance ratio {ratio:.4f} (first result {ratio1:.4f})')
ex_b = KR['glove_budget']['100'][4]
print(f'  "{QW}" after 100 leaves: ' + ', '.join(ds.base_words[i] for i in ex_b)
      + f'; of the true ten: {len(set(ex_b) & set(int(v) for v in ex_ids))}')

if 'kd_cells' not in R:
    # distance from a query to the cell of every leaf, against the distance of its 10th neighbor
    tree = kdtree.build(ds.base, leaf_size=16)
    rows = []
    for i in range(50):
        cd = tree.cell_distances(ds.queries[i])
        rows.append((float(np.median(cd)), float(cd.max()), float(np.mean(cd < ds.gt_dist[i, 9])),
                     float(ds.gt_dist[i, 9])))
    R['kd_cells'] = rows
    del tree
    save()
KC = np.array(R['kd_cells'])
kc_med, kc_max, kc_share, kc_d10 = (float(np.median(KC[:, j])) for j in range(4))
print(f'  cells of the GloVe tree, first 50 queries (medians over the queries): median cell distance '
      f'{kc_med:.3f}, farthest cell {kc_max:.3f}, 10th neighbor {kc_d10:.3f}; share of cells nearer than '
      f'the 10th neighbor {kc_share:.4f}')

# the eight points of the page's hand example
P8 = np.array([(1, 2), (2, 7), (3, 4), (4, 9), (6, 1), (7, 6), (8, 3), (9, 8)], dtype=np.float32)
t8 = kdtree.build(P8, leaf_size=2)
root = 0
assert (t8.dim[root], t8.val[root]) == (0, 6.0)
l8, r8 = t8.left[root], t8.right[root]
assert (t8.dim[l8], t8.val[l8]) == (1, 7.0) and (t8.dim[r8], t8.val[r8]) == (1, 6.0)


def leaf8(node):
    return ''.join(sorted('ABCDEFGH'[i] for i in t8.perm[t8.start[node]:t8.end[node]]))


assert [leaf8(n) for n in (t8.left[l8], t8.right[l8], t8.left[r8], t8.right[r8])] == ['AC', 'BD', 'EG', 'FH']
T8 = {}
for q8 in ((6.5, 4.0), (5.0, 5.0), (2.5, 8.0)):
    tr = []
    got = t8.search(np.array([q8]), 1, trace=tr)
    T8[q8] = ('ABCDEFGH'[got[0, 0]], int(t8.dist_comps[0]),
              [(e[0], leaf8(e[1]) if t8.dim[e[1]] < 0 else 'subtree', e[2]) + tuple(e[3:]) for e in tr])
    print(f'  eight points, query {q8}: nearest {T8[q8][0]}, {T8[q8][1]} distances; trace: '
          + '; '.join(f'{e[0]} {e[1]} cell d2 {e[2]:g}' + (f' pts d2 {e[4]}' if e[0] == "leaf" else f' best {e[3]:g}')
                      for e in T8[q8][2]))
# the page's three traces
a = T8[(6.5, 4.0)]
assert a[0] == 'G' and a[1] == 4
assert [(e[0], e[1], e[2]) for e in a[2]] == [('leaf', 'EG', 0.0), ('prune', 'FH', 4.0), ('leaf', 'AC', 0.25),
                                              ('prune', 'BD', 9.25)]
assert a[2][0][4] == [9.25, 3.25] and a[2][2][4] == [34.25, 12.25]
b8 = T8[(5.0, 5.0)]
assert b8[1] == 8 and [(e[1], e[2]) for e in b8[2]] == [('AC', 0.0), ('BD', 4.0), ('EG', 1.0), ('FH', 2.0)]
assert b8[2][0][4] == [25.0, 5.0]
c8 = T8[(2.5, 8.0)]
assert c8[0] == 'B' and c8[1] == 4
assert [(e[0], e[1], e[2]) for e in c8[2]] == [('leaf', 'BD', 0.0), ('leaf', 'AC', 1.0), ('prune', 'subtree', 12.25)]
assert c8[2][0][4] == [1.25, 3.25] and c8[2][1][4] == [38.25, 16.25]

# ---- contrast ----------------------------------------------------------------------------------------
def contrast(base, queries):
    """Per query: (DMIN, median distance, DMAX), Euclidean, float64."""
    B = base.astype(np.float64)
    bn = np.einsum('ij,ij->i', B, B)
    out = np.empty((len(queries), 3))
    if B.shape[1] <= 16:
        # few dimensions: nearest distances can be tiny, so take differences directly instead of
        # the expansion ||x||^2 + ||q||^2 - 2 x.q, which loses them to rounding
        for i in range(len(queries)):
            d = np.sqrt(((B - queries[i].astype(np.float64)) ** 2).sum(axis=1))
            out[i] = d.min(), np.median(d), d.max()
        return out
    for s in range(0, len(queries), 50):
        q = queries[s:s + 50].astype(np.float64)
        d2 = bn[None, :] + np.einsum('ij,ij->i', q, q)[:, None] - 2 * (q @ B.T)
        d = np.sqrt(np.maximum(d2, 0))
        out[s:s + 50, 0] = d.min(axis=1)
        out[s:s + 50, 1] = np.median(d, axis=1)
        out[s:s + 50, 2] = d.max(axis=1)
    return out


def unit(X):
    return X / np.linalg.norm(X, axis=1, keepdims=True)


CM = (1, 2, 4, 8, 16, 32, 64, 100, 128, 256, 384, 512, 1024)
CN, CQ = 10000, 100
if 'contrast_uniform' not in R:
    t = time.time()
    out = {}
    for m in CM:
        rows = []
        for seed in SEEDS:
            rng = np.random.default_rng([seed, m, 7])
            X = rng.random((CN, m))
            Q = rng.random((CQ, m))
            c = contrast(X, Q)
            # for the variance check: squared distances of 200 points x 100 queries (20,000 pairs)
            d2 = ((X[:200, None, :] - Q[None, :, :]) ** 2).sum(axis=2)
            rows.append((float(np.median(c[:, 2] / c[:, 0])), float(np.median(c[:, 1] / c[:, 0])),
                         float(np.mean(c[:, 2] <= 1.5 * c[:, 0])), float(np.mean(c[:, 2] <= 2.0 * c[:, 0])),
                         float(d2.mean()), float(d2.var())))
        out[str(m)] = rows
    R['contrast_uniform'] = out
    R['contrast_uniform_seconds'] = time.time() - t
    save()
print(f'\ndistance concentration, uniform data in the unit cube, N = {CN:,}, {CQ} queries, 30 seeds '
      '(median over queries, then median and IQR over seeds):')
CU = {}
for m in CM:
    rows = R['contrast_uniform'][str(m)]
    CU[m] = {'maxmin': mi([r_[0] for r_ in rows]), 'medmin': mi([r_[1] for r_ in rows]),
             'p15': mi([r_[2] for r_ in rows]), 'p20': mi([r_[3] for r_ in rows]),
             'mean': mi([r_[4] for r_ in rows]), 'var': mi([r_[5] for r_ in rows])}
    c_ = CU[m]
    print(f'  m = {m:4d}: DMAX/DMIN {c_["maxmin"][0]:10.3f} ({c_["maxmin"][1]:.3f}-{c_["maxmin"][2]:.3f}); '
          f'median/DMIN {c_["medmin"][0]:8.3f}; share of queries with DMAX <= 1.5 DMIN {c_["p15"][0]:.2f}, '
          f'<= 2 DMIN {c_["p20"][0]:.2f}; mean d^2 {c_["mean"][0]:.3f} (m/6 = {m / 6:.3f}); '
          f'var d^2 {c_["var"][0]:.3f} (7m/180 = {7 * m / 180:.3f})')

# exact moments of (U - V)^2 for independent uniform U, V on [0, 1]
ET = Fr(1, 6)       # E (U-V)^2 = 2 (1/3 - 1/4)
ET2 = Fr(1, 15)     # E (U-V)^4 = 2/((4+1)(4+2)) = 1/15
assert ET2 - ET ** 2 == Fr(7, 180)
rng = np.random.default_rng(0)
u, v = rng.random(2_000_000), rng.random(2_000_000)
assert abs(((u - v) ** 2).mean() - 1 / 6) < 5e-4 and abs(((u - v) ** 4).mean() - 1 / 15) < 5e-4


def cheb_delta(eps):
    """The delta with sqrt((1 + delta)/(1 - delta)) = 1 + eps."""
    return ((1 + eps) ** 2 - 1) / ((1 + eps) ** 2 + 1)


def cheb_bound(n, m, eps):
    """Lower bound of the page on P(DMAX <= (1 + eps) DMIN): 1 - 7 n / (5 m delta^2)."""
    return 1 - Fr(7 * n, 5 * m) / Fr(cheb_delta(Fr(eps))) ** 2


print(f'  Chebyshev bound for eps = 1/2 (delta = {cheb_delta(Fr(1, 2))}): '
      f'needs m > {float(Fr(7 * CN, 5) / cheb_delta(Fr(1, 2)) ** 2):,.0f} to say anything for N = {CN:,}')

if 'contrast_real' not in R:
    t = time.time()
    out = {}
    for name, (base, queries) in (('glove', (ds.base, ds.queries)), ('site', small['site']),
                                  ('cranfield', small['cranfield'])):
        c = contrast(base, queries)
        n_, m_ = base.shape
        # relative variance of the squared distance over all query-base pairs
        B = base.astype(np.float64)
        s1 = s2 = 0.0
        for s in range(0, len(queries), 50):
            d2 = 2 - 2 * (queries[s:s + 50].astype(np.float64) @ B.T)
            s1 += float(d2.sum())
            s2 += float((d2 ** 2).sum())
        cnt = n_ * len(queries)
        relvar = (s2 / cnt - (s1 / cnt) ** 2) / (s1 / cnt) ** 2
        real = (float(np.median(c[:, 2] / c[:, 0])), float(np.median(c[:, 1] / c[:, 0])),
                float(np.median(c[:, 0])), float(np.median(c[:, 1])), float(np.median(c[:, 2])), relvar,
                float(np.percentile(c[:, 2] / c[:, 0], 25)), float(np.percentile(c[:, 2] / c[:, 0], 75)))
        synth = {'cube': [], 'sphere': []}
        nq = min(len(queries), 100)
        for seed in SEEDS:
            rng = np.random.default_rng([seed, m_, 11])
            X = rng.random((n_, m_), dtype=np.float32)
            Q = rng.random((nq, m_), dtype=np.float32)
            c_ = contrast(X, Q)
            synth['cube'].append((float(np.median(c_[:, 2] / c_[:, 0])), float(np.median(c_[:, 1] / c_[:, 0]))))
            X = unit(rng.standard_normal((n_, m_), dtype=np.float32))
            Q = unit(rng.standard_normal((nq, m_), dtype=np.float32))
            c_ = contrast(X, Q)
            synth['sphere'].append((float(np.median(c_[:, 2] / c_[:, 0])), float(np.median(c_[:, 1] / c_[:, 0])),
                                    float(np.median(c_[:, 0]))))
        out[name] = {'n': n_, 'm': m_, 'real': real, 'synth': synth}
    out['seconds'] = time.time() - t
    R['contrast_real'] = out
    save()
print('real embeddings against synthetic data of the same N and m (median over queries; synthetic: median '
      'over 30 seeds):')
CR = {}
for name in ('glove', 'site', 'cranfield'):
    o = R['contrast_real'][name]
    cube = (mi([a for a, _ in o['synth']['cube']]), mi([b for _, b in o['synth']['cube']]))
    sph = (mi([a for a, _, _ in o['synth']['sphere']]), mi([b for _, b, _ in o['synth']['sphere']]),
           mi([c_ for _, _, c_ in o['synth']['sphere']]))
    CR[name] = (o, cube, sph)
    r_ = o['real']
    print(f'  {name}: N = {o["n"]:,}, m = {o["m"]}: DMAX/DMIN {r_[0]:.3f} (IQR over queries {r_[6]:.3f}-{r_[7]:.3f}), '
          f'median/DMIN {r_[1]:.3f}; DMIN {r_[2]:.3f}, median {r_[3]:.3f}, DMAX {r_[4]:.3f}; '
          f'relative variance of d^2 {r_[5]:.5f} (1/relvar = {1 / r_[5]:.1f})')
    print(f'      uniform cube: DMAX/DMIN {cube[0][0]:.3f} ({cube[0][1]:.3f}-{cube[0][2]:.3f}), '
          f'median/DMIN {cube[1][0]:.3f}')
    print(f'      random unit vectors: DMAX/DMIN {sph[0][0]:.3f} ({sph[0][1]:.3f}-{sph[0][2]:.3f}), '
          f'median/DMIN {sph[1][0]:.3f}, DMIN {sph[2][0]:.3f}')

# ---- Johnson-Lindenstrauss --------------------------------------------------------------------------
def jl_dim(n, eps):
    """Smallest integer l with l >= 4 ln n / (eps^2/2 - eps^3/3) (Dasgupta and Gupta, Theorem 2.1)."""
    return math.ceil(4 * math.log(n) / (eps ** 2 / 2 - eps ** 3 / 3))


def lemma_bounds(beta, l, m):
    """(sharper bound, simpler bound) of the lemma for P(L <= beta l/m) (beta < 1) or
    P(L >= beta l/m) (beta > 1)."""
    sharp = beta ** (l / 2) * (1 + (1 - beta) * l / (m - l)) ** ((m - l) / 2)
    simple = math.exp(l / 2 * (1 - beta + math.log(beta)))
    return sharp, simple


print('\nJohnson-Lindenstrauss: dimension the theorem asks for, l >= 4 ln n / (eps^2/2 - eps^3/3):')
for n_ in (1000, 11264, 400000, 10 ** 9):
    print(f'  n = {n_:,}: ' + ', '.join(f'eps = {e}: {jl_dim(n_, e):,}' for e in (0.1, 0.25, 0.5)))

LEM = {}
LM, LL = 100, 20
if 'jl_lemma' not in R:
    out = {str(beta): [] for beta in (0.5, 0.25, 1.5, 2.0)}
    for seed in SEEDS:
        rng = np.random.default_rng([seed, 31])
        Xg = rng.standard_normal((200000, LM))
        L = (Xg[:, :LL] ** 2).sum(axis=1) / (Xg ** 2).sum(axis=1)
        if seed == 0:
            out['L_mean'] = float(L.mean())
        for beta in (0.5, 0.25, 1.5, 2.0):
            out[str(beta)].append(int((L <= beta * LL / LM).sum()) if beta < 1
                                  else int((L >= beta * LL / LM).sum()))
    R['jl_lemma'] = out
    save()
print(f'  the lemma at m = {LM}, l = {LL} (200,000 random unit vectors per seed; mean of L, seed 0: '
      f'{R["jl_lemma"]["L_mean"]:.4f}, l/m = {LL / LM}):')
for beta in (0.5, 0.25, 1.5, 2.0):
    emp = med_iqr([Fr(c_, 200000) for c_ in R['jl_lemma'][str(beta)]])
    sharp, simple = lemma_bounds(beta, LL, LM)
    LEM[beta] = (emp, sharp, simple)
    side = '<=' if beta < 1 else '>='
    print(f'    P(L {side} {beta} l/m): simulated median {float(emp[0]):.6f} '
          f'(IQR {float(emp[1]):.6f}-{float(emp[2]):.6f}); bounds {sharp:.6f} <= {simple:.6f}')
    assert float(emp[2]) <= sharp <= simple + 1e-15

SN, SMD = 1000, 5000
EPS = 0.5
L_TH = jl_dim(SN, EPS)
JL_LS = (L_TH, 200, 100, 50, 25)
if 'jl_synth' not in R:
    t = time.time()
    rng = np.random.default_rng(2026)
    P = rng.standard_normal((SN, SMD))                  # the point set: fixed, 1,000 Gaussian points
    G = P @ P.T
    sq = np.diag(G)
    D2 = sq[:, None] + sq[None, :] - 2 * G
    iu = np.triu_indices(SN, 1)
    out = {}
    for l in JL_LS:
        rows = []
        for seed in SEEDS:
            r2 = np.random.default_rng([seed, l, 41])
            Qm, _ = np.linalg.qr(r2.standard_normal((SMD, l)))     # orthonormal basis of a random subspace
            Y = (P @ Qm) * math.sqrt(SMD / l)
            Gy = Y @ Y.T
            sy = np.diag(Gy)
            ratio = (sy[:, None] + sy[None, :] - 2 * Gy)[iu] / D2[iu]
            rows.append((float(ratio.min()), float(ratio.max()), int((np.abs(ratio - 1) > EPS).sum()),
                         int((np.abs(ratio - 1) > 0.25).sum()), float(ratio.std())))
        out[str(l)] = rows
    out['pairs'] = len(iu[0])
    out['seconds'] = time.time() - t
    R['jl_synth'] = out
    save()
JS = R['jl_synth']
print(f'  {SN:,} Gaussian points in {SMD:,} dimensions ({JS["pairs"]:,} pairs), projected onto a random '
      f'subspace and scaled by sqrt(m/l); the theorem asks for l >= {L_TH} at eps = {EPS}:')
JSS = {}
for l in JL_LS:
    rows = JS[str(l)]
    JSS[l] = {'min': mi([r_[0] for r_ in rows]), 'max': mi([r_[1] for r_ in rows]),
              'bad': med_iqr([Fr(r_[2]) for r_ in rows]), 'bad25': med_iqr([Fr(r_[3]) for r_ in rows]),
              'sd': mi([r_[4] for r_ in rows]), 'seeds_ok': sum(1 for r_ in rows if r_[2] == 0)}
    j = JSS[l]
    print(f'    l = {l:3d}: ratio of squared distances min {j["min"][0]:.3f}, max {j["max"][0]:.3f}, sd '
          f'{j["sd"][0]:.4f} (sqrt(2/l) = {math.sqrt(2 / l):.4f}); pairs off by more than 0.5: median '
          f'{float(j["bad"][0]):.1f}; more than 0.25: {float(j["bad25"][0]):.1f}; seeds with every pair '
          f'within 0.5: {j["seeds_ok"]} of 30')
assert JSS[L_TH]['seeds_ok'] == 30


def topk_f32(base, queries, k):
    out = np.empty((len(queries), k), dtype=np.int64)
    for s in range(0, len(queries), 100):
        sc = queries[s:s + 100] @ base.T
        part = np.argpartition(-sc, k, axis=1)[:, :k]
        rows = np.arange(len(part))[:, None]
        out[s:s + 100] = part[rows, np.argsort(-sc[rows, part], axis=1, kind='stable')]
    return out


GL = (10, 25, 50, 75)
if 'jl_glove' not in R:
    t = time.time()
    out = {}
    for l in GL:
        rows = []
        for seed in SEEDS:
            r2 = np.random.default_rng([seed, l, 43])
            Qm, _ = np.linalg.qr(r2.standard_normal((M, l)))
            Qm = Qm.astype(np.float32)
            Bp, Qp = ds.base @ Qm, ds.queries @ Qm
            # nearest in the projection by Euclidean distance: ||x'||^2 - 2 x'.q' (rows no longer unit)
            bn = np.einsum('ij,ij->i', Bp, Bp)
            Baug = np.concatenate([Bp, -0.5 * bn[:, None]], axis=1)
            Qaug = np.concatenate([Qp, np.ones((NQ, 1), dtype=np.float32)], axis=1)
            top = topk_f32(Baug, Qaug, 100)
            hit10 = sum(len(set(top[i, :10].tolist()) & set(ds.gt_ids[i, :10].tolist())) for i in range(NQ))
            hit100 = sum(len(set(top[i].tolist()) & set(ds.gt_ids[i, :10].tolist())) for i in range(NQ))
            # distortion of the squared distance on the query-neighbor pairs (10 per query)
            nb = ds.gt_ids[:, :10]
            dproj = ((Bp[nb] - Qp[:, None, :]) ** 2).sum(axis=2) * (M / l)
            ratio = dproj / ds.gt_dist[:, :10] ** 2
            rows.append((hit10, hit100, float(ratio.mean()), float(ratio.std()),
                         float(np.mean(np.abs(ratio - 1) > 0.25))))
        out[str(l)] = rows
    out['seconds'] = time.time() - t
    R['jl_glove'] = out
    save()
print('  GloVe projected onto a random l-dimensional subspace, exact search in the projection (30 seeds):')
JG = {}
for l in GL:
    rows = R['jl_glove'][str(l)]
    JG[l] = {'r10': med_iqr([Fr(a, 10 * NQ) for a, *_ in rows]),
             'r10of100': med_iqr([Fr(b, 10 * NQ) for _, b, *_ in rows]),
             'mean': mi([r_[2] for r_ in rows]), 'sd': mi([r_[3] for r_ in rows]),
             'off25': mi([r_[4] for r_ in rows])}
    j = JG[l]
    print(f'    l = {l:2d}: recall@10 {float(j["r10"][0]):.4f} ({float(j["r10"][1]):.4f}-{float(j["r10"][2]):.4f}); '
          f'true ten among the projected top 100: {float(j["r10of100"][0]):.4f} '
          f'({float(j["r10of100"][1]):.4f}-{float(j["r10of100"][2]):.4f}); squared-distance ratio on '
          f'query-neighbor pairs: mean {j["mean"][0]:.4f}, sd {j["sd"][0]:.4f}, share off by more than 0.25: '
          f'{j["off25"][0]:.4f}')
save()

# ---- page checks -------------------------------------------------------------------------------------
chks, chk_time = ck.chks, ck.chk_time
# Every number the page shows: the value recomputed above, rounded as the page rounds it, must equal the
# string in the second argument, and the page must contain that string.
chk(100 * KR['glove'][0] / 100 / N, '97')
chk(ex_dist[0], '0.582')
chk(ex_dist[1], '0.635')
chk(ex_dist[2], '0.731')
chk(ex_dist[3], '0.742')
chk(ex_dist[4], '0.754')
chk(ex_dist[9], '0.798')
chk(NS, '11,264')
chk(ds.base.nbytes / 1e6, '159.6')
chk(TIM['glove'], '9.1')                 # the stored run (timings are not recomputed by --reuse)
chk(TIM['site'], '0.51')
chk(TIM['cranfield'], '0.044')
# The runs on record of the same scan (the same time_scan on the same vectors and queries): the stored run;
# the first run of this script, whose figures the page published at commit 41dcf99 (about 72, 2.7 and 0.08
# milliseconds, made with the machine fully loaded; its timings were not stored); and the two runs stored by
# locality-sensitive-hashing.py, its JSON now and at commit 41dcf99. The page gives the range over the four.
LSH_NOW = json.loads((HERE / 'data' / 'locality-sensitive-hashing.json').read_text(encoding='utf-8'))['timing']
LSH_EARLIER = {'scan_glove': 56.20438099998864, 'scan_site': 3.0914399998437148,
               'scan_cranfield': 0.07974833351909183}
FIRST = {'glove': 72.0, 'site': 2.7, 'cranfield': 0.08}
for key, lo, hi in (('glove', '9.1', '72'), ('site', '0.51', '3.1'), ('cranfield', '0.044', '0.080')):
    runs = [TIM[key], FIRST[key], LSH_NOW[f'scan_{key}'], LSH_EARLIER[f'scan_{key}']]
    chk(min(runs), lo)
    chk(max(runs), hi)
chk(1e8 / N, '251')
chk(1e8 * M * 4 / 1e9, '40')
chk(KDU[2][0], '0.0023')
chk(KDU[2][1], '0.0023')
chk(KDU[2][2], '0.0024')
chk(KDU[2][0] * KD_N, '47')
chk(KDU[4][0], '0.0096')
chk(KDU[4][1], '0.0092')
chk(KDU[4][2], '0.0099')
chk(KDU[4][0] * KD_N, '191')
chk(KDU[8][0], '0.0765')
chk(KDU[8][1], '0.0718')
chk(KDU[8][2], '0.0791')
chk(KDU[8][0] * KD_N, '1,529')
chk(KDU[12][0], '0.3893')
chk(KDU[12][1], '0.3795')
chk(KDU[12][2], '0.3975')
chk(KDU[12][0] * KD_N, '7,787')
chk(KDU[16][0], '0.8611')
chk(KDU[16][1], '0.8579')
chk(KDU[16][2], '0.8664')
chk(KDU[16][0] * KD_N, '17,222')
chk(KDU[24][0], '0.9999')
chk(KDU[24][1], '0.9999')
chk(KDU[24][2], '0.9999')
chk(KDU[24][0] * KD_N, '19,999')
chk(KDU[32][0], '1.0000')
chk(KDU[32][1], '1.0000')
chk(KDU[32][2], '1.0000')
chk(KDU[32][0] * KD_N, '20,000')
chks(min(m for m in KD_M if KDU[m][0] > Fr(1, 2)), '16')
chks(min(m for m in KD_M if KDU[m][0] > Fr(999, 1000)), '24')
chks(KR['glove'][3], '15')
chk(KR['glove'][2], '32,768')
chk(Fr(KR['glove'][0], 100), '386,625')
chk(100 * KR['glove'][0] / 100 / N, '96.9')
chk(KR['glove'][4], '169,569')
chk(Fr(KR['site'][0], 60), '11,264')
chk(100 * KR['site'][0] / 60 / NS, '100.0')
chk(kc_max, '0.70')
chk(kc_med, '0.36')
chk(100 * kc_share, '100.0')
chk(kc_d10, '0.88')
chk(ex_all[0], '0.582')
chk(ex_all[1], '1.526')
chk(ex_all[2], '1.760')
chk(ex_all[2] / ex_all[0], '3.02')
chk(Fr(7 * CN, 5) / cheb_delta(Fr(1, 2)) ** 2, '94,640')
chk(CR['glove'][0]['real'][0], '2.35')
chk(CR['glove'][1][0][0], '1.69')
chk(CU[1]['maxmin'][0], '22,224')
chk(CU[1]['maxmin'][1], '20,809')
chk(CU[1]['maxmin'][2], '24,690')
chk(CU[1]['medmin'][0], '9,341')
chk(100 * CU[1]['p15'][0], '0')
chk(CU[2]['maxmin'][0], '220')
chk(CU[2]['maxmin'][1], '213')
chk(CU[2]['maxmin'][2], '230')
chk(CU[2]['medmin'][0], '110')
chk(100 * CU[2]['p15'][0], '0')
chk(CU[4]['maxmin'][0], '22.7')
chk(CU[4]['maxmin'][1], '22.2')
chk(CU[4]['maxmin'][2], '23.4')
chk(CU[4]['medmin'][0], '12.6')
chk(100 * CU[4]['p15'][0], '0')
chk(CU[8]['maxmin'][0], '6.62')
chk(CU[8]['maxmin'][1], '6.57')
chk(CU[8]['maxmin'][2], '6.67')
chk(CU[8]['medmin'][0], '4.06')
chk(100 * CU[8]['p15'][0], '0')
chk(CU[16]['maxmin'][0], '3.34')
chk(CU[16]['maxmin'][1], '3.33')
chk(CU[16]['maxmin'][2], '3.36')
chk(CU[16]['medmin'][0], '2.28')
chk(100 * CU[16]['p15'][0], '0')
chk(CU[32]['maxmin'][0], '2.22')
chk(CU[32]['maxmin'][1], '2.20')
chk(CU[32]['maxmin'][2], '2.23')
chk(CU[32]['medmin'][0], '1.65')
chk(100 * CU[32]['p15'][0], '0')
chk(CU[64]['maxmin'][0], '1.72')
chk(CU[64]['maxmin'][1], '1.72')
chk(CU[64]['maxmin'][2], '1.73')
chk(CU[64]['medmin'][0], '1.38')
chk(100 * CU[64]['p15'][0], '0')
chk(CU[100]['maxmin'][0], '1.54')
chk(CU[100]['maxmin'][1], '1.53')
chk(CU[100]['maxmin'][2], '1.54')
chk(CU[100]['medmin'][0], '1.28')
chk(100 * CU[100]['p15'][0], '13')
chk(CU[128]['maxmin'][0], '1.46')
chk(CU[128]['maxmin'][1], '1.46')
chk(CU[128]['maxmin'][2], '1.46')
chk(CU[128]['medmin'][0], '1.24')
chk(100 * CU[128]['p15'][0], '86')
chk(CU[256]['maxmin'][0], '1.30')
chk(CU[256]['maxmin'][1], '1.30')
chk(CU[256]['maxmin'][2], '1.30')
chk(CU[256]['medmin'][0], '1.15')
chk(100 * CU[256]['p15'][0], '100')
chk(CU[384]['maxmin'][0], '1.24')
chk(CU[384]['maxmin'][1], '1.24')
chk(CU[384]['maxmin'][2], '1.24')
chk(CU[384]['medmin'][0], '1.12')
chk(100 * CU[384]['p15'][0], '100')
chk(CU[512]['maxmin'][0], '1.20')
chk(CU[512]['maxmin'][1], '1.20')
chk(CU[512]['maxmin'][2], '1.21')
chk(CU[512]['medmin'][0], '1.10')
chk(100 * CU[512]['p15'][0], '100')
chk(CU[1024]['maxmin'][0], '1.14')
chk(CU[1024]['maxmin'][1], '1.14')
chk(CU[1024]['maxmin'][2], '1.14')
chk(CU[1024]['medmin'][0], '1.07')
chk(100 * CU[1024]['p15'][0], '100')
chk(CU[100]['mean'][0], '16.68')
chk(CU[100]['var'][0], '3.89')
chk(100 * CU[64]['p20'][0], '100')
chk(CR['glove'][0]['real'][1], '1.74')
chk(CR['glove'][1][1][0], '1.36')
chk(CR['glove'][2][0][0], '1.61')
chk(CR['glove'][2][1][0], '1.34')
chk(CR['site'][0]['real'][0], '1.82')
chk(CR['site'][0]['real'][1], '1.63')
chk(CR['site'][1][0][0], '1.24')
chk(CR['site'][1][1][0], '1.12')
chk(CR['site'][2][0][0], '1.22')
chk(CR['site'][2][1][0], '1.11')
chk(CR['cranfield'][0]['real'][0], '1.86')
chk(CR['cranfield'][0]['real'][1], '1.56')
chk(CR['cranfield'][1][0][0], '1.20')
chk(CR['cranfield'][1][1][0], '1.10')
chk(CR['cranfield'][2][0][0], '1.19')
chk(CR['cranfield'][2][1][0], '1.10')
chk(max(max(CR[n_][0]['real'][0], CR[n_][1][0][0], CR[n_][2][0][0]) for n_ in CR), '2.35')
chk(min(min(CR[n_][0]['real'][0], CR[n_][1][0][0], CR[n_][2][0][0]) for n_ in CR), '1.19')
chk(CR['glove'][2][2][0], '1.055')
chk(CR['glove'][0]['real'][2], '0.737')
chk(CR['glove'][0]['real'][3], '1.295')
chk(CR['glove'][0]['real'][5], '0.0386')
chk(1 / CR['glove'][0]['real'][5], '26')
chk(CR['site'][0]['real'][5], '0.0156')
chk(1 / CR['site'][0]['real'][5], '64')
chk(Fr(KR['glove_budget']['100'][1], 200), '1,218')
chk(100 * KR['glove_budget']['100'][1] / 200 / N, '0.3')
chk(Fr(KR['glove_budget']['100'][0], 2000), '0.114')
chk(KR['glove_budget']['100'][2], '1.19')
chks(', '.join('*' + ds.base_words[i] + '*' for i in ex_b), '*neighborhoods*, *downtown*, *area*, *town*, *suburbs*, *nearby*, *village*, *residents*, *streets*, *crowded*')
chks(len(set(ex_b) & set(int(i) for i in ex_ids)), '4')
chks(', '.join('*' + ds.base_words[i] + '*' for i in ex_b if i in set(int(j) for j in ex_ids)) or 'none', '*neighborhoods*, *downtown*, *area*, *town*')
chk(Fr(len(set(ex_b) & set(int(i) for i in ex_ids)), 10), '0.4')
chk(Fr(KR['glove_budget']['1'][1], 200), '12')
chk(100 * KR['glove_budget']['1'][1] / 200 / N, '0.00')
chk(Fr(KR['glove_budget']['1'][0], 2000), '0.016')
chk(KR['glove_budget']['1'][2], '1.510')
chk(Fr(KR['glove_budget']['10'][1], 200), '122')
chk(100 * KR['glove_budget']['10'][1] / 200 / N, '0.03')
chk(Fr(KR['glove_budget']['10'][0], 2000), '0.048')
chk(KR['glove_budget']['10'][2], '1.318')
chk(100 * KR['glove_budget']['100'][1] / 200 / N, '0.31')
chk(KR['glove_budget']['100'][2], '1.194')
chk(Fr(KR['glove_budget']['1000'][1], 200), '12,177')
chk(100 * KR['glove_budget']['1000'][1] / 200 / N, '3.05')
chk(Fr(KR['glove_budget']['1000'][0], 2000), '0.288')
chk(KR['glove_budget']['1000'][2], '1.102')
chk(Fr(KR['glove_budget']['10000'][1], 200), '121,767')
chk(100 * KR['glove_budget']['10000'][1] / 200 / N, '30.52')
chk(Fr(KR['glove_budget']['10000'][0], 2000), '0.777')
chk(KR['glove_budget']['10000'][2], '1.018')
chk(Fr(KR['glove_budget']['10000'][0], 2000), '0.78')
chk(100 * KR['glove_budget']['10000'][1] / 200 / N, '31')
chk(R['jl_lemma']['L_mean'], '0.2002')
chk(LEM[0.5][0][0], '0.021470')
chk(LEM[0.5][1], '0.108593')
chk(LEM[0.5][2], '0.144935')
chk(LEM[0.25][0][0], '0.000130')
chk(LEM[0.25][1], '0.000922')
chk(LEM[0.25][2], '0.001724')
chk(LEM[1.5][0][0], '0.047878')
chk(LEM[1.5][1], '0.276207')
chk(LEM[1.5][2], '0.388544')
chk(LEM[2.0][0][0], '0.001035')
chk(LEM[2.0][1], '0.010298')
chk(LEM[2.0][2], '0.046490')
chk(jl_dim(1000, 0.5), '332')
chk(jl_dim(1000, 0.25), '1,062')
chk(jl_dim(1000, 0.1), '5,921')
chk(jl_dim(11264, 0.5), '448')
chk(jl_dim(11264, 0.25), '1,433')
chk(jl_dim(11264, 0.1), '7,997')
chk(jl_dim(400000, 0.5), '620')
chk(jl_dim(400000, 0.25), '1,982')
chk(jl_dim(400000, 0.1), '11,057')
chk(jl_dim(1000000000, 0.5), '995')
chk(jl_dim(1000000000, 0.25), '3,184')
chk(jl_dim(1000000000, 0.1), '17,763')
chk(L_TH, '332')
chk(JSS[332]['min'][0], '0.690')
chk(JSS[332]['max'][0], '1.398')
chk(JSS[332]['bad'][0], '0.0')
chks(JSS[332]['seeds_ok'], '30')
chk(JSS[200]['min'][0], '0.611')
chk(JSS[200]['max'][0], '1.517')
chk(JSS[200]['bad'][0], '2.0')
chks(JSS[200]['seeds_ok'], '7')
chk(JSS[100]['min'][0], '0.474')
chk(JSS[100]['max'][0], '1.795')
chk(JSS[100]['bad'][0], '389.0')
chks(JSS[100]['seeds_ok'], '0')
chk(JSS[50]['min'][0], '0.321')
chk(JSS[50]['max'][0], '2.199')
chk(JSS[50]['bad'][0], '6,625.0')
chks(JSS[50]['seeds_ok'], '0')
chk(JSS[25]['min'][0], '0.182')
chk(JSS[25]['max'][0], '2.827')
chk(JSS[25]['bad'][0], '34,366.5')
chks(JSS[25]['seeds_ok'], '0')
chk(max(1 - JSS[L_TH]['min'][0], JSS[L_TH]['max'][0] - 1), '0.40')
chk(JG[10]['r10'][0], '0.016')
chk(JG[10]['r10'][1], '0.016')
chk(JG[10]['r10'][2], '0.018')
chk(JG[10]['r10of100'][0], '0.066')
chk(JG[10]['sd'][0], '0.419')
chk(JG[25]['r10'][0], '0.105')
chk(JG[25]['r10'][1], '0.104')
chk(JG[25]['r10'][2], '0.106')
chk(JG[25]['r10of100'][0], '0.290')
chk(JG[25]['sd'][0], '0.243')
chk(JG[50]['r10'][0], '0.303')
chk(JG[50]['r10'][1], '0.299')
chk(JG[50]['r10'][2], '0.304')
chk(JG[50]['r10of100'][0], '0.677')
chk(JG[50]['sd'][0], '0.140')
chk(JG[75]['r10'][0], '0.528')
chk(JG[75]['r10'][1], '0.525')
chk(JG[75]['r10'][2], '0.531')
chk(JG[75]['r10of100'][0], '0.939')
chk(JG[75]['sd'][0], '0.081')
chk(JG[75]['r10'][0], '0.53')
chk(LEM[0.5][1], '0.1086')
chk(LEM[0.5][2], '0.1449')
chk(LEM[0.5][0][0], '0.0215')
# numbers typed by hand in the text and the worked problems
chk(N * M / 1e6, '39.9')
chks(cheb_delta(Fr(1, 2)), '5/13')
chk(100 / 6, '16.667')
chk(700 / 180, '3.889')
chks(vsx.half_up(Fr(350000, 9) / Fr(1, 10), 0).replace(',', '{,}'), '388{,}889')
chks(cheb_delta(Fr(1)), '3/5')
chk(0.5 ** 2 / 2 - 0.5 ** 3 / 3, '0.083333')
chk(math.log(1000), '6.9078')
chk(4 * math.log(1000) / (0.5 ** 2 / 2 - 0.5 ** 3 / 3), '331.6')
chk(math.sqrt(3), '1.732')
chk(4 * math.log(1001) / (0.5 ** 2 / 2 - 0.5 ** 3 / 3), '331.6')
assert jl_dim(1001, 0.5) == 332
chk(float(np.median(ds.gt_dist[:, 9])), '0.85')
chk(CR['glove'][0]['real'][3], '1.30')
chk(math.sqrt(1.25), '1.118')
chk(0.5 ** 10, '0.000977')
chk(1.125 ** 40, '111.2')
chk(10 * (1 - 0.5 + math.log(0.5)), '-1.9315')
assert min(m for m in KD_M if KDU[m][0] > Fr(1, 2)) == 16 and KR['site'][0] == 60 * NS
# Fix round (appended): the sixth to ninth true neighbors of the example; the smallest dimension the
# Johnson-Lindenstrauss condition can ask for 400,000 points (eps^2/2 - eps^3/3 increases on (0, 1) toward 1/6);
# and the k-d tree's share as the page Inverted File Indexes for Vectors quotes it (checked read-only there).
chk(ex_dist[5], '0.770')
chk(ex_dist[6], '0.773')
chk(ex_dist[7], '0.780')
chk(ex_dist[8], '0.784')
JL_INF = 24 * math.log(400000)
assert all(e - e * e > 0 for e in (0.01, 0.5, 0.99))
chk(JL_INF, '309.6')
chks(math.ceil(JL_INF), '310')
IVF_PAGE = ck.path.parent / 'inverted-file-indexes-for-vectors.md'
ivf_shown = '96.9 percent'
ivf_ok = None
if IVF_PAGE.exists() and ivf_shown in IVF_PAGE.read_text(encoding='utf-8'):
    assert f'{100 * KR["glove"][0] / 100 / N:.1f}' == '96.9'
    ivf_ok = True
print(f'fix-round checks: neighbors 6-9 of "{QW}" {", ".join(f"{d:.3f}" for d in ex_dist[5:9])}; '
      f'24 ln 400,000 = {JL_INF:.1f}; "{ivf_shown}" on inverted-file-indexes-for-vectors.md: '
      f'{"asserted" if ivf_ok else "not present"}')
# Cross-page check: the k-d tree's share of distances that Inverted File Indexes for Vectors quotes, from the
# unrounded count, rounded half up, in its sentence on that page (required, where the line above only reports).
_kd = vsx.half_up(Fr(KR['glove'][0], 100) / N * 100, 1)
assert _kd == '96.9' and IVF_PAGE.exists() and (f'computed {_kd} percent of the distances for 100 queries'
                                                in IVF_PAGE.read_text(encoding='utf-8')), _kd
print('cross-page checks passed: 1')
ck.done()
print(f'total runtime {time.time() - T0:.0f} s')
