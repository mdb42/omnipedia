"""Numbers for /library/python-data-types.

Data: the NHANES 2017-2018 adults of exploredata.adults() and the prescription file RXQ_RX_J
(public CDC files, pinned by SHA-256). Integers, booleans, floating point (IEEE 754 binary64),
strings and bytes, the four built-in containers, membership cost and aliasing, all with
plain Python (no NumPy arithmetic). Timings use timeit, take the best of 5 repeats, and are
reported as ratios because absolute times depend on the machine. Deterministic apart from
the timings.

Run: python tools/experiments/data-science/python-data-types.py
"""
import copy
import math
import os
import platform
import sys
import timeit
from collections import Counter
from decimal import Decimal
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exploredata as ed  # noqa: E402

print('Python', platform.python_version(), '|', platform.processor())

print('\n=== Integers ===')
print('2**100 =', 2 ** 100)
print('digits in 100! =', len(str(math.factorial(100))))
print('getsizeof: 1 ->', sys.getsizeof(1), 'bytes; 2**100 ->', sys.getsizeof(2 ** 100), 'bytes')
print('7 // 2 =', 7 // 2, '| -7 // 2 =', -7 // 2, '| 7 / 2 =', 7 / 2, '| -7 % 2 =', -7 % 2)

print('\n=== Booleans are integers ===')
adults = ed.adults()
sbp = [float(v) for v in adults.sbp if v == v]  # v == v is False only for NaN
print('adults', len(adults), '| with a systolic reading', len(sbp))
print('True + True =', True + True, '| isinstance(True, int):', isinstance(True, int))
print('sum(v >= 130 for v in sbp) =', sum(v >= 130 for v in sbp))

print('\n=== Floating point ===')
print('0.1 + 0.2 =', repr(0.1 + 0.2), '| == 0.3:', 0.1 + 0.2 == 0.3)
print('exact value of 0.1:', Decimal(0.1))
print('0.1 as a fraction:', Fraction(0.1))
print('0.1.hex():', (0.1).hex())
fi = sys.float_info
print('epsilon', fi.epsilon, '| max', fi.max, '| min normal', fi.min, '| mant_dig', fi.mant_dig, '| dig', fi.dig)
print('2**53 + 1 == 2**53 as floats:', float(2 ** 53 + 1) == float(2 ** 53))
print('1e16 + 1 - 1e16 =', 1e16 + 1 - 1e16)
print('math.isclose(0.1 + 0.2, 0.3):', math.isclose(0.1 + 0.2, 0.3))
print('sum([0.1] * 10) =', repr(sum([0.1] * 10)), '| math.fsum:', math.fsum([0.1] * 10),
      '(Python 3.12+ sum() uses compensated summation; 3.11 gives 0.9999999999999999)')
acc = 0.0
for _ in range(10):
    acc += 0.1
print('adding 0.1 ten times in a loop:', repr(acc))
print('round(2.675, 2) =', round(2.675, 2), '| Decimal(2.675) =', Decimal(2.675))
print('round(0.5), round(1.5), round(2.5) =', round(0.5), round(1.5), round(2.5))
nan = float('nan')
print('nan == nan:', nan == nan, '| nan in [nan]:', nan in [nan], '| float("nan") in [nan]:', float('nan') in [nan])
s3 = math.fsum(sbp)
print('1/3 printed with 17 significant digits:', f'{1 / 3:.17g}')

print('\n=== Strings and bytes ===')
m = s3 / len(sbp)
n_high = sum(v >= 130 for v in sbp)
print(f'{m:.1f}', '|', f'{len(adults):,}', '|', f'{n_high / len(sbp):.1%}', '|', f'{m=:.2f}')
rx = ed.sd.read_xpt('RXQ_RX_J.xpt').RXDDRUG
first = next(v for v in rx if v)
print('first drug name as read:', repr(first), type(first).__name__)
print("b'MELOXICAM' == 'MELOXICAM':", b'MELOXICAM' == 'MELOXICAM', '| decoded equal:', b'MELOXICAM'.decode('latin-1') == 'MELOXICAM')
word = 'naive'
try:
    word[0] = 'N'
except TypeError as e:
    print('str item assignment ->', type(e).__name__ + ':', e)
print("'café' length", len('café'), '| UTF-8 bytes', len('café'.encode('utf-8')))
print("int('120') + 1 =", int('120') + 1, "| '120' + '1' =", '120' + '1')
try:
    '120' + 1
except TypeError as e:
    print("'120' + 1 ->", type(e).__name__ + ':', e)

print('\n=== Containers ===')
ids = [int(v) for v in adults.seqn]
id_set, id_tuple = set(ids), tuple(ids)
id_dict = dict(zip(ids, (float(v) for v in adults.sbp)))
for name, obj in [('list', ids), ('tuple', id_tuple), ('set', id_set), ('dict', id_dict)]:
    print(f'{name:5s} of {len(obj)} ids: container {sys.getsizeof(obj):,} bytes')
print('one int object:', sys.getsizeof(ids[0]), 'bytes')
absent = 1  # no respondent has number 1, so a list search must scan every element
t_list = min(timeit.repeat(lambda: absent in ids, number=2000, repeat=5)) / 2000
t_set = min(timeit.repeat(lambda: absent in id_set, number=200000, repeat=5)) / 200000
print(f'membership of an absent id: list {t_list * 1e6:.2f} us, set {t_set * 1e9:.1f} ns, ratio {t_list / t_set:,.0f}')
try:
    {[1, 2]: 'x'}
except TypeError as e:
    print('list as dict key ->', type(e).__name__ + ':', e)
try:
    hash((1, [2]))
except TypeError as e:
    print('tuple holding a list ->', type(e).__name__ + ':', e)
d = {'never': 0, 'former': 0}
d['curent'] = 1  # a typo silently adds a key
print('dict after a misspelt key:', d)

print('\n=== Aliasing ===')
grid = [[0] * 3] * 3
grid[0][0] = 1
print('[[0] * 3] * 3 after grid[0][0] = 1:', grid)
grid2 = [[0] * 3 for _ in range(3)]
grid2[0][0] = 1
print('comprehension version:', grid2)
rec = {'seqn': 1, 'readings': [130, 128]}
shallow, deep = copy.copy(rec), copy.deepcopy(rec)
rec['readings'].append(200)
print('shallow copy sees appended reading:', shallow['readings'], '| deep copy:', deep['readings'])
t = (1, [130, 128])
t[1].append(200)
print('tuple holding a list after append:', t)
x = [1, 2]
y = x
x += [3]
print('after x += [3]: y =', y)
u = (1, 2)
v = u
u += (3,)
print('tuple after u += (3,): u =', u, 'v =', v)

print('\n=== Comprehensions ===')
smk = [s for s in adults.smoking if isinstance(s, str)]
counts = Counter(smk)
print('Counter:', dict(counts))
by_hand = {}
for s in smk:
    by_hand[s] = by_hand.get(s, 0) + 1
print('dict by hand equal:', by_hand == dict(counts))
print('distinct race codes:', sorted({int(r) for r in adults.race}))
high = [round(v) for v in sbp if v >= 180]
print('adults with mean systolic >= 180:', len(high))
gen = (v >= 130 for v in sbp)
lst = [v >= 130 for v in sbp]
print('generator object', sys.getsizeof(gen), 'bytes; list', f'{sys.getsizeof(lst):,}', 'bytes')

print('\n== Review pass (Nov 2026)')
import subprocess  # noqa: E402


def half_up(value, places):
    """Exact Fraction rounded half up to the given decimal places, as a string."""
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    return ('-' if k < 0 else '') + (f'{whole}.{part:0{places}d}' if places else f'{whole}')


def round_half_even_int(q):
    """Nearest integer to the Fraction q, ties to even."""
    fl = math.floor(q)
    r = q - fl
    if r > Fraction(1, 2) or (r == Fraction(1, 2) and fl % 2 == 1):
        return fl + 1
    return fl


print('\n-- Worked problem 1: the stored value of 0.1, derived --')
# 2**-4 <= 0.1 < 2**-3, so the exponent is -4 and the 53-bit significand m has
# 2**52 <= m < 2**53 with value m * 2**(-4 - 52) = m / 2**56.
assert Fraction(1, 16) <= Fraction(1, 10) < Fraction(1, 8)
q = Fraction(2 ** 56, 10)
m = round_half_even_int(q)
print('2**56 / 10 =', float(q), '| nearest integer m =', m, '| fractional part', float(q - math.floor(q)))
assert 2 ** 52 <= m < 2 ** 53
assert Fraction(m, 2 ** 56) == Fraction(0.1) == Fraction(3602879701896397, 2 ** 55)
err = Fraction(0.1) - Fraction(1, 10)
print('stored 0.1 minus one tenth =', float(err), '| as a fraction of the spacing 2**-56:', float(err * 2 ** 56))
assert err == Fraction(2, 5) * Fraction(1, 2 ** 56) and math.ulp(0.1) == 2 ** -56
# 2.675 lies in [2, 4): exponent 1, spacing 2**-51
q2 = Fraction(2675, 1000) * 2 ** 51
m2 = round_half_even_int(q2)
assert Fraction(m2, 2 ** 51) == Fraction(2.675) < Fraction(2675, 1000)
print('2.675 * 2**51 has fractional part', float(q2 - math.floor(q2)), '-> rounded down; stored value is below 2.675 by',
      float(Fraction(2675, 1000) - Fraction(2.675)))

print('\n-- Worked problem 2: why 1e16 + 1 - 1e16 is 0 --')
assert 2 ** 53 <= 10 ** 16 < 2 ** 54
assert math.ulp(1e16) == 2.0
# 1e16 + 1 is exactly half-way between 1e16 = 5e15 * 2 and 1e16 + 2 = (5e15 + 1) * 2; ties go to the even significand
assert (5 * 10 ** 15) % 2 == 0
assert 1e16 + 1 == 1e16 and 1e16 + 3 == 1e16 + 4
print('ulp(1e16) =', math.ulp(1e16), '| 1e16 + 1 -> 1e16 (even significand 5e15); 1e16 + 3 -> 1e16 + 4 (5e15 + 2 is even)')

print('\n-- Worked problem 3: round half to even against half up --')
halves = [Fraction(2 * i + 1, 2) for i in range(100)]          # 0.5, 1.5, ..., 99.5
exact_total = sum(halves, Fraction(0))
even_total = sum(round(float(h)) for h in halves)              # Python's round: ties to even (exact halves)
up_total = sum(int(half_up(h, 0)) for h in halves)
print('sum of 0.5, 1.5, ..., 99.5: exact', exact_total, '| rounded half to even', even_total, '| rounded half up', up_total)
assert exact_total == 5000 and even_total == 5000 and up_total == 5050
# two different causes of a "wrong" last digit
print('round(0.125, 2) =', round(0.125, 2), '| half up from the exact value 0.125:', half_up(Fraction(0.125), 2))
assert Fraction(0.125) == Fraction(1, 8) and round(0.125, 2) == 0.12 and half_up(Fraction(1, 8), 2) == '0.13'
print('round(2.675, 2) =', round(2.675, 2), '| half up from the stored value:', half_up(Fraction(2.675), 2),
      '| half up from the decimal 2.675:', half_up(Fraction(2675, 1000), 2))
assert round(2.675, 2) == 2.67 and half_up(Fraction(2.675), 2) == '2.67' and half_up(Fraction(2675, 1000), 2) == '2.68'

print('\n-- Worked problem 4: sum([0.1] * 10) by version --')
exact10 = 10 * Fraction(0.1)
print('exact sum of ten stored 0.1 values:', exact10, '=', float(exact10 - 1), 'above 1')
assert float(exact10) == 1.0 == math.fsum([0.1] * 10)       # the correctly rounded answer is 1.0
assert exact10 - 1 < Fraction(math.ulp(1.0)) / 2            # nearer to 1.0 than to the next float up
loop = 0.0
steps = []
for _ in range(10):
    loop += 0.1
    steps.append(loop)
print('running total in a loop:', [repr(s) for s in steps[-3:]])
assert loop == 1 - 2 ** -53 and repr(loop) == '0.9999999999999999'
assert sum([0.1] * 10) == 1.0   # this interpreter, 3.12 or later
py311 = r'C:/Users/mdelb/AppData/Local/Programs/Python/Python311/python.exe'
if os.path.exists(py311):
    o = subprocess.run([py311, '-I', '-c', 'import sys; print(sys.version.split()[0], repr(sum([0.1] * 10)))'],
                       capture_output=True, text=True).stdout.strip()
    print('Python 3.11 interpreter:', o)
    assert o.endswith('0.9999999999999999')

print('\n-- Review fixes --')


def half_even_error(a, L):
    return sum((Fraction(round(k + 0.5)) - (k + Fraction(1, 2)) for k in range(a, a + L)), Fraction(0))


for a in range(10):
    for L in range(1, 41):
        e = half_even_error(a, L)
        expect = 0 if L % 2 == 0 else (Fraction(-1, 2) if a % 2 == 0 else Fraction(1, 2))
        assert e == expect, (a, L, e)
        assert sum((Fraction(int(half_up(k + Fraction(1, 2), 0))) - (k + Fraction(1, 2)) for k in range(a, a + L)),
                   Fraction(0)) == Fraction(L, 2)
assert half_even_error(0, 3) == Fraction(-1, 2) and half_even_error(0, 100) == 0
print('half-even total error: 0 for even L, -1/2 (a even) or +1/2 (a odd) for odd L; half up L/2: checked a = 0..9, L = 1..40')
slots = (sys.getsizeof(ids) - sys.getsizeof([])) // 8
print('comprehension list of', len(ids), 'ids:', sys.getsizeof(ids), 'bytes =', slots, 'slots; tolist():',
      sys.getsizeof(adults.seqn.astype(int).tolist()), 'bytes')
assert slots == 5888 and sys.getsizeof(lst) == sys.getsizeof(ids) == 47160
assert sys.getsizeof(adults.seqn.astype(int).tolist()) == 44320
