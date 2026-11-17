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
        hits[m].append(sd.share((lo[xs] <= P) & (P <= hi[xs])))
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

print('\n== Reference pass (Nov 2026)')
assert abs(P - 389 / 1696) < 1e-12 and abs(k - 1.959963984540054) < 1e-9

# Wald at x = 0 is the point 0, so its coverage is at most 1 - (1 - p)^n, which tends to 0 with p
loW, hiW = pr.limits('Wald', 40)
assert loW[0] == 0 == hiW[0] and loW[40] == 1 == hiW[40]
for pp in (0.0001, 0.001, 0.005, 0.01, 0.02):
    cvg = pr.coverage(loW, hiW, 40, pp)
    assert cvg <= 1 - (1 - pp) ** 40 + 1e-12
    assert abs(pr.coverage(loW, hiW, 40, 1 - pp) - cvg) < 1e-9
assert round(pr.coverage(loW, hiW, 40, 0.01), 3) == 0.331 == round(1 - 0.99 ** 40, 3)
assert round(pr.coverage(loW, hiW, 40, 0.005), 2) == 0.18 and round(0.99 ** 40, 3) == 0.669

# Wilson: limits inside [0, 1]; (0, z^2/(n + z^2)) at x = 0; and contained in Agresti-Coull, with
# AC half-width^2 - Wilson half-width^2 = z^4 n (1/4 - p-hat(1 - p-hat))/(n + z^2)^3
for n_ in list(range(1, 61)) + [100, 200, 746]:
    xs_ = np.arange(n_ + 1)
    lw, hw = pr.wilson(xs_, n_)
    la, ha = pr.agresti_coull(xs_, n_)
    assert (lw >= -1e-15).all() and (hw <= 1 + 1e-15).all()
    assert abs(lw[0]) < 1e-15 and abs(hw[0] - k * k / (n_ + k * k)) < 1e-12
    assert (la <= lw + 1e-12).all() and (ha >= hw - 1e-12).all()
    assert np.allclose((la + ha) / 2, (lw + hw) / 2)
    ph_ = xs_ / n_
    gap = ((ha - la) / 2) ** 2 - ((hw - lw) / 2) ** 2
    assert np.allclose(gap, k ** 4 * n_ * (0.25 - ph_ * (1 - ph_)) / (n_ + k * k) ** 3, atol=1e-14)
print('Wilson inside [0, 1] and inside Agresti-Coull, with the half-width identity: n = 1..60, 100, 200, 746')

# binomial tails: d/dp P_p(X >= x) = n C(n-1, x-1) p^(x-1) (1-p)^(n-x) > 0, and P_p(X >= x) = I_p(x, n-x+1)
for n_, x_ in ((40, 10), (12, 1), (12, 12), (25, 7)):
    for pp in (0.05, 0.2294, 0.5, 0.8):
        tail = lambda q: float(pr.binom_pmf(n_, q)[x_:].sum())  # noqa: E731
        h_ = 1e-6
        num = (tail(pp + h_) - tail(pp - h_)) / (2 * h_)
        ana = n_ * math.comb(n_ - 1, x_ - 1) * pp ** (x_ - 1) * (1 - pp) ** (n_ - x_)
        assert abs(num - ana) < 1e-6 * max(1, ana) and ana > 0
        assert abs(tail(pp) - sd.betainc(x_, n_ - x_ + 1, pp)) < 1e-10
print('derivative of the upper binomial tail and the incomplete beta identity: checked')

# Clopper-Pearson: each side misses with probability below alpha/2
loC, hiC = pr.limits('Clopper-Pearson', 40)
worst_lo = worst_hi = 0.0
for pp in np.linspace(0.002, 0.998, 499):
    pm = pr.binom_pmf(40, pp)
    miss_hi = float(pm[hiC < pp].sum())      # interval entirely below p
    miss_lo = float(pm[loC > pp].sum())      # interval entirely above p
    assert miss_hi < 0.025 and miss_lo < 0.025
    worst_hi, worst_lo = max(worst_hi, miss_hi), max(worst_lo, miss_lo)
print(f'Clopper-Pearson n = 40: largest one-sided miss probabilities {worst_hi:.4f} and {worst_lo:.4f} (< 0.025)')

print('\n-- Worked problems')
# Problem 1: 86 of 746 with post-traumatic stress disorder
xq, nq = 86, 746
phq = xq / nq
seq = math.sqrt(phq * (1 - phq) / nq)
k99 = sd.z(0.995)
res1 = {}
for conf, kk in ((0.95, k), (0.99, k99)):
    w_lo, w_hi = phq - kk * seq, phq + kk * seq
    s_lo, s_hi = (float(v) for v in pr.wilson(xq, nq, conf))
    c_lo, c_hi = pr.clopper_pearson(xq, nq, conf)
    centre_q = (xq + kk * kk / 2) / (nq + kk * kk)
    half_q = kk * math.sqrt(nq) / (nq + kk * kk) * math.sqrt(phq * (1 - phq) + kk * kk / (4 * nq))
    assert abs(centre_q - half_q - s_lo) < 1e-12 and abs(centre_q + half_q - s_hi) < 1e-12
    res1[conf] = (w_lo, w_hi, s_lo, s_hi, c_lo, c_hi, centre_q, half_q)
    print(f'P1 {conf:.0%}: z = {kk:.4f}, z^2 = {kk * kk:.4f}; Wald margin {kk * seq:.5f}: ({w_lo:.4f}, {w_hi:.4f}); '
          f'Wilson centre {centre_q:.5f}, half-width {half_q:.5f}: ({s_lo:.4f}, {s_hi:.4f}); '
          f'Clopper-Pearson ({c_lo:.4f}, {c_hi:.4f})')
