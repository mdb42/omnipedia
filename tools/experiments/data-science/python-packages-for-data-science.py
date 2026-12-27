"""Numbers for /library/python-packages-for-data-science.

Reports the interpreter and package versions of the environment it runs in, what importing pandas
loads, a module shadowed by a file in the working directory, how version specifiers (PEP 440)
match, and two behaviours that differ between pandas 2 and pandas 3 (string dtype, copy-on-write).
The article reports runs in three environments: the system Python (pandas 2.2.3) and virtual
environments with pandas 2.3.3 and pandas 3.1.1. No data files and no randomness.

Run: python tools/experiments/data-science/python-packages-for-data-science.py
"""
import importlib.metadata as md
import os
import subprocess
import sys
import tempfile

print('=== Interpreter ===')
print('Python', sys.version.split()[0])
print('in a virtual environment:', sys.prefix != sys.base_prefix)

print('\n=== Installed versions ===')
for dist in ['numpy', 'pandas', 'matplotlib', 'scipy', 'statsmodels', 'scikit-learn', 'seaborn', 'pyarrow']:
    try:
        print(f'{dist:13s} {md.version(dist)}')
    except md.PackageNotFoundError:
        print(f'{dist:13s} not installed')

print('\n=== What pandas requires ===')
try:
    reqs = [r for r in (md.requires('pandas') or []) if 'extra ==' not in r]
    print('pandas requires (no extras):', reqs)
except md.PackageNotFoundError:
    print('pandas not installed')

print('\n=== What import pandas loads ===')
code = ('import sys; before = set(sys.modules); import pandas; after = set(sys.modules); '
        'new = after - before; print(len(before), len(new), "numpy" in new, '
        'sum(m.split(".")[0] == "pandas" for m in new), sum(m.split(".")[0] == "numpy" for m in new))')
out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True).stdout.split()
if out:
    print(f'modules before: {out[0]}; newly loaded: {out[1]} (pandas.*: {out[3]}, numpy.*: {out[4]}); numpy among them: {out[2]}')
code = 'import sys, numpy; a = sys.modules["numpy"]; import numpy as np; print(a is np)'
print('second import returns the cached module:', subprocess.run([sys.executable, '-c', code],
      capture_output=True, text=True).stdout.strip())

print('\n=== A local file shadows the standard library ===')
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, 'statistics.py'), 'w') as f:
        f.write('def mean(xs):\n    return "local statistics.py, not the standard library"\n')
    code = 'import statistics; print(statistics.mean([1, 2, 3]))'
    res = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=tmp)
    print('python -c in that folder:', res.stdout.strip() or res.stderr.strip().splitlines()[-1])
    res = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, cwd=tmp)
    print('python -I -c (isolated mode):', res.stdout.strip())

print('\n=== Version specifiers (PEP 440) ===')
try:
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version
except ImportError:
    from pip._vendor.packaging.specifiers import SpecifierSet
    from pip._vendor.packaging.version import Version
for spec in ['==2.2.3', '==2.2.*', '~=2.2', '>=2.2,<3', '>=2.2']:
    hits = [v for v in ['2.2.2', '2.2.3', '2.3.1', '3.0.0', '3.1.1'] if Version(v) in SpecifierSet(spec)]
    print(f'{spec:10s} matches {hits}')

print('\n=== Same code, this version of pandas ===')
try:
    import pandas as pd
    print('pandas', pd.__version__)
    print('pd.Series(["a", "b"]).dtype ->', pd.Series(['a', 'b']).dtype)
    df = pd.DataFrame({'sbp': [202.0, 121.0, 101.0], 'age': [66, 18, 75]})
    sub = df['sbp']
    sub.iloc[0] = 0.0
    print('after sub = df["sbp"]; sub.iloc[0] = 0: df.sbp[0] =', df.loc[0, 'sbp'])
    df = pd.DataFrame({'sbp': [202.0, 121.0, 101.0], 'age': [66, 18, 75]})
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        df['sbp'][df['age'] > 60] = 0.0
    print('after chained assignment df["sbp"][df["age"] > 60] = 0:', df['sbp'].tolist(),
          '| warnings:', sorted({type(x.message).__name__ if not isinstance(x.message, str) else 'str' for x in w}
                               | {x.category.__name__ for x in w}))
    df.loc[df['age'] > 60, 'sbp'] = 0.0
    print('after df.loc[df["age"] > 60, "sbp"] = 0:', df['sbp'].tolist())
