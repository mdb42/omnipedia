"""Numbers for the Library article support-vector-machines.

1. Maximal margin classifier on eight points in the plane: the hard-margin solution from
   scikit-learn's SVC (linear kernel, C = 1e8) and, independently, from the dual solved with
   scipy's SLSQP; w, b, the margin 2/||w||, the support vectors and their multipliers.
2. Soft margin on the breast cancer data (Wolberg et al.; malignant = +1), two standardized
   inputs (mean radius, mean texture), the stratified split of classification-loss-functions.py
   (one third test, seed 742): for C from 0.001 to 1000, ||w||, margin width, support vectors (on
   the margin and at the bound), training and test accuracy, the primal objective written with the
   hinge loss and the dual objective; KKT checks at C = 1.
3. The kernel trick by numbers: (1 + x.z)^2 against the explicit six-coordinate feature map, and
   the series expansion of the one-dimensional RBF kernel; sizes of polynomial feature spaces.
4. The simulated mixture of dsdata.MIXTURE (Bayes error 0.1816): linear, polynomial (degree 2,
   3) and RBF SVMs with C (and gamma) chosen by 10-fold CV on each training set, test error on
   20,000 cases; one training set (seed 742) and 30 training sets (seeds 1000-1029); the RBF
   kernel's gamma varied at C = 1.
5. Breast cancer, all 30 inputs, same split: linear and RBF SVMs tuned by 10-fold CV on the
   training set, with and without standardization, against L2 logistic regression; the support
   vector bound on leave-one-out error checked on the training set.
6. Three classes: wine data, one-versus-one SVMs, 10-fold CV accuracy.
7. Review pass (Nov 2026), after the JSON is written: the worked problems. KKT groups and slack at
   C = 1; the eight points without (1, 1) and the family of multipliers; Gram matrices of valid and
   invalid kernels on the eight points and the factored RBF series; linear SVM against logistic
   regression (default and tuned) on the 30 training sets, the lines each loss picks from 200,000
   instances, and the best straight line, all scored by the exact line error. The review pass
   asserts its own numbers; the fix round (Dec 2026) adds the six paired t-tests over the 30
   training sets with Holm's correction and asserts the numbers of sections 1-6 that the page shows.
Writes data/support-vector-machines.json for tools/figures/support-vector-machines.py.

Run: python tools/experiments/data-science/support-vector-machines.py
"""
import os
import sys
import warnings
from math import comb, factorial

import numpy as np
from scipy.optimize import minimize
from sklearn.datasets import load_breast_cancer, load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, LeaveOneOut, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import mixture_posterior, mixture_sample, save  # noqa: E402

warnings.filterwarnings('ignore')
out = {}

# ---------------------------------------------------------------- 1. maximal margin, by hand
print('== 1. Maximal margin classifier on eight points')
Xt = np.array([[3, 2], [2, 3], [4, 4], [5, 3], [1, 1], [0, 1], [1, 0], [0, 0]], float)
yt = np.array([1, 1, 1, 1, -1, -1, -1, -1])
hm = SVC(kernel='linear', C=1e8, tol=1e-10).fit(Xt, yt)
w = hm.coef_[0]
b = hm.intercept_[0]
print(f'  SVC: w = {w.round(6)}, b = {b:.6f}, ||w|| = {np.linalg.norm(w):.6f}, margin 2/||w|| = '
      f'{2 / np.linalg.norm(w):.6f}')
print(f'  support vectors {hm.support_vectors_.tolist()}, alpha_i y_i = {hm.dual_coef_[0].round(6)}')
print(f'  y_i f(x_i) for all points: {(yt * (Xt @ w + b)).round(4)}')
G = (yt[:, None] * Xt) @ (yt[:, None] * Xt).T


def negdual(a):
    return -(a.sum() - 0.5 * a @ G @ a)


res = minimize(negdual, np.full(8, 0.1), method='SLSQP', bounds=[(0, None)] * 8,
               constraints=[{'type': 'eq', 'fun': lambda a: a @ yt}], options={'ftol': 1e-14, 'maxiter': 1000})
a = res.x
a[a < 1e-8] = 0
w2 = (a * yt) @ Xt
sv = a > 0
b2 = np.mean(yt[sv] - Xt[sv] @ w2)
print(f'  dual by SLSQP: alpha = {a.round(6)}; w = {w2.round(6)}, b = {b2:.6f}')
print(f'  sum alpha = {a.sum():.6f}; ||w||^2 = {w2 @ w2:.6f}; primal 0.5||w||^2 = {0.5 * w2 @ w2:.6f}; '
      f'dual objective = {-res.fun:.6f}')
out['toy'] = {'X': Xt.tolist(), 'y': yt.tolist(), 'w': w.tolist(), 'b': b, 'alpha': a.tolist()}

