"""Every computed example in the wiki article "Dihedral Groups"
(app/content/wiki/dihedral-groups.md). Plain Python, no randomness.

The vertices of the regular n-gon are labelled 0, 1, ..., n - 1 counterclockwise, vertex k
at angle 2 pi k / n. A symmetry is recorded by what it does to the labels. The element
(e, k), with e = +1 or -1, is the map x -> e x + k (mod n); r = (1, 1) is the rotation by
2 pi / n and s = (-1, 0) the reflection in the line through vertex 0 and the centre.
Products are composites, right factor first: (fg)(x) = f(g(x)).

Run with the system Python:
    python tools/experiments/abstract-algebra/dihedral-groups.py
"""
from itertools import permutations
from math import cos, sin, pi, gcd, isclose


def compose(f, g, n):
    """f g = f o g for elements written (e, k)."""
    (e1, k1), (e2, k2) = f, g
    return (e1 * e2, (e1 * k2 + k1) % n)


def as_map(f, n):
    e, k = f
    return tuple((e * x + k) % n for x in range(n))


def r_pow(a, n):
    return (1, a % n)


def r_pow_s(a, n):
    return (-1, a % n)


def name(f, n):
    e, k = f
    if e == 1:
        return '1' if k == 0 else ('r' if k == 1 else f'r^{k}')
    return 's' if k == 0 else ('rs' if k == 1 else f'r^{k}s')


def word(w, n):
    """Evaluate a word in r, s and their powers, e.g. ['r3', 's', 'r5', 's']."""
    out = (1, 0)
    for t in w:
        if t[0] == 'r':
            g = (1, int(t[1:] or 1) % n)
        else:
            g = (-1, 0)
            for _ in range(int(t[1:] or 1) - 1):
                g = compose(g, (-1, 0), n)
        out = compose(out, g, n)
    return out


def order(f, n):
    e, g, k = f, f, 1
    while g != (1, 0):
        g = compose(g, f, n)
        k += 1
    return k


def cycles(perm):
    seen, out = set(), []
    for i in range(len(perm)):
        if i in seen:
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = perm[j]
        if len(c) > 1:
            out.append('(' + ' '.join(map(str, c)) + ')')
    return ''.join(out) or '1'


print('== Adjacency-preserving permutations of the vertices of an n-gon')
for n in range(3, 11):
    adj = lambda i, j: (i - j) % n in (1, n - 1)
    good = [p for p in permutations(range(n))
            if all(adj(p[i], p[(i + 1) % n]) for i in range(n))]
    affine = {as_map((e, k), n) for e in (1, -1) for k in range(n)}
    print(f'  n = {n}: {len(good)} adjacency-preserving permutations, 2n = {2 * n},'
          f' equal to the maps x -> +-x + k: {set(good) == affine}')

print('\n== The geometry agrees with the formulas (n = 8)')
n = 8
V = [(cos(2 * pi * k / n), sin(2 * pi * k / n)) for k in range(n)]
def apply(M, v):
    return (M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1])
def nearest(v):
    return min(range(n), key=lambda k: (V[k][0] - v[0]) ** 2 + (V[k][1] - v[1]) ** 2)
th = 2 * pi / n
Rm = ((cos(th), -sin(th)), (sin(th), cos(th)))
Sm = ((1, 0), (0, -1))
print('  rotation matrix sends vertex x to x + 1:', all(nearest(apply(Rm, V[x])) == (x + 1) % n for x in range(n)))
print('  reflection diag(1, -1) sends vertex x to -x:', all(nearest(apply(Sm, V[x])) == (-x) % n for x in range(n)))
print('  rotation through 90 degrees = r^2 for the octagon; matrix', [[round(c, 6) + 0 for c in row] for row in
      [[cos(pi / 2), -sin(pi / 2)], [sin(pi / 2), cos(pi / 2)]]])

