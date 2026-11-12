"""Every computed example in the wiki article "Integral Domains and Fields"
(app/content/wiki/integral-domains-and-fields.md). Plain Python, no randomness.

The rings Z_n[i] = {a + bi : a, b in Z_n} with (a + bi)(c + di) = (ac - bd) + (ad + bc)i,
coordinates reduced mod n, are the article's running example. Elements are pairs (a, b).

Run with the system Python:
    python tools/experiments/abstract-algebra/integral-domains-and-fields.py
"""
from itertools import product


def ring(n):
    els = [(a, b) for a in range(n) for b in range(n)]
    add = lambda z, w: ((z[0] + w[0]) % n, (z[1] + w[1]) % n)
    mul = lambda z, w: ((z[0] * w[0] - z[1] * w[1]) % n, (z[0] * w[1] + z[1] * w[0]) % n)
    return els, add, mul


def fmt(z):
    a, b = z
    if b == 0:
        return str(a)
    bi = 'i' if b == 1 else f'{b}i'
    return bi if a == 0 else f'{a} + {bi}'


def is_prime(p):
    return p > 1 and all(p % q for q in range(2, int(p ** 0.5) + 1))


print('== Z_n[i] is a commutative ring with identity: all laws, exhaustively, n = 2, 3, 4, 5')
for n in (2, 3, 4, 5):
    els, add, mul = ring(n)
    zero, one = (0, 0), (1, 0)
    ok = True
    for x, y, z in product(els, repeat=3):
        ok &= add(add(x, y), z) == add(x, add(y, z)) and mul(mul(x, y), z) == mul(x, mul(y, z))
        ok &= mul(x, add(y, z)) == add(mul(x, y), mul(x, z)) and mul(add(x, y), z) == add(mul(x, z), mul(y, z))
    for x, y in product(els, repeat=2):
        ok &= add(x, y) == add(y, x) and mul(x, y) == mul(y, x)
    for x in els:
        ok &= add(x, zero) == x and mul(x, one) == x and any(add(x, y) == zero for y in els)
    print(f'  n={n}: {len(els)} elements, laws hold: {ok}')

print('\n== Z_3[i]: zero divisors, units, inverses')
els, add, mul = ring(3)
nz = [z for z in els if z != (0, 0)]
zd = [z for z in nz if any(mul(z, w) == (0, 0) for w in nz)]
inv = {z: next((w for w in els if mul(z, w) == (1, 0)), None) for z in nz}
print('  zero divisors:', zd)
print('  inverses:', {fmt(z): fmt(w) for z, w in inv.items()})
print('  squares mod 3:', sorted({a * a % 3 for a in range(3)}), '; a^2 + b^2 = 0 mod 3 only for a = b = 0:',
      [(a, b) for a in range(3) for b in range(3) if (a * a + b * b) % 3 == 0])
order = [(1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2)]
row = [mul((1, 1), w) for w in order]
print('  nonzero elements:', [fmt(w) for w in order])
print('  (1 + i) times them:', [fmt(w) for w in row], ' all distinct:', len(set(row)) == 8)
print('  (1 + i)(2 + i) =', fmt(mul((1, 1), (2, 1))))
print('  norm route: N(1 + i) = 1 + 1 =', 2 % 3, '; 2^{-1} = 2 in Z_3; 2(1 - i) =', fmt(((2 * 1) % 3, (2 * -1) % 3)))
print('  (2 + i)(2 + 2i) =', fmt(mul((2, 1), (2, 2))), ' i * 2i =', fmt(mul((0, 1), (0, 2))))
print('  x^2 = 1 solutions in Z_3[i]:', [fmt(z) for z in els if mul(z, z) == (1, 0)])

print('\n== Z_5[i]: zero divisors')
els, add, mul = ring(5)
nz = [z for z in els if z != (0, 0)]
zd = [z for z in nz if any(mul(z, w) == (0, 0) for w in nz)]
un = [z for z in nz if any(mul(z, w) == (1, 0) for w in els)]
print('  (2 + i)(2 - i) =', fmt(mul((2, 1), (2, 4))), '; (2 + i)(3 + i) =', fmt(mul((2, 1), (3, 1))))
print('  zero divisors:', len(zd), [fmt(z) for z in zd])
print('  units:', len(un), '; every nonzero element is one or the other, not both:',
      set(zd) | set(un) == set(nz) and not set(zd) & set(un))
print('  2^2 =', 2 * 2 % 5, '= -1 in Z_5;', '(2 + i)*1 =', fmt(mul((2, 1), (1, 0))), ', (2 + i)(1 + (2 - i)) =',
      fmt(mul((2, 1), add((1, 0), (2, 4)))))
sq1 = [fmt(z) for z in els if mul(z, z) == (1, 0)]
print('  x^2 = 1 solutions in Z_5[i]:', len(sq1), sq1)

