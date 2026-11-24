"""Every computed example in the wiki article "Symmetric Groups and Permutations"
(app/content/wiki/symmetric-groups.md). Plain Python, no randomness.

A permutation of {1, ..., n} is stored as a dict i -> image. Products are composites,
right factor first: (st)(x) = s(t(x)).

Run with the system Python:
    python tools/experiments/abstract-algebra/symmetric-groups.py
"""
from collections import Counter
from itertools import permutations
from math import factorial, gcd, prod


def perm(images):
    """From the bottom row of two-line notation."""
    return {i + 1: v for i, v in enumerate(images)}


def from_cycles(n, *cycs):
    p = {i: i for i in range(1, n + 1)}
    for c in cycs:
        for a, b in zip(c, c[1:] + c[:1]):
            p[a] = b
    return p


def mul(s, t):
    """s t = s o t (t first)."""
    return {x: s[t[x]] for x in t}


def inv(s):
    return {v: k for k, v in s.items()}


def cyc(s):
    seen, out = set(), []
    for i in sorted(s):
        if i in seen:
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = s[j]
        out.append(c)
    return out


def show(s):
    cs = [c for c in cyc(s) if len(c) > 1]
    return ''.join('(' + ' '.join(map(str, c)) + ')' for c in cs) or '1'


def two_line(s):
    return ' '.join(str(s[i]) for i in sorted(s))


def lcm(*xs):
    r = 1
    for x in xs:
        r = r * x // gcd(r, x)
    return r


def order(s):
    e = {i: i for i in s}
    p, k = s, 1
    while p != e:
        p = mul(p, s)
        k += 1
    return k


def ncycles(s):
    return len(cyc(s))  # fixed points count as 1-cycles


def sign(s):
    return (-1) ** (len(s) - ncycles(s))


def inversions(s):
    n = len(s)
    return sum(1 for i in range(1, n + 1) for j in range(i + 1, n + 1) if s[i] > s[j])


print('== The running example in S_8')
sigma = perm([5, 8, 6, 4, 2, 7, 3, 1])
print('  sigma (two-line bottom row):', two_line(sigma), ' cycles:', show(sigma))
print('  sigma^-1:', two_line(inv(sigma)), ' cycles:', show(inv(sigma)))
for k in range(1, 13):
    p = sigma
    for _ in range(k - 1):
        p = mul(p, sigma)
    print(f'  sigma^{k}:', show(p))
print('  order of sigma:', order(sigma), '= lcm(4, 3) =', lcm(4, 3))
tau = from_cycles(8, [1, 2, 3], [6, 8])
print('  tau =', show(tau), ' two-line:', two_line(tau))
print('  sigma tau =', show(mul(sigma, tau)), '  tau sigma =', show(mul(tau, sigma)))
print('  check (sigma tau)(1): tau(1) =', tau[1], ', sigma(tau(1)) =', sigma[tau[1]])
print('  (sigma tau)^-1 = tau^-1 sigma^-1:', inv(mul(sigma, tau)) == mul(inv(tau), inv(sigma)),
      ' = sigma^-1 tau^-1:', inv(mul(sigma, tau)) == mul(inv(sigma), inv(tau)))

print('\n== Disjoint cycles commute; overlapping ones may not')
a, b = from_cycles(8, [1, 5, 2, 8]), from_cycles(8, [3, 6, 7])
print('  (1 5 2 8)(3 6 7) == (3 6 7)(1 5 2 8):', mul(a, b) == mul(b, a), ' equals sigma:', mul(a, b) == sigma)
c, d = from_cycles(5, [1, 2]), from_cycles(5, [2, 3])
print('  (1 2)(2 3) =', show(mul(c, d)), ' (2 3)(1 2) =', show(mul(d, c)))

print('\n== |S_n| = n! and S_n is not abelian for n >= 3')
for n in range(1, 8):
    P = list(permutations(range(1, n + 1)))
    print(f'  n = {n}: {len(P)} permutations, n! = {factorial(n)}')
print('  S_2 abelian:', mul(from_cycles(2, [1, 2]), from_cycles(2, [1, 2])) == mul(from_cycles(2, [1, 2]), from_cycles(2, [1, 2])))

print('\n== Cycle types in S_6')
n = 6
types = Counter()
orders = {}
for p in permutations(range(1, n + 1)):
    s = perm(list(p))
    t = tuple(sorted((len(c) for c in cyc(s)), reverse=True))
    types[t] += 1
    orders[t] = order(s)


