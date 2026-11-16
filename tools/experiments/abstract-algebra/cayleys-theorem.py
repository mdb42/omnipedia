"""Every computed example in the wiki article "Cayley's Theorem"
(app/content/wiki/cayleys-theorem.md). Plain Python, no randomness.

The left multiplication of g is lambda_g(x) = g x. Elements are numbered 1..n in a fixed list,
and lambda_g is recorded as a permutation of 1..n (tuple of images), so that products of the
lambda's are composites with the right factor first, as in the article on symmetric groups.

Run with the system Python:
    python tools/experiments/abstract-algebra/cayleys-theorem.py
"""
from math import factorial

from groupkit import U, D, Zn, S, dname, pmul, pcycles, psign, cycle_list, product_group


def regular(G, order=None):
    els = order or G.el
    lab = {g: i + 1 for i, g in enumerate(els)}
    lam = {g: tuple(lab[G.mul(g, x)] for x in els) for g in els}
    return lab, lam


def report(G, lab, lam):
    """Structural checks only; the article does not list the permutations lambda_g."""
    hom = all(lam[G.mul(a, b)] == pmul(lam[a], lam[b]) for a in G.el for b in G.el)
    inj = len(set(lam.values())) == len(G)
    struct = all(sorted(len(c) for c in cycle_list(lam[g])) == [G.order(g)] * (len(G) // G.order(g)) for g in G.el)
    parity = all(psign(lam[g]) == (-1) ** ((G.order(g) - 1) * (len(G) // G.order(g))) for g in G.el)
    nofix = all(all(lam[g][i] != i + 1 for i in range(len(G))) for g in G.el if g != G.e)
    print(f'  {G.name}: homomorphism {hom}, one-to-one {inj}, every lambda_g is |G|/|g| cycles of length |g|: {struct},'
          f' parity formula: {parity}, no fixed points except identity: {nofix}')


print('== U(9): the row of 2 as a permutation of the elements themselves')
U9 = U(9)
lab, lam = regular(U9)
print('  row of 2 in the Cayley table:', [2 * x % 9 for x in U9.el])
x, walk = 1, [1]
while True:
    x = 2 * x % 9
    if x == 1:
        break
    walk.append(x)
print('  following 1 under x -> 2x:', walk, '-> 1 (one cycle of length', len(walk), ')')
report(U9, lab, lam)
power, ok = tuple(range(1, 7)), True
for k in range(6):
    ok = ok and lam[U9.pow(2, k)] == power
    power = pmul(lam[2], power)
print('  lambda_(2^k) = lambda_2^k for k = 0..5:', ok)
print('  signs of lambda_g:', {g: psign(lam[g]) for g in U9.el}, ' orders:', {g: U9.order(g) for g in U9.el})

print('\n== Z_12: cycles of x -> g + x (the figure)')
Z12 = Zn(12)
lab, lam = regular(Z12)
for g in (2, 3, 4):
    cl = cycle_list(lam[g])
    print(f'  g = {g}: {len(cl)} cycles of lengths {sorted({len(c) for c in cl})}, |g| = {Z12.order(g)}')
print('  adding 4, cycles on the elements:', [[x, (x + 4) % 12, (x + 8) % 12] for x in range(4)])

print('\n== D_8 in S_16: cycle types of the sixteen lambda_g, predicted from orders')
D8 = D(8)
order = [(1, a) for a in range(8)] + [(-1, a) for a in range(8)]
lab, lam = regular(D8, order)
report(D8, lab, lam)
from collections import Counter
types = Counter(tuple(sorted((len(c) for c in cycle_list(lam[g])), reverse=True)) for g in D8.el)
for t, k in sorted(types.items()):
    print(f'  cycle type {t[0]}^{len(t)} (counting fixed points as 1-cycles): {k} elements')
print('  elements by order:', {m: sorted(dname(g) for g in D8.el if D8.order(g) == m) for m in (1, 2, 4, 8)})
same = sorted(len(c) for c in cycle_list(lam[(1, 4)])) == sorted(len(c) for c in cycle_list(lam[(-1, 0)]))
print('  lambda_{r^4} and lambda_s have the same cycle type:', same,
      ' r^4 central:', all(D8.mul((1, 4), g) == D8.mul(g, (1, 4)) for g in D8.el),
      ' s central:', all(D8.mul((-1, 0), g) == D8.mul(g, (-1, 0)) for g in D8.el))
print('  16! =', factorial(16), ' 8! =', factorial(8))

print('\n== Z_6 (and so U(9)) inside S_5')
g = (2, 1, 4, 5, 3)  # (1 2)(3 4 5)
S5 = S(5)
print('  (1 2)(3 4 5) =', pcycles(g), ' order', S5.order(g), ' cyclic subgroup size', len(S5.cyclic(g)))
S4 = S(4)
print('  element orders in S_4:', sorted(set(S4.order(p) for p in S4.el)), ' in S_5:', sorted(set(S5.order(p) for p in S5.el)))
iso = {U9.pow(2, k): S5.pow(g, k) for k in range(6)}
print('  2^k -> ((1 2)(3 4 5))^k is an isomorphism onto its image:',
      all(iso[U9.mul(a, b)] == pmul(iso[a], iso[b]) for a in U9.el for b in U9.el), len(set(iso.values())) == 6)

print('\n== Z_n: lambda_1 is a single n-cycle')
for n in (5, 8, 12, 36):
    Z = Zn(n)
    lab, lam = regular(Z)
    print(f'  Z_{n}: lambda_1 has {len(cycle_list(lam[1]))} cycle of length {len(cycle_list(lam[1])[0])}')

print('\n== Z_36: cycles and sign of lambda_9')
Z36 = Zn(36)
lab, lam = regular(Z36)
c9 = cycle_list(lam[9])
print('  lambda_9:', len(c9), 'cycles of lengths', sorted({len(c) for c in c9}), ' sign', psign(lam[9]),
      ' formula (-1)^((m-1)|G|/m) =', (-1) ** ((Z36.order(9) - 1) * (36 // Z36.order(9))))

print('\n== D_8 acting on the four long diagonals {j, j+4} of the octagon')
diag = {x: tuple((x[0] * j + x[1]) % 4 + 1 for j in range(4)) for x in D8.el}
print('  respects products:', all(diag[D8.mul(a, b)] == pmul(diag[a], diag[b]) for a in D8.el for b in D8.el),
      ' kernel:', [dname(x) for x in D8.el if diag[x] == (1, 2, 3, 4)], ' image size', len(set(diag.values())))

print('\n== Sizes')
print('  |S_6| =', factorial(6), ' |S_48| has', len(str(factorial(48))), 'digits:', f'{factorial(48):.3e}')
print('  48! / |cube group| =', factorial(48) // 43252003274489856000)

print('\n== Worked problems (reference pass, Nov 2026)')
from groupkit import from_cycles


def show_regular(G, els, names):
    """Left regular representation for the numbering els[0] = 1, els[1] = 2, ...: prints each
    lambda_g as a row of images and in cycle notation, and asserts it is a one-to-one homomorphism."""
    lab, lam = regular(G, els)
    for nm, g in zip(names, els):
        print(f'  phi({nm}): images of 1..{len(els)} = {lam[g]}   cycles {pcycles(lam[g])}')
    assert all(lam[G.mul(a, b)] == pmul(lam[a], lam[b]) for a in els for b in els)
    assert len(set(lam.values())) == len(els)
    assert all(sorted(len(c) for c in cycle_list(lam[g])) == [G.order(g)] * (len(els) // G.order(g)) for g in els)
    return lam


# body: no one-to-one homomorphism D_8 -> S_4, by orders
assert max(S(4).order(p) for p in S(4).el) == 4 and D8.order((1, 1)) == 8
# body: g -> rho_g (right multiplication) reverses products
assert any(D8.mul(D8.mul(x, h), g) != D8.mul(x, D8.mul(g, h)) for g in D8.el for h in D8.el for x in D8.el)

# Problem 1 (Assignment 14, problem 3): U(10), numbering 1 = 1, 2 = 3, 3 = 7, 4 = 9
U10 = U(10)
lam = show_regular(U10, [1, 3, 7, 9], ['1', '3', '7', '9'])
assert lam[3] == from_cycles(4, (1, 2, 4, 3)) and lam[9] == from_cycles(4, (1, 4), (2, 3))
assert lam[7] == from_cycles(4, (1, 3, 4, 2)) and lam[1] == (1, 2, 3, 4)
assert pmul(lam[3], lam[3]) == lam[9] and pmul(lam[3], lam[9]) == lam[7]
print('  rows of the table of U(10):', {g: [g * x % 10 for x in (1, 3, 7, 9)] for g in (1, 3, 7, 9)})

# Problem 2 (Assignment 14, problem 4): D_4, numbering 1, r, r^2, r^3, s, sr, sr^2, sr^3
D4 = D(4)
r4_, s4_ = (1, 1), (-1, 0)
assert D4.order(r4_) == 4 and D4.order(s4_) == 2 and D4.mul(r4_, s4_) == D4.mul(s4_, D4.pow(r4_, 3))
els = [D4.pow(r4_, k) for k in range(4)] + [D4.mul(s4_, D4.pow(r4_, k)) for k in range(4)]
assert len(set(els)) == 8
names = ['1', 'r', 'r^2', 'r^3', 's', 'sr', 'sr^2', 'sr^3']
lam = show_regular(D4, els, names)
L = dict(zip(names, (lam[g] for g in els)))
assert L['s'] == from_cycles(8, (1, 5), (2, 6), (3, 7), (4, 8))
assert L['r'] == from_cycles(8, (1, 2, 3, 4), (5, 8, 7, 6))
assert L['sr'] == from_cycles(8, (1, 6), (2, 7), (3, 8), (4, 5))
assert L['sr'] == pmul(L['s'], L['r']) and pmul(L['r'], L['s']) == L['sr^3']
assert L['r^2'] == from_cycles(8, (1, 3), (2, 4), (5, 7), (6, 8)) and L['r^3'] == from_cycles(8, (1, 4, 3, 2), (5, 6, 7, 8))
assert L['sr^2'] == from_cycles(8, (1, 7), (2, 8), (3, 5), (4, 6)) and L['sr^3'] == from_cycles(8, (1, 8), (2, 5), (3, 6), (4, 7))
# the rule used in the solution: r^j (s r^k) = s r^(k - j), (s r^j)(s r^k) = r^(k - j)
for j in range(4):
    for k in range(4):
        assert D4.mul(D4.pow(r4_, j), els[4 + k]) == els[4 + (k - j) % 4]
        assert D4.mul(els[4 + j], els[4 + k]) == els[(k - j) % 4]
        assert D4.mul(els[4 + j], els[k]) == els[4 + (j + k) % 4]
print('  both representations are one-to-one homomorphisms; phi(sr) = phi(s) phi(r): True')

# review: g -> rho_g fails in D_8, g -> rho_(g^-1) is a homomorphism (right factor first), and rho is one in abelian U(9)
rho = lambda G, g: {x: G.mul(x, g) for x in G.el}
comp = lambda f1, f2: {x: f1[f2[x]] for x in f2}
assert any(comp(rho(D8, g), rho(D8, h)) != rho(D8, D8.mul(g, h)) for g in D8.el for h in D8.el)
assert all(comp(rho(D8, D8.inv(g)), rho(D8, D8.inv(h))) == rho(D8, D8.inv(D8.mul(g, h))) for g in D8.el for h in D8.el)
assert all(comp(rho(U9, g), rho(U9, h)) == rho(U9, U9.mul(g, h)) for g in U9.el for h in U9.el)
# review: phi(3^k) = c^k for every integer k (both sides have period 4)
lamU = regular(U10, [1, 3, 7, 9])[1]
S4_ = S(4)
c_ = lamU[3]
assert S4_.order(c_) == 4 and U10.order(3) == 4
assert all(lamU[U10.pow(3, k)] == S4_.pow(c_, k) for k in range(-12, 13))
# review: the cycles of lambda_g are the sets <g>x
for g in D8.el:
    lab_, lam_ = regular(D8)
    els_ = D8.el
    cyc_sets = {frozenset(els_[i - 1] for i in c) for c in cycle_list(lam_[g])}
    assert cyc_sets == {frozenset(D8.mul(h, x) for h in D8.cyclic(g)) for x in els_}
print('  review checks: rho, phi(3^k) = c^k for k = -12..12, cycles of lambda_g are the sets <g>x: True')
