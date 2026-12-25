"""Numbers for the Library article classification-trees.

Data: the 23 space shuttle flights before the Challenger accident (UCI, Draper 1993; see dsdata.py),
the wine data (UCI, Aeberhard and Forina 1992; scikit-learn's load_wine: 178 wines, three cultivars,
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
   along it, and an honest outer CV accuracy with the path and alpha computed inside each fold.
6. Categorical inputs: the number of binary splits of q categories, and a check on 1,000 random
   two-class problems that ordering the categories by their class-1 proportion finds the best Gini split.
Writes data/classification-trees.json for tools/figures/classification-trees.py.

Run: python tools/experiments/data-science/classification-trees.py
"""
import itertools
import os
import sys

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin, ClassifierMixin, clone
from sklearn.datasets import load_breast_cancer, load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score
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
gs = PruneByCVClassifier(DecisionTreeClassifier(random_state=0), StratifiedKFold(5, shuffle=True, random_state=1), 'acc')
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

# ---- Review pass (Nov 2026) ----
print('\n== Review pass (Nov 2026)')
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402
from fractions import Fraction  # noqa: E402

from sklearn.metrics import brier_score_loss, log_loss  # noqa: E402


def rhu(x, d):
    """Round half up from the exact value of x (a Fraction or a float) to d decimals."""
    q = Decimal(1).scaleb(-d)
    if isinstance(x, Fraction):
        return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP))
    return float(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


def fgini(counts):
    """Gini index as an exact fraction."""
    t = sum(counts)
    return 1 - sum(Fraction(c, t) ** 2 for c in counts)


# Numbers already on the page, exactly
assert rhu(fgini([16, 7]), 4) == 0.4234 and rhu(Fraction(7, 23), 4) == 0.3043
assert rhu(fgini([16, 3]), 4) == 0.2659
assert rhu(Fraction(19, 23) * fgini([16, 3]), 4) == 0.2197
assert rhu(fgini([16, 7]) - Fraction(19, 23) * fgini([16, 3]), 4) == 0.2038
assert rhu(Fraction(13, 19) * fgini([10, 3]), 4) == 0.2429
assert rhu(fgini([59, 71, 48]), 4) == 0.6583
assert rhu(Fraction(57, 59), 3) == 0.966 and rhu(Fraction(164, 178), 3) == 0.921
assert sorted(temp[yi == 1])[:4] == [53.0, 57.0, 58.0, 63.0] and len(np.unique(temp)) == 16
assert leaves[ib] == 13 and rhu(float(cv_acc[ib]), 3) == 0.937 and rhu(float(outer.mean()), 3) == 0.933
# the first version took the candidate alphas from the full-data path, which gave 0.931
from sklearn.model_selection import GridSearchCV  # noqa: E402
outer_old = cross_val_score(GridSearchCV(DecisionTreeClassifier(random_state=0), {'ccp_alpha': alphas},
                                         cv=StratifiedKFold(5, shuffle=True, random_state=1)), Xb, yb, cv=skf)
assert rhu(float(outer_old.mean()), 3) == 0.931

# Gini and entropy do not rank all splits alike: count the pairs of root thresholds they order differently
print('-- Problem 2: where Gini and entropy disagree on the Challenger thresholds --')
pairs, disc = 0, []
for a in range(len(rows)):
    for c in range(a + 1, len(rows)):
        pairs += 1
        if (rows[a]['gini'] - rows[c]['gini']) * (rows[a]['ent'] - rows[c]['ent']) < 0:
            disc.append((rows[a]['t'], rows[c]['t']))
print(f'{len(disc)} of {pairs} pairs of root thresholds ordered differently: {disc}')
r675 = next(r for r in rows if r['t'] == 67.5)
r770 = next(r for r in rows if r['t'] == 77.0)
print(f'67.5: Gini {r675["gini"]:.4f}, entropy {r675["ent"]:.4f}; 77.0: Gini {r770["gini"]:.4f}, entropy {r770["ent"]:.4f}')
assert r675['gini'] < r770['gini'] and r770['ent'] < r675['ent']
assert pairs == 105 and len(disc) == 5 and (67.5, 77.0) in disc
# in every discordant pair entropy prefers the split whose purest child has the smaller minority share
byt = {r['t']: r for r in rows}
purest = lambda r: min(min(c) / sum(c) for c in (r['left'], r['right']))  # noqa: E731
for ta, tb in disc:
    ra_, rb_ = byt[ta], byt[tb]
    ent_pref = ra_ if ra_['ent'] < rb_['ent'] else rb_
    other = rb_ if ent_pref is ra_ else ra_
    assert purest(ent_pref) < purest(other)
# slopes at a pure node: d/dp of 2p(1-p) is 2 at p = 0; of the binary entropy it is log2((1-p)/p) -> infinity
for pp_ in (0.1, 0.01, 0.001):
    print(f'  p = {pp_}: Gini slope {2 - 4 * pp_:.3f}, entropy slope {np.log2((1 - pp_) / pp_):.3f} bits')
# the scaled curves: entropy in bits against twice the Gini index, largest gap over p
pg = np.linspace(0, 1, 100001)[1:-1]
hb = -(pg * np.log2(pg) + (1 - pg) * np.log2(1 - pg))
gap = np.abs(hb - 4 * pg * (1 - pg))
print(f'  largest gap between entropy (bits) and 2 x Gini (scaled to peak 1): {gap.max():.4f} at p = {pg[gap.argmax()]:.4f}')
assert rhu(float(gap.max()), 3) == 0.109 and rhu(float(pg[gap.argmax()]), 2) == 0.10
P2 = {'disc': disc, 'gap': float(gap.max()), 'gap_p': float(pg[gap.argmax()])}

# Problem 1: ordering categories by their class-1 proportion finds the best split; the check of the
# page extended to entropy and to squared error with a numerical outcome, and the three-class case.
print('-- Problem 1: the ordering shortcut, by criterion --')
rng = np.random.default_rng(0)


def ent_counts(c):
    c = np.asarray(c, float)
    c = c[c > 0]
    return float(-(c * np.log(c / c.sum())).sum())


agree_g, agree_e, agree_sq, agree_3, miss_1 = 0, 0, 0, 0, 0
trials = 1000
for _ in range(trials):
    q = 6
    n1 = rng.integers(0, 30, q)
    n0 = rng.integers(1, 30, q)
    subsets = [S for r in range(1, q) for S in itertools.combinations(range(q), r) if 0 in S]

    def crit(S, f):
        S = list(S)
        a = np.array([n0[S].sum(), n1[S].sum()])
        c = np.array([n0.sum() - a[0], n1.sum() - a[1]])
        return f(a) + f(c)

    order = np.argsort(n1 / (n0 + n1), kind='stable')
    for f, name in ((lambda c: c.sum() * gini(c), 'g'), (ent_counts, 'e')):
        brute = min(crit(S, f) for S in subsets)
        srt = min(crit(order[:k], f) for k in range(1, q))
        ok = abs(brute - srt) < 1e-9
        if name == 'g':
            agree_g += ok
        else:
            agree_e += ok
    # a numerical outcome: categories with counts and means, squared error (within-category SS ignored)
    w = rng.integers(1, 30, q).astype(float)
    mu = rng.normal(0, 1, q)

    def sse(S):
        S = list(S)
        T = [i for i in range(q) if i not in S]
        out = 0.0
        for G in (S, T):
            m = (w[G] * mu[G]).sum() / w[G].sum()
            out += (w[G] * (mu[G] - m) ** 2).sum()
        return out

    o2 = np.argsort(mu, kind='stable')
    agree_sq += abs(min(sse(S) for S in subsets) - min(sse(o2[:k]) for k in range(1, q))) < 1e-9
    # three classes: order by the proportion of any one class, best of the three orderings
    cnt = rng.integers(0, 30, (q, 3)) + np.array([1, 0, 0])

    def g3(S):
        S = list(S)
        a = cnt[S].sum(0)
        c = cnt.sum(0) - a
        return a.sum() * gini(a) + c.sum() * gini(c)

    b3 = min(g3(S) for S in subsets)
    s1 = min(g3(np.argsort(cnt[:, 0] / cnt.sum(1), kind='stable')[:j]) for j in range(1, q))
    miss_1 += s1 > b3 + 1e-9
    s3 = min(g3(np.argsort(cnt[:, k] / cnt.sum(1), kind='stable')[:j]) for k in range(3) for j in range(1, q))
    agree_3 += abs(b3 - s3) < 1e-9
print(f'two classes, Gini: {agree_g}/{trials}; two classes, entropy: {agree_e}/{trials}; '
      f'numerical outcome, squared error: {agree_sq}/{trials}; three classes, Gini, best of three orderings: '
      f'{agree_3}/{trials}; three classes, ordering by the first class alone misses the best split in {miss_1}/{trials}')
assert agree_g == trials and agree_e == trials and agree_sq == trials and miss_1 == 352 and agree_3 == trials
P1 = {'three': agree_3, 'miss_1': miss_1}

# Problem 3: the leaf proportions as probabilities, held out (breast cancer, same ten folds)
print('-- Problem 3: probability estimates from leaves --')
cands = [('fully grown', dict()), ('pruned, alpha at the CV optimum', dict(ccp_alpha=float(alphas[ib]))),
         ('depth 4', dict(max_depth=4)), ('depth 2', dict(max_depth=2))]
prob_rows = []
for name, kw in cands:
    pr = np.zeros(len(yb))
    for tr_i, te_i in skf.split(Xb, yb):
        m = DecisionTreeClassifier(random_state=0, **kw).fit(Xb[tr_i], yb[tr_i])
        pr[te_i] = m.predict_proba(Xb[te_i])[:, 1]
    acc_ = float(((pr > 0.5) == yb).mean())
    hard = int(((pr == 0) & (yb == 1)).sum() + ((pr == 1) & (yb == 0)).sum())
    bs = brier_score_loss(yb, pr)
    ll = log_loss(yb, pr) if hard == 0 else float('inf')  # one probability 0 on the true class makes it infinite
    prob_rows.append((name, acc_, bs, ll, hard, int(len(np.unique(pr)))))
    print(f'  {name:32s}: accuracy {acc_:.3f}, Brier {bs:.4f}, log loss {ll:.3f}, '
          f'confidently wrong (probability 0 or 1 on the wrong class) {hard}, distinct probabilities {len(np.unique(pr))}')
PR = {r[0]: r for r in prob_rows}
assert PR['fully grown'][4] == 44 and PR['fully grown'][5] == 2
assert abs(PR['fully grown'][2] - 44 / 569) < 1e-12 and rhu(Fraction(44, 569), 4) == 0.0773
assert rhu(PR['pruned, alpha at the CV optimum'][2], 4) == 0.0631 and PR['pruned, alpha at the CV optimum'][4] == 26
assert rhu(PR['depth 4'][2], 4) == 0.0539 and PR['depth 4'][4] == 16 and rhu(PR['depth 4'][1], 3) == 0.942
assert rhu(PR['depth 2'][2], 4) == 0.0739 and PR['depth 2'][4] == 0 and rhu(PR['depth 2'][3], 3) == 0.281
assert rhu(PR['depth 2'][1], 3) == 0.910
P3 = prob_rows

# ---- Review pass (Dec 2026) ----
# Every number on the page that the blocks above print without asserting, asserted here as printed (rounded half
# up from the unrounded value), and the numbers added in the December revision: the unweighted child average, the
# tests of Gini against entropy on the wines and of pruning on the tumors, the tie at the best pruning size, the
# pure leaves of the depth-2 trees in Problem 3, the bound behind Problem 2, and the likelihood identity checked on
# the warm branch.
print('\n== Review pass (Dec 2026)')
from scipy.stats import binomtest  # noqa: E402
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


# Challenger table, every row and the root
assert rhu(Fraction(7, 23), 4) == 0.3043 and rhu(float(entropy(c0)), 4) == 0.8865
page_rows = {55.0: ((0, 1), (16, 6), 0.2609, 0.3794, 0.8086), 57.5: ((0, 2), (16, 5), 0.2174, 0.3313, 0.7230),
             60.5: ((0, 3), (16, 4), 0.1739, 0.2783, 0.6278), 64.5: ((0, 4), (16, 3), 0.1304, 0.2197, 0.5198),
             66.5: ((1, 4), (15, 3), 0.1739, 0.2870, 0.6657), 67.5: ((4, 4), (12, 3), 0.3043, 0.3826, 0.8186),
             68.5: ((5, 4), (11, 3), 0.3043, 0.3982, 0.8441), 69.5: ((6, 4), (10, 3), 0.3043, 0.4094, 0.8627),
             71.0: ((8, 6), (8, 1), 0.3043, 0.3754, 0.7966), 72.5: ((9, 6), (7, 1), 0.3043, 0.3891, 0.8223),
             74.0: ((10, 6), (6, 1), 0.3043, 0.4006, 0.8440), 75.5: ((11, 7), (5, 0), 0.3043, 0.3720, 0.7545),
             77.0: ((13, 7), (3, 0), 0.3043, 0.3957, 0.8122), 78.5: ((14, 7), (2, 0), 0.3043, 0.4058, 0.8384),
             80.0: ((15, 7), (1, 0), 0.3043, 0.4150, 0.8632)}
assert sorted(page_rows) == [r['t'] for r in rows]
for r in rows:
    lft, rgt, e_, g_, h_ = page_rows[r['t']]
    assert tuple(r['left']) == lft and tuple(r['right']) == rgt, r['t']
    assert (rhu(r['err'], 4), rhu(r['gini'], 4), rhu(r['ent'], 4)) == (e_, g_, h_), r['t']
assert all(abs(r['err'] - 7 / 23) < 1e-12 for r in rows if r['t'] > 67)  # flat at 7/23 above 67 degrees
assert rhu(entropy(best_t['right']), 4) == 0.6292 and rhu(entropy(c0) - best_t['ent'], 4) == 0.3667
assert rhu(min(r['gini'] for r in rp), 4) == 0.3891 and len(rp) == 2
assert rhu(tot, 4) == 5.0526 and abs(tot - 23 * best_t['gini']) < 1e-9 and rhu(float(1 - p_same), 4) == 0.4234
# the one-split tree: every temperature at or below 64.5, the 31 degree forecast included, lands in the pure leaf
assert 31 <= best_t['t'] and best_t['left'] == [0, 4] and temp.min() - 31 == 22
# warm branch: every split keeps 3 errors; the best by Gini (and by entropy) is 69.5
for r in rows_w + rows_wp:
    assert min(r['left']) + min(r['right']) == 3
assert bw['t'] == 69.5 and rhu(bw['gini'], 4) == 0.2429 and rhu(bw['ent'], 4) == 0.5332
assert min(rows_w + rows_wp, key=lambda r: r['ent'])['t'] == 69.5
assert sum(abs(r['gini'] - bw['gini']) < 1e-12 for r in rows_w + rows_wp) == 1
assert rhu(gini(cw), 4) == 0.2659 and rhu(entropy(cw), 4) == 0.6292
# entropy as a log-likelihood, on the warm branch (16 without distress, 3 with)
ll_w = sum(c * np.log(c / cw.sum()) for c in cw if c)
assert abs(cw.sum() * entropy(cw, np.e) + ll_w) < 1e-12 and rhu(float(-ll_w), 4) == 8.2871
print(f'warm branch: 19 x entropy in nats = {cw.sum() * entropy(cw, np.e):.4f} = minus the maximized '
      f'log-likelihood {-ll_w:.4f}')

# Without the size weights: the plain average of the two children's Gini indices
unw = {r['t']: (gini(r['left']) + gini(r['right'])) / 2 for r in rows}
rank_unw = sorted(unw, key=unw.get)
print(f'unweighted average of the children\'s Gini: 80.0 -> {unw[80.0]:.4f} (rank {rank_unw.index(80.0) + 1} of 15; '
      f'weighted {page_rows[80.0][3]}, rank 15); 64.5 -> {unw[64.5]:.4f}; best unweighted {rank_unw[0]}')
assert rhu(unw[80.0], 4) == 0.2169 and rank_unw.index(80.0) == 4 and rank_unw[0] == 64.5
assert max(rows, key=lambda r: r['gini'])['t'] == 80.0
assert all(unw[80.0] < unw[t] for t in (66.5, 67.5, 68.5, 69.5, 71.0, 72.5, 74.0, 75.5, 77.0, 78.5))

# Wine: root, the five best root splits, the depth-2 tree, CV by depth, the entropy tree, the two-input tree
assert cw0.tolist() == [59, 71, 48] and rhu(entropy(cw0), 4) == 1.5668 and rhu(float(np.log2(3)), 4) == 1.5850
assert rhu(Fraction(71, 178), 3) == 0.399 and rhu(Fraction(2, 3), 4) == 0.6667 and rhu(Fraction(2, 3), 3) == 0.667
page_wine = [('proline', 755, 0.4065, [2, 67, 42], [57, 4, 6]), ('color intensity', 3.82, 0.4140, [4, 60, 0], [55, 11, 48]),
             ('alcohol', 12.78, 0.4310, [0, 62, 11], [59, 9, 37]), ('OD280/OD315', 2.115, 0.4377, [0, 7, 45], [59, 64, 3]),
             ('flavanoids', 1.4, 0.4380, [0, 10, 47], [59, 61, 1])]
for (nm, t, g, lft, rgt), (pn, pt, pg_, pl, pr_) in zip(best_rows[:5], page_wine):
    assert nm == pn and abs(t - pt) < 1e-9 and rhu(g, 4) == pg_ and lft == pl and rgt == pr_, nm
tw_counts = [np.round(T.value[k][0] * T.n_node_samples[k]).astype(int).tolist() for k in range(T.node_count)]
assert tw_counts == [[59, 71, 48], [2, 67, 42], [0, 6, 40], [2, 61, 2], [57, 4, 6], [0, 2, 6], [57, 2, 0]]
assert [NW[f] if f >= 0 else None for f in T.feature] == ['proline', 'OD280/OD315', None, None, 'flavanoids', None, None]
assert [rhu(float(T.threshold[k]), 3) for k in (0, 1, 4)] == [755.0, 2.115, 2.165]  # stored as float32 midpoints
assert [rhu(float(a), 3) for a in wine_cv['gini']] == [0.635, 0.814, 0.888, 0.888, 0.888, 0.882]
assert [rhu(float(a), 3) for a in wine_cv['entropy']] == [0.566, 0.852, 0.909, 0.909, 0.909, 0.909]
assert [(NW[te.feature[k]], rhu(float(te.threshold[k]), 3)) for k in range(te.node_count) if te.children_left[k] != -1] \
    == [('flavanoids', 1.575), ('color intensity', 3.825), ('proline', 724.5)]
assert rhu(t2f.score(Xw[:, [12, 11]], yw), 3) == 0.921
assert rhu(float(cross_val_score(DecisionTreeClassifier(max_depth=3, random_state=0), Xw[:, [12, 11]], yw, cv=skf).mean()), 3) == 0.859

# Gini against entropy on the wines: the same ten folds, each wine's held-out prediction under each criterion,
# an exact McNemar test per depth (unit: the wine; wines in one fold share a fitted tree, so they are not fully
# independent), Holm's correction over the six depths. The tests were added after the comparison was first read.
print('-- Gini against entropy on the wines, wine by wine --')
wine_ps, wine_counts = [], []
for d in (1, 2, 3, 4, 5, None):
    rg_ = cross_val_predict(DecisionTreeClassifier(criterion='gini', max_depth=d, random_state=0), Xw, yw, cv=skf) == yw
    re_ = cross_val_predict(DecisionTreeClassifier(criterion='entropy', max_depth=d, random_state=0), Xw, yw, cv=skf) == yw
    g_only, e_only, p_ = mcnemar_exact(rg_, re_)
    wine_ps.append(p_)
    wine_counts.append((int(rg_.sum()), int(re_.sum()), g_only, e_only))
    print(f'  depth {d}: Gini right on {rg_.sum()}, entropy on {re_.sum()} of 178; only Gini {g_only}, only entropy '
          f'{e_only}; exact McNemar p {p_:.4f}')
wine_holm = holm(np.array(wine_ps))
print(f'  Holm-adjusted p over the six depths: {np.round(wine_holm, 4).tolist()}')
assert wine_counts == [(113, 101, 50, 38), (145, 152, 6, 13), (158, 162, 6, 10), (158, 162, 7, 11),
                       (158, 162, 6, 10), (157, 162, 6, 11)]
assert rhu(min(wine_ps), 3) == 0.167 and min(wine_ps) == wine_ps[1] and all(wine_holm == 1.0)
assert rhu(wine_ps[0], 2) == 0.24

# Breast cancer: the fully grown tree, the pruning path, the tie at the best size, and the tested gain of pruning
assert full.get_n_leaves() == 22 and full.get_depth() == 7 and full.score(Xb, yb) == 1.0
assert rhu(float(cv_acc[0]), 3) == 0.923 and leaves[-1] == 2 and rhu(float(cv_acc[-1]), 3) == 0.893
best_tied = [leaves[i] for i in range(len(alphas)) if abs(cv_acc[i] - cv_acc[ib]) < 1e-12]
print(f'leaves at the best same-fold CV accuracy (exact ties): {best_tied}; the first is taken')
assert best_tied == [13, 12]
rn_ = cross_val_predict(gs, Xb, yb, cv=skf) == yb
rf_ = cross_val_predict(DecisionTreeClassifier(random_state=0), Xb, yb, cv=skf) == yb
n_only, f_only, p_prune = mcnemar_exact(rn_, rf_)
print(f'grow-then-prune (nested) right on {rn_.sum()} of 569, fully grown on {rf_.sum()}; only pruned {n_only}, '
      f'only fully grown {f_only}; exact McNemar p {p_prune:.4f} (unit: the tumor)')
assert (int(rn_.sum()), int(rf_.sum()), n_only, f_only) == (531, 525, 11, 5) and rhu(p_prune, 2) == 0.21

# Categorical counts and the check of the article
assert [2 ** (q - 1) - 1 for q in (3, 6, 10, 20)] == [3, 31, 511, 524287] and agree == 1000

# Problem 2: entropy in bits never falls below 4p(1-p) on the grid, so it lies between 4p(1-p) and 4p(1-p) + 0.109
# for every child, hence for every weighted split; entropy can reverse a Gini ordering only when twice the two
# weighted Gini indices differ by less than the largest gap.
low = float((hb - 4 * pg * (1 - pg)).min())
d2g = max(abs(2 * (byt[a]['gini'] - byt[c]['gini'])) for a, c in disc)
print(f'  smallest value of entropy (bits) - 4p(1-p) on the grid: {low:.2e}; largest twice-Gini gap among the '
      f'5 reversed pairs {d2g:.4f} (bound {gap.max():.4f})')
assert low > -1e-12 and d2g < gap.max() and rhu(d2g, 4) == 0.0261
assert rhu(float(np.log2(0.9 / 0.1)), 2) == 3.17 and rhu(float(np.log2(0.99 / 0.01)), 2) == 6.63
# Problem 3: the depth-2 trees have pure leaves too; every certainty they state is right
pr2 = np.zeros(len(yb))
pure2, leaves2 = 0, 0
for tr_i, te_i in skf.split(Xb, yb):
    m2 = DecisionTreeClassifier(random_state=0, max_depth=2).fit(Xb[tr_i], yb[tr_i])
    pr2[te_i] = m2.predict_proba(Xb[te_i])[:, 1]
    leaf_mask = m2.tree_.children_left == -1
    leaves2 += int(leaf_mask.sum())
    pure2 += int((m2.tree_.impurity[leaf_mask] == 0).sum())
cert2 = (pr2 == 0) | (pr2 == 1)
print(f'depth-2 trees over the ten folds: {pure2} pure leaves of {leaves2}; {cert2.sum()} tumors given probability '
      f'exactly 0 or 1 of benign, all {int((pr2 == 0).sum())} at 0, and all malignant: {bool((yb[pr2 == 0] == 0).all())}')
assert (pure2, leaves2, int(cert2.sum()), int((pr2 == 0).sum())) == (3, 40, 42, 42) and (yb[pr2 == 0] == 0).all()
assert rhu(PR['fully grown'][1], 3) == 0.923 and rhu(PR['pruned, alpha at the CV optimum'][1], 3) == 0.937
assert 569 - 44 == int(rf_.sum())
# smaller numbers on the page
assert rhu(best_rows[1][2] - best_rows[0][2], 4) == 0.0075  # proline ahead of color intensity in weighted Gini
assert wine_counts[3 - 1][0] - wine_counts[0][0] == 45 and wine_counts[3 - 1][1] - wine_counts[0][1] == 61
assert max(abs(g_ - e_) for g_, e_, _, _ in wine_counts) == 12
assert rhu(float(gap.max()), 4) == 0.1091 and len(pg) == 99999
assert sorted(np.unique(press).tolist()) == [50.0, 100.0, 200.0]
assert int(tw.apply(Xw[:1])[0]) == 6 and rhu(Fraction(2, 59), 3) == 0.034  # wine 1's leaf: 0.966, 0.034, 0
assert int(round(tw.score(Xw, yw) * 178)) == 164
# ---- Fix round (Dec 2026) ----
# Problem 2 bound in Gini units, and the reversed pairs' largest Gini gap
print(f'  Problem 2 in Gini units: bound {gap.max() / 2:.4f}; reversed pairs within {d2g / 2:.4f}')
assert rhu(float(gap.max()) / 2, 3) == 0.055 and rhu(d2g / 2, 3) == 0.013
# the series proof of entropy >= 4p(1-p): with p = (1 - x)/2, h = 1 - sum x^(2n) / (2n(2n-1)) / ln 2, coefficients sum to ln 2
xs_ = np.array([0.1, 0.5, 0.9, 0.999])
nn_ = np.arange(1, 200001)
ser = np.array([1 - (x_ ** (2 * nn_) / (2 * nn_ * (2 * nn_ - 1))).sum() / np.log(2) for x_ in xs_])
pp2 = (1 - xs_) / 2
hh2 = -(pp2 * np.log2(pp2) + (1 - pp2) * np.log2(1 - pp2))
assert np.allclose(ser, hh2, atol=1e-9) and abs((1 / (2 * nn_ * (2 * nn_ - 1))).sum() - np.log(2)) < 1e-5
# three classes: entropy in bits minus twice the Gini index over a lattice of the simplex, largest at the uniform point
L3 = 600
vals3 = []
for i_ in range(L3 + 1):
    for j_ in range(L3 + 1 - i_):
        q_ = np.array([i_, j_, L3 - i_ - j_], float) / L3
        qq = q_[q_ > 0]
        vals3.append((float(-(qq * np.log2(qq)).sum() - 2 * (1 - (q_ ** 2).sum())), i_, j_))
best3 = max(v_[0] for v_ in vals3)
arg3 = sorted((i_, j_, L3 - i_ - j_) for v_, i_, j_ in vals3 if v_ > best3 - 1e-12)
print(f'  three classes: largest gap between entropy (bits) and twice the Gini index on a {L3}-step lattice '
      f'{best3:.4f} (log2 3 - 4/3 = {np.log2(3) - 4 / 3:.4f}), reached at {arg3} (in 600ths)')
assert arg3 == [(100, 100, 400), (100, 400, 100), (200, 200, 200), (400, 100, 100)] and rhu(best3, 4) == 0.2516
assert abs(best3 - (np.log2(3) - 4 / 3)) < 1e-12
# depth against criterion on the wines: depth 1 against depth 3, same folds, exact McNemar (unit: the wine)
for crit_ in ('gini', 'entropy'):
    r1 = cross_val_predict(DecisionTreeClassifier(criterion=crit_, max_depth=1, random_state=0), Xw, yw, cv=skf) == yw
    r3 = cross_val_predict(DecisionTreeClassifier(criterion=crit_, max_depth=3, random_state=0), Xw, yw, cv=skf) == yw
    o1, o3, pd_ = mcnemar_exact(r1, r3)
    print(f'  {crit_}: depth 1 right on {r1.sum()}, depth 3 on {r3.sum()}; only depth 1 {o1}, only depth 3 {o3}; '
          f'exact McNemar p {pd_:.2e} (unit: the wine)')
    assert pd_ < 0.001
    if crit_ == 'gini':
        D13 = (o1, o3, pd_)
    else:
        D13e = (o1, o3, pd_)
assert D13[:2] == (7, 52) and D13e[:2] == (2, 63) and D13[2] < 1e-8 and D13e[2] < 1e-15
print('review pass (Dec 2026): all asserts passed')
