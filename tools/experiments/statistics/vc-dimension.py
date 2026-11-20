"""Numbers for the library article `vc-dimension` (The VC Dimension), statistics collection, unit
Statistical Learning Theory.

Needs the system Python (NumPy, SciPy for the linear programs, pandas for the NHANES loader). About
half a minute (Python 3.13). Run from the repository root:

    python tools/experiments/statistics/vc-dimension.py [--draft]

Data: sltdata.nhanes_a1c(), the unit's 5,210 NHANES 2017-2018 adults (806 diagnosed with diabetes), a
finite population with D uniform on it; HbA1c in tenths of a percent (94 distinct values).

Sections
1. Shattering on the HbA1c values: thresholds h_t(x) = 1{x >= t} and intervals h_{a,b}(x) = 1{a <= x <= b};
   every pair and a seeded selection of triples and larger sets, by brute force, against the counting
   formulas m + 1 and 1 + m + m(m - 1)/2 for m distinct points.
2. Restrictions to samples of HbA1c values (seeds 117,000,001-117,000,030): the number of labelings
   against Sauer's bound and 2^m.
3. The Sauer-Shelah-Perles lemma on random classes over six points (seed 117,100,000): |H_C| <= number
   of shattered subsets <= sum_{i <= d} C(6, i).
4. Half-spaces: the points 0, e_1, ..., e_d shattered (d = 2, 3) by the explicit construction, checked by
   linear programs; Radon partitions of random sets of d + 2 points (seed 117,200,000) and the
   unrealizable labeling, checked by linear programs.
5. sin(theta x): the points 2, 4, ..., 2^d shattered for d = 1..12 by theta = pi(sum_j b_j 2^-j + 2^-(d+1)).
6. Bound against observed gap (seeds 117,000,001-117,000,030; one generator per seed, sample sizes in
   increasing order): thresholds (d = 1) and intervals (d = 2) on the diagnosed labels; the largest
   one-sided deviation sup_h (L_D(h) - L_S(h)), the ERM's gap and excess risk; Mohri et al.'s VC bound
   (Corollary 3.19) and the finite-grid Hoeffding bound.
   Log-log slopes of the median deviations from m = 200 to 5,000.
7. Worked problems.
Writes data/vc-dimension.json for the figures.
"""
import itertools
import json
import math
import os
import sys
from fractions import Fraction as Fr
from math import comb

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import sltdata  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('vc-dimension', allow_missing=DRAFT)
show, text = page.show, page.text

DELTA = 0.05
SEEDS = [117_000_000 + s for s in range(1, 31)]
T_MAX = 200


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def sauer(m, dim):
    return sum(comb(m, i) for i in range(dim + 1))


d = sltdata.nhanes_a1c()
codes = sltdata.grid_codes(d.a1c)
y = d.y.to_numpy().astype(int)
N = len(y)
assert N == 5210 and int(y.sum()) == 806
vals = np.unique(codes)
U = len(vals)
assert U == 94
print('distinct HbA1c values', U, 'range', vals.min(), vals.max())

# ---------------------------------------------------------------- 1. shattering on HbA1c values


def labelings_thresholds(pts):
    """all labelings of the points pts (codes) by thresholds t on the 0.1 grid, t = 0..201"""
    pts = np.asarray(pts)
    return {tuple((pts >= t).astype(int)) for t in range(0, T_MAX + 2)}


def labelings_intervals(pts):
    """all labelings by intervals [a, b] on the grid (a <= b), plus the empty interval"""
    pts = np.asarray(pts)
    out = {tuple(np.zeros(len(pts), int))}
    for a in range(0, T_MAX + 1):
        for b in range(a, T_MAX + 1):
            out.add(tuple(((pts >= a) & (pts <= b)).astype(int)))
    return out


# thresholds: every single value shattered, no pair; intervals: every pair shattered, no triple
for v in vals:
    assert len(labelings_thresholds([v])) == 2
