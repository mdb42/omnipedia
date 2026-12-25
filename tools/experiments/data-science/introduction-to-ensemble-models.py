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

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float (or Fraction)."""
    d = Decimal(v.numerator) / Decimal(v.denominator) if isinstance(v, Fraction) else Decimal(float(v))
    return float(d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Body: the shared-vote model. P(both right) = rho p + (1 - rho) p^2, so the covariance of two voters'
# correctness is rho p (1 - p) and the correlation is rho; exact for p = 0.7, rho = 0.3.
p_, rho_ = Fraction(7, 10), Fraction(3, 10)
both = rho_ * p_ + (1 - rho_) * p_ ** 2
cov = both - p_ ** 2
assert cov == rho_ * p_ * (1 - p_) and cov / (p_ * (1 - p_)) == rho_
print(f'Shared-vote model, p = 0.7, rho = 0.3: P(both right) = {both} = {float(both)}, '
      f'covariance {cov} = rho p (1 - p), correlation {cov / (p_ * (1 - p_))}')
# exact majority probability for 21 voters and the ceiling
pm21 = sum((comb(21, k) * p_ ** k * (1 - p_) ** (21 - k) for k in range(11, 22)), Fraction(0))
acc21 = rho_ * p_ + (1 - rho_) * pm21
assert rnd(acc21, 4) == 0.8915 and rho_ * p_ + (1 - rho_) == Fraction(91, 100)
# the three ceilings quoted in the body
assert [rnd(r * p_ + 1 - r, 2) for r in (Fraction(1, 10), Fraction(3, 10), Fraction(6, 10))] == [0.97, 0.91, 0.82]
assert rnd(1 - sum((comb(21, k) * p_ ** k * (1 - p_) ** (21 - k) for k in range(11, 22)), Fraction(0)), 4) == 0.0264

# Worked problem 1: Hoeffding's inequality proves the limit of the majority vote and gives a rate.
# P(majority wrong) = P(S <= B/2) <= exp(-2 B (p - 1/2)^2) for independent voters with p > 1/2.
print('Problem 1: Hoeffding bound on the error of a majority vote, p = 0.7')
wp1 = {}
for Bv in (5, 21, 101):
    exact = 1 - sum((comb(Bv, k) * p_ ** k * (1 - p_) ** (Bv - k) for k in range(Bv // 2 + 1, Bv + 1)), Fraction(0))
    bound = math.exp(-2 * Bv * 0.2 ** 2)
    assert float(exact) <= bound
    wp1[Bv] = (exact, bound)
    print(f'  B = {Bv}: exact error {float(exact):.6f}, bound {bound:.6f}')
assert rnd(wp1[21][0], 4) == 0.0264 and rnd(wp1[21][1], 4) == 0.1864
assert rnd(wp1[101][1], 6) == 0.000310 and rnd(wp1[5][1], 4) == 0.6703 and rnd(wp1[5][0], 4) == 0.1631
assert f'{float(wp1[101][0]):.2e}' == '1.29e-05'
print(f'  exact error at B = 101: {float(wp1[101][0]):.3e}')
# smallest odd B for which the bound, and the exact error, fall below 0.01
B_bound = next(Bv for Bv in range(1, 400, 2) if math.exp(-2 * Bv * 0.04) < 0.01)
B_exact = next(Bv for Bv in range(1, 400, 2)
               if 1 - sum((comb(Bv, k) * p_ ** k * (1 - p_) ** (Bv - k) for k in range(Bv // 2 + 1, Bv + 1)),
                          Fraction(0)) < Fraction(1, 100))
print(f'  error below 0.01: guaranteed by the bound from B = {B_bound}; exactly from B = {B_exact}')
assert (B_bound, B_exact) == (59, 31)

# Worked problem 2: the weighted vote with the prior and with class-dependent accuracies.
print('Problem 2: weighted votes of the five stumps')
yte_d = yte  # the diabetes test outcomes, kept for Problem 3
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)  # breast cancer again
Ptr = []
for name in chosen:
    j = F.index(name)
    st = DecisionTreeClassifier(max_depth=1, random_state=0).fit(Xtr[:, [j]], ytr)
    Ptr.append(st.predict(Xtr[:, [j]]))
    assert np.array_equal(st.predict(Xte[:, [j]]), P[chosen.index(name)])
Ptr = np.array(Ptr)
n_b, n_m = int((ytr == 1).sum()), int((ytr == 0).sum())
prior = math.log(n_b / n_m)
print(f'  training tumors: {n_b} benign, {n_m} malignant; prior log-odds ln({n_b}/{n_m}) = {prior:.4f}')
assert (n_b, n_m) == (250, 148)
sym = np.array([wts[k] * np.where(P[k] == 1, 1, -1) for k in range(5)])
score_sym = sym.sum(0)
err_sym = int(((score_sym > 0).astype(int) != yte).sum())
err_sym_prior = int(((score_sym + prior > 0).astype(int) != yte).sum())
# class-dependent: log P(vote | benign) - log P(vote | malignant), estimated on the training tumors
llr_b, llr_m = [], []
for k in range(5):
    a_bb = np.mean(Ptr[k][ytr == 1] == 1)   # votes benign given benign (specificity for malignant)
    a_bm = np.mean(Ptr[k][ytr == 0] == 1)   # votes benign given malignant
    llr_b.append(math.log(a_bb / a_bm))
    llr_m.append(math.log((1 - a_bb) / (1 - a_bm)))
    print(f'  {chosen[k]}: P(votes benign | benign) {a_bb:.3f}, P(votes benign | malignant) {a_bm:.3f}; '
          f'weight for a benign vote {llr_b[-1]:+.3f}, for a malignant vote {llr_m[-1]:+.3f}')
score_nb = np.array([np.where(P[k] == 1, llr_b[k], llr_m[k]) for k in range(5)]).sum(0)
err_nb_noprior = int(((score_nb > 0).astype(int) != yte).sum())
err_nb = int(((score_nb + prior > 0).astype(int) != yte).sum())
print(f'  symmetric weights: {err_sym} errors without the prior, {err_sym_prior} with it')
print(f'  class-dependent weights: {err_nb_noprior} errors without the prior, {err_nb} with it')
assert err_sym == 14 and err_sym_prior == 14 and err_nb_noprior == 12 and err_nb == 15
assert rnd(prior, 4) == 0.5242
# no symmetric vote total lies within the prior of zero, so adding the prior flips no decision
assert not np.any((score_sym > -prior) & (score_sym <= 0)) and not np.any(np.abs(score_sym) < prior)
# the strong stumps call few benign training tumors malignant: 2.8% and 2.4%
assert [rnd(100 * np.mean(Ptr[k][ytr == 1] == 0), 1) for k in (0, 1)] == [2.8, 2.4]
assert [rnd(v, 3) for v in llr_b] == [1.878, 1.837, 1.027, 0.836, 1.738]
assert [rnd(v, 3) for v in llr_m] == [-3.415, -3.561, -1.026, -0.986, -1.316]
wp2 = {'prior': prior, 'sym_prior': err_sym_prior, 'nb': err_nb, 'nb_noprior': err_nb_noprior,
       'llr_b': llr_b, 'llr_m': llr_m}

# Worked problem 3: when does the average of two models beat the better one?
# MSE(avg) = (E1 + E2)/2 - D/4 with D the mean squared difference of the two predictions, so the
# average beats the better model (E1 <= E2) exactly when D > 2 (E2 - E1).
print('Problem 3: averaging two models on the diabetes test patients')
yte = yte_d
E = [float(np.mean((fs[k] - yte) ** 2)) for k in range(3)]
wp3 = {}
for a, b in ((0, 1), (0, 2), (1, 2)):
    D = float(np.mean((fs[a] - fs[b]) ** 2))
    avg = float(np.mean(((fs[a] + fs[b]) / 2 - yte) ** 2))
    assert abs(avg - ((E[a] + E[b]) / 2 - D / 4)) < 1e-6
    lo, hi = min(E[a], E[b]), max(E[a], E[b])
    beats = D > 2 * (hi - lo)
    assert beats == (avg < lo)
    ea, eb = fs[a] - yte, fs[b] - yte
    C = float(np.mean(ea * eb))
    w = (E[b] - C) / (E[a] + E[b] - 2 * C)
    best = float(np.mean((w * fs[a] + (1 - w) * fs[b] - yte) ** 2))
    names3 = list(models)
    wp3[(a, b)] = (D, avg, 2 * (hi - lo), w, best)
    print(f'  {names3[a]} + {names3[b]}: D = {D:.1f}, 2(E2 - E1) = {2 * (hi - lo):.1f}, average MSE {avg:.1f} '
          f'(better model {lo:.1f}); beats it: {beats}; best weight on the first {w:.3f}, MSE {best:.1f}')
assert rnd(wp3[(0, 1)][0], 1) == 487.6 and rnd(wp3[(0, 1)][2], 1) == 175.0 and rnd(wp3[(0, 1)][1], 1) == 3008.0
assert rnd(wp3[(0, 1)][3], 3) == 0.590 and rnd(wp3[(0, 1)][4], 1) == 3004.1
assert rnd(wp3[(0, 2)][0], 1) == 1436.9 and rnd(wp3[(0, 2)][2], 1) == 2402.7 and rnd(wp3[(0, 2)][1], 1) == 3327.6
assert rnd(wp3[(0, 2)][3], 3) == 0.918 and rnd(wp3[(0, 2)][4], 1) == 3076.5
print('Review pass checks passed.')

# ---- Review pass (Dec 2026): values the revised page states, and tests of each combination ----
# Appended in the Machine Learning part 4 revision. The tests were chosen after the numbers had been
# seen. Family (declared on the page): the six comparisons the page draws between a combination and
# its best member or between the two votes; Holm's correction within it.
print('\n== Review pass (Dec 2026)')
from scipy.stats import binomtest, ttest_rel  # noqa: E402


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


# Section 1 and 2 values on the page (table, worked sums, simulation)
assert [rnd(table[str(p)][Bs.index(B)], 4) for p in ps for B in (5, 11, 21, 101)] == [
    0.4069, 0.3669, 0.3210, 0.1562, 0.5931, 0.6331, 0.6790, 0.8438,
    0.6826, 0.7535, 0.8256, 0.9791, 0.8369, 0.9218, 0.9736, 1.0000]
assert rnd(p_major(3, 0.7), 3) == 0.784 and rnd(0.7 ** 3, 3) == 0.343 and rnd(3 * 0.49 * 0.3, 3) == 0.441
assert rnd(comb(11, 8) * 0.7 ** 8 * 0.3 ** 3, 4) == 0.2568
assert rnd(acc_sim, 4) == 0.8917 and rnd(c01, 3) == 0.302

# Section 3: the five stumps on the 171 test tumors (breast cancer split again)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
right = P == yte
assert [round(float(r[1]), 4) for r in rules] == [0.1423, 874.85, 19.365, 0.1364, 0.0976]
assert [rnd(a, 3) for a in accs] == [0.901, 0.906, 0.725, 0.702, 0.749]
assert [int((~r).sum()) for r in right] == [17, 16, 47, 51, 43]
assert rnd(acc_vote, 3) == 0.889 and int((vote != yte).sum()) == 19 and len(yte) == 171
assert rnd(pbar, 3) == 0.796 and rnd(p_major(5, pbar), 3) == 0.939 and rnd(dist[3:].sum(), 3) == 0.945
Cs = np.corrcoef(right.astype(float))
assert rnd(Cs[iu].mean(), 3) == 0.115 and rnd(Cs[iu].min(), 3) == -0.144 and rnd(Cs[iu].max(), 3) == 0.438
assert int((nc <= 2).sum()) == 19 and rnd(sum(exp_counts[:3]), 1) == 10.4 and rnd(len(yte) * dist[:3].sum(), 1) == 9.4
assert [rnd(v, 2) for v in wts] == [2.54, 2.54, 1.03, 0.95, 1.41]
assert rnd(wts[:2].sum(), 2) == 5.09 and rnd(wts[2:].sum(), 2) == 3.39
assert int((wvote != yte).sum()) == 14 and rnd((wvote == yte).mean(), 3) == 0.918
# The two votes differ only where the two strong stumps agree and all three weak stumps vote the other
# way; on the test tumors that happens 5 times, the strong stumps are right each time, and the
# weighted vote is right on exactly those 5 tumors and wrong on none the plain vote gets right.
outvoted = (P[0] == P[1]) & (P[2:] != P[0]).all(0)
assert int(outvoted.sum()) == 5 and bool((right[0] & right[1])[outvoted].all())
assert np.array_equal((wvote != vote), outvoted)
print(f'tumors on which the three weak stumps outvote the two strong ones: {int(outvoted.sum())}, '
      f'all with both strong stumps right')
t_vote = mcnemar_exact(vote == yte, right[1])      # plain vote against the best stump (worst area)
t_wvote = mcnemar_exact(wvote == yte, right[1])    # weighted vote against the best stump
t_wv_v = mcnemar_exact(wvote == yte, vote == yte)  # weighted against plain vote
print(f'McNemar (unit: tumor): vote vs worst area {t_vote}; weighted vs worst area {t_wvote}; '
      f'weighted vs vote {t_wv_v}')
assert t_vote[:2] == (11, 14) and t_wvote[:2] == (11, 9) and t_wv_v[:2] == (5, 0)

# Section 4: the diabetes averages against least squares, the best member (paired t, unit: patient)
yte = yte_d
se = (fs - yte) ** 2
avg_pair = ((fs[0] + fs[1]) / 2 - yte) ** 2
avg_three = (fs.mean(0) - yte) ** 2
avg_lt = ((fs[0] + fs[2]) / 2 - yte) ** 2
assert [rnd(v, 1) for v in mse_members] == [3086.1, 3173.6, 4287.5] and rnd(e_ens, 1) == 3136.5
assert [rnd(v, 3) for v in 1 - mse_members / np.var(yte)] == [0.420, 0.404, 0.195]
assert rnd(1 - e_ens / np.var(yte), 3) == 0.411 and rnd(1 - avg_pair.mean() / np.var(yte), 3) == 0.435
assert rnd(mse_members.mean(), 1) == 3515.8 and rnd(amb.mean(), 1) == 379.3
assert abs(e_ens - (mse_members.mean() - amb.mean())) < 1e-9
assert rnd(pm.mean(), 1) == 3129.9 and rnd(pa.mean(), 1) == 121.9
assert rnd(np.corrcoef(fs[0] - yte, fs[1] - yte)[0, 1], 3) == 0.927
# beats the best member exactly when the ambiguity exceeds the members' mean excess error over the best
ex3, ex2 = mse_members.mean() - mse_members.min(), pm.mean() - pm.min()
print(f'mean excess over the best member: three models {ex3:.1f} (ambiguity {amb.mean():.1f}); '
      f'least squares and nearest neighbors {ex2:.1f} (ambiguity {pa.mean():.1f})')
assert rnd(ex3, 1) == 429.6 and rnd(ex2, 1) == 43.7 and ex3 > amb.mean() and ex2 < pa.mean()
t_pair = (float((avg_pair - se[0]).mean()), float(ttest_rel(avg_pair, se[0]).pvalue), int((avg_pair < se[0]).sum()))
t_three = (float((avg_three - se[0]).mean()), float(ttest_rel(avg_three, se[0]).pvalue), int((avg_three < se[0]).sum()))
t_lt = (float((avg_lt - se[0]).mean()), float(ttest_rel(avg_lt, se[0]).pvalue), int((avg_lt < se[0]).sum()))
print(f'paired t on squared errors against least squares (mean difference, p, patients lower of 142): '
      f'pair {t_pair}; three {t_three}; least squares and tree {t_lt}')
assert [rnd(t_pair[0], 1), rnd(t_three[0], 1), rnd(t_lt[0], 1)] == [-78.2, 50.3, 241.5]
assert (t_pair[2], t_three[2], t_lt[2]) == (74, 76, 70)
fam = ['vote vs best stump', 'weighted vote vs best stump', 'weighted vote vs vote',
       'least squares + neighbors vs least squares', 'three vs least squares', 'least squares + tree vs least squares']
raw = [t_vote[2], t_wvote[2], t_wv_v[2], t_pair[1], t_three[1], t_lt[1]]
adj = holm(raw)
for nm, r_, a_ in zip(fam, raw, adj):
    print(f'  {nm}: p = {r_:.4f}, Holm {a_:.3f}')
assert [rnd(v, 2) for v in raw] == [0.69, 0.82, 0.06, 0.43, 0.71, 0.16] and rnd(raw[2], 4) == 0.0625
assert rnd(adj[2], 3) == 0.375 and rnd(adj[5], 2) == 0.79 and min(adj) > 0.3
assert all(a == 1.0 for a in (adj[0], adj[1], adj[3], adj[4]))
print('Review pass (Dec 2026) checks passed.')
# Worked problem 1 ratios and the threshold stated on the page
assert round(wp1[21][1] / float(wp1[21][0])) == 7 and round(wp1[101][1] / float(wp1[101][0])) == 24
assert rnd(math.log(100) / 0.08, 1) == 57.6
# the shared-vote vote at 21 voters against its ceiling, p = 0.7, rho = 0.3
assert rnd(Fraction(91, 100) - acc21, 4) == 0.0185
print('Review pass (Dec 2026) ratio checks passed.')

# ---- Fix round (Dec 2026) ----
# (a) A deterministic example (the site's construction): ten equally likely cases, three voters each
# right on six. A: cases 1-6; B: 1-4 and 7-8; C: 1-4 and 9-10. Each is accurate (0.6), their error sets
# differ (each pair shares two errors), the majority is right on 4 of 10, and no weighted vote of the
# three with positive weights beats the best member.
cases = np.arange(1, 11)
A_ = np.isin(cases, [1, 2, 3, 4, 5, 6]); B_ = np.isin(cases, [1, 2, 3, 4, 7, 8]); C_ = np.isin(cases, [1, 2, 3, 4, 9, 10])
three = np.array([A_, B_, C_])
assert [float(v.mean()) for v in three] == [0.6, 0.6, 0.6]
assert float((three.sum(0) >= 2).mean()) == 0.4
errs = [set(cases[~v]) for v in three]
assert len({frozenset(e) for e in errs}) == 3 and all(len(errs[i] & errs[j]) == 2 for i, j in ((0, 1), (0, 2), (1, 2)))
# two classes: a voter right on a case votes the true class, a wrong voter the other; weighted vote right
# when the weight of right voters exceeds half the total. Exhaustive over a grid and random weights.
rng_w = np.random.default_rng(0)
grid = [np.array(w, float) for w in np.ndindex(9, 9, 9) if min(w) > 0]
best_w = 0.0
for w in grid + [rng_w.random(3) + 1e-9 for _ in range(20000)]:
    acc_w = float(((w[:, None] * three).sum(0) > w.sum() / 2).mean())
    best_w = max(best_w, acc_w)
assert best_w == 0.6
print(f'three-voter example: members 0.6 each, majority {float((three.sum(0) >= 2).mean())}, '
      f'best weighted vote over {len(grid) + 20000} weightings {best_w}')

# (b) Family of seven: add the class-dependent vote without the prior (Problem 2) against the best stump.
yte_bc = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)[3]
nb_noprior = ((score_nb > 0).astype(int) == yte_bc)
nb_prior = ((score_nb + prior > 0).astype(int) == yte_bc)
sym_right = ((score_sym > 0).astype(int) == yte_bc)
t_nb = mcnemar_exact(nb_noprior, right[1])
assert t_nb[:2] == (10, 6) and rnd(t_nb[2], 2) == 0.45
raw7 = raw + [t_nb[2]]
adj7 = holm(raw7)
print('family of seven, Holm: ' + ', '.join(f'{nm}: {r_:.4f} -> {a_:.4f}'
      for nm, r_, a_ in zip(fam + ['class-dependent vote vs best stump'], raw7, adj7)))
assert [rnd(a, 4) for a in adj7] == [1.0, 1.0, 0.4375, 1.0, 1.0, rnd(adj7[5], 4), 1.0]
assert rnd(adj7[5], 2) == 0.95
# (c) Problem 2 rules among themselves (outside the family, chosen after the counts were seen)
p2a = mcnemar_exact(nb_noprior, nb_prior)
p2b = mcnemar_exact(sym_right, nb_prior)
p2c = mcnemar_exact(nb_noprior, sym_right)
print(f'Problem 2 McNemar: no prior vs prior {p2a}; symmetric vs class-dependent with prior {p2b}; '
      f'class-dependent no prior vs symmetric {p2c}')
assert p2a[:2] == (4, 1) and rnd(p2a[2], 3) == 0.375
assert p2b[:2] == (2, 1) and p2b[2] == 1.0
assert p2c[:2] == (5, 3) and rnd(p2c[2], 2) == 0.73
# (d) 19 or more vote errors in 171 under independence (tumors independent, accuracies fixed)
from scipy.stats import binom  # noqa: E402
q_own, q_mean = 1 - dist[3:].sum(), 1 - p_major(5, pbar)
tail_own, tail_mean = binom.sf(18, 171, q_own), binom.sf(18, 171, q_mean)
print(f'P(19 or more vote errors of 171) under independence: own accuracies {tail_own:.4f}, mean {tail_mean:.4f}')
assert rnd(tail_own, 4) == 0.0028 and rnd(tail_mean, 4) == 0.0081
print('Fix round (Dec 2026) checks passed.')
