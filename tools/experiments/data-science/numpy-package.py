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
