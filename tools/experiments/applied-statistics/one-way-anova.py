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
    null_rej.append(sd.share(F > crit))
    null_mean_b.append(sb2.mean())
    if Fsave is None:
        Fsave = F
print(f'H0 true: mean s_B^2 median {np.median(null_mean_b):.2f} (sigma^2 = {sigma ** 2:.2f}); '
      f'0.95 quantile of F median {np.median(null_q):.4f} (IQR {np.percentile(null_q, 25):.4f} to '
      f'{np.percentile(null_q, 75):.4f}) vs F_(3,36,0.95) = {crit:.4f}; rejection rate median {sd.median_iqr(null_rej)[0]:.4f}')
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
            rc.append(sd.share(F > sd.f(0.95, 3, sum(ns) - 4)))
            # Welch critical value depends on df2 per sample; compare p-values
            rw.append(sd.share(f_sf_vec(FW, 3, df2) < 0.05))
        nn = np.array(ns, float)
        sig2 = sdset ** 2
        # expected s_W^2 relative to the variance average that s_B^2 targets under H0
        e_w = ((nn - 1) * sig2).sum() / (nn.sum() - 4)
        e_b = ((1 - nn / nn.sum()) * sig2).sum() / 3
        print(f'{sdlabel}, {dname} {ns}: classical {sd.median_iqr(rc)[0]:.3f} (IQR {sd.median_iqr(rc)[1]:.3f}-'
              f'{sd.median_iqr(rc)[2]:.3f}), Welch {sd.median_iqr(rw)[0]:.3f} (IQR {sd.median_iqr(rw)[1]:.3f}-'
              f'{sd.median_iqr(rw)[2]:.3f}); E[s_B^2]/E[s_W^2] under H0 = {e_b / e_w:.3f}')
        rows.append(dict(sds=sdlabel, design=dname, ns=ns, classical=float(sd.median_iqr(rc)[0]),
                         welch=float(sd.median_iqr(rw)[0]), ratio=float(e_b / e_w)))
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
        rc.append(sd.share(F > sd.f(0.95, 3, sum(ns) - 4)))
        rw.append(sd.share(f_sf_vec(FW, 3, df2) < 0.05))
    print(f'  {dname} {ns}: classical {sd.median_iqr(rc)[0]:.3f}, Welch {sd.median_iqr(rw)[0]:.3f}')
print('power when variances are equal (normal, sigma 1, means 0, 0.3, 0.6, 0.9; n = 10 each, and n = 5 each):')
for m in (5, 10):
    pc, pw = [], []
    for seed in SEEDS:
        rr = np.random.default_rng(500 + seed)
        X = [rr.normal(mu, 1, (REPS, m)) for mu in (0, 0.3, 0.6, 0.9)]
        _, _, F = batch_classical(X, [m] * 4)
        FW, df2 = batch_welch(X, [m] * 4)
        pc.append(sd.share(F > sd.f(0.95, 3, 4 * m - 4)))
        pw.append(sd.share(f_sf_vec(FW, 3, df2) < 0.05))
    print(f'  n = {m}: classical {sd.median_iqr(pc)[0]:.3f}, Welch {sd.median_iqr(pw)[0]:.3f}')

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
print('\n== Reference pass (Nov 2026)')
# The rotation behind the chi-squared distribution of SSB: for any group sizes, with Q an
# orthogonal matrix whose first row is u = sqrt(n_i/n), SSB/sigma^2 = W_2^2 + ... + W_k^2.
rp_g = np.random.default_rng(2026)
for rp_ns in ([10, 10, 10, 10], [20, 15, 10, 5], [3, 7], [2, 9, 4, 30, 11]):
    rp_nn = np.array(rp_ns, float)
    rp_k, rp_n = len(rp_ns), rp_nn.sum()
    rp_u = np.sqrt(rp_nn / rp_n)
    # Gram-Schmidt: u, then the standard basis vectors, dropping the one that becomes zero
    rp_rows = [rp_u]
    for rp_j in range(rp_k):
        rp_v = np.eye(rp_k)[rp_j].copy()
        for rp_q in rp_rows:
            rp_v -= (rp_v @ rp_q) * rp_q
        if np.linalg.norm(rp_v) > 1e-8 and len(rp_rows) < rp_k:
            rp_rows.append(rp_v / np.linalg.norm(rp_v))
    rp_Q = np.array(rp_rows)
    assert rp_Q.shape == (rp_k, rp_k) and np.allclose(rp_Q @ rp_Q.T, np.eye(rp_k)) and np.allclose(rp_Q[0], rp_u)
    rp_mu, rp_sig = 120.0, 17.0
    rp_xb = rp_mu + rp_sig / np.sqrt(rp_nn) * rp_g.standard_normal(rp_k)   # group means under H0
    rp_Z = np.sqrt(rp_nn) * (rp_xb - rp_mu) / rp_sig
    rp_W = rp_Q @ rp_Z
    rp_grand = (rp_nn * rp_xb).sum() / rp_n
    rp_ssb = (rp_nn * (rp_xb - rp_grand) ** 2).sum()
    assert abs(rp_ssb / rp_sig ** 2 - (rp_W[1:] ** 2).sum()) < 1e-9
    assert abs(rp_W[0] - math.sqrt(rp_n) * (rp_grand - rp_mu) / rp_sig) < 1e-9
