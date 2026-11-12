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