# ---------------------------------------------------------------- 2. soft margin, two inputs
print('\n== 2. Soft margin on breast cancer, two inputs')
bc = load_breast_cancer()
Xb, yb01 = bc.data, 1 - bc.target                      # malignant = 1
yb = 2 * yb01 - 1                                       # +1 malignant, -1 benign
fn = list(bc.feature_names)
Xb_tr, Xb_te, yb_tr, yb_te = train_test_split(Xb, yb, test_size=1 / 3, stratify=yb, random_state=742)
print(f'  training {len(yb_tr)} ({np.sum(yb_tr == 1)} malignant), test {len(yb_te)}')
cols = [fn.index('mean radius'), fn.index('mean texture')]
sc2 = StandardScaler().fit(Xb_tr[:, cols])
Z_tr, Z_te = sc2.transform(Xb_tr[:, cols]), sc2.transform(Xb_te[:, cols])
soft = []
for C in (0.001, 0.01, 0.1, 1, 10, 100, 1000):
    m = SVC(kernel='linear', C=C, tol=1e-6).fit(Z_tr, yb_tr)
    wv, bv = m.coef_[0], m.intercept_[0]
    alpha = np.abs(m.dual_coef_[0])
    at_bound = int(np.sum(alpha > C * (1 - 1e-6)))
    marg = len(alpha) - at_bound
    f = Z_tr @ wv + bv
    hinge = np.maximum(0, 1 - yb_tr * f)
    primal = 0.5 * wv @ wv + C * hinge.sum()
    dual = alpha.sum() - 0.5 * wv @ wv
    row = {'C': C, 'norm': np.linalg.norm(wv), 'width': 2 / np.linalg.norm(wv), 'nsv': len(alpha),
           'bound': at_bound, 'margin': marg, 'train': m.score(Z_tr, yb_tr), 'test': m.score(Z_te, yb_te),
           'primal': primal, 'dual': dual, 'w': wv.tolist(), 'b': bv, 'viol': int(np.sum(yb_tr * f < 1)),
           'wrong': int(np.sum(yb_tr * f < 0))}
    soft.append(row)
    print(f'  C = {C:7g}: ||w|| {row["norm"]:.4f}, width {row["width"]:.3f}, SVs {row["nsv"]} '
          f'({marg} with 0<a<C, {at_bound} at C), inside margin or wrong side {row["viol"]}, misclassified '
          f'{row["wrong"]}, train acc {row["train"]:.3f}, test acc {row["test"]:.3f}, '
          f'primal {primal:.4f}, dual {dual:.4f}')
out['soft'] = soft
cvC = GridSearchCV(SVC(kernel='linear'), {'C': [0.001, 0.01, 0.1, 1, 10, 100, 1000]},
                   cv=StratifiedKFold(10, shuffle=True, random_state=0)).fit(Z_tr, yb_tr)
print('  10-fold CV accuracy by C:', {c: round(s, 3) for c, s in zip(cvC.param_grid['C'],
                                                                    cvC.cv_results_['mean_test_score'])})
print(f'  chosen C = {cvC.best_params_["C"]}, its test accuracy {cvC.score(Z_te, yb_te):.3f}')
# KKT at C = 1
m1 = SVC(kernel='linear', C=1, tol=1e-8).fit(Z_tr, yb_tr)
f1 = m1.decision_function(Z_tr)
yf = yb_tr * f1
al = np.zeros(len(yb_tr))
al[m1.support_] = np.abs(m1.dual_coef_[0])
free = (al > 1e-8) & (al < 1 - 1e-6)
bnd = al >= 1 - 1e-6
zero = al <= 1e-8
print(f'  KKT at C = 1: {zero.sum()} with alpha = 0, min y f = {yf[zero].min():.4f}; {free.sum()} with 0 < alpha < C, '
      f'y f from {yf[free].min():.4f} to {yf[free].max():.4f}; {bnd.sum()} at alpha = C, max y f = {yf[bnd].max():.4f}')
print(f'  sum alpha_i y_i = {np.sum(al * yb_tr):.2e}')
out['soft_points'] = {'Z': Z_tr.round(3).tolist(), 'y': yb_tr.tolist()}

# ---------------------------------------------------------------- 3. the kernel trick
print('\n== 3. Kernel trick by numbers')
x, z = np.array([1.0, 2.0]), np.array([3.0, 1.0])
s2 = np.sqrt(2)


def phi(v):
    return np.array([1, s2 * v[0], s2 * v[1], v[0] ** 2, v[1] ** 2, s2 * v[0] * v[1]])


print(f'  x = {x}, z = {z}: x.z = {x @ z}, (1 + x.z)^2 = {(1 + x @ z) ** 2}')
print(f'  phi(x) = {phi(x).round(4)}, phi(z) = {phi(z).round(4)}, phi(x).phi(z) = {phi(x) @ phi(z):.6f}')
gam = 0.5
print(f'  RBF gamma = 0.5: ||x - z||^2 = {np.sum((x - z) ** 2)}, K = exp(-2.5) = {np.exp(-gam * np.sum((x - z) ** 2)):.4f}')
x1, z1 = 1.0, 2.0
exact = np.exp(-gam * (x1 - z1) ** 2)
pre = np.exp(-gam * x1 ** 2) * np.exp(-gam * z1 ** 2)
partial = []
acc = 0
for k in range(9):
    acc += (2 * gam * x1 * z1) ** k / factorial(k)
    partial.append(pre * acc)
