"""Every computed example in the wiki article "Building Fields from Irreducible Polynomials"
(app/content/wiki/finite-fields-and-field-extensions.md). Plain Python, no randomness.

Polynomial arithmetic is in polyarith.py (same folder). Fields: K = Z_3[x]/(x^2 + 1) (a square
root of 2 for Z_3), L = Z_3[x]/(x^2 + x + 2) (nine elements, with [x] generating the nonzero
elements), Z_11[x]/(x^2 + 9) (121 elements, a root of the running example f), and the AES field
Z_2[x]/(x^8 + x^4 + x^3 + x + 1) of FIPS 197.

Run with the system Python:
    python tools/experiments/abstract-algebra/finite-fields-and-field-extensions.py
"""
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polyarith import (P, QQ, Zmod, add, mul, sub, deg, fmt, divmod_poly, gcd, power,  # noqa: E402
                       roots, is_irreducible_fp, factor_fp, all_monic)


def rem(K, a, p):
    return divmod_poly(K, a, p)[1]


def elements(K, p):
    return [P(K, list(c)) for c in product(K.elements(), repeat=deg(p))]


def qpow(K, a, k, p):
    out = P(K, [1])
    for _ in range(k):
        out = rem(K, mul(K, out, a), p)
    return out


def order(K, a, p):
    k, cur = 1, rem(K, a, p)
    while cur != (1,):
        cur = rem(K, mul(K, cur, a), p)
        k += 1
    return k


def evalq(K, f, a, p):
    """f(a) in K[x]/(p), Horner."""
    v = ()
    for c in reversed(f):
        v = rem(K, add(K, mul(K, v, a), P(K, [c])), p)
    return v


def g(s, var='b'):
    return fmt(s, var)


K3 = Zmod(3)
X = P(K3, [0, 1])

print('== Squares in Z_3:', {a: a * a % 3 for a in range(3)})

print('\n== K = Z_3[x]/(x^2 + 1); a = [x]')
pK = P(K3, [1, 0, 1])
print('  x^2 + 1 values on Z_3:', [(a * a + 1) % 3 for a in range(3)], ' irreducible:', is_irreducible_fp(K3, pK))
for k in range(1, 5):
    print(f'  a^{k} =', fmt(qpow(K3, X, k, pK), 'a'))
one_a = P(K3, [1, 1])
print('  order of a:', order(K3, X, pK), ' order of 1 + a:', order(K3, one_a, pK))
print('  powers of 1 + a:', [fmt(qpow(K3, one_a, k, pK), 'a') for k in range(1, 9)])
print('  orders of all nonzero elements of K:', {fmt(e, 'a'): order(K3, e, pK) for e in elements(K3, pK) if e})

print('\n== L = Z_3[x]/(x^2 + x + 2); b = [x]')
pL = P(K3, [2, 1, 1])
print('  x^2 + x + 2 values on Z_3:', [(a * a + a + 2) % 3 for a in range(3)], ' irreducible:', is_irreducible_fp(K3, pL))
pw = {}
for k in range(0, 9):
    pw[k] = qpow(K3, X, k, pL)
    print(f'  b^{k} =', g(pw[k]))
print('  all 8 nonzero elements appear among b^0..b^7:', len({pw[k] for k in range(8)}) == 8)
log = {pw[k]: k for k in range(8)}
L = elements(K3, pL)
print('  orders:', {g(e): order(K3, e, pL) for e in L if e})
gens = [g(e) for e in L if e and order(K3, e, pL) == 8]
print('  generators (order 8):', gens)
print('  log table:', {g(e): log[e] for e in L if e})
# product via logs example
a_, b_ = P(K3, [1, 2]), P(K3, [2, 2])  # 1 + 2b and 2 + 2b
print('  (1 + 2b)(2 + 2b) =', g(rem(K3, mul(K3, a_, b_), pL)), ' logs', log[a_], log[b_], 'sum mod 8', (log[a_] + log[b_]) % 8,
      '-> b^k =', g(pw[(log[a_] + log[b_]) % 8]))
print('  inverse of 1 + 2b: b^', (8 - log[a_]) % 8, '=', g(pw[(8 - log[a_]) % 8]), ' check',
      g(rem(K3, mul(K3, a_, pw[(8 - log[a_]) % 8]), pL)))
print('  b^100 by repeated multiplication =', g(qpow(K3, X, 100, pL)), ' 100 = 8*12 + 4:', 8 * 12 + 4,
      ' b^4 =', g(pw[4]))
b2 = pw[2]
print('  b^2 =', g(b2), ' (b^2)^2 =', g(rem(K3, mul(K3, b2, b2), pL)), ' b^4 =', g(pw[4]))
sq2 = [g(e) for e in L if rem(K3, mul(K3, e, e), pL) == (2,)]
print('  square roots of 2 in L:', sq2)
print('  roots of x^2 + x + 2 in L:', [g(e) for e in L if not evalq(K3, pL, e, pL)])
print('  (x - b)(x + b + 1) has coefficients: x^1:', 'b + 1 - b = 1', ' x^0: -b(b+1) =',
      g(rem(K3, mul(K3, P(K3, [0, -1]), P(K3, [1, 1])), pL)))
print('  b^3 =', g(pw[3]), ' 2b + 2 = -b - 1')

print('\n== Multiplication table of L (rows/cols in order 0, 1, 2, b, b+1, b+2, 2b, 2b+1, 2b+2)')
order_ = [P(K3, [c0, c1]) for c1 in range(3) for c0 in range(3)]
for a in order_:
    print('  ', g(a).ljust(8), [g(rem(K3, mul(K3, a, c), pL)) for c in order_])

