"""Numbers for /library/numpy.

Data: the NHANES 2017-2018 adults of exploredata.adults() (public CDC files, pinned by SHA-256).
Array memory against a list, strides, fixed-width integer overflow, float32 against float64,
NaN handling, vectorization timed against a Python loop (best of 7 repeats, reported as ratios
because absolute times depend on the machine), broadcasting, views and copies, least squares,
and seeded random generation (a bootstrap with seed 742). Writes data/numpy.json for the figures.

Run: python tools/experiments/data-science/numpy-package.py
(Not numpy.py: a file of that name here would shadow the real NumPy for every script in this folder.)
"""
import os
import platform
import sys
import timeit
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsdata as ds  # noqa: E402
import exploredata as ed  # noqa: E402

SLUG = 'numpy'
out = {}
print('Python', platform.python_version(), '| NumPy', np.__version__, '|', platform.processor())

adults = ed.adults()
bp = adults[['age', 'sbp', 'dbp']].dropna()
X = bp.to_numpy()
sbp_list = [float(v) for v in bp.sbp]
sbp = X[:, 1]
print('adults', len(adults), '| complete age, sbp, dbp:', X.shape)

print('\n=== Memory ===')
list_bytes = sys.getsizeof(sbp_list) + sum(sys.getsizeof(v) for v in sbp_list)
arr = np.array(sbp_list)
print(f'list of {len(sbp_list)} floats: {list_bytes:,} bytes (pointer array {sys.getsizeof(sbp_list):,} + objects)')
print(f'array: {arr.nbytes:,} bytes of data, dtype {arr.dtype}, itemsize {arr.itemsize}')

print('\n=== Shape, dtype, strides ===')
x = np.arange(12).reshape(4, 3)
print('arange(12).reshape(4, 3): dtype', x.dtype, 'shape', x.shape, 'strides', x.strides,
      '| transpose strides', x.T.strides, '| shares memory', np.shares_memory(x, x.T))
print('X dtype', X.dtype, 'shape', X.shape, 'strides', X.strides, 'C-contiguous', X.flags['C_CONTIGUOUS'])
print('column means (axis=0):', X.mean(axis=0).round(2), '| row means shape (axis=1):', X.mean(axis=1).shape)
print('default integer dtype:', np.array([1]).dtype, '| iinfo int32 max', np.iinfo(np.int32).max)
try:
    np.array([[1, 2], [3]])
except ValueError as e:
    print('ragged list -> ValueError:', e)

print('\n=== Fixed-width integers ===')
seqn = adults.seqn.to_numpy()
s32 = seqn.astype(np.int32)
sq32 = s32 * s32
print('seqn range', seqn.min(), seqn.max(), '| dtype', seqn.dtype)
print('largest square in int64:', int((seqn * seqn).max()), '| in int32:', int(sq32.max()), '| negative int32 squares:', int((sq32 < 0).sum()))
exact = sum(int(v) * int(v) for v in seqn)
print('sum of squares: Python ints', exact, '| int64', int((seqn * seqn).sum()), '| int32 squares summed', int(sq32.sum()))
a8 = np.array([100, 120], dtype=np.int8)
print('int8 [100, 120] + 10 ->', a8 + 10)
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    r = np.int8(127) + np.int8(1)
print('np.int8(127) + np.int8(1) ->', r, '| warning:', [str(x.message) for x in w])
print('uint8 [200] + 100 ->', np.array([200], dtype=np.uint8) + 100)

print('\n=== float32 against float64 ===')
s64 = seqn.astype(np.float64)
s32f = seqn.astype(np.float32)
var_exact = float(np.var(s64))
naive64 = float(np.mean(s64 * s64) - np.mean(s64) ** 2)
naive32 = float(np.mean(s32f * s32f) - np.mean(s32f) ** 2)
two32 = float(np.mean((s32f - s32f.mean()) ** 2))
print(f'variance of seqn: two-pass float64 {var_exact:,.2f}; naive float64 {naive64:,.2f}; '
      f'naive float32 {naive32:,.2f}; two-pass float32 {two32:,.2f}')
print('float32 eps', np.finfo(np.float32).eps, '| float64 eps', np.finfo(np.float64).eps)
print('float32(16777217) =', np.float32(16777217), '| float32(0.1) as float64 =', float(np.float32(0.1)))

