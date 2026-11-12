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
    print('bounds from the article: merge 701,000 / 602,000; binary',
          round(100_000 * math.log2(500_000) + 1_000 * math.log2(100_000)),
          round(1_000 * math.log2(100_000) + 1_000 * math.log2(500_000)))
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
    for x, y in cnf:
        fx, fy = len(post[x]), len(post[y])
        clause[(x, y)] = post[x] | post[y]
        print(f'  {x} {fx}, {y} {fy}: sum {fx + fy}, independence {fx + fy - fx * fy / n_docs:.0f}, '
              f'actual {len(clause[(x, y)])}')
    order = sorted(cnf, key=lambda c: len(post[c[0]]) + len(post[c[1]]))
    cur = clause[order[0]]
    print('  plan by summed estimate:', ' then '.join(f'({x} OR {y})' for x, y in order))
    for c in order[1:]:
        cur = cur & clause[c]
        print(f'    after ({c[0]} OR {c[1]}): {len(cur)}')
