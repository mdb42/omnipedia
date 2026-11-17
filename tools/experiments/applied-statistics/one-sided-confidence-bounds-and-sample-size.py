"""Numbers for the Library article one-sided-confidence-bounds-and-sample-size.

Part 1: one-sided 95% bounds for Student's sleep data (statdata.SLEEP).
Part 2: coverage of one-sided 95% t bounds (normal population and NHANES systolic blood
  pressure, n = 10), and what happens when the side is chosen after seeing which way the sample
  mean falls relative to a reference value mu0 (normal population, n = 10, t bounds).
Part 3: sample size for a two-sided interval of a given half-width E: the z formula, the
  t iteration, and the probability ("assurance") that the realized t interval is at least as
  narrow as planned, exactly under normality (chi-squared) and by simulation. Examples: the
  sleep data (planning sigma 1.23 h, E = 0.5 h) and NHANES systolic blood pressure (sigma 20.12
  mm Hg, E = 2 mm Hg).
Simulations: 30 seeds x 10,000 samples, median and IQR.
Writes data/one-sided-confidence-bounds-and-sample-size.json for the figure script.

Run: python tools/experiments/applied-statistics/one-sided-confidence-bounds-and-sample-size.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'one-sided-confidence-bounds-and-sample-size'
SEEDS = range(30)
REPS = 10_000

print('=== Part 1: one-sided bounds, sleep data ===')
d = sd.sleep_differences()
n = len(d)
dbar, s = d.mean(), d.std(ddof=1)
se = s / math.sqrt(n)
t95 = sd.t(0.95, n - 1)
t975 = sd.t(0.975, n - 1)
print(f'dbar = {dbar:.3f}, s_d = {s:.4f}, SE = {se:.4f}')
print(f't_(9,0.95) = {t95:.4f}: lower bound {dbar - t95 * se:.3f}, upper bound {dbar + t95 * se:.3f}')
print(f't_(9,0.975) = {t975:.4f}: two-sided 95% [{dbar - t975 * se:.3f}, {dbar + t975 * se:.3f}]')
print(f't_(9,0.99) = {sd.t(0.99, 9):.4f}: 99% lower bound {dbar - sd.t(0.99, 9) * se:.3f}')
print(f'z_0.95 = {sd.z(0.95):.4f}, z_0.975 = {sd.z(0.975):.4f}, z_0.99 = {sd.z(0.99):.4f}')
# the largest one-sided level whose lower bound is still above zero
lev0 = sd.t_cdf(dbar / se, n - 1)
print(f'lower bound reaches 0 at confidence level {lev0:.5f} (one-sided p-value {1 - lev0:.5f})')

print('\n=== Part 2a: coverage of one-sided 95% t bounds, n = 10 ===')
pop, _ = sd.nhanes_sbp()
mu_sbp, sigma_sbp = pop.mean(), pop.std()
for kind in ('normal', 'sbp'):
    lo_c, hi_c = [], []
    for seed in SEEDS:
        r = np.random.default_rng(500 + seed)
        if kind == 'normal':
            x, mu = r.standard_normal((REPS, 10)), 0.0
        else:
            x, mu = r.choice(pop, (REPS, 10)), mu_sbp
        xb = x.mean(axis=1)
        sem = x.std(axis=1, ddof=1) / math.sqrt(10)
        lo_c.append(sd.share(xb - t95 * sem <= mu))
        hi_c.append(sd.share(xb + t95 * sem >= mu))
    a = sd.median_iqr(lo_c)
    b = sd.median_iqr(hi_c)
    print(f'{kind:6s}: lower bound covers {a[0]:.4f} (IQR {a[1]:.4f}-{a[2]:.4f}); '
          f'upper bound covers {b[0]:.4f} (IQR {b[1]:.4f}-{b[2]:.4f})')

print('\n=== Part 2b: side chosen after looking (normal population, sigma = 1, n = 10) ===')
offsets = [0.0, 0.25, 0.5, 1.0, 2.0, 3.0]  # (mu - mu0) in units of sigma/sqrt(n)
post = {}
for off in offsets:
    miss = []
    for seed in SEEDS:
        r = np.random.default_rng(700 + seed)
        x = r.standard_normal((REPS, 10))
        mu = 0.0
        mu0 = mu - off / math.sqrt(10)
        xb = x.mean(axis=1)
        sem = x.std(axis=1, ddof=1) / math.sqrt(10)
        lower_chosen = xb > mu0
        missed = np.where(lower_chosen, xb - t95 * sem > mu, xb + t95 * sem < mu)
        miss.append(sd.share(missed))
    m, q1, q3 = sd.median_iqr(miss)
    post[off] = m
    print(f'mu - mu0 = {off:.2f} SE: miss rate {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 3: sample size ===')


def n_z(sigma, E, p):
    raw = (sd.z(p) * sigma / E) ** 2
    return raw, math.ceil(raw)


def n_t_iter(sigma, E, p, start):
    steps, nn = [], start
    for _ in range(20):
        tq = sd.t(p, nn - 1)
        raw = (tq * sigma / E) ** 2
        nxt = math.ceil(raw)
        steps.append((nn, tq, raw, nxt))
        if nxt == nn:
            break
        nn = nxt
    return steps


def assurance_normal(nn, sigma, E, p=0.975):
    """P(t_{n-1,p} S / sqrt(n) <= E) when the data are normal with SD sigma."""
    tq = sd.t(p, nn - 1)
    c = (E * math.sqrt(nn) / (tq * sigma)) ** 2 * (nn - 1)
    return sd.chi2_cdf(c, nn - 1)


examples = {'sleep': (1.23, 0.5), 'sbp': (round(float(sigma_sbp), 2), 2.0)}
out3 = {}
for name, (sigma, E) in examples.items():
    raw, nz = n_z(sigma, E, 0.975)
    print(f'\n[{name}] sigma = {sigma}, E = {E}: z formula n = (1.96 * {sigma} / {E})^2 = {raw:.2f} -> {nz}')
    steps = n_t_iter(sigma, E, 0.975, nz)
    for nn, tq, r_, nxt in steps:
        print(f'   t iteration: n = {nn}, t_(n-1,0.975) = {tq:.4f}, (t*sigma/E)^2 = {r_:.2f} -> {nxt}')
    nt = steps[-1][3]
    a_norm = assurance_normal(nt, sigma, E)
    print(f'   with n = {nt}: P(realized half-width <= E) under normality = {a_norm:.4f}')
    # smallest n with 90% assurance
    nn = nt
    while assurance_normal(nn, sigma, E) < 0.90:
        nn += 1
    print(f'   smallest n with assurance >= 0.90: {nn} (assurance {assurance_normal(nn, sigma, E):.4f}); '
          f'that is {nn / nt:.2f} times the t-iteration n')
    out3[name] = {'nz': nz, 'nt': nt, 'n90': nn, 'a': a_norm}
    if name == 'sbp':
        sims = []
        for seed in SEEDS:
            r = np.random.default_rng(900 + seed)
            x = r.choice(pop, (REPS, nt))
            hw = sd.t(0.975, nt - 1) * x.std(axis=1, ddof=1) / math.sqrt(nt)
            sims.append(sd.share(hw <= E))
        m, q1, q3 = sd.median_iqr(sims)
        print(f'   NHANES population, n = {nt}: share of t intervals with half-width <= {E}: '
              f'{m:.4f} (IQR {q1:.4f}-{q3:.4f})')
        sims = []
        for seed in SEEDS:
            r = np.random.default_rng(950 + seed)
            x = r.choice(pop, (REPS, nn))
            hw = sd.t(0.975, nn - 1) * x.std(axis=1, ddof=1) / math.sqrt(nn)
            sims.append(sd.share(hw <= E))
        m, q1, q3 = sd.median_iqr(sims)
        print(f'   NHANES population, n = {nn}: share with half-width <= {E}: {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
        kurt = ((pop - mu_sbp) ** 4).mean() / sigma_sbp ** 4
        print(f'   NHANES SBP kurtosis = {kurt:.2f} (normal: 3)')
    else:
        sims = []
        for seed in SEEDS:
            r = np.random.default_rng(800 + seed)
            x = r.normal(0, sigma, (REPS, nt))
            hw = sd.t(0.975, nt - 1) * x.std(axis=1, ddof=1) / math.sqrt(nt)
            sims.append(sd.share(hw <= E))
        m, q1, q3 = sd.median_iqr(sims)
        print(f'   simulated (normal, n = {nt}): {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n[sbp] other half-widths, 95% two-sided, z formula:')
curve = []
for E in (1, 2, 3, 4, 5, 6, 8, 10):
    raw, nz = n_z(round(float(sigma_sbp), 2), E, 0.975)
    raw1, nz1 = n_z(round(float(sigma_sbp), 2), E, 0.95)
    curve.append((E, nz, nz1))
    print(f'   E = {E:2d}: two-sided n = {nz} ({raw:.1f}); one-sided 95% bound within E: n = {nz1} ({raw1:.1f})')

sd.save(SLUG, {
    'dbar': dbar, 'se': se, 't95': t95, 't975': t975, 'd': d.tolist(),
    'post_offsets': offsets, 'post_miss': [post[o] for o in offsets],
    'curve': curve, 'sigma_sbp': float(sigma_sbp),
})

print('\n== Reference pass (Nov 2026)')
# Every number added to the article is recomputed and asserted here.
# The level at which the sleep lower bound reaches zero: t = dbar/SE, level P(T_9 <= t).
assert round(dbar / se, 3) == 4.062 and round(lev0, 5) == 0.99858
# A bound chosen after looking, mu = mu0: the reported bound misses exactly when |T| > t_(n-1,0.95).
# For mu > mu0: miss rate = 0.05 + P(T < -c and xbar < mu0). Checked on simulated normal samples.
r = np.random.default_rng(4242)
x = r.standard_normal((400_000, 10))
xb = x.mean(axis=1)
sem = x.std(axis=1, ddof=1) / math.sqrt(10)
tt = xb / sem
for off in (0.0, 1.0, 2.0):
    mu0 = -off / math.sqrt(10)          # true mean 0
    missed = np.where(xb > mu0, xb - t95 * sem > 0, xb + t95 * sem < 0)
    by_formula = (tt > t95) | ((tt < -t95) & (xb < mu0))
    assert np.array_equal(missed, by_formula)
    print(f'side chosen after looking, mu - mu0 = {off} SE: miss rate {missed.mean():.4f} '
          f'= P(T > c) {np.mean(tt > t95):.4f} + P(T < -c, xbar < mu0) {np.mean((tt < -t95) & (xb < mu0)):.4f}')
assert abs(2 * (1 - sd.t_cdf(t95, 9)) - 0.10) < 1e-9
# Review (Nov 2026): the formula evaluated exactly, 0.05 + E[Phi(min(-c sqrt(V/9), -delta))] with
# V chi-squared on 9 degrees of freedom (midpoint rule), against the simulations.
hh = 120 / 400_000
vg = hh * (np.arange(400_000) + 0.5)
f9 = vg ** 3.5 * np.exp(-vg / 2) / (2 ** 4.5 * math.gamma(4.5))
Phi_v = np.vectorize(sd.N01.cdf)
exact_row = {}
for off in (0.0, 0.5, 1.0, 2.0, 3.0):
    exact_row[off] = 0.05 + float(np.sum(Phi_v(np.minimum(-t95 * np.sqrt(vg / 9), -off)) * f9) * hh)
    mu0 = -off / math.sqrt(10)
    sim_big = np.mean((tt > t95) | ((tt < -t95) & (xb < mu0)))
    print(f'exact miss rate, mu - mu0 = {off} SE: {exact_row[off]:.4f}; 400,000 samples {sim_big:.4f}; '
          f'30-seed median {post[off]:.4f}')
    assert abs(sim_big - exact_row[off]) < 0.0015 and abs(post[off] - exact_row[off]) < 0.0015
assert [round(exact_row[o], 4) for o in (0.0, 0.5, 1.0, 2.0, 3.0)] == [0.1000, 0.1000, 0.0992, 0.0698, 0.0513]
# P(S > sigma) for a normal sample of 26, and the variance of S^2 by kurtosis.
p_above = 1 - sd.chi2_cdf(25, 25)
print(f'P(S > sigma), n = 26, normal: {p_above:.3f}')
assert round(p_above, 2) == 0.46
kurt = ((pop - mu_sbp) ** 4).mean() / sigma_sbp ** 4
ratio426 = ((426 - 1) * kurt - (426 - 3)) / (2 * 426)
print(f'kurtosis {kurt:.2f}; Var(S^2) relative to the normal value at n = 426: {ratio426:.2f}')
assert round(kurt, 2) == 4.68 and round(ratio426, 2) == 1.84
# The formula with kurtosis 3 against simulated normal samples of 10 (variance of S^2 is 2/9 for sigma = 1).
v_norm = x.var(axis=1, ddof=1).var()
print(f'Var(S^2), n = 10, normal: simulated {v_norm:.4f}, formula {(3 - 7 / 9) / 10:.4f}')
assert abs(v_norm / ((3 - 7 / 9) / 10) - 1) < 0.02
# The formula against simulation: samples of 10 from the NHANES population (with replacement).
s2 = r.choice(pop, (400_000, 10)).var(axis=1, ddof=1)
v_formula = sigma_sbp ** 4 / 10 * (kurt - 7 / 9)
print(f'Var(S^2), n = 10, NHANES: simulated {s2.var():.0f}, formula {v_formula:.0f}')
assert abs(s2.var() / v_formula - 1) < 0.03

# Problem 1: gestational ages (course text exercise), sigma = 3.6 known.
ra, na = n_z(3.6, 1.5, 0.975)
rb, nb = n_z(3.6, 1.0, 0.975)
print(f'P1: (a) {sd.z(0.975) * 3.6 / 1.5:.3f}^2 = {ra:.2f} -> {na}; (b) {sd.z(0.975) * 3.6:.3f}^2 = {rb:.2f} -> {nb}; '
      f'ratio {rb / ra:.2f}')
assert (round(ra, 2), na) == (22.13, 23) and (round(rb, 2), nb) == (49.79, 50) and round(rb / ra, 2) == 2.25
assert round(sd.z(0.975) * 3.6 / 1.5, 3) == 4.704 and round(sd.z(0.975) * 3.6, 3) == 7.056
sa = n_t_iter(3.6, 1.5, 0.975, na)
sb = n_t_iter(3.6, 1.0, 0.975, nb)
print('P1 t iteration (a):', [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in sa])
print('P1 t iteration (b):', [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in sb])
assert [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in sa] == [(23, 2.0739, 24.77, 25), (25, 2.0639, 24.54, 25)]
assert [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in sb] == [(50, 2.0096, 52.34, 53), (53, 2.0066, 52.19, 53)]
c25 = 24 * 25 * 1.5 ** 2 / (sd.t(0.975, 24) ** 2 * 3.6 ** 2)
print(f'P1: assurance at n = 25: P(chi2_24 <= {c25:.2f}) = {assurance_normal(25, 3.6, 1.5):.3f}')
assert round(c25, 2) == 24.45 and round(assurance_normal(25, 3.6, 1.5), 3) == 0.564
# Problem 2: one-sided bounds for the 14 infants.
se14 = 3.6 / math.sqrt(14)
t13 = sd.t(0.95, 13)
print(f'P2: SE {se14:.4f}, t_(13,0.95) = {t13:.4f}, distance {t13 * se14:.3f}: upper {29.6 + t13 * se14:.2f}, '
      f'lower {29.6 - t13 * se14:.2f}')
assert round(se14, 4) == 0.9621 and round(t13, 4) == 1.7709 and round(t13 * se14, 3) == 1.704
assert (round(29.6 - t13 * se14, 2), round(29.6 + t13 * se14, 2)) == (27.90, 31.30)
t13b = sd.t(0.975, 13)
assert round(t13b, 4) == 2.1604
assert (round(29.6 - t13b * se14, 2), round(29.6 + t13b * se14, 2)) == (27.52, 31.68)
# Problem 3: a one-sided sleep trial, E = 0.5, sigma = 1.23.
r1, n1 = n_z(1.23, 0.5, 0.95)
s1 = n_t_iter(1.23, 0.5, 0.95, n1)
print(f'P3: z formula {r1:.2f} -> {n1}; t iteration', [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in s1])
assert (round(r1, 2), n1) == (16.37, 17)
assert [(a_, round(b_, 4), round(c_, 2), d_) for a_, b_, c_, d_ in s1] == [(17, 1.7459, 18.45, 19), (19, 1.7341, 18.20, 19)]
assert out3['sleep']['nt'] == 26 and out3['sleep']['nt'] - s1[-1][3] == 7
print('reference pass checks passed')
