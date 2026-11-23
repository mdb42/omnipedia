"""Terms: glossary and keyword candidates.

Sources, per page (References and the navigation and question sections of
overlap_config.json left out):
  - bold: <strong> text in prose. A bold run inside a sentence is an inline
    use, and the sentence holding it is a candidate definition; it counts as
    a definition when the sentence reads like one ("X is ...", "called X",
    "X (abbreviation)"). A bold run that opens a paragraph or list item and
    ends in a full stop or colon is a label ("**Term frequency.** A review
    that ..."), and the text after it is the candidate definition. Entries
    of a "Terms used in this note" section are glossary entries.
  - titles: a page title names the page's concept ("Okapi BM25"; "Rings:
    Definition and Examples" names rings);
  - headings: section headings that are noun phrases used on other pages;
  - phrases: word sequences of two to four words that recur on many pages
    without stop words at either end (keywords, and glossary gaps when no
    page defines them).

Terms are normalized with textnorm.term_key: case, plurals, hyphens and the
spelling groups of lint_terms.json, so "Inverted indexes" and "inverted
index" are one term; "Sparse autoencoder (SAE)" is the term with the alias
SAE. A term is used on a page when its normalized words occur in the page's
prose, captions or table cells.

For each term: the pages that define it, the canonical page (a page whose
title names the term, then the strongest definition, then the earliest page
in course order: the courses as app/routes.py lists them, the topic outline
of each course page, each topic page's article list, then the library), the
defining sentences, the pages that use it, and the pages that use it
without linking any page that defines it (candidate links).
"""
import re
from collections import Counter, defaultdict

from . import textnorm
from .corpus import CORRECTIONS

MAX_TERM_WORDS = 6
PHRASE_MIN_PAGES = 5        # a recurring phrase is a keyword candidate on at least this many pages
HEADING_MIN_PAGES = 2       # a heading is a term candidate when other pages use it at least this often
GLOSSARY_MIN_PAGES = 2      # a glossary entry is used (or defined) on at least this many pages
COMMON_WORD_PAGES = 60      # a single word on more pages than this counts only on a page titled or tagged with it
RARE_WORD_PAGES = 25        # ... on more pages than this, only on a page whose title, tag or slug names it
DEFINITION_MAX = 420        # characters kept of a defining sentence
SKIP_SECTIONS = re.compile(r'^(?:research questions|how it connects|related topics|articles|where it leads|'
                           r'course materials|further reading|see also|reading list|code for this article)$', re.I)
GLOSSARY_SECTION = re.compile(r'^terms used in this note$', re.I)

# Words that do not start or end a term, or make a phrase a clause rather than a name.
_VERBISH = frozenset("""is are was were be been being has have had does do did can cannot could will would should
may might must shall not no yes than then so very more most less least too also only just still even
always never often sometimes usually here there when where why how what which who whom whose""".split())
_GENERIC = frozenset(textnorm.term_key(w) for w in """example examples case cases way ways result results part parts
step steps number numbers value values problem problems question questions point points idea ideas thing things
time times course text article articles section sections chapter chapters page pages figure figures table tables
note notes paper papers post posts study studies work works method methods approach approaches term terms use
uses kind kinds sort sorts form forms set sets type types other others first second third last new same different
following previous next above below main simple small large general specific particular important common
standard basic key whole full own several many much few each every all both either neither""".split())
_DEFINES = re.compile(
    r'(?:^|\W)(?:is|are|was|were|means|mean|denotes|denote|refers? to|stands? for|consists? of|'
    r'is defined as|are defined as|is called|are called|is known as)\W', re.I)
