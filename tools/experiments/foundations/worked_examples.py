"""Small worked examples for the foundation articles of CSC 790 (topic information-retrieval-foundations).

1. what-is-information-retrieval: six short documents for the Arctic-biodiversity need, matched by a
   Boolean AND of the query words and by a count of query words, against the need's judgments;
   precision and recall of each; and the scan-versus-index arithmetic (illustrative sizes).
2. relevance: two assessors judging the same twelve documents (a constructed example), their
   overlap as Voorhees (2000) measured it, and three systems scored by precision at 5 under each;
   and the "Click > Skip Above" preferences of Joachims et al. (2005) for their own example.
3. how-web-search-answers-a-query: maximal marginal relevance (Carbonell and Goldstein, 1998) on
   five candidates for the query jaguar, step by step, for several values of lambda; and an
   illustrative latency budget and candidate funnel.

Every number printed here appears in the articles. No randomness. Run with any Python 3:
    python tools/experiments/foundations/worked_examples.py
"""
import json
import re
from pathlib import Path

OUT = {}


# ---------------------------------------------------------------- 1. what is IR
NEED_DOCS = [
    ('A', 'Arctic climate in 2023: a record warm summer, with a closing section on tropical biodiversity hotspots.', False),
    ('B', 'Climate change and Arctic biodiversity: an assessment of species at risk.', True),
    ('C', 'Warming tundra lets red foxes push north into the range of the Arctic fox.', True),
    ('D', 'Shrinking sea ice leaves polar bears and ringed seals with less habitat.', True),
    ('E', 'Biodiversity in tropical rainforests is declining with deforestation.', False),
    ('F', 'Ice cores record the Arctic climate of the last 100,000 years.', False),
]
NEED_QUERY = ['climate', 'arctic', 'biodiversity']


def words(text):
    return set(re.findall(r'[a-z0-9]+', text.lower()))


def part1():
    rows = []
    for k, text, rel in NEED_DOCS:
        w = words(text)
        present = [q for q in NEED_QUERY if q in w]
        rows.append({'id': k, 'text': text, 'relevant': rel, 'present': present})
    relevant = {r['id'] for r in rows if r['relevant']}
    boolean = {r['id'] for r in rows if len(r['present']) == len(NEED_QUERY)}
    tp = boolean & relevant
    p = len(tp) / len(boolean)
    r = len(tp) / len(relevant)
    # Boolean OR: every document with at least one query word
    bor = {r['id'] for r in rows if r['present']}
    p_or = len(bor & relevant) / len(bor)
    r_or = len(bor & relevant) / len(relevant)
    ranked = sorted(rows, key=lambda x: (-len(x['present']), x['id']))
    print('== 1. what-is-information-retrieval')
    for x in rows:
        print(f"  {x['id']}: words {x['present']} ({len(x['present'])}) relevant {x['relevant']}")
    print(f'  Boolean AND retrieves {sorted(boolean)}; relevant {sorted(relevant)}; precision {p:.3f}, recall {r:.3f}')
    print(f'  Boolean OR retrieves {sorted(bor)}; precision {p_or:.3f}, recall {r_or:.3f}')
    print('  ranked by number of query words:', [(x['id'], len(x['present'])) for x in ranked])
    # how deep in the count ranking must one go to see every relevant document?
    seen, depth = set(), None
    for i, x in enumerate(ranked, 1):
        if x['relevant']:
            seen.add(x['id'])
        if seen == relevant:
            depth = i
            break
    print(f'  all relevant documents seen only at depth {depth} of {len(ranked)}; ' +
          'zero-match relevant docs: ' + str([x['id'] for x in rows if x['relevant'] and not x['present']]))
    # scan vs index arithmetic (illustrative sizes)
    pages, kb, gbps = 50e9, 20, 1.0
    bytes_total = pages * kb * 1e3
    secs = bytes_total / (gbps * 1e9)
    print(f'  scan: {pages:.0e} pages x {kb} KB = {bytes_total / 1e15:.1f} PB; at {gbps} GB/s = {secs:.2e} s = {secs / 86400:.1f} days')
    OUT['what_is_ir'] = {'rows': rows, 'boolean': sorted(boolean), 'precision': p, 'recall': r,
                         'or': sorted(bor), 'precision_or': p_or, 'recall_or': r_or,
                         'ranked': [x['id'] for x in ranked], 'scan_days': secs / 86400, 'scan_pb': bytes_total / 1e15}


