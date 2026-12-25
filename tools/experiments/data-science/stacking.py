"""Numbers for the Library article stacking.

1. Regression, diabetes study (Efron et al., 2004; original units). Four base models: least squares
   on all ten inputs, 20-nearest-neighbor regression on standardized inputs, a random forest (500
   trees, m = 3) and gradient boosting with stumps (depth-1 trees, learning rate 0.05, 200 trees). Outer 10-fold
   CV (KFold shuffled, random_state=0, the folds of multiple-linear-regression.py); R squared is the
   mean over folds. Within each training fold:
   - each base model alone, and the plain average of the four;
   - stacking on in-sample predictions: the meta model is fitted to the base models' predictions for
     the same cases they were trained on;
   - stacking on out-of-fold predictions: 5-fold CV inside the training fold (KFold shuffled,
     random_state=1) produces each case's prediction from models that did not see it; the meta model
     is fitted to these, and the base models are then refitted on the whole training fold.
   Meta models: least squares with an intercept, least squares with non-negative weights (and an
   unconstrained intercept), and RidgeCV (scikit-learn's default for StackingRegressor).
   Also the meta-model weights when the whole procedure is applied to all 442 patients, and a check
   that scikit-learn's StackingRegressor reproduces the out-of-fold stack.
2. Classification, breast cancer (load_breast_cancer). Base models: logistic regression
   (standardized), Gaussian naive Bayes, 5-nearest neighbors (standardized) and a random forest (500
   trees). 10-fold stratified CV (shuffled, random_state=0): accuracy and log loss of each model, of
   the average of their predicted probabilities, and of a logistic-regression meta model fitted to
   in-sample and to out-of-fold probabilities (inner 5-fold StratifiedKFold, random_state=1).
3. A case where the models complement each other: Friedman's (1991) first problem, 30 training sets
   of n = 300 (seed 5) and 2,000 test points. Base models: least squares, 10-nearest neighbors, a
   random forest (300 trees, m = 7) and gradient boosting with stumps (300 trees, learning rate 0.1),
   the last fitting an additive model with no interactions. Expected test MSE (noise variance 1
   included) for each, their average, and stacks with a non-negative least-squares meta model on
   in-sample and on out-of-fold (5-fold) predictions; medians and interquartile ranges over the 30
   training sets, and the median weights. For reference, gradient boosting with depth-3 trees (300
   trees, learning rate 0.1), which can model the interaction itself.
Writes data/stacking.json for tools/figures/stacking.py.

Run: python tools/experiments/data-science/stacking.py   (takes a few minutes)
"""
import os
import sys

import numpy as np
from sklearn.base import clone
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import (GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor,
                              StackingRegressor)
from sklearn.linear_model import LinearRegression, LogisticRegression, RidgeCV
from sklearn.metrics import log_loss, r2_score
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

out = {}

print('=== 1. Regression: diabetes ===')
X, y, names = diabetes()
base = {
    'least squares': LinearRegression(),
    '20-nearest neighbors': make_pipeline(StandardScaler(), KNeighborsRegressor(20)),
    'random forest': RandomForestRegressor(500, max_features=3, random_state=0, n_jobs=-1),
    'boosted stumps': GradientBoostingRegressor(n_estimators=200, learning_rate=0.05, max_depth=1, random_state=0),
}
metas = {
    'least squares': LinearRegression(),
    'non-negative': LinearRegression(positive=True),
    'ridge': RidgeCV(),
}
K = list(base)


def base_preds(Xtr, ytr, Xte):
    """Fit each base model on (Xtr, ytr); return in-sample and test predictions (columns = models)."""
    ins, te = [], []
    for k in K:
        m = clone(base[k]).fit(Xtr, ytr)
        ins.append(m.predict(Xtr))
        te.append(m.predict(Xte))
    return np.column_stack(ins), np.column_stack(te)


def oof_preds(Xtr, ytr, seed=1):
    inner = KFold(5, shuffle=True, random_state=seed)
    return np.column_stack([cross_val_predict(clone(base[k]), Xtr, ytr, cv=inner) for k in K])


kf = KFold(10, shuffle=True, random_state=0)
scores = {f'base: {k}': [] for k in K}
scores['average'] = []
for mk in metas:
    scores[f'in-sample: {mk}'] = []
    scores[f'out-of-fold: {mk}'] = []
train_r2 = {k: [] for k in K}
fold_store = []  # (Dec 2026) kept for the per-patient tests at the end; changes no result
for tr, te in kf.split(X):
    Ptr_in, Pte = base_preds(X[tr], y[tr], X[te])
    Ptr_oof = oof_preds(X[tr], y[tr])
    fold_store.append((tr, te, Ptr_in, Ptr_oof, Pte))
    for i, k in enumerate(K):
        scores[f'base: {k}'].append(r2_score(y[te], Pte[:, i]))
        train_r2[k].append(r2_score(y[tr], Ptr_in[:, i]))
    scores['average'].append(r2_score(y[te], Pte.mean(1)))
    for mk, meta in metas.items():
        scores[f'in-sample: {mk}'].append(r2_score(y[te], clone(meta).fit(Ptr_in, y[tr]).predict(Pte)))
        scores[f'out-of-fold: {mk}'].append(r2_score(y[te], clone(meta).fit(Ptr_oof, y[tr]).predict(Pte)))
