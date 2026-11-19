"""Numbers for the library article `potential-outcomes` (Potential Outcomes and the Average Treatment
Effect), statistics collection, unit Study Design, Sampling and Causal Inference.

Any Python with NumPy (system Python or the repository environment); about one minute. Reads
data/cranfield-science-table.json (build_cranfield_science_table.py). Run from the repository root:

    python tools/experiments/statistics/potential-outcomes.py [--draft]

Sections:
1. The science table: the 225 Cranfield queries, Y(1) = AP of BM25 with Porter stemming, Y(0) = AP
   without; unit effects, their mean, spread, signs; variances and the correlation of Y(1) and Y(0).
2. The running experiment: one complete randomization of 113 stemmed and 112 unstemmed queries
   (seed 2026); difference in means, Neyman's variance estimate and interval; the effect on the treated.
3. The exact variance (Theorem 2), the expectation of Neyman's estimator (Theorem 3), the bound of
   Corollary 1.
4. Simulation: 30 seeds (41,000,000 + s), 20,000 assignments each: bias, variance, expected
   variance estimate, coverage of the 95% interval; the same for the constant-effect table
   Y(1) = Y(0) + tau_fp.
5. The superpopulation (Theorem 5): the 225 queries as an infinite population sampled with
   replacement, n = 60, n1 = 30; 30 seeds (42,000,000 + s) x 20,000 experiments.
6. Regression adjustment on the TF-IDF AP (Theorem 6 for fixed slopes; Lin's and the pooled OLS
   estimators by simulation, 30 seeds (43,000,000 + s) x 5,000 assignments, n1 = 113 and 45).
7. Worked problems in exact arithmetic.
"""
import itertools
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

page = Page('potential-outcomes', allow_missing=('--draft' in sys.argv))
Z = NormalDist().inv_cdf(0.975)


def show3(label, values, places, near=None, section=None):
    m, lo, hi = cd.med_iqr(values)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ------------------------------------------------------------------ 1. science table
sc = cd.science()
y1, y0 = cd.stemming(sc)
n = len(y1)
tau = y1 - y0
tau_fp = cd.mean(tau)
S1, S0, St = cd.var1(y1), cd.var1(y0), cd.var1(tau)
S10 = cd.cov1(y1, y0)
assert abs(2 * S10 - (S1 + S0 - St)) < 1e-15            # Lemma 2
page.show('n', n, 0, near='queries')
page.show('mean Y(1)', cd.mean(y1), 3, near='stemming')
page.show('mean Y(0)', cd.mean(y0), 3, near='stemming')
page.show('tau_fp', tau_fp, 4, near='average')
pos, neg, zero = int((tau > 0).sum()), int((tau < 0).sum()), int((tau == 0).sum())
page.show('positive', pos, 0, near='raises')
page.show('negative', neg, 0, near='lowers')
page.show('zero', zero, 0, near='unchanged')
imin, imax = int(np.argmin(tau)), int(np.argmax(tau))
page.show('min tau', tau[imin], 3, near='query')
page.show('max tau', tau[imax], 3, near='query')
page.text('min query', sc['qids'][imin], near='query')
page.text('max query', sc['qids'][imax], near='query')
page.show('S1^2', S1, 4, near='S_1^2')
page.show('S0^2', S0, 4, near='S_0^2')
page.show('Stau^2', St, 4, near='S_\\tau^2')
page.show('S10', S10, 4, near='S_{10}')
page.show('corr', S10 / math.sqrt(S1 * S0), 3, near='correlation')
page.show('sd tau', math.sqrt(St), 3, near='standard deviation')
# first five rows of the table
for i in range(5):
    page.show(f'row {i + 1} Y1', y1[i], 3, section='Two outcomes for every unit')
    page.show(f'row {i + 1} Y0', y0[i], 3, section='Two outcomes for every unit')
    page.show(f'row {i + 1} tau', tau[i], 3, section='Two outcomes for every unit')
# medians: the median of the differences is not the difference of the medians
med_tau = float(np.median(tau))
med_diff = float(np.median(y1) - np.median(y0))
page.show('median of tau', med_tau, 4, near='median')
page.show('difference of medians', med_diff, 4, near='median')

