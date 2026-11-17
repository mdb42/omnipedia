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

print('\n== Reference pass (Nov 2026)')
assert (N, M) == (1696, 389) and round(p, 4) == 0.2294


def hyper_pmf(k_, N_, M_, n_):
    lc_ = lambda a_, b_: math.lgamma(a_ + 1) - math.lgamma(b_ + 1) - math.lgamma(a_ - b_ + 1)  # noqa: E731
    return math.exp(lc_(M_, k_) + lc_(N_ - M_, n_ - k_) - lc_(N_, n_)) if k_ <= M_ and n_ - k_ <= N_ - M_ else 0.0


# the hypergeometric count has mean np and variance np(1-p)(N-n)/(N-1): from its probabilities
for n_ in (50, 200):
    pm = np.array([hyper_pmf(k_, N, M, n_) for k_ in range(n_ + 1)])
    ks_ = np.arange(n_ + 1)
    mean_h = (ks_ * pm).sum()
    var_h = ((ks_ - mean_h) ** 2 * pm).sum()
    assert abs(pm.sum() - 1) < 1e-9 and abs(mean_h - n_ * p) < 1e-8
    assert abs(var_h - n_ * p * (1 - p) * (N - n_) / (N - 1)) < 1e-7
print('hypergeometric mean np and variance np(1-p)(N-n)/(N-1): checked for n = 50 and 200')

# halving the standard error takes four times the sample
se50, se200 = math.sqrt(p * (1 - p) / 50), math.sqrt(p * (1 - p) / 200)
assert abs(se200 - se50 / 2) < 1e-15 and round(se50, 4) == 0.0595 and round(se200, 4) == 0.0297

# for p <= 1/2 the skewness is at most 1/sqrt(np), so np >= 5 gives at most 1/sqrt(5)
for pp in np.linspace(0.0005, 0.5, 1000):
    assert (1 - 2 * pp) ** 2 <= 1 - pp + 1e-15
    for nn in (math.ceil(5 / pp), math.ceil(5 / pp) + 7, 3 * math.ceil(5 / pp)):
        sk = (1 - 2 * pp) / math.sqrt(nn * pp * (1 - pp))
        assert sk <= 1 / math.sqrt(nn * pp) + 1e-12 <= 1 / math.sqrt(5) + 1e-12
# the bound is nearly attained: at np = 5 the skewness approaches 1/sqrt(5) = 0.447 as p falls
sk_small = (1 - 2 * 1e-4) / math.sqrt(50_000 * 1e-4 * (1 - 1e-4))
assert round(sk_small, 3) == 0.447 and sk_small <= 1 / math.sqrt(5)
assert round((1 - 2 * 0.05) / math.sqrt(100 * 0.05 * 0.95), 3) == 0.413
# a probability at a single count, without the half unit, is zero; with it, the bar's area
assert round(Phi((11.5 - mu) / sig) - Phi((10.5 - mu) / sig), 4) == 0.1319

print('\n-- Worked problems')
# Problem 1: 40 women, lifetime probability of coronary heart disease 0.32; P(X <= 5)
n1_, p1_ = 40, 0.32
pm1 = pr.binom_pmf(n1_, p1_)
terms = [float(pm1[k_]) for k_ in range(6)]
exact1 = sum(terms)
mu1, sig1 = n1_ * p1_, math.sqrt(n1_ * p1_ * (1 - p1_))
z_raw, z_cc = (5 - mu1) / sig1, (5.5 - mu1) / sig1
print('P1 terms P(X = 0..5):', [f'{t_:.6f}' for t_ in terms], f'sum {exact1:.5f}')
print(f'   np = {mu1}, n(1-p) = {n1_ * (1 - p1_)}, sigma = {sig1:.4f}; z = {z_raw:.3f}, Phi = {Phi(z_raw):.4f}; '
      f'with correction z = {z_cc:.3f}, Phi = {Phi(z_cc):.4f}; ratio to exact {Phi(z_cc) / exact1:.2f}, {Phi(z_raw) / exact1:.2f}; '
      f'skewness {(1 - 2 * p1_) / sig1:.3f}')
assert abs(exact1 - pr.binom_cdf(5, n1_, p1_)) < 1e-12
assert abs(mu1 - 12.8) < 1e-12 and abs(n1_ * (1 - p1_) - 27.2) < 1e-12 and round(sig1, 3) == 2.950
assert round(sig1 ** 2, 3) == 8.704

