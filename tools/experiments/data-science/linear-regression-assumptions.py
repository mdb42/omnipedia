"""Numbers for the Library article linear-regression-assumptions.

Part 1: diagnostics for the diabetes model of progression on BMI (Efron et al., 2004): residual
spread by thirds of the fitted values, skewness and excess kurtosis of the residuals, normal Q-Q
correlation, leverage, studentized residuals, classical versus heteroskedasticity-consistent
(HC3) standard error of the slope.
Part 2: Anscombe's (1973) quartet: leverage of the isolated point in set 4, the residual pattern
in set 2, the outlier in set 3 and the line without it.
Part 3: a seeded simulation (numpy default_rng(2026), 10,000 data sets per scenario, n = 30) of
how often the textbook 95% confidence interval for the slope covers the true slope when one
assumption fails, with the mean interval width, and HC3 intervals for comparison.
Writes data/linear-regression-assumptions.json for tools/figures/linear-regression-assumptions.py.

Run: python tools/experiments/data-science/linear-regression-assumptions.py
"""
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, anscombe_sets, save  # noqa: E402


def fit(x, y):
    """OLS with intercept: coefficients, fitted, residuals, leverage, classical and HC3 SE of slope."""
    A = np.column_stack([np.ones(len(y)), x])
    AtA_inv = np.linalg.inv(A.T @ A)
    b = AtA_inv @ A.T @ y
    f = A @ b
    e = y - f
    n, p = A.shape
    h = np.einsum('ij,jk,ik->i', A, AtA_inv, A)
    s2 = (e @ e) / (n - p)
    se = np.sqrt(np.diag(s2 * AtA_inv))
    w = e ** 2 / (1 - h) ** 2
    hc3 = np.sqrt(np.diag(AtA_inv @ (A.T * w) @ A @ AtA_inv))
    return b, f, e, h, se, hc3, s2


print('=== Part 1: diabetes, progression on BMI ===')
X, y, names = diabetes()
x = X[:, 2]
b, f, e, h, se, hc3, s2 = fit(x, y)
n = len(y)
print(f'line {b[0]:.2f} + {b[1]:.4f} BMI; RSE {np.sqrt(s2):.2f}')
order = np.argsort(f)
thirds = []
for part in np.array_split(order, 3):
    thirds.append((f[part].min(), f[part].max(), e[part].std(ddof=1)))
    print(f'  fitted {f[part].min():6.1f} to {f[part].max():6.1f}: residual SD {e[part].std(ddof=1):.1f}')
print(f'residual skewness {stats.skew(e):.3f}, excess kurtosis {stats.kurtosis(e):.3f}')
(osm, osr), (slope, icpt, rq) = stats.probplot(e, dist='norm')
print(f'normal Q-Q correlation {rq:.4f}')
print(f'smallest observed progression {y.min():.0f}; fitted values below 100: {(f < 100).sum()}')
low = f < 100
print(f'  among them, residuals below -50: {(e[low] < -50).sum()}, largest negative possible '
      f'is 25 - fitted, min over them {(25 - f[low]).min():.1f}')
print(f'leverage: mean {h.mean():.4f} (= 2/n = {2 / n:.4f}), max {h.max():.4f} at BMI {x[h.argmax()]}')
stud = e / np.sqrt(s2 * (1 - h))
print(f'studentized residuals beyond 3 in absolute value: {(np.abs(stud) > 3).sum()}; '
      f'beyond 2: {(np.abs(stud) > 2).sum()} (expected about {0.0455 * n:.0f} under normality)')
print(f'slope SE classical {se[1]:.4f}, HC3 {hc3[1]:.4f}')
lag1 = np.corrcoef(e[:-1], e[1:])[0, 1]
print(f'lag-1 correlation of residuals in file order {lag1:.3f}')
by = np.log(y)
bl, fl, el, *_ = fit(x, by)
lt = [el[p].std(ddof=1) for p in np.array_split(np.argsort(fl), 3)]
print(f'log(progression) on BMI: residual SD by thirds {lt[0]:.3f} {lt[1]:.3f} {lt[2]:.3f}; '
      f'skewness {stats.skew(el):.3f}')

