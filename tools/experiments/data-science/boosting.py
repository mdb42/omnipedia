"""Numbers for the Library article boosting.

1. AdaBoost by hand: ten points x = 1, ..., 10 on a line with labels + + + - - + + + - - (a
   constructed example), decision stumps (one threshold, either orientation; ties broken by the
   first threshold found, scanning left to right, '+' on the left first). For each round: weights,
   weighted error, coefficient beta = (1/2) ln((1 - err)/err), normalizer Z = 2 sqrt(err (1 - err)),
   the updated weights, the training error of the combined classifier, its average exponential loss
   and the bound prod Z (Freund and Schapire, 1997, Theorem 6).
2. A diagonal boundary: two inputs uniform on [0, 1], class +1 when x1 + x2 > 1 (seed 742), 200
   training and 10,000 test cases. One stump, 400 bagged stumps, and AdaBoost with 400 stumps (our
   implementation, checked against scikit-learn's AdaBoostClassifier). Training error, average
   exponential loss, the bound and test error by round.
   Mislabeled training data: 20 training sets of 200 (seed 9), each used twice, with clean labels and
   with 20% of the training labels flipped: median test error (against clean test labels) of AdaBoost
   with stumps, by round.
3. Gradient boosting by hand: the eight diabetes patients of regression-trees (the first eight in
   load_diabetes), inputs BMI and S5, squared-error loss, stumps, learning rate 0.5, three rounds;
   checked against scikit-learn's GradientBoostingRegressor.
4. The learning rate and the number of trees: Friedman's (1991) first problem, 30 training sets of
   n = 500 (seed 11) and 2,000 test points; GradientBoostingRegressor with depth-3 trees and
   learning rates 1, 0.5, 0.1, 0.05 and 0.01 (up to 5,000 trees); expected test MSE (noise variance
   1 included) by number of trees. Medians over the 30 runs and the interquartile range of each run's
   best test MSE. For comparison, a random forest (500 trees, m = 7) and a fully grown tree.
5. Real data. Diabetes (original units): 10-fold CV R squared (KFold shuffled, random_state=0, mean
   over folds) for gradient boosting with learning rate 0.05 and trees of depth 1, 2 and 3, as a
   function of the number of trees (up to 1,000); and with the number of trees chosen inside each
   training fold by early stopping on a 20% validation split. Breast cancer: 10-fold
   stratified CV accuracy (shuffled, random_state=0) for AdaBoost with 100 and 500 stumps and for
   gradient boosting (logistic loss, learning rate 0.05, depth 2, early stopping as above).
Writes data/boosting.json for tools/figures/boosting.py.

Run: python tools/experiments/data-science/boosting.py   (takes several minutes)
"""
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import (AdaBoostClassifier, BaggingClassifier, GradientBoostingClassifier,
                              GradientBoostingRegressor, RandomForestRegressor)
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

out = {}
np.set_printoptions(linewidth=150)

print('=== 1. AdaBoost by hand ===')
x = np.arange(1, 11, dtype=float)
y = np.array([1, 1, 1, -1, -1, 1, 1, 1, -1, -1])


def stump1d(x, y, w):
    best = None
    ths = np.concatenate([[x.min() - 0.5], (x[:-1] + x[1:]) / 2, [x.max() + 0.5]])
    for t in ths:
        for s in (1, -1):
            p = np.where(x <= t, s, -s)
            e = w[p != y].sum()
            if best is None or e < best[0] - 1e-12:
                best = (e, t, s, p)
    return best


w = np.ones(10) / 10
F = np.zeros(10)
prodZ = 1.0
rounds = []
for m in range(1, 4):
    e, t, s, p = stump1d(x, y, w)
    # count how many stumps tie for the best weighted error
    ties = []
    for t2 in np.concatenate([[0.5], (x[:-1] + x[1:]) / 2, [10.5]]):
        for s2 in (1, -1):
            p2 = np.where(x <= t2, s2, -s2)
            if abs(w[p2 != y].sum() - e) < 1e-12:
                ties.append((t2, s2))
    beta = 0.5 * np.log((1 - e) / e)
    Z = 2 * np.sqrt(e * (1 - e))
    prodZ *= Z
    F = F + beta * p
    wnew = w * np.exp(-beta * y * p)
    print(f'round {m}: weights before {np.round(w, 4)}')
    print(f'  stump: x <= {t} -> {"+" if s == 1 else "-"}, else {"-" if s == 1 else "+"}; misclassified points '
          f'{list((x[p != y]).astype(int))}; weighted error {e:.4f} ({e:.6f}); stumps tied: {ties}')
    print(f'  beta = 0.5 ln((1-err)/err) = {beta:.4f}; e^beta = {np.exp(beta):.4f}, e^-beta = {np.exp(-beta):.4f}; '
          f'Z = 2 sqrt(err(1-err)) = {Z:.4f}; sum of unnormalized weights {wnew.sum():.4f}')
    wn = wnew / wnew.sum()
    print(f'  weights after {np.round(wn, 4)}; weighted error of this stump under the new weights '
          f'{wn[p != y].sum():.4f}')
    tr_err = np.mean(np.sign(F) != y)
    exl = np.mean(np.exp(-y * F))
    print(f'  combined F = {np.round(F, 4)}')
    print(f'  training error {tr_err:.1f}; average exponential loss {exl:.4f}; product of Z {prodZ:.4f}')
    rounds.append({'t': t, 's': s, 'err': e, 'beta': beta, 'Z': Z, 'w': w.tolist(), 'wn': wn.tolist(),
                   'F': F.tolist(), 'train_err': tr_err, 'exp_loss': exl, 'prodZ': prodZ})
    w = wn
out['hand'] = {'x': x.tolist(), 'y': y.tolist(), 'rounds': rounds}
print(f'  the three coefficients sum to {sum(r["beta"] for r in rounds):.4f}')

print('\n=== 2. A diagonal boundary ===')
rng = np.random.default_rng(742)


def diag(rng, m):
    X = rng.random((m, 2))
    return X, np.where(X[:, 0] + X[:, 1] > 1, 1, -1)


Xtr, ytr = diag(rng, 200)
Xte, yte = diag(rng, 10_000)