except ImportError:
    print('pandas not installed')

print('\n== Review pass (Nov 2026)')

print('\n-- Worked problem 1: ~=2.2, ~=2.2.0 and ~=2.2.3 are different requirements --')
released = ['2.2.2', '2.2.3', '2.3.1', '2.3.3', '3.0.0', '3.1.1']
expect = {
    '~=2.2': ['2.2.2', '2.2.3', '2.3.1', '2.3.3'],      # >= 2.2, == 2.*
    '~=2.2.0': ['2.2.2', '2.2.3'],                      # >= 2.2.0, == 2.2.*
    '~=2.2.3': ['2.2.3'],                               # >= 2.2.3, == 2.2.*
    '>=2.2.3,<2.3': ['2.2.3'],
}
for spec, exp in expect.items():
    hits = [v for v in released if Version(v) in SpecifierSet(spec)]
    print(f'  {spec:13s} matches {hits}')
    assert hits == exp
assert all((Version(v) in SpecifierSet('~=2.2')) == (Version(v) in SpecifierSet('>=2.2,==2.*')) for v in released + ['1.5.3', '2.0.0', '2.1.4'])

print('\n-- Worked problem 2: which pandas versions behave like 2.2.3 on the opening lines --')
# Runs on 23 November 2026, Python 3.13.5, same machine: pandas 2.2.3 (NumPy 2.2.5, system Python),
# pandas 2.3.3 (NumPy 2.2.5, scratch venv) and pandas 3.1.1 (NumPy 2.5.4, scratch venv).
OBSERVED = {
    '2.2.3': ([0.0, 121.0, 0.0], {'FutureWarning', 'SettingWithCopyWarning'}),
    '2.3.3': ([0.0, 121.0, 0.0], {'FutureWarning', 'SettingWithCopyWarning'}),
    '3.1.1': ([202.0, 121.0, 101.0], {'ChainedAssignmentError'}),
}
try:
    import pandas as pd
    import warnings
    df = pd.DataFrame({'sbp': [202.0, 121.0, 101.0], 'age': [66, 18, 75]})
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        df['sbp'][df['age'] > 60] = 0.0
    got = (df['sbp'].tolist(), {x.category.__name__ for x in w})
    print('this run: pandas', pd.__version__, '->', got)
    if pd.__version__ in OBSERVED:
        assert got == OBSERVED[pd.__version__]
    for spec in ['==2.2.3', '~=2.2', '>=2.2']:
        admitted = [v for v in OBSERVED if Version(v) in SpecifierSet(spec)]
        outcomes = {tuple(OBSERVED[v][0]) for v in admitted}
        print(f'  {spec:8s} admits observed versions {admitted}: {len(outcomes)} distinct result(s)')
except ImportError:
    print('pandas not installed')

print('\n-- Worked problem 3: a script named pandas.py imports itself --')
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, 'pandas.py')
    with open(path, 'w') as f:
        f.write('import pandas\nprint("running", __name__, "| pandas is", pandas.__file__)\n'
                'print(hasattr(pandas, "DataFrame"))\n')
    res = subprocess.run([sys.executable, path], capture_output=True, text=True, cwd=tmp)
    lines = res.stdout.strip().splitlines()
    for ln in lines:
        print('  ' + ln.replace(tmp, '<tmp>'))
    assert len(lines) == 4                                   # the file ran twice: as pandas, then as __main__
    assert lines[0].startswith('running pandas') and lines[2].startswith('running __main__')
    assert lines[1] == lines[3] == 'False' and tmp in lines[0]

print('\n-- Review fixes: pins in the production requirements.txt --')
req = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'requirements.txt')
with open(req) as f:
    pins = [ln.split('==')[0].strip() for ln in f if '==' in ln and not ln.lstrip().startswith('#')]
