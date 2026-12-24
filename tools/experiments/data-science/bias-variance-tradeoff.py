"""Numbers for the Library article bias-variance-tradeoff.

1. Simulation. True function f(x) = sin(5x) on [0, 1], n = 20 training inputs fixed at
   x_i = (i - 0.5)/20, noise N(0, 0.3^2). For each of R = 10,000 simulated training sets
   (seed 742), polynomials of degree 0 to 12 are fitted by least squares (Legendre basis on
   [0, 1], which is numerically stable and gives the same fitted values as powers of x).
   At 201 test inputs evenly spaced on [0, 1]: squared bias and variance of the fitted values
   across the simulated sets, the irreducible error, and their sum; the expected test error
   measured directly with a fresh noisy outcome at each test input; and the training MSE.
2. The same quantities computed exactly (fitted values are linear in y: mean H f, variance
   sigma^2 * row sums of H^2), as a check, and the in-sample identity: the average variance at
   the training inputs is sigma^2 (d + 1) / n.
3. A single test point x0 = 0.9: mean prediction, bias and standard deviation for degrees 1, 3, 9.
4. More data: the same decomposition (exact) for n = 80; where the minimum moves.
5. Real data: k-nearest-neighbor regression of diabetes progression on BMI and S5 (standardized
   with the training split's means and SDs), k = 1 to 150, 100 random 2/3 : 1/3 train/test
   splits (seed 742): mean training and test MSE for each k.
Writes data/bias-variance-tradeoff.json for tools/figures/bias-variance-tradeoff.py.

Run: python tools/experiments/data-science/bias-variance-tradeoff.py
"""
import os
import sys

import numpy as np
from numpy.polynomial import legendre as L

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

rng = np.random.default_rng(742)
SIG = 0.3
N = 20
R = 10_000
DEG = list(range(13))


def f(x):
    return np.sin(5 * x)


def design(x, d):
    return L.legvander(2 * x - 1, d)


x = (np.arange(N) + 0.5) / N
grid = np.linspace(0, 1, 201)
fx, fg = f(x), f(grid)

print('=== 1. Simulation: f(x) = sin(5x), n = 20, sigma = 0.3, R = 10,000 ===')
Y = fx + rng.normal(0, SIG, (R, N))            # R training sets
Y0 = fg + rng.normal(0, SIG, (R, grid.size))  # a fresh outcome at each test input, per set
rows = []
fits_for_fig = {}
for d in DEG:
    A, G = design(x, d), design(grid, d)
    pinv = np.linalg.pinv(A)
    coef = Y @ pinv.T                          # R x (d+1)
    pred = coef @ G.T                          # R x 201
    fit_train = coef @ A.T                     # R x 20
    mean = pred.mean(0)
    bias2 = float(np.mean((mean - fg) ** 2))
    var = float(np.mean(pred.var(0)))
    test = float(np.mean((Y0 - pred) ** 2))
    train = float(np.mean((Y - fit_train) ** 2))
    H = G @ pinv
    ex_b2 = float(np.mean((H @ fx - fg) ** 2))
    ex_v = float(SIG ** 2 * np.mean((H ** 2).sum(1)))
    Hin = A @ pinv
    in_v = float(SIG ** 2 * np.mean((Hin ** 2).sum(1)))
    rows.append(dict(d=d, bias2=bias2, var=var, noise=SIG ** 2, total=bias2 + var + SIG ** 2,
                     test=test, train=train, ex_bias2=ex_b2, ex_var=ex_v, ex_total=ex_b2 + ex_v + SIG ** 2,
                     in_var=in_v))
    if d in (1, 3, 12):
        fits_for_fig[d] = dict(curves=pred[:20].tolist(), mean=mean.tolist())
    print(f'deg {d:2d}: bias^2 {bias2:.4f}  var {var:.4f}  noise {SIG**2:.4f}  sum {bias2 + var + SIG**2:.4f}'
          f'  | measured test MSE {test:.4f}  training MSE {train:.4f}')