reg = {}
for k, v in scores.items():
    reg[k] = float(np.mean(v))
    print(f'  {k:32s} 10-fold CV R^2 {np.mean(v):.3f}')
for k in K:
    print(f'  training R^2 of {k}: {np.mean(train_r2[k]):.3f}')

print('  meta-model weights fitted on all 442 patients:')
P_in, _ = base_preds(X, y, X[:1])
P_oof = oof_preds(X, y)
for k in K:
    i = K.index(k)
    print(f'    {k}: in-sample R^2 {r2_score(y, P_in[:, i]):.3f}, out-of-fold R^2 {r2_score(y, P_oof[:, i]):.3f}')
C = np.corrcoef(P_oof.T)
print(f'    correlation of out-of-fold predictions: ' + '; '.join(
    f'{K[a]} / {K[b]} {C[a, b]:.3f}' for a in range(4) for b in range(a + 1, 4)))
weights = {}
for src, P in (('in-sample', P_in), ('out-of-fold', P_oof)):
    for mk, meta in metas.items():
        m = clone(meta).fit(P, y)
        weights[f'{src}: {mk}'] = {'coef': m.coef_.tolist(), 'intercept': float(m.intercept_)}
        print(f'    {src:11s} {mk:14s} weights ' + ', '.join(f'{c:.3f}' for c in m.coef_)
              + f'; sum {m.coef_.sum():.3f}; intercept {m.intercept_:.2f}'
              + (f'; alpha {m.alpha_}' if mk == 'ridge' else ''))
sk = StackingRegressor([(k, clone(base[k])) for k in K], final_estimator=LinearRegression(positive=True),
                       cv=KFold(5, shuffle=True, random_state=1)).fit(X, y)
print(f'    check: StackingRegressor non-negative weights {np.round(sk.final_estimator_.coef_, 3)}')
out['reg'] = {'scores': reg, 'weights': weights, 'models': K,
              'train_r2': {k: float(np.mean(v)) for k, v in train_r2.items()}}

print('\n=== 2. Classification: breast cancer ===')
bc = load_breast_cancer()
Xb, yb = bc.data, bc.target
cbase = {
    'logistic regression': make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
    'naive Bayes': GaussianNB(),
    '5-nearest neighbors': make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    'random forest': RandomForestClassifier(500, random_state=0, n_jobs=-1),
}
CK = list(cbase)
skf = StratifiedKFold(10, shuffle=True, random_state=0)
eps = 1e-15
res = {k: {'acc': [], 'll': []} for k in CK + ['average', 'stack in-sample', 'stack out-of-fold']}
coefs_in, coefs_oof = [], []
cfold_store = []  # (Dec 2026) kept for the per-tumor tests at the end; changes no result
for tr, te in skf.split(Xb, yb):
    Pin, Pte, Poof = [], [], []
    inner = StratifiedKFold(5, shuffle=True, random_state=1)
    for k in CK:
        m = clone(cbase[k]).fit(Xb[tr], yb[tr])
        Pin.append(m.predict_proba(Xb[tr])[:, 1])
        Pte.append(m.predict_proba(Xb[te])[:, 1])
        Poof.append(cross_val_predict(clone(cbase[k]), Xb[tr], yb[tr], cv=inner, method='predict_proba')[:, 1])
    Pin, Pte, Poof = (np.column_stack(a) for a in (Pin, Pte, Poof))
    cfold_store.append((tr, te, Pin, Poof, Pte))
    for i, k in enumerate(CK):
        res[k]['acc'].append(np.mean((Pte[:, i] > 0.5) == yb[te]))
        res[k]['ll'].append(log_loss(yb[te], np.clip(Pte[:, i], eps, 1 - eps), labels=[0, 1]))
    pa = Pte.mean(1)
    res['average']['acc'].append(np.mean((pa > 0.5) == yb[te]))
    res['average']['ll'].append(log_loss(yb[te], pa, labels=[0, 1]))
    for lab, P in (('stack in-sample', Pin), ('stack out-of-fold', Poof)):
        meta = LogisticRegression(max_iter=5000).fit(P, yb[tr])
        (coefs_in if lab.endswith('in-sample') else coefs_oof).append(meta.coef_[0])
        ps = meta.predict_proba(Pte)[:, 1]
        res[lab]['acc'].append(np.mean((ps > 0.5) == yb[te]))
        res[lab]['ll'].append(log_loss(yb[te], ps, labels=[0, 1]))
