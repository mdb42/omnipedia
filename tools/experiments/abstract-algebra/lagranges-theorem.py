"""Every computed example in the wiki article "Cosets and Lagrange's Theorem"
(app/content/wiki/lagranges-theorem.md). Plain Python, no randomness.

Conventions as in groupkit.py: D_8 acts on vertex labels Z_8, (e, k) is x -> e x + k,
r = (1, 1), s = (-1, 0), and r^a s = (-1, a). Products are composites, right factor first.
The cube group is loaded from rubiks-cube-group.py (its report is run silently).

Run with the system Python:
    python tools/experiments/abstract-algebra/lagranges-theorem.py
"""
import contextlib
import io
from math import factorial, gcd
from pathlib import Path

from groupkit import Zn, U, D, S, dname, from_cycles, pmul, pinv, pcycles, psign

HERE = Path(__file__).resolve().parent


def names(G, X):
    return '{' + ', '.join(G.show(x) for x in sorted(X, key=lambda x: G.idx[x])) + '}'


def left_cosets(G, H):
    out = []
    for g in G.el:
        c = frozenset(G.mul(g, h) for h in H)
        if c not in out:
            out.append(c)
    return out


def right_cosets(G, H):
    out = []
    for g in G.el:
        c = frozenset(G.mul(h, g) for h in H)
        if c not in out:
            out.append(c)
    return out


# ---------------------------------------------------------------- D_8
D8 = D(8)
r, s = (1, 1), (-1, 0)
R = lambda a: D8.pow(r, a)           # noqa: E731
RS = lambda a: D8.mul(D8.pow(r, a), s)  # noqa: E731
H = D8.generated([R(4), s])
print('== D_8 and H = <r^4, s>')
print('  H =', names(D8, H), ' |H| =', len(H))
L = left_cosets(D8, H)
Rt = right_cosets(D8, H)
print('  left cosets gH:')
for c in L:
    print('    ', names(D8, c))
print('  right cosets Hg:')
for c in Rt:
    print('    ', names(D8, c))
