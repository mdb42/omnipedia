"""Inference network example for the inference-network-model article.

Term beliefs use the INQUERY belief function as given by Allan, Callan, Feng and Malin (2000,
INQUERY and TREC-8, section 1.1):

    bel(t | d) = 0.4 + 0.6 * tf / (tf + 0.5 + 1.5 * len(d) / avglen) * log((N + 0.5) / df) / log(N + 1)

with lengths in tokens after stopping (the cranexp analysis). Query operators are the INQUERY
canonical forms (#and = product, #or = 1 - prod(1 - p), #sum = mean, #wsum = weighted mean).

1. The link-matrix check: #and and #or of two parents computed by summing over all four parent
   states equal the closed forms.
2. Cranfield query 185, "experimental studies on panel flutter", as two formulations,
       q1 = #sum(experiment studi panel flutter)        (the natural-language form)
       q2 = #and(experiment panel flutter)              (a structured form)
       I  = #sum(q1 q2)                                  (both formulations combined)
   with every belief for the documents shown in the article, the ranks of the relevant
   documents and the average precision of each.
3. Mean average precision over all 225 Cranfield queries of #sum over the query terms,
   against cranexp's BM25.
Writes data/infnet_example.json for tools/figures/inference-network-model.py.

Run from this directory with a Python that has ir_datasets and nltk: python infnet_example.py
"""
import itertools
import json
import math
import os

from cranexp import N, docs, queries, qrels, df, dlen, avgdl, postings, ap, bm25, mean, randtest

ALPHA = 0.4


def bel(t, d):
    tf = postings.get(t, {}).get(d, 0)
    T = tf / (tf + 0.5 + 1.5 * dlen[d] / avgdl)
    I = math.log((N + 0.5) / df[t]) / math.log(N + 1)
    return ALPHA + (1 - ALPHA) * T * I


AND = lambda ps: math.prod(ps)
OR = lambda ps: 1 - math.prod(1 - p for p in ps)
SUM = lambda ps: sum(ps) / len(ps)

# 1. link matrices for two parents a, b: P(q = true | a, b) for the four parent states
pa, pb = 0.55, 0.48          # the article's transfer and flux beliefs
for name, table, closed in (('and', {(0, 0): 0, (0, 1): 0, (1, 0): 0, (1, 1): 1}, AND([pa, pb])),
                            ('or', {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 1}, OR([pa, pb]))):
    total = 0
    print(f'#{name}: state  P(state)  P(q|state)')
    for a, b in itertools.product([0, 1], repeat=2):
        w = (pa if a else 1 - pa) * (pb if b else 1 - pb)
        total += w * table[(a, b)]
        print(f'   a={a} b={b}  {w:.4f}   {table[(a, b)]}')
    print(f'   sum {total:.4f}  closed form {closed:.4f}')

# 2. query 185
QID = '185'
terms = ['experiment', 'studi', 'panel', 'flutter']
rel = {d for d, g in qrels[QID].items() if g > 0}
cand = {d for t in terms for d in postings[t]}


def evaluate(d):
    b = {t: bel(t, d) for t in terms}
    q1 = SUM([b[t] for t in terms])
    q2 = AND([b['experiment'], b['panel'], b['flutter']])
    return b, q1, q2, SUM([q1, q2])


scores = {d: evaluate(d) for d in cand}
print(f'\nQuery {QID}; avg length {avgdl:.2f}; nidf:',
      {t: round(math.log((N + .5) / df[t]) / math.log(N + 1), 4) for t in terms})
# the ceiling on each term's belief, ALPHA + (1 - ALPHA) * nidf, approached as ntf -> 1
print('belief ceilings:', {t: round(ALPHA + (1 - ALPHA) * math.log((N + .5) / df[t]) / math.log(N + 1), 4)
                           for t in terms})
