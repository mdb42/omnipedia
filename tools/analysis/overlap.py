"""Overlap: the same concept explained in depth on more than one page.

The style guide asks for each concept to be explained fully once and linked
elsewhere. This finds the places where that has not happened yet.

Units. From the corpus model, two levels:
  - paragraphs: prose paragraphs and block quotes, with consecutive list
    items of one section merged into one unit (a list explains as a whole);
    at least PARA_MIN_WORDS words;
  - sections: each heading's text with its subsections (and the
    introduction before the first heading), levels 2 and 3, at least
    SECTION_MIN_WORDS words.
Excluded: References, "Corrections ..." sections, and the standard
navigation and reading-note sections (overlap_config.json: "How it connects",
"Research questions", "Terms used in this note", "Articles", "Related
topics" ...), with their subsections; figure captions, table cells and code
(code blocks never reach the corpus text; inline code stays as words).

Measures.
  - cosine: TF-IDF over stemmed content words (app/porter.py, stop words,
    numbers and mathematics removed), sublinear term frequency, IDF from the
    units of the same level, vectors L2-normalized;
  - shingles: word 5-shingles over all words (stop words kept, math removed);
    Jaccard and containment (shared / smaller set) of two paragraphs. Exact
    sets through an inverted index: at this corpus size this is cheaper and
    more precise than MinHash, which would only estimate the same numbers.

Categories of a page pair (the strongest evidence decides):
  - near_duplicate: a paragraph pair with shingle Jaccard >= NEAR_JACCARD, or
    containment >= NEAR_CONTAIN with at least NEAR_MIN_SHARED shingles in common;
  - expected: a topic page and one of its own articles (the overview is meant
    to summarize), MTH 532 analogues (pages whose titles differ only in the
    analogous structure: ring/group, ideal/normal subgroup, integer/polynomial),
    sections whose heading announces a parallel ("Parallels with the
    integers"), or units whose shared vocabulary is mostly the name of one
    dataset or running example described on several pages, or sections a
    series of pages repeats by design (overlap_config.json);
  - parallel: everything else above the cosine thresholds.

Clusters join section units across pages whose cosine is at least
CLUSTER_COSINE, labelled by their heaviest shared stems.
"""
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import textnorm, textstats

PARA_MIN_WORDS = 30
SECTION_MIN_WORDS = 80
PARA_COSINE = 0.55        # paragraph pairs reported
SECTION_COSINE = 0.45     # section pairs reported
CLUSTER_COSINE = 0.5      # edges of concept clusters
MAX_DF_SHARE = 0.03       # terms in more units than this share do not generate candidates
NEAR_JACCARD = 0.35
NEAR_CONTAIN = 0.5
NEAR_MIN_SHARED = 12
SHINGLE = 5
SHINGLE_MAX_UNITS = 40    # a shingle in more paragraphs than this is a stock phrase
MERGE_ITEMS_MAX_WORDS = 250
EXCERPT = 220
THIN_COSINE = 0.65        # below this cosine, a match resting on fewer than THIN_TERMS words is thin
THIN_TERMS = 4.5

CONFIG_FILE = Path(__file__).with_name('overlap_config.json')


def load_config(path=CONFIG_FILE):
    """Compiled settings from overlap_config.json (see its _comment)."""
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    return {
        'boilerplate_headings': re.compile('^(?:' + '|'.join(raw['boilerplate_headings']) + ')$', re.I),
        'boilerplate_paragraphs': [(re.compile(x['pattern']), x.get('max_words')) if isinstance(x, dict)
                                   else (re.compile(x), None) for x in raw['boilerplate_paragraphs']],
        'boilerplate_sentences': re.compile('|'.join('(?:%s)' % x for x in raw['boilerplate_sentences'])),
        'template_headings': re.compile('^(?:' + '|'.join(raw['template_headings']) + ')$', re.I),
        'series': {name: re.compile(rx) for name, rx in raw.get('series', {}).items()},
        'datasets': {name: {textnorm.stem(textnorm.fold(f)) for f in forms} for name, forms in raw['datasets'].items()},
    }


CONFIG = load_config()

