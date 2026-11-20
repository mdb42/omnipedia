"""Numbers for the library article `concentration-inequalities` (Concentration Inequalities: Hoeffding and
Bernstein), statistics collection, unit Statistical Learning Theory.

Needs NumPy, SciPy and pandas (system Python 3.13); about two minutes once the data are cached. Data from
sltdata.py (NHANES 2017-2018 adults with an HbA1c result and an answer to the diabetes question; downloaded
once, hash-checked). Run from the repository root:

    python tools/experiments/statistics/concentration-inequalities.py [--draft]

The running classifier is the best threshold of empirical-risk-minimization, h*(x) = 1{HbA1c >= 6.7%}, whose
risk on the 5,210 adults is p = 437/5210. A held-out (test) set of size n is n draws of one adult, with
replacement unless said; its error rate is the mean of n independent Bernoulli(p) losses.

Sections:
1. Hoeffding's lemma checked on the Bernoulli losses.
2. Half-widths at confidence 95% (delta = 0.05) for n = 100, 500, 1,000, 5,000: Hoeffding, Bernstein (the
   true variance), the Chernoff bound with the Kullback-Leibler exponent (Hoeffding's Theorem 1), the normal
   (CLT) approximation, and the exact binomial.
3. Test-set sizes for +-epsilon at delta = 0.05, p = 437/5210 and p = 1/2, by the same five routes.
4. Simulation (30 seeds, NumPy default_rng([20261121, seed, n]), seed = 0..29, R = 10,000 test sets each):
   how often each interval misses p, with replacement and without (n distinct adults).
5. McDiarmid's inequality for the largest deviation over all thresholds, m = 500 (30 seeds, R = 2,000).
6. Worked problems.
"""
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy.stats import binom, norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import sltdata as sl  # noqa: E402

page = Page('concentration-inequalities', allow_missing=('--draft' in sys.argv))
show, text = page.show, page.text
fs = math.fsum
OUT = {}
DELTA = 0.05
LOG = math.log(2 / DELTA)
Z975 = float(norm.ppf(0.975))


def q3(v):
    v = np.sort(np.asarray(v, float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))


def kl(a, b):
    """Bernoulli Kullback-Leibler divergence kl(a || b), natural logarithm."""
    r = 0.0
    if a > 0:
        r += a * math.log(a / b)
    if a < 1:
        r += (1 - a) * math.log((1 - a) / (1 - b))
    return r


def kl_tail(n, e, p):
    """Chernoff bound with the exact exponent for P(|mean - p| >= e), Bernoulli(p)."""
    t = 0.0
    if p + e <= 1:
        t += math.exp(-n * kl(p + e, p)) if p + e < 1 else p ** n
    if p - e >= 0:
        t += math.exp(-n * kl(p - e, p)) if p - e > 0 else (1 - p) ** n
    return t


def exact_tail_gt(n, e, p):
    """P(|K/n - p| > e) for K ~ Binomial(n, p), with p and e Fractions (exact boundaries)."""
    up = math.floor(n * (p + e)) + 1                 # K >= up  <=>  K/n - p > e
    lo = math.ceil(n * (p - e)) - 1                  # K <= lo  <=>  p - K/n > e
    pf = float(p)
    return float(binom.sf(up - 1, n, pf)) + (float(binom.cdf(lo, n, pf)) if lo >= 0 else 0.0)


def exact_tail_ge(n, e, p):
    """P(|K/n - p| >= e), p and e Fractions."""
    up = math.ceil(n * (p + e))
    lo = math.floor(n * (p - e))
    pf = float(p)
    return float(binom.sf(up - 1, n, pf)) + (float(binom.cdf(lo, n, pf)) if lo >= 0 else 0.0)


def bern_width(n, s2, c, L=LOG):
    """Solve n e^2 / (2 s2 + 2 c e / 3) = L for e > 0."""
    return (c * L / 3 + math.sqrt((c * L / 3) ** 2 + 2 * s2 * n * L)) / n


