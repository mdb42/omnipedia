"""Every computed example in the Library article "The Division Algorithm"
(app/content/library/division-algorithm.md). Plain Python, no randomness.

Run with the system Python:  python tools/experiments/abstract-algebra/division-algorithm.py
"""
import math


def divide(a, b):
    """Quotient and remainder of the division algorithm: a = b*q + r, 0 <= r < b (b > 0).

    Found the way the existence proof finds them: r is the smallest nonnegative
    number of the form a - b*k. Computed with floor division and then checked."""
    assert b > 0
    q = a // b                      # floor(a / b)
    r = a - b * q
    assert a == b * q + r and 0 <= r < b
    return q, r


def smallest_nonnegative(a, b, window=40):
    """Scan the set S = {a - b*k} near its smallest nonnegative element (proof idea)."""
    vals = sorted(v for v in (a - b * k for k in range(-window, window)) if v >= 0)
    return vals[:5]


print('== Opening example: 100 eggs in cartons of 12')
print('100 =', '12 * %d + %d' % divide(100, 12))
print('-100 =', '12 * (%d) + %d' % divide(-100, 12))

print('\n== The set S of nonnegative values a - b*k (first few, in increasing order)')
for a in (100, -100):
    print(f'a={a}, b=12: smallest elements of S:', smallest_nonnegative(a, 12))
# the k that gives the smallest element
for a in (100, -100):
    k = min((k for k in range(-50, 50) if a - 12 * k >= 0), key=lambda k: a - 12 * k)
    print(f'a={a}: minimum at k={k}, value {a - 12 * k}')

print('\n== Uniqueness: other ways of writing 100 = 12q + r')
for q in range(6, 11):
    r = 100 - 12 * q
    print(f'  q={q}: r={r}  satisfies 0 <= r < 12: {0 <= r < 12}')

print('\n== Number-line figure: b = 7')
for a in (23, -23):
    q, r = divide(a, 7)
    print(f'{a} = 7*({q}) + {r}; interval [{7*q}, {7*q+7})')

print('\n== Floor formula q = floor(a/b) checked on a range')
bad = [(a, b) for a in range(-300, 301) for b in range(1, 40)
       if divide(a, b)[0] != math.floor(a / b)]
print('mismatches between a//b and floor(a/b) for |a|<=300, 1<=b<40:', len(bad))

print('\n== Programming languages: Python // and %, C (truncation), division algorithm (0 <= r < |b|)')


def c_style(a, b):
    q = abs(a) // abs(b) * (1 if (a >= 0) == (b > 0) else -1)   # truncate toward zero
    return q, a - b * q


def euclidean(a, b):
    """0 <= r < |b|: the version of the theorem that allows a negative divisor."""
    q, r = divide(a, abs(b))
    return (q if b > 0 else -q), r