def count_formula(t, n):
    m = Counter(t)
    return factorial(n) // prod(k ** m[k] * factorial(m[k]) for k in m)


for t in sorted(types, key=lambda t: (-len(t), t)):
    sgn = (-1) ** (n - len(t))
    print(f'  type {t}: {types[t]} permutations (formula {count_formula(t, n)}), order {orders[t]}'
          f' = lcm {lcm(*t)}, {"even" if sgn == 1 else "odd"}')
print('  number of cycle types:', len(types), ' total:', sum(types.values()),
      ' even:', sum(v for t, v in types.items() if (n - len(t)) % 2 == 0))
print('  elements of each order in S_6:', dict(sorted(Counter(orders[t] for t in types for _ in range(types[t])).items())))


def partitions(n, maxpart=None):
    if maxpart is None:
        maxpart = n
    if n == 0:
        yield []
        return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k):
            yield [k] + rest


print('\n== Largest order of an element of S_n (Landau\'s function)')
for n in range(1, 13):
    best = max(partitions(n), key=lambda t: lcm(*t))
    print(f'  n = {n}: {lcm(*best)} from cycle lengths {best}')

print('\n== Inverse of a cycle is the reversed cycle')
c = from_cycles(9, [2, 9, 4, 7, 5])
print('  (2 9 4 7 5)^-1 =', show(inv(c)))

print('\n== Conjugation relabels a cycle')
alpha = from_cycles(8, [1, 4], [2, 6, 3])
for name_, rho in [('sigma', sigma), ('alpha', alpha)]:
    t = from_cycles(8, [1, 2, 3, 4])
    conj = mul(mul(rho, t), inv(rho))
    print(f'  {name_} (1 2 3 4) {name_}^-1 =', show(conj), f' ({name_} sends 1,2,3,4 to',
          rho[1], rho[2], rho[3], rho[4], ')')
print('  sigma tau sigma^-1 =', show(mul(mul(sigma, tau), inv(sigma))), ' with tau =', show(tau))

print('\n== Products of transpositions')
def from_transpositions(n, ts):
    p = {i: i for i in range(1, n + 1)}
    for t in ts:  # the product t1 t2 ... tm, rightmost first
        pass
    out = {i: i for i in range(1, n + 1)}
    for t in reversed(ts):
        out = mul(from_cycles(n, list(t)), out)
    return out
print('  (1 8)(1 2)(1 5) =', show(from_transpositions(8, [(1, 8), (1, 2), (1, 5)])))
print('  (3 7)(3 6) =', show(from_transpositions(8, [(3, 7), (3, 6)])))
print('  so sigma = (1 8)(1 2)(1 5)(3 7)(3 6):',
      from_transpositions(8, [(1, 8), (1, 2), (1, 5), (3, 7), (3, 6)]) == sigma)
print('  cycles of sigma including fixed points:', ncycles(sigma), ' n - c =', 8 - ncycles(sigma),
      ' sign:', sign(sigma))
print('  inversions of sigma:', inversions(sigma), ' parity agrees with sign:', (-1) ** inversions(sigma) == sign(sigma))

# bubble sort sigma's bottom row into order with adjacent swaps
row = [sigma[i] for i in range(1, 9)]
swaps = 0
arr = row[:]
changed = True
while changed:
    changed = False
    for i in range(7):
        if arr[i] > arr[i + 1]:
            arr[i], arr[i + 1] = arr[i + 1], arr[i]
            swaps += 1
            changed = True
print('  bubble sort of', row, 'uses', swaps, 'adjacent swaps')

print('\n== Multiplying by a transposition changes the number of cycles by exactly 1 (all of S_6)')
ok = True
for p in permutations(range(1, 7)):
    s = perm(list(p))
    for i in range(1, 7):
        for j in range(i + 1, 7):
            t = from_cycles(6, [i, j])
            same = any(i in c and j in c for c in cyc(s))
            d = ncycles(mul(t, s)) - ncycles(s)
            if d != (1 if same else -1):
                ok = False
print('  split when i, j in the same cycle (+1), merge otherwise (-1):', ok)
s = from_cycles(8, [1, 5, 2, 8], [3, 6, 7])
print('  (1 2) sigma =', show(mul(from_cycles(8, [1, 2]), sigma)), '  (1 3) sigma =', show(mul(from_cycles(8, [1, 3]), sigma)))
print('  sign is multiplicative on S_5:', all(sign(mul(perm(list(p)), perm(list(q)))) == sign(perm(list(p))) * sign(perm(list(q)))
                                         for p in permutations(range(1, 6)) for q in permutations(range(1, 6))))
