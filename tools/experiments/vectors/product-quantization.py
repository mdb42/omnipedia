"""Numbers for the library article product-quantization.

Part 0 (exact fractions, always run): the worked example of the article. Eight vectors in four
  dimensions, M = 2 sub-vectors, k* = 2 centroids each: Lloyd's algorithm from stated seeds, the proof
  by enumeration that each sub-codebook is the best possible, the codes, the look-up tables of a query,
  the asymmetric and symmetric estimates against the true distances, the quantization error and its
  split over subspaces, the identity "mean squared distance = mean squared estimate + MSE", both error
  bounds, the memory arithmetic, the eigenvalue allocation on four eigenvalues, and the orthogonal
  Procrustes solution checked against random orthogonal matrices.

GloVe parts (vecdata; seeds 0 to 29; sub-quantizer j of a product quantizer with seed s is trained by
ivf.kmeans with seed 1000 s + j, 20 iterations; training vectors are drawn by default_rng(10_000 + s)):
  --part main    399,000 base vectors, M = 10, k* = 256, trained on 50,000 base vectors. Per seed: MSE,
                 recall@10 of the ten best by asymmetric distance, and the share of the true ten found in
                 the R best by asymmetric distance (what re-ranking R candidates returns). Seed 0 also:
                 the error bound and the mean identity on real data, the table look-ups checked against
                 the matrix form used for the counts, and the running query.
  --part sweep   the 50,000 most frequent base vectors, trained on 20,000 of them: (M, k*) in
                 (5,256), (10,256), (20,256), (20,16); MSE and recall@10 by asymmetric distance;
                 symmetric distance too for (10,256).
  --part opq     same 50,000 and 20,000, M = 10, k* = 256: natural order, a random rotation, parametric
                 OPQ (eigenvalue allocation) and non-parametric OPQ (20 outer iterations from the
                 parametric start); MSE and recall@10.
  --part extra   the seed-0 quantizer of part main again, all 1,000 queries (and the first 100, the most
                 frequent query words, apart): the symmetric estimate's error against the query form of
                 Theorem 2, the extra term of Theorem 3, the angle between quantization errors and the
                 direction to the query, the first- and second-order parts of the asymmetric error, the
                 base vectors' quantization error by frequency band, and the points of the page's figure.
  (no part)      Part 0, then reads data/product-quantization.json and checks every number on the page.

Every part saves after each seed and resumes from the saved rows. Recall counts are computed from the
identity "asymmetric estimate = distance to the reconstruction" with one matrix product per batch of
queries (float32); a recomputation under another NumPy or BLAS can differ in a count by a near-tie,
so the committed JSON, not a rerun, is what the page is checked against.
The inverted file with compressed lists (IVFADC) is measured in benchmarking-vector-indexes.py.

Runtime depends heavily on the load of the shared machine: on 2026-11-17, about 2 to 4 minutes per
seed for each part. NumPy only; either Python (the committed results were produced by the system
Python 3.13 with NumPy 2.2.5).
"""
import vecdata  # first: caps the BLAS threads

import itertools
import json
import math
import os
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ivf  # noqa: E402
import pq  # noqa: E402

SLUG = 'product-quantization'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / f'{SLUG}.json'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
SEEDS = list(range(30))
if os.environ.get('VEC_QUICK'):
    SEEDS = [0, 1]
    OUT = Path(os.environ['VEC_QUICK']) / f'{SLUG}.quick.json'
RUN_QUERY = 'neighborhood'
RS = [10, 20, 50, 100, 200, 500, 1000]


def half_up(value, places):
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def quantile(values, qq):
    c = sorted(Fr(v) for v in values)
    pos = Fr(len(c) - 1) * qq
    lo = math.floor(pos)
    hi = min(lo + 1, len(c) - 1)
    return c[lo] + (c[hi] - c[lo]) * (pos - lo)


def med_iqr(values):
    return quantile(values, Fr(1, 2)), quantile(values, Fr(1, 4)), quantile(values, Fr(3, 4))


# ---------------------------------------------------------------- part 0: the worked example

Y = [(0, 0, 1, 6), (1, 2, 5, 1), (3, 1, 2, 8), (0, 1, 6, 3),
     (6, 5, 3, 5), (8, 4, 8, 0), (7, 7, 2, 5), (7, 4, 5, 0)]
X = (2, 2, 4, 4)


def sq(a, b):
    return sum((Fr(u) - Fr(v)) ** 2 for u, v in zip(a, b))


def lloyd(points, seeds):
    """Lloyd's algorithm in exact arithmetic; a tie goes to the lower-numbered centroid.
    Returns (centroids, assignment, list of assignments per iteration)."""
    cent = [tuple(Fr(v) for v in points[s]) for s in seeds]
    trace = []
    while True:
        assign = [min(range(len(cent)), key=lambda c: (sq(p, cent[c]), c)) for p in points]
        if trace and assign == trace[-1]:
            return cent, assign, trace
        trace.append(assign)
        for c in range(len(cent)):
            members = [p for p, a in zip(points, assign) if a == c]
            if members:
                cent[c] = tuple(sum(Fr(m[t]) for m in members) / len(members) for t in range(len(points[0])))


def rss_of(points, groups):
    total = Fr(0)
    for g in groups:
        mean = tuple(sum(Fr(points[i][t]) for i in g) / len(g) for t in range(len(points[0])))
        total += sum(sq(points[i], mean) for i in g)
    return total


