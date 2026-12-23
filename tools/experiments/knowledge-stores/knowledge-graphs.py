"""Numbers for the library article `knowledge-graphs` (collection information-retrieval).

The site graph of sitegraph.py at its pinned commit: sizes, schema checks, degrees, basic graph patterns
and their join orders, an equivalence by homomorphism, regular path queries by the product construction,
completeness estimates (including a hand-judged sample of unlinked title mentions, data/link-sample.tsv),
the identity problem of author names, neighborhoods and verbalized triples. Every number the article shows
is computed here and asserted, and the script checks that each appears on the page (chk).

Runs under the system Python 3.13 or Python 3.11 with the standard library only, in about a minute.
    python tools/experiments/knowledge-stores/knowledge-graphs.py
"""
import math
import re
import random
import sys
from collections import Counter, defaultdict, deque
from fractions import Fraction as Fr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sitegraph  # noqa: E402

PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / 'knowledge-graphs.md'
TEXT = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []
wrong = []
R = {}   # every value, by name, for the printout


def half_up(value, places):
    value = value if isinstance(value, Fr) else Fr(repr(float(value)))
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    sign = '-' if value < 0 and k else ''
    return f'{sign}{whole:,}' + (f'.{part:0{places}d}' if places else '')


def chk(name, value, shown=None):
    """Record a value; if `shown` is given, assert the page's rounding of it and that the page shows it."""
    R[name] = value
    if shown is None:
        return
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(Fr(value) if isinstance(value, int) else value, places) if not isinstance(value, str) else value
    if got != shown:
        wrong.append((name, got, shown))
    if TEXT and shown not in TEXT:
        missing.append((name, shown))


def show(name, value):
    chk(name, value, SHOWN.get(name))


SHOWN = {   # name -> the string the article prints
    'pages': '850', 'wiki_pages': '270', 'library_pages': '580', 'entities': '10,105', 'triples': '39,157',
    'kind_tag': '2,492', 'kind_work': '2,831', 'kind_person': '3,921', 'kind_course': '4', 'kind_class': '7',
    'rel_links_to': '9,631', 'rel_in_topic': '802', 'rel_in_course': '41', 'rel_tagged': '6,486',
    'rel_cites': '4,763', 'rel_notes_on': '347', 'rel_has_author': '6,989', 'rel_type': '10,098',
    'class_Article': '459', 'class_Topic': '68', 'class_ReadingNote': '323', 'digest16': '0011bcc09cd4e8fe',
    'schema_violations': '0', 'no_topic_pages': '48', 'links_mean_degree': '11.33', 'max_out': '324',
    'second_out': '155', 'max_in': '57', 'mentions': '14,942', 'mentions_per_link': '1.55',
    'reciprocal_triples': '4,098', 'reciprocal_share': '0.43', 'reciprocal_pairs': '2,049',
    'bm25_in': '52', 'bm25_out': '14', 'bm25_dist_1': '14', 'bm25_dist_2': '88', 'bm25_dist_3': '278',
    'bm25_dist_4': '242', 'bm25_dist_5': '224', 'bm25_dist_6': '3', 'diameter': '10', 'radius': '5',
    'persons_comma': '3,778', 'surnames_multi': '376', 'variant_pairs': '103',
    'rob_solutions': '17', 'rob_pages': '9', 'rob_works': '7', 'rob_top_work_pages': '4',
    'rob_order1': '4,763', 'rob_order2': '7', 'triangle_solutions': '18,240', 'triangles': '6,080',
    'tri_intermediate': '123,637', 'core_solutions': '12,106', 'long_solutions': '16,480',
    'core_answers': '10,525', 'mono_small': '16', 'topic_depth_0': '48', 'topic_depth_1': '657',
    'topic_depth_2': '145', 'root_anthropic': '325', 'root_statistics': '120', 'root_ir': '49',
    'bm25_lc_works': '66', 'bm25_lc_states': '81', 'bm25_coauthor_pages': '131',
    'works_no_author': '29', 'works_no_year': '165', 'works_with_doi': '718', 'works_with_arxiv': '374',
    'notes_matched': '323', 'works_cited_once': '2,147', 'pages_citing': '846',
    'title_count': '833', 'titles_one_word': '17', 'mentioned_pairs': '7,943', 'mentioned_linked': '7,144',
    'linked_share_raw': '0.899', 'anchor_pairs': '7,068', 'prose_linked': '677', 'bare_links': '1,374', 'completeness_pct': '91', 'mentioned_unlinked': '799', 'sample_n': '40', 'sample_yes': '37',
    'sample_share': '0.925', 'missing_links_est': '739', 'completeness_est': '0.906',
    'wilson_lo': '0.801', 'wilson_hi': '0.974', 'completeness_lo': '0.902', 'completeness_hi': '0.918',
    'n1_median': '36', 'n1_max': '667', 'bm25_n1': '79', 'bm25_n2': '2,613', 'bm25_n2_links': '1,192',
    'verbal_triples': '24', 'verbal_words': '380', 'p1_hom': '8', 'p1_inj': '4', 'p1_tri': '3',
    'p3_states': '6', 'p4_c': '0.923', 'p4_c1': '0.899', 'rob_top_tied': '2',
}