print('rotation identity SSB/sigma^2 = W_2^2 + ... + W_k^2 holds for the group sizes tried')

# Expected mean squares when the variances differ (H0 true): sizes 20, 15, 10, 5 with the NHANES SDs.
rp_sd4 = np.array([11.32, 15.36, 18.91, 21.02])
for rp_ns in ([10, 10, 10, 10], [20, 15, 10, 5], [5, 10, 15, 20]):
    rp_nn = np.array(rp_ns, float)
    rp_n = rp_nn.sum()
    rp_essw = ((rp_nn - 1) * rp_sd4 ** 2).sum()
    rp_essb = ((1 - rp_nn / rp_n) * rp_sd4 ** 2).sum()
    print(f'sizes {rp_ns}: E[SSW] = {rp_essw:.2f}, E[s_W^2] = {rp_essw / (rp_n - 4):.2f}; E[SSB] = {rp_essb:.2f}, '
          f'E[s_B^2] = {rp_essb / 3:.2f}; ratio {rp_essb / 3 / (rp_essw / (rp_n - 4)):.3f}; terms SSW '
          f'{np.round((rp_nn - 1) * rp_sd4 ** 2, 2).tolist()}, SSB {np.round((1 - rp_nn / rp_n) * rp_sd4 ** 2, 2).tolist()}')
print('   variances', np.round(rp_sd4 ** 2, 2).tolist(), 'average', round(float((rp_sd4 ** 2).mean()), 2))

# Worked problem 1: systolic blood pressure in four smoking groups (an exercise in the course
# text's chapter on the analysis of variance), from summary statistics.
rp_nn = np.array([269, 53, 28, 9], float)
rp_xb = np.array([115, 114, 118, 126], float)
rp_s = np.array([13.4, 10.1, 11.6, 12.2])
rp_n, rp_k = rp_nn.sum(), 4
rp_wterms = (rp_nn - 1) * rp_s ** 2
rp_ssw = rp_wterms.sum()
rp_sw2 = rp_ssw / (rp_n - rp_k)
rp_grand = (rp_nn * rp_xb).sum() / rp_n
rp_bterms = rp_nn * (rp_xb - rp_grand) ** 2
rp_ssb = rp_bterms.sum()
rp_sb2 = rp_ssb / (rp_k - 1)
rp_F = rp_sb2 / rp_sw2
rp_p = 1 - sd.f_cdf(rp_F, 3, 355)
print(f'smoking groups: n = {rp_n:.0f}; within terms {np.round(rp_wterms, 2).tolist()}, SSW = {rp_ssw:.2f}, '
      f's_W^2 = {rp_sw2:.2f}, s_W = {math.sqrt(rp_sw2):.2f}; sum n x = {(rp_nn * rp_xb).sum():.0f}, grand mean {rp_grand:.4f}; '
      f'deviations {np.round(rp_xb - rp_grand, 4).tolist()}, between terms {np.round(rp_bterms, 2).tolist()}, '
      f'SSB = {rp_ssb:.2f}, s_B^2 = {rp_sb2:.2f}; F = {rp_F:.3f} on (3, 355), p = {rp_p:.4f}; '
      f'F_(3,355,0.95) = {sd.f(0.95, 3, 355):.4f}, F_(3,355,0.99) = {sd.f(0.99, 3, 355):.4f}; '
      f'eta^2 = {rp_ssb / (rp_ssb + rp_ssw):.4f}')

