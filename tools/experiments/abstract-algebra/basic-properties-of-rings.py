"""Every computed example in the wiki article "Basic Properties of Rings"
(app/content/wiki/basic-properties-of-rings.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/basic-properties-of-rings.py
"""
from fractions import Fraction as F
from itertools import product


def mul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))


def add(*Ms):
    return tuple(tuple(sum(M[i][j] for M in Ms) for j in range(2)) for i in range(2))


def scal(c, A):
    return tuple(tuple(c * x for x in row) for row in A)


def neg(A):
    return scal(-1, A)


I = ((1, 0), (0, 1))

print('== (-1)(-1) = 1 in Z_21: 20 * 20 =', 20 * 20, '=', f'21*{400 // 21} + {400 % 21}')
print('   (-a)(-b) = ab in Z_21 for all a, b:',
      all(((21 - a) % 21) * ((21 - b) % 21) % 21 == a * b % 21 for a in range(21) for b in range(21)))

print('\n== Sign rules in matrices: A(-B) = -(AB) = (-A)B and (-A)(-B) = AB')
A = ((1, 1), (0, 1))
B = ((1, 0), (1, 1))
print('  A =', A, ' B =', B)
print('  AB =', mul(A, B), ' BA =', mul(B, A))
print('  A(-B) =', mul(A, neg(B)), ' (-A)B =', mul(neg(A), B), ' (-A)(-B) =', mul(neg(A), neg(B)))

print('\n== (AB)^2 versus A^2 B^2')
# The integrity sweep (November 2026) replaced the worked instance of (A + B)^2 != A^2 + 2AB + B^2
# with this one; the four-term expansion itself is stated in general on the page.
AB = mul(A, B)
print('  AB =', AB, ' (AB)^2 = ABAB =', mul(AB, AB))
print('  A^2 =', mul(A, A), ' B^2 =', mul(B, B), ' A^2 B^2 =', mul(mul(A, A), mul(B, B)))
print('  (AB)^2 == A^2 B^2:', mul(AB, AB) == mul(mul(A, A), mul(B, B)))
print('  A(AB)B = A^2 B^2:', mul(mul(A, AB), B) == mul(mul(A, A), mul(B, B)))

print('\n== Multiples and powers: in Z_21, 5 * 4 (as 4+4+4+4+4) and 4^3')
print('  5*4 =', 5 * 4 % 21, ' 4^3 =', 4 ** 3 % 21, ' (-5)*4 =', (-5 * 4) % 21, ' = -(5*4):', (-(5 * 4)) % 21)
print('  rules (m + n)a = ma + na, m(na) = (mn)a, n(a + b) = na + nb hold mod 21 for m, n in -5..5, a, b in Z_21:',
      all(((m + n) * a) % 21 == (m * a + n * a) % 21 and (m * (n * a)) % 21 == (m * n * a) % 21
          and (n * (a + b)) % 21 == (n * a + n * b) % 21
          for m in range(-5, 6) for n in range(-5, 6) for a in range(21) for b in range(21)))

print('\n== A unit in M_2(R): C = [[3, 1], [4, 2]]')
C = ((F(3), F(1)), (F(4), F(2)))
det = C[0][0] * C[1][1] - C[0][1] * C[1][0]
Cinv = ((C[1][1] / det, -C[0][1] / det), (-C[1][0] / det, C[0][0] / det))
print('  det =', det, ' inverse =', [[str(x) for x in r] for r in Cinv])
print('  C Cinv =', [[str(x) for x in r] for r in mul(C, Cinv)], ' Cinv C =', [[str(x) for x in r] for r in mul(Cinv, C)])

print('\n== Zero divisors in M_2(R): D = [[1, 0], [0, 0]], E = [[0, 0], [0, 1]] (the two axis projections)')
D = ((1, 0), (0, 0))
E = ((0, 0), (0, 1))
print('  DE =', mul(D, E), ' ED =', mul(E, D), ' det D =', D[0][0] * D[1][1] - D[0][1] * D[1][0], ' det E =', E[0][0] * E[1][1] - E[0][1] * E[1][0])

