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

print('\n== Checks for the silent failures (Dec 2026)')
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import warnings  # noqa: E402
import pandas as pd  # noqa: E402
PD3 = int(pd.__version__.split('.')[0]) >= 3
try:
    import matplotlib  # noqa: E402
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt  # noqa: E402
except ImportError:
    matplotlib = plt = None
try:
    from sklearn.preprocessing import StandardScaler  # noqa: E402
except ImportError:
    StandardScaler = None

print('\n-- A test on a hand-computed case catches a missing return --')
print('no_return(3) == 6:', no_return(3) == 6)
print('mean_reading([0.0, 48.0, 48.0], drop_zero=True) == 48.0:', mean_reading([0.0, 48.0, 48.0], drop_zero=True) == 48.0)
assert no_return(3) is None and mean_reading([0.0, 48.0, 48.0], drop_zero=True) == 48.0

print('\n-- Keyword-only parameters in the libraries that ran --')
kw_sv = [p.name for p in inspect.signature(pd.DataFrame.sort_values).parameters.values() if p.kind is p.KEYWORD_ONLY]
if StandardScaler is not None:
    kw_ss = [p.name for p in inspect.signature(StandardScaler).parameters.values() if p.kind is p.KEYWORD_ONLY]
    print('StandardScaler keyword-only:', kw_ss, '| DataFrame.sort_values keyword-only:', kw_sv)
    assert kw_ss == ['copy', 'with_mean', 'with_std']
else:
    print('scikit-learn not installed; skipped | DataFrame.sort_values keyword-only:', kw_sv)
assert kw_sv[0] == 'axis' and 'inplace' in kw_sv
if plt is not None:
    src_plot = inspect.getsource(plt.plot)
    print('pyplot.plot passes **kwargs to gca().plot:', 'gca().plot(' in src_plot and '**kwargs' in src_plot,
          '| matplotlib', matplotlib.__version__)
    assert 'gca().plot(' in src_plot and '**kwargs' in src_plot
else:
    print('matplotlib not installed; skipped')

print('\n-- A misspelt option in **kwargs --')


def mean_text(values, **opts):
    digits = opts.get('digits', 2)
    return round(sum(values) / len(values), digits)


def mean_text_checked(values, **opts):
    unknown = set(opts) - {'digits'}
    if unknown:
        raise TypeError(f'unknown options: {sorted(unknown)}')
    return round(sum(values) / len(values), opts.get('digits', 2))


print('mean_text(vals, digits=0) ->', mean_text(vals, digits=0), '| mean_text(vals, digit=0) ->', mean_text(vals, digit=0))
assert mean_text(vals, digits=0) == 126.0 and mean_text(vals, digit=0) == 126.36
show_error('mean_text_checked(vals, digit=0)', lambda: mean_text_checked(vals, digit=0))
if plt is not None:
    fig, ax = plt.subplots()
    show_error("plt.plot([1, 2], colour='red')", lambda: plt.plot([1, 2], colour='red'))
    plt.close(fig)

print('\n-- Mutable defaults found by inspecting signatures --')
mutable_defaults = sorted(name for name, f in list(globals().items())
                          if inspect.isfunction(f)
                          and any(isinstance(d, (list, dict, set))
                                  for d in list(f.__defaults__ or ()) + list((f.__kwdefaults__ or {}).values())))
print('functions in this script with a list, dict or set default:', mutable_defaults)
assert mutable_defaults == ['add_flag']
print('second call of the fixed version:', add_flag_fixed(93706), '| of the original:', add_flag(93707))
assert add_flag_fixed(93706) == [93706] and add_flag.__defaults__[0] == [93705, 93706, 93707]

print("\n-- Comparing the caller's table before and after a call --")
snapshot = adults[['age', 'sbp']].copy()
work = snapshot.copy()
add_kpa(work)
print('after add_kpa: equals snapshot', work.equals(snapshot), '| columns', list(work.columns))
assert not work.equals(snapshot) and list(work.columns) == ['age', 'sbp', 'sbp_kpa']
work = snapshot.copy()
kept = keep_old(work)
print('after keep_old: equals snapshot', work.equals(snapshot), '| rows', len(work), '| returned', len(kept))
assert work.equals(snapshot) and (len(work), len(kept)) == (5533, 2018)

print('\n-- A function that reads a global --')
CUTOFF = 130


def n_high(values):
    return sum(v >= CUTOFF for v in values)


def n_high_loop(values):
    n = 0
    for v in values:
        if v >= CUTOFF:
            n += 1
    return n


n130 = n_high(vals)
CUTOFF = 140
n140_global = n_high(vals)
print('n_high with CUTOFF = 130:', n130, '| after CUTOFF = 140:', n140_global, '| loop version:', n_high_loop(vals))
cv = inspect.getclosurevars(n_high)
cv_loop = inspect.getclosurevars(n_high_loop)
print('getclosurevars(n_high).globals:', cv.globals, '| builtins:', sorted(cv.builtins),
      '| getclosurevars(n_high_loop).globals:', cv_loop.globals)
assert n130 == 1900 and n140_global == n_high_loop(vals) == 1113
assert cv.globals == {} and cv_loop.globals == {'CUTOFF': 140}
assert n_high.__code__.co_consts and any(inspect.iscode(k) and 'CUTOFF' in k.co_names for k in n_high.__code__.co_consts)