# ------------------------------------------------------------------ 2. the running experiment
N1 = 113
rng = np.random.default_rng(2026)
W = cd.assignments(rng, n, N1, 1)[0]
assert W.sum() == N1
tau_hat = float(cd.diff_means(W[None, :], y1, y0)[0])
v_hat = float(cd.neyman_hat(W[None, :], y1, y0)[0])
se_hat = math.sqrt(v_hat)
s1 = cd.var1(y1[W == 1])
s0 = cd.var1(y0[W == 0])
page.show('n1', N1, 0, near='stemmed')
page.show('n0', n - N1, 0, near='are not')
page.show('mean treated', cd.mean(y1[W == 1]), 4, near='treated')
page.show('mean control', cd.mean(y0[W == 0]), 4, near='control')
page.show('tau hat', tau_hat, 4, near='0.2992')
page.show('s1^2', s1, 4, near='s_1^2')
page.show('s0^2', s0, 4, near='s_0^2')
page.show('se hat', se_hat, 4, near='standard error')
page.show('ci lo', tau_hat - Z * se_hat, 3, near='interval')
page.show('ci hi', tau_hat + Z * se_hat, 3, near='interval')
page.show('error of running experiment', tau_hat - tau_fp, 4, near='error')
# the single-unit unbiased estimate for query 1 with p = 1/2
page.show('unit 1 value if treated', y1[0] / 0.5, 3, near='query 1')
page.show('unit 1 value if control', -y0[0] / 0.5, 3, near='query 1')
att = cd.mean(tau[W == 1])
atc = cd.mean(tau[W == 0])
page.show('tau_fp,t', att, 4, near='treated')
page.show('tau_fp,c', atc, 4, near='others')
assert abs((N1 * att + (n - N1) * atc) / n - tau_fp) < 1e-15

# ------------------------------------------------------------------ 3. exact variance
V, EV = cd.neyman(y1, y0, N1)
page.show('V', V, 6, near='variance')
page.show('sd', math.sqrt(V), 4, near='standard deviation')
page.show('E Vhat', EV, 6, near=r'E[\hat V]')
page.show('sqrt E Vhat', math.sqrt(EV), 4, near=r'E[\hat V]')
page.show('ratio', EV / V, 3, near='ratio')
page.show('St/n', St / n, 6, near='S_\\tau^2/n')
p = N1 / n
bound = (math.sqrt((1 - p) / p) * math.sqrt(S1) + math.sqrt(p / (1 - p)) * math.sqrt(S0)) ** 2 / n
assert V <= bound + 1e-15 and bound <= EV + 1e-15
page.show('bound', bound, 6, near='bound')
page.show('bound/V', bound / V, 3, near='bound')
# the a-representation of Theorem 2
a = y1 / p + y0 / (1 - p)
assert abs(p * (1 - p) / n * cd.var1(a) - V) < 1e-15
# the within-query (paired) variance, for the remark on designs that see both outcomes
page.show('paired sd', math.sqrt(St / n), 4, near='both')
assert round(math.sqrt(V) / math.sqrt(St / n)) == 4          # "about four times larger"

# ------------------------------------------------------------------ 4. simulation
coverage, cover_c, bias, vratio, eratio = [], [], [], [], []
y1c = y0 + tau_fp                       # constant-effect table
Vc, EVc = cd.neyman(y1c, y0, N1)
assert abs(Vc - EVc) < 1e-15
for s in range(1, 31):
    r = np.random.default_rng(41_000_000 + s)
    Wm = cd.assignments(r, n, N1, 20_000)
    th = cd.diff_means(Wm, y1, y0)
    vh = cd.neyman_hat(Wm, y1, y0)
    bias.append(float(np.mean(th)) - tau_fp)
    vratio.append(float(np.var(th)) / V)
    eratio.append(float(np.mean(vh)) / EV)
    coverage.append(float(np.mean(np.abs(th - tau_fp) <= Z * np.sqrt(vh))))
    thc = cd.diff_means(Wm, y1c, y0)
    vhc = cd.neyman_hat(Wm, y1c, y0)
    cover_c.append(float(np.mean(np.abs(thc - tau_fp) <= Z * np.sqrt(vhc))))
show3('bias', bias, 5, near='bias')
show3('var ratio', vratio, 3, near='variance of the 20,000')
show3('E ratio', eratio, 3, near='variance estimates')
show3('coverage', coverage, 3, near='covered')
show3('coverage const', cover_c, 3, near='constant')
pred_cov = 2 * NormalDist().cdf(Z * math.sqrt(EV / V)) - 1
page.show('predicted coverage', pred_cov, 3, near='predict')

