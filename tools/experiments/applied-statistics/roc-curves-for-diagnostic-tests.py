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

print('\n== Reference pass (Nov 2026)')
import itertools  # noqa: E402
from fractions import Fraction  # noqa: E402

# a single cut-off as a curve: trapezoid area through (0,0), (f, Se), (1,1) equals (Se + Sp)/2
f65, s65 = fpr[i65], tpr[i65]
area65 = f65 * s65 / 2 + (1 - f65) * (s65 + 1) / 2
assert abs(area65 - (s65 + 1 - f65) / 2) < 1e-12 and round(area65, 3) == 0.728

# the variance of U/(n1 n0), exactly, for small samples from two discrete distributions:
# [Var(psi) + (n1 - 1)(Q1 - A^2) + (n0 - 1)(Q2 - A^2)] / (n1 n0), with ties allowed, where
# Q1 = E[psi(X, Y) psi(X', Y)] and Q2 = E[psi(X, Y) psi(X, Y')]
psi = lambda x_, y_: Fraction(1) if x_ > y_ else (Fraction(1, 2) if x_ == y_ else Fraction(0))  # noqa: E731
for xs_, ys_, m1, m0 in [([1, 2, 3], [1, 2], 2, 3), ([1, 2, 2, 5], [0, 2, 3], 3, 2), ([2, 4, 6], [1, 3, 5], 2, 2)]:
    px, py = Fraction(1, len(xs_)), Fraction(1, len(ys_))
    A_ = sum(psi(x_, y_) * px * py for x_ in xs_ for y_ in ys_)
    vpsi = sum(psi(x_, y_) ** 2 * px * py for x_ in xs_ for y_ in ys_) - A_ ** 2
    Q1_ = sum(psi(x_, y_) * psi(x2, y_) * px * px * py for x_ in xs_ for x2 in xs_ for y_ in ys_)
    Q2_ = sum(psi(x_, y_) * psi(x_, y2) * px * py * py for x_ in xs_ for y_ in ys_ for y2 in ys_)
    formula = (vpsi + (m1 - 1) * (Q1_ - A_ ** 2) + (m0 - 1) * (Q2_ - A_ ** 2)) / (m1 * m0)
    mean = second = Fraction(0)
    for sx in itertools.product(xs_, repeat=m1):
        for sy in itertools.product(ys_, repeat=m0):
            th = sum(psi(x_, y_) for x_ in sx for y_ in sy) / (m1 * m0)
            w_ = px ** m1 * py ** m0
            mean += th * w_
            second += th * th * w_
    assert mean == A_ and second - mean ** 2 == formula
print('variance of U/(n1 n0): the formula equals the exact variance by enumeration in three small cases')

# the exponential model: Q1 = A/(2 - A), Q2 = 2A^2/(1 + A)
for A_ in [0.55, 0.6567, 0.8894, 0.95]:
    r_ = (1 - A_) / A_                     # ratio of the rates, cases' rate over non-cases' rate
    q1_ = 1 / (1 + 2 * r_)                 # integral of lam0 e^(-lam0 y) e^(-2 lam1 y) dy
    q2_ = 1 - 2 * r_ / (1 + r_) + r_ / (r_ + 2)   # integral of lam1 e^(-lam1 x) (1 - e^(-lam0 x))^2 dx
    assert abs(q1_ - A_ / (2 - A_)) < 1e-12 and abs(q2_ - 2 * A_ * A_ / (1 + A_)) < 1e-12
g = np.random.default_rng(2026)
xe, xe2 = g.exponential(1 / (1 - auc), 400000), g.exponential(1 / (1 - auc), 400000)   # cases: rate 1 - A
ye, ye2 = g.exponential(1 / auc, 400000), g.exponential(1 / auc, 400000)                 # non-cases: rate A
print(f'exponential model at A = {auc:.4f} (400,000 simulated triples): P(X > Y) = {(xe > ye).mean():.4f}; '
      f'Q1 = {((xe > ye) & (xe2 > ye)).mean():.4f} (formula {auc / (2 - auc):.4f}); '
      f'Q2 = {((xe > ye) & (xe > ye2)).mean():.4f} (formula {2 * auc * auc / (1 + auc):.4f})')
