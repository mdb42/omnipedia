"""Numbers for the MTH 645 article power-and-sample-size-for-a-mean.

Part 1: the power of the z test (sigma known) and the t test (noncentral t, statdata.nct_cdf)
  for the NHANES example: adults aged 60 and over (mean 136.85, SD 21.02 mm Hg) tested against
  the all-adult mean 126.36, at several n; simulated power from the real population.
Part 2: sample size for a target power: the z formula, the NIST t iteration, and the exact
  smallest n by the noncentral t, for (a) the NHANES example with a 5 mm Hg difference and
  sigma 21.02, (b) a new sleep-drug trial (delta 0.5 h, sigma_d 1.23 h), (c) the NIST
  handbook's one-sided example (delta = sigma, alpha 0.05, beta 0.10). Simulated power at the
  chosen n.
Part 3: a table of n by standardized difference and power (two-sided, alpha 0.05).
Part 4: what power depends on: one- vs two-sided, alpha, a planning sigma that is too small,
  attrition.
Part 5: "observed power" as a function of the p-value (z test), and the replication arithmetic.
Part 6: curves for the figures.
Simulations: 30 seeds x 10,000 samples, median and IQR.
Writes data/power-and-sample-size-for-a-mean.json for the figure script.

Run: python tools/experiments/applied-statistics/power-and-sample-size-for-a-mean.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'power-and-sample-size-for-a-mean'
SEEDS = range(30)
REPS = 10_000

pop, age = sd.nhanes_sbp()
mu0 = pop.mean()
old = pop[age >= 60]
mu1, s_old = old.mean(), old.std()
delta = mu1 - mu0
print(f'mu0 = {mu0:.2f}, mu1 (aged 60+) = {mu1:.2f}, sigma = {s_old:.2f}, delta = {delta:.2f}, '
      f'delta/sigma = {delta / s_old:.4f}')


def sim_power(sampler, n, m0, alpha=0.05, sided=2, seed0=0):
    out = []
    c = sd.t(1 - alpha / 2, n - 1) if sided == 2 else sd.t(1 - alpha, n - 1)
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        x = sampler(r, n)
        tt = (x.mean(axis=1) - m0) / (x.std(axis=1, ddof=1) / math.sqrt(n))
        out.append(sd.share(np.abs(tt) > c) if sided == 2 else sd.share(tt > c))
    return sd.median_iqr(out)


print('\n=== Part 1: power for the aged-60+ example (two-sided, alpha 0.05) ===')
lam_unit = delta / s_old
for n in (5, 10, 25, 50):
    lam = lam_unit * math.sqrt(n)
    zc = sd.z(0.975)
    upper = sd.N01.cdf(lam - zc)
    lower = sd.N01.cdf(-lam - zc)
    m, q1, q3 = sim_power(lambda r, k: r.choice(old, (REPS, k)), n, mu0, seed0=6000)
    print(f'n = {n:2d}: lambda = delta sqrt(n)/sigma = {lam:.3f}; z power = Phi({lam:.3f} - 1.960) + '
          f'Phi(-{lam:.3f} - 1.960) = {upper:.4f} + {lower:.6f} = {upper + lower:.4f}; '
          f't power (normal) = {sd.t_test_power(lam_unit, n, 0.05):.4f}; simulated {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 2: sample size ===')


def n_z(d_over_s, alpha, power, sided=2):
    za = sd.z(1 - alpha / 2) if sided == 2 else sd.z(1 - alpha)
    raw = ((za + sd.z(power)) / d_over_s) ** 2
    return raw, math.ceil(raw)


def n_nist_iter(d_over_s, alpha, power, sided=2, start=None):
    nn = start
    steps = []
    for _ in range(20):
        ta = sd.t(1 - alpha / 2, nn - 1) if sided == 2 else sd.t(1 - alpha, nn - 1)
        tb = sd.t(power, nn - 1)
        raw = ((ta + tb) / d_over_s) ** 2
        nxt = math.ceil(raw)
        steps.append((nn, ta, tb, raw, nxt))
        if nxt == nn:
            break
        nn = nxt
    return steps


def n_exact(d_over_s, alpha, power, sided=2):
    nn = 2
    while sd.t_test_power(d_over_s, nn, alpha, sided) < power:
        nn += 1
    return nn


cases = {
    'sbp5': (5.0 / s_old, 0.05, 0.80, 2),
    'sbp5_90': (5.0 / s_old, 0.05, 0.90, 2),
    'sleep': (0.5 / 1.23, 0.05, 0.80, 2),
    'sleep_90': (0.5 / 1.23, 0.05, 0.90, 2),
    'nist': (1.0, 0.05, 0.90, 1),
    'old_delta': (lam_unit, 0.05, 0.80, 2),
}
out2 = {}
for name, (ds, a, pw, sided) in cases.items():
    raw, nz = n_z(ds, a, pw, sided)
    steps = n_nist_iter(ds, a, pw, sided, start=nz)
    ne = n_exact(ds, a, pw, sided)
    print(f'[{name}] delta/sigma = {ds:.4f}, alpha {a}, power {pw}, {sided}-sided')
    print(f'   z formula: (({sd.z(1 - a / 2) if sided == 2 else sd.z(1 - a):.4f} + {sd.z(pw):.4f}) / {ds:.4f})^2 '
          f'= {raw:.3f} -> {nz}; t power at n = {nz}: {sd.t_test_power(ds, nz, a, sided):.4f}')
    for nn, ta, tb, r_, nxt in steps:
        print(f'   NIST t iteration: n = {nn}: t_a = {ta:.4f}, t_b = {tb:.4f}, n = {r_:.3f} -> {nxt}')
    print(f'   exact (noncentral t) smallest n: {ne}, power {sd.t_test_power(ds, ne, a, sided):.4f}; '
          f'at n - 1 = {ne - 1}: {sd.t_test_power(ds, ne - 1, a, sided):.4f}')
    out2[name] = (nz, ne)

m, q1, q3 = sim_power(lambda r, k: r.normal(0.5, 1.23, (REPS, k)), out2['sleep'][1], 0.0, seed0=6500)
print(f'sleep trial, normal differences (mean 0.5, SD 1.23), n = {out2["sleep"][1]}: simulated power {m:.4f} '
      f'(IQR {q1:.4f}-{q3:.4f})')
m, q1, q3 = sim_power(lambda r, k: r.normal(0.5, 1.23, (REPS, k)), out2['sleep'][0], 0.0, seed0=6600)
print(f'   at the z-formula n = {out2["sleep"][0]}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
# NHANES 5 mm Hg: shift the aged-60+ population so that its mean is mu0 + 5
shifted = old - mu1 + mu0 + 5.0
ne = out2['sbp5'][1]
m, q1, q3 = sim_power(lambda r, k: r.choice(shifted, (REPS, k)), ne, mu0, seed0=6700)
print(f'aged-60+ population shifted to mean mu0 + 5, n = {ne}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
ne = out2['old_delta'][1]
m, q1, q3 = sim_power(lambda r, k: r.choice(old, (REPS, k)), ne, mu0, seed0=6800)
print(f'aged-60+ population itself (delta {delta:.2f}), n = {ne}: simulated power {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 3: table, two-sided alpha 0.05 ===')
table = []
for ds in (0.2, 0.25, 0.5, 0.75, 1.0):
    row = [ds]
    for pw in (0.8, 0.9):
        raw, nz = n_z(ds, 0.05, pw)
        ne = n_exact(ds, 0.05, pw)
        row += [nz, ne]
        print(f'  delta/sigma = {ds}: power {pw}: z formula {raw:.2f} -> {nz}; exact t {ne}')
    table.append(row)
print(f'  (z_0.975 + z_0.80)^2 = {(sd.z(0.975) + sd.z(0.8)) ** 2:.4f}; (z_0.975 + z_0.90)^2 = '
      f'{(sd.z(0.975) + sd.z(0.9)) ** 2:.4f}')

print('\n=== Part 4: what power depends on (sbp5 design) ===')
ds = 5.0 / s_old
nz = out2['sbp5'][1]
print(f'  n = {nz}, two-sided alpha 0.05: t power {sd.t_test_power(ds, nz, 0.05):.4f}')
print(f'  same n, one-sided alpha 0.05: {sd.t_test_power(ds, nz, 0.05, 1):.4f}; one-sided n for 80%: '
      f'z {n_z(ds, 0.05, 0.8, 1)[1]}, exact {n_exact(ds, 0.05, 0.8, 1)}')
print(f'  same n, two-sided alpha 0.01: {sd.t_test_power(ds, nz, 0.01):.4f}; n for 80% at 0.01: '
      f'exact {n_exact(ds, 0.01, 0.8)}')
for infl in (1.1, 1.25):
    print(f'  true sigma {infl} x planning value: power {sd.t_test_power(ds / infl, nz, 0.05):.4f}')
for half in (2.5,):
    print(f'  true difference {half} mm Hg instead of 5: power {sd.t_test_power(half / s_old, nz, 0.05):.4f}; '
          f'n needed for 80%: exact {n_exact(half / s_old, 0.05, 0.8)}')
d_out = 0.15
print(f'  attrition 15%: recruit n / (1 - 0.15) = {nz / (1 - d_out):.2f} -> {math.ceil(nz / (1 - d_out))}')

print('\n=== Part 5: observed power and replication ===')
zc = sd.z(0.975)
obs = []
for p in (0.5, 0.2, 0.1, 0.05, 0.01, 0.005, 0.001):
    zo = sd.z(1 - p / 2)
    pw = sd.N01.cdf(zo - zc) + sd.N01.cdf(-zo - zc)
    obs.append((p, zo, pw))
    print(f'  two-sided p = {p}: |z| = {zo:.3f}, "observed power" = {pw:.4f}')
print(f'  two studies each with power 0.8: both significant {0.8 * 0.8:.2f}; exactly one {2 * 0.8 * 0.2:.2f}')
print(f'  power 0.5: both {0.25:.2f}, exactly one {0.5:.2f}')

print('\n=== Part 6: curves ===')
diffs = np.round(np.linspace(-15, 15, 121), 3)
curves = {}
for n in (10, 25, 50):
    curves[n] = [sd.t_test_power(dd / s_old, n, 0.05) for dd in diffs]
    print(f'  n = {n}: power at difference 5: {sd.t_test_power(5 / s_old, n, 0.05):.4f}, '
          f'at 10.49: {sd.t_test_power(lam_unit, n, 0.05):.4f}')
ns = list(range(2, 121))
pn = {'5': [sd.t_test_power(5.0 / s_old, k, 0.05) for k in ns],
      'delta': [sd.t_test_power(lam_unit, k, 0.05) for k in ns]}
print(f'  power at n = 120: difference 5: {pn["5"][-1]:.4f}; difference {delta:.2f}: {pn["delta"][-1]:.4f}')

sd.save(SLUG, {
    'diffs': diffs.tolist(), 'curves': {str(k): v for k, v in curves.items()},
    'ns': ns, 'pn': pn, 'sigma': s_old, 'lam_unit': lam_unit, 'obs': obs,
})

print('\n== Reference pass (Nov 2026)')
# Every number added to the article is recomputed and asserted here.
Phi = sd.N01.cdf
# The sample size that gives the older-adult test 80% power against its true difference.
assert out2['old_delta'][1] == 34
# Properties of the z power function: alpha at lambda = 0, symmetric in lambda, increasing to 1.
# (Review, Nov 2026: symmetry is checked by simulation, not by adding the same two terms in the other
# order. Normal samples of 25 with mean +0.4 and -0.4, sigma 1, tested against 0 with sigma known.)
rs = np.random.default_rng(31)
zs = rs.standard_normal((200_000, 25)).mean(axis=1) * 5
rej_up = np.mean(np.abs(zs + 0.4 * 5) >= zc)
rej_dn = np.mean(np.abs(zs - 0.4 * 5) >= zc)
formula = Phi(2.0 - zc) + Phi(-2.0 - zc)
print(f'z power at lambda = +2 and -2 by simulation: {rej_up:.4f}, {rej_dn:.4f}; formula {formula:.4f}')
assert abs(rej_up - formula) < 0.004 and abs(rej_dn - formula) < 0.004
assert abs(2 * Phi(-zc) - 0.05) < 1e-9 and Phi(40 - zc) + Phi(-40 - zc) > 1 - 1e-12
assert abs(sd.t_test_power(0.3, 20, 0.05) - sd.t_test_power(-0.3, 20, 0.05)) < 1e-9
assert abs(sd.t_test_power(0.0, 20, 0.05) - 0.05) < 1e-9
# The density of the square root of a chi-squared variable, from the chi-squared density by the
# change of variable v = w^2: g(w) = 2 w f(w^2).
for nu in (4, 9, 24):
    for wv in (0.5, 2.0, 4.5):
        f_v = (wv * wv) ** (nu / 2 - 1) * math.exp(-wv * wv / 2) / (2 ** (nu / 2) * math.gamma(nu / 2))
        g_w = wv ** (nu - 1) * math.exp(-wv * wv / 2) / (2 ** (nu / 2 - 1) * math.gamma(nu / 2))
        assert abs(2 * wv * f_v - g_w) < 1e-12 * max(1.0, g_w)
        hstep = 1e-5
        slope = (sd.chi2_cdf((wv + hstep) ** 2, nu) - sd.chi2_cdf((wv - hstep) ** 2, nu)) / (2 * hstep)
        assert abs(slope - g_w) < 1e-6
# Doubling the difference against doubling n (the example after the power function).
assert round(lam_unit * math.sqrt(5), 3) == 1.116 and round(lam_unit * math.sqrt(10), 3) == 1.578
# Doubling the difference gives the power of four times the sample, and more than twice the sample.
assert abs(sd.z_test_power(2 * lam_unit, 5, 0.05) - sd.z_test_power(lam_unit, 20, 0.05)) < 1e-12
assert sd.z_test_power(2 * lam_unit, 5, 0.05) > sd.z_test_power(lam_unit, 10, 0.05)
# Review (Nov 2026). The lambda column from rounded and unrounded inputs.
print(f'unrounded delta {delta:.4f}, sigma {s_old:.4f}; lambda at 25 and 50: {lam_unit * 5:.3f}, '
      f'{lam_unit * math.sqrt(50):.3f}; from 10.49 and 21.02: {10.49 * 5 / 21.02:.3f}, {10.49 * math.sqrt(50) / 21.02:.3f}')
assert round(delta, 3) == 10.488 and round(s_old, 3) == 21.024
assert (round(lam_unit * 5, 3), round(lam_unit * math.sqrt(50), 3)) == (2.494, 3.528)
assert (round(10.49 * 5 / 21.02, 3), round(10.49 * math.sqrt(50) / 21.02, 3)) == (2.495, 3.529)
assert (round(10.49 * math.sqrt(5) / 21.02, 3), round(10.49 * math.sqrt(10) / 21.02, 3)) == (1.116, 1.578)
# The t test's power tends to 1. The critical values are bounded by sqrt(3/alpha) for n >= 4, and the
# power is at least 1 - P(Z0 < -lambda/2) - (2c/lambda)^2; the exact power respects the bound and rises.
cb = math.sqrt(3 / 0.05)
prev = 0.0
for nn in (4, 10, 30, 100, 1000, 5000, 20000):
    assert sd.t(0.975, nn - 1) <= cb
    lam = 0.2 * math.sqrt(nn)
    bound = 1 - Phi(-lam / 2) - (2 * cb / lam) ** 2
    exact = sd.t_test_power(0.2, nn, 0.05)
    print(f'n = {nn}: t_(n-1,0.975) = {sd.t(0.975, nn - 1):.3f} <= {cb:.3f}; lower bound {bound:.4f}; power {exact:.4f}')
    assert exact >= bound and exact >= prev and (exact > prev or exact > 0.9999)
    prev = exact
lam6 = 0.2 * math.sqrt(1_000_000)
assert round(bound, 2) == 0.70 and 1 - Phi(-lam6 / 2) - (2 * cb / lam6) ** 2 > 0.99

# Problem 1: bone mineral content (course text exercise). delta = 1, sigma = 2, two-sided 0.05.
pw = {}
for nn in (25, 40, 43):
    lam = 1 * math.sqrt(nn) / 2
    pw[nn] = (lam, Phi(lam - zc), Phi(-lam - zc))
    print(f'P1: n = {nn}: lambda = {lam:.3f}; Phi({lam - zc:.3f}) + Phi({-lam - zc:.3f}) = {pw[nn][1]:.4f} + '
          f'{pw[nn][2]:.7f} = {pw[nn][1] + pw[nn][2]:.3f}; t test {sd.t_test_power(0.5, nn, 0.05):.4f}')
assert round(pw[25][0], 3) == 2.5 and round(pw[25][0] - zc, 3) == 0.540 and round(pw[25][1] + pw[25][2], 3) == 0.705
assert round(pw[25][2], 6) == 0.000004
assert round(pw[40][0], 3) == 3.162 and round(pw[40][0] - zc, 3) == 1.202 and round(pw[40][1] + pw[40][2], 3) == 0.885
raw90, n90 = n_z(0.5, 0.05, 0.90)
print(f'P1(c): (({zc:.4f} + {sd.z(0.90):.4f}) x 2 / 1)^2 = {raw90:.2f} -> {n90}; z power at {n90}: '
      f'{pw[43][1] + pw[43][2]:.4f}, at 42: {Phi(math.sqrt(42) / 2 - zc):.4f}; exact t n = {n_exact(0.5, 0.05, 0.90)} '
      f'(power {sd.t_test_power(0.5, 44, 0.05):.4f}; at 43: {sd.t_test_power(0.5, 43, 0.05):.4f})')
assert (round(raw90, 2), n90) == (42.03, 43) and round(sd.z(0.90), 4) == 1.2816
assert round(pw[43][1] + pw[43][2], 3) == 0.906 and round(Phi(math.sqrt(42) / 2 - zc), 4) == 0.8998
assert n_exact(0.5, 0.05, 0.90) == 44 and round(sd.t_test_power(0.5, 43, 0.05), 3) == 0.893
assert round(sd.t_test_power(0.5, 44, 0.05), 4) == 0.9000 and sd.t_test_power(0.5, 44, 0.05) >= 0.90
assert round(sd.t_test_power(0.5, 25, 0.05), 3) == 0.670 and round(sd.t_test_power(0.5, 40, 0.05), 3) == 0.869
# Problem 2: a one-sided sleep trial, 80% power, alpha 0.05, delta 0.5 h, sigma 1.23 h.
raw1, n1 = n_z(0.5 / 1.23, 0.05, 0.80, 1)
ne1 = n_exact(0.5 / 1.23, 0.05, 0.80, 1)
print(f'P2: (({sd.z(0.95):.4f} + {sd.z(0.80):.4f}) x 1.23 / 0.5)^2 = {raw1:.2f} -> {n1}; t power at {n1}: '
      f'{sd.t_test_power(0.5 / 1.23, n1, 0.05, 1):.4f}; exact {ne1} (power {sd.t_test_power(0.5 / 1.23, ne1, 0.05, 1):.4f})')
assert (round(raw1, 2), n1, ne1) == (37.41, 38, 39) and round(sd.z(0.95), 4) == 1.6449 and round(sd.z(0.80), 4) == 0.8416
assert round(sd.t_test_power(0.5 / 1.23, 38, 0.05, 1), 4) == 0.7924
assert round(sd.t_test_power(0.5 / 1.23, 39, 0.05, 1), 4) == 0.8018
assert out2['sleep'] == (48, 50)
# Problem 3: "observed power" of the older-adult sample with two-sided p = 0.081.
zo = sd.z(1 - 0.081 / 2)
op = Phi(zo - zc) + Phi(-zo - zc)
print(f'P3: p = 0.081: |z| = {zo:.3f}; Phi({zo - zc:.3f}) + Phi({-zo - zc:.3f}) = {Phi(zo - zc):.4f} + '
      f'{Phi(-zo - zc):.4f} = {op:.3f}; design power at n = 25: {sd.t_test_power(lam_unit, 25, 0.05):.3f}')
assert round(zo, 3) == 1.745 and round(zo - zc, 3) == -0.215 and round(-zo - zc, 3) == -3.705
assert round(Phi(zo - zc), 4) == 0.4149 and round(Phi(-zo - zc), 4) == 0.0001 and round(op, 3) == 0.415
assert round(sd.t_test_power(lam_unit, 25, 0.05), 3) == 0.668
# Intermediate values shown in the solutions.
assert round((zc + sd.z(0.90)) * 2, 3) == 6.483 and round((sd.z(0.95) + sd.z(0.80)) * 1.23 / 0.5, 3) == 6.117
assert round(zc * 2 / math.sqrt(25), 3) == 0.784 and round((1 - zc * 0.4) / 0.4, 3) == 0.540
assert round(Phi(math.sqrt(43) / 2 - zc), 3) == 0.906 and round(math.sqrt(43) / 2 - zc, 3) == 1.319
assert round(1 - 39 / 50, 2) == 0.22 and round(1 - 38 / 48, 2) == 0.21
print('reference pass checks passed')
