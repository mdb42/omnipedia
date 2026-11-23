"""Every number in the library article effect-sizes (Effect Sizes and Standardized Differences).

System Python (NumPy, SciPy, pandas through lmdata.py, which pins the NHANES 2017-2018 files by SHA-256).
Also imports tools/experiments/evolution/dejong_ga.py (standard library and NumPy) to regenerate the
thirty seeded runs per encoding of the CSC 742 De Jong experiment. Runs in about three minutes. Writes
data/effect-sizes.json.

Running data:
- lmdata.nhanes_lm(): the Linear Models unit's 5,176 NHANES adults; systolic blood pressure by sex
  (2,512 men, 2,664 women), treated as a finite population, as in the rest of the unit.
- dejong_ga.run(fid, bits, seed): the best value found by the binary GA in each of 30 runs (seeds 0..29)
  per function and encoding (8 and 16 bits per variable), exactly as on de-jong-test-functions-ga.
Seeds of new experiments: numpy.random.default_rng([BASE, setting, s]) for s = 0..29, BASE stated at each.
Results over seeds are medians and interquartile ranges (NumPy's default percentiles).

    python tools/experiments/statistics/effect-sizes.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'evolution'))
import lmdata                        # noqa: E402
import descdata                      # noqa: E402  (on the path through lmdata)
import dejong_ga                     # noqa: E402
from pagecheck import Page           # noqa: E402

page = Page('effect-sizes', allow_missing='--draft' in sys.argv)
OUT = {}
Z = stats.norm.ppf(0.975)


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, dtype=float), [25, 50, 75])
    return float(m), float(q1), float(q3)


def J(m):
    """Hedges' correction factor Gamma(m/2) / (sqrt(m/2) Gamma((m-1)/2))."""
    return math.exp(special.gammaln(m / 2) - special.gammaln((m - 1) / 2)) / math.sqrt(m / 2)


def smd(x, y):
    """d, g, m, ntilde for two samples (x minus y), pooled standard deviation."""
    n1, n2 = len(x), len(y)
    m = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * np.var(x, ddof=1) + (n2 - 1) * np.var(y, ddof=1)) / m)
    d = (np.mean(x) - np.mean(y)) / sp
    nt = n1 * n2 / (n1 + n2)
    return float(d), float(J(m) * d), m, nt


def nct_interval(d, m, nt, level=0.95):
    """Confidence interval for delta by inverting the noncentral t distribution of T = d sqrt(nt)."""
    t = d * math.sqrt(nt)
    a = (1 - level) / 2

    def solve(target):
        f = lambda lam: stats.nct.cdf(t, m, lam) - target
        lo, hi = t - 10 - abs(t), t + 10 + abs(t)
        return optimize.brentq(f, lo, hi, xtol=1e-12)
    # P(T <= t; lam) decreases in lam: the lower limit has cdf 1 - a, the upper has cdf a
    return solve(1 - a) / math.sqrt(nt), solve(a) / math.sqrt(nt)


def wald_interval(d, m, nt):
    se = math.sqrt(1 / nt + d * d / (2 * m))
    return d - Z * se, d + Z * se


def a_stat(x, y):
    """P(X > Y) + P(X = Y)/2 over all pairs."""
    x = np.asarray(x, dtype=float)[:, None]
    y = np.asarray(y, dtype=float)[None, :]
    return float(np.mean((x > y) + 0.5 * (x == y)))