print('\n== Gaussian integers: units, by search over |a|, |b| <= 20')
def gmul(z, w):
    (a, b), (c, d) = z, w
    return (a * c - b * d, a * d + b * c)
box = [(a, b) for a in range(-20, 21) for b in range(-20, 21)]
units = sorted({z for z in box for w in box if gmul(z, w) == (1, 0)})
print('  units found:', units)
N = lambda z: z[0] ** 2 + z[1] ** 2
z, w = (2, 1), (1, -1)
print('  z = 2 + i, w = 1 - i: zw =', gmul(z, w), ' N(z), N(w), N(zw) =', N(z), N(w), N(gmul(z, w)))
print('  N(zw) = N(z)N(w) for all z, w with |a|, |b| <= 6:',
      all(N(gmul(z, w)) == N(z) * N(w) for z in product(range(-6, 7), repeat=2) for w in product(range(-6, 7), repeat=2)))
print('  1/(2 + i) =', 1 / complex(2, 1), '(not a Gaussian integer)')

print('\n== Functions R -> R: f(x) = max(sin x, 0) and g(x) = max(-sin x, 0)')
import math
xs = [x / 4 for x in range(-40, 41)]
f = lambda x: max(math.sin(x), 0.0)
g = lambda x: max(-math.sin(x), 0.0)
print('  max |f(x) g(x)| on a grid from -10 to 10:', max(abs(f(x) * g(x)) for x in xs))
print('  f(pi/2), g(pi/2), f(-pi/2), g(-pi/2):', f(math.pi / 2), g(math.pi / 2), f(-math.pi / 2), g(-math.pi / 2))
u = lambda x: x * x + 1
print('  u(x) = x^2 + 1 and its reciprocal 1/(x^2 + 1) at x = 0, 1, 2:', [(u(x), F(1, u(x))) for x in (0, 1, 2)])
print('  for comparison, the inverse function of h(x) = 2x + 1 is (x - 1)/2; h(3) =', 2 * 3 + 1,
      ', reciprocal 1/h(3) =', F(1, 7), ', inverse function at 3:', F(3 - 1, 2))

print('\n== Group of units of Z_21: closed under products (spot: 4 * 5 = 20) and inverses')
U = [a for a in range(1, 21) if any(a * x % 21 == 1 for x in range(21))]
print('  units:', U, len(U))
print('  closed under multiplication:', all(a * b % 21 in U for a in U for b in U))

# Added in the pedagogical pass (November 2026): numbers for the check-your-understanding questions.
print('\n== Check: (-2)(-10) in Z_21 as 19 * 11')
print('  -2 =', -2 % 21, ' -10 =', -10 % 21, ' 19 * 11 =', 19 * 11, '=', f'21*{19 * 11 // 21} + {19 * 11 % 21}', ' 2 * 10 =', 20)

print('\n== Check: (A + I)^2 = A^2 + 2A + I for the matrix A above')
I2 = ((1, 0), (0, 1))
madd = lambda X, Y: tuple(tuple(X[i][j] + Y[i][j] for j in range(2)) for i in range(2))
mmul = lambda X, Y: tuple(tuple(sum(X[i][k] * Y[k][j] for k in range(2)) for j in range(2)) for i in range(2))
Am = ((1, 1), (0, 1))
lhs = mmul(madd(Am, I2), madd(Am, I2))
rhs = madd(madd(mmul(Am, Am), madd(Am, Am)), I2)
print('  (A + I)^2 =', lhs, ' A^2 + 2A + I =', rhs, ' equal:', lhs == rhs)

print('\n== Check: 3 + 2i and i^7 in Z[i]')
print('  (3 + 2i)(3 - 2i) =', gmul((3, 2), (3, -2)), ' N(3 + 2i) =', N((3, 2)), ' 1/(3 + 2i) =', 1 / complex(3, 2), ' (3 - 2i)/13 =', (3 - 2j) / 13)
z = (1, 0)
for _ in range(7):
    z = gmul(z, (0, 1))
print('  i^7 =', z, ' N =', N(z), ' i^7 * i =', gmul(z, (0, 1)))

