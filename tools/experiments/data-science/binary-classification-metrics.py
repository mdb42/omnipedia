"""Numbers for the Library article binary-classification-metrics.

Data:
- The 23 shuttle flights before the Challenger accident (see dsdata.py), for a ROC curve and AUC
  small enough to compute by hand. The score is the fitted logistic model of the article
  logistic-regression, which ranks flights by temperature (colder = higher risk).
- The Breast Cancer Wisconsin (Diagnostic) data (Wolberg, Mangasarian, Street and Street, 1995;
  UCI; shipped with scikit-learn as load_breast_cancer): 569 fine-needle aspirates of breast
  masses, 212 malignant and 357 benign, with 30 features computed from digitized images of the
  cell nuclei. Malignant is coded 1 (scikit-learn codes it 0).

1. Challenger: ROC points at each distinct temperature cutoff, AUC by the trapezoid rule and by
   counting concordant pairs.
2. Breast cancer: stratified split, two thirds training (379) and one third test (190), seed 742.
   Logistic regression (penalty=None) on three standardized features: mean radius, mean texture,
   mean smoothness. Confusion matrix and every rate at the cutoff 0.5; majority-class baseline.
3. Cutoffs: the confusion matrix and rates at several cutoffs; Youden's J chosen on the training
   set; cost-based cutoff for a false negative costing 10 false positives.
4. ROC and AUC on the test set (and training set); AUC checked by counting pairs; precision-recall
   curve and average precision.
5. Prevalence: precision (PPV) and NPV at prevalences 37.4%, 10% and 1% from Bayes' rule, checked by
   reweighting the benign test cases; ROC AUC and average precision under the reweighting.
6. Calibration: reliability table (bins 0, 0.01, 0.1, 0.5, 0.9, 0.99, 1) for the logistic model and for Gaussian
   naive Bayes on all 30 features; calibration in the large; share of extreme probabilities.
7. Class weighting: logistic regression with class_weight='balanced'.
Writes data/binary-classification-metrics.json for tools/figures/binary-classification-metrics.py.

Run: python tools/experiments/data-science/binary-classification-metrics.py
"""
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import challenger, save  # noqa: E402

OUT = {}

print('=== 1. Challenger: ROC by hand ===')
temp, _, yc, _, _ = challenger()
score = 15.0429 - 0.23216 * temp            # fitted log-odds from logistic-regression.py
pos, neg = temp[yc == 1], temp[yc == 0]
print('distress temperatures:', sorted(pos.astype(int).tolist()))
print('no-distress temperatures:', sorted(neg.astype(int).tolist()))
pts = [(0.0, 0.0, None)]
for t in sorted(set(temp.tolist())):
    flag = temp <= t                         # flag every flight at t or colder
    tp, fp = int((flag & (yc == 1)).sum()), int((flag & (yc == 0)).sum())
    pts.append((fp / len(neg), tp / len(pos), t))
    print(f'  flag at or below {t:.0f} F: TP {tp}  FP {fp}  TPR {tp/len(pos):.3f}  FPR {fp/len(neg):.4f}')
fpr_c = np.array([p[0] for p in pts]); tpr_c = np.array([p[1] for p in pts])
auc_trap = float(np.sum(np.diff(fpr_c) * (tpr_c[1:] + tpr_c[:-1]) / 2))
conc = sum(1.0 if a < b else 0.5 if a == b else 0.0 for a in pos for b in neg)
print(f'pairs {len(pos) * len(neg)}; concordant (ties half) {conc}; AUC {conc / (len(pos) * len(neg)):.5f}; '
      f'trapezoid {auc_trap:.5f}; sklearn {roc_auc_score(yc, score):.5f}')
OUT['challenger_roc'] = dict(fpr=fpr_c.tolist(), tpr=tpr_c.tolist(), t=[p[2] for p in pts])

print('\n=== 2. Breast cancer: data, split and model ===')
d = load_breast_cancer()
X, y = d.data, 1 - d.target                  # malignant = 1
names = list(d.feature_names)
print(f'{len(y)} masses, {y.sum()} malignant ({y.mean():.3f}), {len(y) - y.sum()} benign')
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=1 / 3, stratify=y, random_state=742)
print(f'training {len(ytr)} ({ytr.sum()} malignant), test {len(yte)} ({yte.sum()} malignant, prevalence {yte.mean():.4f})')
F3 = [names.index(f) for f in ('mean radius', 'mean texture', 'mean smoothness')]
lr = make_pipeline(StandardScaler(), LogisticRegression(penalty=None, max_iter=10000, tol=1e-10)).fit(Xtr[:, F3], ytr)
c = lr[-1]
print(f'coefficients (per SD): intercept {c.intercept_[0]:.4f}, radius {c.coef_[0, 0]:.4f}, '
      f'texture {c.coef_[0, 1]:.4f}, smoothness {c.coef_[0, 2]:.4f}')
