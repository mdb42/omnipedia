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

print('\n== Clearing the denominators 2, 4, 8: 8a = b (8q) + 8r in Z[x]')
q8, r8 = scal(QQ, 8, q), scal(QQ, 8, r)
print('  8q =', fmt(q8), ' 8r =', fmt(r8), ' check 8a == b(8q) + 8r:',
      add(QQ, mul(QQ, b, q8), r8) == scal(QQ, 8, a))
# For odd n, 8 is a unit mod n; multiplying by 8^{-1} gives the division in Z_n[x]
for n in (7, 15):
    Kn = Zmod(n)
    i8 = pow(8, -1, n)
    qn, rn = divmod_poly(Kn, P(Kn, a), P(Kn, b))
    print(f'  Z_{n}: 8^-1 = {i8}; division gives q = {fmt(qn)}, r = {fmt(rn)};',
          'equals 8^-1 times the cleared identity:', qn == scal(Kn, i8, P(Kn, q8)) and rn == scal(Kn, i8, P(Kn, r8)))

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

print('\n== Check questions (pedagogical pass)')
from polyarith import ev  # noqa: E402
# Long division by the monic x^2 + x - 1 takes two steps, not three: the x^0 term of q is 0.
trace = []
qm, rm = divmod_poly(QQ, a, P(QQ, [-1, 1, 1]), trace)
print('  a / (x^2 + x - 1): steps', len(trace), '; q =', fmt(qm), ' r =', fmt(rm),
      '; remainders', [fmt(t[2]) for t in trace])
# Law (4) runs one way: x divides f - g but not f (constant term of f is -2).
print('  f - g =', fmt(sub(QQ, f, g)), '; constant term of f:', f[0], '; of g:', g[0])
# Evaluating any Bezout combination at x = 2: g(2) = 0, so d(2) = f(2) u(2).
print('  d(2) =', ev(QQ, d, 2), ' f(2) =', ev(QQ, f, 2), ' g(2) =', ev(QQ, g, 2), ' u(2) =', ev(QQ, u, 2))
u2 = add(QQ, u, P(QQ, [-2, -1, 1]))
print('  second pair: u + (x^2 - x - 2) has u(2) =', ev(QQ, u2, 2))
# x^2 - 2 and g are relatively prime, so x^2 - 2 cannot divide g^2 (cancellation).
w = P(QQ, [-2, 0, 1])
print('  gcd(x^2 - 2, g) =', fmt(gcd(QQ, w, g)[0]), '; g^2 mod (x^2 - 2) =', fmt(divmod_poly(QQ, mul(QQ, g, g), w)[1]))
print('  integers: 1001 mod 19 =', 1001 % 19, '; 13^2 mod 19 =', 13 ** 2 % 19, '; 1001^2 mod 19 =', 1001 ** 2 % 19)

print('\n== Worked problems (reference pass, Nov 2026)')
# Problem 1: divide 3x^2 + 2 by 2x + 3 in Z_5[x].
K5 = Zmod(5)
A, B = [2, 0, 3], [3, 2]
trace = []
q5, r5 = divmod_poly(K5, P(K5, A), P(K5, B), trace)
assert pow(2, -1, 5) == 3
for c, e, rem in trace:
    term = P(K5, [0] * e + [c])
    print(f'  Z_5[x]: quotient term {fmt(term)}; subtract {fmt(mul(K5, term, P(K5, B)))}; left {fmt(rem) or 0}')
assert q5 == (4, 4) and r5 == () and len(trace) == 2
assert trace[0][2] == (2, 3)                       # after step 1 the remainder is 3x + 2
assert mul(K5, P(K5, B), q5) == P(K5, A)
print('  Z_5[x]: q =', fmt(q5), ', r = 0; (2x + 3)(4x + 4) =', fmt(mul(K5, P(K5, B), q5)))
pz = mul(ZZ, P(ZZ, B), P(ZZ, [4, 4]))
assert pz == (12, 20, 8) and sub(ZZ, pz, P(ZZ, A)) == (10, 20, 5)
print('  Z[x]: (2x + 3)(4x + 4) =', fmt(pz), '; minus (3x^2 + 2) =', fmt(sub(ZZ, pz, P(ZZ, A))), '= 5(x^2 + 4x + 2)')
# no division in Z[x]: 2c = 3 has no integer solution; brute force over small q = cx + d and constants r
assert not [(c, d, r) for c in range(-20, 21) for d in range(-20, 21) for r in range(-60, 61)
            if add(ZZ, mul(ZZ, P(ZZ, B), P(ZZ, [d, c])), P(ZZ, [r])) == P(ZZ, A)]