print('\n== Check: units among functions, sin x and 2 + sin x')
import math
grid = [k / 100 for k in range(-1000, 1001)]
print('  sin(0) =', math.sin(0), ' min of 2 + sin x on the grid:', round(min(2 + math.sin(x) for x in grid), 4))

print('\n== Worked problems (reference pass, Nov 2026)')
from math import comb, gcd


def multiple(n, a, plus, negate, zero):
    """na by the article's definition: 1a = a, (n+1)a = na + a, 0a = 0, (-n)a = n(-a)."""
    if n == 0:
        return zero
    if n < 0:
        return multiple(-n, negate(a), plus, negate, zero)
    out = a
    for _ in range(n - 1):
        out = plus(out, a)
    return out


def power(a, n, times):
    out = a
    for _ in range(n - 1):
        out = times(out, a)
    return out


# Rules for multiples (Steps 1-7) in Z_21, with m, n from -6 to 6.
P21 = lambda x, y: (x + y) % 21
N21 = lambda x: (-x) % 21
mz = lambda n, a: multiple(n, a, P21, N21, 0)
ok = True
for a, b in product(range(21), repeat=2):
    for m, n in product(range(-6, 7), repeat=2):
        ok &= mz(m + n, a) == P21(mz(m, a), mz(n, a)) and mz(m, mz(n, a)) == mz(m * n, a)
    for n in range(-6, 7):
        ok &= mz(n, P21(a, b)) == P21(mz(n, a), mz(n, b)) and mz(-n, a) == N21(mz(n, a))
        ok &= mz(n, a) * b % 21 == mz(n, a * b % 21) == a * mz(n, b) % 21
assert ok and mz(5, 4) == 20 and mz(-5, 4) == 1 and 5 * 17 == 85 == 4 * 21 + 1
print('  rules for multiples, including (na)b = n(ab) = a(nb), in Z_21 for m, n in -6..6:', ok)

# The same rule for 2 x 2 integer matrices.
mm = lambda n, X: multiple(n, X, lambda U, V: add(U, V), neg, ((0, 0), (0, 0)))
Xs = [((1, 1), (0, 1)), ((1, 0), (1, 1)), ((0, -1), (1, 0)), ((2, 3), (-1, 4))]
assert all(mul(mm(n, X), Y) == mm(n, mul(X, Y)) == mul(X, mm(n, Y)) and mm(n, X) == scal(n, X)
           for X in Xs for Y in Xs for n in range(-5, 6))
print('  (nX)Y = n(XY) = X(nY) for integer matrices, n in -5..5: True')

# Powers.
assert all(power(a, k, lambda x, y: x * y % 21) * power(a, l, lambda x, y: x * y % 21) % 21 == pow(a, k + l, 21)
           and power(power(a, k, lambda x, y: x * y % 21), l, lambda x, y: x * y % 21) == pow(a, k * l, 21)
           for a in range(21) for k in range(1, 6) for l in range(1, 6))
print('  a^k a^l = a^(k+l) and (a^k)^l = a^(kl) in Z_21, k, l in 1..5: True')

# Pascal's rule and the binomial theorem.
assert all(comb(n, k - 1) + comb(n, k) == comb(n + 1, k) for n in range(1, 30) for k in range(1, n + 1))
for n in range(2, 13):
    for a, b in product(range(n), repeat=2):
        for e in range(1, 8):
            total = 0
            for k in range(e + 1):
                term = pow(a, e - k, n) * pow(b, k, n) % n
                total = (total + multiple(comb(e, k), term, lambda x, y: (x + y) % n, lambda x: -x % n, 0)) % n
            assert total == pow(a + b, e, n)
            assert pow(a * b, e, n) == pow(a, e, n) * pow(b, e, n) % n
