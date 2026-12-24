"""Numbers for the Library article classification-loss-functions.

Data: Breast Cancer Wisconsin (Diagnostic), malignant = 1, the same stratified split as
binary-classification-metrics.py (two thirds training, one third test, seed 742).

1. Three test masses scored by the three-feature logistic model (penalty=None): their absolute,
   squared (Brier) and log losses.
2. Expected loss of reporting probability r when the true probability is q = 0.7, for the three
   losses (which r minimizes each).
3. Model comparison on training and test sets: accuracy, absolute loss, Brier score, log loss, AUC,
   for (a) the prevalence-only model, (b) logistic regression on 3 features, (c) logistic regression
   on all 30 features without a penalty, (d) the same with scikit-learn's default L2 penalty (C = 1),
   (e) Gaussian naive Bayes on all 30 features; skill scores relative to the prevalence-only model.
4. Rounding the three-feature model's probabilities to 0 or 1: what each loss says.
5. Margin form: the log loss of the three-feature model computed as ln(1 + exp(-m)), with
   m = (2y - 1) z, and the hinge loss on the same scores.
Writes data/classification-loss-functions.json for tools/figures/classification-loss-functions.py.

Run: python tools/experiments/data-science/classification-loss-functions.py
"""
import os
import sys
import warnings

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

warnings.filterwarnings('ignore')
EPS = np.finfo(float).eps                    # clipping used by scikit-learn's log_loss (1.6)


def absl(y, p):
    return np.abs(y - p)


def sq(y, p):
    return (y - p) ** 2


def logl(y, p):
    """Log loss from probabilities, clipped to [EPS, 1 - EPS] as scikit-learn does."""
    p = np.clip(p, EPS, 1 - EPS)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def logl_exact(y, model, XX):
    """Log loss from log-probabilities, without clipping (exact even when p rounds to 0 or 1)."""
    if hasattr(model, 'decision_function'):
        z = model.decision_function(XX)
        return np.where(y == 1, np.logaddexp(0, -z), np.logaddexp(0, z))
    lp = model.predict_log_proba(XX)
    return -np.where(y == 1, lp[:, 1], lp[:, 0])


d = load_breast_cancer()
X, y = d.data, 1 - d.target
names = list(d.feature_names)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=1 / 3, stratify=y, random_state=742)
F3 = [names.index(f) for f in ('mean radius', 'mean texture', 'mean smoothness')]
lr3 = make_pipeline(StandardScaler(), LogisticRegression(penalty=None, max_iter=10000, tol=1e-10)).fit(Xtr[:, F3], ytr)
p3 = lr3.predict_proba(Xte[:, F3])[:, 1]

print('=== 1. Three test masses ===')
picks = []
for target, cls in ((0.3, 0), (0.95, 1), (0.4, 1)):
    idx = np.where(yte == cls)[0]
    i = int(idx[np.argmin(np.abs(p3[idx] - target))])
    picks.append(i)
    print(f'test case {i}: y = {cls}, p = {p3[i]:.4f}; absolute {absl(cls, p3[i]):.4f}, '
          f'squared {sq(cls, p3[i]):.4f}, log {logl(cls, p3[i]):.4f}')
for pp in (0.9, 0.99, 0.999, 0.9999):
    print(f'benign case predicted {pp}: absolute {pp:.3f}, squared {pp**2:.4f}, log {-np.log(1 - pp):.4f}')

print('\n=== 2. Expected loss when the true probability is 0.7 ===')
q = 0.7
r = np.linspace(0.001, 0.999, 999)
E = {'absolute': q * (1 - r) + (1 - q) * r, 'squared': q * (1 - r) ** 2 + (1 - q) * r ** 2,
     'log': -(q * np.log(r) + (1 - q) * np.log(1 - r))}
for k, v in E.items():
    i = int(np.argmin(v))
    print(f'{k}: minimized at r = {r[i]:.3f}; expected loss at r = 0.7: {v[np.argmin(np.abs(r - 0.7))]:.4f}, '
          f'at r = 1 (or 0.999): {v[-1]:.4f}')
