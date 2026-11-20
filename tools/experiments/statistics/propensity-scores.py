"""Numbers for the library article propensity-scores (Statistics / Study Design, Sampling and Causal Inference).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 10 seconds (Python 3.13).

Data: the 4,200 former and never smokers among the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk(),
joined by respondent number with DEMO_J (already pinned by SHA-256 in applied-statistics/statdata.py) for
race and Hispanic origin (RIDRETH3), education (DMDEDUC2 for adults 20 and over, DMDEDUC3 mapped to the same five levels for
adults aged 18 and 19) and the ratio of family
income to poverty (INDFMPIR). No survey weights: the adults are a finite population, as in the course pages.

What is computed
1. NHANES: the covariates; how many cells a full cross-classification needs and how many hold both groups;
   the propensity score by logistic regression; overlap; balance (standardized differences) before and after
   weighting; crude, outcome-regression, inverse-probability-weighted, doubly robust, subclassified and matched
   estimates of the risk difference and risk ratio; a nonparametric bootstrap (500 resamples, seed 31,000,000).
2. Simulations with known truth (30 seeds, 30,000,000 + seed, 2,000 units each): two normal covariates, a
   quadratic term in the true propensity and outcome; crude, regression, IPW (true and estimated score), AIPW,
   subclassification on quintiles and nearest-neighbor matching, with each working model right or wrong.
3. Poor overlap (30 seeds, 32,000,000 + seed): weights, effective sample sizes, trimming at [0.1, 0.9] and
   the trimmed population's effect by numerical integration.
4. Exact checks: with a discrete covariate and the score estimated by cell frequencies, IPW equals
   subclassification; the variance of IPW with the true and with the estimated score in one cell; the
   double-robustness identity on a three-point covariate; worked problems.

Run: python tools/experiments/statistics/propensity-scores.py   (add --draft before the article exists)
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import probdata as pb  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('propensity-scores', allow_missing='--draft' in sys.argv)
SEEDS = range(30)


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, float), [25, 50, 75])
    return float(m), float(q1), float(q3)


def logit_fit(X, y, w=None, tol=1e-10, maxit=100):
    """Logistic regression by Newton's method (maximum likelihood); returns the coefficients."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    beta = np.zeros(X.shape[1])
    for _ in range(maxit):
        eta = X @ beta
        p = 1 / (1 + np.exp(-eta))
        g = X.T @ (w * (y - p))
        H = (X * (w * p * (1 - p))[:, None]).T @ X
        step = np.linalg.solve(H, g)
        beta = beta + step
        if np.max(np.abs(step)) < tol * (1 + np.max(np.abs(beta))):
            return beta
    raise RuntimeError('no convergence')


def expit(z):
    return 1 / (1 + np.exp(-z))


def ols_pred(Xfit, yfit, Xnew):
    b = np.linalg.lstsq(Xfit, yfit, rcond=None)[0]
    return Xnew @ b


def estimators(W, Y, e_hat, m1, m0):
    """Hajek IPW, AIPW (both for the ATE), given a fitted score and fitted outcome means."""
    w1 = W / e_hat
    w0 = (1 - W) / (1 - e_hat)
    hajek = np.sum(w1 * Y) / np.sum(w1) - np.sum(w0 * Y) / np.sum(w0)
    aipw = np.mean(m1 + W * (Y - m1) / e_hat) - np.mean(m0 + (1 - W) * (Y - m0) / (1 - e_hat))
    return hajek, aipw


def subclass(W, Y, e_hat, k=5):
    cuts = np.quantile(e_hat, np.linspace(0, 1, k + 1))
    idx = np.clip(np.searchsorted(cuts, e_hat, side='right') - 1, 0, k - 1)
    est = 0.0
    for j in range(k):
        s = idx == j
        assert W[s].sum() > 0 and (1 - W[s]).sum() > 0
        est += s.mean() * (Y[s & (W == 1)].mean() - Y[s & (W == 0)].mean())
    return est


def nn_match_index(src, dst):
    """For each value in src, the index in dst of its nearest value (ties to the lower one)."""
    order = np.argsort(dst, kind='stable')
    ds = dst[order]
    pos = np.searchsorted(ds, src)
    lo = np.clip(pos - 1, 0, len(ds) - 1)
    hi = np.clip(pos, 0, len(ds) - 1)
    pick = np.where(np.abs(src - ds[lo]) <= np.abs(ds[hi] - src), lo, hi)
    return order[pick]


