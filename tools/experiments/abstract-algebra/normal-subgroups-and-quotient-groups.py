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