def worked_example():
    out = {}
    sub = [[y[:2] for y in Y], [y[2:] for y in Y]]
    seeds = [(0, 4), (0, 1)]                                # y1, y5 for the first half; y1, y2 for the second
    books, codes, rss = [], [], []
    for j in range(2):
        cent, assign, trace = lloyd(sub[j], seeds[j])
        assert len(trace) == 1                              # the first assignment is already the fixed point
        books.append(cent)
        codes.append(assign)
        r = sum(sq(p, cent[a]) for p, a in zip(sub[j], assign))
        rss.append(r)
        # best split into two nonempty clusters, by enumeration of all 127
        best = min(rss_of(sub[j], [[i for i in range(8) if m >> i & 1], [i for i in range(8) if not m >> i & 1]])
                   for m in range(1, 255) if m & 1)
        assert best == r, (j, best, r)
    assert books[0] == [(1, 1), (7, 5)] and books[1] == [(2, 6), (6, 1)]
    assert codes[0] == [0, 0, 0, 0, 1, 1, 1, 1] and codes[1] == [0, 1, 0, 1, 0, 1, 0, 1]
    assert rss == [16, 20]
    out['rss'] = [int(r) for r in rss]
    # the second half, started badly from y1 and y3, reaches the same codebook in three assignment steps
    cent_b, assign_b, trace_b = lloyd(sub[1], (0, 2))
    assert sorted(cent_b) == sorted(books[1]) and len(trace_b) == 3
    assert trace_b[0] == [0, 0, 1, 0, 0, 0, 0, 0]
    assert trace_b[1] == [1, 0, 1, 0, 0, 0, 1, 0]
    assert trace_b[2] == [1, 0, 1, 0, 1, 0, 1, 0]
    # per-vector squared errors in each half
    err = [[sq(sub[j][i], books[j][codes[j][i]]) for i in range(8)] for j in range(2)]
    assert err[0] == [2, 1, 4, 1, 1, 2, 4, 1] and err[1] == [1, 1, 4, 4, 2, 5, 1, 2]
    mse_parts = [Fr(sum(e), 8) for e in err]
    mse = sum(mse_parts)
    assert mse_parts == [2, Fr(5, 2)] and mse == Fr(9, 2)
    # reconstruction and the whole-vector error: the error of the product is the sum over the halves
    rec = [books[0][codes[0][i]] + books[1][codes[1][i]] for i in range(8)]
    assert all(sq(Y[i], rec[i]) == err[0][i] + err[1][i] for i in range(8))
    assert Fr(sum(sq(Y[i], rec[i]) for i in range(8)), 8) == mse
    # the nearest of the four product centroids is the concatenation of the nearest halves
    prod = [books[0][a] + books[1][b] for a in range(2) for b in range(2)]
    for i in range(8):
        best = min(range(4), key=lambda c: (sq(Y[i], prod[c]), c))
        assert best == 2 * codes[0][i] + codes[1][i]
    # ... and so for every point of a grid, not only the eight
    for p in itertools.product(range(-1, 10), repeat=4):
        best = min(range(4), key=lambda c: (sq(p, prod[c]), c))
        a = min(range(2), key=lambda c: (sq(p[:2], books[0][c]), c))
        b = min(range(2), key=lambda c: (sq(p[2:], books[1][c]), c))
        assert best == 2 * a + b

    # the query: look-up tables, asymmetric estimates, true distances
    T = [[sq(X[:2], c) for c in books[0]], [sq(X[2:], c) for c in books[1]]]
    assert T == [[2, 34], [8, 13]]
    adc = [T[0][codes[0][i]] + T[1][codes[1][i]] for i in range(8)]
    true = [sq(X, y) for y in Y]
    assert adc == [10, 15, 10, 15, 42, 47, 42, 47]
    assert true == [21, 11, 22, 10, 27, 72, 55, 46]
    assert all(adc[i] == sq(X, rec[i]) for i in range(8))    # the estimate is the distance to the reconstruction
    order_true = sorted(range(8), key=lambda i: (true[i], i))
    order_adc = sorted(range(8), key=lambda i: (adc[i], i))
    assert [i + 1 for i in order_true] == [4, 2, 1, 3, 5, 8, 7, 6]
    assert [i + 1 for i in order_adc] == [1, 3, 2, 4, 5, 7, 6, 8]
    assert len(set(adc)) == 4
    assert set(order_adc[:2]) & set(order_true[:2]) == set()          # recall@2 of the raw estimate is 0
    short = sorted(order_adc[:4], key=lambda i: (true[i], i))
    assert short[:2] == order_true[:2]                                 # re-ranking four candidates repairs it
    # symmetric: the query is encoded too
    xc = [min(range(2), key=lambda c: (T[j][c], c)) for j in range(2)]
    assert xc == [0, 0]
    S = [[[sq(a, b) for b in books[j]] for a in books[j]] for j in range(2)]
    assert S[0][0][1] == 52 and S[1][0][1] == 41
    sdc = [S[0][xc[0]][codes[0][i]] + S[1][xc[1]][codes[1][i]] for i in range(8)]
    assert sdc == [0, 41, 0, 41, 52, 93, 52, 93]
    # the mean identity: mean true squared distance = mean squared estimate + MSE
    assert Fr(sum(true), 8) == 33 and Fr(sum(adc), 8) == Fr(57, 2) and Fr(sum(true), 8) == Fr(sum(adc), 8) + mse
    # per sub-code version of the same identity (first half, code 1; then the rest)
    for j in range(2):
        for c in range(2):
            members = [i for i in range(8) if codes[j][i] == c]
            xi = Fr(sum(err[j][i] for i in members), len(members))
            lhs = Fr(sum(sq(X[2 * j:2 * j + 2], sub[j][i]) for i in members), len(members))
            assert lhs == T[j][c] + xi
    xi_11 = Fr(sum(err[0][i] for i in range(4)), 4)
    assert xi_11 == 2 and Fr(sum(sq(X[:2], sub[0][i]) for i in range(4)), 4) == 4
    # it fails for one product cell taken alone (y1 and y3 share the code (1, 1)): the paper's corrected
    # estimate 10 + 2 + 2 = 14 is not their mean squared distance 21.5
    xi_21 = Fr(sum(err[1][i] for i in (0, 2, 4, 6)), 4)
    assert xi_21 == 2 and Fr(true[0] + true[2], 2) == Fr(43, 2) and adc[0] + xi_11 + xi_21 == 14
    # the error bound of the asymmetric estimate (unsquared distances), for this query
    msde = sum((math.sqrt(true[i]) - math.sqrt(adc[i])) ** 2 for i in range(8)) / 8
    out['msde_adc'] = msde
    assert msde <= float(mse)
    out['dist_true'] = [math.sqrt(t) for t in true]
    out['dist_adc'] = [math.sqrt(t) for t in adc]
    # pointwise: |d - d~| <= |y - q(y)|
    for i in range(8):
        assert abs(math.sqrt(true[i]) - math.sqrt(adc[i])) <= math.sqrt(err[0][i] + err[1][i]) + 1e-12
    # symmetric bound over all 64 ordered pairs of the eight vectors: mean (d - d^)^2 <= 2 MSE,
    # because the errors y - q(y) average to the zero vector
    e = [tuple(Fr(Y[i][t]) - rec[i][t] for t in range(4)) for i in range(8)]
    assert all(sum(v[t] for v in e) == 0 for t in range(4))
    tot, tot_e = 0.0, Fr(0)
    for a in range(8):
        for b in range(8):
            d = math.sqrt(sq(Y[a], Y[b]))
            dh = math.sqrt(sq(rec[a], rec[b]))
            tot += (d - dh) ** 2
            tot_e += sum((e[a][t] - e[b][t]) ** 2 for t in range(4))
            assert abs(d - dh) <= math.sqrt(sum((e[a][t] - e[b][t]) ** 2 for t in range(4))) + 1e-12
    assert tot_e / 64 == 2 * mse
    out['msde_sdc_pairs'] = tot / 64
    assert tot / 64 <= float(2 * mse)
    # Theorem 2 for a query: mean over the eight of (d - d^)^2 <= |q - Q(q)|^2 + MSE (centroids are means)
    def sdc_query(qv):
        qc = [min(range(2), key=lambda c: (sq(qv[2 * j:2 * j + 2], books[j][c]), c)) for j in range(2)]
        qrec = books[0][qc[0]] + books[1][qc[1]]
        eq2 = sq(qv, qrec)
        mean = sum((math.sqrt(sq(qv, Y[i])) - math.sqrt(sq(qrec, rec[i]))) ** 2 for i in range(8)) / 8
        exact = Fr(sum(sq(tuple(Fr(qv[t]) - qrec[t] for t in range(4)), e[i]) for i in range(8)), 8)
        assert exact == eq2 + mse and mean <= float(exact)
        return qrec, eq2, mean
    qrec, eq2, mean = sdc_query(X)
    assert qrec == (1, 1, 2, 6) and eq2 == 10 and eq2 + mse == Fr(29, 2)
    out['sdc_query_mean'] = mean
    qrec, eq2, mean = sdc_query((6, 6, 3, 6))
    assert qrec == (7, 5, 2, 6) and eq2 == 3
    out['sdc_query2_mean'] = mean

    # Worked problem 1: a new vector
    z = (5, 3, 4, 2)
    assert [sq(z[:2], c) for c in books[0]] == [20, 8] and [sq(z[2:], c) for c in books[1]] == [20, 5]
    zc = [min(range(2), key=lambda c: (sq(z[2 * j:2 * j + 2], books[j][c]), c)) for j in range(2)]
    assert zc == [1, 1] and books[0][1] + books[1][1] == (7, 5, 6, 1)
    assert sq(z, books[0][1] + books[1][1]) == 13 and max(err[0][i] + err[1][i] for i in range(8)) == 8
    # Worked problem 2: a second query
    X2 = (6, 6, 3, 6)
    T2 = [[sq(X2[:2], c) for c in books[0]], [sq(X2[2:], c) for c in books[1]]]
    assert T2 == [[50, 2], [1, 34]]
    adc2 = [T2[0][codes[0][i]] + T2[1][codes[1][i]] for i in range(8)]
    true2 = [sq(X2, y) for y in Y]
    assert adc2 == [51, 84, 51, 84, 3, 36, 3, 36] and true2 == [76, 70, 39, 79, 2, 69, 4, 45]
    assert sorted(range(8), key=lambda i: (true2[i], i))[:2] == [4, 6]
    assert sorted(range(8), key=lambda i: (adc2[i], i))[:2] == [4, 6]
    assert sum(true2) == 384 and sum(adc2) == 348 and Fr(384 - 348, 8) == mse
    assert err[0][4] + err[1][4] == 3 and err[0][6] + err[1][6] == 5
    # Worked problem 3: memory for the site's passages (11,264 vectors of 384 dimensions), M = 48, k* = 256
    n_site, m_site = 11_264, 384
    assert m_site * 4 == 1536 and n_site * 1536 == 17_301_504 and n_site * 48 == 540_672
    assert 256 * m_site == 98_304 and 98_304 * 4 == 393_216 and 540_672 + 393_216 == 933_888
    out['site_factor'] = 17_301_504 / 933_888
    out['site_codebook_share'] = 393_216 / 933_888
    assert 1536 // 48 == 32
    out['million_total_mb'] = (1_000_000 * 48 + 393_216) / 1e6
    out['million_factor'] = 1_000_000 * 1536 / (1_000_000 * 48 + 393_216)
    assert round(out['site_factor'], 1) == 18.5 and round(100 * out['site_codebook_share']) == 42
    assert round(out['million_total_mb'], 1) == 48.4 and round(out['million_factor'], 1) == 31.7

    # memory arithmetic
    assert 4 * 32 == 128 and 2 * 1 == 2 and 128 // 2 == 64
    assert 100 * 32 == 3200 and 3200 // 8 == 400 and 10 * 8 == 80 and 3200 // 80 == 40
    assert 399_000 * 400 == 159_600_000 and 399_000 * 10 == 3_990_000
    assert 10 * 256 * 10 == 25_600 and 25_600 * 4 == 102_400
    assert 256 ** 10 == 2 ** 80
    out['two80'] = float(2 ** 80)
    out['two80_floats_bytes'] = float(2 ** 80 * 100 * 4)
    assert f'{2 ** 80:,}' == '1,208,925,819,614,629,174,706,176'
    # equal budget of 80 bits: (M, k*) = (10, 256) and (20, 16); tables hold M k* entries
    assert 10 * math.log2(256) == 80 and 20 * math.log2(16) == 80
    assert 10 * 256 == 2560 and 20 * 16 == 320

    # eigenvalue allocation on eigenvalues 8, 4, 2, 1 into two buckets of two
    ev = [8, 4, 2, 1]
    buckets, prod_ = [[], []], [Fr(1), Fr(1)]
    for v in ev:
        b = min((t for t in range(2) if len(buckets[t]) < 2), key=lambda t: (prod_[t], t))
        buckets[b].append(v)
        prod_[b] *= v
    assert buckets == [[8, 1], [4, 2]] and prod_ == [8, 8]
    natural = math.sqrt(8 * 4) + math.sqrt(2 * 1)
    balanced = math.sqrt(8) + math.sqrt(8)
    lower = 2 * (8 * 4 * 2 * 1) ** 0.25
    out['alloc'] = dict(natural=natural, balanced=balanced, lower=lower)
    assert abs(balanced - lower) < 1e-12 and natural > balanced
    # the same through pq.eigenvalue_allocation on data with that covariance
    rng = np.random.default_rng(0)
    Z = rng.standard_normal((4000, 4)) * np.sqrt(np.array(ev, dtype=float))
    Z -= Z.mean(axis=0)
    R, w = pq.eigenvalue_allocation(Z, 2)
    assert np.allclose(R @ R.T, np.eye(4), atol=1e-12)
    assert abs(np.prod(w[:2]) / np.prod(w[2:]) - 1) < 0.25

    # orthogonal Procrustes: R = V U^T from the SVD of A^T B beats every one of 2,000 random orthogonal
    # matrices, and equals the true rotation when B is an exact rotation of A
    A = rng.standard_normal((50, 6))
    R0 = np.linalg.qr(rng.standard_normal((6, 6)))[0]
    assert np.allclose(pq.procrustes(A, A @ R0.T), R0, atol=1e-10)
    B = A @ R0.T + 0.3 * rng.standard_normal((50, 6))
    Rb = pq.procrustes(A, B)
    assert np.allclose(Rb @ Rb.T, np.eye(6), atol=1e-12)
    best = ((A @ Rb.T - B) ** 2).sum()
    for _ in range(2000):
        Rr = np.linalg.qr(rng.standard_normal((6, 6)))[0]
        assert ((A @ Rr.T - B) ** 2).sum() >= best - 1e-9
    return out