print('  number of left cosets', len(L), ' right cosets', len(Rt), ' |D_8|/|H| =', len(D8) // len(H))
print('  rH =', names(D8, {D8.mul(r, h) for h in H}), ' Hr =', names(D8, {D8.mul(h, r) for h in H}))
same = [g for g in D8.el if {D8.mul(g, h) for h in H} == {D8.mul(h, g) for h in H}]
print('  g with gH = Hg:', names(D8, same), ' (', len(same), 'elements; equals <r^2, s>:',
      set(same) == set(D8.generated([R(2), s])), ')')
# the left coset of a given element, and the coset-equality test a^-1 b in H
a, b = R(3), RS(7)
print('  r^3 H =', names(D8, {D8.mul(a, h) for h in H}), '; (r^3)^-1 (r^7 s) =', dname(D8.mul(D8.inv(a), b)),
      'in H:', D8.mul(D8.inv(a), b) in H)
a, b = R(1), RS(3)
print('  r H contains r^3 s?', RS(3) in {D8.mul(R(1), h) for h in H}, '; r^-1 (r^3 s) =', dname(D8.mul(D8.inv(a), b)))
# congruence modulo H is an equivalence relation whose classes are the left cosets
rel = {(x, y) for x in D8.el for y in D8.el if D8.mul(D8.inv(x), y) in H}
refl = all((x, x) in rel for x in D8.el)
sym = all((y, x) in rel for (x, y) in rel)
trans = all((x, z) in rel for (x, y) in rel for (y2, z) in rel if y == y2)
classes = {frozenset(y for y in D8.el if (x, y) in rel) for x in D8.el}
print('  x ~ y iff x^-1 y in H: reflexive', refl, 'symmetric', sym, 'transitive', trans,
      ' classes = left cosets:', classes == set(L))
# x ~ y iff x y^-1 in H gives the right cosets instead
classes_r = {frozenset(y for y in D8.el if D8.mul(x, D8.inv(y)) in H) for x in D8.el}
print('  classes of x y^-1 in H = right cosets:', classes_r == set(Rt))
# translates of a subset that is not a subgroup: S = {1, r}
Sset = {D8.e, r}
tr = {frozenset(D8.mul(g, x) for x in Sset) for g in D8.el}
overlap = any(A != B and A & B for A in tr for B in tr)
print('  translates gS of S = {1, r}:', len(tr), 'distinct sets, sizes', sorted({len(A) for A in tr}),
      ' some overlap without being equal:', overlap, ' 1S =', names(D8, {D8.mul(D8.e, x) for x in Sset}),
      ' rS =', names(D8, {D8.mul(r, x) for x in Sset}))
# bijection gH -> H g^-1 between left and right cosets
bij = {frozenset(D8.mul(g, h) for h in H): frozenset(D8.mul(h, D8.inv(g)) for h in H) for g in D8.el}
print('  gH -> Hg^-1 well defined:', len(bij) == len(L), ' one-to-one onto right cosets:', set(bij.values()) == set(Rt))

print('\n== D_8 and the rotations <r>')
Rot = D8.generated([r])
for c in left_cosets(D8, Rot):
    print('    ', names(D8, c))
print('  left cosets = right cosets:', set(left_cosets(D8, Rot)) == set(right_cosets(D8, Rot)))

print('\n== Lagrange on all subgroups')
for G in (D8, Zn(36), U(9), U(45)):
    subs = G.subgroups()
    print(f'  {G.name}: |G| = {len(G)}, {len(subs)} subgroups, orders {sorted({len(K) for K in subs})},'
          f' all divide |G|: {all(len(G) % len(K) == 0 for K in subs)}')

print('\n== Z_36 and the multiples of 4')
Z = Zn(36)
H4 = Z.generated([4])
for c in left_cosets(Z, H4):
    print('    ', sorted(c))
print('  index', len(left_cosets(Z, H4)), '= 36 /', len(H4))

print('\n== Orders of elements divide |G|')
for G in (D8, U(9), U(32), U(45), Zn(36)):
    prof = G.order_profile()
    print(f'  {G.name}: |G| = {len(G)}, element orders {prof}, all divide: {all(len(G) % k == 0 for k in prof)},'
          f' a^|G| = e for all a: {all(G.pow(x, len(G)) == G.e for x in G.el)}')
U45 = U(45)
print('  U(45): phi(45) =', len(U45), ' largest order', max(U45.order_profile()),
      ' a^12 = 1 for all units:', all(pow(x, 12, 45) == 1 for x in U45.el))
print('  2^24 mod 45 =', pow(2, 24, 45), ' order of 2 mod 45 =', U45.order(2), ' 7^24 mod 45 =', pow(7, 24, 45))
print('  Fermat via Lagrange: order of 5 in U(23) =', U(23).order(5), ' 5^22 mod 23 =', pow(5, 22, 23))
print('  orders in U(23):', U(23).order_profile())

print('\n== Groups of prime order')
for p in (2, 3, 5, 7, 11, 13):
    G = Zn(p)
    print(f'  Z_{p}: every nonidentity element generates: {all(G.order(x) == p for x in G.el if x != 0)}')

print('\n== The converse fails: A_4')
S4 = S(4)
A4 = S4.generated([p for p in S4.el if psign(p) == 1])
A4G = type(S4)(sorted(A4), S4.mul, 'A_4', check=False, show=pcycles)
subs = A4G.subgroups()
cnt = {}
for K in subs:
    cnt[len(K)] = cnt.get(len(K), 0) + 1
print('  |A_4| =', len(A4G), ' subgroup orders and counts:', dict(sorted(cnt.items())), ' order 6 present:', 6 in cnt)
S4subs = S4.subgroups()
print('  S_4: subgroup orders', sorted({len(K) for K in S4subs}), ' divisors of 24 all present:',
      all(any(len(K) == d for K in S4subs) for d in (1, 2, 3, 4, 6, 8, 12, 24)))

print('\n== Orbit-stabilizer: D_8 on the vertices Z_8')
act = lambda g, v: (g[0] * v + g[1]) % 8  # noqa: E731
orbit = {act(g, 0) for g in D8.el}
stab = [g for g in D8.el if act(g, 0) == 0]
print('  orbit of vertex 0:', sorted(orbit), ' stabilizer:', names(D8, stab), ' 16 =', len(orbit), 'x', len(stab))
ok = all({D8.mul(g, h) for h in stab} == {x for x in D8.el if act(x, 0) == act(g, 0)} for g in D8.el)
print('  g Stab = the symmetries sending 0 to g(0), for every g:', ok)
for v in (0, 3):
    print(f'    symmetries sending 0 to {v}:', names(D8, [x for x in D8.el if act(x, 0) == v]))
mid = lambda g, m: (g[0] * m + 2 * g[1]) % 16  # midpoints of edges: 2x + 1 in units of half-steps  # noqa: E731
orbit_e = {mid(g, 1) for g in D8.el}
stab_e = [g for g in D8.el if mid(g, 1) == 1]
print('  edge midpoint 1/2: orbit size', len(orbit_e), ' stabilizer', names(D8, stab_e))

print('\n== The cube')
buf = io.StringIO()
ns = {'__name__': 'cube'}
with contextlib.redirect_stdout(buf):
    exec(compile((HERE / 'rubiks-cube-group.py').read_text(encoding='utf-8'), 'rubiks-cube-group.py', 'exec'), ns)
order_G = ns['order_G']
print('  |G| =', f'{order_G:,}', ' basic orbit sizes', ns['orbit_sizes'])
first = ns['orbit_sizes'][0]
print('  facet 0 is', ns['facet_name'](ns['FACETS'][0]), '; corner facets:', 3 * len(ns['CORNERS']))
print('  facet 0 can be carried to', first, 'positions; stabilizer of facet 0 has order', f'{order_G // first:,}',
      ' index', first)
for mv in ('R U', "R U2 D' B D'"):
    k = ns['order'](ns['parse'](mv))
    print(f'  order of {mv}: {k}, divides |G|: {order_G % k == 0}, |G|/{k} = {order_G // k:,}')
H_rok = 19508428800
print('  Rokicki subgroup order', f'{H_rok:,}', '= 8! 8! 4!/2:', H_rok == factorial(8) ** 2 * factorial(4) // 2,
      ' index', f'{order_G // H_rok:,}', ' divides:', order_G % H_rok == 0)
print('  |G| factorization 2^27 3^14 5^3 7^2 11:', order_G == 2 ** 27 * 3 ** 14 * 5 ** 3 * 7 ** 2 * 11)
