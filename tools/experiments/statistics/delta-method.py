"""Numbers for the library article delta-method (Statistics / Probability Theory).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 2 minutes.

Population: the 5,107 NHANES 2017-2018 adults of the course pages relative-risk-and-odds-ratio and
intervals-and-adjustment-for-relative-risk-and-odds-ratio (probdata.nhanes_risk): obesity by diagnosed
diabetes, cells a, b, c, d = 432, 1,667, 345, 2,663. Blood pressures: statdata.nhanes_sbp (5,247 adults).

What is computed (exact binomial calculations unless a simulation is named)
1. First order: the exact distribution of sqrt(n)(ln p-hat - ln p), standardized by its limiting standard
   deviation, against the standard normal (largest gap), with the same for p-hat itself; the exact
   mean and variance of ln p-hat over samples with at least one case against the delta-method values.
2. Second order: p-hat(1 - p-hat) at p = 1/2 (a chi-squared limit) and at the obesity share (a normal
   limit that is slow to arrive).
3. Two samples and four cells: the log relative risk of two independent binomial samples (exact), and
   the log odds ratio of one multinomial sample of 400 (simulation: 30 seeds 12,000,000 + seed,
   10,000 samples each; median and interquartile range of the standard deviation over the seeds).
4. The sample variance of blood pressures: mu_4 - sigma^4 against the normal-theory 2 sigma^4, and a
   simulation at n = 400 (30 seeds 13,000,000 + seed, 10,000 samples each, drawn with replacement):
   n Var(s^2), and the coverage of the chi-squared interval and of the delta-method interval on the
   log scale with an estimated fourth moment.
5. Variance-stabilizing transformations: exact variances of arcsin sqrt(p-hat) and of sqrt(X), X Poisson.
6. Worked problems.

Every number typed on the page is recomputed here and asserted by chk, which also asserts that the
string appears on the page. Medians of simulated shares are exact fractions rounded half-up.

Run: python tools/experiments/statistics/delta-method.py
"""
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import plain as pc_fmt  # noqa: E402  (half up from the exact value; a float as its repr)
import probdata as pb  # noqa: E402

SLUG = 'delta-method'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing, shown_all = [], []
Phi = sd.N01.cdf
SEEDS, REPS = range(30), 10_000


