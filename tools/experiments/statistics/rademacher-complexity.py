"""Numbers for the library article `rademacher-complexity` (Rademacher Complexity), statistics collection,
unit Statistical Learning Theory.

System Python 3.13 (pandas for the NHANES files through sltdata; NumPy, SciPy). About 7 seconds once the files are cached. Run from
the repository root:

    python tools/experiments/statistics/rademacher-complexity.py [--draft]

Data: sltdata.nhanes_a1c(), the 5,210 NHANES 2017-2018 adults with an HbA1c result and an answer to the
diabetes question (y = 1 for diagnosed diabetes). The 5,210 adults are treated as the distribution D: a
sample of size m is m draws with replacement (i.i.d. from the empirical distribution of the population),
so every true risk L_D is an exact fraction over 5,210.

Classes (labels in {0, 1}; the +-1 versions are 2h - 1):
- thresholds h_t(x) = 1{x >= t}, all t (VC dimension 1); on a sample with k distinct HbA1c values they
  realize k + 1 labelings;
- intervals h_{a,b}(x) = 1{a <= x <= b}, including the empty interval (VC dimension 2); k(k + 1)/2 + 1
  labelings;
- the linear class {x -> <w, x> : ||w||_2 <= B} on x = (1, z_a1c, z_age), z standardized over the 5,210.

Sections
1. The population: size, cases, the best threshold and its risk.
2. Exact Rademacher complexities on small samples (enumerating all sign vectors) for the worked problems.
3. Thresholds and intervals: 30 samples for each m in (50, 200, 1000), generators seeded with s + 1000 m,
   s = 16,001,001 to 16,001,030 (linear class: s + 7000 + 1000 m; margins: s + 9000 + 1000 m); empirical
   Rademacher complexity by Monte Carlo (K = 4,000 sign vectors per sample), the Massart bounds from the
   sample's own number of labelings and from Sauer's lemma, the uniform gap sup_h (L_D - L_S), the ERM
   threshold's gap, and the bounds at delta = 0.05. Median and IQR over the 30 seeds.
4. The linear class: Monte Carlo E||sum sigma_i x_i|| against sqrt(sum ||x_i||^2) (upper) and that over
   sqrt 2 (Khintchine-Kahane lower), and B R / sqrt(m).
5. The margin bound for a linear classifier fitted to each sample (hinge loss within the ball ||w|| <= B,
   B fixed in advance), evaluated with the ramp loss at margin gamma = 1, against the population error.
6. Worked problems.
Writes data/rademacher-complexity.json for the figure script.
"""
import itertools
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy import optimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page, fmt  # noqa: E402
import sltdata as sl  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('rademacher-complexity', allow_missing=DRAFT)
OUT = {}
SEEDS = [16_001_001 + k for k in range(30)]
MS = [50, 200, 1000]
K = 4000
DELTA = 0.05


