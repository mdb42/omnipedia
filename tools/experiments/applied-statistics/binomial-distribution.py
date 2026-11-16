"""Numbers for the MTH 645 article binomial-distribution.

Part 1: a random variable from data. K = number of an adult's three systolic readings of at
  least 130 mm Hg, among the NHANES 2017-2018 adults (descdata) with all three readings:
  pmf, CDF, mean and variance by the definitions.
Part 2: X = number of obese adults among 10 drawn with replacement from the 5,107 adults of
  probdata (p = 2,099/5,107, SAS zeros read as zeros): pmf, CDF, mean, variance, mode,
  selected probabilities, and
  the mean and variance of X by direct summation; simulation check (30 seeds x 100,000
  samples of 10): median and IQR of the simulated P(X = 4), mean and variance.
Part 3: shapes: pmfs for n = 10 with p = 0.1, 0.4110, 0.9, and n = 40 with p = 0.4110;
  skewness (1 - 2p)/sqrt(np(1-p)).
Part 4: the conditions failing.
  (a) dependence within a person: K of Part 1 against Binomial(3, p) with p the share of all
      readings that are >= 130; variance and intraclass correlation implied.
  (b) clustering by location: 10 adults drawn with replacement from one survey location
      (masked variance pseudo-PSU, SDMVSTRA x SDMVPSU, 30 locations) chosen at random,
      against 10 drawn from all adults: exact mixture pmf, variance n p(1-p) + n(n-1) Var(P),
      P(X = 0), P(X >= 7); simulation check (30 seeds x 20,000).
  (c) unequal p without dependence: hypertension in 4 adults aged 18-39, 3 aged 40-59 and
      3 aged 60+ (each drawn with replacement within its group): exact pmf by convolution,
      variance sum p_i(1-p_i) against the binomial with the average p.
Writes data/binomial-distribution.json for the figure script.

Run: python tools/experiments/applied-statistics/binomial-distribution.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import distdata  # noqa: E402
distdata.fix_sas_zeros()
import descdata  # noqa: E402
import probdata as pdat  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'binomial-distribution'
out = {}

print('=== Part 1: K = readings >= 130 among three ===')
D = descdata.nhanes_describe()
three = D[['sbp1', 'sbp2', 'sbp3']].dropna().to_numpy()
K = (three >= 130).sum(axis=1)
nK = len(K)
cnt = np.bincount(K, minlength=4)
pmfK = cnt / nK
EK = (np.arange(4) * pmfK).sum()
EK2 = (np.arange(4) ** 2 * pmfK).sum()
VK = EK2 - EK ** 2
print(f'adults with three readings: {nK}; counts {cnt.tolist()}; pmf {np.round(pmfK, 4).tolist()}')
print(f'CDF {np.round(np.cumsum(pmfK), 4).tolist()}')
print(f'E[K] = {EK:.4f}; E[K^2] = {EK2:.4f}; Var(K) = {VK:.4f}; SD = {math.sqrt(VK):.4f}; '
      f'Var by definition = {(((np.arange(4) - EK) ** 2) * pmfK).sum():.4f}')
pread = (three >= 130).mean()
print(f'share of all {three.size} readings >= 130: {pread:.4f}; 3p = {3 * pread:.4f}')
out['K'] = {'n': int(nK), 'counts': cnt.tolist(), 'p': pread}

print('\n=== Part 2: obese among 10 ===')
R = pdat.nhanes_risk()
N = len(R)
nob = int(R.obese.sum())
p = nob / N
n = 10
pmf = pr.binom_pmf(n, p)
cdf = np.cumsum(pmf)
print(f'N = {N}; obese {nob}; p = {p:.4f}')
for x in range(n + 1):
    print(f'  x = {x:2d}: C(10,x) = {math.comb(n, x):3d}  P = {pmf[x]:.4f}  F = {cdf[x]:.4f}')
mean = (np.arange(n + 1) * pmf).sum()
var = ((np.arange(n + 1) - mean) ** 2 * pmf).sum()
print(f'sum of pmf = {pmf.sum():.12f}')
print(f'mean by sum {mean:.4f}, np = {n * p:.4f}; var by sum {var:.4f}, np(1-p) = {n * p * (1 - p):.4f}; '
      f'SD {math.sqrt(n * p * (1 - p)):.4f}')
print(f'mode: (n+1)p = {(n + 1) * p:.4f}, argmax = {int(np.argmax(pmf))}')
print(f'P(X = 4) = {pmf[4]:.4f}; P(X <= 2) = {cdf[2]:.4f}; P(X >= 7) = {1 - cdf[6]:.4f}; '
      f'P(3 <= X <= 5) = {pmf[3:6].sum():.4f}; P(X = 0) = {pmf[0]:.4f}')
print(f'one specific order (first four obese, rest not): p^4 (1-p)^6 = {p ** 4 * (1 - p) ** 6:.6f}')
ob = R.obese.to_numpy()
sim4, simm, simv = [], [], []
for seed in range(30):
    g = np.random.default_rng(seed)
    X = ob[g.integers(0, N, (100_000, n))].sum(axis=1)
    sim4.append((X == 4).mean())
    simm.append(X.mean())
    simv.append(X.var())
for name, v in [('P(X=4)', sim4), ('mean', simm), ('var', simv)]:
    med, q1, q3 = sd.median_iqr(v)
    print(f'  simulated {name}: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')
out['obese'] = {'N': N, 'k': nob, 'p': p, 'pmf': pmf.tolist()}

print('\n=== Part 3: shapes ===')
shapes = []
for nn, pp in [(10, 0.1), (10, p), (10, 0.9), (40, p)]:
    sk = (1 - 2 * pp) / math.sqrt(nn * pp * (1 - pp))
    f = pr.binom_pmf(nn, pp)
    print(f'n = {nn}, p = {pp:.4f}: mean {nn * pp:.3f}, SD {math.sqrt(nn * pp * (1 - pp)):.3f}, '
          f'skewness {sk:.3f}, mode {int(np.argmax(f))}')
    shapes.append({'n': nn, 'p': pp, 'pmf': f.tolist()})
f5 = pr.binom_pmf(10, 0.5)
print(f'n = 10, p = 0.5: P(X = 3) = {f5[3]:.4f} = P(X = 7) = {f5[7]:.4f}')
out['shapes'] = shapes

print('\n=== Part 4a: three readings of one person ===')
bexp = nK * pr.binom_pmf(3, pread)
print(f'observed {cnt.tolist()}; Binomial(3, {pread:.4f}) expected {np.round(bexp, 1).tolist()}')
vb = 3 * pread * (1 - pread)
rho = (VK / vb - 1) / 2
print(f'Var(K) = {VK:.4f} against 3p(1-p) = {vb:.4f}; ratio {VK / vb:.3f}; implied rho = {rho:.3f}')
out['K']['expected'] = bexp.tolist()

print('\n=== Part 4b: clustering by survey location ===')
import pandas as pd  # noqa: E402
demo = pd.read_sas(sd._fetch('DEMO_J.xpt'), format='xport')
M = R.merge(demo[['SEQN', 'SDMVSTRA', 'SDMVPSU']], on='SEQN')
assert len(M) == N
M['loc'] = M.SDMVSTRA.astype(int) * 10 + M.SDMVPSU.astype(int)
G = M.groupby('loc').obese.agg(['sum', 'size'])
pj = (G['sum'] / G['size']).to_numpy()
J = len(pj)
print(f'locations {J}; sizes {int(G["size"].min())} to {int(G["size"].max())}; '
      f'obese share {pj.min():.4f} to {pj.max():.4f}; mean of shares {pj.mean():.4f}')
mix = np.mean([pr.binom_pmf(n, q) for q in pj], axis=0)
vP = pj.var()  # locations equally likely
pbar = pj.mean()
vmix = n * pbar * (1 - pbar) + n * (n - 1) * vP
vmix_sum = ((np.arange(n + 1) - (np.arange(n + 1) * mix).sum()) ** 2 * mix).sum()
print(f'Var(P) = {vP:.6f} (SD {math.sqrt(vP):.4f}); n pbar(1-pbar) = {n * pbar * (1 - pbar):.4f}; '
      f'n(n-1)Var(P) = {n * (n - 1) * vP:.4f}; total {vmix:.4f}; by summation {vmix_sum:.4f}')
rho_loc = vP / (pbar * (1 - pbar))
print(f'rho = Var(P)/(pbar(1-pbar)) = {rho_loc:.4f}; design effect 1 + 9 rho = {1 + 9 * rho_loc:.3f}; '
      f'for 50 from one location 1 + 49 rho = {1 + 49 * rho_loc:.3f}')
bin_bar = pr.binom_pmf(n, pbar)
print(f'P(X = 0): cluster {mix[0]:.4f}, binomial {bin_bar[0]:.4f}; P(X >= 7): cluster {mix[7:].sum():.4f}, '
      f'binomial {bin_bar[7:].sum():.4f}; P(X <= 1): cluster {mix[:2].sum():.4f}, binomial {bin_bar[:2].sum():.4f}')
locs = M['loc'].to_numpy()
members = [np.flatnonzero(locs == l) for l in G.index]
simvar, sim0 = [], []
for seed in range(30):
    g = np.random.default_rng(1000 + seed)
    pick = g.integers(0, J, 20_000)
    X = np.empty(20_000, int)
    for i, j in enumerate(pick):
        idx = members[j][g.integers(0, len(members[j]), n)]
        X[i] = ob[idx].sum()
    simvar.append(X.var())
    sim0.append((X == 0).mean())
med, q1, q3 = sd.median_iqr(simvar)
print(f'  simulated variance: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')
med, q1, q3 = sd.median_iqr(sim0)
print(f'  simulated P(X = 0): median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')
out['cluster'] = {'pj': pj.tolist(), 'mix': mix.tolist(), 'binom': bin_bar.tolist()}

print('\n=== Part 4c: unequal p, independent ===')
H = M.groupby('agegrp').htn.mean().to_numpy()
ps = [H[0]] * 4 + [H[1]] * 3 + [H[2]] * 3
f = np.array([1.0])
for q in ps:
    f = np.convolve(f, [1 - q, q])
pb = np.mean(ps)
vb2 = n * pb * (1 - pb)
vs = sum(q * (1 - q) for q in ps)
print(f'hypertension by age group {np.round(H, 4).tolist()}; average p {pb:.4f}')
print(f'variance sum p_i(1-p_i) = {vs:.4f}; binomial n pbar(1-pbar) = {vb2:.4f}; '
      f'difference = n Var(p_i) = {n * np.var(ps):.4f}')
print(f'P(X = 0): {f[0]:.4f} vs binomial {pr.binom_pmf(n, pb)[0]:.4f}; P(X = 10): {f[10]:.4f} vs {pr.binom_pmf(n, pb)[10]:.4f}')

print('\n=== Part 5: numbers for the check questions ===')
q = 1 - p
fq = pr.binom_pmf(10, q)
print(f'non-obese among 10: Bin(10, {q:.4f}); mean {10 * q:.3f}; var {10 * q * p:.4f}; '
      f'P(6 non-obese) {fq[6]:.4f} = P(4 obese) {pr.binom_pmf(10, p)[4]:.4f}')
print(f'clustered count: mean n pbar = {n * pbar:.3f}; mean by summation {(np.arange(n + 1) * mix).sum():.3f}')
print(f'unequal p by age group: mean sum p_i = {sum(ps):.3f}; n pbar = {n * pb:.3f}')
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
# General claims completed in the body, checked on small cases.
for nn in range(2, 13):
    for x in range(2, nn + 1):
        assert x * (x - 1) * math.comb(nn, x) == nn * (nn - 1) * math.comb(nn - 2, x - 2)
    for pp in (0.1, 0.252, 0.411, 0.5, 0.9):
        f1, f2 = pr.binom_pmf(nn, pp), pr.binom_pmf(nn, 1 - pp)
        assert np.allclose(f1[::-1], f2)                       # n - X ~ Bin(n, 1 - p)
        xs = np.arange(nn + 1)
        assert abs((xs * (xs - 1) * f1).sum() - nn * (nn - 1) * pp ** 2) < 1e-12
f9 = pr.binom_pmf(9, 0.5)                                      # (n + 1)p = 5 whole: 4 and 5 tie
assert abs(f9[4] - f9[5]) < 1e-15 and f9[4] == f9.max()
# Var(sum) = sum of variances + sum of covariances over ordered pairs, on the three readings.
Y = (three >= 130).astype(float)
C = np.cov(Y.T, bias=True)
assert abs(C.sum() - VK) < 1e-9
Rm = np.corrcoef(Y.T)
pair_r = [Rm[0, 1], Rm[0, 2], Rm[1, 2]]
print(f'three readings: shares {np.round(Y.mean(axis=0), 4).tolist()}; pairwise correlations '
      f'{[round(float(v), 3) for v in pair_r]}; average {np.mean(pair_r):.3f}; rho from the design effect {rho:.3f}')
assert sorted(round(float(v), 3) for v in pair_r) == [0.817, 0.837, 0.852]
assert round(float(np.mean(pair_r)), 3) == 0.835 and round(rho, 3) == 0.835
print(f'three readings: sum of variances {np.trace(C):.4f} + sum of covariances {C.sum() - np.trace(C):.4f} = Var(K) {VK:.4f}')
# rho = Var(P)/(pbar(1 - pbar)) is the correlation of two draws from one location.
# Checked by simulation: a location at random, then two adults from it with replacement.
gsim = np.random.default_rng(20261116)
which = gsim.integers(0, J, 2_000_000)
y1 = gsim.random(2_000_000) < pj[which]
y2 = gsim.random(2_000_000) < pj[which]
corr_sim = float(np.corrcoef(y1, y2)[0, 1])
print(f'correlation of two draws from one location: simulated {corr_sim:.4f}; rho {rho_loc:.4f}')
assert abs(corr_sim - rho_loc) < 0.003
# Law of total variance on the clustered count, n = 10: both parts by direct computation.
evar = np.mean(n * pj * (1 - pj))
vare = np.var(n * pj)
assert abs(evar + vare - vmix_sum) < 1e-9
print(f'total variance, n = 10: E[Var(X|P)] = {evar:.4f}, Var(E[X|P]) = {vare:.4f}, sum {evar + vare:.4f}')

print('-- Worked problems')
# Problem 1: seven adults aged 65 or over, P(diagnosed diabetes) = 0.252.
g7 = pr.binom_pmf(7, 0.252)
print(f'P1: 7! = {math.factorial(7)}; C(7,4) = {math.comb(7, 4)}; C(7,2) = {math.comb(7, 2)}')
print(f'P1: 0.252^2 = {0.252 ** 2:.6f}; 0.748^5 = {0.748 ** 5:.6f}; P(X=2) = {g7[2]:.4f}')
print(f'P1: P(X=0) = {g7[0]:.4f}; P(X=1) = {g7[1]:.4f}; P(X<=2) = {g7[:3].sum():.4f}')
print(f'P1: 0.252^4 = {0.252 ** 4:.6f}; 0.748^3 = {0.748 ** 3:.6f}; P(X=4) = {g7[4]:.4f}')
print(f'P1: mean {7 * 0.252:.3f}; (n+1)p = {8 * 0.252:.3f}; mode {int(np.argmax(g7))}')
assert math.factorial(7) == 5040 and math.comb(7, 4) == 35 and math.comb(7, 2) == 21
assert round(g7[2], 4) == 0.3123 and round(g7[0], 4) == 0.1310 and round(g7[1], 4) == 0.3090
assert round(g7[:3].sum(), 4) == 0.7522 and round(g7[4], 4) == 0.0591
assert int(np.argmax(g7)) == 2 and round(8 * 0.252, 3) == 2.016
# Problem 2: 20 students, P(three or more hours of television) = 0.207.
g20 = pr.binom_pmf(20, 0.207)
m20, v20 = 20 * 0.207, 20 * 0.207 * 0.793
print(f'P2: mean {m20:.2f}; variance {v20:.4f}; SD {math.sqrt(v20):.4f}')
print(f'P2: P(X<=7) = {g20[:8].sum():.4f}; P(X>=8) = {g20[8:].sum():.4f}')
print(f'P2: P(18) = {g20[18]:.3e}; P(19) = {g20[19]:.3e}; P(20) = {g20[20]:.3e}; P(X>=18) = {g20[18:].sum():.3e}')
print('P2: pmf 0..7 ' + ', '.join(f'{v:.4f}' for v in g20[:8]))
assert round(m20, 2) == 4.14 and round(v20, 4) == 3.2830 and round(math.sqrt(v20), 4) == 1.8119
assert round(g20[:8].sum(), 4) == 0.9612 and round(g20[8:].sum(), 4) == 0.0388
assert f'{g20[18:].sum():.2e}' == '5.98e-11' and f'{g20[18]:.2e}' == '5.82e-11'
assert [round(float(v), 4) for v in g20[:8]] == [0.0097, 0.0505, 0.1252, 0.1961, 0.2175, 0.1817, 0.1186, 0.0619]
# Problem 3: seven days with a common p and a common correlation rho between days:
# Var = 7p(1-p)(1 + 6 rho), from the variance of a sum with covariances. Check by a direct sum.
# Checked on an actual distribution with a common p and a common correlation: the beta-binomial, where the
# week's probability is Beta(a, b), p = a/(a+b) and rho = 1/(a+b+1). Its variance is summed from its pmf.
def _betabinom_pmf(n_, a_, b_):
    lb = lambda u_, v_: math.lgamma(u_) + math.lgamma(v_) - math.lgamma(u_ + v_)  # noqa: E731
    return np.array([math.comb(n_, x_) * math.exp(lb(x_ + a_, n_ - x_ + b_) - lb(a_, b_)) for x_ in range(n_ + 1)])


for a_, b_ in [(1.0, 4.0), (2.0, 2.0), (0.5, 1.5)]:
    fb = _betabinom_pmf(7, a_, b_)
    xs7 = np.arange(8)
    pp, rr = a_ / (a_ + b_), 1 / (a_ + b_ + 1)
    mb = (xs7 * fb).sum()
    vb7 = ((xs7 - mb) ** 2 * fb).sum()
    assert abs(fb.sum() - 1) < 1e-12 and abs(mb - 7 * pp) < 1e-12
    assert abs(vb7 - 7 * pp * (1 - pp) * (1 + 6 * rr)) < 1e-10
    # more weeks with no high days than the binomial with the same p (convexity of (1 - q)^7)
    assert fb[0] > (1 - pp) ** 7
# Problem 4: 25 adults from one survey location.
n25 = 25
v25b = n25 * pbar * (1 - pbar)
v25 = v25b + n25 * (n25 - 1) * vP
mix25 = np.mean([pr.binom_pmf(n25, q) for q in pj], axis=0)
x25 = np.arange(n25 + 1)
m25 = (x25 * mix25).sum()
v25_sum = ((x25 - m25) ** 2 * mix25).sum()
deff25 = 1 + 24 * rho_loc
print(f'P4: mean {m25:.3f}; binomial variance {v25b:.4f}; extra 600 Var(P) = {600 * vP:.4f}; total {v25:.4f} '
      f'(by summation {v25_sum:.4f}); SD {math.sqrt(v25):.3f} against {math.sqrt(v25b):.3f}; '
      f'design effect {deff25:.3f}; effective sample size {n25 / deff25:.1f}')
assert abs(v25 - v25_sum) < 1e-9 and abs(v25 / v25b - deff25) < 1e-12
assert round(m25, 3) == 10.182 and round(v25b, 4) == 6.0350 and round(600 * vP, 4) == 3.8481
assert round(v25, 4) == 9.8831 and round(deff25, 3) == 1.638 and round(n25 / deff25, 1) == 15.3
assert round(math.sqrt(v25), 3) == 3.144 and round(math.sqrt(v25b), 3) == 2.457
print('reference pass checks passed')