def match_ate(W, Y, lp):
    """1-nearest-neighbor matching with replacement on the (logit) score, both directions: the ATE."""
    t = np.where(W == 1)[0]
    c = np.where(W == 0)[0]
    y1 = Y.astype(float).copy()
    y0 = Y.astype(float).copy()
    y0[t] = Y[c[nn_match_index(lp[t], lp[c])]]
    y1[c] = Y[t[nn_match_index(lp[c], lp[t])]]
    return np.mean(y1 - y0)


def match_att(W, Y, lp):
    t = np.where(W == 1)[0]
    c = np.where(W == 0)[0]
    j = c[nn_match_index(lp[t], lp[c])]
    return Y[t].mean(), Y[j].mean(), len(np.unique(j))


# ======================================================================================== 1. NHANES
r = pb.nhanes_risk()
demo = sd.read_xpt('DEMO_J.xpt')[['SEQN', 'RIDRETH3', 'DMDEDUC2', 'DMDEDUC3', 'INDFMPIR']]
s = r[r.smoke != 'current'].merge(demo, on='SEQN', how='left', validate='one_to_one').reset_index(drop=True)
N = len(s)
assert N == 4200
W = (s.smoke == 'former').to_numpy().astype(int)
D = s.diabetes.to_numpy().astype(float)
age = s.age.to_numpy().astype(float)
male = (s.sex == 1).to_numpy().astype(float)
race = s.RIDRETH3.to_numpy().astype(int)
edu = s.DMDEDUC2.to_numpy()
edu3 = s.DMDEDUC3.to_numpy()
pir = s.INDFMPIR.to_numpy()
assert np.all(np.isnan(edu) == (age < 20)), 'DMDEDUC2 is missing exactly for adults under 20'
# Adults 18-19 have their education in DMDEDUC3 (ages 6-19; codebook of DEMO_J): mapped into the five
# DMDEDUC2 levels: grades 0-8 and codes 55, 66 -> 1 (less than 9th grade); grades 9-12 -> 2 (9-11th grade,
# which in DMDEDUC2 includes 12th grade with no diploma); 13 (high school graduate) and 14 (GED) -> 3;
# 15 (more than high school) -> 4 (some college). The 5 adults 20+ answering 'refused' or 'don't know' (7, 9)
# are counted with the high-school level (the reference).
young = age < 20
assert np.all(~np.isnan(edu3[young])), 'every adult under 20 has DMDEDUC3'
e3 = edu3[young].astype(int)
assert set(e3) <= set(range(16)) | {55, 66}
map3 = np.select([(e3 <= 8) | (e3 == 55) | (e3 == 66), e3 <= 12, e3 <= 14], [1, 2, 3], 4)
edu_c = np.where(np.isnan(edu) | (edu > 5), 3, np.nan_to_num(edu)).astype(int)
edu_c[young] = map3
n_edu_miss = int(np.sum(~young & (edu > 5)))
n_under20 = int(np.sum(young))
print('  under-20 education levels:', {k: int(np.sum(map3 == k)) for k in range(1, 5)})
page.text('n edu refused', f'{n_edu_miss}', near='refused')
pir_c = np.select([np.isnan(pir), pir < 1, pir < 2, pir < 4], [0, 1, 2, 3], 4)
n_pir_miss = int(np.sum(pir_c == 0))
page.text('n under 20', f'{n_under20}', near='aged 18 or 19')
page.text('n pir missing', f'{n_pir_miss}', near='income')

agegrp = s.agegrp.to_numpy().astype(int)
cells = {}
for i in range(N):
    k = (agegrp[i], int(male[i]), race[i], edu_c[i], pir_c[i])
    cells.setdefault(k, [0, 0])[W[i]] += 1
n_possible = 3 * 2 * 6 * 5 * 5
both = [k for k, v in cells.items() if v[0] > 0 and v[1] > 0]
in_both = sum(sum(cells[k]) for k in both)
page.text('cells possible', f'{n_possible:,}', section='Too many strata')
page.text('cells nonempty', f'{len(cells)}', section='Too many strata')
page.text('cells with both', f'{len(both)}', section='Too many strata')
page.show('share in cells with both', Fr(in_both, N), 3, section='Too many strata')
single = sum(1 for v in cells.values() if sum(v) == 1)
page.text('cells with one adult', f'{single}', section='Too many strata')


