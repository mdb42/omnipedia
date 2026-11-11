"""Every computed example in the wiki article "Polynomial Division over a Field"
(app/content/wiki/polynomial-division-algorithm.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). The running pair for the greatest common
divisor is f = x^4 + x^3 - x^2 - 2x - 2 and g = x^4 - 2x^2 - 3x - 2 in Q[x].

Run with the system Python:
    python tools/experiments/abstract-algebra/polynomial-division-algorithm.py
"""
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import (P, QQ, ZZ, Zmod, add, mul, sub, scal, deg, fmt, divmod_poly,  # noqa: E402
                       euclid, gcd, monic, all_monic)

print('== Long division of a = x^4 + 2x^3 - x + 3 by b = 2x^2 + x - 1 in Q[x]')
a, b = P(QQ, [3, -1, 0, 2, 1]), P(QQ, [-1, 1, 2])
trace = []
q, r = divmod_poly(QQ, a, b, trace)
for c, e, rem in trace:
    term = P(QQ, [0] * e + [c])
    print(f'  quotient term {fmt(term)}: subtract ({fmt(term)})({fmt(b)}) = {fmt(mul(QQ, term, b))}; left {fmt(rem)}')
print('  q =', fmt(q), ' r =', fmt(r))
print('  check b q + r == a:', add(QQ, mul(QQ, b, q), r) == a)

print('\n== The same division in Z_7[x] (2^{-1} = 4)')
K7 = Zmod(7)
q7, r7 = divmod_poly(K7, P(K7, a), P(K7, b))
print('  q =', fmt(q7), ' r =', fmt(r7))
print('  reduction of the rational answer mod 7: q ->', fmt(P(K7, q)), ' r ->', fmt(P(K7, r)))
print('  check:', add(K7, mul(K7, P(K7, b), q7), r7) == P(K7, a))

print('\n== In Z[x] the division is impossible: leading coefficient 1 = 2 * (leading coefficient of q) has no solution')
try:
    divmod_poly(ZZ, P(ZZ, [3, -1, 0, 2, 1]), P(ZZ, [-1, 1, 2]))
except ZeroDivisionError as e:
    print('  ', e)
print('  dividing by the monic x^2 + x - 1 in Z[x] works:',
      [fmt(t) for t in divmod_poly(ZZ, P(ZZ, [3, -1, 0, 2, 1]), P(ZZ, [-1, 1, 1]))])

print('\n== Uniqueness: other pairs (q, a - bq) never have deg < 2; e.g. q + 1, q - x')
for alt in (add(QQ, q, P(QQ, [1])), sub(QQ, q, P(QQ, [0, 1]))):
    print('  q* =', fmt(alt), ' a - b q* =', fmt(sub(QQ, a, mul(QQ, b, alt))))

print('\n== Divisibility and associates in Q[x]')
h = P(QQ, [1, 1, 1])
print('  x^2 + x + 1 divides f:', not divmod_poly(QQ, P(QQ, [-2, -2, -1, 1, 1]), h)[1],
      '; f / (x^2+x+1) =', fmt(divmod_poly(QQ, P(QQ, [-2, -2, -1, 1, 1]), h)[0]))
print('  so does 3x^2 + 3x + 3:', not divmod_poly(QQ, P(QQ, [-2, -2, -1, 1, 1]), scal(QQ, 3, h))[1],
      '; quotient', fmt(divmod_poly(QQ, P(QQ, [-2, -2, -1, 1, 1]), scal(QQ, 3, h))[0]))

print('\n== The Euclidean algorithm on f and g in Q[x]')
f = P(QQ, [-2, -2, -1, 1, 1])
g = P(QQ, [-2, -3, -2, 0, 1])
print('  f =', fmt(f), '=', fmt(P(QQ, [-2, 0, 1])), '*', fmt(h))
print('  g =', fmt(g), '= (x - 2)(x + 1)(x^2 + x + 1):',
      mul(QQ, mul(QQ, P(QQ, [-2, 1]), P(QQ, [1, 1])), h) == g)
rows = euclid(QQ, f, g)
for i, (ri, si, ti, qi) in enumerate(rows):
    print(f'  i={i}: r = {fmt(ri):26s} s = {fmt(si):22s} t = {fmt(ti):18s} q = {fmt(qi) if qi else ""}')
print('  division equations:')
for i in range(1, len(rows) - 1):
    print(f'    {fmt(rows[i - 1][0])} = ({fmt(rows[i][0])})({fmt(rows[i][3])}) + ({fmt(rows[i + 1][0])})')
