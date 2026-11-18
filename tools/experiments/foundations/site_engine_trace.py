"""The four-document collection of /wiki/search-engine-architecture run through this site's own
search engine (app/search.py), stage by stage, plus a snapshot of the live wiki index.

Part 1 is deterministic: it builds a SearchIndex over the four example sentences (each placed in
the body field, with empty titles and summaries) and prints
  - the tokens, the stop words removed and the stems of each document (app.search.analyze);
  - the positional postings (each document's body positions) for the query terms;
  - the query tree from app/query.py, the index terms, and the Boolean match set;
  - each document's BM25F score, term by term, with the length normalizer and pseudo frequency;
  - the TF-IDF scores of the article's hand-worked example, for comparison;
  - the ranking, the snippets, and the precomputed per-(term, doc) weights the browser receives.
Part 2 builds the index over the current wiki and prints its size, build time and one query; those
numbers move as the wiki changes and are reported in the article as a dated snapshot.

Writes data/site_engine_trace.json. Run from the repository root:
    .venv/Scripts/python.exe tools/experiments/foundations/site_engine_trace.py
"""
import json
import math
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import app.search as S  # noqa: E402

DOCS = {
    'd1': 'Arctic sea ice is declining as the climate warms.',
    'd2': 'A warming climate threatens Arctic seabirds and their food.',
    'd3': 'Climate models predict warmer winters in Europe.',
    'd4': 'Seabirds of the Arctic: a field guide.',
}
QUERY = 'arctic climate warming'


def toy_index():
    arts = [{'slug': k, 'title': '', 'summary': '', 'body': v, 'tags': []} for k, v in DOCS.items()]
    return S.SearchIndex(arts)


def part1():
    out = {'docs': DOCS, 'query': QUERY}
    ix = toy_index()
    names = list(DOCS)
    print('== Part 1: the four documents through app/search.py')
    print('stop list size', len(S.STOP))
    analysis = {}
    for k, text in DOCS.items():
        toks = S.tokens(text)
        stops = [t for t in toks if t in S.STOP]
        terms = S.analyze(text)
        analysis[k] = {'tokens': toks, 'stopped': stops, 'terms': terms, 'length': len(toks)}
        print(f'{k}: tokens {toks}\n    stop words {stops}\n    terms {terms}  (length counted {len(toks)})')
    out['analysis'] = analysis
    print('average body length', ix.avg['body'])
    out['avg_body'] = ix.avg['body']

    tree, notes = S.parse_query(QUERY)
    terms = list(dict.fromkeys(ix.positive_terms(tree)))
    print('query tree', tree, 'notes', notes)
    print('index terms', terms)
    out['tree'] = repr(tree)
    out['terms'] = terms

    post = {}
    for t in terms:
        p = {names[d]: list(S.unpack(ix.fields_of(t, d)['body'])) for d in sorted(ix._docs_with(t))}
        post[t] = {'df': ix.df[t], 'idf': ix.idf(t), 'postings': p}
        print(f'  {t}: df {ix.df[t]}  idf ln(1 + (N - df + 0.5)/(df + 0.5)) = {ix.idf(t):.4f}  postings {p}')
    out['postings'] = post

    matched = sorted(ix.match(tree))
    print('free-text match set (any term):', [names[d] for d in matched])
    btree, _ = S.parse_query('arctic AND climate AND warming')
    bset = sorted(ix.match(btree))
    print('Boolean AND match set:', [names[d] for d in bset])
    out['match_any'] = [names[d] for d in matched]
    out['match_and'] = [names[d] for d in bset]

    scores = {}
    for d in matched:
        k = names[d]
        L = ix.length['body'][d]
        Bn = 1 - S.B['body'] + S.B['body'] * L / ix.avg['body']
        rows = []
        for t in terms:
            fp = ix.fields_of(t, d)
            if not fp:
                continue
            tf = S.count(fp['body'])
            pseudo = S.WEIGHTS['body'] * tf / Bn
            sat = pseudo / (S.K1 + pseudo)
            contrib = ix.idf(t) * sat
            assert abs(contrib - ix._bm25f([t], d)) < 1e-12
            rows.append({'term': t, 'tf': tf, 'pseudo': pseudo, 'sat': sat, 'contrib': contrib})
        total = ix._bm25f(terms, d)
        scores[k] = {'length': L, 'norm': Bn, 'rows': rows, 'total': total}
        print(f'  {k}: length {L}, normalizer B = {Bn:.4f}; ' +
              '; '.join(f"{r['term']} tf {r['tf']} pseudo {r['pseudo']:.4f} sat {r['sat']:.4f} -> {r['contrib']:.4f}"
                        for r in rows) + f'  total {total:.4f}')
    out['bm25f'] = scores

    # TF-IDF of the article's hand-worked example: tf * log10(N/df)
    N = len(DOCS)
    tfidf = {}
    for d in matched:
        k = names[d]
        s = sum(S.count(ix.fields_of(t, d)['body']) * math.log10(N / ix.df[t]) for t in terms
                if d in ix._docs_with(t))
        tfidf[k] = s
    print('TF-IDF (article formula):', {k: round(v, 3) for k, v in tfidf.items()})
    out['tfidf'] = tfidf

    res = ix.search(QUERY)
    print('search() ranking:', [(h['slug'], h['score']) for h in res['hits']])
    for h in res['hits']:
        print('   snippet', h['slug'], str(h['snippet']))
    out['ranking'] = [{'slug': h['slug'], 'score': h['score'], 'snippet': str(h['snippet'])} for h in res['hits']]

    exp = ix.export()
    tid = {t: i for i, t in enumerate(sorted(ix.postings))}
    ex = {t: exp['postings'][tid[t]] for t in terms}
    print('browser export (postings as [doc, weight, ...]):', ex)
    out['export'] = ex
    out['vocab'] = sorted(ix.postings)
    print('vocabulary', len(ix.postings), sorted(ix.postings))

    # Spelling: a typo in the query
    sres = ix.search('arctic climat warmng')
    print('typo query ->', sres.get('corrected_from'), '->', sres['query'], sres['terms'])
    return out


