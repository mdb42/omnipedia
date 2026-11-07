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

Query syntax: free text, plus "quoted phrases", which a result must contain.
"""
import math
import re
import time
import unicodedata
from collections import Counter, defaultdict

from markupsafe import Markup, escape

from functools import lru_cache

from app.porter import stem as _porter_stem


@lru_cache(maxsize=None)
def stem(word):
    return _porter_stem(word)

FIELDS = ('title', 'summary', 'headings', 'body')
# Tuned on the first half of tools/search/queries.tsv (tools/search/evaluate.py --tune).
WEIGHTS = {'title': 12.0, 'summary': 1.0, 'headings': 4.0, 'body': 1.0}
B = {'title': 0.5, 'summary': 0.5, 'headings': 0.5, 'body': 0.5}
K1 = 1.2

STOP = frozenset("""a an and are as at be but by for if in into is it no not of on or
such that the their then there these they this to was will with""".split())

_TOKEN = re.compile(r'[a-z0-9]+')
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
_DISPLAY_MATH = re.compile(r'\$\$.+?\$\$', re.S)
_INLINE_MATH = re.compile(r'(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$(?!\d)')
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_MDLINK = re.compile(r'!?\[([^\]]*)\]\([^)]*\)')
_HTML = re.compile(r'<[^>]+>')
_SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9*"(])')


def fold(text):
    """Lowercase and strip accents, so that 'Schütze' matches 'schutze'."""
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).lower()


def tokens(text):
    return _TOKEN.findall(fold(text))


def analyze(text):
    """Text to index terms: tokens, stop words removed, stemmed."""
    return [stem(t) for t in tokens(text) if t not in STOP]


def plain_text(markdown_body, titles):
    """Markdown to (headings, body) plain text. Math and code are dropped,
    wiki links become their visible text."""
    body = _FENCE.sub(' ', markdown_body)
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
    def __init__(self, articles):
        """articles: the wiki's article dicts (slug, title, summary, body, ...)."""
        t0 = time.perf_counter()
        titles = {a['slug']: a['title'] for a in articles}
        self.docs = []
        self.postings = defaultdict(dict)   # term -> {doc: {field: [positions]}}
        self.surface = defaultdict(Counter)  # term -> Counter of surface words
        lengths = {f: [] for f in FIELDS}
        for i, a in enumerate(articles):
            headings, paragraphs = plain_text(a['body'], titles)
            sentences = [s for p in paragraphs for s in _SENTENCE.split(p)]
            fields = {
                'title': a['title'],
                'summary': a['summary'] + ' ' + ' '.join(a.get('tags', [])),
                'headings': ' '.join(headings),
                'body': ' '.join(paragraphs),
            }
            self.docs.append({'slug': a['slug'], 'title': a['title'], 'summary': a['summary'],
                              'title_terms': frozenset(analyze(a['title'])),
                              'type': a.get('type', 'article'), 'sentences': sentences,
                              'sentence_terms': [frozenset(analyze(x)) for x in sentences]})
            for f in FIELDS:
                pos = 0
                for tok in tokens(fields[f]):
                    if tok in STOP:
                        pos += 1
                        continue
                    term = stem(tok)
                    self.postings[term].setdefault(i, {}).setdefault(f, []).append(pos)
                    self.surface[term][tok] += 1
                    pos += 1
                lengths[f].append(pos)
        self.N = len(self.docs)
        self.length = lengths
        self.avg = {f: (sum(lengths[f]) / self.N) or 1.0 for f in FIELDS}
        self.df = {t: len(p) for t, p in self.postings.items()}
        self.build_ms = (time.perf_counter() - t0) * 1000

    # ---- ranking -------------------------------------------------------
    def idf(self, term):
        df = self.df.get(term, 0)
        return math.log(1 + (self.N - df + 0.5) / (df + 0.5))

    def _bm25f(self, terms, doc):
        score = 0.0
        for t in terms:
            fp = self.postings.get(t, {}).get(doc)
            if not fp:
                continue
            tf = sum(WEIGHTS[f] * len(p) / (1 - B[f] + B[f] * self.length[f][doc] / self.avg[f])
                     for f, p in fp.items())
            score += self.idf(t) * tf / (K1 + tf)
        return score

    # ---- queries -------------------------------------------------------
    @staticmethod
    def parse(query):
        """Return (terms, phrases): all stemmed query terms, and the stemmed
        quoted phrases. Stop words inside phrases keep their positions."""
        phrases = []
        for m in re.finditer(r'"([^"]+)"', query):
            toks = tokens(m.group(1))
            phrases.append([stem(t) if t not in STOP else None for t in toks])
        loose = re.sub(r'"[^"]*"', ' ', query)
        terms = [stem(t) for t in tokens(loose) if t not in STOP]
        for p in phrases:
            terms += [t for t in p if t]
        if not terms:  # a query of nothing but stop words
            terms = [stem(t) for t in tokens(query)]
        seen = set()
        terms = [t for t in terms if not (t in seen or seen.add(t))]
        return terms, phrases

    def search(self, query, limit=20):
        t0 = time.perf_counter()
        terms, phrases = self.parse(query)
        candidates = set()
        for t in terms:
            candidates |= set(self.postings.get(t, {}))
        results = []
        for d in candidates:
            if not all(self._phrase_ok(p, d) for p in phrases):
                continue
            results.append((self._bm25f(terms, d), d))
        # A query that is exactly an article's title (after stemming) is a
        # navigational query: that article goes first.
        qset = frozenset(terms)
        results.sort(key=lambda x: (self.docs[x[1]]['title_terms'] != qset, -x[0],
                                    self.docs[x[1]]['title'].lower()))
        hits = [{**{k: self.docs[d][k] for k in ('slug', 'title', 'summary', 'type')},
                 'score': round(s, 3), 'snippet': self.snippet(d, terms)}
                for s, d in results[:limit]]
        return {'query': query, 'terms': terms, 'total': len(results), 'hits': hits,
                'ms': round((time.perf_counter() - t0) * 1000, 2)}

    def _phrase_ok(self, phrase, doc):
        """Phrase check that allows for stop words: positions are counted with
        stop words included, so gaps are matched by offset."""
        pairs = [(k, t) for k, t in enumerate(phrase) if t]
        if not pairs:
            return True
        fps = [self.postings.get(t, {}).get(doc) for _, t in pairs]
        if any(not fp for fp in fps):
            return False
        for f in FIELDS:
            plists = [fp.get(f) for fp in fps]
            if any(p is None for p in plists):
                continue
            k0 = pairs[0][0]
            sets = [set(p) for p in plists]
            for start in plists[0]:
                if all(start - k0 + k in sets[j] for j, (k, _) in enumerate(pairs)):
                    return True
        return False

    # ---- snippets ------------------------------------------------------
    def snippet(self, doc, terms, width=240):
        """The sentence (or pair of sentences) with the most distinct query
        terms, trimmed around the first match, with matches highlighted."""
        want = set(terms)
        sents = self.docs[doc]['sentences']
        best, best_score = None, 0
        for i, terms_i in enumerate(self.docs[doc]['sentence_terms']):
            found = terms_i & want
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


def trim(text, want, width):
    if len(text) <= width:
        return text
    first = None
    for m in re.finditer(r'[A-Za-z0-9À-ɏ]+', text):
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
    for m in re.finditer(r'[A-Za-z0-9À-ɏ]+', text):
        word = fold(m.group(0))
        if word not in STOP and stem(word) in want:
            out.append(escape(text[last:m.start()]))
            out.append(Markup('<mark>') + escape(m.group(0)) + Markup('</mark>'))
            last = m.end()
    out.append(escape(text[last:]))
    return Markup('').join(out)
