"""The site's full search results: reciprocal rank fusion of BM25F and a dense ranking.

    score(page) = sum over the two rankings of 1 / (K + rank),  K = 60, over each ranking's top DEPTH = 100

The lexical ranking is SearchIndex.search (app/search.py: BM25F, title bonus, spelling correction); the
dense one ranks pages by their best passage's cosine with the query under the pinned MiniLM encoder
(app/dense.py). Ties go by slug. This is the ranker 'hybrid-rrf' of tools/search/eval/rankers.py, evaluated
in the library article Hybrid Retrieval (hybrid-retrieval); tools/search/test_hybrid.py checks that this
module ranks as that ranker does. The browser's instant results stay BM25F (app/static/js/search-core.js).

Where the fusion does not apply, the results are BM25F's alone:
- a query with operators that restrict what may match (AND, OR, NOT, a quoted phrase, +word, -word,
  field:word), whose results must all satisfy them; a dense ranking knows nothing of them (parentheses that
  only group words do not count);
- a query BM25F finds nothing for (after spelling correction): the page then says so and suggests a spelling,
  rather than listing the pages nearest to a misspelling;
- SEARCH_HYBRID set to 0, off, false or no (an app setting; the default is on), or no dense index at startup
  (app/dense.load explains why in one line), or an error while encoding a query (logged; that query only).

A page whose title is exactly the query's words still comes first, as in BM25F (TITLE_FIRST): each page is
the top result for its own title (tools/search/test_search.py).
"""
import os
import re
import sys
import time

from .query import parse as parse_query

K = 60
DEPTH = 100
TITLE_FIRST = True
_OPERATOR = re.compile(r'(?:^|[\s()])(?:AND|OR|NOT)(?=$|[\s()])|&&|\|\|')


def enabled_by_setting(environ=os.environ):
    return environ.get('SEARCH_HYBRID', '1').strip().lower() not in ('0', 'off', 'false', 'no')


def rrf(lists, k=K):
    """{slug: fused score} of ranked slug lists, and the slugs best first (ties by slug), as
    tools/experiments/neural-ranking/sitedense.py rrf()."""
    sc = {}
    for lst in lists:
        for r, s in enumerate(lst, 1):
            sc[s] = sc.get(s, 0.0) + 1.0 / (k + r)
    return sc, [s for s, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]


def _plain(node):
    """A tree of words only: terms, written-word phrases ("(μ,λ)" is the phrase mu lambda) and prefixes, in
    no field, joined by AND alone (the implicit AND of a query with parentheses)."""
    kind = node[0]
    if kind in ('term', 'phrase', 'prefix'):
        return node[2] is None
    if kind == 'and':
        return all(_plain(c) for c in node[1])
    if kind == 'free':
        return not node[2] and not node[3] and all(_plain(c) for c in node[1])
    return False   # or, not


def fusable(query):
    """True for a query of words without operators that restrict the matches (see the module doc).
    Parentheses alone do not count: "why (μ,λ) beats (μ+λ)" is words, though BM25F reads it as a Boolean AND."""
    if '"' in query or _OPERATOR.search(query):
        return False
    tree, _ = parse_query(query)
    return tree is not None and _plain(tree)


class HybridSearch:
    """search() with SearchIndex.search's arguments and result, ranked by the fusion when it applies."""

    def __init__(self, index, dense=None):
        self.index = index
        self.dense = dense
        self.doc_of = {d['slug']: i for i, d in enumerate(index.docs)}

    @property
    def hybrid(self):
        return self.dense is not None

    def lexical(self, query, limit=20, correct=True, section=None, offset=0):
        r = self.index.search(query, limit=limit, correct=correct, section=section, offset=offset)
        r['ranking'] = 'bm25f'
        return r

    def search(self, query, limit=20, correct=True, section=None, offset=0):
        if self.dense is None or not fusable(query):
            return self.lexical(query, limit, correct, section, offset)
        t0 = time.perf_counter()
        lex = self.index.search(query, limit=DEPTH, correct=correct, section=section, snippets=False)
        if not lex['total']:
            return self.lexical(query, limit, correct, section, offset)
        try:
            dense = self.dense.search(query, DEPTH, section=section)
        except Exception as e:   # this query only: answer with BM25F
            print(f'search: dense ranking failed for one query, BM25F used ({type(e).__name__}: {e})', file=sys.stderr)
            return self.lexical(query, limit, correct, section, offset)
        lex_slugs = [h['slug'] for h in lex['hits']]
        scores, fused = rrf([lex_slugs, [s for s, _ in dense]])
        if TITLE_FIRST:
            want = frozenset(lex['terms'])
            fused.sort(key=lambda s: self.index.docs[self.doc_of[s]]['title_terms'] != want)   # stable
        docs = self.index.docs
        hits = []
        for s in fused[offset:offset + limit]:
            d = self.doc_of[s]
            hits.append({**{k: docs[d][k] for k in ('slug', 'title', 'summary', 'type', 'section', 'url')},
                         'doc': d, 'score': round(scores[s], 5), 'snippet': self.index.snippet(d, lex['terms'])})
        return {**lex, 'hits': hits, 'total': len(fused), 'offset': offset, 'ranking': 'hybrid',
                'ms': round((time.perf_counter() - t0) * 1000, 2)}

    def group(self, results):
        return self.index.group(results)


def build(index, articles, environ=os.environ, vectors=None):
    """The site's searcher: hybrid when the setting allows it and the dense index loads, else BM25F alone.
    vectors: a generation's own passage vectors (app/builder.py), else the deploy's (app/dense.py VECTORS_PATH)."""
    if not enabled_by_setting(environ):
        print('search: BM25F only (SEARCH_HYBRID is off)', file=sys.stderr)
        return HybridSearch(index, None)
    from . import dense
    return HybridSearch(index, dense.load(articles, path=vectors or dense.VECTORS_PATH))
