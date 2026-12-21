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
# The running example of the pages search-engine-architecture and inverted-index, analyzed as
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
    """Every number that the pages tf-idf, cosine-similarity, computing-vector-scores,
    tf-idf-variants, document-similarity and vector-space-model-limits take from this file:
    the running-example tables, completed arguments, examples and worked problems. Each is
    asserted to the precision printed on the page; a string comparison (through f) keeps the
    page's trailing zeros. First written in November 2026, completed in December 2026."""
    print('\n== Checks of the numbers printed on the pages')

    def r(x, nd=3):
        return round(x, nd)

    def vec(v, terms=TERMS):
        return [v.get(t, 0.0) for t in terms]

    # ---------------------------------------------------------------- tf-idf
    print('\n# tf-idf: Reuters RCV1 (Manning, Raghavan and Schutze 2008, Figure 6.8, N = 806,791)')
    nr = 806_791
    rdf = {'auto': 6723, 'car': 18165, 'insurance': 19241, 'best': 25235}
    ridf = {t: math.log10(nr / n) for t, n in rdf.items()}
    p_car, p_ins = rdf['car'] / nr, rdf['insurance'] / nr
    assert [f(ridf[t]) for t in rdf] == ['2.079', '1.648', '1.623', '1.505']
    assert [f(ridf[t], 2) for t in rdf] == ['2.08', '1.65', '1.62', '1.50']     # the table as printed
    assert (f(p_car, 4), f(p_ins, 4)) == ('0.0225', '0.0238')
    assert f(math.log2(nr / rdf['car']), 2) == '5.47' and f(ridf['car'] * math.log2(10), 2) == '5.47'
    assert f(math.log10((nr - rdf['car']) / rdf['car'])) == '1.638'           # probabilistic weight of car
    assert f(p_car * p_ins, 6) == '0.000537' and f(ridf['car'] + ridf['insurance']) == '3.270'
    assert f(math.log10(2)) == '0.301' and math.log10((nr - nr / 2) / (nr / 2)) == 0   # df = N/2
    assert f(math.log10(nr), 2) == '5.91' and f(math.log2(10), 1) == '3.3'     # df = 1; bits per tenfold

    print('# tf-idf and tf-idf-variants: three documents scored with the printed Reuters IDFs')
    idf2 = {'car': 1.65, 'insurance': 1.62}
    three = {'A': {'car': 100}, 'B': {'car': 1, 'insurance': 1}, 'C': {'car': 10, 'insurance': 2}}
    raw3 = {k: sum(tf * idf2[t] for t, tf in c.items()) for k, c in three.items()}
    sub3 = {k: sum((1 + math.log10(tf)) * idf2[t] for t, tf in c.items()) for k, c in three.items()}
    print('  raw', {k: f(x, 2) for k, x in raw3.items()}, 'sublinear', {k: f(x, 2) for k, x in sub3.items()})
    assert [f(raw3[k], 2) for k in three] == ['165.00', '3.27', '19.74'] and raw3['A'] / raw3['C'] > 8
    assert [f(sub3[k], 2) for k in three] == ['4.95', '3.27', '5.41'] and max(sub3, key=sub3.get) == 'C'
    assert (f(2 * 1.65, 2), f(3 * 1.65, 2), f(5 * 1.65, 2)) == ('3.30', '4.95', '8.25')
    assert f(1 + math.log10(2), 2) == '1.30' and 1 + math.log10(10_000) == 5 and 5 * 1.65 > sub3['C']

    print('# tf-idf: the running example (IDF, TF-IDF matrix, overlap and TF-IDF scores)')
    assert [df(t) for t in TERMS] == [2, 3, 3, 2, 1, 2]
    assert [f(idf(t)) for t in TERMS] == ['0.301', '0.125', '0.125', '0.301', '0.602', '0.301']
    assert sum(DOCS[d].get('auto', 0) for d in NAMES) == sum(DOCS[d].get('loan', 0) for d in NAMES) == 4
    Wn = {d: weigh(c, 'ntn') for d, c in DOCS.items()}
    assert [[f(Wn[d].get(t, 0)) for d in NAMES] for t in TERMS] == [
        ['0', '0.301', '0.903', '0'], ['0', '0.250', '0.125', '0.250'], ['0.125', '0.625', '0', '0.375'],
        ['0.301', '0', '0.602', '0'], ['0', '0', '0', '2.408'], ['0.301', '0', '0', '0.903']]
    ov3, ti3 = scores('nnn.bnn'), scores('ntn.bnn')
    assert [ov3[d] for d in NAMES] == [2, 7, 3, 5] and ranking(ov3) == ['d2', 'd4', 'd3', 'd1']
    assert [f(ti3[d]) for d in NAMES] == ['0.426', '0.875', '0.727', '0.625']
    assert ranking(ti3) == ['d2', 'd3', 'd4', 'd1']

    print('# tf-idf: what IDF can change (one-term query car; the ratio r; the one-term query best normalized)')
    s_car = scores('ntn.bnn', {'car': 1})
    assert [f(s_car[d]) for d in NAMES] == ['0.125', '0.625', '0', '0.375']
    assert ranking(s_car) == ranking({d: DOCS[d].get('car', 0) for d in NAMES})
    c_, ratio = idf('car'), idf('insurance') / idf('car')
    assert idf('best') == c_ and f(ratio, 2) == '2.41' and ratio > 2
    assert abs(ti3['d3'] - c_ * (1 + 2 * ratio)) < 1e-12 and abs(ti3['d4'] - 5 * c_) < 1e-12
    assert c_ * (1 + 2 * 2) == 5 * c_                                         # r = 2: d3 and d4 tie
    ntc_ = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    nnc_ = {d: weigh(c, 'nnc') for d, c in DOCS.items()}
    b_ntc = {d: ntc_[d].get('best', 0.0) for d in NAMES}
    b_nnc = {d: nnc_[d].get('best', 0.0) for d in NAMES}
    print('  best, ntc', {d: f(x) for d, x in b_ntc.items()}, ranking(b_ntc),
          '; nnc', {d: f(x) for d, x in b_nnc.items()}, ranking(b_nnc))
    assert [f(b_ntc[d]) for d in NAMES] == ['0', '0.339', '0.114', '0.096'] and ranking(b_ntc) == ['d2', 'd3', 'd4', 'd1']
    assert [f(b_nnc[d]) for d in NAMES] == ['0', '0.365', '0.267', '0.324'] and ranking(b_nnc) == ['d2', 'd4', 'd3', 'd1']
    assert ranking(scores('ntc.ntc', {'best': 1})) == ranking(b_ntc)              # the query side changes nothing
    assert [DOCS[d].get('best', 0) for d in ('d2', 'd3', 'd4')] == [2, 1, 2]
    l_ntn = {d: length(Wn[d]) for d in NAMES}
    l_nnn = {d: length(weigh(DOCS[d], 'nnn')) for d in NAMES}
    assert (f(l_ntn['d4']), f(l_ntn['d3']), f(l_ntn['d4'] / l_ntn['d3'], 2)) == ('2.611', '1.093', '2.39')
    assert (f(l_nnn['d4']), f(l_nnn['d3']), f(l_nnn['d4'] / l_nnn['d3'], 2)) == ('6.164', '3.742', '1.65')

    print('# tf-idf: Problem 1 (adapted from Manning, Raghavan and Schutze 2008, Exercise 6.10, with new term frequencies)')
    p1_tf = {'car': (30, 2, 8), 'auto': (0, 12, 1), 'insurance': (0, 12, 9), 'best': (9, 0, 4)}
    p1_idf = {'car': 1.65, 'auto': 2.08, 'insurance': 1.62, 'best': 1.5}
    p1_w = {t: [c * p1_idf[t] for c in cs] for t, cs in p1_tf.items()}
    for t, ws in p1_w.items():
        print(f'  {t}: ' + ', '.join(f(w, 2) for w in ws))
    assert [f(x, 2) for x in p1_w['car']] == ['49.50', '3.30', '13.20']
    assert [f(x, 2) for x in p1_w['auto']] == ['0', '24.96', '2.08']
    assert [f(x, 2) for x in p1_w['insurance']] == ['0', '19.44', '14.58']
    assert [f(x, 2) for x in p1_w['best']] == ['13.50', '0', '6.00']
    p1_s = [p1_w['car'][i] + p1_w['insurance'][i] for i in range(3)]
    assert [f(x, 2) for x in p1_s] == ['49.50', '22.74', '27.78']
    assert sorted(range(3), key=lambda i: -p1_s[i]) == [0, 2, 1]                  # Doc1, Doc3, Doc2

    print('# tf-idf: Problem 2, query auto insurance on the running example')
    qa = {'auto': 1, 'insurance': 1}
    ov, ti = scores('nnn.bnn', qa), scores('ntn.bnn', qa)
    print('  overlap', ov, ranking(ov), ' tf-idf', {d: f(x) for d, x in ti.items()}, ranking(ti))
    assert ov == {'d1': 1.0, 'd2': 1.0, 'd3': 5.0, 'd4': 0.0}
    assert [f(ti[d]) for d in NAMES] == ['0.301', '0.301', '1.505', '0']
    assert (f(Wn['d3']['auto']), f(Wn['d3']['insurance'])) == ('0.903', '0.602')

    print('# tf-idf: Problem 3, a fifth document (car 2, insurance 1, best 1) changes every IDF')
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

    print("# tf-idf: Problem 4, Sparck Jones's stepped weight f(N) - f(n) + 1 (Cranfield, N = 200)")

    def fceil(x):                                # the whole number m with 2^(m-1) < x <= 2^m
        return (x - 1).bit_length()

    def stepped(n, n_docs=200):
        return fceil(n_docs) - fceil(n) + 1
    for x in range(1, 5000):
        m = fceil(x)
        assert 2 ** (m - 1) < x <= 2 ** m and m == math.ceil(math.log2(x))
    ns = (3, 7, 15, 43, 90, 200)
    print('  f(n)', [fceil(n) for n in ns], 'weights', [stepped(n) for n in ns],
          'log2(200/n)+1', [f(math.log2(200 / n) + 1) for n in ns], 'log10(200/n)', [f(math.log10(200 / n)) for n in ns])
    assert fceil(200) == 8 and 128 < 200 <= 256
    assert [fceil(n) for n in ns] == [2, 3, 4, 6, 7, 8] and [stepped(n) for n in ns] == [7, 6, 5, 3, 2, 1]
    assert [f(math.log2(200 / n) + 1) for n in ns] == ['7.059', '5.837', '4.737', '3.218', '2.152', '1.000']
    assert [f(math.log10(200 / n)) for n in ns] == ['1.824', '1.456', '1.125', '0.668', '0.347', '0']
    assert stepped(15) + stepped(43) == 8 and stepped(3) + stepped(7) == 13
    assert f(math.log10(200 / 15) + math.log10(200 / 43)) == '1.793'
    assert f(math.log10(200 / 3) + math.log10(200 / 7)) == '3.280'
    assert f(max(abs(stepped(n) - (math.log2(200 / n) + 1)) for n in range(1, 201))) == '0.633'
    for n_docs in range(1, 600):                 # within 1 of log2(N/n) + 1, and never rising with n
        assert all(stepped(n, n_docs) >= stepped(n + 1, n_docs) for n in range(1, n_docs))
        assert all(abs(stepped(n, n_docs) - (math.log2(n_docs / n) + 1)) < 1 for n in range(1, n_docs + 1))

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

    print("# cosine: the figure's two-term example, q = (1, 1), d = (3, 1), d' = (6, 2)")
    fq, fd, fd2 = {'x': 1, 'y': 1}, {'x': 3, 'y': 1}, {'x': 6, 'y': 2}
    assert (f(math.dist([1, 1], [3, 1]), 2), f(math.dist([1, 1], [6, 2]), 2)) == ('2.00', '5.10')
    assert f(cosine(fq, fd)) == f(cosine(fq, fd2)) == '0.894' and dot(fq, fd) == 4 and dot(fq, fd2) == 8
    assert f(math.degrees(math.acos(cosine(fq, fd))), 1) == '26.6'
    assert f(math.sqrt(2 * (1 - cosine(fq, fd)))) == '0.460'

    print('# cosine: three rankings of the unnormalized TF-IDF vectors')
    dp = {d: dot(W[d], q) for d in NAMES}
    cs = {d: cosine(W[d], q) for d in NAMES}
    ln = {d: length(W[d]) for d in NAMES}
    dist = {d: math.dist(vec(W[d]), vec(q)) for d in NAMES}
    print('  dot', {d: f(x) for d, x in dp.items()}, ranking(dp))
    print('  cos', {d: f(x) for d, x in cs.items()}, ranking(cs))
    print('  dist', {d: f(x) for d, x in dist.items()}, sorted(NAMES, key=lambda d: dist[d]))
    print('  length', {d: f(x) for d, x in ln.items()}, 'query', f(length(q)))
    assert [f(q[t]) for t in ('best', 'car', 'insurance')] == ['0.125', '0.125', '0.301'] and f(length(q)) == '0.349'
    assert f(length(Wn['d1'])) == '0.444' and Wn['d1'] == W['d1']
    assert [f(dp[d]) for d in NAMES] == ['0.106', '0.109', '0.197', '0.078']
    assert [f(ln[d]) for d in NAMES] == ['0.444', '0.737', '1.093', '2.611']
    assert [f(cs[d]) for d in NAMES] == ['0.686', '0.425', '0.516', '0.086']
    assert [f(dist[d]) for d in NAMES] == ['0.326', '0.668', '0.960', '2.605']
    assert ranking(dp) == ['d3', 'd2', 'd1', 'd4'] and ranking(cs) == ['d1', 'd3', 'd2', 'd4']
    assert sorted(NAMES, key=lambda d: dist[d]) == ['d1', 'd2', 'd3', 'd4'] == sorted(NAMES, key=lambda d: ln[d])
    assert f(math.dist([0] * len(TERMS), vec(q))) == '0.349'                      # an empty document
    for d in NAMES:                                    # dot = |q| |d| cos
        assert abs(dp[d] - length(q) * ln[d] * cs[d]) < 1e-12
    half = {d: dp[d] - ln[d] ** 2 / 2 for d in NAMES}   # distance ranking = ranking by q.d - |d|^2/2
    print('  q.d - |d|^2/2:', {d: f(x) for d, x in half.items()}, ranking(half))
    assert ranking(half) == sorted(NAMES, key=lambda d: dist[d])
    assert [r(half[d]) for d in NAMES] == [0.008, -0.162, -0.400, -3.331]
    assert [f(half[d]) for d in NAMES] == ['0.008', '-0.162', '-0.400', '-3.331']
    print(f'  d1 against d3: cosine ratio {cs["d1"] / cs["d3"]:.3f}, length ratio {ln["d3"] / ln["d1"]:.3f}')
    assert r(cs['d1'] / cs['d3']) == 1.329 and r(ln['d3'] / ln['d1']) == 2.462
    assert r(ln['d1'] * cs['d1']) == 0.304 and r(ln['d3'] * cs['d3']) == 0.564
    assert r(ln['d2'] * cs['d2']) == 0.313 and r(ln['d4'] * cs['d4']) == 0.224

    print('# cosine: the normalized (ntc) table, and distances between unit vectors')
    Wc = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    qc = weigh(QUERY, 'ntc')
    assert [[f(Wc[d].get(t, 0)) for t in TERMS] for d in NAMES] == [
        ['0', '0', '0.282', '0.678', '0', '0.678'], ['0.408', '0.339', '0.848', '0', '0', '0'],
        ['0.827', '0.114', '0', '0.551', '0', '0'], ['0', '0.096', '0.144', '0', '0.922', '0.346']]
    assert [f(qc.get(t, 0)) for t in TERMS] == ['0', '0.358', '0.358', '0.862', '0', '0']
    assert f(dot(Wc['d1'], qc)) == '0.686' and f(W['d4']['loan']) == '2.408'
    distc = {d: math.dist(vec(Wc[d]), vec(qc)) for d in NAMES}
    assert [f(distc[d]) for d in NAMES] == ['0.793', '1.073', '0.984', '1.352']
    for d in NAMES:
        assert abs(distc[d] - math.sqrt(2 * (1 - cs[d]))) < 1e-12
    assert sorted(NAMES, key=lambda d: distc[d]) == ranking(cs)

    print('# cosine: the headline doubled')
    w1x2 = weigh({t: 2 * c for t, c in DOCS['d1'].items()}, 'ntn')
    d1x2 = math.dist(vec(w1x2), vec(q))
    print(f'  dot {dot(w1x2, q):.3f}, cosine {cosine(w1x2, q):.3f}, distance {f(dist["d1"])} -> {d1x2:.3f}')
    assert (f(dot(w1x2, q)), f(cosine(w1x2, q)), f(d1x2)) == ('0.212', '0.686', '0.696')
    assert dist['d2'] < d1x2 < dist['d3']                                       # second, behind d2 at 0.668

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

    print('# cosine: the three novels (counts of Manning, Raghavan and Schutze 2008, Figure 6.12, plus wuthering)')
    novels = {'SaS': {'affection': 115, 'jealous': 10, 'gossip': 2},
              'PaP': {'affection': 58, 'jealous': 7},
              'WH': {'affection': 20, 'jealous': 11, 'gossip': 6, 'wuthering': 38}}
    nv = {k: weigh(c, 'lnc') for k, c in novels.items()}
    pairs3 = [('SaS', 'PaP'), ('SaS', 'WH'), ('PaP', 'WH')]
    print('  log tf, unit vectors:', {k: {t: f(x) for t, x in v.items()} for k, v in nv.items()},
          'pair cosines', [f(dot(nv[a], nv[b])) for a, b in pairs3])
    assert [r(nv['SaS'][t]) for t in ('affection', 'jealous', 'gossip')] == [0.789, 0.515, 0.335]
    assert [f(nv['PaP'][t]) for t in ('affection', 'jealous')] == ['0.832', '0.555']
    assert [f(nv['WH'][t]) for t in ('affection', 'jealous', 'gossip', 'wuthering')] == ['0.524', '0.465', '0.405', '0.588']
    assert [f(dot(nv[a], nv[b])) for a, b in pairs3] == ['0.942', '0.789', '0.694']
    nraw = {k: weigh(c, 'nnc') for k, c in novels.items()}
    print('  raw counts, four terms:', [f(dot(nraw[a], nraw[b])) for a, b in pairs3])
    assert f(dot(nraw['SaS'], nraw['PaP'])) == '0.999'
    assert [f(dot(nraw[a], nraw[b]), 2) for a, b in pairs3[1:]] == ['0.47', '0.47']   # "about 0.47"
    # the textbook's three terms on raw counts; it prints 0.888 and 0.074 from rounded weights
    n3 = {k: weigh({t: c for t, c in v.items() if t != 'wuthering'}, 'nnc') for k, v in novels.items()}
    assert [f(dot(n3[a], n3[b])) for a, b in pairs3[:2]] == ['0.999', '0.889']
    assert [f(n3['SaS']['affection']), f(n3['PaP']['affection'])] == ['0.996', '0.993']
    assert (f(n3['PaP']['jealous']), f(n3['SaS']['jealous']), f(n3['SaS']['gossip'])) == ('0.120', '0.087', '0.017')
    jg3 = {k: (n3[k].get('jealous', 0) + n3[k].get('gossip', 0)) / math.sqrt(2) for k in novels}
    assert [f(jg3[k]) for k in ('WH', 'PaP', 'SaS')] == ['0.509', '0.085', '0.073']

    print('# cosine: the query jealous gossip with and without query normalization')
    unnorm = {k: nv[k].get('jealous', 0) + nv[k].get('gossip', 0) for k in novels}
    print('  sum of normalized jealous and gossip weights:', {k: f(x) for k, x in unnorm.items()},
          '; divided by sqrt 2:', {k: f(x / math.sqrt(2)) for k, x in unnorm.items()})
    assert [r(unnorm[k]) for k in ('WH', 'SaS', 'PaP')] == [0.870, 0.851, 0.555]
    assert [f(unnorm[k]) for k in ('WH', 'SaS', 'PaP')] == ['0.870', '0.851', '0.555']
    assert [r(unnorm[k] / math.sqrt(2)) for k in ('WH', 'SaS', 'PaP')] == [0.615, 0.601, 0.393]

    print('# cosine: Problems 1 and 2 (adapted from Manning, Raghavan and Schutze 2008, Exercises 6.10 and 6.15 to 6.17, '
          'with new numbers)')
    order = ['car', 'auto', 'insurance', 'best']
    c_idf = {'car': 1.2, 'auto': 2.0, 'insurance': 2.4, 'best': 1.0}
    c_tf = {'car': (12, 2, 5), 'auto': (1, 15, 0), 'insurance': (0, 4, 3), 'best': (6, 0, 4)}
    cw = {t: [c * c_idf[t] for c in c_tf[t]] for t in order}
    assert [[f(x, 1) for x in cw[t]] for t in order] == [
        ['14.4', '2.4', '6.0'], ['2.0', '30.0', '0'], ['0', '9.6', '7.2'], ['6.0', '0', '4.0']]
    css = [sum(cw[t][i] ** 2 for t in order) for i in range(3)]
    cl = [math.sqrt(x) for x in css]
    cn = {t: [cw[t][i] / cl[i] for i in range(3)] for t in order}
    print('  sums of squares', [f(x, 2) for x in css], 'lengths', [f(x, 2) for x in cl],
          'normalized', {t: [f(x) for x in cn[t]] for t in order})
    assert [f(x, 2) for x in css] == ['247.36', '997.92', '103.84']
    assert [f(cw['car'][0] ** 2, 2), f(cw['car'][1] ** 2, 2), f(cw['insurance'][1] ** 2, 2), f(cw['insurance'][2] ** 2, 2)] \
        == ['207.36', '5.76', '92.16', '51.84']
    assert [f(x, 2) for x in cl] == ['15.73', '31.59', '10.19']
    assert [[f(x) for x in cn[t]] for t in order] == [
        ['0.916', '0.076', '0.589'], ['0.127', '0.950', '0'], ['0', '0.304', '0.707'], ['0.381', '0', '0.393']]
    assert [f(r(cn[t][0]) ** 2) for t in ('car', 'auto', 'best')] == ['0.839', '0.016', '0.145']
    assert f(sum(r(cn[t][0]) ** 2 for t in order)) == '1.000'
    for i in range(3):
        assert abs(sum(cn[t][i] ** 2 for t in order) - 1) < 1e-12
    pa = [cn['car'][i] + cn['insurance'][i] for i in range(3)]
    ql2 = math.sqrt(1.2 ** 2 + 2.4 ** 2)
    qw2 = (1.2 / ql2, 2.4 / ql2)
    pb_car = [qw2[0] * cn['car'][i] for i in range(3)]
    pb_ins = [qw2[1] * cn['insurance'][i] for i in range(3)]
    pb = [pb_car[i] + pb_ins[i] for i in range(3)]
    print('  (a)', [f(x) for x in pa], [f(x / math.sqrt(2)) for x in pa], '(b)', [f(x) for x in pb])
    assert [f(x) for x in pa] == ['0.916', '0.380', '1.295']
    assert [f(x / math.sqrt(2)) for x in pa] == ['0.647', '0.269', '0.916']
    assert f(ql2 ** 2, 1) == '7.2' and f(ql2) == '2.683' and [f(x) for x in qw2] == ['0.447', '0.894']
    assert [f(x) for x in pb_car] == ['0.409', '0.034', '0.263'] and [f(x) for x in pb_ins] == ['0', '0.272', '0.632']
    assert [f(x) for x in pb] == ['0.409', '0.306', '0.895']
    by_score = lambda s: sorted(range(3), key=lambda i: -s[i])          # noqa: E731
    assert by_score(pa) == by_score(pb) == [2, 0, 1]                          # Doc3, Doc1, Doc2
    pu = [cw['car'][i] + cw['insurance'][i] for i in range(3)]
    assert [f(x, 1) for x in pu] == ['14.4', '12.0', '13.2'] and by_score(pu) == [0, 2, 1]

    print('# cosine: Problem 3, how many copies of the headline put it first by dot product')
    for k in (1, 2, 3):
        print(f'  {k} copies: dot {k * dp["d1"]:.3f} against d3 {dp["d3"]:.3f}')
    assert r(dp['d3'] / dp['d1']) == 1.853 and 2 * dp['d1'] > dp['d3'] > dp['d1']
    assert r(2 * dp['d1']) == 0.212 and f(dp['d3'] / dp['d1'], 2) == '1.85'

    # ---------------------------------------------------------------- computing-vector-scores
    print('\n# computing: the four Arctic sentences, lnc.btn, every query term and only those with IDF >= 0.2')
    ad = arctic_docs()
    aq = ['arctic', 'climat', 'warm']
    assert [list(c) for c in ad.values()] == [
        ['arctic', 'sea', 'ic', 'declin', 'climat', 'warm'], ['warm', 'climat', 'threaten', 'arctic', 'seabird', 'food'],
        ['climat', 'model', 'predict', 'warmer', 'winter', 'europ'], ['seabird', 'arctic', 'field', 'guid']]
    assert all(v == 1 for c in ad.values() for v in c.values())
    alens = {d: length(weigh(c, 'lnn')) for d, c in ad.items()}
    assert [f(alens[d]) for d in ad] == ['2.449', '2.449', '2.449', '2.000']
    assert [df(t, ad) for t in aq] == [3, 3, 2] and [f(idf(t, ad)) for t in aq] == ['0.125', '0.125', '0.301']

    def arctic_run(skip=None):
        acc = {}
        for t in aq:
            w = idf(t, ad)
            if skip is not None and w < skip:
                continue
            for d, c in ad.items():
                if t in c:
                    acc[d] = acc.get(d, 0.0) + (1 + math.log10(c[t])) * w
        return acc, {d: acc[d] / alens[d] for d in acc}
    acc0, sc0 = arctic_run()
    assert {d: f(x) for d, x in acc0.items()} == {'d1': '0.551', 'd2': '0.551', 'd3': '0.125', 'd4': '0.125'}
    assert {d: f(x) for d, x in sc0.items()} == {'d1': '0.225', 'd2': '0.225', 'd3': '0.051', 'd4': '0.062'}
    assert ranking(sc0) == ['d1', 'd2', 'd4', 'd3']
    assert sum(df(t, ad) for t in aq) == 8 and df('arctic', ad) + df('climat', ad) == 6
    acc2, sc2 = arctic_run(0.2)
    assert len(acc2) == 2 and df('warm', ad) == 2 and {d: f(x) for d, x in sc2.items()} == {'d1': '0.123', 'd2': '0.123'}

    print('# computing: the running example traced term at a time and document at a time (lnc.btn, best car insurance)')
    lens_l = lnc_lengths()
    assert [f(lens_l[d]) for d in NAMES] == ['1.732', '2.362', '2.208', '2.937']
    assert [f(1 + math.log10(tf)) for tf in (2, 5, 3)] == ['1.301', '1.699', '1.477']
    tr3 = taat_trace(['best', 'car', 'insurance'])
    assert [(t, f(wq)) for t, wq, _ in tr3] == [('best', '0.125'), ('car', '0.125'), ('insurance', '0.301')]
    assert [{d: f(x) for d, x in sorted(acc.items())} for _, _, acc in tr3] == [
        {'d2': '0.163', 'd3': '0.125', 'd4': '0.163'},
        {'d1': '0.125', 'd2': '0.375', 'd3': '0.125', 'd4': '0.347'},
        {'d1': '0.426', 'd2': '0.375', 'd3': '0.517', 'd4': '0.347'}]
    exact = {d: tr3[-1][2][d] / lens_l[d] for d in tr3[-1][2]}
    assert [f(exact[d]) for d in NAMES] == ['0.246', '0.159', '0.234', '0.118']
    assert ranking(exact)[:2] == ['d1', 'd3']
    # the page's code prints the full floats, shown truncated as 0.2459... and 0.2339...
    assert (f'{exact["d1"]:.10f}'[:6], f'{exact["d3"]:.10f}'[:6]) == ('0.2459', '0.2339')
    dt2 = daat_trace(['best', 'car', 'insurance'], k=2)
    assert [(d, f(s), a) for d, s, a, _ in dt2] == [
        ('d1', '0.246', 'push'), ('d2', '0.159', 'push'), ('d3', '0.234', 'replace d2'), ('d4', '0.118', 'discard')]
    assert [(d, f(s)) for s, d in dt2[-1][3]] == [('d3', '0.234'), ('d1', '0.246')]

    print('# computing: Problems 1 and 2, the query auto insurance term at a time and document at a time (lnc.btn)')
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
    steps = [(x[0], f(x[1]), x[2]) for x in daat_trace(['auto', 'insurance'], k=1)]
    assert steps == [('d1', '0.174', 'push'), ('d2', '0.127', 'discard'), ('d3', '0.379', 'replace d1')]

    print('# computing: Problem 4, champion lists on the running example, query best car insurance, K = 2')
    wl = {d: weigh(c, 'lnc') for d, c in DOCS.items()}
    for rr in (1, 2):
        champ = {t: sorted((d for d in NAMES if t in wl[d]), key=lambda d: (-wl[d][t], d))[:rr] for t in QUERY}
        cand = sorted(set(d for c in champ.values() for d in c))
        top = sorted(cand, key=lambda d: -exact[d])[:2]
        print(f'  r = {rr}: champion lists {champ}, candidates {cand}, top 2 {top}; exact top 2 {ranking(exact)[:2]}')
        assert (top == ranking(exact)[:2]) == (rr == 2)
        assert top == (['d3', 'd2'] if rr == 1 else ['d1', 'd3'])
    print('  lnc weights:', {t: {d: f(wl[d][t]) for d in NAMES if t in wl[d]} for t in QUERY})
    assert [r(wl[d]['best']) for d in ('d2', 'd3', 'd4')] == [0.551, 0.453, 0.443]
    assert [r(wl[d]['car']) for d in ('d1', 'd2', 'd4')] == [0.577, 0.719, 0.503]
    assert [r(wl[d]['insurance']) for d in ('d1', 'd3')] == [0.577, 0.589]

    # ---------------------------------------------------------------- tf-idf-variants
    print('\n# variants: sublinear and maximum term frequency normalization')
    assert [f(1 + math.log10(tf), 1) for tf in (1, 2, 10, 20, 100)] == ['1.0', '1.3', '2.0', '2.3', '3.0']
    assert f(1 + math.log10(5), 2) == '1.70'

    def ntf(tf, tfmax, a=0.4):
        return a + (1 - a) * tf / tfmax
    assert (f(ntf(1, 10), 2), f(ntf(5, 10), 1), f(ntf(10, 10), 1)) == ('0.46', '0.7', '1.0')
    assert [f(tf_weight('a', DOCS['d2'][t], 5), 1) for t in ('car', 'best', 'auto')] == ['1.0', '0.7', '0.6']
    assert tf_weight('a', 5, 5) == 1.0 and tf_weight('a', 5, 20) == 0.625   # the figure's caption

    print('# variants: lnc.ltc on Example 6.4 of Manning, Raghavan and Schutze (2008), N = 1,000,000')
    n64 = 1_000_000
    df64 = {'auto': 5000, 'best': 50_000, 'car': 10_000, 'insurance': 1000}
    q64 = {t: math.log10(n64 / df64[t]) for t in ('best', 'car', 'insurance')}       # tf 1, so 1 x idf
    d64 = {'auto': 1, 'car': 1, 'insurance': 2}
    ql64, dl64 = length(q64), length(weigh(d64, 'lnn'))
    qn64, dn64 = {t: x / ql64 for t, x in q64.items()}, weigh(d64, 'lnc')
    pr64 = {t: qn64[t] * dn64[t] for t in ('car', 'insurance')}
    print('  query', {t: f(x) for t, x in q64.items()}, 'length', f(ql64), 'normalized', {t: f(x) for t, x in qn64.items()},
          '; document length', f(dl64), 'normalized', {t: f(x) for t, x in dn64.items()},
          '; products', {t: f(x) for t, x in pr64.items()}, 'score', f(sum(pr64.values())))
    assert [f(q64[t], 1) for t in ('best', 'car', 'insurance')] == ['1.3', '2.0', '3.0']
    assert f(ql64, 2) == '3.83' and [f(qn64[t], 2) for t in ('best', 'car', 'insurance')] == ['0.34', '0.52', '0.78']
    assert f(1 + math.log10(2), 1) == '1.3' and f(dl64, 2) == '1.92'
    assert [f(dn64[t], 2) for t in ('auto', 'car', 'insurance')] == ['0.52', '0.52', '0.68']
    assert [f(pr64[t], 2) for t in ('car', 'insurance')] == ['0.27', '0.53'] and f(sum(pr64.values()), 2) == '0.80'

    print('# variants: lnc.ltc on the running example, d3 and d1 in full')
    qlc = weigh(QUERY, 'ltc')
    assert f(length(weigh(QUERY, 'ltn'))) == '0.349'
    assert [f(qlc[t]) for t in ('best', 'car', 'insurance')] == ['0.358', '0.358', '0.862']
    w3 = weigh(DOCS['d3'], 'lnn')
    assert [f(w3[t]) for t in ('auto', 'best', 'insurance')] == ['1.477', '1.000', '1.301'] and f(lens_l['d3']) == '2.208'
    assert [f(wl['d3'][t]) for t in ('auto', 'best', 'insurance')] == ['0.669', '0.453', '0.589']
    assert [f(wl['d3'][t] * qlc[t]) for t in ('best', 'insurance')] == ['0.162', '0.508'] and f(dot(wl['d3'], qlc)) == '0.670'
    assert f(1 / math.sqrt(3)) == f(wl['d1']['car']) == '0.577' and f(dot(wl['d1'], qlc)) == '0.705'

    print('# variants: eight SMART schemes on the running example')
    def row8(scheme):                            # d1 to d4, then the ranking
        sc = scores(scheme)
        return [f(sc[d]) for d in NAMES] + [', '.join(ranking(sc))]
    assert row8('nnn.bnn') == ['2.000', '7.000', '3.000', '5.000', 'd2, d4, d3, d1']
    assert row8('ntn.bnn') == ['0.426', '0.875', '0.727', '0.625', 'd2, d3, d4, d1']
    assert row8('ntn.ntn') == ['0.106', '0.109', '0.197', '0.078', 'd3, d2, d1, d4']
    assert row8('ntc.ntc') == ['0.686', '0.425', '0.516', '0.086', 'd1, d3, d2, d4']
    assert row8('ltc.ltc') == ['0.686', '0.333', '0.632', '0.114', 'd1, d3, d2, d4']
    assert row8('lnc.ltc') == ['0.705', '0.455', '0.670', '0.339', 'd1, d3, d2, d4']
    assert row8('anc.atc') == ['0.705', '0.447', '0.655', '0.331', 'd1, d3, d2, d4']
    assert row8('bnc.btc') == ['0.705', '0.413', '0.705', '0.358', 'd1, d3, d2, d4']
    sb = scores('bnc.btc')
    assert abs(sb['d1'] - sb['d3']) < 1e-12                                     # d1 = d3 under Boolean weights

    print('# variants: Problem 1 (adapted from Manning, Raghavan and Schutze 2008, Exercise 6.19, with new numbers), '
          'lnc.ltn, N = 5,000,000')
    n_p1 = 5_000_000
    df_p1 = {'wind': 20_000, 'turbines': 5000, 'offshore': 50_000, 'farms': 100_000}
    idf_p1 = {t: math.log10(n_p1 / n) for t, n in df_p1.items()}
    doc_p1 = {'wind': 2, 'turbines': 1, 'offshore': 1, 'farms': 1}
    q_p1 = {t: 1 * idf_p1[t] for t in ('wind', 'turbines')}                    # ltn: tf weight 1 times IDF
    dw_p1, dn_p1 = weigh(doc_p1, 'lnn'), weigh(doc_p1, 'lnc')
    pr_p1 = {t: q_p1[t] * dn_p1[t] for t in q_p1}
    s_p1 = sum(pr_p1.values())
    print('  idf', {t: f(x) for t, x in idf_p1.items()}, 'document length', f(length(dw_p1)),
          'normalized', {t: f(x) for t, x in dn_p1.items()}, 'products', {t: f(x) for t, x in pr_p1.items()},
          'score', f(s_p1), 'cosine', f(s_p1 / length(q_p1)))
    assert [f(idf_p1[t]) for t in df_p1] == ['2.398', '3.000', '2.000', '1.699']
    assert (n_p1 // df_p1['wind'], n_p1 // df_p1['turbines'], n_p1 // df_p1['farms']) == (250, 1000, 50)
    assert f(dw_p1['wind']) == '1.301' and f(length(dw_p1) ** 2) == '4.693' and f(length(dw_p1)) == '2.166'
    assert [f(dn_p1[t]) for t in ('wind', 'turbines', 'offshore', 'farms')] == ['0.601', '0.462', '0.462', '0.462']
    assert [f(pr_p1[t]) for t in ('wind', 'turbines')] == ['1.440', '1.385']
    assert f(s_p1) == '2.825' and f(s_p1, 2) == '2.83'
    assert f(length(q_p1)) == '3.841' and f(s_p1 / length(q_p1)) == '0.736'
    short_p1 = {'wind': 2, 'turbines': 1}                                       # wind turbines wind
    assert f(length(weigh(short_p1, 'lnn'))) == '1.641' and f(dot(weigh(short_p1, 'lnc'), q_p1)) == '3.729'

    print('# variants: Problem 2, lnc.ltc in full for d2 and d4')
    for d in ('d2', 'd4'):
        w_raw = weigh(DOCS[d], 'lnn')
        print(f'  {d}: wf', {t: f(x) for t, x in w_raw.items()}, 'length', f(length(w_raw)),
              'normalized', {t: f(x) for t, x in wl[d].items()},
              'products', {t: f(wl[d].get(t, 0) * qlc[t]) for t in qlc}, 'score', f(dot(wl[d], qlc)))
    assert [f(x) for x in weigh(DOCS['d2'], 'lnn').values()] == ['1.000', '1.301', '1.699']
    assert [f(x) for x in weigh(DOCS['d4'], 'lnn').values()] == ['1.301', '1.477', '1.602', '1.477']
    assert [r(wl['d2'][t]) for t in ('auto', 'best', 'car')] == [0.423, 0.551, 0.719]
    assert [r(wl['d2'].get(t, 0) * qlc[t]) for t in ('best', 'car', 'insurance')] == [0.197, 0.257, 0]
    assert [r(wl['d4'][t]) for t in ('best', 'car', 'loan', 'rate')] == [0.443, 0.503, 0.546, 0.503]
    assert [r(wl['d4'].get(t, 0) * qlc[t]) for t in ('best', 'car', 'insurance')] == [0.159, 0.180, 0]
    assert f(wl['d4']['car'] * qlc['car']) == '0.180'
    assert r(dot(wl['d2'], qlc)) == 0.455 and r(dot(wl['d4'], qlc)) == 0.339
    assert r(lens_l['d2'] ** 2) == 5.579 and r(lens_l['d4'] ** 2) == 8.623

    print('# variants: Problem 3, pivoted normalization of the lnc lengths, pivot = their mean')
    p = sum(lens_l.values()) / N
    num = {d: dot(weigh(DOCS[d], 'lnn'), qlc) for d in NAMES}          # before document normalization
    print(f'  pivot {p:.3f}; numerators', {d: f(x) for d, x in num.items()})
    assert r(p) == 2.310 and [r(num[d]) for d in NAMES] == [1.220, 1.074, 1.480, 0.994]
    assert f(p) == '2.310' and [f(num[d]) for d in NAMES] == ['1.220', '1.074', '1.480', '0.994']
    piv_rows = {}
    for s in (1.0, 0.75, 0.5):
        div = {d: (1 - s) * p + s * lens_l[d] for d in NAMES}
        sc = {d: num[d] / div[d] for d in NAMES}
        piv_rows[s] = (div, sc)
        print(f'  s = {s}: divisors', {d: f(x) for d, x in div.items()}, 'scores', {d: f(x) for d, x in sc.items()}, ranking(sc))
    assert [f(piv_rows[1.0][1][d]) for d in NAMES] == ['0.705', '0.455', '0.670', '0.339']
    assert [r(piv_rows[0.75][0][d]) for d in NAMES] == [1.876, 2.349, 2.233, 2.780]
    assert [r(piv_rows[0.75][1][d]) for d in NAMES] == [0.650, 0.457, 0.663, 0.358]
    assert [r(piv_rows[0.5][0][d]) for d in NAMES] == [2.021, 2.336, 2.259, 2.623]
    assert [r(piv_rows[0.5][1][d]) for d in NAMES] == [0.604, 0.460, 0.655, 0.379]
    assert f(piv_rows[0.75][0]['d4']) == '2.780' and [f(piv_rows[0.75][1][d]) for d in ('d1', 'd2')] == ['0.650', '0.457']
    assert f(piv_rows[0.5][1]['d2']) == '0.460'
    assert ranking(piv_rows[1.0][1]) == ['d1', 'd3', 'd2', 'd4']
    assert ranking(piv_rows[0.75][1]) == ranking(piv_rows[0.5][1]) == ['d3', 'd1', 'd2', 'd4']
    # slope at which d1 and d3 tie: num1 / ((1-s) p + s l1) = num3 / ((1-s) p + s l3)
    n1, n3, l1, l3 = num['d1'], num['d3'], lens_l['d1'], lens_l['d3']
    s_tie = p * (n3 - n1) / (p * (n3 - n1) + n1 * l3 - n3 * l1)
    print(f'  d1 and d3 tie at s = {s_tie:.3f}')
    assert r(n1 * l3) == 2.694 and r(n3 * l1) == 2.563 and r(n3 - n1) == 0.260 and f(n3 - n1) == '0.260'
    assert r((n1 * l3 - n3 * l1) / (p * (n3 - n1))) == 0.218
    assert f(1 + (n1 * l3 - n3 * l1) / (p * (n3 - n1))) == '1.218'
    assert (r(0.25 * p), r(0.75 * l1), r(0.5 * p), r(0.5 * l1)) == (0.577, 1.299, 1.155, 0.866)
    assert r(s_tie) == 0.821

    # ---------------------------------------------------------------- document-similarity
    print('\n# similarity: all pairs on the running example under three weightings, intermediate vectors')
    for name, sch in [('tf', 'nnc'), ('tf-idf', 'ntc'), ('wf-idf', 'ltc')]:
        raw_v = {d: weigh(c, sch[:2] + 'n') for d, c in DOCS.items()}
        V = {d: weigh(c, sch) for d, c in DOCS.items()}
        print(f'  {name}: lengths', {d: f(length(raw_v[d])) for d in NAMES})
        for t in TERMS:
            print(f'    {t}:', [f(V[d].get(t, 0)) for d in NAMES])
    tfv = {d: weigh(c, 'nnc') for d, c in DOCS.items()}
    ltv = {d: weigh(c, 'ltc') for d, c in DOCS.items()}
    ntv = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    six = [(a, b) for i, a in enumerate(NAMES) for b in NAMES[i + 1:]]
    assert [f(dot(tfv[a], tfv[b])) for a, b in six] == ['0.527', '0.309', '0.562', '0.244', '0.563', '0.087']
    assert [f(dot(ntv[a], ntv[b])) for a, b in six] == ['0.239', '0.374', '0.275', '0.376', '0.154', '0.011']
    assert [f(dot(ltv[a], ltv[b])) for a, b in six] == ['0.148', '0.439', '0.324', '0.632', '0.149', '0.031']
    top_pair = lambda V: max(six, key=lambda ab: dot(V[ab[0]], V[ab[1]]))    # noqa: E731
    assert (top_pair(tfv), top_pair(ntv), top_pair(ltv)) == (('d2', 'd4'), ('d2', 'd3'), ('d2', 'd3'))
    assert [r(length(weigh(DOCS[d], 'nnn'))) for d in NAMES] == [1.732, 5.477, 3.742, 6.164]
    assert [r(length(weigh(DOCS[d], 'ltn'))) for d in NAMES] == [0.444, 0.403, 0.606, 1.090]
    assert [f(length(weigh(DOCS[d], 'ltn'))) for d in NAMES] == ['0.444', '0.403', '0.606', '1.090']
    assert [f(length(weigh(DOCS[d], 'ntn'))) for d in NAMES] == ['0.444', '0.737', '1.093', '2.611']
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
    assert r(tf_pairs[4], 4) == 0.5627 and r(tf_pairs[2], 4) == 0.5620 and f(tf_pairs[2], 4) == '0.5620'
    for (a, b), x in zip(six, tf_pairs):
        assert abs(dot(tfv[a], tfv[b]) - x) < 1e-12
    assert [r(tfv['d1'][t]) for t in ('car', 'insurance', 'rate')] == [0.577, 0.577, 0.577]
    assert (r(ntv['d1']['car'] * ntv['d4']['car']), r(ntv['d1']['rate'] * ntv['d4']['rate'])) == (0.040, 0.235)
    assert f(ntv['d1']['car'] * ntv['d4']['car']) == '0.040'
    assert r(dot(ntv['d1'], ntv['d4'])) == 0.275
    assert (r(ltv['d1']['car'] * ltv['d4']['car']), r(ltv['d1']['rate'] * ltv['d4']['rate'])) == (0.048, 0.277)
    assert r(dot(ltv['d1'], ltv['d4'])) == 0.324 and r(ltv['d1']['insurance'] * ltv['d3']['insurance']) == 0.439
    assert r(dot(ltv['d2'], ltv['d3'])) == 0.632 and 10_788 ** 2 == 116_380_944
    assert r(tfv['d2']['best'] * tfv['d4']['best']) == 0.118 and r(tfv['d2']['car'] * tfv['d4']['car']) == 0.444
    assert r(ltv['d2']['auto'] * ltv['d3']['auto']) == 0.549 and r(ltv['d2']['best'] * ltv['d3']['best']) == 0.083
    assert r(ntv['d2']['auto'] * ntv['d3']['auto']) == 0.338 and r(ntv['d2']['best'] * ntv['d3']['best']) == 0.039
    assert r(ntv['d1']['insurance'] * ntv['d3']['insurance']) == 0.374
    print('  top pairs: tf d2-d4 = 0.118 + 0.444; tf-idf d2-d3 = 0.338 + 0.039, d1-d3 = 0.374; wf-idf d2-d3 = 0.549 + 0.083')

    print('# similarity: partial products of the inverted-index method on the running example')
    post = postings()
    gen = {t: [(a[0], b[0]) for i, a in enumerate(pl) for b in pl[i + 1:]] for t, pl in post.items()}
    assert [df(t) for t in TERMS] == [2, 3, 3, 2, 1, 2]
    assert {t: len(g) for t, g in gen.items()} == {'auto': 1, 'best': 3, 'car': 3, 'insurance': 1, 'loan': 0, 'rate': 1}
    assert sum(len(g) for g in gen.values()) == 9 and len({x for g in gen.values() for x in g}) == 6 == N * (N - 1) // 2
    assert [n * (n - 1) // 2 for n in (1000, 5000, 30_000)] == [499_500, 12_497_500, 449_985_000]
    assert round(449_985_000 / 499_500) == 901 and 30 ** 2 == 900           # pairs, 1,000 to 30,000 documents

    print('# similarity: Problem 2, d2 as a query against the inverted index (tf-idf, cosine-normalized)')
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
    assert [f(ntv['d2'][t]) for t in ('auto', 'best', 'car')] == ['0.408', '0.339', '0.848']

    print('# similarity: Problem 3, sizes')
    n = 10_788
    print(f'  pairs of {n}: {n * (n - 1) // 2}; dense float32 similarity matrix {n * n * 4 / 1e6:.1f} MB; '
          f'a term in 15,000 of 30,000 documents: {15_000 * 14_999 // 2} partial products, '
          f'{15_000 * 14_999 / 2 / 449_985_000:.3f} of all pairs')
    assert n * (n - 1) // 2 == 58_185_078 and r(n * n * 4 / 1e6, 1) == 465.5
    assert 15_000 * 14_999 // 2 == 112_492_500 and r(15_000 * 14_999 / 2 / 449_985_000) == 0.250
    assert f(15_000 * 14_999 / 2 / 449_985_000) == '0.250' and 30_000 * 29_999 // 2 == 449_985_000

    def dense_bytes(n_docs):                     # an n x n matrix of 4-byte values
        return n_docs * n_docs * 4
    assert r(dense_bytes(30_000) / 1e9, 1) == 3.6 and dense_bytes(10 ** 6) / 1e12 == 4
    assert dense_bytes(n) == 465_523_776

    print('# similarity: the commonest terms (car, best) dropped, IDF unchanged')
    kept = {d: {t: c for t, c in DOCS[d].items() if t not in ('car', 'best')} for d in NAMES}
    Vk = {sch: {d: weigh(kept[d], sch, DOCS) for d in NAMES} for sch in ('nnc', 'ntc', 'ltc')}
    for sch, V_ in Vk.items():
        top = top_pair(V_)
        print(f'  {sch}: top pair {top} at {f(dot(V_[top[0]], V_[top[1]]))}')
    assert [top_pair(Vk[sch]) for sch in Vk] == [('d2', 'd3')] * 3
    assert [f(dot(Vk[sch]['d2'], Vk[sch]['d3'])) for sch in Vk] == ['0.832', '0.832', '0.750']
    # before the drop: nnc's top pair was d2-d4 (0.563), changed; ntc's and ltc's d2-d3 (0.376, 0.632), kept
    assert [f(dot(tfv['d2'], tfv['d4'])), f(dot(ntv['d2'], ntv['d3'])), f(dot(ltv['d2'], ltv['d3']))] == ['0.563', '0.376', '0.632']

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
    assert f(qm['jaguar'], 2) == '1.60' and f(0.75 * 0.5) == '0.375' and f(q0['car'] - 0.15 * non[0]['car'], 2) == '-0.15'
    assert [r(cosine(q0, v)) for v in rel + non + [unseen]] == [0.577, 0.707, 0.577, 0]
    assert [r(cosine(qm, v)) for v in rel + non + [unseen]] == [0.835, 0.933, 0.592, 0.387]
    assert (f(qm['jaguar'] ** 2, 2), f(qm['cat'] ** 2, 4), f(qm['speed'] ** 2, 4)) == ('2.56', '0.5625', '0.0506')
    assert [f(length(v)) for v in (rel[0], rel[1])] == ['1.732', '1.414']

    print('# limits: Rocchio on the running example (ntc; d1 and d3 relevant, d2 not; alpha 1, beta 0.75, gamma 0.15)')
    V = {d: weigh(c, 'ntc') for d, c in DOCS.items()}
    qn = weigh(QUERY, 'ntc')
    cen = {t: (V['d1'].get(t, 0) + V['d3'].get(t, 0)) / 2 for t in TERMS}
    qr = rocchio(qn, [V['d1'], V['d3']], [V['d2']])
    c0 = {d: cosine(qn, V[d]) for d in NAMES}
    cfull = {d: cosine(qr, V[d]) for d in NAMES}
    print('  q0', {t: f(qn.get(t, 0)) for t in TERMS}, 'beta x centroid', {t: f(0.75 * cen[t]) for t in TERMS},
          'gamma x d2', {t: f(0.15 * V['d2'].get(t, 0)) for t in TERMS}, 'qm', {t: f(qr[t]) for t in TERMS})
    print('  cosines with q0', {d: f(x) for d, x in c0.items()}, 'with qm', {d: f(x) for d, x in cfull.items()})
    assert [f(qn.get(t, 0)) for t in TERMS] == ['0', '0.358', '0.358', '0.862', '0', '0']
    assert [f(V['d3'][t]) for t in ('auto', 'best', 'insurance')] == ['0.827', '0.114', '0.551']
    assert [f(0.75 * cen[t]) for t in TERMS] == ['0.310', '0.043', '0.106', '0.461', '0', '0.254']
    assert [f(0.15 * V['d2'].get(t, 0)) for t in TERMS] == ['0.061', '0.051', '0.127', '0', '0', '0']
    assert [f(qr[t]) for t in TERMS] == ['0.249', '0.350', '0.336', '1.323', '0', '0.254']
    assert [f(c0[d]) for d in NAMES] == ['0.686', '0.425', '0.516', '0.086']
    assert [r(cfull[d]) for d in NAMES] == [0.802, 0.348, 0.671, 0.117]
    assert ranking(c0) == ranking(cfull) == ['d1', 'd3', 'd2', 'd4']
    assert cfull['d1'] > c0['d1'] and cfull['d3'] > c0['d3'] and cfull['d2'] < c0['d2'] and cfull['d4'] > c0['d4']
    assert f(c0['d3'] - c0['d2']) == '0.091' and r(cfull['d3'] - cfull['d2']) == 0.323
    # auto lowers d3's score: without it d3 is nearer the query; a document saying only auto scores 0, then > 0
    d3_no_auto = weigh({'best': 1, 'insurance': 2}, 'ntc')
    assert cosine(qn, d3_no_auto) > c0['d3'] and qn.get('auto', 0) == 0
    assert cosine(qn, {'auto': 1}) == 0 and cosine(qr, {'auto': 1}) > 0

    print('# limits: Problem 2, Rocchio with gamma = 0 (d1 and d3 relevant)')
    qg = rocchio(qn, [V['d1'], V['d3']], [], gamma=0.0)
    cg = {d: cosine(qg, V[d]) for d in NAMES}
    print('  qm', {t: f(qg[t]) for t in TERMS}, 'cosines', {d: f(x) for d, x in cg.items()})
    assert [r(qg[t]) for t in TERMS] == [0.310, 0.401, 0.464, 1.323, 0, 0.254]
    assert [f(qg[t]) for t in TERMS] == ['0.310', '0.401', '0.464', '1.323', '0', '0.254']
    assert [r(cg[d]) for d in NAMES] == [0.794, 0.433, 0.682, 0.128]
    assert r(cg['d3'] - cg['d2']) == 0.249

    print('# limits: Problem 3, cosines between term vectors (rows of the count matrix)')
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
    assert f(dot(qm, rel[1]), 2) == '2.35'
    assert r(length(qm) ** 2, 4) == 3.1731
    assert r(cosine(qm, rel[0]) - cosine(qm, non[0])) == 0.243
    assert r(cg['d3'] - cg['d2']) == 0.249 and r(cfull['d3'] - cfull['d2']) == 0.323

    print('# limits: the query of length 1 that maximizes mean similarity to relevant minus nonrelevant documents')
    diff = {t: (V['d1'].get(t, 0) + V['d3'].get(t, 0)) / 2 - V['d2'].get(t, 0) for t in TERMS}
    nd = length(diff)
    qopt = {t: x / nd for t, x in diff.items()}

    def gap(qv):
        qv = {t: x / length(qv) for t, x in qv.items()}
        return (dot(qv, V['d1']) + dot(qv, V['d3'])) / 2 - dot(qv, V['d2'])
    print('  optimal direction', {t: f(x) for t, x in qopt.items()}, 'gap', f(gap(qopt)),
          '; original query gap', f(gap(qn)), '; Rocchio query gap', f(gap(qr)))
    assert abs(gap(qopt) - nd) < 1e-12 and gap(qopt) > gap(qr) > gap(qn)
    assert [r(qopt[t]) for t in TERMS] == [0.005, -0.272, -0.683, 0.594, 0, 0.328]
    assert [r(gap(x)) for x in (qopt, qr, qn)] == [1.035, 0.388, 0.176]


if __name__ == '__main__':
    main()
    reference_pass()
