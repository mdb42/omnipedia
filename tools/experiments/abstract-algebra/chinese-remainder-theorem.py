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

print('\n== Worked problems (reference pass, Nov 2026)')
# Statements written out in the reference pass.
assert (9, 5) == (5 * 1 + 4, 4 * 1 + 1) and 5 * 2 - 9 == 1 and 178 == 3 * 45 + 43 and (43 % 5, 43 % 9) == (3, 7)
print('  9 = 5*1 + 4, 5 = 4*1 + 1, 1 = 5*2 - 9; 178 = 3*45 + 43:', True)
for m_ in range(1, 13):
    for n_ in range(1, 13):
        d_, s_, t_ = egcd(m_, n_)
        for a_ in range(m_):
            for b_ in range(n_):
                sols = [x for x in range(lcm(m_, n_)) if x % m_ == a_ and x % n_ == b_]
                if (a_ - b_) % d_ == 0:
                    q_ = (a_ - b_) // d_
                    x_ = a_ - m_ * s_ * q_
                    assert x_ % m_ == a_ and x_ % n_ == b_ and len(sols) == 1
                else:
                    assert sols == []
print('  x = a - msq solves the pair exactly when d | a - b, one class mod lcm, for all m, n <= 12: True')
assert 6 * 2 + 10 * (-1) == 2 and 3 - 6 * 2 * (-2) == 27 and (27 % 6, 27 % 10) == (3, 7)
assert all((u_ * 36 + v_ * 10) % 45 == ((u_ + 5 * j) * 36 + (v_ + 9 * k) * 10) % 45
           for u_ in range(5) for v_ in range(9) for j in range(-2, 3) for k in range(-2, 3))
print('  27 = 3 - 6*2*(-2); the rule (u, v) -> 36u + 10v does not depend on the representatives: True')
assert all(36 * ((u_ + v_) % 5) % 45 == (36 * u_ + 36 * v_) % 45 and 36 * (u_ * v_ % 5) % 45 == (36 * u_) * (36 * v_) % 45
           for u_ in range(5) for v_ in range(5)) and len({36 * u_ % 45 for u_ in range(5)}) == 5
print('  u -> 36u is a one-to-one homomorphism Z_5 -> Z_45: True')
assert (70 * 70, 21 * 21, 15 * 15) == (46 * 105 + 70, 4 * 105 + 21, 2 * 105 + 15)
assert (70 * 21, 70 * 15, 21 * 15) == (14 * 105, 10 * 105, 3 * 105)
pw = [pow(2, k, 45) for k in range(1, 13)]
print('  powers of 2 mod 45:', pw)
assert pw == [2, 4, 8, 16, 32, 19, 38, 31, 17, 34, 23, 1]
assert all(pow(a_, 12, 45) == 1 for a_ in range(45) if gcd(a_, 45) == 1)
E = [10100 * 50, 9999 * 99, 9900 * 51]
assert E == [505000, 989901, 504900] and (10100 % 99, 9999 % 100, 9900 % 101) == (2, 99, 2)
assert [(e % 99, e % 100, e % 101) for e in E] == [(1, 0, 0), (0, 1, 0), (0, 0, 1)] and sum(E) % 999900 == 1
assert (46 * 72, 34 * 67, 22 * 62) == (3312, 2278, 1364)
tot = 45 * E[0] + 78 * E[1] + 51 * E[2]
print('  idempotents mod 999900:', E, '; 45 e1 + 78 e2 + 51 e3 =', tot, '= 125 * 999900 +', tot - 125 * 999900)
assert tot == 125687178 and tot - 125 * 999900 == 699678 == 1234 * 567
assert [x * x % 9 for x in range(9)] == [0, 1, 4, 0, 7, 7, 0, 4, 1]
assert [(36 * u_ + 10 * v_, (36 * u_ + 10 * v_) % 45) for u_, v_ in ((1, 1), (4, 8), (1, 8), (4, 1))] == \
       [(46, 1), (224, 44), (116, 26), (154, 19)]
print('  square roots of 1 in Z_45 from the pairs (1,1), (4,8), (1,8), (4,1): 1, 44, 26, 19')
assert (71, 43, 28, 15, 13) == (43 + 28, 28 + 15, 15 + 13, 13 + 2, 6 * 2 + 1)
assert 1 == 13 - 6 * 2 == 7 * 13 - 6 * 15 == 7 * 28 - 13 * 15 == 20 * 28 - 13 * 43 == 20 * 71 - 33 * 43
print('  Euclid for 71 and 43: 1 = 20*71 - 33*43: True')
for mods_ in ([3, 5, 7], [99, 100, 101], [4, 9, 5, 7], [8, 9, 5]):
    N_ = prod(mods_)
    es = []
    for n_ in mods_:
        M_ = N_ // n_
        g_, s_, t_ = egcd(n_, M_)
        assert g_ == 1
        es.append(M_ * t_ % N_)
    assert all(e % n_ == (1 if i == j else 0) for i, e in enumerate(es) for j, n_ in enumerate(mods_))
    assert all(e * e % N_ == e for e in es) and sum(es) % N_ == 1
    if mods_ == [3, 5, 7]:
        assert es == [70, 21, 15] and (35 % 3, 21 % 5, 15 % 7) == (2, 1, 1)
        print('  Sunzi: M_i = 35, 21, 15; e_i =', es)