# ---------------------------------------------------------------- GloVe parts

def sample(ds, n, seed):
    rng = np.random.default_rng(10_000 + seed)
    return ds.base[np.sort(rng.choice(ds.n, n, replace=False))]


def estimate_rows(index, Q, mode='adc', batch=100):
    """Squared estimated distances from each query to every base vector, a batch of queries at a time.

    The asymmetric estimate of equation 13 equals the squared distance from the query to the
    reconstruction q(y) (proved in the article and asserted against the look-up tables in main_seed0), so
    it is computed here for all queries at once as |x|^2 - 2 x.q(y) + |q(y)|^2 with one matrix product
    over the DISTINCT codes, which NumPy does far faster than a billion table look-ups. Vectors with the
    same code get exactly the same value. For the symmetric estimate the query is replaced by its own
    reconstruction."""
    p = index.pq
    codes = np.ascontiguousarray(index.codes)
    packed = codes.view([('', codes.dtype)] * codes.shape[1]).ravel()
    _, first, inverse = np.unique(packed, return_index=True, return_inverse=True)
    rec = p.decode(codes[first]).astype(np.float32)                   # distinct reconstructions
    r2 = ivf.sq_norms(rec).astype(np.float32)
    Q = np.asarray(Q, dtype=np.float32)
    if mode == 'sdc':
        Q = p.decode(p.encode(Q)).astype(np.float32)
    q2 = ivf.sq_norms(Q).astype(np.float32)
    recT = np.ascontiguousarray(rec.T)
    for s in range(0, len(Q), batch):
        g = Q[s:s + batch] @ recT                                     # float32 throughout
        g *= -2.0
        g += r2[None, :]
        g += q2[s:s + batch, None]
        yield s, g[:, inverse.ravel()]


def scan_stats(index, ds, mode='adc', rs=RS):
    """Hits of the true ten inside the R best by estimated distance, for every R in rs (R = 10 is the
    recall@10 of the raw estimate; larger R is what re-ranking R candidates by exact distance returns),
    and for how many queries the true nearest neighbor is among the best 1, 10, 100, 1000.
    Ties (equal estimates: vectors with the same code) are broken by the lower id."""
    truth10 = ds.gt_ids[:, :10].astype(np.int64)
    top = max(rs)
    hits = {R: 0 for R in rs}
    nn = {R: 0 for R in (1, 10, 100, 1000) if R <= top}
    ids = np.arange(ds.n)
    for s, D in estimate_rows(index, ds.queries, mode):
        for r in range(len(D)):
            i = s + r
            short, _ = pq.smallest(D[r], ids, top)
            pos = {int(v): t for t, v in enumerate(short)}
            ranks = [pos[int(v)] for v in truth10[i] if int(v) in pos]
            for R in rs:
                hits[R] += sum(1 for t in ranks if t < R)
            p1 = pos.get(int(truth10[i, 0]))
            for R in nn:
                nn[R] += int(p1 is not None and p1 < R)
    return hits, nn


def resume(data, part, fresh_meta):
    """The stored block of a part (rows keyed by seed are kept, so an interrupted run resumes)."""
    block = data.setdefault(part, {})
    for k, v in fresh_meta.items():
        assert block.setdefault(k, v) == v, (part, k)
    return block


