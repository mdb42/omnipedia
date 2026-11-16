"""Every computed example in the wiki article "Subrings and Direct Products of Rings"
(app/content/wiki/subrings-and-direct-products.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/subrings-and-direct-products.py
"""
import cmath
from itertools import product
from math import gcd

print('== Eisenstein integers: w = (-1 + sqrt(-3))/2')
w = complex(-0.5, 3 ** 0.5 / 2)
print('  w^2 =', w * w, ' -1 - w =', -1 - w, ' w^3 =', w ** 3, ' |w| =', abs(w))
def emul(x, y):
    (a, b), (c, d) = x, y
    return (a * c - b * d, a * d + b * c - b * d)
ok = all(abs((a + b * w) * (c + d * w) - complex(*(0, 0)) - (emul((a, b), (c, d))[0] + emul((a, b), (c, d))[1] * w)) < 1e-9
         for a, b, c, d in product(range(-5, 6), repeat=4))
print('  (a + bw)(c + dw) = (ac - bd) + (ad + bc - bd)w for all a..d in -5..5:', ok)
print('  (2 + 3w)(1 - w) =', emul((2, 3), (1, -1)), '; as complex numbers:', (2 + 3 * w) * (1 - w),
      'vs', 5 + 4 * w)
print('  units (search |a|,|b| <= 6):', sorted({(a, b) for a, b, c, d in product(range(-6, 7), repeat=4)
                                                if emul((a, b), (c, d)) == (1, 0)}))

print('\n== Matrices [[a, b], [0, a]]')
def mul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))
M = lambda a, b: ((a, b), (0, a))
print('  M(a,b) M(c,d) = M(ac, ad + bc), and the product is commutative, for a..d in -4..4:',
      all(mul(M(a, b), M(c, d)) == M(a * c, a * d + b * c) == mul(M(c, d), M(a, b))
          for a, b, c, d in product(range(-4, 5), repeat=4)))
eps = M(0, 1)
print('  eps = M(0, 1): eps^2 =', mul(eps, eps))
print('  M(2, 3) M(2, -3) =', mul(M(2, 3), M(2, -3)), ' (inverse of M(2,3) is M(1/2, -3/4))')

print('\n== Singular matrices are not closed under addition')
E11, E22 = ((1, 0), (0, 0)), ((0, 0), (0, 1))
print('  det E11, det E22 =', 0, 0, '; E11 + E22 =', tuple(tuple(E11[i][j] + E22[i][j] for j in range(2)) for i in range(2)))
print('  det(XY) = det X det Y spot check:', all(
    (lambda P: P[0][0] * P[1][1] - P[0][1] * P[1][0])(mul(((a, b), (c, d)), ((e, f), (g, h)))) ==
    (a * d - b * c) * (e * h - f * g) for a, b, c, d, e, f, g, h in product(range(-1, 2), repeat=8)))

print('\n== Z_3 x Z_7 and Z_21')
P = [(a, b) for a in range(3) for b in range(7)]
padd = lambda x, y: ((x[0] + y[0]) % 3, (x[1] + y[1]) % 7)
pmul = lambda x, y: ((x[0] * y[0]) % 3, (x[1] * y[1]) % 7)
print('  (2, 5) + (2, 4) =', padd((2, 5), (2, 4)), ' (2, 5)(2, 4) =', pmul((2, 5), (2, 4)))
unitsP = [x for x in P if any(pmul(x, y) == (1, 1) for y in P)]
zdP = [x for x in P if x != (0, 0) and any(pmul(x, y) == (0, 0) for y in P if y != (0, 0))]
print('  units:', len(unitsP), ' zero divisors:', len(zdP), zdP)
print('  units are exactly pairs with both coordinates nonzero:', set(unitsP) == {(a, b) for a in (1, 2) for b in range(1, 7)})
U21 = [a for a in range(21) if gcd(a, 21) == 1]
print('  Z_21: units', len(U21), ' zero divisors', 20 - len(U21))
phi = {a: (a % 3, a % 7) for a in range(21)}
print('  a -> (a mod 3, a mod 7) is a bijection:', len(set(phi.values())) == 21)
print('  it respects + and x:', all(phi[(a + b) % 21] == padd(phi[a], phi[b]) and phi[(a * b) % 21] == pmul(phi[a], phi[b])
                                   for a in range(21) for b in range(21)))
