"""Every computed example in the wiki article "Kernels and the First Isomorphism Theorem for Rings"
(app/content/wiki/first-isomorphism-theorem-for-rings.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/first-isomorphism-theorem-for-rings.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import ZZ, Zmod, P, divmod_poly, fmt, mul, add, sub  # noqa: E402

gm = lambda z, w: (z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0])

F2 = Zmod(2)
M2 = P(F2, [1, 1, 1])
Q2 = P(ZZ, [1, 1, 1])
phi = lambda f: divmod_poly(F2, P(F2, list(f)), M2)[1]  # Z[x] -> Z_2[x]/(x^2 + x + 1)

print('== phi: Z[x] -> Z_2[x]/(x^2 + x + 1), reduce mod 2 and take the remainder; kernel J = (2, x^2 + x + 1)')
print('  over Z_2, x^3 = (x^2 + x + 1)(' + fmt(divmod_poly(F2, P(F2, [0, 0, 0, 1]), M2)[0]) + ') + '
      + fmt(divmod_poly(F2, P(F2, [0, 0, 0, 1]), M2)[1]))
print('  phi(x^3 + x) =', fmt(phi(P(ZZ, [0, 1, 0, 1]))), '; phi(x + 3) =', fmt(phi(P(ZZ, [3, 1]))))
q, r = divmod_poly(ZZ, P(ZZ, [-3, 0, 0, 1]), Q2)
print('  x^3 - 3 = (x^2 + x + 1)(' + fmt(q) + ') + (' + fmt(r) + ') ; phi(x^3 - 3) =', fmt(phi(P(ZZ, [-3, 0, 0, 1]))) or '0')
smallp = [P(ZZ, list(c)) for c in product(range(-1, 3), repeat=4)]
mulK = lambda u, v: divmod_poly(F2, mul(F2, u, v), M2)[1]
print('  phi respects + and x on all pairs of degree < 4 with coefficients -1..2 (65536 pairs):',
      all(phi(add(ZZ, u, v)) == add(F2, phi(u), phi(v)) and phi(mul(ZZ, u, v)) == mulK(phi(u), phi(v))
          for u in smallp for v in smallp))
print('  phi of 0, 1, x, 1 + x:', [fmt(phi(P(ZZ, c))) or '0' for c in ([0], [1], [0, 1], [1, 1])])
print('  Z_2[x]/(x^2 + x + 1) is a field: every nonzero class has an inverse:',
      all(any(mulK(u, v) == P(F2, [1]) for v in (P(F2, [1]), P(F2, [0, 1]), P(F2, [1, 1])))
          for u in (P(F2, [1]), P(F2, [0, 1]), P(F2, [1, 1]))))

print('\n== Change of modulus Z_45 -> Z_d for each divisor d of 45')
print('  kernel is the ideal ([d]) and the map respects + and x, for every d:',
      all({a for a in range(45) if a % d == 0} == {k * d % 45 for k in range(45)}
          and all((a + b) % 45 % d == (a + b) % d and (a * b) % 45 % d == (a * b) % d
                  for a in range(45) for b in range(45))
          for d in (1, 3, 5, 9, 15, 45)))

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

print('\n== Chinese remainder theorem in Z[x] with A = (x^2 + 1) and B = (x^2 + x + 1)')
A, B = P(ZZ, [1, 0, 1]), Q2
a = mul(ZZ, P(ZZ, [1, 1]), A)
b = mul(ZZ, P(ZZ, [0, -1]), B)
print('  a = (1 + x)(x^2 + 1) =', fmt(a), '; b = -x(x^2 + x + 1) =', fmt(b), '; a + b =', fmt(add(ZZ, a, b)))
pAB = mul(ZZ, A, B)
print('  (x^2 + 1)(x^2 + x + 1) =', fmt(pAB))
modp = lambda f: divmod_poly(ZZ, f, pAB)[1]
atI = lambda f: tuple(sum(c * ipow[k % 4][j] for k, c in enumerate(f)) for j in (0, 1))
modB = lambda f: divmod_poly(ZZ, f, B)[1]
x5 = P(ZZ, [0, 0, 0, 0, 0, 1])
print('  x^5: remainder mod p =', fmt(modp(x5)), '; value at i =', atI(x5), '; remainder mod x^2 + x + 1 =', fmt(modB(x5)))
print('  the remainder has the same value at i and remainder mod x^2 + x + 1:',
      atI(modp(x5)) == atI(x5), modB(modp(x5)) == modB(x5))
print('  a^2 - a and ab are multiples of p:', not modp(sub(ZZ, mul(ZZ, a, a), a)), not modp(mul(ZZ, a, b)))
print('  a at i =', atI(a), ', a mod B =', fmt(modB(a)), '; b at i =', atI(b), ', b mod B =', fmt(modB(b)) or '0')
small = [P(ZZ, list(c)) for c in product(range(-1, 2), repeat=4)]
print('  f -> (f(i), f mod x^2 + x + 1) respects products of remainders mod p, for degree < 4, coefficients -1..1 (6561 pairs):',
      all(atI(modp(mul(ZZ, u, v))) == gm(atI(u), atI(v))
          and modB(modp(mul(ZZ, u, v))) == modB(mul(ZZ, modB(u), modB(v))) for u in small for v in small))
print('  no polynomial of degree < 4 other than 0 has value 0 at i and is a multiple of x^2 + x + 1'
      ' (coefficients -3..3):',
      all(not (atI(f) == (0, 0) and not modB(f)) for f in (P(ZZ, list(c)) for c in product(range(-3, 4), repeat=4)) if f))

print('\n== Homomorphic images of Z: characteristic')
for ring, c in (('Z_45', 45), ('Z_7[i]', 7), ('Z x Z', 0)):
    print(f'  {ring}: kernel of n -> n*1 is ({c})')

print('\n== Checks for the reader')
print('  reduction mod 2 kills exactly the polynomials with even coefficients; x^2 + x + 1 is in J but not (2):',
      not phi(Q2), any(c % 2 for c in Q2))
f = P(ZZ, [5, 0, 3, 0, 1])  # x^4 + 3x^2 + 5
print('  x^4 + 3x^2 + 5 - (x^2 + x + 1)^2 =', fmt(sub(ZZ, f, mul(ZZ, Q2, Q2))), '; phi =', fmt(phi(f)) or '0')
z2 = [(a, b) for a in range(2) for b in range(2)]
sq = lambda z: tuple(x % 2 for x in gm(z, z))
print('  Z_2[i]: 1 + 1 =', (1 + 1) % 2, '; squares:', {z: sq(z) for z in z2}, '; in Z_4, 1 + 1 =', 2)
f = P(ZZ, [1, 1, 1, 1])
q, r = divmod_poly(ZZ, f, P(ZZ, [1, 0, 1]))
print('  x^3 + x^2 + x + 1 = (x^2 + 1)(' + fmt(q) + ') + (' + (fmt(r) or '0') + ')',
      '; value at i:', tuple(sum(c * ipow[k % 4][j] for k, c in enumerate(f)) for j in (0, 1)))
print('  x^2 + x + 1: value at i =', atI(B), '; remainder mod x^2 + x + 1 =', fmt(modB(B)) or '0',
      '; x * b mod p =', fmt(modp(mul(ZZ, P(ZZ, [0, 1]), b))))


print('\n== Worked problems (reference pass, Nov 2026)')
n = 12
F4 = lambda x: 4 * x % n
assert all(F4((x + y) % n) == (F4(x) + F4(y)) % n and F4(x * y % n) == F4(x) * F4(y) % n for x in range(n) for y in range(n))
img = sorted({F4(x) for x in range(n)})
ker = [x for x in range(n) if F4(x) == 0]
assert img == [0, 4, 8] and ker == [0, 3, 6, 9]
assert all((a - b) % n in img and a * b % n in img for a in img for b in img) and all(4 * a % n == a for a in img)
assert all((F4(x) == F4(y)) == ((x - y) % 3 == 0) for x in range(n) for y in range(n))
print('  Problem 1: x -> 4x on Z_12 is a homomorphism; image', img, '(a subring with identity 4); kernel', ker,
      '; equal values exactly when x = y mod 3')

ev3 = lambda f: sum(c * 3 ** k for k, c in enumerate(f))
vals = [ev3(P(ZZ, c)) for c in ([-6, -1, 1], [-3, 3], [7])]
assert vals == [0, 6, 7]
print('  Problem 2(a): F(x^2 - x - 6), F(3x - 3), F(7) =', vals)
assert [c for c in range(-50, 51) if ev3(P(ZZ, [c, 1])) == 0] == [-3]
print('  2(b): x + c is in the kernel only for c = -3')
m3 = P(ZZ, [-3, 1])
polys = [P(ZZ, list(c)) for c in product(range(-2, 3), repeat=4)]
assert all(ev3(mul(ZZ, m3, h)) == 0 for h in polys)
for g in polys:
    q, r = divmod_poly(ZZ, g, m3)
    assert len(r) <= 1 and (r[0] if r else 0) == ev3(g)
    assert (ev3(g) == 0) == (not r)
print('  2(c), 2(d): multiples of x - 3 have value 0 at 3; for all 625 g of degree < 4 with coefficients -2..2,')
print('    the remainder on division by x - 3 is the constant g(3), so g(3) = 0 exactly when x - 3 divides g')
assert all(ev3(P(ZZ, [k])) == k for k in range(-20, 21))
assert all(ev3(add(ZZ, g, h)) == ev3(g) + ev3(h) and ev3(mul(ZZ, g, h)) == ev3(g) * ev3(h) for g in polys[::5] for h in polys[::7])
print('  2(e): F(n) = n for constants; F respects sums and products on a sample')
assert mul(ZZ, m3, P(ZZ, [2, 1])) == P(ZZ, [-6, -1, 1])
assert add(ZZ, mul(ZZ, P(ZZ, [3]), m3), P(ZZ, [6])) == P(ZZ, [-3, 3])
print('  2(f): x^2 - x - 6 = (x - 3)(x + 2); 3x - 3 = 3(x - 3) + 6')
for g in polys:
    q, r = divmod_poly(ZZ, g, m3)
    k = r[0] if r else 0
    assert (ev3(g) % 2 == 0) == (k % 2 == 0)
    if k % 2 == 0:
        assert add(ZZ, mul(ZZ, m3, q), mul(ZZ, P(ZZ, [2]), P(ZZ, [k // 2]))) == g
assert all(ev3(add(ZZ, mul(ZZ, P(ZZ, [2]), g), mul(ZZ, m3, h))) % 2 == 0 for g in polys[::5] for h in polys[::7])
print('  the kernel of g -> g(3) mod 2 is (2, x - 3): g(3) even exactly when g = (x - 3)q + 2k')


print('\n== Independent review (Nov 2026)')
assert atI(P(ZZ, [7])) == (7, 0) and divmod_poly(ZZ, P(ZZ, [7]), P(ZZ, [1, 0, 1]))[1] == P(ZZ, [7])
print('  7 has value 7 at i and remainder 7 on division by x^2 + 1, so 7 is not in (x^2 + 1)')
assert ev3(P(ZZ, [2])) == 2 and divmod_poly(ZZ, P(ZZ, [2]), m3)[1] == P(ZZ, [2])
print('  F(2) = 2, so 2 is not in (x - 3)')
from fractions import Fraction as Fr
from polyarith import QQ  # noqa: E402
def at_sqrt2(f):
    """Value of a rational polynomial at sqrt 2, as the pair (a, b) meaning a + b sqrt 2."""
    a = b = Fr(0)
    pw = (Fr(1), Fr(0))
    for c in f:
        a, b = a + c * pw[0], b + c * pw[1]
        pw = (2 * pw[1], pw[0])
    return a, b
x22 = P(QQ, [-2, 0, 1])
for c in product(range(-2, 3), repeat=4):
    f = P(QQ, list(c))
    r = list(divmod_poly(QQ, f, x22)[1]) + [0, 0]
    assert at_sqrt2(f) == (r[0], r[1])
assert all(at_sqrt2(P(QQ, [a, b])) == (a, b) for a in range(-3, 4) for b in range(-3, 4))
print('  evaluation at sqrt 2: f and its remainder a + bx have the value a + b sqrt 2 (625 polynomials), and a + bx has the value a + b sqrt 2')
assert [d for d in range(0, 26) if (5 % d == 0 if d else False) and d != 1] == [5]
print('  an ideal (d) of Z, d >= 0, that contains 5 but not 1 has d = 5')
