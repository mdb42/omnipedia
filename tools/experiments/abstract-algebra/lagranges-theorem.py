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


print('\n== Worked problems (reference pass, Nov 2026)')
from itertools import combinations  # noqa: E402
from groupkit import cycle_list  # noqa: E402

# --- body: the rotation subgroup has exactly two left cosets, and the right cosets are the same two sets
assert len(left_cosets(D8, Rot)) == 2 and set(left_cosets(D8, Rot)) == set(right_cosets(D8, Rot))
# --- body: the row of r in the table of cosets of H = <r^4, s>
assert {D8.mul(r, h) for h in H} == {R(1), R(5), RS(1), RS(5)}
assert {D8.mul(h, r) for h in H} == {R(1), R(5), RS(7), RS(3)}
assert D8.mul(RS(4), r) == RS(3)
print('  rH = {r, r^5, rs, r^5 s}, Hr = {r, r^5, r^7 s, r^3 s}: checked')

# --- body: right cosets are the classes of "a b^-1 in H" (every subgroup of D_8, S_4, U(45))
S4g = S(4)
for G in (D8, S4g, U(45)):
    for K in G.subgroups():
        rc = right_cosets(G, K)
        assert sum(len(c) for c in rc) == len(G) and all(len(c) == len(K) for c in rc)   # partition, equal size
        for a in G.el:
            cls = frozenset(b for b in G.el if G.mul(a, G.inv(b)) in K)
            assert cls == frozenset(G.mul(k, a) for k in K)                               # class of a is Ka
        assert len(rc) == len(left_cosets(G, K)) == len(G) // len(K)                      # as many right as left
print('  classes of "a b^-1 in H" are the right cosets Ha, for every subgroup of D_8, S_4, U(45): checked')
assert D8.mul(r, D8.inv(RS(7))) == s and s in H
print('  r (r^7 s)^-1 =', dname(D8.mul(r, D8.inv(RS(7)))), 'in H, so Hr = H r^7 s')

# --- body: translates of S = {1, r}
assert all(g in {D8.mul(g, x) for x in Sset} for g in D8.el) and D8.mul(r, r) not in Sset

# --- body: U(45) and U(23)
assert sorted(U45.order_profile()) == [1, 2, 3, 4, 6, 12]
assert all(12 % k == 0 for k in U45.order_profile())
assert U(23).order_profile() == {1: 1, 2: 1, 11: 10, 22: 10}
for p in (2, 3, 5, 7, 11, 13, 23):
    assert len(U(p)) == p - 1 and all(pow(a, p - 1, p) == 1 for a in range(1, 60) if a % p)
print('  U(45): element orders', sorted(U45.order_profile()), '(no 8, no 24), all divide 12')

# --- body: A_4 has no subgroup of order 6, by exhaustive search and by the argument with squares
A4l = sorted(A4)
e4 = S4g.e
others = [p for p in A4l if p != e4]
n_sets, closed = 0, []
for c in combinations(others, 5):
    T = set(c) | {e4}
    n_sets += 1
    if all(pmul(a, b) in T for a in T for b in T):
        closed.append(T)
print('  A_4: six-element subsets containing the identity:', n_sets, ' closed under multiplication:', len(closed))
assert n_sets == 462 and not closed
# a subgroup of any order contains e, so the search above is exhaustive; also search all 924 subsets
assert not any(S4g.is_subgroup(c) for c in combinations(A4l, 6))
three = [p for p in S4g.el if sorted(len(c) for c in cycle_list(p)) == [1, 3]]
assert len(three) == 8 and all(psign(p) == 1 for p in three)
assert all(pmul(pmul(p, p), pmul(p, p)) == p for p in three)           # gamma = (gamma^2)^2
squares = {pmul(p, p) for p in A4l}
assert set(three) <= squares
print('  A_4: 3-cycles:', len(three), ', all even, all squares of elements of A_4')
assert from_cycles(4, (1, 2, 3)) == pmul(from_cycles(4, (1, 3)), from_cycles(4, (1, 2)))  # (x y z) = (x z)(x y)
# a subgroup of index 2 contains every square (checked on every index-2 subgroup of D_8 and S_4)
for G in (D8, S4g):
    for K in G.subgroups():
        if 2 * len(K) == len(G):
            assert all(G.mul(g, g) in K for g in G.el)
print('  every subgroup of index 2 in D_8 and S_4 contains all squares: checked')

# --- body: the stabilizer of the edge midpoint
assert set(stab_e) == {D8.e, RS(1)} and len(orbit_e) == 8
assert all((RS(1)[0] * k + RS(1)[1]) % 8 == (1 - k) % 8 for k in range(8))

# --- Problem 1: cosets of <7> in U(16)
U16 = U(16)
assert U16.el == [1, 3, 5, 7, 9, 11, 13, 15] and all(a % 2 == 1 for a in U16.el)
H7 = U16.cyclic(7)
assert H7 == [1, 7] and 7 * 7 == 3 * 16 + 1
cos, reps, seen = [], [], set()
for g in U16.el:                       # smallest unused element is the next representative
    if g not in seen:
        c = sorted(g * h % 16 for h in H7)
        cos.append(c)
        reps.append(g)
        seen |= set(c)
