"""Every computed example in the wiki article "Groups: Definition and First Examples"
(app/content/wiki/definition-of-a-group.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/definition-of-a-group.py
"""
from cmath import exp, pi
from fractions import Fraction as Fr
from itertools import product
from math import gcd, tanh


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
print('  GL_2(R) nonabelian: see subgroups-and-cyclic-groups.py (its center is the scalar matrices)')

print('\n== Systems that are not groups')
print('  exponentiation on positive integers: 2^(3^2) =', 2 ** (3 ** 2), ' (2^3)^2 =', (2 ** 3) ** 2)
print('  even integers under *: 2e = 2 only for e = 1, which is odd:',
      [e for e in range(-50, 51, 2) if 2 * e == 2] == [])
print('  integers under max: identity would need max(a, e) = a for all a; none exists in Z')

print('\n== A new operation: x * y = (x + y)/(1 + xy) on (-1, 1)')
star = lambda x, y: (x + y) / (1 + x * y)
h, t = Fr(1, 2), Fr(1, 3)
print('  1/2 * 1/3 =', star(h, t), ' 1/2 * 1/2 =', star(h, h))
print('  1 - (5/7)^2 =', 1 - star(h, t) ** 2, ' (1 - 1/4)(1 - 1/9)/(1 + 1/6)^2 =', (1 - h * h) * (1 - t * t) / (1 + h * t) ** 2)
S = sorted({Fr(a, b) for b in range(2, 9) for a in range(-b + 1, b)})
print('  closure on', len(S) ** 2, 'pairs:', all(abs(star(x, y)) < 1 for x in S for y in S))
print('  1 - (x*y)^2 = (1-x^2)(1-y^2)/(1+xy)^2:', all(1 - star(x, y) ** 2 == (1 - x * x) * (1 - y * y) / (1 + x * y) ** 2 for x in S for y in S))
print('  associativity on', len(S) ** 3, 'rational triples:',
      all(star(star(x, y), z) == star(x, star(y, z)) == (x + y + z + x * y * z) / (1 + x * y + x * z + y * z) for x in S for y in S for z in S))
print('  0 is the identity:', all(star(0, x) == x == star(x, 0) for x in S), ' inverse is -x:', all(star(x, -x) == 0 for x in S))
p1 = h
pw = [p1]
for _ in range(2):
    pw.append(star(pw[-1], h))
print('  powers of 1/2 under *:', pw, '; tanh(n artanh(1/2)) for n = 1, 2, 3:',
      [round(tanh(k * 0.5 * __import__('math').log(3)), 12) for k in (1, 2, 3)],
      '; light speed: 1 * x = 1 for x = 1/2, -1/3:', star(Fr(1), h), star(Fr(1), -t))
print('  tanh(a + b) = tanh a * tanh b:', all(abs(tanh(a + b) - (tanh(a) + tanh(b)) / (1 + tanh(a) * tanh(b))) < 1e-12 for a in (-2, -0.5, 0.3, 1.7) for b in (-1, 0.2, 2.5)))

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
print('  2 in Q^x has infinite order (2^k > 1 for k >= 1)')
print('  i in Z[i]^x: powers', [gmul_pow for gmul_pow in [(0, 1), gmul((0, 1), (0, 1)), gmul(gmul((0, 1), (0, 1)), (0, 1)),
                                                       gmul(gmul(gmul((0, 1), (0, 1)), (0, 1)), (0, 1))]])

print('\n== Worked problems (reference pass, Nov 2026)')
# Body claims added in the reference pass.
for n_ in range(2, 31):
    nz = list(range(1, n_))
    grp = all(is_group(nz, lambda a, b, n_=n_: a * b % n_)[i] for i in (0, 1, 3)) and is_group(nz, lambda a, b, n_=n_: a * b % n_)[2] == [1]
    prime = all(n_ % d for d in range(2, n_))
    assert grp == prime, n_