best = min(rows, key=lambda r: r['total'])
print(f'minimum expected test error at degree {best["d"]}: {best["total"]:.4f}')
print(f'degree 12 test error / minimum: {rows[12]["total"] / best["total"]:.2f}')
print(f'training MSE: degree 0 {rows[0]["train"]:.4f}, degree 12 {rows[12]["train"]:.4f}; '
      f'sigma^2 (1 - p/n) at d = 12: {SIG**2 * (1 - 13 / N):.4f}')

print('\n=== 2. Exact values (check) and in-sample variance identity ===')
for r in rows:
    print(f'deg {r["d"]:2d}: exact bias^2 {r["ex_bias2"]:.4f}  exact var {r["ex_var"]:.4f}  exact total {r["ex_total"]:.4f}'
          f'  | in-sample avg var {r["in_var"]:.5f}  sigma^2 (d+1)/n {SIG**2 * (r["d"] + 1) / N:.5f}')
maxdiff = max(abs(r['total'] - r['ex_total']) for r in rows)
print(f'largest |simulated - exact| total: {maxdiff:.4f}')

print('\n=== 3. One test point, x0 = 0.9 ===')
x0 = np.array([0.9])
print(f'f(0.9) = {f(0.9):.4f}')
point = {}
for d in (1, 3, 9):
    A = design(x, d)
    pred = (Y @ np.linalg.pinv(A).T) @ design(x0, d).T
    m, s = float(pred.mean()), float(pred.std())
    e = float(np.mean((f(0.9) + rng.normal(0, SIG, R) - pred[:, 0]) ** 2))
    point[d] = dict(mean=m, bias=m - f(0.9), sd=s)
    print(f'deg {d}: mean prediction {m:.4f}  bias {m - f(0.9):+.4f}  bias^2 {(m - f(0.9))**2:.4f}  '
          f'sd {s:.4f}  var {s**2:.4f}  sum + 0.09 = {(m - f(0.9))**2 + s**2 + SIG**2:.4f}  measured {e:.4f}')

print('\n=== 4. More data: n = 80 (exact) ===')
x80 = (np.arange(80) + 0.5) / 80
rows80 = []
for d in DEG:
    A, G = design(x80, d), design(grid, d)
    H = G @ np.linalg.pinv(A)
    b2 = float(np.mean((H @ f(x80) - fg) ** 2))
    v = float(SIG ** 2 * np.mean((H ** 2).sum(1)))
    rows80.append(dict(d=d, bias2=b2, var=v, total=b2 + v + SIG ** 2))
    print(f'deg {d:2d}: bias^2 {b2:.4f}  var {v:.4f}  total {b2 + v + SIG**2:.4f}')
b80 = min(rows80, key=lambda r: r['total'])
print(f'n = 80 minimum at degree {b80["d"]}: {b80["total"]:.4f}; degree 12: {rows80[12]["total"]:.4f}')

print('\n=== 5. Diabetes: k-nearest-neighbor regression on BMI and S5 ===')
X, y, names = diabetes()
Z = X[:, [names.index('bmi'), names.index('s5')]]
n = len(y)
_, counts = np.unique(Z, axis=0, return_counts=True)
print(f'patients: {n}; distinct (BMI, S5) pairs: {len(counts)}; pairs shared by two patients: {(counts > 1).sum()}')
ks = list(range(1, 151))
S = 100
tr = np.zeros((S, len(ks)))
te = np.zeros((S, len(ks)))
lin, mean_only = [], []
rs = np.random.default_rng(742)
for s in range(S):
    perm = rs.permutation(n)
    ntest = n // 3
    ti, ri = perm[:ntest], perm[ntest:]
    mu, sd = Z[ri].mean(0), Z[ri].std(0)
    A, B = (Z[ri] - mu) / sd, (Z[ti] - mu) / sd
    ya = y[ri]
    # distances; ties broken by index order (stable sort); a training point is its own nearest neighbor
    Dtr = ((A[:, None, :] - A[None, :, :]) ** 2).sum(-1)
    Dte = ((B[:, None, :] - A[None, :, :]) ** 2).sum(-1)
    otr = np.argsort(Dtr, axis=1, kind='stable')
    ote = np.argsort(Dte, axis=1, kind='stable')
    ctr = np.cumsum(ya[otr], axis=1)
    cte = np.cumsum(ya[ote], axis=1)
    for j, k in enumerate(ks):
        tr[s, j] = np.mean((ya - ctr[:, k - 1] / k) ** 2)
        te[s, j] = np.mean((y[ti] - cte[:, k - 1] / k) ** 2)
    A1 = np.column_stack([np.ones(len(ri)), Z[ri]])
    b = np.linalg.lstsq(A1, ya, rcond=None)[0]
    lin.append(np.mean((y[ti] - np.column_stack([np.ones(len(ti)), Z[ti]]) @ b) ** 2))
    mean_only.append(np.mean((y[ti] - ya.mean()) ** 2))