print('\n== Z_2[i]: (1 + i)^2 =', fmt(ring(2)[2]((1, 1), (1, 1))))

print('\n== For which primes p is Z_p[i] a field? (p < 100)')
field, notfield = [], []
for p in [q for q in range(2, 100) if is_prime(q)]:
    els, add, mul = ring(p)
    has_zd = any(mul(z, w) == (0, 0) for z in els if z != (0, 0) for w in els if w != (0, 0) and w[0] <= z[0])
    minus1_square = any(x * x % p == p - 1 for x in range(p))
    (notfield if has_zd else field).append(p)
    assert has_zd == minus1_square, p
print('  field:', field)
print('  not a field:', notfield)
print('  field primes are exactly those = 3 mod 4:', all(p % 4 == 3 for p in field) and all(p % 4 != 3 for p in notfield))
print('  zero divisors exactly when -1 is a square mod p: True (asserted)')

print('\n== Z_n is an integral domain iff a field iff n prime (n = 2..60)')
ok = True
for n in range(2, 61):
    nz = range(1, n)
    has_zd = any(a * b % n == 0 for a in nz for b in nz)
    all_units = all(any(a * b % n == 1 for b in nz) for a in nz)
    ok &= (not has_zd) == all_units == is_prime(n)
print('  holds:', ok)

print('\n== Cancellation fails in Z_21: 14 * 1 =', 14 % 21, ' 14 * 4 =', 56 % 21)
print('== x^2 = 1 in Z_13:', [x for x in range(13) if x * x % 13 == 1], '; in Z_24:', [x for x in range(24) if x * x % 24 == 1])

print('\n== Norm N(a + bi) = a^2 + b^2 is multiplicative in Z_n[i] (n = 2..7, exhaustive)')
ok = True
for n in range(2, 8):
    els, add, mul = ring(n)
    Nn = lambda z: (z[0] ** 2 + z[1] ** 2) % n
    ok &= all(Nn(mul(z, w)) == Nn(z) * Nn(w) % n for z in els for w in els)
print('  holds:', ok)

print('\n== Square roots of -1 from Wilson: x = ((p-1)/2)! for primes p = 1 mod 4 below 100')
from math import factorial
for p in [q for q in range(5, 100) if is_prime(q) and q % 4 == 1]:
    x = factorial((p - 1) // 2) % p
    print(f'  p={p}: x = {x}, x^2 = {x * x % p} = -1: {x * x % p == p - 1}')
print('  p=13: 6! =', factorial(6), '=', f'13*{factorial(6) // 13} + {factorial(6) % 13}', '; (5 + i)(5 - i) in Z_13[i] =',
      fmt(ring(13)[2]((5, 1), (5, 12))))
print('  p=5: 2! = 2, 2^2 = 4 = -1; (2 + i)(2 - i) = 0 as above')

print('\n== Blocks {a, xa, -a, -xa} when x^2 = -1 in Z_p (p odd prime below 100)')
for p in [q for q in range(3, 100) if all(q % d for d in range(2, int(q ** 0.5) + 1))]:
    roots = [x for x in range(p) if (x * x + 1) % p == 0]
    if not roots:
        assert p % 4 == 3
        continue
    x = roots[0]
    blocks = {frozenset({a, x * a % p, -a % p, -x * a % p}) for a in range(1, p)}
    assert all(len(b) == 4 for b in blocks) and sum(len(b) for b in blocks) == p - 1 and p % 4 == 1
    if p == 13:
        print('  p = 13, x =', x, ':', [[a, x * a % p, -a % p, -x * a % p] for a in (1, 2, 4)])
print('  blocks of four partition the nonzero elements whenever -1 is a square; such p are 1 mod 4, others 3 mod 4: True (asserted)')

# Added in the pedagogical pass (November 2026): numbers for the check-your-understanding questions.
print('\n== Check: cancellation fails in Z_1729 with the running pair')
print('  1001 * 19 mod 1729 =', 1001 * 19 % 1729, ' 1001 * 38 mod 1729 =', 1001 * 38 % 1729)

print('\n== Check: Z_7[i] and Z_17[i]')
for n in (7, 17):
    els, add, mul = ring(n)
    nz = [z for z in els if z != (0, 0)]
    units = [z for z in nz if any(mul(z, w) == (1, 0) for w in els)]
    zd = [z for z in nz if any(mul(z, w) == (0, 0) for w in nz)]
    print(f'  n={n}: {len(els)} elements, {len(units)} units and {len(zd)} zero divisors of {len(nz)} nonzero; squares equal to -1:',
          [x for x in range(n) if (x * x + 1) % n == 0])
els, add, mul = ring(17)
print('  in Z_17[i]: (4 + i)(4 - i) =', mul((4, 1), (4, 16)), ' 4^2 =', 16, '= -1 mod 17')
