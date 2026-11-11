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

print('\n== Units: in Z_25[x], 1 + 5x is a unit with inverse 1 + 20x')
K25 = Zmod(25)
print('  (1 + 5x)(1 + 20x) =', fmt(mul(K25, P(K25, [1, 5]), P(K25, [1, 20]))), ' (100 = 0 in Z_25)')
print('  in Z[x]: (1 + 5x)(1 - 5x) =', fmt(mul(ZZ, P(ZZ, [1, 5]), P(ZZ, [1, -5]))))
# search: inverses of 1 + 5x in Z_25[x] of degree at most 2
inv = [c for c in product(range(25), repeat=3) if mul(K25, P(K25, [1, 5]), P(K25, c)) == (1,)]
print('  inverses of degree <= 2 found by search:', [fmt(P(K25, c)) for c in inv])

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

print('\n== A nonzero polynomial that is the zero function: x^5 - x over Z_5')
K5 = Zmod(5)
h = P(K5, [0, -1, 0, 0, 0, 1])
print('  x^5 - x =', fmt(h), '; values at 0..4:', [ev(K5, h, a) for a in range(5)])
print('  number of functions Z_5 -> Z_5:', 5 ** 5)
print('  over Q, x^5 - x at 0, 1, 2, 3:', [ev(QQ, P(QQ, [0, -1, 0, 0, 0, 1]), a) for a in range(4)])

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