print(len(pins), 'pinned with ==:', pins)
assert len(pins) == 11
import importlib  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, 'my-mod.py'), 'w') as f:
        f.write('X = 1\n')
    sys.path.insert(0, tmp)
    assert importlib.import_module('my-mod').X == 1   # importlib can load a hyphenated name
    sys.path.remove(tmp)
    try:
        compile('import my-mod', '<s>', 'exec')
        raise AssertionError('import statement accepted a hyphen')
    except SyntaxError:
        print('import my-mod is a SyntaxError; importlib.import_module("my-mod") works')

print('\n== Checks for silent failures (Dec 2026)')
# Each failure the article shows, with a check that catches it and what the check cannot see.
import shutil  # noqa: E402
import sysconfig  # noqa: E402
import warnings  # noqa: E402

print('\n-- Check 1: where did the module come from? --')
stdlib = os.path.normcase(os.path.realpath(sysconfig.get_paths()['stdlib']))
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, 'statistics.py'), 'w') as f:
        f.write('def mean(xs):\n    return "local statistics.py, not the standard library"\n')
    code = 'import statistics; print(statistics.__file__)'
    origins = {}
    for flags in ([], ['-P'], ['-I']):
        res = subprocess.run([sys.executable, *flags, '-c', code], capture_output=True, text=True, cwd=tmp)
        origin = os.path.normcase(os.path.realpath(res.stdout.strip()))
        origins[' '.join(flags) or '(none)'] = origin.startswith(stdlib + os.sep)
        print(f'  flags {" ".join(flags) or "(none)":6s} statistics from the standard library: {origins[" ".join(flags) or "(none)"]}')
    assert origins == {'(none)': False, '-P': True, '-I': True}

print('\n-- Check 2: is the loaded version the installed version? --')
for name in ['pandas', 'numpy']:
    try:
        mod = importlib.import_module(name)
        print(f'  {name}: module {mod.__version__}, installed {md.version(name)}')
        assert mod.__version__ == md.version(name)
    except ImportError:
        print(f'  {name} not installed')
with tempfile.TemporaryDirectory() as tmp:
    pkg = os.path.join(tmp, 'demo_pkg')
    os.mkdir(pkg)

    def install(version):
        """Write version `version` of a tiny distribution, as an upgrade by pip would replace its files."""
        for d in os.listdir(tmp):
            if d.endswith('.dist-info'):
                shutil.rmtree(os.path.join(tmp, d))
        with open(os.path.join(pkg, '__init__.py'), 'w') as f:
            f.write(f'__version__ = "{version}"\nfrom . import core\n')
        with open(os.path.join(pkg, 'core.py'), 'w') as f:
            f.write(f'VERSION = "{version}"\n')
        info = os.path.join(tmp, f'demo_pkg-{version}.dist-info')
        os.mkdir(info)
        with open(os.path.join(info, 'METADATA'), 'w') as f:
            f.write(f'Metadata-Version: 2.1\nName: demo_pkg\nVersion: {version}\n')

    # No bytecode files: both versions are written within the same second with sources of equal size, and
    # Python's check of a cached .pyc (source mtime and size) could not tell them apart.
    dont_write = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    install('1.0')
    sys.path.insert(0, tmp)
    import demo_pkg  # noqa: E402
    install('2.0')                                   # upgraded on disk while the session runs
    importlib.invalidate_caches()
    stale = (demo_pkg.__version__, md.version('demo_pkg'))
    print(f'  after the upgrade on disk: module {stale[0]}, installed {stale[1]}')
    assert stale == ('1.0', '2.0')
    importlib.reload(demo_pkg)
    after = (demo_pkg.__version__, demo_pkg.core.VERSION, md.version('demo_pkg'))
    print(f'  after importlib.reload(demo_pkg): package {after[0]}, submodule core {after[1]}, installed {after[2]}')
    assert after == ('2.0', '1.0', '2.0')       # reload re-runs __init__ only; the submodule stays old
    sys.path.remove(tmp)
    for m in [m for m in sys.modules if m.split('.')[0] == 'demo_pkg']:
        del sys.modules[m]
    sys.dont_write_bytecode = dont_write