print(f'  1-D RBF, x = 1, z = 2, gamma = 0.5: exact {exact:.6f}; prefactor {pre:.6f}; partial sums for terms 0..8: '
      f'{np.round(partial, 6).tolist()}')
for p, d in [(2, 2), (2, 3), (30, 2), (30, 3), (30, 5), (256, 4)]:
    print(f'  polynomial of degree {d} in {p} inputs: {comb(p + d, d):,} monomials (including the constant)')
out['kernel'] = {'partial': partial, 'exact': exact}

# ---------------------------------------------------------------- 4. the simulated mixture
print('\n== 4. Simulated mixture: kernels')
Xte, yte = mixture_sample(10_000, np.random.default_rng(743))
grids = {
    'linear': (SVC(kernel='linear'), {'C': [0.01, 0.1, 1, 10, 100]}),
    'poly2': (SVC(kernel='poly', degree=2, coef0=1, gamma=1), {'C': [0.01, 0.1, 1, 10, 100]}),
    'poly3': (SVC(kernel='poly', degree=3, coef0=1, gamma=1), {'C': [0.01, 0.1, 1, 10, 100]}),
    'rbf': (SVC(kernel='rbf'), {'C': [0.1, 1, 10, 100], 'gamma': [0.03, 0.1, 0.3, 1, 3, 10]}),
}


def tuned(Xr, yr, key, seed):
    est, grid = grids[key]
    return GridSearchCV(est, grid, cv=StratifiedKFold(10, shuffle=True, random_state=seed)).fit(Xr, yr)


Xtr, ytr = mixture_sample(100, np.random.default_rng(742))
one = {}
for key in grids:
    gs = tuned(Xtr, ytr, key, 0)
    m = gs.best_estimator_
    one[key] = {'params': gs.best_params_, 'test': np.mean(m.predict(Xte) != yte),
                'train': np.mean(m.predict(Xtr) != ytr), 'nsv': int(len(m.support_))}
    print(f'  one training set, {key:6s}: {gs.best_params_}, training error {one[key]["train"]:.3f}, '
          f'test error {one[key]["test"]:.4f}, {one[key]["nsv"]} support vectors')
out['mix_one'] = one
reps = {k: [] for k in grids}
for r in range(30):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    for key in grids:
        reps[key].append(np.mean(tuned(Xr, yr, key, r).predict(Xte) != yte))
out['mix_reps'] = {}
for key, v in reps.items():
    v = np.array(v)
    out['mix_reps'][key] = [v.mean(), v.std(ddof=1), float(np.median(v))]
    print(f'  30 training sets, {key:6s}: mean test error {v.mean():.4f} (SD {v.std(ddof=1):.4f}, median {np.median(v):.4f})')
gam_rows = {}
for gmm in (0.1, 1, 10, 100):
    m = SVC(kernel='rbf', C=1, gamma=gmm).fit(Xtr, ytr)
    gam_rows[gmm] = [np.mean(m.predict(Xtr) != ytr), np.mean(m.predict(Xte) != yte), int(len(m.support_))]
    print(f'  RBF C = 1, gamma = {gmm:5g}: training error {gam_rows[gmm][0]:.3f}, test error {gam_rows[gmm][1]:.4f}, '
          f'{gam_rows[gmm][2]} support vectors')
out['gamma'] = gam_rows
gx = np.linspace(-3, 4.5, 121)
gy = np.linspace(-3, 4.5, 121)
FX, FY = np.meshgrid(gx, gy)
FP = np.c_[FX.ravel(), FY.ravel()]
best = SVC(kernel='rbf', **one['rbf']['params']).fit(Xtr, ytr)
out['mix_grid'] = {'x': gx.tolist(), 'y': gy.tolist(), 'train': Xtr.round(3).tolist(), 'lab': ytr.tolist(),
                   'bayes': mixture_posterior(FP).reshape(FX.shape).round(3).tolist(),
                   'rbf': best.decision_function(FP).reshape(FX.shape).round(3).tolist(),
                   'sv': best.support_.tolist(),
                   'linear': SVC(kernel='linear', **one['linear']['params']).fit(Xtr, ytr)
                   .decision_function(FP).reshape(FX.shape).round(3).tolist()}
for gmm in (0.1, 1, 10, 100):
    out['mix_grid'][f'g{gmm}'] = SVC(kernel='rbf', C=1, gamma=gmm).fit(Xtr, ytr).decision_function(FP) \
        .reshape(FX.shape).round(3).tolist()