cls = {}
for k, v in res.items():
    cls[k] = {'acc': float(np.mean(v['acc'])), 'll': float(np.mean(v['ll']))}
    print(f'  {k:22s} 10-fold CV accuracy {np.mean(v["acc"]):.3f}, log loss {np.mean(v["ll"]):.3f}')
print('  mean meta-model coefficients (in-sample): ' + ', '.join(f'{k} {c:.2f}' for k, c in zip(CK, np.mean(coefs_in, 0))))
print('  mean meta-model coefficients (out-of-fold): ' + ', '.join(f'{k} {c:.2f}' for k, c in zip(CK, np.mean(coefs_oof, 0))))
out['cls'] = {'res': cls, 'models': CK, 'coef_in': np.mean(coefs_in, 0).tolist(),
              'coef_oof': np.mean(coefs_oof, 0).tolist()}

print('\n=== 3. Friedman #1: complementary models ===')


def friedman1(rng, m):
    Xf = rng.random((m, 10))
    f = 10 * np.sin(np.pi * Xf[:, 0] * Xf[:, 1]) + 20 * (Xf[:, 2] - 0.5) ** 2 + 10 * Xf[:, 3] + 5 * Xf[:, 4]
    return Xf, f


rng = np.random.default_rng(5)
Xt, ft = friedman1(rng, 2000)
fbase = {
    'least squares': LinearRegression(),
    '10-nearest neighbors': KNeighborsRegressor(10),
    'random forest': RandomForestRegressor(300, max_features=7, random_state=0, n_jobs=-1),
    'boosted stumps': GradientBoostingRegressor(n_estimators=300, learning_rate=0.1, max_depth=1, random_state=0),
}
FK = list(fbase)
fr = {k: [] for k in FK + ['average', 'stack in-sample', 'stack out-of-fold', 'boosted depth-3 trees']}
fw_in, fw_oof = [], []
for r in range(30):
    Xf, f = friedman1(rng, 300)
    yf = f + rng.normal(0, 1, 300)
    Pin, Pt = [], []
    for k in FK:
        m = clone(fbase[k]).fit(Xf, yf)
        Pin.append(m.predict(Xf))
        Pt.append(m.predict(Xt))
    Pin, Pt = np.column_stack(Pin), np.column_stack(Pt)
    Poof = np.column_stack([cross_val_predict(clone(fbase[k]), Xf, yf, cv=KFold(5, shuffle=True, random_state=1))
                            for k in FK])
    for i, k in enumerate(FK):
        fr[k].append(np.mean((Pt[:, i] - ft) ** 2) + 1)
    fr['average'].append(np.mean((Pt.mean(1) - ft) ** 2) + 1)
    for lab, P, store in (('stack in-sample', Pin, fw_in), ('stack out-of-fold', Poof, fw_oof)):
        meta = LinearRegression(positive=True).fit(P, yf)
        store.append(meta.coef_)
        fr[lab].append(np.mean((meta.predict(Pt) - ft) ** 2) + 1)
    g3 = GradientBoostingRegressor(n_estimators=300, learning_rate=0.1, max_depth=3, random_state=0).fit(Xf, yf)
    fr['boosted depth-3 trees'].append(np.mean((g3.predict(Xt) - ft) ** 2) + 1)
fres = {}
for k, v in fr.items():
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    fres[k] = {'median': med, 'q1': q1, 'q3': q3}
    print(f'  {k:22s} test MSE median {med:.3f} (IQR {q1:.3f} to {q3:.3f})')
wins = np.mean(np.array(fr['stack out-of-fold']) < np.array(fr['boosted stumps']))
print(f'  out-of-fold stack better than boosted stumps in {wins * 30:.0f} of 30 training sets')
print('  median weights, in-sample: ' + ', '.join(f'{k} {c:.2f}' for k, c in zip(FK, np.median(fw_in, 0))))
print('  median weights, out-of-fold: ' + ', '.join(f'{k} {c:.2f}' for k, c in zip(FK, np.median(fw_oof, 0))))
out['friedman'] = {'res': fres, 'models': FK, 'w_in': np.median(fw_in, 0).tolist(),
                   'w_oof': np.median(fw_oof, 0).tolist()}

save('stacking', out)


print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from itertools import combinations  # noqa: E402
import math  # noqa: E402

from scipy.optimize import nnls  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def simplex_qp(R):
    """Minimize a^T R a over a >= 0, sum a = 1 by checking every support (R positive definite, K small)."""
    Kn = R.shape[0]
    best = None
    for size in range(1, Kn + 1):
        for S in combinations(range(Kn), size):
            Rs = R[np.ix_(S, S)]
            one = np.ones(size)
            sol = np.linalg.solve(Rs, one)
            a_s = sol / sol.sum()
            if np.any(a_s < -1e-12):
                continue
            a = np.zeros(Kn)
            a[list(S)] = a_s
            val = float(a @ R @ a)
            if best is None or val < best[0] - 1e-9:
                best = (val, a)
    return best


