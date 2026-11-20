"""Numbers for the library article `log-rank-test` (The Log-Rank Test), statistics collection, unit Survival
Analysis.

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About three minutes (Python 3.13).
Run from the repository root:

    python tools/experiments/statistics/log-rank-test.py [--draft]

Data
- Freireich et al. (1963) 6-MP and placebo remission times (as kaplan-meier-estimator.py).
- NHANES 1999-2000 adults with linked mortality follow-up, baseline diagnosed diabetes and smoking: the
  unit's cohort survcovars.nhanes_1999_cohort() (4,114 adults aged 20-84, 1,240 deaths).

Sections
1. The 6-MP trial: the table at each event time, observed and expected, the hypergeometric variance, the
   statistic; the weighted versions (Gehan, Peto-Peto, Fleming-Harrington (0, 1)); Gehan's pairwise
   scores against the weighted log-rank with weight n_j (identity, exact); the Cox partial-likelihood score
   and Breslow information at beta = 0 (coxcore) against O - E and the variance.
2. The hypergeometric mean and variance on a small table, exactly.
3. The martingale property in a discrete-time model (exact): E[O - E] = 0 and Var(O - E) = E[V], by
   enumeration of every outcome for a small two-group cohort.
4. NHANES 1999-2000: diabetes and current smoking against never smoking, crude and stratified by age group,
   plain and weighted.
5. Simulations (30 seeds, 1,000 data sets of 100 + 100 each; seeds 83,000,000 + s): rejection rates at the
   two-sided 5% level for the log-rank, Gehan, Peto-Peto and Fleming-Harrington (0, 1) tests under no
   difference, proportional hazards (ratio 0.6), an early difference, a late difference and crossing
   hazards; uniform censoring on (0, 3).
   Writes data/log-rank-test.json (the scenario hazards and median rejection rates, for the figure).
6. Sample size (30 seeds 84,000,000 + s, 1,000 trials each): event-driven trials stopped at the number of
   events from Schoenfeld's and Freedman's formulas, hazard ratios 0.6 and 0.75; power of the log-rank test.
7. Worked problems.
"""
import itertools
import math
import os
import sys
from fractions import Fraction as Fr

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
from survtools import Z975, logrank, risk_table  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('log-rank-test', allow_missing=DRAFT)
show, text = page.show, page.text

MP = [(6, 1), (6, 1), (6, 1), (6, 0), (7, 1), (9, 0), (10, 1), (10, 0), (11, 0), (13, 1), (16, 1), (17, 0),
      (19, 0), (20, 0), (22, 1), (23, 1), (25, 0), (32, 0), (32, 0), (34, 0), (35, 0)]
PLACEBO = [1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23]


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def show3(label, values, places, near=None, section=None):
    m, lo, hi = med_iqr(values)
    show(label + ' median', m, places, near=near, section=section)
    show(label + ' q1', lo, places, near=near, section=section)
    show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ------------------------------------------------------------------ 1. the 6-MP trial
print('1. 6-MP')
y = np.array([t for t, _ in MP] + PLACEBO, float)
e = np.array([d for _, d in MP] + [1] * 21)
g = np.array([1] * 21 + [0] * 21)          # group 1 = 6-MP
data = list(zip(y.tolist(), e.tolist(), g.tolist()))
times = sorted({t for t, d, _ in data if d})
rows = []
for t in times:
    n = sum(1 for yy, _, _ in data if yy >= t)
    n1 = sum(1 for yy, _, gg in data if yy >= t and gg == 1)
    d = sum(1 for yy, dd, _ in data if yy == t and dd)
    d1 = sum(1 for yy, dd, gg in data if yy == t and dd and gg == 1)
    E = Fr(n1 * d, n)
    V = Fr(n1 * (n - n1) * d * (n - d), n * n * (n - 1)) if n > 1 else Fr(0)
    rows.append(dict(t=int(t), n=n, n1=n1, d=d, d1=d1, E=E, V=V))
O1 = sum(r['d1'] for r in rows)
E1 = sum((r['E'] for r in rows), Fr(0))
V1 = sum((r['V'] for r in rows), Fr(0))
sec1 = 'The 6-MP trial, table by table'
from pagecheck import fmt  # noqa: E402
for r in rows:
    text(f"row {r['t']}", f"| {r['t']} | {r['n1']} | {r['n'] - r['n1']} | {r['d1']} | {r['d'] - r['d1']} | "
         f"{fmt(r['E'], 3)} | {fmt(r['V'], 3)} |", section=sec1)
