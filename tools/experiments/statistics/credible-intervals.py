"""Numbers for the library article credible-intervals (Credible Intervals and How They Differ from
Confidence Intervals).

Needs the system Python (pandas for the NHANES loader, SciPy). Reuses the interval functions and the
exact coverage calculation of tools/experiments/applied-statistics/proportions.py (the course page
confidence-intervals-for-a-proportion), and adds the Jeffreys interval (Brown, Cai and DasGupta 2001,
eqs. 6-8: equal-tailed Beta(x + 1/2, n - x + 1/2) limits, L(0) = 0, U(n) = 1), their modified
version (section 4.1.2) and the HPD interval of the same posterior.

1. Equal-tailed and HPD intervals for 10 of 40; the HPD interval on the log odds scale.
2. Theorem 3 checked by quadrature (uniform and Jeffreys priors, n = 5 and 40) and by simulation:
   30 seeds (1..30) x 100,000 draws of p ~ Beta(1/2, 1/2), x ~ Binomial(40, p).
3. Exact coverage at p = 389/1696 for n = 10..200 and over 2,000 values of p at n = 40, for the
   course's four intervals and the three Jeffreys variants; Jeffreys inside Clopper-Pearson for
   n = 1..200.
4. Sampling 40 without replacement from the 1,696 young adults: 30 seeds (0..29) x 10,000.
5. The flat-prior t interval for the sleep data; worked problems 1 to 4.
Writes data/credible-intervals.json for tools/figures/credible-intervals.py.
Every shown number is asserted against the page (pagecheck.Page). Runs in about six minutes.

Run: python tools/experiments/statistics/credible-intervals.py
"""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import proportions as pr  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('credible-intervals')
show, text = page.show, page.text
P = 389 / 1696
CONF = 0.95


def jeffreys(n, modified=False, pure=False):
    """Limits for x = 0..n of the 95% Jeffreys interval."""
    x = np.arange(n + 1)
    lo = stats.beta.ppf(0.025, x + 0.5, n - x + 0.5)
    hi = stats.beta.ppf(0.975, x + 0.5, n - x + 0.5)
    if not pure:
        lo = np.where(x == 0, 0.0, lo)
        hi = np.where(x == n, 1.0, hi)
    if modified:
        pl = 1 - 0.025 ** (1 / n)
        hi = np.where(x == 0, pl, hi)
        lo = np.where(x == n, 1 - pl, lo)
        lo = np.where(x == 1, 0.0, lo)
        hi = np.where(x == n - 1, 1.0, hi)
    return lo, hi


def hpd_beta(A, B, conf=CONF):
    """Shortest interval of probability conf for Beta(A, B); for a monotone density it touches 0 or 1."""
    if A <= 1 <= B:
        return 0.0, float(stats.beta.ppf(conf, A, B))
    if B <= 1 <= A:
        return float(stats.beta.ppf(1 - conf, A, B)), 1.0

    def width(q):
        return stats.beta.ppf(q + conf, A, B) - stats.beta.ppf(q, A, B)
    r = optimize.minimize_scalar(width, bounds=(1e-12, 1 - conf - 1e-12), method='bounded',
                                 options={'xatol': 1e-14})
    return float(stats.beta.ppf(r.x, A, B)), float(stats.beta.ppf(r.x + conf, A, B))


HPD = {}


def jeffreys_hpd(n):
    if n not in HPD:
        lim = [hpd_beta(x + 0.5, n - x + 0.5) for x in range(n + 1)]
        HPD[n] = (np.array([a for a, _ in lim]), np.array([b for _, b in lim]))
    return HPD[n]


METHODS = {
    'Wald': lambda n: pr.limits('Wald', n),
    'Wilson': lambda n: pr.limits('Wilson', n),
    'Agresti–Coull': lambda n: pr.limits('Agresti-Coull', n),
    'Clopper–Pearson': lambda n: pr.limits('Clopper-Pearson', n),
    'Jeffreys': lambda n: jeffreys(n),
    'Jeffreys, modified': lambda n: jeffreys(n, modified=True),
    'Jeffreys, HPD': jeffreys_hpd,
}