print('\n=== Missing values ===')
s_all = adults.sbp.to_numpy()
print('np.mean with NaN:', np.mean(s_all), '| np.nanmean:', round(float(np.nanmean(s_all)), 2), '| NaNs:', int(np.isnan(s_all).sum()))
print('nan == nan:', np.nan == np.nan, '| np.isnan(np.nan):', np.isnan(np.nan))
ia = np.array([120, 130])
try:
    ia[0] = np.nan
except ValueError as e:
    print('NaN into an int array -> ValueError:', e)

print('\n=== Vectorization ===')


def z_loop(values):
    n = len(values)
    m = sum(values) / n
    sd = (sum((v - m) ** 2 for v in values) / (n - 1)) ** 0.5
    return [(v - m) / sd for v in values]


def z_vec(a):
    return (a - a.mean()) / a.std(ddof=1)


zl, zv = np.array(z_loop(sbp_list)), z_vec(arr)
print('max |difference| loop vs vectorized:', float(np.abs(zl - zv).max()))
t_loop = min(timeit.repeat(lambda: z_loop(sbp_list), number=50, repeat=7)) / 50
t_vec = min(timeit.repeat(lambda: z_vec(arr), number=2000, repeat=7)) / 2000
print(f'standardize {len(arr)} values: loop {t_loop * 1e3:.3f} ms, vectorized {t_vec * 1e6:.1f} us, ratio {t_loop / t_vec:.0f}')
rng = np.random.default_rng(742)
big = rng.normal(size=1_000_000)
big_list = big.tolist()
t_loop2 = min(timeit.repeat(lambda: sum(v * v for v in big_list), number=3, repeat=7)) / 3
t_vec2 = min(timeit.repeat(lambda: np.dot(big, big), number=50, repeat=7)) / 50
t_vec3 = min(timeit.repeat(lambda: (big * big).sum(), number=50, repeat=7)) / 50
print(f'sum of squares of 1,000,000: loop {t_loop2 * 1e3:.1f} ms, (a*a).sum() {t_vec3 * 1e3:.2f} ms, np.dot {t_vec2 * 1e3:.3f} ms; '
      f'ratios {t_loop2 / t_vec3:.0f} and {t_loop2 / t_vec2:.0f}')
out['timing'] = dict(n_small=len(arr), loop_ms=t_loop * 1e3, vec_us=t_vec * 1e6,
                     ratio_small=t_loop / t_vec, ratio_big=t_loop2 / t_vec3, ratio_dot=t_loop2 / t_vec2)

print('\n=== Broadcasting ===')
mu, sd = X.mean(axis=0), X.std(axis=0, ddof=1)
Z = (X - mu) / sd
print('X', X.shape, '- mean', mu.shape, '->', Z.shape, '| means of Z', Z.mean(axis=0).round(12), '| sds', Z.std(axis=0, ddof=1).round(12))
print('means', mu.round(2), 'sds', sd.round(2))
row_mean = X.mean(axis=1)
try:
    X - row_mean
except ValueError as e:
    print('X - X.mean(axis=1) -> ValueError:', e)
print('X - X.mean(axis=1)[:, None] ->', (X - row_mean[:, None]).shape, '| keepdims shape', X.mean(axis=1, keepdims=True).shape)
cut = np.array([120, 130, 140])
above = sbp[None, :] >= cut[:, None]
print('cutoffs', cut.shape, 'vs sbp', sbp.shape, '->', above.shape, '| counts at or above', above.sum(axis=1), '| shares', above.mean(axis=1).round(3))
out['broadcast'] = dict(n=len(sbp), cut=cut.tolist(), counts=above.sum(axis=1).tolist())

print('\n=== Views and copies ===')
Y = X.copy()
col = Y[:, 1]
print('Y[:, 1] base is Y:', col.base is Y, '| shares memory:', np.shares_memory(col, Y))
col[0] = 0.0
print('after col[0] = 0: Y[0, 1] =', Y[0, 1])
mask = Y[:, 0] >= 60
old = Y[mask]
print('Y[mask] base is None (copy):', old.base is None, '| rows', old.shape[0])
old[:, 1] = -1
print('after modifying the masked copy, any -1 in Y:', bool((Y == -1).any()))
Y[mask, 1] = -1
print('after Y[mask, 1] = -1, rows changed:', int((Y[:, 1] == -1).sum()))
r = Y.reshape(-1)
print('reshape of contiguous array is a view:', np.shares_memory(r, Y), '| reshape of transpose is a view:', np.shares_memory(Y.T.reshape(-1), Y))

