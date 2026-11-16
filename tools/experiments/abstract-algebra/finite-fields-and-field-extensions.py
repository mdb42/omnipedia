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


print('\n== Worked problems (reference pass, Nov 2026)')
print('  First the checks for the proofs written out in the reference pass, then Problem 1.')

# Powers of 1 + alpha in K, step by step, and of beta in L.
assert [fmt(qpow(K3, one_a, k, pK), 'a') for k in range(1, 5)] == ['a + 1', '2a', '2a + 1', '2']
for k in range(1, 5):
    assert qpow(K3, one_a, k + 4, pK) == rem(K3, mul(K3, P(K3, [2]), qpow(K3, one_a, k, pK)), pK)
assert [g(pw[k]) for k in range(9)] == ['1', 'b', '2b + 1', '2b + 2', '2', '2b', 'b + 2', 'b + 1', '1']
print('  (1 + a)^1..^4 = a + 1, 2a, 2a + 1, 2; powers 5..8 are 2 times powers 1..4; table of b^k: ok')

# psi(a + b*alpha) = a + b*s with s = 2b + 1, s^2 = 2: sums, products, one-to-one, generators.
s_ = pw[2]
assert rem(K3, mul(K3, s_, s_), pL) == (2,)
assert bij and hom
assert phi[()] == () and phi[P(K3, [1])] == P(K3, [1])
gensK = [e for e in Kel if e and order(K3, e, pK) == 8]
assert all(order(K3, phi[e], pL) == 8 for e in gensK) and len(gensK) == 4
print('  psi is a bijection respecting + and x; it sends the', len(gensK), 'generators of K to generators of L: ok')

# omega = -1/2 + (sqrt 3 / 2) i is a root of x^2 + x + 1, and t^2 + t + 1 > 0 for real t.
w = complex(-0.5, 3 ** 0.5 / 2)
assert abs(w * w + w + 1) < 1e-12 and abs(w * w - complex(-0.5, -3 ** 0.5 / 2)) < 1e-12
assert all((t / 100) ** 2 + t / 100 + 1 >= 0.75 for t in range(-1000, 1001))
print('  omega^2 + omega + 1 =', abs(w * w + w + 1), ' min of t^2 + t + 1 on a grid:',
      min((t / 100) ** 2 + t / 100 + 1 for t in range(-1000, 1001)))

# x^n - 2 over Q: Eisenstein at 2 (2 | -2, 4 does not divide -2, leading coefficient 1).
assert (-2) % 2 == 0 and (-2) % 4 != 0
print('  Eisenstein at 2 applies to x^n - 2: 2 | 2, 4 does not divide 2')


def splits_in(Kp, m_, pE):
    """Number of different roots of m_ in the field Kp[x]/(pE)."""
    return sum(1 for e in elements(Kp, pE) if not evalq(Kp, m_, e, pE))


# Proposition: an irreducible m of degree n over Z_p divides x^q - x (q = p^n) and has n different
# roots in every field with q elements built here.
for p_, n_ in [(2, 2), (2, 3), (2, 4), (3, 2), (3, 3), (5, 2), (11, 2)]:
    Kp = Zmod(p_)
    q_ = p_ ** n_
    irr = [h for h in all_monic(Kp, n_) if is_irreducible_fp(Kp, h)]
    xq = P(Kp, [0, -1] + [0] * (q_ - 2) + [1])
    for m_ in irr:
        assert not rem(Kp, xq, m_), (p_, n_, m_)
    fields = irr[:2] if q_ > 30 else irr
    checked = 0
    for pE in fields:
        for m_ in (irr if q_ <= 30 else irr[:6]):
            assert splits_in(Kp, m_, pE) == n_
            checked += 1
    print(f'  p = {p_}, n = {n_}: all {len(irr)} monic irreducibles divide x^{q_} - x;'
          f' {checked} (field, polynomial) pairs checked for {n_} different roots: ok')

