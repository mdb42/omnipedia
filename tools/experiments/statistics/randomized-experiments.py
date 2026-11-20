"""Numbers for the library article `randomized-experiments` (Randomized Experiments), statistics
collection, unit Study Design, Sampling and Causal Inference.

Any Python with NumPy (system Python or the repository environment); about seven to eight minutes. Reads
data/cranfield-science-table.json (build_cranfield_science_table.py). Run from the repository root:

    python tools/experiments/statistics/randomized-experiments.py [--draft]

The science table is that of potential-outcomes.py: the 225 Cranfield queries, Y(1) = AP of BM25
with Porter stemming, Y(0) = AP without. The running experiment is the same complete randomization
(seed 2026, 113 stemmed).

Sections:
1. Balance: standardized differences of three pre-treatment covariates (TF-IDF AP, relevant
   documents, query terms) and of the potential outcomes in the running experiment; over 30 seeds
   (51,000,000 + s) x 20,000 assignments, the share of assignments with |d| > 1.96.
2. Fisher's randomization test on the running experiment (difference in means and studentized
   statistic; 99,999 random assignments, seed 52,000,000; p = (b + 1)/(B + 1)); its power on the
   real table (30 seeds 53,000,000 + s, 1,000 assignments, B = 499 each).
3. The weak null: the table Y(1) - tau_fp (average effect zero, effects still heterogeneous). The
   exact expected permutation variance (Theorem 3) against Neyman's variance and the predicted
   levels for 25/200, 113/112 and 200/25 treated/control; simulated levels of the FRT with the
   difference in means and with the studentized statistic, and of Neyman's normal test, for 25/200
   and 200/25 only (30 seeds 54,000,000 + 1000 n1 + s, 1,000 assignments, B = 499). Writes
   data/randomized-experiments.json (the simulated weak-null levels) for the figure script.
4. Inverting the test: the interval for a constant effect in the running experiment (19,999 fixed
   random assignments, seed 55,000,000, bisection); coverage of tau_fp on the real table
   (30 seeds 56,000,000 + s, 1,000 assignments, B = 499) against Neyman's interval.
5. Bernoulli against complete randomization (exact): P(no treated or no control), the variance
   of the difference in means under the Bernoulli design (exact sum over the binomial count),
   the Horvitz-Thompson estimator's variance, and its variance after adding 1 to every outcome.
6. Worked problems in exact arithmetic.
"""
import itertools
import json
import math
import os
import sys
from fractions import Fraction as F
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import causaldata as cd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('randomized-experiments', allow_missing=('--draft' in sys.argv))
Z = NormalDist().inv_cdf(0.975)


def show3(label, values, places, near=None, section=None):
    m, lo, hi = cd.med_iqr(values)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


sc = cd.science()
y1, y0 = cd.stemming(sc)
n = len(y1)
tau = y1 - y0
tau_fp = cd.mean(tau)
N1 = 113
W = cd.assignments(np.random.default_rng(2026), n, N1, 1)[0]

# ------------------------------------------------------------------ 1. balance
covs = {'tfidf': sc['tfidf'], 'nrel': sc['nrel'], 'qterms': sc['qterms'], 'y0': y0, 'y1': y1}
for name, x in covs.items():
    sd = math.sqrt(cd.var1(x) * n / (N1 * (n - N1)))
    d = (cd.mean(x[W == 1]) - cd.mean(x[W == 0])) / sd
    page.show(f'{name} treated mean', cd.mean(x[W == 1]), 4 if name in ('tfidf', 'y0', 'y1') else 2,
              section='What randomization balances')
    page.show(f'{name} control mean', cd.mean(x[W == 0]), 4 if name in ('tfidf', 'y0', 'y1') else 2,
              section='What randomization balances')
    page.show(f'{name} d', d, 2, section='What randomization balances')
