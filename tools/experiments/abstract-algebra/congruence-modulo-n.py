"""Every computed example in the wiki article "Congruence Modulo n"
(app/content/wiki/congruence-modulo-n.md). Plain Python, no randomness.

Run with the system Python:
    python tools/experiments/abstract-algebra/congruence-modulo-n.py
"""
import datetime
from math import gcd


def cong(a, b, n):
    return (a - b) % n == 0


DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

print('== Calendar: 1 January 2026 and later dates')
d0 = datetime.date(2026, 1, 1)
print('  1 Jan 2026 is a', DAYS[d0.weekday()])
for d in (datetime.date(2026, 12, 25), datetime.date(2027, 1, 1), datetime.date(2028, 1, 1), datetime.date(2029, 1, 1)):
    gap = (d - d0).days
    print(f'  {d}: {gap} days later, {gap} = 7*{gap // 7} + {gap % 7}, a {DAYS[d.weekday()]}')

print('\n== Definition examples')
for a, b, n in ((47, 5, 7), (-16, 5, 7), (100, 2, 7), (47, 12, 11), (365, 1, 7), (1729, 1, 12), (1729, 1001, 7)):
    print(f'  {a} = {b} (mod {n})? {cong(a, b, n)}; {a} - {b} = {a - b}' + (f' = {n}*{(a - b) // n}' if cong(a, b, n) else f', remainder {(a - b) % n}'))
print('  1729 = 7*13*19 and 1001 = 7*11*13, so both are 0 mod 7 and mod 13:',
      1729 % 7, 1001 % 7, 1729 % 13, 1001 % 13)

print('\n== Products: a = b + nk, c = d + nl  =>  ac = bd + n(bl + dk + nkl)')
a, b, c, d, n = 47, 5, 30, 2, 7
print(f'  a={a}, b={b}, c={c}, d={d}, n={n}: ac={a*c}, bd={b*d}, ac-bd={a*c-b*d} = 7*{(a*c-b*d)//7}')
print('  proof identity with k=6, l=4: 5*2 + 7*(5*4 + 2*6 + 7*6*4) =', 5*2 + 7*(5*4 + 2*6 + 7*6*4))
ok = all(cong(a * c, b * d, n) and cong(a + c, b + d, n)
         for n in range(1, 13) for a in range(-15, 16) for b in range(-15, 16) if cong(a, b, n)
         for c in range(-15, 16) for d in range(-15, 16) if cong(c, d, n))
print('  exhaustive check n<=12, |a|,|b|,|c|,|d|<=15:', ok)

