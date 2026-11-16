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

print('\n== Worked problems (reference pass, Nov 2026)')
from math import lcm as _lcm


def _power_steps(m, ex, mod, squares, partials, label):
    """Check a repeated-squaring computation: the listed squares m^(2^i) and partial products."""
    sq = [m % mod]
    while 2 ** len(sq) <= ex:
        sq.append(sq[-1] * sq[-1] % mod)
    assert sq == squares, (label, sq)
    used = [sq[i] for i in range(len(sq) - 1, -1, -1) if ex >> i & 1]
    acc, got = used[0], []
    for v in used[1:]:
        acc = acc * v % mod
        got.append(acc)
    assert got == partials, (label, got)
    assert acc == pow(m, ex, mod)
    print(f'  {label}: squares {sq}, partial products {got}, result {acc}')
    return acc


_n, _e, _d = 3053, 13, 1357
assert _power_steps(1280, 1357, _n, [1280, 1992, 2217, 2812, 74, 2423, 10, 100, 841, 2038, 1364],
                    [2249, 1119, 2038, 2859, 2026], 'decrypt 1280^1357 mod 3053') == 2026
assert 1280 == 29 * 43 + 33 and 1280 == 18 * 71 + 2 and 1357 % 42 == 13 and 1357 % 70 == 27
assert (1089 % 43, 196 % 43, 576 % 43, 408 % 43, 693 % 43) == (14, 24, 17, 21, 5)
assert _power_steps(33, 13, 43, [33, 14, 24, 17], [21, 5], '33^13 mod 43') == 5
assert (256 % 71, 1849 % 71, 129 % 71, 232 % 71) == (43, 3, 58, 19)
assert _power_steps(2, 27, 71, [2, 4, 16, 43, 3], [58, 19, 38], '2^27 mod 71') == 38
assert 2026 == 47 * 43 + 5 == 28 * 71 + 38
assert [m for m in range(_n) if m % 43 == 5 and m % 71 == 38] == [2026]
print('  2026 = 47*43 + 5 = 28*71 + 38, the only number below 3053 with these remainders')
# key generation edge cases
_primes = [x for x in range(2, 60) if is_prime(x)]
for _p in _primes:
    for _q in _primes:
        if _p < _q:
            _k = (_p - 1) * (_q - 1)
            assert _k % 2 == 0
            if (_p, _q) == (2, 3):
                assert _k == 2 and not [x for x in range(2, _k) if gcd(x, _k) == 1]
            else:
                assert _k >= 4 and gcd(_k - 1, _k) == 1 and 1 < _k - 1 < _k
print('  phi(pq) is even; phi = 2 only for n = 6; otherwise phi >= 4 and e = phi - 1 is allowed (primes < 60): True')
# a message sharing a factor with n
assert 2130 == 30 * 71 and 497 == 7 * 71 and pow(2130, 2940, _n) == 1420
assert _power_steps(2130, 13, _n, [2130, 142, 1846, 568], [1349, 497], 'encrypt 2130^13 mod 3053') == 497
assert _power_steps(497, 1357, _n, [497, 2769, 1278, 2982, 1988, 1562, 497, 2769, 1278, 2982, 1988],
                    [568, 1420, 2982, 852, 2130], 'decrypt 497^1357 mod 3053') == 2130
assert sum(1 for m in range(_n) if gcd(m, _n) > 1) == 43 + 71 - 1 == 113
# encryption is a permutation; decryption recovers every message
assert sorted(pow(m, _e, _n) for m in range(_n)) == list(range(_n))
assert all(pow(pow(m, _e, _n), _d, _n) == m for m in range(_n))
print('  encryption with (3053, 13) is a permutation and 1357 decrypts all 3053 messages: True')
# signature on 1729 and its verification
assert _power_steps(1729, 1357, _n, [1729, 554, 1616, 1141, 1303, 341, 267, 1070, 25, 625, 2894],
                    [2131, 1119, 625, 2510, 1477], 'sign 1729^1357 mod 3053') == 1477