page.show('y0 all mean', cd.mean(y0), 4, section='What randomization balances')
page.show('y1 all mean', cd.mean(y1), 4, section='What randomization balances')
# the decomposition of the error: tau_hat - tau_fp = (treated Y(1) - all Y(1)) - (control Y(0) - all Y(0))
e1 = cd.mean(y1[W == 1]) - cd.mean(y1)
e0 = cd.mean(y0[W == 0]) - cd.mean(y0)
page.show('e1', e1, 4, section='What randomization balances')
page.show('e0', e0, 4, section='What randomization balances')
page.show('e1 - e0', e1 - e0, 4, section='What randomization balances')
page.show('tau_fp', tau_fp, 4, near='raises')
shares = {k: [] for k in ('tfidf', 'nrel', 'qterms', 'y0', 'any3')}
corr_d = []
for s in range(1, 31):
    r = np.random.default_rng(51_000_000 + s)
    Wm = cd.assignments(r, n, N1, 20_000).astype(float)
    ds = {}
    for name in ('tfidf', 'nrel', 'qterms', 'y0'):
        x = covs[name]
        sd = math.sqrt(cd.var1(x) * n / (N1 * (n - N1)))
        ds[name] = ((Wm @ x) / N1 - ((1 - Wm) @ x) / (n - N1)) / sd
        shares[name].append(float(np.mean(np.abs(ds[name]) > Z)))
    any3 = (np.abs(ds['tfidf']) > Z) | (np.abs(ds['nrel']) > Z) | (np.abs(ds['qterms']) > Z)
    shares['any3'].append(float(np.mean(any3)))
    corr_d.append(float(np.corrcoef(ds['tfidf'], ds['y0'])[0, 1]))
for name in ('tfidf', 'nrel', 'qterms', 'y0', 'any3'):
    show3(f'share {name}', shares[name], 3, section='What randomization balances')
show3('corr d tfidf y0', corr_d, 3, section='What randomization balances')
page.show('corr tfidf y0', cd.cov1(covs['tfidf'], y0) / math.sqrt(cd.var1(covs['tfidf']) * cd.var1(y0)), 3,
          section='What randomization balances')


# ------------------------------------------------------------------ 2. FRT
def frt(r, Wv, yobs, B, studentized=False):
    """Monte Carlo FRT p-value (b + 1)/(B + 1), two-sided, for the difference in means or the
    studentized statistic; yobs is the observed outcome vector (fixed under the sharp null)."""
    m1 = int(Wv.sum())
    Pm = cd.permuted_assignments(r, len(yobs), m1, B).astype(float)
    allW = np.vstack([Wv[None, :].astype(float), Pm])
    s1 = allW @ yobs
    s0 = (1 - allW) @ yobs
    mm1 = s1 / m1
    mm0 = s0 / (len(yobs) - m1)
    T = mm1 - mm0
    if studentized:
        q1 = allW @ (yobs ** 2) - m1 * mm1 ** 2
        q0 = (1 - allW) @ (yobs ** 2) - (len(yobs) - m1) * mm0 ** 2
        T = T / np.sqrt(q1 / (m1 - 1) / m1 + q0 / (len(yobs) - m1 - 1) / (len(yobs) - m1))
    b = int(np.sum(np.abs(T[1:]) >= abs(T[0]) - 1e-12))
    return (b + 1) / (B + 1)


yobs = np.where(W == 1, y1, y0)
p_dm = frt(np.random.default_rng(52_000_000), W, yobs, 99_999)
p_t = frt(np.random.default_rng(52_000_000), W, yobs, 99_999, studentized=True)
page.show('frt p dm', p_dm, 3, near='randomization test')
page.show('frt p t', p_t, 3, near='studentized')
tau_hat = float(cd.diff_means(W[None, :], y1, y0)[0])
page.show('tau hat', tau_hat, 4, near='comes out')
v_hat = float(cd.neyman_hat(W[None, :], y1, y0)[0])
p_neyman = 2 * (1 - NormalDist().cdf(abs(tau_hat) / math.sqrt(v_hat)))
page.show('neyman p', p_neyman, 3, near='normal')
power_dm, power_ney = [], []
V, EV = cd.neyman(y1, y0, N1)
for s in range(1, 31):
    r = np.random.default_rng(53_000_000 + s)
    Wm = cd.assignments(r, n, N1, 1_000)
    rej = 0
    for Wv in Wm:
        yo = np.where(Wv == 1, y1, y0)
        rej += frt(r, Wv, yo, 499) <= 0.05
    power_dm.append(rej / 1_000)
    th = cd.diff_means(Wm, y1, y0)
    vh = cd.neyman_hat(Wm, y1, y0)
    power_ney.append(float(np.mean(np.abs(th) > Z * np.sqrt(vh))))
show3('power frt', power_dm, 3, near='power')
show3('power neyman', power_ney, 3, near='power')
pred_power = (1 - NormalDist().cdf(Z * math.sqrt(EV / V) - tau_fp / math.sqrt(V))
              + NormalDist().cdf(-Z * math.sqrt(EV / V) - tau_fp / math.sqrt(V)))