assert abs((xe > ye).mean() - auc) < 0.003 and abs(((xe > ye) & (xe2 > ye)).mean() - auc / (2 - auc)) < 0.003
assert abs(((xe > ye) & (xe > ye2)).mean() - 2 * auc * auc / (1 + auc)) < 0.003
assert (round(auc / (2 - auc), 4), round(2 * auc * auc / (1 + auc), 4)) == (0.8008, 0.8373)

# the same formula with Q1, Q2 and Var(psi) estimated from the HbA1c data (ties counted as 1/2)
xc, yn = A1[D], A1[~D]
P_ = (xc[:, None] > yn[None, :]) + 0.5 * (xc[:, None] == yn[None, :])
Ahat = P_.mean()
vpsi_hat = (P_ ** 2).mean() - Ahat ** 2
row, col = P_.sum(axis=1), P_.sum(axis=0)
q2_hat = ((row ** 2).sum() - (P_ ** 2).sum()) / (n1 * n0 * (n0 - 1))     # one case, two different non-cases
q1_hat = ((col ** 2).sum() - (P_ ** 2).sum()) / (n0 * n1 * (n1 - 1))     # two different cases, one non-case
se_emp = np.sqrt((vpsi_hat + (n1 - 1) * (q1_hat - Ahat ** 2) + (n0 - 1) * (q2_hat - Ahat ** 2)) / (n1 * n0))
print(f'HbA1c: empirical Q1 = {q1_hat:.4f}, Q2 = {q2_hat:.4f}, Var(psi) = {vpsi_hat:.4f} (A(1-A) = {Ahat * (1 - Ahat):.4f}); '
      f'SE from the variance formula with these = {se_emp:.4f}; Hanley-McNeil {hm:.4f}; DeLong {dl:.4f}')
assert abs(Ahat - auc) < 1e-12

# cost without the prevalence weights: equal costs give Youden's cut-off
unw = (1 - tpr) + fpr
assert int(np.argmin(unw)) == j and round(float(thr[j]), 1) == 6.0
cost1 = (1 - prev) * fpr + prev * (1 - tpr)
assert round(float(thr[int(np.argmin(cost1))]), 1) == 6.8

print('-- Worked problems')
# Problem 1: the five HbA1c bands as a five-valued test
bands = [(7.0, 99, '7.0 and over'), (6.5, 7.0, '6.5-6.9'), (6.0, 6.5, '6.0-6.4'), (5.7, 6.0, '5.7-5.9'), (0, 5.7, 'below 5.7')]
bx = [int(((A1 >= lo - 1e-9) & (A1 < hi - 1e-9) & D).sum()) for lo, hi, _ in bands]
by = [int(((A1 >= lo - 1e-9) & (A1 < hi - 1e-9) & ~D).sum()) for lo, hi, _ in bands]
cumx, cumy = np.cumsum(bx), np.cumsum(by)
area_b, higher, tied = 0.0, 0, 0
prev_x = 0
for k_, (lo, hi, lab) in enumerate(bands):
    trap = by[k_] / n0 * (prev_x + bx[k_] / 2) / n1
    area_b += trap
    higher += by[k_] * prev_x
    tied += by[k_] * bx[k_]
    slope = (bx[k_] / n1) / (by[k_] / n0)
    print(f'P1: {lab:13s} cases {bx[k_]:3d}, non-cases {by[k_]:5d}; point (FPR {cumy[k_] / n0:.4f}, TPR {cumx[k_] / n1:.4f}); '
          f'slope {slope:.3f}; cases above {prev_x}; pairs higher {by[k_] * prev_x}, tied {by[k_] * bx[k_]}; area {trap:.4f}')
    prev_x += bx[k_]
band_score = np.select([A1 >= 7.0 - 1e-9, A1 >= 6.5 - 1e-9, A1 >= 6.0 - 1e-9, A1 >= 5.7 - 1e-9], [4, 3, 2, 1], 0)
auc_band = sc.auc_mw(band_score, D)[0]
print(f'P1: pairs with the case in a higher band {higher}, tied {tied}; AUC = ({higher} + {tied}/2)/{n1 * n0} = '
      f'{(higher + tied / 2) / (n1 * n0):.4f}; trapezoid {area_b:.4f}; Mann-Whitney {auc_band:.4f}; full HbA1c {auc:.4f}')