# ---------------------------------------------------------------- 5. breast cancer, 30 inputs
print('\n== 5. Breast cancer, 30 inputs')
cv10 = StratifiedKFold(10, shuffle=True, random_state=0)
cands = {
    'linear SVM': (make_pipeline(StandardScaler(), SVC(kernel='linear')),
                   {'svc__C': [0.001, 0.01, 0.1, 1, 10, 100]}),
    'RBF SVM': (make_pipeline(StandardScaler(), SVC(kernel='rbf')),
                {'svc__C': [0.1, 1, 10, 100, 1000], 'svc__gamma': [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3]}),
    'RBF SVM, unscaled': (SVC(kernel='rbf'),
                          {'C': [0.1, 1, 10, 100, 1000], 'gamma': [1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 'scale']}),
    'logistic (L2)': (make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
                      {'logisticregression__C': [0.01, 0.1, 1, 10, 100]}),
}
bcres = {}
for name, (est, grid) in cands.items():
    gs = GridSearchCV(est, grid, cv=cv10).fit(Xb_tr, yb_tr)
    m = gs.best_estimator_
    svc = m[-1] if hasattr(m, 'steps') else m
    nsv = int(len(svc.support_)) if hasattr(svc, 'support_') else None
    bcres[name] = {'params': {k: v for k, v in gs.best_params_.items()}, 'cv': gs.best_score_,
                   'test': m.score(Xb_te, yb_te), 'errors': int(np.sum(m.predict(Xb_te) != yb_te)), 'nsv': nsv}
    print(f'  {name:18s}: {gs.best_params_}, CV accuracy {gs.best_score_:.3f}, test accuracy '
          f'{bcres[name]["test"]:.3f} ({bcres[name]["errors"]} errors of {len(yb_te)}), support vectors {nsv}')
dflt = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)).fit(Xb_tr, yb_tr)
print(f'  logistic with default C = 1: test accuracy {dflt.score(Xb_te, yb_te):.3f}')
raw_default = SVC(kernel='rbf', C=1, gamma='scale').fit(Xb_tr, yb_tr)
std_default = make_pipeline(StandardScaler(), SVC(kernel='rbf', C=1, gamma='scale')).fit(Xb_tr, yb_tr)
print(f'  RBF SVM with scikit-learn defaults (C = 1, gamma = scale): unscaled test accuracy '
      f'{raw_default.score(Xb_te, yb_te):.3f}, standardized {std_default.score(Xb_te, yb_te):.3f}')
lin1 = make_pipeline(StandardScaler(), SVC(kernel='linear', C=bcres['linear SVM']['params']['svc__C']))
nsv_frac = len(lin1.fit(Xb_tr, yb_tr)[-1].support_) / len(yb_tr)
loo = 1 - cross_val_score(lin1, Xb_tr, yb_tr, cv=LeaveOneOut()).mean()
print(f'  tuned linear SVM on the training set: support vectors {nsv_frac:.3f} of cases; leave-one-out error {loo:.3f}')
out['bc'] = bcres
out['bc_loo'] = [nsv_frac, loo]

# ---------------------------------------------------------------- 6. three classes
print('\n== 6. Wine, three classes')
wn = load_wine()
for name, est in [('linear', make_pipeline(StandardScaler(), SVC(kernel='linear', C=1))),
                  ('RBF', make_pipeline(StandardScaler(), SVC(kernel='rbf', C=1)))]:
    s = cross_val_score(est, wn.data, wn.target, cv=cv10)
    print(f'  {name} SVM, C = 1, one-versus-one: 10-fold CV accuracy {s.mean():.3f}')

save('support-vector-machines', out)

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402

from scipy.spatial.distance import cdist  # noqa: E402
from scipy.stats import norm  # noqa: E402
from sklearn.neighbors import KNeighborsClassifier  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from dsdata import MIXTURE  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(np.linalg.norm(w), 4) == 0.9428 and rnd(2 / np.linalg.norm(w), 3) == 2.121
assert rnd(soft[3]['primal'], 4) == rnd(soft[3]['dual'], 4) == 98.2343
assert rnd(np.mean(reps['linear']), 4) == 0.2648 and rnd(np.mean(reps['rbf']), 4) == 0.2037
assert comb(30 + 2, 2) == 496 and comb(256 + 4, 4) == 186_043_585

# Worked problem 1: the soft-margin dual and its three groups, checked at C = 1 on breast cancer.
# Stationarity in xi_i gives C - alpha_i - mu_i = 0, so 0 <= alpha_i <= C; mu_i xi_i = 0 and
# alpha_i [y_i f(x_i) - 1 + xi_i] = 0 sort the points.
print('Problem 1: KKT groups at C = 1')
assert int(zero.sum()) == 277 and int(free.sum()) == 3 and int(bnd.sum()) == 99
assert yf[zero].min() >= 1 - 1e-3 and rnd(yf[zero].min(), 3) == 1.042
assert abs(yf[free] - 1).max() < 1e-3
assert yf[bnd].max() <= 1 + 1e-3 and int(np.sum(yf[bnd] < 0)) == 37
assert np.all(al <= 1 + 1e-9) and abs(np.sum(al * yb_tr)) < 1e-8
xi = np.maximum(0, 1 - yf)
assert abs(math.fsum(xi) - math.fsum(xi[bnd])) < 1e-6      # only the points with alpha = C have slack
print(f'  total slack {math.fsum(xi):.4f}, all of it on the {int(bnd.sum())} points with alpha = C')
assert rnd(math.fsum(xi), 2) == rnd(soft[3]['primal'] - 0.5 * soft[3]['norm'] ** 2, 2)