print(f'exact: absolute at r=0.7 {q*0.3 + 0.3*0.7:.2f}, at r=1 {0.3:.2f}; squared at 0.7 {q*(1-q):.2f}; '
      f'log at 0.7 {-(q*np.log(q) + (1-q)*np.log(1-q)):.4f}')

print('\n=== 3. Models on training and test sets ===')
models = {
    'prevalence only': None,
    'logistic, 3 features': (lr3, F3),
    'logistic, 30 features, no penalty': (make_pipeline(StandardScaler(), LogisticRegression(penalty=None, max_iter=100000)).fit(Xtr, ytr), None),
    'logistic, 30 features, L2 (C = 1)': (make_pipeline(StandardScaler(), LogisticRegression(max_iter=10000)).fit(Xtr, ytr), None),
    'naive Bayes, 30 features': (make_pipeline(StandardScaler(), GaussianNB()).fit(Xtr, ytr), None),
}
res = {}
for name, m in models.items():
    out = {}
    for split, XX, yy in (('train', Xtr, ytr), ('test', Xte, yte)):
        if m is None:
            pp = np.full(len(yy), ytr.mean())
            le = logl(yy, pp)
        else:
            model, cols = m
            XX = XX[:, cols] if cols else XX
            pp = model.predict_proba(XX)[:, 1]
            le = logl_exact(yy, model, XX)
        out[split] = dict(acc=float(((pp >= 0.5) == yy).mean()), abs=float(absl(yy, pp).mean()),
                          brier=float(sq(yy, pp).mean()), log=float(le.mean()), log_clipped=float(logl(yy, pp).mean()),
                          auc=float(roc_auc_score(yy, pp)) if m is not None else 0.5,
                          maxlog=float(le.max()), medlog=float(np.median(le)))
    res[name] = out
    for split in ('train', 'test'):
        o = out[split]
        print(f'{name:36s} {split:5s}: acc {o["acc"]:.4f}  abs {o["abs"]:.4f}  Brier {o["brier"]:.4f}  '
              f'log {o["log"]:.4f} (clipped {o["log_clipped"]:.4f}, median {o["medlog"]:.4f})  AUC {o["auc"]:.4f}  worst single log loss {o["maxlog"]:.2f}')
ref_b, ref_l = res['prevalence only']['test']['brier'], res['prevalence only']['test']['log']
for name in res:
    o = res[name]['test']
    print(f'  skill vs prevalence-only on test, {name}: Brier {1 - o["brier"] / ref_b:.3f}, log loss {1 - o["log"] / ref_l:.3f}')
print(f'prevalence used: {ytr.mean():.4f}; test entropy of that constant: '
      f'{-(yte.mean() * np.log(ytr.mean()) + (1 - yte.mean()) * np.log(1 - ytr.mean())):.4f}')
m30 = models['logistic, 30 features, no penalty'][0]
p30 = m30.predict_proba(Xte)[:, 1]
ll30 = logl_exact(yte, m30, Xte)
o = np.argsort(-ll30)
print('largest single test log losses, 30 features no penalty:',
      ', '.join(f'{ll30[i]:.2f} (y={yte[i]}, log-odds {m30.decision_function(Xte[i:i+1])[0]:.1f})' for i in o[:5]))
print(f'test log loss without its single worst case: {np.delete(ll30, o[0]).mean():.4f}')
print(f'share of its test log loss from its 5 worst cases: {ll30[o[:5]].sum() / ll30.sum():.3f}')
print(f'coefficient size: largest |coef| no penalty {np.abs(m30[-1].coef_).max():.1f}; '
      f'with L2 {np.abs(models["logistic, 30 features, L2 (C = 1)"][0][-1].coef_).max():.2f}')
