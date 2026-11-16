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

print('\n== Reference pass (Nov 2026)')
# Example (lower at every age, higher crude rate): two hypothetical populations, rates per 1,000.
aA, rA = np.array([0.4, 0.6]), np.array([1.0, 10.0])
aB, rB = np.array([0.9, 0.1]), np.array([2.0, 12.0])
print(f'  two-group example: crude A {aA @ rA:.1f}, crude B {aB @ rB:.1f}; with equal weights: A '
      f'{0.5 * rA.sum():.1f}, B {0.5 * rB.sum():.1f}')
# (The two-group example is hand arithmetic on invented values; the print shows it.)
# Agreement with the figures NCHS published, to the precision published (Murphy et al., 2024,
# Tables 6 and 17). One exception, noted in the article: the 2019 adjusted rate computes to
# 715.2517 and NCHS publishes 715.2.
for y_ in (2007, 2010, 2013, 2019):
    assert round(crude(y_), 1) == rd.NVSR_US[y_][0], y_
for y_ in (2007, 2010, 2013):
    assert round(adj(y_, W2000), 1) == rd.NVSR_US[y_][1], y_
assert round(adj(2019, W2000), 4) == 715.2517 and abs(adj(2019, W2000) - rd.NVSR_US[2019][1]) < 0.06
# Every one of the seven standards shows a fall from 2007 to 2013.
for name_ in ['US 2000', 'US 1940', 'WHO World', 'Segi world', 'European',
              'US population 2007', 'US population 2013']:
    assert adj(2013, std[name_][0]) < adj(2007, std[name_][0]), name_
assert bool(np.all(tab[2013] < tab[2007]))
# The national intervals and their comparison.
assert round(a7['se'] * 1e5, 3) == 0.500 and round(a13['se'] * 1e5, 3) == 0.460 and round(zst, 1) == 63.8
assert round(a7['rate'] ** 2 / a7['var']) == 2405972
assert all(abs(a7['gamma'][i_] - a7['normal'][i_]) * 1e5 < 0.005 for i_ in (0, 1))
# Fay-Feuer reduces to the exact Poisson interval when the standard is the population itself.
for dd in ([0, 1, 0, 2, 4], [3, 9, 12, 20, 31]):
    dd = np.array(dd, float)
    nn = np.array([900.0, 1500.0, 700.0, 400.0, 250.0])
    res = rd.dsr(dd, nn, nn / nn.sum())
    lo_p, hi_p = rd.poisson_ci(int(dd.sum()))
    assert abs(res['rate'] - dd.sum() / nn.sum()) < 1e-15
    assert abs(res['gamma'][0] - lo_p / nn.sum()) < 1e-9 and abs(res['gamma'][1] - hi_p / nn.sum()) < 1e-9
# A ratio of two DSRs is a weighted average of the age-specific rate ratios (2013 over 2007).
r07, r13 = tab[2007], tab[2013]
wavg = np.sum(W2000 * r07 * (r13 / r07)) / np.sum(W2000 * r07)
print(f'  DSR 2013 / DSR 2007 = {adj(2013, W2000) / adj(2007, W2000):.4f}; weighted average of the ratios {wavg:.4f}; '
      f'ratios from {(r13 / r07).min():.3f} to {(r13 / r07).max():.3f}')
assert abs(wavg - adj(2013, W2000) / adj(2007, W2000)) < 1e-12 and round(wavg, 3) == 0.944
# Maine's expected deaths at 65 and over; Var(SMR) = O / E^2 = SMR^2 / O.
nM = rd.group_ages(pops['Maine'])
eM = nM * R
print(f'  Maine: share of expected deaths at 65+ {eM[8:].sum() / eM.sum():.3f}')
assert round(eM[8:].sum() / eM.sum(), 2) == 0.75
O_, E_ = 6208, smr['Alaska']['E']
for s_, want_ in (('Maine', (1.0004, 0.9855, 1.0154)), ('Alaska', (1.0604, 1.0342, 1.0871)),
                  ('Florida', (0.9338, 0.9303, 0.9374)), ('Utah', (0.9037, 0.8920, 0.9156))):
    assert (round(smr[s_]['smr'], 4), round(smr[s_]['lo'], 4), round(smr[s_]['hi'], 4)) == want_, s_
print(f'  Alaska: SE(SMR) = sqrt(O)/E = {math.sqrt(O_) / E_:.4f}; SMR +- 1.96 SE = '
      f'({O_ / E_ - Z * math.sqrt(O_) / E_:.4f}, {O_ / E_ + Z * math.sqrt(O_) / E_:.4f})')

