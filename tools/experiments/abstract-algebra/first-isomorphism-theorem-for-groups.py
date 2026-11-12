"""Every computed example in the wiki article "The First Isomorphism Theorem for Groups"
(app/content/wiki/first-isomorphism-theorem-for-groups.md). Plain Python, no randomness.

Conventions as in groupkit.py. The cube group is loaded from rubiks-cube-group.py (its report
is run silently), and orders of permutation groups are computed with that script's
Schreier-Sims routine.

Run with the system Python:
    python tools/experiments/abstract-algebra/first-isomorphism-theorem-for-groups.py
"""
import cmath
import contextlib
import io
from math import factorial
from pathlib import Path

from groupkit import Zn, D, S, from_cycles, pmul, psign, is_hom

HERE = Path(__file__).resolve().parent


def fit_check(G, H, f, name):
    """f: dict G -> H. Check homomorphism, kernel normal, aK -> f(a) well defined and one-to-one,
    and |G| = |ker| |image|."""
    hom = is_hom(G, H, f)
    K = frozenset(a for a in G.el if f[a] == H.e)
    normal = all(G.mul(G.mul(g, k), G.inv(g)) in K for g in G.el for k in K)
    cos = {}
    for a in G.el:
        c = frozenset(G.mul(a, k) for k in K)
        cos.setdefault(c, set()).add(f[a])
    well = all(len(v) == 1 for v in cos.values())
    vals = [next(iter(v)) for v in cos.values()]
    inj = len(set(vals)) == len(vals)
    img = {f[a] for a in G.el}
    print(f'  {name}: homomorphism {hom}, |kernel| = {len(K)}, kernel normal {normal}, {len(cos)} cosets,'
          f' aK -> f(a) well defined {well}, one-to-one {inj}, |image| = {len(img)},'
          f' |G| = |K| |f(G)|: {len(G) == len(K) * len(img)}')
    return K, cos


print('== Z_36 -> Z_9, a mod 36 -> a mod 9')
Z36, Z9 = Zn(36), Zn(9)
f = {a: a % 9 for a in Z36.el}
K, cos = fit_check(Z36, Z9, f, 'Z_36 -> Z_9')
print('  kernel:', sorted(K))
for c, v in sorted(cos.items(), key=lambda t: min(t[0])):
    print(f'    {sorted(c)} -> {next(iter(v))}')
print('  (5 + K) + (7 + K) = 12 + K =', sorted(x for x in Z36.el if (x - 12) % 9 == 0), '-> 3 = 5 + 7 mod 9')

print('\n== D_8 -> {1, -1}, rotation or reflection')
D8 = D(8)
Sgn = type(Z9)([1, -1], lambda a, b: a * b, '{1,-1}')
fit_check(D8, Sgn, {g: g[0] for g in D8.el}, 'D_8 -> {+-1}')


def elt_order(G, a):
    k, x = 1, a
    while x != G.e:
        x, k = G.mul(x, a), k + 1
    return k


def abelian(G):
    return all(G.mul(a, b) == G.mul(b, a) for a in G.el for b in G.el)


# same normal subgroup and quotient, different groups: D_8 with <r>, Z_16 with <2>
Z16 = Zn(16)
rot = [g for g in D8.el if g[0] == 1]
evens = [x for x in Z16.el if x % 2 == 0]
print('  D_8: |<r>| =', len(rot), ' <r> cyclic:', max(elt_order(D8, g) for g in rot) == len(rot),
      ' quotient order', len(D8) // len(rot), ' abelian:', abelian(D8),
      ' largest element order', max(elt_order(D8, g) for g in D8.el))
print('  Z_16: |<2>| =', len(evens), ' <2> cyclic:', elt_order(Z16, 2) == len(evens),
      ' quotient order', len(Z16) // len(evens), ' abelian:', abelian(Z16),
      ' largest element order', max(elt_order(Z16, x) for x in Z16.el))

print('\n== S_n -> {1, -1}, sign')
for n in (4, 5):
    G = S(n)
    fit_check(G, Sgn, {p: psign(p) for p in G.el}, f'S_{n} -> {{+-1}}')

print('\n== exp_sigma: Z -> S_8, sigma = (1 5 2 8)(3 6 7)')
sigma = from_cycles(8, (1, 5, 2, 8), (3, 6, 7))
e8 = tuple(range(1, 9))
powers = [e8]
while True:
    nxt = pmul(sigma, powers[-1])
    if nxt == e8:
        break
    powers.append(nxt)
print('  sigma^k = identity exactly for k in 12Z:', len(powers) == 12,
      ' sigma^30 = sigma^6:', powers[30 % 12] == powers[6])

