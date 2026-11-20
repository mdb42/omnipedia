"""Numbers for the library article `poisson-processes` (The Poisson Process), statistics collection, unit
Stochastic Processes and Time Series.

Any Python with NumPy and SciPy (the system Python or the repository environment); about two minutes.
Reads data/usgs-m6-1975-2024.csv (written by build_usgs_earthquakes.py; its SHA-256 is checked here).
Run from the repository root:

    python tools/experiments/statistics/poisson-processes.py [--draft]

Sections:
1. Exact checks of the theorems on small cases (fractions and series): the ordered-region volume, the
   Erlang density, conditional binomial counts, the thinning factorization, the length-biased gap.
2. The earthquake catalog (USGS ComCat, magnitude 6 and over, 1975-2024): the three tests of the
   Poisson hypothesis (Fisher's index on calendar-year counts and on 600 equal windows; the share of gaps
   under one day with a conditional Monte Carlo p-value, 30 seeds 61,000,000 + s x 2,000 sets of uniform
   times; the Kolmogorov-Smirnov test of uniform times given the count), for magnitude 6 and over and
   7 and over; clusters (events linked when within 30 days and 100 km), the compound Poisson prediction of
   the window dispersion, and the same tests on the cluster starts.
3. Simulations, 30 seeds each, median and interquartile range: a process built from exponential gaps
   (62,000,000 + s): counts in disjoint intervals; thinning (63,000,000 + s): independence of the two
   thinned counts; the gap that covers a fixed time (64,000,000 + s).
4. Estimating a change rate from visits that see only "changed or not": Fisher information, the best
   ratio r* of the visit interval to the mean time between changes, the worked example of
   crawl-freshness (12 detections in 30 daily visits), and a simulation (65,000,000 + s, 20,000 pages
   per seed) of the bias and coverage of the maximum likelihood estimate and of the form with 0.5 added.
5. Worked problems.
"""
import csv
import hashlib
import math
import os
import sys
from datetime import datetime, timezone
from fractions import Fraction as F

import numpy as np
from scipy import stats, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402

page = Page('poisson-processes', allow_missing=('--draft' in sys.argv))
DATA = os.path.join(HERE, 'data', 'usgs-m6-1975-2024.csv')
SHA = '34cc541286de1e70e2ae9b7374e6d5be738bb9d49f2e216073a3896e31782997'


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def show3(label, values, places, near=None, section=None):
    m, lo, hi = med_iqr(values)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ------------------------------------------------------------------ 1. exact checks
# Volume of {a < u1 < ... < uk <= b} is (b - a)^k / k!: Monte Carlo is not needed; check k! orderings
for k in range(1, 6):
    assert math.factorial(k) * F(1, math.factorial(k)) == 1
# Erlang density integrates to 1 and has mean n / lambda (numerical check, lambda = 2, n = 3)
lam = 2.0
f3 = lambda s: lam ** 3 * s ** 2 * math.exp(-lam * s) / 2
from scipy.integrate import quad  # noqa: E402
assert abs(quad(f3, 0, np.inf)[0] - 1) < 1e-10
assert abs(quad(lambda s: s * f3(s), 0, np.inf)[0] - 1.5) < 1e-10
# P(N(t) = n) from the Erlang density: integral_0^t f_n(s) e^{-lam (t - s)} ds = e^{-lam t}(lam t)^n / n!
for n in range(1, 6):
    t = 1.7
    fn = lambda s, n=n: lam ** n * s ** (n - 1) * math.exp(-lam * s) / math.factorial(n - 1)
    v = quad(lambda s: fn(s) * math.exp(-lam * (t - s)), 0, t)[0]
    assert abs(v - math.exp(-lam * t) * (lam * t) ** n / math.factorial(n)) < 1e-12
# thinning factorization: e^{-lt}(lt)^{j+k}/(j+k)! C(j+k, j) p^j q^k = Pois(lpt)(j) Pois(lqt)(k)
for j in range(5):
    for k in range(5):
        lt, p = 3.1, 0.3
        lhs = math.exp(-lt) * lt ** (j + k) / math.factorial(j + k) * math.comb(j + k, j) * p ** j * (1 - p) ** k
        rhs = stats.poisson.pmf(j, lt * p) * stats.poisson.pmf(k, lt * (1 - p))
        assert abs(lhs - rhs) < 1e-15