_CALLED = re.compile(r'(?:called|known as|termed|named|defined as|written|denoted)\s+(?:the\s+|an?\s+)?$', re.I)
_PAREN_ALIAS = re.compile(r'^(.*?)\s*\(([^()]{1,30})\)\s*$')
_ALIAS = re.compile(r'[A-Za-z][\w\-.+/ ]{0,24}')
_LIST_MARK = re.compile(r'^\s*(?:\d+[.)]\s*)?')
# A label's text defines it when it opens like a definition: "A crosscoder is ...", "The rate at which ...".
_LABEL_DEFINES = re.compile(r'^(?:(?:an?|the)\s+(?:[^\s.;]+\s+){0,3}?(?:is|are)\s+(?:an?|the|one|any)\s|'
                            r'(?:is|are|means|refers to)\s)', re.I)
# Words that make a recurring phrase site furniture rather than vocabulary ("et al", "the site repository").
PHRASE_STOP = frozenset(textnorm.term_key(w) for w in """et al py site repository tool tools experiment
experiments section sections chapter chapters table tables figure figures page pages article articles note notes
paper papers post posts course appendix eq eqs ibid pp vol author authors one two three four five six seven
eight nine ten first second third time times deal nothing enough say says said show shows call calls""".split())
# Labels that name a kind of statement or a part of an argument, not a concept.
LABEL_WORDS = frozenset(textnorm.term_key(w) for w in """proposition theorem definition corollary lemma proof
example remark claim note exercise introduction summary conclusion solution answer aside warning caution idea
intuition setup data method design findings limitations background motivation goal question step conjecture
observation construction notation problem caveat context aim scope procedure algorithm output input
evidence assumption assumptions interpretation implication check checks test tests""".split()) | {
    'worked example', 'key idea', 'main result', 'in practice', 'check your understanding'}


# ---------------------------------------------------------------- candidates

def clean_surface(text):
    """A bold or heading text as a term surface form: trailing punctuation and quotes removed."""
    t = text.strip().strip('"“”\'‘’*_')
    t = re.sub(r'[.:;,]+$', '', t).strip()
    return t.strip('"“”\'‘’')


def split_alias(surface):
    """("Sparse autoencoder", "SAE") from "Sparse autoencoder (SAE)"; (surface, None) otherwise."""
    m = _PAREN_ALIAS.match(surface)
    if m and m.group(1):
        alias = m.group(2).strip()
        return m.group(1).strip(), (alias if alias_ok(alias) else None)
    return surface, None


def alias_ok(alias):
    """An abbreviation or short name ("SAE", "d-gaps", "pLSA"), not a year, a count or a gloss."""
    if not _ALIAS.fullmatch(alias) or len(alias.split()) > 3:
        return False
    if re.match(r'(?:or|and|also|see|e\.g|i\.e|cf|for|in|on|as|section|table|figure|fig|appendix|chapter|'
                r'eq|p|pp|page)\b', alias, re.I):
        return False
    if re.search(r'\d{4}|,|\band\b|et al', alias):
        return False
    return any(c.isupper() for c in alias) or len(alias.split()) == 1


def term_shape_ok(key, surface):
    """True when a normalized key looks like a term: 1 to MAX_TERM_WORDS words, not a clause."""
    if not key or '$' in surface or '?' in surface or len(surface) > 80:
        return False
    toks = key.split()
    if not 1 <= len(toks) <= MAX_TERM_WORDS:
        return False
    if any(t in _VERBISH for t in toks):
        return False
    if toks[0] in textnorm.STOP or toks[-1] in textnorm.STOP:
        return False
    if all(t in _GENERIC or t.isdigit() or len(t) == 1 for t in toks):
        return False
    if all(t.isdigit() for t in toks) or re.fullmatch(r'[\d.,%]+', surface):
        return False
    return True