p = lr.predict_proba(Xte[:, F3])[:, 1]
ptr = lr.predict_proba(Xtr[:, F3])[:, 1]


def counts(yt, pp, t):
    yhat = pp >= t
    return (int((yhat & (yt == 1)).sum()), int((yhat & (yt == 0)).sum()),
            int((~yhat & (yt == 1)).sum()), int((~yhat & (yt == 0)).sum()))


def rates(tp, fp, fn, tn):
    n = tp + fp + fn + tn
    sens = tp / (tp + fn); spec = tn / (tn + fp)
    prec = tp / (tp + fp) if tp + fp else float('nan')
    npv = tn / (tn + fn) if tn + fn else float('nan')
    f1 = 2 * tp / (2 * tp + fp + fn)
    return dict(acc=(tp + tn) / n, sens=sens, spec=spec, fpr=1 - spec, prec=prec, npv=npv, f1=f1,
                bacc=(sens + spec) / 2)


tp, fp, fn, tn = counts(yte, p, 0.5)
r = rates(tp, fp, fn, tn)
print(f'cutoff 0.5: TP {tp}  FP {fp}  FN {fn}  TN {tn}')
for k, v in r.items():
    print(f'  {k}: {v:.4f}')
print(f'majority-class baseline (always benign): accuracy {1 - yte.mean():.4f}')
OUT['cm'] = dict(tp=tp, fp=fp, fn=fn, tn=tn)

print('\n=== 3. Cutoffs ===')
table = []
for t in (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9):
    tp, fp, fn, tn = counts(yte, p, t)
    rr = rates(tp, fp, fn, tn)
    table.append(dict(t=t, tp=tp, fp=fp, fn=fn, tn=tn, **rr))
    print(f'  {t:.2f}: TP {tp:2d} FP {fp:3d} FN {fn:2d} TN {tn:3d}  sens {rr["sens"]:.3f} spec {rr["spec"]:.3f} '
          f'prec {rr["prec"]:.3f} acc {rr["acc"]:.3f} F1 {rr["f1"]:.3f}')
OUT['cut_table'] = table
f_tr, t_tr, th_tr = roc_curve(ytr, ptr)
j = int(np.argmax(t_tr - f_tr))
tj = float(th_tr[j])
print(f'Youden J on training set: cutoff {tj:.4f}, training sens {t_tr[j]:.4f} spec {1 - f_tr[j]:.4f}, J {t_tr[j] - f_tr[j]:.4f}')
tp, fp, fn, tn = counts(yte, p, tj)
rr = rates(tp, fp, fn, tn)
print(f'  on test: TP {tp} FP {fp} FN {fn} TN {tn}  sens {rr["sens"]:.4f} spec {rr["spec"]:.4f} prec {rr["prec"]:.4f}')
tc = 1 / 11
print(f'cost-based cutoff for c_FN = 10 c_FP: {tc:.4f}')
for t in (0.5, tj, tc):
    tp, fp, fn, tn = counts(yte, p, t)
    print(f'  cutoff {t:.4f}: FP {fp}, FN {fn}, total cost (FP = 1, FN = 10) {fp + 10 * fn}')
best_cost = min((counts(yte, p, t)[1] + 10 * counts(yte, p, t)[2], t) for t in np.unique(p))
print(f'  lowest test cost in hindsight: {best_cost[0]} at cutoff {best_cost[1]:.4f}')

print('\n=== 4. ROC, AUC, precision-recall ===')
fpr, tpr, th = roc_curve(yte, p)
auc = roc_auc_score(yte, p)
P, N = p[yte == 1], p[yte == 0]
pairs = (P[:, None] > N[None, :]).sum() + 0.5 * (P[:, None] == N[None, :]).sum()
print(f'test AUC {auc:.4f}; pairs {len(P) * len(N)}, concordant {pairs:.1f}, ratio {pairs / (len(P) * len(N)):.4f}')
print(f'training AUC {roc_auc_score(ytr, ptr):.4f}')
for fr in (0.05, 0.10):
    k = np.searchsorted(fpr, fr, side='right') - 1
    print(f'  at FPR <= {fr}: best TPR {tpr[k]:.4f}')
pr, rc, _ = precision_recall_curve(yte, p)
ap = average_precision_score(yte, p)
print(f'average precision {ap:.4f} (prevalence {yte.mean():.4f})')
o = np.argsort(-p, kind='stable')
first_neg = int(np.argmax(yte[o] == 0))
print(f'malignant masses ranked above every benign mass: {first_neg} of {yte.sum()} (recall {first_neg / yte.sum():.4f})')
OUT['roc'] = dict(fpr=fpr.tolist(), tpr=tpr.tolist(), auc=auc)
OUT['pr'] = dict(precision=pr.tolist(), recall=rc.tolist(), ap=ap)
OUT['p_test'] = p.tolist(); OUT['y_test'] = yte.tolist()