# ------------------------------------------------------------------ 5. superpopulation
ns, ns1 = 60, 30
sig1 = float(np.mean((y1 - y1.mean()) ** 2))        # divisor 225: the population variance
sig0 = float(np.mean((y0 - y0.mean()) ** 2))
Vsp = sig1 / ns1 + sig0 / (ns - ns1)
page.show('sp n', ns, 0, near='draws')
page.show('sp Var', Vsp, 6, near='sigma_1^2')
sp_var, sp_e, sp_bias = [], [], []
for s in range(1, 31):
    r = np.random.default_rng(42_000_000 + s)
    reps = 20_000
    idx = r.integers(0, n, size=(reps, ns))
    Wm = cd.assignments(r, ns, ns1, reps)
    Y1, Y0 = y1[idx], y0[idx]
    m1 = (Wm * Y1).sum(axis=1) / ns1
    m0 = ((1 - Wm) * Y0).sum(axis=1) / (ns - ns1)
    th = m1 - m0
    v1 = ((Wm * (Y1 - m1[:, None]) ** 2).sum(axis=1)) / (ns1 - 1)
    v0 = (((1 - Wm) * (Y0 - m0[:, None]) ** 2).sum(axis=1)) / (ns - ns1 - 1)
    vh = v1 / ns1 + v0 / (ns - ns1)
    sp_var.append(float(np.var(th)) / Vsp)
    sp_e.append(float(np.mean(vh)) / Vsp)
    sp_bias.append(float(np.mean(th)) - tau_fp)
show3('sp var ratio', sp_var, 3, near='superpopulation')
show3('sp E ratio', sp_e, 3, near='superpopulation')

# ------------------------------------------------------------------ 6. regression adjustment
x = sc['tfidf']
xc = x - x.mean()
Sx = cd.var1(x)
b1 = cd.cov1(y1, x) / Sx
b0 = cd.cov1(y0, x) / Sx
page.show('beta1', b1, 3, near='slope')
page.show('beta0', b0, 3, near='slope')
page.show('corr x y0', cd.cov1(x, y0) / math.sqrt(Sx * S0), 3, near='correlation')
reg = {}
for m1_ in (113, 45):
    pp = m1_ / n
    Vu, _ = cd.neyman(y1, y0, m1_)
    bstar = (1 - pp) * b1 + pp * b0
    Va, _ = cd.neyman(y1 - bstar * xc, y0 - bstar * xc, m1_)
    # Theorem 6: the minimum equals V - bstar^2 S_x^2 / (n p (1 - p))
    assert abs(Va - (Vu - bstar ** 2 * Sx / (n * pp * (1 - pp)))) < 1e-15
    bpool = pp * b1 + (1 - pp) * b0
    Vp, _ = cd.neyman(y1 - bpool * xc, y0 - bpool * xc, m1_)
    reg[m1_] = (Vu, Va, bstar, bpool, Vp)
    page.show(f'bstar {m1_}', bstar, 3, near='beta^*')
    if m1_ == 113:
        page.show(f'Vu/Va {m1_}', Vu / Va, 2, near='times smaller')
    else:
        page.show(f'bpool {m1_}', bpool, 3, near='pooled slope')
    if m1_ == 45:
        page.show(f'Vp/Va {m1_}', Vp / Va, 4, near='pooled')
        page.show('loss percent', 100 * (Vp / Va - 1), 2, near='loss')
    else:
        assert abs(Vp / Va - 1) < 1e-3


def ols_fits(Wm, m1_):
    """Unadjusted, pooled OLS (ANCOVA) and Lin's interacted estimators for each assignment."""
    Wf = Wm.astype(float)
    nn1 = Wf.sum(axis=1)
    nn0 = n - nn1
    Y = Wf * y1 + (1 - Wf) * y0
    unadj = (Wf * Y).sum(1) / nn1 - ((1 - Wf) * Y).sum(1) / nn0
    # Lin: separate regressions on centred x in each group; estimate = difference of intercepts
    lin = np.empty(len(Wm))
    anc = np.empty(len(Wm))
    for j in range(len(Wm)):
        t = Wf[j] == 1
        c = ~t
        xt, xcn = xc[t], xc[c]
        yt, yc = Y[j][t], Y[j][c]
        bt = np.polyfit(xt, yt, 1)
        bc = np.polyfit(xcn, yc, 1)
        lin[j] = np.polyval(bt, 0.0) - np.polyval(bc, 0.0)
        Xd = np.column_stack([np.ones(n), Wf[j], xc])
        coef = np.linalg.lstsq(Xd, Y[j], rcond=None)[0]
        anc[j] = coef[1]
    return unadj, lin, anc