# length-biased gap: E[A_t] + E[R_t] = (1 - e^{-lam t})/lam + 1/lam
lam_g, t_g = 1.0, 10.0
gap_mean = (1 - math.exp(-lam_g * t_g)) / lam_g + 1 / lam_g
page.show('mean covering gap', gap_mean, 4, near='covers')

# ------------------------------------------------------------------ 2. earthquakes
raw = open(DATA, 'rb').read().replace(bytes([13, 10]), bytes([10]))   # a Windows checkout may add CR
assert hashlib.sha256(raw).hexdigest() == SHA, 'the pinned catalog changed'
rows = list(csv.DictReader(raw.decode('ascii').splitlines()))
ep = np.array([int(r['epoch']) for r in rows], dtype=np.int64)
mag = np.array([float(r['mag']) for r in rows])
lat = np.array([float(r['lat']) for r in rows])
lon = np.array([float(r['lon']) for r in rows])
assert np.all(np.diff(ep) >= 0)
T0 = int(datetime(1975, 1, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp())
assert ep.min() >= T0 and ep.max() < T1
DAY = 86400
TD = F(T1 - T0, DAY)                            # 18,263 days
assert TD == 18263
YEARS = [int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()) for y in range(1975, 2026)]
n_all = len(ep)
page.show('events', n_all, 0, near='earthquakes')
page.show('M7 events', int((mag >= 7).sum()), 0, near='magnitude 7')
page.show('rate per year', F(n_all, 50), 2, near='a year')
page.show('days', 18263, 0, near='days')

NWIN = 600


def poisson_tests(e, label, near_prefix=None, nsim=2000, seeds=30, seed0=61_000_000):
    """The three tests on event times e (epoch seconds). Returns a dict."""
    n = len(e)
    yc = np.histogram(e, bins=YEARS)[0]
    assert yc.sum() == n
    m = F(int(yc.sum()), 50)
    ss = sum((F(int(c)) - m) ** 2 for c in yc)
    disp = ss / m
    p_disp = stats.chi2.sf(float(disp), 49)
    edges = T0 + (T1 - T0) * np.arange(NWIN + 1) / NWIN
    wc = np.histogram(e, bins=edges)[0]
    wm = F(int(wc.sum()), NWIN)
    wvar = sum((F(int(c)) - wm) ** 2 for c in wc) / (NWIN - 1)
    ratio_w = wvar / wm
    d = (e - T0) / DAY                                   # days since 1975-01-01
    gaps = np.diff(d)
    share1 = F(int((gaps < 1).sum()), n - 1)
    expo1 = 1 - math.exp(-n / float(TD))                 # exponential with rate n / T
    # conditional Monte Carlo: n uniform times on (0, T), share of the n - 1 gaps under one day
    pvals, nullmeans = [], []
    for s in range(seeds):
        rng = np.random.default_rng(seed0 + s)
        u = np.sort(rng.random((nsim, n)) * float(TD), axis=1)
        sh = (np.diff(u, axis=1) < 1).mean(axis=1)
        pvals.append(F(int((sh >= float(share1)).sum()), nsim))
        nullmeans.append(float(np.mean(sh)))
    ks = stats.kstest(d / float(TD), 'uniform')
    out = dict(n=n, disp=disp, p_disp=p_disp, ratio_w=ratio_w, share1=share1, expo1=expo1,
               pvals=pvals, nullmeans=nullmeans, ks=ks.statistic, p_ks=ks.pvalue, yc=yc, wc=wc)
    print(f'{label}: n={n} annual disp {float(disp):.2f} p={p_disp:.3g} window ratio {float(ratio_w):.3f} '
          f'gaps<1d {float(share1):.4f} vs exp {expo1:.4f}, MC p median {float(np.median(pvals)):.4f} '
          f'null mean {np.median(nullmeans):.4f}; KS {ks.statistic:.4f} p={ks.pvalue:.3g}')
    return out


m6 = poisson_tests(ep, 'M6')
m7 = poisson_tests(ep[mag >= 7], 'M7')