page.show('predicted power', pred_power, 3, near='power')


# ------------------------------------------------------------------ 3. weak null
def perm_var_expectation(a1, a0, m1):
    """Theorem 3: E[s^2] n/(n1 n0) for the observed outcomes, exact."""
    nn = len(a1)
    m0 = nn - m1
    pp = m1 / nn
    t = a1 - a0
    Es2 = (pp * cd.var1(a1) + (1 - pp) * cd.var1(a0) + nn / (nn - 1) * pp * (1 - pp) * cd.mean(t) ** 2
           - pp * (1 - pp) * cd.var1(t) / (nn - 1))
    return Es2 * nn / (m1 * m0)


y1w = y1 - tau_fp
assert abs(cd.mean(y1w - y0)) < 1e-15
levels = {}
for m1 in (25, 113, 200):
    Vw, _ = cd.neyman(y1w, y0, m1)
    Ep = perm_var_expectation(y1w, y0, m1)
    # closed form of the difference (Theorem 3)
    m0 = n - m1
    diff = (cd.var1(y1w) - cd.var1(y0)) * (m1 - m0) / (m1 * m0) + cd.var1(y1w - y0) * (n - 2) / (n * (n - 1))
    assert abs((Ep - Vw) - diff) < 1e-15
    pred = 2 * (1 - NormalDist().cdf(Z * math.sqrt(Ep / Vw)))
    levels[m1] = (Ep / Vw, pred)
    page.show(f'Ep/V {m1}', Ep / Vw, 3, section='The sharp null and the weak null')
    page.show(f'pred level {m1}', pred, 3, section='The sharp null and the weak null')
# simulation check of Theorem 3 (mean permutation variance over assignments)
r = np.random.default_rng(54_000_000)
Wm = cd.assignments(r, n, 25, 200_000).astype(float)
Yo = Wm * y1w + (1 - Wm) * y0
s2 = Yo.var(axis=1, ddof=1)
ratio_check = float(np.mean(s2 * n / (25 * 200))) / perm_var_expectation(y1w, y0, 25)
assert abs(ratio_check - 1) < 0.003, ratio_check
print('Theorem 3 simulation ratio', ratio_check)
sim_levels = {}
for m1 in (25, 200):
    lv_dm, lv_t, lv_ney = [], [], []
    for s in range(1, 31):
        r = np.random.default_rng(54_000_000 + 1000 * m1 + s)
        Wm = cd.assignments(r, n, m1, 1_000)
        a = b = 0
        for Wv in Wm:
            yo = np.where(Wv == 1, y1w, y0)
            a += frt(r, Wv, yo, 499) <= 0.05
            b += frt(r, Wv, yo, 499, studentized=True) <= 0.05
        lv_dm.append(a / 1_000)
        lv_t.append(b / 1_000)
        th = cd.diff_means(Wm, y1w, y0)
        vh = cd.neyman_hat(Wm, y1w, y0)
        lv_ney.append(float(np.mean(np.abs(th) > Z * np.sqrt(vh))))
    show3(f'level dm {m1}', lv_dm, 3, section='The sharp null and the weak null')
    show3(f'level t {m1}', lv_t, 3, section='The sharp null and the weak null')
    show3(f'level neyman {m1}', lv_ney, 3, section='The sharp null and the weak null')
    sim_levels[m1] = {'dm': cd.med_iqr(lv_dm), 'studentized': cd.med_iqr(lv_t), 'neyman': cd.med_iqr(lv_ney)}
(cd.HERE / 'data' / 'randomized-experiments.json').write_text(
    json.dumps({'weak_null_levels': {str(k): v for k, v in sim_levels.items()},
                'note': 'median, 25th and 75th percentile over 30 seeds of 1,000 experiments'}, indent=1) + chr(10),
    encoding='utf-8')
page.show('S1w', cd.var1(y1w), 4, section='The sharp null and the weak null')
page.show('S0', cd.var1(y0), 4, section='The sharp null and the weak null')