# No maximum likelihood estimate exists (separation), so where the fit stops depends on the solver.
m30n = make_pipeline(StandardScaler(), LogisticRegression(penalty=None, solver='newton-cg', max_iter=100000)).fit(Xtr, ytr)
ll30n = logl_exact(yte, m30n, Xte)
print(f'same model with solver newton-cg: test log loss {ll30n.mean():.4f}, worst single log loss {ll30n.max():.2f}')

print('\n=== 4. Rounding the 3-feature probabilities ===')
pr = (p3 >= 0.5).astype(float)
for lab, pp in (('as fitted', p3), ('rounded to 0/1', pr)):
    print(f'{lab:15s}: abs {absl(yte, pp).mean():.4f}  Brier {sq(yte, pp).mean():.4f}  log {logl(yte, pp).mean():.4f}')

print('\n=== 5. Margin form ===')
z = lr3.decision_function(Xte[:, F3])
m = (2 * yte - 1) * z
print(f'mean ln(1 + exp(-m)) {np.mean(np.logaddexp(0, -m)):.4f} vs log loss {logl(yte, p3).mean():.4f}')
print(f'misclassified (m < 0): {(m < 0).sum()}; inside the margin (0 <= m < 1): {((m >= 0) & (m < 1)).sum()}; '
      f'mean hinge loss {np.mean(np.maximum(0, 1 - m)):.4f}')

save('classification-loss-functions', dict(q=q, r=r.tolist(), E={k: v.tolist() for k, v in E.items()}, res=res))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402
from scipy.optimize import minimize_scalar  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: population minimizers of the margin losses at P = 0.7, found numerically and compared with
# the closed forms (log-odds, half the log-odds, 2P - 1, sign).
P = 0.7
cond = {
    'logistic': lambda a: P * math.log1p(math.exp(-a)) + (1 - P) * math.log1p(math.exp(a)),
    'exponential': lambda a: P * math.exp(-a) + (1 - P) * math.exp(a),
    'squared': lambda a: P * (1 - a) ** 2 + (1 - P) * (1 + a) ** 2,
    'hinge': lambda a: P * max(0.0, 1 - a) + (1 - P) * max(0.0, 1 + a),
}
closed = {'logistic': math.log(P / (1 - P)), 'exponential': 0.5 * math.log(P / (1 - P)),
          'squared': 2 * P - 1, 'hinge': 1.0}
for k, fn in cond.items():
    res_k = minimize_scalar(fn, bounds=(-5, 5), method='bounded', options={'xatol': 1e-10})
    print(f'Problem 1: {k:11s} minimizer {res_k.x:.4f} (closed form {closed[k]:.4f}), minimum {res_k.fun:.4f}')
    assert abs(res_k.x - closed[k]) < 1e-4
assert rnd(closed['logistic'], 4) == 0.8473 and rnd(closed['exponential'], 4) == 0.4236
assert rnd(cond['hinge'](1.0), 2) == 0.60 and rnd(cond['exponential'](closed['exponential']), 4) == 0.9165
assert abs(cond['exponential'](closed['exponential']) - 2 * math.sqrt(P * (1 - P))) < 1e-12

# Problem 2: the baseline's scores split into the test set's own uncertainty plus the miscalibration of 0.372.
q_te = 71 / 190
r_tr = 141 / 379
assert int(yte.sum()) == 71 and len(yte) == 190 and int(ytr.sum()) == 141 and len(ytr) == 379
brier_base = q_te * (1 - r_tr) ** 2 + (1 - q_te) * r_tr ** 2
brier_split = (q_te * (1 - q_te), (q_te - r_tr) ** 2)
ll_base = -(q_te * math.log(r_tr) + (1 - q_te) * math.log(1 - r_tr))
ent = -(q_te * math.log(q_te) + (1 - q_te) * math.log(1 - q_te))
kl = q_te * math.log(q_te / r_tr) + (1 - q_te) * math.log((1 - q_te) / (1 - r_tr))
print(f'Problem 2: Brier {brier_base:.4f} = q(1-q) {brier_split[0]:.4f} + (q-r)^2 {brier_split[1]:.6f}; '
      f'log loss {ll_base:.4f} = entropy {ent:.4f} + KL {kl:.6f}')
