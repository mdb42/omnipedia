"""Numbers for the MTH 645 article roc-curves-for-diagnostic-tests.

Scores HbA1c, BMI and age; reference FPG >= 126 mg/dL; 1,975 NHANES 2017-2018 adults without
diagnosed diabetes (screendata).
Part 1: the HbA1c ROC curve at thresholds 5.5 to 7.0; the AUC three ways (Mann-Whitney U from
  midranks, a direct count of case/non-case pairs, the trapezoid area); the rank-sum z.
Part 2: standard errors of the AUC: Hanley-McNeil, DeLong, and the bootstrap (2,000 resamples
  stratified by disease, 30 seeds; median and IQR of the SE).
Part 3: HbA1c, BMI and age on the 1,942 adults with a BMI: AUCs, DeLong covariance, the paired
  test of HbA1c against BMI, and the unpaired formula for comparison.
Part 4: choosing the threshold: Youden's index, the point closest to (0, 1), expected cost for
  cost ratios 1, 5, 10 and 50, and the iso-cost slope; the AUC of the single 6.5% cut; the best
  sensitivity with at most 5% false positives.
Writes data/roc-curves-for-diagnostic-tests.json for the figure script.

Run: python tools/experiments/applied-statistics/roc-curves-for-diagnostic-tests.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import screendata as sc  # noqa: E402

SLUG = 'roc-curves-for-diagnostic-tests'
out = {}
U = sc.screening_population()
D = U.dis.to_numpy().astype(bool)
A1 = U.a1c.to_numpy()
n1, n0 = int(D.sum()), int((~D).sum())
prev = n1 / len(D)

print('=== Part 1: the HbA1c ROC curve ===')
thr, fpr, tpr = sc.roc_points(A1, D)
for c in np.round(np.arange(5.5, 7.01, 0.1), 1):
    i = int(np.argmin(np.abs(thr - c)))
    print(f'>= {c:.1f}: TPR {tpr[i]:.3f} ({int(round(tpr[i] * n1))}), FPR {fpr[i]:.4f} '
          f'({int(round(fpr[i] * n0))}), J {tpr[i] - fpr[i]:.3f}')
print(f'distinct HbA1c values: {len(thr) - 1}; ROC points {len(fpr)}')
auc, Ustat, _, _ = sc.auc_mw(A1, D)
x, y = A1[D], A1[~D]
gt = (x[:, None] > y[None, :]).sum()
eq = (x[:, None] == y[None, :]).sum()
trap = np.sum((fpr[1:] - fpr[:-1]) * (tpr[1:] + tpr[:-1]) / 2)
print(f'pairs {n1 * n0}; case higher {gt}, tied {eq}, case lower {n1 * n0 - gt - eq}; '
      f'U = {gt} + {eq}/2 = {gt + eq / 2}; from midranks U = {Ustat}')
print(f'AUC = {auc:.4f}; trapezoid {trap:.4f}; share of pairs tied {eq / (n1 * n0):.4f}')
r = sd.midranks(A1)
W = r[D].sum()
N = len(A1)
ties = sd.tie_sizes(A1)
varW = n1 * n0 / 12 * ((N + 1) - np.sum(ties ** 3 - ties) / (N * (N - 1)))
zW = (W - n1 * (N + 1) / 2) / np.sqrt(varW)
print(f'rank sum W = {W}; E(W) = {n1 * (N + 1) / 2}; SD (tie-corrected) {np.sqrt(varW):.1f}; z = {zW:.2f}')
out['hba1c'] = dict(fpr=fpr.tolist(), tpr=tpr.tolist(), thr=[float(t) for t in thr[1:]], auc=auc)

print('\n=== Part 2: standard errors ===')
hm = sc.hanley_mcneil_se(auc, n1, n0)
aucs, S = sc.delong([A1], D)
dl = np.sqrt(S[0, 0])
print(f'Hanley-McNeil SE {hm:.4f}, 95% ({auc - 1.96 * hm:.3f}, {auc + 1.96 * hm:.3f}); Q1 {auc / (2 - auc):.4f}, '
      f'Q2 {2 * auc * auc / (1 + auc):.4f}')
v10, v01 = sc._placements(A1, D)
print(f'DeLong terms: cases {v10.var(ddof=1) / n1:.6f}, non-cases {v01.var(ddof=1) / n0:.6f}')
print(f'DeLong SE {dl:.4f}, 95% ({auc - 1.96 * dl:.3f}, {auc + 1.96 * dl:.3f})')
t10, t01 = v10.var(ddof=1) / n1, v01.var(ddof=1) / n0
print(f'DeLong: case share of variance {t10 / (t10 + t01):.3f}; SE with non-cases doubled {np.sqrt(t10 + t01 / 2):.4f}, '
      f'with the non-case term removed {np.sqrt(t10):.4f}')
i1, i0 = np.flatnonzero(D), np.flatnonzero(~D)
bse = []
for seed in range(30):
    g = np.random.default_rng(seed)
    vals = []
    for _ in range(2000):
        b1 = g.choice(i1, n1)
        b0 = g.choice(i0, n0)
        idx = np.r_[b1, b0]
        vals.append(sc.auc_mw(A1[idx], np.r_[np.ones(n1, bool), np.zeros(n0, bool)])[0])
    bse.append(np.std(vals, ddof=1))
    if seed == 0:
        lo, hi = np.percentile(vals, [2.5, 97.5])
        print(f'seed 0 bootstrap SE {bse[-1]:.4f}, percentile 95% ({lo:.3f}, {hi:.3f})')
med, q1, q3 = sd.median_iqr(bse)
print(f'bootstrap SE over 30 seeds: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Part 3: three scores on the same adults ===')
ok = U.bmi.notna().to_numpy()
Dk = D[ok]
scores = {'HbA1c': A1[ok], 'BMI': U.bmi.to_numpy()[ok], 'age': U.age.to_numpy()[ok].astype(float)}
aucs, S = sc.delong(list(scores.values()), Dk)
names = list(scores)
out['curves'] = {}
for k, nm in enumerate(names):
    se_k = np.sqrt(S[k, k])
    print(f'{nm}: AUC {aucs[k]:.4f}, DeLong SE {se_k:.4f}, 95% ({aucs[k] - 1.96 * se_k:.3f}, '
          f'{aucs[k] + 1.96 * se_k:.3f}); Hanley-McNeil SE {sc.hanley_mcneil_se(aucs[k], Dk.sum(), (~Dk).sum()):.4f}')
    t_, f_, p_ = sc.roc_points(scores[nm], Dk)
    out['curves'][nm] = dict(fpr=f_.tolist(), tpr=p_.tolist(), thr=[None] + t_[1:].tolist(), auc=float(aucs[k]))
print(f'n = {ok.sum()}, cases {Dk.sum()}')
d = aucs[0] - aucs[1]
var_p = S[0, 0] + S[1, 1] - 2 * S[0, 1]
corr = S[0, 1] / np.sqrt(S[0, 0] * S[1, 1])
zp = d / np.sqrt(var_p)
zu = d / np.sqrt(S[0, 0] + S[1, 1])
pp = 2 * (1 - sd.N01.cdf(abs(zp)))
print(f'HbA1c - BMI = {d:.4f}; covariance {S[0, 1]:.6f}, correlation {corr:.3f}; paired SE {np.sqrt(var_p):.4f}, '
      f'z {zp:.2f}, p {pp:.2e}; unpaired SE {np.sqrt(S[0, 0] + S[1, 1]):.4f}, z {zu:.2f}')
d2 = aucs[1] - aucs[2]
v2 = S[1, 1] + S[2, 2] - 2 * S[1, 2]
print(f'BMI - age = {d2:.4f}; corr {S[1, 2] / np.sqrt(S[1, 1] * S[2, 2]):.3f}; paired SE {np.sqrt(v2):.4f}, '
      f'z {d2 / np.sqrt(v2):.2f}, p {2 * (1 - sd.N01.cdf(abs(d2 / np.sqrt(v2)))):.3f}')

print('\n=== Part 4: choosing a threshold ===')
J = tpr - fpr
j = int(np.argmax(J))
print(f'Youden max J {J[j]:.4f} at >= {thr[j]:.1f}: TPR {tpr[j]:.3f}, FPR {fpr[j]:.4f}')
order = np.argsort(-J)[:3]
for k in order:
    print(f'  J {J[k]:.4f} at >= {thr[k]:.1f}')
dist = np.sqrt((1 - tpr) ** 2 + fpr ** 2)
k = int(np.argmin(dist))
print(f'closest to (0,1): d {dist[k]:.4f} at >= {thr[k]:.1f}: TPR {tpr[k]:.3f}, FPR {fpr[k]:.4f}')
i65 = int(np.argmin(np.abs(thr - 6.5)))
print(f'single cut 6.5: AUC of the two-segment curve = (sens + spec)/2 = {(tpr[i65] + 1 - fpr[i65]) / 2:.4f}; '
      f'J = {tpr[i65] - fpr[i65]:.4f}')
out['cost'] = []
for ratio in [1, 5, 10, 50]:
    # expected cost per adult screened, in units of one false positive
    cost = (1 - prev) * fpr + ratio * prev * (1 - tpr)
    k = int(np.argmin(cost))
    slope = (1 - prev) / (prev * ratio)
    print(f'C_FN/C_FP = {ratio}: iso-cost slope {slope:.3f}; best >= {thr[k]:.1f}: TPR {tpr[k]:.3f}, '
          f'FPR {fpr[k]:.4f}, cost/adult {cost[k]:.4f} (at 6.5: {cost[i65]:.4f}); FP per 1000 '
          f'{1000 * (1 - prev) * fpr[k]:.1f}, FN per 1000 {1000 * prev * (1 - tpr[k]):.1f}')
    out['cost'].append(dict(ratio=ratio, slope=slope, thr=float(thr[k]), fpr=float(fpr[k]), tpr=float(tpr[k])))
ok5 = fpr <= 0.05
k = int(np.argmax(np.where(ok5, tpr, -1)))
print(f'best TPR with FPR <= 0.05: {tpr[k]:.3f} at >= {thr[k]:.1f} (FPR {fpr[k]:.4f})')
out.update(prev=prev, youden=dict(thr=float(thr[j]), fpr=float(fpr[j]), tpr=float(tpr[j])),
           ada=dict(fpr=float(fpr[i65]), tpr=float(tpr[i65])))
sd.save(SLUG, out)