def part_main(ds, data):
    block = resume(data, 'main', dict(n=ds.n, M=10, ks=256, train=50_000))
    rows = block.setdefault('runs', [])
    t0 = time.time()
    for seed in SEEDS:
        if any(r['seed'] == seed for r in rows) and (seed != 0 or 'seed0' in block):
            continue
        tr = sample(ds, 50_000, seed)
        index = pq.build(ds.base, M=10, ks=256, seed=seed, train=tr)
        mse, parts = index.pq.mse(ds.base, index.codes)
        hits, nn = scan_stats(index, ds)
        if seed == 0:
            block['seed0'] = main_seed0(ds, index, hits)
            block['nbytes'], block['codebook_bytes'] = index.nbytes(), index.pq.codebook_nbytes()
        rows[:] = [r for r in rows if r['seed'] != seed]
        rows.append(dict(seed=seed, mse=mse, parts=parts, train_mse=float(index.pq.train_mse.sum()),
                         hits={str(R): v for R, v in hits.items()}, nn={str(R): v for R, v in nn.items()}))
        rows.sort(key=lambda r: r['seed'])
        save(data)
        print(f'main seed {seed}: mse {mse:.4f} recall@10 {hits[10] / 10000:.3f} within 100 {hits[100] / 10000:.3f} '
              f'{time.time() - t0:.0f} s', flush=True)


def main_seed0(ds, index, hits):
    """Bound, mean identity, table look-ups against the matrix form, and the running query, for the
    seed-0 quantizer on the full base."""
    out = {}
    B = ds.base.astype(np.float64)
    rec = index.pq.decode(index.codes).astype(np.float64)
    err2 = ((B - rec) ** 2).sum(axis=1)                         # |y - q(y)|^2
    mse = float(err2.mean())
    out['mse'] = mse
    out['rms_error'] = math.sqrt(mse)
    truth10 = ds.gt_ids[:, :10].astype(np.int64)
    msde, bias, viol, table_hits, matrix_hits, maxdiff = [], [], 0, 0, 0, 0.0
    nq = 100
    b2 = np.einsum('ij,ij->i', B, B)
    matrix = {}
    for s, D in estimate_rows(index, ds.queries[:nq]):
        for r in range(len(D)):
            matrix[s + r] = D[r]
    t_table = 0.0
    for i in range(nq):
        q = ds.queries[i].astype(np.float64)
        d2 = np.maximum(b2 - 2.0 * (B @ q) + q @ q, 0)
        t = time.perf_counter()
        e2 = index.estimates(ds.queries[i], 'adc')                # the M look-ups and adds per code
        t_table += time.perf_counter() - t
        maxdiff = max(maxdiff, float(np.abs(e2 - matrix[i]).max()))
        top_t, _ = pq.smallest(e2, index.ids, 10)
        top_m, _ = pq.smallest(matrix[i], index.ids, 10)
        table_hits += len(set(map(int, top_t)) & set(map(int, truth10[i])))
        matrix_hits += len(set(map(int, top_m)) & set(map(int, truth10[i])))
        diff = np.sqrt(d2) - np.sqrt(np.maximum(e2, 0))
        viol += int((np.abs(diff) > np.sqrt(err2) + 1e-5).sum())  # pointwise |d - d~| <= |y - q(y)|
        msde.append(float((diff ** 2).mean()))
        bias.append(float((d2 - e2).mean()))
    assert viol == 0
    assert max(msde) <= mse
    assert maxdiff < 1e-4 and abs(table_hits - matrix_hits) <= 2, (maxdiff, table_hits, matrix_hits)
    out['table_vs_matrix_maxdiff'] = maxdiff
    out['table_hits_100'] = table_hits
    out['matrix_hits_100'] = matrix_hits
    out['table_ms_per_query'] = 1000 * t_table / nq
    out['msde_mean'] = float(np.mean(msde))
    out['msde_max'] = float(np.max(msde))
    out['bias_mean'] = float(np.mean(bias))                      # mean over base of d^2 - d~^2, per query
    out['bias_min'], out['bias_max'] = float(np.min(bias)), float(np.max(bias))
    # the identity is exact when every centroid is the mean of the base sub-vectors it encodes; these
    # centroids were learned on a sample, so the mean error vector is not exactly zero
    out['mean_error_norm'] = float(np.linalg.norm((B - rec).mean(axis=0)))
    # the running query
    qi = ds.query_words.index(RUN_QUERY)
    d = index.estimates(ds.queries[qi], 'adc')
    short, dd = pq.smallest(d, index.ids, 1000)
    truth = [int(v) for v in ds.gt_ids[qi, :10]]
    pos = {int(v): p for p, v in enumerate(short)}
    out['query'] = dict(
        word=RUN_QUERY,
        adc_top10=[dict(word=ds.base_words[int(v)], est=float(math.sqrt(max(dd[p], 0))),
                        true=float(math.sqrt(((B[int(v)] - ds.queries[qi].astype(np.float64)) ** 2).sum())),
                        is_true=int(v) in truth) for p, v in enumerate(short[:10])],
        true_top10=[dict(word=ds.base_words[v], true=float(ds.gt_dist[qi, j]),
                         est=float(math.sqrt(max(d[v], 0))), adc_rank=pos.get(v, -1) + 1)
                    for j, v in enumerate(truth)],
        code_of_first=[int(c) for c in index.codes[truth[0]]],
    )
    codes = np.ascontiguousarray(index.codes)
    packed = codes.view([('', codes.dtype)] * codes.shape[1]).ravel()
    out['distinct_codes'] = int(len(np.unique(packed)))
    return out


