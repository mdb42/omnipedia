"""The four-document running example of the Vector Space Model articles.

Every number in the running-example tables of tf-idf, cosine-similarity, tf-idf-variants,
computing-vector-scores, document-similarity and vector-space-model-limits comes from this
file. Run it to print the tables (values rounded as stated in the articles):

    python running_example.py

Logarithms are base 10 throughout, as in Manning, Raghavan and Schutze (2008, ch. 6).
The module is also imported by the figure scripts in tools/figures/.
"""
import heapq
import math

TERMS = ['auto', 'best', 'car', 'insurance', 'loan', 'rate']

# Term counts after text processing. d1: a headline about car insurance rates; d2: a car
# review; d3: an auto insurance page that never says "car"; d4: a longer page about car loans.
DOCS = {
    'd1': {'car': 1, 'insurance': 1, 'rate': 1},
    'd2': {'auto': 1, 'best': 2, 'car': 5},
    'd3': {'auto': 3, 'best': 1, 'insurance': 2},
    'd4': {'best': 2, 'car': 3, 'loan': 4, 'rate': 3},
}
QUERY = {'best': 1, 'car': 1, 'insurance': 1}
NAMES = list(DOCS)
N = len(DOCS)


def df(t, docs=DOCS):
    return sum(1 for d in docs.values() if d.get(t, 0) > 0)


def idf(t, docs=DOCS):
    n = df(t, docs)
    return math.log10(len(docs) / n) if n else 0.0


# ---- SMART components (Manning, Raghavan and Schutze 2008, Figure 6.15) ----

def tf_weight(letter, tf, tfmax):
    if tf <= 0:
        return 0.0
    if letter == 'n':
        return float(tf)
    if letter == 'l':
        return 1 + math.log10(tf)
    if letter == 'a':
        return 0.5 + 0.5 * tf / tfmax
    if letter == 'b':
        return 1.0
    raise ValueError(letter)


def df_weight(letter, t, docs=DOCS):
    if letter == 'n':
        return 1.0
    if letter == 't':
        return idf(t, docs)
    if letter == 'p':
        n = df(t, docs)
        return max(0.0, math.log10((len(docs) - n) / n)) if n else 0.0
    raise ValueError(letter)


def weigh(counts, scheme, docs=DOCS):
    """Weight vector {term: w} for one bag of counts under a three-letter SMART scheme."""
    tfmax = max(counts.values()) if counts else 1
    v = {t: tf_weight(scheme[0], c, tfmax) * df_weight(scheme[1], t, docs) for t, c in counts.items()}
    if scheme[2] == 'c':
        n = math.sqrt(sum(x * x for x in v.values()))
        v = {t: x / n for t, x in v.items()} if n else v
    elif scheme[2] != 'n':
        raise ValueError(scheme)
    return v


def dot(a, b):
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def length(v):
    return math.sqrt(sum(x * x for x in v.values()))


def scores(scheme, query=QUERY, docs=DOCS):
    """scheme 'ddd.qqq': score of every document for the query."""
    ds, qs = scheme.split('.')
    q = weigh(query, qs, docs)
    return {name: dot(weigh(c, ds, docs), q) for name, c in docs.items()}


def ranking(sc):
    return sorted(sc, key=lambda d: (-sc[d], d))


def cosine(a, b):
    la, lb = length(a), length(b)
    return dot(a, b) / (la * lb) if la and lb else 0.0


# ---- term-at-a-time and document-at-a-time traces (computing-vector-scores) ----

def postings(docs=DOCS):
    return {t: [(d, docs[d][t]) for d in NAMES if docs[d].get(t, 0) > 0] for t in TERMS}


def lnc_lengths(docs=DOCS):
    return {d: length(weigh(c, 'lnn', docs)) for d, c in docs.items()}


def taat_trace(query_terms, docs=DOCS):
    """Accumulators after each query term, lnc.btn as in the article's cosine_score."""
    post = postings(docs)
    acc, rows = {}, []
    for t in query_terms:
        wq = idf(t, docs)
        for d, tf in post[t]:
            acc[d] = acc.get(d, 0.0) + (1 + math.log10(tf)) * wq
        rows.append((t, wq, dict(acc)))
    return rows


