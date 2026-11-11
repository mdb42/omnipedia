"""Numbers for the Library article classification-trees.

Data: the 23 space shuttle flights before the Challenger accident (UCI, Draper 1993; see dsdata.py),
the wine data (UCI, Aeberhard and Forina 1991; scikit-learn's load_wine: 178 wines, three cultivars,
13 chemical measurements) and the Wisconsin diagnostic breast cancer data (UCI, Wolberg et al. 1993;
scikit-learn's load_breast_cancer: 569 tumors, 30 measurements).

1. Challenger by hand: every midpoint threshold on temperature with the class counts on each side,
   and the weighted misclassification rate, Gini index and entropy (bits) of the split; the same for
   leak-check pressure; the root split.
2. The second level: inside the warm branch, every split leaves the misclassification count
   unchanged while the Gini index and entropy still fall.
3. Identities checked numerically: weighted Gini x n = total RSS of the one-hot class indicators;
   entropy (nats) x n = minus the maximized multinomial log-likelihood of the node's labels.
4. Wine: root impurity, the best root split for each measurement, the depth-2 tree with class counts,
   and 10-fold stratified CV accuracy (StratifiedKFold shuffled, random_state=0) by depth for the
   Gini and entropy criteria.
5. Breast cancer: cost-complexity pruning path of the fully grown tree, 10-fold stratified CV accuracy
   along it, and an honest outer CV accuracy with alpha chosen inside each fold.
6. Categorical inputs: the number of binary splits of q categories, and a check on 1,000 random
   two-class problems that ordering the categories by their class-1 proportion finds the best Gini split.
Writes data/classification-trees.json for tools/figures/classification-trees.py.

Run: python tools/experiments/data-science/classification-trees.py
"""
import itertools
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer, load_wine
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import challenger, save  # noqa: E402

out = {}


def props(counts):
    c = np.asarray(counts, float)
    return c / c.sum() if c.sum() else c


def gini(counts):
    p = props(counts)
    return float(1 - (p ** 2).sum())


def entropy(counts, base=2):
    p = props(counts)
    p = p[p > 0]
    return float(-(p * np.log(p)).sum() / np.log(base))


def err(counts):
    p = props(counts)
    return float(1 - p.max()) if len(p) else 0.0


def split_table(x, yy, K=2):
    xs = np.unique(x)
    rows = []
    n = len(yy)
    for a, b in zip(xs[:-1], xs[1:]):
        s = (a + b) / 2
        cl = np.bincount(yy[x <= s], minlength=K)
        cr = np.bincount(yy[x > s], minlength=K)
        nl, nr = cl.sum(), cr.sum()
        rows.append({'t': s, 'left': cl.tolist(), 'right': cr.tolist(),
                     'err': (nl * err(cl) + nr * err(cr)) / n,
                     'gini': (nl * gini(cl) + nr * gini(cr)) / n,
                     'ent': (nl * entropy(cl) + nr * entropy(cr)) / n})
    return rows


print('=== 1. Challenger by hand ===')
temp, press, yd, count, flight = challenger()
yi = yd.astype(int)
c0 = np.bincount(yi)
print(f'flights {len(yi)}, distress {c0[1]}, none {c0[0]}')
print(f'root: error {err(c0):.4f}, Gini {gini(c0):.4f} (= 2*7*16/23^2 = {2 * 7 * 16 / 23 ** 2:.4f}), '
      f'entropy {entropy(c0):.4f} bits')
rows = split_table(temp, yi)
print('threshold  left[none,distress]  right[none,distress]  error  Gini  entropy  gain')
for r in rows:
    print(f'  temp <= {r["t"]:5.1f}  {r["left"]}  {r["right"]}  {r["err"]:.4f}  {r["gini"]:.4f}  {r["ent"]:.4f}  '
          f'{entropy(c0) - r["ent"]:.4f}')
for crit in ('err', 'gini', 'ent'):
    m = min(r[crit] for r in rows)
    print(f'  best by {crit}: {[r["t"] for r in rows if abs(r[crit] - m) < 1e-12]} value {m:.4f}')
rp = split_table(press, yi)
for r in rp:
    print(f'  pressure <= {r["t"]:5.1f}  {r["left"]}  {r["right"]}  error {r["err"]:.4f}  Gini {r["gini"]:.4f}  '
          f'entropy {r["ent"]:.4f}')
best_t = min(rows, key=lambda r: r['gini'])
lg, rg = gini(best_t['left']), gini(best_t['right'])
print(f'root split temp <= {best_t["t"]}: left Gini {lg:.4f}, right Gini {rg:.4f} '
      f'(= 2*3*16/19^2 = {2 * 3 * 16 / 19 ** 2:.4f}), weighted {best_t["gini"]:.4f}, '
      f'decrease {gini(c0) - best_t["gini"]:.4f}; left entropy {entropy(best_t["left"]):.4f}, right {entropy(best_t["right"]):.4f} bits, '
      f'information gain {entropy(c0) - best_t["ent"]:.4f} bits')
