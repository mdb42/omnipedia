"""Numbers for the Library article bagging.

1. One input: a fully grown regression tree and an average of 200 bagged trees fitted to 60 noisy
   points from f(x) = sin(2 pi x) on [0, 1] (noise sd 0.3, seed 742), for the figure; and, over 200
   fresh training sets of the same kind, the squared bias, variance and test MSE of one tree and of
   the bagged average (B = 200), measured at 200 grid points.
2. Which methods bagging helps: Friedman's (1991) first problem (ten uniform inputs, five of them
   irrelevant, N(0, 1) noise). 100 training sets of n = 200 (seed 2024) and 500 fixed test points.
   For least squares, 10-nearest-neighbor regression, a depth-2 regression tree and a fully grown
   regression tree: squared bias, variance and expected test MSE (noise variance 1 included), for
   the method alone and bagged with B = 50 (BaggingRegressor, bootstrap samples of size n).
   Also the test MSE of the bagged full tree as B grows (the average of its first B trees).
3. Classification, breast cancer (load_breast_cancer), 10-fold stratified CV (shuffled,
   random_state=0; the folds of random-forests.py): logistic regression, 5-nearest neighbors and
   1-nearest neighbor (inputs standardized), each alone and bagged (B = 100), with the share of cases
   on which the bagged and unbagged predictions agree.
4. The randomized classifier of Hastie, Tibshirani and Friedman (2009, Section 8.7): error 0.6
   alone, and the error of a majority vote of B independent copies.
Writes data/bagging.json for tools/figures/bagging.py.

Run: python tools/experiments/data-science/bagging.py   (takes a few minutes)
"""
import os
import sys
from math import comb

import numpy as np
from sklearn.base import clone
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import BaggingClassifier, BaggingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

out = {}

print('=== 1. One input: a tree and a bagged tree ===')
f1 = lambda x: np.sin(2 * np.pi * x)  # noqa: E731
rng = np.random.default_rng(742)
n1, s1 = 60, 0.3
x = np.sort(rng.random(n1))
yy = f1(x) + rng.normal(0, s1, n1)
grid = np.linspace(0, 1, 400)
tree = DecisionTreeRegressor(random_state=0).fit(x[:, None], yy)
bag = BaggingRegressor(DecisionTreeRegressor(), n_estimators=200, random_state=0).fit(x[:, None], yy)
some = [e.predict(grid[:, None]) for e in bag.estimators_[:5]]
out['onedim'] = {'x': x.tolist(), 'y': yy.tolist(), 'grid': grid.tolist(), 'f': f1(grid).tolist(),
                 'tree': tree.predict(grid[:, None]).tolist(), 'bag': bag.predict(grid[:, None]).tolist(),
                 'some': [s.tolist() for s in some]}
print(f'  figure data set: tree leaves {tree.get_n_leaves()}; squared error to the truth on the grid: '
      f'tree {np.mean((tree.predict(grid[:, None]) - f1(grid)) ** 2):.4f}, '
      f'bagged {np.mean((bag.predict(grid[:, None]) - f1(grid)) ** 2):.4f}')
g2 = np.linspace(0.0025, 0.9975, 200)
P_t, P_b = [], []
for r in range(200):
    xr = rng.random(n1)
    yr = f1(xr) + rng.normal(0, s1, n1)
    P_t.append(DecisionTreeRegressor(random_state=r).fit(xr[:, None], yr).predict(g2[:, None]))
    P_b.append(BaggingRegressor(DecisionTreeRegressor(), n_estimators=200, random_state=r)
               .fit(xr[:, None], yr).predict(g2[:, None]))
od = {}
for lab, P in (('tree', np.array(P_t)), ('bagged', np.array(P_b))):
    b2 = np.mean((P.mean(0) - f1(g2)) ** 2)
    v = np.mean(P.var(0))
    od[lab] = {'bias2': b2, 'var': v, 'mse': b2 + v + s1 ** 2}
    print(f'  200 training sets, {lab}: squared bias {b2:.4f}, variance {v:.4f}, '
          f'test MSE {b2 + v + s1 ** 2:.4f} (noise {s1 ** 2:.2f})')