print('  Worked problems')
# Problem 1: the replicate of 5,000 people, in full.
N5 = 5_000
n5 = ak / ak.sum() * N5
D5 = np.random.default_rng(1000).poisson(n5 * true_r, size=(10_000, 11))[0].astype(float)
assert D5.astype(int).tolist() == [0, 0, 0, 0, 1, 1, 3, 6, 6, 7, 4]
r5 = D5 / n5 * 1e5
print('  problem 1:   age       n_i  d_i   rate/100k   w_i      w_i r_i   (w_i/n_i)^2 d_i x 1e10')
for a_, n_, d_, r_, w_ in zip(rd.AGES, n5, D5, r5, W2000):
    print(f'    {a_:>6} {n_:9.1f} {d_:4.0f} {r_:11.1f} {w_:9.6f} {w_ * r_:9.2f} {(w_ / n_) ** 2 * d_ * 1e10:12.2f}')
res5 = rd.dsr(D5, n5, W2000)
x5, v5, k5 = res5['rate'], res5['var'], res5['k']
print(f'    DSR {x5 * 1e5:.1f}; variance x 1e10 {v5 * 1e10:.1f}; SE {math.sqrt(v5) * 1e5:.1f}; crude {D5.sum() / N5 * 1e5:.1f}; '
      f'x^2/v = {x5 ** 2 / v5:.1f}; scale v/x = {v5 / x5 * 1e5:.2f} per 100,000; G^-1(0.025) = {rd.gamma_ppf(0.025, x5 ** 2 / v5):.2f}')
print(f'    k = {k5 * 1e5:.2f} per 100,000 (w/n in the 85+ group, n = {n5[-1]:.1f}); upper shape '
      f'{(x5 + k5) ** 2 / (v5 + k5 ** 2):.1f}, scale {(v5 + k5 ** 2) / (x5 + k5) * 1e5:.2f}, G^-1(0.975) = '
      f'{rd.gamma_ppf(0.975, (x5 + k5) ** 2 / (v5 + k5 ** 2)):.2f}; gamma interval ({res5["gamma"][0] * 1e5:.1f}, '
      f'{res5["gamma"][1] * 1e5:.1f}); normal ({res5["normal"][0] * 1e5:.1f}, {res5["normal"][1] * 1e5:.1f})')
assert round(x5 * 1e5, 1) == 607.1 and round(math.sqrt(v5) * 1e5, 1) == 120.9 and round(k5 * 1e5, 1) == 33.7
assert int(np.argmax(W2000 / n5)) == 10
# Problem 2: the same replicate by indirect standardization against the U.S. 2019 rates.
E5 = float((n5 * true_r).sum())
O5 = int(D5.sum())
lo5, hi5 = rd.poisson_ci(O5)
crude19 = (U[2019][0].sum() + U[2019][2]) / U[2019][1].sum() * 1e5
print(f'  problem 2: O = {O5}, E = {E5:.2f}, SMR = {O5 / E5:.3f}, exact ({lo5 / E5:.3f}, {hi5 / E5:.3f}); counts '
      f'({lo5:.3f}, {hi5:.3f}); log-scale ({O5 / E5 * math.exp(-Z / math.sqrt(O5)):.3f}, '
      f'{O5 / E5 * math.exp(Z / math.sqrt(O5)):.3f}); ISR = SMR x {crude19:.1f} = {O5 / E5 * crude19:.1f}; '
      f'CMF = {x5 * 1e5:.1f} / {truth * 1e5:.2f} = {x5 / truth:.3f}')
assert O5 == 28 and round(E5, 1) == 32.3
assert (round(lo5 / E5, 3), round(hi5 / E5, 3)) == (0.576, 1.253)
assert (round(lo5, 3), round(hi5, 3)) == (18.606, 40.468)
# Why the adjusted rate is above the crude rate: the standard's weight at the oldest ages.
ak_share = ak / ak.sum()
print(f'    weight at 75 and over: standard {W2000[-2:].sum():.4f}, Alaska {ak_share[-2:].sum():.4f}; at 65 and over: '
      f'standard {W2000[-3:].sum():.4f}, Alaska {ak_share[-3:].sum():.4f}; at 65-74: standard {W2000[-3]:.4f}, '
      f'Alaska {ak_share[-3]:.4f}')
