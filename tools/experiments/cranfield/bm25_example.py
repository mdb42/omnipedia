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

print('\n== Reference pass (Nov 2026)')
import collections
from cranexp import postings, mean, ndcg

print('Half of the maximum at tf = K; length factor B')
assert abs(comp(1.2, avgdl, 1.2, .75) - 2.2 / 2) < 1e-12
B2 = 1 - .75 + .75 * 2
assert abs(B2 - 1.75) < 1e-12 and abs(1.2 * B2 - 2.1) < 1e-12

print('BM25L (delta = 0.5) and BM25+ (delta = 1) term-frequency parts (Lv and Zhai 2011a, 2011b), with the same IDF')
def comp_l(c, L, k1=1.2, b=.75, delta=.5):
    if not c: return 0.0
    cp = c / (1 - b + b * L / avgdl)
    return (k1 + 1) * (cp + delta) / (k1 + cp + delta)
def comp_plus(c, L, k1=1.2, b=.75, delta=1.0):
    return comp(c, L, k1, b) + delta if c else 0.0
# one occurrence in documents of growing length: BM25 -> 0, BM25L -> (k1+1) delta/(k1+delta), BM25+ -> delta
for mult in (1, 2, 5, 20, 100):
    L = mult * avgdl
    print(f'   L = {mult:3d} x avg: BM25 {comp(1, L, 1.2, .75):.3f}  BM25L {comp_l(1, L):.3f}  BM25+ {comp_plus(1, L):.3f}')
assert [round(comp(1, m * avgdl, 1.2, .75), 3) for m in (1, 2, 5, 20, 100)] == [1.0, 0.71, 0.379, 0.114, 0.024]
assert [round(comp_l(1, m * avgdl), 3) for m in (1, 2, 5, 20, 100)] == [1.222, 1.038, 0.846, 0.705, 0.659]
assert [round(comp_plus(1, m * avgdl), 3) for m in (1, 2, 5, 20, 100)] == [2.0, 1.71, 1.379, 1.114, 1.024]
assert round(2.2 * .5 / 1.7, 3) == 0.647
for d in ('766', '1008'):
    c, L = tf[d]['panel'], dlen[d]
    print(f"   abstract {d}: panel tf {c}, L {L}: BM25 {comp(c, L, 1.2, .75):.4f}  BM25L {comp_l(c, L):.4f}  BM25+ {comp_plus(c, L):.4f}")
assert (tf['766']['panel'], dlen['766'], tf['1008']['panel'], dlen['1008']) == (14, 192, 6, 58)

def run_variant(fn):
    aps, nds = [], []
    for qid in sorted(queries, key=int):
        sc = collections.defaultdict(float)
        for t in queries[qid]:
            if t not in postings: continue
            w = math.log(1 + (N - df[t] + .5) / (df[t] + .5))
            for d, c in postings[t].items():
                sc[d] += w * fn(c, dlen[d])
        r = [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))][:1000]
        aps.append(ap(r, qrels[qid])); nds.append(ndcg(r, qrels[qid]))
    return mean(aps), mean(nds)
res_v = {name: run_variant(fn) for name, fn in (('BM25', lambda c, L: comp(c, L, 1.2, .75)), ('BM25L', comp_l), ('BM25+', comp_plus))}
for name, (m, n) in res_v.items():
    print(f'   {name:6s} all 225 Cranfield queries: MAP {m:.3f}  nDCG@10 {n:.3f}')
ratio = max(dlen.values()) / avgdl
print(f'   longest abstract {max(dlen.values())} tokens = {ratio:.2f} x average; shortest {min(dlen.values())}')

