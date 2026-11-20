"""Numbers for the library article `hidden-markov-models` (Hidden Markov Models), statistics collection,
unit Stochastic Processes and Time Series.

Needs the system Python (pandas for the NCHS loader, SciPy); about 3 minutes. Data: Iowa's weekly deaths
from all causes, 2014 to 2019 (313 weeks), NCHS dataset 3yf8-kanr through ledata.iowa_weekly() and
applied-statistics/distdata.weekly_deaths() (hash-checked); the week-ending dates are read from the same
cached file. Run from the repository root:

    python tools/experiments/statistics/hidden-markov-models.py [--draft]

Sections:
1. Worked example in exact fractions: a two-state model with two kinds of observation, the forward and
   backward variables, the likelihood by enumeration of all paths, posterior probabilities, Viterbi.
2. The impossible marginal path (three states, an uninformative observation).
3. Iowa: Poisson and negative binomial fits; Poisson hidden Markov models with 2 and 3 states fitted by
   Baum-Welch (EM) from 20 random starts each (seeds 1 to 20 of default_rng(11,000 + K)), log-likelihoods,
   AIC and BIC; underflow of the unscaled forward pass; the fitted chain (mean sojourns, stationary shares,
   implied autocorrelation); Viterbi and posterior decoding against the calendar; the spells of the high
   regime by winter.
4. Simulation from the fitted two-state model: 30 seeds (13,000,000 + s), 313 weeks each: decoding
   accuracy with the true parameters (Viterbi and posterior), Baum-Welch from 10 random starts per seed
   (estimates, how many starts reach the best maximum); and a harder model with close means.
"""
import math
import os
import sys
import tempfile
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import optimize
from scipy.special import gammaln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import ledata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('hidden-markov-models', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text


def med_iqr(v):
    v = np.sort(np.asarray(v, dtype=float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


def show3(label, v, places, near=None, section=None):
    for name, x in zip(('median', 'q1', 'q3'), med_iqr(v)):
        show(f'{label} {name}', x, places, near=near, section=section)


# ------------------------------------------------------------------ HMM machinery (floats, scaled)
def log_emis(y, lam):
    """T x K matrix of ln f_k(y_t) for Poisson emissions."""
    y = np.asarray(y, dtype=float)
    return y[:, None] * np.log(lam)[None, :] - lam[None, :] - gammaln(y + 1)[:, None]


def forward(LE, mu, P):
    """Scaled forward pass (Rabiner's scaling, applied to emissions shifted by their row maximum).
    Returns log-likelihood, scaled alphas (rows sum to 1), scale factors c_t, shifted emissions E."""
    off = LE.max(axis=1)
    E = np.exp(LE - off[:, None])
    T, K = E.shape
    A = np.empty((T, K))
    c = np.empty(T)
    a = mu * E[0]
    for t in range(T):
        if t:
            a = (A[t - 1] @ P) * E[t]
        c[t] = a.sum()
        A[t] = a / c[t]
    ll = math.fsum(np.log(c)) + math.fsum(off)
    return ll, A, c, E


def backward(P, E, c):
    T, K = E.shape
    B = np.empty((T, K))
    B[-1] = 1.0
    for t in range(T - 2, -1, -1):
        B[t] = (P @ (E[t + 1] * B[t + 1])) / c[t + 1]
    return B


def posteriors(LE, mu, P):
    ll, A, c, E = forward(LE, mu, P)
    B = backward(P, E, c)
    g = A * B
    g /= g.sum(axis=1, keepdims=True)
    xi = np.zeros_like(P)
    for t in range(len(c) - 1):
        x = A[t][:, None] * P * (E[t + 1] * B[t + 1])[None, :]
        xi += x / x.sum()
    return ll, g, xi


def baum_welch(y, mu, P, lam, tol=1e-9, max_iter=5000):
    y = np.asarray(y, dtype=float)
    lls = []
    for it in range(max_iter):
        ll, g, xi = posteriors(log_emis(y, lam), mu, P)
        lls.append(ll)
        mu = g[0].copy()
        P = xi / xi.sum(axis=1, keepdims=True)
        lam = (g * y[:, None]).sum(axis=0) / g.sum(axis=0)
        if it and lls[-1] - lls[-2] < tol:
            break
    ll = posteriors(log_emis(y, lam), mu, P)[0]
    lls.append(ll)
    assert all(b >= a - 1e-7 for a, b in zip(lls, lls[1:])), 'likelihood fell'   # EM monotonicity
    return ll, mu, P, lam, len(lls) - 1


def viterbi(LE, mu, P):
    with np.errstate(divide='ignore'):
        lP, lmu = np.log(P), np.log(mu)
    d = lmu + LE[0]
    psi = []
    for t in range(1, len(LE)):
        s = d[:, None] + lP
        psi.append(s.argmax(axis=0))
        d = s.max(axis=0) + LE[t]
    z = [int(d.argmax())]
    for t in range(len(LE) - 2, -1, -1):
        z.append(int(psi[t][z[-1]]))
    return np.array(z[::-1]), float(d.max())


def random_start(rng, y, K):
    lam = np.sort(rng.uniform(y.min(), y.max(), K))
    P = np.empty((K, K))
    for j in range(K):
        stay = rng.uniform(0.5, 0.99)
        rest = rng.dirichlet(np.ones(K - 1)) * (1 - stay) if K > 1 else []
        P[j] = np.insert(rest, j, stay)
    return np.ones(K) / K, P, lam


def fit(y, K, starts, seed_base):
    runs = []
    for s in starts:
        rng = np.random.default_rng(seed_base + s)
        mu0, P0, lam0 = random_start(rng, np.asarray(y, float), K)
        runs.append(baum_welch(y, mu0, P0, lam0))
    return runs


def sort_states(mu, P, lam):
    o = np.argsort(lam)
    return mu[o], P[np.ix_(o, o)], lam[o]


# ------------------------------------------------------------------ 1. exact worked example
print('=== 1. Exact example ===')
mu_e = [F(1, 2), F(1, 2)]
P_e = [[F(3, 4), F(1, 4)], [F(1, 4), F(3, 4)]]
f_e = {'many': [F(1, 5), F(4, 5)], 'few': [F(4, 5), F(1, 5)]}      # state 1 = low, state 2 = high
obs = ['many', 'many', 'few']
alpha = [[mu_e[k] * f_e[obs[0]][k] for k in range(2)]]
for t in range(1, 3):
    alpha.append([sum(alpha[-1][j] * P_e[j][k] for j in range(2)) * f_e[obs[t]][k] for k in range(2)])
lik = sum(alpha[-1])
# enumeration of all 8 paths
enum = F(0)
best_path, best_p = None, F(-1)
for z0 in range(2):
    for z1 in range(2):
        for z2 in range(2):
            pz = mu_e[z0] * f_e[obs[0]][z0] * P_e[z0][z1] * f_e[obs[1]][z1] * P_e[z1][z2] * f_e[obs[2]][z2]
            enum += pz
            if pz > best_p:
                best_path, best_p = (z0, z1, z2), pz
assert lik == enum
assert alpha[0] == [F(1, 10), F(2, 5)]
assert alpha[1] == [F(1, 5) * (F(1, 10) * F(3, 4) + F(2, 5) * F(1, 4)), F(4, 5) * (F(1, 10) * F(1, 4) + F(2, 5) * F(3, 4))]
assert alpha[1] == [F(7, 200), F(13, 50)]
beta = [None, None, [F(1), F(1)]]
for t in (1, 0):
    beta[t] = [sum(P_e[j][k] * f_e[obs[t + 1]][k] * beta[t + 1][k] for k in range(2)) for j in range(2)]
for t in range(3):
    assert sum(alpha[t][k] * beta[t][k] for k in range(2)) == lik
gamma = [[alpha[t][k] * beta[t][k] / lik for k in range(2)] for t in range(3)]
show('lik', lik, 4, section='Worked problems')
text('lik fraction', f'{lik.numerator}/{lik.denominator}', section='Worked problems')
text('alpha3 low', f'{alpha[2][0].numerator}/{alpha[2][0].denominator}', section='Worked problems')
text('alpha3 high', f'{alpha[2][1].numerator}/{alpha[2][1].denominator}', section='Worked problems')
for t in range(3):
    show(f'gamma high t={t + 1}', gamma[t][1], 3, section='Worked problems')
assert best_path == (1, 1, 0)
# Viterbi exact
delta = [[mu_e[k] * f_e[obs[0]][k] for k in range(2)]]
for t in range(1, 3):
    delta.append([max(delta[-1][j] * P_e[j][k] for j in range(2)) * f_e[obs[t]][k] for k in range(2)])
assert max(delta[-1]) == best_p
text('viterbi prob', f'{best_p.numerator}/{best_p.denominator}', section='Worked problems')
show('viterbi share', best_p / lik, 3, section='Worked problems')
# paths count for Iowa
digits = len(str(2 ** 313))
show('2^313 digits', digits, 0, near='digits')
show('2^313 exponent', digits - 1, 0, near='paths')

# ------------------------------------------------------------------ 2. impossible marginal path
mu3 = [F(2, 5), F(3, 10), F(3, 10)]
P3 = [[F(1), F(0), F(0)], [F(0), F(0), F(1)], [F(0), F(0), F(1)]]
paths = {(a, b): mu3[a] * P3[a][b] for a in range(3) for b in range(3)}
m1 = [sum(p for (a, b), p in paths.items() if a == k) for k in range(3)]
m2 = [sum(p for (a, b), p in paths.items() if b == k) for k in range(3)]
assert m1.index(max(m1)) == 0 and m2.index(max(m2)) == 2 and paths[(0, 2)] == 0
assert max(paths.values()) == F(2, 5) and max(paths, key=paths.get) == (0, 0)
show('marginal t2 C', m2[2], 1, section='Worked problems', near='C')

# ------------------------------------------------------------------ 3. Iowa
print('=== 3. Iowa ===')
cancer, y = ledata.iowa_weekly()
import pandas as pd  # noqa: E402  (system Python)
raw = pd.read_csv(Path(tempfile.gettempdir()) / 'nchs-weekly-deaths-2014-2019-3yf8-kanr.csv')
io = raw[raw['Jurisdiction of Occurrence'] == 'Iowa'].sort_values(['MMWR Year', 'MMWR Week'])
assert (io['All  Cause'].to_numpy() == y).all()
dates = pd.to_datetime(io['Week Ending Date'], format='%m/%d/%Y').reset_index(drop=True)
T = len(y)
show('weeks', T, 0, near='weeks')
show('mean', math.fsum(y) / T, 2, near='mean')
show('min', int(y.min()), 0, near='fewest')
show('max', int(y.max()), 0, near='most')
assert str(dates.iloc[0].date()) == '2014-01-04' and str(dates.iloc[-1].date()) == '2019-12-28'
# Poisson and negative binomial
lam_hat = math.fsum(y) / T
ll_pois = math.fsum(y * math.log(lam_hat) - lam_hat - gammaln(y + 1))
k_hat = optimize.brentq(lambda k: ledata.negbin_profile_score(k, y), 10, 5000, xtol=1e-12)
ll_nb = ledata.negbin_loglik(lam_hat, k_hat, y)
show('ll Poisson', ll_pois, 2)
show('ll NB', ll_nb, 2)
show('k hat', k_hat, 1, near='shape')
var_y = float(np.var(y))
show('variance / mean', var_y / lam_hat, 2, near='variance')
# HMM fits
fits = {}
for K in (2, 3):
    runs = fit(y, K, range(1, 21), 11_000 + K * 1000)
    lls = np.array([r[0] for r in runs])
    best = runs[int(lls.argmax())]
    reach = int((lls > lls.max() - 1e-4).sum())
    fits[K] = (best, reach, runs)
    print(K, 'best', best[0], 'reached by', reach, 'iterations', [r[4] for r in runs][:5])
(ll2, mu2, P2, lam2, it2), reach2, runs2 = fits[2]
mu2, P2, lam2 = sort_states(mu2, P2, lam2)
(ll3, mu3f, P3f, lam3, it3), reach3, runs3 = fits[3]
mu3f, P3f, lam3 = sort_states(mu3f, P3f, lam3)
show('ll HMM2', ll2, 2)
show('ll HMM3', ll3, 2)
show('gain over NB', ll2 - ll_nb, 2, near='raises the log-likelihood')
text('reach2', f'{reach2} of 20', near='random starts')
text('reach3', f'{reach3} of 20', near='random starts')
show('lam low', lam2[0], 1, near='low')
show('lam high', lam2[1], 1, near='high')
show('p12', P2[0, 1], 4, near='low')
show('p12 5dp', P2[0, 1], 5, near='unrounded')
show('p21', P2[1, 0], 4, near='high')
show('p21 5dp', P2[1, 0], 5, near='unrounded')
show('sojourn low', 1 / P2[0, 1], 1, near='weeks')
show('sojourn high', 1 / P2[1, 0], 1, near='weeks')
pi2 = np.array([P2[1, 0], P2[0, 1]]) / (P2[0, 1] + P2[1, 0])
assert np.allclose(pi2 @ P2, pi2)
show('stationary high share', pi2[1], 3, near='share')
assert mu2.max() > 1 - 1e-6                         # the initial distribution goes to a vertex
show('first week posterior state', int(np.argmax(mu2)) + 1, 0, near='first week')
for k in range(3):
    show(f'lam3 {k}', lam3[k], 1, near='three')
# parameter counts, AIC, BIC
def aic(ll, p):
    return -2 * ll + 2 * p


def bic(ll, p):
    return -2 * ll + p * math.log(T)


for name, ll, p in (('Poisson', ll_pois, 1), ('NB', ll_nb, 2), ('HMM2', ll2, 5), ('HMM3', ll3, 11)):
    show(f'AIC {name}', aic(ll, p), 1)
    show(f'BIC {name}', bic(ll, p), 1)
# underflow of the unscaled forward pass
LE2 = log_emis(y, lam2)
a = mu2 * np.exp(LE2[0])
under_t = None
for t in range(1, T):
    a = (a @ P2) * np.exp(LE2[t])
    if under_t is None and a.max() == 0.0:
        under_t = t + 1
        break
show('underflow week', under_t, 0, near='week')
show('log10 likelihood', ll2 / math.log(10), 0, near='10^')
show('log10 smallest normal', math.log10(sys.float_info.min), 0, near='normalized')
show('log10 smallest denormal', math.log10(5e-324), 0, near='denormalized')
assert 5e-324 > 0 and 5e-324 / 2 == 0.0
show('rate gap', lam2[1] - lam2[0], 1, near='differ by')
show('sqrt mean', math.sqrt(lam_hat), 1, near='differ by')
# implied moments of the stationary model
dl = lam2[1] - lam2[0]
EY = pi2 @ lam2
VY = EY + dl ** 2 * pi2[0] * pi2[1]
lamP = 1 - P2[0, 1] - P2[1, 0]
rho1 = dl ** 2 * pi2[0] * pi2[1] * lamP / VY
show('implied mean', EY, 1, near='implied')
show('implied sd', math.sqrt(VY), 1, near='implied')
show('sample sd', math.sqrt(var_y), 1, near='sample')
show('second eigenvalue', lamP, 3, near='eigenvalue')
show('implied rho1', rho1, 2, near='lag 1')
show('Delta^2 pi1 pi2', dl ** 2 * pi2[0] * pi2[1], 0, section='Worked problems')
show('pi low', pi2[0], 3, section='Worked problems')
show('expected switches each way', (T - 1) * pi2[0] * P2[0, 1], 0, near='switches')
show('rho at 26', dl ** 2 * pi2[0] * pi2[1] * lamP ** 26 / VY, 2, near='26')
yc = y - y.mean()
acf = lambda h: math.fsum(yc[:T - h] * yc[h:]) / math.fsum(yc * yc)
show('sample acf 1', acf(1), 2, near='lag 1')
show('sample acf 26', acf(26), 2, near='lag 26')
# decoding
z_v, lv = viterbi(LE2, mu2, P2)
_, g2, _ = posteriors(LE2, mu2, P2)
z_p = g2.argmax(axis=1)
high = z_v == 1
show('high weeks', int(high.sum()), 0, near='high regime')
show('viterbi vs posterior differ', int((z_v != z_p).sum()), 0, near='differ')
months = dates.dt.month.to_numpy()
winter = np.isin(months, [12, 1, 2, 3])
show('high weeks in Dec-Mar', int((high & winter).sum()), 0, near='December')
show('Dec-Mar weeks', int(winter.sum()), 0, near='December')
show('high weeks in Jun-Aug', int((high & np.isin(months, [6, 7, 8])).sum()), 0, near='June to August')
# spells of the high regime
spells = []
t = 0
while t < T:
    if high[t]:
        s = t
        while t < T and high[t]:
            t += 1
        spells.append((s, t - 1))
    else:
        t += 1
show('number of high spells', len(spells), 0, near='spells')
for s, e in spells:
    print('   spell', dates.iloc[s].date(), dates.iloc[e].date(), e - s + 1)
long_spells = [(s, e) for s, e in spells if e - s + 1 >= 4]
show('long spells', len(long_spells), 0, near='spells')
for s, e in long_spells:
    text('spell start', f'{dates.iloc[s]:%B} {dates.iloc[s].day}, {dates.iloc[s].year}', near='spell')
    show('spell len', e - s + 1, 0, near=f'{dates.iloc[s]:%B} {dates.iloc[s].day}, {dates.iloc[s].year}')
# posterior uncertainty: weeks with max posterior below 0.9
unc = np.where(g2.max(axis=1) < 0.9)[0]
show('uncertain weeks', len(unc), 0, near='0.9')
changes = np.where(np.diff(z_v) != 0)[0]          # a change between weeks c and c + 1
near_sw = sum(1 for t in unc if any(c - 1 <= t <= c + 2 for c in changes))
show('uncertain near a switch', near_sw, 0, near='within two weeks')
# 3-state peak weeks
z3, _ = viterbi(log_emis(y, lam3), mu3f, P3f)
peak = z3 == 2
show('peak weeks', int(peak.sum()), 0, near='peak')
assert set(months[peak]) <= {12, 1, 2}             # all in winter
peak_years = sorted({(dates.iloc[t].year if dates.iloc[t].month < 7 else dates.iloc[t].year + 1) for t in np.where(peak)[0]})
print('   peak winters ending in', peak_years)
pk_by = {yr: int(sum(1 for t in np.where(peak)[0]
                     if (dates.iloc[t].year if dates.iloc[t].month < 7 else dates.iloc[t].year + 1) == yr)) for yr in peak_years}
print('   peak weeks by winter', pk_by)
show('peak weeks 2017-18', pk_by.get(2018, 0), 0, near='2017')
# within-regime dispersion
for k, nm in ((0, 'low'), (1, 'high')):
    sel = y[z_v == k]
    show(f'dispersion {nm}', float(np.var(sel)) / float(np.mean(sel)), 2, near='variance over mean')
# trend: mean of low-regime weeks by year
years = dates.dt.year.to_numpy()
low_means = [float(np.mean(y[(z_v == 0) & (years == yr)])) for yr in range(2014, 2020)]
all_means = [float(np.mean(y[years == yr])) for yr in range(2014, 2020)]
high_by_year = [int(((z_v == 1) & (years == yr)).sum()) for yr in range(2014, 2020)]
print('   low-regime means', [round(v, 1) for v in low_means], 'all-week means', [round(v, 1) for v in all_means],
      'high weeks by year', high_by_year)
assert high_by_year == [15, 17, 16, 27, 32, 30]
show('all-week mean 2014', all_means[0], 1, near='2014')
show('all-week mean 2019', all_means[-1], 1, near='2019')
for yr, v in zip(range(2014, 2020), low_means):
    show(f'low-regime mean {yr}', v, 1, near='low-regime')
for yr, v in zip(range(2014, 2020), high_by_year):
    show(f'high weeks {yr}', v, 0, near='high weeks per calendar year')

# ------------------------------------------------------------------ 4. simulation
print('=== 4. Simulation ===')


def simulate(rng, mu, P, lam, T):
    K = len(lam)
    z = np.empty(T, dtype=int)
    z[0] = rng.choice(K, p=mu)
    for t in range(1, T):
        z[t] = rng.choice(K, p=P[z[t - 1]])
    return z, rng.poisson(lam[z])


def sim_study(lam_true, P_true, seed_base, label, n_starts=10, section=None):
    pi_true = np.array([P_true[1, 0], P_true[0, 1]]) / (P_true[0, 1] + P_true[1, 0])
    acc_v, acc_p, est, reach, worst_gap = [], [], [], [], []
    for s in range(1, 31):
        rng = np.random.default_rng(seed_base + s)
        z, ys = simulate(rng, pi_true, P_true, lam_true, T)
        LE = log_emis(ys, lam_true)
        zv, _ = viterbi(LE, pi_true, P_true)
        _, g, _ = posteriors(LE, pi_true, P_true)
        acc_v.append(np.mean(zv == z))
        acc_p.append(np.mean(g.argmax(axis=1) == z))
        runs = []
        for r in range(n_starts):
            rr = np.random.default_rng(seed_base + 1000 * s + r)
            mu0, P0, lam0 = random_start(rr, ys.astype(float), 2)
            runs.append(baum_welch(ys, mu0, P0, lam0))
        lls = np.array([q[0] for q in runs])
        b = runs[int(lls.argmax())]
        bm, bP, bl = sort_states(b[1], b[2], b[3])
        est.append((bl[0], bl[1], bP[0, 1], bP[1, 0]))
        reach.append(int((lls > lls.max() - 1e-4).sum()))
        worst_gap.append(lls.max() - lls.min())
    est = np.array(est)
    return np.array(acc_v), np.array(acc_p), est, np.array(reach), np.array(worst_gap)


lam_true, P_true = lam2.copy(), P2.copy()
acc_v, acc_p, est, reach, gap = sim_study(lam_true, P_true, 13_000_000, 'fitted')
show3('viterbi accuracy', acc_v, 3, near='Viterbi')
show3('posterior accuracy', acc_p, 3, near='posterior')
for j, nm in enumerate(('lambda low', 'lambda high')):
    show3('est ' + nm, est[:, j], 1, near='estimates')
for j, nm in enumerate(('p12', 'p21')):
    show3('est ' + nm, est[:, 2 + j], 3, near='estimates')
show('seeds where all 10 starts agree', int((reach == 10).sum()), 0, near='starts')
# harder: close means
lam_hard = np.array([lam_true[0], lam_true[0] + 20.0])
acc_vh, acc_ph, est_h, reach_h, gap_h = sim_study(lam_hard, P_true, 14_000_000, 'close')
show3('hard viterbi accuracy', acc_vh, 3, near='20 deaths')
show('hard seeds all agree', int((reach_h == 10).sum()), 0, near='starts agreed')
show('hard max gap', float(gap_h.max()), 1, near='stalled')
show3('hard est p12', est_h[:, 2], 3, near='20 deaths')

page.done()
