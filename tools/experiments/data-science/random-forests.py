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
   prediction and the correlation between two trees' predictions (over training sets and the forests'
   own randomness), estimated from all 100 trees of every forest; the variance of the forest's average;
   the check of rho sigma^2 + (1 - rho) sigma^2 / B on forests of the first 10 trees; the squared bias,
   and the test MSE.
5. Variable importance on breast cancer: mean decrease in Gini impurity, and permutation importance
   on the 30% test split (10 repeats, random_state=0).
6. Regression on the diabetes data: 10-fold CV R squared (KFold shuffled, random_state=0, the folds
   of multiple-linear-regression.py) for random forests with m = 10 (bagging), m = 3 and m = 1, and
   their out-of-bag R squared.
Writes data/random-forests.json for tools/figures/random-forests.py.

Run with the system Python and scikit-learn 1.6.1, which produced the article's numbers:
    python tools/experiments/data-science/random-forests.py   (takes a few minutes)
The repository .venv has scikit-learn 1.5.2, whose forests differ slightly; some rounded values change
and the review asserts fail there.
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
res = {m: {'t': [], 'avg': [], 'w': []} for m in mlist}
for r in range(R):
    Z, f = friedman1(rng, ntr)
    yz = f + rng.normal(0, 1, ntr)
    for m in mlist:
        model = RandomForestRegressor(n_estimators=B, max_features=m, random_state=r, n_jobs=-1).fit(Z, yz)
        P = np.array([e.predict(Xt) for e in model.estimators_])  # B x 500
        res[m]['t'].append(P[:10])                   # the first 10 trees, for the check at B = 10
        res[m]['avg'].append(P.mean(axis=0))
        res[m]['w'].append(P.var(axis=0, ddof=1))  # spread of the 100 trees within this training set
# Estimates from all 100 trees of every forest (review pass, Nov 2026; the first version used 10 pairs of trees):
#   W(x)       = mean over training sets of the within-forest variance   (estimates E[Var(T | Z)])
#   Var_Z(A)   = variance over training sets of the 100-tree average     (the measured forest variance)
#   C(x)       = Var_Z(A) - W / B                                         (estimates Cov(T_b, T_b') = Var_Z E[T | Z])
#   sigma^2(x) = C + W,  rho = mean C / mean sigma^2,  floor = mean C.
# With these estimates rho sigma^2 + (1 - rho) sigma^2 / B equals the measured variance at B = 100 by construction,
# so the formula is checked instead at B = 10, on the average of each forest's first 10 trees.
rows = []
for m in mlist:
    T10 = np.array(res[m]['t'])  # R x 10 x 500
    A = np.array(res[m]['avg'])  # R x 500
    W = np.array(res[m]['w']).mean(axis=0)
    VA = A.var(axis=0, ddof=1)
    Cv = VA - W / B
    s2_pt = Cv + W
    sig2 = float(s2_pt.mean())
    rho = float(Cv.mean() / s2_pt.mean())
    vf = float(VA.mean())
    var10 = float(T10.mean(axis=1).var(axis=0, ddof=1).mean())
    pred10 = float((Cv + W / 10).mean())
    bias2 = float(((A.mean(axis=0) - ft) ** 2).mean())
    mse = bias2 + vf + 1.0
    tree_mse = bias2 + sig2 + 1.0  # a single tree has the forest's expected prediction, so the same bias
    rows.append({'m': m, 'sigma2': sig2, 'rho': rho, 'var_forest': vf, 'var10': var10, 'pred10': pred10,
                 'floor': float(Cv.mean()), 'bias2': bias2, 'mse': mse, 'tree_mse': tree_mse})
    print(f'  m = {m:2d}: tree variance {sig2:6.2f}, correlation {rho:.4f}, floor rho*sigma^2 {Cv.mean():5.3f}, '
          f'forest variance {vf:5.3f}; 10-tree forests: measured {var10:5.3f}, formula {pred10:5.3f}; '
          f'squared bias {bias2:5.2f}, expected test MSE {mse:5.2f} (one tree {tree_mse:5.2f})')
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
import math  # noqa: E402
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402

import sklearn  # noqa: E402

