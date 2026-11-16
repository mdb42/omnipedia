"""Every computed example in the Library article "Divisibility and the Euclidean Algorithm"
(app/content/library/divisibility-and-the-euclidean-algorithm.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/divisibility-and-the-euclidean-algorithm.py
"""
import math


def divisors(n):
    n = abs(n)
    return [d for d in range(1, n + 1) if n % d == 0]


def euclid_steps(a, b):
    """The divisions a = b*q + r performed by the Euclidean algorithm (a, b > 0)."""
    steps = []
    while b:
        q, r = divmod(a, b)
        steps.append((a, b, q, r))
        a, b = b, r
    return steps


def extended(a, b):
    """Rows (r_i, s_i, t_i, q_i) with r_i = a*s_i + b*t_i; the last nonzero r_i is the gcd."""
    rows = [(a, 1, 0, None), (b, 0, 1, None)]
    while rows[-1][0] != 0:
        (r0, s0, t0, _), (r1, s1, t1, _) = rows[-2], rows[-1]
        q = r0 // r1
        rows[-1] = (r1, s1, t1, q)
        rows.append((r0 - q * r1, s0 - q * s1, t0 - q * t1, None))
    for r, s, t, _ in rows:
        assert r == a * s + b * t
    return rows


A, B = 1729, 1001
print('== Divisors')
print('divisors of', A, divisors(A))
print('divisors of', B, divisors(B))
common = sorted(set(divisors(A)) & set(divisors(B)))
print('positive common divisors', common, '; gcd', max(common), '; math.gcd', math.gcd(A, B))

print('\n== Euclidean algorithm on', A, B)
for a, b, q, r in euclid_steps(A, B):
    print(f'{a} = {b}*{q} + {r}')
print('divisions:', len(euclid_steps(A, B)))
print('chain of gcds:', [(a, b) for a, b, _, _ in euclid_steps(A, B)] + [(91, 0)])

print('\n== Lemma (a,b) = (b,r): common divisors of each pair along the way')
for a, b, q, r in euclid_steps(A, B):
    cd = sorted(set(divisors(a)) & set(divisors(b)))
    print((a, b), cd)

print('\n== Squares in the rectangle tiling (side, how many)')
print([(b, q) for a, b, q, r in euclid_steps(A, B)])

print('\n== Extended Euclidean algorithm table')
rows = extended(A, B)
print(f'{"i":>2} {"r_i":>5} {"s_i":>4} {"t_i":>4} {"q_i":>4}')
for i, (r, s, t, q) in enumerate(rows):
    print(f'{i:>2} {r:>5} {s:>4} {t:>4} {"" if q is None else q:>4}')
