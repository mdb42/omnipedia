"""Numbers for the MTH 645 article kruskal-wallis-test.

Part 1: the worked sample of one-way-anova (10 NHANES adults from each of four age groups,
  seed 1): joint ranks, rank sums and mean ranks, H, the tie correction, the chi-squared
  p-value, a Monte Carlo permutation p-value (30 seeds x 10,000 permutations, median and IQR),
  and the classical F test on the same data.
Part 2: identities: H = (N - 1) SSB_r / SST_r on the ranks (with ties), F computed on the ranks,
  and for two groups H = z^2 of the rank-sum test (20 men and 20 women of two-sample-t-test).
Part 3: Kruskal and Wallis's (1952) bottle-cap example: H and its exact null probability by
  enumerating all 12!/(5! 3! 4!) assignments of the ranks.
Part 4: the null distribution of H for k = 4 groups of 10 (continuous data) against chi-squared
  with 3 df: rejection rate at the chi-squared critical value (30 seeds x 10,000).
Part 5: Type I error when spreads differ (normal populations with equal means and the NHANES
  age-group SDs; equal and unequal group sizes): classical F, Welch's ANOVA, Kruskal-Wallis.
Part 6: power: samples from the four NHANES age groups themselves (5 and 10 per group), and a
  shift model with normal, t_3 and exponential shapes. 30 seeds x 10,000.
Part 7: follow-up comparisons on the worked sample: Dunn-type z statistics for the six pairs
  of mean ranks, and pairwise rank-sum tests, with Bonferroni and Holm adjustments.
Writes data/kruskal-wallis-test.json for the figure script.

Run: python tools/experiments/applied-statistics/kruskal-wallis-test.py
"""
import math
import os
import sys
from itertools import combinations

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'kruskal-wallis-test'
SEEDS = range(30)
REPS = 10_000
GROUPS = [('18-29', 18, 29), ('30-44', 30, 44), ('45-59', 45, 59), ('60+', 60, 200)]
out = {}


def kw(groups):
    """Kruskal-Wallis H (no-ties formula), the tie correction factor and the corrected H."""
    ns = np.array([len(g) for g in groups])
    N = ns.sum()
    allv = np.concatenate(groups)
    r = sd.midranks(allv)
    idx = np.cumsum(np.concatenate([[0], ns]))
    R = np.array([r[idx[i]:idx[i + 1]].sum() for i in range(len(groups))])
    H0 = 12 / (N * (N + 1)) * (R ** 2 / ns).sum() - 3 * (N + 1)
    ties = sd.tie_sizes(allv)
    C = 1 - (ties ** 3 - ties).sum() / (N ** 3 - N)
    H = H0 / C
    k = len(groups)
    return dict(ns=ns, N=N, r=r, R=R, Rbar=R / ns, H0=H0, C=C, H=H, ties=ties.tolist(),
                p=1 - sd.chi2_cdf(H, k - 1))


def anova_F(groups):
    k = len(groups)
    ns = np.array([len(g) for g in groups])
    n = ns.sum()
    means = np.array([np.mean(g) for g in groups])
    grand = np.concatenate(groups).mean()
    ssb = (ns * (means - grand) ** 2).sum()
    ssw = sum(((np.asarray(g) - np.mean(g)) ** 2).sum() for g in groups)
    F = (ssb / (k - 1)) / (ssw / (n - k))
    return F, 1 - sd.f_cdf(F, k - 1, n - k), ssb, ssw


print('=== Part 1: the worked sample (one-way-anova, seed 1) ===')
A = sd.nhanes_adults()
pops = []
for name, lo, hi in GROUPS:
    pops.append(A[(A.age >= lo) & (A.age <= hi)].sbp.to_numpy())
g = np.random.default_rng(1)
S = [g.choice(p, 10, replace=False) for p in pops]
for (name, _, _), x in zip(GROUPS, S):
    print(f'{name}: {np.round(x, 1).tolist()}; median {np.median(x):.3f}')