print('\n=== 5. Prevalence ===')
tp, fp, fn, tn = counts(yte, p, 0.5)
se, sp = tp / (tp + fn), tn / (tn + fp)
prev_rows = []
for pi in (yte.mean(), 0.10, 0.01):
    ppv = se * pi / (se * pi + (1 - sp) * (1 - pi))
    npv = sp * (1 - pi) / (sp * (1 - pi) + (1 - se) * pi)
    # reweight benign cases so that they make up 1 - pi of the total weight
    w = np.where(yte == 1, 1.0, (1 - pi) / pi * (yte.sum() / (len(yte) - yte.sum())))
    yhat = p >= 0.5
    ppv_w = (w * (yhat & (yte == 1))).sum() / (w * yhat).sum()
    auc_w = roc_auc_score(yte, p, sample_weight=w)
    ap_w = average_precision_score(yte, p, sample_weight=w)
    prw, rcw, _ = precision_recall_curve(yte, p, sample_weight=w)
    prev_rows.append(dict(pi=float(pi), ppv=ppv, npv=npv, auc=auc_w, ap=ap_w, precision=prw.tolist(), recall=rcw.tolist()))
    print(f'prevalence {pi:.4f}: PPV {ppv:.4f} (reweighted {ppv_w:.4f})  NPV {npv:.4f}  AUC {auc_w:.4f}  AP {ap_w:.4f}')
    print(f'  per 10,000 masses: malignant {10000 * pi:.0f}, flagged true {10000 * pi * se:.0f}, '
          f'false alarms {10000 * (1 - pi) * (1 - sp):.0f}, missed {10000 * pi * (1 - se):.0f}')
OUT['prev'] = prev_rows
print(f'(sensitivity {se:.4f}, specificity {sp:.4f} at cutoff 0.5)')

print('\n=== 6. Calibration ===')
F30 = list(range(30))
nb = make_pipeline(StandardScaler(), GaussianNB()).fit(Xtr, ytr)
pnb = nb.predict_proba(Xte)[:, 1]
print(f'naive Bayes (30 features): test AUC {roc_auc_score(yte, pnb):.4f}, accuracy {((pnb >= 0.5) == yte).mean():.4f}')
print(f'logistic (3 features):     test AUC {auc:.4f}, accuracy {((p >= 0.5) == yte).mean():.4f}')
cal = {}
for name, pp in (('logistic', p), ('naive Bayes', pnb)):
    edges = np.array([0, 0.01, 0.1, 0.5, 0.9, 0.99, 1.0])
    which = np.clip(np.searchsorted(edges, pp, side='right') - 1, 0, len(edges) - 2)
    rows = []
    for k in range(len(edges) - 1):
        b = which == k
        if b.sum():
            rows.append(dict(n=int(b.sum()), mean_p=float(pp[b].mean()), obs=float(yte[b].mean()),
                             pos=int(yte[b].sum()), lo=float(edges[k]), hi=float(edges[k + 1])))
    cal[name] = rows
    print(f'{name}: mean predicted {pp.mean():.4f} vs observed {yte.mean():.4f}; '
          f'share below 0.01 or above 0.99: {np.mean((pp < 0.01) | (pp > 0.99)):.3f}')
    for rr in rows:
        print(f"  bin [{rr['lo']:.2f}, {rr['hi']:.2f}): n={rr['n']}, malignant {rr['pos']}, mean p {rr['mean_p']:.4f}, observed {rr['obs']:.4f}")
wrong_conf = (((pnb > 0.99) & (yte == 0)) | ((pnb < 0.01) & (yte == 1))).sum()
print(f'naive Bayes errors made with probability above 0.99 or below 0.01: {wrong_conf} '
      f'of {((pnb >= 0.5) != yte).sum()} errors')
wrong_conf_lr = (((p > 0.99) & (yte == 0)) | ((p < 0.01) & (yte == 1))).sum()
print(f'logistic errors made with probability above 0.99 or below 0.01: {wrong_conf_lr} of {((p >= 0.5) != yte).sum()} errors')
OUT['cal'] = cal
OUT['p_nb'] = pnb.tolist()