text('n distinct event times', str(len(rows)), near='distinct', section=sec1)
show('O1', O1, 0, near='relapses', section=sec1)
show('E1', E1, 2, section=sec1)
show('O0', sum(r['d'] for r in rows) - O1, 0, near='placebo', section=sec1)
show('E0', sum(r['d'] for r in rows) - E1, 2, section=sec1)
show('U', O1 - E1, 2, section=sec1)
show('V', V1, 3, section=sec1)
z = float(O1 - E1) / math.sqrt(V1)
show('z', z, 2, section=sec1)
show('chi2', float((O1 - E1) ** 2 / V1), 2, section=sec1)
p = 2 * stats.norm.sf(abs(z))
text('p', f'{p:.1e}'.replace('e-0', ' \\times 10^{-').replace('e-', ' \\times 10^{-') + '}', section=sec1)
res = logrank(y, e, g)
assert abs(res['U'] - float(O1 - E1)) < 1e-12 and abs(res['V'] - float(V1)) < 1e-12
# first rows by hand
r1 = rows[0]
assert (r1['t'], r1['n'], r1['n1'], r1['d'], r1['d1']) == (1, 42, 21, 2, 0)
show('E at 1 exact', r1['E'], 0, near='expected', section=sec1)
show('V at 1', r1['V'], 4, section=sec1)
# ad hoc chi-square sum (O-E)^2/E over the two groups
E0 = sum(r['d'] for r in rows) - E1
O0 = sum(r['d'] for r in rows) - O1
adhoc = float((O1 - E1) ** 2 / E1 + (O0 - E0) ** 2 / E0)
show('adhoc chi2', adhoc, 2, section='The 6-MP trial, table by table')

# weighted tests on 6-MP
secw = 'Weighted log-rank tests'
for w, name in ((('gehan'), 'gehan'), ('peto', 'peto'), (('fh', 0, 1), 'fh01')):
    r = logrank(y, e, g, weight=w)
    show(f'6-MP z {name}', r['z'], 2, section=secw)
    print(f'  {name}: U {r["U"]:.3f} V {r["V"]:.3f} z {r["z"]:.3f}')
rg = logrank(y, e, g, weight='gehan')
show('Gehan U', rg['U'], 0, section=secw)
# Gehan's pairwise scores
gehan = 0
for (y1, d1, g1), (y0, d0, g0) in itertools.product([x for x in data if x[2] == 1], [x for x in data if x[2] == 0]):
    if d0 and y0 < y1 or d0 and y0 == y1 and not d1:
        gehan += 1          # the 6-MP patient definitely outlasts the placebo patient
    elif d1 and y1 < y0 or d1 and y1 == y0 and not d0:
        gehan -= 1
assert gehan == -int(round(rg['U'])), (gehan, rg['U'])
show('Gehan pairwise', gehan, 0, section=secw)
# Cox partial likelihood score and Breslow information at 0 (writer C's coxcore)
import coxcore  # noqa: E402
ll0, Ucox, Icox = coxcore.cox_loglik(np.array([0.0]), y, e, g.reshape(-1, 1).astype(float), ties='breslow')
assert abs(float(Ucox[0]) - float(O1 - E1)) < 1e-10
Ibres = sum((Fr(r['d'] * r['n1'] * (r['n'] - r['n1']), r['n'] ** 2) for r in rows), Fr(0))
assert abs(float(Icox[0][0]) - float(Ibres)) < 1e-10
show('Breslow info', Ibres, 3, section='The test as a score test')
show('Breslow score z', float(O1 - E1) / math.sqrt(Ibres), 2, section='The test as a score test')

# ------------------------------------------------------------------ 2. hypergeometric moments, exact
print('2. hypergeometric')
# risk set at t = 8 in the 6-MP data: check by enumeration
r8 = [r for r in rows if r['t'] == 8][0]
n, n1, d = r8['n'], r8['n1'], r8['d']
probs = {k: Fr(math.comb(n1, k) * math.comb(n - n1, d - k), math.comb(n, d)) for k in range(0, min(n1, d) + 1)}
assert sum(probs.values()) == 1
mean = sum(k * p for k, p in probs.items())
var = sum(k * k * p for k, p in probs.items()) - mean ** 2
assert mean == r8['E'] and var == r8['V']
show('P(d1=0) at 8', probs[0], 3, section='Why the count at each time is hypergeometric')

