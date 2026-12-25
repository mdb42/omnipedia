"""Numbers for the Library article introduction-to-decision-trees.

Data: the Wisconsin diagnostic breast cancer data (UCI, Wolberg et al. 1993; scikit-learn's
load_breast_cancer: 569 tumors, 212 malignant and 357 benign, 30 measurements of cell nuclei), and
the diabetes study (Efron et al., 2004; load_diabetes in original units). Seeded where random.

1. A depth-2 classification tree on all 569 tumors: its rules, leaf counts and proportions, and the
   path of one tumor through it.
2. A depth-2 regression tree on the diabetes data: its four regions as rectangles in (S5, BMI).
3. Counting: candidate thresholds at the root, leaves and internal nodes.
4. Depth: training and 10-fold stratified CV accuracy (StratifiedKFold shuffled, random_state=0) for
   depths 1 to 8 and the fully grown tree.
5. Instability: depth-2 trees on 200 bootstrap samples (numpy default_rng(1)): how often each input
   is chosen at the root and at the second level, the spread of the root threshold, and how often two
   such trees disagree on a tumor.
6. Monotone transformations: a tree fitted to the logarithms of the inputs makes the same training
   predictions as one fitted to the raw inputs.
7. Axis-aligned splits: a seeded synthetic problem whose true boundary is the diagonal x1 + x2 = 0;
   10-fold CV accuracy of trees by depth against logistic regression.
Writes data/introduction-to-decision-trees.json for tools/figures/introduction-to-decision-trees.py.

Run: python tools/experiments/data-science/introduction-to-decision-trees.py
"""
import os
import sys
from collections import Counter

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

out = {}
b = load_breast_cancer()
X, y = b.data, b.target  # 0 malignant, 1 benign
F = list(b.feature_names)
n = len(y)

print('=== 1. Depth-2 classification tree ===')
print(f'{n} tumors: {np.bincount(y)[0]} malignant, {np.bincount(y)[1]} benign')
t = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X, y)
T = t.tree_
nodes = []
for k in range(T.node_count):
    cnt = np.round(T.value[k][0] * T.n_node_samples[k]).astype(int)
    rec = {'feature': F[T.feature[k]] if T.children_left[k] != -1 else None, 'threshold': float(T.threshold[k]),
           'left': int(T.children_left[k]), 'right': int(T.children_right[k]), 'counts': cnt.tolist()}
    nodes.append(rec)
    if rec['feature']:
        print(f'  node {k}: {rec["feature"]} <= {T.threshold[k]:.4f}  counts [malignant, benign] {cnt.tolist()}')
    else:
        print(f'  leaf {k}: counts {cnt.tolist()}, predicts {"malignant" if cnt[0] > cnt[1] else "benign"}, '
              f'P(benign) {cnt[1] / cnt.sum():.3f}')
acc = t.score(X, y)
print(f'training accuracy {acc:.3f} ({int(round(acc * n))} of {n}); errors {n - int(round(acc * n))}')
out['tree'] = nodes
i = 0
xi = X[i]
print(f'tumor {i + 1} (diagnosis {b.target_names[y[i]]}): worst radius {xi[F.index("worst radius")]:.2f}, '
      f'worst texture {xi[F.index("worst texture")]:.2f}, worst concave points {xi[F.index("worst concave points")]:.4f}; '
      f'leaf {t.apply(X[[i]])[0]}, predicted {b.target_names[t.predict(X[[i]])[0]]}, predict_proba {np.round(t.predict_proba(X[[i]])[0], 3).tolist()}')
j = next(k for k in range(n) if t.apply(X[[k]])[0] == 3 and y[k] == 0)
print(f'tumor {j + 1} (diagnosis {b.target_names[y[j]]}): worst radius {X[j, F.index("worst radius")]:.2f}, '
      f'worst concave points {X[j, F.index("worst concave points")]:.4f}; leaf {t.apply(X[[j]])[0]}, '
      f'predicted {b.target_names[t.predict(X[[j]])[0]]}')
out['trace'] = {'tumor': i + 1, 'wr': float(xi[F.index('worst radius')]), 'wt': float(xi[F.index('worst texture')])}

print('\n=== 2. Depth-2 regression tree on the diabetes data ===')
Xd, yd, _ = diabetes()
td = DecisionTreeRegressor(max_depth=2, random_state=0).fit(Xd, yd)
Td = td.tree_
for k in range(Td.node_count):
    if Td.children_left[k] != -1:
        print(f'  node {k}: input {Td.feature[k]} (2 = BMI, 8 = S5) <= {Td.threshold[k]:.4g}, n {Td.n_node_samples[k]}')
    else:
        print(f'  leaf {k}: n {Td.n_node_samples[k]}, mean progression {Td.value[k][0][0]:.1f}')
print(f'  training R^2 {td.score(Xd, yd):.3f}; S5 range {Xd[:, 8].min():.3f} to {Xd[:, 8].max():.3f}, '
      f'BMI range {Xd[:, 2].min()} to {Xd[:, 2].max()}')