def part2():
    from app.routes import wiki
    print('\n== Part 2: the live wiki index (a snapshot; changes with the wiki)')
    arts = wiki.all()
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        ix = S.SearchIndex(arts)
        times.append((time.perf_counter() - t0) * 1000)
    npost = sum(len(ix._docs_with(t)) for t in ix.postings)
    npos = sum(S.count(v) for by_field in ix.postings.values() for by_doc in by_field.values()
               for v in by_doc.values())
    ntok = sum(sum(ix.length[f]) for f in S.FIELDS)
    q = 'how a search engine answers a query'
    qt = []
    for _ in range(20):
        r = ix.search(q)
        qt.append(r['ms'])
    snap = {'articles': ix.N, 'terms': len(ix.postings), 'postings': npost, 'positions': npos,
            'tokens': ntok, 'build_ms_median': statistics.median(times),
            'query': q, 'query_terms': r['terms'], 'matched': r['total'],
            'query_ms_median': statistics.median(qt),
            'top': [(h['slug'], h['score']) for h in r['hits'][:5]],
            'df': {t: ix.df[t] for t in r['terms']}}
    for k, v in snap.items():
        print(' ', k, v)
    return snap


def reference_pass():
    """Worked problems of search-engine-architecture, computed with the site's own index classes."""
    print('\n== Reference pass (Nov 2026)')
    ix = toy_index()
    names = list(DOCS)
    N = len(DOCS)

    def both(query):
        tree, _ = S.parse_query(query)
        terms = list(dict.fromkeys(ix.positive_terms(tree)))
        terms = [t for t in terms if t in ix.postings]
        tfidf, bm = {}, {}
        for d in sorted(ix.match(tree)):
            tfidf[names[d]] = round(sum(S.count(ix.fields_of(t, d)['body']) * math.log10(N / ix.df[t])
                                        for t in terms if d in ix._docs_with(t)), 3)
            bm[names[d]] = round(ix._bm25f(terms, d), 4)
        atree, _ = S.parse_query(' AND '.join(query.split()))
        return terms, tfidf, bm, [names[d] for d in sorted(ix.match(atree))]

    # rounding note in the BM25F table: contributions are rounded separately from their sum
    exact = ix._bm25f(['arctic', 'climat', 'warm'], 0)
    parts = [round(ix._bm25f([t], 0), 4) for t in ('arctic', 'climat', 'warm')]
    print('  d1 exact score', exact, 'rounded parts', parts, 'sum of rounded parts', round(sum(parts), 4))
    assert parts == [0.1568, 0.1568, 0.3047] and round(sum(parts), 4) == 0.6183 and round(exact, 4) == 0.6182
    assert round(exact, 5) == 0.61824

    # Problem 1: the query "arctic seabirds"
    terms, tfidf, bm, band = both('arctic seabirds')
    print('  P1', terms, 'AND', band, 'tfidf', tfidf, 'bm25f', bm)
    assert terms == ['arctic', 'seabird'] and band == ['d2', 'd4']
    assert tfidf == {'d1': 0.125, 'd2': 0.426, 'd4': 0.426}
    assert bm == {'d1': 0.1568, 'd2': 0.4615, 'd4': 0.494}
    assert round(ix.idf('seabird'), 4) == 0.6931 and round(ix.idf('arctic'), 4) == 0.3567
    assert round(0.9412 / (1.2 + 0.9412), 4) == 0.4396 and round(1.0667 / (1.2 + 1.0667), 4) == 0.4706

    # Problem 2: the query "the seabirds of europe"
    terms, tfidf, bm, band = both('the seabirds of europe')
    print('  P2', terms, 'AND', band, 'tfidf', tfidf, 'bm25f', bm)
    assert terms == ['seabird', 'europ'] and band == []
    assert tfidf == {'d2': 0.301, 'd3': 0.602, 'd4': 0.301}
    assert bm == {'d2': 0.3047, 'd3': 0.5666, 'd4': 0.3262}
    assert round(ix.idf('europ'), 4) == 1.204

    # Problem 3: a term in every document, under the two IDF formulas
    lucene = lambda n, df: math.log(1 + (n - df + 0.5) / (df + 0.5))
    assert math.log10(4 / 4) == 0 and round(lucene(4, 4), 4) == 0.1054
    assert [round(lucene(4, df), 4) for df in (1, 2, 3, 4)] == [1.204, 0.6931, 0.3567, 0.1054]
    assert [round(math.log10(4 / df), 3) for df in (1, 2, 3, 4)] == [0.602, 0.301, 0.125, 0.0]
    assert round(lucene(10 ** 6, 10 ** 6) * 1e7, 2) == 5.0     # about 5.0e-7: positive, however large N is
    print('  P3 lucene idf df=1..4:', [round(lucene(4, df), 4) for df in (1, 2, 3, 4)])

    # Problem 4: saturation at average length (divisor 1), k1 = 1.2
    sat = lambda tf: tf / (S.K1 + tf)
    vals = {tf: round(sat(tf), 4) for tf in (1, 2, 5, 9, 10)}
    print('  P4 saturation', vals, 'tenth adds', round(sat(10) - sat(9), 4))
    assert S.K1 == 1.2 and S.B['body'] == 0.5
    assert vals == {1: 0.4545, 2: 0.625, 5: 0.8065, 9: 0.8824, 10: 0.8929}
    assert round(sat(2) - sat(1), 4) == 0.1705 and round(sat(10) - sat(9), 4) == 0.0105
    assert round(sat(1) / (sat(10) - sat(9))) == 43


if __name__ == '__main__':
    data = part1()
    reference_pass()
    data['live'] = part2()
    out = Path(__file__).resolve().parent / 'data'
    out.mkdir(exist_ok=True)
    (out / 'site_engine_trace.json').write_text(json.dumps(data, indent=1), encoding='utf-8')
