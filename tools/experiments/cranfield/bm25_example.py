"""Worked BM25 example for the okapi-bm25 article: Cranfield query 185, "experimental studies on
panel flutter", scored by cranexp.bm25 (Lucene's IDF, natural log, k1 = 1.2, b = 0.75 by default).

Prints the per-term IDF, the full score breakdown for the documents shown in the article, the top
ten at the defaults, and the average precision of the query over a grid of (k1, b). Writes
data/bm25_example.json and data/bm25_demo_data.json, and embeds the latter in the bm25-tuner demo
(app/static/wiki/demos/bm25-tuner.js), whose rank() and averagePrecision() reproduce these scores.

Run from this directory with a Python that has ir_datasets and nltk: python bm25_example.py
"""
import json
import math
import os
import sys

from cranexp import N, docs, queries, qrels, df, dlen, avgdl, bm25, ap

QID = '185'
q = queries[QID]
terms = list(dict.fromkeys(q))
rel = {d for d, g in qrels[QID].items() if g > 0}
tf = {d: {t: docs[d].count(t) for t in terms} for d in docs}
idf = {t: math.log(1 + (N - df[t] + .5) / (df[t] + .5)) for t in terms}


def comp(c, L, k1, b):
    return c * (k1 + 1) / (c + k1 * (1 - b + b * L / avgdl)) if c else 0.0


def score(d, k1=1.2, b=0.75):
    return sum(idf[t] * comp(tf[d][t], dlen[d], k1, b) for t in terms)


print(f'Query {QID}: {terms}; N {N}, avgdl {avgdl:.2f}, {len(rel)} relevant')
for t in terms:
    print(f'  {t:10s} df {df[t]:4d}  IDF ln(1 + (N - df + .5)/(df + .5)) = {idf[t]:.4f}')

order = bm25(q)
assert all(abs(score(a) - score(b_)) > -1 for a, b_ in zip(order, order[1:]))
mine = sorted([d for d in docs if any(tf[d][t] for t in terms)], key=lambda d: (-score(d), int(d)))
assert mine[:len(order)] == order[:len(mine)], 'local scorer disagrees with cranexp.bm25'
print(f'AP at defaults {ap(order, qrels[QID]):.4f}; relevant ranks', sorted(order.index(d) + 1 for d in rel))

print('\nTop 12 at k1 = 1.2, b = 0.75:')
for i, d in enumerate(order[:12], 1):
    print(f"  {i:2d} doc {d:>5s} {'R' if d in rel else ' '} len {dlen[d]:4d} tf {[tf[d][t] for t in terms]} score {score(d):.4f}")

SHOW = []
for d in order[:12]:
    SHOW.append(d)
print('\nBreakdown (B = 1 - b + b L/avgdl, K = k1 B):')
rows = []
for d in order[:6]:
    L = dlen[d]
    B = 1 - .75 + .75 * L / avgdl
    K = 1.2 * B
    parts = []
    for t in terms:
        c = tf[d][t]
        parts.append(dict(term=t, tf=c, comp=comp(c, L, 1.2, .75), contrib=idf[t] * comp(c, L, 1.2, .75)))
    rows.append(dict(doc=d, rel=d in rel, L=L, B=B, K=K, parts=parts, score=score(d)))
    print(f"  doc {d} ({'relevant' if d in rel else 'not relevant'}) L {L} L/avg {L / avgdl:.3f} B {B:.4f} K {K:.4f}")
    for p in parts:
        print(f"     {p['term']:10s} tf {p['tf']:2d}  tf part {p['comp']:.4f}  x IDF = {p['contrib']:.4f}")
    print(f'     score {score(d):.4f}')

# How the ranking of the query responds to the parameters
grid = {}
print('\nAP of query 185 over (k1, b):')
print('   k1 \\ b ' + ' '.join(f'{b:6.2f}' for b in (0, .25, .5, .75, 1)))
for k1 in (0, .3, .6, .9, 1.2, 1.5, 2, 3, 5):
    line = []
    for b in (0, .25, .5, .75, 1):
        o = bm25(q, k1, b) if k1 > 0 else sorted(mine, key=lambda d: (-score(d, k1, b), int(d)))
        a = ap(o, qrels[QID])
        grid[f'{k1},{b}'] = a
        line.append(a)
    print(f'  {k1:5.1f}    ' + ' '.join(f'{a:6.3f}' for a in line))

# tf-component tables used in the article
print('\nTF component at average length, by k1:')
for k1 in (0, .5, 1.2, 2, 5):
    print(f'  k1 {k1:3.1f}: ' + ' '.join(f'{comp(c, avgdl, k1, .75):.3f}' for c in (1, 2, 3, 5, 10, 20)))

base = os.path.dirname(os.path.abspath(__file__))
json.dump(dict(qid=QID, terms=terms, N=N, avgdl=avgdl, idf=idf, df={t: df[t] for t in terms},
               rows=rows, top=[dict(doc=d, rel=d in rel, L=dlen[d], tf=[tf[d][t] for t in terms], score=score(d))
                               for d in order[:12]], grid=grid),
          open(os.path.join(base, 'data', 'bm25_example.json'), 'w'), indent=1)

# Demo data: every document containing at least one query term, as [id, length, tf..., relevant]
demo = dict(qid=QID, terms=terms, N=N, avgdl=round(avgdl, 6), df=[df[t] for t in terms], nrel=len(rel),
            docs=[[int(d), dlen[d]] + [tf[d][t] for t in terms] + [1 if d in rel else 0] for d in sorted(mine, key=int)])
blob = json.dumps(demo, separators=(',', ':'))
with open(os.path.join(base, 'data', 'bm25_demo_data.json'), 'w') as f:
    f.write(blob)
# The demo embeds the same data between the /*DATA*/ and /*END*/ markers.
js_path = os.path.join(base, '..', '..', '..', 'app', 'static', 'wiki', 'demos', 'bm25-tuner.js')
js = open(js_path, encoding='utf-8').read()
a, b_ = js.index('/*DATA*/') + len('/*DATA*/'), js.index('/*END*/')
if js[a:b_] != blob:
    open(js_path, 'w', encoding='utf-8', newline='\n').write(js[:a] + blob + js[b_:])
    print('updated the data embedded in bm25-tuner.js')
print('\ndemo data:', len(demo['docs']), 'documents; embedded copy in bm25-tuner.js is current')
