"""Numbers for the Library article introduction-to-artificial-intelligence.

Written for the review pass (Nov 2026); the article had no script before. Two worked problems:
1. Turing's forecast as a statistical test: the interrogator's rate of correct identification p
   after five minutes, with Turing's bar at p = 0.7 (Turing, 1950, section 6). Exact one-sided
   binomial tests of H0: p = 0.7 against p > 0.7: the smallest number of games n, and the critical
   count, at which a test at level 0.05 has power 0.8 when the true rate is 0.8 (and 0.75); the
   normal-approximation formula beside the exact answer.
2. The combinatorial explosion and alpha-beta pruning: the number of leaves a full minimax search
   examines (b^d) against the minimal tree of Knuth and Moore (1975), b^ceil(d/2) + b^floor(d/2) - 1,
   checked by running alpha-beta, with leaf evaluations counted, on random game trees whose moves are
   ordered best first, and on the same trees in random order (seeded; 30 trees per size).

Run: python tools/experiments/data-science/introduction-to-artificial-intelligence.py   (seconds)
"""
import math
import random
from decimal import Decimal, ROUND_HALF_UP
from statistics import NormalDist

from scipy.stats import binom


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


print('== Review pass (Nov 2026)')
# ---------------------------------------------------------------- 1. Turing's 70 per cent
print('Problem 1: games needed to show an interrogator beats 70% (alpha 0.05 one-sided, power 0.8)')
P0 = 0.7


def exact_n(p1, alpha=0.05, power=0.8, nmax=3000):
    for n in range(1, nmax):
        c = int(binom.ppf(1 - alpha, n, P0)) + 1          # reject when correct >= c
        while binom.sf(c - 1, n, P0) > alpha:
            c += 1
        if binom.sf(c - 1, n, p1) >= power:
            return n, c, binom.sf(c - 1, n, P0), binom.sf(c - 1, n, p1)
    return None


za, zb = NormalDist().inv_cdf(0.95), NormalDist().inv_cdf(0.8)
res1 = {}
for p1 in (0.8, 0.75):
    n, c, size, pw = exact_n(p1)
    approx = ((za * math.sqrt(P0 * (1 - P0)) + zb * math.sqrt(p1 * (1 - p1))) / (p1 - P0)) ** 2
    res1[p1] = (n, c, size, pw, approx)
    print(f'  true rate {p1}: exact n = {n} (reject if at least {c} correct; size {size:.4f}, power {pw:.4f}); '
          f'normal approximation {approx:.1f}')

# a single interrogator's 5-minute games, 10 of them: what a 7 out of 10 says

print('  10 games at a true 70%: 95% of interrogators score between', int(binom.ppf(0.025, 10, 0.7)), 'and', int(binom.ppf(0.975, 10, 0.7)))

# ---------------------------------------------------------------- 2. alpha-beta
print('Problem 2: leaves examined by minimax and by alpha-beta')


def minimal(b, d):
    return b ** math.ceil(d / 2) + b ** (d // 2) - 1


def build(b, d, rng):
    if d == 0:
        return rng.random()
    return [build(b, d - 1, rng) for _ in range(b)]


def value(node, maxing):
    if not isinstance(node, list):
        return node
    vals = [value(ch, not maxing) for ch in node]
    return max(vals) if maxing else min(vals)


def order_best_first(node, maxing):
    if not isinstance(node, list):
        return node
    kids = [order_best_first(ch, not maxing) for ch in node]
    kids.sort(key=lambda ch: value(ch, not maxing), reverse=maxing)
    return kids


def alphabeta(node, maxing, a, b_, count):
    if not isinstance(node, list):
        count[0] += 1
        return node
    if maxing:
        v = -math.inf
        for ch in node:
            v = max(v, alphabeta(ch, False, a, b_, count))
            a = max(a, v)
            if a >= b_:
                break
        return v
    v = math.inf
    for ch in node:
        v = min(v, alphabeta(ch, True, a, b_, count))
        b_ = min(b_, v)
        if a >= b_:
            break
    return v


res2 = {}
for b, d in ((2, 3), (3, 4), (4, 5), (5, 4), (6, 4)):
    best, rand = [], []
    for s in range(30):
        rng = random.Random(1000 * b + 10 * d + s)
        t = build(b, d, rng)
        v = value(t, True)
        cnt = [0]
        assert alphabeta(order_best_first(t, True), True, -math.inf, math.inf, cnt) == v
        best.append(cnt[0])
        cnt = [0]
        assert alphabeta(t, True, -math.inf, math.inf, cnt) == v
        rand.append(cnt[0])
    res2[(b, d)] = (b ** d, minimal(b, d), set(best), sorted(rand)[15], (sorted(rand)[14] + sorted(rand)[15]) / 2)
    print(f'  b={b} d={d}: full {b ** d}, minimal formula {minimal(b, d)}, best-first alpha-beta {sorted(set(best))}, '
          f'random order median {sorted(rand)[14]}-{sorted(rand)[15]}')
    assert set(best) == {minimal(b, d)}
for b, d in ((30, 8), (30, 4)):
    print(f'  b={b} d={d}: full {b ** d:,}, minimal {minimal(b, d):,}, ratio {b ** d / minimal(b, d):,.0f}')
res2[(30, 8)] = (30 ** 8, minimal(30, 8))

# ---------------------------------------------------------------- asserts
assert res1[0.8][0] == 119 and res1[0.8][1] == 92
assert res1[0.75][0] == 501
assert 30 ** 8 == 656_100_000_000 and minimal(30, 8) == 1_619_999
assert (int(binom.ppf(0.025, 10, 0.7)), int(binom.ppf(0.975, 10, 0.7))) == (4, 10)
assert rnd(res1[0.8][2], 4) == 0.0478 and rnd(res1[0.8][3], 4) == 0.8036 and rnd(res1[0.8][4], 1) == 118.9
assert res1[0.75][1] == 368 and rnd(res1[0.75][4], 1) == 500.1
assert [res2[k][1] for k in ((2, 3), (3, 4), (4, 5), (5, 4), (6, 4))] == [5, 17, 79, 49, 71]
assert [res2[k][3] for k in ((3, 4), (4, 5), (6, 4))] == [44, 365, 406]
# medians of the 30 random-order counts (the mean of the two middle values), as shown on the page
assert [res2[k][4] for k in ((2, 3), (3, 4), (4, 5), (5, 4), (6, 4))] == [6.5, 44, 364, 231.5, 405.5]
# one interrogator, 10 games at a true 70%: P(X >= 4) = 0.989
assert rnd(binom.sf(3, 10, 0.7), 3) == 0.989
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
from pathlib import Path  # noqa: E402
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'introduction-to-artificial-intelligence.md').read_text(encoding='utf-8')
for _s in ['exact answer is 501 games', 'the first $n$ with power at least 0.8 is 119', 'rejecting at 92 or more correct (size 0.0478, power 0.8036)', '= 118.9', 'probability 0.989', '| 2, 3 | 8 | 5 | 5 | 6.5 |', '| 3, 4 | 81 | 17 | 17 | 44 |', '| 4, 5 | 1,024 | 79 | 79 | 364 |', '| 5, 4 | 625 | 49 | 49 | 231.5 |', '| 6, 4 | 1,296 | 71 | 71 | 405.5 |', '1{,}619{,}999', '405,000']:
    assert _s in _page, _s
print('Page strings checked.')
