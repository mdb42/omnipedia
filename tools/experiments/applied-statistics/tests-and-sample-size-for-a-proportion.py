"""Numbers for the MTH 645 article tests-and-sample-size-for-a-proportion.

Part 1: the NIST/SEMATECH e-Handbook example (sec. 7.2.4 and 7.2.4.1) reproduced: 26 defective
  wafers of 200 against p0 = 0.10; z and the one-sided Wilson lower bound.
Part 2: worked test: 60 men aged 18-39 drawn from the NHANES hypertension population (seed 2),
  tested against p0 = 0.224, the national prevalence for ages 18-39 in Ostchega et al. (2020).
  z with the null standard error, with the estimated standard error, with continuity
  correction; exact binomial test; Wilson and Wald intervals; one-sided versions.
Part 3: actual size of the two-sided z test (null SE) and of the exact binomial test at
  p0 = 0.224, alpha = 0.05, for n = 10..200; the same for the Wald-SE test.
Part 4: power at n = 60 against p1 = 0.3175 (the men's prevalence): normal formula, exact
  binomial calculation for the z test and the exact test, and simulation from the 822 men
  (30 seeds x 10,000 samples without replacement).
Part 5: sample size for the test (course formula, NIST 7.2.4.2): p0 = 0.224, p1 = 0.3175,
  80% and 90% power, two-sided and one-sided; exact power at those n and the sawtooth.
Part 6: sample size for estimation: n = z^2 p(1-p)/E^2 for several E and planning values; the
  achieved half-width; the realized chance that the Wald half-width is within E.
Writes data/tests-and-sample-size-for-a-proportion.json for the figure script.

Run: python tools/experiments/applied-statistics/tests-and-sample-size-for-a-proportion.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'tests-and-sample-size-for-a-proportion'
Phi = sd.N01.cdf
z975, z95, z80, z90 = sd.z(0.975), sd.z(0.95), sd.z(0.80), sd.z(0.90)
out = {}

print('=== Part 1: NIST example ===')
zn = pr.z_one_sample(26, 200, 0.10)
print(f'z = (0.13 - 0.10)/sqrt(0.10*0.90/200) = {zn:.4f}; one-sided p = {1 - Phi(zn):.4f}')
lo, _ = pr.wilson(26, 200, conf=0.90)
print(f'one-sided 95% Wilson lower bound = {float(lo):.5f}')
print(f'exact one-sided P(X >= 26 | p = 0.10) = {pr.binom_sf(26, 200, 0.10):.4f}')

print('\n=== Part 2: worked test, 60 men aged 18-39 (seed 2) ===')
B = pr.nhanes_bp_status()
Y = B[(B.age >= 18) & (B.age <= 39)]
men = Y[Y.sex == 1].htn.to_numpy()
P1 = men.mean()
p0 = 0.224
print(f'men aged 18-39: N = {len(men)}, p = {P1:.4f}; p0 = {p0}')
n = 60
g = np.random.default_rng(2)
x = int(g.choice(men, n, replace=False).sum())
ph = x / n
se0 = math.sqrt(p0 * (1 - p0) / n)
seh = math.sqrt(ph * (1 - ph) / n)
zv = (ph - p0) / se0
print(f'x = {x}, p-hat = {ph:.4f}; np0 = {n * p0:.2f}, n(1-p0) = {n * (1 - p0):.2f}')
print(f'SE0 = {se0:.5f}; z = {zv:.4f}; two-sided p = {pr.p_two_sided_z(zv):.4f}; one-sided '
      f'(p > p0) p = {1 - Phi(zv):.4f}')
zw = (ph - p0) / seh
print(f'with estimated SE {seh:.5f}: z = {zw:.4f}, two-sided p = {pr.p_two_sided_z(zw):.4f}')
zc = (abs(x - n * p0) - 0.5) / math.sqrt(n * p0 * (1 - p0))
print(f'continuity-corrected z = {zc:.4f}, two-sided p = {pr.p_two_sided_z(zc):.4f}')
print(f'exact binomial two-sided p = {pr.binom_test_two_sided(x, n, p0):.4f}; one-sided '
      f'P(X >= {x}) = {pr.binom_sf(x, n, p0):.4f}; doubled one-sided = {2 * pr.binom_sf(x, n, p0):.4f}')
for m in ('Wald', 'Wilson', 'Clopper-Pearson'):
    a, b = pr.METHODS[m](x, n)
    print(f'  95% {m}: ({float(a):.4f}, {float(b):.4f})')
# duality: z test rejects exactly when p0 is outside the Wilson interval; check over all x
agree = all((abs(pr.z_one_sample(v, n, p0)) >= z975) == (not (pr.wilson(v, n)[0] <= p0 <= pr.wilson(v, n)[1]))
            for v in range(n + 1))
agreew = all((abs(pr.z_one_sample(v, n, p0)) >= z975) == (not (pr.wald(v, n)[0] <= p0 <= pr.wald(v, n)[1]))
             for v in range(n + 1))
print(f'z test (null SE) rejects iff p0 outside Wilson for every x = 0..60: {agree}; '
      f'iff outside Wald: {agreew}')
rej = [v for v in range(n + 1) if abs(pr.z_one_sample(v, n, p0)) >= z975]
rejx = [v for v in range(n + 1) if pr.binom_test_two_sided(v, n, p0) <= 0.05]
rejw = [v for v in range(1, n) if abs((v / n - p0) / math.sqrt(v / n * (1 - v / n) / n)) >= z975]
print(f'rejection region z test: x <= {max(v for v in rej if v < n * p0)} or x >= '
      f'{min(v for v in rej if v > n * p0)}; exact test: x <= {max(v for v in rejx if v < n * p0)} '
      f'or x >= {min(v for v in rejx if v > n * p0)}; Wald-SE test (1..59): x <= '
      f'{max(v for v in rejw if v < n * p0)} or x >= {min(v for v in rejw if v > n * p0)}')

print('\n=== Part 3: actual size at p0 = 0.224 ===')


def size_power(n, p0, ptrue, test):
    xs = np.arange(n + 1)
    pmf = pr.binom_pmf(n, ptrue)
    if test == 'z':
        r = np.abs((xs / n - p0) / math.sqrt(p0 * (1 - p0) / n)) >= z975
    elif test == 'exact':
        pm0 = pr.binom_pmf(n, p0)
        r = np.array([pm0[pm0 <= pm0[v] * (1 + 1e-7)].sum() <= 0.05 for v in xs])
    else:  # Wald SE
        ph_ = xs / n
        with np.errstate(divide='ignore', invalid='ignore'):
            zz = (ph_ - p0) / np.sqrt(ph_ * (1 - ph_) / n)
        r = np.where(np.isfinite(zz), np.abs(zz) >= z975, True)
    return float(pmf[r].sum())


ns = list(range(10, 201))
sizes = {t: [size_power(nn, p0, p0, t) for nn in ns] for t in ('z', 'exact', 'wald')}
for t, v in sizes.items():
    v = np.array(v)
    print(f'{t:6s} size: min {v.min():.4f}, max {v.max():.4f} (n = {ns[int(v.argmax())]}), mean '
          f'{v.mean():.4f}, share of n above 0.05: {np.mean(v > 0.05):.3f}, above 0.06: {np.mean(v > 0.06):.3f}')
for nn in (20, 60, 100, 200):
    print(f'  n = {nn}: z {sizes["z"][nn - 10]:.4f}, exact {sizes["exact"][nn - 10]:.4f}, '
          f'Wald-SE {sizes["wald"][nn - 10]:.4f}')
out['size'] = dict(n=ns, **sizes)

print('\n=== Part 4: power at n = 60 against p1 = men\'s prevalence ===')


def normal_power(n, p0, p1, za):
    return Phi((abs(p1 - p0) * math.sqrt(n) - za * math.sqrt(p0 * (1 - p0))) / math.sqrt(p1 * (1 - p1)))


print(f'normal-approximation power (two-sided 0.05): {normal_power(60, p0, P1, z975):.4f}')
print(f'exact power, z test: {size_power(60, p0, P1, "z"):.4f}; exact test: {size_power(60, p0, P1, "exact"):.4f}')
lo_c = max(v for v in rej if v < n * p0)
hi_c = min(v for v in rej if v > n * p0)
pw = []
for seed in range(30):
    gg = np.random.default_rng(seed)
    xs = np.array([int(gg.choice(men, 60, replace=False).sum()) for _ in range(10_000)])
    pw.append(np.mean((xs <= lo_c) | (xs >= hi_c)))
md, q1, q3 = sd.median_iqr(pw)
print(f'simulated from the {len(men)} men: median {md:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Part 5: sample size for the test ===')


def n_formula(p0, p1, za, zb):
    return ((za * math.sqrt(p0 * (1 - p0)) + zb * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2


res = {}
for label, za in (('two-sided', z975), ('one-sided', z95)):
    for pwr, zb in ((0.80, z80), (0.90, z90)):
        raw = n_formula(p0, P1, za, zb)
        nn = math.ceil(raw)
        print(f'{label}, power {pwr}: n = {raw:.2f} -> {nn}; normal power at n {normal_power(nn, p0, P1, za):.4f}')
        res[(label, pwr)] = nn
nn = res[('two-sided', 0.80)]
ns2 = list(range(100, 261))
pz = [size_power(m, p0, P1, 'z') for m in ns2]
px = [size_power(m, p0, P1, 'exact') for m in ns2]
print(f'exact power of the z test at n = {nn}: {pz[nn - 100]:.4f}; exact test: {px[nn - 100]:.4f}')
first = next(m for m, v in zip(ns2, pz) if v >= 0.8)
stable = next(m for i, m in enumerate(ns2) if all(v >= 0.8 for v in pz[i:]))
print(f'z test: first n with exact power >= 0.80: {first}; from which all n up to 260 have >= 0.80: {stable}')
firstx = next(m for m, v in zip(ns2, px) if v >= 0.8)
stablex = next(m for i, m in enumerate(ns2) if all(v >= 0.8 for v in px[i:]))
print(f'exact test: first n with power >= 0.80: {firstx}; stable from {stablex}')
for m in range(nn - 4, nn + 5):
    print(f'  n = {m}: z test {pz[m - 100]:.4f}, exact test {px[m - 100]:.4f}')
out['power'] = dict(n=ns2, z=pz, exact=px, nform=nn)
print(f'NIST/Fleiss continuity correction N + 1/delta: {n_formula(p0, P1, z975, z80) + 1 / (P1 - p0):.2f}')

g = np.random.default_rng(2)
x2 = int(g.choice(men, nn, replace=False).sum())
z2 = pr.z_one_sample(x2, nn, p0)
a, b = pr.wilson(x2, nn)
print(f'the planned study: {nn} men aged 18-39 (seed 2): x = {x2}, p-hat = {x2 / nn:.4f}, z = {z2:.4f}, '
      f'two-sided p = {pr.p_two_sided_z(z2):.5f}, exact p = {pr.binom_test_two_sided(x2, nn, p0):.5f}, '
      f'Wilson ({float(a):.4f}, {float(b):.4f})')
pwf = []
for seed in range(30):
    gg = np.random.default_rng(seed)
    pwf.append(np.mean([abs(pr.z_one_sample(int(gg.choice(men, nn, replace=False).sum()), nn, p0)) >= z975
                        for _ in range(10_000)]))
md, q1, q3 = sd.median_iqr(pwf)
print(f'simulated power at n = {nn} from the {len(men)} men: median {md:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Part 6: sample size for estimation ===')
for E, pp in ((0.05, 0.5), (0.03, 0.5), (0.05, 0.23), (0.03, 0.23), (0.02, 0.23), (0.01, 0.5)):
    raw = z975 ** 2 * pp * (1 - pp) / E ** 2
    print(f'E = {E}, planning p = {pp}: n = {raw:.2f} -> {math.ceil(raw)}')
raw = 1.96 ** 2 * 0.2 * 0.8 / 0.03 ** 2
print(f'with z = 1.96, p = 0.20, E = 0.03: {raw:.4f}')
# chance that the realized Wald half-width is at most E when planning with the true p
for E, pp in ((0.05, P1), (0.05, 0.5)):
    nn = math.ceil(z975 ** 2 * pp * (1 - pp) / E ** 2)
    xs = np.arange(nn + 1)
    hw = z975 * np.sqrt(xs / nn * (1 - xs / nn) / nn)
    pmf = pr.binom_pmf(nn, P1)
    print(f'plan E = {E} with p = {pp:.4f}: n = {nn}; if true p = {P1:.4f}, P(Wald half-width <= E) '
          f'= {pmf[hw <= E].sum():.4f}; expected half-width {np.sum(pmf * hw):.4f}')

sd.save(SLUG, out)
