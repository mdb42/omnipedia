"""Every computed example in the wiki article "The Chinese Remainder Theorem"
(app/content/wiki/chinese-remainder-theorem.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/chinese-remainder-theorem.py
"""
from itertools import product
from math import gcd, lcm, prod


def egcd(a, b):
    """Return (g, s, t) with g = gcd(a, b) = a s + b t (extended Euclidean algorithm)."""
    if b == 0:
        return (a, 1, 0)
    g, s, t = egcd(b, a % b)
    return (g, t, s - (a // b) * t)


def crt(residues, moduli):
    """Solve x = r_i mod n_i for pairwise relatively prime n_i; return (x, N)."""
    x, N = 0, 1
    for r, n in zip(residues, moduli):
        g, s, t = egcd(N, n)
        assert g == 1
        x = (x * n * t + r * N * s) % (N * n)
        N *= n
    return x, N


print('== Z_45 and Z_5 x Z_9')
g, s, t = egcd(5, 9)
print('  Bezout: 5 *', s, '+ 9 *', t, '=', 5 * s + 9 * t)
e1, e2 = (9 * t) % 45, (5 * s) % 45
print('  e1 = 9 * t mod 45 =', e1, '-> (', e1 % 5, ',', e1 % 9, ');  e2 = 5 * s mod 45 =', e2, '-> (', e2 % 5, ',', e2 % 9, ')')
print('  e1^2 =', e1 * e1 % 45, ' e2^2 =', e2 * e2 % 45, ' e1 e2 =', e1 * e2 % 45, ' e1 + e2 =', (e1 + e2) % 45)
x = (2 * e1 + 4 * e2) % 45
print('  x = 2 mod 5, 4 mod 9: 2*36 + 4*10 =', 2 * e1 + 4 * e2, '=', x, 'mod 45; check', x % 5, x % 9)
x2 = (3 * e1 + 7 * e2) % 45
print('  x = 3 mod 5, 7 mod 9:', 3 * e1 + 7 * e2, '->', x2)
phi = {a: (a % 5, a % 9) for a in range(45)}
print('  a -> (a mod 5, a mod 9) bijective:', len(set(phi.values())) == 45)
print('  respects + and x:', all(phi[(a + b) % 45] == ((phi[a][0] + phi[b][0]) % 5, (phi[a][1] + phi[b][1]) % 9) and
                                phi[a * b % 45] == (phi[a][0] * phi[b][0] % 5, phi[a][1] * phi[b][1] % 9)
                                for a in range(45) for b in range(45)))
print('  inverse (u, v) -> 36u + 10v agrees:', all((36 * u + 10 * v) % 45 == next(a for a in range(45) if phi[a] == (u, v))
                                                   for u in range(5) for v in range(9)))
print('  multiples of 9:', sorted({9 * k % 45 for k in range(5)}), '; 36 * 9 mod 45 =', 36 * 9 % 45,
      '; 36 * 27 mod 45 =', 36 * 27 % 45)
print('  examples: 17 ->', phi[17], ' 23 ->', phi[23], ' 17*23 =', 17 * 23, '=', 17 * 23 % 45, 'mod 45 ->', phi[17 * 23 % 45],
      ' coordinatewise:', (17 * 23 % 5, 17 * 23 % 9))

print('\n== Moduli that are not relatively prime')
sol = [x for x in range(60) if x % 6 == 3 and x % 10 == 7]
print('  x = 3 mod 6, 7 mod 10 in 0..59:', sol, '(lcm =', lcm(6, 10), ')')
print('  x = 3 mod 6, 4 mod 10 in 0..59:', [x for x in range(60) if x % 6 == 3 and x % 10 == 4])
print('  Z_54 -> Z_6 x Z_9: image size', len({(a % 6, a % 9) for a in range(54)}), '; lcm(6, 9) =', lcm(6, 9),
      '; 18 -> ', (18 % 6, 18 % 9))
print('  Z_6 x Z_15: 30 (u, v) = 0 for all:', all((30 * u % 6, 30 * v % 15) == (0, 0) for u in range(6) for v in range(15)),
      ' lcm =', lcm(6, 15))

print('\n== Computing through the isomorphism: 7^100 mod 45')
print('  mod 5: 7 =', 7 % 5, ', 2^100 mod 5 =', pow(2, 100, 5), ';  mod 9: 100 mod 6 =', 100 % 6,
      ', 7^4 mod 9 =', pow(7, 4, 9), ', 7^2 mod 9 =', 49 % 9)
print('  recombine 1*36 + 7*10 =', 36 + 70, '=', (36 + 70) % 45, ';  direct pow(7, 100, 45) =', pow(7, 100, 45))

print('\n== Arithmetic with residues: moduli 99, 100, 101')
mods = [99, 100, 101]
print('  pairwise gcds:', [gcd(a, b) for a, b in [(99, 100), (99, 101), (100, 101)]], ' product =', prod(mods))
a, b = 1234, 567
ra, rb = [a % m for m in mods], [b % m for m in mods]
rc = [x * y % m for x, y, m in zip(ra, rb, mods)]
print('  1234 ->', ra, '  567 ->', rb, '  products of residues ->', rc)
print('  recombined:', crt(rc, mods), '  1234 * 567 =', a * b)
print('  intermediate: x = ', crt(rc[:2], mods[:2]), 'mod 9900 from the first two')

print('\n== Square roots of 1')
for n in (45, 24, 8, 3, 1729, 105):
    print('  n =', n, ':', [x for x in range(n) if x * x % n == 1] if n < 200 else len([x for x in range(n) if x * x % n == 1]))
print('  in Z_45 as pairs:', [(x % 5, x % 9) for x in range(45) if x * x % 45 == 1])
print('  Z_1729 roots:', [x for x in range(1729) if x * x % 1729 == 1])

print('\n== Units and phi')
def phi_(n):
    return sum(1 for a in range(1, n + 1) if gcd(a, n) == 1)
print('  phi(45) =', phi_(45), '= phi(5) phi(9) =', phi_(5), '*', phi_(9))
print('  units of Z_45 map onto units of Z_5 x Z_9:',
      sorted(phi[a] for a in range(45) if gcd(a, 45) == 1) == sorted((u, v) for u in range(1, 5) for v in range(9) if gcd(v, 9) == 1))
print('  phi(9) = 9 - 3 =', phi_(9), '; phi(8) =', phi_(8), '; phi(360) =', phi_(360), '= 4 * 6 * 4 =', 4 * 6 * 4,
      '; 360 (1 - 1/2)(1 - 1/3)(1 - 1/5) =', 360 * 1 / 2 * 2 / 3 * 4 / 5)
print('  phi(1001) =', phi_(1001), '; phi(1729) =', phi_(1729))
print('  phi(4) phi(6) =', phi_(4) * phi_(6), ' phi(24) =', phi_(24))

print('\n== Three moduli: Sunzi')
print('  70 mod 3, 5, 7:', (70 % 3, 70 % 5, 70 % 7), ' 21:', (21 % 3, 21 % 5, 21 % 7), ' 15:', (15 % 3, 15 % 5, 15 % 7))
v = 2 * 70 + 3 * 21 + 2 * 15
print('  2*70 + 3*21 + 2*15 =', v, '->', v % 105, '; check', (23 % 3, 23 % 5, 23 % 7))
print('  idempotents mod 105:', 70 * 70 % 105, 21 * 21 % 105, 15 * 15 % 105, ' sum', (70 + 21 + 15) % 105)
print('  crt([2,3,2],[3,5,7]) =', crt([2, 3, 2], [3, 5, 7]))
m = {a: (a % 8, a % 9, a % 5) for a in range(360)}
print('  Z_360 -> Z_8 x Z_9 x Z_5 bijective:', len(set(m.values())) == 360)
print('  6, 10, 15: overall gcd', gcd(gcd(6, 10), 15), ', pairwise', gcd(6, 10), gcd(6, 15), gcd(10, 15),
      ', lcm', lcm(6, 10, 15), '; x = 1 mod 6, 0 mod 10 solvable?', any(x % 6 == 1 and x % 10 == 0 for x in range(30)))

print('\n== RSA decryption with p = 43, q = 71 (RFC 8017 form)')
p, q, d, c = 43, 71, 1357, 1280
dP, dQ = d % (p - 1), d % (q - 1)
qInv = pow(q, -1, p)
m1, m2 = pow(c, dP, p), pow(c, dQ, q)
h = (m1 - m2) * qInv % p
print('  dP =', dP, ' dQ =', dQ, ' qInv =', qInv, ' (71 *', qInv, '=', q * qInv, '=', q * qInv % p, 'mod 43)')
print('  c mod p =', c % p, ' c mod q =', c % q, ' m1 =', m1, ' m2 =', m2, ' h =', h, ' m = m2 + q h =', m2 + q * h)
print('  direct pow(c, d, pq) =', pow(c, d, p * q))
g, s, t = egcd(43, 71)
print('  Bezout 43 *', s, '+ 71 *', t, '=', 43 * s + 71 * t, '; e_p = 71t mod 3053 =', 71 * t % 3053, ' e_q = 43s mod 3053 =', 43 * s % 3053)
print('  5 e_p + 38 e_q mod 3053 =', (5 * (71 * t % 3053) + 38 * (43 * s % 3053)) % 3053)

print('\n== Polynomials: Z_3[x]/(x^2 - 1) and Z_3 x Z_3')
ev = lambda a, b, c: (a + b * c) % 3   # class a + bx evaluated at c
E1, E2 = (2, 2), (2, 1)                # 2 + 2x and 2 + x
print('  e1 = 2 + 2x at 1, 2:', ev(*E1, 1), ev(*E1, 2), ';  e2 = 2 + x at 1, 2:', ev(*E2, 1), ev(*E2, 2))
def pmul(u, v):
    (a, b), (c, d) = u, v
    return ((a * c + b * d) % 3, (a * d + b * c) % 3)   # x^2 = 1
print('  e1^2 =', pmul(E1, E1), ' e2^2 =', pmul(E2, E2), ' e1 e2 =', pmul(E1, E2), ' e1 + e2 =', ((E1[0] + E2[0]) % 3, (E1[1] + E2[1]) % 3))
cls = [(a, b) for a in range(3) for b in range(3)]
psi = {u: (ev(*u, 1), ev(*u, 2)) for u in cls}
print('  [h] -> (h(1), h(-1)) bijective:', len(set(psi.values())) == 9, '; respects x:',
      all(psi[pmul(u, v)] == (psi[u][0] * psi[v][0] % 3, psi[u][1] * psi[v][1] % 3) for u in cls for v in cls))
print('  zero divisors: (x - 1)(x + 1) =', pmul((2, 1), (1, 1)))

print('\n== Checks for the reader (added in the pedagogical pass)')
print('  44 ->', (44 % 5, 44 % 9), ' (-1, -1)')
img54 = {(a % 6, a % 9) for a in range(54)}
print('  Z_54 -> Z_6 x Z_9: (1, 0) in image:', (1, 0) in img54, '; (3, 0) in image:', (3, 0) in img54,
      '; preimages of (3, 0):', [a for a in range(54) if (a % 6, a % 9) == (3, 0)])
print('  2^12 mod 5 =', pow(2, 12, 5), ' 2^12 mod 9 =', pow(2, 12, 9), ' 2^12 mod 45 =', pow(2, 12, 45),
      '; lcm(4, 6) =', lcm(4, 6), '; phi(45) =', sum(1 for a in range(45) if gcd(a, 45) == 1))
print('  smallest k > 0 with a^k = 1 for every unit a of Z_45:',
      min(k for k in range(1, 50) if all(pow(a, k, 45) == 1 for a in range(45) if gcd(a, 45) == 1)))
print('  phi(105) =', sum(1 for a in range(105) if gcd(a, 105) == 1), '= 2 * 4 * 6 =', 2 * 4 * 6)
X = (0, 1)                             # the class of x
print('  [x] ->', psi[X], '; 1*e1 + 2*e2 =', ((E1[0] + 2 * E2[0]) % 3, (E1[1] + 2 * E2[1]) % 3))
m9 = sorted({9 * a % 45 for a in range(45)})
print('  multiples of 9 in Z_45:', m9, '; 36 * y = y for all of them:', all(36 * y % 45 == y for y in m9),
      '; a * y mod 45 is a multiple of 9 for every a in Z_45 and y among them:',
      all(a * y % 45 % 9 == 0 for a in range(45) for y in m9))