# ------------------------------------------------------------------ 4. inverting the test
def pvalue_fixed(c, Pm, Wv, yv):
    """FRT p-value of H0(c): Y_i(1) - Y_i(0) = c for all i, with the statistic |tau_hat(adj) - 0|
    where adj = Y - c W, using a fixed set Pm of random assignments (rows)."""
    adj = yv - c * Wv
    m1 = int(Wv.sum())
    m0 = len(yv) - m1
    T0 = adj[Wv == 1].mean() - adj[Wv == 0].mean()
    T = (Pm @ adj) / m1 - ((1 - Pm) @ adj) / m0
    b = int(np.sum(np.abs(T) >= abs(T0) - 1e-12))
    return (b + 1) / (Pm.shape[0] + 1)


Pfix = cd.assignments(np.random.default_rng(55_000_000), n, N1, 19_999).astype(float)
Wf = W.astype(float)


def endpoint(lo, hi):
    # lo accepted, hi rejected (or the reverse); bisection to 1e-6
    acc_lo = pvalue_fixed(lo, Pfix, Wf, yobs) > 0.05
    for _ in range(40):
        mid = (lo + hi) / 2
        if (pvalue_fixed(mid, Pfix, Wf, yobs) > 0.05) == acc_lo:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


assert pvalue_fixed(tau_hat, Pfix, Wf, yobs) > 0.05
ci_lo = endpoint(tau_hat, tau_hat - 0.5)
ci_hi = endpoint(tau_hat, tau_hat + 0.5)
grid = np.arange(-0.2, 0.2, 0.0005)
acc = [c for c in grid if pvalue_fixed(c, Pfix, Wf, yobs) > 0.05]
assert abs(min(acc) - ci_lo) < 0.001 and abs(max(acc) - ci_hi) < 0.001
assert all(pvalue_fixed(c, Pfix, Wf, yobs) > 0.05 for c in grid if ci_lo + 1e-4 < c < ci_hi - 1e-4)
page.show('ci frt lo', ci_lo, 3, section='Confidence intervals from the test')
page.show('ci frt hi', ci_hi, 3, section='Confidence intervals from the test')
page.show('ci ney lo', tau_hat - Z * math.sqrt(v_hat), 3, near='Neyman')
page.show('ci ney hi', tau_hat + Z * math.sqrt(v_hat), 3, near='Neyman')
cov_frt, cov_ney = [], []
for s in range(1, 31):
    r = np.random.default_rng(56_000_000 + s)
    Wm = cd.assignments(r, n, N1, 1_000)
    c = 0
    for Wv in Wm:
        yo = np.where(Wv == 1, y1, y0)
        Pm = cd.permuted_assignments(r, n, N1, 499).astype(float)
        c += pvalue_fixed(tau_fp, Pm, Wv.astype(float), yo) > 0.05
    cov_frt.append(c / 1_000)
    th = cd.diff_means(Wm, y1, y0)
    vh = cd.neyman_hat(Wm, y1, y0)
    cov_ney.append(float(np.mean(np.abs(th - tau_fp) <= Z * np.sqrt(vh))))
show3('cov frt', cov_frt, 3, section='Confidence intervals from the test')
show3('cov ney', cov_ney, 3, section='Confidence intervals from the test')

# ------------------------------------------------------------------ 5. Bernoulli
p = F(1, 2)
p_degenerate = 2 * p ** n
page.show('log10 P degenerate', math.log10(float(p_degenerate)), 1, section='Bernoulli and complete randomization')
a = y1 / 0.5 + y0 / 0.5
V_ht = 0.25 / n ** 2 * math.fsum(a ** 2)
a_shift = (y1 + 1) / 0.5 + (y0 + 1) / 0.5
V_ht_shift = 0.25 / n ** 2 * math.fsum(a_shift ** 2)
# difference in means under Bernoulli(1/2), conditional on 2 <= N1 <= n - 2 (so that it is defined);
# the conditional mean is tau_fp for every N1, so the variance is the average of Neyman's V(N1)
num = den = 0.0
for m1 in range(2, n - 1):
    w = math.comb(n, m1)
    Vm, _ = cd.neyman(y1, y0, m1)
    num += w * Vm
    den += w