def bold_candidates(page, blocks):
    """Bold terms of a page: [{surface, key, alias, kind, section, sentence, definitional}].

    kind is 'glossary' (an entry of "Terms used in this note"), 'label' (a bold
    run opening a paragraph or list item, ending in '.' or ':') or 'inline'."""
    skip = excluded_for_terms(page)
    out = []
    for b in blocks:
        if b['kind'] not in ('p', 'item', 'quote'):
            continue
        sec = page['sections'][b['section']]
        heading = sec['heading'] or ''
        in_glossary = bool(GLOSSARY_SECTION.match(heading))
        if b['section'] in skip:
            continue
        text = b['text']
        lead = len(_LIST_MARK.match(text).group(0))
        for s, e in b['strong']:
            raw = text[s:e]
            after = text[e:e + 2]
            is_label = s <= lead and (raw.rstrip().endswith(('.', ':')) or after[:1] in ('.', ':'))
            surface, alias = split_alias(clean_surface(raw))
            key = textnorm.term_key(surface)
            if is_label:
                rest = text[e:].lstrip('.: ')
                sentence = _first_sentences(rest)
                kind = 'glossary' if in_glossary else 'label'
                strength = 2 if in_glossary else 1 if _LABEL_DEFINES.match(rest) else 0
            else:
                sentence = textnorm.sentence_at(text, s)
                kind = 'inline'
                strength = _inline_defines(text, s, e, sentence)
            out.append({'surface': surface, 'key': key, 'alias': alias, 'kind': kind,
                        'section': b['section'], 'sentence': sentence[:DEFINITION_MAX],
                        'strength': strength, 'definitional': strength > 0})
    return out


def _first_sentences(text, n=1):
    first = textnorm.sentence_at(text, 0)
    if n > 1 and len(first) < 80:
        rest = text[len(first):].strip()
        if rest:
            first += ' ' + textnorm.sentence_at(rest, 0)
    return first


def _inline_defines(text, s, e, sentence):
    """How strongly the sentence around an inline bold run defines it: 2 for "called **X**",
    "**X** (abbreviation)" or a sentence that opens with "(A|The) **X** is"; 1 for "**X**, ...,
    is" and similar; 0 when the bold is emphasis."""
    before, after = text[max(0, s - 40):s], text[e:e + 80]
    if _CALLED.search(before) or re.match(r'\s*\((?!\$)[^()]{1,30}\)', after):
        return 2
    verb = re.match(r'(?:\s*,[^.]{0,80}?,)?\s*(?:is|are|means|denotes|refers to|stands for)\b', after)
    start = sentence.find(text[s:e])
    opener = sentence[:start] if start >= 0 else before
    if verb and re.fullmatch(r'\s*(?:(?:an?|the|each|every)\s+)?', opener, re.I):
        return 2
    if verb:
        return 1
    if re.match(r'\s*[:,]\s', after) and _DEFINES.search(after):
        return 1
    return 0


def title_term(title):
    """The concept a title names: the part before a colon, without a leading article."""
    head = re.split(r'\s*[:–—]\s+', title, maxsplit=1)[0]
    return head.strip()


# ---------------------------------------------------------------- usage

def page_tokens(page, skip):
    """Normalized tokens of a page's prose, captions and cells (References and skipped sections out),
    as one list with None between blocks so phrases do not span blocks."""
    toks = []
    for b in page['paragraphs']:
        if b['kind'] == 'reference' or b['section'] in skip:
            continue
        toks.extend(textnorm.term_tokens(textnorm.textstats.strip_math(b['text'])))
        toks.append(None)
    return toks


def count_uses(token_lists, keys):
    """{key: {slug: occurrences}} for keys (space-joined tokens) in each page's token list."""
    by_first = defaultdict(set)
    for k in keys:
        parts = k.split()
        if not parts:
            continue
        by_first[parts[0]].add(len(parts))
    uses = defaultdict(Counter)
    for slug, toks in token_lists.items():
        n = len(toks)
        for i, t in enumerate(toks):
            if t is None or t not in by_first:
                continue
            for ln in by_first[t]:
                seg = toks[i:i + ln]
                if len(seg) == ln and None not in seg:
                    k = ' '.join(seg)
                    if k in keys:
                        uses[k][slug] += 1
    return uses


def _inner_caps(form):
    """True for forms with a capital after the first letter (SAE, QuALITY, BM25, PageRank)."""
    return any(c.isupper() for c in form[1:])


