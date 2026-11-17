"""Numbers for the MTH 645 article sign-and-signed-rank-tests, and for the part of
asymptotic-relative-efficiency-of-rank-tests that was split out of it (the efficiencies of
Part 7 and that article's Problem 1).

Part 1: Student's sleep data, differences drug 2 - drug 1: signs, the exact sign test, the
  signed ranks (midranks for ties) and the exact signed-rank test; the paired t for comparison.
Part 2: drug 1 alone (extra hours of sleep against no drug): sign test, the full exact null
  distribution of W+ for n = 9 by enumerating all 2^9 sign patterns, the exact two-sided p, the
  normal approximation with and without continuity correction, and the one-sample t test.
  Walsh averages: W+ equals the number of positive Walsh averages.
Part 3: Wilcoxon's (1945) Table II recomputed, and his paired example (Darwin's maize, 15
  differences quoted by Wilcoxon from Fisher): signed-rank, sign test and t test.
Part 4: accuracy of the normal approximation to the signed-rank distribution (n = 10, 20, 30).
Part 5: NHANES 2017-2018 first and third systolic readings, the sample of 40 adults of
  paired-samples-t-test (seed 1): zeros and ties; sign test; signed-rank by the normal
  approximation with the zero and tie corrections, exact conditional distribution by
  dynamic programming, and Pratt's treatment of zeros.
Part 6: what each test tests: the NHANES population of differences (mean, median, P(D > 0),
  P(D < 0), P(D1 + D2 > 0)); rejection rates of the paired t, signed-rank and sign tests in
  samples from it (30 seeds x 10,000 samples, median and IQR).
Part 7: efficiency: asymptotic relative efficiencies 12 s^2 (int f^2)^2 (signed-rank vs t)
  and 4 s^2 f(0)^2 (sign vs t) by numerical integration, and simulated power at n = 20 for a
  shift giving the t test 80% power under normality, for normal, logistic, Laplace, t_3 and
  contaminated normal differences, plus Type I error at shift 0 (30 seeds x 10,000).
Writes data/sign-and-signed-rank-tests.json for the figure script.

Run: python tools/experiments/applied-statistics/sign-and-signed-rank-tests.py
"""
import math
import os
import sys
from itertools import product

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SLUG = 'sign-and-signed-rank-tests'
SEEDS = range(30)
REPS = 10_000
out = {}


def binom_cdf(k, n):
    return sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n


def sign_test(d):
    """Exact two-sided sign test, zeros dropped: 2 min(P(X <= k), P(X >= k)), capped at 1."""
    d = np.asarray(d, float)
    pos, neg = int((d > 0).sum()), int((d < 0).sum())
    n = pos + neg
    k = min(pos, neg)
    return pos, neg, n, min(1.0, 2 * binom_cdf(k, n))


def signed_rank(d, zero='wilcox'):
    """W+, W-, n used, ranks, signs. zero='wilcox' drops zeros before ranking; 'pratt' ranks
    them with the rest and then drops them."""
    d = np.asarray(d, float)
    if zero == 'wilcox':
        d = d[d != 0]
        r = sd.midranks(np.abs(d))
        keep = np.ones(len(d), bool)
    else:
        r = sd.midranks(np.abs(d))
        keep = d != 0
    wp = r[(d > 0) & keep].sum()
    wm = r[(d < 0) & keep].sum()
    return wp, wm, r[keep], np.sign(d[keep])


def exact_p(ranks, wp):
    v, p = sd.signrank_null(ranks)
    mean = ranks.sum() / 2
    dev = abs(wp - mean)
    return float(p[np.abs(v - mean) >= dev - 1e-9].sum())


def normal_p(ranks, wp, n_zero_pratt=0, cc=True):
    """Normal approximation for W+ given the (mid)ranks actually signed. Mean and variance
    are the exact conditional ones: E = sum(r)/2, Var = sum(r^2)/4 (which equals
    n(n+1)(2n+1)/24 - sum(t^3 - t)/48 when the ranks are 1..n with ties)."""
    m = ranks.sum() / 2
    v = (ranks ** 2).sum() / 4
    dev = abs(wp - m) - (0.5 if cc else 0.0)
    z = max(dev, 0) / math.sqrt(v)
    return m, v, z, 2 * (1 - sd.N01.cdf(z))


def t_one(d):
    d = np.asarray(d, float)
    n = len(d)
    t = d.mean() / (d.std(ddof=1) / math.sqrt(n))
    return t, 2 * (1 - sd.t_cdf(abs(t), n - 1))


