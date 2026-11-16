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

print('\n== Worked problems (reference pass, Nov 2026)')
from groupkit import from_cycles, pmul, pinv

# body: reduction Z_n -> Z_m is a well-defined homomorphism onto Z_m exactly when m | n (small cases)
for n_ in range(1, 25):
    for m_ in range(1, 25):
        well = all((a % n_ != b % n_) or (a % m_ == b % m_) for a in range(2 * n_) for b in range(2 * n_))
        assert well == (n_ % m_ == 0)
        if well:
            assert is_hom(Zn(n_), Zn(m_), {a: a % m_ for a in range(n_)})
            assert {a % m_ for a in range(n_)} == set(range(m_))
print('  [a]_n -> [a]_m is well defined exactly when m | n (n, m up to 24), and is then a homomorphism onto Z_m')

# Problem 1 (Assignment 13, problem 6): D_6 on the hexagon's corners 1..6 (numbered clockwise)
D6, S6 = D(6), S(6)
lab = lambda x: 6 if x % 6 == 0 else x % 6                 # corner label of the class x modulo 6
fperm = {g: tuple(lab(g[0] * j + g[1]) for j in range(1, 7)) for g in D6.el}
rr, ss = (1, 1), (-1, 1)                                   # r: j -> j + 1;  s: j -> 1 - j = 7 - j
assert fperm[rr] == from_cycles(6, (1, 2, 3, 4, 5, 6)) and fperm[ss] == from_cycles(6, (1, 6), (2, 5), (3, 4))
assert D6.order(rr) == 6 and D6.order(ss) == 2 and D6.mul(rr, ss) == D6.mul(ss, D6.pow(rr, 5))
assert all(fperm[D6.mul(a, b)] == pmul(fperm[a], fperm[b]) for a in D6.el for b in D6.el)
assert len(set(fperm.values())) == 12
listed = [D6.pow(rr, k) for k in range(6)] + [D6.mul(ss, D6.pow(rr, k)) for k in range(6)]
assert len(set(listed)) == 12
names = ['1', 'r', 'r^2', 'r^3', 'r^4', 'r^5', 's', 'sr', 'sr^2', 'sr^3', 'sr^4', 'sr^5']
for nm, g in zip(names, listed):
    print(f'  f({nm}) = {pcycles(fperm[g])}   images of 1..6: {fperm[g]}')
want = {'s': ((1, 6), (2, 5), (3, 4)), 'r': ((1, 2, 3, 4, 5, 6),), 'r^2': ((1, 3, 5), (2, 4, 6)),
        'r^3': ((1, 4), (2, 5), (3, 6)), 'sr': ((1, 5), (2, 4))}
for nm, cyc in want.items():
    assert fperm[listed[names.index(nm)]] == from_cycles(6, *cyc), nm
assert all(fperm[D6.mul(ss, D6.pow(rr, k))] == tuple(lab(7 - k - j) for j in range(1, 7)) for k in range(6))
assert len(S6.generated([fperm[rr], fperm[ss]])) == 12
D3 = D(3)
f3 = {g: tuple(3 if (g[0] * j + g[1]) % 3 == 0 else (g[0] * j + g[1]) % 3 for j in range(1, 4)) for g in D3.el}
assert is_iso(D3, S(3), f3)
print('  f is a one-to-one homomorphism D_6 -> S_6 with image of order 12; for n = 3 it is an isomorphism D_3 -> S_3')

# Problem 2 (Assignment 14, problem 2): D_6, U(13), U(21)
U13, U21 = U(13), U(21)
for G in (D6, U13, U21):
    print(f'  {G.name}: order {len(G)}, abelian {G.is_abelian()}, cyclic {G.is_cyclic()}, orders {G.order_profile()}')
assert len(D6) == len(U13) == len(U21) == 12
assert not D6.is_abelian() and U13.is_cyclic() and U21.is_abelian() and not U21.is_cyclic()
assert [pow(2, k, 13) for k in range(1, 13)] == [2, 4, 8, 3, 6, 12, 11, 9, 5, 10, 7, 1]
assert U21.el == [1, 2, 4, 5, 8, 10, 11, 13, 16, 17, 19, 20]
assert [U21.order(a) for a in U21.el] == [1, 6, 3, 6, 2, 6, 6, 2, 3, 6, 6, 2]
assert [a for a in U21.el if U21.order(a) == 2] == [8, 13, 20] and [a for a in U13.el if U13.order(a) == 2] == [12]
assert (8 * 8, 13 * 13, 20 * 20) == (64, 169, 400) and 64 % 21 == 169 % 21 == 400 % 21 == 1
assert D6.mul(rr, ss) != D6.mul(ss, rr)
assert D6.order_profile() == {1: 1, 2: 7, 3: 2, 6: 2} and U21.order_profile() == {1: 1, 2: 3, 3: 2, 6: 6}
assert U13.order_profile() == {1: 1, 2: 1, 3: 2, 4: 2, 6: 2, 12: 4}
print('  powers of 2 in U(13):', [pow(2, k, 13) for k in range(1, 13)], ' orders in U(21):',
      {a: U21.order(a) for a in U21.el})