# ------------------------------------------------------------------ 3. martingale property, exact enumeration
print('3. discrete-time model, exact')
# two groups of 3, three time points, hazard 1/3 in both groups at each point, censoring after the first
# point with probability 1/4 for each survivor (independent): enumerate every outcome.
H0 = Fr(1, 3)
CENS = Fr(1, 4)


def enumerate_paths():
    """Yield (probability, U, V) over all outcomes. State: numbers at risk (r1, r0) at each time."""
    out = []

    def step(j, r1, r0, prob, U, V):
        if j == 3 or r1 + r0 == 0:
            out.append((prob, U, V))
            return
        n = r1 + r0
        for a in range(r1 + 1):
            for b in range(r0 + 1):
                pa = Fr(math.comb(r1, a)) * H0 ** a * (1 - H0) ** (r1 - a)
                pb = Fr(math.comb(r0, b)) * H0 ** b * (1 - H0) ** (r0 - b)
                dd = a + b
                Ej = Fr(r1 * dd, n)
                Vj = Fr(r1 * r0 * dd * (n - dd), n * n * (n - 1)) if n > 1 else Fr(0)
                s1, s0 = r1 - a, r0 - b
                # censoring of survivors after the event time, independently
                for c1 in range(s1 + 1):
                    for c0 in range(s0 + 1):
                        pc = (Fr(math.comb(s1, c1)) * CENS ** c1 * (1 - CENS) ** (s1 - c1)
                              * Fr(math.comb(s0, c0)) * CENS ** c0 * (1 - CENS) ** (s0 - c0))
                        step(j + 1, s1 - c1, s0 - c0, prob * pa * pb * pc, U + a - Ej, V + Vj)
    step(0, 3, 3, Fr(1), Fr(0), Fr(0))
    return out


paths = enumerate_paths()
assert sum(p for p, _, _ in paths) == 1
EU = sum(p * u for p, u, _ in paths)
EU2 = sum(p * u * u for p, u, _ in paths)
EV = sum(p * v for p, _, v in paths)
assert EU == 0 and EU2 == EV
print(f'  E[U] = {EU}, E[U^2] = {EU2} = E[V] = {EV} ({float(EV):.6f})')
show('enumeration EV', EV, 4, section='Why the variance is still a sum')
text('enumeration outcomes', f'{len(paths):,}', section='Why the variance is still a sum')

# ------------------------------------------------------------------ 4. NHANES 1999-2000
print('4. NHANES')
import survcovars as sc  # noqa: E402

d99 = sc.nhanes_1999_cohort()
AGE_CUTS = [40, 60, 75]
secn = 'Diabetes, smoking and death in NHANES'
dd = d99
ag = np.digitize(dd.age.to_numpy(), AGE_CUTS)
yy, ee, gg = dd.months.to_numpy(), dd.death.to_numpy(), dd.diabetes.to_numpy().astype(int)
crude = logrank(yy, ee, gg)
strat = logrank(yy, ee, gg, strata=ag)
show('diab n', len(dd), 0, section=secn)
show('diab O', crude['O1'], 0, near='deaths', section=secn)
show('diab E crude', crude['E1'], 1, section=secn)
show('diab E strat', strat['E1'], 1, section=secn)
show('diab z crude', crude['z'], 1, section=secn)
show('diab z strat', strat['z'], 2, section=secn)
show('diab O/E crude', crude['O1'] / crude['E1'], 2, section=secn)
show('diab O/E strat', strat['O1'] / strat['E1'], 2, section=secn)
for k in range(4):
    m = ag == k
    print(f'  age group {k}: n {m.sum()}, diabetes {gg[m].sum()}, deaths {ee[m].sum()}')
for name, w in (('gehan', 'gehan'), ('peto', 'peto'), ('fh01', ('fh', 0, 1))):
    r = logrank(yy, ee, gg, strata=ag, weight=w)
    print(f'  diabetes stratified {name}: z {r["z"]:.3f}')
    show(f'diab strat z {name}', r['z'], 2, section=secn)
