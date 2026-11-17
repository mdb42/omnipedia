"""Numbers for the library article probability-inequalities (Statistics / Probability Theory).

Population: the systolic blood pressures of the 5,247 adults of NHANES 2017-2018 loaded by
tools/experiments/applied-statistics/statdata.py (nhanes_sbp), with their recorded ages. Every
number is an exact property of that finite population (one adult drawn uniformly at random); there
is no sampling and no seed.

Body of the article
- mean, variance (divisor N), standard deviation, fourth central moment over sigma^4, median;
- for thresholds 160, 180, 200, 220 mm Hg: the true share at or above, Markov's bound mu/a,
  Chebyshev's sigma^2/(a-mu)^2, the one-sided sigma^2/(sigma^2+(a-mu)^2), the fourth-moment bound,
  and the Chernoff bound min_t e^{-ta} M(t) with M(t) = (1/N) sum e^{t x_i} (convex in t, minimized
  by ternary search);
- which bound is smallest at each threshold from 130 to 235 mm Hg (the figure's crossings);
- the share beyond two standard deviations and the bound with the truncated second moment;
- the Chernoff, Chebyshev and one-sided bounds for the mean of 400 draws at mu + 4;
- geometric and harmonic means, (E|X-mu|^r)^(1/r) for r = 1..4;
- E[XY], E[X^2], E[Y^2] for age X and pressure Y, and the correlation.

Worked problems
1. thresholds certified at the 5% level, and the true cut (counts of adults);
2. the three extremal distributions, with their means and variances recomputed;
3. the four means; E|X1 - X2| over all ordered pairs (sorted-value formula, checked against a
   direct sum over the distinct values) and E[s_2];
4. Cauchy-Schwarz for age and pressure; the two-moment lower bound for P(Y > 140);
5. X ~ Bin(100, 2099/5107): Markov, Chebyshev, one-sided and Chernoff bounds on P(X >= 60) and the
   exact tail in fractions.

Each number typed on the page is recomputed and asserted, and the script asserts that the page
shows it (chk). It also writes data/probability-inequalities.json for the figure script.

Needs the system Python (pandas, for the NHANES files). Run:
    python tools/experiments/statistics/probability-inequalities.py
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402

SLUG = 'probability-inequalities'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8')
fs = math.fsum
bad = []


def chk(value, shown, where=None):
    """Assert that value, formatted to the precision of the string shown, is that string, and that
    the page (or the part of it given by where) shows it. Failures are collected and reported."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = f'{float(value):,.{places}f}'
    if got != shown:
        bad.append(f'value {got} != shown {shown}')
    hay = where if where is not None else text
    if shown not in hay and shown.replace(',', '{,}') not in hay:
        bad.append(f'{shown} is not on the page')


sbp, age = sd.nhanes_sbp()
N = len(sbp)
order = np.argsort(sbp, kind='stable')
x = sbp[order]
assert N == 5247
mu = fs(x) / N
var = fs((x - mu) ** 2) / N
sig = math.sqrt(var)
m4 = fs((x - mu) ** 4) / N
med = float(np.median(x))
print(f'N {N}  mean {mu:.4f}  variance {var:.4f}  sd {sig:.4f}  m4/sigma^4 {m4 / var ** 2:.4f}  median {med:.4f}')
chk(N, '5,247'); chk(mu, '126.36'); chk(var, '405.01'); chk(sig, '20.12'); chk(sig, '20.1247')
chk(m4 / var ** 2, '4.680'); chk(math.sqrt(m4 / var ** 2), '2.163')
chk(med, '123.33'); chk(mu - med, '3.03'); assert abs(mu - med) <= sig
chk(fs(x * x) / N, '16,371.81'); chk(mu ** 2, '15,966.81')
assert abs(x.min() - (72 + 2 / 3)) < 1e-9 and x.max() == 238.0
assert '72\\tfrac23' in text


def M(t):
    return fs(np.exp(t * x)) / N


def chernoff(a, power=1):
    """min over t > 0 of e^{-ta} M(t), by ternary search on the convex function ln M(t) - ta."""
    f = lambda t: math.log(fs(np.exp(t * (x - a))) / N)  # noqa: E731
    lo, hi = 0.0, 1.0
    for _ in range(90):
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if f(m1) < f(m2):
            hi = m2
        else:
            lo = m1
    t = (lo + hi) / 2
    assert 1e-6 < t < 0.99
    return math.exp(f(t)), t