assert (bx, by) == ([28, 26, 32, 12, 17], [4, 21, 192, 378, 1265])
assert abs(area_b - auc_band) < 1e-12 and abs((higher + tied / 2) / (n1 * n0) - auc_band) < 1e-12

# Problem 2: Hanley-McNeil by hand for BMI
Ab, nb1, nb0 = aucs[1], int(Dk.sum()), int((~Dk).sum())
q1b, q2b = Ab / (2 - Ab), 2 * Ab * Ab / (1 + Ab)
num_b = Ab * (1 - Ab) + (nb1 - 1) * (q1b - Ab * Ab) + (nb0 - 1) * (q2b - Ab * Ab)
print(f'P2: BMI A = {Ab:.4f}, n1 = {nb1}, n0 = {nb0}; Q1 = {q1b:.4f}, Q2 = {q2b:.4f}, A^2 = {Ab * Ab:.4f}; '
      f'A(1-A) = {Ab * (1 - Ab):.4f}; (n1-1)(Q1-A^2) = {(nb1 - 1) * (q1b - Ab * Ab):.4f}; (n0-1)(Q2-A^2) = '
      f'{(nb0 - 1) * (q2b - Ab * Ab):.4f}; numerator {num_b:.4f}; n1 n0 = {nb1 * nb0}; SE = {np.sqrt(num_b / (nb1 * nb0)):.4f}; '
      f'DeLong {np.sqrt(S[1, 1]):.4f}; 95% (H-M) ({Ab - 1.96 * np.sqrt(num_b / (nb1 * nb0)):.3f}, '
      f'{Ab + 1.96 * np.sqrt(num_b / (nb1 * nb0)):.3f}); z against 0.5 (DeLong) {(Ab - 0.5) / np.sqrt(S[1, 1]):.2f}')
assert abs(np.sqrt(num_b / (nb1 * nb0)) - sc.hanley_mcneil_se(Ab, nb1, nb0)) < 1e-12

# Problem 3: HbA1c against age on the same adults
d3 = aucs[0] - aucs[2]
v3 = S[0, 0] + S[2, 2] - 2 * S[0, 2]
c3 = S[0, 2] / np.sqrt(S[0, 0] * S[2, 2])
print(f'P3: HbA1c - age = {aucs[0]:.4f} - {aucs[2]:.4f} = {d3:.4f}; SEs {np.sqrt(S[0, 0]):.4f}, {np.sqrt(S[2, 2]):.4f}; '
      f'covariance {S[0, 2]:.6f}, correlation {c3:.3f}; variances {S[0, 0]:.6f} + {S[2, 2]:.6f} - 2 x {S[0, 2]:.6f} = {v3:.6f}; '
      f'paired SE {np.sqrt(v3):.4f}, z {d3 / np.sqrt(v3):.2f}; unpaired SE {np.sqrt(S[0, 0] + S[2, 2]):.4f}, '
      f'z {d3 / np.sqrt(S[0, 0] + S[2, 2]):.2f}; 95% ({d3 - 1.96 * np.sqrt(v3):.3f}, {d3 + 1.96 * np.sqrt(v3):.3f})')

# Problem 4: the cost-minimizing cut-off when a miss costs 20 times a false positive
ratio = 20
cost20 = (1 - prev) * fpr + ratio * prev * (1 - tpr)
k20 = int(np.argmin(cost20))
print(f'P4: slope {(1 - prev) / (prev * ratio):.4f}; best >= {thr[k20]:.1f}: TPR {tpr[k20]:.3f}, FPR {fpr[k20]:.4f}, '
      f'cost {cost20[k20]:.4f}; FP per 1000 {1000 * (1 - prev) * fpr[k20]:.1f}, FN per 1000 {1000 * prev * (1 - tpr[k20]):.1f}')
