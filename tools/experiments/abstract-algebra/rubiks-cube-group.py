"""Every computed claim in the wiki article "The Rubik's Cube Group"
(app/content/wiki/rubiks-cube-group.md). Plain Python, no randomness except a seeded
spot check.

The model: the cube is centred at the origin with cubie centres in {-1, 0, 1}^3. Axes:
x points right (R face), y up (U face), z toward the viewer (F face). A facet (sticker)
is a pair (cubie position p, outward normal n) with n a unit axis vector and p . n = 1.
The 6 centre facets never move, so the movable facets are the 24 on corners and the 24
on edges: 48 in all, numbered 0..47 in a fixed order. A clockwise quarter turn of the
face with outward normal a (clockwise as seen from outside, looking at the face) is the
rotation by -90 degrees about a applied to every facet whose cubie has p . a = 1:
    v -> -(a x v) + a (a . v).
A move is stored as a tuple m with m[i] = the facet position that facet i is carried to.
Cube notation reads left to right: the product MN means "M, then N", so as maps on facet
positions MN = N o M.

Run with the system Python:
    python tools/experiments/abstract-algebra/rubiks-cube-group.py
"""
import random
from itertools import product
from math import factorial, gcd, prod

# ---------------------------------------------------------------- geometry of facets
def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def rot(a, v):
    """Rotate v by -90 degrees about the unit axis vector a (clockwise seen from the tip of a)."""
    c = cross(a, v)
    d = dot(a, v)
    return tuple(-c[i] + a[i] * d for i in range(3))


AXES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
FACE = {'R': (1, 0, 0), 'L': (-1, 0, 0), 'U': (0, 1, 0), 'D': (0, -1, 0), 'F': (0, 0, 1), 'B': (0, 0, -1)}
NAME = {v: k for k, v in FACE.items()}

FACETS = []
for p in product((-1, 0, 1), repeat=3):
    nz = sum(1 for c in p if c)
    if nz < 2:
        continue  # the core and the six centres
    for n in AXES:
        if dot(p, n) == 1:
            FACETS.append((p, n))
INDEX = {f: i for i, f in enumerate(FACETS)}
N = len(FACETS)


def cubie_name(p):
    return ''.join(k for k in 'UDFBRL' if dot(p, FACE[k]) == 1)


def facet_name(f):
    p, n = f
    rest = ''.join(k for k in 'UDFBRL' if dot(p, FACE[k]) == 1 and FACE[k] != n)
    return NAME[n] + rest.lower()  # e.g. 'Ufr' = the U-facing sticker of the UFR corner


def turn(face):
    a = FACE[face]
    m = []
    for p, n in FACETS:
        if dot(p, a) == 1:
            m.append(INDEX[(rot(a, p), rot(a, n))])
        else:
            m.append(INDEX[(p, n)])
    return tuple(m)


ID = tuple(range(N))


def then(m1, m2):
    """The move 'm1, then m2' (written m1 m2 in cube notation)."""
    return tuple(m2[m1[i]] for i in range(N))


def inv(m):
    r = [0] * N
    for i, j in enumerate(m):
        r[j] = i
    return tuple(r)


GEN = {k: turn(k) for k in 'UDFBRL'}


def parse(s):
    """Parse a move string such as "R U2 D' B D'" (left to right)."""
    m = ID
    for tok in s.split():
        base = GEN[tok[0]]
        if tok.endswith("'"):
            g = inv(base)
        elif tok.endswith('2'):
            g = then(base, base)
        else:
            g = base
        m = then(m, g)
    return m


def power(m, k):
    r = ID
    for _ in range(k):
        r = then(r, m)
    return r


def cycles(m):
    seen, out = set(), []
    for i in range(N):
        if i in seen or m[i] == i:
            seen.add(i)
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = m[j]
        out.append(c)
    return out


def lcm(*xs):
    r = 1
    for x in xs:
        r = r * x // gcd(r, x)
    return r


def order(m):
    return lcm(*[len(c) for c in cycles(m)]) if m != ID else 1


# ---------------------------------------------------------------- cubies, twists, flips
CORNERS = [p for p in product((-1, 1), repeat=3)]
EDGES = [p for p in product((-1, 0, 1), repeat=3) if sum(1 for c in p if c) == 2]