def sh(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def med_iqr(vals):
    q1, med, q3 = np.percentile(np.asarray(vals, float), [25, 50, 75])
    return med, q1, q3


def show_miq(label, vals, places, near=None, section=None):
    med, q1, q3 = med_iqr(vals)
    print(f'  {label}: median {med:.6f} IQR {q1:.6f} to {q3:.6f}')
    sh(label + ' median', med, places, near=near, section=section)
    sh(label + ' q1', q1, places, near=near, section=section)
    sh(label + ' q3', q3, places, near=near, section=section)
    return med, q1, q3


# ---- 1. population ---------------------------------------------------------------------------------
print('=== 1. population ===')
d = sl.nhanes_a1c()
codes_all = sl.grid_codes(d.a1c)
y_all = d.y.to_numpy().astype(int)
N = len(d)
npos = int(y_all.sum())
page.text('N', f'{N:,}', near='adults')
page.text('cases', f'{npos}', near='doctor')
lo, hi = int(codes_all.min()), int(codes_all.max())
grid = np.arange(lo, hi + 2)                       # thresholds t (code units); t = hi + 1 predicts all 0
pos_bin = np.bincount(codes_all[y_all == 1] - lo, minlength=hi - lo + 1)
neg_bin = np.bincount(codes_all[y_all == 0] - lo, minlength=hi - lo + 1)
ndistinct = int(np.sum((pos_bin + neg_bin) > 0))
page.text('distinct values', f'{ndistinct}', near='distinct')
# population error count of threshold t: positives below t + negatives at or above t
fn_pop = np.concatenate([[0], np.cumsum(pos_bin)])
fp_pop = int(neg_bin.sum()) - np.concatenate([[0], np.cumsum(neg_bin)])
err_pop = fn_pop + fp_pop                           # index j <-> t = lo + j, j = 0..hi-lo+1
jstar = int(np.argmin(err_pop))
tstar = lo + jstar
print(f'N {N}, cases {npos}, distinct {ndistinct}, best threshold {tstar / 10} errors {err_pop[jstar]}')
page.text('best threshold', f'{tstar / 10:.1f}', near='threshold')
page.text('best errors', f'{int(err_pop[jstar])}', near='misclass')
Lstar = F(int(err_pop[jstar]), N)
sh('best risk', Lstar, 4, near='misclass')
sh('prevalence', F(npos, N), 4, near='prevalence')
OUT['population'] = dict(N=N, cases=npos, tstar=tstar / 10, errors=int(err_pop[jstar]))
LD_thr = err_pop / N                                 # true risk of each threshold on the grid

# intervals: true risk of interval [a, b] (codes, inclusive) = positives outside + negatives inside
cpos = np.concatenate([[0], np.cumsum(pos_bin)])
cneg = np.concatenate([[0], np.cumsum(neg_bin)])
nb = hi - lo + 1
A, Bm = np.triu_indices(nb)                          # a <= b, bins
LD_int = ((npos - (cpos[Bm + 1] - cpos[A])) + (cneg[Bm + 1] - cneg[A])) / N
LD_empty = npos / N

# ---- 2. exact Rademacher complexities of small samples (worked problems) ---------------------------
print('=== 2. exact small cases ===')


def sup_thresholds(sig_bins):
    """sup over thresholds (and the two constants) of sum_i sigma_i h~(x_i), from per-bin sums of sigma
    over the sample's distinct values in increasing order: 2 * max suffix sum (including 0) - total."""
    tot = sig_bins.sum(axis=-1)
    suff = np.cumsum(sig_bins[..., ::-1], axis=-1)
    best = np.maximum(suff.max(axis=-1), 0)
    return 2 * best - tot


def sup_intervals(sig_bins):
    """sup over intervals (including the empty one) of sum sigma_i h~(x_i): 2 * max subarray sum
    (including 0) - total. Kadane's algorithm along the last axis."""
    tot = sig_bins.sum(axis=-1)
    cur = np.zeros(sig_bins.shape[:-1])
    best = np.zeros(sig_bins.shape[:-1])
    for j in range(sig_bins.shape[-1]):
        cur = np.maximum(cur + sig_bins[..., j], 0)
        best = np.maximum(best, cur)
    return 2 * best - tot


def exact_rad(xs, kind):
    """Exact empirical Rademacher complexity of the +-1 class on the points xs, as a Fraction."""
    vals = sorted(set(xs))
    idx = np.array([vals.index(x) for x in xs])
    m = len(xs)
    total = F(0)
    for sig in itertools.product([-1, 1], repeat=m):
        bins = np.zeros(len(vals))
        for i, s in enumerate(sig):
            bins[idx[i]] += s
        v = sup_thresholds(bins) if kind == 'thr' else sup_intervals(bins)
        total += F(int(round(v)), m)
    return total / 2 ** m


# Worked problem 1: four adults with HbA1c 5.4, 5.4, 6.1, 7.2
wp = [5.4, 5.4, 6.1, 7.2]
r_thr = exact_rad([int(round(10 * x)) for x in wp], 'thr')
r_int = exact_rad([int(round(10 * x)) for x in wp], 'int')
print('WP1 thresholds', r_thr, float(r_thr), 'intervals', r_int, float(r_int))
page.text('wp1 thr exact', f'{r_thr.numerator}/{r_thr.denominator}', section='Worked problems')
sh('wp1 thr dec', r_thr, 4, section='Worked problems')
page.text('wp1 int exact', f'{r_int.numerator}/{r_int.denominator}', section='Worked problems')
sh('wp1 int dec', r_int, 4, section='Worked problems')
# labelings realized: thresholds on 3 distinct values -> 4; intervals -> 3*4/2 + 1 = 7
mass_thr = math.sqrt(2 * math.log(4) / 4)
mass_int = math.sqrt(2 * math.log(7) / 4)
sh('wp1 massart thr', mass_thr, 4, section='Worked problems')
sh('wp1 massart int', mass_int, 4, section='Worked problems')
# with four distinct values the threshold class has 5 labelings
r_thr4 = exact_rad([54, 55, 61, 72], 'thr')
print('WP1 four distinct thresholds', r_thr4, float(r_thr4))
page.text('wp1 thr4 exact', f'{r_thr4.numerator}/{r_thr4.denominator}', section='Worked problems')
sh('wp1 thr4 dec', r_thr4, 4, section='Worked problems')
OUT['wp1'] = dict(thr=float(r_thr), intervals=float(r_int), thr4=float(r_thr4))

# Worked problem 2: linear class, two points x1 = (1, 0), x2 = (1, 1), B = 1:
# R = (1/2) E||s1 x1 + s2 x2|| = (1/2) * (||x1 + x2|| + ||x1 - x2||) / 2
x1 = np.array([1.0, 0.0])
x2 = np.array([1.0, 1.0])
r_lin = 0.5 * (np.linalg.norm(x1 + x2) + np.linalg.norm(x1 - x2)) / 2
up_lin = math.sqrt(1 + 2) / 2
lo_lin = up_lin / math.sqrt(2)
print('WP2', r_lin, up_lin, lo_lin)
sh('wp2 exact', r_lin, 4, section='Worked problems')
sh('wp2 upper', up_lin, 4, section='Worked problems')
sh('wp2 lower', lo_lin, 4, section='Worked problems')
sh('wp2 BR/sqrt m', math.sqrt(2) / math.sqrt(2), 4, section='Worked problems')

# ---- 3. thresholds and intervals on samples ---------------------------------------------------------
print('=== 3. thresholds and intervals ===')
res = {m: {k: [] for k in ('k', 'R_thr', 'R_int', 'mass_thr', 'mass_int', 'sauer_thr', 'sauer_int',
                           'gap_thr', 'gap_int', 'erm_LS', 'erm_LD', 'erm_gap', 'bound_dd', 'bound_vc',
                           'mc_sd')} for m in MS}
for m in MS:
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 1000 * m)
        idx = rng.integers(0, N, size=m)
        c = codes_all[idx]
        yy = y_all[idx]
        vals, inv = np.unique(c, return_inverse=True)
        k = len(vals)
        sig = rng.choice(np.array([-1.0, 1.0]), size=(K, m))
        bins = np.zeros((K, k))
        for j in range(k):
            bins[:, j] = sig[:, inv == j].sum(axis=1)
        st = sup_thresholds(bins) / m
        si = sup_intervals(bins) / m
        R_thr, R_int = float(np.mean(st)), float(np.mean(si))
        res[m]['k'].append(k)
        res[m]['R_thr'].append(R_thr)
        res[m]['R_int'].append(R_int)
        res[m]['mc_sd'].append(float(np.std(st, ddof=1)))
        res[m]['mass_thr'].append(math.sqrt(2 * math.log(k + 1) / m))
        res[m]['mass_int'].append(math.sqrt(2 * math.log(k * (k + 1) / 2 + 1) / m))
        res[m]['sauer_thr'].append(math.sqrt(2 * math.log(m + 1) / m))
        res[m]['sauer_int'].append(math.sqrt(2 * math.log(m * (m + 1) / 2 + 1) / m))
        # uniform gaps: empirical risk of each grid threshold on the sample
        pb = np.bincount(c[yy == 1] - lo, minlength=nb)
        ngb = np.bincount(c[yy == 0] - lo, minlength=nb)
        fn = np.concatenate([[0], np.cumsum(pb)])
        fp = int(ngb.sum()) - np.concatenate([[0], np.cumsum(ngb)])
        LS_thr = (fn + fp) / m
        res[m]['gap_thr'].append(float(np.max(LD_thr - LS_thr)))
        cp = np.concatenate([[0], np.cumsum(pb)])
        cn = np.concatenate([[0], np.cumsum(ngb)])
        LS_int = ((int(pb.sum()) - (cp[Bm + 1] - cp[A])) + (cn[Bm + 1] - cn[A])) / m
        LS_empty = int(pb.sum()) / m
        res[m]['gap_int'].append(float(max(np.max(LD_int - LS_int), LD_empty - LS_empty)))
        # ERM threshold (smallest t among minimizers, as sltdata.erm_threshold)
        t_erm, e_erm = sl.erm_threshold(c, yy)
        j = t_erm - lo
        j = min(max(j, 0), nb)
        LS_e, LD_e = e_erm / m, LD_thr[j]
        assert abs(LS_thr[j] - LS_e) < 1e-12
        res[m]['erm_LS'].append(LS_e)
        res[m]['erm_LD'].append(float(LD_e))
        res[m]['erm_gap'].append(float(LD_e - LS_e))
        res[m]['bound_dd'].append(LS_e + R_thr + 3 * math.sqrt(math.log(2 / DELTA) / (2 * m)))
        res[m]['bound_vc'].append(LS_e + math.sqrt(2 * math.log(math.e * m) / m)
                                  + math.sqrt(math.log(1 / DELTA) / (2 * m)))
    print(f'm = {m}:')
    for key in res[m]:
        med, q1, q3 = med_iqr(res[m][key])
        print(f'   {key:10s} median {med:.4f}  IQR {q1:.4f} to {q3:.4f}  mean {np.mean(res[m][key]):.4f}')