g = sitegraph.build(with_pages=True)
pages = g.pages
P = lambda s: f'page:{s}'  # noqa: E731

# ------------------------------------------------------------------ sizes
kinds = Counter(e['kind'] for e in g.entities.values())
rels = Counter(r for _, r, _ in g.triples)
show('pages', kinds['page'])
show('wiki_pages', sum(1 for p in pages.values() if p['section'] == 'wiki'))
show('library_pages', sum(1 for p in pages.values() if p['section'] == 'library'))
show('entities', len(g.entities))
show('triples', len(g.triples))
for k in ('tag', 'work', 'person', 'course', 'class'):
    show(f'kind_{k}', kinds[k])
for r in sitegraph.RELATIONS:
    show(f'rel_{r}', rels[r])
assert sum(rels.values()) == len(g.triples)
cls = Counter(t for h, r, t in g.triples if r == 'type' and h.startswith('page:'))
for c in ('Article', 'Topic', 'ReadingNote'):
    show(f'class_{c}', cls[f'class:{c}'])
show('digest16', sitegraph.digest(g)[:16])

# ------------------------------------------------------------------ schema: domain and range
DOMAIN_RANGE = {'links_to': ('page', 'page'), 'in_topic': ('page', 'page'), 'in_course': ('page', 'course'),
                'tagged': ('page', 'tag'), 'cites': ('page', 'work'), 'notes_on': ('page', 'work'),
                'has_author': ('work', 'person'), 'type': (None, 'class')}
viol = sum(1 for h, r, t in g.triples
           if (DOMAIN_RANGE[r][0] and g.kind(h) != DOMAIN_RANGE[r][0]) or g.kind(t) != DOMAIN_RANGE[r][1])
show('schema_violations', viol)
# functional relations: at most one tail per head
for r in ('in_topic', 'in_course', 'type'):
    assert max(Counter(h for h, _ in g.pairs(r)).values()) == 1, r
untyped = [e for e in g.entities if e.split(':')[0] != 'class' and not g.out(e, 'type')]
assert not untyped
# topic parents are topic pages
bad_parent = [(h, t) for h, t in g.pairs('in_topic') if g.out(t, 'type') != ['class:Topic']]
show('in_topic_parent_not_topic', len(bad_parent))
show('no_topic_pages', sum(1 for s in pages if not g.out(P(s), 'in_topic')))
show('topic_field_unresolved', sum(1 for p in pages.values() if p['topic'] and p['topic'] not in pages))