def design(age, male, race, edu_c, pir_c):
    a = (age - 50) / 10
    cols = [np.ones(len(age)), a, a ** 2, a ** 3, male]
    cols += [(race == k).astype(float) for k in (1, 2, 4, 6, 7)]          # reference: non-Hispanic White (3)
    cols += [(edu_c == k).astype(float) for k in (1, 2, 4, 5)]            # reference: high school (3)
    cols += [(pir_c == k).astype(float) for k in (0, 1, 2, 3)]            # reference: 4 or more times poverty
    return np.column_stack(cols)


X = design(age, male, race, edu_c, pir_c)
NAMES = ['age/10', '(age/10)^2', '(age/10)^3', 'male', 'Mexican American', 'Other Hispanic', 'NH Black',
         'NH Asian', 'Other race', 'less than 9th', '9-11th', 'some college', 'college graduate',
         'PIR missing', 'PIR <1', 'PIR 1-2', 'PIR 2-4']
assert X.shape[1] == 1 + len(NAMES)
page.text('number of score coefficients', f'{X.shape[1]}', near='coefficients')


def analyze(W, D, X, want_balance=False):
    b = logit_fit(X, W)
    e = expit(X @ b)
    lp = X @ b
    b1 = logit_fit(X[W == 1], D[W == 1])
    b0 = logit_fit(X[W == 0], D[W == 0])
    m1 = expit(X @ b1)
    m0 = expit(X @ b0)
    out = {}
    out['crude'] = (D[W == 1].mean(), D[W == 0].mean())
    out['regression'] = (m1.mean(), m0.mean())
    w1 = W / e
    w0 = (1 - W) / (1 - e)
    out['ipw'] = (np.sum(w1 * D) / np.sum(w1), np.sum(w0 * D) / np.sum(w0))
    out['aipw'] = (np.mean(m1 + W * (D - m1) / e), np.mean(m0 + (1 - W) * (D - m0) / (1 - e)))
    cuts = np.quantile(e, np.linspace(0, 1, 6))
    idx = np.clip(np.searchsorted(cuts, e, side='right') - 1, 0, 4)
    r1 = r0 = 0.0
    for j in range(5):
        sj = idx == j
        r1 += sj.mean() * D[sj & (W == 1)].mean()
        r0 += sj.mean() * D[sj & (W == 0)].mean()
    out['subclass'] = (r1, r0)
    # effect on the treated: matching and weighting
    mt1, mt0, nused = match_att(W, D, lp)
    out['match_att'] = (mt1, mt0)
    wt = (1 - W) * e / (1 - e)
    out['ipw_att'] = (D[W == 1].mean(), np.sum(wt * D) / np.sum(wt))
    out['reg_att'] = (D[W == 1].mean(), m0[W == 1].mean())
    extra = {'e': e, 'lp': lp, 'nused': nused, 'idx': idx}
    return out, extra


res, ex = analyze(W, D, X)
# sensitivity to one coding choice: the 231 adults under 20 all put at the high-school level instead
edu_alt = edu_c.copy()
edu_alt[young] = 3
res_alt, _ = analyze(W, D, design(age, male, race, edu_alt, pir_c))
for k in ('aipw', 'ipw', 'match_att'):
    print(f'  alt coding {k}: RD {100 * (res_alt[k][0] - res_alt[k][1]):.3f}')
page.show('alt match RD', 100 * (res_alt['match_att'][0] - res_alt['match_att'][1]), 1, section='The NHANES example')
page.show('alt aipw RD', 100 * (res_alt['aipw'][0] - res_alt['aipw'][1]), 1, section='The NHANES example')
# how many former smokers get a different nearest never smoker under the alternative coding
lp_alt = design(age, male, race, edu_alt, pir_c) @ logit_fit(design(age, male, race, edu_alt, pir_c), W)
lp_main = X @ logit_fit(X, W)
tt, cc = np.where(W == 1)[0], np.where(W == 0)[0]
n_changed = int(np.sum(cc[nn_match_index(lp_main[tt], lp_main[cc])] != cc[nn_match_index(lp_alt[tt], lp_alt[cc])]))
page.text('changed matches', f'{n_changed}', section='The NHANES example', near='different nearest')
page.show('share of adults recoded (%)', Fr(int(young.sum()), N) * 100, 1, section='The NHANES example')
e = ex['e']
sec = 'The NHANES example'
for k in ('crude', 'regression', 'ipw', 'aipw', 'subclass', 'match_att', 'ipw_att', 'reg_att'):
    p1_, p0_ = res[k]
    print(f'  {k:10s} risk1 {p1_:.4f} risk0 {p0_:.4f} RD {100 * (p1_ - p0_):.2f} RR {p1_ / p0_:.3f}')