print('  nonzero classes of Z_n form a group under multiplication exactly for n prime (n = 2..30): True')
assert all(star(x, y) - y == x * (1 - y * y) / (1 + x * y) for x in S for y in S)
assert all(star(x, y) > y for x in S for y in S if x > 0)
assert all(star(-x, -y) == -star(x, y) for x in S for y in S)
for x in [s_ for s_ in S if s_ > 0][:12]:
    pw_, prev = x, Fr(0)
    for _ in range(12):
        assert pw_ > prev > -1 and pw_ < 1
        prev, pw_ = pw_, star(x, pw_)
print('  velocity group: x*y - y = x(1 - y^2)/(1 + xy); powers of x > 0 increase and stay positive: True')
assert op((1, 1), (3, 2)) == (4, 2) and op((0, 1), (3, 2)) == (3, 2) and op((3, 2), (2, 5)) == (0, 1)
print('  Z_5 x U(9): (1,1)(3,2) = (4,2), identity (0,1), inverse of (3,2) is (2,5)')
# 2 x 2 real inverse formula: A adj(A) = adj(A) A = det(A) I on integer matrices
for a_, b_, c_, d_ in product(range(-2, 3), repeat=4):
    det = a_ * d_ - b_ * c_
    assert (a_ * d_ - b_ * c_, -a_ * b_ + b_ * a_, c_ * d_ - d_ * c_, -c_ * b_ + d_ * a_) == (det, 0, 0, det)
    assert (d_ * a_ - b_ * c_, d_ * b_ - b_ * d_, -c_ * a_ + a_ * c_, -c_ * b_ + a_ * d_) == (det, 0, 0, det)
print('  A A* = A* A = det(A) I for all integer 2 x 2 matrices with entries in -2..2: True')

# Problem 1: GL_2(Z_2)
mm = lambda X, Y: ((X[0] * Y[0] + X[1] * Y[2]) % 2, (X[0] * Y[1] + X[1] * Y[3]) % 2,
                   (X[2] * Y[0] + X[3] * Y[2]) % 2, (X[2] * Y[1] + X[3] * Y[3]) % 2)
M2 = list(product(range(2), repeat=4))  # (a, b, c, d) = rows (a b), (c d)
I2 = (1, 0, 0, 1)
units = [X for X in M2 if any(mm(X, Y) == I2 == mm(Y, X) for Y in M2)]
assert len(M2) == 16 and units == [X for X in M2 if (X[0] * X[3] - X[1] * X[2]) % 2 == 1]
A_, B_, C_, D_, E_ = (1, 1, 0, 1), (1, 0, 1, 1), (0, 1, 1, 0), (1, 1, 1, 0), (0, 1, 1, 1)
assert sorted(units) == sorted([I2, A_, B_, C_, D_, E_])
assert is_group(units, mm) == (True, True, [I2], True)


def order_in(x, mul, e):
    k, p = 1, x
    while p != e:
        p, k = mul(p, x), k + 1
    return k


assert [order_in(X, mm, I2) for X in (I2, A_, B_, C_, D_, E_)] == [1, 2, 2, 2, 3, 3]
assert mm(A_, A_) == I2 and mm(B_, B_) == I2 and mm(C_, C_) == I2
assert mm(D_, D_) == E_ and mm(D_, E_) == I2 and mm(E_, E_) == D_ and mm(E_, D_) == I2
assert mm(A_, B_) == E_ and mm(B_, A_) == D_
print('  Problem 1: GL_2(Z_2) = the 6 matrices of determinant 1 among 16; orders of I, A, B, C, D, E:',
      [order_in(X, mm, I2) for X in (I2, A_, B_, C_, D_, E_)], '; D^2 = E, E^2 = D, AB = E, BA = D')

