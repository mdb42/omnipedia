"""Numbers for the MTH 645 article one-way-anova.

Part 1: the NHANES 2017-2018 adults in four age groups (18-29, 30-44, 45-59, 60 and over):
  size, mean, SD, skewness.
Part 2: worked one-way ANOVA: 10 adults drawn from each age group (seed 1). Group summaries,
  grand mean, sums of squares and their partition, s_W^2, s_B^2, F, p, critical value, eta^2.
Part 3: expected mean squares and the null distribution of F, by simulation from normal
  populations (30 seeds x 10,000 samples).
Part 4: two groups: F = t^2 on the 20 men and 20 women of two-sample-t-test (same seed).
Part 5: ANOVA as regression on indicator variables: R^2 and the overall F of the fit.
Part 6: Type I error of the classical F test and Welch's ANOVA when variances differ, for
  normal populations with the NHANES age-group SDs and for the NHANES populations themselves
  shifted to a common mean; and the power Welch's ANOVA gives up when variances are equal.
Part 7: Welch's ANOVA on the worked sample; with two groups it is Welch's t test squared
  (the 10 older and 30 younger adults of two-sample-t-test, same seed).
Part 8: Levene's test (median version) on the worked sample: an ANOVA of absolute deviations.
Part 9: the tests on the worked sample rounded to 0.1 mm Hg (the values printed in the article).
Writes data/one-way-anova.json for the figure script.

Run: python tools/experiments/applied-statistics/one-way-anova.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'one-way-anova'
SEEDS = range(30)
REPS = 10_000
GROUPS = [('18-29', 18, 29), ('30-44', 30, 44), ('45-59', 45, 59), ('60+', 60, 200)]
out = {}


def skew(x):
    x = np.asarray(x, float)
    return float(np.mean((x - x.mean()) ** 3) / x.std() ** 3)


def anova(groups):
    """Classical one-way ANOVA from a list of 1-d arrays. Returns a dict of everything."""
    k = len(groups)
    ns = np.array([len(g) for g in groups])
    n = ns.sum()
    means = np.array([g.mean() for g in groups])
    vars_ = np.array([g.var(ddof=1) for g in groups])
    grand = (ns * means).sum() / n
    ssb = (ns * (means - grand) ** 2).sum()
    ssw = ((ns - 1) * vars_).sum()
    sst = sum(((g - grand) ** 2).sum() for g in groups)
    sb2, sw2 = ssb / (k - 1), ssw / (n - k)
    F = sb2 / sw2
    return dict(k=k, n=int(n), ns=ns, means=means, vars=vars_, grand=grand, ssb=ssb, ssw=ssw,
                sst=sst, sb2=sb2, sw2=sw2, F=F, p=1 - sd.f_cdf(F, k - 1, n - k))


def welch_anova(groups):
    """Welch (1951) heteroscedastic one-way ANOVA. Returns F_W, df1, df2, p and pieces."""
    k = len(groups)
    ns = np.array([len(g) for g in groups], float)
    means = np.array([g.mean() for g in groups])
    vars_ = np.array([g.var(ddof=1) for g in groups])
    w = ns / vars_
    W = w.sum()
    xt = (w * means).sum() / W
    A = (w * (means - xt) ** 2).sum() / (k - 1)
    lam = ((1 - w / W) ** 2 / (ns - 1)).sum()
    B = 1 + 2 * (k - 2) / (k * k - 1) * lam
    FW = A / B
    df2 = (k * k - 1) / (3 * lam)
    return dict(w=w, W=W, xt=xt, A=A, lam=lam, B=B, F=FW, df1=k - 1, df2=df2,
                p=1 - sd.f_cdf(FW, k - 1, df2))


def batch_classical(X, ns):
    """Vectorized classical F for REPS samples; X is a list of (REPS, n_i) arrays."""
    k = len(X)
    n = sum(ns)
    m = np.stack([x.mean(axis=1) for x in X], axis=1)
    v = np.stack([x.var(axis=1, ddof=1) for x in X], axis=1)
    nn = np.array(ns, float)
    grand = (m * nn).sum(axis=1) / n
    sb2 = (nn * (m - grand[:, None]) ** 2).sum(axis=1) / (k - 1)
    sw2 = ((nn - 1) * v).sum(axis=1) / (n - k)
    return sb2, sw2, sb2 / sw2


def batch_welch(X, ns):
    k = len(X)
    nn = np.array(ns, float)
    m = np.stack([x.mean(axis=1) for x in X], axis=1)
    v = np.stack([x.var(axis=1, ddof=1) for x in X], axis=1)
    w = nn / v
    W = w.sum(axis=1)
    xt = (w * m).sum(axis=1) / W
    A = (w * (m - xt[:, None]) ** 2).sum(axis=1) / (k - 1)
    lam = ((1 - w / W[:, None]) ** 2 / (nn - 1)).sum(axis=1)
    FW = A / (1 + 2 * (k - 2) / (k * k - 1) * lam)
    df2 = (k * k - 1) / (3 * lam)
    return FW, df2


def f_sf_vec(F, d1, d2):
    """Upper tail of F for arrays (d2 may vary) via the incomplete beta, element by element."""
    d2 = np.broadcast_to(d2, F.shape)
    return np.array([1 - sd.f_cdf(f, d1, b) for f, b in zip(F, d2)])


print('=== Part 1: the four age-group populations ===')
A = sd.nhanes_adults()
pops = []
for name, lo, hi in GROUPS:
    x = A[(A.age >= lo) & (A.age <= hi)].sbp.to_numpy()
    pops.append(x)
    print(f'{name}: N = {len(x)}, mean {x.mean():.2f}, SD {x.std():.2f}, skewness {skew(x):.2f}')
mus = np.array([p.mean() for p in pops])
sds = np.array([p.std() for p in pops])
print(f'SD ratio largest/smallest = {sds.max() / sds.min():.3f}; variance ratio = {(sds.max() / sds.min()) ** 2:.3f}')
print('(NHANES records ages 80 and over as 80; the 60+ group includes them.)')
allp = np.concatenate(pops)
eta_pop = sum(len(p_) * (p_.mean() - allp.mean()) ** 2 for p_ in pops) / ((allp - allp.mean()) ** 2).sum()
print(f'population eta^2 (between-groups share of the total sum of squares) = {eta_pop:.4f}')
out['pops'] = [p.tolist() for p in pops]

print('\n=== Part 2: worked one-way ANOVA, 10 per age group (seed 1) ===')
g = np.random.default_rng(1)
S = [g.choice(p, 10, replace=False) for p in pops]
r = anova(S)
for (name, _, _), x in zip(GROUPS, S):
    print(f'{name}: n {len(x)}, mean {x.mean():.3f}, s {x.std(ddof=1):.3f}, s^2 {x.var(ddof=1):.2f}, '
          f'values {np.round(x, 1).tolist()}')
k, n = r['k'], r['n']
print(f'grand mean = {r["grand"]:.3f}; mean of group means = {r["means"].mean():.3f}')
print('n_i (xbar_i - xbar)^2:', [f'{v:.2f}' for v in r['ns'] * (r['means'] - r['grand']) ** 2])
print('(n_i - 1) s_i^2:', [f'{v:.2f}' for v in (r['ns'] - 1) * r['vars']])
print(f'SSB = {r["ssb"]:.2f}, SSW = {r["ssw"]:.2f}, SSB + SSW = {r["ssb"] + r["ssw"]:.2f}, '
      f'SST (direct) = {r["sst"]:.2f}')
print(f'df: between {k - 1}, within {n - k}, total {n - 1}')
print(f's_B^2 = {r["sb2"]:.2f}, s_W^2 = {r["sw2"]:.2f} (s_W = {math.sqrt(r["sw2"]):.3f}), '
      f'mean of s_i^2 = {r["vars"].mean():.2f}')
print(f'F = {r["F"]:.3f} on ({k - 1}, {n - k}) df, p = {r["p"]:.2e}; '
      f'F crit 0.95 = {sd.f(0.95, k - 1, n - k):.4f}, 0.99 = {sd.f(0.99, k - 1, n - k):.4f}, '
      f'0.999 = {sd.f(0.999, k - 1, n - k):.4f}')
print(f'eta^2 = SSB/SST = {r["ssb"] / r["sst"]:.4f}')
out['worked'] = [x.tolist() for x in S]
out['worked_F'] = r['F']

print('\n=== Part 3: expected mean squares and the null distribution of F (normal, n = 10 each) ===')
sigma = math.sqrt(np.mean(sds ** 2))
mubar = mus.mean()
theory_b = sigma ** 2 + 10 * ((mus - mubar) ** 2).sum() / 3
print(f'normal populations with the NHANES means and common sigma = sqrt(mean sigma_i^2) = {sigma:.3f}')
print(f'sum n_i (mu_i - mubar)^2 / (k-1) = {10 * ((mus - mubar) ** 2).sum() / 3:.2f}; '
      f'theory E[s_W^2] = {sigma ** 2:.2f}, E[s_B^2] = {theory_b:.2f}')
mw, mb, rej_alt = [], [], []
for seed in SEEDS:
    rr = np.random.default_rng(100 + seed)
    X = [rr.normal(mu, sigma, (REPS, 10)) for mu in mus]
    sb2, sw2, F = batch_classical(X, [10] * 4)
    mw.append(sw2.mean())
    mb.append(sb2.mean())
print(f'simulated mean s_W^2: median {np.median(mw):.2f} (IQR {np.percentile(mw, 25):.2f} to {np.percentile(mw, 75):.2f}); '
      f'mean s_B^2: median {np.median(mb):.2f} (IQR {np.percentile(mb, 25):.2f} to {np.percentile(mb, 75):.2f})')
null_q, null_rej, null_mean_b = [], [], []
Fsave = None
crit = sd.f(0.95, 3, 36)
for seed in SEEDS:
    rr = np.random.default_rng(200 + seed)
    X = [rr.normal(0, sigma, (REPS, 10)) for _ in range(4)]
    sb2, sw2, F = batch_classical(X, [10] * 4)
    null_q.append(np.quantile(F, 0.95))
    null_rej.append((F > crit).mean())
    null_mean_b.append(sb2.mean())
    if Fsave is None:
        Fsave = F
print(f'H0 true: mean s_B^2 median {np.median(null_mean_b):.2f} (sigma^2 = {sigma ** 2:.2f}); '
      f'0.95 quantile of F median {np.median(null_q):.4f} (IQR {np.percentile(null_q, 25):.4f} to '
      f'{np.percentile(null_q, 75):.4f}) vs F_(3,36,0.95) = {crit:.4f}; rejection rate median {np.median(null_rej):.4f}')
out['null_F'] = Fsave[:10000].tolist()

print('\n=== Part 4: two groups, F = t^2 (20 men and 20 women, seed 1 as in two-sample-t-test) ===')
men = A[A.sex == 1].sbp.to_numpy()
women = A[A.sex == 2].sbp.to_numpy()
g = np.random.default_rng(1)
a = g.choice(men, 20, replace=False)
b = g.choice(women, 20, replace=False)
r2 = anova([a, b])
sp2 = ((19 * a.var(ddof=1)) + 19 * b.var(ddof=1)) / 38
tv = (a.mean() - b.mean()) / math.sqrt(sp2 * (1 / 20 + 1 / 20))
print(f'xbar men {a.mean():.3f}, women {b.mean():.3f}, grand {r2["grand"]:.3f}; SSB {r2["ssb"]:.3f}; '
      f'd^2 / (1/n1 + 1/n2) = {(a.mean() - b.mean()) ** 2 / 0.1:.3f}')
print(f's_W^2 = {r2["sw2"]:.2f} = s_p^2 = {sp2:.2f}; s_B^2 = {r2["sb2"]:.3f}; F = {r2["F"]:.4f}; '
      f't = {tv:.4f}, t^2 = {tv * tv:.4f}; p (F) = {r2["p"]:.4f}, p (t) = {2 * (1 - sd.t_cdf(abs(tv), 38)):.4f}')
print(f'F_(1,38,0.95) = {sd.f(0.95, 1, 38):.4f}; t_(38,0.975)^2 = {sd.t(0.975, 38) ** 2:.4f}')

print('\n=== Part 5: ANOVA as regression on indicators (worked sample) ===')
y = np.concatenate(S)
lab = np.repeat(np.arange(4), 10)
X = np.column_stack([np.ones(40)] + [(lab == j).astype(float) for j in (1, 2, 3)])
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
fit = X @ beta
R2 = 1 - ((y - fit) ** 2).sum() / ((y - y.mean()) ** 2).sum()
Freg = (R2 / 3) / ((1 - R2) / 36)
print(f'coefficients: intercept {beta[0]:.3f} (mean of 18-29), indicators {np.round(beta[1:], 3).tolist()} '
      f'(differences from 18-29: {np.round(r["means"][1:] - r["means"][0], 3).tolist()})')
print(f'R^2 = {R2:.4f}; overall F = (R^2/3)/((1-R^2)/36) = {Freg:.3f}; residual mean square = '
      f'{((y - fit) ** 2).sum() / 36:.2f}')

print('\n=== Part 6: Type I error, classical F and Welch ANOVA (alpha 0.05, k = 4) ===')
designs = [('equal n', [10, 10, 10, 10]), ('large n, small SD', [20, 15, 10, 5]),
           ('small n, small SD', [5, 10, 15, 20])]
rows = []
for sdset, sdlabel in ((sds, 'NHANES SDs'), (np.full(4, sigma), 'equal SDs')):
    for dname, ns in designs:
        rc, rw = [], []
        for seed in SEEDS:
            rr = np.random.default_rng(300 + seed)
            X = [rr.normal(0, s_, (REPS, m)) for s_, m in zip(sdset, ns)]
            _, _, F = batch_classical(X, ns)
            FW, df2 = batch_welch(X, ns)
            rc.append((F > sd.f(0.95, 3, sum(ns) - 4)).mean())
            # Welch critical value depends on df2 per sample; compare p-values
            rw.append((f_sf_vec(FW, 3, df2) < 0.05).mean())
        nn = np.array(ns, float)
        sig2 = sdset ** 2
        # expected s_W^2 relative to the variance average that s_B^2 targets under H0
        e_w = ((nn - 1) * sig2).sum() / (nn.sum() - 4)
        e_b = ((1 - nn / nn.sum()) * sig2).sum() / 3
        print(f'{sdlabel}, {dname} {ns}: classical {np.median(rc):.3f} (IQR {np.percentile(rc, 25):.3f}-'
              f'{np.percentile(rc, 75):.3f}), Welch {np.median(rw):.3f} (IQR {np.percentile(rw, 25):.3f}-'
              f'{np.percentile(rw, 75):.3f}); E[s_B^2]/E[s_W^2] under H0 = {e_b / e_w:.3f}')
        rows.append(dict(sds=sdlabel, design=dname, ns=ns, classical=float(np.median(rc)),
                         welch=float(np.median(rw)), ratio=float(e_b / e_w)))
out['type1'] = rows
print('NHANES populations shifted to a common mean (drawn with replacement):')
shifted = [p - p.mean() for p in pops]
for dname, ns in designs:
    rc, rw = [], []
    for seed in SEEDS:
        rr = np.random.default_rng(400 + seed)
        X = [rr.choice(p, (REPS, m)) for p, m in zip(shifted, ns)]
        _, _, F = batch_classical(X, ns)
        FW, df2 = batch_welch(X, ns)
        rc.append((F > sd.f(0.95, 3, sum(ns) - 4)).mean())
        rw.append((f_sf_vec(FW, 3, df2) < 0.05).mean())
    print(f'  {dname} {ns}: classical {np.median(rc):.3f}, Welch {np.median(rw):.3f}')
print('power when variances are equal (normal, sigma 1, means 0, 0.3, 0.6, 0.9; n = 10 each, and n = 5 each):')
for m in (5, 10):
    pc, pw = [], []
    for seed in SEEDS:
        rr = np.random.default_rng(500 + seed)
        X = [rr.normal(mu, 1, (REPS, m)) for mu in (0, 0.3, 0.6, 0.9)]
        _, _, F = batch_classical(X, [m] * 4)
        FW, df2 = batch_welch(X, [m] * 4)
        pc.append((F > sd.f(0.95, 3, 4 * m - 4)).mean())
        pw.append((f_sf_vec(FW, 3, df2) < 0.05).mean())
    print(f'  n = {m}: classical {np.median(pc):.3f}, Welch {np.median(pw):.3f}')

print('\n=== Part 7: Welch ANOVA on the worked sample ===')
wr = welch_anova(S)
print(f'weights n_i/s_i^2: {np.round(wr["w"], 5).tolist()}, sum {wr["W"]:.5f}')
print(f'weighted mean {wr["xt"]:.3f}; numerator A = {wr["A"]:.3f}; Lambda = {wr["lam"]:.5f}; '
      f'B = {wr["B"]:.5f}; F_W = {wr["F"]:.3f} on ({wr["df1"]}, {wr["df2"]:.2f}) df, p = {wr["p"]:.2e}')
print(f'F_W referred to (3, 36) df instead: p = {1 - sd.f_cdf(wr["F"], 3, 36):.4f}')
print('per-group terms (1 - w_i/W)^2/(n_i - 1):', np.round((1 - wr['w'] / wr['W']) ** 2 / 9, 5).tolist())
print('two groups: the 10 aged 60+ and 30 aged 18-39 of two-sample-t-test (seed 1)')
young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
old = A[A.age >= 60].sbp.to_numpy()
g = np.random.default_rng(1)
a = g.choice(old, 10, replace=False)
b = g.choice(young, 30, replace=False)
w2 = welch_anova([a, b])
v1, v2 = a.var(ddof=1) / 10, b.var(ddof=1) / 30
tw = (a.mean() - b.mean()) / math.sqrt(v1 + v2)
nu = (v1 + v2) ** 2 / (v1 ** 2 / 9 + v2 ** 2 / 29)
print(f'Welch ANOVA F_W = {w2["F"]:.4f} on (1, {w2["df2"]:.4f}); Welch t = {tw:.4f}, t^2 = {tw * tw:.4f}, '
      f'nu = {nu:.4f}; p {w2["p"]:.4f}')

print('\n=== Part 8: Levene test (median version) on the worked sample ===')
dev = [np.abs(x - np.median(x)) for x in S]
lv = anova(dev)
print('mean absolute deviation from the median by group:', [f'{d.mean():.3f}' for d in dev])
print(f'Levene (Brown-Forsythe) W = {lv["F"]:.3f} on (3, 36) df, p = {lv["p"]:.4f}')

print('\n=== Part 9: the worked sample rounded to 0.1 mm Hg, as printed in the article ===')
R = [np.round(x, 1) for x in S]
rr_ = anova(R)
wr_ = welch_anova(R)
lv_ = anova([np.abs(x - np.median(x)) for x in R])
print(f'classical F = {rr_["F"]:.3f}, p = {rr_["p"]:.4f}; Welch F = {wr_["F"]:.3f}, p = {wr_["p"]:.4f}; '
      f'Levene W = {lv_["F"]:.3f}, p = {lv_["p"]:.4f}')

sd.save(SLUG, out)
