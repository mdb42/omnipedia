"""Numbers for the Library article random-forests.

Data: the Wisconsin diagnostic breast cancer data (UCI, Wolberg et al. 1993; load_breast_cancer), the
diabetes study (Efron et al., 2004; load_diabetes, original units), and Friedman's (1991) first
synthetic regression problem, y = 10 sin(pi x1 x2) + 20 (x3 - 0.5)^2 + 10 x4 + 5 x5 + N(0, 1) with
ten uniform inputs of which five are irrelevant (generated here with numpy, seeded).

1. The bootstrap: the chance an observation is left out, (1 - 1/n)^n, for several n, and the share
   of out-of-bag trees per tumor in a 500-tree forest.
2. Breast cancer, single tree against bagging (m = 30) and a random forest (m = sqrt(30), so 5):
   a stratified 70/30 split (train_test_split, random_state=0) with test and out-of-bag error as the
   number of trees grows from 1 to 500; and 10-fold stratified CV accuracy (shuffled,
   random_state=0) with 500 trees.
3. The number of inputs tried at each split, m = 1 ... 30: out-of-bag error on all 569 tumors
   (500 trees, three forest seeds averaged).
4. Correlation and variance, measured: Friedman #1 with 200 independent training sets of n = 200 and
   500 fixed test points. For m = 1, 2, 3, 5, 7, 10 and B = 100 trees: the variance of one tree's
   prediction, the correlation between two trees' predictions (both over training sets and the
   forests' own randomness), the variance of the forest's average and the value
   rho sigma^2 + (1 - rho) sigma^2 / B predicted from them, the squared bias, and the test MSE.
5. Variable importance on breast cancer: mean decrease in Gini impurity, and permutation importance
   on the 30% test split (10 repeats, random_state=0).
6. Regression on the diabetes data: 10-fold CV R squared (KFold shuffled, random_state=0, the folds
   of multiple-linear-regression.py) for random forests with m = 10 (bagging), m = 3 and m = 1, and
   their out-of-bag R squared.
Writes data/random-forests.json for tools/figures/random-forests.py.

Run: python tools/experiments/data-science/random-forests.py   (takes a few minutes)
"""
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

out = {}
b = load_breast_cancer()
X, y = b.data, b.target
F = list(b.feature_names)
n, p = X.shape

print('=== 1. The bootstrap ===')
for m in (10, 100, 569, 10 ** 6):
    print(f'  n = {m}: P(left out of one bootstrap sample) = (1 - 1/n)^n = {(1 - 1 / m) ** m:.4f}')
print(f'  limit 1/e = {np.exp(-1):.4f}')
rf = RandomForestClassifier(n_estimators=500, random_state=0).fit(X, y)
from sklearn.ensemble._forest import _generate_unsampled_indices, _get_n_samples_bootstrap  # noqa: E402
nb = _get_n_samples_bootstrap(n, None)
oob_count = np.zeros(n)
for est in rf.estimators_:
    oob_count[_generate_unsampled_indices(est.random_state, n, nb)] += 1
print(f'  500-tree forest: each tumor out of bag for {oob_count.mean():.1f} trees on average '
      f'(min {oob_count.min():.0f}, max {oob_count.max():.0f}); share {oob_count.mean() / 500:.3f}')

print('\n=== 2. Breast cancer: one tree, bagging, random forest ===')
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
print(f'training {len(ytr)}, test {len(yte)}')
tree = DecisionTreeClassifier(random_state=0).fit(Xtr, ytr)
tree_err = 1 - tree.score(Xte, yte)
print(f'single fully grown tree: test error {tree_err:.3f} ({int(round(tree_err * len(yte)))} of {len(yte)})')
Bs = list(range(5, 501, 5))
curves = {}
for label, mf in (('bagging', None), ('forest', 'sqrt')):
    model = RandomForestClassifier(n_estimators=5, max_features=mf, oob_score=True, warm_start=True, random_state=0)
    te, oob = [], []
    for B in Bs:
        model.set_params(n_estimators=B)
        model.fit(Xtr, ytr)
        te.append(1 - model.score(Xte, yte))
        oob.append(1 - model.oob_score_)
    curves[label] = {'test': te, 'oob': oob}
    print(f'  {label}: B=5 test {te[0]:.3f} OOB {oob[0]:.3f}; B=25 test {te[4]:.3f} OOB {oob[4]:.3f}; '
          f'B=100 test {te[19]:.3f} OOB {oob[19]:.3f}; B=500 test {te[-1]:.3f} ({int(round(te[-1] * len(yte)))} errors) '
          f'OOB {oob[-1]:.3f}')