# The Z_11 case named in the article: x^2 + x + 1 in Z_11[x]/(x^2 + 9) has the roots g + 5 and 10g + 5.
m11 = P(K11, [1, 1, 1])
assert is_irreducible_fp(K11, m11)
r11 = sorted(fmt(e, 'g') for e in E if not evalq(K11, m11, e, p121))
assert r11 == sorted(['g + 5', '10g + 5']), r11
print('  roots of x^2 + x + 1 in Z_11[x]/(x^2 + 9):', r11)

# Cubing permutes the roots of each quadratic over Z_3 in L, and (a + b)^3 = a^3 + b^3 in L.
for a in L:
    for b in L:
        assert qpow(K3, rem(K3, add(K3, a, b), pL), 3, pL) == rem(K3, add(K3, qpow(K3, a, 3, pL), qpow(K3, b, 3, pL)), pL)
for h in all_monic(K3, 2):
    for e in L:
        if not evalq(K3, h, e, pL):
            assert not evalq(K3, h, qpow(K3, e, 3, pL), pL)
assert [e for e in L if qpow(K3, e, 3, pL) == e] == [(), P(K3, [1]), P(K3, [2])]
for h in all_monic(K3, 2):
    if is_irreducible_fp(K3, h):
        assert all(qpow(K3, e, 3, pL) != e for e in L if not evalq(K3, h, e, pL))
print('  (a + b)^3 = a^3 + b^3 for all 81 pairs in L; the cube of a root of a monic quadratic over Z_3 is a root: ok')

# Splitting corollary on the running example: f splits over Z_11[x]/(x^2 + 9) into 4 linear factors.
rts = [e for e in E if not evalq(K11, f11, e, p121)]
prod_ = [P(K11, [1])]            # polynomial in y with coefficients in the field, lowest first
for r_ in rts:
    new = [()] * (len(prod_) + 1)
    for i, c in enumerate(prod_):
        new[i + 1] = rem(K11, add(K11, new[i + 1], c), p121)
        new[i] = rem(K11, sub(K11, new[i], mul(K11, c, r_)), p121)
    prod_ = new
assert len(rts) == 4 and prod_ == [P(K11, [c]) for c in f11]
print('  f = (y - r1)(y - r2)(y - r3)(y - r4) over the 121-element field, with the four roots found above: ok')


print('\n-- Problem 1 (assignment on subrings and quotient rings, problem 9): Z_2[x]/(x^3 + x + 1)')
c8 = P(K2, [1, 1, 0, 1])
assert [ev_ for ev_ in [(0 + 0 + 1) % 2, (1 + 1 + 1) % 2]] == [1, 1] and is_irreducible_fp(K2, c8)
T = P(K2, [0, 1])
names = {(): '0', (1,): '1', (0, 1): 't', (1, 1): 't + 1', (0, 0, 1): 't^2', (1, 0, 1): 't^2 + 1',
         (0, 1, 1): 't^2 + t', (1, 1, 1): 't^2 + t + 1'}
F8 = elements(K2, c8)
assert len(F8) == 8 and set(F8) == set(names)
tp = [qpow(K2, T, k, c8) for k in range(8)]
assert [names[e] for e in tp] == ['1', 't', 't^2', 't + 1', 't^2 + t', 't^2 + t + 1', 't^2 + 1', '1']
assert len(set(tp[:7])) == 7
print('  powers t^0..t^7:', [names[e] for e in tp])
INV = {'1': '1', 't': 't^2 + 1', 't^2': 't^2 + t + 1', 't + 1': 't^2 + t', 't^2 + t': 't + 1',
       't^2 + t + 1': 't^2', 't^2 + 1': 't'}
found = {names[a]: names[b] for a in F8 for b in F8 if rem(K2, mul(K2, a, b), c8) == (1,)}
assert found == INV and len(found) == 7
for i in range(7):
    assert INV[names[tp[i]]] == names[tp[(7 - i) % 7]]                 # inverse of t^i is t^(7 - i)
    assert qpow(K2, tp[i], 6, c8) == tp[(7 - i) % 7]                   # a^(-1) = a^6
    d_, u_, v_ = gcd(K2, tp[i], c8)
    assert d_ == (1,) and names[rem(K2, u_, c8)] == INV[names[tp[i]]]  # extended Euclid agrees
