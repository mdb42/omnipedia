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