# Worked problem 2: remove the support vector (1, 1) from the eight points.
print('Problem 2: the eight points without (1, 1)')
X7 = np.delete(Xt, 4, axis=0)
y7 = np.delete(yt, 4)
m7 = SVC(kernel='linear', C=1e8, tol=1e-10).fit(X7, y7)
w7, b7 = m7.coef_[0], m7.intercept_[0]
print(f'  w = {w7.round(6)}, b = {b7:.6f}, width {2 / np.linalg.norm(w7):.4f}')
assert np.allclose(w7, [0.5, 0.5], atol=1e-6) and abs(b7 + 1.5) < 1e-6
assert rnd(2 / np.linalg.norm(w7), 3) == 2.828 and rnd(4 / math.sqrt(2), 3) == 2.828
yf7 = y7 * (X7 @ w7 + b7)
assert np.allclose(np.sort(yf7)[:4], 1, atol=1e-6)      # (3,2), (2,3), (0,1), (1,0) on the margin
# the family of multipliers: alpha(3,2) = alpha(1,0) = t, alpha(2,3) = alpha(0,1) = 1/4 - t
for t in (0.0, 0.1, 0.125, 0.25):
    i32, i23, i01, i10 = 0, 1, 4, 5        # rows of X7: (3,2), (2,3), ..., (0,1), (1,0), (0,0)
    a7 = np.zeros(7)
    a7[i32], a7[i10] = t, t
    a7[i23], a7[i01] = 0.25 - t, 0.25 - t
    assert np.allclose((a7 * y7) @ X7, [0.5, 0.5]) and abs(a7 @ y7) < 1e-12
    assert abs((a7.sum() - 0.5 * 0.5) - 0.25) < 1e-12       # dual objective = primal 1/2 ||w||^2
print('  every alpha in the family gives w = (1/2, 1/2) and dual objective 1/4')
assert np.allclose(np.abs(m7.dual_coef_[0]).sum(), 0.5)

# Worked problem 3: which functions are kernels. Gram matrices on the eight points.
print('Problem 3: Gram matrices on the eight points')
G8 = Xt @ Xt.T
D8 = cdist(Xt, Xt, 'sqeuclidean')
ev_poly = np.linalg.eigvalsh((1 + G8) ** 2)
ev_rbf = np.linalg.eigvalsh(np.exp(-0.5 * D8))
ev_dist = np.linalg.eigvalsh(np.sqrt(D8))
Kt = np.tanh(G8 - 1)
ev_tanh = np.linalg.eigvalsh(Kt)
print(f'  smallest eigenvalues: (1 + x.z)^2 {ev_poly.min():.2e}, RBF (gamma 0.5) {ev_rbf.min():.4f}, '
      f'distance {ev_dist.min():.3f}, tanh(x.z - 1) {ev_tanh.min():.3f}')
assert ev_poly.min() > -1e-9 and np.sum(ev_poly > 1e-8) <= 6
assert rnd(ev_rbf.min(), 3) == 0.153
assert rnd(ev_dist.min(), 2) == -12.54 and rnd(ev_tanh.min(), 2) == -2.37
assert rnd(math.tanh(-1), 4) == -0.7616 and Kt[7, 7] < 0          # K(0, 0) = tanh(-1) for the origin
d_10_00 = math.sqrt(D8[5, 7])                                      # (0,1) and (0,0): distance 1
assert d_10_00 == 1.0 and abs(np.linalg.det(np.sqrt(D8[np.ix_([5, 7], [5, 7])])) + 1) < 1e-12
# the RBF factorization in two dimensions: exp(-g|x-z|^2) = e^{-g|x|^2} e^{-g|z|^2} sum (2g x.z)^k / k!
xv, zv, g = np.array([1.0, 2.0]), np.array([3.0, 1.0]), 0.5
series = math.exp(-g * xv @ xv) * math.exp(-g * zv @ zv) * math.fsum(
    (2 * g * (xv @ zv)) ** k / factorial(k) for k in range(40))
assert abs(series - math.exp(-g * np.sum((xv - zv) ** 2))) < 1e-14 and rnd(series, 4) == 0.0821

# Worked problem 4: hinge against logistic on the simulated problem, same 30 training sets.
print('Problem 4: linear SVM and logistic regression on the 30 training sets')
C0, C1 = np.array(MIXTURE['centres'][0]), np.array(MIXTURE['centres'][1])
S = MIXTURE['sd']


def line_error(wv, bv):
    """Exact error of 'class 1 when w.x + b > 0' on the mixture (each component projects to N(u.m, S))."""
    nw = math.hypot(wv[0], wv[1])
    u, t = wv / nw, -bv / nw
    return 0.5 * (math.fsum(norm.sf((t - C0 @ u) / S)) / 3 + math.fsum(norm.cdf((t - C1 @ u) / S)) / 3)


