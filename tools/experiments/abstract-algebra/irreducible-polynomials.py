"""Every computed example in the wiki article "Irreducible Polynomials and Roots"
(app/content/wiki/irreducible-polynomials.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). The running example is
f = x^4 + x^3 - x^2 - 2x - 2 = (x^2 - 2)(x^2 + x + 1).

Run with the system Python:
    python tools/experiments/abstract-algebra/irreducible-polynomials.py
"""
import cmath
import math
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import (P, QQ, ZZ, Zmod, add, mul, sub, scal, deg, ev, fmt, divmod_poly,  # noqa: E402
                       roots, is_irreducible_fp, factor_fp, all_monic, power)

F = [-2, -2, -1, 1, 1]
f = P(QQ, F)


def divisors(n):
    return [d for d in range(1, abs(n) + 1) if n % d == 0]


def rational_candidates(c):
    return sorted({Fraction(s * r, t) for r in divisors(c[0]) for t in divisors(c[-1]) for s in (1, -1)})


print('== The running example f =', fmt(f))
print('  (x^2 - 2)(x^2 + x + 1) =', fmt(mul(QQ, P(QQ, [-2, 0, 1]), P(QQ, [1, 1, 1]))))
cands = rational_candidates(F)
print('  rational root candidates r/s with r | -2, s | 1:', [str(c) for c in cands])
print('  values:', {str(c): str(ev(QQ, f, c)) for c in cands})

print('\n== Associates: in Z_7[x], x^2 - 1 = (x - 1)(x + 1) = (3x - 3)(5x + 5)')
K7 = Zmod(7)
print('  (3x - 3)(5x + 5) =', fmt(mul(K7, P(K7, [-3, 3]), P(K7, [5, 5]))), ' (3 * 5 = 15 = 1 in Z_7)')

print('\n== Unique factorization of g = x^4 - 2x^2 - 3x - 2 in Q[x]')
g = P(QQ, [-2, -3, -2, 0, 1])
print('  g(2) =', ev(QQ, g, 2), ' g(-1) =', ev(QQ, g, -1))
q1, r1 = divmod_poly(QQ, g, P(QQ, [-2, 1]))
q2, r2 = divmod_poly(QQ, q1, P(QQ, [1, 1]))
print('  g / (x - 2) =', fmt(q1), 'remainder', fmt(r1), '; then / (x + 1) =', fmt(q2), 'remainder', fmt(r2))
print('  candidates for roots of x^2 + x + 1:', [str(c) for c in rational_candidates([1, 1, 1])],
      'values', [str(ev(QQ, P(QQ, [1, 1, 1]), c)) for c in rational_candidates([1, 1, 1])])

print('\n== Remainder theorem: g divided by x - 3')
q, r = divmod_poly(QQ, g, P(QQ, [-3, 1]))
print('  quotient', fmt(q), ' remainder', fmt(r), ' g(3) =', ev(QQ, g, 3))
print('  synthetic division coefficients (1, 0, -2, -3, -2) at 3:')
acc, row = 0, []
for a in [1, 0, -2, -3, -2]:
    acc = acc * 3 + a
    row.append(acc)
print('  ', row)

print('\n== At most n roots fails without an integral domain: 5x in Z_15, degree 1')
K15 = Zmod(15)
print('  5x =', fmt(P(K15, [0, 5])), ' degree', deg(P(K15, [0, 5])), ' roots:', roots(K15, P(K15, [0, 5])))
print('  the failing step with c = 0, q = 5, d = 3: (3 - 0) * 5 mod 15 =', (3 - 0) * 5 % 15)
print('  over Z_7 (a field) 5x has roots', roots(K7, P(K7, [0, 5])))

print('\n== x^p - x is the product of all x - a over Z_p')
for p in (2, 3, 5, 7, 11, 13):
    K = Zmod(p)
    prod = P(K, [1])
    for a in range(p):
        prod = mul(K, prod, P(K, [-a, 1]))
    target = P(K, [0, -1] + [0] * (p - 2) + [1])
    print(f'  p = {p}: product equals x^{p} - x: {prod == target};  (p-1)! mod p = {math.factorial(p - 1) % p}')
K5 = Zmod(5)
prod = P(QQ, [1])
for a in range(5):
    prod = mul(QQ, prod, P(QQ, [-a, 1]))
