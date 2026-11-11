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