print('  5 ->', phi[5], ' 11 ->', phi[11], ' 5 + 11 = 16 ->', phi[16], ' 5 * 11 = 55 =', 55 % 21, '->', phi[55 % 21])
print('  units of Z_21 map to units of Z_3 x Z_7:', sorted(phi[a] for a in U21) == sorted(unitsP))
print('  grid (rows a mod 3, columns a mod 7):')
inv = {v: k for k, v in phi.items()}
for r in range(3):
    print('   ', [inv[(r, c)] for c in range(7)])

print('\n== Z_4 x Z_6 and Z_24')
Q = [(a, b) for a in range(4) for b in range(6)]
qmul = lambda x, y: ((x[0] * y[0]) % 4, (x[1] * y[1]) % 6)
unitsQ = [x for x in Q if any(qmul(x, y) == (1, 1) for y in Q)]
zdQ = [x for x in Q if x != (0, 0) and any(qmul(x, y) == (0, 0) for y in Q if y != (0, 0))]
U24 = [a for a in range(24) if gcd(a, 24) == 1]
print('  Z_4 x Z_6 units:', len(unitsQ), unitsQ, ' zero divisors:', len(zdQ))
print('  Z_24 units:', len(U24), U24, ' zero divisors:', 23 - len(U24))
print('  pairs never read by a -> (a mod 4, a mod 6):', sorted(set(Q) - {(a % 4, a % 6) for a in range(24)})[:6], '...  (1, 0) read:', (1, 0) in {(a % 4, a % 6) for a in range(24)})
print('  a -> (a mod 4, a mod 6): 0 ->', (0, 0), ', 12 ->', (12 % 4, 12 % 6), '; image size:', len({(a % 4, a % 6) for a in range(24)}))
print('  x^2 = 1 in Z_4 x Z_6:', [x for x in Q if qmul(x, x) == (1, 1)], ' in Z_24:', [a for a in range(24) if a * a % 24 == 1])

print('\n== Units of Z x Z (search |a|,|b| <= 5):', sorted({(a, b) for a, b, c, d in product(range(-5, 6), repeat=4)
                                                         if (a * c, b * d) == (1, 1)}))
print('== R x R: (1, 0)(0, 1) = (0, 0); (1, 0)^2 = (1, 0)')

# Added in the pedagogical pass (November 2026): numbers for the check-your-understanding questions.
print('\n== Check: inverse of (2, 5) in Z_3 x Z_7, and of 5 in Z_21')
inv3 = next(x for x in range(3) if 2 * x % 3 == 1)
inv7 = next(x for x in range(7) if 5 * x % 7 == 1)
inv21 = next(x for x in range(21) if 5 * x % 21 == 1)
print('  (2, 5)^{-1} =', (inv3, inv7), ' 5^{-1} in Z_21 =', inv21, ' ->', (inv21 % 3, inv21 % 7), ' 5 *', inv21, '=', 5 * inv21)

print('\n== Check: Gaussian integers with even real part')
print('  i * i =', (1j) * (1j), ' (real part -1 is odd)')

print('\n== Worked problems (reference pass, Nov 2026)')
from fractions import Fraction
from itertools import combinations


def is_subring(S, n):
    """The subring test in Z_n: contains 0, closed under subtraction and multiplication."""
    return 0 in S and all((a - b) % n in S and a * b % n in S for a in S for b in S)


# Problem 1: {1, -1, i, -i} in C.
U = {1, -1, 1j, -1j}
print('  {1, -1, i, -i}: contains 0:', 0 in U, ' 1 - (-1) in the set:', (1 - (-1)) in U,
      ' closed under products:', all(x * y in U for x in U for y in U))
assert 0 not in U and 2 not in U and all(x * y in U for x in U for y in U)

# Problems 2-4: intersections and unions, over all subrings of Z_12 and of Z_30, and in Z.
for n in (12, 30):
    cyc = {frozenset(t * r % n for r in range(n)) for t in range(n)}
    assert all(is_subring(S, n) for S in cyc)                      # Problem 5 in Z_n
    if n == 12:
        allsub = {frozenset((0,) + c) for k in range(n) for c in combinations(range(1, n), k)
                  if is_subring(set((0,) + c), n)}
        assert allsub == cyc                                         # every subring of Z_12 is cyclic
        subs = allsub
    else:
        subs = cyc
    for R in subs:
        for S in subs:
            assert is_subring(R & S, n)
            assert is_subring(R | S, n) == (R <= S or S <= R)
    print(f'  Z_{n}: {len(subs)} subrings checked; intersections are subrings; a union is a subring exactly when one contains the other')