def bounds(a):
    d = a - mu
    c, t = chernoff(a)
    return {'true': float((x >= a).mean()), 'markov': mu / a, 'chebyshev': var / d ** 2,
            'one_sided': var / (var + d ** 2), 'fourth': m4 / d ** 4, 'chernoff': c, 't': t}


print('-- table of bounds')
shown = {160: ('1.672', '0.7897', '0.3579', '0.2636', '0.5994', '0.3992', '0.0665'),
         180: ('2.665', '0.7020', '0.1408', '0.1234', '0.0927', '0.1334', '0.0181'),
         200: ('3.659', '0.6318', '0.0747', '0.0695', '0.0261', '0.0322', '0.0048'),
         220: ('4.653', '0.5744', '0.0462', '0.0441', '0.0100', '0.0050', '0.0010')}
ratios = []
for a, (k, mk, ch, one, fo, cf, tr) in shown.items():
    b = bounds(a)
    print(a, {key: round(v, 5) for key, v in b.items()})
    chk((a - mu) / sig, k); chk(b['markov'], mk); chk(b['chebyshev'], ch); chk(b['one_sided'], one)
    chk(b['fourth'], fo); chk(b['chernoff'], cf); chk(b['true'], tr)
    best = min(b[key] for key in ('markov', 'chebyshev', 'one_sided', 'fourth', 'chernoff'))
    assert best > b['true']
    ratios.append(best / b['true'])
    name = min(('markov', 'chebyshev', 'one_sided', 'fourth', 'chernoff'), key=lambda key: b[key])
    assert name == {160: 'one_sided', 180: 'fourth', 200: 'fourth', 220: 'chernoff'}[a]
print('best bound over true share:', [round(r, 3) for r in ratios])
chk(min(ratios), '3.96'); chk(max(ratios), '5.48')
b180 = bounds(180)
chk(180 - mu, '53.64'); chk(b180['t'], '0.0628')
assert int((x >= 180).sum()) == 95

print('-- crossings of the smallest bound (figure)')
grid = np.arange(130.0, 235.5, 0.5)
curves = {key: [] for key in ('true', 'markov', 'chebyshev', 'one_sided', 'fourth', 'chernoff')}
for a in grid:
    b = bounds(float(a))
    for key in curves:
        curves[key].append(b[key])
names = ('markov', 'chebyshev', 'one_sided', 'fourth', 'chernoff')
best = [min(names, key=lambda key: curves[key][i]) for i in range(len(grid))]
changes = [(float(grid[i]), best[i - 1], best[i]) for i in range(1, len(grid)) if best[i] != best[i - 1]]
print(changes)
assert [c[1:] for c in changes] == [('one_sided', 'fourth'), ('fourth', 'chernoff')]
chk(changes[0][0], '174'); chk(changes[1][0], '207')
assert all(curves[key][i] > curves['true'][i] for key in names for i in range(len(grid)))
gap = [min(curves[key][i] for key in names) / curves['true'][i] for i in range(len(grid)) if curves['true'][i] > 0]
print(f'smallest bound over true share on the grid: min {min(gap):.3f} at {grid[int(np.argmin(gap))]}, max {max(gap):.3f}')
far_grid = [g for a, g in zip(grid, gap) if a >= 150]
print(f'from 150 mm Hg: min {min(far_grid):.3f}')

print('-- two standard deviations')
far = np.abs(x - mu) >= 2 * sig
chk(far.mean(), '0.0463')
trunc = fs(((x - mu) ** 2)[far]) / N / (2 * sig) ** 2
chk(trunc, '0.0895')
assert far.mean() <= trunc <= 0.25 and (0.25 - trunc) > (trunc - far.mean())

print('-- mean of 400 draws at mu + 4')
c1, t1 = chernoff(mu + 4)
print(f'one-draw factor {c1:.6f} at t = {t1:.5f}; power 400: {c1 ** 400:.6f}')
chk(c1, '0.98168'); chk(c1 ** 400, '0.00061')
chk(var / 400 / 16, '0.0633'); chk((var / 400) / (var / 400 + 16), '0.0595')