g, s, t = rows[-2][0], rows[-2][1], rows[-2][2]
print(f'gcd = {g} = {A}*({s}) + {B}*({t})  check:', A * s + B * t)
print('last row (remainder 0):', rows[-1], ' -> 0 =', A, '*', rows[-1][1], '+', B, '*', rows[-1][2])
print('A/g =', A // g, ' B/g =', B // g)

print('\n== Back-substitution (same coefficients)')
# 91 = 273 - 182*1 ; 182 = 728 - 273*2 ; 273 = 1001 - 728*1 ; 728 = 1729 - 1001*1
print('91 = 273 - 182 =', 273 - 182)
print('   = 273 - (728 - 2*273) = 3*273 - 728 =', 3 * 273 - 728)
print('   = 3*(1001 - 728) - 728 = 3*1001 - 4*728 =', 3 * 1001 - 4 * 728)
print('   = 3*1001 - 4*(1729 - 1001) = 7*1001 - 4*1729 =', 7 * 1001 - 4 * 1729)

print('\n== Other Bezout pairs: (s + 11k, t - 19k)')
for k in (-1, 0, 1, 2):
    u, v = s + 11 * k, t - 19 * k
    print(k, (u, v), A * u + B * v)

print('\n== Combinations of 1729 and 1001 are exactly the multiples of 91 (small window)')
combos = sorted({A * u + B * v for u in range(-40, 41) for v in range(-60, 61)})
small = [c for c in combos if 0 < c <= 1000]
print('positive combinations up to 1000 found:', small)
print('all multiples of 91 up to 1000:', list(range(91, 1001, 91)))

print('\n== Linear equation 1729x + 1001y = 455')
c = 455
print('455 / 91 =', c / g)
x0, y0 = s * (c // g), t * (c // g)
print('particular solution', (x0, y0), A * x0 + B * y0)
for k in (-1, 1, 2):
    print('k =', k, (x0 + 11 * k, y0 - 19 * k), A * (x0 + 11 * k) + B * (y0 - 19 * k))
# brute force: all solutions with |x| <= 100 have x = x0 mod 11
sols = [(x, (c - A * x) // B) for x in range(-100, 101) if (c - A * x) % B == 0]
print('solutions with |x|<=100:', sols)
print('smallest nonnegative x:', min(x for x, _ in sols if x >= 0))
print('1729x + 1001y = 100 solvable?', 100 % g == 0)

print('\n== Coprime cancellation example: 19 | 11*c forces 19 | c')
print('gcd(19, 11) =', math.gcd(19, 11), '; extended:', extended(19, 11)[-2])

print('\n== Worst case: consecutive Fibonacci numbers')
F = [0, 1, 1]
while len(F) < 30:
    F.append(F[-1] + F[-2])
for n in range(1, 11):
    a, b = F[n + 2], F[n + 1]
    st = euclid_steps(a, b)
    print(f'n={n}: ({a}, {b}) takes {len(st)} divisions, quotients {[q for *_, q, r in st]}')


def nsteps(a, b):
    return len(euclid_steps(a, b))


# smallest b (and a) needing n divisions, by brute force
LIM = 700
best = {}
for b in range(1, LIM):
    for a in range(b + 1, 2 * b + 1):          # a mod b takes every value, so this covers all a
        n = nsteps(a, b)
        if n not in best or (b, a) < best[n]:
            best[n] = (b, a)
print('smallest (b, a) needing n divisions, b <', LIM, ':', {n: best[n] for n in sorted(best)})

print('\n== Lame bound: max divisions for b with h digits vs 5h')
maxsteps = {}
for b in range(1, 1000):
    h = len(str(b))
    m = max(nsteps(a, b) for a in range(b + 1, 2 * b + 1))
    maxsteps[h] = max(maxsteps.get(h, 0), m)
print({h: (maxsteps[h], 5 * h) for h in maxsteps})
print('13, 8:', euclid_steps(13, 8))
phi = (1 + 5 ** 0.5) / 2
print('log10(phi) =', math.log10(phi), '; 1/log10(phi) =', 1 / math.log10(phi))
print('F_{n+1} >= phi^(n-1) for n=1..28:', all(F[n + 1] >= phi ** (n - 1) - 1e-9 for n in range(1, 28)))
print('1729,1001: divisions', nsteps(A, B), '; 5 * digits(1001) =', 5 * len(str(B)))

print('\n== Repeated subtraction vs division for (10**6 + 1, 2)')
print('quotient (subtractions needed in one step):', (10**6 + 1) // 2)

print('\n== The extended_gcd function shown in the article')


def extended_gcd(a, b):
    """Return (d, s, t) with d = gcd(a, b) = a*s + b*t, for a, b >= 0 not both 0."""
    r0, s0, t0 = a, 1, 0
    r1, s1, t1 = b, 0, 1
    while r1 != 0:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        s0, s1 = s1, s0 - q * s1
        t0, t1 = t1, t0 - q * t1
    return r0, s0, t0


print('extended_gcd(1729, 1001) =', extended_gcd(1729, 1001))
ok = all((lambda d, s, t: d == math.gcd(a, b) and a * s + b * t == d)(*extended_gcd(a, b))
         for a in range(0, 200) for b in range(0, 200) if a or b)
print('agrees with math.gcd and Bezout for all 0 <= a, b < 200:', ok)
print('Fibonacci pairs for h = 1, 2, 3:', [(F[k + 1], F[k], nsteps(F[k + 1], F[k])) for k in (6, 11, 16)])
print('bound n < 1 + h/log10(phi) for h=1..4:', [round(1 + h / math.log10(phi), 2) for h in range(1, 5)])

print('\n== Check-your-understanding numbers (pedagogical pass, Nov 2026)')
print('1729 + 1001 =', A + B, '; mod 7:', (A + B) % 7, '; mod 10:', (A + B) % 10,
      '; 1729 mod 10:', A % 10, '; 1001 mod 10:', B % 10)
print('1729 = 1001*2 + (', A - 2 * B, '); gcd(1001, 273) =', math.gcd(B, 273))
print('Euclid on (1001, 1729):', euclid_steps(B, A), 'divisions:', nsteps(B, A))
print('637 % 91 =', 637 % 91, '(637 = 91 *', 637 // 91, '); 600 % 91 =', 600 % 91)
print('gcd(19, 1001) =', math.gcd(19, B), '; gcd(91, 1729) =', math.gcd(91, A), '; 1729 % 91 =', A % 91)
ys = [(x0 + 11 * k, y0 - 19 * k) for k in range(-5, 6)]
print('solutions of 1729x + 1001y = 455 with y > 0, smallest y:', min((p for p in ys if p[1] > 0), key=lambda p: p[1]))
print('(21, 13):', euclid_steps(21, 13), 'divisions:', nsteps(21, 13))

print('\n== Worked problems (reference pass, Nov 2026)')
import math as _math
assert all(((s + d) % l == 0) == (d % l == 0) for l in range(1, 30) for s in range(-3 * l, 3 * l + 1, l) for d in range(-40, 41))
print('l | s implies (l | s + d iff l | d), checked for l < 30: True')
print('6 | 4*9:', 36 % 6 == 0, '; 6 | 4:', 4 % 6 == 0, '; 6 | 9:', 9 % 6 == 0, '; gcds:', _math.gcd(6, 4), _math.gcd(6, 9))
print('4 | 12 and 6 | 12:', 12 % 4 == 0 and 12 % 6 == 0, '; 24 | 12:', 12 % 24 == 0, '; gcd(4, 6) =', _math.gcd(4, 6))
assert all(c % (a * b) == 0 for a in range(1, 40) for b in range(1, 40) if _math.gcd(a, b) == 1
           for c in range(0, 2000, a) if c % b == 0)
print('a | c, b | c, gcd(a, b) = 1 imply ab | c, checked for a, b < 40 and c < 2000: True; 1001 = 77 *', 1001 // 77)
rows = [(657, 1, 0), (306, 0, 1)]
quotients = []
while rows[-1][0]:
    q = rows[-2][0] // rows[-1][0]
    quotients.append(q)
    rows.append(tuple(x - q * y for x, y in zip(rows[-2], rows[-1])))
print('extended Euclid on 657, 306: rows', rows, 'quotients', quotients)
assert rows[-2] == (9, 7, -15) and 657 * 7 - 306 * 15 == 9 == _math.gcd(657, 306) and rows[-1] == (0, -34, 73)
assert all((7 ** n - 1) % 6 == 0 for n in range(1, 200))
print('6 | 7^n - 1 for n = 1..199: True; 7^2 - 1 = 6 *', 48 // 6, '; 7^3 - 1 = 6 *', 342 // 6)
a, b, quotients = 21, 13, []
while b:
    quotients.append(a // b)
    a, b = b, a % b
print('(21, 13):', len(quotients), 'divisions, quotients', quotients)