print(f'   p-hat = {phq:.5f}, SE = {seq:.5f}; np-hat = {xq}, n(1 - p-hat) = {nq - xq}')
assert round(phq, 4) == 0.1153 and round(seq, 5) == 0.01169
assert res1[0.99][1] - res1[0.99][0] > res1[0.95][1] - res1[0.95][0]
assert res1[0.99][3] - res1[0.99][2] > res1[0.95][3] - res1[0.95][2]

# Problem 2: exact coverage for samples of 5 at p = 0.2294
pm5 = pr.binom_pmf(5, P)
loW5, hiW5 = pr.limits('Wald', 5)
loS5, hiS5 = pr.limits('Wilson', 5)
inW = [(loW5[v] <= P <= hiW5[v]) for v in range(6)]
inS = [(loS5[v] <= P <= hiS5[v]) for v in range(6)]
print('P2 n = 5: pmf', [f'{v:.4f}' for v in pm5])
print('   Wald  ', [f'({loW5[v]:.3f}, {hiW5[v]:.3f})' for v in range(6)], inW, f'coverage {pm5[inW].sum():.4f}')
print('   Wilson', [f'({loS5[v]:.3f}, {hiS5[v]:.3f})' for v in range(6)], inS, f'coverage {pm5[inS].sum():.4f}')
assert inW == [False, True, True, True, False, False] and abs(pm5[inW].sum() - pr.coverage(loW5, hiW5, 5, P)) < 1e-12
assert abs(pm5[inS].sum() - pr.coverage(loS5, hiS5, 5, P)) < 1e-12

# Problem 3: no events: Clopper-Pearson and one-sided bounds in closed form
for n_ in (40, 100):
    cp_u = 1 - 0.025 ** (1 / n_)
    one_u = 1 - 0.05 ** (1 / n_)
    assert abs(cp_u - pr.clopper_pearson(0, n_)[1]) < 1e-9
    assert abs((1 - cp_u) ** n_ - 0.025) < 1e-12 and abs((1 - one_u) ** n_ - 0.05) < 1e-12
    print(f'P3 n = {n_}: Clopper-Pearson upper 1 - 0.025^(1/n) = {cp_u:.4f}; one-sided 1 - 0.05^(1/n) = {one_u:.4f}; '
          f'3/n = {3 / n_:.4f}; -ln(0.025)/n = {-math.log(0.025) / n_:.4f}; Wilson upper {k * k / (n_ + k * k):.4f}')
assert round(1 - 0.025 ** (1 / 40), 4) == 0.0881 and round(1 - 0.05 ** (1 / 40), 4) == 0.0722
assert round(-math.log(0.05), 3) == 2.996 and round(-math.log(0.025), 3) == 3.689
assert round(1 - 0.025 ** (1 / 100), 4) == 0.0362 and round(1 - 0.05 ** (1 / 100), 4) == 0.0295
assert round(k * k / (100 + k * k), 4) == 0.0370 and round(k * k / (40 + k * k), 4) == 0.0876
# the numbers quoted in the worked problems
r95, r99 = res1[0.95], res1[0.99]
assert [round(v, 4) for v in r95[:6]] == [0.0924, 0.1382, 0.0943, 0.1402, 0.0933, 0.1404]
assert [round(v, 4) for v in r99[:6]] == [0.0852, 0.1454, 0.0885, 0.1488, 0.0870, 0.1486]
assert round(k * seq, 4) == 0.0229 and round(k99 * seq, 4) == 0.0301 and round(k99, 3) == 2.576 and round(k99 ** 2, 4) == 6.6349
assert round(r95[6], 4) == 0.1173 and round(r95[7], 4) == 0.0229 and round(r99[6], 4) == 0.1187 and round(r99[7], 4) == 0.0302
assert round(r95[1] - r95[0], 4) == 0.0458 and round(r99[1] - r99[0], 4) == 0.0602
assert not (r99[2] <= 0.07 <= r99[3]) and not (r95[2] <= 0.07 <= r95[3])
assert [round(float(v), 4) for v in pm5] == [0.2718, 0.4045, 0.2408, 0.0717, 0.0107, 0.0006]
assert [(round(float(loW5[v]), 3), round(float(hiW5[v]), 3)) for v in range(6)] == [
    (0.0, 0.0), (-0.151, 0.551), (-0.029, 0.829), (0.171, 1.029), (0.449, 1.151), (1.0, 1.0)]
assert [(round(float(loS5[v]), 3), round(float(hiS5[v]), 3)) for v in range(6)] == [
    (0.0, 0.434), (0.036, 0.624), (0.118, 0.769), (0.231, 0.882), (0.376, 0.964), (0.566, 1.0)]
assert inS == [True, True, True, False, False, False]
assert round(float(pm5[inW].sum()), 4) == 0.7169 and round(float(pm5[inS].sum()), 4) == 0.9170
assert round(0.4 * 0.6 / 5, 3) == 0.048 and round(1.96 * math.sqrt(0.032), 3) == 0.351 and round(1.96 * math.sqrt(0.048), 3) == 0.429
print('reference pass checks passed')