SEC = 'Rademacher complexity on the HbA1c data'
for m in MS:
    tag = f'm={m}'
    med_k = med_iqr(res[m]['k'])
    page.text(f'{tag} k median', fmt(med_k[0], 1 if med_k[0] != int(med_k[0]) else 0), section=SEC)
    show_miq(f'{tag} R_thr', res[m]['R_thr'], 3, section=SEC)
    show_miq(f'{tag} R_int', res[m]['R_int'], 3, section=SEC)
    show_miq(f'{tag} mass_thr', res[m]['mass_thr'], 3, section=SEC)
    show_miq(f'{tag} mass_int', res[m]['mass_int'], 3, section=SEC)
    sh(f'{tag} sauer_thr', res[m]['sauer_thr'][0], 3, section=SEC)
    sh(f'{tag} sauer_int', res[m]['sauer_int'][0], 3, section=SEC)
    show_miq(f'{tag} gap_thr', res[m]['gap_thr'], 3, section=SEC)
    show_miq(f'{tag} gap_int', res[m]['gap_int'], 3, section=SEC)
    sh(f'{tag} R_thr sqrt m', med_iqr(res[m]['R_thr'])[0] * math.sqrt(m), 2, section=SEC)
# the ERM and the bounds at m = 200 and 1000
SEC2 = 'The bounds, evaluated'
for m in MS:
    tag = f'm={m}'
    show_miq(f'{tag} erm_LS', res[m]['erm_LS'], 3, section=SEC2)
    show_miq(f'{tag} erm_LD', res[m]['erm_LD'], 3, section=SEC2)
    show_miq(f'{tag} bound_dd', res[m]['bound_dd'], 3, section=SEC2)
    show_miq(f'{tag} bound_vc', res[m]['bound_vc'], 3, section=SEC2)