print('Worked problems')
# 1. abstract 390 by hand
K390 = 1.2 * (.25 + .75 * dlen['390'] / avgdl)
parts390 = {t: (tf['390'][t], 2.2 * tf['390'][t] / (tf['390'][t] + K390)) for t in terms}
assert round(K390, 4) == 1.0255 and dlen['390'] == 90
assert [parts390[t][0] for t in terms] == [0, 2, 5, 5]
assert round(parts390['studi'][1], 4) == 1.4543 and round(parts390['panel'][1], 4) == 1.8256
assert [round(idf[t] * parts390[t][1], 3) for t in terms] == [0.0, 2.563, 6.257, 5.861] and round(score('390'), 3) == 14.681
# 2. occurrences needed at twice the average length to match tf = 3 at the average
assert abs(5.25 / (5.25 + 2.1) - 3 / (3 + 1.2)) < 1e-12 and abs(6 / (6 + 2.4) - 3 / 4.2) < 1e-12
assert round(2.2 * 3 / 4.2, 3) == 1.571
# 3. a term in 600 of 1,000 documents
rsj600, luc600 = math.log(400.5 / 600.5), math.log(1 + 400.5 / 600.5)
assert round(rsj600, 3) == -0.405 and round(luc600, 3) == 0.511
assert {k: (round(m, 3), round(n, 3)) for k, (m, n) in res_v.items()} == {'BM25': (0.307, 0.368), 'BM25L': (0.289, 0.353), 'BM25+': (0.283, 0.344)}
assert [f"{comp_l(tf[d]['panel'], dlen[d]):.4f}" for d in ('766', '1008')] == ['1.9554', '1.9617']
assert [f"{comp(tf[d]['panel'], dlen[d], 1.2, .75):.4f}" for d in ('766', '1008')] == ['1.9435', '1.9505']
assert max(dlen.values()) == 414 and round(ratio, 2) == 3.71
assert round(rsj600 * 2.2 * 3 / 4.2, 3) == -0.637 and round(luc600 * 2.2 * 3 / 4.2, 3) == 0.803
# 4. limits in k1: binary at k1 = 0, raw tf as k1 grows (b = 0)
assert all(comp(c, avgdl, 0, 0) == 1 for c in (1, 2, 7))
assert round(comp(5, avgdl, 100, 0), 2) == 4.81 and round(comp(5, avgdl, 10000, 0), 3) == 4.998

print('Page numbers (okapi-bm25)')
def rank_at(k1, b):
    return sorted(mine, key=lambda d: (-score(d, k1, b), int(d)))
r0 = rank_at(1.2, .75)
assert round(ap(r0, qrels[QID]), 3) == 0.784 and sorted(r0.index(d) + 1 for d in rel) == [1, 2, 3, 5, 6, 9, 12, 14, 15]
assert round(ap(rank_at(0, .75), qrels[QID]), 3) == 0.659
assert [round(ap(rank_at(1.2, b), qrels[QID]), 3) for b in (0, .75, 1)] == [0.802, 0.784, 0.78]
# the demo's slider range: k1 0..3, b 0..1, step 0.05
sl = {(i / 20, j / 20): ap(rank_at(i / 20, j / 20), qrels[QID]) for i in range(61) for j in range(21)}
top = max(sl.values())
assert round(top, 3) == 0.829 and round(min(sl.values()), 3) == 0.659
assert all(abs(sl[(k / 20, .7)] - top) < 1e-12 for k in range(50, 61))
r_b0 = rank_at(1.2, 0)
assert [(r0.index(d) + 1, r_b0.index(d) + 1) for d in ('1008', '864', '859')] == [(6, 8), (8, 13), (9, 7)]
print(f'   slider maximum {top:.4f} at b = 0.7 for k1 2.5 to 3; b = 0 moves 1008 6->8, 864 8->13, 859 9->7')
assert [round(comp(3, m * avgdl, 1.2, .75), 2) for m in (.5, 1, 2)] == [1.76, 1.57, 1.29]
assert (round(math.log(990.5 / 10.5), 2), round(math.log(1 + 990.5 / 10.5), 2)) == (4.55, 4.56)
assert round(2.2 * idf['panel'], 2) == 7.54 and round(2.2 * -rsj600, 3) == 0.891
assert [round(comp(c, avgdl, 1.2, .75), 2) for c in (1, 2, 3, 5, 10, 20)] == [1.0, 1.38, 1.57, 1.77, 1.96, 2.08]
table = {r['doc']: (round(r['K'], 4), [round(p['contrib'], 3) for p in r['parts']], round(r['score'], 3)) for r in rows}
assert table == {
    '856': (1.6865, [2.194, 2.899, 6.821, 6.125], 18.038),
    '857': (1.7107, [1.986, 2.09, 6.812, 5.676], 16.564),
    '766': (1.8477, [2.133, 0.0, 6.661, 5.962], 14.756),
    '390': (1.0255, [0.0, 2.563, 6.257, 5.861], 14.681),
    '858': (1.5011, [2.078, 0.0, 6.635, 5.816], 14.529),
    '1008': (0.7675, [1.764, 0.0, 6.685, 5.926], 14.375)}, table
assert [r['doc'] for r in rows] == ['856', '857', '766', '390', '858', '1008']
# the BIM (k1 = 0) top 20: all nine relevant abstracts, in tied groups of 2, 2, 4 and 12
bim = rank_at(0, .75)[:20]
assert rel <= set(bim)
groups = [len(list(g)) for _, g in __import__('itertools').groupby(bim, key=lambda d: round(score(d, 0, .75), 9))]
assert groups == [2, 2, 4, 12], groups
print('   all asserts passed')