def ref_normal(p):
    """Reference facet of a cubie position: its U/D facet if it has one, else its F/B facet."""
    if p[1] != 0:
        return (0, p[1], 0)
    return (0, 0, p[2])


def cubie_perm(m, positions):
    """Where the move sends each cubie position (via the reference facet)."""
    return {p: FACETS[m[INDEX[(p, ref_normal(p))]]][0] for p in positions}


def corner_cw_order(p):
    """The three normals of corner p in clockwise order seen from outside the cube, starting
    with its U/D normal. A cyclic order (a, b, c) of the three normals runs counterclockwise
    about the outward diagonal p exactly when (a x b) . c > 0."""
    a = (0, p[1], 0)
    b, c = (p[0], 0, 0), (0, 0, p[2])
    if dot(cross(a, b), c) > 0:
        b, c = c, b
    return [a, b, c]


def twist_increment(m, p):
    """Clockwise thirds by which move m turns the corner at position p, measured from the
    reference (U/D) facet of p to the facet of m(p) that receives it."""
    q = FACETS[m[INDEX[(p, ref_normal(p))]]]
    q_pos, q_n = q
    return corner_cw_order(q_pos).index(q_n)


def flip_increment(m, p):
    q_pos, q_n = FACETS[m[INDEX[(p, ref_normal(p))]]]
    return 0 if q_n == ref_normal(q_pos) else 1


def state(m):
    """(corner permutation, corner twists, edge permutation, edge flips) of the position
    reached from the solved cube by m, indexed by home position of each cubie."""
    cp = cubie_perm(m, CORNERS)
    ep = cubie_perm(m, EDGES)
    tw = {p: twist_increment(m, p) for p in CORNERS}
    fl = {p: flip_increment(m, p) for p in EDGES}
    return cp, tw, ep, fl


def sign(perm_dict):
    seen, s = set(), 1
    for p in perm_dict:
        if p in seen:
            continue
        L, q = 0, p
        while q not in seen:
            seen.add(q)
            q = perm_dict[q]
            L += 1
        if L % 2 == 0:
            s = -s
    return s


def cubie_cycles(perm_dict):
    seen, out = set(), []
    for p in perm_dict:
        if p in seen:
            continue
        c, q = [], p
        while q not in seen:
            seen.add(q)
            c.append(q)
            q = perm_dict[q]
        if len(c) > 1:
            out.append(c)
    return out


# ---------------------------------------------------------------- Schreier-Sims
def schreier_sims(gens, n):
    """Order of the permutation group generated by gens (each a tuple, i -> g[i]) on n points,
    by the deterministic Schreier-Sims algorithm. Returns the order and the basic orbit sizes."""
    def mul(a, b):  # a, then b
        return tuple(b[x] for x in a)

    def pinv(a):
        r = [0] * n
        for i, j in enumerate(a):
            r[j] = i
        return tuple(r)
    e = tuple(range(n))
    base, strong = [], []
    gens = [g for g in gens if g != e]
    if not gens:
        return 1, []

    def level_gens(i):
        return [g for g in strong if all(g[b] == b for b in base[:i])]

    def transversal(i):
        b, gs = base[i], level_gens(i)
        tr, queue = {b: e}, [b]
        while queue:
            x = queue.pop()
            for g in gs:
                y = g[x]
                if y not in tr:
                    tr[y] = mul(tr[x], g)
                    queue.append(y)
        return tr

    def sift(g, trs):
        for i, b in enumerate(base):
            y = g[b]
            if y not in trs[i]:
                return g
            g = mul(g, pinv(trs[i][y]))
        return g

    def add(g):
        strong.append(g)
        if all(g[b] == b for b in base):
            base.append(next(i for i in range(n) if g[i] != i))

    for g in gens:
        add(g)
    while True:
        trs = [transversal(i) for i in range(len(base))]
        new_gen = None
        for i in range(len(base) - 1, -1, -1):  # deepest level first
            for x, u in trs[i].items():
                for s in level_gens(i):
                    h = mul(mul(u, s), pinv(trs[i][s[x]]))
                    r = sift(h, trs)
                    if r != e:
                        new_gen = r
                        break
                if new_gen:
                    break
            if new_gen:
                break
        if new_gen is None:
            return prod(len(t) for t in trs), [len(t) for t in trs]
        add(new_gen)


