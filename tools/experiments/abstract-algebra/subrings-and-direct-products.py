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