assert sklearn.__version__ == '1.6.1', 'run with the system Python (scikit-learn 1.6.1); see the docstring'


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
assert [rhu(R_[m]['mse'], 2) for m in mlist] == [10.59, 7.79, 6.70, 6.03, 5.98, 6.10]
assert [rhu(R_[m]['bias2'], 2) for m in mlist] == [8.88, 6.04, 4.91, 4.07, 3.86, 3.78]
assert [rhu(R_[m]['var_forest'], 2) for m in mlist] == [0.70, 0.75, 0.80, 0.96, 1.12, 1.32]
print('table (all 100 trees per forest): m, sigma^2, rho, floor, forest variance, 10-tree measured, 10-tree formula, '
      'one-tree MSE')
for m in mlist:
    r = R_[m]
    print(f'  {m:2d}  {r["sigma2"]:.2f}  {r["rho"]:.3f}  {r["floor"]:.2f}  {r["var_forest"]:.2f}  {r["var10"]:.2f}  '
          f'{r["pred10"]:.2f}  {r["tree_mse"]:.2f}')

assert [rhu(R_[m]['sigma2'], 2) for m in mlist] == [20.50, 17.39, 15.33, 12.81, 11.62, 10.86]
assert [rhu(R_[m]['rho'], 3) for m in mlist] == [0.025, 0.034, 0.042, 0.066, 0.087, 0.112]
assert [rhu(R_[m]['floor'], 2) for m in mlist] == [0.50, 0.58, 0.65, 0.84, 1.01, 1.22]
assert [rhu(R_[m]['var10'], 2) for m in mlist] == [2.51, 2.26, 2.10, 2.06, 2.07, 2.22]
assert [rhu(R_[m]['pred10'], 2) for m in mlist] == [2.50, 2.26, 2.12, 2.04, 2.07, 2.18]
assert max(abs(R_[m]['var10'] - R_[m]['pred10']) for m in mlist) < 0.04
assert rhu(R_[10]['tree_mse'], 2) == 15.64 and rhu(R_[1]['tree_mse'], 2) == 30.38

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
# the spread across tumors depends on the forest's seed: the same count for forest seeds 0 to 39 (trees of
# depth 1 suffice, since the bootstrap samples depend only on the seeds)
spreads = []
for sd_seed in range(40):
    fr = RandomForestClassifier(n_estimators=500, max_depth=1, random_state=sd_seed, n_jobs=-1).fit(X, y)
    cc = np.zeros(n)
    for est in fr.estimators_:
        cc[_generate_unsampled_indices(est.random_state, n, nb)] += 1
    spreads.append(float(cc.std(ddof=1)))
    if sd_seed == 0:
        assert (cc == oob_count).all()  # seed 0 is the article's forest
spreads = np.array(spreads)
# the covariance of two tumors' indicators in one tree, and its effect on the expected spread
cov_pair = (1 - 2 / 569) ** 569 - (1 - 1 / 569) ** (2 * 569)
print(f'  spread across tumors, forest seeds 0 to 39: min {spreads.min():.2f}, median {np.median(spreads):.2f}, '
      f'max {spreads.max():.2f}; covariance per pair of tumors over 500 trees {500 * cov_pair:.3f}')
assert rhu(float(spreads.min()), 1) == 9.9 and rhu(float(np.median(spreads)), 1) == 10.8
assert rhu(float(spreads.max()), 1) == 11.5 and spreads.argmin() == 0 and rhu(500 * cov_pair, 2) == -0.12
P1s = {'min': float(spreads.min()), 'med': float(np.median(spreads)), 'max': float(spreads.max()), 'cov': 500 * cov_pair}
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
assert rhu((1 - q398) ** 5, 4) == 0.1013 and rhu(398 * (1 - q398) ** 5, 0) == 40 and none5 == 36 and one2 == 262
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

