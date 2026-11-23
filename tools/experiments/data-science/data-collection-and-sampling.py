"""Numbers for the Library article "Data Collection and Sampling" (data-collection-and-sampling).

Data: NHANES 2017-2018 examined persons with the survey's weights, strata and PSUs
(psdata.survey_persons). Sections:
 1. The sample as collected: counts, item nonresponse, unweighted and weighted hypertension
    prevalence (the weighted crude prevalence reproduces the 48.2% of NCHS Data Brief 364),
    composition by age and race, the weights.
 2. Design-based standard errors: Taylor linearization and the delete-one-PSU jackknife over
    the 15 masked strata and 30 pseudo-PSUs; the naive simple-random-sample standard error;
    design effects; a t interval with 30 - 15 = 15 degrees of freedom; the 18-39 domain.
 3. Sampling designs compared on the 5,182 eligible adults treated as a finite population:
    simple random, stratified (age group, proportional allocation), systematic (list sorted by
    age), two-stage cluster (6 of the 30 pseudo-PSU locations, 50 adults in each), each
    n = 300; 2,000 samples per design per seed, 30 seeds, median and IQR of the standard
    deviation of the estimates.
 4. Observational association: blood pressure by medication use, overall and by age group.
 5. Self-selection against random assignment: an experiment with a treatment that does
    nothing, 200 adults per experiment, 2,000 experiments per seed, 30 seeds.
 6. A large self-selected sample against a small random one.
Run with the system Python from the repository root or this folder. If statsmodels is installed, the script
also shows what its DescrStatsW makes of survey weights (frequency weights); the article's numbers come from
an environment with statsmodels 0.15.0, and the other results are identical without it.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

out = {}
P = ps.survey_persons()
A = P[P.adult]
E = P[P.elig]
print('== 1. the sample')
print('examined persons, all ages', len(P), ' examined adults', len(A))
print('pregnant adults', int(A.pregnant.sum()))
nb = A[~A.pregnant]
print('nonpregnant adults without sbp', int(nb.sbp.isna().sum()), 'without sbp or dbp',
      int((nb.sbp.isna() | nb.dbp.isna()).sum()))
print('eligible adults', len(E))
p_unw = E.htn.mean()
p_w = ps.wmean(E.htn, E.w)
print(f'hypertension: unweighted {p_unw:.4f} ({int(E.htn.sum())} of {len(E)}), weighted {p_w:.4f}')
for g in ps.AGE_LABELS:
    s = E[E.age_group == g]
    print(f'  {g}: n {len(s)}, unweighted {s.htn.mean():.4f}, weighted {ps.wmean(s.htn, s.w):.4f}')
for sx, nm in [(1, 'men'), (2, 'women')]:
    s = E[E.sex == sx]
    print(f'  {nm}: unweighted {s.htn.mean():.4f}, weighted {ps.wmean(s.htn, s.w):.4f}')
comp = []
for g in ps.AGE_LABELS:
    s = E.age_group == g
    comp.append((g, s.mean(), E.w[s].sum() / E.w.sum()))
    print(f'share {g}: unweighted {s.mean():.4f}, weighted {E.w[s].sum() / E.w.sum():.4f}')
race_names = {1: 'Mexican American', 2: 'Other Hispanic', 3: 'Non-Hispanic White', 4: 'Non-Hispanic Black',
              6: 'Non-Hispanic Asian', 7: 'Other or multiracial'}
rcomp = []
for code, nm in race_names.items():
    s = E.race == code
    rcomp.append((nm, s.mean(), E.w[s].sum() / E.w.sum()))
    print(f'share {nm}: unweighted {s.mean():.4f}, weighted {E.w[s].sum() / E.w.sum():.4f}')
print('weights of eligible adults: sum', f'{E.w.sum():,.0f}', 'min', f'{E.w.min():,.0f}', 'median',
      f'{E.w.median():,.0f}', 'max', f'{E.w.max():,.0f}', 'max/min', f'{E.w.max() / E.w.min():.1f}')
print('weights of all examined adults: sum', f'{A.w.sum():,.0f}')
cv = E.w.std(ddof=0) / E.w.mean()
print(f'coefficient of variation of the weights {cv:.4f}; 1 + CV^2 = {1 + cv * cv:.4f}; '
      f'effective n = {len(E) / (1 + cv * cv):.0f}')
for code in (3, 4, 6):
    s = E[E.race == code]
    print(f'  median weight race {code}: {s.w.median():,.0f}')
out['composition'] = {'age': comp, 'race': rcomp}

print('== 2. design-based standard errors')
print('strata', P.stratum.nunique(), 'PSUs', P.groupby('stratum').psu.nunique().sum(),
      'PSUs per stratum', sorted(P.groupby('stratum').psu.nunique().unique()))
d = P.elig.to_numpy().astype(float)
y = P.htn.fillna(0).to_numpy()
est, se_t = ps.taylor_se(y, P.w, P.stratum, P.psu, d)
_, se_j, reps = ps.jackknife_se(y, P.w, P.stratum, P.psu, d)
n = len(E)
se_srs = math.sqrt(p_w * (1 - p_w) / n)
se_srs_unw = math.sqrt(p_unw * (1 - p_unw) / n)
print(f'weighted estimate {est:.4f}; Taylor SE {se_t:.4f}; jackknife SE {se_j:.4f}')
print(f'jackknife replicates range {reps.min():.4f} to {reps.max():.4f}')
print(f'naive SRS SE at the weighted p {se_srs:.4f}; at the unweighted p {se_srs_unw:.4f}')
print(f'design effect (Taylor) {se_t ** 2 / se_srs ** 2:.3f}; effective sample size {n * se_srs ** 2 / se_t ** 2:.0f}')
tq = stats.t.ppf(0.975, 15)
print(f't(15) 0.975 quantile {tq:.4f}; 95% CI {est - tq * se_t:.4f} to {est + tq * se_t:.4f}')
print(f'naive interval {p_unw - 1.96 * se_srs_unw:.4f} to {p_unw + 1.96 * se_srs_unw:.4f}')
dy = (P.elig & (P.age_group == '18-39')).to_numpy().astype(float)
e1, s1 = ps.taylor_se(y, P.w, P.stratum, P.psu, dy)
_, j1, _ = ps.jackknife_se(y, P.w, P.stratum, P.psu, dy)
m1 = int(dy.sum())
print(f'18-39 domain: n {m1}, estimate {e1:.4f}, Taylor SE {s1:.4f}, jackknife SE {j1:.4f}, '
      f'SRS SE {math.sqrt(e1 * (1 - e1) / m1):.4f}, deff {s1 ** 2 / (e1 * (1 - e1) / m1):.3f}')
sub = P[P.elig & (P.age_group == '18-39')]
e2, s2 = ps.taylor_se(sub.htn, sub.w, sub.stratum, sub.psu)
print(f'18-39 by subsetting first: estimate {e2:.4f}, Taylor SE {s2:.4f} '
      f'(PSUs present {sub.groupby("stratum").psu.nunique().sum()})')
try:
    from statsmodels.stats.weightstats import DescrStatsW
    dw = DescrStatsW(E.htn.to_numpy(), weights=E.w.to_numpy())
    dn = DescrStatsW(E.htn.to_numpy(), weights=(E.w / E.w.mean()).to_numpy())
    print(f'statsmodels DescrStatsW with survey weights: nobs {dw.nobs:,.0f}, std_mean {dw.std_mean:.6f}; '
          f'weights rescaled to mean 1: nobs {dn.nobs:.0f}, std_mean {dn.std_mean:.4f}')
except ImportError:
    print('statsmodels not installed: DescrStatsW check skipped')
# mean systolic pressure, for comparison with the proportion
ys = P.sbp.fillna(0).to_numpy()
es, ss = ps.taylor_se(ys, P.w, P.stratum, P.psu, d)
sd_unw = E.sbp.std()
print(f'mean sbp: unweighted {E.sbp.mean():.2f}, weighted {es:.2f}, Taylor SE {ss:.3f}, '
      f'naive SE {sd_unw / math.sqrt(n):.3f}, deff {ss ** 2 / (sd_unw ** 2 / n):.3f}')
# design effect as for the proportion: SRS variance from the weighted estimate of the population
# variance (the proportion uses p_w(1 - p_w)/n), i.e. sum w (y - ybar_w)^2 / sum w / n
var_w = float(np.sum(E.w * (E.sbp - es) ** 2) / np.sum(E.w))
print(f'mean sbp: SRS SE from the weighted variance {math.sqrt(var_w / n):.3f}, '
      f'deff {ss ** 2 / (var_w / n):.3f}')

print('== 3. sampling designs on the finite population of', len(E))
pop = E.sort_values(['age', 'seqn']).reset_index(drop=True)
N = len(pop)
yv = pop.htn.to_numpy()
ptrue = yv.mean()
nS = 300
grp = pop.age_group.astype(str).to_numpy()
strata = {g: np.flatnonzero(grp == g) for g in ps.AGE_LABELS}
alloc = {g: round(nS * len(ix) / N) for g, ix in strata.items()}
Wh = {g: len(ix) / N for g, ix in strata.items()}
print('true proportion', round(ptrue, 4), 'allocation', alloc, 'sum', sum(alloc.values()))
loc = (pop.stratum * 10 + pop.psu).to_numpy()
clusters = {c: np.flatnonzero(loc == c) for c in np.unique(loc)}
csize = np.array([len(v) for v in clusters.values()])
print('clusters', len(clusters), 'sizes min', csize.min(), 'median', np.median(csize), 'max', csize.max())
# within-cluster homogeneity: intraclass correlation (one-way ANOVA estimator) of htn and of age
def icc(v):
    keys = list(clusters)
    means = np.array([v[clusters[c]].mean() for c in keys])
    sizes = np.array([len(clusters[c]) for c in keys])
    k = len(keys)
    grand = v.mean()
    ssb = np.sum(sizes * (means - grand) ** 2)
    ssw = sum(np.sum((v[clusters[c]] - v[clusters[c]].mean()) ** 2) for c in keys)
    msb, msw = ssb / (k - 1), ssw / (len(v) - k)
    n0 = (len(v) - np.sum(sizes ** 2) / len(v)) / (k - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw)
print(f'intraclass correlation within locations: hypertension {icc(yv):.4f}, age {icc(pop.age.to_numpy().astype(float)):.4f}')
srs_se = math.sqrt(ptrue * (1 - ptrue) / nS * (N - nS) / (N - 1))
print(f'SRS standard error by formula with the finite population correction {srs_se:.4f}')
by_g = {g: yv[ix].mean() for g, ix in strata.items()}
strat_se = math.sqrt(sum(Wh[g] ** 2 * by_g[g] * (1 - by_g[g]) / alloc[g] * (len(strata[g]) - alloc[g]) / (len(strata[g]) - 1)
                         for g in ps.AGE_LABELS))
print('prevalence by age group in the population', {g: round(v, 4) for g, v in by_g.items()})
print(f'stratified standard error by formula {strat_se:.4f}')
within = sum(Wh[g] * by_g[g] * (1 - by_g[g]) for g in ps.AGE_LABELS)
between = sum(Wh[g] * (by_g[g] - ptrue) ** 2 for g in ps.AGE_LABELS)
print(f'p(1-p) {ptrue * (1 - ptrue):.5f} = within {within:.5f} + between {between:.5f}; within share {within / (ptrue * (1 - ptrue)):.4f}')
print('stratum weights W_h', {g: round(v, 4) for g, v in Wh.items()})

K = 2000
keys = np.array(list(clusters))


def designs(rng):
    res = {k: np.empty(K) for k in ('Simple random', 'Stratified by age', 'Systematic, sorted by age',
                                     'Two-stage cluster')}
    for r in range(K):
        s = rng.choice(N, nS, replace=False)
        res['Simple random'][r] = yv[s].mean()
        res['Stratified by age'][r] = sum(Wh[g] * yv[rng.choice(ix, alloc[g], replace=False)].mean()
                                          for g, ix in strata.items())
        step = N / nS
        start = rng.uniform(0, step)
        idx = np.floor(start + step * np.arange(nS)).astype(int)
        res['Systematic, sorted by age'][r] = yv[idx].mean()
        cs = rng.choice(keys, 6, replace=False)
        num = den = 0.0
        for c in cs:
            ix = clusters[c]
            take = rng.choice(ix, 50, replace=False)
            wgt = (len(keys) / 6) * (len(ix) / 50)
            num += wgt * yv[take].sum()
            den += wgt * 50
        res['Two-stage cluster'][r] = num / den
    return res


sim = {}
for seed in ps.SEEDS:
    rng = np.random.default_rng(seed)
    res = designs(rng)
    for k, v in res.items():
        sim.setdefault(k, {'se': [], 'bias': []})
        sim[k]['se'].append(v.std(ddof=1))
        sim[k]['bias'].append(v.mean() - ptrue)
rows = []
for k, v in sim.items():
    m = ps.median_iqr(v['se'])
    b = ps.median_iqr(v['bias'])
    print(f'{k}: SE {ps.fmt(m)}; bias {b[0]:+.4f} (IQR {b[1]:+.4f} to {b[2]:+.4f}); '
          f'variance ratio to SRS {m[0] ** 2 / ps.median_iqr(sim["Simple random"]["se"])[0] ** 2:.3f}')
    rows.append({'design': k, 'se': m, 'bias': b})
out['designs'] = rows
out['srs_formula'] = srs_se

# systematic sampling on a list with a period: the same population ordered so that the
# list alternates by sex within each age, then every k-th with an even k
alt = E.sort_values(['sex', 'seqn']).reset_index(drop=True)
men = alt[alt.sex == 1].reset_index(drop=True)
women = alt[alt.sex == 2].reset_index(drop=True)
m_ = min(len(men), len(women))
inter = pd.concat([men.iloc[:m_], women.iloc[:m_]]).sort_index(kind='stable').reset_index(drop=True)
print('interleaved list: rows', len(inter), 'first sexes', inter.sex.iloc[:6].tolist())
k_even = 16
res_sex = []
for start in range(k_even):
    s = inter.iloc[start::k_even]
    res_sex.append((start, len(s), (s.sex == 1).mean()))
print('every 16th from an interleaved list: share men by start', sorted({round(r[2], 3) for r in res_sex}))

print('== 4. observational association: medication')
for v, nm in [(1, 'taking medication'), (0, 'not taking')]:
    s = E[E.med == v]
    print(f'{nm}: n {len(s)}, mean sbp {s.sbp.mean():.2f}, mean age {s.age.mean():.1f}')
for g in ps.AGE_LABELS:
    s = E[E.age_group == g]
    a, b = s[s.med == 1].sbp.mean(), s[s.med == 0].sbp.mean()
    print(f'  {g}: on medication {a:.2f} (n {int((s.med == 1).sum())}), not {b:.2f}, difference {a - b:.2f}')

print('== 5. self-selection against random assignment (treatment has no effect)')
ages = E.age.to_numpy().astype(float)
sbp = E.sbp.to_numpy()
nE = 200
diff_self, diff_rand, sig_self, sig_rand, age_self, age_rand = [], [], [], [], [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(1000 + seed)
    ds, dr, ss_, sr, as_, ar = [], [], [], [], [], []
    for r in range(K):
        idx = rng.choice(len(E), nE, replace=False)
        a, yy = ages[idx], sbp[idx]
        p_opt = 1 / (1 + np.exp(-(a - 50) / 10))
        t_self = rng.random(nE) < p_opt
        t_rand = rng.permutation(np.repeat([True, False], nE // 2))
        for t, dl, sl, al in ((t_self, ds, ss_, as_), (t_rand, dr, sr, ar)):
            dl.append(yy[t].mean() - yy[~t].mean())
            sl.append(stats.ttest_ind(yy[t], yy[~t], equal_var=False).pvalue < 0.05)
            al.append(a[t].mean() - a[~t].mean())
    diff_self.append(np.mean(ds)); diff_rand.append(np.mean(dr))
    sig_self.append(np.mean(ss_)); sig_rand.append(np.mean(sr))
    age_self.append(np.mean(as_)); age_rand.append(np.mean(ar))
    if seed == 0:
        out['experiment_seed0'] = {'self': ds, 'rand': dr}
        print(f'seed 0: SD of the randomized difference {np.std(dr, ddof=1):.3f}, '
              f'SD of the self-selected difference {np.std(ds, ddof=1):.3f}')
print('self-selected: mean difference', ps.fmt(ps.median_iqr(diff_self)), 'share p<0.05', ps.fmt(ps.median_iqr(sig_self)),
      'age gap', ps.fmt(ps.median_iqr(age_self)))
print('randomized:    mean difference', ps.fmt(ps.median_iqr(diff_rand)), 'share p<0.05', ps.fmt(ps.median_iqr(sig_rand)),
      'age gap', ps.fmt(ps.median_iqr(age_rand)))
out['experiment'] = {'self': ps.median_iqr(diff_self), 'rand': ps.median_iqr(diff_rand),
                     'sig_self': ps.median_iqr(sig_self), 'sig_rand': ps.median_iqr(sig_rand)}

print('== 6. a large self-selected sample against a small random one')
# volunteers: the chance of joining rises with age (odds doubling every 20 years)
pv = np.exp(np.log(2) * (ages - 18) / 20)
pv = pv / pv.sum()
yh = E.htn.to_numpy()
pt = yh.mean()
err_vol, err_srs = [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(2000 + seed)
    vol = rng.choice(len(E), 2000, replace=False, p=pv)
    err_vol.append(yh[vol].mean() - pt)
    e = [yh[rng.choice(len(E), 100, replace=False)].mean() - pt for _ in range(K)]
    err_srs.append(np.sqrt(np.mean(np.square(e))))
print(f'true {pt:.4f}; volunteer sample of 2,000: error {ps.fmt(ps.median_iqr(err_vol))}; '
      f'mean age of volunteers in seed 0 sample below')
rng = np.random.default_rng(2000)
vol0 = rng.choice(len(E), 2000, replace=False, p=pv)
print(f'  seed 0 volunteers: mean age {ages[vol0].mean():.1f} vs population {ages.mean():.1f}; '
      f'prevalence {yh[vol0].mean():.4f}')
print(f'random sample of 100: root mean squared error {ps.fmt(ps.median_iqr(err_srs))}; '
      f'formula SE {math.sqrt(pt * (1 - pt) / 100 * (len(E) - 100) / (len(E) - 1)):.4f}')

dsdata.save('data-collection-and-sampling', dsdata.jsonable(out))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(v, nd):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: why the two-stage cluster design came out below 1 + (m - 1) rho.
# Linearized variance of the ratio estimator sum_c N_c ybar_c / sum_c N_c for 6 of 30 locations,
# 50 adults in each, both stages without replacement (Theorem 7 of survey-sampling-designs).
keys_ = list(clusters)
Nc = np.array([len(clusters[c]) for c in keys_], dtype=float)
Pc = np.array([yv[clusters[c]].mean() for c in keys_])
Sc2 = np.array([yv[clusters[c]].var(ddof=1) for c in keys_])
M_, m_, nc_ = len(keys_), 6, 50
Nbar = Nc.mean()
Sb2 = float(np.sum((Nc * (Pc - ptrue)) ** 2) / (M_ - 1))
v1 = (1 - m_ / M_) / m_ * Sb2 / Nbar ** 2
v2 = float(np.sum(Nc ** 2 * (1 - nc_ / Nc) * Sc2 / nc_)) / (M_ * m_) / Nbar ** 2
v1r = Sb2 / m_ / Nbar ** 2
v2r = float(np.sum(Nc ** 2 * Sc2 / nc_)) / (M_ * m_) / Nbar ** 2
srs_v = ptrue * (1 - ptrue) / nS * (N - nS) / (N - 1)
srs_v_wr = ptrue * (1 - ptrue) / nS
rho_h = icc(yv)
print(f'P1: Kish 1 + 49 rho = {1 + 49 * rho_h:.3f}; linearized SE with both fpcs {np.sqrt(v1 + v2):.4f} '
      f'(ratio to SRS {(v1 + v2) / srs_v:.3f}); first stage {v1:.6f}, second {v2:.6f}; '
      f'without fpcs SE {np.sqrt(v1r + v2r):.4f} (ratio to SRS with replacement {(v1r + v2r) / srs_v_wr:.3f}); '
      f'mean location size {Nbar:.1f}')
assert rhu(1 + 49 * rho_h, 2) == 1.53
assert rhu(np.sqrt(v1 + v2), 4) == 0.0335 and rhu((v1 + v2) / srs_v, 2) == 1.45
assert rhu(np.sqrt(v1r + v2r), 4) == 0.0387 and rhu((v1r + v2r) / srs_v_wr, 2) == 1.81
assert rhu(v1 / (v1 + v2), 2) == 0.47 and rhu(Nbar, 1) == 172.7
assert rhu(1 - m_ / M_, 1) == 0.8 and rhu(np.median(1 - nc_ / Nc), 2) == 0.71
# the formula's own assumptions: first stage with replacement (f1 dropped), second-stage fpc kept,
# compared with a simple random sample drawn with replacement; then f1 restored; then the WOR base.
# (Dropping f2 too, as in the 1.81 above, is not the formula's assumption: its derivation keeps 1 - m/M.)
ratio_f1_dropped = (v1r + v2) / srs_v_wr
ratio_wr = (v1 + v2) / srs_v_wr
wor_factor = (N - nS) / (N - 1)
print(f'    f1 dropped, f2 kept: {ratio_f1_dropped:.3f}; both fpcs against SRS with replacement {ratio_wr:.3f}; '
      f'WOR factor {wor_factor:.3f}; against SRS without replacement {ratio_wr / wor_factor:.3f}')
assert rhu(ratio_f1_dropped, 2) == 1.52 and rhu(ratio_wr, 2) == 1.36 and rhu(wor_factor, 3) == 0.942
assert abs(ratio_wr / wor_factor - (v1 + v2) / srs_v) < 1e-12 and rhu(ratio_wr / wor_factor, 2) == 1.45
# equal location sizes (every M_i = mean size), same prevalences and within-location variances, same p
Meq = np.full(M_, Nbar)
Sb2_eq = float(np.sum((Meq * (Pc - ptrue)) ** 2) / (M_ - 1))
v1e = (1 - m_ / M_) / m_ * Sb2_eq / Nbar ** 2
v2e = float(np.sum(Meq ** 2 * (1 - nc_ / Meq) * Sc2 / nc_)) / (M_ * m_) / Nbar ** 2
print(f'    equal sizes: ratio to SRS without replacement {(v1e + v2e) / srs_v:.3f} (actual sizes {(v1 + v2) / srs_v:.3f})')
assert rhu((v1e + v2e) / srs_v, 2) == 1.49 and (v1e + v2e) > (v1 + v2)

# Problem 2: the jackknife and Taylor linearization agree to first order with two PSUs per stratum
diff_tj = se_j - se_t
print(f'P2: Taylor SE {se_t:.6f}, jackknife SE {se_j:.6f}, difference {diff_tj:.2e}')
assert abs(diff_tj) < 5e-6 and rhu(se_t, 4) == rhu(se_j, 4) == 0.0132
# first-order replicate changes equal the PSU-total differences of the linearized values
zlin = P.w.to_numpy() * d * (y - est) / np.sum(P.w.to_numpy() * d)
strat_a, psu_a = P.stratum.to_numpy(), P.psu.to_numpy()
tot_z = {(h, i): zlin[(strat_a == h) & (psu_a == i)].sum() for h in np.unique(strat_a) for i in (1, 2)}
_, _, reps_all = ps.jackknife_se(y, P.w, P.stratum, P.psu, d)
lin_changes = []
for h in np.unique(strat_a):
    lin_changes += [tot_z[(h, 2)] - tot_z[(h, 1)], tot_z[(h, 1)] - tot_z[(h, 2)]]
lin_changes = np.array(lin_changes)
act_changes = reps_all - est
print(f'    largest replicate change {np.max(np.abs(act_changes)):.5f}; largest gap from the linear '
      f'approximation {np.max(np.abs(act_changes - lin_changes)):.2e}')
assert np.max(np.abs(act_changes - lin_changes)) < 1e-4
assert abs(np.sum(np.square(lin_changes)) / 2 - se_t ** 2) < 1e-15

# Problem 3: the volunteers' bias, and why it does not shrink with the sample size
p_first = float(np.sum(pv * yh))
bias_first = p_first - pt
age_first = float(np.sum(pv * ages))
print(f'P3: one volunteer drawn with chances pv: P(hypertension) {p_first:.4f}, bias {bias_first:.4f}, '
      f'mean age {age_first:.1f}')
assert rhu(p_first, 4) == 0.6855 and rhu(bias_first, 4) == 0.1380 and rhu(age_first, 1) == 60.8
cov_form = float(np.mean((pv * len(E) - 1) * (yh - pt)))
assert abs(cov_form - bias_first) < 1e-12
vb = {}
for nv in (100, 2000):
    errs = []
    for seed in ps.SEEDS:
        rg = np.random.default_rng(3000 + seed)
        errs.append(np.mean([yh[rg.choice(len(E), nv, replace=False, p=pv)].mean() - pt for _ in range(100)]))
    vb[nv] = ps.median_iqr(errs)
    print(f'    volunteer samples of {nv}: mean error {ps.fmt(vb[nv])} (100 samples per seed, 30 seeds)')
assert rhu(vb[100][0], 3) == 0.135 and rhu(vb[2000][0], 3) == 0.111
srs100 = math.sqrt(pt * (1 - pt) / 100 * (len(E) - 100) / (len(E) - 1))
assert rhu(srs100, 4) == 0.0493

# Open question: the other published prevalences of NCHS Data Brief 364 (crude, 2017-2018)
published = {'40-59': 0.545, '60+': 0.745, 'men': 0.525, 'women': 0.440}
mine = {g: ps.wmean(E[E.age_group == g].htn, E[E.age_group == g].w) for g in ('40-59', '60+')}
mine['men'] = ps.wmean(E[E.sex == 1].htn, E[E.sex == 1].w)
mine['women'] = ps.wmean(E[E.sex == 2].htn, E[E.sex == 2].w)
for g in published:
    print(f'OQ: {g}: weighted {mine[g]:.4f} against published {published[g]:.3f}, gap {100 * (mine[g] - published[g]):+.2f} points')
assert [rhu(100 * mine[g], 1) for g in published] == [54.7, 74.4, 52.8, 43.8]
for g, ses in (('40-59', 0.0251), ('60+', 0.0161)):
    dg = (P.elig & (P.age_group == g)).to_numpy().astype(float)
    assert rhu(ps.taylor_se(y, P.w, P.stratum, P.psu, dg)[1], 4) == ses
print('review pass: all assertions passed')
