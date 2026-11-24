"""Every computed example in the wiki article "Subgroups and Cyclic Groups"
(app/content/wiki/subgroups-and-cyclic-groups.md). Plain Python, no randomness.

Groups come from groupkit.py (same folder).

Run with the system Python:
    python tools/experiments/abstract-algebra/subgroups-and-cyclic-groups.py
"""
from itertools import product
from math import gcd

from groupkit import U, D, Zn, product_group, dname, lcm, Group, cube_model


def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def phi(n):
    return sum(1 for a in range(1, n + 1) if gcd(a, n) == 1)


Z36, U9, D8 = Zn(36), U(9), D(8)

# Added in the integrity sweep (November 2026): closure alone is not enough in an infinite group.
from fractions import Fraction
P = {Fraction(2) ** k for k in range(0, 40)}
print('== Nonnegative powers of 2 in Q^x: closed (exponents 0..19), contain 1, miss 1/2')
print('  closed:', all(a * b in P for a in P for b in P if a * b <= 2 ** 39 and a <= 2 ** 19 and b <= 2 ** 19),
      '; 1 in set:', Fraction(1) in P, '; 1/2 in set:', Fraction(1, 2) in P,
      '; powers distinct:', len(P) == 40)

print('== The subgroups of Z_36')
subs = Z36.subgroups()
print('  number of subgroups:', len(subs), ' divisors of 36:', divisors(36))
for H in subs:
    d = min(h for h in H if h) if len(H) > 1 else 0
    gens = sorted(a for a in H if Z36.generated([a]) == H)
    print(f'  <{d}> order {len(H)}: generators {gens}' if len(gens) < 13 else f'  <{d}> order {len(H)}: {len(gens)} generators')
ok = all(Z36.generated([k]) == Z36.generated([gcd(k, 36)]) for k in range(36))
print('  <k> = <gcd(k, 36)> for every k:', ok)
gens36 = [k for k in range(36) if Z36.order(k) == 36]
print('  generators of Z_36:', gens36, len(gens36), ' phi(36) =', phi(36))
ok = all(sum(1 for a in Z36.el if Z36.order(a) == d) == phi(d) for d in divisors(36))
print('  number of elements of order d is phi(d) for each d | 36:', ok,
      {d: phi(d) for d in divisors(36)})
inc = all((Z36.generated([a]) <= Z36.generated([b])) == (a % b == 0)
          for a in divisors(36) for b in divisors(36))
print('  <a> inside <b> exactly when b | a (a, b divisors of 36):', inc)
cover = [(d, d * p) for d in divisors(36) for p in (2, 3) if 36 % (d * p) == 0]
print('  covering pairs (larger subgroup <d>, smaller <dp>):', cover)
print('  <8, 30> =', sorted(Z36.generated([8, 30]))[:6], '... order', len(Z36.generated([8, 30])),
      '= <2>:', Z36.generated([8, 30]) == Z36.generated([2]))
print('  <24> =', sorted(Z36.generated([24])), ' <10> = <2>:', Z36.generated([10]) == Z36.generated([2]),
      ' order of 10:', Z36.order(10))
print('  elements of order 4:', [a for a in Z36.el if Z36.order(a) == 4], ' subgroup of order 4:', sorted(Z36.generated([9])))

print('\n== U(9)')
for H in U9.subgroups():
    print('  subgroup', sorted(H))
print('  generators of U(9):', [a for a in U9.el if U9.order(a) == 6], ' <4> =', U9.cyclic(4), ' <8> =', U9.cyclic(8),
      ' <7> =', U9.cyclic(7))
print('  {1, 2, 4} closed?', all(a * b % 9 in {1, 2, 4} for a in (1, 2, 4) for b in (1, 2, 4)), ' 2*4 =', 2 * 4 % 9)

print('\n== Subgroups of D_8')
subs8 = D8.subgroups()
by = {}
for H in subs8:
    by.setdefault(len(H), []).append(H)
print('  number of subgroups:', len(subs8), {k: len(v) for k, v in sorted(by.items())})
R = frozenset((1, k) for k in range(8))


def describe(H):
    rot = sorted(k for e, k in H if e == 1)
    d = rot[1] if len(rot) > 1 else 8
    refl = sorted(k for e, k in H if e == -1)
    if not refl:
        return f'<r^{d}>' if d < 8 else '{1}'
    i = refl[0]
    return f'<r^{d}, r^{i}s>' if d < 8 else f'<r^{i}s>'


