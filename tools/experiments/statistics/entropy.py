"""Numbers for the library article `entropy` (Information Theory unit, statistics collection).

Data: the Tiny Shakespeare text (whole file, 1,115,394 characters; see infotheory.shakespeare()).
Every number the article shows is recomputed here, asserted, and searched for on the page.

Sections
  1. Surprisal and entropy of a character; bits and nats; the bounds
  2. Joint and conditional entropy of adjacent characters; the chain rule; contexts
  3. Functions and grouping (case folding; four classes of characters)
  4. Concavity (the text as a mixture of its first 90% and last 10%)
  5. Shannon's uniqueness theorem: the steps of the proof checked on small cases
  6. The plug-in estimate of conditional entropy on shuffled text (30 seeds: 0..29; median and IQR)
  7. Worked problems

Run (system Python 3.13 or the repository environment, 3.11; standard library only; about 5 minutes,
nearly all of it section 6):
    python tools/experiments/statistics/entropy.py
"""
import math
import random
import statistics
import sys
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import infotheory as it  # noqa: E402

page = it.Page('entropy')
chk = page.chk
E = math.e
close = lambda a, b, tol=1e-9: abs(a - b) <= tol  # noqa: E731

text = it.shakespeare()
n = len(text)
uni = Counter(text)
V = len(uni)
assert (n, V) == (1115394, 65)

# ---------------------------------------------------------------- 1. surprisal and entropy
print('== 1. Surprisal and entropy')
for ch, cnt, share, bits in ((' ', '169,892', '15.23', '2.71'), ('e', '94,611', '8.48', '3.56'),
                             ('t', '67,009', '6.01', '4.06'), ('q', '609', '0.05', '10.84'),
                             ('Z', '198', '0.02', '12.46'), ('$', '1', '0.00', '20.09')):
    c = uni[ch]
    assert f'{c:,}' == cnt
    chk(100 * c / n, share)
    chk(-math.log2(c / n), bits)
    print(f'  {ch!r}: count {c}, share {100 * c / n:.4f}%, surprisal {-math.log2(c / n):.4f} bits')
assert uni.most_common(3) == [(' ', 169892), ('e', 94611), ('t', 67009)]
assert uni['$'] == 1 and min(uni.values()) == 1 and sum(1 for v in uni.values() if v == 1) == 1
H_bits, H_nats = it.entropy(uni, 2), it.entropy(uni, E)
chk(H_bits, '4.7794'); chk(H_bits, '4.78'); chk(H_nats, '3.3128')
chk(math.log2(V), '6.0224'); chk(math.log2(V), '6.02'); chk(math.log(V), '4.1744')
assert close(H_bits * math.log(2), H_nats, 1e-12)
chk(1 / math.log(2), '1.4427'); chk(math.log(2), '0.6931')
chk(2 ** H_bits, '27.46'); chk(H_bits / math.log2(V), '0.794')
chk(math.log2(V) - H_bits, '1.2430')
# contributions p * surprisal: the space contributes most; the dollar sign almost nothing
contrib = {c: -uni[c] / n * math.log2(uni[c] / n) for c in uni}
assert max(contrib, key=contrib.get) == ' '
chk(contrib[' '], '0.41'); chk(0.1523 * 2.71, '0.41'); chk(contrib['$'], '0.00002')
# entropy as the expectation of the surprisal over the text itself
assert close(-math.fsum(math.log2(uni[c] / n) for c in text) / n, H_bits, 1e-9)
print(f'  H = {H_bits:.6f} bits = {H_nats:.6f} nats; log2 65 = {math.log2(V):.6f}; 2^H = {2 ** H_bits:.4f}')