# overlap
page.show('e min former', e[W == 1].min(), 3, section=sec)
page.show('e max former', e[W == 1].max(), 3, section=sec)
page.show('e min never', e[W == 0].min(), 3, section=sec)
page.show('e max never', e[W == 0].max(), 3, section=sec)
page.show('mean e former', e[W == 1].mean(), 3, section=sec)
page.show('mean e never', e[W == 0].mean(), 3, section=sec)
wipw = np.where(W == 1, 1 / e, 1 / (1 - e))
page.show('largest weight', wipw.max(), 1, section=sec)
for g_, lab in ((1, 'former'), (0, 'never')):
    ww = wipw[W == g_]
    page.show(f'ESS {lab}', ww.sum() ** 2 / np.sum(ww ** 2), 0, section=sec)


# balance: standardized difference of each covariate, unweighted and weighted
def smd(x, W, w=None):
    w = np.ones(len(x)) if w is None else w
    m1 = np.sum(w * W * x) / np.sum(w * W)
    m0 = np.sum(w * (1 - W) * x) / np.sum(w * (1 - W))
    v1 = x[W == 1].var(ddof=1)
    v0 = x[W == 0].var(ddof=1)
    return (m1 - m0) / math.sqrt((v1 + v0) / 2)


bal = [(nm, smd(X[:, j + 1], W), smd(X[:, j + 1], W, wipw)) for j, nm in enumerate(NAMES)]
before = max(abs(b) for _, b, _ in bal)
after = max(abs(a) for _, _, a in bal)
for nm, b_, a_ in bal:
    print(f'    SMD {nm:18s} before {b_:+.3f} after {a_:+.3f}')
page.show('max SMD before', before, 2, section=sec)
page.show('max SMD after', after, 3, section=sec)
page.show('SMD age before', bal[0][1], 2, section=sec)
page.show('SMD male before', bal[3][1], 2, section=sec)
page.show('SMD age after', bal[0][2], 3, section=sec)
page.text('n over 0.1 before', f'{sum(abs(b) > 0.1 for _, b, _ in bal)}', section=sec, near='0.1')

# estimates on the page
for k in ('crude', 'regression', 'ipw', 'aipw', 'subclass', 'match_att', 'ipw_att', 'reg_att'):
    p1_, p0_ = res[k]
    page.show(f'{k} RD', 100 * (p1_ - p0_), 1, section=sec)
    page.show(f'{k} RR', p1_ / p0_, 2, section=sec)
for k in ('crude', 'regression', 'ipw', 'aipw', 'subclass', 'match_att', 'ipw_att', 'reg_att'):
    page.show(f'{k} risk former', res[k][0], 3, section=sec)
    page.show(f'{k} risk never', res[k][1], 3, section=sec)
page.text('matched controls used', f'{ex["nused"]}', section=sec, near='distinct')

# bootstrap
B = 500
rng = np.random.default_rng(31_000_000)
boot = {k: [] for k in ('crude', 'regression', 'ipw', 'aipw', 'match_att')}
for bb in range(B):
    ii = rng.integers(0, N, N)
    rb, _ = analyze(W[ii], D[ii], X[ii])
    for k in boot:
        boot[k].append(rb[k])
for k in boot:
    a_ = np.array(boot[k])
    rd = 100 * (a_[:, 0] - a_[:, 1])
    rr = a_[:, 0] / a_[:, 1]
    lo, hi = np.percentile(rd, [2.5, 97.5])
    lo2, hi2 = np.percentile(rr, [2.5, 97.5])
    print(f'  boot {k}: RD ({lo:.2f}, {hi:.2f}) RR ({lo2:.3f}, {hi2:.3f})')
    page.show(f'boot {k} RD lo', lo, 1, section=sec)
    page.show(f'boot {k} RD hi', hi, 1, section=sec)
    page.show(f'boot {k} RR lo', lo2, 2, section=sec)
    page.show(f'boot {k} RR hi', hi2, 2, section=sec)
