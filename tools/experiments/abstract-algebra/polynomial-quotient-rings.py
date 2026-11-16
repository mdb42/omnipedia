"""Every computed example in the wiki article "Congruence-Class Arithmetic in Polynomial Rings"
(app/content/wiki/polynomial-quotient-rings.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). Examples: R[x]/(x^2 + 1) and the
complex numbers, Q[x]/(x^2 - 2) and Q(sqrt 2), the running example
f = x^4 + x^3 - x^2 - 2x - 2 as a modulus over Q and over Z_3, an inverse in Q[x]/(x^3 - 2), and
the two sixteen-element rings Z_2[x]/(x^4 + x^3 + 1) and Z_2[x]/(x^4 + 1).

Run with the system Python:
    python tools/experiments/abstract-algebra/polynomial-quotient-rings.py
"""
import math
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import (P, QQ, Zmod, add, mul, sub, neg, deg, fmt, divmod_poly, gcd,  # noqa: E402
                       factor_fp, ev)


def rem(K, a, p):
    return divmod_poly(K, a, p)[1]


def elements(K, p):
    return [P(K, list(c)) for c in product(K.elements(), repeat=deg(p))]


def table(K, p, op):
    els = elements(K, p)
    return els, {(a, b): rem(K, op(K, a, b), p) for a in els for b in els}


x2p1 = P(QQ, [1, 0, 1])
s2 = P(QQ, [-2, 0, 1])
f = P(QQ, [-2, -2, -1, 1, 1])

print('== Opening: [3 + 2x][1 - 4x] in R[x]/(x^2 + 1)')
prod_ = mul(QQ, P(QQ, [3, 2]), P(QQ, [1, -4]))
q, r = divmod_poly(QQ, prod_, x2p1)
print('  product', fmt(prod_), '= (x^2 + 1)(' + fmt(q) + ') + (' + fmt(r) + ')')
print('  complex check (3+2i)(1-4i) =', (3 + 2j) * (1 - 4j))
print('  other representatives: [3 + 2x + (x^2+1)x] [1 - 4x - 5(x^2+1)]:')
a2 = add(QQ, P(QQ, [3, 2]), mul(QQ, x2p1, P(QQ, [0, 1])))
b2 = sub(QQ, P(QQ, [1, -4]), mul(QQ, x2p1, P(QQ, [5])))
print('   ', fmt(a2), '*', fmt(b2), '=', fmt(mul(QQ, a2, b2)), '-> remainder', fmt(rem(QQ, mul(QQ, a2, b2), x2p1)))

print('\n== Rules that are not well defined modulo x^2 + 1')
print('  x^2 + 1 and 0 are in the same class; value at 0:', ev(QQ, x2p1, 0), 'vs 0; derivative 2x vs 0; degree 2 vs none')
print('  x^2 and -1 in same class; value at 1: 1 vs -1')

print('\n== Multiplication rules')
print('  mod x^2 + 1: (a + bx)(c + dx) = (ac - bd) + (ad + bc)x;  mod x^2 - 2: (ac + 2bd) + (ad + bc)x')
for (a, b, c, d) in [(1, 1, 3, -1), (2, 3, 4, 5)]:
    pr = rem(QQ, mul(QQ, P(QQ, [a, b]), P(QQ, [c, d])), s2)
    print(f'  ({a} + {b}x)({c} + {d}x) mod x^2 - 2 = {fmt(pr)}; rule gives {a*c + 2*b*d} + {a*d + b*c}x')

print('\n== Q[x]/(x^2 - 2): the running example under evaluation at sqrt 2')
print('  f mod x^2 - 2 =', fmt(rem(QQ, f, s2)))
print('  evaluation map: f(sqrt 2) =', (2 ** 0.5) ** 4 + (2 ** 0.5) ** 3 - 2 - 2 * 2 ** 0.5 - 2)

print('\n== Q[x]/(x^3 - 2): the inverse of [x + 1]')
c2 = P(QQ, [-2, 0, 0, 1])
q, r = divmod_poly(QQ, c2, P(QQ, [1, 1]))
print('  x^3 - 2 = (x + 1)(' + fmt(q) + ') + (' + fmt(r) + ')')
d, u, v = gcd(QQ, P(QQ, [1, 1]), c2)
print('  gcd', fmt(d), ' u =', fmt(u), ' v =', fmt(v))
print('  check (x+1)u + (x^3-2)v =', fmt(add(QQ, mul(QQ, P(QQ, [1, 1]), u), mul(QQ, c2, v))))
cb = 2 ** (1 / 3)
print('  numeric 1/(1 + cbrt 2) =', 1 / (1 + cb), ' (1 - cbrt 2 + cbrt 4)/3 =', (1 - cb + cb * cb) / 3)

