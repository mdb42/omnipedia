"""Numbers for the library article survey-sampling-designs (Study Design, Sampling and Causal Inference).

System Python (NumPy, pandas through ../data-science/psdata.py, which reads the NHANES 2017-2018 files
DEMO_J, BPX_J, BPQ_J and BMX_J pinned by SHA-256 in ../applied-statistics/statdata.py; no new download).

The finite population is the 5,182 NHANES adults of psdata.population() (aged 18 and over, not pregnant,
with a systolic and a diastolic reading), with y = mean systolic pressure (sbp, mm Hg) and y = hypertension
(htn, 0/1). The survey weights are not used here: the adults are a population to sample from.

Designs checked against Monte Carlo (seeds 0-29, 2,000 samples per seed per design; median and IQR over the
30 seeds of the standard deviation of the 2,000 estimates):
  1. simple random sampling, n = 300: variance (1 - f) S^2 / n and E[s^2] = S^2;
  2. stratified by age group (18-39, 40-59, 60+), n = 300: proportional and Neyman allocation;
  3. one-stage cluster sampling of equal clusters: from each of the 30 pseudo-PSUs, 118 adults (the size of
     the smallest) are kept at random (numpy default_rng(EQUAL_SEED)), giving 30 clusters of 118; n = 5
     clusters; exact variance, intraclass correlation and design effect;
  4. two-stage sampling: 6 of the 30 pseudo-PSUs (unequal sizes), 50 adults in each: the unbiased estimator
     of the mean and the ratio estimator, exact and linearized variances; the with-replacement variance
     estimator's exact expectation;
  5. two-stage sampling of the equal clusters for m = 1 ... 118: exact variance against S^2/(nm)[1 + (m-1)rho];
  6. the intraclass correlations of the 30 pseudo-PSUs (one-way ANOVA estimator) and the cost model.
Asserts every number and that the article shows it. About 1 minute.
"""
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'data-science'))
sys.path.insert(0, str(HERE))
import psdata as ps  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('survey-sampling-designs')
SEEDS = range(30)
R = 2000
EQUAL_SEED = 20261119


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, float), [25, 50, 75])
    return m, q1, q3


def show_mc(label, vals, places, near=None):
    m, q1, q3 = med_iqr(vals)
    page.show(label + ' median', m, places, near=near)
    page.show(label + ' q1', q1, places, near=near)
    page.show(label + ' q3', q3, places, near=near)
    return m, q1, q3


def S2(v):
    v = np.asarray(v, float)
    return math.fsum((v - v.mean()) ** 2) / (len(v) - 1)


pop = ps.population()
N = len(pop)
sbp = pop.sbp.to_numpy(float)
htn = pop.htn.to_numpy(float)
page.show('N', N, 0, near='adults')
Ybar = sbp.mean()
S2_sbp = S2(sbp)
P = Fraction(int(htn.sum()), N)
page.show('mean sbp', Ybar, 2, near='mean systolic')
page.show('S sbp', math.sqrt(S2_sbp), 2, near='S =')
page.show('htn prevalence', P, 4, near='prevalence')
# opening: the weighted mean under NHANES's design (computed as in survey-weights.py)
_P = ps.survey_persons()
_y = _P.sbp.fillna(0).to_numpy(float)
_d = _P.elig.to_numpy()
_wm, _se = ps.taylor_se(_y, _P.w, _P.stratum, _P.psu, _d)
_wd = _P.w.to_numpy(float)[_d]
_s2w = math.fsum(_wd * (_y[_d] - _wm) ** 2) / math.fsum(_wd)
page.show('weighted mean sbp', _wm, 2, near='US adults')
page.show('design se sbp', _se, 3, near='US adults')
page.show('srs se sbp', math.sqrt(_s2w / _d.sum()), 3, near='US adults')

# ---------------------------------------------------------------- 1. simple random sampling
n = 300
f = Fraction(n, N)
v_srs = float(1 - f) * S2_sbp / n
page.show('SRS SE formula sbp', math.sqrt(v_srs), 3, near='simple random')
sd_srs, ratio_s2, bias_srs = [], [], []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    idx = np.argsort(rng.random((R, N)), axis=1)[:, :n]
    ys = sbp[idx]
    means = ys.mean(axis=1)
    sd_srs.append(means.std(ddof=1))
    ratio_s2.append(ys.var(axis=1, ddof=1).mean() / S2_sbp)
    bias_srs.append(means.mean() - Ybar)