res = {}
for i, name in ((1, 'q1 #sum'), (2, 'q2 #and'), (3, 'I = #sum(q1 q2)')):
    order = sorted(cand, key=lambda d: (-scores[d][i], int(d)))
    res[name] = dict(order=order[:15], ranks=sorted(order.index(d) + 1 for d in rel), ap=ap(order, qrels[QID]))
    print(f'{name:16s} AP {res[name]["ap"]:.4f}  relevant ranks {res[name]["ranks"]}  top 8 {order[:8]}')

SHOW = ['856', '390', '1008', '864', '859']
rows = []
print('\ndoc  rel  len  tf(exp, stud, pan, flut)  beliefs                     q1      q2      I')
for d in SHOW:
    b, q1, q2, I = scores[d]
    tfs = [postings[t].get(d, 0) for t in terms]
    rows.append(dict(doc=d, rel=d in rel, L=dlen[d], tf=tfs, bel=[b[t] for t in terms], q1=q1, q2=q2, I=I,
                     rank={k: (v['order'].index(d) + 1 if d in v['order'] else None) for k, v in res.items()}))
    print(f"{d:>5s} {'R' if d in rel else '-'} {dlen[d]:4d}  {tfs}  " + ' '.join(f'{b[t]:.4f}' for t in terms)
          + f'   {q1:.4f}  {q2:.4f}  {I:.4f}')

# 3. whole collection: #sum of term beliefs (each query-term occurrence counted, as BM25 does)
qids = sorted(queries, key=int)


def inq_sum(q):
    qt = [t for t in q if t in postings]
    if not qt:
        return []
    c = {d for t in qt for d in postings[t]}
    sc = {d: sum(bel(t, d) for t in qt) / len(qt) for d in c}
    return sorted(sc, key=lambda d: (-sc[d], int(d)))


a_inq = [ap(inq_sum(queries[q])[:1000], qrels[q]) for q in qids]
a_bm = [ap(bm25(queries[q])[:1000], qrels[q]) for q in qids]
m_inq, m_bm = mean(a_inq), mean(a_bm)
wins = sum(1 for x, y in zip(a_bm, a_inq) if y > x)
losses = sum(1 for x, y in zip(a_bm, a_inq) if y < x)
p_val = randtest(a_bm, a_inq)
print(f'\nMAP over {len(qids)} queries: INQUERY #sum {m_inq:.4f}, BM25 {m_bm:.4f}; '
      f'INQUERY better on {wins}, worse on {losses}; randomization test p = {p_val:.3f}')

json.dump(dict(qid=QID, terms=terms, rows=rows, results=res, map_inq=m_inq, map_bm25=m_bm, wins=wins, losses=losses, p=p_val),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'infnet_example.json'), 'w'), indent=1)

print('\n== Reference pass (Nov 2026)')
import random
NOT = lambda p: 1 - p
def WSUM(ws, ps): return sum(w * p for w, p in zip(ws, ps)) / sum(ws)

def link(ps, table):
    """Belief of a node from its link matrix: sum over all 2^n parent states (independent parents)."""
    tot = 0.0
    for st in itertools.product([0, 1], repeat=len(ps)):
        tot += math.prod(p if s else 1 - p for p, s in zip(ps, st)) * table(st)
    return tot

print('#wsum link matrix for two parents with weights 2 and 1 (the #and/#or table\'s beliefs 0.55, 0.48)')
tot = 0
for a, b in itertools.product([0, 1], repeat=2):
    w = (pa if a else 1 - pa) * (pb if b else 1 - pb)
    share = (2 * a + 1 * b) / 3
    tot += w * share
    print(f'   a={a} b={b}  P(state) {w:.3f}  P(q|state) {share:.4f}  product {w * share:.4f}')
print(f'   sum {tot:.4f}; closed form {WSUM([2, 1], [pa, pb]):.4f}')
assert abs(tot - WSUM([2, 1], [pa, pb])) < 1e-12 and round(tot, 3) == 0.527
assert [round(x, 3) for x in (0.216 / 3, 0.286 * 2 / 3, 0.264)] == [0.072, 0.191, 0.264]

