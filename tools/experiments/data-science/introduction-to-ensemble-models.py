"""Numbers for the Library article introduction-to-ensemble-models.

1. Majority vote of B independent classifiers, each correct with probability p: the exact binomial
   probability that more than half are correct, for several p and odd B (Dietterich's 2000 example,
   21 voters with error 0.3, included as a check).
2. Correlated voters: a simple model in which, with probability rho, all B voters copy one shared
   vote (correct with probability p), and otherwise vote independently. Any two voters' correctness
   then has correlation rho, and the vote's accuracy is rho p + (1 - rho) P(Bin(B, p) > B/2).
3. Breast cancer (Wisconsin diagnostic, load_breast_cancer), stratified 70/30 split
   (train_test_split, random_state=0; the split of random-forests.py): five decision stumps, each on
   one measurement, and their majority vote. Test accuracy of each, the pairwise correlation of
   their correctness on the test set, how often they all agree, and what the binomial formula would
   predict for independent voters with the stumps' mean accuracy.
4. Diabetes study (Efron et al., 2004; original units), split 300 / 142 (train_test_split,
   random_state=0): three regression models (least squares on all ten inputs, 20-nearest-neighbor
   regression on standardized inputs, a depth-3 regression tree) and their average. The ambiguity
   decomposition of Krogh and Vedelsby (1995) checked exactly: ensemble MSE = mean member MSE -
   mean ambiguity.
Writes data/introduction-to-ensemble-models.json for tools/figures/introduction-to-ensemble-models.py.

Run: python tools/experiments/data-science/introduction-to-ensemble-models.py
"""
import os
import sys
from math import comb

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

out = {}