# Worked problem 1: Breiman's Theorem 1 on the diabetes out-of-fold predictions (P_oof, all 442 patients).
print('Problem 1: when is the best single model the best stack? (weights >= 0, sum 1, no intercept)')
Eo = y[:, None] - P_oof
R = Eo.T @ Eo
kbest = int(np.argmin(np.diag(R)))
print('  residual cross-product matrix R / 442:')
for i in range(4):
    print('    ' + '  '.join(f'{R[i, j] / 442:9.1f}' for j in range(4)) + f'   {K[i]}')
cond = [bool(R[kbest, kbest] <= R[i, kbest]) for i in range(4)]
print(f'  best single model: {K[kbest]}; R_kk <= R_ik for i = {cond}')
val, a_simp = simplex_qp(R)
print(f'  best stack with weights >= 0 summing to 1: ' + ', '.join(f'{K[i]} {a_simp[i]:.3f}' for i in range(4))
      + f'; mean squared error {val / 442:.1f} against {R[kbest, kbest] / 442:.1f} for {K[kbest]} alone')
assert K[kbest] == 'least squares' and not all(cond)
assert (a_simp[kbest] < 1) == (not all(cond))
assert [rnd(R[i, i] / 442, 1) for i in range(4)] == [3011.2, 3236.7, 3295.1, 3207.1]
assert [rnd(R[0, i] / 442, 1) for i in (1, 2, 3)] == [2860.9, 2940.4, 2924.1]
assert [rnd(a, 3) for a in a_simp] == [0.666, 0.25, 0.0, 0.084] and rnd(val / 442, 1) == 2966.3
wps1 = (R / 442, cond, a_simp, val / 442)

# Worked problem 2: Breiman's bounds on the sum of non-negative weights fitted without the sum constraint.
print('Problem 2: the sum of unconstrained non-negative weights (no intercept)')
a_nn, _ = nnls(P_oof, y)
s = float(a_nn.sum())
v = P_oof @ a_nn
vstar = v / s
ny, nr, nrs = (float(np.linalg.norm(z)) for z in (y, y - v, y - vstar))
lo = (ny - nr) / (ny + nrs)
hi = (ny + nr) / (ny - nrs)
print(f'  weights ' + ', '.join(f'{c:.3f}' for c in a_nn) + f'; sum s = {s:.4f}')
print(f'  ||y|| = {ny:.1f}, ||y - v|| = {nr:.1f}, ||y - v*|| = {nrs:.1f}; bounds {lo:.4f} <= s <= {hi:.4f}')
assert lo <= s <= hi
assert [rnd(a, 3) for a in a_nn] == [0.652, 0.285, 0.0, 0.076] and rnd(s, 4) == 1.0125
assert (rnd(ny, 1), rnd(nr, 1), rnd(nrs, 1), rnd(lo, 4), rnd(hi, 4)) == (3584.8, 1144.4, 1145.1, 0.516, 1.9384)
wps2 = (a_nn, s, ny, nr, nrs, lo, hi)

# Worked problem 3: nested least-squares models stacked on in-sample predictions put all weight on the largest.
print('Problem 3: stacking nested regressions on the diabetes data')
nested = []
for mm in range(1, 11):
    nested.append(LinearRegression().fit(X[:, :mm], y).predict(X[:, :mm]))
Pn = np.column_stack(nested)
meta_in = LinearRegression(positive=True).fit(Pn, y)
print('  in-sample non-negative weights (models with the first 1, ..., 10 inputs): '
      + ', '.join(f'{c:.3f}' for c in meta_in.coef_) + f'; intercept {meta_in.intercept_:.3f}')
assert np.allclose(meta_in.coef_[:-1], 0, atol=1e-6) and abs(meta_in.coef_[-1] - 1) < 1e-6
assert abs(meta_in.intercept_) < 1e-6
# uniqueness: the intercept column and the ten fitted vectors are linearly independent
assert np.linalg.matrix_rank(np.column_stack([np.ones(len(y)), Pn])) == 11
Pn_oof = np.column_stack([cross_val_predict(LinearRegression(), X[:, :mm], y, cv=KFold(5, shuffle=True, random_state=1))
                          for mm in range(1, 11)])
meta_oof = LinearRegression(positive=True).fit(Pn_oof, y)
print('  out-of-fold non-negative weights: ' + ', '.join(f'{c:.3f}' for c in meta_oof.coef_)
      + f'; sum {meta_oof.coef_.sum():.3f}; intercept {meta_oof.intercept_:.2f}')
r2_oof_each = [r2_score(y, Pn_oof[:, i]) for i in range(10)]
print('  out-of-fold R^2 of each nested model: ' + ', '.join(f'{r:.3f}' for r in r2_oof_each))
assert [rnd(c, 3) for c in meta_oof.coef_] == [0, 0, 0, 0.068, 0, 0, 0, 0, 0.283, 0.637]
assert rnd(meta_oof.coef_.sum(), 3) == 0.989 and rnd(meta_oof.intercept_, 2) == 1.83
assert [rnd(r, 3) for r in r2_oof_each] == [0.03, 0.027, 0.34, 0.388, 0.384, 0.382, 0.467, 0.466, 0.492, 0.492]
print('Review pass checks passed.')
wps3 = (meta_in.coef_, meta_oof.coef_, meta_oof.intercept_, r2_oof_each)