out['challenger'] = {'temp': temp.tolist(), 'press': press.tolist(), 'y': yi.tolist(), 'rows': rows, 'press_rows': rp}

print('\n=== 2. Second level: the warm branch ===')
warm = temp > best_t['t']
cw = np.bincount(yi[warm], minlength=2)
print(f'warm branch: {cw.tolist()} [none, distress]; errors {cw.min()}, Gini {gini(cw):.4f}, entropy {entropy(cw):.4f}')
rows_w = split_table(temp[warm], yi[warm])
rows_wp = split_table(press[warm], yi[warm])
for nm, rr in (('temp', rows_w), ('pressure', rows_wp)):
    for r in rr:
        errs = min(r['left']) + min(r['right'])
        print(f'  {nm} <= {r["t"]:5.1f}: left {r["left"]} right {r["right"]}, errors {errs}, '
              f'Gini {r["gini"]:.4f}, entropy {r["ent"]:.4f}')
bw = min(rows_w + rows_wp, key=lambda r: r['gini'])
print(f'best Gini split in the warm branch: threshold {bw["t"]} left {bw["left"]} right {bw["right"]}, '
      f'Gini {gini(cw):.4f} -> {bw["gini"]:.4f}; errors {cw.min()} -> {min(bw["left"]) + min(bw["right"])}')
out['warm'] = {'rows': rows_w, 'press_rows': rows_wp}

print('\n=== 3. Identities ===')
L = temp <= best_t['t']
tot = 0.0
for side in (L, ~L):
    for k in (0, 1):
        ind = (yi[side] == k).astype(float)
        tot += ((ind - ind.mean()) ** 2).sum()
print(f'sum of one-hot indicator RSS in the two children {tot:.4f}; n x weighted Gini {23 * best_t["gini"]:.4f}')
ll = sum(c * np.log(c / cw.sum()) for c in cw if c)
print(f'warm branch: n x entropy (nats) {cw.sum() * entropy(cw, np.e):.4f}; minus max log-likelihood {-ll:.4f}')
p_same = (props(c0) ** 2).sum()
print(f'two flights drawn at random with replacement from the root: P(same class) {p_same:.4f}, P(differ) {1 - p_same:.4f}')

print('\n=== 4. Wine ===')
w = load_wine()
Xw, yw = w.data, w.target
NW = ['alcohol', 'malic acid', 'ash', 'alkalinity of ash', 'magnesium', 'total phenols', 'flavanoids',
      'nonflavanoid phenols', 'proanthocyanins', 'color intensity', 'hue', 'OD280/OD315', 'proline']
cw0 = np.bincount(yw)
print(f'classes {cw0.tolist()} (cultivars 1, 2, 3); root Gini {gini(cw0):.4f}, max for 3 classes {1 - 1 / 3:.4f}; '
      f'root entropy {entropy(cw0):.4f} bits (max {np.log2(3):.4f}); majority-class accuracy {cw0.max() / cw0.sum():.3f}')
best_rows = []
for j, nm in enumerate(NW):
    r = min(split_table(Xw[:, j], yw, 3), key=lambda r: r['gini'])
    best_rows.append((nm, r['t'], r['gini'], r['left'], r['right']))
best_rows.sort(key=lambda r: r[2])
for nm, t, g, l, rr in best_rows[:5]:
    print(f'  {nm} <= {t:.4g}: weighted Gini {g:.4f}, left {l} right {rr}')
tw = DecisionTreeClassifier(max_depth=2, random_state=0).fit(Xw, yw)
T = tw.tree_
for k in range(T.node_count):
    cnt = np.round(T.value[k][0] * T.n_node_samples[k]).astype(int)
    if T.children_left[k] != -1:
        print(f'  node {k}: {NW[T.feature[k]]} <= {T.threshold[k]:.4g}, counts {cnt.tolist()}, Gini {T.impurity[k]:.4f}')
    else:
        print(f'  leaf {k}: counts {cnt.tolist()}, Gini {T.impurity[k]:.4f}, predicts cultivar {cnt.argmax() + 1}, '
              f'proportions {np.round(cnt / cnt.sum(), 3).tolist()}')
print(f'depth-2 training accuracy {tw.score(Xw, yw):.3f} ({int(round(tw.score(Xw, yw) * 178))} of 178)')
out['wine_tree'] = {'feature': [NW[f] if f >= 0 else None for f in T.feature], 'threshold': T.threshold.tolist(),
                    'left': T.children_left.tolist(), 'right': T.children_right.tolist(),
                    'counts': [np.round(T.value[k][0] * T.n_node_samples[k]).astype(int).tolist() for k in range(T.node_count)],
                    'gini': T.impurity.tolist()}