mtr, mte = tr.mean(0), te.mean(0)
print(f'training points per split {n - n // 3}, test points {n // 3}')
for k in (1, 2, 5, 10, 20, 30, 40, 50, 75, 100, 150):
    j = k - 1
    print(f'k = {k:3d}: training MSE {mtr[j]:8.1f}  test MSE {mte[j]:8.1f}  (test RMSE {np.sqrt(mte[j]):.1f})')
jb = int(np.argmin(mte))
print(f'lowest mean test MSE at k = {ks[jb]}: {mte[jb]:.1f} (RMSE {np.sqrt(mte[jb]):.1f})')
print(f'least-squares plane on BMI and S5: mean test MSE {np.mean(lin):.1f}; training mean only: {np.mean(mean_only):.1f}')
print(f'test MSE across splits at best k: 10th-90th percentile {np.percentile(te[:, jb], 10):.1f} to {np.percentile(te[:, jb], 90):.1f}')

save('bias-variance-tradeoff', dict(
    grid=grid.tolist(), x=x.tolist(), y_example=Y[0].tolist(), f=fg.tolist(), rows=rows, rows80=rows80,
    fits=fits_for_fig, ks=ks, knn_train=mtr.tolist(), knn_test=mte.tolist(), knn_lin=float(np.mean(lin)),
    knn_mean=float(np.mean(mean_only))))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Worked problem 1: expected training MSE of a least-squares fit, exact, with the bias term.
# E[RSS]/n = sigma^2 (n - p)/n + ||(I - H) f||^2 / n, and the average variance at the training inputs
# is sigma^2 trace(H H^T)/n = sigma^2 p/n because H is a symmetric projection of rank p.
print('Problem 1: expected training MSE = sigma^2 (1 - p/n) + ||(I - H) f||^2 / n')
p1 = {}
for d in (0, 1, 3, 12):
    A = design(x, d)
    Hin = A @ np.linalg.pinv(A)
    p = d + 1
    assert abs(np.trace(Hin) - p) < 1e-8
    assert np.allclose(Hin @ Hin, Hin, atol=1e-8) and np.allclose(Hin, Hin.T, atol=1e-10)
    resid_f = fx - Hin @ fx
    bias_part = math.fsum(resid_f ** 2) / N
    noise_part = SIG ** 2 * (N - p) / N
    exp_train = noise_part + bias_part
    sim_train = rows[d]['train']
    p1[d] = (noise_part, bias_part, exp_train, sim_train)
    print(f'  degree {d:2d}: sigma^2 (1 - p/n) {noise_part:.4f} + bias part {bias_part:.4f} = {exp_train:.4f};'
          f' simulated {sim_train:.4f}')
    assert abs(exp_train - sim_train) < 0.002
assert rnd(p1[0][0], 4) == 0.0855 and rnd(p1[0][1], 4) == 0.5069 and rnd(p1[0][2], 4) == 0.5924
assert rnd(p1[1][1], 4) == 0.1715 and rnd(p1[1][2], 4) == 0.2525
assert rnd(p1[3][0], 4) == 0.0720 and rnd(p1[3][1], 4) == 0.0032 and rnd(p1[3][2], 4) == 0.0752
assert rnd(p1[12][1], 4) == 0.0000 and rnd(p1[12][2], 4) == 0.0315
assert rnd(rows[1]['train'], 4) == 0.2527 and rnd(rows[3]['train'], 4) == 0.0750

