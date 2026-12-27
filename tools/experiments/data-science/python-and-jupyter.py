"""Numbers for /library/python-and-jupyter.

Data: the 5,533 NHANES 2017-2018 adults of exploredata.adults() (public CDC files, pinned by
SHA-256). Shows that CPython compiles a whole file to bytecode before running any of it, and
simulates a notebook kernel (one shared namespace, cells run by exec in any order) to show how
re-running, reordering and deleting cells changes a result. Deterministic (no randomness).

Run: python tools/experiments/data-science/python-and-jupyter.py
"""
import dis
import os
import platform
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exploredata as ed  # noqa: E402

print('Python', platform.python_version(), platform.python_implementation())

print('\n=== Compilation before execution ===')
src = 'print("line 1 ran")\nx = (1 +\n'
try:
    exec(compile(src, '<script>', 'exec'), {})
except SyntaxError as e:
    print('SyntaxError on line', e.lineno, '- line 1 never ran:', e.msg)


def avg(a, b):
    return (a + b) / 2


ins = [i.opname for i in dis.get_instructions(avg)]
print('bytecode instructions for avg:', len(ins), ins)

print('\n=== Names and objects ===')
a = [120, 135]
b = a
b.append(150)
print('a after b.append:', a, '| a is b:', a is b)
b = b + [160]
print('after b = b + [160]: a =', a, 'b =', b, '| a is b:', a is b)

print('\n=== A simulated notebook kernel ===')
adults = ed.adults()
kpa = 7.50062  # mm Hg per kPa
cells = {
    'A': 'bp = adults.loc[:, ["age", "sbp"]].dropna()',
    'B': 'bp["sbp"] = bp["sbp"] / KPA   # convert mm Hg to kPa',
    'C': 'result = round(bp["sbp"].mean(), 2)',
}


def run(order, label):
    ns = {'adults': adults, 'KPA': kpa}
    counter = 0
    for c in order:
        counter += 1
        try:
            exec(cells[c], ns)
        except Exception as e:  # noqa: BLE001
            print(f'  {label}: cell {c} (In [{counter}]) raised {type(e).__name__}: {e}')
            return None
    print(f'  {label}: order {"".join(order)} -> mean systolic {ns.get("result")}')
    return ns.get('result')


run('ABC', 'top to bottom')
run('ABBC', 'cell B run twice')
run('ACB', 'C before B (result printed in mm Hg)')
# A cell that defined a helper, later deleted from the notebook: the kernel still has it.
cells['D'] = 'def to_kpa(s):\n    return s / KPA'
cells['B2'] = 'bp["sbp"] = to_kpa(bp["sbp"])'
run(['A', 'D', 'B2', 'C'], 'with helper cell D present')
run(['A', 'B2', 'C'], 'after D is deleted, restart and run all')

print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
import subprocess  # noqa: E402
from fractions import Fraction  # noqa: E402


def half_up(value, places):
    """Exact Fraction rounded half up to the given decimal places, as a string."""
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    return ('-' if k < 0 else '') + (f'{whole}.{part:0{places}d}' if places else f'{whole}')


print('\n-- Worked problem 1: the three printed means come from one number --')
vals = [Fraction(float(v)) for v in adults.sbp.dropna()]
n = len(vals)
m_exact = sum(vals, Fraction(0)) / n          # exact mean of the stored readings
k = Fraction(kpa)                             # the stored value of 7.50062
print('n =', n, '| exact mean (mm Hg) =', float(m_exact))
print('mean / k =', float(m_exact / k), '| mean / k^2 =', float(m_exact / k ** 2))
r1, r2, r0 = half_up(m_exact / k, 2), half_up(m_exact / k ** 2, 2), half_up(m_exact, 2)
print('rounded half up:', r1, r2, r0)
assert n == 5247
assert (r1, r2, r0) == ('16.85', '2.25', '126.36')
# the floating-point runs printed the same three numbers
assert run('ABC', 'check') == 16.85 and run('ABBC', 'check') == 2.25 and run('ACB', 'check') == 126.36
# no rounding boundary is near: each exact value is far from a half-way point at 2 places
for v in (m_exact / k, m_exact / k ** 2, m_exact):
    frac = (v * 100) % 1
    assert abs(frac - Fraction(1, 2)) > Fraction(1, 100)