# MTH 532 analogues: the structure a title or heading is about.
STRUCTURES = [('group', re.compile(r'\b(?:groups?|subgroups?|cosets?|permutations?|symmetric|dihedral)\b', re.I)),
              ('ring', re.compile(r'\b(?:rings?|subrings?|ideals?|integral domains?)\b', re.I)),
              ('polynomial', re.compile(r'\b(?:polynomials?|f\[x\])', re.I)),
              ('integer', re.compile(r'\b(?:integers?|modulo n|z_?n)\b', re.I))]
PARALLEL_HEADING = re.compile(r'\b(?:parallels?|analog(?:ue)?s?|compared with|comparison with|'
                              r'the same (?:theorem|argument|proof)|for (?:groups|rings|polynomials|integers))\b', re.I)


# ---------------------------------------------------------------- units

def excluded_sections(page):
    """Indexes of sections that are boilerplate (with their subsections)."""
    out, cut = set(), None
    for i, s in enumerate(page['sections']):
        if i == 0:
            continue
        if cut is not None and s['level'] <= cut:
            cut = None
        if cut is None and (s['references'] or CONFIG['boilerplate_headings'].match((s['heading'] or '').strip())):
            cut = s['level']
        if cut is not None:
            out.add(i)
    return out


def subtree(sections, i):
    """Section indexes under section i, i included (the introduction is section 0 alone)."""
    if i == 0:
        return [0]
    out = [i]
    for j in range(i + 1, len(sections)):
        if sections[j]['level'] <= sections[i]['level']:
            break
        out.append(j)
    return out


def prose_blocks(page, skip, keep_gaps=False):
    """The page's prose blocks that count, with stock sentences removed (None for each
    block left out when keep_gaps, so callers can tell adjacent blocks apart)."""
    out = []
    for b in page['paragraphs']:
        if not _prose(b, skip):
            if keep_gaps:
                out.append(None)
            continue
        text, words = strip_boilerplate(b['text'])
        out.append(b if words is None else dict(b, text=text, words=words))
    return out


def _prose(block, skip):
    """True for a prose block outside the skipped sections and not a boilerplate paragraph."""
    return (block['kind'] in ('p', 'item', 'quote') and block['section'] not in skip
            and not boilerplate_paragraph(block['text'], block['words']))


_SENT = re.compile(r'(?<=[.!?])\s+(?=[A-Z])')


def strip_boilerplate(text):
    """Text without its stock sentences (overlap_config.json boilerplate_sentences), and its word count."""
    rx = CONFIG['boilerplate_sentences']
    if not rx.search(text):
        return text, None
    kept = ' '.join(x for x in _SENT.split(text) if not rx.search(x))
    return kept, textstats.word_count(kept)


def boilerplate_paragraph(text, words):
    """True for a stock paragraph (overlap_config.json boilerplate_paragraphs)."""
    return any(rx.search(text) and (limit is None or words <= limit)
               for rx, limit in CONFIG['boilerplate_paragraphs'])


def paragraph_units(page, skip=None):
    """Prose units of one page: paragraphs, quotes, and runs of list items merged."""
    skip = excluded_sections(page) if skip is None else skip
    units, run = [], None
    for b in prose_blocks(page, skip, keep_gaps=True):
        if b is None:
            run = None
            continue
        if b['kind'] == 'item' and run is not None and run['section'] == b['section'] \
                and run['words'] + b['words'] <= MERGE_ITEMS_MAX_WORDS:
            run['text'] += ' ' + b['text']
            run['words'] += b['words']
            continue
        u = {'section': b['section'], 'text': b['text'], 'words': b['words'], 'kind': b['kind']}
        units.append(u)
        run = u if b['kind'] == 'item' else None
    return [u for u in units if u['words'] >= PARA_MIN_WORDS]


def section_units(page, skip=None):
    """Section units: the introduction and each h2/h3 with its subsections."""
    skip = excluded_sections(page) if skip is None else skip
    by_sec = defaultdict(list)
    for b in prose_blocks(page, skip):
        by_sec[b['section']].append(b)
    out = []
    for i, s in enumerate(page['sections']):
        if i in skip or (i and s['level'] > 3):
            continue
        blocks = [b for j in subtree(page['sections'], i) for b in by_sec.get(j, [])]
        words = sum(b['words'] for b in blocks)
        if words >= SECTION_MIN_WORDS:
            out.append({'section': i, 'text': ' '.join(b['text'] for b in blocks), 'words': words})
    return out