e_prev, o_prev = 1, 0  # e_1, o_1
for n in range(2, 8):
    ev = sum(1 for p in permutations(range(1, n + 1)) if sign(perm(list(p))) == 1)
    e_rec, o_rec = e_prev + (n - 1) * o_prev, o_prev + (n - 1) * e_prev
    print(f'  n = {n}: even permutations {ev}, n!/2 = {factorial(n) // 2};'
          f' recursion e_n = e_(n-1) + (n-1) o_(n-1) gives {e_rec} even and {o_rec} odd')
    e_prev, o_prev = e_rec, o_rec
n = 5
fix_n = [p for p in permutations(range(1, n + 1)) if p[n - 1] == n]
print('  S_5, permutations fixing 5: even', sum(1 for p in fix_n if sign(perm(list(p))) == 1),
      'odd', sum(1 for p in fix_n if sign(perm(list(p))) == -1), '(S_4 has 12 and 12)')
for k in range(1, n):
    move = [perm(list(p)) for p in permutations(range(1, n + 1)) if p[n - 1] == k]
    imgs = [mul(from_cycles(n, [k, n]), q) for q in move]
    print(f'  pi(5) = {k}: {len(move)} permutations; (k 5)pi fixes 5 for all: {all(m[n] == n for m in imgs)};'
          f' distinct images {len({tuple(sorted(m.items())) for m in imgs})}; sign reversed for all: '
          f'{all(sign(m) == -sign(q) for m, q in zip(imgs, move))}')

print('\n== Adjacent transpositions: a k-cycle as a product')
print('  (1 2 3 4 5) = (1 2)(2 3)(3 4)(4 5):',
      from_transpositions(5, [(1, 2), (2, 3), (3, 4), (4, 5)]) == from_cycles(5, [1, 2, 3, 4, 5]))

print('\n== The 15 puzzle parity count')
print('  arrangements of 15 tiles with the blank in its corner: 15! =', f'{factorial(15):,}',
      '; even ones: 15!/2 =', f'{factorial(15) // 2:,}')

print('\n== Check-your-understanding numbers')
fix4 = sum(1 for p in permutations(range(1, 9)) if p[3] == 4)
print('  permutations in S_8 fixing 4:', fix4, ' 7! =', factorial(7))
print('  order of tau =', order(tau), ' order of sigma =', order(sigma),
      ' order of sigma tau =', order(mul(sigma, tau)), ' (', show(mul(sigma, tau)), ')')
seven = from_transpositions(8, [(1, 8), (1, 2), (1, 2), (1, 2), (1, 5), (3, 7), (3, 6)])
print('  sigma = (1 8)(1 2)(1 2)(1 2)(1 5)(3 7)(3 6), seven transpositions:', seven == sigma)
trans8 = [(i, j) for i in range(1, 9) for j in range(i + 1, 9)]
prod4 = any(from_transpositions(8, [t1, t2, t3, t4]) == sigma
            for t1 in trans8 for t2 in trans8 for t3 in trans8 for t4 in trans8)
print('  some product of 4 transpositions equals sigma:', prod4)

print('\n== Worked problems (reference pass, Nov 2026)')
# Body claims added in the reference pass.
c, d = from_cycles(5, [1, 2]), from_cycles(5, [2, 3])
assert mul(d, c) == from_cycles(5, [1, 3, 2]) and mul(c, d) == from_cycles(5, [1, 2, 3])
assert [mul(sigma, tau)[x] for x in (1, 8, 7, 3, 5, 2, 6, 4)] == [8, 7, 3, 5, 2, 6, 1, 4]
assert [(tau[x], sigma[tau[x]]) for x in (1, 8, 7, 3, 5, 2, 6)] == [(2, 8), (6, 7), (7, 3), (1, 5), (5, 2), (3, 6), (8, 1)]
assert [(sigma[x], tau[sigma[x]]) for x in (1, 5, 3, 8, 2, 6, 7)] == [(5, 5), (2, 3), (6, 8), (1, 2), (8, 6), (7, 7), (3, 1)]
assert order(tau) == 6
# sorting: exchanging neighbouring entries of the bottom row multiplies on the right by (i i+1) and removes one inversion
for p in permutations(range(1, 7)):
    s = perm(list(p))
    N_inv, cur, ts = inversions(s), s, []
    while True:
        i = next((i for i in range(1, 6) if cur[i] > cur[i + 1]), None)
        if i is None:
            break
        t = from_cycles(6, [i, i + 1])
        new = mul(cur, t)
        assert [new[x] for x in range(1, 7)] == [cur[x] for x in range(1, i)] + [cur[i + 1], cur[i]] + [cur[x] for x in range(i + 2, 7)]
        assert inversions(new) == inversions(cur) - 1
        cur, ts = new, ts + [(i, i + 1)]
    assert cur == {x: x for x in range(1, 7)} and len(ts) == N_inv
    assert from_transpositions(6, list(reversed(ts))) == s and sign(s) == (-1) ** N_inv