# ---- 1. the two intervals for 10 of 40 -----------------------------------------------------------
print('== 1. intervals')
x, n = 10, 40
et = stats.beta.ppf([0.025, 0.975], 10.5, 30.5)
h = hpd_beta(10.5, 30.5)
sec = 'Two ways to choose a credible interval'
show('ET lo', et[0], 4, section=sec)
show('ET hi', et[1], 4, section=sec)
show('ET width', et[1] - et[0], 4, section=sec)
show('HPD lo', h[0], 4, section=sec)
show('HPD hi', h[1], 4, section=sec)
show('HPD width', h[1] - h[0], 4, section=sec)
dens = stats.beta.pdf(h, 10.5, 30.5)
assert abs(dens[0] - dens[1]) < 1e-5
show('HPD density', dens[0], 3, section=sec)
# Theorem 1 numerically: any interval of probability 0.95 is at least as long
for q in np.linspace(0.0005, 0.0495, 50):
    lo_, hi_ = stats.beta.ppf([q, q + 0.95], 10.5, 30.5)
    assert hi_ - lo_ >= h[1] - h[0] - 1e-10
# log odds HPD
a, b = 10.5, 30.5
lnB = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
phi = np.linspace(-6, 3, 900001)
dphi = np.exp(a * phi - (a + b) * np.log1p(np.exp(phi)) - lnB)
assert abs(np.trapezoid(dphi, phi) - 1) < 1e-9


def mass_above(k):
    return np.trapezoid(np.where(dphi >= k, dphi, 0.0), phi)


k = optimize.brentq(lambda k: mass_above(k) - 0.95, 1e-6, dphi.max() * 0.999, xtol=1e-12)
sel = phi[dphi >= k]
show('phi lo', sel.min(), 4, section=sec)
show('phi hi', sel.max(), 4, section=sec)
expit = lambda v: 1 / (1 + math.exp(-v))  # noqa: E731
show('phi lo -> p', expit(sel.min()), 4, section=sec)
show('phi hi -> p', expit(sel.max()), 4, section=sec)
# equal-tailed maps exactly
assert abs(expit(math.log(et[0] / (1 - et[0]))) - et[0]) < 1e-15

# ---- 2. Theorem 3 ------------------------------------------------------------------------------
print('== 2. Theorem 3')
sec = 'What a credible interval guarantees'
for nn in (5, 40):
    xs = np.arange(nn + 1)
    for (pa, pb) in ((1, 1), (0.5, 0.5)):
        lo = stats.beta.ppf(0.025, xs + pa, nn - xs + pb)
        hi = stats.beta.ppf(0.975, xs + pa, nn - xs + pb)
        br = np.unique(np.r_[0, lo, hi, 1])
        val = math.fsum(integrate.quad(lambda p: pr.coverage(lo, hi, nn, p) * stats.beta.pdf(p, pa, pb),
                                       u, v, limit=200, epsabs=1e-14)[0] for u, v in zip(br[:-1], br[1:]))
        print(f'  n = {nn}, Beta({pa}, {pb}) prior: prior-averaged coverage {val:.13f}')
        assert abs(val - 0.95) < 1e-11
lo40, hi40 = jeffreys(40, pure=True)
overall, cond, ncond = [], [], []
for seed in range(1, 31):
    g = np.random.default_rng(seed)
    p = g.beta(0.5, 0.5, 100_000)
    xs = g.binomial(40, p)
    inside = (lo40[xs] <= p) & (p <= hi40[xs])
    overall.append(sd.share(inside))
    m = xs == 10
    cond.append(sd.share(inside[m]))
    ncond.append(int(m.sum()))
med, q1, q3 = sd.median_iqr(overall)
show('sim median', med, 4, section=sec, near='had median')
show('sim q1', q1, 4, section=sec)
show('sim q3', q3, 4, section=sec)
med, q1, q3 = sd.median_iqr(cond)
show('cond median', med, 4, section=sec, near='median share was')
show('cond q1', q1, 4, section=sec)
show('cond q3', q3, 4, section=sec)
mn = float(np.median(ncond))
print('  draws with x = 10 per run, median', mn)
show('cond n', round(mn, -1), 0, section=sec, near='such draws per run')