# ---------------------------------------------------------------- 2. joint and conditional entropy
print('== 2. Adjacent characters')
pairs = Counter(zip(text[:-1], text[1:]))
assert sum(pairs.values()) == n - 1 == 1115393 and len(pairs) == 1403
J = it.joint_entropies(pairs, 2)
chk(J['HX'], '4.7794'); chk(J['HY'], '4.7793'); chk(J['HXY'], '8.3177'); chk(J['HY_X'], '3.5383')
chk(J['HX'] + J['HY'] - J['HXY'], '1.2410')
assert close(J['HX'] + J['HY_X'], J['HXY'], 1e-9) and close(J['HY'] + J['HX_Y'], J['HXY'], 1e-9)
assert J['HY_X'] < J['HY'] and J['HXY'] < J['HX'] + J['HY']
chk(it.joint_entropies(pairs, E)['HY_X'], '2.4526')
print('  ', {k: round(v, 6) for k, v in J.items()})
first = it.marginal(pairs, 0)
rows = {}
for (a, b), v in pairs.items():
    rows.setdefault(a, {})[b] = v
ctx = {a: it.entropy(r, 2) for a, r in rows.items()}
# H(X2 | X1) is the weighted average of the per-context entropies
assert close(math.fsum(first[a] / (n - 1) * ctx[a] for a in sorted(ctx)), J['HY_X'], 1e-9)
top = max(ctx, key=ctx.get)
assert top == ' ' and all(h < J['HY'] for h in ctx.values())
for ch, cnt, h in ((' ', '169,892', '4.528'), ('\n', '39,999', '4.390'), ('e', '94,611', '3.801'),
                   ('.', '7,885', '0.674'), (':', '10,316', '0.642'), ('q', '609', '0.000')):
    assert f'{first[ch]:,}' == cnt, (ch, first[ch])
    chk(ctx[ch], h)
    print(f'  after {ch!r}: {first[ch]} times, entropy of the next character {ctx[ch]:.4f} bits')
assert rows['q'] == {'u': 609}
assert sum(1 for h in ctx.values() if h == 0) == 3 and {a for a, h in ctx.items() if h == 0} == {'q', '3', '$'}

# blocks of k characters: H(X1..Xk) and its increments H(Xk | X1..Xk-1)
blocks = {}


def block_entropies(s, kmax):
    out = []
    for k in range(1, kmax + 1):
        out.append(it.entropy(Counter(s[i:i + k] for i in range(len(s) - k + 1)), 2))
    return out


Hk = block_entropies(text, 5)
inc = [Hk[0]] + [Hk[k] - Hk[k - 1] for k in range(1, 5)]
for k, (hb, hi) in enumerate(zip(('4.7794', '8.3177', '11.0697', '13.2307', '14.9979'),
                                 ('4.7794', '3.5383', '2.7520', '2.1610', '1.7672')), start=1):
    chk(Hk[k - 1], hb); chk(inc[k - 1], hi)
    print(f'  k = {k}: H(block) {Hk[k - 1]:.4f} bits, increment {inc[k - 1]:.4f}')
assert all(inc[k] < inc[k - 1] for k in range(1, 5))
assert len(Counter(text[i:i + 5] for i in range(n - 4))) == 141021

# ---------------------------------------------------------------- 3. functions and grouping
print('== 3. Functions and grouping')
low = Counter(text.lower())
assert len(low) == 39
H_low = it.entropy(low, 2)
chk(H_low, '4.4219'); chk(H_bits - H_low, '0.3574')
# H(X | g(X)) from its own definition: average over the folded character of the entropy of the case
h_case = math.fsum(low[c] / n * it.entropy({x: uni[x] for x in {c, c.upper()} if x in uni}, 2) for c in sorted(low))
assert close(h_case, H_bits - H_low, 1e-9)


def cls(c):
    return 'lower' if c.islower() else 'upper' if c.isupper() else 'space' if c in ' \n' else 'punct'


groups = Counter()
for c, v in uni.items():
    groups[cls(c)] += v
H_groups = it.entropy(groups, 2)
chk(H_groups, '1.3319')
inside = 0.0
want = {'lower': ('26', '762,324', '0.6835', '4.1705', '2.8504'), 'space': ('2', '209,892', '0.1882', '0.7027', '0.1322'),
        'upper': ('26', '88,754', '0.0796', '4.2664', '0.3395'), 'punct': ('11', '54,424', '0.0488', '2.5692', '0.1254')}
