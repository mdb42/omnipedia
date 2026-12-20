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
    from cranfield import STOP
    n_rel = sum(1 for q in QUERIES for g in QRELS[q].values() if g > 0)
    print(f'{N} documents, {len(QUERIES)} queries with relevant documents, {n_rel} relevant pairs')
    print(f'distinct terms per document: min {min(UNIQUE.values())}, median {statistics.median(UNIQUE.values())}, '
          f'mean {PIVOT_UNIQUE:.2f}, max {max(UNIQUE.values())}; mean lnc length {PIVOT_COS:.2f}')
    assert N == 1400 and len(QUERIES) == 225 and n_rel == 1612 and len(STOP) == 33
    assert round(PIVOT_COS, 2) == 9.31
    med, prel, pret = bins()
    print('\nbin  median-distinct  P(rel)  P(ret, cosine top 10)')
    for b in range(len(med)):
        print(f'{b + 1:3d} {med[b]:8.1f} {prel[b]:8.3f} {pret[b]:8.3f}')
    # cosine: shortest bin 11.5% retrieved against 6.6% relevant; longest 4.4% against 8.3%
    assert len(med) == 14 and med[0] == 26.0 and med[-1] == 131.5
    assert round(prel[0], 3) == 0.066 and round(pret[0], 3) == 0.115
    assert round(prel[-1], 3) == 0.083 and round(pret[-1], 3) == 0.044
    odd = [q for q in QUERIES if int(q) % 2 == 1]
    even = [q for q in QUERIES if int(q) % 2 == 0]
    cos_all, cos_odd, cos_even = mean_ap(QUERIES), mean_ap(odd), mean_ap(even)
    print(f'\nMAP lnc.ltc cosine: all {cos_all:.4f}, odd {cos_odd:.4f}, even {cos_even:.4f}')
    assert round(cos_all, 4) == 0.2941 and round(cos_even, 4) == 0.2937 and round(cos_all, 3) == 0.294
    found = {}
    for mode, grid in [('cosine', [x / 20 for x in range(0, 21)]), ('unique', [x / 20 for x in range(0, 21)])]:
        print(f'\npivoted {mode}: slope, MAP odd, MAP even, MAP all')
        best = best_all = None
        for s in grid:
            mo, me, ma = mean_ap(odd, mode, s), mean_ap(even, mode, s), mean_ap(QUERIES, mode, s)
            print(f'  {s:.2f} {mo:.4f} {me:.4f} {ma:.4f}')
            if best is None or mo > best[1]:
                best = (s, mo, me)
            if best_all is None or ma > best_all[1]:
                best_all = (s, ma)
        print(f'  best slope on odd queries: {best[0]:.2f}; on even queries MAP {best[2]:.4f} '
              f'vs cosine {cos_even:.4f} ({100 * (best[2] / cos_even - 1):+.1f}%); '
              f'best slope on all queries: {best_all[0]:.2f}, MAP {best_all[1]:.4f} '
              f'({100 * (best_all[1] / cos_all - 1):+.1f}%)')
        found[mode] = (best, best_all)
    (b_c, ball_c), (b_u, _) = found['cosine'], found['unique']
    # pivoted cosine: slope 0.50 on odd queries, 0.297 against 0.294 on even (about 1%);
    # slope 0.60 on all queries, 0.306 against 0.294 (about 4%)
    assert b_c[0] == 0.50 and round(b_c[2], 4) == 0.2971 and round(b_c[2], 3) == 0.297
    assert round(100 * (b_c[2] / cos_even - 1)) == 1
    assert ball_c[0] == 0.60 and round(ball_c[1], 4) == 0.3057 and round(ball_c[1], 3) == 0.306
    assert round(100 * (ball_c[1] / cos_all - 1)) == 4
    # pivoted unique: slope 0.30 on odd queries, 0.292 on even, below cosine's 0.294
    assert b_u[0] == 0.30 and round(b_u[2], 4) == 0.2922 and round(b_u[2], 3) == 0.292 and b_u[2] < cos_even
    for mode, s in [('cosine', 0.5), ('cosine', 0.7), ('unique', 0.25)]:
        _, _, pr = bins(mode, s)
        print(f'\nbins, pivoted {mode} s={s}:', ' '.join(f'{x:.3f}' for x in pr))
        if (mode, s) == ('cosine', 0.5):
            # slope 0.5 reverses the gaps: first bin 5.1% against 6.6%, longest 12.9% against 8.3%
            assert round(pr[0], 3) == 0.051 and round(pr[-1], 3) == 0.129
        if (mode, s) == ('cosine', 0.7):
            assert round(pr[-1], 3) == 0.087          # longest bin 8.7% against 8.3%


if __name__ == '__main__':
    main()