# Worked problem 2: k-nearest-neighbor regression on the same 20 fixed inputs, exact decomposition.
# The fit at x0 averages the k training outcomes nearest x0 (ties broken by index), so its variance is
# sigma^2 / k and its bias is the mean of f over those neighbors minus f(x0).
print('Problem 2: k-NN on the 20 fixed inputs, exact squared bias, variance and total over the 201 test inputs')
knn_exact = {}
order = np.argsort(np.abs(grid[:, None] - x[None, :]), axis=1, kind='stable')
for k in range(1, 21):
    nb = fx[order[:, :k]].mean(1)
    b2 = math.fsum((nb - fg) ** 2) / grid.size
    v = SIG ** 2 / k
    knn_exact[k] = (b2, v, b2 + v + SIG ** 2)
for k in (1, 2, 3, 4, 5, 6, 8, 10, 20):
    b2, v, t = knn_exact[k]
    print(f'  k = {k:2d}: bias^2 {b2:.4f}  variance {v:.4f}  total {t:.4f}')
kbest = min(knn_exact, key=lambda k: knn_exact[k][2])
print(f'  best k = {kbest}: total {knn_exact[kbest][2]:.4f}; cubic polynomial {rows[3]["total"]:.4f} (exact {rows[3]["ex_total"]:.4f})')
assert kbest == 4
assert rnd(knn_exact[1][0], 4) == 0.0025 and rnd(knn_exact[1][2], 4) == 0.1825
assert rnd(knn_exact[3][0], 4) == 0.0058 and rnd(knn_exact[3][2], 4) == 0.1258
assert rnd(knn_exact[4][0], 4) == 0.0100 and rnd(knn_exact[4][2], 4) == 0.1225
assert rnd(knn_exact[5][2], 4) == 0.1246 and rnd(knn_exact[10][2], 4) == 0.1968
assert rnd(knn_exact[20][2], 4) == 0.6017 and abs(knn_exact[20][2] - rows[0]['ex_total']) < 1e-12
assert rnd(rows[3]['ex_total'], 4) == 0.1121 and rnd(rows[3]['total'], 4) == 0.1122
# distance from x0 to its fourth nearest training input: at most 0.1 on [0.075, 0.925], up to 0.175 nearer the ends
d4 = np.abs(x[order[:, 3]] - grid)
inner = (grid >= x[1] - 1e-12) & (grid <= x[-2] + 1e-12)       # 0.075 to 0.925
print(f'  4th-neighbor distance: interior max {d4[inner].max():.3f}, overall max {d4.max():.3f}')
assert rnd(d4[inner].max(), 3) == 0.1 and rnd(d4.max(), 3) == 0.175
assert [rnd(v, 3) for v in sorted(np.abs(x - 0.0))[:4]] == [0.025, 0.075, 0.125, 0.175]

# Worked problem 3: where the variance of a high-degree fit sits. Var f^(x0) = sigma^2 ||h(x0)||^2.
print('Problem 3: variance of the fitted value at single inputs, exact')
p3 = {}
for d in (3, 12):
    A = design(x, d)
    pinv = np.linalg.pinv(A)
    for x0v in (0.0, 0.025, 0.5, 0.975, 1.0):
        h = design(np.array([x0v]), d) @ pinv
        p3[(d, x0v)] = float(SIG ** 2 * (h ** 2).sum())
    print(f'  degree {d:2d}: ' + '  '.join(f'x0={k[1]}: {v:.4f}' for k, v in p3.items() if k[0] == d))
assert rnd(p3[(3, 0.5)], 4) == 0.0102 and rnd(p3[(3, 0.025)], 4) == 0.0506 and rnd(p3[(3, 0.0)], 4) == 0.0741
assert rnd(p3[(12, 0.5)], 4) == 0.0424 and rnd(p3[(12, 0.025)], 4) == 0.0900
assert rnd(p3[(12, 1.0)], 2) == 32.17 and rnd(p3[(12, 0.0)], 2) == 32.17
assert rnd(p3[(12, 0.0)] / SIG ** 2, 0) == 357 and rnd(p3[(3, 0.0)] / p3[(3, 0.5)], 1) == 7.3
A12 = design(x, 12)
var12 = SIG ** 2 * ((design(grid, 12) @ np.linalg.pinv(A12)) ** 2).sum(1)
outside = (grid < x[0]) | (grid > x[-1])
share_out = math.fsum(var12[outside]) / math.fsum(var12)
print(f'  degree 12: {int(outside.sum())} test inputs beyond the outermost training inputs carry '
      f'{share_out:.3f} of the summed variance')