parts = []
for g in ('lower', 'space', 'upper', 'punct'):
    sub = {c: v for c, v in uni.items() if cls(c) == g}
    h = it.entropy(sub, 2)
    w = groups[g] / n
    size, cnt, share, hh, prod = want[g]
    assert str(len(sub)) == size and f'{groups[g]:,}' == cnt
    chk(w, share); chk(h, hh); chk(w * h, prod)
    parts.append(w * h)
    print(f'  {g}: {len(sub)} characters, share {w:.4f}, entropy within {h:.4f} bits, product {w * h:.4f}')
inside = math.fsum(parts)
chk(inside, '3.4474')
assert close(H_groups + inside, H_bits, 1e-9)
assert sorted(c for c in uni if cls(c) == 'punct') == sorted("!$&',-.3:;?")

# ---------------------------------------------------------------- 4. concavity
print('== 4. Concavity')
ntr = int(0.9 * n)
tr, va = Counter(text[:ntr]), Counter(text[ntr:])
assert (ntr, n - ntr) == (1003854, 111540) and len(va) == 61
lam = ntr / n
Htr, Hva = it.entropy(tr, E), it.entropy(va, E)
chk(Htr, '3.3091'); chk(Hva, '3.3373'); chk(lam * Htr + (1 - lam) * Hva, '3.3119'); chk(lam, '0.9000')
gap = H_nats - (lam * Htr + (1 - lam) * Hva)
chk(gap, '0.0009')
assert close(gap, lam * it.kl(tr, uni, E) + (1 - lam) * it.kl(va, uni, E), 1e-9) and gap > 0
print(f'  H(train) {Htr:.4f}, H(val) {Hva:.4f}, weighted {lam * Htr + (1 - lam) * Hva:.4f}, H(whole) {H_nats:.4f}, gap {gap:.6f} nats')

# ---------------------------------------------------------------- 5. the uniqueness theorem on small cases
print('== 5. Uniqueness theorem: steps checked')


def Hf(p):
    """Entropy in bits of a tuple of Fractions."""
    return -math.fsum(float(x) * math.log2(float(x)) for x in p if x)


# grouping axiom for -sum p log p: every split of a random distribution into consecutive groups
rnd = random.Random(645)
for _ in range(2000):
    k = rnd.randint(2, 7)
    w = [rnd.randint(1, 9) for _ in range(k)]
    p = [Fr(x, sum(w)) for x in w]
    cut = sorted(rnd.sample(range(1, k), rnd.randint(1, k - 1)))
    grp = [p[a:b] for a, b in zip([0] + cut, cut + [k])]
    tot = [sum(g) for g in grp]
    rhs = Hf(tot) + math.fsum(float(t) * Hf([x / t for x in g]) for g, t in zip(grp, tot))
    assert close(Hf(p), rhs, 1e-12)
# A(mn) = A(m) + A(n) and the sandwich s^m <= t^n < s^(m+1)
for s, t, nn in ((2, 3, 10), (2, 3, 1000), (3, 10, 500), (7, 2, 200)):
    m = int(nn * math.log(t) / math.log(s))
    assert s ** m <= t ** nn < s ** (m + 1)
    assert abs(m / nn - math.log(t) / math.log(s)) < 1 / nn
assert 2 ** 15 <= 3 ** 10 < 2 ** 16      # the example in the text: m = 15 for s = 2, t = 3, n = 10
chk(math.log(3) / math.log(2), '1.585')
# the rational step: H(1/2, 1/3, 1/6) from A(6) - sum p_i A(n_i) with n = (3, 2, 1)
val = math.log2(6) - (Fr(1, 2) * math.log2(3) + Fr(1, 3) * math.log2(2))
assert close(val, Hf([Fr(1, 2), Fr(1, 3), Fr(1, 6)]), 1e-12)
# |x ln x| <= 2 sqrt(x) on (0, 1]
assert all(abs(x * math.log(x)) <= 2 * math.sqrt(x) for x in (10.0 ** -j for j in range(0, 300, 3)))
print('  grouping identity on 2,000 random distributions; sandwich; rational step; x ln x bound')

