"""Numbers for the MTH 645 article comparing-two-proportions.

Part 1: populations: men and women aged 18-39 in the NHANES hypertension population, and men and
  women of all ages; the true differences, relative risks and odds ratios.
Part 2: worked comparison: 80 men and 80 women aged 18-39 (seed 4): proportions, pooled
  proportion, pooled and unpooled standard errors, z, p-values, 95% interval for the difference;
  the 2 x 2 table, expected counts, Pearson's chi-square, z^2, Yates' corrected chi-square,
  Fisher's exact test; relative risk and odds ratio.
Part 3: exact size (double binomial sum) of the pooled z test and of the unpooled-SE test at
  p1 = p2 = the prevalence at ages 18-39 (0.2294) for n = 20, 40, 80 per group; exact coverage of the Wald interval for the
  difference at the true proportions for the same n.
Part 4: sample size per group for 80% and 90% power: the pooled formula and the unpooled
  formula; exact power of the pooled test at each; simulation from the finite populations
  (30 seeds x 10,000); and the all-ages comparison of men and women.
Writes data/comparing-two-proportions.json for the figure script.

Run: python tools/experiments/applied-statistics/comparing-two-proportions.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'comparing-two-proportions'
Phi = sd.N01.cdf
z975, z80, z90 = sd.z(0.975), sd.z(0.80), sd.z(0.90)
out = {}

print('=== Part 1: populations ===')
B = pr.nhanes_bp_status()
Y = B[(B.age >= 18) & (B.age <= 39)]
men = Y[Y.sex == 1].htn.to_numpy()
women = Y[Y.sex == 2].htn.to_numpy()
P1, P2 = men.mean(), women.mean()
P0 = round(float(Y.htn.mean()), 4)   # both sexes, ages 18-39
print(f'men 18-39: N = {len(men)}, p1 = {P1:.4f}; women 18-39: N = {len(women)}, p2 = {P2:.4f}')
print(f'difference {P1 - P2:.4f}; RR {P1 / P2:.3f}; OR {P1 / (1 - P1) / (P2 / (1 - P2)):.3f}')
am = B[B.sex == 1].htn.mean()
aw = B[B.sex == 2].htn.mean()
print(f'all ages: men {am:.4f}, women {aw:.4f}, difference {am - aw:.4f}')

print('\n=== Part 2: worked comparison, 80 + 80 (seed 4) ===')
n1 = n2 = 80
g = np.random.default_rng(4)
x1 = int(g.choice(men, n1, replace=False).sum())
x2 = int(g.choice(women, n2, replace=False).sum())
p1, p2 = x1 / n1, x2 / n2
zv, pp, se0 = pr.pooled_z(x1, n1, x2, n2)
print(f'x1 = {x1}, p1-hat = {p1:.4f}; x2 = {x2}, p2-hat = {p2:.4f}; difference {p1 - p2:.4f}')
print(f'pooled p = {pp:.4f}; pooled SE = {se0:.5f}; z = {zv:.4f}; two-sided p = {pr.p_two_sided_z(zv):.5f}')
seu = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
print(f'unpooled SE = {seu:.5f}; 95% interval ({p1 - p2 - z975 * seu:.4f}, {p1 - p2 + z975 * seu:.4f}); '
      f'unpooled z = {(p1 - p2) / seu:.4f}')
a, b, c, d = x1, n1 - x1, x2, n2 - x2
N = a + b + c + d
obs = np.array([[a, b], [c, d]], float)
row = obs.sum(1)
col = obs.sum(0)
exp = np.outer(row, col) / N
X2 = float(((obs - exp) ** 2 / exp).sum())
print(f'table [[{a}, {b}], [{c}, {d}]]; expected {exp.round(2).tolist()}')
print(f'chi-square = {X2:.4f}; z^2 = {zv ** 2:.4f}; p (1 df) = {1 - sd.chi2_cdf(X2, 1):.5f}; '
      f'shortcut N(ad - bc)^2/(r1 r2 c1 c2) = {N * (a * d - b * c) ** 2 / (row[0] * row[1] * col[0] * col[1]):.4f}')
Y2 = float(((np.abs(obs - exp) - 0.5) ** 2 / exp).sum())
print(f'Yates corrected chi-square = {Y2:.4f}, p = {1 - sd.chi2_cdf(Y2, 1):.5f}')


def lc(n_, k_):
    return math.lgamma(n_ + 1) - math.lgamma(k_ + 1) - math.lgamma(n_ - k_ + 1)


r1, c1 = int(row[0]), int(col[0])
ks = range(max(0, r1 + c1 - N), min(r1, c1) + 1)
hp = {k_: math.exp(lc(c1, k_) + lc(N - c1, r1 - k_) - lc(N, r1)) for k_ in ks}
fisher = sum(v for v in hp.values() if v <= hp[a] * (1 + 1e-7))
print(f'Fisher exact two-sided p = {fisher:.5f}')
rr = p1 / p2
orr = (a * d) / (b * c)
print(f'sample RR = {rr:.3f}; OR = {orr:.3f}')

print('\n=== Part 3: exact size and coverage ===')


def two_sample_reject(n1, n2, kind):
    x1s = np.arange(n1 + 1)[:, None]
    x2s = np.arange(n2 + 1)[None, :]
    q1, q2 = x1s / n1, x2s / n2
    with np.errstate(divide='ignore', invalid='ignore'):
        if kind == 'pooled':
            pp_ = (x1s + x2s) / (n1 + n2)
            se_ = np.sqrt(pp_ * (1 - pp_) * (1 / n1 + 1 / n2))
        else:
            se_ = np.sqrt(q1 * (1 - q1) / n1 + q2 * (1 - q2) / n2)
        zz = (q1 - q2) / se_
    return np.where(np.isfinite(zz), np.abs(zz) >= z975, np.abs(q1 - q2) > 0)


def prob(n1, n2, pa, pb, mask):
    return float(pr.binom_pmf(n1, pa) @ mask.astype(float) @ pr.binom_pmf(n2, pb))


for nn in (20, 40, 80):
    sp = prob(nn, nn, P0, P0, two_sample_reject(nn, nn, 'pooled'))
    su = prob(nn, nn, P0, P0, two_sample_reject(nn, nn, 'unpooled'))
    x1s = np.arange(nn + 1)[:, None] / nn
    x2s = np.arange(nn + 1)[None, :] / nn
    se_ = np.sqrt(x1s * (1 - x1s) / nn + x2s * (1 - x2s) / nn)
    cov = (np.abs(x1s - x2s - (P1 - P2)) <= z975 * se_)
    cv = prob(nn, nn, P1, P2, cov)
    print(f'n = {nn} per group: size pooled {sp:.4f}, unpooled {su:.4f}; Wald CI coverage at '
          f'({P1:.4f}, {P2:.4f}) = {cv:.4f}')
print(f'power at n = 80 per group, pooled test: {prob(80, 80, P1, P2, two_sample_reject(80, 80, "pooled")):.4f}')

print('\n=== Part 4: sample size ===')


def n_pooled(p1, p2, za, zb):
    pb = (p1 + p2) / 2
    return ((za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) / (p1 - p2)) ** 2


def n_unpooled(p1, p2, za, zb):
    return (za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2


def normal_power(n, p1, p2, za):
    pb = (p1 + p2) / 2
    return Phi((abs(p1 - p2) * math.sqrt(n) - za * math.sqrt(2 * pb * (1 - pb)))
               / math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)))


curve = {}
for pw, zb in ((0.80, z80), (0.90, z90)):
    a1, a2 = n_pooled(P1, P2, z975, zb), n_unpooled(P1, P2, z975, zb)
    na, nb = math.ceil(a1), math.ceil(a2)
    ea = prob(na, na, P1, P2, two_sample_reject(na, na, 'pooled'))
    eb = prob(nb, nb, P1, P2, two_sample_reject(nb, nb, 'pooled'))
    print(f'power {pw}: pooled formula {a1:.2f} -> {na} (exact power {ea:.4f}); unpooled formula '
          f'{a2:.2f} -> {nb} (exact power {eb:.4f})')
    for m in range(nb - 3, na + 4):
        pass
nn = math.ceil(n_pooled(P1, P2, z975, z80))
ns = list(range(20, 161))
curve = [prob(m, m, P1, P2, two_sample_reject(m, m, 'pooled')) for m in ns]
first = next(m for m, v in zip(ns, curve) if v >= 0.8)
print(f'smallest n per group with exact power >= 0.80: {first}; normal-formula power curve at 40, 80, 120: '
      f'{normal_power(40, P1, P2, z975):.4f}, {normal_power(80, P1, P2, z975):.4f}, {normal_power(120, P1, P2, z975):.4f}; '
      f'exact {curve[20]:.4f}, {curve[60]:.4f}, {curve[100]:.4f}')
out['power'] = dict(n=ns, exact=curve, normal=[normal_power(m, P1, P2, z975) for m in ns], nplan=nn)
sims = []
for seed in range(30):
    gg = np.random.default_rng(seed)
    r = 0
    for _ in range(10_000):
        u = int(gg.choice(men, nn, replace=False).sum())
        v = int(gg.choice(women, nn, replace=False).sum())
        r += abs(pr.pooled_z(u, nn, v, nn)[0]) >= z975
    sims.append(r / 10_000)
md, q1, q3 = sd.median_iqr(sims)
print(f'simulated power at n = {nn} per group from the finite populations: median {md:.4f} '
      f'(IQR {q1:.4f} to {q3:.4f})')
for pw, zb in ((0.80, z80), (0.90, z90)):
    print(f'all ages, men {am:.4f} vs women {aw:.4f}, power {pw}: pooled formula '
          f'{n_pooled(am, aw, z975, zb):.1f}, unpooled {n_unpooled(am, aw, z975, zb):.1f}')

sd.save(SLUG, out)
