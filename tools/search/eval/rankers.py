"""Named ranker configurations for evaluation and pooling.

A ranker is built from the site's pages (app.wiki.Wiki().all()) and returns a
function search(query, limit) -> [slug, ...], best first. It may also carry
search.scored(query, limit) -> [(slug, score), ...], in the same order, so a
recorded run (tools/db/record_run.py) keeps the scores. Register a variant
with @register('name'); evaluate.py --ranker/--compare and pool.py --ranker
then accept the name.

Variants must not change app/search.py's module globals (WEIGHTS, K1,
TITLE_BONUS, ...) for good, since every ranker in one run shares that module.
Subclass SearchIndex and override what changes (title_bonus, _bm25f, search),
or set and restore globals inside the returned function.

    baseline             the live site search: SearchIndex.search with spelling correction
    landing-links-W      topic pages' link list items in a field of weight W (0: not indexed)
    landing-anchors-W    only those items' link text and dates in that field (landing-pages.md)
    landing-library-W    landing-links-W on library collection pages only
    dense-minilm         pages by best passage under the pinned bi-encoder (needs PyTorch; hybrid-retrieval)
    hybrid-rrf           reciprocal rank fusion (k = 60) of baseline and dense-minilm, top 100 each
    site-hybrid          the site's full results as served (app/hybrid.py: hybrid-rrf on onnxruntime, title rule;
                         needs the dense index built by tools/search/dense_build.py, no PyTorch)
"""
import re as _re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

REGISTRY = {}
_pages = None


def register(name, doc=''):
    def deco(fn):
        REGISTRY[name] = fn
        fn.doc = doc or (fn.__doc__ or '').strip().splitlines()[0]
        return fn
    return deco


def pages():
    """The site's pages, loaded once per process."""
    global _pages
    if _pages is None:
        from app.wiki import Wiki
        _pages = Wiki().all()
    return _pages


def build(name):
    if name not in REGISTRY:
        raise SystemExit(f'unknown ranker {name!r}; registered: {", ".join(sorted(REGISTRY))}')
    return REGISTRY[name](pages())


@register('baseline')
def baseline(pages):
    """The live site search (BM25F with title bonus, spelling correction on)."""
    from app.search import SearchIndex
    index = SearchIndex(pages)

    def search(query, limit=100):
        return [h['slug'] for h in index.search(query, limit=limit)['hits']]

    def scored(query, limit=100):
        return [(h['slug'], h['score']) for h in index.search(query, limit=limit)['hits']]
    search.index = index
    search.scored = scored      # optional: (slug, score) pairs, recorded by tools/db/record_run.py
    return search


# ---- landing pages: list-item links in their own field ----------------------
# A topic landing page (type: topic) is mostly bullet lists of [[links]] whose
# text is other pages' titles, dates and one-line descriptions. These variants
# index such list items apart from the page's own prose: in a separate field
# 'links' of weight w (w = 0: not indexed at all). Everything else is the
# baseline. Snippets still come from the whole page. See landing-pages.md.
_LINK_ITEM = _re.compile(r'^\s*(?:[-*+]|\d+\.)\s+(?:\*\*|\*|_)?\[\[')


_ANCHOR = _re.compile(r'^(\s*(?:[-*+]|\d+\.)\s+)((?:\*\*|\*|_)?\[\[[^\]]+\]\](?:\*\*|\*|_)?(?:\s*\([^)]*\))?)(.*)$')


def split_link_items(body, anchors_only=False):
    """(prose, link items) of a Markdown body: list items that begin with a
    [[link]] go to the second, every other line to the first. anchors_only:
    move only the item's leading link and a parenthesized date after it,
    leaving the rest of the item (its description) in the prose."""
    prose, links = [], []
    for line in body.splitlines():
        if _LINK_ITEM.match(line):
            m = _ANCHOR.match(line) if anchors_only else None
            if m:
                links += [m.group(2), '']
                prose.append(m.group(1) + m.group(3).lstrip('.:,; '))
            else:
                links += [line, '']
                prose.append('')
        else:
            prose.append(line)
    return '\n'.join(prose), '\n'.join(links)


