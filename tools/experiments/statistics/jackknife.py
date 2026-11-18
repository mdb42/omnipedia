"""Numbers for the library article jackknife (statistics collection, unit Resampling Methods).

System Python (NumPy, pandas through lmdata.py for the NHANES files). Runs in about two minutes.

Part 1: the twelve adults of the Linear Models unit (lmdata.small_sample()): the plug-in variance
  of systolic pressure and its jackknife correction (equal to s^2); the square of the mean.
Part 2: the correlation of age and systolic pressure among the twelve: the twelve leave-one-out
  values, pseudo-values, the jackknife bias and standard error, the empirical influence values and
  the infinitesimal jackknife (nonparametric delta method) standard error, the normal-theory
  value, and bootstrap standard errors (2,000 resamples, 30 seeds 0-29, median and IQR).
Part 3: the regression of the Linear Models unit (sbp on age, female, BMI): the jackknife covariance
  of the coefficients by refitting, checked against MacKinnon and White's closed form (HC3) built
  from the deletion identity, against HC0 and the classical standard errors.
Part 4: Efron and Stein's identity E(v_J) = sum_k k V_k checked in exact arithmetic for the plug-in
  variance on three points, data from a three-point distribution (all 3^4 samples enumerated); and
  the upward bias for the correlation among NHANES adults (30 seeds x 20,000 samples of 12 and 11).
Part 5: the median. The twelve adults' jackknife and bootstrap values; the ratio of the jackknife
  variance to the true variance of the median for normal samples of 20, 100 and 1,000
  (30 seeds x 10,000 samples each), against the limit (E^2, E standard exponential).
Worked problems: numbers for the article's problems.

Run: python tools/experiments/statistics/jackknife.py
"""
import itertools
import math
import os
import sys
import time
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import lmdata  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

T0 = time.time()
page = Page('jackknife', allow_missing='--draft' in sys.argv)
chk = page.show


def jack(values, theta_full):
    """(mean of leave-one-out values, bias estimate, jackknife variance, pseudo-values)."""
    v = np.asarray(values, float)
    n = len(v)
    mean = math.fsum(v) / n
    bias = (n - 1) * (mean - theta_full)
    var = (n - 1) / n * math.fsum((v - mean) ** 2)
    pseudo = n * theta_full - (n - 1) * v
    return mean, bias, var, pseudo


# ---------------------------------------------------------------- Part 1
print('=== Part 1: twelve adults, plug-in variance ===')
pop = lmdata.nhanes_lm()
tw = lmdata.small_sample(pop)
y = tw.sbp.to_numpy(float)
age = tw.age.to_numpy(float)
n = len(y)
print(tw.round(3).to_string())
plug = y.var()
loo = [np.delete(y, i).var() for i in range(n)]
m_, bias, var_, ps = jack(loo, plug)
print(f'plug-in variance {plug:.3f}; s^2 {y.var(ddof=1):.3f}; jackknife bias {bias:.3f}; corrected {plug - bias:.3f}')
assert abs((plug - bias) - y.var(ddof=1)) < 1e-9
chk('plug var', plug, 2, near='plug-in')
chk('s2', y.var(ddof=1), 2, near='s^2')
chk('jk bias var', -bias, 2, near='bias')
sq = y.mean() ** 2
loo2 = [np.delete(y, i).mean() ** 2 for i in range(n)]
_, b2, _, _ = jack(loo2, sq)
assert abs((sq - b2) - (sq - y.var(ddof=1) / n)) < 1e-6
print(f'mean {y.mean():.3f}; mean^2 {sq:.2f}; jackknife bias {b2:.4f} = s^2/n {y.var(ddof=1) / n:.4f}')
chk('mean sbp', y.mean(), 3, near='mean')
chk('s2/n', y.var(ddof=1) / n, 2, near='s^2/n')
# the jackknife variance of the mean is s^2/n
_, _, vmean, _ = jack([np.delete(y, i).mean() for i in range(n)], y.mean())
assert abs(vmean - y.var(ddof=1) / n) < 1e-9

# ---------------------------------------------------------------- Part 2
print('\n=== Part 2: correlation of age and systolic pressure ===')


