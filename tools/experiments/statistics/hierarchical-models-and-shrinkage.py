"""Numbers for the library article hierarchical-models-and-shrinkage (Statistics / Bayesian Inference).

Needs the system Python (NumPy, SciPy, pandas for the NCHS, Census and NHANES loaders). About 1 to 2 minutes
once the data are cached (the James-Stein simulation is most of it).

Data (existing pinned loaders; nothing new is downloaded)
- Weekly deaths from malignant neoplasms (C00-C97) by jurisdiction of occurrence, MMWR weeks of 2014-2019
  (313 weeks), NCHS "Weekly Counts of Deaths by State and Select Causes, 2014-2019" (data.cdc.gov 3yf8-kanr),
  through ../applied-statistics/distdata.weekly_deaths(), which pins the parsed table by SHA-256. New York
  and New York City are added to give the state of New York; the United States and Puerto Rico rows are
  dropped, leaving the 50 states and the District of Columbia. NCHS suppresses weekly counts of 1 to 9;
  Alaska has 3 such weeks and Wyoming 8. No window used here contains a suppressed week, and the six-year
  rates count each suppressed week as 5 deaths (the bounds 1 and 9 are reported). No count of 9 or fewer
  is printed or published.
- Resident population on July 1 of each year, Census Bureau Vintage 2019 (nst-est2019-alldata.csv), through
  ../data-science/dsdata.census_2019(), pinned by SHA-256. Person-time of a week = population of its MMWR
  year x 7/365.25.
- NHANES 2017-2018: hypertension (2017 ACC/AHA definition) of the 5,182 adults of
  ../applied-statistics/proportions.nhanes_bp_status(), rebuilt here with respondent numbers to add
  race and Hispanic origin (DEMO_J RIDRETH3) and checked row by row against it.

What is computed
1. Crude cancer death rates of the 51 areas over the six years; the gamma-Poisson empirical Bayes fit for
   one 4-week window (seed 1) and the table of the article; the windows of 1, 4, 13 and 52 weeks over 30
   seeds: total squared error of raw, empirical Bayes and pooled rates against the six-year rates (with the
   window removed), median and interquartile range; the shrinkage factor of Wyoming and of California; the
   winner's curse for the highest raw rate.
2. NHANES: 36 cells (age group x sex x race and Hispanic origin), samples of 400 and 1,000 adults
   (30 seeds): raw cell proportions, beta-binomial empirical Bayes toward one mean, and the normal
   hierarchical model toward the age-group means; squared error against the cell proportions of all 5,182.
3. James-Stein: exact risks from E[1/S] (S noncentral chi-squared, by quadrature), simulated risks of the MLE,
   the James-Stein estimators toward 0 and toward the mean, and the positive-part rule (30 seeds x 2,000
   replicates); the empirical Bayes risk N B + 3(1 - B) of Efron and Hastie's (7.14), simulated.
4. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page. Writes
data/hierarchical-models-and-shrinkage.json for the figure script.

Run: python tools/experiments/statistics/hierarchical-models-and-shrinkage.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE.parent / 'data-science'))
sys.path.insert(0, str(HERE))
import distdata  # noqa: E402
import dsdata  # noqa: E402
import proportions as pr  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

page = Page('hierarchical-models-and-shrinkage', allow_missing='--draft' in sys.argv)
show = page.show
OUT = {}


def ctx(label, snippet):
    """an exact snippet (a table row) built from computed values must be on the page."""
    page.count += 1
    print(f'  {label}: {snippet}')
    if page.body is not None and snippet not in page.body:
        page.missing.append((label, snippet, 'snippet not on the page'))


def median_iqr(v):
    q = np.percentile(np.asarray(v, float), [25, 50, 75])
    return q[1], q[0], q[2]


# =============================================================================================
print('1. State cancer death rates')
w = distdata.weekly_deaths()
w = w[~w.state.isin(['United States', 'Puerto Rico'])].copy()
w.loc[w.state == 'New York City', 'state'] = 'New York'
w = (w.groupby(['state', 'year', 'week'], as_index=False)
     .agg(cancer=('cancer', lambda s: s.sum(min_count=len(s)))))
w = w.sort_values(['state', 'year', 'week']).reset_index(drop=True)
STATES = sorted(w.state.unique())
assert len(STATES) == 51
cen = dsdata.census_2019()
POP = {s: {y: float(cen.loc[cen.NAME == s, f'POPESTIMATE{y}'].iloc[0]) for y in range(2014, 2020)}
       for s in STATES}
keys = w[w.state == STATES[0]][['year', 'week']].to_numpy()
W = len(keys)
assert W == 313
D = np.full((51, W), np.nan)
T = np.zeros((51, W))
for i, s in enumerate(STATES):
    sub = w[w.state == s]
    assert (sub[['year', 'week']].to_numpy() == keys).all()
    D[i] = sub.cancer.to_numpy(float)
    T[i] = [POP[s][int(y)] * 7 / 365.25 for y in keys[:, 0]]
SUPP = np.isnan(D)
nsupp = SUPP.sum(1)
assert {STATES[i]: int(nsupp[i]) for i in np.where(nsupp)[0]} == {'Alaska': 3, 'Wyoming': 8}
reported = ~SUPP.any(0)
PER = 1e5        # rates per 100,000 person-years


def six_year(mask_weeks, fill=5.0):
    """rate over the weeks in mask_weeks, suppressed weeks counted as `fill` deaths."""
    d = np.where(SUPP, fill, D)[:, mask_weeks].sum(1)
    return d / T[:, mask_weeks].sum(1)


allw = np.ones(W, bool)
truth_all = six_year(allw)
lo_b, hi_b = six_year(allw, 1.0), six_year(allw, 9.0)
iWY, iAK, iCA, iUT, iME = (STATES.index(s) for s in ('Wyoming', 'Alaska', 'California', 'Utah', 'Maine'))
dev = max(abs(hi_b[iWY] / truth_all[iWY] - 1), abs(lo_b[iWY] / truth_all[iWY] - 1))
print(f'  six-year rates per 100,000: {truth_all.min()*PER:.1f} ({STATES[int(truth_all.argmin())]}) to '
      f'{truth_all.max()*PER:.1f} ({STATES[int(truth_all.argmax())]}); national (all 51) '
      f'{np.where(SUPP, 5, D).sum()/T.sum()*PER:.1f}; Wyoming bound effect {dev*100:.2f}%')
show('lowest six-year rate', truth_all.min() * PER, 1, near='Utah')
show('highest six-year rate', truth_all.max() * PER, 1, near='West Virginia')
assert STATES[int(truth_all.argmin())] == 'Utah' and STATES[int(truth_all.argmax())] == 'West Virginia'
national = np.where(SUPP, 5, D).sum() / T.sum()
show('national six-year rate', national * PER, 1, near='all 51 areas together')
show('Wyoming suppression bound %', dev * 100, 1, near='Wyoming')
popsum19 = {s: POP[s][2019] for s in STATES}
print(f'  populations 2019: Wyoming {POP["Wyoming"][2019]:,.0f}, California {POP["California"][2019]:,.0f}')
show('Wyoming pop 2019', POP['Wyoming'][2019], 0, near='Wyoming')
show('California pop 2019', POP['California'][2019], 0, near='California')
sdlog = float(np.std(np.log(truth_all), ddof=1))


def eb_gamma_poisson(d, t):
    """marginal maximum likelihood of (a, b) in d_i ~ Poisson(t_i lam_i), lam_i ~ Gamma(a, rate b):
    the marginal of d_i is negative binomial; maximized over (ln a, ln b) by BFGS with the exact score."""
    def nll(p):
        a, b = np.exp(p)
        return -float(np.sum(special.gammaln(a + d) - special.gammaln(a) - special.gammaln(d + 1)
                             + a * np.log(b / (b + t)) + d * np.log(t / (b + t))))

    def grad(p):
        a, b = np.exp(p)
        ga = np.sum(special.digamma(a + d) - special.digamma(a) + np.log(b / (b + t)))
        gb = np.sum(a / b - (a + d) / (b + t))
        return -np.array([ga * a, gb * b])
    m = d.sum() / t.sum()
    best = None
    for a0 in (5.0, 20.0, 80.0):
        r = optimize.minimize(nll, [math.log(a0), math.log(a0 / m)], jac=grad, method='BFGS',
                              options=dict(gtol=1e-8, maxiter=2000))
        if best is None or r.fun < best.fun:
            best = r
    a, b = np.exp(best.x)
    assert np.all(np.abs(grad(best.x)) < 1e-3), grad(best.x)
    return float(a), float(b), -float(best.fun)


def window(s0, L):
    d = D[:, s0:s0 + L].sum(1)
    t = T[:, s0:s0 + L].sum(1)
    mask = np.ones(W, bool)
    mask[s0:s0 + L] = False
    return d, t, six_year(mask)


def starts_for(L):
    return [s for s in range(W - L + 1) if reported[s:s + L].all()]


# --- the illustrative window: 4 weeks, seed 1
L0 = 4
st4 = starts_for(L0)
s_ill = int(np.random.default_rng(1).choice(st4))
d, t, tr = window(s_ill, L0)
a, b, ll = eb_gamma_poisson(d, t)
raw = d / t
post = (a + d) / (b + t)
B = b / (b + t)
prior_mean = a / b
pooled = d.sum() / t.sum()
yr, wk = keys[s_ill]
print(f'  illustrative window: start MMWR {yr} week {wk} (index {s_ill}), 4 weeks; a {a:.2f}, b {b:,.0f} '
      f'person-years; prior mean {prior_mean*PER:.1f}; prior sd {math.sqrt(a)/b*PER:.1f}; pooled {pooled*PER:.1f}')
assert d.min() > 9
show('window year', int(yr), 0, thousands=False, near='week')
show('window week', int(wk), 0, near='week')
show('a hat', a, 1, near='a')
show('b hat (person-years)', b, 0, near='person-years')
show('prior mean', prior_mean * PER, 1, near='prior mean')
show('prior sd', math.sqrt(a) / b * PER, 1, near='standard deviation')
show('pooled window rate', pooled * PER, 1, near='pooled')
order = np.argsort(t)
rows = list(order[:5]) + list(order[-2:])
tab = []
for i in rows:
    tab.append((STATES[i], int(d[i]), t[i], raw[i] * PER, B[i], post[i] * PER, tr[i] * PER))
    print(f'    {STATES[i]:<22} deaths {int(d[i]):>5} person-yrs {t[i]:>12,.0f} raw {raw[i]*PER:6.1f} '
          f'B {B[i]:.3f} EB {post[i]*PER:6.1f} six-year {tr[i]*PER:6.1f}')
    ctx(f'row {STATES[i]}', f'| {STATES[i]} | {int(d[i]):,} | {fmt(raw[i]*PER, 1)} | {fmt(B[i], 3)} | '
        f'{fmt(post[i]*PER, 1)} | {fmt(tr[i]*PER, 1)} |')
sse = lambda x: float(np.sum((x - tr) ** 2) * PER ** 2)  # noqa: E731
sse_raw, sse_eb, sse_pool = sse(raw), sse(post), sse(np.full(51, pooled))
print(f'  SSE (per 100,000 squared): raw {sse_raw:,.0f}, EB {sse_eb:,.0f}, pooled {sse_pool:,.0f}')
show('ill SSE raw', sse_raw, 0, near='raw')
show('ill SSE EB', sse_eb, 0, near='partial pooling')
show('ill SSE pooled', sse_pool, 0, near='pooled')
small10 = order[:10]
# the prior mean against the unweighted mean of the 51 raw rates
unw = float(np.mean(raw)) * PER
print(f'  unweighted mean of raw rates {unw:.1f} (prior mean {prior_mean*PER:.1f})')
assert abs(unw - prior_mean * PER) < 1.0
show('unweighted mean', unw, 1, near='unweighted average')
# areas whose empirical Bayes rate is closer to the six-year rate than the raw rate (figure caption)
closer = np.abs(post - tr) < np.abs(raw - tr)
print(f'  closer: {int(closer[small10].sum())} of the 10 smallest, {int(closer.sum())} of 51')
assert int(closer[small10].sum()) == 7 and int(closer.sum()) == 27
OUT['window_closer'] = [int(closer[small10].sum()), int(closer.sum())]
OUT['window'] = dict(start=[int(yr), int(wk)], a=a, b=b, states=STATES, d=d.tolist(), t=t.tolist(),
                     raw=(raw * PER).tolist(), eb=(post * PER).tolist(), truth=(tr * PER).tolist(),
                     prior_mean=prior_mean * PER)

# --- 30 seeds for each window length
res = {}
for L in (1, 4, 13, 52):
    st = starts_for(L)
    rr, rs, rp, BW, BC, cur_raw, cur_eb, nwin = [], [], [], [], [], [], [], len(st)
    starts_drawn = []
    for seed in range(1, 31):
        s0 = int(np.random.default_rng(seed).choice(st))      # with replacement across seeds
        starts_drawn.append(s0)
        d, t, tr = window(s0, L)
        a_, b_, _ = eb_gamma_poisson(d, t)
        raw_, post_ = d / t, (a_ + d) / (b_ + t)
        pooled_ = d.sum() / t.sum()
        e = lambda x: float(np.sum((x - tr) ** 2))  # noqa: E731
        es = lambda x: float(np.sum((x[small10] - tr[small10]) ** 2))  # noqa: E731
        rr.append(e(post_) / e(raw_))
        rs.append(es(post_) / es(raw_))
        rp.append(e(np.full(51, pooled_)) / e(raw_))
        BW.append(b_ / (b_ + t[iWY]))
        BC.append(b_ / (b_ + t[iCA]))
        top = int(np.argmax(raw_))
        cur_raw.append((raw_[top] - tr[top]) * PER)
        cur_eb.append((post_[top] - tr[top]) * PER)
    res[L] = dict(ratio=median_iqr(rr), small=median_iqr(rs), pool=median_iqr(rp), BW=median_iqr(BW),
                  BC=median_iqr(BC), cur_raw=median_iqr(cur_raw), cur_eb=median_iqr(cur_eb), nwin=nwin,
                  wins=sum(1 for v in rr if v < 1), distinct=len(set(starts_drawn)),
                  pool_min=min(rp))
    assert min(rp) > 1                     # complete pooling worse than raw in every window
    r = res[L]
    print(f'  L={L:>2} ({nwin} windows): EB/raw SSE {r["ratio"][0]:.3f} ({r["ratio"][1]:.3f}, {r["ratio"][2]:.3f}); '
          f'small ten {r["small"][0]:.3f} ({r["small"][1]:.3f}, {r["small"][2]:.3f}); pooled/raw '
          f'{r["pool"][0]:.2f}; B Wyoming {r["BW"][0]:.3f}, California {r["BC"][0]:.4f}; EB better in {r["wins"]}/30; '
          f'top state raw-truth {r["cur_raw"][0]:.1f} ({r["cur_raw"][1]:.1f}, {r["cur_raw"][2]:.1f}), '
          f'EB-truth {r["cur_eb"][0]:.1f} ({r["cur_eb"][1]:.1f}, {r["cur_eb"][2]:.1f})')
    for k, places in (('ratio', 3), ('small', 3)):
        m, q1, q3 = r[k]
        show(f'L{L} {k} median', m, places, near='|')
        show(f'L{L} {k} q1', q1, places, near='|')
        show(f'L{L} {k} q3', q3, places, near='|')
    show(f'L{L} B Wyoming', r['BW'][0], 3, near='|')
    show(f'L{L} B California', r['BC'][0], 4, near='|')
OUT['lengths'] = {str(L): {k: list(v) if isinstance(v, tuple) else v for k, v in r.items()} for L, r in res.items()}
r4 = res[4]
show('L4 wins', r4['wins'], 0, near='of the 30')
show('L1 wins', res[1]['wins'], 0, near='of the 30')
show('L4 pooled ratio', r4['pool'][0], 1, near='Complete pooling')
for k in ('cur_raw', 'cur_eb'):
    m, q1, q3 = r4[k]
    show(f'L4 {k} median', m, 1, near='highest')
    show(f'L4 {k} q1', q1, 1, near='highest')
    show(f'L4 {k} q3', q3, 1, near='highest')

# =============================================================================================
print('\n2. NHANES hypertension in 36 cells')
demo = sd.read_xpt('DEMO_J.xpt')
bpx = sd.read_xpt('BPX_J.xpt')
bpq = sd.read_xpt('BPQ_J.xpt')
m = (bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR', 'RIDEXPRG', 'RIDRETH3']], on='SEQN')
     .merge(bpq[['SEQN', 'BPQ050A']], on='SEQN', how='left'))
A = m[(m.RIDAGEYR >= 18) & (m.RIDEXPRG != 1)].copy()
A['sbp'] = A[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True)
A['dbp'] = A[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True)
A = A[A.sbp.notna() & A.dbp.notna()].reset_index(drop=True)
A['htn'] = ((A.sbp >= 130) | (A.dbp >= 80) | (A.BPQ050A == 1)).astype(int)
ref = pr.nhanes_bp_status()
assert len(A) == len(ref) == 5182 and (A.htn.to_numpy() == ref.htn.to_numpy()).all()
RACES = [1, 2, 3, 4, 6, 7]
RACE_NAMES = ['Mexican American', 'Other Hispanic', 'Non-Hispanic White', 'Non-Hispanic Black',
              'Non-Hispanic Asian', 'Other race, including multiracial']
A['ag'] = np.select([A.RIDAGEYR <= 39, A.RIDAGEYR <= 59], [0, 1], 2)
A['cell'] = A.ag * 12 + (A.RIAGENDR.astype(int) - 1) * 6 + A.RIDRETH3.map({r: k for k, r in enumerate(RACES)})
G = 36
cnt = np.bincount(A.cell, minlength=G)
hits = np.bincount(A.cell, weights=A.htn, minlength=G)
truth_c = hits / cnt
age_of = np.arange(G) // 12
print(f'  cell sizes {cnt.min()} to {cnt.max()}; proportions {truth_c.min():.3f} to {truth_c.max():.3f}')
assert cnt.min() > 9
show('cell size min', int(cnt.min()), 0, near='cells')
show('cell size max', int(cnt.max()), 0, near='cells')
show('cell prop min', truth_c.min(), 3, near='cells')
show('cell prop max', truth_c.max(), 3, near='cells')


def eb_beta_binomial(x, n):
    def nll(p):
        a, c = np.exp(p)
        return -float(np.sum(special.betaln(a + x, c + n - x) - special.betaln(a, c)))
    r = optimize.minimize(nll, [0.0, 0.0], method='Nelder-Mead',
                          options=dict(xatol=1e-11, fatol=1e-13, maxiter=40000))
    return np.exp(r.x)


def eb_normal_groups(y, s2, grp, ngrp):
    """theta_g ~ normal(mu_{grp(g)}, tau^2), y_g ~ normal(theta_g, s2_g); marginal ML of mu and tau^2.
    Returns posterior means, tau^2, mus."""
    def prof(tau2):
        wgt = 1 / (s2 + tau2)
        mus = np.array([np.sum(wgt[grp == k] * y[grp == k]) / np.sum(wgt[grp == k]) for k in range(ngrp)])
        r = y - mus[grp]
        return -0.5 * float(np.sum(np.log(s2 + tau2) + r * r / (s2 + tau2))), mus
    best = optimize.minimize_scalar(lambda q: -prof(q)[0], bounds=(0.0, 1.0), method='bounded',
                                    options=dict(xatol=1e-12))
    tau2 = float(best.x)
    if prof(0.0)[0] >= prof(tau2)[0]:
        tau2 = 0.0
    mus = prof(tau2)[1]
    Bg = s2 / (s2 + tau2)
    return mus[grp] + (1 - Bg) * (y - mus[grp]), tau2, mus


nh = {}
for n in (400, 1000):
    r_bb, r_ng, r_n1, r_bb_small = [], [], [], []
    for seed in range(1, 31):
        idx = np.random.default_rng(seed).choice(len(A), n, replace=False)
        s = A.iloc[idx]
        x = np.bincount(s.cell, weights=s.htn, minlength=G)
        mm = np.bincount(s.cell, minlength=G)
        ok = mm > 0
        rawc = x[ok] / mm[ok]
        aa, cc = eb_beta_binomial(x[ok], mm[ok])
        bb = (aa + x[ok]) / (aa + cc + mm[ok])
        # normal model toward age-group means, variance from the sample age-group proportion
        pa = np.array([x[age_of == k].sum() / mm[age_of == k].sum() for k in range(3)])
        s2 = (pa * (1 - pa))[age_of[ok]] / mm[ok]
        ng, tau2_age, _ = eb_normal_groups(rawc, s2, age_of[ok], 3)
        # the same normal model and the same variances, with ONE common mean: isolates the center
        n1, tau2_one, _ = eb_normal_groups(rawc, s2, np.zeros(int(ok.sum()), int), 1)
        assert tau2_one > tau2_age, (n, seed)
        # beta-binomial spread: one share (a + c) against the fit within each age group
        ac_age = [sum(eb_beta_binomial(x[ok][age_of[ok] == k], mm[ok][age_of[ok] == k])) for k in range(3)]
        assert aa + cc < min(ac_age), (n, seed, aa + cc, ac_age)
        tc = truth_c[ok]
        e = lambda v: float(np.sum((v - tc) ** 2))  # noqa: E731
        r_bb.append(e(bb) / e(rawc))
        r_ng.append(e(ng) / e(rawc))
        r_n1.append(e(n1) / e(rawc))
        sm = mm[ok] < np.median(mm[ok])
        r_bb_small.append(float(np.sum((ng[sm] - tc[sm]) ** 2) / np.sum((rawc[sm] - tc[sm]) ** 2)))
    nh[n] = dict(bb=median_iqr(r_bb), ng=median_iqr(r_ng), n1=median_iqr(r_n1), ngs=median_iqr(r_bb_small),
                 ng_half=sum(1 for v in r_ng if v < 0.5))
    print(f'  n {n}: beta-binomial/raw {nh[n]["bb"][0]:.3f} ({nh[n]["bb"][1]:.3f}, {nh[n]["bb"][2]:.3f}); '
          f'normal one mean/raw {nh[n]["n1"][0]:.3f} ({nh[n]["n1"][1]:.3f}, {nh[n]["n1"][2]:.3f}); '
          f'normal by age/raw {nh[n]["ng"][0]:.3f} ({nh[n]["ng"][1]:.3f}, {nh[n]["ng"][2]:.3f}); '
          f'small half {nh[n]["ngs"][0]:.3f}; age model below 1/2 in {nh[n]["ng_half"]}/30')
    for k in ('bb', 'n1', 'ng'):
        mq = nh[n][k]
        for lab, v in zip(('median', 'q1', 'q3'), mq):
            show(f'nhanes {n} {k} {lab}', v, 3, near='|')

# one sample of 400 (seed 1) in detail: the two cells of Non-Hispanic Asian adults 18-39
idx = np.random.default_rng(1).choice(len(A), 400, replace=False)
s = A.iloc[idx]
x = np.bincount(s.cell, weights=s.htn, minlength=G)
mm = np.bincount(s.cell, minlength=G)
OUT['nhanes_seed1'] = dict(x=x.tolist(), m=mm.tolist(), truth=truth_c.tolist())

# =============================================================================================
print('\n3. James-Stein')


def inv_mean_ncx2(r, lam):
    """E[1/S] for S noncentral chi-squared with r degrees of freedom and noncentrality lam (r >= 3)."""
    if lam == 0:
        return 1 / (r - 2)
    f = lambda u: stats.ncx2.pdf(u, r, lam) / u  # noqa: E731
    return integrate.quad(f, 0, np.inf, limit=400, epsabs=0, epsrel=1e-11)[0]


assert abs(inv_mean_ncx2(10, 1e-12) - 1 / 8) < 1e-6


def inv_mean_series(r, lam):
    """the same by the Poisson mixture: sum_j Poisson(j; lam/2) / (r + 2j - 2)."""
    tot, j, w = 0.0, 0, math.exp(-lam / 2)
    while True:
        term = w / (r + 2 * j - 2)
        tot = math.fsum([tot, term])
        if j > lam and term < 1e-17:
            return tot
        j += 1
        w *= (lam / 2) / j


for rr_, ll_ in ((10, 2.5), (9, 10.0), (10, 40.0), (3, 7.0)):
    assert abs(inv_mean_ncx2(rr_, ll_) - inv_mean_series(rr_, ll_)) < 1e-9
N = 10
base = np.linspace(-1, 1, N)
base = base / np.sqrt(np.sum(base ** 2))          # unit vector with mean zero
JS_ROWS = []
for norm2 in (0, 2.5, 10, 40):
    th = base * math.sqrt(norm2)
    # exact risks: toward 0 (r = N), toward the mean (r = N - 1; mean of theta is 0, so P theta = theta)
    R0 = N - (N - 2) ** 2 * inv_mean_ncx2(N, norm2)
    Rm = N - (N - 3) ** 2 * inv_mean_ncx2(N - 1, norm2)
    sims = {'mle': [], 'js0': [], 'jsm': [], 'jsm+': []}
    for seed in range(1, 31):
        rng = np.random.default_rng(seed)
        X = th + rng.standard_normal((2000, N))
        S0 = np.sum(X ** 2, 1)
        xb = X.mean(1, keepdims=True)
        Sm = np.sum((X - xb) ** 2, 1)
        js0 = (1 - (N - 2) / S0)[:, None] * X
        cm = 1 - (N - 3) / Sm
        jsm = xb + cm[:, None] * (X - xb)
        jsp = xb + np.maximum(cm, 0)[:, None] * (X - xb)
        for k, est in (('mle', X), ('js0', js0), ('jsm', jsm), ('jsm+', jsp)):
            sims[k].append(float(np.mean(np.sum((est - th) ** 2, 1))))
    row = dict(norm2=norm2, R0=R0, Rm=Rm, **{k: median_iqr(v) for k, v in sims.items()})
    JS_ROWS.append(row)
    print(f'  |theta|^2 {norm2:>4}: exact JS0 {R0:.3f}, JSmean {Rm:.3f}; simulated MLE {row["mle"][0]:.3f}, '
          f'JS0 {row["js0"][0]:.3f} ({row["js0"][1]:.3f}, {row["js0"][2]:.3f}), JSm {row["jsm"][0]:.3f}, '
          f'JSm+ {row["jsm+"][0]:.3f} ({row["jsm+"][1]:.3f}, {row["jsm+"][2]:.3f})')
    tag = f'| {norm2:g} |'
    ctx(f'JS row {norm2}', f'| {norm2:g} | {fmt(R0, 2)} | {fmt(row["js0"][0], 2)} | {fmt(Rm, 2)} | '
        f'{fmt(row["jsm"][0], 2)} | {fmt(row["jsm+"][0], 2)} | {fmt(row["mle"][0], 2)} |')
OUT['js'] = [{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()} for r in JS_ROWS]
assert abs(JS_ROWS[0]['R0'] - 2) < 1e-6 and abs(JS_ROWS[0]['Rm'] - 3) < 1e-6
# risk curve for the figure
OUT['js_curve'] = [(q, N - (N - 2) ** 2 * inv_mean_ncx2(N, q)) for q in np.linspace(0, 60, 61)]

# empirical Bayes risk (Efron and Hastie 2016, eq. 7.14): N = 20, A = 1 -> N B + 3 (1 - B) = 11.5
Nb, Ab = 20, 1.0
Bw = Ab / (Ab + 1)                 # Efron and Hastie's B: the weight on x - M
ebr = []
for seed in range(1, 31):
    rng = np.random.default_rng(1000 + seed)
    th = rng.normal(0.0, math.sqrt(Ab), (2000, Nb))     # M = 0, but M is estimated by the mean
    X = th + rng.standard_normal((2000, Nb))
    xb = X.mean(1, keepdims=True)
    Sm = np.sum((X - xb) ** 2, 1)
    est = xb + (1 - (Nb - 3) / Sm)[:, None] * (X - xb)
    ebr.append(float(np.mean(np.sum((est - th) ** 2, 1))))
m_eb = median_iqr(ebr)
print(f'  empirical Bayes risk N=20, A=1: formula {Nb*Bw + 3*(1-Bw):.2f}, Bayes {Nb*Bw:.0f}, simulated median '
      f'{m_eb[0]:.3f} ({m_eb[1]:.3f}, {m_eb[2]:.3f})')
show('EB risk sim median', m_eb[0], 2, near='simulat')
show('EB risk sim q1', m_eb[1], 2, near='simulat')
show('EB risk sim q3', m_eb[2], 2, near='simulat')

# =============================================================================================
print('\n4. Worked problems')
# Problem 1: Wyoming by hand in the illustrative window
dW, tW = OUT['window']['d'][iWY], OUT['window']['t'][iWY]
BW1 = b / (b + tW)
print(f'  Wyoming: d {dW:.0f}, t {tW:,.1f}; raw {dW/tW*PER:.1f}; B {BW1:.4f}; EB {(a+dW)/(b+tW)*PER:.1f}; '
      f'= (1-B) raw + B prior mean = {((1-BW1)*dW/tW + BW1*a/b)*PER:.1f}')
show('P1 Wyoming deaths', int(dW), 0, near='Wyoming')
show('P1 Wyoming person-years', tW, 0, near='person-years')
show('P1 Wyoming raw', dW / tW * PER, 1, near='Wyoming')
show('P1 B', BW1, 4, near='B')
show('P1 posterior sd', math.sqrt(a + dW) / (b + tW) * PER, 1, near='standard deviation')
# Problem 2: the James-Stein estimate by hand for five values
y5 = np.array([Fr(21, 10), Fr(-3, 10), Fr(9, 10), Fr(-14, 10), Fr(7, 10)])
S5 = sum(v * v for v in y5)
c5 = 1 - Fr(3, 1) / S5
print(f'  five values: S = {S5} = {float(S5):.2f}; factor {float(c5):.4f}; '
      f'estimates {[round(float(c5 * v), 3) for v in y5]}')
ybar5 = sum(y5) / 5
Sm5 = sum((v - ybar5) ** 2 for v in y5)
cm5 = 1 - Fr(2, 1) / Sm5
print(f'  toward the mean {float(ybar5):.2f}: S = {float(Sm5):.3f}, factor {float(cm5):.4f}, estimates '
      f'{[round(float(ybar5 + cm5*(v - ybar5)), 3) for v in y5]}')
show('P2 S', S5, 2, near='S')
show('P2 factor', c5, 4, near='factor')
for v in y5:
    show(f'P2 est {float(v)}', c5 * v, 3, near='estimates')
show('P2 Sm', Sm5, 3, near='S')
show('P2 cm', cm5, 4, near='factor')
for v in y5:
    show(f'P2 estm {float(v)}', ybar5 + cm5 * (v - ybar5), 3, near='estimates')

# ---- further page checks
print('\nPage checks')
show('weeks', W, 0, near='weeks')
show('Alaska suppressed', 3, 0, near='Alaska has')
show('Wyoming suppressed', 8, 0, near='Wyoming')
show('adults', len(A), 0, near='NHANES')
W_ill = OUT['window']
i_ca = iCA
show('opening Wyoming deaths', int(W_ill['d'][iWY]), 0, near='Wyoming recorded')
show('opening Wyoming raw', W_ill['raw'][iWY], 1, near='Wyoming recorded')
show('opening Wyoming six-year', W_ill['truth'][iWY], 1, near='rest of the six years')
show('opening California deaths', int(W_ill['d'][i_ca]), 0, near='California')
show('opening California raw', W_ill['raw'][i_ca], 1, near='California')
show('opening California six-year', W_ill['truth'][i_ca], 1, near='California')
Bw_ill = b / (b + W_ill['t'][iWY])
show('opening B Wyoming', Bw_ill, 3, near='weight on the center')
show('opening EB Wyoming', W_ill['eb'][iWY], 1, near='moves from')
show('opening B California', b / (b + W_ill['t'][i_ca]), 3, near='California')
show('Alaska raw', W_ill['raw'][iAK], 1, near='Alaska')
show('Alaska truth', W_ill['truth'][iAK], 1, near='Alaska')
show('Alaska EB', W_ill['eb'][iAK], 1, near='Alaska')
for L in (1, 4, 13, 52):
    r = res[L]
    lab = {1: '1 week', 4: '4 weeks', 13: '13 weeks', 52: '52 weeks'}[L]
    ctx(f'window row {L}', f'| {lab} | {r["nwin"]} | {fmt(r["ratio"][0], 3)} ({fmt(r["ratio"][1], 3)} to '
        f'{fmt(r["ratio"][2], 3)}) | {fmt(r["small"][0], 3)} ({fmt(r["small"][1], 3)} to {fmt(r["small"][2], 3)}) | '
        f'{fmt(r["BW"][0], 3)} | {fmt(r["BC"][0], 4)} |')
assert res[52]['BW'][0] < 0.04
show('L1 curse raw', res[1]['cur_raw'][0], 1, near='one-week')
show('L1 curse EB', abs(res[1]['cur_eb'][0]), 1, near='fell short')
assert res[1]['cur_eb'][0] < 0
show('NHANES cells', G, 0, near='cells')
for n in (400, 1000):
    cell = lambda k: f'{fmt(nh[n][k][0], 3)} ({fmt(nh[n][k][1], 3)} to {fmt(nh[n][k][2], 3)})'  # noqa: E731
    ctx(f'nhanes row {n}', f'| {n:,} adults | {cell("bb")} | {cell("n1")} | {cell("ng")} |')
    assert nh[n]['ng'][0] < 0.5 and nh[n]['ng'][0] < nh[n]['n1'][0]
    show(f'nhanes {n} age model below half', nh[n]['ng_half'], 0, near='of the 30')
for L in (1, 4, 13, 52):
    show(f'distinct windows {L}', res[L]['distinct'], 0, near='distinct')
show('pooled ratio min L1', min(res[L]['pool'][0] for L in res), 2, near='Complete pooling')
assert all(res[L]['pool_min'] > 1 for L in res)
show('pooled ratio max', max(res[L]['pool'][0] for L in res), 1, near='for a year')
show('windows total', 30 * len(res), 0, near='Complete pooling')
for n in (400, 1000):
    assert nh[n]['n1'][0] / nh[n]['ng'][0] > 1.9          # 'roughly halved'
# Efron and Hastie's straight line (slope 0.22) at z = 5.29
assert round(5.29 * 0.22, 1) == 1.2
show('linear rule at 5.29', 5.29 * 0.22, 1, near='about')
show('JS mle risk', JS_ROWS[0]['mle'][0], 2, near='9.97')
assert all(abs(rw['mle'][0] - JS_ROWS[0]['mle'][0]) < 1e-12 for rw in JS_ROWS)
assert all(rw['jsm+'][0] <= rw['jsm'][0] + 1e-9 for rw in JS_ROWS)
# problem 1
show('P1 a', a, 2, near='hat a')
show('P1 shape', a + dW, 2, near='Gamma')
show('P1 rate', b + tW, 0, near='Gamma')
show('P1 EB', (a + dW) / (b + tW) * PER, 1, near='estimate is')
show('P1 six-year', W_ill['truth'][iWY], 1, near='six-year rate')
show('P1 gap', W_ill['truth'][iWY] - dW / tW * PER, 1, near='below it')
assert abs(W_ill['truth'][iWY] - W_ill['eb'][iWY]) < math.sqrt(a + dW) / (b + tW) * PER
show('P2 xbar', ybar5, 1, near='bar X')

out = HERE / 'data' / 'hierarchical-models-and-shrinkage.json'
out.write_text(json.dumps(OUT, indent=1), encoding='utf-8')
print(f'\nwrote {out.name} ({out.stat().st_size:,} bytes)')
page.done()
