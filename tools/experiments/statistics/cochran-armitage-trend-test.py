"""Numbers for the library article 'Trends in Proportions: the Cochran-Armitage Test'
(cochran-armitage-trend-test).

System Python (pandas for the NHANES loaders, NumPy, SciPy). About three minutes.

1. The running sample: 150 of the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk()
   (seed 53002), diagnosed diabetes by body mass index category (under 25, 25-30, 30-35, 35-40,
   40 and over): the trend statistic with scores 1..5, the r x 2 chi-square, the partition,
   the regression slope, n r^2 and (n - 1) r^2, scores from the population medians of BMI.
2. The logistic model fitted by Newton's method: score, Wald and likelihood ratio statistics
   for the slope; the score statistic equals z^2 for the logit, probit and log-log links.
3. The exact conditional distribution of T given the margins (sum over the group counts with
   weights prod C(n_i, y_i)), on the running sample and on a small sample.
4. Power: samples of 150 and 300 drawn without replacement from the population (30 seeds
   5,800,000 + s and 5,850,000 + s, 2,000 samples each); size under the null (the population
   with the diabetes labels shuffled once per seed).
5. Worked problems: diabetes by age group (seed 53201, n = 120); a U-shaped table; the effect of
   the choice of scores.
"""
import sys
from fractions import Fraction
from math import comb, sqrt
from pathlib import Path

import numpy as np
from scipy import optimize, stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdadata as cd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('cochran-armitage-trend-test', allow_missing='--draft' in sys.argv)
show = page.show


def trend(n_i, y_i, x):
    """Return z, T, S_xx, pooled p, the r x 2 chi-square and the departure from linearity."""
    n_i, y_i, x = (np.asarray(v, float) for v in (n_i, y_i, x))
    n = n_i.sum()
    p = y_i.sum() / n
    xb = (n_i * x).sum() / n
    T = (y_i * (x - xb)).sum()
    S = (n_i * (x - xb) ** 2).sum()
    z = T / sqrt(p * (1 - p) * S)
    X2 = (n_i * (y_i / n_i - p) ** 2).sum() / (p * (1 - p))
    return z, T, S, p, X2, X2 - z * z


r = cd.risk()
popt = cd.crosstab(r['bmicat'], r['diabetes'], 5, 2)
assert popt.tolist() == [[1297, 101], [1366, 244], [893, 200], [429, 127], [345, 105]]
pop_n = popt.sum(1)
pop_y = popt[:, 1]
pop_p = pop_y / pop_n

# ---- 1. the running sample ---------------------------------------------------------------
print('1. running sample')
n = 150
idx = cd.sample_rows(5107, n, 53002)
t = cd.crosstab(r['bmicat'][idx], r['diabetes'][idx], 5, 2)
n_i = t.sum(1)
y_i = t[:, 1]
assert y_i.tolist() == [1, 6, 4, 5, 3] and n_i.tolist() == [42, 50, 22, 21, 15]
x = np.arange(1, 6, dtype=float)
z, T, S, p, X2, dep = trend(n_i, y_i, x)
for i in range(5):
    show(f'phat {i}', y_i[i] / n_i[i], 3, section='The setting')
    show(f'pop p {i}', pop_p[i], 3)
xb = float((n_i * x).sum() / n)
show('pooled p', p, 4)
show('xbar', xb, 4)
show('T', T, 3)
show('Sxx', S, 3)
show('Var T', p * (1 - p) * S, 3)
show('z', z, 3)
show('p two-sided', 2 * stats.norm.sf(abs(z)), 4)
show('p one-sided', stats.norm.sf(z), 4)
show('X2 4 df', X2, 3)
show('p X2', stats.chi2.sf(X2, 4), 3)
show('z2', z * z, 3)
show('departure', dep, 3)
show('p departure', stats.chi2.sf(dep, 3), 3)
b = T / S
show('slope b', b, 4)
# fitted line and departure by direct sum
fit = p + b * (x - xb)
dep_direct = float((n_i * (y_i / n_i - fit) ** 2).sum() / (p * (1 - p)))
assert abs(dep_direct - dep) < 1e-10
for i in range(5):
    print(f'  fitted {i}: {fit[i]:.3f}')
