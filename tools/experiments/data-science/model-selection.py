"""Numbers for the Library article model-selection.

1. Diabetes (dsdata.diabetes(), 442 patients, ten inputs). Best subset selection (all 1,023
   non-empty subsets, plus the intercept-only model) and forward stepwise selection: the inputs
   in the best model of each size; RSS, R^2, adjusted R^2, Cp = (RSS + 2 d s^2)/n with s^2 from
   the full model and d the number of coefficients including the intercept, AIC = n log(RSS/n) + 2(d + 1)
   and BIC = n log(RSS/n) + (log n)(d + 1) (Gaussian, variance estimated; the +1 counts the variance),
   and the approximate posterior probabilities exp(-BIC/2)/sum.
2. 10-fold CV of subset size, with the folds of multiple-linear-regression (KFold(10, shuffle=True,
   random_state=0)); the best-subset search is repeated inside each training part. Mean CV MSE and
   its standard error SD(fold MSEs)/sqrt(10) per size; the minimum and the one-standard-error choice.
3. Simulation with a known truth (seed 742): n = 60, ten inputs from a normal distribution with
   correlation 0.5^|i-j|, y = 3 x1 + 1.5 x2 + 2 x5 + N(0, 3^2).
   1,000 data sets. Best subset selection; size chosen by Cp, AIC, BIC,
   adjusted R^2, 10-fold CV (minimum) and CV with the one-standard-error rule. For each rule: the
   distribution of the chosen size, how often the chosen model is exactly {x1, x2, x5}, and the
   mean expected prediction error of the chosen model, sigma^2 + (b - beta)' S (b - beta) + b0^2,
   with the full model and the true model for reference. Also how often forward stepwise reaches
   a different model from best subset at some size.
Writes data/model-selection.json for tools/figures/model-selection.py.

Run: python tools/experiments/data-science/model-selection.py
"""
import itertools
import os
import sys

import numpy as np
from sklearn.model_selection import KFold

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, save  # noqa: E402

