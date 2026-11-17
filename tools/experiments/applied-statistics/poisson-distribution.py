"""Numbers for the MTH 645 article poisson-distribution.

Part 1: the binomial limit: Binomial(n, 0.7/n) for n = 5, 20, 100, 1000 against Poisson(0.7):
  P(0)..P(3) and the total variation distance (half the sum of absolute differences).
Part 2: Poisson(lambda) moments by summation for lambda = 0.7, 4, 122.7: mean, variance,
  skewness against 1/sqrt(lambda); cumulative probabilities used in the text.
Part 3: Bortkiewicz's horse kicks (distdata): for 14 corps (280 corps-years) and 10 corps (200):
  total deaths, mean, variance (divisor n - 1), ratio, expected frequencies under the Poisson
  with the sample mean, against Bortkiewicz's printed expected values; index of dispersion; the
  14-corps expected values with each corps given its own mean (distdata.HORSE_KICKS_BY_CORPS).
Part 4: Poisson process: simulated at rate 2 per unit time (30 seeds, 100,000 time units each):
  counts in intervals of length 0.5, 1 and 3 (mean and variance), mean waiting time between
  events, and P(no event in 1 unit) against e^{-2}.
Part 5: weekly deaths, NCHS 2014-2019 (distdata): Iowa cancer and all-cause deaths, mean,
  variance, ratio, index of dispersion; all-cause after removing the average seasonal pattern
  (mean for each MMWR week number), with its degrees of freedom; summer weeks 23-35; yearly
  means. Ratio variance/mean for cancer and all-cause in every jurisdiction with complete
  counts (excluding the United States total); for the four largest cancer ratios, the ratio
  after removing a straight-line trend, and the yearly means.
Part 6: the dispersion test under a true Poisson: 30 seeds x 2,000 samples of 313 weeks with
  mean 122.67: share with p < 0.05.
Part 7: normal approximation to the Poisson: P(X <= lambda - 2 sqrt(lambda)) exact and normal
  with continuity correction for lambda = 0.7, 4, 25, 122.67.
Part 8: a varying rate: for Iowa all-cause deaths, the variance of the underlying weekly mean
  implied by Var(X) = E[lambda] + Var(lambda), its SD and coefficient of variation, and the
  negative binomial k = mean^2 / (var - mean); a check that a gamma mixture of Poissons
  (shape k, mean 10; 30 seeds x 200,000 draws) has the negative binomial pmf (scipy.stats.nbinom)
  and variance mean + mean^2/k, for k = 2.
Writes data/poisson-distribution.json for the figure script.

Run: python tools/experiments/applied-statistics/poisson-distribution.py
"""
import math
import os
import sys
from statistics import NormalDist

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402
import distdata as dd  # noqa: E402

SLUG = 'poisson-distribution'
out = {}


def pois(lam, kmax):
    return dd.poisson_pmf(np.arange(kmax + 1), lam)


print('=== Part 1: binomial to Poisson, lambda = 0.7 ===')
lam = 0.7
P = pois(lam, 60)
print('Poisson(0.7) P(0..3):', np.round(P[:4], 4).tolist())
lim = []
for n in [5, 20, 100, 1000]:
    B = pr.binom_pmf(n, lam / n)
    m = min(len(B), len(P))
    tv = 0.5 * (np.abs(B[:m] - P[:m]).sum() + P[m:].sum() + B[m:].sum())
    print(f'n = {n:5d}, p = {lam / n:.4f}: P(0..3) {np.round(B[:4], 4).tolist()}; TV distance {tv:.5f}; '
          f'n p^2 = {n * (lam / n) ** 2:.5f}')
    lim.append({'n': n, 'pmf': B[:6].tolist(), 'tv': tv})
out['limit'] = {'poisson': P[:6].tolist(), 'binom': lim}