# ---- 3. exact coverage ------------------------------------------------------------------------
print('== 3. coverage')
sec = 'The Jeffreys interval for a proportion'
show('pop p', F(389, 1696), 4, section=sec, near='Coverage at')
ns = list(range(10, 201))
covn = {}
for mname, f in METHODS.items():
    c = np.array([pr.coverage(*f(nn), nn, P) for nn in ns])
    covn[mname] = c
    i = int(c.argmin())
    print(f'  {mname}: min {c.min():.4f} at n = {ns[i]}, mean {c.mean():.4f}, share < 0.93 {np.mean(c < 0.93):.3f}')
    row = f'| {mname} | '
    show(mname + ' n min', c.min(), 4, section=sec, near=row)
    text(mname + ' n argmin', f'(at $n = {ns[i]}$)', section=sec, near=row)
    show(mname + ' n mean', c.mean(), 4, section=sec, near=row)
    show(mname + ' n share', 100 * F(int(np.sum(c < 0.93)), len(ns)), 1 if np.any(c < 0.93) else 0,
         section=sec, near=row)
grid = (np.arange(2000) + 0.5) / 2000
mid = (grid >= 0.1) & (grid <= 0.9)
covp, at40 = {}, {}
for mname, f in METHODS.items():
    lo, hi = f(40)
    c = np.array([pr.coverage(lo, hi, 40, p) for p in grid])
    L = np.array([pr.expected_length(lo, hi, 40, p) for p in grid])
    covp[mname] = c
    row = f'| {mname} | '
    print(f'  {mname}: n = 40 mean {c.mean():.4f}, min {c.min():.4f} at p = {grid[c.argmin()]:.4f}, '
          f'share < 0.93 {np.mean(c < 0.93):.3f}, mid min {c[mid].min():.4f}, length {L.mean():.4f}; '
          f'x = 10: ({lo[10]:.4f}, {hi[10]:.4f}); x = 0: ({lo[0]:.4f}, {hi[0]:.4f})')
    for v in (c.mean(), c.min(), c[mid].min(), L.mean()):
        show(mname + ' p', v, 4, section=sec, near=row)
    show(mname + ' p share', 100 * F(int(np.sum(c < 0.93)), len(grid)), 1 if np.any(c < 0.93) else 0,
         section=sec, near=row)
    if mname != 'Jeffreys, modified':     # the first table omits it (same limits as Jeffreys for x = 10)
        show(mname + ' lo10', lo[10], 4, section=sec, near=row)
        show(mname + ' hi10', hi[10], 4, section=sec, near=row)
        show(mname + ' w10', hi[10] - lo[10], 4, section=sec, near=row)
        show(mname + ' cov at P', pr.coverage(lo, hi, 40, P), 4, section=sec, near=row)
        show(mname + ' len at P', pr.expected_length(lo, hi, 40, P), 4, section=sec, near=row)
    at40[mname] = (lo, hi)
cj = covp['Jeffreys']
i = int(cj.argmin())
assert abs(grid[i] - 0.0607) < 0.001 or abs(grid[i] - 0.9393) < 0.001
assert covp['Wilson'][i] > 0.95
lojx0 = at40['Jeffreys'][1][0]
show('Jeffreys U(0)', lojx0, 4, section=sec, near='stops at')
show('HPD U(0)', at40['Jeffreys, HPD'][1][0], 4, section=sec, near='HPD interval is $(0,')
assert at40['Jeffreys, HPD'][0][0] == 0
show('P(X=0) just above', 100 * (1 - lojx0) ** 40, 0, section=sec, near='of samples with no events')
show('P(X=0) at U(0)', (1 - lojx0) ** 40, 3, section='Worked problems')
# containment in Clopper-Pearson, n = 1..200
for nn in range(1, 201):
    jl, jh = jeffreys(nn)
    cl, ch = pr.clopper_pearson(np.arange(nn + 1), nn)
    assert np.all(jl >= cl - 1e-12) and np.all(jh <= ch + 1e-12), nn
# the modified Jeffreys never below 0.93 over n
assert covn['Jeffreys, modified'].min() >= 0.93
json.dump({'p': grid.tolist(), **{k: [round(float(c), 5) for c in covp[k]]
                                  for k in ('Wilson', 'Jeffreys', 'Jeffreys, HPD')}},
          open(HERE / 'data' / 'credible-intervals.json', 'w'), separators=(',', ':'))