# E-value (VanderWeele and Ding 2017, as given by Ding 2024, Definition 17.1): rr + sqrt(rr (rr - 1))
rr_aipw = res['aipw'][0] / res['aipw'][1]
ev = rr_aipw + math.sqrt(rr_aipw * (rr_aipw - 1))
page.show('E-value AIPW', ev, 2, section=sec)
rr_crude = res['crude'][0] / res['crude'][1]
page.show('E-value crude', rr_crude + math.sqrt(rr_crude * (rr_crude - 1)), 2, section=sec)
np.savez(HERE / 'data' / 'propensity-scores-nhanes.npz', e=e, W=W,
         smd_before=np.array([b for _, b, _ in bal]), smd_after=np.array([a for _, _, a in bal]),
         names=np.array(NAMES))

# ======================================================================================== 2. simulations
# X1, X2 iid N(0,1); logit e(x) = -0.4 + 0.6 x1 - 0.6 x2 + 0.5 (x1^2 - 1);
# Y(0) = x1 + x2 + (x1^2 - 1) + eps, tau(x) = 1 + 0.5 x1, eps ~ N(0,1). ATE = 1.
B0, B1, B2, BQ = -0.4, 0.6, -0.6, 0.5


def true_e(x1, x2, k=1.0):
    return expit(k * (B0 + B1 * x1 + B2 * x2 + BQ * (x1 ** 2 - 1)))


def simulate(seed, n=2000, k=1.0, base=30_000_000):
    g = np.random.default_rng(base + seed)
    x1 = g.standard_normal(n)
    x2 = g.standard_normal(n)
    e0 = true_e(x1, x2, k)
    Wt = (g.random(n) < e0).astype(int)
    y0 = x1 + x2 + (x1 ** 2 - 1) + g.standard_normal(n)
    y1 = y0 + 1 + 0.5 * x1
    Y = np.where(Wt == 1, y1, y0)
    return x1, x2, e0, Wt, Y


EST = ['crude', 'regression', 'ipw_true', 'ipw_ht_est', 'ipw', 'aipw', 'subclass', 'match']
SCEN = {'both right': (True, True), 'outcome wrong': (True, False), 'score wrong': (False, True),
        'both wrong': (False, False)}
sim = {sc: {k: [] for k in EST} for sc in SCEN}
for seed in SEEDS:
    x1, x2, e0, Wt, Y = simulate(seed)
    n = len(Y)
    Xq = np.column_stack([np.ones(n), x1, x2, x1 ** 2])
    Xl = Xq[:, :3]
    for sc, (ps_right, out_right) in SCEN.items():
        Xp = Xq if ps_right else Xl
        Xo = Xq if out_right else Xl
        eh = expit(Xp @ logit_fit(Xp, Wt))
        m1 = ols_pred(Xo[Wt == 1], Y[Wt == 1], Xo)
        m0 = ols_pred(Xo[Wt == 0], Y[Wt == 0], Xo)
        hj, ai = estimators(Wt, Y, eh, m1, m0)
        d = sim[sc]
        d['crude'].append(Y[Wt == 1].mean() - Y[Wt == 0].mean())
        d['regression'].append(np.mean(m1 - m0))
        d['ipw_true'].append(np.mean(Wt * Y / e0) - np.mean((1 - Wt) * Y / (1 - e0)))
        d['ipw_ht_est'].append(np.mean(Wt * Y / eh) - np.mean((1 - Wt) * Y / (1 - eh)))
        d['ipw'].append(hj)
        d['aipw'].append(ai)
        d['subclass'].append(subclass(Wt, Y, eh))
        d['match'].append(match_ate(Wt, Y, np.log(eh / (1 - eh))))
sec = 'Simulations with a known answer'
shown = {}
for sc in SCEN:
    for k in EST:
        m, q1, q3 = med_iqr(sim[sc][k])
        shown[sc, k] = (m, q1, q3)
        print(f'  {sc:14s} {k:11s} median {m:.3f} IQR ({q1:.3f}, {q3:.3f})')
# what goes on the page: every scenario's line for the estimators that depend on it
ROW = {sc: EST for sc in SCEN}
for sc, ks in ROW.items():
    for k in ks:
        m, q1, q3 = shown[sc, k]
        page.text(f'{sc} {k}', f'{m:.3f} ({q1:.3f} to {q3:.3f})'.replace('-', '−'), section=sec)
for k in ('crude', 'ipw_true', 'ipw_ht_est'):
    m, q1, q3 = shown['both right', k]
    page.text(f'{k}', f'{m:.3f} ({q1:.3f} to {q3:.3f})'.replace('-', '−'), section=sec)
np.savez(HERE / 'data' / 'propensity-scores-sim.npz', scenarios=np.array(list(SCEN)), estimators=np.array(EST),
         values=np.array([[sim[sc][k] for k in EST] for sc in SCEN]))