print('\n-- Check 3: does pip install into this interpreter? --')
res = subprocess.run([sys.executable, '-m', 'pip', '--version'], capture_output=True, text=True)
if res.returncode != 0:
    # The system Python 3.13.5 of the article's runs has no pip module: `python -m pip` fails loudly there,
    # and a bare `pip` command would belong to some other installation.
    print('  this interpreter has no pip:', (res.stderr.strip().splitlines() or ['?'])[-1].split(': ')[-1])
else:
    pip_dir = res.stdout.split(' from ')[1].rsplit(' (python', 1)[0].strip()
    inside = os.path.normcase(os.path.realpath(pip_dir)).startswith(os.path.normcase(os.path.realpath(sys.prefix)) + os.sep)
    print('  python -m pip runs from inside sys.prefix:', inside)
    assert inside

print('\n-- Check 4: which distribution provides an import name? --')
dists = md.packages_distributions()
for mod_name in ['sklearn', 'pandas', 'numpy']:
    print(f'  import {mod_name:8s} is provided by {dists.get(mod_name, "nothing installed")}')
if 'sklearn' in dists:
    assert dists['sklearn'] == ['scikit-learn']

print('\n-- Check 5: the libraries that require NumPy --')
for dist in ['pandas', 'matplotlib', 'scipy', 'scikit-learn']:
    try:
        reqs = [r for r in (md.requires(dist) or []) if 'extra ==' not in r]
        needs = any(r.split(';')[0].strip().lower().startswith('numpy') for r in reqs)
        print(f'  {dist:13s} requires numpy: {needs}')
        assert needs
    except md.PackageNotFoundError:
        print(f'  {dist:13s} not installed')

print('\n-- Check 6: the same four lines, with three checks --')
# Observed on 26 December 2026, Python 3.13.5, one machine: pandas 2.2.3 (system Python, NumPy 2.2.5),
# pandas 2.3.3 (NumPy 2.2.5) and pandas 3.1.1 (NumPy 2.5.4), each in a fresh virtual environment but the first.
ROWS = {
    'string dtype': ('object', 'object', 'str'),
    'sub.iloc[0] = 0 changes df': (True, True, False),
    'chained assignment changes df': (True, True, False),
    'loc assignment changes df': (True, True, True),
}
WARNED = {   # warning categories each line emits
    '2.2.3': {'string dtype': [], 'sub': ['SettingWithCopyWarning'], 'chain': ['FutureWarning', 'SettingWithCopyWarning'], 'loc': []},
    '2.3.3': {'string dtype': [], 'sub': ['SettingWithCopyWarning'], 'chain': ['FutureWarning', 'SettingWithCopyWarning'], 'loc': []},
    '3.1.1': {'string dtype': [], 'sub': [], 'chain': ['ChainedAssignmentError'], 'loc': []},
}
EXPECTED_PINS = {'pandas': '2.2.3', 'numpy': '2.2.5'}   # the versions the article's numbers were written for
try:
    import pandas as pd

    def fresh():
        return pd.DataFrame({'sbp': [202.0, 121.0, 101.0], 'age': [66, 18, 75]})

    got = {}
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        pd.Series(['a', 'b'])
    got['string dtype'] = sorted({x.category.__name__ for x in w})
    df = fresh()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        sub = df['sbp']
        sub.iloc[0] = 0.0
    got['sub'] = sorted({x.category.__name__ for x in w})
    sub_changed = bool(df.loc[0, 'sbp'] == 0.0)
    del sub
    df = fresh()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        df['sbp'][df['age'] > 60] = 0.0
    got['chain'] = sorted({x.category.__name__ for x in w})
    chain_result = df['sbp'].tolist()
    df = fresh()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        df.loc[df['age'] > 60, 'sbp'] = 0.0
    got['loc'] = sorted({x.category.__name__ for x in w})
    loc_result = df['sbp'].tolist()
    print('  pandas', pd.__version__, 'warnings by line:', got)
    if pd.__version__ in WARNED:
        assert got == WARNED[pd.__version__]
        col = ['2.2.3', '2.3.3', '3.1.1'].index(pd.__version__)
        assert str(pd.Series(['a', 'b']).dtype) == ROWS['string dtype'][col]
        assert sub_changed == ROWS['sub.iloc[0] = 0 changes df'][col]
        assert (chain_result == [0.0, 121.0, 0.0]) == ROWS['chained assignment changes df'][col]
        assert (loc_result == [0.0, 121.0, 0.0]) == ROWS['loc assignment changes df'][col]

    # (a) warnings as errors: the chained assignment raises in every version observed
    df = fresh()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            df['sbp'][df['age'] > 60] = 0.0
        raised = None
    except Warning as e:
        raised = type(e).__name__
    print('  (a) warnings as errors, chained assignment raises:', raised)
    df = fresh()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            sub = df['sbp']
            sub.iloc[0] = 0.0
        raised_sub = None
    except Warning as e:
        raised_sub = type(e).__name__
    print('      warnings as errors, sub.iloc[0] = 0 raises:', raised_sub)
    # Lines whose result differs between pandas 2.2.3 and 3.1.1 (string dtype, sub, chain): which warn here?
    changed = ['string dtype', 'sub', 'chain']
    print('  of the lines that change between 2.2.3 and 3.1.1, those that warn here:', [k for k in changed if got[k]])
    # (b) an outcome check against the hand-computed answer: the two people over 60 set to zero
    print('  (b) chained assignment gives the hand-computed [0.0, 121.0, 0.0]:', chain_result == [0.0, 121.0, 0.0])
    print('      loc assignment gives it:', loc_result == [0.0, 121.0, 0.0])
    assert loc_result == [0.0, 121.0, 0.0]
    # (c) a version guard: compare what is installed with what the code was written for
    mismatched = {k: (v, md.version(k)) for k, v in EXPECTED_PINS.items() if md.version(k) != v}
    print('  (c) version guard, mismatches (expected, installed):', mismatched or 'none')
    # what (a) cannot see: lines that change without any warning
    silent = [k for k, v in got.items() if not v]
    print('  lines that emit no warning in this version:', silent)
    if pd.__version__ in WARNED:
        assert raised == {'2.2.3': 'FutureWarning', '2.3.3': 'FutureWarning', '3.1.1': 'ChainedAssignmentError'}[pd.__version__]
        assert raised_sub == {'2.2.3': 'SettingWithCopyWarning', '2.3.3': 'SettingWithCopyWarning', '3.1.1': None}[pd.__version__]
        assert [k for k in changed if got[k]] == (['chain'] if pd.__version__ == '3.1.1' else ['sub', 'chain'])