# smoking: current vs never, adults 20+ with smoking known
sm = d99[d99.smoke.isin(['current', 'never'])].reset_index(drop=True)
ags = np.digitize(sm.age.to_numpy(), AGE_CUTS)
ys, es, gs = sm.months.to_numpy(), sm.death.to_numpy(), (sm.smoke == 'current').to_numpy().astype(int)
cs = logrank(ys, es, gs)
ss = logrank(ys, es, gs, strata=ags)
show('smoke n current', int(gs.sum()), 0, section=secn)
show('smoke n never', int(len(gs) - gs.sum()), 0, section=secn)
show('smoke mean age current', float(sm.age[gs == 1].mean()), 1, section=secn)
show('smoke mean age never', float(sm.age[gs == 0].mean()), 1, section=secn)
show('smoke O', cs['O1'], 0, section=secn)
show('smoke E crude', cs['E1'], 1, section=secn)
show('smoke E strat', ss['E1'], 1, section=secn)
show('smoke z crude', cs['z'], 2, section=secn)
show('smoke z strat', ss['z'], 2, section=secn)
for k_ in range(4):
    m_ = ags == k_
    r_ = logrank(ys[m_], es[m_], gs[m_])
    print(f'  smoking, age group {k_}: z {r_["z"]:.3f}, O {r_["O1"]:.0f}, E {r_["E1"]:.1f}')
    show(f'smoke z age group {k_}', r_['z'], 2, section=secn)
for name, w in (('gehan', 'gehan'), ('peto', 'peto'), ('fh01', ('fh', 0, 1))):
    r = logrank(ys, es, gs, strata=ags, weight=w)
    print(f'  smoking stratified {name}: z {r["z"]:.3f}')
    show(f'smoke strat z {name}', r['z'], 2, section=secn)
# finer strata: ten-year age groups by sex
fine = (np.digitize(dd.age.to_numpy(), [30, 40, 50, 60, 70, 80]) * 2 + dd.sex.to_numpy().astype(int))
fd = logrank(yy, ee, gg, strata=fine)
fs = logrank(ys, es, gs, strata=(np.digitize(sm.age.to_numpy(), [30, 40, 50, 60, 70, 80]) * 2
                                 + sm.sex.to_numpy().astype(int)))
show('diab z fine', fd['z'], 2, section=secn)
show('diab E fine', fd['E1'], 1, section=secn)
show('smoke z fine', fs['z'], 2, section=secn)
show('smoke E fine', fs['E1'], 1, section=secn)
show('smoke O/E crude', cs['O1'] / cs['E1'], 2, section=secn)
show('smoke O/E strat', ss['O1'] / ss['E1'], 2, section=secn)
show('smoke O/E fine', fs['O1'] / fs['E1'], 2, section=secn)
show('diab O/E fine', fd['O1'] / fd['E1'], 2, section=secn)
for g_, lab in (('current', 'current'), ('never', 'never')):
    m_ = (sm.smoke == g_).to_numpy()
    show(f'share 75+ {lab}', float(np.mean(sm.age.to_numpy()[m_] >= 75)) * 100, 1, section=secn)
old = dd.age.to_numpy() >= 75
show('n 75-84', int(old.sum()), 0, section=secn)
show('share deaths 75+', float(dd.death.to_numpy()[old].sum() / dd.death.sum()) * 100, 1, section=secn)
show('diab mean age', float(dd.age[gg == 1].mean()), 1, section=secn)
show('nodiab mean age', float(dd.age[gg == 0].mean()), 1, section=secn)

# ------------------------------------------------------------------ 5. simulations
print('5. simulations')
REPS, SEEDS, NG = 1000, 30, 100
TAU = 3.0
SCEN = {   # group 1 hazard: (breakpoints, rates); group 0 hazard is 1 throughout
    'none': ([], [1.0]),
    'proportional': ([], [0.6]),
    'early': ([0.5], [0.4, 1.0]),
    'late': ([0.75], [1.0, 0.4]),
    'crossing': ([0.3], [2.0, 0.5]),
}
TESTS = ('logrank', 'gehan', 'peto', 'fh01')