# correlation forms
X_ind = np.repeat(x, n_i)
Y_ind = np.concatenate([np.r_[np.ones(y), np.zeros(m - y)] for y, m in zip(y_i, n_i)])
rr = np.corrcoef(X_ind, Y_ind)[0, 1]
assert abs(n * rr * rr - z * z) < 1e-10
show('r', rr, 4)
show('(n-1) r2', (n - 1) * rr * rr, 3)
show('p (n-1)r2', stats.chi2.sf((n - 1) * rr * rr, 1), 4)
# scores from the population medians of BMI in each category
med = np.array([np.median(r['bmi'][r['bmicat'] == c]) for c in range(5)])
for c in range(5):
    show(f'median bmi {c}', med[c], 1)
zm = trend(n_i, y_i, med)[0]
show('z median scores', zm, 3)
show('p median scores', 2 * stats.norm.sf(abs(zm)), 4)
# affine invariance
assert abs(trend(n_i, y_i, 10 + 3 * x)[0] - z) < 1e-12
assert abs(trend(n_i, y_i, -x)[0] + z) < 1e-12
# population: chi-square distance and trend share of it
zP, TP, SP, pP, X2P, depP = trend(pop_n, pop_y, x)
show('pop X2', X2P, 2)
show('pop z2', zP * zP, 2)
show('pop share trend', zP * zP / X2P, 3)
for name, sc, want in (('1..5', x, '0.910'), ('medians', None, '0.877'), ('split at 30', np.array([0, 0, 1, 1, 1.]), '0.635')):
    if sc is None:
        sc = np.array([np.median(r['bmi'][r['bmicat'] == c]) for c in range(5)])
    zz, _, _, _, xx, _ = trend(pop_n, pop_y, sc)
    sh = zz * zz / xx
    shown = show(f'pop trend share {name}', sh, 3, section='Worked problems')    # pagecheck rounds half up
    assert shown == want, (name, sh)

# ---- 2. the logistic model ---------------------------------------------------------------
print('2. logistic and other links')


def fit_glm(h, dh, n_i, y_i, x, beta_fixed=None):
    """Maximize sum y ln h + (n - y) ln(1 - h) over (alpha, beta) by Fisher scoring."""
    a, bb = 0.0, 0.0
    a = optimize.brentq(lambda v: h(v) - y_i.sum() / n_i.sum(), -20, 20)
    for _ in range(200):
        eta = a + (0 if beta_fixed is not None else bb) * x
        mu = h(eta)
        w = dh(eta) ** 2 / (mu * (1 - mu))
        s = (y_i - n_i * mu) * dh(eta) / (mu * (1 - mu))
        if beta_fixed is not None:
            step = s.sum() / (n_i * w).sum()
            a += step
            if abs(step) < 1e-13:
                break
            continue
        Imat = np.array([[(n_i * w).sum(), (n_i * w * x).sum()], [(n_i * w * x).sum(), (n_i * w * x * x).sum()]])
        U = np.array([s.sum(), (s * x).sum()])
        d = np.linalg.solve(Imat, U)
        a, bb = a + d[0], bb + d[1]
        if np.max(np.abs(d)) < 1e-13:
            break
    eta = a + (0 if beta_fixed is not None else bb) * x
    mu = h(eta)
    ll = float((y_i * np.log(mu) + (n_i - y_i) * np.log(1 - mu)).sum())
    return a, bb, ll


def score_stat(h, dh, n_i, y_i, x):
    a0, _, _ = fit_glm(h, dh, n_i, y_i, x, beta_fixed=0)
    mu = h(a0) * np.ones_like(x)
    c = dh(a0) / (mu * (1 - mu))
    Ub = float(((y_i - n_i * mu) * c * x).sum())
    w = dh(a0) ** 2 / (mu * (1 - mu))
    Iaa, Iab, Ibb = (n_i * w).sum(), (n_i * w * x).sum(), (n_i * w * x * x).sum()
    return Ub * Ub / (Ibb - Iab * Iab / Iaa)


logit = (lambda e: 1 / (1 + np.exp(-e)), lambda e: np.exp(-e) / (1 + np.exp(-e)) ** 2)
probit = (stats.norm.cdf, stats.norm.pdf)
cloglog = (lambda e: 1 - np.exp(-np.exp(e)), lambda e: np.exp(e - np.exp(e)))
ni_f, yi_f = n_i.astype(float), y_i.astype(float)
for name, (h, dh) in (('logit', logit), ('probit', probit), ('cloglog', cloglog)):
    sc = score_stat(h, dh, ni_f, yi_f, x)
    assert abs(sc - z * z) < 1e-8, (name, sc, z * z)