# Monte Carlo accuracy: largest standard error over all samples, and the McDiarmid deviation for K draws
mc_se = max(max(res[m]['mc_sd']) / math.sqrt(K) for m in MS)
print('largest MC standard error', mc_se)
sh('mc se', mc_se, 4, near='standard error')
eps_mc = {m: math.sqrt(2 * math.log(1 / 0.001) / (K * m)) for m in MS}
print('McDiarmid MC deviation at prob 0.001', eps_mc)
sh('mc mcdiarmid m=50', eps_mc[50], 4, near='Monte Carlo')
# Theorem 1 check: mean sup gap vs mean of R (expected-value inequality E sup(LD-LS) <= E R(H~))
for m in MS:
    print(f'm={m}: mean gap_thr {np.mean(res[m]["gap_thr"]):.4f} <= mean R_thr {np.mean(res[m]["R_thr"]):.4f}')
    assert np.mean(res[m]['gap_thr']) <= np.mean(res[m]['R_thr'])
    assert np.mean(res[m]['gap_int']) <= np.mean(res[m]['R_int'])
# the table's medians: gap at least a factor 2 below the complexity, both classes, every size
ratios = [med_iqr(res[m]['R_' + c])[0] / med_iqr(res[m]['gap_' + c])[0] for m in MS for c in ('thr', 'int')]
print('median complexity / median gap:', [round(r, 2) for r in ratios])
assert min(ratios) >= 2
# slopes on log-log axes between m = 50 and m = 1000 (figure caption)
slope = {k: -(math.log(med_iqr(res[1000][k])[0]) - math.log(med_iqr(res[50][k])[0])) / math.log(1000 / 50)
         for k in ('R_thr', 'gap_thr', 'mass_thr', 'sauer_thr')}