def part_extra(ds, data):
    """Seed-0 quantizer on the full base (the one of part main), all 1,000 queries (and the first 100
    apart): the symmetric estimate's error against its bound for a query (Theorem 2, query form), the asymmetric error again,
    the extra term of Theorem 3 when centroids are not the means of the base sub-vectors they encode,
    the mean squared cosine between a vector's quantization error and the direction to the query, and the
    points of the figure (true distance against asymmetric estimate for the query word)."""
    assert ds.n == 399_000
    index = pq.build(ds.base, M=10, ks=256, seed=0, train=sample(ds, 50_000, 0))
    p = index.pq
    B = ds.base.astype(np.float64)
    rec = p.decode(index.codes).astype(np.float64)
    E = B - rec
    err2 = np.einsum('ij,ij->i', E, E)
    mse = float(err2.mean())
    assert abs(mse - data['main']['seed0']['mse']) < 1e-9          # the same quantizer as part main
    ebar = E.mean(axis=0)
    b2 = np.einsum('ij,ij->i', B, B)
    r2 = np.einsum('ij,ij->i', rec, rec)
    # per (j, i): number of base sub-vectors encoded by centroid i of block j, and their mean
    C = p.codebooks.astype(np.float64)
    shift = np.zeros_like(C)                                         # c_{j,i} - m_S
    counts = np.zeros(C.shape[:2])
    for j in range(p.M):
        sub = B[:, j * p.dsub:(j + 1) * p.dsub]
        cnt = np.bincount(index.codes[:, j], minlength=p.ks)
        sums = np.zeros((p.ks, p.dsub))
        np.add.at(sums, index.codes[:, j], sub)
        nz = cnt > 0
        shift[j][nz] = C[j][nz] - sums[nz] / cnt[nz, None]
        counts[j] = cnt
    nq = len(ds.queries)
    rows = dict(adc=[], sdc=[], eq2=[], bound=[], bound_means=[], bound_any=[], term=[], bias=[], cos2=[],
                first=[], second=[])
    for i in range(nq):
        q = ds.queries[i].astype(np.float64)
        d = np.sqrt(np.maximum(b2 - 2.0 * (B @ q) + q @ q, 0))
        qr = p.decode(p.encode(ds.queries[i][None, :]))[0].astype(np.float64)       # Q(q)
        eq = q - qr
        adc2 = np.maximum(r2 - 2.0 * (rec @ q) + q @ q, 0)
        sdc2 = np.maximum(r2 - 2.0 * (rec @ qr) + qr @ qr, 0)
        rows['adc'].append(float(((d - np.sqrt(adc2)) ** 2).mean()))
        rows['sdc'].append(float(((d - np.sqrt(sdc2)) ** 2).mean()))
        rows['eq2'].append(float(eq @ eq))
        exact_rhs = float(eq @ eq - 2.0 * eq @ ebar + mse)                       # mean of |e_q - e_n|^2
        assert rows['sdc'][-1] <= exact_rhs + 1e-9
        rows['bound'].append(exact_rhs)
        rows['bound_means'].append(float(eq @ eq + mse))
        rows['bound_any'].append(float((math.sqrt(eq @ eq) + math.sqrt(mse)) ** 2))
        assert exact_rhs <= rows['bound_any'][-1] + 1e-9
        # Theorem 3 with centroids that are not the means: mean d^2 - mean d~^2 = MSE + term
        qs = q.reshape(p.M, 1, p.dsub)
        term = float(2.0 * np.einsum('ji,jid,jid->', counts, qs - C, shift) / ds.n)
        bias = float((d ** 2 - adc2).mean())
        assert abs(bias - (mse + term)) < 1e-9, (bias, mse, term)
        rows['term'].append(term)
        rows['bias'].append(bias)
        u = q[None, :] - rec
        un = np.sqrt(np.einsum('ij,ij->i', u, u))
        cos = np.einsum('ij,ij->i', E, u) / (np.sqrt(err2) * un)
        rows['cos2'].append(float(np.sum(cos ** 2 * err2) / err2.sum()))        # error-weighted mean cos^2
        # d - d~ to first order is -(e . u) with u the unit vector from Q(x) to q; to second order, for an
        # error at right angles to u, it is |e|^2 / (2 d~)
        rows['first'].append(float((cos ** 2 * err2).mean()))
        rows['second'].append(float(((err2 / (2.0 * un)) ** 2).mean()))
    main0 = data['main']['seed0']
    assert abs(float(np.mean(rows['adc'][:100])) - main0['msde_mean']) < 1e-6
    f100 = {k: float(np.mean(v[:100])) for k, v in rows.items()}
    bands = {'0-10000': float(err2[:10_000].mean()), '10000-100000': float(err2[10_000:100_000].mean()),
             '100000-399000': float(err2[100_000:].mean())}
    out = dict(mse=mse, queries=nq, ebar_norm=float(np.linalg.norm(ebar)),
               adc_mean=float(np.mean(rows['adc'])), sdc_mean=float(np.mean(rows['sdc'])),
               sdc_max=float(np.max(rows['sdc'])), eq2_mean=float(np.mean(rows['eq2'])),
               bound_means_mean=float(np.mean(rows['bound_means'])),
               sdc_over_bound_max=float(np.max(np.array(rows['sdc']) / np.array(rows['bound_means']))),
               sdc_over_adc=float(np.mean(rows['sdc']) / np.mean(rows['adc'])),
               term_mean=float(np.mean(rows['term'])), bias_mean=float(np.mean(rows['bias'])),
               cos2_mean=float(np.mean(rows['cos2'])),
               bound_mean=float(np.mean(rows['bound'])),
               sdc_over_general_bound_max=float(np.max(np.array(rows['sdc']) / np.array(rows['bound']))),
               bound_gap_max=float(np.max(np.abs(np.array(rows['bound']) - np.array(rows['bound_means'])))),
               first_order_mean=float(np.mean(rows['first'])), second_order_mean=float(np.mean(rows['second'])),
               first100=f100, first100_sdc_over_adc=f100['sdc'] / f100['adc'],
               first100_sdc_over_bound_max=float(np.max(np.array(rows['sdc'][:100]) / np.array(rows['bound'][:100]))),
               eq2_first100=f100['eq2'], eq2_rest=float(np.mean(rows['eq2'][100:])), base_error_bands=bands,
               first_query_row=int(ds.query_rows[0]), hundredth_query_row=int(ds.query_rows[99]))
    # the figure: the query word against a fixed sample of the base, its true ten and the ten best by estimate
    qi = ds.query_words.index(RUN_QUERY)
    q = ds.queries[qi].astype(np.float64)
    d = np.sqrt(np.maximum(b2 - 2.0 * (B @ q) + q @ q, 0))
    est = np.sqrt(np.maximum(index.estimates(ds.queries[qi], 'adc'), 0))
    samp = np.sort(np.random.default_rng(20261117).choice(ds.n, 4000, replace=False))
    truth = [int(v) for v in ds.gt_ids[qi, :10]]
    top, _ = pq.smallest(est ** 2, index.ids, 10)
    out['figure'] = dict(
        word=RUN_QUERY,
        sample=[[round(float(d[i]), 4), round(float(est[i]), 4)] for i in samp],
        truth=[[round(float(d[i]), 4), round(float(est[i]), 4)] for i in truth],
        best=[[round(float(d[i]), 4), round(float(est[i]), 4)] for i in map(int, top)],
        rms_error=math.sqrt(mse),
        mean_true2=float((d ** 2).mean()), mean_est2=float((est ** 2).mean()),
        below_diagonal=float((est < d).mean()),
        max_abs_diff=float(np.abs(d - est).max()))
    data['extra'] = out
    save(data)
    print('extra:', {k: v for k, v in out.items() if k != 'figure'})
    print('figure:', {k: v for k, v in out['figure'].items() if k not in ('sample',)})


SWEEP = [(5, 256), (10, 256), (20, 256), (20, 16)]


def part_sweep(ds, data):
    assert ds.n == 50_000
    block = resume(data, 'sweep', dict(n=ds.n, train=20_000))
    res = block.setdefault('configs', {})
    t0 = time.time()
    for seed in SEEDS:
        if all(any(r['seed'] == seed for r in res.get(f'{M}x{ks}', [])) for M, ks in SWEEP):
            continue
        tr = sample(ds, 20_000, seed)
        for M, ks in SWEEP:
            index = pq.build(ds.base, M=M, ks=ks, seed=seed, train=tr)
            mse, _ = index.pq.mse(ds.base, index.codes)
            hits, nn = scan_stats(index, ds, rs=[10, 100])
            row = dict(seed=seed, mse=mse, hits10=hits[10], hits100=hits[100], nn1=nn[1], nn10=nn[10], nn100=nn[100])
            if (M, ks) == (10, 256):
                h2, _ = scan_stats(index, ds, mode='sdc', rs=[10, 100])
                row['sdc10'], row['sdc100'] = h2[10], h2[100]
            rows = res.setdefault(f'{M}x{ks}', [])
            rows[:] = [r for r in rows if r['seed'] != seed] + [row]
            rows.sort(key=lambda r: r['seed'])
        save(data)
        print(f'sweep seed {seed}: {time.time() - t0:.0f} s', flush=True)


OPQ_KINDS = ('natural', 'random', 'parametric', 'nonparametric')