def corr(x, w):
    x = x - x.mean()
    w = w - w.mean()
    return float(np.dot(x, w) / math.sqrt(np.dot(x, x) * np.dot(w, w)))


r = corr(age, y)
loo_r = np.array([corr(np.delete(age, i), np.delete(y, i)) for i in range(n)])
rbar, rbias, rvar, rps = jack(loo_r, r)
print(f'r = {r:.4f}; mean of leave-one-out {rbar:.4f}; bias {rbias:.4f}; corrected {r - rbias:.4f}; '
      f'jackknife SE {math.sqrt(rvar):.4f}; pseudo-values mean {rps.mean():.4f} sd {rps.std(ddof=1):.4f}')
chk('r', r, 3, near='r =')
chk('jk bias r', rbias, 3, near='bias')
chk('r corrected', r - rbias, 3, near='corrected')
chk('jk se r', math.sqrt(rvar), 3, near='jackknife standard error')
# influence values: u v - r (u^2 + v^2)/2 with plug-in standardization
u = (age - age.mean()) / age.std()
v = (y - y.mean()) / y.std()
IF = u * v - r / 2 * (u ** 2 + v ** 2)
assert abs(IF.sum()) < 1e-9
se_ij = math.sqrt(math.fsum(IF ** 2)) / n
# finite-difference check of the influence value of case 0
eps = 1e-6
wgt = np.full(n, (1 - eps) / n)
wgt[0] += eps


def wcorr(wt):
    mx, my = np.dot(wt, age), np.dot(wt, y)
    cxy = np.dot(wt, (age - mx) * (y - my))
    return cxy / math.sqrt(np.dot(wt, (age - mx) ** 2) * np.dot(wt, (y - my) ** 2))


assert abs((wcorr(wgt) - r) / eps - IF[0]) < 1e-4
se_norm = (1 - r ** 2) / math.sqrt(n - 1)
print(f'IJ SE {se_ij:.4f}; normal-theory (1-r^2)/sqrt(n-1) {se_norm:.4f}')
chk('ij se', se_ij, 3, near='infinitesimal')
chk('normal se', se_norm, 3, near='normal')
# (n-1)(r - r_(i)) against IF_i
approx = (n - 1) * (r - loo_r)
print('case, age, sbp, r_(i), pseudo, (n-1)(r - r_(i)), IF_i')
rows = []
for i in range(n):
    print(f'{i + 1:2d} {age[i]:4.0f} {y[i]:8.3f} {loo_r[i]:.4f} {rps[i]:8.4f} {approx[i]:8.4f} {IF[i]:8.4f}')
    rows.append(f'| {i + 1} | {fmt(age[i], 0)} | {fmt(y[i], 1)} | {fmt(loo_r[i], 4)} | {fmt(rps[i], 3)} | {fmt(IF[i], 3)} |')
for i, row in enumerate(rows):
    page.text(f'table row {i + 1}', row)
boots = []
for seed in range(30):
    rg = np.random.default_rng(seed)
    idx = rg.integers(0, n, size=(2000, n))
    A_, Y_ = age[idx], y[idx]
    A_ = A_ - A_.mean(1, keepdims=True)
    Y_ = Y_ - Y_.mean(1, keepdims=True)
    den = np.sqrt((A_ ** 2).sum(1) * (Y_ ** 2).sum(1))
    rb = np.where(den > 0, (A_ * Y_).sum(1) / np.where(den > 0, den, 1), np.nan)
    rb = rb[~np.isnan(rb)]
    boots.append(rb.std(ddof=1))
bmed, bq1, bq3 = sd.median_iqr(boots)
print(f'bootstrap SE: median {bmed:.4f} IQR {bq1:.4f} to {bq3:.4f}')
chk('boot se r', bmed, 3, near='bootstrap')
chk('boot se r q1', bq1, 3, near='bootstrap')
chk('boot se r q3', bq3, 3, near='bootstrap')
rpop = corr(pop.age.to_numpy(float), pop.sbp.to_numpy(float))
print(f'population correlation {rpop:.4f}')
chk('rpop', rpop, 3, near='all 5,176')
chk('loo mean r', rbar, 4, near='average')
chk('bias raw', rbias, 4, near='before rounding')
chk('r without 11', loo_r[10], 3, near='without that case')
chk('case 4 fd', approx[3], 3, near='case 4')
chk('case 4 IF', IF[3], 3, near='case 4')
assert abs(rbias / math.sqrt(rvar) - 1 / 14) < 0.01      # 'about a fourteenth'