def daat_trace(query_terms, k=2, docs=DOCS):
    """Document-at-a-time: score each document in docID order, keep a min-heap of size k."""
    post = postings(docs)
    lens = lnc_lengths(docs)
    cursors = {t: 0 for t in query_terms}
    heap, rows = [], []
    while True:
        cur = [post[t][cursors[t]][0] for t in query_terms if cursors[t] < len(post[t])]
        if not cur:
            break
        d = min(cur, key=NAMES.index)
        s = 0.0
        for t in query_terms:
            if cursors[t] < len(post[t]) and post[t][cursors[t]][0] == d:
                s += (1 + math.log10(post[t][cursors[t]][1])) * idf(t, docs)
                cursors[t] += 1
        s /= lens[d]
        if len(heap) < k:
            heapq.heappush(heap, (s, d))
            action = 'push'
        elif s > heap[0][0]:
            out = heapq.heapreplace(heap, (s, d))
            action = f'replace {out[1]}'
        else:
            action = 'discard'
        rows.append((d, s, action, sorted(heap)))
    return rows


# ---- Rocchio on the running example (vector-space-model-limits) ----

def rocchio(q, rel, nonrel, alpha=1.0, beta=0.75, gamma=0.15):
    out = {}
    for t in TERMS:
        x = alpha * q.get(t, 0.0)
        if rel:
            x += beta * sum(v.get(t, 0.0) for v in rel) / len(rel)
        if nonrel:
            x -= gamma * sum(v.get(t, 0.0) for v in nonrel) / len(nonrel)
        out[t] = max(0.0, x)
    return out


def table(rows, header):
    print('| ' + ' | '.join(header) + ' |')
    print('|' + '---|' * len(header))
    for r in rows:
        print('| ' + ' | '.join(str(x) for x in r) + ' |')
    print()


def f(x, nd=3):
    return '0' if abs(x) < 5e-13 else f'{x:.{nd}f}'


def reuters_idf():
    """The Reuters RCV1 document frequencies of IIR section 6.2.1, read three ways."""
    n = 806_791
    print('term, df, P(contains), idf log10, bits log2, BIM log10((N-df)/df)')
    for t, d in [('auto', 6723), ('car', 18165), ('insurance', 19241), ('best', 25235)]:
        print(f'  {t}: {d}, {d / n:.4f}, {math.log10(n / d):.3f}, {math.log2(n / d):.2f}, '
              f'{math.log10((n - d) / d):.3f}')
    print(f'  df = N/2: idf {math.log10(2):.3f}, BIM {math.log10(1):.3f}; df = 1: idf {math.log10(n):.2f}')
    print(f'  car AND insurance, if independent: P = {18165 / n * 19241 / n:.6f}, '
          f'-log10 P = {math.log10(n / 18165) + math.log10(n / 19241):.3f}')


def reuters_three_docs():
    """Three made-up documents scored for `car insurance` with the Reuters IDFs rounded to two
    decimals as printed in the tf-idf article (car 1.65, insurance 1.62): raw tf x idf and
    sublinear (1 + log10 tf) x idf. Used by tf-idf and tf-idf-variants."""
    idf2 = {'car': 1.65, 'insurance': 1.62}
    docs = {'A': {'car': 100}, 'B': {'car': 1, 'insurance': 1}, 'C': {'car': 10, 'insurance': 2}}
    print('Reuters three documents, query car insurance (idf car 1.65, insurance 1.62):')
    for name, c in docs.items():
        raw = sum(tf * idf2[t] for t, tf in c.items())
        sub = sum((1 + math.log10(tf)) * idf2[t] for t, tf in c.items())
        print(f'  {name} {c}: raw {raw:.2f}, sublinear {sub:.2f}')


# ---- the four Arctic sentences (computing-vector-scores) ----
# The unit's running example from search-engine-architecture and inverted-index, analyzed as
# there: lowercase, runs of letters, the eight-word stop list, the original Porter stemmer.

ARCTIC_TEXT = {
    'd1': 'Arctic sea ice is declining as the climate warms.',
    'd2': 'A warming climate threatens Arctic seabirds and their food.',
    'd3': 'Climate models predict warmer winters in Europe.',
    'd4': 'Seabirds of the Arctic: a field guide.',
}
ARCTIC_STOP = {'a', 'and', 'as', 'in', 'is', 'of', 'the', 'their'}


def arctic_docs():
    import re
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'app'))
    from porter import stem  # original Porter algorithm
    out = {}
    for d, text in ARCTIC_TEXT.items():
        counts = {}
        for tok in re.findall(r'[a-z]+', text.lower()):
            if tok not in ARCTIC_STOP:
                s = stem(tok)
                counts[s] = counts.get(s, 0) + 1
        out[d] = counts
    return out