# HPD against equal-tailed Jeffreys: shares of the grid lower, higher, equal (figure caption)
dh = covp['Jeffreys, HPD'] - covp['Jeffreys']
lower, higher = np.mean(dh < -1e-12), np.mean(dh > 1e-12)
cap = 'Jeffreys interval for a proportion'
show('HPD lower share %', 100 * lower, 0, section=sec, near='lower at')
show('HPD higher share %', 100 * higher, 0, section=sec, near='higher at')
show('ET mean in caption', covp['Jeffreys'].mean(), 4, section=sec, near='against 0.9503')
# the published Jeffreys interval (limits 0 and 1 at x = 0, n) averaged over its prior, n = 40
jl, jh = jeffreys(40)
assert abs(stats.beta.cdf(jh[0], 0.5, 40.5) - 0.975) < 1e-12        # posterior probability at x = 0
br = np.unique(np.r_[0, jl, jh, 1])
pavg = math.fsum(integrate.quad(lambda p: pr.coverage(jl, jh, 40, p) * stats.beta.pdf(p, 0.5, 0.5), u, v,
                                limit=200, epsabs=1e-14)[0] for u, v in zip(br[:-1], br[1:]))
print('  published Jeffreys interval, Beta(1/2,1/2)-averaged coverage at n = 40:', pavg)
show('published Jeffreys prior average', pavg, 4, section=sec, near='raises that prior average')
# closed form 1 - alpha + (alpha/2)[m(0) + m(n)], m the Beta(1/2,1/2)-binomial prior predictive
m0 = math.exp(special.betaln(0.5, 40.5) - special.betaln(0.5, 0.5))
assert abs(0.95 + 0.025 * 2 * m0 - pavg) < 1e-9
show('m(0)', m0, 4, section=sec, near='m(40) =')
show('closed-form average', 0.95 + 0.05 * m0, 4, section=sec, near='where $m(0)')
show('wilson n mean (bullet)', covn['Wilson'].mean(), 4, section=sec, near="Wilson's 0.9505")
show('modified n mean (bullet)', covn['Jeffreys, modified'].mean(), 4, section=sec, near="modified interval's")

# ---- 4. sampling without replacement -------------------------------------------------------------
print('== 4. sampling')
B = pr.nhanes_bp_status()
young = B[(B.age >= 18) & (B.age <= 39)].htn.to_numpy()
assert len(young) == 1696 and int(young.sum()) == 389
lo, hi = at40['Jeffreys']
hits = []
for seed in range(30):
    g = np.random.default_rng(seed)
    xs = np.array([int(g.choice(young, 40, replace=False).sum()) for _ in range(10_000)])
    hits.append(sd.share((lo[xs] <= P) & (P <= hi[xs])))
med, q1, q3 = sd.median_iqr(hits)
show('wor median', med, 4, section=sec, near='in a median of')
show('wor q1', q1, 4, section=sec)
show('wor q3', q3, 4, section=sec)

# ---- 5. claims, the t interval, worked problems ---------------------------------------------------
print('== 5. claims and problems')
sec = 'What each interval claims'
pu = stats.beta.cdf(et[1], 11, 31) - stats.beta.cdf(et[0], 11, 31)
pi_ = stats.beta.cdf(et[1], 13, 47) - stats.beta.cdf(et[0], 13, 47)
show('uniform prob', pu, 4, section=sec)
show('informative prob', pi_, 4, section=sec)
sl = np.array(sd.sleep_differences(), dtype=float)
se = sl.std(ddof=1) / math.sqrt(10)
tq = stats.t.ppf(0.975, 9)
show('t lo', sl.mean() - tq * se, 3, section=sec)
show('t hi', sl.mean() + tq * se, 3, section=sec)
show('mid min', covp['Jeffreys'][mid].min(), 4, section=sec, near='never below')
show('jeffreys min', covp['Jeffreys'].min(), 4, section=sec, near='ranges from')
show('jeffreys max', covp['Jeffreys'].max(), 4, section=sec, near='ranges from')

