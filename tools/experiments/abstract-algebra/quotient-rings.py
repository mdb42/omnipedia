"""Every computed example in the wiki article "Congruence Modulo an Ideal and Quotient Rings"
(app/content/wiki/quotient-rings.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/quotient-rings.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import ZZ, Zmod, P, divmod_poly, ev, fmt, mul, add  # noqa: E402

F5 = Zmod(5)

print('== Congruence modulo J = (5, x - 2) in Z[x]: f = g exactly when f(2) = g(2) mod 5')
for coeffs in ([0, 0, 0, 1], [-3, 0, 0, 1], [1, 1, 0, 1], [4, -7, 0, 0, 2]):
    f = P(ZZ, coeffs)
    print(f'  {fmt(f):>18}: f(2) = {ev(ZZ, f, 2):>3}, class of {ev(ZZ, f, 2) % 5}')


def red(f, m):
    """Class of f in Z[x]/(5, m): reduce coefficients mod 5, then the remainder mod m in Z_5[x]."""
    return divmod_poly(F5, P(F5, list(f)), m)[1]


def pad(f):
    return tuple(list(f) + [0] * (2 - len(f)))


for name, m in (('x^2 - 3', P(F5, [-3, 0, 1])), ('x^2 - 4', P(F5, [-4, 0, 1]))):
    print(f'\n== Z[x]/(5, {name})')
    elems = [P(F5, [a, b]) for a, b in product(range(5), repeat=2)]
    print('  elements a + bx with a, b in 0..4:', len(elems))
    mulq = lambda f, g: red(mul(F5, f, g), m)
    one = P(F5, [1])
    units = [f for f in elems if f and any(mulq(f, g) == one for g in elems)]
    zd = [f for f in elems if f and any(g and not mulq(f, g) for g in elems)]
    print('  nonzero:', len(elems) - 1, ' units:', len(units), ' zero divisors:', len(zd))
    if name == 'x^2 - 3':
        print('  squares in Z_5:', sorted({a * a % 5 for a in range(5)}), '(3 is not one)')
        big = P(ZZ, [-9, 0, 6, 7])
        print('  7x^3 + 6x^2 - 9 reduces to', fmt(red(big, m)))
        print('  (1 + x)(2 + x) =', fmt(mulq(P(F5, [1, 1]), P(F5, [2, 1]))))
        print('  (1 + x)(2 + 3x) =', fmt(mulq(P(F5, [1, 1]), P(F5, [2, 3]))))
        print('  (2 + x)(c + dx) = 1 has solution:', [fmt(g) for g in elems if mulq(P(F5, [2, 1]), g) == one])
        print('  x has order: powers of x until 1:',
              next(k for k in range(1, 25) if red(P(F5, [0] * k + [1]), m) == one))
        def order(f):
            p, k = f, 1
            while p != one:
                p, k = mulq(p, f), k + 1
            return k
        orders = sorted({order(f) for f in units})
        print('  orders of units:', orders, '; elements of order 24:', sum(order(f) == 24 for f in units))
        print('  order of 1 + x:', order(P(F5, [1, 1])), '; order of 2 + x:', order(P(F5, [2, 1])))
    else:
        print('  (x - 2)(x + 2) =', fmt(mulq(P(F5, [-2, 1]), P(F5, [2, 1]))) or '0')
        print('  (x - 2)^2 =', fmt(mulq(P(F5, [-2, 1]), P(F5, [-2, 1]))))
        print('  x^2 = 4 has roots x = 2, 3 and also the classes:',
              [fmt(f) for f in elems if mulq(f, f) == P(F5, [4])])

print('\n== Quotients of Z_45')
n = 45
for d in (1, 3, 5, 9, 15, 45):
    q = d  # Z_45/(d) has d cosets: a + (d), a = 0..d-1
    dom = d > 1 and all((a * b) % d for a in range(1, d) for b in range(1, d))
    print(f'  Z_45/({d % n}): {q} cosets; integral domain: {dom}')
cos = sorted({tuple(sorted((a + k) % n for k in range(0, n, 9))) for a in range(n)})
print('  cosets of (9) =', len(cos), '; e.g. 4 + (9) =', sorted((4 + k) % n for k in range(0, n, 9)))
print('  (15) = {0, 15, 30}: 3 * 5 = 15 lies in it, 3 and 5 do not -> not prime')
