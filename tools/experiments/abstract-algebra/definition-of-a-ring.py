"""Every computed example in the wiki article "Rings: Definition and Examples"
(app/content/wiki/definition-of-a-ring.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/definition-of-a-ring.py
"""
from fractions import Fraction
from itertools import product


def mat_mul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))


def mat_add(A, B):
    return tuple(tuple(A[i][j] + B[i][j] for j in range(2)) for i in range(2))


print('== Z_n is a commutative ring with identity: all ring laws, exhaustively, n = 1..12')
ok = True
for n in range(1, 13):
    R = range(n)
    for a, b, c in product(R, R, R):
        ok &= (a + b) % n == (b + a) % n and ((a + b) + c) % n == (a + (b + c)) % n
        ok &= (a * b * c) % n == (a * (b * c % n)) % n == ((a * b % n) * c) % n
        ok &= (a * (b + c)) % n == (a * b + a * c) % n and ((a + b) * c) % n == (a * c + b * c) % n
        ok &= (a * b) % n == (b * a) % n
    ok &= all((a + 0) % n == a and (a * 1) % n == a % n and (a + (n - a)) % n == 0 for a in R)
print('  holds:', ok)

print('\n== Even integers: no multiplicative identity')
print('  e with 2e = 2 must be 1, which is odd; e*4 = 4 also forces e = 1')

print('\n== Gaussian integers: (2 + 3i)(4 - i)')
z = complex(2, 3) * complex(4, -1)
print('  product =', z, '; formula (ac - bd) + (ad + bc)i =', (2 * 4 - 3 * -1, 2 * -1 + 3 * 4))
print('  (2 + 3i) + (4 - i) =', complex(2, 3) + complex(4, -1))

print('\n== Polynomials')
def pmul(f, g, n=None):
    h = [0] * (len(f) + len(g) - 1)
    for i, a in enumerate(f):
        for j, b in enumerate(g):
            h[i + j] += a * b
    if n:
        h = [c % n for c in h]
    return h
print('  (1 + 2x)(3 - x + x^2) coefficients (constant first):', pmul([1, 2], [3, -1, 1]))
print('  in Z_6[x]: (2x)(3x) =', pmul([0, 2], [0, 3], 6), '(degree 1 times degree 1 gives the zero polynomial)')

print('\n== 2x2 matrices: rotation A (90 degrees) and reflection B (in the x-axis)')
A = ((0, -1), (1, 0))
B = ((1, 0), (0, -1))
print('  AB =', mat_mul(A, B), ' (A after B: reflect, then rotate)')
print('  BA =', mat_mul(B, A), ' (B after A: rotate, then reflect)')
print('  AB == BA:', mat_mul(A, B) == mat_mul(B, A))
P = (1, 0)
for name, M in (('AB', mat_mul(A, B)), ('BA', mat_mul(B, A))):
    print(f'  {name} applied to (1, 0):', tuple(M[i][0] * P[0] + M[i][1] * P[1] for i in range(2)),
          '; to (0, 1):', tuple(M[i][1] for i in range(2)))
print('  A^4 = I:', mat_mul(mat_mul(A, A), mat_mul(A, A)) == ((1, 0), (0, 1)), '; A^2 =', mat_mul(A, A))
print('  matrix associativity spot check over integer matrices with entries in -2..2:',
      all(mat_mul(mat_mul(X, Y), Z) == mat_mul(X, mat_mul(Y, Z))
          for X in [((a, b), (c, d)) for a, b, c, d in product(range(-2, 3), repeat=4)][::37]
          for Y in [((a, b), (c, d)) for a, b, c, d in product(range(-2, 3), repeat=4)][::41]
          for Z in [((a, b), (c, d)) for a, b, c, d in product(range(-2, 3), repeat=4)][::43]))