assert _power_steps(1477, 13, _n, [1477, 1687, 573, 1658], [551, 1729], 'verify 1477^13 mod 3053') == 1729
# guessing the message
assert _power_steps(2025, 13, _n, [2025, 446, 471, 2025], [1239, 2462], 'encrypt 2025') == 2462
assert _power_steps(2027, 13, _n, [2027, 2444, 1468, 2659], [1678, 264], 'encrypt 2027') == 264

# Problem 1: p = 13, q = 17, e = 19
_p, _q, _e1 = 13, 17, 19
_n1, _k1 = _p * _q, (_p - 1) * (_q - 1)
assert is_prime(_p) and is_prime(_q) and _n1 == 221 and _k1 == 192 == 2 ** 6 * 3
assert sum(1 for a in range(1, _n1 + 1) if gcd(a, _n1) == 1) == _k1
assert sum(1 for m in range(_n1) if gcd(m, _n1) > 1) == 13 + 17 - 1 == 29
assert 192 == 19 * 10 + 2 and 19 == 2 * 9 + 1 and 2 == 1 * 2 + 0
_rows = extended_gcd_rows(192, 19)
print('  Problem 1(c): rows (r, s, t, q) for 192 and 19:', _rows)
assert [r[:3] for r in _rows] == [(192, 1, 0), (19, 0, 1), (2, 1, -10), (1, -9, 91), (0, 19, -192)]
assert [r[3] for r in _rows] == [None, 10, 9, 2, None]
assert all(r == 192 * s + 19 * t for r, s, t, _ in _rows)
assert 192 * (-9) + 19 * 91 == 1 and 19 * 91 == 1729 and 192 * 9 == 1728 and gcd(19, 192) == 1
_d1 = 91
assert [x for x in range(1, _k1) if _e1 * x % _k1 == 1] == [_d1]
assert _lcm(12, 16) == 48 and 91 % 48 == 43 and 19 * 43 == 817 == 17 * 48 + 1 and 817 == 4 * 192 + 49
_works = [x for x in range(1, 400) if all(pow(pow(m, _e1, _n1), x, _n1) == m for m in range(_n1))]
assert _works == [x for x in range(1, 400) if x % 48 == 43]
print('  Problem 1(d): d = 91; the exponents below 400 that decrypt every message:', _works)
_o2 = next(j for j in range(1, 13) if pow(2, j, 13) == 1)
_o3 = next(j for j in range(1, 17) if pow(3, j, 17) == 1)
assert (_o2, _o3) == (12, 16)
assert _power_steps(2, 19, _n1, [2, 4, 16, 35, 120], [38, 76], 'Problem 1(e) 2^19 mod 221') == 76
assert 256 == 221 + 35 and 1225 == 5 * 221 + 120 and 480 == 2 * 221 + 38
assert 91 == 64 + 16 + 8 + 2 + 1
assert (5776, 900, 14400, 3600, 4864) == (26 * 221 + 30, 4 * 221 + 16, 65 * 221 + 35, 16 * 221 + 64, 22 * 221 + 2)
assert _power_steps(76, 91, _n1, [76, 30, 16, 35, 120, 35, 120], [35, 120, 64, 2],
                    'Problem 1(f) 76^91 mod 221') == 2
assert 76 == 5 * 13 + 11 == 4 * 17 + 8 and 91 % 12 == 7 and 91 % 16 == 11
assert (121 % 13, 16 % 13, 132 % 13) == (4, 3, 2) and 132 == 10 * 13 + 2
assert _power_steps(11, 7, 13, [11, 4, 3], [12, 2], '11^7 mod 13') == 2
assert (64 % 17, 169 % 17, 256 % 17, 104 % 17) == (13, 16, 1, 2) and 104 == 6 * 17 + 2
assert _power_steps(8, 11, 17, [8, 13, 16, 1], [13, 2], '8^11 mod 17') == 2
assert all(pow(m, _e1 * _d1, _n1) == m for m in range(_n1))
print('  Problem 1: n = 221, k = 192, d = 91, 2 -> 76 -> 2; M^(19*91) = M mod 221 for all 221 messages: True')
# review: hypotheses for reducing exponents
assert 1280 % 71 != 0 and 76 % 17 != 0 and 221 % 13 == 0 and 221 % 17 == 0
print('  71 does not divide 1280; 17 does not divide 76; 13 and 17 divide 221: True')