assert int(outside.sum()) == 10 and rnd(share_out, 2) == 0.88
print('review-pass asserts passed')

# == Revision (Dec 2026), appended: asserts for every number the page prints from sections 1 to 5, and the
# new numbers of the revision (the best degree over more sample sizes, the paired comparison of the plane with
# nearest neighbors on the diabetes splits, where the training and test curves cross, and the sampling error
# of the single-point check). Nothing above is changed; this block reads only what the sections computed.
print('\n== Revision (Dec 2026)')
from scipy import stats  # noqa: E402

# Section 1 table, as printed on the page (degrees 0-6, 8, 10-12): squared bias, variance, sum, measured, training.
PAGE_TABLE = {
    0: (0.5072, 0.0045, 0.6017, 0.6022, 0.5930), 1: (0.1756, 0.0091, 0.2747, 0.2749, 0.2527),
    2: (0.0533, 0.0138, 0.1570, 0.1573, 0.1273), 3: (0.0036, 0.0186, 0.1122, 0.1125, 0.0750),
    4: (0.0004, 0.0237, 0.1141, 0.1143, 0.0677), 5: (0.0000, 0.0292, 0.1192, 0.1194, 0.0629),
    6: (0.0000, 0.0356, 0.1256, 0.1258, 0.0583), 8: (0.0000, 0.0548, 0.1448, 0.1449, 0.0493),
    10: (0.0000, 0.1149, 0.2049, 0.2048, 0.0405), 11: (0.0000, 0.2270, 0.3170, 0.3169, 0.0361),
    12: (0.0002, 0.6172, 0.7074, 0.7073, 0.0316)}
for d, vals in PAGE_TABLE.items():
    r = rows[d]
    assert tuple(rnd(v, 4) for v in (r['bias2'], r['var'], r['total'], r['test'], r['train'])) == vals, d
assert all(rows[d + 1]['var'] > rows[d]['var'] for d in range(12))        # variance rises at every degree
assert all(rows[d + 1]['train'] < rows[d]['train'] for d in range(12))    # training MSE falls at every degree
assert rows[2]['train'] > SIG ** 2 and all(rows[d]['train'] < SIG ** 2 for d in range(3, 13))
assert all(rows[d]['bias2'] < 0.0005 for d in range(4, 13))      # simulated squared bias below 0.0005 from degree 4
assert best['d'] == 3 and rnd(rows[12]['total'] / best['total'], 1) == 6.3
gap_sum = max(abs(r['total'] - r['test']) for r in rows)
print(f'largest |sum of terms - measured test MSE| over the 13 degrees: {gap_sum:.5f}')
assert gap_sum < 0.0005
ratio3 = rows[3]['var'] / rows[3]['bias2']
print(f'degree 3: variance / squared bias = {ratio3:.2f}')
assert rnd(ratio3, 1) == 5.1
# second-lowest expected test error, to show the minimum is not a near tie
second = sorted(rows, key=lambda r: r['total'])[1]
print(f'second-lowest expected test error: degree {second["d"]}, {second["total"]:.4f} '
      f'(degree 3 lower by {second["total"] - best["total"]:.4f})')
assert second['d'] == 4
# exact against simulated totals
jmax = max(range(13), key=lambda d: abs(rows[d]['total'] - rows[d]['ex_total']))
assert jmax == 11 and rnd(maxdiff, 4) == 0.0033
assert rnd(rows[3]['ex_total'], 4) == 0.1121 and rnd(rows[12]['ex_bias2'], 4) == 0.0000
assert all(rnd(rows[d]['ex_bias2'], 4) == 0.0 for d in range(5, 13))
# in-sample variance identity
for d in (0, 3, 12):
    assert abs(rows[d]['in_var'] - SIG ** 2 * (d + 1) / N) < 1e-12