show_mc('SRS SE MC', sd_srs, 3, near='simple random')
show_mc('mean s2 / S2', ratio_s2, 3, near='s^2')

# ---------------------------------------------------------------- 2. stratified sampling by age group
grp = pop.age_group.astype(str).to_numpy()
labels = ps.AGE_LABELS
strata = [np.flatnonzero(grp == g) for g in labels]
Nh = np.array([len(ix) for ix in strata])
Ph = [Fraction(int(x), N) for x in Nh]
Sh_sbp = np.array([math.sqrt(S2(sbp[ix])) for ix in strata])
Yh_sbp = np.array([sbp[ix].mean() for ix in strata])
for g, nh_, s_, y_ in zip(labels, Nh, Sh_sbp, Yh_sbp):
    page.show(f'N_h {g}', int(nh_), 0, near='adults')
    page.show(f'S_h {g}', s_, 2, near='standard deviation')
    page.show(f'Ybar_h {g}', y_, 2, near='mean')


def round_alloc(x, total):
    """largest-remainder rounding of a real allocation to integers summing to total"""
    base = np.floor(x).astype(int)
    rest = total - base.sum()
    order = np.argsort(-(x - base), kind='stable')
    base[order[:rest]] += 1
    return base


alloc_prop = round_alloc(n * Nh / N, n)
alloc_ney = round_alloc(n * Nh * Sh_sbp / np.sum(Nh * Sh_sbp), n)
for g, a, b in zip(labels, alloc_prop, alloc_ney):
    page.show(f'prop alloc {g}', int(a), 0, near=['proportional', 'Proportional'])
    page.show(f'neyman alloc {g}', int(b), 0, near='Neyman')


def strat_var(alloc, y):
    return math.fsum(float(Ph[h]) ** 2 * (1 - alloc[h] / Nh[h]) * S2(y[strata[h]]) / alloc[h]
                     for h in range(len(strata)))


v_prop = strat_var(alloc_prop, sbp)
v_ney = strat_var(alloc_ney, sbp)
page.show('prop SE sbp', math.sqrt(v_prop), 3, near=['proportional', 'Proportional'])
page.show('neyman SE sbp', math.sqrt(v_ney), 3, near='Neyman')
page.show('prop/SRS variance ratio', v_prop / v_srs, 3, near=['proportional', 'Proportional'])
page.show('neyman/SRS variance ratio', v_ney / v_srs, 3, near='Neyman')
# exact decomposition for proportional allocation (real proportional: n_h = n P_h, f_h = f)
between = math.fsum(Nh * (Yh_sbp - Ybar) ** 2)
within_adj = math.fsum((N - Nh) * Sh_sbp ** 2) / N
lhs = S2_sbp - math.fsum(float(p) * s * s for p, s in zip(Ph, Sh_sbp))
assert abs(lhs - (between - within_adj) / (N - 1)) < 1e-9 * S2_sbp
page.show('between SS / (N-1)', between / (N - 1), 2, near='between')
page.show('within adj / (N-1)', within_adj / (N - 1), 3, near='between')
page.show('sum P_h S_h^2', math.fsum(float(p) * s * s for p, s in zip(Ph, Sh_sbp)), 2, near='within')
page.show('S2 sbp', S2_sbp, 2, near='within')
Sbar = math.fsum(float(p) * s for p, s in zip(Ph, Sh_sbp))
gain_ney = math.fsum(float(p) * (s - Sbar) ** 2 for p, s in zip(Ph, Sh_sbp))
page.show('Sbar', Sbar, 2, near='Part (b)')
page.show('sum P_h (S_h - Sbar)^2', gain_ney, 2, near='Part (b)')
# real-valued optimum variance (fpc-term included) vs. proportional (real), checks Theorem 5's identity
v_prop_real = float(1 - f) / n * math.fsum(float(p) * s * s for p, s in zip(Ph, Sh_sbp))
v_ney_real = Sbar ** 2 / n - math.fsum(float(p) * s * s for p, s in zip(Ph, Sh_sbp)) / N
assert abs((v_prop_real - v_ney_real) - gain_ney / n) < 1e-12