# Worked problem 2: Welch's ANOVA on the same summary statistics.
rp_w = rp_nn / rp_s ** 2
rp_W = rp_w.sum()
rp_xt = (rp_w * rp_xb).sum() / rp_W
rp_num = (rp_w * (rp_xb - rp_xt) ** 2).sum() / 3
rp_lt = (1 - rp_w / rp_W) ** 2 / (rp_nn - 1)
rp_lam = rp_lt.sum()
rp_den = 1 + 2 * 2 / 15 * rp_lam
rp_FW = rp_num / rp_den
rp_df2 = 15 / (3 * rp_lam)
print(f'   Welch: weights {np.round(rp_w, 4).tolist()}, W = {rp_W:.4f}, weighted mean {rp_xt:.3f}; '
      f'terms w(x - xt)^2 {np.round(rp_w * (rp_xb - rp_xt) ** 2, 3).tolist()}, numerator {rp_num:.3f}; '
      f'Lambda terms {np.round(rp_lt, 5).tolist()}, Lambda = {rp_lam:.5f}, denominator {rp_den:.5f}; '
      f'F_W = {rp_FW:.3f} on (3, {rp_df2:.2f}), p = {1 - sd.f_cdf(rp_FW, 3, rp_df2):.4f}')

# Worked problem 3: two groups of unequal size, F = t^2 (10 aged 60+ and 30 aged 18-39, seed 1).
rp_young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
rp_old = A[A.age >= 60].sbp.to_numpy()
rp_g = np.random.default_rng(1)
rp_a = rp_g.choice(rp_old, 10, replace=False)
rp_b = rp_g.choice(rp_young, 30, replace=False)
rp_res = anova([rp_a, rp_b])
rp_d = rp_a.mean() - rp_b.mean()
rp_sp2 = (9 * rp_a.var(ddof=1) + 29 * rp_b.var(ddof=1)) / 38
rp_t = rp_d / math.sqrt(rp_sp2 * (1 / 10 + 1 / 30))
print(f'two groups 10 and 30: means {rp_a.mean():.3f}, {rp_b.mean():.3f}; grand mean {rp_res["grand"]:.3f} '
      f'(plain average {(rp_a.mean() + rp_b.mean()) / 2:.3f}); deviations {rp_a.mean() - rp_res["grand"]:.3f}, '
      f'{rp_b.mean() - rp_res["grand"]:.3f}; SSB terms {10 * (rp_a.mean() - rp_res["grand"]) ** 2:.2f}, '
      f'{30 * (rp_b.mean() - rp_res["grand"]) ** 2:.2f}; SSB = {rp_res["ssb"]:.2f}; d^2/(1/10 + 1/30) = '
      f'{rp_d ** 2 / (1 / 10 + 1 / 30):.2f}; s_W^2 = {rp_res["sw2"]:.2f}; F = {rp_res["F"]:.3f}; t = {rp_t:.4f}, '
      f't^2 = {rp_t ** 2:.3f}; p = {rp_res["p"]:.2e}; F_(1,38,0.95) = {sd.f(0.95, 1, 38):.4f}')
assert abs(rp_res['F'] - rp_t ** 2) < 1e-9