print('  Problem 1: U(16) =', U16.el, ' H = <7> =', H7)
for g, c in zip(reps, cos):
    print(f'    g = {g:2}: 7g = {7 * g} = {7 * g // 16} * 16 + {7 * g % 16}, gH = {c}')
assert reps == [1, 3, 9, 11] and cos == [[1, 7], [3, 5], [9, 15], [11, 13]]
assert sorted(x for c in cos for x in c) == U16.el
assert (21, 63, 77) == (16 + 5, 3 * 16 + 15, 4 * 16 + 13)
assert U16.inv(3) == 11 and 3 * 11 == 2 * 16 + 1 and 11 * 5 == 3 * 16 + 7
assert all(sorted(g * h % 16 for h in H7) == sorted(h * g % 16 for h in H7) for g in U16.el)
assert len(U16) == len(cos) * len(H7) == 4 * 2
print('    |G| = [G:H] |H|:', len(U16), '=', len(cos), 'x', len(H7))

# --- Problem 2: the index of <(1 3 5)(2 4)> in S_5
S5 = S(5)
tau = from_cycles(5, (1, 3, 5), (2, 4))
Ht = S5.cyclic(tau)
print('  Problem 2: powers of tau:', [pcycles(S5.pow(tau, k)) for k in range(1, 7)])
assert [pcycles(S5.pow(tau, k)) for k in range(1, 7)] == ['(1 3 5)(2 4)', '(1 5 3)', '(2 4)', '(1 3 5)', '(1 5 3)(2 4)', '1']
assert S5.order(tau) == 6 == len(Ht) and len(S5) == factorial(5) == 120
Lc, Rc = left_cosets(S5, Ht), right_cosets(S5, Ht)
assert len(Lc) == len(Rc) == 20 and 120 == 20 * 6
t12 = from_cycles(5, (1, 2))
conj = pmul(pmul(t12, tau), pinv(t12))
assert conj == from_cycles(5, (2, 3, 5), (1, 4)) and conj[0] == 4 and {h[0] for h in Ht} == {1, 3, 5}
assert pmul(t12, tau) not in {pmul(h, t12) for h in Ht}
same5 = [g for g in S5.el if {pmul(g, h) for h in Ht} == {pmul(h, g) for h in Ht}]
print('    |S_5| =', len(S5), ' |H| =', len(Ht), ' left cosets', len(Lc), ' right cosets', len(Rc),
      ' families equal:', set(Lc) == set(Rc), ' g with gH = Hg:', len(same5))
assert set(Lc) != set(Rc) and len(same5) == 12
print('  worked problems: all assertions passed')


# --- independent review (Nov 2026)
# gH = Hg for H = <r^4, s> exactly when a is even, for g = r^a and for g = r^a s (the hand proof)
for a_ in range(8):
    for g_, gH_, Hg_ in ((R(a_), {R(a_), R(a_ + 4), RS(a_), RS(a_ + 4)}, {R(a_), R(a_ + 4), RS(-a_ % 8), RS((4 - a_) % 8)}),
                         (RS(a_), {RS(a_), RS(a_ + 4), R(a_), R(a_ + 4)}, {RS(a_), RS(a_ + 4), R(-a_ % 8), R((4 - a_) % 8)})):
        assert {D8.mul(g_, h) for h in H} == gH_ and {D8.mul(h, g_) for h in H} == Hg_
        assert (gH_ == Hg_) == (a_ % 2 == 0) == ({a_ % 8, (a_ + 4) % 8} == {-a_ % 8, (4 - a_) % 8})
        assert (a_ % 2 == 0) == (2 * a_ % 8 in (0, 4)) == (g_ in D8.generated([R(2), s]))
print('  gH = Hg for H = <r^4, s> exactly for g = r^a, r^a s with a even: checked against the formulas')
# orbit-stabilizer is a statement about LEFT cosets: the right coset {1, s} r^3 sends vertex 0 to 3 and to 5
rc3 = {D8.mul(h, R(3)) for h in stab}
assert rc3 == {R(3), RS(5)} and sorted(act(x, 0) for x in rc3) == [3, 5]
assert {D8.mul(R(3), h) for h in stab} == {R(3), RS(3)} == {x for x in D8.el if act(x, 0) == 3}
# Problem 2: (1 2) lies in (1 2)H and in H(1 2); (1 2)H is not a right coset at all
lH = frozenset(pmul(t12, h) for h in Ht)
assert t12 in lH and t12 in {pmul(h, t12) for h in Ht} and lH not in set(Rc)
# the cube's basic orbit sizes: eighteen, the first 24 and the last 2 (not in decreasing order)
osz = ns['orbit_sizes']
assert len(osz) == 18 and osz[0] == 24 and osz[-1] == 2 and osz != sorted(osz, reverse=True)
print('  review assertions passed')