out['diab'] = {'bmi': Xd[:, 2].tolist(), 's5': Xd[:, 8].tolist(), 'y': yd.tolist(),
               'thr': [float(Td.threshold[0]), float(Td.threshold[1]), float(Td.threshold[4])],
               'means': [float(Td.value[k][0][0]) for k in (2, 3, 5, 6)]}

print('\n=== 3. Counting ===')
cand = sum(len(np.unique(X[:, j])) - 1 for j in range(X.shape[1]))
print(f'candidate root thresholds over 30 inputs: {cand}')
for d in (1, 2, 3, 10):
    print(f'  depth {d}: at most {2 ** d} leaves and {2 ** d - 1} internal nodes')

print('\n=== 4. Depth ===')
skf = StratifiedKFold(10, shuffle=True, random_state=0)
depth_rows = []
for d in (1, 2, 3, 4, 5, 6, 7, 8, None):
    m = DecisionTreeClassifier(max_depth=d, random_state=0)
    cv = cross_val_score(m, X, y, cv=skf).mean()
    m.fit(X, y)
    depth_rows.append((d if d else m.get_depth(), int(m.get_n_leaves()), m.score(X, y), cv))
    print(f'  max_depth {d}: depth {m.get_depth()}, leaves {m.get_n_leaves()}, training accuracy {m.score(X, y):.3f}, '
          f'CV accuracy {cv:.3f}')
out['depth'] = depth_rows

print('\n=== 5. Instability across bootstrap samples ===')
rng = np.random.default_rng(1)
B = 200
roots, level2, thr_wr = Counter(), Counter(), []
preds = []
for _ in range(B):
    idx = rng.integers(0, n, n)
    m = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X[idx], y[idx])
    Tm = m.tree_
    roots[F[Tm.feature[0]]] += 1
    if F[Tm.feature[0]] == 'worst radius':
        thr_wr.append(Tm.threshold[0])
    for k in (Tm.children_left[0], Tm.children_right[0]):
        if Tm.children_left[k] != -1:
            level2[F[Tm.feature[k]]] += 1
    preds.append(m.predict(X))
preds = np.array(preds)
print(f'root input over {B} bootstrap samples: {roots.most_common()}')
print(f'second-level inputs: {level2.most_common(8)} ({len(level2)} distinct)')
thr_wr = np.array(thr_wr)
print(f'when the root is worst radius, its threshold ranges {thr_wr.min():.2f} to {thr_wr.max():.2f} '
      f'(quartiles {np.quantile(thr_wr, 0.25):.2f}, {np.quantile(thr_wr, 0.75):.2f})')
dis = [(preds[a] != preds[a + 1]).mean() for a in range(0, B, 2)]
print(f'two bootstrap trees disagree on a median {np.median(dis):.3f} of tumors (range {min(dis):.3f} to {max(dis):.3f})')
out['instab'] = {'roots': roots.most_common(), 'level2': level2.most_common()}
# two example trees for the figure: the first two bootstrap samples with different root inputs
rng = np.random.default_rng(1)
ex = []
for _ in range(B):
    idx = rng.integers(0, n, n)
    m = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X[idx], y[idx])
    Tm = m.tree_
    rootf = F[Tm.feature[0]]
    if not ex or rootf != ex[0]['nodes'][0]['feature']:
        ex.append({'nodes': [{'feature': F[Tm.feature[k]] if Tm.children_left[k] != -1 else None,
                              'threshold': float(Tm.threshold[k]), 'left': int(Tm.children_left[k]),
                              'right': int(Tm.children_right[k]),
                              'counts': np.round(Tm.value[k][0] * Tm.n_node_samples[k]).astype(int).tolist()}
                             for k in range(Tm.node_count)]})
    if len(ex) == 2:
        break
for e in ex:
    print('  example tree:', [(nd['feature'], round(nd['threshold'], 3)) for nd in e['nodes'] if nd['feature']])
out['examples'] = ex

print('\n=== 6. Monotone transformations ===')
a = DecisionTreeClassifier(random_state=0).fit(X, y).predict(X)
c = DecisionTreeClassifier(random_state=0).fit(np.log1p(X), y).predict(np.log1p(X))
print(f'training predictions identical after log(1 + x): {bool((a == c).all())}')
ta = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X, y)
tc = DecisionTreeClassifier(max_depth=3, random_state=0).fit(np.log1p(X), y)
print(f'depth-3 trees use the same inputs in the same nodes: {bool((ta.tree_.feature == tc.tree_.feature).all())}')