print('\n=== Least squares ===')
A = np.column_stack([np.ones(len(X)), X[:, 0]])
coef, res, rank, sv = np.linalg.lstsq(A, X[:, 1], rcond=None)
print(f'sbp = {coef[0]:.2f} + {coef[1]:.3f} * age  (n = {len(X)})')
print('normal equations agree:', np.allclose(np.linalg.solve(A.T @ A, A.T @ X[:, 1]), coef))
out['lstsq'] = coef.tolist()

print('\n=== Random generation ===')
gen = np.random.default_rng(742)
print('default bit generator:', type(gen.bit_generator).__name__)


def boot_se(rng, data, B=2000):
    idx = rng.integers(0, len(data), size=(B, len(data)))
    return data[idx].mean(axis=1).std(ddof=1)


se1 = boot_se(np.random.default_rng(742), sbp)
se2 = boot_se(np.random.default_rng(742), sbp)
se3 = boot_se(np.random.default_rng(743), sbp)
print(f'bootstrap SE of mean sbp, B=2000: seed 742 {se1:.4f}, again {se2:.4f}, seed 743 {se3:.4f}; formula s/sqrt(n) {sbp.std(ddof=1) / np.sqrt(len(sbp)):.4f}')
children = np.random.SeedSequence(742).spawn(3)
print('spawned streams, first draw each:', [round(float(np.random.default_rng(s).random()), 4) for s in children])
np.random.seed(742)
legacy = np.random.random(2)
np.random.seed(742)
print('legacy global seed reproduces:', bool(np.all(legacy == np.random.random(2))))

ds.save(SLUG, ds.jsonable(out))

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from fractions import Fraction  # noqa: E402


def half_up(value, places):
    """Exact Fraction rounded half up to the given decimal places, as a string."""
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    return ('-' if k < 0 else '') + (f'{whole}.{part:0{places}d}' if places else f'{whole}')


def median_iqr(xs):
    """Median and quartiles of 30 values: the median is the mean of the 15th and 16th, the quartiles
    the 8th and 23rd order statistics (the medians of the lower and upper 15)."""
    s = sorted(xs)
    assert len(s) == 30
    return (s[14] + s[15]) / 2, s[7], s[22]