print('\n== Cancellation fails and when it holds')
print('  6*5 = 30, 6*2 = 12 mod 18:', 30 % 18, 12 % 18, '; 5 = 2 mod 18?', cong(5, 2, 18), '; 5 = 2 mod 3?', cong(5, 2, 3), '; gcd(6, 18) =', gcd(6, 18))
print('  7*11 = 77 and 7*29 = 203 mod 18:', 77 % 18, 203 % 18, '; 11 = 29 mod 18?', cong(11, 29, 18))
# general rule: ab = ac (mod n) iff b = c (mod n / gcd(a, n))
ok = all(cong(a * b, a * c, n) == cong(b, c, n // gcd(a, n))
         for n in range(1, 31) for a in range(1, 31) for b in range(0, 31) for c in range(0, 31))
print('  ab=ac (mod n) <=> b=c (mod n/gcd(a,n)) for 1<=n,a<=30, 0<=b,c<=30:', ok)

print('\n== Congruence classes')
for n, r in ((7, 3), (7, 5)):
    print(f'  [{r}] mod {n}:', [x for x in range(-20, 30) if cong(x, r, n)])
print('  [47] = [5] = [-16] mod 7:', 47 % 7, 5 % 7, -16 % 7)
print('  least absolute residues mod 7 of 0..6:', [r if r <= 3 else r - 7 for r in range(7)])
print('  least absolute residues mod 12 of 0..11:', [r if r <= 6 else r - 12 for r in range(12)])

print('\n== A googol days after a Thursday')
print('  10 mod 7 =', 10 % 7, '; powers of 3 mod 7:', [pow(3, k, 7) for k in range(1, 13)])
print('  100 = 6*16 + 4; 3^4 = 81 =', 81 % 7, 'mod 7')
print('  10^100 mod 7 directly:', pow(10, 100, 7), ' from the full integer:', 10 ** 100 % 7)
print('  Thursday + 4 days =', DAYS[(3 + 4) % 7])

print('\n== Casting out nines and elevens')
x, y = 31415, 27183
p = x * y
print(f'  {x} * {y} = {p}')
ds = lambda m: sum(int(ch) for ch in str(m))
alt = lambda m: sum((-1) ** i * int(ch) for i, ch in enumerate(reversed(str(m))))
print(f'  digit sums: {ds(x)}, {ds(y)}, {ds(p)}; mod 9: {x % 9}, {y % 9}, {p % 9}; product of residues {x % 9 * y % 9} = {(x % 9) * (y % 9) % 9} mod 9')
print(f'  alternating sums: {alt(x)}, {alt(y)}, {alt(p)}; mod 11: {x % 11}, {y % 11}, {p % 11}; product of residues {(x % 11) * (y % 11)} = {(x % 11) * (y % 11) % 11} mod 11')
wrong = int(str(p)[:3] + str(p)[4] + str(p)[3] + str(p)[5:])
print(f'  wrong answer with two adjacent digits swapped: {wrong}; mod 9 {wrong % 9}, mod 11 {wrong % 11}, alt sum {alt(wrong)}')
wrong2 = p + 9 * 1000
print(f'  wrong by 9000: {wrong2}; mod 9 {wrong2 % 9}, mod 11 {wrong2 % 11}')
print('  10^k mod 9 and mod 11 for k=0..5:', [pow(10, k, 9) for k in range(6)], [pow(10, k, 11) for k in range(6)])
for m in (x, y, p):
    assert m % 9 == ds(m) % 9 and m % 11 == alt(m) % 11

print('\n== A polynomial with no integer roots: f(x) = x^3 + 7x + 9')
f = lambda t: t ** 3 + 7 * t + 9
print('  f(0), f(1) mod 2:', f(0) % 2, f(1) % 2, '; f(x) mod 2 for x=-5..5:', [f(t) % 2 for t in range(-5, 6)])
print('  values f(-3..3):', [f(t) for t in range(-3, 4)])
print('  mod 3: f(0),f(1),f(2) =', [f(t) % 3 for t in range(3)])

print('\n== Exactly n classes: no two of 0..n-1 congruent, every integer congruent to one')
print('  checked n<=50:', all(len({x % n for x in range(-200, 200)}) == n for n in range(1, 51)))

print('\n== Checks added in the November 2026 pedagogical pass')
evens = [0, 2, 4, 6, 8, 10, 12]
print('  residues of 0, 2, ..., 12 mod 7:', [e % 7 for e in evens], '; complete system:', sorted(e % 7 for e in evens) == list(range(7)))
print('  reducing the exponent mod 7 instead: 100 mod 7 =', 100 % 7, '; 3^2 mod 7 =', pow(3, 2, 7), '; true 3^100 mod 7 =', pow(3, 100, 7))
digits = str(p)
caught = []
for i in range(len(digits) - 1):
    if digits[i] != digits[i + 1]:
        sw = digits[:i] + digits[i + 1] + digits[i] + digits[i + 2:]
        caught.append(int(sw) % 11 != p % 11)
print('  adjacent swaps of different digits in', p, ':', len(caught), 'swaps, all caught mod 11:', all(caught))
print('  every adjacent swap of two different digits changes the residue mod 11 (all 2-digit pairs):',
      all((10 * a + b - (10 * b + a)) % 11 != 0 for a in range(10) for b in range(10) if a != b))
print('  91a = 91b (mod 1729): gcd(91, 1729) =', gcd(91, 1729), '; 1729/91 =', 1729 // 91)
print('  check on a = 1, b = 20 (20 = 1 mod 19):', (91 * 1 - 91 * 20) % 1729 == 0, '; a = 1, b = 2:', (91 * 1 - 91 * 2) % 1729 == 0)

print('\n== Worked problems (reference pass, Nov 2026)')
# Problem 1: the class [2] modulo 5
six = [2 + 5 * k for k in (-2, -1, 0, 1, 2, 3)]
assert six == [-8, -3, 2, 7, 12, 17] and all((x - 2) % 5 == 0 for x in six)
assert [x - 2 for x in six] == [-10, -5, 0, 5, 10, 15]
assert [x for x in range(-13, 23) if x % 5 == 2] == [-13, -8, -3, 2, 7, 12, 17, 22]
print('  [2] mod 5: six elements', six, '; elements from -13 to 22:', [x for x in range(-13, 23) if x % 5 == 2])
# Problem 2: x^2 - 7x + 12 = 0 (mod 7)
f = lambda x: x * x - 7 * x + 12
print('  r, r^2, -7r, f(r), f(r) mod 7:')
for r in range(7):
    print('   ', r, r * r, -7 * r, f(r), f(r) % 7)
assert [f(r) for r in range(7)] == [12, 6, 2, 0, 0, 2, 6]
assert [f(r) % 7 for r in range(7)] == [5, 6, 2, 0, 0, 2, 6]
assert [r * r % 7 for r in range(7)] == [0, 1, 4, 2, 2, 4, 1]
assert all((f(x) % 7 == 0) == (x % 7 in (3, 4)) for x in range(-500, 501))
assert all((f(x) - (x * x + 5)) % 7 == 0 and ((x * x + 5) % 7 == 0) == (x * x % 7 == 2) for x in range(-500, 501))
assert all(f(x) == (x - 3) * (x - 4) for x in range(-50, 51)) and 6 * 3 % 18 == 0 and 6 % 18 and 3 % 18
print('  solutions for -500 <= x <= 500 are exactly x = 3, 4 mod 7: True; f(x) = x^2 + 5 = (x-3)(x-4): True')
# Proof steps written out in the pass
assert all((a % 2) != ((a + 7) % 2) for a in range(-50, 51))
assert all((k * a - k * b) % n == 0 for n in range(1, 13) for a in range(-15, 16) for b in range(-15, 16)
           if (a - b) % n == 0 for k in range(-6, 7))
assert all(2 * (a - b) % 11 != 0 and -18 <= 2 * (a - b) <= 18 for a in range(10) for b in range(10) if a != b)
assert 100 % 7 == 2 and pow(3, 2, 7) == 2 and pow(3, 100, 7) == 4
assert all(((0 * a - 0 * b) % n == 0) and ((a - b) % 1 == 0) for n in range(1, 10) for a in range(5) for b in range(5))
print('  a and a + 7 have opposite parity; ka = kb; swap change 2(d_i - d_j) never a multiple of 11; c = 0 case: True')