def adaboost(X, y, M, Xtest=None):
    n = len(y)
    w = np.ones(n) / n
    F = np.zeros(n)
    Ft = np.zeros(len(Xtest)) if Xtest is not None else None
    hist = {'train_err': [], 'exp_loss': [], 'bound': [], 'test_F': []}
    prodZ = 1.0
    stumps = []
    for m in range(M):
        st = DecisionTreeClassifier(max_depth=1, random_state=0).fit(X, y, sample_weight=w)
        p = st.predict(X)
        e = w[p != y].sum() / w.sum()
        e = min(max(e, 1e-12), 1 - 1e-12)
        beta = 0.5 * np.log((1 - e) / e)
        prodZ *= 2 * np.sqrt(e * (1 - e))
        F += beta * p
        w = w * np.exp(-beta * y * p)
        w /= w.sum()
        stumps.append((beta, st))
        hist['train_err'].append(np.mean(np.sign(F) != y))
        hist['exp_loss'].append(np.mean(np.exp(-y * F)))
        hist['bound'].append(prodZ)
        if Xtest is not None:
            Ft += beta * st.predict(Xtest)
            hist['test_F'].append(Ft.copy())
    return stumps, hist


M = 400
stumps, hist = adaboost(Xtr, ytr, M, Xte)
test_err = [np.mean(np.sign(f) != yte) for f in hist['test_F']]
one = DecisionTreeClassifier(max_depth=1, random_state=0).fit(Xtr, ytr)
bagst = BaggingClassifier(DecisionTreeClassifier(max_depth=1), n_estimators=400, random_state=0).fit(Xtr, ytr)
print(f'  one stump: training error {1 - one.score(Xtr, ytr):.3f}, test error {1 - one.score(Xte, yte):.4f}')
print(f'  400 bagged stumps: training error {1 - bagst.score(Xtr, ytr):.3f}, test error {1 - bagst.score(Xte, yte):.4f}')
for m in (1, 2, 5, 10, 20, 50, 100, 200, 400):
    print(f'  AdaBoost, {m:3d} stumps: training error {hist["train_err"][m - 1]:.3f}, exp loss '
          f'{hist["exp_loss"][m - 1]:.4f}, bound {hist["bound"][m - 1]:.4f}, test error {test_err[m - 1]:.4f}')
first0 = next((i + 1 for i, v in enumerate(hist['train_err']) if v == 0), None)
last_nz = max(i + 1 for i, v in enumerate(hist['train_err']) if v > 0)
print(f'  training error first reaches 0 at round {first0}; last nonzero at round {last_nz} '
      f'({sum(v > 0 for v in hist["train_err"][first0 - 1:])} nonzero rounds after the first zero)')
print(f'  minimum test error {min(test_err):.4f} at round {int(np.argmin(test_err)) + 1}')
sk = AdaBoostClassifier(DecisionTreeClassifier(max_depth=1), n_estimators=M, random_state=0).fit(Xtr, ytr)
agree = np.mean(sk.predict(Xte) == np.sign(hist['test_F'][-1]))
print(f'  check: scikit-learn AdaBoostClassifier (SAMME) test error {1 - sk.score(Xte, yte):.4f}; '
      f'agrees with ours on {agree:.4f} of test cases')
gx = np.linspace(0, 1, 151)
GX = np.array([[a, b] for b in gx for a in gx])
Fg = sum(bt * st.predict(GX) for bt, st in stumps)
out['diag'] = {'Xtr': Xtr.tolist(), 'ytr': ytr.tolist(), 'grid': gx.tolist(),
               'stump': one.predict(GX).tolist(), 'bag': bagst.predict(GX).tolist(), 'ada': np.sign(Fg).tolist(),
               'train_err': hist['train_err'], 'exp_loss': hist['exp_loss'], 'bound': hist['bound'],
               'test_err': test_err,
               'stump_test': 1 - one.score(Xte, yte), 'bag_test': 1 - bagst.score(Xte, yte)}

print('  mislabeled training data (20% flipped), 20 training sets:')
rng = np.random.default_rng(9)
checkpoints = [10, 50, 100, 200, 400, 1000]
Mn = 1000
curves = {'ada_clean': [], 'ada_noisy': []}
for r in range(20):
    X, yc = diag(rng, 200)
    flip = rng.random(200) < 0.2
    yn = np.where(flip, -yc, yc)
    for lab, yy in (('ada_clean', yc), ('ada_noisy', yn)):
        _, h = adaboost(X, yy, Mn, Xte)
        curves[lab].append([np.mean(np.sign(f) != yte) for f in h['test_F']])
noise = {}
for lab, c in curves.items():
    med = np.median(np.array(c), 0)
    noise[lab] = med.tolist()
    print(f'    {lab}: median test error ' + ', '.join(f'M={m}: {med[m - 1]:.4f}' for m in checkpoints)
          + f'; minimum {med.min():.4f} at M={int(np.argmin(med)) + 1}')
out['noise'] = noise

print('\n=== 3. Gradient boosting by hand: eight patients ===')
Xd, yd, names = diabetes()
X8 = Xd[:8][:, [names.index('bmi'), names.index('s5')]]
y8 = yd[:8].astype(float)
nu = 0.5


def best_stump(X, r):
    best = None
    for j in range(X.shape[1]):
        xs = np.unique(X[:, j])
        for t in (xs[:-1] + xs[1:]) / 2:
            L = X[:, j] <= t
            rss = ((r[L] - r[L].mean()) ** 2).sum() + ((r[~L] - r[~L].mean()) ** 2).sum()
            if best is None or rss < best[0] - 1e-9:
                best = (rss, j, t, r[L].mean(), r[~L].mean(), L)
    return best


F8 = np.full(8, y8.mean())
print(f'  F0 = mean = {y8.mean():.4f}; RSS {((y8 - F8) ** 2).sum():.2f}')
gb_rounds = []
for m in range(1, 4):
    r = y8 - F8
    rss_r, j, t, gl, gr, L = best_stump(X8, r)
    F8 = F8 + nu * np.where(L, gl, gr)
    rss_after = ((y8 - F8) ** 2).sum()
    print(f'  round {m}: residuals {np.round(r, 2)}')
    print(f'    best stump: {["BMI", "S5"][j]} <= {t:.6g}; left {list(np.where(L)[0] + 1)} mean residual {gl:.4f}, '
          f'right mean residual {gr:.4f}; RSS of residuals after the stump {rss_r:.2f}')
    print(f'    F{m} = {np.round(F8, 4)}; training RSS {rss_after:.2f}')
    gb_rounds.append({'r': r.tolist(), 'j': int(j), 't': float(t), 'gl': gl, 'gr': gr,
                      'left': (np.where(L)[0] + 1).tolist(), 'F': F8.tolist(), 'rss': rss_after})