print('  binomial theorem and (ab)^n = a^n b^n in Z_n, n = 2..12, exponents 1..7: True')
A_, B_ = ((1, 1), (0, 1)), ((1, 0), (1, 1))
C_ = add(mul(A_, A_), I)                     # commutes with A_
assert mul(A_, C_) == mul(C_, A_) and mul(A_, B_) != mul(B_, A_)
pw = lambda X, n: power(X, n, mul)
for e in range(1, 7):
    total = ((0, 0), (0, 0))
    for k in range(e + 1):
        term = pw(A_, e - k) if k == 0 else pw(C_, k) if k == e else mul(pw(A_, e - k), pw(C_, k))
        total = add(total, mm(comb(e, k), term))
    assert total == pw(add(A_, C_), e) and pw(mul(A_, C_), e) == mul(pw(A_, e), pw(C_, e))
assert pw(add(A_, B_), 2) != add(pw(A_, 2), scal(2, mul(A_, B_)), pw(B_, 2))
assert pw(add(A_, B_), 2) == add(pw(A_, 2), mul(B_, A_), mul(A_, B_), pw(B_, 2))
print('  binomial theorem for the commuting matrices A and A^2 + I, exponents 1..6: True; it fails for A, B')

# X X\' = (ad - bc) I = X\' X, used for inverses and for zero divisors among matrices.
for a, b, c, d in product(range(-3, 4), repeat=4):
    X, Xp = ((a, b), (c, d)), ((d, -b), (-c, a))
    assert mul(X, Xp) == scal(a * d - b * c, I) == mul(Xp, X)
print("  X X' = (ad - bc) I = X' X for entries in -3..3: True")

# Problem 1: in a commutative ring a product of zero divisors is 0 or a zero divisor.
for n in range(2, 61):
    zd = [a for a in range(1, n) if any(a * c % n == 0 for c in range(1, n))]
    assert zd == [a for a in range(1, n) if gcd(a, n) > 1]
    assert all(a * b % n == 0 or a * b % n in zd for a in zd for b in zd)
    assert all(a * b % n == 0 or a * b % n in zd for a in range(n) for b in zd)
print('  Z_n, n = 2..60: every product of zero divisors (and of any element with a zero divisor) is 0 or a zero divisor: True')
print('  Z_21: 3*7 =', 3 * 7 % 21, ' 6*7 =', 6 * 7 % 21, ' 3*6 =', 3 * 6 % 21, ' 18*7 =', 18 * 7, '=', 18 * 7 % 21)
assert 3 * 7 % 21 == 0 and 6 * 7 % 21 == 0 and 3 * 6 % 21 == 18 and 18 * 7 == 126 == 21 * 6

# Remark: shifts on integer sequences (first LEN terms kept; LEN large enough for the compositions used).
LEN = 12
ell = lambda v: v[1:] + (0,)                 # drop the first term (the true next term is unknown; pad)
ess = lambda v: (0,) + v[:-1]
pee = lambda v: (v[0],) + (0,) * (len(v) - 1)
vadd = lambda v, w: tuple(x + y for x, y in zip(v, w))
vs = [tuple((3 * i * i + 7 * i * j + j) % 11 - 5 for i in range(LEN)) for j in range(1, 9)]
for v in vs:
    assert ell(pee(v)) == (0,) * LEN and pee(ess(v)) == (0,) * LEN
    assert ell(ess(v))[:LEN - 1] == v[:LEN - 1]            # l(s(v)) = v on every term the truncation keeps
    for w in vs:
        for f in (ell, ess, pee):
            assert f(vadd(v, w)) == vadd(f(v), f(w))
ones = (1,) * LEN
print('  shifts: l(p(v)) = 0, p(s(v)) = 0, l(s(v)) = v, all additive; on (1,1,...):', ell(ones)[:3], ess(ones)[:3], pee(ones)[:3])

