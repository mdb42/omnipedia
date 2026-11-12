"""Every computed example in the wiki article "Fermat's Little Theorem"
(app/content/wiki/fermats-little-theorem.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/fermats-little-theorem.py
"""
from math import gcd, prod


def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def factor(n):
    out, d = [], 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out


def phi(n):
    return sum(1 for a in range(1, n + 1) if gcd(a, n) == 1)


def order(a, n):
    """Smallest k >= 1 with a^k = 1 mod n (a a unit mod n)."""
    k, x = 1, a % n
    while x != 1:
        x = x * a % n
        k += 1
    return k


print('== Powers modulo 13 (rows a = 1..12, exponents k = 1..12)')
for a in range(1, 13):
    row = [pow(a, k, 13) for k in range(1, 13)]
    print(f'  a={a:2d}: {row}  order {order(a, 13)}')
print('  every a^12 = 1:', all(pow(a, 12, 13) == 1 for a in range(1, 13)))
print('  orders:', {a: order(a, 13) for a in range(1, 13)})
print('  all orders divide 12:', all(12 % order(a, 13) == 0 for a in range(1, 13)))

print('\n== Multiplying the nonzero elements of Z_11 by 5')
row = [5 * x % 11 for x in range(1, 11)]
print('  5 * (1..10) =', row, '; a rearrangement:', sorted(row) == list(range(1, 11)))
print('  10! =', prod(range(1, 11)), '; 10! mod 11 =', prod(range(1, 11)) % 11)
print('  5^10 =', 5 ** 10, '; mod 11 =', 5 ** 10 % 11)

print('\n== Fermat for every prime p < 200 and every a with p not dividing a')
ok = all(pow(a, p - 1, p) == 1 for p in range(2, 200) if is_prime(p) for a in range(1, p))
print('  a^(p-1) = 1:', ok)
ok2 = all(pow(a, p, p) == a % p for p in range(2, 200) if is_prime(p) for a in range(-50, 400))
print('  a^p = a for all a in -50..399:', ok2)
from math import comb
print('  middle binomial coefficients for p = 7:', [comb(7, k) for k in range(1, 7)])
print('  k C(p, k) = p C(p - 1, k - 1) for every prime p < 200 and 0 < k < p:',
      all(k * comb(p, k) == p * comb(p - 1, k - 1) for p in range(2, 200) if is_prime(p) for k in range(1, p)))
print('  p divides C(p, k) for the same p and k:',
      all(comb(p, k) % p == 0 for p in range(2, 200) if is_prime(p) for k in range(1, p)))
print('  p = 7, k = 3: 3 * C(7, 3) =', 3 * comb(7, 3), '= 7 * C(6, 2) =', 7 * comb(6, 2))

print('\n== Reducing exponents modulo p - 1')
print('  100 = 12*8 + 4:', 100 == 12 * 8 + 4, '; 3^4 = 81 =', 81 % 13, 'mod 13; 3^100 mod 13 =', pow(3, 100, 13))
print('  3^3 mod 13 =', pow(3, 3, 13), '(order of 3 is 3)')
print('  5^11 mod 13 =', pow(5, 11, 13), '; 5 * 8 mod 13 =', 5 * 8 % 13)
# the powers of 2 mod 5 from the modular-arithmetic article
print('  powers of 2 mod 5:', [pow(2, k, 5) for k in range(1, 9)])

print('\n== Euler: Z_21')
U = [a for a in range(1, 21) if gcd(a, 21) == 1]
print('  U(21) =', U, 'phi =', len(U))
row = [2 * u % 21 for u in U]
print('  2 * U(21) =', row, '; a rearrangement:', sorted(row) == U)
print('  product of U(21) mod 21 =', prod(U) % 21)
print('  2^12 =', 2 ** 12, '=', f'21*{2 ** 12 // 21} + {2 ** 12 % 21}')
print('  5^12 mod 21 =', pow(5, 12, 21))
print('  every unit: a^12 = 1:', all(pow(a, 12, 21) == 1 for a in U))
print('  every unit: a^6 = 1:', all(pow(a, 6, 21) == 1 for a in U))
print('  orders in U(21):', {a: order(a, 21) for a in U})
print('  zero divisors never reach 1:', all(all(pow(a, k, 21) != 1 for k in range(1, 50)) for a in range(1, 21) if gcd(a, 21) > 1))

print('\n== Euler for every n < 300 and every unit')
print('  ', all(pow(a, phi(n), n) == 1 for n in range(2, 300) for a in range(1, n) if gcd(a, n) == 1))

print('\n== phi(pq) = (p-1)(q-1) for distinct primes up to 60')
ps = [p for p in range(2, 60) if is_prime(p)]
print('  ', all(phi(p * q) == (p - 1) * (q - 1) for p in ps for q in ps if p != q))
print('  phi(21) =', phi(21), '; phi(1001) =', phi(1001), '; phi(1729) =', phi(1729))

print('\n== 3 modulo 1001 (from the modular-arithmetic article)')
print('  order of 3 mod 1001 =', order(3, 1001), '; phi(1001) =', phi(1001), '; 720 % 30 =', 720 % 30)
print('  orders of 3 mod 7, 11, 13:', order(3, 7), order(3, 11), order(3, 13))
print('  3^720 mod 1001 =', pow(3, 720, 1001), '; 3^60 mod 1001 =', pow(3, 60, 1001))

print('\n== Square roots of -1 (integral-domains-and-fields forward reference)')
for p in (7, 11, 13, 17, 19):
    roots = [x for x in range(p) if x * x % p == p - 1]
    print(f'  p={p} (p mod 4 = {p % 4}): x with x^2 = -1: {roots}')