print('\n== Isomorphism K -> L, a + c*alpha -> a + c*(2b + 1)')
img = pw[2]  # 2b + 1
phi = {e: rem(K3, add(K3, P(K3, [e[0] if e else 0]), mul(K3, P(K3, [e[1] if len(e) > 1 else 0]), img)), pL)
       for e in elements(K3, pK)}
Kel = elements(K3, pK)
bij = len(set(phi.values())) == 9
hom = all(phi[rem(K3, add(K3, u, v), pK)] == rem(K3, add(K3, phi[u], phi[v]), pL)
          and phi[rem(K3, mul(K3, u, v), pK)] == rem(K3, mul(K3, phi[u], phi[v]), pL) for u in Kel for v in Kel)
print('  bijective:', bij, ' respects + and x on all 81 pairs:', hom)
print('  image of 1 + alpha:', g(phi[P(K3, [1, 1])]), ' = b^', log[phi[P(K3, [1, 1])]])

print('\n== a^9 = a in L, and x^9 - x over Z_3')
print('  a^9 = a for all a:', all(qpow(K3, e, 9, pL) == e for e in L))
x9 = P(K3, [0, -1] + [0] * 7 + [1])
fac = factor_fp(K3, x9)
print('  x^9 - x =', ' * '.join('(' + fmt(t) + ')' for t in fac))
print('  monic irreducible quadratics over Z_3:', [fmt(h) for h in all_monic(K3, 2) if is_irreducible_fp(K3, h)])
for h in all_monic(K3, 2):
    if is_irreducible_fp(K3, h):
        rs = [e for e in L if not evalq(K3, h, e, pL)]
        print(f'  roots in L of {fmt(h)}:', [f'b^{log[e]}' for e in rs])
prod_all = P(K3, [1])
print('  product of (x - c) over c in L equals x^9 - x: checked by roots count, 9 distinct roots ->',
      sum(1 for e in L if not evalq(K3, x9, e, pL)))

print('\n== Kronecker for the running example f')
f = P(QQ, [-2, -2, -1, 1, 1])
for name, p in [('x^2 - 2', P(QQ, [-2, 0, 1])), ('x^2 + x + 1', P(QQ, [1, 1, 1]))]:
    print(f'  in Q[x]/({name}): f([x]) =', fmt(evalq(QQ, f, P(QQ, [0, 1]), p)))
K11 = Zmod(11)
f11 = P(K11, [-2, -2, -1, 1, 1])
print('  f over Z_11 =', fmt(f11), ' roots in Z_11:', roots(K11, f11), ' factors', [fmt(t) for t in factor_fp(K11, f11)])
p121 = P(K11, [9, 0, 1])
print('  x^2 + 9 = x^2 - 2 over Z_11:', p121 == P(K11, [-2, 0, 1]), ' irreducible:', is_irreducible_fp(K11, p121),
      ' 2 is a square mod 11?', any(a * a % 11 == 2 for a in range(11)))
E = elements(K11, p121)
print('  field size', len(E), ' f([x]) =', fmt(evalq(K11, f11, P(K11, [0, 1]), p121)))
rf = [fmt(e, 'g') for e in E if not evalq(K11, f11, e, p121)]
print('  roots of f in Z_11[x]/(x^2 + 9) (g = [x]):', rf)

print('\n== Orders of finite fields up to 32 from irreducibles')
pp = []
for n in range(2, 33):
    fs = [q for q in range(2, n + 1) if n % q == 0 and all(q % r for r in range(2, q))]
    if len(fs) == 1:
        pp.append(n)
print('  prime powers:', pp, ' not prime powers:', [n for n in range(2, 33) if n not in pp])
for p_, d_ in [(2, 2), (2, 3), (3, 2), (2, 4), (5, 2), (3, 3), (2, 5)]:
    Kp = Zmod(p_)
    first = next(h for h in all_monic(Kp, d_) if is_irreducible_fp(Kp, h))
    print(f'  {p_ ** d_} elements: Z_{p_}[x]/({fmt(first)})')

print('\n== AES field, FIPS 197: m(x) = x^8 + x^4 + x^3 + x + 1')
K2 = Zmod(2)
m = P(K2, [1, 1, 0, 1, 1, 0, 0, 0, 1])
print('  irreducible over Z_2:', is_irreducible_fp(K2, m))


def byte(n):
    return P(K2, [(n >> i) & 1 for i in range(8)])


def tobyte(pol):
    return sum(c << i for i, c in enumerate(pol))


print('  {57} =', fmt(byte(0x57)), ' {13} =', fmt(byte(0x13)))
print('  {57}*{13} =', hex(tobyte(rem(K2, mul(K2, byte(0x57), byte(0x13)), m))))
print('  {57}*{02} =', hex(tobyte(rem(K2, mul(K2, byte(0x57), byte(0x02)), m))))
print('  order of {02} = x:', order(K2, byte(2), m), ' order of {03} = x + 1:', order(K2, byte(3), m))
inv = qpow(K2, byte(0x57), 254, m)
print('  {57}^254 =', hex(tobyte(inv)), ' check product', hex(tobyte(rem(K2, mul(K2, byte(0x57), inv), m))))
d, u, v = gcd(K2, byte(0x57), m)
print('  extended Euclid inverse of {57}:', hex(tobyte(rem(K2, u, m))))