print('\n-- Checks on the late-bound cutoff tests --')
late = [lambda x: x >= c for c in cutoffs]
bound = [lambda x, c=c: x >= c for c in cutoffs]
counts_late = [sum(t(v) for v in vals) for t in late]
counts_bound = [sum(t(v) for v in vals) for t in bound]
between = sum(120 <= v < 140 for v in vals)
print('adults flagged by each test, late-bound:', counts_late, '| bound:', counts_bound)
print('adults whose mean lies in [120, 140), where the two disagree:', between, 'of', len(vals))
for x in (110, 125, 135, 150):
    print(f'  x = {x}: late {[t(x) for t in late]} | bound {[t(x) for t in bound]}')
assert counts_bound == [3038, 1900, 1113] and counts_late == [1113] * 3
assert (between, len(vals) - between) == (1925, 3322)
assert between == sum(1 for v in vals if [t(v) for t in late] != [t(v) for t in bound])
assert [t(110) for t in late] == [t(110) for t in bound] and [t(150) for t in late] == [t(150) for t in bound]

print('\n-- A function passed to groupby().apply under pandas', pd.__version__, '--')
three = adults[['sex', 'sbp', 'dbp']]
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    g_default = three.groupby('sex').apply(lambda t: t.mean())
g_excl = three.groupby('sex').apply(lambda t: t.mean(), include_groups=False)
print('columns, default:', list(g_default.columns), '| include_groups=False:', list(g_excl.columns))
print('warnings:', [(w.category.__name__, str(w.message)[:60]) for w in caught])
if PD3:
    assert list(g_default.columns) == ['sbp', 'dbp'] and list(g_excl.columns) == ['sbp', 'dbp']
    assert not [w for w in caught if w.category is DeprecationWarning]
else:
    assert list(g_default.columns) == ['sex', 'sbp', 'dbp'] and list(g_excl.columns) == ['sbp', 'dbp']
    assert [w.category for w in caught] == [DeprecationWarning]
assert g_default[['sbp', 'dbp']].equals(g_excl)
helper_src = ('import pandas as pd\n'
              'def means_by(df, key):\n'
              '    return df.groupby(key).apply(lambda t: t.mean())\n')
main_src = ('import pandas as pd, helper\n'
            "df = pd.DataFrame({'g': [1, 1, 2], 'x': [1.0, 2.0, 4.0]})\n"
            "r = helper.means_by(df, 'g') if MODE == 'helper' else df.groupby('g').apply(lambda t: t.mean())\n"
            'print(list(r.columns))\n')
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, 'helper.py'), 'w') as fh:
        fh.write(helper_src)
    runs = {}
    for label, mode, flags in [('call in __main__', 'main', []), ('call in an imported module', 'helper', []),
                               ('imported module, -W error::DeprecationWarning', 'helper', ['-W', 'error::DeprecationWarning'])]:
        p = subprocess.run([sys.executable, *flags, '-c', f'MODE = {mode!r}\n' + main_src], cwd=tmp,
                           capture_output=True, text=True, env={**os.environ, 'PYTHONWARNINGS': ''})
        runs[label] = (p.returncode, 'DeprecationWarning' in p.stderr, p.stdout.strip())
        print(f'  {label}: exit {p.returncode}, DeprecationWarning shown {"DeprecationWarning" in p.stderr}, output {p.stdout.strip()!r}')
if PD3:
    assert all(v == (0, False, "['x']") for v in runs.values())
else:
    assert runs['call in __main__'] == (0, True, "['g', 'x']")
    assert runs['call in an imported module'] == (0, False, "['g', 'x']")
    assert runs['imported module, -W error::DeprecationWarning'][:2] == (1, True)

print('\n-- A run-time type check, and what it lets through --')


def double_checked(x: int) -> int:
    if not isinstance(x, int):
        raise TypeError(f'expected int, got {type(x).__name__}')
    return x * 2


show_error("double_checked('ab')", lambda: double_checked('ab'))
print('double_checked(True) =', double_checked(True), '| isinstance(True, int):', isinstance(True, int))
assert double_checked(True) == 2

print('\n-- Asserts for values printed above (fix round, Dec 2026) --')
for seqn, sy_mean, di_mean, di_drop in [(93705, 202.0, 62.0, 62.0), (93808, 121.33, 32.0, 48.0)]:
    sy = [float(v) for v in bpx.loc[seqn, ['BPXSY1', 'BPXSY2', 'BPXSY3']]]
    di = [float(v) for v in bpx.loc[seqn, ['BPXDI1', 'BPXDI2', 'BPXDI3']]]
    assert half_up(Fraction(mean_reading(sy)), 2) == f'{sy_mean:.2f}'
    assert mean_reading(di) == di_mean and mean_reading(di, drop_zero=True) == di_drop
assert math.isnan(mean_reading([math.nan, math.nan]))
assert linear(3, 5, 2) == linear(x=2, b0=3, b1=5) == 13
assert (lo, hi, avg) == (118, 131, 125.0)
assert half_up(mean_f, 2) == '126.36' and half_up(Fraction(math.sqrt(float(var1))), 2) == '20.13'
assert f'{z_sbp(140):.3f}' == '0.678' and f'{z_sbp(120):.3f}' == '-0.316'
assert half_up(Fraction(min(vals)), 2) == '72.67' and max(vals) == 238.0
assert by_group == {'current': 125.84, 'former': 130.17, 'never': 125.02}
assert sorted(by_group, key=by_group.get) == ['never', 'current', 'former']
assert sorted(by_group, key=lambda g: (len(g), g)) == ['never', 'former', 'current']
assert len(vals) == 5247 and len(adults) == 5533
print('asserted: readings of 93705 and 93808, linear = 13, summary tuple, mean and sd of systolic pressure,',
      'z(140) and z(120), min and max, smoking-group means and both sort orders, 5,247 of 5,533 adults')