print(f'{"a":>4} {"b":>4} | {"Python q,r":>11} | {"C q,r":>9} | {"0<=r<|b|":>9}')
for a, b in ((23, 7), (-23, 7), (23, -7), (-23, -7)):
    py = (a // b, a % b)
    c = c_style(a, b)
    e = euclidean(a, b)
    for q, r in (py, c, e):
        assert a == b * q + r
    print(f'{a:>4} {b:>4} | {str(py):>11} | {str(c):>9} | {str(e):>9}')

print('\n== Remainders sort the integers: classes mod 5 from -10 to 14')
for r in range(5):
    print(r, [n for n in range(-10, 15) if n % 5 == r])

print('\n== Same remainder iff difference divisible: 38 and -22 divided by 12')
print('38 =', '12*(%d) + %d' % divide(38, 12), '; -22 =', '12*(%d) + %d' % divide(-22, 12),
      '; difference', 38 - (-22), '=', '12 *', (38 + 22) // 12)
# exhaustive check of the proposition on a range
ok = all((divide(a, n)[1] == divide(c, n)[1]) == ((a - c) % n == 0)
         for n in range(1, 25) for a in range(-60, 61) for c in range(-60, 61))
print('proposition holds for 1<=n<25, |a|,|c|<=60:', ok)

print('\n== Last digit of a square depends only on the last digit')
print({r: r * r % 10 for r in range(10)})
print('possible last digits of squares:', sorted({r * r % 10 for r in range(10)}))
print('check on n < 10^5:', sorted({n * n % 10 for n in range(10**5)}))
print('123457 ends in 7; isqrt^2 =', math.isqrt(123457) ** 2, '(not a square)')

print('\n== Last digit of 7^k: remainders of 7^k on division by 10')
print([pow(7, k, 10) for k in range(1, 9)])
print('2026 =', '4*(%d) + %d' % divide(2026, 4), '; last digit of 7^2026 =', pow(7, 2026, 10))
print('remainder of 7^2026 by 10 from the full integer:', (7 ** 2026) % 10, '; digits:', len(str(7 ** 2026)))

print('\n== Repeated subtraction count for 1,000,003 / 7')
print(divide(1_000_003, 7))

print('\n== Check-your-understanding numbers (pedagogical pass, Nov 2026)')
print('-1729 / 1001 as a float:', -1729 / 1001)
print('-1729 =', '1001 * (%d) + %d' % divide(-1729, 1001), '; Python -1729 // 1001, -1729 % 1001 =',
      (-1729 // 1001, -1729 % 1001), '; C:', c_style(-1729, 1001))
print('1729 =', '1001 * (%d) + %d' % divide(1729, 1001))


def least_absolute(a, b):
    """Remainder in the window -b/2 < r <= b/2."""
    q, r = divide(a, b)
    if 2 * r > b:
        q, r = q + 1, r - b
    assert a == b * q + r and -b < 2 * r <= b
    return q, r


for a, b in ((100, 12), (1729, 1001)):
    print(f'least absolute remainder: {a} = {b} * ({least_absolute(a, b)[0]}) + ({least_absolute(a, b)[1]})')
print('1729 - 1001 =', 1729 - 1001, '= 2^3 * 7 * 13:', 2 ** 3 * 7 * 13 == 728)
for n in (8, 12, 13):
    print(f'n={n}: remainders of 1729 and 1001: {1729 % n}, {1001 % n}; 728 % n = {728 % n}')
print('1729 ends in', 1729 % 10, '; 41^2 =', 41 ** 2, '; 42^2 =', 42 ** 2, '; isqrt(1729) =', math.isqrt(1729))

print('\n== Worked problems (reference pass, Nov 2026)')
print('8 = 3 * (%d) + %d' % divmod(8, 3), '; -8 = 3 * (%d) + %d' % divmod(-8, 3))
assert all((a - 1) % 7 == (a + 20) % 7 == (a + 6) % 7 == (a + 13) % 7 for a in range(-200, 200))
print('a - 1, a + 6, a + 13, a + 20 share a remainder by 7 for |a| < 200: True')
assert {a * a % 3 for a in range(-300, 300)} == {0, 1} and all(a * a % 3 == 1 for a in range(-300, 300) if a % 3)
print('squares are 3k or 3k + 1, and 3k + 1 when 3 does not divide a, for |a| < 300: True')
found = []
for m in range(-12, 13):
    for b in range(-12, 13):
        values = {m * x + b for x in range(-400, 401)}
        if all(v % 5 == 2 for v in values) and all(5 * k + 2 in values for k in range(-30, 31)):
            found.append((m, b))
assert all(abs(m) == 5 and b % 5 == 2 for m, b in found) and len(found) == 2 * len([b for b in range(-12, 13) if b % 5 == 2])
print('f(x) = mx + b with range {5k + 2}, for |m|, |b| <= 12:', sorted(set(m for m, _ in found)), 'with b in', sorted(set(b for _, b in found)))
print('365 = 7 * (%d) + %d' % divmod(365, 7), '; 83 = 4 * (%d) + %d' % divmod(83, 4))
powers = [1, 1j, -1, -1j]
assert len(set(powers)) == 4 and powers[83 % 4] == -1j
print('i^83 = i^3 = -i; k in [-9, 12] with i^k = i^3:', [k for k in range(-9, 13) if powers[k % 4] == powers[3]])
