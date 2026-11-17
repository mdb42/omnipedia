"""Numbers for the MTH 645 article two-sample-t-test.

Part 1: the NHANES 2017-2018 adult populations compared: men and women; adults aged 18-39 and
  adults aged 60 and over. Size, mean, SD, skewness.
Part 2: worked pooled test: 20 men and 20 women (seed 1). Pooled variance, standard error, t,
  df, p, 95% interval; Welch on the same samples.
Part 3: worked Welch test: 10 adults aged 60+ and 30 aged 18-39 (seed 1), pooled and Welch.
Part 4: the Satterthwaite approximation checked: the variance of V = S1^2/n1 + S2^2/n2 against
  2 E[V]^2 / nu, and the upper 2.5% point of Welch's statistic under H0 (normal populations).
Part 5: Type I error of the pooled and Welch tests for normal populations, by SD ratio and
  design. 30 seeds x 10,000 samples, median and IQR.
Part 6: the same from the real NHANES age-group populations, shifted to a common mean.
Part 7: the F test for equal variances: the worked samples; its Type I error for equal-variance
  populations that are normal, NHANES blood pressure, and lognormal; its power to detect
  unequal variances; and the two-stage procedure (F test, then pooled or Welch).
Part 8: the power given up by Welch when the variances are equal.
Writes data/two-sample-t-test.json for the figure script.

Run: python tools/experiments/applied-statistics/two-sample-t-test.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'two-sample-t-test'
SEEDS = range(30)
REPS = 10_000
out = {}


def skew(x):
    x = np.asarray(x, float)
    return float(np.mean((x - x.mean()) ** 3) / x.std() ** 3)


def pooled(a, b):
    n1, n2 = len(a), len(b)
    s1s, s2s = a.var(ddof=1), b.var(ddof=1)
    sp2 = ((n1 - 1) * s1s + (n2 - 1) * s2s) / (n1 + n2 - 2)
    se = math.sqrt(sp2 * (1 / n1 + 1 / n2))
    return sp2, se, (a.mean() - b.mean()) / se, n1 + n2 - 2


def welch(a, b):
    n1, n2 = len(a), len(b)
    v1, v2 = a.var(ddof=1) / n1, b.var(ddof=1) / n2
    se = math.sqrt(v1 + v2)
    nu = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    return v1, v2, se, (a.mean() - b.mean()) / se, nu


def p2(tv, df):
    return 2 * (1 - sd.t_cdf(abs(tv), df))


print('=== Part 1: populations ===')
A = sd.nhanes_adults()
men = A[A.sex == 1].sbp.to_numpy()
women = A[A.sex == 2].sbp.to_numpy()
young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
old = A[A.age >= 60].sbp.to_numpy()
for name, x in (('men', men), ('women', women), ('aged 18-39', young), ('aged 60+', old)):
    print(f'{name}: N = {len(x)}, mean {x.mean():.2f}, SD {x.std():.2f}, skewness {skew(x):.2f}')
print(f'men - women = {men.mean() - women.mean():.2f}; SD ratio women/men = {women.std() / men.std():.3f}, '
      f'variance ratio {women.var() / men.var():.3f}')
print(f'60+ minus 18-39 = {old.mean() - young.mean():.2f}; SD ratio = {old.std() / young.std():.3f}, '
      f'variance ratio {old.var() / young.var():.3f}')
out['pops'] = dict(young=young.tolist(), old=old.tolist())

print('\n=== Part 2: worked pooled test, 20 men and 20 women (seed 1) ===')
g = np.random.default_rng(1)
a = g.choice(men, 20, replace=False)
b = g.choice(women, 20, replace=False)
print(f'men: mean {a.mean():.3f}, s {a.std(ddof=1):.3f}, s^2 {a.var(ddof=1):.2f}; '
      f'women: mean {b.mean():.3f}, s {b.std(ddof=1):.3f}, s^2 {b.var(ddof=1):.2f}')
sp2, se, tv, df = pooled(a, b)
c = sd.t(0.975, df)
diff = a.mean() - b.mean()
print(f'diff {diff:.3f}; s_p^2 = {sp2:.2f}, s_p = {math.sqrt(sp2):.3f}, SE = {se:.3f}, t = {tv:.3f}, df {df}, '
      f'p = {p2(tv, df):.4f}; t crit {c:.4f}; 95% CI [{diff - c * se:.2f}, {diff + c * se:.2f}]')
v1, v2, sew, tw, nu = welch(a, b)
print(f'Welch: SE = {sew:.3f}, t = {tw:.3f}, nu = {nu:.2f}, p = {p2(tw, nu):.4f}, '
      f'95% CI [{diff - sd.t(0.975, nu) * sew:.2f}, {diff + sd.t(0.975, nu) * sew:.2f}]')
F = a.var(ddof=1) / b.var(ddof=1)
pF = 2 * min(sd.f_cdf(F, 19, 19), 1 - sd.f_cdf(F, 19, 19))
print(f'F = s_men^2 / s_women^2 = {F:.3f}, two-sided p = {pF:.3f}; F_(19,19,0.975) = {sd.f(0.975, 19, 19):.3f}')
out['worked_mw'] = dict(a=a.tolist(), b=b.tolist())

print('\n=== Part 3: worked Welch test, 10 aged 60+ and 30 aged 18-39 (seed 1) ===')
g = np.random.default_rng(1)
a = g.choice(old, 10, replace=False)
b = g.choice(young, 30, replace=False)
n1, n2 = len(a), len(b)
print(f'60+: mean {a.mean():.3f}, s {a.std(ddof=1):.3f}, s^2 {a.var(ddof=1):.2f}; '
      f'18-39: mean {b.mean():.3f}, s {b.std(ddof=1):.3f}, s^2 {b.var(ddof=1):.2f}')
diff = a.mean() - b.mean()
sp2, se, tv, df = pooled(a, b)
c = sd.t(0.975, df)
print(f'pooled: s_p^2 = {sp2:.2f}, s_p = {math.sqrt(sp2):.3f}, SE = {se:.3f}, t = {tv:.3f}, df {df}, '
      f'p = {p2(tv, df):.2e}; 95% CI [{diff - c * se:.2f}, {diff + c * se:.2f}] (t crit {c:.4f})')
v1, v2, sew, tw, nu = welch(a, b)
cw = sd.t(0.975, nu)
cf = sd.t(0.975, math.floor(nu))
print(f'Welch: s1^2/n1 = {v1:.3f}, s2^2/n2 = {v2:.3f}, SE = {sew:.3f}, t = {tw:.3f}')
print(f'   nu = ({v1:.3f} + {v2:.3f})^2 / ({v1:.3f}^2/{n1 - 1} + {v2:.3f}^2/{n2 - 1}) = {(v1 + v2) ** 2:.2f} / '
      f'({v1 ** 2 / (n1 - 1):.3f} + {v2 ** 2 / (n2 - 1):.3f}) = {nu:.2f}; floor {math.floor(nu)}')
print(f'   p (nu) = {p2(tw, nu):.2e}; p (floor) = {p2(tw, math.floor(nu)):.2e}; t crit {cw:.4f} (floor: {cf:.4f}); '
      f'95% CI [{diff - cw * sew:.2f}, {diff + cw * sew:.2f}]; with floor [{diff - cf * sew:.2f}, {diff + cf * sew:.2f}]')
print(f'   bounds on nu: min(n1-1, n2-1) = {min(n1, n2) - 1}, n1 + n2 - 2 = {n1 + n2 - 2}')
print(f'pooled SE / Welch SE = {se / sew:.3f}; population SE sqrt(s1^2/10 + s2^2/30) = '
      f'{math.sqrt(old.var() / 10 + young.var() / 30):.3f}; what pooling assumes, '
      f'sqrt(avg var x (1/10 + 1/30)) [population, weights 9 and 29] = '
      f'{math.sqrt((9 * old.var() + 29 * young.var()) / 38 * (1 / 10 + 1 / 30)):.3f}')
F = a.var(ddof=1) / b.var(ddof=1)
pF = 2 * min(sd.f_cdf(F, n1 - 1, n2 - 1), 1 - sd.f_cdf(F, n1 - 1, n2 - 1))
print(f'F = {F:.3f} on ({n1 - 1}, {n2 - 1}) df, two-sided p = {pF:.4f}; F_(9,29,0.975) = {sd.f(0.975, 9, 29):.3f}')
out['worked_age'] = dict(a=a.tolist(), b=b.tolist())

print('\n=== Part 4: the Satterthwaite approximation (normal, sigma1 = 21.02, sigma2 = 12.85, n 10 and 30) ===')
s1p, s2p, n1, n2 = old.std(), young.std(), 10, 30
EV = s1p ** 2 / n1 + s2p ** 2 / n2
VarV = 2 * (s1p ** 2 / n1) ** 2 / (n1 - 1) + 2 * (s2p ** 2 / n2) ** 2 / (n2 - 1)
nu_true = 2 * EV ** 2 / VarV
print(f'E[V] = {EV:.4f}, Var[V] = {VarV:.4f}, nu from the population SDs = 2E[V]^2/Var[V] = {nu_true:.2f}')
sims_v, sims_q, sims_nu = [], [], []
for seed in SEEDS:
    r = np.random.default_rng(500 + seed)
    xa = r.normal(0, s1p, (REPS, n1))
    xb = r.normal(0, s2p, (REPS, n2))
    va, vb = xa.var(axis=1, ddof=1) / n1, xb.var(axis=1, ddof=1) / n2
    V = va + vb
    tw_ = (xa.mean(axis=1) - xb.mean(axis=1)) / np.sqrt(V)
    nu_ = V ** 2 / (va ** 2 / (n1 - 1) + vb ** 2 / (n2 - 1))
    sims_v.append(V.var())
    sims_q.append(np.quantile(tw_, 0.975))
    sims_nu.append(np.median(nu_))
print(f'simulated Var[V]: median {np.median(sims_v):.4f}; upper 2.5% point of Welch t: median '
      f'{np.median(sims_q):.4f}; t quantile at nu_true {sd.t(0.975, nu_true):.4f}; median estimated nu '
      f'{np.median(sims_nu):.2f}')

print('\n=== Part 5: Type I error, normal populations (group 1 has the larger SD) ===')


def type1(sampler_a, sampler_b, n1, n2, seed0, two_stage=False):
    rp, rw, rs, rf = [], [], [], []
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        xa = sampler_a(r, (REPS, n1))
        xb = sampler_b(r, (REPS, n2))
        s1s, s2s = xa.var(axis=1, ddof=1), xb.var(axis=1, ddof=1)
        dm = xa.mean(axis=1) - xb.mean(axis=1)
        sp2_ = ((n1 - 1) * s1s + (n2 - 1) * s2s) / (n1 + n2 - 2)
        tp = dm / np.sqrt(sp2_ * (1 / n1 + 1 / n2))
        va, vb = s1s / n1, s2s / n2
        tw_ = dm / np.sqrt(va + vb)
        nu_ = (va + vb) ** 2 / (va ** 2 / (n1 - 1) + vb ** 2 / (n2 - 1))
        rej_p = np.abs(tp) > sd.t(0.975, n1 + n2 - 2)
        rej_w = welch_reject(tw_, nu_)
        rp.append(sd.share(rej_p))
        rw.append(sd.share(rej_w))
        if two_stage:
            Fv = s1s / s2s
            lo, hi = sd.f(0.025, n1 - 1, n2 - 1), sd.f(0.975, n1 - 1, n2 - 1)
            fr = (Fv < lo) | (Fv > hi)
            rf.append(sd.share(fr))
            rs.append(sd.share(np.where(fr, rej_w, rej_p)))
    res = dict(pooled=sd.median_iqr(rp), welch=sd.median_iqr(rw))
    if two_stage:
        res['two_stage'] = sd.median_iqr(rs)
        res['f_reject'] = sd.median_iqr(rf)
    return res


# Welch critical values by interpolation over a fine grid of df (exact quantile at grid points)
_DF_GRID = np.concatenate([np.arange(2.0, 30.0, 0.02), np.arange(30.0, 200.0, 0.25), np.arange(200.0, 2001.0, 5.0)])
_CRIT = np.array([sd.t(0.975, v) for v in _DF_GRID])


def welch_reject(tw_, nu_):
    return np.abs(tw_) > np.interp(nu_, _DF_GRID, _CRIT)


# check the interpolation against exact quantiles
chk = [abs(np.interp(v, _DF_GRID, _CRIT) - sd.t(0.975, v)) for v in np.random.default_rng(0).uniform(4, 400, 200)]
print(f'max interpolation error of the Welch critical value (200 random df in [4, 400]): {max(chk):.1e}')

grid = {}
for ratio in (1.0, 1.5, 2.0, 3.0):
    for n1, n2 in ((15, 15), (10, 40), (40, 10)):
        res = type1(lambda r, s, k=ratio: r.normal(0, k, s), lambda r, s: r.normal(0, 1, s), n1, n2,
                    10_000 + int(ratio * 100) + n1, two_stage=True)
        grid[(ratio, n1, n2)] = res
        true_v = ratio ** 2 / n1 + 1 / n2
        pooled_v = ((n1 - 1) * ratio ** 2 + (n2 - 1)) / (n1 + n2 - 2) * (1 / n1 + 1 / n2)
        print(f'   E[pooled variance of the difference] / true variance = {pooled_v:.4f} / {true_v:.4f} = '
              f'{pooled_v / true_v:.3f} (SE ratio {math.sqrt(pooled_v / true_v):.3f})')
        print(f'SD ratio {ratio}, n1 = {n1} (larger SD), n2 = {n2}: pooled {res["pooled"][0]:.4f} '
              f'(IQR {res["pooled"][1]:.4f}-{res["pooled"][2]:.4f}); Welch {res["welch"][0]:.4f} '
              f'(IQR {res["welch"][1]:.4f}-{res["welch"][2]:.4f}); F test rejects {res["f_reject"][0]:.4f}; '
              f'two-stage {res["two_stage"][0]:.4f}')
out['grid'] = {f'{k[0]}|{k[1]}|{k[2]}': {m: v[0] for m, v in val.items()} for k, val in grid.items()}

# a finer curve for the figure: n1 = 10 (larger SD) vs n2 = 40, and the reverse
curve = {'ratio': [], 'small_big': {'pooled': [], 'welch': []}, 'big_small': {'pooled': [], 'welch': []}}
for ratio in (0.33, 0.5, 0.67, 0.8, 1.0, 1.25, 1.5, 2.0, 3.0):
    curve['ratio'].append(ratio)
    res = type1(lambda r, s, k=ratio: r.normal(0, k, s), lambda r, s: r.normal(0, 1, s), 10, 40,
                20_000 + int(ratio * 100))
    curve['small_big']['pooled'].append(res['pooled'][0])
    curve['small_big']['welch'].append(res['welch'][0])
print('figure curve (n1 = 10 with SD ratio x, n2 = 40 with SD 1):')
for i, ratio in enumerate(curve['ratio']):
    print(f'  ratio {ratio}: pooled {curve["small_big"]["pooled"][i]:.4f}, Welch {curve["small_big"]["welch"][i]:.4f}')
out['curve'] = curve

print('\n=== Part 6: Type I error from the NHANES age groups (60+ shifted to the 18-39 mean) ===')
old_c = old - old.mean() + young.mean()
for n1, n2 in ((10, 40), (25, 25), (40, 10), (10, 10)):
    res = type1(lambda r, s: r.choice(old_c, s), lambda r, s: r.choice(young, s), n1, n2, 30_000 + n1 * 7 + n2)
    print(f'n(60+) = {n1}, n(18-39) = {n2}: pooled {res["pooled"][0]:.4f} (IQR {res["pooled"][1]:.4f}-'
          f'{res["pooled"][2]:.4f}); Welch {res["welch"][0]:.4f} (IQR {res["welch"][1]:.4f}-{res["welch"][2]:.4f})')

print('\n=== Part 7: the F test ===')
allsbp = A.sbp.to_numpy()


def f_type1(sampler, n1, n2, seed0):
    lo, hi = sd.f(0.025, n1 - 1, n2 - 1), sd.f(0.975, n1 - 1, n2 - 1)
    rr = []
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        Fv = sampler(r, (REPS, n1)).var(axis=1, ddof=1) / sampler(r, (REPS, n2)).var(axis=1, ddof=1)
        rr.append(sd.share((Fv < lo) | (Fv > hi)))
    return sd.median_iqr(rr)


for name, smp in (('normal', lambda r, s: r.normal(0, 1, s)),
                  ('NHANES all adults', lambda r, s: r.choice(allsbp, s)),
                  ('lognormal', lambda r, s: np.exp(r.normal(0, 1, s)))):
    for k in (10, 25, 100):
        m_, q1, q3 = f_type1(smp, k, k, 40_000 + k)
        print(f'F test, equal variances, {name}, n = {k} each: rejects {m_:.4f} (IQR {q1:.4f}-{q3:.4f})')
print(f'skewness of all-adult SBP {skew(allsbp):.2f}; kurtosis (excess) '
      f'{np.mean((allsbp - allsbp.mean()) ** 4) / allsbp.std() ** 4 - 3:.2f}')
for ratio in (1.5, 2.0):
    for n1, n2 in ((10, 10), (10, 40), (25, 25)):
        res = type1(lambda r, s, k=ratio: r.normal(0, k, s), lambda r, s: r.normal(0, 1, s), n1, n2,
                    50_000 + int(ratio * 10) + n1 + n2, two_stage=True)
        print(f'power of F test to detect SD ratio {ratio}, n = ({n1}, {n2}): {res["f_reject"][0]:.4f}')

print('\n=== Part 8: power, equal variances (normal, delta = 1 SD) ===')


def power(n1, n2, dlt, seed0):
    rp, rw = [], []
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        xa = r.normal(dlt, 1, (REPS, n1))
        xb = r.normal(0, 1, (REPS, n2))
        s1s, s2s = xa.var(axis=1, ddof=1), xb.var(axis=1, ddof=1)
        dm = xa.mean(axis=1) - xb.mean(axis=1)
        sp2_ = ((n1 - 1) * s1s + (n2 - 1) * s2s) / (n1 + n2 - 2)
        rp.append(sd.share(np.abs(dm / np.sqrt(sp2_ * (1 / n1 + 1 / n2))) > sd.t(0.975, n1 + n2 - 2)))
        va, vb = s1s / n1, s2s / n2
        rw.append(sd.share(welch_reject(dm / np.sqrt(va + vb), (va + vb) ** 2 / (va ** 2 / (n1 - 1) + vb ** 2 / (n2 - 1)))))
    return sd.median_iqr(rp), sd.median_iqr(rw)


for n1, n2 in ((5, 5), (10, 10), (10, 40)):
    (pp, *_), (pw, *_) = power(n1, n2, 1.0, 60_000 + n1 + n2)
    print(f'n = ({n1}, {n2}): pooled power {pp:.4f} (theory {sd.two_sample_t_power(1.0, n1, n2, 0.05):.4f}); '
          f'Welch {pw:.4f}')
sd.save(SLUG, out)
print('\n== Reference pass (Nov 2026)')
# The variance of a chi-squared variable: E[Z^4] = 3 for a standard normal Z (numerical check).
rp_z = np.linspace(-12, 12, 240_001)
rp_phi = np.exp(-rp_z ** 2 / 2) / math.sqrt(2 * math.pi)
rp_m4 = float(np.sum(rp_z ** 4 * rp_phi) * (rp_z[1] - rp_z[0]))
print(f'E[Z^4] by numerical integration = {rp_m4:.6f}; Var(Z^2) = {rp_m4 - 1:.6f}')
assert abs(rp_m4 - 3) < 1e-6

# The bounds min(n1, n2) - 1 <= nu <= n1 + n2 - 2 on a grid of variances and sample sizes.
for rp_n1 in (2, 3, 5, 10, 40):
    for rp_n2 in (2, 4, 10, 30, 200):
        for rp_ratio in (1e-6, 0.01, 0.3, 1.0, 2.7, 50.0, 1e6):
            rp_a, rp_b = rp_ratio / rp_n1, 1.0 / rp_n2
            rp_nu = (rp_a + rp_b) ** 2 / (rp_a ** 2 / (rp_n1 - 1) + rp_b ** 2 / (rp_n2 - 1))
            assert min(rp_n1, rp_n2) - 1 - 1e-9 <= rp_nu <= rp_n1 + rp_n2 - 2 + 1e-9
# the upper bound is attained when (s1^2/n1)/(n1-1) = (s2^2/n2)/(n2-1)
rp_a, rp_b = 9.0, 29.0
assert abs((rp_a + rp_b) ** 2 / (rp_a ** 2 / 9 + rp_b ** 2 / 29) - 38) < 1e-12
print('bounds on nu hold on the grid; upper bound attained at proportional terms')

# The bias of the pooled estimate of Var(xbar1 - xbar2):
# E[S_p^2 (1/n1 + 1/n2)] - (s1^2/n1 + s2^2/n2) = (n1 - n2)(s1^2 - s2^2)(n1 + n2 - 1) / (n1 n2 (n1 + n2 - 2)).
for rp_n1, rp_n2, rp_v1, rp_v2 in ((10, 40, 2.25, 1.0), (40, 10, 9.0, 1.0), (15, 15, 4.0, 1.0), (7, 23, 1.0, 1.0),
                                   (77, 161, 0.026 ** 2, 0.025 ** 2)):
    rp_ep = ((rp_n1 - 1) * rp_v1 + (rp_n2 - 1) * rp_v2) / (rp_n1 + rp_n2 - 2) * (1 / rp_n1 + 1 / rp_n2)
    rp_true = rp_v1 / rp_n1 + rp_v2 / rp_n2
    rp_bias = (rp_n1 - rp_n2) * (rp_v1 - rp_v2) * (rp_n1 + rp_n2 - 1) / (rp_n1 * rp_n2 * (rp_n1 + rp_n2 - 2))
    assert abs(rp_ep - rp_true - rp_bias) < 1e-12
    print(f'n = ({rp_n1}, {rp_n2}), variances ({rp_v1:g}, {rp_v2:g}): pooled/true = {rp_ep / rp_true:.3f}')
assert abs(((9 * 2.25 + 39) / 48 * (1 / 10 + 1 / 40)) / (2.25 / 10 + 1 / 40) - 0.62) < 0.005   # the table's 0.62

# Worked problem 1: bone mineral content of newborns (an exercise in the course text's chapter
# on the comparison of two means), from summary statistics.
rp_n1, rp_m1, rp_s1 = 77, 0.098, 0.026
rp_n2, rp_m2, rp_s2 = 161, 0.095, 0.025
rp_se1, rp_se2 = rp_s1 / math.sqrt(rp_n1), rp_s2 / math.sqrt(rp_n2)
rp_c1, rp_c2 = sd.t(0.975, rp_n1 - 1), sd.t(0.975, rp_n2 - 1)
print(f'bone mineral: SE1 {rp_se1:.5f}, t_(76,0.975) {rp_c1:.4f}, CI1 [{rp_m1 - rp_c1 * rp_se1:.4f}, '
      f'{rp_m1 + rp_c1 * rp_se1:.4f}]; SE2 {rp_se2:.5f}, t_(160,0.975) {rp_c2:.4f}, '
      f'CI2 [{rp_m2 - rp_c2 * rp_se2:.4f}, {rp_m2 + rp_c2 * rp_se2:.4f}]')
rp_sp2 = ((rp_n1 - 1) * rp_s1 ** 2 + (rp_n2 - 1) * rp_s2 ** 2) / (rp_n1 + rp_n2 - 2)
rp_se = math.sqrt(rp_sp2 * (1 / rp_n1 + 1 / rp_n2))
rp_t = (rp_m1 - rp_m2) / rp_se
rp_df = rp_n1 + rp_n2 - 2
rp_p = 2 * (1 - sd.t_cdf(abs(rp_t), rp_df))
rp_c = sd.t(0.975, rp_df)
print(f'   pooled: 76 s1^2 = {76 * rp_s1 ** 2:.6f}, 160 s2^2 = {160 * rp_s2 ** 2:.6f}, s_p^2 = {rp_sp2:.7f}, '
      f's_p = {math.sqrt(rp_sp2):.5f}, sqrt(1/77 + 1/161) = {math.sqrt(1 / 77 + 1 / 161):.5f}, SE = {rp_se:.6f}, '
      f't = {rp_t:.3f}, df {rp_df}, p = {rp_p:.4f}, t_(236,0.975) = {rp_c:.4f}, '
      f'CI [{rp_m1 - rp_m2 - rp_c * rp_se:.4f}, {rp_m1 - rp_m2 + rp_c * rp_se:.4f}], margin {rp_c * rp_se:.5f}')

assert abs(math.sqrt(rp_n1) - 8.775) < 5e-4 and abs(math.sqrt(rp_n2) - 12.689) < 5e-4
assert abs(rp_se1 - 0.00296) < 5e-6 and abs(rp_se2 - 0.00197) < 5e-6
assert abs(rp_c1 - 1.9917) < 5e-5 and abs(rp_c2 - 1.9749) < 5e-5
assert abs(rp_c1 * rp_se1 - 0.0059) < 5e-5 and abs(rp_c2 * rp_se2 - 0.0039) < 5e-5
assert [round(rp_m1 - rp_c1 * rp_se1, 4), round(rp_m1 + rp_c1 * rp_se1, 4)] == [0.0921, 0.1039]
assert [round(rp_m2 - rp_c2 * rp_se2, 4), round(rp_m2 + rp_c2 * rp_se2, 4)] == [0.0911, 0.0989]
assert rp_m2 - rp_c2 * rp_se2 < rp_m1 < rp_m2 + rp_c2 * rp_se2 and rp_m1 - rp_c1 * rp_se1 < rp_m2 < rp_m1 + rp_c1 * rp_se1
assert abs(rp_c1 * rp_se1 + rp_c2 * rp_se2 - 0.0098) < 5e-5 and abs(rp_c * rp_se - 0.0069) < 5e-5
assert abs(76 * rp_s1 ** 2 - 0.051376) < 1e-9 and abs(160 * rp_s2 ** 2 - 0.1) < 1e-9
assert abs(rp_sp2 - 0.0006414) < 5e-8 and abs(math.sqrt(rp_sp2) - 0.02533) < 5e-6
assert abs(math.sqrt(1 / 77 + 1 / 161) - 0.13856) < 5e-6 and abs(rp_se - 0.003509) < 5e-7
assert abs(rp_t - 0.855) < 5e-4 and rp_df == 236 and abs(rp_c - 1.9701) < 5e-5 and abs(rp_p - 0.39) < 0.005
assert [round(rp_m1 - rp_m2 - rp_c * rp_se, 4), round(rp_m1 - rp_m2 + rp_c * rp_se, 4)] == [-0.0039, 0.0099]
assert abs(-(rp_m1 - rp_m2 - rp_c * rp_se) / rp_m2 - 0.04) < 0.002 and abs((rp_m1 - rp_m2 + rp_c * rp_se) / rp_m2 - 0.10) < 0.005

# Worked problem 2: Welch's test on the same summary statistics.
rp_v1, rp_v2 = rp_s1 ** 2 / rp_n1, rp_s2 ** 2 / rp_n2
rp_sew = math.sqrt(rp_v1 + rp_v2)
rp_nu = (rp_v1 + rp_v2) ** 2 / (rp_v1 ** 2 / (rp_n1 - 1) + rp_v2 ** 2 / (rp_n2 - 1))
rp_tw = (rp_m1 - rp_m2) / rp_sew
rp_pw = 2 * (1 - sd.t_cdf(abs(rp_tw), rp_nu))
rp_cw = sd.t(0.975, rp_nu)
print(f'   Welch: v1 = {rp_v1:.4e}, v2 = {rp_v2:.4e}, sum {rp_v1 + rp_v2:.4e}, SE = {rp_sew:.6f}, t = {rp_tw:.3f}; '
      f'nu = {(rp_v1 + rp_v2) ** 2:.4e} / ({rp_v1 ** 2 / 76:.4e} + {rp_v2 ** 2 / 160:.4e}) = {rp_nu:.2f}, '
      f'p = {rp_pw:.4f} (floor {math.floor(rp_nu)}: p = {2 * (1 - sd.t_cdf(abs(rp_tw), math.floor(rp_nu))):.4f}), '
      f't crit {rp_cw:.4f}, CI [{rp_m1 - rp_m2 - rp_cw * rp_sew:.4f}, {rp_m1 - rp_m2 + rp_cw * rp_sew:.4f}]')

assert abs(rp_v1 - 8.779e-6) < 5e-10 and abs(rp_v2 - 3.882e-6) < 5e-10 and abs(rp_v1 + rp_v2 - 1.2661e-5) < 5e-10
assert abs(rp_sew - 0.003558) < 5e-7 and abs(rp_tw - 0.843) < 5e-4
assert abs((rp_v1 + rp_v2) ** 2 - 1.6031e-10) < 5e-15 and abs(rp_v1 ** 2 / 76 - 1.0141e-12) < 5e-17
assert abs(rp_v2 ** 2 / 160 - 9.419e-14) < 5e-18 and abs(rp_nu - 144.6) < 0.05 and math.floor(rp_nu) == 144
assert 76 < rp_nu < 236 and abs(rp_cw - 1.9765) < 5e-5 and abs(rp_pw - 0.40) < 0.005
assert abs(2 * (1 - sd.t_cdf(abs(rp_tw), 144)) - 0.40) < 0.005
assert [round(rp_m1 - rp_m2 - rp_cw * rp_sew, 4), round(rp_m1 - rp_m2 + rp_cw * rp_sew, 4)] == [-0.0040, 0.0100]
assert rp_se < rp_sew

# Worked problem 3: the F test of the two variances on the same data.
rp_F = rp_s1 ** 2 / rp_s2 ** 2
rp_pF = 2 * min(sd.f_cdf(rp_F, 76, 160), 1 - sd.f_cdf(rp_F, 76, 160))
print(f'   F = {rp_F:.4f} on (76, 160) df, two-sided p = {rp_pF:.3f}; F_(76,160,0.975) = {sd.f(0.975, 76, 160):.3f}, '
      f'F_(76,160,0.025) = {sd.f(0.025, 76, 160):.3f}')

assert abs(rp_F - 1.0816) < 5e-5 and abs(rp_pF - 0.67) < 0.005
assert abs(sd.f(0.025, 76, 160) - 0.669) < 5e-4 and abs(sd.f(0.975, 76, 160) - 1.455) < 5e-4

# Worked problem 4: equal sample sizes, nu = (n - 1)(s1^2 + s2^2)^2 / (s1^4 + s2^4), on the 20 men
# and 20 women of Part 2 (seed 1).
rp_g = np.random.default_rng(1)
rp_a = rp_g.choice(men, 20, replace=False)
rp_b = rp_g.choice(women, 20, replace=False)
rp_q1, rp_q2 = rp_a.var(ddof=1), rp_b.var(ddof=1)
rp_nue = 19 * (rp_q1 + rp_q2) ** 2 / (rp_q1 ** 2 + rp_q2 ** 2)
print(f'men/women: s1^2 {rp_q1:.2f}, s2^2 {rp_q2:.2f}; (s1^2 + s2^2)^2 = {(rp_q1 + rp_q2) ** 2:.1f}, '
      f's1^4 + s2^4 = {rp_q1 ** 2 + rp_q2 ** 2:.1f}; nu = {rp_nue:.2f}; welch() gives {welch(rp_a, rp_b)[4]:.2f}')
assert abs(rp_nue - welch(rp_a, rp_b)[4]) < 1e-9
# with equal n, nu = (n-1)(1+R)^2/(1+R^2) for R = s1^2/s2^2; smallest value n - 1 as R -> 0 or infinity
for rp_R in (1.0, 2.0, 2.68, 10.0, 1e9):
    print(f'   equal n = 20, variance ratio {rp_R:g}: nu = {19 * (1 + rp_R) ** 2 / (1 + rp_R ** 2):.2f}')
rp_R = rp_q1 / rp_q2
assert abs(rp_q1 - 331.27) < 0.005 and abs(rp_q2 - 420.85) < 0.005 and abs(rp_R - 0.7871) < 5e-5
assert abs((1 + rp_R) ** 2 - 3.1939) < 5e-5 and abs(1 + rp_R ** 2 - 1.6196) < 5e-5 and abs(rp_nue - 37.47) < 0.005
rp_f = lambda R: 19 * (1 + R) ** 2 / (1 + R ** 2)   # noqa: E731
assert abs(rp_f(1) - 38) < 1e-12 and abs(rp_f(2) - 34.20) < 0.005 and abs(rp_f(2.68) - 31.45) < 0.005
assert abs(rp_f(10) - 22.76) < 0.005 and all(19 < rp_f(R) <= 38 for R in np.logspace(-6, 6, 2001))
assert abs(old.var() / young.var() - 2.68) < 0.005

# Review (Nov 2026): third central moments of the two NHANES age groups, and the skewness of a
# difference of two means of n each, (mu3_old - mu3_young) / (var_old + var_young)^1.5 / sqrt(n).
rp_m3y = float(np.mean((young - young.mean()) ** 3))
rp_m3o = float(np.mean((old - old.mean()) ** 3))
rp_skd = (rp_m3o - rp_m3y) / (old.var() + young.var()) ** 1.5
print(f'third central moments: 18-39 {rp_m3y:.0f} (skewness {skew(young):.2f}), 60+ {rp_m3o:.0f} (skewness {skew(old):.2f}); '
      f'skewness of the difference of means x sqrt(n) = {rp_skd:.2f}')
assert round(rp_m3y) == 2090 and round(rp_m3o) == 6976 and round(skew(young), 2) == 0.99 and round(skew(old), 2) == 0.75
assert round(rp_skd, 2) == 0.33
# E[Z^6] = 15 and the third central moment of Z^2 is 8 (numerical check)
rp_m6 = float(np.sum(rp_z ** 6 * rp_phi) * (rp_z[1] - rp_z[0]))
rp_c3 = float(np.sum((rp_z ** 2 - 1) ** 3 * rp_phi) * (rp_z[1] - rp_z[0]))
assert abs(rp_m6 - 15) < 1e-5 and abs(rp_c3 - 8) < 1e-5
# A weighted sum c1 chi2_p + c2 chi2_q matches c chi2_nu in mean, variance and third central moment
# only when c1 = c2: (c1^2 p + c2^2 q)^2 <= (c1 p + c2 q)(c1^3 p + c2^3 q), with equality iff c1 = c2.
for rp_c1, rp_c2, rp_p, rp_q in ((1.0, 1.0, 9, 29), (2.0, 1.0, 9, 29), (0.3, 1.7, 4, 4), (5.0, 4.9, 76, 160)):
    rp_gap = (rp_c1 * rp_p + rp_c2 * rp_q) * (rp_c1 ** 3 * rp_p + rp_c2 ** 3 * rp_q) - (rp_c1 ** 2 * rp_p + rp_c2 ** 2 * rp_q) ** 2
    assert (abs(rp_gap) < 1e-9) == (rp_c1 == rp_c2) and rp_gap > -1e-9
print('reference pass: all assertions passed')