# hypertension: Neyman allocation for a proportion
Sh_htn = np.array([math.sqrt(S2(htn[ix])) for ix in strata])
alloc_ney_htn = round_alloc(n * Nh * Sh_htn / np.sum(Nh * Sh_htn), n)
for g, b in zip(labels, alloc_ney_htn):
    page.show(f'neyman alloc htn {g}', int(b), 0, near='hypertension')
v_srs_htn = float(1 - f) * S2(htn) / n
v_prop_htn = strat_var(alloc_prop, htn)
v_ney_htn = strat_var(alloc_ney_htn, htn)
page.show('htn prop/SRS', v_prop_htn / v_srs_htn, 3, near='hypertension')
page.show('htn neyman/SRS', v_ney_htn / v_srs_htn, 3, near='hypertension')
v_ney_with_sbp_alloc_htn = strat_var(alloc_ney, htn)
page.show('htn under sbp-Neyman / SRS', v_ney_with_sbp_alloc_htn / v_srs_htn, 3, near='hypertension')

sd_prop, sd_ney = [], []
for seed in SEEDS:
    rng = np.random.default_rng(1000 + seed)
    for alloc, store in ((alloc_prop, sd_prop), (alloc_ney, sd_ney)):
        est = np.zeros(R)
        for h, ix in enumerate(strata):
            pick = np.argsort(rng.random((R, len(ix))), axis=1)[:, :alloc[h]]
            est += float(Ph[h]) * sbp[ix][pick].mean(axis=1)
        store.append(est.std(ddof=1))
show_mc('prop SE MC', sd_prop, 3, near=['proportional', 'Proportional'])
show_mc('neyman SE MC', sd_ney, 3, near='Neyman')

# ---------------------------------------------------------------- 3. one-stage cluster sampling, equal clusters
loc = (pop.stratum * 10 + pop.psu).to_numpy()
keys = np.unique(loc)
NC = len(keys)
sizes = np.array([np.sum(loc == c) for c in keys])
M = int(sizes.min())
page.show('number of PSUs', NC, 0, near='pseudo-PSU')
page.show('smallest PSU', M, 0, near='118 to 219')
page.show('largest PSU', int(sizes.max()), 0, near='118 to 219')
rng_eq = np.random.default_rng(EQUAL_SEED)
eq_idx = np.array([np.sort(rng_eq.choice(np.flatnonzero(loc == c), M, replace=False)) for c in keys])  # NC x M


def cluster_stats(y):
    Y = y[eq_idx]                      # NC x M
    NM = NC * M
    ybar = Y.mean()
    S2t = math.fsum(((Y - ybar) ** 2).ravel()) / (NM - 1)
    Sb2 = math.fsum((Y.mean(axis=1) - ybar) ** 2) / (NC - 1)                 # among cluster means
    Sw2 = math.fsum(((Y - Y.mean(axis=1, keepdims=True)) ** 2).ravel()) / (NC * (M - 1))
    # Cochran's intraclass correlation, from its definition (sum over pairs within clusters)
    D = Y - ybar
    pair = math.fsum(D.sum(axis=1) ** 2 - (D ** 2).sum(axis=1))
    rho = pair / ((M - 1) * (NM - 1) * S2t)
    # identities of Theorem 6
    assert abs(Sb2 - (NM - 1) * S2t * (1 + (M - 1) * rho) / (M * M * (NC - 1))) < 1e-9 * S2t
    assert abs(Sw2 - (NM - 1) * S2t * (1 - rho) / NM) < 1e-9 * S2t
    return Y, ybar, S2t, Sb2, Sw2, rho


