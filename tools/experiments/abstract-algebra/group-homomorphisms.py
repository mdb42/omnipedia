"""Every computed example in the wiki article "Group Homomorphisms and Isomorphisms"
(app/content/wiki/group-homomorphisms.md). Plain Python, no randomness.

Groups come from groupkit.py (same folder).

Run with the system Python:
    python tools/experiments/abstract-algebra/group-homomorphisms.py
"""
import cmath
from fractions import Fraction
from itertools import product

from groupkit import (U, D, Zn, S, product_group, dname, is_hom, is_iso, psign, pcycles, Group,
                      cube_model)

U9, D8, Z36, Z6 = U(9), D(8), Zn(36), Zn(6)

print('== U(9) and Z_6')
f = {k: pow(2, k, 9) for k in range(6)}
print('  k -> 2^k:', f, ' isomorphism Z_6 -> U(9):', is_iso(Z6, U9, f))
g = {a: a % 6 for a in U9.el}
print('  a -> a mod 6 is a homomorphism U(9) -> Z_6:', is_hom(U9, Z6, g),
      '; 2*4 =', 2 * 4 % 9, '->', g[8], 'but 2 + 4 -> ', (g[2] + g[4]) % 6)
logs = {v: k for k, v in f.items()}
print('  discrete log 2^k = a:', logs)

print('\n== Maps out of D_8')
sign = {x: x[0] for x in D8.el}
PM = Group([1, -1], lambda a, b: a * b, '{1,-1}')
print('  rotation/reflection sign is a homomorphism D_8 -> {1,-1}:', is_hom(D8, PM, sign),
      ' kernel:', sorted(dname(x) for x in D8.el if sign[x] == 1))
bad = {x: x[1] for x in D8.el}
Z8 = Zn(8)
fails = [(a, b) for a in D8.el for b in D8.el if bad[D8.mul(a, b)] != (bad[a] + bad[b]) % 8]
print('  r^a s^i -> a is a homomorphism D_8 -> Z_8:', not fails, ' e.g. (r^3 s)(r^2):',
      dname(D8.mul((-1, 3), (1, 2))), '->', bad[D8.mul((-1, 3), (1, 2))], 'but 3 + 2 =', 5)
vert = {x: tuple(((x[0] * v + x[1]) % 8) + 1 for v in range(8)) for x in D8.el}
S8mul = lambda p, q: tuple(p[q[i] - 1] for i in range(8))
img = Group(list(set(vert.values())), S8mul, check=False)
print('  vertex map D_8 -> S_8 one-to-one homomorphism:', all(vert[D8.mul(a, b)] == S8mul(vert[a], vert[b])
                                                             for a in D8.el for b in D8.el),
      len(set(vert.values())) == 16, ' image order', len(img))

print('\n== Sign on S_5')
S5 = S(5)
print('  sgn(ab) = sgn(a) sgn(b) for all pairs:', all(psign(S5.mul(a, b)) == psign(a) * psign(b)
                                                       for a in S5.el for b in S5.el),
      ' kernel size', sum(1 for a in S5.el if psign(a) == 1))

print('\n== Reductions and kernels')
red = {a: a % 9 for a in Z36.el}
print('  Z_36 -> Z_9, a -> a mod 9 homomorphism:', is_hom(Z36, Zn(9), red),
      ' kernel', [a for a in Z36.el if red[a] == 0], ' onto:', set(red.values()) == set(range(9)))
print('  |1| in Z_36 =', Z36.order(1), ' |image| =', Zn(9).order(1), ' |30| =', Z36.order(30), '-> |3| in Z_9 =', Zn(9).order(3))
f_same = sorted({(a, b) for a in Z36.el for b in Z36.el if red[a] == red[b] and (a - b) % 36 not in (0, 9, 18, 27)})
print('  a, b with the same image but a - b not in the kernel:', f_same)
print('  |8| in Z_36 =', Z36.order(8), ' |8| in Z_9 =', Zn(9).order(8))
print('  elements of Z_36 sent to 5 in Z_9:', [a for a in Z36.el if red[a] == 5])


def homs_from_cyclic(n, G):
    """Homomorphisms Z_n -> G: try every image g of 1 and test the rule k -> g^k on all pairs."""
    out = []
    for gimg in G.el:
        h = {k: G.pow(gimg, k) for k in range(n)}
        if all(h[(a + b) % n] == G.mul(h[a], h[b]) for a in range(n) for b in range(n)):
            out.append(gimg)
    return out


for n, G in [(36, U9), (6, D8), (8, D8), (12, D8), (9, D8), (4, U9)]:
    hs = homs_from_cyclic(n, G)
    pred = [x for x in G.el if G.pow(x, n) == G.e]
    print(f'  homomorphisms Z_{n} -> {G.name}: {len(hs)}; elements with g^{n} = e: {len(pred)}; same set: {set(hs) == set(pred)}')

print('\n== Groups of order 16: orders of elements')
U32 = U(32)
groups16 = [Zn(16), product_group(Zn(2), Zn(8)), product_group(Zn(4), Zn(4)), U32, D8]
for G in groups16:
    print(f'  {G.name:12s} abelian {G.is_abelian()!s:5s} cyclic {G.is_cyclic()!s:5s} orders {G.order_profile()}')
