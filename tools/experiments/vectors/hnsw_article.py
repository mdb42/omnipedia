"""Numbers, traces, demo data and tables for the library article `hnsw`
(app/content/library/hnsw.md). The module the article describes is hnsw.py; this is the article's script.

Parts
  1. Levels. P(level >= j) = M^(-j) for mL = 1/ln M, the expected level 1/(M - 1), the expected layer
     sizes and the link slots per element, in exact fractions; checked against 1,000,000 draws.
  2. The twelve-point example of the article (points and levels are the draws of default_rng(53),
     found by scanning seeds 0 to 399 for a set in which the last insertion prunes links and a query
     exists that a search with ef = 1 gets wrong and ef = 3 gets right). The graph is built by the
     literal transcription of the paper's listings (hnsw_check.Literal) and by hnsw.py, which must
     agree; the insertion of the twelfth point and three searches are traced step by step.
  3. The interactive demo's data (48 points in the plane, two graphs) and its test cases: written into
     app/static/wiki/demos/hnsw-search.js and data/hnsw-demo-tests.json. `node hnsw_demo_test.js`
     then checks the JavaScript search against these answers.
  4. Tables from the seeded runs of hnsw_runs.py (data/hnsw-runs-*.json): 30 seeds (0 to 29), median
     and interquartile range, computed in exact fractions from the stored integer counts and rounded
     half-up. Seed 0 of the base configuration is rebuilt here and must reproduce its stored counts.
  5. The worked problems.

Every number typed in the article is recomputed here; each printed table row and each value passed to
shown() is asserted to appear in the article's Markdown.

Run (after the seeded runs exist):  python tools/experiments/vectors/hnsw_article.py
Either Python; NumPy only. A few minutes (most of it the rebuild of one base index; --no-rebuild uses
the cached seed-0 graph and skips that check).
"""
import json
import math
import os
import re
import sys
from fractions import Fraction as Fr
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vecdata  # noqa: E402  (before numpy)

import numpy as np  # noqa: E402

import hnsw  # noqa: E402
import hnsw_check  # noqa: E402
import hnsw_runs  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAGE = ROOT / 'app' / 'content' / 'library' / 'hnsw.md'
DEMO_JS = ROOT / 'app' / 'static' / 'wiki' / 'demos' / 'hnsw-search.js'
DATA = HERE / 'data'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else None
missing = []


def shown(*strings):
    """Each string must appear in the article."""
    for s in strings:
        if page is not None and s not in page:
            missing.append(s)


def half_up(value, places):
    value = Fr(value)
    sign = '-' if value < 0 else ''
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{sign}{whole:,}' + (f'.{part:0{places}d}' if places else '')