def piecewise_exp(rng, size, breaks, rates):
    """Times with piecewise-constant hazard: rates[k] on [breaks[k-1], breaks[k])."""
    E = rng.exponential(1.0, size=size)
    t = np.empty(size)
    edges = [0.0] + list(breaks) + [np.inf]
    Hcum = 0.0
    done = np.zeros(size, bool)
    for k, r in enumerate(rates):
        a, b = edges[k], edges[k + 1]
        cap = Hcum + r * (b - a) if np.isfinite(b) else np.inf
        here = (~done) & (E < cap)
        t[here] = a + (E[here] - Hcum) / r
        done |= here
        Hcum = cap
    return t


def tests_rows(y, e, g):
    """z statistics of the four tests for each row (continuous times, no ties)."""
    R, N = y.shape
    order = np.argsort(y, axis=1)
    e = np.take_along_axis(e, order, axis=1).astype(float)
    g = np.take_along_axis(g, order, axis=1).astype(float)
    n = (N - np.arange(N)).astype(float)[None, :].repeat(R, 0)
    n1 = np.cumsum(g[:, ::-1], axis=1)[:, ::-1]
    n0 = n - n1
    Sfac = 1.0 - e / n
    S = np.cumprod(Sfac, axis=1)
    Sm = np.concatenate([np.ones((R, 1)), S[:, :-1]], axis=1)
    o_e = e * (g - n1 / n)
    v = e * n1 * n0 / n ** 2
    W = {'logrank': np.ones_like(n), 'gehan': n, 'peto': Sm, 'fh01': 1.0 - Sm}
    out = {}
    for k, w in W.items():
        U = np.sum(w * o_e, axis=1)
        V = np.sum(w * w * v, axis=1)
        out[k] = U / np.sqrt(V)
    return out


rej = {}
for s in range(SEEDS):
    rng = np.random.default_rng(83_000_000 + s)
    for name, (br, rt) in SCEN.items():
        T1 = piecewise_exp(rng, (REPS, NG), br, rt)
        T0 = rng.exponential(1.0, size=(REPS, NG))
        T = np.concatenate([T1, T0], axis=1)
        C = rng.uniform(0, TAU, size=T.shape)
        yv = np.minimum(T, C)
        ev = (T <= C).astype(int)
        gv = np.concatenate([np.ones((REPS, NG), int), np.zeros((REPS, NG), int)], axis=1)
        zs = tests_rows(yv, ev, gv)
        for k in TESTS:
            rej.setdefault((name, k), []).append(float(np.mean(np.abs(zs[k]) > Z975)))
        for k in TESTS:
            rej.setdefault((name, k, 'worse'), []).append(float(np.mean(zs[k] > Z975)))
            rej.setdefault((name, k, 'better'), []).append(float(np.mean(zs[k] < -Z975)))
        anyrej = np.zeros(REPS, bool)
        for k in TESTS:
            anyrej |= np.abs(zs[k]) > Z975
        rej.setdefault((name, 'any'), []).append(float(np.mean(anyrej)))
        if s == 0 and name == 'none':
            # check the fast routine against survtools on the first data set
            for k, w in (('logrank', 'logrank'), ('gehan', 'gehan'), ('peto', 'peto'), ('fh01', ('fh', 0, 1))):
                r = logrank(yv[0], ev[0], gv[0], weight=w)
                assert abs(r['z'] - zs[k][0]) < 1e-9
secs = 'Level and power, simulated'
for name in SCEN:
    for k in TESTS:
        m_, q1, q3 = med_iqr(rej[(name, k)])
        print(f'  {name} {k}: {m_:.3f} ({q1:.3f}-{q3:.3f})')
        show3(f'rej {name} {k}', rej[(name, k)], 3, section=secs)

# medians for the figure (tools/figures/log-rank-test.py)
import json  # noqa: E402
OUT = os.path.join(HERE, 'data', 'log-rank-test.json')
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump({'scenarios': {name: {'breaks': br, 'rates': rt,
                                    'reject': {k: med_iqr(rej[(name, k)])[0] for k in TESTS}}
                             for name, (br, rt) in SCEN.items()}}, fh, indent=1, sort_keys=True)
show3('rej none smallest p', rej[('none', 'any')], 3, section=secs)
print('  smallest of four p-values under no difference:', med_iqr(rej[('none', 'any')]))