res = kw(S)
r = res['r']
for i, (name, _, _) in enumerate(GROUPS):
    print(f'{name}: ranks {r[10 * i:10 * i + 10].tolist()}; R = {res["R"][i]}, mean rank {res["Rbar"][i]:.2f}')
N = res['N']
print(f'sum of R = {res["R"].sum()} = N(N+1)/2 = {N * (N + 1) / 2}; overall mean rank {(N + 1) / 2}')
print(f'sum R_i^2/n_i = {(res["R"] ** 2 / res["ns"]).sum():.3f}; 12/(N(N+1)) = 12/{N * (N + 1)}')
print(f'H (no ties formula) = {res["H0"]:.4f}; tie sizes {res["ties"]}; correction factor C = {res["C"]:.6f}; '
      f'H corrected = {res["H"]:.4f}; chi2(3) p = {res["p"]:.5f}; chi2 crit 0.95 = 7.8147')
F, pF, ssb, ssw = anova_F(S)
print(f'classical F = {F:.3f}, p = {pF:.4f}')
allv = np.concatenate(S)
perm_p = []
for seed in SEEDS:
    gg = np.random.default_rng(40_000 + seed)
    P = np.argsort(gg.random((REPS, N)), axis=1)
    RR = r[P].reshape(REPS, 4, 10).sum(axis=2)
    Hs = (12 / (N * (N + 1)) * (RR ** 2 / 10).sum(axis=1) - 3 * (N + 1)) / res['C']
    perm_p.append(np.mean(Hs >= res['H'] - 1e-9))
m, q1, q3 = sd.median_iqr(perm_p)
print(f'permutation p (30 x {REPS}): median {m:.5f} (IQR {q1:.5f}-{q3:.5f})')
out['worked'] = [x.tolist() for x in S]
out['worked_ranks'] = r.tolist()
out['H'] = res['H']

print('\n=== Part 2: identities ===')
rb = (N + 1) / 2
ssb_r = sum(10 * (res['Rbar'][i] - rb) ** 2 for i in range(4))
sst_r = ((r - rb) ** 2).sum()
print(f'SSB on ranks = {ssb_r:.3f}, SST on ranks = {sst_r:.3f} (no ties would be N(N^2-1)/12 = {N * (N * N - 1) / 12:.1f}); '
      f'(N-1) SSB_r/SST_r = {(N - 1) * ssb_r / sst_r:.4f} = H corrected {res["H"]:.4f}')
Fr, pFr, _, _ = anova_F([r[10 * i:10 * i + 10] for i in range(4)])
print(f'F computed on the ranks = {Fr:.3f}, p = {pFr:.4f}; check F_r = (H/(k-1)) / ((N-1-H)/(N-k)) = '
      f'{(res["H"] / 3) / ((N - 1 - res["H"]) / (N - 4)):.3f}')
men = A[A.sex == 1].sbp.to_numpy()
women = A[A.sex == 2].sbp.to_numpy()
g = np.random.default_rng(1)
a = g.choice(men, 20, replace=False)
b = g.choice(women, 20, replace=False)
r2 = kw([a, b])
rr = sd.midranks(np.concatenate([a, b]))
W = rr[:20].sum()
ties = sd.tie_sizes(np.concatenate([a, b]))
varW = 20 * 20 * 41 / 12 - 400 * (ties ** 3 - ties).sum() / (12 * 40 * 39)
z = (W - 20 * 41 / 2) / math.sqrt(varW)
print(f'two groups (20 men, 20 women): H = {r2["H"]:.5f}; rank-sum z (no continuity correction) = {z:.5f}, '
      f'z^2 = {z * z:.5f}; chi2(1) p = {r2["p"]:.4f}')

print('\n=== Part 3: Kruskal and Wallis bottle caps ===')
caps = [[340, 345, 330, 342, 338], [339, 333, 344], [347, 343, 349, 355]]
rc = kw(caps)
print(f'R = {rc["R"].tolist()}, H = {rc["H"]:.3f}, chi2(2) p = {rc["p"]:.4f}')
ranks = np.arange(1, 13)
cnt = 0
ge = 0
for g1 in combinations(range(12), 5):
    rest = [i for i in range(12) if i not in g1]
    for g2 in combinations(rest, 3):
        g3 = [i for i in rest if i not in g2]
        R1, R2, R3 = ranks[list(g1)].sum(), ranks[list(g2)].sum(), ranks[g3].sum()
        H = 12 / (12 * 13) * (R1 ** 2 / 5 + R2 ** 2 / 3 + R3 ** 2 / 4) - 39
        cnt += 1
        ge += H >= rc['H'] - 1e-9