def kl_width(n, p, d=DELTA):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if kl_tail(n, mid, p) <= d:
            hi = mid
        else:
            lo = mid
    return hi


def exact_width(n, p, d=DELTA):
    """Smallest e among the distances |k/n - p| with P(|K/n - p| > e) <= d (exact Fractions)."""
    cands = sorted({abs(F(k, n) - p) for k in range(n + 1)})
    for e in cands:
        if exact_tail_gt(n, e, p) <= d:
            return e
    raise RuntimeError


# ------------------------------------------------------------------ data
A = sl.nhanes_a1c()
code = sl.grid_codes(A.a1c)
yv = A.y.to_numpy()
N = len(yv)
T_STAR = 67
loss = ((code >= T_STAR).astype(int) != yv).astype(int)      # 0-1 loss of h* for each adult
assert int(loss.sum()) == 437 and N == 5210
p = F(437, N)
pf = float(p)
s2 = pf * (1 - pf)
c = 1 - pf                                                   # |loss - p| <= max(p, 1 - p) = 1 - p
text('N', f'{N:,}', near='adults')
show('p', p, 4, near='437')
show('sigma2', p * (1 - p), 4, near='variance')
show('sigma', math.sqrt(s2), 4, near='standard deviation')

# ------------------------------------------------------------------ 1. Hoeffding's lemma
print('=== 1. Hoeffding lemma ===')
for t in (1.0, 4.0, 10.0):
    psi = math.log((1 - pf) * math.exp(-t * pf) + pf * math.exp(t * (1 - pf)))
    print(f't={t}: log mgf {psi:.5f}, Hoeffding t^2/8 {t*t/8:.5f}, variance term t^2 s2/2 {t*t*s2/2:.5f}')
    OUT[f'lemma_{t}'] = [psi, t * t / 8]
psi4 = math.log((1 - pf) * math.exp(-4 * pf) + pf * math.exp(4 * (1 - pf)))
show('psi(4)', psi4, 4, near='t = 4')
show('t^2/8 at 4', F(16, 8), 0, near='t = 4')

# Chebyshev at n = 500, with the true variance and with the largest variance 1/4
cheb_true = math.sqrt(s2 / (500 * DELTA))
cheb_worst = math.sqrt(0.25 / (500 * DELTA))
print('Chebyshev half-widths at n = 500:', cheb_true, cheb_worst)
show('cheb true', cheb_true, 4, near='Chebyshev')
show('cheb worst', cheb_worst, 4, near='Chebyshev')

# ------------------------------------------------------------------ 2. half-widths
print('=== 2. half-widths at 95% ===')
W = {}
for n in (100, 500, 1000, 5000):
    eH = math.sqrt(LOG / (2 * n))
    eB = bern_width(n, s2, c)
    eK = kl_width(n, pf)
    eC = Z975 * math.sqrt(s2 / n)
    eE = exact_width(n, p)
    W[n] = dict(H=eH, B=eB, KL=eK, CLT=eC, exact=float(eE))
    print(f'n={n}: Hoeffding {eH:.4f}  Bernstein {eB:.4f}  KL {eK:.4f}  CLT {eC:.4f}  exact {float(eE):.4f}')
    sec = 'Widths and sample sizes compared'
    for k, v in W[n].items():
        show(f'width {k} n={n}', v, 4, section=sec)
OUT['widths'] = {str(n): W[n] for n in W}

