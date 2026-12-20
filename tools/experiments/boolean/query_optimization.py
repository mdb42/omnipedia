"""Evaluation plans for a three-term conjunction (boolean-query-optimization article).

Terms a, b, c with document frequencies 1,000, 100,000 and 500,000 in a collection of
N = 1,000,000 documents, each term's documents drawn independently and uniformly at random.
For each plan, the intermediate and final result sizes and the measured cost of the plan with
the linear merge, binary search and galloping search (counting as in postings_intersection.py).
30 seeded runs; median and IQR.

Run: python query_optimization.py
"""
import math

import numpy as np

from postings_intersection import merge_count_np, search_and

N = 1_000_000
DF = {'a': 1_000, 'b': 100_000, 'c': 500_000}
PLANS = [('a', 'b', 'c'), ('a', 'c', 'b'), ('b', 'c', 'a')]


def run_plan(lists, plan, method):
    first, second, third = (lists[t] for t in plan)
    cost = 0
    sizes = []
    cur = first
    for nxt in (second, third):
        short, long = (cur, nxt) if len(cur) <= len(nxt) else (nxt, cur)
        if method == 'merge':
            cost += merge_count_np(short, long) if len(short) and len(long) else 0
        else:
            cost += search_and(short.tolist(), long.tolist(), gallop=(method == 'gallop'))[1]
        cur = np.intersect1d(cur, nxt, assume_unique=True)
        sizes.append(cur.size)
        if cur.size == 0:
            break
    return cost, sizes