def count_exact(corpus, skip_by_page, forms):
    """{key: {slug: occurrences}} for exact (case-sensitive) forms, with an optional plural s."""
    if not forms:
        return {}
    alt = '|'.join(re.escape(f) for f in sorted(forms, key=lambda f: (-len(f), f)))
    rx = re.compile(r'(?<![\w-])(' + alt + r')s?(?![\w-])')
    out = defaultdict(Counter)
    for slug, page in sorted(corpus.pages.items()):
        skip = skip_by_page[slug]
        for b in page['paragraphs']:
            if b['kind'] == 'reference' or b['section'] in skip:
                continue
            for m in rx.finditer(textnorm.textstats.strip_math(b['text'])):
                out[forms[m.group(1)]][slug] += 1
    return out


def recurring_phrases(token_lists, min_pages=PHRASE_MIN_PAGES):
    """Two- to four-word phrases on at least min_pages pages, with no stop word at either end,
    no clause words, and not just part of a longer phrase with the same pages."""
    df = Counter()
    for toks in token_lists.values():
        seen = set()
        for n in (2, 3, 4):
            for i in range(len(toks) - n + 1):
                seg = toks[i:i + n]
                if None in seg:
                    continue
                if seg[0] in textnorm.STOP or seg[-1] in textnorm.STOP:
                    continue
                if any(t in _VERBISH or t in PHRASE_STOP or t.isdigit() or len(t) == 1 for t in seg):
                    continue
                seen.add(' '.join(seg))
        df.update(seen)
    keep = {k: v for k, v in df.items() if v >= min_pages and not all(t in _GENERIC or t in textnorm.STOP
                                                                       for t in k.split())}
    # Drop a phrase whose page count is nearly that of a longer phrase containing it.
    out = {}
    for k, v in keep.items():
        longer = [w for w in keep if len(w) > len(k) and (' ' + k + ' ') in (' ' + w + ' ')]
        if any(keep[w] >= 0.8 * v for w in longer):
            continue
        out[k] = v
    return out


# ---------------------------------------------------------------- analysis