print('  e_i = M_i t_i is 1 mod n_i and 0 mod the others, for four sets of moduli: True')
# Lagrange interpolation over Z_7: every choice of values at 3 distinct points comes from one polynomial of degree < 3.
pts = [1, 3, 6]
polys = list(product(range(7), repeat=3))
vals = {tuple(sum(c_ * x ** i for i, c_ in enumerate(pl)) % 7 for x in pts) for pl in polys}
assert len(vals) == 343 == len(polys)
print('  Z_7, points 1, 3, 6: the 343 polynomials of degree < 3 take the 343 value triples once each: True')
assert (pmul(E1, E1), pmul(E2, E2), pmul(E1, E2)) == ((2, 2), (2, 1), (0, 0))

# Problem 1: f(x, y) = 4x + 9y from Z_3 x Z_4 to Z_12.
dom = [(x, y) for x in range(3) for y in range(4)]
f12 = lambda u: (4 * u[0] + 9 * u[1]) % 12
dadd = lambda u, v: ((u[0] + v[0]) % 3, (u[1] + v[1]) % 4)
dmul = lambda u, v: (u[0] * v[0] % 3, u[1] * v[1] % 4)
assert all((4 * (x + 3 * j) + 9 * (y + 4 * k)) % 12 == f12((x, y)) for x, y in dom for j in range(-3, 4) for k in range(-3, 4))
hom = all(f12(dadd(u, v)) == (f12(u) + f12(v)) % 12 and f12(dmul(u, v)) == f12(u) * f12(v) % 12 for u in dom for v in dom)
bij = len({f12(u) for u in dom}) == 12
print('  f(x, y) = 4x + 9y: well defined: True ; respects + and x on all 144 pairs:', hom, '; bijective:', bij)
assert hom and bij and f12((1, 1)) == 1
g_, s_, t_ = egcd(3, 4)
assert (s_, t_) == (-1, 1) and (4 * t_) % 12 == 4 and (3 * s_) % 12 == 9
assert all((f12(u) % 3, f12(u) % 4) == u for u in dom)
print('  Bezout 3*(-1) + 4*1 = 1; e1 = 4, e2 = 9; theta(f(x, y)) = (x, y) for all 12 pairs: True')
print('  table of values:')
for x in range(3):
    print('    x =', x, ':', [f12((x, y)) for y in range(4)])
assert [[f12((x, y)) for y in range(4)] for x in range(3)] == [[0, 9, 6, 3], [4, 1, 10, 7], [8, 5, 2, 11]]
assert (16 % 12, 36 % 12, 81 % 12, 4 * 9 % 12, (4 + 9) % 12) == (4, 0, 9, 0, 1)
assert dmul((2, 3), (1, 2)) == (2, 2) and (f12((2, 3)), f12((1, 2)), 11 * 10, f12((2, 2))) == (11, 10, 9 * 12 + 2, 2)
homs = []
for a_ in range(12):
    for b_ in range(12):
        if 3 * a_ % 12 or 4 * b_ % 12:
            continue                                       # not well defined
        h_ = lambda u: (a_ * u[0] + b_ * u[1]) % 12
        if all(h_(dadd(u, v)) == (h_(u) + h_(v)) % 12 and h_(dmul(u, v)) == h_(u) * h_(v) % 12 for u in dom for v in dom):
            homs.append((a_, b_, len({h_(u) for u in dom}) == 12, h_((1, 1))))
print('  (a, b) with ax + by a well-defined homomorphism, [bijective, value at (1,1)]:', homs)
assert homs == [(0, 0, False, 0), (0, 9, False, 9), (4, 0, False, 4), (4, 9, True, 1)]
assert [a_ for a_ in range(12) if 3 * a_ % 12 == 0] == [0, 4, 8] and [b_ for b_ in range(12) if 4 * b_ % 12 == 0] == [0, 3, 6, 9]
assert (8 * 8 % 12, 3 * 3 % 12, 6 * 6 % 12) == (4, 9, 0)

# Added with the independent review.
assert all((pow(a_, 12) - 1) % 45 == 0 for a_ in range(45) if gcd(a_, 45) == 1)
for mods_ in ([3, 5, 7], [99, 100, 101], [4, 9, 5, 7]):
    N_ = prod(mods_)
    es = [(N_ // n_) * egcd(n_, N_ // n_)[2] % N_ for n_ in mods_]
    assert all(es[i] * es[j] % N_ == (es[i] if i == j else 0) for i in range(len(es)) for j in range(len(es)))
    assert all((N_ // n_) * egcd(n_, N_ // n_)[2] == 1 - n_ * egcd(n_, N_ // n_)[1] for n_ in mods_)
assert all((36 * u_) % 45 == next(a_ for a_ in range(45) if (a_ % 5, a_ % 9) == (u_, 0)) for u_ in range(5))
assert phi_(360) == phi_(72) * phi_(5) == phi_(8) * phi_(9) * phi_(5)
assert [(16 * x + 9 * y) % 12 for x in range(3) for y in range(4)] == [f12((x, y)) for x in range(3) for y in range(4)]
print('  review: e_i e_j = 0, e_i^2 = e_i, e_i = 1 - n_i s_i; u -> 36u is theta^-1(u, 0); phi(360) by induction; 16x + 9y = 4x + 9y: True')