out['wine_scatter'] = {'proline': Xw[:, 12].tolist(), 'od': Xw[:, 11].tolist(), 'flav': Xw[:, 6].tolist(), 'y': yw.tolist()}
skf = StratifiedKFold(10, shuffle=True, random_state=0)
wine_cv = {}
for crit in ('gini', 'entropy'):
    accs = []
    for d in (1, 2, 3, 4, 5, None):
        a = cross_val_score(DecisionTreeClassifier(criterion=crit, max_depth=d, random_state=0), Xw, yw, cv=skf).mean()
        accs.append(a)
    wine_cv[crit] = accs
    print(f'  {crit}: CV accuracy by depth 1,2,3,4,5,full: {[round(a, 3) for a in accs]}')
te = DecisionTreeClassifier(criterion='entropy', max_depth=2, random_state=0).fit(Xw, yw).tree_
print(f'  entropy depth-2 tree splits: {[(NW[te.feature[k]], round(te.threshold[k], 3)) for k in range(te.node_count) if te.children_left[k] != -1]}')
out['wine_cv'] = wine_cv
# 2-feature tree on proline and OD280/OD315 for the partition figure
t2f = DecisionTreeClassifier(max_depth=3, random_state=0).fit(Xw[:, [12, 11]], yw)
print(f'  two-feature (proline, OD280/OD315) depth-3 tree: training accuracy {t2f.score(Xw[:, [12, 11]], yw):.3f}, '
      f'CV accuracy {cross_val_score(DecisionTreeClassifier(max_depth=3, random_state=0), Xw[:, [12, 11]], yw, cv=skf).mean():.3f}')
gx = np.linspace(250, 1720, 300)
gy = np.linspace(1.2, 4.1, 200)
GX, GY = np.meshgrid(gx, gy)
out['wine_grid'] = {'x': gx.tolist(), 'y': gy.tolist(),
                    'z': t2f.predict(np.column_stack([GX.ravel(), GY.ravel()])).reshape(GX.shape).tolist()}

print('\n=== 5. Breast cancer: pruning by cross-validation ===')
b = load_breast_cancer()
Xb, yb = b.data, b.target  # 0 malignant, 1 benign
full = DecisionTreeClassifier(random_state=0).fit(Xb, yb)
print(f'{len(yb)} tumors, {np.bincount(yb).tolist()} [malignant, benign]; fully grown tree: leaves {full.get_n_leaves()}, '
      f'depth {full.get_depth()}, training accuracy {full.score(Xb, yb):.3f}')
pp = full.cost_complexity_pruning_path(Xb, yb)
alphas = pp.ccp_alphas[:-1]
cv_acc, cv_se, leaves = [], [], []
for a in alphas:
    m = DecisionTreeClassifier(random_state=0, ccp_alpha=a)
    sc = cross_val_score(m, Xb, yb, cv=skf)
    cv_acc.append(sc.mean())
    cv_se.append(sc.std(ddof=1) / np.sqrt(len(sc)))
    leaves.append(int(m.fit(Xb, yb).get_n_leaves()))
cv_acc = np.array(cv_acc)
ib = int(np.argmax(cv_acc))
for i in range(len(alphas)):
    print(f'  alpha {alphas[i]:.5f}  leaves {leaves[i]:3d}  CV accuracy {cv_acc[i]:.3f} (SE {cv_se[i]:.3f})')
print(f'best CV accuracy {cv_acc[ib]:.3f} at {leaves[ib]} leaves (alpha {alphas[ib]:.5f}); unpruned {cv_acc[0]:.3f}')
gs = GridSearchCV(DecisionTreeClassifier(random_state=0), {'ccp_alpha': alphas},
                  cv=StratifiedKFold(5, shuffle=True, random_state=1))
outer = cross_val_score(gs, Xb, yb, cv=skf)
print(f'honest outer 10-fold CV accuracy of "grow, then prune by inner CV": {outer.mean():.3f}; '
      f'fully grown tree {cross_val_score(DecisionTreeClassifier(random_state=0), Xb, yb, cv=skf).mean():.3f}')
out['bc_prune'] = {'alphas': alphas.tolist(), 'leaves': leaves, 'cv': cv_acc.tolist(), 'se': cv_se, 'best': ib}

print('\n=== 6. Categorical inputs ===')
for q in (2, 3, 4, 6, 10, 20):
    print(f'  q = {q}: 2^(q-1) - 1 = {2 ** (q - 1) - 1} binary splits')
rng = np.random.default_rng(0)
agree = 0
trials = 1000
for _ in range(trials):
    q = 6
    n1 = rng.integers(0, 30, q)
    n0 = rng.integers(1, 30, q)
    def wg(S):
        S = list(S)
        a = np.array([n0[S].sum(), n1[S].sum()])
        c = np.array([n0.sum() - a[0], n1.sum() - a[1]])
        return a.sum() * gini(a) + c.sum() * gini(c)
    brute = min(wg(S) for r in range(1, q) for S in itertools.combinations(range(q), r) if 0 in S)
    order = np.argsort(n1 / (n0 + n1))
    srt = min(wg(order[:k]) for k in range(1, q))
    agree += abs(brute - srt) < 1e-9
print(f'ordering by class-1 proportion found the best Gini split in {agree} of {trials} random problems with q = 6 '
      f'(brute force searched 31 splits, the ordering 5)')

save('classification-trees', out)