print('=== Part 1: sleep data, differences drug 2 - drug 1 ===')
d = sd.sleep_differences()
print('differences:', d.tolist())
pos, neg, n, p = sign_test(d)
print(f'sign test: {pos} positive, {neg} negative, {int((d == 0).sum())} zero; n = {n}; '
      f'P(X >= {pos}) = {1 - binom_cdf(pos - 1, n):.6f} = 1/{2**n}; two-sided p = {p:.5f}')
wp, wm, r, s = signed_rank(d)
nz = d[d != 0]
order = np.argsort(np.abs(nz), kind='mergesort')
print('nonzero |d| sorted with midranks:', [(float(abs(nz[i])), float(r[i])) for i in order])
print(f'W+ = {wp}, W- = {wm}, n(n+1)/2 = {len(nz) * (len(nz) + 1) / 2}; exact two-sided p = {exact_p(r, wp):.5f}')
t, pt = t_one(d)
print(f'paired t = {t:.3f}, p = {pt:.4f}')
out['sleep_d'] = d.tolist()

print('\n=== Part 2: drug 1 alone ===')
x1 = np.array([a for _, a, _ in sd.SLEEP])
print('drug 1:', x1.tolist(), 'mean', x1.mean(), 'median', np.median(x1))
pos, neg, n, p = sign_test(x1)
print(f'sign test: {pos} +, {neg} -, 1 zero; n = {n}; P(X >= {pos}) = {1 - binom_cdf(pos - 1, n):.4f}; '
      f'two-sided p = {p:.4f}')
wp, wm, r, s = signed_rank(x1)
nz = x1[x1 != 0]
order = np.argsort(np.abs(nz))
print('|x| sorted, rank, sign:', [(float(abs(nz[i])), float(r[i]), int(np.sign(nz[i]))) for i in order])
print(f'W+ = {wp}, W- = {wm}')
# enumeration of all 2^9 sign patterns
ranks9 = np.arange(1, 10)
counts = {}
for signs in product((0, 1), repeat=9):
    w = int(np.dot(signs, ranks9))
    counts[w] = counts.get(w, 0) + 1
tot = 2 ** 9
print('number of patterns giving W+ = w, w = 0..45:', [counts[w] for w in range(46)])
lower = sum(counts[w] for w in range(0, int(wm) + 1))
upper = sum(counts[w] for w in range(int(wp), 46))
print(f'P(W+ <= {int(wm)}) = {lower}/{tot} = {lower / tot:.4f}; P(W+ >= {int(wp)}) = {upper}/{tot} = '
      f'{upper / tot:.4f}; two-sided p = {(lower + upper) / tot:.4f}')
v, pr = sd.signrank_null(ranks9)
print('DP agrees with enumeration:', np.allclose(pr * tot, [counts[w] for w in range(46)]))
cum = np.cumsum(pr)
for w in range(0, 12):
    print(f'  P(W+ <= {w}) = {cum[w]:.4f} (two-sided {2 * cum[w]:.4f})')
m, var, z, pz = normal_p(r, wp, cc=True)
_, _, z0, pz0 = normal_p(r, wp, cc=False)
print(f'normal approx: E = {m}, Var = {var} (formula n(n+1)(2n+1)/24 = {9 * 10 * 19 / 24}), SD = '
      f'{math.sqrt(var):.4f}; z (cc) = {z:.4f}, p = {pz:.4f}; z (no cc) = {z0:.4f}, p = {pz0:.4f}')
t, pt = t_one(x1)
print(f'one-sample t on drug 1: mean {x1.mean():.3f}, s {x1.std(ddof=1):.4f}, t = {t:.3f}, p = {pt:.4f}')
walsh = [(nz[i] + nz[j]) / 2 for i in range(len(nz)) for j in range(i, len(nz))]
print(f'Walsh averages of the 9 nonzero values: {len(walsh)}, positive {sum(w > 0 for w in walsh)} '
      f'(= W+ {wp}), median {np.median(walsh):.3f}')
out['null9'] = dict(w=list(range(46)), count=[counts[w] for w in range(46)], wp=wp, wm=wm)

print('\n=== Part 3: Wilcoxon (1945) Table II and his maize example ===')
TABLE2 = [(7, 0, .016), (7, 2, .047), (8, 0, .0078), (8, 2, .024), (8, 4, .055), (9, 2, .0092), (9, 3, .019),
          (9, 6, .054), (10, 3, .0098), (10, 5, .019), (10, 8, .049), (11, 5, .0093), (11, 7, .018),
          (11, 11, .053), (12, 7, .0093), (12, 10, .021), (12, 14, .054), (13, 10, .0105), (13, 13, .021),
          (13, 17, .050), (14, 13, .0107), (14, 16, .021), (14, 21, .054), (15, 16, .0103), (15, 19, .019),
          (15, 25, .054), (16, 19, .0094), (16, 23, .020), (16, 29, .053)]