def analyze(corpus):
    pages = corpus.pages
    order = textnorm.reading_order(corpus)
    case_counts = case_counts_of(pages)
    skip_by_page = {s: excluded_for_terms(p) for s, p in pages.items()}

    # Candidates: bold, titles, headings.
    cands = defaultdict(list)       # key -> [candidate dicts with slug]
    # A title head shared by several pages names a series ("System Card: ..."), not a concept.
    title_heads = Counter(textnorm.term_key(split_alias(title_term(p['title']))[0]) for p in pages.values())
    surfaces = defaultdict(Counter)
    aliases = defaultdict(Counter)
    for slug in sorted(pages):
        p = pages[slug]
        blocks = textnorm.strong_blocks(corpus.raw[slug]['html'])
        for c in bold_candidates(p, blocks):
            if not term_shape_ok(c['key'], c['surface']):
                continue
            c['slug'] = slug
            cands[c['key']].append(c)
            surfaces[c['key']][c['surface']] += 1
            if c['alias']:
                aliases[c['key']][c['alias']] += 1
        if p['authors'] or p['source']:
            continue  # a reading note's title is the paper's title, not a concept
        tt = title_term(p['title'])
        surface, alias = split_alias(tt)
        key = textnorm.term_key(surface)
        if term_shape_ok(key, surface) and title_heads[key] == 1 and len(key.split()) <= 5:
            cands[key].append({'slug': slug, 'kind': 'title', 'surface': surface, 'key': key, 'alias': alias,
                               'section': 0, 'sentence': '', 'definitional': True})
            surfaces[key][surface] += 1
            if alias:
                aliases[key][alias] += 1

    token_lists = {s: page_tokens(p, skip_by_page[s]) for s, p in sorted(pages.items())}
    headings = defaultdict(set)
    for slug, p in pages.items():
        for i, s in enumerate(p['sections'][1:], 1):
            if i in skip_by_page[slug] or not s['heading']:
                continue
            surface, alias = split_alias(clean_surface(s['heading']))
            key = textnorm.term_key(surface)
            if term_shape_ok(key, surface) and len(key.split()) <= 4:
                headings[key].add(slug)
                surfaces[key][surface] += 1
    phrases = recurring_phrases(token_lists)

    keys = set(cands) | set(headings) | set(phrases)
    alias_keys = {textnorm.term_key(a) for al in aliases.values() for a in al}
    uses = count_uses(token_lists, keys | alias_keys)
    # Acronyms and names written with inner capitals (QuALITY, MAP, SAE) are matched case-sensitively,
    # so that "quality" and "map" do not count as uses.
    exact = {}
    for key in keys:
        forms = list(surfaces.get(key, ()))
        if forms and all(_inner_caps(f) for f in forms):
            exact.update({f: key for f in forms})
    alias_of = {}
    for key, al in aliases.items():
        a = al.most_common(1)[0][0]
        if _inner_caps(a) or a.isupper():
            exact.setdefault(a, '\x00alias:' + key)
    exact_uses = count_exact(corpus, skip_by_page, exact)
    for key in set(exact.values()):
        if key.startswith('\x00alias:'):
            alias_of[key[len('\x00alias:'):]] = exact_uses.get(key, Counter())
        else:
            uses[key] = exact_uses.get(key, Counter())

    terms = []
    for key in sorted(keys):
        used = uses.get(key, Counter())
        defs = cands.get(key, [])
        sources = sorted({'bold' if d['kind'] != 'title' else 'title' for d in defs}
                         | ({'heading'} if key in headings else set()) | ({'phrase'} if key in phrases else set()))
        if not defs:
            # Headings and phrases alone: keep those other pages use, and not names ("Manning, Raghavan
            # and Schütze", "Claude Opus"), whose words the site writes capitalized.
            other = {s for s in used if s not in headings.get(key, ())}
            if key not in phrases and len(other) < HEADING_MIN_PAGES:
                continue
            if key in phrases and key not in headings and _is_name(key, case_counts):
                continue
        defining = _defining(defs, key, pages)
        if not defs and not used:
            continue
        ranked = sorted(defining, key=lambda d: _rank(d, key, pages, order))
        canonical = ranked[0] if ranked else None
        definers = sorted({d['slug'] for d in defining}, key=lambda s: order[s])
        alias = aliases[key].most_common(1)[0][0] if aliases[key] else None
        used_pages = sorted(used, key=lambda s: order[s])
        if alias and key in alias_of:
            used_pages = sorted(set(used_pages) | set(alias_of[key]), key=lambda s: order[s])
        elif alias and textnorm.term_key(alias) in uses:
            used_pages = sorted(set(used_pages) | set(uses[textnorm.term_key(alias)]), key=lambda s: order[s])
        unlinked = []
        # Suggest links only to a page that owns the term (title, tag or slug); a term merely
        # defined in passing somewhere has no page worth linking to.
        owner = ownership(pages[canonical['slug']], key) if canonical else 3
        if definers and (owner == 0 or (owner == 2 and ' ' in key)):
            dset = set(definers)
            for s in used_pages:
                if s in dset or dset & set(pages[s]['links']):
                    continue
                unlinked.append(s)
        record = {
            'term': _display(surfaces[key], key, case_counts),
            'key': key,
            'alias': alias,
            'variants': [f for f, _ in surfaces[key].most_common(5)],
            'sources': sources,
            'canonical': canonical['slug'] if canonical else None,
            'definition': next((d['sentence'] for d in ranked if d['sentence']), None),
            'defined_on': [{'slug': d['slug'], 'kind': d['kind'], 'definitional': d['definitional'],
                            'strength': d.get('strength', 2 if d['kind'] == 'title' else 0),
                            'owner': ownership(pages[d['slug']], key),
                            'section': pages[d['slug']]['sections'][d['section']]['heading'] or '(introduction)',
                            'anchor': pages[d['slug']]['sections'][d['section']]['anchor'] or '',
                            'sentence': d['sentence']}
                           for d in ranked][:8],
            'definers': definers,
            'bolded_on': sorted({d['slug'] for d in defs if d['kind'] != 'title'}, key=lambda s: order[s]),
            'headings_on': sorted(headings.get(key, ()), key=lambda s: order[s]),
            'used_on': len(used_pages),
            'uses': sum(used.values()),
            'used_pages': used_pages,
            'unlinked_uses': unlinked,
        }
        record['glossary'] = _glossary_worthy(record)
        terms.append(record)
    _attach_related(terms)
    terms.sort(key=lambda t: (not t['glossary'], -t['used_on'], t['key']))
    gl = [t for t in terms if t['glossary']]
    return {
        'summary': {
            'terms': len(terms), 'glossary_candidates': len(gl),
            'defined': sum(bool(t['definers']) for t in terms),
            'defined_on_several_pages': sum(len(t['definers']) >= 2 for t in gl),
            'undefined_frequent': sum(not t['definers'] and t['used_on'] >= 10 for t in terms),
            'candidate_links': sum(len(t['unlinked_uses']) for t in gl),
        },
        'terms': terms,
    }


