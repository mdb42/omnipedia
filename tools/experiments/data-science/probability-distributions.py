"""Numbers for the Library article "Probability Distributions in SciPy" (probability-distributions).

Data: the NHANES 2017-2018 examined adults of exploredata.adults(): men's standing heights
(BMXHT, cm) and the number of prescription medicines taken in the past month (n_rx); the
hypertension share of psdata.population(). Prints: scipy.stats frozen distributions and their
methods; sf against 1 - cdf in the tail; ppf of a discrete distribution; the sf(k - 1) rule;
loc and scale conventions (exponential, uniform); t against normal tails; a normal fitted to
heights (MLE, divisor n) with empirical checks; Poisson and negative binomial fitted to the
medicine counts by moments; fit() with a free location on exponential data (30 seeds);
the newer class interface where available. Run with the system Python.
"""
import sys
from pathlib import Path

import numpy as np
import scipy
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploredata  # noqa: E402
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

print('scipy', scipy.__version__, 'numpy', np.__version__)
out = {}
a = exploredata.adults()

print('== binomial: hypertensive adults among 10')
E = ps.population()
p = float(E.htn.mean())
X = stats.binom(10, p)
print(f'p {p:.4f}; pmf 0..10', np.round(X.pmf(np.arange(11)), 4).tolist())
print(f'P(X = 5) {X.pmf(5):.4f}; P(X <= 3) {X.cdf(3):.4f}; P(X >= 7) = sf(6) {X.sf(6):.4f}; sf(7) {X.sf(7):.4f}; '
      f'1 - cdf(6) {1 - X.cdf(6):.4f}')
print('mean, var, skew, kurt', [round(float(v), 4) for v in X.stats('mvsk')])
print('ppf(0.5)', X.ppf(0.5), 'cdf(5)', round(X.cdf(5), 4), 'cdf(4)', round(X.cdf(4), 4), 'ppf(cdf(5))', X.ppf(X.cdf(5)))
print('interval(0.95)', X.interval(0.95), 'coverage', round(X.cdf(X.interval(0.95)[1]) - X.cdf(X.interval(0.95)[0] - 1), 4))
print('bernoulli(p).pmf(1)', round(stats.bernoulli(p).pmf(1), 4), 'binom(1, p).pmf(1)', round(stats.binom(1, p).pmf(1), 4))
print('rvs reproducible', X.rvs(size=8, random_state=np.random.default_rng(0)).tolist(),
      X.rvs(size=8, random_state=np.random.default_rng(0)).tolist())

print('== tails: sf against 1 - cdf')
for z in (3, 6, 8.5, 9, 10, 20):
    print(f'  z {z}: sf {stats.norm.sf(z):.4e}; 1 - cdf {1 - stats.norm.cdf(z):.4e}')
print('logsf(40)', round(stats.norm.logsf(40), 3), 'sf(40)', stats.norm.sf(40))
print('isf(1e-12)', round(stats.norm.isf(1e-12), 4), 'ppf(1 - 1e-12)', round(stats.norm.ppf(1 - 1e-12), 4))

print('== loc and scale')
print('expon(scale=2) mean', stats.expon(scale=2).mean(), ' P(T <= 1)', round(stats.expon(scale=2).cdf(1), 4),
      ' rate-2 reading P(T <= 1)', round(stats.expon(scale=0.5).cdf(1), 4))
U = stats.uniform(2, 5)
print('uniform(2, 5) support', U.support(), 'mean', U.mean())
print('norm(120, 16).var()', stats.norm(120, 16).var(), ' norm(scale=16) is sd, not variance')
print('poisson(2.3).support', stats.poisson(2.3).support(), 'poisson(2.3, loc=1).mean()', stats.poisson(2.3, loc=1).mean())

print('== t against normal')
for df in (3, 10, 30, 100):
    T = stats.t(df)
    print(f'  df {df}: P(T > 2) {T.sf(2):.4f}; 0.975 quantile {T.ppf(0.975):.4f}; sd {T.std():.4f}')
print(f'  normal: P(Z > 2) {stats.norm.sf(2):.4f}; 0.975 quantile {stats.norm.ppf(0.975):.4f}')

