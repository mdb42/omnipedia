"""hybrid-retrieval: lexical and dense retrieval combined, on Cranfield (full judgments) and on this site.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy, NLTK,
ir_datasets, PyTorch and sentence-transformers (only for the site part and the learned-model rows, which read the
caches of lsr_models.py). Deterministic except the seeded tests (randomization: 20,000 sign flips, seed 1;
bootstrap: 10,000 resamples, seed 20261113).

Cranfield part. BM25 (k1 1.2, b 0.75, the Cranfield analyzer of tools/experiments/cranfield) and the pair-trained dense
retriever of dense-passage-retrieval (all-MiniLM-L6-v2 at 1110a243..., cosine over all 1,400 abstracts). Both rankers score every abstract (BM25 gives 0 to an abstract with
no query term, which is its true score), so the fusions are computed over the whole collection with no missing
scores. Convex combination f = alpha * s_dense + (1 - alpha) * s_lex after per-query normalization (min-max or
z-score over the 1,400 abstracts, or none), analysed exactly with fusion.py: per-query step functions of nDCG@10
in alpha, the exact per-query oracle, the exact best alpha of a query set, and two-fold cross-validation on the
development/test split of comparing-ranking-models (cranexp: random.Random(7)). RRF (k = 60) and CombSUM/CombMNZ fuse the top-1,000
lists, as rank-fusion and dense-passage-retrieval do.

Site part (python hybrid-retrieval.py --site; slow the first time; hybrid_site.py): the pages of commit 5abda21,
rebuilt from git, through the ranker registry (tools/search/eval/rankers.py: baseline, dense-minilm, hybrid-rrf):
the judged topical comparison on the three rankers' pooled top 20s (evaluate.py's measures and bootstrap), known-item
ranks, J@10 and overlap of result lists.

Writes data/hybrid-retrieval.json. Set DENSE_DRAFT=1 to report mismatches with the page instead of stopping.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr2common as N  # noqa: E402
import fusion as F  # noqa: E402

SLUG = 'hybrid-retrieval'
DATA = HERE / 'data'
OUT = DATA / 'hybrid-retrieval.json'
chk = N.Checks()
res = {}
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title}')


C = N.cran()
doc_ids, query_ids, S = N.dense_scores()
qids = sorted(C.queries, key=int)
qrow = {q: i for i, q in enumerate(query_ids)}
drow = {d: i for i, d in enumerate(doc_ids)}
docnum = np.array([int(d) for d in doc_ids])
dev, test = N.SR.cran_split()
assert len(qids) == 225 and len(doc_ids) == 1400


def lex_vec(q):
    sc = N.bm25_scores(C.queries[q])
    v = np.zeros(len(doc_ids))
    for d, x in sc.items():
        v[drow[d]] = x
    return v


L = np.stack([lex_vec(q) for q in qids])          # 225 x 1400 BM25 scores (0 = no query term)
D = np.stack([S[qrow[q]] for q in qids])           # 225 x 1400 cosines
judged = [C.qrels[q] for q in qids]


def ranking(v):
    o = np.lexsort((docnum, -v))
    return [doc_ids[i] for i in o]


def bm25_list(i):   # BM25's own run: only abstracts with a query term, as cranexp.bm25 returns them
    return [doc_ids[j] for j in np.lexsort((docnum, -L[i])) if L[i, j] > 0]


runs = {'BM25': [bm25_list(i)[:1000] for i in range(225)],
        'dense': [ranking(D[i])[:1000] for i in range(225)]}
assert runs['BM25'][0] == C.bm25(C.queries[qids[0]])[:1000]


def rrf(lists, k=60, depth=1000):
    sc = {}
    for lst in lists:
        for r, d in enumerate(lst[:depth], 1):
            sc[d] = sc.get(d, 0.0) + 1.0 / (k + r)
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))][:depth]


def comb(lists_scores, mnz=False, depth=1000):
    """CombSUM / CombMNZ with each run's scores min-max normalized over the documents it retrieved."""
    tot, cnt = {}, {}
    for lst, sc in lists_scores:
        vals = [sc[d] for d in lst]
        lo, hi = min(vals), max(vals)
        for d in lst:
            tot[d] = tot.get(d, 0.0) + ((sc[d] - lo) / (hi - lo) if hi > lo else 0.0)
            cnt[d] = cnt.get(d, 0) + 1
    f = {d: tot[d] * (cnt[d] if mnz else 1) for d in tot}
    return [d for d, _ in sorted(f.items(), key=lambda x: (-x[1], int(x[0])))][:depth]


