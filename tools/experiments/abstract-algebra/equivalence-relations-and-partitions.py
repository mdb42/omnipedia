"""Every computed example in the wiki article "Equivalence Relations and Partitions"
(app/content/wiki/equivalence-relations-and-partitions.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/equivalence-relations-and-partitions.py
"""
from fractions import Fraction
from itertools import product
from math import gcd


def num_divisors(n):
    return sum(1 for d in range(1, n + 1) if n % d == 0)


print('== Same number of divisors on S = {1, ..., 12}')
classes = {}
for n in range(1, 13):
    classes.setdefault(num_divisors(n), []).append(n)
for k in sorted(classes):
    print(f'  {k} divisors: {classes[k]}')
print('  number of classes:', len(classes))

print('\n== Pairs (a, b) with b != 0, (a, b) ~ (c, d) iff ad = bc')
pairs = [(a, b) for a in range(-6, 7) for b in range(1, 7)]
rel = lambda p, q: p[0] * q[1] == p[1] * q[0]
for target in ((1, 2), (2, 3), (-1, 3), (0, 1)):
    cls = [p for p in pairs if rel(p, target)]
    print(f'  class of {target} within |a|<=6, 1<=b<=6:', cls)
# exhaustive checks of the three properties on a larger grid (b > 0 and b < 0)
grid = [(a, b) for a in range(-8, 9) for b in range(-8, 9) if b != 0]
print('  reflexive:', all(rel(p, p) for p in grid))
print('  symmetric:', all(rel(q, p) for p in grid for q in grid if rel(p, q)))
print('  transitive:', all(rel(p, r) for p in grid for q in grid if rel(p, q)
                           for r in grid if rel(q, r)))
print('  same class iff same rational number:',
      all(rel(p, q) == (Fraction(*p) == Fraction(*q)) for p in grid for q in grid))
print('  number of classes among pairs with |a|<=6, 1<=b<=6:', len({Fraction(*p) for p in pairs}),
      'of', len(pairs), 'pairs')
# lowest-terms representative: exactly one per class with b > 0 and gcd(a, b) = 1
print('  lowest-terms pairs among them:', sum(1 for a, b in pairs if gcd(a, b) == 1))
# allowing b = 0 breaks transitivity
z = [(1, 0), (0, 0), (0, 1)]
print('  with b = 0 allowed: (1,0)~(0,0):', rel(z[0], z[1]), ' (0,0)~(0,1):', rel(z[1], z[2]),
      ' (1,0)~(0,1):', rel(z[0], z[2]))

print('\n== Relations that fail one property')
R = range(-5, 6)
tests = {
    'x <= y on Z': lambda x, y: x <= y,
    '|x - y| <= 1 on Z': lambda x, y: abs(x - y) <= 1,
    'xy > 0 on Z': lambda x, y: x * y > 0,
}
for name, f in tests.items():
    refl = all(f(x, x) for x in R)
    sym = all(f(y, x) for x in R for y in R if f(x, y))
    tr = all(f(x, z) for x in R for y in R for z in R if f(x, y) and f(y, z))
    print(f'  {name:>16}: reflexive {refl}, symmetric {sym}, transitive {tr}')
print('  |x-y|<=1 witness: 0~1, 1~2, but |0-2| = 2')

print('\n== All relations on a 4-element set')
X = range(4)
cells = [(i, j) for i in X for j in X]
counts = dict(refl=0, sym=0, trans=0, equiv=0)
partitions = set()
for bits in range(1 << 16):
    R4 = {cells[k] for k in range(16) if bits >> k & 1}
    refl = all((i, i) in R4 for i in X)
    sym = all((j, i) in R4 for (i, j) in R4)
    trans = all((i, l) in R4 for (i, j) in R4 for (k, l) in R4 if j == k)
    counts['refl'] += refl
    counts['sym'] += sym
    counts['trans'] += trans
    if refl and sym and trans:
        counts['equiv'] += 1
        blocks = frozenset(frozenset(j for j in X if (i, j) in R4) for i in X)
        partitions.add(blocks)
print('  relations:', 1 << 16, counts)
print('  distinct partitions from the equivalence relations:', len(partitions))


def bell(n):
    """Bell numbers by the Bell triangle."""
    row, out = [1], [1]
    for _ in range(n):
        new = [row[-1]]
        for x in row:
            new.append(new[-1] + x)
        row = new
        out.append(row[0])
    return out


def set_partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for p in set_partitions(rest):
        for i in range(len(p)):
            yield p[:i] + [[first] + p[i]] + p[i + 1:]
        yield [[first]] + p


print('  Bell numbers B_0..B_8:', bell(8))
print('  partitions counted directly for n = 0..6:', [sum(1 for _ in set_partitions(list(range(n)))) for n in range(7)])
by_blocks = {}
for p in set_partitions([1, 2, 3, 4]):
    by_blocks.setdefault(len(p), []).append(p)
print('  partitions of {1,2,3,4} by number of blocks:', {k: len(v) for k, v in sorted(by_blocks.items())})

print('\n== Well-defined and not: functions of a fraction class')
reps = [(2, 3), (4, 6), (-6, -9)]
print('  representatives of 2/3:', reps)
print('  "numerator" gives:', [a for a, b in reps])
print('  sign of a*b gives:', [(a * b > 0) - (a * b < 0) for a, b in reps])
print('  a^2 + b^2 gives:', [a * a + b * b for a, b in reps])
print('  a/b as a real number gives:', [a / b for a, b in reps])