# ---------------------------------------------------------------- 2. relevance
# Twelve pooled documents; 1 = judged relevant.
ASSESSOR_A = dict(zip('abcdefghijkl', [1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1]))
ASSESSOR_B = dict(zip('abcdefghijkl', [1, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 0]))
SYSTEMS = {
    'S1': list('acgbd'),
    'S2': list('aejfh'),
    'S3': list('fiklh'),
}


def p_at(ranking, judg, k=5):
    return sum(judg[d] for d in ranking[:k]) / k


def part2():
    A = {d for d, v in ASSESSOR_A.items() if v}
    B = {d for d, v in ASSESSOR_B.items() if v}
    inter, union = A & B, A | B
    overlap = len(inter) / len(union)
    print('\n== 2. relevance')
    print(f'  A relevant {sorted(A)} ({len(A)}), B relevant {sorted(B)} ({len(B)})')
    print(f'  both {sorted(inter)} ({len(inter)}), either {len(union)}, overlap = {overlap:.3f}')
    scores = {}
    for s, r in SYSTEMS.items():
        pa, pb = p_at(r, ASSESSOR_A), p_at(r, ASSESSOR_B)
        scores[s] = (pa, pb)
        print(f'  {s} {"".join(r)}: P@5 under A {pa:.1f}, under B {pb:.1f}')
    order_a = sorted(SYSTEMS, key=lambda s: -scores[s][0])
    order_b = sorted(SYSTEMS, key=lambda s: -scores[s][1])
    print('  order under A', order_a, 'under B', order_b)
    # Joachims et al. (2005), section 5.3: ranking l1..l7, clicks on l1, l3, l5
    clicks = {1, 3, 5}
    prefs = [(i, j) for i in sorted(clicks) for j in range(1, i) if j not in clicks]
    print('  Click > Skip Above for clicks', sorted(clicks), '->', [f'l{i} > l{j}' for i, j in prefs])
    last = 5
    prefs2 = [(last, j) for j in range(1, last) if j not in clicks]
    print('  Last Click > Skip Above ->', [f'l{i} > l{j}' for i, j in prefs2])
    OUT['relevance'] = {'A': sorted(A), 'B': sorted(B), 'overlap': overlap,
                        'scores': scores, 'order_a': order_a, 'order_b': order_b,
                        'prefs': prefs}


# ---------------------------------------------------------------- 3. web search
# Five candidates for "jaguar": three pages about the car, two about the animal.
CANDS = ['car1', 'car2', 'car3', 'cat1', 'cat2']
SIM_Q = {'car1': 0.90, 'car2': 0.85, 'car3': 0.80, 'cat1': 0.70, 'cat2': 0.60}
SAME, CROSS = 0.80, 0.10   # sim2 between pages on the same sense / different senses


def sim2(a, b):
    return SAME if a[:3] == b[:3] else CROSS


def mmr(lam, k=3, verbose=False):
    chosen, steps = [], []
    rest = list(CANDS)
    while rest and len(chosen) < k:
        row = {}
        for d in rest:
            red = max((sim2(d, s) for s in chosen), default=0.0)
            row[d] = (lam * SIM_Q[d] - (1 - lam) * red, red)
        best = max(rest, key=lambda d: (round(row[d][0], 12), -CANDS.index(d)))
        steps.append({'scores': {d: v[0] for d, v in row.items()}, 'red': {d: v[1] for d, v in row.items()},
                      'pick': best})
        chosen.append(best)
        rest.remove(best)
    return chosen, steps