# Problem 2: how many trees are enough? The resampling part (1 - rho) sigma^2 / B is at most a share r
# of the floor rho sigma^2 when B >= (1 - rho) / (r rho); B is a whole number, so take the ceiling.
print('-- Problem 2: trees needed to bring the forest within 5% of its floor --')
need = {}
for m in mlist:
    rho_, s2 = R_[m]['rho'], R_[m]['sigma2']
    need[m] = math.ceil((1 - rho_) / (0.05 * rho_))
    part100 = (1 - rho_) * s2 / 100
    print(f'  m = {m:2d}: rho {rho_:.4f}, resampling part at B = 100: {part100:.3f} ({part100 / (rho_ * s2):.2f} of the '
          f'floor {rho_ * s2:.3f}); smallest B for 5%: {need[m]} ((1 - rho)/(0.05 rho) = {(1 - rho_) / (0.05 * rho_):.2f})')
# with infinitely many trees the forest variance is the floor; the squared bias is unchanged, since the
# expected forest prediction is the expected tree prediction
inf_mse = {m: R_[m]['bias2'] + R_[m]['floor'] + 1.0 for m in mlist}
print(f'  expected test MSE with infinitely many trees: {[(m, round(v, 2)) for m, v in inf_mse.items()]}')
# a bootstrap over the 200 training sets (shared by all m) for the difference between m = 5 and m = 7
brs = np.random.default_rng(11)
A5, A7 = np.array(res[5]['avg']), np.array(res[7]['avg'])
W5, W7 = np.array(res[5]['w']), np.array(res[7]['w'])


def inf_err(Ab, Wb):
    return float(((Ab.mean(0) - ft) ** 2).mean() + (Ab.var(0, ddof=1) - Wb.mean(0) / B).mean() + 1.0)


diffs = []
for _ in range(500):
    ii = brs.integers(0, R, R)
    diffs.append(inf_err(A5[ii], W5[ii]) - inf_err(A7[ii], W7[ii]))
diffs = np.array(diffs)
d57 = inf_mse[5] - inf_mse[7]
print(f'  m = 5 minus m = 7, infinitely many trees: {d57:.3f}, bootstrap standard error {diffs.std(ddof=1):.3f}')
assert need[1] == 792 and need[10] == 158
assert rhu((1 - R_[1]['rho']) * R_[1]['sigma2'] / 100, 3) == 0.200 and rhu(R_[1]['floor'], 2) == 0.50
assert rhu((1 - R_[1]['rho']) / (100 * R_[1]['rho']), 2) == 0.40 and rhu((1 - R_[10]['rho']) / (100 * R_[10]['rho']), 2) == 0.08
assert [rhu(inf_mse[m], 2) for m in mlist] == [10.39, 7.62, 6.56, 5.91, 5.88, 6.00]
assert rhu(100 * d57 / inf_mse[7], 1) == 0.6 and rhu(d57, 3) == 0.035 and rhu(float(diffs.std(ddof=1)), 3) == 0.014
P2 = {'need': need, 'inf': inf_mse, 'd57': d57, 'se57': float(diffs.std(ddof=1))}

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
assert [rhu(grp[k][0], 4) for k in ('worst radius', 'worst perimeter', 'worst area', 'all three')] == \
    [0.0234, 0.0146, 0.0211, 0.1749]
assert rhu(grp['all three'][0] / grp['worst radius'][0], 1) == 7.5
P3 = grp

# ---- Comparisons (Ensembles rewrite, Dec 2026) ----
# The family of tests, declared before any was computed: every comparison the article states.
#   A1, A2  10-fold CV on the 569 tumors: forest against one tree, forest against bagging (exact McNemar; unit: the
#           tumor; tumors in one fold share a fitted model, so they are not fully independent)
#   B1, B2  the 171 held-out tumors: forest against bagging, forest against one tree (exact McNemar; unit: the tumor)
#   C1-C3   Friedman #1, B = 100: m = 7 against m = 10, 5 and 1 (paired t-test over the 200 training sets; unit: the
#           training set; per-set error = mean over the test points of (forest - truth)^2, plus the noise variance 1)
#   D1      Friedman #1, infinitely many trees: m = 5 minus m = 7 (normal approximation from the bootstrap standard
#           error of Problem 2; unit: the training set)
#   E1, E2  diabetes, the same 10 folds: forest m = 3 against linear regression and against bagging m = 10 (paired
#           t-test on per-patient squared errors; unit: the patient; patients in one fold share a fitted model)
# Holm's correction over the ten.
print('-- Comparisons (Dec 2026) --')
from scipy.stats import binomtest, norm, ttest_rel  # noqa: E402
from sklearn.linear_model import LinearRegression  # noqa: E402
from sklearn.model_selection import cross_val_predict  # noqa: E402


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