print('\n== Functions R -> R with pointwise operations: f(x) = x^2, g(x) = x + 1')
f = lambda x: x * x
g = lambda x: x + 1
for x in (-1, 0, 2):
    print(f'  x={x}: (f+g)(x) = {f(x) + g(x)}, (fg)(x) = {f(x) * g(x)}, f(g(x)) = {f(g(x))}')

print('\n== Cross product on R^3 is not associative')
def cross(u, v):
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
e1, e2, e3 = (1, 0, 0), (0, 1, 0), (0, 0, 1)
print('  (e1 x e1) x e2 =', cross(cross(e1, e1), e2))
print('  e1 x (e1 x e2) =', cross(e1, cross(e1, e2)), '; e1 x e2 =', cross(e1, e2))
print('  e1 x e2 vs e2 x e1:', cross(e1, e2), cross(e2, e1))

print('\n== Subsets of S = {1, 2, 3} with union as addition and intersection as multiplication')
from itertools import combinations
S = (1, 2, 3)
subsets = [frozenset(c) for k in range(4) for c in combinations(S, k)]
E = frozenset()
U = lambda X, Y: X | Y
N = lambda X, Y: X & Y
print('  number of subsets:', len(subsets))
print('  union: closed, associative, commutative, zero = empty set:',
      all(U(X, Y) in subsets and U(U(X, Y), Z) == U(X, U(Y, Z)) and U(X, Y) == U(Y, X)
          for X, Y, Z in product(subsets, repeat=3)) and all(U(X, E) == X for X in subsets))
print('  intersection: closed, associative:',
      all(N(X, Y) in subsets and N(N(X, Y), Z) == N(X, N(Y, Z)) for X, Y, Z in product(subsets, repeat=3)))
print('  both distributive laws:',
      all(N(X, U(Y, Z)) == U(N(X, Y), N(X, Z)) and N(U(X, Y), Z) == U(N(X, Z), N(Y, Z))
          for X, Y, Z in product(subsets, repeat=3)))
print('  subsets with an additive inverse (X u Y = empty for some Y):',
      [sorted(X) for X in subsets if any(U(X, Y) == E for Y in subsets)])
print('  {1} u Y for every Y contains 1:', all(1 in U(frozenset({1}), Y) for Y in subsets))

print('\n== Rationals: (2/3)(9/4) and 2/3 + 9/4')
print(' ', Fraction(2, 3) * Fraction(9, 4), Fraction(2, 3) + Fraction(9, 4))

print('\n== 2x2 matrices with even entries: no identity, not commutative')
P = ((0, 2), (0, 0))
Q = ((0, 0), (2, 0))
print('  PQ =', mat_mul(P, Q), ' QP =', mat_mul(Q, P))
print('  an identity E would satisfy E(2I) = 2E = 2I, so E = I, whose entries are odd')

print('\n== Composition does not distribute over addition: f(x) = x^2, g(x) = h(x) = x')
for x in (1, 3):
    print(f'  x={x}: f(g(x) + h(x)) = {(x + x) ** 2}, f(g(x)) + f(h(x)) = {x * x + x * x}')

# Added in the pedagogical pass (November 2026): numbers for the check-your-understanding questions.
print('\n== Check: the rotation A commutes with A^2 = -I')
A = ((0, -1), (1, 0))
A2 = mat_mul(A, A)
print('  A^2 =', A2, ' A A^2 =', mat_mul(A, A2), ' A^2 A =', mat_mul(A2, A), ' equal:', mat_mul(A, A2) == mat_mul(A2, A))

print('\n== Check: matrices with determinant 1 are not closed under addition')
det = lambda M: M[0][0] * M[1][1] - M[0][1] * M[1][0]
I2 = ((1, 0), (0, 1))
print('  det I =', det(I2), ' det(I + I) =', det(mat_add(I2, I2)), ' det(zero matrix) =', det(((0, 0), (0, 0))))
X, Y = ((2, 1), (1, 1)), ((1, 3), (0, 1))
print('  closed under products (spot): det X, det Y, det XY =', det(X), det(Y), det(mat_mul(X, Y)))