# IQR widths for true vs estimated score
iqr_true = shown['both right', 'ipw_true'][2] - shown['both right', 'ipw_true'][1]
iqr_est = shown['both right', 'ipw_ht_est'][2] - shown['both right', 'ipw_ht_est'][1]
page.show('IQR width true score', iqr_true, 3, section=sec)
page.show('IQR width estimated score', iqr_est, 3, section=sec)
sd_true = np.std(sim['both right']['ipw_true'], ddof=1)
sd_est = np.std(sim['both right']['ipw_ht_est'], ddof=1)
mean_true = math.fsum(sim['both right']['ipw_true']) / len(SEEDS)
page.show('mean true-score IPW', mean_true, 3, section=sec)
page.show('se of that mean', sd_true / math.sqrt(len(SEEDS)), 3, section=sec)
page.show('sd true score', sd_true, 3, section=sec)
page.show('sd est score', sd_est, 3, section=sec)

# population quantities by Gauss-Hermite quadrature: P(W = 1), ATT
gx, gw = np.polynomial.hermite_e.hermegauss(120)
gw = gw / gw.sum()
X1g, X2g = np.meshgrid(gx, gx, indexing='ij')
Wg = np.outer(gw, gw)
eg = true_e(X1g, X2g)
pW = float(np.sum(Wg * eg))
att = 1 + 0.5 * float(np.sum(Wg * eg * X1g)) / pW
page.show('P(W=1)', pW, 3, section=sec)
page.show('ATT sim', att, 3, section=sec)

# why the doubly robust estimator fails worst with both models wrong: probability limits of the two brackets'
# biases (Theorem 5) at the probability limits of the two linear working models, all by Gauss-Hermite
# quadrature (200 x 200 nodes): the population logistic fit solves E[(e(X) - pi(X)) x] = 0, and the
# population least-squares fits in each arm weight by e(X) and 1 - e(X).
qz, qw = np.polynomial.hermite_e.hermegauss(200)
qw = qw / qw.sum()
Q1, Q2 = np.meshgrid(qz, qz, indexing='ij')
x1, x2, QW = Q1.ravel(), Q2.ravel(), np.outer(qw, qw).ravel()
eL = true_e(x1, x2)
mu0L = x1 + x2 + (x1 ** 2 - 1)
mu1L = mu0L + 1 + 0.5 * x1
XL = np.column_stack([np.ones_like(x1), x1, x2])
bL = np.zeros(3)
for _ in range(100):
    pL = expit(XL @ bL)
    stepL = np.linalg.solve((XL * (QW * pL * (1 - pL))[:, None]).T @ XL, XL.T @ (QW * (eL - pL)))
    bL = bL + stepL
    if np.max(np.abs(stepL)) < 1e-13:
        break
piL = expit(XL @ bL)


def pop_ls(wt, y):
    A = (XL * (QW * wt)[:, None]).T @ XL
    return XL @ np.linalg.solve(A, XL.T @ (QW * wt * y))


m1L = pop_ls(eL, mu1L)
m0L = pop_ls(1 - eL, mu0L)
EQ = lambda f: float(np.dot(QW, f))  # noqa: E731
contrib = (eL - piL) * (mu1L - m1L) / piL
b_t = EQ(contrib)
b_c = EQ((piL - eL) * (mu0L - m0L) / (1 - piL))
b_reg = EQ(m1L - m0L) - 1
b_ht = EQ(eL * mu1L / piL) - EQ((1 - eL) * mu0L / (1 - piL)) - 1
same = EQ((np.sign(eL - piL) == np.sign(mu1L - m1L)).astype(float))
small = (piL < 0.2).astype(float)
mass_small = EQ(small)
share_small = EQ(contrib * small) / b_t
print(f'  DR limits: treated {b_t:.4f} control {b_c:.4f} total {b_t - b_c:.4f}; regression {b_reg:.4f}; '
      f'HT {b_ht:.4f}; same sign {same:.4f}; pi<0.2 mass {mass_small:.4f} share {share_small:.4f}')
page.show('mass pi<0.2 (%)', 100 * mass_small, 1, section=sec)
page.show('share of treated-bracket bias from pi<0.2 (%)', 100 * share_small, 0, section=sec)
page.show('DR bias treated bracket', b_t, 2, section=sec)
page.show('DR bias control bracket', -b_c, 2, section=sec)
page.show('DR total limiting bias', b_t - b_c, 2, section=sec)
page.show('regression limiting bias', b_reg, 2, section=sec)
page.show('HT limiting bias', b_ht, 2, section=sec)
page.show('same sign share', 100 * same, 0, section=sec)

