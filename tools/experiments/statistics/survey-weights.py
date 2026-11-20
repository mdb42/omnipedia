"""Numbers for the library article survey-weights (Study Design, Sampling and Causal Inference).

System Python (NumPy, pandas through ../data-science/psdata.py and ../applied-statistics/probdata.py; the
NHANES 2017-2018 files DEMO_J, BPX_J, BPQ_J, BMX_J, DIQ_J and SMQ_J are pinned by SHA-256 in
../applied-statistics/statdata.py; no new download).

1. An exact small design (N = 4, n = 2, six samples with stated probabilities): inclusion probabilities,
   the Horvitz-Thompson estimator's expectation and variance by enumeration against Theorems 1-3, the
   Sen-Yates-Grundy and Horvitz-Thompson variance estimators, the Hajek estimator's exact bias.
2. NHANES, weighted against unweighted, with the examination weight WTMEC2YR, the masked variance units
   SDMVSTRA/SDMVPSU, Taylor-linearized and delete-one-PSU jackknife standard errors (psdata.taylor_se,
   jackknife_se), design effects and Kish's effective sample sizes: hypertension and mean systolic pressure
   in the 5,182 adults of psdata; body mass index, obesity, diagnosed diabetes and current smoking in the
   5,107 adults of probdata.nhanes_risk(); the relative risk of diabetes for former against never smokers;
   the regression of systolic pressure on age, unweighted (OLS) and weighted (WLS), with linearized and
   jackknife standard errors and the jackknife standard error of the weighted-minus-unweighted contrast.
3. Monte Carlo on a pseudo-population built from NHANES: each of the 5,182 adults copied
   round(WTMEC2YR / 2,000) times. Samples of about 1,000 drawn by race-and-Hispanic-origin x age-group
   strata (18 strata) at NHANES's own relative rates: (a) stratified simple random sampling (fixed size);
   (b) Poisson sampling with the same inclusion probabilities. Seeds 0-29, 2,000 samples per seed; median
   and IQR over seeds. Unweighted mean, Horvitz-Thompson, Hajek, their variances by formula, coverage of
   95% intervals from the linearized variance estimator, Kish's design effect against the true one, and
   the bias of unweighted and weighted regression slopes for three models (the first 500 samples of each seed),
   against the census coefficients and against Proposition 5's exact gap, and for a synthetic outcome for which
   the third model is true (fresh normal errors drawn from the run's generator).
Asserts every number and that the article shows it. About 1.5 minutes.
"""
import math
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'data-science'))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import psdata as ps  # noqa: E402
import probdata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('survey-weights')
SEEDS = range(30)
R = 2000
T15 = 2.131449545559323          # t quantile 0.975 with 15 degrees of freedom (scipy.stats.t.ppf)


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, float), [25, 50, 75])
    return m, q1, q3


def show_mc(label, vals, places, near=None, section=None):
    m, q1, q3 = med_iqr(vals)
    for nm, v in (('median', m), ('q1', q1), ('q3', q3)):
        page.show(f'{label} {nm}', v, places, near=near, section=section)
    return m


try:
    from scipy import stats
    assert abs(stats.t.ppf(0.975, 15) - T15) < 1e-12
except ImportError:
    pass

# ======================================================================= 1. exact small design
y = [Fraction(v) for v in (120, 135, 150, 190)]
ps_ = {(0, 1): Fraction(1, 10), (0, 2): Fraction(1, 10), (0, 3): Fraction(2, 10),
       (1, 2): Fraction(1, 10), (1, 3): Fraction(2, 10), (2, 3): Fraction(3, 10)}
assert sum(ps_.values()) == 1
Nn = 4
pi = [sum(p for s, p in ps_.items() if k in s) for k in range(Nn)]
pikl = {(k, l): sum(p for s, p in ps_.items() if k in s and l in s) for k in range(Nn) for l in range(Nn)}
assert sum(pi) == 2
t = sum(y)
ht = {s: sum(y[k] / pi[k] for k in s) for s in ps_}
E_ht = sum(ps_[s] * ht[s] for s in ps_)
V_ht = sum(ps_[s] * (ht[s] - t) ** 2 for s in ps_)
assert E_ht == t
V_formula = sum((pikl[k, l] - pi[k] * pi[l]) * y[k] * y[l] / (pi[k] * pi[l]) if k != l
                else pi[k] * (1 - pi[k]) * y[k] ** 2 / pi[k] ** 2 for k in range(Nn) for l in range(Nn))