def p_major(B, p):
    """P(more than B/2 of B independent voters are correct), B odd."""
    return sum(comb(B, k) * p ** k * (1 - p) ** (B - k) for k in range(B // 2 + 1, B + 1))


print('=== 1. Majority vote of independent classifiers ===')
Bs = [1, 3, 5, 11, 21, 51, 101]
ps = [0.45, 0.55, 0.6, 0.7]
table = {}
for p in ps:
    row = [p_major(B, p) for B in Bs]
    table[str(p)] = row
    print(f'  p = {p}: ' + ', '.join(f'B={B}: {v:.4f}' for B, v in zip(Bs, row)))
print(f'  Dietterich check, 21 voters with error 0.3: P(majority wrong) = {1 - p_major(21, 0.7):.4f}')
print(f'  three voters with p = 0.7: P = 0.7^3 + 3(0.7^2)(0.3) = {0.7 ** 3:.3f} + {3 * 0.7 ** 2 * 0.3:.3f} '
      f'= {p_major(3, 0.7):.3f}')
for B in (5, 11):
    terms = [(k, comb(B, k), comb(B, k) * 0.7 ** k * 0.3 ** (B - k)) for k in range(B // 2 + 1, B + 1)]
    print(f'  B = {B}, p = 0.7 terms (k, C(B,k), prob): ' + ', '.join(f'({k}, {c}, {v:.4f})' for k, c, v in terms))
curveB = list(range(1, 202, 2))
out['vote'] = {'B': Bs, 'table': table,
               'curveB': curveB, 'curves': {str(p): [p_major(B, p) for B in curveB] for p in ps}}

print('\n=== 2. Correlated voters (p = 0.7) ===')
rhos = [0.0, 0.1, 0.3, 0.6]
corr = {}
for rho in rhos:
    vals = [rho * 0.7 + (1 - rho) * p_major(B, 0.7) for B in curveB]
    corr[str(rho)] = vals
    pick = {B: rho * 0.7 + (1 - rho) * p_major(B, 0.7) for B in (1, 11, 21, 101)}
    print(f'  rho = {rho}: ' + ', '.join(f'B={B}: {v:.4f}' for B, v in pick.items())
          + f'; limit {rho * 0.7 + (1 - rho):.4f}')
# simulation check of the model for one case
rng = np.random.default_rng(742)
R, B, rho = 200_000, 21, 0.3
shared = rng.random(R) < rho
common = rng.random(R) < 0.7
indep = rng.random((R, B)) < 0.7
votes = np.where(shared[:, None], common[:, None], indep)
acc_sim = (votes.sum(1) > B / 2).mean()
c01 = np.corrcoef(votes[:, 0], votes[:, 1])[0, 1]
print(f'  simulation check, B = 21, rho = 0.3, {R} trials (seed 742): vote accuracy {acc_sim:.4f} '
      f'(formula {0.3 * 0.7 + 0.7 * p_major(21, 0.7):.4f}), correlation of two voters {c01:.3f}')
out['corr'] = {'B': curveB, 'curves': corr}

print('\n=== 3. Breast cancer: five stumps and their vote ===')
b = load_breast_cancer()
X, y = b.data, b.target
F = list(b.feature_names)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
chosen = ['worst concave points', 'worst area', 'mean texture', 'worst smoothness', 'mean compactness']
preds, accs, rules = [], [], []
for name in chosen:
    j = F.index(name)
    st = DecisionTreeClassifier(max_depth=1, random_state=0).fit(Xtr[:, [j]], ytr)
    t = st.tree_.threshold[0]
    left_class = int(np.argmax(st.tree_.value[1][0]))
    pr = st.predict(Xte[:, [j]])
    preds.append(pr)
    accs.append((pr == yte).mean())
    rules.append((name, t, 'benign' if left_class == 1 else 'malignant'))
    print(f'  {name}: <= {t:.4f} -> {"benign" if left_class == 1 else "malignant"}; '
          f'test accuracy {(pr == yte).mean():.3f} ({(pr != yte).sum()} errors)')
P = np.array(preds)
correct = (P == yte)
vote = (P.sum(0) >= 3).astype(int)
acc_vote = (vote == yte).mean()
print(f'  majority vote: test accuracy {acc_vote:.3f} ({(vote != yte).sum()} errors of {len(yte)})')
C = np.corrcoef(correct.astype(float))
iu = np.triu_indices(5, 1)
print(f'  pairwise correlation of correctness: mean {C[iu].mean():.3f}, range {C[iu].min():.3f} to {C[iu].max():.3f}')
nc = correct.sum(0)
print(f'  number of stumps correct per test case: ' + ', '.join(f'{k}: {(nc == k).sum()}' for k in range(6)))
allagree = ((P.sum(0) == 0) | (P.sum(0) == 5)).mean()
print(f'  all five agree on {allagree:.3f} of test cases')
pbar = float(np.mean(accs))
print(f'  mean stump accuracy {pbar:.3f}; independent voters with that accuracy would give {p_major(5, pbar):.3f}')
best = max(accs)
print(f'  best single stump {best:.3f}')
# independent voters with the stumps' own (unequal) accuracies: Poisson-binomial distribution
dist = np.array([1.0])
for a in accs:
    dist = np.convolve(dist, [1 - a, a])
print(f'  independent voters with the five stumps\' own accuracies would give {dist[3:].sum():.3f}')
exp_counts = [len(yte) * comb(5, k) * pbar ** k * (1 - pbar) ** (5 - k) for k in range(6)]
print('  expected counts of stumps correct (independent, mean accuracy): '
      + ', '.join(f'{k}: {c:.1f}' for k, c in enumerate(exp_counts))
      + f'; three or more wrong: observed {(nc <= 2).sum()}, expected {sum(exp_counts[:3]):.1f} '
      + f'(with the stumps\' own accuracies {len(yte) * dist[:3].sum():.1f})')
# weighted vote: each stump's vote weighted by the log-odds of its training accuracy
tr_acc, tr_pred = [], []
for name in chosen:
    j = F.index(name)
    st = DecisionTreeClassifier(max_depth=1, random_state=0).fit(Xtr[:, [j]], ytr)
    tr_acc.append(st.score(Xtr[:, [j]], ytr))
wts = np.log(np.array(tr_acc) / (1 - np.array(tr_acc)))
score = (wts[:, None] * np.where(P == 1, 1, -1)).sum(0)
wvote = (score > 0).astype(int)
print(f'  training accuracies {np.round(tr_acc, 3)}; log-odds weights {np.round(wts, 3)}')
print(f'  weighted vote: test accuracy {(wvote == yte).mean():.3f} ({(wvote != yte).sum()} errors)')
print(f'  the two strongest stumps outweigh the other three: {wts[:2].sum():.3f} vs {wts[2:].sum():.3f}')

out['stumps'] = {'names': chosen, 'acc': accs, 'vote': acc_vote, 'corr_mean': C[iu].mean(),
                 'counts': [int((nc == k).sum()) for k in range(6)], 'indep': p_major(5, pbar)}

print('\n=== 4. Diabetes: averaging three regression models (ambiguity decomposition) ===')
Xd, yd, names = diabetes()
Xtr, Xte, ytr, yte = train_test_split(Xd, yd, test_size=142, random_state=0)
models = {
    'least squares': LinearRegression(),
    '20-nearest neighbors': make_pipeline(StandardScaler(), KNeighborsRegressor(20)),
    'depth-3 tree': DecisionTreeRegressor(max_depth=3, random_state=0),
}
fs = []
for k, m in models.items():
    f = m.fit(Xtr, ytr).predict(Xte)
    fs.append(f)
    print(f'  {k}: test MSE {np.mean((f - yte) ** 2):.1f}')
fs = np.array(fs)
fbar = fs.mean(0)
mse_members = ((fs - yte) ** 2).mean(1)
amb = ((fs - fbar) ** 2).mean(1)
e_ens = np.mean((fbar - yte) ** 2)
print(f'  average of the three: test MSE {e_ens:.1f}')
print(f'  mean member MSE {mse_members.mean():.1f}, mean ambiguity {amb.mean():.1f}, '
      f'difference {mse_members.mean() - amb.mean():.1f}')
print(f'  ambiguity per member: ' + ', '.join(f'{a:.1f}' for a in amb))
sd = np.sqrt(np.mean((fs - fbar) ** 2, axis=0))
print(f'  spread of the three predictions per patient: median sd {np.median(sd):.1f}, max {sd.max():.1f}')
rs = 1 - mse_members / np.var(yte)
print(f'  test R^2: members {", ".join(f"{r:.3f}" for r in rs)}; average {1 - e_ens / np.var(yte):.3f}')
pair = fs[:2].mean(0)
pm = ((fs[:2] - yte) ** 2).mean(1)
pa = ((fs[:2] - pair) ** 2).mean(1)
print(f'  average of least squares and nearest neighbors only: test MSE {np.mean((pair - yte) ** 2):.1f} '
      f'(mean member MSE {pm.mean():.1f} - mean ambiguity {pa.mean():.1f}); '
      f'correlation of their errors {np.corrcoef(fs[0] - yte, fs[1] - yte)[0, 1]:.3f}; R^2 {1 - np.mean((pair - yte) ** 2) / np.var(yte):.3f}')
out['amb'] = {'pair': float(np.mean((pair - yte) ** 2)), 'names': list(models), 'mse': mse_members.tolist(), 'amb': amb.tolist(), 'ens': e_ens}

save('introduction-to-ensemble-models', out)