except ImportError:
    print('pandas not installed')

print('\n-- Asserts for numbers printed above (Dec 2026) --')
# The specifier table, the module counts and the declared requirements, by version as observed on
# 26 December 2026 (same environments as Check 6).
TABLE = {'==2.2.3': ['2.2.3'], '==2.2.*': ['2.2.2', '2.2.3'], '~=2.2': ['2.2.2', '2.2.3', '2.3.1'],
         '>=2.2,<3': ['2.2.2', '2.2.3', '2.3.1'], '>=2.2': ['2.2.2', '2.2.3', '2.3.1', '3.0.0', '3.1.1']}
for spec, exp in TABLE.items():
    assert [v for v in ['2.2.2', '2.2.3', '2.3.1', '3.0.0', '3.1.1'] if Version(v) in SpecifierSet(spec)] == exp
IMPORTS = {('2.2.3', '2.2.5'): ('543', '295', '99'), ('2.3.3', '2.2.5'): ('554', '295', '99'),
           ('3.1.1', '2.5.4'): ('565', '294', '100')}
REQUIRES = {
    '2.2.3': ['numpy>=1.22.4; python_version < "3.11"', 'numpy>=1.23.2; python_version == "3.11"',
              'numpy>=1.26.0; python_version >= "3.12"', 'python-dateutil>=2.8.2', 'pytz>=2020.1', 'tzdata>=2022.7'],
    '3.1.1': ['numpy>=2.0.2; python_version < "3.14"', 'numpy>=2.3.3; python_version >= "3.14"',
              'python-dateutil>=2.9.0', 'tzdata; sys_platform == "win32"', 'tzdata; sys_platform == "emscripten"'],
}
try:
    key = (md.version('pandas'), md.version('numpy'))
    if key in IMPORTS and out:
        assert (out[1], out[3], out[4]) == IMPORTS[key]
        print('  modules loaded by import pandas match the recorded counts for', key)
    if key[0] in REQUIRES:
        assert [r for r in (md.requires('pandas') or []) if 'extra ==' not in r] == REQUIRES[key[0]]
        print('  pandas', key[0], 'declares the recorded requirements')