print('  Z[x]: no q = cx + d, r constant with |c|, |d| <= 20, |r| <= 60 gives 3x^2 + 2 = (2x + 3)q + r: True')
trace = []
qq, rq = divmod_poly(QQ, P(QQ, A), P(QQ, B), trace)
assert qq == (Fraction(-9, 4), Fraction(3, 2)) and rq == (Fraction(35, 4),)
assert trace[0][2] == (2, Fraction(-9, 2))         # after step 1: -(9/2)x + 2
print('  Q[x]: q =', fmt(qq), ', r =', fmt(rq), '; remainders', [fmt(t[2]) for t in trace])
assert add(ZZ, mul(ZZ, P(ZZ, B), P(ZZ, [-9, 6])), P(ZZ, [35])) == scal(ZZ, 4, P(ZZ, A))
print('  Z[x]: 4(3x^2 + 2) = (2x + 3)(6x - 9) + 35: True')
assert P(K5, [-9, 6]) == (1, 1) and 35 % 5 == 0 and pow(4, -1, 5) == 4 and scal(K5, 4, P(K5, [-9, 6])) == q5
# primes p for which 2x + 3 divides 3x^2 + 2 in Z_p[x]
good = []
for p in [n for n in range(2, 200) if all(n % d for d in range(2, int(n ** 0.5) + 1))]:
    Kp = Zmod(p)
    qp, rp = divmod_poly(Kp, P(Kp, A), P(Kp, B))
    if p > 2:
        assert rp == P(Kp, [pow(4, -1, p) * 35]) and qp == scal(Kp, pow(4, -1, p), P(Kp, [-9, 6]))
    if not rp:
        good.append(p)
assert good == [2, 5, 7]
K7 = Zmod(7)
assert pow(4, -1, 7) == 2 and divmod_poly(K7, P(K7, A), P(K7, B)) == ((3, 5), ())
assert mul(ZZ, P(ZZ, B), P(ZZ, [3, 5])) == (9, 21, 10)
print('  primes p < 200 with 2x + 3 dividing 3x^2 + 2 in Z_p[x]:', good, '; in Z_7[x] the quotient is', fmt(P(K7, [3, 5])))
# Steps written out in the reference pass
assert (1729 + 1001) % 10 == 0 and 1001 == 19 * 52 + 13
s2 = math.sqrt(2)
assert abs((s2 ** 4 - 2 * s2 ** 2 - 3 * s2 - 2) - (-2 - 3 * s2)) < 1e-12
assert abs((s2 ** 4 - 2 * s2 ** 2 + 3 * s2 - 2) - (-2 + 3 * s2)) < 1e-12
assert sub(QQ, P(QQ, a), mul(QQ, P(QQ, [0, 0, 1]), P(QQ, [-1, 1, 1]))) == P(QQ, [3, -1, 1, 1])
print('  1729 + 1001 = 2730; 1001 = 19 * 52 + 13; g(+-sqrt 2) = -2 -+ 3 sqrt 2; a - x^2(x^2 + x - 1) = x^3 + x^2 - x + 3: True')

print('\n== Independent review (Nov 2026): the cleared identity modulo odd n > 1')
for n in range(3, 100, 2):
    Kn = Zmod(n)
    assert math.gcd(2, n) == 1 == math.gcd(8, n)
    qn, rn = divmod_poly(Kn, P(Kn, a), P(Kn, b))
    assert deg(rn) == 1 and qn == scal(Kn, pow(8, -1, n), P(Kn, q8)) and rn == scal(Kn, pow(8, -1, n), P(Kn, r8))
assert P(Zmod(1), b) == ()
print('  odd n from 3 to 99: 2 and 8 are units, the remainder has degree 1; in Z_1[x] the divisor is 0: True')