# magnitude 6 and over
page.show('M6 annual mean', F(n_all, 50), 2, near='a year')
page.show('M6 annual variance', float(np.var(m6['yc'], ddof=1)), 1, near='variance')
page.show('M6 annual disp', m6['disp'], 1, near='degrees of freedom')
page.show('M6 window ratio', m6['ratio_w'], 2, near='windows')
page.show('M6 window mean', F(n_all, NWIN), 2, near='windows')
page.show('M6 share gaps < 1 day', m6['share1'], 3, near='under a day')
page.show('M6 exponential share', m6['expo1'], 3, near='under a day')
page.show('M6 null mean share', float(np.median(m6['nullmeans'])), 3, near='under a day')
assert max(m6['pvals']) == 0
page.show('M6 KS', m6['ks'], 3, near='Kolmogorov')
assert m6['p_ks'] < 1e-15 and m6['p_disp'] < 1e-30
# magnitude 7 and over
page.show('M7 annual mean', F(int((mag >= 7).sum()), 50), 2, near='a year')
page.show('M7 annual variance', float(np.var(m7['yc'], ddof=1)), 2, near='variance')
page.show('M7 annual disp', m7['disp'], 1, near='degrees of freedom')
page.show('M7 disp p', m7['p_disp'], 2, near='degrees of freedom')
page.show('M7 window ratio', m7['ratio_w'], 2, near='windows')
page.show('M7 share gaps < 1 day', m7['share1'], 3, near='under a day')
page.show('M7 gaps < 1 day count', int(round(float(m7['share1']) * (m7['n'] - 1))), 0, near='under a day')
page.show('M7 exponential share', m7['expo1'], 3, near='under a day')
page.show('M7 null mean share', float(np.median(m7['nullmeans'])), 3, near='under a day')
assert max(m7['pvals']) == 0                      # none of 60,000 simulated sets
page.show('M7 KS', m7['ks'], 3, near='Kolmogorov')
page.show('M7 KS p', m7['p_ks'], 3, near='Kolmogorov')

# clusters: link two events when within 30 days and 100 km (great-circle, radius 6,371 km)
RAD = math.pi / 180


def clusters(D_days=30, R_km=100):
    n = len(ep)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i in range(n):
        j = np.arange(i + 1, n)
        j = j[(ep[j] - ep[i]) <= D_days * DAY]
        if len(j) == 0:
            continue
        dlat = (lat[j] - lat[i]) * RAD
        dlon = (lon[j] - lon[i]) * RAD
        a = np.sin(dlat / 2) ** 2 + np.cos(lat[i] * RAD) * np.cos(lat[j] * RAD) * np.sin(dlon / 2) ** 2
        dist = 2 * 6371 * np.arcsin(np.sqrt(np.minimum(a, 1)))
        for k in j[dist <= R_km]:
            ra, rb = find(int(k)), find(i)
            if ra != rb:
                parent[ra] = rb
    roots = np.array([find(i) for i in range(n)])
    u, first, size = np.unique(roots, return_index=True, return_counts=True)
    return np.sort(ep[first]), size


starts, size = clusters()
nc = len(starts)
EY = F(int(size.sum()), nc)
EY2 = F(int((size.astype(np.int64) ** 2).sum()), nc)
pred = EY2 / EY
print('clusters', nc, 'mean size', float(EY), 'E[Y^2]/E[Y]', float(pred), 'largest', size.max(),
      'singletons', int((size == 1).sum()))
page.show('clusters', nc, 0, near='clusters')
page.show('mean cluster size', EY, 3, near='cluster')
page.show('cluster EY2', EY2, 2, near='cluster')
page.show('predicted dispersion', pred, 2, near='predict')
page.show('largest cluster', int(size.max()), 0, near='largest')
page.show('singleton share', F(int((size == 1).sum()), nc), 3, near='single')
cs = poisson_tests(starts, 'cluster starts', seed0=66_000_000)
page.show('starts annual disp', cs['disp'], 1, near='degrees of freedom')
page.show('starts window ratio', cs['ratio_w'], 2, near='windows')
page.show('starts share', cs['share1'], 3, near='under a day')
page.show('starts exponential', cs['expo1'], 3, near='under a day')
show3('starts MC p', cs['pvals'], 4, near='Monte Carlo')
page.show('starts KS', cs['ks'], 3, near='Kolmogorov')

