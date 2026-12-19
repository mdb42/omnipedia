"""Text normalization shared by `overlap` and `terms`.

  - stem(word): the site's Porter stemmer (app/porter.py), loaded from its file
    the way corpus.py loads app/wiki.py, so the Flask app is never imported;
  - content_tokens(text): folded, math-free word tokens without stop words or
    numbers, for similarity;
  - singular(word) and term_key(phrase): the light normalization used for
    glossary terms (case, plurals, hyphens, the spelling groups of
    lint_terms.json), which keeps terms readable where stemming would not;
  - strong_blocks(html): the corpus walker's text blocks with the spans of
    <strong> text kept, for bolded definitions;
  - reading_order(corpus): a sort key per page in reading order (the
    collections in `order:`, each collection's list of units, the
    article list of each topic page).
"""
import importlib.util
import json
import re
from functools import lru_cache
from pathlib import Path

from . import textstats
from .corpus import REPO, _HtmlWalker, _clean, _public

TERMS_FILE = Path(__file__).with_name('lint_terms.json')

STOP = frozenset("""a about above after again against all also although am an and any are as at be because been
before being below between both but by can could did do does doing done down during each either else
even every few for from further had has have having he her here hers herself him himself his how however
i if in into is it its itself just less let like may me might more most much must my myself neither
no nor not now of off on once one only or other otherwise our ours ourselves out over own per rather
same several she should since so some such than that the their theirs them themselves then there
therefore these they this those though through thus to too under until up upon us use used uses using
very via was we were what when where whereas whether which while who whom whose why will with within
without would yet you your yours yourself""".split())

_TOKEN = re.compile(r'[a-z0-9]+')
_WORDISH = re.compile(r"[a-z0-9]+(?:['’][a-z]+)?")