def part_opq(ds, data):
    assert ds.n == 50_000
    M, ks = 10, 256
    block = resume(data, 'opq', dict(n=ds.n, train=20_000, M=M, ks=ks, outer=20))
    res = block.setdefault('runs', {k: [] for k in OPQ_KINDS})
    t0 = time.time()
    for seed in SEEDS:
        if all(any(r['seed'] == seed for r in res[k]) for k in OPQ_KINDS) and (seed != 0 or 'eigen0' in block):
            continue
        tr = sample(ds, 20_000, seed)
        Rp, w = pq.eigenvalue_allocation(tr, M)
        Rr = np.linalg.qr(np.random.default_rng(20_000 + seed).standard_normal((ds.d, ds.d)))[0]
        qn, hist = pq.opq_nonparametric(tr, M, ks, seed=seed, outer=20, init=Rp)
        if seed == 0:
            block['history0'] = hist
            logp = np.log(w).reshape(M, -1).sum(axis=1)
            cov = np.cov(tr.astype(np.float64), rowvar=False)
            nat = [float(np.linalg.slogdet(cov[j * 10:(j + 1) * 10, j * 10:(j + 1) * 10])[1]) for j in range(M)]
            block['eigen0'] = dict(
                largest=float(w.max()), smallest=float(w.min()),
                bucket_logdet=[float(v) for v in logp], natural_logdet=nat,
                objective=float(np.exp(logp * M / ds.d).sum()),
                natural_objective=float(np.exp(np.array(nat) * M / ds.d).sum()),
                lower=float(M * np.exp(np.log(w).sum() / ds.d)),
                trace=float(w.sum()))
        for name, R in (('natural', None), ('random', Rr), ('parametric', Rp), ('nonparametric', qn.R)):
            if name == 'nonparametric':
                index = pq.PQIndex(qn, qn.encode(ds.base))
            else:
                index = pq.build(ds.base, M=M, ks=ks, seed=seed, train=tr, rotation=R)
            mse, parts = index.pq.mse(ds.base, index.codes)
            hits, _ = scan_stats(index, ds, rs=[10, 100])
            row = dict(seed=seed, mse=mse, hits10=hits[10], hits100=hits[100],
                       part_min=min(parts), part_max=max(parts))
            res[name][:] = [r for r in res[name] if r['seed'] != seed] + [row]
            res[name].sort(key=lambda r: r['seed'])
        save(data)
        print(f'opq seed {seed}: ' + ' '.join(f'{k} {[r for r in v if r["seed"] == seed][0]["mse"]:.4f}/'
                                               f'{[r for r in v if r["seed"] == seed][0]["hits10"] / 10000:.3f}'
                                               for k, v in res.items()) + f' {time.time() - t0:.0f} s', flush=True)


# ---------------------------------------------------------------- page checks

def check_page(data, small):
    if not PAGE.exists():
        print('page not written yet: no page checks')
        return
    text = PAGE.read_text(encoding='utf-8')
    missing = []
    count = [0]

    def chk(value, shown, where=text):
        count[0] += 1
        if isinstance(value, Fr):
            places = len(shown.replace('%', '').split('.')[1]) if '.' in shown else 0
            got = half_up(value, places)
        elif isinstance(value, int):
            got = f'{value:,}'
        else:
            places = len(shown.split('.')[1]) if '.' in shown else 0
            got = f'{value:,.{places}f}'
        assert got == shown.replace('%', ''), (got, shown)
        if shown not in where and shown.replace(',', '{,}') not in where:
            missing.append(shown)

    PAGE_CHECKS(chk, data, small)
    n_signs = PAGE_CHECKS_SIGNS(chk, data, text)
    assert not missing, f'computed but not on the page: {missing}'
    print(f'seed-by-seed comparisons and sign tests: {n_signs} checks; {count[0]} values checked in all')
    print(f'cross-page checks passed: {CROSS_PAGE_CHECKS(data)}')
    print('page checks passed')


def CROSS_PAGE_CHECKS(data):
    """Numbers from these runs that other pages of the part quote, computed here from the unrounded values,
    rounded half up as the other page shows them, and asserted in their sentences on that page (read from the
    library folder of this checkout). Returns the number of checks."""
    bench = (PAGE.parent / 'benchmarking-vector-indexes.md').read_text(encoding='utf-8')
    # Benchmarking Vector Indexes: the table scan of the 399,000 codes (ten lookups each), seed 0, milliseconds
    # per query, given to the nearest ten as "about 150"
    ms = half_up(Fr(data['main']['seed0']['table_ms_per_query']) / 10, 0) + '0'
    assert ms == '150', ms
    assert (f'Reading ten table entries for each of 399,000 codes took about {ms} milliseconds per query in a '
            'run of `product-quantization.py`') in bench
    return 1


def sign_test(up, down):
    """Two-sided exact sign test over the seeds; ties are dropped."""
    n, k = up + down, max(up, down)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)


def PAGE_CHECKS_SIGNS(chk, data, text):
    """Seed-by-seed counts and two-sided sign tests on the page (sweep and OPQ, 30 seeds, same training
    vectors per seed). Counts are compared with the page's phrases; p-values from the unrounded test."""
    n = 0

    def on_page(phrase):
        nonlocal n
        n += 1
        assert phrase in text, phrase

    def updown(a, b, key, lower_is_up=False):
        sa = {x['seed']: x for x in a}
        sb = {x['seed']: x for x in b}
        assert sorted(sa) == sorted(sb) == list(range(30))
        up = sum((sa[s][key[0]] < sb[s][key[1]]) if lower_is_up else (sa[s][key[0]] > sb[s][key[1]]) for s in sa)
        down = sum((sa[s][key[0]] > sb[s][key[1]]) if lower_is_up else (sa[s][key[0]] < sb[s][key[1]]) for s in sa)
        return up, down

    def p_sci(p, shown):                              # shown as '9 \\times 10^{-7}'
        nonlocal n
        n += 1
        mant, exp = f'{p:.0e}'.split('e')
        assert f'{int(mant)} \\times 10^{{{int(exp)}}}' == shown, (p, shown)
        assert f'$p = {shown}$' in text, shown

    sw = data['sweep']['configs']
    # 10 x 256 against 20 x 16: error lower in every seed, recall@10 higher in 28 and lower in 2
    assert updown(sw['10x256'], sw['20x16'], ('mse', 'mse'), lower_is_up=True) == (30, 0)
    on_page('0.352 against 0.401, in every one of the 30 seeds')
    up, down = updown(sw['10x256'], sw['20x16'], ('hits10', 'hits10'))
    assert (up, down) == (28, 2)
    on_page('in 28 of them')
    p_sci(sign_test(up, down), '9 \\times 10^{-7}')
    # symmetric against asymmetric, same codes: lower in every seed; at 80 bits against asymmetric at 40 bits
    assert updown(sw['10x256'], sw['10x256'], ('sdc10', 'hits10'), lower_is_up=True) == (30, 0)
    on_page('it is the lower in every seed')
    assert updown(sw['10x256'], sw['5x256'], ('sdc10', 'hits10')) == (14, 16)
    on_page('beat the asymmetric one at 40 bits in 14 seeds and lost in 16')
    o = data['opq']['runs']
    # rotations against the unrotated quantizer
    assert updown(o['random'], o['natural'], ('mse', 'mse')) == (30, 0)
    on_page('in all 30 seeds')
    for name in ('parametric', 'nonparametric'):
        assert updown(o[name], o['natural'], ('mse', 'mse'), lower_is_up=True) == (30, 0)
    on_page('both are below it in every one of the 30 seeds')
    up, down = updown(o['random'], o['natural'], ('hits10', 'hits10'))
    assert (up, down) == (18, 12)
    on_page('higher in 18 seeds and lower in 12')
    n += 1
    chk(sign_test(up, down), '0.36')
    up, down = updown(o['nonparametric'], o['natural'], ('hits10', 'hits10'))
    assert (up, down) == (26, 4)
    on_page('and the lower in 4')
    p_sci(sign_test(up, down), '6 \\times 10^{-5}')
    up, down = updown(o['nonparametric'], o['natural'], ('hits100', 'hits100'))
    assert (up, down) == (28, 2)
    on_page('in 28 of the 30 and the lower in 2')
    p_sci(sign_test(up, down), '9 \\times 10^{-7}')
    return n