out['curves'] = {'B': Bs, 'tree': tree_err, **curves}
skf = StratifiedKFold(10, shuffle=True, random_state=0)
cv_tree = cross_val_score(DecisionTreeClassifier(random_state=0), X, y, cv=skf).mean()
cv_bag = cross_val_score(RandomForestClassifier(500, max_features=None, random_state=0, n_jobs=-1), X, y, cv=skf).mean()
cv_rf = cross_val_score(RandomForestClassifier(500, max_features='sqrt', random_state=0, n_jobs=-1), X, y, cv=skf).mean()
print(f'10-fold CV accuracy on all 569: tree {cv_tree:.3f}, bagging {cv_bag:.3f}, random forest {cv_rf:.3f}')
rf_all = RandomForestClassifier(500, max_features='sqrt', oob_score=True, random_state=0, n_jobs=-1).fit(X, y)
print(f'random forest on all 569: OOB accuracy {rf_all.oob_score_:.3f}')
out['cv'] = {'tree': cv_tree, 'bag': cv_bag, 'rf': cv_rf, 'oob': rf_all.oob_score_}
depths = [e.get_depth() for e in rf_all.estimators_]
leaves = [e.get_n_leaves() for e in rf_all.estimators_]
print(f'trees in that forest: depth median {np.median(depths):.0f} (range {min(depths)} to {max(depths)}), '
      f'leaves median {np.median(leaves):.0f}')
roots = {}
for e in rf_all.estimators_:
    f0 = F[e.tree_.feature[0]]
    roots[f0] = roots.get(f0, 0) + 1
print(f'root inputs in the 500 trees: {len(roots)} distinct; most common {sorted(roots.items(), key=lambda kv: -kv[1])[:5]}')
bag_all = RandomForestClassifier(500, max_features=None, random_state=0, n_jobs=-1).fit(X, y)
broots = {}
for e in bag_all.estimators_:
    f0 = F[e.tree_.feature[0]]
    broots[f0] = broots.get(f0, 0) + 1
print(f'bagging, root inputs in the 500 trees: {len(broots)} distinct; {sorted(broots.items(), key=lambda kv: -kv[1])[:5]}')

print('\n=== 3. Inputs tried per split ===')
ms = [1, 2, 3, 5, 8, 12, 20, 30]
oob_m = []
for m in ms:
    errs = [1 - RandomForestClassifier(500, max_features=m, oob_score=True, random_state=s, n_jobs=-1).fit(X, y).oob_score_
            for s in (0, 1, 2)]
    oob_m.append(float(np.mean(errs)))
    print(f'  m = {m:2d}: OOB error {np.mean(errs):.4f} (seeds {[round(e, 4) for e in errs]})')
out['m_sweep'] = {'m': ms, 'oob': oob_m}

print('\n=== 4. Correlation and variance (Friedman #1) ===')


def friedman1(rng, m):
    Z = rng.uniform(0, 1, size=(m, 10))
    f = 10 * np.sin(np.pi * Z[:, 0] * Z[:, 1]) + 20 * (Z[:, 2] - 0.5) ** 2 + 10 * Z[:, 3] + 5 * Z[:, 4]
    return Z, f