skgb = GradientBoostingRegressor(n_estimators=3, learning_rate=nu, max_depth=1, random_state=0).fit(X8, y8)
print(f'  check: scikit-learn predictions {np.round(skgb.predict(X8), 4)}')
F_full = np.full(8, y8.mean())
for m in range(1, 4):
    r = y8 - F_full
    _, j, t, gl, gr, L = best_stump(X8, r)
    F_full = F_full + np.where(L, gl, gr)
    print(f'  learning rate 1, round {m}: {["BMI", "S5"][j]} <= {t:.6g}; training RSS {((y8 - F_full) ** 2).sum():.2f}')
F_many = np.full(8, y8.mean())
rss_path = []
for m in range(1, 201):
    r = y8 - F_many
    _, j, t, gl, gr, L = best_stump(X8, r)
    F_many = F_many + nu * np.where(L, gl, gr)
    rss_path.append(((y8 - F_many) ** 2).sum())
print(f'  learning rate 0.5, training RSS after 10, 50, 200 rounds: {rss_path[9]:.2f}, {rss_path[49]:.2f}, '
      f'{rss_path[199]:.2f}')
out['gbhand'] = {'X': X8.tolist(), 'y': y8.tolist(), 'rounds': gb_rounds}

print('\n=== 4. Learning rate and number of trees (Friedman #1, n = 500) ===')


def friedman1(rng, m):
    X = rng.random((m, 10))
    f = 10 * np.sin(np.pi * X[:, 0] * X[:, 1]) + 20 * (X[:, 2] - 0.5) ** 2 + 10 * X[:, 3] + 5 * X[:, 4]
    return X, f


rng = np.random.default_rng(11)
Xt, ft = friedman1(rng, 2000)
rates = {1.0: 1000, 0.5: 1000, 0.1: 2000, 0.05: 3000, 0.01: 5000}
lr_curves = {nu_: [] for nu_ in rates}
rf_mse, tree_mse = [], []
for r in range(30):
    X, f = friedman1(rng, 500)
    yv = f + rng.normal(0, 1, 500)
    for nu_, Mmax in rates.items():
        g = GradientBoostingRegressor(n_estimators=Mmax, learning_rate=nu_, max_depth=3, random_state=r).fit(X, yv)
        lr_curves[nu_].append([np.mean((p - ft) ** 2) + 1 for p in g.staged_predict(Xt)])
    rf = RandomForestRegressor(500, max_features=7, random_state=r, n_jobs=-1).fit(X, yv)
    rf_mse.append(np.mean((rf.predict(Xt) - ft) ** 2) + 1)
    tree_mse.append(np.mean((DecisionTreeRegressor(random_state=r).fit(X, yv).predict(Xt) - ft) ** 2) + 1)
lr_out = {}
for nu_, cs in lr_curves.items():
    C = np.array(cs)
    med = np.median(C, 0)
    best_each = C.min(1)
    q1, q3 = np.percentile(best_each, [25, 75])
    mb = int(np.argmin(med)) + 1
    lr_out[str(nu_)] = {'median': med.tolist(), 'best_M': mb, 'best': float(med.min()),
                        'q1': q1, 'q3': q3, 'last': float(med[-1])}
    at = {m: med[m - 1] for m in (10, 100, 1000) if m <= len(med)}
    print(f'  rate {nu_}: median curve minimum {med.min():.3f} at M = {mb}; each run best: median '
          f'{np.median(best_each):.3f} (IQR {q1:.3f} to {q3:.3f}); median MSE at '
          + ', '.join(f'M={m}: {v:.3f}' for m, v in at.items()) + f'; at M = {len(med)}: {med[-1]:.3f}')
print(f'  random forest (500 trees, m = 7): median test MSE {np.median(rf_mse):.3f} '
      f'(IQR {np.percentile(rf_mse, 25):.3f} to {np.percentile(rf_mse, 75):.3f})')
print(f'  one fully grown tree: median test MSE {np.median(tree_mse):.3f}')
out['lr'] = {'curves': lr_out, 'rf': float(np.median(rf_mse)), 'tree': float(np.median(tree_mse))}

print('\n=== 5. Real data ===')
kf = KFold(10, shuffle=True, random_state=0)
gbreal = {}
Ms = [50, 100, 200, 300, 500, 1000]
staged = {}
for d in (1, 2, 3):
    R2 = []
    for tr, te in kf.split(Xd):
        g = GradientBoostingRegressor(n_estimators=1000, learning_rate=0.05, max_depth=d, random_state=0)
        g.fit(Xd[tr], yd[tr])
        yt = yd[te]
        R2.append([1 - np.sum((yt - p) ** 2) / np.sum((yt - yt.mean()) ** 2) for p in g.staged_predict(Xd[te])])
    curve = np.mean(R2, 0)
    staged[d] = curve.tolist()
    print(f'  diabetes, depth {d}, learning rate 0.05: 10-fold CV R^2 by number of trees: '
          + ', '.join(f'M={m}: {curve[m - 1]:.3f}' for m in Ms)
          + f'; best {curve.max():.3f} at M={int(np.argmax(curve)) + 1}')
gbreal['diabetes_staged'] = staged
for d in (1, 2, 3):
    g = GradientBoostingRegressor(n_estimators=2000, learning_rate=0.05, max_depth=d, n_iter_no_change=20,
                                  validation_fraction=0.2, random_state=0)
    sc = cross_val_score(g, Xd, yd, cv=kf, scoring='r2')
    ns = [g.fit(Xd[tr], yd[tr]).n_estimators_ for tr, _ in kf.split(Xd)]
    gbreal[f'diabetes_d{d}'] = float(sc.mean())
    print(f'  diabetes, gradient boosting depth {d}: 10-fold CV R^2 {sc.mean():.3f}; trees chosen per fold '
          f'median {np.median(ns):.0f} (range {min(ns)} to {max(ns)})')