print('slopes', slope)
sh('slope R', slope['R_thr'], 2, near='slope')
sh('slope gap', slope['gap_thr'], 2, near='slope')
sh('slope massart', slope['mass_thr'], 2, near='slope')
sh('slope sauer', slope['sauer_thr'], 2, near='slope')
# Theorem 2's lower bound for thresholds at m = 200 (0-1 loss, c <= 1) with the shown complexity 0.099
low200 = 0.25 * float(fmt(med_iqr(res[200]['R_thr'])[0], 3)) - 1 / (2 * math.sqrt(200))
print('Theorem 2 lower bound, thresholds m=200:', low200)
assert low200 < 0
sh('thm2 low 200', low200, 3, near='negative')
OUT['samples'] = {str(m): {k: [float(v) for v in res[m][k]] for k in res[m]} for m in MS}

# ---- 4. the linear class ----------------------------------------------------------------------------
print('=== 4. linear class ===')
za = (d.a1c.to_numpy() - d.a1c.mean()) / d.a1c.std(ddof=0)
zg = (d.age.to_numpy() - d.age.mean()) / d.age.std(ddof=0)
X_all = np.column_stack([np.ones(N), za, zg])
Rmax = float(np.max(np.linalg.norm(X_all, axis=1)))
print('R = max ||x||', Rmax)
sh('R max norm', Rmax, 2, near='largest')
lin = {m: {'mc': [], 'up': [], 'lo': [], 'BR': []} for m in MS}
for m in MS:
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 7000 + 1000 * m)
        idx = rng.integers(0, N, size=m)
        Xs = X_all[idx]
        sig = rng.choice(np.array([-1.0, 1.0]), size=(K, m))
        mc = float(np.mean(np.linalg.norm(sig @ Xs, axis=1))) / m
        up = math.sqrt(float(np.sum(Xs ** 2))) / m
        lin[m]['mc'].append(mc)
        lin[m]['up'].append(up)
        lin[m]['lo'].append(up / math.sqrt(2))
        lin[m]['BR'].append(Rmax / math.sqrt(m))
    print(f'm={m}:', {k: tuple(round(v, 4) for v in med_iqr(lin[m][k])) for k in lin[m]})
SEC3 = 'The linear class on the data'
for m in MS:
    show_miq(f'lin m={m} mc', lin[m]['mc'], 4, section=SEC3)
    show_miq(f'lin m={m} up', lin[m]['up'], 4, section=SEC3)
    sh(f'lin m={m} BR', lin[m]['BR'][0], 4, section=SEC3)
    ratio = [a / b for a, b in zip(lin[m]['mc'], lin[m]['up'])]
    show_miq(f'lin m={m} ratio', ratio, 3, section=SEC3)
OUT['linear'] = {str(m): lin[m] for m in MS}

# ---- 5. margin bound for a fitted linear classifier ---------------------------------------------------
print('=== 5. margin bound ===')
BALL = 4.0                      # radius fixed before seeing any sample
ytil_all = 2 * y_all - 1


def fit_hinge_ball(Xs, ys, B):
    """Minimize the mean hinge loss max(0, 1 - y<w,x>) over ||w|| <= B (SLSQP from w = 0)."""
    def obj(w):
        return float(np.mean(np.maximum(0.0, 1.0 - ys * (Xs @ w))))
    cons = [{'type': 'ineq', 'fun': lambda w: B * B - float(w @ w)}]
    best = None
    for w0 in (np.zeros(Xs.shape[1]), np.array([-1.0, 1.0, 0.3])):
        r = optimize.minimize(obj, w0, method='SLSQP', constraints=cons, options={'maxiter': 500})
        if best is None or r.fun < best.fun:
            best = r
    return best.x


def ramp(u, gamma):
    return np.clip(1.0 - u / gamma, 0.0, 1.0)