print('\n== The relations')
for n in (5, 7, 8):
    r, s, e = (1, 1), (-1, 0), (1, 0)
    rn = e
    for _ in range(n):
        rn = compose(rn, r, n)
    print(f'  n = {n}: r^n = 1: {rn == e}; s^2 = 1: {compose(s, s, n) == e}; '
          f'sr = r^-1 s: {compose(s, r, n) == compose(r_pow(-1, n), s, n)}; '
          f'srs = r^-1: {compose(compose(s, r, n), s, n) == r_pow(-1, n)}; rs = sr: {compose(r, s, n) == compose(s, r, n)}')
n = 8
print('  general rule (r^a s^i)(r^b s^j) = r^(a + (-1)^i b) s^(i + j), all a, b, i, j for n = 8:',
      all(compose((1 if i == 0 else -1, a), (1 if j == 0 else -1, b), n)
          == ((1 if (i + j) % 2 == 0 else -1), (a + (-1) ** i * b) % n)
          for a in range(n) for b in range(n) for i in (0, 1) for j in (0, 1)))

print('\n== Conjugation identities in D_8 (the octagon)')
inv = lambda f: next(g for g in [(e, k) for e in (1, -1) for k in range(n)] if compose(g, f, n) == (1, 0))
print('  every reflection is its own inverse:', all(compose(r_pow_s(a, n), r_pow_s(a, n), n) == (1, 0) for a in range(n)))
print('  (r^a s) r^k (r^a s)^-1 = r^-k for all a, k:',
      all(compose(compose(r_pow_s(a, n), r_pow(k, n), n), inv(r_pow_s(a, n)), n) == r_pow(-k, n)
          for a in range(n) for k in range(n)))
print('  r^j (r^a s) r^-j = r^(a+2j) s for all a, j:',
      all(compose(compose(r_pow(j, n), r_pow_s(a, n), n), r_pow(-j, n), n) == r_pow_s(a + 2 * j, n)
          for a in range(n) for j in range(n)))
print('  conjugates of s by rotations:', sorted({name(compose(compose(r_pow(j, n), (-1, 0), n), r_pow(-j, n), n), n) for j in range(n)}))
print('  conjugates of rs by rotations:', sorted({name(compose(compose(r_pow(j, n), (-1, 1), n), r_pow(-j, n), n), n) for j in range(n)}))
print('  r s =', name(word(['r', 's'], n), n), ' s r =', name(word(['s', 'r'], n), n),
      ' so s r = r^7 s = r^-1 s')

print('\n== D_8 as permutations of the vertex labels 0..7: cycle types')
from collections import Counter
def ctype(p):
    seen, out = set(), []
    for i in range(len(p)):
        if i in seen:
            continue
        L, j = 0, i
        while j not in seen:
            seen.add(j)
            j = p[j]
            L += 1
        out.append(L)
    return tuple(sorted(out, reverse=True))
for k in range(n):
    print(f'  rotation r^{k}: cycle type {ctype(as_map((1, k), n))}, gcd(8, k) = {gcd(8, k)}')
for k in range(n):
    print(f'  reflection {name((-1, k), n)}: cycle type {ctype(as_map((-1, k), n))}')