a1, b1, ll1 = fit_glm(*logit, ni_f, yi_f, x)
a0, _, ll0 = fit_glm(*logit, ni_f, yi_f, x, beta_fixed=0)
LR = 2 * (ll1 - ll0)
mu = logit[0](a1 + b1 * x)
w = mu * (1 - mu)
Imat = np.array([[(ni_f * w).sum(), (ni_f * w * x).sum()], [(ni_f * w * x).sum(), (ni_f * w * x * x).sum()]])
se_b = sqrt(np.linalg.inv(Imat)[1, 1])
W = (b1 / se_b) ** 2
show('logit slope', b1, 3)
show('odds ratio per category', np.exp(b1), 2)
show('se slope', se_b, 3)
show('Wald', W, 3)
show('LR', LR, 3)
show('score', z * z, 3)
show('p Wald', stats.chi2.sf(W, 1), 4)
show('p LR', stats.chi2.sf(LR, 1), 4)

# ---- 3. exact conditional distribution ---------------------------------------------------
print('3. exact conditional test')


def exact_T(n_i, y_tot, x_int):
    """Distribution of sum x_i y_i given the n_i and sum y_i = y_tot: weights prod C(n_i, y_i)."""
    dist = {(0, 0): 1}
    for m, xv in zip(n_i, x_int):
        new = {}
        for (ys, ts), wgt in dist.items():
            for y in range(0, min(m, y_tot - ys) + 1):
                key = (ys + y, ts + xv * y)
                new[key] = new.get(key, 0) + wgt * comb(int(m), y)
        dist = new
    out = {}
    for (ys, ts), wgt in dist.items():
        if ys == y_tot:
            out[ts] = out.get(ts, 0) + wgt
    tot = sum(out.values())
    return {k: Fraction(v, tot) for k, v in out.items()}, tot      # exact weights


xi = [1, 2, 3, 4, 5]
d, tot = exact_T(n_i, int(y_i.sum()), xi)
assert tot == comb(int(n), int(y_i.sum()))     # Vandermonde: the weights sum to C(n, y)
s_obs = int((np.array(xi) * y_i).sum())
mean_s = sum(k * v for k, v in d.items())                     # Fractions: exact
var_s = sum((k - mean_s) ** 2 * v for k, v in d.items())
assert mean_s == Fraction(int(y_i.sum()) * int((n_i * x).sum()), int(n))
assert abs(float(var_s) - p * (1 - p) * S * n / (n - 1)) < 1e-9
p_up = sum(v for k, v in d.items() if k >= s_obs)
p_two = sum(v for k, v in d.items() if abs(k - mean_s) >= abs(s_obs - mean_s))
show('sum x y observed', s_obs, 0, near='observed')
show('exact one-sided', p_up, 4)
show('exact two-sided', p_two, 4)

# small sample
i_small = cd.sample_rows(5107, 40, 53101)
ts_ = cd.crosstab(r['bmicat'][i_small], r['diabetes'][i_small], 5, 2)
print('  small sample', ts_[:, 1].tolist(), ts_.sum(1).tolist())
ns_, ys_ = ts_.sum(1), ts_[:, 1]
zs, Ts, Ss, ps, X2s, deps = trend(ns_, ys_, x)
ds, _ = exact_T(ns_, int(ys_.sum()), xi)
so = int((np.array(xi) * ys_).sum())
ms = sum(k * v for k, v in ds.items())
ps_up = sum(v for k, v in ds.items() if k >= so)
ps_two = sum(v for k, v in ds.items() if abs(k - ms) >= abs(so - ms))
show('small z', zs, 3)
show('small p normal two', 2 * stats.norm.sf(abs(zs)), 4)
zc = zs * sqrt((40 - 1) / 40)
show('small z conditional variance', zc, 3)
show('small p normal conditional two', 2 * stats.norm.sf(abs(zc)), 4)
show('small exact two', ps_two, 4)
show('small exact one', ps_up, 4)
show('small sum x y', so, 0, near='observed')
show('small expected sum', ms, 2)
small_y, small_n = ys_.tolist(), ns_.tolist()