fam = {}
# A: cross-validated predictions on the same folds as the accuracies above
cv_right = {}
for lab, est in (('tree', DecisionTreeClassifier(random_state=0)),
                 ('bag', RandomForestClassifier(500, max_features=None, random_state=0, n_jobs=-1)),
                 ('rf', RandomForestClassifier(500, max_features='sqrt', random_state=0, n_jobs=-1))):
    cv_right[lab] = cross_val_predict(est, X, y, cv=skf) == y
    print(f'  CV pooled: {lab} right on {int(cv_right[lab].sum())} of {n} ({cv_right[lab].mean():.4f})')
for key, other in (('A1 forest v tree (CV)', 'tree'), ('A2 forest v bagging (CV)', 'bag')):
    a_, b_, p_ = mcnemar_exact(cv_right['rf'], cv_right[other])
    fam[key] = p_
    print(f'  {key}: forest only {a_}, {other} only {b_}, exact McNemar p {p_:.4g}')
# B: the held-out tumors
te_right = {'tree': tree.predict(Xte) == yte,
            'bag': RandomForestClassifier(500, max_features=None, random_state=0).fit(Xtr, ytr).predict(Xte) == yte,
            'rf': rf_tr.predict(Xte) == yte}
print(f'  test errors: tree {int((~te_right["tree"]).sum())}, bagging {int((~te_right["bag"]).sum())}, '
      f'forest {int((~te_right["rf"]).sum())} of {len(yte)}')
assert [int((~te_right[k]).sum()) for k in ('tree', 'bag', 'rf')] == [16, 12, 8]
for key, other in (('B1 forest v bagging (test)', 'bag'), ('B2 forest v tree (test)', 'tree')):
    a_, b_, p_ = mcnemar_exact(te_right['rf'], te_right[other])
    fam[key] = p_
    print(f'  {key}: forest only {a_}, {other} only {b_}, exact McNemar p {p_:.4g}')
# C: per-training-set errors on Friedman #1
err_r = {m: ((np.array(res[m]['avg']) - ft) ** 2).mean(axis=1) + 1.0 for m in mlist}
for m in mlist:
    print(f'  Friedman m = {m:2d}: per-set error mean {err_r[m].mean():.3f}, median {np.median(err_r[m]):.3f}, '
          f'IQR {np.percentile(err_r[m], 25):.3f} to {np.percentile(err_r[m], 75):.3f}')
for key, mo in (('C1 m7 v m10', 10), ('C2 m7 v m5', 5), ('C3 m7 v m1', 1)):
    d_ = err_r[7] - err_r[mo]
    t_ = ttest_rel(err_r[7], err_r[mo])
    fam[key] = float(t_.pvalue)
    print(f'  {key}: mean difference {d_.mean():.4f} (sd {d_.std(ddof=1):.4f}), m = 7 lower on {int((d_ < 0).sum())} '
          f'of {R} sets; paired t {t_.statistic:.3f}, p {t_.pvalue:.4g}')
# D: the infinite-forest difference of Problem 2
z57 = d57 / float(diffs.std(ddof=1))
fam['D1 m5 v m7 (infinite trees)'] = float(2 * norm.sf(abs(z57)))
print(f'  D1 m5 v m7 (infinite trees): z {z57:.3f}, p {2 * norm.sf(abs(z57)):.4g}')
# E: per-patient squared errors on the diabetes folds
pr = {'rf3': cross_val_predict(RandomForestRegressor(500, max_features=3, random_state=0, n_jobs=-1), Xd, yd, cv=kf),
      'bag': cross_val_predict(RandomForestRegressor(500, max_features=10, random_state=0, n_jobs=-1), Xd, yd, cv=kf),
      'lr': cross_val_predict(LinearRegression(), Xd, yd, cv=kf)}
