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
    hits = [v for v in ['2.2.3', '2.2.4', '2.3.1', '3.0.0', '3.1.1'] if Version(v) in SpecifierSet(spec)]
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