print('-- Jensen')
geo = math.exp(fs(np.log(x)) / N)
har = N / fs(1 / x)
rms = math.sqrt(fs(x * x) / N)
chk(geo, '124.87'); chk(har, '123.47'); chk(rms, '127.95')
chk(fs(np.log(x)) / N, '4.8273'); chk(math.log(mu), '4.8391')
chk(fs(1 / x) / N, '0.008099'); chk(1 / mu, '0.007914')
assert har < geo < mu < rms
norms = [(fs(np.abs(x - mu) ** r) / N) ** (1 / r) for r in (1, 2, 3, 4)]
for v, s in zip(norms, ('15.47', '20.12', '24.79', '29.60')):
    chk(v, s)
assert norms == sorted(norms)

print('-- Cauchy-Schwarz: age and pressure')
ag = age[order].astype(float)
exy, exx, eyy = fs(ag * x) / N, fs(ag * ag) / N, fs(x * x) / N
chk(exy, '6,483.33'); chk(exx, '2,832.28'); chk(eyy, '16,371.81'); chk(math.sqrt(exx * eyy), '6,809.52')
chk(exy ** 2 / (exx * eyy), '0.9065')
mx = fs(ag) / N
sx = math.sqrt(fs((ag - mx) ** 2) / N)
cov = fs((ag - mx) * (x - mu)) / N
rho = cov / (sx * sig)
print(f'age mean {mx:.3f} sd {sx:.4f} max {ag.max()}; cov {cov:.4f}; rho {rho:.5f}')
chk(rho, '0.4866'); chk(rho ** 2, '0.2368'); chk(sx, '18.59'); chk(cov, '182.01'); chk(sx * sig, '374.05')
chk(sig / sx, '1.083')
chk(exy ** 2 / 1e7, '4.2034'); chk(exx * eyy / 1e7, '4.6370')

print('-- Problem 1')
chk(mu / 0.05, '2,527.20'); chk(math.sqrt(20), '4.4721'); chk(math.sqrt(19), '4.3589')
chk(mu + math.sqrt(20) * sig, '216.36'); chk(mu + math.sqrt(19) * sig, '214.08')
vals = np.unique(x)
cut = None
for v in vals:                       # smallest value v with share(X >= v) <= 0.05
    if (x >= v).sum() / N <= 0.05:
        cut = float(v)
        break
below = float(vals[vals < cut].max())
n_cut, n_below = int((x >= cut).sum()), int((x >= below).sum())
print(f'cut {cut:.4f} ({n_cut} adults, share {n_cut / N:.5f}); next value below {below:.4f} ({n_below} adults, share {n_below / N:.5f})')
p1 = text.split('**Problem 1')[1].split('**Problem 2')[0]
chk(n_cut, str(n_cut), p1); chk(n_cut / N, f'{n_cut / N:.4f}', p1)
chk(n_below, str(n_below), p1); chk(n_below / N, f'{n_below / N:.4f}', p1)
# the two-point distribution for which the one-sided threshold 214.08 is exact
a1 = math.sqrt(19) * sig
chk(a1, '87.72'); chk(var / a1, '4.62'); chk(mu - var / a1, '121.74'); chk(var / (var + a1 ** 2), '0.05')
pts, pr = [mu + a1, mu - var / a1], [1 / 20, 19 / 20]
m1 = fs(p * v for p, v in zip(pr, pts)); v1 = fs(p * (v - m1) ** 2 for p, v in zip(pr, pts))
assert abs(m1 - mu) < 1e-9 and abs(v1 - var) < 1e-9 and abs(var / (var + a1 ** 2) - 0.05) < 1e-12
P1 = {'cut': cut, 'below': below, 'n_cut': n_cut, 'n_below': n_below}

print('-- Problem 2')
pi_a = mu / 180
chk(pi_a, '0.7020'); chk(1 - pi_a, '0.2980')
assert abs(180 * pi_a - mu) < 1e-12
a2 = 2 * sig
chk(a2, '40.25'); chk(mu - a2, '86.11'); chk(mu + a2, '166.61')
pts, pr = [mu - a2, mu, mu + a2], [1 / 8, 3 / 4, 1 / 8]
mb = fs(p * v for p, v in zip(pr, pts)); vb = fs(p * (v - mb) ** 2 for p, v in zip(pr, pts))
assert abs(mb - mu) < 1e-9 and abs(vb - var) < 1e-9
a3 = 180 - mu
pi_c = var / (var + a3 ** 2)
chk(pi_c, '0.1234'); chk(1 - pi_c, '0.8766'); chk(var / a3, '7.55'); chk(mu - var / a3, '118.81')
pts, pr = [180.0, mu - var / a3], [pi_c, 1 - pi_c]
mc = fs(p * v for p, v in zip(pr, pts)); vc = fs(p * (v - mc) ** 2 for p, v in zip(pr, pts))
assert abs(mc - mu) < 1e-9 and abs(vc - var) < 1e-9
va = 180 ** 2 * pi_a * (1 - pi_a)
print(f'(a) variance of the two-point Markov variable: {va:.2f}')