print('  U(32) =', U32.el)
print('  |3| =', U32.order(3), ' |31| =', U32.order(31), ' powers of 3:', [pow(3, j, 32) for j in range(8)])
print('  3^j mod 8:', sorted({pow(3, j, 32) % 8 for j in range(8)}), ' -3^j mod 8:', sorted({(-pow(3, j, 32)) % 8 for j in range(8)}))
Z2Z8 = product_group(Zn(2), Zn(8))
phi = {(i, j): (pow(-1, i) * pow(3, j, 32)) % 32 for i, j in Z2Z8.el}
print('  (i, j) -> (-1)^i 3^j is an isomorphism Z_2 x Z_8 -> U(32):', is_iso(Z2Z8, U32, phi))
print('  grid rows i = 0, 1:', [[phi[(i, j)] for j in range(8)] for i in range(2)])
print('  elements of order 2 in U(32):', [a for a in U32.el if U32.order(a) == 2],
      ' in Z_4 x Z_4:', [g for g in groups16[2].el if groups16[2].order(g) == 2])
# Z_4 x| Z_4: pairs (i, j) with (i, j)(k, l) = (i + (-1)^j k, j + l), i.e. b a b^-1 = a^-1
SD = Group([(i, j) for i in range(4) for j in range(4)],
           lambda x, y: ((x[0] + (-1) ** x[1] * y[0]) % 4, (x[1] + y[1]) % 4), 'Z_4 x| Z_4')
print(f'  {SD.name:12s} abelian {SD.is_abelian()!s:5s} cyclic {SD.is_cyclic()!s:5s} orders {SD.order_profile()}',
      ' same profile as Z_4 x Z_4:', SD.order_profile() == groups16[2].order_profile())

print('\n== Cyclic groups')
mu8 = [cmath.exp(2j * cmath.pi * k / 8) for k in range(8)]
ok = all(abs(mu8[(a + b) % 8] - mu8[a] * mu8[b]) < 1e-12 for a in range(8) for b in range(8))
print('  k -> omega^k respects operations Z_8 -> mu_8:', ok)
crt = {k: (k % 4, k % 9) for k in range(36)}
print('  Z_36 -> Z_4 x Z_9, k -> (k mod 4, k mod 9) isomorphism:', is_iso(Z36, product_group(Zn(4), Zn(9)), crt))
P = product_group(Zn(5), U9)
gen = (3, 2)
iso = {k: P.pow(gen, k) for k in range(30)}
print('  Z_30 -> Z_5 x U(9), k -> (3,2)^k isomorphism:', is_iso(Zn(30), P, iso), ' (3,2)^7 =', iso[7])
rot = {k: (1, k) for k in range(8)}
print('  rotations of D_8 form a copy of Z_8:', all(D8.mul(rot[a], rot[b]) == rot[(a + b) % 8] for a in range(8) for b in range(8)))
U23 = U(23)
print('  |U(23)| =', len(U23), ' |5| =', U23.order(5), ' k -> 5^k isomorphism Z_22 -> U(23):',
      is_iso(Zn(22), U23, {k: pow(5, k, 23) for k in range(22)}))
ord11 = sorted(a for a in U23.el if U23.order(a) == 11)
print('  elements of order 11 in U(23):', len(ord11), ord11,
      ' = 5^k for even k in 2..20:', ord11 == sorted(pow(5, k, 23) for k in range(2, 21, 2)))


print('\n== Conjugation in D_8')
s, r = (-1, 0), (1, 1)
cs = {x: D8.mul(D8.mul(s, x), D8.inv(s)) for x in D8.el}
cr = {x: D8.mul(D8.mul(r, x), D8.inv(r)) for x in D8.el}
print('  x -> s x s^-1 automorphism:', is_iso(D8, D8, cs), {dname(x): dname(cs[x]) for x in [(1, 1), (1, 3), (-1, 1), (-1, 2)]})
print('  x -> r x r^-1 automorphism:', is_iso(D8, D8, cr), {dname(x): dname(cr[x]) for x in [(1, 3), (-1, 0), (-1, 1), (-1, 5)]})
print('  orders preserved by conjugation (all c, x):',
      all(D8.order(D8.mul(D8.mul(c, x), D8.inv(c))) == D8.order(x) for c in D8.el for x in D8.el))

print('\n== The cube: corner positions')
cube = cube_model()
FAC, Nf = cube['FACETS'], cube['N']


def corner_perm(m):
    out = {}
    for i, (p, n) in enumerate(FAC):
        if all(c != 0 for c in p):
            out[p] = FAC[m[i]][0]
    return out


commu = cube['parse']("R U R' U'")
sq = cube['then'](commu, commu)
cp = corner_perm(sq)
print("  (R U R' U')^2 fixes every corner position:", all(cp[p] == p for p in cp),
      ' but is not the identity:', sq != cube['ID'])
F, R = cube['GEN']['F'], cube['GEN']['R']
FR, RF = cube['then'](F, R), cube['then'](R, F)
print("  F' (FR) F == RF:", cube['then'](cube['then'](cube['inv'](F), FR), F) == RF,
      ' orders', cube['order'](FR), cube['order'](RF))