p4 = {'logistic, C = 1': [], 'logistic, C by CV': [], 'linear SVM, C by CV': [], 'exact SVM': [],
      'exact logistic CV': [], '15-NN': []}
for r in range(30):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    lr1 = LogisticRegression().fit(Xr, yr)
    p4['logistic, C = 1'].append(np.mean(lr1.predict(Xte) != yte))
    lcv = GridSearchCV(LogisticRegression(), {'C': [0.001, 0.01, 0.1, 1, 10, 100]},
                       cv=StratifiedKFold(10, shuffle=True, random_state=r)).fit(Xr, yr)
    p4['logistic, C by CV'].append(np.mean(lcv.predict(Xte) != yte))
    lb = lcv.best_estimator_
    p4['exact logistic CV'].append(line_error(lb.coef_[0], lb.intercept_[0]))
    sv = tuned(Xr, yr, 'linear', r).best_estimator_
    p4['linear SVM, C by CV'].append(np.mean(sv.predict(Xte) != yte))
    p4['exact SVM'].append(line_error(sv.coef_[0], sv.intercept_[0]))
    p4['15-NN'].append(np.mean(KNeighborsClassifier(15).fit(Xr, yr).predict(Xte) != yte))
p4m = {k: math.fsum(v) / len(v) for k, v in p4.items()}
for k, v in p4m.items():
    print(f'  {k:22s}: mean {v:.4f}')
assert rnd(p4m['logistic, C = 1'], 4) == 0.2932 and rnd(p4m['logistic, C by CV'], 4) == 0.2907
assert rnd(p4m['linear SVM, C by CV'], 4) == 0.2648 and rnd(p4m['exact SVM'], 4) == 0.2658
assert rnd(p4m['15-NN'], 4) == 0.1977 and rnd(p4m['exact logistic CV'], 4) == 0.2923
Xbig, ybig = mixture_sample(100_000, np.random.default_rng(99))
lr_big = LogisticRegression(C=1e6, max_iter=1000).fit(Xbig, ybig)
hinge_big = LinearSVC(C=1.0, loss='hinge', dual=True, max_iter=200_000, tol=1e-6).fit(Xbig, ybig)
e_lr_big = line_error(lr_big.coef_[0], lr_big.intercept_[0])
e_h_big = line_error(hinge_big.coef_[0], hinge_big.intercept_[0])
print(f'  fitted to 200,000 instances: logistic line {e_lr_big:.4f}, hinge line {e_h_big:.4f}')
assert rnd(e_lr_big, 4) == 0.2927 and rnd(e_h_big, 4) == 0.2676
best = minimize(lambda v: line_error(np.array([math.cos(v[0]), math.sin(v[0])]), -v[1]),
                [math.radians(317.2), -0.72], method='Nelder-Mead', options={'xatol': 1e-10, 'fatol': 1e-13})
print(f'  best straight line {best.fun:.4f}')
assert rnd(best.fun, 4) == 0.2337
assert rnd(e_lr_big - e_h_big, 4) == 0.0251
assert rnd(p4m['exact logistic CV'] - p4m['exact SVM'], 4) == 0.0265
assert rnd(p4m['logistic, C = 1'] - p4m['logistic, C by CV'], 4) == 0.0025

# Review fixes: sampling variation of the large-sample lines, medians and IQRs of the kernel table.
other_lines = {}
for sd_ in (100, 101):
    Xo, yo = mixture_sample(100_000, np.random.default_rng(sd_))
    lo_ = LogisticRegression(C=1e6, max_iter=1000).fit(Xo, yo)
    ho_ = LinearSVC(C=1.0, loss='hinge', dual=True, max_iter=200_000, tol=1e-6).fit(Xo, yo)
    other_lines[sd_] = (line_error(lo_.coef_[0], lo_.intercept_[0]), line_error(ho_.coef_[0], ho_.intercept_[0]))
    print(f'  seed {sd_}: logistic line {other_lines[sd_][0]:.4f}, hinge line {other_lines[sd_][1]:.4f}')
assert [rnd(v[0], 4) for v in other_lines.values()] == [0.2926, 0.2926]
assert [rnd(v[1], 4) for v in other_lines.values()] == [0.2672, 0.2671]
for key in grids:
    q1, md, q3 = np.percentile(np.asarray(reps[key], float), [25, 50, 75])
    print(f'  {key:6s}: median {md:.4f}, IQR {q3 - q1:.4f}')
expect_k = {'linear': (0.2648, 0.0093), 'poly2': (0.2398, 0.0059), 'poly3': (0.2079, 0.0195), 'rbf': (0.1981, 0.0185)}
for key, (md_, iq_) in expect_k.items():
    q1, md, q3 = np.percentile(np.asarray(reps[key], float), [25, 50, 75])
    assert rnd(md, 4) == md_ and rnd(q3 - q1, 4) == iq_, key

# Fix round (Dec 2026): paired tests behind the page's kernel comparisons, and asserts for every number the
# page shows that the blocks above print without asserting. New output lines only; none above changes.
print('\n== Fix round (Dec 2026)')
from scipy.stats import ttest_rel  # noqa: E402