rng = np.random.default_rng(2024)
Xt, ft = friedman1(rng, 500)
R, ntr, B = 200, 200, 100
mlist = [1, 2, 3, 5, 7, 10]
res = {m: {'t': [], 'avg': []} for m in mlist}
for r in range(R):
    Z, f = friedman1(rng, ntr)
    yz = f + rng.normal(0, 1, ntr)
    for m in mlist:
        model = RandomForestRegressor(n_estimators=B, max_features=m, random_state=r, n_jobs=-1).fit(Z, yz)
        P = np.array([e.predict(Xt) for e in model.estimators_])  # B x 500
        res[m]['t'].append(P[:20])  # 20 trees = 10 pairs, enough for the correlation
        res[m]['avg'].append(P.mean(axis=0))
rows = []
for m in mlist:
    Tp = np.array(res[m]['t'])  # R x 20 x 500
    A = np.array(res[m]['avg'])  # R x 500
    sig2 = Tp.var(axis=0, ddof=1).mean()  # variance over training sets, averaged over trees and points
    cov = np.mean([((Tp[:, 2 * k] - Tp[:, 2 * k].mean(0)) * (Tp[:, 2 * k + 1] - Tp[:, 2 * k + 1].mean(0))).sum(0) / (R - 1)
                   for k in range(10)], axis=0)  # per point
    var_pt = Tp.var(axis=0, ddof=1).mean(axis=0)
    rho_pt = cov / var_pt
    rho = float((cov.mean()) / var_pt.mean())
    pred = float((rho_pt * var_pt + (1 - rho_pt) * var_pt / B).mean())
    vf = float(A.var(axis=0, ddof=1).mean())
    bias2 = float(((A.mean(axis=0) - ft) ** 2).mean())
    tree_bias2 = float(((Tp.mean(axis=(0, 1)) - ft) ** 2).mean())
    mse = bias2 + vf + 1.0
    tree_mse = tree_bias2 + float(var_pt.mean()) + 1.0
    rows.append({'m': m, 'sigma2': float(sig2), 'rho': rho, 'var_forest': vf, 'var_pred': pred, 'floor': rho * float(sig2),
                 'bias2': bias2, 'mse': mse, 'tree_mse': tree_mse})
    print(f'  m = {m:2d}: tree variance {sig2:6.2f}, correlation {rho:.3f}, forest variance {vf:5.2f} '
          f'(predicted {pred:5.2f}; floor rho*sigma^2 {rho * sig2:5.2f}), squared bias {bias2:5.2f}, '
          f'expected test MSE {mse:5.2f} (one tree {tree_mse:5.2f})')
out['corr'] = rows
print(f'  variance of y in the test points: {ft.var() + 1:.2f} (signal {ft.var():.2f} + noise 1)')

print('\n=== 5. Variable importance ===')
rf_tr = RandomForestClassifier(500, max_features='sqrt', random_state=0, n_jobs=-1).fit(Xtr, ytr)
imp = rf_tr.feature_importances_
order = np.argsort(imp)[::-1]
print('  mean decrease in Gini impurity (training data), top 8:')
for k in order[:8]:
    print(f'    {F[k]:24s} {imp[k]:.3f}')
pi = permutation_importance(rf_tr, Xte, yte, n_repeats=10, random_state=0)
po = np.argsort(pi.importances_mean)[::-1]
print('  permutation importance on the test split (drop in accuracy), top 8:')
for k in po[:8]:
    print(f'    {F[k]:24s} {pi.importances_mean[k]:.4f} (sd {pi.importances_std[k]:.4f})')
for nm in ('worst texture', 'worst perimeter'):
    k = F.index(nm)
    print(f'  {nm}: Gini importance {imp[k]:.4f} (rank {int((imp > imp[k]).sum()) + 1} of 30), '
          f'permutation {pi.importances_mean[k]:.4f} (rank {int((pi.importances_mean > pi.importances_mean[k]).sum()) + 1})')
out['imp'] = {'names': F, 'gini': imp.tolist(), 'perm': pi.importances_mean.tolist(), 'perm_sd': pi.importances_std.tolist()}

