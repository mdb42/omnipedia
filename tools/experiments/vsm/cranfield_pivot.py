"""Singhal, Buckley and Mitra's (1996) length analysis, repeated on Cranfield.

1. Rank every query with lnc.ltc cosine scoring.
2. Sort the 1,400 documents by length (number of distinct terms), cut them into 14 bins of
   100, and compare P(D in bin | D relevant), over all (query, relevant document) pairs,
   with P(D in bin | D retrieved), over the top K documents retrieved for every query.
3. Replace the cosine divisor |V(d)| by (1 - s) * pivot + s * |V(d)| (pivoted cosine,
   pivot = mean |V(d)|), and by (1 - s) * pivot + s * (distinct terms) with Lnu document
   weights (pivoted unique, pivot = mean distinct terms), and sweep the slope s.
   The slope is chosen on the odd-numbered queries and evaluated on the even-numbered ones.

No randomness. Prints the tables used in tf-idf-variants; tools/figures/tf-idf-variants.py
imports bins() for the figure.
"""
import collections
import math
import statistics

from cranfield import average_precision, load

DOCS, QUERIES, QRELS = load()
QUERIES = {q: t for q, t in QUERIES.items() if any(g > 0 for g in QRELS.get(q, {}).values())}
N = len(DOCS)
POST = collections.defaultdict(dict)
for d, terms in DOCS.items():
    for t, c in collections.Counter(terms).items():
        POST[t][d] = c
DF = {t: len(p) for t, p in POST.items()}
TF = {d: collections.Counter(t) for d, t in DOCS.items()}
UNIQUE = {d: len(c) for d, c in TF.items()}
LNC_LEN = {d: math.sqrt(sum((1 + math.log10(x)) ** 2 for x in c.values())) or 1.0 for d, c in TF.items()}
AVG_TF = {d: (sum(c.values()) / len(c)) if c else 1.0 for d, c in TF.items()}
PIVOT_COS = statistics.mean(LNC_LEN.values())
PIVOT_UNIQUE = statistics.mean(UNIQUE.values())
K = 10


def rank(q, mode='cosine', s=1.0):
    qtf = collections.Counter(t for t in q if t in POST)
    w = {t: (1 + math.log10(c)) * math.log10(N / DF[t]) for t, c in qtf.items()}
    norm = math.sqrt(sum(x * x for x in w.values())) or 1.0
    sc = collections.defaultdict(float)
    for t, wq in w.items():
        for d, c in POST[t].items():
            if mode == 'unique':
                wd = (1 + math.log10(c)) / (1 + math.log10(AVG_TF[d]))
                div = (1 - s) * PIVOT_UNIQUE + s * UNIQUE[d]
            else:
                wd = 1 + math.log10(c)
                div = (1 - s) * PIVOT_COS + s * LNC_LEN[d]
            sc[d] += wd / div * wq / norm
    return sorted(sc, key=lambda d: (-sc[d], int(d)))


def mean_ap(qids, mode='cosine', s=1.0):
    return statistics.mean(average_precision(rank(QUERIES[q], mode, s)[:1000], QRELS[q]) for q in qids)


def bins(mode='cosine', s=1.0, nbins=14):
    """Median distinct terms per bin, P(bin | relevant), P(bin | retrieved in top K)."""
    order = sorted(DOCS, key=lambda d: (UNIQUE[d], int(d)))
    size = N // nbins
    which = {d: min(i // size, nbins - 1) for i, d in enumerate(order)}
    med = [statistics.median(UNIQUE[d] for d in order[b * size:(b + 1) * size]) for b in range(nbins)]
    rel = [0] * nbins
    ret = [0] * nbins
    for q in QUERIES:
        for d, g in QRELS[q].items():
            if g > 0 and d in which:
                rel[which[d]] += 1
        for d in rank(QUERIES[q], mode, s)[:K]:
            ret[which[d]] += 1
    return med, [x / sum(rel) for x in rel], [x / sum(ret) for x in ret]


def main():
    print(f'{N} documents, {len(QUERIES)} queries with relevant documents, '
          f'{sum(1 for q in QUERIES for g in QRELS[q].values() if g > 0)} relevant pairs')
    print(f'distinct terms per document: min {min(UNIQUE.values())}, median {statistics.median(UNIQUE.values())}, '
          f'mean {PIVOT_UNIQUE:.2f}, max {max(UNIQUE.values())}; mean lnc length {PIVOT_COS:.2f}')
    med, prel, pret = bins()
    print('\nbin  median-distinct  P(rel)  P(ret, cosine top 10)')
    for b in range(len(med)):
        print(f'{b + 1:3d} {med[b]:8.1f} {prel[b]:8.3f} {pret[b]:8.3f}')
    odd = [q for q in QUERIES if int(q) % 2 == 1]
    even = [q for q in QUERIES if int(q) % 2 == 0]
    print(f'\nMAP lnc.ltc cosine: all {mean_ap(QUERIES):.4f}, odd {mean_ap(odd):.4f}, even {mean_ap(even):.4f}')
    for mode, grid in [('cosine', [x / 20 for x in range(0, 21)]), ('unique', [x / 20 for x in range(0, 21)])]:
        print(f'\npivoted {mode}: slope, MAP odd, MAP even, MAP all')
        best = None
        for s in grid:
            mo, me, ma = mean_ap(odd, mode, s), mean_ap(even, mode, s), mean_ap(QUERIES, mode, s)
            print(f'  {s:.2f} {mo:.4f} {me:.4f} {ma:.4f}')
            if best is None or mo > best[1]:
                best = (s, mo, me)
        print(f'  best slope on odd queries: {best[0]:.2f}; on even queries MAP {best[2]:.4f} '
              f'vs cosine {mean_ap(even):.4f} ({100 * (best[2] / mean_ap(even) - 1):+.1f}%)')
    for mode, s in [('cosine', 0.7), ('unique', 0.25)]:
        med, prel, pret = bins(mode, s)
        print(f'\nbins, pivoted {mode} s={s}:', ' '.join(f'{x:.3f}' for x in pret))


if __name__ == '__main__':
    main()