V_syg = -Fraction(1, 2) * sum((pikl[k, l] - pi[k] * pi[l]) * (y[k] / pi[k] - y[l] / pi[l]) ** 2
                              for k in range(Nn) for l in range(Nn) if k != l)
assert V_ht == V_formula == V_syg
for k in range(Nn):
    page.show(f'pi_{k + 1}', pi[k], 1, section='Worked problems')
page.show('total t', t, 0, section='Worked problems')
page.show('V_HT', V_ht, 1, section='Worked problems')
for s in ps_:
    page.show(f'HT on {s}', ht[s], 1, section='Worked problems')
v_syg_hat = {s: -(pikl[s] - pi[s[0]] * pi[s[1]]) / pikl[s] * (y[s[0]] / pi[s[0]] - y[s[1]] / pi[s[1]]) ** 2
             for s in ps_}
v_ht_hat = {s: sum((1 - pi[k]) / pi[k] ** 2 * y[k] ** 2 for k in s)
            + 2 * (pikl[s] - pi[s[0]] * pi[s[1]]) / (pikl[s] * pi[s[0]] * pi[s[1]]) * y[s[0]] * y[s[1]]
            for s in ps_}
assert sum(ps_[s] * v_syg_hat[s] for s in ps_) == V_ht
assert sum(ps_[s] * v_ht_hat[s] for s in ps_) == V_ht
neg = [s for s in ps_ if v_ht_hat[s] < 0]
for s in ps_:
    page.show(f'v_SYG on {s}', v_syg_hat[s], 1, section='Worked problems')
    page.show(f'v_HT on {s}', v_ht_hat[s], 1, section='Worked problems')
page.show('number of negative v_HT', len(neg), 0, section='Worked problems')
# Hajek estimator of the mean on the same design: exact expectation
Ybar4 = t / Nn
hj = {s: sum(y[k] / pi[k] for k in s) / sum(1 / pi[k] for k in s) for s in ps_}
E_hj = sum(ps_[s] * hj[s] for s in ps_)
MSE_hj = sum(ps_[s] * (hj[s] - Ybar4) ** 2 for s in ps_)
V_htmean = V_ht / Nn ** 2
page.show('Ybar4', Ybar4, 2, section='Worked problems')
page.show('E Hajek', E_hj, 2, section='Worked problems')
page.show('Hajek bias', E_hj - Ybar4, 2, section='Worked problems')
page.show('MSE Hajek', MSE_hj, 1, section='Worked problems')
page.show('Var HT/N', V_htmean, 1, section='Worked problems')
for s in ps_:
    page.show(f'Hajek on {s}', hj[s], 1, section='Worked problems')

# ======================================================================= 2. NHANES weighted vs unweighted
P = ps.survey_persons()
w_all = P.w.to_numpy(float)
strat = P.stratum.to_numpy()
psu = P.psu.to_numpy()
elig = P.elig.to_numpy()
risk = probdata.nhanes_risk()
assert len(risk) == 5107
R5107 = P[['seqn']].merge(risk.rename(columns={'SEQN': 'seqn'}), on='seqn', how='left')
d5107 = R5107.diabetes.notna().to_numpy()
assert d5107.sum() == 5107 and (d5107 <= elig).all()


def design_row(name, yv, dom, binary):
    yv = np.where(dom, np.nan_to_num(np.asarray(yv, float)), 0.0)
    yd, wd = yv[dom], w_all[dom]
    n_ = int(dom.sum())
    unw = yd.mean()
    se_unw = math.sqrt(yd.var(ddof=1) / n_)
    est, se_t = ps.taylor_se(yv, w_all, strat, psu, dom)
    _, se_j, _ = ps.jackknife_se(yv, w_all, strat, psu, dom)
    # weighted estimate of the population variance (divisor sum w), SRS variance of a mean of n_
    s2w = math.fsum(wd * (yd - est) ** 2) / math.fsum(wd)
    v_srs = s2w / n_
    deff = se_t ** 2 / v_srs
    kish = n_ * math.fsum(wd ** 2) / math.fsum(wd) ** 2
    return dict(name=name, n=n_, unw=unw, se_unw=se_unw, est=est, se_t=se_t, se_j=se_j, deff=deff,
                kish=kish, neff=n_ / kish, ndes=n_ / deff, lo=est - T15 * se_t, hi=est + T15 * se_t)