cv_lr = cross_val_score(LinearRegression(), Xd, yd, cv=kf, scoring='r2').mean()
print(f'  diabetes, linear regression 10-fold CV R^2 {cv_lr:.3f}')
assert rhu(float(cv_lr), 3) == 0.484
se_ = {k: (yd - v) ** 2 for k, v in pr.items()}
for k in se_:
    print(f'  diabetes {k}: pooled MSE {se_[k].mean():.1f}')
for key, other in (('E1 forest m3 v linear', 'lr'), ('E2 forest m3 v bagging', 'bag')):
    d_ = se_['rf3'] - se_[other]
    t_ = ttest_rel(se_['rf3'], se_[other])
    fam[key] = float(t_.pvalue)
    print(f'  {key}: mean difference in squared error {d_.mean():.1f} (sd {d_.std(ddof=1):.1f}); paired t '
          f'{t_.statistic:.3f}, p {t_.pvalue:.4g}')
assert len(fam) == 10
adj = holm(np.array(list(fam.values())))
print('  family of ten, Holm-adjusted:')
for (k, p_), a_ in zip(fam.items(), adj):
    print(f'    {k:32s} p {p_:.4g}  Holm {a_:.4g}')
FAM = {'p': fam, 'holm': dict(zip(fam, adj.tolist()))}
# the error-vs-trees figure: ranges of test and out-of-bag error from 100 trees on (curves above)
i100 = Bs.index(100)
for lab in ('bagging', 'forest'):
    te_, oo_ = np.array(curves[lab]['test'][i100:]), np.array(curves[lab]['oob'][i100:])
    print(f'  figure, {lab}, B = 100 to 500: test {te_.min():.3f} to {te_.max():.3f} '
          f'({int(round(te_.min() * len(yte)))} to {int(round(te_.max() * len(yte)))} errors); '
          f'out-of-bag {oo_.min():.3f} to {oo_.max():.3f}; out-of-bag below test at every B: {bool((oo_ < te_).all())}')
    assert bool((oo_ < te_).all())
cb, cf = curves['bagging'], curves['forest']
assert [rhu(float(min(cb['test'][i100:])), 3), rhu(float(max(cb['test'][i100:])), 3)] == [0.070, 0.076]
assert [rhu(float(min(cb['oob'][i100:])), 3), rhu(float(max(cb['oob'][i100:])), 3)] == [0.038, 0.048]
assert [rhu(float(min(cf['test'][i100:])), 3), rhu(float(max(cf['test'][i100:])), 3)] == [0.047, 0.053]
assert [rhu(float(min(cf['oob'][i100:])), 3), rhu(float(max(cf['oob'][i100:])), 3)] == [0.028, 0.038]
assert [rhu(cb['test'][-1], 3), rhu(cb['oob'][-1], 3), rhu(cf['test'][-1], 3), rhu(cf['oob'][-1], 3)] == \
    [0.070, 0.040, 0.047, 0.035]
# the comparisons as the article prints them
assert [int(cv_right[k].sum()) for k in ('tree', 'bag', 'rf')] == [525, 547, 547]
assert mcnemar_exact(cv_right['rf'], cv_right['tree'])[:2] == (30, 8) and rhu(fam['A1 forest v tree (CV)'], 4) == 0.0005
assert mcnemar_exact(cv_right['rf'], cv_right['bag'])[:2] == (5, 5) and fam['A2 forest v bagging (CV)'] == 1.0
assert mcnemar_exact(te_right['rf'], te_right['bag'])[:2] == (5, 1) and rhu(fam['B1 forest v bagging (test)'], 2) == 0.22
assert mcnemar_exact(te_right['rf'], te_right['tree'])[:2] == (10, 2) and rhu(fam['B2 forest v tree (test)'], 3) == 0.039
d710, d75 = err_r[10] - err_r[7], err_r[5] - err_r[7]
assert rhu(float(d710.mean()), 2) == 0.11 and int((d710 > 0).sum()) == 144 and fam['C1 m7 v m10'] < 1e-12
assert rhu(float(d75.mean()), 2) == 0.05 and int((d75 > 0).sum()) == 117 and rhu(fam['C2 m7 v m5'], 4) == 0.0005
assert int((err_r[1] - err_r[7] > 0).sum()) == 200 and fam['C3 m7 v m1'] < 1e-100
assert [rhu(float(np.median(err_r[m])), 2) for m in (5, 7, 10)] == [6.00, 5.99, 6.08]
assert [rhu(float(np.percentile(err_r[m], q)), 2) for m in (5, 7, 10) for q in (25, 75)] == \
    [5.69, 6.29, 5.64, 6.25, 5.74, 6.45]
