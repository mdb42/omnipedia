"""Numbers for the library article `empirical-risk-minimization` (Empirical Risk Minimization), statistics
collection, unit Statistical Learning Theory.

Needs NumPy and pandas (system Python 3.13); about a minute once the data are cached. Data from sltdata.py
(NHANES 2017-2018 adults with an HbA1c result and an answer to the diabetes question; downloaded once,
hash-checked). Run from the repository root:

    python tools/experiments/statistics/empirical-risk-minimization.py [--draft]

The 5,210 adults are the population: the distribution D is a uniform draw of one adult, so every risk L_D(h)
is an exact fraction of the 5,210, and a training sample S of size m is m draws WITH replacement (exactly
i.i.d. from D). The class H is the threshold classifiers h_t(x) = 1{HbA1c >= t}.

Sections:
1. The population: labels, the regression function eta on the HbA1c grid, the Bayes classifier and its risk,
   the best threshold and its risk, the approximation error.
2. ERM over thresholds on training samples of sizes m = 20 ... 2000: for each m and each of 30 seeds
   (NumPy default_rng([20261120, seed, m]), seed = 0..29), R = 1,000 training samples; per seed the
   averages over the R samples of L_S(h_S), L_D(h_S), the gap, and the gap of the fixed best threshold;
   reported as median and interquartile range over the 30 seeds. Also one sample per seed (the first of
   the R) for the spread of single training sets.
3. The memorizer on respondent numbers: exact expected risk, checked by simulation.
4. A surrogate: logistic regression of diagnosis on HbA1c over the population, the threshold it implies and
   its 0-1 risk.
5. Worked problems.
"""
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import sltdata as sl  # noqa: E402