print('\n-- Worked problem 2: the same function, different bytecode by version --')
print('this interpreter', platform.python_version(), ':', len(ins), 'instructions')
assert platform.python_version().startswith('3.13') and len(ins) == 6
py311 = os.environ.get('PY311') or os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Python', 'Python311', 'python.exe')
code311 = ('import dis, sys\ndef avg(a, b):\n    return (a + b) / 2\n'
           'print(sys.version.split()[0], [i.opname for i in dis.get_instructions(avg)])')
if os.path.exists(py311):
    out311 = subprocess.run([py311, '-I', '-c', code311], capture_output=True, text=True).stdout.strip()
    print('Python 3.11 interpreter:', out311)
    assert out311.startswith('3.11') and out311.count("'LOAD_FAST'") == 2 and 'LOAD_FAST_LOAD_FAST' not in out311
else:
    print('no Python 3.11 interpreter here; the article reports 3.11.0: RESUME, LOAD_FAST, LOAD_FAST, BINARY_OP, LOAD_CONST, BINARY_OP, RETURN_VALUE')

print('\n-- Worked problem 3: what the saved execution counts reveal --')


def saved_counts(order, document):
    """Execution count stored with each cell of the document after running cells in `order`
    (a cell keeps the count of its last run; deleted cells are not in the document)."""
    counts = {}
    for i, c in enumerate(order, start=1):
        counts[c] = i
    return [counts.get(c) for c in document]


def diagnose(counts):
    seq = [c for c in counts if c is not None]
    out_of_order = any(b < a for a, b in zip(seq, seq[1:]))
    gaps = sorted(set(range(1, max(seq) + 1)) - set(seq))
    return out_of_order, gaps


cases = [('ABC', 'ABC'), ('ABBC', 'ABC'), ('ACB', 'ABC'), (['A', 'D', 'B2', 'C'], ['A', 'B2', 'C'])]
expected = [(False, []), (False, [2]), (True, []), (False, [2])]
for (order, doc), exp in zip(cases, expected):
    counts = saved_counts(order, doc)
    res = diagnose(counts)
    print(f'  run {"".join(order)}: saved counts {counts} -> out of order {res[0]}, missing counts {res[1]}')
    assert res == exp

print('\n== Checks that catch hidden state, and what each misses (Dec 2026)')


def run_cells(cell_texts, order, label, ns_extra=None):
    """Execute cell texts in one fresh namespace, in `order`; return the printed result or the
    name of the exception raised."""
    ns = {'adults': adults, 'KPA': kpa}
    ns.update(ns_extra or {})
    for c in order:
        try:
            exec(cell_texts[c], ns)
        except Exception as e:  # noqa: BLE001
            print(f'  {label}: cell {c} raised {type(e).__name__}: {e}')
            return type(e).__name__
    print(f'  {label}: order {"".join(order)} -> {ns.get("result")}')
    return ns.get('result')


print('\n-- Check 1: restart the kernel and run every cell of the saved document in order --')
# history run in the live kernel, the document as saved, and the output the document stores
histories = [('top to bottom', 'ABC', 'ABC'), ('cell B run twice', 'ABBC', 'ABC'),
             ('C before B', 'ACB', 'ABC'), ('helper cell D deleted', ['A', 'D', 'B2', 'C'], ['A', 'B2', 'C'])]
caught = []
for label, order, doc in histories:
    stored = run_cells(cells, order, label + ' (live kernel, stored output)')
    fresh = run_cells(cells, doc, label + ' (fresh kernel, saved document)')
    caught.append(stored != fresh)
    print(f'    stored {stored} | fresh run {fresh} | caught: {stored != fresh}')
assert caught == [False, True, True, True]

print('\n-- Check 2: an assertion in cell C that the mean is a plausible systolic mean in kPa --')
# Bounds chosen by the site: a mean systolic pressure between 90 and 180 mm Hg.
checked = dict(cells)
checked['C'] = ('m = bp["sbp"].mean()\n'
                'assert 90 / KPA < m < 180 / KPA, f"mean {m:.2f} is not a systolic mean in kPa"\n'
                'result = round(m, 2)')
print('  bounds in kPa:', 90 / kpa, 180 / kpa)
r_assert = [run_cells(checked, order, label) for label, order, _ in histories]
assert r_assert == [16.85, 'AssertionError', 'AssertionError', 16.85]
# what it cannot see: a wrong constant that keeps the mean inside the bounds
wrong = run_cells(checked, 'ABC', 'conversion constant typed as 7.0', {'KPA': 7.0})
assert wrong == 18.05