for k in sorted(by):
    print(f'  order {k}:', ', '.join(describe(H) for H in by[k]))
# classification: every subgroup is <r^d> or <r^d, r^i s> with d | 8, 0 <= i < d
cls = set()
for d in divisors(8):
    cls.add(D8.generated([(1, d % 8)]))
    for i in range(d):
        cls.add(D8.generated([(1, d % 8), (-1, i)]))
print('  subgroups = {<r^d>} and {<r^d, r^i s>}:', cls == set(subs8))
for n in range(3, 13):
    G = D(n)
    tau = len(divisors(n))
    sig = sum(divisors(n))
    assert len(G.subgroups()) == tau + sig, n
print('  D_n has tau(n) + sigma(n) subgroups for n = 3..12: True;  D_8: 4 + 15 =', 4 + 15, ' D_7:', 2 + 8)
print('  <s, rs> = D_8:', len(D8.generated([(-1, 0), (-1, 1)])) == 16,
      ' <s, r^2 s> order', len(D8.generated([(-1, 0), (-1, 2)])), '= <r^2, s>:',
      D8.generated([(-1, 0), (-1, 2)]) == D8.generated([(1, 2), (-1, 0)]))
print('  <r^4, s> =', sorted(dname(x) for x in D8.generated([(1, 4), (-1, 0)])))
print('  D_8 cyclic?', D8.is_cyclic(), ' largest order', max(D8.order(a) for a in D8.el))
print('  rotations closed, reflections not: s * rs =', dname(D8.mul((-1, 0), (-1, 1))))

print('\n== Centre of GL_2(Z_5) (a finite check of the GL_2(R) argument)')
p = 5
mats = [(a, b, c, d) for a, b, c, d in product(range(p), repeat=4) if (a * d - b * c) % p]


def mm(X, Y):
    a, b, c, d = X
    e, f, g, h = Y
    return ((a * e + b * g) % p, (a * f + b * h) % p, (c * e + d * g) % p, (c * f + d * h) % p)


GL = Group(mats, mm, 'GL_2(Z_5)', check=False)
Zc = GL.center()
print('  |GL_2(Z_5)| =', len(GL), ' centre:', sorted(Zc))
A, B = (1, 1, 0, 1), (1, 0, 1, 1)
both = [X for X in GL.el if mm(X, A) == mm(A, X) and mm(X, B) == mm(B, X)]
print('  matrices commuting with both [[1,1],[0,1]] and [[1,0],[1,1]]:', sorted(both))

print('\n== Cyclic and non-cyclic direct products')
from math import gcd as _gcd
agree = True
for m_ in range(1, 13):
    for n_ in range(1, 13):
        P = product_group(Zn(m_), Zn(n_))
        cyclic = max(P.order(g) for g in P.el) == len(P)
        agree = agree and cyclic == (_gcd(m_, n_) == 1)