page = Page('empirical-risk-minimization', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text
fs = math.fsum
OUT = {}


def q3(v):
    v = np.sort(np.asarray(v, float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


# ------------------------------------------------------------------ 1. the population
print('=== 1. population ===')
A = sl.nhanes_a1c()
code = sl.grid_codes(A.a1c)          # HbA1c in tenths of a percent
y = A.y.to_numpy()
N = len(y)
P = int(y.sum())
text('N', f'{N:,}', near='adults')
text('positives', f'{P}', near='diagnosed')
show('base rate', F(P, N), 4, near='diagnosed')
lo, hi = int(code.min()), int(code.max())
show('min a1c', F(lo, 10), 1, near='from')
show('max a1c', F(hi, 10), 1, near='from')

vals = np.unique(code)
pos = {int(v): int(y[code == v].sum()) for v in vals}
tot = {int(v): int((code == v).sum()) for v in vals}
show('distinct values', len(vals), 0, near='distinct')
bayes_err = sum(min(pos[v], tot[v] - pos[v]) for v in pos)
show('Bayes errors', bayes_err, 0, near='Bayes')
LBAYES = F(bayes_err, N)
show('Bayes risk', LBAYES, 4, near='Bayes')
# where eta >= 1/2 (the Bayes classifier predicts 1)
ones = sorted(v for v in pos if 2 * pos[v] >= tot[v])
print('Bayes predicts 1 at', [v / 10 for v in ones][:6], '...')
# the Bayes classifier is not a threshold: it predicts 1 at 6.5, 0 at 6.6, and 1 from 6.7 on except at three
# values held by one undiagnosed adult each
zeros_above = sorted(v for v in pos if v >= 67 and v not in ones)
assert ones[0] == 65 and 66 not in ones and zeros_above == [131, 132, 143]
assert all(tot[v] == 1 and pos[v] == 0 for v in zeros_above)
text('three high values', '13.1, 13.2 and 14.3', near='undiagnosed')
# values from 6.7% on where eta is exactly one half (either prediction optimal)
ties = sorted(v for v in pos if v >= 67 and 2 * pos[v] == tot[v])
assert ties == [111, 113, 114, 116, 117, 133], ties
text('ties', ', '.join(f'{v/10:.1f}' for v in ties[:-1]) + f' and {ties[-1]/10:.1f}%', near='exactly one half')
assert all(2 * pos[v] > tot[v] for v in pos if v >= 67 and v not in ties and v not in zeros_above)
for v in (64, 65, 66, 67):
    print(f'  a1c {v/10}: {pos[v]} of {tot[v]} diagnosed, eta = {pos[v]/tot[v]:.3f}')
show('eta 6.5', F(pos[65], tot[65]), 3, near='6.5')
show('eta 6.6', F(pos[66], tot[66]), 3, near='6.6')
show('eta 6.7', F(pos[67], tot[67]), 3, near='6.7')
text('n 6.5', f'{pos[65]} of {tot[65]}', near='6.5')
text('n 6.6', f'{pos[66]} of {tot[66]}', near='6.6')
text('n 6.7', f'{pos[67]} of {tot[67]}', near='6.7')

# population errors of every threshold t (code), t = lo .. hi+1
ts = np.arange(lo, hi + 2)
err_t = np.array([sl.errors_at(code, y, t) for t in ts])
t_star = int(ts[np.argmin(err_t)])
e_star = int(err_t.min())
assert (t_star, e_star) == sl.erm_threshold(code, y)
show('best threshold', F(t_star, 10), 1, near='best threshold')
show('best errors', e_star, 0, near='best threshold')
LSTAR = F(e_star, N)
show('best risk', LSTAR, 4, near='best threshold')
show('approx error', LSTAR - LBAYES, 4, near='approximation error')
assert e_star - bayes_err == 10
text('approx errors count', 'ten adults', near='approximation error')
for t in (65, 66, 68):
    show(f'errors at {t}', int(err_t[ts == t][0]), 0, near=f'{t/10}')
show('risk at 6.5', F(int(err_t[ts == 65][0]), N), 4, near='makes 442 mistakes')
show('trivial risk', F(P, N), 4, near='never')
OUT.update(dict(N=N, P=P, ts=(ts / 10).tolist(), risk_t=(err_t / N).tolist(), bayes=float(LBAYES),
                t_star=t_star / 10, eta_vals=[v / 10 for v in vals], eta=[pos[int(v)] / tot[int(v)] for v in vals],
                eta_n=[tot[int(v)] for v in vals]))

# ------------------------------------------------------------------ 2. ERM over thresholds
print('=== 2. ERM over thresholds ===')
MS = [20, 50, 100, 200, 500, 1000, 2000]
R = 1000
SEEDS = range(30)
pop_risk = dict(zip(ts.tolist(), (err_t / N).tolist()))
rows = {}
single = {}
for m in MS:
    per_seed = []
    one = []
    for sd in SEEDS:
        rng = np.random.default_rng([20261120, sd, m])
        ls = np.empty(R); ld = np.empty(R); lf = np.empty(R); th = np.empty(R)
        for r in range(R):
            idx = rng.integers(0, N, m)
            t, e = sl.erm_threshold(code[idx], y[idx])
            ls[r] = e / m
            ld[r] = pop_risk[min(max(t, lo), hi + 1)] if lo <= t <= hi + 1 else (
                pop_risk[lo] if t < lo else pop_risk[hi + 1])
            lf[r] = sl.errors_at(code[idx], y[idx], t_star) / m
            th[r] = t / 10
        per_seed.append((fs(ls) / R, fs(ld) / R, fs(ld - ls) / R, fs(float(LSTAR) - lf) / R,
                         fs(ld) / R - float(LSTAR), float(np.mean(ld - ls > 0)), float(np.var(lf))))
        one.append((ls[0], ld[0], ld[0] - ls[0], th[0]))
    a = np.array(per_seed)
    rows[m] = {k: q3(a[:, j]) for j, k in enumerate(['LS', 'LD', 'gap', 'fixgap', 'est', 'ppos', 'varfix'])}
    o = np.array(one)
    single[m] = {k: q3(o[:, j]) for j, k in enumerate(['LS', 'LD', 'gap', 'theta'])}
    r_ = rows[m]
    print(f'm={m:5d} LS {r_["LS"][0]:.4f} ({r_["LS"][1]:.4f}-{r_["LS"][2]:.4f})  LD {r_["LD"][0]:.4f} '
          f'({r_["LD"][1]:.4f}-{r_["LD"][2]:.4f})  gap {r_["gap"][0]:.4f} ({r_["gap"][1]:.4f}-{r_["gap"][2]:.4f})'
          f'  fixgap {r_["fixgap"][0]:+.5f} ({r_["fixgap"][1]:+.5f} {r_["fixgap"][2]:+.5f})  est {r_["est"][0]:.4f}'
          f'  P(gap>0) {r_["ppos"][0]:.3f}  varfix {r_["varfix"][0]:.6f} vs {float(LSTAR*(1-LSTAR))/m:.6f}')
    s_ = single[m]
    print(f'         single: LS {s_["LS"][0]:.4f} ({s_["LS"][1]:.4f}-{s_["LS"][2]:.4f}) LD {s_["LD"][0]:.4f} '
          f'({s_["LD"][1]:.4f}-{s_["LD"][2]:.4f}) theta {s_["theta"][0]} ({s_["theta"][1]}-{s_["theta"][2]})')
# the opening sample: the first training sample of seed 0 at m = 100
rng = np.random.default_rng([20261120, 0, 100])
idx0 = rng.integers(0, N, 100)
t0, e0 = sl.erm_threshold(code[idx0], y[idx0])
emp_curve = [sl.errors_at(code[idx0], y[idx0], t) / 100 for t in ts]
print('opening sample: threshold', t0 / 10, 'training errors', e0, 'population errors', int(err_t[ts == t0][0]),
      'diagnosed in sample', int(y[idx0].sum()), 'distinct adults', len(set(idx0.tolist())))
sec0 = None
show('open threshold', F(t0, 10), 1, near='training sample')
show('open train errors', e0, 0, near='training sample')
show('open train risk', F(e0, 100), 2, near='training sample')
show('open pop risk', F(int(err_t[ts == t0][0]), N), 4, near='training sample')
show('open diagnosed', int(y[idx0].sum()), 0, near='diagnosed adults among')
OUT['open'] = dict(t=t0 / 10, emp=emp_curve)
SEC2 = "The chosen rule's training error is optimistic"
text('R', '1,000 training samples', section=SEC2)
for m in MS:
    r_ = rows[m]
    for k in ('LS', 'LD', 'est'):
        show(f'{k} m={m}', r_[k][0], 4, section=SEC2)
    show(f'gap m={m}', r_['gap'][0], 4, section=SEC2)
    text(f'gap IQR m={m}', f'({r_["gap"][1]:.4f} to {r_["gap"][2]:.4f})', section=SEC2)
    fg = round(r_['fixgap'][0], 4)
    text(f'fixgap m={m}', ('−' if fg < 0 else '') + f'{abs(fg):.4f}', section=SEC2)
    show(f'ppos m={m}', r_['ppos'][0], 3, section=SEC2)
spread = max(max(abs(rows[m][k][j] - rows[m][k][0]) for j in (1, 2)) for m in MS for k in ('LS', 'LD', 'est'))
print('largest IQR distance (LS, LD, est):', spread)
assert spread <= 0.0008
text('IQR bound', 'within 0.0008 of the median', section=SEC2)
assert 0.13 <= 1 - rows[20]['ppos'][0] <= 0.155 and 0.32 <= 1 - rows[2000]['ppos'][0] <= 0.35
assert all(rows[m]['LS'][2] < float(LSTAR) < rows[m]['LD'][1] for m in MS)
show('gap 20 text', rows[20]['gap'][0], 4, near='from')
s100 = single[100]
show('single LS med', s100['LS'][0], 4, near='interquartile range 0.0500')
text('single LS IQR', f'{s100["LS"][1]:.4f} to {s100["LS"][2]:.4f}', near='training error had median')
th100 = []
for sd in SEEDS:
    rng = np.random.default_rng([20261120, sd, 100])
    idx = rng.integers(0, N, 100)
    th100.append(sl.erm_threshold(code[idx], y[idx])[0])
assert th100[0] == t0
text('single theta range', f'from {min(th100)/10:.1f}% to {max(th100)/10:.1f}%', near='chosen threshold ranged')
OUT['rows'] = {str(m): rows[m] for m in MS}
OUT['single'] = {str(m): single[m] for m in MS}

# ------------------------------------------------------------------ 3. memorizer
print('=== 3. memorizer ===')
for m in (100, 1000, 5210):
    keep = (1 - F(1, N)) ** m
    e0 = F(P, N) * keep            # predicts 0 off the sample
    e_coin = F(1, 2) * keep        # fair coin off the sample
    sim = []
    for sd in SEEDS:
        rng = np.random.default_rng([20261120, sd, m, 7])
        seen = np.zeros(N, bool)
        seen[rng.integers(0, N, m)] = True
        sim.append(y[~seen].sum() / N)
    print(f'm={m}: P(unseen) {float(keep):.4f}, E L_D (predict 0) {float(e0):.4f}, coin {float(e_coin):.4f}, '
          f'sim median {np.median(sim):.4f} IQR {np.quantile(sim,.25):.4f}-{np.quantile(sim,.75):.4f}')
    OUT[f'memo_{m}'] = [float(keep), float(e0), float(e_coin), q3(sim)]
    SEC3 = 'Without a restricted class: the memorizer'
    if m in (100, 1000):
        show(f'memo risk {m}', e0, 4, section=SEC3)
        show(f'memo coin {m}', e_coin, 4, section=SEC3)
        show(f'memo sim {m}', q3(sim)[0], 4, section=SEC3)
    if m == 100:
        show('memo unseen 100', keep, 4, section=SEC3)
    if m == 5210:
        show('memo risk 5210', e0, 4, section=SEC3)

# ------------------------------------------------------------------ 4. logistic surrogate
print('=== 4. logistic regression ===')
x = A.a1c.to_numpy(float)
X = np.column_stack([np.ones(N), x])
beta = np.zeros(2)
for _ in range(50):
    p = 1 / (1 + np.exp(-X @ beta))
    g = X.T @ (y - p)
    H = (X * (p * (1 - p))[:, None]).T @ X
    step = np.linalg.solve(H, g)
    beta = beta + step
    if np.max(np.abs(step)) < 1e-12:
        break
theta_log = -beta[0] / beta[1]
t_log = int(math.ceil(round(theta_log * 10, 9)))      # predict 1 when code >= t_log
e_log = sl.errors_at(code, y, t_log)
print('beta', beta, 'theta', theta_log, 'code', t_log, 'errors', e_log, e_log / N)
OUT['logit'] = dict(beta=beta.tolist(), theta=theta_log, errors=e_log)
assert t_log == 70
show('logit theta', theta_log, 3, near='changes sign')
show('logit errors', e_log, 0, near='mistakes')
show('logit risk', F(e_log, N), 4, near='mistakes')
text('logit grid', 'threshold at 7.0%', near='changes sign')
show('share below 6.0', 100 * F(int((code < 60).sum()), N), 1, near='below 6.0%')

# ------------------------------------------------------------------ 5. worked problems
print('=== 5. worked problems ===')
# Problem 2: two fixed classifiers with independent losses, risks 3/10 and 4/10, m = 2, ties to h1
r1, r2, m2 = F(3, 10), F(4, 10), 2


def pbin(k, n, r):
    return math.comb(n, k) * r ** k * (1 - r) ** (n - k)


ELS = ELD = PH1 = F(0)
for k1 in range(m2 + 1):
    for k2 in range(m2 + 1):
        w = pbin(k1, m2, r1) * pbin(k2, m2, r2)
        if k1 <= k2:
            ELS += w * F(k1, m2); ELD += w * r1; PH1 += w
        else:
            ELS += w * F(k2, m2); ELD += w * r2
print('P2: P(choose h1)', PH1, float(PH1), ' E L_S(h_S)', ELS, float(ELS), ' E L_D(h_S)', ELD, float(ELD))
sec = 'Worked problems'
# Problem 1: the four values 6.4 .. 6.7
four = [64, 65, 66, 67]
show('wp1 total', sum(tot[v] for v in four), 0, section=sec)
show('wp1 eta64', F(pos[64], tot[64]), 3, section=sec)
bayes4 = sum(min(pos[v], tot[v] - pos[v]) for v in four)
show('wp1 bayes', bayes4, 0, section=sec)
pat = {}
for k in range(5):                      # predict 1 on the last k values
    pred = [0] * (4 - k) + [1] * k
    pat[k] = sum((tot[v] - pos[v]) if p_ else pos[v] for v, p_ in zip(four, pred))
print('P1: Bayes', bayes4, 'patterns', pat)
for k, v in pat.items():
    show(f'wp1 pattern {k}', v, 0, section=sec)
assert min(pat.values()) == pat[1] and pat[1] - bayes4 == 7
assert (e_star - bayes_err) - 7 == 3
show('wp5 hinge', 2 * F(tot[65] - pos[65], tot[65]), 3, section=sec)
text('wp5 7/53', '7/53', section=sec)
show('wp2 PH1', PH1, 4, section=sec)
show('wp2 ELS', ELS, 4, section=sec)
show('wp2 ELD', ELD, 4, section=sec)
show('wp2 gap', ELD - ELS, 4, section=sec)
# Problem 3: standard deviation of L_S(h*) at m = 100, and the simulated variance
sd100 = math.sqrt(float(LSTAR * (1 - LSTAR)) / 100)
show('wp3 sd', sd100, 4, section=sec)
show('wp3 var', LSTAR * (1 - LSTAR) / 100, 6, section=sec)
show('wp3 simvar', rows[100]['varfix'][0], 6, section=sec)
# Problem 4: the memorizer on all 5,210 draws
show('wp4 keep', (1 - F(1, N)) ** N, 4, section=sec)
show('wp4 risk', F(P, N) * (1 - F(1, N)) ** N, 4, section=sec)
show('wp4 e^-1', math.exp(-1), 4, section=sec)
# Problem 5: surrogate minimizers at HbA1c 6.5 (eta = 30/53)
eta65 = 30 / 53
show('wp5 logit', math.log(eta65 / (1 - eta65)), 4, section=sec)
show('wp5 exp', 0.5 * math.log(eta65 / (1 - eta65)), 4, section=sec)
show('wp5 sq', 2 * F(30, 53) - 1, 4, section=sec)
# Problem 2, intermediate values
b1 = [pbin(k, 2, r1) for k in range(3)]
b2 = [pbin(k, 2, r2) for k in range(3)]
text('wp2 dist1', '(' + ', '.join(f'{float(v):.2f}' for v in b1) + ')', section=sec)
text('wp2 dist2', '(' + ', '.join(f'{float(v):.2f}' for v in b2) + ')', section=sec)
show('wp2 P(K1>K2)', 1 - PH1, 4, section=sec)
emin = (1 - b1[0]) * (1 - b2[0]) + b1[2] * b2[2]
assert emin == 2 * ELS
text('wp2 emin terms', f'{float(1 - b1[0]):.2f} \\times {float(1 - b2[0]):.2f} + {float(b1[2]):.2f} \\times {float(b2[2]):.2f}',
     section=sec)
show('wp2 emin', emin, 4, section=sec)

# The unit's topic page: the numbers it quotes from this article and the population
topic = Page('statistical-learning-theory', allow_missing=('--draft' in sys.argv))
topic.show('t gap20', rows[20]['gap'][0], 4, near='20 examples')
topic.show('t gap2000', rows[2000]['gap'][0], 4, near='2,000')
topic.show('t app', LSTAR - LBAYES, 4, near='Bayes risk')
topic.text('t N', f'{N:,}', near='NHANES')
topic.show('t P', P, 0, near='said yes')
topic.show('t best', e_star, 0, near='errs on')
topic.show('t bayes', bayes_err, 0, near='Bayes classifier on')
topic.show('t open errors', sl.errors_at(code[idx0], y[idx0], t0), 0, near='mistakes among them')
assert F(int(err_t[ts == t0][0]), N) > F(1, 10)            # "more than a tenth of the population"
topic.text('t tenth', 'more than a tenth', near='mistakes among them')
# numbers the topic page copies from writer B's articles: on the topic page, and on B's pages (whose
# scripts assert them)
pac = Page('pac-learning', allow_missing=('--draft' in sys.argv))
for v, near in ((201, 'rules'), (830, 'examples'), (229, 'suffice')):
    pac.show(f'pac {v}', v, 0, near=near)
    topic.show(f'topic pac {v}', v, 0, near='thresholds of the NHANES grid' if v == 201 else near)
pac.done()
vcd = Page('vc-dimension', allow_missing=('--draft' in sys.argv))
topic.text('topic pac setting', r'at $\varepsilon = 0.01$ and $\delta = 0.05$ asks for 830', near='6.5% cutoff')
vcd.text('vc 6 to 11', '6 to 11 times')
topic.text('topic vc 6 to 11', '6 to 11 times')
vcd.done()
topic.done()

with open(os.path.join(HERE, 'data', 'empirical-risk-minimization.json'), 'w') as fh:
    json.dump(OUT, fh, indent=1)
page.done()