# A two-way layout: age group by sex, 5 adults per cell (seed 1).
rp_g = np.random.default_rng(1)
rp_cells = []
for _, rp_lo, rp_hi in GROUPS:
    rp_row = []
    for rp_sex in (1, 2):
        rp_pop = A[(A.age >= rp_lo) & (A.age <= rp_hi) & (A.sex == rp_sex)].sbp.to_numpy()
        rp_row.append(rp_g.choice(rp_pop, 5, replace=False))
    rp_cells.append(rp_row)
rp_Y = np.array(rp_cells)                       # shape (4 age groups, 2 sexes, 5)
rp_a_, rp_b_, rp_r_ = rp_Y.shape
rp_cm = rp_Y.mean(axis=2)
rp_am, rp_bm, rp_gm = rp_Y.mean(axis=(1, 2)), rp_Y.mean(axis=(0, 2)), rp_Y.mean()
rp_ssA = rp_b_ * rp_r_ * ((rp_am - rp_gm) ** 2).sum()
rp_ssB = rp_a_ * rp_r_ * ((rp_bm - rp_gm) ** 2).sum()
rp_ssAB = rp_r_ * ((rp_cm - rp_am[:, None] - rp_bm[None, :] + rp_gm) ** 2).sum()
rp_ssE = ((rp_Y - rp_cm[:, :, None]) ** 2).sum()
rp_ssT = ((rp_Y - rp_gm) ** 2).sum()
rp_cellss = rp_r_ * ((rp_cm - rp_gm) ** 2).sum()
assert abs(rp_ssA + rp_ssB + rp_ssAB + rp_ssE - rp_ssT) < 1e-6 and abs(rp_ssA + rp_ssB + rp_ssAB - rp_cellss) < 1e-6
rp_dfE = rp_a_ * rp_b_ * (rp_r_ - 1)
rp_msE = rp_ssE / rp_dfE
print('two-way: cell means (rows age groups; men, women):', np.round(rp_cm, 2).tolist())
print(f'   age means {np.round(rp_am, 2).tolist()}, sex means {np.round(rp_bm, 2).tolist()}, grand {rp_gm:.2f}')
for rp_name, rp_ss, rp_df in (('age', rp_ssA, rp_a_ - 1), ('sex', rp_ssB, rp_b_ - 1),
                              ('interaction', rp_ssAB, (rp_a_ - 1) * (rp_b_ - 1))):
    rp_Fx = rp_ss / rp_df / rp_msE
    print(f'   {rp_name}: SS {rp_ss:.2f}, df {rp_df}, MS {rp_ss / rp_df:.2f}, F {rp_Fx:.3f}, '
          f'p {1 - sd.f_cdf(rp_Fx, rp_df, rp_dfE):.4f}')
print(f'   within cells: SS {rp_ssE:.2f}, df {rp_dfE}, MS {rp_msE:.2f}; total SS {rp_ssT:.2f}, df {rp_Y.size - 1}; '
      f'between cells SS {rp_cellss:.2f}')
print('   values:', np.round(rp_Y, 1).tolist())

# ---- assertions for every number the reference pass added to the article ----
def rp_r(x, d):
    return [round(float(v), d) for v in np.asarray(x, float).ravel()]