print('\n-- Worked problem 1: the int32 sum, exactly --')
sq = [int(v) * int(v) for v in seqn]
ks = {q // 2 ** 32 for q in sq}
print('n =', len(sq), '| floor(square / 2**32) takes the values', sorted(ks),
      '| smallest square', min(sq), '| 2**33 =', 2 ** 33, '| 2**31 =', 2 ** 31)
assert ks == {2} and all(q - 2 ** 33 < 2 ** 31 for q in sq)       # every square wraps to square - 2**33, a positive int32
assert [int(v) for v in sq32] == [q - 2 ** 33 for q in sq]
wrapped_total = exact - len(sq) * 2 ** 33
print('exact sum', exact, '- 5533 * 2**33 =', wrapped_total, '| share of the truth', half_up(Fraction(wrapped_total, exact), 4))
assert wrapped_total == int(sq32.sum()) == 5950103762856
assert sq32.sum().dtype == np.int64                                # the sum itself accumulates in the platform integer
assert abs(Fraction(wrapped_total, exact) - Fraction(1, 9)) < Fraction(1, 1000)

print('\n-- Worked problem 2: where the float32 shortcut loses 89.7 --')
ex_vals = [Fraction(int(v)) for v in seqn]
n_ = len(ex_vals)
ex_mean = sum(ex_vals, Fraction(0)) / n_
ex_msq = sum((v * v for v in ex_vals), Fraction(0)) / n_
ex_var = ex_msq - ex_mean ** 2
a32 = np.mean(s32f * s32f)            # float32 result
b32 = np.mean(s32f) ** 2              # float32 result
print('dtypes', a32.dtype, b32.dtype, '| float32 spacing at mean(x^2):', float(np.spacing(a32)))
err_a, err_b = Fraction(float(a32)) - ex_msq, Fraction(float(b32)) - ex_mean ** 2
diff = Fraction(float(a32)) - Fraction(float(b32))
print('exact variance', half_up(ex_var, 2), '| error in mean(x^2)', half_up(err_a, 2), '| error in mean(x)^2', half_up(err_b, 2))
print('a32 - b32 exactly', half_up(diff, 2), '| float32 subtraction', float(a32 - b32))
assert half_up(ex_var, 2) == '7211097.70' and naive32 == 7211008.0
assert float(np.spacing(a32)) == 1024.0
assert Fraction(float(b32)) / 2 <= Fraction(float(a32)) <= 2 * Fraction(float(b32))  # Sterbenz condition
assert Fraction(float(np.float32(a32 - b32))) == diff                                 # so the subtraction is exact
assert diff - ex_var == err_a - err_b                                                 # all the error is in the two terms
print('error of the shortcut = error(a) - error(b) =', half_up(err_a - err_b, 2))

print('\n-- Worked problem 3: condition numbers of the least-squares fit --')
ageX = X[:, 0]
A_c = np.column_stack([np.ones(len(X)), ageX - ageX.mean()])
kA, kAtA = np.linalg.cond(A), np.linalg.cond(A.T @ A)
kAc, kAcAc = np.linalg.cond(A_c), np.linalg.cond(A_c.T @ A_c)
print(f'cond(A) = {kA:.2f}, cond(A^T A) = {kAtA:.1f}, cond(A)^2 = {kA ** 2:.1f}')
print(f'centered age: cond = {kAc:.4f}, cond of its Gram matrix = {kAcAc:.4f}')
assert abs(kAtA / kA ** 2 - 1) < 1e-9 and abs(kAcAc / kAc ** 2 - 1) < 1e-9
coef_c, *_ = np.linalg.lstsq(A_c, X[:, 1], rcond=None)
print(f'centered fit: {coef_c[0]:.2f} + {coef_c[1]:.3f} * (age - {ageX.mean():.2f})')
assert abs(coef_c[1] - coef[1]) < 1e-10 and abs(coef_c[0] - coef_c[1] * ageX.mean() - coef[0]) < 1e-9
WP3 = dict(cond_A=round(float(kA), 2), cond_AtA=round(float(kAtA), 1), cond_Ac=round(float(kAc), 4))
print(WP3)

print('\n-- Worked problem 4: the Monte Carlo error of the bootstrap SE (30 seeds) --')
ses = [float(boot_se(np.random.default_rng(seed), sbp)) for seed in range(742, 772)]
med, q1, q3 = median_iqr([Fraction(x) for x in ses])
s_formula = sbp.std(ddof=1) / np.sqrt(len(sbp))
mc_sd = float(s_formula) / math.sqrt(2 * (2000 - 1))
print('seeds 742-771: median', half_up(med, 4), '| IQR', half_up(q1, 4), 'to', half_up(q3, 4),
      '| range', round(min(ses), 4), 'to', round(max(ses), 4))
print('normal-theory sd of an SE estimated from B = 2000 resamples: s/sqrt(n) / sqrt(2(B-1)) =', round(mc_sd, 5),
      '| implied IQR width 1.349 * sd =', round(1.349 * mc_sd, 5), '| observed IQR width', half_up(q3 - q1, 5))
assert abs(ses[0] - se1) == 0 and abs(ses[1] - se3) == 0
assert half_up(med, 4) == '0.2789' and half_up(q1, 4) == '0.2762' and half_up(q3, 4) == '0.2824'
assert round(mc_sd, 4) == 0.0044 and abs(se3 - se1) / (mc_sd * math.sqrt(2)) < 1.5
B_needed = (float(s_formula) / 0.0005) ** 2 / 2
print('B for a Monte Carlo sd of 0.0005:', round(B_needed))
assert 150_000 < B_needed < 156_000
# problem 1 and 3 extras
assert int(sq32.max()) == 2010003344 and wrapped_total / 2 ** 31 > 2700 and wrapped_total / 2 ** 31 < 2850
assert abs(kAc - ageX.std(ddof=0)) < 1e-9
assert abs(float(abs(naive32 - var_exact) / var_exact) - 1.24e-5) < 0.01e-5
print('\n-- Review fixes --')
assert f'{kA:.3f}' == '152.375' and f'{kAtA:.1f}' == '23218.2' and f'{kA ** 2:.1f}' == '23218.2'
assert half_up(err_a, 3) == '-419.356' and half_up(err_b, 3) == '-329.651' and half_up(err_a - err_b, 3) == '-89.704'
assert sys.getsizeof(sbp_list) == 47160 and (sys.getsizeof(sbp_list) - sys.getsizeof([])) // 8 == 5888
print('kappa 152.375, squared 23218.2; errors -419.356, -329.651, total -89.704; list of', len(sbp_list), 'floats has 5,888 slots')

print('\n== Checks for silent failures (Dec 2026)')
# Each silent failure on the page, the check that catches it, and what the check cannot see.

print('\n-- Overflow: a bound check before, a float64 recomputation after --')
bound = int(seqn.max()) ** 2
print('largest square', bound, '> int32 max', np.iinfo(np.int32).max, ':', bound > np.iinfo(np.int32).max)
assert bound == 10599937936 and bound > np.iinfo(np.int32).max      # the bound check fires before computing
sum_f64 = float((s64 * s64).sum())
print('float64 sum of squares', sum_f64, '| equals the exact sum:', sum_f64 == exact, '| exact < 2**53:', exact < 2 ** 53)
assert sum_f64 == exact and exact < 2 ** 53                        # every square < 2**34 and every partial sum < 2**53
assert int((sq32 < 0).sum()) == 0                                  # a search for negative values finds nothing

print('\n-- Promotion rules of NumPy 2 (NEP 50) --')
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    r_u8 = np.uint8(100) + 200
print('np.uint8(100) + 200 ->', repr(r_u8), '| warning:', [str(x.message) for x in w])
assert r_u8.dtype == np.uint8 and int(r_u8) == 44 and any('overflow' in str(x.message) for x in w)
try:
    np.array([1], dtype=np.uint8) + 300
    raise AssertionError('expected OverflowError')
except OverflowError as e:
    print('np.array([1], dtype=np.uint8) + 300 -> OverflowError:', e)
assert np.array([1]).dtype == np.int64                             # default integer, NumPy 2 on 64-bit Windows

print('\n-- float32: a float64 reference catches the shortcut, and only an exact one the two-pass error --')
var32 = float(np.var(s32f))
print('np.var in float32', var32, '| two-pass float32', two32, '| shortcut float32', naive32, '| float64', var_exact)
assert var32 == two32 == 7211098.0
assert f'{var_exact:,.2f}' == '7,211,097.70' and f'{naive64:,.2f}' == '7,211,097.70'
assert half_up(Fraction(two32) - ex_var, 2) == '0.30'             # the two-pass float32 result is 0.30 above the exact
assert abs(naive32 - two32) == 90.0

print('\n-- NaN: comparisons are False, so missing values fall on the "below" side --')
hi, lo, na = s_all >= 130, s_all < 130, np.isnan(s_all)
print('n', len(s_all), '| >= 130:', int(hi.sum()), '| < 130:', int(lo.sum()), '| NaN:', int(na.sum()),
      '| not (>= 130):', int((~hi).sum()))
share_all, share_present = Fraction(int(hi.sum()), len(s_all)), Fraction(int(hi.sum()), int((~na).sum()))
print('share >= 130 over all 5,533:', half_up(100 * share_all, 1), '% | over the', int((~na).sum()), 'present:',
      half_up(100 * share_present, 1), '%')
assert (int(hi.sum()), int(lo.sum()), int(na.sum())) == (1900, 3347, 286)
assert int(hi.sum()) + int(lo.sum()) + int(na.sum()) == len(s_all) == 5533   # the count check
assert int((~hi).sum()) == 3633 == 3347 + 286
assert half_up(100 * share_all, 1) == '34.3' and half_up(100 * share_present, 1) == '36.2'
assert int((~na).sum()) == 5247 and half_up(Fraction(float(np.nanmean(s_all))), 2) == '126.36'

print('\n-- Broadcasting: a column minus a row vector gives a square table --')
fitted = A @ coef
good = X[:, 1] - fitted
bad = X[:, 1:2] - fitted
print('y (5232,) - fitted:', good.shape, '| y (5232, 1) - fitted:', bad.shape, bad.nbytes, 'bytes')
rms_good = math.sqrt(float((good * good).mean()))
rms_bad = math.sqrt(float(np.einsum('ij,ij->', bad, bad)) / bad.size)
print('RMS residual', round(rms_good, 4), 'against', round(rms_bad, 4), '| mean residual', float(good.mean()), 'and', float(bad.mean()))
assert bad.shape == (5232, 5232) and bad.nbytes == 218_990_592
assert f'{rms_good:.2f}' == '17.55' and f'{rms_bad:.2f}' == '22.30'
assert abs(float(good.mean())) < 1e-12 and abs(float(bad.mean())) < 1e-12    # both "average zero": that check sees nothing
del bad
S = X[:3]
wrong, right = S - S.mean(axis=1), S - S.mean(axis=1, keepdims=True)
print('first three rows', S.tolist(), '| wrong shape', wrong.shape, 'row sums', wrong.sum(axis=1).round(2),
      '| keepdims row sums', right.sum(axis=1))
assert wrong.shape == S.shape == (3, 3)                            # a shape check passes the wrong answer
assert [half_up(Fraction(float(v)), 2) for v in wrong.sum(axis=1)] == ['57.78', '-69.56', '11.78']
assert np.allclose(right.sum(axis=1), 0)                           # centered rows sum to zero: this check fires

print('\n-- Views: a read-only flag turns a silent change into an error; a count checks a write --')
Yr = X.copy()
Yr.flags.writeable = False
try:
    Yr[:, 1][0] = 0.0
    raise AssertionError('expected ValueError')
except ValueError as e:
    print('write through a view of a read-only array -> ValueError:', e)
    assert str(e) == 'assignment destination is read-only'
Yc = X.copy()
Yc[Yc[:, 0] >= 60][:, 1] = -1                                      # writes into a temporary copy
print('rows changed by the chained write:', int((Yc[:, 1] == -1).sum()), '| expected', int(mask.sum()))
assert int((Yc[:, 1] == -1).sum()) == 0 and int(mask.sum()) == 1912

print('\n-- Random numbers: a hidden draw from the global generator --')
np.random.seed(742)
g_first = float(np.random.random())
np.random.seed(742)
np.random.normal()                                                 # a draw made somewhere else in the program
g_after = float(np.random.random())
r1 = np.random.default_rng(742)
r2 = np.random.default_rng(742)
np.random.default_rng(1).normal()                                  # another generator's draw does not touch r2
print('global: first draw', round(g_first, 4), '| after a hidden draw', round(g_after, 4),
      '| Generator: ', round(float(r1.random()), 4), round(float(r2.random()), 4))
assert round(g_first, 4) == 0.0013 and round(g_after, 4) == 0.7509

print('\n-- Numbers stated in the body (asserted here) --')
assert list_bytes == 172_728 and arr.nbytes == 41_856 and len(sbp_list) == 5232 and X.shape == (5232, 3)
assert x.strides == (24, 8) and x.T.strides == (8, 24) and X.strides == (8, 41856)
assert [f'{v:.2f}' for v in mu] == ['49.83', '126.31', '72.49'] and [f'{v:.2f}' for v in sd] == ['18.56', '20.07', '12.01']
assert above.sum(axis=1).tolist() == [3026, 1889, 1104]
assert [half_up(Fraction(int(c), len(sbp)) * 100, 1) for c in above.sum(axis=1)] == ['57.8', '36.1', '21.1']
assert int(mask.sum()) == 1912 and int((Y[:, 1] == -1).sum()) == 1912
assert f'{coef[0]:.2f}' == '100.17' and f'{coef[1]:.3f}' == '0.525' and f'{ageX.mean():.2f}' == '49.83'
assert f'{coef_c[0]:.2f}' == '126.31' and f'{kAc:.2f}' == '18.56'
assert f'{se1:.4f}' == '0.2728' and f'{se2:.4f}' == '0.2728' and f'{se3:.4f}' == '0.2812' and f'{s_formula:.4f}' == '0.2774'
assert [round(float(np.random.default_rng(s).random()), 4) for s in children] == [0.7101, 0.1077, 0.6156]
assert (int(seqn.min()), int(seqn.max())) == (93705, 102956) and exact == 53478211860392 and len(seqn) == 5533
assert (a8 + 10).tolist() == [110, -126] and (np.array([200], dtype=np.uint8) + 100).tolist() == [44]
assert [1, 2] + [10, 20] == [1, 2, 10, 20] and (np.array([1, 2]) + np.array([10, 20])).tolist() == [11, 22]
assert float(np.abs(zl - zv).max()) < 2e-15
assert round(min(ses), 4) == 0.2658 and round(max(ses), 4) == 0.2843 and half_up(q3 - q1, 4) == '0.0062'
with warnings.catch_warnings(record=True) as w_arr:
    warnings.simplefilter('always')
    _ = a8 + 10, np.array([200], dtype=np.uint8) + 100
assert w_arr == []                                                 # array overflow: no warning

print('\n-- Fix round (Dec 2026): centering in float32, the Generator demonstration, printed values --')
assert half_up(Fraction(wrapped_total, exact), 4) == '0.1113'
m32 = s32f.mean()                                                  # float32 mean
dev32 = s32f - m32
assert m32.dtype == np.float32 and dev32.dtype == np.float32
assert float(s32f.min()) / float(m32) > 0.5 and float(s32f.max()) / float(m32) < 2   # Theorem 11 condition, every value
assert all(Fraction(float(d)) == Fraction(float(v)) - Fraction(float(m32)) for d, v in zip(dev32, s32f))  # each deviation exact
delta = Fraction(float(m32)) - ex_mean
shifted = sum(((v - Fraction(float(m32))) ** 2 for v in ex_vals), Fraction(0)) / n_
assert shifted == ex_var + delta ** 2                              # a constant shift changes the variance by its square only
print('float32 mean', float(m32), '| exact mean', half_up(ex_mean, 4), '| delta', half_up(delta, 4),
      '| delta squared', float(delta ** 2), '| two-pass float32 error', half_up(Fraction(two32) - ex_var, 2))
assert half_up(delta, 4) == '-0.0028' and 5e-6 < float(delta ** 2) < 1e-5
assert half_up(Fraction(two32) - ex_var - delta ** 2, 2) == '0.30'   # the 0.30 is not the mean's rounding
g1, g2 = np.random.default_rng(742), np.random.default_rng(742)
np.random.default_rng(1).normal()
d1, d2 = float(g1.random()), float(g2.random())
print('two default_rng(742) after another generator draws:', round(d1, 4), round(d2, 4))
assert d1 == d2 and round(d1, 4) == 0.7295
assert f'{float(np.finfo(np.float32).eps):.3g}' == '1.19e-07' and f'{float(np.finfo(np.float64).eps):.2g}' == '2.2e-16'
assert float(np.float32(16777217)) == 16777216.0 and float(np.float32(0.1)) == 0.10000000149011612
try:
    np.array([[1, 2], [3]])
except ValueError as e:
    assert str(e).startswith('setting an array element with a sequence. The requested array has an inhomogeneous shape after 1 dimensions')
else:
    raise AssertionError('expected ValueError')
try:
    X - X.mean(axis=1)
except ValueError as e:
    assert str(e).startswith('operands could not be broadcast together with shapes (5232,3) (5232,)')
else:
    raise AssertionError('expected ValueError')
try:
    np.array([120, 130])[0] = np.nan
except ValueError as e:
    assert str(e) == 'cannot convert float NaN to integer'
else:
    raise AssertionError('expected ValueError')
with warnings.catch_warnings(record=True) as w8:
    warnings.simplefilter('always')
    r8 = np.int8(127) + np.int8(1)
assert int(r8) == -128 and [str(x.message) for x in w8] == ['overflow encountered in scalar add']
assert f'{1.349 * mc_sd:.4f}' == '0.0059' and f'{mc_sd * math.sqrt(2):.4f}' == '0.0062'
assert float(m32) == 98275.671875 and (np.array([1], dtype=np.uint8) + 2.0).dtype == np.float64
print('all checks passed')
