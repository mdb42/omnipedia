"""Numbers for /library/python-functions.

Data: NHANES 2017-2018 blood pressure file BPX_J and the adults of exploredata.adults()
(public CDC files, pinned by SHA-256). Function definitions and calls, argument matching and its
errors, the mutable-default pitfall, pass by assignment with lists and DataFrames, scope
(UnboundLocalError, global, nonlocal), closures and late binding, functions as arguments, and
type hints that are not enforced. Deterministic (no randomness).

Run: python tools/experiments/data-science/python-functions.py
"""
import inspect
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exploredata as ed  # noqa: E402

adults = ed.adults()


def show_error(label, f):
    try:
        f()
    except Exception as e:  # noqa: BLE001
        print(f'{label} -> {type(e).__name__}: {e}')


print('=== A function on real readings ===')


def mean_reading(readings, drop_zero=False):
    """Return the mean of the readings that are present (not NaN), or NaN if there are none."""
    vals = [r for r in readings if not math.isnan(r) and not (drop_zero and r == 0)]
    return sum(vals) / len(vals) if vals else math.nan


bpx = ed.sd.read_xpt('BPX_J.xpt').set_index('SEQN')
for seqn in (93705, 93711, 93808):
    sy = [float(v) for v in bpx.loc[seqn, ['BPXSY1', 'BPXSY2', 'BPXSY3']]]
    di = [float(v) for v in bpx.loc[seqn, ['BPXDI1', 'BPXDI2', 'BPXDI3']]]
    print(seqn, 'systolic', sy, '->', round(mean_reading(sy), 2),
          '| diastolic', di, '->', round(mean_reading(di), 2), 'dropping zeros', round(mean_reading(di, drop_zero=True), 2))
print('no readings ->', mean_reading([math.nan, math.nan]))


def no_return(x):
    x * 2


print('function without return gives', no_return(3))


def summary(values):
    return min(values), max(values), sum(values) / len(values)


lo, hi, avg = summary([118, 126, 131])
print('tuple return unpacked:', lo, hi, round(avg, 2))

print('\n=== Matching arguments ===')


def linear(b0, b1, x):
    return b0 + b1 * x


print('linear(3, 5, 2) =', linear(3, 5, 2), '| linear(x=2, b0=3, b1=5) =', linear(x=2, b0=3, b1=5))
show_error('linear(1, 2, b1=3)', lambda: linear(1, 2, b1=3))
show_error('linear(1, 2)', lambda: linear(1, 2))
show_error('linear(b0=1, 2, 3) (compiled)', lambda: compile('linear(b0=1, 2, 3)', '<cell>', 'eval'))


def scale(values, /, factor=1.0, *, center=False):
    m = sum(values) / len(values) if center else 0.0
    return [(v - m) * factor for v in values]


print('scale([1, 2, 3], 2) =', scale([1, 2, 3], 2), '| center=True:', scale([1, 2, 3], center=True))
show_error('scale([1, 2, 3], 2, True)', lambda: scale([1, 2, 3], 2, True))
show_error('scale(values=[1, 2, 3])', lambda: scale(values=[1, 2, 3]))


def describe(*cols, **opts):
    return cols, opts


print('describe("sbp", "dbp", digits=1) ->', describe('sbp', 'dbp', digits=1))
args, kwargs = ('sbp', 'dbp'), {'digits': 1}
print('describe(*args, **kwargs) ->', describe(*args, **kwargs))
print('signature of scale:', inspect.signature(scale))

print('\n=== Mutable default ===')


def add_flag(seqn, flagged=[]):
    flagged.append(seqn)
    return flagged


print('add_flag(93705) ->', add_flag(93705))
print('add_flag(93706) ->', add_flag(93706))
print('defaults now:', add_flag.__defaults__)


def add_flag_fixed(seqn, flagged=None):
    if flagged is None:
        flagged = []
    flagged.append(seqn)
    return flagged


print('fixed: ', add_flag_fixed(93705), add_flag_fixed(93706))

print('\n=== Pass by assignment ===')


def append_reading(readings):
    readings.append(200)


def replace_readings(readings):
    readings = [0, 0]
    return readings


r = [202, 202]
append_reading(r)
print('after append_reading:', r)
replace_readings(r)
print('after replace_readings:', r)


def add_kpa(df):
    df['sbp_kpa'] = df['sbp'] / 7.50062


def keep_old(df):
    df = df[df.age >= 60]
    return df


frame = adults[['age', 'sbp']].copy()
add_kpa(frame)
print('columns after add_kpa:', list(frame.columns))
old = keep_old(frame)
print('rows after keep_old: caller', len(frame), '| returned', len(old))

print('\n=== Scope ===')
count = 0


def increment():
    count += 1  # noqa: F823 (deliberate)


show_error('count += 1 inside a function', increment)


def increment_global():
    global count
    count += 1


increment_global()
print('after global increment: count =', count)


def counter():
    n = 0

    def step():
        nonlocal n
        n += 1
        return n
    return step


c = counter()
print('nonlocal counter:', c(), c(), c())

print('\n=== Closures ===')
s = adults.sbp.dropna()
mu, sd = float(s.mean()), float(s.std())


def make_standardizer(mean, sd):
    def z(x):
        return (x - mean) / sd
    return z


z_sbp = make_standardizer(mu, sd)
print(f'mean {mu:.2f}, sd {sd:.2f}; z(140) = {z_sbp(140):.3f}; z(120) = {z_sbp(120):.3f}')
print('closure cells:', [round(cell.cell_contents, 2) for cell in z_sbp.__closure__])
cutoffs = [120, 130, 140]
tests = [lambda x: x >= c for c in cutoffs]
print('late binding, 125 against each test:', [t(125) for t in tests])
tests = [lambda x, c=c: x >= c for c in cutoffs]
print('bound at definition:', [t(125) for t in tests])

