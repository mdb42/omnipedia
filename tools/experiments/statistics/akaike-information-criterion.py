"""Numbers for the library article `akaike-information-criterion` (Akaike's Information Criterion,
Derived), statistics collection, unit Prediction Error and Model Choice.

System Python (NumPy, SciPy, pandas through ../applied-statistics/descdata.py and distdata.py,
scikit-learn only to load the diabetes data). About 40 seconds. Run from the repository root:

    python tools/experiments/statistics/akaike-information-criterion.py [--draft]

Notation of the page: k = number of estimated parameters including sigma^2 (k = p + 1 for a
polynomial of degree p - 1 with normal errors); AIC = -2 lhat + 2k; AICc = AIC + 2k(k+1)/(n-k-1)
= -2 lhat + 2kn/(n-k-1). The target ("expected predictive deviance") of a fitted normal linear
model at fixed inputs is E_y E_{y0}[-2 ln f(y0; beta-hat, sigma-hat^2)], with y0 an independent
copy of y; its bias as an estimate from -2 lhat is computed EXACTLY given each fit:
    E_{y0}[-2 ln f(y0; .)] - (-2 lhat) = (sum_i (sigma_i^2 + (mu_i - yhat_i)^2)) / sigma-hat^2 - n,
sigma-hat^2 = RSS/n, so only the outer expectation over y is simulated.

Sections:
1. The truth: the least-squares line of systolic pressure on age in the 5,176 NHANES adults
   (lmdata.nhanes_lm()), with normal errors of the population residual variance.
2. Bias of -2 lhat, n = 25, degrees 0 to 6 (k = 2 to 8): 30 seeds (27,000,000 + s), each a
   sample of 25 ages and 4,000 normal response vectors; against 2k and 2kn/(n-k-1). Degree 0
   omits the true slope (no exact formula).
3. The same with responses drawn from the age strata of the real population (heteroscedastic,
   not normal): 30 seeds (28,000,000 + s).
4. AIC chooses too large a model: truth = the line, candidates degrees 0 to 6, n = 25, 100, 400,
   1,600; 30 seeds (29,000,000 + s) of 1,000 data sets each (ages drawn afresh for each data set);
   share choosing degree > 1, for AIC and AICc. Exact pairwise probability (degree 1 vs 2) from
   the F distribution, and its limit P(chi^2_1 > 2). Limit distribution of the extra order for
   five extra nested terms from the chi-square random walk (2,000,000 draws, seed 30,000,000).
5. Selection bias: the AIC of the chosen model against the chosen model's own target, n = 25.
6. The running sample: seed 27,000,001's 25 adults with their own pressures, AIC and AICc by degree.
7. Diabetes data: AIC and AICc of the best subsets (agreeing with model-selection), n = 442.
8. Worked problems: AICc arithmetic, exact pairwise probability at n = 25, Takeuchi's penalty for a
   Poisson model fitted to Iowa's weekly all-cause deaths (ledata.iowa_weekly()).
"""
import itertools
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data-science'))
import lmdata  # noqa: E402
import dsdata  # noqa: E402
import ledata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('akaike-information-criterion', allow_missing=('--draft' in sys.argv))


def med_iqr(a):
    a = np.asarray(a, dtype=float)
    return float(np.median(a)), float(np.percentile(a, 25)), float(np.percentile(a, 75))


def show3(label, a, places, near=None, section=None, window=250):
    m, lo, hi = med_iqr(a)
    page.show(label + ' median', m, places, near=near, section=section, window=window)
    page.show(label + ' q1', lo, places, near=near, section=section, window=window)
    page.show(label + ' q3', hi, places, near=near, section=section, window=window)
    return m, lo, hi


AC, AS = 49.0, 18.0


def design(a, deg):
    z = (np.asarray(a, dtype=float) - AC) / AS
    return np.vander(z, deg + 1, increasing=True)


def hat(X):
    Q, _ = np.linalg.qr(X)
    return Q @ Q.T


def aicc_pen(k, n):
    return F(2 * k * n, n - k - 1)