print('  over Z, x(x - 1)(x - 2)(x - 3)(x - 4) =', fmt(prod))
print('  reduced mod 5:', fmt(P(K5, prod)))

print('\n== Degree 3: c = 2x^3 + 3x^2 - x + 5 has no rational roots')
C3 = [5, -1, 3, 2]
cc = P(QQ, C3)
cand = rational_candidates(C3)
print('  candidates:', [str(t) for t in cand])
print('  values:', [str(ev(QQ, cc, t)) for t in cand])
print('  real root (numerical):', end=' ')
lo, hi = -3.0, 0.0
for _ in range(80):
    mid = (lo + hi) / 2
    if (2 * mid ** 3 + 3 * mid ** 2 - mid + 5) > 0:
        hi = mid
    else:
        lo = mid
print(f'{lo:.6f}')

print('\n== Degree 3 over Z_11: x^3 + 2x^2 + 4')
K11 = Zmod(11)
cub = P(K11, [4, 0, 2, 1])
print('  values at 0..10:', [ev(K11, cub, a) for a in range(11)], ' roots:', roots(K11, cub))
print('  irreducible by trial division:', is_irreducible_fp(K11, cub))

print('\n== Degree 4 with no roots can still factor: f over Q (above); also no roots of f mod 11 yet it factors')
print('  roots of f mod 11:', roots(K11, P(K11, F)), ' factors:', [fmt(t) for t in factor_fp(K11, P(K11, F))])

print('\n== f across fields')
for p in (2, 3, 5, 7, 11, 13, 17, 19, 23):
    K = Zmod(p)
    fac = factor_fp(K, P(K, F))
    print(f'  Z_{p}: ' + ' * '.join(f'({fmt(t)})' for t in fac))
print('  sqrt 2 =', math.sqrt(2))
for z in (complex(-0.5, math.sqrt(3) / 2), complex(-0.5, -math.sqrt(3) / 2), math.sqrt(2), -math.sqrt(2)):
    val = sum(c * z ** i for i, c in enumerate(F))
    print(f'  f({z:.6f}) = {abs(val):.2e} in absolute value')
print('  squares mod p of 2 and of -3 (x^2 - 2 splits iff 2 is a square; x^2 + x + 1 iff -3 is, p odd, p != 3):')
for p in (5, 7, 11, 13, 17, 19, 23):
    sq = {a * a % p for a in range(p)}
    print(f'    p = {p}: 2 square {2 % p in sq}, -3 square {(-3) % p in sq}')

print('\n== Gauss: clearing denominators in a rational factorization of f')
A = P(QQ, [Fraction(-4, 3), 0, Fraction(2, 3)])
B = P(QQ, [Fraction(3, 2), Fraction(3, 2), Fraction(3, 2)])
print('  (2/3 x^2 - 4/3)(3/2 x^2 + 3/2 x + 3/2) =', fmt(mul(QQ, A, B)), ' equals f:', mul(QQ, A, B) == f)
print('  multiply out denominators: 6 f =', fmt(mul(QQ, scal(QQ, 3, A), scal(QQ, 2, B))),
      '= (2x^2 - 4)(3x^2 + 3x + 3)')
print('  the prime 2 divides every coefficient of 2x^2 - 4; the prime 3 of 3x^2 + 3x + 3; cancel them')

print('\n== Rational root test is necessary-only: 2x^2 - 3x - 2 = (2x + 1)(x - 2)')
print('  roots', [str(t) for t in rational_candidates([-2, -3, 2]) if ev(QQ, P(QQ, [-2, -3, 2]), t) == 0])

print('\n== k = x^4 + 3x^3 + 1')
K2, K3 = Zmod(2), Zmod(3)
k = [1, 0, 0, 3, 1]
print('  k(1) =', ev(QQ, P(QQ, k), 1), ' k(-1) =', ev(QQ, P(QQ, k), -1))
print('  mod 2:', fmt(P(K2, k)), ' irreducible:', is_irreducible_fp(K2, P(K2, k)))
print('    values mod 2 at 0, 1:', [ev(K2, P(K2, k), a) for a in range(2)])
quad = [(a, b, c, d) for a in range(2) for b in range(2) for c in range(2) for d in range(2)
        if mul(K2, P(K2, [b, a, 1]), P(K2, [d, c, 1])) == P(K2, k)]
