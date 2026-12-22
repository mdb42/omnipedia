"""learned-sparse-retrieval: a pretrained SPLADE model on Cranfield, its weights in an ordinary inverted index,
the expansion it performs, the FLOPS cost identity, quantized impacts, and DeepCT's training target (query term
recall) computed from Cranfield's judgments.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy, PyTorch,
transformers, ir_datasets. Model pinned in lsr_models.py: naver/splade-cocondenser-ensembledistil at
49cf4c7b0db5b870a401ddf5e2669993ef3699c7 (encodings cached in <system temp>/dense-retrieval-cache). Deterministic
apart from the seeded tests (randomization 20,000 flips, seed 1; bootstrap 10,000 resamples, seed 20261113).

Writes data/learned-sparse-retrieval.json. DENSE_DRAFT=1 reports page mismatches instead of stopping.
"""
import json
import math
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr2common as N  # noqa: E402
import lsr_models as LM  # noqa: E402

SLUG = 'learned-sparse-retrieval'
DATA = HERE / 'data'
OUT = DATA / f'{SLUG}.json'
chk = N.Checks()
res = {}
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title}')


C = N.cran()
sp = LM.cran_splade()
doc_ids = sp['doc_ids']
qids = sorted(C.queries, key=int)
qpos = {q: i for i, q in enumerate(sp['query_ids'])}
docnum = {d: int(d) for d in doc_ids}
judged = [C.qrels[q] for q in qids]
tok = LM.splade()[0]
vocab = tok.convert_ids_to_tokens(list(range(tok.vocab_size)))
texts = LM._cran_texts()
DOCS = sp['docs']
QS = [sp['queries'][qpos[q]] for q in qids]

# ---- the inverted index ------------------------------------------------------------------------------------
show('index')
post = defaultdict(list)
for j, vec in enumerate(DOCS):
    for t, w in vec.items():
        post[t].append((j, w))
n_post = sum(len(p) for p in post.values())
res['postings'] = n_post
res['terms'] = len(post)
res['doc_nnz'] = N.fmean([len(v) for v in DOCS])
res['query_nnz'] = N.fmean([len(v) for v in QS])
bm25_post = sum(len(p) for p in C.postings.values())
res['bm25_postings'] = bm25_post
res['bm25_terms'] = len(C.postings)
res['bm25_doc_terms'] = N.fmean([len(set(t)) for t in C.docs.values()])
res['bm25_query_terms'] = N.fmean([len(set(C.queries[q]) & set(C.postings)) for q in qids])
print('SPLADE: postings', n_post, 'distinct vocabulary entries used', len(post), 'of', tok.vocab_size,
      '; mean nonzeros per abstract', res['doc_nnz'], 'per query', res['query_nnz'])
print('BM25 index: postings', bm25_post, 'terms', len(C.postings), '; mean distinct terms per abstract',
      res['bm25_doc_terms'], 'per query', res['bm25_query_terms'])


def score_taat(qvec, index=post, scale=None):
    """Term-at-a-time over the postings of the query's terms; returns (scores, postings touched)."""
    acc = np.zeros(len(doc_ids))
    touched = 0
    for t, wq in sorted(qvec.items()):
        for j, wd in index.get(t, ()):
            acc[j] += wq * wd
        touched += len(index.get(t, ()))
    return acc, touched


def ranking(sc):
    o = np.lexsort((np.array([docnum[d] for d in doc_ids]), -sc))
    return [doc_ids[i] for i in o if sc[i] > 0][:1000]


touched = []
runs = {'SPLADE': []}
for i in range(225):
    sc, n = score_taat(QS[i])
    runs['SPLADE'].append(ranking(sc))
    touched.append(n)