print('== a normal model for men\'s heights')
h = a.loc[a.sex == 1, 'height'].dropna().to_numpy()
mu, sd = stats.norm.fit(h)
print(f'men with height {len(h)}; fit mu {mu:.3f}, sd {sd:.3f}; np.std ddof=0 {h.std():.3f}; ddof=1 {h.std(ddof=1):.3f}')
Hn = stats.norm(mu, sd)
for c in (190, 160):
    emp = (h > c).mean() if c == 190 else (h < c).mean()
    mod = Hn.sf(c) if c == 190 else Hn.cdf(c)
    print(f'  {"P(H > 190)" if c == 190 else "P(H < 160)"}: model {mod:.4f}, data {emp:.4f}')
print(f'  P(165 < H < 180): model {Hn.cdf(180) - Hn.cdf(165):.4f}, data {((h > 165) & (h < 180)).mean():.4f}')
print(f'  0.9 quantile: model {Hn.ppf(0.9):.2f}, data {np.quantile(h, 0.9):.2f}')
(osm, osr), (slope, inter, r) = stats.probplot(h, dist='norm')
print(f'  probplot correlation {r:.5f}; skewness {stats.skew(h):.4f}; excess kurtosis {stats.kurtosis(h):.4f}')
out['heights'] = {'h': h.tolist(), 'mu': mu, 'sd': sd}

print('== counts of prescription medicines')
c = a.n_rx.dropna().to_numpy().astype(int)
m, v = c.mean(), c.var(ddof=1)
print(f'n {len(c)}; mean {m:.4f}; variance {v:.4f}; share zero {(c == 0).mean():.4f}; max {c.max()}')
Pm = stats.poisson(m)
print(f'Poisson with the same mean: P(0) {Pm.pmf(0):.4f}; P(>= 10) {Pm.sf(9):.6f}; data P(>= 10) {(c >= 10).mean():.4f}')
# negative binomial by moments: mean = n(1-q)/q, var = n(1-q)/q^2  ->  q = mean/var, n = mean q/(1-q)
q = m / v
nn = m * q / (1 - q)
NB = stats.nbinom(nn, q)
print(f'negative binomial by moments: n {nn:.4f}, p {q:.4f}; mean {NB.mean():.4f}, var {NB.var():.4f}; '
      f'P(0) {NB.pmf(0):.4f}; P(>= 10) {NB.sf(9):.4f}')
ks = np.arange(0, 16)
emp = np.array([(c == k).mean() for k in ks])
print('  k, data, Poisson, NB for k = 0..6:')
for k in range(7):
    print(f'   {k}: {emp[k]:.4f} {Pm.pmf(k):.4f} {NB.pmf(k):.4f}')
out['counts'] = {'k': ks.tolist(), 'data': emp.tolist(), 'poisson': Pm.pmf(ks).tolist(), 'nb': NB.pmf(ks).tolist(),
                 'tail_data': float((c >= 16).mean())}