print('  inverses (by search, by t^(7-i), by a^6 and by extended Euclid):', found)
# the divisions quoted in the article
assert add(K2, mul(K2, T, P(K2, [1, 0, 1])), P(K2, [1])) == c8
assert add(K2, mul(K2, P(K2, [1, 1]), P(K2, [0, 1, 1])), P(K2, [1])) == c8
assert add(K2, mul(K2, T, P(K2, [0, 0, 1])), P(K2, [1, 1])) == c8
assert add(K2, mul(K2, P(K2, [1, 1]), P(K2, [1, 1])), P(K2, [1])) == P(K2, [0, 0, 1])
# x^8 - x and the roots of both cubics in this field
x8 = P(K2, [0, 1] + [0] * 6 + [1])
assert [fmt(t) for t in factor_fp(K2, x8)] == ['x', 'x + 1', 'x^3 + x^2 + 1', 'x^3 + x + 1']
other = P(K2, [1, 0, 1, 1])
assert [e for e in F8 if not evalq(K2, c8, e, c8)] and \
    {names[e] for e in F8 if not evalq(K2, c8, e, c8)} == {names[tp[1]], names[tp[2]], names[tp[4]]}
assert {names[e] for e in F8 if not evalq(K2, other, e, c8)} == {names[tp[6]], names[tp[5]], names[tp[3]]}
assert qpow(K2, P(K2, [1, 1]), 2, c8) == P(K2, [1, 0, 1]) and qpow(K2, P(K2, [1, 1]), 3, c8) == P(K2, [0, 0, 1])
print('  roots of x^3 + x + 1: t, t^2, t^4; roots of x^3 + x^2 + 1: t^6, t^5, t^3 (their inverses): ok')


print('\n-- Independent review (Nov 2026): the cube pattern holds in L, the 11th power over Z_11')
from math import comb  # noqa: E402

g5 = P(K11, [5, 1])                      # g + 5 in Z_11[x]/(x^2 + 9), g^2 = 2
g5sq = rem(K11, mul(K11, g5, g5), p121)
assert g5sq == P(K11, [5, 10])           # (g + 5)^2 = 10g + 5
assert qpow(K11, g5, 3, p121) == (1,)    # (g + 5)^3 = 1, not the other root
assert qpow(K11, g5, 11, p121) == P(K11, [5, 10])   # (g + 5)^11 = 10g + 5, the other root
gam = P(K11, [0, 1])
assert qpow(K11, gam, 11, p121) == P(K11, [0, 10]) and pow(5, 11, 11) == 5 and 32 % 11 == 10
assert qpow(K11, gam, 3, p121) == P(K11, [0, 2])    # g^3 = 2g, not -g
assert all(comb(11, k) % 11 == 0 for k in range(1, 11))
for a in E[::7]:
    for b in E[::5]:
        assert qpow(K11, rem(K11, add(K11, a, b), p121), 11, p121) == \
            rem(K11, add(K11, qpow(K11, a, 11, p121), qpow(K11, b, 11, p121)), p121)
for h in all_monic(K11, 2):              # the 11th power of a root of a quadratic over Z_11 is a root
    for e in E:
        if not evalq(K11, h, e, p121):
            assert not evalq(K11, h, qpow(K11, e, 11, p121), p121)
print('  (g + 5)^2 =', fmt(g5sq, 'g'), ' (g + 5)^3 =', fmt(qpow(K11, g5, 3, p121), 'g'),
      ' (g + 5)^11 =', fmt(qpow(K11, g5, 11, p121), 'g'))
print('  11 | C(11, k) for 0 < k < 11; (a + b)^11 = a^11 + b^11 on a sample; 11th powers permute roots: ok')
# generators: the table for L, the powers of 1 + a for K
assert order(K3, X, pL) == 8 and order(K3, one_a, pK) == 8
print('  b generates the nonzero elements of L and 1 + a those of K: ok')