assert abs(brier_base - math.fsum(brier_split)) < 1e-15 and abs(ll_base - (ent + kl)) < 1e-15
assert rnd(brier_base, 4) == 0.2340 and rnd(brier_split[0], 4) == 0.2340 and rnd(brier_split[1] * 1e6, 2) == 2.73
assert rnd(ll_base, 4) == 0.6609 and rnd(ent, 4) == 0.6609 and rnd(kl * 1e6, 2) == 5.84
assert rnd(1 - 0.0724 / 0.2340, 3) == 0.691 and rnd(1 - 0.2453 / 0.6609, 3) == 0.629

# Problem 3: hinge loss of the three masses, and what rescaling the scores does to hinge and log loss.
for i in picks:
    mi = (2 * yte[i] - 1) * z[i]
    print(f'Problem 3: case {i} y = {yte[i]} p = {p3[i]:.4f} log-odds {z[i]:+.4f} margin {mi:+.4f} '
          f'hinge {max(0.0, 1 - mi):.4f} logistic {math.log1p(math.exp(-mi)):.4f}')
mA, mB, mC = [(2 * yte[i] - 1) * z[i] for i in picks]
assert rnd(mA, 4) == 0.6958 and rnd(max(0.0, 1 - mA), 4) == 0.3042
assert max(0.0, 1 - mB) == 0.0 and rnd(max(0.0, 1 - mC), 4) == 1.5847
scales = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0)
hinge_c = {c_: float(np.mean(np.maximum(0, 1 - c_ * m))) for c_ in scales}
log_c = {c_: float(np.mean(np.logaddexp(0, -c_ * m))) for c_ in scales}
for c_ in scales:
    print(f'  scores times {c_}: mean hinge {hinge_c[c_]:.4f}  mean log loss {log_c[c_]:.4f}  errors {(c_ * m < 0).sum()}')
best_c = minimize_scalar(lambda c_: float(np.mean(np.logaddexp(0, -c_ * m))), bounds=(0.05, 10), method='bounded')
print(f'  test log loss is smallest at scale {best_c.x:.3f}: {best_c.fun:.4f}')
assert rnd(hinge_c[1.0], 4) == 0.2878 and rnd(log_c[1.0], 4) == 0.2453
assert rnd(hinge_c[0.5], 4) == 0.2390 and rnd(hinge_c[8.0], 4) == 1.4040
assert rnd(log_c[0.5], 4) == 0.2409 and rnd(log_c[8.0], 4) == 1.3239
assert rnd(best_c.x, 2) == 0.69 and rnd(best_c.fun, 4) == 0.2300
print('review-pass asserts passed')

print('\n== Page values and paired tests (Dec 2026)')
from scipy import stats  # noqa: E402

# Section 1 and the opening: the three masses, the confidence ladder and the expected losses at q = 0.7,
# rounded as the page prints them.
pA, pB, pC = (p3[i] for i in picks)
assert (rnd(pA, 3), rnd(absl(0, pA), 3), rnd(sq(0, pA), 3), rnd(logl(0, pA), 3)) == (0.333, 0.333, 0.111, 0.405)
assert (rnd(pB, 3), rnd(absl(1, pB), 3), rnd(sq(1, pB), 3), rnd(logl(1, pB), 3)) == (0.952, 0.048, 0.002, 0.049)
assert (rnd(pC, 3), rnd(absl(1, pC), 3), rnd(sq(1, pC), 3), rnd(logl(1, pC), 3)) == (0.358, 0.642, 0.412, 1.028)
assert [rnd(-math.log(1 - pp_), 2) for pp_ in (0.9, 0.99, 0.999, 0.9999)] == [2.30, 4.61, 6.91, 9.21]
assert [rnd(pp_ ** 2, k) for pp_, k in ((0.9, 2), (0.99, 2), (0.999, 3), (0.9999, 4))] == [0.81, 0.98, 0.998, 0.9998]
assert rnd(math.log(10), 2) == 2.30
assert rnd(q * 0.3 + 0.3 * 0.7, 2) == 0.42 and rnd(0.3, 2) == 0.30