print('\n=== 7. Axis-aligned splits and a diagonal boundary ===')
rng = np.random.default_rng(3)
Z = rng.uniform(-1, 1, size=(500, 2))
yz = (Z[:, 0] + Z[:, 1] > 0).astype(int)
diag = []
for d in (1, 2, 3, 4, 6, None):
    m = DecisionTreeClassifier(max_depth=d, random_state=0)
    cv = cross_val_score(m, Z, yz, cv=skf).mean()
    m.fit(Z, yz)
    diag.append((d, int(m.get_n_leaves()), cv))
    print(f'  tree max_depth {d}: leaves {m.get_n_leaves()}, CV accuracy {cv:.3f}')
lr = cross_val_score(LogisticRegression(C=1e6, max_iter=1000), Z, yz, cv=skf).mean()
print(f'  logistic regression: CV accuracy {lr:.3f}')
m4 = DecisionTreeClassifier(max_depth=4, random_state=0).fit(Z, yz)
gx = np.linspace(-1, 1, 241)
GX, GY = np.meshgrid(gx, gx)
out['diag'] = {'Z': Z.tolist(), 'y': yz.tolist(), 'grid': gx.tolist(),
               'pred4': m4.predict(np.column_stack([GX.ravel(), GY.ravel()])).reshape(GX.shape).tolist(),
               'rows': diag, 'lr': lr}

save('introduction-to-decision-trees', out)

# ---- Review pass (Nov 2026) ----
print('\n== Review pass (Nov 2026)')
import time  # noqa: E402
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402


def rhu(x, d):
    """Round half up from the exact value of x (a Fraction or a float) to d decimals."""
    q = Decimal(1).scaleb(-d)
    if isinstance(x, Fraction):
        return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP))
    return float(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


# Checks of numbers already on the page
assert (n, int(np.bincount(y)[0]), int(np.bincount(y)[1])) == (569, 212, 357)
assert nodes[2]['counts'] == [5, 328] and nodes[3]['counts'] == [28, 18]
assert nodes[5]['counts'] == [8, 9] and nodes[6]['counts'] == [171, 2]
assert int(round(acc * n)) == 536 and rhu(Fraction(536, 569), 3) == 0.942
assert rhu(Fraction(9, 17), 3) == 0.529
assert cand == 15310
assert roots['worst radius'] == 13 and roots['worst perimeter'] == 72 and len(level2) == 21
assert rhu(float(np.median(dis)), 3) == 0.063 and rhu(float(max(dis)), 3) == 0.125
assert [r[1] for r in depth_rows[-1:]] == [22]

# Problem 1: monotone transformations, proved for the training data; new points between two
# adjacent training values can be sent differently because the midpoint is not preserved.
print('-- Problem 1: raw against log(1 + x) inputs, predictions on held-out tumors --')
diff_full, diff_d2, tot = 0, 0, 0
for tr_i, te_i in skf.split(X, y):
    for depth, acc_name in ((None, 'full'), (2, 'd2')):
        ra = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X[tr_i], y[tr_i])
        lg = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(np.log1p(X[tr_i]), y[tr_i])
        assert (ra.predict(X[tr_i]) == lg.predict(np.log1p(X[tr_i]))).all()  # identical on the training fold
        d = int((ra.predict(X[te_i]) != lg.predict(np.log1p(X[te_i]))).sum())
        if depth is None:
            diff_full += d
        else:
            diff_d2 += d
    tot += len(te_i)
print(f'held-out tumors predicted differently: fully grown {diff_full} of {tot}, depth 2 {diff_d2} of {tot}')
# the root threshold of the full-data depth-2 tree, mapped back from the log scale
lg_all = DecisionTreeClassifier(max_depth=2, random_state=0).fit(np.log1p(X), y)
back = float(np.expm1(lg_all.tree_.threshold[0]))
wr = np.unique(X[:, F.index('worst radius')])
lo, hi = wr[wr <= 16.795].max(), wr[wr > 16.795].min()
print(f'root on log scale maps back to worst radius {back:.4f}; adjacent observed values {lo}, {hi}; '
      f'raw midpoint {(lo + hi) / 2:.4f}')
assert lg_all.tree_.feature[0] == F.index('worst radius')
assert (float(lo), float(hi)) == (16.77, 16.82) and rhu(back, 4) == 16.795 and rhu((lo + hi) / 2, 4) == 16.795
assert diff_full == 0 and diff_d2 == 0 and tot == 569
# in exact arithmetic the back-transformed cut is sqrt(17.77 * 17.82) - 1, below the midpoint by about 0.000018
gap_cut = Fraction(1679, 100) + Fraction(5, 1000) - Fraction(Decimal(str(np.sqrt(17.77 * 17.82) - 1)))
print(f'raw midpoint minus back-transformed cut: {float(gap_cut):.7f}')
assert rhu(gap_cut, 6) == 0.000018
# scikit-learn holds inputs in single precision and treats values within 1e-7 as equal (FEATURE_THRESHOLD)
gaps_raw = min(float(np.diff(np.unique(X[:, j].astype(np.float32))).min()) for j in range(X.shape[1]))
gaps_log = min(float(np.diff(np.unique(np.log1p(X[:, j]).astype(np.float32))).min()) for j in range(X.shape[1]))
print(f'closest adjacent values in single precision: raw {gaps_raw:.2e}, log(1 + x) {gaps_log:.2e}')
assert 9e-7 < gaps_raw < 1.1e-6 and 9e-7 < gaps_log < 1.1e-6
P1 = {'diff_full': diff_full, 'diff_d2': diff_d2, 'back': back, 'lo': float(lo), 'hi': float(hi)}