# ---------------------------------------------------------------- Part 3
print('\n=== Part 3: regression, jackknife = HC3 ===')
X = lmdata.design(tw, ['age', 'female', 'bmi'])
p = X.shape[1]
M = X.T @ X
Mi = np.linalg.inv(M)
beta = Mi @ X.T @ y
e = y - X @ beta
h = np.einsum('ij,jk,ik->i', X, Mi, X)
bloo = np.array([np.linalg.lstsq(np.delete(X, i, 0), np.delete(y, i), rcond=None)[0] for i in range(n)])
# deletion identity
assert np.allclose(bloo, beta - (Mi @ X.T * (e / (1 - h))).T)
bbar = bloo.mean(0)
VJ = (n - 1) / n * (bloo - bbar).T @ (bloo - bbar)
et = e / (1 - h)
Om = X.T @ (X * (et ** 2)[:, None])
Xe = X.T @ et
HC3 = (n - 1) / n * Mi @ (Om - np.outer(Xe, Xe) / n) @ Mi
assert np.allclose(VJ, HC3)
HC0 = Mi @ (X.T @ (X * (e ** 2)[:, None])) @ Mi
s2 = e @ e / (n - p)
classical = s2 * Mi
names = ['intercept', 'age', 'female', 'bmi']
for k in range(p):
    print(f'{names[k]:9s} beta {beta[k]:8.3f}  classical SE {math.sqrt(classical[k, k]):7.3f}  HC0 {math.sqrt(HC0[k, k]):7.3f}  '
          f'jackknife {math.sqrt(VJ[k, k]):7.3f}  mean loo {bbar[k]:8.3f}  jk bias {(n - 1) * (bbar[k] - beta[k]):8.3f}')
for k, nm in ((1, 'age'), (3, 'bmi')):
    page.text(f'reg row {nm}', f'| {nm if nm == "age" else "BMI"} | {beta[k]:.3f} | {math.sqrt(classical[k, k]):.3f} | '
              f'{math.sqrt(HC0[k, k]):.3f} | {math.sqrt(VJ[k, k]):.3f} |')
HC3s = Mi @ Om @ Mi           # the simplified form now usually called HC3 (no centering, no (n-1)/n)
for k, nm in ((1, 'age'), (3, 'BMI')):
    print(f'{nm}: simplified HC3 SE {math.sqrt(HC3s[k, k]):.3f} against the full jackknife {math.sqrt(VJ[k, k]):.3f}')
chk('HC3s age', math.sqrt(HC3s[1, 1]), 3, near='simplified')
chk('HC3s bmi', math.sqrt(HC3s[3, 3]), 3, near='simplified')
print('age loo slopes', np.round(bloo[:, 1], 3).tolist())
i_w = int(np.argmax(tw.bmi.to_numpy()))
print(f'woman with highest BMI: case {i_w + 1}, h = {h[i_w]:.3f}, loo age slope {bloo[i_w, 1]:.3f}, loo bmi {bloo[i_w, 3]:.3f}')
chk('woman h', h[i_w], 3, near='leverage')
chk('one minus h', 1 - h[i_w], 3, near='divided by')
chk('woman age loo', bloo[i_w, 1], 3, near='age')
share_age = (bloo[i_w, 1] - bbar[1]) ** 2 / math.fsum((bloo[:, 1] - bbar[1]) ** 2)
print(f'share of the age jackknife sum of squares from that case {share_age:.3f}')
chk('share age', share_age, 2, near='share')

# ---------------------------------------------------------------- Part 4
print('\n=== Part 4: Efron-Stein, exact check ===')
support = [Fr(0), Fr(1), Fr(3)]          # equally likely; skewed so that all components are nonzero
probs = [Fr(1, 3)] * 3