# The two model tables, every cell, from the unrounded results.
TEST = {'prevalence only': (0.626, 0.500, 0.4677, 0.2340, 0.6609),
        'logistic, 3 features': (0.911, 0.964, 0.1211, 0.0724, 0.2453),
        'logistic, 30 features, no penalty': (0.921, 0.977, 0.0782, 0.0750, 1.6339),
        'logistic, 30 features, L2 (C = 1)': (0.958, 0.993, 0.0679, 0.0327, 0.1087),
        'naive Bayes, 30 features': (0.905, 0.974, 0.0944, 0.0908, 1.1549)}
TRAIN = {'prevalence only': (0.628, 0.2336, 0.6600),
         'logistic, 3 features': (0.939, 0.0407, 0.1351),
         'logistic, 30 features, no penalty': (1.000, 0.0000, 0.0002),
         'logistic, 30 features, L2 (C = 1)': (0.992, 0.0103, 0.0440),
         'naive Bayes, 30 features': (0.950, 0.0493, 0.4781)}
for name_ in TEST:
    o_, t_ = res[name_]['test'], res[name_]['train']
    assert (rnd(o_['acc'], 3), rnd(o_['auc'], 3), rnd(o_['abs'], 4), rnd(o_['brier'], 4), rnd(o_['log'], 4)) == TEST[name_], name_
    assert (rnd(t_['acc'], 3), rnd(t_['brier'], 4), rnd(t_['log'], 4)) == TRAIN[name_], name_
# The L2 model is the best of the five on every test measure (no ties).
for key_, best_ in (('acc', max), ('auc', max), ('abs', min), ('brier', min), ('log', min)):
    vals_ = [res[n_]['test'][key_] for n_ in TEST]
    assert best_(vals_) == res['logistic, 30 features, L2 (C = 1)']['test'][key_] and len(set(vals_)) == 5, key_

# Rounding, clipping and the skill scores, from unrounded values.
assert rnd(absl(yte, pr).mean(), 4) == 0.0895 and int((pr != yte).sum()) == 17 and rnd(17 / 190, 4) == 0.0895
assert rnd(logl(yte, pr).mean(), 4) == 3.2250 and rnd(-math.log(EPS), 0) == 36
assert rnd(res['logistic, 30 features, no penalty']['test']['log_clipped'], 4) == 0.9452
sk_ = {n_: (1 - res[n_]['test']['brier'] / ref_b, 1 - res[n_]['test']['log'] / ref_l) for n_ in TEST}
assert (rnd(sk_['logistic, 3 features'][0], 3), rnd(sk_['logistic, 3 features'][1], 3)) == (0.691, 0.629)
assert (rnd(sk_['naive Bayes, 30 features'][0], 3), rnd(sk_['naive Bayes, 30 features'][1], 3)) == (0.612, -0.748)

# The unpenalized 30-feature model and the opening's comparison of two classifiers.
ll3_ = logl_exact(yte, lr3, Xte[:, F3])
z30_ = m30.decision_function(Xte)
worst_ = int(np.argmax(ll30))
log10p_ = (-np.logaddexp(0, -z30_[worst_])) / math.log(10)     # log10 of the probability given to "malignant"
print(f'worst case: y = {yte[worst_]}, log-odds {z30_[worst_]:.2f}, log10 of P(malignant) {log10p_:.2f}; '
      f'three-feature total test log loss {ll3_.sum():.2f}, its worst single {ll3_.max():.2f}; '
      f'test log loss ratio to the baseline {res["logistic, 30 features, no penalty"]["test"]["log"] / ref_l:.3f}')
