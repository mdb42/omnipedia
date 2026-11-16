"""Every computed example in the Library article "Primes and the Fundamental Theorem of
Arithmetic" (app/content/library/fundamental-theorem-of-arithmetic.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/fundamental-theorem-of-arithmetic.py
"""
import math
from collections import Counter
from itertools import product


def factor(n):
    """Prime factorization of n > 1 by trial division, as a Counter {p: exponent}."""
    f, p = Counter(), 2
    while p * p <= n:
        while n % p == 0:
            f[p] += 1
            n //= p
        p += 1
    if n > 1:
        f[n] += 1
    return f


def is_prime(n):
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def show(f):
    return ' * '.join(f'{p}^{e}' if e > 1 else str(p) for p, e in sorted(f.items()))


print('== Euclid\'s lemma fails for composites: 10 | 4*15')
print('4*15 =', 4 * 15, '; 60 % 10 =', 60 % 10, '; 4 % 10 =', 4 % 10, '; 15 % 10 =', 15 % 10)

print('\n== Factorizations used in the article')
for n in (1729, 1001, 91, 19019, 720, 106, 30030, 2310):
    print(n, '=', show(factor(n)))

print('\n== gcd and lcm from exponents: 1729 and 1001')
a, b = factor(1729), factor(1001)
primes = sorted(set(a) | set(b))
print('primes', primes, '; exponents a', [a[p] for p in primes], '; b', [b[p] for p in primes])
g = math.prod(p ** min(a[p], b[p]) for p in primes)
l = math.prod(p ** max(a[p], b[p]) for p in primes)
print('gcd', g, math.gcd(1729, 1001), '; lcm', l, math.lcm(1729, 1001))
print('gcd*lcm', g * l, '; a*b', 1729 * 1001)

print('\n== Divisors of 720 from exponents')
f = factor(720)
print('720 =', show(f), '; count formula', math.prod(e + 1 for e in f.values()))
divs = [d for d in range(1, 721) if 720 % d == 0]
print('count by enumeration', len(divs))
gen = sorted(math.prod(p ** e for p, e in zip(sorted(f), es))
             for es in product(*(range(f[p] + 1) for p in sorted(f))))
print('generated from exponents equals enumeration:', gen == divs)

print('\n== Uniqueness fails in the even integers 2Z')