# Problem 2: the best depth-2 tree by training errors, found by exhaustive search, against the
# greedy (Gini) depth-2 tree.
print('-- Problem 2: exhaustive search over all depth-2 trees (training errors) --')
t0 = time.time()


def best_depth2(XX, yy):
    """Fewest training errors of any depth-2 tree (each child may stay a leaf). Returns
    (errors, root feature, root threshold, number of root splits examined)."""
    order = np.argsort(XX, axis=0, kind='stable').T           # p x n
    xs = np.take_along_axis(XX.T, order, axis=1)                # sorted values, p x n
    ys = yy[order]                                              # labels in each sorted order
    valid = xs[:, :-1] < xs[:, 1:]                              # cut after position i is a real threshold

    def child_best(mask):
        ms = mask[order]                                        # p x n
        nl = np.cumsum(ms, axis=1)[:, :-1]
        n1l = np.cumsum(ms & (ys == 1), axis=1)[:, :-1]
        ntot, n1tot = int(mask.sum()), int((mask & (yy == 1)).sum())
        leaf = min(n1tot, ntot - n1tot)
        nr, n1r = ntot - nl, n1tot - n1l
        e = np.minimum(n1l, nl - n1l) + np.minimum(n1r, nr - n1r)
        e = np.where(valid, e, ntot + 1)
        return min(leaf, int(e.min()))

    best, count = (len(yy) + 1, None, None), 0
    for j in range(XX.shape[1]):
        vals = np.unique(XX[:, j])
        for a, b in zip(vals[:-1], vals[1:]):
            s = (a + b) / 2
            L = XX[:, j] <= s
            e = child_best(L) + child_best(~L)
            count += 1
            if e < best[0]:
                best = (e, j, s)
    return best[0], best[1], best[2], count


e_opt, j_opt, s_opt, n_roots = best_depth2(X, y)
print(f'best depth-2 tree: {e_opt} training errors ({n - e_opt} of {n} right, accuracy {(n - e_opt) / n:.3f}); '
      f'root {F[j_opt]} <= {s_opt:.4f}; {n_roots} root splits examined; greedy tree {n - int(round(acc * n))} errors')
assert e_opt == 22 and F[j_opt] == 'worst smoothness' and abs(s_opt - 0.1355) < 1e-9 and n_roots == 15310
assert rhu(Fraction(547, 569), 3) == 0.961
Lr = X[:, j_opt] <= s_opt
assert np.bincount(y[Lr]).tolist() == [65, 256] and np.bincount(y[~Lr]).tolist() == [147, 101]
# the children of the best tree (the exhaustive single-split search of the rebuild below picks these)
wa, wp = X[:, F.index('worst area')], X[:, F.index('worst perimeter')]
cells = [np.bincount(y[Lr & (wa <= 957.45)], minlength=2).tolist(), np.bincount(y[Lr & (wa > 957.45)], minlength=2).tolist(),
         np.bincount(y[~Lr & (wp <= 101.4)], minlength=2).tolist(), np.bincount(y[~Lr & (wp > 101.4)], minlength=2).tolist()]