print('\n=== Functions as values ===')


def summarize(values, how):
    return round(how(values), 2)


vals = list(s)
print('summarize with statistics functions:',
      {f.__name__: summarize(vals, f) for f in (min, max, lambda v: sum(v) / len(v))})
by_group = adults.dropna(subset=['sbp', 'smoking']).groupby('smoking').sbp.mean().round(2).to_dict()
print('mean systolic by smoking:', by_group)
print('groups sorted by mean:', sorted(by_group, key=by_group.get))
print('sorted by name length, then name:', sorted(by_group, key=lambda g: (len(g), g)))

print('\n=== Annotations are not checked ===')


def double(x: int) -> int:
    """Return twice x."""
    return x * 2


print("double(4) =", double(4), "| double('ab') =", double('ab'), '| annotations', double.__annotations__)
print('docstring:', double.__doc__)

print('\n== Review pass (Nov 2026)')
import functools  # noqa: E402
from fractions import Fraction  # noqa: E402


def half_up(value, places):
    """Exact Fraction rounded half up to the given decimal places, as a string."""
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    return ('-' if k < 0 else '') + (f'{whole}.{part:0{places}d}' if places else f'{whole}')


print('\n-- Worked problem 1: what drop_zero changes across the survey --')
dcols = ['BPXDI1', 'BPXDI2', 'BPXDI3']
people = [[float(v) for v in row] for row in bpx[dcols].itertuples(index=False)]
with_any = [p for p in people if any(not math.isnan(v) for v in p)]
with_zero = [p for p in with_any if any(v == 0 for v in p)]
all_zero = [p for p in with_zero if all(v == 0 for v in p if not math.isnan(v))]
changed = [p for p in with_zero if p not in all_zero]
shift = [Fraction(mean_reading(p, drop_zero=True)) - Fraction(mean_reading(p)) for p in changed]
print('examined people', len(people), '| with a diastolic reading', len(with_any),
      '| with at least one zero', len(with_zero), '| all present readings zero', len(all_zero))
print('means raised by dropping zeros:', len(changed), '| median rise',
      half_up(sorted(shift)[len(shift) // 2] if len(shift) % 2 else (sorted(shift)[len(shift) // 2 - 1] + sorted(shift)[len(shift) // 2]) / 2, 2),
      '| largest', half_up(max(shift), 2))
assert all(math.isnan(mean_reading(p, drop_zero=True)) for p in all_zero)
assert all(s > 0 for s in shift)
WP3 = dict(people=len(people), with_any=len(with_any), with_zero=len(with_zero), all_zero=len(all_zero))
print(WP3)

print('\n-- Worked problem 2: the closure against StandardScaler (ddof) --')
n = len(s)
vals_f = [Fraction(float(v)) for v in s]
mean_f = sum(vals_f, Fraction(0)) / n
ss = sum(((v - mean_f) ** 2 for v in vals_f), Fraction(0))
var1, var0 = ss / (n - 1), ss / n
z1 = (Fraction(140) - mean_f) / Fraction(math.sqrt(float(var1)))
z0 = (Fraction(140) - mean_f) / Fraction(math.sqrt(float(var0)))
print(f'n = {n}; sd (ddof=1) {math.sqrt(float(var1)):.6f}, sd (ddof=0) {math.sqrt(float(var0)):.6f}; '
      f'ratio sqrt(n/(n-1)) = {math.sqrt(n / (n - 1)):.7f}')
print('z(140): ddof=1', half_up(z1, 4), '| ddof=0', half_up(z0, 4))
assert n == 5247 and half_up(z1, 3) == half_up(z0, 3) == '0.678'
try:
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(s.to_numpy().reshape(-1, 1))
    zs = float(sc.transform([[140.0]])[0, 0])
    print('StandardScaler z(140) =', round(zs, 6), '| scale_ =', round(float(sc.scale_[0]), 6))
    assert abs(zs - float(z0)) < 1e-9 and abs(float(sc.scale_[0]) - math.sqrt(float(var0))) < 1e-9
except ImportError:
    print('scikit-learn not installed; skipped')

print('\n-- Worked problem 3: three ways to bind the cutoff --')
late = [lambda x: x >= c for c in cutoffs]
print('cells of the late-bound closures:', [f.__closure__[0].cell_contents for f in late],
      '| one shared cell:', len({id(f.__closure__[0]) for f in late}) == 1)
assert [f.__closure__[0].cell_contents for f in late] == [140, 140, 140]
assert len({id(f.__closure__[0]) for f in late}) == 1
by_default = [lambda x, c=c: x >= c for c in cutoffs]
by_partial = [functools.partial(lambda c, x: x >= c, c) for c in cutoffs]


def make_test(c):
    return lambda x: x >= c


by_factory = [make_test(c) for c in cutoffs]
for name, fs in [('default', by_default), ('partial', by_partial), ('factory', by_factory)]:
    got = [f(125) for f in fs]
    print(f'  {name}: {got}')
    assert got == [True, False, False]
assert len({id(f.__closure__[0]) for f in by_factory}) == 3
top = changed[max(range(len(changed)), key=lambda i: shift[i])]
print('largest rise from readings', top, ':', round(mean_reading(top), 2), '->', mean_reading(top, drop_zero=True))
assert sorted(v for v in top if not math.isnan(v)) == [0.0, 0.0, 88.0]
assert half_up(Fraction(len(with_zero), len(with_any)) * 100, 1) == '2.9'