except md.PackageNotFoundError:
    print('  pandas not installed')

print('\n-- The wheel NumPy was installed from --')
try:
    tags = [ln.split(':', 1)[1].strip() for ln in (md.distribution('numpy').read_text('WHEEL') or '').splitlines()
            if ln.startswith('Tag:')]
    print('  numpy', md.version('numpy'), 'WHEEL tags:', tags or 'no WHEEL record')
    if md.version('numpy') == '2.5.4' and sys.platform == 'win32':
        assert tags == ['cp313-cp313-win_amd64']
except md.PackageNotFoundError:
    print('  numpy not installed')

print('\n== Fix round (Dec 2026)')

print('\n-- Check 3b: the bare pip command the shell would run --')
# `python -m pip` is this interpreter's pip by construction; the failure the article describes is a bare `pip`
# that belongs to another installation. shutil.which finds the command the shell would run (it depends on PATH).
bare = shutil.which('pip')
if bare is None:
    print('  no bare pip command on PATH')
else:
    res = subprocess.run([bare, '--version'], capture_output=True, text=True)
    ver = res.stdout.strip()
    pip_home = ver.split(' from ')[1].rsplit(' (python', 1)[0].strip() if ' from ' in ver else ''
    py_ver = ver.rsplit('(python ', 1)[-1].rstrip(')') if '(python ' in ver else '?'
    bare_inside = bool(pip_home) and os.path.normcase(os.path.realpath(pip_home)).startswith(
        os.path.normcase(os.path.realpath(sys.prefix)) + os.sep)
    this_ver = f'{sys.version_info.major}.{sys.version_info.minor}'
    print(f'  bare pip belongs to this interpreter: {bare_inside}; it reports Python {py_ver}, this is Python {this_ver}')
    # Printed only, never asserted: the result depends on this machine's PATH, and a correct setup (the bare pip
    # belonging to the running interpreter) must not fail. The 26 December runs, with nothing activated, printed
    # False and Python 3.11 in all three environments.

print('\n-- Asserts for values printed earlier but not asserted (fix round) --')
code = 'import sys, numpy; a = sys.modules["numpy"]; import numpy as np; print(a is np)'
assert subprocess.run([sys.executable, '-c', code], capture_output=True, text=True).stdout.strip() == 'True'
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, 'statistics.py'), 'w') as f:
        f.write('def mean(xs):\n    return "local statistics.py, not the standard library"\n')
    code = 'import statistics; print(statistics.mean([1, 2, 3]))'
    plain = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=tmp).stdout.strip()
    isolated = subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, cwd=tmp).stdout.strip()
    assert plain == 'local statistics.py, not the standard library' and isolated == '2'
res = subprocess.run([sys.executable, '-m', 'pip', '--version'], capture_output=True, text=True)
if res.returncode != 0:
    assert 'No module named pip' in res.stderr
try:
    GUARD = {('2.2.3', '2.2.5'): {}, ('2.3.3', '2.2.5'): {'pandas': ('2.2.3', '2.3.3')},
             ('3.1.1', '2.5.4'): {'pandas': ('2.2.3', '3.1.1'), 'numpy': ('2.2.5', '2.5.4')}}
    key = (md.version('pandas'), md.version('numpy'))
    if key in GUARD:
        assert mismatched == GUARD[key]
except md.PackageNotFoundError:
    pass
try:
    delve = md.distribution('numpy').read_text('DELVEWHEEL')
    print('  numpy', md.version('numpy'), 'has a DELVEWHEEL record (a wheel repaired when it was built for release):',
          delve is not None)
    if sys.platform == 'win32' and md.version('numpy') in ('2.2.5', '2.5.4'):
        assert delve is not None and f'numpy-{md.version("numpy")}-cp313-cp313-win_amd64.whl' in delve
except md.PackageNotFoundError:
    pass
print('  fix-round asserts passed')