print(f'best tree leaves [malignant, benign]: {cells}')
assert cells == [[10, 253], [55, 3], [6, 98], [141, 3]]
r_area, r_per = float(np.sqrt(957.45 / np.pi)), 101.4 / (2 * np.pi)
print(f'circle radii of the size thresholds: area {r_area:.2f}, perimeter {r_per:.2f}')
assert rhu(r_area, 2) == 17.46 and rhu(r_per, 2) == 16.14
assert min(cells[0]) + min(cells[1]) + min(cells[2]) + min(cells[3]) == 22
# the root split alone: a majority vote errs on 65 + 101 = 166 tumors, against 212 with no split and 44 for the greedy root
assert min(65, 256) + min(147, 101) == 166 and min(nodes[1]['counts']) + min(nodes[4]['counts']) == 44
# cross-validated accuracy of the exhaustive search against the greedy depth-2 tree, same folds
cv_opt, cv_gr = [], []
exh2_right = np.zeros(n, dtype=bool)  # held-out correctness, reused by the Dec 2026 block
for tr_i, te_i in skf.split(X, y):
    e, j, s, _ = best_depth2(X[tr_i], y[tr_i])
    # rebuild the chosen tree to predict: refit the two children by exhaustive single splits
    L = X[tr_i, j] <= s

    def leaf_rule(mask_rows):
        Xs, ys_ = X[tr_i][mask_rows], y[tr_i][mask_rows]
        best_r = (min(int(ys_.sum()), len(ys_) - int(ys_.sum())), None, None)
        for k in range(X.shape[1]):
            vals = np.unique(Xs[:, k])
            for a, b in zip(vals[:-1], vals[1:]):
                t = (a + b) / 2
                l_, r_ = ys_[Xs[:, k] <= t], ys_[Xs[:, k] > t]
                ee = min(int(l_.sum()), len(l_) - int(l_.sum())) + min(int(r_.sum()), len(r_) - int(r_.sum()))
                if ee < best_r[0]:
                    best_r = (ee, k, t)
        maj = lambda v: int(v.sum() * 2 > len(v)) if len(v) else 1  # noqa: E731
        if best_r[1] is None:
            c = maj(ys_)
            return lambda Z: np.full(len(Z), c), best_r[0]
        k, t = best_r[1], best_r[2]
        cl, cr = maj(ys_[Xs[:, k] <= t]), maj(ys_[Xs[:, k] > t])
        return (lambda Z, k=k, t=t, cl=cl, cr=cr: np.where(Z[:, k] <= t, cl, cr)), best_r[0]

    fl, el = leaf_rule(L)
    fr, er = leaf_rule(~L)
    assert el + er == e
    Zt = X[te_i]
    pred = np.where(Zt[:, j] <= s, fl(Zt), fr(Zt))
    cv_opt.append(float((pred == y[te_i]).mean()))
    exh2_right[te_i] = pred == y[te_i]
    cv_gr.append(DecisionTreeClassifier(max_depth=2, random_state=0).fit(X[tr_i], y[tr_i]).score(X[te_i], y[te_i]))
print(f'10-fold CV accuracy: exhaustive depth-2 {np.mean(cv_opt):.3f}, greedy depth-2 {np.mean(cv_gr):.3f} '
      f'({time.time() - t0:.0f} s)')
assert rhu(float(np.mean(cv_opt)), 3) == 0.930 and rhu(float(np.mean(cv_gr)), 3) == 0.910
P2 = {'e_opt': e_opt, 'root': F[j_opt], 's': s_opt, 'cv_opt': float(np.mean(cv_opt)), 'cv_gr': float(np.mean(cv_gr))}

# Problem 3: the error of the best staircase of k equal steps against the diagonal boundary.
print('-- Problem 3: staircase approximations of the diagonal --')
g = 4000
u = (np.arange(g) + 0.5) / g * 2 - 1                         # cell centres on [-1, 1]
U1, U2 = np.meshgrid(u, u)
truth = U1 + U2 > 0
for k in (1, 2, 4, 6, 13, 25):
    w = 2 / k
    step = np.floor((U1 + 1) / w)                             # which step the column belongs to
    xmid = -1 + (step + 0.5) * w                              # the step crosses the diagonal at its middle
    pred = U2 > -xmid                                         # flat top of the step at height -xmid
    err = float((pred != truth).mean())
    print(f'  k = {k:2d} steps ({2 * k} leaves by columns): misclassified share {err:.5f}, formula 1/(4k) = {1 / (4 * k):.5f}')
    assert abs(err - 1 / (4 * k)) < 2e-3
assert rhu(Fraction(1, 4 * 25), 3) == 0.010
print(f'  error 0.066 of the depth-4 tree corresponds to k = {1 / (4 * 0.066):.1f} equal steps')

# ---- Review pass (Dec 2026): ties, tests and values the revised page states ----
print('\n== Review pass (Dec 2026)')
from scipy.stats import binomtest  # noqa: E402


def mcnemar_exact(right_a, right_b):
    """Exact two-sided McNemar test on paired correct/incorrect indicators: (a only, b only, p)."""
    a_only = int((right_a & ~right_b).sum())
    b_only = int((right_b & ~right_a).sum())
    p = binomtest(a_only, a_only + b_only, 0.5).pvalue if a_only + b_only else 1.0
    return a_only, b_only, float(p)


def holm(ps):
    """Holm-adjusted p-values, in the input order."""
    order = np.argsort(ps)
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


# Depth: the cross-validated peak is a tie at depths 4 and 5 (unrounded values), and the fully
# grown trees of the ten training folds are deeper than the depth-7 tree grown on all 569 tumors.
cv_by = {r[0] if i < 7 else ('max8' if i == 7 else 'full'): r[3] for i, r in enumerate(depth_rows)}
print(f'unrounded CV accuracy: depth 4 {cv_by[4]:.6f}, depth 5 {cv_by[5]:.6f}, depth 7 {cv_by[7]:.6f}, '
      f'fully grown {cv_by["full"]:.6f}')