assert round(W2000[-2:].sum(), 3) == 0.060 and round(ak_share[-2:].sum(), 3) == 0.043
assert round(W2000[-3:].sum(), 3) == 0.126 and round(ak_share[-3:].sum(), 3) == 0.133
# The CMF's weights w_i R_i put more on ages 75 and over than the SMR's n_i R_i.
cw, sw = W2000 * true_r, n5 * true_r
print(f'    share of weight at 75 and over: CMF {cw[-2:].sum() / cw.sum():.3f}, SMR {sw[-2:].sum() / sw.sum():.3f}')
assert round(cw[-2:].sum() / cw.sum(), 2) == 0.56 and round(sw[-2:].sum() / sw.sum(), 2) == 0.41
assert round(W2000[-3], 3) == 0.066 and round(ak_share[-3], 3) == 0.091
# Problem 3: decomposition of the change in the crude rate, 2007 to 2013 (deaths of known age).
w07, w13 = U[2007][1] / U[2007][1].sum(), U[2013][1] / U[2013][1].sum()
c07, c13 = adj(2007, w07), adj(2013, w13)
mid_a, mid_b = adj(2013, w07), adj(2007, w13)
print(f'  problem 3: crude (known age) 2007 {c07:.2f}, 2013 {c13:.2f}, change {c13 - c07:+.2f}; '
      f'2013 rates on the 2007 population {mid_a:.2f}: rates {mid_a - c07:+.2f}, ages {c13 - mid_a:+.2f}; '
      f'2007 rates on the 2013 population {mid_b:.2f}: ages {mid_b - c07:+.2f}, rates {c13 - mid_b:+.2f}')
assert abs((mid_a - c07) + (c13 - mid_a) - (c13 - c07)) < 1e-9
assert abs((mid_b - c07) + (c13 - mid_b) - (c13 - c07)) < 1e-9
assert mid_a < c07 < c13 and c13 < mid_b
assert (round(c07, 2), round(c13, 2), round(mid_a, 2), round(mid_b, 2)) == (804.54, 821.46, 761.13, 867.81)
# Problem 4: three deaths where 1.2 are expected.
O3, E3 = 3, 1.2
p3 = 1 - sum(math.exp(-E3) * E3 ** j / math.factorial(j) for j in range(O3))
lo3, hi3 = rd.poisson_ci(O3)
print(f'  problem 4: SMR {O3 / E3:.2f}; P(0), P(1), P(2) = '
      + ', '.join(f'{math.exp(-E3) * E3 ** j / math.factorial(j):.4f}' for j in range(3))
      + f'; P(D >= 3) = {p3:.4f}; doubled {2 * p3:.4f}; exact counts ({lo3:.3f}, {hi3:.3f}); SMR interval '
      f'({lo3 / E3:.2f}, {hi3 / E3:.2f}); log-scale ({O3 / E3 * math.exp(-Z / math.sqrt(O3)):.2f}, '
      f'{O3 / E3 * math.exp(Z / math.sqrt(O3)):.2f})')
assert lo3 / E3 < 1 < hi3 / E3 and p3 > 0.025
# Derived figures quoted in the worked problems.
vt = (W2000 / n5) ** 2 * D5 * 1e10
assert round(vt[-2:].sum() / vt.sum(), 2) == 0.66 and D5[-2:].sum() == 11
print(f'    x + k = {(x5 + k5) * 1e5:.2f}; k^2 = {(k5 * 1e5) ** 2:.2f}; v + k^2 = {(v5 + k5 ** 2) * 1e10:.2f}')
assert round((x5 + k5) * 1e5, 1) == 640.9 and round((v5 + k5 ** 2) * 1e10, 1) == 15745.8
assert round((k5 * 1e5) ** 2, 1) == 1137.5 and round((res5['gamma'][1] - res5['normal'][1]) * 1e5) == 65
assert res5['normal'][0] < truth < res5['normal'][1] and res5['gamma'][0] < truth < res5['gamma'][1]
assert round(O5 / E5, 3) == 0.867 and round(x5 / truth, 3) == 0.849 and round(O5 / E5 * crude19, 1) == 754.0
assert round(100 * (mid_a / c07 - 1), 1) == -5.4 and round(100 * (c13 / mid_b - 1), 1) == -5.3
assert round(p3, 4) == 0.1205 and round(O3 / E3 * math.exp(-Z / math.sqrt(O3)) / (lo3 / E3), 2) > 1.5