n_checked = 0


def chk(cond, what):
    global n_checked
    assert cond, what
    n_checked += 1


# Paired t-tests over the 30 training sets (seeds 1000-1029), each scored on the one fixed test set of
# 20,000 instances; Holm's step-down correction within the family of six (running maximum).
per = {'linear': np.array(reps['linear'], float), 'poly2': np.array(reps['poly2'], float),
       'poly3': np.array(reps['poly3'], float), 'rbf': np.array(reps['rbf'], float),
       'logcv': np.array(p4['logistic, C by CV'], float), 'knn15': np.array(p4['15-NN'], float)}
family = [('linear', 'logcv'), ('poly2', 'linear'), ('poly3', 'poly2'), ('rbf', 'poly3'),
          ('knn15', 'rbf'), ('knn15', 'poly3')]
tests = {}
for lo_, hi_ in family:
    d = per[lo_] - per[hi_]
    tests[(lo_, hi_)] = {'lower': int(np.sum(d < 0)), 'higher': int(np.sum(d > 0)), 'mean': math.fsum(d) / len(d),
                         'p': float(ttest_rel(per[lo_], per[hi_]).pvalue)}
order = sorted(family, key=lambda k: tests[k]['p'])
run = 0.0
for i, k in enumerate(order):
    run = max(run, min(1.0, (len(order) - i) * tests[k]['p']))
    tests[k]['holm'] = run
for k in family:
    t = tests[k]
    print(f'  paired {k[0]} - {k[1]}: {k[0]} lower on {t["lower"]} of 30, higher on {t["higher"]}, mean difference '
          f'{t["mean"]:.6f}, p = {t["p"]:.3g}, Holm-adjusted p = {t["holm"]:.3g}')
chk(tests[('linear', 'logcv')]['lower'] == 30 and tests[('linear', 'logcv')]['p'] < 0.001, 'linear vs logistic')
chk(tests[('poly2', 'linear')]['lower'] == 29 and tests[('poly2', 'linear')]['p'] < 0.001, 'poly2 vs linear')
chk(tests[('poly3', 'poly2')]['lower'] == 28 and tests[('poly3', 'poly2')]['p'] < 0.001, 'poly3 vs poly2')
t = tests[('rbf', 'poly3')]
chk(t['lower'] == 21 and rnd(-t['mean'], 4) == 0.0053 and rnd(t['p'], 3) == 0.018, 'rbf vs poly3')
t = tests[('knn15', 'rbf')]
chk(t['lower'] == 20 and rnd(t['p'], 3) == 0.003 and rnd(t['holm'], 3) == 0.006, '15-NN vs rbf')
chk(tests[('knn15', 'poly3')]['lower'] == 26 and tests[('knn15', 'poly3')]['p'] < 0.001, '15-NN vs poly3')
chk(all(t['holm'] < 0.05 for t in tests.values()) and rnd(max(t['holm'] for t in tests.values()), 3) == 0.018,
    'Holm family of six')
chk(tests[('rbf', 'poly3')]['holm'] == tests[('rbf', 'poly3')]['p'], 'largest adjusted equals raw')

# Section 1: the eight points.
chk(np.allclose(w, [2 / 3, 2 / 3], atol=1e-6) and abs(b + 7 / 3) < 1e-6, 'w, b')
chk(np.allclose(yt * (Xt @ w + b), [1, 1, 3, 3, 1, 5 / 3, 5 / 3, 7 / 3], atol=1e-5), 'y f table')
chk(np.allclose(a, [2 / 9, 2 / 9, 0, 0, 4 / 9, 0, 0, 0], atol=1e-6), 'dual alphas')
chk(abs(-res.fun - 4 / 9) < 1e-6, 'dual objective 4/9')
chk(rnd(1.5 / math.sqrt(2), 3) == 1.061 and rnd(3 / math.sqrt(2), 3) == 2.121, '1.061 and 2.121')

# Section 2: the soft-margin table and the text around it.
chk(int(np.sum(yb_tr == 1)) == 141 and len(yb_tr) == 379 and len(yb_te) == 190, 'split sizes')
expect_soft = [(0.001, 0.202, 9.89, 282, 0, 0.628, 0.632), (0.01, 0.864, 2.31, 206, 2, 0.873, 0.847),
               (0.1, 1.474, 1.36, 124, 3, 0.894, 0.858), (1, 2.174, 0.92, 102, 3, 0.902, 0.863),
               (10, 2.192, 0.91, 99, 3, 0.900, 0.863), (100, 2.258, 0.89, 97, 3, 0.897, 0.858),
               (1000, 2.258, 0.89, 97, 3, 0.897, 0.858)]
for row, (C_, nm, wd, nsv_, mg, tr, te) in zip(soft, expect_soft):
    chk(row['C'] == C_ and rnd(row['norm'], 3) == nm and rnd(row['width'], 2) == wd and row['nsv'] == nsv_
        and row['margin'] == mg and rnd(row['train'], 3) == tr and rnd(row['test'], 3) == te, f'soft C = {C_}')