print(f'assignments {cnt} (= 12!/(5!3!4!) = {math.factorial(12) // (120 * 6 * 24)}); P(H >= {rc["H"]:.3f}) = '
      f'{ge}/{cnt} = {ge / cnt:.4f}')
Fc, pFc, _, _ = anova_F(caps)
print(f'F = {Fc:.4f}, p = {pFc:.4f}')

print('\n=== Part 4: null distribution of H, k = 4, n = 10 each ===')
crit = 7.814727903251178
rates, Hsave, Hsum, Hsq = [], None, 0.0, 0.0
for seed in SEEDS:
    gg = np.random.default_rng(50_000 + seed)
    X = gg.standard_normal((REPS, 40))
    R = np.argsort(np.argsort(X, axis=1), axis=1) + 1.0
    RR = R.reshape(REPS, 4, 10).sum(axis=2)
    Hs = 12 / (40 * 41) * (RR ** 2 / 10).sum(axis=1) - 3 * 41
    rates.append(np.mean(Hs > crit))
    Hsum += Hs.sum()
    Hsq += (Hs ** 2).sum()
    if Hsave is None:
        Hsave = Hs
m, q1, q3 = sd.median_iqr(rates)
nall = REPS * len(SEEDS)
Hmean = Hsum / nall
Hvar = Hsq / nall - Hmean ** 2
# exact null mean and variance (Kruskal and Wallis 1952, eqs. 6.1 and 6.2), C = 4 groups, N = 40
Cg, Ng = 4, 40
Vex = 2 * (Cg - 1) - 2 * (3 * Cg ** 2 - 6 * Cg + Ng * (2 * Cg ** 2 - 6 * Cg + 1)) / (5 * Ng * (Ng + 1))     - 6 / 5 * (4 / 10)
print(f'P(H > 7.8147) = {m:.4f} (IQR {q1:.4f}-{q3:.4f}); over all {nall} samples: mean of H {Hmean:.3f} '
      f'(exact {Cg - 1}), var {Hvar:.3f} (exact {Vex:.3f}; chi2(3) var 6)')
out['Hnull'] = np.histogram(Hsave, bins=np.arange(0, 20.25, 0.25))[0].tolist()


def kw_batch(Xs):
    """Kruskal-Wallis rejections (chi-squared approximation, tie-corrected) for a list of
    (reps, n_i) arrays."""
    k = len(Xs)
    ns = np.array([x.shape[1] for x in Xs])
    N = ns.sum()
    Z = np.concatenate(Xs, axis=1)
    R = sd.midranks_rows(Z)
    idx = np.cumsum(np.concatenate([[0], ns]))
    Rs = np.stack([R[:, idx[i]:idx[i + 1]].sum(axis=1) for i in range(k)], axis=1)
    H0 = 12 / (N * (N + 1)) * (Rs ** 2 / ns).sum(axis=1) - 3 * (N + 1)
    # tie term: sum over observations of (t_obs^2 - 1) = sum over groups of t^3 - t
    off = (np.arange(Z.shape[0]) * (Z.max() - Z.min() + 1.0))[:, None]
    Y = Z - Z.min() + off
    flat = np.sort(Y, axis=None)
    t = np.searchsorted(flat, Y, 'right') - np.searchsorted(flat, Y, 'left')
    C = 1 - (t ** 2 - 1).sum(axis=1) / (N ** 3 - N)
    H = H0 / C
    crit_ = {1: 3.841458820694124, 2: 5.991464547107979, 3: 7.814727903251178}[k - 1]
    return H > crit_