sec = 'Worked problems'
q = stats.beta.ppf([0.025, 0.975, 0.95], 0.5, 40.5)
text('P1 lower quantile', '0.0000122', section=sec)
assert round(q[0], 7) == 0.0000122
show('P1 upper', q[1], 4, section=sec)
show('P1 HPD', q[2], 4, section=sec)
assert hpd_beta(0.5, 40.5)[1] == q[2]
show('P1 mod', 1 - 0.025 ** (1 / 40), 4, section=sec)
assert abs((1 - 0.025 ** (1 / 40)) - pr.clopper_pearson(0, 40)[1]) < 1e-12
show('P1 0.95^40', F(95, 100) ** 40, 4, section=sec)
# Problem 2: n = 5
jl, jh = jeffreys(5)
pmf = stats.binom.pmf(np.arange(6), 5, P)
for xx in range(6):
    show(f'P2 pmf {xx}', pmf[xx], 4, section=sec)
    show(f'P2 lo {xx}', jl[xx], 3, section=sec) if 0 < xx else None
    show(f'P2 hi {xx}', jh[xx], 3, section=sec) if xx < 5 else None
inside = (jl <= P) & (P <= jh)
assert list(inside) == [True, True, True, True, False, False]
show('P2 cov', pmf[inside].sum(), 4, section=sec)
wl, wh = pr.limits('Wilson', 5)
assert round(float(wl[3]), 3) == 0.231 and round(pr.coverage(wl, wh, 5, P), 4) == 0.9170
# Problem 3
show('P3 uniform', pu, 4, section=sec)
show('P3 informative', pi_, 4, section=sec)
tails = {name: (stats.beta.cdf(et[0], A_, B_), stats.beta.sf(et[1], A_, B_)) for name, A_, B_ in
         (('uniform', 11, 31), ('informative', 13, 47))}
for name, (t1, t2) in tails.items():
    print(f'  P3 {name}: below {t1:.4f}, above {t2:.4f}')
    show(f'P3 {name} below', t1, 4, section=sec)
    show(f'P3 {name} above', t2, 4, section=sec)
# Problem 4
xs = np.arange(41)
ilo = stats.beta.ppf(0.025, xs + 3, 40 - xs + 17)
ihi = stats.beta.ppf(0.975, xs + 3, 40 - xs + 17)
for pv in (0.15, P, 0.30, 0.40):
    show(f'P4 cov {pv}', pr.coverage(ilo, ihi, 40, pv), 4, section=sec)
ci = np.array([pr.coverage(ilo, ihi, 40, p) for p in grid])
show('P4 uniform avg', ci.mean(), 4, section=sec)
wts = stats.beta.pdf(grid, 3, 17)
show('P4 prior avg', np.sum(ci * wts) / np.sum(wts), 4, section=sec)
good = grid[ci >= 0.95]
bad = grid[ci < 0.05]
print('  P4: coverage >= 0.95 for p in', good.min(), good.max(), '; below 0.05 for p <', bad[bad < 0.5].max(),
      'and p >', bad[bad > 0.5].min())
assert 0.045 < good.min() < 0.055 and 0.245 < good.max() < 0.255
assert np.all((grid[(ci >= 0.95)] >= good.min()) & (grid[(ci >= 0.95)] <= good.max()))
assert ci[grid > 0.72].max() < 0.07
text('P4 bound above 0.72', 'below 0.07', section=sec)
assert np.all(ci[grid > ihi[40]] == 0)
show('P4 hi at x=40', ihi[40], 4, section=sec)
show('P4 lo at x=0', ilo[0], 4, section=sec)
assert np.all(ci[grid < ilo[0]] == 0)
br = np.unique(np.r_[0, ilo, ihi, 1])
val = math.fsum(integrate.quad(lambda p: pr.coverage(ilo, ihi, 40, p) * stats.beta.pdf(p, 3, 17), u, v,
                               limit=200, epsabs=1e-14)[0] for u, v in zip(br[:-1], br[1:]))
assert abs(val - 0.95) < 1e-10

sec = 'Summary'
show('S mean J', covp['Jeffreys'].mean(), 4, section=sec)
show('S mean W', covp['Wilson'].mean(), 4, section=sec)
show('S HPD', covp['Jeffreys, HPD'].mean(), 4, section=sec)
page.done()