# ================================================================ the article's claims
print('== The model')
print('  movable facets:', N, ' corners:', len(CORNERS), ' edges:', len(EDGES))
for k in 'UDFBRL':
    cs = cycles(GEN[k])
    print(f'  {k}: {len(cs)} cycles of lengths {sorted(len(c) for c in cs)} on facets;'
          f' order {order(GEN[k])}')
U, D, F, B, R, L = (GEN[k] for k in 'UDFBRL')
print("  U' = U^3:", inv(U) == power(U, 3), " U U' = identity:", then(U, inv(U)) == ID)
print('  U moves the F sticker of the UF edge to the L face:', facet_name(FACETS[U[INDEX[((0, 1, 1), (0, 0, 1))]]]))

print('\n== Not abelian: FR versus RF')
FR, RF = then(F, R), then(R, F)
print('  FR == RF:', FR == RF)
p = INDEX[((1, 1, 1), (0, 1, 0))]  # the U sticker of the UFR corner
print('  U sticker of the UFR corner goes to: under FR ->', facet_name(FACETS[FR[p]]),
      ' under RF ->', facet_name(FACETS[RF[p]]))
diff = sum(1 for i in range(N) if FR[i] != RF[i])
print('  facets placed differently by FR and RF:', diff, 'of', N)
print('  UD == DU (opposite faces commute):', then(U, D) == then(D, U),
      '  RL == LR:', then(R, L) == then(L, R))
pairs = [(a, b) for a in 'UDFBRL' for b in 'UDFBRL' if a < b and then(GEN[a], GEN[b]) == then(GEN[b], GEN[a])]
print('  commuting pairs of distinct face turns:', pairs)


def describe(s):
    m = parse(s)
    cp, tw, ep, fl = state(m)
    cc = cubie_cycles(cp)
    ec = cubie_cycles(ep)
    cdesc = []
    for c in cc:
        t = sum(tw[p] for p in c) % 3
        cdesc.append((len(c), t))
    edesc = []
    for c in ec:
        f = sum(fl[p] for p in c) % 2
        edesc.append((len(c), f))
    # twisted/flipped cubies that stay in place
    fixed_tw = [cubie_name(p) for p in CORNERS if cp[p] == p and tw[p]]
    fixed_fl = [cubie_name(p) for p in EDGES if ep[p] == p and fl[p]]
    corner_part = lcm(*[L_ * (3 if t else 1) for L_, t in cdesc], *([3] if fixed_tw else [1]))
    edge_part = lcm(*[L_ * (2 if f else 1) for L_, f in edesc], *([2] if fixed_fl else [1]))
    print(f'  {s}: order {order(m)}')
    print(f'    corner cycles (length, net twist): {cdesc}; twisted in place: {fixed_tw}')
    print(f'    edge cycles (length, net flip): {edesc}; flipped in place: {fixed_fl}')
    print(f'    facet cycle lengths: {sorted((len(c) for c in cycles(m)), reverse=True)}')
    print(f'    corner part {corner_part}, edge part {edge_part}, lcm {lcm(corner_part, edge_part)}')
    return m


print('\n== Orders of some moves')
for s in ['U', 'U2', 'R U', 'F R', "R U R' U'", "R U2 D' B D'", "R' D' R D"]:
    describe(s)
RU = parse('R U')
def home_counts(m):
    cp, tw, ep, fl = state(m)
    return (sum(1 for p in CORNERS if cp[p] == p), sum(1 for p in CORNERS if cp[p] == p and tw[p] == 0),
            sum(1 for p in EDGES if ep[p] == p), sum(1 for p in EDGES if ep[p] == p and fl[p] == 0))


print('  powers: (corners home, corners home and untwisted, edges home, edges home and unflipped)')
for k in (3, 5, 7, 15, 21, 35, 105):
    print(f'    (R U)^{k}:', home_counts(power(RU, k)))
sexy = parse("R U R' U'")
for k in range(1, 7):
    print(f"    (R U R' U')^{k}:", home_counts(power(sexy, k)))