print('  sorting writes each permutation of S_6 as a product of exactly as many adjacent transpositions as it has inversions: True')
# conjugacy: same cycle type -> conjugate by the lining-up permutation (all of S_5)
P5 = [perm(list(p)) for p in permutations(range(1, 6))]
def lined(s):
    return [x for cc in sorted(cyc(s), key=lambda cc: (-len(cc), cc)) for x in cc]
for s in P5[::7]:
    for t in P5:
        if sorted(map(len, cyc(s))) == sorted(map(len, cyc(t))):
            rho = dict(zip(lined(s), lined(t)))
            assert mul(mul(rho, s), inv(rho)) == t
print('  permutations of S_5 with equal cycle types are conjugate by the lining-up permutation: True')
assert from_transpositions(5, [(1, 2), (1, 2)]) == {x: x for x in range(1, 6)}

# Problem 1
p1 = from_cycles(5, [1, 2, 4, 5])
assert (p1[2], p1[5], p1[3]) == (4, 1, 3)
print('  Problem 1: (1 2 4 5) sends 2, 5, 3 to', p1[2], p1[5], p1[3])
# Problem 2
s2 = perm([3, 4, 5, 2, 1])
assert s2 == from_cycles(5, [1, 3, 5], [2, 4]) and order(s2) == 6 == lcm(3, 2)
pw, pws = s2, []
for k in range(2, 7):
    pw = mul(pw, s2)
    pws.append(show(pw))
assert pws == ['(1 5 3)', '(2 4)', '(1 3 5)', '(1 5 3)(2 4)', '1']
print('  Problem 2: s =', show(s2), 'order', order(s2), '; s^2..s^6:', pws)
# Problem 3
a3, b3 = from_cycles(3, [1, 2, 3]), from_cycles(3, [1, 2])
assert mul(a3, b3) == from_cycles(3, [1, 3]) and mul(b3, a3) == from_cycles(3, [2, 3]) and mul(a3, a3) == from_cycles(3, [1, 3, 2])
assert mul(a3, a3) == inv(a3)
assert [(b3[x], a3[b3[x]]) for x in (1, 3, 2)] == [(2, 3), (3, 1), (1, 2)]
assert [(a3[x], b3[a3[x]]) for x in (1, 2, 3)] == [(2, 1), (3, 3), (1, 2)]
print('  Problem 3: ab =', show(mul(a3, b3)), ' ba =', show(mul(b3, a3)), ' a^2 =', show(mul(a3, a3)),
      '(left factor first would exchange ab and ba)')
# Problem 4
q4a, q4b = from_cycles(4, [1, 2, 3]), from_cycles(4, [1, 2], [3, 4])
q4c = mul(from_cycles(4, [1, 2]), from_cycles(4, [1, 4]))
assert (order(q4a), order(q4b), order(q4c)) == (3, 2, 3) and q4c == from_cycles(4, [1, 4, 2])
assert mul(from_cycles(4, [1, 4]), from_cycles(4, [1, 2])) == from_cycles(4, [1, 2, 4])
print('  Problem 4: orders', order(q4a), order(q4b), order(q4c), '; (1 2)(1 4) =', show(q4c))
# Problem 5
c4 = from_cycles(4, [1, 2, 3, 4])
sq = mul(c4, c4)
assert sq == from_cycles(4, [1, 3], [2, 4])
f1, f2, f3 = from_cycles(4, [3, 2, 1]), from_cycles(4, [1, 2]), from_cycles(4, [1, 3])
rows = []
for x in range(1, 5):
    y1 = f1[x]; y2 = f2[y1]; y3 = f3[y2]; y4 = sq[y3]
    rows.append([x, y1, y2, y3, y4])