def _landing_index(pages, links_weight, anchors_only=False, section=None):
    import app.search as S
    from collections import Counter, defaultdict

    class Index(S.SearchIndex):
        def __init__(self, articles):
            titles = {a['slug']: a['title'] for a in articles}
            split = {}
            stripped = []
            for a in articles:
                if a.get('type') == 'topic' and section in (None, a.get('section', 'wiki')):
                    prose, links = split_link_items(a['body'], anchors_only)
                    split[a['slug']] = links
                    a = {**a, 'body': prose}
                stripped.append(a)
            super().__init__(stripped)
            self.weights = {**S.WEIGHTS, 'links': links_weight}
            self.b = {**S.B, 'links': 0.5}
            self.fields = S.FIELDS + ('links',)
            # Snippets from the whole page, as in the baseline.
            for i, a in enumerate(articles):
                _, paragraphs = S.plain_text(a['body'], titles)
                sents = [s for p in paragraphs for s in S._SENTENCE.split(p)]
                self.docs[i]['sentences'] = sents
                self.docs[i]['sentence_terms'] = [tuple(sorted(set(S.analyze(x)))) for x in sents]
            lengths = [0] * self.N
            if links_weight > 0:
                # The links field goes last in each term's fields, as the scores sum over them in order.
                for i, a in enumerate(articles):
                    if a['slug'] not in split:
                        continue
                    heads, paragraphs = S.plain_text(split[a['slug']], titles)
                    pos, found = 0, defaultdict(list)
                    for tok in S.tokens(' '.join(heads + paragraphs)):
                        if tok in S.STOP:
                            found[None, tok].append(pos)
                        else:
                            term = S.stem(tok)
                            found[term, None].append(pos)
                            self.surface[term][tok] += 1
                        pos += 1
                    for (term, stop), positions in found.items():
                        index, key = (self.postings, term) if stop is None else (self.stop_positions, stop)
                        index.setdefault(key, {}).setdefault('links', {})[i] = S.pack(positions)
                    lengths[i] = pos
                self.df = {t: len(self._docs_with(t)) for t in self.postings}
                self.word_freq = Counter()
                for counts in self.surface.values():
                    self.word_freq.update(counts)
                self.words = sorted(self.word_freq)
                self.gram_index = defaultdict(list)
                for w in self.words:
                    if w.isalpha():
                        for g in S._bigrams(w):
                            self.gram_index[g].append(w)
            self.length['links'] = lengths
            self.avg['links'] = (sum(lengths) / self.N) or 1.0

        def _bm25f(self, terms, doc):
            score = 0.0
            for t in terms:
                fp = self.fields_of(t, doc)
                if not fp:
                    continue
                tf = sum(self.weights[f] * S.count(p) / (1 - self.b[f] + self.b[f] * self.length[f][doc] / self.avg[f])
                         for f, p in fp.items())
                score += self.idf(t) * tf / (S.K1 + tf)
            return score

        def evaluate(self, node):
            if node[0] == 'phrase' and not node[2]:
                phrase = [self._stems(w) for w in node[1]]
                real = [t for t in phrase if t]
                if not real:
                    return None
                cand = set.intersection(*(self._docs_with(t) for t in real))
                stops = [(k, ''.join(S.tokens(w))) for k, w in enumerate(node[1]) if phrase[k] is None]
                return {d for d in cand if self._phrase_ok(phrase, d, self.fields, stops)}
            return super().evaluate(node)

    return Index(pages)


def _landing(links_weight, anchors_only=False, section=None):
    def make(pages):
        index = _landing_index(pages, links_weight, anchors_only, section)

        def search(query, limit=100):
            return [h['slug'] for h in index.search(query, limit=limit)['hits']]

        def scored(query, limit=100):
            return [(h['slug'], h['score']) for h in index.search(query, limit=limit)['hits']]
        search.index = index
        search.scored = scored
        return search
    return make


for _w in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0):
    register(f'landing-links-{_w:g}',
             f"topic pages' link list items in a field of weight {_w:g}" if _w else
             "topic pages' link list items not indexed")(_landing(_w))
for _w in (0.0, 0.1, 0.3, 0.5):
    register(f'landing-anchors-{_w:g}',
             f"topic pages' list-item link text and dates in a field of weight {_w:g}, descriptions kept" if _w else
             "topic pages' list-item link text and dates not indexed, descriptions kept")(_landing(_w, True))
# Follow-up (landing-pages.md): the same rule on library collection pages only;
# course topic pages are indexed as in the baseline.
for _w in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0):
    register(f'landing-library-{_w:g}',
             f"library collection pages' link list items in a field of weight {_w:g}" if _w else
             "library collection pages' link list items not indexed")(_landing(_w, section='library'))


# ---- dense and hybrid (part Neural Ranking and Hybrid Retrieval, article hybrid-retrieval) -------------------
# Need the repository environment with PyTorch and sentence-transformers (.venv); the model and passage vectors
# are cached in <system temp>/dense-retrieval-cache (see tools/experiments/neural-ranking/sitedense.py). The
# first run on a new set of pages encodes the passages that changed, which takes minutes.
def _sitedense():
    p = str(ROOT / 'tools' / 'experiments' / 'neural-ranking')
    if p not in sys.path:
        sys.path.insert(0, p)
    import sitedense
    return sitedense


@register('dense-minilm')
def dense_minilm(pages):
    """Pages by their best passage's cosine with the query (all-MiniLM-L6-v2, pinned in encode.py); no lexical part."""
    D = _sitedense().DenseSite(pages)

    def scored(query, limit=100):
        return [(slug, score) for slug, score, _ in D.search(query, limit)]

    def search(query, limit=100):
        return [slug for slug, _ in scored(query, limit)]
    search.scored = scored
    search.dense = D
    return search


@register('hybrid-rrf')
def hybrid_rrf(pages):
    """Reciprocal rank fusion (k = 60) of the baseline's top 100 and dense-minilm's top 100."""
    sd = _sitedense()
    lex = baseline(pages)
    D = sd.DenseSite(pages)

    def search(query, limit=100):
        fused = sd.rrf([lex(query, 100), [s for s, _, _ in D.search(query, 100)]], k=60)
        return fused[:limit]
    search.lex = lex
    search.dense = D
    return search


@register('site-hybrid')
def site_hybrid(pages):
    """The site's full results as served: app/hybrid.py over app/dense.py (hybrid-rrf without PyTorch)."""
    from app.search import SearchIndex
    from app import dense, hybrid
    index = SearchIndex(pages)
    D = dense.load(pages)
    if D is None:
        raise SystemExit('site-hybrid: no dense index; run python tools/search/dense_build.py')
    H = hybrid.HybridSearch(index, D)

    def scored(query, limit=100):
        return [(h['slug'], h['score']) for h in H.search(query, limit=limit)['hits']]

    def search(query, limit=100):
        return [slug for slug, _ in scored(query, limit)]
    search.scored = scored
    search.hybrid = H
    return search