# ------------------------------------------------------------------ 3. test-set sizes
print('=== 3. test-set sizes at delta = 0.05 ===')
SIZES = {}
for name, pp in (('p', p), ('half', F(1, 2))):
    ppf = float(pp)
    v2 = ppf * (1 - ppf)
    cc = max(ppf, 1 - ppf)
    for e in (F(1, 100), F(2, 100), F(5, 100)):
        ef = float(e)
        nH = math.ceil(LOG / (2 * ef * ef))
        nB = math.ceil(LOG * (2 * v2 + 2 * cc * ef / 3) / (ef * ef))
        nC = math.ceil(Z975 ** 2 * v2 / (ef * ef))
        nK = next(n for n in range(1, nH + 1) if kl_tail(n, ef, ppf) <= DELTA)
        ok = np.array([exact_tail_ge(n, e, pp) <= DELTA for n in range(1, nH + 1)])
        bad = np.nonzero(~ok)[0]
        nE = int(bad.max()) + 2 if len(bad) else 1          # holds at nE and every larger n up to nH
        nE1 = int(np.argmax(ok)) + 1                        # first n at which it holds
        SIZES[(name, ef)] = dict(H=nH, B=nB, KL=nK, CLT=nC, exact=nE, exact_first=nE1)
        print(f'{name} e={ef}: Hoeffding {nH}  Bernstein {nB}  KL {nK}  CLT {nC}  exact {nE} (first {nE1})')
        for k, v in SIZES[(name, ef)].items():
            show(f'size {k} {name} {ef}', v, 0, section='Widths and sample sizes compared')
OUT['sizes'] = {f'{k[0]}_{k[1]}': v for k, v in SIZES.items()}

# curves for the figure: P(|mean - p| >= 0.02) against n
e2 = F(2, 100)
ns = list(range(20, 6001, 5))
OUT['curve'] = dict(
    n=ns,
    exact=[exact_tail_ge(n, e2, p) for n in ns],
    clt=[2 * float(norm.sf(0.02 * math.sqrt(n) / math.sqrt(s2))) for n in ns],
    kl=[kl_tail(n, 0.02, pf) for n in ns],
    bern=[2 * math.exp(-n * 0.0004 / (2 * s2 + 2 * c * 0.02 / 3)) for n in ns],
    hoeff=[2 * math.exp(-2 * n * 0.0004) for n in ns])

# ------------------------------------------------------------------ 4. exact and simulated misses
print('=== 4a. exact miss probabilities ===')
from scipy.stats import hypergeom  # noqa: E402
EXM = {}
for n in (100, 500, 1000):
    k = np.arange(n + 1)
    pk = binom.pmf(k, n, pf)
    hk = hypergeom.pmf(k, N, 437, n)
    phk = k / n
    dev = np.abs(phk - pf)
    wald = Z975 * np.sqrt(phk * (1 - phk) / n)
    row = {}
    for name, w in (('H', W[n]['H']), ('B', W[n]['B']), ('CLT', W[n]['CLT'])):
        row[name] = float(fs(pk[dev > w]))
        row[name + '_wor'] = float(fs(hk[dev > w]))
    row['Wald'] = float(fs(pk[dev > wald]))
    row['Wald_wor'] = float(fs(hk[dev > wald]))
    EXM[n] = row
    print(f'n={n}: ' + '  '.join(f'{a} {b:.5f}' for a, b in row.items()))
OUT['exact_miss'] = {str(n): EXM[n] for n in EXM}

print('=== 4b. simulated misses ===')
R = 10_000
SIM = {}
for n in (100, 500, 1000):
    eH, eB, eC = W[n]['H'], W[n]['B'], W[n]['CLT']
    eE = W[n]['exact']
    res = []
    for sd in range(30):
        rng = np.random.default_rng([20261121, sd, n])
        # the number of misclassified adults in a test set: binomial with replacement, hypergeometric
        # without (the same laws as drawing the adults themselves)
        ph = rng.binomial(n, pf, size=R) / n
        dev = np.abs(ph - pf)
        wald = Z975 * np.sqrt(ph * (1 - ph) / n)
        ph2 = rng.hypergeometric(437, N - 437, n, size=R) / n
        dev2 = np.abs(ph2 - pf)
        res.append((np.mean(dev > eH), np.mean(dev > eB), np.mean(dev > eC), np.mean(dev > wald),
                    np.mean(dev > eE + 1e-12), np.mean(dev2 > eH), np.mean(dev2 > wald * 1.0),
                    float(np.std(ph2) / np.std(ph))))
    a = np.array(res)
    SIM[n] = {k: q3(a[:, j]) for j, k in enumerate(['H', 'B', 'CLT', 'Wald', 'exact', 'H_wor', 'Wald_wor', 'sd_ratio'])}
    print(f'n={n}: ' + '  '.join(f'{k} {v[0]:.4f} ({v[1]:.4f}-{v[2]:.4f})' for k, v in SIM[n].items()),
          f' fpc {math.sqrt((N - n) / (N - 1)):.4f}')
