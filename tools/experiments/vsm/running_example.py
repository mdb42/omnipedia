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


def reference_pass():
    """Numbers added by the reference pass of November 2026: completed arguments and the
    Worked problems sections of tf-idf, cosine-similarity, computing-vector-scores,
    tf-idf-variants, document-similarity and vector-space-model-limits. Every value printed
    in those articles is asserted here to the precision printed."""
    print('\n== Reference pass (Nov 2026)')

    def r(x, nd=3):
        return round(x, nd)

    def vec(v, terms=TERMS):
        return [v.get(t, 0.0) for t in terms]

    # ---------------------------------------------------------------- tf-idf
    print('\n# tf-idf: Exercise 6.10 of the course text (term frequencies of Figure 6.9, IDFs of Figure 6.8)')
    ex_tf = {'car': (27, 4, 24), 'auto': (3, 33, 0), 'insurance': (0, 33, 29), 'best': (14, 0, 17)}
    ex_idf = {'car': 1.65, 'auto': 2.08, 'insurance': 1.62, 'best': 1.5}
    ex_w = {t: tuple(c * ex_idf[t] for c in cs) for t, cs in ex_tf.items()}
    for t, ws in ex_w.items():
        print(f'  {t}: ' + ', '.join(f'{c} x {ex_idf[t]} = {w:.2f}' for c, w in zip(ex_tf[t], ws)))
    assert [r(x, 2) for x in ex_w['car']] == [44.55, 6.60, 39.60]
    assert [r(x, 2) for x in ex_w['auto']] == [6.24, 68.64, 0]
    assert [r(x, 2) for x in ex_w['insurance']] == [0, 53.46, 46.98]
    assert [r(x, 2) for x in ex_w['best']] == [21.00, 0, 25.50]
    ci = [ex_w['car'][i] + ex_w['insurance'][i] for i in range(3)]
    print('  score for car insurance (sum of the two weights):', [r(x, 2) for x in ci])
    assert [r(x, 2) for x in ci] == [44.55, 60.06, 86.58]

    print('# tf-idf: query auto insurance on the running example')
    qa = {'auto': 1, 'insurance': 1}
    ov, ti = scores('nnn.bnn', qa), scores('ntn.bnn', qa)
    print('  overlap', ov, ranking(ov), ' tf-idf', {d: f(x) for d, x in ti.items()}, ranking(ti))
    assert ov == {'d1': 1.0, 'd2': 1.0, 'd3': 5.0, 'd4': 0.0}
    assert [r(ti[d]) for d in NAMES] == [0.301, 0.301, 1.505, 0]

    print('# tf-idf: a fifth document (car 2, insurance 1, best 1) changes every IDF')
    docs5 = dict(DOCS, d5={'car': 2, 'insurance': 1, 'best': 1})
    idf5 = {t: idf(t, docs5) for t in TERMS}
    print('  df', {t: df(t, docs5) for t in TERMS}, 'idf', {t: f(x) for t, x in idf5.items()})
    assert [df(t, docs5) for t in TERMS] == [2, 4, 4, 3, 1, 2]
    assert [r(idf5[t]) for t in TERMS] == [0.398, 0.097, 0.097, 0.222, 0.699, 0.398]
    s5 = scores('ntn.bnn', QUERY, docs5)
    print('  tf-idf scores for best car insurance:', {d: f(x) for d, x in s5.items()}, ranking(s5))
    assert [r(s5[d]) for d in docs5] == [0.319, 0.678, 0.541, 0.485, 0.513]
    assert ranking(s5) == ['d2', 'd3', 'd5', 'd4', 'd1']
    assert r(idf('insurance') / idf('car'), 2) == 2.41 and r(idf5['insurance'] / idf5['car'], 2) == 2.29
    # car x7 against insurance x3: the order reverses when d5 is added
    assert (r(7 * idf('car')), r(3 * idf('insurance'))) == (0.875, 0.903)
    assert (r(7 * idf5['car']), r(3 * idf5['insurance'])) == (0.678, 0.666)

    # ---------------------------------------------------------------- cosine-similarity
    print('\n# cosine: Cauchy-Schwarz on every pair of running-example vectors (ntn), and the law of cosines')
    W = {d: weigh(c, 'ntn') for d, c in DOCS.items()}
    q = weigh(QUERY, 'ntn')
    allv = dict(W, q=q)
    for a in allv:
        for b in allv:
            ab = dot(allv[a], allv[b])
            assert abs(ab) <= length(allv[a]) * length(allv[b]) + 1e-12
            d2 = sum((x - y) ** 2 for x, y in zip(vec(allv[a]), vec(allv[b])))
            assert abs(d2 - (length(allv[a]) ** 2 + length(allv[b]) ** 2 - 2 * ab)) < 1e-12
    print('  |a.b| <= |a||b| and |a-b|^2 = |a|^2 + |b|^2 - 2 a.b hold for all 25 pairs')

    print('# cosine: three rankings of the unnormalized TF-IDF vectors')
    dp = {d: dot(W[d], q) for d in NAMES}
    cs = {d: cosine(W[d], q) for d in NAMES}
    ln = {d: length(W[d]) for d in NAMES}
    dist = {d: math.dist(vec(W[d]), vec(q)) for d in NAMES}
    print('  dot', {d: f(x) for d, x in dp.items()}, ranking(dp))
    print('  cos', {d: f(x) for d, x in cs.items()}, ranking(cs))
    print('  dist', {d: f(x) for d, x in dist.items()}, sorted(NAMES, key=lambda d: dist[d]))
    print('  length', {d: f(x) for d, x in ln.items()}, 'query', f(length(q)))
    assert ranking(dp) == ['d3', 'd2', 'd1', 'd4'] and ranking(cs) == ['d1', 'd3', 'd2', 'd4']
    assert sorted(NAMES, key=lambda d: dist[d]) == ['d1', 'd2', 'd3', 'd4']
    for d in NAMES:                                    # dot = |q| |d| cos
        assert abs(dp[d] - length(q) * ln[d] * cs[d]) < 1e-12
    half = {d: dp[d] - ln[d] ** 2 / 2 for d in NAMES}   # distance ranking = ranking by q.d - |d|^2/2
    print('  q.d - |d|^2/2:', {d: f(x) for d, x in half.items()}, ranking(half))
    assert ranking(half) == sorted(NAMES, key=lambda d: dist[d])
    assert [r(half[d]) for d in NAMES] == [0.008, -0.162, -0.400, -3.331]
    print(f'  d1 against d3: cosine ratio {cs["d1"] / cs["d3"]:.3f}, length ratio {ln["d3"] / ln["d1"]:.3f}')
    assert r(cs['d1'] / cs['d3']) == 1.329 and r(ln['d3'] / ln['d1']) == 2.462
    assert r(ln['d1'] * cs['d1']) == 0.304 and r(ln['d3'] * cs['d3']) == 0.564
    assert r(ln['d2'] * cs['d2']) == 0.313 and r(ln['d4'] * cs['d4']) == 0.224

    print('# cosine: inner-product search reduced to nearest-neighbor search by one extra coordinate')
    M = max(ln.values())
    extra = {d: math.sqrt(max(0.0, M * M - ln[d] ** 2)) for d in NAMES}
    aug = {d: math.sqrt(sum((x - y) ** 2 for x, y in zip(vec(W[d]), vec(q))) + extra[d] ** 2) for d in NAMES}
    print(f'  M = {M:.3f}; extra coordinate', {d: f(x) for d, x in extra.items()},
          '; distance from (q, 0)', {d: f(x) for d, x in aug.items()}, sorted(NAMES, key=lambda d: aug[d]))
    assert r(M) == 2.611 and [r(extra[d]) for d in NAMES] == [2.573, 2.505, 2.372, 0]
    assert [r(aug[d]) for d in NAMES] == [2.594, 2.593, 2.559, 2.605]
    assert sorted(NAMES, key=lambda d: aug[d]) == ranking(dp)
    for d in NAMES:
        assert abs(aug[d] ** 2 - (length(q) ** 2 + M * M - 2 * dp[d])) < 1e-12

    print('# cosine: Exercise 6.15 of the course text (normalize the Exercise 6.10 vectors), then rank for car insurance')
    order = ['car', 'auto', 'insurance', 'best']
    lens = [math.sqrt(sum(ex_w[t][i] ** 2 for t in order)) for i in range(3)]
    norm = {t: tuple(ex_w[t][i] / lens[i] for i in range(3)) for t in order}
    print('  lengths', [r(x, 2) for x in lens])
    for t in order:
        print(f'  {t}:', [r(x) for x in norm[t]])
    assert [r(x, 2) for x in lens] == [49.65, 87.25, 66.52]
    assert [r(x) for x in norm['car']] == [0.897, 0.076, 0.595]
    assert [r(x) for x in norm['auto']] == [0.126, 0.787, 0]
    assert [r(x) for x in norm['insurance']] == [0, 0.613, 0.706]
    assert [r(x) for x in norm['best']] == [0.423, 0, 0.383]
    for i in range(3):
        assert abs(sum(norm[t][i] ** 2 for t in order) - 1) < 1e-12
    s01 = [norm['car'][i] + norm['insurance'][i] for i in range(3)]
    ql = math.sqrt(1.65 ** 2 + 1.62 ** 2)
    sidf = [(1.65 * norm['car'][i] + 1.62 * norm['insurance'][i]) / ql for i in range(3)]
    print('  query weights 1, 1:', [r(x) for x in s01], '; query idf normalized', (r(1.65 / ql), r(1.62 / ql)), ':', [r(x) for x in sidf])
    assert [r(x) for x in s01] == [0.897, 0.688, 1.301]
    assert (r(1.65 / ql), r(1.62 / ql)) == (0.714, 0.701) and [r(x) for x in sidf] == [0.640, 0.483, 0.920]
    assert [r(x / math.sqrt(2)) for x in s01] == [0.635, 0.487, 0.920]
    assert r(ql) == 2.312 and r(ql * ql, 4) == 5.3469
    assert [r(1.65 / ql * norm['car'][i]) for i in range(3)] == [0.640, 0.054, 0.425]
    assert [r(1.62 / ql * norm['insurance'][i]) for i in range(3)] == [0, 0.429, 0.495]
    assert [r(sum(ex_w[t][i] ** 2 for t in order), 2) for i in range(3)] == [2464.64, 7612.98, 4425.53]

    print('# cosine: the three novels, query jealous gossip with and without query normalization')
    novels = {'SaS': {'affection': 115, 'jealous': 10, 'gossip': 2},
              'PaP': {'affection': 58, 'jealous': 7},
              'WH': {'affection': 20, 'jealous': 11, 'gossip': 6, 'wuthering': 38}}
    nv = {k: weigh(c, 'lnc') for k, c in novels.items()}
    unnorm = {k: nv[k].get('jealous', 0) + nv[k].get('gossip', 0) for k in novels}
    print('  sum of normalized jealous and gossip weights:', {k: f(x) for k, x in unnorm.items()},
          '; divided by sqrt 2:', {k: f(x / math.sqrt(2)) for k, x in unnorm.items()})
    assert [r(unnorm[k]) for k in ('WH', 'SaS', 'PaP')] == [0.870, 0.851, 0.555]
    assert [r(unnorm[k] / math.sqrt(2)) for k in ('WH', 'SaS', 'PaP')] == [0.615, 0.601, 0.393]
    assert [r(nv['SaS'][t]) for t in ('affection', 'jealous', 'gossip')] == [0.789, 0.515, 0.335]

    print('# cosine: how many copies of the headline put it first by dot product')
    for k in (1, 2, 3):
        print(f'  {k} copies: dot {k * dp["d1"]:.3f} against d3 {dp["d3"]:.3f}')
    assert r(dp['d3'] / dp['d1']) == 1.853 and 2 * dp['d1'] > dp['d3'] > dp['d1']
    assert r(2 * dp['d1']) == 0.212

    # ---------------------------------------------------------------- computing-vector-scores
    print('\n# computing: term-at-a-time and document-at-a-time for the query auto insurance (lnc.btn)')
    lens_l = lnc_lengths()
    tr = taat_trace(['auto', 'insurance'])
    for t, wq, acc in tr:
        print(f'  after {t} (w_tq {f(wq)}):', {d: f(x) for d, x in acc.items()})
    fin = {d: tr[-1][2][d] / lens_l[d] for d in tr[-1][2]}
    print('  normalized:', {d: f(x) for d, x in fin.items()}, ranking(fin))
    assert [r(tr[0][2][d]) for d in ('d2', 'd3')] == [0.301, 0.445]
    assert [r(tr[1][2][d]) for d in ('d2', 'd3', 'd1')] == [0.301, 0.836, 0.301]
    assert [r(fin[d]) for d in ('d1', 'd2', 'd3')] == [0.174, 0.127, 0.379] and 'd4' not in fin
    for row in daat_trace(['auto', 'insurance'], k=1):
        print('   DAAT', row[0], f(row[1]), row[2], [(d, f(s)) for s, d in row[3]])
    steps = [(x[0], x[2]) for x in daat_trace(['auto', 'insurance'], k=1)]
    assert steps == [('d1', 'push'), ('d2', 'discard'), ('d3', 'replace d1')]

    print('# computing: champion lists on the running example, query best car insurance, K = 2')
    wl = {d: weigh(c, 'lnc') for d, c in DOCS.items()}
    exact = taat_trace(['best', 'car', 'insurance'])[-1][2]
    exact = {d: exact[d] / lens_l[d] for d in exact}
    for rr in (1, 2):
        champ = {t: sorted((d for d in NAMES if t in wl[d]), key=lambda d: (-wl[d][t], d))[:rr] for t in QUERY}
        cand = sorted(set(d for c in champ.values() for d in c))
        top = sorted(cand, key=lambda d: -exact[d])[:2]
        print(f'  r = {rr}: champion lists {champ}, candidates {cand}, top 2 {top}; exact top 2 {ranking(exact)[:2]}')
        assert (top == ranking(exact)[:2]) == (rr == 2)
    print('  lnc weights:', {t: {d: f(wl[d][t]) for d in NAMES if t in wl[d]} for t in QUERY})
    assert [r(wl[d]['best']) for d in ('d2', 'd3', 'd4')] == [0.551, 0.453, 0.443]
    assert [r(wl[d]['car']) for d in ('d1', 'd2', 'd4')] == [0.577, 0.719, 0.503]
    assert [r(wl[d]['insurance']) for d in ('d1', 'd3')] == [0.577, 0.589]

    # ---------------------------------------------------------------- tf-idf-variants
    print('\n# variants: Exercise 6.19 of the course text (digital cameras), lnc.ltc, N = 10,000,000')
    n19 = 10_000_000
    df19 = {'digital': 10_000, 'video': 100_000, 'cameras': 50_000}
    qtf, dtf = {'digital': 1, 'cameras': 1}, {'digital': 1, 'video': 1, 'cameras': 2}
    qw = {t: (1 + math.log10(c)) * math.log10(n19 / df19[t]) for t, c in qtf.items()}
    dw = {t: 1 + math.log10(c) for t, c in dtf.items()}
    dn = math.sqrt(sum(x * x for x in dw.values()))
    prod = {t: qw[t] * dw[t] / dn for t in qw}
    print('  idf', {t: f(math.log10(n19 / n)) for t, n in df19.items()}, 'query weights', {t: f(x) for t, x in qw.items()})
    print('  document wf', {t: f(x) for t, x in dw.items()}, 'length', f(dn), 'normalized', {t: f(x / dn) for t, x in dw.items()})
    print('  products', {t: f(x) for t, x in prod.items()}, 'score', f(sum(prod.values())))
    assert [r(math.log10(n19 / df19[t])) for t in ('digital', 'video', 'cameras')] == [3.0, 2.0, 2.301]
    assert r(dn) == 1.922 and [r(dw[t] / dn) for t in ('digital', 'video', 'cameras')] == [0.520, 0.520, 0.677]
    assert [r(prod[t]) for t in ('digital', 'cameras')] == [1.561, 1.558] and r(sum(prod.values()), 2) == 3.12

    print('# variants: lnc.ltc in full for d2 and d4')
    qlc = weigh(QUERY, 'ltc')
    for d in ('d2', 'd4'):
        w_raw = weigh(DOCS[d], 'lnn')
        print(f'  {d}: wf', {t: f(x) for t, x in w_raw.items()}, 'length', f(length(w_raw)),
              'normalized', {t: f(x) for t, x in wl[d].items()},
              'products', {t: f(wl[d].get(t, 0) * qlc[t]) for t in qlc}, 'score', f(dot(wl[d], qlc)))
    assert [r(wl['d2'][t]) for t in ('auto', 'best', 'car')] == [0.423, 0.551, 0.719]
    assert [r(wl['d2'].get(t, 0) * qlc[t]) for t in ('best', 'car', 'insurance')] == [0.197, 0.257, 0]
    assert [r(wl['d4'][t]) for t in ('best', 'car', 'loan', 'rate')] == [0.443, 0.503, 0.546, 0.503]
    assert [r(wl['d4'].get(t, 0) * qlc[t]) for t in ('best', 'car', 'insurance')] == [0.159, 0.180, 0]
    assert r(dot(wl['d2'], qlc)) == 0.455 and r(dot(wl['d4'], qlc)) == 0.339

    print('# variants: pivoted normalization of the lnc lengths, pivot = their mean')
    p = sum(lens_l.values()) / N
    num = {d: dot(weigh(DOCS[d], 'lnn'), qlc) for d in NAMES}          # before document normalization
    print(f'  pivot {p:.3f}; numerators', {d: f(x) for d, x in num.items()})
    assert r(p) == 2.310 and [r(num[d]) for d in NAMES] == [1.220, 1.074, 1.480, 0.994]
    piv_rows = {}
    for s in (1.0, 0.75, 0.5):
        div = {d: (1 - s) * p + s * lens_l[d] for d in NAMES}
        sc = {d: num[d] / div[d] for d in NAMES}
        piv_rows[s] = (div, sc)
        print(f'  s = {s}: divisors', {d: f(x) for d, x in div.items()}, 'scores', {d: f(x) for d, x in sc.items()}, ranking(sc))
    assert [r(piv_rows[0.75][0][d]) for d in NAMES] == [1.876, 2.349, 2.233, 2.780]
    assert [r(piv_rows[0.75][1][d]) for d in NAMES] == [0.650, 0.457, 0.663, 0.358]
    assert [r(piv_rows[0.5][0][d]) for d in NAMES] == [2.021, 2.336, 2.259, 2.623]
    assert [r(piv_rows[0.5][1][d]) for d in NAMES] == [0.604, 0.460, 0.655, 0.379]
    assert ranking(piv_rows[1.0][1]) == ['d1', 'd3', 'd2', 'd4']
    assert ranking(piv_rows[0.75][1]) == ranking(piv_rows[0.5][1]) == ['d3', 'd1', 'd2', 'd4']
    # slope at which d1 and d3 tie: num1 / ((1-s) p + s l1) = num3 / ((1-s) p + s l3)
    n1, n3, l1, l3 = num['d1'], num['d3'], lens_l['d1'], lens_l['d3']
    s_tie = p * (n3 - n1) / (p * (n3 - n1) + n1 * l3 - n3 * l1)
    print(f'  d1 and d3 tie at s = {s_tie:.3f}')
    assert r(n1 * l3) == 2.694 and r(n3 * l1) == 2.563 and r(n3 - n1) == 0.260
    assert r((n1 * l3 - n3 * l1) / (p * (n3 - n1))) == 0.218
    assert (r(0.25 * p), r(0.75 * l1), r(0.5 * p), r(0.5 * l1)) == (0.577, 1.299, 1.155, 0.866)
    # hand arithmetic quoted in the worked problems of tf-idf-variants
    assert r(dn * dn) == 3.693 and r(math.sqrt(9 + math.log10(200) ** 2)) == 3.781
    assert r(sum(prod.values()) / math.sqrt(9 + math.log10(200) ** 2)) == 0.825
    assert r(lens_l['d2'] ** 2) == 5.579 and r(lens_l['d4'] ** 2) == 8.623
    assert r(s_tie) == 0.821

    # ---------------------------------------------------------------- document-similarity
    print('\n# similarity: the course assignment on the running example, intermediate vectors')
    for name, sch in [('tf', 'nnc'), ('tf-idf', 'ntc'), ('wf-idf', 'ltc')]:
        raw_v = {d: weigh(c, sch[:2] + 'n') for d, c in DOCS.items()}
        V = {d: weigh(c, sch) for d, c in DOCS.items()}
        print(f'  {name}: lengths', {d: f(length(raw_v[d])) for d in NAMES})
        for t in TERMS:
            print(f'    {t}:', [f(V[d].get(t, 0)) for d in NAMES])
    tfv = {d: weigh(c, 'nnc') for d, c in DOCS.items()}
    ltv = {d: weigh(c, 'ltc') for d, c in DOCS.items()}
    assert [r(length(weigh(DOCS[d], 'nnn'))) for d in NAMES] == [1.732, 5.477, 3.742, 6.164]
    assert [r(length(weigh(DOCS[d], 'ltn'))) for d in NAMES] == [0.444, 0.403, 0.606, 1.090]
    assert [r(tfv['d2'][t]) for t in ('auto', 'best', 'car')] == [0.183, 0.365, 0.913]
    assert [r(tfv['d4'][t]) for t in ('best', 'car', 'loan', 'rate')] == [0.324, 0.487, 0.649, 0.487]
    assert [r(tfv['d3'][t]) for t in ('auto', 'best', 'insurance')] == [0.802, 0.267, 0.535]
    assert [r(ltv['d2'][t]) for t in ('auto', 'best', 'car')] == [0.748, 0.404, 0.527]
    assert [r(ltv['d3'][t]) for t in ('auto', 'best', 'insurance')] == [0.734, 0.206, 0.647]
    assert [r(ltv['d4'][t]) for t in ('best', 'car', 'loan', 'rate')] == [0.149, 0.169, 0.885, 0.408]
    assert [r(ltv['d1'][t]) for t in ('car', 'insurance', 'rate')] == [0.282, 0.678, 0.678]
    assert r(19 / math.sqrt(30 * 38)) == 0.563                          # tf, d2 and d4
    sq = math.sqrt
    tf_pairs = [5 / sq(3 * 30), 2 / sq(3 * 14), 6 / sq(3 * 38), 5 / sq(30 * 14), 19 / sq(30 * 38), 2 / sq(14 * 38)]
    assert [r(x) for x in tf_pairs] == [0.527, 0.309, 0.562, 0.244, 0.563, 0.087]
    assert r(tf_pairs[4], 4) == 0.5627 and r(tf_pairs[2], 4) == 0.5620
    for (a, b), x in zip([('d1', 'd2'), ('d1', 'd3'), ('d1', 'd4'), ('d2', 'd3'), ('d2', 'd4'), ('d3', 'd4')], tf_pairs):
        assert abs(dot(tfv[a], tfv[b]) - x) < 1e-12
    assert [r(tfv['d1'][t]) for t in ('car', 'insurance', 'rate')] == [0.577, 0.577, 0.577]
    nt_ = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    assert (r(nt_['d1']['car'] * nt_['d4']['car']), r(nt_['d1']['rate'] * nt_['d4']['rate'])) == (0.040, 0.235)
    assert r(dot(nt_['d1'], nt_['d4'])) == 0.275
    assert (r(ltv['d1']['car'] * ltv['d4']['car']), r(ltv['d1']['rate'] * ltv['d4']['rate'])) == (0.048, 0.277)
    assert r(dot(ltv['d1'], ltv['d4'])) == 0.324 and r(ltv['d1']['insurance'] * ltv['d3']['insurance']) == 0.439
    assert r(dot(ltv['d2'], ltv['d3'])) == 0.632 and 10_788 ** 2 == 116_380_944
    assert r(tfv['d2']['best'] * tfv['d4']['best']) == 0.118 and r(tfv['d2']['car'] * tfv['d4']['car']) == 0.444
    assert r(ltv['d2']['auto'] * ltv['d3']['auto']) == 0.549 and r(ltv['d2']['best'] * ltv['d3']['best']) == 0.083
    ntv = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    assert r(ntv['d2']['auto'] * ntv['d3']['auto']) == 0.338 and r(ntv['d2']['best'] * ntv['d3']['best']) == 0.039
    assert r(ntv['d1']['insurance'] * ntv['d3']['insurance']) == 0.374
    print('  top pairs: tf d2-d4 = 0.118 + 0.444; tf-idf d2-d3 = 0.338 + 0.039, d1-d3 = 0.374; wf-idf d2-d3 = 0.549 + 0.083')

    print('# similarity: d2 as a query against the inverted index (tf-idf, cosine-normalized)')
    acc = {}
    for t in TERMS:
        if t in ntv['d2']:
            for d in NAMES:
                if d != 'd2' and t in ntv[d]:
                    acc.setdefault(d, []).append((t, ntv['d2'][t] * ntv[d][t]))
    for d, parts in acc.items():
        print(f'  {d}:', ' + '.join(f'{t} {f(x)}' for t, x in parts), '=', f(sum(x for _, x in parts)))
    assert [(d, r(sum(x for _, x in parts))) for d, parts in acc.items()] == [('d3', 0.376), ('d4', 0.154), ('d1', 0.239)]
    assert sum(len(v) for v in acc.values()) == 5
    assert [r(x) for _, x in acc['d4']] == [0.032, 0.122]

    print('# similarity: sizes')
    n = 10_788
    print(f'  pairs of {n}: {n * (n - 1) // 2}; dense float32 similarity matrix {n * n * 4 / 1e6:.1f} MB; '
          f'a term in 15,000 of 30,000 documents: {15_000 * 14_999 // 2} partial products, '
          f'{15_000 * 14_999 / 2 / 449_985_000:.3f} of all pairs')
    assert n * (n - 1) // 2 == 58_185_078 and r(n * n * 4 / 1e6, 1) == 465.5
    assert 15_000 * 14_999 // 2 == 112_492_500 and r(15_000 * 14_999 / 2 / 449_985_000) == 0.250

    def dense_bytes(n_docs):                     # an n x n matrix of 4-byte values
        return n_docs * n_docs * 4
    assert r(dense_bytes(30_000) / 1e9, 1) == 3.6 and dense_bytes(10 ** 6) / 1e12 == 4
    assert dense_bytes(n) == 465_523_776

    # ---------------------------------------------------------------- vector-space-model-limits
    print('\n# limits: the jaguar example, cosines before and after the update')
    jt = ['jaguar', 'car', 'cat', 'speed']
    q0 = dict(zip(jt, (1, 0, 0, 0)))
    rel = [dict(zip(jt, (1, 0, 1, 1))), dict(zip(jt, (1, 0, 1, 0)))]
    non = [dict(zip(jt, (1, 1, 0, 1)))]
    qm = {t: max(0.0, q0[t] + 0.75 * sum(v[t] for v in rel) / 2 - 0.15 * non[0][t]) for t in jt}
    unseen = dict(zip(jt, (0, 0, 1, 1)))
    print('  qm', qm, 'length', f(length(qm)))
    for name, v in [('cat 1', rel[0]), ('cat 2', rel[1]), ('car', non[0]), ('cat, no jaguar', unseen)]:
        print(f'  {name}: cos q0 {f(cosine(q0, v))}, cos qm {f(cosine(qm, v))}')
    assert [r(qm[t]) for t in jt] == [1.6, 0, 0.75, 0.225] and r(length(qm)) == 1.781
    assert [r(cosine(q0, v)) for v in rel + non + [unseen]] == [0.577, 0.707, 0.577, 0]
    assert [r(cosine(qm, v)) for v in rel + non + [unseen]] == [0.835, 0.933, 0.592, 0.387]

    print('# limits: Rocchio on the running example with gamma = 0 (d1 and d3 relevant)')
    V = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    qn = weigh(QUERY, 'ntc')
    qg = rocchio(qn, [V['d1'], V['d3']], [], gamma=0.0)
    cg = {d: cosine(qg, V[d]) for d in NAMES}
    print('  qm', {t: f(qg[t]) for t in TERMS}, 'cosines', {d: f(x) for d, x in cg.items()})
    assert [r(qg[t]) for t in TERMS] == [0.310, 0.401, 0.464, 1.323, 0, 0.254]
    assert [r(cg[d]) for d in NAMES] == [0.794, 0.433, 0.682, 0.128]

    print('# limits: cosines between term vectors (rows of the count matrix)')
    rows = {t: {d: DOCS[d].get(t, 0) for d in NAMES} for t in TERMS}
    for a, b in [('car', 'auto'), ('car', 'insurance'), ('auto', 'insurance'), ('car', 'loan'), ('loan', 'insurance')]:
        print(f'  {a}, {b}: {f(cosine(rows[a], rows[b]))}')
    assert r(cosine(rows['car'], rows['auto'])) == 0.267 and r(cosine(rows['car'], rows['insurance'])) == 0.076
    assert r(cosine(rows['auto'], rows['insurance'])) == 0.849 and r(cosine(rows['car'], rows['loan'])) == 0.507
    assert cosine(rows['loan'], rows['insurance']) == 0
    assert [r(length(rows[t])) for t in ('car', 'auto', 'insurance', 'loan')] == [5.916, 3.162, 2.236, 4.0]
    assert r(math.sqrt(350), 2) == 18.71 and r(5 / math.sqrt(350)) == 0.267
    # hand arithmetic quoted in the worked problems of vector-space-model-limits
    assert [r(dot(qm, v)) for v in rel + non + [unseen]] == [2.575, 2.35, 1.825, 0.975]
    assert r(length(qm) ** 2, 4) == 3.1731
    assert r(cosine(qm, rel[0]) - cosine(qm, non[0])) == 0.243
    cfull = {d: cosine(rocchio(qn, [V['d1'], V['d3']], [V['d2']]), V[d]) for d in NAMES}
    assert [r(cfull[d]) for d in NAMES] == [0.802, 0.348, 0.671, 0.117]
    assert r(cg['d3'] - cg['d2']) == 0.249 and r(cfull['d3'] - cfull['d2']) == 0.323

    print('# limits: the unit query that maximizes mean similarity to relevant minus nonrelevant documents')
    diff = {t: (V['d1'].get(t, 0) + V['d3'].get(t, 0)) / 2 - V['d2'].get(t, 0) for t in TERMS}
    nd = length(diff)
    qopt = {t: x / nd for t, x in diff.items()}

    def gap(qv):
        qv = {t: x / length(qv) for t, x in qv.items()}
        return (dot(qv, V['d1']) + dot(qv, V['d3'])) / 2 - dot(qv, V['d2'])
    qr = rocchio(qn, [V['d1'], V['d3']], [V['d2']])
    print('  optimal direction', {t: f(x) for t, x in qopt.items()}, 'gap', f(gap(qopt)),
          '; original query gap', f(gap(qn)), '; Rocchio query gap', f(gap(qr)))
    assert abs(gap(qopt) - nd) < 1e-12 and gap(qopt) > gap(qr) > gap(qn)
    assert [r(qopt[t]) for t in TERMS] == [0.005, -0.272, -0.683, 0.594, 0, 0.328]
    assert [r(gap(x)) for x in (qopt, qr, qn)] == [1.035, 0.388, 0.176]


if __name__ == '__main__':
    main()
    reference_pass()
