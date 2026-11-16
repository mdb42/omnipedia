"""Every computed example in the wiki article "Congruence Modulo an Ideal and Quotient Rings"
(app/content/wiki/quotient-rings.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/quotient-rings.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import ZZ, Zmod, P, divmod_poly, fmt, mul, add, sub  # noqa: E402

F5 = Zmod(5)

F2 = Zmod(2)
M2 = P(F2, [1, 1, 1])
Q2 = P(ZZ, [1, 1, 1])


def cls(f):
    """Representative of f modulo J = (2, x^2 + x + 1): reduce mod 2, then the remainder mod x^2 + x + 1."""
    return divmod_poly(F2, P(F2, list(f)), M2)[1]


print('== Congruence modulo J = (2, x^2 + x + 1) in Z[x]: reduce mod 2, then take the remainder')
for coeffs in ([0, 0, 1], [0, 0, 0, 1], [0, 3, 0, 0, 1], [1, 0, 1], [0, 1, 1]):
    f = P(ZZ, coeffs)
    print(f'  {fmt(f):>14} is congruent to {fmt(cls(f)) or "0"}')
q, r = divmod_poly(ZZ, P(ZZ, [0, 3, 0, 0, 1]), Q2)
print('  x^4 + 3x = (x^2 + x + 1)(' + fmt(q) + ') + ' + fmt(r))
reps = [P(ZZ, [a, b]) for a, b in product(range(2), repeat=2)]
print('  0, 1, x, 1 + x are pairwise incongruent:',
      all(cls(sub(ZZ, s, t)) for s in reps for t in reps if s != t))
print('  (x^2 + 1)(x^2 + x) =', fmt(mul(ZZ, P(ZZ, [1, 0, 1]), P(ZZ, [0, 1, 1]))), '-> congruent to',
      fmt(cls(mul(ZZ, P(ZZ, [1, 0, 1]), P(ZZ, [0, 1, 1])))))


def red(f, m):
    """Class of f in Z[x]/(5, m): reduce coefficients mod 5, then the remainder mod m in Z_5[x]."""
    return divmod_poly(F5, P(F5, list(f)), m)[1]


def pad(f):
    return tuple(list(f) + [0] * (2 - len(f)))


for name, m in (('x^2 - 3', P(F5, [-3, 0, 1])), ('x^2 - 4', P(F5, [-4, 0, 1]))):
    print(f'\n== Z[x]/(5, {name})')
    elems = [P(F5, [a, b]) for a, b in product(range(5), repeat=2)]
    print('  elements a + bx with a, b in 0..4:', len(elems))
    mulq = lambda f, g: red(mul(F5, f, g), m)
    one = P(F5, [1])
    units = [f for f in elems if f and any(mulq(f, g) == one for g in elems)]
    zd = [f for f in elems if f and any(g and not mulq(f, g) for g in elems)]
    print('  nonzero:', len(elems) - 1, ' units:', len(units), ' zero divisors:', len(zd))
    if name == 'x^2 - 3':
        print('  squares in Z_5:', sorted({a * a % 5 for a in range(5)}), '(3 is not one)')
        big = P(ZZ, [-9, 0, 6, 7])
        print('  7x^3 + 6x^2 - 9 reduces to', fmt(red(big, m)))
        print('  (1 + x)(2 + x) =', fmt(mulq(P(F5, [1, 1]), P(F5, [2, 1]))))
        print('  (1 + x)(2 + 3x) =', fmt(mulq(P(F5, [1, 1]), P(F5, [2, 3]))))
        print('  (2 + x)(c + dx) = 1 has solution:', [fmt(g) for g in elems if mulq(P(F5, [2, 1]), g) == one])
        print('  x has order: powers of x until 1:',
              next(k for k in range(1, 25) if red(P(F5, [0] * k + [1]), m) == one))
        def order(f):
            p, k = f, 1
            while p != one:
                p, k = mulq(p, f), k + 1
            return k
        orders = sorted({order(f) for f in units})
        print('  orders of units:', orders, '; elements of order 24:', sum(order(f) == 24 for f in units))
        print('  order of 1 + x:', order(P(F5, [1, 1])), '; order of 2 + x:', order(P(F5, [2, 1])))
    else:
        print('  (x - 2)(x + 2) =', fmt(mulq(P(F5, [-2, 1]), P(F5, [2, 1]))) or '0')
        print('  (x - 2)^2 =', fmt(mulq(P(F5, [-2, 1]), P(F5, [-2, 1]))))
        print('  x^2 = 4 has roots x = 2, 3 and also the classes:',
              [fmt(f) for f in elems if mulq(f, f) == P(F5, [4])])

print('\n== Quotients of Z_45')
n = 45
for d in (1, 3, 5, 9, 15, 45):
    q = d  # Z_45/(d) has d cosets: a + (d), a = 0..d-1
    dom = d > 1 and all((a * b) % d for a in range(1, d) for b in range(1, d))
    print(f'  Z_45/({d % n}): {q} cosets; integral domain: {dom}')
cos = sorted({tuple(sorted((a + k) % n for k in range(0, n, 9))) for a in range(n)})
print('  cosets of (9) =', len(cos), '; e.g. 4 + (9) =', sorted((4 + k) % n for k in range(0, n, 9)))
print('  (15) = {0, 15, 30}: 3 * 5 = 15 lies in it, 3 and 5 do not -> not prime')

print('\n== Checks for the reader')
f = P(ZZ, [0, 1, 0, 0, 0, 1])  # x^5 + x
print('  x^5 + x is congruent modulo J to', fmt(cls(f)))
for coeffs in ([0, 0, 1], [0, 1, 0, 0, 1], [1, 3]):
    print(f'  {fmt(P(ZZ, coeffs))} is congruent to {fmt(cls(P(ZZ, coeffs))) or "0"}; same coset as 1 + x:',
          cls(P(ZZ, coeffs)) == cls(P(ZZ, [1, 1])))
print('  x(1 + x) =', fmt(mul(ZZ, P(ZZ, [0, 1]), P(ZZ, [1, 1]))), '-> congruent to',
      fmt(cls(mul(ZZ, P(ZZ, [0, 1]), P(ZZ, [1, 1])))))
print('  the inverse of x modulo J among 0, 1, x, 1 + x:',
      [fmt(t) for t in reps if cls(mul(ZZ, P(ZZ, [0, 1]), t)) == P(F2, [1])])
m3 = P(F5, [-3, 0, 1])
print('  in Z[x]/(5, x^2 - 3): inverse of x is',
      [fmt(h) for h in (P(F5, [a, b]) for a, b in product(range(5), repeat=2)) if red(mul(F5, P(F5, [0, 1]), h), m3) == P(F5, [1])])
for c in range(1, 5):
    mc = P(F5, [-c, 0, 1])
    els = [P(F5, [a, b]) for a, b in product(range(5), repeat=2)]
    nunits = sum(1 for h in els if h and any(red(mul(F5, h, k), mc) == P(F5, [1]) for k in els))
    print(f'  Z[x]/(5, x^2 - {c}): units {nunits} of 24 nonzero; field: {nunits == 24}')
F3 = Zmod(3)
q = mul(ZZ, P(ZZ, [-1, 1]), P(ZZ, [-1, 1]))
print('  (x - 1)^2 =', fmt(q), '; minus (x^2 + x + 1) =', fmt(add(ZZ, q, P(ZZ, [-1, -1, -1]))))
m = P(F3, [1, 1, 1])
els3 = [P(F3, [a, b]) for a, b in product(range(3), repeat=2)]
nil = [fmt(h) for h in els3 if h and not divmod_poly(F3, mul(F3, h, h), m)[1]]
print('  Z[x]/(3, x^2 + x + 1): nonzero classes with square 0:', nil)
mm = add(ZZ, P(ZZ, [1]), mul(ZZ, P(ZZ, [-1]), mul(ZZ, P(ZZ, [1, 1]), P(ZZ, [2, 3]))))
alt = add(ZZ, mul(ZZ, P(ZZ, [-3]), P(ZZ, [-3, 0, 1])), mul(ZZ, P(ZZ, [-5]), P(ZZ, [2, 1])))
print('  m = 1 - (1 + x)(2 + 3x) =', fmt(mm), '; equals -3(x^2 - 3) - 5(x + 2):', mm == alt)
print('  Z_n, d | n: [a] - [b] in ([d]) exactly when d | a - b, for n = 45 and all d:',
      all(((a - b) % n in {(k * d) % n for k in range(n)}) == ((a - b) % d == 0)
          for d in (1, 3, 5, 9, 15, 45) for a in range(n) for b in range(n)))


print('\n== Worked problems (reference pass, Nov 2026)')
from itertools import combinations


def is_ideal_zn(n, S):
    return bool(S) and all((a - b) % n in S for a in S for b in S) and all(r * a % n in S for r in range(n) for a in S)


def equivalence(n, S):
    rel = lambda a, b: (a - b) % n in S
    R = range(n)
    return (all(rel(a, a) for a in R), all(rel(b, a) for a in R for b in R if rel(a, b)),
            all(rel(a, c) for a in R for b in R if rel(a, b) for c in R if rel(b, c)))


for n in (12, 45):
    ideals_n = [frozenset(k * d % n for k in range(n)) for d in range(1, n + 1) if n % d == 0]
    assert all(is_ideal_zn(n, I) for I in ideals_n)
    assert all(equivalence(n, I) == (True, True, True) for I in ideals_n)
    print(f'  Problem 1: congruence modulo each of the {len(ideals_n)} ideals of Z_{n} is reflexive, symmetric and transitive')
all12 = [frozenset(c) for k in range(1, 13) for c in combinations(range(12), k) if is_ideal_zn(12, frozenset(c))]
assert len(all12) == 6 and all(equivalence(12, I) == (True, True, True) for I in all12)
odd = lambda a: a % 2 == 1
assert not any(odd(a - a) for a in range(-10, 11))
print('  modulo the odd integers no integer is related to itself: a - a = 0 is even')
from fractions import Fraction as Fr
inZ = lambda q: q.denominator == 1
qs = [Fr(a, b) for a in range(-4, 5) for b in (1, 2, 3)]
assert all(inZ(a - a) for a in qs) and all(inZ(b - a) for a in qs for b in qs if inZ(a - b))
assert all(inZ(a - c) for a in qs for b in qs if inZ(a - b) for c in qs if inZ(b - c))
print('  congruence modulo the subring Z of Q is an equivalence relation on a sample of', len(set(qs)), 'rationals')

print('  statement on representatives, used for (5, x^2 - c) and (3, x^2 + x + 1):')
for pp, mcoef in ((5, [-1, 0, 1]), (5, [-2, 0, 1]), (5, [-3, 0, 1]), (5, [-4, 0, 1]), (3, [1, 1, 1])):
    Fp = Zmod(pp)
    mz, mp = P(ZZ, mcoef), P(Fp, mcoef)
    sample = [P(ZZ, list(c)) for c in product(range(-2, 3), repeat=3)]
    ok = True
    for g in sample:
        for h in sample[::7]:
            e = add(ZZ, mul(ZZ, P(ZZ, [pp]), g), mul(ZZ, mz, h))
            if len(e) <= 2:  # an element c + dx of the ideal
                ok = ok and all(c % pp == 0 for c in e)
            ok = ok and not divmod_poly(Fp, P(Fp, list(e)), mp)[1]
    assert ok
    print(f'    ({pp}, {fmt(mz)}): sampled elements reduce to multiples of m, and those of degree < 2 have coefficients divisible by {pp}')
assert all((a * a - 2 * b * b) % 5 for a in range(5) for b in range(5) if (a, b) != (0, 0))
assert all((a * a - 3 * b * b) % 5 for a in range(5) for b in range(5) if (a, b) != (0, 0))
print('  a^2 - 2b^2 and a^2 - 3b^2 are nonzero mod 5 unless a = b = 0')


print('\n== Independent review (Nov 2026)')
assert sorted({a * a % 7 for a in range(7)}) == [0, 1, 2, 4]
assert all((a * a + b * b) % 7 for a in range(7) for b in range(7) if (a, b) != (0, 0))
print('  squares mod 7 are 0, 1, 2, 4; a^2 + b^2 is nonzero mod 7 unless a = b = 0, so Z_7[i] is a field with', 7 * 7, 'elements')
m4 = P(F5, [-4, 0, 1])
els4 = [P(F5, [a, b]) for a, b in product(range(5), repeat=2)]
roots4 = [h for h in els4 if red(mul(F5, h, h), m4) == P(F5, [4])]
zd4 = [h for h in els4 if h and any(k and not red(mul(F5, h, k), m4) for k in els4)]
assert len(els4) == 25 and len(roots4) == 4 and len(zd4) == 8
print('  Z[x]/(5, x^2 - 4): 25 elements, y^2 = 4 has', len(roots4), 'roots, and there are', len(zd4), 'zero divisors')
assert all((a * a - 2 * b * b) % 5 for a in range(5) for b in range(1, 5)) and [a for a in range(5) if a * a % 5 == 0] == [0]
