"""Every computed example in the wiki article "Normal Subgroups and Quotient Groups"
(app/content/wiki/normal-subgroups-and-quotient-groups.md). Plain Python, no randomness.

Conventions as in groupkit.py: D_8 acts on vertex labels Z_8, (e, k) is x -> e x + k,
r = (1, 1), s = (-1, 0), r^a s = (-1, a); permutation products are composites, right factor
first. The cube group is loaded from rubiks-cube-group.py (its report is run silently); cube
moves multiply left to right, as cube notation is read.

Run with the system Python:
    python tools/experiments/abstract-algebra/normal-subgroups-and-quotient-groups.py
"""
import contextlib
import io
from math import factorial
from pathlib import Path

from groupkit import Zn, D, S, dname, from_cycles, pmul, pinv, pcycles, psign

HERE = Path(__file__).resolve().parent


def names(G, X):
    return '{' + ', '.join(G.show(x) for x in sorted(X, key=lambda x: G.idx[x])) + '}'


def coset(G, g, N):
    return frozenset(G.mul(g, n) for n in N)


def is_normal(G, N):
    return all(G.mul(G.mul(g, n), G.inv(g)) in N for g in G.el for n in N)


def product_well_defined(G, N):
    """Does (aN)(bN) = abN depend only on the cosets? Returns (ok, witness)."""
    for a in G.el:
        for a2 in coset(G, a, N):
            for b in G.el:
                for b2 in coset(G, b, N):
                    if coset(G, G.mul(a, b), N) != coset(G, G.mul(a2, b2), N):
                        return False, (a, a2, b, b2)
    return True, None


D8 = D(8)
r, s = (1, 1), (-1, 0)
R = lambda a: D8.pow(r, a)              # noqa: E731
RS = lambda a: D8.mul(D8.pow(r, a), s)  # noqa: E731

print('== D_8: H = <r^4, s> is not normal')
H = D8.generated([R(4), s])
print('  H =', names(D8, H), ' normal:', is_normal(D8, H))
print('  r s r^-1 =', dname(D8.mul(D8.mul(r, s), D8.inv(r))), ' r (r^4 s) r^-1 =',
      dname(D8.mul(D8.mul(r, RS(4)), D8.inv(r))), ' r H r^-1 =', names(D8, {D8.mul(D8.mul(r, h), D8.inv(r)) for h in H}))
ok, w = product_well_defined(D8, H)
print('  coset product well defined:', ok)
# the article's witness: 1H = sH and rH = rH, but (1)(r) = r and (s)(r) = sr
sr = D8.mul(s, r)
print('  sH == H:', coset(D8, s, H) == coset(D8, D8.e, H), '; 1 * r = r, s * r =', dname(sr),
      '; rH =', names(D8, coset(D8, r, H)), '; (sr)H =', names(D8, coset(D8, sr, H)),
      '; equal:', coset(D8, r, H) == coset(D8, sr, H), '; (sr)H = r^3 H:', coset(D8, sr, H) == coset(D8, R(3), H))
setprod = {D8.mul(x, y) for x in H for y in coset(D8, r, H)}
print('  the set product H * rH =', names(D8, setprod), ' size', len(setprod), ' = rH u r^3H:',
      setprod == set(coset(D8, r, H)) | set(coset(D8, R(3), H)))

print('\n== D_8: rotation subgroups are normal')
for d in (1, 2, 4, 8):
    N = D8.generated([R(d)])
    print(f'  <r^{d}> (order {len(N)}) normal: {is_normal(D8, N)}; gN = Ng for all g:',
          all(coset(D8, g, N) == frozenset(D8.mul(n, g) for n in N) for g in D8.el),
          '; product well defined:', product_well_defined(D8, N)[0])
print('  conjugation: s r^a s^-1 = r^-a for all a:', all(D8.mul(D8.mul(s, R(a)), s) == R(-a % 8) for a in range(8)),
      '; r (r^a s) r^-1 = r^(a+2) s:', all(D8.mul(D8.mul(r, RS(a)), D8.inv(r)) == RS((a + 2) % 8) for a in range(8)))