rows = []
rows.append(design_row('htn', P.htn.to_numpy(), elig, True))
rows.append(design_row('sbp', P.sbp.to_numpy(), elig, False))
rows.append(design_row('bmi', R5107.bmi.to_numpy(), d5107, False))
rows.append(design_row('obese', R5107.obese.to_numpy(), d5107, True))
rows.append(design_row('diabetes', R5107.diabetes.to_numpy(), d5107, True))
rows.append(design_row('current', (R5107.smoke == 'current').to_numpy(), d5107, True))
rows.append(design_row('never', (R5107.smoke == 'never').to_numpy(), d5107, True))
for r in rows:
    nm = r['name']
    prop = nm in ('htn', 'obese', 'diabetes', 'current', 'never')
    pl = 4 if prop else 2
    anchor = {'htn': 'Hypertension', 'sbp': 'systolic', 'bmi': 'body mass', 'obese': 'Obesity',
              'diabetes': 'diabetes', 'current': 'Current smoking', 'never': 'Never smoked'}[nm]
    page.show(f'{nm} unweighted', r['unw'], pl, near=anchor)
    page.show(f'{nm} weighted', r['est'], pl, near=anchor)
    page.show(f'{nm} taylor se', r['se_t'], pl if prop else 3, near=anchor)
    page.show(f'{nm} deff', r['deff'], 2, near=anchor)
    page.show(f'{nm} kish', r['kish'], 2, near=anchor)
    page.show(f'{nm} lo', r['lo'], pl if prop else 2, near=anchor)
    page.show(f'{nm} hi', r['hi'], pl if prop else 2, near=anchor)
    assert abs(r['se_t'] - r['se_j']) < 0.05 * r['se_t'], (nm, r['se_t'], r['se_j'])
    print(f"   {nm}: n {r['n']}, unw {r['unw']:.4f} (se {r['se_unw']:.4f}), w {r['est']:.4f}, taylor {r['se_t']:.4f},"
          f" jk {r['se_j']:.4f}, deff {r['deff']:.2f}, kish {r['kish']:.2f}, n/deff {r['ndes']:.0f}")
htn_r = rows[0]
page.show('n 5182', htn_r['n'], 0, near='adults')
page.show('kish neff 5182', htn_r['neff'], 0, near='effective')
page.show('htn deff / kish', htn_r['deff'] / htn_r['kish'], 2, near='clustering')
page.show('n 5107', rows[2]['n'], 0, near='adults')
page.show('kish 5107 neff', rows[2]['neff'], 0, near='effective')
page.show('sbp jackknife se', rows[1]['se_j'], 3, near='jackknife')
page.show('sbp unweighted naive se', rows[1]['se_unw'], 3, near='simple random')
# weights summary
w5182 = w_all[elig]
page.show('sum weights 5182', int(round(math.fsum(w5182))), 0, near='sum')
page.show('min w', w5182.min(), 0, near='range')
page.show('max w', w5182.max(), 0, near='range')
cv = w5182.std() / w5182.mean()
page.show('cv weights', cv, 3, near='coefficient of variation')
assert abs(1 + cv ** 2 - htn_r['kish']) < 1e-9

# relative risk: diabetes among former vs never smokers
form = (R5107.smoke == 'former').to_numpy() & d5107
nev = (R5107.smoke == 'never').to_numpy() & d5107
diab = np.nan_to_num(R5107.diabetes.to_numpy(float))
a = int((diab * form).sum()); n_f = int(form.sum())
c_ = int((diab * nev).sum()); n_n = int(nev.sum())
rr_unw = Fraction(a, n_f) / Fraction(c_, n_n)
page.show('RR unweighted', rr_unw, 3, near='relative risk')
page.text('former counts', f'{a}/{n_f:,}', near='former')
page.text('never counts', f'{c_}/{n_n:,}', near='never')


def rr_w(wv):
    pf = math.fsum(wv * diab * form) / math.fsum(wv * form)
    pn = math.fsum(wv * diab * nev) / math.fsum(wv * nev)
    return pf, pn, pf / pn


pf_w, pn_w, rr_wt = rr_w(w_all)
page.show('p former weighted', pf_w, 4, near='former')
page.show('p never weighted', pn_w, 4, near='never')
page.show('RR weighted', rr_wt, 3, near='relative risk')


def jk_reps(fun):
    """delete-one-PSU jackknife: fun(fac) for each replicate factor array fac (0 on the dropped PSU,
    n_h/(n_h - 1) on the other PSUs of its stratum, 1 elsewhere)"""
    reps = []
    for h in np.unique(strat):
        ins = strat == h
        units = np.unique(psu[ins])
        nh = len(units)
        for i in units:
            fac = np.ones(len(w_all))
            fac[ins & (psu == i)] = 0.0
            fac[ins & (psu != i)] = nh / (nh - 1)
            reps.append((nh, fun(fac)))
    return reps