bc = load_breast_cancer()
Xb, yb = bc.data, bc.target
skf = StratifiedKFold(10, shuffle=True, random_state=0)
for Mv in (100, 500):
    a = cross_val_score(AdaBoostClassifier(DecisionTreeClassifier(max_depth=1), n_estimators=Mv, random_state=0),
                        Xb, yb, cv=skf).mean()
    gbreal[f'bc_ada{Mv}'] = float(a)
    print(f'  breast cancer, AdaBoost with {Mv} stumps: 10-fold CV accuracy {a:.3f}')
g = GradientBoostingClassifier(n_estimators=2000, learning_rate=0.05, max_depth=2, n_iter_no_change=20,
                               validation_fraction=0.2, random_state=0)
a = cross_val_score(g, Xb, yb, cv=skf).mean()
gbreal['bc_gb'] = float(a)
print(f'  breast cancer, gradient boosting (depth 2, rate 0.05, early stopping): 10-fold CV accuracy {a:.3f}')
out['real'] = gbreal

save('boosting', out)


print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402

from scipy.optimize import minimize_scalar  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Body: each AdaBoost factor with err = 1/2 - gamma is sqrt(1 - 4 gamma^2) <= exp(-2 gamma^2).
for g in (0.05, 0.1, 0.3, 0.45):
    assert abs(2 * math.sqrt((0.5 - g) * (0.5 + g)) - math.sqrt(1 - 4 * g * g)) < 1e-12
    assert math.sqrt(1 - 4 * g * g) <= math.exp(-2 * g * g)
# Body: the exponential loss is minimized by half the log-odds; check numerically at P = 0.8.
res = minimize_scalar(lambda f: 0.8 * math.exp(-f) + 0.2 * math.exp(f))
assert abs(res.x - 0.5 * math.log(4)) < 1e-6

x10 = np.arange(1, 11, dtype=float)
y10 = np.array([1, 1, 1, -1, -1, 1, 1, 1, -1, -1])

# Worked problem 1: one round of gradient boosting with the logistic loss on the ten points.
print('Problem 1: logistic-loss gradient boosting, one stump, on the ten points')
y01 = (y10 == 1).astype(float)
f0 = math.log(y01.mean() / (1 - y01.mean()))
p0 = 1 / (1 + math.exp(-f0))
r0 = y01 - p0
dev = lambda f: -2 * float(np.sum(y01 * f - np.log1p(np.exp(f))))  # noqa: E731
print(f'  f0 = ln(6/4) = {f0:.4f}; p0 = {p0:.2f}; pseudo-residuals {np.round(r0, 2)}; deviance {dev(np.full(10, f0)):.4f}')
best = None
for t in (x10[:-1] + x10[1:]) / 2:
    L = x10 <= t
    rss = ((r0[L] - r0[L].mean()) ** 2).sum() + ((r0[~L] - r0[~L].mean()) ** 2).sum()
    if best is None or rss < best[0] - 1e-12:
        best = (rss, t, L)
rss_s, t_s, L_s = best
print(f'  least-squares stump on the residuals: x <= {t_s}; RSS {rss_s:.4f}')
newton, exact = {}, {}
for side, mask in (('left', L_s), ('right', ~L_s)):
    g_n = r0[mask].sum() / (p0 * (1 - p0) * mask.sum())
    ex = minimize_scalar(lambda g: dev(np.where(mask, f0 + g, f0)))  # noqa: B023
    newton[side], exact[side] = g_n, ex.x
    print(f'  {side} leaf ({int(mask.sum())} points, {int(y01[mask].sum())} positive): Newton step {g_n:.4f}, '
          f'exact line search {ex.x:.4f}')
f1 = f0 + np.where(L_s, newton['left'], newton['right'])
f1x = f0 + np.where(L_s, exact['left'], exact['right'])
print(f'  deviance after the Newton step {dev(f1):.4f}; after the exact step {dev(f1x):.4f}')
from sklearn.ensemble import GradientBoostingClassifier as _GBC  # noqa: E402
skc = _GBC(n_estimators=1, learning_rate=1.0, max_depth=1, random_state=0).fit(x10[:, None], y01)
sk_f = skc.decision_function(x10[:, None])
print(f'  scikit-learn decision function {np.round(sk_f, 4)}')
assert np.allclose(sk_f, f1, atol=1e-8)
assert t_s == 8.5 and rnd(f0, 4) == 0.4055
assert rnd(newton['left'], 4) == 0.625 and rnd(newton['right'], 4) == -2.5
assert abs(exact['left'] - math.log(2)) < 1e-5 and exact['right'] < -20   # the pure leaf's exact step diverges
assert rnd(dev(np.full(10, f0)), 4) == 13.4602 and rnd(dev(f1), 4) == 9.4689
assert abs(dev(f1x) - (-2 * (6 * math.log(0.75) + 2 * math.log(0.25)))) < 1e-6 and rnd(dev(f1x), 4) == 8.9974
wpg1 = (f0, t_s, newton, exact, dev(np.full(10, f0)), dev(f1), dev(f1x))

# Worked problem 2: when must AdaBoost's training error be zero?
# If the average exponential loss is below 1/n, no case can have a negative margin.
print('Problem 2: AdaBoost on the ten points beyond three rounds')
w = np.ones(10) / 10
F10 = np.zeros(10)
prodZ, first_zero, first_bound = 1.0, None, None
log = []
for m in range(1, 61):
    e, t, s, p = stump1d(x10, y10, w)
    beta = 0.5 * np.log((1 - e) / e)
    prodZ *= 2 * np.sqrt(e * (1 - e))
    F10 = F10 + beta * p
    w = w * np.exp(-beta * y10 * p)
    w = w / w.sum()
    tr = np.mean(np.sign(F10) != y10)
    exl = float(np.mean(np.exp(-y10 * F10)))
    assert abs(exl - prodZ) < 1e-9
    log.append((m, e, tr, prodZ))
    if first_zero is None and tr == 0:
        first_zero = m
    if first_bound is None and prodZ < 0.1:
        first_bound = m