def half_up(value, places):
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def chk(value, shown):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page shows it."""
    plain = shown.replace(',', '')
    places = len(plain.split('.')[1]) if '.' in plain else 0
    got = half_up(value, places) if isinstance(value, Fr) else pc_fmt(value, places)   # pagecheck's rule
    if os.environ.get('DISCOVER') and got != shown:  # drafting aid: list the values instead of stopping
        print('   DIFFERS: computed', got, 'typed', shown)
        return
    assert got == shown, (got, shown)
    shown_all.append(shown)
    if shown not in text and shown.replace(',', '{,}') not in text:   # 1{,}000 inside math
        missing.append(shown)


def exact_q(counts, reps):
    """Median and quartiles of the shares counts/reps as exact Fractions (numpy.percentile's linear rule)."""
    c = sorted(int(v) for v in counts)

    def q(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return (Fr(c[lo]) + (pos - lo) * (c[hi] - c[lo])) / reps

    return q(Fr(1, 2)), q(Fr(1, 4)), q(Fr(3, 4))


def gap_to_normal(values, probs):
    """sup_x |P(W <= x) - Phi(x)| for a discrete W with the given atoms and probabilities."""
    order = np.argsort(values, kind='stable')
    v, pr = np.asarray(values)[order], np.asarray(probs)[order]
    cum = np.cumsum(pr)
    # merge equal atoms: keep the last cumulative value of each run
    last = np.r_[v[1:] != v[:-1], True]
    v, cum = v[last], cum[last]
    before = np.r_[0.0, cum[:-1]]
    ph = np.array([Phi(x) for x in v]) if len(v) < 5000 else stats.norm.cdf(v)
    return float(max(np.abs(cum - ph).max(), np.abs(before - ph).max()))


# ---- the population ---------------------------------------------------------------------------
risk = pb.nhanes_risk()
A, B, C, D = pb.table(risk.obese, risk.diabetes)
assert (A, B, C, D) == (432, 1667, 345, 2663) and len(risk) == 5107
N = A + B + C + D
p1, p2, p_ob = A / (A + B), C / (C + D), (A + B) / N
RR, OR = pb.rr_or(A, B, C, D)
chk(p1, '0.2058')
chk(p2, '0.1147')
chk(p_ob, '0.4110')
chk(RR, '1.794')
chk(OR, '2.000')

# ---- 1. first order: the log of a proportion ----------------------------------------------------
print('first order, ln p-hat at p1: n, gap for p-hat, gap for ln p-hat, P(x = 0), n Var, bias, delta bias')
sig_ln = math.sqrt((1 - p1) / p1)                       # limiting sd of sqrt(n)(ln p-hat - ln p)
chk((1 - p1) / p1, '3.859')
chk(sig_ln, '1.964')
first = {50: ('0.0833', '0.0905', '4.540', '-0.0422', '-0.0386'),
         200: ('0.0417', '0.0432', '3.997', '-0.0098', '-0.0096'),
         1000: ('0.0186', '0.0189', '3.885', '-0.0019', '-0.0019')}
for n, strs in first.items():
    x = np.arange(n + 1)
    pm = stats.binom.pmf(x, n, p1)
    ph = x / n
    w_raw = math.sqrt(n) * (ph - p1) / math.sqrt(p1 * (1 - p1))
    lnp = np.where(x > 0, np.log(np.maximum(ph, 1e-300)), 0.0)       # g(0) = 0, as the page defines it
    w_ln = math.sqrt(n) * (lnp - math.log(p1)) / sig_ln
    g_raw, g_ln = gap_to_normal(w_raw, pm), gap_to_normal(w_ln, pm)
    pos = x > 0
    cond = pm[pos] / pm[pos].sum()
    m = float(np.dot(cond, lnp[pos]))
    var = float(np.dot(cond, (lnp[pos] - m) ** 2))
    bias, dbias = m - math.log(p1), -(1 - p1) / (2 * n * p1)
    print(n, f'{g_raw:.4f} {g_ln:.4f} {pm[0]:.2e} {n * var:.3f} {bias:.4f} {dbias:.4f}')
    for v, s in zip((g_raw, g_ln, n * var, bias, dbias), strs):
        chk(v, s)
    if n == 200:
        assert round(var, 4) == 0.0200 and round((1 - p1) / (n * p1), 4) == 0.0193   # the course page's numbers
        chk(var, '0.0200')
        chk((1 - p1) / (n * p1), '0.0193')
        assert pm[0] < 1e-19

# ---- 2. second order: p-hat (1 - p-hat) -----------------------------------------------------------
print('\nsecond order at p = 1/2: n, exact P(4n(p-hat - 1/2)^2 <= 3.841)')
c95 = 1.959963984540054 ** 2
chk(c95, '3.841')
assert abs(sd.chi2_cdf(c95, 1) - 0.95) < 1e-12
for n, s in {20: '0.9586', 100: '0.9431', 1000: '0.9463', 10000: '0.9488'}.items():
    x = np.arange(n + 1)
    pm = stats.binom.pmf(x, n, 0.5)
    pr = float(pm[4 * n * (x / n - 0.5) ** 2 <= c95].sum())
    print(n, f'{pr:.4f}')
    chk(pr, s)
print('first order at the obesity share: n, gap to the normal, P(W_n > 0)')
slope = 1 - 2 * p_ob
sd_v = abs(slope) * math.sqrt(p_ob * (1 - p_ob))
chk(slope, '0.178')
chk(p_ob * (1 - p_ob), '0.2421')
chk(sd_v, '0.0876')
for n, strs in {100: ('0.1829', '0.4650'), 1000: ('0.0333', '0.4865'), 10000: ('0.0099', '0.4961'),
                100000: ('0.0031', '0.4998')}.items():
    x = np.arange(n + 1)
    pm = stats.binom.pmf(x, n, p_ob)
    ph = x / n
    w = math.sqrt(n) * (ph * (1 - ph) - p_ob * (1 - p_ob)) / sd_v
    g = gap_to_normal(w, pm)
    up = float(pm[w > 0].sum())
    print(n, f'{g:.4f} {up:.4f}')
    chk(g, strs[0])
    chk(up, strs[1])
# the bound on the statistic: p-hat(1 - p-hat) <= 1/4, so W_n <= sqrt(n)(1/4 - p(1-p))/sd
chk(0.25 - p_ob * (1 - p_ob), '0.0079')
for n, s in {100: '0.90', 1000: '2.86', 10000: '9.04'}.items():
    chk(math.sqrt(n) * (0.25 - p_ob * (1 - p_ob)) / sd_v, s)

# ---- 3. two samples and four cells ------------------------------------------------------------
print('\nlog relative risk, two independent samples of n: n, limiting sd, gap')
v_rr = (1 - p1) / p1 + (1 - p2) / p2
chk((1 - p2) / p2, '7.719')
chk(v_rr, '11.578')
for n, s in {50: '0.0492', 200: '0.0249', 1000: '0.0101'}.items():
    x = np.arange(n + 1)
    pa, pc = stats.binom.pmf(x, n, p1), stats.binom.pmf(x, n, p2)
    la = np.where(x > 0, np.log(np.maximum(x / n, 1e-300)), 0.0)
    w = math.sqrt(n) * ((la[:, None] - la[None, :]) - math.log(RR)) / math.sqrt(v_rr)
    g = gap_to_normal(w.ravel(), np.outer(pa, pc).ravel())
    print(n, f'{g:.4f}', 'P(a zero count):', 1 - (1 - pa[0]) * (1 - pc[0]))
    chk(g, s)

pi = np.array([A, B, C, D]) / N
grad = np.array([1 / pi[0], -1 / pi[1], -1 / pi[2], 1 / pi[3]])
Sigma = np.diag(pi) - np.outer(pi, pi)
v_or = float(grad @ Sigma @ grad)
assert abs(v_or - float((1 / pi).sum())) < 1e-9
chk(v_or, '31.606')
se400 = math.sqrt(v_or / 400)
chk(se400, '0.2811')
sds, drops = [], 0
for seed in SEEDS:
    rng = np.random.default_rng(12_000_000 + seed)
    t = rng.multinomial(400, pi, size=REPS)
    ok = (t > 0).all(axis=1)
    drops += int((~ok).sum())
    t = t[ok]
    lor = np.log(t[:, 0] * t[:, 3] / (t[:, 1] * t[:, 2]))
    sds.append(float(lor.std(ddof=1)))
med, q1, q3 = np.percentile(sds, [50, 25, 75])
print('multinomial n = 400: sd of ln OR-hat, median and IQR over seeds:', med, q1, q3, 'samples with a zero cell:', drops)
assert drops == 0
chk(med, '0.2873')
chk(q1, '0.2865')
chk(q3, '0.2887')
assert 1.015 < med / se400 < 1.025                      # 'about 2% above the limiting value'

# ---- 4. the sample variance of the blood pressures ---------------------------------------------
sbp, _ = sd.nhanes_sbp()
assert len(sbp) == 5247
mu = float(sbp.mean())
dev = sbp - mu
s2pop = float((dev ** 2).mean())
mu4 = float((dev ** 4).mean())
kurt = mu4 / s2pop ** 2
chk(s2pop, '405.01')
chk(kurt, '4.680')
chk(mu4 - s2pop ** 2, '603,580')
chk(2 * s2pop ** 2, '328,058')
chk((kurt - 1) / 2, '1.840')
chk(math.sqrt((kurt - 1) / 2), '1.356')
n = 400
exact_nvar = mu4 - (n - 3) / (n - 1) * s2pop ** 2      # n Var(s^2), exact for i.i.d. draws
chk(exact_nvar, '604,402')
lo_q, hi_q = stats.chi2.ppf(0.025, n - 1), stats.chi2.ppf(0.975, n - 1)
nvars, cov_chi, cov_delta = [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(13_000_000 + seed)
    x = sbp[rng.integers(0, len(sbp), size=(REPS, n))]
    xb = x.mean(axis=1, keepdims=True)
    d2 = (x - xb) ** 2
    s2 = d2.sum(axis=1) / (n - 1)
    m4 = (d2 ** 2).mean(axis=1)
    m2 = d2.mean(axis=1)
    nvars.append(float(n * s2.var(ddof=1)))
    cov_chi.append(int((((n - 1) * s2 / hi_q <= s2pop) & (s2pop <= (n - 1) * s2 / lo_q)).sum()))
    half = 1.959963984540054 * np.sqrt((m4 / m2 ** 2 - 1) / n)
    cov_delta.append(int(((np.log(s2) - half <= math.log(s2pop)) & (math.log(s2pop) <= np.log(s2) + half)).sum()))
med, q1, q3 = np.percentile(nvars, [50, 25, 75])
print('n Var(s^2) simulated: median, IQR', med, q1, q3, ' exact', exact_nvar)
chk(med, '607,725')
chk(q1, '598,906')
chk(q3, '610,111')
for counts, strs in ((cov_chi, ('0.8516', '0.8500', '0.8540')), (cov_delta, ('0.9378', '0.9359', '0.9387'))):
    m_, a_, b_ = exact_q(counts, REPS)
    print('coverage median, IQR:', float(m_), float(a_), float(b_))
    for v, s in zip((m_, a_, b_), strs):
        chk(v, s)
# the limiting coverage of the chi-squared interval when the kurtosis is kurt
lim_cov = 2 * Phi(1.959963984540054 / math.sqrt((kurt - 1) / 2)) - 1
chk(lim_cov, '0.852')
assert 2.9 < (1 - float(exact_q(cov_chi, REPS)[0])) / 0.05 < 3.0   # 'about three times as often'

# ---- 5. variance-stabilizing transformations --------------------------------------------------
print('\narcsine: p, n Var(p-hat), 4n Var(arcsin sqrt p-hat) at n = 50 and n = 200')
arc = {0.05: ('0.0475', '1.444', '1.044'), 0.1: ('0.0900', '1.132', '1.020'), 0.2: ('0.1600', '1.043', '1.009'),
       0.3: ('0.2100', '1.028', '1.007'), 0.4: ('0.2400', '1.022', '1.005'), 0.5: ('0.2500', '1.021', '1.005')}
for p, strs in arc.items():
    row = [p * (1 - p)]
    for n in (50, 200):
        x = np.arange(n + 1)
        pm = stats.binom.pmf(x, n, p)
        y = np.arcsin(np.sqrt(x / n))
        m = float(np.dot(pm, y))
        row.append(4 * n * float(np.dot(pm, (y - m) ** 2)))
    print(p, ' '.join(f'{v:.4f}' for v in row))
    for v, s in zip(row, strs):
        chk(v, s)
print('square root of a Poisson count: lambda, 4 Var(sqrt X)')
for lam, s in {1: '1.609', 2: '1.560', 5: '1.144', 10: '1.045', 20: '1.020', 50: '1.008', 100: '1.004'}.items():
    x = np.arange(0, int(lam + 40 * math.sqrt(lam) + 60))
    pm = stats.poisson.pmf(x, lam)
    assert abs(pm.sum() - 1) < 1e-12
    y = np.sqrt(x)
    m = float(np.dot(pm, y))
    v = 4 * float(np.dot(pm, (y - m) ** 2))
    print(lam, f'{v:.4f}')
    chk(v, s)

# ---- 6. worked problems -----------------------------------------------------------------------
print('\nWorked problems')
z975 = 1.959963984540054
# Problem 1: the relative risk with and without the logarithm (the course page's sample: 35/200 and 16/200)
a, n1, c, n2 = 35, 200, 16, 200
rr = (a / n1) / (c / n2)
se_ln = math.sqrt(1 / a - 1 / n1 + 1 / c - 1 / n2)
chk(rr, '2.188')
chk(se_ln, '0.2847')
chk(rr * se_ln, '0.6228')
chk(rr - 1.96 * rr * se_ln, '0.967')
chk(rr + 1.96 * rr * se_ln, '3.408')
chk(rr * math.exp(-1.96 * se_ln), '1.252')
chk(rr * math.exp(1.96 * se_ln), '3.822')


def rr_coverage(n, log_scale):
    """Exact coverage of the 95% interval for RR from two samples of n at (p1, p2); 0.5 is added to every
    cell of a table with a zero cell, as on the course page."""
    x = np.arange(n + 1)
    pa, pc = stats.binom.pmf(x, n, p1), stats.binom.pmf(x, n, p2)
    aa, cc = np.meshgrid(x.astype(float), x.astype(float), indexing='ij')
    zero = (aa == 0) | (cc == 0) | (aa == n) | (cc == n)
    a_, c_, n_ = np.where(zero, aa + 0.5, aa), np.where(zero, cc + 0.5, cc), np.where(zero, n + 1.0, float(n))
    r = (a_ / n_) / (c_ / n_)
    se = np.sqrt(1 / a_ - 1 / n_ + 1 / c_ - 1 / n_)
    if log_scale:
        lo, hi = r * np.exp(-1.96 * se), r * np.exp(1.96 * se)
    else:
        lo, hi = r - 1.96 * r * se, r + 1.96 * r * se
    inside = (lo <= RR) & (RR <= hi)
    w = np.outer(pa, pc)
    return float(w[inside].sum()), float(w[(hi < RR)].sum()), float(w[(lo > RR)].sum())


cov_log, cov_raw = rr_coverage(200, True), rr_coverage(200, False)
print('coverage at n = 200: log scale', cov_log, ' untransformed', cov_raw)
assert round(cov_log[0], 3) == 0.954          # the course page's value for the Katz interval
chk(cov_log[0], '0.954')
chk(cov_raw[0], '0.946')
chk(cov_raw[1], '0.053')
chk(cov_raw[2], '0.000')
chk(cov_log[1], '0.026')
chk(cov_log[2], '0.020')

# Problem 2: the arcsine interval for a proportion (35 of 200)
ph = 35 / 200
t0 = math.asin(math.sqrt(ph))
hw = 1.96 / (2 * math.sqrt(200))
chk(t0, '0.4316')
chk(hw, '0.0693')
chk(math.sin(t0 - hw) ** 2, '0.1256')
chk(math.sin(t0 + hw) ** 2, '0.2306')
wald = 1.96 * math.sqrt(ph * (1 - ph) / 200)
chk(wald, '0.0527')
chk(ph - wald, '0.1223')
chk(ph + wald, '0.2277')


def prop_coverage(n, p, kind):
    x = np.arange(n + 1)
    pm = stats.binom.pmf(x, n, p)
    phat = x / n
    if kind == 'wald':
        h = 1.96 * np.sqrt(phat * (1 - phat) / n)
        lo, hi = phat - h, phat + h
    else:
        t = np.arcsin(np.sqrt(phat))
        h = 1.96 / (2 * math.sqrt(n))
        lo, hi = np.sin(np.maximum(t - h, 0)) ** 2, np.sin(np.minimum(t + h, math.pi / 2)) ** 2
    return float(pm[(lo <= p) & (p <= hi)].sum())


for (n, p), strs in {(200, p1): ('0.9402', '0.9460'), (50, p1): ('0.9419', '0.9419'), (50, 0.05): ('0.9199', '0.9113')}.items():
    cw, ca = prop_coverage(n, p, 'wald'), prop_coverage(n, p, 'arc')
    print('coverage n, p:', n, round(p, 4), f'Wald {cw:.4f} arcsine {ca:.4f}')
    chk(cw, strs[0])
    chk(ca, strs[1])

# Problem 3: second order at p = 1/2, n = 100
pm = stats.binom.pmf(np.arange(101), 100, 0.5)
exact3 = float(pm[40:61].sum())
chk(exact3, '0.9648')
chk(sd.chi2_cdf(4.0, 1), '0.9545')
chk(exact3 - sd.chi2_cdf(4.0, 1), '0.0103')
chk(sd.chi2_cdf(4 * 100 * 0.105 ** 2, 1), '0.9643')      # half a unit added to the count: |x - 50| <= 10.5
chk(4 * 100 * 0.105 ** 2, '4.41')
chk(2 * Phi(2.0) - 1, '0.9545')
chk(2 * Phi(2.1) - 1, '0.9643')

# Problem 4: an interval for sigma from ln s^2 (Student's sleep differences, n = 10)
dz = sd.sleep_differences()
n = len(dz)
s2 = float(dz.var(ddof=1))
chk(s2, '1.513')
chk(math.sqrt(s2), '1.230')
half = 1.96 * math.sqrt(2 / n)
chk(math.sqrt(2 / n), '0.4472')
chk(half, '0.8765')
chk(half / 2, '0.4383')
chk(math.sqrt(s2) * math.exp(-half / 2), '0.794')
chk(math.sqrt(s2) * math.exp(half / 2), '1.907')
lo_c, hi_c = stats.chi2.ppf(0.025, n - 1), stats.chi2.ppf(0.975, n - 1)
chk(math.sqrt((n - 1) * s2 / hi_c), '0.846')
chk(math.sqrt((n - 1) * s2 / lo_c), '2.245')
# exact coverage of the delta interval for normal samples of 10: s^2/sigma^2 = V/9, V chi-squared(9)
cover = stats.chi2.cdf(9 * math.exp(half), 9) - stats.chi2.cdf(9 * math.exp(-half), 9)
chk(cover, '0.917')
for nn, s in {30: '0.940', 100: '0.947'}.items():
    h = 1.96 * math.sqrt(2 / nn)
    chk(stats.chi2.cdf((nn - 1) * math.exp(h), nn - 1) - stats.chi2.cdf((nn - 1) * math.exp(-h), nn - 1), s)

print('\nchecked', len(shown_all), 'values')
if missing:
    print('NOT ON THE PAGE:', missing)
assert not missing, missing
print('all asserts passed')