cv4_right = cross_val_score(DecisionTreeClassifier(max_depth=4, random_state=0), X, y, cv=skf)
cv5_right = cross_val_score(DecisionTreeClassifier(max_depth=5, random_state=0), X, y, cv=skf)
n4 = int(round(float((cv4_right * np.array([len(te) for _, te in skf.split(X, y)])).sum())))
n5 = int(round(float((cv5_right * np.array([len(te) for _, te in skf.split(X, y)])).sum())))
fold_depths = [DecisionTreeClassifier(random_state=0).fit(X[tr], y[tr]).get_depth() for tr, _ in skf.split(X, y)]
print(f'held-out tumors right: depth 4 {n4}, depth 5 {n5} of 569; fully grown fold-tree depths {fold_depths}')
assert n4 == n5 == 536 and rhu(cv_by[4], 3) == rhu(cv_by[5], 3) == 0.942
assert max(fold_depths) > 7

# Held-out predictions on the one 10-fold assignment, for paired tests (unit: tumor).
held = {k: np.zeros(n, dtype=bool) for k in ('greedy2', 'exh2', 'd4', 'full')}
t0 = time.time()
for tr_i, te_i in skf.split(X, y):
    for key, dep in (('greedy2', 2), ('d4', 4), ('full', None)):
        mm = DecisionTreeClassifier(max_depth=dep, random_state=0).fit(X[tr_i], y[tr_i])
        held[key][te_i] = mm.predict(X[te_i]) == y[te_i]
    held['exh2'][te_i] = exh2_right[te_i]  # the Nov block's exhaustive search on the same folds
el_time = time.time() - t0
print(f'held-out right: exhaustive depth-2 {int(held["exh2"].sum())}, greedy depth-2 {int(held["greedy2"].sum())}, '
      f'depth 4 {int(held["d4"].sum())}, fully grown {int(held["full"].sum())} of {n} ({el_time:.0f} s)')

# The diagonal problem: depth-4 tree against logistic regression, same folds (unit: point).
hz_tree, hz_lr = np.zeros(500, dtype=bool), np.zeros(500, dtype=bool)
for tr_i, te_i in skf.split(Z, yz):
    hz_tree[te_i] = DecisionTreeClassifier(max_depth=4, random_state=0).fit(Z[tr_i], yz[tr_i]).predict(Z[te_i]) == yz[te_i]
    hz_lr[te_i] = LogisticRegression(C=1e6, max_iter=1000).fit(Z[tr_i], yz[tr_i]).predict(Z[te_i]) == yz[te_i]

# The family, declared here: three paired comparisons the page states, exact McNemar tests,
# Holm's correction within the family. (b) compares the depth chosen after seeing the CV curve.
fam = [('exhaustive vs greedy depth 2', mcnemar_exact(held['exh2'], held['greedy2'])),
       ('depth 4 vs fully grown', mcnemar_exact(held['d4'], held['full'])),
       ('logistic vs depth-4 tree, diagonal', mcnemar_exact(hz_lr, hz_tree))]
adj = holm([f[1][2] for f in fam])
for (name, (a_only, b_only, p)), pa in zip(fam, adj):
    print(f'  McNemar {name}: first right only {a_only}, second right only {b_only}, p {p:.4g}, Holm {pa:.4g}')
FAM = {name: (a_only, b_only, p, pa) for (name, (a_only, b_only, p)), pa in zip(fam, adj)}

# Ties in the exhaustive search: how many depth-2 trees reach 22 errors, and the values around 0.1355.
ws = np.unique(X[:, F.index('worst smoothness')])
print(f'worst smoothness values around the root threshold: {ws[ws <= 0.1355].max()}, {ws[ws > 0.1355].min()}')
assert (float(ws[ws <= 0.1355].max()), float(ws[ws > 0.1355].min())) == (0.1354, 0.1356)


def roots_reaching(XX, yy, target):
    """Root splits (feature, threshold) whose best depth-2 completion has `target` errors."""
    order = np.argsort(XX, axis=0, kind='stable').T
    xs = np.take_along_axis(XX.T, order, axis=1)
    ys = yy[order]
    valid = xs[:, :-1] < xs[:, 1:]

    def child_min(mask):  # the same vectorized minimum as best_depth2
        ms = mask[order]
        nl = np.cumsum(ms, axis=1)[:, :-1]
        n1l = np.cumsum(ms & (ys == 1), axis=1)[:, :-1]
        ntot, n1tot = int(mask.sum()), int((mask & (yy == 1)).sum())
        nr, n1r = ntot - nl, n1tot - n1l
        e = np.minimum(n1l, nl - n1l) + np.minimum(n1r, nr - n1r)
        return min(min(n1tot, ntot - n1tot), int(np.where(valid, e, ntot + 1).min()))

    hits_ = []
    for jj in range(XX.shape[1]):
        vals = np.unique(XX[:, jj])
        for a_, b_ in zip(vals[:-1], vals[1:]):
            ss = (a_ + b_) / 2
            LL = XX[:, jj] <= ss
            if child_min(LL) + child_min(~LL) == target:
                hits_.append((F[jj], float(ss)))
    return hits_


