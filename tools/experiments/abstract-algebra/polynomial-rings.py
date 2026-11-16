"""Every computed example in the wiki article "Polynomial Rings"
(app/content/wiki/polynomial-rings.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). Polynomials are tuples of coefficients
from the constant term up.

Run with the system Python:
    python tools/experiments/abstract-algebra/polynomial-rings.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import P, QQ, ZZ, Zmod, add, mul, sub, deg, ev, fmt  # noqa: E402

print('== Polynomials as sequences: 5 - x + 2x^3 is (5, -1, 0, 2, 0, 0, ...)')
f = P(ZZ, [5, -1, 0, 2])
print('  coefficients:', list(f) + [0, 0], '...  =', fmt(f))
x = P(ZZ, [0, 1])
print('  x = (0, 1, 0, ...); x * x =', mul(ZZ, x, x), '; x^3 =', mul(ZZ, x, mul(ZZ, x, x)))

print('\n== The convolution rule on (1 - 3x + x^2)(2 + x + 4x^2) in Z[x]')
a, b = P(ZZ, [1, -3, 1]), P(ZZ, [2, 1, 4])
for k in range(5):
    terms = [(i, k - i) for i in range(k + 1) if i < len(a) and k - i < len(b)]
    print(f'  c_{k} =', ' + '.join(f'({a[i]})({b[j]})' for i, j in terms), '=', sum(a[i] * b[j] for i, j in terms))
print('  product:', fmt(mul(ZZ, a, b)))

print('\n== Ring axioms in Z_3[x], exhaustively over all polynomials of degree at most 2')
K = Zmod(3)
polys = [P(K, c) for c in product(range(3), repeat=3)]
ok = True
for p, q, r in product(polys, repeat=3):
    ok &= mul(K, mul(K, p, q), r) == mul(K, p, mul(K, q, r))
    ok &= mul(K, p, add(K, q, r)) == add(K, mul(K, p, q), mul(K, p, r))
    ok &= add(K, add(K, p, q), r) == add(K, p, add(K, q, r))
for p, q in product(polys, repeat=2):
    ok &= mul(K, p, q) == mul(K, q, p) and add(K, p, q) == add(K, q, p)
print(f'  {len(polys)} polynomials, {len(polys) ** 3} triples: associative, distributive, commutative: {ok}')

print('\n== The same two polynomials multiplied in Z[x] and in Z_12[x]')
f, g = [1, 2, 0, 3], [1, 5, 4]           # f = 3x^3 + 2x + 1, g = 4x^2 + 5x + 1
pz = mul(ZZ, P(ZZ, f), P(ZZ, g))
K12 = Zmod(12)
p12 = mul(K12, P(K12, f), P(K12, g))
print('  f =', fmt(P(ZZ, f)), ' g =', fmt(P(ZZ, g)))
print('  in Z[x]:   fg =', fmt(pz), ' degree', deg(pz))
print('  in Z_12[x]: fg =', fmt(p12), ' degree', deg(p12), ' (3 * 4 = 12 = 0)')
print('  zero divisors as polynomials in Z_12[x]: (3x)(4x^2 + 8) =', fmt(mul(K12, P(K12, [0, 3]), P(K12, [8, 0, 4]))))

print('\n== Units: in Z_12[x], 5 + 6x is a unit, its own inverse')
print('  (5 + 6x)^2 in Z_12[x] =', fmt(mul(K12, P(K12, [5, 6]), P(K12, [5, 6]))), ' (25 = 1, 60 = 36 = 0 in Z_12)')
print('  in Z[x]: (5 + 6x)^2 =', fmt(mul(ZZ, P(ZZ, [5, 6]), P(ZZ, [5, 6]))))
# search: inverses of 5 + 6x in Z_12[x] of degree at most 2
inv = [c for c in product(range(12), repeat=3) if mul(K12, P(K12, [5, 6]), P(K12, c)) == (1,)]
print('  inverses of degree <= 2 found by search:', [fmt(P(K12, c)) for c in inv])

print('\n== Power series: the inverse of 1 - 2x in Z[[x]] is 1 + 2x + 4x^2 + 8x^3 + ...')
N = 8
ser = P(ZZ, [2 ** k for k in range(N)])
prod = mul(ZZ, P(ZZ, [1, -2]), ser)
print('  (1 - 2x)(1 + 2x + ... + 2^7 x^7) =', fmt(prod), ' (truncation leaves only -2^8 x^8)')

print('\n== Evaluation respects + and * (commutative coefficients): f = x^2 - 3x + 1, g = 2x + 5 at c = 4')
f, g, c = P(ZZ, [1, -3, 1]), P(ZZ, [5, 2]), 4
print('  f(4) =', ev(ZZ, f, c), ' g(4) =', ev(ZZ, g, c), ' (f + g)(4) =', ev(ZZ, add(ZZ, f, g), c),
      ' (fg)(4) =', ev(ZZ, mul(ZZ, f, g), c), ' f(4) g(4) =', ev(ZZ, f, c) * ev(ZZ, g, c))

print('\n== Evaluation with noncommuting coefficients: f(x) = x and the constant g(x) = A in M_2(R)[x], at x = B')
A = ((0, 1), (0, 0))
B = ((0, 0), (1, 0))


def mm(X, Y):
    return tuple(tuple(sum(X[i][k] * Y[k][j] for k in range(2)) for j in range(2)) for i in range(2))


# In M_2(R)[x] the indeterminate commutes with every coefficient, so fg = xA = Ax, whose value
# at B (coefficients written on the left) is AB, while the product of the values is f(B) g(B) = BA.
print('  (fg)(B) = A B =', mm(A, B))
print('  f(B) g(B) = B A =', mm(B, A))

print('\n== Different polynomials, same function: x^6 and x^2 over Z_5')
K5 = Zmod(5)
x6, x2 = P(K5, [0] * 6 + [1]), P(K5, [0, 0, 1])
print('  values of x^2 at 0..4:', [ev(K5, x2, a) for a in range(5)])
print('  values of x^6 at 0..4:', [ev(K5, x6, a) for a in range(5)])
print('  c^4 for c = 1..4:', [ev(K5, P(K5, [0] * 4 + [1]), a) for a in range(1, 5)])
print('  x^6 - x^2 =', fmt(sub(K5, x6, x2)), '; values at 0..4:', [ev(K5, sub(K5, x6, x2), a) for a in range(5)])
print('  number of functions Z_5 -> Z_5:', 5 ** 5)
print('  over Q, x^6 and x^2 at 2:', ev(QQ, P(QQ, [0] * 6 + [1]), 2), ev(QQ, P(QQ, [0, 0, 1]), 2))

print('\n== Two variables: (x + y)^3 in Z[x][y] and in Z_3[x][y]')
# represent a polynomial in y with coefficients in Z[x] as a dict {(i, j): coefficient of x^i y^j}


def mul2(p, q, n=None):
    out = {}
    for (i, j), a in p.items():
        for (k, l), b in q.items():
            out[(i + k, j + l)] = out.get((i + k, j + l), 0) + a * b
    if n:
        out = {e: v % n for e, v in out.items()}
    return {e: v for e, v in out.items() if v}


s = {(1, 0): 1, (0, 1): 1}
cube = mul2(mul2(s, s), s)
cube3 = mul2(mul2(s, s, 3), s, 3)
print('  Z:  ', sorted(cube.items(), key=lambda t: -t[0][0]))
print('  Z_3:', sorted(cube3.items(), key=lambda t: -t[0][0]))

print('\n== Check questions (pedagogical pass)')
# Degree: a unit leading coefficient never lets the degree drop, a zero divisor can.
print('  5c mod 12 for c = 1..11:', [5 * c % 12 for c in range(1, 12)], ' (never 0; 5 * 5 = 25 = 1 mod 12)')
print('  4c mod 12 for c = 1..11:', [4 * c % 12 for c in range(1, 12)], ' (0 at c = 3, 6, 9)')
print('  (5x^2 + 1)(3x + 2) in Z_12[x] =', fmt(mul(K12, P(K12, [1, 0, 5]), P(K12, [2, 3]))))
# Power series: 2 - x has no inverse in Z[[x]] (constant term 2b_0 = 1), but has one in Q[[x]].
from fractions import Fraction  # noqa: E402
inv = [Fraction(1, 2 ** (k + 1)) for k in range(8)]
prod_q = mul(QQ, P(QQ, [2, -1]), P(QQ, inv))
print('  over Q, (2 - x)(1/2 + x/4 + ... + x^7/256) =', fmt(prod_q))
# A polynomial of degree 3 cannot vanish on all five elements of Z_5.
print('  x^3 - x over Z_5, values at 0..4:', [ev(K5, P(K5, [0, -1, 0, 1]), a) for a in range(5)])

print('\n== Worked problems (reference pass, Nov 2026)')
# Problem 1: 1 + 2x is a unit of Z_4[x] and of Z_8[x].
K4, K8 = Zmod(4), Zmod(8)
f4, f8 = P(K4, [1, 2]), P(K8, [1, 2])
assert mul(K4, f4, f4) == (1,)
print('  Z_4[x]: (1 + 2x)(1 + 2x) =', fmt(mul(K4, f4, f4)))
lin4 = [c for c in product(range(4), repeat=2) if mul(K4, f4, P(K4, c)) == (1,)]
assert lin4 == [(1, 2)]
print('  Z_4[x]: inverses a + bx found by search:', [fmt(P(K4, c)) for c in lin4])
lin8 = [c for c in product(range(8), repeat=2) if mul(K8, f8, P(K8, c)) == (1,)]
assert lin8 == [] and 2 * 6 % 8 == 4
print('  Z_8[x]: inverses a + bx found by search:', lin8, ' (2b = 12 = 4, not 0)')
quad8 = [c for c in product(range(8), repeat=3) if mul(K8, f8, P(K8, c)) == (1,)]
assert quad8 == [(1, 6, 4)]
print('  Z_8[x]: inverses a + bx + cx^2 found by search:', [fmt(P(K8, c)) for c in quad8])
assert mul(ZZ, P(ZZ, [1, 2]), P(ZZ, [1, 6, 4])) == (1, 8, 16, 8)
print('  over Z: (1 + 2x)(1 + 6x + 4x^2) =', fmt(mul(ZZ, P(ZZ, [1, 2]), P(ZZ, [1, 6, 4]))), ' (every coefficient but the first is 0 in Z_8)')
# uniqueness of the inverse among all polynomials of degree <= 4 in Z_4[x] and degree <= 3 in Z_8[x]
assert [c for c in product(range(4), repeat=5) if mul(K4, f4, P(K4, c)) == (1,)] == [(1, 2, 0, 0, 0)]
assert [c for c in product(range(8), repeat=4) if mul(K8, f8, P(K8, c)) == (1,)] == [(1, 6, 4, 0)]
print('  the inverse is the only one of degree <= 4 in Z_4[x] and of degree <= 3 in Z_8[x]: True')
assert 2 * 2 % 4 == 0 and 2 * 4 % 8 == 0
# The pattern: in Z_{2^n}[x] the inverse of 1 + 2x is the sum of (-2x)^k for k < n, of degree n - 1.
for n in range(1, 11):
    Kn = Zmod(2 ** n)
    g = P(Kn, [(-2) ** k for k in range(n)])
    assert mul(Kn, P(Kn, [1, 2]), g) == (1,) and deg(g) == n - 1
    if n <= 5:
        print(f'  Z_{2 ** n}[x]: inverse of 1 + 2x is {fmt(g)}')
# over Z the telescoping product is 1 - (-2x)^n
for n in range(1, 11):
    assert mul(ZZ, P(ZZ, [1, 2]), P(ZZ, [(-2) ** k for k in range(n)])) == P(ZZ, [1] + [0] * (n - 1) + [-(-2) ** n])
print('  (1 + 2x) * sum_{k<n} (-2x)^k = 1 - (-2x)^n over Z, and = 1 in Z_{2^n}[x], inverse of degree n - 1, for n = 1..10: True')
# Steps written out in the reference pass: 5c = 0 only for c = 0 in Z_12; x^k and a x^k as sequences.
assert all(5 * c % 12 for c in range(1, 12))
xk = P(ZZ, [1])
for k in range(1, 8):
    xk = mul(ZZ, x, xk)
    assert xk == tuple([0] * k + [1]) and mul(ZZ, P(ZZ, [7]), xk) == tuple([0] * k + [7])
print('  x^k is (0, ..., 0, 1) and 7x^k is (0, ..., 0, 7) with the entry in position k, for k = 1..7: True')
