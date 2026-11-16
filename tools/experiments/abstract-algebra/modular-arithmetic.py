"""Every computed example in the wiki article "The Integers Modulo n"
(app/content/wiki/modular-arithmetic.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/modular-arithmetic.py
"""
import ctypes

print('== Clock arithmetic in Z_12 with different representatives')
for a, b in ((7, 8), (19, -4), (-5, 32)):
    print(f'  {a} + {b} = {a + b}, remainder mod 12: {(a + b) % 12};  {a} * {b} = {a * b}, remainder {(a * b) % 12}')
print('  7 = 19 = -5, 8 = -4 = 32 mod 12:', 7 % 12, 19 % 12, -5 % 12, '|', 8 % 12, -4 % 12, 32 % 12)

print('\n== Well-definedness, exhaustively for n <= 20 and representatives in [-40, 40]')
ok = True
for n in range(1, 21):
    for a in range(-40, 41):
        for b in range(-40, 41):
            if (a - b) % n:
                continue
            for c in range(-10, 11):
                for d in (c + n * k for k in range(-3, 4)):
                    ok &= ((a + c) - (b + d)) % n == 0 and (a * c - b * d) % n == 0
print('  sums and products independent of representatives:', ok)

print('\n== Not well defined: exponent classes in Z_5')
print('  [1] = [5] = [9] in Z_5 as exponents; 2^1, 2^5, 2^9 mod 5:', [pow(2, k, 5) for k in (1, 5, 9)])
print('  2^1, 2^6 mod 5:', pow(2, 1, 5), pow(2, 6, 5), ' ([1] = [6] in Z_5)')
print('  exponents mod 4 instead: 2^1, 2^5, 2^9 mod 5:', [pow(2, k, 5) for k in (1, 5, 9)],
      '; period of 2 mod 5:', [pow(2, k, 5) for k in range(1, 9)])

print('\n== Not well defined: "reduce mod 4" on Z_6')
print('  [0] = [6] in Z_6 but 0 mod 4 =', 0 % 4, ', 6 mod 4 =', 6 % 4)

print('\n== Ring laws in Z_n, exhaustively for n <= 12 (least nonnegative representatives)')
laws = True
for n in range(1, 13):
    R = range(n)
    add = lambda x, y: (x + y) % n
    mul = lambda x, y: (x * y) % n
    for x in R:
        laws &= add(x, 0) == x and mul(x, 1 % n) == x and add(x, (n - x) % n) == 0
        for y in R:
            laws &= add(x, y) == add(y, x) and mul(x, y) == mul(y, x)
            for z in R:
                laws &= add(add(x, y), z) == add(x, add(y, z))
                laws &= mul(mul(x, y), z) == mul(x, mul(y, z))
                laws &= mul(x, add(y, z)) == add(mul(x, y), mul(x, z))
print('  all ten laws hold:', laws)

print('\n== Tables of Z_13 (for the figure)')
n = 13
print('  addition row of 5:', [(5 + y) % n for y in range(n)])
print('  multiplication row of 5:', [(5 * y) % n for y in range(n)])
print('  every nonzero multiplication row is a permutation of 0..12:',
      all(sorted((a * y) % n for y in range(n)) == list(range(n)) for a in range(1, n)))
print('  position of 1 in each nonzero row (the inverse):', {a: next(y for y in range(n) if a * y % n == 1) for a in range(1, n)})
print('  2*7, 12*12, 5+9, 5*8 in Z_13:', 2 * 7 % 13, 12 * 12 % 13, (5 + 9) % 13, 5 * 8 % 13)
print('  row of 7 in Z_21 contains:', sorted({7 * y % 21 for y in range(21)}))
print('  additive inverses: -5 =', (-5) % 13, '; 5 - 9 =', (5 - 9) % 13)

print('\n== Adding [1] repeatedly: n[1] = [0]')
print('  in Z_13, 13*1 =', 13 % 13, '; in Z_12, 12 * [1] =', 12 % 12)

print('\n== Square roots of 1')
for n in (13, 24, 1729):
    roots = [x for x in range(n) if x * x % n == 1]
    print(f'  x^2 = 1 in Z_{n}: {len(roots)} solutions', roots if len(roots) <= 16 else roots[:16])
print('  5^2 = 25, 7^2 = 49, 11^2 = 121 mod 24:', 25 % 24, 49 % 24, 121 % 24)
print('  (x-1)(x+1) for x = 5 in Z_24: 4 * 6 =', 4 * 6 % 24)

print('\n== Square-and-multiply: 3^100 in Z_1001')
n, base, e = 1001, 3, 100
print('  100 in binary:', bin(e), '= 64 + 32 + 4')
sq = [base % n]
for i in range(1, 7):
    sq.append(sq[-1] * sq[-1] % n)
for i, v in enumerate(sq):
    print(f'  3^{2**i} = {v} (mod 1001)' + (f'   [{sq[i-1]}^2 = {sq[i-1]**2}]' if i else ''))