Z = range(-120, 121)
two, three, four, six = ({x for x in Z if x % m == 0} for m in (2, 3, 4, 6))
assert two & three == six and four <= two and (two | four) == two and 2 in two and 2 not in four
assert 3 in (two | three) and 2 in (two | three) and 1 not in (two | three)
assert all(x * y % 2 == 0 or x * y % 3 == 0 for x in (two | three) for y in Z)
for m, n in product(range(1, 13), repeat=2):
    mZ, nZ = {x for x in Z if x % m == 0}, {x for x in Z if x % n == 0}
    assert (mZ <= nZ) == (m % n == 0)
print('  in Z: 2Z & 3Z = 6Z; 2Z | 3Z misses 3 - 2 = 1; 4Z inside 2Z; mZ inside nZ exactly when n divides m (m, n <= 12)')

# Problem 5: tR is a subring (Z_n, n <= 40); integer multiples of i are not closed under products.
assert all(is_subring({t * r % n for r in range(n)}, n) for n in range(1, 41) for t in range(n))
assert (1j) * (1j) == -1 and all((n * 1j) != -1 for n in range(-50, 51))
assert all(1j * (-1j * complex(a, b)) == complex(a, b) for a in range(-4, 5) for b in range(-4, 5))
print('  tZ_n is a subring for all t, n <= 40; i * i = -1 is not an integer multiple of i; z = i(-iz)')

# Problem 6: cyclic subrings of Z_12, and all subrings with 3 elements.
table = {}
for t in range(12):
    table.setdefault(tuple(sorted({t * r % 12 for r in range(12)})), []).append(t)
for S, gens in sorted(table.items(), key=lambda kv: kv[1]):
    print(f'  generators {gens}: {list(S)} ({len(S)} elements)')
assert table == {(0,): [0], tuple(range(12)): [1, 5, 7, 11], (0, 2, 4, 6, 8, 10): [2, 10], (0, 3, 6, 9): [3, 9],
                 (0, 4, 8): [4, 8], (0, 6): [6]}
three_el = [set((0,) + c) for c in combinations(range(1, 12), 2) if is_subring(set((0,) + c), 12)]
print('  subrings of Z_12 with 3 elements:', three_el)
assert three_el == [{0, 4, 8}]
assert [4 * r % 12 for r in range(4)] == [0, 4, 8, 0] and [8 * r % 12 for r in range(4)] == [0, 8, 4, 0]
assert [10 * r % 12 for r in range(7)] == [0, 10, 8, 6, 4, 2, 0]
assert [x for x in range(1, 12) if 2 * x % 12 == 0] == [6] and [x for x in range(1, 12) if 3 * x % 12 == 0] == [4, 8]
assert all(4 * x % 12 == x for x in (0, 4, 8)) and 8 * 8 % 12 == 4
print('  {0, 4, 8}: identity 4 (4*4 = 16, 4*8 = 32), and 8*8 = 64 = 4, so 8 is its own inverse')

# Checks of the proofs written out in the body.
sols = sorted((a, b) for a in range(-30, 31) for b in range(-30, 31) if a * a - a * b + b * b == 1)
print('  Eisenstein norm a^2 - ab + b^2 = 1, |a|, |b| <= 30:', sols)
assert sols == sorted([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)])
Nw = lambda z: z[0] * z[0] - z[0] * z[1] + z[1] * z[1]
assert all(Nw(emul(x, y)) == Nw(x) * Nw(y) for x in product(range(-4, 5), repeat=2) for y in product(range(-4, 5), repeat=2))
assert emul((0, 1), (-1, -1)) == (1, 0) and emul((0, -1), (1, 1)) == (1, 0)      # w * w^2 = 1 = (-w)(-w^2)
assert abs(w ** 6 - 1) < 1e-9 and abs((1 + w) ** 6 - 1) < 1e-9 and abs(w.conjugate() - w * w) < 1e-12
assert is_subring({0, 2, 4}, 6) and all(4 * x % 6 == x for x in (0, 2, 4))
MF = lambda a, b: ((a, b), (0, a))
for a in (Fraction(2), Fraction(-3, 4), Fraction(5, 7)):
    for b in (Fraction(3), Fraction(0), Fraction(-1, 2)):
        assert mul(MF(a, b), MF(1 / a, -b / a ** 2)) == MF(1, 0) == mul(MF(1 / a, -b / a ** 2), MF(a, b))
