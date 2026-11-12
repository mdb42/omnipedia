"""Every computed example in the wiki article "The RSA Cryptosystem"
(app/content/wiki/rsa-cryptosystem.md). Plain Python, no randomness.

The key uses our own small primes p = 43, q = 71 and e = 13 (not the course's, the
textbook's or the original paper's examples). Real keys use primes of hundreds of digits.

Run with the system Python:
    python tools/experiments/abstract-algebra/rsa-cryptosystem.py
"""
from math import gcd, isqrt, log


def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def extended_gcd_rows(a, b):
    """Rows (r_i, s_i, t_i, q_i) with r_i = a*s_i + b*t_i, as in the units article."""
    r, s, t, q = [a, b], [1, 0], [0, 1], [None]
    while r[-1] != 0:
        qi = r[-2] // r[-1]
        q.append(qi)
        r.append(r[-2] - qi * r[-1])
        s.append(s[-2] - qi * s[-1])
        t.append(t[-2] - qi * t[-1])
    q.append(None)
    return list(zip(r, s, t, q))


def square_and_multiply(m, e, n):
    """Repeated squaring: the table of m^(2^i) mod n, and the product over the 1 bits of e."""
    table, x, i = [], m % n, 0
    while (1 << i) <= e:
        table.append((1 << i, x))
        x = x * x % n
        i += 1
    used = [(k, v) for k, v in table if e & k]
    result = 1
    for _, v in used:
        result = result * v % n
    return table, used, result


p, q, e = 43, 71, 13
n, k = p * q, (p - 1) * (q - 1)
print('== Key generation')
print(f'  p = {p}, q = {q} (both prime: {is_prime(p) and is_prime(q)})')
print(f'  n = {n}, k = (p-1)(q-1) = {k}')
print(f'  gcd(e, k) = gcd({e}, {k}) = {gcd(e, k)}')
rows = extended_gcd_rows(k, e)
for i, (r, s, t, qq) in enumerate(rows):
    print(f'  i={i}: r={r}, s={s}, t={t}' + (f', q={qq}' if qq is not None else ''))
r, s, t, _ = rows[-2]
d = t % k
print(f'  1 = {k}*({s}) + {e}*({t}) -> d = {d}; e*d = {e * d} = {k}*{e * d // k} + {e * d % k}')
print('  pow(e, -1, k) =', pow(e, -1, k))
L = (p - 1) * (q - 1) // gcd(p - 1, q - 1)
print(f'  lcm(p-1, q-1) = {L}; d mod lcm = {d % L}; e * (d mod lcm) mod lcm = {e * (d % L) % L}')
print(f'  phi(n) by counting = {sum(1 for a in range(1, n + 1) if gcd(a, n) == 1)}')

print('\n== Encrypt M = 2026')
M = 2026
table, used, C = square_and_multiply(M, e, n)
print(f'  e = {e} = {bin(e)}')
for kk, v in table:
    print(f'    M^{kk} = {v}')
print('  used:', used, '-> C =', C, '; pow check:', pow(M, e, n))
x8, x4, x1 = dict(table)[8], dict(table)[4], dict(table)[1]
print(f'  {x8}*{x4} = {x8 * x4} = {x8 * x4 % n} mod n; times {x1}: {(x8 * x4 % n) * x1} = {(x8 * x4 % n) * x1 % n} mod n')
print('  squarings:', [(v, v * v, v * v % n) for _, v in table])

print('\n== Decrypt C')
table, used, Mback = square_and_multiply(C, d, n)
print(f'  d = {d} = {bin(d)}; squarings {len(table) - 1}, multiplications {len(used) - 1}')
for kk, v in table:
    print(f'    C^{kk} = {v}')
print('  C^d mod n =', Mback)
print('  decryption, prime by prime:')
for r_ in (p, q):
    print(f'    mod {r_}: C = {C % r_}, d mod {r_ - 1} = {d % (r_ - 1)}, '
          f'C^(d mod {r_ - 1}) = {pow(C % r_, d % (r_ - 1), r_)}, M mod {r_} = {M % r_}')
print('  2^27 mod 71 via squares:', [(2 ** (2 ** i)) % 71 for i in range(5)], '->', pow(2, 27, 71))
print('  33^13 mod 43 via squares:', [pow(33, 2 ** i, 43) for i in range(4)], '->', pow(33, 13, 43))
cands = [x for x in range(n) if x % p == M % p and x % q == M % q]
print('  numbers below n with those remainders:', cands)