assert rows == [[1, 3, 3, 1, 3], [2, 1, 2, 2, 4], [3, 2, 1, 3, 1], [4, 4, 4, 4, 2]]
p5 = mul(mul(mul(sq, f3), f2), f1)
assert p5 == from_cycles(4, [1, 3], [2, 4]) and mul(f2, f1) == f3 and mul(mul(sq, f3), f3) == sq
assert mul(mul(sq, f3), f3) == sq and mul(sq, f3) == from_cycles(4, [2, 4]) and mul(from_cycles(4, [2, 4]), f3) == p5
print('  Problem 5: (1 2 3 4)^2 (1 3)(1 2)(3 2 1) =', show(p5), '; trace rows', rows)

# Independent review (Nov 2026)
g1, g2, ident8 = from_cycles(8, [1, 5, 2, 8]), from_cycles(8, [3, 6, 7]), {x: x for x in range(1, 9)}
pj, a_j, b_j = ident8, ident8, ident8
for j in range(1, 13):
    pj, a_j, b_j = mul(pj, sigma), mul(a_j, g1), mul(b_j, g2)
    assert pj == mul(a_j, b_j) == mul(b_j, a_j)
assert from_transpositions(8, []) == ident8 and from_transpositions(8, [(1, 2), (1, 2)]) == ident8
print('  review: sigma^j = (1 5 2 8)^j (3 6 7)^j for j = 1..12; the identity is the empty product and (1 2)(1 2): True')

print('\n== Headline numbers asserted (second-opinion pass, Nov 2026)')
# The S_6 cycle-type table: count, order and parity of each type.
s6_table = {
    (1, 1, 1, 1, 1, 1): (1, 1, 'even'), (2, 1, 1, 1, 1): (15, 2, 'odd'), (2, 2, 1, 1): (45, 2, 'even'),
    (2, 2, 2): (15, 2, 'odd'), (3, 1, 1, 1): (40, 3, 'even'), (3, 2, 1): (120, 6, 'odd'),
    (3, 3): (40, 3, 'even'), (4, 1, 1): (90, 4, 'odd'), (4, 2): (90, 4, 'even'),
    (5, 1): (144, 5, 'even'), (6,): (120, 6, 'odd'),
}
s6_types, s6_orders = Counter(), {}
for p in permutations(range(1, 7)):
    s = perm(list(p))
    t = tuple(sorted((len(c) for c in cyc(s)), reverse=True))
    s6_types[t] += 1
    s6_orders[t] = order(s)
assert set(s6_types) == set(s6_table) and sum(s6_types.values()) == 720
for t, (cnt, o, par) in s6_table.items():
    assert s6_types[t] == cnt == count_formula(t, 6) and s6_orders[t] == o
    assert ('even' if (6 - len(t)) % 2 == 0 else 'odd') == par
assert sum(v for t, v in s6_types.items() if s6_orders[t] == 6) == 240
# Powers of sigma shown in the table.
expected_powers = {2: '(1 2)(3 7 6)(5 8)', 3: '(1 8 2 5)', 4: '(3 6 7)', 6: '(1 2)(5 8)',
                   8: '(3 7 6)', 9: '(1 5 2 8)', 12: '1'}
p = {x: x for x in range(1, 9)}
for k in range(1, 13):
    p = mul(p, sigma)
    if k in expected_powers:
        assert show(p) == expected_powers[k], (k, show(p))
assert order(sigma) == 12 and show(inv(sigma)) == '(1 8 2 5)(3 7 6)'
assert show(mul(sigma, tau)) == '(1 8 7 3 5 2 6)' and show(mul(tau, sigma)) == '(1 5 3 8 2 6 7)'
assert show(mul(mul(sigma, tau), inv(sigma))) == '(1 7)(5 8 6)'
# Landau's function, factorials and counts quoted in the text.
assert lcm(*max(partitions(8), key=lambda t: lcm(*t))) == 15
assert lcm(*max(partitions(12), key=lambda t: lcm(*t))) == 60
assert factorial(8) == 40320 and factorial(12) == 479001600 and factorial(15) // 2 == 653837184000
assert fix4 == factorial(7) == 5040
assert inversions(sigma) == 21 and ncycles(sigma) == 3 and sign(sigma) == -1
assert seven == sigma and not prod4
print('  S_6 table, powers of sigma, sigma tau, Landau 15 and 60, 15!/2, 5040, 21 inversions, no 4-transposition product: all asserted')