errs = [r[1] for r in log]
print(f'  training error first 0 at round {first_zero}; product of Z first below 1/10 at round {first_bound} '
      f'({log[first_bound - 1][3]:.4f}); largest weighted error over 60 rounds {max(errs):.4f}, smallest {min(errs):.4f}')
for m in (3, 5, first_bound - 1, first_bound):
    print(f'    round {m}: err {log[m - 1][1]:.4f}, training error {log[m - 1][2]:.1f}, product {log[m - 1][3]:.4f}')
assert first_zero == 3 and first_bound == 10 and rnd(log[9][3], 4) == 0.0913 and rnd(log[8][3], 4) == 0.1161
assert rnd(max(errs), 4) == 0.2 and rnd(min(errs), 4) == 0.1875
# the gamma bound: every err <= 0.2, so gamma >= 0.3 and the product is at most exp(-0.18 M)
assert all(e <= 0.2 + 1e-12 for e in errs) and all(r[3] <= math.exp(-0.18 * r[0]) for r in log)
M_gamma = math.ceil(math.log(10) / 0.18)
print(f'  the gamma bound exp(-0.18 M) guarantees a product below 1/10 from round {M_gamma}')
assert M_gamma == 13
wpg2 = (first_zero, first_bound, log)

# Worked problem 3: gradient boosting with absolute error on the eight patients, one round, nu = 0.5.
print('Problem 3: absolute-error gradient boosting on the eight patients')
f0a = float(np.median(y8))
ra = np.sign(y8 - f0a)
print(f'  f0 = median = {f0a}; signs of the residuals {ra}; sum of absolute errors {np.abs(y8 - f0a).sum():.2f}')
rss_a, ja, ta, gla, gra, La = best_stump(X8, ra)
res_abs = y8 - f0a
leaf_l, leaf_r = float(np.median(res_abs[La])), float(np.median(res_abs[~La]))
F8a = f0a + 0.5 * np.where(La, leaf_l, leaf_r)
print(f'  stump fitted to the signs: {["BMI", "S5"][ja]} <= {ta:.6g}; left {list(np.where(La)[0] + 1)}; '
      f'leaf medians of the residuals {leaf_l:.2f} (left), {leaf_r:.2f} (right)')
print(f'  predictions {np.round(F8a, 3)}; sum of absolute errors {np.abs(y8 - F8a).sum():.2f}')
ska = GradientBoostingRegressor(loss='absolute_error', n_estimators=1, learning_rate=0.5, max_depth=1,
                                random_state=0).fit(X8, y8)
print(f'  scikit-learn {np.round(ska.predict(X8), 3)}')
assert np.allclose(ska.predict(X8), F8a)
assert f0a == 136.5 and ja == 1 and rnd(ta, 5) == 4.48165 and list(np.where(La)[0] + 1) == [2, 5, 6, 7, 8]
assert (leaf_l, leaf_r) == (-39.5, 14.5) and np.abs(y8 - f0a).sum() == 266 and np.abs(y8 - F8a).sum() == 227
wpg3 = (f0a, ja, ta, leaf_l, leaf_r, np.abs(y8 - f0a).sum(), np.abs(y8 - F8a).sum())

# Review fixes: the eight-patient RSS after 200 rounds is small but not zero.
print(f'Eight patients, nu = 0.5: RSS after 10, 50, 200 rounds {rss_path[9]:.4f}, {rss_path[49]:.4f}, {rss_path[199]:.4f}')
assert rnd(rss_path[9], 2) == 1553.81 and rnd(rss_path[49], 2) == 35.79
assert 0 < rss_path[199] < 0.001 and rnd(rss_path[199], 4) == 0.0006

# Review fixes: interquartile ranges of the label-noise experiment (20 training sets).
print('Label-noise experiment, test error over the 20 training sets: median (IQR)')
iq = {}
for lab in ('ada_clean', 'ada_noisy'):
    A_ = np.array(curves[lab])
    for m in (69, 1000):
        q1, med_, q3 = np.percentile(A_[:, m - 1], [25, 50, 75])
        iq[(lab, m)] = (med_, q1, q3)
        print(f'  {lab}, M = {m}: {med_:.4f} ({q1:.4f} to {q3:.4f})')
assert rnd(iq[('ada_noisy', 69)][0], 3) == 0.146 and rnd(iq[('ada_noisy', 1000)][0], 3) == 0.199
assert [rnd(v, 3) for v in iq[('ada_noisy', 69)]] == [0.146, 0.123, 0.173]
assert [rnd(v, 3) for v in iq[('ada_noisy', 1000)]] == [0.199, 0.179, 0.22]
assert [rnd(v, 3) for v in iq[('ada_clean', 1000)]] == [0.054, 0.049, 0.061]
print('Review pass checks passed.')


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Dec 2026): page numbers and the family of tests')
from scipy.stats import binomtest, ttest_rel  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.linear_model import LinearRegression, LogisticRegression  # noqa: E402
from sklearn.model_selection import cross_val_predict  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402


def mcnemar_exact(a_right, b_right):
    """Exact two-sided McNemar test on paired right/wrong outcomes: (a only, b only, p)."""
    a_only = int((a_right & ~b_right).sum())
    b_only = int((~a_right & b_right).sum())
    p = binomtest(a_only, a_only + b_only, 0.5).pvalue if a_only + b_only else 1.0
    return a_only, b_only, float(p)


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (len(ps) - i) * ps[j]))
        adj[j] = run
    return adj


# -- Section 1: AdaBoost by hand
R1, R2, R3 = rounds
assert [R1['t'], R2['t'], R3['t']] == [8.5, 3.5, 5.5] and [R1['s'], R2['s'], R3['s']] == [1, 1, -1]
assert [rnd(R['err'], 4) for R in rounds] == [0.2, 0.1875, 0.1923]
assert [rnd(R['beta'], 4) for R in rounds] == [0.6931, 0.7332, 0.7175]
assert [rnd(R['Z'], 4) for R in rounds] == [0.8, 0.7806, 0.7882]
assert [rnd(v, 4) for v in R1['wn']] == [0.0625] * 3 + [0.25] * 2 + [0.0625] * 5
assert [rnd(v, 4) for v in R2['wn']] == [0.0385] * 3 + [0.1538] * 2 + [0.1667] * 3 + [0.0385] * 2
assert rnd(R2['F'][5], 4) == -0.04 and rnd(R1['beta'] - R2['beta'], 4) == -0.04
assert [R['train_err'] for R in rounds] == [0.2, 0.3, 0.0]
assert [rnd(R3['F'][i], 4) for i in (0, 3, 5, 8)] == [0.7088, -0.7576, 0.6775, -0.7088]
assert rnd(R3['prodZ'], 4) == 0.4922 and abs(R3['prodZ'] - R3['exp_loss']) < 1e-12
assert rnd(sum(R['beta'] for R in rounds), 4) == 2.1439
assert rnd(log[4][3], 4) == 0.3040 and rnd(math.log(10) / 0.18, 1) == 12.8
print('  section 1 numbers asserted')