print("  (R U R' U')^-1 = U R U' R':", inv(sexy) == parse("U R U' R'"))
print("  facets moved by R U R' U':", sum(1 for i in range(N) if sexy[i] != i))
st = state(sexy)
print("  cubies moved by R U R' U':", [cubie_name(p) for p in CORNERS if st[0][p] != p],
      [cubie_name(p) for p in EDGES if st[2][p] != p],
      ' twisted:', {cubie_name(p): st[1][p] for p in CORNERS if st[1][p]})
g1260 = parse("R U2 D' B D'")
print("  (R U2 D' B D')^k = identity for k = 420, 630, 1260:", [power(g1260, k) == ID for k in (420, 630, 1260)])

print('\n== Conjugation: a setup move')
x = parse("R' D' R D")
y = parse("U R' D' R D U'")
print("  R' D' R D cubie effect:"); describe("R' D' R D")
describe("U R' D' R D U'")
for s_ in ["R' D' R D", "U R' D' R D U'"]:
    st = state(parse(s_))
    print(f'  {s_} moves corners', sorted(cubie_name(p) for p in CORNERS if st[0][p] != p),
          'and edges', sorted(cubie_name(p) for p in EDGES if st[2][p] != p))
print('  U takes the cubie at UBR to', cubie_name(cubie_perm(GEN['U'], CORNERS)[(1, 1, -1)]))

print('\n== Invariants: what each face turn does to corners and edges')
for k in 'UDFBRL':
    cp, tw, ep, fl = state(GEN[k])
    inc_c = [twist_increment(GEN[k], p) for p in CORNERS if dot(p, FACE[k]) == 1]
    inc_e = [flip_increment(GEN[k], p) for p in EDGES if dot(p, FACE[k]) == 1]
    print(f'  {k}: corner cycle lengths {[len(c) for c in cubie_cycles(cp)]}, edge cycle lengths '
          f'{[len(c) for c in cubie_cycles(ep)]}, sign corners {sign(cp)}, sign edges {sign(ep)}, '
          f'twist increments {sorted(inc_c)} (sum {sum(inc_c)}), flip increments {sorted(inc_e)} (sum {sum(inc_e)})')


def check_invariants(m):
    cp, tw, ep, fl = state(m)
    return sign(cp) == sign(ep) and sum(tw.values()) % 3 == 0 and sum(fl.values()) % 2 == 0


# The orientation of a cubie after a further move adds the move's increment at its position.
rng = random.Random(532)
ok_add = True
for _ in range(300):
    s = ' '.join(rng.choice('UDFBRL') + rng.choice(['', "'", '2']) for _ in range(rng.randint(1, 25)))
    m = parse(s)
    k = rng.choice('UDFBRL')
    m2 = then(m, GEN[k])
    cp, tw, ep, fl = state(m)
    cp2, tw2, ep2, fl2 = state(m2)
    for p in CORNERS:  # cubie whose home is p sits at cp[p]
        if tw2[p] != (tw[p] + twist_increment(GEN[k], cp[p])) % 3:
            ok_add = False
    for p in EDGES:
        if fl2[p] != (fl[p] + flip_increment(GEN[k], ep[p])) % 2:
            ok_add = False
    if not check_invariants(m2):
        ok_add = False
print('  300 seeded random sequences: twists and flips add as claimed, invariants hold:', ok_add)

print('\n== The order of the group')
order_G, orbit_sizes = schreier_sims([GEN[k] for k in 'UDFBRL'], N)
print('  Schreier-Sims order of <U, D, F, B, R, L> on 48 facets:', f'{order_G:,}')
print('  basic orbit sizes:', orbit_sizes)
assembled = factorial(8) * 3 ** 8 * factorial(12) * 2 ** 12
count = assembled // 12
print('  8! 3^8 12! 2^12 =', f'{assembled:,}', ' (positions of a cube taken apart and reassembled)')
print('  divided by 2 * 3 * 2 =', f'{count:,}')
print('  8! 3^7 12! 2^10 =', f'{factorial(8) * 3 ** 7 * factorial(12) * 2 ** 10:,}')
print('  equal to the Schreier-Sims order:', order_G == count)
print('  8! =', factorial(8), ' 12! =', factorial(12), ' 3^7 =', 3 ** 7, ' 2^11 =', 2 ** 11)