print('\n== Revision checks (Dec 2026)')
# Paired tests for every comparison the page states, added after the results above had been seen.
# One family, Holm's correction within it. Units: the patient (diabetes; patients in one outer fold
# share fitted models, so they are not fully independent), the tumor (breast cancer; same caveat),
# the training set (Friedman's problem; 30 independent training sets, one shared test set).
from scipy import stats  # noqa: E402

rv_tests = []


def rv_paired(label, a, b, unit):
    """Paired t-test of a - b (a and b per unit); records the mean difference and the p-value."""
    d = np.asarray(a) - np.asarray(b)
    p = float(stats.ttest_rel(a, b).pvalue)
    rv_tests.append([label, float(d.mean()), p, unit])
    return d, p


# Level-one data: the first three patients, in-sample and out-of-fold, all 442 patients (5 folds).
print('Level-one data, patients 1 to 3 (outcome; least squares, 20-NN, forest, stumps):')
for i in range(3):
    print(f'  patient {i + 1}: y = {y[i]:.0f}; in-sample ' + ', '.join(f'{v:.1f}' for v in P_in[i])
          + '; out-of-fold ' + ', '.join(f'{v:.1f}' for v in P_oof[i]))
rv_rows = [(y[i], P_in[i].copy(), P_oof[i].copy()) for i in range(3)]

# Diabetes: held-out predictions per patient, from the outer 10-fold loop.
rv_n = len(y)
rv_hold = {k: np.empty(rv_n) for k in ('least squares', 'average', 'in-sample: least squares',
                                       'in-sample: non-negative', 'out-of-fold: non-negative')}
for tr, te, Ptr_in, Ptr_oof, Pte in fold_store:
    rv_hold['least squares'][te] = Pte[:, 0]
    rv_hold['average'][te] = Pte.mean(1)
    rv_hold['in-sample: least squares'][te] = clone(metas['least squares']).fit(Ptr_in, y[tr]).predict(Pte)
    rv_hold['in-sample: non-negative'][te] = clone(metas['non-negative']).fit(Ptr_in, y[tr]).predict(Pte)
    rv_hold['out-of-fold: non-negative'][te] = clone(metas['non-negative']).fit(Ptr_oof, y[tr]).predict(Pte)
for k, src in (('least squares', 'base: least squares'), ('average', 'average'),
               ('in-sample: least squares', 'in-sample: least squares'),
               ('in-sample: non-negative', 'in-sample: non-negative'),
               ('out-of-fold: non-negative', 'out-of-fold: non-negative')):
    assert abs(np.mean([r2_score(y[te], rv_hold[k][te]) for tr, te, *_ in fold_store]) - reg[src]) < 1e-12
rv_se = {k: (y - v) ** 2 for k, v in rv_hold.items()}
print('Diabetes, pooled held-out MSE per patient: ' + '; '.join(f'{k} {v.mean():.1f}' for k, v in rv_se.items()))
rv_paired('diabetes: out-of-fold NN stack - least squares (squared error)',
          rv_se['out-of-fold: non-negative'], rv_se['least squares'], 'patient')
rv_paired('diabetes: in-sample NN stack - out-of-fold NN stack (squared error)',
          rv_se['in-sample: non-negative'], rv_se['out-of-fold: non-negative'], 'patient')
rv_paired('diabetes: average - out-of-fold NN stack (squared error)',
          rv_se['average'], rv_se['out-of-fold: non-negative'], 'patient')
rv_paired('diabetes: in-sample NN stack - least squares (squared error)',
          rv_se['in-sample: non-negative'], rv_se['least squares'], 'patient')
rv_paired('diabetes: in-sample LS stack - least squares (squared error)',
          rv_se['in-sample: least squares'], rv_se['least squares'], 'patient')

# Breast cancer: held-out probabilities per tumor, from the outer 10-fold loop.
rv_m = len(yb)
rv_p = {k: np.empty(rv_m) for k in CK + ['average', 'stack in-sample', 'stack out-of-fold']}
for tr, te, Pin, Poof, Pte in cfold_store:
    for i, k in enumerate(CK):
        rv_p[k][te] = Pte[:, i]
    rv_p['average'][te] = Pte.mean(1)
    rv_p['stack in-sample'][te] = LogisticRegression(max_iter=5000).fit(Pin, yb[tr]).predict_proba(Pte)[:, 1]
    rv_p['stack out-of-fold'][te] = LogisticRegression(max_iter=5000).fit(Poof, yb[tr]).predict_proba(Pte)[:, 1]