def arctic_example():
    """lnc.btn scoring (the article's cosine_score) of `arctic climate warming` on the Arctic
    sentences, term at a time, and index elimination of query terms with idf below 0.2."""
    docs = arctic_docs()
    print('index terms:', {d: list(c) for d, c in docs.items()})
    print('all tf = 1:', all(v == 1 for c in docs.values() for v in c.values()))
    qterms = ['arctic', 'climat', 'warm']
    for t in qterms:
        print(f'  {t}: df {df(t, docs)}, idf {f(idf(t, docs))}, postings',
              [d for d in docs if t in docs[d]])
    lens = {d: math.sqrt(sum((1 + math.log10(tf)) ** 2 for tf in c.values())) for d, c in docs.items()}
    print('lnc lengths:', {d: f(x) for d, x in lens.items()}, 'distinct terms:', {d: len(c) for d, c in docs.items()})
    for skip in (None, 0.2):
        acc = {}
        for t in qterms:
            w = idf(t, docs)
            if skip is not None and w < skip:
                continue
            for d, c in docs.items():
                if t in c:
                    acc[d] = acc.get(d, 0.0) + (1 + math.log10(c[t])) * w
        sc = {d: acc[d] / lens[d] for d in acc}
        print(f'  skip idf < {skip}: accumulators {len(acc)}, dot', {d: f(x) for d, x in acc.items()},
              'score', {d: f(x) for d, x in sc.items()}, 'ranking', ranking(sc))
    print('  postings read: all terms', sum(df(t, docs) for t in qterms),
          '; warm only', df('warm', docs))