def _load_porter(repo=REPO):
    spec = importlib.util.spec_from_file_location('omnipedia_app_porter', Path(repo) / 'app' / 'porter.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.stem


_porter = _load_porter()


@lru_cache(maxsize=None)
def stem(word):
    """As app/search.py stems: words of one or two letters are kept."""
    return word if len(word) <= 2 else _porter(word)


def fold(text):
    return textstats.fold(text)


def plain_tokens(text):
    """All folded word tokens with mathematics removed (stop words kept): for shingles."""
    return _TOKEN.findall(fold(textstats.strip_math(text)).replace('’', "'").replace("'s", ''))


def content_tokens(text):
    """Stemmed content words: no math, no stop words, no numbers, no single letters."""
    return [stem(t) for t in plain_tokens(text) if t not in STOP and len(t) > 1 and not t.isdigit()]


# ---------------------------------------------------------------- terms

_INVARIANT = frozenset("""means series species news physics mathematics statistics economics genetics
analysis basis axis bias gas lens thesis hypothesis genesis corpus status bonus virus calculus focus
modulus radius consensus locus nucleus apparatus this its has was is us as yes always perhaps whereas
towards does goes ones plus thus versus various previous numerous continuous discrete anonymous
synonymous homogeneous heterogeneous simultaneous""".split())
_IRREGULAR = {'analyses': 'analysis', 'hypotheses': 'hypothesis', 'theses': 'thesis', 'axes': 'axis',
              'indices': 'index', 'matrices': 'matrix', 'vertices': 'vertex', 'criteria': 'criterion',
              'phenomena': 'phenomenon', 'children': 'child', 'men': 'man', 'women': 'woman',
              'bases': 'basis', 'appendices': 'appendix', 'simplices': 'simplex', 'optima': 'optimum',
              'maxima': 'maximum', 'minima': 'minimum', 'automata': 'automaton', 'loci': 'locus'}


def singular(word):
    """A plural English noun to its singular, conservatively (word is lowercase)."""
    if word in _IRREGULAR:
        return _IRREGULAR[word]
    if len(word) <= 3 or word in _INVARIANT or word.endswith(('ss', 'us', 'is', 'ous', "'s")):
        return word
    if word.endswith('ies') and len(word) > 4:
        return word[:-3] + 'y'
    if word.endswith(('sses', 'xes', 'ches', 'shes', 'zzes')):
        return word[:-2]
    if word.endswith('s') and not word.endswith('ss'):
        return word[:-1]
    return word


def _spelling_rules(path=TERMS_FILE):
    """[(compiled regex, canonical)] from the lint spelling groups: every variant maps to the group name."""
    rules = []
    try:
        groups = json.loads(Path(path).read_text(encoding='utf-8'))['groups']
    except (OSError, ValueError, KeyError):
        return rules
    for g in groups:
        canon = fold(g['name'])
        for v in g['variants']:
            fv = fold(v)
            if fv != canon:
                rules.append((re.compile(r'(?<![\w-])' + re.escape(fv) + r'(s?)(?![\w-])'), canon))
    return rules


SPELLING = _spelling_rules()
_LEADING = frozenset({'the', 'a', 'an', 'its', 'their', 'this', 'that', 'these', 'those'})


def term_tokens(text):
    """Folded, spelling-normalized, singularized tokens of a phrase or of running text.

    Hyphens, en-dashes and slashes separate words, so k-means, k means and
    k–means agree; possessive 's is dropped; each word is singularized."""
    t = fold(text).replace('’', "'")
    for rx, canon in SPELLING:
        t = rx.sub(lambda m, c=canon: c + m.group(1), t)
    t = t.replace("'s", '')
    return [singular(w) for w in _TOKEN.findall(t)]


def term_key(phrase):
    """The normalized key of a term: tokens joined by spaces, leading articles dropped."""
    toks = term_tokens(phrase)
    while toks and toks[0] in _LEADING:
        toks = toks[1:]
    return ' '.join(toks)


# ---------------------------------------------------------------- bold spans

OPEN, CLOSE = '\x03', '\x04'


class _StrongWalker(_HtmlWalker):
    """The corpus walker, with <strong>/<b> boundaries marked inside block text."""

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag in ('strong', 'b') and self._buf and not self._heading and not self._pre:
            self._buf[-1][1].append(OPEN)

    def _close(self, tag, a):
        if tag in ('strong', 'b') and self._buf and not self._heading and not self._pre:
            self._buf[-1][1].append(CLOSE)
        super()._close(tag, a)


def split_marked(text):
    """(plain text, [(start, end)]) from text with OPEN/CLOSE markers."""
    out, spans, start, depth = [], [], None, 0
    n = 0
    for ch in text:
        if ch == OPEN:
            if depth == 0:
                start = n
            depth += 1
        elif ch == CLOSE:
            depth = max(depth - 1, 0)
            if depth == 0 and start is not None:
                spans.append((start, n))
                start = None
        else:
            out.append(ch)
            n += 1
    plain = ''.join(out)
    # Trim spaces inside spans (whitespace collapsing can leave them).
    trimmed = []
    for s, e in spans:
        while s < e and plain[s].isspace():
            s += 1
        while e > s and plain[e - 1].isspace():
            e -= 1
        if e > s:
            trimmed.append((s, e))
    return plain, trimmed


def strong_blocks(html):
    """Text blocks of rendered HTML as the corpus walker sees them, with bold spans.

    Returns [{'kind', 'section', 'text', 'strong': [(start, end)]}]; section is
    the index into the page's `sections` (0 is the introduction). Text keeps
    mathematics as TeX, like the corpus paragraphs."""
    w = _StrongWalker()
    w.feed(html)
    w.close()
    blocks = []
    for b in w.blocks:
        text, spans = split_marked(b['text'])
        text = _public(text)
        if text.strip():
            # _clean already ran on the marked text; collapse again in case markers sat between spaces.
            cleaned = _clean(text)
            if cleaned != text:
                text, spans = _reclean(text, spans)
            blocks.append({'kind': b['kind'], 'section': b['section'], 'text': text, 'strong': spans})
    return blocks


def _reclean(text, spans):
    """Collapse runs of whitespace and strip, remapping span offsets."""
    keep, mapping = [], []
    prev_space = True
    for i, ch in enumerate(text):
        mapping.append(len(keep))
        if ch.isspace():
            if not prev_space:
                keep.append(' ')
            prev_space = True
        else:
            keep.append(ch)
            prev_space = False
    mapping.append(len(keep))
    out = ''.join(keep).rstrip()
    new = []
    for s, e in spans:
        s2, e2 = mapping[s], min(mapping[e], len(out))
        while s2 < e2 and out[s2] == ' ':
            s2 += 1
        while e2 > s2 and out[e2 - 1] == ' ':
            e2 -= 1
        if e2 > s2:
            new.append((s2, e2))
    return out, new


# ---------------------------------------------------------------- sentences

def sentence_at(text, pos):
    """The sentence of text containing offset pos (math kept as written)."""
    starts = [0]
    for m in re.finditer(r'[.!?]["”\')\]]*\s+(?=["“(\[]?[A-Z0-9$*])', text):
        head = text[:m.start() + 1]
        if re.search(r'(?:\b(?:e\.g|i\.e|et al|cf|vs|etc|Figs?|Eqs?|eqs?|Sec|Ch|No|Vol|pp|approx)|\b[A-Z])\.$', head):
            continue
        starts.append(m.end())
    starts.append(len(text) + 1)
    for a, b in zip(starts, starts[1:]):
        if a <= pos < b:
            return text[a:b].strip()
    return text.strip()


# ---------------------------------------------------------------- order

def _collection_order(corpus):
    """The collections (topic pages without a parent), in the order of /library: `order:`, then slug."""
    big = 10 ** 4
    roots = [p for p in corpus.pages.values() if p['type'] == 'topic' and not p['parent']]
    return [p['slug'] for p in sorted(roots, key=lambda p: (p['order'] if p['order'] is not None else big, p['slug']))]


def reading_order(corpus):
    """slug -> sortable key: collection order (`order:`), then the unit's place in its collection's list, then the
    page's place in its parent's list (reading notes oldest first)."""
    pages = corpus.pages
    big = 10 ** 4
    collections = _collection_order(corpus)
    ci_of = {s: i for i, s in enumerate(collections)}

    def chain(p):
        """[the page, its parent, ..., its collection] (cut at a cycle or a missing page)."""
        out, seen = [p], {p['slug']}
        while out[-1]['parent'] in pages and out[-1]['parent'] not in seen:
            seen.add(out[-1]['parent'])
            out.append(pages[out[-1]['parent']])
        return out

    def place(child, parent):
        lst = parent['list_links']
        return lst.index(child['slug']) if child['slug'] in lst else big

    keys = {}
    for p in pages.values():
        c = chain(p)
        root = c[-1]
        ci = ci_of.get(root['slug'], len(collections))
        if p is root:
            keys[p['slug']] = (ci, -1, 0, '', 0, p['slug'])
            continue
        ti = place(c[-2], root)   # the page's ancestor directly under the collection (or the page itself)
        if p['type'] == 'topic':
            keys[p['slug']] = (ci, ti, 0, '', 0, p['slug'])
            continue
        parent = c[1]
        # Notes on papers: oldest first, so the note on the paper that introduced an idea leads.
        date = str(p.get('date') or '')
        keys[p['slug']] = (ci, ti, 1, date or '9999', place(p, parent), p['slug'])
    return keys