print('\n-- Check 3: a cell that writes to a new name instead of changing its input --')
idem = {'A': cells['A'], 'B': 'sbp_kpa = bp["sbp"] / KPA', 'C': 'result = round(sbp_kpa.mean(), 2)'}
r_idem = [run_cells(idem, o, lab) for lab, o in [('top to bottom', 'ABC'), ('cell B run twice', 'ABBC'),
                                                ('C before B', 'ACB')]]
assert r_idem == [16.85, 16.85, 'NameError']

print('\n-- Versions: behaviour that changed between Python versions without an error --')
print('7 / 2 =', 7 / 2, '| 7 // 2 =', 7 // 2)
assert 7 / 2 == 3.5 and 7 // 2 == 3
s313 = repr(sum([0.1] * 10))
print('sum([0.1] * 10) under', platform.python_version(), '=', s313)
assert s313 == '1.0'
if os.path.exists(py311):
    s311 = subprocess.run([py311, '-I', '-c', 'print(repr(sum([0.1] * 10)))'],
                          capture_output=True, text=True).stdout.strip()
    print('sum([0.1] * 10) under Python 3.11.0 =', s311)
    assert s311 == '0.9999999999999999'
print('version check this script makes: Python', sys.version_info[:2], '== (3, 13)')
assert sys.version_info[:2] == (3, 13)

print('\n-- Check 1b: "Run All" without restarting the kernel, after helper cell D was deleted --')
ns_live = {'adults': adults, 'KPA': kpa}
for c in ['A', 'D', 'B2', 'C']:          # the live session, D still defined in it
    exec(cells[c], ns_live)
for c in ['A', 'B2', 'C']:               # Run All on the saved document, same kernel
    exec(cells[c], ns_live)
counts_run_all = saved_counts(['A', 'D', 'B2', 'C', 'A', 'B2', 'C'], ['A', 'B2', 'C'])
diag_run_all = diagnose(counts_run_all)
print('  result', ns_live['result'], '| saved counts', counts_run_all, '| out of order, missing:', diag_run_all)
assert ns_live['result'] == 16.85 and counts_run_all == [5, 6, 7] and diag_run_all == (False, [1, 2, 3, 4])

print('\n-- Asserts for statements the page makes about the language (Dec 2026) --')
try:
    exec(compile(src, '<script>', 'exec'), {})
    raise RuntimeError('compiled')
except SyntaxError as e:
    assert e.lineno == 2 and e.msg == "'(' was never closed"
assert ins == ['RESUME', 'LOAD_FAST_LOAD_FAST', 'BINARY_OP', 'LOAD_CONST', 'BINARY_OP', 'RETURN_VALUE']
a2 = [120, 135]
b2 = a2
b2.append(150)
assert a2 == [120, 135, 150] and a2 is b2
b2 = b2 + [160]
assert a2 == [120, 135, 150] and a2 is not b2
try:
    "120" + 1
except TypeError as e:
    print('TypeError:', e)
    assert str(e) == 'can only concatenate str (not "int") to str'
try:
    compile('print x\n', '<python 2 print>', 'exec')
    raise RuntimeError('compiled')
except SyntaxError as e:
    print('Python 2 print statement under Python 3: SyntaxError:', e.msg)

print('\n-- Fix round (Dec 2026): an edited cell not re-run, and the printed bounds --')
# A clean run A, B, C; then cell B's text is edited (constant changed) and not run again.
ns_edit = {'adults': adults, 'KPA': kpa}
for c in 'ABC':
    exec(cells[c], ns_edit)
edited_doc_B = 'bp["sbp"] = bp["sbp"] / 7.0   # edited after it ran, not re-run'
counts_edit = saved_counts('ABC', 'ABC')       # the edit changes no count
diag_edit = diagnose(counts_edit)
fresh_edit = run_cells({'A': cells['A'], 'B': edited_doc_B, 'C': cells['C']}, 'ABC', 'edited document, fresh kernel')
print('  stored output', ns_edit['result'], '| saved counts', counts_edit, '| out of order, missing:', diag_edit,
      '| fresh run of the edited document', fresh_edit)
assert ns_edit['result'] == 16.85 and counts_edit == [1, 2, 3] and diag_edit == (False, []) and fresh_edit == 18.05
assert round(90 / kpa, 3) == 11.999 and round(180 / kpa, 3) == 23.998
if not os.path.exists(py311):
    print('  no Python 3.11 interpreter here: the 3.11.0 sum and bytecode asserts were skipped')
