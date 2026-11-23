"""Numbers for /library/python-packages-for-data-science.

Reports the interpreter and package versions of the environment it runs in, what importing pandas
loads, a module shadowed by a file in the working directory, how version specifiers (PEP 440)
match, and two behaviours that differ between pandas 2 and pandas 3 (string dtype, copy-on-write).
The article reports runs in two environments: the system Python and a virtual environment with
pandas 3. No data files and no randomness.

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
