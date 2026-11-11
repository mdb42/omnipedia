"""Numbers for the MTH 645 article wilcoxon-rank-sum-test.

Part 1: NHANES 2017-2018 adult populations (men, women; aged 18-39, aged 60 and over): mean,
  median, and the Mann-Whitney probability P(X > Y) + P(X = Y)/2 for a random member of each.
Part 2: worked exact test: 8 men and 8 women (seed 1). Joint ranking, W, U from the ranks and
  U by counting pairs, the exact null distribution of U (Mann and Whitney's recurrence, no
  ties) and the exact conditional distribution of W over the observed midranks, the normal
  approximation, and the pooled t test.
Part 3: Mann and Whitney's (1947) Table I: entries recomputed by the recurrence.
Part 4: normal approximation with ties: the 20 men and 20 women of two-sample-t-test (seed 1),
  and the 10 adults aged 60+ and 30 aged 18-39 of the same article (seed 1).
Part 5: what the test tests: (a) populations with equal medians and different shapes,
  rejection rates as n grows (NHANES women shifted to the men's median; and an exponential
  against a normal with the same median); (b) P(X > Y) = 1/2 with unequal spreads: Type I error
  of the rank-sum test and Welch's t for normal populations with SDs 1 and 3, equal and
  unequal sizes. 30 seeds x 10,000 samples, median and IQR.
Part 6: efficiency: ARE 12 s^2 (int f^2)^2 for several shapes; simulated power at 20 per
  group for a shift giving the pooled t 80% power under normality; Type I error at shift 0.
Part 7: one gross error: the 10 + 30 sample with one older adult's value multiplied by 10.
Writes data/wilcoxon-rank-sum-test.json for the figure script.

Run: python tools/experiments/applied-statistics/wilcoxon-rank-sum-test.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'wilcoxon-rank-sum-test'
SEEDS = range(30)
REPS = 10_000
out = {}


def mw_prob(x, y):
    """P(X > Y) + P(X = Y)/2 for independent random members of the two arrays (via ranks)."""
    r = sd.midranks(np.concatenate([x, y]))
    W = r[:len(x)].sum()
    return (W - len(x) * (len(x) + 1) / 2) / (len(x) * len(y))


def ranksum(a, b, cc=True):
    """Rank-sum test of sample a against b. Returns dict with W (ranks of a), U (= W -
    n1(n1+1)/2), the tie-corrected normal approximation and the exact conditional p."""
    n1, n2 = len(a), len(b)
    N = n1 + n2
    r = sd.midranks(np.concatenate([a, b]))
    W = r[:n1].sum()
    U = W - n1 * (n1 + 1) / 2
    ties = sd.tie_sizes(np.concatenate([a, b]))
    EW = n1 * (N + 1) / 2
    var0 = n1 * n2 * (N + 1) / 12
    var = var0 - n1 * n2 * (ties ** 3 - ties).sum() / (12 * N * (N - 1))
    dev = abs(W - EW) - (0.5 if cc else 0.0)
    z = max(dev, 0) / math.sqrt(var)
    v, p = sd.ranksum_null(r, n1)
    pex = float(p[np.abs(v - EW) >= abs(W - EW) - 1e-9].sum())
    return dict(W=W, U=U, EW=EW, EU=n1 * n2 / 2, var0=var0, var=var, ties=ties.tolist(), z=z,
                p=2 * (1 - sd.N01.cdf(z)), pexact=pex, ranks=r)


def pooled_t(a, b):
    n1, n2 = len(a), len(b)
    sp2 = ((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2)
    t = (a.mean() - b.mean()) / math.sqrt(sp2 * (1 / n1 + 1 / n2))
    return t, 2 * (1 - sd.t_cdf(abs(t), n1 + n2 - 2))


def welch_t(a, b):
    v1, v2 = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    t = (a.mean() - b.mean()) / math.sqrt(v1 + v2)
    nu = (v1 + v2) ** 2 / (v1 ** 2 / (len(a) - 1) + v2 ** 2 / (len(b) - 1))
    return t, nu, 2 * (1 - sd.t_cdf(abs(t), nu))


print('=== Part 1: populations ===')
A = sd.nhanes_adults()
men = A[A.sex == 1].sbp.to_numpy()
women = A[A.sex == 2].sbp.to_numpy()
young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
old = A[A.age >= 60].sbp.to_numpy()
for name, x in (('men', men), ('women', women), ('aged 18-39', young), ('aged 60+', old)):
    print(f'{name}: N = {len(x)}, mean {x.mean():.2f}, median {np.median(x):.2f}, SD {x.std():.2f}')
vm, cm = np.unique(men, return_counts=True)
vw, cw = np.unique(women, return_counts=True)
common, im, iw = np.intersect1d(vm, vw, return_indices=True)
p_eq = (cm[im] * cw[iw]).sum() / (len(men) * len(women))
print(f'P(man > woman) + P(=)/2 = {mw_prob(men, women):.4f}; P(man = woman) = {p_eq:.4f}')
print(f'P(older > younger) + P(=)/2 = {mw_prob(old, young):.4f}')
out['pops'] = dict(men=men.tolist(), women=women.tolist())

print('\n=== Part 2: worked exact test, 8 men and 8 women (seed 1) ===')
g = np.random.default_rng(1)
a = g.choice(men, 8, replace=False)
b = g.choice(women, 8, replace=False)
print('men  :', np.round(a, 3).tolist())
print('women:', np.round(b, 3).tolist())
res = ranksum(a, b)
r = res['ranks']
lab = ['M'] * 8 + ['W'] * 8
vals = np.concatenate([a, b])
order = np.argsort(vals, kind='mergesort')
print('joint ordering (value, group, rank):', [(round(float(vals[i]), 1), lab[i], float(r[i])) for i in order])
print(f"rank sums: men W = {res['W']}, women = {r[8:].sum()}, total {r.sum()} = N(N+1)/2 = {16 * 17 / 2}")
cnt = sum((ai > bj) + 0.5 * (ai == bj) for ai in a for bj in b)
print(f"U = W - n1(n1+1)/2 = {res['W']} - 36 = {res['U']}; pairs with man > woman (ties 1/2): {cnt}; "
      f"U' = n1 n2 - U = {64 - res['U']}")
pu = sd.mann_whitney_null(8, 8)
U = res['U']
lo_tail = pu[:int(math.floor(min(U, 64 - U))) + 1].sum()
print(f"Mann-Whitney recurrence (no ties): P(U <= {int(min(U, 64 - U))}) = {lo_tail:.4f}, two-sided {2 * lo_tail:.4f}")
print(f"exact conditional (observed midranks): p = {res['pexact']:.4f}")
print(f"E(U) = {res['EU']}, Var(U) without ties = {res['var0']:.3f}, with ties = {res['var']:.3f}; "
      f"z (cc) = {res['z']:.4f}, p = {res['p']:.4f}")
t, pt = pooled_t(a, b)
print(f'pooled t = {t:.3f}, p = {pt:.4f}; means {a.mean():.3f} vs {b.mean():.3f}; medians {np.median(a):.3f} vs {np.median(b):.3f}')
out['worked8'] = dict(a=a.tolist(), b=b.tolist(), pu=pu.tolist(), U=U)
# number of arrangements
print(f'C(16, 8) = {math.comb(16, 8)}; P(U <= 18) = {pu[:19].sum():.4f}')

print('\n=== Part 3: Mann and Whitney Table I spot checks ===')
for n, m, u, ref in [(3, 3, 2, .200), (4, 4, 3, .100), (5, 5, 4, .048), (6, 6, 7, .047), (7, 7, 11, .049),
                     (8, 8, 13, .025), (8, 8, 12, .019), (7, 4, 8, .158), (8, 5, 9, .064)]:
    print(f'  n = {n}, m = {m}, P(U <= {u}): table {ref:.3f}, recurrence {sd.mann_whitney_null(n, m)[:u + 1].sum():.4f}')
# critical values for n1 = n2 = 8 at two-sided 0.05
cum = np.cumsum(pu)
uc = int(np.nonzero(2 * cum <= 0.05)[0][-1])
print(f'n1 = n2 = 8: reject when min(U, 64 - U) <= {uc}; actual size {2 * cum[uc]:.4f}')
# normal approximation accuracy for 8, 8 at the critical value
zc = (32 - uc - 0.5) / math.sqrt(64 * 17 / 12)
print(f'  normal with cc at U = {uc}: two-sided {2 * (1 - sd.N01.cdf(zc)):.4f}')

print('\n=== Part 4: normal approximation with ties ===')
g = np.random.default_rng(1)
a = g.choice(men, 20, replace=False)
b = g.choice(women, 20, replace=False)
res = ranksum(a, b)
t, pt = pooled_t(a, b)
print(f"20 men vs 20 women: W = {res['W']}, U = {res['U']}, E(W) = {res['EW']}, E(U) = {res['EU']}; ties {res['ties']}")
print(f"  Var(W) no ties {res['var0']:.3f}, tie-corrected {res['var']:.3f}; z (cc) = {res['z']:.4f}, p = {res['p']:.4f}; "
      f"exact conditional p = {res['pexact']:.4f}; U/(n1 n2) = {res['U'] / 400:.4f}; pooled t p = {pt:.4f}")
res0 = ranksum(a, b, cc=False)
print(f"  without continuity correction: z = {res0['z']:.4f}, p = {res0['p']:.4f}")
g = np.random.default_rng(1)
a = g.choice(old, 10, replace=False)
b = g.choice(young, 30, replace=False)
res = ranksum(a, b)
t, nu, pw = welch_t(a, b)
print(f"10 aged 60+ vs 30 aged 18-39: W = {res['W']}, U = {res['U']} of {300}, U/(n1 n2) = {res['U'] / 300:.4f}; "
      f"ties {res['ties']}; z = {res['z']:.4f}, p = {res['p']:.4f}; exact p = {res['pexact']:.4f}; Welch p = {pw:.4f}")
out['old10'] = a.tolist()
out['young30'] = b.tolist()
old10, young30 = a.copy(), b.copy()

print('\n=== Part 5a: equal medians, different shapes ===')
shift = np.median(men) - np.median(women)
w_sh = women + shift
print(f'women shifted by {shift:.3f} to the men\'s median {np.median(men):.3f}: medians {np.median(w_sh):.3f}; '
      f'means men {men.mean():.2f}, shifted women {w_sh.mean():.2f}; P(man > shifted woman) = {mw_prob(men, w_sh):.4f}')


def batch_ranksum(X, Y, cc=True):
    """Two-sided rank-sum rejections at 0.05 by the tie-corrected normal approximation, for
    (reps, n1) and (reps, n2) arrays."""
    n1, n2 = X.shape[1], Y.shape[1]
    N = n1 + n2
    Z = np.concatenate([X, Y], axis=1)
    R = sd.midranks_rows(Z)
    W = R[:, :n1].sum(axis=1)
    var = n1 * n2 * (N + 1) / 12 - n1 * n2 / (12 * N * (N - 1)) * tie_term(Z)
    dev = np.abs(W - n1 * (N + 1) / 2) - (0.5 if cc else 0.0)
    z = np.maximum(dev, 0) / np.sqrt(var)
    return z > 1.959963984540054


def tie_term(Z):
    """sum over tie groups of (t^3 - t), row by row. For each observation, t_obs is the size of
    its tie group; sum over observations of (t_obs^2 - 1) equals sum over groups of t^3 - t."""
    R = sd.midranks_rows(Z)
    # size of a tie group from midrank arithmetic: compare with ordinal positions
    S = np.sort(Z, axis=1)
    reps, n = Z.shape
    off = (np.arange(reps) * (Z.max() - Z.min() + 1.0))[:, None]
    flat = np.sort((S - Z.min() + off), axis=None)
    Y = Z - Z.min() + off
    t = np.searchsorted(flat, Y, 'right') - np.searchsorted(flat, Y, 'left')
    return (t ** 2 - 1).sum(axis=1)


# Welch critical values t_{nu, 0.975} by interpolation on a fine grid of df (as in two-sample-t-test.py)
_DF_GRID = np.concatenate([np.arange(2.0, 30.0, 0.02), np.arange(30.0, 200.0, 0.25), np.arange(200.0, 2001.0, 5.0)])
_CRIT = np.array([sd.t(0.975, v) for v in _DF_GRID])


def welch_batch(X, Y):
    n1, n2 = X.shape[1], Y.shape[1]
    v1, v2 = X.var(axis=1, ddof=1) / n1, Y.var(axis=1, ddof=1) / n2
    t = (X.mean(axis=1) - Y.mean(axis=1)) / np.sqrt(v1 + v2)
    nu = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    return np.abs(t) > np.interp(nu, _DF_GRID, _CRIT)


def pooled_batch(X, Y):
    n1, n2 = X.shape[1], Y.shape[1]
    sp2 = ((n1 - 1) * X.var(axis=1, ddof=1) + (n2 - 1) * Y.var(axis=1, ddof=1)) / (n1 + n2 - 2)
    t = (X.mean(axis=1) - Y.mean(axis=1)) / np.sqrt(sp2 * (1 / n1 + 1 / n2))
    return np.abs(t) > sd.t(0.975, n1 + n2 - 2)


def sim(drawx, drawy, n1, n2, seed0, tests=('rs', 'welch')):
    res = {k: [] for k in tests}
    reps = REPS
    for seed in SEEDS:
        g = np.random.default_rng(seed0 + seed)
        X, Y = drawx(g, (reps, n1)), drawy(g, (reps, n2))
        for k in tests:
            f = dict(rs=batch_ranksum, welch=welch_batch, pooled=pooled_batch)[k]
            res[k].append(f(X, Y).mean())
    return {k: sd.median_iqr(v) for k, v in res.items()}


eq_med = {}
for n in (50, 200, 800):
    rr = sim(lambda g, s: g.choice(men, s), lambda g, s: g.choice(w_sh, s), n, n, 11_000 + n,
             tests=('rs', 'welch'))
    eq_med[n] = {k: v[0] for k, v in rr.items()}
    print(f'  NHANES, {n} per group: reject rank-sum {rr["rs"][0]:.4f} ({rr["rs"][1]:.4f}-{rr["rs"][2]:.4f}); '
          f'Welch t {rr["welch"][0]:.4f}')
LN2 = math.log(2)
# exponential(1) - ln 2 (median 0) against standard normal (median 0): P(X > Y) = E[Phi(X)]
xs = np.linspace(-LN2, 40 - LN2, 800_001)
fx = np.exp(-(xs + LN2))
pxy = float(np.trapezoid(fx * sd._Phi(xs), xs))
print(f'exponential(1) - ln 2 vs N(0,1), both median 0: P(X > Y) = {pxy:.4f}; means {1 - LN2:.4f} and 0')
g = np.random.default_rng(5)
xe = g.exponential(1.0, 2_000_000) - LN2
ye = g.standard_normal(2_000_000)
print(f'  Monte Carlo P(X > Y) = {np.mean(xe > ye):.4f}')
exp_rates = {}
for n in (20, 50, 200):
    rr = sim(lambda g, s: g.exponential(1.0, s) - LN2, lambda g, s: g.standard_normal(s), n, n, 12_000 + n)
    exp_rates[n] = rr['rs'][0]
    print(f'  exponential vs normal, {n} per group: reject rank-sum {rr["rs"][0]:.4f}; Welch t {rr["welch"][0]:.4f}')

print('\n=== Part 5b: P(X > Y) = 1/2, unequal spreads (normal, SD 1 and 3, both mean 0) ===')
unequal = {}
for n1, n2 in ((25, 25), (10, 40), (40, 10)):
    rr = sim(lambda g, s: g.standard_normal(s), lambda g, s: 3 * g.standard_normal(s), n1, n2, 13_000 + n1,
             tests=('rs', 'welch', 'pooled'))
    unequal[f'{n1},{n2}'] = {k: v[0] for k, v in rr.items()}
    print(f'  n1 = {n1} (SD 1), n2 = {n2} (SD 3): Type I rank-sum {rr["rs"][0]:.4f} ({rr["rs"][1]:.4f}-{rr["rs"][2]:.4f}); '
          f'Welch {rr["welch"][0]:.4f}; pooled t {rr["pooled"][0]:.4f}')

print('\n=== Part 6: efficiency ===')
xs = np.linspace(-60, 60, 1_200_001)
hx = xs[1] - xs[0]
EPS, KAPPA = 0.1, 3.0
dens = {
    'normal': (lambda x: np.exp(-x * x / 2) / math.sqrt(2 * math.pi), 1.0),
    'logistic': (lambda x: np.exp(-np.abs(x)) / (1 + np.exp(-np.abs(x))) ** 2, math.pi ** 2 / 3),
    'Laplace': (lambda x: 0.5 * np.exp(-np.abs(x)), 2.0),
    't3': (lambda x: 2 / (math.pi * math.sqrt(3)) * (1 + x * x / 3) ** -2, 3.0),
    'contaminated': (lambda x: (1 - EPS) * np.exp(-x * x / 2) / math.sqrt(2 * math.pi)
                     + EPS * np.exp(-x * x / (2 * KAPPA ** 2)) / (KAPPA * math.sqrt(2 * math.pi)),
                     (1 - EPS) + EPS * KAPPA ** 2),
    'uniform': (lambda x: np.where(np.abs(x) <= 0.5, 1.0, 0.0), 1 / 12),
    'exponential': (lambda x: np.where(x >= 0, np.exp(-np.clip(x, 0, None)), 0.0), 1.0),
}
ares = {}
for name, (fp, var) in dens.items():
    f = fp(xs)
    a_ = 12 * var * ((f ** 2).sum() * hx) ** 2
    ares[name] = a_
    print(f'  {name:12s}: ARE rank-sum vs t = {a_:.4f}')
fmin = lambda x: np.where(np.abs(x) <= math.sqrt(5), 3 / (20 * math.sqrt(5)) * (5 - x * x), 0.0)  # noqa: E731
f = fmin(xs)
print(f'  Hodges-Lehmann minimum density (variance 1): ARE = {12 * 1.0 * ((f ** 2).sum() * hx) ** 2:.4f}; '
      f'108/125 = {108 / 125:.4f}; 3/pi = {3 / math.pi:.4f}')


def draw(name, g, size):
    if name == 'normal':
        return g.standard_normal(size)
    if name == 'logistic':
        return g.logistic(size=size) / math.sqrt(math.pi ** 2 / 3)
    if name == 'Laplace':
        return g.laplace(size=size) / math.sqrt(2.0)
    if name == 't3':
        return g.standard_t(3, size=size) / math.sqrt(3.0)
    if name == 'contaminated':
        z = g.standard_normal(size)
        c = g.random(size) < EPS
        return np.where(c, KAPPA * z, z) / math.sqrt((1 - EPS) + EPS * KAPPA ** 2)
    if name == 'uniform':
        return (g.random(size) - 0.5) * math.sqrt(12)
    if name == 'exponential':
        return g.exponential(1.0, size) - 1.0


NG = 20
lo, hi = 0.1, 2.0
for _ in range(60):
    mid = (lo + hi) / 2
    if sd.two_sample_t_power(mid, NG, NG, 0.05) < 0.8:
        lo = mid
    else:
        hi = mid
delta = (lo + hi) / 2
print(f'{NG} per group; shift delta/sigma = {delta:.4f} gives the pooled t power 0.80 under normality')
pu20 = sd.mann_whitney_null(NG, NG)
cum20 = np.cumsum(pu20)
uc20 = int(np.nonzero(2 * cum20 <= 0.05)[0][-1])
print(f'exact critical value: reject when min(U, n1 n2 - U) <= {uc20}; size {2 * cum20[uc20]:.4f}')
tc = sd.t(0.975, 2 * NG - 2)
pw = {}
for name in dens:
    row = []
    for sh in (0.0, delta):
        rt, rw = [], []
        for seed in SEEDS:
            g = np.random.default_rng(20_000 + 100 * list(dens).index(name) + seed + (50 if sh else 0))
            X = draw(name, g, (REPS, NG)) + sh
            Y = draw(name, g, (REPS, NG))
            Z = np.concatenate([X, Y], axis=1)
            R = np.argsort(np.argsort(Z, axis=1), axis=1) + 1
            U = R[:, :NG].sum(axis=1) - NG * (NG + 1) / 2
            rw.append(np.mean(np.minimum(U, NG * NG - U) <= uc20))
            sp2 = (X.var(axis=1, ddof=1) + Y.var(axis=1, ddof=1)) / 2
            t = (X.mean(axis=1) - Y.mean(axis=1)) / np.sqrt(sp2 * 2 / NG)
            rt.append(np.mean(np.abs(t) > tc))
        row.append((sd.median_iqr(rt), sd.median_iqr(rw)))
    pw[name] = [[r_[0][0], r_[1][0]] for r_ in row]
    (t0, w0), (t1, w1) = row
    print(f'  {name:12s}: size t {t0[0]:.4f}, rank-sum {w0[0]:.4f} | power t {t1[0]:.4f} ({t1[1]:.4f}-{t1[2]:.4f}), '
          f'rank-sum {w1[0]:.4f} ({w1[1]:.4f}-{w1[2]:.4f})')
out['power'] = pw
out['ares'] = ares

print('\n=== Part 7: one gross error ===')
a2 = old10.copy()
i = int(np.argmax(a2))
a2[i] = a2[i] * 10
print(f'largest older value {old10[i]:.3f} recorded as {a2[i]:.2f}')
for lab_, aa in (('as drawn', old10), ('with the error', a2)):
    res = ranksum(aa, young30)
    t, nu, pwv = welch_t(aa, young30)
    print(f'  {lab_}: mean older {aa.mean():.2f}, SD {aa.std(ddof=1):.2f}; Welch t = {t:.3f}, nu = {nu:.2f}, p = {pwv:.4f}; '
          f'rank-sum U = {res["U"]}, p = {res["p"]:.4f} (exact {res["pexact"]:.4f})')
out['eq_med'] = eq_med
out['unequal'] = unequal
sd.save(SLUG, out)
