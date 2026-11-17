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
print('\n== Reference pass (Nov 2026)')
rp_K = sd.z(0.975) + sd.z(0.8)
# Worked problem 1: men and women (planning values from the two-sample article's population table).
rp_s1, rp_s2, rp_delta = 18.37, 21.60, 2.04
rp_raw = (rp_K / rp_delta) ** 2 * (rp_s1 ** 2 + rp_s2 ** 2)
print(f'men/women: (z sum)^2 = {rp_K ** 2:.4f}; ((z)/2.04)^2 = {(rp_K / rp_delta) ** 2:.4f}; s1^2 + s2^2 = '
      f'{rp_s1 ** 2:.2f} + {rp_s2 ** 2:.2f} = {rp_s1 ** 2 + rp_s2 ** 2:.2f}; n = {rp_raw:.2f} -> {math.ceil(rp_raw)} per group')
rp_n = math.ceil(rp_raw)
rp_zp = sd.N01.cdf(rp_delta / math.sqrt((rp_s1 ** 2 + rp_s2 ** 2) / rp_n) - sd.z(0.975))
print(f'   z power at {rp_n} per group: {rp_zp:.4f}')
assert rp_zp >= 0.8
# with 20 per group, as in the two-sample article's worked sample
rp_lam20 = rp_delta / math.sqrt((rp_s1 ** 2 + rp_s2 ** 2) / 20)
print(f'   at 20 per group: lambda = {rp_lam20:.4f}, z power = '
      f'{sd.N01.cdf(rp_lam20 - sd.z(0.975)) + sd.N01.cdf(-rp_lam20 - sd.z(0.975)):.4f}')

# Worked problem 2: the optimal allocation for the same comparison.
rp_V = (rp_delta / rp_K) ** 2
rp_tot = (rp_s1 + rp_s2) ** 2 / rp_V
rp_o1, rp_o2 = rp_s1 * (rp_s1 + rp_s2) / rp_V, rp_s2 * (rp_s1 + rp_s2) / rp_V
print(f'   V = {rp_V:.5f}; optimal n_men = {rp_o1:.2f}, n_women = {rp_o2:.2f}, total {rp_tot:.2f}; '
      f'rounded {math.ceil(rp_o1)} + {math.ceil(rp_o2)} = {math.ceil(rp_o1) + math.ceil(rp_o2)}; equal total {2 * rp_raw:.2f} '
      f'({2 * rp_n}); ratio {2 * (rp_s1 ** 2 + rp_s2 ** 2) / (rp_s1 + rp_s2) ** 2:.4f}; '
      f'n1/n2 = {rp_s1 / rp_s2:.4f}')
rp_chk = rp_s1 ** 2 / math.ceil(rp_o1) + rp_s2 ** 2 / math.ceil(rp_o2)
print(f'   variance of the difference at the rounded optimum {rp_chk:.5f} <= V {rp_V:.5f}')

# Worked problem 3: a 3:1 allocation for the trial in older adults (sigma = 21.024, delta = 5).
rp_sig = s_old
rp_m = 2 * (rp_K * rp_sig / 5.0) ** 2
rp_small = rp_m * (1 + 3) / (2 * 3)
rp_ns = math.ceil(rp_small)
rp_pw = sd.two_sample_t_power(5.0 / rp_sig, 3 * rp_ns, rp_ns, 0.05)
rp_ex = next(k for k in range(rp_ns - 10, rp_ns + 20) if sd.two_sample_t_power(5.0 / rp_sig, 3 * k, k, 0.05) >= 0.8)
print(f'3:1: balanced m = {rp_m:.2f}; smaller arm {rp_small:.2f} -> {rp_ns}, larger {3 * rp_ns}, total {4 * rp_ns}; '
      f'exact t power at that size {rp_pw:.4f}; smallest smaller arm with power 0.80: {rp_ex} '
      f'(power {sd.two_sample_t_power(5.0 / rp_sig, 3 * rp_ex, rp_ex, 0.05):.4f}, total {4 * rp_ex}); '
      f'inflation (1+3)^2/(4x3) = {16 / 12:.4f}; total / 558 = {4 * rp_ex / 558:.3f}')

# Worked problem 4: a paired design on the NHANES repeated readings (values from the paired article).
rp_sd_d, rp_dl, rp_sa, rp_sb, rp_rho = 5.629, 0.786, 19.65, 19.35, 0.9584
rp_pairs = (rp_K * rp_sd_d / rp_dl) ** 2
rp_par = (rp_K / rp_dl) ** 2 * (rp_sa ** 2 + rp_sb ** 2)
print(f'NHANES readings: pairs = ({rp_K:.4f} x 5.629/0.786)^2 = {rp_pairs:.2f} -> {math.ceil(rp_pairs)}; exact t power at '
      f'{math.ceil(rp_pairs)} pairs {sd.t_test_power(rp_dl / rp_sd_d, math.ceil(rp_pairs), 0.05):.4f}, at 400 '
      f'{sd.t_test_power(rp_dl / rp_sd_d, 400, 0.05):.4f}; exact smallest '
      f'{next(k for k in range(380, 430) if sd.t_test_power(rp_dl / rp_sd_d, k, 0.05) >= 0.8)}')