pairs = list(itertools.combinations(vals, 2))
n_pairs = len(pairs)
assert n_pairs == comb(U, 2) == 4371
# every pair: thresholds on the grid t = 0..201 never give (1, 0); intervals give all four labelings
P_ = np.array(pairs)
tt = np.arange(0, T_MAX + 2)
lab_t = np.stack([(P_[:, :1] >= tt), (P_[:, 1:] >= tt)], axis=2)          # pairs x t x 2
assert not np.any(lab_t[:, :, 0] & ~lab_t[:, :, 1])
assert np.all(np.any(lab_t[:, :, 0] & lab_t[:, :, 1], axis=1))
assert np.all(np.any(~lab_t[:, :, 0] & lab_t[:, :, 1], axis=1))
assert np.all(np.any(~lab_t[:, :, 0] & ~lab_t[:, :, 1], axis=1))
for c1, c2 in pairs:
    got = {(int(c1 >= a and c1 <= b), int(c2 >= a and c2 <= b)) for a, b in ((c1, c2), (c1, c1), (c2, c2))}
    got.add((0, 0))
    assert got == {(0, 0), (0, 1), (1, 0), (1, 1)}
# brute force on a seeded subset of pairs and larger sets
rng = np.random.default_rng(117_300_000)
for k in range(300):
    pr = vals[np.sort(rng.choice(U, size=2, replace=False))]
    assert len(labelings_thresholds(pr)) == 3
    assert len(labelings_intervals(pr)) == 4
for size in (3, 4, 5, 6):
    for k in range(60):
        pts = vals[np.sort(rng.choice(U, size=size, replace=False))]
        assert len(labelings_thresholds(pts)) == size + 1
        assert len(labelings_intervals(pts)) == 1 + size + comb(size, 2)
        if size == 3:
            assert (1, 0, 1) not in labelings_intervals(pts)
# the counts on all 94 distinct values
lab_t_all = len(labelings_thresholds(vals))
lab_i_all = len(labelings_intervals(vals))
assert lab_t_all == U + 1 and lab_i_all == 1 + U + comb(U, 2)
print('restriction to all distinct values: thresholds', lab_t_all, 'intervals', lab_i_all)
n_triples = comb(U, 3)
print('pairs', n_pairs, 'triples', n_triples)

# ---------------------------------------------------------------- 2. restrictions to samples
GROW_M = (1, 2, 3, 5, 10, 20, 50, 100, 1000)
grow = []
for m in GROW_M:
    ut, ui = [], []
    for seed in SEEDS:
        r = np.random.default_rng(seed)
        idx = r.integers(0, N, size=m)
        u = len(np.unique(codes[idx]))
        ut.append(u + 1)
        ui.append(1 + u + comb(u, 2))
    grow.append(dict(m=m, two=2 ** m if m <= 60 else None, s1=sauer(m, 1), s2=sauer(m, 2),
                     thr=med_iqr(ut), itv=med_iqr(ui)))
    print(f'm={m}: 2^m={2 ** m if m <= 30 else "huge"} Sauer d1 {sauer(m, 1)} d2 {sauer(m, 2)}; '
          f'observed thresholds median {med_iqr(ut)[0]} intervals median {med_iqr(ui)[0]}')
# brute force the restriction counts on two actual samples with ties
for m in (10, 30):
    r = np.random.default_rng(SEEDS[0])
    pts = codes[r.integers(0, N, size=m)]
    u = len(np.unique(pts))
    assert len(labelings_thresholds(pts)) == u + 1
    assert len(labelings_intervals(pts)) == 1 + u + comb(u, 2)

# ---------------------------------------------------------------- 3. Sauer-Shelah-Perles on random classes
M6 = 6
cube = list(itertools.product((0, 1), repeat=M6))
subsets = [s for r_ in range(M6 + 1) for s in itertools.combinations(range(M6), r_)]
rng = np.random.default_rng(117_100_000)
n_classes, n_tight = 2000, 0
dims = []
for k in range(n_classes):
    size = int(rng.integers(1, 64))
    H = {cube[i] for i in rng.choice(64, size=size, replace=False)}
    shattered = [s for s in subsets if len({tuple(h[i] for i in s) for h in H}) == 2 ** len(s)]
    vc = max(len(s) for s in shattered)
    dims.append(vc)
    assert len(H) <= len(shattered) <= sauer(M6, vc)
    n_tight += (len(H) == len(shattered))