def quartiles(values):
    """(Q1, median, Q3) as exact fractions, by the linear interpolation of numpy.percentile."""
    c = sorted(Fr(v) for v in values)

    def at(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (c[hi] - c[lo]) * (pos - lo)
    return at(Fr(1, 4)), at(Fr(1, 2)), at(Fr(3, 4))


def miqr(values, places, scale=1):
    """'median (Q1 to Q3)' of the values divided by scale."""
    q1, med, q3 = quartiles([Fr(v) / scale for v in values])
    return f'{half_up(med, places)} ({half_up(q1, places)} to {half_up(q3, places)})'


def med(values, places, scale=1):
    return half_up(quartiles([Fr(v) / scale for v in values])[1], places)


def table(header, rows):
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    for r in rows:
        line = '| ' + ' | '.join(str(c) for c in r) + ' |'
        lines.append(line)
        shown(line)
    print('\n'.join(lines) + '\n')


# ==== 1. Levels =====================================================================================
print('== 1. Levels ==')
M = 16
# level = floor(-ln(u) mL), mL = 1/ln M:  P(level >= j) = P(u <= e^(-j/mL)) = M^(-j)
p_ge = [Fr(1, M ** j) for j in range(6)]
assert p_ge[1] == Fr(1, 16) and p_ge[2] == Fr(1, 256)
expected_level = Fr(1, M - 1)                        # sum over j >= 1 of M^(-j)
assert sum(Fr(1, M ** j) for j in range(1, 60)) - expected_level < Fr(1, 10 ** 60)
rng = np.random.default_rng(0)
draws = np.floor(-np.log(1.0 - rng.random(1_000_000)) / math.log(M)).astype(int)
assert abs(draws.mean() - float(expected_level)) < 0.001
assert abs((draws >= 1).mean() - 1 / 16) < 0.001 and abs((draws >= 2).mean() - 1 / 256) < 0.0003
print(f'P(level >= 1) = 1/16 = {float(p_ge[1])}, P(level >= 2) = 1/256 = {float(p_ge[2]):.6f}; '
      f'expected level 1/15 = {float(expected_level):.4f}; 1,000,000 draws: mean {draws.mean():.4f}, '
      f'share at level >= 1 {(draws >= 1).mean():.4f}')
shown('0.0625', '1/256', '16/15')
N5 = 5000
sizes = [half_up(N5 * p, 1) for p in p_ge[:4]]
print('expected layer sizes at N = 5,000:', sizes)               # 5000, 312.5, 19.5, 1.2
shown('312.5', '19.5', '1.2')
# layers: the expected number of elements at level >= j falls below 1 when j > log_M N
print(f'log_16 5,000 = {math.log(N5, 16):.2f}, log_16 399,000 = {math.log(399000, 16):.2f}, '
      f'log_16 10^9 = {math.log(1e9, 16):.2f}')
shown(f'{math.log(N5, 16):.2f}', f'{math.log(399000, 16):.2f}', f'{math.log(1e9, 16):.2f}')
slots = 2 * M + Fr(M, M - 1)                      # M_max0 + M_max E[level]
paper_slots = 2 * M + M / math.log(M)             # the paper's (M_max0 + mL M_max), without the floor
print(f'link slots per element: {half_up(slots, 2)} exactly ({half_up(4 * slots, 1)} bytes); '
      f'the paper\'s expression M_max0 + mL M_max = {paper_slots:.2f} ({4 * paper_slots:.1f} bytes)')
shown(half_up(slots, 2), half_up(4 * slots, 1), f'{paper_slots:.2f}', f'{4 * paper_slots:.1f}')
# the paper's range: M from 6 to 48 gives "about 60-450 bytes per object"
for m_ in (6, 48):
    print(f'  M = {m_}: paper expression {4 * (2 * m_ + m_ / math.log(m_)):.0f} bytes')
shown(f'{4 * (2 * 6 + 6 / math.log(6)):.0f}', f'{4 * (2 * 48 + 48 / math.log(48)):.0f}')

# ==== 2. The twelve-point example ===================================================================
print('\n== 2. The twelve-point example ==')
EX_M, EX_EFC = 3, 4
EX_ML = 1 / math.log(EX_M)
PTS = [[15, 0], [14, 15], [17, 6], [10, 19], [7, 2], [2, 13], [15, 17], [4, 14], [15, 20], [16, 16], [13, 6], [20, 6]]
LEVELS = [0, 0, 0, 1, 2, 1, 0, 1, 0, 0, 0, 1]
_r = np.random.default_rng(53)
assert _r.integers(0, 21, size=(12, 2)).tolist() == PTS
assert [int(math.floor(-math.log(1.0 - u) * EX_ML)) for u in _r.random(12)] == LEVELS
QUERY = (9, 10)


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


lit = hnsw_check.Literal(EX_M, EX_EFC, EX_M, 2 * EX_M, EX_ML, True, False, False)
for p, l in zip(PTS[:11], LEVELS[:11]):
    lit.insert(p, l)
before = [{a: sorted(s) for a, s in layer.items()} for layer in lit.nb]
assert lit.ep == 4 and lit.L == 2
lit.log = []
lit.insert(PTS[11], LEVELS[11])
insert_log, lit.log = lit.log, None
after = [{a: sorted(s) for a, s in layer.items()} for layer in lit.nb]
fast = hnsw.build(np.array(PTS), levels=LEVELS, M=EX_M, ef_construction=EX_EFC)
for lc in range(3):
    assert {a: v.tolist() for a, v in fast.nbrs[lc].items()} == after[lc]

table(['Element', 'Point', 'Level'], [[i, f'({p[0]}, {p[1]})', l] for i, (p, l) in enumerate(zip(PTS, LEVELS))])


def links(layer):
    return '; '.join(f'{a}: {", ".join(str(b) for b in nb) if nb else "none"}' for a, nb in sorted(layer.items()))


for lc in (2, 1, 0):
    print(f'before inserting 11, layer {lc}: {links(before[lc])}')
    print(f'after  inserting 11, layer {lc}: {links(after[lc])}')
shown(links(before[1]), links(after[1]), links(before[0]), links(after[0]))

# the insertion of element 11, as the article tells it
q11 = PTS[11]
dist11 = {e: d2(q11, PTS[e]) for e in range(11)}
print('squared distances from element 11:', dict(sorted(dist11.items(), key=lambda t: t[1])))
# layer 1: the search returns all four elements of the layer; the heuristic keeps 4 and 3
assert sorted(insert_log[4][5]) == [3, 4, 5, 7]
order1 = sorted([3, 4, 5, 7], key=lambda e: (dist11[e], e))
assert order1 == [4, 3, 7, 5] and [dist11[e] for e in order1] == [185, 269, 320, 373]
assert d2(PTS[3], PTS[4]) == 298 and d2(PTS[7], PTS[4]) == 153 and d2(PTS[5], PTS[4]) == 146
assert d2(PTS[7], PTS[3]) == 61 and d2(PTS[5], PTS[3]) == 100
assert after[1][11] == [3, 4]
shown('185', '269', '320', '373', '298', '153', '146')
# shrinking element 3 on layer 1 (four links, M_max = 3): candidates 7, 5, 11, 4 by distance from 3
d3 = {e: d2(PTS[3], PTS[e]) for e in (4, 5, 7, 11)}
assert sorted(d3, key=lambda e: d3[e]) == [7, 5, 11, 4] and [d3[e] for e in (7, 5, 11, 4)] == [61, 100, 269, 298]
assert d2(PTS[5], PTS[7]) == 5 and d2(PTS[11], PTS[7]) == 320 and d2(PTS[4], PTS[7]) == 153
assert after[1][3] == [7, 11] and 3 in after[1][4] and 3 in after[1][5]      # 4 and 5 still point to 3
shown('61', '100')
# layer 0: W = {2, 10, 0, 1}; the heuristic keeps only element 2
w0 = [e for e in insert_log[-2][5]]
assert sorted(w0) == [0, 1, 2, 10] and [dist11[e] for e in (2, 10, 0, 1)] == [9, 49, 61, 117]
assert d2(PTS[10], PTS[2]) == 16 and d2(PTS[0], PTS[2]) == 40 and d2(PTS[1], PTS[2]) == 90
assert after[0][11] == [2] and after[0][2] == [0, 1, 10, 11]
shown('117', '16', '40', '90')
table(['Step', 'Layer', 'Element evaluated', 'Its links', 'Added to W', 'W afterwards (nearest first)'],
      [[i + 1, x[1], x[2], ', '.join(map(str, x[3])) or 'none', ', '.join(map(str, x[4])) or 'nothing',
        ', '.join(map(str, x[5]))] for i, x in enumerate(insert_log) if x[0] == 'expand'])
assert insert_log[-1] == ('stop', 0, 3, 1) and dist11[3] == 269 and dist11[1] == 117

# three searches for the query (9, 10)
dq = sorted((d2(QUERY, p), e) for e, p in enumerate(PTS))
print('squared distances from the query (9, 10):', dq)
assert dq[:5] == [(32, 10), (41, 7), (50, 1), (58, 5), (68, 4)]
shown('32', '41', '58', '68')
for ef, want in ((1, 7), (2, 7), (3, 10)):
    lit.log = []
    got = lit.knn(QUERY, 1, ef)
    log, lit.log = lit.log, None
    assert got == [want]
    res = fast.search(np.array([QUERY]), 1, ef=ef)
    assert res.tolist() == [[want]]
    print(f'ef = {ef}: answer {got[0]}; distance computations {int(fast.dist_comps[0])}; evaluated {int(fast.hops[0])}')
    rows = []
    for i, x in enumerate(log):
        if x[0] == 'expand':
            rows.append([i + 1, x[1], x[2], ', '.join(map(str, x[3])) or 'none', ', '.join(map(str, x[4])) or 'nothing',
                         ', '.join(f'{e} ({d2(QUERY, PTS[e])})' for e in x[5])])
        else:
            rows.append([i + 1, x[1], f'{x[2]} ({d2(QUERY, PTS[x[2]])})', 'not read', 'stop',
                         f'furthest of W is {x[3]} ({d2(QUERY, PTS[x[3]])})'])
    if ef in (1, 3):
        table(['Step', 'Layer', 'Element', 'Its links', 'Added to W', 'W afterwards (squared distance)'], rows)
    if ef == 1:
        shown(f'{int(fast.dist_comps[0])} distance computations')
    if ef == 3:
        shown(f'{int(fast.dist_comps[0])} distance computations')

# routes from element 7 to element 10 in layer 0 (review finding: there are two, not one)
def simple_paths(layer, a, b, max_len):
    out, stack = [], [[a]]
    while stack:
        path = stack.pop()
        if path[-1] == b:
            out.append(path)
        elif len(path) <= max_len:
            stack.extend(path + [n] for n in layer[path[-1]] if n not in path)
    return sorted(out)


routes = simple_paths(after[0], 7, 10, 3)
print('layer 0, routes of at most three links from 7 to 10:', routes)
assert routes == [[7, 3, 1, 10], [7, 5, 4, 10]]                # no shorter route, and exactly these two
assert after[0][7] == [3, 5] and d2(QUERY, PTS[3]) == 82 and d2(QUERY, PTS[5]) == 58 > d2(QUERY, PTS[7]) == 41
assert d2(QUERY, PTS[4]) == 68 > 58 and d2(QUERY, PTS[1]) == 50      # with ef = 2: 4 rejected, 3 stops the search
shown('7, 3, 1, 10', '7, 5, 4, 10')

EXAMPLE = {'points': PTS, 'levels': LEVELS, 'query': list(QUERY), 'ep': 4,
           'layers': [{str(a): nb for a, nb in layer.items()} for layer in after],
           'path_ef1': [4, 5, 7], 'path_ef3': [4, 5, 7, 5, 4, 10]}
DATA.mkdir(exist_ok=True)
(DATA / 'hnsw-example.json').write_text(json.dumps(EXAMPLE, indent=1, sort_keys=True) + '\n', encoding='utf-8',
                                        newline='\n')

# ==== 3. Demo data and tests ========================================================================
print('== 3. Demo ==')
DM, DEFC = 3, 10
rng = np.random.default_rng(2026)
pts = []
while len(pts) < 48:
    p = rng.integers(4, 97, size=2).tolist()
    if all(d2(p, o) >= 81 for o in pts):
        pts.append(p)
levels = [int(math.floor(-math.log(1.0 - u) / math.log(DM))) for u in rng.random(48)]
graphs = {}
indexes = {}
for name, heur in (('heuristic', True), ('simple', False)):
    ix = hnsw.build(np.array(pts), levels=levels, M=DM, ef_construction=DEFC, heuristic=heur)
    indexes[name] = ix
    graphs[name] = {'ep': ix.ep, 'layers': [{str(a): v.tolist() for a, v in sorted(layer.items())} for layer in ix.nbrs]}
# an example query: the first grid point (scanning the middle of the plot outward) that the heuristic
# graph answers wrongly with ef = 1 and rightly with ef = 3
grid = sorted(((x, y) for x in range(10, 91) for y in range(10, 91)), key=lambda t: (abs(t[0] - 50) + abs(t[1] - 50), t))
arr = np.array(pts, dtype=np.float64)
example_q = None
for g in grid:
    dd = ((arr - np.array(g)) ** 2).sum(axis=1)
    o = np.lexsort((np.arange(48), dd))
    if dd[o[0]] == dd[o[1]] or dd[o[0]] == 0:
        continue
    a1 = indexes['heuristic'].search(np.array([g]), 1, ef=1)[0, 0]
    a3 = indexes['heuristic'].search(np.array([g]), 1, ef=3)[0, 0]
    if a1 != o[0] and a3 == o[0]:
        example_q = list(g)
        break
assert example_q is not None
demo = {'points': pts, 'levels': levels, 'graphs': graphs, 'query': example_q}
js = DEMO_JS.read_text(encoding='utf-8')
block = '/* DATA-BEGIN (generated by hnsw_article.py; do not edit by hand) */\n  var DATA = ' + \
    json.dumps(demo, separators=(',', ':'), sort_keys=True) + ';\n  /* DATA-END */'
new_js = re.sub(r'/\* DATA-BEGIN.*?/\* DATA-END \*/', lambda m: block, js, flags=re.S)
if new_js != js:
    DEMO_JS.write_text(new_js, encoding='utf-8', newline='\n')
    print('updated the data embedded in hnsw-search.js')
tq = np.random.default_rng(7).integers(0, 101, size=(400, 2))
tests = {'queries': tq.tolist(), 'k': 3, 'cases': {}}
wrong1 = {}
for name, ix in indexes.items():
    for ef in (1, 2, 3, 5, 8):
        ids = ix.search(tq, 3, ef=ef)
        tests['cases'][f'{name}|{ef}'] = {'ids': ids.tolist(), 'dist': ix.dist_comps.tolist(), 'hops': ix.hops.tolist()}
    dd = ((arr[None, :, :] - tq[:, None, :].astype(np.float64)) ** 2).sum(axis=2)
    nearest = dd.min(axis=1)                    # a returned point at the nearest distance is a hit (ties exist)
    wrong1[name] = {ef: int((dd[np.arange(len(tq)), ix.search(tq, 1, ef=ef)[:, 0]] > nearest).sum())
                    for ef in (1, 3, 8)}
tests['missed_ef1'] = wrong1['heuristic'][1] + wrong1['simple'][1]
(DATA / 'hnsw-demo-tests.json').write_text(json.dumps(tests, separators=(',', ':'), sort_keys=True) + '\n',
                                           encoding='utf-8', newline='\n')
print(f'demo: 48 points, levels {sorted(levels, reverse=True)[:8]}..., example query {example_q}; of 400 random '
      f'queries the nearest neighbor is missed by: {wrong1}')
assert wrong1 == {'heuristic': {1: 19, 3: 1, 8: 0}, 'simple': {1: 23, 3: 0, 8: 0}}
shown('misses it 19 times', '23 times', 'misses once and never')
print('run: node tools/experiments/vectors/hnsw_demo_test.js')

# ==== 3b. The running example on GloVe, and the propositions checked ================================
print('\n== 3b. Running example: the seed-0 index on the 5,000 most frequent base words ==')
ds = vecdata.dataset(n_base=5000)
gpath = hnsw_runs.graph_path('base', 0)
REBUILD = '--no-rebuild' not in sys.argv
if REBUILD or not os.path.exists(gpath):
    base0_rec = hnsw_runs.measure('base', 0)          # builds seed 0 and saves the graph
else:
    base0_rec = None
g0 = hnsw.load(gpath, ds.base)
WORDS = ds.base_words
assert WORDS[g0.ep] == 'his' and g0.L == 2
shown('*his*')


def greedy_walk(q, start, lc):
    """The elements at which SEARCH-LAYER with ef = 1 improves, with squared distances."""
    cur, d = start, float(g0._dist(q, np.array([start]))[0])
    steps = [(WORDS[cur], d)]
    while True:
        nb = g0.nbrs[lc][cur]
        dd = g0._dist(q, nb)
        j = int(np.lexsort((nb, dd))[0])
        if dd[j] < d:
            cur, d = int(nb[j]), float(dd[j])
            steps.append((WORDS[cur], d))
        else:
            return cur, steps


for word, qi, want_path, want_ok in (('epidemic', 9, ['his', 'money', 'blood', 'levels', 'affected', 'depression', 'spread',
                                                        'outbreak'], True),
                                     ('explosives', 5, ['his', 'money', 'some'], False)):
    assert ds.query_words[qi] == word
    q = ds.queries[qi]
    truth = [WORDS[i] for i in ds.gt_ids[qi, :10]]
    cur, path = g0.ep, []
    for lc in (2, 1, 0):
        cur, steps = greedy_walk(q, cur, lc)
        path += [(lc,) + st for st in steps[(1 if path else 0):]]
    assert [w for _, w, _ in path] == want_path
    one = g0.search(ds.queries[qi:qi + 1], 1, ef=1)
    assert one[0, 0] == cur and (WORDS[cur] == truth[0]) == want_ok
    c1 = int(g0.dist_comps[0])
    ten = g0.search(ds.queries[qi:qi + 1], 10, ef=10)
    c10 = int(g0.dist_comps[0])
    assert [WORDS[i] for i in ten[0]] == truth
    print(f'{word}: true ten {truth}; squared distance to the nearest {float(ds.gt_dist[qi, 0]) ** 2:.3f}')
    print('  greedy path:', ', '.join(f'{w} ({d:.3f}, layer {lc})' for lc, w, d in path))
    print(f'  ef = 1: {c1} distance computations, answer {WORDS[cur]}; ef = 10: {c10} distance computations, all ten found')
    shown(*[f'{d:.3f}' for _, _, d in path], f'{float(ds.gt_dist[qi, 0]) ** 2:.3f}', f'{c1} distance computations',
          f'{c10} distance computations', ', '.join(truth))
    for w in want_path:
        shown(f'*{w}*')

# Proposition 2 (local optimality of the list) on 200 queries at three values of ef
for ef in (1, 10, 50):
    for qi in range(0, 1000, 5):
        q = ds.queries[qi]
        ep = [(float(g0._dist(q, np.array([g0.ep]))[0]), g0.ep)]
        for lc in range(g0.L, 0, -1):
            ep = [g0.search_layer(q, ep, 1, lc)[0]]
        W = g0.search_layer(q, ep, ef, 0)
        inW, far = {i for _, i in W}, W[-1][0]
        for _, w in W:
            nb = g0.nbrs[0][w]
            dd = g0._dist(q, nb)
            assert all(int(e) in inW or de >= far for e, de in zip(nb, dd))
print('Proposition 2 holds for 200 queries at ef = 1, 10, 50: every link of an element of W leads into W or to an '
      'element no closer than the furthest of W')

# Proposition 3: in the plane the heuristic keeps at most five neighbors
rng = np.random.default_rng(11)
most = 0
for _ in range(2000):
    cand = rng.uniform(-1, 1, size=(40, 2))
    order = np.argsort((cand ** 2).sum(axis=1))
    R = []
    for j in order:
        if all(((cand[j]) ** 2).sum() < ((cand[j] - cand[r]) ** 2).sum() for r in R):
            R.append(j)
    most = max(most, len(R))
    for a in range(len(R)):
        for b in range(a):
            cosang = cand[R[a]] @ cand[R[b]] / math.sqrt((cand[R[a]] ** 2).sum() * (cand[R[b]] ** 2).sum())
            assert cosang < 0.5                       # angle at the base greater than 60 degrees
assert most <= 5
print(f'Proposition 3: 2,000 random planar candidate sets of 40 points, M unbounded: at most {most} kept, '
      f'every pair of kept neighbors more than 60 degrees apart at the base')
shown('at most five')

# ==== 4. The seeded runs ============================================================================
print('\n== 4. Seeded runs ==')
RUNS = {}
for name in hnsw_runs.CONFIGS:
    if os.path.exists(hnsw_runs.result_path(name)):
        RUNS[name] = hnsw_runs.load(name)['seeds']
print('configurations present:', {k: len(v) for k, v in RUNS.items()})


def col(name, *keys):
    out = []
    for seed in sorted(RUNS[name], key=int):
        v = RUNS[name][seed]
        for k in keys:
            v = v[str(k)] if isinstance(v, dict) else v[k]
        out.append(v)
    return out


def full(name, n=30):
    return name in RUNS and len(RUNS[name]) == n


NQ = 1000
LABEL = {'base': '$M = 16$, `efConstruction` 100', 'm4': '$M = 4$', 'm8': '$M = 8$', 'm32': '$M = 32$',
         'efc25': '`efConstruction` 25', 'efc50': '`efConstruction` 50', 'simple': 'the $M$ nearest (Algorithm 3)',
         'flat': 'one layer ($m_L = 0$)', 'shuffled': 'shuffled insertion order'}

# efSearch on the base configuration
if full('base'):
    table(['`efSearch`', 'Recall@10', 'Distance computations per query', 'Share of the 5,000', 'Elements evaluated',
           'Nearest neighbor found'],
          [[ef, miqr(col('base', 'searches', ef, 'hits'), 3, NQ * 10),
            miqr(col('base', 'searches', ef, 'dist_comps'), 0, NQ),
            half_up(quartiles(col('base', 'searches', ef, 'dist_comps'))[1] / NQ / 5000 * 100, 1) + '%',
            med(col('base', 'searches', ef, 'hops'), 0, NQ),
            med(col('base', 'searches', ef, 'top1'), 1, NQ / 100) + '%'] for ef in hnsw_runs.EFS])
    d10 = quartiles(col('base', 'searches', 10, 'dist_comps'))[1]
    d200 = quartiles(col('base', 'searches', 200, 'dist_comps'))[1]
    print(f'efSearch 10 to 200 (20 times the list): {half_up(d200 / d10, 1)} times the distance computations')
    shown(f'{half_up(d200 / d10, 1)} times the distance computations')
    # per-query spread at efSearch 50, seed 0
    h = RUNS['base']['0']['searches']['50']['hits_histogram']
    print('seed 0, efSearch 50: queries by number of true neighbors found (0..10):', h)
    print(f'  all ten: {h[10]}; five or fewer: {sum(h[:6])}; none: {h[0]}')
    shown(f'{h[10]} of the 1,000', f'{sum(h[:6])} queries')

# construction parameters
rows = []
for name in ('m4', 'm8', 'base', 'm32', 'efc25', 'efc50', 'simple', 'flat', 'shuffled'):
    if not full(name):
        continue
    rows.append([LABEL[name],
                 miqr(col(name, 'searches', 50, 'hits'), 3, NQ * 10),
                 miqr(col(name, 'searches', 50, 'dist_comps'), 0, NQ),
                 miqr(col(name, 'searches', 200, 'hits'), 3, NQ * 10),
                 miqr(col(name, 'searches', 200, 'dist_comps'), 0, NQ)])
if rows:
    table(['Index', 'Recall@10 at `efSearch` 50', 'Distance computations', 'Recall@10 at `efSearch` 200',
           'Distance computations'], rows)
rows = []
for name in ('m4', 'm8', 'base', 'm32', 'efc25', 'efc50', 'simple', 'flat', 'shuffled'):
    if not full(name):
        continue
    rows.append([LABEL[name],
                 med(col(name, 'links_layer0'), 1, 5000),
                 med(col(name, 'max_degree0'), 0),
                 med(col(name, 'top_layer'), 0),
                 med(col(name, 'build_dist_comps'), 0, 5000),
                 med(col(name, 'nbytes'), 0, 5000),
                 f"{min(col(name, 'unreachable'))} to {max(col(name, 'unreachable'))}"])
if rows:
    table(['Index', 'Links per element, layer 0', 'Largest list', 'Top layer', 'Build: distance computations per element',
           'Link slots, bytes per element', 'Unreachable elements'], rows)

# Comparisons at equal cost. The base index's recall at a given number of distance computations is read
# off its curve of medians by interpolation between the two neighboring efSearch points: linear in the
# cost (exact fractions) and linear in the logarithm of the cost (floats); the page shows both.
def curve(name):
    return [(quartiles([Fr(v, NQ) for v in col(name, 'searches', ef, 'dist_comps')])[1],
             quartiles([Fr(v, NQ * 10) for v in col(name, 'searches', ef, 'hits')])[1]) for ef in hnsw_runs.EFS]


def base_recall_at(cost):
    pts = curve('base')
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= cost <= x1:
            return y0 + (y1 - y0) * (cost - x0) / (x1 - x0)
    return None


def base_recall_at_log(cost):
    """The same with the interpolation linear in the logarithm of the cost (floats). The curve is concave in
    the cost, so the straight line lies below it and flatters the compared index; in log cost it is nearly
    straight, as in the figure."""
    pts = curve('base')
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= cost <= x1:
            t = (math.log(cost) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return float(y0) + float(y1 - y0) * t
    return None


def signed(v):
    """A difference to three decimals with its sign; a float is checked not to sit at a rounding boundary."""
    if not isinstance(v, Fr):
        assert abs(abs(v) * 1000 % 1 - 0.5) > 1e-6
        v = Fr(round(v * 1000), 1000)
    return ('+' if v >= 0 else '-') + half_up(abs(v), 3)


rows = []
if full('base'):
    for name in ('m4', 'm8', 'efc25', 'efc50', 'simple', 'flat', 'shuffled'):
        if not full(name):
            continue
        for ef, (cost, rec) in zip(hnsw_runs.EFS, curve(name)):
            ref = base_recall_at(cost)
            if ef in (50, 100) and ref is not None:
                if name == 'shuffled' and ef == 50:
                    shown(f'passes {half_up(ref, 3)} by the straight line')
                rows.append([LABEL[name], ef, half_up(cost, 0), half_up(rec, 3), signed(rec - ref),
                             signed(float(rec) - base_recall_at_log(cost))])
if full('base') and full('m4'):
    c4, r4 = curve('m4')[1]                           # M = 4 at efSearch 25, just below the base curve's first point
    c16, r16 = curve('base')[0]
    print(f'M = 4 at efSearch 25: {half_up(r4, 3)} at {half_up(c4, 0)} computations; base at efSearch 10: '
          f'{half_up(r16, 3)} at {half_up(c16, 0)}')
    shown(f'{half_up(r4, 3)} for {half_up(c4, 0)}', f'{half_up(r16, 3)} for {half_up(c16, 0)}')
if rows:
    print('at equal cost (base curve interpolated between its medians, linearly in the cost and in its logarithm):')
    table(['Index', 'Its `efSearch`', 'Distance computations', 'Its recall@10', 'Difference, straight line',
           'Difference, line in log cost'], rows)
    # conclusions the article draws must hold under both interpolations
    by = {(r[0], r[1]): (float(r[4]), float(r[5])) for r in rows}
    for name in ('efc25', 'simple'):
        assert all(max(by[(LABEL[name], ef)]) < -0.005 for ef in (50, 100))          # clearly below the base curve
    assert all(min(by[(LABEL['shuffled'], ef)]) > 0.01 for ef in (50, 100))          # clearly above
    assert all(min(by[(LABEL['m8'], ef)]) > 0.005 for ef in (50, 100))               # slightly above
    assert all(max(abs(x) for x in by[(LABEL[name], ef)]) <= 0.005 for name in ('efc50', 'flat') for ef in (50, 100))
    assert all(-0.012 < x < 0 for ef in (50, 100) for x in by[(LABEL['m4'], ef)])    # M = 4 a little below
    m4d = [-x for ef in (50, 100) for x in by[(LABEL['m4'], ef)]]
    shown(f'between {min(m4d):.3f} and {max(m4d):.3f} of recall, by the two columns')
    # M = 4: "a lower curve at every list length tried", and every index's runs stop at efSearch 200
    assert all(a[1] < b[1] for a, b in zip(curve('m4'), curve('base'))) and max(hnsw_runs.EFS) == 200
    shown(f"is {half_up(curve('m4')[-1][1], 3)} at {half_up(curve('m4')[-1][0], 0)} distance computations")
    # the base curve is concave in the cost (slopes fall), so the straight line lies below it
    bc = curve('base')
    slopes = [(y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(bc, bc[1:])]
    assert all(a > b for a, b in zip(slopes, slopes[1:]))
    gap = max(abs(Fr(r[4]) - Fr(r[5])) for r in rows)
    assert gap == Fr(9, 1000)
    shown('differ by up to 0.009')
    # M = 8 moved recall at efSearch 50 about as much as the shuffled order did
    assert by[(LABEL['m8'], 50)][0] == 0.016 and by[(LABEL['shuffled'], 50)][0] == 0.017
    assert by[(LABEL['m8'], 50)][1] == 0.011 and by[(LABEL['shuffled'], 50)][1] == 0.013

# links between clusters in the synthetic set (review finding 9): rebuilt once, cached in data/
CL_PATH = DATA / 'hnsw-cluster-links.json'
if not CL_PATH.exists():
    out = {}
    for name in ('clusters-simple', 'clusters-heuristic'):
        out[name] = {}
        for seed in range(30):
            ds_c, ix_c = hnsw_runs.build(name, seed)
            stats, _ = hnsw_runs.graph_stats(ix_c)
            assert stats['unreachable'] == RUNS[name][str(seed)]['unreachable']        # the same graph as the stored run
            cluster = ix_c.ids // 40                                                 # internal id -> cluster of its row
            inter = sum(int((cluster[v] != cluster[a]).sum()) for a, v in ix_c.nbrs[0].items())
            out[name][str(seed)] = {'inter_cluster_links_layer0': inter, 'links_layer0': stats['links_layer0']}
    CL_PATH.write_text(json.dumps(out, sort_keys=True, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
saved = [quartiles([Fr(f - h, NQ) for f, h in zip(col('flat', 'searches', ef, 'dist_comps'),
                                                   col('base', 'searches', ef, 'dist_comps'))])[1] for ef in hnsw_runs.EFS]
print('distance computations saved by the layers at efSearch 10, 25, 50, 100, 200 (median of the differences):',
      [half_up(v, 0) for v in saved])
s1000 = quartiles([Fr(f - h, NQ) for f, h in zip(col('flat1000', 'searches', 50, 'dist_comps'),
                                                   col('n1000', 'searches', 50, 'dist_comps'))])[1]
sbig = Fr(RUNS['bigflat']['0']['searches']['50']['dist_comps'] - RUNS['big']['0']['searches']['50']['dist_comps'], NQ)
print('saved at efSearch 50 for N = 1,000, 5,000, 50,000:', half_up(s1000, 0), half_up(saved[2], 0), half_up(sbig, 0))
shown(f'saved {half_up(saved[2], 0)} distance computations per query at `efSearch` 50',
      f'between {half_up(min(saved), 0)} and {half_up(max(saved), 0)}',
      f'is {half_up(s1000, 0)}, {half_up(saved[2], 0)} and {half_up(sbig, 0)} distance computations')
CLINKS = json.loads(CL_PATH.read_text(encoding='utf-8'))
for name in ('clusters-simple', 'clusters-heuristic'):
    v = [CLINKS[name][str(sd)]['inter_cluster_links_layer0'] for sd in range(30)]
    t = [CLINKS[name][str(sd)]['links_layer0'] for sd in range(30)]
    print(f'{name}: links between different clusters in layer 0: median {med(v, 1)}, {min(v)} to {max(v)}, of about '
          f'{med(t, 0)} links')
    shown(f'{min(v):,} to {max(v):,}')
cl_med = {name: quartiles([CLINKS[name][str(sd)]['inter_cluster_links_layer0'] for sd in range(30)])[1]
          for name in ('clusters-simple', 'clusters-heuristic')}
cl_tot = {name: quartiles([CLINKS[name][str(sd)]['links_layer0'] for sd in range(30)])[1]
          for name in ('clusters-simple', 'clusters-heuristic')}
assert cl_med['clusters-heuristic'] > 2 * cl_med['clusters-simple']             # "more than twice", at the median
assert cl_tot['clusters-simple'] / 2 < cl_tot['clusters-heuristic'] < cl_tot['clusters-simple'] * 0.6
shown(f"at the median {half_up(cl_med['clusters-heuristic'], 0)} against {half_up(cl_med['clusters-simple'], 0)}")

if full('base'):
    ls = [r['layer_sizes'] for r in RUNS['base'].values()]
    for j in (1, 2, 3):
        vals = [x[j] if len(x) > j else 0 for x in ls]
        print(f'layer {j} sizes over 30 seeds: median {med(vals, 1)}, min {min(vals)}, max {max(vals)}')
    shown(med([x[1] for x in ls], 1), med([x[2] if len(x) > 2 else 0 for x in ls], 1))
    top = col('base', 'top_layer')
    print('top layer over seeds:', sorted(set(top)), {t: top.count(t) for t in sorted(set(top))})
    shown(*[f'layer {t} in {top.count(t)}' for t in sorted(set(top))])

# scaling
rows = []
for n, hier, flat_ in ((1000, 'n1000', 'flat1000'), (5000, 'base', 'flat')):
    if full(hier) and full(flat_):
        rows.append([f'{n:,}', miqr(col(hier, 'searches', 50, 'hits'), 3, NQ * 10),
                     miqr(col(hier, 'searches', 50, 'dist_comps'), 0, NQ),
                     miqr(col(flat_, 'searches', 50, 'hits'), 3, NQ * 10),
                     miqr(col(flat_, 'searches', 50, 'dist_comps'), 0, NQ)])
if full('big', 1) and full('bigflat', 1):
    b, bf = RUNS['big']['0'], RUNS['bigflat']['0']
    rows.append(['50,000 (one build, seed 0)', half_up(Fr(b['searches']['50']['hits'], NQ * 10), 3),
                 half_up(Fr(b['searches']['50']['dist_comps'], NQ), 0),
                 half_up(Fr(bf['searches']['50']['hits'], NQ * 10), 3),
                 half_up(Fr(bf['searches']['50']['dist_comps'], NQ), 0)])
if rows:
    table(['$N$', 'Recall@10, layers', 'Distance computations, layers', 'Recall@10, one layer',
           'Distance computations, one layer'], rows)
if full('big', 1):
    b = RUNS['big']['0']
    table(['`efSearch`', 'Recall@10', 'Distance computations per query', 'Share of the 50,000'],
          [[ef, half_up(Fr(b['searches'][str(ef)]['hits'], NQ * 10), 3),
            half_up(Fr(b['searches'][str(ef)]['dist_comps'], NQ), 0),
            half_up(Fr(b['searches'][str(ef)]['dist_comps'], NQ * 50000) * 100, 1) + '%']
           for ef in hnsw_runs.EFS + (400,)])
    print('big: top layer', b['top_layer'], 'layer sizes', b['layer_sizes'], 'unreachable', b['unreachable'],
          'build distance computations per element', b['build_dist_comps'] // 50000)

# isolated clusters
rows = []
CL = {'clusters-simple': 'the $M$ nearest (Algorithm 3)', 'clusters-heuristic': 'heuristic (Algorithm 4)',
      'clusters-extend': 'heuristic with `extendCandidates`'}
for name in CL:
    if full(name):
        rows.append([CL[name], miqr(col(name, 'searches', 50, 'hits'), 3, 500 * 10),
                     miqr(col(name, 'searches', 200, 'hits'), 3, 500 * 10),
                     miqr(col(name, 'searches', 50, 'dist_comps'), 0, 500),
                     f"{min(col(name, 'unreachable'))} to {max(col(name, 'unreachable'))}",
                     med(col(name, 'links_layer0'), 1, 2000)])
if rows:
    table(['Neighbor selection', 'Recall@10 at `efSearch` 50', 'Recall@10 at `efSearch` 200', 'Distance computations at 50',
           'Unreachable elements', 'Links per element'], rows)

# data for the figures
summary = {}
for name in RUNS:
    if name.startswith('big') or not full(name):
        continue
    nq = 500 if name.startswith('clusters') else NQ
    summary[name] = {str(ef): {
        'recall': [float(x) for x in quartiles([Fr(v, nq * 10) for v in col(name, 'searches', ef, 'hits')])],
        'dist': [float(x) for x in quartiles([Fr(v, nq) for v in col(name, 'searches', ef, 'dist_comps')])]}
        for ef in hnsw_runs.EFS}
(DATA / 'hnsw-summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n', encoding='utf-8',
                                        newline='\n')

# seed 0 of the base configuration, rebuilt
if full('base') and base0_rec is not None:
    assert hnsw_runs.comparable(base0_rec) == hnsw_runs.comparable(RUNS['base']['0'])
    print('base, seed 0: rebuilt, reproduces the stored counts')

# ==== 5. Worked problems ============================================================================
print('\n== 5. Worked problems ==')
# Problem 1: levels for M = 4
M4 = 4
print(f'M = 4: mL = 1/ln 4 = {1 / math.log(4):.4f}; u = 0.03 gives level {math.floor(-math.log(0.03) / math.log(4))}; '
      f'P(level >= 3) = 1/64 = {1 / 64:.6f}; expected level 1/3; slots {half_up(8 + Fr(4, 3), 2)}')
shown(f'{1 / math.log(4):.4f}', f'{-math.log(0.03) / math.log(4):.3f}', '1/64', half_up(8 + Fr(4, 3), 2))
assert math.floor(-math.log(0.03) / math.log(4)) == 2
# Problem 2: the heuristic on four candidates of the example (element 6 as base, layer 0 candidates 1, 3, 8, 9)
base6 = PTS[6]
cand = sorted((d2(base6, PTS[e]), e) for e in (1, 3, 8, 9))
print('Problem 2: candidates of element 6 by squared distance:', cand)
R = []
for d, e in cand:
    ok = all(d < d2(PTS[e], PTS[r]) for r in R)
    print(f'  candidate {e}: distance to 6 is {d}; to the kept {[(r, d2(PTS[e], PTS[r])) for r in R]} -> {"keep" if ok else "discard"}')
    if ok:
        R.append(e)
lit2 = hnsw_check.Literal(EX_M, EX_EFC, EX_M, 2 * EX_M, EX_ML, True, False, False)
lit2.pts = [tuple(p) for p in PTS]
lit2._base_id = 6
assert lit2.select_heuristic(tuple(base6), {1, 3, 8, 9}, 3, 0) == set(R)
print('  kept:', R)
P2 = (cand, R)
# Problem 3: the search for (9, 10) with ef = 2
lit.log = []
assert lit.knn(QUERY, 1, 2) == [7]
log, lit.log = lit.log, None
rows = []
for i, x in enumerate(log):
    if x[1] != 0:
        continue
    if x[0] == 'expand':
        rows.append([x[2], ', '.join(map(str, x[3])), ', '.join(map(str, x[4])) or 'nothing',
                     ', '.join(f'{e} ({d2(QUERY, PTS[e])})' for e in x[5])])
    else:
        rows.append([f'{x[2]} ({d2(QUERY, PTS[x[2]])})', 'not read', 'stop', f'furthest of W is {x[3]} ({d2(QUERY, PTS[x[3]])})'])
print('Problem 3 (layer 0, ef = 2):')
table(['Element', 'Its links', 'Added to W', 'W afterwards (squared distance)'], rows)
# Problem 4: the list W = {10, 7, 1} returned with ef = 3 is locally optimal
W3 = [10, 7, 1]
outside = sorted({b for a in W3 for b in after[0][a]} - set(W3))
print('Problem 4: links of 10, 7, 1 leading outside W:', [(b, d2(QUERY, PTS[b])) for b in outside])
assert outside == [0, 2, 3, 4, 5, 6] and all(d2(QUERY, PTS[b]) >= 50 for b in outside)
shown('0 (136), 2 (80), 3 (82), 4 (68), 5 (58), 6 (85)')
ties = sorted((d2(QUERY, PTS[a]), a, b) for a in range(12) for b in range(a + 1, 12) if d2(QUERY, PTS[a]) == d2(QUERY, PTS[b]))
print('Problem 4: pairs of elements equally distant from the query (distance, a, b):', ties)
assert ties == [(85, 6, 9), (136, 0, 8)]                    # every tie, and none involves a member of W or its boundary (50)
assert all(a not in W3 and b not in W3 and d > 50 for d, a, b in ties)
shown('elements 0 and 8, both at 136, and elements 6 and 9, both at 85')
# Problem 5: memory of the 399,000-vector set
N = 399000
vec_bytes = N * 100 * 4
link_bytes = Fr(N) * 4 * slots
print(f'Problem 5: vectors {vec_bytes:,} bytes ({half_up(Fr(vec_bytes, 10 ** 6), 1)} MB); links '
      f'{half_up(link_bytes, 0)} bytes ({half_up(link_bytes / 10 ** 6, 1)} MB); ratio {half_up(link_bytes / vec_bytes, 2)}')
shown(f'{half_up(Fr(vec_bytes, 10 ** 6), 1)} MB', f'{half_up(link_bytes / 10 ** 6, 1)} MB', half_up(link_bytes / vec_bytes, 2))

# ==== 6. Appended in the fix round (earlier output above is unchanged) ==============================
print('\n== 6. Appended: the layers of the epidemic walk, and per-seed sign tests at equal cost ==')
# The layer in which the greedy walk of section 3b reaches each word of the epidemic path.
_qi = 9
assert ds.query_words[_qi] == 'epidemic'
_cur, _path = g0.ep, []
for _lc in (2, 1, 0):
    _cur, _steps = greedy_walk(ds.queries[_qi], _cur, _lc)
    _path += [(_lc,) + st for st in _steps[(1 if _path else 0):]]
assert [lc for lc, _, _ in _path] == [2, 2, 2, 1, 1, 1, 0, 0]
print('epidemic walk, layer of each step:', [lc for lc, _, _ in _path])
shown('The walk takes the first three in the index\'s sparse top layer, the next three in the layer below, and the '
      'last two in the bottom layer')


def sign_p(better, worse):
    """Two-sided exact sign test (ties dropped): P(a split at least as uneven) under p = 1/2, as a Fraction."""
    n, k = better + worse, min(better, worse)
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(Fr(1), Fr(2 * tail, 2 ** n))


def p_text(p):
    """p as the page prints it: two significant digits, or a power of ten below 0.001."""
    p = float(p)
    if p >= 0.001:
        return f'{p:.2g}' if p < 0.1 else f'{p:.2f}'
    e = math.floor(math.log10(p))
    m = p / 10 ** e
    return f'{m:.0f} \\times 10^{{{e}}}'


def seed_curve(name, seed):
    r = RUNS[name][str(seed)]['searches']
    return [(Fr(r[str(ef)]['dist_comps'], NQ), Fr(r[str(ef)]['hits'], NQ * 10)) for ef in hnsw_runs.EFS]


def interp(pts, cost, log=False):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= cost <= x1:
            if log:
                t = (math.log(cost) - math.log(x0)) / (math.log(x1) - math.log(x0))
                return float(y0) + float(y1 - y0) * t
            return y0 + (y1 - y0) * (cost - x0) / (x1 - x0)
    return None


# Each index's point at efSearch 50 and 100 in seed s against the base index's own curve in seed s, interpolated
# at the same cost (linearly in the cost, and in its logarithm). Seed s drives the levels of both builds (and the
# shuffle of the shuffled order), so the pairing is by seed number only; a sign test asks whether one side wins
# more seeds than chance would give.
SIGN = {}
for name in ('m4', 'm8', 'efc25', 'efc50', 'simple', 'flat', 'shuffled'):
    if not (full(name) and full('base')):
        continue
    for k, ef in enumerate(hnsw_runs.EFS):
        if ef not in (50, 100):
            continue
        for log in (False, True):
            better = worse = ties = missing_ = 0
            for s in range(30):
                cost, rec = seed_curve(name, s)[k]
                ref = interp(seed_curve('base', s), cost, log)
                if ref is None:
                    missing_ += 1
                    continue
                d = float(rec) - float(ref)
                if d > 0:
                    better += 1
                elif d < 0:
                    worse += 1
                else:
                    ties += 1
            SIGN[(name, ef, log)] = (better, worse, ties, missing_, sign_p(better, worse))
            print(f'{name:9s} efSearch {ef:3d} {"log " if log else "line"}: better in {better}, worse in {worse}, '
                  f'ties {ties}, outside the base curve {missing_}; sign test p = {float(sign_p(better, worse)):.3g}')
rows = []
for name in ('m4', 'm8', 'efc25', 'efc50', 'simple', 'flat', 'shuffled'):
    for ef in (50, 100):
        if (name, ef, False) not in SIGN:
            continue
        cells = [LABEL[name], ef]
        for log in (False, True):
            b, w, t_, m_, p = SIGN[(name, ef, log)]
            assert t_ == 0 and m_ == 0                         # every seed's point lies on its base curve's range
            cells += [f'{b} / {w}', f'${p_text(p)}$']
        rows.append(cells)
if rows:
    table(['Index', 'Its `efSearch`', 'Seeds above / below, straight line', 'Sign test $p$',
           'Seeds above / below, line in log cost', 'Sign test $p$'], rows)
    # the conclusions the page draws from them
    for name in ('efc25', 'simple'):
        assert all(SIGN[(name, ef, lg)][0] == 0 for ef in (50, 100) for lg in (False, True))     # below in every seed
    assert all(SIGN[('m8', ef, lg)][1] == 0 for ef in (50, 100) for lg in (False, True))       # above in every seed
    assert all(SIGN[('shuffled', ef, lg)][0] >= 28 for ef in (50, 100) for lg in (False, True))
    assert all(SIGN[('flat', 100, lg)][0] == 0 for lg in (False, True))                        # one layer: below at 100
    assert SIGN[('flat', 50, False)][4] > Fr(1, 2) and SIGN[('m4', 50, False)][4] > Fr(1, 2)  # nothing detectable
    # efConstruction 50: the direction at both list lengths depends on the interpolation
    assert all(SIGN[('efc50', ef, False)][0] > 15 > SIGN[('efc50', ef, True)][0] for ef in (50, 100))

# Cross-page checks: numbers from this script that Vector Search on Disk and with Filters quotes, computed here
# from the unrounded values, rounded half up, and asserted in their sentences on that page.
FILTERS_PAGE = PAGE.parent / 'vector-search-on-disk-and-with-filters.md'
if FILTERS_PAGE.exists():
    ftext = FILTERS_PAGE.read_text(encoding='utf-8')
    n_cross = 0
    # the query epidemic: its nearest of the 5,000 words, outbreak, and that word's squared distance
    q_epi = list(ds.query_words).index('epidemic')
    assert WORDS[ds.gt_ids[q_epi, 0]] == 'outbreak'
    sq = half_up(Fr(float(ds.gt_dist[q_epi, 0])) ** 2, 3)
    assert sq == '0.344' and f'the nearest of all 5,000, *outbreak*, is at {sq}' in ftext, sq
    n_cross += 1
    # links per element in layer 0 of the base index (M = 16, efConstruction 100), median of 30 seeds
    assert full('base')
    lk = med(col('base', 'links_layer0'), 1, 5000)
    assert lk == '13.3' and f'have {lk} links per element in layer 0 on these vectors' in ftext, lk
    n_cross += 1
    print(f'cross-page checks passed: {n_cross}')

if missing:
    print('\nNOT ON THE PAGE:')
    for s in missing:
        print('   ', s)
    raise SystemExit(1)
print('\nall checks passed' + ('' if page is not None else ' (no article yet: page checks skipped)'))