def f_batch(Xs):
    k = len(Xs)
    ns = np.array([x.shape[1] for x in Xs])
    n = ns.sum()
    means = np.stack([x.mean(axis=1) for x in Xs], axis=1)
    grand = (means * ns).sum(axis=1) / n
    ssb = (ns * (means - grand[:, None]) ** 2).sum(axis=1)
    ssw = sum(((x - x.mean(axis=1, keepdims=True)) ** 2).sum(axis=1) for x in Xs)
    F = (ssb / (k - 1)) / (ssw / (n - k))
    return F > sd.f(0.95, k - 1, n - k)


_DF2 = np.concatenate([np.arange(2.0, 30.0, 0.02), np.arange(30.0, 200.0, 0.25), np.arange(200.0, 2001.0, 5.0)])
_FCRIT = np.array([sd.f(0.95, 3, v) for v in _DF2])


def welch_batch(Xs):
    k = len(Xs)
    ns = np.array([x.shape[1] for x in Xs], float)
    means = np.stack([x.mean(axis=1) for x in Xs], axis=1)
    vars_ = np.stack([x.var(axis=1, ddof=1) for x in Xs], axis=1)
    w = ns / vars_
    Wt = w.sum(axis=1, keepdims=True)
    xt = (w * means).sum(axis=1, keepdims=True) / Wt
    Aa = (w * (means - xt) ** 2).sum(axis=1) / (k - 1)
    lam = ((1 - w / Wt) ** 2 / (ns - 1)).sum(axis=1)
    B = 1 + 2 * (k - 2) / (k * k - 1) * lam
    FW = Aa / B
    df2 = (k * k - 1) / (3 * lam)
    return FW > np.interp(df2, _DF2, _FCRIT)


def sim(draws, sizes, seed0):
    res = {'F': [], 'Welch': [], 'KW': []}
    for seed in SEEDS:
        gg = np.random.default_rng(seed0 + seed)
        Xs = [d(gg, (REPS, n)) for d, n in zip(draws, sizes)]
        res['F'].append(f_batch(Xs).mean())
        res['Welch'].append(welch_batch(Xs).mean())
        res['KW'].append(kw_batch(Xs).mean())
    return {k: sd.median_iqr(v) for k, v in res.items()}


print('\n=== Part 5: Type I error when spreads differ (normal, equal means, NHANES SDs) ===')
sds = np.array([p.std() for p in pops])
print('SDs:', np.round(sds, 2).tolist())
t1 = {}
for sizes in ((10, 10, 10, 10), (20, 15, 10, 5), (5, 10, 15, 20)):
    draws = [(lambda s_: (lambda gg, sh: s_ * gg.standard_normal(sh)))(s_) for s_ in sds]
    rr = sim(draws, sizes, 60_000 + sizes[0])
    t1[str(sizes)] = {k: v[0] for k, v in rr.items()}
    print(f'  sizes {sizes}: F {rr["F"][0]:.4f} ({rr["F"][1]:.4f}-{rr["F"][2]:.4f}); Welch {rr["Welch"][0]:.4f}; '
          f'KW {rr["KW"][0]:.4f} ({rr["KW"][1]:.4f}-{rr["KW"][2]:.4f})')
# same spreads, same shape: KW exact level check under identical populations
rr = sim([lambda gg, sh: gg.standard_normal(sh)] * 4, (20, 15, 10, 5), 61_000)
print(f'  identical normal populations, sizes (20,15,10,5): F {rr["F"][0]:.4f}, Welch {rr["Welch"][0]:.4f}, KW {rr["KW"][0]:.4f}')

print('\n=== Part 6: power ===')
pw = {}
for n in (5, 10):
    draws = [(lambda p_: (lambda gg, sh: gg.choice(p_, sh)))(p_) for p_ in pops]
    rr = sim(draws, (n,) * 4, 70_000 + n)
    pw[f'nhanes{n}'] = {k: v[0] for k, v in rr.items()}
    print(f'  NHANES age groups, {n} per group: F {rr["F"][0]:.4f}, Welch {rr["Welch"][0]:.4f}, KW {rr["KW"][0]:.4f}')