print('n parents: the closed forms equal the sum over all 2^n states (random beliefs and weights, n = 1..6)')
rng = random.Random(790)
for n in range(1, 7):
    for _ in range(20):
        ps = [rng.random() for _ in range(n)]
        ws = [rng.uniform(0.1, 3) for _ in range(n)]
        assert abs(link(ps, lambda st: float(all(st))) - AND(ps)) < 1e-12
        assert abs(link(ps, lambda st: float(any(st))) - OR(ps)) < 1e-12
        assert abs(link(ps, lambda st: sum(st) / n) - SUM(ps)) < 1e-12
        assert abs(link(ps, lambda st: sum(w for w, s in zip(ws, st) if s) / sum(ws)) - WSUM(ws, ps)) < 1e-12
assert abs(link([0.3], lambda st: 1.0 - st[0]) - NOT(0.3)) < 1e-12

print('Worked problems')
b856, b390 = scores['856'][0], scores['390'][0]
# 1. the belief of flutter in abstract 856
tf_f, L856 = postings['flutter']['856'], dlen['856']
ntf_f = tf_f / (tf_f + 0.5 + 1.5 * L856 / avgdl)
nidf_f = math.log((N + .5) / df['flutter']) / math.log(N + 1)
print(f'   1. flutter in 856: tf {tf_f}, L {L856}, 1.5 L/avg {1.5 * L856 / avgdl:.4f}, ntf {ntf_f:.4f}, '
      f'ln((N+.5)/df) {math.log((N + .5) / df["flutter"]):.4f}, ln(N+1) {math.log(N + 1):.4f}, nidf {nidf_f:.4f}, bel {b856["flutter"]:.4f}')
assert (tf_f, L856, df['flutter']) == (11, 172, 56)
assert round(ntf_f, 4) == 0.7965 and round(nidf_f, 4) == 0.4443 and round(b856['flutter'], 3) == 0.612
# 2. a structured query on two abstracts
def q_struct(b):
    a = AND([b['panel'], b['flutter']]); o = OR([b['experiment'], b['studi']])
    return a, o, WSUM([3, 1], [a, o])
for d, b in (('856', b856), ('390', b390)):
    a, o, w = q_struct(b)
    print(f'   2. {d}: #and(panel flutter) {a:.4f}  #or(experiment studi) {o:.4f}  #wsum(3 .. 1 ..) {w:.4f}')
assert [round(x, 3) for x in q_struct(b856)] == [0.393, 0.731, 0.478]
assert [round(x, 3) for x in q_struct(b390)] == [0.367, 0.687, 0.447]
# 3. the range of q2 = #and(experiment panel flutter)
ceil = {t: ALPHA + (1 - ALPHA) * math.log((N + .5) / df[t]) / math.log(N + 1) for t in terms}
top = ceil['experiment'] * ceil['panel'] * ceil['flutter']
print(f"   3. ceilings {[round(ceil[t], 4) for t in terms]}; q2 between {ALPHA ** 3:.3f} and {top:.4f}; highest observed {max(s[2] for s in scores.values()):.4f}")
assert round(ALPHA ** 3, 3) == 0.064 and [round(ceil[t], 4) for t in ('experiment', 'panel', 'flutter')] == [0.5175, 0.6847, 0.6666]
assert round(top, 3) == 0.236 and round(max(s[2] for s in scores.values()), 3) == 0.184
# 4. De Morgan: #or(a b) = #not(#and(#not a, #not b))
for _ in range(50):
    x, y = rng.random(), rng.random()
    assert abs(OR([x, y]) - NOT(AND([NOT(x), NOT(y)]))) < 1e-12
assert round(OR([0.4, 0.4]), 2) == 0.64 and round(0.62 * 0.64, 3) == 0.397
print('   all asserts passed')