# ---- 4. power and size -------------------------------------------------------------------
print('4. power and size')
reps = 2000
crit1, crit4 = stats.chi2.ppf(0.95, 1), stats.chi2.ppf(0.95, 4)
bm, dia = r['bmicat'], r['diabetes']
for m_, base in ((150, 5_800_000), (300, 5_850_000)):
    rz, rx, sz, sx = [], [], [], []
    for s in range(30):
        rng = np.random.default_rng(base + s)
        dia0 = rng.permutation(dia)           # a null population with the same margins
        kz = kx = k0z = k0x = 0
        for _ in range(reps):
            ii = rng.choice(5107, m_, replace=False)
            for dd, which in ((dia, 'alt'), (dia0, 'null')):
                tt = np.bincount(bm[ii] * 2 + dd[ii], minlength=10).reshape(5, 2)
                nn, yy = tt.sum(1), tt[:, 1]
                keep = nn > 0
                if yy.sum() in (0, nn.sum()):
                    continue
                zz, _, _, _, xx, _ = trend(nn[keep], yy[keep], x[keep])
                dfx = keep.sum() - 1
                cz = zz * zz > crit1
                cx = xx > stats.chi2.ppf(0.95, dfx)
                if which == 'alt':
                    kz += cz
                    kx += cx
                else:
                    k0z += cz
                    k0x += cx
        rz.append(kz)
        rx.append(kx)
        sz.append(k0z)
        sx.append(k0x)
    for name, rr_ in (('power trend', rz), ('power X2', rx), ('size trend', sz), ('size X2', sx)):
        mm, q1, q3 = cd.median_iqr(rr_, reps)
        show(f'{name} n={m_} median', mm, 4)
        show(f'{name} n={m_} q1', q1, 4)
        show(f'{name} n={m_} q3', q3, 4)

# ---- 5. worked problems ------------------------------------------------------------------
print('5. worked problems')
ia = cd.sample_rows(5107, 120, 53201)
ta = cd.crosstab(r['agegrp'][ia], r['diabetes'][ia], 3, 2)
na, ya = ta.sum(1), ta[:, 1]
print('  age sample', ya.tolist(), na.tolist())
xa = np.array([1.0, 2.0, 3.0])
za, Ta, Sa, pa, X2a, depa = trend(na, ya, xa)
xba = float((na * xa).sum() / na.sum())
show('age xbar', xba, 4)
show('age pooled', pa, 4)
show('age T', Ta, 3)
show('age Sxx', Sa, 3)
show('age z', za, 3)
show('age p', 2 * stats.norm.sf(abs(za)), 5)
show('age X2', X2a, 3)
show('age departure', depa, 3)
for i in range(3):
    show(f'age phat {i}', ya[i] / na[i], 3)
assert ya.tolist() == [1, 6, 11] and na.tolist() == [37, 37, 46]
show('age z2', za * za, 3)
for i in range(3):
    show(f'age T term {i}', abs((xa[i] - xba) * ya[i]), 3, section='Worked problems')
    show(f'age Sxx term {i}', na[i] * (xa[i] - xba) ** 2, 3, section='Worked problems')
# scores 0,0,1,1,1 equal the collapsed two-group comparison
zc2 = trend(n_i, y_i, np.array([0, 0, 1, 1, 1.]))[0]
tc = np.array([[y_i[:2].sum(), n_i[:2].sum() - y_i[:2].sum()], [y_i[2:].sum(), n_i[2:].sum() - y_i[2:].sum()]])
assert abs(cd.pearson(tc, cd.expected_independence(tc)) - zc2 * zc2) < 1e-10
# U shape
nu = np.array([50, 50, 50])
yu = np.array([20, 10, 20])
zu, Tu, Su, pu, X2u, depu = trend(nu, yu, xa)
assert abs(zu) < 1e-12
show('U X2', X2u, 3)
show('U p X2', stats.chi2.sf(X2u, 2), 4)
show('U pooled', pu, 4)
# scores: equally spaced vs medians vs a coarse split
for name, sc in (('x 1..5', x), ('medians', med), ('0,0,1,1,1', np.array([0, 0, 1, 1, 1.]))):
    zz = trend(n_i, y_i, sc)[0]
    show(f'scores {name} z', zz, 3)
    show(f'scores {name} p', 2 * stats.norm.sf(abs(zz)), 4)

page.done()