worst = 0
for nn, T, ref in TABLE2:
    v, pr = sd.signrank_null(np.arange(1, nn + 1))
    val = 2 * pr[v <= T].sum()
    worst = max(worst, abs(val - ref))
    print(f'  n = {nn:2d}, T = {T:2d}: Wilcoxon {ref:.4f}, recomputed 2 P(W <= T) = {val:.4f}')
print(f'largest difference from Wilcoxon\'s Table II: {worst:.4f}')
maize = np.array([6, 8, 14, 16, 23, 24, 28, 29, 41, -48, 49, 56, 60, -67, 75], float)
wp, wm, r, s = signed_rank(maize)
print(f'maize (eighths of an inch): W- = {wm}, W+ = {wp}; exact two-sided p = {exact_p(r, wp):.4f}')
v, pr = sd.signrank_null(np.arange(1, 16))
print(f'  2 P(W <= 24) = {2 * pr[v <= 24].sum():.4f}; one-sided {pr[v <= 24].sum():.4f}')
print(f'  sign test: {sign_test(maize)}')
t, pt = t_one(maize)
print(f'  t = {t:.3f}, p = {pt:.4f}; mean {maize.mean():.3f}, s {maize.std(ddof=1):.3f}')
m, var, z, pz = normal_p(r, wp)
print(f'  normal approx (cc): z = {z:.3f}, p = {pz:.4f}')

print('\n=== Part 4: accuracy of the normal approximation (no ties) ===')
for nn in (10, 20, 30):
    v, pr = sd.signrank_null(np.arange(1, nn + 1))
    mu, sg = nn * (nn + 1) / 4, math.sqrt(nn * (nn + 1) * (2 * nn + 1) / 24)
    cum = np.cumsum(pr)
    # largest w with exact two-sided p <= 0.05
    wcrit = int(v[np.nonzero(2 * cum <= 0.05)[0][-1]])
    ex = 2 * cum[wcrit]
    za = (mu - wcrit - 0.5) / sg
    zb = (mu - wcrit) / sg
    print(f'  n = {nn}: mean {mu}, SD {sg:.3f}; critical W = {wcrit}; exact 2P = {ex:.4f}, normal with cc '
          f'{2 * (1 - sd.N01.cdf(za)):.4f}, without cc {2 * (1 - sd.N01.cdf(zb)):.4f}')

print('\n=== Part 5: NHANES readings 1 and 3, the sample of 40 (seed 1 as in paired-samples-t-test) ===')
A = sd.nhanes_adults()
P = A.dropna(subset=['sbp1', 'sbp3'])
r1, r3 = P.sbp1.to_numpy(), P.sbp3.to_numpy()
dd = r1 - r3
N = len(dd)
rng = np.random.default_rng(1)
idx = rng.choice(N, 40, replace=False)
ds = r1[idx] - r3[idx]
vals, cnts = np.unique(ds, return_counts=True)
print('differences and counts:', dict(zip(vals.tolist(), cnts.tolist())))
print(f'mean {ds.mean():.3f}, median {np.median(ds)}')
pos, neg, n, p = sign_test(ds)
print(f'sign test: {pos} +, {neg} -, {40 - n} zero; n = {n}; exact two-sided p = {p:.4f}')
zs = (abs(pos - n / 2) - 0.5) / math.sqrt(n / 4)
print(f'  normal approx with cc: z = {zs:.4f}, p = {2 * (1 - sd.N01.cdf(zs)):.4f}')
wp, wm, r, s = signed_rank(ds, 'wilcox')
nn = len(r)
ties = sd.tie_sizes(np.abs(ds[ds != 0]))
absv = np.abs(ds[ds != 0])
tab = sorted({(float(a), float(rr)) for a, rr in zip(absv, r)})
print('|d| with midranks (zeros dropped):', tab, 'tie sizes', ties.tolist())
print(f'W+ = {wp}, W- = {wm}, sum = {wp + wm} = n(n+1)/2 = {nn * (nn + 1) / 2}')
base = nn * (nn + 1) * (2 * nn + 1) / 24
corr = (ties ** 3 - ties).sum() / 48
m, var, z, pz = normal_p(r, wp)
_, _, z0, pz0 = normal_p(r, wp, cc=False)
print(f'E(W+) = {nn * (nn + 1) / 4}; Var no ties = {base:.2f}; tie correction sum(t^3-t)/48 = {corr:.3f}; '
      f'Var = {base - corr:.3f} (direct sum r^2/4 = {var:.3f}); SD = {math.sqrt(var):.3f}')