rv_ptrue = {k: np.where(yb == 1, v, 1 - v) for k, v in rv_p.items()}


def rv_logloss(p, preclip):
    """Per-tumor log loss exactly as the loop above computes it: base models' probabilities are clipped
    at 1e-15 first, and sklearn's log_loss (1.6.1) forms [1 - p, p] and clips it at machine epsilon."""
    if preclip:
        p = np.clip(p, eps, 1 - eps)
    two = np.clip(np.column_stack([1 - p, p]), np.finfo(float).eps, 1 - np.finfo(float).eps)
    return -np.log(two[np.arange(len(p)), yb])


rv_ll = {k: rv_logloss(v, k in CK) for k, v in rv_p.items()}
rv_right = {k: v > 0.5 for k, v in rv_ptrue.items()}
for k in rv_p:
    assert abs(np.mean([rv_right[k][te].mean() for tr, te, *_ in cfold_store]) - cls[k]['acc']) < 1e-12
    assert abs(np.mean([rv_ll[k][te].mean() for tr, te, *_ in cfold_store]) - cls[k]['ll']) < 1e-9
print('Breast cancer, tumors misclassified (of 569): ' + '; '.join(f'{k} {int((~v).sum())}' for k, v in rv_right.items()))
rv_nb = rv_ptrue['naive Bayes']
print(f'  naive Bayes: {int((rv_nb < 0.01).sum())} tumors with probability below 0.01 on the true class, '
      f'{int((rv_nb < 1e-6).sum())} below 1e-6; their share of its total log loss '
      f'{rv_ll["naive Bayes"][rv_nb < 0.01].sum() / rv_ll["naive Bayes"].sum():.3f}')
rv_cc = []
for c in (0, 1):
    Cc = np.corrcoef(Xb[yb == c].T)
    iu = np.triu_indices(Xb.shape[1], 1)
    rv_cc.append((int((np.abs(Cc[iu]) > 0.9).sum()), len(iu[0])))
print(f'  within-class correlations above 0.9 in size: malignant {rv_cc[0][0]} of {rv_cc[0][1]} pairs, '
      f'benign {rv_cc[1][0]} of {rv_cc[1][1]}')
rv_paired('breast cancer: out-of-fold stack - logistic regression (log loss)',
          rv_ll['stack out-of-fold'], rv_ll['logistic regression'], 'tumor')
rv_paired('breast cancer: average - logistic regression (log loss)',
          rv_ll['average'], rv_ll['logistic regression'], 'tumor')
rv_paired('breast cancer: in-sample stack - out-of-fold stack (log loss)',
          rv_ll['stack in-sample'], rv_ll['stack out-of-fold'], 'tumor')
rv_b = int((rv_right['logistic regression'] & ~rv_right['stack out-of-fold']).sum())
rv_c = int((~rv_right['logistic regression'] & rv_right['stack out-of-fold']).sum())
rv_pmc = float(stats.binomtest(rv_b, rv_b + rv_c, 0.5).pvalue) if rv_b + rv_c else 1.0
rv_tests.append(['breast cancer: out-of-fold stack vs logistic regression (accuracy, exact McNemar)',
                 float(rv_c - rv_b), rv_pmc, 'tumor'])
print(f'  logistic regression alone right on {rv_b}, out-of-fold stack alone right on {rv_c}')

# Friedman's problem: per training set.
rv_f = {k: np.array(v) for k, v in fr.items()}
for a, b in (('stack out-of-fold', 'boosted stumps'), ('boosted depth-3 trees', 'stack out-of-fold'),
             ('average', 'boosted stumps'), ('stack in-sample', 'stack out-of-fold')):
    d, p = rv_paired(f'Friedman: {a} - {b} (test MSE)', rv_f[a], rv_f[b], 'training set')
    print(f'  Friedman: {a} below {b} in {int((d < 0).sum())} of 30 training sets; mean difference {d.mean():.3f}')

# Holm's correction over the whole family.
rv_order = np.argsort([t[2] for t in rv_tests])
rv_adj = np.empty(len(rv_tests))
running = 0.0
for rank, j in enumerate(rv_order):
    running = max(running, min(1.0, (len(rv_tests) - rank) * rv_tests[j][2]))
    rv_adj[j] = running
print(f'Family of {len(rv_tests)} tests, Holm-adjusted:')
for t, a in zip(rv_tests, rv_adj):
    print(f'  {t[0]}: mean difference {t[1]:.4f}; p = {t[2]:.3g}; adjusted p = {a:.3g} (unit: {t[3]})')

# Asserts for the values the page prints (rounded half up from the unrounded values).
assert [rnd(v, 0) for v, _, _ in rv_rows] == [151, 75, 141]
assert [[rnd(v, 1) for v in r[1]] for r in rv_rows] == [[206.1, 194.2, 172.2, 184.3], [68.1, 96.8, 79.1, 82.9],
                                                       [176.9, 158.8, 150.8, 181.6]]