runs['RRF'] = [rrf([runs['BM25'][i], runs['dense'][i]]) for i in range(225)]
for name, mnz in (('CombSUM', False), ('CombMNZ', True)):
    runs[name] = [comb([(runs['BM25'][i], {d: L[i, drow[d]] for d in runs['BM25'][i]}),
                        (runs['dense'][i], {d: D[i, drow[d]] for d in runs['dense'][i]})], mnz)
                  for i in range(225)]
M = {name: [N.measure(runs[name][i], judged[i]) for i in range(225)] for name in runs}


def col(name, key='ndcg10', table=None):
    return [r[key] for r in (table or M)[name]]


show('Cranfield: single rankers and fixed fusions (all 225 queries)')
for name in runs:
    print(f'{name:9s}', ' '.join(f'{k} {N.fmean(col(name, k)):.4f}' for k in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')))
res['cran_fixed'] = {name: {k: N.fmean(col(name, k)) for k in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')} for name in runs}

# ---- normalizations and the exact convex combination ----------------------------------------------------
def norm(v, how):
    if how == 'minmax':
        lo, hi = v.min(), v.max()
        return (v - lo) / (hi - lo)
    if how == 'z':
        return (v - v.mean()) / v.std()
    return v


def ndcg_metric(i):
    jd = judged[i]
    return lambda top: N.SR.ndcg_cran([doc_ids[j] for j in top], jd, 10)


t = time.perf_counter()
STEPS, NCAND = {}, []
for how in ('minmax', 'z', 'raw'):
    st = []
    for i in range(225):
        l, s = norm(L[i], how), norm(D[i], how)
        st.append(F.steps(l, s, docnum, ndcg_metric(i), 10))
        if how == 'minmax':
            NCAND.append(len(F.candidates(l, s, 10)))
    STEPS[how] = st
print(f'\n(step functions: {time.perf_counter() - t:.0f} s)')
res['candidates'] = {'mean': N.fmean(NCAND), 'max': max(NCAND), 'min': min(NCAND)}
print('candidates for the top 10 per query: mean', N.fmean(NCAND), 'min', min(NCAND), 'max', max(NCAND))
nbp = [len(b) for b, _ in STEPS['minmax']]
print('breakpoints where nDCG@10 changes, per query: median', float(np.median(nbp)), 'max', max(nbp))
res['nbreak'] = {'median': float(np.median(nbp)), 'max': max(nbp), 'zero': sum(1 for x in nbp if x == 0)}

# endpoints agree with the single rankers
for i in range(225):
    assert F.endpoint(L[i], D[i], docnum, ndcg_metric(i), 0.0) == N.SR.ndcg_cran(ranking(L[i]), judged[i])
    assert F.endpoint(L[i], D[i], docnum, ndcg_metric(i), 1.0) == M['dense'][i]['ndcg10']
near0 = sum(1 for i in range(225) if F.value_at(STEPS['minmax'][i], 1e-9) != N.SR.ndcg_cran(ranking(L[i]), judged[i]))
near1 = sum(1 for i in range(225) if F.value_at(STEPS['minmax'][i], 1 - 1e-9) != M['dense'][i]['ndcg10'])
print('queries whose nDCG@10 just above alpha = 0 differs from BM25 alone (BM25 ties broken by the dense score):',
      near0, '; just below alpha = 1 from dense alone:', near1)
res['tie_break_queries'] = (near0, near1)

show('oracle (best alpha per query) under each normalization')
oracle = {}
for how in STEPS:
    oracle[how] = [float(v.max()) for _, v in STEPS[how]]
    print(how, N.fmean(oracle[how]))
for i in range(225):   # the lemma: the three normalizations reach the same per-query best value
    assert abs(oracle['minmax'][i] - oracle['z'][i]) < 1e-12 and abs(oracle['minmax'][i] - oracle['raw'][i]) < 1e-12
res['oracle'] = N.fmean(oracle['minmax'])
first_best = sum(1 for _, v in STEPS['minmax'] if v[0] == v.max())
last_best = sum(1 for _, v in STEPS['minmax'] if v[-1] == v.max())
flat = sum(1 for _, v in STEPS['minmax'] if len(v) == 1)
inner_only = sum(1 for _, v in STEPS['minmax'] if v.max() > max(v[0], v[-1]))
res['oracle_where'] = {'first_piece_best': first_best, 'last_piece_best': last_best, 'flat': flat,
                       'interior_strictly_better': inner_only}
print('queries whose best value is reached next to alpha = 0:', first_best, '; next to alpha = 1:', last_best,
      '; constant in alpha:', flat, '; only strictly inside:', inner_only)

show('mean nDCG@10 as a function of alpha (exact step function), all 225 queries')
curves = {}
for how in STEPS:
    curves[how] = F.mean_step(STEPS[how])
    lo, hi, v = F.best_interval(curves[how])
    print(f'{how:7s} best alpha in ({lo:.4f}, {hi:.4f}) -> {v:.4f}; pieces {len(curves[how][1])}')
    res[f'best_all_{how}'] = (lo, hi, v)
grid = np.round(np.arange(0, 1.0001, 0.05), 2)
res['grid'] = {how: [F.value_at(curves[how], a) if 0 < a < 1 else None for a in grid] for how in curves}
fine = np.arange(1, 1000) / 1000
res['fine'] = {'alpha': fine.tolist(), **{how: [F.value_at(curves[how], a) for a in fine] for how in ('minmax', 'z')}}
for how in curves:
    print(how, ' '.join(f'{a:.2f}:{F.value_at(curves[how], a):.3f}' for a in grid if 0 < a < 1))

show('two-fold cross-validation of alpha on the development/test split')
pos = {q: i for i, q in enumerate(qids)}
cv = {}
for how in STEPS:
    per = [None] * 225
    chosen = {}
    for train, held in ((dev, test), (test, dev)):
        st = F.mean_step([STEPS[how][pos[q]] for q in train])
        lo, hi, v = F.best_interval(st)
        a = (lo + hi) / 2
        chosen['dev' if train is dev else 'test'] = (lo, hi, a, v)
        for q in held:
            per[pos[q]] = F.value_at(STEPS[how][pos[q]], a)
    cv[how] = per
    print(how, 'alpha from dev', chosen['dev'], 'from test', chosen['test'], 'cv mean', N.fmean(per))
    res[f'cv_{how}'] = {'alpha': chosen, 'mean': N.fmean(per)}

show('paired comparisons (nDCG@10, 225 queries)')
base = col('BM25')
for name, vals in (('dense', col('dense')), ('RRF', col('RRF')), ('CombSUM', col('CombSUM')),
                   ('CombMNZ', col('CombMNZ')), ('convex min-max, CV', cv['minmax']), ('convex z, CV', cv['z']),
                   ('convex raw, CV', cv['raw'])):
    p = N.paired(base, vals)
    print(f'{name:20s} vs BM25: diff {p["diff"]:+.4f} t {p["t"]:.2f} p {p["p"]:.4f} rand {p["p_rand"]:.4f} '
          f'[{p["lo"]:+.4f}, {p["hi"]:+.4f}] +{p["wins"]} -{p["losses"]}')
    res[f'vsBM25_{name}'] = p
p = N.paired(col('RRF'), cv['minmax'])
print('convex min-max CV vs RRF:', p)
res['cv_vs_rrf'] = p
p = N.paired(col('dense'), col('RRF'))
res['rrf_vs_dense'] = p
print('RRF vs dense:', p)

show('RRF constant')
for k in (0, 1, 10, 30, 60, 100, 1000):
    v = N.fmean([N.SR.ndcg_cran(rrf([runs['BM25'][i], runs['dense'][i]], k=k), judged[i]) for i in range(225)])
    res[f'rrf_k{k}'] = v
    print(k, round(v, 4))

show('overlap of the two lists')
ov10 = [len(set(runs['BM25'][i][:10]) & set(runs['dense'][i][:10])) for i in range(225)]
jac100 = [len(set(runs['BM25'][i][:100]) & set(runs['dense'][i][:100])) /
          len(set(runs['BM25'][i][:100]) | set(runs['dense'][i][:100])) for i in range(225)]
res['overlap10'] = N.fmean(ov10)
res['jaccard100'] = N.fmean(jac100)
res['overlap10_zero'] = sum(1 for x in ov10 if x == 0)
print('mean shared in top 10', N.fmean(ov10), 'queries with none shared', res['overlap10_zero'], 'mean Jaccard top 100', N.fmean(jac100))
c_r = n1_r = n2_r = c_n = n1_n = n2_n = 0
both = only_l = only_d = neither = 0
for i in range(225):
    rel = {d for d, g in judged[i].items() if g > 0}
    A, B = set(runs['BM25'][i][:100]), set(runs['dense'][i][:100])
    c_r += len(A & B & rel); n1_r += len(A & rel); n2_r += len(B & rel)
    c_n += len((A & B) - rel); n1_n += len(A - rel); n2_n += len(B - rel)
    both += len(A & B & rel); only_l += len((A - B) & rel); only_d += len((B - A) & rel); neither += len(rel - A - B)
res['lee_rel'] = 2 * c_r / (n1_r + n2_r)
res['lee_nonrel'] = 2 * c_n / (n1_n + n2_n)
res['relpairs'] = {'both': both, 'only_bm25': only_l, 'only_dense': only_d, 'neither': neither}
print('Lee overlap top 100: relevant', res['lee_rel'], 'nonrelevant', res['lee_nonrel'])
print('relevant pairs in top 100s:', res['relpairs'])
union100 = N.fmean([len((set(runs['BM25'][i][:100]) | set(runs['dense'][i][:100])) &
                        {d for d, g in judged[i].items() if g > 0}) / len([1 for g in judged[i].values() if g > 0])
                    for i in range(225)])
res['union100_recall'] = union100
print('recall of the union of the two top 100s', union100, '; fused RRF recall@100', N.fmean(col('RRF', 'r100')))

show('query 185')
i185 = qids.index('185')
st = STEPS['minmax'][i185]
print('nDCG@10 pieces', len(st[1]), 'values', [round(float(v), 4) for v in st[1]], 'breaks', [round(float(b), 4) for b in st[0]])
print('BM25 top 10', runs['BM25'][i185][:10])
print('dense top 10', runs['dense'][i185][:10])
print('RRF top 10', runs['RRF'][i185][:10], N.SR.ndcg_cran(runs['RRF'][i185], judged[i185]))
res['q185'] = {'steps': [[float(b) for b in st[0]], [float(v) for v in st[1]]],
               'bm25': runs['BM25'][i185][:10], 'dense': runs['dense'][i185][:10], 'rrf': runs['RRF'][i185][:10]}

show('worked problems')
from fractions import Fraction as Fr
pts = {'a': (Fr(1), Fr(1, 5)), 'b': (Fr(3, 5), Fr(7, 10)), 'c': (Fr(3, 10), Fr(1)), 'd': (Fr(1, 2), Fr(2, 5))}
cross = {}
names = sorted(pts)
for x in range(4):
    for y in range(x + 1, 4):
        (lu, su), (lv, sv) = pts[names[x]], pts[names[y]]
        den = (su - lu) - (sv - lv)
        if den != 0:
            a = (lv - lu) / den
            if 0 < a < 1:
                cross[names[x] + names[y]] = a
print('Problem 1 crossings', {k: str(v) for k, v in sorted(cross.items(), key=lambda kv: kv[1])})
assert cross == {'ab': Fr(4, 9), 'ac': Fr(7, 15), 'bc': Fr(1, 2), 'ad': Fr(5, 7), 'cd': Fr(1, 4)}
edges = [Fr(0)] + sorted(cross.values()) + [Fr(1)]
orders = []
for lo, hi in zip(edges, edges[1:]):
    m = (lo + hi) / 2
    orders.append(''.join(sorted(names, key=lambda n: -(m * pts[n][1] + (1 - m) * pts[n][0]))))
print('orders', orders)
assert orders == ['abdc', 'abcd', 'bacd', 'bcad', 'cbad', 'cbda']
dom = {n: sum(1 for o in names if pts[o][0] > pts[n][0] and pts[o][1] > pts[n][1]) for n in names}
assert dom == {'a': 0, 'b': 0, 'c': 0, 'd': 1}
# Problem 2: query 185's score ranges
lmax, lmin = float(L[i185].max()), float(L[i185].min())
smax, smin = float(D[i185].max()), float(D[i185].min())
beta = (lmax - lmin) / ((lmax - lmin) + (smax - smin))
res['q185_ranges'] = (lmin, lmax, smin, smax, beta)
print('query 185: BM25 range', lmin, lmax, '; cosine range', smin, smax, '; beta', beta, '; ratio', (lmax - lmin) / (smax - smin))
# Problem 4: ranks of four abstracts in the two lists, RRF values
rk = {d: (runs['BM25'][i185].index(d) + 1, runs['dense'][i185].index(d) + 1) for d in ('856', '658', '857', '864', '766')}
res['q185_ranks'] = rk
print('ranks (BM25, dense):', rk, {d: 1 / (60 + a) + 1 / (60 + b) for d, (a, b) in rk.items()})
print('RRF position of 766:', runs['RRF'][i185].index('766') + 1)

show('page checks (Cranfield)')


def eq(value, shown, what=''):
    assert f'{value:,}' == shown, (what, value, shown)
    chk.text(shown, what)


chk(res['overlap10'], '4.23'); eq(res['overlap10_zero'], '2'); chk(res['jaccard100'], '0.306')
chk(res['lee_rel'], '0.870'); chk(res['lee_nonrel'], '0.433')
rp = res['relpairs']
eq(sum(rp.values()), '1,612'); eq(rp['both'], '999'); eq(rp['only_bm25'], '115'); eq(rp['only_dense'], '183')
eq(rp['neither'], '315')
assert runs['BM25'][i185][:10] == ['856', '857', '766', '390', '858', '1008', '658', '864', '859', '391']
assert runs['dense'][i185][:10] == ['658', '864', '856', '1008', '878', '857', '390', '627', '948', '391']
rel185 = {d for d, g in judged[i185].items() if g > 0}
only_b = [d for d in runs['BM25'][i185][:10] if d not in runs['dense'][i185][:10]]
only_d = [d for d in runs['dense'][i185][:10] if d not in runs['BM25'][i185][:10]]
assert only_b == ['766', '858', '859'] and only_d == ['878', '627', '948'] and all(d in rel185 for d in only_b)
assert not [d for d in only_d if d in rel185]
assert sum(1 for d in runs['BM25'][i185][:10] if d in rel185) == 6
assert sum(1 for d in runs['dense'][i185][:10] if d in rel185) == 3
assert sum(1 for d in runs['RRF'][i185][:10] if d in rel185) == 4
chk(N.SR.ndcg_cran(runs['RRF'][i185], judged[i185]), '0.521')
chk(res['oracle'], '0.487')
for how, shown in (('minmax', '0.420'), ('z', '0.421'), ('raw', '0.418')):
    chk(res[f'best_all_{how}'][2], shown, how)
chk(res['candidates']['mean'], '22.6'); eq(res['candidates']['min'], '12'); eq(res['candidates']['max'], '43')
eq(int(res['nbreak']['median']), '12'); eq(res['nbreak']['max'], '49'); eq(len(curves['minmax'][1]), '3,113')
q185s = res['q185']['steps']
eq(len(q185s[1]), '26'); chk(q185s[1][0], '0.807'); chk(q185s[0][0], '0.006'); chk(q185s[1][-1], '0.290')
chk(q185s[0][-1], '0.989'); chk(q185s[1][13], '0.582'); chk(q185s[0][13], '0.564')
chk(res['cv_minmax']['alpha']['dev'][2], '0.677'); chk(res['cv_minmax']['alpha']['test'][2], '0.759')
chk(res['cv_minmax']['alpha']['dev'][3], '0.448'); chk(res['cv_minmax']['alpha']['test'][3], '0.397')
for name, key in (('BM25', 'BM25'), ('dense', 'dense'), ('RRF', 'RRF'), ('CombSUM', 'CombSUM'), ('CombMNZ', 'CombMNZ')):
    for m in ('ndcg10', 'r10', 'r100', 'r1000'):
        chk(res['cran_fixed'][key][m], N.half_up(res['cran_fixed'][key][m], 3), f'{key} {m}')
chk(res['cv_minmax']['mean'], '0.415'); chk(res['cv_z']['mean'], '0.416'); chk(res['cv_raw']['mean'], '0.414')
for name, shown in (('RRF', ('0.051', '5.59', '0.033', '0.068', '131', '58')),
                    ('CombSUM', ('0.050', '6.29', '0.034', '0.065', '133', '53')),
                    ('convex min-max, CV', ('0.047', '4.99', '0.029', '0.066', '131', '62')),
                    ('convex z, CV', ('0.048', '5.14', '0.029', '0.066', '126', '64'))):
    p = res[f'vsBM25_{name}']
    for v, s in zip((p['diff'], p['t'], p['lo'], p['hi']), shown[:4]):
        chk(v, s, name)
    eq(p['wins'], shown[4]); eq(p['losses'], shown[5])
    assert p['p_rand'] == (0 + 1) / (20000 + 1) and p['p'] < 0.0001   # no flip reached the observed mean (b = 0)
chk(res['rrf_vs_dense']['diff'], '0.037'); chk(res['rrf_vs_dense']['t'], '4.17')
p = res['cv_vs_rrf']
chk(-p['diff'], '0.003'); chk(p['t'], '-0.69'); chk(p['p'], '0.49'); eq(p['wins'], '72'); eq(p['losses'], '85')
for k, shown in ((0, '0.404'), (1, '0.404'), (10, '0.419'), (30, '0.417'), (60, '0.419'), (100, '0.419'), (1000, '0.417')):
    chk(res[f'rrf_k{k}'], shown, f'k {k}')
ow = res['oracle_where']
eq(ow['first_piece_best'], '54'); eq(ow['last_piece_best'], '63'); eq(ow['flat'], '17'); eq(ow['interior_strictly_better'], '125')
assert ow['first_piece_best'] + ow['last_piece_best'] - ow['flat'] + ow['interior_strictly_better'] == 225
chk(res['union100_recall'], '0.834')
lmin, lmax, smin, smax, beta = res['q185_ranges']
assert lmin == 0
chk(lmax, '18.038'); chk(smin, '-0.087'); chk(smax, '0.773'); chk(round(smax, 3) - round(smin, 3), '0.860')
chk(18.038 / (18.038 + 0.860), '0.954'); chk(beta, '0.954'); chk((lmax - lmin) / (smax - smin), '21')
rk = res['q185_ranks']
assert rk == {'856': (1, 3), '658': (7, 1), '857': (2, 6), '864': (8, 2), '766': (3, 11)}
for d, shown in (('856', '0.03227'), ('658', '0.03132'), ('857', '0.03128'), ('864', '0.03083'), ('766', '0.02996')):
    chk(1 / (60 + rk[d][0]) + 1 / (60 + rk[d][1]), shown, d)
assert runs['RRF'][i185][:4] == ['856', '658', '857', '864'] and runs['RRF'][i185].index('766') == 6
chk(N.fmean(col('BM25', 'r100')), '0.737')
# review fixes: the range of BM25 scores over queries, the cross-validated weights, query 185's pieces
chk(float(np.median(L.max(axis=1))), '24.2'); chk(lmax, '18.0')
for how, (d, t) in (('z', ('0.774', '0.584')), ('raw', ('0.987', '0.971'))):
    chk(res[f'cv_{how}']['alpha']['dev'][2], d); chk(res[f'cv_{how}']['alpha']['test'][2], t)
a = res['cv_minmax']['alpha']
chk(a['dev'][0], '0.676'); chk(a['dev'][1], '0.678'); chk(a['test'][0], '0.758'); chk(a['test'][1], '0.759')
chk(q185s[0][12], '0.520'); chk(q185s[1][5], '0.690'); chk(q185s[1][6], '0.704'); chk(q185s[0][5], '0.149')
assert q185s[1][5] < q185s[1][6]
for p_ in (res['vsBM25_RRF'], res['vsBM25_CombSUM'], res['vsBM25_convex min-max, CV'], res['vsBM25_convex z, CV']):
    assert p_['p'] < 1e-5

res['per_query'] = {'BM25': col('BM25'), 'dense': col('dense'), 'RRF': col('RRF'), 'cv_minmax': cv['minmax'],
                    'oracle': oracle['minmax']}

if '--site' in sys.argv:
    exec((HERE / 'hybrid_site.py').read_text(encoding='utf-8'))

# ---- fix-round checks (appended; earlier output lines unchanged) -----------------------------------------
show('page checks (fix round)')
p = res['cv_vs_rrf']
chk(p['lo'], '-0.013', 'CV min-max minus RRF, lower'); chk(p['hi'], '0.006', 'CV min-max minus RRF, upper')
p = res['rrf_vs_dense']
eq(p['wins'], '124'); eq(p['losses'], '68')
p = res['vsBM25_dense']
chk(p['diff'], '0.014', 'dense minus BM25'); chk(p['t'], '1.01', 'dense minus BM25, t')
rrf185 = runs['RRF'][i185][:10]
assert rrf185 == ['856', '658', '857', '864', '1008', '390', '766', '948', '391', '627']
b185, d185 = runs['BM25'][i185][:10], runs['dense'][i185][:10]
shared_nonrel = {d for d in b185 if d in d185 and d not in rel185}
assert shared_nonrel == {'390', '391', '658', '864'}
assert [d for d in rrf185 if d not in b185] == ['948', '627'] and not ({'858', '859'} & set(rrf185))
assert b185.index('864') == 7 and rrf185.index('864') == 3 and b185.index('658') == 6 and rrf185.index('658') == 1
assert b185.index('858') == 4 and b185.index('859') == 8
print('CV min-max minus RRF interval', round(res['cv_vs_rrf']['lo'], 4), round(res['cv_vs_rrf']['hi'], 4),
      '; RRF vs dense +%d -%d' % (res['rrf_vs_dense']['wins'], res['rrf_vs_dense']['losses']),
      '; query 185 shared nonrelevant', sorted(shared_nonrel, key=int))
if '--site' in sys.argv:
    v = res['site']['judged']['hybrid-rrf - baseline nDCG@10 all'][3]
    assert abs(v - 5 / 10000) < 1e-12
    chk(v, '0.0005', 'share of resamples with hybrid minus baseline not positive')
    print('hybrid-rrf minus baseline, nDCG@10 all: share of resamples not positive', v)

# ---- cross-page checks (appended; one new output line): numbers computed here that another page prints ------
def _cross(slug, strings):
    text = (N.SR.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_b185, _d185 = (N.SR.ndcg_cran(runs[k][i185], judged[i185]) for k in ('BM25', 'dense'))
_n = _cross('cross-encoder-reranking', ['its reciprocal rank fusion of BM25 and the bi-encoder reached an nDCG@10 of '
                                        f"{N.half_up(res['cran_fixed']['RRF']['ndcg10'])}"])
_n += _cross('late-interaction-and-colbert', [f'against {N.half_up(_b185)} for BM25 and {N.half_up(_d185)} for the dense retriever'])
print(f'cross-page checks passed: {_n}')
chk.done(SLUG)
DATA.mkdir(exist_ok=True)
if OUT.exists() and '--site' not in sys.argv:
    old = json.loads(OUT.read_text(encoding='utf-8'))
    if 'site' in old:
        res['site'] = old['site']
OUT.write_text(json.dumps(res, indent=0, default=float) + '\n', encoding='utf-8')
print(f'\nwrote {OUT.name}; {time.perf_counter() - T0:.0f} s')