print('  -- from the assignment on 4.1, 5.1 and 5.2')
a_, b_ = ((1, 1), (0, 1)), ((1, 0), (1, 1))
sub = lambda U, V: add(U, neg(V))
s_, d_ = add(a_, b_), sub(a_, b_)
lhs_c, rhs_c = mul(s_, s_), add(mul(a_, a_), scal(2, mul(a_, b_)), mul(b_, b_))
lhs_d, rhs_d = mul(s_, d_), sub(mul(a_, a_), mul(b_, b_))
comm = sub(mul(b_, a_), mul(a_, b_))
print('  ab =', mul(a_, b_), ' ba =', mul(b_, a_), ' ba - ab =', comm)
print('  (a+b)^2 =', lhs_c, ' a^2 + 2ab + b^2 =', rhs_c)
print('  (a+b)(a-b) =', lhs_d, ' a^2 - b^2 =', rhs_d)
assert mul(a_, b_) == ((2, 1), (1, 1)) and mul(b_, a_) == ((1, 1), (1, 2)) and comm == ((-1, 0), (0, 1))
assert lhs_c == ((5, 4), (4, 5)) and rhs_c == ((6, 4), (4, 4)) and sub(lhs_c, rhs_c) == comm
assert d_ == ((0, 1), (-1, 0)) and lhs_d == ((-1, 2), (-2, 1)) and rhs_d == ((0, 2), (-2, 0)) and sub(lhs_d, rhs_d) == comm
grid = [((p, q), (r, t)) for p, q, r, t in product((-1, 0, 2), repeat=4)]
for X in grid:
    for Y in grid:
        S, D = add(X, Y), sub(X, Y)
        XX, YY, XY, YX = mul(X, X), mul(Y, Y), mul(X, Y), mul(Y, X)
        assert mul(S, S) == add(XX, YX, XY, YY) and mul(D, S) == add(XX, neg(YX), XY, neg(YY))
        assert mul(S, D) == add(XX, YX, neg(XY), neg(YY))
        commute = XY == YX
        assert (mul(S, S) == add(XX, scal(2, XY), YY)) == commute
        assert (mul(S, D) == sub(XX, YY)) == commute and (mul(D, S) == sub(XX, YY)) == commute
print('  expansions of (a+b)^2, (a-b)(a+b), (a+b)(a-b), and "school formula holds iff ab = ba", for', len(grid) ** 2, 'pairs: True')
print('  -- after the independent review')
assert all(mz(n, 0) == 0 for n in range(-6, 7))                      # Step 2: k0 = 0
# Step 8 with the second exponent larger than the first, in Z_21 and for matrices
t21 = lambda x, y: x * y % 21
assert all(power(power(a, k, t21), l, t21) == power(a, k * l, t21) and t21(power(a, k, t21), power(a, l, t21)) == power(a, k + l, t21)
           for a in range(21) for k in range(1, 4) for l in range(1, 9))
assert all(pw(pw(X, 2), 3) == pw(X, 6) and mul(pw(X, 2), pw(X, 5)) == pw(X, 7) for X in Xs)
# M_2(Z_2): every product of two zero divisors is zero or a zero divisor; no element is a one-sided zero divisor only
M2 = [((p, q), (r, t)) for p, q, r, t in product(range(2), repeat=4)]
m2 = lambda A, B: tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) % 2 for j in range(2)) for i in range(2))
O2, I2_ = ((0, 0), (0, 0)), ((1, 0), (0, 1))
nz2 = [X for X in M2 if X != O2]
right0 = [A for A in nz2 if any(m2(A, C) == O2 for C in nz2)]          # ac = 0 for a nonzero c
left0 = [A for A in nz2 if any(m2(C, A) == O2 for C in nz2)]           # ca = 0 for a nonzero c
zd2 = [A for A in nz2 if A in right0 or A in left0]
assert right0 == left0 == zd2 and len(M2) == 16
assert all(m2(A, B) == O2 or m2(A, B) in zd2 for A in zd2 for B in zd2)
assert all(any(m2(X, A) == I2_ for X in M2) for A in nz2 if A not in left0)   # xa != 0 for all nonzero x gives a left inverse
print('  M_2(Z_2): 16 matrices,', len(zd2), 'zero divisors (each two-sided); every product of two is 0 or a zero divisor: True')
# the "case left over" on the shifts: l kills p on the right, s is killed by p on the left; l is onto and s is one-to-one
for v in vs:
    assert ell(ess(v))[:LEN - 1] == v[:LEN - 1]
    for u in vs:
        if u != v:
            assert ess(u) != ess(v) or u[:LEN - 1] == v[:LEN - 1]
print('  shifts: s is one-to-one and l(s(v)) = v, so l is onto: True')
