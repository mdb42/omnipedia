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