print('  (x^2 + a x + b)(x^2 + c x + d) = k mod 2 for (a, b, c, d) in Z_2^4:', quad)
print('  mod 3:', fmt(P(K3, k)), ' factors:', [fmt(t) for t in factor_fp(K3, P(K3, k))])

print('\n== Gauss: searching for f = (x^2 + a x + b)(x^2 + c x + d) over Z, b d = -2')
for b, d in ((-2, 1), (2, -1)):
    # a + c = 1 and a d + b c = -2 determine a and c (d != b)
    c = Fraction(-2 - d, b - d)
    a = 1 - c
    ok = a.denominator == 1 and c.denominator == 1 and a * c + b + d == -1
    print(f'  (b, d) = ({b}, {d}): a = {a}, c = {c}; integer and x^2 coefficient matches: {ok}')
print('  (x^2 - 2)(x^2 + x + 1) == f:', mul(QQ, P(QQ, [-2, 0, 1]), P(QQ, [1, 1, 1])) == f)

print('\n== Eisenstein: e = 2x^5 + 9x^3 - 6x + 15 with p = 3')
E = [15, -6, 0, 9, 0, 2]
print('  3 divides', [a for a in E[:-1]], ':', all(a % 3 == 0 for a in E[:-1]), '; 3 does not divide 2; 9 does not divide 15:', 15 % 9 != 0)
print('  e mod 3 =', fmt(P(K3, E)))
for n in (1, 2, 3, 4, 7):
    Xn = [-10] + [0] * (n - 1) + [1]
    print(f'  x^{n} - 10 mod 5 = {fmt(P(Zmod(5), Xn))};  5 | 10, 25 does not divide 10')
print('  f: primes dividing all lower coefficients of f (-2, -2, -1, 1):', [p for p in (2, 3, 5, 7) if all(a % p == 0 for a in F[:-1])])

print('\n== Reduction mod p: m = x^5 - x - 1')
M = [-1, -1, 0, 0, 0, 1]
print('  mod 3:', fmt(P(K3, M)), ' values at 0, 1, 2:', [ev(K3, P(K3, M), a) for a in range(3)])
rems = [divmod_poly(K3, P(K3, M), t)[1] for t in all_monic(K3, 2)]
print('  remainders of m mod 3 on division by each of the 9 monic quadratics; any zero?',
      any(not r for r in rems))
print('  irreducible mod 3:', is_irreducible_fp(K3, P(K3, M)))
print('  mod 2 factors:', [fmt(t) for t in factor_fp(K2, P(K2, M))])
print('  m(1) =', ev(QQ, P(QQ, M), 1), ' m(-1) =', ev(QQ, P(QQ, M), -1))

print('\n== Number of monic irreducible polynomials of degree n over Z_p')
for p in (2, 3):
    K = Zmod(p)
    counts = []
    for n in range(1, 9):
        counts.append(sum(1 for t in all_monic(K, n) if is_irreducible_fp(K, t)))
    print(f'  p = {p}:', counts)
    print('    p^n / n:', [round(p ** n / n, 1) for n in range(1, 9)])
    print('    fraction of monic polys irreducible:', [round(c / p ** n, 3) for n, c in zip(range(1, 9), counts)])

print('\n== Real and complex: odd degree has a real root; conjugate roots')
roots_f = [complex(-0.5, math.sqrt(3) / 2), complex(-0.5, -math.sqrt(3) / 2)]
print('  discriminant of x^2 + x + 1:', 1 - 4)
print('  conjugate of a root is a root:', [abs(sum(c * z.conjugate() ** i for i, c in enumerate(F))) < 1e-12 for z in roots_f])
print('  2x^3 + 3x^2 - x + 5 changes sign: c(-3) =', ev(QQ, cc, -3), ', c(0) =', ev(QQ, cc, 0))