print('\n== Angles: R -> unit circle, t -> exp(2 pi i t)')
for t in (0.25, 1.25, -0.75, 0.6, 1.0, 3.0, -0.4, 2.6):
    z = cmath.exp(2j * cmath.pi * t)
    print(f'  t = {t:5}: ({z.real:+.4f}, {z.imag:+.4f})')
t1, t2 = 0.3, 0.85
lhs = cmath.exp(2j * cmath.pi * (t1 + t2))
rhs = cmath.exp(2j * cmath.pi * t1) * cmath.exp(2j * cmath.pi * t2)
print('  homomorphism spot check, t = 0.3 and 0.85:', abs(lhs - rhs) < 1e-12, ' 0.3 + 0.85 = 1.15 ~ 0.15 mod 1')

print('\n== The cube: cubie positions')
buf = io.StringIO()
ns = {'__name__': 'cube'}
with contextlib.redirect_stdout(buf):
    exec(compile((HERE / 'rubiks-cube-group.py').read_text(encoding='utf-8'), 'rubiks-cube-group.py', 'exec'), ns)
order_G, GEN, CORNERS, EDGES = ns['order_G'], ns['GEN'], ns['CORNERS'], ns['EDGES']
cubie_perm, schreier_sims, parse, state, sign = ns['cubie_perm'], ns['schreier_sims'], ns['parse'], ns['state'], ns['sign']
POS = CORNERS + EDGES
PIDX = {p: i for i, p in enumerate(POS)}


def as_tuple(m, positions):
    cp = cubie_perm(m, positions)
    idx = {p: i for i, p in enumerate(positions)}
    return tuple(idx[cp[p]] for p in positions)


gens_c = [as_tuple(GEN[f], CORNERS) for f in 'UDFBRL']
gens_ce = [as_tuple(GEN[f], POS) for f in 'UDFBRL']
gens_e = [as_tuple(GEN[f], EDGES) for f in 'UDFBRL']
oc, _ = schreier_sims(gens_c, 8)
oe, _ = schreier_sims(gens_e, 12)
oce, _ = schreier_sims(gens_ce, 20)
print('  |G| =', f'{order_G:,}')
print('  image in S_8 (corner positions):', f'{oc:,}', '= 8!:', oc == factorial(8),
      ' kernel order |G|/8! =', f'{order_G // oc:,}')
print('  image in S_12 (edge positions):', f'{oe:,}', '= 12!:', oe == factorial(12), ' kernel order |G|/12! =', f'{order_G // oe:,}')
print('  image in S_8 x S_12 (all cubie positions):', f'{oce:,}', '= 8! 12!/2:', oce == factorial(8) * factorial(12) // 2)
k = order_G // oce
print('  kernel order |G| / |image| =', f'{k:,}', '= 3^7 2^11:', k == 3 ** 7 * 2 ** 11, ' exact division:', order_G % oce == 0)
print('  3^7 =', 3 ** 7, ' 2^11 =', 2 ** 11, ' 8! 12!/2 =', f'{factorial(8) * factorial(12) // 2:,}')
# each generator: sign of corner permutation equals sign of edge permutation
for f in 'UDFBRL':
    cp, tw, ep, fl = state(GEN[f])
    print(f'  {f}: corner sign {sign(cp):+d}, edge sign {sign(ep):+d}')
sf = parse("U R2 F B R B2 R U2 L B2 R U' D' R2 F R' L B2 U2 F2")
cp, tw, ep, fl = state(sf)
print('  superflip (as in the cube article) moves no cubie:', all(cp[p] == p for p in CORNERS) and all(ep[p] == p for p in EDGES),
      ' flips all 12 edges:', sum(fl.values()) == 12, ' twists no corner:', sum(tw.values()) == 0)
m = parse("R U R' U'")
m2 = ns['power'](m, 2)
m6 = ns['power'](m, 6)
cp, tw, ep, fl = state(m6)
print("  (R U R' U')^6 is the identity:", m6 == ns['ID'])
m3 = ns['power'](m, 3)
cp, tw, ep, fl = state(m3)
print("  (R U R' U')^3: corners all home", all(cp[p] == p for p in CORNERS),
      ' edges all home', all(ep[p] == p for p in EDGES), ' twists', sorted(v for v in tw.values() if v))
print("  (R U R' U')^3: corners moved", sum(1 for p in CORNERS if cp[p] != p),
      ' flipped edges', sum(1 for v in fl.values() if v),
      ' in ker p_c', all(cp[p] == p for p in CORNERS), ' in ker p_e', all(ep[p] == p for p in EDGES))
cp, tw, ep, fl = state(m2)
print("  (R U R' U')^2: corners all home", all(cp[p] == p for p in CORNERS),
      ' edges all home', all(ep[p] == p for p in EDGES), ' twisted corners', sum(1 for v in tw.values() if v))