assert rnd(rows[12]['in_var'], 4) == 0.0585 and rnd(rows[3]['in_var'], 4) == 0.0180

# Section 3: the single test point, and the sampling error of its measured column.
assert rnd(f(0.9), 4) == -0.9775
PAGE_POINT = {1: (-0.6609, 0.3166, 0.1149), 3: (-0.9705, 0.0071, 0.1357), 9: (-0.9756, 0.0019, 0.2228)}
for d, (m, b, s) in PAGE_POINT.items():
    assert (rnd(point[d]['mean'], 4), rnd(point[d]['bias'], 4), rnd(point[d]['sd'], 4)) == (m, b, s), d
# The point's measured column: section 3 drew its fresh outcomes from the shared generator after section 1's
# draws, so replaying the same seed and draws in order reproduces them exactly; the gap between each sum and
# its measured value is then compared with the measured value's standard error over the 10,000 sets.
rr = np.random.default_rng(742)
rr.normal(0, SIG, (R, N))
rr.normal(0, SIG, (R, grid.size))
pt_gap = {}
for d in (1, 3, 9):
    A = design(x, d)
    pred = ((Y @ np.linalg.pinv(A).T) @ design(x0, d).T)[:, 0]
    sq = (f(0.9) + rr.normal(0, SIG, R) - pred) ** 2
    m, s_ = float(pred.mean()), float(pred.std())
    total_pt = (m - f(0.9)) ** 2 + s_ ** 2 + SIG ** 2
    se = float(sq.std(ddof=1) / np.sqrt(R))
    pt_gap[d] = (total_pt, float(sq.mean()), se)
    print(f'x0 = 0.9, degree {d}: sum {total_pt:.4f}, measured {sq.mean():.4f}, gap {sq.mean() - total_pt:+.4f}, '
          f'standard error of the measured value {se:.4f} (gap / SE {(sq.mean() - total_pt) / se:+.2f})')
assert [rnd(pt_gap[d][0], 4) for d in (1, 3, 9)] == [0.2035, 0.1085, 0.1396]
assert [rnd(pt_gap[d][1], 4) for d in (1, 3, 9)] == [0.2041, 0.1103, 0.1427]
assert max(abs(pt_gap[d][1] - pt_gap[d][0]) for d in (1, 3, 9)) < 0.0032
assert all(abs(pt_gap[d][1] - pt_gap[d][0]) < 2 * pt_gap[d][2] for d in (1, 3, 9))
assert max(abs(pt_gap[d][1] - pt_gap[d][0]) / pt_gap[d][2] for d in (1, 3, 9)) < 1.6
assert rnd(min(pt_gap[d][2] for d in (1, 3, 9)), 4) == 0.0016 and rnd(max(pt_gap[d][2] for d in (1, 3, 9)), 4) == 0.0025

# Section 4: n = 80, and the best degree over more sample sizes (exact, same f, sigma and 201 test inputs).
assert b80['d'] == 4 and rnd(b80['total'], 4) == 0.0962 and rnd(rows80[12]['total'], 4) == 0.1063
assert rnd(rows80[2]['bias2'], 4) == 0.0532 and rnd(rows[2]['bias2'], 4) == 0.0533
assert all(rows80[d]['var'] < rows[d]['ex_var'] for d in DEG)                 # every degree's variance falls
assert max(abs(rows80[d]['bias2'] - rows[d]['ex_bias2']) for d in DEG) < 0.0002   # bias almost unchanged
best_by_n = {}
for nn in (20, 40, 80, 160, 320, 640):
    xn = (np.arange(nn) + 0.5) / nn
    tot = []
    for d in DEG:
        H = design(grid, d) @ np.linalg.pinv(design(xn, d))
        tot.append(float(np.mean((H @ f(xn) - fg) ** 2)) + float(SIG ** 2 * np.mean((H ** 2).sum(1))) + SIG ** 2)
    dbest = int(np.argmin(tot))
    best_by_n[nn] = (dbest, tot[dbest], tot[12])
    print(f'n = {nn:3d}: best degree {dbest} ({tot[dbest]:.4f}); degree 12: {tot[12]:.4f}')