OUT['sim'] = {str(n): SIM[n] for n in SIM}

SEC4 = 'Widths and sample sizes compared'
for n in (100, 500, 1000):
    for k in ('H', 'B', 'CLT', 'Wald'):
        text(f'miss {k} n={n}', f'{EXM[n][k]:.4f} / {SIM[n][k][0]:.4f}', section=SEC4)
    assert EXM[n]['H'] < 0.0001 and EXM[n]['B'] < 0.005 and EXM[n]['Wald'] > 0.05
    assert abs(EXM[n]['CLT'] - W[n]['CLT']) < 1        # (shape check only)
show('wald 100 pct', round(100 * EXM[100]['Wald']), 0, near='at 100 test cases')
text('seed sim', 'default_rng([20261121, seed, n])', section=SEC4)
SEC5 = 'Test sets drawn without replacement'
for n in (100, 500, 1000):
    show(f'sd ratio {n}', SIM[n]['sd_ratio'][0], 4, section=SEC5)
    show(f'fpc {n}', math.sqrt((N - n) / (N - 1)), 4, section=SEC5)
    show(f'B wor {n}', EXM[n]['B_wor'], 4, section=SEC5)
    show(f'Wald wor {n}', EXM[n]['Wald_wor'], 4, section=SEC5)
    assert EXM[n]['B_wor'] <= EXM[n]['B'] and EXM[n]['Wald_wor'] <= EXM[n]['Wald']
# ratios stated in the text
rH = [W[n]['H'] / W[n]['exact'] for n in W]
rB = [W[n]['B'] / W[n]['exact'] for n in W]
rK = [W[n]['KL'] / W[n]['exact'] for n in W]
print('ratios H/exact', rH, 'B/exact', rB, 'KL/exact', rK)
assert all(2.45 <= r < 2.55 for r in rH) and all(1.35 <= r < 1.65 for r in rB + rK)
assert all(abs(W[n]['CLT'] - W[n]['exact']) < 0.0005 for n in W)
show('conf ratio', math.log(2000) / math.log(40), 2, near='99.9%')
for k in ('p', 'half'):
    for e in (0.01, 0.02, 0.05):
        sz = SIZES[(k, e)]
        assert sz['exact'] <= sz['KL'] and sz['KL'] <= sz['H']
        if k == 'half':
            assert abs(sz['KL'] - sz['H']) <= 2 and sz['B'] > sz['H'] and 1.8 < sz['H'] / sz['exact'] < 2.0
        else:
            assert 2.7 < sz['H'] / sz['B'] < 3.3 and 0.45 < sz['exact'] / sz['B'] < 0.55
# opening numbers
show('open CLT', W[500]['CLT'], 4, near='normal approximation says')
show('open exact', W[500]['exact'], 4, near='exact binomial distribution confirms')
show('open H', W[500]['H'], 4, near='Hoeffding')
show('open B', W[500]['B'], 4, near='Bernstein')
show('KL 500 text', W[500]['KL'], 4, near='large')

