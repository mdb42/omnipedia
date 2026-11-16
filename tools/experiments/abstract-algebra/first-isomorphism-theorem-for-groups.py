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


print('\n== Worked problems (reference pass, Nov 2026)')
# (this article has no assignment problems; the block checks the steps written out in the reference pass)
import math  # noqa: E402
from groupkit import product_group, dname  # noqa: E402

# --- Z_36 -> Z_9: well defined on classes, onto, kernel, and it respects products too (the ring remark)
for a in range(-80, 80):
    for a2 in (a + 36, a - 72):
        assert a % 9 == a2 % 9
f36 = {a: a % 9 for a in Z36.el}
K36 = [a for a in Z36.el if f36[a] == 0]
assert {f36[a] for a in Z36.el} == set(Z9.el) and K36 == [0, 9, 18, 27] == sorted(Z36.generated([9]))
assert all((a * b % 36) % 9 == (a % 9) * (b % 9) % 9 for a in range(36) for b in range(36))
# --- finite trade: kernel N and |G|/|N| = |T| force onto
assert len(Z36) // len(K36) == len(Z9)

# --- delta on D_8 through the product rule r^a s^i * r^b s^j = r^(a + (-1)^i b) s^(i+j)
el = lambda a, i: (1, a % 8) if i == 0 else (-1, a % 8)  # noqa: E731
for a in range(8):
    for b in range(8):
        for i in (0, 1):
            for j in (0, 1):
                prod = D8.mul(el(a, i), el(b, j))
                assert prod == el(a + (-1) ** i * b, (i + j) % 2)
                assert prod[0] == (-1) ** i * (-1) ** j
assert {g for g in D8.el if g[0] == 1} == set(D8.generated([(1, 1)]))
print('  delta(r^a s^i) = (-1)^i is a homomorphism of D_8 onto {1, -1} with kernel <r>: checked on all 256 products')

# --- the sign-product map on S_3 x S_4 (the same statement as for S_8 x S_12, small enough to list)
S3, S4 = S(3), S(4)
PG = product_group(S3, S4)
sp = {x: psign(x[0]) * psign(x[1]) for x in PG.el}
assert is_hom(PG, Sgn, sp) and set(sp.values()) == {1, -1}
assert sum(1 for x in PG.el if sp[x] == 1) == math.factorial(3) * math.factorial(4) // 2
assert math.factorial(8) * math.factorial(12) // 2 == 9656672256000
print('  (alpha, beta) -> sgn alpha sgn beta on S_3 x S_4: homomorphism, onto, kernel of order 3! 4!/2 = 72')

# --- Cayley: g -> lambda_g on D_8 is a homomorphism with trivial kernel
lam = {g: tuple(D8.idx[D8.mul(g, x)] for x in D8.el) for g in D8.el}
comp = lambda p, q: tuple(p[q[i]] for i in range(len(q)))  # noqa: E731
assert all(lam[D8.mul(g, h)] == comp(lam[g], lam[h]) for g in D8.el for h in D8.el)
assert [g for g in D8.el if lam[g] == tuple(range(16))] == [D8.e] and len(set(lam.values())) == 16

# --- the circle: closure, and the kernel of w on a grid of sixteenths
w = lambda t: cmath.exp(2j * cmath.pi * t)  # noqa: E731
for k in range(-64, 65):
    t = k / 16
    assert (abs(w(t) - 1) < 1e-12) == (k % 16 == 0)
    assert abs(abs(w(t) / w(0.3)) - 1) < 1e-12
for t in (-0.4, 2.6):
    assert abs(w(t) - w(0.6)) < 1e-12
print(f'  w(0.6) = {w(0.6).real:+.4f} {w(0.6).imag:+.4f} i = w(-0.4) = w(2.6); w(t) = 1 only at integers (grid of 1/16)')

# --- uniqueness of the induced map and the counting rule, on every homomorphism Z_36 -> Z_9 and D_8 -> {1,-1}
for h in range(9):
    fh = {a: a * h % 9 for a in Z36.el}
    assert is_hom(Z36, Z9, fh)
    Kh = [a for a in Z36.el if fh[a] == 0]
    assert len(Z36) == len(Kh) * len(set(fh.values()))
    assert all(sum(1 for a in Z36.el if fh[a] == v) == len(Kh) for v in set(fh.values()))

