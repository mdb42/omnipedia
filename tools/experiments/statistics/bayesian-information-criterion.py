"""Numbers for the library article bayesian-information-criterion (Statistics / Prediction Error and Model Choice).

Needs the system Python (NumPy, SciPy; pandas through lmdata.py and ../applied-statistics/descdata.py for the NHANES files,
which are pinned by SHA-256 and cached in the system temp folder). About 2 minutes.

Data
- NHANES 2017-2018: the 5,176 adults of lmdata.nhanes_lm() (mean systolic pressure, age 18-80, with a BMI; the unit's population), treated
  as a finite population (survey weights ignored). Age is rescaled to t = (age - 49)/31 in [-1, 1] and
  polynomials are fitted in the Legendre basis; a candidate of degree d has d + 1 coefficients and, with the
  error variance, k = d + 2 estimated parameters.

What is computed
1. Laplace's method in one dimension: the binomial marginal likelihood with a uniform prior (exact by the beta
   function) against Laplace's approximation for x = 0.3 n; the relative error times n against the predicted
   coefficient h4/(8a^2) + 5 h3^2/(24 a^3).
2. The criteria on all 5,176 adults, degrees 0-8 (AIC, BIC, and the exact leave-one-out error for reference).
3. Exact two-model probabilities in the normal linear model: AIC's and BIC's chance of preferring the cubic
   when the quadratic is true (central F, any design), and of preferring the line when the population
   quadratic is true (noncentral F, designs made of r copies of the population's ages).
4. The limit of AIC's choice over a nested sequence: the argmin of the random walk W_r = sum (2 - Z_l^2),
   six extra degrees (30 seeds x 200,000 walks).
5. Simulation A (truth in the candidate set): mean = the population quadratic, normal errors with the
   population quadratic's residual SD, ages drawn with replacement; candidates degrees 0-8; n = 100 to
   102,400; 30 seeds (1-30) x 200 data sets per n. Selection frequencies of AIC and BIC.
6. Simulation B (truth outside the set): mean = the population mean pressure at each single year of age
   (63 ages), normal errors with the pooled within-age SD; candidates degrees 0-10; n = 100 to 25,600;
   30 seeds x 200 data sets. Selected degrees and the loss ratio L(selected)/min L (Shao 1997, eq. 2.3).
7. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.
Run: python tools/experiments/statistics/bayesian-information-criterion.py [--draft]
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import lmdata  # noqa: E402  (the unit's population: 5,176 adults)
from pagecheck import Page  # noqa: E402

page = Page('bayesian-information-criterion', allow_missing='--draft' in sys.argv)
show = page.show
SEEDS = range(1, 31)


def median_iqr(v):
    q = np.percentile(np.asarray(v, float), [25, 50, 75])
    return q[1], q[0], q[2]


def mi(label, v, places, near=None, section=None):
    m, lo, hi = median_iqr(v)
    show(label + ' median', m, places, near=near, section=section)
    show(label + ' q1', lo, places, near=near, section=section)
    show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ---------------------------------------------------------------- 1. Laplace in one dimension
print('1. Laplace, binomial with uniform prior, x = 0.3 n')
p = 0.3
a = 1 / (p * (1 - p))                       # -h''(p) for h = p ln t + (1-p) ln(1-t)
h3 = 2 / p**2 - 2 / (1 - p)**2
h4 = -6 / p**3 - 6 / (1 - p)**3
coef = h4 / (8 * a**2) + 5 * h3**2 / (24 * a**3)
show('a', a, 3, near='$a = ')
show('h3', h3, 3, near='h_3')
show('h4', h4, 3, near='h_4')
show('coef', coef, 4, near='coefficient')
lap_rows = []
for n in (10, 40, 160, 640, 2560):
    x = round(p * n)
    exact = special.betaln(x + 1, n - x + 1)
    h_hat = p * math.log(p) + (1 - p) * math.log(1 - p)
    lap = n * h_hat + 0.5 * math.log(2 * math.pi / (n * a))
    rel = math.expm1(exact - lap)           # exact / Laplace - 1
    lap_rows.append((n, x, exact, lap, rel, n * rel))
    print(f'  n={n} x={x} exact={exact:.6f} laplace={lap:.6f} rel={rel:.3e} n*rel={n*rel:.4f}')
for n, x, exact, lap, rel, nrel in lap_rows:
    near = f'| {n:,} |'
    show(f'exact ln m n={n}', exact, 4, near=near, section='A check on the binomial')
    show(f'laplace ln m n={n}', lap, 4, near=near, section='A check on the binomial')
    show(f'n*rel n={n}', nrel, 4, near=near, section='A check on the binomial')
show('rel err n=10 percent', lap_rows[0][4] * 100, 2, near='per cent')

# ---------------------------------------------------------------- data
_pop = lmdata.nhanes_lm()
y_pop = _pop.sbp.to_numpy(dtype=float)
age_pop = _pop.age.to_numpy(dtype=float)
N = len(y_pop)
assert N == 5176
t_pop = (age_pop - 49) / 31
DMAX_A, DMAX_B = 8, 10


def leg(t, d):
    return np.polynomial.legendre.legvander(t, d)


# ---------------------------------------------------------------- 2. the population itself
print('2. criteria on the 5,176 adults')
Q, R = np.linalg.qr(leg(t_pop, DMAX_A))
z = Q.T @ y_pop
rss = np.array([y_pop @ y_pop - np.sum(z[:d + 1] ** 2) for d in range(DMAX_A + 1)])
aic = N * np.log(rss / N) + 2 * (np.arange(DMAX_A + 1) + 2)
bic = N * np.log(rss / N) + np.log(N) * (np.arange(DMAX_A + 1) + 2)
loo = []
for d in range(DMAX_A + 1):
    Qd = Q[:, :d + 1]
    h = np.sum(Qd ** 2, axis=1)
    e = y_pop - Qd @ (Qd.T @ y_pop)
    loo.append(np.mean((e / (1 - h)) ** 2))
loo = np.array(loo)
for d in range(DMAX_A + 1):
    print(f'  d={d} rss/n={rss[d]/N:.3f} AIC={aic[d]:.2f} BIC={bic[d]:.2f} LOO={loo[d]:.3f}')
    near = f'| {d} |'
    show(f'pop rss/n d={d}', rss[d] / N, 2, near=near, section='The criteria on the NHANES adults')
    show(f'pop AIC d={d}', aic[d] - aic.min(), 2, near=near, section='The criteria on the NHANES adults')
    show(f'pop BIC d={d}', bic[d] - bic.min(), 2, near=near, section='The criteria on the NHANES adults')
d_aic, d_bic, d_loo = int(np.argmin(aic)), int(np.argmin(bic)), int(np.argmin(loo))
assert (d_aic, d_bic, d_loo) == (5, 1, 5), (d_aic, d_bic, d_loo)
show('ln N', math.log(N), 3, near='\\ln')
page.text('N', '5,176')
# exact F test of degree 5 against degree 1 (four extra coefficients), for the text
Fst = ((rss[1] - rss[5]) / 4) / (rss[5] / (N - 6))
pF = stats.f.sf(Fst, 4, N - 6)
show('F 5 vs 1', Fst, 2, near='F =', section='The criteria on the NHANES adults')
show('p 5 vs 1', pF, 4, near='F =', section='The criteria on the NHANES adults')
show('df2', N - 6, 0, near='degrees of freedom', section='The criteria on the NHANES adults')
show('rss drop', (rss[1] - rss[5]) / N, 2, near='lowers', section='The criteria on the NHANES adults')
show('rss drop pct', 100 * (rss[1] - rss[5]) / rss[1], 1, near='lowers', section='The criteria on the NHANES adults')
show('half BIC gap', (bic[5] - bic[1]) / 2, 1, near='e^{', section='The criteria on the NHANES adults')
show('pen ratio', math.log(N) / 2, 2, near='four times')

# population quadratic (truth of simulation A)
X2 = leg(t_pop, 2)
b2, *_ = np.linalg.lstsq(X2, y_pop, rcond=None)
res2 = y_pop - X2 @ b2
sigA = math.sqrt(res2 @ res2 / (N - 3))
show('b0', b2[0], 3, near='P_1')
show('b1', b2[1], 3, near='P_1')
show('b2', b2[2], 3, near='P_2')
show('sigma A', sigA, 2, near='\\sigma')
muA_pop = X2 @ b2
X1 = leg(t_pop, 1)
H1mu = X1 @ np.linalg.lstsq(X1, muA_pop, rcond=None)[0]
cA = float(np.sum((muA_pop - H1mu) ** 2) / (N * sigA ** 2))   # noncentrality per observation
show('c per obs', cA, 5, near='per observation')
nstar = None
for n in range(10, 10 ** 7):
    if n * cA > math.log(n):
        nstar = n
        break
show('n where n c = ln n', nstar, 0, thousands=True, near='\\ln n')

# ---------------------------------------------------------------- 3. exact two-model probabilities
print('3. exact overfitting probabilities (quadratic true, cubic offered), m = 1')


def thr_aic(n, p1, m):
    return (n - p1) * math.expm1(2 * m / n) / m


def thr_bic(n, p1, m):
    return (n - p1) * math.expm1(m * math.log(n) / n) / m


over_rows = []
for n in (20, 50, 100, 1000, 10000, 100000):
    pa = stats.f.sf(thr_aic(n, 4, 1), 1, n - 4)
    pb = stats.f.sf(thr_bic(n, 4, 1), 1, n - 4)
    over_rows.append((n, thr_aic(n, 4, 1), pa, thr_bic(n, 4, 1), pb))
    print(f'  n={n} thrA={thr_aic(n,4,1):.4f} P_AIC={pa:.4f} thrB={thr_bic(n,4,1):.3f} P_BIC={pb:.5f}')
    near = f'| {n:,} |'
    show(f'thrA n={n}', thr_aic(n, 4, 1), 3, near=near, section='The exact chance of overfitting')
    show(f'PA n={n}', pa, 4, near=near, section='The exact chance of overfitting')
    show(f'thrB n={n}', thr_bic(n, 4, 1), 2, near=near, section='The exact chance of overfitting')
    show(f'PB n={n}', pb, 4, near=near, section='The exact chance of overfitting')
lim1 = stats.chi2.sf(2, 1)
show('chi2_1 > 2', lim1, 4, near='for $m = 1$')
for m in (2, 3):
    show(f'chi2_{m} > {2*m}', stats.chi2.sf(2 * m, m), 4, near=f'\\chi^2_{m}')

print('   underfitting (population quadratic true, line offered), designs of r copies of the ages')
under_rows = []
for r in (1, 4, 16):
    n = r * N
    lam = n * cA
    pa = stats.ncf.cdf(thr_aic(n, 3, 1), 1, n - 3, lam)
    pb = stats.ncf.cdf(thr_bic(n, 3, 1), 1, n - 3, lam)
    under_rows.append((r, n, lam, pa, pb))
    print(f'  r={r} n={n} lambda={lam:.3f} P_AIC(line)={pa:.4f} P_BIC(line)={pb:.4f}')
    near = f'| {n:,} |'
    show(f'lambda r={r}', lam, 2, near=near, section='The exact chance of underfitting')
    show(f'PA under r={r}', pa, 4, near=near, section='The exact chance of underfitting')
    show(f'PB under r={r}', pb, 4, near=near, section='The exact chance of underfitting')

# ---------------------------------------------------------------- 4. random-walk limit
print('4. random-walk limit of AIC over six extra degrees')
M = DMAX_A - 2
rw = np.zeros((len(SEEDS), M + 1))
for s_i, seed in enumerate(SEEDS):
    rng = np.random.default_rng(seed)
    Z2 = rng.standard_normal((200000, M)) ** 2
    W = np.concatenate([np.zeros((200000, 1)), np.cumsum(2 - Z2, axis=1)], axis=1)
    am = np.argmin(W, axis=1)
    rw[s_i] = np.bincount(am, minlength=M + 1) / 200000
rw_med = np.median(rw, axis=0)
print('  ', rw_med.round(4))
mi('rw P(0)', rw[:, 0], 3, near='random walk')
show('rw mean extra', float(np.median(rw @ np.arange(M + 1))), 2, near='superfluous')

# ---------------------------------------------------------------- 5. simulation A
print('5. simulation A: truth in the set (population quadratic)')
NS_A = (100, 400, 1600, 6400, 25600, 102400)
REPS = 200
simA = {n: {'aic': [], 'bic': [], 'aic_over': [], 'bic_under': [], 'aic_under': [], 'bic_over': []} for n in NS_A}
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    for n in NS_A:
        cnt = {'aic': 0, 'bic': 0, 'aic_over': 0, 'bic_under': 0, 'aic_under': 0, 'bic_over': 0}
        for _ in range(REPS):
            idx = rng.integers(0, N, n)
            t = t_pop[idx]
            Xl = leg(t, DMAX_A)
            mu = Xl[:, :3] @ b2
            yy = mu + sigA * rng.standard_normal(n)
            Qs, _ = np.linalg.qr(Xl)
            zz = Qs.T @ yy
            rs = yy @ yy - np.cumsum(zz ** 2)
            ks = np.arange(DMAX_A + 1) + 2
            da = int(np.argmin(n * np.log(rs / n) + 2 * ks))
            db = int(np.argmin(n * np.log(rs / n) + math.log(n) * ks))
            cnt['aic'] += da == 2
            cnt['bic'] += db == 2
            cnt['aic_over'] += da > 2
            cnt['aic_under'] += da < 2
            cnt['bic_under'] += db < 2
            cnt['bic_over'] += db > 2
        for k_ in cnt:
            simA[n][k_].append(Fr(cnt[k_], REPS))
for n in NS_A:
    row = {k_: median_iqr([float(v) for v in simA[n][k_]]) for k_ in simA[n]}
    print(f'  n={n} AIC right {row["aic"][0]:.3f} over {row["aic_over"][0]:.3f} under {row["aic_under"][0]:.3f} | '
          f'BIC right {row["bic"][0]:.3f} under {row["bic_under"][0]:.3f} over {row["bic_over"][0]:.3f}')
    near = f'| {n:,} |'
    for k_ in ('aic', 'aic_over', 'aic_under', 'bic', 'bic_under', 'bic_over'):
        v = sorted(simA[n][k_])
        show(f'A {k_} n={n}', Fr(np.median([float(x) for x in v])).limit_denominator(400), 3, near=near,
             section='Simulation: the truth among the candidates')
# IQR of the headline cells
mi('A aic right n=102400', [float(v) for v in simA[102400]['aic']], 3, section='Simulation: the truth among the candidates')
mi('A bic right n=102400', [float(v) for v in simA[102400]['bic']], 3, section='Simulation: the truth among the candidates')

# ---------------------------------------------------------------- 6. simulation B
print('6. simulation B: truth outside the set (population age means)')
ages = np.unique(age_pop)
assert len(ages) == 63
mean_by_age = {a_: y_pop[age_pop == a_].mean() for a_ in ages}
within = sum(((y_pop[age_pop == a_] - mean_by_age[a_]) ** 2).sum() for a_ in ages)
sigB = math.sqrt(within / (N - len(ages)))
show('sigma B', sigB, 2, near='within-age')
muB_pop = np.array([mean_by_age[a_] for a_ in age_pop])
NS_B = (100, 400, 1600, 6400, 25600)
simB = {n: {'aic_deg': [], 'bic_deg': [], 'aic_ratio': [], 'bic_ratio': [], 'best_deg': []} for n in NS_B}
for seed in SEEDS:
    rng = np.random.default_rng(1000 + seed)
    for n in NS_B:
        da_l, db_l, ra_l, rb_l, best_l = [], [], [], [], []
        for _ in range(REPS):
            idx = rng.integers(0, N, n)
            t = t_pop[idx]
            mu = muB_pop[idx]
            eps = sigB * rng.standard_normal(n)
            yy = mu + eps
            Qs, _ = np.linalg.qr(leg(t, DMAX_B))
            zz, zm, ze = Qs.T @ yy, Qs.T @ mu, Qs.T @ eps
            rs = yy @ yy - np.cumsum(zz ** 2)
            loss = (mu @ mu - np.cumsum(zm ** 2) + np.cumsum(ze ** 2)) / n
            ks = np.arange(DMAX_B + 1) + 2
            da = int(np.argmin(n * np.log(rs / n) + 2 * ks))
            db = int(np.argmin(n * np.log(rs / n) + math.log(n) * ks))
            da_l.append(da); db_l.append(db)
            ra_l.append(loss[da] / loss.min()); rb_l.append(loss[db] / loss.min())
            best_l.append(int(np.argmin(loss)))
        simB[n]['aic_deg'].append(np.median(da_l))
        simB[n]['bic_deg'].append(np.median(db_l))
        simB[n]['best_deg'].append(np.median(best_l))
        simB[n]['aic_ratio'].append(math.fsum(ra_l) / REPS)
        simB[n]['bic_ratio'].append(math.fsum(rb_l) / REPS)
for n in NS_B:
    r = {k_: median_iqr(simB[n][k_]) for k_ in simB[n]}
    print(f'  n={n} best deg {r["best_deg"][0]} AIC deg {r["aic_deg"][0]} BIC deg {r["bic_deg"][0]} | '
          f'AIC ratio {r["aic_ratio"][0]:.3f} ({r["aic_ratio"][1]:.3f}-{r["aic_ratio"][2]:.3f}) '
          f'BIC ratio {r["bic_ratio"][0]:.3f} ({r["bic_ratio"][1]:.3f}-{r["bic_ratio"][2]:.3f})')
    near = f'| {n:,} |'
    sec = 'Simulation: the truth outside the candidates'
    for k_, pl in (('best_deg', 1), ('aic_deg', 1), ('bic_deg', 1)):
        show(f'B {k_} n={n}', r[k_][0], pl, near=near, section=sec)
    for k_ in ('aic_ratio', 'bic_ratio'):
        show(f'B {k_} n={n}', r[k_][0], 3, near=near, section=sec)
        show(f'B {k_} q1 n={n}', r[k_][1], 3, near=near, section=sec)
        show(f'B {k_} q3 n={n}', r[k_][2], 3, near=near, section=sec)

# ---------------------------------------------------------------- 7. worked problems
print('7. worked problems')
sec = 'Worked problems'
# Problem 1: exact AIC overfitting for n = 30, a line true and a quadratic offered (p1 = 3, m = 1)
thr = thr_aic(30, 3, 1)
show('wp1 thr', thr, 4, section=sec)
show('wp1 P', stats.f.sf(thr, 1, 27), 4, section=sec)
thrb = thr_bic(30, 3, 1)
show('wp1 thrB', thrb, 4, section=sec)
show('wp1 PB', stats.f.sf(thrb, 1, 27), 4, section=sec)
show('wp1 e^{1/15}', math.exp(1 / 15), 6, section=sec)
show('wp1 30^{1/30}', 30 ** (1 / 30), 6, section=sec)
# Problem 2: Laplace by hand for x = 3 of n = 10, uniform prior
n, x = 10, 3
show('wp2 exact m', math.exp(special.betaln(x + 1, n - x + 1)), 7, section=sec)
show('wp2 1/(11*120)', Fr(1, 11 * 120), 7, section=sec)
lapm = (0.3 ** 3) * (0.7 ** 7) * math.sqrt(2 * math.pi * 0.21 / 10)
show('wp2 laplace m', lapm, 7, section=sec)
show('wp2 p^3 q^7', 0.3 ** 3 * 0.7 ** 7, 7, section=sec)
show('wp2 sqrt', math.sqrt(2 * math.pi * 0.21 / 10), 5, section=sec)
show('wp2 ratio', math.exp(special.betaln(x + 1, n - x + 1)) / lapm, 4, section=sec)
show('wp2 1 + coef/n', 1 + coef / 10, 4, section=sec)
# Problem 3: BIC threshold in |t| for one extra coefficient at n = 442 (diabetes size) and 5,176
for n in (442, 5176):
    thr = thr_bic(n, 7, 1)          # p1 = 7 is illustrative: the threshold barely depends on p1
    show(f'wp3 sqrt thr n={n}', math.sqrt(thr), 3, section=sec)
    show(f'wp3 sqrt ln n n={n}', math.sqrt(math.log(n)), 3, section=sec)
show('wp3 P(|Z|>sqrt ln 5176)', 2 * stats.norm.sf(math.sqrt(math.log(5176))), 4, section=sec)
show('wp3 P(|Z|>sqrt ln 442)', 2 * stats.norm.sf(math.sqrt(math.log(442))), 4, section=sec)
# data for tools/figures/bayesian-information-criterion.py: chance of choosing the line over the quadratic
# against n, noncentrality cA * n (a design whose ages follow the population's)
import json  # noqa: E402
grid = np.unique(np.round(np.logspace(2, 5.3, 60)).astype(int))
curve = {'n': [int(v) for v in grid], 'aic': [], 'bic': [], 'N': N}
for nn in grid:
    lam = nn * cA
    curve['aic'].append(round(float(stats.ncf.cdf(thr_aic(nn, 3, 1), 1, nn - 3, lam)), 5))
    curve['bic'].append(round(float(stats.ncf.cdf(thr_bic(nn, 3, 1), 1, nn - 3, lam)), 5))
(HERE / 'data').mkdir(exist_ok=True)
with open(HERE / 'data' / 'bayesian-information-criterion.json', 'w', encoding='utf-8') as fh:
    json.dump(curve, fh)
page.done()