assert MF(Fraction(1, 2), Fraction(-3, 4)) == MF(1 / Fraction(2), -Fraction(3) / 4)
assert len({(a % 3, a % 7) for a in range(21)}) == 21 and len({(a % 4, a % 6) for a in range(24)}) == 12
assert len({(a % 4, a % 6) for a in range(12)}) == 12
print('  norm multiplicative; {0, 2, 4} in Z_6 has identity 4; M(a, b)^(-1) = M(1/a, -b/a^2); 21 and 12 remainder pairs: True')

print('  -- from the assignment on 4.1, 5.1 and 5.2: Z_2 x Z_3')
E = [(a, b) for a in range(2) for b in range(3)]
padd = lambda p, q: ((p[0] + q[0]) % 2, (p[1] + q[1]) % 3)
pmul = lambda p, q: ((p[0] * q[0]) % 2, (p[1] * q[1]) % 3)
lab = lambda p: f'{p[0]}{p[1]}'
for name, op in (('+', padd), ('*', pmul)):
    print('   ', name, ' ', ' '.join(lab(e) for e in E))
    for p in E:
        print('   ', lab(p), ' ', ' '.join(lab(op(p, q)) for q in E))
add_rows = ['00 01 02 10 11 12', '01 02 00 11 12 10', '02 00 01 12 10 11', '10 11 12 00 01 02', '11 12 10 01 02 00', '12 10 11 02 00 01']
mul_rows = ['00 00 00 00 00 00', '00 01 02 00 01 02', '00 02 01 00 02 01', '00 00 00 10 10 10', '00 01 02 10 11 12', '00 02 01 10 12 11']
assert [' '.join(lab(padd(p, q)) for q in E) for p in E] == add_rows
assert [' '.join(lab(pmul(p, q)) for q in E) for p in E] == mul_rows
assert all(padd(p, q) == padd(q, p) and pmul(p, q) == pmul(q, p) for p in E for q in E)
assert all(padd((0, 0), p) == p == pmul((1, 1), p) for p in E)
units6 = [p for p in E if any(pmul(p, q) == (1, 1) for q in E)]
zd6 = [p for p in E if p != (0, 0) and any(pmul(p, q) == (0, 0) for q in E if q != (0, 0))]
print('  units:', units6, ' zero divisors:', zd6)
assert units6 == [(1, 1), (1, 2)] and zd6 == [(0, 1), (0, 2), (1, 0)] and pmul((1, 2), (1, 2)) == (1, 1)
assert pmul((0, 1), (1, 0)) == (0, 0) == pmul((0, 2), (1, 0)) and padd((1, 2), (1, 2)) == (0, 1)
assert not any(pmul((1, 0), q) == (1, 1) for q in E)
f6 = {a: (a % 2, a % 3) for a in range(6)}
assert len(set(f6.values())) == 6 and all(f6[(a + b) % 6] == padd(f6[a], f6[b]) and f6[a * b % 6] == pmul(f6[a], f6[b]) for a in range(6) for b in range(6))
assert [f6[a] for a in (1, 5)] == [(1, 1), (1, 2)] and [f6[a] for a in (2, 3, 4)] == [(0, 2), (1, 0), (0, 1)]
print('  not an integral domain, not a field; a -> (a mod 2, a mod 3) matches Z_6 with it, units 1, 5 and zero divisors 2, 3, 4: True')
print('  -- after the independent review')
# R x {0} has no more zero divisors than R: Z_5 x Z_1 has none, although it is a direct product.
P51 = [(a, 0) for a in range(5)]
assert not [p for p in P51 if p != (0, 0) and any((p[0] * q[0] % 5, 0) == (0, 0) for q in P51 if q != (0, 0))]
# products of two nonzero rings Z_m x Z_n (m, n >= 2) always have zero divisors
assert all(any((a * c % m, b * d % n) == (0, 0) for a in range(m) for b in range(n) for c in range(m) for d in range(n)
               if (a, b) != (0, 0) and (c, d) != (0, 0)) for m in range(2, 8) for n in range(2, 8))
# in Z_n the multiples tr by ring elements and the integer multiples nt are the same set
assert all({t * r % n for r in range(n)} == {k * t % n for k in range(-3 * n, 3 * n)} for n in range(1, 31) for t in range(n))
print('  Z_5 x {0} has no zero divisors; Z_m x Z_n (m, n >= 2) always has; tZ_n = integer multiples of t in Z_n: True')