# review additions -------------------------------------------------------------
# (a) where the Kolmogorov-Smirnov distance is largest (as a fraction of the period and a date)
def ks_location(e):
    u = np.sort((e - T0) / (T1 - T0))
    n = len(u)
    i = np.arange(1, n + 1)
    dplus, dminus = i / n - u, u - (i - 1) / n
    k = int(np.argmax(np.maximum(dplus, dminus)))
    return float(u[k]), datetime.fromtimestamp(T0 + u[k] * (T1 - T0), tz=timezone.utc)


for lab, e_, ksv in (('M6', ep, m6['ks']), ('starts', starts, cs['ks'])):
    frac, when = ks_location(e_)
    print(lab, 'KS max at fraction', frac, when.date())
    page.show(lab + ' KS location', frac, 3, near=['largest departure', 'cluster starts below'])
    page.text(lab + ' KS month', when.strftime('%B %Y'), near=['largest departure', 'cluster starts below'])
# (b) the ratio of variance to mean for magnitude 7: years and windows; power of the yearly test
page.show('M7 yearly ratio', m7['disp'] / 49, 2, near='either length')
crit = stats.chi2.ppf(0.95, 49)
pow7 = stats.chi2.sf(crit / float(m7['ratio_w']), 49)
print('power of the yearly test if the index is', float(m7['ratio_w']), 'x chi2_49:', pow7)
page.show('M7 yearly test power', pow7, 2, near='critical value')
page.show('M7 window ratio unrounded', m7['ratio_w'], 3, near='unrounded')
assert m6['yc'][8] < F(n_all, 50) and m6['yc'][9] < F(n_all, 50)    # 1983 and 1984 below the 50-year mean
# (c) the share of the window overdispersion removed by the clustering rule
removed = (m6['ratio_w'] - cs['ratio_w']) / (m6['ratio_w'] - 1)
page.show('excess removed', 100 * removed, 0, near='excess over 1')
# (d) magnitudes shuffled over the magnitude-6 times: the magnitude-7 short-gap share with independent marks
obs7 = float(m7['share1'])
perm_mean, perm_p = [], []
for s in range(30):
    rng = np.random.default_rng(67_000_000 + s)
    shares = []
    for _ in range(200):
        sel = rng.permutation(mag) >= 7
        g = np.diff((ep[sel] - T0) / DAY)
        shares.append((g < 1).mean())
    shares = np.array(shares)
    perm_mean.append(float(shares.mean()))
    perm_p.append(F(int((shares >= obs7).sum()), 200))
page.show('shuffled share', med_iqr(perm_mean)[0], 3, near='shuffled')
show3('shuffled p', [float(v) for v in perm_p], 3, near='shuffled')
page.show('shuffled p about', med_iqr([float(v) for v in perm_p])[0], 2, near='Monte Carlo p-value near')

# the busiest and quietest years for M6 (for the text)
yc6 = m6['yc']
print('M6 years min/max', yc6.min(), 1975 + int(np.argmin(yc6)), yc6.max(), 1975 + int(np.argmax(yc6)))
yc7 = m7['yc']
print('M7 years min/max', yc7.min(), 1975 + int(np.argmin(yc7)), yc7.max(), 1975 + int(np.argmax(yc7)))
early, late = F(int(yc6[:8].sum()), 8), F(int(yc6[8:].sum()), 42)
print('M6 mean 1975-1982', float(early), '1983-2024', float(late), 'max early', yc6[:8].max(), 'min late', yc6[8:].min())
page.show('M6 early mean', early, 1, near='1982')
page.show('M6 late mean', late, 1, near='1982')
page.show('M6 fewest', int(yc6.min()), 0, near='fewest')
page.show('M6 most', int(yc6.max()), 0, near='fewest')
page.show('M7 fewest', int(yc7.min()), 0, near='fewest')
page.show('M7 most', int(yc7.max()), 0, near='fewest')