nc = 5
f1 = Fraction(nc, NC)
cl = {}
for name, y in (('sbp', sbp), ('htn', htn)):
    Y, ybar, S2t, Sb2, Sw2, rho = cluster_stats(y)
    v_cl = float(1 - f1) * Sb2 / nc
    v_srs_eq = float(1 - f1) * S2t / (nc * M)
    deff = v_cl / v_srs_eq
    assert abs(deff - (NC * M - 1) / (M * (NC - 1)) * (1 + (M - 1) * rho)) < 1e-9
    cl[name] = dict(Y=Y, ybar=ybar, S2=S2t, Sb2=Sb2, Sw2=Sw2, rho=rho, v=v_cl, deff=deff)
    page.show(f'rho {name}', rho, 5, near='intraclass')
    page.show(f'cluster SE {name}', math.sqrt(v_cl), 3 if name == 'sbp' else 4, near='cluster')
    page.show(f'deff {name}', deff, 2, near='design effect')
    page.show(f'1+(M-1)rho {name}', 1 + (M - 1) * rho, 2, near='design effect')
page.show('NM', NC * M, 0, near='clusters of')
page.show('mean sbp equal pop', cl['sbp']['ybar'], 2, near='clusters of')
page.show('(NM-1)/(M(N-1))', Fraction(NC * M - 1, M * (NC - 1)), 4, near='factor')
sd_cl = {'sbp': [], 'htn': []}
for seed in SEEDS:
    rng = np.random.default_rng(2000 + seed)
    pick = np.argsort(rng.random((R, NC)), axis=1)[:, :nc]
    for name in ('sbp', 'htn'):
        est = cl[name]['Y'].mean(axis=1)[pick].mean(axis=1)
        sd_cl[name].append(est.std(ddof=1))
show_mc('cluster SE MC sbp', sd_cl['sbp'], 3, near='cluster')
show_mc('cluster SE MC htn', sd_cl['htn'], 4, near='cluster')

# ---------------------------------------------------------------- 4. two-stage sampling, unequal PSUs
nI, m = 6, 50
members = [np.flatnonzero(loc == c) for c in keys]
Mi = np.array([len(ix) for ix in members], float)
f1b = Fraction(nI, NC)


def two_stage_exact(y):
    ti = np.array([y[ix].sum() for ix in members])
    Si2 = np.array([S2(y[ix]) for ix in members])
    St2 = S2(ti)
    term1 = NC ** 2 * float(1 - f1b) * St2 / nI
    term2 = NC / nI * math.fsum(Mi ** 2 * (1 - m / Mi) * Si2 / m)
    var_total = term1 + term2
    # linearized variance of the ratio estimator: the same formula for e = y - Ybar
    yb = y.mean()
    ei = ti - Mi * yb
    St2e = S2(ei)
    var_ratio = (NC ** 2 * float(1 - f1b) * St2e / nI + term2) / N ** 2
    # expectation of the with-replacement estimator v = sum (u - ubar)^2 / (n (n - 1)), u = N t_i-hat
    Ev = NC ** 2 * St2 / nI + term2
    return dict(var_mean=var_total / N ** 2, term1=term1 / N ** 2, term2=term2 / N ** 2,
                var_ratio=var_ratio, Ev=Ev / N ** 2, St2=St2)


ts = {}
for name, y in (('sbp', sbp), ('htn', htn)):
    ts[name] = two_stage_exact(y)
    places = 3 if name == 'sbp' else 4
    page.show(f'2-stage unbiased SE {name}', math.sqrt(ts[name]['var_mean']), places, near=['unbiased', 'Monte Carlo values'])
    page.show(f'2-stage ratio SE {name}', math.sqrt(ts[name]['var_ratio']), places, near='ratio')
    page.show(f'2-stage first-stage share {name}', ts[name]['term1'] / ts[name]['var_mean'], 3, near=['first-stage', 'first stage'])
    page.show(f'E v / V {name}', ts[name]['Ev'] / ts[name]['var_mean'], 3, near=['Theorem 8(b)', 'overstatement'])
page.show('nm', nI * m, 0, near='adults in each')