r = sq[2] * sq[5] % n
print(f'  3^4 * 3^32 = {sq[2]} * {sq[5]} = {sq[2] * sq[5]} = {r} (mod 1001)')
r2 = r * sq[6] % n
print(f'  times 3^64: {r} * {sq[6]} = {r * sq[6]} = {r2} (mod 1001)')
print('  pow(3, 100, 1001) =', pow(3, 100, 1001), '; from the 48-digit integer:', 3 ** 100 % 1001, len(str(3 ** 100)))
print('  multiplications used: 6 squarings + 2 products = 8')
print('  3^30 mod 1001 =', pow(3, 30, 1001), '; smallest k > 0 with 3^k = 1:', next(k for k in range(1, 1001) if pow(3, k, 1001) == 1),
      '; 3^100 = 3^(3*30 + 10) = 3^10 =', pow(3, 10, 1001))

print('\n== Unsigned 32-bit arithmetic is arithmetic in Z_(2^32)')
u = ctypes.c_uint32
print('  4294967295 + 1 ->', u(4294967295 + 1).value, '; 2^32 =', 2 ** 32)
print('  3000000000 + 3000000000 ->', u(3000000000 + 3000000000).value, '=', (6000000000) % 2 ** 32)
print('  0 - 1 ->', u(-1).value)
print('  2^32 + 2^17 + 1 =', 2**32 + 2**17 + 1)
print('  65537 * 65537 ->', u(65537 * 65537).value, '=', 65537 * 65537 % 2 ** 32, '; exact', 65537 * 65537)

print('\n== Checks added in the November 2026 pedagogical pass')
c12 = {x for x in range(-60, 61) if x % 12 == 3}
c6 = {x for x in range(-60, 61) if x % 6 == 3}
c12b = {x for x in range(-60, 61) if x % 12 == 9}
print('  [3]_12 subset of [3]_6:', c12 <= c6, '; [3]_6 = [3]_12 union [9]_12:', c6 == c12 | c12b)
print('  "max" on Z_12: max(7, 8) =', max(7, 8) % 12, '; max(19, 8) =', max(19, 8) % 12)
e = 1001
print('  1001 in binary:', bin(e), '; bits:', e.bit_length(), '; ones:', bin(e).count('1'),
      '; squarings', e.bit_length() - 1, ', further products', bin(e).count('1') - 1)
print('  65536 * 65536 ->', u(65536 * 65536).value, '; 2^31 * 2 ->', u(2 ** 31 * 2).value)

print('\n== Worked problems (reference pass, Nov 2026)')
# Problem 1: Z_4
classes4 = {r: [x for x in range(-8, 12) if x % 4 == r] for r in range(4)}
for r, xs in classes4.items():
    print(f'  [{r}] in Z_4 contains', xs)
assert len(classes4) == 4 and sorted(x for xs in classes4.values() for x in xs) == list(range(-8, 12))
assert classes4[0] == [-8, -4, 0, 4, 8] and classes4[1] == [-7, -3, 1, 5, 9]
assert classes4[2] == [-6, -2, 2, 6, 10] and classes4[3] == [-5, -1, 3, 7, 11]
assert 4 % 4 == 0 and -1 % 4 == 3
# Problem 2: smallest positive representative of [33] in Z_7
assert 33 == 7 * 4 + 5 and min(x for x in range(1, 200) if (x - 33) % 7 == 0) == 5 and 5 - 7 == -2
print('  33 = 7*4 + 5; smallest positive representative of [33] in Z_7:', min(x for x in range(1, 200) if (x - 33) % 7 == 0))
for n in range(1, 30):
    for a in range(-60, 61):
        r = a % n
        assert min(x for x in range(1, 2 * n + 1) if (x - a) % n == 0) == (r if r > 0 else n)
print('  smallest positive representative of [a] in Z_n is r if r > 0 and n if r = 0, checked n < 30: True')
# Proof steps written out in the pass
c3_6 = {x for x in range(-120, 121) if x % 6 == 3}
assert c3_6 == {x for x in range(-120, 121) if x % 12 in (3, 9)} and 9 % 12 != 3
assert 3 * 334 == 1002 and 1002 % 1001 == 1 and pow(3, 32, 1001) == pow(3, 2, 1001) == 9
assert pow(3, 32, 1001) * 334 ** 2 % 1001 == pow(3, 30, 1001) == 1 and pow(3, 90, 1001) == 1
assert pow(3, 100, 1001) == pow(3, 10, 1001) == 991
assert all(a * 2 ** 31 % 2 ** 32 == 0 for a in range(2, 5000, 2)) and 2 ** 31 % 2 ** 32 != 0


def square_and_multiply_count(k):
    L = k.bit_length()
    return (L - 1) + (bin(k).count('1') - 1)


assert square_and_multiply_count(100) == 8 and square_and_multiply_count(1001) == 15 and bin(1001) == '0b1111101001'
import math as _math
assert all(square_and_multiply_count(k) <= 2 * (k.bit_length() - 1) <= 2 * _math.log2(k) + 1e-9 for k in range(1, 5000))
assert 10 ** 3 < 2 ** 10 and 10 ** 300 < 2 ** 1000 and square_and_multiply_count(10 ** 300 - 1) < 2000
print('  [3]_6 = [3]_12 u [9]_12; 3*334 = 1 in Z_1001 and 3^30 = 1; even classes are zero divisors mod 2^32: True')
print('  multiplications for exponent 100, 1001:', square_and_multiply_count(100), square_and_multiply_count(1001),
      '; at most 2(L - 1) <= 2 log2 k for k < 5000: True; for 10^300 - 1:', square_and_multiply_count(10 ** 300 - 1))