V_bern = num / den
V_cr, _ = cd.neyman(y1, y0, 112)
V_cr113, _ = cd.neyman(y1, y0, 113)
page.show('V HT', V_ht, 6, section='Bernoulli and complete randomization')
page.show('V HT shift', V_ht_shift, 6, section='Bernoulli and complete randomization')
page.show('V bern dm', V_bern, 6, section='Bernoulli and complete randomization')
page.show('V cr 112', V_cr, 6, section='Bernoulli and complete randomization')
page.show('V cr 113', V_cr113, 6, section='Bernoulli and complete randomization')
page.show('HT ratio', V_ht / V_bern, 2, section='Bernoulli and complete randomization')
page.show('HT shift ratio', V_ht_shift / V_bern, 1, section='Bernoulli and complete randomization')
# check the HT variance formula by simulation
r = np.random.default_rng(57_000_000)
Wb = (r.random((200_000, n)) < 0.5).astype(float)
ht = ((Wb * y1) / 0.5 - ((1 - Wb) * y0) / 0.5).mean(axis=1)
assert abs(float(np.mean(ht)) - tau_fp) < 3 * math.sqrt(V_ht / 200_000) + 1e-9
assert abs(float(np.var(ht)) / V_ht - 1) < 0.01

# ------------------------------------------------------------------ 6. worked problems
WP = 'Worked problems'
# Problem 1: Fisher's lady tasting tea (as Ding 2024, section 3.5.2 reports it)
assert math.comb(8, 4) == 70
page.text('tea M', '70', section=WP)
page.show('tea p', F(1, 70), 3, section=WP)
page.text('tea 6 cups', '1/20', section=WP)
dist = [F(math.comb(4, k) * math.comb(4, 4 - k), 70) for k in range(5)]
page.text('tea dist', ', '.join(str(d) for d in dist), section=WP)
page.text('tea p3', str(dist[3] + dist[4]), section=WP)
# Problem 2: an FRT by enumeration on six units, three treated
Yobs6 = [F(9), F(7), F(8), F(3), F(5), F(4)]
W6 = (1, 1, 1, 0, 0, 0)


def dm6(w, y):
    t = [y[i] for i in range(6) if w[i]]
    c = [y[i] for i in range(6) if not w[i]]
    return sum(t) / 3 - sum(c) / 3


obs = dm6(W6, Yobs6)
allw = [tuple(1 if i in s else 0 for i in range(6)) for s in itertools.combinations(range(6), 3)]
vals = sorted(dm6(w, Yobs6) for w in allw)
cnt = sum(1 for w in allw if abs(dm6(w, Yobs6)) >= abs(obs))
page.text('p6 obs', str(obs), section=WP)
page.text('p6 count', str(cnt), section=WP)
page.text('p6 p', f'{cnt}/20', section=WP)
page.show('p6 p dec', F(cnt, 20), 2, section=WP)
# accepted constant effects: c such that the adjusted data are not rejected at 0.10 (smallest p is 2/20)
accepted = []
for c in [F(k, 3) for k in range(-6, 31)]:
    adj = [Yobs6[i] - c * W6[i] for i in range(6)]
    o = dm6(W6, adj)
    k = sum(1 for w in allw if abs(dm6(w, adj)) >= abs(o))
    if F(k, 20) > F(1, 10):
        accepted.append(c)
page.text('p6 ci lo', str(min(accepted)), section=WP)
page.text('p6 ci hi', str(max(accepted)), section=WP)
# Problem 3: Theorem 3 on the four-unit table of potential-outcomes, shifted to a zero average effect
Y1 = [F(7), F(5), F(4), F(2)]
Y0 = [F(3), F(4), F(1), F(2)]
Y1w = [v - 2 for v in Y1]


def fvar(v):
    m = sum(v) / len(v)
    return sum((t - m) ** 2 for t in v) / (len(v) - 1)


pv = []
ests = []
for s in itertools.combinations(range(4), 2):
    yo = [Y1w[i] if i in s else Y0[i] for i in range(4)]
    pv.append(fvar(yo) * 4 / (2 * 2))
    ests.append(sum(Y1w[i] for i in s) / 2 - sum(Y0[i] for i in range(4) if i not in s) / 2)
Epv = sum(pv) / 6
Vw = sum(e ** 2 for e in ests) / 6
tw = [a_ - b_ for a_, b_ in zip(Y1w, Y0)]
pred = fvar(Y1w) / 2 + fvar(Y0) / 2 - fvar(tw) / (4 * 3)
assert Epv == pred
assert Vw == fvar(Y1w) / 2 + fvar(Y0) / 2 - fvar(tw) / 4
page.text('wp3 Epv', str(Epv), section=WP)
page.text('wp3 V', str(Vw), section=WP)
page.text('wp3 diff', str(Epv - Vw), section=WP)
assert Epv - Vw == fvar(tw) * 2 / (4 * 3)
page.done()
