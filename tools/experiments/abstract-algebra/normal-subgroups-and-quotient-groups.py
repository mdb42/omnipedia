"""Every computed example in the wiki article "Normal Subgroups and Quotient Groups"
(app/content/library/normal-subgroups-and-quotient-groups.md). Plain Python, no randomness.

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


print('\n== Final exam problems (reference pass, Nov 2026)')
# Worked problems 1 and 2 of the page. Every table typed in the page is read back from the
# Markdown file and compared entry by entry with the brute-force computation.
import re  # noqa: E402

from groupkit import is_hom  # noqa: E402

PAGE = (HERE.parents[2] / 'app' / 'content' / 'library' / 'normal-subgroups-and-quotient-groups.md').read_text(encoding='utf-8')


def problem_text(page, n):
    """The text of worked problem n: up to the next problem or the next section."""
    start = page.index(f'**Problem {n}.**')
    ends = [i for i in (page.find(f'**Problem {n + 1}.**', start), page.find('\n## ', start)) if i != -1]
    return page[start:min(ends)]


def table_rows(text, header):
    """The body rows (lists of cells) of the Markdown table whose header line starts with `header`."""
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(header))
    rows = []
    for ln in lines[i + 2:]:
        if not ln.startswith('|'):
            break
        rows.append([c.strip() for c in ln.strip().strip('|').split('|')])
    return rows


def bare(cell):
    return cell.replace('$', '').replace('\\;', ' ').replace('\\,', '').strip()


def perms_in(cell):
    """Every permutation of S_3 written in a table cell ('1' or cycles), in the order typed."""
    out = []
    for part in bare(cell).split('='):
        part = part.strip()
        if part == '1':
            out.append(from_cycles(3))
        else:
            cyc = re.fullmatch(r'\(([\d ]+)\)', part)
            out.append(from_cycles(3, tuple(int(t) for t in cyc.group(1).split())))
    return out


# --- Problem 1 (exam 4): H = {1, (1 2)} and K = {1, (1 2 3), (1 3 2)} in S_3
S3 = S(3)
e3 = from_cycles(3)
t12, t13, t23 = from_cycles(3, (1, 2)), from_cycles(3, (1, 3)), from_cycles(3, (2, 3))
c123, c132 = from_cycles(3, (1, 2, 3)), from_cycles(3, (1, 3, 2))
assert len(S3) == 6 and set(S3.el) == {e3, t12, t13, t23, c123, c132}
Hx, Kx = {e3, t12}, {e3, c123, c132}
assert S3.is_subgroup(Hx) and S3.is_subgroup(Kx)
assert pmul(t12, t12) == e3 and pmul(c123, c123) == c132 and pmul(c132, c123) == e3 and pinv(t13) == t13
cj = lambda g, x: pmul(pmul(g, x), pinv(g))                                   # noqa: E731
# the conjugate (1 3)(1 2)(1 3), object by object, right factor first
trace = [(x, t13[x - 1], t12[t13[x - 1] - 1], t13[t12[t13[x - 1] - 1] - 1]) for x in (1, 2, 3)]
assert trace == [(1, 3, 3, 1), (2, 2, 1, 3), (3, 1, 2, 2)]
assert cj(t13, t12) == t23 and t23 not in Hx
# (1 3)H and H(1 3)
tr = lambda p, q: [(x, q[x - 1], p[q[x - 1] - 1]) for x in (1, 2, 3)]         # noqa: E731  x -> q(x) -> p(q(x))
assert tr(t13, t12) == [(1, 2, 2), (2, 1, 3), (3, 3, 1)] and pmul(t13, t12) == c123
assert tr(t12, t13) == [(1, 3, 3), (2, 2, 1), (3, 1, 2)] and pmul(t12, t13) == c132
assert {pmul(t13, h) for h in Hx} == {t13, c123} and {pmul(h, t13) for h in Hx} == {t13, c132}
order3 = [e3, t12, t13, t23, c123, c132]
rowsH = table_rows(problem_text(PAGE, 1), '| $\\rho$ | $\\rho\\,(1\\;2)\\,\\rho^{-1}$ | $\\rho H')
assert len(rowsH) == 6
for g, row in zip(order3, rowsH):
    assert perms_in(row[0]) == [g]
    forms = perms_in(row[1])
    assert forms and all(f == cj(g, t12) for f in forms)
    assert forms[0] == from_cycles(3, (g[0], g[1]))                           # first form is (rho(1) rho(2))
    conjH = {cj(g, h) for h in Hx}
    typed = bare(row[2])
    if typed == 'H':
        assert conjH == Hx
    else:
        inner = re.fullmatch(r'\\\{1, (\([\d ]+\))\\\}', typed).group(1)
        assert conjH == {e3, perms_in(inner)[0]} and conjH != Hx
assert [g for g in S3.el if {cj(g, h) for h in Hx} <= Hx] == [e3, t12]
assert not is_normal(S3, Hx) and is_normal(S3, Kx)
# review G1: conjugating by (1 2) exchanges {1, (1 3)} and {1, (2 3)}, so neither is normal
assert cj(t12, t13) == t23 == from_cycles(3, (t12[0], t12[2])) and cj(t12, t23) == t13 == from_cycles(3, (t12[1], t12[2]))
assert {cj(t12, h) for h in (e3, t13)} == {e3, t23} and {cj(t12, h) for h in (e3, t23)} == {e3, t13}
assert not any(is_normal(S3, {e3, t}) for t in (t12, t13, t23))
assert len(S3) // len(Kx) == 2 and len({coset(S3, g, Kx) for g in S3.el}) == 2
rowsK = table_rows(problem_text(PAGE, 1), '| $\\rho$ | $\\rho\\,(1\\;2\\;3)')
assert len(rowsK) == 6
for g, row in zip(order3, rowsK):
    assert perms_in(row[0]) == [g]
    f1, f2 = perms_in(row[1]), perms_in(row[2])
    assert all(f == cj(g, c123) for f in f1) and all(f == cj(g, c132) for f in f2)
    assert f1[0] == from_cycles(3, (g[0], g[1], g[2])) and f2[0] == from_cycles(3, (g[0], g[2], g[1]))
    assert cj(g, c123) in Kx and cj(g, c132) in Kx
    assert (cj(g, c123) == c132) == (g in (t12, t13, t23))
assert all(pcycles(x).count(' ') == 2 for x in (c123, c132)) and sum(1 for x in S3.el if S3.order(x) == 3) == 2
assert Kx == {x for x in S3.el if psign(x) == 1} and all(psign(t) == -1 for t in (t12, t13, t23))
for x_, y_, z_ in ((1, 2, 3), (1, 3, 2)):
    assert from_cycles(3, (x_, y_, z_)) == pmul(from_cycles(3, (x_, z_)), from_cycles(3, (x_, y_)))
assert tr(t12, c123) == [(1, 2, 1), (2, 3, 3), (3, 1, 2)] and pmul(t12, c123) == t23
assert tr(t12, c132) == [(1, 3, 3), (2, 1, 2), (3, 2, 1)] and pmul(t12, c132) == t13
assert {pmul(t12, k) for k in Kx} == {t12, t23, t13} == {pmul(k, t12) for k in Kx}
print('  Problem 1: in S_3, (1 3)(1 2)(1 3)^-1 =', pcycles(cj(t13, t12)), 'so H = {1, (1 2)} is not normal;')
print('    conjugates of H:', sorted({tuple(sorted(pcycles(cj(g, h)) for h in Hx)) for g in S3.el}))
print('    K = {1, (1 2 3), (1 3 2)} = A_3 is normal, index 2; both page tables match')

# --- Problem 2 (exam 5): G = D_6, H = <r^3>, the quotient G/H
D6, D3 = D(6), D(3)
R6 = lambda a: (1, a % 6)                                                     # noqa: E731
RS6 = lambda a: (-1, a % 6)                                                   # noqa: E731
r6, s6 = R6(1), RS6(0)
assert len(D6) == 12 and D6.pow(r6, 6) == D6.e and D6.mul(s6, s6) == D6.e
assert all(D6.mul(s6, D6.pow(r6, k)) == D6.mul(D6.pow(r6, -k), s6) for k in range(-12, 13))
H6 = D6.cyclic(R6(3))
assert H6 == [D6.e, R6(3)] and D6.order(R6(3)) == 2 and D6.pow(r6, -3) == R6(3)
assert all(D6.mul(R6(3), g) == D6.mul(g, R6(3)) for g in D6.el) and D6.center() == frozenset(H6)
assert all(D6.mul(D6.mul(g, h), D6.inv(g)) == h for g in D6.el for h in H6) and is_normal(D6, H6)
co6 = lambda g: coset(D6, g, H6)                                              # noqa: E731
all6 = {co6(g) for g in D6.el}
assert len(all6) == 6 == 12 // 2
assert all(co6(g) == {g, D6.mul(g, R6(3))} == {D6.mul(h, g) for h in H6} for g in D6.el)
assert all(co6(R6(a)) == {R6(a), R6(a + 3)} and co6(RS6(a)) == {RS6(a), RS6(a + 3)} for a in range(6))
reps6 = [R6(0), R6(1), R6(2), RS6(0), RS6(1), RS6(2)]
nm6 = ['H', 'rH', 'r^2H', 'sH', 'rsH', 'r^2sH']
assert [dname(g) + 'H' if g != D6.e else 'H' for g in reps6] == nm6
name_of = {co6(g): nm for g, nm in zip(reps6, nm6)}
assert set(name_of) == all6 and sorted(x for c in all6 for x in c) == sorted(D6.el)
d6 = {dname(g): g for g in D6.el}
sq = lambda cell: cell.replace('$', '').replace(' ', '')                      # noqa: E731
rowsb = table_rows(problem_text(PAGE, 2), '| Element of $G/H$ |')
assert [sq(r_[0]) for r_ in rowsb] == nm6 and [d6[sq(r_[1])] for r_ in rowsb] == reps6
assert all({d6[t] for t in sq(r_[2]).split(',')} == co6(g) for g, r_ in zip(reps6, rowsb))
# (c) the Cayley table, read from the page
rowsc = table_rows(problem_text(PAGE, 2), '| $\\cdot$ |')
head = [sq(c) for c in next(ln for ln in problem_text(PAGE, 2).splitlines() if ln.startswith('| $\\cdot$ |')).strip().strip('|').split('|')]
assert head[1:] == nm6 and [sq(r_[0]) for r_ in rowsc] == nm6 and all(len(r_) == 7 for r_ in rowsc)
cells = 0
qmul = {}
for i, gi in enumerate(reps6):
    for j, gj in enumerate(reps6):
        prod = co6(D6.mul(gi, gj))
        assert all(co6(D6.mul(x, y)) == prod for x in co6(gi) for y in co6(gj))     # well defined
        assert sq(rowsc[i][j + 1]) == name_of[prod], (nm6[i], nm6[j])
        qmul[(co6(gi), co6(gj))] = prod
        cells += 1
assert cells == 36
print('  Problem 2: D_6/<r^3>, Cayley table read from the page and checked, 36 of 36 entries:')
for i in range(6):
    print('    ', ' '.join(f'{sq(c):6}' for c in rowsc[i]))
for i in range(6):                                  # each coset once in every row and column
    assert sorted(sq(c) for c in rowsc[i][1:]) == sorted(nm6) == sorted(sq(rowsc[k][i + 1]) for k in range(6))
for a_ in range(3):                                 # the four block formulas, exponents modulo 3
    for b_ in range(3):
        assert qmul[(co6(R6(a_)), co6(R6(b_)))] == co6(R6((a_ + b_) % 3))
        assert qmul[(co6(R6(a_)), co6(RS6(b_)))] == co6(RS6((a_ + b_) % 3))
        assert qmul[(co6(RS6(a_)), co6(R6(b_)))] == co6(RS6((a_ - b_) % 3))
        assert qmul[(co6(RS6(a_)), co6(RS6(b_)))] == co6(R6((a_ - b_) % 3))
assert D6.mul(r6, R6(2)) == R6(3) and D6.mul(s6, r6) == RS6(5) and co6(RS6(5)) == co6(RS6(2))
assert D6.mul(RS6(2), R6(3)) == RS6(5)                                        # r^5 s = r^2 s . r^3
assert D6.mul(RS6(1), RS6(2)) == R6(5) and co6(R6(5)) == co6(R6(2))
# (d) orders: the least k with g^k in H
def qorder(g):  # noqa: E302
    k = 1
    while D6.pow(g, k) not in H6:
        k += 1
    return k
def qorder_table(c):  # noqa: E302  the order computed inside G/H from the table
    k, x = 1, c
    while x != co6(D6.e):
        x, k = qmul[(x, c)], k + 1
    return k
assert [qorder(g) for g in reps6] == [qorder_table(co6(g)) for g in reps6] == [1, 3, 3, 2, 2, 2]  # noqa: E305
rowsd = table_rows(problem_text(PAGE, 2), '| Element | Powers of the representative |')
assert [sq(r_[0]) for r_ in rowsd] == nm6 and [int(r_[2]) for r_ in rowsd] == [1, 3, 3, 2, 2, 2]
assert D6.order(r6) == 6 and all(D6.pow(g, 2) == D6.e for g in reps6[3:]) and R6(4) not in H6 and R6(2) not in H6
# (e), (f)
assert qmul[(co6(r6), co6(s6))] == co6(RS6(1)) == {RS6(1), RS6(4)}
assert qmul[(co6(s6), co6(r6))] == co6(RS6(2)) == {RS6(2), RS6(5)} and co6(RS6(1)) != co6(RS6(2))
assert max(qorder(g) for g in reps6) == 3 < 6
# G/H is isomorphic to D_3: F(r^a s^i) = rbar^a sbar^i, phi(gH) = F(g)
F = {g: (g[0], g[1] % 3) for g in D6.el}
assert is_hom(D6, D3, F) and set(F.values()) == set(D3.el)
assert all((F[g] == F[g2]) == (co6(g) == co6(g2)) == (g2 in co6(g)) for g in D6.el for g2 in D6.el)
phi = {co6(g): F[g] for g in D6.el}
assert len(phi) == 6 and len(set(phi.values())) == 6
pairs = 0
for c1 in all6:
    for c2 in all6:
        assert phi[qmul[(c1, c2)]] == D3.mul(phi[c1], phi[c2])
        pairs += 1
assert pairs == 36
assert [dname(phi[co6(g)]) for g in reps6] == [dname(g) for g in reps6] == ['1', 'r', 'r^2', 's', 'rs', 'r^2s']
assert D3.order_profile() == {1: 1, 2: 3, 3: 2} and not D3.is_abelian() and not D3.is_cyclic()
# F reads x -> +-x + k modulo 3: it is the action on the three diagonals {x, x + 3}
act = lambda f, x, n: (f[0] * x + f[1]) % n                                   # noqa: E731
assert all(act(g, x, 6) % 3 == act(F[g], x % 3, 3) for g in D6.el for x in range(6))
assert all(act(R6(3), x, 6) == (x + 3) % 6 for x in range(6))
print('    orders 1, 3, 3, 2, 2, 2; (rH)(sH) = rsH but (sH)(rH) = r^2sH; no element of order 6')
print('    phi(r^a s^i H) = r^a s^i is an isomorphism onto D_3: checked on all 36 pairs of cosets')
print('  final exam problems: all assertions passed')