print('  5^12 mod 13 =', pow(5, 12, 13), '; 5^2 mod 13 =', 25 % 13)
print('  check all primes < 1000: -1 is a square iff p = 2 or p = 1 mod 4:',
      all((any(x * x % p == p - 1 for x in range(p))) == (p == 2 or p % 4 == 1)
          for p in range(2, 1000) if is_prime(p)))

print('\n== The Fermat test')
print('  2^1000 mod 1001 =', pow(2, 1000, 1001), '(1001 =', factor(1001), ')')
print('  2^1000 mod 7 =', pow(2, 1000, 7), '; order of 2 mod 7 =', order(2, 7), '; 1000 mod 3 =', 1000 % 3)
print('  2^1012 mod 1013 =', pow(2, 1012, 1013), '; 1013 prime:', is_prime(1013))
psp2 = [n for n in range(3, 10000, 2) if not is_prime(n) and pow(2, n - 1, n) == 1]
print('  odd composites n < 10000 with 2^(n-1) = 1 mod n:', len(psp2), psp2)
for n in psp2[:3]:
    print(f'    {n} = {factor(n)}; 3^(n-1) mod n = {pow(3, n - 1, n)}')
print('  primes below 10000:', sum(1 for n in range(2, 10000) if is_prime(n)))


def is_carmichael(n):
    return n > 2 and not is_prime(n) and all(pow(a, n - 1, n) == 1 for a in range(2, n) if gcd(a, n) == 1)


def korselt(n):
    f = factor(n)
    return len(f) > 1 and len(set(f)) == len(f) and all((n - 1) % (p - 1) == 0 for p in f)


carm = [n for n in range(3, 20000) if is_carmichael(n)]
print('\n== Carmichael numbers below 20000 (brute force):', carm)
print('  Korselt agrees below 20000:', carm == [n for n in range(3, 20000) if korselt(n)])
for n in carm[:3]:
    f = factor(n)
    print(f'  {n} = {f}; n-1 = {n - 1}; (n-1)/(p-1) = {[(n - 1) / (p - 1) for p in f]}')
cnt = {}
K = [n for n in range(3, 1000001, 2) if korselt(n)]
for lim in (10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6):
    cnt[lim] = sum(1 for n in K if n < lim)
print('  Carmichael counts by Korselt:', cnt)
print('  fraction of bases fooled for 1729:', sum(1 for a in range(1, 1729) if pow(a, 1728, 1729) == 1), 'of 1728;',
      'units:', phi(1729))
print('  1001 is not Carmichael: 1000 % 6 =', 1000 % 6)


def strong_trace(n, a):
    s, t = 0, n - 1
    while t % 2 == 0:
        s, t = s + 1, t // 2
    x = pow(a, t, n)
    seq = [x]
    for _ in range(s):
        x = x * x % n
        seq.append(x)
    return s, t, seq


print('\n== Strong (Miller-Rabin) test')
for n, a in ((561, 2), (1729, 2), (1729, 5), (1013, 2)):
    s, t, seq = strong_trace(n, a)
    print(f'  n={n}, a={a}: n-1 = 2^{s} * {t}; a^t, then squares: {seq}')
s, t, seq = strong_trace(561, 2)
print('  67^2 mod 561 =', 67 * 67 % 561, '; gcd(66, 561) =', gcd(66, 561), '; gcd(68, 561) =', gcd(68, 561))


def strong_liar(n, a):
    s, t, seq = strong_trace(n, a)
    if seq[0] == 1 or seq[0] == n - 1:
        return True
    return any(x == n - 1 for x in seq[1:-1])


for n in (561, 1105, 1729, 2465, 2821, 1001, 341):
    liars = sum(1 for a in range(1, n) if strong_liar(n, a))
    fl = sum(1 for a in range(1, n) if pow(a, n - 1, n) == 1)
    print(f'  n={n}: Fermat liars {fl}, strong liars {liars} of {n - 1} ({liars / (n - 1):.4f})')
worst = max((sum(1 for a in range(1, n) if strong_liar(n, a)) / (n - 1), n)
            for n in range(9, 5000, 2) if not is_prime(n))
print('  largest strong-liar fraction over odd composites < 5000:', worst)
print('  1065^2 mod 1729 =', 1065 * 1065 % 1729, '; gcd(1064, 1729) =', gcd(1064, 1729), '; gcd(1066, 1729) =', gcd(1066, 1729))
print('  1065 mod 7, 13, 19 =', 1065 % 7, 1065 % 13, 1065 % 19)

print('\n== Check-your-understanding numbers (pedagogical pass)')
print('  2^20 mod 21 =', pow(2, 20, 21), '; order of 2 mod 21 =', order(2, 21), '; 20 mod 6 =', 20 % 6)
print('  nonzero non-units of Z_21:', [a for a in range(1, 21) if gcd(a, 21) > 1])
print('  orders occurring in U(21):', sorted(set(order(a, 21) for a in range(1, 21) if gcd(a, 21) == 1)),
      '; any order 4:', any(order(a, 21) == 4 for a in range(1, 21) if gcd(a, 21) == 1))
print('  orders occurring mod 13:', sorted(set(order(a, 13) for a in range(1, 13))))
print('  orders of 2 mod 7, 11, 13:', order(2, 7), order(2, 11), order(2, 13),
      '; 1000 mod 3, 10, 12:', 1000 % 3, 1000 % 10, 1000 % 12)
print('  2^1000 mod 7, 11, 13:', pow(2, 1000, 7), pow(2, 1000, 11), pow(2, 1000, 13))
print('  562 - 1 =', 561, '=', factor(561), '; gcd(561, 1001) =', gcd(561, 1001))