def excluded_for_terms(page):
    """Sections whose text is not prose about the subject: References, Corrections and navigation."""
    out, cut = set(), None
    for i, s in enumerate(page['sections']):
        if i == 0:
            continue
        if cut is not None and s['level'] <= cut:
            cut = None
        h = (s['heading'] or '').strip()
        if cut is None and (s['references'] or SKIP_SECTIONS.match(h) or CORRECTIONS.match(h)):
            cut = s['level']
        if cut is not None:
            out.add(i)
    return out


def _defining(defs, key, pages):
    """Candidates that define the term: definitional bold, glossary entries, labels followed by
    a definition, and titles that name it."""
    out = []
    for d in defs:
        if d['kind'] == 'title' or d['kind'] == 'glossary' or d['definitional']:
            out.append(d)
    if not out:  # bold without a definitional sentence still marks where a term is introduced
        out = [d for d in defs if d['kind'] == 'inline']
    if any(d['kind'] == 'title' for d in out):
        for d in out:
            if d['kind'] == 'title' and not d['sentence']:
                d['sentence'] = _title_sentence(pages[d['slug']], key)
    return out


def _title_sentence(page, key):
    """For a title-defined term: the first sentence of the page's introduction that uses it, else ''."""
    toks = key.split()
    for b in page['paragraphs']:
        if b['section'] != 0 or b['kind'] not in ('p', 'item'):
            continue
        tt = textnorm.term_tokens(b['text'])
        for i in range(len(tt) - len(toks) + 1):
            if tt[i:i + len(toks)] == toks:
                return _sentence_with(b['text'], toks)[:DEFINITION_MAX]
    return ''


_ORIENTATION = re.compile(r'\barticle of\b|\bthe course text\b|\bfree companion\b|\bthis (?:unit|article) covers\b',
                          re.I)


def _sentence_with(text, toks):
    for s in re.split(r'(?<=[.!?])\s+(?=[A-Z$])', text):
        if _ORIENTATION.search(s):
            continue  # "It is the second article of ...": orientation, not a definition
        tt = textnorm.term_tokens(s)
        if any(tt[i:i + len(toks)] == toks for i in range(len(tt) - len(toks) + 1)):
            return s.strip()
    return textnorm.sentence_at(text, 0)


def ownership(page, key):
    """How directly a page is about a term: 0 its title names it, 1 a tag names it,
    2 its slug contains the term's words, 3 none of these."""
    if textnorm.term_key(split_alias(title_term(page['title']))[0]) == key:
        return 0
    if any(textnorm.term_key(t) == key for t in page['tags'] or []):
        return 1
    if set(key.split()) <= set(textnorm.term_tokens(page['slug'].replace('-', ' '))):
        return 2
    return 3