print('\n=== Part 2: moments ===')
for lam_ in [0.7, 4, 122.67]:
    k = np.arange(int(lam_ * 4 + 60))
    f = pois(lam_, len(k) - 1)
    m = (k * f).sum()
    v = ((k - m) ** 2 * f).sum()
    s = ((k - m) ** 3 * f).sum() / v ** 1.5
    print(f'lambda = {lam_}: sum {f.sum():.10f}, mean {m:.4f}, var {v:.4f}, skew {s:.4f}, 1/sqrt = {1 / math.sqrt(lam_):.4f}')
f4 = pois(4, 30)
print(f'Poisson(4): P(X = 0) {f4[0]:.4f}, P(X = 4) {f4[4]:.4f}, P(X <= 2) {f4[:3].sum():.4f}, '
      f'P(X >= 8) {1 - f4[:8].sum():.4f}, P(X = 3) {f4[3]:.4f}')

print('\n=== Part 3: horse kicks ===')
hk = {}
for name, H in [('14 corps', dd.HORSE_KICKS_14), ('10 corps', dd.HORSE_KICKS_10)]:
    c = np.array(H['counts'])
    x = dd.frequencies_to_values(c)
    n = len(x)
    m = x.mean()
    v = x.var(ddof=1)
    e = n * pois(m, len(c))
    e = np.append(e[:len(c)], n - e[:len(c)].sum())  # last cell: len(c) or more
    stat, df, pu, pl = dd.dispersion_test(x)
    print(f'{name}: corps-years {n}, deaths {int(x.sum())}, mean {m:.4f}, var {v:.4f}, ratio {v / m:.4f}')
    print(f'  expected (ours) {np.round(e, 1).tolist()}; printed {H["printed_expected"]}')
    print(f'  dispersion chi2 = {stat:.2f} on {df} df; upper p {pu:.4f}; lower p {pl:.4f}')
    hk[name] = {'counts': c.tolist(), 'expected': e.tolist(), 'mean': m}
out['horse'] = hk
Xc = np.array([dd.HORSE_KICKS_BY_CORPS[y] for y in sorted(dd.HORSE_KICKS_BY_CORPS)])
keep = [j for j, c in enumerate(dd.HORSE_KICK_CORPS) if c not in ('G', 'I', 'VI', 'XI')]
assert np.bincount(Xc.ravel()).tolist() == dd.HORSE_KICKS_14['counts']
assert np.bincount(Xc[:, keep].ravel()).tolist() == dd.HORSE_KICKS_10['counts']
print('by-corps table reproduces both frequency tables; deaths per corps:',
      dict(zip(dd.HORSE_KICK_CORPS, Xc.sum(axis=0).tolist())))
e = np.zeros(6)
for j in range(Xc.shape[1]):
    mj = Xc[:, j].mean()
    pj = pois(mj, 4)
    e[:5] += 20 * pj
    e[5] += 20 * (1 - pj.sum())
print(f'  14 corps, each corps its own mean, expected summed: {np.round(e, 1).tolist()}')