# Problem 2: 200 young adults, a tenth of the population more or less: standard errors and P(|p-hat - p| <= 0.03)
n2_ = 200
se_b = math.sqrt(p * (1 - p) / n2_)
fpc2 = math.sqrt((N - n2_) / (N - 1))
lo_x, hi_x = math.ceil((p - 0.03) * n2_ - 1e-9), math.floor((p + 0.03) * n2_ + 1e-9)
pm2 = pr.binom_pmf(n2_, p)
p_bin = float(pm2[lo_x:hi_x + 1].sum())
mu2, sig2 = n2_ * p, math.sqrt(n2_ * p * (1 - p))
p_norm = Phi((hi_x + 0.5 - mu2) / sig2) - Phi((lo_x - 0.5 - mu2) / sig2)
p_hyp = sum(hyper_pmf(k_, N, M, n2_) for k_ in range(lo_x, hi_x + 1))
sig2h = sig2 * fpc2
p_norm_h = Phi((hi_x + 0.5 - mu2) / sig2h) - Phi((lo_x - 0.5 - mu2) / sig2h)
print(f'P2 n = 200: SE {se_b:.5f}, fpc {fpc2:.4f}, corrected SE {se_b * fpc2:.5f}; counts {lo_x}..{hi_x}; '
      f'mu {mu2:.3f}, sigma {sig2:.4f}; binomial {p_bin:.4f}, normal cc {p_norm:.4f} (z {(lo_x - 0.5 - mu2) / sig2:.3f}, '
      f'{(hi_x + 0.5 - mu2) / sig2:.3f}); hypergeometric {p_hyp:.4f}, normal with corrected sigma {sig2h:.4f}: {p_norm_h:.4f} '
      f'(z {(lo_x - 0.5 - mu2) / sig2h:.3f}, {(hi_x + 0.5 - mu2) / sig2h:.3f})')
assert (lo_x, hi_x) == (40, 51) and round(math.sqrt(1496 / 1695), 4) == round(fpc2, 4)

# Problem 3: the sample size at which the skewness falls to 0.1
for pp, n_ref in ((p, None), (0.05, None), (0.5, 1)):
    need = (1 - 2 * pp) ** 2 / (0.1 ** 2 * pp * (1 - pp))
    n_min = max(1, math.ceil(need - 1e-9))
    assert (1 - 2 * pp) / math.sqrt(n_min * pp * (1 - pp)) <= 0.1 + 1e-12
    if n_min > 1:
        assert (1 - 2 * pp) / math.sqrt((n_min - 1) * pp * (1 - pp)) > 0.1
    print(f'P3 p = {pp:.4f}: (1-2p)^2 = {(1 - 2 * pp) ** 2:.5f}, p(1-p) = {pp * (1 - pp):.5f}, n >= {need:.1f} -> {n_min}, np = {n_min * pp:.1f}')
assert [round(t_, 7) for t_ in terms] == [0.0000002, 0.0000038, 0.0000345, 0.0002056, 0.0008950, 0.0030324]
assert round(exact1, 5) == 0.00417 and round(z_raw, 3) == -2.644 and round(z_cc, 3) == -2.474
assert round(Phi(z_raw), 4) == 0.0041 and round(Phi(z_cc), 4) == 0.0067 and round((1 - 2 * p1_) / sig1, 3) == 0.122
assert abs(Phi(z_raw) - exact1) < 0.0001 and round(abs(Phi(z_cc) - exact1), 4) == 0.0025
assert round(se_b, 5) == 0.02973 and round(fpc2, 4) == 0.9395 and round(se_b * fpc2, 5) == 0.02793
assert round(mu2, 3) == 45.873 and round(sig2, 3) == 5.946 and round(sig2h, 3) == 5.586
assert round(p_bin, 4) == 0.6872 and round(p_norm, 4) == 0.6861 and round(p_hyp, 4) == 0.7172 and round(p_norm_h, 4) == 0.7162
assert round((39.5 - mu2) / sig2, 3) == -1.072 and round((51.5 - mu2) / sig2, 3) == 0.946
assert round((39.5 - mu2) / sig2h, 3) == -1.141 and round((51.5 - mu2) / sig2h, 3) == 1.007
assert math.ceil((1 - 2 * p) ** 2 / (0.01 * p * (1 - p))) == 166 and math.ceil(0.81 / (0.01 * 0.0475)) == 1706
assert round((1 - 2 * p) ** 2, 4) == 0.2930 and round(p * (1 - p), 4) == 0.1768 and round(166 * p, 1) == 38.1 and round(1706 * 0.05, 1) == 85.3
print('reference pass checks passed')