# ---------------------------------------------------------------- 6. plug-in conditional entropy on shuffled text
print('== 6. Shuffled text, 30 seeds')
SEEDS = range(30)
sh = []
for seed in SEEDS:
    L = list(text)
    random.Random(seed).shuffle(L)
    hk = block_entropies(''.join(L), 5)
    sh.append([hk[0]] + [hk[k] - hk[k - 1] for k in range(1, 5)])


def med_iqr(xs):
    """Median and quartiles with the linear interpolation of numpy.percentile."""
    xs = sorted(xs)

    def q(f):
        pos = f * (len(xs) - 1)
        lo = int(pos)
        return xs[lo] if lo + 1 == len(xs) else xs[lo] + (pos - lo) * (xs[lo + 1] - xs[lo])
    return q(0.5), q(0.25), q(0.75)


assert close(med_iqr([float(i) for i in range(30)])[0], statistics.median(range(30)))
want6 = [('4.7794', '4.7794', '4.7794'), ('4.7768', '4.7768', '4.7769'), ('4.6841', '4.6839', '4.6844'),
         ('3.7990', '3.7981', '3.8000'), ('1.7017', '1.7013', '1.7021')]
for k in range(5):
    m, q1, q3 = med_iqr([r[k] for r in sh])
    print(f'  k = {k + 1}: text {inc[k]:.4f}; shuffled median {m:.4f}, IQR {q1:.4f} to {q3:.4f}')
    for v, s in zip((m, q1, q3), want6[k]):
        chk(v, s)
# the first-order entropy is unchanged by shuffling; the higher increments fall although the characters
# of a shuffled text are (nearly) independent
assert all(close(r[0], H_bits, 1e-9) for r in sh)
assert all(r[4] < r[3] < r[2] < r[1] < r[0] for r in sh)
chk(H_bits - med_iqr([r[1] for r in sh])[0], '0.0025')
chk(H_bits - med_iqr([r[3] for r in sh])[0], '0.98')          # "a drop of nearly a bit" at k = 4
# blocks that occur exactly once, in the first shuffle and in the text
L0 = list(text)
random.Random(0).shuffle(L0)
s0 = ''.join(L0)


def once(s, k):
    """(share of distinct blocks of k that occur once, share of positions lying in such a block), percent."""
    c = Counter(s[i:i + k] for i in range(len(s) - k + 1))
    ones = sum(1 for v in c.values() if v == 1)
    return 100 * ones / len(c), 100 * ones / (len(s) - k + 1)


for s, k, a, b in ((s0, 5, '90.3', '77.8'), (text, 5, None, '5.6')):
    d, p = once(s, k)
    if a:
        chk(d, a)
    chk(p, b)
    print(f'  blocks of {k} occurring once: {d:.1f}% of distinct blocks, {p:.1f}% of positions')


def prefix_once(s, k):
    """Share (percent) of the positions of blocks of k whose first k - 1 characters occur exactly once
    as the start of a block of k: there the plug-in conditional distribution is a single observed successor."""
    pre = Counter(s[i:i + k - 1] for i in range(len(s) - k + 1))
    return 100 * sum(1 for v in pre.values() if v == 1) / (len(s) - k + 1)


for s, k, shown in ((s0, 5, '29.6'), (s0, 4, '2.6'), (text, 5, '1.4')):
    v = prefix_once(s, k)
    chk(v, shown)
    print(f'  k = {k}: {v:.2f}% of positions have a context seen once')