# true survival curves of the scenarios at a few times (for the text)
def S_true(t, breaks, rates):
    edges = [0.0] + list(breaks) + [np.inf]
    Hc = 0.0
    for k, r in enumerate(rates):
        a, b = edges[k], edges[k + 1]
        if t < b:
            return math.exp(-(Hc + r * (t - a)))
        Hc += r * (b - a)


for k in TESTS:
    w_, b_ = med_iqr(rej[('crossing', k, 'worse')])[0], med_iqr(rej[('crossing', k, 'better')])[0]
    print(f'  crossing {k}: group 1 worse {w_:.4f}, better {b_:.4f}')
    show(f'crossing worse {k}', w_, 3, section=secs)
    show(f'crossing better {k}', b_, 3, section=secs)
for k in ('gehan', 'peto'):
    assert med_iqr(rej[('crossing', k, 'worse')])[0] > 20 * med_iqr(rej[('crossing', k, 'better')])[0]
assert med_iqr(rej[('crossing', 'fh01', 'better')])[0] > 20 * med_iqr(rej[('crossing', 'fh01', 'worse')])[0]
show('crossing time', 0.9, 1, near='cross', section=secs)
assert abs(S_true(0.9, [0.3], [2.0, 0.5]) - math.exp(-0.9)) < 1e-12
show('S at crossing', math.exp(-0.9), 3, section=secs)
# share of data sets with censoring in the scenarios (descriptive)

# ------------------------------------------------------------------ 6. sample size
print('6. sample size')
ZA, ZB = Z975, float(stats.norm.ppf(0.8))
secp = 'How many events a trial needs'
for psi in (0.6, 0.75):
    Ds = 4 * (ZA + ZB) ** 2 / math.log(psi) ** 2
    Df = (ZA + ZB) ** 2 * (1 + psi) ** 2 / (1 - psi) ** 2
    show(f'Schoenfeld D {psi}', Ds, 1, section=secp)
    show(f'Freedman D {psi}', Df, 1, section=secp)
    for label, D in (('schoenfeld', math.ceil(Ds)), ('freedman', math.ceil(Df))):
        show(f'{label} D int {psi}', D, 0, section=secp)
        powers = []
        for s in range(SEEDS):
            rng = np.random.default_rng(84_000_000 + s + (0 if psi == 0.6 else 1000) + (0 if label == 'schoenfeld' else 500))
            R = REPS
            T1 = rng.exponential(1 / psi, size=(R, D))
            T0 = rng.exponential(1.0, size=(R, D))
            T = np.concatenate([T1, T0], axis=1)
            stop = np.sort(T, axis=1)[:, D - 1:D]          # the D-th event time
            yv = np.minimum(T, stop)
            ev = (T <= stop).astype(int)
            gv = np.concatenate([np.ones((R, D), int), np.zeros((R, D), int)], axis=1)
            zs = tests_rows(yv, ev, gv)['logrank']
            powers.append(float(np.mean(np.abs(zs) > Z975)))
        m_, q1, q3 = med_iqr(powers)
        print(f'  psi {psi} {label} D={D}: power {m_:.3f} ({q1:.3f}-{q3:.3f})')
        show3(f'power {label} {psi}', powers, 3, section=secp)
        if label == 'schoenfeld' and psi == 0.6:
            # the same event count with five times as many patients per arm (5D), stopped at the D-th event:
            # a much smaller share has died, so the risk sets stay closer to balance
            powers5, share1 = [], []
            for s in range(SEEDS):
                rng = np.random.default_rng(84_200_000 + s)
                M = 5 * D
                T = np.concatenate([rng.exponential(1 / psi, size=(REPS, M)), rng.exponential(1.0, size=(REPS, M))], axis=1)
                stop = np.sort(T, axis=1)[:, D - 1:D]
                yv = np.minimum(T, stop)
                ev = (T <= stop).astype(int)
                gv = np.concatenate([np.ones((REPS, M), int), np.zeros((REPS, M), int)], axis=1)
                powers5.append(float(np.mean(np.abs(tests_rows(yv, ev, gv)['logrank']) > Z975)))
                alive = yv >= stop
                share1.append(float(np.mean(alive[:, :M].sum(axis=1) / alive.sum(axis=1))))
            m5 = med_iqr(powers5)
            print(f'  psi 0.6 schoenfeld D={D}, 5D per arm: power {m5}')
            show3('power schoenfeld 0.6 5D', powers5, 3, section=secp)
            # share of group 1 among those still at risk at the stop, both designs
            sh2 = []
            for s in range(5):
                rng = np.random.default_rng(84_300_000 + s)
                T = np.concatenate([rng.exponential(1 / psi, size=(REPS, D)), rng.exponential(1.0, size=(REPS, D))], axis=1)
                stop = np.sort(T, axis=1)[:, D - 1:D]
                alive = T > stop
                sh2.append(float(np.mean(alive[:, :D].sum(axis=1) / alive.sum(axis=1))))
            show('share group 1 at stop, 2D', float(np.median(sh2)), 2, section=secp)
            show('share group 1 at stop, 10D', float(np.median(share1)), 2, section=secp)
            # power predicted with the exact (unlinearized) drift per death at balanced risk sets
            pred = float(stats.norm.cdf(math.sqrt(D) * (1 - psi) / (1 + psi) - ZA))
            show('predicted power exact drift', pred, 3, section=secp)
            # the same with the variance per death under the alternative, psi/(1 + psi)^2, and exactly (binomial)
            q = psi / (1 + psi)
            mu, var = q - 0.5, q * (1 - q)
            crit = ZA * math.sqrt(D) / 2
            pred_alt = float(stats.norm.cdf((-crit - D * mu) / math.sqrt(D * var))
                             + stats.norm.sf((crit - D * mu) / math.sqrt(D * var)))
            show('predicted power alternative variance', pred_alt, 3, section=secp)
            xs = np.arange(D + 1)
            zx = (xs - D / 2) / math.sqrt(D / 4)
            exact_pow = float(np.sum(stats.binom.pmf(xs[np.abs(zx) > ZA], D, q)))
            show('exact binomial power', exact_pow, 3, section=secp)
            show('drift exact', (psi - 1) / (2 * (1 + psi)), 4, section=secp)
            show('drift linear', math.log(psi) / 4, 4, section=secp)