print(f'z (cc) = {z:.4f}, p = {pz:.4f}; no cc z = {z0:.4f}, p = {pz0:.4f}')
zu = (abs(wp - nn * (nn + 1) / 4) - 0.5) / math.sqrt(base)
print(f'ignoring the tie correction: z = {zu:.4f}, p = {2 * (1 - sd.N01.cdf(zu)):.4f}')
print(f'exact conditional p (DP over the midranks) = {exact_p(r, wp):.4f}')
wpp, wmp, rp, sp = signed_rank(ds, 'pratt')
v, pr = sd.signrank_null(rp)
mp_, vp_ = rp.sum() / 2, (rp ** 2).sum() / 4
zp = (abs(wpp - mp_) - 0.5) / math.sqrt(vp_)
print(f'Pratt: zeros ranked then dropped; W+ = {wpp}, W- = {wmp}; E = {mp_}, Var = {vp_:.2f}; '
      f'z = {zp:.4f}, p = {2 * (1 - sd.N01.cdf(zp)):.4f}; exact conditional p = {exact_p(rp, wpp):.4f}')
t, pt = t_one(ds)
print(f'paired t: t = {t:.3f}, p = {pt:.4f}')
out['sample40'] = ds.tolist()

print('\n=== Part 6: the population of differences, and what each test tests ===')
print(f'N = {N}; mean {dd.mean():.3f}; median {np.median(dd)}; P(D>0) = {np.mean(dd > 0):.4f}, '
      f'P(D=0) = {np.mean(dd == 0):.4f}, P(D<0) = {np.mean(dd < 0):.4f}; '
      f'P(D>0 | D != 0) = {np.mean(dd > 0) / np.mean(dd != 0):.4f}')
vals, cnts = np.unique(dd, return_counts=True)
pv = cnts / N
# P(D1 + D2 > 0) and P(D1 + D2 = 0) for two independent draws
S = vals[:, None] + vals[None, :]
PP = pv[:, None] * pv[None, :]
print(f'P(D1 + D2 > 0) = {PP[S > 0].sum():.4f}, = 0: {PP[S == 0].sum():.4f}, < 0: {PP[S < 0].sum():.4f}')
skew = np.mean((dd - dd.mean()) ** 3) / dd.std() ** 3
print(f'skewness of D: {skew:.3f}')
out['pop_d'] = dict(vals=vals.tolist(), p=pv.tolist())


def batch_tests(D):
    """For a (reps, n) array of differences: rejection indicators at alpha = 0.05 (two-sided)
    for the paired t, the signed-rank test (zeros dropped, normal approximation with tie
    correction and continuity correction) and the sign test (zeros dropped, exact binomial)."""
    reps, n = D.shape
    t = D.mean(axis=1) / (D.std(axis=1, ddof=1) / math.sqrt(n))
    with np.errstate(invalid='ignore', divide='ignore'):
        rt = np.abs(t) > sd.t(0.975, n - 1)
    rt &= np.isfinite(t)
    # signed rank: rank |D| among nonzero values only; zeros get rank 0 by giving them -inf
    absd = np.abs(D)
    nz = D != 0
    key = np.where(nz, absd, -1.0)          # zeros sort first; remove their count afterwards
    R = sd.midranks_rows(key)
    nzero = (~nz).sum(axis=1)
    R = R - nzero[:, None]                   # ranks among the nonzero values
    R = np.where(nz, R, 0.0)
    wp = np.where(D > 0, R, 0.0).sum(axis=1)
    m = (R.sum(axis=1)) / 2
    v = (R ** 2).sum(axis=1) / 4
    with np.errstate(invalid='ignore', divide='ignore'):
        zz = np.maximum(np.abs(wp - m) - 0.5, 0) / np.sqrt(v)
    rw = (zz > 1.959963984540054) & (v > 0)
    pos = (D > 0).sum(axis=1)
    nn = nz.sum(axis=1)
    k = np.minimum(pos, nn - pos)
    # exact binomial two-sided p via a lookup table of cdfs
    rs = np.zeros(reps, bool)
    for nval in np.unique(nn):
        if nval == 0:
            continue
        cdf = np.cumsum([math.comb(int(nval), i) for i in range(int(nval) + 1)]) / 2 ** int(nval)
        sel = nn == nval
        rs[sel] = np.minimum(1, 2 * cdf[k[sel]]) <= 0.05
    return rt, rw, rs


def sim_pop(pop, k, seed0):
    res = [[], [], []]
    for seed in SEEDS:
        g = np.random.default_rng(seed0 + seed)
        D = pop[g.integers(0, len(pop), (REPS, k))]
        for j, rr in enumerate(batch_tests(D)):
            res[j].append(sd.share(rr))
    return [sd.median_iqr(x) for x in res]