print('random classes', n_classes, 'with |H| = #shattered:', n_tight, 'VC dims seen', sorted(set(dims)))

# ---------------------------------------------------------------- 4. half-spaces


def separable(X, labels):
    """is there (w, b) with w.x + b >= 1 on label 1 and <= -1 on label 0? (linear program)"""
    X = np.asarray(X, float)
    s = np.where(np.asarray(labels) == 1, 1.0, -1.0)
    A = -s[:, None] * np.hstack([X, np.ones((len(X), 1))])
    res = linprog(np.zeros(X.shape[1] + 1), A_ub=A, b_ub=-np.ones(len(X)),
                  bounds=[(None, None)] * (X.shape[1] + 1), method='highs')
    return res.status == 0


def producible(X, labels):
    """the class's own rule: is there (w, b) with w.x + b > 0 on label 1 and <= 0 on label 0? On a finite set,
    by scaling, this is w.x + b >= 1 on label 1 and <= 0 on label 0 (linear program)"""
    X = np.asarray(X, float)
    lab = np.asarray(labels)
    Z = np.hstack([X, np.ones((len(X), 1))])
    A = np.vstack([-Z[lab == 1], Z[lab == 0]])
    bvec = np.concatenate([-np.ones(int((lab == 1).sum())), np.zeros(int((lab == 0).sum()))])
    res = linprog(np.zeros(X.shape[1] + 1), A_ub=A, b_ub=bvec, bounds=[(None, None)] * (X.shape[1] + 1),
                  method='highs')
    return res.status == 0


for dim in (2, 3):
    pts = np.vstack([np.zeros(dim), np.eye(dim)])
    for lab in itertools.product((0, 1), repeat=dim + 1):
        # the explicit construction: b = +-1/2 for the origin, w_i = +-2
        b = 0.5 if lab[0] == 1 else -0.5
        w = np.array([2.0 if lab[i + 1] == 1 else -2.0 for i in range(dim)])
        assert all(((p @ w + b) > 0) == (l == 1) for p, l in zip(pts, lab))
        assert separable(pts, lab)
rng = np.random.default_rng(117_200_000)
radon_checked = 0
for dim in (2, 3):
    for k in range(200):
        X = rng.normal(size=(dim + 2, dim))
        A = np.vstack([X.T, np.ones(dim + 2)])           # (dim+1) x (dim+2): a nonzero null vector exists
        _, _, vt = np.linalg.svd(A)
        beta = vt[-1]
        I1 = beta > 0
        lam = beta[I1].sum()
        p1 = (beta[I1, None] * X[I1]).sum(0) / lam
        p2 = (-beta[~I1, None] * X[~I1]).sum(0) / lam
        assert np.allclose(p1, p2, atol=1e-9)
        assert not producible(X, I1.astype(int))
        assert not producible(X, (~I1).astype(int))
        radon_checked += 1
print('Radon partitions checked', radon_checked)
# four points of a square: the diagonal labeling is not realizable by a line
SQ = [(0, 0), (1, 1), (1, 0), (0, 1)]
assert not producible(SQ, (1, 1, 0, 0)) and not producible(SQ, (0, 0, 1, 1))
assert separable(SQ, (1, 0, 1, 0))

# ---------------------------------------------------------------- 5. sin(theta x)
for dd in range(1, 13):
    xs = [2 ** mm for mm in range(1, dd + 1)]
    for lab in itertools.product((0, 1), repeat=dd):
        bits = [1 - l for l in lab]
        xx = sum(Fr(bits[j], 2 ** (j + 1)) for j in range(dd)) + Fr(1, 2 ** (dd + 1))
        theta = math.pi * float(xx)
        got = tuple(int(math.sin(theta * x) > 0) for x in xs)
        assert got == lab
        # the exact argument: 2^m x = N + f with N's parity b_m and 0 < f < 1
        for mm in range(1, dd + 1):
            z = xx * 2 ** mm
            Nn = z.numerator // z.denominator
            f = z - Nn
            assert 0 < f < 1 and Nn % 2 == bits[mm - 1]
