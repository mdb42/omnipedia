"""Every computed example in the wiki article "Units and Zero Divisors in the Integers Modulo n"
(app/content/wiki/units-and-zero-divisors-in-zn.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/units-and-zero-divisors-in-zn.py
"""
from math import gcd


def extended_gcd(a, b):
    """(d, s, t, rows) with d = gcd(a, b) = a*s + b*t, as in the Euclidean algorithm article.

    rows[i] = (r_i, s_i, t_i, q_i) with r_i = a*s_i + b*t_i and q_i = r_{i-1} // r_i
    (the quotient used to form row i + 1); q is None where no division is made."""
    r = [a, b]
    s = [1, 0]
    t = [0, 1]
    q = [None]
    while r[-1] != 0:
        qi = r[-2] // r[-1]
        q.append(qi)
        r.append(r[-2] - qi * r[-1])
        s.append(s[-2] - qi * s[-1])
        t.append(t[-2] - qi * t[-1])
    q.append(None)
    rows = list(zip(r, s, t, q))
    return r[-2], s[-2], t[-2], rows


def units(n):
    return [a for a in range(1, n) if any(a * x % n == 1 for x in range(n))] if n > 1 else []


def zero_divisors(n):
    return [a for a in range(1, n) if any(a * x % n == 0 for x in range(1, n))]


print('== Z_21')
n = 21
U, Z = units(n), zero_divisors(n)
print('  units:', U, len(U))
print('  zero divisors:', Z, len(Z))
print('  gcd(a,21)=1 exactly for the units:', U == [a for a in range(1, n) if gcd(a, n) == 1])
print('  inverses:', {a: next(x for x in range(n) if a * x % n == 1) for a in U})
print('  10 * 19 =', 10 * 19, '=', f'21*{10 * 19 // 21} + {10 * 19 % 21}')
print('  multiples of 14 mod 21:', sorted({14 * x % n for x in range(n)}))
print('  14 * 3 =', 14 * 3, '=', 14 * 3 % 21, 'mod 21; gcd(14,21) =', gcd(14, 21))
for a in (6, 9, 14, 15, 18):
    d = gcd(a, n)
    print(f'  a={a}: d={d}, n/d={n // d}, a*(n/d) = {a * (n // d)} = 21*{a * (n // d) // 21}')
print('  6*7 =', 6 * 7 % 21, '; 6*9 =', 6 * 9 % 21, '(both zero divisors, product nonzero:', 6 * 9 % 21 != 0, ')')

print('\n== Inverse of 100 in Z_1729 by the extended Euclidean algorithm')
d, s, t, rows = extended_gcd(1729, 100)
for i, (r, si, ti, q) in enumerate(rows):
    print(f'  i={i}: r={r}, s={si}, t={ti}' + (f', q={q}' if q is not None else ''))
print(f'  gcd={d}: 1729*({s}) + 100*({t}) = {1729 * s + 100 * t}')
inv = t % 1729
print('  inverse of [100] is [', t, '] = [', inv, ']; check 100 *', inv, '=', 100 * inv, '=', f'1729*{100 * inv // 1729} + {100 * inv % 1729}')
print('  pow(100, -1, 1729) =', pow(100, -1, 1729))