# -- Section 2: the diagonal
stump_err, bag_err = 1 - one.score(Xte, yte), 1 - bagst.score(Xte, yte)
assert rnd(stump_err, 4) == 0.2585 and rnd(bag_err, 4) == 0.2467 and rnd(1 - one.score(Xtr, ytr), 3) == 0.215
tab = {1: (0.215, 0.8216, 0.2585), 5: (0.145, 0.4455, 0.1512), 10: (0.05, 0.3376, 0.0729),
       20: (0.02, 0.2226, 0.0449), 50: (0.005, 0.1141, 0.0345), 100: (0.0, 0.0598, 0.0301),
       200: (0.0, 0.0280, 0.0390), 400: (0.0, 0.0086, 0.0416)}
for m_, (a_, b_, c_) in tab.items():
    assert rnd(hist['train_err'][m_ - 1], 3) == a_ and rnd(hist['exp_loss'][m_ - 1], 4) == b_
    assert rnd(test_err[m_ - 1], 4) == c_
assert np.allclose(hist['exp_loss'], hist['bound'], rtol=1e-9, atol=1e-12)
assert all(te_ <= el_ + 1e-12 for te_, el_ in zip(hist['train_err'], hist['exp_loss']))
assert first0 == 53 and last_nz == 80 and rnd(min(test_err), 4) == 0.029 and int(np.argmin(test_err)) + 1 == 95
n_min95 = sum(abs(v - min(test_err)) < 1e-12 for v in test_err)
print(f'  rounds tied at the minimum test error: {n_min95}: '
      f'{[i + 1 for i, v in enumerate(test_err) if abs(v - min(test_err)) < 1e-12]}')
assert agree == 1.0
nc, nn = np.array(noise['ada_clean']), np.array(noise['ada_noisy'])
print(f'  ties at the median-curve minima: clean {[i + 1 for i, v in enumerate(nc) if abs(v - nc.min()) < 1e-12]}, '
      f'noisy {[i + 1 for i, v in enumerate(nn) if abs(v - nn.min()) < 1e-12]}')
assert rnd(nc[49], 4) == 0.0532 and rnd(nc[999], 4) == 0.0536 and rnd(nc.min(), 4) == 0.051
assert int(np.argmin(nc)) + 1 == 64 and int(np.argmin(nn)) + 1 == 69
assert rnd(nn.min(), 3) == 0.146 and rnd(nn[999], 3) == 0.199
print('  section 2 numbers asserted')

# -- Section 3: eight patients
G1, G2, G3 = gb_rounds
assert rnd(y8.mean(), 2) == 125.75 and rnd(((y8 - y8.mean()) ** 2).sum(), 2) == 14885.5
assert [rnd(v, 2) for v in G1['r']] == [25.25, -50.75, 15.25, 80.25, 9.25, -28.75, 12.25, -62.75]
assert G1['j'] == 1 and rnd(G1['t'], 4) == 4.2695 and G1['left'] == [2, 6, 7, 8]
assert rnd(G1['gl'], 4) == -32.5 and rnd(G1['gr'], 4) == 32.5 and rnd(G1['rss'], 2) == 8548.0
r1_, L1_ = np.array(G1['r']), np.isin(np.arange(1, 9), G1['left'])
rss_nu1 = ((r1_[L1_] - r1_[L1_].mean()) ** 2).sum() + ((r1_[~L1_] - r1_[~L1_].mean()) ** 2).sum()
assert rnd(rss_nu1, 2) == 6435.5
assert [rnd(v, 2) for v in G2['r']] == [9.0, -34.5, -1.0, 64.0, -7.0, -12.5, 28.5, -46.5]
assert G2['j'] == 1 and rnd(G2['t'], 5) == 4.87505 and rnd(G2['gr'], 4) == 64.0 and rnd(G2['gl'], 4) == -9.1429
assert rnd(G2['rss'], 2) == 5037.14
assert [rnd(v, 2) for v in G3['r']] == [13.57, -29.93, 3.57, 32.0, -2.43, -7.93, 33.07, -41.93]
assert G3['j'] == 1 and rnd(G3['t'], 4) == 4.7663 and rnd(G3['gr'], 4) == 22.7857 and rnd(G3['gl'], 4) == -7.5952
assert [rnd(G3['F'][i], 2) for i in (0, 3, 2, 1)] == [148.82, 185.39, 133.63, 101.13] and rnd(G3['rss'], 2) == 3998.77
assert rnd(float(np.mean([14.5, 4.5, 69.5])), 1) == 29.5 and list(np.round(res_abs, 1)) == [14.5, -61.5, 4.5, 69.5, -1.5, -39.5, 1.5, -73.5]
print('  section 3 numbers asserted')

# -- Section 4: Friedman's problem
lrtab = {1.0: (8, 6.334, 6.125, 5.584, 6.527, 7.314, 1000), 0.5: (38, 3.550, 3.516, 3.358, 3.730, 3.619, 1000),
         0.1: (349, 2.524, 2.522, 2.462, 2.615, 2.559, 2000), 0.05: (919, 2.526, 2.520, 2.448, 2.576, 2.532, 3000),
         0.01: (3467, 2.522, 2.518, 2.424, 2.584, 2.527, 5000)}
for nu_, (bm, bv, md, q1, q3, last, nt) in lrtab.items():
    C = np.array(lr_curves[nu_])
    be = C.min(1)
    assert lr_out[str(nu_)]['best_M'] == bm and rnd(lr_out[str(nu_)]['best'], 3) == bv and C.shape == (30, nt)
    assert [rnd(np.median(be), 3), rnd(np.percentile(be, 25), 3), rnd(np.percentile(be, 75), 3)] == [md, q1, q3]
    assert rnd(lr_out[str(nu_)]['last'], 3) == last