# ---------------------------------------------------------------- 1. truth
pop = lmdata.nhanes_lm()
AGE = pop.age.to_numpy(dtype=int)
SBP = pop.sbp.to_numpy(dtype=float)
N = len(pop)
Xp = design(AGE, 1)
bpop = np.linalg.lstsq(Xp, SBP, rcond=None)[0]
s2pop = float(np.mean((SBP - Xp @ bpop) ** 2))
slope = bpop[1] / AS
icpt = bpop[0] - bpop[1] * AC / AS
page.show('slope', slope, 3, near='per year')
page.show('intercept', icpt, 1, near='intercept')
page.show('sigma2 pop', s2pop, 2, near='variance')
X6p = design(AGE, 6)
s2pop6 = float(np.mean((SBP - X6p @ np.linalg.lstsq(X6p, SBP, rcond=None)[0]) ** 2))
page.show('sigma2 pop deg6', s2pop6, 2, near='sixth-degree')
page.show('sigma2 pop (opening)', s2pop, 2, near='sixth-degree')
page.show('sigma pop', math.sqrt(s2pop), 2, near='standard deviation')
ages = np.unique(AGE)
strata = {a: SBP[AGE == a] for a in ages}
fmean = {a: float(np.mean(v)) for a, v in strata.items()}
fvar = {a: float(np.mean((v - np.mean(v)) ** 2)) for a, v in strata.items()}


def truth_mean(a):
    return design(a, 1) @ bpop


# ---------------------------------------------------------------- 2./3. bias of -2 lhat
NB, R, DEGS = 25, 4000, list(range(0, 7))


def bias_run(seed_base, real):
    out = {d: [] for d in DEGS}
    for s in range(1, 31):
        rng = np.random.default_rng(seed_base + s)
        idx = rng.choice(N, size=NB, replace=False)
        a = AGE[idx]
        if real:
            mu = np.array([fmean[x] for x in a])
            vi = np.array([fvar[x] for x in a])
            Y = np.empty((R, NB))
            for i, x in enumerate(a):
                v = strata[x]
                Y[:, i] = v[rng.integers(0, len(v), size=R)]
        else:
            mu = truth_mean(a)
            vi = np.full(NB, s2pop)
            Y = mu + rng.standard_normal((R, NB)) * math.sqrt(s2pop)
        for d in DEGS:
            H = hat(design(a, d))
            Yh = Y @ H
            s2 = np.mean((Y - Yh) ** 2, axis=1)
            b = (np.sum(vi) + np.sum((mu - Yh) ** 2, axis=1)) / s2 - NB
            out[d].append(float(np.mean(b)))
    return out


bias_norm = bias_run(27_000_000, real=False)
bias_real = bias_run(28_000_000, real=True)
print('== bias of -2 lhat, n = 25')
for d in DEGS:
    k = d + 2
    print(d, k, 2 * k, round(float(aicc_pen(k, NB)), 2), [round(x, 2) for x in med_iqr(bias_norm[d])],
          [round(x, 2) for x in med_iqr(bias_real[d])])
    lab = f'| {d} | {k} |'
    page.show(f'aicc pen d{d}', aicc_pen(k, NB), 2, near=lab, window=120)
    page.show(f'bias normal d{d}', float(np.median(bias_norm[d])), 2, near=lab, window=120)
    page.show(f'bias real d{d}', float(np.median(bias_real[d])), 2, near=lab, window=120)