def _rank(d, key, pages, order):
    """Sort key for the canonical definer: ownership (title, tag, slug), definition strength, course order."""
    t = ownership(pages[d['slug']], key)
    if d['kind'] in ('title', 'glossary') or d.get('strength', 0) == 2 or (d['kind'] == 'label' and d['definitional']):
        strength = 0
    elif d['definitional']:
        strength = 1
    else:
        strength = 2
    return (t, strength, order[d['slug']], d['section'])


def _display(counter, key, case_counts):
    """The preferred surface form: the most common one, with each capitalized word lowercased
    when the site writes it in lowercase more often ("Text Classification" -> "text
    classification", while "Bayes" and "BM25" keep their capitals)."""
    if not counter:
        return key
    cased = Counter()
    for f, n in counter.items():
        f = re.sub(r'^(?:the|an?)\s+', '', f, flags=re.I)
        cased[' '.join(_word_case(w, case_counts) for w in f.split(' '))] += n
    form, _ = sorted(cased.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    return form


def _is_name(key, case_counts):
    """True when every content word of a phrase is written capitalized more often than not."""
    words = [w for w in key.split() if w not in textnorm.STOP]
    return bool(words) and all(case_counts.get(w.capitalize(), 0) >= case_counts.get(w, 0) for w in words)


def _word_case(word, case_counts):
    if not word[:1].isupper() or any(c.isupper() for c in word[1:]):
        return word  # lowercase already, or an acronym or a name with inner capitals
    lower = word[0].lower() + word[1:]
    return lower if case_counts.get(lower, 0) >= case_counts.get(word, 0) else word


def case_counts_of(pages):
    """Occurrences of each word form as written in the site's prose, for choosing a display case."""
    counts = Counter()
    for p in pages.values():
        for b in p['paragraphs']:
            if b['kind'] != 'reference':
                counts.update(re.findall(r"[A-Za-z][\w'’-]*", textnorm.textstats.strip_math(b['text'])))
    return counts


def _glossary_worthy(t):
    """A glossary candidate: defined somewhere, used or defined on at least two pages, not a bare name."""
    if not t['definers']:
        return False
    if t['used_on'] < GLOSSARY_MIN_PAGES and len(t['definers']) < 2:
        return False
    # A label that only some pages use is a section label, not a term, unless it is a definition.
    if t['key'] in LABEL_WORDS:
        return False
    strong = [d for d in t['defined_on']
              if (d['kind'] in ('glossary', 'title') or d['definitional']) and d['sentence']]
    if not strong:
        return False
    if len(t['key'].split()) == 1:
        # A single word needs a tight definition: a title, a glossary entry, "called X", "X (abbr.)",
        # "(A|The) X is" or a defining label, not just "... X is ..." somewhere in a sentence.
        strong = [d for d in strong if d['kind'] in ('glossary', 'title', 'label') or d['strength'] == 2]
        if not strong:
            return False
        owner = min(d['owner'] for d in strong)
        # An everyday word is a term only where a page that defines it is titled or tagged with it;
        # a less common one also when its page's slug names it, or when few pages use it.
        if t['used_on'] > COMMON_WORD_PAGES:
            return owner <= 1
        if t['used_on'] > RARE_WORD_PAGES:
            return owner <= 2
    return True


def _attach_related(terms):
    """related: other definers and pages whose bold or headings use the term (up to six)."""
    for t in terms:
        rel = [s for s in t['definers'] if s != t['canonical']]
        rel += [s for s in t['headings_on'] if s not in rel and s != t['canonical']]
        rel += [s for s in t['bolded_on'] if s not in rel and s != t['canonical']]
        t['related'] = rel[:6]


# ---------------------------------------------------------------- outputs

def glossary_draft(d):
    """The draft glossary source: one line per candidate, `term | definition | slug | related`."""
    lines = ['# Draft glossary source, generated by `python -m tools.analysis terms` (not curated).',
             '# One entry per line: term | definition sentence | defining slug | related slugs (comma-separated).',
             '# A | inside a definition (absolute values in TeX) is written \\|.',
             '# The definition is the defining page\'s own sentence, with math as TeX; rewrite before publishing.',
             '']
    for t in sorted((t for t in d['terms'] if t['glossary']), key=lambda t: t['key']):
        term = t['term'] + (f" ({t['alias']})" if t['alias'] else '')
        definition = re.sub(r'\s+', ' ', (t['definition'] or '').replace('|', r'\|')).strip()
        lines.append(f"{term} | {definition} | {t['canonical']} | {', '.join(t['related'])}")
    return '\n'.join(lines) + '\n'


def markdown_report(d, top=60):
    s = d['summary']
    terms = d['terms']
    gl = [t for t in terms if t['glossary']]
    lines = ['# Terms report', '',
             f"{s['terms']} terms found; {s['glossary_candidates']} glossary candidates (defined on a page and used "
             f"on at least {GLOSSARY_MIN_PAGES}), {s['defined_on_several_pages']} of them defined on more than one "
             f"page. {s['undefined_frequent']} terms are used on ten or more pages and defined nowhere. "
             f"{s['candidate_links']} uses of glossary terms sit on pages that link no defining page.", '',
             'Files: `terms.json` (every term), `glossary-draft.txt` (the glossary candidates as '
             '`term | definition | slug | related`).', '']
    lines += ['## Most used glossary candidates', '', '| term | canonical page | defined on | used on | unlinked |',
              '|---|---|---|---|---|']
    for t in gl[:top]:
        lines.append(f"| {t['term']} | `{t['canonical']}` | {len(t['definers'])} | {t['used_on']} | "
                     f"{len(t['unlinked_uses'])} |")
    several = sorted((t for t in gl if len(t['definers']) >= 3), key=lambda t: (-len(t['definers']), t['key']))
    lines += ['', '## Defined on several pages', '',
              'Each page bolds and defines the term. Candidates for one canonical definition and links.', '']
    for t in several[:top]:
        lines.append(f"- **{t['term']}** ({len(t['definers'])} pages; canonical `{t['canonical']}`): "
                     + ', '.join(f"`{x}`" for x in t['definers'][:10]) + (' ...' if len(t['definers']) > 10 else ''))
    undefined = sorted((t for t in terms if not t['definers'] and t['used_on'] >= 10 and ' ' in t['key']),
                       key=lambda t: (-t['used_on'], t['key']))
    lines += ['', '## Used widely, defined nowhere', '',
              'Phrases of two or more words used on ten or more pages that no page bolds as a definition or '
              'is titled with: glossary gaps, or plain vocabulary. Single words are in terms.json.', '']
    lines.append(', '.join(f"{t['term']} ({t['used_on']})" for t in undefined[:120]))
    by_page = defaultdict(list)
    for t in gl:
        if len(t['key'].split()) < 2 and t['used_on'] > 40:
            continue  # very common single words would flood this list
        for slug in t['unlinked_uses']:
            by_page[slug].append(t)
    lines += ['', '## Candidate links', '',
              'Pages that use a glossary term but link no page that defines it, where the canonical page is '
              'titled with the term (or, for a phrase, has it in its slug); single words used on more than 40 '
              'pages are left out here. The full lists are `unlinked_uses` in terms.json.', '']
    ranked = sorted(by_page.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    for slug, ts in ranked[:top]:
        lines.append(f"- `{slug}` ({len(ts)}): " + ', '.join(f"{t['term']} -> `{t['canonical']}`" for t in ts[:8])
                     + (' ...' if len(ts) > 8 else ''))
    lines += ['', '## Sample entries', '']
    for t in [t for t in gl if len(t['key'].split()) >= 2][:12]:
        lines.append(f"- **{t['term']}** (`{t['canonical']}`): {t['definition']}")
    lines.append('')
    return '\n'.join(lines)