diab = dict(fitted=f.tolist(), resid=e.tolist(), qq_theory=osm.tolist(), qq_sample=osr.tolist(),
            thirds=thirds, b=b.tolist(), stud=stud.tolist(), lev=h.tolist())

print('\n=== Part 2: Anscombe quartet ===')
sets = anscombe_sets()
q = []
for k, (ax, ay) in enumerate(sets, 1):
    bb, ff, ee, hh, *_ = fit(ax, ay)
    print(f'set {k}: residuals {np.round(ee, 2).tolist()}; max leverage {hh.max():.3f}')
    q.append(dict(x=ax.tolist(), y=ay.tolist(), b=bb.tolist(), fitted=ff.tolist(), resid=ee.tolist()))
ax, ay = sets[2]
keep = ay != 12.74
bb, *_ = fit(ax[keep], ay[keep])
print(f'set 3 without the point (13, 12.74): y = {bb[0]:.4f} + {bb[1]:.4f} x')
print(f'  slope with the point is {fit(*sets[2])[0][1] / bb[1] - 1:.1%} above the slope without it')
ax, ay = sets[1]
A2 = np.column_stack([np.ones(11), ax, ax ** 2])
c2 = np.linalg.lstsq(A2, ay, rcond=None)[0]
r2q = 1 - ((ay - A2 @ c2) ** 2).sum() / ((ay - ay.mean()) ** 2).sum()
print(f'set 2 quadratic: y = {c2[0]:.4f} + {c2[1]:.4f} x {c2[2]:+.5f} x^2, R2 {r2q:.5f}')

print('\n=== Part 3: coverage of the 95% slope interval, n = 30, 10,000 data sets each ===')
rng = np.random.default_rng(2026)
REPS, N, B0, B1 = 10_000, 30, 1.0, 2.0
tq = stats.t.ppf(0.975, N - 2)


def ar1(phi, size):
    z = rng.standard_normal(size)
    u = np.empty(size)
    u[0] = z[0] / np.sqrt(1 - phi ** 2)
    for t in range(1, size):
        u[t] = phi * u[t - 1] + z[t]
    return u * np.sqrt(1 - phi ** 2)  # unit marginal variance


scen = {
    'all assumptions hold': lambda xs: rng.standard_normal(N),
    'variance grows with x': lambda xs: rng.standard_normal(N) * 2 * xs,
    'errors correlated in time (AR(1), phi 0.8)': lambda xs: ar1(0.8, N),
    'heavy tails (t, 3 df)': lambda xs: rng.standard_t(3, N),
    'skewed (centred exponential)': lambda xs: rng.exponential(1.0, N) - 1.0,
}
sim = {}
for name, err in scen.items():
    cover = cover_hc = 0
    widths = []
    slopes = []
    for _ in range(REPS):
        xs = np.sort(rng.uniform(0, 1, N))  # sorted: time order for the AR(1) case
        ys = B0 + B1 * xs + err(xs)
        bb, ff, ee, hh, se_, hc_, _ = fit(xs, ys)
        cover += abs(bb[1] - B1) <= tq * se_[1]
        cover_hc += abs(bb[1] - B1) <= tq * hc_[1]
        widths.append(2 * tq * se_[1])
        slopes.append(bb[1])
    slopes = np.array(slopes)
    sim[name] = dict(cover=cover / REPS, cover_hc3=cover_hc / REPS, width=float(np.median(widths)),
                     slope_mean=float(slopes.mean()), slope_sd=float(slopes.std(ddof=1)),
                     mean_se=float(np.mean(widths) / (2 * tq)))
    print(f'{name:45s} coverage {cover / REPS:.3f}  HC3 {cover_hc / REPS:.3f}  '
          f'mean slope {slopes.mean():.3f}  true SD of slope {slopes.std(ddof=1):.3f}  '
          f'mean reported SE {np.mean(widths) / (2 * tq):.3f}')