# ------------------------------------------------------------------ 7. worked problems
print('7. worked problems')
secq = 'Worked problems'
# Problem 1: the first event time of the 6-MP trial
r6 = [r for r in rows if r['t'] == 6][0]
for k in ('n', 'n1', 'd', 'd1'):
    print('  t=6', k, r6[k])
show('P1 E6', r6['E'], 4, section=secq)
show('P1 V6', r6['V'], 4, section=secq)
text('P1 E6 frac', str(r6['E']), section=secq)
show('P1 contribution', r6['d1'] - r6['E'], 4, section=secq)
assert r6['V'] == Fr(22680, 34848)
# Problem 2: three-patient example of Gehan's identity, exact: group 1 = {3, 5+}, group 0 = {2, 4}
tiny = [(3, 1, 1), (5, 0, 1), (2, 1, 0), (4, 1, 0)]
ty = np.array([a for a, _, _ in tiny], float)
te = np.array([b for _, b, _ in tiny])
tg = np.array([c for _, _, c in tiny])
rgt = logrank(ty, te, tg, weight='gehan')
rlt = logrank(ty, te, tg)
show('P2 gehan U', rgt['U'], 0, section=secq)
assert abs(rlt['U'] + 2 / 3) < 1e-12 and abs(rgt['U'] + 2) < 1e-12
text('P2 logrank U frac', '2/3', section=secq)
# Problem 3: Schoenfeld's events for psi = 0.5, 90% power, allocation 2:1
psi, pa = 0.5, Fr(2, 3)
D3 = (ZA + float(stats.norm.ppf(0.9))) ** 2 / (float(pa * (1 - pa)) * math.log(psi) ** 2)
show('P3 D', D3, 1, section=secq)
show('P3 D int', math.ceil(D3), 0, section=secq)
D3eq = 4 * (ZA + float(stats.norm.ppf(0.9))) ** 2 / math.log(psi) ** 2
show('P3 D equal', D3eq, 1, section=secq)
show('P3 z90', float(stats.norm.ppf(0.9)), 4, section=secq)
show('P3 sum z', ZA + float(stats.norm.ppf(0.9)), 4, section=secq)
show('P3 ln2 sq', math.log(0.5) ** 2, 4, section=secq)
show('P3 2/9', Fr(2, 9), 4, section=secq)
show('P3 D equal int', math.ceil(D3eq), 0, near='88 deaths', section=secq)
page.done()