def PAGE_CHECKS(chk, data, small):
    # opening and memory (exact arithmetic is asserted in worked_example)
    for shown in ('159,600,000', '3,990,000', '102,400', '25,600', '17,301,504', '540,672', '393,216',
                  '933,888', '98,304'):
        chk(int(shown.replace(',', '')), shown)
    chk(399_000 * 400 / 1e6, '159.6')
    chk(399_000 * 10 / 1e6, '3.99')
    chk(small['two80'] / 1e24, '1.2')
    chk(small['two80_floats_bytes'] / 1e26, '4.8')
    chk(small['site_factor'], '18.5')
    chk(100 * small['site_codebook_share'], '42')
    chk(small['million_total_mb'], '48.4')
    chk(small['million_factor'], '31.7')
    chk(17_301_504 / 1e6, '17.3')
    # the worked example (the integers of its tables are asserted in worked_example)
    chk(small['dist_true'][0], '4.583')
    chk(small['dist_adc'][0], '3.162')
    chk(small['dist_true'][0] - small['dist_adc'][0], '1.420')
    chk(math.sqrt(3), '1.732')
    chk(small['msde_adc'], '1.294')
    chk(small['msde_sdc_pairs'], '2.746')
    chk(small['sdc_query_mean'], '9.58')
    assert f"{small['sdc_query2_mean']:.2f}" == '1.89'
    chk(small['alloc']['natural'], '7.071')
    chk(small['alloc']['balanced'], '5.657')
    chk(small['alloc']['lower'], '5.657')
    PAGE_CHECKS_GLOVE(chk, data)


def PAGE_CHECKS_GLOVE(chk, data):
    main = data['main']
    runs = main['runs']
    assert len(runs) == 30 and main['n'] == 399_000 and main['train'] == 50_000

    def fmed(vals, shown, q=50):
        chk(float(np.percentile(vals, q)), shown)

    def qmed(vals, m, a=None, b=None):
        mm, aa, bb = med_iqr(vals)
        chk(mm, m)
        if a is not None:
            chk(aa, a)
            chk(bb, b)

    fmed([r['mse'] for r in runs], '0.3310')
    fmed([r['mse'] for r in runs], '0.3309', 25)
    fmed([r['mse'] for r in runs], '0.3310', 75)
    chk(math.sqrt(0.331), '0.575')
    fmed([min(r['parts']) for r in runs], '0.032')
    fmed([max(r['parts']) for r in runs], '0.035')
    for R, (m, a, b) in {10: ('0.277', '0.275', '0.280'), 20: ('0.392', '0.389', '0.394'),
                         50: ('0.553', '0.552', '0.558'), 100: ('0.675', '0.673', '0.677'),
                         200: ('0.782', '0.780', '0.784'), 500: ('0.890', '0.887', '0.891'),
                         1000: ('0.942', '0.941', '0.944')}.items():
        qmed([Fr(r['hits'][str(R)], 10000) for r in runs], m, a, b)
    mm, aa, bb = med_iqr([Fr(r['nn']['1'], 1000) for r in runs])
    chk(mm * 100, '23.4')
    chk(aa * 100, '22.4')
    chk(bb * 100, '23.9')
    chk(med_iqr([Fr(r['nn']['100'], 1000) for r in runs])[0] * 100, '84.5')
    assert abs(100 * 1000 / 399_000 - 0.25) < 0.001          # "a quarter of a percent of the base"
    ivfj = json.loads((HERE / 'data' / 'inverted-file-indexes-for-vectors.json').read_text(encoding='utf-8'))
    chk(ivfj['trace']['cert']['r1_median'], '0.737')
    chk(ivfj['trace']['cert']['r10_median'], '0.85')
    s0 = main['seed0']
    chk(s0['rms_error'], '0.575')
    chk(s0['mse'], '0.331')
    chk(s0['msde_mean'], '0.016')
    chk(s0['msde_max'], '0.017')
    assert 19 < s0['mse'] / s0['msde_mean'] < 21
    chk(s0['bias_mean'], '0.317')
    chk(s0['bias_min'], '0.316')
    chk(s0['bias_max'], '0.318')
    chk(s0['mse'] - s0['bias_mean'], '0.014')
    chk(s0['distinct_codes'], '397,505')
    chk(399_000 - s0['distinct_codes'], '1,495')
    chk(100 * 399_000 / 1e6, '39.9')
    assert s0['table_hits_100'] == s0['matrix_hits_100'] and s0['table_vs_matrix_maxdiff'] < 1e-5
    q = s0['query']
    assert [a['word'] for a in q['adc_top10']] == ['suburban', 'neighbourhood', 'suburb', 'campus', 'neighborhoods',
                                                   'mall', 'upscale', 'suburbs', 'residential', 'adjacent']
    assert sum(a['is_true'] for a in q['adc_top10']) == 5
    ranks = {t['word']: t['adc_rank'] for t in q['true_top10']}
    assert (ranks['apartment'], ranks['downtown'], ranks['city'], ranks['town'], ranks['area']) == (12, 16, 18, 28, 30)
    assert max(ranks.values()) == 30
    t0 = q['true_top10'][0]
    assert t0['word'] == 'neighborhoods'
    chk(t0['true'], '0.582')
    chk(t0['est'], '0.823')
    sub = [t for t in q['true_top10'] if t['word'] == 'suburban'][0]
    chk(sub['est'], '0.760')
    chk(sub['true'], '0.773')
    chk(main['nbytes'] / 1e6, '4.1')

    # the sweep on 50,000 vectors
    sw = data['sweep']
    assert sw['n'] == 50_000 and sw['train'] == 20_000
    rows = {'5x256': ('0.519', ('0.166', '0.156', '0.174'), ('0.508', '0.499', '0.513')),
            '10x256': ('0.352', ('0.339', '0.333', '0.344'), ('0.759', '0.755', '0.763')),
            '20x256': ('0.143', ('0.551', '0.548', '0.555'), ('0.955', '0.953', '0.956')),
            '20x16': ('0.401', ('0.315', '0.312', '0.319'), ('0.724', '0.719', '0.728'))}
    for key, (mse, r10, r100) in rows.items():
        r = sw['configs'][key]
        assert len(r) == 30
        fmed([x['mse'] for x in r], mse)
        qmed([Fr(x['hits10'], 10000) for x in r], *r10)
        qmed([Fr(x['hits100'], 10000) for x in r], *r100)
    r = sw['configs']['10x256']
    qmed([Fr(x['sdc10'], 10000) for x in r], '0.165', '0.159', '0.170')
    qmed([Fr(x['sdc100'], 10000) for x in r], '0.454', '0.444', '0.459')
    assert 160 * 100 == 5 * 3200 and 10 * 256 == 2560 and 20 * 16 == 320
    PAGE_CHECKS_EXTRA(chk, data)
    PAGE_CHECKS_OPQ(chk, data, fmed, qmed)