# One example data set per violation for the gallery figure (separate seed)
rng = np.random.default_rng(7)
xs = np.sort(rng.uniform(0, 1, 60))
gallery = {
    'curved': (xs, 1 + 3 * xs ** 2 + 0.15 * rng.standard_normal(60)),
    'fan': (xs, 1 + 2 * xs + 1.2 * xs * rng.standard_normal(60)),
    'tracking': (xs, 1 + 2 * xs + 0.5 * np.concatenate([[0], np.cumsum(0.3 * rng.standard_normal(59))])
                 + 0.05 * rng.standard_normal(60)),
    'heavy': (xs, 1 + 2 * xs + 0.25 * rng.standard_t(2, 60)),
}
gal = {}
for k, (gx, gy) in gallery.items():
    bb, ff, ee, *_ = fit(gx, gy)
    gal[k] = dict(x=gx.tolist(), fitted=ff.tolist(), resid=ee.tolist())

save('linear-regression-assumptions', dict(diabetes=diab, quartet=q, sim=sim, gallery=gal))


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402
from math import fsum  # noqa: E402


def rhu(v, d):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# Problem 1: leverages in simple regression sum to 2; the isolated point of set 4 has leverage 1
sxx_d = ((x - x.mean()) ** 2).sum()
h_formula = 1 / n + (x - x.mean()) ** 2 / sxx_d
assert np.allclose(h_formula, h) and abs(fsum(h) - 2) < 1e-12
x4 = [Fraction(v) for v in anscombe_sets()[3][0].astype(int).tolist()]
m4 = sum(x4) / 11
s4 = sum((u - m4) ** 2 for u in x4)
h4 = [Fraction(1, 11) + (u - m4) ** 2 / s4 for u in x4]
assert m4 == 9 and s4 == 110 and h4[7] == 1 and all(v == Fraction(1, 10) for i, v in enumerate(h4) if i != 7)
assert sum(h4) == 2
print(f'P1: sum of leverages {fsum(h):.6f}; set 4: Sxx {s4}, leverage of x = 19 is {h4[7]}, of the others {h4[0]}')

# Problem 2: the HC3 standard error of the slope written out for one input
w = (x - x.mean()) / sxx_d
hc3_simple = np.sqrt(fsum(w ** 2 * e ** 2 / (1 - h) ** 2))
hc0_simple = np.sqrt(fsum(w ** 2 * e ** 2))
classical = np.sqrt(s2 / sxx_d)
print(f'P2: HC3 {hc3_simple:.4f} (matrix form {hc3[1]:.4f}), HC0 {hc0_simple:.4f}, classical {classical:.4f}')
assert abs(hc3_simple - hc3[1]) < 1e-10 and rhu(hc3_simple, 4) == 0.6181
assert rhu(hc0_simple, 4) == 0.6128 and rhu(classical, 4) == 0.6738
# the heteroscedastic variance formula puts more weight on residuals far from the mean BMI
far = np.abs(x - x.mean()) > x.std(ddof=1)
print(f'    patients more than 1 SD from mean BMI: {far.sum()}; their residual SD {e[far].std(ddof=1):.1f}, '
      f'others {e[~far].std(ddof=1):.1f}')
assert far.sum() == 143 and rhu(e[far].std(ddof=1), 1) == 59.3 and rhu(e[~far].std(ddof=1), 1) == 64.0

# Problem 3: why AR(1) errors make the reported standard error three times too small (exact)
N_, phi = 30, 0.8
xs_even = np.arange(1, N_ + 1) / (N_ + 1)
Sig = phi ** np.abs(np.subtract.outer(np.arange(N_), np.arange(N_)))
xc = xs_even - xs_even.mean()
sxx_e = (xc ** 2).sum()
we = xc / sxx_e
true_var = we @ Sig @ we
Ae = np.column_stack([np.ones(N_), xs_even])
He = Ae @ np.linalg.inv(Ae.T @ Ae) @ Ae.T
Es2 = np.trace((np.eye(N_) - He) @ Sig) / (N_ - 2)
print(f'P3: evenly spaced inputs, n = 30, phi = 0.8: true SD of slope {np.sqrt(true_var):.3f}; '
      f'SD if errors were independent {np.sqrt(1 / sxx_e):.3f}; variance ratio {true_var * sxx_e:.2f}; '
      f'E[s^2] {Es2:.3f}; typical reported SE {np.sqrt(Es2 / sxx_e):.3f}; ratio {np.sqrt(true_var) / np.sqrt(Es2 / sxx_e):.2f}')