out['onedim_bv'] = od

print('\n=== 2. Friedman #1: which methods bagging helps ===')


def friedman1(rng, m):
    X = rng.random((m, 10))
    f = 10 * np.sin(np.pi * X[:, 0] * X[:, 1]) + 20 * (X[:, 2] - 0.5) ** 2 + 10 * X[:, 3] + 5 * X[:, 4]
    return X, f


rng = np.random.default_rng(2024)
Xtest, ftest = friedman1(rng, 500)
R, n, B = 100, 200, 50
methods = {
    'least squares': LinearRegression(),
    '10-nearest neighbors': KNeighborsRegressor(10),
    'depth-2 tree': DecisionTreeRegressor(max_depth=2),
    'full tree': DecisionTreeRegressor(),
}
preds = {k: {'single': [], 'bagged': []} for k in methods}
Bgrid = [1, 2, 5, 10, 25, 50]
running = []
for r in range(R):
    X, f = friedman1(rng, n)
    yv = f + rng.normal(0, 1, n)
    for k, m in methods.items():
        preds[k]['single'].append(clone(m).set_params(**({'random_state': r} if 'tree' in k else {}))
                                  .fit(X, yv).predict(Xtest))
        bg = BaggingRegressor(clone(m), n_estimators=B, random_state=r).fit(X, yv)
        preds[k]['bagged'].append(bg.predict(Xtest))
        if k == 'full tree':
            each = np.array([e.predict(Xtest) for e in bg.estimators_])
            cum = np.cumsum(each, 0) / np.arange(1, B + 1)[:, None]
            running.append([np.mean((cum[b - 1] - ftest) ** 2) + 1 for b in Bgrid])
res = {}
for k in methods:
    res[k] = {}
    for kind in ('single', 'bagged'):
        P = np.array(preds[k][kind])
        b2 = np.mean((P.mean(0) - ftest) ** 2)
        v = np.mean(P.var(0))
        res[k][kind] = {'bias2': b2, 'var': v, 'mse': b2 + v + 1}
    s, bg = res[k]['single'], res[k]['bagged']
    print(f'  {k:22s} alone: bias2 {s["bias2"]:6.2f} var {s["var"]:6.2f} MSE {s["mse"]:6.2f} | '
          f'bagged: bias2 {bg["bias2"]:6.2f} var {bg["var"]:6.2f} MSE {bg["mse"]:6.2f} | '
          f'change in MSE {100 * (bg["mse"] - s["mse"]) / s["mse"]:+.1f}%')
Ps, Pb = np.array(preds['least squares']['single']), np.array(preds['least squares']['bagged'])
print(f'  least squares: mean |bagged - unbagged| prediction {np.mean(np.abs(Pb - Ps)):.3f}; '
      f'correlation {np.corrcoef(Pb.ravel(), Ps.ravel())[0, 1]:.4f}; sd of predictions {Ps.std():.2f}')
run = np.array(running).mean(0)
print('  bagged full tree, expected test MSE by number of trees: '
      + ', '.join(f'B={b}: {v:.2f}' for b, v in zip(Bgrid, run)))
out['friedman'] = {'methods': list(methods), 'res': res, 'Bgrid': Bgrid, 'running': run.tolist()}