def factor(n):
    f, d = {}, 2
    while d * d <= n:
        while n % d == 0:
            f[d] = f.get(d, 0) + 1
            n //= d
        d += 1
    if n > 1:
        f[n] = f.get(n, 0) + 1
    return f


print('  prime factorization:', factor(order_G))
print('  assembled / |G| =', assembled // order_G, ' (one reachable position in 12)')

print('\n== Subgroups generated by fewer moves')
for name, gens in [('<U>', ['U']), ('<U, D>', ['U', 'D']), ('<R, U>', ['R', 'U']),
                   ('<U2, D2, F2, B2, R2, L2>', None)]:
    if gens is None:
        g = [then(GEN[k], GEN[k]) for k in 'UDFBRL']
    else:
        g = [GEN[k] for k in gens]
    o, _ = schreier_sims(g, N)
    print(f'  |{name}| = {o:,}', f' index in G = {order_G // o:,}' if order_G % o == 0 else '')

print('\n== The largest order of an element')
def partitions(n, maxpart=None):
    if maxpart is None:
        maxpart = n
    if n == 0:
        yield []
        return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k):
            yield [k] + rest


def options(n, mod):
    """All achievable (parity, order) pairs for n cubies with orientation group Z_mod:
    a cycle of length k contributes k, or k*mod if its net orientation is nonzero.
    Corners (mod 3): the number of cycles (fixed cubies included) with nonzero net twist
    cannot be exactly 1. Edges (mod 2): the number with net flip 1 must be even."""
    out = {}
    for part in partitions(n):
        par = sum(k - 1 for k in part) % 2
        for flags in product((0, 1), repeat=len(part)):
            t = sum(flags)
            if mod == 3 and t == 1:
                continue
            if mod == 2 and t % 2:
                continue
            o = lcm(*[k * (mod if f else 1) for k, f in zip(part, flags)])
            out.setdefault(par, {})
            if o not in out[par] or True:
                out[par][o] = (part, flags)
    return out


co, eo = options(8, 3), options(12, 2)
best = 0
for par in (0, 1):
    for oc, (pc, fc) in co[par].items():
        for oe, (pe, fe) in eo[par].items():
            if lcm(oc, oe) > best:
                best = lcm(oc, oe)
                arg = (pc, fc, pe, fe)
print('  largest lcm over all positions allowed by the three conditions:', best)
print('  attained for example by corner cycles', arg[0], 'twisted', arg[1], 'and edge cycles', arg[2], 'flipped', arg[3])
print('  largest corner part alone:', max(max(d) for d in co.values()), ' largest edge part alone:', max(max(d) for d in eo.values()))
print('  check: order formula agrees with the facet permutation order on 200 seeded random moves:',
      all((lambda m: (lambda cp, tw, ep, fl: order(m) == lcm(
          lcm(*[len(c) * (3 if sum(tw[p] for p in c) % 3 else 1) for c in cubie_cycles(cp)],
              *[3 for p in CORNERS if cp[p] == p and tw[p]]),
          lcm(*[len(c) * (2 if sum(fl[p] for p in c) % 2 else 1) for c in cubie_cycles(ep)],
              *[2 for p in EDGES if ep[p] == p and fl[p]])))(*state(m)))(
          parse(' '.join(rng.choice('UDFBRL') + rng.choice(['', "'", '2']) for _ in range(30))))
          for _ in range(200)))

print('\n== The superflip')
sf = parse("U R2 F B R B2 R U2 L B2 R U' D' R2 F R' L B2 U2 F2")
cp, tw, ep, fl = state(sf)
print('  superflip sequence (20 face turns): every cubie home:',
      all(cp[p] == p for p in CORNERS) and all(ep[p] == p for p in EDGES),
      ' all corners untwisted:', all(tw[p] == 0 for p in CORNERS),
      ' all 12 edges flipped:', all(fl[p] == 1 for p in EDGES))
print('  order of the superflip:', order(sf))
print('  commutes with every face turn:', all(then(sf, GEN[k]) == then(GEN[k], sf) for k in 'UDFBRL'))