N2 = D8.generated([R(2), s])
print('  <r^2, s> =', names(D8, N2), ' index', len(D8) // len(N2), ' normal:', is_normal(D8, N2))
# generators suffice: check conjugates by r and s only, versus all g
subs = D8.subgroups()
gen_test = all((all(D8.mul(D8.mul(g, n), D8.inv(g)) in K for g in (r, s) for n in K)) == is_normal(D8, K) for K in subs)
print('  for all 19 subgroups, "conjugates by r and s stay inside" agrees with normality:', gen_test)

print('\n== D_8 / <r>')
Rot = D8.generated([r])
Q = sorted({coset(D8, g, Rot) for g in D8.el}, key=lambda c: min(D8.idx[x] for x in c))
print('  cosets:', [names(D8, c) for c in Q])
for A in Q:
    row = []
    for B in Q:
        row.append('Rot' if coset(D8, D8.mul(next(iter(A)), next(iter(B))), Rot) == Q[0] else 'Ref')
    print('   ', row)

print('\n== Index 2 implies normal: checked on every index-2 subgroup of D_8 and S_4')
for G in (D8, S(4)):
    idx2 = [K for K in G.subgroups() if 2 * len(K) == len(G)]
    print(f'  {G.name}: {len(idx2)} subgroups of index 2, all normal: {all(is_normal(G, K) for K in idx2)}')

print('\n== S_8: <sigma> is not normal, sigma = (1 5 2 8)(3 6 7)')
sigma = from_cycles(8, (1, 5, 2, 8), (3, 6, 7))
pw, x = [tuple(range(1, 9))], sigma
while x != pw[0]:
    pw.append(x)
    x = pmul(sigma, x)
P = set(pw)
for tcyc in ((1, 2), (1, 3)):
    t = from_cycles(8, tcyc)
    c = pmul(pmul(t, sigma), pinv(t))
    k = pw.index(c) if c in P else None
    print(f'  conjugate by ({tcyc[0]} {tcyc[1]}): {pcycles(c)}  in <sigma>: {c in P}' + (f' (= sigma^{k})' if k else ''))
print('  |<sigma>| =', len(P))

print('\n== S_n / A_n')
for n in (4, 5):
    G = S(n)
    A = frozenset(p for p in G.el if psign(p) == 1)
    print(f'  S_{n}: |A_{n}| = {len(A)} = {factorial(n)}/2: {len(A) == factorial(n) // 2}, normal: {is_normal(G, A)},'
          f' cosets: A_{n} and the {factorial(n) - len(A)} odd permutations')

print('\n== The cube')
buf = io.StringIO()
ns = {'__name__': 'cube'}
with contextlib.redirect_stdout(buf):
    exec(compile((HERE / 'rubiks-cube-group.py').read_text(encoding='utf-8'), 'rubiks-cube-group.py', 'exec'), ns)
order_G, parse, then, inv, GEN, N48 = ns['order_G'], ns['parse'], ns['then'], ns['inv'], ns['GEN'], ns['N']
cycles = ns['cycles']


def facet_sign(m):
    seen, sg = set(), 1
    for i in range(N48):
        if i in seen:
            continue
        L, j = 0, i
        while j not in seen:
            seen.add(j)
            j = m[j]
            L += 1
        if L % 2 == 0:
            sg = -sg
    return sg


for f in 'UDFBRL':
    m = GEN[f]
    lens = sorted(len(c) for c in cycles(m))
    cp = ns['cubie_perm'](m, ns['CORNERS'])
    print(f'  {f}: facet cycles {lens}, sign on 48 facets {facet_sign(m):+d}, sign of corner permutation {ns["sign"](cp):+d}')
print('  kernel of the parity map has order |G|/2 =', f'{order_G // 2:,}')
for mv in ('R U', "R U R' U'", 'U2', 'R U2', "R U2 D' B D'"):
    m = parse(mv)
    print(f'  {mv}: facet sign {facet_sign(m):+d}')
# a fixed scramble of 25 quarter turns, and its inverse
scr = "R U F' L D B R' U' F L' D' B' R U F L D B R' U' F' L' D' B' U"
m = parse(scr)
print(f'  scramble of {len(scr.split())} quarter turns: facet sign {facet_sign(m):+d};'
      f' its inverse: facet sign {facet_sign(inv(m)):+d}')
# <U, D> is not normal: conjugate U by R
UD = set()
for i in range(4):
    for j in range(4):
        UD.add(then(ns['power'](GEN['U'], i), ns['power'](GEN['D'], j)))
c = parse("R U R'")
print('  |<U, D>| =', len(UD), ";  R U R' in <U, D>:", c in UD)
moved = {ns['facet_name'](ns['FACETS'][i]) for i in range(N48) if c[i] != i}
ud_moved = {ns['facet_name'](ns['FACETS'][i]) for g in UD for i in range(N48) if g[i] != i}
print("  facets moved by R U R' but by no move of <U, D>:", sorted(moved - ud_moved))


print('\n== Worked problems (reference pass, Nov 2026)')
# (this article has no assignment problems; the block checks the steps written out in the reference pass)
from groupkit import U  # noqa: E402

# --- the sixteen products x y, x in H, y in rH
ys = [R(1), R(5), RS(1), RS(5)]
xs = [D8.e, R(4), s, RS(4)]
expect = [[R(1), R(5), RS(1), RS(5)], [R(5), R(1), RS(5), RS(1)], [RS(7), RS(3), R(7), R(3)], [RS(3), RS(7), R(3), R(7)]]
print('  products x y, x in H (rows), y in rH = {r, r^5, rs, r^5 s} (columns):')
for x, row in zip(xs, expect):
    got = [D8.mul(x, y) for y in ys]
    assert got == row
    print('   ', dname(x).ljust(5), [dname(g) for g in got])
assert set(coset(D8, r, H)) == set(ys) and set(coset(D8, R(3), H)) == {R(3), R(7), RS(3), RS(7)}
assert {D8.mul(x, y) for x in xs[:2] for y in ys} == set(coset(D8, r, H))
assert {D8.mul(x, y) for x in xs[2:] for y in ys} == set(coset(D8, R(3), H))
assert coset(D8, R(4), H) == coset(D8, D8.e, H) == coset(D8, s, H) == coset(D8, RS(4), H)
assert len({D8.mul(x, y) for x in xs for y in ys}) == 8

# --- conjugates
conj = lambda g, x: D8.mul(D8.mul(g, x), D8.inv(g))  # noqa: E731
assert [conj(r, h) for h in xs] == [D8.e, R(4), RS(2), RS(6)]
assert all(conj(r, R(a)) == R(a) and conj(s, R(a)) == R(-a % 8) for a in range(8))
assert D8.mul(s, D8.inv(r)) == D8.mul(r, s)
t13 = from_cycles(8, (1, 3))
c13 = pmul(pmul(t13, sigma), pinv(t13))
assert c13 == from_cycles(8, (1, 6, 7), (2, 8, 3, 5)) and c13[2] == 5 and all(q[2] in (3, 6, 7) for q in P)
assert pmul(pmul(from_cycles(8, (1, 2)), sigma), pinv(from_cycles(8, (1, 2)))) == pw[7]

# --- index 2: gN = complement of N = Ng for g outside N; exactly three subgroups of order 8 in D_8
S4 = S(4)
for G in (D8, S4):
    for K in G.subgroups():
        if 2 * len(K) == len(G):
            comp = frozenset(G.el) - K
            assert all(coset(G, g, K) == comp == frozenset(G.mul(k, g) for k in K) for g in comp)
idx2 = [K for K in subs if len(K) == 8]
assert len(idx2) == 3 and set(idx2) == {D8.generated([r]), D8.generated([R(2), s]), D8.generated([R(2), RS(1)])}

# --- normality by three equivalent conditions, and the coset product is well defined exactly for normal subgroups
for G in (D8, S4):
    for K in G.subgroups():
        n1 = is_normal(G, K)
        n2 = all(frozenset(G.mul(G.mul(g, k), G.inv(g)) for k in K) == K for g in G.el)
        n3 = all(coset(G, g, K) == frozenset(G.mul(k, g) for k in K) for g in G.el)
        assert n1 == n2 == n3 == product_well_defined(G, K)[0]
print('  three conditions for normality and "coset product well defined" agree on every subgroup of D_8 and S_4')

# --- quotient groups: axioms, order, powers, for every normal subgroup of D_8 and S_4
for G in (D8, S4):
    for K in G.subgroups():
        if not is_normal(G, K):
            continue
        Q = {coset(G, g, K) for g in G.el}
        mul = lambda A, B: coset(G, G.mul(next(iter(A)), next(iter(B))), K)  # noqa: E731
        assert len(Q) == len(G) // len(K)
        assert all(mul(K, A) == A == mul(A, K) for A in Q)
        assert all(mul(coset(G, a, K), coset(G, G.inv(a), K)) == K for a in G.el)
        assert all(mul(mul(A, B), C) == mul(A, mul(B, C)) for A in Q for B in Q for C in Q)
        assert all(frozenset(G.mul(x, y) for x in coset(G, a, K) for y in coset(G, b, K)) == coset(G, G.mul(a, b), K)
                   for a in G.el for b in G.el)                      # the set product is the coset abN
        for a in G.el:                                              # (aN)^k = a^k N
            A, P_ = coset(G, a, K), K
            for k in range(1, 6):
                P_ = mul(P_, A)
                assert P_ == coset(G, G.pow(a, k), K)
print('  G/N is a group of order |G|/|N|, with (aN)^k = a^k N, for every normal N in D_8 and S_4')

# --- S_n / A_n: the other coset is (1 2) A_n, the odd permutations
for n in (2, 3, 4, 5):
    G = S(n)
    A = frozenset(p for p in G.el if psign(p) == 1)
    t = from_cycles(n, (1, 2))
    assert len(A) * 2 == factorial(n) and coset(G, t, A) == frozenset(G.el) - A

# --- simple abelian groups: Z_n has only the two trivial subgroups exactly when n is prime
for n in range(2, 41):
    G = Zn(n)
    prime = all(n % d for d in range(2, n))
    assert (len(G.subgroups()) == 2) == prime
    for d in range(2, n):
        if n % d == 0:
            assert G.order(d % n) == n // d      # the element a^d (here d * 1) has order m = n / d
print('  Z_n is simple exactly for prime n, 2 <= n <= 40; a^d has order n/d for each divisor d')
print('  all assertions passed')


# --- independent review (Nov 2026)
# the generators test needs the inverses in an infinite group: g(x) = 2x, t(x) = x + 1 as affine maps (m, c): x -> m x + c
from fractions import Fraction as Fr  # noqa: E402
acomp = lambda p, q: (p[0] * q[0], p[0] * q[1] + p[1])      # p o q  # noqa: E731
ainv = lambda p: (1 / Fr(p[0]), -Fr(p[1]) / p[0])           # noqa: E731
g_, t_ = (Fr(2), Fr(0)), (Fr(1), Fr(1))
inN = lambda p: p[0] == 1 and p[1].denominator == 1         # N = <t> = integer translations  # noqa: E731
for n_ in range(-20, 21):
    tn = (Fr(1), Fr(n_))
    assert acomp(acomp(g_, tn), ainv(g_)) == (1, 2 * n_) and inN(acomp(acomp(g_, tn), ainv(g_)))
    assert acomp(acomp(t_, tn), ainv(t_)) == tn
bad = acomp(acomp(ainv(g_), t_), g_)
assert bad == (1, Fr(1, 2)) and not inN(bad)
print('  affine maps: g N g^-1 and t N t^-1 lie in N, but g^-1 t g is x -> x + 1/2, not in N')
# the cube: the sticker sign and the corner sign are homomorphisms although MN reverses composition
import random  # noqa: E402
rng = random.Random(532)
faces = [GEN[f] for f in 'UDFBRL']
def rmove(k=12):  # noqa: E302
    m_ = ns['ID']
    for _ in range(k):
        m_ = then(m_, rng.choice(faces))
    return m_
for _ in range(300):  # noqa: E305
    a_, b_ = rmove(), rmove()
    ab = then(a_, b_)
    assert facet_sign(ab) == facet_sign(a_) * facet_sign(b_)
    sc = lambda m_: ns['sign'](ns['cubie_perm'](m_, ns['CORNERS']))  # noqa: E731
    assert sc(ab) == sc(a_) * sc(b_) == facet_sign(ab)
# (1 2) is odd and (1 2) A_n is the complement of A_n
for n in (2, 3, 4, 5):
    assert psign(from_cycles(n, (1, 2))) == -1
print('  review assertions passed')
