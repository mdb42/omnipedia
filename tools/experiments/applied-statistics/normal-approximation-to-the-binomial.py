"""Numbers for the MTH 645 article normal-approximation-to-the-binomial.

Part 1: the NHANES 2017-2018 hypertension population (proportions.nhanes_bp_status): sizes and
  prevalences overall, by sex, by age group, and for men and women aged 18-39.
Part 2: the sampling distribution of p-hat for samples of 50 adults aged 18-39: binomial mean
  and standard error, the finite population correction, and 30 seeds x 10,000 samples drawn
  without replacement from the 1,696 adults (median and IQR of the mean and SD of p-hat).
Part 3: worked probabilities for n = 50: exact binomial, normal without and with continuity
  correction, and the exact hypergeometric probability for sampling from the population.
Part 4: shape: mean, SD, skewness and np for n = 10, 30, 100 (figure data), and the largest
  error of the continuity-corrected normal approximation to the binomial CDF as n grows, for
  p = 0.2294 and p = 0.05, with the np values at which it falls below 0.01 and 0.005.
Part 5: the two-sided tail probabilities P(p-hat <= p - 1.96 SE) and P(p-hat >= p + 1.96 SE)
  for p = 0.05 at n = 100 and n = 400 (skewness makes the tails unequal).
Writes data/normal-approximation-to-the-binomial.json for the figure script.

Run: python tools/experiments/applied-statistics/normal-approximation-to-the-binomial.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'normal-approximation-to-the-binomial'
Phi = sd.N01.cdf
out = {}

print('=== Part 1: population ===')
B = pr.nhanes_bp_status()
print(f'nonpregnant adults with systolic and diastolic values: {len(B)}; on medication: '
      f'{int(B.med.sum())}; hypertension: {int(B.htn.sum())} ({B.htn.mean():.4f})')
for s, name in ((1, 'men'), (2, 'women')):
    g = B[B.sex == s]
    print(f'  {name}: {len(g)}, {int(g.htn.sum())}, p = {g.htn.mean():.4f}')
for lo, hi in ((18, 39), (40, 59), (60, 80)):
    g = B[(B.age >= lo) & (B.age <= hi)]
    print(f'  aged {lo}-{hi}: {len(g)}, {int(g.htn.sum())}, p = {g.htn.mean():.4f}')
Y = B[(B.age >= 18) & (B.age <= 39)]
for s, name in ((1, 'men'), (2, 'women')):
    g = Y[Y.sex == s]
    print(f'  {name} aged 18-39: {len(g)}, {int(g.htn.sum())}, p = {g.htn.mean():.4f}')
young = Y.htn.to_numpy()
N, M = len(young), int(young.sum())
p = M / N
print(f'adults aged 18-39: N = {N}, M = {M}, p = {p:.4f}; Bernoulli SD sqrt(p(1-p)) = '
      f'{math.sqrt(p * (1 - p)):.4f}')

print('\n=== Part 2: sampling distribution of p-hat, n = 50 ===')
n = 50
se = math.sqrt(p * (1 - p) / n)
fpc = math.sqrt((N - n) / (N - 1))
print(f'E[p-hat] = {p:.4f}; binomial SE = {se:.5f}; FPC factor = {fpc:.5f}; SE without replacement '
      f'= {se * fpc:.5f}; np = {n * p:.2f}, n(1-p) = {n * (1 - p):.2f}')
means, sds = [], []
for seed in range(30):
    g = np.random.default_rng(seed)
    ph = np.array([g.choice(young, n, replace=False).mean() for _ in range(10_000)])
    means.append(ph.mean())
    sds.append(ph.std())
m, q1, q3 = sd.median_iqr(means)
print(f'simulated mean of p-hat: median {m:.5f} (IQR {q1:.5f} to {q3:.5f})')
m, q1, q3 = sd.median_iqr(sds)
print(f'simulated SD of p-hat:   median {m:.5f} (IQR {q1:.5f} to {q3:.5f})')
g = np.random.default_rng(1)
ph = np.array([g.choice(young, n, replace=False).mean() for _ in range(10_000)])
out['sim_phat'] = ph.tolist()
lo95, hi95 = p - 1.96 * se, p + 1.96 * se
print(f'seed 1: share of p-hat within p +/- 1.96 SE ({lo95:.4f}, {hi95:.4f}): '
      f'{np.mean((ph >= lo95) & (ph <= hi95)):.4f}')


def hyper_cdf(x, N, M, n):
    """P(X <= x) for the number of successes in n draws without replacement from N with M."""
    tot = 0.0
    lc = lambda a, b: math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)
    for k in range(0, x + 1):
        if k <= M and n - k <= N - M:
            tot += math.exp(lc(M, k) + lc(N - M, n - k) - lc(N, n))
    return tot


print('\n=== Part 3: worked probabilities, n = 50 ===')
mu, sig = n * p, math.sqrt(n * p * (1 - p))
print(f'mu = np = {mu:.4f}; sigma = sqrt(np(1-p)) = {sig:.4f}')
rows = []
for label, a, b in (('P(X <= 8)', None, 8), ('P(X >= 16)', 16, None), ('P(9 <= X <= 14)', 9, 14),
                    ('P(X = 11)', 11, 11)):
    if a is None:
        exact = pr.binom_cdf(b, n, p)
        nocc = Phi((b - mu) / sig)
        cc = Phi((b + 0.5 - mu) / sig)
        hyp = hyper_cdf(b, N, M, n)
        zcc = (b + 0.5 - mu) / sig
    elif b is None:
        exact = pr.binom_sf(a, n, p)
        nocc = 1 - Phi((a - mu) / sig)
        cc = 1 - Phi((a - 0.5 - mu) / sig)
        hyp = 1 - hyper_cdf(a - 1, N, M, n)
        zcc = (a - 0.5 - mu) / sig
    else:
        exact = pr.binom_cdf(b, n, p) - pr.binom_cdf(a - 1, n, p)
        nocc = Phi((b - mu) / sig) - Phi((a - mu) / sig)
        cc = Phi((b + 0.5 - mu) / sig) - Phi((a - 0.5 - mu) / sig)
        hyp = hyper_cdf(b, N, M, n) - hyper_cdf(a - 1, N, M, n)
        zcc = ((a - 0.5 - mu) / sig, (b + 0.5 - mu) / sig)
    print(f'{label}: exact binomial {exact:.4f}; normal {nocc:.4f}; normal with continuity '
          f'correction {cc:.4f} (z = {zcc}); hypergeometric {hyp:.4f}')
    rows.append((label, exact, nocc, cc, hyp))

print('\n=== Part 4: shape and the rule of thumb ===')
shapes = {}
for nn in (10, 30, 100):
    sk = (1 - 2 * p) / math.sqrt(nn * p * (1 - p))
    print(f'n = {nn}: np = {nn * p:.2f}, n(1-p) = {nn * (1 - p):.2f}, mean {nn * p:.3f}, '
          f'SD {math.sqrt(nn * p * (1 - p)):.3f}, skewness {sk:.3f}')
    shapes[nn] = pr.binom_pmf(nn, p).tolist()
out['shapes'] = shapes
out['p'] = p


def max_err(nn, pp, cc=True):
    """Largest |P(X <= x) - normal approximation| over x = 0..n."""
    mu_, s_ = nn * pp, math.sqrt(nn * pp * (1 - pp))
    cdf = np.cumsum(pr.binom_pmf(nn, pp))
    x = np.arange(nn + 1)
    approx = np.array([Phi((v + (0.5 if cc else 0) - mu_) / s_) for v in x])
    return float(np.max(np.abs(cdf - approx)))


errs = {}
for pp in (p, 0.05, 0.5):
    ns = list(range(5, 401))
    e = [max_err(nn, pp) for nn in ns]
    errs[f'{pp:.4f}'] = dict(n=ns, err=e, np=[nn * pp for nn in ns])
    for target in (0.02, 0.01, 0.005):
        first = next((nn for nn, v in zip(ns, e) if all(w < target for w in e[ns.index(nn):])), None)
        print(f'p = {pp:.4f}: max CDF error stays below {target} from n = {first} '
              f'(np = {first * pp:.1f})' if first else f'p = {pp:.4f}: never below {target} by n=400')
    for nn in (10, 22, 44, 100, 200):
        print(f'   n = {nn}: np = {nn * pp:.2f}, max error with CC {max_err(nn, pp):.4f}, '
              f'without {max_err(nn, pp, cc=False):.4f}, skewness '
              f'{(1 - 2 * pp) / math.sqrt(nn * pp * (1 - pp)):.3f}')
out['errs'] = errs
for pp, nn in ((0.05, 100), (round(p, 4), 22), (0.5, 10)):
    print(f'np = {nn * pp:.2f} (p = {pp}, n = {nn}): max CDF error with CC {max_err(nn, pp):.4f}')

print('\n=== Part 5: unequal tails for p = 0.05 ===')
for nn in (100, 400):
    pp = 0.05
    s_ = math.sqrt(pp * (1 - pp) / nn)
    lo, hi = pp - 1.96 * s_, pp + 1.96 * s_
    xs = np.arange(nn + 1)
    pmf = pr.binom_pmf(nn, pp)
    below = pmf[xs / nn < lo - 1e-12].sum()
    above = pmf[xs / nn > hi + 1e-12].sum()
    print(f'n = {nn}: SE {s_:.4f}, band ({lo:.4f}, {hi:.4f}); P(p-hat below) = {below:.4f}, '
          f'P(p-hat above) = {above:.4f}, total outside {below + above:.4f}; skewness '
          f'{(1 - 2 * pp) / math.sqrt(nn * pp * (1 - pp)):.3f}')

sd.save(SLUG, out)