assert rnd(np.median(rf_mse), 3) == 4.473 and rnd(np.median(tree_mse), 3) == 10.442
assert [rnd(np.percentile(rf_mse, 25), 3), rnd(np.percentile(rf_mse, 75), 3)] == [4.327, 4.603]
print(f'  ratios of trees at the median-curve minimum: 0.05/0.1 {919 / 349:.2f}, 0.01/0.1 {3467 / 349:.2f}')
print('  section 4 numbers asserted')

# -- Section 5: real data
dtab = {1: [0.396, 0.439, 0.448, 0.449, 0.443, 0.432, 0.449, 246], 2: [0.447, 0.458, 0.447, 0.428, 0.397, 0.344, 0.459, 106],
        3: [0.447, 0.442, 0.409, 0.390, 0.354, 0.314, 0.450, 70]}
for d_, row in dtab.items():
    cu = np.array(staged[d_])
    assert [rnd(cu[m_ - 1], 3) for m_ in Ms] == row[:6] and rnd(cu.max(), 3) == row[6] and int(np.argmax(cu)) + 1 == row[7]
assert [rnd(gbreal[f'diabetes_d{d_}'], 3) for d_ in (1, 2, 3)] == [0.424, 0.42, 0.414]
assert [rnd(gbreal[k], 3) for k in ('bc_ada100', 'bc_ada500', 'bc_gb')] == [0.975, 0.977, 0.96]
print('  section 5 numbers asserted')

# -- The family of tests (declared Dec 2026, after the numbers above were known): every comparison the page ranks.
#   T1  diagonal, 10,000 test points: 400 bagged stumps v one stump (exact McNemar; unit: test point; one training set)
#   T2  diagonal: AdaBoost with 400 stumps v 400 bagged stumps (as T1)
#   T3  diagonal, 20 training sets with 20% of labels flipped: AdaBoost test error at 1,000 rounds v at 69 rounds
#       (paired t; unit: training set; 69 is the minimum of the median curve, chosen after seeing it)
#   T4  Friedman, 30 training sets: boosting, rate 0.1, at its last (2,000th) tree v the random forest (paired t; unit:
#       training set)
#   T5  Friedman: boosting, rate 1, at each run's own best number of trees v the random forest (paired t)
#   T6  Friedman: rate 0.1 at 2,000 trees v rate 0.01 at 5,000 trees (paired t)
#   T7  diabetes, the same 10 folds: boosted stumps with early stopping v least squares (paired t on per-patient squared
#       errors; unit: patient; patients in one fold share a fitted model)
#   T8  breast cancer, the stratified 10 folds: AdaBoost with 500 stumps v the random forest (exact McNemar; unit: tumor)
#   T9  breast cancer: AdaBoost with 500 stumps v logistic regression (exact McNemar; unit: tumor)
# Holm's correction over the nine.
fam, info = {}, {}
p_st = np.sign(one.predict(Xte)) == yte
p_bg = bagst.predict(Xte) == yte
p_ad = np.sign(hist['test_F'][-1]) == yte
for key, a_r, b_r in (('T1', p_bg, p_st), ('T2', p_ad, p_bg)):
    a_, b_, p_ = mcnemar_exact(a_r, b_r)
    fam[key], info[key] = p_, (a_, b_)
    print(f'  {key}: first right only {a_}, second right only {b_}; exact McNemar p {p_:.4g}')
A_ = np.array(curves['ada_noisy'])
d3 = A_[:, 999] - A_[:, 68]
t3 = ttest_rel(A_[:, 999], A_[:, 68])
fam['T3'], info['T3'] = float(t3.pvalue), (float(d3.mean()), int((d3 > 0).sum()))
print(f'  T3: mean rise {d3.mean():.4f} (sd {d3.std(ddof=1):.4f}); higher at 1,000 in {int((d3 > 0).sum())} of 20 sets; '
      f'paired t {t3.statistic:.3f}, p {t3.pvalue:.4g}')
rfm = np.array(rf_mse)
last01 = np.array(lr_curves[0.1])[:, -1]
best1 = np.array(lr_curves[1.0]).min(1)
last001 = np.array(lr_curves[0.01])[:, -1]
for key, a_v, b_v in (('T4', last01, rfm), ('T5', best1, rfm), ('T6', last01, last001)):
    d_ = a_v - b_v
    t_ = ttest_rel(a_v, b_v)
    fam[key], info[key] = float(t_.pvalue), (float(d_.mean()), int((d_ < 0).sum()), float(d_.min()), float(d_.max()))
    print(f'  {key}: mean difference {d_.mean():.4f} (sd {d_.std(ddof=1):.4f}, range {d_.min():.3f} to {d_.max():.3f}); '
          f'first lower in {int((d_ < 0).sum())} of 30; paired t {t_.statistic:.3f}, p {t_.pvalue:.4g}')
gb1 = GradientBoostingRegressor(n_estimators=2000, learning_rate=0.05, max_depth=1, n_iter_no_change=20,
                                validation_fraction=0.2, random_state=0)
pr_gb = cross_val_predict(gb1, Xd, yd, cv=kf)
pr_lr = cross_val_predict(LinearRegression(), Xd, yd, cv=kf)
cv_lr = cross_val_score(LinearRegression(), Xd, yd, cv=kf, scoring='r2').mean()
print(f'  diabetes, least squares 10-fold CV R^2 {cv_lr:.3f}')
assert rnd(float(cv_lr), 3) == 0.484
se_gb, se_lr = (yd - pr_gb) ** 2, (yd - pr_lr) ** 2
d7 = se_gb - se_lr
t7 = ttest_rel(se_gb, se_lr)
fam['T7'], info['T7'] = float(t7.pvalue), (float(d7.mean()), int((d7 < 0).sum()))
print(f'  T7: pooled MSE boosted stumps {se_gb.mean():.1f}, least squares {se_lr.mean():.1f}; mean difference {d7.mean():.1f} '
      f'(sd {d7.std(ddof=1):.1f}); boosting lower for {int((d7 < 0).sum())} of 442; paired t {t7.statistic:.3f}, p {t7.pvalue:.4g}')