print('\n=== 7. Class weighting ===')
lrb = make_pipeline(StandardScaler(), LogisticRegression(penalty=None, class_weight='balanced', max_iter=10000, tol=1e-10)).fit(Xtr[:, F3], ytr)
cb = lrb[-1]
pb = lrb.predict_proba(Xte[:, F3])[:, 1]
print(f'balanced: intercept {cb.intercept_[0]:.4f} (unweighted {c.intercept_[0]:.4f}, difference {cb.intercept_[0] - c.intercept_[0]:.4f}; '
      f'ln(238/141) = {np.log(238 / 141):.4f}); slopes {np.round(cb.coef_[0], 4)} vs {np.round(c.coef_[0], 4)}')
tp, fp, fn, tn = counts(yte, pb, 0.5)
print(f'balanced at 0.5: TP {tp} FP {fp} FN {fn} TN {tn}; AUC {roc_auc_score(yte, pb):.4f}; mean predicted {pb.mean():.4f}')
t_eq = 1 / (1 + 238 / 141)
tp, fp, fn, tn = counts(yte, p, t_eq)
print(f'unweighted at cutoff 141/379 = {t_eq:.4f}: TP {tp} FP {fp} FN {fn} TN {tn}')

save('binary-classification-metrics', OUT)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
import math  # noqa: E402
from scipy.stats import rankdata  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact value (a Fraction, or the exact decimal expansion of a float)."""
    if isinstance(v, Fraction):
        v = Decimal(v.numerator) / Decimal(v.denominator)
    return float(Decimal(v).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# NPV formula and the prevalence at which precision falls to one half (cutoff 0.5: sens 59/71, spec 114/119).
sens, spec = Fraction(59, 71), Fraction(114, 119)
for pi_ in (Fraction(71, 190), Fraction(1, 10), Fraction(1, 100)):
    ppv = pi_ * sens / (pi_ * sens + (1 - pi_) * (1 - spec))
    npv = (1 - pi_) * spec / ((1 - pi_) * spec + pi_ * (1 - sens))
    print(f'prevalence {float(pi_):.4f}: PPV {float(ppv):.4f}  NPV {float(npv):.4f}')
assert rnd(Fraction(71, 190) * sens / (Fraction(71, 190) * sens + Fraction(119, 190) * (1 - spec)), 3) == 0.922
assert Fraction(71, 190) * sens / (Fraction(71, 190) * sens + Fraction(119, 190) * (1 - spec)) == Fraction(59, 64)
pi_half = (1 - spec) / (sens + (1 - spec))
print(f'Problem 1: PPV = 1/2 at prevalence {pi_half} = {float(pi_half):.5f}')
assert pi_half == Fraction(355, 7376) and rnd(pi_half, 4) == 0.0481
lr_pos = sens / (1 - spec)
print(f'  positive likelihood ratio {lr_pos} = {float(lr_pos):.2f}')
assert rnd(lr_pos, 2) == 19.78

# Problem 2: class weights shift the population log-odds by ln(w1/w0); balanced weights give ln(n0/n1).
shift = math.log(238 / 141)
print(f'Problem 2: ln(238/141) = {shift:.4f}; fitted shift {lrb[-1].intercept_[0] - c.intercept_[0]:.4f}; '
      f'equivalent cutoff 141/379 = {141 / 379:.4f}')
assert rnd(shift, 4) == 0.5235 and rnd(lrb[-1].intercept_[0] - c.intercept_[0], 4) == 0.5211
assert abs(1 / (1 + math.exp(shift)) - 141 / 379) < 1e-12
q, w1, w0 = 0.3, 238 / 141, 1.0         # a check of the minimizer formula on one value of p
grid_q = np.linspace(1e-6, 1 - 1e-6, 2_000_001)
risk = -(w1 * q * np.log(grid_q) + w0 * (1 - q) * np.log(1 - grid_q))
q_star = w1 * q / (w1 * q + w0 * (1 - q))
assert abs(grid_q[np.argmin(risk)] - q_star) < 1e-6
assert abs(math.log(q_star / (1 - q_star)) - (math.log(q / (1 - q)) + math.log(w1 / w0))) < 1e-12

# Problem 3: the Challenger AUC from the rank-sum (Mann-Whitney) statistic with midranks.
ranks = rankdata(score)                  # ascending in the score; colder flights score higher
r_pos = Fraction(str(float(math.fsum(ranks[yc == 1]))))
n1, n0 = int((yc == 1).sum()), int((yc == 0).sum())
U = r_pos - Fraction(n1 * (n1 + 1), 2)
print(f'Problem 3: rank sum of the 7 distress flights {float(r_pos)}; U = {float(U)}; AUC = U / 112 = {float(U / (n1 * n0)):.5f}')
print('  midranks of distress flights:', sorted(ranks[yc == 1].tolist()))
assert r_pos == Fraction(231, 2) and U == Fraction(175, 2) and U / (n1 * n0) == Fraction(175, 224)
assert rnd(U / (n1 * n0), 3) == 0.781
print('review-pass asserts passed')