print('\n== 1001 in Z_1729 is a zero divisor')
print('  gcd(1001, 1729) =', gcd(1001, 1729), '; 1001 * 19 =', 1001 * 19, '= 1729 *', 1001 * 19 // 1729)
print('  1729/91 =', 1729 // 91, '; 1001/91 =', 1001 // 91)
print('  numbers of units and zero divisors in Z_1729:', len([a for a in range(1, 1729) if gcd(a, 1729) == 1]),
      len([a for a in range(1, 1729) if gcd(a, 1729) > 1]))

print('\n== Dichotomy: every nonzero element is a unit or a zero divisor, not both (2 <= n <= 120)')
ok = all(set(units(n)) | set(zero_divisors(n)) == set(range(1, n)) and not set(units(n)) & set(zero_divisors(n))
         for n in range(2, 121))
print('  holds:', ok)

print('\n== Z_n has no zero divisors <=> every nonzero element a unit <=> n prime (2 <= n <= 200)')
isprime = lambda n: n > 1 and all(n % p for p in range(2, int(n ** 0.5) + 1))
ok = all((not zero_divisors(n)) == (len(units(n)) == n - 1) == isprime(n) for n in range(2, 201))
print('  holds:', ok)
print('  Z_13 units:', units(13))

print('  products in Z_21: 2*11, 4*16, 5*17, 8*8, 13*13, 20*20 =',
      [x * y % 21 for x, y in ((2, 11), (4, 16), (5, 17), (8, 8), (13, 13), (20, 20))])
print('  values in row 3:', sorted({3 * y % 21 for y in range(21)}), '; row 7:', sorted({7 * y % 21 for y in range(21)}))

print('\n== Cancellation')
print('  in Z_21: 10*4 =', 10 * 4 % 21, ', 10*25 =', 10 * 25 % 21, '-> 4 = 25 mod 21:', (25 - 4) % 21 == 0)
print('  in Z_21: 14*1 =', 14 % 21, ', 14*4 =', 14 * 4 % 21, ' but 1 != 4')

print('\n== Linear equations ax = b in Z_n')


def solve(a, b, n):
    return [x for x in range(n) if (a * x - b) % n == 0]


print('  12x = 30 in Z_42: d =', gcd(12, 42), 'solutions', solve(12, 30, 42))
print('  12x = 20 in Z_42:', solve(12, 20, 42))
print('  12x = 0 in Z_42 (kernel):', solve(12, 0, 42))
print('  reduced: 2x = 5 in Z_7:', solve(2, 5, 7), '; inverse of 2 mod 7 =', pow(2, -1, 7))
print('  image of x -> 12x in Z_42:', sorted({12 * x % 42 for x in range(42)}))
sols = solve(1001, 455, 1729)
print('  1001y = 455 in Z_1729:', len(sols), 'solutions; first few', sols[:6], '; all = 16 mod 19:',
      all(y % 19 == 16 for y in sols))
print('  35 mod 19 =', 35 % 19, '; check 1001*16 - 455 =', 1001 * 16 - 455, '= 1729 *', (1001 * 16 - 455) / 1729)
ok = all(len(solve(a, b, n)) == (gcd(a, n) if b % gcd(a, n) == 0 else 0)
         for n in range(2, 41) for a in range(1, n) for b in range(n))
print('  count = gcd(a,n) if gcd | b else 0, checked n <= 40:', ok)

print('\n== Units form a group under multiplication; Euler phi')
U21 = set(units(21))
print('  closed:', all(a * b % 21 in U21 for a in U21 for b in U21))
print('  4*5 =', 4 * 5 % 21, '; inverses 16 and 17: 16*17 =', 16 * 17 % 21, '; inverse of 20 is', pow(20, -1, 21))
print('  inverse of 4*5=20 equals inv(5)*inv(4) =', pow(5, -1, 21), '*', pow(4, -1, 21), '=', pow(5, -1, 21) * pow(4, -1, 21) % 21)
phi = lambda n: sum(1 for a in range(1, n + 1) if gcd(a, n) == 1)
print('  phi(n), n=1..24:', [phi(n) for n in range(1, 25)])
print('  phi(13), phi(21), phi(1729):', phi(13), phi(21), phi(1729), '= 6*12*18 =', 6 * 12 * 18)
print('  multiplying each unit of Z_21 by 5 permutes them:', sorted(5 * a % 21 for a in U21) == sorted(U21))
print('  5^phi(21) = 5^12 mod 21 =', pow(5, 12, 21), '; 2^12 mod 13 =', pow(2, 12, 13))

print('\n== Wilson for 13: (p-1)! mod p')
import math
print('  12! =', math.factorial(12), '= 13 *', math.factorial(12) // 13, '+', math.factorial(12) % 13)
pairs = sorted({tuple(sorted((a, pow(a, -1, 13)))) for a in range(1, 13)})
print('  inverse pairs in Z_13:', pairs)
print('  20! mod 21 =', math.factorial(20) % 21)

print('\n== Checks added in the November 2026 pedagogical pass')
# The integrity sweep (November 2026) replaced the check on sums of units with one on negatives.
print('  negatives of units in Z_21: -2 =', -2 % 21, ', -11 =', -11 % 21, '; 19 * 10 =', 19 * 10, '=',
      f'21*{190 // 21} + {190 % 21}', '; (-a)^-1 = -(a^-1) for every unit a:',
      all(pow(-a % 21, -1, 21) == -pow(a, -1, 21) % 21 for a in range(1, 21) if gcd(a, 21) == 1),
      '; negatives of units are units:', all(gcd(-a % 21, 21) == 1 for a in range(1, 21) if gcd(a, 21) == 1))
print('  728 * 19 mod 1729 =', 728 * 19 % 1729, '; gcd(728, 1729) =', gcd(728, 1729))
print('  number of solutions = gcd(a, n) is never 2 for odd n <= 99:',
      all(gcd(a, n) != 2 for n in range(3, 100, 2) for a in range(1, n)))
print('  1728! mod 1729 =', math.factorial(1728) % 1729, '; 8! mod 9 =', math.factorial(8) % 9, '; 3! mod 4 =', math.factorial(3) % 4)

print('\n== Worked problems (reference pass, Nov 2026)')
# Problem 1: 9b = 1 (mod 11)
assert 11 == 9 * 1 + 2 and 9 == 2 * 4 + 1 and 2 == 1 * 2 + 0
assert 1 == 9 - 2 * 4 == 9 - (11 - 9) * 4 == 9 * 5 - 11 * 4 and 9 * 5 == 45 == 11 * 4 + 1
row9 = [9 * b % 11 for b in range(1, 11)]
print('  9b for b = 1..10:', [9 * b for b in range(1, 11)], '; mod 11:', row9)
assert [9 * b for b in range(1, 11)] == [9, 18, 27, 36, 45, 54, 63, 72, 81, 90]
assert row9 == [9, 7, 5, 3, 1, 10, 8, 6, 4, 2]
assert [b for b in range(-300, 301) if 9 * b % 11 == 1] == [b for b in range(-300, 301) if b % 11 == 5]
assert min(b for b in range(1, 300) if 9 * b % 11 == 1) == 5 == pow(9, -1, 11) and 5 - 11 == -6
print('  solutions of 9b = 1 (mod 11) in [-300, 300] are exactly b = 5 mod 11; smallest positive: 5')
# Problem 2: ab = 0 does not force a = 0 or b = 0; it does exactly for n = 1 and n prime
assert 2 * 3 % 6 == 0 and 2 % 6 != 0 and 3 % 6 != 0
is_prime = lambda n: n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))
for n in range(1, 121):
    holds = all(a % n == 0 or b % n == 0 for a in range(n) for b in range(n) if a * b % n == 0)
    assert holds == (n == 1 or is_prime(n)), n
print('  "ab = 0 implies a = 0 or b = 0 (mod n)" holds exactly for n = 1 and n prime, checked n <= 120: True')
partners = {a: [b for b in range(1, 6) if a * b % 6 == 0] for a in range(1, 6)}
assert {a for a, bs in partners.items() if bs} == {2, 3, 4} == {a for a in range(1, 6) if gcd(a, 6) > 1}
print('  classes of Z_6 in a counterexample:', {a: bs for a, bs in partners.items() if bs})
# the problem noted as proved in the body: gcd(a, n) = 1 gives b with ab = 1 (mod n), including n = 1
assert all(any(a * b % n == 1 % n for b in range(n)) for n in range(1, 60) for a in range(-60, 61) if gcd(a, n) == 1)
print('  gcd(a, n) = 1 implies ab = 1 (mod n) for some b, checked n < 60 (n = 1 included): True')
# Proof steps written out in the pass
assert all((-a) * (-pow(a, -1, n)) % n == 1 for n in range(2, 80) for a in range(1, n) if gcd(a, n) == 1)
assert all(((12 * x - 30) % 42 == 0) == ((2 * x - 5) % 7 == 0) for x in range(-200, 201)) and 2 * 4 % 7 == 1
import math as _m
composite = [n for n in range(4, 201) if not is_prime(n)]
assert all((_m.factorial(n - 1) % n == 0) == (n != 4) for n in composite) and _m.factorial(3) % 4 == 2
assert all(2 * r < r * r for r in range(3, 100))
print('  -a has inverse -(a^-1); 12x = 30 (mod 42) iff 2x = 5 (mod 7); (n-1)! = 0 (mod n) for composite n <= 200 except 4: True')