print('Page numbers (asserted as the inference-network-model page prints them)')
r3 = lambda x: round(x, 3)
assert len(cand) == 542
assert [r3(res[k]['ap']) for k in ('q1 #sum', 'q2 #and', 'I = #sum(q1 q2)')] == [0.806, 0.834, 0.825]
assert res['q1 #sum']['ranks'] == [1, 2, 3, 4, 6, 9, 12, 14, 15]
assert res['q2 #and']['ranks'] == [1, 2, 3, 4, 5, 8, 12, 14, 15]
assert res['I = #sum(q1 q2)']['ranks'] == [1, 2, 3, 4, 5, 9, 12, 14, 15]
assert (r3(m_inq), r3(m_bm)) == (0.311, 0.307) and (wins, losses) == (136, 69) and round(p_val, 2) == 0.12
rank_of = {r['doc']: r['rank'] for r in rows}
assert [rank_of['390'][k] for k in ('q1 #sum', 'q2 #and', 'I = #sum(q1 q2)')] == [5, 11, 7]
assert [rank_of['1008'][k] for k in ('q1 #sum', 'q2 #and')] == [6, 5]
TABLE = {'856': ([4, 5, 16, 11], [0.469, 0.494, 0.642, 0.612], 0.554, 0.184, 0.369),
         '390': ([0, 2, 5, 5], [0.400, 0.479, 0.612, 0.599], 0.522, 0.147, 0.335),
         '1008': ([1, 0, 6, 4], [0.452, 0.400, 0.635, 0.602], 0.522, 0.173, 0.347),
         '864': ([0, 0, 5, 3], [0.400, 0.400, 0.638, 0.601], 0.510, 0.154, 0.332),
         '859': ([0, 0, 16, 9], [0.400, 0.400, 0.638, 0.598], 0.509, 0.153, 0.331)}
for r in rows:
    tfs, bels, q1, q2, I = TABLE[r['doc']]
    assert r['tf'] == tfs and [r3(x) for x in r['bel']] == bels and (r3(r['q1']), r3(r['q2']), r3(r['I'])) == (q1, q2, I)
assert round(avgdl, 2) == 111.65
assert [round(math.log((N + .5) / df[t]) / math.log(N + 1), 3) for t in terms] == [0.196, 0.243, 0.475, 0.444]
# Problem 1's intermediate values
assert round(1.5 * L856 / avgdl, 4) == 2.3108 and round(math.log((N + .5) / df['flutter']), 4) == 3.2192
assert round(math.log(N + 1), 4) == 7.2449
# the page's own arithmetic: the TREC-2 example of Callan, Croft and Broglio (1995, section 3.2), and the BM25 identity
assert round(math.log(3.5) / math.log(7), 3) == 0.644 and round(math.log(30.5) / math.log(61), 3) == 0.831
k1, b = 2, 0.75
assert k1 * (1 - b) == 0.5 and k1 * b == 1.5
for tf_ in range(1, 30):
    for ratio in (0.5, 1.0, 1.54, 3.0):
        K = 0.5 + 1.5 * ratio
        assert abs(tf_ / (tf_ + K) - tf_ * (k1 + 1) / (tf_ + k1 * (1 - b + b * ratio)) / (k1 + 1)) < 1e-12
print('   page asserts passed')
# the hand calculation for panel in abstract 856 (ntf, IDF and divisor as printed)
tf_p = postings['panel']['856']
assert tf_p == 16 and round(tf_p + 0.5 + 1.5 * L856 / avgdl, 3) == 18.811 and round(tf_p / (tf_p + 0.5 + 1.5 * L856 / avgdl), 3) == 0.851
assert round(math.log((N + .5) / df['panel']), 3) == 3.438 and round(math.log(N + 1), 3) == 7.245 and round(b856['panel'], 3) == 0.642
print('   panel asserts passed')