print('\n== Kociemba\'s subgroup H = <U, D, R2, L2, F2, B2> (used by Rokicki et al. 2013)')
H_order, _ = schreier_sims([GEN['U'], GEN['D']] + [then(GEN[k], GEN[k]) for k in 'RLFB'], N)
print(f'  |H| = {H_order:,};  8! 8! 4! / 2 = {factorial(8) * factorial(8) * factorial(4) // 2:,};'
      f'  index |G|/|H| = {order_G // H_order:,}')

print('\n== A counting lower bound on the number of moves needed')
# Sequences of face turns (18 choices: 6 faces x {quarter, half, inverse quarter}) in which no
# face is turned twice in a row: 18 choices first, then 15 each time.
total, k = 1, 0
while total < order_G:
    k += 1
    total += 18 * 15 ** (k - 1)
print(f'  sequences of length <= {k - 1}: {total - 18 * 15 ** (k - 1):,} < |G|; of length <= {k}: {total:,}')
print(f'  so some position needs at least {k} face turns (crude count)')
# Refined: turns of opposite faces commute, so count only sequences in which a turn of D, B
# or L never directly follows a turn of U, F or R respectively's opposite in the other order:
# after U (resp. F, R) a D (resp. B, L) turn is allowed, but after D a U turn is not.
faces = 'UDFBRL'
opp = {'U': 'D', 'D': 'U', 'F': 'B', 'B': 'F', 'R': 'L', 'L': 'R'}
first = {'U': True, 'F': True, 'R': True, 'D': False, 'B': False, 'L': False}
def allowed(last, f):
    if last is None:
        return True
    if f == last:
        return False
    if f == opp[last] and first[f]:
        return False  # write U before D, never D before U
    return True
counts = {None: 1}
total, k = 1, 0
while total < order_G:
    k += 1
    new = {}
    for last, c in counts.items():
        for f in faces:
            if allowed(last, f):
                new[f] = new.get(f, 0) + 3 * c
    counts = new
    prev_total = total
    total += sum(counts.values())
print(f'  refined count: canonical sequences of length <= {k - 1}: {prev_total:,} < |G| = {order_G:,};'
      f' of length <= {k}: {total:,}')
print(f'  so some position needs at least {k} face turns')

print('\n== Odds and ends')
print('  order of R F:', order(parse('R F')), ';  F\' (F R) F == R F:', then(then(inv(F), then(F, R)), F) == parse('R F'))
print('  product of the basic orbit sizes equals |G|:', prod(orbit_sizes) == order_G)
print('  number of facets moved by R U:', sum(1 for i in range(N) if RU[i] != i),
      ' by R:', sum(1 for i in range(N) if R[i] != i))
st = state(RU)
print('  R U moves corners', [cubie_name(p) for p in CORNERS if st[0][p] != p], 'and twists in place',
      [cubie_name(p) for p in CORNERS if st[0][p] == p and st[1][p]], '; edges moved:', [cubie_name(p) for p in EDGES if st[2][p] != p])
print('  1/12 of assemblies reachable; probability a random reassembly is solvable = 1/12')

print('\n== Answers to the check-your-understanding questions')
print("  (R U)^-1 = U' R':", inv(RU) == parse("U' R'"), "; (R U)^-1 = R' U':", inv(RU) == parse("R' U'"))
U2_, D2_, R2_ = parse('U2'), parse('D2'), parse('R2')
print('  U commutes with D2:', then(U, D2_) == then(D2_, U), '; U commutes with R2:', then(U, R2_) == then(R2_, U))
o_UD2, _ = schreier_sims([U, D2_], N)
print('  |<U, D2>| =', o_UD2, '= 4 * 2')
st = state(parse("U' R' D' R D U"))
print("  U' (R' D' R D) U moves corners", sorted(cubie_name(p) for p in CORNERS if st[0][p] != p),
      '; U\' takes the cubie at UFL to', cubie_name(cubie_perm(inv(GEN['U']), CORNERS)[(-1, 1, 1)]))
corner_only = factorial(8) * 3 ** 8
corner_ok = factorial(8) // 2 * 3 ** 7
print('  corners reassembled at random, edges correct: solvable', corner_ok, 'of', corner_only,
      '=', f'1/{corner_only // corner_ok}')