def part3():
    print('\n== 3. how-web-search-answers-a-query: MMR')
    res = {}
    for lam in (1.0, 0.7, 0.5, 0.3):
        chosen, steps = mmr(lam)
        res[lam] = {'chosen': chosen, 'steps': steps}
        print(f'  lambda {lam}: top 3 = {chosen}')
        for i, s in enumerate(steps, 1):
            print('     step', i, {d: round(v, 3) for d, v in s['scores'].items()}, '->', s['pick'])
    # the smallest lambda grid value at which pure relevance order is restored in the top 3
    grid = [round(x * 0.01, 2) for x in range(0, 101)]
    switch = [l for l in grid if mmr(l)[0][:2] == ['car1', 'car2']]
    # car2 beats cat1 at step 2 when lam*s2 - (1-lam)*SAME > lam*s4 - (1-lam)*CROSS,
    # i.e. lam > (SAME - CROSS) / (SIM_Q[car2] - SIM_Q[cat1] + SAME - CROSS)
    exact = (SAME - CROSS) / (SIM_Q['car2'] - SIM_Q['cat1'] + SAME - CROSS)
    print(f'  car2 is second for lambda >= {min(switch)} (grid step 0.01); exact threshold {exact:.4f}')
    OUT['mmr_exact'] = exact
    OUT['mmr'] = {str(k): v for k, v in res.items()}
    OUT['mmr_switch'] = min(switch)

    print('\n   illustrative latency budget (ms)')
    budget = [('network, client to front end and back', 60), ('front end, query parsing and spelling', 10),
              ('fan-out to index shards', 5), ('candidate retrieval and first-stage scoring on each shard', 50),
              ('merge at the broker', 5), ('re-ranking of the top few hundred', 40),
              ('snippets from document servers', 20), ('page assembly', 10)]
    total = sum(v for _, v in budget)
    for n, v in budget:
        print(f'     {v:4d}  {n}')
    print(f'     {total:4d}  total')
    funnel = [('pages in the index', 5e10), ('pages matching the query terms', 2e7),
              ('candidates scored by the first stage', 1e5), ('re-ranked by the expensive model', 300),
              ('shown on the first page', 10)]
    for n, v in funnel:
        print(f'     {v:12.0f}  {n}')
    ms = 1.0
    print(f'   expensive model at {ms} ms/doc: over {funnel[1][1]:.0f} docs = {funnel[1][1] * ms / 1000 / 3600:.2f} h;'
          f' over {funnel[3][1]:.0f} docs = {funnel[3][1] * ms / 1000:.2f} s')
    print('   stage-to-stage reduction factors:', [round(a[1] / b[1]) for a, b in zip(funnel, funnel[1:])])
    OUT['budget'] = budget
    OUT['budget_total'] = total
    OUT['funnel'] = funnel