# ======================================================================================== 3. overlap
K = 3.0
eg3 = true_e(X1g, X2g, K)
sec = 'Overlap and extreme weights'
page.text('overlap multiplier', '3', section=sec, near='multiplied by')
ov = {k: [] for k in ('ipw_true', 'ipw', 'aipw', 'trim_aipw', 'trim_ipw', 'maxw', 'ess1', 'kept')}
for seed in SEEDS:
    x1, x2, e0, Wt, Y = simulate(seed, k=K, base=32_000_000)
    n = len(Y)
    Xq = np.column_stack([np.ones(n), x1, x2, x1 ** 2])
    eh = expit(Xq @ logit_fit(Xq, Wt))
    m1 = ols_pred(Xq[Wt == 1], Y[Wt == 1], Xq)
    m0 = ols_pred(Xq[Wt == 0], Y[Wt == 0], Xq)
    hj, ai = estimators(Wt, Y, eh, m1, m0)
    ov['ipw_true'].append(np.mean(Wt * Y / e0) - np.mean((1 - Wt) * Y / (1 - e0)))
    ov['ipw'].append(hj)
    ov['aipw'].append(ai)
    w1 = Wt / eh
    ov['maxw'].append(np.max(np.where(Wt == 1, 1 / eh, 1 / (1 - eh))))
    ov['ess1'].append(np.sum(w1) ** 2 / np.sum(w1 ** 2))
    keep = (eh >= 0.1) & (eh <= 0.9)
    ov['kept'].append(keep.mean())
    ov.setdefault('n1', []).append(int(Wt.sum()))
    hj2, ai2 = estimators(Wt[keep], Y[keep], eh[keep], m1[keep], m0[keep])
    ov['trim_aipw'].append(ai2)
    ov['trim_ipw'].append(hj2)
for k, places in (('ipw_true', 3), ('ipw', 3), ('aipw', 3), ('trim_aipw', 3), ('trim_ipw', 3)):
    m, q1, q3 = med_iqr(ov[k])
    print(f'  overlap {k}: {m:.3f} ({q1:.3f}, {q3:.3f})')
    page.text(f'overlap {k}', f'{m:.3f} ({q1:.3f} to {q3:.3f}'.replace('-', '−'), section=sec)
m, q1, q3 = med_iqr(ov['maxw'])
page.show('overlap max weight median', m, 0, section=sec)
m, q1, q3 = med_iqr(ov['ess1'])
page.show('overlap ESS treated median', m, 0, section=sec)
page.show('overlap treated count median', med_iqr(ov['n1'])[0], 0, section=sec)
m, q1, q3 = med_iqr(ov['kept'])
page.show('overlap kept share', m, 3, section=sec)
# trimmed population's effect, by quadrature with the true score (the estimand trimming moves to)
keep_g = (eg3 >= 0.1) & (eg3 <= 0.9)
pk = float(np.sum(Wg * keep_g))
tau_trim = 1 + 0.5 * float(np.sum(Wg * keep_g * X1g)) / pk
# check the quadrature against a fine grid (the indicator is not smooth)
grid = np.linspace(-8, 8, 3201)
phi = stats.norm.pdf(grid)
G1, G2 = np.meshgrid(grid, grid, indexing='ij')
dens = np.outer(phi, phi) * (grid[1] - grid[0]) ** 2
kg = (true_e(G1, G2, K) >= 0.1) & (true_e(G1, G2, K) <= 0.9)
tau_trim_grid = 1 + 0.5 * float(np.sum(dens * kg * G1)) / float(np.sum(dens * kg))
print(f'  trimmed tau: quadrature {tau_trim:.4f}, grid {tau_trim_grid:.4f}, P(kept) {float(np.sum(dens * kg)):.4f}')
assert abs(tau_trim_grid - tau_trim) < 0.01
page.show('trimmed tau', tau_trim_grid, 3, section=sec)
page.show('P kept', float(np.sum(dens * kg)), 3, section=sec)
pW3 = float(np.sum(Wg * eg3))
page.show('P(W=1) overlap', pW3, 3, section=sec)