print('sin(theta x) shatters 2, 4, ..., 2^d for d up to 12')
# example in the text: d = 3, labels (1, 0, 1)
ex_bits = (0, 1, 0)
ex_x = Fr(0, 2) + Fr(1, 4) + Fr(0, 8) + Fr(1, 16)
ex_theta = math.pi * float(ex_x)
ex_vals = [math.sin(ex_theta * 2 ** mm) for mm in (1, 2, 3)]
print('example theta/pi =', ex_x, 'sin values', ex_vals)

# ---------------------------------------------------------------- 6. bound against observed gap
pos = np.bincount(codes[y == 1], minlength=T_MAX + 2).astype(float)
neg = np.bincount(codes[y == 0], minlength=T_MAX + 2).astype(float)
G = T_MAX + 1                                            # grid positions 0..200


def thr_err(pc, nc):
    fn = np.concatenate([[0.0], np.cumsum(pc[:G])])[:G]
    fp = nc[:G].sum() - np.concatenate([[0.0], np.cumsum(nc[:G])])[:G]
    return fn + fp                                       # errors of h_t, t = 0..200


def itv_err(pc, nc):
    """errors of [a, b], a <= b in 0..200, as a G x G array (upper triangle), and of the empty interval"""
    g = np.concatenate([[0.0], np.cumsum(nc[:G] - pc[:G])])     # inside: negatives err, positives right
    tot_pos = pc[:G].sum()
    E = tot_pos + (g[None, 1:] - g[:-1, None])          # E[a, b] = P + sum_{a..b}(neg - pos)
    E[np.tril_indices(G, -1)] = np.inf
    return E, tot_pos


popT = thr_err(pos, neg) / N
popI, popP = itv_err(pos, neg)
popI = popI / N
best_T = float(popT.min())
best_I = float(min(popI.min(), popP / N))
ia, ib = np.unravel_index(np.argmin(popI), popI.shape)
print('best threshold risk', best_T, 'best interval', best_I, 'at', ia, ib)
M_LIST = (50, 100, 200, 500, 1000, 2000, 5000)
H_T = G                                                  # 201 grid thresholds
H_I = G * (G + 1) // 2 + 1                               # 20,302 grid intervals with the empty one
assert H_I == 20302


def vc_bound(m, dim):
    return math.sqrt(2 * dim * math.log(math.e * m / dim) / m) + math.sqrt(math.log(1 / DELTA) / (2 * m))


def grid_bound(m, size):
    return math.sqrt(math.log(size / DELTA) / (2 * m))


res = {k: {m: dict(sup=[], gap=[], excess=[]) for m in M_LIST} for k in ('T', 'I')}
UPPER = np.triu(np.ones((G, G), bool))
for seed in SEEDS:
    r = np.random.default_rng(seed)
    for m in M_LIST:
        idx = r.integers(0, N, size=m)
        cs, ys = codes[idx], y[idx]
        pc = np.bincount(cs[ys == 1], minlength=T_MAX + 2).astype(float)
        nc = np.bincount(cs[ys == 0], minlength=T_MAX + 2).astype(float)
        sT = thr_err(pc, nc) / m
        dev = popT - sT
        t_s = int(np.argmin(sT))
        res['T'][m]['sup'].append(float(dev.max()))
        res['T'][m]['gap'].append(float(dev[t_s]))
        res['T'][m]['excess'].append(float(popT[t_s] - best_T))
        sI, sP = itv_err(pc, nc)
        sI = sI / m
        devI = np.full((G, G), -np.inf)
        devI[UPPER] = popI[UPPER] - sI[UPPER]
        dev_empty = popP / N - sP / m
        res['I'][m]['sup'].append(float(max(devI.max(), dev_empty)))
        k = int(np.argmin(sI))                               # first minimizer in row-major order
        a_s, b_s = divmod(k, G)
        if sP / m < sI[a_s, b_s]:
            gap, exc = dev_empty, popP / N - best_I
        else:
            gap, exc = devI[a_s, b_s], popI[a_s, b_s] - best_I
        res['I'][m]['gap'].append(float(gap))
        res['I'][m]['excess'].append(float(exc))
