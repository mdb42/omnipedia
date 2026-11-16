"""Every computed example in the wiki article "Basic Properties of Groups"
(app/content/wiki/basic-properties-of-groups.md). Plain Python, no randomness.

Groups come from groupkit.py (same folder); the Rubik's cube moves from the facet model of
rubiks-cube-group.py, read left to right as in that article.

Run with the system Python:
    python tools/experiments/abstract-algebra/basic-properties-of-groups.py
"""
from itertools import product
from math import gcd

from groupkit import U, D, Zn, product_group, dname, lcm, cube_model

U9, D8, Z36 = U(9), D(8), Zn(36)
r, s = (1, 1), (-1, 0)
m = D8.mul


def rp(a):
    return (1, a % 8)


def rps(a):
    return (-1, a % 8)


print('== Inverses and cancellation')
print('  U(9) inverses:', {a: U9.inv(a) for a in U9.el})
latin = all(sorted(row) == list(range(len(G))) and sorted(col) == list(range(len(G)))
            for G in (U9, D8, Z36) for row, col in zip(G.table, zip(*G.table)))
print('  every row and column of the tables of U(9), D_8, Z_36 is a permutation:', latin)
rel = all(m(b, D8.inv(a)) == m(m(a, m(D8.inv(a), b)), D8.inv(a)) for a in D8.el for b in D8.el)
differ = sum(1 for a in D8.el for b in D8.el if m(D8.inv(a), b) != m(b, D8.inv(a)))
print('  D_8: solution y = b a^-1 of ya = b equals a x a^-1 for x = a^-1 b, all pairs:', rel,
      '; pairs (a, b) where x != y:', differ, 'of', 16 * 16)
print('  s r == r^7 s:', m(s, r) == m(rp(7), s), ' but r == r^7:', r == rp(7))

print('\n== Inverse of a product in D_8')
rs = m(r, s)
print('  rs =', dname(rs), ' (rs)^-1 =', dname(D8.inv(rs)))
print('  r^-1 s^-1 =', dname(m(D8.inv(r), D8.inv(s))), ' s^-1 r^-1 =', dname(m(D8.inv(s), D8.inv(r))))
print('  (r^3 s r^2)^-1 =', dname(D8.inv(m(m(rp(3), s), rp(2)))),
      ' = r^-2 s^-1 r^-3 =', dname(m(m(rp(-2), s), rp(-3))))

print('\n== Generalized associativity: bracketings of a product of 4 and 5 factors')


def bracketings(xs):
    if len(xs) == 1:
        return [xs[0]]
    out = []
    for i in range(1, len(xs)):
        for a in bracketings(xs[:i]):
            for b in bracketings(xs[i:]):
                out.append(m(a, b))
    return out


w4 = [rp(3), s, rp(5), rps(2)]
w5 = w4 + [rp(1)]
b4, b5 = bracketings(w4), bracketings(w5)
print('  4 factors:', len(b4), 'bracketings, values', {dname(v) for v in b4})
print('  5 factors:', len(b5), 'bracketings, values', {dname(v) for v in b5})

print('\n== Laws of exponents (all m, n in -30..30)')
ok = all(G.mul(G.pow(a, i), G.pow(a, j)) == G.pow(a, i + j) and G.pow(G.pow(a, i), j) == G.pow(a, i * j)
         for G in (U9, D8) for a in G.el for i in range(-30, 31) for j in range(-30, 31))
print('  a^m a^n = a^(m+n) and (a^m)^n = a^(mn) in U(9) and D_8:', ok)
fails = sum(1 for a in D8.el for b in D8.el if D8.pow(m(a, b), 2) != m(D8.pow(a, 2), D8.pow(b, 2)))
comm_ok = all(D8.pow(m(a, b), k) == m(D8.pow(a, k), D8.pow(b, k))
              for a in D8.el for b in D8.el if m(a, b) == m(b, a) for k in range(-20, 21))
