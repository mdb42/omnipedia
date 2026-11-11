"""Every computed example in the wiki article "Groups: Definition and First Examples"
(app/content/wiki/definition-of-a-group.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/definition-of-a-group.py
"""
from cmath import exp, pi
from fractions import Fraction as Fr
from itertools import product
from math import gcd


def is_group(elts, op):
    """Check the four axioms on a finite set by brute force. Returns (closed, assoc, identity, inverses)."""
    closed = all(op(a, b) in elts for a in elts for b in elts)
    assoc = closed and all(op(op(a, b), c) == op(a, op(b, c)) for a in elts for b in elts for c in elts)
    ids = [e for e in elts if all(op(e, a) == a == op(a, e) for a in elts)]
    e = ids[0] if ids else None
    invs = e is not None and all(any(op(a, b) == e == op(b, a) for b in elts) for a in elts)
    return closed, assoc, ids, invs


print('== U(9), the units of Z_9')
U9 = [a for a in range(1, 9) if gcd(a, 9) == 1]
mul9 = lambda a, b: a * b % 9
print('  elements:', U9, ' axioms (closed, associative, identity, inverses):', is_group(U9, mul9))
print('  Cayley table:')
for a in U9:
    print('   ', a, '|', ' '.join(str(mul9(a, b)) for b in U9))
print('  inverses:', {a: next(b for b in U9 if mul9(a, b) == 1) for a in U9})
p, powers = 1, []
for k in range(1, 7):
    p = p * 2 % 9
    powers.append(p)
print('  powers 2^1..2^6 mod 9:', powers)


def order_mult(a, n):
    k, p = 1, a % n
    while p != 1:
        p = p * a % n
        k += 1
    return k


print('  orders of elements of U(9):', {a: order_mult(a, 9) for a in U9})
print('  commutative:', all(mul9(a, b) == mul9(b, a) for a in U9 for b in U9))

print('\n== Z_6 under addition, for comparison of tables')
Z6 = list(range(6))
print('  axioms:', is_group(Z6, lambda a, b: (a + b) % 6))

print('\n== Groups from rings')
Zi_units = [(1, 0), (-1, 0), (0, 1), (0, -1)]
gmul = lambda u, v: (u[0] * v[0] - u[1] * v[1], u[0] * v[1] + u[1] * v[0])
print('  units of Z[i] under multiplication:', is_group(Zi_units, gmul))
Z12 = list(range(1, 12))
print('  nonzero elements of Z_12 under multiplication closed?', all(a * b % 12 for a in Z12 for b in Z12),
      '; 3 * 4 mod 12 =', 3 * 4 % 12)
print('  zero ring {0}: 0 * 0 = 0, and 0 is its own inverse: a group under both operations')
A = ((0, -1), (1, 0))
B = ((1, 0), (0, -1))
mm = lambda X, Y: tuple(tuple(sum(X[i][k] * Y[k][j] for k in range(2)) for j in range(2)) for i in range(2))
det = lambda X: X[0][0] * X[1][1] - X[0][1] * X[1][0]
print('  det A =', det(A), ' det B =', det(B), ' AB =', mm(A, B), ' BA =', mm(B, A))

print('\n== Systems that are not groups')
print('  exponentiation on positive integers: 2^(3^2) =', 2 ** (3 ** 2), ' (2^3)^2 =', (2 ** 3) ** 2)
print('  positive integers under +: no element e with 1 + e = 1 among positive integers')
print('  integers under max: identity would need max(a, e) = a for all a; none exists in Z')

print('\n== A new operation: x * y = x + y + 3xy on the reals other than -1/3')
star = lambda x, y: x + y + 3 * x * y
print('  2 * 3 =', star(2, 3), ' 1 + 3(2 * 3) =', 1 + 3 * star(2, 3), ' (1 + 3*2)(1 + 3*3) =', (1 + 6) * (1 + 9))
print('  inverse of 2 is -2/7:', star(Fr(2), Fr(-2, 7)), star(Fr(-2, 7), Fr(2)))
print('  (-1/3) * y = -1/3 for y = k/5, -20 <= k <= 20:', all(star(Fr(-1, 3), Fr(k, 5)) == Fr(-1, 3) for k in range(-20, 21)))
S = sorted({Fr(a, b) for a in range(-6, 7) for b in range(1, 5)} - {Fr(-1, 3)})
print('  associativity on', len(S) ** 3, 'rational triples:',
      all(star(star(x, y), z) == star(x, star(y, z)) for x in S for y in S for z in S))
print('  closure: x * y = -1/3 never happens for x, y != -1/3 on the sample:', all(star(x, y) != Fr(-1, 3) for x in S for y in S))
print('  (x * y) * z = x + y + z + 3(xy + xz + yz) + 9xyz on the sample:',
      all(star(star(x, y), z) == x + y + z + 3 * (x * y + x * z + y * z) + 9 * x * y * z for x in S for y in S for z in S))
print('  0 is the identity:', all(star(0, x) == x == star(x, 0) for x in S))
print('  inverse -x/(1 + 3x) works and is never -1/3:', all(star(x, -x / (1 + 3 * x)) == 0 and -x / (1 + 3 * x) != Fr(-1, 3) for x in S))

print('\n== Roots of unity')
n = 8
mu = [exp(2j * pi * k / n) for k in range(n)]
close = lambda z, w: abs(z - w) < 1e-12
print('  product of 8th roots of unity w^a w^b = w^(a + b mod 8):',
      all(close(mu[a] * mu[b], mu[(a + b) % n]) for a in range(n) for b in range(n)))
print('  inverse of w^3 is w^5 and equals its complex conjugate:', close(1 / mu[3], mu[5]), close(mu[3].conjugate(), mu[5]))
print('  w = e^(2 pi i/8) =', complex(round(mu[1].real, 6), round(mu[1].imag, 6)), ' = (1 + i)/sqrt 2')

print('\n== Direct product Z_5 x U(9)')
G = list(product(range(5), U9))
op = lambda u, v: ((u[0] + v[0]) % 5, u[1] * v[1] % 9)
print('  axioms:', (lambda r: (r[0], r[1], r[2], r[3]))(is_group(G, op)), ' order:', len(G), '= 5 * 6')
print('  (3, 2)(4, 4) =', op((3, 2), (4, 4)), ' identity (0, 1); inverse of (3, 2):',
      next(v for v in G if op((3, 2), v) == (0, 1)))
print('  commutative:', all(op(u, v) == op(v, u) for u in G for v in G))

print('\n== Orders of elements in familiar groups')
print('  rotation by 45 degrees: order', next(k for k in range(1, 20) if (45 * k) % 360 == 0))
print('  3 in Z_8 (additive): order', next(k for k in range(1, 20) if (3 * k) % 8 == 0),
      ';  2 in Z_8: order', next(k for k in range(1, 20) if (2 * k) % 8 == 0))
print('  -1 in Q^x: order 2; 2 in Q^x has infinite order (2^k > 1 for k >= 1)')
print('  i in Z[i]^x: powers', [gmul_pow for gmul_pow in [(0, 1), gmul((0, 1), (0, 1)), gmul(gmul((0, 1), (0, 1)), (0, 1)),
                                                       gmul(gmul(gmul((0, 1), (0, 1)), (0, 1)), (0, 1))]])