mc2 = {k: [] for k in ('sbp_u', 'sbp_r', 'htn_u', 'htn_r', 'sbp_v', 'htn_v')}
for seed in SEEDS:
    rng = np.random.default_rng(3000 + seed)
    est = {k: np.empty(R) for k in ('sbp_u', 'sbp_r', 'htn_u', 'htn_r', 'sbp_v', 'htn_v')}
    for r in range(R):
        cs = rng.choice(NC, nI, replace=False)
        tot = {'sbp': [], 'htn': []}
        for c in cs:
            take = rng.choice(members[c], m, replace=False)
            for name, y in (('sbp', sbp), ('htn', htn)):
                tot[name].append(Mi[c] * y[take].mean())
        for name in ('sbp', 'htn'):
            tt = np.array(tot[name])
            est[name + '_u'][r] = NC / nI * tt.sum() / N
            est[name + '_r'][r] = tt.sum() / Mi[cs].sum()
            u = NC * tt / N
            est[name + '_v'][r] = math.fsum((u - u.mean()) ** 2) / (nI * (nI - 1))
    for name in ('sbp', 'htn'):
        mc2[name + '_u'].append(est[name + '_u'].std(ddof=1))
        mc2[name + '_r'].append(est[name + '_r'].std(ddof=1))
        mc2[name + '_v'].append(est[name + '_v'].mean() / ts[name]['var_mean'])
show_mc('2-stage unbiased SE MC sbp', mc2['sbp_u'], 3, near=['unbiased', 'Monte Carlo values'])
show_mc('2-stage ratio SE MC sbp', mc2['sbp_r'], 3, near='ratio')
show_mc('2-stage unbiased SE MC htn', mc2['htn_u'], 4, near=['unbiased', 'Monte Carlo values'])
show_mc('2-stage ratio SE MC htn', mc2['htn_r'], 4, near='ratio')
show_mc('E v / V MC sbp', mc2['sbp_v'], 3, near=['Theorem 8(b)', 'overstatement'])

# ---------------------------------------------------------------- 5. two-stage, equal clusters, m varies
n5 = 6
f15 = Fraction(n5, NC)
rows5 = []
for mm in (1, 5, 10, 25, 50, 118):
    c = cl['htn']
    f2 = Fraction(mm, M)
    v_exact = float(1 - f15) * c['Sb2'] / n5 + float(1 - f2) * c['Sw2'] / (n5 * mm)
    v_srs_same = float(1 - Fraction(n5 * mm, NC * M)) * c['S2'] / (n5 * mm)
    deff_exact = v_exact / v_srs_same
    deff_approx = 1 + (mm - 1) * c['rho']
    rows5.append((mm, deff_exact, deff_approx))
    page.show(f'deff exact m={mm}', deff_exact, 3, near='| ' + str(mm) + ' |')
    page.show(f'deff approx m={mm}', deff_approx, 3, near='| ' + str(mm) + ' |')

# ---------------------------------------------------------------- 6. intraclass correlations, NHANES pseudo-PSUs
def icc_anova(v):
    means = np.array([v[ix].mean() for ix in members])
    k = len(members)
    ssb = math.fsum(Mi * (means - v.mean()) ** 2)
    ssw = math.fsum(math.fsum((v[ix] - v[ix].mean()) ** 2) for ix in members)
    msb, msw = ssb / (k - 1), ssw / (len(v) - k)
    n0 = (len(v) - np.sum(Mi ** 2) / len(v)) / (k - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw), n0


bmi = pop.bmi.to_numpy(float)
okb = ~np.isnan(bmi)
icc_htn, n0 = icc_anova(htn)
icc_sbp, _ = icc_anova(sbp)
page.show('icc htn PSU', icc_htn, 4, near='hypertension')
page.show('icc sbp PSU', icc_sbp, 4, near='systolic')
page.show('n0', n0, 1, near='n_0')
mbar = Fraction(N, NC)
page.show('mean PSU size', mbar, 1, near='mean')
# cost model: optimum m = sqrt(c1 (1 - rho) / (c2 rho)); cost ratio at which the NHANES take is optimal
ratio_needed = float(mbar) ** 2 * icc_htn / (1 - icc_htn)
page.show('cost ratio for mbar optimal (htn)', ratio_needed, 0, near='examinations')
for cr in (50, 200):
    mopt = math.sqrt(cr * (1 - icc_htn) / icc_htn)
    page.show(f'm_opt c1/c2={cr}', mopt, 0, near='c_1/c_2')
