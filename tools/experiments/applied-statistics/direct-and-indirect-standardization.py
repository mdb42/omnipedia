"""Numbers for the MTH 645 article direct-and-indirect-standardization.

Part 1: published crude and age-adjusted death rates, 2021, for Maine, Alaska, Florida and Utah
  (Murphy et al., 2024, Table 17), with the share of each population aged 65 and over (Census
  Vintage 2021).
Part 2: direct standardization worked on U.S. deaths, 2007 and 2013 (CDC WONDER): age-specific
  rates, 2000 standard weights, products, adjusted rates (checked against Murphy et al., 2024,
  Table 6), the crude rates, and the shares aged 65 and over.
Part 3: the reversal: every age-specific rate fell from 2007 to 2013, the crude rate rose; the
  adjusted rate falls under every standard (five published standards and the two years' own
  populations).
Part 4: the choice of standard when age-specific changes diverge: 2010 vs 2019 under the same
  seven standards; the drug-induced death rates at ages 25-44 (Murphy et al., 2024, Table 6) as a
  share of the rise in all-cause rates there; and the size of the 2019 adjusted rate under the 1940 and 2000 standards.
Part 5: precision of a directly standardized rate: variance, normal interval for 2013; the
  z test for 2007 vs 2013; and a seeded simulation of small populations with Alaska's age
  structure and the U.S. 2019 age-specific rates (populations of 2,000, 5,000 and 20,000;
  30 seeds x 10,000 replicates): coverage and width of the normal and Fay-Feuer gamma intervals
  (gamma quantiles from scipy.special.gammaincinv, checked against ratedata.gamma_ppf).
Part 6: indirect standardization of the four states against U.S. 2021 rates: expected deaths,
  SMR with exact and log-normal 95% intervals, indirectly standardized rate; ratio of SMRs vs
  ratio of directly adjusted rates for Maine and Alaska.
Writes data/direct-and-indirect-standardization.json for the figure script.

Run: python tools/experiments/applied-statistics/direct-and-indirect-standardization.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import ratedata as rd  # noqa: E402

SLUG = 'direct-and-indirect-standardization'
Z = sd.z(0.975)
W2000 = rd.STD2000 / rd.STD2000.sum()
out = {}

print('=== Part 1: four states, 2021 (published) ===')
pops = {}
for s, v in rd.STATES_2021.items():
    single = rd.state_population_2021(s)
    pops[s] = single
    print(f'{s:8}: deaths {v["deaths"]:>7,}; crude {v["crude"]:7.1f}; adjusted {v["adjusted"]:6.1f}; '
          f'65+ {single[65:].sum() / single.sum():.4f}; adjusted/crude {v["adjusted"] / v["crude"]:.3f}')
out['states'] = {s: dict(rd.STATES_2021[s], old=float(pops[s][65:].sum() / pops[s].sum()))
                 for s in rd.STATES_2021}

print('\n=== Part 2: direct standardization, 2007 and 2013 ===')
U = rd.us_deaths_by_age(range(1999, 2021))


def crude(y):
    d, p, ns = U[y]
    return (d.sum() + ns) / p.sum() * 1e5


def adj(y, w):
    d, p, _ = U[y]
    if len(w) == 10:
        d, p = rd.to10(d), rd.to10(p)
    return float(np.sum(w * d / p)) * 1e5


tab = {}
for y in (2007, 2013):
    d, p, ns = U[y]
    r = d / p * 1e5
    tab[y] = r
    print(f'{y}: deaths {d.sum() + ns:,.0f} (age not stated {ns}); population {p.sum():,.0f}; '
          f'crude {crude(y):.2f}; adjusted {adj(y, W2000):.2f}; published {rd.NVSR_US[y]}; '
          f'65+ share {p[8:].sum() / p.sum():.4f}; 85+ share {p[10] / p.sum():.4f}')
print(f'{"age":>6} {"w2000":>9} {"r2007":>9} {"w*r":>7} {"r2013":>9} {"w*r":>7} {"ratio":>6}')
for i, a in enumerate(rd.AGES):
    print(f'{a:>6} {W2000[i]:9.6f} {tab[2007][i]:9.1f} {W2000[i] * tab[2007][i]:7.2f} '
          f'{tab[2013][i]:9.1f} {W2000[i] * tab[2013][i]:7.2f} {tab[2013][i] / tab[2007][i]:6.3f}')
print(f'crude change {100 * (crude(2013) / crude(2007) - 1):+.2f}%; adjusted change '
      f'{100 * (adj(2013, W2000) / adj(2007, W2000) - 1):+.2f}%')
# the six-decimal weights of Klein and Schoenborn (2001, Table 2, Distribution #1)
W_KS = np.array([0.013818, 0.055317, 0.145565, 0.138646, 0.135573, 0.162613, 0.134834, 0.087247,
                 0.066037, 0.044842, 0.015508])
print(f'with the six-decimal weights: 2007 {adj(2007, W_KS):.2f}, 2013 {adj(2013, W_KS):.2f} '
      f'(sum of weights {W_KS.sum():.6f})')
out['y0713'] = dict(r2007=tab[2007].tolist(), r2013=tab[2013].tolist(), w=W2000.tolist(),
                    crude=[crude(2007), crude(2013)], adj=[adj(2007, W2000), adj(2013, W2000)])

print('\n=== Part 3: the reversal under every standard ===')
ratios = tab[2013] / tab[2007]
print(f'all 11 age-specific rates fell: {bool(np.all(ratios < 1))}; ratios from {ratios.min():.3f} '
      f'to {ratios.max():.3f}')
std = rd.standards()
for y in (2007, 2010):
    p = U[y][1]
    std[f'US population {y}'] = (p / p.sum(), 11)
for y in (2013, 2019):
    p = U[y][1]
    std[f'US population {y}'] = (p / p.sum(), 11)
for name in ['US 2000', 'US 1940', 'WHO World', 'Segi world', 'European',
             'US population 2007', 'US population 2013']:
    w, _ = std[name]
    a0, a1 = adj(2007, w), adj(2013, w)
    print(f'  {name:20}: 2007 {a0:7.1f}  2013 {a1:7.1f}  change {100 * (a1 / a0 - 1):+6.2f}%')
# the crude rate is the adjusted rate with each year's own population as the standard
print(f'  check: 2013 standardized to its own population {adj(2013, std["US population 2013"][0]):.2f} '
      f'vs crude with age stated {U[2013][0].sum() / U[2013][1].sum() * 1e5:.2f}')

print('\n=== Part 4: choice of standard, 2010 vs 2019 ===')
r10 = U[2010][0] / U[2010][1] * 1e5
r19 = U[2019][0] / U[2019][1] * 1e5
for a, x, y in zip(rd.AGES, r10, r19):
    print(f'  {a:>6}: 2010 {x:9.1f}  2019 {y:9.1f}  ratio {y / x:.3f}')
# drug-induced death rates per 100,000 (Murphy et al., 2024, Table 6), 2010 and 2019
DRUG = {'25-34': (19.2, 36.9), '35-44': (21.7, 42.3)}
for a, (x0, x1) in DRUG.items():
    i = rd.AGES.index(a)
    print(f'  drug-induced {a}: {x0} -> {x1} (+{x1 - x0:.1f}); all causes {r10[i]:.1f} -> {r19[i]:.1f} '
          f'(+{r19[i] - r10[i]:.1f}); share of the rise {(x1 - x0) / (r19[i] - r10[i]):.2f}')
print(f'crude 2010 {crude(2010):.2f}, 2019 {crude(2019):.2f}, change {100 * (crude(2019) / crude(2010) - 1):+.2f}%')
rows = []
for name in ['US 2000', 'US 1940', 'WHO World', 'Segi world', 'European',
             'US population 2010', 'US population 2019']:
    w, ng = std[name]
    a0, a1 = adj(2010, w), adj(2019, w)
    rows.append((name, a0, a1, 100 * (a1 / a0 - 1)))
    print(f'  {name:20}: 2010 {a0:7.1f}  2019 {a1:7.1f}  change {100 * (a1 / a0 - 1):+6.2f}%')
# a younger standard: weight only ages under 55 (illustration: the U.S. 2000 standard truncated)
wy = W2000.copy()
wy[7:] = 0
wy /= wy.sum()
print(f'  US 2000 restricted to ages under 55: 2010 {adj(2010, wy):.1f}, 2019 {adj(2019, wy):.1f}, '
      f'change {100 * (adj(2019, wy) / adj(2010, wy) - 1):+.2f}%')
out['standards'] = {name: std[name][0].tolist() for name in ['US 2000', 'US 1940', 'WHO World',
                                                              'Segi world', 'European']}
out['y1019'] = dict(ratio=(r19 / r10).tolist(), rows=rows)
w40 = std['US 1940'][0]
print(f'2019 adjusted: 2000 standard {adj(2019, W2000):.4f} (published {rd.NVSR_US[2019][1]}); 1940 standard {adj(2019, w40):.1f}; '
      f'ratio {adj(2019, W2000) / adj(2019, w40):.2f}')
for name in ['US 2000', 'US 1940', 'WHO World', 'Segi world', 'European']:
    w, ng = std[name]
    old = w[-3:].sum()
    print(f'  {name:12} weight on 65+: {old:.4f}; on 85+: {w[-1]:.4f}')

print('\n=== Part 5: precision ===')
for y in (2007, 2013):
    d, p, _ = U[y]
    res = rd.dsr(d, p, W2000)
    print(f'{y}: DSR {res["rate"] * 1e5:.2f}, SE {res["se"] * 1e5:.3f}, normal 95% '
          f'({res["normal"][0] * 1e5:.2f}, {res["normal"][1] * 1e5:.2f}), gamma '
          f'({res["gamma"][0] * 1e5:.2f}, {res["gamma"][1] * 1e5:.2f}); x^2/v = {res["rate"] ** 2 / res["var"]:,.0f}')
a7 = rd.dsr(*U[2007][:2], W2000)
a13 = rd.dsr(*U[2013][:2], W2000)
zst = (a7['rate'] - a13['rate']) / math.sqrt(a7['var'] + a13['var'])
print(f'z for 2007 vs 2013 = {zst:.1f}')
# small populations with Alaska's age structure and the U.S. 2019 rates
ak = rd.group_ages(pops['Alaska'])
true_r = U[2019][0] / U[2019][1]
truth = float(np.sum(W2000 * true_r))
print(f'true adjusted rate {truth * 1e5:.2f}')
# Vectorized gamma quantile for the simulation (scipy.special.gammaincinv), checked here
# against the bisection quantile of ratedata.
from scipy.special import gammaincinv  # noqa: E402
for a_, p_ in [(3.7, 0.025), (40.2, 0.975), (512.0, 0.5)]:
    assert abs(gammaincinv(a_, p_) - rd.gamma_ppf(p_, a_)) < 1e-8 * max(1, a_)
sim = {}
for N in (2_000, 5_000, 20_000):
    n = ak / ak.sum() * N
    mu = n * true_r
    print(f'N = {N:,}: expected deaths {mu.sum():.1f}; by group ' + ' '.join(f'{m:.2f}' for m in mu))
    cn, cg, wn, wg, below = [], [], [], [], []
    for seed in range(30):
        g = np.random.default_rng(1000 + seed)
        D = g.poisson(mu, size=(10_000, 11)).astype(float)
        x = (W2000 * D / n).sum(axis=1)
        v = (W2000 ** 2 * D / n ** 2).sum(axis=1)
        k = float(np.max(W2000 / n))
        lo_n, hi_n = x - Z * np.sqrt(v), x + Z * np.sqrt(v)
        pos = x > 0
        lo_g = np.zeros_like(x)
        lo_g[pos] = v[pos] / x[pos] * gammaincinv(x[pos] ** 2 / v[pos], 0.025)
        hi_g = (v + k * k) / (x + k) * gammaincinv((x + k) ** 2 / (v + k * k), 0.975)
        cn.append(np.mean((lo_n <= truth) & (truth <= hi_n)))
        cg.append(np.mean((lo_g <= truth) & (truth <= hi_g)))
        wn.append(np.mean(hi_n - lo_n) * 1e5)
        wg.append(np.mean(hi_g - lo_g) * 1e5)
        below.append(np.mean(lo_n < 0))
        if N == 5_000 and seed == 0:
            i0 = 0
            print(f'  worked replicate (seed 1000, first draw): deaths {D[i0].astype(int).tolist()}, '
                  f'DSR {x[i0] * 1e5:.1f}, SE {math.sqrt(v[i0]) * 1e5:.1f}, normal ({lo_n[i0] * 1e5:.1f}, '
                  f'{hi_n[i0] * 1e5:.1f}), gamma ({lo_g[i0] * 1e5:.1f}, {hi_g[i0] * 1e5:.1f}); '
                  f'crude {D[i0].sum() / N * 1e5:.1f}; k = {k * 1e5:.1f} per 100,000')
    res = {}
    for nm, arr in [('normal', cn), ('gamma', cg), ('width_normal', wn), ('width_gamma', wg),
                    ('neg_lower', below)]:
        m_, q1, q3 = sd.median_iqr(arr)
        res[nm] = (m_, q1, q3)
    sim[N] = res
    print(f'  coverage normal {res["normal"][0]:.4f} ({res["normal"][1]:.4f}-{res["normal"][2]:.4f}); '
          f'gamma {res["gamma"][0]:.4f} ({res["gamma"][1]:.4f}-{res["gamma"][2]:.4f}); mean width normal '
          f'{res["width_normal"][0]:.0f}, gamma {res["width_gamma"][0]:.0f}; share of normal lower limits < 0 '
          f'{res["neg_lower"][0]:.4f}')
out['sim'] = {str(k): v for k, v in sim.items()}

print('\n=== Part 6: indirect standardization against U.S. 2021 ===')
pus = rd.group_ages(rd.us_population_2021())
R = rd.US2021_DEATHS / pus
Rs = rd.US2021_TOTAL_DEATHS / rd.US2021_POP
print(f'U.S. 2021 crude {Rs * 1e5:.2f}; age-specific (per 100,000): ' + ' '.join(f'{x * 1e5:.1f}' for x in R))
smr = {}
for s, v in rd.STATES_2021.items():
    n = rd.group_ages(pops[s])
    e_i = n * R
    E, O = e_i.sum(), v['deaths']
    S = O / E
    lo, hi = rd.poisson_ci(O)
    se_log = 1 / math.sqrt(O)
    smr[s] = dict(O=O, E=float(E), smr=S, lo=lo / E, hi=hi / E, cmf=v['adjusted'] / rd.US2021_PUBLISHED['adjusted'])
    print(f'{s:8}: O = {O:,}; E = {E:,.1f}; SMR = {S:.4f}; exact 95% ({lo / E:.4f}, {hi / E:.4f}); '
          f'log-normal ({S * math.exp(-Z * se_log):.4f}, {S * math.exp(Z * se_log):.4f}); '
          f'ISR = SMR x {Rs * 1e5:.1f} = {S * Rs * 1e5:.1f}; adjusted/US adjusted = {smr[s]["cmf"]:.4f}')
    if s in ('Maine', 'Alaska'):
        print('   expected by group: ' + ' '.join(f'{x:.1f}' for x in e_i))
print(f'Maine/Alaska: ratio of SMRs {smr["Maine"]["smr"] / smr["Alaska"]["smr"]:.4f}; ratio of adjusted '
      f'rates {rd.STATES_2021["Maine"]["adjusted"] / rd.STATES_2021["Alaska"]["adjusted"]:.4f}; ratio of crude '
      f'{rd.STATES_2021["Maine"]["crude"] / rd.STATES_2021["Alaska"]["crude"]:.4f}')
print(f'Florida/Utah: ratio of SMRs {smr["Florida"]["smr"] / smr["Utah"]["smr"]:.4f}; ratio of adjusted '
      f'{rd.STATES_2021["Florida"]["adjusted"] / rd.STATES_2021["Utah"]["adjusted"]:.4f}')
# a small-count SMR: 12 observed against 7.5 expected (illustration)
O, E = 12, 7.5
lo, hi = rd.poisson_ci(O)
print(f'small SMR: O = {O}, E = {E}: SMR {O / E:.3f}, exact ({lo / E:.3f}, {hi / E:.3f}), log-normal '
      f'({O / E * math.exp(-Z / math.sqrt(O)):.3f}, {O / E * math.exp(Z / math.sqrt(O)):.3f})')
# exact two-sided Poisson test of SMR = 1: P(D >= 12 | mu = 7.5), doubled
p_up = 1 - sum(math.exp(-E) * E ** k / math.factorial(k) for k in range(O))
print(f'  P(D >= {O} | mu = {E}) = {p_up:.4f}; doubled {2 * p_up:.4f}')
out['smr'] = smr

sd.save(SLUG, out)