assert yte[worst_] == 1 and rnd(z30_[worst_], 1) == -166.9 and rnd(ll30.max(), 1) == 166.9 and rnd(10 ** (log10p_ + 73), 0) == 3
assert rnd(ll3_.sum(), 1) == 46.6 and ll30.max() > ll3_.sum() and rnd(ll3_.max(), 2) == 4.05
assert rnd(res['logistic, 30 features, no penalty']['test']['log'] / ref_l, 2) == 2.47
assert rnd(np.delete(ll30, worst_).mean(), 3) == 0.759 and rnd(ll30[o[:5]].sum() / ll30.sum(), 3) == 0.765
assert rnd(np.median(ll30), 4) == 0.0
assert rnd(np.abs(m30[-1].coef_).max(), 1) == 29.9
assert rnd(np.abs(models['logistic, 30 features, L2 (C = 1)'][0][-1].coef_).max(), 2) == 1.05
assert rnd(ll30n.max(), 1) == 93.6 and rnd(ll30n.mean(), 3) == 0.906

# Naive Bayes: how many test probabilities, and how many of its errors, lie below 0.01 or above 0.99.
nb_ = models['naive Bayes, 30 features'][0]
pnb_ = nb_.predict_proba(Xte)[:, 1]
ext_ = (pnb_ < 0.01) | (pnb_ > 0.99)
err_ = (pnb_ >= 0.5) != yte
print(f'naive Bayes: {ext_.sum()} of 190 test probabilities below 0.01 or above 0.99; '
      f'{(err_ & ext_).sum()} of its {err_.sum()} errors at that confidence')
assert int(ext_.sum()) == 185 and int(err_.sum()) == 18 and int((err_ & ext_).sum()) == 15

# Problem 1 and Problem 3: the values not asserted above.
assert rnd(cond['logistic'](closed['logistic']), 4) == 0.6109
assert rnd(hinge_c[0.25], 4) == 0.2777 and rnd(hinge_c[2.0], 4) == 0.4283 and rnd(hinge_c[4.0], 4) == 0.7485
assert rnd(log_c[0.25], 4) == 0.3248 and rnd(log_c[2.0], 4) == 0.3703 and rnd(log_c[4.0], 4) == 0.6781
assert rnd(pA, 4) == 0.3327 and rnd(pB, 4) == 0.9518 and rnd(pC, 4) == 0.3579
assert rnd(mB, 4) == 2.9837 and rnd(mC, 4) == -0.5847 and all((c_ * m < 0).sum() == 17 for c_ in scales)


# Paired tests over the 190 test masses (the unit of independence; the training set is fixed), for the five
# comparisons by a proper loss that the page reports, with Holm's correction within that family. A sign-flip
# randomization test of the mean difference (20,000 flips, seed 0) is reported beside the t-test, because a few
# masses carry most of some log-loss differences.
def test_losses(name_):
    m_ = models[name_]
    if m_ is None:
        pp_ = np.full(len(yte), ytr.mean())
        return sq(yte, pp_), logl(yte, pp_)
    model_, cols_ = m_
    XX_ = Xte[:, cols_] if cols_ else Xte
    return sq(yte, model_.predict_proba(XX_)[:, 1]), logl_exact(yte, model_, XX_)


TL = {n_: test_losses(n_) for n_ in TEST}
for n_ in TEST:
    assert abs(TL[n_][0].mean() - res[n_]['test']['brier']) < 1e-12 and abs(TL[n_][1].mean() - res[n_]['test']['log']) < 1e-12


def signflip(dif, n=20000, seed=0):
    rg = np.random.default_rng(seed)
    s = rg.choice(np.array([-1.0, 1.0]), size=(n, len(dif)))
    sim = np.abs(s @ dif) / len(dif)
    return (1 + int((sim >= abs(dif.mean()) - 1e-15).sum())) / (n + 1)


FAMILY = [('logistic, 30 features, L2 (C = 1)', 'logistic, 3 features', 'Brier'),
          ('logistic, 30 features, L2 (C = 1)', 'logistic, 3 features', 'log'),
          ('naive Bayes, 30 features', 'prevalence only', 'Brier'),
          ('logistic, 30 features, no penalty', 'prevalence only', 'log'),
          ('naive Bayes, 30 features', 'prevalence only', 'log')]
