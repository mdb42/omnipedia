"""Every computed example in the wiki article "Kernels and the First Isomorphism Theorem for Rings"
(app/content/wiki/first-isomorphism-theorem-for-rings.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/first-isomorphism-theorem-for-rings.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import ZZ, Zmod, P, divmod_poly, ev, fmt, mul  # noqa: E402

gm = lambda z, w: (z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0])

print('== Z[i] -> Z_13, a + bi -> a + 5b: a homomorphism with kernel (3 + 2i)')
print('  5^2 mod 13 =', 25 % 13, '(that is, -1)')
g = lambda z: (z[0] + 5 * z[1]) % 13
box = range(-6, 7)
print('  respects + and x on all pairs with coordinates from -6 to 6:',
      all(g((z[0] + w[0], z[1] + w[1])) == (g(z) + g(w)) % 13 and g(gm(z, w)) == g(z) * g(w) % 13
          for z in product(box, repeat=2) for w in product(box, repeat=2)))
print('  g(3 + 2i) =', g((3, 2)), '; (3 + 2i)(3 - 2i) =', gm((3, 2), (3, -2)), '; (3 + 2i)(1 - i) =', gm((3, 2), (1, -1)))
mults = {gm((3, 2), (c, e)) for c in range(-30, 31) for e in range(-30, 31)}
print('  kernel = multiples of 3 + 2i for |a|, |b| <= 12:',
      all((g((a, b)) == 0) == ((a, b) in mults) for a in range(-12, 13) for b in range(-12, 13)))
d = (4 - 6, 3 - 0)  # (4 + 3i) - 6
print('  4 + 3i and 6:', g((4, 3)), g((6, 0)), '; difference', d, 'image', g(d),
      '; quotient by 3 + 2i:', [(c, e) for c in range(-5, 6) for e in range(-5, 6) if gm((3, 2), (c, e)) == d])

print('\n== Change of modulus Z_45 -> Z_9')
print('  kernel:', [a for a in range(45) if a % 9 == 0])
print('  respects + and x:', all((a + b) % 45 % 9 == (a + b) % 9 and (a * b) % 45 % 9 == (a * b) % 9
                                for a in range(45) for b in range(45)))

print('\n== Z[i]/(n) and Z_n[i]')
def zni_field(p):
    els = [(a, b) for a in range(p) for b in range(p)]
    m = lambda z, w: tuple(x % p for x in gm(z, w))
    return all(any(m(z, w) == (1, 0) for w in els) for z in els if z != (0, 0))
def zni_counts(p):
    els = [(a, b) for a in range(p) for b in range(p)]
    m = lambda z, w: tuple(x % p for x in gm(z, w))
    units = sum(any(m(z, w) == (1, 0) for w in els) for z in els)
    zd = sum(z != (0, 0) and any(w != (0, 0) and m(z, w) == (0, 0) for w in els) for z in els)
    return units, zd
for p in (2, 7, 13):
    print(f'  Z_{p}[i]: {p * p} elements, field: {zni_field(p)}, (units, zero divisors) = {zni_counts(p)}')
print('  (3 + 2i)(3 - 2i) =', gm((3, 2), (3, -2)), '; (1 + i)^2 =', gm((1, 1), (1, 1)))
print('  is 3 + 2i a multiple of 13 in Z[i]? (3/13 not an integer) -> no')
print('  -1 a square mod 7?', any(x * x % 7 == 6 for x in range(7)), '; mod 13:', [x for x in range(13) if x * x % 13 == 12])

print('\n== Frobenius on Z_7[i]: (a + bi)^7 = a - bi')
def zpow(z, k, p):
    r = (1, 0)
    for _ in range(k):
        r = tuple(x % p for x in gm(r, z))
    return r
print('  all 49 elements:', all(zpow((a, b), 7, 7) == (a, (-b) % 7) for a in range(7) for b in range(7)))
print('  example (2 + 3i)^7 =', zpow((2, 3), 7, 7))

print('\n== Evaluation Z[x] -> Z[i] at i: kernel (x^2 + 1)')
f = P(ZZ, [5, 1, 0, 3, 1])  # x^4 + 3x^3 + x + 5
ipow = [(1, 0), (0, 1), (-1, 0), (0, -1)]
val = tuple(sum(c * ipow[k % 4][j] for k, c in enumerate(f)) for j in (0, 1))
q, r = divmod_poly(ZZ, f, P(ZZ, [1, 0, 1]))
print('  f = x^4 + 3x^3 + x + 5, f(i) =', val, '; f = (x^2 + 1)(' + fmt(q) + ') + (' + fmt(r) + ')')

print('\n== The kernel of Z[x] -> Z_7[i], f -> f(i) mod 7, is (7, x^2 + 1)')
h = P(ZZ, [6, 7, 0, 0, 1])  # x^4 + 7x + 6
hv = tuple(sum(c * ipow[k % 4][j] for k, c in enumerate(h)) for j in (0, 1))
q, r = divmod_poly(ZZ, h, P(ZZ, [1, 0, 1]))
print('  h = x^4 + 7x + 6: h(i) =', hv, '-> mod 7', tuple(x % 7 for x in hv),
      '; h = (x^2 + 1)(' + fmt(q) + ') + (' + fmt(r) + ')')

print('\n== Z[x] -> Z x Z, f -> (f(0), f(1)); kernel (x^2 - x)')
f = P(ZZ, [5, 2, 0, 1])  # x^3 + 2x + 5
q, r = divmod_poly(ZZ, f, P(ZZ, [0, -1, 1]))
print('  f = x^3 + 2x + 5 -> (', ev(ZZ, f, 0), ',', ev(ZZ, f, 1), '); remainder mod x^2 - x:', fmt(r))
print('  a + (b - a)x for (a, b) = (5, 8):', fmt(P(ZZ, [5, 3])))
x2 = divmod_poly(ZZ, mul(ZZ, P(ZZ, [0, 1]), P(ZZ, [0, 1])), P(ZZ, [0, -1, 1]))[1]
print('  [x]^2 =', fmt(x2), '; [x][1 - x] =', fmt(divmod_poly(ZZ, mul(ZZ, P(ZZ, [0, 1]), P(ZZ, [1, -1])), P(ZZ, [0, -1, 1]))[1]) or '0')
ok = True
for a, b, c, d2 in product(range(-3, 4), repeat=4):
    u, v = P(ZZ, [a, b]), P(ZZ, [c, d2])
    w = divmod_poly(ZZ, mul(ZZ, u, v), P(ZZ, [0, -1, 1]))[1]
    ok &= (ev(ZZ, w, 0), ev(ZZ, w, 1)) == (ev(ZZ, u, 0) * ev(ZZ, v, 0), ev(ZZ, u, 1) * ev(ZZ, v, 1))
print('  products of classes a + bx match coordinatewise products (2401 pairs):', ok)

print('\n== Homomorphic images of Z: characteristic')
for ring, c in (('Z_45', 45), ('Z_7[i]', 7), ('Z x Z', 0)):
    print(f'  {ring}: kernel of n -> n*1 is ({c})')