assert rhu(z57, 2) == 2.45 and rhu(fam['D1 m5 v m7 (infinite trees)'], 3) == 0.014
assert rhu(float((se_['rf3'] - se_['lr']).mean()), 0) == 249 and rhu(fam['E1 forest m3 v linear'], 3) == 0.040
assert rhu(float((se_['rf3'] - se_['bag']).mean()), 0) == -143 and rhu(fam['E2 forest m3 v bagging'], 3) == 0.011
H = FAM['holm']
assert rhu(H['A1 forest v tree (CV)'], 4) == 0.0038 and rhu(H['C2 m7 v m5'], 4) == 0.0038
assert H['C1 m7 v m10'] < 0.001 and H['C3 m7 v m1'] < 0.001 and H['A2 forest v bagging (CV)'] == 1.0
assert [rhu(H[k], 2) for k in ('B1 forest v bagging (test)', 'B2 forest v tree (test)', 'D1 m5 v m7 (infinite trees)',
                               'E1 forest m3 v linear', 'E2 forest m3 v bagging')] == [0.44, 0.15, 0.07, 0.15, 0.07]
assert sorted(k for k, v in H.items() if v < 0.05) == ['A1 forest v tree (CV)', 'C1 m7 v m10', 'C2 m7 v m5', 'C3 m7 v m1']
# other numbers the article prints from this script
assert rhu(float(np.median(depths)), 0) == 8 and (min(depths), max(depths)) == (5, 11) and rhu(float(np.median(leaves)), 0) == 21
assert rhu(float(rf_all.oob_score_), 3) == 0.965 and rhu(1 - float(rf_all.oob_score_), 3) == 0.035
assert [rhu(reg[m][0], 3) for m in (10, 3, 1)] == [0.419, 0.443, 0.435]
assert [rhu(reg[m][1], 3) for m in (10, 3, 1)] == [0.425, 0.453, 0.445]
assert rhu(min(oob_m), 3) == 0.034 and rhu(max(oob_m), 3) == 0.041
assert sorted(roots.values(), reverse=True)[:5] == [72, 62, 59, 58, 55]
assert sorted(broots.values(), reverse=True) == [207, 132, 63, 50, 48]
assert rhu(float(oob_count.mean() / 500), 3) == 0.367 and rhu(tree_err, 3) == 0.094
gi, pm = dict(zip(F, imp)), dict(zip(F, pi.importances_mean))
assert rhu(gi['worst perimeter'], 3) == 0.151 and rhu(pm['worst radius'], 4) == 0.0205
assert rhu(pm['worst texture'], 4) == 0.0164 and rhu(pm['worst perimeter'], 4) == 0.0117
assert [F[k] for k in order[:5]] == ['worst perimeter', 'worst radius', 'worst concave points', 'worst area',
                                     'mean concave points']
assert [F[k] for k in po[:5]] == ['worst radius', 'worst area', 'worst concave points', 'worst texture', 'worst perimeter']
assert int((imp > gi['worst texture']).sum()) + 1 == 13
# fix round: the shuffle standard deviations the article prints
ps_ = dict(zip(F, pi.importances_std))
assert rhu(ps_['worst radius'], 4) == 0.0047
assert [rhu(float(pi.importances_std[k]), 4) for k in po[:4]] == [0.0047, 0.0061, 0.0092, 0.0044]
assert rhu(float(min(pi.importances_std[k] for k in po[:4])), 4) == 0.0044
assert rhu(float(max(pi.importances_std[k] for k in po[:4])), 4) == 0.0092
print('Comparisons and article checks passed.')