show3('bias normal d6', bias_norm[6], 2, near='degree 6')
exc = [float(np.median(bias_real[d])) - float(np.median(bias_norm[d])) for d in DEGS]
print('per-degree excess', [round(x, 2) for x in exc])
page.show('excess d0', exc[0], 2, near='degree 0')
page.show('excess min d1-6', min(exc[1:]), 2, near='excess over')
page.show('excess max d1-6', max(exc[1:]), 2, near='excess over')
page.show('excess min d1-6 (summary)', min(exc[1:]), 2, near='exceeded it by')
page.show('excess max d1-6 (summary)', max(exc[1:]), 2, near='exceeded it by')
page.show('var at 18', fvar[18], 0, near='rises with age')
page.show('var at 80', fvar[80], 0, near='rises with age')
e_age = np.array([SBP[i] - fmean[AGE[i]] for i in range(N)])
kurt = math.fsum(e_age ** 4) / N / (math.fsum(e_age ** 2) / N) ** 2
page.show('kurtosis', kurt, 2, near='kurtosis')
page.show('kappa - 1', kurt - 1, 2, near='suggests a penalty')
page.show('excess kurtosis', kurt - 3, 2, near='an excess of')
# with the ages fixed: K averages Var(e_i^2) = m4(a_i) - sigma^4(a_i) over the population's ages
m4 = {a: float(np.mean((v - np.mean(v)) ** 4)) for a, v in strata.items()}
sbar2_pop = math.fsum(fvar[AGE[i]] for i in range(N)) / N
kfix = math.fsum(m4[AGE[i]] - fvar[AGE[i]] ** 2 for i in range(N)) / N / sbar2_pop ** 2
print('fixed-age penalty', kfix, 'excess', kfix - 2)
page.show('fixed-age penalty', kfix, 2, near='With the ages fixed')
within = math.fsum((SBP[i] - fmean[AGE[i]]) ** 2 for i in range(N)) / N
page.show('within-age variance', within, 2, near='about the age means')
page.show('fixed-age excess', kfix - 2, 2, near='With the ages fixed')
show3('bias real d6', bias_real[6], 2, near='degree 6')

# ---------------------------------------------------------------- 4. overfitting
NS_LIST = [25, 100, 400, 1600]
M = 1000
over_aic = {n: [] for n in NS_LIST}
over_aicc = {n: [] for n in NS_LIST}
under_aic = {n: [] for n in NS_LIST}
choice_hist = {n: np.zeros(7, dtype=int) for n in NS_LIST}
selbias = []          # section 5 (n = 25): target - AIC of the AIC-chosen model, per seed mean
for n in NS_LIST:
    for s in range(1, 31):
        rng = np.random.default_rng(29_000_000 + 10_000 * n + s)
        oa = oc = ua = 0
        sb = []
        for _ in range(M):
            idx = rng.integers(0, N, size=n)
            a = AGE[idx]
            mu = truth_mean(a)
            y = mu + rng.standard_normal(n) * math.sqrt(s2pop)
            Xf = design(a, 6)
            Q, _ = np.linalg.qr(Xf)
            coef = Q.T @ y
            aic, aicc, tgt = [], [], []
            for d in DEGS:
                p = d + 1
                k = p + 1
                fit = Q[:, :p] @ coef[:p]
                rss = float(np.sum((y - fit) ** 2))
                m2l = n * math.log(2 * math.pi * rss / n) + n
                aic.append(m2l + 2 * k)
                aicc.append(m2l + 2 * k * n / (n - k - 1))
                s2h = rss / n
                tgt.append(n * math.log(2 * math.pi * s2h) + (n * s2pop + float(np.sum((mu - fit) ** 2))) / s2h)
            ja, jc = int(np.argmin(aic)), int(np.argmin(aicc))
            choice_hist[n][ja] += 1
            oa += ja > 1
            oc += jc > 1
            ua += ja < 1
            if n == 25:
                sb.append(tgt[ja] - aic[ja])
        over_aic[n].append(F(oa, M))
        over_aicc[n].append(F(oc, M))
        under_aic[n].append(F(ua, M))
        if n == 25:
            selbias.append(math.fsum(sb) / M)
print('== overfitting')
for n in NS_LIST:
    print(n, [round(float(x), 3) for x in med_iqr([float(v) for v in over_aic[n]])],
          [round(float(x), 3) for x in med_iqr([float(v) for v in over_aicc[n]])],
          float(np.median([float(v) for v in under_aic[n]])), (choice_hist[n] / (30 * M)).round(3))