print('\n=== 3. Breast cancer: bagging stable classifiers ===')
bc = load_breast_cancer()
X, y = bc.data, bc.target
skf = StratifiedKFold(10, shuffle=True, random_state=0)
cls = {
    'logistic regression': make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
    '5-nearest neighbors': make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    '1-nearest neighbor': make_pipeline(StandardScaler(), KNeighborsClassifier(1)),
}
bc_res = {}
for k, m in cls.items():
    a_s, a_b, agree = [], [], []
    for i, (tr, te) in enumerate(skf.split(X, y)):
        ps = clone(m).fit(X[tr], y[tr]).predict(X[te])
        pb = BaggingClassifier(clone(m), n_estimators=100, random_state=i).fit(X[tr], y[tr]).predict(X[te])
        a_s.append((ps == y[te]).mean())
        a_b.append((pb == y[te]).mean())
        agree.append(np.sum(ps == pb))
    bc_res[k] = {'single': float(np.mean(a_s)), 'bagged': float(np.mean(a_b)), 'agree': int(np.sum(agree))}
    print(f'  {k}: CV accuracy alone {np.mean(a_s):.3f}, bagged {np.mean(a_b):.3f}; '
          f'same prediction on {np.sum(agree)} of {len(y)} cases')
out['bc'] = bc_res