print('\n== Q[x]/(f): zero divisors')
A, B = P(QQ, [-2, 0, 1]), P(QQ, [1, 1, 1])
print('  [x^2 - 2][x^2 + x + 1] = [', fmt(rem(QQ, mul(QQ, A, B), f)), ']')
d, u, v = gcd(QQ, P(QQ, [0, 1]), f)
print('  gcd(x, f) =', fmt(d), ' inverse of [x] mod f:', fmt(rem(QQ, u, f)),
      ' check', fmt(rem(QQ, mul(QQ, P(QQ, [0, 1]), u), f)))

print('\n== Z_3[x]/(f mod 3)')
K3 = Zmod(3)
f3 = P(K3, [-2, -2, -1, 1, 1])
print('  f mod 3 =', fmt(f3), ' factors', [fmt(t) for t in factor_fp(K3, f3)])
els = elements(K3, f3)
units = [a for a in els if a and gcd(K3, a, f3)[0] == (1,)]
zd = [a for a in els if a and any(b and not rem(K3, mul(K3, a, b), f3) for b in els)]
both = [a for a in els if a and (a in units) == (a in zd)]
print('  elements', len(els), ' units', len(units), ' zero divisors', len(zd), ' nonzero in neither/both:', len(both))
inv_by_search = [a for a in els if a and all(rem(K3, mul(K3, a, b), f3) != (1,) for b in els)]
print('  nonzero classes with no inverse by brute force:', len(inv_by_search), ' equals zero-divisor count:', len(inv_by_search) == len(zd))
print('  phi-like count 81 * (1 - 1/3) * (1 - 1/9) =', Fraction(81) * Fraction(2, 3) * Fraction(8, 9))
d, u, v = gcd(K3, P(K3, [0, 1]), f3)
print('  inverse of [x]:', fmt(rem(K3, u, f3)), ' check', fmt(rem(K3, mul(K3, P(K3, [0, 1]), u), f3)))
z1 = P(K3, [2, 1])
z2 = mul(K3, P(K3, [2, 1]), P(K3, [1, 0, 1]))
print('  [x + 2][' + fmt(z2) + '] =', fmt(rem(K3, mul(K3, z1, z2), f3)))
print('  [x^2 + 1][(x + 2)^2] =', fmt(rem(K3, mul(K3, P(K3, [1, 0, 1]), mul(K3, z1, z1)), f3)), ' (x+2)^2 =', fmt(mul(K3, z1, z1)))