for c in [5.5, 5.7, 5.9, 6.0, 6.2, 6.5, 6.8, 7.0]:
    i = int(np.argmin(np.abs(thr - c)))
    print(f'P4:   >= {c:.1f}: FP term {(1 - prev) * fpr[i]:.4f}, FN term {ratio * prev * (1 - tpr[i]):.4f}, cost {cost20[i]:.4f}')
order20 = np.argsort(cost20)[:4]
print('P4: lowest costs:', [(round(float(thr[i]), 1), round(float(cost20[i]), 4)) for i in order20])

# the numbers quoted on the page
assert (round(q1_hat, 4), round(q2_hat, 4), round(vpsi_hat, 4), round(Ahat * (1 - Ahat), 4)) == (0.8067, 0.8256, 0.0916, 0.0984)
assert (round(se_emp, 4), round(hm, 4), round(dl, 4)) == (0.0176, 0.0202, 0.0177)
assert (higher, tied) == (167434, 32843) and round(auc_band, 4) == 0.8595
assert [by[k_] * int(np.r_[0, cumx][k_]) for k_ in range(5)] == [0, 588, 10368, 32508, 123970]
assert [by[k_] * bx[k_] for k_ in range(5)] == [112, 546, 6144, 4536, 21505]
assert [round(cumy[k_] / n0, 4) for k_ in range(5)] == [0.0022, 0.0134, 0.1167, 0.3199, 1.0]
assert [round(cumx[k_] / n1, 4) for k_ in range(5)] == [0.2435, 0.4696, 0.7478, 0.8522, 1.0]
assert [round((bx[k_] / n1) / (by[k_] / n0), 3) for k_ in range(5)] == [113.217, 20.025, 2.696, 0.513, 0.217]
assert higher + tied / 2 == 183855.5 and n1 * n0 == 213900
assert (round(Ab, 4), nb1, nb0, round(q1b, 4), round(q2b, 4), round(Ab * Ab, 4)) == (0.6567, 113, 1829, 0.4889, 0.5207, 0.4313)
assert (round(Ab * (1 - Ab), 4), round((nb1 - 1) * (q1b - Ab * Ab), 4), round((nb0 - 1) * (q2b - Ab * Ab), 4)) == (0.2254, 6.4523, 163.3556)
assert (round(num_b, 4), nb1 * nb0, round(np.sqrt(num_b / (nb1 * nb0)), 4), round(np.sqrt(S[1, 1]), 4)) == (170.0333, 206677, 0.0287, 0.0244)
assert (round(Ab - 1.96 * np.sqrt(num_b / (nb1 * nb0)), 3), round(Ab + 1.96 * np.sqrt(num_b / (nb1 * nb0)), 3)) == (0.601, 0.713)
assert (round(d3, 4), round(c3, 3), round(np.sqrt(v3), 4), round(d3 / np.sqrt(v3), 2)) == (0.2115, -0.011, 0.0283, 7.49)
assert (round(np.sqrt(S[0, 0] + S[2, 2]), 4), round(d3 / np.sqrt(S[0, 0] + S[2, 2]), 2)) == (0.0281, 7.53)
assert (round(S[0, 0], 6), round(S[2, 2], 6), round(S[0, 2], 6), round(v3, 6)) == (0.000323, 0.000467, -0.000004, 0.000798)
assert (round(d3 - 1.96 * np.sqrt(v3), 3), round(d3 + 1.96 * np.sqrt(v3), 3)) == (0.156, 0.267)
assert (round(float(thr[k20]), 1), round((1 - prev) / (prev * ratio), 4), round(float(cost20[k20]), 4)) == (5.9, 0.8087, 0.3965)
assert (round(1000 * (1 - prev) * fpr[k20], 1), round(1000 * prev * (1 - tpr[k20]), 1)) == (153.4, 12.2)
rows20 = []
for c in [5.5, 5.7, 5.9, 6.0, 6.2, 6.5, 6.8, 7.0]:
    i = int(np.argmin(np.abs(thr - c)))
    rows20.append((round((1 - prev) * fpr[i], 4), round(ratio * prev * (1 - tpr[i]), 4), round(float(cost20[i]), 4)))
