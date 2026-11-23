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
