"""Numbers for the Library article regression-trees.

Data: the diabetes study (Efron et al., 2004; scikit-learn's load_diabetes, original units), and a
seeded synthetic "checkerboard" data set for the greedy-stopping example.

1. Eight patients by hand: every midpoint threshold on BMI and on S5 with the two region means and
   RSS, the reduction in RSS, and the identity reduction = nL nR / n (meanL - meanR)^2. The best
   root split, then the best split of each child, giving a depth-2 tree on the eight patients.
2. All 442 patients: the best root threshold for each of the ten inputs, and the depth-2 tree
   (scikit-learn, checked against the scan) with leaf counts, means and RSS, and R squared.
3. Progression on BMI alone: trees of depth 1 to 4 (R squared), against the straight line.
4. Weakest-link pruning by hand on the depth-2 tree: R(t), R(T_t), g(t) and the pruning sequence;
   checked against scikit-learn's cost_complexity_pruning_path (whose alpha is per observation).
5. Cost-complexity pruning chosen by cross-validation: a large tree (min_samples_leaf=5) on all 442,
   its pruning path, and 10-fold CV (KFold shuffled, random_state=0, the folds of
   multiple-linear-regression.py) over the path's alphas: training and CV MSE by tree size.
6. Honest 10-fold CV R squared (same folds): inside each training fold a large tree is grown, its own
   pruning path computed and alpha chosen from it by an inner 5-fold CV; against a depth-2 tree, the large and fully grown trees, and linear regression.
7. Greedy short-sightedness: a seeded checkerboard, y = 10 + 5 sign(x1 x2) + N(0, 1), where the best
   first split removes almost nothing; trees of depth 1 to 6, and a large tree pruned by CV, scored
   on 2,000 fresh test points.
Writes data/regression-trees.json for tools/figures/regression-trees.py.

Run: python tools/experiments/data-science/regression-trees.py
"""
import os
import sys

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin, ClassifierMixin, clone
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, GridSearchCV, cross_val_score
from sklearn.tree import DecisionTreeRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