def main():
    reuters_idf()
    reuters_three_docs()
    print('\n## Arctic sentences (computing-vector-scores)')
    arctic_example()
    print()
    print('## Counts, df and idf (tf-idf)')
    table([[t] + [DOCS[d].get(t, 0) for d in NAMES] + [QUERY.get(t, 0)] for t in TERMS],
          ['term'] + NAMES + ['q'])
    table([[t, df(t), f'{N}/{df(t)}', f(idf(t))] for t in TERMS], ['term', 'df', 'N/df', 'idf'])
    print('doc lengths (tokens):', {d: sum(c.values()) for d, c in DOCS.items()})

    print('\n## tf-idf weights (ntn)')
    W = {d: weigh(c, 'ntn') for d, c in DOCS.items()}
    table([[t] + [f(W[d].get(t, 0)) for d in NAMES] for t in TERMS], ['term'] + NAMES)
    ov = scores('nnn.bnn')
    ti = scores('ntn.bnn')
    print('overlap score (sum tf of query terms):', ov, ranking(ov))
    print('tf-idf score (sum tf-idf of query terms):', {d: f(x) for d, x in ti.items()}, ranking(ti))
    for d in NAMES:
        parts = [f'{DOCS[d].get(t, 0)}x{f(idf(t))}' for t in QUERY]
        print(' ', d, ' + '.join(parts), '=', f(ti[d]))

    print('\n## Cosine (ntc.ntc): lengths, normalized weights, cosines')
    q = weigh(QUERY, 'ntn')
    print('query ntn:', {t: f(x) for t, x in q.items()}, 'length', f(length(q)))
    print('doc lengths ntn:', {d: f(length(W[d])) for d in NAMES})
    Wc = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    qc = weigh(QUERY, 'ntc')
    table([[t] + [f(Wc[d].get(t, 0)) for d in NAMES] + [f(qc.get(t, 0))] for t in TERMS], ['term'] + NAMES + ['q'])
    cs = scores('ntc.ntc')
    for d in NAMES:
        print(f'  {d}: dot {f(dot(W[d], q))} / ({f(length(W[d]))} x {f(length(q))}) = {f(cs[d])}')
    print('ranking', ranking(cs))
    print('Euclidean distance, unnormalized ntn vectors:',
          {d: f(math.sqrt(sum((W[d].get(t, 0) - q.get(t, 0)) ** 2 for t in TERMS))) for d in NAMES})
    print('Euclidean distance, normalized:',
          {d: f(math.sqrt(sum((Wc[d].get(t, 0) - qc.get(t, 0)) ** 2 for t in TERMS))) for d in NAMES},
          'check sqrt(2(1-cos)):', {d: f(math.sqrt(2 * (1 - cs[d]))) for d in NAMES})
    # doubled copy of d1
    d1x2 = {t: 2 * c for t, c in DOCS['d1'].items()}
    w1 = weigh(DOCS['d1'], 'ntn'); w1x2 = {t: 2 * x for t, x in w1.items()}
    print('d1 vs doubled d1: dot with q', f(dot(w1, q)), f(dot(w1x2, q)),
          'cos', f(cosine(w1, q)), f(cosine(w1x2, q)),
          'dist', f(math.dist([w1.get(t, 0) for t in TERMS], [q.get(t, 0) for t in TERMS])),
          f(math.dist([w1x2.get(t, 0) for t in TERMS], [q.get(t, 0) for t in TERMS])))
    del d1x2

    print('\n## SMART schemes (tf-idf-variants)')
    schemes = ['nnn.bnn', 'ntn.bnn', 'ntn.ntn', 'ntc.ntc', 'ltc.ltc', 'lnc.ltc', 'anc.atc', 'bnc.btc']
    rows = []
    for s in schemes:
        sc = scores(s)
        rows.append([s] + [f(sc[d]) for d in NAMES] + [', '.join(ranking(sc))])
    table(rows, ['scheme'] + NAMES + ['ranking'])
    print('lnc.ltc detail:')
    ql = weigh(QUERY, 'ltn')
    print('  query ltn', {t: f(x) for t, x in ql.items()}, 'len', f(length(ql)))
    qlc = weigh(QUERY, 'ltc')
    print('  query ltc', {t: f(x) for t, x in qlc.items()})
    for d in NAMES:
        wl = weigh(DOCS[d], 'lnn')
        wlc = weigh(DOCS[d], 'lnc')
        print(f'  {d} lnn', {t: f(x) for t, x in wl.items()}, 'len', f(length(wl)),
              'lnc', {t: f(x) for t, x in wlc.items()},
              'products', {t: f(wlc.get(t, 0) * qlc[t]) for t in qlc}, 'score', f(dot(wlc, qlc)))
    print('  augmented tf in d2 (tfmax 5):', {t: f(tf_weight('a', c, 5)) for t, c in DOCS['d2'].items()})
    print('  sublinear tf values:', {tf: f(1 + math.log10(tf), 2) for tf in (1, 2, 3, 4, 5, 10, 20, 100)})

    print('\n## TAAT trace (lnc.btn), query order best, car, insurance')
    lens = lnc_lengths()
    print('lnc lengths', {d: f(x) for d, x in lens.items()})
    for t, wq, acc in taat_trace(['best', 'car', 'insurance']):
        print(f'  after {t} (w_tq {f(wq)}):', {d: f(x) for d, x in acc.items()})
    acc = taat_trace(['best', 'car', 'insurance'])[-1][2]
    print('  normalized:', {d: f(acc[d] / lens[d]) for d in acc}, ranking({d: acc[d] / lens[d] for d in acc}))
    print('DAAT trace k=2:')
    for row in daat_trace(['best', 'car', 'insurance']):
        print('  ', row[0], f(row[1]), row[2], [(d, f(s)) for s, d in row[3]])

    print('\n## All-pairs cosine (document-similarity)')
    for name, sch in [('tf', 'nnc'), ('tf-idf', 'ntc'), ('wf-idf', 'ltc')]:
        V = {d: weigh(c, sch) for d, c in DOCS.items()}
        pairs = [(a, b, dot(V[a], V[b])) for i, a in enumerate(NAMES) for b in NAMES[i + 1:]]
        print(name, [(a + '-' + b, f(s)) for a, b, s in sorted(pairs, key=lambda p: -p[2])])

    post = postings()
    gen = {t: [(a[0], b[0]) for i, a in enumerate(p) for b in p[i + 1:]] for t, p in post.items()}
    print('pairs generated per term:', {t: len(g) for t, g in gen.items()},
          'total partial products', sum(len(g) for g in gen.values()),
          'distinct pairs touched', len({x for g in gen.values() for x in g}), 'of', N * (N - 1) // 2)

    print('\n## Rocchio on the running example (ntc vectors, query ntc)')
    V = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    q0 = weigh(QUERY, 'ntc')
    qm = rocchio(q0, [V['d1'], V['d3']], [V['d2']])
    print('q0', {t: f(q0.get(t, 0)) for t in TERMS})
    print('rel centroid', {t: f((V['d1'].get(t, 0) + V['d3'].get(t, 0)) / 2) for t in TERMS})
    print('nonrel', {t: f(V['d2'].get(t, 0)) for t in TERMS})
    print('qm', {t: f(qm[t]) for t in TERMS})
    print('cos(q0,d):', {d: f(cosine(q0, V[d])) for d in NAMES}, 'cos(qm,d):', {d: f(cosine(qm, V[d])) for d in NAMES})
    print('term-term cosine car vs auto (rows of the count matrix):',
          f(cosine({d: DOCS[d].get('car', 0) for d in NAMES}, {d: DOCS[d].get('auto', 0) for d in NAMES})))


if __name__ == '__main__':
    main()
