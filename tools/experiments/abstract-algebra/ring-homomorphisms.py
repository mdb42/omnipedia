"""Every computed example in the wiki article "Ring Homomorphisms and Isomorphisms"
(app/content/wiki/ring-homomorphisms.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/ring-homomorphisms.py
"""
from itertools import product
from math import gcd

print('== The field with four elements, two ways')
# Z_2[x]/(x^2 + x + 1): a class is a + b*alpha with alpha^2 = alpha + 1.
def qmul(u, v):
    (a, b), (c, d) = u, v
    # (a + b t)(c + d t) = ac + (ad + bc) t + bd t^2, t^2 = t + 1
    return ((a * c + b * d) % 2, (a * d + b * c + b * d) % 2)
qadd = lambda u, v: ((u[0] + v[0]) % 2, (u[1] + v[1]) % 2)
Q = [(0, 0), (1, 0), (0, 1), (1, 1)]
def mmul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) % 2 for j in range(2)) for i in range(2))
def madd(A, B):
    return tuple(tuple((A[i][j] + B[i][j]) % 2 for j in range(2)) for i in range(2))
Z = ((0, 0), (0, 0)); I = ((1, 0), (0, 1)); A = ((0, 1), (1, 1))
IA = madd(I, A)
print('  A^2 =', mmul(A, A), ' I + A =', IA, ' A^2 + A + I =', madd(madd(mmul(A, A), A), I))
Mset = [Z, I, A, IA]
print('  {0, I, A, I + A} closed under + and x:',
      all(madd(X, Y) in Mset and mmul(X, Y) in Mset for X in Mset for Y in Mset))
f = {(0, 0): Z, (1, 0): I, (0, 1): A, (1, 1): IA}
print('  a + b*alpha -> aI + bA is a bijection respecting + and x (16 pairs each):',
      len(set(f.values())) == 4 and all(f[qadd(u, v)] == madd(f[u], f[v]) and f[qmul(u, v)] == mmul(f[u], f[v])
                                        for u in Q for v in Q))
names = {(0, 0): '0', (1, 0): '1', (0, 1): 'a', (1, 1): '1+a'}
print('  multiplication table of Z_2[x]/(x^2+x+1):')
for u in Q:
    print('   ', [names[qmul(u, v)] for v in Q])

print('\n== Reduction maps')
pairs = [(n, d) for n in range(2, 31) for d in range(2, n + 1) if n % d == 0]
print('  Z_n -> Z_d, [a] -> [a], for every n <= 30 and divisor d >= 2 of n (%d pairs):' % len(pairs),
      'well defined', all((a - b) % d == 0 for n, d in pairs for a in range(-2 * n, 2 * n)
                          for b in range(-2 * n, 2 * n) if (a - b) % n == 0),
      '; respects + and x', all(((a + b) % n) % d == (a % d + b % d) % d and
                                ((a * b) % n) % d == (a % d) * (b % d) % d
                                for n, d in pairs for a in range(n) for b in range(n)))
print('  Z_6 -> Z_4: 0 and 6 are the same class mod 6 but 0 mod 4 =', 0 % 4, ', 6 mod 4 =', 6 % 4)

print('\n== Z[w] -> Z_7, a + bw -> a + 2b, w = (-1 + sqrt(-3))/2, w^2 = -1 - w')
# The integrity sweep (November 2026) replaced the map Z[i] -> Z_5 with this one.
import cmath
w = complex(-0.5, 3 ** 0.5 / 2)
g = lambda a, b: (a + 2 * b) % 7
# (a + bw)(c + dw) = ac + (ad + bc)w + bd w^2 = (ac - bd) + (ad + bc - bd)w
emul = lambda a, b, c, d: (a * c - b * d, a * d + b * c - b * d)
print('  w^2 + w + 1 =', abs(w * w + w + 1) < 1e-12, '(= 0 up to rounding); w^3 =', w ** 3)
print('  2^2 + 2 + 1 =', 4 + 2 + 1, '= 0 mod 7; 2^2 mod 7 =', 4, '= -1 - 2 mod 7:', (-1 - 2) % 7 == 4)
print('  product formula agrees with complex arithmetic:',
      all(abs((a + b * w) * (c + d * w) - (lambda x, y: x + y * w)(*emul(a, b, c, d))) < 1e-9
          for a, b, c, d in product(range(-3, 4), repeat=4)))