# ---------------------------------------------------------------- weighting

# Words of argument rather than subject (proofs, worked examples): left out of the
# vectors, so two proofs do not match merely because both say "suppose ... hence".
DISCOURSE = frozenset(textnorm.stem(w) for w in """proof prove proves proved hence suppose let since thus
therefore follows follow show shows shown give gives given giving case cases exactly equal equals first second
third last next two three four five one element elements every each nonzero zero theorem lemma corollary
proposition definition example examples above below same different also both either way part parts step
steps result results instead even true false number numbers value values whose holds hold say says said
""".split())


def concept_tokens(text):
    """Stemmed content words of a unit, without the discourse words."""
    return [t for t in textnorm.content_tokens(text) if t not in DISCOURSE]


def tfidf(token_lists):
    """L2-normalized TF-IDF dicts (sublinear tf, idf = ln(N/df)) and the df table."""
    df = Counter()
    for toks in token_lists:
        df.update(set(toks))
    n = len(token_lists)
    vecs = []
    for toks in token_lists:
        tf = Counter(toks)
        v = {t: (1 + math.log(c)) * math.log(n / df[t]) for t, c in tf.items()}
        norm = math.sqrt(sum(w * w for w in v.values())) or 1.0
        vecs.append({t: w / norm for t, w in v.items() if w > 0})
    return vecs, df


def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(w * b.get(t, 0.0) for t, w in a.items())


def similar_pairs(vecs, owners, threshold, max_df):
    """Pairs (i, j, cosine) of vectors with different owners and cosine >= threshold.

    Candidates come from an inverted index over terms in at most max_df
    vectors; each candidate's cosine is then computed exactly."""
    index = defaultdict(list)
    for i, v in enumerate(vecs):
        for t, w in v.items():
            index[t].append((i, w))
    acc = defaultdict(float)
    for t in sorted(index):
        post = index[t]
        if len(post) < 2 or len(post) > max_df:
            continue
        for x in range(len(post)):
            i, wi = post[x]
            oi = owners[i]
            for y in range(x + 1, len(post)):
                j, wj = post[y]
                if owners[j] != oi:
                    acc[(i, j)] += wi * wj
    floor = threshold * 0.5
    out = []
    for (i, j), partial in acc.items():
        if partial >= floor:
            c = cosine(vecs[i], vecs[j])
            if c >= threshold:
                out.append((i, j, c))
    out.sort(key=lambda t: (-t[2], t[0], t[1]))
    return out


def effective_terms(a, b):
    """How many shared stems carry a cosine: (sum of contributions)^2 / sum of squares.
    Low values mean a match rests on two or three words."""
    c = [a[t] * b[t] for t in a.keys() & b.keys()]
    sq = sum(x * x for x in c)
    return round(sum(c) ** 2 / sq, 1) if sq else 0.0


def shared_terms(a, b, k=8):
    """The stems contributing most to the cosine of two vectors."""
    contrib = sorted(((a[t] * b[t], t) for t in a.keys() & b.keys()), key=lambda x: (-x[0], x[1]))
    return [t for _, t in contrib[:k]]


# ---------------------------------------------------------------- shingles