rows = []
for m in M_LIST:
    row = dict(m=m)
    for k, dim, size in (('T', 1, H_T), ('I', 2, H_I)):
        row[k] = dict(vc=vc_bound(m, dim), grid=grid_bound(m, size), sup=med_iqr(res[k][m]['sup']),
                      gap=med_iqr(res[k][m]['gap']), excess=med_iqr(res[k][m]['excess']))
    rows.append(row)
    print(f"m={m}: T vc {row['T']['vc']:.4f} grid {row['T']['grid']:.4f} sup {row['T']['sup'][0]:.4f} "
          f"({row['T']['sup'][1]:.4f}-{row['T']['sup'][2]:.4f}) gap {row['T']['gap'][0]:.4f} ex {row['T']['excess'][0]:.4f} | "
          f"I vc {row['I']['vc']:.4f} grid {row['I']['grid']:.4f} sup {row['I']['sup'][0]:.4f} "
          f"({row['I']['sup'][1]:.4f}-{row['I']['sup'][2]:.4f}) gap {row['I']['gap'][0]:.4f} ex {row['I']['excess'][0]:.4f}")


# log-log slopes of the medians from m = 200 to m = 5000
def slope(vals_, ms):
    lx = np.log(np.asarray(ms, float))
    ly = np.log(np.asarray(vals_, float))
    return float(np.polyfit(lx, ly, 1)[0])


ms_fit = [m for m in M_LIST if m >= 200]
sl_sup_T = slope([r['T']['sup'][0] for r in rows if r['m'] >= 200], ms_fit)
sl_sup_I = slope([r['I']['sup'][0] for r in rows if r['m'] >= 200], ms_fit)
print('slopes: sup T', sl_sup_T, 'sup I', sl_sup_I)

# ---------------------------------------------------------------- 7. worked problems
# P1: signed intervals, VC dimension 3, by brute force on HbA1c values (seed 117,400,000)


def labelings_signed(pts):
    inside = labelings_intervals(pts)
    return inside | {tuple(1 - v for v in lab) for lab in inside}


rng = np.random.default_rng(117_400_000)
for k in range(40):
    p3_ = vals[np.sort(rng.choice(U, size=3, replace=False))]
    assert len(labelings_signed(p3_)) == 8
    p4_ = vals[np.sort(rng.choice(U, size=4, replace=False))]
    ls4 = labelings_signed(p4_)
    assert len(ls4) == 14 and (1, 0, 1, 0) not in ls4 and (0, 1, 0, 1) not in ls4
# rectangles: the diamond is shattered (bounding box of the 1-points), five random points are not
DIAM = [(-1, 0), (1, 0), (0, -1), (0, 1)]
for lab in itertools.product((0, 1), repeat=4):
    ones = [p_ for p_, l in zip(DIAM, lab) if l]
    if ones:
        lo1, hi1 = min(p_[0] for p_ in ones), max(p_[0] for p_ in ones)
        lo2, hi2 = min(p_[1] for p_ in ones), max(p_[1] for p_ in ones)
        got = tuple(int(lo1 <= p_[0] <= hi1 and lo2 <= p_[1] <= hi2) for p_ in DIAM)
    else:
        got = (0, 0, 0, 0)
    assert got == lab