print(f'   parallel: s^2 sum {rp_sa ** 2 + rp_sb ** 2:.2f}; n = {rp_par:.1f} -> {math.ceil(rp_par)} per group, '
      f'{2 * math.ceil(rp_par)} in all; pairs/per group = {rp_pairs / rp_par:.4f}; sigma_d^2/(s1^2+s2^2) = '
      f'{rp_sd_d ** 2 / (rp_sa ** 2 + rp_sb ** 2):.4f}; 1 - rho = {1 - rp_rho:.4f}; '
      f'identity sd_d^2 = {rp_sa ** 2 + rp_sb ** 2 - 2 * rp_rho * rp_sa * rp_sb:.3f} vs {rp_sd_d ** 2:.3f}; '
      f'subjects ratio {2 * math.ceil(rp_par) / math.ceil(rp_pairs):.1f}')

# The sleep comparison of the paired-designs section: why 50/456 is not exactly (1 - r)/2.
rp_x1 = np.array([a for _, a, _ in sd.SLEEP])
rp_x2 = np.array([b for _, _, b in sd.SLEEP])
rp_q1, rp_q2 = rp_x1.var(ddof=1), rp_x2.var(ddof=1)
rp_r = np.corrcoef(rp_x1, rp_x2)[0, 1]
rp_sdd2 = sd.sleep_differences().var(ddof=1)
rp_zc = (rp_K / 0.5) ** 2 * rp_sdd2
rp_zp2 = (rp_K / 0.5) ** 2 * (rp_q1 + rp_q2)
print(f'sleep: z pairs {rp_zc:.2f}, z per group {rp_zp2:.2f}, ratio {rp_zc / rp_zp2:.4f} = s_d^2/(s1^2+s2^2) = '
      f'{rp_sdd2 / (rp_q1 + rp_q2):.4f}; 1 - r = {1 - rp_r:.4f}; half: {rp_zc / rp_zp2 / 2:.4f} vs {(1 - rp_r) / 2:.4f}; '
      f'exact 50/456 = {50 / 456:.4f}; 2 sqrt(q1 q2)/(q1+q2) = {2 * math.sqrt(rp_q1 * rp_q2) / (rp_q1 + rp_q2):.4f}')