print('\n=== Part 4: Poisson process, rate 2 ===')
rate = 2.0
res = {L: ([], []) for L in [0.5, 1, 3]}
waits, zero = [], []
for seed in range(30):
    g = np.random.default_rng(seed)
    T = 100_000
    nev = g.poisson(rate * T)
    t = np.sort(g.uniform(0, T, nev))
    for L in res:
        c = np.bincount((t // L).astype(int), minlength=int(T / L))[:int(T / L)]
        res[L][0].append(c.mean())
        res[L][1].append(c.var())
    waits.append(np.diff(t).mean())
    c1 = np.bincount(t.astype(int), minlength=T)[:T]
    zero.append((c1 == 0).mean())
for L, (ms, vs) in res.items():
    print(f'  interval {L}: mean median {np.median(ms):.4f}, var median {np.median(vs):.4f} (rate x length = {rate * L})')
med, q1, q3 = sd.median_iqr(waits)
print(f'  mean wait median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); 1/rate = {1 / rate}')
med, q1, q3 = sd.median_iqr(zero)
print(f'  P(no event in 1 unit) median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); e^-2 = {math.exp(-2):.4f}')

print('\n=== Part 5: weekly deaths ===')
W = dd.weekly_deaths()
ia = W[W.state == 'Iowa'].sort_values(['year', 'week'])
print(f'Iowa weeks {len(ia)}; from {ia.year.min()} week {ia.week.iloc[0]} to {ia.year.max()} week {ia.week.iloc[-1]}')
iowa = {}
for col in ['cancer', 'allcause']:
    x = ia[col].to_numpy(float)
    stat, df, pu, pl = dd.dispersion_test(x)
    print(f'{col}: mean {x.mean():.2f}, var {x.var(ddof=1):.2f}, ratio {x.var(ddof=1) / x.mean():.3f}, '
          f'chi2 {stat:.1f} on {df} df, upper p {pu:.3g}, min {x.min():.0f}, max {x.max():.0f}')
    iowa[col] = x.tolist()
    seas = ia.groupby('week')[col].transform('mean').to_numpy()
    r = x - seas
    nweeks = ia.week.nunique()
    vr = (r ** 2).sum() / (len(x) - nweeks)
    print(f'  after removing the mean for each week number ({nweeks} week numbers): residual var {vr:.2f}, '
          f'ratio {vr / x.mean():.3f}')
    su = ia.week.between(23, 35).to_numpy()
    print(f'  summer weeks 23-35 ({su.sum()} weeks): mean {x[su].mean():.2f}, var {x[su].var(ddof=1):.2f}, '
          f'ratio {x[su].var(ddof=1) / x[su].mean():.3f}')
    print('  yearly means', ia.groupby('year')[col].mean().round(1).tolist())
    print(f'  seasonal mean by week number: min {ia.groupby("week")[col].mean().min():.1f}, '
          f'max {ia.groupby("week")[col].mean().max():.1f}')
out['iowa'] = {'year': ia.year.tolist(), 'week': ia.week.tolist(), **iowa}
st = []
for s, g in W[W.state != 'United States'].groupby('state'):
    if g[['cancer', 'allcause']].isna().any().any():
        continue
    row = {'state': s}
    for col in ['cancer', 'allcause']:
        x = g[col].to_numpy(float)
        row[col] = [x.mean(), x.var(ddof=1)]
    st.append(row)
rc = np.array([r['cancer'][1] / r['cancer'][0] for r in st])
ra = np.array([r['allcause'][1] / r['allcause'][0] for r in st])
print(f'jurisdictions with complete counts: {len(st)}')
print(f'cancer ratio: median {np.median(rc):.3f}, range {rc.min():.3f} to {rc.max():.3f}')
print(f'all-cause ratio: median {np.median(ra):.3f}, range {ra.min():.3f} to {ra.max():.3f}')
big = max(st, key=lambda r: r['allcause'][0])
top = sorted(st, key=lambda r: r['cancer'][1] / r['cancer'][0])[-4:]
for r in top:
    g = W[W.state == r['state']].sort_values(['year', 'week'])
    x = g.cancer.to_numpy(float)
    t = np.arange(len(x))
    res = x - np.polyval(np.polyfit(t, x, 1), t)
    ym = g.groupby('year').cancer.mean()
    print(f'  cancer, {r["state"]}: ratio {r["cancer"][1] / r["cancer"][0]:.3f}; after removing a straight-line '
          f'trend {(res ** 2).sum() / (len(x) - 2) / x.mean():.3f}; yearly mean {ym.iloc[0]:.1f} (2014) to '
          f'{ym.iloc[-1]:.1f} (2019); all-cause mean {r["allcause"][0]:.1f}')
print(f'largest all-cause: {big["state"]} mean {big["allcause"][0]:.1f}, ratio {big["allcause"][1] / big["allcause"][0]:.2f}; '
      f'cancer mean {big["cancer"][0]:.1f} ratio {big["cancer"][1] / big["cancer"][0]:.2f}')
out['states'] = st

print('\n=== Part 6: dispersion test under the Poisson ===')
rej = []
for seed in range(30):
    g = np.random.default_rng(500 + seed)
    X = g.poisson(122.67, (2000, 313)).astype(float)
    m = X.mean(axis=1)
    stat = ((X - m[:, None]) ** 2).sum(axis=1) / m
    crit = sd._bisect(lambda c: sd.chi2_cdf(c, 312) - 0.95, 200, 500)
    rej.append((stat > crit).mean())
med, q1, q3 = sd.median_iqr(rej)
print(f'chi2(312) 95th percentile {crit:.2f}; rejection rate median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

print('\n=== Part 7: normal approximation ===')
N01 = NormalDist()
for lam_ in [0.7, 4, 25, 122.67]:
    x = math.floor(lam_ - 2 * math.sqrt(lam_))
    exact = pois(lam_, max(x, 0))[:x + 1].sum() if x >= 0 else 0.0
    approx = N01.cdf((x + 0.5 - lam_) / math.sqrt(lam_))
    xu = math.ceil(lam_ + 2 * math.sqrt(lam_))
    up = 1 - pois(lam_, xu)[:xu].sum()
    approx_u = 1 - N01.cdf((xu - 0.5 - lam_) / math.sqrt(lam_))
    print(f'lambda {lam_}: P(X <= {x}) exact {exact:.4f}, normal {approx:.4f}; '
          f'P(X >= {xu}) exact {up:.4f}, normal {approx_u:.4f}')

print('\n=== Part 8: a varying rate ===')
x = np.array(out['iowa']['allcause'])
m, v = x.mean(), x.var(ddof=1)
print(f'Iowa all-cause: Var(lambda) = var - mean = {v - m:.1f}; SD {math.sqrt(v - m):.1f}; '
      f'CV {math.sqrt(v - m) / m:.4f}; k = mean^2/(var - mean) = {m * m / (v - m):.1f}')
from scipy import stats  # noqa: E402
k, mu = 2.0, 10.0
vs, d5 = [], []
for seed in range(30):
    g = np.random.default_rng(900 + seed)
    lam_i = g.gamma(k, mu / k, 200_000)
    X = g.poisson(lam_i)
    vs.append(X.var())
    d5.append((X == 5).mean())
nb = stats.nbinom(k, k / (k + mu))
med, q1, q3 = sd.median_iqr(vs)
print(f'gamma-Poisson k = 2, mean 10: variance median {med:.2f} (IQR {q1:.2f} to {q3:.2f}); '
      f'mean + mean^2/k = {mu + mu * mu / k:.2f}; nbinom var {nb.var():.2f}')
med, q1, q3 = sd.median_iqr(d5)
print(f'  P(X = 5) simulated median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); nbinom {nb.pmf(5):.4f}; '
      f'Poisson(10) {dd.poisson_pmf([5], 10)[0]:.4f}')

print('\n=== Part 9: numbers for the check questions ===')
lam10 = 10 * 0.61
print(f'one corps over ten years at 0.61 a year: lambda = {lam10:.2f}; P(no death) = {math.exp(-lam10):.4f}; '
      f'SD {math.sqrt(lam10):.3f}')
rate = 2.0
cond = []
for seed in range(30):
    g = np.random.default_rng(1200 + seed)
    T = g.exponential(1 / rate, 200_000)
    cond.append((T > 1.5).sum() / (T > 1).sum())
med, q1, q3 = sd.median_iqr(cond)
print(f'memoryless, rate 2: P(T > 1.5 | T > 1) exact {math.exp(-rate * 0.5):.4f}; '
      f'simulated median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); P(T > 0.5) = {math.exp(-rate * 0.5):.4f}')
print(f'Iowa all-cause predicted ratio 1 + c^2 mu: {1 + (math.sqrt(v - m) / m) ** 2 * m:.3f}')
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
m_ia, v_ia = m, v                                   # Iowa all-cause mean and variance (Part 8)
# General claims completed in the body, checked on small cases.
for lam_ in [0.3, 0.61, 0.7, 4, 6.1, 25]:
    kk = np.arange(int(lam_ * 4 + 80))
    f = pois(lam_, len(kk) - 1)
    assert abs((kk * (kk - 1) * (kk - 2) * f).sum() - lam_ ** 3) < 1e-9          # third factorial moment
    assert abs(((kk - lam_) ** 3 * f).sum() - lam_) < 1e-9                       # third central moment
    assert abs((kk ** 3 * f).sum() - (lam_ ** 3 + 3 * lam_ ** 2 + lam_)) < 1e-8
    mode = int(np.argmax(f))
    assert mode == math.floor(lam_) or (lam_ == int(lam_) and mode == lam_ - 1)  # mode
f4b = pois(4, 30)
assert abs(f4b[3] - f4b[4]) < 1e-15
# Total variation: half the sum of absolute differences = the largest difference over events;
# and Le Cam's bound TV <= n p^2.
for nn in [5, 20, 100, 1000]:
    B = pr.binom_pmf(nn, 0.7 / nn)
    Pp = pois(0.7, nn)
    Pp[-1] += 1 - Pp.sum()                          # lump the Poisson tail beyond n into one cell
    d = B - Pp
    tv_half = 0.5 * np.abs(d).sum()
    assert abs(d[d > 0].sum() - tv_half) < 1e-12 and abs(-d[d < 0].sum() - tv_half) < 1e-12
    assert tv_half <= nn * (0.7 / nn) ** 2
    assert 0.72 <= tv_half / (nn * (0.7 / nn) ** 2 / 2) <= 0.79          # "between 72% and 79% of n p^2 / 2"
# Pooled zeros: the average of exp(-lambda_i) is at least exp(-mean lambda), on the 14 corps' own means.
lam_c = Xc.mean(axis=0)
assert round(float(np.exp(-lam_c).mean()), 4) == 0.5126 and round(math.exp(-lam_c.mean()), 4) == 0.4966
# The negative binomial pmf derived on the page, against scipy and against the mixing integral (k = 2, theta = 5).
k_nb, th_nb = 2.0, 5.0
nb_page = lambda x_: (math.gamma(x_ + k_nb) / (math.factorial(x_) * math.gamma(k_nb))            # noqa: E731
                      * (1 / (1 + th_nb)) ** k_nb * (th_nb / (1 + th_nb)) ** x_)
lgrid = np.linspace(0, 400, 4_000_001)
for x_ in (0, 1, 5, 12):
    integrand = (np.exp(-lgrid) * lgrid ** x_ / math.factorial(x_)
                 * lgrid ** (k_nb - 1) * np.exp(-lgrid / th_nb) / (math.gamma(k_nb) * th_nb ** k_nb))
    assert abs(np.trapezoid(integrand, lgrid) - nb_page(x_)) < 1e-8
    assert abs(nb_page(x_) - stats.nbinom(k_nb, 1 / (1 + th_nb)).pmf(x_)) < 1e-12
assert round(nb_page(5), 4) == 0.0670
# The index of dispersion for the small horse-kick counts, by simulation given the total number of deaths:
# each death equally likely to fall in any corps-year (30 seeds x 20,000 tables).
# Given the total, the statistic is a function of the whole number sum x^2, so the comparison is exact.
sim_p = {}
for n_u, d_tot, ssq_obs in [(200, 122, 196), (280, 196, 350)]:
    ps_, gt_ = [], []
    for seed in range(30):
        gq = np.random.default_rng(3000 + n_u + seed)
        tab = gq.multinomial(d_tot, np.full(n_u, 1 / n_u), size=20_000)
        ssq = (tab ** 2).sum(axis=1)
        ps_.append((ssq >= ssq_obs).mean())
        gt_.append((ssq > ssq_obs).mean())
    medp, q1p, q3p = sd.median_iqr(ps_)
    stat_obs = (ssq_obs - d_tot ** 2 / n_u) / (d_tot / n_u)
    print(f'dispersion test given the total, {n_u} corps-years, {d_tot} deaths: chi2 = {stat_obs:.2f}; '
          f'P(chi2 >= observed) median {medp:.3f} (IQR {q1p:.3f} to {q3p:.3f}); P(chi2 > observed) median {np.median(gt_):.3f}')
    sim_p[n_u] = medp
assert round(sim_p[200], 2) == 0.50 and round(sim_p[280], 2) == 0.16
print(f'14 corps: average of exp(-lambda_i) = {np.exp(-lam_c).mean():.4f} >= exp(-0.70) = {math.exp(-lam_c.mean()):.4f}')
# Sums of three independent Poisson counts by convolution.
c3 = np.convolve(np.convolve(pois(0.5, 40), pois(1.2, 40)), pois(2.0, 40))[:41]
assert np.allclose(c3, pois(3.7, 40), atol=1e-12)
# The Poisson process equations: P_k(t) = e^{-lt}(lt)^k/k! satisfies P_k' = -l P_k + l P_{k-1}.
lr, t0, hh = 2.0, 0.8, 1e-6
for kq in range(0, 6):
    Pk = lambda t, k_=kq: math.exp(-lr * t) * (lr * t) ** k_ / math.factorial(k_)  # noqa: E731
    deriv = (Pk(t0 + hh) - Pk(t0 - hh)) / (2 * hh)
    prev = math.exp(-lr * t0) * (lr * t0) ** (kq - 1) / math.factorial(kq - 1) if kq else 0.0
    assert abs(deriv - (-lr * Pk(t0) + lr * prev)) < 1e-6
# Mean of the exponential waiting time by numerical integration, rate 2.
tt = (np.arange(4_000_000) + 0.5) * 1e-5
assert abs((tt * 2 * np.exp(-2 * tt)).sum() * 1e-5 - 0.5) < 1e-6
# Gamma moments: shape k, scale theta: mean k theta, variance k theta^2 (scipy).
gk = stats.gamma(2.0, scale=5.0)
assert abs(gk.mean() - 10) < 1e-12 and abs(gk.var() - 50) < 1e-12

print('-- Worked problems')
# Problem 1: 20 people, each with probability 0.035: two or more events, binomial and Poisson.
B20 = pr.binom_pmf(20, 0.035)
P07 = pois(0.7, 60)
b_ge2, p_ge2 = 1 - B20[0] - B20[1], 1 - P07[0] - P07[1]
tv20 = 0.5 * (np.abs(B20 - P07[:21]).sum() + P07[21:].sum())
print(f'P1: 0.965^20 = {0.965 ** 20:.4f}; 20(0.035)0.965^19 = {B20[1]:.4f}; binomial P(X>=2) = {b_ge2:.4f}; '
      f'e^-0.7 = {math.exp(-0.7):.4f}; 0.7e^-0.7 = {0.7 * math.exp(-0.7):.4f}; Poisson P(X>=2) = {p_ge2:.4f}; '
      f'difference {p_ge2 - b_ge2:.4f}; TV {tv20:.4f}; n p^2 = {20 * 0.035 ** 2:.4f}')
assert round(B20[0], 4) == 0.4904 and round(B20[1], 4) == 0.3557 and round(b_ge2, 4) == 0.1539
assert round(P07[0], 4) == 0.4966 and round(P07[1], 4) == 0.3476 and round(p_ge2, 4) == 0.1558
assert round(p_ge2 - b_ge2, 4) == 0.0019 and round(tv20, 4) == 0.0090 and round(20 * 0.035 ** 2, 4) == 0.0245
# Problem 2: the ten corps: two or more deaths in a corps-year; index of dispersion by hand.
cnt10 = np.array([109, 65, 22, 3, 1])
vals = np.arange(5)
n10, s1, s2 = cnt10.sum(), (vals * cnt10).sum(), (vals ** 2 * cnt10).sum()
p0, p1 = math.exp(-0.61), 0.61 * math.exp(-0.61)
ss = s2 - s1 ** 2 / n10
print(f'P2: e^-0.61 = {p0:.4f}; 0.61 e^-0.61 = {p1:.4f}; P(X>=2) = {1 - p0 - p1:.4f}; expected of 200: '
      f'{200 * (1 - p0 - p1):.1f}; observed {cnt10[2:].sum()}')
print(f'P2: n = {n10}; sum x = {s1}; sum x^2 = {s2}; sum of squares {ss:.2f}; s^2 = {ss / (n10 - 1):.4f}; '
      f'chi2 = {ss / (s1 / n10):.2f}')
assert n10 == 200 and s1 == 122 and s2 == 196 and round(ss, 2) == 121.58
assert round(p0, 4) == 0.5434 and round(p1, 4) == 0.3314 and round(1 - p0 - p1, 4) == 0.1252
assert round(200 * (1 - p0 - p1), 1) == 25.0 and cnt10[2:].sum() == 26
assert round(ss / (n10 - 1), 4) == 0.6110 and round(ss / (s1 / n10), 2) == 199.31
# Problem 3: a Poisson process at 2 per hour.
P3 = pois(3.0, 10)
P2_ = pois(2.0, 10)
a3 = 1 - P3[:3].sum()
print(f'P3: e^-3 = {math.exp(-3):.6f}; P(N(1.5) >= 3) = {a3:.4f}; P(T > 0.75) = e^-1.5 = {math.exp(-1.5):.4f}; '
      f'median wait ln2/2 = {math.log(2) / 2:.4f} h = {60 * math.log(2) / 2:.1f} min; '
      f'e^-2 = {math.exp(-2):.6f}; P(Poisson(2) >= 3) = {1 - P2_[:3].sum():.4f}')
assert round(a3, 4) == 0.5768 and round(math.exp(-1.5), 4) == 0.2231
assert round(math.log(2) / 2, 4) == 0.3466 and round(60 * math.log(2) / 2, 1) == 20.8
assert round(1 - P2_[:3].sum(), 4) == 0.3233
assert round(math.exp(-3) * 8.5, 4) == 0.4232 and round(math.exp(-2) * 5, 4) == 0.6767
# Problem 4: California all-cause deaths.
mc, vc = big['allcause']
ratio_c = vc / mc
varl = vc - mc
c_ca = math.sqrt(varl) / mc
c_ia = math.sqrt(v_ia - m_ia) / m_ia
print(f'P4: {big["state"]} mean {mc:.1f}; variance {vc:.0f}; ratio {ratio_c:.2f}; Var(Lambda) = {varl:.0f}; '
      f'SD {math.sqrt(varl):.1f}; c = {c_ca:.4f}; Poisson SD {math.sqrt(mc):.1f}; actual SD {math.sqrt(vc):.1f}; '
      f'k = {mc * mc / varl:.1f}; ratio with Iowa c ({c_ia:.4f}): {1 + c_ia ** 2 * mc:.2f}')
assert big['state'] == 'California' and round(mc, 1) == 5027.7 and round(ratio_c, 2) == 35.58
assert round(ratio_c, 3) == 35.578
assert round(vc) == 178879 and round(varl) == 173851 and round(math.sqrt(varl), 1) == 417.0
assert round(c_ca, 4) == 0.0829 and round(c_ia, 4) == 0.0707
assert round(math.sqrt(mc), 1) == 70.9 and round(math.sqrt(vc), 1) == 422.9
assert round(mc * mc / varl, 1) == 145.4 and round(1 + c_ia ** 2 * mc, 2) == 26.12
print('reference pass checks passed')