reps = jk_reps(lambda fac: math.log(rr_w(w_all * fac)[2]))
lrr = math.log(rr_wt)
se_lrr = math.sqrt(math.fsum((nh - 1) / nh * (v - lrr) ** 2 for nh, v in reps))
page.show('se log RR weighted', se_lrr, 3, near='logarithm')
page.show('RR weighted lo', math.exp(lrr - T15 * se_lrr), 2, near='relative risk')
page.show('RR weighted hi', math.exp(lrr + T15 * se_lrr), 2, near='relative risk')
se_lrr_unw = math.sqrt(1 / a - 1 / n_f + 1 / c_ - 1 / n_n)
page.show('se log RR unweighted', se_lrr_unw, 3, near='logarithm')

# regression of sbp on age (5,182 adults): OLS vs WLS, linearized and jackknife standard errors
age = P.age.to_numpy(float)
sbp_all = np.nan_to_num(P.sbp.to_numpy(float))
race = P.race.to_numpy()
female = (P.sex.to_numpy() == 2).astype(float)
agegrp = P.age_group.astype(str).to_numpy()


def X_of(model):
    cols = [np.ones(len(P)), age]
    if model >= 2:
        cols.append(female)
        for code in (1, 2, 4, 6, 7):
            cols.append((race == code).astype(float))
    if model == 3:
        for g in ('40-59', '60+'):
            cols.append((agegrp == g).astype(float))
    return np.column_stack(cols)


def wls(X, yv, wv):
    XtW = X.T * wv
    A = XtW @ X
    beta = np.linalg.solve(A, XtW @ yv)
    return beta, A


def lin_cov(X, yv, wv):
    beta, A = wls(X, yv, wv)
    e = yv - X @ beta
    Z = (np.linalg.solve(A, (X * (wv * e)[:, None]).T)).T        # rows: influence of each person
    V = np.zeros((X.shape[1], X.shape[1]))
    for h in np.unique(strat):
        ins = strat == h
        units = np.unique(psu[ins])
        tots = np.array([Z[ins & (psu == i)].sum(axis=0) for i in units])
        dev = tots - tots.mean(axis=0)
        V += len(units) / (len(units) - 1) * dev.T @ dev
    return beta, V


reg = {}
for model in (1, 2, 3):
    X = X_of(model)
    w_d = np.where(elig, w_all, 0.0)
    u_d = elig.astype(float)
    b_w, V_w = lin_cov(X, sbp_all, w_d)
    b_o, V_o = lin_cov(X, sbp_all, u_d)       # OLS with the design-based (cluster-robust by PSU) variance
    # naive OLS standard error
    Xe, ye = X[elig], sbp_all[elig]
    bo2 = np.linalg.lstsq(Xe, ye, rcond=None)[0]
    res = ye - Xe @ bo2
    s2 = math.fsum(res ** 2) / (len(ye) - X.shape[1])
    V_naive = s2 * np.linalg.inv(Xe.T @ Xe)
    assert np.allclose(bo2, b_o)
    # jackknife of the contrast: both fits recomputed on each replicate (unweighted: factor alone)
    reps = jk_reps(lambda fac: wls(X, sbp_all, w_d * fac)[0][1] - wls(X, sbp_all, u_d * fac)[0][1])
    diff = b_w[1] - b_o[1]
    se_diff = math.sqrt(math.fsum((nh - 1) / nh * (v - diff) ** 2 for nh, v in reps))
    reg[model] = dict(b_w=b_w[1], se_w=math.sqrt(V_w[1, 1]), b_o=b_o[1], se_o=math.sqrt(V_o[1, 1]),
                      se_naive=math.sqrt(V_naive[1, 1]), diff=diff, se_diff=se_diff)
    print('model', model, {k: round(v, 4) for k, v in reg[model].items()})
ANCHOR = {1: 'age alone', 2: 'sex and race', 3: 'age group'}
for model in (1, 2, 3):
    r = reg[model]
    anc = ANCHOR[model]
    page.show(f'm{model} OLS slope', r['b_o'], 3, near=anc)
    page.show(f'm{model} WLS slope', r['b_w'], 3, near=anc)
    page.show(f'm{model} WLS se', r['se_w'], 3, near=anc)
    page.show(f'm{model} OLS design se', r['se_o'], 3, near=anc)
    page.show(f'm{model} OLS naive se', r['se_naive'], 3, near=anc)
    page.show(f'm{model} diff', r['diff'], 3, near=anc)
    page.show(f'm{model} se diff', r['se_diff'], 3, near=anc)
    page.show(f'm{model} z diff', r['diff'] / r['se_diff'], 2, near=[anc, 'Including some design variables'])