# Problem 3 (Assignment 14, problem 7): U(5) and U(10)
U5, U10 = U(5), U(10)
assert [pow(2, k, 5) for k in range(1, 5)] == [2, 4, 3, 1] and [pow(3, k, 10) for k in range(1, 5)] == [3, 9, 7, 1]
theta = {pow(2, k, 5): pow(3, k, 10) for k in range(4)}
assert theta == {1: 1, 2: 3, 4: 9, 3: 7} and is_iso(U5, U10, theta)
from itertools import permutations as _perms
isos = [dict(zip(U5.el, im)) for im in _perms(U10.el) if is_iso(U5, U10, dict(zip(U5.el, im)))]
print('  2^k -> 3^k:', theta, ' isomorphism:', is_iso(U5, U10, theta), ' all isomorphisms U(5) -> U(10):', isos)
assert len(isos) == 2 and sorted(i[2] for i in isos) == [3, 7]
assert {(a, b): a * b % 5 for a in U5.el for b in U5.el} and all(theta[a * b % 5] == theta[a] * theta[b] % 10 for a in U5.el for b in U5.el)
red5 = {a: a % 5 for a in U10.el}
assert is_iso(U10, U5, red5) and {v: k for k, v in red5.items()} in isos
assert {pow(2, k, 5): pow(7, k, 10) for k in range(4)} == {1: 1, 2: 7, 4: 9, 3: 3}
print('  reduction modulo 5 is an isomorphism U(10) -> U(5):', is_iso(U10, U5, red5))

# review: at most one element of order 2 in a cyclic group of order 12; three in U(21)
Z12_ = Zn(12)
assert [a for a in Z12_.el if Z12_.order(a) == 2] == [6]
assert len({frozenset(U21.cyclic(x)) for x in (8, 13, 20)}) == 3 and all(set(U21.cyclic(x)) == {1, x} for x in (8, 13, 20))

# review: the corner map of the cube. c_M sends a corner position to where M carries its cubie;
# c_{MN} = c_N o c_M, so M -> c_M^-1 is a homomorphism into S_8 (right factor first), M -> c_M is not
import random
CORN = sorted({p for p, n in FAC if all(c != 0 for c in p)})
cnum = {p: i + 1 for i, p in enumerate(CORN)}


def c_of(m):
    cpm = corner_perm(m)
    return tuple(cnum[cpm[p]] for p in CORN)


rng = random.Random(532)
tokens = [f + suf for f in 'UDFBRL' for suf in ('', "'", '2')]
rand_move = lambda: cube['parse'](' '.join(rng.choice(tokens) for _ in range(rng.randint(1, 12))))
ok_rule = ok_inv = True
fails_plain = 0
for _ in range(500):
    Mv, Nv = rand_move(), rand_move()
    cM, cN, cMN = c_of(Mv), c_of(Nv), c_of(cube['then'](Mv, Nv))
    ok_rule = ok_rule and cMN == pmul(cN, cM)
    ok_inv = ok_inv and pinv(cMN) == pmul(pinv(cM), pinv(cN))
    fails_plain += cMN != pmul(cM, cN)
assert ok_rule and ok_inv and fails_plain > 0
assert c_of(F) != c_of(R) and c_of(cube['then'](F, R)) != pmul(c_of(F), c_of(R))
print('  cube corners, 500 random pairs: c_MN = c_N o c_M:', ok_rule, '; M -> c_M^-1 respects products:', ok_inv,
      '; M -> c_M fails on', fails_plain, 'pairs')

# review: (R U R' U')^2 fixes every corner position, twists four corners and moves three edges
corner_fac = [i for i, (p, n) in enumerate(FAC) if all(c != 0 for c in p)]
edge_fac = [i for i, (p, n) in enumerate(FAC) if sum(1 for c in p if c != 0) == 2]
assert len(corner_fac) == 24 and len(edge_fac) == 24
twisted = {FAC[i][0] for i in corner_fac if sq[i] != i}
moved_edges = {FAC[i][0] for i in edge_fac if FAC[sq[i]][0] != FAC[i][0]}
assert all(FAC[sq[i]][0] == FAC[i][0] for i in corner_fac) and c_of(sq) == tuple(range(1, 9))
assert len(twisted) == 4 and len(moved_edges) == 3
print("  (R U R' U')^2: corners twisted in place:", len(twisted), ' edges moved:', len(moved_edges))