def a_delong(x, y):
    """A, its DeLong standard error from placement values (sample variances, divisor n - 1)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    psi = (x[:, None] > y[None, :]) + 0.5 * (x[:, None] == y[None, :])
    v10, v01 = psi.mean(axis=1), psi.mean(axis=0)
    a = float(psi.mean())
    se = math.sqrt(np.var(v10, ddof=1) / len(x) + np.var(v01, ddof=1) / len(y))
    return a, se


# =============================================================== the running data
print('== NHANES: systolic blood pressure, men against women')
pop = lmdata.nhanes_lm()
men = pop[pop.female == 0].sbp.to_numpy()
women = pop[pop.female == 1].sbp.to_numpy()
n1, n2 = len(men), len(women)
d, g, m, nt = smd(men, women)
diff = men.mean() - women.mean()
s1, s2 = men.std(ddof=1), women.std(ddof=1)
sp = diff / d
t = d * math.sqrt(nt)
pval = 2 * stats.t.sf(abs(t), m)
welch = stats.ttest_ind(men, women, equal_var=False)
A_pop = a_stat(men, women)
print(f'  n {n1} men, {n2} women; means {men.mean():.2f} {women.mean():.2f}; diff {diff:.2f}; SDs {s1:.2f} {s2:.2f}; '
      f'pooled {sp:.2f}; d {d:.4f}; g {g:.4f}; t {t:.3f}; p {pval:.2e}; Welch p {welch.pvalue:.2e}; A {A_pop:.4f}')
OUT['nhanes'] = dict(n1=n1, n2=n2, d=d, g=g, t=t, p=pval, A=A_pop, sd1=s1, sd2=s2, sp=sp, diff=diff)
page.show('n men', n1, 0, near='men')
page.show('n women', n2, 0, near='women')
page.show('mean men', men.mean(), 1, near='men')
page.show('mean women', women.mean(), 1, near='women')
page.show('diff', diff, 2, near='difference')
page.show('sd men', s1, 1, near='standard deviation')
page.show('sd women', s2, 1, near='standard deviation')
page.show('pooled sd', sp, 2, near='pooled')
page.show('d', d, 3, near='$d')
page.show('t', t, 2, near='$t')
page.text('p', f'{pval:.5f}'.rstrip('0') if pval >= 1e-4 else f'{pval:.1e}')
page.show('A', A_pop, 3, near='$A')
nt_str = nt
page.show('ntilde', nt, 1, near='tilde')
lo, hi = nct_interval(d, m, nt)
wl, wh = wald_interval(d, m, nt)
print(f'  95% interval for delta: noncentral t ({lo:.4f}, {hi:.4f}); Wald ({wl:.4f}, {wh:.4f})')
page.show('ci lo', lo, 3, near='interval')
page.show('ci hi', hi, 3, near='interval')
# Glass's standardizers
for lab, s in (('men', s1), ('women', s2)):
    page.show(f'glass {lab}', diff / s, 3, section='Worked problems')
page.show('sd ratio', s2 / s1, 2, section='Worked problems')
page.show('span %', (diff / s1 - diff / s2) / d * 100, 0, section='Worked problems')
# the population standardized difference with the equal-weight pooled SD, used as truth below
sig_pool = math.sqrt((np.var(men) + np.var(women)) / 2)
delta_pop = diff / sig_pool
OUT['delta_pop'] = delta_pop
page.show('delta pop', delta_pop, 3, near='population')

# p-values for the same d at other sizes (equal groups)
print('  the same d at other sizes, equal groups:')
pv_rows = {}
for nn in (20, 100, 500, 2588, 20000):
    tt = d * math.sqrt(nn / 2)
    pv = 2 * stats.t.sf(tt, 2 * nn - 2)
    pv_rows[nn] = pv
    print(f'   {nn} per group: t {tt:.2f}, p {pv:.3g}')
    page.show(f't at {nn}', tt, 2, section='A test statistic is not a size')
OUT['pv_rows'] = pv_rows
page.show('p at 20', pv_rows[20], 2, section='A test statistic is not a size')
page.show('p at 100', pv_rows[100], 2, section='A test statistic is not a size')
page.show('p at 500', pv_rows[500], 3, section='A test statistic is not a size')

# ============================================================= the correction factor
print('\n== Hedges\' J(m), exact and approximate')
Jrows = {}
for mm in (2, 4, 8, 18, 38, 58, 98, 5174):
    jx = J(mm)
    ja = 1 - 3 / (4 * mm - 1)
    Jrows[mm] = (jx, ja)
    print(f'  m={mm}: J {jx:.5f}  1-3/(4m-1) {ja:.5f}  bias of d {100 * (1 / jx - 1):.2f}%')
    if mm <= 98:
        page.show(f'J {mm}', jx, 4, section='The bias of d and its correction')
        page.show(f'Japprox {mm}', ja, 4, section='The bias of d and its correction')
        page.show(f'bias {mm}', 100 * (1 / jx - 1), 1, section='The bias of d and its correction')
OUT['J'] = Jrows
assert abs(J(2) - 1 / math.sqrt(math.pi)) < 1e-12       # J(2) = Gamma(1) / (1 * Gamma(1/2)) = 1/sqrt(pi)
# exact moments of d against SciPy's noncentral t
for mm, lam in ((18, 1.2), (38, -0.7), (8, 3.0)):
    ntl = 10.0
    delta = lam / math.sqrt(ntl)
    Ed = delta / J(mm)
    Ed_scipy = stats.nct.mean(mm, lam) / math.sqrt(ntl)
    Vd = (mm / (mm - 2)) * (1 / ntl + delta ** 2) - Ed ** 2
    Vd_scipy = stats.nct.var(mm, lam) / ntl
    assert abs(Ed - Ed_scipy) < 1e-10 and abs(Vd - Vd_scipy) < 1e-10, (Ed, Ed_scipy, Vd, Vd_scipy)
print('  E[d] = delta / J(m) and Var(d) = m/(m-2) (1/nt + delta^2) - E[d]^2 agree with SciPy\'s nct moments')

# exact variances of d and g and the approximation, 10 per group, delta = 0.5
mm, ntl, dl = 18, 5.0, 0.5
Vd = (mm / (mm - 2)) * (1 / ntl + dl ** 2) - (dl / J(mm)) ** 2
Vg = J(mm) ** 2 * Vd
Vapprox = 1 / ntl + dl ** 2 / (2 * mm)
mse_d = Vd + (dl / J(mm) - dl) ** 2
print(f'  10 per group, delta 0.5: Var d {Vd:.4f}, Var g {Vg:.4f}, approx {Vapprox:.4f}, MSE d {mse_d:.4f}')
for lab, v in (('Var d', Vd), ('Var g', Vg), ('approx', Vapprox), ('MSE d', mse_d)):
    page.show(lab, v, 4, section='The variance of d and g')

# ============================================================= a hand-sized sample
print('\n== Ten men and ten women (seed 20261123)')
rng = np.random.default_rng(20261123)
xs = rng.choice(men, 10, replace=False)
ys = rng.choice(women, 10, replace=False)
dh, gh, mh, nth = smd(xs, ys)
loh, hih = nct_interval(dh, mh, nth)
wlh, whh = wald_interval(dh, mh, nth)
th = dh * math.sqrt(nth)
ph = 2 * stats.t.sf(abs(th), mh)
print('  men', np.round(xs, 1).tolist())
print('  women', np.round(ys, 1).tolist())
print(f'  means {xs.mean():.2f} {ys.mean():.2f}, SDs {xs.std(ddof=1):.2f} {ys.std(ddof=1):.2f}, d {dh:.4f}, g {gh:.4f}, '
      f't {th:.3f}, p {ph:.3f}; nct ({loh:.3f}, {hih:.3f}); Wald ({wlh:.3f}, {whh:.3f})')
OUT['hand'] = dict(men=xs.tolist(), women=ys.tolist(), d=dh, g=gh, ci=(loh, hih), wald=(wlh, whh), p=ph)
sec = 'Ten men and ten women'
for v in xs:
    page.show('hand man', v, 1, section=sec)
for v in ys:
    page.show('hand woman', v, 1, section=sec)
page.show('hand mean m', xs.mean(), 2, section=sec)
page.show('hand mean w', ys.mean(), 2, section=sec)
page.show('hand diff', xs.mean() - ys.mean(), 3, section=sec)
page.show('hand sd m', xs.std(ddof=1), 2, section=sec)
page.show('hand sd w', ys.std(ddof=1), 2, section=sec)
hsp = (xs.mean() - ys.mean()) / dh
page.show('hand sp', hsp, 2, section=sec)
page.show('hand d', dh, 3, section=sec)
page.show('hand g', gh, 3, section=sec)
page.show('hand J18', J(18), 4, section=sec)
page.show('hand t', th, 2, section=sec)
page.show('hand p', ph, 2, section=sec)
page.show('hand nct lo', loh, 2, section=sec)
page.show('hand nct hi', hih, 2, section=sec)
page.show('hand wald lo', wlh, 2, section=sec)
page.show('hand wald hi', whh, 2, section=sec)

# ============================================================= coverage experiment
print('\n== Bias and interval coverage: samples from NHANES and from normal populations (BASE 51,000,000)')
cov = {}
for kind in ('nhanes', 'normal'):
    for nn in (10, 30):
        dmeans, gmeans, cov_nct, cov_wald, alld = [], [], [], [], []
        for s in range(30):
            r = np.random.default_rng([51000000, nn + (0 if kind == 'nhanes' else 1000), s])
            if kind == 'nhanes':
                X = r.choice(men, size=(2000, nn))
                Y = r.choice(women, size=(2000, nn))
            else:
                X = r.normal(delta_pop, 1.0, size=(2000, nn))
                Y = r.normal(0.0, 1.0, size=(2000, nn))
            mm = 2 * nn - 2
            spv = np.sqrt((X.var(axis=1, ddof=1) + Y.var(axis=1, ddof=1)) / 2)
            dv = (X.mean(axis=1) - Y.mean(axis=1)) / spv
            ntv = nn / 2
            dmeans.append(dv.mean())
            alld.append(dv)
            gmeans.append(J(mm) * dv.mean())
            # noncentral-t interval: delta inside iff the observed t lies between the a and 1-a quantiles
            # of the noncentral t with lambda = delta_pop sqrt(nt) (equivalent to inversion, by monotonicity)
            lam = delta_pop * math.sqrt(ntv)
            ql, qh = stats.nct.ppf([0.025, 0.975], mm, lam)
            tv = dv * math.sqrt(ntv)
            cov_nct.append(np.mean((tv >= ql) & (tv <= qh)))
            se = np.sqrt(1 / ntv + dv ** 2 / (2 * mm))
            cov_wald.append(np.mean(np.abs(dv - delta_pop) <= Z * se))
        alld = np.concatenate(alld)
        md, se_md = float(np.mean(alld)), float(np.std(alld, ddof=1) / math.sqrt(len(alld)))
        cov[(kind, nn)] = dict(d=med_iqr(dmeans), g=med_iqr(gmeans), nct=med_iqr(cov_nct), wald=med_iqr(cov_wald),
                               dall=(md, se_md), gall=(J(2 * nn - 2) * md, J(2 * nn - 2) * se_md), nall=len(alld))
        print(f'  {kind} {nn} per group: mean d {cov[(kind, nn)]["d"]}, mean g {cov[(kind, nn)]["g"]}, '
              f'cover nct {cov[(kind, nn)]["nct"]}, wald {cov[(kind, nn)]["wald"]}')
OUT['coverage'] = {f'{k[0]},{k[1]}': v for k, v in cov.items()}
sec = 'How well the intervals cover'
for (kind, nn), v in cov.items():
    for key in ('dall', 'gall'):
        page.show(f'{kind}{nn} {key}', v[key][0], 3, section=sec)
        page.show(f'{kind}{nn} {key} se', v[key][1], 4, section=sec)
    print(f'  {kind}{nn}: pooled mean d {v["dall"][0]:.4f} (MC SE {v["dall"][1]:.4f}), g {v["gall"][0]:.4f}')
    for key in ('nct', 'wald'):
        for j in range(3):
            page.show(f'{kind}{nn} {key}{j}', v[key][j], 3, section=sec)
page.show('E d theory 10', delta_pop / J(18), 3, section=sec)
page.show('E d theory 30', delta_pop / J(58), 3, section=sec)

# ============================================================= probability of superiority
print('\n== A: normal shift, NHANES, thresholds')
for dd in (0.2, 0.5, 0.8):
    a = stats.norm.cdf(dd / math.sqrt(2))
    print(f'  d {dd}: A = Phi(d/sqrt2) = {a:.4f}')
    page.show(f'A of d {dd}', a, 3, section='The probability of superiority')
a_norm = stats.norm.cdf(d / math.sqrt(2))
page.show('A normal pred', a_norm, 3, section='The probability of superiority')
sec = 'The probability of superiority'
page.show('mean-median women', women.mean() - np.median(women), 1, section=sec)
page.show('mean-median men', men.mean() - np.median(men), 1, section=sec)
page.show('median diff', np.median(men) - np.median(women), 1, section=sec)
ties = float(np.mean(men[:, None] == women[None, :]))
strict = float(np.mean(men[:, None] > women[None, :]))
page.show('strictly higher %', strict * 100, 1, section=sec)
page.show('tie share', ties * 100, 2, section='The probability of superiority')
# invariance: A unchanged by a log transform; d changes
dl, _, _, _ = smd(np.log(men), np.log(women))
assert a_stat(np.log(men), np.log(women)) == A_pop
page.show('d log', dl, 3, section='The probability of superiority')
# rank-sum relation on the population: A = (R1 - n1(n1+1)/2) / (n1 n2), midranks
ranks = stats.rankdata(np.concatenate([men, women]))
R1 = ranks[:n1].sum()
assert abs((R1 - n1 * (n1 + 1) / 2) / (n1 * n2) - A_pop) < 1e-12
a_se_pop = a_delong(men, women)[1]
page.show('A se pop', a_se_pop, 4, section='The probability of superiority')

# ============================================================= the De Jong runs
print('\n== The De Jong GA: 30 runs per encoding (seeds 0..29), A = P(16-bit run ends lower)')
names = {'f1': 'sphere', 'f2': 'Rosenbrock', 'f3': 'step', 'f4': 'noisy quartic'}
runs = {}
for fid in names:
    runs[fid] = {b: np.array([dejong_ga.run(fid, b, s)[0] for s in range(30)]) for b in (8, 16)}
ga = {}
for fid, nm in names.items():
    x16, x8 = runs[fid][16], runs[fid][8]
    a = dejong_ga.a12(list(x16), list(x8))           # the site's own function
    a2, se = a_delong(-x16, -x8)                       # lower is better: compare negatives
    assert abs(a - a2) < 1e-12
    u = stats.mannwhitneyu(-x16, -x8, alternative='two-sided')
    assert abs(u.statistic / 900 - a) < 1e-12
    bm = stats.brunnermunzel(-x16, -x8)
    lo_, hi_ = a - Z * se, a + Z * se
    nties = int(np.sum(x16[:, None] == x8[None, :]))
    ga[fid] = dict(A=a, se=se, lo=lo_, hi=hi_, p_rs=float(u.pvalue), p_bm=float(bm.pvalue), U=float(u.statistic), ties=nties)
    print(f'  {nm}: A {a:.4f}, U {u.statistic:.1f}, DeLong SE {se:.4f}, 95% ({lo_:.3f}, {hi_:.3f}), '
          f'rank-sum p {u.pvalue:.3f}, Brunner-Munzel p {bm.pvalue:.3f}, tied pairs {nties}')
OUT['dejong'] = ga
OUT['dejong_runs'] = {fid: {str(b): runs[fid][b].tolist() for b in (8, 16)} for fid in runs}
expect = {'f1': '0.52', 'f2': '0.39', 'f3': '0.49', 'f4': '0.42'}   # as printed on de-jong-test-functions-ga
assert all(f'{ga[f]["A"]:.2f}' == expect[f] for f in expect), {f: ga[f]['A'] for f in ga}
sec = 'Thirty runs of a genetic algorithm'
for fid, v in ga.items():
    page.show(f'{fid} A', v['A'], 3, section=sec)
    page.show(f'{fid} se', v['se'], 3, section=sec)
    page.show(f'{fid} lo', v['lo'], 2, section=sec)
    page.show(f'{fid} hi', v['hi'], 2, section=sec)
    page.show(f'{fid} p rs', v['p_rs'], 2, section=sec)
    page.show(f'{fid} p bm', v['p_bm'], 2, section=sec)
page.show('f2 U', ga['f2']['U'], 0, section=sec)
page.show('f3 ties', ga['f3']['ties'], 0, section=sec)
null_se = math.sqrt((30 + 30 + 1) / (12 * 30 * 30))
page.show('null se', null_se, 4, section=sec)

# coverage of the DeLong Wald interval at 30 runs each: the 30 observed runs as the population (BASE 52,000,000)
print('  coverage of A +- 1.96 SE_DeLong, 30 draws with replacement from each encoding\'s 30 runs')
acov = {}
for fid in ('f2', 'f3', 'f1'):
    x16, x8 = -runs[fid][16], -runs[fid][8]
    truth = ga[fid]['A']
    shares, degenerate = [], []
    for s in range(30):
        r = np.random.default_rng([52000000, int(fid[1]), s])
        hit = deg = 0
        for _ in range(1000):
            a, se = a_delong(r.choice(x16, 30), r.choice(x8, 30))
            hit += abs(a - truth) <= Z * se
            deg += se == 0
        shares.append(hit / 1000)
        degenerate.append(deg)
    acov[fid] = med_iqr(shares)
    print(f'   {names[fid]}: coverage {acov[fid]}; degenerate (SE 0) {sum(degenerate)}')
OUT['a_coverage'] = acov
for fid, v in acov.items():
    for j in range(3):
        page.show(f'acov {fid} {j}', v[j], 3, section=sec)

# runs needed for a given half-width of A near 1/2 (continuous data, H0 variance)
for hw in (0.10, 0.05):
    nreq = math.ceil(Z ** 2 / (6 * hw ** 2))           # (2n + 1)/(12 n^2) z^2 <= hw^2, approx 2n/(12n^2) = 1/(6n)
    # exact smallest n with z sqrt((2n+1)/(12 n^2)) <= hw
    nn = 2
    while Z * math.sqrt((2 * nn + 1) / (12 * nn * nn)) > hw:
        nn += 1
    print(f'  half-width {hw}: about {nreq} runs per method by 1/(6n); exactly {nn}')
    page.show(f'runs for {hw}', nn, 0, section='Worked problems')
page.show('hw at 30', Z * null_se, 3, section='Worked problems')
worst = {}
for hw in (0.10, 0.05):
    nn = 1
    while Z * math.sqrt(1 / (4 * nn)) > hw:
        nn += 1
    worst[hw] = nn
    page.show(f'worst runs for {hw}', nn, 0, section='Worked problems')
assert worst == {0.10: 97, 0.05: 385}, worst
page.show('worst se 30', math.sqrt(1 / 120), 4, section='Worked problems')
page.show('worst hw 30', Z * math.sqrt(1 / 120), 3, section='Worked problems')
# the bound Var(A_hat) <= A(1-A)/min(n1, n2) on the De Jong runs' estimated components, and the limiting case
r_ = np.random.default_rng([54000000, 0])
sims = [a_stat(r_.normal(0, 1, 30), r_.normal(0, 0.01, 30)) for _ in range(20000)]
sd_sim = float(np.std(sims, ddof=1))
print(f'  X ~ N(0,1), Y ~ N(0,0.01^2), 30 each: SD of A-hat {sd_sim:.4f}; null {null_se:.4f}; bound {math.sqrt(1 / 120):.4f}')
page.show('sim sd worst', sd_sim, 3, section='Worked problems')
assert sd_sim <= math.sqrt(1 / 120) + 0.002

# ============================================================= binary outcomes
print('\n== A threshold: SBP >= 130 (and others), men against women')
bin_rows = {}
for thr in (120, 130, 140, 160):
    p1 = float(np.mean(men >= thr))
    p2 = float(np.mean(women >= thr))
    rd = p1 - p2
    rr = p1 / p2
    orr = (p1 / (1 - p1)) / (p2 / (1 - p2))
    d_logit = math.log(orr) * math.sqrt(3) / math.pi
    d_probit = stats.norm.ppf(p1) - stats.norm.ppf(p2)
    bin_rows[thr] = dict(p1=p1, p2=p2, rd=rd, rr=rr, OR=orr, d_logit=d_logit, d_probit=d_probit,
                         nnt=(1 / rd if rd != 0 else float('inf')))
    print(f'  {thr}: p {p1:.4f} {p2:.4f}; RD {rd:.4f}; RR {rr:.3f}; OR {orr:.3f}; logit d {d_logit:.3f}; '
          f'probit d {d_probit:.3f}; 1/RD {1 / rd:.1f}')
OUT['binary'] = bin_rows
sec = 'Effect sizes for a yes-or-no outcome'
b = bin_rows[130]
page.show('p1 130', b['p1'] * 100, 1, section=sec)
page.show('p2 130', b['p2'] * 100, 1, section=sec)
page.show('rd 130', b['rd'] * 100, 1, section=sec)
page.show('rr 130', b['rr'], 3, section=sec)
page.show('or 130', b['OR'], 3, section=sec)
page.show('nnt 130', b['nnt'], 0, section=sec)
page.show('pi/sqrt3', math.pi / math.sqrt(3), 3, section=sec)
for thr, b in bin_rows.items():
    page.show(f'logit d {thr}', b['d_logit'], 3, section=sec)
    page.show(f'probit d {thr}', b['d_probit'], 3, section=sec)
    page.show(f'or {thr}', b['OR'], 2, section=sec)

# ============================================================= r, R^2 and eta^2
print('\n== d and the point-biserial correlation; eta^2 and its bias (age groups)')
yall = np.concatenate([men, women])
xind = np.concatenate([np.ones(n1), np.zeros(n2)])
r_pb = float(np.corrcoef(xind, yall)[0, 1])
r_from_d = d / math.sqrt(d * d + m / nt)
assert abs(r_pb - r_from_d) < 1e-12
print(f'  r_pb {r_pb:.4f} = d / sqrt(d^2 + m/nt) {r_from_d:.4f}; r^2 {r_pb ** 2:.5f}')
page.show('r_pb', r_pb, 4, section='Effect sizes in the linear model')
page.show('r2 %', r_pb ** 2 * 100, 2, section='Effect sizes in the linear model')
# age groups
grp = np.where(pop.age < 40, 0, np.where(pop.age < 60, 1, 2))
yy = pop.sbp.to_numpy()
mu = yy.mean()
ss_b = sum(np.sum(grp == j) * (yy[grp == j].mean() - mu) ** 2 for j in range(3))
ss_t = np.sum((yy - mu) ** 2)
eta2_pop = ss_b / ss_t
sizes = [int(np.sum(grp == j)) for j in range(3)]
gmeans = [yy[grp == j].mean() for j in range(3)]
print(f'  population eta^2 {eta2_pop:.4f}; group sizes {sizes}; means {np.round(gmeans, 2)}')
page.show('eta2 pop', eta2_pop, 3, section='Effect sizes in the linear model')
# with equal group weights, the target of samples with equal group sizes
gm_eq = np.array([yy[grp == j].mean() for j in range(3)])
between_eq = float(np.mean((gm_eq - gm_eq.mean()) ** 2))
within_eq = float(np.mean([np.var(yy[grp == j]) for j in range(3)]))
eta2_eq = between_eq / (between_eq + within_eq)
print(f'  equal-weight population eta^2 {eta2_eq:.4f}; within SDs {[round(float(np.std(yy[grp == j])), 2) for j in range(3)]}')
page.show('eta2 eq', eta2_eq, 3, section='Effect sizes in the linear model')
for j in range(3):
    page.show(f'age sd {j}', float(np.std(yy[grp == j])), 1, section='Effect sizes in the linear model')
page.show('age mean diff', gm_eq[2] - gm_eq[0], 1, section='What the labels mean')
OUT['eta2_eq'] = eta2_eq
for v in sizes:
    page.show('group size', v, 0, section='Effect sizes in the linear model')
# d between the oldest and youngest groups
d_age, _, _, _ = smd(yy[grp == 2], yy[grp == 0])
page.show('d age', d_age, 2, section='Effect sizes in the linear model')
eta_rows = {}
for nn in (5, 10, 30):
    e_eta, e_eps = [], []
    for s in range(30):
        r = np.random.default_rng([53000000, nn, s])
        samp = [r.choice(yy[grp == j], size=(2000, nn)) for j in range(3)]
        allv = np.concatenate(samp, axis=1)
        gm = allv.mean(axis=1, keepdims=True)
        ssb = sum(nn * (sj.mean(axis=1, keepdims=True) - gm) ** 2 for sj in samp).ravel()
        sst = ((allv - gm) ** 2).sum(axis=1)
        ssw = sst - ssb
        N = 3 * nn
        eta = ssb / sst
        eps = (ssb - 2 * ssw / (N - 3)) / sst
        e_eta.append(eta.mean())
        e_eps.append(eps.mean())
    eta_rows[nn] = (med_iqr(e_eta), med_iqr(e_eps))
    assert abs(eta_rows[nn][1][0] - eta2_eq) < 0.003
    print(f'  {nn} per group: mean eta^2 {eta_rows[nn][0]}, mean epsilon^2 {eta_rows[nn][1]}')
OUT['eta'] = eta_rows
for nn, (ee, ep) in eta_rows.items():
    page.show(f'eta {nn}', ee[0], 3, section='Effect sizes in the linear model')
    page.show(f'eps {nn}', ep[0], 3, section='Effect sizes in the linear model')

# ============================================================= worked problem: a shift of 3 mm Hg
w3 = women - 3.0
d3, _, _, _ = smd(men, w3)
A3 = a_stat(men, w3)
A3_norm = stats.norm.cdf((men.mean() - w3.mean()) / math.sqrt(s1 ** 2 + s2 ** 2))
print(f'  shift women by -3: d {d3:.4f} (rise {d3 - d:.4f}), A {A3:.4f} (rise {A3 - A_pop:.4f}), normal {A3_norm:.4f}')
sec = 'Worked problems'
page.show('shift d rise', 3 / sp, 3, section=sec)
page.show('shift d', d3, 3, section=sec)
page.show('shift A', A3, 3, section=sec)
page.show('shift A rise', A3 - A_pop, 3, section=sec)
page.show('shift A normal', A3_norm, 3, section=sec)

# ============================================================= worked problem: paired readings
print('\n== Paired: first against third systolic reading')
dd_ = descdata.nhanes_describe()
dd_ = dd_[dd_.bmi.notna()]
both = dd_[dd_.sbp1.notna() & dd_.sbp3.notna()]
r1, r3 = both.sbp1.to_numpy(float), both.sbp3.to_numpy(float)
dif = r1 - r3
npair = len(dif)
dz = dif.mean() / dif.std(ddof=1)
sav = math.sqrt((r1.var(ddof=1) + r3.var(ddof=1)) / 2)
dav = dif.mean() / sav
rho = float(np.corrcoef(r1, r3)[0, 1])
pred = dav / math.sqrt(2 * (1 - rho))
print(f'  {npair} adults; mean diff {dif.mean():.3f}; sd diff {dif.std(ddof=1):.3f}; d_z {dz:.3f}; d_av {dav:.4f}; '
      f'rho {rho:.4f}; d_av/sqrt(2(1-rho)) {pred:.3f}')
OUT['paired'] = dict(n=npair, mean=dif.mean(), dz=dz, dav=dav, rho=rho)
sec = 'Worked problems'
page.show('pairs', npair, 0, section=sec)
page.show('pair mean', dif.mean(), 2, section=sec)
page.show('pair sd', dif.std(ddof=1), 2, section=sec)
page.show('dz', dz, 3, section=sec)
page.show('dav', dav, 3, section=sec)
page.show('rho', rho, 3, section=sec)
page.show('sav', sav, 2, section=sec)

with open(HERE / 'data' / 'effect-sizes.json', 'w', encoding='utf-8') as f:
    json.dump(OUT, f, indent=1, default=float)
page.done()