print('\n== Two sixteen-element rings over Z_2')
K2 = Zmod(2)
one = (1,)
for name, p in [('x^4 + x^3 + 1', P(K2, [1, 0, 0, 1, 1])), ('x^4 + 1', P(K2, [1, 0, 0, 0, 1]))]:
    els, mt = table(K2, p, mul)
    _, at = table(K2, p, add)
    u = [a for a in els if a and any(mt[(a, b)] == one for b in els)]
    z = [a for a in els if a and any(b and not mt[(a, b)] for b in els)]
    laws = all(mt[(a, b)] == mt[(b, a)] and at[(a, b)] == at[(b, a)] for a in els for b in els)
    laws &= all(mt[(mt[(a, b)], c)] == mt[(a, mt[(b, c)])] and at[(at[(a, b)], c)] == at[(a, at[(b, c)])]
                and mt[(a, at[(b, c)])] == at[(mt[(a, b)], mt[(a, c)])] for a in els for b in els for c in els)
    print(f'  Z_2[x]/({name}): {len(els)} elements; factors {[fmt(t) for t in factor_fp(K2, p)]};'
          f' units {len(u)}, zero divisors {len(z)}; laws hold on all {len(els) ** 3} triples: {laws}')
    if name == 'x^4 + 1':
        odd = [a for a in els if a and sum(a) % 2 == 1]
        print('   units are exactly the classes with an odd number of terms (h(1) = 1):', sorted(odd) == sorted(u))
        x1 = P(K2, [1, 1])
        print('   [x + 1]^2 =', fmt(mt[(x1, x1)]), ' [x^2 + 1]^2 =', fmt(mt[(P(K2, [1, 0, 1]), P(K2, [1, 0, 1]))]),
              ' (x + 1)^3 =', fmt(mul(K2, x1, mul(K2, x1, x1))),
              ' [x + 1][x^3 + x^2 + x + 1] =', fmt(mt[(x1, P(K2, [1, 1, 1, 1]))]),
              ' [x][x^3] =', fmt(mt[(P(K2, [0, 1]), P(K2, [0, 0, 0, 1]))]))
        print('   phi-like count 16 * (1 - 1/2) =', 16 // 2)
    else:
        print('   values at 0 and 1:', ev(K2, p, 0), ev(K2, p, 1),
              '; remainder on division by x^2 + x + 1:', fmt(rem(K2, p, P(K2, [1, 1, 1]))))

print('\n== The constants form a copy of the field: Z_3 inside Z_3[x]/(f mod 3)')
print('  classes [0],[1],[2] distinct:', len({rem(K3, P(K3, [c]), f3) for c in range(3)}) == 3)
print('  [2][2] =', fmt(rem(K3, mul(K3, (2,), (2,)), f3)), ' [2] + [2] =', fmt(add(K3, (2,), (2,))))


print('\n== Worked problems (reference pass, Nov 2026)')
print('  First the checks for the proof steps written out in the reference pass, then Problem 1.')
from polyarith import all_monic, is_irreducible_fp  # noqa: E402

K3r = Zmod(3)
K2r = Zmod(2)

# Ring laws, one by one, in Z_3[x]/(x^2 + 2x + 2) and Z_3[x]/(x^2 + 2) (irreducible and reducible).
for pmod in (P(K3r, [2, 2, 1]), P(K3r, [2, 0, 1])):
    els = elements(K3r, pmod)
    A = lambda a, b: rem(K3r, add(K3r, a, b), pmod)   # noqa: E731
    M = lambda a, b: rem(K3r, mul(K3r, a, b), pmod)   # noqa: E731
    zero, one = (), P(K3r, [1])
    for a in els:
        assert A(a, zero) == a and M(a, one) == a and M(one, a) == a
        assert A(a, rem(K3r, neg(K3r, a), pmod)) == zero
        for b in els:
            assert A(a, b) == A(b, a) and M(a, b) == M(b, a)
            for c in els:
                assert A(A(a, b), c) == A(a, A(b, c))
                assert M(M(a, b), c) == M(a, M(b, c))
                assert M(a, A(b, c)) == A(M(a, b), M(a, c))
                assert M(A(b, c), a) == A(M(b, a), M(c, a))
    # the copy of the constants: [a] - [b] = [a - b], [a][b] = [ab], different constants different classes
    consts = [P(K3r, [c]) for c in range(3)]
    assert len(set(consts)) == 3
    for a in range(3):
        for b in range(3):
            assert rem(K3r, sub(K3r, P(K3r, [a]), P(K3r, [b])), pmod) == P(K3r, [a - b])
            assert M(P(K3r, [a]), P(K3r, [b])) == P(K3r, [a * b])
    print('  all eight ring laws and the copy of Z_3 in Z_3[x]/(' + fmt(pmod) + '): ok')

# Evaluation at a root is well defined; at a non-root it is not (Z_3, p = x^2 + 2 = (x - 1)(x + 1)).
pmod = P(K3r, [2, 0, 1])
allh = [P(K3r, list(c)) for c in product(range(3), repeat=5)]
for c in range(3):
    well = all(ev(K3r, h, c) == ev(K3r, rem(K3r, h, pmod), c) for h in allh)
    assert well == (ev(K3r, pmod, c) == 0)
    print(f'  evaluation at {c} well defined on classes modulo {fmt(pmod)}: {well}; p({c}) = {ev(K3r, pmod, c)}')

# Units of Z_3[x]/(fbar) by inclusion and exclusion: 81 - 27 - 9 + 3 = 48.
fbar = P(K3r, [1, 1, 2, 1, 1])
l1, q2 = P(K3r, [2, 1]), P(K3r, [1, 0, 1])
assert mul(K3r, mul(K3r, l1, l1), q2) == fbar and is_irreducible_fp(K3r, q2)
assert ev(K3r, q2, 1) == 2 and ev(K3r, l1, 1) == 0
els = elements(K3r, fbar)
by_l1 = [h for h in els if not rem(K3r, h, l1)]
by_q2 = [h for h in els if not rem(K3r, h, q2)]
both = [h for h in els if not rem(K3r, h, l1) and not rem(K3r, h, q2)]
assert both == [h for h in els if not rem(K3r, h, mul(K3r, l1, q2))]
units = [h for h in els if h and gcd(K3r, h, fbar)[0] == (1,)]
nonunits = [h for h in els if not h or gcd(K3r, h, fbar)[0] != (1,)]
assert set(nonunits) == set(by_l1) | set(by_q2)
assert (len(by_l1), len(by_q2), len(both)) == (27, 9, 3)
assert len(nonunits) == 27 + 9 - 3 == 33 and len(units) == 81 - 33 == 48
print('  multiples of x + 2:', len(by_l1), ' of x^2 + 1:', len(by_q2), ' of both:', len(both),
      ' non-units:', len(nonunits), ' units:', len(units))

# x and x - 1 are units modulo f over Q; x^2 + x + 1 is its own gcd with f.
assert f[0] == -2 and ev(QQ, f, 1) == -3
assert gcd(QQ, P(QQ, [0, 1]), f)[0] == (1,) and gcd(QQ, P(QQ, [-1, 1]), f)[0] == (1,)
assert gcd(QQ, P(QQ, [1, 1, 1]), f)[0] == P(QQ, [1, 1, 1])
print('  f(0) =', f[0], ' f(1) =', ev(QQ, f, 1), ' gcd(x, f) = gcd(x - 1, f) = 1, gcd(x^2 + x + 1, f) = x^2 + x + 1')

# Modulus (x + 1)^4 over Z_2: gcd(h, x^4 + 1) is a power of x + 1, and is 1 exactly when h(1) = 1.
m4 = P(K2r, [1, 0, 0, 0, 1])
xp1 = P(K2r, [1, 1])
pows = [P(K2r, [1])]
for _ in range(4):
    pows.append(mul(K2r, pows[-1], xp1))
assert pows[4] == m4
odd = 0
for h in elements(K2r, m4):
    if not h:
        continue
    d_ = gcd(K2r, h, m4)[0]
    assert d_ in pows
    assert (d_ == (1,)) == (ev(K2r, h, 1) == 1) == (sum(h) % 2 == 1)
    odd += d_ == (1,)
assert odd == 8
print('  modulo x^4 + 1 over Z_2: every gcd is a power of x + 1; units = remainders with an odd number of terms:', odd)

# Irreducible modulus x^4 + x^3 + 1: gcd 1 with every nonzero remainder.
m4i = P(K2r, [1, 0, 0, 1, 1])
assert is_irreducible_fp(K2r, m4i)
assert all(gcd(K2r, h, m4i)[0] == (1,) for h in elements(K2r, m4i) if h)
print('  modulo x^4 + x^3 + 1 over Z_2: gcd(h, modulus) = 1 for all 15 nonzero remainders: ok')


print('\n-- Problem 1 (assignment on subrings and quotient rings, problem 8): Z_2[x]/(x^3 + 1)')
c3 = P(K2r, [1, 0, 0, 1])
assert [fmt(t) for t in factor_fp(K2r, c3)] == ['x + 1', 'x^2 + x + 1']
assert mul(K2r, P(K2r, [1, 1]), P(K2r, [1, 1, 1])) == c3
assert [ev(K2r, P(K2r, [1, 1, 1]), c) for c in (0, 1)] == [1, 1]


def lab3(e):
    c = list(e) + [0] * (3 - len(e))
    return f'{c[2]}{c[1]}{c[0]}'


E8 = [P(K2r, [c0, c1, c2]) for c2 in range(2) for c1 in range(2) for c0 in range(2)]
assert len(set(E8)) == 8 and [lab3(e) for e in E8] == ['000', '001', '010', '011', '100', '101', '110', '111']
TABLE8 = [['001', '010', '011', '100', '101', '110', '111'],
          ['010', '100', '110', '001', '011', '101', '111'],
          ['011', '110', '101', '101', '110', '011', '000'],
          ['100', '001', '101', '010', '110', '011', '111'],
          ['101', '011', '110', '110', '011', '101', '000'],
          ['110', '101', '011', '011', '101', '110', '000'],
          ['111', '111', '000', '111', '000', '000', '111']]
for i, a in enumerate(E8[1:]):
    for j, b in enumerate(E8[1:]):
        assert lab3(rem(K2r, mul(K2r, a, b), c3)) == TABLE8[i][j], (lab3(a), lab3(b))
print('  all 49 entries of the multiplication table in the article: ok')
units8 = {lab3(a): lab3(b) for a in E8 for b in E8 if rem(K2r, mul(K2r, a, b), c3) == (1,)}
assert units8 == {'001': '001', '010': '100', '100': '010'}
zero8 = sorted((lab3(a), lab3(b)) for a in E8[1:] for b in E8[1:] if not rem(K2r, mul(K2r, a, b), c3))
assert zero8 == sorted([('011', '111'), ('101', '111'), ('110', '111'), ('111', '011'), ('111', '101'), ('111', '110')])
zd8 = sorted({a for a, _ in zero8})
assert zd8 == ['011', '101', '110', '111'] and len(zd8) + len(units8) == 7
for a in E8[1:]:
    assert (gcd(K2r, a, c3)[0] == (1,)) == (lab3(a) in units8)
    assert (ev(K2r, a, 1) == 0) == (lab3(a) in ('011', '101', '110'))
assert rem(K2r, mul(K2r, P(K2r, [1, 1]), P(K2r, [1, 1])), c3) == P(K2r, [1, 0, 1])
print('  units and inverses:', units8)
print('  zero divisors:', zd8, ' ordered pairs with product 0:', len(zero8), zero8)