assert [[rnd(v, 1) for v in r[2]] for r in rv_rows] == [[197.4, 181.4, 195.5, 192.7], [67.1, 93.7, 87.1, 81.1],
                                                       [180.8, 157.9, 171.1, 182.4]]
# in every one of the three rows the forest's in-sample prediction is closer to the outcome than its out-of-fold one
assert all(abs(r[1][2] - r[0]) < abs(r[2][2] - r[0]) for r in rv_rows)
assert [rnd(rv_se[k].mean(), 1) for k in ('least squares', 'average', 'in-sample: least squares',
                                           'in-sample: non-negative', 'out-of-fold: non-negative')] == \
    [2987.3, 3020.4, 3457.3, 3291.9, 3028.0]
assert [int((~rv_right[k]).sum()) for k in rv_right] == [13, 35, 20, 22, 20, 15, 14]
assert int((rv_nb < 0.01).sum()) == 22 and int((rv_nb < 1e-6).sum()) == 9
assert rnd(rv_ll['naive Bayes'][rv_nb < 0.01].sum() / rv_ll['naive Bayes'].sum(), 3) == 0.892
assert rv_cc == [(17, 435), (19, 435)] and (rv_b, rv_c) == (5, 4)
rv_wins = [int(((rv_f[a] - rv_f[b]) < 0).sum()) for a, b in (
    ('stack out-of-fold', 'boosted stumps'), ('boosted depth-3 trees', 'stack out-of-fold'),
    ('average', 'boosted stumps'), ('stack in-sample', 'stack out-of-fold'))]
assert rv_wins == [30, 25, 0, 0]
rv_pp = {t[0].split(' (')[0]: (t[1], t[2], a) for t, a in zip(rv_tests, rv_adj)}
assert len(rv_tests) == 13
assert rnd(rv_pp['diabetes: out-of-fold NN stack - least squares'][1], 2) == 0.39
assert rnd(rv_pp['diabetes: out-of-fold NN stack - least squares'][2], 2) == 1.0
assert (rnd(rv_pp['diabetes: in-sample NN stack - out-of-fold NN stack'][1], 3),
        rnd(rv_pp['diabetes: in-sample NN stack - out-of-fold NN stack'][2], 3)) == (0.011, 0.083)
assert rnd(rv_pp['diabetes: average - out-of-fold NN stack'][1], 2) == 0.85
assert (rnd(rv_pp['diabetes: in-sample NN stack - least squares'][1], 3),
        rnd(rv_pp['diabetes: in-sample NN stack - least squares'][2], 2)) == (0.025, 0.15)
assert (rnd(rv_pp['diabetes: in-sample LS stack - least squares'][1], 4),
        rnd(rv_pp['diabetes: in-sample LS stack - least squares'][2], 3)) == (0.0038, 0.034)
assert rnd(rv_pp['breast cancer: out-of-fold stack - logistic regression'][1], 2) == 0.79
assert (rnd(rv_pp['breast cancer: average - logistic regression'][1], 3),
        rnd(rv_pp['breast cancer: average - logistic regression'][2], 3)) == (0.01, 0.083)
assert rnd(rv_pp['breast cancer: in-sample stack - out-of-fold stack'][1], 2) == 0.83
assert rv_pp['breast cancer: out-of-fold stack vs logistic regression'][1] == 1.0
assert rv_pp['Friedman: stack out-of-fold - boosted stumps'][2] < 0.001
assert rv_pp['Friedman: average - boosted stumps'][2] < 0.001
assert rv_pp['Friedman: stack in-sample - stack out-of-fold'][2] < 0.001
assert (rnd(rv_pp['Friedman: boosted depth-3 trees - stack out-of-fold'][1], 5),
        rnd(rv_pp['Friedman: boosted depth-3 trees - stack out-of-fold'][2], 4)) == (0.00021, 0.0021)
# the only diabetes and breast cancer comparison that survives Holm's correction
assert [t[0] for t, a in zip(rv_tests, rv_adj) if a < 0.05 and not t[0].startswith('Friedman')] == \
    ['diabetes: in-sample LS stack - least squares (squared error)']
print('Revision checks passed.')

# The forest's prediction changes most between the two versions in each of the three level-one rows.
assert all(int(np.argmax(np.abs(r[1] - r[2]))) == 2 for r in rv_rows)
assert rnd(rv_pp['diabetes: out-of-fold NN stack - least squares'][0], 1) == 40.8
assert rnd(rv_pp['breast cancer: out-of-fold stack - logistic regression'][0], 4) == 0.0017
assert rnd(rv_pp['breast cancer: in-sample stack - out-of-fold stack'][0], 4) == 0.0006
assert [rnd(rv_pp[k][0], 3) for k in ('Friedman: stack out-of-fold - boosted stumps',
                                      'Friedman: boosted depth-3 trees - stack out-of-fold',
                                      'Friedman: average - boosted stumps',
                                      'Friedman: stack in-sample - stack out-of-fold')] == [-0.363, -0.165, 1.122, 1.443]