print('\n== Steps written out (reference pass, Nov 2026)')
# This article has no assigned problem; the block checks the claims the reference pass proves in full.
# Horner's rule: the running totals b_n, ..., b_1 are the quotient by x - c and b_0 is the remainder f(c).
import itertools  # noqa: E402
for K, cs in ((ZZ, range(-3, 4)), (Zmod(7), range(7)), (Zmod(15), range(15))):
    for coeffs in itertools.product(range(-2, 3), repeat=4):
        poly = P(K, list(coeffs) + [1])
        for c in cs:
            b = []
            for a_k in reversed(poly):
                b.append(K.norm(a_k + c * (b[-1] if b else 0)))
            quo, rem = divmod_poly(K, poly, P(K, [-c, 1]))
            assert quo == P(K, list(reversed(b[:-1]))) and (rem or (0,)) == (b[-1],) and b[-1] == ev(K, poly, c)
print('  Horner totals give the quotient and remainder by x - c, over Z, Z_7 and Z_15 (625 quartics each): True')
g_int = P(ZZ, [-2, -3, -2, 0, 1])
assert divmod_poly(ZZ, g_int, P(ZZ, [-3, 1])) == ((18, 7, 3, 1), (52,))
# x^2 - 2 splits mod p exactly when 2 is a square; x^2 + x + 1 exactly when -3 is a square (p odd).
for p in [n for n in range(3, 200) if all(n % d for d in range(2, int(n ** 0.5) + 1))]:
    K = Zmod(p)
    squares = {c * c % p for c in range(p)}
    assert bool(roots(K, P(K, [-2, 0, 1]))) == (2 % p in squares)
    assert bool(roots(K, P(K, [1, 1, 1]))) == (-3 % p in squares)
    for s in range(p):
        if s * s % p == -3 % p:
            assert ev(K, P(K, [1, 1, 1]), (s - 1) * pow(2, -1, p)) == 0
print('  x^2 - 2 has a root mod p iff 2 is a square, x^2 + x + 1 iff -3 is a square, odd primes p < 200: True')
pat = {p: (2 % p in {c * c % p for c in range(p)}, -3 % p in {c * c % p for c in range(p)}) for p in (7, 11, 13, 17)}
assert pat == {7: (True, True), 11: (False, False), 13: (False, True), 17: (True, False)}
print('  (2 is a square, -3 is a square) mod 7, 11, 13, 17:', pat)
# Eisenstein's hypotheses force a reducible reduction in degree >= 2: x^4 - 10 mod 5 is x^4.
assert P(Zmod(5), [-10, 0, 0, 0, 1]) == (0, 0, 0, 0, 1) and not is_irreducible_fp(Zmod(5), P(Zmod(5), [0, 0, 0, 0, 1]))
# Wilson: the constant term of prod (x - a), a = 1..p-1, is (-1)^(p-1) (p-1)!, which is -1 mod p.
for p in (2, 3, 5, 7, 11, 13):
    K = Zmod(p)
    h = P(K, [1])
    for a_ in range(1, p):
        h = mul(K, h, P(K, [-a_, 1]))
    assert h[0] == (-1) ** (p - 1) * math.factorial(p - 1) % p == (p - 1) % p
print('  constant term of prod_{a=1}^{p-1} (x - a) is (p-1)! up to sign and equals -1 mod p, p <= 13: True')

print('\n== Independent review (Nov 2026): 0 as a rational root, and the prime 2')
assert ev(QQ, f, 0) == -2 and ev(QQ, P(QQ, [1, 1, 1]), 0) == 1 and ev(QQ, P(QQ, [5, -1, 3, 2]), 0) == 5
assert all(ev(QQ, P(QQ, [a0, 1, 4, 3]), 0) == a0 for a0 in range(-5, 6))
print('  f(0) = -2, (x^2 + x + 1)(0) = 1, c(0) = 5: 0 is a root of none; f(0) is the constant term: True')
assert all(a ** 5 % 3 == a ** 3 * a ** 2 % 3 == a * a ** 2 % 3 == a for a in range(3))
K2 = Zmod(2)
assert -3 % 2 == 1 == 1 * 1 % 2 and roots(K2, P(K2, [1, 1, 1])) == [] and [ev(K2, P(K2, [1, 1, 1]), a) for a in (0, 1)] == [1, 1]
assert P(K2, [-2, 0, 1]) == mul(K2, P(K2, [0, 1]), P(K2, [0, 1]))
print('  mod 2: -3 = 1 is a square, x^2 + x + 1 has no root, x^2 - 2 = x * x: True')