print('\n== M^(ed) = M for every M mod n (including multiples of p and q)')
print('  all M in 0..n-1:', all(pow(m, e * d, n) == m for m in range(n)))
print('  with d mod lcm:', all(pow(m, e * (d % L), n) == m for m in range(n)))
bad = [m for m in range(n) if gcd(m, n) > 1]
print('  messages sharing a factor with n:', len(bad), '= p + q - 1 =', p + q - 1)
M2 = 30 * q
C2 = pow(M2, e, n)
print(f'  M = {M2} = 30*{q}: C = {C2}, C^d = {pow(C2, d, n)}; mod {q}: M = {M2 % q}, C = {C2 % q}')
print(f'    mod {p}: M = {M2 % p}, M^(ed) = {pow(M2, e * d, p)}')
print('  Euler alone fails? gcd(2130, n) =', gcd(M2, n), '; 2130^k mod n =', pow(M2, k, n))
print('  all (p, q, e) with p != q primes < 60 and every M:',
      all(pow(m, e_ * pow(e_, -1, (a - 1) * (b - 1)), a * b) == m
          for a in range(2, 60) if is_prime(a) for b in range(2, 60) if is_prime(b) and b != a
          for e_ in (3, 5, 7, 11, 13) if gcd(e_, (a - 1) * (b - 1)) == 1
          for m in range(a * b)))
print('  fraction of messages sharing a factor:', len(bad) / n, '; 1/p + 1/q - 1/n =', 1 / p + 1 / q - 1 / n)

print('\n== Squarefree is needed: n = 25')
for (ee, dd, kk) in ((3, 11, 16), (3, 7, 20)):
    print(f'  e={ee}, d={dd}, ed mod {kk} = {ee * dd % kk}: 5^(ed) mod 25 = {pow(5, ee * dd, 25)};'
          f' failures: {[m for m in range(25) if pow(m, ee * dd, 25) != m]}')

print('\n== Signature on 1729')
S = pow(1729, d, n)
print(f'  S = 1729^d mod n = {S}; S^e mod n = {pow(S, e, n)}')
print('  1730^d =', pow(1730, d, n), '(a different signature)')

print('\n== The permutation M -> M^e')
img = [pow(m, e, n) for m in range(n)]
print('  bijection:', sorted(img) == list(range(n)))
fixed = [m for m in range(n) if img[m] == m]
print('  fixed points:', len(fixed), fixed[:12],
      '; formula (1+gcd(e-1,p-1))(1+gcd(e-1,q-1)) =', (1 + gcd(e - 1, p - 1)) * (1 + gcd(e - 1, q - 1)))

print('\n== Recovering p and q from n and k')
spq = n - k + 1
disc = spq * spq - 4 * n
print(f'  p + q = n - k + 1 = {spq}; (p+q)^2 - 4n = {spq * spq} - {4 * n} = {disc}; sqrt = {isqrt(disc)}')
print(f'  p, q = {(spq - isqrt(disc)) // 2}, {(spq + isqrt(disc)) // 2}')

print('\n== Recovering p and q from d (the multiple of phi argument), small check')
mult = e * d - 1
print('  ed - 1 =', mult, '= k *', mult // k)
s_, t_ = 0, mult
while t_ % 2 == 0:
    s_, t_ = s_ + 1, t_ // 2
print(f'  ed - 1 = 2^{s_} * {t_}')
for a in (2, 3, 5):
    seq = [pow(a, t_, n)]
    for _ in range(s_):
        seq.append(seq[-1] * seq[-1] % n)
    hit = [x for x in seq if x not in (1, n - 1) and x * x % n == 1]
    print(f'  a={a}: {seq}; nontrivial sqrt of 1: {hit}; gcd: {[gcd(h - 1, n) for h in hit]}')

print('\n== Determinism: a guessed message can be confirmed')
print('  encrypt guesses 2025, 2026, 2027:', [pow(g, e, n) for g in (2025, 2026, 2027)], '; C =', C)

print('\n== Small messages with e = 3')
nn = 1000003 * 1000033
print('  n =', nn, '; 7^3 =', 343, ' < n, so C = 343 and the cube root recovers 7')

print('\n== Prime density for key sizes')
for bits in (512, 1024):
    print(f'  {bits}-bit numbers: ln(2^{bits}) = {bits * log(2):.1f}; odd candidates about {bits * log(2) / 2:.0f}')

print('\n== Diffie-Hellman with q = 101, alpha = 2')
qq, al = 101, 2
o = next(kk for kk in range(1, qq) if pow(al, kk, qq) == 1)
print('  order of 2 mod 101 =', o)
XA, XB = 13, 21
YA, YB = pow(al, XA, qq), pow(al, XB, qq)
print(f'  X_A = {XA}, Y_A = 2^{XA} = {YA}; X_B = {XB}, Y_B = 2^{XB} = {YB}')
print(f'  Y_B^X_A = {pow(YB, XA, qq)}, Y_A^X_B = {pow(YA, XB, qq)}, 2^(X_A X_B) = {pow(al, XA * XB, qq)}')
print('  log of Y_A by search:', next(x for x in range(1, qq) if pow(al, x, qq) == YA))

print('\n== Check-your-understanding numbers (pedagogical pass)')
for ee in (11, 14, 15):
    print(f'  gcd({ee}, {k}) = {gcd(ee, k)}')
print('  even e: gcd with k always >= 2 since k is even:', k % 2 == 0)
print('  1^13 mod n =', pow(1, e, n), '; (n-1)^13 mod n =', pow(n - 1, e, n), '; 0^13 =', pow(0, e, n))
print('  2130 decrypts:', pow(pow(2130, e, n), d, n))