rates = {}
for k in (25, 50, 100, 200, 400):
    (a, a1, a3), (b, b1, b3), (c, c1, c3) = sim_pop(dd, k, 7000 + k)
    rates[k] = (a, b, c)
    print(f'n = {k:3d}: reject t {a:.4f} ({a1:.4f}-{a3:.4f}); signed-rank {b:.4f} ({b1:.4f}-{b3:.4f}); '
          f'sign {c:.4f} ({c1:.4f}-{c3:.4f})')
out['nhanes_rates'] = {str(k): v for k, v in rates.items()}

print('\n=== Part 7: efficiency ===')
xs = np.linspace(-60, 60, 1_200_001)
hx = xs[1] - xs[0]


def are(fpdf, var):
    f = fpdf(xs)
    i2 = (f ** 2).sum() * hx
    return 12 * var * i2 ** 2, 4 * var * fpdf(np.array([0.0]))[0] ** 2


EPS, KAPPA = 0.1, 3.0
dists = {
    'normal': (lambda x: np.exp(-x * x / 2) / math.sqrt(2 * math.pi), 1.0),
    'logistic': (lambda x: np.exp(-np.abs(x)) / (1 + np.exp(-np.abs(x))) ** 2, math.pi ** 2 / 3),
    'Laplace': (lambda x: 0.5 * np.exp(-np.abs(x)), 2.0),
    't3': (lambda x: np.exp(math.lgamma(2) - math.lgamma(1.5)) / math.sqrt(3 * math.pi)
           * (1 + x * x / 3) ** -2, 3.0),
    'contaminated': (lambda x: (1 - EPS) * np.exp(-x * x / 2) / math.sqrt(2 * math.pi)
                     + EPS * np.exp(-x * x / (2 * KAPPA ** 2)) / (KAPPA * math.sqrt(2 * math.pi)),
                     (1 - EPS) + EPS * KAPPA ** 2),
}
ares = {}
for name, (fp, var) in dists.items():
    a_sr, a_s = are(fp, var)
    ares[name] = (a_sr, a_s)
    print(f'{name:12s}: ARE signed-rank vs t = {a_sr:.4f}; sign vs t = {a_s:.4f}')
print(f'3/pi = {3 / math.pi:.4f}; 2/pi = {2 / math.pi:.4f}')


def draw(name, g, size):
    if name == 'normal':
        x = g.standard_normal(size)
    elif name == 'logistic':
        x = g.logistic(size=size) / math.sqrt(math.pi ** 2 / 3)
    elif name == 'Laplace':
        x = g.laplace(size=size) / math.sqrt(2.0)
    elif name == 't3':
        x = g.standard_t(3, size=size) / math.sqrt(3.0)
    else:
        z = g.standard_normal(size)
        c = g.random(size) < EPS
        x = np.where(c, KAPPA * z, z) / math.sqrt((1 - EPS) + EPS * KAPPA ** 2)
    return x


NP = 20
# shift for 80% power of the two-sided t test at n = 20 under normality
lo, hi = 0.1, 2.0
for _ in range(60):
    mid = (lo + hi) / 2
    if sd.t_test_power(mid, NP, 0.05) < 0.8:
        lo = mid
    else:
        hi = mid
delta = (lo + hi) / 2
print(f'n = {NP}; shift delta/sigma = {delta:.4f} gives the t test power 0.80 under normality')
# exact critical values for n = 20 (no ties): signed-rank and sign
v, pr = sd.signrank_null(np.arange(1, NP + 1))
cum = np.cumsum(pr)
wcrit = v[np.nonzero(2 * cum <= 0.05)[0][-1]]
size_sr = 2 * cum[int(wcrit)]
kcrit = max(k for k in range(NP) if 2 * binom_cdf(k, NP) <= 0.05)
size_s = 2 * binom_cdf(kcrit, NP)
print(f'exact critical values: signed-rank min(W+, W-) <= {wcrit} (size {size_sr:.4f}); '
      f'sign min(pos, neg) <= {kcrit} (size {size_s:.4f})')