print('-- Problem 3')
i = np.arange(1, N + 1)
gmd = 2 * fs((2 * i - N - 1) * x) / N ** 2
vals, counts = np.unique(x, return_counts=True)
direct = fs((np.abs(vals[:, None] - vals[None, :]) * (counts[:, None] * counts[None, :])).ravel()) / N ** 2
assert abs(gmd - direct) < 1e-9, (gmd, direct)
es2 = gmd / math.sqrt(2)
chk(gmd, '21.86'); chk(es2, '15.46'); chk(es2 / sig, '0.7683')
assert round(100 * (1 - es2 / sig)) == 23 and 'by 23%' in text
# E[(X1 - X2)^2] = 2 sigma^2 over all ordered pairs
e2 = fs((((vals[:, None] - vals[None, :]) ** 2) * (counts[:, None] * counts[None, :])).ravel()) / N ** 2
assert abs(e2 - 2 * var) < 1e-8

print('-- Problem 4(c)')
w = np.clip(x - 140, 0, None)
ew, ew2 = fs(w) / N, fs(w * w) / N
chk(ew, '3.543'); chk(ew2, '109.54'); chk(ew ** 2 / ew2, '0.1146'); chk((x > 140).mean(), '0.2049')
assert ew ** 2 / ew2 <= (x > 140).mean()

print('-- Problem 5')
p = Fr(2099, 5107)
q = 1 - p
n, a = 100, 60
pmf = [Fr(math.comb(n, k)) * p ** k * q ** (n - k) for k in range(n + 1)]
assert sum(pmf) == 1
exact = sum(pmf[a:])
mean, v = n * p, n * p * q
d = a - mean
th = Fr(a, n)
et = th * q / ((1 - th) * p)
chern = (float(p) / float(th)) ** a * (float(q) / float(1 - th)) ** (n - a)
alt = math.exp(-a * math.log(float(et))) * (float(q) + float(p) * float(et)) ** n
assert abs(chern - alt) < 1e-12
kl = float(th) * math.log(float(th / p)) + float(1 - th) * math.log(float((1 - th) / q))
assert abs(chern - math.exp(-n * kl)) < 1e-12
# the chosen t minimizes the bound: compare with a grid
assert all(chern <= math.exp(-a * t) * (float(q) + float(p) * math.exp(t)) ** n + 1e-15 for t in np.linspace(0.01, 3, 600))
print(f'exact {float(exact):.6g}  markov {float(mean / a):.4f}  chebyshev {float(v / d ** 2):.4f}  one-sided {float(v / (v + d ** 2)):.4f}  chernoff {chern:.6g}  KL {kl:.5f}')
chk(p, '0.4110'); chk(q, '0.5890'); chk(mean, '41.10'); chk(v, '24.21'); chk(d, '18.90')
chk(mean / a, '0.6850'); chk(v / d ** 2, '0.0678'); chk(v / (v + d ** 2), '0.0635')
chk(et, '2.1496'); chk(math.log(float(et)), '0.7653'); chk(chern, '0.00073'); chk(exact, '0.00011'); chk(kl, '0.0722')
r1, r2 = float(v / (v + d ** 2)) / chern, chern / float(exact)
print(f'one-sided / chernoff {r1:.1f}; chernoff / exact {r2:.2f}')
assert round(r1) == 87 and 'a factor of 87' in text and 6 < r2 < 7 and 'within a factor of 7' in text

out = {'grid': grid.tolist(), 'curves': curves, 'crossings': changes, 'mu': mu, 'var': var, 'problem1': P1}
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(out, indent=0), encoding='utf-8')
print('wrote data/' + SLUG + '.json')

if bad:
    print('\nMISMATCHES:')
    for line in bad:
        print('  ' + line)
    raise SystemExit(1)
print('all checks passed')