def PAGE_CHECKS_EXTRA(chk, data):
    x = data['extra']
    s0 = data['main']['seed0']
    f1 = x['first100']                      # the first 100 queries (those of part main's seed-0 measurements)
    assert x['queries'] == 1000 and abs(x['mse'] - s0['mse']) < 1e-9 and abs(f1['adc'] - s0['msde_mean']) < 1e-6
    assert s0['table_vs_matrix_maxdiff'] < 1e-6 and s0['table_hits_100'] == s0['matrix_hits_100'] == 429
    # the first 100 queries are frequent words: rows of the 400,000 at most 45,976, "among the 46,000 most frequent"
    assert x['first_query_row'] == 1577 and x['hundredth_query_row'] == 45976 < 46_000
    chk(f1['sdc'], '0.102')
    chk(x['sdc_max'], '0.149')                                     # the maximum over all 1,000 queries
    chk(x['first100_sdc_over_adc'], '6.3')
    chk(f1['bound'], '0.744')                                      # the proved bound, |e_q|^2 - 2 e_q.ebar + MSE
    chk(x['ebar_norm'], '0.0023')
    assert x['bound_gap_max'] < 0.001                              # against |e_q|^2 + MSE, every query
    chk(f1['eq2'], '0.414')
    chk(x['mse'], '0.331')
    bands = x['base_error_bands']
    chk(bands['0-10000'], '0.407')
    chk(bands['10000-100000'], '0.405')
    chk(bands['100000-399000'], '0.306')
    chk(x['eq2_mean'], '0.332')
    chk(x['eq2_rest'], '0.323')
    chk(x['sdc_mean'], '0.078')
    chk(x['sdc_over_adc'], '4.0')
    chk(x['adc_mean'], '0.019')
    chk(x['bound_mean'], '0.663')
    chk(100 * x['first100_sdc_over_bound_max'], '21')
    chk(100 * x['sdc_over_general_bound_max'], '21')
    chk(f1['cos2'], '0.0075')
    assert f1['cos2'] < 0.01                                       # "below even the 1/100"
    # the error of the asymmetric estimate split into its first- and second-order parts (first 100 queries)
    chk(f1['first'], '0.0025')
    chk(f1['second'], '0.017')
    chk(f1['adc'] - f1['first'] - f1['second'], '-0.0035')
    assert f1['second'] > f1['first'] * 5
    chk(f1['term'], '-0.014')
    assert abs(x['bias_mean'] - (x['mse'] + x['term_mean'])) < 1e-9
    assert abs(f1['bias'] - s0['bias_mean']) < 1e-9
    f = x['figure']
    chk(100 * f['below_diagonal'], '98.9')
    assert sum(e > d for d, e in f['truth']) == 9 and len(f['sample']) == 4000
    chk(max(d for d, e in f['sample']), '1.72')                    # the figure's axes reach 1.8: nothing clipped
    assert max(max(p) for p in f['sample'] + f['truth'] + f['best']) < 1.8
    assert min(min(p) for p in f['sample'] + f['truth'] + f['best']) > 0.45
    chk(0.582 ** 2 + 0.331, '0.670')
    chk(math.sqrt(0.582 ** 2 + 0.331), '0.818')
    assert f['max_abs_diff'] < f['rms_error']


def PAGE_CHECKS_OPQ(chk, data, fmed, qmed):
    o = data['opq']
    assert o['n'] == 50_000 and o['train'] == 20_000 and o['outer'] == 20 and (o['M'], o['ks']) == (10, 256)
    rows = {'natural': (('0.3516', '0.3515', '0.3517'), '0.339', '0.759'),
            'random': (('0.3535', '0.3533', '0.3538'), '0.341', '0.762'),
            'parametric': (('0.3141', '0.3140', '0.3142'), '0.345', '0.771'),
            'nonparametric': (('0.3102', '0.3101', '0.3105'), '0.349', '0.778')}
    med = {}
    for name, (mse, r10, r100) in rows.items():
        r = o['runs'][name]
        assert len(r) == 30
        for shown, p in zip(mse, (50, 25, 75)):
            fmed([x['mse'] for x in r], shown, p)
        qmed([Fr(x['hits10'], 10000) for x in r], r10)
        qmed([Fr(x['hits100'], 10000) for x in r], r100)
        med[name] = float(np.median([x['mse'] for x in r]))
    # the unrotated quantizer is the (10, 256) quantizer of the sweep: same seeds, same training vectors
    sw = {x['seed']: x for x in data['sweep']['configs']['10x256']}
    assert all(sw[x['seed']]['hits10'] == x['hits10'] and abs(sw[x['seed']]['mse'] - x['mse']) < 1e-12
               for x in o['runs']['natural'])
    chk(100 * (1 - med['parametric'] / med['natural']), '11')
    chk(100 * (1 - med['nonparametric'] / med['natural']), '12')
    assert abs(med['natural'] / (med['natural'] - med['nonparametric']) - 8) < 1     # "falls by an eighth"
    assert med['random'] > med['natural']
    e = o['eigen0']
    chk(e['natural_objective'], '0.0946')
    chk(e['objective'], '0.0816')
    assert abs(e['objective'] / e['lower'] - 1) < 1e-3 and f"{e['lower']:.4f}" == '0.0816'
    chk(e['largest'], '0.048')
    chk(e['smallest'], '0.0009')
    assert 49 < e['largest'] / e['smallest'] < 52
    h = o['history0']
    assert len(h) == 20 and all(h[i] > h[i + 1] for i in range(19))
    chk(h[0], '0.2971')
    chk(h[-1], '0.2920')
    nat = {x['seed']: x for x in o['runs']['natural']}
    assert sum(x['hits10'] > nat[x['seed']]['hits10'] for x in o['runs']['nonparametric']) == 26
    assert sum(x['hits100'] > nat[x['seed']]['hits100'] for x in o['runs']['nonparametric']) == 28


def fq(vals, places=3):
    """Median (first to third quartile) of exact fractions, rounded half up."""
    m, a, b = med_iqr(vals)
    return f'{half_up(m, places)} ({half_up(a, places)} to {half_up(b, places)})'


def fl(vals, places=4):
    """Median (first to third quartile) of floats."""
    m, a, b = (float(np.percentile(vals, p)) for p in (50, 25, 75))
    return f'{m:.{places}f} ({a:.{places}f} to {b:.{places}f})'


def report(data):
    if 'main' in data and data['main'].get('runs'):
        r = data['main']['runs']
        print(f'\n== main ({len(r)} seeds): MSE', fl([x['mse'] for x in r]), 'train MSE', fl([x['train_mse'] for x in r]))
        for R in RS:
            print(f'  true ten within the best {R}:', fq([Fr(x['hits'][str(R)], 10000) for x in r]))
        for R in (1, 10, 100, 1000):
            print(f'  true nearest within the best {R}:', fq([Fr(x['nn'][str(R)], 1000) for x in r]))
        print('  seed0:', json.dumps(data['main'].get('seed0'), indent=1)[:6000])
        print('  nbytes', data['main'].get('nbytes'), data['main'].get('codebook_bytes'))
    if 'sweep' in data:
        print('\n== sweep')
        for k, r in data['sweep']['configs'].items():
            line = (f'  {k} ({len(r)} seeds): MSE {fl([x["mse"] for x in r])} recall@10 '
                    f'{fq([Fr(x["hits10"], 10000) for x in r])} within 100 {fq([Fr(x["hits100"], 10000) for x in r])}')
            if 'sdc10' in r[0]:
                line += (f' SDC recall@10 {fq([Fr(x["sdc10"], 10000) for x in r])} within 100 '
                         f'{fq([Fr(x["sdc100"], 10000) for x in r])}')
            print(line)
    if 'opq' in data:
        print('\n== opq')
        for k, r in data['opq']['runs'].items():
            if r:
                print(f'  {k} ({len(r)} seeds): MSE {fl([x["mse"] for x in r])} recall@10 '
                      f'{fq([Fr(x["hits10"], 10000) for x in r])} within 100 {fq([Fr(x["hits100"], 10000) for x in r])} '
                      f'part min/max {fl([x["part_min"] for x in r])} / {fl([x["part_max"] for x in r])}')
        print('  history seed 0', [round(v, 4) for v in data['opq'].get('history0', [])])
        print('  eigen seed 0', data['opq'].get('eigen0'))


OWN = None      # the part this process computes; other parts are taken from the file when saving


def save(data):
    OUT.parent.mkdir(exist_ok=True)
    if OWN and OUT.exists():        # another process may be writing another part
        for k, v in json.loads(OUT.read_text(encoding='utf-8')).items():
            if k not in (OWN, 'meta'):
                data[k] = v
    OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    small = worked_example()
    print('worked example checked:', small)
    data = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    if '--part' in sys.argv:
        part = sys.argv[sys.argv.index('--part') + 1]
        OWN = part
        t = time.time()
        ds = vecdata.dataset() if part in ('main', 'extra') else vecdata.dataset(n_base=50_000)
        {'main': part_main, 'sweep': part_sweep, 'opq': part_opq, 'extra': part_extra}[part](ds, data)
        data[part]['meta'] = dict(numpy=np.__version__, python=sys.version.split()[0])
        save(data)
        print(f'part {part}: {time.time() - t:.0f} s')
    report(data)
    check_page(data, small)