d, u, v = gcd(QQ, f, g)
print('  gcd =', fmt(d), ' u =', fmt(u), ' v =', fmt(v))
print('  check f u + g v == gcd:', add(QQ, mul(QQ, f, u), mul(QQ, g, v)) == d)
last = rows[-1]
print('  last row (remainder 0): f s + g t = 0 with s =', fmt(last[1]), ', t =', fmt(last[2]),
      ':', add(QQ, mul(QQ, f, last[1]), mul(QQ, g, last[2])) == ())
print('  g / gcd =', fmt(divmod_poly(QQ, g, d)[0]), ', f / gcd =', fmt(divmod_poly(QQ, f, d)[0]))
print('  another Bezout pair: u + (g/d) k, v - (f/d) k with k = 1:',
      fmt(add(QQ, u, divmod_poly(QQ, g, d)[0])), '|', fmt(sub(QQ, v, divmod_poly(QQ, f, d)[0])))
u2, v2 = add(QQ, u, divmod_poly(QQ, g, d)[0]), sub(QQ, v, divmod_poly(QQ, f, d)[0])
print('    check:', add(QQ, mul(QQ, f, u2), mul(QQ, g, v2)) == d)

print('\n== Back-substitution, step by step')
r2, r3 = rows[2][0], rows[3][0]
print('  r2 = f - g        =', fmt(sub(QQ, f, g)))
print('  r3 = g - (x - 1) r2 =', fmt(sub(QQ, g, mul(QQ, P(QQ, [-1, 1]), r2))))
print('  r3 = g - (x - 1)(f - g) = -(x - 1) f + x g:',
      add(QQ, mul(QQ, P(QQ, [1, -1]), f), mul(QQ, P(QQ, [0, 1]), g)) == r3)
print('  divide by -2: gcd = ((x - 1)/2) f - (x/2) g')

print('\n== The common divisors of f and g in Q[x], from the factorizations')
print('  monic irreducible factors: f = (x^2 - 2)(x^2 + x + 1), g = (x - 2)(x + 1)(x^2 + x + 1)')
print('  monic common divisors: 1 and x^2 + x + 1 (from the factorizations; checked by division):',
      not divmod_poly(QQ, g, h)[1] and bool(divmod_poly(QQ, f, P(QQ, [-2, 1]))[1])
      and bool(divmod_poly(QQ, f, P(QQ, [1, 1]))[1]))

print('\n== The same pair reduced modulo small primes')
for p in (2, 3, 5, 7, 11, 13):
    K = Zmod(p)
    dp = gcd(K, P(K, f), P(K, g))[0]
    print(f'  mod {p}: gcd = {fmt(dp)}')
K2 = Zmod(2)
print('  mod 2: f =', fmt(P(K2, f)), ', g =', fmt(P(K2, g)))

print('\n== Field extension does not change the gcd: Euclid over Q stays inside Q, and over R the')
print('   same divisions are valid; numerically, x^2 + x + 1 has no real roots, x^2 - 2 has roots +-sqrt 2:')
import math  # noqa: E402
for c in (math.sqrt(2), -math.sqrt(2)):
    gv = c ** 4 - 2 * c ** 2 - 3 * c - 2
    print(f'  g({c:+.6f}) = {gv:.6f}  (nonzero, so x -+ sqrt 2 does not divide g)')

print('\n== Relatively prime polynomials and cancellation')
m = P(QQ, [-2, 0, 1])
dd, uu, vv = gcd(QQ, m, g)
print('  gcd(x^2 - 2, g) =', fmt(dd), '; (x^2 - 2) u + g v = 1 with u =', fmt(uu), ', v =', fmt(vv))
print('  check:', add(QQ, mul(QQ, m, uu), mul(QQ, g, vv)) == dd)
print('  without coprimality: f divides g (x^2 - 2) =', fmt(mul(QQ, g, m)), ':',
      not divmod_poly(QQ, mul(QQ, g, m), f)[1], '; quotient', fmt(divmod_poly(QQ, mul(QQ, g, m), f)[0]))
print('  but f divides neither g nor x^2 - 2:', bool(divmod_poly(QQ, g, f)[1]), bool(divmod_poly(QQ, m, f)[1]))

print('\n== Number of divisions over all monic pairs of degree 4, 3 in Z_3[x]')
K3 = Zmod(3)
steps = {}
for A in all_monic(K3, 4):
    for B in all_monic(K3, 3):
        n = len(euclid(K3, A, B)) - 2
        steps[n] = steps.get(n, 0) + 1
print('  divisions needed -> number of pairs:', dict(sorted(steps.items())))