tc = sd.t(0.975, NP - 1)
power_tab = {}
for name in dists:
    row = []
    for shift in (0.0, delta):
        rs = [[], [], []]
        for seed in SEEDS:
            g = np.random.default_rng(90_000 + 100 * list(dists).index(name) + seed + (50 if shift else 0))
            X = draw(name, g, (REPS, NP)) + shift
            t = X.mean(axis=1) / (X.std(axis=1, ddof=1) / math.sqrt(NP))
            R = np.argsort(np.argsort(np.abs(X), axis=1), axis=1) + 1
            wp = np.where(X > 0, R, 0).sum(axis=1)
            wmin = np.minimum(wp, NP * (NP + 1) / 2 - wp)
            pos = (X > 0).sum(axis=1)
            rs[0].append(sd.share(np.abs(t) > tc))
            rs[1].append(sd.share(wmin <= wcrit))
            rs[2].append(sd.share(np.minimum(pos, NP - pos) <= kcrit))
        row.append([sd.median_iqr(x) for x in rs])
    power_tab[name] = row
    (t0, s0, g0), (t1, s1, g1) = row
    print(f'{name:12s}: size t {t0[0]:.4f}, SR {s0[0]:.4f}, sign {g0[0]:.4f} | power t {t1[0]:.4f} '
          f'({t1[1]:.4f}-{t1[2]:.4f}), SR {s1[0]:.4f} ({s1[1]:.4f}-{s1[2]:.4f}), sign {g1[0]:.4f} '
          f'({g1[1]:.4f}-{g1[2]:.4f})')
out['power'] = {k: [[x[0] for x in r] for r in v] for k, v in power_tab.items()}
out['ares'] = ares
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
from fractions import Fraction  # noqa: E402


def enum_wplus(ranks):
    """W+ for every one of the 2^n sign patterns of the given (mid)ranks."""
    return np.array([sum(rk for rk, k in zip(ranks, pat) if k) for pat in product((0, 1), repeat=len(ranks))])


# the sign is independent of the size under symmetry: a discrete symmetric distribution, exactly
sym = {-3: Fraction(1, 10), -1: Fraction(3, 10), 0: Fraction(1, 5), 1: Fraction(3, 10), 3: Fraction(1, 10)}
assert sum(sym.values()) == 1
for a in (1, 3):
    p_size = sym[a] + sym[-a]
    assert sym[a] / p_size == Fraction(1, 2)          # P(D > 0 | |D| = a) = 1/2 for every nonzero size
print('symmetric D: P(D > 0 | |D| = a) = 1/2 for each nonzero size a')

# flipping every sign maps W+ to n(n+1)/2 - W+, so the null distribution is symmetric about n(n+1)/4
cnt9 = [counts[w] for w in range(46)]
assert cnt9 == cnt9[::-1] and sum(cnt9) == 512
assert sum(cnt9[:15]) == 92 and sum(cnt9[31:]) == 92

# the variance of the integers 1..t is (t^2 - 1)/12, so midranks cut the sum of squares by (t^3 - t)/12
for tt in range(1, 40):
    ints = range(1, tt + 1)
    var_t = Fraction(sum(i * i for i in ints), tt) - Fraction(tt + 1, 2) ** 2
    assert var_t == Fraction(tt * tt - 1, 12)
    mid = Fraction(tt + 1, 2)
    assert sum(i * i for i in ints) - tt * mid ** 2 == Fraction(tt ** 3 - tt, 12)
print('variance of 1..t = (t^2 - 1)/12 and the reduction (t^3 - t)/12: checked for t = 1..39')

