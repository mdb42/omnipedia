"""Numbers for the MTH 645 article sample-size-for-comparing-two-means.

Part 1: a two-arm trial in adults aged 60+ (NHANES 2017-2018, SD 21.024 mm Hg) to detect a
  5 mm Hg difference: the z formula per group (the formula sheet's), the exact smallest n by
  the noncentral t with 2n - 2 df, a t iteration, and simulation from the NHANES population
  (one arm shifted by 5 mm Hg); comparison with the one-sample design of the previous unit.
Part 2: a table of n per group by standardized difference and power, z formula and exact.
Part 3: unequal standard deviations (18-39: 12.85, 60+: 21.02): equal allocation by the sheet's
  formula, the optimal allocation n1/n2 = sigma1/sigma2, and Welch power by simulation from
  the NHANES age groups shifted to differ by 5 mm Hg.
Part 4: unequal allocation k:1 with equal SDs: the inflation (1 + k)^2 / (4k) and exact checks.
Part 5: paired against parallel designs: Student's sleep data (crossover) against a parallel
  trial with the same per-drug SD; the general ratio 1 - rho.
Part 6: what moves the answer.
Part 7: curves for the figures.
Simulations: 30 seeds x 10,000 samples, median and IQR.
Writes data/sample-size-for-comparing-two-means.json for the figure script.

Run: python tools/experiments/applied-statistics/sample-size-for-comparing-two-means.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'sample-size-for-comparing-two-means'
SEEDS = range(30)
REPS = 10_000
out = {}

A = sd.nhanes_adults()
old = A[A.age >= 60].sbp.to_numpy()
young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
s_old, s_young = old.std(), young.std()
print(f'aged 60+: N {len(old)}, mean {old.mean():.2f}, SD {s_old:.3f}; aged 18-39: N {len(young)}, '
      f'mean {young.mean():.2f}, SD {s_young:.3f}')


def n_z_two(delta, s1, s2, alpha=0.05, power=0.8, sided=2):
    za = sd.z(1 - alpha / 2) if sided == 2 else sd.z(1 - alpha)
    raw = ((za + sd.z(power)) / delta) ** 2 * (s1 ** 2 + s2 ** 2)
    return raw, math.ceil(raw)


def n_exact_two(ds, alpha=0.05, power=0.8, sided=2, start=2):
    k = start
    while sd.two_sample_t_power(ds, k, k, alpha, sided) < power:
        k += 1
    return k


def welch_crit(nu):
    return np.interp(nu, _G, _C)


_G = np.concatenate([np.arange(2.0, 30.0, 0.02), np.arange(30.0, 200.0, 0.25), np.arange(200.0, 4001.0, 5.0)])
_C = np.array([sd.t(0.975, v) for v in _G])


def sim_power(pop_a, pop_b, n1, n2, shift, seed0, test='pooled'):
    res = []
    for seed in SEEDS:
        r = np.random.default_rng(seed0 + seed)
        xa = r.choice(pop_a, (REPS, n1)) + shift
        xb = r.choice(pop_b, (REPS, n2))
        s1s, s2s = xa.var(axis=1, ddof=1), xb.var(axis=1, ddof=1)
        dm = xa.mean(axis=1) - xb.mean(axis=1)
        if test == 'pooled':
            sp2 = ((n1 - 1) * s1s + (n2 - 1) * s2s) / (n1 + n2 - 2)
            res.append(np.mean(np.abs(dm / np.sqrt(sp2 * (1 / n1 + 1 / n2))) > sd.t(0.975, n1 + n2 - 2)))
        else:
            va, vb = s1s / n1, s2s / n2
            nu = (va + vb) ** 2 / (va ** 2 / (n1 - 1) + vb ** 2 / (n2 - 1))
            res.append(np.mean(np.abs(dm / np.sqrt(va + vb)) > welch_crit(nu)))
    return sd.median_iqr(res)


print('\n=== Part 1: two-arm trial in adults aged 60+, delta 5 mm Hg ===')
ds = 5.0 / s_old
for pw in (0.8, 0.9):
    raw, nz = n_z_two(5.0, s_old, s_old, power=pw)
    one_raw = ((sd.z(0.975) + sd.z(pw)) / ds) ** 2
    ne = n_exact_two(ds, power=pw, start=nz - 5)
    print(f'power {pw}: z formula per group ((1.9600 + {sd.z(pw):.4f}) / 5)^2 x 2 x {s_old:.3f}^2 = {raw:.2f} -> {nz} '
          f'per group, {2 * nz} total; one-sample z formula {one_raw:.2f}; ratio {raw / one_raw:.3f}')
    print(f'   t power at z n: {sd.two_sample_t_power(ds, nz, nz, 0.05):.4f}; exact smallest n per group {ne} '
          f'(power {sd.two_sample_t_power(ds, ne, ne, 0.05):.4f}; at {ne - 1}: '
          f'{sd.two_sample_t_power(ds, ne - 1, ne - 1, 0.05):.4f})')
    # t iteration with 2n - 2 df
    k = nz
    for _ in range(10):
        df = 2 * k - 2
        rawt = ((sd.t(0.975, df) + sd.t(pw, df)) / 5.0) ** 2 * 2 * s_old ** 2
        print(f'   t iteration: n = {k}: t_(df {df}, .975) = {sd.t(0.975, df):.4f}, t_(.{int(pw * 100)}) = '
              f'{sd.t(pw, df):.4f} -> {rawt:.2f} -> {math.ceil(rawt)}')
        if math.ceil(rawt) == k:
            break
        k = math.ceil(rawt)
    if pw == 0.8:
        n80 = ne
m, q1, q3 = sim_power(old, old, n80, n80, 5.0, 7000)
print(f'simulated pooled-t power, two samples of {n80} from the 60+ population, one shifted by +5: '
      f'{m:.4f} (IQR {q1:.4f}-{q3:.4f})')
m, q1, q3 = sim_power(old, old, 139, 139, 5.0, 7100)
print(f'   with 139 per group (the one-sample n): {m:.4f} (IQR {q1:.4f}-{q3:.4f}); '
      f'theory {sd.two_sample_t_power(ds, 139, 139, 0.05):.4f}')

print('\n=== Part 2: table, n per group, two-sided alpha 0.05 ===')
table = []
for d_ in (0.2, 0.25, 0.5, 0.75, 1.0):
    row = [d_]
    for pw in (0.8, 0.9):
        raw, nz = n_z_two(d_, 1, 1, power=pw)
        ne = n_exact_two(d_, power=pw, start=max(2, nz - 3))
        row += [nz, ne]
        print(f'  delta/sigma {d_}: power {pw}: z {raw:.2f} -> {nz}; exact {ne}')
    table.append(row)
print(f'  2 (z_.975 + z_.80)^2 = {2 * (sd.z(0.975) + sd.z(0.8)) ** 2:.4f}; '
      f'2 (z_.975 + z_.90)^2 = {2 * (sd.z(0.975) + sd.z(0.9)) ** 2:.4f}')
out['table'] = table

print('\n=== Part 3: unequal SDs (18-39 and 60+), delta 5 ===')
raw, nz = n_z_two(5.0, s_old, s_young)
print(f'sheet formula, equal allocation: ((1.9600 + 0.8416)/5)^2 x ({s_old:.3f}^2 + {s_young:.3f}^2) = {raw:.2f} '
      f'-> {nz} per group, {2 * nz} total')
K = ((sd.z(0.975) + sd.z(0.8)) / 5.0) ** 2
tot = K * (s_old + s_young) ** 2
n_o, n_y = K * s_old * (s_old + s_young), K * s_young * (s_old + s_young)
print(f'optimal allocation n1/n2 = {s_old / s_young:.3f}: n(60+) = {n_o:.2f}, n(18-39) = {n_y:.2f}, total {tot:.2f}; '
      f'rounded up {math.ceil(n_o)} + {math.ceil(n_y)} = {math.ceil(n_o) + math.ceil(n_y)}')
print(f'equal / optimal total = {2 * raw / tot:.4f}; formula 2(s1^2+s2^2)/(s1+s2)^2 = '
      f'{2 * (s_old ** 2 + s_young ** 2) / (s_old + s_young) ** 2:.4f}')
no_, ny_ = math.ceil(n_o), math.ceil(n_y)
for (n1, n2, lab, sd0) in ((nz, nz, 'equal', 7200), (no_, ny_, 'optimal', 7300)):
    m, q1, q3 = sim_power(old, young, n1, n2, 5.0 - (old.mean() - young.mean()), sd0, test='welch')
    zp = sd.N01.cdf(5.0 / math.sqrt(s_old ** 2 / n1 + s_young ** 2 / n2) - sd.z(0.975))
    print(f'{lab}: n = ({n1}, {n2}), total {n1 + n2}: z power {zp:.4f}; simulated Welch power from NHANES '
          f'(60+ shifted to 5 above 18-39) {m:.4f} (IQR {q1:.4f}-{q3:.4f})')

print('\n=== Part 4: unequal allocation k:1, equal SDs ===')
alloc = []
for k in (1, 1.5, 2, 3, 4, 9):
    infl = (1 + k) ** 2 / (4 * k)
    alloc.append((k, infl))
    print(f'k = {k}: total inflation (1+k)^2/(4k) = {infl:.4f}')
# exact check for the 60+ trial at 2:1
nsm = math.ceil(n80 * 0.75)
for n2 in range(nsm - 20, nsm + 40):
    if sd.two_sample_t_power(ds, 2 * n2, n2, 0.05) >= 0.8:
        break
zraw = ((sd.z(0.975) + sd.z(0.8)) / 5.0) ** 2 * s_old ** 2 * (1 + 1 / 2)
print(f'2:1 for the 60+ trial: z formula smaller arm {zraw:.2f}; exact smallest smaller arm {n2} '
      f'(larger {2 * n2}, total {3 * n2}; power {sd.two_sample_t_power(ds, 2 * n2, n2, 0.05):.4f}); '
      f'vs 1:1 total {2 * n80}; ratio {3 * n2 / (2 * n80):.3f}')
out['alloc'] = dict(k=np.linspace(1, 6, 51).tolist(), infl=[(1 + k) ** 2 / (4 * k) for k in np.linspace(1, 6, 51)])

print('\n=== Part 5: paired against parallel designs (sleep) ===')
x1 = np.array([a for _, a, _ in sd.SLEEP])
x2 = np.array([b for _, _, b in sd.SLEEP])
s1, s2 = x1.std(ddof=1), x2.std(ddof=1)
sp = math.sqrt((s1 ** 2 + s2 ** 2) / 2)
r = np.corrcoef(x1, x2)[0, 1]
sdd = sd.sleep_differences().std(ddof=1)
print(f'per-drug SDs {s1:.4f}, {s2:.4f}; pooled s_p = {sp:.4f}; r = {r:.4f}; s_d = {sdd:.4f}; '
      f's_d^2 / (2 s_p^2) = {sdd ** 2 / (2 * sp ** 2):.4f} (1 - r would be {1 - r:.4f})')
raw_p, nz_p = n_z_two(0.5, sp, sp)
ne_p = n_exact_two(0.5 / sp, start=nz_p - 5)
raw_c = ((sd.z(0.975) + sd.z(0.8)) * sdd / 0.5) ** 2
print(f'parallel trial, delta 0.5 h, sigma {sp:.3f}: z {raw_p:.2f} -> {nz_p} per group ({2 * nz_p} patients); '
      f'exact {ne_p} per group ({2 * ne_p} patients)')
print(f'crossover (paired), sigma_d {sdd:.3f}: z {raw_c:.2f} -> {math.ceil(raw_c)} patients; exact 50 '
      f'(from power-and-sample-size-for-a-mean); check power at 50: '
      f'{sd.t_test_power(0.5 / sdd, 50, 0.05):.4f}, at 49: {sd.t_test_power(0.5 / sdd, 49, 0.05):.4f}')
print(f'patients ratio parallel/crossover (exact): {2 * ne_p / 50:.2f}')
for rho in (0.0, 0.3, 0.5, 0.8, 0.9):
    print(f'  rho {rho}: pairs needed / total parallel patients = (1 - rho)/2 = {(1 - rho) / 2:.3f}')

print('\n=== Part 6: what moves the answer (60+ trial, baseline exact n per group) ===')
base = n80
print(f'baseline n = {base} per group: power {sd.two_sample_t_power(ds, base, base, 0.05):.4f}')
print(f'one-sided 0.05: power {sd.two_sample_t_power(ds, base, base, 0.05, 1):.4f}; n for 80% '
      f'{n_exact_two(ds, sided=1, start=150)}')
print(f'alpha 0.01: power {sd.two_sample_t_power(ds, base, base, 0.01):.4f}; n for 80% '
      f'{n_exact_two(ds, alpha=0.01, start=300)}')
for f_ in (1.10, 1.25):
    print(f'true SD {f_:.2f} x planned: power {sd.two_sample_t_power(ds / f_, base, base, 0.05):.4f}')
print(f'delta 2.5: power {sd.two_sample_t_power(ds / 2, base, base, 0.05):.4f}; n for 80% '
      f'{n_exact_two(ds / 2, start=1050)}')
print(f'15% dropout: recruit {base}/(0.85) = {base / 0.85:.2f} per group')

print('\n=== Part 7: curves ===')
ns = list(range(10, 601, 5))
out['curves'] = dict(ns=ns,
                     one=[sd.t_test_power(ds, k, 0.05) for k in ns],
                     two=[sd.two_sample_t_power(ds, k, k, 0.05) for k in ns])
first_two = next(k for k in range(2, 1000) if sd.two_sample_t_power(ds, k, k, 0.05) >= 0.8)
first_one = next(k for k in range(2, 1000) if sd.t_test_power(ds, k, 0.05) >= 0.8)
print(f'80% reached: one-sample n = {first_one}, two-sample n per group = {first_two}')
out['n80'] = dict(one=first_one, two=first_two)
sd.save(SLUG, out)