# ------------------------------------------------------------------ 5. McDiarmid for the largest deviation
print('=== 5. McDiarmid ===')
m = 500
ts = np.arange(int(code.min()), int(code.max()) + 2)
popL = np.array([sl.errors_at(code, yv, t) for t in ts]) / N
lo = int(code.min())
nb = len(ts)
R2 = 2000
mc = []
for sd in range(30):
    rng = np.random.default_rng([20261122, sd, m])
    Zs = np.empty(R2)
    for r in range(R2):
        idx = rng.integers(0, N, m)
        cc_, yy = code[idx] - lo, yv[idx]
        pos = np.bincount(cc_[yy == 1], minlength=nb)
        neg = np.bincount(cc_[yy == 0], minlength=nb)
        fn = np.concatenate([[0], np.cumsum(pos)])[:nb]
        fp = neg.sum() - np.concatenate([[0], np.cumsum(neg)])[:nb]
        Zs[r] = np.max(np.abs((fn + fp) / m - popL))
    EZ = Zs.mean()
    mc.append((EZ, Zs.std(), np.quantile(Zs, 0.95) - EZ, np.mean(Zs - EZ >= 0.02)))
a = np.array(mc)
MC = {k: q3(a[:, j]) for j, k in enumerate(['EZ', 'sdZ', 'q95dev', 'p02'])}
mcd_w = math.sqrt(math.log(1 / DELTA) / (2 * m))
mcd_p02 = math.exp(-2 * m * 0.02 ** 2)
print('  '.join(f'{k} {v[0]:.4f} ({v[1]:.4f}-{v[2]:.4f})' for k, v in MC.items()),
      f'McDiarmid width {mcd_w:.4f}, bound at 0.02 {mcd_p02:.4f}')
OUT['mcdiarmid'] = dict(MC=MC, width=mcd_w, p02=mcd_p02)
SEC6 = "Functions of many variables: McDiarmid's inequality"
show('mc width', mcd_w, 4, section=SEC6)
show('mc EZ', MC['EZ'][0], 4, section=SEC6)
show('mc sd', MC['sdZ'][0], 4, section=SEC6)
show('mc q95', MC['q95dev'][0], 4, section=SEC6)
text('mc seed', 'default_rng([20261122, seed, 500])', section=SEC6)
show('mc loose', mcd_w / MC['q95dev'][0], 1, section='Worked problems')

# ------------------------------------------------------------------ 6. worked problems
print('=== 6. worked problems ===')
# Problem 1: a test set for +-0.02 at 95%, knowing nothing, and knowing only p <= 0.1
e = 0.02
n_h = math.ceil(LOG / (2 * e * e))
n_b01 = math.ceil(LOG * (2 * 0.09 + 2 * 1 * e / 3) / (e * e))
print('P1: Hoeffding', n_h, ' Bernstein with p <= 0.1 (sigma^2 <= 0.09, c = 1):', n_b01)
show('wp1 log', LOG, 4, section='Worked problems')
show('wp1 bern', n_b01, 0, section='Worked problems')
show('wp1 hoeff', n_h, 0, section='Worked problems')
# Problem 2: the fair coin: log cosh(t/2) against t^2/8
for t in (1.0, 4.0):
    v = math.log(math.cosh(t / 2))
    print(f'P2: t={t}: ln cosh(t/2) = {v:.4f}, t^2/8 = {t*t/8:.4f}')
