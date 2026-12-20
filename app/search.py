"""Full-text search over the wiki, built at startup from the loaded articles.

The pipeline follows the site's own articles:
  - text processing: Unicode folding, lowercasing, alphanumeric tokens, a short
    stop list, and the Porter stemmer (app/porter.py);
  - a positional inverted index with separate fields (title, summary, headings,
    body), so phrase queries can be answered;
  - BM25F ranking (Robertson, Zaragoza, and Taylor, 2004): field term
    frequencies are length-normalized, weighted, and summed before BM25's
    saturation is applied;
  - query-dependent snippets with the matched words highlighted.

Query syntax is described in app/query.py. Unknown words get spelling
suggestions from the index vocabulary (a bigram index, then edit distance).
"""
import bisect
import gzip
from array import array
import json
import math
import re
import time
import unicodedata
from collections import Counter, defaultdict

from markupsafe import Markup, escape

from functools import lru_cache

from app.porter import stem as _porter_stem
from app.query import parse as parse_query, word_spans, greek_names, strip_possessive, GREEK
from app.wiki import SHORTCODE


# Bounded: queries feed it too, so without a limit any visitor could grow it. The site's own vocabulary
# is a few tens of thousands of words, well inside the limit, so indexing never evicts.
@lru_cache(maxsize=200_000)
def stem(word):
    """Porter stem, except that words of one or two letters are kept as they
    are. Porter's own reference implementation departs from the 1980 paper in
    three ways; the site takes only this one. Without it "s" stems to the empty
    string and "es" to "e", the same term as the "e" of "e.g.". app/porter.py
    follows the paper."""
    return word if len(word) <= 2 else _porter_stem(word)

MATH_WEIGHT = 0.1
MAX_SPELLING_LOOKUPS = 5   # words per query that suggest() looks up alternatives for
FIELDS = ('title', 'summary', 'headings', 'body', 'math')
# Tuned on the first half of tools/search/queries.tsv (tools/search/evaluate.py --tune).
# math holds the names of Greek letters used in an article's mathematics (see
# math_words); its low weight keeps them from outranking prose uses of a word.
WEIGHTS = {'title': 12.0, 'summary': 1.0, 'headings': 4.0, 'body': 1.0, 'math': MATH_WEIGHT}
B = {'title': 0.5, 'summary': 0.5, 'headings': 0.5, 'body': 0.5, 'math': 0.5}
K1 = 1.2
TITLE_BONUS = 2.0   # see SearchIndex.title_bonus

STOP = frozenset("""a an and are as at be but by for if in into is it no not of on or
such that the their then there these they this to was will with""".split())

# A decimal or version number (4.5, 0.89, 4.3.1) is one token, so that
# "Claude Opus 5.5" is not the same title as "Claude Opus 5".
_TOKEN = re.compile(r'[0-9]+(?:\.[0-9]+)+|[a-z0-9]+')
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
_DISPLAY_MATH = re.compile(r'\$\$.+?\$\$', re.S)
_INLINE_MATH = re.compile(r'(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$(?!\d)')
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_MDLINK = re.compile(r'!?\[([^\]]*)\]\([^)]*\)')
_HTML = re.compile(r'<[^>]+>')
_SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9*"(])')


# Latin letters that NFKD leaves whole, written as the ASCII letters they are
# usually spelled with (Straße -> strasse, łódź -> lodz). Without this a page's
# "Straße" was indexed as two terms and the query "Straße" matched nothing.
# app/static/js/search-core.js holds the same table.
_LETTERS = str.maketrans({'ß': 'ss', 'ẞ': 'ss', 'æ': 'ae', 'Æ': 'ae', 'œ': 'oe', 'Œ': 'oe',
                          'ø': 'o', 'Ø': 'o', 'ł': 'l', 'Ł': 'l', 'đ': 'd', 'Đ': 'd',
                          'ð': 'd', 'Ð': 'd', 'þ': 'th', 'Þ': 'th', 'ı': 'i'})