def plugin_var(xs):
    m = len(xs)
    mu = sum(xs) / m
    return sum((x - mu) ** 2 for x in xs) / m


m3 = 3
# Var of S on three points, exactly
vals = [(plugin_var(xs), Fr(1, 27)) for xs in itertools.product(support, repeat=m3)]
ES = sum(v * w for v, w in vals)
VarS = sum((v - ES) ** 2 * w for v, w in vals)


def cond_mean(fixed):
    """E[S | X_1..X_k = fixed] for S on three points."""
    k = len(fixed)
    tot = Fr(0)
    for rest in itertools.product(support, repeat=m3 - k):
        tot += plugin_var(list(fixed) + list(rest))
    return tot / 3 ** (m3 - k)


# Hoeffding components: g_A for |A| = 1, 2, 3 (by symmetry the variance depends on |A| only)
def gamma(xs_subset):
    k = len(xs_subset)
    out = Fr(0)
    for sub_k in range(k + 1):
        for B in itertools.combinations(range(k), sub_k):
            out += (-1) ** (k - sub_k) * cond_mean([xs_subset[j] for j in B])
    return out


sig = {}
for k in (1, 2, 3):
    sig[k] = sum(gamma(list(xs)) ** 2 for xs in itertools.product(support, repeat=k)) / 3 ** k
Vk = {k: math.comb(m3, k) * sig[k] for k in (1, 2, 3)}
assert sum(Vk.values()) == VarS
# E v_J for S computed on n = 4 points, exactly
EVJ = Fr(0)
for xs in itertools.product(support, repeat=4):
    loo = [plugin_var([xs[j] for j in range(4) if j != i]) for i in range(4)]
    mb = sum(loo) / 4
    EVJ += sum((l_ - mb) ** 2 for l_ in loo) / 81
assert EVJ == sum(k * Vk[k] for k in (1, 2, 3))
print(f'Var S_3 = {VarS} = {float(VarS):.4f}; V1, V2, V3 = {Vk[1]}, {Vk[2]}, {Vk[3]}; E v_J = {EVJ} = {float(EVJ):.4f}')
chk('VarS', VarS, 4, near='Var')
chk('EVJ', EVJ, 4, near='81 samples')
page.text('V1', str(Vk[1]))
page.text('V2', str(Vk[2]))
page.text('V3', str(Vk[3]) if Vk[3].denominator != 1 else str(Vk[3].numerator))
# Tukey's v_J = (3/4) D against the variance of S on all four observations: no fixed relation
vals4 = [plugin_var(list(xs)) for xs in itertools.product(support, repeat=4)]
ES4 = sum(vals4) / 81
VarS4 = sum((v - ES4) ** 2 for v in vals4) / 81
Evj4 = Fr(3, 4) * EVJ
print(f'E v_J = {Evj4} = {float(Evj4):.4f}; Var(S_4) = {VarS4} = {float(VarS4):.4f}; '
      f'(3/4)(V2 + 2 V3) = {float(Fr(3, 4) * (Vk[2] + 2 * Vk[3])):.4f}; difference {float(Evj4 - VarS4):.4f}')
assert VarS4 == Fr(343, 864)
chk('Evj4', Evj4, 3, near='Tukey')
chk('VarS4', VarS4, 3, near='Tukey')
chk('diff4', Evj4 - VarS4, 3, near='Tukey')
chk('34V2', Fr(3, 4) * (Vk[2] + 2 * Vk[3]), 3, near='Tukey')
# the sample total of the same values: E v_J below Var(S_4)
Evj_tot = Fr(0)
tots = []
for xs in itertools.product(support, repeat=4):
    loo = [sum(xs) - xs[i] for i in range(4)]
    mb = sum(loo) / 4
    Evj_tot += Fr(3, 4) * sum((l_ - mb) ** 2 for l_ in loo) / 81
    tots.append(sum(xs))