# P2: Sauer bound for d = 3 at m = 10 and (em/d)^d
p1a, p1b = sauer(10, 3), (math.e * 10 / 3) ** 3
assert p1a == 176
print('P2', p1a, p1b, 2 ** 10, p1a / 2 ** 10)
# P3: Radon partition of the square, beta = (1, 1, -1, -1)
SQX = np.array(SQ, float)
beta_sq = np.array([1, 1, -1, -1], float)
assert np.allclose(beta_sq @ SQX, 0) and beta_sq.sum() == 0
# P4: VC bound for intervals at m = 1000
r1000 = [r for r in rows if r['m'] == 1000][0]
p4_ln = 1 + math.log(500)
p4_t1 = math.sqrt(2 * 2 * p4_ln / 1000)
p4_t2 = math.sqrt(math.log(20) / 2000)
max_I_1000 = max(res['I'][1000]['sup'])
print('P4', p4_ln, p4_t1, p4_t2, p4_t1 + p4_t2, 'max', max_I_1000, 'gap', r1000['I']['gap'][0])
# ratios and the bound holding in every sample
rat_T = [r['T']['vc'] / r['T']['sup'][0] for r in rows]
rat_I = [r['I']['vc'] / r['I']['sup'][0] for r in rows]
rat_G = [r['T']['vc'] / r['T']['grid'] for r in rows]
rat_IT = [r['I']['sup'][0] / r['T']['sup'][0] for r in rows]
print('ratios T', min(rat_T), max(rat_T), 'I', min(rat_I), max(rat_I), 'VC/grid', min(rat_G), max(rat_G),
      'I/T', min(rat_IT), max(rat_IT))
for m in M_LIST:
    assert max(res['T'][m]['sup']) < vc_bound(m, 1) and max(res['I'][m]['sup']) < vc_bound(m, 2)
    assert max(res['T'][m]['sup']) < grid_bound(m, H_T) and max(res['I'][m]['sup']) < grid_bound(m, H_I)
n_samples = len(SEEDS) * len(M_LIST)

json.dump({'growth': grow, 'rows': rows, 'H_T': H_T, 'H_I': H_I, 'delta': DELTA},
          open(os.path.join(HERE, 'data', 'vc-dimension.json'), 'w', encoding='utf-8'), indent=1)

# ================================================================ checks against the page
S_DATA = 'Notation and the running data'
S_SEEN = 'Classes whose dimension can be seen'
S_HALF = "Half-spaces and Radon's theorem"
S_SIN = 'Parameters are not dimensions: the sine classifiers'
S_GROW = 'The growth function and the Sauer–Shelah–Perles lemma'
S_BOUND = 'The bound against the data'
S_WP = 'Worked problems'
show('N', N, 0, near='NHANES', section=S_DATA)
show('P', 806, 0, near='report diagnosed', section=S_DATA)
show('U', U, 0, near='distinct values', section=S_DATA)
assert ia == 67 and ib == G - 1 - (G - 1 - 162) and abs(best_I - best_T) < 1e-15
show('U seen', U, 0, near='HbA1c values is shattered', section=S_SEEN)
show('pairs', n_pairs, 0, near='pairs of values', section=S_SEEN)
text('sixty', '60 sets', section=S_SEEN)
show('lab T all', lab_t_all, 0, near='thresholds produce', section=S_SEEN)
show('lab I all', lab_i_all, 0, near='intervals', section=S_SEEN)
show('log2 201', math.log2(201), 2, section=S_SEEN)
show('radon sets', 200, 0, near='random sets', section=S_HALF)
assert radon_checked == 400
text('theta 5/16', '5/16', section=S_SIN)
show('sin1', ex_vals[0], 3, section=S_SIN)
show('sin2', ex_vals[1], 3, section=S_SIN)
assert abs(ex_vals[2] - 1) < 1e-12
show('n classes', n_classes, 0, near='random classes', section=S_GROW)
show('n tight', n_tight, 0, near='equality', section=S_GROW)
assert sorted(set(dims)) == [0, 1, 2, 3, 4, 5]
for g_ in grow:
    if g_['m'] not in (5, 10, 20, 100, 1000):
        continue
    anchor = f"| {g_['m']:,} |"
    if g_['m'] <= 20:
        show(f"2^m {g_['m']}", 2 ** g_['m'], 0, near=anchor, section=S_GROW, window=60)
    show(f"s1 {g_['m']}", g_['s1'], 0, near=anchor, section=S_GROW, window=60)
    show(f"s2 {g_['m']}", g_['s2'], 0, near=anchor, section=S_GROW, window=120)
    places_t = 0 if float(g_['thr'][0]).is_integer() else 1
    places_i = 0 if float(g_['itv'][0]).is_integer() else 1
    show(f"thr {g_['m']}", g_['thr'][0], places_t, near=anchor, section=S_GROW, window=120)
    show(f"itv {g_['m']}", g_['itv'][0], places_i, near=anchor, section=S_GROW, window=140)