# ======================================================================================== 4. exact checks
# (a) discrete X, score by cell frequencies: IPW (HT form) = subclassification, exactly
rng = np.random.default_rng(33_000_000)
xs = rng.integers(0, 4, 60)
ws = (rng.random(60) < np.array([0.2, 0.4, 0.6, 0.8])[xs]).astype(int)
ys = rng.integers(0, 10, 60)
n_ = len(xs)
ipw1 = Fr(0)
sub1 = Fr(0)
for x in range(4):
    sel = xs == x
    nx = int(sel.sum())
    n1x = int((ws[sel] == 1).sum())
    assert 0 < n1x < nx
    ehat = Fr(n1x, nx)
    ipw1 += sum(Fr(int(y)) / ehat for y in ys[sel & (ws == 1)]) / n_
    sub1 += Fr(nx, n_) * Fr(int(ys[sel & (ws == 1)].sum()), n1x)
assert ipw1 == sub1

# (b) worked problem: one cell, mean mu, sd sigma, e: variance of the true-score and estimated-score IPW
mu_, sig_, e_ = 10, 2, Fr(1, 4)
nvar_true = Fr(sig_ ** 2 + mu_ ** 2) / e_ - mu_ ** 2        # n * Var(true-score IPW mean)
nvar_est = Fr(sig_ ** 2) / e_                                # n * approx Var(treated mean)
sec = 'Worked problems'
page.show('P2 n var true', nvar_true, 0, section=sec)
page.show('P2 n var est', nvar_est, 0, section=sec)

# (c) the double-robustness identity on a three-point covariate, exact
px = [Fr(1, 2), Fr(3, 10), Fr(1, 5)]
ex_ = [Fr(1, 5), Fr(1, 2), Fr(4, 5)]      # true score
mu1 = [Fr(2), Fr(5), Fr(9)]               # true E[Y(1) | x]
pi_w = [Fr(1, 2), Fr(1, 2), Fr(1, 2)]     # wrong score
m1_w = [Fr(0), Fr(0), Fr(0)]              # wrong outcome model
EY1 = sum(p * m for p, m in zip(px, mu1))


def aipw_limit(pi, m):
    return sum(p * (mm + e * (u - mm) / q) for p, mm, e, u, q in zip(px, m, ex_, mu1, pi))


bias_formula = lambda pi, m: sum(p * (e - q) * (u - mm) / q for p, e, q, u, mm in zip(px, ex_, pi, mu1, m))  # noqa
for pi, m in ((ex_, m1_w), (pi_w, mu1), (pi_w, m1_w), (ex_, mu1)):
    assert aipw_limit(pi, m) - EY1 == bias_formula(pi, m)
page.show('P3 E[Y(1)]', EY1, 2, section=sec)
page.show('P3 both wrong limit', aipw_limit(pi_w, m1_w), 2, section=sec)
page.show('P3 regression wrong alone', sum(p * m for p, m in zip(px, m1_w)), 0, section=sec)
page.show('P3 ipw wrong alone', sum(p * e * u / q for p, e, u, q in zip(px, ex_, mu1, pi_w)), 2, section=sec)
page.show('P3 bias', aipw_limit(pi_w, m1_w) - EY1, 2, section=sec)
# (d) ATT weights on the same three-point covariate
pw1 = sum(p * e for p, e in zip(px, ex_))
page.show('P4 P(W=1)', pw1, 2, section=sec)
cond1 = [p * e / pw1 for p, e in zip(px, ex_)]
cond0 = [p * (1 - e) / (1 - pw1) for p, e in zip(px, ex_)]
assert cond1 == [Fr(10, 41), Fr(15, 41), Fr(16, 41)] and cond0 == [Fr(40, 59), Fr(15, 59), Fr(4, 59)]
odds = [e / (1 - e) for e in ex_]
tilted = [c * o for c, o in zip(cond0, odds)]
assert [v / sum(tilted) for v in tilted] == cond1
for j in range(3):
    page.show(f'P4 P(x|W=1) {j}', cond1[j], 4, section=sec)
    page.show(f'P4 P(x|W=0) {j}', cond0[j], 4, section=sec)
page.show('P4 tilted total', sum(tilted), 4, section=sec)
page.show('P4 odds ratio of P(W=1)', pw1 / (1 - pw1), 4, section=sec)
for p, e in zip(px, ex_):
    print('   P(x | W=1) =', float(p * e / pw1), ' P(x | W=0) =', float(p * (1 - e) / (1 - pw1)),
          ' odds', float(e / (1 - e)))
page.done()