Et = sum(tots) / 81
Var_tot = sum((t_ - Et) ** 2 for t_ in tots) / 81
print(f'sample total: E v_J = {Evj_tot}, Var(S_4) = {Var_tot}')
assert Evj_tot == Fr(7, 2) and Var_tot == Fr(56, 9)
page.text('total Evj', '7/2', near='sample total')
page.text('total var', '56/9', near='sample total')

print('\n--- Efron-Stein for the correlation, NHANES population, n = 12 ---')
ap = pop.age.to_numpy(float)
yp = pop.sbp.to_numpy(float)


def corr_rows(A_, Y_):
    A_ = A_ - A_.mean(1, keepdims=True)
    Y_ = Y_ - Y_.mean(1, keepdims=True)
    return (A_ * Y_).sum(1) / np.sqrt((A_ ** 2).sum(1) * (Y_ ** 2).sum(1))


ratios, ratios12, vtrue_l, v12_l, enat_l, evj_l = [], [], [], [], [], []
for seed in range(30):
    rg = np.random.default_rng(1000 + seed)
    R = 20_000
    i11 = rg.integers(0, len(pop), size=(R, 11))
    vt = corr_rows(ap[i11], yp[i11]).var()
    i12 = rg.integers(0, len(pop), size=(R, 12))
    A12, Y12 = ap[i12], yp[i12]
    v12 = corr_rows(A12, Y12).var()
    L = np.stack([corr_rows(np.delete(A12, i, 1), np.delete(Y12, i, 1)) for i in range(12)], axis=1)
    nat = ((L - L.mean(1, keepdims=True)) ** 2).sum(1)          # Efron-Stein's natural estimate of Var(r_11)
    vj = 11 / 12 * nat                                          # Tukey's v_J, an estimate of Var(r_12)
    enat_l.append(nat.mean())
    evj_l.append(vj.mean())
    vtrue_l.append(vt)
    v12_l.append(v12)
    ratios.append(nat.mean() / vt)
    ratios12.append(vj.mean() / v12)
rm, rq1, rq3 = sd.median_iqr(ratios)
r2m, r2q1, r2q3 = sd.median_iqr(ratios12)
print(f'Var(r_11) median {np.median(vtrue_l):.5f}; E natural median {np.median(enat_l):.5f}; ratio {rm:.3f} IQR {rq1:.3f} to {rq3:.3f}')
print(f'Var(r_12) median {np.median(v12_l):.5f}; E v_J median {np.median(evj_l):.5f}; ratio {r2m:.3f} IQR {r2q1:.3f} to {r2q3:.3f}')
chk('sd r11', math.sqrt(np.median(vtrue_l)), 3, near='11 adults')
chk('ES ratio', rm, 3, near='Theorem 3')
chk('ES ratio q1', rq1, 3, near='Theorem 3')
chk('ES ratio q3', rq3, 3, near='Theorem 3')
chk('sd r12', math.sqrt(np.median(v12_l)), 3, near='12 adults')
chk('sqrt evj', math.sqrt(np.median(evj_l)), 3, near='12 adults')
chk('ES ratio12', r2m, 3, near='12 adults')

# ---------------------------------------------------------------- Part 5
print('\n=== Part 5: the median ===')
ys = np.sort(y)
med = np.median(y)
vjm = (n - 1) / 4 * (ys[6] - ys[5]) ** 2
loo_m = [np.median(np.delete(y, i)) for i in range(n)]
_, _, vj_check, _ = jack(loo_m, med)
assert abs(vj_check - vjm) < 1e-9
print(f'sorted {np.round(ys, 3).tolist()}; median {med:.3f}; x(6) {ys[5]:.3f}, x(7) {ys[6]:.3f}; jackknife SE {math.sqrt(vjm):.3f}')
chk('median12', med, 3, near='median')
chk('x6', ys[5], 3, near='sixth')
chk('x7', ys[6], 3, near='seventh')
chk('jk se median', math.sqrt(vjm), 3, near='jackknife standard error')
bm = []
for seed in range(30):
    rg = np.random.default_rng(seed)
    bm.append(np.median(y[rg.integers(0, n, size=(2000, n))], axis=1).std(ddof=1))