def fold(text):
    """Lowercase and strip accents, so that 'Schütze' matches 'schutze', and spell
    the Latin letters NFKD leaves whole in ASCII (_LETTERS).
    Combining marks are found among the text's distinct characters and removed with
    str.translate: a whole page is folded at startup, and testing each character
    in Python took most of the search index's build time."""
    if text.isascii():
        return text.lower()
    text = unicodedata.normalize('NFKD', text).translate(_LETTERS)
    marks = {ord(c): None for c in set(text) if unicodedata.combining(c)}
    return (text.translate(marks) if marks else text).lower()


def tokens(text):
    """Lowercase alphanumeric tokens; a Greek letter becomes its name (μ -> mu)
    and a possessive "'s" is dropped (Porter's -> porter)."""
    return _TOKEN.findall(greek_names(strip_possessive(fold(text))))


# Greek letters written as TeX commands inside math ($\mu$, \lambda), indexed by
# name so that "mu lambda" or "(μ,λ)" finds the articles that use them.
_TEX_GREEK = re.compile(r'\\(?:var)?(' + '|'.join(sorted(set(GREEK.values()))) + r')(?![A-Za-z])', re.I)


def math_words(markdown_body):
    """The Greek-letter names used in an article's mathematics."""
    names = []
    body = _FENCE.sub(' ', markdown_body)
    for m in list(_DISPLAY_MATH.finditer(body)) + list(_INLINE_MATH.finditer(_DISPLAY_MATH.sub(' ', body))):
        span = m.group(0)
        names += [g.lower() for g in _TEX_GREEK.findall(span)]
        names += [GREEK[c] for c in fold(span) if c in GREEK]
    return names


def analyze(text):
    """Text to index terms: tokens, stop words removed, stemmed."""
    return [stem(t) for t in tokens(text) if t not in STOP]


# Token positions are kept packed, 4 bytes each, in a bytes object per term, field and page. The index
# holds about two million of them; as lists of Python ints (36 bytes a position, plus a list and a dict
# for each term and page) they took about a third of the site's memory.
_POSITION = 'I'   # array typecode: unsigned int, 4 bytes on every platform the site runs on
_POSITION_BYTES = array(_POSITION).itemsize


def pack(positions):
    """Increasing token positions as bytes."""
    return array(_POSITION, positions).tobytes()


def unpack(packed):
    """pack's bytes back to the positions, in order (an array of ints)."""
    positions = array(_POSITION)
    positions.frombytes(packed)
    return positions


def count(packed):
    """How many positions pack's bytes hold."""
    return len(packed) // _POSITION_BYTES


def _packed(index):
    """{key: {field: {doc: [positions]}}} as built, to {key: {field: {doc: packed}}} with each key's
    fields in FIELDS order (scores sum over fields in this order)."""
    return {key: {f: {d: pack(p) for d, p in by_field[f].items()} for f in FIELDS if f in by_field}
            for key, by_field in index.items()}


def plain_text(markdown_body, titles):
    """Markdown to (headings, body) plain text. Math and code are dropped,
    wiki links become their visible text."""
    body = _FENCE.sub(' ', markdown_body)
    body = SHORTCODE.sub(lambda m: m.group(3) or ' ', body)  # figures, videos, demos: keep the caption
    body = _DISPLAY_MATH.sub(' ', body)
    body = _INLINE_MATH.sub(' … ', body)  # keep a visible gap in snippets
    body = _WIKILINK.sub(lambda m: (m.group(2) or titles.get(m.group(1).strip(), m.group(1))), body)
    body = _MDLINK.sub(r'\1', body)
    body = _HTML.sub(' ', body)
    headings, lines = [], []
    for line in body.splitlines():
        s = line.strip()
        if s.startswith('#'):
            headings.append(s.lstrip('#').strip())
        elif s.startswith('|') and set(s) <= set('|-: '):
            continue  # table rule
        else:
            s = re.sub(r'^\s*(?:[-*+]|\d+\.)\s+', '', s)
            s = s.replace('|', ' ').replace('**', '').replace('`', '').replace('*', '')
            if s.startswith('>'):
                s = s.lstrip('> ')
            lines.append(s)
    text = re.sub(r'[ \t]+', ' ', '\n'.join(lines))
    paragraphs = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', text)]
    return headings, [p for p in paragraphs if p]