res['touched_mean'] = N.fmean(touched)
bm25_touched = [sum(C.df[t] for t in C.queries[q] if t in C.postings) for q in qids]   # repeated terms count again
bm25_touched_set = [sum(C.df[t] for t in set(C.queries[q]) if t in C.postings) for q in qids]
res['bm25_touched_mean'] = N.fmean(bm25_touched_set)
print('postings read per query: SPLADE', res['touched_mean'], 'BM25 (distinct terms)', res['bm25_touched_mean'])
runs['BM25'] = [N.rank_of_scores(N.bm25_scores(C.queries[q]))[:1000] for q in qids]
d_ids, d_qids, S = N.dense_scores()
dn = np.array([int(d) for d in d_ids])
runs['dense'] = [[d_ids[k] for k in np.lexsort((dn, -S[d_qids.index(q)]))][:1000] for q in qids]
M = {k: [N.measure(v[i], judged[i]) for i in range(225)] for k, v in runs.items()}


def mean(rows, k='ndcg10'):
    return N.fmean([r[k] for r in rows])


show('effectiveness, 225 queries')
for k in M:
    print(k, {m: round(mean(M[k], m), 4) for m in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')})
res['main'] = {k: {m: mean(M[k], m) for m in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')} for k in M}
res['splade_retrieves'] = N.fmean([len(r) for r in runs['SPLADE']])
for a in ('BM25', 'dense'):
    for m in ('ndcg10', 'r100'):
        p = N.paired([r[m] for r in M[a]], [r[m] for r in M['SPLADE']])
        res[f'SPLADE_vs_{a}_{m}'] = p
        print(f'SPLADE - {a} {m}: {p["diff"]:+.4f} t {p["t"]:.2f} p {p["p"]:.4f} rand {p["p_rand"]:.4f} '
              f'[{p["lo"]:+.4f}, {p["hi"]:+.4f}] +{p["wins"]} -{p["losses"]}')

# ---- expansion ---------------------------------------------------------------------------------------------
show('expansion: entries outside the text\'s own word pieces')
own_d = [set(tok(t, add_special_tokens=False, truncation=True, max_length=LM.SPLADE_MAXLEN - 2)['input_ids'])
         for t in texts['doc_texts']]
own_q = [set(tok(texts['query_texts'][qpos[q]], add_special_tokens=False)['input_ids']) for q in qids]
nonempty = [j for j in range(1400) if own_d[j]]
res['empty_abstracts'] = [doc_ids[j] for j in range(1400) if not own_d[j]]
print('abstracts with no text:', res['empty_abstracts'], '; their SPLADE entries:',
      [len(DOCS[j]) for j in range(1400) if not own_d[j]])
exp_share = [len([t for t in DOCS[j] if t not in own_d[j]]) / len(DOCS[j]) for j in nonempty]
exp_mass = [math.fsum(w for t, w in DOCS[j].items() if t not in own_d[j]) / math.fsum(DOCS[j].values()) for j in nonempty]
own_dropped = [len([t for t in own_d[j] if t not in DOCS[j]]) / len(own_d[j]) for j in nonempty]
qexp_share = [len([t for t in QS[i] if t not in own_q[i]]) / len(QS[i]) for i in range(225)]
res['doc_expansion_share'] = N.fmean(exp_share)
res['doc_expansion_mass'] = N.fmean(exp_mass)
res['doc_own_dropped'] = N.fmean(own_dropped)
res['query_expansion_share'] = N.fmean(qexp_share)
print('abstracts: share of nonzero entries that are expansion', res['doc_expansion_share'], 'their share of weight',
      res['doc_expansion_mass'], '; share of own word pieces given weight 0', res['doc_own_dropped'])
print('queries: share of nonzero entries that are expansion', res['query_expansion_share'])

show('query 185 and abstract 856')
i185 = qids.index('185')
q185 = sorted(QS[i185].items(), key=lambda x: -x[1])
res['q185'] = [(vocab[t], w, t in own_q[i185]) for t, w in q185]
print('query 185:', len(q185), 'entries')
for t, w in q185[:25]:
    print('  ', vocab[t], round(w, 3), 'own' if t in own_q[i185] else 'EXPANSION')
j856 = doc_ids.index('856')
d856 = sorted(DOCS[j856].items(), key=lambda x: -x[1])
res['d856'] = [(vocab[t], w, t in own_d[j856]) for t, w in d856]
print('abstract 856:', len(d856), 'entries; top 25:')
for t, w in d856[:25]:
    print('  ', vocab[t], round(w, 3), 'own' if t in own_d[j856] else 'EXPANSION')
shared = sorted(((vocab[t], QS[i185][t], DOCS[j856][t], QS[i185][t] * DOCS[j856][t]) for t in QS[i185] if t in DOCS[j856]),
                key=lambda x: -x[3])
res['q185_d856_shared'] = shared
res['q185_d856_score'] = math.fsum(x[3] for x in shared)
print('shared entries of query 185 and abstract 856 (term, wq, wd, product):')
for s in shared:
    print('  ', s[0], round(s[1], 3), round(s[2], 3), round(s[3], 3))
print('score', res['q185_d856_score'])
r185 = runs['SPLADE'][i185]
res['q185_top10'] = r185[:10]
res['q185_ndcg'] = N.SR.ndcg_cran(r185, judged[i185])
print('query 185 top 10', r185[:10], 'nDCG@10', res['q185_ndcg'])

show('inference-time masking (lexical only) on the trained model')
variants = {
    'abstracts restricted to their own word pieces': (False, True),
    'queries restricted to their own word pieces': (True, False),
    'both restricted': (True, True),
}
for name, (mq, md) in variants.items():
    idx = defaultdict(list)
    for j, vec in enumerate(DOCS):
        for t, w in vec.items():
            if not md or t in own_d[j]:
                idx[t].append((j, w))
    rr = []
    for i in range(225):
        qv = {t: w for t, w in QS[i].items() if not mq or t in own_q[i]}
        rr.append(ranking(score_taat(qv, idx)[0]))
    mm = [N.measure(rr[i], judged[i]) for i in range(225)]
    p = N.paired([r['ndcg10'] for r in M['SPLADE']], [r['ndcg10'] for r in mm])
    p100 = N.paired([r['r100'] for r in M['SPLADE']], [r['r100'] for r in mm])
    res[f'mask_{name}'] = {'ndcg10': mean(mm), 'r100': mean(mm, 'r100'), 'p': p, 'p100': p100,
                           'postings': sum(len(v) for v in idx.values())}
    print(f'{name:48s} nDCG@10 {mean(mm):.4f} R@100 {mean(mm, "r100"):.4f}  diff {p["diff"]:+.4f} (p {p["p"]:.4f}); '
          f'R@100 diff {p100["diff"]:+.4f} (p {p100["p"]:.4f})')

# ---- FLOPS ----------------------------------------------------------------------------------------------
show('FLOPS: postings read = N * sum_j p_j^Q p_j^D exactly')
Nd = 1400
pD = {t: Fraction(len(p), Nd) for t, p in post.items()}
pQ = Counter()
for v in QS:
    for t in v:
        pQ[t] += 1
lhs = Fraction(sum(touched), 225)
rhs = Nd * sum((Fraction(c, 225) * pD.get(t, 0) for t, c in pQ.items()), Fraction(0))
assert lhs == rhs
res['flops_identity'] = float(lhs)
flops_pair = sum((Fraction(c, 225) * pD.get(t, 0) for t, c in pQ.items()), Fraction(0))
res['flops_per_pair'] = float(flops_pair)
# the same for BM25's index (distinct query terms)
pDb = {t: Fraction(len(p), Nd) for t, p in C.postings.items()}
pQb = Counter(t for q in qids for t in set(C.queries[q]) if t in C.postings)
flops_b = sum((Fraction(c, 225) * pDb[t] for t, c in pQb.items()), Fraction(0))
assert Nd * flops_b == Fraction(sum(bm25_touched_set), 225)
res['bm25_flops_per_pair'] = float(flops_b)
print('expected co-occurring entries per (query, abstract) pair: SPLADE', float(flops_pair), 'BM25', float(flops_b))
# Paria et al.'s per-row FLOPs with documents in both roles: sum_j p_j^2, and its floor c^2 / V for the same
# number of postings spread evenly over the vocabulary (Cauchy-Schwarz)
for name, pd, V in (('SPLADE', pD, tok.vocab_size), ('BM25', pDb, len(C.postings))):
    s2 = sum((p * p for p in pd.values()), Fraction(0))
    c = sum(pd.values(), Fraction(0))
    res[f'docdoc_{name}'] = {'sum_p2': float(s2), 'c': float(c), 'floor': float(c * c / V), 'V': V}
    print(name, 'sum_j p_j^2 =', float(s2), '; c = sum_j p_j =', float(c), '; floor c^2/V =', float(c * c / V), 'V', V)
# the regularizer as SPLADE trains it: sum_j (mean_d w_j(d))^2 over the collection, and the L1 alternative
abar = defaultdict(float)
for vec in DOCS:
    for t, w in vec.items():
        abar[t] += w / Nd
res['flops_reg_docs'] = math.fsum(a * a for a in abar.values())
res['l1_docs'] = math.fsum(abar.values())
top_terms = sorted(abar.items(), key=lambda x: -x[1])[:12]
res['top_mean_weight_terms'] = [(vocab[t], a, len(post[t])) for t, a in top_terms]
print('FLOPS regularizer over the abstracts', res['flops_reg_docs'], '; mean L1 norm', res['l1_docs'])
print('largest mean weights:', [(vocab[t], round(a, 3), len(post[t])) for t, a in top_terms])
dfs = sorted((len(p) for p in post.values()), reverse=True)
res['longest_lists'] = dfs[:5]
res['lists_over_half'] = sum(1 for x in dfs if x > Nd / 2)
print('longest postings lists', dfs[:5], '; lists longer than half the collection', res['lists_over_half'])

# ---- quantized impacts ------------------------------------------------------------------------------------
show('quantized impacts')
wmax = max(w for v in DOCS for w in v.values())
wqmax = max(w for v in QS for w in v.values())
res['wmax_doc'] = wmax
res['wmax_query'] = wqmax
# Document weights become integers (impacts): round(100 w) as DeepCT scales its weights, or 8 bits (0..255 over the
# largest weight) as uniCOIL stores them. Query weights stay exact; a score is sum_j w_j(q) * impact / scale.
exact = [score_taat(QS[i])[0] for i in range(225)]
for name, scale in (('round(100 w)', 100.0), ('8 bits', 255 / wmax)):
    idx = defaultdict(list)
    zeroed = 0
    for j, vec in enumerate(DOCS):
        for t, w in vec.items():
            v = min(255, round(w * scale)) if name == '8 bits' else round(w * scale)
            if v > 0:
                idx[t].append((j, v / scale))
            else:
                zeroed += 1
    worst = 0.0
    rr = []
    for i in range(225):
        sc = score_taat(QS[i], idx)[0]
        bound = math.fsum(QS[i].values()) / (2 * scale)          # |error| <= sum_j w_j(q) * (1 / (2 scale))
        err = float(np.abs(sc - exact[i]).max())
        assert err <= bound + 1e-9, (name, i, err, bound)
        worst = max(worst, err / bound)
        rr.append(ranking(sc))
    mm = [N.measure(rr[i], judged[i]) for i in range(225)]
    same10 = sum(1 for i in range(225) if rr[i][:10] == runs['SPLADE'][i][:10])
    res[f'quant_{name}'] = {'ndcg10': mean(mm), 'same_top10': same10, 'zeroed': zeroed, 'worst_share_of_bound': worst,
                            'scale': scale}
    print(f'{name:14s} nDCG@10 {mean(mm):.4f} identical top 10 for {same10} of 225 queries; postings rounded to 0: '
          f'{zeroed}; largest error / bound {worst:.3f}')
# Worked problem 5: query 185 and abstract 856 under round(100 w)
s_exact = math.fsum(QS[i185][t] * DOCS[j856][t] for t in QS[i185] if t in DOCS[j856])
s_q = math.fsum(QS[i185][t] * round(100 * DOCS[j856][t]) / 100 for t in QS[i185] if t in DOCS[j856])
res['wp5'] = {'exact': s_exact, 'rounded': s_q, 'bound': math.fsum(QS[i185].values()) / 200,
              'qsum': math.fsum(QS[i185].values())}
print('worked problem 5:', res['wp5'])
print('largest weight in an abstract', wmax, 'in a query', wqmax)

# ---- DeepCT's target on Cranfield: query term recall ----------------------------------------------------------
show('query term recall (DeepCT target) from the Cranfield judgments')
qd_rel = defaultdict(list)
for q in qids:
    for d, g in C.qrels[q].items():
        if g > 0:
            qd_rel[d].append(q)
d = '856'
Qd = qd_rel[d]
terms856 = sorted(set(C.docs[d]))
qtr = {t: Fraction(sum(1 for q in Qd if t in C.queries[q]), len(Qd)) for t in terms856}
res['qtr_856'] = {'queries': Qd, 'nonzero': sorted(((t, str(v)) for t, v in qtr.items() if v > 0), key=lambda x: -Fraction(x[1]))}
print('abstract 856 is relevant to queries', Qd)
print('terms with nonzero QTR:', res['qtr_856']['nonzero'])
print('terms of 856:', len(terms856), 'with QTR 0:', sum(1 for v in qtr.values() if v == 0))
res['qtr_856_zero'] = sum(1 for v in qtr.values() if v == 0)
res['qtr_856_terms'] = len(terms856)
res['docs_with_judgments'] = len(qd_rel)
print('abstracts relevant to at least one query', len(qd_rel), 'of 1,400')
show('worked problems')
# 1: query term recall of abstract 856 from the three queries that judge it relevant
for t in ('flutter', 'panel', 'experiment', 'studi', 'structur', 'mach'):
    print('  QTR', t, qtr.get(t))
assert qtr['flutter'] == Fraction(2, 3) and qtr['panel'] == Fraction(2, 3) and qtr['mach'] == 0
# 2: sum and max pooling on three positions and three vocabulary entries
logits = [[3, 1, -2], [0.5, 2, -1], [3, -0.5, 0]]
g = lambda x: math.log1p(max(x, 0.0))
sum_pool = [math.fsum(g(row[j]) for row in logits) for j in range(3)]
max_pool = [max(g(row[j]) for row in logits) for j in range(3)]
res['wp2'] = {'sum': sum_pool, 'max': max_pool}
print('  pooling: sum', [round(x, 3) for x in sum_pool], 'max', [round(x, 3) for x in max_pool])
# 3: the FLOPS identity on four documents and two queries
postings_toy = {'t1': {1, 2, 3, 4}, 't2': {1, 2}, 't3': {3}}
queries_toy = [{'t1', 't2'}, {'t2', 't3'}]
read = Fraction(sum(len(postings_toy[t]) for q in queries_toy for t in q), len(queries_toy))
pq = {t: Fraction(sum(1 for q in queries_toy if t in q), 2) for t in postings_toy}
pd = {t: Fraction(len(p), 4) for t, p in postings_toy.items()}
assert read == 4 * sum(pq[t] * pd[t] for t in postings_toy) == Fraction(9, 2)
# 4: same L1, different FLOPS
A = [Fraction(1), 0, 0, 0]
B = [Fraction(1, 4)] * 4
assert sum(A) == sum(B) == 1 and sum(x * x for x in A) == 1 and sum(x * x for x in B) == Fraction(1, 4)

show('page checks')
own185 = sum(1 for t in QS[i185] if t in own_q[i185])
print('query 185 entries', len(QS[i185]), 'of them own word pieces', own185, '; own pieces in all', len(own_q[i185]))
longest_term = max(post, key=lambda t: len(post[t]))
print('longest list:', vocab[longest_term], len(post[longest_term]))


def eq(value, shown, what=''):
    assert f'{value:,}' == shown, (what, value, shown)
    chk.text(shown, what)


eq(len(QS[i185]), '46', 'q185 entries'); eq(own185, '4', 'q185 own'); eq(len(own_q[i185]), '6'); eq(len(QS[i185]) - own185, '42'); eq(tok.vocab_size, '30,522')
eq(n_post, '229,434'); eq(len(post), '8,830'); eq(bm25_post, '95,362'); eq(len(C.postings), '4,803')
chk(res['doc_nnz'], '163.9'); chk(res['query_nnz'], '76.0'); chk(res['bm25_doc_terms'], '68.1')
chk(res['bm25_query_terms'], '11.4'); chk(res['touched_mean'], '23,148'); chk(res['bm25_touched_mean'], '2,071')
chk(n_post / bm25_post, '2.4'); chk(res['touched_mean'] / res['bm25_touched_mean'], '11.2')
chk(res['flops_per_pair'], '16.5'); chk(res['bm25_flops_per_pair'], '1.48')
assert res['lists_over_half'] == 25; chk.text('Twenty-five')
assert vocab[longest_term] == 'experiment'; eq(len(post[longest_term]), '1,238')
chk(res['docdoc_SPLADE']['sum_p2'], '28.5'); chk(res['docdoc_SPLADE']['floor'], '0.88')
chk(res['docdoc_BM25']['sum_p2'], '7.97'); chk(res['docdoc_BM25']['floor'], '0.97')
for name, key in (('BM25', 'BM25'), ('Dense', 'dense'), ('SPLADE', 'SPLADE')):
    row = res['main'][key]
    for m in ('ndcg10', 'r10', 'r100', 'r1000'):
        chk(row[m], N.half_up(row[m], 3), f'{key} {m}')
p = res['SPLADE_vs_BM25_ndcg10']
chk(p['diff'], '0.022'); chk(p['t'], '1.95'); chk(p['p'], '0.052'); chk(p['p_rand'], '0.053')
chk(p['lo'], '0.000'); chk(p['hi'], '0.045'); eq(p['wins'], '106'); eq(p['losses'], '87')
p = res['SPLADE_vs_BM25_r100']
chk(p['diff'], '0.037'); chk(p['t'], '3.68'); chk(p['p'], '0.0003'); eq(p['wins'], '66'); eq(p['losses'], '27')
chk(res['SPLADE_vs_dense_ndcg10']['diff'], '0.009'); chk(res['SPLADE_vs_dense_ndcg10']['p'], '0.49')
chk(res['SPLADE_vs_dense_r100']['diff'], '0.001'); chk(res['SPLADE_vs_dense_r100']['p'], '0.91')
for t, shown in (('flutter', '2.843'), ('panel', '2.377'), ('experimental', '1.378'), ('panels', '1.297'),
                 ('studies', '1.255'), ('experiment', '1.157'), ('study', '1.134'), ('inhibitor', '0.493'),
                 ('mutation', '0.407'), ('crash', '0.302'), ('tumor', '0.292')):
    chk(QS[i185][tok.convert_tokens_to_ids(t)], shown, t)
eq(len(DOCS[j856]), '204')
for t, shown in (('flutter', '2.68'), ('mach', '2.205'), ('panel', '1.977'), ('buckle', '1.726')):
    chk(DOCS[j856][tok.convert_tokens_to_ids(t)], shown, t)
assert tok.convert_tokens_to_ids('buckle') not in own_d[j856]
eq(len(shared), '32'); chk(res['q185_d856_score'], '22.56')
for name, shown in (('flutter', '7.62'), ('panel', '4.70'), ('panels', '1.79'), ('experimental', '1.70'),
                    ('studies', '1.42'), ('inhibitor', '0.149')):
    chk([s[3] for s in shared if s[0] == name][0], shown, name)
assert res['q185_top10'] == ['856', '857', '1008', '390', '766', '627', '658', '858', '948', '15']
chk(res['q185_ndcg'], '0.720')
chk(100 * res['doc_expansion_share'], '64.5'); chk(100 * res['doc_expansion_mass'], '37.4')
chk(100 * res['doc_own_dropped'], '35.9'); chk(100 * res['query_expansion_share'], '83.0')
assert res['empty_abstracts'] == ['471', '995']
for name, shown in (('abstracts restricted to their own word pieces', ('0.373', '0.018', '0.004', '0.757', '0.016', '0.006')),
                    ('queries restricted to their own word pieces', ('0.371', '0.020', '0.001', '0.753', '0.021', '0.013')),
                    ('both restricted', ('0.363', '0.027', '0.0004', '0.731', '0.043', '0.0001'))):
    r = res[f'mask_{name}']
    for v, s in zip((r['ndcg10'], -r['p']['diff'], r['p']['p'], r['r100'], -r['p100']['diff'], r['p100']['p']), shown):
        chk(v, s, name)
eq(res['quant_round(100 w)']['zeroed'], '2,329'); eq(res['quant_round(100 w)']['same_top10'], '196')
chk(res['quant_round(100 w)']['ndcg10'], '0.3895'); chk(res['main']['SPLADE']['ndcg10'], '0.3904')
eq(res['quant_8 bits']['same_top10'], '187'); chk(res['wmax_doc'], '3.248')
assert res['quant_8 bits']['worst_share_of_bound'] < 0.5 and res['quant_round(100 w)']['worst_share_of_bound'] < 0.5
assert res['qtr_856']['queries'] == ['2', '185', '191']
eq(res['qtr_856_terms'], '96'); eq(res['qtr_856_zero'], '91'); eq(res['docs_with_judgments'], '830')
eq(1400 - res['docs_with_judgments'], '570')
for v, s in zip(res['wp2']['sum'] + res['wp2']['max'], ('3.178', '1.792', '0', '1.386', '1.099', '0')):
    if s != '0':
        chk(v, s)
chk(res['wp5']['qsum'], '20.98'); chk(res['wp5']['bound'], '0.105'); chk(res['wp5']['exact'], '22.5632')
chk(res['wp5']['rounded'], '22.5614'); chk(res['wp5']['exact'] - res['wp5']['rounded'], '0.0018')
# Fix round (22 December 2026): numbers on the page that were printed above but not yet asserted.
chk(N.measure(runs['BM25'][i185], judged[i185])['ndcg10'], '0.807', 'q185 BM25 nDCG@10')
chk(N.measure(runs['dense'][i185], judged[i185])['ndcg10'], '0.290', 'q185 dense nDCG@10')
chk(res['quant_round(100 w)']['worst_share_of_bound'], '0.333'); chk(res['quant_8 bits']['worst_share_of_bound'], '0.342')
chk(res['quant_8 bits']['ndcg10'], '0.3895', '8-bit nDCG@10')
assert [len(DOCS[j]) for j in range(1400) if not own_d[j]] == [126, 126]; chk.text('126')
_q = {vocab[t]: w for t, w in QS[i185].items()}
_mid = ('wave', 'research', 'theory', 'model', 'test', 'technique', 'inhibitor', 'mutation', 'crash', 'tumor')
assert all(0.29 <= _q[t] <= 0.66 for t in _mid), {t: _q[t] for t in _mid}
for t in _mid + ('panels', 'experiment', 'study', 'experiments'):
    assert tok.convert_tokens_to_ids(t) not in own_q[i185], t       # expansion entries
    chk.text(f'*{t}*', t)
assert sorted(vocab[t] for t in own_q[i185] if t not in QS[i185]) == ['.', 'on']
chk.text('0.29 and 0.66')
assert [x[0] for x in res['d856'][4:10]] == ['rectangular', 'tunnel', 'stab', 'buckled', 'magnesium', 'brass']
for t in ('rectangular', 'tunnel', 'stab', 'buckled', 'magnesium', 'brass'):
    chk.text(f'*{t}*', t)
chk(DOCS[j856][tok.convert_tokens_to_ids('panels')], '1.383', 'panels in 856')
chk(100 * (res['wp5']['exact'] - res['wp5']['rounded']) / res['wp5']['bound'], '1.74', 'WP5 share of bound')
assert qtr['structur'] == Fraction(1, 3) and round(100 * qtr['flutter']) == 67 and round(100 * qtr['structur']) == 33
chk.text('= 67'); chk.text('= 33')
chk.done(SLUG)

res['per_query'] = {'SPLADE': [r['ndcg10'] for r in M['SPLADE']]}

DATA.mkdir(exist_ok=True)
OUT.write_text(json.dumps(res, indent=0, default=float) + '\n', encoding='utf-8')
print(f'\nwrote {OUT.name}; {time.perf_counter() - T0:.0f} s')