print('  Z_m x Z_n cyclic exactly when gcd(m, n) = 1, all m, n in 1..12:', agree)
for m_, n_, p in [(6, 9, 3), (4, 6, 2)]:
    P = product_group(Zn(m_), Zn(n_))
    H1 = {((j * m_ // p) % m_, 0) for j in range(p)}
    H2 = {(0, (j * n_ // p) % n_) for j in range(p)}
    print(f'  Z_{m_} x Z_{n_}, p = {p}: two subgroups of order p, {sorted(H1)} and {sorted(H2)}, meet in {H1 & H2}')
print('  Z x Z: (1,0) = k(a,b) and (0,1) = j(a,b) has no integer solution (argument in the article; no computation)')

print('\n== Infinite cyclic subgroups and U(23)')
z, mods = 1, []
w = complex(1, 1)
for k in range(1, 9):
    z *= w
    mods.append(round(abs(z) ** 2))
print('  |(1+i)^k|^2 for k = 1..8:', mods, ' (1+i)^4 =', complex(1, 1) ** 4, ' (1+i)^8 =', complex(1, 1) ** 8)
U23 = U(23)
print('  |5| in U(23):', U23.order(5), ' generators of U(23):', len([a for a in U23.el if U23.order(a) == 22]),
      ' phi(22) =', phi(22))

print('\n== The superflip is central (from the cube model)')
cube = cube_model()
SF = cube['parse']("U R2 F B R B2 R U2 L B2 R U' D' R2 F R' L B2 U2 F2")
print('  superflip order', cube['order'](SF), ', commutes with every face turn:',
      all(cube['then'](SF, g) == cube['then'](g, SF) for g in cube['GEN'].values()))

print('\n== Check-your-understanding numbers')
centre8 = sorted(dname(z) for z in D8.el if all(D8.mul(z, g) == D8.mul(g, z) for g in D8.el))
print('  centre of D_8:', centre8)
print('  elements of order 4 in Z_36:', [a for a in Z36.el if Z36.order(a) == 4], ' phi(4) =', phi(4))
D10 = D(10)
print('  D_10: subgroups', len(D10.subgroups()), ' tau(10) + sigma(10) =', len(divisors(10)) + sum(divisors(10)))

print('\n== Worked problems (reference pass, Nov 2026)')
from groupkit import S, from_cycles, pcycles, pmul, pinv

# body: an element commuting with x and y commutes with xy; cyclic iff an element of order |G|
assert all(D8.mul(z, D8.mul(x, y)) == D8.mul(D8.mul(x, y), z)
           for z in D8.el for x in D8.el for y in D8.el
           if D8.mul(z, x) == D8.mul(x, z) and D8.mul(z, y) == D8.mul(y, z))
r4 = (1, 4)
assert all(D8.mul(r4, g) == D8.mul(g, r4) for g in D8.el)
assert len(D8.generated([(-1, 0), (-1, 2)])) == 8 and D8.generated([(-1, 0), (-1, 2)]) == D8.generated([(1, 2), (-1, 0)])
for n_ in range(1, 40):
    assert sum(phi(c) for c in divisors(n_)) == n_
print('  sum of phi(c) over c | n equals n for n = 1..39: True')

# Problem 1 (Assignment 13, problem 3): orders, cyclic or not, generators
for name, G in [('Z_2 x Z_3', product_group(Zn(2), Zn(3))), ('Z_2 x Z_4', product_group(Zn(2), Zn(4))),
                ('U(8)', U(8)), ('U(14)', U(14))]:
    gens = [a for a in G.el if G.order(a) == len(G)]
    print(f'  {name}: order {len(G)}, elements {G.el}, orders {[G.order(a) for a in G.el]}, cyclic {G.is_cyclic()}, generators {gens}')
P23, P24, U8, U14 = product_group(Zn(2), Zn(3)), product_group(Zn(2), Zn(4)), U(8), U(14)
assert len(P23) == 6 and [a for a in P23.el if P23.order(a) == 6] == [(1, 1), (1, 2)]
assert [P23.pow((1, 1), k) for k in range(1, 7)] == [(1, 1), (0, 2), (1, 0), (0, 1), (1, 2), (0, 0)]
assert len(P24) == 8 and not P24.is_cyclic() and P24.order_profile() == {1: 1, 2: 3, 4: 4}
assert all(P24.pow(a, 4) == (0, 0) for a in P24.el)
assert U8.el == [1, 3, 5, 7] and all(a * a % 8 == 1 for a in U8.el) and not U8.is_cyclic()
assert U14.el == [1, 3, 5, 9, 11, 13] and [pow(3, k, 14) for k in range(1, 7)] == [3, 9, 13, 11, 5, 1]
assert [a for a in U14.el if U14.order(a) == 6] == [3, 5]
assert [U14.order(a) for a in U14.el] == [1, 6, 6, 3, 3, 2]
print('  powers of 3 in U(14):', [pow(3, k, 14) for k in range(1, 7)], ' powers of (1,1) in Z_2 x Z_3:',
      [P23.pow((1, 1), k) for k in range(1, 7)])

# Problem 2 (Assignment 13, problem 5): S_4 = <a, b>, a = (1 2), b = (1 2 3 4); products right factor first
S4 = S(4)
a, b = from_cycles(4, (1, 2)), from_cycles(4, (1, 2, 3, 4))
def word(w):
    p = S4.e
    for ch in w:                      # the word is a product; pmul applies the right factor first
        p = pmul(p, {'a': a, 'b': b, 'B': pinv(b)}[ch])
    return p
b2, b3 = pmul(b, b), pmul(b, pmul(b, b))
assert pinv(b) == b3 and pinv(a) == a
targets = {'(3 4)': ('bbabb', from_cycles(4, (3, 4))),
           '(1 4)(2 3)': ('abba', from_cycles(4, (1, 4), (2, 3))),
           '(1 3)(2 4)': ('bb', from_cycles(4, (1, 3), (2, 4))),
           '(1 4 3 2)': ('bbb', from_cycles(4, (1, 4, 3, 2))),
           '(1 4)': ('bbbab', from_cycles(4, (1, 4)))}
for name, (w, p) in targets.items():
    assert word(w) == p, name
    print(f'  {name} = {w}  ->', pcycles(word(w)))
assert word('baB') == from_cycles(4, (2, 3)) and word('bbaBB') == from_cycles(4, (3, 4)) and word('bbbaBBB') == from_cycles(4, (1, 4))
assert word('ab') == from_cycles(4, (2, 3, 4)) and word('ba') == from_cycles(4, (1, 3, 4))
assert pmul(from_cycles(4, (2, 3)), pmul(a, from_cycles(4, (2, 3)))) == from_cycles(4, (1, 3))
assert pmul(from_cycles(4, (3, 4)), pmul(from_cycles(4, (2, 3)), from_cycles(4, (3, 4)))) == from_cycles(4, (2, 4))
assert len(S4.generated([a, b])) == 24
print('  ab =', pcycles(word('ab')), ' ba =', pcycles(word('ba')), ' |<a, b>| =', len(S4.generated([a, b])))
# conjugation relabels: b^k a b^-k = (b^k(1) b^k(2))
for k in range(4):
    bk = S4.pow(b, k)
    assert pmul(bk, pmul(a, pinv(bk))) == from_cycles(4, (bk[0], bk[1]))
# review: the trivial subgroup of a cyclic group is <a^0>
for G_ in (Z36, U(9), U(14)):
    assert set(G_.cyclic(G_.e)) == {G_.e} and G_.pow(G_.el[1], 0) == G_.e

print('\n== Headline numbers asserted (second-opinion pass, Nov 2026)')
# Z_36: nine subgroups, <k> = <gcd(k, 36)>, phi(c) elements of order c, elements of order 4.
assert len(Z36.subgroups()) == 9 == len(divisors(36))
assert all(Z36.generated([k]) == Z36.generated([gcd(k, 36)]) for k in range(36))
assert all([k for k in range(36) if 36 // gcd(k, 36) == c] == [a for a in Z36.el if Z36.order(a) == c]
           and sum(1 for a in Z36.el if Z36.order(a) == c) == phi(c) for c in divisors(36))
assert [phi(c) for c in divisors(36)] == [1, 1, 2, 2, 2, 6, 4, 6, 12] and sum(phi(c) for c in divisors(36)) == 36
assert [a for a in Z36.el if Z36.order(a) == 4] == [9, 27] and sorted(Z36.generated([9])) == [0, 9, 18, 27]
assert Z36.generated([8, 30]) == Z36.generated([2]) and Z36.generated([10]) == Z36.generated([2])
# U(9): four subgroups and the generators 2 and 5.
assert sorted(sorted(H) for H in U9.subgroups()) == [[1], [1, 2, 4, 5, 7, 8], [1, 4, 7], [1, 8]]
assert [a for a in U9.el if U9.order(a) == 6] == [2, 5]
# D_8: 19 subgroups, by order 1, 9, 5, 3, 1; 12 of them cyclic; centre {1, r^4}.
assert len(subs8) == 19 and {k: len(v) for k, v in by.items()} == {1: 1, 2: 9, 4: 5, 8: 3, 16: 1}
assert sum(1 for H in subs8 if any(D8.generated([g]) == H for g in H)) == 12
assert centre8 == sorted(['1', 'r^4'])
# GL_2(Z_5): 480 matrices, centre = the four scalar matrices = the matrices commuting with P and Q.
scalars = [(c, 0, 0, c) for c in range(1, 5)]
assert len(GL) == 480 and sorted(Zc) == scalars and sorted(both) == scalars
# Z_m x Z_n cyclic exactly when gcd(m, n) = 1, m, n = 1..12.
assert all((max(P_.order(g) for g in P_.el) == len(P_)) == (gcd(m_, n_) == 1)
           for m_ in range(1, 13) for n_ in range(1, 13) for P_ in [product_group(Zn(m_), Zn(n_))])
# (1+i)^k and U(23).
assert mods == [2 ** k for k in range(1, 9)]
assert U23.order(5) == 22 and len([a for a in U23.el if U23.order(a) == 22]) == phi(22) == 10
print('  Z_36, U(9), D_8 (19 subgroups, 12 cyclic, centre), GL_2(Z_5), Z_m x Z_n, (1+i)^k, U(23): all asserted')