print("  orders: R U R' U' =", order(sexy), "; its inverse U R U' R' =", order(inv(sexy)))
print("  R U R' U' corner cycles and edge cycles (cubies):", [(len(c), sum(state(sexy)[1][p] for p in c) % 3) for c in cubie_cycles(state(sexy)[0])],
      [(len(c), sum(state(sexy)[3][p] for p in c) % 2) for c in cubie_cycles(state(sexy)[2])])

print('\n== Worked problems (reference pass, Nov 2026)')
# Body claims added in the reference pass.
assert then(RU, parse("U' R'")) == ID and then(parse("U' R'"), RU) == ID
for a_ in range(4):
    for b_ in range(4):
        m_ = then(power(U, a_), power(D, b_))
        assert m_ == then(power(D, b_), power(U, a_))
assert len({then(power(U, a_), power(D, b_)) for a_ in range(4) for b_ in range(4)}) == 16
assert len({then(power(U, a_), power(D2_, b_)) for a_ in range(4) for b_ in range(2)}) == 8
assert factorial(8) * (factorial(12) // 2) * 3 ** 7 * 2 ** 11 == order_G
assert order(sf) == 2 and all(then(sf, inv(GEN[k_])) == then(inv(GEN[k_]), sf) for k_ in 'UDFBRL')
for w_, x_ in [("R U", "F"), ("R' D' R D", "U"), ("R U R' U'", "L2 B")]:
    assert order(then(then(parse(x_), parse(w_)), inv(parse(x_)))) == order(parse(w_))
print('  inverse of R U; U^a D^b (16 moves) and U^a (D2)^b (8 moves) distinct; 8! (12!/2) 3^7 2^11 = |G|;'
      ' conjugates have equal orders: True')


def direct_order(m):
    k_, p_ = 1, m
    while p_ != ID:
        p_, k_ = then(p_, m), k_ + 1
    return k_


def cubie_cycle_names(m):
    cp_, tw_, ep_, fl_ = state(m)
    out = []
    for perm_, ori, mod in ((cp_, tw_, 3), (ep_, fl_, 2)):
        for c_ in cubie_cycles(perm_):
            out.append(([cubie_name(p_) for p_ in c_], sum(ori[p_] for p_ in c_) % mod))
    fixed_turned = [cubie_name(p_) for p_ in CORNERS if cp_[p_] == p_ and tw_[p_]] + \
                   [cubie_name(p_) for p_ in EDGES if ep_[p_] == p_ and fl_[p_]]
    return out, fixed_turned


def is_rotation(c_, want):
    return len(c_) == len(want) and any(c_[i:] + c_[:i] == want for i in range(len(c_)))


# (a) R^10
R10 = power(R, 10)
assert R10 == parse('R2') and R10 != ID and then(R10, R10) == ID and direct_order(R10) == 2 and direct_order(R) == 4
print('  Problem 1(a): R^10 = R2, order', direct_order(R10))
# (b) R U R' U
mb = parse("R U R' U")
assert direct_order(mb) == 5 == order(mb) and [power(mb, k_) == ID for k_ in range(1, 6)] == [False] * 4 + [True]
assert sorted(len(c_) for c_ in cycles(mb)) == [5] * 5 and sum(1 for i_ in range(N) if mb[i_] != i_) == 25
cyc_b, turned_b = cubie_cycle_names(mb)
assert turned_b == [] and len(cyc_b) == 2 and cyc_b[0][1] == 0 and cyc_b[1][1] == 0
assert is_rotation(cyc_b[0][0], ['UBL', 'UFL', 'UBR', 'UFR', 'DFR'])
assert is_rotation(cyc_b[1][0], ['UL', 'UR', 'UF', 'UB', 'FR'])
print("  Problem 1(b): R U R' U has order", direct_order(mb), '; cubie cycles', cyc_b, '; facet cycle lengths',
      sorted(len(c_) for c_ in cycles(mb)))
# (c) R U' F' U
mc = parse("R U' F' U")
assert direct_order(mc) == 7 == order(mc) and [power(mc, k_) == ID for k_ in range(1, 8)] == [False] * 6 + [True]
assert sorted(len(c_) for c_ in cycles(mc)) == [7] * 5 and sum(1 for i_ in range(N) if mc[i_] != i_) == 35
cyc_c, turned_c = cubie_cycle_names(mc)
assert turned_c == [] and len(cyc_c) == 2 and cyc_c[0][1] == 0 and cyc_c[1][1] == 0
assert is_rotation(cyc_c[0][0], ['DFL', 'DFR', 'UFR', 'UBR', 'DBR', 'UFL', 'UBL'])
assert is_rotation(cyc_c[1][0], ['FL', 'DF', 'FR', 'UR', 'BR', 'DR', 'UL'])
st_c = state(mc)
assert sorted(cubie_name(p_) for p_ in CORNERS if st_c[0][p_] == p_) == ['DBL']
assert sorted(cubie_name(p_) for p_ in EDGES if st_c[2][p_] == p_) == sorted(['UF', 'UB', 'DL', 'DB', 'BL'])
st_b = state(mb)
assert sum(1 for p_ in CORNERS if st_b[0][p_] == p_) == 3 and sum(1 for p_ in EDGES if st_b[2][p_] == p_) == 7
print("  Problem 1(c): R U' F' U has order", direct_order(mc), '; cubie cycles', cyc_c, '; facet cycle lengths',
      sorted(len(c_) for c_ in cycles(mc)))
# Every move of at most 4 face turns is produced by a reduced sequence that is no longer.
turns18 = [(f_, g_) for f_ in faces for g_ in (GEN[f_], then(GEN[f_], GEN[f_]), inv(GEN[f_]))]
all_seq, red_seq = {ID: 0}, {ID: 0}
layer_all, layer_red = [ID], [(ID, None)]
for depth in range(1, 5):
    layer_all = list({then(m_, g_) for m_ in layer_all for _, g_ in turns18})
    for m_ in layer_all:
        all_seq.setdefault(m_, depth)
    nxt = {}
    for m_, last_ in layer_red:
        for f_, g_ in turns18:
            if allowed(last_, f_):
                nxt[(then(m_, g_), f_)] = None
    layer_red = list(nxt)
    for m_, _ in layer_red:
        red_seq.setdefault(m_, depth)
assert all_seq == red_seq
print('  moves of at most 4 face turns:', len(all_seq), '; each is reached by a reduced sequence of the same least length: True')

# Independent review (Nov 2026): the corner and edge position maps. c_M sends a position to where M puts its cubie.
# With MN = "M first", c_MN = c_N o c_M, so M -> c_M reverses right-factor-first products; M -> c_M^-1 is a homomorphism.
def comp(f, g):
    """f g = f o g (g first), the convention of S_n on this site."""
    return {p_: f[g[p_]] for p_ in g}


def dinv(f):
    return {v_: k_ for k_, v_ in f.items()}


rng2 = random.Random(9)
rand_move = lambda: parse(' '.join(rng2.choice('UDFBRL') + rng2.choice(['', "'", '2']) for _ in range(rng2.randint(1, 20))))
hom_ok, rev_ok, fails = True, True, 0
for _ in range(300):
    M_, N_ = rand_move(), rand_move()
    MN_ = then(M_, N_)
    for POS in (CORNERS, EDGES):
        cM, cN, cMN = cubie_perm(M_, POS), cubie_perm(N_, POS), cubie_perm(MN_, POS)
        rev_ok = rev_ok and cMN == comp(cN, cM)
        hom_ok = hom_ok and dinv(cMN) == comp(dinv(cM), dinv(cN))
        fails += cMN != comp(cM, cN)
        assert sign(dinv(cM)) == sign(cM)
        assert sorted(len(c_) for c_ in cubie_cycles(dinv(cM))) == sorted(len(c_) for c_ in cubie_cycles(cM))
assert hom_ok and rev_ok and fails > 0
cF, cR, cFR = cubie_perm(F, CORNERS), cubie_perm(R, CORNERS), cubie_perm(parse('F R'), CORNERS)
assert cFR == comp(cR, cF) and cFR != comp(cF, cR) and dinv(cFR) == comp(dinv(cF), dinv(cR))
print('  review: on 300 seeded pairs, c_MN = c_N o c_M and M -> c_M^-1 respects products (corners and edges): True;'
      ' M -> c_M fails the product rule on', fails, 'of 600 cases, e.g. for F, R')