def child_splits(XX, yy, mask):
    """Fewest errors of a node split once (or left a leaf), with every distinct best split
    as (feature, threshold); a leaf, if it ties, appears as (None, None)."""
    Xs, ys_ = XX[mask], yy[mask]
    leaf = min(int(ys_.sum()), len(ys_) - int(ys_.sum()))
    best_e, best = leaf, [(None, None)]
    for k in range(XX.shape[1]):
        order_k = np.argsort(Xs[:, k], kind='stable')
        xv, yv = Xs[order_k, k], ys_[order_k]
        nl = np.arange(1, len(yv))
        n1l = np.cumsum(yv)[:-1]
        nr, n1r = len(yv) - nl, int(yv.sum()) - n1l
        e = np.minimum(n1l, nl - n1l) + np.minimum(n1r, nr - n1r)
        ok = xv[:-1] < xv[1:]
        for i in np.nonzero(ok)[0]:
            if e[i] < best_e:
                best_e, best = int(e[i]), []
            if e[i] == best_e:
                best.append((F[k], float((xv[i] + xv[i + 1]) / 2)))
    return best_e, best


hits = roots_reaching(X, y, 22)
print(f'root splits whose best depth-2 tree errs on 22 tumors: {len(hits)}, '
      f'all on {sorted(set(h[0] for h in hits))}, thresholds {min(h[1] for h in hits):.4f} to {max(h[1] for h in hits):.4f}')
second = Counter()
for fh, sh in hits:
    LL = X[:, F.index(fh)] <= sh
    for side in (LL, ~LL):
        second.update(set(c[0] for c in child_splits(X, y, side)[1]))
print(f'  second-level inputs among the best splits of the {len(hits)} trees (trees using each): {second.most_common()}')
cl_best, cr_best = child_splits(X, y, Lr), child_splits(X, y, ~Lr)
print(f'  reported tree: smoother side {cl_best}, rougher side {cr_best}')
assert len(hits) == 13 and set(h[0] for h in hits) == {'worst smoothness'}
assert cl_best == (13, [('worst area', 957.45)]) and cr_best[0] == 9 and len(cr_best[1]) == 2

# Correlations of the three size measurements of the largest nuclei.
sz = ['worst radius', 'worst perimeter', 'worst area']
cc = np.corrcoef(np.column_stack([X[:, F.index(c)] for c in sz]).T)
print(f'correlations: radius-perimeter {cc[0, 1]:.4f}, radius-area {cc[0, 2]:.4f}, perimeter-area {cc[1, 2]:.4f}')
assert min(cc[0, 1], cc[0, 2], cc[1, 2]) > 0.97

# The two example bootstrap trees of the figure: which samples, and how often they disagree.
rng = np.random.default_rng(1)
ex_models, ex_idx = [], []
for b_ in range(B):
    idx = rng.integers(0, n, n)
    mm = DecisionTreeClassifier(max_depth=2, random_state=0).fit(X[idx], y[idx])
    if not ex_models or F[mm.tree_.feature[0]] != F[ex_models[0].tree_.feature[0]]:
        ex_models.append(mm)
        ex_idx.append(b_ + 1)
    if len(ex_models) == 2:
        break
ex_dis = int((ex_models[0].predict(X) != ex_models[1].predict(X)).sum())
print(f'example trees are bootstrap samples {ex_idx}; they disagree on {ex_dis} of {n} tumors ({ex_dis / n:.3f})')
print(f'bootstrap disagreement: {len(dis)} disjoint pairs (samples 1-2, 3-4, ...), each over all {n} tumors; '
      f'quartiles {np.quantile(dis, 0.25):.3f}, {np.quantile(dis, 0.75):.3f}')
assert len(dis) == 100

# The depth-4 tree on the diagonal problem, from its unrounded cross-validated accuracy.
err4 = 1 - diag[3][2]
print(f'depth-4 tree CV error {err4:.5f}; equal steps giving that error 1/(4 e) = {1 / (4 * err4):.2f}; '
      f'leaves 2k = {2 / (4 * err4):.1f}')
assert rhu(err4, 3) == 0.066 and diag[3][1] == 13