if __name__ == '__main__':
    print('expected sizes under independence: '
          f'|a&b| = {DF["a"] * DF["b"] / N:.0f}, |a&c| = {DF["a"] * DF["c"] / N:.0f}, '
          f'|b&c| = {DF["b"] * DF["c"] / N:.0f}, |a&b&c| = {DF["a"] * DF["b"] * DF["c"] / N ** 2:.0f}')
    acc = {(p, m): [] for p in PLANS for m in ('merge', 'binary', 'gallop')}
    sizes = {p: [] for p in PLANS}
    for seed in range(30):
        rng = np.random.default_rng(seed)
        lists = {t: np.sort(rng.choice(N, size=df, replace=False)) for t, df in DF.items()}
        for p in PLANS:
            for m in ('merge', 'binary', 'gallop'):
                c, s = run_plan(lists, p, m)
                acc[(p, m)].append(c)
            sizes[p].append(s)
    for p in PLANS:
        s = np.array(sizes[p])
        print(f'plan ({p[0]} & {p[1]}) & {p[2]}: intermediate median {np.median(s[:, 0]):.0f} '
              f'[{np.percentile(s[:, 0], 25):.0f}-{np.percentile(s[:, 0], 75):.0f}], final median {np.median(s[:, 1]):.0f} '
              f'[{np.percentile(s[:, 1], 25):.0f}-{np.percentile(s[:, 1], 75):.0f}]')
        for m in ('merge', 'binary', 'gallop'):
            v = acc[(p, m)]
            print(f'    {m:6s} median {np.median(v):>11,.0f}  IQR {np.percentile(v, 25):,.0f}-{np.percentile(v, 75):,.0f}')
    # medians and quartiles quoted on the article
    med = {(p, m): round(float(np.median(acc[(p, m)]))) for p in PLANS for m in ('merge', 'binary', 'gallop')}
    assert [med[(p, m)] for p in PLANS for m in ('merge', 'binary', 'gallop')] == [
        598_260, 17_082, 15_117, 600_315, 25_182, 24_576, 600_906, 1_784_374, 464_593]
    assert [(round(float(np.median(np.array(sizes[p])[:, 0]))), round(float(np.median(np.array(sizes[p])[:, 1]))))
            for p in PLANS] == [(104, 51), (498, 51), (49_972, 51)]
    quart = max(abs(np.percentile(v, q) - np.median(v)) / np.median(v) for v in acc.values() for q in (25, 75))
    print(f'largest quartile distance from its median: {quart:.2%}')
    assert quart < 0.012
    ab, bc = ('a', 'b', 'c'), ('b', 'c', 'a')
    ratio_bin = med[(bc, 'binary')] / med[(ab, 'binary')]
    ratio_gal = med[(bc, 'binary')] / med[(bc, 'gallop')]
    print(f'worst/rarest-first binary {ratio_bin:.1f}; rarest-first binary / its bound '
          f'{med[(ab, "binary")] / 35_541:.2f}; binary/galloping for (b & c) & a {ratio_gal:.2f}')
    assert round(ratio_bin) == 104 and round(med[(ab, 'binary')] / 35_541, 2) == 0.48 and round(ratio_gal, 2) == 3.84
    assert all(595_000 < med[(p, 'merge')] < 605_000 for p in PLANS)
    assert (DF['a'] * DF['b'] / N, DF['a'] * DF['c'] / N, DF['b'] * DF['c'] / N, DF['a'] * DF['b'] * DF['c'] / N ** 2) \
        == (100, 500, 50_000, 50)
    print('bounds from the article: merge 701,000 / 602,000; binary',
          round(100_000 * math.log2(500_000) + 1_000 * math.log2(100_000)),
          round(1_000 * math.log2(100_000) + 1_000 * math.log2(500_000)))
    print('ratio of the two binary bounds:', round((100_000 * math.log2(500_000) + 1_000 * math.log2(100_000))
                                                   / (1_000 * math.log2(100_000) + 1_000 * math.log2(500_000)), 1))
    assert round((100_000 * math.log2(500_000) + 1_000 * math.log2(100_000))
                 / (1_000 * math.log2(100_000) + 1_000 * math.log2(500_000)), 1) == 53.7
    # the a & c & b plan's binary bound
    print('binary bound for (a & c) & b:', round(1_000 * math.log2(500_000) + 1_000 * math.log2(100_000)))

    # A conjunctive-normal-form query on Cranfield (tokenized as in phrase_queries.py: lowercase
    # [a-z0-9]+ runs, no stemming, so singular and plural are separate terms).
    from phrase_queries import cranfield
    docs = cranfield()
    n_docs = len(docs)
    post = {}
    for d, toks in enumerate(docs):
        for w in set(toks):
            post.setdefault(w, set()).add(d)
    cnf = [('wing', 'wings'), ('swept', 'sweep'), ('supersonic', 'hypersonic')]
    print(f'\nCNF on Cranfield ({n_docs} documents): '
          + ' AND '.join(f'({x} OR {y})' for x, y in cnf))
    clause = {}
    stats = {}
    for x, y in cnf:
        fx, fy = len(post[x]), len(post[y])
        clause[(x, y)] = post[x] | post[y]
        print(f'  {x} {fx}, {y} {fy}: sum {fx + fy}, independence {fx + fy - fx * fy / n_docs:.0f}, '
              f'actual {len(clause[(x, y)])}')
        both = len(post[x] & post[y])
        over = 100 * ((fx + fy) / len(clause[(x, y)]) - 1)
        print(f'    shared {both}, expected under independence {fx * fy / n_docs:.2f}; sum overestimates by {over:.0f}%')
        stats[(x, y)] = (fx, fy, fx + fy, round(fx + fy - fx * fy / n_docs), len(clause[(x, y)]), both,
                         round(fx * fy / n_docs, 2), round(over))
    assert n_docs == 1400
    assert stats == {('wing', 'wings'): (181, 124, 305, 289, 224, 81, 16.03, 36),
                     ('swept', 'sweep'): (33, 20, 53, 53, 43, 10, 0.47, 23),
                     ('supersonic', 'hypersonic'): (267, 170, 437, 405, 409, 28, 32.42, 7)}
    assert max(s[-1] for s in stats.values()) == 36
    order = sorted(cnf, key=lambda c: len(post[c[0]]) + len(post[c[1]]))
    cur = clause[order[0]]
    print('  plan by summed estimate:', ' then '.join(f'({x} OR {y})' for x, y in order))
    after = []
    for c in order[1:]:
        cur = cur & clause[c]
        print(f'    after ({c[0]} OR {c[1]}): {len(cur)}')
        after.append(len(cur))
    assert order == [('swept', 'sweep'), ('wing', 'wings'), ('supersonic', 'hypersonic')] and after == [38, 13]
    assert sorted(cnf, key=lambda c: len(clause[c])) == order
    print('\n== Reference pass (Nov 2026)')
    from postings_intersection import merge_and
    # bounds table of the article (arithmetic checks of the page's figures, not experiment outputs)
    assert (100_000 + 500_000) + (100_000 + 1_000) == 701_000 and (1_000 + 100_000) + (1_000 + 500_000) == 602_000
    assert round(100_000 * math.log2(500_000) + 1_000 * math.log2(100_000), -4) == 1_910_000
    assert round(1_000 * math.log2(100_000) + 1_000 * math.log2(500_000), -2) == 35_500
    # Factoring (A AND B) OR (A AND C) = A AND (B OR C): merge upper bounds, x + y per merge.
    def unfactored(a, b, c):
        return (a + b) + (a + c) + (min(a, b) + min(a, c))
    def factored(a, b, c):
        return (b + c) + (a + (b + c))
    print('  factoring, A rare:  ', unfactored(1_000, 100_000, 500_000), factored(1_000, 100_000, 500_000))
    print('  factoring, A common:', unfactored(500_000, 1_000, 100_000), factored(500_000, 1_000, 100_000))
    assert unfactored(1_000, 100_000, 500_000) == 604_000 and factored(1_000, 100_000, 500_000) == 1_201_000
    assert unfactored(500_000, 1_000, 100_000) == 1_202_000 and factored(500_000, 1_000, 100_000) == 702_000

    print('\n== Worked problems')
    # Problem 1: adapted from Manning, Raghavan and Schuetze (2008), Exercise 1.7, with new numbers.
    size = {'eyes': 198_725, 'kaleidoscope': 52_410, 'marmalade': 121_384, 'skies': 236_092,
            'tangerine': 38_906, 'trees': 287_341}
    clauses = [('tangerine', 'trees'), ('marmalade', 'skies'), ('kaleidoscope', 'eyes')]
    sums = {c: size[c[0]] + size[c[1]] for c in clauses}
    lows = {c: max(size[c[0]], size[c[1]]) for c in clauses}
    for c in sorted(clauses, key=sums.get):
        print(f'  ({c[0]} OR {c[1]}): between {lows[c]:,} and {sums[c]:,}')
    assert sums == {('tangerine', 'trees'): 326_247, ('marmalade', 'skies'): 357_476, ('kaleidoscope', 'eyes'): 251_135}
    assert lows == {('tangerine', 'trees'): 287_341, ('marmalade', 'skies'): 236_092, ('kaleidoscope', 'eyes'): 198_725}
    assert sorted(clauses, key=sums.get) == [('kaleidoscope', 'eyes'), ('tangerine', 'trees'), ('marmalade', 'skies')]
    assert sorted(clauses, key=lows.get) == [('kaleidoscope', 'eyes'), ('marmalade', 'skies'), ('tangerine', 'trees')]
    assert sum(size.values()) == 934_858
    # only k/e < t/t is certain; m/s's range overlaps both others
    assert sums[('kaleidoscope', 'eyes')] < lows[('tangerine', 'trees')]
    assert lows[('marmalade', 'skies')] < sums[('kaleidoscope', 'eyes')] and lows[('tangerine', 'trees')] < sums[('marmalade', 'skies')]
    # Problem 2: Exercise 1.9, a conjunction where increasing size is not the cheapest order.
    A, B, C = [1, 2, 3], [1, 2, 3, 4], [5, 6, 7, 8, 9]
    r1, n1 = merge_and(A, B)
    r2, n2 = merge_and(r1, C)
    r3, n3 = merge_and(B, C)
    print(f'  by size: A&B {r1} [{n1}], then &C {r2} [{n2}], total {n1 + n2}; B&C first: {r3} [{n3}], then stop')
    assert (r1, n1, r2, n2) == ([1, 2, 3], 3, [], 3) and (r3, n3) == ([], 4)
    # Problem 3: where to apply NOT, a AND b AND NOT c with the article's frequencies.
    n_ab = DF['a'] * DF['b'] / N
    assert n_ab == 100 and n_ab * (1 - DF['c'] / N) == 50
    late = (DF['a'] + DF['b']) + n_ab * math.log2(DF['c'])
    early = (DF['a'] + DF['c']) + (DF['a'] * (1 - DF['c'] / N) + DF['b'])
    print(f'  NOT last: {late:,.0f}; NOT first: {early:,.0f}; search for 100 in c: {n_ab * math.log2(DF["c"]):,.0f}')
    assert round(n_ab * math.log2(DF['c'])) == 1893 and round(late) == 102_893 and early == 601_500
    search_first = DF['a'] * math.log2(DF['c'])
    print(f'  NOT first, searching c for the 1,000 docIDs of a: {search_first:,.0f}')
    assert round(search_first) == 18_932