# Problem 2: Z_10
table = {0: [0], 1: [1, 2, 3, 4, 5, 6, 7, 8, 9, 0], 2: [2, 4, 6, 8, 0], 3: [3, 6, 9, 2, 5, 8, 1, 4, 7, 0],
         4: [4, 8, 2, 6, 0], 5: [5, 0], 6: [6, 2, 8, 4, 0], 7: [7, 4, 1, 8, 5, 2, 9, 6, 3, 0],
         8: [8, 6, 4, 2, 0], 9: [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]}
for a_ in range(10):
    mult, k = [], 1
    while True:
        mult.append(a_ * k % 10)
        if mult[-1] == 0:
            break
        k += 1
    assert mult == table[a_] and len(mult) == 10 // gcd(a_, 10) == order_in(a_, lambda u, v: (u + v) % 10, 0)
ords = [len(table[a_]) for a_ in range(10)]
assert ords == [1, 10, 5, 10, 5, 2, 5, 10, 5, 10]
assert [ords.count(d_) for d_ in (1, 2, 5, 10)] == [1, 1, 4, 4]
print('  Problem 2: orders in Z_10 of 0..9:', ords, '= 10/gcd(a, 10)')

# Problem 3: U(10)
U10 = [a_ for a_ in range(1, 10) if gcd(a_, 10) == 1]
assert U10 == [1, 3, 7, 9] and is_group(U10, lambda u, v: u * v % 10) == (True, True, [1], True)
assert [pow(3, k, 10) for k in (1, 2, 3, 4)] == [3, 9, 7, 1] and [pow(7, k, 10) for k in (1, 2, 3, 4)] == [7, 9, 3, 1]
assert pow(9, 2, 10) == 1
assert [order_mult(a_, 10) for a_ in U10] == [1, 4, 4, 2]
print('  Problem 3: U(10) =', U10, 'orders', [order_mult(a_, 10) for a_ in U10], '; powers of 3:', [pow(3, k, 10) for k in (1, 2, 3, 4)])
# The Cayley table of U(9) printed in the article, checked entry by entry.
page_table = [[1, 2, 4, 5, 7, 8], [2, 4, 8, 1, 5, 7], [4, 8, 7, 2, 1, 5],
              [5, 1, 2, 7, 8, 4], [7, 5, 1, 8, 4, 2], [8, 7, 5, 4, 2, 1]]
assert all(page_table[i][j] == U9[i] * U9[j] % 9 for i in range(6) for j in range(6))
assert all(sorted(row) == U9 for row in page_table) and all(sorted(col) == U9 for col in zip(*page_table))
print('  Cayley table of U(9) as printed in the article: all 36 entries correct, a Latin square')

# Independent review (Nov 2026): a 2 x 2 matrix of determinant 0 has no inverse on either side, by the adjugate
# argument (no product rule for determinants); checked exhaustively over Z_n, n = 2..5, and on integer matrices.
for n_ in range(2, 6):
    Mn = list(product(range(n_), repeat=4))
    mmn = lambda X, Y, n_=n_: ((X[0] * Y[0] + X[1] * Y[2]) % n_, (X[0] * Y[1] + X[1] * Y[3]) % n_,
                               (X[2] * Y[0] + X[3] * Y[2]) % n_, (X[2] * Y[1] + X[3] * Y[3]) % n_)
    for X in Mn:
        adj = (X[3] % n_, -X[1] % n_, -X[2] % n_, X[0] % n_)
        det = (X[0] * X[3] - X[1] * X[2]) % n_
        assert mmn(X, adj) == mmn(adj, X) == (det, 0, 0, det)
        assert (adj == (0, 0, 0, 0)) == (X == (0, 0, 0, 0))
        if det == 0:
            assert not any(mmn(Y, X) == I2 for Y in Mn) and not any(mmn(X, Y) == I2 for Y in Mn)
print('  review: matrices of determinant 0 over Z_n (n = 2..5) have no left or right inverse; A* = 0 only for A = 0: True')
assert all(star(Fr(1), x) == 1 and 1 + x > 0 for x in S + [Fr(1)])
print('  review: on (-1, 1], 1 * x = 1 for every x, so 1 has no inverse: True')