# Asserts for the numbers of sections 1 to 3 that the page prints (they were printed but not asserted before).
assert [rnd(reg[k], 3) for k in ('base: least squares', 'base: 20-nearest neighbors', 'base: random forest',
                                 'base: boosted stumps', 'average')] == [0.484, 0.446, 0.443, 0.448, 0.479]
assert [rnd(reg[f'{s}: {m}'], 3) for m in ('least squares', 'non-negative', 'ridge')
        for s in ('in-sample', 'out-of-fold')] == [0.406, 0.471, 0.432, 0.478, 0.406, 0.471]
assert [rnd(np.mean(train_r2[k]), 3) for k in K] == [0.519, 0.504, 0.926, 0.579]
assert [rnd(r2_score(y, P_oof[:, i]), 3) for i in range(4)] == [0.492, 0.454, 0.444, 0.459]
rv_iu = np.triu_indices(4, 1)
assert (rnd(C[rv_iu].min(), 3), rnd(C[rv_iu].max(), 3)) == (0.915, 0.962)
rv_w = {k: (np.array(v['coef']), v['intercept']) for k, v in weights.items()}
assert [rnd(c, 3) for c in rv_w['in-sample: non-negative'][0]] == [0, 0, 1.196, 0]
assert [rnd(c, 3) for c in rv_w['in-sample: least squares'][0]] == [-0.028, -0.173, 1.629, -0.426]
assert rnd(rv_w['out-of-fold: least squares'][0][2], 3) == -0.244
assert [rnd(c, 3) for c in rv_w['out-of-fold: non-negative'][0]] == [0.588, 0.413, 0, 0.098]
assert rnd(rv_w['out-of-fold: non-negative'][0].sum(), 3) == 1.1 and rnd(rv_w['out-of-fold: non-negative'][1], 2) == -13.87
assert np.allclose(sk.final_estimator_.coef_, rv_w['out-of-fold: non-negative'][0])
assert [(rnd(cls[k]['acc'], 3), rnd(cls[k]['ll'], 3)) for k in cls] == [
    (0.977, 0.074), (0.938, 0.597), (0.965, 0.312), (0.961, 0.165), (0.965, 0.093), (0.974, 0.077), (0.975, 0.076)]
assert [rnd(c, 2) for c in np.mean(coefs_in, 0)] == [2.38, 0.66, 2.29, 4.17]
assert [rnd(c, 2) for c in np.mean(coefs_oof, 0)] == [3.6, 0.56, 2.36, 2.25]
assert [[rnd(fres[k][q], 3) for q in ('median', 'q1', 'q3')] for k in fres] == [
    [7.099, 7.016, 7.276], [9.627, 9.307, 9.991], [5.486, 5.284, 5.625], [3.924, 3.764, 4.098],
    [5.074, 4.931, 5.276], [4.993, 4.804, 5.204], [3.548, 3.464, 3.727], [3.447, 3.262, 3.561]]
assert [rnd(c, 2) for c in np.median(fw_in, 0)] == [0, 0, 1.11, 0]
assert [rnd(c, 2) for c in np.median(fw_oof, 0)] == [0, 0.11, 0.32, 0.75]
print('Main-section asserts passed.')

print('\n== Fix round (Dec 2026)')
# RidgeCV's chosen penalty: all 20 nested fits (in-sample and out-of-fold, ten outer folds) and the all-442 fits.
rv_alphas = [clone(metas['ridge']).fit(P, y[tr]).alpha_ for tr, te, Ptr_in, Ptr_oof, Pte in fold_store
             for P in (Ptr_in, Ptr_oof)]
rv_alpha_all = [clone(metas['ridge']).fit(P, y).alpha_ for P in (P_in, P_oof)]
print(f'RidgeCV alpha in the 20 nested fits: {sorted(set(float(a) for a in rv_alphas))}; '
      f'in the all-442 fits: {[float(a) for a in rv_alpha_all]}')
assert len(rv_alphas) == 20 and all(a == 10.0 for a in rv_alphas) and rv_alpha_all == [10.0, 10.0]
# The average of the three models other than naive Bayes, on the same tumor folds.
rv_ll3 = float(np.mean([log_loss(yb[te], Pte[:, [0, 2, 3]].mean(1), labels=[0, 1]) for tr, te, Pin, Poof, Pte
                        in cfold_store]))
rv_share = (cls['average']['ll'] - rv_ll3) / (cls['average']['ll'] - cls['logistic regression']['ll'])
print(f'Average of logistic regression, 5-NN and the forest: log loss {rv_ll3:.3f}; naive Bayes accounts for '
      f'{rv_share:.3f} of the gap between the four-model average and logistic regression')
assert rnd(rv_ll3, 3) == 0.086 and rnd(rv_share, 2) == 0.36
print('Fix-round checks passed.')
