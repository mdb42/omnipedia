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
6. Honest 10-fold CV R squared (same folds), with alpha chosen inside each training fold by an
   inner 5-fold CV, against a depth-2 tree, the large and fully grown trees, and linear regression.
7. Greedy short-sightedness: a seeded checkerboard, y = 10 + 5 sign(x1 x2) + N(0, 1), where the best
   first split removes almost nothing; trees of depth 1 to 6, and a large tree pruned by CV, scored
   on 2,000 fresh test points.
Writes data/regression-trees.json for tools/figures/regression-trees.py.

Run: python tools/experiments/data-science/regression-trees.py
"""
import os
import sys

import numpy as np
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

print('\n=== 6. 10-fold CV R squared on all 442 (alpha chosen inside each fold) ===')
inner = KFold(5, shuffle=True, random_state=1)
gs = GridSearchCV(DecisionTreeRegressor(min_samples_leaf=5, random_state=0), {'ccp_alpha': alphas}, cv=inner,
                  scoring='neg_mean_squared_error')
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