# ======================================================================= 3. Monte Carlo on a pseudo-population
E = P[elig].reset_index(drop=True)
copies = np.maximum(1, np.round(E.w.to_numpy() / 2000).astype(int))
U = E.loc[E.index.repeat(copies)].reset_index(drop=True)
NU = len(U)
page.show('pseudo-population size', NU, 0, near=['pseudo-population', '116,969'])
yU = {'htn': U.htn.to_numpy(float), 'sbp': U.sbp.to_numpy(float)}
truth = {k: v.mean() for k, v in yU.items()}
page.show('pseudo htn', truth['htn'], 4, near=['pseudo-population', '116,969'])
page.show('pseudo sbp', truth['sbp'], 2, near=['pseudo-population', '116,969'])
cellU = (U.race.to_numpy() * 10 + U.age_group.cat.codes.to_numpy())
cellE = (E.race.to_numpy() * 10 + E.age_group.cat.codes.to_numpy())
cells = np.unique(cellU)
assert len(cells) == 18
NSAMP = 1000
cnt = np.array([np.sum(cellE == c) for c in cells])
nh = np.maximum(2, np.round(NSAMP * cnt / cnt.sum()).astype(int))
Nh = np.array([np.sum(cellU == c) for c in cells])
members = [np.flatnonzero(cellU == c) for c in cells]
pi_h = nh / Nh
n_total = int(nh.sum())
page.show('MC sample size', n_total, 0, near='strata')
page.show('largest/smallest rate', pi_h.max() / pi_h.min(), 1, near='rate')
piU = np.empty(NU)
for c, ix in zip(range(len(cells)), members):
    piU[ix] = pi_h[c]
dU = 1 / piU


def S2(v):
    return math.fsum((v - v.mean()) ** 2) / (len(v) - 1)


Pw = Nh / NU
true_var = {k: math.fsum(Pw[h] ** 2 * (1 - pi_h[h]) * S2(v[members[h]]) / nh[h] for h in range(len(cells)))
            for k, v in yU.items()}
srs_var = {k: (1 - n_total / NU) * S2(v) / n_total for k, v in yU.items()}
dw = np.concatenate([np.full(nh[h], 1 / pi_h[h]) for h in range(len(cells))])
kish_mc = n_total * math.fsum(dw ** 2) / math.fsum(dw) ** 2
page.show('MC kish deff', kish_mc, 2, near='Kish')
for k in ('htn', 'sbp'):
    page.show(f'MC true deff {k}', true_var[k] / srs_var[k], 2, near='Kish')
    page.show(f'MC strat SE formula {k}', math.sqrt(true_var[k]), 4 if k == 'htn' else 3, near=['stratified', 'Stratified'])
# Poisson sampling: HT and Hajek variances by formula (the pi_kl of independent inclusion)
pois_ht = {k: math.fsum((1 - piU) / piU * v ** 2) / NU ** 2 for k, v in yU.items()}
pois_hj = {k: math.fsum((1 - piU) / piU * (v - v.mean()) ** 2) / NU ** 2 for k, v in yU.items()}
for k in ('htn', 'sbp'):
    pl = 4 if k == 'htn' else 3
    page.show(f'Poisson HT SE formula {k}', math.sqrt(pois_ht[k]), pl, near='Poisson')
    page.show(f'Poisson Hajek SE formula {k}', math.sqrt(pois_hj[k]), pl, near='Poisson')

# SYG estimator on one stratified sample equals the stratified variance estimator (Corollary)
rng0 = np.random.default_rng(12345)
samp = np.concatenate([rng0.choice(members[h], nh[h], replace=False) for h in range(len(cells))])
ys = yU['sbp'][samp]
ps_s = piU[samp]
hs = np.concatenate([np.full(nh[h], h) for h in range(len(cells))])
same = hs[:, None] == hs[None, :]
nh_s, Nh_s = nh[hs], Nh[hs]
pikl_s = np.where(same, nh_s[:, None] * (nh_s[:, None] - 1) / (Nh_s[:, None] * (Nh_s[:, None] - 1)),
                  ps_s[:, None] * ps_s[None, :])
np.fill_diagonal(pikl_s, 1.0)
yy = ys / ps_s
syg = -0.5 * np.sum(np.where(np.eye(len(ys), dtype=bool), 0.0,
                             (pikl_s - ps_s[:, None] * ps_s[None, :]) / pikl_s * (yy[:, None] - yy[None, :]) ** 2))