print('\n=== 4. Bagging a bad classifier (Hastie et al., 2009, Section 8.7) ===')
for Bv in (1, 11, 101):
    err = 1 - sum(comb(Bv, k) * 0.4 ** k * 0.6 ** (Bv - k) for k in range(Bv // 2 + 1, Bv + 1))
    print(f'  majority vote of {Bv} independent copies: error {err:.4f}')
print('  the ideal aggregate (infinitely many copies) always predicts 0: error 1.0')

save('bagging', out)


print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float (or Fraction)."""
    d = Decimal(v.numerator) / Decimal(v.denominator) if isinstance(v, Fraction) else Decimal(float(v))
    return float(d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Worked problem 1: the error of an average of B bootstrap members is A + V/B in expectation.
# Fit A and V by least squares to the six measured points (B = 1, 2, 5, 10, 25, 50) of section 2.
print('Problem 1: test MSE of the bagged full tree against 1/B')
Bv = np.array(Bgrid, dtype=float)
Amat = np.column_stack([np.ones_like(Bv), 1 / Bv])
(A_fit, V_fit), *_ = np.linalg.lstsq(Amat, run, rcond=None)
pred = A_fit + V_fit / Bv
print(f'  least-squares fit: A = {A_fit:.3f}, V = {V_fit:.3f}')
for b, m_, p in zip(Bgrid, run, pred):
    print(f'    B = {b:2d}: measured {m_:.3f}, A + V/B = {p:.3f}')
maxdev = float(np.max(np.abs(run - pred)))
print(f'  largest deviation {maxdev:.3f}')
assert rnd(A_fit, 2) == 6.04 and rnd(V_fit, 3) == 9.435 and rnd(maxdev, 3) == 0.050 and maxdev < 0.12
# two-point version from B = 1 and B = 50
V2 = (run[0] - run[-1]) / (1 - 1 / 50)
A2 = run[0] - V2
print(f'  from B = 1 and B = 50 alone: V = {V2:.3f}, A = {A2:.3f}; B = 10 predicted {A2 + V2 / 10:.3f}')
assert rnd(V2, 2) == 9.44 and rnd(A2, 2) == 6.01 and rnd(A2 + V2 / 10, 2) == 6.95
B_01 = math.ceil(V_fit / 0.1)
print(f'  V/B < 0.1 from B = {B_01}')
assert B_01 == 95
wpb1 = (A_fit, V_fit, maxdev)

# Worked problem 2: bagging the square of the mean adds bias.
# For the bootstrap mean ybar*, E*[ybar*^2] = ybar^2 + s_n^2 / n, with s_n^2 = (1/n) sum (y - ybar)^2.
print('Problem 2: bagging ybar^2 on the 60 points of section 1')
n_ = len(yy)
ybar = float(np.mean(yy))
s2n = float(np.mean((yy - ybar) ** 2))
closed = ybar ** 2 + s2n / n_
rngb = np.random.default_rng(7)
idx = rngb.integers(0, n_, size=(200_000, n_))
mc = float(np.mean(yy[idx].mean(1) ** 2))
print(f'  ybar = {ybar:.5f}, ybar^2 = {ybar ** 2:.6f}, s_n^2 = {s2n:.5f}; bagged closed form {closed:.6f}, '
      f'Monte Carlo with 200,000 bootstrap samples (seed 7) {mc:.6f}')
assert abs(mc - closed) < 5e-4
# over many training sets (the population of section 1: mu = 0, sigma^2 = 1/2 + 0.09)
sig2 = Fraction(1, 2) + Fraction(9, 100)
bias_plain = sig2 / n_
bias_bag = sig2 / n_ + (n_ - 1) * sig2 / n_ ** 2
print(f'  exact biases for estimating mu^2 = 0: plain {float(bias_plain):.6f} (= 0.59/60), bagged {float(bias_bag):.6f}')
assert rnd(bias_plain, 6) == 0.009833 and rnd(bias_bag, 6) == 0.019503
rngc = np.random.default_rng(8)
R2 = 20_000
Xs = rngc.random((R2, n_))
Ys = np.sin(2 * np.pi * Xs) + rngc.normal(0, s1, (R2, n_))
m_ = Ys.mean(1)
plain = m_ ** 2
bagd = m_ ** 2 + Ys.var(1) / n_
mse_plain = float(np.mean(plain ** 2))
mse_bag = float(np.mean(bagd ** 2))
print(f'  20,000 training sets (seed 8): mean plain {plain.mean():.6f}, mean bagged {bagd.mean():.6f}; '
      f'MSE plain {mse_plain:.3e}, bagged {mse_bag:.3e}, ratio {mse_bag / mse_plain:.2f}')
assert abs(plain.mean() - float(bias_plain)) < 3e-4 and abs(bagd.mean() - float(bias_bag)) < 3e-4
assert mse_bag > mse_plain
assert rnd(ybar, 5) == -0.05678 and rnd(s2n, 5) == 0.58491 and rnd(closed, 6) == 0.012972 and rnd(mc, 6) == 0.012939
assert rnd(mse_plain * 1e4, 2) == 2.89 and rnd(mse_bag * 1e4, 2) == 5.69 and rnd(mse_bag / mse_plain, 2) == 1.97
# normal-approximation values: 3 sigma^4 / n^2 and 6 sigma^4 / n^2
print(f'  normal approximation: plain {3 * float(sig2) ** 2 / n_ ** 2:.3e}, bagged {6 * float(sig2) ** 2 / n_ ** 2:.3e}')
assert rnd(3 * float(sig2) ** 2 / n_ ** 2 * 1e4, 2) == 2.90 and rnd(6 * float(sig2) ** 2 / n_ ** 2 * 1e4, 2) == 5.80
wpb2 = (ybar, s2n, closed, mc, mse_plain, mse_bag)

# Worked problem 3: how often can bagging change a 1-nearest-neighbor prediction?
# A test case's prediction can change only if its nearest training neighbor is in at most 50 of the
# 100 bootstrap samples. Each training fold has n = 512 or 513 cases.
print('Problem 3: bagged 1-nearest neighbor on the breast cancer folds')
fold_sizes = sorted({len(tr) for tr, te in skf.split(X, y)})
print(f'  training fold sizes {fold_sizes}')
assert fold_sizes == [512, 513]
probs = {}
for nf in fold_sizes:
    q = 1 - Fraction(nf - 1, nf) ** nf          # P(a given case is in a bootstrap sample)
    tail = sum((comb(100, k) * q ** k * (1 - q) ** (100 - k) for k in range(0, 51)), Fraction(0))
    probs[nf] = (q, tail)
    print(f'  n = {nf}: P(in a sample) = {float(q):.5f}; P(in at most 50 of 100) = {float(tail):.6f}; '
          f'expected cases out of 569: {569 * float(tail):.2f}')
q512, t512 = probs[512]
assert rnd(q512, 4) == 0.6325 and rnd(t512, 4) == 0.0046 and rnd(569 * t512, 2) == 2.62
assert probs[512][1] > 0 and abs(float(probs[513][1] - t512)) < 1e-5
print('Review pass checks passed.')