# ------------------------------------------------------------------ degrees (links_to)
L = g.pairs('links_to')
outd = Counter(h for h, _ in L)
ind = Counter(t for _, t in L)
assert sum(outd.values()) == sum(ind.values()) == len(L)
show('links_mean_degree', Fr(len(L), kinds['page']))
show('max_out', outd.most_common(1)[0][1])
show('max_out_page', outd.most_common(1)[0][0])
show('max_in', ind.most_common(1)[0][1])
show('max_in_page', ind.most_common(1)[0][0])
show('second_out', outd.most_common(2)[1][1])
show('zero_out', sum(1 for s in pages if outd[P(s)] == 0))
show('zero_in', sum(1 for s in pages if ind[P(s)] == 0))
Ls = set(L)
recip = sum(1 for h, t in L if (t, h) in Ls)
show('reciprocal_triples', recip)
show('reciprocal_pairs', recip // 2)
show('reciprocal_share', Fr(recip, len(L)))
show('bm25_in', ind[P('okapi-bm25')])
show('bm25_out', outd[P('okapi-bm25')])
show('self_links_dropped', sum(1 for m in g.mentions if m['source'] == m['target']))
show('mentions', len(g.mentions))
show('dangling', len(g.dangling))
show('mentions_per_link', Fr(len(g.mentions) - R['self_links_dropped'], len(L)))


def sccs(nodes, adj):
    index, low, on, st, comps, c = {}, {}, set(), [], [], [0]
    for v0 in nodes:
        if v0 in index:
            continue
        index[v0] = low[v0] = c[0]; c[0] += 1; st.append(v0); on.add(v0)  # noqa: E702
        stack = [(v0, iter(adj[v0]))]
        while stack:
            v, it = stack[-1]
            w = next(it, None)
            if w is None:
                stack.pop()
                if stack:
                    low[stack[-1][0]] = min(low[stack[-1][0]], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        x = st.pop(); on.discard(x); comp.append(x)  # noqa: E702
                        if x == v:
                            break
                    comps.append(comp)
            elif w not in index:
                index[w] = low[w] = c[0]; c[0] += 1; st.append(w); on.add(w)  # noqa: E702
                stack.append((w, iter(adj[w])))
            elif w in on:
                low[v] = min(low[v], index[w])
    return comps


adj = defaultdict(list)
for h, t in L:
    adj[h].append(t)
comps = sccs([P(s) for s in sorted(pages)], adj)
show('scc_count', len(comps))


def bfs(src, adj):
    dist = {src: 0}
    q = deque([src])
    while q:
        v = q.popleft()
        for w in adj[v]:
            if w not in dist:
                dist[w] = dist[v] + 1
                q.append(w)
    return dist


d_bm25 = bfs(P('okapi-bm25'), adj)
dd = Counter(d_bm25.values())
show('bm25_reach', len(d_bm25))
show('bm25_ecc', max(d_bm25.values()))
for k in range(1, max(d_bm25.values()) + 1):
    show(f'bm25_dist_{k}', dd[k])
ecc = [max(bfs(P(s), adj).values()) for s in sorted(pages)]
show('diameter', max(ecc))
show('radius', min(ecc))

# ------------------------------------------------------------------ basic graph patterns
ROB = 'person:Robertson, S. E.'
q_rob = [('?p', 'cites', '?w'), ('?w', 'has_author', ROB)]
sol = g.match(q_rob)
show('rob_solutions', len(sol))
show('rob_pages', len({m['?p'] for m in sol}))
show('rob_works', len({m['?w'] for m in sol}))
rob_works = Counter(m['?w'] for m in sol)
top_n = max(rob_works.values())
top_works = sorted(w for w, c in rob_works.items() if c == top_n)   # ties broken by id, in order
assert top_works == ['work:robertson-1976-relevance-weighting-search-terms',
                     'work:robertson-1994-some-simple-effective-approximations-2-poisson'], top_works
show('rob_top_work_pages', top_n)
show('rob_top_tied', len(top_works))
assert len(g.match(list(reversed(q_rob)))) == len(sol)


def join_cost(pattern):
    """Intermediate solutions after each triple pattern, joined in the given order."""
    sizes, part = [], []
    for tp in pattern:
        part.append(tp)
        sizes.append(len(g.match(part)))
    return sizes


show('rob_order1', join_cost(q_rob)[0])          # cites first: every cites triple
show('rob_order2', join_cost(list(reversed(q_rob)))[0])   # author first
q_recip = [('?a', 'links_to', '?b'), ('?b', 'links_to', '?a')]
assert len(g.match(q_recip)) == recip
q_tri = [('?a', 'links_to', '?b'), ('?b', 'links_to', '?c'), ('?c', 'links_to', '?a')]
tri = g.match(q_tri)
show('triangle_solutions', len(tri))
assert len(g.match(q_tri, injective=True)) == len(tri)
show('triangles', len(tri) // 3)
show('tri_intermediate', join_cost(q_tri)[1])
# a pattern with a variable relation
q_any = [(P('okapi-bm25'), '?r', '?x')]
show('bm25_out_triples', len(g.match(q_any)))
show('bm25_out_rels', len({m['?r'] for m in g.match(q_any)}))

# Equivalence by homomorphism: the redundant query and its core give the same answers.
q_long = [('?p', 'cites', '?w'), ('?w', 'has_author', '?a'), ('?p', 'cites', '?w2'), ('?w2', 'has_author', '?a')]
q_core = [('?p', 'cites', '?w'), ('?w', 'has_author', '?a')]
proj = lambda sols: sorted({(m['?p'], m['?a']) for m in sols})  # noqa: E731
long_sols = g.match(q_long)
core_sols = g.match(q_core)
assert proj(long_sols) == proj(core_sols)
show('core_answers', len(proj(core_sols)))
show('core_solutions', len(core_sols))
show('long_solutions', len(long_sols))

# Monotonicity: adding triples never removes a solution (checked on a sample: drop 5% of triples).
rng = random.Random(7)
kept = [t for t in g.triples if rng.random() >= 0.05]
small = sitegraph.SiteGraph({'commit': g.commit, 'entities': g.entities, 'triples': kept, 'mentions': [], 'dangling': []})
small_sols = small.match(q_rob)
assert all(m in sol for m in small_sols)
show('mono_small', len(small_sols))

# ------------------------------------------------------------------ regular path queries


def rpq(graph, src, nfa, start, finals):
    """Pairs reachable from src by a path whose label word the NFA accepts: BFS on the product of the
    graph and the automaton. nfa: {state: [(label, inverse?, next state)]}. Returns {node: distance}."""
    seen = {(src, start): 0}
    q = deque([(src, start)])
    while q:
        v, s = q.popleft()
        for lab, inv, s2 in nfa.get(s, []):
            for w in (graph.inn(v, lab) if inv else graph.out(v, lab)):
                if (w, s2) not in seen:
                    seen[(w, s2)] = seen[(v, s)] + 1
                    q.append((w, s2))
    out = {}
    for (v, s), dist in seen.items():
        if s in finals:
            out[v] = min(out.get(v, dist), dist)
    return out, len(seen)


# in_topic+ : the chain of topic parents
NFA_TOPIC = {0: [('in_topic', False, 1)], 1: [('in_topic', False, 1)]}
depth = Counter()
roots = Counter()
for s in pages:
    anc, _ = rpq(g, P(s), NFA_TOPIC, 0, {1})
    depth[max(anc.values()) if anc else 0] += 1
    top = max(anc, key=anc.get) if anc else P(s)
    roots[top] += 1
for k in sorted(depth):
    show(f'topic_depth_{k}', depth[k])
show('roots_count', len(roots))
show('root_anthropic', roots[P('anthropic-research')])
show('root_statistics', roots[P('statistics')])
show('root_ir', roots[P('information-retrieval')])
# links_to . cites : works cited by the pages that okapi-bm25 links to
NFA_LC = {0: [('links_to', False, 1)], 1: [('cites', False, 2)]}
lc, states = rpq(g, P('okapi-bm25'), NFA_LC, 0, {2})
show('bm25_lc_works', len(lc))
show('bm25_lc_states', states)
# cites . has_author . has_author^- . cites^- : pages sharing an author with okapi-bm25's citations
NFA_CO = {0: [('cites', False, 1)], 1: [('has_author', False, 2)], 2: [('has_author', True, 3)], 3: [('cites', True, 4)]}
co, _ = rpq(g, P('okapi-bm25'), NFA_CO, 0, {4})
co.pop(P('okapi-bm25'), None)
show('bm25_coauthor_pages', len(co))
# (links_to)* reaches everything (one strongly connected component)
NFA_STAR = {0: [('links_to', False, 0)]}
star, _ = rpq(g, P('okapi-bm25'), NFA_STAR, 0, {0})
assert len(star) == kinds['page']

# ------------------------------------------------------------------ completeness
show('pages_with_summary', sum(1 for p in pages.values() if p['summary'].strip()))
show('pages_with_tags', sum(1 for p in pages.values() if p['tags']))
works = [e for e in g.entities if e.startswith('work:')]
show('works_no_author', sum(1 for w in works if not g.out(w, 'has_author')))
show('works_no_year', sum(1 for w in works if not g.entities[w].get('year')))
show('works_with_doi', sum(1 for w in works if g.entities[w].get('doi')))
show('works_with_arxiv', sum(1 for w in works if g.entities[w].get('arxiv')))
show('works_cited_once', sum(1 for w in works if len(g.inn(w, 'cites')) == 1))
notes = [s for s in pages if pages[s]['source']]
show('notes', len(notes))
show('notes_matched', sum(1 for s in notes if g.out(P(s), 'notes_on')))
show('pages_citing', len({h for h, _ in g.pairs('cites')}))
tags = [e for e in g.entities if e.startswith('tag:')]
show('tags_once', sum(1 for t in tags if len(g.inn(t, 'tagged')) == 1))

# Unlinked title mentions.
TOK = re.compile(r'[a-z0-9]+')


def prose(body):
    """The body as a reader sees its running text: code and math blanked, link text blanked, References cut."""
    b = sitegraph.mask_protected(body)
    b = re.sub(r'\[\[[^\]]*\]\]', lambda m: ' ' * len(m.group(0)), b)
    m = re.search(r'^#+\s*References\s*$', b, re.M)
    return b[:m.start()] if m else b


titles = defaultdict(list)
for s, p in pages.items():
    toks = tuple(TOK.findall(p['title'].lower()))
    if len(toks) >= 2:
        titles[toks].append(s)
lens = sorted({len(t) for t in titles})
found = {}
for s, p in sorted(pages.items()):
    toks = [(m.group(0), m.start()) for m in TOK.finditer(prose(p['body']).lower())]
    words = [w for w, _ in toks]
    for n in lens:
        for i in range(len(words) - n + 1):
            for t in titles.get(tuple(words[i:i + n]), []):
                if t != s and (s, t) not in found:
                    found[(s, t)] = toks[i][1]
show('title_count', sum(len(v) for v in titles.values()))
show('titles_one_word', kinds['page'] - R['title_count'])
# The link text a reader sees is part of the text too. A link from s to t whose anchor (as rendered: the
# given text, or t's title for a bare [[t]]) contains t's title names t where it links to it; such a pair is
# a title mention that is linked. A title inside the anchor of a link to some other page names that other
# page's subject and is not counted (the prose pass above blanks every link's text for this reason).
anchor_pairs = set()
for mrec in g.mentions:
    s_, t_ = mrec['source'], mrec['target']
    tt = tuple(TOK.findall(pages[t_]['title'].lower()))
    if len(tt) < 2 or s_ == t_:
        continue
    masked = sitegraph.mask_protected(pages[s_]['body'])
    ref = re.search(r'^#+\s*References\s*$', masked, re.M)
    if ref and mrec['offset'] > ref.start():
        continue
    a_ = TOK.findall(mrec['anchor'].lower())
    if any(tuple(a_[i:i + len(tt)]) == tt for i in range(len(a_) - len(tt) + 1)):
        anchor_pairs.add((s_, t_))
assert all((P(s_), P(t_)) in Ls for s_, t_ in anchor_pairs)
population = set(found) | anchor_pairs
linked = sum(1 for (s_, t_) in population if (P(s_), P(t_)) in Ls)
unl = sorted(k for k in found if (P(k[0]), P(k[1])) not in Ls)
assert len(population) == linked + len(unl)
show('prose_pairs', len(found))
show('prose_linked', sum(1 for k in found if (P(k[0]), P(k[1])) in Ls))
show('anchor_pairs', len(anchor_pairs))
show('mentioned_pairs', len(population))
show('mentioned_linked', linked)
show('mentioned_unlinked', len(unl))
show('linked_share_raw', Fr(linked, len(population)))
show('bare_links', sum(1 for mrec in g.mentions if not mrec['explicit_anchor']))
random.seed(20261122)
sample = random.sample(unl, 40)
judged = {}
for line in (HERE / 'data' / 'link-sample.tsv').read_text(encoding='utf-8').splitlines()[1:]:
    src, tgt, verdict, _ = line.split('\t', 3)
    judged[(src, tgt)] = verdict
assert sorted(judged) == sorted(sample), 'the judged sample is not the seeded draw'
yes = sum(1 for k in sample if judged[k] == 'yes')
show('sample_n', len(sample))
show('sample_yes', yes)
show('sample_share', Fr(yes, len(sample)))


def wilson(x, n, z=1.959963984540054):
    p = x / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return c - h, c + h


lo, hi = wilson(yes, len(sample))
show('wilson_lo', lo)
show('wilson_hi', hi)
est = lambda p: linked / (linked + p * len(unl))  # noqa: E731
show('completeness_est', est(yes / len(sample)))
show('completeness_pct', 100 * est(yes / len(sample)))
show('completeness_hi', est(lo))
show('completeness_lo', est(hi))
show('missing_links_est', Fr(yes, len(sample)) * len(unl))
# Problem 4: the estimate at pi = 30/40, and its value at pi = 1 (the raw linked share).
show('p4_c', Fr(linked) / (linked + Fr(30, 40) * len(unl)))
show('p4_den', Fr(linked) + Fr(30, 40) * len(unl))
assert R['p4_den'] == Fr(774325, 100) and (not TEXT or '7{,}743.25' in TEXT)
show('p4_c1', Fr(linked, linked + len(unl)))

# ------------------------------------------------------------------ identity of author names
persons = [e[7:] for e in g.entities if e.startswith('person:')]
by_sur = defaultdict(list)
for name in persons:
    if ', ' in name:
        sur, ini = name.split(', ', 1)
        by_sur[sur].append(ini)
variant_pairs = 0
examples = []
for sur, inis in sorted(by_sur.items()):
    for a in inis:
        for b in inis:
            if a != b and b.startswith(a.rstrip('.')) and len(a) < len(b):
                variant_pairs += 1
                examples.append(f'{sur}, {a} / {sur}, {b}')
show('persons_comma', sum(len(v) for v in by_sur.values()))
show('surnames_multi', sum(1 for v in by_sur.values() if len(v) > 1))
show('variant_pairs', variant_pairs)
show('robertson_variants', ', '.join(sorted(f'Robertson, {i}' for i in by_sur['Robertson'])))

# ------------------------------------------------------------------ neighborhoods and verbalization
n1 = sorted(len(g.neighborhood(P(s), 1)) for s in pages)
show('n1_median', Fr(n1[len(n1) // 2 - 1] + n1[len(n1) // 2], 2))
show('n1_max', n1[-1])
show('bm25_n1', len(g.neighborhood(P('okapi-bm25'), 1)))
show('bm25_n2', len(g.neighborhood(P('okapi-bm25'), 2)))
show('bm25_n2_links', len(g.neighborhood(P('okapi-bm25'), 2, relations={'links_to'})))
ans = sorted({(m['?p'], 'cites', m['?w']) for m in sol} | {(m['?w'], 'has_author', ROB) for m in sol})
lines = sitegraph.verbalize(ans, g)
show('verbal_triples', len(ans))
show('verbal_words', sum(len(x.split()) for x in lines))
R['verbal_lines'] = lines

# ------------------------------------------------------------------ worked problems
# Problem 1: a five-triple graph, the pattern (?a links_to ?b)(?b links_to ?c), homomorphic vs injective.
G1 = [('A', 'l', 'B'), ('B', 'l', 'A'), ('B', 'l', 'C'), ('C', 'l', 'A'), ('A', 'l', 'C')]
mini = sitegraph.SiteGraph({'commit': '', 'entities': {}, 'triples': G1, 'mentions': [], 'dangling': []})
p1 = mini.match([('?a', 'l', '?b'), ('?b', 'l', '?c')])
show('p1_hom', len(p1))
show('p1_inj', len(mini.match([('?a', 'l', '?b'), ('?b', 'l', '?c')], injective=True)))
show('p1_tri', len(mini.match([('?a', 'l', '?b'), ('?b', 'l', '?c'), ('?c', 'l', '?a')])))
R['p1_list'] = [(m['?a'], m['?b'], m['?c']) for m in p1]
# Problem 3: (l l)* from A on the same graph, by the product construction.
EVEN = {0: [('l', False, 1)], 1: [('l', False, 0)]}
p3, p3_states = rpq(mini, 'A', EVEN, 0, {0})
assert p3 == {'A': 0, 'C': 2, 'B': 4}, p3
show('p3_states', p3_states)
# Problem 5 (no self-loops => every solution of the 3-cycle pattern is injective) is checked on the site
# graph above (triangle_solutions equals its injective count) and needs no number of its own.
assert all(h != t for h, t in L)

# ------------------------------------------------------------------ properties the page states for every page (fix round)
# Appended after the earlier values so that no earlier output line changes.
assert R['scc_count'] == 1 and R['zero_out'] == 0 and R['zero_in'] == 0
assert R['in_topic_parent_not_topic'] == 0
assert R['pages_with_summary'] == R['pages_with_tags'] == kinds['page'] == 850
# The overview page of the Anthropic research collection links to exactly the pages whose parent it is.
ar_children = {h for h, t in g.pairs('in_topic') if t == P('anthropic-research')}
chk('anthropic_children', len(ar_children))
assert set(g.out(P('anthropic-research'), 'links_to')) == ar_children and len(ar_children) == R['max_out'] == 324
# The 48 roots: 41 pages with the second grouping field (in_course), 5 collection pages, 2 articles.
roots_set = {P(s) for s in pages if not g.out(P(s), 'in_topic')}
course_heads = {h for h, _ in g.pairs('in_course')}
assert course_heads <= roots_set and all(g.out(h, 'type') == ['class:Topic'] for h in course_heads)
other_roots = sorted(r[5:] for r in roots_set - course_heads)
assert other_roots == ['anthropic-research', 'data-science', 'how-the-content-analysis-tools-work',
                       'how-this-search-works', 'information-retrieval', 'language-models-from-scratch',
                       'statistics'], other_roots
chk('roots_split', f'{len(course_heads)} + 5 + 2')
assert len(course_heads) == 41 and len(roots_set) == R['no_topic_pages'] == 48
assert sum(1 for s in other_roots if g.out(P(s), 'type') == ['class:Topic']) == 5
# The 145 pages at depth 2 are all articles (article, its overview page, a collection).
depth2 = []
for s in pages:
    anc, _ = rpq(g, P(s), NFA_TOPIC, 0, {1})
    if anc and max(anc.values()) == 2:
        depth2.append(P(s))
assert len(depth2) == R['topic_depth_2'] == 145
assert all(g.out(x, 'type') == ['class:Article'] for x in depth2)
chk('depth2_articles', sum(1 for x in depth2 if g.out(x, 'type') == ['class:Article']))
# BM25's two-step neighborhood holds the type triples of all 459 articles (through the class node Article).
n1_bm25 = g.neighborhood(P('okapi-bm25'), 1)
n2_bm25 = g.neighborhood(P('okapi-bm25'), 2)
assert (P('okapi-bm25'), 'type', 'class:Article') in n1_bm25
n2_article_types = sum(1 for h, r, t in n2_bm25 if r == 'type' and t == 'class:Article')
chk('bm25_n2_article_types', n2_article_types)
assert n2_article_types == R['class_Article'] == 459
# The Robertson spelling: the 2009 monograph cited by okapi-bm25 is filed under "Robertson, S.", not "Robertson, S. E.".
mono = 'work:robertson-2009-probabilistic-relevance-framework-bm25-beyond'
assert mono in g.out(P('okapi-bm25'), 'cites')
assert 'person:Robertson, S.' in g.out(mono, 'has_author') and ROB not in g.out(mono, 'has_author')
assert all(m['?w'] != mono for m in sol)
chk('rob_s_works', len(g.inn('person:Robertson, S.', 'has_author')))


if __name__ == '__main__':
    for k, v in R.items():
        if k == 'verbal_lines':
            for x in v:
                print('   ', x)
            continue
        print(f'{k:28} {v if not isinstance(v, Fr) else f"{v} = {float(v):.6f}"}')
    assert not wrong, wrong
    if TEXT:
        assert not missing, missing
        print('page check: every shown value appears on the page')