deff_cl_nh = 1 + (float(mbar) - 1) * icc_htn
page.show('1+(mbar-1)icc htn', deff_cl_nh, 2, near='hypertension')
# unequal clusters: effective size m* = sum m_i^2 / sum m_i (clustered-standard-errors, Theorem 2)
mstar = Fraction(int(np.sum(Mi.astype(int) ** 2)), int(np.sum(Mi.astype(int))))
page.show('m*', mstar, 1, near='effective')
page.show('1+(m*-1)icc htn', 1 + (float(mstar) - 1) * icc_htn, 2, near='effective')
# the factors do not multiply: Kish's weighting factor and the measured design effects (survey-weights)
_wh = np.where(_d, np.nan_to_num(_P.htn.to_numpy(float)), 0.0)
_hm, _hse = ps.taylor_se(_wh, _P.w, _P.stratum, _P.psu, _d)
_hs2 = math.fsum(_wd * (_wh[_d] - _hm) ** 2) / math.fsum(_wd)
deff_htn_w = _hse ** 2 / (_hs2 / _d.sum())
deff_sbp_w = _se ** 2 / (_s2w / _d.sum())
kish = _d.sum() * math.fsum(_wd ** 2) / math.fsum(_wd) ** 2
clus_sbp = 1 + (float(mbar) - 1) * icc_sbp
assert kish * clus_sbp > deff_sbp_w and kish * deff_cl_nh > deff_htn_w
# the unweighted mean under the same 15 strata and 30 pseudo-PSUs (Corollary 1 with linearized values):
# its design effect is close to the clustering factor, and the weights add only a small further factor
_ones = np.ones(len(_P))
def _deff_unweighted(yv):
    m_, se_ = ps.taylor_se(yv, _ones, _P.stratum, _P.psu, _d)
    return se_ ** 2 / (np.var(yv[_d], ddof=1) / _d.sum())
deff_sbp_u = _deff_unweighted(_y)
deff_htn_u = _deff_unweighted(_wh)
assert abs(deff_sbp_u - clus_sbp) < 0.2 and abs(deff_htn_u - deff_cl_nh) < 0.5
assert deff_sbp_w / deff_sbp_u < 1.3 < kish and deff_htn_w / deff_htn_u < 1.2 < kish
page.show('deff sbp unweighted', deff_sbp_u, 2, near='Without the weights')
page.show('weights factor sbp', deff_sbp_w / deff_sbp_u, 2, near='Without the weights')
page.show('deff htn unweighted', deff_htn_u, 2, section='Worked problems')
page.show('weights factor htn', deff_htn_w / deff_htn_u, 2, section='Worked problems')
page.show('icc sbp 5 places', icc_sbp, 5, near='0.01013')
page.show('deff sbp weighted', deff_sbp_w, 2, near='3.45')
page.show('kish', kish, 2, near="Kish's approximation")
page.show('clustering factor sbp', clus_sbp, 2, near='Without the weights')
page.show('product sbp', kish * clus_sbp, 1, near='Without the weights')
page.show('deff htn weighted', deff_htn_w, 2, section='Worked problems')
page.show('product htn', kish * deff_cl_nh, 1, section='Worked problems')

# ---------------------------------------------------------------- worked problems: exact small cases
# Problem 1: N = 6, values, SRS n = 3: enumerate all samples, check unbiasedness and variance exactly
vals = [Fraction(v) for v in (118, 126, 131, 140, 152, 171)]
from itertools import combinations  # noqa: E402
Nw, nw = len(vals), 3
mu = sum(vals) / Nw
S2w = sum((v - mu) ** 2 for v in vals) / (Nw - 1)
means = [sum(c) / nw for c in combinations(vals, nw)]
Em = sum(means) / len(means)
Vm = sum((x - Em) ** 2 for x in means) / len(means)
assert Em == mu and Vm == (1 - Fraction(nw, Nw)) * S2w / nw
page.show('P1 mean', mu, 2, section='Worked problems')
page.show('P1 S2', S2w, 2, section='Worked problems')
page.show('P1 Var', Vm, 2, section='Worked problems')
page.show('P1 samples', len(means), 0, section='Worked problems')
s2s = [sum((v - sum(c) / nw) ** 2 for v in c) / (nw - 1) for c in combinations(vals, nw)]
assert sum(s2s) / len(s2s) == S2w