assert best_by_n[20][0] == 3 and best_by_n[80][0] == 4
assert [best_by_n[nn][0] for nn in (20, 40, 80, 160, 320, 640)] == [3, 4, 4, 4, 5, 5]

# Section 5: diabetes nearest neighbors, the page's table and the comparison with the plane.
assert len(counts) == 432 and int((counts > 1).sum()) == 10 and n - n // 3 == 295 and n // 3 == 147
PAGE_KNN = {1: (44.6, 5959.3, 77.2), 2: (1492.1, 4535.9, 67.3), 5: (2450.3, 3670.2, 60.6),
            10: (2843.1, 3436.8, 58.6), 20: (3020.5, 3306.0, 57.5), 30: (3119.0, 3296.3, 57.4),
            50: (3243.0, 3328.4, 57.7), 100: (3415.5, 3426.7, 58.5), 150: (3721.8, 3712.6, 60.9)}
for k, (a, b, c) in PAGE_KNN.items():
    assert (rnd(mtr[k - 1], 1), rnd(mte[k - 1], 1), rnd(np.sqrt(mte[k - 1]), 1)) == (a, b, c), k
assert ks[jb] == 28 and rnd(mte[jb], 1) == 3295.9 and rnd(np.sqrt(mte[jb]), 1) == 57.4
assert rnd(np.mean(lin), 1) == 3223.1 and rnd(np.mean(mean_only), 1) == 5935.2
assert rnd(np.percentile(te[:, jb], 10), 0) == 2954 and rnd(np.percentile(te[:, jb], 90), 0) == 3754
order_k = np.argsort(mte)
print(f'second-lowest mean test MSE: k = {ks[order_k[1]]}, {mte[order_k[1]]:.1f} (k = 28 lower by '
      f'{mte[order_k[1]] - mte[jb]:.1f})')
lo, hi = 15, 50
print(f'mean test MSE over k = {lo} to {hi}: {mte[lo - 1:hi].min():.1f} to {mte[lo - 1:hi].max():.1f}')
cross = next(k for k in ks if mtr[k - 1] >= mte[k - 1])
print(f'first k at which mean training MSE reaches mean test MSE: {cross} '
      f'(training {mtr[cross - 1]:.1f}, test {mte[cross - 1]:.1f})')
