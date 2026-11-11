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
