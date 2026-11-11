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