print('\n=== 6. Regression on the diabetes data ===')
Xd, yd, _ = diabetes()
kf = KFold(10, shuffle=True, random_state=0)
reg = {}
for m in (10, 3, 1):
    est = RandomForestRegressor(500, max_features=m, random_state=0, n_jobs=-1)
    cv = cross_val_score(est, Xd, yd, cv=kf, scoring='r2').mean()
    oob = RandomForestRegressor(500, max_features=m, oob_score=True, random_state=0, n_jobs=-1).fit(Xd, yd).oob_score_
    reg[m] = (cv, oob)
    print(f'  m = {m:2d}: 10-fold CV R^2 {cv:.3f}, OOB R^2 {oob:.3f}')
out['diab'] = {str(k): v for k, v in reg.items()}

save('random-forests', out)

# ---- Review pass (Nov 2026) ----
print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402


def rhu(x, d):
    """Round half up from the exact value of x (a Fraction or a float) to d decimals."""
    q = Decimal(1).scaleb(-d)
    if isinstance(x, Fraction):
        return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP))
    return float(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


# Numbers already on the page
assert rhu(Fraction(9, 10) ** 10, 4) == 0.3487 and rhu(Fraction(568, 569) ** 569, 4) == 0.3676
assert rhu(float(oob_count.mean()), 1) == 183.5 and (oob_count.min(), oob_count.max()) == (149, 224)
assert rhu(float(cv_tree), 3) == 0.923 and rhu(float(cv_bag), 3) == 0.961 and rhu(float(cv_rf), 3) == 0.961
assert len(roots) == 19 and roots['worst perimeter'] == 72 and len(broots) == 5 and broots['worst perimeter'] == 207
R_ = {r['m']: r for r in rows}
assert [rhu(R_[m]['var_pred'], 2) for m in mlist] == [0.66, 0.75, 0.76, 0.98, 1.15, 1.35]
assert [rhu(R_[m]['mse'], 2) for m in mlist] == [10.59, 7.79, 6.70, 6.03, 5.98, 6.10]

# Problem 1: how many trees vote out of bag for a case. Each tree leaves a case out independently with
# probability q = (1 - 1/n)^n, so the count is Binomial(B, q).
print('-- Problem 1: out-of-bag counts --')
q569 = (1 - 1 / 569) ** 569
mean_b, sd_b = 500 * q569, np.sqrt(500 * q569 * (1 - q569))
print(f'all 569 tumors, B = 500: expected {mean_b:.2f} out-of-bag trees per tumor (sd {sd_b:.2f}); '
      f'observed mean {oob_count.mean():.2f}, range {oob_count.min():.0f} to {oob_count.max():.0f}, '
      f'sd {oob_count.std(ddof=1):.2f}; z of the extremes {(oob_count.min() - mean_b) / sd_b:.2f}, '
      f'{(oob_count.max() - mean_b) / sd_b:.2f}')
assert rhu(mean_b, 1) == 183.8 and rhu(sd_b, 1) == 10.8 and rhu(q569, 4) == 0.3676
assert rhu(float((mean_b - oob_count.min()) / sd_b), 1) == 3.2 and rhu(float((oob_count.max() - mean_b) / sd_b), 1) == 3.7
assert rhu(float(oob_count.std(ddof=1)), 1) == 9.9
q398 = (1 - 1 / 398) ** 398
for Bq in (5, 10, 25):
    print(f'  training set of 398, B = {Bq}: P(no out-of-bag tree) = (1 - q)^B = {(1 - q398) ** Bq:.4f}, '
          f'expected {398 * (1 - q398) ** Bq:.1f} tumors without an OOB prediction')
m5 = RandomForestClassifier(n_estimators=5, max_features='sqrt', oob_score=True, random_state=0).fit(Xtr, ytr)
cnt5 = np.zeros(len(ytr))
for est in m5.estimators_:
    cnt5[_generate_unsampled_indices(est.random_state, len(ytr), _get_n_samples_bootstrap(len(ytr), None))] += 1
none5 = int((cnt5 == 0).sum())
one2 = int(((cnt5 >= 1) & (cnt5 <= 2)).sum())
print(f'  the 5-tree forest of the figure: {none5} training tumors have no out-of-bag tree, {one2} have one or two')
assert rhu(1 / (1 - q398) ** 25, -3) == 94000
assert rhu((1 - q398) ** 5, 4) == 0.1013 and none5 == 36 and one2 == 262
assert abs((1 - m5.oob_score_) - curves['forest']['oob'][0]) < 1e-12 and rhu(1 - m5.oob_score_, 3) == 0.126
# scikit-learn 1.6.1 gives a case with no out-of-bag tree an all-zero vote, which predicts the first class
# (malignant); those cases are scored all the same
od = m5.oob_decision_function_
unscored = cnt5 == 0
wrong_unscored = int((ytr[unscored] != 0).sum())
scored_err = float((od[~unscored].argmax(1) != ytr[~unscored]).mean())
tot_err = int((od.argmax(1) != ytr).sum())
print(f'  B = 5: OOB error {1 - m5.oob_score_:.3f} = {tot_err} of {len(ytr)}; the {none5} unscored tumors are all called '
      f'malignant and {wrong_unscored} of them are benign; error on the {int((~unscored).sum())} scored tumors '
      f'{scored_err:.3f}')
assert tot_err == round((1 - m5.oob_score_) * len(ytr)) == 50 and wrong_unscored == 22
assert rhu(scored_err, 3) == 0.077 and int((~unscored).sum()) == 362 and rhu(float(curves['forest']['test'][0]), 3) == 0.058
P1x = {'wrong_unscored': wrong_unscored, 'scored_err': scored_err, 'tot_err': tot_err}
P1 = {'none5': none5, 'one2': one2}

# Problem 2: how many trees are enough? The resampling part (1 - rho) sigma^2 / B is at most a share r
# of the floor rho sigma^2 when B >= (1 - rho) / (r rho).
print('-- Problem 2: trees needed to bring the forest within 5% of its floor --')
need = {}
for m in mlist:
    rho_, s2 = R_[m]['rho'], R_[m]['sigma2']
    need[m] = (1 - rho_) / (0.05 * rho_)
    part100 = (1 - rho_) * s2 / 100
    print(f'  m = {m:2d}: rho {rho_:.4f}, resampling part at B = 100: {part100:.3f} ({part100 / (rho_ * s2):.2f} of the floor); '
          f'B for 5%: {need[m]:.0f}')
assert rhu(need[1], 0) == 873 and rhu(need[10], 0) == 153
assert rhu((1 - R_[1]['rho']) * R_[1]['sigma2'] / 100 / (R_[1]['rho'] * R_[1]['sigma2']), 2) == 0.44
# with infinitely many trees the forest variance is the floor; the squared bias is unchanged, since the
# expected forest prediction is the expected tree prediction
inf_mse = {m: R_[m]['bias2'] + R_[m]['floor'] + 1.0 for m in mlist}
print(f'  expected test MSE with infinitely many trees: {[(m, round(v, 2)) for m, v in inf_mse.items()]}')
assert [rhu(inf_mse[m], 2) for m in mlist] == [10.34, 7.62, 6.52, 5.93, 5.91, 6.03]
P2 = need

# Problem 3: permuting the three size measurements together
print('-- Problem 3: grouped permutation importance --')
base = rf_tr.score(Xte, yte)
groups = {'worst radius': ['worst radius'], 'worst perimeter': ['worst perimeter'], 'worst area': ['worst area'],
          'all three': ['worst radius', 'worst perimeter', 'worst area']}
grp = {}
for gname, cols in groups.items():
    idx = [F.index(c) for c in cols]
    rs = np.random.default_rng(0)
    drops = []
    for _ in range(10):
        Xp = Xte.copy()
        perm = rs.permutation(len(yte))
        Xp[:, idx] = Xte[perm][:, idx]   # one permutation of the rows for every column of the group
        drops.append(base - rf_tr.score(Xp, yte))
    grp[gname] = (float(np.mean(drops)), float(np.std(drops)))
    print(f'  {gname:16s}: drop in test accuracy {np.mean(drops):.4f} (sd {np.std(drops):.4f})')
assert rhu(grp['all three'][0], 3) == 0.175 and max(grp[k][0] for k in grp if k != 'all three') < 0.025
P3 = grp