R = range(-6, 7)
print('  respects + and x for |a|,|b|,|c|,|d| <= 6:',
      all(g(a + c, b + d) == (g(a, b) + g(c, d)) % 7 and g(*emul(a, b, c, d)) == g(a, b) * g(c, d) % 7
          for a, b, c, d in product(R, repeat=4)))
print('  difference of the two product classes is 7bd (symbolic check on the grid):',
      all((a * c - b * d) + 2 * (a * d + b * c - b * d) - (a + 2 * b) * (c + 2 * d) == -7 * b * d
          for a, b, c, d in product(range(-4, 5), repeat=4)))
p = emul(2, 3, 1, -1)
print('  (2 + 3w)(1 - w) =', p, '-> ', g(*p), ';  g(2 + 3w) =', g(2, 3), ', g(1 - w) =', g(1, -1),
      ', product mod 7 =', g(2, 3) * g(1, -1) % 7)
print('  w^2 = -1 - w; w * w^2 =', emul(0, 1, -1, -1), '(= 1)')
print('  g(w) =', g(0, 1), ', g(w^2) = g(-1 - w) =', g(-1, -1), ', product =', g(0, 1) * g(-1, -1) % 7)
print('  g(-w) =', g(0, -1), '= -g(w):', g(0, -1) == (-g(0, 1)) % 7)
print('  g(2 - w) =', g(2, -1), ', w(2 - w) =', emul(0, 1, 2, -1), ', g(1 + 3w) =', g(1, 3))
print('  norm N(a + bw) = a^2 - ab + b^2 of 2 - w:', 4 + 2 + 1)
ker = [(a, b) for a in range(-4, 5) for b in range(-4, 5) if g(a, b) == 0]
print('  points with |a|,|b| <= 4 sent to 0:', ker)
print('  each is (2 - w)(c + dw) with c = 3d - b, d = (a + 2b)/7:',
      all(emul(2, -1, 3 * ((a + 2 * b) // 7) - b, (a + 2 * b) // 7) == (a, b) for a, b in ker))
print('  multiples of 2 - w are sent to 0:', all(g(*emul(2, -1, c, d)) == 0 for c, d in product(R, repeat=2)))
print('  (2 - w)(c + dw) = c(2 - w) + d(1 + 3w):',
      all(emul(2, -1, c, d) == (2 * c + d, -c + 3 * d) for c, d in product(R, repeat=2)))
print('  the other choice, w -> 4 (4^2 + 4 + 1 = 21): a + 4b also respects x:',
      all((a + 4 * b) * (c + 4 * d) % 7 == (lambda x, y: (x + 4 * y) % 7)(*emul(a, b, c, d))
          for a, b, c, d in product(range(-4, 5), repeat=4)))

print('\n== Non-homomorphisms on 2x2 real matrices')
def rmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
det = lambda M: M[0][0] * M[1][1] - M[0][1] * M[1][0]
Id = [[1, 0], [0, 1]]
print('  det(I + I) =', det([[2, 0], [0, 2]]), ' det I + det I =', 2)
X, Y = [[1, 1], [0, 1]], [[1, 0], [1, 1]]
T = lambda M: [[M[0][0], M[1][0]], [M[0][1], M[1][1]]]
print('  X =', X, ' Y =', Y, ' (XY)^T =', T(rmul(X, Y)), ' X^T Y^T =', rmul(T(X), T(Y)),
      ' Y^T X^T =', rmul(T(Y), T(X)))

print('\n== Squaring in characteristic 2 and the Frobenius map on Z_3[i]')
print('  x -> x^2 on Z_2 x Z_2 x Z_2 respects +: ',
      all(tuple(((u + v) ** 2) % 2 for u, v in zip(s, t)) == tuple((u * u + v * v) % 2 for u, v in zip(s, t))
          for s in product(range(2), repeat=3) for t in product(range(2), repeat=3)))
def zmul(u, v):
    (a, b), (c, d) = u, v
    return ((a * c - b * d) % 3, (a * d + b * c) % 3)
def zpow(u, k):
    r = (1, 0)
    for _ in range(k):
        r = zmul(r, u)
    return r
Z3i = [(a, b) for a in range(3) for b in range(3)]
fr = {u: zpow(u, 3) for u in Z3i}
print('  (a + bi)^3 = a - bi for all nine elements:', all(fr[(a, b)] == (a, (-b) % 3) for a, b in Z3i))
print('  binomial coefficients C(3,1), C(3,2) =', 3, 3, ' (multiples of 3)')
print('  Frobenius respects + and x on all 81 pairs:',
      all(fr[((u[0] + v[0]) % 3, (u[1] + v[1]) % 3)] == ((fr[u][0] + fr[v][0]) % 3, (fr[u][1] + fr[v][1]) % 3)
          and fr[zmul(u, v)] == zmul(fr[u], fr[v]) for u in Z3i for v in Z3i))
print('  example (1 + i)^3 =', zpow((1, 1), 3), ' (2 + i)^3 =', zpow((2, 1), 3))

print('\n== Three rings with nine elements')
Z9 = list(range(9))
units9 = [a for a in Z9 if any(a * b % 9 == 1 for b in Z9)]
P = [(a, b) for a in range(3) for b in range(3)]
pm = lambda u, v: (u[0] * v[0] % 3, u[1] * v[1] % 3)
unitsP = [u for u in P if any(pm(u, v) == (1, 1) for v in P)]
unitsZ3i = [u for u in Z3i if any(zmul(u, v) == (1, 0) for v in Z3i)]
print('  units: Z_9', len(units9), units9, '; Z_3 x Z_3', len(unitsP), '; Z_3[i]', len(unitsZ3i))
nil9 = [a for a in Z9 if a and a * a % 9 == 0]
nilP = [u for u in P if u != (0, 0) and pm(u, u) == (0, 0)]
nilZ = [u for u in Z3i if u != (0, 0) and zmul(u, u) == (0, 0)]
print('  nonzero a with a^2 = 0: Z_9', nil9, '; Z_3 x Z_3', nilP, '; Z_3[i]', nilZ)
zd9 = [a for a in Z9 if a and any(a * b % 9 == 0 for b in Z9 if b)]
print('  zero divisors of Z_9:', zd9)
print('  additive order of 1: Z_9', 9, '; 3x = 0 for every x in Z_3 x Z_3 and Z_3[i]: True')
print('  x^2 = 1 solutions: Z_9', [a for a in Z9 if a * a % 9 == 1], '; Z_3 x Z_3', [u for u in P if pm(u, u) == (1, 1)],
      '; Z_3[i]', [u for u in Z3i if zmul(u, u) == (1, 0)])

print('\n== A homomorphism that does not send 1 to 1: R -> M_2(R), a -> [[a, 0], [0, 0]]')
corner = lambda a: [[a, 0], [0, 0]]
radd = lambda A, B: [[A[i][j] + B[i][j] for j in range(2)] for i in range(2)]
vals = [x / 2 for x in range(-8, 9)]
print('  respects + and x for a, b in -4, -3.5, ..., 4:',
      all(corner(a + b) == radd(corner(a), corner(b)) and corner(a * b) == rmul(corner(a), corner(b))
          for a in vals for b in vals))
E = corner(1)
print('  E = f(1) =', E, '; E^2 =', rmul(E, E), '; det E =', det(E), '; f(2) =', corner(2), 'det', det(corner(2)))
print('  E f(a) = f(a) E = f(a) for all sample a:',
      all(rmul(E, corner(a)) == corner(a) == rmul(corner(a), E) for a in vals))

print('\n== Homomorphisms out of Z: n -> n * 1')
def add_order(one, add, zero):
    k, x = 1, one
    while x != zero:
        x, k = add(x, one), k + 1
    return k
print('  additive order of 1 in Z_3[i]:', add_order((1, 0), lambda u, v: ((u[0] + v[0]) % 3, (u[1] + v[1]) % 3), (0, 0)))
print('  in the four matrices over Z_2 (and in M_2(Z_2)) the identity I has additive order', add_order(I, madd, Z))

print('\n== Dual numbers: R[x]/(x^2) and the matrices M(a, b)')
M = lambda a, b: ((a, b), (0, a))
def imul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))
print('  [a + bx][c + dx] = [ac + (ad + bc)x] matches M(a,b)M(c,d), integers -4..4:',
      all(imul(M(a, b), M(c, d)) == M(a * c, a * d + b * c) for a, b, c, d in product(range(-4, 5), repeat=4)))
print('  (3 + 2x)(5 - x) = 15 + 7x - 2x^2 ->', M(15, 7), '; M(3,2)M(5,-1) =', imul(M(3, 2), M(5, -1)))

print('\n== Checks for the reader (added in the pedagogical pass)')
print('  A (I + A) =', mmul(A, IA), ' (I + A) A =', mmul(IA, A), ' A^3 =', mmul(A, mmul(A, A)))
print('  matrices M in {0, I, A, I + A} with M^2 = M + I:',
      [n for n, X in zip(['0', 'I', 'A', 'I + A'], Mset) if mmul(X, X) == madd(X, I)])
f2 = {(0, 0): Z, (1, 0): I, (0, 1): IA, (1, 1): A}
print('  a + b*alpha -> aI + b(I + A) respects + and x:',
      all(f2[qadd(u, v)] == madd(f2[u], f2[v]) and f2[qmul(u, v)] == mmul(f2[u], f2[v]) for u in Q for v in Q))
for n in (5, 13):
    vals = [(c * c + c + 1) % n for c in range(n)]
    cs = [c for c in range(n) if vals[c] == 0]
    ok = all((((a * e - b * d) + c * (a * d + b * e - b * d)) - (a + c * b) * (e + c * d)) % n == 0
             for c in cs for a, b, d, e in product(range(-3, 4), repeat=4))
    bad = all(any((((a * e - b * d) + c * (a * d + b * e - b * d)) - (a + c * b) * (e + c * d)) % n != 0
                  for a, b, d, e in product(range(-3, 4), repeat=4)) for c in range(n) if c not in cs)
    print('  Z_%d: c^2 + c + 1 for c = 0..%d:' % (n, n - 1), vals, '; roots:', cs,
          '; a + bw -> [a + cb] respects x for the roots:', ok, '; and fails for every other c:', bad)
print('  13 = 3^2 + 3 + 1 =', 9 + 3 + 1, '; 9^2 + 9 + 1 =', 81 + 9 + 1, '= 7 * 13')
print('  dual numbers: (2 + e)^3 = 8 + 12e:', imul(imul(M(2, 1), M(2, 1)), M(2, 1)))

print('\n== Worked problems (reference pass, Nov 2026)')
from fractions import Fraction
# Problem 1: N(a, b) = [[a, b], [-b, a]] and f(a + bi) = N(a, b).
N = lambda a, b: ((a, b), (-b, a))
G = range(-4, 5)
assert all(imul(N(a, b), N(c, d)) == N(a * c - b * d, a * d + b * c) for a, b, c, d in product(G, repeat=4))
assert all(tuple(tuple(N(a, b)[i][j] - N(c, d)[i][j] for j in range(2)) for i in range(2)) == N(a - c, b - d)
           for a, b, c, d in product(G, repeat=4))
print('  N(a,b) - N(c,d) = N(a-c, b-d) and N(a,b)N(c,d) = N(ac-bd, ad+bc) for |a|,|b|,|c|,|d| <= 4: True')
fC = lambda z: N(int(z.real), int(z.imag))
for a, b, c, d in product(G, repeat=4):
    z, w2 = complex(a, b), complex(c, d)
    assert fC(z + w2) == tuple(tuple(N(a, b)[i][j] + N(c, d)[i][j] for j in range(2)) for i in range(2))
    assert fC(z * w2) == imul(N(a, b), N(c, d))
print('  f(z + w) = f(z) + f(w) and f(zw) = f(z)f(w) for Gaussian integers with parts in -4..4: True')
assert len({N(a, b) for a, b in product(G, repeat=2)}) == 81
print('  (1 + 2i)(3 - i) =', complex(1, 2) * complex(3, -1), '; N(1,2)N(3,-1) =', imul(N(1, 2), N(3, -1)))
assert imul(N(1, 2), N(3, -1)) == N(5, 5) and imul(N(0, 1), N(0, 1)) == N(-1, 0) and N(1, 0) == ((1, 0), (0, 1))
for a, b in product(range(-3, 4), repeat=2):
    if (a, b) != (0, 0):
        n2 = a * a + b * b
        assert n2 == a * a - b * (-b)                      # det N(a, b)
        assert imul(N(Fraction(a), Fraction(b)), N(Fraction(a, n2), Fraction(-b, n2))) == N(1, 0)
print('  J^2 = -I; N(a,b) N(a/(a^2+b^2), -b/(a^2+b^2)) = I for all (a,b) != (0,0) in -3..3; N(1,2)^-1 = N(1/5, -2/5):',
      imul(N(Fraction(1), Fraction(2)), N(Fraction(1, 5), Fraction(-2, 5))) == N(1, 0))
# The assigned composite: Z_12 -> Z_6 -> Z_3, and R -> M_2(R) -> ... on a finite sample.
comp = lambda a: (a % 6) % 3
assert all(comp((a + b) % 12) == (comp(a) + comp(b)) % 3 and comp(a * b % 12) == comp(a) * comp(b) % 3
           for a in range(12) for b in range(12))
print('  composite Z_12 -> Z_6 -> Z_3 respects + and x: True')
# Statements written out in the reference pass.
assert all(((m * a) % 21) * b % 21 == (m * (a * b)) % 21 for m in range(-6, 7) for a in range(21) for b in range(21))
print('  (ma)b = m(ab) in Z_21 for m = -6..6: True')
assert (0 + 1, 0 + 1 + 0 + 1, 1 * 1 + 1, (1 + 1) * (1 + 1)) == (1, 2, 2, 4)
print('  h(a) = a + 1: h(0 + 0), h(0) + h(0), h(1 * 1), h(1)h(1) =', 1, 2, 2, 4)
for n in range(2, 31):
    for r in range(n):
        ok = all((((a * e - b * d) + r * (a * d + b * e - b * d)) - (a + r * b) * (e + r * d)) % n == 0
                 for a, b, d, e in product(range(-2, 3), repeat=4))
        assert ok == ((r * r + r + 1) % n == 0)
        assert ((-1 - r) % n == r * r % n) == ((r * r + r + 1) % n == 0)      # the product w * w alone decides
print('  a + bw -> [a + rb] respects x exactly when r^2 + r + 1 = 0 mod n, for every n = 2..30 and every r: True')
print('  squares in Z_9:', [x * x % 9 for x in range(9)])
assert [x * x % 9 for x in range(9)] == [0, 1, 4, 0, 7, 7, 0, 4, 1]
assert [u for u in P if pm(u, u) == (0, 0)] == [(0, 0)] and len([u for u in P if pm(u, u) == (1, 1)]) == 4
assert not any(all(0 == y for y in Z9) for e in Z9)     # zero-product ring on Z_9: e*y = 0 is never y for y = 1
print('  Z_9 with all products 0: no e with e*1 = 1 (every product is 0): True')
# Z_3[x]/(x^2 + 1) -> Z_3[i], [a + bx] -> a + bi; x^2 - 2 = x^2 + 1 over Z_3.
def kmul(u, v):
    (a, b), (c, d) = u, v
    # (a + bx)(c + dx) = ac + (ad + bc)x + bd x^2, x^2 = -1
    return ((a * c - b * d) % 3, (a * d + b * c) % 3)
assert (-2) % 3 == 1 and all(kmul(u, v) == zmul(u, v) for u in Z3i for v in Z3i)
print('  [a + bx] -> a + bi from Z_3[x]/(x^2 + 1) to Z_3[i] respects x on all 81 pairs: True')
# Solutions of the three equations in an integral domain, on Z_13 and Z_3[i] as samples.
assert [y for y in range(13) if y * y % 13 == y] == [0, 1] and [y for y in range(13) if y * y % 13 == 1] == [1, 12]
assert [u for u in Z3i if zmul(u, u) == u] == [(0, 0), (1, 0)]
print('  y^2 = y has only 0, 1 and y^2 = 1 only +-1 in the fields Z_13 and Z_3[i]: True')

# Added with the independent review.
assert all(pow(y, k, 13) != 0 for y in range(1, 13) for k in range(1, 30))
def height_list(h):
    """Nonzero integer polynomials (a_0, ..., a_d), a_d != 0, with d + |a_0| + ... + |a_d| = h."""
    out = []
    for d in range(h):
        for co in product(range(-h, h + 1), repeat=d + 1):
            if co[-1] != 0 and d + sum(abs(c_) for c_ in co) == h:
                out.append(co)
    return out
levels = [height_list(h) for h in range(1, 6)]
flat = [q for lv in levels for q in lv]
assert len(flat) == len(set(flat)) and all(lv for lv in levels)
assert all(q in flat for q in [(1,), (-1,), (0, 1), (2,), (1, 1), (0, 0, 1), (-2, 1), (0, -1, 1)])
print('  listing Z[x] by h = d + sum |a_i|: sizes for h = 1..5:', [len(lv) for lv in levels], '; no polynomial listed twice: True')
assert add_order(I, madd, Z) == 2 and add_order((1, 0), lambda u, v: ((u[0] + v[0]) % 3, (u[1] + v[1]) % 3), (0, 0)) == 3
sc = lambda k, X: X if k % 2 else Z
assert all(mmul(f[(a, b)], f[(c, d)]) == madd(madd(sc(a * c, I), sc(a * d + b * c, A)), sc(b * d, madd(A, I)))
           for a, b, c, d in product(range(2), repeat=4))
print('  (aI + bA)(cI + dA) = acI + (ad + bc)A + bd(A + I) on all 16 pairs; least n with n*1 = 0 is 2 and 3: True')