# Problem 2 (stratification that loses): strata {0, 10} and {1, 9}, n = 2, one unit from each stratum
A, B = [Fraction(0), Fraction(10)], [Fraction(1), Fraction(9)]
allv = A + B
mu4 = sum(allv) / 4
S2all = sum((v - mu4) ** 2 for v in allv) / 3
v_srs4 = (1 - Fraction(2, 4)) * S2all / 2
srs_means = [sum(c) / 2 for c in combinations(allv, 2)]
assert sum((x - mu4) ** 2 for x in srs_means) / 6 == v_srs4
st_means = [(a + b) / 2 for a in A for b in B]
v_st4 = sum((x - mu4) ** 2 for x in st_means) / 4
SA = sum((v - sum(A) / 2) ** 2 for v in A)
SB = sum((v - sum(B) / 2) ** 2 for v in B)
assert v_st4 == Fraction(1, 4) * Fraction(1, 2) * SA + Fraction(1, 4) * Fraction(1, 2) * SB
diff4 = (1 - Fraction(2, 4)) / (2 * 3) * (0 - Fraction(1, 4) * (2 * SA + 2 * SB))
assert v_srs4 - v_st4 == diff4
page.show('P2 S2', S2all, 2, section='Worked problems')
page.show('P2 V srs', v_srs4, 2, section='Worked problems')
page.show('P2 V strat', v_st4, 2, section='Worked problems')
page.show('P2 diff', diff4, 2, section='Worked problems')
page.show('P2 SA', SA, 0, section='Worked problems')
page.show('P2 SB', SB, 0, section='Worked problems')

# Problem 3: Neyman allocation with costs; two strata
N1, N2, S1, S2_, c1, c2, budget = 4000, 1000, 10, 30, 1, 4, 1200
# n_h proportional to N_h S_h / sqrt(c_h); budget sum c_h n_h = 1200
k1 = Fraction(N1 * S1) / 1   # / sqrt(1)
k2 = Fraction(N2 * S2_, 2)   # / sqrt(4)
lam = Fraction(budget) / (k1 * c1 + k2 * c2)
n1, n2 = lam * k1, lam * k2
assert n1 * c1 + n2 * c2 == budget
page.show('P3 Neyman share without costs %', Fraction(100 * N2 * S2_, N1 * S1 + N2 * S2_), 0, section='Worked problems')
page.show('P3 share with costs %', 100 * n2 / (n1 + n2), 0, section='Worked problems')
page.show('P2 n1', n1, 0, section='Worked problems')
page.show('P2 n2', n2, 0, section='Worked problems')
Nt = N1 + N2
V_opt = (Fraction(N1, Nt) ** 2 * S1 ** 2 / n1 + Fraction(N2, Nt) ** 2 * S2_ ** 2 / n2
         - (Fraction(N1, Nt) * S1 ** 2 + Fraction(N2, Nt) * S2_ ** 2) / Nt)
# proportional allocation with the same budget: n_h = n P_h, cost n (P1 c1 + P2 c2) = budget
nprop = Fraction(budget) / (Fraction(N1, Nt) * c1 + Fraction(N2, Nt) * c2)
V_prop = (1 - nprop / Nt) / nprop * (Fraction(N1, Nt) * S1 ** 2 + Fraction(N2, Nt) * S2_ ** 2)
page.show('P2 V_opt', V_opt, 4, section='Worked problems')
page.show('P2 n prop', nprop, 0, section='Worked problems')
page.show('P2 V_prop', V_prop, 4, section='Worked problems')
page.show('P2 ratio', V_prop / V_opt, 2, section='Worked problems')

# Problem 3: design effect for m = 20 per PSU with rho = icc_htn and the clusters' effective size
deff20 = 1 + 19 * icc_htn
page.show('P3 deff m=20', deff20, 3, section='Worked problems')
page.show('P3 neff of 600', 600 / deff20, 0, section='Worked problems')
deff_all = 1 + (float(mbar) - 1) * icc_htn
page.show('P3 neff 5182', N / deff_all, 0, section='Worked problems')

page.done()