assert rows20 == [(0.4780, 0.0608, 0.5387), (0.3013, 0.1722, 0.4734), (0.1534, 0.2430, 0.3965), (0.1099, 0.2937, 0.4035),
                  (0.0456, 0.4354, 0.4810), (0.0127, 0.6177, 0.6304), (0.0035, 0.7696, 0.7732), (0.0020, 0.8810, 0.8830)]
assert round(float(cost20[int(np.argmin(np.abs(thr - 5.8)))]), 4) == 0.4177
# further arithmetic shown on the page
print(f'BMI AUC to six places {Ab:.6f}; 2A^2 = {2 * Ab * Ab:.6f}; 2 - A = {2 - Ab:.6f}; 1 + A = {1 + Ab:.6f}; '
      f'SE difference from DeLong {np.sqrt(num_b / (nb1 * nb0)) - np.sqrt(S[1, 1]):.4f}; Q2 share of numerator '
      f'{(nb0 - 1) * (q2b - Ab * Ab) / num_b:.3f}; variance {num_b / (nb1 * nb0):.7f}')
assert round((nb0 - 1) * (q2b - Ab * Ab) / num_b, 2) == 0.96 and round(num_b / (nb1 * nb0), 7) == 0.0008227
assert round(np.sqrt(num_b / (nb1 * nb0)) - np.sqrt(S[1, 1]), 4) == 0.0043
assert (n0, 20 * n1) == (1860, 2300) and abs(n0 / (20 * n1) - (1 - prev) / (prev * 20)) < 1e-12
assert round(d3 / round(np.sqrt(v3), 5), 2) == 7.49 and round(np.sqrt(v3), 5) == 0.02825
# Youden's criterion is the expected-cost criterion with slope 1, that is, C_FN/C_FP = (1 - pi)/pi
r_y = (1 - prev) / prev
cost_y = (1 - prev) * fpr + r_y * prev * (1 - tpr)
assert int(np.argmin(cost_y)) == j and round(r_y, 2) == 16.17
assert np.allclose(cost_y, (1 - prev) * (1 - (tpr - fpr)))
assert [int(v) for v in cumy] == [4, 25, 217, 595, 1860]
assert [int(v) for v in cumx] == [28, 54, 86, 98, 115]
# within-band pairs: the full measurement orders most of them, more often with the case higher
within_hi, within_tie = int(gt) - higher, int(eq)
within_lo = tied - within_hi - within_tie
assert (within_hi, within_tie, within_lo) == (19894, 5817, 7132) and within_hi > within_lo
assert round(round(d3, 4) / np.sqrt(round(S[0, 0], 6) + round(S[2, 2], 6)), 2) == 7.52
i59 = int(np.argmin(np.abs(thr - 5.9)))
assert round(float(tpr[i59]), 4) == 0.7913 and round(float(fpr[i59]), 4) == 0.1629
assert round((1 - prev) * float(fpr[i59]), 4) == 0.1534 and round(20 * prev * (1 - float(tpr[i59])), 4) == 0.2430

print('-- Independent review (Nov 2026)')
# Problem 4: the per-1,000 figures are per 1,000 adults screened, the basis of the article's table
fp59, fn59 = int(round(fpr[i59] * n0)), int(round((1 - tpr[i59]) * n1))
N_all = n1 + n0
print(f'  cut-off 5.9: false positives {fp59}, missed cases {fn59} of {N_all} screened; per 1,000 screened '
      f'{1000 * fp59 / N_all:.1f} and {1000 * fn59 / N_all:.1f}; per 1,000 without the condition {1000 * fp59 / n0:.1f}; '
      f'per 1,000 with it {1000 * fn59 / n1:.1f}')
assert (fp59, fn59, N_all) == (303, 24, 1975) and k20 == i59
assert (round(1000 * fp59 / N_all, 1), round(1000 * fn59 / N_all, 1)) == (153.4, 12.2)
assert (round(1000 * fp59 / n0, 1), round(1000 * fn59 / n1, 1)) == (162.9, 208.7)
assert abs(1000 * (1 - prev) * fpr[k20] - 1000 * fp59 / N_all) < 1e-9 and abs(1000 * prev * (1 - tpr[k20]) - 1000 * fn59 / N_all) < 1e-9