assert rhu(np.sqrt(true_var), 3) == 1.512 and rhu(np.sqrt(1 / sxx_e), 3) == 0.654
assert rhu(true_var * sxx_e, 2) == 5.35 and rhu(Es2, 3) == 0.607 and rhu(np.sqrt(Es2 / sxx_e), 3) == 0.509
assert rhu(np.sqrt(true_var) / np.sqrt(Es2 / sxx_e), 2) == 2.97
sa = sim['errors correlated in time (AR(1), phi 0.8)']
assert rhu(sa['slope_sd'], 3) == 1.509 and rhu(sa['mean_se'], 3) == 0.497

# Opening of the simulation section: the answer stated first
assert rhu(sim['all assumptions hold']['cover'], 3) == 0.951 and rhu(sa['cover'], 3) == 0.497

# Open question: the lag-1 correlation of the residuals in file order against its null standard error
print(f'lag-1 correlation {lag1:.3f}; 1/sqrt(n) = {1 / np.sqrt(n):.4f}; ratio {lag1 * np.sqrt(n):.2f}')
assert rhu(lag1, 3) == 0.075 and rhu(1 / np.sqrt(n), 3) == 0.048 and rhu(lag1 * np.sqrt(n), 1) == 1.6

# Problem 3, continued: the same two quantities for larger evenly spaced samples
for N2 in (100, 300):
    xs2 = np.arange(1, N2 + 1) / (N2 + 1)
    Sg2 = phi ** np.abs(np.subtract.outer(np.arange(N2), np.arange(N2)))
    xc2 = xs2 - xs2.mean()
    sx2 = (xc2 ** 2).sum()
    w2 = xc2 / sx2
    A2_ = np.column_stack([np.ones(N2), xs2])
    H2 = A2_ @ np.linalg.inv(A2_.T @ A2_) @ A2_.T
    ratio_v = (w2 @ Sg2 @ w2) * sx2
    es2 = np.trace((np.eye(N2) - H2) @ Sg2) / (N2 - 2)
    print(f'    n = {N2}: variance ratio {ratio_v:.2f}, E[s^2] {es2:.3f}, '
          f'true SD / typical reported SE {np.sqrt(ratio_v / es2):.2f}')
    if N2 == 100:
        assert rhu(ratio_v, 2) == 7.81 and rhu(es2, 3) == 0.853 and rhu(np.sqrt(ratio_v / es2), 2) == 3.03
    else:
        assert rhu(ratio_v, 2) == 8.60 and rhu(es2, 3) == 0.948 and rhu(np.sqrt(ratio_v / es2), 2) == 3.01

# Review fixes: the set-3 outlier, the Monte Carlo error, and the limit of the AR(1) factor
ax3, ay3 = anscombe_sets()[2]
b_all3, *_ = fit(ax3, ay3)
b_wo3, *_ = fit(ax3[ay3 != 12.74], ay3[ay3 != 12.74])
print(f'set 3: slope with the point {b_all3[1]:.5f}, without {b_wo3[1]:.5f}, ratio {b_all3[1] / b_wo3[1]:.4f}')
assert rhu(b_all3[1], 4) == 0.4997 and rhu(100 * (b_all3[1] / b_wo3[1] - 1), 1) == 44.7
mc_se = np.sqrt(0.95 * 0.05 / REPS)
assert rhu(mc_se, 3) == 0.002
limit = (1 + phi) / (1 - phi)
assert abs(limit - 9) < 1e-12
for N3 in (30, 100, 300):
    Sg3 = phi ** np.abs(np.subtract.outer(np.arange(N3), np.arange(N3)))
    xs3 = np.arange(1, N3 + 1) / (N3 + 1)
    A3_ = np.column_stack([np.ones(N3), xs3])
    H3 = A3_ @ np.linalg.inv(A3_.T @ A3_) @ A3_.T
    assert Sg3.sum(axis=1).max() < 9 and np.linalg.eigvalsh(Sg3).max() <= Sg3.sum(axis=1).max() + 1e-9
    tr = np.trace(H3 @ Sg3)
    assert 0 <= tr <= 2 * 9 and abs(np.trace((np.eye(N3) - H3) @ Sg3) - (N3 - tr)) < 1e-9
print(f'AR(1) long-run variance (1 + phi)/(1 - phi) = {limit:.1f}; Monte Carlo SE of a 0.95 coverage {mc_se:.4f}')
