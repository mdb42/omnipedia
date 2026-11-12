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
