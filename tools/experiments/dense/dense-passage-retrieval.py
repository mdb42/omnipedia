"""Numbers for the library article dense-passage-retrieval.

A pretrained bi-encoder used as a dense retriever, against the lexical rankers the site already has.

1. Arithmetic on the figures of Karpukhin et al. (2020), as read from the paper: index size, pairs per
   batch, differences in Table 2.
2. Cranfield (1,400 abstracts, 225 queries): BM25 of tools/experiments/cranfield/cranexp.py against the
   dense retriever (cosine of the pinned model's vectors, exhaustive search). nDCG@10, recall@k,
   success@k, paired tests by the methods of the significance-testing article
   (tools/experiments/cranfield/significance.py): paired t, sign, Wilcoxon, randomization, bootstrap.
   Query 185 traced. Truncation at 256 against 512 word pieces. Reciprocal rank fusion of the two lists.
3. This site (11,264 passages of 679 pages, 60 topical queries with graded judgments, 200 known-item
   queries): BM25F (app/search.py, the live ranker) against the dense retriever with each page scored
   by its best passage, and their fusion. The judged pages are the live ranker's own top 20 (pool.tsv), so
   the topical numbers cannot rank the systems; the script also counts what a three-ranker pool would add. nDCG@10, R@20, J@10; the same on lists restricted to judged pages; paired tests;
   known-item MRR and success@k; truncation; exhaustive search time.
4. Worked problems.

Deterministic except for the seeded randomization and bootstrap (30 seeds, median) and the timings,
which are printed and not asserted. Every number shown on the page is asserted here, and the last line
checks that each appears on the page. Writes data/dense-passage-retrieval.json (per-query values, for
the figure script tools/figures/dense-passage-retrieval.py and for other articles of the unit).

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy,
ir_datasets, NLTK, and the vectors cached by encode.py (run encode.py first; with a warm cache this
script loads no model except to count word pieces). Run from this directory. About 2 minutes.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import json  # noqa: E402
import math
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode  # noqa: E402
import siteruns as R  # noqa: E402

chk = R.Checks()
out = {}
T0 = time.perf_counter()


def tex(n):
    """A whole number as the page writes it inside mathematics: 64{,}559{,}075{,}328."""
    return f'{n:,}'.replace(',', '{,}')


def show(title):
    print(f'\n== {title} ==')


def mean(xs):
    return R.fmean(xs)


def sd(xs):
    m = mean(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def paired_tests(a, b, label):
    """Every paired test of the significance-testing article on b - a. Returns a dict; prints it."""
    d = [y - x for x, y in zip(a, b)]
    n = len(d)
    dbar, s = mean(d), sd(d)
    se = s / math.sqrt(n)
    t = dbar / se
    p_t = 2 * stats.t.sf(abs(t), n - 1)
    tcrit = stats.t.ppf(0.975, n - 1)
    wins, losses = sum(x > 0 for x in d), sum(x < 0 for x in d)
    p_sign = stats.binomtest(wins, wins + losses, 0.5).pvalue
    nz = [x for x in d if x != 0]
    p_wil = stats.wilcoxon(nz).pvalue
    x = np.asarray(d)
    p_rand, lo, hi = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed)
        signs = rng.choice((-1.0, 1.0), size=(20_000, n))
        # Monte Carlo p-value (b + 1)/(B + 1), the observed assignment counted as a sample (permutation-tests, Theorem 6)
        p_rand.append((int((np.abs(signs @ x) >= abs(x.sum()) - 1e-9).sum()) + 1) / (20_000 + 1))
        rng = np.random.default_rng(seed)
        means = x[rng.integers(0, n, size=(20_000, n))].mean(axis=1)
        lo.append(float(np.quantile(means, 0.025)))
        hi.append(float(np.quantile(means, 0.975)))
    res = {'n': n, 'mean_a': mean(a), 'mean_b': mean(b), 'dbar': dbar, 's_d': s, 'se': se, 't': t, 'df': n - 1,
           'p_t': p_t, 't_ci': [dbar - tcrit * se, dbar + tcrit * se], 'wins': wins, 'losses': losses,
           'ties': n - wins - losses, 'p_sign': p_sign, 'p_wilcoxon': p_wil,
           'p_rand': float(np.median(p_rand)), 'p_rand_range': [min(p_rand), max(p_rand)],
           'boot_ci': [float(np.median(lo)), float(np.median(hi))]}
    print(f'   {label}: mean {res["mean_a"]:.4f} -> {res["mean_b"]:.4f}, diff {dbar:+.4f}, s_d {s:.4f}, '
          f't({n - 1}) = {t:.3f}, p_t {p_t:.4f}, t CI [{res["t_ci"][0]:.4f}, {res["t_ci"][1]:.4f}], '
          f'wins/losses/ties {wins}/{losses}/{res["ties"]}, p_sign {p_sign:.4f}, p_wil {p_wil:.4f}, '
          f'p_rand {res["p_rand"]:.4f} (range {min(p_rand):.4f}-{max(p_rand):.4f}), '
          f'boot CI [{res["boot_ci"][0]:.4f}, {res["boot_ci"][1]:.4f}]')
    return res


# ---- 1. The paper's figures -------------------------------------------------------------------------------
show('1. Karpukhin et al. (2020): arithmetic on figures read from the paper')
M_WIKI, D_BERT = 21_015_324, 768                    # Section 4.1; Section 3.1
bytes_wiki = M_WIKI * D_BERT * 4
assert bytes_wiki == 64_559_075_328
chk.text(tex(bytes_wiki), 'bytes of 21,015,324 float32 vectors of 768 dimensions')
chk(Fraction(bytes_wiki, 10 ** 9), '64.6', 'the same in gigabytes')
chk(Fraction(bytes_wiki, 2 ** 30), '60.1', 'the same in gibibytes')
B = 128
assert B * 2 * B == 32_768
chk.text(tex(32_768), 'pairs scored with one BM25 negative per question (128 x 256)')
chk(B - 1 + B, '255', 'negatives per question: 127 gold of other questions + 128 BM25 negatives')
T2 = {  # Table 2, top-20 then top-100: NQ, TriviaQA, WQ, TREC, SQuAD
    'BM25': ([59.1, 66.9, 55.0, 70.9, 68.8], [73.7, 76.7, 71.1, 84.1, 80.0]),
    'Single DPR': ([78.4, 79.4, 73.2, 79.8, 63.2], [85.4, 85.0, 81.4, 89.1, 77.2]),
    'Single BM25+DPR': ([76.6, 79.8, 71.0, 85.2, 71.5], [83.8, 84.5, 80.5, 92.7, 81.3]),
    'Multi DPR': ([79.4, 78.8, 75.0, 89.1, 51.6], [86.0, 84.7, 82.9, 93.9, 67.6]),
    'Multi BM25+DPR': ([78.0, 79.9, 74.7, 88.5, 66.2], [83.9, 84.4, 82.3, 94.1, 78.6]),
}
d20 = [Fraction(str(a)) - Fraction(str(b)) for a, b in zip(T2['Single DPR'][0], T2['BM25'][0])]
for name, v, s in zip(['NQ', 'TriviaQA', 'WQ', 'TREC', 'SQuAD'], d20, ['19.3', '12.5', '18.2', '8.9', '5.6']):
    chk(abs(v), s, f'Table 2 top-20, single-dataset DPR minus BM25, {name}')
d100 = [Fraction(str(a)) - Fraction(str(b)) for a, b in zip(T2['Single DPR'][1], T2['BM25'][1])]
for name, v, s in zip(['NQ', 'TriviaQA', 'WQ', 'TREC', 'SQuAD'], d100, ['11.7', '8.3', '10.3', '5.0', '2.8']):
    chk(abs(v), s, f'Table 2 top-100, single-dataset DPR minus BM25, {name}')
dc = [Fraction(str(a)) - Fraction(str(b)) for a, b in zip(T2['Single BM25+DPR'][0], T2['Single DPR'][0])]
assert [str(x) for x in dc] == ['-9/5', '2/5', '-11/5', '27/5', '83/10']      # -1.8, 0.4, -2.2, 5.4, 8.3
for v in ('1.8', '2.2', '0.4', '5.4', '8.3', '41.5', '32.6', '33.3', '29.8', '38.1'):
    chk.text(v)
assert d20[4] < 0 and d100[4] < 0            # SQuAD: DPR below BM25
chk(Fraction('55.8') - Fraction('51.1'), '4.7', 'Table 3 top-5: 127 in-batch negatives against 7')
chk(Fraction('65.0') - Fraction('52.1'), '12.9', 'Table 3 top-5: one BM25 negative added at batch 32')
filt = {'NQ': (79_168, 58_880), 'TriviaQA': (78_785, 60_413), 'WQ': (3_417, 2_474), 'TREC': (1_353, 1_125),
        'SQuAD': (78_713, 70_096)}
chk(Fraction(100 * filt['NQ'][1], filt['NQ'][0]), '74.4', 'share of NQ training questions kept')

# ---- 2. Cranfield --------------------------------------------------------------------------------------------
show('2. Cranfield: BM25 against the dense retriever')
C = R.cran()
cv = encode.cranfield_vectors()
qids = sorted(C.queries, key=int)
qrow = {q: i for i, q in enumerate(cv['query_ids'])}
doc_ids = cv['doc_ids']
chk(len(doc_ids), '1,400', 'Cranfield documents')
chk(len(qids), '225', 'Cranfield queries')
chk(encode.DIM, '384', 'dimensions')
norms = np.linalg.norm(cv['docs'], axis=1)
assert abs(norms.min() - 1) < 1e-5 and abs(norms.max() - 1) < 1e-5

KS = (10, 20, 100, 1000)


def dense_rank(q, vec=cv):
    s = vec['docs'] @ vec['queries'][qrow[q]]
    order = np.argsort(-s, kind='stable')           # ties (none occur) fall to the smaller document number
    return [doc_ids[i] for i in order], s


def measure(rank, judged):
    row = {'ndcg10': R.ndcg_cran(rank, judged, 10), 'ap': C.ap(rank[:1000], judged)}
    for k in KS:
        row[f'r{k}'] = R.recall_cran(rank, judged, k)
    rel = {d for d, g in judged.items() if g > 0}
    for k in (1, 5, 20, 100):
        row[f's{k}'] = float(bool(rel & set(rank[:k])))
    return row


runs = {'BM25': {q: C.bm25(C.queries[q])[:1000] for q in qids},
        'dense': {q: dense_rank(q)[0][:1000] for q in qids}}


def rrf(lists, k=60, depth=1000):
    sc = {}
    for lst in lists:
        for r, d in enumerate(lst[:depth], 1):
            sc[d] = sc.get(d, 0.0) + 1.0 / (k + r)
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))][:depth]


runs['RRF'] = {q: rrf([runs['BM25'][q], runs['dense'][q]]) for q in qids}
cm = {name: [measure(runs[name][q], C.qrels[q]) for q in qids] for name in runs}


def col(name, key, table=None):
    return [r[key] for r in (table or cm)[name]]


print(f'   {"":10s} nDCG@10   MAP    R@10    R@20    R@100   R@1000   S@1    S@5    S@20   S@100')
for name in runs:
    print(f'   {name:10s} ' + '  '.join(f'{mean(col(name, k)):.4f}' for k in
                                         ('ndcg10', 'ap', 'r10', 'r20', 'r100', 'r1000', 's1', 's5', 's20', 's100')))
shown = {'BM25': {'ndcg10': '0.368', 'r10': '0.397', 'r20': '0.503', 'r100': '0.737', 'r1000': '0.952',
                  's1': '0.324', 's5': '0.769', 's20': '0.911', 's100': '0.969'},
         'dense': {'ndcg10': '0.382', 'r10': '0.416', 'r20': '0.530', 'r100': '0.772', 'r1000': '0.989',
                   's1': '0.351', 's5': '0.791', 's20': '0.916', 's100': '0.978'},
         'RRF': {'ndcg10': '0.419', 'r10': '0.455', 'r20': '0.576', 'r100': '0.789', 'r1000': '0.989',
                 's1': '0.378', 's5': '0.822', 's20': '0.947', 's100': '0.973'}}
for name, vals in shown.items():
    for k, s in vals.items():
        chk(mean(col(name, k)), s, f'Cranfield {name} {k}')
empty = sum(1 for q in qids if len(runs['BM25'][q]) < 1000)
print('   BM25 lists shorter than 1000:', empty, '; median BM25 list length',
      int(np.median([len(C.bm25(C.queries[q])) for q in qids])))
chk(empty, '102', 'queries for which BM25 returns fewer than 1,000 abstracts')
tests = {}
for key, label in (('ndcg10', 'nDCG@10'), ('r100', 'recall@100'), ('r1000', 'recall@1000')):
    tests[key] = paired_tests(col('BM25', key), col('dense', key), f'dense - BM25, {label}')
tests['rrf_ndcg10'] = paired_tests(col('BM25', 'ndcg10'), col('RRF', 'ndcg10'), 'RRF - BM25, nDCG@10')
tests['rrf_dense_ndcg10'] = paired_tests(col('dense', 'ndcg10'), col('RRF', 'ndcg10'), 'RRF - dense, nDCG@10')
t = tests['ndcg10']
chk(t['dbar'], '0.014', 'Cranfield nDCG@10 difference')
chk(t['s_d'], '0.202', 'its standard deviation')
chk(t['se'], '0.0135', 'its standard error')
chk(t['t'], '1.01', 't')
chk(t['p_t'], '0.31', 'p of t')
chk(t['t_ci'][0], '-0.013', 't CI low')
chk(t['t_ci'][1], '0.040', 't CI high')
chk(t['wins'], '107', 'wins')
chk(t['losses'], '98', 'losses')
chk(t['ties'], '20', 'ties')
chk(t['p_sign'], '0.58', 'sign test p')
chk(t['p_wilcoxon'], '0.29', 'Wilcoxon p')
chk(t['p_rand'], '0.31', 'randomization p (median of 30 seeds)')
chk(t['boot_ci'][0], '-0.013', 'bootstrap CI low')
chk(t['boot_ci'][1], '0.040', 'bootstrap CI high')
t = tests['r100']
chk(t['dbar'], '0.035', 'Cranfield recall@100 difference')
chk(t['t'], '2.69', 't of recall@100')
chk(t['p_t'], '0.008', 'p of t, recall@100')
chk(t['p_rand'], '0.007', 'randomization p, recall@100')
chk(t['wins'], '70', 'recall@100 wins')
chk(t['losses'], '41', 'recall@100 losses')
chk(t['t_ci'][0], '0.009', 'recall@100 CI low')
chk(t['t_ci'][1], '0.061', 'recall@100 CI high')
t = tests['rrf_ndcg10']
chk(t['dbar'], '0.051', 'RRF - BM25 nDCG@10')
chk(t['t'], '5.59', 't of RRF - BM25')
chk(t['wins'], '131', 'RRF wins over BM25')
chk(t['losses'], '58', 'RRF losses to BM25')
t = tests['rrf_dense_ndcg10']
chk(t['dbar'], '0.037', 'RRF - dense nDCG@10')
chk(t['t'], '4.17', 't of RRF - dense')
out['cranfield'] = {'qids': qids, 'metrics': cm, 'tests': tests}

# recall at every cutoff, for the figure
curve = {}
for name in ('BM25', 'dense', 'RRF'):
    acc = np.zeros(1000)
    for q in qids:
        rel = {d for d, g in C.qrels[q].items() if g > 0}
        hits = np.cumsum([d in rel for d in runs[name][q]] + [False] * (1000 - len(runs[name][q])))
        acc += hits / len(rel)
    curve[name] = (acc / len(qids)).tolist()
out['cranfield']['recall_curve'] = curve
for name, k, s in (('BM25', 100, '0.737'), ('dense', 100, '0.772')):
    chk(curve[name][k - 1], s, f'recall curve {name} at {k}')
# where does the dense curve reach BM25's recall at 100?
k_eq = next(k for k in range(1, 1001) if curve['dense'][k - 1] >= curve['BM25'][99])
chk(k_eq, '77', 'cutoff at which the dense list reaches the recall BM25 has at 100')

show('2b. Query 185')
q = '185'
judged = C.qrels[q]
rel = {d for d, g in judged.items() if g > 0}
chk(len(rel), '9', 'relevant abstracts of query 185')
rank_d, scores = dense_rank(q)
rank_b = runs['BM25'][q]
print('   dense top 10:', [(d, round(float(scores[doc_ids.index(d)]), 3), judged.get(d)) for d in rank_d[:10]])
print('   BM25  top 10:', [(d, judged.get(d)) for d in rank_b[:10]])
for d, s in (('658', '0.773'), ('864', '0.760'), ('856', '0.751'), ('1008', '0.747'), ('878', '0.671')):
    chk(float(scores[doc_ids.index(d)]), s, f'cosine of query 185 and abstract {d}')
assert rank_d[:5] == ['658', '864', '856', '1008', '878'], rank_d[:5]
assert rank_b[:5] == ['856', '857', '766', '390', '858'], rank_b[:5]
m_d, m_b = measure(rank_d, judged), measure(rank_b, judged)
print('   dense', {k: round(v, 3) for k, v in m_d.items()}, '\n   BM25 ', {k: round(v, 3) for k, v in m_b.items()})
chk(m_d['ndcg10'], '0.290', 'query 185 dense nDCG@10')
chk(m_b['ndcg10'], '0.807', 'query 185 BM25 nDCG@10')
chk(sum(d in rel for d in rank_d[:10]), '3', 'relevant in dense top 10')
chk(sum(d in rel for d in rank_b[:10]), '6', 'relevant in BM25 top 10')
chk(m_d['r10'], '0.333', 'query 185 dense recall@10')
chk(m_b['r10'], '0.667', 'query 185 BM25 recall@10')
chk(m_d['r20'], '1', 'query 185 dense recall@20')
chk(m_b['r20'], '1', 'query 185 BM25 recall@20')
# the ranks of all nine relevant abstracts in both lists
ranks185 = {d: (rank_d.index(d) + 1, rank_b.index(d) + 1 if d in rank_b else None) for d in sorted(rel, key=int)}
print('   ranks (dense, BM25) of the relevant abstracts:', ranks185)
out['q185'] = {'dense_top10': rank_d[:10], 'bm25_top10': rank_b[:10], 'ranks': ranks185}
# the dcg by hand for worked problem 2: gains 5 - grade
gains_d = [R.gain_cran(judged.get(d, 0)) for d in rank_d[:10]]
gains_b = [R.gain_cran(judged.get(d, 0)) for d in rank_b[:10]]
ideal = sorted((R.gain_cran(g) for g in judged.values()), reverse=True)[:10]
dcg = lambda gs: math.fsum(g / math.log2(i + 1) for i, g in enumerate(gs, 1))
print('   gains dense', gains_d, 'BM25', gains_b, 'ideal', ideal,
      'DCG', round(dcg(gains_d), 4), round(dcg(gains_b), 4), round(dcg(ideal), 4))
assert gains_d == [0, 0, 2, 2, 0, 3, 0, 0, 0, 0] and gains_b == [2, 3, 3, 0, 3, 2, 0, 0, 3, 0]
assert ideal == [3, 3, 3, 3, 2, 2, 1, 1, 1, 0]
chk(dcg(gains_d), '2.930', 'DCG@10 dense, query 185')
chk(dcg(gains_b), '8.169', 'DCG@10 BM25, query 185')
chk(dcg(ideal), '10.121', 'ideal DCG@10, query 185')
chk(2 / math.log2(4), '1.000', 'gain 2 at rank 3')
chk(2 / math.log2(5), '0.861', 'gain 2 at rank 4')
chk(3 / math.log2(7), '1.069', 'gain 3 at rank 6')

show('2c. Queries on which the lists differ most; vocabulary overlap')
dn = np.array(col('dense', 'ndcg10')) - np.array(col('BM25', 'ndcg10'))
order = np.argsort(dn)
ct = encode.cranfield_texts()
qtext = dict(zip(ct['query_ids'], ct['query_texts']))
for i in list(order[:3]) + list(order[-3:]):
    print(f'   {qids[i]:>4s} {dn[i]:+.3f}  {qtext[qids[i]][:110]!r}')
# relevant abstracts that share no index term with their query: BM25 cannot retrieve them at any depth
zero, total, found100 = 0, 0, 0
for q in qids:
    qt = set(C.queries[q])
    rk = runs['dense'][q]
    for d, g in C.qrels[q].items():
        if g > 0:
            total += 1
            if not qt & set(C.docs[d]):
                zero += 1
                found100 += d in rk[:100]
print(f'   relevant pairs {total}; sharing no stemmed term with the query {zero}; of those in the dense top 100: {found100}')
chk(total, '1,612', 'relevant query-abstract pairs')
chk(zero, '61', 'relevant pairs with no shared term')
chk(found100, '14', 'of those, in the dense top 100')
miss_b = sum(1 for q in qids for d, g in C.qrels[q].items() if g > 0 and d not in runs['BM25'][q])
miss_d = sum(1 for q in qids for d, g in C.qrels[q].items() if g > 0 and d not in runs['dense'][q])
print('   relevant pairs outside the top 1000: BM25', miss_b, 'dense', miss_d)
chk(miss_b, '72', 'relevant pairs outside BM25 top 1000')
chk(miss_d, '21', 'relevant pairs outside dense top 1000')

chk(-float(dn.min()), '0.68', 'largest per-query loss of the dense list')
chk(float(dn.max()), '0.59', 'largest per-query gain of the dense list')
show('2d. Truncation: 256 against 512 word pieces (Cranfield)')
tok = encode.model().tokenizer
ntok = [len(tok(t, truncation=False, add_special_tokens=True)['input_ids']) for t in ct['doc_texts']]
over = sum(n > 256 for n in ntok)
print('   word pieces per abstract: median', np.median(ntok), 'max', max(ntok), 'over 256:', over, 'over 512:',
      sum(n > 512 for n in ntok))
chk(int(np.median(ntok)), '192', 'median word pieces per Cranfield abstract')
chk(over, '413', 'Cranfield abstracts over 256 word pieces')
chk(Fraction(100 * over, 1400), '29.5', 'percent of them')
chk(sum(n > 512 for n in ntok), '23', 'Cranfield abstracts over 512 word pieces')
cv512 = encode.cranfield_vectors(max_len=512)
runs512 = {q: dense_rank(q, cv512)[0][:1000] for q in qids}
cm512 = [measure(runs512[q], C.qrels[q]) for q in qids]
print('   512:', {k: round(mean([r[k] for r in cm512]), 4) for k in ('ndcg10', 'r100', 'r1000')})
chk(mean([r['ndcg10'] for r in cm512]), '0.376', 'Cranfield dense nDCG@10 at 512')
chk(mean([r['r100'] for r in cm512]), '0.777', 'Cranfield dense recall@100 at 512')
t512 = paired_tests(col('dense', 'ndcg10'), [r['ndcg10'] for r in cm512], '512 - 256, nDCG@10')
chk(t512['p_t'], '0.15', 'p of 512 against 256 on Cranfield')
out['cranfield']['tests']['len512'] = t512

# ---- 3. This site ----------------------------------------------------------------------------------------------
show('3. This site: BM25F against the dense retriever (best passage per page)')
sv = encode.site_vectors()
passages, V = sv['passages'], sv['vectors']
queries, qrels = encode.site_topical()
pages = encode.site_pages()
index = R.site_index()
chk(len(passages), '11,264', 'passages')
chk(len(pages), '679', 'pages')
chk(len(queries), '60', 'topical queries')
words = [p['words'] for p in passages]
print('   words per passage: median', np.median(words), 'mean', round(float(np.mean(words)), 1),
      '; passages per page: mean', round(len(passages) / len(pages), 1))
chk(int(np.median(words)), '216', 'median words per passage')
chk(Fraction(len(passages), len(pages)), '16.6', 'passages per page')
assert len(passages) * encode.DIM * 4 == 17_301_504
chk.text(tex(17_301_504), 'bytes of the passage vectors')
chk(Fraction(len(passages) * encode.DIM * 4, 10 ** 6), '17.3', 'megabytes')
ntok_site = [len(tok(p['text'], truncation=False, add_special_tokens=True)['input_ids']) for p in passages]
over_site = sum(n > 256 for n in ntok_site)
print('   word pieces per passage: median', np.median(ntok_site), 'over 256:', over_site, 'over 512:',
      sum(n > 512 for n in ntok_site))
chk(int(np.median(ntok_site)), '293', 'median word pieces per site passage')
chk(over_site, '6,721', 'site passages over 256 word pieces')
chk(Fraction(100 * over_site, len(passages)), '59.7', 'percent of them')
chk(sum(n > 512 for n in ntok_site), '702', 'site passages over 512 word pieces')
njudg = sum(len(v) for v in qrels.values())
chk(njudg, '1,199', 'judged query-page pairs')

REL = 2


def site_measure(slugs, judged):
    top = slugs[:10]
    rel = {s for s, g in judged.items() if g >= REL}
    cond = [s for s in slugs if s in judged]
    return {'ndcg10': R.ndcg10_site(slugs, judged), 'j10': sum(s in judged for s in top) / 10,
            'r20': len(rel & set(slugs[:20])) / len(rel) if rel else float('nan'),
            'r100': len(rel & set(slugs[:100])) / len(rel) if rel else float('nan'),
            'cond_ndcg10': R.ndcg10_site(cond, judged), 'nrel': len(rel)}


def site_dense(vectors, qv, limit=100):
    return [[s for s, _, _ in encode.pages_from_passages(vectors @ qv[i], passages, limit=limit)]
            for i in range(len(queries))]


site_runs = {'BM25F': [R.bm25f(index, q['query'], 100) for q in queries],
             'dense': site_dense(V, sv['query_vectors'])}


def site_rrf(a, b, k=60):
    sc = {}
    for lst in (a, b):
        for r, s in enumerate(lst, 1):
            sc[s] = sc.get(s, 0.0) + 1.0 / (k + r)
    return [s for s, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]


site_runs['RRF'] = [site_rrf(a, b) for a, b in zip(site_runs['BM25F'], site_runs['dense'])]
sm = {name: [site_measure(site_runs[name][i], qrels.get(q['qid'], {})) for i, q in enumerate(queries)]
      for name in site_runs}
assert not any(math.isnan(r['ndcg10']) or math.isnan(r['r20']) for rows in sm.values() for r in rows)
print(f'   {"":8s} nDCG@10  J@10    R@20    R@100   condensed nDCG@10')
for name in site_runs:
    print(f'   {name:8s} ' + '  '.join(f'{mean(col(name, k, sm)):.4f}' for k in ('ndcg10', 'j10', 'r20', 'r100', 'cond_ndcg10')))
site_shown = {'BM25F': {'ndcg10': '0.753', 'j10': '0.978', 'r20': '0.995', 'cond_ndcg10': '0.760'},
              'dense': {'ndcg10': '0.626', 'j10': '0.610', 'r20': '0.802', 'cond_ndcg10': '0.788'},
              'RRF': {'ndcg10': '0.786', 'j10': '0.890', 'r20': '0.937', 'cond_ndcg10': '0.817'}}
for name, vals in site_shown.items():
    for k, s in vals.items():
        chk(mean(col(name, k, sm)), s, f'site {name} {k}')
unj = sum(round(10 * (1 - r['j10'])) for r in sm['dense'])
chk(unj, '234', 'unjudged pages in the dense top 10s')
chk(sum(round(10 * (1 - r['j10'])) for r in sm['BM25F']), '13', 'unjudged pages in the BM25F top 10s')
site_tests = {'ndcg10': paired_tests(col('BM25F', 'ndcg10', sm), col('dense', 'ndcg10', sm), 'dense - BM25F, nDCG@10, unjudged = 0'),
              'cond': paired_tests(col('BM25F', 'cond_ndcg10', sm), col('dense', 'cond_ndcg10', sm), 'dense - BM25F, judged pages only'),
              'r20': paired_tests(col('BM25F', 'r20', sm), col('dense', 'r20', sm), 'dense - BM25F, R@20'),
              'rrf_cond': paired_tests(col('BM25F', 'cond_ndcg10', sm), col('RRF', 'cond_ndcg10', sm), 'RRF - BM25F, judged pages only')}
t = site_tests['ndcg10']
chk(t['dbar'], '-0.127', 'site nDCG@10 difference, unjudged as 0')
chk(t['t'], '-5.39', 't')
chk(t['wins'], '13', 'dense wins')
chk(t['losses'], '47', 'dense losses')
chk(t['t_ci'][0], '-0.174', 'CI low')
chk(t['t_ci'][1], '-0.080', 'CI high')
t = site_tests['cond']
chk(t['dbar'], '0.028', 'site condensed nDCG@10 difference')
chk(t['t'], '1.19', 't condensed')
chk(t['p_t'], '0.24', 'p condensed')
chk(t['p_rand'], '0.24', 'randomization p condensed')
chk(t['wins'], '33', 'condensed wins')
chk(t['losses'], '27', 'condensed losses')
chk(t['t_ci'][0], '-0.019', 'condensed CI low')
chk(t['t_ci'][1], '0.075', 'condensed CI high')
t = site_tests['r20']
assert R.half_up(t['dbar'], 3) == '-0.193'
site_tests['rrf_raw'] = paired_tests(col('BM25F', 'ndcg10', sm), col('RRF', 'ndcg10', sm), 'RRF - BM25F, unjudged = 0')
t = site_tests['rrf_cond']
chk(t['dbar'], '0.056', 'RRF - BM25F on judged pages')
chk(t['t'], '3.24', 't of that')
chk(t['p_t'], '0.002', 'p of that')
chk(t['wins'], '41', 'RRF wins, judged pages')
chk(t['losses'], '18', 'RRF losses, judged pages')
t = site_tests['rrf_raw']
chk(t['dbar'], '0.033', 'RRF - BM25F, unjudged as 0')
chk(t['t'], '1.92', 't of that')
chk(t['p_t'], '0.06', 'p of that')
out['site'] = {'qids': [q['qid'] for q in queries], 'metrics': sm, 'tests': site_tests}

# bounds on the dense nDCG@10: every unjudged page in its top 10 graded 0 (the figure above) or graded 3
upper = []
for i, q in enumerate(queries):
    judged = dict(qrels.get(q['qid'], {}))
    for s in site_runs['dense'][i][:10]:
        judged.setdefault(s, 3.0)
    upper.append(R.ndcg10_site(site_runs['dense'][i], judged))
print('   dense nDCG@10 with every unjudged top-10 page graded 3 (ideal recomputed):', round(mean(upper), 4))
chk(mean(upper), '0.835', 'dense nDCG@10 if every unjudged page were grade 3')
lower_when_3 = sum(u < r['ndcg10'] - 1e-12 for u, r in zip(upper, sm['dense']))
print('   queries for which grading every unjudged page 3 gives a LOWER nDCG@10 than grading them 0:', lower_when_3)
chk(lower_when_3, '4', 'queries where the all-3 grading is below the all-0 grading')
# the pool: every judged pair came from the live ranker's own top 20
pool_rows = [l.split('\t') for l in encode.importlib.import_module('metrics').read_text(encode.ROOT / 'tools' / 'search' / 'eval' / 'pool.tsv', encode.EVAL_COMMIT).splitlines()
             if l.strip() and not l.startswith('#')][1:]
assert len(pool_rows) == 1200 and all(r[-1].startswith('baseline:') and ';' not in r[-1] and ',' not in r[-1] for r in pool_rows)
assert all(1 <= int(r[-1].split(':')[1]) <= 20 for r in pool_rows)
# what a pool of all three rankers at depth 20 would add
new_pairs = sum(len({s_ for name in ('BM25F', 'dense', 'RRF') for s_ in site_runs[name][i][:20]} - set(qrels.get(q['qid'], {})))
                for i, q in enumerate(queries))
print('   unjudged pairs in the union of the three top 20s:', new_pairs)
chk(new_pairs, '728', 'unjudged pairs a three-ranker pool of depth 20 would add')
site_tests['rrf_dense_cond'] = paired_tests(col('dense', 'cond_ndcg10', sm), col('RRF', 'cond_ndcg10', sm), 'RRF - dense, judged pages only')
chk(site_tests['rrf_dense_cond']['dbar'], '0.028', 'RRF - dense on judged pages')
# the note on rounding: the two means at four places, and the difference of the unrounded means
chk(mean(col('RRF', 'cond_ndcg10', sm)), '0.8165', 'RRF on judged pages, four places')
chk(mean(col('dense', 'cond_ndcg10', sm)), '0.7883', 'dense on judged pages, four places')
chk(mean(col('RRF', 'cond_ndcg10', sm)) - mean(col('dense', 'cond_ndcg10', sm)), '0.028', 'their difference')
chk(site_tests['rrf_dense_cond']['t'], '2.66', 't of that')
chk(site_tests['rrf_dense_cond']['p_t'], '0.010', 'p of that')

show('3b. Example queries')
by = sorted(range(len(queries)), key=lambda i: sm['dense'][i]['cond_ndcg10'] - sm['BM25F'][i]['cond_ndcg10'])
for i in by[:3] + by[-3:]:
    q = queries[i]
    j = qrels[q['qid']]
    print(f"   {q['qid']} cond diff {sm['dense'][i]['cond_ndcg10'] - sm['BM25F'][i]['cond_ndcg10']:+.3f} {q['query']!r}")
    print('      BM25F:', [(s, j.get(s)) for s in site_runs['BM25F'][i][:5]])
    best = encode.pages_from_passages(V @ sv['query_vectors'][i], passages, limit=5)
    print('      dense:', [(s, j.get(s), pid.split('#')[1]) for s, _, pid in best])
# the page example used on the page
ex = next(i for i, q in enumerate(queries) if q['qid'] == 'T33')
best = encode.pages_from_passages(V @ sv['query_vectors'][ex], passages, limit=10)
print('   T33', queries[ex]['query'], [(s, round(sc, 3), pid, qrels['T33'].get(s)) for s, sc, pid in best])
print('   T33 BM25F', [(s, qrels['T33'].get(s)) for s in site_runs['BM25F'][ex][:10]])
def site_ranks(qid, slug):
    i = next(k for k, q in enumerate(queries) if q['qid'] == qid)
    return R.rank_of(site_runs['BM25F'][i], slug), R.rank_of(site_runs['dense'][i], slug), i


assert site_ranks('T09', 'language-models-mostly-know-what-they-know')[:2] == (14, 1)
i9 = site_ranks('T09', 'language-models-mostly-know-what-they-know')[2]
assert qrels['T09'][site_runs['BM25F'][i9][0]] == 0 and queries[i9]['query'] == "can language models know what they don't know"
b9 = encode.pages_from_passages(V @ sv['query_vectors'][i9], passages, limit=1)[0]
assert b9[2] == 'language-models-mostly-know-what-they-know#6'
chk(b9[1], '0.641', 'cosine of the best passage for T09')
assert site_ranks('T26', 'project-vend-can-claude-run-a-small-shop')[:2] == (1, 9)
assert site_ranks('T26', 'project-vend-phase-two')[:2] == (2, 84)
i26 = site_ranks('T26', 'project-vend-phase-two')[2]
assert site_runs['dense'][i26][0] == 'building-effective-agents' and queries[i26]['query'] == 'AI agents running a small business or shop'
assert site_ranks('T33', 'model-selection')[:2] == (12, 1) and qrels['T33']['model-selection'] == 3 and qrels['T33']['stacking'] == 2
assert 'introduction-to-ensemble-models' not in qrels['T33']
for v in ('0.529', '0.501', '0.480', '0.424', '0.422', '0.416', '0.413', '0.402'):
    chk.text(v)
out['site']['T33'] = {'dense': [(s, sc, pid) for s, sc, pid in best], 'bm25f': site_runs['BM25F'][ex][:10]}

show('3c. Known-item queries (one target page each; no pooling)')
known, n_all = R.known_items()
kv = encode.encode([k['query'] for k in known])
kn = {'BM25F': [], 'dense': [], 'RRF': []}
for i, k in enumerate(known):
    a = R.bm25f(index, k['query'], 100)
    b = [s for s, _, _ in encode.pages_from_passages(V @ kv[i], passages, limit=100)]
    for name, lst in (('BM25F', a), ('dense', b), ('RRF', site_rrf(a, b))):
        r = R.rank_of(lst, k['slug'])
        kn[name].append({'rank': r, 'rr': 1 / r if r else 0.0})
chk(len(known), '200', 'known-item queries')
assert n_all == 200
for name in kn:
    rr = [x['rr'] for x in kn[name]]
    s = {k: mean([float(bool(x['rank'] and x['rank'] <= k)) for x in kn[name]]) for k in (1, 10, 100)}
    print(f'   {name:6s} MRR {mean(rr):.4f}  S@1 {s[1]:.3f}  S@10 {s[10]:.3f}  S@100 {s[100]:.3f}')
ks = {'BM25F': {'mrr': '0.942', 1: '0.905', 10: '1.000', 100: '1.000'},
      'dense': {'mrr': '0.795', 1: '0.705', 10: '0.950', 100: '1.000'},
      'RRF': {'mrr': '0.916', 1: '0.865', 10: '1.000', 100: '1.000'}}
for name, vals in ks.items():
    chk(mean([x['rr'] for x in kn[name]]), vals['mrr'], f'known-item MRR {name}')
    for k in (1, 10, 100):
        chk(mean([float(bool(x['rank'] and x['rank'] <= k)) for x in kn[name]]), vals[k], f'known-item S@{k} {name}')
kt = paired_tests([x['rr'] for x in kn['BM25F']], [x['rr'] for x in kn['dense']], 'dense - BM25F, reciprocal rank')
chk(kt['dbar'], '-0.147', 'known-item RR difference')
chk(kt['t'], '-6.43', 't of the known-item difference')
chk(kt['wins'], '7', 'known-item dense wins')
chk(kt['losses'], '53', 'known-item dense losses')
kf = paired_tests([x['rr'] for x in kn['BM25F']], [x['rr'] for x in kn['RRF']], 'RRF - BM25F, reciprocal rank')
chk(kf['dbar'], '-0.027', 'known-item RR difference, fusion minus BM25F')
chk(kf['t'], '-1.76', 't of that')
chk(kf['p_t'], '0.080', 'p of that')
chk(kf['wins'], '12', 'known-item fusion wins')
chk(kf['losses'], '19', 'known-item fusion losses')
out['known'] = {'metrics': kn, 'test': kt, 'test_rrf': kf}

show('3d. Truncation on the site: 256 against 512 word pieces')
sv512 = encode.site_vectors(max_len=512)
runs512s = site_dense(sv512['vectors'], sv512['query_vectors'])
sm512 = [site_measure(runs512s[i], qrels.get(q['qid'], {})) for i, q in enumerate(queries)]
print('   512:', {k: round(mean([r[k] for r in sm512]), 4) for k in ('ndcg10', 'j10', 'r20', 'cond_ndcg10')})
chk(mean([r['cond_ndcg10'] for r in sm512]), '0.778', 'site dense condensed nDCG@10 at 512')

ts512 = paired_tests(col('dense', 'cond_ndcg10', sm), [r['cond_ndcg10'] for r in sm512], '512 - 256, judged pages only')
chk(ts512['p_t'], '0.13', 'p of 512 against 256 on the site')
kv512 = encode.encode([k['query'] for k in known], max_len=512)
rr512 = []
for i, k in enumerate(known):
    r = R.rank_of([s for s, _, _ in encode.pages_from_passages(sv512['vectors'] @ kv512[i], passages, limit=100)], k['slug'])
    rr512.append(1 / r if r else 0.0)
print('   known-item MRR at 512:', round(mean(rr512), 4))
chk(mean(rr512), '0.788', 'known-item MRR at 512')
out['site']['len512'] = {'metrics': sm512, 'test': ts512, 'known_mrr': mean(rr512)}

show('3e. Exhaustive search time (this machine; not asserted)')
qv = sv['query_vectors']
t0 = time.perf_counter()
for _ in range(20):
    S = V @ qv.T
t_all = (time.perf_counter() - t0) / 20
t0 = time.perf_counter()
for _ in range(20):
    for i in range(len(queries)):
        s = V @ qv[i]
        top = np.argpartition(-s, 100)[:100]
t_one = (time.perf_counter() - t0) / 20 / len(queries)
print(f'   all 60 queries against 11,264 passages in one product: {1000 * t_all:.2f} ms; '
      f'one query with its top 100: {1000 * t_one:.3f} ms')
assert len(queries) * len(passages) == 675_840

# ---- 4. Worked problems ---------------------------------------------------------------------------------------
show('4. Worked problems')
# Problem 1: index sizes (asserted in parts 1 and 3). The ratio of the two indexes:
chk(Fraction(bytes_wiki, len(passages) * encode.DIM * 4), '3,731', 'Wikipedia index over the site index')
assert R.half_up(Fraction(M_WIKI, len(passages)), 1) == '1,865.7'
chk.text('1{,}865.7', 'ratio of passage counts')
# Problem 3: top-k accuracy against recall@k on query 185 (asserted in 2b): ranks of the first relevant abstract
first_d = min(r for r, _ in ranks185.values())
first_b = min(b for _, b in ranks185.values() if b)
chk(first_d, '3', 'rank of the first relevant abstract, dense')
chk(first_b, '1', 'rank of the first relevant abstract, BM25')
# Problem 4: best passage per page by hand, query T33, top passages
ex_scores = V @ sv['query_vectors'][ex]
top_p = np.argsort(-ex_scores, kind='stable')[:8]
print('   T33 top passages:', [(passages[i]['pid'], round(float(ex_scores[i]), 3)) for i in top_p])
out['site']['T33_passages'] = [(passages[i]['pid'], float(ex_scores[i])) for i in top_p]

# ---- 5. Checks added in the fix round (appended so that the lines above print as before) ----------------------
show('5. Further checks of statements on the page')
# DPR Table 2, single-dataset top 20: the combination against both inputs
both = [n for n, c, d, b in zip(['NQ', 'TriviaQA', 'WQ', 'TREC', 'SQuAD'], T2['Single BM25+DPR'][0], T2['Single DPR'][0], T2['BM25'][0])
        if c > d and c > b]
above_bm25_below_dpr = [n for n, c, d, b in zip(['NQ', 'TriviaQA', 'WQ', 'TREC', 'SQuAD'], T2['Single BM25+DPR'][0], T2['Single DPR'][0], T2['BM25'][0])
                        if b < c < d]
assert both == ['TriviaQA', 'TREC', 'SQuAD'] and above_bm25_below_dpr == ['NQ', 'WQ'], (both, above_bm25_below_dpr)
print('   Table 2 (single, top 20): combination above both inputs on', both, '; above BM25, below DPR on', above_bm25_below_dpr)
# DPR Table 3: batch sizes and the block without in-batch negatives
assert (127 + 1) // (7 + 1) == 16 and (127 + 1) % (7 + 1) == 0      # sixteenfold: batch 8 -> 128
chk(Fraction('64.3') - Fraction('63.1'), '1.2', 'Table 3 top 20 without in-batch: spread of random, BM25 and gold')
assert max(64.3, 63.3, 63.1) == 64.3 and min(64.3, 63.3, 63.1) == 63.1
# Problem 5: the unrounded mean and sd, the critical value, the ratio
t = tests['ndcg10']
chk(t['dbar'], '0.0136', 'mean of the nDCG@10 differences, four places')
chk(t['s_d'], '0.2021', 'their sd, four places')
chk(stats.t.ppf(0.975, 224), '1.97', 'critical t, 224 df')
assert round(t['s_d'] / t['dbar']) == 15, t['s_d'] / t['dbar']   # "about fifteen times the mean"
print(f"   sd / mean = {t['s_d'] / t['dbar']:.2f}; t crit = {stats.t.ppf(0.975, 224):.4f}")
# Problems 2 and 3: ranks of the relevant abstracts of query 185, and of the gain-3 ones
assert sorted(r for r, _ in ranks185.values()) == [3, 4, 6, 11, 12, 15, 16, 17, 19]
assert sorted(b for _, b in ranks185.values()) == [1, 2, 3, 5, 6, 9, 12, 14, 15]
g3 = [d for d in ranks185 if R.gain_cran(C.qrels['185'][d]) == 3]
assert sorted(ranks185[d][1] for d in g3) == [2, 3, 5, 9] and sorted(ranks185[d][0] for d in g3) == [6, 11, 17, 19]
rel185 = {d for d, g in C.qrels['185'].items() if g > 0}
assert sum(d in rel185 for d in rank_d[:5]) == 2
assert sum(d in rel185 for d in rank_b[:5]) == 4
# T09: BM25F's first two results and their grades; the calibration note's grade; five shared title words
assert site_runs['BM25F'][i9][1] == 'signs-of-introspection-in-large-language-models' and qrels['T09'][site_runs['BM25F'][i9][1]] == 3
assert qrels['T09']['language-models-mostly-know-what-they-know'] == 3
import re as _re
qw = set(_re.findall(r"[a-z']+", queries[i9]['query'].lower()))
tw = set(_re.findall(r"[a-z']+", 'Language Models (Mostly) Know What They Know'.lower()))
assert qw & tw == {'language', 'models', 'know', 'what', 'they'}, qw & tw
chk(len(qw & tw), '5', "query words in the calibration note's title")
p6 = next(p for p in passages if p['pid'] == 'language-models-mostly-know-what-they-know#6')
assert p6['text'].startswith('Language Models (Mostly) Know What They Know.'), p6['text'][:80]
# T26: both Project Vend notes graded 3; the dense first result never judged for this query
assert qrels['T26']['project-vend-can-claude-run-a-small-shop'] == 3 and qrels['T26']['project-vend-phase-two'] == 3
assert 'building-effective-agents' not in qrels['T26']
# known items: ties
chk(kt['ties'], '140', 'known-item ties, dense against BM25F')
# the judges behind the topical grades at EVAL_COMMIT
qrows = encode.importlib.import_module('metrics').read_tsv(encode.ROOT / 'tools' / 'search' / 'eval' / 'qrels.tsv', encode.EVAL_COMMIT)
by_pair = {}
for r in qrows:
    by_pair.setdefault((r['qid'], r['slug']), []).append(r['judge'])
n_one = sum(1 for js in by_pair.values() if js == ['claude-sonnet-5-5-skim'])
n_three = sum(1 for js in by_pair.values() if sorted(js) == ['claude-sonnet-5-5-full', 'claude-sonnet-5-5-skim', 'mdb'])
assert len(by_pair) == 1199 and n_one + n_three == 1199, (len(by_pair), n_one, n_three)
chk(n_one, '1,049', 'pairs graded by the skim judge alone')
chk(n_three, '150', 'calibration pairs with three grades')
frac = sum(1 for q in qrels.values() for g in q.values() if g != int(g))
chk(frac, '54', 'grades that are not whole numbers')
print(f'   pairs: {len(by_pair)}; skim only {n_one}; three judges {n_three}; non-integer grades {frac}')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'dense-passage-retrieval.json').write_text(json.dumps(out, indent=0), encoding='utf-8')
print(f'\nwrote data/dense-passage-retrieval.json; {time.perf_counter() - T0:.0f} s')
chk.done('dense-passage-retrieval')

# ---- cross-page checks: numbers computed here that other pages of the part print ------------------------------
# (appended after chk.done, so every line above prints as before). Each string is built from the unrounded values.
def _cross(slug, strings):
    text = (R.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_t = tests['ndcg10']                  # dense - BM25, nDCG@10 on Cranfield: p of t and the randomization p
assert R.half_up(_t['p_t'], 2) == R.half_up(_t['p_rand'], 2) == '0.31', (_t['p_t'], _t['p_rand'])
_bm25 = R.half_up(mean(col('BM25', 'ndcg10')), 3)
_n = _cross('sentence-and-passage-encoders', [f"tests and cannot detect ($p = {R.half_up(_t['p_t'], 2)}$)"])
_n += _cross('contrastive-training-for-retrieval', [f"and BM25's {_bm25} from the script of [[dense-passage-retrieval",
                                                    f"far below BM25's {_bm25} and"])
_n += _cross('evaluating-embedding-models', [
    f"top ten scores {R.half_up(m_d['ndcg10'], 3)} in nDCG@10 against BM25's {R.half_up(m_b['ndcg10'], 3)}",   # query 185
    f'Their graded judgments, {len(by_pair):,} query-page pairs',
    f'For {n_one:,} pairs the grade is a model judge',
    f"On those {n_three:,} the judge's grade"])
# pages of Neural Ranking and Hybrid Retrieval (added December 2026; one new output line)
_kn = [R.half_up(mean([x['rr'] for x in kn[name]]), 3) for name in ('BM25F', 'dense', 'RRF')]
_m = _cross('cross-encoder-reranking', [f"{len(pages):,} pages, cut by the warehouse's chunker into {len(passages):,} passages",
                                        f'of the {total:,} relevant query-abstract pairs, all but {zero:,} share'])
_m += _cross('hybrid-retrieval', [f'[[dense-passage-retrieval|Dense Passage Retrieval]] ({_kn[0]}, {_kn[1]} and {_kn[2]})'])
print(f'cross-page checks, pages of Neural Ranking and Hybrid Retrieval: {_m}')
print(f'cross-page checks passed: {_n}')
