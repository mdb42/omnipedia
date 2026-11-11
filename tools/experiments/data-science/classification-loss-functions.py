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