def qmed(vals):
    """median, q1, q3 of a list of Fractions, with numpy's linear interpolation done exactly"""
    v = sorted(vals)
    out = []
    for q in (F(1, 2), F(1, 4), F(3, 4)):
        h = (len(v) - 1) * q
        lo = int(h)
        frac = h - lo
        out.append(v[lo] + (v[min(lo + 1, len(v) - 1)] - v[lo]) * frac)
    return out


for n in NS_LIST:
    lab = f'| {n:,} |'
    m, lo, hi = qmed(over_aic[n])
    page.show(f'over aic {n} median', m, 3, near=lab, window=120)
    page.show(f'over aic {n} q1', lo, 3, near=lab, window=120)
    page.show(f'over aic {n} q3', hi, 3, near=lab, window=120)
    m, lo, hi = qmed(over_aicc[n])
    page.show(f'over aicc {n} median', m, 3, near=lab, window=120)
    page.show(f'over aicc {n} q1', lo, 3, near=lab, window=120)
    page.show(f'over aicc {n} q3', hi, 3, near=lab, window=120)
for n in NS_LIST[1:]:
    page.show(f'over aic {n} median (text)', qmed(over_aic[n])[0] * 100, 1, near='From 100 to 1,600')
d400 = qmed(over_aicc[400])[0] - qmed(over_aic[400])[0]
page.show('aicc - aic at 400', abs(d400), 2, near='by 400')
under_counts = {n: int(sum(under_aic[n]) * M) for n in NS_LIST}
print('underfits by n', under_counts)
assert all(under_counts[n] == 0 for n in NS_LIST if n > 100)
page.show('underfits 25', under_counts[25], 0, near='flat line')
page.show('underfits 100', under_counts[100], 0, near='flat line')
underall = sum(sum(under_aic[n]) for n in NS_LIST)

# exact pairwise probabilities: degree 2 preferred to degree 1 under the line
def pair_prob(n, corrected=False):
    if corrected:
        k = 3
        pen = 2 * (k + 1) * n / (n - k - 2) - 2 * k * n / (n - k - 1)
    else:
        pen = 2.0
    thr = (n - 3) * (math.exp(pen / n) - 1)
    return float(stats.f.sf(thr, 1, n - 3))


for n in NS_LIST:
    page.show(f'pair aic {n}', pair_prob(n), 3, near=f'| {n:,} |', window=120)
    page.show(f'pair aicc {n}', pair_prob(n, True), 3, near=f'| {n:,} |', window=120)
lim1 = float(stats.chi2.sf(2, 1))
page.show('P chi2_1 > 2', lim1, 3, near='chi')
for m in [2, 3, 5]:
    page.show(f'P chi2_{m} > 2m', float(stats.chi2.sf(2 * m, m)), 3, near=f'{m}')
# limit distribution of the chosen extra order with 5 extra nested terms (degrees 2..6 beyond the line)
rng = np.random.default_rng(30_000_000)
Z = rng.standard_normal((2_000_000, 5)) ** 2
walk = np.cumsum(Z - 2.0, axis=1)
walk = np.column_stack([np.zeros(len(walk)), walk])
extra = np.argmax(walk, axis=1)
lim_over = float(np.mean(extra > 0))
lim_hist = np.bincount(extra, minlength=6) / len(extra)
print('limit', lim_over, lim_hist.round(4))
page.show('limit overfit', lim_over, 3, near='limit')
page.show('limit right', lim_hist[0], 3, near='right degree')

# ---------------------------------------------------------------- 5. selection bias
show3('selection bias', selbias, 2, near='interquartile range over the 30 seeds')

# ---------------------------------------------------------------- 6. running sample
rng = np.random.default_rng(27_000_001)
idx = rng.choice(N, size=NB, replace=False)
a1, y1 = AGE[idx], SBP[idx]
print('== running sample', sorted(a1))
page.show('run youngest', int(a1.min()), 0, near='youngest')
page.show('run oldest', int(a1.max()), 0, near='oldest')
run = {}
for d in DEGS:
    p, k = d + 1, d + 2
    H = hat(design(a1, d))
    rss = float(np.sum((y1 - H @ y1) ** 2))
    m2l = NB * math.log(2 * math.pi * rss / NB) + NB
    run[d] = (m2l, m2l + 2 * k, m2l + 2 * k * NB / (NB - k - 1))
    print(d, [round(x, 2) for x in run[d]])
    lab = f'| {d} | {k} |'
    page.show(f'run m2l d{d}', m2l, 2, near=lab, window=120)
    page.show(f'run aic d{d}', run[d][1], 2, near=lab, window=120)
    page.show(f'run aicc d{d}', run[d][2], 2, near=lab, window=120)