class SearchIndex:
    def __init__(self, articles, cache=None):
        """articles: the wiki's article dicts (slug, title, summary, body, ...).
        cache: a search index cache file (app/render_cache.py) to load the index
        from when it was built from these articles by this code; otherwise, or
        if it cannot be read, the index is built."""
        t0 = time.perf_counter()
        self.from_cache = cache is not None and self._load(cache, articles)
        if not self.from_cache:
            self._build(articles)
        # Plain dicts once built: a lookup of an unknown key must not add one to a published index (app/site.py).
        self.surface = dict(self.surface)
        self.gram_index = dict(self.gram_index)
        self.build_ms = (time.perf_counter() - t0) * 1000

    # Attributes rebuilt from the articles rather than cached.
    _NOT_CACHED = ('members', 'build_ms', 'from_cache')

    def _load(self, path, articles):
        from app import render_cache
        state = render_cache.load_search(path, articles)
        if state is None:
            return False
        for d, a in zip(state['docs'], articles):
            d['passages'] = a.get('passages', [])  # the articles' own lists, as when built
        self.__dict__.update(state)
        self.members = collection_members(articles)
        return True

    def state(self):
        """The index's data for the search cache (app/render_cache.py)."""
        state = {k: v for k, v in self.__dict__.items() if k not in self._NOT_CACHED}
        state['docs'] = [{k: v for k, v in d.items() if k != 'passages'} for d in self.docs]
        return state

    def _build(self, articles):
        titles = {a['slug']: a['title'] for a in articles}
        self.docs = []
        postings = defaultdict(dict)   # term -> {field: {doc: [positions]}}, packed below
        self.surface = defaultdict(Counter)  # term -> Counter of surface words
        # Stop words are not index terms, but their positions are kept so that
        # a phrase such as "rate of change" can check its stop words too.
        stop_positions = defaultdict(dict)   # stop word -> {field: {doc: [positions]}}, packed below
        lengths = {f: [] for f in FIELDS}
        for i, a in enumerate(articles):
            headings, paragraphs = plain_text(a['body'], titles)
            sentences = [s for p in paragraphs for s in _SENTENCE.split(p)]
            fields = {
                'title': a['title'],
                'summary': a['summary'] + ' ' + ' '.join(a.get('tags', [])),
                'headings': ' '.join(headings),
                'body': ' '.join(paragraphs),
                # Names of the Greek letters in the math: indexed, never shown in snippets.
                'math': ' '.join(math_words(a['body'])),
            }
            self.docs.append({'slug': a['slug'], 'title': a['title'], 'summary': a['summary'],
                              'section': a.get('section', 'library'), 'url': a.get('url', '/library/' + a['slug']),
                              'passages': a.get('passages', []),
                              'title_terms': frozenset(analyze(a['title'])),
                              'type': a.get('type', 'article'), 'sentences': sentences,
                              # Each sentence's distinct terms, as a sorted tuple (a frozenset
                              # per sentence took 125 MB; snippet only counts the overlap).
                              'sentence_terms': [tuple(sorted(set(analyze(x)))) for x in sentences]})
            for f in FIELDS:
                pos = 0
                for tok in tokens(fields[f]):
                    if tok in STOP:
                        stop_positions[tok].setdefault(f, {}).setdefault(i, []).append(pos)
                        pos += 1
                        continue
                    term = stem(tok)
                    postings[term].setdefault(f, {}).setdefault(i, []).append(pos)
                    self.surface[term][tok] += 1
                    pos += 1
                lengths[f].append(pos)
        self.postings = _packed(postings)   # term -> {field: {doc: packed positions}}
        self.stop_positions = _packed(stop_positions)   # stop word -> {field: {doc: packed positions}}
        self.N = len(self.docs)
        self.members = collection_members(articles)
        self.length = lengths
        self.avg = {f: (sum(lengths[f]) / self.N) or 1.0 for f in FIELDS}
        self.df = {t: len(self._docs_with(t)) for t in self.postings}
        # Surface vocabulary, for prefix queries and spelling suggestions.
        self.word_freq = Counter()
        for counts in self.surface.values():
            self.word_freq.update(counts)
        self.words = sorted(self.word_freq)
        self.gram_index = defaultdict(list)
        for w in self.words:
            if w.isalpha():
                for g in _bigrams(w):
                    self.gram_index[g].append(w)

    # ---- ranking -------------------------------------------------------
    def idf(self, term):
        df = self.df.get(term, 0)
        return math.log(1 + (self.N - df + 0.5) / (df + 0.5))

    def fields_of(self, term, doc):
        """{field: packed positions} of a term in a document, in FIELDS order; empty if it is not there."""
        return {f: by_doc[doc] for f, by_doc in self.postings.get(term, {}).items() if doc in by_doc}

    def _bm25f(self, terms, doc):
        score = 0.0
        for t in terms:
            parts = [WEIGHTS[f] * count(by_doc[doc]) / (1 - B[f] + B[f] * self.length[f][doc] / self.avg[f])
                     for f, by_doc in self.postings.get(t, {}).items() if doc in by_doc]
            if not parts:
                continue
            tf = sum(parts)
            score += self.idf(t) * tf / (K1 + tf)
        return score

    def title_bonus(self, terms, doc):
        """A bonus, outside BM25's saturation, for a title that contains every
        query term, larger the more of the title the query covers. BM25F
        alone let an article that mentions "bm25" fifty times outrank the one
        titled "Okapi BM25" (tools/search/evaluate.py; flat for weights 0.5 to 8)."""
        title = self.docs[doc]['title_terms']
        if not terms or not title or not set(terms) <= title:
            return 0.0
        return TITLE_BONUS * len(set(terms)) / len(title)

    # ---- queries -------------------------------------------------------
    def _stems(self, word):
        """A surface word to its index term, or None for a stop word (or a
        word with no letters or digits). A word in a script the index does
        not hold (привет, 检索) keeps its folded form, a term that matches
        nothing, rather than being ignored like a stop word."""
        w = ''.join(tokens(word))
        if not w:
            return fold(word).strip() or None
        return None if w in STOP else stem(w)

    def _docs_with(self, term, field=None):
        by_field = self.postings.get(term, {})
        if field is not None:
            return set(by_field.get(field, ()))
        return set().union(*by_field.values())

    def expand_prefix(self, prefix, limit=64):
        """Index terms for the surface words that start with prefix, most frequent first."""
        prefix = fold(prefix)
        i = bisect.bisect_left(self.words, prefix)
        found = []
        while i < len(self.words) and self.words[i].startswith(prefix):
            found.append(self.words[i])
            i += 1
        found.sort(key=lambda w: -self.word_freq[w])
        terms = []
        for w in found:
            t = self._stems(w)
            if t and t in self.postings and t not in terms:
                terms.append(t)
            if len(terms) >= limit:
                break
        return terms

    def evaluate(self, node):
        """Documents matching a query tree node, or None if the node places no
        constraint (it holds only stop words, which are not indexed). None is
        neutral: AND skips it, OR ignores it, NOT of it is also None."""
        kind = node[0]
        if kind == 'term':
            t = self._stems(node[1])
            return None if t is None else self._docs_with(t, node[2])
        if kind == 'prefix':
            out = set()
            for t in self.expand_prefix(node[1]):
                out |= self._docs_with(t, node[2])
            return out
        if kind == 'phrase':
            phrase = [self._stems(w) for w in node[1]]
            real = [t for t in phrase if t]
            if not real:
                return None
            cand = set.intersection(*(self._docs_with(t, node[2]) for t in real))
            fields = (node[2],) if node[2] else FIELDS
            stops = [(k, ''.join(tokens(w))) for k, w in enumerate(node[1]) if phrase[k] is None]
            return {d for d in cand if self._phrase_ok(phrase, d, fields, stops)}
        if kind == 'not':
            inner = self.evaluate(node[1])
            return None if inner is None else set(range(self.N)) - inner
        if kind in ('and', 'or'):
            parts = [p for p in (self.evaluate(c) for c in node[1]) if p is not None]
            if not parts:
                return None
            out = set(parts[0])
            for p in parts[1:]:
                out = out & p if kind == 'and' else out | p
            return out
        raise ValueError(kind)

    def stop_words_in(self, node):
        """Surface stop words in a Boolean tree (ignored when matching)."""
        kind = node[0]
        if kind == 'term':
            return [node[1]] if self._stems(node[1]) is None and tokens(node[1]) else []
        if kind == 'not':
            return self.stop_words_in(node[1])
        if kind in ('and', 'or'):
            return [w for c in node[1] for w in self.stop_words_in(c)]
        return []

    def positive_terms(self, node, negated=False):
        """Index terms in the query that a result should be scored on:
        everything not under a NOT."""
        kind = node[0]
        if kind == 'term':
            t = self._stems(node[1])
            return [] if negated or t is None else [t]
        if kind == 'prefix':
            return [] if negated else self.expand_prefix(node[1], limit=16)
        if kind == 'phrase':
            return [] if negated else [t for t in map(self._stems, node[1]) if t]
        if kind == 'not':
            return self.positive_terms(node[1], not negated)
        if kind in ('and', 'or'):
            return [t for c in node[1] for t in self.positive_terms(c, negated)]
        if kind == 'free':
            _, should, must, must_not = node
            return [t for c in should + must for t in self.positive_terms(c)]
        return []

    def match(self, tree):
        """Documents matching a whole query tree."""
        if tree is None:
            return set()
        if tree[0] != 'free':
            return self.evaluate(tree) or set()
        _, should, must, must_not = tree
        docs = self.evaluate(('and', must)) if must else None
        if docs is None:
            docs = self.evaluate(('or', should)) if should else None
        if docs is None:
            return set()
        for node in must_not:
            docs -= self.evaluate(node) or set()
        return docs

    def search(self, query, limit=20, correct=True, section=None, offset=0, snippets=True):
        """The BM25F ranking (the site's full results add a dense ranking to it: app/hybrid.py).
        section: a physical section ('library') to search only its pages; the
        site passes None, since every page is in the library. offset: how
        many of the best results to skip (the results page shows `limit` a page).
        snippets: False leaves each hit's snippet out (None)."""
        t0 = time.perf_counter()
        tree, notes = parse_query(query)
        notes = [f'Query adjusted: {n}.' for n in notes]
        if tree is not None and tree[0] != 'free':
            ignored = list(dict.fromkeys(w.lower() for w in self.stop_words_in(tree)))
            if ignored:
                notes.append('Ignored ' + ', '.join(f'"{w}"' for w in ignored)
                             + ': very common words are not indexed.')
        terms = list(dict.fromkeys(self.positive_terms(tree))) if tree else []
        docs = self.match(tree)
        if section:
            docs = {d for d in docs if self.docs[d]['section'] == section}
        results = sorted(((self._bm25f(terms, d) + self.title_bonus(terms, d), d) for d in docs),
                         key=lambda x: (self.docs[x[1]]['title_terms'] != frozenset(terms), -x[0],
                                        self.docs[x[1]]['title'].lower()))
        out = {'query': query, 'terms': terms, 'total': len(results), 'notes': notes,
               'mode': 'boolean' if tree and tree[0] != 'free' else 'free',
               'suggestion': None, 'corrected_from': None}
        if correct:
            suggestion, confident = self.suggest(query)
            if suggestion and (confident or not results):
                fixed = self.search(suggestion, limit, correct=False, section=section, offset=offset,
                                    snippets=snippets)
                if fixed['total']:
                    fixed.update(corrected_from=query, ms=round((time.perf_counter() - t0) * 1000, 2))
                    return fixed
            out['suggestion'] = suggestion
        if tree is not None and not terms and not results and not notes:
            out['notes'] = ['Only very common words were searched for, and they are not indexed. Add a more specific word.']
        out['hits'] = [{**{k: self.docs[d][k] for k in ('slug', 'title', 'summary', 'type', 'section', 'url')},
                        'doc': d,
                        'score': round(s, 3), 'snippet': self.snippet(d, terms) if snippets else None}
                       for s, d in results[offset:offset + limit]]
        out['offset'] = offset
        out['ms'] = round((time.perf_counter() - t0) * 1000, 2)
        return out

    def title_match(self, terms, doc):
        """The title holds every query term (the condition for title_bonus)."""
        return bool(terms) and set(terms) <= self.docs[doc]['title_terms']

    def group(self, results):
        """A search() result's hits as displayed: see group_hits. Returns
        [{'hit': hit, 'in': [{'hit': landing hit, 'more': n}, ...]}, ...]."""
        hits, terms = results['hits'], results['terms']
        by_doc = {h['doc']: h for h in hits}
        keep = {h['doc'] for h in hits if self.title_match(terms, h['doc'])}
        return [{'hit': by_doc[d], 'in': [{'hit': by_doc[c], 'more': n} for c, n in grouped]}
                for d, grouped in group_hits([h['doc'] for h in hits], self.members, keep)]

    def passages(self, doc, terms, k=2, width=1200):
        """The k passages (sections under one heading) of a document that hold
        the most distinct query terms, as dicts with heading, anchor and text.
        Text longer than width is trimmed around its first match."""
        want = set(terms)
        scored = []
        for i, p in enumerate(self.docs[doc]['passages']):
            found = want & set(analyze(p['heading'] + ' ' + p['text']))
            scored.append((-len(found), i, p))
        scored.sort(key=lambda x: (x[0], x[1]))
        picked = sorted((x for x in scored[:k] if x[0] < 0 or not want), key=lambda x: x[1]) or scored[:1]
        return [{**{key: p[key] for key in ('heading', 'anchor')}, 'index': i,
                 'text': trim(' '.join(p['text'].split()), want, width)} for _, i, p in picked]

    def _phrase_ok(self, phrase, doc, fields=FIELDS, stops=()):
        """Phrase check by position. Positions count stop words, so a stop word
        leaves a gap of one; stops lists (offset, stop word) pairs to check in
        those gaps, so that "rate of change" does not match "rate barely changed"."""
        pairs = [(k, t) for k, t in enumerate(phrase) if t]
        if not pairs:
            return True
        fps = [self.fields_of(t, doc) for _, t in pairs]
        if any(not fp for fp in fps):
            return False
        for f in fields:
            plists = [fp.get(f) for fp in fps]
            if any(p is None for p in plists):
                continue
            plists = [unpack(p) for p in plists]
            k0 = pairs[0][0]
            sets = [set(p) for p in plists]
            gaps = [(k, set(unpack(self.stop_positions.get(w, {}).get(f, {}).get(doc, b''))))
                    for k, w in stops if w]
            for start in plists[0]:
                if all(start - k0 + k in sets[j] for j, (k, _) in enumerate(pairs))                         and all(start - k0 + k in sp for k, sp in gaps):
                    return True
        return False

    # ---- export for the browser -----------------------------------------
    def export_json(self):
        """export() as compact UTF-8 JSON, made once (and kept in the search cache)."""
        if getattr(self, '_export_json', None) is None:
            self._export_json = json.dumps(self.export(), separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        return self._export_json

    def export_gz(self):
        """export_json() gzipped, made once (and kept in the search cache)."""
        if getattr(self, '_export_gz', None) is None:
            self._export_gz = gzip.compress(self.export_json(), 9)
        return self._export_gz

    def export(self):
        """A compact index for the search box's instant results
        (app/static/js/search-core.js). BM25F gives each (term, article) pair a
        fixed contribution, so the weights are precomputed here and the browser
        only adds them up: its ranking is the server's, with no stemmer or
        BM25F code in JavaScript. Typed words are mapped to index terms through
        the vocabulary, so a word the wiki never uses matches nothing there
        (the full results page still corrects and stems it)."""
        term_ids = {t: i for i, t in enumerate(sorted(self.postings))}
        postings = [None] * len(term_ids)
        for t, i in term_ids.items():
            flat = []
            for d in sorted(self._docs_with(t)):
                flat += [d, round(self._bm25f([t], d), 4)]
            postings[i] = flat
        words = []
        for w in self.words:
            t = self._stems(w)
            words.append([w, term_ids.get(t, -1), self.word_freq[w]])
        return {
            'stop': sorted(STOP),
            'titleBonus': TITLE_BONUS,
            'greek': GREEK,
            'docs': [[d['slug'], d['title'], d['type'], d['summary'], d['url']] for d in self.docs],
            'titleTerms': [sorted(term_ids[t] for t in d['title_terms'] if t in term_ids) for d in self.docs],
            # Topic landing pages and the pages they list, for grouping (group_hits).
            'members': {str(c): sorted(m) for c, m in sorted(self.members.items())},
            'postings': postings,
            'words': words,
        }

    # ---- spelling ------------------------------------------------------
    def suggest(self, query):
        """Return (corrected query, confident), or (None, False).

        A word is corrected when its index term is unknown (confident), or
        when it occurs in at most two articles and a far more common
        alternative exists (a suggestion only). Alternatives are, first, a
        split into two words that appear together in the wiki (kmeans ->
        k means), otherwise the closest word within edit distance 1 (2 for
        words of 6+ letters), preferring words that co-occur with the rest of
        the query, then frequent words."""
        spans = word_spans(query)
        terms = [self._stems(w) for _, _, w in spans]
        context = set()
        for t in terms:
            if t in self.postings and self.df[t] > 2:
                context |= self._docs_with(t)
        pieces, last, changed, confident = [], 0, False, False
        lookups = 0
        for (start, end, word), t in zip(spans, terms):
            w = fold(word)
            if t is None or len(w) < 3 or not any(c.isalpha() for c in w) or len(tokens(word)) != 1:
                continue    # μsec is searched as "mu sec", not corrected to "sec"
            if query[end:end + 1] == ':':
                continue    # written as a field (foo:bar) but not one: left as typed, not "corrected"
            df = self.df.get(t, 0)
            if df > 2:
                # The stemmer may already have absorbed a typo (politness and
                # politeness both stem to polit). Results are right; still
                # offer the usual spelling if the typed word never occurs.
                if not self.word_freq.get(w) and w.isalpha():
                    forms = [f for f, _ in self.surface.get(t, Counter()).most_common() if edit_distance(w, f) <= 2]
                    if forms:
                        pieces += [query[last:start], forms[0].capitalize() if word[:1].isupper() else forms[0]]
                        last, changed = end, True
                continue
            # Each lookup scans candidate words (about 9 ms); a query of 50 unknown words would take
            # half a second. Beyond a few, the query is not a typo to repair.
            if lookups >= MAX_SPELLING_LOOKUPS:
                continue
            lookups += 1
            fix = self._split(w, rare=df > 0) or self._nearest(w, context, rare=df > 0)
            if not fix:
                continue
            pieces += [query[last:start], fix.capitalize() if word[:1].isupper() else fix]
            last, changed = end, True
            confident = confident or df == 0
        if not changed:
            return None, False
        return ''.join(pieces) + query[last:], confident

    def _split(self, w, rare=False):
        own = self.word_freq.get(w, 0)
        best = None
        for i in range(1, len(w)):
            a, b = w[:i], w[i:]
            if self.word_freq.get(a) and self.word_freq.get(b):
                ta, tb = self._stems(a), self._stems(b)
                together = self.evaluate(('phrase', [a, b], None)) if ta and tb else ()
                if together and (not rare or len(together) >= 5):
                    score = min(self.word_freq[a], self.word_freq[b])
                    if best is None or score > best[0]:
                        best = (score, f'{a} {b}')
        return best[1] if best else None

    def _nearest(self, w, context, rare=False):
        own = self.word_freq.get(w, 0)
        grams = _bigrams(w)
        counts = Counter()
        for g in grams:
            for cand in self.gram_index.get(g, ()):
                counts[cand] += 1
        max_d = 1 if len(w) < 6 else 2
        best = None
        for cand, shared in counts.items():
            if shared / (len(grams) + len(_bigrams(cand)) - shared) < 0.3:
                continue
            if cand == w or abs(len(cand) - len(w)) > max_d:
                continue
            if rare and (self.word_freq[cand] < 10 * max(own, 1) or self.df.get(self._stems(cand), 0) < 5):
                continue
            d = edit_distance(w, cand)
            if d > max_d:
                continue
            t = self._stems(cand)
            overlap = len(context & self._docs_with(t)) if context else 0
            key = (d, -overlap, -self.word_freq[cand], cand)
            if best is None or key < best:
                best = key
        return best[3] if best else None

    # ---- snippets ------------------------------------------------------
    def snippet(self, doc, terms, width=240):
        """The sentence (or pair of sentences) with the most distinct query
        terms, trimmed around the first match, with matches highlighted."""
        want = set(terms)
        sents = self.docs[doc]['sentences']
        best, best_score = None, 0
        for i, terms_i in enumerate(self.docs[doc]['sentence_terms']):
            found = want.intersection(terms_i)
            score = len(found) + (0.1 if i == 0 else 0)
            if score > best_score:
                best, best_score = i, score
        if best is None:
            text = self.docs[doc]['summary'] or (sents[0] if sents else '')
        else:
            text = sents[best]
            if len(text) < width // 2 and best + 1 < len(sents):
                text += ' ' + sents[best + 1]
        return highlight(trim(text, want, width), want)


def collection_members(articles):
    """{doc number of each topic landing page (type: topic): set of doc numbers
    of the pages it lists}. A page is listed by a landing page that [[links]]
    to it or that it names as its `parent:`. Landing pages are never members:
    one never folds under another (group_hits), so grouping stays flat and one
    level deep, and a collection never folds into a unit."""
    num = {a['slug']: i for i, a in enumerate(articles)}
    landing = {i for i, a in enumerate(articles) if a.get('type', 'article') == 'topic'}
    members = {i: set() for i in landing}
    for i, a in enumerate(articles):
        if i in landing:
            members[i] |= {num[s] for s in a.get('links', ()) if s in num and num[s] not in landing}
        elif a.get('parent') in num and num[a['parent']] in landing:
            members[num[a['parent']]].add(i)
    return members


def group_hits(ranked, members, keep=()):
    """Group a page of ranked results for display; the ranking is unchanged.

    ranked: doc numbers in rank order (one results page). members: as from
    collection_members. A landing page that has at least one of its listed
    pages on the same results page is not shown as a result of its own: it is
    attached, as a line "in: <title>", to the first (highest-ranked) of those
    pages, with the number of its other listed pages on the results page. A
    landing page with none of them stays an ordinary result, and so does one
    in keep (the pages whose title holds every query term: a search for
    "web crawling" is a search for that landing page, not for its articles).

    Returns [(doc, [(landing, more), ...]), ...] for the shown results in rank
    order; each one's landing pages are in their own rank order. Mirrored by
    groupHits in app/static/js/search-core.js (tools/search/test_parity.py)."""
    attached = defaultdict(list)
    folded = set()
    for d in ranked:
        listed = members.get(d)
        if not listed or d in keep:
            continue
        here = [x for x in ranked if x in listed]
        if here:
            attached[here[0]].append((d, len(here) - 1))
            folded.add(d)
    return [(d, attached.get(d, [])) for d in ranked if d not in folded]


def _bigrams(word):
    w = f'${word}$'
    return {w[i:i + 2] for i in range(len(w) - 1)}


def edit_distance(a, b):
    """Damerau-Levenshtein distance (optimal string alignment): insertions,
    deletions, substitutions, and transpositions of adjacent letters."""
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[-1]


def trim(text, want, width):
    if len(text) <= width:
        return text
    first = None
    for m in re.finditer(r'[0-9]+(?:\.[0-9]+)+|[A-Za-z0-9À-ɏ]+', text):
        if stem(fold(m.group(0))) in want:
            first = m.start()
            break
    start = 0 if first is None or first < width // 3 else first - width // 3
    start = text.rfind(' ', 0, start) + 1 if start else 0
    end = text.find(' ', start + width)
    end = len(text) if end == -1 else end
    return ('… ' if start else '') + text[start:end].strip() + (' …' if end < len(text) else '')


def highlight(text, want):
    out, last = [], 0
    for m in re.finditer(r'[0-9]+(?:\.[0-9]+)+|[A-Za-z0-9À-ɏ]+', text):
        word = fold(m.group(0))
        if word not in STOP and stem(word) in want:
            out.append(escape(text[last:m.start()]))
            out.append(Markup('<mark>') + escape(m.group(0)) + Markup('</mark>'))
            last = m.end()
    out.append(escape(text[last:]))
    return Markup('').join(out)