text('2^100', '$1.3 \\times 10^{30}$', section=S_GROW)
text('2^1000', '$1.1 \\times 10^{301}$', section=S_GROW)
assert f'{2 ** 100:.1e}' == '1.3e+30' and f'{float(2 ** 1000):.1e}' == '1.1e+301'
show('H_I', H_I, 0, near='grid intervals', section=S_BOUND)
for r in rows:
    if r['m'] not in (50, 200, 1000, 5000):
        continue
    anchor = f"| {r['m']:,} |"
    for k in ('T', 'I'):
        show(f"vc {k} {r['m']}", r[k]['vc'], 4, near=anchor, section=S_BOUND, window=200)
        show(f"grid {k} {r['m']}", r[k]['grid'], 4, near=anchor, section=S_BOUND, window=200)
        for j in range(3):
            show(f"sup {k} {r['m']} {j}", r[k]['sup'][j], 4, near=anchor, section=S_BOUND, window=200)
show('slope T', sl_sup_T, 2, section=S_BOUND)
show('slope I', sl_sup_I, 2, section=S_BOUND)
show('rat T min', min(rat_T), 1, near='times the median deviation for thresholds', section=S_BOUND)
show('rat T max', max(rat_T), 1, near='times the median deviation for thresholds', section=S_BOUND)
show('rat I min', min(rat_I), 1, near='times for intervals', section=S_BOUND)
show('rat I max', max(rat_I), 1, near='times for intervals', section=S_BOUND)
show('rat G min', min(rat_G), 1, near='times tighter', section=S_BOUND)
show('rat G max', max(rat_G), 1, near='times tighter', section=S_BOUND)
show('rat IT min', min(rat_IT), 1, near='times in the median', section=S_BOUND)
show('rat IT max', max(rat_IT), 1, near='times in the median', section=S_BOUND)
r50 = [r for r in rows if r['m'] == 50][0]
show('ex I 50', r50['I']['excess'][0], 4, near='intervals against', section=S_BOUND)
show('ex T 50', r50['T']['excess'][0], 4, near='intervals against', section=S_BOUND)
show('ex I 1000', r1000['I']['excess'][0], 4, near='against 0.0005', section=S_BOUND)
show('ex T 1000', r1000['T']['excess'][0], 4, near='at $m = 1{,}000$', section=S_BOUND)
show('n samples', n_samples, 0, near='every one of the', section=S_BOUND)
show('P2 sum', p1a, 0, near='= 176', section=S_WP)
show('P2 em/d', p1b, 1, section=S_WP)
show('P2 share', Fr(p1a, 2 ** 10) * 100, 0, near='% of the labelings', section=S_WP)
show('P4 ln', p4_ln, 3, section=S_WP)
show('P4 t1', p4_t1, 4, section=S_WP)
show('P4 t2', p4_t2, 4, section=S_WP)
show('P4 sum', p4_t1 + p4_t2, 4, section=S_WP)
show('P4 med', r1000['I']['sup'][0], 4, section=S_WP)
show('P4 max', max_I_1000, 4, section=S_WP)
show('P4 gap', r1000['I']['gap'][0], 4, section=S_WP)
show('P4 times', (p4_t1 + p4_t2) / r1000['I']['sup'][0], 0, near='about', section=S_WP)
page.done()
