"""Every computed example in the wiki article "Congruence Modulo a Polynomial"
(app/content/wiki/congruence-modulo-a-polynomial.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). The running moduli are x^2 - 2 in Q[x]
and x^3 + x^2 + 1 in Z_2[x]; the running example of the previous unit,
f = x^4 + x^3 - x^2 - 2x - 2 = (x^2 - 2)(x^2 + x + 1), appears as a modulus and as a dividend.

Run with the system Python:
    python tools/experiments/abstract-algebra/congruence-modulo-a-polynomial.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import (P, QQ, Zmod, add, mul, sub, deg, fmt, divmod_poly, power, gcd,  # noqa: E402
                       is_irreducible_fp)


def rem(K, a, p):
    return divmod_poly(K, a, p)[1]


def congruent(K, a, b, p):
    return not rem(K, sub(K, a, b), p)


K2 = Zmod(2)
s2 = P(QQ, [-2, 0, 1])          # x^2 - 2
f = P(QQ, [-2, -2, -1, 1, 1])   # running example
g = P(QQ, [-2, -3, -2, 0, 1])   # its partner from the division article
p8 = P(K2, [1, 0, 1, 1])        # x^3 + x^2 + 1 over Z_2

print('== Opening: (1 + x)^5 modulo x^2 - 2 in Q[x]')
h = power(QQ, P(QQ, [1, 1]), 5)
q, r = divmod_poly(QQ, h, s2)
print('  (1 + x)^5 =', fmt(h))
print('  = (x^2 - 2)(' + fmt(q) + ') + (' + fmt(r) + ')')
a, b = 1, 1  # (1 + sqrt2)^5 by integer arithmetic in Z[sqrt 2]
x0, y0 = 1, 0
for _ in range(5):
    x0, y0 = x0 * a + 2 * y0 * b, x0 * b + y0 * a
print(f'  (1 + sqrt 2)^5 = {x0} + {y0} sqrt 2;  float check {(1 + 2 ** 0.5) ** 5:.6f} vs {x0 + y0 * 2 ** 0.5:.6f}')
print('  substitution x^2 -> 2: x^5 -> 4x, x^4 -> 4, x^3 -> 2x:',
      '1 + 5x + 10*2 + 10*2x + 5*4 + 4x =', 1 + 20 + 20, '+', 5 + 20 + 4, 'x')

print('\n== Definition examples')
print('  x^4 - 4 = (x^2 - 2)(x^2 + 2):', mul(QQ, s2, P(QQ, [2, 0, 1])) == P(QQ, [-4, 0, 0, 0, 1]))
print('  f mod (x^2 - 2) =', fmt(rem(QQ, f, s2)), '; f mod (x^2 + x + 1) =', fmt(rem(QQ, f, P(QQ, [1, 1, 1]))))
print('  g mod (x^2 - 2) =', fmt(rem(QQ, g, s2)))
print('  g - (-3x - 2) =', fmt(sub(QQ, g, P(QQ, [-2, -3]))), '= (x^2 - 2)(' + fmt(divmod_poly(QQ, sub(QQ, g, P(QQ, [-2, -3])), s2)[0]) + ')')
print('  f - g =', fmt(sub(QQ, f, g)), ' remainder mod x^2 - 2:', fmt(rem(QQ, sub(QQ, f, g), s2)))
x5 = P(K2, [0, 0, 0, 0, 0, 1])
print('  over Z_2: x^5 mod (x^3 + x^2 + 1) =', fmt(rem(K2, x5, p8)), ' quotient', fmt(divmod_poly(K2, x5, p8)[0]))

print('\n== Same remainder <=> congruent: exhaustive check over Z_2, deg < 7, modulus x^3 + x^2 + 1')
polys = [P(K2, list(c)) for c in product(range(2), repeat=7)]
ok = all((rem(K2, a, p8) == rem(K2, b, p8)) == congruent(K2, a, b, p8) for a in polys for b in polys)
print('  pairs checked:', len(polys) ** 2, ' all agree:', ok)

print('\n== Classes modulo x^3 + x^2 + 1 over Z_2')
rems = [P(K2, list(c)) for c in product(range(2), repeat=3)]
print('  remainders (8):', [fmt(r) for r in rems])
ks = rems
grid = {}
for r in rems:
    for k in ks:
        poly = add(K2, r, mul(K2, k, p8))
        grid[(r, k)] = poly
allp = [P(K2, list(c)) for c in product(range(2), repeat=6)]
vals = list(grid.values())
print('  r + k p for deg r < 3, deg k < 3 covers all 64 polys of degree < 6 exactly once:',
      sorted(vals) == sorted(allp), len(set(vals)))
cls = [grid[(P(K2, [1]), k)] for k in ks]
print('  the class of 1, members of degree < 6:', [fmt(c) for c in cls])

print('  over Q: x^3 mod (x^2 + x + 1) =', fmt(rem(QQ, P(QQ, [0, 0, 0, 1]), P(QQ, [1, 1, 1]))),
      '; x^3 - 1 = (x - 1)(x^2 + x + 1):', mul(QQ, P(QQ, [-1, 1]), P(QQ, [1, 1, 1])) == P(QQ, [-1, 0, 0, 1]))

print('\n== Counting classes: q^d')
for qn, d in [(2, 3), (3, 2), (3, 4), (5, 2), (11, 2), (2, 8)]:
    print(f'  Z_{qn}, degree {d}: {qn ** d}')

print('\n== Sums and products theorem, exhaustive over Z_2 with modulus x^3 + x^2 + 1, deg < 5')
small = [P(K2, list(c)) for c in product(range(2), repeat=5)]
bad = 0
for a in small:
    ra = rem(K2, a, p8)
    for c in small:
        rc = rem(K2, c, p8)
        if not congruent(K2, add(K2, a, c), add(K2, ra, rc), p8) or not congruent(K2, mul(K2, a, c), mul(K2, ra, rc), p8):
            bad += 1
print('  pairs', len(small) ** 2, 'failures', bad)

print('\n== Powers of x modulo x^3 + x^2 + 1 over Z_2')
cur = P(K2, [1])
for k in range(0, 10):
    print(f'  x^{k} = {fmt(cur)}')
    cur = rem(K2, mul(K2, cur, P(K2, [0, 1])), p8)
x100 = rem(K2, power(K2, P(K2, [0, 1]), 100), p8)
print('  x^100 mod p =', fmt(x100), ' 100 = 7*14 + 2:', 7 * 14 + 2)
print('  x^7 - 1 = p * q?', divmod_poly(K2, P(K2, [1, 0, 0, 0, 0, 0, 0, 1]), p8))

print('\n== Substitution rule h(a) = h(b): a = x^4 + x, b = rem; h(y) = y^2 + y + 1 over Z_2')
aa = P(K2, [0, 1, 0, 0, 1])
print('  x^4 + x mod p =', fmt(rem(K2, aa, p8)))
hh = lambda y: add(K2, add(K2, mul(K2, y, y), y), P(K2, [1]))
print('  h(x^4+x) mod p =', fmt(rem(K2, hh(aa), p8)), ' h(rem) mod p =', fmt(rem(K2, hh(rem(K2, aa, p8)), p8)))

print('\n== Cancellation')
d = gcd(QQ, s2, f)[0]
print('  gcd(x^2 - 2, f) =', fmt(d))
lhs = mul(QQ, s2, P(QQ, [0, 0, 1]))
rhs = mul(QQ, s2, P(QQ, [-1, -1]))
print('  (x^2 - 2) x^2 - (x^2 - 2)(-x - 1) =', fmt(sub(QQ, lhs, rhs)), ' equals f:', sub(QQ, lhs, rhs) == f)
print('  x^2 = -x - 1 mod f?', congruent(QQ, P(QQ, [0, 0, 1]), P(QQ, [-1, -1]), f),
      '; mod f/d = x^2 + x + 1?', congruent(QQ, P(QQ, [0, 0, 1]), P(QQ, [-1, -1]), P(QQ, [1, 1, 1])))
# coprime case: modulus x^2 - 2, factor x + 3
k = P(QQ, [3, 1])
print('  gcd(x + 3, x^2 - 2) =', fmt(gcd(QQ, k, s2)[0]))
# exhaustive check of the cancellation proposition over Z_3, modulus degree <= 3, k and a,b deg < 3
K3 = Zmod(3)
mods = [P(K3, list(c) + [1]) for n in range(1, 4) for c in product(range(3), repeat=n)]
ab = [P(K3, list(c)) for c in product(range(3), repeat=3)]
fails = checked = 0
for pm in mods:
    for kk in ab:
        if not kk:
            continue
        dd = gcd(K3, kk, pm)[0]
        pd = divmod_poly(K3, pm, dd)[0]
        for a_ in ab:
            for b_ in ab:
                checked += 1
                if congruent(K3, mul(K3, kk, a_), mul(K3, kk, b_), pm) != congruent(K3, a_, b_, pd):
                    fails += 1
print('  cancellation proposition over Z_3: monic moduli of degree 1..3, k, a, b of degree < 3:',
      checked, 'cases, failures', fails)
print('  x^3 + x^2 + 1 irreducible over Z_2:', is_irreducible_fp(K2, p8))


print('\n== Worked problems (reference pass, Nov 2026)')
print('  The unit has two assigned problems (assignment on subrings and quotient rings, problems 8 and 9).')
print('  They are in the next two articles; this article has none. The checks below cover the proof')
print('  steps written out in the reference pass.')
from polyarith import all_monic, scal, lc  # noqa: E402

K3 = Zmod(3)
low2 = [P(K2, list(c)) for c in product(range(2), repeat=5)]   # all 32 polynomials of degree < 5

# Powers: f = g (mod p) implies f^k = g^k; tested as rem(f^k) == rem(rem(f)^k), k = 1..6.
for a in low2:
    for k in range(1, 7):
        assert rem(K2, power(K2, a, k), p8) == rem(K2, power(K2, rem(K2, a, p8), k), p8)
print('  powers rule: f^k = (f mod p)^k (mod p) for all 32 f of degree < 5, k = 1..6: ok')


def subst(K, H, a):
    """H(a) for a polynomial a, H a list of constants (constant term first)."""
    out = ()
    for c in reversed(H):
        out = add(K, mul(K, out, a), P(K, [c]))
    return out


# Substitution: H(f) = H(f mod p) (mod p) for every H of degree <= 3 over Z_2.
for H in product(range(2), repeat=4):
    for a in low2:
        assert rem(K2, subst(K2, H, a), p8) == rem(K2, subst(K2, H, rem(K2, a, p8)), p8)
print('  substitution rule for all 16 H of degree <= 3 and all 32 f: ok')

# Degree bound: a product of two remainders (degree <= d - 1) has degree <= 2d - 2.
rems = [P(K2, list(c)) for c in product(range(2), repeat=3)]
assert max(deg(mul(K2, a, b)) for a in rems for b in rems if a and b) == 2 * 3 - 2
print('  largest degree of a product of two remainders modulo the cubic:', 2 * 3 - 2)

# A modulus and its monic associate have the same multiples (Z_3, p = 2x^2 + x + 1).
pn = P(K3, [1, 1, 2])
pm = scal(K3, K3.inv(lc(pn)), pn)
allf = [P(K3, list(c)) for c in product(range(3), repeat=5)]
assert all((not rem(K3, a, pn)) == (not rem(K3, a, pm)) for a in allf)
print('  ', fmt(pn), 'and its monic associate', fmt(pm), 'divide the same polynomials of degree < 5: ok')

# Powers of x modulo x^3 + x^2 + 1: never 0, period 7, seven different remainders.
X = P(K2, [0, 1])
pw = [rem(K2, power(K2, X, k), p8) for k in range(0, 60)]
assert all(pw), 'a power of x is congruent to 0'
assert all(pw[k + 7] == pw[k] for k in range(0, 53))
assert len(set(pw[:7])) == 7 and pw[7] == (1,)
assert rem(K2, power(K2, X, 100), p8) == pw[2]
print('  x^k is never 0 mod p (k < 60); x^(k+7) = x^k; x^0..x^6 are 7 different classes; x^100 = x^2: ok')

# gcd(x, f) = 1 over Q, and f(0) = -2.
d_, u_, v_ = gcd(QQ, P(QQ, [0, 1]), f)
assert d_ == (1,) and f[0] == -2
print('  gcd(x, f) =', fmt(d_), ' f(0) =', f[0])

# Irreducible modulus: every k not divisible by p is relatively prime to p (Z_3, degrees 2 and 3).
cnt = 0
for dgr in (2, 3):
    for p_ in all_monic(K3, dgr):
        if not is_irreducible_fp(K3, p_):
            continue
        for a in allf:
            if a and rem(K3, a, p_):
                assert gcd(K3, a, p_)[0] == (1,)
                cnt += 1
print('  irreducible p over Z_3 (degree 2, 3): gcd(k, p) = 1 for every k of degree < 5 with p not dividing k:',
      cnt, 'cases ok')