print('  pairs (a, b) in D_8 with (ab)^2 != a^2 b^2:', fails, 'of', 16 * 16,
      '; (ab)^k = a^k b^k for every commuting pair:', comm_ok)

print('\n== Powers in U(9)')
print('  powers of 2:', [U9.pow(2, k) for k in range(0, 13)])
print('  2^100 =', pow(2, 100, 9), ' 100 mod 6 =', 100 % 6, ' 2^4 =', pow(2, 4, 9))
print('  2^-1 =', U9.inv(2), ' 2^-5 =', U9.pow(2, -5), ' 2^1 =', 2, ' (-5 = 1 mod 6)')
print('  orders of powers of 2:', {k: U9.order(U9.pow(2, k)) for k in range(6)})

print('\n== Orders of powers: |a^k| = n / gcd(n, k)')
ok = all(G.order(G.pow(a, k)) == G.order(a) // gcd(G.order(a), k)
         for G in (U9, D8, Z36) for a in G.el for k in range(1, 80))
print('  formula holds in U(9), D_8, Z_36 for k = 1..79:', ok)
print('  Z_36: |8| =', Z36.order(8), ' |30| =', Z36.order(30), ' |27| =', Z36.order(27), ' |1| =', Z36.order(1))
star = {k: 18 // gcd(18, k) for k in (1, 4, 6, 15)}
print('  element of order 18: orders of a, a^4, a^6, a^15 =', star)

cube = cube_model()
RU = cube['parse']('R U')
n = cube['order'](RU)
print('  cube: |RU| =', n)
for k in (2, 14, 15, 21, 30, 35, 52):
    print(f'    (RU)^{k}: order {cube["order"](cube["power"](RU, k))}, formula {n // gcd(n, k)}')
ord7 = [k for k in range(n) if cube['order'](cube['power'](RU, k)) == 7]
print('  exponents k in 0..104 with |(RU)^k| = 7:', ord7, ' count', len(ord7))
full = sum(1 for k in range(n) if gcd(n, k) == 1)
print('  exponents k in 0..104 with gcd(105, k) = 1 (full order 105):', full)
RU2 = cube['then'](RU, RU)
R2U2 = cube['parse']('R2 U2')
diff = sum(1 for i in range(cube['N']) if RU2[i] != R2U2[i])
print('  (RU)^2 == R2 U2:', RU2 == R2U2, '; facets placed differently:', diff)
inv_RU = cube['inv'](RU)
print("  (RU)^-1 == U' R':", inv_RU == cube['parse']("U' R'"), " == R' U':", inv_RU == cube['parse']("R' U'"))

print('\n== Orders in a direct product: Z_5 x U(9)')
P = product_group(Zn(5), U9)
for g in [(3, 2), (1, 8), (0, 4), (2, 7), (4, 1)]:
    print(f'  |{g}| = {P.order(g)}  (lcm of {Zn(5).order(g[0])} and {U9.order(g[1])})')
ok = all(P.order(g) == lcm(Zn(5).order(g[0]), U9.order(g[1])) for g in P.el)
print('  |(g, h)| = lcm(|g|, |h|) for all 30 elements:', ok)
print('  order profile of Z_5 x U(9):', P.order_profile())

print('\n== Check-your-understanding numbers')
x4 = U9.mul(U9.inv(4), 2)
print('  U(9): 4x = 2  ->  x = 4^-1 * 2 =', x4, ' check 4 *', x4, '=', U9.mul(4, x4), '; y 4 = 2 -> y =', U9.mul(2, U9.inv(4)))
RU2inv = cube['inv'](RU2)
UR = cube['parse']("U' R'")
RpUp = cube['parse']("R' U'")
print("  ((RU)^2)^-1 == (U' R')^2:", RU2inv == cube['then'](UR, UR), " == (R' U')^2:", RU2inv == cube['then'](RpUp, RpUp))
print('  U(9): 2^-100 =', U9.pow(2, -100), ' -100 mod 6 =', -100 % 6)
walk = lambda k: sorted({(k * j) % 18 for j in range(18)})
print('  steps of 4 and of 14 around 18 positions visit the same positions:', walk(4) == walk(14),
      ' count:', len(walk(4)), ' orders 18/gcd:', 18 // gcd(18, 4), 18 // gcd(18, 14))
print('  elements of order 30 in Z_5 x U(9):', sum(1 for g in P.el if P.order(g) == 30))

print('\n== Worked problems (reference pass, Nov 2026)')
from groupkit import S, from_cycles, pcycles, Group

# a Latin square that is not a group table: a * b = a - b on Z_3
sub3 = [[(a - b) % 3 for b in range(3)] for a in range(3)]
latin3 = all(sorted(row) == [0, 1, 2] for row in sub3) and all(sorted(sub3[a][b] for a in range(3)) == [0, 1, 2] for b in range(3))
assert latin3 and ((0 - 1) % 3 - 1) % 3 == 1 and (0 - (1 - 1) % 3) % 3 == 0
assert not any(all((e - a) % 3 == a for a in range(3)) for e in range(3))
print('  a - b on Z_3: table', sub3, 'is a Latin square:', latin3,
      '; (0 - 1) - 1 =', ((0 - 1) % 3 - 1) % 3, 'but 0 - (1 - 1) =', (0 - (1 - 1) % 3) % 3, '; no left identity')

# right-hand versions of cancellation and of ya = b, and (g, h)^k = (g^k, h^k), on D_8 and Z_5 x U(9)
assert all((m(b, a) != m(c, a)) or b == c for a in D8.el for b in D8.el for c in D8.el)
assert all([y for y in D8.el if m(y, a) == b] == [m(b, D8.inv(a))] for a in D8.el for b in D8.el)
assert all(P.pow(g, k) == (Zn(5).pow(g[0], k), U9.pow(g[1], k)) for g in P.el for k in range(-12, 13))
# commuting elements: (ab)^n = a^n b^n for negative n too
assert all(D8.pow(m(a, b), n) == m(D8.pow(a, n), D8.pow(b, n))
           for a in D8.el for b in D8.el if m(a, b) == m(b, a) for n in range(-9, 10))
print('  right cancellation, unique solution of ya = b, (g, h)^k = (g^k, h^k), (ab)^n = a^n b^n for commuting a, b: checked')

# Problem 1 (Assignment 13, problem 2): elements of order 10 in Z_15 x S_3
Z15, S3 = Zn(15), S(3)
G = product_group(Z15, S3)
assert len(G) == 90
print('  orders in Z_15:', Z15.order_profile(), ' orders in S_3:', S3.order_profile())
assert Z15.order_profile() == {1: 1, 3: 2, 5: 4, 15: 8} and S3.order_profile() == {1: 1, 2: 3, 3: 2}
t = from_cycles(3, (1, 2))
g = (3, t)
pw = [G.pow(g, k) for k in range(1, 11)]
print('  powers of (3, (1 2)):', [(u, pcycles(p)) for u, p in pw])
assert G.order(g) == 10 and pw[9] == G.e and all(x != G.e for x in pw[:9])
ten = [x for x in G.el if G.order(x) == 10]
print('  elements of order 10:', [(u, pcycles(p)) for u, p in ten], ' count', len(ten))
assert len(ten) == 12
assert sorted(ten) == sorted((u, p) for u in (3, 6, 9, 12) for p in S3.el if S3.order(p) == 2)
assert all(G.order(x) == lcm(Z15.order(x[0]), S3.order(x[1])) for x in G.el)
print('  order profile of Z_15 x S_3:', G.order_profile())
# review: an identity e for a - b on Z_3 would need e = 2a for every a
assert (2 * 0) % 3 == 0 and (2 * 1) % 3 == 2 and len({(2 * a) % 3 for a in range(3)}) > 1