show('wp2 lncosh2', math.log(math.cosh(2.0)), 4, section='Worked problems')
# Problem 3: McDiarmid for the largest deviation, m = 500
show('wp3 width', mcd_w, 4, section='Worked problems')
show('wp3 obs q95', MC['q95dev'][0], 4, section='Worked problems')
show('wp3 EZ', MC['EZ'][0], 4, section='Worked problems')
show('wp3 sd', MC['sdZ'][0], 4, section='Worked problems')
show('wp3 p02', MC['p02'][0], 3, section='Worked problems')
show('wp3 bound02', mcd_p02, 2, section='Worked problems')
# Problem 4: when Bernstein (c = 1) beats Hoeffding at epsilon = 0.02: sigma^2 < 1/4 - e/3
s2_cross = F(1, 4) - F(2, 100) / 3
p_cross = (1 - math.sqrt(1 - 4 * float(s2_cross))) / 2
print('P4: sigma^2 <', float(s2_cross), ' p <', p_cross)
show('wp4 s2', s2_cross, 4, section='Worked problems')
show('wp4 p', p_cross, 3, section='Worked problems')
show('wp4 p upper', 1 - p_cross, 3, section='Worked problems')
# Problem 1, intermediate values
show('wp1 raw', LOG / (2 * e * e), 1, section='Worked problems')
show('wp1 c term', F(2, 100) * 2 / 3, 5, section='Worked problems')
show('wp1 save', 100 * (1 - n_b01 / n_h), 0, section='Worked problems')

# the factors in Hoeffding's width (after the half-width table)
SECW = 'Widths and sample sizes compared'
f_var = 0.5 / math.sqrt(s2)
f_free = math.sqrt(LOG / 2) / (Z975 / 2)
print('factors', f_var, f_free, f_var * f_free, 'size factor', (LOG / 2) / (Z975 ** 2 / 4))
assert abs(f_var * f_free - W[500]['H'] / W[500]['CLT']) < 1e-12
show('factor var', f_var, 2, section=SECW)
show('factor free', f_free, 2, section=SECW)
show('factor H/CLT', W[500]['H'] / W[500]['CLT'], 1, section=SECW)
show('size factor', (LOG / 2) / (Z975 ** 2 / 4), 2, section=SECW)
assert abs(f_free ** 2 - (LOG / 2) / (Z975 ** 2 / 4)) < 1e-12        # 1.92 is the square of 1.39
szB, szK = SIZES[('half', 0.01)]['B'], SIZES[('half', 0.01)]['KL']
show('half B ratio', szB / SIZES[('half', 0.01)]['exact'], 2, near='1.90 times')
show('half KL ratio', szK / SIZES[('half', 0.01)]['exact'], 2, near='times the exact size')
show('mc loose 2.7', mcd_w / MC['q95dev'][0], 1, near='a factor of about')
# interquartile ranges stated on the page
miss_iqr = max(max(abs(SIM[n][k][j] - SIM[n][k][0]) for j in (1, 2)) for n in SIM for k in ('H', 'B', 'CLT', 'Wald'))
sd_iqr = max(max(abs(SIM[n]['sd_ratio'][j] - SIM[n]['sd_ratio'][0]) for j in (1, 2)) for n in SIM)
assert miss_iqr <= 0.0020 and sd_iqr <= 0.007, (miss_iqr, sd_iqr)
text('miss iqr', 'within 0.0020 of its median', section=SECW)
text('sd iqr', 'within 0.007 of its median', section='Test sets drawn without replacement')
for k, lab in (('EZ', 'mc EZ iqr'), ('sdZ', 'mc sd iqr'), ('q95dev', 'mc q95 iqr')):
    text(lab, f'{MC[k][1]:.4f} to {MC[k][2]:.4f}', section=SEC6)

# the unit's topic page: numbers quoted from this article
topic = Page('statistical-learning-theory', allow_missing=('--draft' in sys.argv))
topic.show('t H', SIZES[('p', 0.02)]['H'], 0, near="Hoeffding's inequality")
topic.show('t B', SIZES[('p', 0.02)]['B'], 0, near="Bernstein's")
topic.show('t exact', SIZES[('p', 0.02)]['exact'], 0, near='exact binomial needs')
topic.show('t ratio', W[500]['H'] / W[500]['exact'], 1, near='as wide as the exact')
topic.done()

with open(os.path.join(HERE, 'data', 'concentration-inequalities.json'), 'w') as fh:
    json.dump(OUT, fh, indent=1)
page.done()