strat_est = math.fsum(Nh[h] ** 2 * (1 - pi_h[h]) * S2(ys[hs == h]) / nh[h] for h in range(len(cells)))
assert abs(syg - strat_est) < 1e-8 * strat_est

ageU = U.age.to_numpy(float)
raceU = U.race.to_numpy()
femU = (U.sex.to_numpy() == 2).astype(float)
agegrpU = U.age_group.astype(str).to_numpy()


def XU(model, idx):
    cols = [np.ones(len(idx)), ageU[idx]]
    if model >= 2:
        cols.append(femU[idx])
        for code in (1, 2, 4, 6, 7):
            cols.append((raceU[idx] == code).astype(float))
    if model == 3:
        for g in ('40-59', '60+'):
            cols.append((agegrpU[idx] == g).astype(float))
    return np.column_stack(cols)


census = {m_: np.linalg.lstsq(XU(m_, np.arange(NU)), yU['sbp'], rcond=None)[0][1] for m_ in (1, 2, 3)}
for m_ in (1, 2, 3):
    page.show(f'census slope m{m_}', census[m_], 3, near='census')
# Proposition 6: the target of unweighted least squares is the pi-weighted census fit beta_pi; its gap from
# the census coefficient is (sum pi x x')^{-1} sum pi x e, with e the census residuals
gap = {}
for m_ in (1, 2, 3):
    XX = XU(m_, np.arange(NU))
    bU = np.linalg.lstsq(XX, yU['sbp'], rcond=None)[0]
    eU = yU['sbp'] - XX @ bU
    gap[m_] = np.linalg.solve((XX.T * piU) @ XX, (XX.T * piU) @ eU)[1]
    bpi = wls(XX, yU['sbp'], piU)[0][1]
    assert abs(bpi - census[m_] - gap[m_]) < 1e-10
    page.show(f'beta_pi - beta_U m{m_}', gap[m_], 3, near='Proposition 5 predicts the bias')
# an outcome for which model 3 is exactly true: for each sampled person, the census fit of model 3 plus a
# fresh independent normal error with the census residual standard deviation (drawn from the run's rng);
# sampling depends only on the design cells, which model 3 contains, so it is exogenous for this model,
# and the target is the generating coefficient of age
X3U = XU(3, np.arange(NU))
b3U = np.linalg.lstsq(X3U, yU['sbp'], rcond=None)[0]
res3U = yU['sbp'] - X3U @ b3U
sd3 = math.sqrt(math.fsum(res3U ** 2) / NU)
census_syn = b3U[1]
assert census_syn == census[3]
page.show('synthetic residual sd', sd3, 2, near='synthetic')

