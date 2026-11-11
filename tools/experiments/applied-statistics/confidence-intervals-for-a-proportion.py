"""Numbers for the MTH 645 article confidence-intervals-for-a-proportion.

Part 1: worked sample: 40 adults aged 18-39 drawn from the NHANES hypertension population
  (seed 3); x, p-hat and the 95% Wald, Wilson, Agresti-Coull and Clopper-Pearson intervals,
  with the intermediate quantities of each.
Part 2: the exact coverage calculation checked against values in Brown, Cai and DasGupta (2001):
  C(0.2, 30), C(0.2, 98), C(0.5, 17), C(0.5, 18), C(0.5, 40), C(0.005, 591), C(0.005, 592),
  C(0.106, 100), C(0.107, 100).
Part 3: exact coverage at p = 0.2294 (the population's prevalence) for n = 10..200 for the four
  intervals: min, mean, share of n below 0.93; and lucky/unlucky neighbours.
Part 4: coverage as a function of p at n = 40 (grid of 2,000 values in (0, 1)): mean, min,
  share below 0.93; mean expected length; the Wald interval near p = 0.01.
Part 5: the same check by sampling: 30 seeds x 10,000 samples of 40 without replacement from
  the 1,696 adults; coverage of each interval (median, IQR) against the binomial calculation.
Part 6: zero events: n = 40, x = 0: Wald, Wilson, Clopper-Pearson; the rule of three.
Writes data/confidence-intervals-for-a-proportion.json for the figure script.

Run: python tools/experiments/applied-statistics/confidence-intervals-for-a-proportion.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'confidence-intervals-for-a-proportion'
M4 = ['Wald', 'Wilson', 'Agresti-Coull', 'Clopper-Pearson']
out = {}
k = sd.z(0.975)

B = pr.nhanes_bp_status()
young = B[(B.age >= 18) & (B.age <= 39)].htn.to_numpy()
P = young.mean()
print(f'population: adults aged 18-39, N = {len(young)}, p = {P:.4f}')

print('\n=== Part 1: worked sample of 40 (seed 3) ===')
n = 40
g = np.random.default_rng(3)
s = g.choice(young, n, replace=False)
x = int(s.sum())
ph = x / n
print(f'x = {x}, n = {n}, p-hat = {ph:.4f}; z = {k:.4f}, z^2 = {k * k:.4f}')
se = math.sqrt(ph * (1 - ph) / n)
print(f'Wald: SE = {se:.5f}, margin = {k * se:.5f}, interval ({ph - k * se:.4f}, {ph + k * se:.4f})')
centre = (x + k * k / 2) / (n + k * k)
half = k * math.sqrt(n) / (n + k * k) * math.sqrt(ph * (1 - ph) + k * k / (4 * n))
print(f'Wilson: centre (x + z^2/2)/(n + z^2) = {centre:.5f}, half-width {half:.5f}, '
      f'interval ({centre - half:.4f}, {centre + half:.4f})')
nt = n + k * k
pt = (x + k * k / 2) / nt
h2 = k * math.sqrt(pt * (1 - pt) / nt)
print(f'Agresti-Coull: n~ = {nt:.4f}, p~ = {pt:.5f}, half-width {h2:.5f}, interval '
      f'({pt - h2:.4f}, {pt + h2:.4f}); add-2 version: p = {(x + 2) / (n + 4):.5f}')
lo, hi = pr.clopper_pearson(x, n)
print(f'Clopper-Pearson: Beta({x}, {n - x + 1}) 0.025 quantile {lo:.4f}, Beta({x + 1}, {n - x}) '
      f'0.975 quantile {hi:.4f}; checks: P(X >= {x} | p = {lo:.4f}) = {pr.binom_sf(x, n, lo):.5f}, '
      f'P(X <= {x} | p = {hi:.4f}) = {pr.binom_cdf(x, n, hi):.5f}')
for m in M4:
    a, b = pr.METHODS[m](x, n)
    print(f'  {m:16s} ({float(a):.4f}, {float(b):.4f}) width {float(b - a):.4f} contains p: {a <= P <= b}')
# the score test inverted: the Wilson limits are where |z| = 1.96 with the null SE
for lim in pr.wilson(x, n):
    print(f'  z at Wilson limit {float(lim):.4f}: {(ph - lim) / math.sqrt(lim * (1 - lim) / n):.4f}')
print('All 41 Wald intervals for n = 40 that go below 0:',
      [v for v in range(n + 1) if pr.wald(v, n)[0] < 0])

print('\n=== Part 2: checks against Brown, Cai and DasGupta (2001) ===')
cache = {}


def cov(method, n, p):
    if (method, n) not in cache:
        cache[(method, n)] = pr.limits(method, n)
    lo, hi = cache[(method, n)]
    return pr.coverage(lo, hi, n, p)


for pp, nn, ref in ((0.2, 30, 0.946), (0.2, 98, 0.928), (0.5, 17, 0.951), (0.5, 18, 0.904),
                    (0.5, 40, 0.919), (0.005, 591, 0.945), (0.005, 592, 0.792),
                    (0.106, 100, 0.952), (0.107, 100, 0.911)):
    print(f'C({pp}, {nn}) Wald = {cov("Wald", nn, pp):.4f} (paper {ref})')

print(f'\n=== Part 3: coverage at p = {P:.4f}, n = 10..200 ===')
ns = list(range(10, 201))
covn = {m: [cov(m, nn, P) for nn in ns] for m in M4}
for m in M4:
    c = np.array(covn[m])
    print(f'{m:16s} min {c.min():.4f} at n = {ns[int(c.argmin())]}, mean {c.mean():.4f}, '
          f'share of n with coverage < 0.93: {np.mean(c < 0.93):.3f}, >= 0.95: {np.mean(c >= 0.95):.3f}')
cw = np.array(covn['Wald'])
for nn in (40, 41, 50, 99, 100, 150, 151, 196, 197, 200):
    print(f'  n = {nn}: Wald {cw[nn - 10]:.4f}, Wilson {covn["Wilson"][nn - 10]:.4f}, '
          f'CP {covn["Clopper-Pearson"][nn - 10]:.4f}, AC {covn["Agresti-Coull"][nn - 10]:.4f}')
# lucky/unlucky neighbours: the largest jump between consecutive n
d = np.abs(np.diff(cw))
j = int(d.argmax())
print(f'largest jump in Wald coverage between consecutive n: n = {ns[j]} ({cw[j]:.4f}) to '
      f'{ns[j + 1]} ({cw[j + 1]:.4f})')
lastbad = [nn for nn, c in zip(ns, cw) if c < 0.93]
print(f'n with Wald coverage < 0.93 above 100: {[v for v in lastbad if v > 100]}')
out['covn'] = dict(n=ns, **covn)

print('\n=== Part 4: coverage as a function of p, n = 40 ===')
n = 40
grid = (np.arange(2000) + 0.5) / 2000
covp, lens = {}, {}
for m in M4:
    lo, hi = pr.limits(m, n)
    c = np.array([pr.coverage(lo, hi, n, pp) for pp in grid])
    L = np.array([pr.expected_length(lo, hi, n, pp) for pp in grid])
    covp[m] = c.tolist()
    lens[m] = L
    mid = (grid >= 0.1) & (grid <= 0.9)
    print(f'{m:16s} mean coverage {c.mean():.4f}, min {c.min():.4f} (p = {grid[c.argmin()]:.4f}), '
          f'share < 0.93: {np.mean(c < 0.93):.3f}; on 0.1 <= p <= 0.9: mean {c[mid].mean():.4f}, '
          f'min {c[mid].min():.4f}; mean expected length {L.mean():.4f}')
lo, hi = pr.limits('Wald', n)
for pp in (0.005, 0.01, 0.02, 0.05, 0.1, P):
    print(f'  Wald n=40 p={pp:.4f}: coverage {pr.coverage(lo, hi, n, pp):.4f}, '
          f'P(X = 0) = {(1 - pp) ** n:.4f}')
for m in M4:
    lo, hi = pr.limits(m, n)
    print(f'  {m} at p = {P:.4f}, n = 40: coverage {pr.coverage(lo, hi, n, P):.4f}, '
          f'expected length {pr.expected_length(lo, hi, n, P):.4f}')
out['covp'] = dict(p=grid.tolist(), **covp)

print('\n=== Part 5: sampling from the population, n = 40 ===')
hits = {m: [] for m in M4}
lim = {m: pr.limits(m, 40) for m in M4}
for seed in range(30):
    g = np.random.default_rng(seed)
    xs = np.array([int(g.choice(young, 40, replace=False).sum()) for _ in range(10_000)])
    for m in M4:
        lo, hi = lim[m]
        hits[m].append(np.mean((lo[xs] <= P) & (P <= hi[xs])))
for m in M4:
    md, q1, q3 = sd.median_iqr(hits[m])
    lo, hi = lim[m]
    print(f'{m:16s} simulated coverage median {md:.4f} (IQR {q1:.4f} to {q3:.4f}); binomial '
          f'{pr.coverage(lo, hi, 40, P):.4f}')

print('\n=== Part 6: zero events, n = 40 ===')
for m in M4:
    a, b = pr.METHODS[m](0, 40)
    print(f'{m:16s} x = 0: ({float(a):.4f}, {float(b):.4f})')
print(f'one-sided 95% exact upper bound 1 - 0.05^(1/40) = {1 - 0.05 ** (1 / 40):.4f}; rule of three '
      f'3/40 = {3 / 40:.4f}; -ln(0.05) = {-math.log(0.05):.4f}')
print(f'Wilson upper limit for x = 0: z^2/(n + z^2) = {k * k / (40 + k * k):.4f}')

sd.save(SLUG, out)