nofix = [name((e, k), n) for e in (1, -1) for k in range(n) if all(as_map((e, k), n)[x] != x for x in range(n))]
print('  symmetries fixing no vertex:', len(nofix), nofix)
for m in range(3, 13):
    rc = all(ctype(as_map((1, k), m)) == tuple([m // gcd(m, k)] * gcd(m, k)) for k in range(m))
    print(f'  n = {m}: r^k is gcd(n, k) cycles of length n/gcd(n, k) for every k: {rc}; '
          f'reflection cycle types {sorted(Counter(ctype(as_map((-1, k), m)) for k in range(m)).items())}')

print('\n== Orders')
for n in (7, 8, 12):
    rot = {k: order((1, k), n) for k in range(n)}
    ok = all(rot[k] == n // gcd(n, k) for k in range(n))
    refl = {order((-1, k), n) for k in range(n)}
    print(f'  n = {n}: rotation r^k has order n / gcd(n, k) for all k: {ok}; reflection orders: {refl}')
n = 8
counts = {}
for e in (1, -1):
    for k in range(n):
        o = order((e, k), n)
        counts[o] = counts.get(o, 0) + 1
print('  D_8: number of elements of each order:', dict(sorted(counts.items())))
from math import gcd as _g
phi = lambda m: sum(1 for k in range(1, m + 1) if _g(k, m) == 1)
for m in range(3, 13):
    rot_counts = Counter(order((1, k), m) for k in range(m))
    phi_ok = all(rot_counts[d] == phi(d) for d in range(1, m + 1) if m % d == 0)
    inv2 = sum(1 for e in (1, -1) for k in range(m) if order((e, k), m) == 2)
    print(f'  n = {m}: rotations of order d number phi(d) for every d | n: {phi_ok}; '
          f'elements of order 2: {inv2} (n odd -> n, n even -> n + 1: {inv2 == (m if m % 2 else m + 1)}); '
          f'max order {max(order((e, k), m) for e in (1, -1) for k in range(m))}')
print('  orders of r^k in D_8, k = 0..7:', [order((1, k), 8) for k in range(8)])
print('  orders of r^k in D_12, k = 0..11:', [order((1, k), 12) for k in range(12)])

print('\n== Which vertices a reflection r^k s fixes (2x = k mod n)')
for n in (7, 8):
    for k in range(n):
        fixed = [x for x in range(n) if (-x + k) % n == x]
        print(f'  n = {n}, r^{k}s fixes vertices {fixed}; axis at angle {180 * k / n:g} degrees')

print('\n== Two reflections make a rotation through twice the angle between their axes')
n = 8
for a, b in [(3, 1), (1, 3), (5, 0), (2, 7)]:
    prod_ = compose((-1, a), (-1, b), n)
    print(f'  (r^{a}s)(r^{b}s) = {name(prod_, n)}: axes at {180 * a / n:g} and {180 * b / n:g} degrees,'
          f' rotation through {360 * prod_[1] / n:g} degrees')

print('\n== Distinct groups of the same order are told apart by element orders (D_8 vs Z_16)')
print('  largest element order in D_8:', max(order((e, k), 8) for e in (1, -1) for k in range(8)),
      '; Z_16 has an element of order 16 (the class of 1)')

print('\n== The heptagon (n = 7): every reflection fixes exactly one vertex')
print('  ', all(len([x for x in range(7) if (-x + k) % 7 == x]) == 1 for k in range(7)))

print('\n== Cayley table of D_8, elements ordered 1, r, ..., r^7, s, rs, ..., r^7 s')
n = 8
elts = [(1, k) for k in range(n)] + [(-1, k) for k in range(n)]
for f in elts:
    print('  ', ' '.join(f'{name(compose(f, g, n), n):>5s}' for g in elts))

print('\n== Check-your-understanding answers (octagon unless stated)')
n = 8
f = next(g for g in elts if as_map(g, n)[0] == 3 and as_map(g, n)[1] == 2)
print('  the symmetry sending vertex 0 to 3 and vertex 1 to 2:', name(f, n),
      '; mirror line at', 180 * f[1] / n, 'degrees; fixes vertices', [x for x in range(n) if as_map(f, n)[x] == x])
print('  s r^4 = r^4 s:', compose((-1, 0), (1, 4), n) == compose((1, 4), (-1, 0), n),
      '; rotations commuting with s:', [name((1, k), n) for k in range(n) if compose((-1, 0), (1, k), n) == compose((1, k), (-1, 0), n)])
print('  (rs)s =', name(compose((-1, 1), (-1, 0), n), n), 'of order', order(compose((-1, 1), (-1, 0), n), n),
      '; orders of rs and s:', order((-1, 1), n), order((-1, 0), n))
print('  decagon (n = 10): r^3 s fixes vertices', [x for x in range(10) if (-x + 3) % 10 == x],
      '; r^4 s fixes', [x for x in range(10) if (-x + 4) % 10 == x])

print('\n== Worked problems (reference pass, Nov 2026)')
# Body claims added in the reference pass.
for m in range(3, 13):
    # distances between vertices: chord 2 sin(pi d / n), smallest exactly for neighbours
    P = [(cos(2 * pi * k / m), sin(2 * pi * k / m)) for k in range(m)]
    for j in range(1, m):
        dd = min(j, m - j)
        dist = ((P[0][0] - P[j][0]) ** 2 + (P[0][1] - P[j][1]) ** 2) ** 0.5
        assert isclose(dist, 2 * sin(pi * dd / m), abs_tol=1e-12)
        assert (dd == 1) == isclose(dist, 2 * sin(pi / m), abs_tol=1e-9)
    # s r^k = r^k s exactly when r^(2k) = 1
    for k in range(m):
        assert (compose((-1, 0), (1, k), m) == compose((1, k), (-1, 0), m)) == ((2 * k) % m == 0)
    # rotations of order d: k = (n/d) j with gcd(d, j) = 1
    for d in range(1, m + 1):
        if m % d == 0:
            c = m // d
            assert [k for k in range(m) if order((1, k), m) == d] == [c * j for j in range(d) if gcd(d, j) == 1]
print('  chord lengths, commuting rotations, and rotations of order d as k = (n/d) j with gcd(d, j) = 1 (n = 3..12): True')
assert [k for k in range(8) if compose((-1, 0), (1, k), 8) == compose((1, k), (-1, 0), 8)] == [0, 4]

# Problem 1: D_6 in the assignment's notation. r = clockwise rotation = (1, -1) = the article's r^5;
# s = flip about the vertical axis = (-1, 3) = the article's r^3 s. Products right factor first.
n = 6
E6, R6, S6 = (1, 0), (1, 5), (-1, 3)
assert R6 == r_pow(-1, n) and S6 == r_pow_s(3, n)
assert [x for x in range(n) if as_map(S6, n)[x] == x] == []  # mirror line through midpoints of sides


def gpow(g, k):
    """g^k for any integer k (negative powers through the inverse)."""
    if k < 0:
        g = next(h for h in [(e, j) for e in (1, -1) for j in range(n)] if compose(g, h, n) == E6)
        k = -k
    out = E6
    for _ in range(k):
        out = compose(out, g, n)
    return out


def ev(*factors):
    """Product of (generator, exponent) pairs, written left to right as in the article."""
    out = E6
    for g, k in factors:
        out = compose(out, gpow(g, k), n)
    return out


listed = {('r', k): gpow(R6, k) for k in range(6)}
listed.update({('sr', k): compose(S6, gpow(R6, k), n) for k in range(6)})
assert len(set(listed.values())) == 12
nm = {v: (f'r^{k}' if t == 'r' else f'sr^{k}') for (t, k), v in listed.items()}
assert gpow(S6, 2) == E6 and gpow(R6, 6) == E6 and compose(R6, S6, n) == compose(S6, gpow(R6, 5), n)
for k in range(-12, 13):
    assert compose(gpow(R6, k), S6, n) == compose(S6, gpow(R6, -k), n)
    assert compose(S6, gpow(R6, k), n) == compose(gpow(R6, -k), S6, n)
    assert gpow(R6, k) == gpow(R6, k % 6) and gpow(S6, k) == gpow(S6, k % 2)
answers = [
    ('s^-1', ev((S6, -1)), listed[('sr', 0)]),
    ('r^-1', ev((R6, -1)), listed[('r', 5)]),
    ('r^8', ev((R6, 8)), listed[('r', 2)]),
    ('r^-2', ev((R6, -2)), listed[('r', 4)]),
    ('r^2 s', ev((R6, 2), (S6, 1)), listed[('sr', 4)]),
    ('(sr)(sr^2)', ev((S6, 1), (R6, 1), (S6, 1), (R6, 2)), listed[('r', 1)]),
    ('s^3 r^2 s^-4 r^-7 s r^3', ev((S6, 3), (R6, 2), (S6, -4), (R6, -7), (S6, 1), (R6, 3)), listed[('r', 2)]),
]
for label, got, want in answers:
    assert got == want, label
    print(f'  Problem 1(a): {label} = {nm[got]}')
# the answers do not depend on which reflection s is, or on the direction of r
for rr in ((1, 1), (1, 5)):
    for a in range(6):
        ss = (-1, a)
        gp = lambda g, k: gpow(g, k)
        w = lambda *fs: ev(*fs)
        assert w((rr, 2), (ss, 1)) == compose(ss, gp(rr, 4), n)
        assert w((ss, 1), (rr, 1), (ss, 1), (rr, 2)) == rr
        assert w((ss, 3), (rr, 2), (ss, -4), (rr, -7), (ss, 1), (rr, 3)) == gp(rr, 2)
ords = [order(listed[('r', k)], n) for k in range(6)] + [order(listed[('sr', k)], n) for k in range(6)]
assert ords == [1, 6, 3, 2, 3, 6, 2, 2, 2, 2, 2, 2]
assert [gcd(6, k) for k in range(6)] == [6, 1, 2, 3, 2, 1] and all(gcd(6, 6 - k) == gcd(6, k) for k in range(6))
assert [ords.count(d) for d in (1, 2, 3, 6)] == [1, 7, 2, 2]
print('  Problem 1(b): orders of 1, r, ..., r^5:', ords[:6], '; of s, sr, ..., sr^5:', ords[6:])
# The Cayley table of D_8 (figure cayley-d8.svg and the printout above), entry by entry against the product rule.
n = 8
elts8 = [(1, k) for k in range(n)] + [(-1, k) for k in range(n)]
for (e1, a) in elts8:
    row = [compose((e1, a), g, n) for g in elts8]
    assert sorted(row) == sorted(elts8)
    for (e2, b), got in zip(elts8, row):
        assert got == (e1 * e2, (a + e1 * b) % n) and as_map(got, n) == tuple(as_map((e1, a), n)[y] for y in as_map((e2, b), n))
print('  Cayley table of D_8: all 256 entries agree with the product rule and with composition of the vertex maps')

# Independent review (Nov 2026)
for m in range(3, 13):
    P = [(cos(2 * pi * k / m), sin(2 * pi * k / m)) for k in range(m)]
    assert isclose(sum(p[0] for p in P), 0, abs_tol=1e-12) and isclose(sum(p[1] for p in P), 0, abs_tol=1e-12)
    th_ = 2 * pi / m  # rotation through 2 pi / m fixes only the origin: det(R - I) = 2 - 2 cos(th) != 0
    assert (cos(th_) - 1) ** 2 + sin(th_) ** 2 > 1e-6 and isclose((cos(th_) - 1) ** 2 + sin(th_) ** 2, 2 - 2 * cos(th_))
    s_, r_ = (-1, 0), (1, 1)
    srs = compose(compose(s_, r_, m), s_, m)
    for k in range(-2 * m, 2 * m + 1):
        srks = compose(compose(s_, r_pow(k, m), m), s_, m)
        p_ = (1, 0)
        for _ in range(abs(k)):
            p_ = compose(p_, srs if k > 0 else compose(compose(s_, r_pow(-1, m), m), s_, m), m)
        assert srks == p_ == r_pow(-k, m)
print('  review: the vertices average to the origin; s r^k s = (s r s)^k = r^-k for all k (n = 3..12): True')