X, y, names = diabetes()
NAMES = ['age', 'sex', 'BMI', 'BP', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6']
n = len(y)
out = {}


def rss(v):
    v = np.asarray(v, float)
    return float(((v - v.mean()) ** 2).sum()) if len(v) else 0.0


def scan(x, yy):
    """All midpoint thresholds of x: list of (threshold, nL, nR, meanL, meanR, rssL, rssR, total)."""
    xs = np.unique(x)
    rows = []
    for a, b in zip(xs[:-1], xs[1:]):
        s = (a + b) / 2
        L, R = yy[x <= s], yy[x > s]
        rows.append((s, len(L), len(R), L.mean(), R.mean(), rss(L), rss(R), rss(L) + rss(R)))
    return rows


class PruneByCV(BaseEstimator):
    """Algorithm 8.1 of James et al. (2021) as one estimator: grow a large tree on the data it is given, compute
    THAT tree's cost-complexity pruning path, choose alpha from the path by an inner cross-validation, and refit.
    Used inside an outer cross-validation, every step is repeated within each outer training fold (review pass,
    Nov 2026; the first version took the candidate alphas from the full-data path)."""

    def __init__(self, base=None, inner=None, scoring='mse'):
        self.base, self.inner, self.scoring = base, inner, scoring

    def fit(self, X, y):
        alphas = clone(self.base).cost_complexity_pruning_path(X, y).ccp_alphas[:-1]
        best, best_a = -np.inf, None
        for a in alphas:
            sc = []
            for tr, te in self.inner.split(X, y):
                pr = clone(self.base).set_params(ccp_alpha=a).fit(X[tr], y[tr]).predict(X[te])
                sc.append(-((pr - y[te]) ** 2).mean() if self.scoring == 'mse' else (pr == y[te]).mean())
            s_ = float(np.mean(sc))
            if s_ > best:  # the first of tied alphas, as GridSearchCV does
                best, best_a = s_, a
        self.alpha_ = best_a
        self.tree_model_ = clone(self.base).set_params(ccp_alpha=best_a).fit(X, y)
        return self

    def predict(self, X):
        return self.tree_model_.predict(X)


class PruneByCVRegressor(RegressorMixin, PruneByCV):
    pass


class PruneByCVClassifier(ClassifierMixin, PruneByCV):
    pass


print('=== 1. Eight patients by hand ===')
idx = np.arange(8)
bmi, s5, yy = X[idx, 2], X[idx, 8], y[idx]
print('patient  BMI   S5      y')
for i in idx:
    print(f'  {i + 1}  {bmi[i]:5.1f}  {s5[i]:.4f}  {yy[i]:.0f}')
r0 = rss(yy)
print(f'mean {yy.mean():.3f}, RSS at the root {r0:.3f}')
hand = {'bmi': bmi.tolist(), 's5': s5.tolist(), 'y': yy.tolist(), 'root_rss': r0, 'scans': {}}
best = None
for nm, x in (('BMI', bmi), ('S5', s5)):
    print(f'-- thresholds on {nm} --')
    rows = scan(x, yy)
    hand['scans'][nm] = rows
    for s, nl, nr, ml, mr, rl, rr, tot in rows:
        ident = nl * nr / (nl + nr) * (ml - mr) ** 2
        print(f'  {nm} <= {s:.6g}: nL={nl} nR={nr} meanL={ml:.2f} meanR={mr:.2f} '
              f'RSS_L={rl:.2f} RSS_R={rr:.2f} total={tot:.2f} reduction={r0 - tot:.2f} '
              f'(nLnR/n dmean^2 = {ident:.2f})')
        if best is None or tot < best[0]:
            best = (tot, nm, s)
print(f'best root split: {best[1]} <= {best[2]:.4g}, RSS {best[0]:.2f}, reduction {r0 - best[0]:.2f}, '
      f'share of root RSS removed {(r0 - best[0]) / r0:.3f}')
feat = {'BMI': bmi, 'S5': s5}
root_x = feat[best[1]]
left, right = root_x <= best[2], root_x > best[2]
hand['root'] = [best[1], best[2]]
hand['children'] = {}
total2 = 0.0
for side, m in (('left', left), ('right', right)):
    sub = yy[m]
    cb = None
    for nm, x in feat.items():
        for s, nl, nr, ml, mr, rl, rr, tot in scan(x[m], sub):
            if cb is None or tot < cb[0] - 1e-9:
                cb = (tot, nm, s, nl, nr, ml, mr, rl, rr)
    print(f'{side} child: patients {list(np.where(m)[0] + 1)}, n={m.sum()}, mean {sub.mean():.2f}, RSS {rss(sub):.2f}; '
          f'best split {cb[1]} <= {cb[2]:.4g}: means {cb[5]:.2f} (n={cb[3]}) and {cb[6]:.2f} (n={cb[4]}), RSS {cb[0]:.2f}')
    hand['children'][side] = {'patients': (np.where(m)[0] + 1).tolist(), 'rss': rss(sub), 'mean': float(sub.mean()),
                              'split': [cb[1], cb[2]], 'n': [cb[3], cb[4]], 'means': [cb[5], cb[6]], 'rss2': cb[0]}
    total2 += cb[0]
print(f'depth-2 tree on eight patients: RSS {total2:.2f}, R^2 {1 - total2 / r0:.3f}')
hand['rss2'] = total2
out['hand'] = hand

print('\n=== 2. All 442 patients ===')
tss = rss(y)
print(f'mean {y.mean():.2f}, TSS {tss:.0f}')
root_rows = []
for j, nm in enumerate(NAMES):
    rows = scan(X[:, j], y)
    b = min(rows, key=lambda r: r[7])
    root_rows.append((nm, b[0], b[7], 1 - b[7] / tss, b[1], b[2], b[3], b[4]))
root_rows.sort(key=lambda r: r[2])
for nm, s, tot, r2, nl, nr, ml, mr in root_rows:
    print(f'  {nm:4s} <= {s:.4g}: RSS {tot:.0f}, R^2 {r2:.3f} (n {nl}/{nr}, means {ml:.1f}/{mr:.1f})')
out['root_rows'] = root_rows
t2 = DecisionTreeRegressor(max_depth=2, random_state=0).fit(X, y)
tr = t2.tree_
leaves = np.where(tr.children_left == -1)[0]
for k in range(tr.node_count):
    if tr.children_left[k] != -1:
        print(f'  node {k}: {NAMES[tr.feature[k]]} <= {tr.threshold[k]:.4g}, n {tr.n_node_samples[k]}, '
              f'mean {tr.value[k][0][0]:.2f}, RSS {tr.impurity[k] * tr.n_node_samples[k]:.0f}')
    else:
        print(f'  leaf {k}: n {tr.n_node_samples[k]}, mean {tr.value[k][0][0]:.2f}, '
              f'RSS {tr.impurity[k] * tr.n_node_samples[k]:.0f}, MSE {tr.impurity[k]:.0f}')
r2_d2 = t2.score(X, y)
print(f'depth-2 tree R^2 (training, 442) {r2_d2:.3f}; depth-1 R^2 {DecisionTreeRegressor(max_depth=1).fit(X, y).score(X, y):.3f}')
for d in (3, 4, 6, 10, None):
    t = DecisionTreeRegressor(max_depth=d, random_state=0).fit(X, y)
    print(f'  depth {d}: leaves {t.get_n_leaves()}, training R^2 {t.score(X, y):.3f}')
out['tree2'] = {'feature': [NAMES[f] if f >= 0 else None for f in tr.feature], 'threshold': tr.threshold.tolist(),
                'left': tr.children_left.tolist(), 'right': tr.children_right.tolist(),
                'n': tr.n_node_samples.tolist(), 'value': tr.value[:, 0, 0].tolist(),
                'rss': (tr.impurity * tr.n_node_samples).tolist(), 'r2': r2_d2}
out['scatter'] = {'bmi': X[:, 2].tolist(), 's5': X[:, 8].tolist(), 'y': y.tolist()}
print(f'new patient BMI 31, S5 5.0 -> predicted {t2.predict([[50, 1, 31.0, 90, 180, 100, 50, 4, 5.0, 90]])[0]:.2f}')

print('\n=== 3. BMI alone ===')
xb = X[:, [2]]
steps = {}
for d in (1, 2, 3, 4):
    t = DecisionTreeRegressor(max_depth=d, random_state=0).fit(xb, y)
    grid = np.linspace(15, 45, 601)
    steps[d] = {'grid': grid.tolist(), 'pred': t.predict(grid[:, None]).tolist(), 'leaves': int(t.get_n_leaves()),
                'r2': t.score(xb, y)}
    th = sorted(t.tree_.threshold[t.tree_.children_left != -1])
    print(f'  depth {d}: leaves {t.get_n_leaves()}, R^2 {t.score(xb, y):.3f}, thresholds {[round(v, 2) for v in th]}')
lin = LinearRegression().fit(xb, y)
print(f'  straight line R^2 {lin.score(xb, y):.3f}; line {lin.intercept_:.2f} + {lin.coef_[0]:.3f} BMI')
t1 = DecisionTreeRegressor(max_depth=1).fit(xb, y)
print(f'  depth-1 on BMI: predicts {t1.predict([[18.0]])[0]:.2f} at BMI 18.0 and {t1.predict([[60.0]])[0]:.2f} at 60; '
      f'depth-4 at 60: {DecisionTreeRegressor(max_depth=4, random_state=0).fit(xb, y).predict([[60.0]])[0]:.2f}; '
      f'line at 60: {lin.predict([[60.0]])[0]:.1f}; BMI max {X[:, 2].max()}')
out['steps'] = steps
out['line'] = [lin.intercept_, lin.coef_[0]]

print('\n=== 4. Weakest-link pruning by hand on the depth-2 tree ===')
# node ids: 0 root, 1 left child, 2 and 3 its leaves, 4 right child, 5 and 6 its leaves
R = tr.impurity * tr.n_node_samples


def branch_leaves(k):
    if tr.children_left[k] == -1:
        return [k]
    return branch_leaves(tr.children_left[k]) + branch_leaves(tr.children_right[k])


g = {}
for k in range(tr.node_count):
    if tr.children_left[k] != -1:
        L = branch_leaves(k)
        RT = R[L].sum()
        g[k] = (R[k] - RT) / (len(L) - 1)
        print(f'  node {k} ({NAMES[tr.feature[k]]} <= {tr.threshold[k]:.4g}): R(t) {R[k]:.0f}, R(T_t) {RT:.0f}, '
              f'leaves {len(L)}, g(t) {g[k]:.0f} (per observation {g[k] / n:.2f})')
# the sequence: prune the internal node with smallest g, recompute
alive = {0, 1, 4}
seq = []
cur_leaves = list(leaves)
while alive:
    def gk(k):
        L = [m for m in branch_leaves(k)]
        # collapse already-pruned descendants
        Lc = []
        stack = [k]
        while stack:
            m = stack.pop()
            if m in alive:
                stack += [tr.children_left[m], tr.children_right[m]]
            else:
                Lc.append(m)
        return (R[k] - R[Lc].sum()) / (len(Lc) - 1)
    k = min(alive, key=gk)
    a = gk(k)
    sub = [m for m in alive]
    # remove k and alive descendants
    stack = [k]
    while stack:
        m = stack.pop()
        if m in alive:
            alive.discard(m)
            stack += [tr.children_left[m], tr.children_right[m]]
    nleaves = len(alive) + 1
    seq.append((int(k), float(a)))
    print(f'  prune node {k} at alpha {a:.0f} (per observation {a / n:.2f}); leaves now {nleaves}')
path = DecisionTreeRegressor(max_depth=2, random_state=0).cost_complexity_pruning_path(X, y)
print(f'  scikit-learn path alphas x n: {[round(v * n) for v in path.ccp_alphas]}; impurities x n: '
      f'{[round(v * n) for v in path.impurities]}')
out['prune_hand'] = {'g': {int(k): float(v) for k, v in g.items()}, 'seq': seq, 'R': R.tolist()}

print('\n=== 5. Pruning chosen by cross-validation ===')
kf = KFold(10, shuffle=True, random_state=0)
big = DecisionTreeRegressor(min_samples_leaf=5, random_state=0).fit(X, y)
print(f'large tree (min_samples_leaf=5) on all 442: leaves {big.get_n_leaves()}, depth {big.get_depth()}, '
      f'training R^2 {big.score(X, y):.3f}')
pp = big.cost_complexity_pruning_path(X, y)
alphas = pp.ccp_alphas[:-1]  # drop the alpha that prunes to the root alone
cv_mse, cv_se, leaves_at, tr_mse = [], [], [], []
for a in alphas:
    m = DecisionTreeRegressor(min_samples_leaf=5, random_state=0, ccp_alpha=a)
    sc = -cross_val_score(m, X, y, cv=kf, scoring='neg_mean_squared_error')
    cv_mse.append(sc.mean())
    cv_se.append(sc.std(ddof=1) / np.sqrt(len(sc)))
    m.fit(X, y)
    leaves_at.append(int(m.get_n_leaves()))
    tr_mse.append(float(((m.predict(X) - y) ** 2).mean()))
cv_mse, cv_se = np.array(cv_mse), np.array(cv_se)
ib = int(np.argmin(cv_mse))
print(f'path has {len(pp.ccp_alphas)} alphas (the last prunes to the root)')
for i in range(len(alphas)):
    if leaves_at[i] <= 12 or i == 0:
        print(f'  alpha {alphas[i]:8.2f}  alpha*n {alphas[i] * n:9.0f}  leaves {leaves_at[i]:3d}  '
              f'training MSE {tr_mse[i]:6.0f}  CV MSE {cv_mse[i]:6.0f} (SE {cv_se[i]:.0f})')
print(f'CV minimum: alpha {alphas[ib]:.2f} per observation ({alphas[ib] * n:.0f} in RSS units), leaves {leaves_at[ib]}, '
      f'CV MSE {cv_mse[ib]:.0f} (SE {cv_se[ib]:.0f}), CV R^2 about {1 - cv_mse[ib] / (rss(y) / n):.3f}')
one_se = cv_mse[ib] + cv_se[ib]
i1 = max(i for i in range(len(alphas)) if cv_mse[i] <= one_se)
print(f'one-standard-error rule: leaves {leaves_at[i1]}, CV MSE {cv_mse[i1]:.0f}')
print(f'unpruned large tree: CV MSE {cv_mse[0]:.0f}, training MSE {tr_mse[0]:.0f}')
best_tree = DecisionTreeRegressor(min_samples_leaf=5, random_state=0, ccp_alpha=alphas[ib]).fit(X, y)
for k in range(best_tree.tree_.node_count):
    if best_tree.tree_.children_left[k] != -1:
        print(f'    node {k}: {NAMES[best_tree.tree_.feature[k]]} <= {best_tree.tree_.threshold[k]:.4g}')
out['prune_cv'] = {'alphas': alphas.tolist(), 'leaves': leaves_at, 'cv': cv_mse.tolist(), 'cv_se': cv_se.tolist(),
                   'train': tr_mse, 'best': ib, 'one_se': i1}

print('\n=== 6. 10-fold CV R squared on all 442 (path and alpha computed inside each fold) ===')
inner = KFold(5, shuffle=True, random_state=1)
gs = PruneByCVRegressor(DecisionTreeRegressor(min_samples_leaf=5, random_state=0), inner, 'mse')
cv_tree = cross_val_score(gs, X, y, cv=kf, scoring='r2')
cv_lin = cross_val_score(LinearRegression(), X, y, cv=kf, scoring='r2')
cv_d2 = cross_val_score(DecisionTreeRegressor(max_depth=2, random_state=0), X, y, cv=kf, scoring='r2')
cv_big = cross_val_score(DecisionTreeRegressor(min_samples_leaf=5, random_state=0), X, y, cv=kf, scoring='r2')
cv_full = cross_val_score(DecisionTreeRegressor(random_state=0), X, y, cv=kf, scoring='r2')
print(f'pruned tree {cv_tree.mean():.3f}; depth-2 tree {cv_d2.mean():.3f}; large tree {cv_big.mean():.3f}; '
      f'fully grown tree {cv_full.mean():.3f}; linear regression on ten inputs {cv_lin.mean():.3f}')
out['cv_r2'] = {'pruned': cv_tree.mean(), 'd2': cv_d2.mean(), 'big': cv_big.mean(), 'full': cv_full.mean(),
                'linear': cv_lin.mean()}

print('\n=== 7. Checkerboard: weak first splits before strong later ones ===')
rng = np.random.default_rng(7)


def checker(m):
    Z = rng.uniform(-1, 1, size=(m, 2))
    return Z, 10 + 5 * np.sign(Z[:, 0] * Z[:, 1]) + rng.normal(0, 1, m)


Z, yc = checker(400)
Zt, yt = checker(2000)
tc = rss(yc)
best1 = min((min(scan(Z[:, j], yc), key=lambda r: r[7]) + (j,) for j in range(2)), key=lambda r: r[7])
print(f'y = 10 + 5 sign(x1 x2) + N(0,1); n {len(yc)} training, {len(yt)} test; TSS {tc:.0f}')
print(f'best single split x{best1[8] + 1} <= {best1[0]:.3f} removes {1 - best1[7] / tc:.3f} of RSS')
print(f'largest R^2 possible (signal variance 25, noise 1): {25 / 26:.3f}')
ck = []
for d in (1, 2, 3, 4, 5, 6):
    t = DecisionTreeRegressor(max_depth=d, min_samples_leaf=5, random_state=0).fit(Z, yc)
    ck.append((d, int(t.get_n_leaves()), t.score(Z, yc), t.score(Zt, yt)))
    print(f'  depth {d}: leaves {t.get_n_leaves()}, training R^2 {t.score(Z, yc):.3f}, test R^2 {t.score(Zt, yt):.3f}')
bigc = DecisionTreeRegressor(min_samples_leaf=5, random_state=0).fit(Z, yc)
ac = bigc.cost_complexity_pruning_path(Z, yc).ccp_alphas[:-1]
gc = GridSearchCV(DecisionTreeRegressor(min_samples_leaf=5, random_state=0), {'ccp_alpha': ac},
                  cv=KFold(10, shuffle=True, random_state=0), scoring='neg_mean_squared_error').fit(Z, yc)
bc = gc.best_estimator_
print(f'grown large ({bigc.get_n_leaves()} leaves) then pruned by 10-fold CV: {bc.get_n_leaves()} leaves, '
      f'test R^2 {bc.score(Zt, yt):.3f}')
out['checker'] = {'first': 1 - best1[7] / tc, 'depths': ck, 'pruned_leaves': int(bc.get_n_leaves()),
                  'pruned_test': bc.score(Zt, yt)}

save('regression-trees', out)

# ---- Review pass (Nov 2026) ----
print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402

from sklearn.model_selection import cross_validate  # noqa: E402


def rhu(x, d):
    """Round half up from the exact value of x (a Fraction or a float) to d decimals."""
    q = Decimal(1).scaleb(-d)
    if isinstance(x, Fraction):
        return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP))
    return float(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


# Numbers already on the page, from exact integer arithmetic where the data allow it
y8 = [int(v) for v in yy]
assert y8 == [151, 75, 141, 206, 135, 97, 138, 63]
S, SS = sum(y8), sum(v * v for v in y8)
root8 = Fraction(SS) - Fraction(S * S, 8)
assert root8 == Fraction(29771, 2)  # 14,885.50
assert Fraction(4 * 4, 8) * (Fraction(158.25) - Fraction(93.25)) ** 2 == 8450
# The left child's best split is a tie: patient 8 has the largest BMI and the largest S5 of the four
lc = np.array([1, 5, 6, 7])  # patients 2, 6, 7, 8 (0-based rows)
assert X[lc, 2].argmax() == 3 and X[lc, 8].argmax() == 3
tie = [(nm, r[0], r[7]) for nm, x in (('BMI', X[lc, 2]), ('S5', X[lc, 8])) for r in scan(x, y[lc])
       if abs(r[7] - 2044.6666666666667) < 1e-6]
print(f'left child: splits that isolate patient 8 (RSS 2,044.67): {[(nm, round(t, 5)) for nm, t, _ in tie]}')
assert [(nm, round(t, 4)) for nm, t, _ in tie] == [('BMI', 24.4), ('S5', 4.2191)]
assert rhu(1 - total2 / r0, 3) == 0.854
assert rhu(r2_d2, 3) == 0.433 and int(round(tss)) == 2621009
assert [round(v * n) for v in path.ccp_alphas] == [0, 148351, 223382, 764133]
assert len(pp.ccp_alphas) == 57 and big.get_n_leaves() == 69 and leaves_at[ib] == 4 and leaves_at[i1] == 3
assert rhu(float(cv_lin.mean()), 3) == 0.484

# Problem 1: weakest-link pruning finds the exact minimizer of C_alpha. Bottom-up dynamic programming
# computes, for any alpha, the smallest cost any subtree can have; compare it with the cost of the
# subtree scikit-learn's path selects, at every breakpoint and between breakpoints.
print('-- Problem 1: weakest-link pruning against exact minimization (69-leaf tree) --')
Tb = big.tree_
Rb = Tb.impurity * Tb.n_node_samples / n  # weighted impurity, scikit-learn's per-observation scale


def best_cost(k, a):
    """(cost, leaves) of the cheapest pruning of the branch at node k, preferring fewer leaves on ties."""
    if Tb.children_left[k] == -1:
        return Rb[k] + a, 1
    cl, ll = best_cost(Tb.children_left[k], a)
    cr, lr = best_cost(Tb.children_right[k], a)
    keep, collapse = cl + cr, Rb[k] + a
    if collapse <= keep + 1e-12:
        return collapse, 1
    return keep, ll + lr


ap = pp.ccp_alphas
probe = sorted(set(ap.tolist()) | {(ap[i] + ap[i + 1]) / 2 for i in range(len(ap) - 1)} | {2 * ap[-1]})
worst = 0.0
for a in probe:
    c_dp, l_dp = best_cost(0, a)
    t = DecisionTreeRegressor(min_samples_leaf=5, random_state=0, ccp_alpha=a).fit(X, y)
    lv = t.get_n_leaves()
    c_sk = float(((t.predict(X) - y) ** 2).sum()) / n + a * lv
    worst = max(worst, abs(c_sk - c_dp) / c_dp)
    assert abs(c_sk - c_dp) <= 1e-9 * c_dp and lv == l_dp, (a, c_sk, c_dp, lv, l_dp)
print(f'{len(probe)} values of alpha checked: the pruned tree always attains the exact minimum of C_alpha '
      f'with the fewest leaves (largest relative difference {worst:.1e})')
n_probe = len(probe)

# Problem 2: the checkerboard. Every single cut has population gain exactly zero; over many samples,
# how weak is the best first split, and at which depth does the structure appear?
print('-- Problem 2: the checkerboard over 200 samples --')
first_share, jump_depth, first_bound = [], [], []
for seed in range(200):
    rs = np.random.default_rng(1000 + seed)
    Zs = rs.uniform(-1, 1, size=(400, 2))
    ys_ = 10 + 5 * np.sign(Zs[:, 0] * Zs[:, 1]) + rs.normal(0, 1, 400)
    tcs = rss(ys_)
    b1 = min(min(scan(Zs[:, j], ys_), key=lambda r: r[7])[7] for j in range(2))
    first_share.append(1 - b1 / tcs)
    for d in range(1, 9):
        if DecisionTreeRegressor(max_depth=d, min_samples_leaf=5, random_state=0).fit(Zs, ys_).score(Zs, ys_) > 0.5:
            jump_depth.append(d)
            break
    else:
        jump_depth.append(99)
first_share = np.array(first_share)
jd = np.bincount(jump_depth)
print(f'best first split removes: median {np.median(first_share):.3f}, max {first_share.max():.3f} of the RSS')
print(f'first depth with training R^2 above 0.5: {dict((d, int(c)) for d, c in enumerate(jd) if c)}')
# population: E[sign(x1 x2) | x1 <= s] = 0 for every s, because x2 is symmetric about 0 given x1
mc = np.random.default_rng(5).uniform(-1, 1, size=(2_000_000, 2))
sg = np.sign(mc[:, 0] * mc[:, 1])
for s_ in (-0.5, 0.0, 0.7):
    print(f'  Monte Carlo mean of sign(x1 x2) given x1 <= {s_}: {sg[mc[:, 0] <= s_].mean():+.4f}')
    assert abs(sg[mc[:, 0] <= s_].mean()) < 0.002
assert first_share.max() < 0.05 and abs(best1[0] - (-0.960)) < 0.0005 and best1[8] == 0
assert rhu(float(np.median(first_share)), 3) == 0.015 and rhu(float(first_share.max()), 3) == 0.044
assert {d: int(c) for d, c in enumerate(jd) if c} == {2: 42, 3: 91, 4: 41, 5: 13, 6: 9, 7: 4}
# the article's own sample (seed 7) first passes 0.5 at depth 4
assert [d for d, _, tr2, _ in ck if tr2 > 0.5][0] == 4
P2 = {'median': float(np.median(first_share)), 'max': float(first_share.max()), 'jump': jd.tolist()}

# Problem 3: what the nested cross-validation chose in each outer fold
print('-- Problem 3: the alpha chosen inside each outer fold --')
cvres = cross_validate(gs, X, y, cv=kf, scoring='r2', return_estimator=True)
chosen = [int(e.tree_model_.get_n_leaves()) for e in cvres['estimator']]
fold_r2 = cvres['test_score']
print(f'leaves chosen in the ten outer folds: {chosen}; outer R^2 by fold {[round(v, 3) for v in fold_r2]}; '
      f'mean {fold_r2.mean():.3f}')
assert rhu(float(fold_r2.mean()), 3) == 0.332 and rhu(float(cv_tree.mean()), 3) == 0.332
assert chosen == [6, 4, 5, 5, 6, 6, 6, 8, 5, 4]
# the first version took the candidate alphas from the pruning path of the tree grown on all 442 patients;
# that shortcut gives 0.342 and the sizes 7, 5, 5, 5, 5, 5, 6, 6, 6, 5
gs_old = GridSearchCV(DecisionTreeRegressor(min_samples_leaf=5, random_state=0), {'ccp_alpha': alphas}, cv=inner,
                      scoring='neg_mean_squared_error')
old = cross_validate(gs_old, X, y, cv=kf, scoring='r2', return_estimator=True)
old_sizes = [int(e.best_estimator_.get_n_leaves()) for e in old['estimator']]
print(f'with the full-data alpha grid: R^2 {old["test_score"].mean():.3f}, sizes {old_sizes}')
assert rhu(float(old['test_score'].mean()), 3) == 0.342 and old_sizes == [7, 5, 5, 5, 5, 5, 6, 6, 6, 5]
sd_f = float(fold_r2.std(ddof=1))
print(f'fold R^2 standard deviation {sd_f:.3f}, standard error of the mean {sd_f / np.sqrt(10):.3f}')
assert rhu(sd_f, 3) == 0.151 and rhu(sd_f / np.sqrt(10), 3) == 0.048
assert leaves_at[[i for i in range(len(alphas)) if leaves_at[i] == 7][0]] == 7 and rhu(float(cv_mse[leaves_at.index(7)]), 0) == 3985
assert rhu(float(cv_mse[ib]), 0) == 3868 and rhu(float(1 - cv_mse[ib] / (rss(y) / n)), 3) == 0.348
assert rhu(float(fold_r2.min()), 3) == 0.062 and rhu(float(fold_r2.max()), 3) == 0.604
P3 = {'chosen': chosen, 'r2': fold_r2.tolist()}

# ---- Revision (Dec 2026): numbers added to the page, and page numbers not asserted above ----
print('\n== Revision (Dec 2026)')
# eight patients
assert rhu(best[0], 2) == 6435.50 and rhu((r0 - best[0]) / r0, 3) == 0.568 and rhu(r0 - 11942.0, 2) == 2943.50
assert [rhu(hand['children'][s]['rss'], 2) for s in ('left', 'right')] == [3264.75, 3170.75]
assert [rhu(hand['children'][s]['rss2'], 2) for s in ('left', 'right')] == [2044.67, 130.67] and rhu(total2, 2) == 2175.33
# all 442: root shares, depths, BMI alone
assert [(nm, rhu(r2, 3)) for nm, _, _, r2, *_ in root_rows][:2] == [('S5', 0.292), ('BMI', 0.278)]
depth_r2 = {d: DecisionTreeRegressor(max_depth=d, random_state=0).fit(X, y) for d in (1, 3, 4, 6, 10)}
assert [rhu(depth_r2[d].score(X, y), 3) for d in (1, 3, 4, 6, 10)] == [0.292, 0.501, 0.576, 0.745, 0.965]
assert [depth_r2[d].get_n_leaves() for d in (3, 4, 6, 10)] == [8, 16, 55, 278]
full = DecisionTreeRegressor(random_state=0).fit(X, y)
assert full.get_n_leaves() == 432 and float(np.abs(y - full.predict(X)).max()) == 0.0
print('fully grown tree: 432 leaves, every training residual exactly 0')
assert [rhu(steps[d]['r2'], 3) for d in (1, 2, 4)] == [0.278, 0.366, 0.408] and rhu(lin.score(xb, y), 3) == 0.344
t4b = DecisionTreeRegressor(max_depth=4, random_state=0).fit(xb, y)
T4 = t4b.tree_
th4 = sorted(T4.threshold[T4.children_left != -1])
k_sp, k_lo, k_hi, k_end = (t4b.apply([[v]])[0] for v in (24.6, 24.5, 24.7, 60.0))
print(f'depth-4 tree on BMI: leaf for 24.55 < BMI <= 24.65 holds {T4.n_node_samples[k_sp]} patients, mean '
      f'{T4.value[k_sp][0][0]:.1f}; neighbors {T4.value[k_lo][0][0]:.1f} and {T4.value[k_hi][0][0]:.1f}; '
      f'leaf above BMI 41.75 holds {T4.n_node_samples[k_end]} patient(s), mean {T4.value[k_end][0][0]:.1f}')
assert 24.55 in [round(v, 2) for v in th4] and 24.65 in [round(v, 2) for v in th4]
assert T4.n_node_samples[k_sp] == 2 and rhu(float(T4.value[k_sp][0][0]), 1) == 216.5
assert rhu(float(T4.value[k_lo][0][0]), 1) == 155.1 and rhu(float(T4.value[k_hi][0][0]), 1) == 114.4
assert T4.n_node_samples[k_end] == 1 and rhu(float(T4.value[k_end][0][0]), 1) == 242.0 and X[:, 2].max() == 42.2
assert rhu(float(t1.predict([[60.0]])[0]), 1) == 204.8 and rhu(float(lin.predict([[60.0]])[0]), 1) == 496.2
# weakest links on the depth-2 tree
assert {k: round(v) for k, v in g.items()} == {0: 378622, 1: 148351, 4: 223382}
assert [round(v, 2) for v in path.ccp_alphas[1:]] == [335.64, 505.39, 1728.81]
# pruning by cross-validation: the table and the one-standard-error margin
assert big.get_depth() == 11 and rhu(big.score(X, y), 3) == 0.762
tab = {lv: (rhu(tr_mse[i], 0), rhu(float(cv_mse[i]), 0), rhu(float(cv_se[i]), 0)) for i, lv in enumerate(leaves_at)}
assert tab[69] == (1413, 4833, 280) and tab[12] == (2601, 4185, 162) and tab[6] == (3058, 3932, 201)
assert tab[5] == (3178, 3889, 225) and tab[4] == (3360, 3868, 237) and tab[3] == (3696, 4103, 235)
assert tab[2] == (4201, 4461, 273) and 8 not in tab
assert [tab[k][2] for k in (7, 6, 5, 4)] == [181, 201, 225, 237]
print(f'one-standard-error threshold {one_se:.1f}; three-leaf CV MSE {cv_mse[leaves_at.index(3)]:.1f}')
assert rhu(float(one_se), 0) == 4105 and rhu(float(cv_mse[leaves_at.index(3)]), 0) == 4103
assert rhu(float(alphas[ib]), 2) == 181.82
# nested estimates and the optimism of the unnested minimum
assert [rhu(float(v.mean()), 3) for v in (cv_d2, cv_big, cv_full)] == [0.322, 0.173, -0.211]
opt = float(1 - cv_mse[ib] / (rss(y) / n) - cv_tree.mean())
print(f'unnested minimum minus nested estimate: {opt:.4f} = {opt / (sd_f / np.sqrt(10)):.2f} fold standard errors')
# the page before Dec 2026 gave 0.016, from the rounded 0.348 and 0.332
assert rhu(opt, 3) == 0.015 and rhu(opt / (sd_f / np.sqrt(10)), 2) == 0.32
print(f"full-data alpha grid minus nested: {old['test_score'].mean() - fold_r2.mean():.4f}")
# the page before Dec 2026 gave 0.010, from the rounded 0.342 and 0.332
assert rhu(float(old['test_score'].mean() - fold_r2.mean()), 3) == 0.009
# checkerboard
assert rhu(1 - best1[7] / tc, 3) == 0.011 and rhu(25 / 26, 3) == 0.962
assert [(d, lv, rhu(a, 3)) for d, lv, a, _ in ck[:4]] == [(1, 2, 0.011), (2, 3, 0.018), (3, 5, 0.351), (4, 9, 0.816)]
assert rhu(ck[3][3], 3) == 0.815
assert bigc.get_n_leaves() == 64 and bc.get_n_leaves() == 9 and rhu(float(bc.score(Zt, yt)), 3) == 0.910
print('revision asserts passed')
gap_train = float(r2_d2 - cv_tree.mean())
print(f'four-leaf training R^2 minus nested estimate: {gap_train:.4f}')
assert rhu(gap_train, 3) == 0.101

# ---- Fix round (Dec 2026) ----
margin = root_rows[0][3] - root_rows[1][3]
lm = [float(tr.value[k][0][0]) for k in (2, 3, 5, 6)]
print(f'root margin S5 over BMI {margin:.4f}; pruned minus depth-2 CV R^2 {cv_tree.mean() - cv_d2.mean():.4f}; '
      f'depth-2 training minus CV R^2 {r2_d2 - cv_d2.mean():.4f}; BMI steps {lm[1] - lm[0]:.2f} and {lm[3] - lm[2]:.2f}')
assert rhu(float(margin), 3) == 0.013
assert rhu(float(cv_tree.mean() - cv_d2.mean()), 3) == 0.011
assert rhu(float(r2_d2 - cv_d2.mean()), 3) == 0.112
assert n_probe == 114 and worst < 1e-15
assert [rhu(v, 1) for v in lm] == [96.3, 159.7, 162.7, 225.9]
assert [int(tr.n_node_samples[k]) for k in (1, 2, 3, 4, 5, 6)] == [218, 171, 47, 224, 116, 108]
assert rhu(lm[1] - lm[0], 1) == 63.4 and rhu(lm[3] - lm[2], 1) == 63.2 and round(lm[3] - lm[0]) == 130
print('fix-round asserts passed')