# ---------------------------------------------------------------- Reference pass (Nov 2026)
def reference_pass():
    """Worked problems of what-is-information-retrieval and relevance, and the kappa computed in relevance."""
    from fractions import Fraction as Fr
    from itertools import permutations, product
    print('\n== Reference pass (Nov 2026)')

    # ---- what-is-information-retrieval, Problem 1: every AND/OR query over the three words
    vec = {k: tuple(int(q in words(t)) for q in NEED_QUERY) for k, t, _ in NEED_DOCS}
    rel = {k for k, _, r in NEED_DOCS if r}
    pts = list(product((0, 1), repeat=3))
    monotone = []
    for bits in product((0, 1), repeat=8):
        f = dict(zip(pts, bits))
        if 0 < sum(bits) < 8 and all(f[a] <= f[b] for a in pts for b in pts
                                     if all(x <= y for x, y in zip(a, b))):
            monotone.append(f)
    assert len(monotone) == 18
    sets = {}
    for f in monotone:
        ret = frozenset(k for k, v in vec.items() if f[v])
        sets[ret] = sets.get(ret, 0) + 1
    table = {''.join(sorted(s)): (n, Fr(len(s & rel), len(s)), Fr(len(s & rel), len(rel))) for s, n in sets.items()}
    for k, v in sorted(table.items(), key=lambda x: (len(x[0]), x[0])):
        print(f'  WIR P1  {k:6s} queries {v[0]}  P {v[1]}  R {v[2]}')
    assert table == {'AB': (4, Fr(1, 2), Fr(1, 3)), 'ABE': (1, Fr(1, 3), Fr(1, 3)), 'ABF': (6, Fr(1, 3), Fr(1, 3)),
                     'ABCF': (3, Fr(1, 2), Fr(2, 3)), 'ABEF': (2, Fr(1, 4), Fr(1, 3)),
                     'ABCEF': (2, Fr(2, 5), Fr(2, 3))}
    assert max(v[1] for v in table.values()) == Fr(1, 2) and max(v[2] for v in table.values()) == Fr(2, 3)
    assert all('D' not in k and 'A' in k and 'B' in k for k in table)
    # the three queries behind ABCF: arctic; arctic OR climate; arctic OR (climate AND biodiversity)
    named = {'arctic': lambda c, a, b: a, 'arctic OR climate': lambda c, a, b: a or c,
             'arctic OR (climate AND biodiversity)': lambda c, a, b: a or (c and b)}
    for name, g in named.items():
        assert ''.join(sorted(k for k, v in vec.items() if g(*v))) == 'ABCF', name

    # ---- Problem 2: the count ranking, cutoff by cutoff
    order = sorted(vec, key=lambda k: (-sum(vec[k]), k))
    assert order == list('ABFCED') and [sum(vec[k]) for k in order] == [3, 3, 2, 1, 1, 0]
    rows, hits = [], 0
    for i, k in enumerate(order, 1):
        hits += k in rel
        rows.append((hits, Fr(hits, i), Fr(hits, len(rel))))
        print(f'  WIR P2  k={i} {k} relevant so far {hits}  P {Fr(hits, i)}  R {Fr(hits, len(rel))}')
    assert [r[0] for r in rows] == [0, 1, 1, 2, 2, 3]
    assert [r[1] for r in rows] == [0, Fr(1, 2), Fr(1, 3), Fr(1, 2), Fr(2, 5), Fr(1, 2)]
    assert set(order[:2]) == set('AB') and set(order[:5]) == set('ABCEF')

    # ---- Problem 3: scanning against reading postings (illustrative sizes)
    total = 50e9 * 20e3
    scan_s = total / 1e9
    assert total == 1e15 and scan_s == 1e6 and scan_s / 0.2 == 5e6
    entries = 0.01 * 50e9
    lists = 3 * entries * 4
    assert entries == 5e8 and lists == 6e9 and lists / 1e9 == 6.0
    assert round(scan_s / (lists / 1e9)) == 166667 and lists / 1000 / 1e9 == 0.006
    print(f'  WIR P3  scan {scan_s:.0e} s; machines for 0.2 s: {scan_s / 0.2:.0e}; three lists {lists:.0e} bytes '
          f'= {lists / 1e9:.0f} s; ratio {scan_s / (lists / 1e9):,.0f}; per machine of 1000: {lists / 1e12 * 1e3:.0f} ms')

    # ---- relevance: kappa for the two assessors (Cohen's and pooled marginals)
    docs = sorted(ASSESSOR_A)
    def agreement(x, y):
        n = len(docs)
        pa = Fr(sum(x[d] == y[d] for d in docs), n)
        p1, p2 = Fr(sum(x.values()), n), Fr(sum(y.values()), n)
        pe_cohen = p1 * p2 + (1 - p1) * (1 - p2)
        p = (p1 + p2) / 2
        pe_pooled = p * p + (1 - p) * (1 - p)
        X, Y = {d for d in docs if x[d]}, {d for d in docs if y[d]}
        return pa, pe_cohen, (pa - pe_cohen) / (1 - pe_cohen), pe_pooled, (pa - pe_pooled) / (1 - pe_pooled), Fr(len(X & Y), len(X | Y))
    pa, pe, k, pep, kp, ov = agreement(ASSESSOR_A, ASSESSOR_B)
    print(f'  REL kappa A,B: P(A) {pa}, P(E) {pe}, kappa {k} = {float(k):.3f}; pooled P(E) {pep} = {float(pep):.4f}, kappa {float(kp):.3f}')
    assert (pa, pe, k) == (Fr(7, 12), Fr(1, 2), Fr(1, 6)) and pep == Fr(290, 576)
    assert round(float(k), 3) == 0.167 and round(float(kp), 3) == 0.161 and round(float(pep), 3) == 0.503
    assert sorted(d for d in docs if not ASSESSOR_A[d] and not ASSESSOR_B[d]) == ['f', 'h', 'i']

    # ---- relevance: kappa against overlap. With a documents both judged relevant, b and c judged relevant by one
    # assessor only and d both rejected, Cohen's kappa = 2(ad - bc) / ((a+b)(b+d) + (a+c)(c+d)). It rises with d
    # and tends to 2a/(2a+b+c) = 2J/(1+J), J = a/(a+b+c) the overlap, never exceeding it.
    def kappa_counts(a, b, c, d):
        return Fr(2 * (a * d - b * c), (a + b) * (b + d) + (a + c) * (c + d))
    def kappa_limit(j):
        return 2 * j / (1 + j)
    a, b, c, d = 4, 3, 2, 3                                    # assessors A and B on the twelve documents
    assert kappa_counts(a, b, c, d) == Fr(1, 6) and kappa_limit(Fr(4, 9)) == Fr(8, 13)
    ks = [kappa_counts(a, b, c, dd) for dd in range(0, 100001, 500)]
    assert all(x < y for x, y in zip(ks, ks[1:])) and all(x < Fr(8, 13) for x in ks)
    assert Fr(8, 13) - ks[-1] < Fr(1, 10000)
    print(f'  REL kappa limit for the twelve documents: 2J/(1+J) = 8/13 = {float(Fr(8, 13)):.3f}')
    # Voorhees's TREC-4 pair overlaps (her SIGIR '98 slides, slide 7)
    lim = {j: round(kappa_limit(j), 2) for j in (0.421, 0.494, 0.426)}
    print('  REL kappa limit for Voorhees pair overlaps', lim)
    assert lim == {0.421: 0.59, 0.494: 0.66, 0.426: 0.6} and all(v < 0.67 for v in lim.values())

    # ---- relevance, Problem 1: topical judgments against three readers' utility
    useful = {'biologist': {'study'}, 'student': {'magazine'}, 'journalist': {'report', 'study', 'magazine'}}
    totals = {}
    for o in permutations(['report', 'study', 'magazine']):
        first = {r: min(o.index(d) + 1 for d in u) for r, u in useful.items()}
        totals[o] = (first['biologist'], first['student'], first['journalist'], sum(first.values()))
        print('  REL P1 ', o, totals[o])
    assert totals[('report', 'study', 'magazine')] == (2, 3, 1, 6)
    assert totals[('report', 'magazine', 'study')] == (3, 2, 1, 6)
    assert totals[('study', 'report', 'magazine')] == (1, 3, 1, 5)
    assert totals[('study', 'magazine', 'report')] == (1, 2, 1, 4)
    assert totals[('magazine', 'report', 'study')] == (3, 1, 1, 5)
    assert totals[('magazine', 'study', 'report')] == (2, 1, 1, 4)
    assert min(t[3] for t in totals.values()) == 4 and not any(t[:3] == (1, 1, 1) for t in totals.values())

    # ---- relevance, Problem 2: union and intersection judgments
    union = {d: int(ASSESSOR_A[d] or ASSESSOR_B[d]) for d in docs}
    inter = {d: int(ASSESSOR_A[d] and ASSESSOR_B[d]) for d in docs}
    pu = {s: p_at(r, union) for s, r in SYSTEMS.items()}
    pi = {s: p_at(r, inter) for s, r in SYSTEMS.items()}
    print('  REL P2  P@5 union', pu, 'intersection', pi)
    assert pu == {'S1': 1.0, 'S2': 0.6, 'S3': 0.4} and pi == {'S1': 0.6, 'S2': 0.4, 'S3': 0.0}

    # ---- relevance, Problem 3: a strict third assessor
    C = {d: int(d in 'ac') for d in docs}
    pa, pe, k, pep, kp, ov = agreement(ASSESSOR_A, C)
    pc = {s: p_at(r, C) for s, r in SYSTEMS.items()}
    print(f'  REL P3  A,C: overlap {ov}, P(A) {pa}, P(E) {pe}, kappa {k}; P@5 under C {pc}')
    assert (ov, pa, pe, k) == (Fr(2, 7), Fr(7, 12), Fr(4, 9), Fr(1, 4))
    assert pc == {'S1': 0.4, 'S2': 0.2, 'S3': 0.0}
    assert agreement(ASSESSOR_A, ASSESSOR_B)[5] == Fr(4, 9)

    # ---- relevance, Problem 4: click rules on clicks at l2, l4, l7
    # the clicks in the order they were made; Last Click > Skip Above uses the click made last in time
    # (Joachims et al., 2005, section 5.3, Strategy 2)
    def click_prefs(order):
        clicked = set(order)
        every = [(i, j) for i in sorted(clicked) for j in range(1, i) if j not in clicked]
        final = order[-1]
        return every, [(final, j) for j in range(1, final) if j not in clicked]
    prefs, last = click_prefs([2, 4, 7])
    assert click_prefs([7, 4, 2]) == (prefs, [(2, 1)])          # same clicks, l2 clicked last
    assert click_prefs([1, 3, 5]) == ([(3, 2), (5, 2), (5, 4)], [(5, 2), (5, 4)])   # the paper's example
    clicks = {2, 4, 7}
    print('  REL P4  Click > Skip Above', prefs, '; Last Click > Skip Above', last)
    assert prefs == [(2, 1), (4, 1), (4, 3), (7, 1), (7, 3), (7, 5), (7, 6)] and len(prefs) == 7
    assert last == [(7, 1), (7, 3), (7, 5), (7, 6)]

    # ---- how-web-search-answers-a-query, Problem 1: MMR at lambda = 0.5
    chosen, steps = mmr(0.5)
    r = [{d: round(v, 3) for d, v in st['scores'].items()} for st in steps]
    print('  WEB P1  lambda 0.5', chosen, r)
    assert chosen == ['car1', 'cat1', 'car2']
    assert r[0] == {'car1': 0.45, 'car2': 0.425, 'car3': 0.4, 'cat1': 0.35, 'cat2': 0.3}
    assert r[1] == {'car2': 0.025, 'car3': 0.0, 'cat1': 0.3, 'cat2': 0.25}
    assert r[2] == {'car2': 0.025, 'car3': 0.0, 'cat2': -0.1}
    # Problem 2: the selection for every lambda on a grid; the threshold 14/17
    q = {d: Fr(str(v)) for d, v in SIM_Q.items()}
    same, cross = Fr(str(SAME)), Fr(str(CROSS))
    # step 2: cat1 beats car2 iff lam (q[car2] - q[cat1] + same - cross) < same - cross
    t2 = (same - cross) / (q['car2'] - q['cat1'] + same - cross)
    assert t2 == Fr(14, 17) and round(float(t2), 4) == 0.8235
    for i in range(1, 100):
        lam = i / 100
        want = (['car1', 'cat1', 'car2'] if lam < 14 / 17 else
                ['car1', 'car2', 'cat1'] if lam < 7 / 8 else ['car1', 'car2', 'car3'])
        got = mmr(lam)[0]
        assert got == want, (lam, got)
    # at step 3 after car1, cat1: car2 and cat2 pay the same penalty, so car2 (0.85 > 0.60) always wins;
    # after car1, car2: car3 beats cat1 only when 0.8 lam - 0.8 (1 - lam) > 0.7 lam - 0.1 (1 - lam), lam > 7/8
    t3 = (same - cross) / (q['car3'] - q['cat1'] + same - cross)
    assert t3 == Fr(7, 8)
    # cat2 never wins step 3 after car1, car2: same penalty as cat1, lower sim to the query
    assert q['cat2'] < q['cat1'] and sim2('cat2', 'car1') == sim2('cat1', 'car1')
    for lam, third in ((0.85, 'cat1'), (0.87, 'cat1'), (0.88, 'car3'), (0.95, 'car3')):
        assert mmr(lam)[0][2] == third, (lam, mmr(lam)[0])
    print('  WEB P2  thresholds 14/17 =', round(14 / 17, 4), 'and 7/8 =', 7 / 8, '; lambda 0.85:', mmr(0.85)[0], ' 0.9:', mmr(0.9)[0])

    # Problem 3: the re-ranking slot
    slot_ms, docs = 40, 300
    per_doc = slot_ms / docs
    assert round(per_doc, 3) == 0.133
    assert slot_ms / 1.0 == 40 and -(-docs // 40) == 8            # 1 ms per document: 40 fit; 8 machines for 300
    assert 20e6 * 1.0 / 1000 == 20000 and round(20000 / 3600, 2) == 5.56 and 300 * 1.0 / 1000 == 0.3
    # Problem 4: a new feature adding 0.05 ms per document
    new = per_doc + 0.05
    page = OUT['budget_total'] - slot_ms + docs * new
    assert dict((n, v) for n, v in OUT['budget'])['re-ranking of the top few hundred'] == slot_ms
    assert round(docs * new, 1) == 55.0 and round(page, 6) == 215 and int(slot_ms / new) == 218
    print(f'  WEB P3/P4  {per_doc:.4f} ms/doc; with feature {docs * new:.1f} ms; page {page:.0f} ms; '
          f'documents that fit in 40 ms: {int(slot_ms / new)}')


if __name__ == '__main__':
    part1()
    part2()
    part3()
    reference_pass()
    out = Path(__file__).resolve().parent / 'data'
    out.mkdir(exist_ok=True)
    (out / 'worked_examples.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