# expected mean squares (worked problem 4 and the equal-sizes formula)
rp_var4 = rp_sd4 ** 2
assert rp_r(rp_var4, 2) == [128.14, 235.93, 357.59, 441.84] and abs(rp_var4.mean() - 290.88) < 0.005
rp_n4 = np.array([20, 15, 10, 5], float)
assert rp_r((rp_n4 - 1) * rp_var4, 2) == [2434.71, 3303.01, 3218.29, 1767.36]
assert abs(((rp_n4 - 1) * rp_var4).sum() - 10723.37) < 0.005 and abs(((rp_n4 - 1) * rp_var4).sum() / 46 - 233.12) < 0.005
assert abs(((1 - rp_n4 / 50) * rp_var4).sum() - 925.76) < 0.005 and abs(((1 - rp_n4 / 50) * rp_var4).sum() / 3 - 308.59) < 0.005
assert abs((((1 - rp_n4 / 50) * rp_var4).sum() / 3) / (((rp_n4 - 1) * rp_var4).sum() / 46) - 1.324) < 5e-4
rp_e = np.full(4, 10.0)
assert abs(((rp_e - 1) * rp_var4).sum() / 36 - rp_var4.mean()) < 1e-9 and abs(((1 - rp_e / 40) * rp_var4).sum() / 3 - rp_var4.mean()) < 1e-9
# worked problem 1
assert rp_n == 359 and rp_r(rp_wterms, 2) == [48122.08, 5304.52, 3633.12, 1190.72] and abs(rp_ssw - 58250.44) < 0.005
assert abs(rp_sw2 - 164.09) < 0.005 and abs(math.sqrt(rp_sw2) - 12.81) < 0.005 and (rp_nn * rp_xb).sum() == 41415
assert abs(rp_grand - 115.362) < 5e-4 and rp_r(rp_xb - rp_grand, 3) == [-0.362, -1.362, 2.638, 10.638]
assert rp_r(rp_bterms, 2) == [35.27, 98.33, 194.84, 1018.48] and abs(rp_ssb - 1346.92) < 0.005
assert abs(rp_sb2 - 448.97) < 0.005 and abs(rp_F - 2.736) < 5e-4 and abs(rp_p - 0.0435) < 5e-5
assert abs(sd.f(0.95, 3, 355) - 2.6301) < 5e-5 and abs(sd.f(0.99, 3, 355) - 3.8372) < 5e-5
assert abs(rp_bterms[3] / rp_ssb - 0.76) < 0.005 and abs(rp_ssb / (rp_ssb + rp_ssw) - 0.023) < 5e-4
assert abs(rp_xb.mean() - 118.25) < 1e-9
# worked problem 2
assert rp_r(rp_s ** 2, 2) == [179.56, 102.01, 134.56, 148.84] and rp_r(rp_w, 4) == [1.4981, 0.5196, 0.2081, 0.0605]
assert abs(rp_W - 2.2862) < 5e-5 and abs(rp_xt - 115.337) < 5e-4
assert rp_r(rp_w * (rp_xb - rp_xt) ** 2, 3) == [0.170, 0.928, 1.476, 6.875]
assert abs((rp_w * (rp_xb - rp_xt) ** 2).sum() - 9.450) < 5e-4 and abs(rp_num - 3.150) < 5e-4
assert rp_r(rp_lt, 5) == [0.00044, 0.01148, 0.03060, 0.11848] and abs(rp_lam - 0.16100) < 5e-6
assert abs(rp_den - 1.04293) < 5e-6 and abs(rp_FW - 3.020) < 5e-4 and abs(rp_df2 - 31.06) < 0.005
assert abs(1 - sd.f_cdf(rp_FW, 3, rp_df2) - 0.0445) < 5e-5 and abs(rp_lt[3] / rp_lam - 0.74) < 0.005
# worked problem 3 (rp_r was the anova result; it is rp_res below)
assert abs(rp_a.mean() - 142.333) < 5e-4 and abs(rp_b.mean() - 115.511) < 5e-4 and abs(rp_res['grand'] - 122.217) < 5e-4
assert abs((rp_a.mean() + rp_b.mean()) / 2 - 128.922) < 5e-4
assert abs(rp_a.mean() - rp_res['grand'] - 20.117) < 5e-4 and abs(rp_b.mean() - rp_res['grand'] + 6.706) < 5e-4
assert abs(10 * (rp_a.mean() - rp_res['grand']) ** 2 - 4046.80) < 0.005
assert abs(30 * (rp_b.mean() - rp_res['grand']) ** 2 - 1348.93) < 0.005 and abs(rp_res['ssb'] - 5395.74) < 0.005
assert abs(rp_d - 26.822) < 5e-4 and abs(rp_d ** 2 / (1 / 10 + 1 / 30) - rp_res['ssb']) < 1e-6
assert abs(rp_res['sw2'] - 227.47) < 0.005 and abs(rp_res['sw2'] - rp_sp2) < 1e-9 and abs(rp_res['F'] - 23.72) < 0.005
assert abs(rp_t - 4.870) < 5e-4 and abs(sd.f(0.95, 1, 38) - 4.0982) < 5e-5 and abs(sd.t(0.975, 38) ** 2 - sd.f(0.95, 1, 38)) < 1e-6
# the two-way example
assert rp_r(rp_cm, 2) == [110.93, 111.33, 122.27, 110.13, 126.13, 121.60, 138.80, 136.93]
assert rp_r(rp_am, 2) == [111.13, 116.20, 123.87, 137.87] and rp_r(rp_bm, 2) == [124.53, 120.00] and abs(rp_gm - 122.27) < 0.005
assert abs(rp_ssA - 4066.76) < 0.005 and abs(rp_ssB - 205.51) < 0.005 and abs(rp_ssAB - 223.02) < 0.005
assert abs(rp_ssE - 5541.87) < 0.005 and abs(rp_ssT - 10037.16) < 0.005 and abs(rp_cellss - 4495.29) < 0.005
assert rp_dfE == 32 and abs(rp_msE - 173.18) < 0.005
assert abs(rp_ssA / 3 - 1355.59) < 0.005 and abs(rp_ssAB / 3 - 74.34) < 0.005
assert abs(rp_ssA / 3 / rp_msE - 7.827) < 5e-4 and abs(1 - sd.f_cdf(rp_ssA / 3 / rp_msE, 3, 32) - 0.0005) < 5e-5
assert abs(rp_ssB / rp_msE - 1.187) < 5e-4 and abs(1 - sd.f_cdf(rp_ssB / rp_msE, 1, 32) - 0.284) < 5e-4
assert abs(rp_ssAB / 3 / rp_msE - 0.429) < 5e-4 and abs(1 - sd.f_cdf(rp_ssAB / 3 / rp_msE, 3, 32) - 0.733) < 5e-4
rp_gap = rp_cm[:, 0] - rp_cm[:, 1]
print('   men minus women by age group:', rp_r(rp_gap, 2), '; overall', round(float(rp_bm[0] - rp_bm[1]), 2))
assert rp_r(rp_gap, 2)[0] == -0.40 and abs(rp_gap.max() - 12.13) < 0.005 and int(rp_gap.argmax()) == 1
assert abs(rp_bm[0] - rp_bm[1] - 4.53) < 0.005
# the regression identity F = (R^2/3)/((1 - R^2)/36) on the worked sample S of Part 2
rp_w = anova(S)
rp_R2 = rp_w['ssb'] / rp_w['sst']
assert abs(rp_R2 / 3 / ((1 - rp_R2) / 36) - rp_w['F']) < 1e-9 and abs(rp_w['F'] - 5.716) < 5e-4 and abs(rp_R2 - 0.3227) < 5e-5
# eta^2 and F when every group is r times as large with the same means and variances
for rp_rep in (2, 5, 50):
    rp_ssb_r = rp_rep * rp_w['ssb']
    rp_ssw_r = sum((rp_rep * 10 - 1) * v for v in rp_w['vars'])
    rp_F_r = rp_ssb_r / 3 / (rp_ssw_r / (40 * rp_rep - 4))
    print(f'   group sizes x{rp_rep}: eta^2 = {rp_ssb_r / (rp_ssb_r + rp_ssw_r):.4f}, F = {rp_F_r:.2f} ({rp_F_r / rp_w["F"]:.2f} times)')
    assert abs(rp_ssb_r / (rp_ssb_r + rp_ssw_r) - rp_R2) < 0.03 and abs(rp_F_r / rp_w['F'] / rp_rep - 1) < 0.15
    if rp_rep == 2:
        assert abs(rp_ssb_r / (rp_ssb_r + rp_ssw_r) - 0.311) < 5e-4 and abs(rp_F_r - 11.43) < 0.005
print('reference pass: all assertions passed')
