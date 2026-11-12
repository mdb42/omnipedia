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


if __name__ == '__main__':
    part1()
    part2()
    part3()
    out = Path(__file__).resolve().parent / 'data'
    out.mkdir(exist_ok=True)
    (out / 'worked_examples.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