print('== fit() with a free location: exponential data, scale 2, n = 50')
locs, scales, scales0 = [], [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(seed)
    L, S, S0 = [], [], []
    for _ in range(200):
        x = rng.exponential(2.0, 50)
        l1, s1 = stats.expon.fit(x)
        _, s0 = stats.expon.fit(x, floc=0)
        L.append(l1); S.append(s1); S0.append(s0)
    locs.append(np.mean(L)); scales.append(np.mean(S)); scales0.append(np.mean(S0))
print('free loc: mean loc', ps.fmt(ps.median_iqr(locs)), 'mean scale', ps.fmt(ps.median_iqr(scales)))
print('floc=0: mean scale', ps.fmt(ps.median_iqr(scales0)))
x = np.random.default_rng(0).exponential(2.0, 50)
print('seed 0 sample: min', round(x.min(), 4), 'fit', [round(v, 4) for v in stats.expon.fit(x)],
      'floc=0', [round(v, 4) for v in stats.expon.fit(x, floc=0)], 'mean', round(x.mean(), 4))

print('== class interface')
if hasattr(stats, 'Normal'):
    Z = stats.Normal(mu=mu, sigma=sd)
    print('stats.Normal: ccdf(190)', round(float(Z.ccdf(190)), 4), 'icdf(0.9)', round(float(Z.icdf(0.9)), 2))
print('available classes', [n for n in ('Normal', 'Uniform', 'Binomial', 'Poisson', 'Exponential', 'Gamma')
                            if hasattr(stats, n)])

dsdata.save('probability-distributions', dsdata.jsonable(out))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(v, nd):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: the negative binomial as a gamma mixture of Poisson counts
extra = m * m / nn
p0_nb = q ** nn
p0_mix = (1 + m / nn) ** (-nn)
cv_rate = 1 / np.sqrt(nn)
print(f'P1: mean {m:.4f} + mean^2/n {extra:.4f} = {m + extra:.4f} (variance {v:.4f}); P(0) = p^n {p0_nb:.4f} '
      f'= (1 + mean/n)^-n {p0_mix:.4f}; CV of the rates {cv_rate:.3f}')
assert abs(m + extra - v) < 1e-9 and abs(p0_nb - NB.pmf(0)) < 1e-12 and abs(p0_mix - p0_nb) < 1e-12
assert rhu(extra, 4) == 7.1589 and rhu(p0_nb, 4) == 0.3520 and rhu(cv_rate, 3) == 1.164
# numerical check of the mixture: integrate Poisson(lambda) against Gamma(shape n, scale mean/n)
G = stats.gamma(nn, scale=m / nn)
grid = np.linspace(0, 80, 400_001)
dens = G.pdf(grid[1:])
mix = [np.trapezoid(stats.poisson.pmf(k, grid[1:]) * dens, grid[1:]) if hasattr(np, 'trapezoid')
       else np.trapz(stats.poisson.pmf(k, grid[1:]) * dens, grid[1:]) for k in (1, 2, 5)]
assert np.allclose(mix, NB.pmf([1, 2, 5]), atol=2e-4)
print('    mixture by numerical integration, k = 1, 2, 5:', np.round(mix, 4).tolist(), 'NB', np.round(NB.pmf([1, 2, 5]), 4).tolist())

# Problem 2: the free-location exponential fit, exactly
n_e, beta = 50, 2.0
e_min, e_scale = beta / n_e, beta * (1 - 1 / n_e)
print(f'P2: E[min] {e_min:.4f} (simulated {ps.median_iqr(locs)[0]:.4f}); E[mean - min] {e_scale:.4f} '
      f'(simulated {ps.median_iqr(scales)[0]:.4f}); corrected n/(n-1) {ps.median_iqr(scales)[0] * n_e / (n_e - 1):.4f}')
assert e_min == 0.04 and e_scale == 1.96
assert rhu(ps.median_iqr(scales)[0] * n_e / (n_e - 1), 4) == 2.0015
xs0 = np.random.default_rng(0).exponential(2.0, 50)
l0, s0 = stats.expon.fit(xs0)
assert l0 == xs0.min() and abs(s0 - (xs0.mean() - xs0.min())) < 1e-12

# Problem 3: where 1 - cdf collapses to zero
z_star = stats.norm.isf(2.0 ** -54)
print(f'P3: 2^-53 = {2.0 ** -53:.4e}; z with tail 2^-54: {z_star:.4f}')
assert rhu(z_star, 2) == 8.29
for z_ in (8.0, 8.2, 8.3, 8.5):
    print(f'    z {z_}: sf {stats.norm.sf(z_):.4e}, 1 - cdf {1 - stats.norm.cdf(z_):.4e}, '
          f'in units of 2^-53: {(1 - stats.norm.cdf(z_)) / 2.0 ** -53:.0f}')
assert 1 - stats.norm.cdf(8.3) == 0.0 and 1 - stats.norm.cdf(8.2) > 0
assert rhu(stats.norm.sf(8.0), 18) == 6.22e-16 and (1 - stats.norm.cdf(8.0)) == 6 * 2.0 ** -53
assert rhu(abs((1 - stats.norm.cdf(8.0)) / stats.norm.sf(8.0) - 1), 2) == 0.07
print('review pass: all assertions passed')