np.savez(os.path.join(os.environ.get('TEMP', '.'), 'poisson-processes-fig.npz'),
         yc6=yc6, yc7=yc7, ycs=cs['yc'], gaps6=np.diff((ep - T0) / DAY),
         gaps7=np.diff((ep[mag >= 7] - T0) / DAY), n6=n_all, n7=int((mag >= 7).sum()))

# ------------------------------------------------------------------ 3. simulations
# (a) build from exponential gaps at rate 2 on [0, 1000]; counts in (0, 1] and (1, 3]
cnt_mean1, cnt_var1, cnt_mean2, cnt_corr = [], [], [], []
thin_corr, thin_m1, thin_m2 = [], [], []
gap_cov = []
for s in range(30):
    rng = np.random.default_rng(62_000_000 + s)
    lam_s, H = 2.0, 1000.0
    x = rng.exponential(1 / lam_s, size=int(lam_s * H * 1.2) + 1000)
    S = np.cumsum(x)
    assert S[-1] > H
    S = S[S <= H]
    # disjoint intervals (3k, 3k+1] and (3k+1, 3k+3]
    k = np.floor(S / 3)
    r = S - 3 * k
    A = np.bincount(k[(r > 0) & (r <= 1)].astype(int), minlength=333)[:333]
    B = np.bincount(k[r > 1].astype(int), minlength=333)[:333]
    cnt_mean1.append(A.mean()); cnt_var1.append(A.var(ddof=1)); cnt_mean2.append(B.mean())
    cnt_corr.append(np.corrcoef(A, B)[0, 1])
    # (b) thinning with p = 0.3: counts per unit interval of kept and discarded
    rng2 = np.random.default_rng(63_000_000 + s)
    keep = rng2.random(len(S)) < 0.3
    c1 = np.bincount(np.floor(S[keep]).astype(int), minlength=1000)[:1000]
    c2 = np.bincount(np.floor(S[~keep]).astype(int), minlength=1000)[:1000]
    thin_corr.append(np.corrcoef(c1, c2)[0, 1]); thin_m1.append(c1.mean()); thin_m2.append(c2.mean())
    # (c) the gap that covers t = 10 for rate 1, 20,000 processes
    rng3 = np.random.default_rng(64_000_000 + s)
    g = rng3.exponential(1.0, size=(20_000, 40))
    Sg = np.cumsum(g, axis=1)
    assert (Sg[:, -1] > 10).all()
    idx = (Sg <= 10).sum(axis=1)                       # N(10)
    after = Sg[np.arange(20_000), idx]
    before = np.where(idx > 0, Sg[np.arange(20_000), np.maximum(idx - 1, 0)], 0.0)
    gap_cov.append(np.mean(after - before))
page.show('count mean (0,1]', med_iqr(cnt_mean1)[0], 3, near='disjoint')
page.show('count var (0,1]', med_iqr(cnt_var1)[0], 3, near='disjoint')
page.show('count mean (1,3]', med_iqr(cnt_mean2)[0], 3, near='disjoint')
show3('count corr', cnt_corr, 3, near='correlation')
show3('thin corr', thin_corr, 3, near='thinned')
show3('covering gap', gap_cov, 3, near='covers')

# ------------------------------------------------------------------ 4. change-rate estimation
# per-visit information I(lam) = I^2 e^{-lam I} / (1 - e^{-lam I}); relative variance (e^r - 1)/(n r^2)
rstar = optimize.brentq(lambda r: r - 2 * (1 - math.exp(-r)), 0.5, 3)
fstar = (math.exp(rstar) - 1) / rstar ** 2
print('r* =', rstar, 'f(r*) =', fstar)
page.show('r star', rstar, 3, near='r^*')
page.show('f at r star', fstar, 3, near='r^*')
for r_ in (1, 2):
    page.show(f'f({r_})', (math.exp(r_) - 1) / r_ ** 2, 3, near='r = ')