right = {'ada': cross_val_predict(AdaBoostClassifier(DecisionTreeClassifier(max_depth=1), n_estimators=500,
                                                     random_state=0), Xb, yb, cv=skf) == yb,
         'rf': cross_val_predict(RandomForestClassifier(500, max_features='sqrt', random_state=0, n_jobs=-1),
                                 Xb, yb, cv=skf) == yb,
         'lr': cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)), Xb, yb, cv=skf) == yb}
for k_ in right:
    print(f'  breast cancer, {k_}: right on {int(right[k_].sum())} of {len(yb)}')
for key, other in (('T8', 'rf'), ('T9', 'lr')):
    a_, b_, p_ = mcnemar_exact(right['ada'], right[other])
    fam[key], info[key] = p_, (a_, b_)
    print(f'  {key}: AdaBoost right only {a_}, {other} right only {b_}; exact McNemar p {p_:.4g}')
assert len(fam) == 9
adj = holm(np.array(list(fam.values())))
for (key, p_), a_ in zip(fam.items(), adj):
    print(f'  {key}: p {p_:.4g}, Holm-adjusted {a_:.4g}')

# -- Asserts on the family's results and the remaining page numbers (Dec 2026, after the first run of the block above)
assert info['T1'] == (144, 26) and info['T2'] == (2243, 192)
assert info['T3'][1] == 17 and rnd(info['T3'][0], 4) == 0.047
assert info['T4'][1] == 30 and rnd(info['T4'][0], 3) == -1.893
assert info['T5'][1] == 0 and rnd(info['T5'][0], 3) == 1.665
assert info['T6'][1] == 8 and rnd(info['T6'][0], 3) == 0.047
assert info['T7'][1] == 198 and rnd(se_gb.mean(), 1) == 3350.8 and rnd(se_lr.mean(), 1) == 2987.3
assert info['T8'] == (15, 6) and info['T9'] == (8, 8)
assert [int(right[k_].sum()) for k_ in ('ada', 'rf', 'lr')] == [556, 547, 556]
adj_ = dict(zip(fam, adj))
assert all(adj_[k_] < 0.001 for k_ in ('T1', 'T2', 'T3', 'T4', 'T5'))
assert rnd(adj_['T6'], 3) == 0.002 and rnd(adj_['T7'], 3) == 0.003 and rnd(adj_['T8'], 2) == 0.16 and adj_['T9'] == 1.0
# the diagonal: the single stump's split, the bagged stumps' roots, differences, the minimum's rounds
assert one.tree_.feature[0] == 1 and rnd(one.tree_.threshold[0], 3) == 0.587
assert int(round(stump_err * 10000)) == 2585 and int(round(bag_err * 10000)) == 2467
assert int(round(test_err[-1] * 10000)) == 416
feat_ = np.array([e.tree_.feature[0] for e in bagst.estimators_])
thr_ = np.array([e.tree_.threshold[0] for e in bagst.estimators_])
print(f'  bagged stumps: {int((feat_ == 1).sum())} split on x2 (median threshold {np.median(thr_[feat_ == 1]):.3f}), '
      f'{int((feat_ == 0).sum())} on x1')
assert int((feat_ == 1).sum()) == 356 and int((feat_ == 0).sum()) == 44 and rnd(np.median(thr_[feat_ == 1]), 3) == 0.563
assert rnd(stump_err - bag_err, 4) == 0.0118 and rnd(stump_err - test_err[-1], 4) == 0.2169
assert [i + 1 for i, v in enumerate(test_err) if abs(v - min(test_err)) < 1e-12] == [95, 97]
rise_, fall_ = test_err[-1] - min(test_err), test_err[0] - test_err[49]
assert rnd(rise_, 4) == 0.0126 and rnd(fall_, 4) == 0.224 and fall_ / rise_ > 17
assert hist['train_err'][52] == 0 and sum(v > 0 for v in hist['train_err'][52:]) == 8
# the label-noise medians and quartiles (median, lower, upper quartile) as counts of the 10,000 test points
# times 4: quartiles of 20 counts fall on quarters and halves, so the page gives the halves to five places
assert [round(v * 40000) for v in iq[('ada_clean', 1000)]] == [2144, 1963, 2422]  # 536, 490.75, 605.5
assert [round(v * 40000) for v in iq[('ada_noisy', 69)]] == [5840, 4931, 6929]    # 1460, 1232.75, 1732.25
assert [round(v * 40000) for v in iq[('ada_noisy', 1000)]] == [7962, 7164, 8782]  # 1990.5, 1791, 2195.5
# Friedman's problem: tree ratios and the rate of 0.01 at its last tree against the minimum
assert rnd(919 / 349, 1) == 2.6 and rnd(3467 / 349, 1) == 9.9
print(f"  rate 0.01: last tree minus median-curve minimum {lr_out['0.01']['last'] - lr_out['0.01']['best']:.4f}")
assert lr_out['0.01']['last'] - lr_out['0.01']['best'] < 0.01
# In Python block: one training set of 500 from Friedman's problem (seed 11), early stopping
rng_ = np.random.default_rng(11)
Xp = rng_.random((500, 10))
yp = (10 * np.sin(np.pi * Xp[:, 0] * Xp[:, 1]) + 20 * (Xp[:, 2] - 0.5) ** 2 + 10 * Xp[:, 3] + 5 * Xp[:, 4]
      + rng_.normal(0, 1, 500))
gbp = GradientBoostingRegressor(n_estimators=3000, learning_rate=0.05, max_depth=3, n_iter_no_change=20,
                                validation_fraction=0.2, random_state=0).fit(Xp, yp)
print(f'  In Python block: trees kept by early stopping {gbp.n_estimators_}')
assert gbp.n_estimators_ == 244
# Fix round (Dec 2026): the overrun of each rate's last tree past its median curve's minimum, and the rise as a
# share of the fall on the diagonal data
assert rnd(2000 / lr_out['0.1']['best_M'], 1) == 5.7 and rnd(5000 / lr_out['0.01']['best_M'], 1) == 1.4
assert lr_out['0.1']['best_M'] == 349 and lr_out['0.01']['best_M'] == 3467
assert rnd(100 * rise_ / fall_, 1) == 5.6
print('Review pass (Dec 2026) checks passed.')