# Lyapunov's ratio for W+: sum E|X_i|^3 / s^3 <= 2 sqrt(n)/(n + 1), with or without ties
g_rp = np.random.default_rng(2026)
for nn_ in (9, 20, 100, 1000):
    for tied in (False, True):
        raw = g_rp.integers(1, max(3, nn_ // 3), nn_) if tied else np.arange(1, nn_ + 1)
        rk = sd.midranks(np.asarray(raw, float))
        s2 = (rk ** 2).sum() / 4
        ratio = ((rk / 2) ** 3).sum() / s2 ** 1.5
        bound = 2 * math.sqrt(nn_) / (nn_ + 1)
        assert ratio <= bound + 1e-12
        assert s2 >= nn_ * (nn_ + 1) ** 2 / 16 - 1e-9
    print(f'  n = {nn_:4d}: Lyapunov ratio (no ties) {((np.arange(1, nn_ + 1) / 2) ** 3).sum() / ((np.arange(1, nn_ + 1) ** 2).sum() / 4) ** 1.5:.4f} <= bound {bound:.4f}')

# W+ = number of positive Walsh averages (no ties, no zeros): random continuous samples
for _ in range(300):
    nn_ = int(g_rp.integers(2, 15))
    dv = g_rp.standard_normal(nn_) + 0.3
    rk = sd.midranks(np.abs(dv))
    wplus = rk[dv > 0].sum()
    walsh_pos = sum(dv[i] + dv[j] > 0 for i in range(nn_) for j in range(i, nn_))
    assert wplus == walsh_pos
print('W+ = number of positive Walsh averages: 300 random samples')

# normal density: int f^2 = 1/(2 sigma sqrt(pi)), f(0) = 1/(sigma sqrt(2 pi)); the two efficiencies
for sg_ in (1.0, 2.5):
    fn = lambda x, s=sg_: np.exp(-x * x / (2 * s * s)) / (s * math.sqrt(2 * math.pi))  # noqa: E731
    i2 = (fn(xs) ** 2).sum() * hx
    assert abs(i2 - 1 / (2 * sg_ * math.sqrt(math.pi))) < 1e-9
    a_sr, a_s = are(fn, sg_ ** 2)
    assert abs(a_sr - 3 / math.pi) < 1e-8 and abs(a_s - 2 / math.pi) < 1e-8
assert round(ares['normal'][0], 3) == 0.955 and round(ares['normal'][1], 3) == 0.637
assert round(1 / ares['normal'][0], 2) == 1.05 and round(1 / ares['normal'][1], 2) == 1.57

# the small-sample table: every comparison with the t test goes the way the efficiency says;
# the comparison between the two rank tests under the Laplace shape does not
for name in dists:
    pw_t, pw_sr, pw_s = (power_tab[name][1][j][0] for j in range(3))
    a_sr, a_s = ares[name]
    assert (pw_sr > pw_t) == (a_sr > 1)
    if abs(a_s - 1) > 0.01:
        assert (pw_s > pw_t) == (a_s > 1)
assert ares['Laplace'][1] > ares['Laplace'][0] and power_tab['Laplace'][1][2][0] < power_tab['Laplace'][1][1][0]
assert round(power_tab['Laplace'][1][1][0], 3) == 0.855 and round(power_tab['Laplace'][1][2][0], 3) == 0.817
assert round(size_sr, 4) == 0.0484 and round(size_s, 4) == 0.0414

# how much of that gap is the sign test's lower level: its exact power for the Laplace shape at n = 20,
# at its own level and randomized up to the signed-rank test's level
p_pos = 1 - 0.5 * math.exp(-delta * math.sqrt(2))       # P(D > 0) for a unit-variance Laplace shifted by delta
pm_alt = np.array([math.comb(NP, i) * p_pos ** i * (1 - p_pos) ** (NP - i) for i in range(NP + 1)])
pm_null = np.array([math.comb(NP, i) for i in range(NP + 1)]) / 2 ** NP
core = np.zeros(NP + 1, bool)
core[:kcrit + 1] = True
core[NP - kcrit:] = True
edge = np.zeros(NP + 1, bool)
edge[kcrit + 1] = edge[NP - kcrit - 1] = True
assert abs(pm_null[core].sum() - size_s) < 1e-12
gamma = (size_sr - size_s) / pm_null[edge].sum()        # probability of rejecting at the next pair of counts
pow_sign_exact = float(pm_alt[core].sum())
pow_sign_rand = pow_sign_exact + gamma * float(pm_alt[edge].sum())
print(f'Laplace, n = {NP}, shift {delta:.4f}: P(D > 0) = {p_pos:.4f}; sign test exact power {pow_sign_exact:.4f} at level '
      f'{size_s:.4f}; randomized to level {size_sr:.4f} (gamma = {gamma:.4f}): {pow_sign_rand:.4f}; '
      f'simulated signed-rank {power_tab["Laplace"][1][1][0]:.4f}, sign {power_tab["Laplace"][1][2][0]:.4f}')
print(f'   to five places: {p_pos:.5f}, {pow_sign_exact:.5f}, {pow_sign_rand:.5f}')
assert 0 < gamma < 1 and round(p_pos, 4) == 0.8035
assert 0.815 <= pow_sign_exact < 0.816 and 0.825 <= pow_sign_rand < 0.826
assert abs(pow_sign_exact - power_tab['Laplace'][1][2][0]) < 0.005 and pow_sign_rand < power_tab['Laplace'][1][1][0] - 0.02

print('\n-- Worked problems')
# Problems 1 to 3 are Problems 1 to 3 of sign-and-signed-rank-tests. The fourth block is Problem 1
# of asymptotic-relative-efficiency-of-rank-tests (it was Problem 4 here before the split).
# sign-and-signed-rank-tests, Problem 1: drug 2 alone against no drug
x2 = np.array([b for _, _, b in sd.SLEEP])
assert x2.tolist() == [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
pos2, neg2, n2_, p_sign2 = sign_test(x2)
assert (pos2, neg2, n2_) == (9, 1, 10)
assert abs(p_sign2 - 22 / 1024) < 1e-12
wp2, wm2, r2, s2_ = signed_rank(x2)
assert sorted(r2.tolist()) == [1.5, 1.5, 3, 4, 5, 6, 7, 8, 9, 10] and (wp2, wm2) == (53.5, 1.5)
all_w = enum_wplus(sorted(r2.tolist()))
n_low = int((all_w <= 1.5).sum())
n_high = int((all_w >= 53.5).sum())
assert n_low == 3 and n_high == 3
p_exact2 = (n_low + n_high) / 1024
assert abs(p_exact2 - exact_p(r2, wp2)) < 1e-12
m2, v2, z2, pz2 = normal_p(r2, wp2)
assert m2 == 27.5 and abs(v2 - (10 * 11 * 21 / 24 - (2 ** 3 - 2) / 48)) < 1e-12 and abs(v2 - 96.125) < 1e-12
t2, pt2 = t_one(x2)
print(f'P1 drug 2 alone: sign 9 of 10, p = 22/1024 = {p_sign2:.4f}; W- = {wm2}, W+ = {wp2}; exact p = 6/1024 = '
      f'{p_exact2:.5f}; normal: E {m2}, Var {v2}, SD {math.sqrt(v2):.4f}, z = {z2:.3f}, p = {pz2:.4f}; '
      f't: mean {x2.mean():.2f}, s {x2.std(ddof=1):.4f}, t = {t2:.3f}, p = {pt2:.4f}')
assert round(p_sign2, 4) == 0.0215 and round(p_exact2, 4) == 0.0059
assert round(math.sqrt(v2), 3) == 9.804 and round(z2, 3) == 2.601 and round(pz2, 4) == 0.0093
assert round(float(x2.mean()), 2) == 2.33 and round(float(x2.std(ddof=1)), 3) == 2.002
assert round(t2, 3) == 3.680 and round(pt2, 4) == 0.0051

# sign-and-signed-rank-tests, Problem 2: the smallest two-sided p-value of either test with n nonzero differences is 2/2^n
p_min = {}
for nn_ in range(1, 13):
    w_all = enum_wplus(range(1, nn_ + 1))
    top = nn_ * (nn_ + 1) // 2
    assert (w_all == 0).sum() == 1 and (w_all == top).sum() == 1
    p_min[nn_] = ((w_all == 0).sum() + (w_all == top).sum()) / len(w_all)     # smallest two-sided p, by enumeration
    assert abs(p_min[nn_] - 2 * binom_cdf(0, nn_)) < 1e-15 or nn_ == 1         # the sign test's smallest p is the same
assert min(nn_ for nn_ in p_min if p_min[nn_] <= 0.05) == 6 and min(nn_ for nn_ in p_min if p_min[nn_] <= 0.01) == 8
assert [sd.half_up(Fraction(p_min[nn_]), 4) for nn_ in (5, 6, 7, 8)] == ['0.0625', '0.0313', '0.0156', '0.0078']   # 1/32 is half-way: half-up
print('P2 smallest p = 2/2^n: n >= 6 for 0.05 (0.03125), n >= 8 for 0.01 (0.0078)')

# sign-and-signed-rank-tests, Problem 3: sizes 2, 2, 5 -> midranks 1.5, 1.5, 3; the eight sign patterns
rk3 = sd.midranks(np.array([2.0, 2.0, 5.0]))
assert rk3.tolist() == [1.5, 1.5, 3.0]
w3 = sorted(enum_wplus(rk3.tolist()).tolist())
assert w3 == [0, 1.5, 1.5, 3.0, 3.0, 4.5, 4.5, 6.0]
mean3 = sum(w3) / 8
var3 = sum((w - mean3) ** 2 for w in w3) / 8
assert mean3 == 3.0 == 3 * 4 / 4
assert var3 == 3.375 == (rk3 ** 2).sum() / 4 == 3 * 4 * 7 / 24 - (2 ** 3 - 2) / 48
untied3 = enum_wplus([1, 2, 3])
assert untied3.var() == 3.5 and untied3.var() - var3 == 0.125       # the variance without ties, and the tie reduction
print(f'P3 midranks 1.5, 1.5, 3: W+ values {w3}; mean {mean3}, variance {var3} = 3.5 - 0.125')

# asymptotic-relative-efficiency-of-rank-tests, Problem 1: Laplace and uniform efficiencies in
# closed form against numerical integration
a_sr, a_s = are(lambda x: 0.5 * np.exp(-np.abs(x)), 2.0)
assert abs(a_sr - 1.5) < 1e-6 and abs(a_s - 2.0) < 1e-9
half = 1.0
a_sr_u, a_s_u = are(lambda x: np.where(np.abs(x) <= half, 1 / (2 * half), 0.0), half ** 2 / 3)
assert abs(a_sr_u - 1.0) < 1e-3 and abs(a_s_u - 1 / 3) < 1e-9
print(f'ARE article P1, Laplace: signed-rank {a_sr:.4f}, sign {a_s:.4f}; uniform: signed-rank {a_sr_u:.4f}, sign {a_s_u:.4f}')
print('reference pass checks passed')