def e_prime(n):
    """n in 2Z, n > 0, not a product of two elements of 2Z: exactly n = 2 * odd."""
    return n > 0 and n % 2 == 0 and not any(n % d == 0 and (n // d) % 2 == 0
                                            for d in range(2, n, 2))


print('E-primes up to 40:', [n for n in range(2, 41) if e_prime(n)])
print('60 = 2*30 = 6*10; E-prime?', {n: e_prime(n) for n in (2, 30, 6, 10, 60)})
facts = set()


def efact(n, smallest=2):
    """All factorizations of n into E-primes, as sorted tuples."""
    out = []
    if e_prime(n) and n >= smallest:
        out.append((n,))
    for d in range(smallest, n):
        if e_prime(d) and n % d == 0 and (n // d) % 2 == 0:
            for rest in efact(n // d, d):
                out.append((d,) + rest)
    return out


print('all E-prime factorizations of 60:', efact(60))
print('all E-prime factorizations of 180:', efact(180))
print('6 "divides" 2*30 in 2Z (60 = 6*10, 10 even); 6 | 2?', 2 % 6 == 0, '; 30 = 6*5 with 5 odd, so not in 2Z')

print('\n== Euclid\'s argument from the set {3, 5, 7}')
N = 3 * 5 * 7 + 1
print('3*5*7 + 1 =', N, '=', show(factor(N)), '; remainders mod 3,5,7:', [N % p for p in (3, 5, 7)])
print('products of first k primes plus one:')
P, ps = 1, [p for p in range(2, 50) if is_prime(p)]
for k in range(1, 8):
    P *= ps[k - 1]
    print(k, P + 1, show(factor(P + 1)), 'prime' if is_prime(P + 1) else 'composite')

print('\n== Trial division up to sqrt(n)')
for n in (1001, 1013):
    r = math.isqrt(n)
    tried = [p for p in range(2, r + 1) if is_prime(p)]
    hits = [p for p in tried if n % p == 0]
    print(f'n={n}, sqrt={math.sqrt(n):.2f}, primes to try={len(tried)} (up to {tried[-1]}), divisors found={hits}')

print('\n== Sieve of Eratosthenes up to 120')
N = 120
alive = [True] * (N + 1)
alive[0] = alive[1] = False
spf = [0] * (N + 1)
for p in range(2, N + 1):
    if alive[p]:
        for m in range(p * p, N + 1, p):
            if alive[m]:
                alive[m] = False
                spf[m] = p
plist = [n for n in range(N + 1) if alive[n]]
print('primes:', plist, 'count', len(plist))
print('sieving primes needed (p*p <= 120):', [p for p in plist if p * p <= N])
print('composites crossed by each prime:', dict(Counter(spf[n] for n in range(4, N + 1) if spf[n])))
assert plist == [n for n in range(N + 1) if is_prime(n)]

print('\n== Prime counting function vs x / ln x')
M = 10 ** 6
sieve = bytearray([1]) * (M + 1)
sieve[0] = sieve[1] = 0
for p in range(2, math.isqrt(M) + 1):
    if sieve[p]:
        sieve[p * p::p] = bytearray(len(range(p * p, M + 1, p)))
cum, count = {}, 0
for n in range(M + 1):
    count += sieve[n]
    if n in (10, 100, 1000, 10**4, 10**5, 10**6):
        cum[n] = count
for x, c in cum.items():
    print(f'x={x:>8}  pi(x)={c:>6}  x/ln x={x / math.log(x):>10.1f}  ratio={c / (x / math.log(x)):.3f}')

print('\n== log2(3) is irrational: 2^m never equals 3^n for m, n >= 1 (spot check)')
print(any(2 ** m == 3 ** n for m in range(1, 200) for n in range(1, 130)), '; log2(3) =', math.log2(3))

print('\n== Check-your-understanding numbers (pedagogical pass, Nov 2026)')
print('two splittings of 1729: 91 * 19 and 7 * 247;', '91 =', show(factor(91)), '; 247 =', show(factor(247)))
print('all E-prime factorizations of 36:', efact(36))
print('smallest positive even number with two E-prime factorizations:',
      min(n for n in range(2, 400, 2) if len(efact(n)) > 1))
print('divisors of 1729:', len([d for d in range(1, 1730) if 1729 % d == 0]), '; formula',
      math.prod(e + 1 for e in factor(1729).values()))
print('4^3 =', 4 ** 3, '; 8^2 =', 8 ** 2, '; log_4 8 =', math.log(8, 4))
print('2*3*5*7*11*13 + 1 =', math.prod((2, 3, 5, 7, 11, 13)) + 1, '=', show(factor(math.prod((2, 3, 5, 7, 11, 13)) + 1)))
print('961 =', show(factor(961)), '; isqrt(961) =', math.isqrt(961),
      '; primes < 31 dividing 961:', [p for p in range(2, 31) if is_prime(p) and 961 % p == 0])
print('numbers up to 120 crossed out first by 7:', [n for n in range(2, 121) if spf[n] == 7])

print('\n== Worked problems (reference pass, Nov 2026)')
import math as _math


def _is_prime(n):
    return n > 1 and all(n % k for k in range(2, _math.isqrt(n) + 1))


assert all((p * p + 2) % 3 == 0 and not _is_prime(p * p + 2) for p in range(5, 20000) if _is_prime(p))
print('p^2 + 2 is a multiple of 3 and composite for every prime 3 < p < 20000: True; 5^2 + 2 =', 27, '= 3 * 9; 7^2 + 2 = 51 = 3 *', 51 // 3,
      '; 3^2 + 2 = 11 prime:', _is_prime(11))
assert all((b * c) % p == 0 and (b % p == 0 or c % p == 0) for p in (2, 3, 5, 7, 11) for a in range(-2 * p, 3 * p, p)
           for b in range(-15, 16) for c in range(-15, 16) if (a + b * c) % p == 0)
print('p | a and p | a + bc imply p | b or p | c, checked for p <= 11: True')
for p in range(2, 400):
    has_property = all(_math.gcd(a, p) == 1 or a % p == 0 for a in range(-2 * p, 2 * p + 1))
    assert has_property == _is_prime(p), p
print('for 1 < p < 400: (gcd(a, p) = 1 or p | a for all a) holds exactly for the primes: True; gcd(4, 6) =', _math.gcd(4, 6))
# n-th roots of primes: a^n = p * b^n has no solution in positive integers (searched for small values).
assert not [(p, n, a, b) for p in (2, 3, 5, 7) for n in (2, 3, 4) for b in range(1, 300) for a in range(1, 600)
            if a ** n == p * b ** n]
print('a^n = p * b^n has no solution with p in {2,3,5,7}, n in {2,3,4}, b < 300, a < 600: True')
