"""Index elimination on Cranfield: skip low-IDF query terms and measure what it saves and costs.

Term-at-a-time lnc.ltc scoring of all 225 queries. For each IDF threshold, query terms whose
IDF (log10 N/df) is below it are skipped. Reported, as medians over queries and as totals:
accumulators created, postings read, overlap of the top 10 with the exact top 10, and MAP.
No randomness.
"""
import collections
import math
import statistics

from cranfield import average_precision, load

DOCS, QUERIES, QRELS = load()
N = len(DOCS)
POST = collections.defaultdict(dict)
for d, terms in DOCS.items():
    for t, c in collections.Counter(terms).items():
        POST[t][d] = c
DF = {t: len(p) for t, p in POST.items()}
LNC_LEN = {d: math.sqrt(sum((1 + math.log10(x)) ** 2 for x in collections.Counter(t).values())) or 1.0
           for d, t in DOCS.items()}


def score(q, min_idf=0.0):
    qtf = collections.Counter(t for t in q if t in POST)
    w = {t: (1 + math.log10(c)) * math.log10(N / DF[t]) for t, c in qtf.items()}
    norm = math.sqrt(sum(x * x for x in w.values())) or 1.0
    acc, read = collections.defaultdict(float), 0
    for t, wq in w.items():
        if math.log10(N / DF[t]) < min_idf:
            continue
        for d, c in POST[t].items():
            acc[d] += (1 + math.log10(c)) / LNC_LEN[d] * wq / norm
            read += 1
    return sorted(acc, key=lambda d: (-acc[d], int(d))), len(acc), read


def main():
    exact = {q: score(t)[0] for q, t in QUERIES.items()}
    print(f'{N} documents, {len(QUERIES)} queries; median query length '
          f'{statistics.median(len(set(t)) for t in QUERIES.values())} distinct terms')
    print('min idf | median accumulators | total postings read | median top-10 overlap | MAP')
    for th in (0.0, 0.5, 0.75, 1.0, 1.25, 1.5):
        accs, reads, overlap, aps = [], 0, [], []
        for q, t in QUERIES.items():
            r, a, n = score(t, th)
            accs.append(a)
            reads += n
            overlap.append(len(set(r[:10]) & set(exact[q][:10])))
            aps.append(average_precision(r[:1000], QRELS.get(q, {})))
        print(f'  {th:4.2f} | {statistics.median(accs):6.0f} | {reads:7d} | {statistics.median(overlap):4.1f} '
              f'(mean {statistics.mean(overlap):.2f}) | {statistics.mean(aps):.4f}')
    print('idf of a term in a fraction f of documents: f=1/3 ->', f'{math.log10(3):.3f}',
          ' f=1/10 -> 1.000, f=1/30 ->', f'{math.log10(30):.3f}')


if __name__ == '__main__':
    main()