mar = {m: {'ramp': [], 'err_pop': [], 'bound': [], 'bound_dd': [], 'norm': []} for m in MS}
for m in MS:
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 9000 + 1000 * m)
        idx = rng.integers(0, N, size=m)
        Xs, ys = X_all[idx], ytil_all[idx]
        w = fit_hinge_ball(Xs, ys, BALL)
        nw = float(np.linalg.norm(w))
        assert nw <= BALL + 1e-6
        Lramp = float(np.mean(ramp(ys * (Xs @ w), 1.0)))
        errp = float(np.mean(ytil_all * (X_all @ w) <= 0))
        bound = Lramp + 2 * BALL * Rmax / math.sqrt(m) + math.sqrt(math.log(1 / DELTA) / (2 * m))
        bound_dd = (Lramp + 2 * BALL * math.sqrt(float(np.sum(Xs ** 2))) / m
                    + 3 * math.sqrt(math.log(2 / DELTA) / (2 * m)))
        mar[m]['bound_dd'].append(bound_dd)
        mar[m]['ramp'].append(Lramp)
        mar[m]['err_pop'].append(errp)
        mar[m]['bound'].append(bound)
        mar[m]['norm'].append(nw)
    print(f'm={m}:', {k: tuple(round(v, 4) for v in med_iqr(mar[m][k])) for k in mar[m]})
SEC4 = 'Margins: the bound for a fitted linear classifier'
for m in MS:
    show_miq(f'mar m={m} ramp', mar[m]['ramp'], 3, section=SEC4)
    show_miq(f'mar m={m} err', mar[m]['err_pop'], 3, section=SEC4)
    show_miq(f'mar m={m} bound', mar[m]['bound'], 2, section=SEC4)
    show_miq(f'mar m={m} bound_dd', mar[m]['bound_dd'], 2, section=SEC4)
# sample size at which the complexity term 2BR/sqrt(m) falls to 0.05
m_need = math.ceil((2 * BALL * Rmax / 0.05) ** 2)
print('m for 2BR/sqrt m = 0.05:', m_need)
page.text('m needed margin', f'{m_need:,}', section=SEC4)
OUT['margin'] = {str(m): mar[m] for m in MS}

# ---- 6. worked problems -----------------------------------------------------------------------------
print('=== 6. worked problems ===')
WP = 'Worked problems'
# Problem 3: the VC bound for thresholds at m = 200, delta = 0.05 (d = 1)
vc_term = math.sqrt(2 * math.log(math.e * 200) / 200)
conf_term = math.sqrt(math.log(20) / 400)
print('WP3', vc_term, conf_term, vc_term + conf_term)
sh('wp3 vc term', vc_term, 4, section=WP)
sh('wp3 conf term', conf_term, 4, section=WP)
sh('wp3 total', vc_term + conf_term, 4, section=WP)
dd_conf = 3 * math.sqrt(math.log(40) / 400)
sh('wp3 dd conf', dd_conf, 4, section=WP)
# Problem 4: smallest m with sqrt(2 ln(e m)/m) + sqrt(ln(20)/(2m)) <= 0.05
mm = 1
while math.sqrt(2 * math.log(math.e * mm) / mm) + math.sqrt(math.log(20) / (2 * mm)) > 0.05:
    mm += 1
print('WP4 m =', mm)
page.text('wp4 m', f'{mm:,}', section=WP)
# and with intervals (d = 2): sqrt(4 ln(e m/2)/m) + sqrt(ln 20/(2m)) <= 0.05
mm2 = 2
while math.sqrt(4 * math.log(math.e * mm2 / 2) / mm2) + math.sqrt(math.log(20) / (2 * mm2)) > 0.05:
    mm2 += 1
print('WP4 intervals m =', mm2)
page.text('wp4 m2', f'{mm2:,}', section=WP)
# Problem 5: cosh bound and Massart at lambda optimum for a 3-vector set: A = {(1,1,1), (1,-1,1), (-1,-1,-1)}
Aset = [(1, 1, 1), (1, -1, 1), (-1, -1, -1)]
tot = F(0)
for s in itertools.product([-1, 1], repeat=3):
    tot += max(sum(si * ai for si, ai in zip(s, a)) for a in Aset)
rA = tot / 8 / 3
massA = math.sqrt(3) * math.sqrt(2 * math.log(3)) / 3
print('WP5', rA, float(rA), massA)
page.text('wp5 exact', f'{rA.numerator}/{rA.denominator}', section=WP)
sh('wp5 dec', rA, 4, section=WP)
sh('wp5 massart', massA, 4, section=WP)
OUT['worked'] = dict(vc_term=vc_term, conf=conf_term, m_needed=mm, m_needed_int=mm2)

if not DRAFT or page.body is not None:
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(os.path.join(HERE, 'data', 'rademacher-complexity.json'), 'w', encoding='utf-8') as f:
        json.dump(OUT, f, indent=1)
page.done()