LABELS = ['age', 'sex', 'BMI', 'BP', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6']


def best_subsets(X, y):
    """For each size k = 0..p, the subset (tuple of input indices) with the smallest RSS and its
    coefficients (intercept first). Batched over all subsets of a size."""
    n, p = X.shape
    A = np.column_stack([np.ones(n), X])
    G, c, yy = A.T @ A, A.T @ y, y @ y
    res = {0: ((), np.array([y.mean()]), float(((y - y.mean()) ** 2).sum()))}
    for k in range(1, p + 1):
        subs = np.array(list(itertools.combinations(range(p), k)))
        cols = np.column_stack([np.zeros(len(subs), int), subs + 1])
        Gs = G[cols[:, :, None], cols[:, None, :]]
        cs = c[cols]
        b = np.linalg.solve(Gs, cs[..., None])[..., 0]
        rss = yy - np.einsum('ij,ij->i', b, cs)
        j = int(np.argmin(rss))
        res[k] = (tuple(subs[j]), b[j], float(rss[j]))
    return res


def forward(X, y):
    n, p = X.shape
    chosen, path = [], {0: ()}
    for k in range(1, p + 1):
        best = None
        for j in set(range(p)) - set(chosen):
            cols = chosen + [j]
            A = np.column_stack([np.ones(n), X[:, cols]])
            r = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
            rss = r @ r
            if best is None or rss < best[0]:
                best = (rss, j)
        chosen.append(best[1])
        path[k] = tuple(sorted(chosen))
    return path


def predict(X, sub, b):
    return b[0] + X[:, list(sub)] @ b[1:] if sub else np.full(len(X), b[0])


def criteria(res, n, p, tss):
    s2 = res[p][2] / (n - p - 1)
    rows = []
    for k in range(p + 1):
        sub, b, rss = res[k]
        d = k + 1
        rows.append(dict(k=k, rss=rss, r2=1 - rss / tss, adjr2=1 - (rss / (n - k - 1)) / (tss / (n - 1)),
                         cp=(rss + 2 * d * s2) / n, aic=n * np.log(rss / n) + 2 * (d + 1),
                         bic=n * np.log(rss / n) + np.log(n) * (d + 1)))
    return rows


def cv_sizes(X, y, folds, p):
    fm = np.zeros((len(folds), p + 1))
    for f, (tr, te) in enumerate(folds):
        r = best_subsets(X[tr], y[tr])
        for k in range(p + 1):
            sub, b, _ = r[k]
            fm[f, k] = np.mean((predict(X[te], sub, b) - y[te]) ** 2)
    mean = fm.mean(0)
    se = fm.std(0, ddof=1) / np.sqrt(len(folds))
    kmin = int(np.argmin(mean))
    k1se = int(np.min(np.where(mean <= mean[kmin] + se[kmin])[0]))
    return mean, se, kmin, k1se


out = {}
X, y, names = diabetes()
n, p = X.shape
tss = float(((y - y.mean()) ** 2).sum())
print('=== 1. Diabetes: best subset and forward stepwise ===')
res = best_subsets(X, y)
fw = forward(X, y)
rows = criteria(res, n, p, tss)
bic = np.array([r['bic'] for r in rows])
post = np.exp(-(bic - bic.min()) / 2)
post /= post.sum()
for r, pp in zip(rows, post):
    k = r['k']
    sub = res[k][0]
    same = 'same' if tuple(sorted(fw[k])) == tuple(sorted(sub)) else 'forward: ' + ', '.join(LABELS[j] for j in fw[k])
    r['inputs'] = [LABELS[j] for j in sub]
    r['forward'] = [LABELS[j] for j in fw[k]]
    r['post'] = pp
    print(f'k={k:2d} {",".join(LABELS[j] for j in sub):38s} RSS {r["rss"]:10.0f} R2 {r["r2"]:.4f} adjR2 {r["adjr2"]:.4f} '
          f'Cp {r["cp"]:7.1f} AIC {r["aic"]:8.2f} BIC {r["bic"]:8.2f} post {pp:.3f}  [{same}]')
for crit, f in (('Cp', min), ('aic', min), ('bic', min), ('adjr2', max)):
    key = crit.lower()
    best = f(rows, key=lambda r: r[key])
    print(f'{crit} chooses size {best["k"]}')
out['dia'] = rows

print('\n=== 2. 10-fold CV of subset size, search inside each fold ===')
folds0 = list(KFold(10, shuffle=True, random_state=0).split(X))
mean, se, kmin, k1se = cv_sizes(X, y, folds0, p)
for k in range(p + 1):
    print(f'k={k:2d}: CV MSE {mean[k]:7.1f}  SE {se[k]:6.1f}')
print(f'minimum at k = {kmin} ({mean[kmin]:.1f}); threshold {mean[kmin] + se[kmin]:.1f}; one-SE choice k = {k1se}')
out['cv'] = dict(mean=mean.tolist(), se=se.tolist(), kmin=kmin, k1se=k1se)
# how stable are the best subsets across folds?
for k in (3, 4, 5, 6):
    subs = [tuple(LABELS[j] for j in best_subsets(X[tr], y[tr])[k][0]) for tr, _ in folds0]
    uniq = {s: subs.count(s) for s in sorted(set(subs))}
    print(f'size {k}: best subsets across the ten training parts: {uniq}')

print('\n=== 3. Simulation with a known truth ===')
rng = np.random.default_rng(742)
NS, PS, SIG, R = 60, 10, 3.0, 1000
S = 0.5 ** np.abs(np.subtract.outer(np.arange(PS), np.arange(PS)))
Lc = np.linalg.cholesky(S)
beta = np.zeros(PS)
beta[[0, 1, 4]] = [3, 1.5, 2]
TRUE = (0, 1, 4)
rules = ['Cp', 'AIC', 'BIC', 'adjR2', 'CV min', 'CV 1SE']
size = {r: [] for r in rules}
exact = {r: 0 for r in rules}
perr = {r: [] for r in rules}
pe_full, pe_true, diff_fw = [], [], 0
drop_x2 = 0   # one-SE choices of size 2 that keep x1 and x5 (drop x2)


def pred_err(sub, b):
    bb = np.zeros(PS)
    bb[list(sub)] = b[1:]
    d = bb - beta
    return SIG ** 2 + d @ S @ d + b[0] ** 2


for rep in range(R):
    Xs = rng.standard_normal((NS, PS)) @ Lc.T
    ys = Xs @ beta + rng.normal(0, SIG, NS)
    rs = best_subsets(Xs, ys)
    rows_s = criteria(rs, NS, PS, float(((ys - ys.mean()) ** 2).sum()))
    fs = forward(Xs, ys)
    if any(tuple(sorted(fs[k])) != tuple(sorted(rs[k][0])) for k in range(1, PS + 1)):
        diff_fw += 1
    fo = list(KFold(10, shuffle=True, random_state=int(rng.integers(2 ** 31))).split(Xs))
    m_, s_, kmin_, k1se_ = cv_sizes(Xs, ys, fo, PS)
    pick = {'Cp': min(rows_s, key=lambda r: r['cp'])['k'], 'AIC': min(rows_s, key=lambda r: r['aic'])['k'],
            'BIC': min(rows_s, key=lambda r: r['bic'])['k'], 'adjR2': max(rows_s, key=lambda r: r['adjr2'])['k'],
            'CV min': kmin_, 'CV 1SE': k1se_}
    for r_, k in pick.items():
        size[r_].append(k)
        exact[r_] += tuple(sorted(rs[k][0])) == TRUE
        perr[r_].append(pred_err(rs[k][0], rs[k][1]))
    if k1se_ == 2 and tuple(sorted(rs[2][0])) == (0, 4):
        drop_x2 += 1
    pe_full.append(pred_err(rs[PS][0], rs[PS][1]))
    A = np.column_stack([np.ones(NS), Xs[:, list(TRUE)]])
    pe_true.append(pred_err(TRUE, np.linalg.lstsq(A, ys, rcond=None)[0]))
sim = {}
for r_ in rules:
    cnt = np.bincount(size[r_], minlength=PS + 1)
    sim[r_] = dict(counts=cnt.tolist(), mean=float(np.mean(size[r_])), exact=exact[r_] / R, pe=float(np.mean(perr[r_])))
    print(f'{r_:7s}: mean size {np.mean(size[r_]):.2f}; size 3 {cnt[3] / R:.3f}; exactly true model {exact[r_] / R:.3f}; '
          f'mean prediction error {np.mean(perr[r_]):.3f}; counts {cnt.tolist()}')
print(f'full model: mean prediction error {np.mean(pe_full):.3f}; true model fitted: {np.mean(pe_true):.3f}; '
      f'noise {SIG ** 2:.1f}')
print(f'one-SE rule at size 2 keeping x1 and x5 (dropping x2): {drop_x2} of {sim["CV 1SE"]["counts"][2]} data sets')
print(f'forward stepwise differs from best subset at some size in {diff_fw / R:.3f} of data sets')
out['sim'] = dict(rules=sim, full=float(np.mean(pe_full)), true=float(np.mean(pe_true)), fw_diff=diff_fw / R,
                  drop_x2=drop_x2)

save('model-selection', out)

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402
from scipy.stats import norm  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: adding S6 to the best seven-input model (the best eight are nested here).
Xd, yd, _ = diabetes()
nd = len(yd)
bs = best_subsets(Xd, yd)
s7, s8 = bs[7][0], bs[8][0]
assert set(s7) < set(s8) and [LABELS[j] for j in set(s8) - set(s7)] == ['S6']
rss7, rss8 = bs[7][2], bs[8][2]
df8 = nd - 9
t2 = (rss7 - rss8) / (rss8 / df8)
A8 = np.column_stack([np.ones(nd), Xd[:, list(s8)]])
b8 = np.linalg.lstsq(A8, yd, rcond=None)[0]
cov8 = rss8 / df8 * np.linalg.inv(A8.T @ A8)
j6 = 1 + list(s8).index(LABELS.index('S6'))
t_direct = b8[j6] / math.sqrt(cov8[j6, j6])
thr_aic = df8 * (math.exp(2 / nd) - 1)
thr_bic = df8 * (math.exp(math.log(nd) / nd) - 1)
adj7 = 1 - (rss7 / (nd - 8)) / (bs[0][2] / (nd - 1))
adj8 = 1 - (rss8 / (nd - 9)) / (bs[0][2] / (nd - 1))
aic7, aic8 = nd * math.log(rss7 / nd) + 2 * 9, nd * math.log(rss8 / nd) + 2 * 10
print(f'Problem 1: RSS7 {rss7:.1f}, RSS8 {rss8:.1f}; t^2 {t2:.4f} (t of S6 {t_direct:+.4f}); '
      f'AIC threshold {thr_aic:.4f}, BIC threshold {thr_bic:.3f}; adj R2 {adj7:.5f} -> {adj8:.5f}; AIC {aic7:.2f} -> {aic8:.2f}')
assert abs(t2 - t_direct ** 2) < 1e-6
assert rnd(t2, 3) == 1.059 and rnd(abs(t_direct), 3) == 1.029
assert rnd(thr_aic, 3) == 1.964 and rnd(thr_bic, 2) == 6.01 and rnd(math.sqrt(thr_bic), 2) == 2.45
assert adj8 > adj7 and aic8 > aic7 and rnd(aic7, 2) == 3536.98 and rnd(aic8, 2) == 3537.90

# Problem 2: BIC weights from the BIC values of the eleven best-of-size models.
bic = {k: nd * math.log(bs[k][2] / nd) + math.log(nd) * (k + 2) for k in range(11)}
bmin = min(bic.values())
w = {k: math.exp(-(v - bmin) / 2) for k, v in bic.items()}
tot = math.fsum(w.values())
post = {k: v / tot for k, v in w.items()}
print('Problem 2: BIC - min: ' + ', '.join(f'{k}: {bic[k] - bmin:.2f}' for k in range(3, 11))
      + f'; weights 5: {post[5]:.3f}, 6: {post[6]:.3f}, 7: {post[7]:.3f}')
assert rnd(bic[6] - bmin, 2) == 0.43 and rnd(math.exp(-(bic[6] - bmin) / 2), 3) == 0.806
assert rnd(post[5], 3) == 0.526 and rnd(post[6], 3) == 0.424 and rnd(post[7], 3) == 0.038
assert rnd(bic[7] - bmin, 2) == 5.24 and rnd(bic[4] - bmin, 2) == 8.61

# Problem 3: why the one-SE rule drops x2: the expected t statistic of x2 in the true model, n = 60.
idx = [0, 1, 4]                                     # x1, x2, x5
Sig = np.array([[0.5 ** abs(i - j) for j in idx] for i in idx])
Sinv = np.linalg.inv(Sig)
se2 = math.sqrt(9 * Sinv[1, 1] / 60)                 # large-sample: X'X / n -> Sigma, so Var(b2) ~ sigma^2 [Sigma^-1]_22 / n
delta2 = 1.5 / se2
p_below = {c_: norm.cdf(c_ - delta2) - norm.cdf(-c_ - delta2) for c_ in (1.0, math.sqrt(2), math.sqrt(math.log(60)))}
print(f'Problem 3: [Sigma^-1]_22 {Sinv[1, 1]:.4f}; SE of b2 about {se2:.3f}; t about {delta2:.2f}; '
      + '; '.join(f'P(|t| < {c_:.3f}) about {v:.3f}' for c_, v in p_below.items()))
assert rnd(Sinv[1, 1], 4) == 1.3492 and rnd(se2, 3) == 0.450 and rnd(delta2, 2) == 3.33
assert rnd(p_below[math.sqrt(math.log(60))], 3) == 0.095 and rnd(p_below[math.sqrt(2)], 3) == 0.027
assert rnd(math.sqrt(math.log(60)), 2) == 2.02
# the threshold on |t| that would drop x2 as often as the one-SE rule did (418 of 1,000 data sets)
from scipy.optimize import brentq  # noqa: E402
c_eq = brentq(lambda c_: norm.cdf(c_ - delta2) - norm.cdf(-c_ - delta2) - 0.418, 0.5, 6)
print(f'  a threshold of |t| < {c_eq:.2f} would drop x2 in 41.8% of data sets')
assert rnd(c_eq, 2) == 3.13
assert rnd(w[7], 3) == 0.073 and rnd(w[4], 3) == 0.014 and rnd(1 / w[6], 2) == 1.24
assert rnd(Sinv[1, 1] - 1, 2) == 0.35 and rnd(c_eq / math.sqrt(math.log(60)), 2) == 1.55
print('review-pass asserts passed')

print('\n== Writer pass (Dec 2026): paired tests over the simulated data sets, and the signal-to-noise ratio')
from scipy.stats import ttest_rel, binomtest  # noqa: E402


def holm(ps):
    """Holm-adjusted p-values, in the input order."""
    order = np.argsort(ps)
    adj = np.empty(len(ps))
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


# The unit of independence is the simulated data set: 1,000 independent draws, every rule applied to each.
# Prediction errors per data set are in perr and pe_full (same order). Exactness per data set was only
# counted above, so the simulation is rerun with the same seed and the same sequence of draws to record it.
rng2 = np.random.default_rng(742)
exact_rows = {r_: [] for r_ in rules}
perr2 = {r_: [] for r_ in rules}
for rep in range(R):
    Xs = rng2.standard_normal((NS, PS)) @ Lc.T
    ys = Xs @ beta + rng2.normal(0, SIG, NS)
    rs = best_subsets(Xs, ys)
    rows_s = criteria(rs, NS, PS, float(((ys - ys.mean()) ** 2).sum()))
    fo = list(KFold(10, shuffle=True, random_state=int(rng2.integers(2 ** 31))).split(Xs))
    m_, s_, kmin_, k1se_ = cv_sizes(Xs, ys, fo, PS)
    pick = {'Cp': min(rows_s, key=lambda r: r['cp'])['k'], 'AIC': min(rows_s, key=lambda r: r['aic'])['k'],
            'BIC': min(rows_s, key=lambda r: r['bic'])['k'], 'adjR2': max(rows_s, key=lambda r: r['adjr2'])['k'],
            'CV min': kmin_, 'CV 1SE': k1se_}
    for r_, k in pick.items():
        exact_rows[r_].append(tuple(sorted(rs[k][0])) == TRUE)
        perr2[r_].append(pred_err(rs[k][0], rs[k][1]))
for r_ in rules:   # the rerun reproduces the first run exactly
    assert sum(exact_rows[r_]) == exact[r_] and np.allclose(perr2[r_], perr[r_], rtol=0, atol=1e-12)
pe = {r_: np.array(perr[r_]) for r_ in rules}
pf = np.array(pe_full)
ex = {r_: np.array(exact_rows[r_]) for r_ in rules}

# One family of tests, Holm-corrected: BIC against each other rule on prediction error (5), the one-SE rule
# against the CV minimum (1), each rule against the full model (6), and BIC against the CV minimum on how often
# each chose exactly the true model (exact McNemar test on the discordant data sets, 1).
names_t, diffs, ps = [], [], []
for r_ in ['Cp', 'AIC', 'adjR2', 'CV min', 'CV 1SE']:
    names_t.append(f'PE {r_} - BIC'); diffs.append(float((pe[r_] - pe['BIC']).mean()))
    ps.append(float(ttest_rel(pe[r_], pe['BIC']).pvalue))
names_t.append('PE CV 1SE - CV min'); diffs.append(float((pe['CV 1SE'] - pe['CV min']).mean()))
ps.append(float(ttest_rel(pe['CV 1SE'], pe['CV min']).pvalue))
for r_ in rules:
    names_t.append(f'PE full - {r_}'); diffs.append(float((pf - pe[r_]).mean()))
    ps.append(float(ttest_rel(pf, pe[r_]).pvalue))
b_only = int(np.sum(ex['BIC'] & ~ex['CV min']))
c_only = int(np.sum(~ex['BIC'] & ex['CV min']))
names_t.append('exact BIC vs CV min (McNemar)'); diffs.append(float(ex['BIC'].mean() - ex['CV min'].mean()))
ps.append(float(binomtest(b_only, b_only + c_only, 0.5).pvalue))
adj = holm(np.array(ps))
for nm, df_, p_, a_ in zip(names_t, diffs, ps, adj):
    print(f'  {nm:32s} mean difference {df_:+.4f}  p {p_:.2e}  Holm {a_:.2e}')
same = {r_: int(np.sum(pe[r_] == pe['BIC'])) for r_ in rules if r_ != 'BIC'}
print(f'  data sets where a rule chose the same model as BIC (equal error): {same}')
print(f'  exactly true: BIC only {b_only}, CV min only {c_only}, both {int(np.sum(ex["BIC"] & ex["CV min"]))}')
worse_1se = int(np.sum(pe['CV 1SE'] > pe['CV min'])); better_1se = int(np.sum(pe['CV 1SE'] < pe['CV min']))
print(f'  one-SE rule against CV minimum: worse in {worse_1se}, better in {better_1se}, equal in '
      f'{R - worse_1se - better_1se} data sets')
P = dict(zip(names_t, adj))
assert all(P[f'PE {r_} - BIC'] < 0.001 for r_ in ['Cp', 'AIC', 'adjR2', 'CV 1SE'])
assert all(P[f'PE full - {r_}'] < 0.001 for r_ in rules)
assert P['PE CV 1SE - CV min'] < 0.001 and P['exact BIC vs CV min (McNemar)'] < 0.001
assert P['PE CV min - BIC'] < 0.001

# Signal-to-noise ratio of the simulation, Var(x'beta) / sigma^2, as Hastie, Tibshirani and Tibshirani define it.
snr = float(beta @ S @ beta) / SIG ** 2
print(f'signal variance {beta @ S @ beta:.4f}; SNR {snr:.4f}')
assert abs(float(beta @ S @ beta) - 21.25) < 1e-12 and rnd(snr, 2) == 2.36
print('writer-pass asserts passed')

print('\n== Writer pass (Dec 2026): every other number the revised page prints, asserted')
# Diabetes: best subsets table (RSS to the unit, R^2 and adjusted R^2 to 4 places), criteria table, BIC probabilities.
tab = {1: (1719582, 0.3439, 0.3424), 2: (1416694, 0.4595, 0.4570), 3: (1362709, 0.4801, 0.4765),
       4: (1331431, 0.4920, 0.4874), 5: (1287881, 0.5086, 0.5030), 6: (1271494, 0.5149, 0.5082),
       7: (1267808, 0.5163, 0.5085), 8: (1264715, 0.5175, 0.5086), 10: (1263986, 0.5177, 0.5066)}
for k, (rss_, r2_, a_) in tab.items():
    r = rows[k]
    assert rnd(r['rss'], 0) == rss_ and rnd(r['r2'], 4) == r2_ and rnd(r['adjr2'], 4) == a_, k
assert rnd(rows[9]['adjr2'], 4) == 0.5077
assert [LABELS[j] for j in res[5][0]] == ['sex', 'BMI', 'BP', 'S3', 'S5'] and fw[5] != tuple(sorted(res[5][0]))
assert all(tuple(sorted(fw[k])) == tuple(sorted(res[k][0])) for k in range(11) if k != 5)
crit = {3: (3136.1, 3560.88, 3581.34, 0.001), 4: (3078.6, 3552.62, 3577.17, 0.007), 5: (2993.4, 3539.92, 3568.56, 0.526),
        6: (2969.6, 3536.26, 3568.99, 0.424), 7: (2974.5, 3536.98, 3573.80, 0.038), 8: (2980.8, 3537.90, 3578.81, 0.003),
        10: (3005.7, 3541.64, 3590.74, 0.000)}
for k, (cp_, aic_, bic_, p_) in crit.items():
    r = rows[k]
    assert (rnd(r['cp'], 1), rnd(r['aic'], 2), rnd(r['bic'], 2), rnd(r['post'], 3)) == (cp_, aic_, bic_, p_), k
assert all(r['post'] < 0.04 for r in rows if r['k'] not in (5, 6))
assert min(rows, key=lambda r: r['cp'])['k'] == 6 and min(rows, key=lambda r: r['aic'])['k'] == 6
assert min(rows, key=lambda r: r['bic'])['k'] == 5 and max(rows, key=lambda r: r['adjr2'])['k'] == 8
assert rnd(100 * rows[10]['r2'], 1) == 51.8 and rnd(100 * rows[3]['r2'], 1) == 48.0
assert rnd(rows[10]['rss'] / (n - p - 1), 1) == 2932.7 and rnd(math.log(n), 2) == 6.09 and rnd(math.e ** 2, 1) == 7.4
assert 1 + p * (p + 1) // 2 == 56 and 2 ** p == 1024
assert rnd(math.log(n) / 2, 1) == 3.0
assert rnd(bic[8] - bmin, 2) == 10.25 and rnd(bic[3] - bmin, 2) == 12.78
# Cross-validation of subset size.
cvt = {1: (3915.9, 227.1), 2: (3239.7, 133.6), 3: (3203.8, 158.7), 4: (3123.4, 142.2), 5: (2974.0, 138.1),
       6: (2978.7, 158.6), 7: (2987.4, 161.3), 8: (2956.9, 159.6), 9: (2980.9, 159.0), 10: (2985.2, 157.5)}
for k, (m_, s_) in cvt.items():
    assert (rnd(mean[k], 1), rnd(se[k], 1)) == (m_, s_), k
assert rnd(mean[0], 1) == 5944.6 and kmin == 8 and k1se == 5 and rnd(mean[kmin] + se[kmin], 1) == 3116.5
sd8 = se[kmin] * math.sqrt(10)
k_sd = int(np.min(np.where(mean <= mean[kmin] + sd8)[0]))
print(f'SD of fold MSEs at 8: {sd8:.1f}; threshold {mean[kmin] + sd8:.1f}; choice {k_sd}; '
      f'excess {100 * (mean[k_sd] / mean[kmin] - 1):.2f}%')
assert rnd(sd8, 1) == 504.7 and rnd(mean[kmin] + sd8, 1) == 3461.6 and k_sd == 2
assert rnd(100 * (mean[k_sd] / mean[kmin] - 1), 1) == 9.6
assert max(mean[5:]) - mean[kmin] < 31 and rnd(min(se[5:]), 1) == 138.1 and rnd(max(se[5:]), 1) == 161.3
fold_subs = {k: [tuple(LABELS[j] for j in best_subsets(X[tr], y[tr])[k][0]) for tr, _ in folds0] for k in (3, 4, 5)}
assert fold_subs[5].count(('sex', 'BMI', 'BP', 'S3', 'S5')) == 10 and fold_subs[3].count(('BMI', 'BP', 'S5')) == 9
assert fold_subs[4].count(('BMI', 'BP', 'S1', 'S5')) == 7 and fold_subs[4].count(('BMI', 'BP', 'S3', 'S5')) == 3
# Simulation table and the counts and differences in the text.
simt = {'Cp': (4.15, 31.0, 10.48), 'AIC': (4.32, 26.3, 10.53), 'BIC': (3.27, 59.7, 10.21), 'adjR2': (5.37, 7.8, 10.77),
        'CV min': (3.73, 49.1, 10.42), 'CV 1SE': (2.57, 44.6, 10.75)}
for r_, (ms, ex_, pe_) in simt.items():
    assert (rnd(sim[r_]['mean'], 2), rnd(100 * sim[r_]['exact'], 1), rnd(sim[r_]['pe'], 2)) == (ms, ex_, pe_), r_
assert rnd(np.mean(pe_full), 2) == 11.03 and rnd(np.mean(pe_true), 2) == 9.63
assert max(simt, key=lambda r_: sim[r_]['exact']) == 'BIC' and min(simt, key=lambda r_: sim[r_]['pe']) == 'BIC'
assert sim['CV 1SE']['counts'][2] == 447 and drop_x2 == 418 and rnd(diff_fw / R, 3) == 0.393
assert exact['BIC'] == 597 and exact['CV min'] == 491 and (b_only, c_only) == (143, 37)
assert rnd(float((pe["CV min"] - pe["BIC"]).mean()), 2) == 0.21
assert rnd(float((pe['Cp'] - pe['BIC']).mean()), 2) == 0.27 and rnd(float((pe['CV 1SE'] - pe['CV min']).mean()), 2) == 0.33
fd = {r_: float((pf - pe[r_]).mean()) for r_ in rules}
assert min(fd, key=fd.get) == 'adjR2' and max(fd, key=fd.get) == 'BIC' and rnd(fd['adjR2'], 2) == 0.26 and rnd(fd['BIC'], 2) == 0.82
assert (worse_1se, better_1se) == (315, 240)
print('writer-pass page asserts passed')