# Values the revised page states from this block (rounded as printed, compared unrounded)
assert (int(held['exh2'].sum()), int(held['greedy2'].sum()), int(held['d4'].sum()), int(held['full'].sum())) == (529, 518, 536, 525)
assert FAM['exhaustive vs greedy depth 2'][:2] == (24, 13) and rhu(FAM['exhaustive vs greedy depth 2'][2], 3) == 0.099
assert rhu(FAM['exhaustive vs greedy depth 2'][3], 3) == 0.099
assert FAM['depth 4 vs fully grown'][:2] == (17, 6) and rhu(FAM['depth 4 vs fully grown'][2], 3) == 0.035
assert rhu(FAM['depth 4 vs fully grown'][3], 3) == 0.069
assert FAM['logistic vs depth-4 tree, diagonal'][:2] == (31, 0) and FAM['logistic vs depth-4 tree, diagonal'][3] < 1e-8
assert rhu(cc[0, 1], 3) == 0.994 and rhu(cc[0, 2], 3) == 0.984 and rhu(cc[1, 2], 3) == 0.978
assert ex_idx == [1, 2] and ex_dis == 28 and rhu(Fraction(28, 569), 3) == 0.049
assert rhu(float(np.quantile(dis, 0.25)), 3) == 0.051 and rhu(float(np.quantile(dis, 0.75)), 3) == 0.072
assert rhu(float(min(dis)), 3) == 0.011
assert rhu(1 / (4 * err4), 1) == 3.8 and rhu(cv_by[7], 3) == 0.930 and rhu(cv_by['full'], 3) == 0.923
assert rhu(min(h[1] for h in hits), 4) == 0.1355 and rhu(max(h[1] for h in hits), 4) == 0.1376
assert [round(c[1], 2) for c in cr_best[1]] == [101.4, 102.35] and dict(second) == {'worst area': 13, 'worst perimeter': 13}
assert len(X[~Lr & (wp > 101.4)]) == 144 and rhu(Fraction(536, 569), 3) == 0.942 and rhu(Fraction(525, 569), 3) == 0.923
print('Dec 2026 asserts passed')

# ---- Fix round (Dec 2026): tied trees counted as trees, and the page's remaining printed numbers ----
n_trees = sum(len(child_splits(X, y, X[:, F.index(f)] <= s_)[1]) * len(child_splits(X, y, X[:, F.index(f)] > s_)[1])
              for f, s_ in hits)
left_all = all(child_splits(X, y, X[:, F.index(f)] <= s_)[1] == [('worst area', 957.45)] for f, s_ in hits)
right_two = all(len(child_splits(X, y, X[:, F.index(f)] > s_)[1]) == 2 and
                {c[0] for c in child_splits(X, y, X[:, F.index(f)] > s_)[1]} == {'worst perimeter'} for f, s_ in hits)
print(f'distinct depth-2 trees with 22 training errors: {n_trees} ({len(hits)} roots; smoother side always worst area <= 957.45: '
      f'{left_all}; rougher side two worst-perimeter thresholds for every root: {right_two})')
assert n_trees == 26 and left_all and right_two
# Problem 1 on the full data (section 6)
assert bool((a == c).all()) and len(a) == 569 and bool((ta.tree_.feature == tc.tree_.feature).all())
# Section 1: thresholds as drawn and tumor 1
assert rhu(nodes[0]['threshold'], 1) == 16.8 and rhu(nodes[1]['threshold'], 3) == 0.136 and rhu(nodes[4]['threshold'], 1) == 19.9
assert nodes[0]['feature'] == 'worst radius' and nodes[1]['feature'] == 'worst concave points' and nodes[4]['feature'] == 'worst texture'
assert rhu(float(xi[F.index('worst radius')]), 2) == 25.38 and rhu(float(xi[F.index('worst texture')]), 2) == 17.33
assert t.apply(X[[0]])[0] == 5 and y[0] == 0 and np.round(t.predict_proba(X[[0]])[0], 3).tolist() == [0.471, 0.529]
# Section 2: the diabetes tree
assert [int(Td.n_node_samples[k]) for k in (2, 3, 5, 6)] == [171, 47, 116, 108]
assert [rhu(float(Td.value[k][0][0]), 1) for k in (2, 3, 5, 6)] == [96.3, 159.7, 162.7, 225.9]
assert [int(Td.feature[k]) for k in (0, 1, 4)] == [8, 2, 2]
assert rhu(float(Td.threshold[0]), 1) == 4.6 and rhu(float(Td.threshold[1]), 2) == 26.95 and rhu(float(Td.threshold[4]), 2) == 27.75
assert rhu(float(td.score(Xd, yd)), 3) == 0.433
# Section 4: the depth table (rows: max_depth 1..8, None)
assert [rhu(r[2], 3) for r in depth_rows[:3]] == [0.923, 0.942, 0.979] and depth_rows[-1][2] == 1.0
assert depth_rows[-1][0] == 7 and depth_rows[6][2] == 1.0 and depth_rows[5][2] < 1.0
assert [rhu(r[3], 3) for r in depth_rows[:3]] == [0.887, 0.910, 0.937]
assert min(fold_depths) == 7 and max(fold_depths) == 9
# Section 5: root counts
assert roots['worst concave points'] == 61 and roots['mean concave points'] == 30 and roots['worst area'] == 24
# Section 7: the diagonal problem (rows: max_depth 1, 2, 3, 4, 6, None)
assert [rhu(r[2], 3) for r in diag] == [0.742, 0.804, 0.908, 0.934, 0.946, 0.946] and diag[-1][1] == 26
assert rhu(float(lr), 3) == 0.996
# Problem 3: about 8 leaves
assert round(2 / (4 * err4)) == 8
print('Fix round asserts passed')