out = {k: [] for k in ('unw_bias_htn', 'unw_bias_sbp', 'ht_sd_htn', 'ht_sd_sbp', 'cov_htn', 'cov_sbp',
                       'p_ht_sd_htn', 'p_hj_sd_htn', 'p_ht_sd_sbp', 'p_hj_sd_sbp', 'p_cov_sbp', 'p_cov_htn',
                       'p_cov_ht_sbp', 'ols1', 'wls1', 'ols2', 'wls2', 'sdo1', 'sdw1', 'sdo2', 'sdw2',
                       'ols3', 'wls3', 'sdo3', 'sdw3', 'olss', 'wlss', 'sdos', 'sdws')}
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in out}
    for r in range(R):
        # (a) stratified simple random sample
        samp = np.concatenate([members[h][rng.choice(len(members[h]), nh[h], replace=False)]
                               for h in range(len(cells))])
        hs_ = np.repeat(np.arange(len(cells)), nh)
        for k in ('htn', 'sbp'):
            v = yU[k][samp]
            acc['unw_bias_' + k].append(v.mean() - truth[k])
            means_h = np.bincount(hs_, weights=v) / nh
            est = math.fsum(Pw * means_h)
            acc['ht_sd_' + k].append(est)
            ss = np.bincount(hs_, weights=(v - means_h[hs_]) ** 2) / (nh - 1)
            vhat = math.fsum(Pw ** 2 * (1 - pi_h) * ss / nh)
            acc['cov_' + k].append(abs(est - truth[k]) <= 1.959963984540054 * math.sqrt(vhat))
        if r < 500:
            for m_ in (1, 2, 3, 's'):
                X = XU(3 if m_ == 's' else m_, samp)
                yy_ = (X @ b3U + rng.normal(0.0, sd3, len(samp))) if m_ == 's' else yU['sbp'][samp]
                bo = np.linalg.lstsq(X, yy_, rcond=None)[0][1]
                bw = wls(X, yy_, dU[samp])[0][1]
                acc[f'ols{m_}'].append(bo)
                acc[f'wls{m_}'].append(bw)
        # (b) Poisson sampling with the same pi
        inc = np.flatnonzero(rng.random(NU) < piU)
        dd = dU[inc]
        for k in ('htn', 'sbp'):
            v = yU[k][inc]
            ht_ = math.fsum(dd * v) / NU
            Nhat = math.fsum(dd)
            hj_ = math.fsum(dd * v) / Nhat
            acc['p_ht_sd_' + k].append(ht_)
            acc['p_hj_sd_' + k].append(hj_)
            # linearized variance estimator of the Hajek mean (Poisson pi_kl): sum (1 - pi) e^2 / pi^2 / Nhat^2
            e = v - hj_
            vl = math.fsum((1 - 1 / dd) * dd ** 2 * e ** 2) / Nhat ** 2
            acc['p_cov_' + k].append(abs(hj_ - truth[k]) <= 1.959963984540054 * math.sqrt(vl))
            if k == 'sbp':
                vht = math.fsum((1 - 1 / dd) * dd ** 2 * v ** 2) / NU ** 2
                acc['p_cov_ht_sbp'].append(abs(ht_ - truth[k]) <= 1.959963984540054 * math.sqrt(vht))
    out['unw_bias_htn'].append(np.mean(acc['unw_bias_htn']))
    out['unw_bias_sbp'].append(np.mean(acc['unw_bias_sbp']))
    for k in ('htn', 'sbp'):
        out['ht_sd_' + k].append(np.std(acc['ht_sd_' + k], ddof=1))
        out['cov_' + k].append(np.mean(acc['cov_' + k]))
        out['p_ht_sd_' + k].append(np.std(acc['p_ht_sd_' + k], ddof=1))
        out['p_hj_sd_' + k].append(np.std(acc['p_hj_sd_' + k], ddof=1))
        out['p_cov_' + k].append(np.mean(acc['p_cov_' + k]))
    out['p_cov_ht_sbp'].append(np.mean(acc['p_cov_ht_sbp']))
    for m_ in (1, 2, 3, 's'):
        target = census_syn if m_ == 's' else census[m_]
        out[f'ols{m_}'].append(np.mean(acc[f'ols{m_}']) - target)
        out[f'wls{m_}'].append(np.mean(acc[f'wls{m_}']) - target)
        out[f'sdo{m_}'].append(np.std(acc[f'ols{m_}'], ddof=1))
        out[f'sdw{m_}'].append(np.std(acc[f'wls{m_}'], ddof=1))

show_mc('MC unweighted bias htn', out['unw_bias_htn'], 4, near='unweighted')
show_mc('MC unweighted bias sbp', out['unw_bias_sbp'], 2, near='unweighted')
show_mc('MC strat SE htn', out['ht_sd_htn'], 4, near=['stratified', 'Stratified'])
show_mc('MC strat SE sbp', out['ht_sd_sbp'], 3, near=['stratified', 'Stratified'])
show_mc('MC coverage htn', out['cov_htn'], 3, near='cover')
show_mc('MC coverage sbp', out['cov_sbp'], 3, near='cover')
show_mc('MC Poisson HT SE htn', out['p_ht_sd_htn'], 4, near='Poisson')
show_mc('MC Poisson Hajek SE htn', out['p_hj_sd_htn'], 4, near='Poisson')
show_mc('MC Poisson HT SE sbp', out['p_ht_sd_sbp'], 3, near='Poisson')
show_mc('MC Poisson Hajek SE sbp', out['p_hj_sd_sbp'], 3, near='Poisson')
show_mc('MC Poisson Hajek coverage sbp', out['p_cov_sbp'], 3, near='cover')
show_mc('MC Poisson Hajek coverage htn', out['p_cov_htn'], 3, near='cover')
show_mc('MC Poisson HT coverage sbp', out['p_cov_ht_sbp'], 3, near='cover')
ANCHOR['s'] = 'synthetic'
for m_ in (1, 2, 3, 's'):
    anc = ANCHOR[m_]
    show_mc(f'MC OLS bias m{m_}', out[f'ols{m_}'], 3, near=anc)
    show_mc(f'MC WLS bias m{m_}', out[f'wls{m_}'], 3, near=anc)
    show_mc(f'MC OLS sd m{m_}', out[f'sdo{m_}'], 3, near=anc)
    show_mc(f'MC WLS sd m{m_}', out[f'sdw{m_}'], 3, near=anc)