print('\n== The same rule on pairs from Z_21 (second entry nonzero) is not transitive')
n = 21
r21 = lambda p, q: (p[0] * q[1] - p[1] * q[0]) % n == 0
print('  (1,1)~(7,7):', r21((1, 1), (7, 7)), ' (7,7)~(1,4):', r21((7, 7), (1, 4)), ' (1,1)~(1,4):', r21((1, 1), (1, 4)))

print('\n== Checks added in the November 2026 pedagogical pass')
# "Share a prime factor" on integers >= 2: reflexive and symmetric, not transitive.
share = lambda a, b: gcd(a, b) > 1
print('  1001 ~ 1729:', share(1001, 1729), '(gcd', gcd(1001, 1729), ');  1729 ~ 38:', share(1729, 38),
      '(gcd', gcd(1729, 38), ');  1001 ~ 38:', share(1001, 38), '(gcd', gcd(1001, 38), ')')
# The running pair under "same number of divisors".
print('  divisors of 1729 and 1001:', num_divisors(1729), num_divisors(1001))
# Rules on fraction classes: a + b is not well defined; the reciprocal (a, b) -> (b, a) is, for a != 0.
print('  a + b on (1, 2) and (2, 4):', 1 + 2, 2 + 4)
frac_pairs = [(a, b) for a in range(-6, 7) for b in range(-6, 7) if b != 0]
recip_ok = all((b * c == a * d) for (a, b) in frac_pairs for (c, d) in frac_pairs
               if a != 0 and c != 0 and a * d == b * c)
print('  reciprocal well defined on pairs with |a|, |b| <= 6, a != 0:', recip_ok)

print('\n== Worked problems (reference pass, Nov 2026)')
# The course's assignment on 2.1 and 2.2 sets no problem on equivalence relations in general,
# so this article has no worked problems. The block checks the proof steps written out in the pass.
from math import gcd as _gcd


def _prime_factors(n):
    out, p = set(), 2
    while p * p <= n:
        while n % p == 0:
            out.add(p)
            n //= p
        p += 1
    if n > 1:
        out.add(n)
    return out


assert all(_prime_factors(n) for n in range(2, 3000))
print('every integer from 2 to 2999 has a prime factor (sharing a prime factor is reflexive): True')
assert _prime_factors(1001) & _prime_factors(1729) == {7, 13} and _prime_factors(1729) & _prime_factors(38) == {19}
assert not (_prime_factors(1001) & _prime_factors(38))
print('1001 ~ 1729 and 1729 ~ 38 but not 1001 ~ 38: True')
assert sum(1 for d in range(1, 1730) if 1729 % d == 0) == 8 == sum(1 for d in range(1, 1002) if 1001 % d == 0) == (1 + 1) ** 3
print('1729 and 1001 each have (1 + 1)^3 = 8 positive divisors: True')
_pairs = [(c, d) for c in range(-12, 13) for d in range(-12, 13) if d != 0]
for c, d in _pairs:
    if d < 0:
        assert c * (-d) == d * (-c)          # (c, d) ~ (-c, -d)
        c, d = -c, -d
    g = _gcd(c, d)
    assert g > 0 and _gcd(c // g, d // g) == 1 and d // g > 0 and c * (d // g) == d * (c // g)
print('reduction to lowest terms: (c/g, d/g) is equivalent, coprime, positive denominator, for |c|, |d| <= 12: True')
_red = [(a, b) for (a, b) in _pairs if b > 0 and _gcd(a, b) == 1]
assert all((a, b) == (c, d) for (a, b) in _red for (c, d) in _red if a * d == b * c)
print('two equivalent reduced pairs are equal:', True, '(', len(_red), 'reduced pairs )')
assert all(b * d != 0 and (a * d + b * c) * b2 * d2 == (a2 * d2 + b2 * c2) * b * d and (a * c) * (b2 * d2) == (b * d) * (a2 * c2)
           for (a, b) in _pairs[::7] for (a2, b2) in _pairs[::5] if a * b2 == b * a2
           for (c, d) in _pairs[::11] for (c2, d2) in _pairs[::3] if c * d2 == d * c2)
print('sum and product of fractions land in S and are well defined on a sample of pairs: True')

# Applied from the independent review (Nov 2026)
_rel21 = lambda p, q: (p[0] * q[1] - p[1] * q[0]) % 21 == 0
assert _rel21((1, 1), (7, 7)) and _rel21((7, 7), (1, 4)) and not _rel21((1, 1), (1, 4)) and 7 * 4 % 21 == 7
print('cross-multiplication over Z_21: (1,1) ~ (7,7), (7,7) ~ (1,4), but not (1,1) ~ (1,4): True')
assert 1001 == 38 * 26 + 13 and 38 == 13 * 2 + 12 and 13 == 12 * 1 + 1 and 12 == 1 * 12 + 0 and _gcd(1001, 38) == 1
print('gcd(1001, 38) = 1 by the Euclidean algorithm: True')
_fig = [(a, b) for a in range(-6, 7) for b in range(1, 7)]
_reduced = lambda a, b: (a // _gcd(a, b), b // _gcd(a, b))
assert all(_reduced(a, b) in _fig for (a, b) in _fig)
assert len(_fig) == 78 and len({_reduced(a, b) for (a, b) in _fig}) == 47 == sum(1 for (a, b) in _fig if _gcd(a, b) == 1)
print('figure: 78 pairs, every reduced pair is in the figure, 47 classes = 47 reduced pairs: True')
import math as _m2
assert all(abs(_m2.cos(_m2.radians(t)) - 1) > 1e-9 for t in range(-1080, 1081) if t % 360)
assert all(abs(_m2.cos(_m2.radians(t)) - 1) < 1e-12 for t in range(-1080, 1081, 360))
print('cos(t degrees) = 1 only at multiples of 360, for integer t in [-1080, 1080]: True')