# --- the companions, on D_8: second and third isomorphism theorems as counts and kernels
subsD = D8.subgroups()
normal = [N for N in subsD if all(D8.mul(D8.mul(g, n), D8.inv(g)) in N for g in D8.el for n in N)]
cs = lambda a, N: frozenset(D8.mul(a, n) for n in N)  # noqa: E731
n2 = n3 = 0
for N in normal:
    for Hs in subsD:
        img = {cs(h, N) for h in Hs}                               # h -> hN
        ker = [h for h in Hs if cs(h, N) == N]
        HN = {D8.mul(h, n) for h in Hs for n in N}
        assert set(ker) == set(Hs) & set(N) and img == {cs(x, N) for x in HN} and len(Hs) == len(ker) * len(img)
        n2 += 1
    for M in normal:
        if N <= M:
            m = {}
            for a in D8.el:                                        # aN -> aM is well defined
                m.setdefault(cs(a, N), set()).add(cs(a, M))
            assert all(len(v) == 1 for v in m.values())
            kern = {c for c, v in m.items() if next(iter(v)) == M}
            assert kern == {cs(x, N) for x in M} and len(m) == len(kern) * (16 // len(M))
            n3 += 1
print(f'  D_8: h -> hN has kernel H n N and image HN/N ({n2} pairs); aN -> aM has kernel M/N ({n3} pairs)')
print('  all assertions passed')


# --- independent review (Nov 2026)
# The cube reads MN as "M first", and S_n applies the right factor first. With c_M(x) = where M carries the
# cubie at position x, the map M -> c_M reverses products; M -> c_M^-1 is a homomorphism.
import random  # noqa: E402
rng = random.Random(532)
then_, inv_ = ns['then'], ns['inv']
faces = [GEN[f_] for f_ in 'UDFBRL']


def rmove(k_=15):
    m_ = ns['ID']
    for _ in range(k_):
        m_ = then_(m_, rng.choice(faces))
    return m_


def tinv(p_):
    r_ = [0] * len(p_)
    for i_, j_ in enumerate(p_):
        r_[j_] = i_
    return tuple(r_)


tmul = lambda p_, q_: tuple(p_[q_[i_]] for i_ in range(len(q_)))     # p o q, right factor first  # noqa: E731
tsign = lambda p_: (-1) ** (len(p_) - sum(1 for _ in cycles_of(p_)))  # noqa: E731


def cycles_of(p_):
    seen_ = set()
    for i_ in range(len(p_)):
        if i_ not in seen_:
            j_ = i_
            while j_ not in seen_:
                seen_.add(j_)
                j_ = p_[j_]
            yield i_


# as_tuple(m, positions)[i] = index of the position to which m carries the cubie at position i: this is c_M
assert as_tuple(parse('R U'), CORNERS) == tmul(as_tuple(GEN['U'], CORNERS), as_tuple(GEN['R'], CORNERS))   # c_MN = c_N c_M
fails = {'corners': 0, 'edges': 0, 'both': 0}
PAIRS = 2000
for _ in range(PAIRS):
    a_, b_ = rmove(), rmove()
    ab_ = then_(a_, b_)
    for key_, pos_ in (('corners', CORNERS), ('edges', EDGES), ('both', POS)):
        ca, cb, cab = as_tuple(a_, pos_), as_tuple(b_, pos_), as_tuple(ab_, pos_)
        assert cab == tmul(cb, ca)                                   # c_MN = c_N c_M (reversed)
        assert tinv(cab) == tmul(tinv(ca), tinv(cb))                 # p(MN) = p(M) p(N) with p(M) = c_M^-1
        if cab != tmul(ca, cb):
            fails[key_] += 1                                         # the map without inverses fails the rule
        assert tinv(ca) == as_tuple(inv_(a_), pos_)                  # c_M^-1 = c_(M^-1): same image set
        assert (ca == tuple(range(len(pos_)))) == (tinv(ca) == tuple(range(len(pos_))))   # same kernel
        assert tsign(ca) == tsign(tinv(ca))                          # same sign
    assert tsign(as_tuple(a_, CORNERS)) == tsign(as_tuple(a_, EDGES))
print(f'  cube: p(M) = c_M^-1 satisfies p(MN) = p(M) p(N) on {PAIRS} random pairs (corners, edges, both);')
print('        M -> c_M fails it on', fails, 'of them; inverting keeps image, kernel and sign')
assert all(v > 0 for v in fails.values())
# the subgroup generated by the inverses of the generators' permutations has the same order
oc2, _ = schreier_sims([tinv(g_) for g_ in gens_c], 8)
oe2, _ = schreier_sims([tinv(g_) for g_ in gens_e], 12)
oce2, _ = schreier_sims([tinv(g_) for g_ in gens_ce], 20)
assert (oc2, oe2, oce2) == (oc, oe, oce)

# second isomorphism theorem on D_8: HN is a subgroup, H n N is normal in H, |H/(H n N)| = |HN/N|;
# third: for normal N <= M, M/N is normal in G/N; correspondence: K -> K/N is a bijection, normal <-> normal
is_norm_in = lambda Kk, Gg: all(D8.mul(D8.mul(g_, k_), D8.inv(g_)) in Kk for g_ in Gg for k_ in Kk)  # noqa: E731
for N_ in normal:
    for Hs in subsD:
        HN_ = frozenset(D8.mul(h_, n_) for h_ in Hs for n_ in N_)
        HcapN = Hs & N_
        assert D8.is_subgroup(HN_) and is_norm_in(HcapN, Hs) and len(Hs) // len(HcapN) == len(HN_) // len(N_)
    above = [K_ for K_ in subsD if N_ <= K_]
    Q_ = {cs(a_, N_) for a_ in D8.el}
    qmul = lambda A_, B_: cs(D8.mul(next(iter(A_)), next(iter(B_))), N_)  # noqa: E731
    qinv = lambda A_: cs(D8.inv(next(iter(A_))), N_)                      # noqa: E731
    images = [frozenset(cs(k_, N_) for k_ in K_) for K_ in above]
    assert len(set(images)) == len(above)                                 # K -> K/N is one-to-one
    # every subgroup of G/N is some K/N: enumerate subgroups of G/N as closed subsets containing N
    from itertools import combinations as _comb  # noqa: E402
    Ql = sorted(Q_, key=lambda c_: min(D8.idx[x_] for x_ in c_))
    qsubs = set()
    for r_ in range(1, len(Ql) + 1):
        if len(Ql) % r_:
            continue
        for sub_ in _comb(Ql, r_):
            S_ = frozenset(sub_)
            if N_ in S_ and all(qmul(A_, B_) in S_ for A_ in S_ for B_ in S_):
                qsubs.add(S_)
    assert qsubs == set(images)                                           # ... and onto
    for K_, im_ in zip(above, images):
        qnormal = all(qmul(qmul(A_, B_), qinv(A_)) in im_ for A_ in Q_ for B_ in im_)
        assert qnormal == is_norm_in(K_, D8.el)                           # normal <-> normal
print('  D_8: second, third and correspondence theorems as stated hold for every normal N: checked')
print('  review assertions passed')