# shift model: group means 0, d, 2d, 3d times the SD, shapes standardized to variance 1;
# d chosen so that the F test has power about 0.80 for normal data with 10 per group
lam_target = None
lo, hi = 0.05, 1.5
gg = np.random.default_rng(1)
for _ in range(25):
    mid = (lo + hi) / 2
    X = [gg.standard_normal((40_000, 10)) + j * mid for j in range(4)]
    if f_batch(X).mean() < 0.8:
        lo = mid
    else:
        hi = mid
dstep = round((lo + hi) / 2, 3)
print(f'shift step d = {dstep} (group means 0, d, 2d, 3d in SD units)')
shapes = {
    'normal': lambda gg, sh: gg.standard_normal(sh),
    't3': lambda gg, sh: gg.standard_t(3, sh) / math.sqrt(3.0),
    'exponential': lambda gg, sh: gg.exponential(1.0, sh) - 1.0,
}
for j, (name, f_) in enumerate(shapes.items()):
    draws = [(lambda jj: (lambda gg, sh: f_(gg, sh) + jj * dstep))(jj) for jj in range(4)]
    rr = sim(draws, (10,) * 4, 80_000 + 100 * j)
    pw[name] = {k: v[0] for k, v in rr.items()}
    print(f'  {name:12s}, 10 per group: F {rr["F"][0]:.4f} ({rr["F"][1]:.4f}-{rr["F"][2]:.4f}), '
          f'Welch {rr["Welch"][0]:.4f}, KW {rr["KW"][0]:.4f} ({rr["KW"][1]:.4f}-{rr["KW"][2]:.4f})')
out['power'] = pw
out['type1'] = t1

print('\n=== Part 7: follow-up comparisons on the worked sample ===')
names = [g_[0] for g_ in GROUPS]
pairs = list(combinations(range(4), 2))
C = res['C']
sig2 = N * (N + 1) / 12 * C          # variance of a single rank, tie-adjusted (N(N+1)/12 times C)
dunn = []
for i, j in pairs:
    se = math.sqrt(sig2 * (1 / 10 + 1 / 10))
    zz = (res['Rbar'][j] - res['Rbar'][i]) / se
    p = 2 * (1 - sd.N01.cdf(abs(zz)))
    dunn.append((names[i], names[j], res['Rbar'][j] - res['Rbar'][i], zz, p))
print(f'SE of a difference in mean ranks = sqrt(N(N+1)/12 x C x (1/10 + 1/10)) = {math.sqrt(sig2 * 0.2):.4f}')
m_ = len(pairs)
ps = np.array([d_[4] for d_ in dunn])
order = np.argsort(ps)
holm = np.empty(m_)
running = 0
for rank_, ix in enumerate(order):
    running = max(running, min(1, (m_ - rank_) * ps[ix]))
    holm[ix] = running
for (a_, b_, dd_, zz, p), h in zip(dunn, holm):
    print(f'  {a_} vs {b_}: difference in mean ranks {dd_:.2f}, z = {zz:.3f}, p = {p:.4f}, Bonferroni {min(1, 6 * p):.4f}, '
          f'Holm {h:.4f}')
print('pairwise rank-sum tests (each pair ranked separately, exact conditional p):')
prs = []
for i, j in pairs:
    x, y = S[i], S[j]
    rr_ = sd.midranks(np.concatenate([x, y]))
    W_ = rr_[:10].sum()
    v, pr = sd.ranksum_null(rr_, 10)
    pe = float(pr[np.abs(v - 105) >= abs(W_ - 105) - 1e-9].sum())
    prs.append(pe)
    print(f'  {names[i]} vs {names[j]}: W = {W_}, U = {W_ - 55}, exact p = {pe:.4f}')
ps = np.array(prs)
order = np.argsort(ps)
running = 0
for rank_, ix in enumerate(order):
    running = max(running, min(1, (m_ - rank_) * ps[ix]))
    i, j = pairs[ix]
    print(f'  Holm step {rank_ + 1}: {names[i]} vs {names[j]} p = {ps[ix]:.4f}, adjusted {running:.4f}')
sd.save(SLUG, out)
