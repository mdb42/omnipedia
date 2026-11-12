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