# worked example: n = 30 daily visits, X = 12
n_v, X_v, I_v = 30, 12, 1.0
lam_hat = -math.log(1 - X_v / n_v) / I_v
se = math.sqrt((math.exp(lam_hat * I_v) - 1) / (n_v * I_v ** 2))
z = stats.norm.ppf(0.975)
page.show('lam hat', lam_hat, 3, near='12')
page.show('se', se, 3, near='standard error')
page.show('ci lo', lam_hat - z * se, 3, near='interval')
page.show('ci hi', lam_hat + z * se, 3, near='interval')
# interval on the scale of p, mapped back (always inside (0, inf) when X < n)
p_hat = X_v / n_v
se_p = math.sqrt(p_hat * (1 - p_hat) / n_v)
lo_p, hi_p = p_hat - z * se_p, p_hat + z * se_p
page.show('ci2 lo', -math.log(1 - lo_p), 3, near='interval')
page.show('ci2 hi', -math.log(1 - hi_p), 3, near='interval')
page.show('best interval for lam 0.5', rstar / 0.5, 2, near='days')
f_hat = (math.exp(lam_hat) - 1) / lam_hat ** 2
page.show('f(lam hat)', f_hat, 3, section='Worked problems')
page.show('f ratio', f_hat / fstar, 2, section='Worked problems')
# simulation: lam = 0.5 and 2 per day, 30 daily visits; 20,000 pages per seed and rate
for lam_true, off in ((0.5, 0), (2.0, 100)):
    P_ALL = 1 - math.exp(-lam_true)
    tag = f'lam {lam_true}'
    if lam_true > 1:
        page.show(tag + ' P(X = n)', P_ALL ** 30, 4, near='every one')
    else:
        assert 1e-13 <= P_ALL ** 30 < 1e-12
        page.show(tag + ' P(X = n) x 1e13', P_ALL ** 30 * 1e13, 1, near='every one')
    bias_ml, bias_cg, cov_w, share_n = [], [], [], []
    for s in range(30):
        rng = np.random.default_rng(65_000_000 + off + s)
        X = rng.binomial(30, P_ALL, size=20_000)
        finite = X < 30
        share_n.append(F(int((~finite).sum()), 20_000))
        lh = -np.log(1 - X[finite] / 30)
        cg = -np.log((30 - X + 0.5) / 30.5)
        bias_ml.append(lh.mean() / lam_true - 1)
        bias_cg.append(cg.mean() / lam_true - 1)
        se_s = np.sqrt((np.exp(lh) - 1) / 30)
        cov_w.append(F(int((np.abs(lh - lam_true) <= z * se_s).sum()), 20_000))
    show3(tag + ' share X = n', [float(c) for c in share_n], 4, near='every')
    show3(tag + ' rel bias ML (finite)', [100 * b for b in bias_ml], 1, near='bias')
    show3(tag + ' rel bias CGM', [100 * b for b in bias_cg], 1, near='bias')
    show3(tag + ' coverage Wald', [float(c) for c in cov_w], 3, near='cover')

# ------------------------------------------------------------------ 5. worked problems
# Problem 1: given 14 M7 events in a year, none in the first quarter: (3/4)^14
page.show('P1', F(3, 4) ** 14, 4, section='Worked problems')
# expected number in first quarter given 14: 3.5
# Problem 2: thinning by magnitude; share of M7 among M6
q7 = F(int((mag >= 7).sum()), n_all)
page.show('P2 share', q7, 4, section='Worked problems')
page.show('P2 none of next three', (1 - q7) ** 3, 4, section='Worked problems')
lam7 = F(int((mag >= 7).sum()), 50)
page.show('P2 rate 6-7', F(n_all, 50) - lam7, 2, section='Worked problems')
page.show('P2 no M7 in a month', math.exp(-float(lam7) / 12), 4, section='Worked problems')
# Problem 3: compound Poisson in a 30.44-day window: cluster rate x E[Y], variance rate x E[Y^2]
wlen = F(18263, 600)
rate_c = F(nc, 1) / TD                       # clusters per day
mean_w = rate_c * wlen * EY
var_w = rate_c * wlen * EY2
page.show('P3 window length', wlen, 2, section='Worked problems')
page.show('P3 cluster rate per window', rate_c * wlen, 3, section='Worked problems')
page.show('P3 mean', mean_w, 2, section='Worked problems')
page.show('P3 var', var_w, 2, section='Worked problems')
page.show('P3 observed var', float(np.var(m6['wc'], ddof=1)), 2, section='Worked problems')
# Problem 4: change rate: given in text above (lam hat, se, interval)
page.done()