chk(soft[0]['viol'] == 282 and soft[0]['wrong'] == 141, 'C = 0.001: 282 inside, 141 errors')
chk(soft[5]['viol'] == soft[6]['viol'] == 95, '95 inside or beyond at C = 100 and 1000')
chk(rnd(soft[5]['norm'], 4) == rnd(soft[6]['norm'], 4) == 2.2582, '2.2582')
cvs = dict(zip(cvC.param_grid['C'], cvC.cv_results_['mean_test_score']))
chk(all(0.889 <= rnd(cvs[c], 3) <= 0.892 for c in (0.1, 1, 10, 100, 1000)) and cvC.best_params_['C'] == 10, 'CV by C')
chk(rnd(yf[free].min(), 4) == rnd(yf[free].max(), 4) == 1.0 and rnd(yf[bnd].max(), 4) == 0.9995, 'KKT 1.0000, 0.9995')
chk(rnd(math.fsum(xi), 3) == 95.872 and rnd(soft[3]['norm'], 4) == 2.1736, 'slack 95.872, ||w|| 2.1736')

# Section 3: the kernel numbers.
chk((1 + x @ z) ** 2 == 36 and abs(phi(x) @ phi(z) - 36) < 1e-12, '36')
chk(rnd(exact, 6) == 0.606531 and rnd(pre, 6) == 0.082085, '0.606531, 0.082085')
chk([rnd(v, 4) for v in partial] == [0.0821, 0.2463, 0.4104, 0.5199, 0.5746, 0.5965, 0.6038, 0.6059, 0.6064],
    'partial sums')
chk(comb(30 + 3, 3) == 5456 and comb(30 + 5, 5) == 324632, '5,456 and 324,632')

# Section 4: the simulated problem.
expect_mix = {'linear': (0.2648, 0.0064), 'poly2': (0.2426, 0.0086), 'poly3': (0.2089, 0.0148), 'rbf': (0.2037, 0.0145)}
for key, (mn, sd) in expect_mix.items():
    v = np.array(reps[key], float)
    chk(rnd(math.fsum(v) / len(v), 4) == mn and rnd(v.std(ddof=1), 4) == sd, f'mean and SD {key}')
chk(one['rbf']['params'] == {'C': 100, 'gamma': 0.1} and one['rbf']['nsv'] == 101 and rnd(one['rbf']['test'], 4) == 0.1963,
    'one-set RBF')
chk(rnd(one['linear']['test'], 4) == 0.2705, 'one-set linear 0.2705')
expect_gam = {0.1: (0.270, 0.2391, 132), 1: (0.175, 0.1929, 113), 10: (0.120, 0.2269, 163), 100: (0.005, 0.3459, 198)}
for g_, (tr, te, ns) in expect_gam.items():
    chk(rnd(gam_rows[g_][0], 3) == tr and rnd(gam_rows[g_][1], 4) == te and gam_rows[g_][2] == ns, f'gamma {g_}')

# Section 5: breast cancer, 30 inputs.
expect_bc = {'linear SVM': ({'svc__C': 1}, 0.974, 0.953, 9, 27),
             'RBF SVM': ({'svc__C': 10, 'svc__gamma': 0.01}, 0.976, 0.958, 8, 40),
             'RBF SVM, unscaled': ({'C': 1000, 'gamma': 1e-05}, 0.966, 0.916, 16, 36),
             'logistic (L2)': ({'logisticregression__C': 1}, 0.979, 0.958, 8, None)}
for name, (pp, cv_, te, er, ns) in expect_bc.items():
    r_ = bcres[name]
    chk(r_['params'] == pp and rnd(r_['cv'], 3) == cv_ and rnd(r_['test'], 3) == te and r_['errors'] == er
        and r_['nsv'] == ns, name)
chk(rnd(raw_default.score(Xb_te, yb_te), 3) == 0.868 and rnd(std_default.score(Xb_te, yb_te), 3) == 0.953, 'defaults')
chk(rnd(nsv_frac, 3) == 0.071 and rnd(loo, 3) == 0.026, 'support vector fraction and leave-one-out')

# Section 6: wine (recomputed here; the loop above keeps no scores).
wine_acc = {name: cross_val_score(est, wn.data, wn.target, cv=cv10).mean() for name, est in
            [('linear', make_pipeline(StandardScaler(), SVC(kernel='linear', C=1))),
             ('RBF', make_pipeline(StandardScaler(), SVC(kernel='rbf', C=1)))]}
chk(rnd(wine_acc['linear'], 3) == 0.955 and rnd(wine_acc['RBF'], 3) == 0.983, 'wine')

# Problem 2: the solver's end of the family, t = 0 (scikit-learn 1.6.1): multipliers 1/4 on (0, 1) and (2, 3) only.
chk(sorted(map(tuple, m7.support_vectors_.tolist())) == [(0.0, 1.0), (2.0, 3.0)]
    and np.allclose(np.sort(m7.dual_coef_[0]), [-0.25, 0.25], atol=1e-6), 'Problem 2: t = 0')
print(f'  {n_checked} further checks passed')