extra_cost = (run[3][2] - run[3][1]) - (run[1][2] - run[1][1])
page.show('aicc extra cost cubic vs line', extra_cost, 1, near='more under AICc')
page.show('aic gap cubic line', run[1][1] - run[3][1], 1, near='below the line')
best_aic = min(DEGS, key=lambda d: run[d][1])
best_aicc = min(DEGS, key=lambda d: run[d][2])
assert best_aic == 3 and best_aicc == 1
print('best', best_aic, best_aicc)

# ---------------------------------------------------------------- 7. diabetes
Xraw, yraw, _ = dsdata.diabetes()
n, P = Xraw.shape


def rss_cols(cols):
    A = np.column_stack([np.ones(n), Xraw[:, list(cols)]])
    r = yraw - A @ np.linalg.lstsq(A, yraw, rcond=None)[0]
    return float(r @ r)


best = {}
for kk in range(1, P + 1):
    best[kk] = min(itertools.combinations(range(P), kk), key=rss_cols)
dia = {}
for kk in range(1, P + 1):
    r = rss_cols(best[kk])
    d = kk + 1
    aic = n * math.log(r / n) + 2 * (d + 1)
    aicc = aic + 2 * (d + 1) * (d + 2) / (n - d - 2)
    dia[kk] = (aic, aicc)
assert abs(dia[6][0] - 3536.26) < 0.005 and abs(dia[5][0] - 3539.92) < 0.005
assert min(dia, key=lambda kk: dia[kk][0]) == 6 and min(dia, key=lambda kk: dia[kk][1]) == 6
const = n * (1 + math.log(2 * math.pi))
page.show('diabetes aic 6', dia[6][0] + const, 2, near='six')
page.show('diabetes aicc 6', dia[6][1] + const, 2, near='six')
page.show('diabetes aic 6 constant-free', dia[6][0], 2, near='constant-free')
page.show('diabetes aicc corr 6', dia[6][1] - dia[6][0], 2, near='correction')
page.show('diabetes aicc corr 10', dia[10][1] - dia[10][0], 2, near='correction')

# ---------------------------------------------------------------- 8. worked problems
WP = 'Worked problems'
page.show('wp aicc pen k3 n25', aicc_pen(3, 25), 2, section=WP)
page.text('wp aicc pen k3 n25 frac', '50/7', section=WP)
page.show('wp aicc extra k3 n25', aicc_pen(3, 25) - 6, 2, section=WP)
thr25 = 22 * (math.exp(2 / 25) - 1)
page.show('wp F threshold n25', thr25, 3, section=WP)
page.show('wp pair prob n25', pair_prob(25), 3, section=WP)
cancer, allc = ledata.iowa_weekly()
mean_all = F(int(allc.sum()), len(allc))
var_all = sum((F(int(x)) - mean_all) ** 2 for x in allc) / len(allc)
ratio = var_all / mean_all
page.show('iowa mean', mean_all, 2, section=WP)
page.show('iowa var', var_all, 2, section=WP)
page.show('iowa ratio', ratio, 2, section=WP)
page.show('iowa tic pen', 2 * ratio, 2, section=WP)
page.show('iowa weeks', len(allc), 0, section=WP)

page.done()

# the unit's topic page quotes the overfitting range
topic = Page('prediction-error-and-model-choice', allow_missing=('--draft' in sys.argv))
pcts = [qmed(over_aic[n])[0] * 100 for n in NS_LIST[1:]]
topic.show('overfit min %', min(pcts), 1, near='too large a degree')
topic.show('overfit max %', max(pcts), 1, near='too large a degree')
topic.done()