# ---- assertions for every number the reference pass added to the article ----
rp_Phi = sd.N01.cdf
assert abs(rp_Phi(-2 * sd.z(0.975)) - 0.00004) < 5e-6                      # wrong-direction term at lambda = z
assert abs(s_old / (s_old + s_young) - 0.62) < 0.005 and abs(s_old - 21.024) < 5e-4 and abs(s_old + s_young - 33.873) < 5e-4
# problem 1
assert abs(rp_K - 2.8016) < 5e-5 and abs((rp_K / 2.04) ** 2 - 1.8860) < 5e-5
assert abs(18.37 ** 2 - 337.46) < 0.005 and abs(21.60 ** 2 - 466.56) < 0.005 and abs(rp_raw - 1516.40) < 0.005
assert rp_n == 1517 and 2 * rp_n == 3034
rp_se20 = math.sqrt(804.02 / 20)
assert abs(rp_se20 - 6.340) < 5e-4 and abs(rp_lam20 - 0.3217) < 5e-5
assert abs(rp_Phi(rp_lam20 - sd.z(0.975)) - 0.0507) < 5e-5 and abs(rp_Phi(-rp_lam20 - sd.z(0.975)) - 0.0113) < 5e-5
assert abs(rp_Phi(rp_lam20 - sd.z(0.975)) + rp_Phi(-rp_lam20 - sd.z(0.975)) - 0.062) < 5e-4
assert abs(sd.z(0.975) - rp_lam20 - 1.6383) < 1e-4 and abs(sd.z(0.975) + rp_lam20 - 2.2817) < 1e-4   # 1.9600 -/+ 0.3217
# problem 2
assert abs(rp_V - 0.53022) < 5e-6 and abs(rp_s1 / rp_s2 - 0.8505) < 5e-5 and abs(rp_s1 + rp_s2 - 39.97) < 1e-9
assert abs(rp_o1 - 1384.81) < 0.005 and abs(rp_o2 - 1628.30) < 0.005 and abs(rp_tot - 3013.11) < 0.005
assert math.ceil(rp_o1) == 1385 and math.ceil(rp_o2) == 1629 and 2 * rp_n - math.ceil(rp_o1) - math.ceil(rp_o2) == 20
assert abs(rp_chk - 0.53006) < 5e-6 and rp_chk < rp_V and abs(2 * rp_raw - 3032.79) < 0.005
assert abs(2 * (rp_s1 ** 2 + rp_s2 ** 2) / (rp_s1 + rp_s2) ** 2 - 1.0065) < 5e-5
assert abs((2 * rp_n - math.ceil(rp_o1) - math.ceil(rp_o2)) / (2 * rp_n) - 0.007) < 5e-4
rp_men, rp_women = A[A.sex == 1].sbp.to_numpy(), A[A.sex == 2].sbp.to_numpy()   # the planning values come from the data
assert abs(rp_men.std() - rp_s1) < 0.005 and abs(rp_women.std() - rp_s2) < 0.005
assert abs(rp_men.mean() - rp_women.mean() - rp_delta) < 0.005 and abs(rp_women.std() / rp_men.std() - 1.18) < 0.005
# problem 3
assert abs(rp_m - 277.54) < 0.005 and abs(rp_small - 185.03) < 0.005 and rp_ns == 186 and rp_ex == 186
assert abs(rp_pw - 0.8010) < 5e-5 and sd.two_sample_t_power(5.0 / rp_sig, 3 * 185, 185, 0.05) < 0.8
assert 4 * rp_ex == 744 and 3 * rp_ex == 558 and abs(4 * rp_ex / (2 * 279) - 1.333) < 5e-4 and 3 * rp_ex + rp_ex - 2 == 742
assert sd.two_sample_t_power(5.0 / rp_sig, 279, 279, 0.05) >= 0.8 > sd.two_sample_t_power(5.0 / rp_sig, 278, 278, 0.05)
# problem 4
assert abs(rp_K * rp_sd_d / rp_dl - 20.064) < 5e-4 and abs(rp_pairs - 402.55) < 0.005
rp_p403 = sd.t_test_power(rp_dl / rp_sd_d, 403, 0.05)
assert abs(rp_p403 - 0.7986) < 5e-5 and sd.t_test_power(rp_dl / rp_sd_d, 404, 0.05) < 0.8
assert sd.t_test_power(rp_dl / rp_sd_d, 405, 0.05) >= 0.8
assert abs((rp_K / rp_dl) ** 2 - 12.7046) < 5e-5 and abs(rp_sa ** 2 + rp_sb ** 2 - 760.55) < 0.005
assert abs(rp_par - 9662.5) < 0.05 and math.ceil(rp_par) == 9663 and 2 * math.ceil(rp_par) == 19326
assert abs(rp_pairs / rp_par - 0.0417) < 5e-5 and abs(rp_sd_d ** 2 - 31.686) < 5e-4
assert abs(rp_pairs / rp_par - rp_sd_d ** 2 / (rp_sa ** 2 + rp_sb ** 2)) < 1e-12 and abs(2 * math.ceil(rp_par) / math.ceil(rp_pairs) - 48.0) < 0.05
# the sleep comparison
assert abs(rp_zc - 47.50) < 0.005 and abs(rp_zp2 - 226.35) < 0.005 and abs(rp_zc / rp_zp2 - 0.210) < 5e-4
assert abs(1 - rp_r - 0.205) < 5e-4 and abs(50 / 456 - 0.110) < 5e-4

# Review (Nov 2026): the planning values of worked problem 4 recomputed from the NHANES pairs.
rp_P = A.dropna(subset=['sbp1', 'sbp3'])
rp_r1, rp_r3 = rp_P.sbp1.to_numpy(), rp_P.sbp3.to_numpy()
rp_rho_d = float(np.corrcoef(rp_r1, rp_r3)[0, 1])
print(f'NHANES pairs: SD of differences {(rp_r1 - rp_r3).std():.3f}, mean {(rp_r1 - rp_r3).mean():.3f}, SDs {rp_r1.std():.2f}, '
      f'{rp_r3.std():.2f}, 1 - rho = {1 - rp_rho_d:.4f}')
assert abs((rp_r1 - rp_r3).std() - rp_sd_d) < 5e-4 and abs((rp_r1 - rp_r3).mean() - rp_dl) < 5e-4
assert abs(rp_r1.std() - rp_sa) < 0.005 and abs(rp_r3.std() - rp_sb) < 0.005
assert abs(rp_rho_d - rp_rho) < 5e-5 and abs(1 - rp_rho_d - 0.0416) < 5e-5
# the parallel sleep trial: (z sum / 0.5)^2 x 2 s_p^2, with s_p^2 = 3.6048
rp_sp2 = (rp_q1 + rp_q2) / 2
print(f'sleep parallel trial: ({rp_K:.4f}/0.5)^2 = {(rp_K / 0.5) ** 2:.3f}, 2 s_p^2 = {2 * rp_sp2:.4f}, product {(rp_K / 0.5) ** 2 * 2 * rp_sp2:.2f}')
assert abs(rp_sp2 - 3.6048) < 5e-5 and abs(math.sqrt(rp_sp2) - 1.899) < 5e-4 and abs((rp_K / 0.5) ** 2 - 31.396) < 5e-4
assert abs(2 * rp_sp2 - 7.2096) < 1e-4 and abs((rp_K / 0.5) ** 2 * 2 * rp_sp2 - 226.35) < 0.005
print('reference pass: all assertions passed')