def shingles(text, k=SHINGLE):
    toks = textnorm.plain_tokens(text)
    return {' '.join(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def shingle_pairs(sets, owners, max_units=SHINGLE_MAX_UNITS):
    """{(i, j): shared} for sets with different owners sharing at least one shingle."""
    index = defaultdict(list)
    for i, s in enumerate(sets):
        for sh in s:
            index[sh].append(i)
    shared = Counter()
    for sh, units in index.items():
        if len(units) < 2 or len(units) > max_units:
            continue
        for x in range(len(units)):
            for y in range(x + 1, len(units)):
                i, j = units[x], units[y]
                if owners[i] != owners[j]:
                    shared[(i, j)] += 1
    return shared


def near_duplicate(shared, a_size, b_size):
    """(is_near_duplicate, jaccard, containment) for two shingle sets."""
    if not shared or not a_size or not b_size:
        return False, 0.0, 0.0
    jac = shared / (a_size + b_size - shared)
    con = shared / min(a_size, b_size)
    return (jac >= NEAR_JACCARD or (con >= NEAR_CONTAIN and shared >= NEAR_MIN_SHARED)), jac, con


# ---------------------------------------------------------------- expected parallels

def structures(text):
    """The algebraic structures a title or heading is about (group, ring, polynomial, integer)."""
    return {name for name, rx in STRUCTURES if rx.search(text)}


def analogue(pa, pb, wa, wb, topic_titles=None):
    """True for abstract algebra pages (the MTH 532 units), or matched sections, about different analogous structures
    (the same theorem for rings and for groups, for integers and for polynomials).
    A page's structures come from its title and its topic page's title."""
    if pa.get('collection') != 'abstract-algebra' or pb.get('collection') != 'abstract-algebra':
        return False
    if PARALLEL_HEADING.search(wa['heading']) or PARALLEL_HEADING.search(wb['heading']):
        return True
    tt = topic_titles or {}
    sa = structures(pa['title'] + ' ' + tt.get(pa.get('parent'), ''))
    sb = structures(pb['title'] + ' ' + tt.get(pb.get('parent'), ''))
    return bool(sa) and bool(sb) and not (sa & sb)


def topic_relation(pa, pb):
    """True when one page is the topic page (or library collection) of the other."""
    return (pa['type'] == 'topic' and pb.get('parent') == pa['slug']) or            (pb['type'] == 'topic' and pa.get('parent') == pb['slug'])


def dataset_of(stems_shared):
    """The dataset or running example behind a match: two of its forms among the top four shared stems."""
    top = set(stems_shared[:4])
    for name, forms in sorted(CONFIG['datasets'].items()):
        if len(top & forms) >= 2:
            return name
    return None


def series_of(pa, pb):
    """The name of a series of documents both pages are notes on, or None."""
    for name, rx in sorted(CONFIG['series'].items()):
        if rx.search(pa['slug']) and rx.search(pb['slug']):
            return name
    return None


def template_section(wa, wb):
    """True when both sides sit under the same template heading (one a series repeats by design)."""
    return wa['heading'] == wb['heading'] and bool(CONFIG['template_headings'].match(wa['heading']))


# ---------------------------------------------------------------- analysis

def _excerpt(text, n=EXCERPT):
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= n else text[:n].rsplit(' ', 1)[0] + ' ...'


def _links(pa, pb):
    ab, ba = pb['slug'] in pa['links'], pa['slug'] in pb['links']
    return 'both' if ab and ba else 'a->b' if ab else 'b->a' if ba else 'none'


def _where(page, sec):
    s = page['sections'][sec]
    return {'heading': s['heading'] or '(introduction)', 'anchor': s['anchor'] or ''}


def _stem_display(units_text):
    """stem -> most frequent surface word, for readable labels."""
    seen = defaultdict(Counter)
    for text in units_text:
        for t in textnorm.plain_tokens(text):
            if t not in textnorm.STOP and len(t) > 1 and not t.isdigit():
                seen[textnorm.stem(t)][t] += 1
    return {s: c.most_common(1)[0][0] for s, c in seen.items()}


def analyze(corpus):
    pages = corpus.pages
    slugs = sorted(pages)
    para, sect = [], []
    for slug in slugs:
        p = pages[slug]
        skip = excluded_sections(p)
        for u in paragraph_units(p, skip):
            para.append(dict(u, slug=slug))
        for u in section_units(p, skip):
            sect.append(dict(u, slug=slug))
    p_tokens = [concept_tokens(u['text']) for u in para]
    s_tokens = [concept_tokens(u['text']) for u in sect]
    p_vecs, _ = tfidf(p_tokens)
    s_vecs, _ = tfidf(s_tokens)
    p_own = [u['slug'] for u in para]
    s_own = [u['slug'] for u in sect]
    display = _stem_display(u['text'] for u in sect)

    p_pairs = similar_pairs(p_vecs, p_own, PARA_COSINE, max(20, int(MAX_DF_SHARE * len(para))))
    s_pairs = similar_pairs(s_vecs, s_own, SECTION_COSINE, max(20, int(MAX_DF_SHARE * len(sect))))
    sh_sets = [shingles(u['text']) for u in para]
    sh_shared = shingle_pairs(sh_sets, p_own)

    # Paragraph pairs: cosine pairs plus near-verbatim pairs found only by shingles.
    para_found = {}
    for i, j, c in p_pairs:
        para_found[(i, j)] = c
    for (i, j), n in sh_shared.items():
        if (i, j) not in para_found and near_duplicate(n, len(sh_sets[i]), len(sh_sets[j]))[0]:
            para_found[(i, j)] = cosine(p_vecs[i], p_vecs[j])

    by_pair = defaultdict(lambda: {'sections': [], 'paragraphs': []})
    topic_titles = {p['slug']: p['title'] for p in pages.values() if p['type'] == 'topic'}

    def key(a, b):
        return (a, b) if a < b else (b, a)

    for (i, j), c in para_found.items():
        a, b = para[i], para[j]
        if a['slug'] > b['slug']:
            a, b, i, j = b, a, j, i
        n = sh_shared.get((min(i, j), max(i, j)), 0)
        near, jac, con = near_duplicate(n, len(sh_sets[i]), len(sh_sets[j]))
        st = shared_terms(p_vecs[i], p_vecs[j])
        by_pair[(a['slug'], b['slug'])]['paragraphs'].append({
            'cosine': round(c, 3), 'effective_terms': effective_terms(p_vecs[i], p_vecs[j]),
            'jaccard': round(jac, 3), 'containment': round(con, 3),
            'near_duplicate': near, 'words': [a['words'], b['words']],
            'shared_terms': [display.get(t, t) for t in st],
            '_stems': st,
            'a': dict(_where(pages[a['slug']], a['section']), excerpt=_excerpt(a['text'])),
            'b': dict(_where(pages[b['slug']], b['section']), excerpt=_excerpt(b['text'])),
        })
    for i, j, c in s_pairs:
        a, b = sect[i], sect[j]
        if a['slug'] > b['slug']:
            a, b, i, j = b, a, j, i
        st = shared_terms(s_vecs[i], s_vecs[j])
        by_pair[(a['slug'], b['slug'])]['sections'].append({
            'cosine': round(c, 3), 'effective_terms': effective_terms(s_vecs[i], s_vecs[j]),
            'words': [a['words'], b['words']],
            'shared_terms': [display.get(t, t) for t in st], '_stems': st,
            'a': _where(pages[a['slug']], a['section']), 'b': _where(pages[b['slug']], b['section']),
        })

    pairs = []
    for (sa, sb), d in by_pair.items():
        pa, pb = pages[sa], pages[sb]
        d['sections'].sort(key=lambda x: (-x['cosine'], x['a']['anchor'], x['b']['anchor']))
        d['paragraphs'].sort(key=lambda x: (-x['near_duplicate'], -x['cosine'], x['a']['excerpt']))
        near = any(x['near_duplicate'] for x in d['paragraphs'])
        reasons = []
        if topic_relation(pa, pb):
            reasons.append('topic page and its article')
        evidence = d['sections'] + d['paragraphs']
        if evidence and all(analogue(pa, pb, x['a'], x['b'], topic_titles) for x in evidence):
            reasons.append('MTH 532 analogue')
        if evidence and all(template_section(x['a'], x['b']) for x in evidence):
            reasons.append('template section')
        series = series_of(pa, pb)
        if series:
            reasons.append('same series: ' + series)
        datasets = {dataset_of(x['_stems']) for x in evidence}
        if evidence and None not in datasets:
            reasons.append('same dataset or example: ' + ', '.join(sorted(datasets)))
        for x in evidence:
            x['thin'] = x['cosine'] < THIN_COSINE and x['effective_terms'] < THIN_TERMS and not x.get('near_duplicate')
        weak = all(x['thin'] for x in evidence)
        category = ('near_duplicate' if near and not reasons else 'expected' if reasons
                    else 'weak' if weak else 'parallel')
        best_s = d['sections'][0]['cosine'] if d['sections'] else 0.0
        best_p = d['paragraphs'][0]['cosine'] if d['paragraphs'] else 0.0
        # Volume: words in distinct matched paragraphs, the smaller side of each match.
        seen_a, seen_b, vol = set(), set(), 0
        for x in d['paragraphs']:
            ka, kb = (x['a']['anchor'], x['a']['excerpt']), (x['b']['anchor'], x['b']['excerpt'])
            if ka not in seen_a and kb not in seen_b:
                vol += min(x['words'])
            seen_a.add(ka)
            seen_b.add(kb)
        score = round(max(best_s, best_p) + min(vol, 1500) / 3000, 3)
        for x in evidence:
            x.pop('_stems', None)
        pairs.append({
            'a': sa, 'b': sb, 'title_a': pa['title'], 'title_b': pb['title'],
            'group_a': corpus.group_of(pa), 'group_b': corpus.group_of(pb),
            'category': category, 'expected_reasons': reasons, 'near_duplicate': near,
            'links': _links(pa, pb), 'score': score, 'best_section_cosine': best_s,
            'best_paragraph_cosine': best_p, 'matched_words': vol,
            'sections': d['sections'][:5], 'paragraphs': d['paragraphs'][:6],
            'more_paragraphs': max(0, len(d['paragraphs']) - 6),
        })
    pairs.sort(key=lambda x: (-x['score'], x['a'], x['b']))

    clusters = _clusters(sect, s_vecs, s_pairs, pages, display, {(p['a'], p['b']): p['category'] for p in pairs})
    cats = Counter(p['category'] for p in pairs)
    return {
        'summary': {
            'paragraph_units': len(para), 'section_units': len(sect), 'page_pairs': len(pairs),
            'near_duplicate': cats['near_duplicate'], 'parallel': cats['parallel'], 'expected': cats['expected'],
            'weak': cats['weak'],
            'unlinked_parallel': sum(p['category'] == 'parallel' and p['links'] == 'none' for p in pairs),
            'clusters': len(clusters),
        },
        'thresholds': {'paragraph_cosine': PARA_COSINE, 'section_cosine': SECTION_COSINE,
                       'cluster_cosine': CLUSTER_COSINE, 'near_jaccard': NEAR_JACCARD,
                       'near_containment': NEAR_CONTAIN, 'near_min_shared': NEAR_MIN_SHARED,
                       'shingle': SHINGLE, 'paragraph_min_words': PARA_MIN_WORDS,
                       'section_min_words': SECTION_MIN_WORDS},
        'pairs': pairs,
        'clusters': clusters,
    }


def _clusters(sect, vecs, s_pairs, pages, display, category):
    """Connected components of section units joined by cosine >= CLUSTER_COSINE, over two or more pages."""
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    for i, j, c in s_pairs:
        if c < CLUSTER_COSINE:
            continue
        a, b = sect[i]['slug'], sect[j]['slug']
        if category.get((min(a, b), max(a, b))) == 'expected':
            continue
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    groups = defaultdict(list)
    for x in list(parent):
        groups[find(x)].append(x)
    out = []
    for members in groups.values():
        members = sorted(set(members))
        slugs = sorted({sect[m]['slug'] for m in members})
        if len(slugs) < 2:
            continue
        centroid = Counter()
        for m in members:
            for t, w in vecs[m].items():
                centroid[t] += w
        label = [display.get(t, t) for t, _ in sorted(centroid.items(), key=lambda kv: (-kv[1], kv[0]))[:6]]
        out.append({
            'label': label, 'pages': len(slugs),
            'units': [{'slug': sect[m]['slug'], 'title': pages[sect[m]['slug']]['title'],
                       **_where(pages[sect[m]['slug']], sect[m]['section']), 'words': sect[m]['words']}
                      for m in members],
        })
    out.sort(key=lambda c: (-c['pages'], -len(c['units']), c['label']))
    return out


# ---------------------------------------------------------------- report

def _ref(slug, where):
    return f"`{slug}`" + (f" § {where['heading']}" if where['heading'] != '(introduction)' else ' (intro)')


def markdown_report(d, top=40):
    s, th = d['summary'], d['thresholds']
    lines = ['# Overlap report', '',
             f"{s['paragraph_units']} paragraph units, {s['section_units']} section units. "
             f"{s['page_pairs']} page pairs share a paragraph (cosine >= {th['paragraph_cosine']}) or a section "
             f"(cosine >= {th['section_cosine']}): {s['near_duplicate']} near-duplicates, {s['parallel']} parallel "
             f"explanations ({s['unlinked_parallel']} of them between pages that do not link each other), "
             f"{s['expected']} expected parallels, {s['weak']} weak matches. {s['clusters']} concept clusters.", '',
             'Sections: near-duplicates, concept clusters, parallel explanations (the review list), parallel '
             'pairs that do not link each other, weak matches, expected parallels.', '',
             'Links: `a->b` means the first page links the second; `none` means neither links the other.', '']

    def pair_block(p):
        out = [f"### {p['title_a']} / {p['title_b']}", '',
               f"`{p['a']}` ({p['group_a']}) and `{p['b']}` ({p['group_b']}); score {p['score']}, "
               f"links {p['links']}, about {p['matched_words']} matched words"
               + (f"; expected: {'; '.join(p['expected_reasons'])}" if p['expected_reasons'] else '') + '.', '']
        for x in p['sections'][:3]:
            out.append(f"- section {x['cosine']}: {_ref(p['a'], x['a'])} / {_ref(p['b'], x['b'])} "
                       f"({', '.join(x['shared_terms'][:6])})")
        for x in p['paragraphs'][:3]:
            tag = f"near-duplicate (Jaccard {x['jaccard']}, containment {x['containment']})" \
                if x['near_duplicate'] else f"paragraph {x['cosine']}" + (' (thin)' if x.get('thin') else '')
            out.append(f"- {tag}: {_ref(p['a'], x['a'])} / {_ref(p['b'], x['b'])} "
                       f"({', '.join(x['shared_terms'][:6])})")
            out.append(f"    - a: {x['a']['excerpt']}")
            out.append(f"    - b: {x['b']['excerpt']}")
        out.append('')
        return out

    pairs = d['pairs']
    near = [p for p in pairs if p['category'] == 'near_duplicate']
    par = [p for p in pairs if p['category'] == 'parallel']
    exp = [p for p in pairs if p['category'] == 'expected']
    lines += ['## Near-duplicates', '', 'Paragraphs repeated nearly word for word on two pages.', '']
    for p in near[:top]:
        lines += pair_block(p)
    if len(near) > top:
        lines += [f'... and {len(near) - top} more in overlap.json.', '']
    lines += ['## Concept clusters', '',
              f"Sections joined by cosine >= {th['cluster_cosine']} across pages (expected pairs left out). "
              'A cluster over three or more pages is a concept explained in several places.', '']
    for c in d['clusters'][:top]:
        lines.append(f"- **{', '.join(c['label'][:4])}** ({c['pages']} pages): " + '; '.join(
            f"`{u['slug']}` § {u['heading']}" for u in c['units'][:8]) + (' ...' if len(c['units']) > 8 else ''))
    lines += ['', '## Parallel explanations', '',
              'The same concept explained on two pages, strongest first. Candidates for one canonical '
              'explanation plus a summary and a link.', '']
    for p in par[:top]:
        lines += pair_block(p)
    if len(par) > top:
        lines += [f'... and {len(par) - top} more in overlap.json.', '']
    lines += ['## Parallel pairs that do not link each other', '',
              'At the least, each should link the other or the canonical page.', '']
    for p in (p for p in par if p['links'] == 'none'):
        x = (p['sections'] + p['paragraphs'])[0]
        lines.append(f"- `{p['a']}` / `{p['b']}` (score {p['score']}): {_ref(p['a'], x['a'])} / "
                     f"{_ref(p['b'], x['b'])} ({', '.join(x['shared_terms'][:5])})")
    weak = [p for p in pairs if p['category'] == 'weak']
    lines += ['', '## Weak matches', '',
              f"Every match rests on a few words (cosine below {THIN_COSINE} and fewer than {THIN_TERMS} effective "
              'shared words): mostly shared vocabulary rather than a shared explanation. Skim.', '']
    for p in weak[:top]:
        x = (p['sections'] + p['paragraphs'])[0]
        lines.append(f"- `{p['a']}` / `{p['b']}` ({', '.join(x['shared_terms'][:5])})")
    lines += ['', '## Expected parallels', '',
              'Overlap that is there by design; listed so a reviewer can confirm it stays a summary.', '']
    reasons = Counter(r.split(':')[0] for p in exp for r in p['expected_reasons'])
    lines.append('By reason: ' + ', '.join(f'{k} {v}' for k, v in sorted(reasons.items())) + '.')
    lines.append('')
    for p in exp[:top]:
        lines.append(f"- `{p['a']}` / `{p['b']}` (score {p['score']}, {'; '.join(p['expected_reasons'])})")
    lines.append('')
    return '\n'.join(lines)