raw_, flip_, lower_ = [], [], []
for a_, b_, meas_ in FAMILY:
    k_ = 0 if meas_ == 'Brier' else 1
    dif_ = TL[a_][k_] - TL[b_][k_]
    raw_.append(float(stats.ttest_rel(TL[a_][k_], TL[b_][k_]).pvalue))
    flip_.append(signflip(dif_))
    lower_.append(int((dif_ < 0).sum()))
order_ = np.argsort(raw_)
holm_ = [0.0] * len(raw_)
run_ = 0.0
for rank_, j_ in enumerate(order_):
    run_ = max(run_, min(1.0, (len(raw_) - rank_) * raw_[j_]))
    holm_[j_] = run_
for (a_, b_, meas_), pr_, ph_, pf_, lo_ in zip(FAMILY, raw_, holm_, flip_, lower_):
    k_ = 0 if meas_ == 'Brier' else 1
    print(f'  {meas_:5s} {a_} - {b_}: mean difference {TL[a_][k_].mean() - TL[b_][k_].mean():+.4f}; '
          f'paired t p = {pr_:.3g} (Holm {ph_:.3g}); sign-flip p = {pf_:.3g}; first lower on {lo_} of 190')
assert rnd(raw_[0], 4) == 0.0016 and rnd(raw_[1], 4) == 0.0007 and raw_[2] < 0.001
assert rnd(raw_[3], 2) == 0.28 and rnd(raw_[4], 2) == 0.14
assert holm_[0] < 0.01 and holm_[1] < 0.01 and holm_[2] < 0.001 and rnd(holm_[3], 2) == 0.28 and rnd(holm_[4], 2) == 0.28
assert flip_[0] < 0.01 and flip_[1] < 0.01 and flip_[2] < 0.001 and flip_[3] > 0.05 and flip_[4] > 0.05
assert lower_[3] == 174 and lower_[4] == 172
print('page-value asserts passed')
# Added with the page text: the five costliest errors of the unpenalized model, and the hinge range in Problem 3.
assert all(ll30[i_] > 15 for i_ in o[:5]) and all((p30[i_] >= 0.5) != yte[i_] for i_ in o[:5]) and math.exp(-15) < 1e-6
assert 5.5 < hinge_c[8.0] / hinge_c[0.5] < 6 and min(hinge_c.values()) == hinge_c[0.5] and max(hinge_c.values()) == hinge_c[8.0]   # 'almost six'
print('added asserts passed')
assert rnd(EPS * 1e16, 1) == 2.2
assert rnd(-math.log(1 - 0.9999) / -math.log(1 - 0.9), 1) == 4.0 and 1 < 0.9999 ** 2 / 0.9 ** 2 < 1.25   # quadruples; under a quarter
print('final asserts passed')

print('\n== Fix round: every comparison by a proper loss that the page states (Dec 2026)')
# Chosen after the exploratory run of the first version: all 15 comparisons by the Brier score or the log loss
# that the page's text states, each by the paired t-test and by the sign-flip test (20,000 flips, seed 0), with
# Holm's correction applied separately for each test over the 15. The unit is the test mass.
from pathlib import Path  # noqa: E402

SHORT = {'prevalence only': 'prevalence only', 'logistic, 3 features': 'logistic, 3 features',
         'logistic, 30 features, no penalty': 'logistic, 30, no penalty',
         'logistic, 30 features, L2 (C = 1)': 'logistic, 30, L2', 'naive Bayes, 30 features': 'naive Bayes, 30'}
L2N, F3N, NPN, NBN, PRN = ('logistic, 30 features, L2 (C = 1)', 'logistic, 3 features',
                           'logistic, 30 features, no penalty', 'naive Bayes, 30 features', 'prevalence only')