ratio_sd_syn = np.median(out['sdws']) ** 2 / np.median(out['sdos']) ** 2
page.show('synthetic variance ratio', ratio_sd_syn, 2, near='variance ratio')

# ---- numbers stated in the prose
by = {r['name']: r for r in rows}
page.show('opening diabetes % unweighted', 100 * by['diabetes']['unw'], 2, near='diagnosed diabetes')
page.show('opening diabetes % weighted', 100 * by['diabetes']['est'], 2, near='examination weight')
page.show('htn drop points', 100 * (by['htn']['unw'] - by['htn']['est']), 1, near='Hypertension falls')
page.show('diabetes drop points', 100 * (by['diabetes']['unw'] - by['diabetes']['est']), 1, near='Hypertension falls')
page.show('sbp drop', by['sbp']['unw'] - by['sbp']['est'], 1, near='Hypertension falls')
page.show('obesity n/deff', by['obese']['ndes'], 0, near='national obesity')
page.show('htn n/deff', by['htn']['ndes'], 0, section='Worked problems')
page.show('se ratio RR', se_lrr / se_lrr_unw, 1, section='Worked problems')
page.show('RR percent difference', 100 * (rr_unw / Fraction(rr_wt) - 1), 0, near='less than')
page.show('t15', T15, 4, near='t_{15')
page.show('half width log', T15 * se_lrr, 3, section='Worked problems')
nhat = {s: sum(1 / pi[k] for k in s) for s in ps_}
page.show('Nhat min', min(nhat.values()), 2, section='Worked problems')
page.show('Nhat max', max(nhat.values()), 2, section='Worked problems')
assert MSE_hj / V_htmean > 4
page.show('MSE ratio', MSE_hj / V_htmean, 2, section='Worked problems')
sd7 = np.median(out['p_ht_sd_sbp']) / np.median(out['p_hj_sd_sbp'])
assert 6.5 < sd7 < 7.5 and 6.5 < math.sqrt(pois_ht['sbp'] / pois_hj['sbp']) < 7.5
page.text('seven times', 'seven times', near='Poisson')
# the clustering factor quoted from survey-sampling-designs (one-way ANOVA ICC over the 30 pseudo-PSUs)
_loc = (E.stratum * 10 + E.psu).to_numpy()
_h = E.htn.to_numpy(float)
_g = [np.flatnonzero(_loc == c) for c in np.unique(_loc)]
_sz = np.array([len(i) for i in _g], float)
_msb = math.fsum(_sz * (np.array([_h[i].mean() for i in _g]) - _h.mean()) ** 2) / (len(_g) - 1)
_msw = math.fsum(math.fsum((_h[i] - _h[i].mean()) ** 2) for i in _g) / (len(_h) - len(_g))
_n0 = (len(_h) - np.sum(_sz ** 2) / len(_h)) / (len(_g) - 1)
_icc = (_msb - _msw) / (_msb + (_n0 - 1) * _msw)
page.show('clustering factor htn', 1 + (len(_h) / len(_g) - 1) * _icc, 2, near='not a measured component')
_hu = np.where(elig, np.nan_to_num(P.htn.to_numpy(float)), 0.0)
_m, _seu = ps.taylor_se(_hu, np.ones(len(P)), strat, psu, elig)
_deff_u = _seu ** 2 / (np.var(_hu[elig], ddof=1) / elig.sum())
page.show('htn unweighted design deff', _deff_u, 2, near='Without the weights')
page.show('htn weights factor', by['htn']['deff'] / _deff_u, 2, near='Without the weights')
page.show('Poisson variance ratio sbp', pois_ht['sbp'] / pois_hj['sbp'], 0, near='variance about')
ratios = {r['name']: r['se_t'] / r['se_unw'] for r in rows}
assert min(ratios, key=ratios.get) == 'diabetes' and max(ratios, key=ratios.get) == 'obese'
page.show('min se ratio', ratios['diabetes'], 2, near='naive standard error')
page.show('max se ratio', ratios['obese'], 2, near='naive standard error')
# all three rise with age (age groups 18-39, 40-59, 60+)
for col in ('htn', 'sbp'):
    gm = [E[col][E.age_group == g].mean() for g in ps.AGE_LABELS]
    assert gm[0] < gm[1] < gm[2], col
dg = [R5107.diabetes[d5107 & (P.age_group == g).to_numpy()].mean() for g in ps.AGE_LABELS]
assert dg[0] < dg[1] < dg[2]
page.done()