for m1_ in (113, 45):
    Vu, Va, bstar, bpool, Vp = reg[m1_]
    r_lin, r_anc, b_lin = [], [], []
    for s in range(1, 31):
        r = np.random.default_rng(43_000_000 + 1000 * m1_ + s)
        Wm = cd.assignments(r, n, m1_, 5_000)
        unadj, lin, anc = ols_fits(Wm, m1_)
        r_lin.append(float(np.var(lin)) / Vu)
        r_anc.append(float(np.var(anc)) / Vu)
        b_lin.append(float(np.mean(lin)) - tau_fp)
    show3(f'lin ratio {m1_}', r_lin, 3, near=f'{m1_} of 225')
    show3(f'anc ratio {m1_}', r_anc, 3, near=f'{m1_} of 225')
    page.show(f'oracle ratio {m1_}', Va / Vu, 3, near=f'{m1_} of 225')
    print('lin bias', m1_, cd.med_iqr(b_lin))

# ------------------------------------------------------------------ 7. worked problems
WP = 'Worked problems'
Y1 = [F(7), F(5), F(4), F(2)]
Y0 = [F(3), F(4), F(1), F(2)]
X4 = [F(3), F(2), F(1), F(0)]
nn, k1 = 4, 2


def fvar(v):
    m = sum(v) / len(v)
    return sum((t - m) ** 2 for t in v) / (len(v) - 1)


T4 = [a - b for a, b in zip(Y1, Y0)]
tfp4 = sum(T4) / nn
ests, vhs, atts = [], [], []
for treated in itertools.combinations(range(nn), k1):
    ctrl = [i for i in range(nn) if i not in treated]
    e = sum(Y1[i] for i in treated) / k1 - sum(Y0[i] for i in ctrl) / (nn - k1)
    ests.append(e)
    vhs.append(fvar([Y1[i] for i in treated]) / k1 + fvar([Y0[i] for i in ctrl]) / (nn - k1))
    atts.append(sum(T4[i] for i in treated) / k1)
M = len(ests)
assert M == 6
Ee = sum(ests) / M
Ve = sum((e - Ee) ** 2 for e in ests) / M
EVh = sum(vhs) / M
assert Ee == tfp4 == 2
S1w, S0w, Stw = fvar(Y1), fvar(Y0), fvar(T4)
assert Ve == S1w / k1 + S0w / (nn - k1) - Stw / nn
assert EVh == S1w / k1 + S0w / (nn - k1)
assert sum(atts) / M == tfp4
page.text('wp estimates', ', '.join(str(e) for e in ests), section=WP)
page.show('wp S1', S1w, 4, section=WP)
page.show('wp S0', S0w, 4, section=WP)
page.show('wp St', Stw, 4, section=WP)
page.text('wp V', str(Ve), section=WP)
page.text('wp EV', str(EVh), section=WP)
page.text('wp atts', ', '.join(str(a_) for a_ in atts), section=WP)
# bound of Corollary 1 for the four-unit table, p = 1/2: (S1 + S0)^2 / n
bw = (math.sqrt(S1w) + math.sqrt(S0w)) ** 2 / nn
page.show('wp bound', bw, 4, section=WP)
page.show('wp bound gap', (math.sqrt(S1w) - math.sqrt(S0w)) ** 2 / nn, 4, section=WP)
assert abs(float(EVh) - bw - (math.sqrt(S1w) - math.sqrt(S0w)) ** 2 / nn) < 1e-12
# Problem 3: the fixed-slope adjustment with x = (3, 2, 1, 0)
Sxw = fvar(X4)
mx = sum(X4) / nn
b1w = sum((a - sum(Y1) / nn) * (xv - mx) for a, xv in zip(Y1, X4)) / (nn - 1) / Sxw
b0w = sum((a - sum(Y0) / nn) * (xv - mx) for a, xv in zip(Y0, X4)) / (nn - 1) / Sxw
bsw = (1 - F(k1, nn)) * b1w + F(k1, nn) * b0w
adj = []
for treated in itertools.combinations(range(nn), k1):
    ctrl = [i for i in range(nn) if i not in treated]
    e = sum(Y1[i] for i in treated) / k1 - sum(Y0[i] for i in ctrl) / (nn - k1)
    ex = sum(X4[i] for i in treated) / k1 - sum(X4[i] for i in ctrl) / (nn - k1)
    adj.append(e - bsw * ex)
Ea = sum(adj) / M
Va4 = sum((t - Ea) ** 2 for t in adj) / M
assert Ea == 2
assert Va4 == Ve - bsw ** 2 * Sxw / (nn * F(1, 4))
page.text('wp b1', str(b1w), section=WP)
page.text('wp b0', str(b0w), section=WP)
page.text('wp bstar', str(bsw), section=WP)
page.text('wp adj', ', '.join(str(t) for t in adj), section=WP)
page.text('wp Va', str(Va4), section=WP)
assert round(Ve / Va4) == 14                                  # "a factor of about 14"
page.done()