FAM2 = [(L2N, PRN, 'Brier'), (L2N, PRN, 'log'), (L2N, F3N, 'Brier'), (L2N, F3N, 'log'),
        (L2N, NPN, 'Brier'), (L2N, NPN, 'log'), (L2N, NBN, 'Brier'), (L2N, NBN, 'log'),
        (F3N, NPN, 'Brier'), (F3N, NPN, 'log'), (F3N, NBN, 'Brier'), (F3N, NBN, 'log'),
        (NBN, PRN, 'Brier'), (NPN, PRN, 'log'), (NBN, PRN, 'log')]


def holm(ps):
    out, run = [0.0] * len(ps), 0.0
    for rank, j in enumerate(np.argsort(ps)):
        run = max(run, min(1.0, (len(ps) - rank) * ps[j]))
        out[j] = run
    return out


def fmt_p(v):
    return '< 0.001' if v < 0.001 else f'{rnd(v, 3):.3f}'


t2, f2, d2, low2, big2 = [], [], [], [], []
for a_, b_, meas_ in FAM2:
    k_ = 0 if meas_ == 'Brier' else 1
    dif_ = TL[a_][k_] - TL[b_][k_]
    t2.append(float(stats.ttest_rel(TL[a_][k_], TL[b_][k_]).pvalue))
    f2.append(signflip(dif_))
    d2.append(float(dif_.mean()))
    low2.append(int((dif_ < 0).sum()))
    big2.append(float(dif_[np.argmax(np.abs(dif_))] / len(dif_)))   # the largest single mass's share of the mean
ht2, hf2 = holm(t2), holm(f2)
rows2 = []
for (a_, b_, meas_), d_, t_, ht_, f_, hf_, lo_, bg_ in zip(FAM2, d2, t2, ht2, f2, hf2, low2, big2):
    row = (f'| {SHORT[a_]} − {SHORT[b_]} | {meas_} | {rnd(d_, 4):+.4f} | {fmt_p(t_)} | {fmt_p(ht_)} | '
           f'{fmt_p(f_)} | {fmt_p(hf_)} |')
    rows2.append(row)
    print(f'{row}   first lower on {lo_}; largest single mass contributes {bg_:+.3f} of the mean')
page_ = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'classification-loss-functions.md').read_text(encoding='utf-8')
for row in rows2:
    assert row in page_, row
# Verdicts at 0.05 after Holm: both tests agree on 13 of 15; they disagree on the two log-loss comparisons with
# the unpenalized model, where one mass (the log-odds -166.9 case) carries most of the mean difference.
agree_ = [(ht_ < 0.05) == (hf_ < 0.05) for ht_, hf_ in zip(ht2, hf2)]
assert sum(agree_) == 13 and [FAM2[i] for i in range(15) if not agree_[i]] == [(L2N, NPN, 'log'), (F3N, NPN, 'log')]
assert ht2[5] > 0.05 and hf2[5] < 0.01 and ht2[9] > 0.05 and hf2[9] < 0.05
assert rnd(big2[5], 3) == -0.864 and rnd(d2[5], 3) == -1.525 and rnd(big2[9], 3) == -0.878 and rnd(d2[9], 3) == -1.389
assert rnd(big2[13], 3) == 0.873 and rnd(d2[13], 3) == 0.973 and low2[13] == 174 and low2[14] == 172
assert all(ht2[i] < 0.05 and hf2[i] < 0.05 for i in (0, 1, 2, 3, 4, 6, 7, 11, 12))
assert all(ht2[i] > 0.05 and hf2[i] > 0.05 for i in (8, 10, 13, 14))
assert rnd(t2[8], 2) == 0.89 and rnd(t2[10], 2) == 0.32 and rnd(t2[13], 2) == 0.28 and rnd(t2[14], 2) == 0.14
# Accuracy: the unpenalized model is right on two more test masses than the three-feature model.
assert round(190 * res[NPN]['test']['acc']) - round(190 * res[F3N]['test']['acc']) == 2
print('fix-round asserts passed')