assert all(mtr[k - 1] < mte[k - 1] for k in ks if k < cross)
assert cross == 113 and ks[order_k[1]] == 29 and rnd(mte[order_k[1]] - mte[jb], 1) == 0.5
assert rnd(mte[lo - 1:hi].max(), 1) == 3331.2
# Paired comparison of the plane with nearest neighbors at k = 28, over the 100 splits. k = 28 was chosen as
# the k with the lowest mean test MSE on these same test sets, so nearest neighbors is favored. The splits share
# patients, so the naive paired t-test overstates the evidence; the corrected resampled t-test of Nadeau and
# Bengio (2000, section 3) inflates the variance of the mean difference by (1/J + n_test/n_train).
dif = np.array(lin) - te[:, jb]
J = len(dif)
mdif, sdif = float(dif.mean()), float(dif.std(ddof=1))
t_naive = mdif / (sdif / np.sqrt(J))
t_corr = mdif / (sdif * np.sqrt(1 / J + (n // 3) / (n - n // 3)))
p_naive = float(2 * stats.t.sf(abs(t_naive), J - 1))
p_corr = float(2 * stats.t.sf(abs(t_corr), J - 1))
nlow = int((dif < 0).sum())
print(f'plane minus k = 28, test MSE over {J} splits: mean {mdif:.1f}, SD {sdif:.1f}; plane lower on {nlow}; '
      f'naive paired t = {t_naive:.2f} (p = {p_naive:.2g}); corrected resampled t = {t_corr:.2f} (p = {p_corr:.3f})')
# the same comparison against k = 1..150 each: on how many k is the plane's mean lower
print(f'plane mean below the mean test MSE at every k from 1 to 150: {bool((np.mean(lin) < mte).all())}')
assert (np.mean(lin) < mte).all()
# Worked problem 2's ties: a test input midway between two training inputs is equally far from both, and
# the float distances above break such ties by rounding noise, not by index. Recompute the totals with the
# distances rounded to 12 decimals and exact ties broken toward the lower and toward the higher index.
Dr = np.round(np.abs(grid[:, None] - x[None, :]), 12)
ds = np.sort(Dr, axis=1)
o_lo = np.argsort(Dr, axis=1, kind='stable')
o_hi = N - 1 - np.argsort(Dr[:, ::-1], axis=1, kind='stable')
tie_tot = {}
for k in range(1, 21):
    tie_tot[k] = tuple(math.fsum((fx[o[:, :k]].mean(1) - fg) ** 2) / grid.size + SIG ** 2 / k + SIG ** 2
                       for o in (o_lo, o_hi))
ties4 = int((ds[:, 3] == ds[:, 4]).sum())
dev = max(abs(tie_tot[k][i] - knn_exact[k][2]) for k in range(1, 21) for i in (0, 1))
best_lo = min(tie_tot, key=lambda k: tie_tot[k][0])
best_hi = min(tie_tot, key=lambda k: tie_tot[k][1])
print(f'Problem 2 ties: {ties4} of 201 test inputs have their 4th and 5th nearest training inputs equally far; '
      f'largest change in a total over k = 1..20 under either tie rule {dev:.4f}; best k {best_lo} (lower index), '
      f'{best_hi} (higher index)')
assert ties4 == 16 and best_lo == 4 and best_hi == 4 and rnd(dev, 4) == 0.0007
# The opening example: the average straight-line fit (the least-squares line through the noiseless f, by
# linearity) falls across [0, 1] while sin(5x) rises to its peak at pi/10 and then falls, so the line lies above
# the curve at both ends and below it near the peak.
b1 = np.polyfit(x, fx, 1)
line = np.polyval(b1, np.array([0.0, np.pi / 10, 0.9]))
print(f'average degree-1 fit: slope {b1[0]:.2f}; at x = 0, pi/10, 0.9: {np.round(line, 4)} against f {np.round(f(np.array([0.0, np.pi / 10, 0.9])), 4)}')
assert rnd(b1[0], 2) == -2.01 and line[0] > 0 and line[1] < 1 and line[2] > f(0.9)
assert abs(np.polyval(b1, 0.9) - point[1]['mean']) < 0.01        # the simulated mean at 0.9 agrees
# Worked problems 1 and 2: the remaining printed cells.
assert rnd(p1[1][0], 4) == 0.0810 and rnd(p1[12][0], 4) == 0.0315
PAGE_KNN20 = {1: (0.0025, 0.0900, 0.1825), 2: (0.0034, 0.0450, 0.1384), 3: (0.0058, 0.0300, 0.1258),
              4: (0.0100, 0.0225, 0.1225), 5: (0.0166, 0.0180, 0.1246), 10: (0.0978, 0.0090, 0.1968),
              20: (0.5072, 0.0045, 0.6017)}
for k, vals in PAGE_KNN20.items():
    assert tuple(rnd(v, 4) for v in knn_exact[k]) == vals, k
# Section 4 compared exact with exact: n = 20 exact totals.
assert rnd(rows[12]['ex_total'], 4) == 0.7065 and rnd(rows[2]['ex_bias2'], 4) == 0.0533
REV = dict(gap_sum=gap_sum, ratio3=ratio3, best_by_n=best_by_n, cross=cross, mdif=mdif, sdif=sdif, nlow=nlow,
           t_naive=t_naive, p_naive=p_naive, t_corr=t_corr, p_corr=p_corr)
assert rnd(mdif, 1) == -72.8 and rnd(sdif, 1) == 108.8 and nlow == 75
assert rnd(t_corr, 2) == -0.94 and rnd(p_corr, 2) == 0.35 and p_naive < 1e-8
assert rnd(ratio3, 1) == 5.1 and rnd(second['total'] - best['total'], 4) == 0.0019
print('revision asserts passed')