bmm, bmq1, bmq3 = sd.median_iqr(bm)
print(f'bootstrap SE of median: {bmm:.3f} (IQR {bmq1:.3f} to {bmq3:.3f})')
chk('boot se median', bmm, 3, near='bootstrap')

limit_out = (1 - math.exp(-math.sqrt(0.5))) + math.exp(-math.sqrt(2))
print(f'limit: median of E^2 {math.log(2) ** 2:.4f}; mean 2; P(E^2 < 1/2 or > 2) {limit_out:.4f}')
chk('ln2sq', math.log(2) ** 2, 3, near='median')
chk('limit out', limit_out, 3, near='factor of 2')
for nn in (20, 100, 1000):
    meds, means, outs = [], [], []
    for seed in range(30):
        rg = np.random.default_rng(50_000 + nn + seed)
        R = 10_000
        xs = np.sort(rg.standard_normal((R, nn)), axis=1)
        mm = nn // 2
        medians = (xs[:, mm - 1] + xs[:, mm]) / 2
        vt = medians.var()
        vj = (nn - 1) / 4 * (xs[:, mm] - xs[:, mm - 1]) ** 2
        rat = vj / vt
        meds.append(np.median(rat))
        means.append(rat.mean())
        outs.append(sd.share((rat < 0.5) | (rat > 2)))
    a1, b1, c1 = sd.median_iqr(meds)
    a2, _, _ = sd.median_iqr(means)
    a3, b3, c3 = sd.median_iqr(outs)
    print(f'n = {nn}: median ratio {a1:.3f} ({b1:.3f}-{c1:.3f}); mean ratio {a2:.3f}; '
          f'share off by > 2x {a3:.3f} ({b3:.3f}-{c3:.3f})')
    page.text(f'median row {nn}', f'| {nn:,} | {a1:.3f} | {a2:.2f} | {a3:.3f} |')

# ---------------------------------------------------------------- Worked problems
print('\n=== Worked problems ===')
# Problem: jackknife of the median of four numbers
four = np.array([3.0, 5.0, 6.0, 10.0])
loo4 = [np.median(np.delete(four, i)) for i in range(4)]
_, b4, v4, ps4 = jack(loo4, np.median(four))
print(f'four values {four.tolist()}: loo medians {loo4}; bias {b4}; var {v4}; pseudo {ps4.tolist()}')
assert v4 == 3 / 4 * (6 - 5) ** 2 and b4 == 0
chk('P1 var', Fr(3, 4), 2, section='Worked problems', near='jackknife variance is')
# Problem 2: the square of a mean, data 1, 2, 6, exactly
d3 = [Fr(1), Fr(2), Fr(6)]
xb3 = sum(d3) / 3
loo3 = [((sum(d3) - v_) / 2) ** 2 for v_ in d3]
b3 = 2 * (sum(loo3) / 3 - xb3 ** 2)
s23 = sum((v_ - xb3) ** 2 for v_ in d3) / 2
assert b3 == s23 / 3 == Fr(7, 3) and xb3 ** 2 - b3 == Fr(20, 3) and sum(loo3) / 3 == Fr(61, 6)
print(f'1, 2, 6: mean^2 {xb3 ** 2}, bias {b3}, corrected {xb3 ** 2 - b3}')
chk('P2 corrected', Fr(20, 3), 3, section='Worked problems')
# Problem: ratio estimator: first six adults, mean BMI / mean age? use systolic per year? keep: coefficient of variation
cv = y.std(ddof=1) / y.mean()
loo_cv = [np.delete(y, i).std(ddof=1) / np.delete(y, i).mean() for i in range(n)]
_, bcv, vcv, _ = jack(loo_cv, cv)
print(f'coefficient of variation {cv:.4f}; bias {bcv:.5f}; corrected {cv - bcv:.4f}; SE {math.sqrt(vcv):.4f}')
chk('cv', cv, 4, section='Worked problems')
chk('cv bias', bcv, 4, section='Worked problems')
chk('cv corrected', cv - bcv, 4, section='Worked problems')
chk('cv se', math.sqrt(vcv), 4, section='Worked problems')

print(f'\n[{time.time() - T0:.0f} s]')
page.done()