chk(H_bits - med_iqr([r[2] for r in sh])[0], '0.095'); assert 65 ** 2 == 4225 and 65 ** 3 == 274625
assert 65 ** 5 > 10 ** 9
chk(math.log2(n), '20.09')
# at k = 5 the shuffled text's increment is within 0.07 bits of the real text's
chk(inc[4] - med_iqr([r[4] for r in sh])[0], '0.0655')

# ---------------------------------------------------------------- 7. worked problems
print('== 7. Worked problems')
# Problem 1: Shannon's decomposition
p = [Fr(1, 2), Fr(1, 3), Fr(1, 6)]
direct = Hf(p)
two = Hf([Fr(1, 2), Fr(1, 2)]) + 0.5 * Hf([Fr(2, 3), Fr(1, 3)])
assert close(direct, two, 1e-12)
chk(direct, '1.4591'); chk(Hf([Fr(2, 3), Fr(1, 3)]), '0.9183')
chk(0.5 * math.log2(2), '0.5000'); chk(math.log2(3) / 3, '0.5283'); chk(math.log2(6) / 6, '0.4308')
assert close(direct, 2 / 3 + math.log2(3) / 2, 1e-12)
chk(math.log2(3), '1.5850')
# Problem 2: the binary entropy function
Hb = lambda th: 0.0 if th in (0, 1) else -th * math.log2(th) - (1 - th) * math.log2(1 - th)  # noqa: E731
assert Hb(0.5) == 1.0 and all(close(Hb(x), Hb(1 - x), 1e-12) for x in (0.1, 0.25, 0.4))
for th in (0.05, 0.2, 0.5, 0.7):
    d = (Hb(th + 1e-6) - Hb(th - 1e-6)) / 2e-6
    assert close(d, math.log2((1 - th) / th), 1e-6)
chk(Hb(433 / 7769), '0.3103'); chk(433 / 7769, '0.0557')
lo_, hi_ = 0.01, 0.5                       # the root of Hb(theta) = 1/2 below 1/2, by bisection (Hb increases there)
for _ in range(100):
    mid_ = (lo_ + hi_) / 2
    lo_, hi_ = (mid_, hi_) if Hb(mid_) < 0.5 else (lo_, mid_)
chk(lo_, '0.1100'); chk(1 - lo_, '0.8900'); assert close(Hb(lo_), 0.5, 1e-12) and close(Hb(1 - lo_), 0.5, 1e-12)
chk(Hb(7 / 23), '0.8865')
# the example "one observation can raise the entropy": the wheat table of the feature selection article
# (227 of the 243 stories with the term and 206 of the 7,526 without it are about grain)
chk(Hb(227 / 243), '0.3502'); chk(Hb(206 / 7526), '0.1810'); chk((243 * Hb(227 / 243) + 7526 * Hb(206 / 7526)) / 7769, '0.1863')
assert Hb(227 / 243) > Hb(433 / 7769) > (243 * Hb(227 / 243) + 7526 * Hb(206 / 7526)) / 7769 and 227 + 206 == 433
# Problem 3: the geometric distribution
for th in (Fr(1, 2), Fr(1, 6), Fr(1, 10)):
    t = float(th)
    series = -math.fsum((1 - t) ** (k - 1) * t * ((k - 1) * math.log2(1 - t) + math.log2(t)) for k in range(1, 4000))
    assert close(series, Hb(t) / t, 1e-9), (series, Hb(t) / t)
chk(Hb(1 / 6) / (1 / 6), '3.9001'); chk(Hb(1 / 6), '0.6500'); chk(Hb(0.5) / 0.5, '2.0000')
chk(math.log2(6), '2.5850')
# Problem 4: three characters
tri = Counter(text[i:i + 3] for i in range(n - 2))
assert len(tri) == 11556
chk(it.entropy(tri, 2), '11.0697'); chk(inc[0] + inc[1] + inc[2], '11.0697')
chk(3 * H_bits, '14.3381'); chk(3 * H_bits - Hk[2], '3.2684'); chk(Hk[2] / 3, '3.6899')
page.done()
print('all checks passed')
