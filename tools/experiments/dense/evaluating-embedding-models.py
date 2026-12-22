"""Numbers of the library article evaluating-embedding-models.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy,
PyTorch (CPU), sentence-transformers, ir_datasets, NLTK. Every model goes through encode.py and its vector
cache; the first run downloads one more pinned model (about 50 MB) and encodes Cranfield and the site's
11,264 passages with it (about ten minutes on four idle CPU threads, much longer on a busy machine); later
runs read the cache.

    A  sentence-transformers/all-MiniLM-L6-v2   1110a243fdf4706b3f48f1d95db1a4f5529b4d41   the site's pinned model
    B  mixedbread-ai/mxbai-embed-xsmall-v1      e6ac24e5d6efb8782b59de1647b3ececb4ece94e   Matryoshka-trained

Both give 384 dimensions and are run with an input limit of 256 word pieces. Model B's repository ships
half-precision weights; they are widened to single precision before encoding. (A third model,
BAAI/bge-small-en-v1.5, was planned and dropped: twelve layers on a shared processor took too long.)

    python tools/experiments/dense/evaluating-embedding-models.py

Parts
  1. Recall@k and nDCG@10 by hand for Cranfield query 185 under model A.
  2. Cranfield, 225 queries: BM25 and the two models, with intervals and paired tests.
  3. This site: 200 known-item queries and 60 topical queries (with the judged share of each top ten).
  4. Shorter vectors: the first m' coordinates (renormalized) of each model, a principal-component
     projection of model A, and random projections of model A, Gaussian and orthogonal (30 seeds each).
  5. How many queries a paired comparison needs: subsamples of the Cranfield queries.
  6. Worked problems (exact arithmetic where possible).

Writes data/evaluating.json for tools/figures/evaluating-embedding-models.py.
"""
import itertools
import json
import math
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode    # noqa: E402
import siteruns  # noqa: E402
from siteruns import fmean, median_iqr  # noqa: E402

SLUG = 'evaluating-embedding-models'
chk = siteruns.Checks()
OUT = {}
T0 = time.perf_counter()
SEEDS = list(range(1, 31))

_COMMON = ['config.json', 'config_sentence_transformers.json', 'modules.json', 'sentence_bert_config.json',
           'model.safetensors', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json', 'vocab.txt',
           '1_Pooling/config.json', '2_Normalize/*']
SPECS = {
    'A': encode.SPEC,
    'B': {'model': 'mixedbread-ai/mxbai-embed-xsmall-v1', 'revision': 'e6ac24e5d6efb8782b59de1647b3ececb4ece94e',
          'dim': 384, 'max_len': 256, 'files': _COMMON,
          'weights_sha256': '8a1a58f701e103c02ad3a519c04293f57e037b7a47aaac184466d6dd3e76708e', 'query_prefix': ''},
}
NAMES = {'A': 'all-MiniLM-L6-v2', 'B': 'mxbai-embed-xsmall-v1'}
LAYERS = {}
for k in ('A', 'B'):
    mk = encode.model(spec=SPECS[k])
    dtypes = sorted({str(p.dtype) for p in mk.parameters()})
    # A repository may ship half-precision weights; on a CPU they are run in single precision (the values
    # are the shipped ones, widened), which is faster and is what the vector cache then holds.
    mk.float()
    LAYERS[k] = mk[0].auto_model.config.num_hidden_layers
    print(f'model {k}: {SPECS[k]["model"]} weights sha256 {encode.weights_sha256(SPECS[k])}; shipped dtype {dtypes}; '
          f'{sum(p.numel() for p in mk.parameters()):,} parameters; {LAYERS[k]} layers; modules {[type(x).__name__ for x in mk]}')

C = siteruns.cran()
qids = sorted(C.queries, key=int)
ctext = encode.cranfield_texts()
CV = {k: encode.cranfield_vectors(spec=s) for k, s in SPECS.items()}
doc_ids = CV['A']['doc_ids']
qrow = {q: i for i, q in enumerate(CV['A']['query_ids'])}
N = len(doc_ids)


def cran_rank(qv, X, q, depth=1000):
    s = X @ qv
    return [doc_ids[j] for j in np.lexsort((np.arange(N), -s))[:depth]]


def cran_runs(Xd, Xq):
    Xd, Xq = Xd.astype(np.float64), Xq.astype(np.float64)
    return {q: cran_rank(Xq[qrow[q]], Xd, q) for q in qids}


def cran_metrics(runs):
    return {'ndcg10': [siteruns.ndcg_cran(runs[q], C.qrels[q]) for q in qids],
            'r10': [siteruns.recall_cran(runs[q], C.qrels[q], 10) for q in qids],
            'r100': [siteruns.recall_cran(runs[q], C.qrels[q], 100) for q in qids],
            'ap': [C.ap(runs[q], C.qrels[q]) for q in qids]}


# ======================================================================================================
print('\n1. Query 185 by hand (model A)')
RUNS = {k: cran_runs(CV[k]['docs'], CV[k]['queries']) for k in SPECS}
RUNS['BM25'] = {q: C.bm25(C.queries[q])[:1000] for q in qids}
q = '185'
rel = {d: g for d, g in C.qrels[q].items() if g > 0}
top10 = RUNS['A'][q][:10]
print('   query:', ctext['query_texts'][qrow[q]])
print(f'   {len(rel)} relevant abstracts, grades (1 best): ' + ', '.join(f'{d}:{g}' for d, g in sorted(rel.items(), key=lambda x: int(x[0]))))
print('   top 10 of model A: ' + ', '.join(f'{d}({siteruns.gain_cran(C.qrels[q].get(d, 0))})' for d in top10) + '   (gain in brackets)')
gains = [siteruns.gain_cran(C.qrels[q].get(d, 0)) for d in top10]
dcg = math.fsum(g / math.log2(i + 1) for i, g in enumerate(gains, 1))
ideal = sorted((siteruns.gain_cran(g) for g in C.qrels[q].values()), reverse=True)[:10]
idcg = math.fsum(g / math.log2(i + 1) for i, g in enumerate(ideal, 1))
print(f'   DCG@10 {dcg:.4f}; ideal gains {ideal}; ideal DCG@10 {idcg:.4f}; nDCG@10 {dcg / idcg:.4f}')
for k in (10, 100):
    hits = len(set(rel) & set(RUNS['A'][q][:k]))
    print(f'   recall@{k}: {hits} of {len(rel)} = {hits / len(rel):.3f}')
print(f'   BM25 on the same query: nDCG@10 {siteruns.ndcg_cran(RUNS["BM25"][q], C.qrels[q]):.4f}, recall@10 '
      f'{siteruns.recall_cran(RUNS["BM25"][q], C.qrels[q], 10):.3f}, recall@100 {siteruns.recall_cran(RUNS["BM25"][q], C.qrels[q], 100):.3f}')
assert abs(dcg / idcg - siteruns.ndcg_cran(RUNS['A'][q], C.qrels[q])) < 1e-12
OUT['q185'] = {'top10': top10, 'gains': gains, 'dcg': dcg, 'idcg': idcg}

# ======================================================================================================
print('\n2. Cranfield, 225 queries')
MET = {k: cran_metrics(RUNS[k]) for k in RUNS}
order = ['BM25', 'A', 'B']
for k in order:
    line = f'   {NAMES.get(k, k):22s}'
    for m in ('ndcg10', 'r10', 'r100', 'ap'):
        mean, lo, hi = siteruns.boot_ci(MET[k][m])
        line += f'  {m} {mean:.3f} [{lo:.3f}, {hi:.3f}]'
    print(line)
OUT['cranfield'] = {k: {m: siteruns.boot_ci(MET[k][m]) for m in MET[k]} for k in order}
PAIRS = [('A', 'B'), ('BM25', 'A'), ('BM25', 'B')]
OUT['cranfield_pairs'] = {}
for a, b in PAIRS:
    for m in ('ndcg10', 'r100'):
        d, lo, hi, p0 = siteruns.paired_boot(MET[a][m], MET[b][m])
        p = siteruns.randtest(MET[a][m], MET[b][m])
        w = sum(y > x + 1e-12 for x, y in zip(MET[a][m], MET[b][m]))
        l = sum(y < x - 1e-12 for x, y in zip(MET[a][m], MET[b][m]))
        tt = stats.ttest_rel(MET[b][m], MET[a][m])
        print(f'   {NAMES.get(b, b)} minus {NAMES.get(a, a)}, {m}: {d:+.3f} [{lo:+.3f}, {hi:+.3f}]  randomization p = {p:.4f}  '
              f't = {tt.statistic:.2f} (p = {tt.pvalue:.4f})  better on {w}, worse on {l}, equal on {len(qids) - w - l}')
        OUT['cranfield_pairs'][f'{a}|{b}|{m}'] = {'diff': d, 'lo': lo, 'hi': hi, 'p': p, 'w': w, 'l': l}

# ======================================================================================================
print('\n3. This site')
index = siteruns.site_index()
SV = {k: encode.site_vectors(spec=s) for k, s in SPECS.items()}
passages = SV['A']['passages']
known, _ = siteruns.known_items()
topical, qrels = encode.site_topical()
lex_known = [siteruns.bm25f(index, r['query']) for r in known]
lex_top = [siteruns.bm25f(index, t['query']) for t in topical]
KV = {k: encode.encode([SPECS[k]['query_prefix'] + r['query'] for r in known], spec=SPECS[k]).astype(np.float64) for k in SPECS}


def site_dense(V, qv):
    return siteruns.dense_pages(qv, V, passages)


SRUN = {'BM25F': {'known': lex_known, 'topical': lex_top}}
for k in SPECS:
    V = SV[k]['vectors'].astype(np.float64)
    SRUN[k] = {'known': [site_dense(V, v) for v in KV[k]],
               'topical': [site_dense(V, v) for v in SV[k]['query_vectors'].astype(np.float64)]}
SMET = {}
for k in ['BM25F', 'A', 'B']:
    ranks = [siteruns.rank_of(run, r['slug']) for run, r in zip(SRUN[k]['known'], known)]
    rr = [1 / x if x else 0.0 for x in ranks]
    s1 = [float(x == 1) for x in ranks]
    s10 = [float(x is not None and x <= 10) for x in ranks]
    nd = [siteruns.ndcg10_site(run, qrels.get(t['qid'], {})) for run, t in zip(SRUN[k]['topical'], topical)]
    j10 = [sum(s in qrels.get(t['qid'], {}) for s in run[:10]) / 10 for run, t in zip(SRUN[k]['topical'], topical)]
    cond = [siteruns.ndcg10_site([s for s in run if s in qrels.get(t['qid'], {})], qrels.get(t['qid'], {}))
            for run, t in zip(SRUN[k]['topical'], topical)]
    SMET[k] = {'rr': rr, 's1': s1, 's10': s10, 'ndcg': nd, 'j10': j10, 'cond': cond}
    a, b = siteruns.boot_ci(rr), siteruns.boot_ci(nd)
    print(f'   {NAMES.get(k, k):22s} known items: MRR {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]  S@1 {fmean(s1):.3f}  S@10 {fmean(s10):.3f}   '
          f'topical: nDCG@10 {b[0]:.3f} [{b[1]:.3f}, {b[2]:.3f}]  judged share of top 10 {fmean(j10):.3f}  '
          f'nDCG@10 on judged pages only {fmean(cond):.3f}')
OUT['site'] = {k: {m: fmean(v) for m, v in SMET[k].items()} for k in SMET}
OUT['site_ci'] = {k: {'rr': siteruns.boot_ci(SMET[k]['rr']), 'ndcg': siteruns.boot_ci(SMET[k]['ndcg'])} for k in SMET}
OUT['site_pairs'] = {}
for a, b in [('A', 'B'), ('BM25F', 'A'), ('BM25F', 'B')]:
    for m in ('rr', 'ndcg', 'cond'):
        d, lo, hi, p0 = siteruns.paired_boot(SMET[a][m], SMET[b][m])
        p = siteruns.randtest(SMET[a][m], SMET[b][m])
        w = sum(y > x + 1e-12 for x, y in zip(SMET[a][m], SMET[b][m]))
        l = sum(y < x - 1e-12 for x, y in zip(SMET[a][m], SMET[b][m]))
        print(f'   {NAMES.get(b, b)} minus {NAMES.get(a, a)}, {m}: {d:+.3f} [{lo:+.3f}, {hi:+.3f}]  randomization p = {p:.4f}  better on {w}, worse on {l}')
        OUT['site_pairs'][f'{a}|{b}|{m}'] = {'diff': d, 'lo': lo, 'hi': hi, 'p': p, 'w': w, 'l': l}

# ======================================================================================================
print('\n4. Shorter vectors')
DIMS = [16, 32, 64, 128, 192, 256, 384]


def renorm(M):
    M = M.astype(np.float64)
    return M / np.linalg.norm(M, axis=1, keepdims=True)


def cran_ndcg(Xd, Xq):
    runs = cran_runs(Xd, Xq)
    return fmean(siteruns.ndcg_cran(runs[q], C.qrels[q]) for q in qids)


def site_mrr(V, Qk):
    out = []
    for v, r in zip(Qk, known):
        x = siteruns.rank_of(siteruns.dense_pages(v, V, passages), r['slug'])
        out.append(1 / x if x else 0.0)
    return fmean(out)


short = {}
for k in SPECS:
    for m in DIMS:
        short[(k, m)] = (cran_ndcg(renorm(CV[k]['docs'][:, :m]), renorm(CV[k]['queries'][:, :m])),
                         site_mrr(renorm(SV[k]['vectors'][:, :m]), renorm(KV[k][:, :m])))
# principal components of model A: fitted on the collection's vectors only, applied to the queries
pca = {}
for name, Xd, Xq, fn in (('cran', CV['A']['docs'], CV['A']['queries'], None), ('site', SV['A']['vectors'], KV['A'], None)):
    Xd = Xd.astype(np.float64)
    mu = Xd.mean(axis=0)
    _, sv_, Vt = np.linalg.svd(Xd - mu, full_matrices=False)
    pca[name] = (mu, Vt, sv_)
for m in DIMS:
    mu, Vt, _ = pca['cran']
    a = cran_ndcg(renorm((CV['A']['docs'] - mu) @ Vt[:m].T), renorm((CV['A']['queries'] - mu) @ Vt[:m].T))
    mu, Vt, _ = pca['site']
    b = site_mrr(renorm((SV['A']['vectors'] - mu) @ Vt[:m].T), renorm((KV['A'] - mu) @ Vt[:m].T))
    short[('A-pca', m)] = (a, b)
for m in DIMS[:-1]:
    a, b = [], []
    for seed in SEEDS:
        G = np.random.default_rng([4, seed, m]).standard_normal((384, m)) / math.sqrt(m)
        a.append(cran_ndcg(renorm(CV['A']['docs'] @ G), renorm(CV['A']['queries'] @ G)))
        b.append(site_mrr(renorm(SV['A']['vectors'] @ G), renorm(KV['A'] @ G)))
    short[('A-random', m)] = (median_iqr(a), median_iqr(b))
    # a random ORTHOGONAL projection: m' columns of a random rotation (the Q factor of a Gaussian matrix),
    # that is, truncation in a randomly rotated basis; unlike the Gaussian map it distorts no lengths
    a, b = [], []
    for seed in SEEDS:
        Qm = np.linalg.qr(np.random.default_rng([44, seed]).standard_normal((384, 384)))[0][:, :m]
        a.append(cran_ndcg(renorm(CV['A']['docs'] @ Qm), renorm(CV['A']['queries'] @ Qm)))
        b.append(site_mrr(renorm(SV['A']['vectors'] @ Qm), renorm(KV['A'] @ Qm)))
    short[('A-orth', m)] = (median_iqr(a), median_iqr(b))
    print(f'     m\' = {m}: Gaussian {short[("A-random", m)][0][0]:.3f} / {short[("A-random", m)][1][0]:.3f}; '
          f'orthogonal {short[("A-orth", m)][0][0]:.3f} [{short[("A-orth", m)][0][1]:.3f}, {short[("A-orth", m)][0][2]:.3f}] / '
          f'{short[("A-orth", m)][1][0]:.3f} [{short[("A-orth", m)][1][1]:.3f}, {short[("A-orth", m)][1][2]:.3f}]; '
          f'Gaussian site quartiles [{short[("A-random", m)][1][1]:.3f}, {short[("A-random", m)][1][2]:.3f}]', flush=True)
print('   Cranfield nDCG@10 / site known-item MRR at m\' dimensions:')
for k in ['A', 'B', 'A-pca']:
    print(f'     {k:8s} ' + '  '.join(f'{m}: {short[(k, m)][0]:.3f} / {short[(k, m)][1]:.3f}' for m in DIMS))
print('     A-random ' + '  '.join(f'{m}: {short[("A-random", m)][0][0]:.3f} [{short[("A-random", m)][0][1]:.3f}, {short[("A-random", m)][0][2]:.3f}]'
                                   + (f' / {short[("A-random", m)][1][0]:.3f}' if short[('A-random', m)][1] else '') for m in DIMS[:-1]))
print('   share of the full-length score kept:')
for k in ['A', 'B', 'A-pca']:
    print(f'     {k:8s} ' + '  '.join(f'{m}: {short[(k, m)][0] / short[(k, 384)][0]:.3f} / {short[(k, m)][1] / short[(k, 384)][1]:.3f}' for m in DIMS))
var = pca['site'][2] ** 2
print(f'   site passage vectors of model A: share of variance in the first 64 principal directions {var[:64].sum() / var.sum():.3f}, '
      f'128: {var[:128].sum() / var.sum():.3f}, 256: {var[:256].sum() / var.sum():.3f}; in the first 64 coordinates '
      f'{SV["A"]["vectors"][:, :64].astype(np.float64).var(axis=0).sum() / SV["A"]["vectors"].astype(np.float64).var(axis=0).sum():.3f}')
for k in SPECS:
    Vk = SV[k]['vectors'].astype(np.float64)
    e = (Vk ** 2).mean(axis=0)
    print(f'   model {k}: share of squared length in the first 64 / 128 / 256 coordinates: {e[:64].sum():.3f} / {e[:128].sum():.3f} / {e[:256].sum():.3f}')
OUT['short'] = {f'{k}|{m}': v for (k, m), v in short.items()}

# ======================================================================================================
print('\n5. How many queries does the comparison need? (Cranfield, model A against BM25, recall@100)')
dfull = np.array(MET['A']['r100']) - np.array(MET['BM25']['r100'])
print(f'   all 225 queries: mean difference {dfull.mean():+.4f}, standard deviation of the differences {dfull.std(ddof=1):.4f}, '
      f'standardized effect {dfull.mean() / dfull.std(ddof=1):.3f}')
rng = np.random.default_rng(20261117)
power = {}
for n in (25, 50, 100, 150, 225):
    sig = wrong = 0
    R = 2000
    for _ in range(R):
        d = dfull[rng.choice(len(dfull), n, replace=False)] if n < len(dfull) else dfull
        t = stats.ttest_1samp(d, 0.0)
        if t.pvalue < 0.05:
            sig += 1
            wrong += int(np.sign(d.mean()) != np.sign(dfull.mean()))
    power[n] = (sig / R, wrong / R)
    print(f'     {n:3d} queries drawn without replacement, {R} draws: paired t-test significant at 0.05 in {sig / R:.3f}; significant with the wrong sign {wrong / R:.4f}')
def need_n(d):
    return math.ceil(((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * d.std(ddof=1) / abs(d.mean())) ** 2)


need = need_n(dfull)
print(f'   normal approximation: queries for 80% power at two-sided 0.05: ((1.960 + 0.842) s / d)^2 = {need}')
d_nd = np.array(MET['A']['ndcg10']) - np.array(MET['BM25']['ndcg10'])
d_ab = np.array(MET['B']['ndcg10']) - np.array(MET['A']['ndcg10'])
print(f'   the same for model A minus BM25 in nDCG@10 (mean {d_nd.mean():+.4f}, sd {d_nd.std(ddof=1):.4f}): {need_n(d_nd):,}')
print(f'   the same for model B minus model A in nDCG@10 (mean {d_ab.mean():+.4f}, sd {d_ab.std(ddof=1):.4f}): {need_n(d_ab):,}; '
      f'to detect a difference of 0.01 with that sd: {math.ceil(((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * d_ab.std(ddof=1) / 0.01) ** 2):,}')
OUT['power'] = {str(n): v for n, v in power.items()}
OUT['power_need'] = {'r100': need, 'ndcg_a_bm25': need_n(d_nd)}

# ======================================================================================================
print('\n6. Worked problems')
# Problem 1: recall@k and nDCG@5 on a small ranking, exact up to the logarithms
grades = {'a': 3, 'b': 0, 'c': 2, 'd': 0, 'e': 1}            # ranked a..e; relevant also f (grade 3) and g (grade 1), not retrieved
all_grades = [3, 2, 1, 3, 1]
dcg5 = math.fsum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(grades.values(), 1))
idcg5 = math.fsum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(sorted(all_grades, reverse=True), 1))
print(f'   Problem 1: recall@5 = 3/5; DCG@5 = {dcg5:.4f}; ideal DCG@5 = {idcg5:.4f}; nDCG@5 = {dcg5 / idcg5:.4f}')
# Problem 2: exact sign-flip test on six differences
d6 = [Fr(12, 100), Fr(5, 100), Fr(-2, 100), Fr(9, 100), Fr(1, 100), Fr(7, 100)]
obs = abs(sum(d6))
count = sum(abs(sum(s * x for s, x in zip(signs, d6))) >= obs for signs in itertools.product((1, -1), repeat=6))
print(f'   Problem 2: differences {[str(x) for x in d6]}, mean {sum(d6) / 6} = {float(sum(d6) / 6):.4f}; sign assignments with |sum| >= {obs}: '
      f'{count} of 64; p = {Fr(count, 64)} = {float(Fr(count, 64)):.4f}')
# Problem 3: storage
NP = len(passages)
for m in (384, 256, 128, 64):
    print(f'   Problem 3: {NP:,} passages x {m} dimensions x 4 bytes = {NP * m * 4:,} bytes = {NP * m * 4 / 1e6:.2f} MB; '
          f'a corpus of 10 million passages: {10 ** 7 * m * 4 / 1e9:.2f} GB')
# Problem 4: an unjudged page at rank 2, three ways
def dcg3(gs):
    return math.fsum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(gs[:3], 1))


p4a = dcg3([2, 0, 1]) / dcg3([2, 1, 0])
p4b = dcg3([2, 1, 0]) / dcg3([2, 1, 0])
p4c = dcg3([2, 3, 1]) / dcg3([3, 2, 1])
print(f'   Problem 4: (a) {dcg3([2, 0, 1]):.4f} / {dcg3([2, 1, 0]):.4f} = {p4a:.4f}; (b) {p4b:.4f}; '
      f'(c) {dcg3([2, 3, 1]):.4f} / {dcg3([3, 2, 1]):.4f} = {p4c:.4f}')

# ---- the numbers as the page shows them ------------------------------------------------------------------
from siteruns import half_up  # noqa: E402
import os  # noqa: E402


def page(got, shown):
    if got != shown:
        assert os.environ.get('DENSE_DRAFT'), (got, shown)
        print(f'      [draft] computed {got}, script says {shown}')
    chk.text(shown)


def ci(t, signed=False):
    f = (lambda x: ('+' if x >= 0 else '−') + half_up(abs(x))) if signed else half_up
    return f'{f(t[0])} [{f(t[1])}, {f(t[2])}]'


assert top10 == ['658', '864', '856', '1008', '878', '857', '390', '627', '948', '391'] and gains == [0, 0, 2, 2, 0, 3, 0, 0, 0, 0]
assert ideal[:9] == [3, 3, 3, 3, 2, 2, 1, 1, 1] and len(rel) == 9
chk(dcg, '2.9300'); chk(idcg, '10.1208'); chk(dcg / idcg, '0.2895'); chk(2 / math.log2(5), '0.8614'); chk(3 / math.log2(7), '1.0686')
chk(siteruns.ndcg_cran(RUNS['BM25'][q], C.qrels[q]), '0.8071'); chk(siteruns.recall_cran(RUNS['BM25'][q], C.qrels[q], 10), '0.667')
assert siteruns.recall_cran(RUNS['A'][q], C.qrels[q], 100) == 1.0 == siteruns.recall_cran(RUNS['BM25'][q], C.qrels[q], 100)
CRAN_PAGE = {'BM25': ('0.368 [0.334, 0.403]', '0.397 [0.360, 0.436]', '0.737 [0.703, 0.772]'),
             'A': ('0.382 [0.347, 0.418]', '0.416 [0.377, 0.456]', '0.772 [0.739, 0.805]'),
             'B': ('0.382 [0.349, 0.417]', '0.416 [0.377, 0.456]', '0.777 [0.744, 0.808]')}
for k, cells in CRAN_PAGE.items():
    for m, shown in zip(('ndcg10', 'r10', 'r100'), cells):
        page(ci(OUT['cranfield'][k][m]), shown)
PAIR_PAGE = {'A|B|ndcg10': ('+0.001 [−0.012, +0.012]', '0.930', (88, 81)), 'A|B|r100': ('+0.005 [−0.006, +0.015]', '0.393', (31, 25)),
             'BM25|A|ndcg10': ('+0.014 [−0.012, +0.040]', '0.316', (107, 98)), 'BM25|A|r100': ('+0.035 [+0.010, +0.061]', '0.007', (70, 41)),
             'BM25|B|ndcg10': ('+0.014 [−0.012, +0.040]', '0.298', (106, 94)), 'BM25|B|r100': ('+0.040 [+0.017, +0.063]', '0.001', (72, 36))}
for key, (shown, p, wl) in PAIR_PAGE.items():
    r = OUT['cranfield_pairs'][key]
    page(ci((r['diff'], r['lo'], r['hi']), signed=True), shown)
    chk(r['p'], p)
    assert (r['w'], r['l']) == wl, (key, r['w'], r['l'])
chk(OUT['cranfield_pairs']['A|B|ndcg10']['w'] + OUT['cranfield_pairs']['A|B|ndcg10']['l'], '169')
SITE_PAGE = {'BM25F': ('0.942 [0.916, 0.966]', '0.905', '1.000', '0.753 [0.705, 0.796]', '0.978', '0.760'),
             'A': ('0.795 [0.749, 0.841]', '0.705', '0.950', '0.626 [0.568, 0.682]', '0.610', '0.788'),
             'B': ('0.803 [0.757, 0.848]', '0.720', '0.955', '0.638 [0.578, 0.695]', '0.608', '0.798')}
for k, (mrr, s1, s10, nd, j, cond) in SITE_PAGE.items():
    page(ci(OUT['site_ci'][k]['rr']), mrr); page(ci(OUT['site_ci'][k]['ndcg']), nd)
    chk(OUT['site'][k]['s1'], s1); chk(OUT['site'][k]['s10'], s10); chk(OUT['site'][k]['j10'], j); chk(OUT['site'][k]['cond'], cond)
sp = OUT['site_pairs']
for key, shown in (('BM25F|A|rr', '−0.147 [−0.192, −0.102]'), ('BM25F|B|rr', '−0.139 [−0.183, −0.096]'),
                   ('A|B|rr', '+0.008 [−0.016, +0.032]'), ('BM25F|A|cond', '+0.028 [−0.018, +0.074]'),
                   ('BM25F|B|cond', '+0.038 [−0.006, +0.080]'), ('A|B|ndcg', '+0.013 [−0.009, +0.034]'),
                   ('A|B|cond', '+0.010 [−0.007, +0.026]')):
    got = ci((sp[key]['diff'], sp[key]['lo'], sp[key]['hi']), signed=True)
    if got != shown:
        assert os.environ.get('DENSE_DRAFT'), (key, got, shown)
        print(f'      [draft] {key}: computed {got}, script says {shown}')
chk(sp['A|B|rr']['p'], '0.518'); assert (sp['A|B|rr']['w'], sp['A|B|rr']['l']) == (23, 26)
for key in ('0.147', '0.139', '[0.102, 0.192]', '[0.096, 0.183]', '[−0.016, +0.032]', '[−0.018, +0.074]', '[−0.006, +0.080]', '[−0.009, +0.034]',
            '[−0.007, +0.026]'):
    chk.text(key)
# "In nDCG@10 with unjudged pages counted as not relevant, model B minus model A is +0.013 ...; on judged pages only
# it is +0.010": the two are the 'ndcg' and 'cond' scorings, in that order
chk.text('not relevant, model B minus model A is +0.013'); chk.text('on judged pages only it is +0.010')
SHORT_PAGE = {16: ('0.120', '0.124', '0.246', '0.163', '0.180', '0.342'), 32: ('0.200', '0.203', '0.307', '0.369', '0.371', '0.531'),
              64: ('0.283', '0.285', '0.337', '0.577', '0.579', '0.649'), 128: ('0.346', '0.351', '0.360', '0.717', '0.701', '0.741'),
              256: ('0.368', '0.374', '0.364', '0.782', '0.776', '0.782'), 384: ('0.382', '0.382', '0.364', '0.795', '0.803', '0.789')}
for m, (a_, b_, p_, sa, sb, sp_) in SHORT_PAGE.items():
    chk(short[('A', m)][0], a_); chk(short[('B', m)][0], b_); chk(short[('A-pca', m)][0], p_)
    chk(short[('A', m)][1], sa); chk(short[('B', m)][1], sb); chk(short[('A-pca', m)][1], sp_)
RANDOM_PAGE = {   # m': (Gaussian Cranfield, Gaussian site, orthogonal Cranfield cell, orthogonal site cell)
    16: ('0.124', '0.186', '0.125 [0.114, 0.134]', '0.202 [0.189, 0.213]'),
    32: ('0.204', '0.393', '0.208 [0.198, 0.218]', '0.414 [0.398, 0.431]'),
    64: ('0.273', '0.578', '0.286 [0.280, 0.293]', '0.611 [0.596, 0.624]'),
    128: ('0.323', '0.697', '0.338 [0.336, 0.341]', '0.716 [0.711, 0.726]'),
    256: ('0.350', '0.745', '0.371 [0.368, 0.373]', '0.775 [0.770, 0.782]')}
for m, (gc, gs, oc, os_) in RANDOM_PAGE.items():
    chk(short[('A-random', m)][0][0], gc); chk(short[('A-random', m)][1][0], gs)
    page(ci(short[('A-orth', m)][0]), oc); page(ci(short[('A-orth', m)][1]), os_)
for m, shown in ((64, '[0.267, 0.283]'), (128, '[0.319, 0.327]'), (256, '[0.346, 0.355]')):
    page(f'[{half_up(short[("A-random", m)][0][1])}, {half_up(short[("A-random", m)][0][2])}]', shown)
assert max(abs(short[('A', m)][0] - short[('A-orth', m)][0][0]) for m in RANDOM_PAGE) < 0.0085     # "within 0.008"
assert max(abs(short[('B', m)][i] - short[('A', m)][i]) for m in DIMS for i in (0, 1)) < 0.02       # "within 0.02"
chk.text('scored within 0.02 of each other at every size tried')
# Where the Gaussian projection (median) lies against truncation and the orthogonal projection (median), per panel,
# at the shown precision. Cranfield: below both from 64 dimensions on. Site: below the orthogonal projection at
# every size; above truncation at 16 and 32, level at 64, below from 128 on.
r3 = lambda x: float(half_up(x))  # noqa: E731
for m in RANDOM_PAGE:
    g_c, g_s = r3(short[('A-random', m)][0][0]), r3(short[('A-random', m)][1][0])
    t_c, t_s = r3(short[('A', m)][0]), r3(short[('A', m)][1])
    o_c, o_s = r3(short[('A-orth', m)][0][0]), r3(short[('A-orth', m)][1][0])
    if m >= 64:
        assert g_c < t_c and g_c < o_c, ('Cranfield', m)
    assert g_s < o_s, ('site, orthogonal', m)
    if m <= 32:
        assert g_s > t_s, ('site, truncation', m)
    elif m == 64:
        assert abs(g_s - t_s) <= 0.0015, ('site, level', m)
    else:
        assert g_s < t_s, ('site, truncation', m)
chk(100 * short[('B', 256)][0] / short[('B', 384)][0], '97.8'); chk(100 * short[('B', 256)][1] / short[('B', 384)][1], '96.6')
chk(100 * short[('A', 256)][0] / short[('A', 384)][0], '96.4'); chk(100 * short[('A', 256)][1] / short[('A', 384)][1], '98.3')
eA = (SV['A']['vectors'].astype(np.float64) ** 2).mean(axis=0)
eB = (SV['B']['vectors'].astype(np.float64) ** 2).mean(axis=0)
chk(100 * eB[:64].sum(), '17.1'); chk(100 * eA[:64].sum(), '16.6'); chk(100 * 64 / 384, '16.7')
chk(100 * var[:64].sum() / var.sum(), '66.5')
for n, shown in ((25, '0.099'), (50, '0.210'), (100, '0.406'), (150, '0.665'), (225, '1.000')):
    chk(power[n][0], shown)
chk(dfull.mean(), '0.035'); chk(dfull.std(ddof=1), '0.196'); chk(dfull.mean() / dfull.std(ddof=1), '0.18')
chk(need, '244'); chk(need_n(d_nd), '1,730'); chk(d_nd.mean(), '0.014'); chk(d_nd.std(ddof=1), '0.202'); chk(d_ab.std(ddof=1), '0.092')
chk(math.ceil(((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * d_ab.std(ddof=1) / 0.01) ** 2), '660')
chk(dcg5, '8.8869'); chk(idcg5, '13.7340'); chk(dcg5 / idcg5, '0.6471'); chk(float(Fr(count, 64)), '0.094'); assert count == 6
chk(NP * 384 * 4, '17,301,504'); chk(NP * 384 * 4 / 1e6, '17.30'); chk(NP * 256 * 4 / 1e6, '11.53'); chk(NP * 128 * 4 / 1e6, '5.77')
chk(NP * 64 * 4 / 1e6, '2.88'); chk(1e7 * 384 * 4 / 1e9, '15.36'); chk(1e7 * 128 * 4 / 1e9, '5.12')
chk(NP * 384 * 4 / 1e6, '17.3'); chk(NP * 128 * 4 / 1e6, '5.8'); chk(1e7 * 384 * 4 / 1e9, '15.4'); chk(1e7 * 128 * 4 / 1e9, '5.1')
chk(p4a, '0.9639'); chk(p4c, '0.8428'); chk(dcg3([2, 3, 1]), '7.9165'); chk(dcg3([3, 2, 1]), '9.3928'); chk(dcg3([2, 1, 0]), '3.6309')
chk(sum(p.numel() for p in encode.model(spec=SPECS['A']).parameters()) / 1e6, '22.7')
chk(sum(p.numel() for p in encode.model(spec=SPECS['B']).parameters()) / 1e6, '24.1')
assert LAYERS == {'A': 6, 'B': 6}
# Public scores. Model B: ndcg_at_10 entries of the model-index in the metadata of its card (README.md at the
# pinned revision, read 2026-11-17), for the fifteen retrieval datasets of the first MTEB benchmark, CQADupstack
# as the card's combined entry. Model A: the Retrieval column of Table 1 of Muennighoff et al. (2023), row MiniLM-L6.
CARD_B = {'ArguAna': 49.58, 'ClimateFEVER': 22.42, 'CQADupstackRetrieval': 41.59, 'DBPedia': 32.19, 'FEVER': 56.45,
          'FiQA2018': 37.1, 'HotpotQA': 48.37, 'MSMARCO': 36.76, 'NFCorpus': 32.05, 'NQ': 44.44, 'QuoraRetrieval': 87.7,
          'SCIDOCS': 21.5, 'SciFact': 65.81, 'Touche2020': 17.09, 'TRECCOVID': 48.9}
assert len(CARD_B) == 15
# the other centring, of the pooled vectors before normalization (sentence-and-passage-encoders.py)
_spe = HERE / 'data' / 'sentence-and-passage-encoders.json'
if _spe.exists():
    chk(json.loads(_spe.read_text(encoding='utf-8'))['centered']['tuned/mean']['ndcg10'], '0.375')
chk(fmean(CARD_B.values()), '42.80'); chk(fmean(CARD_B.values()) - 41.95, '0.85'); chk.text('41.95')

# ---- fix round (2026-12-21): numbers the page states that were printed but not checked --------------------
# queries needed for the observed B minus A difference in nDCG@10, and that difference
chk(d_ab.mean(), '0.0005'); chk(need_n(d_ab), '233,167')
# "about twice what truncation does on both collections" at 16 dimensions
for i in (0, 1):
    assert 1.9 <= short[('A-pca', 16)][i] / short[('A', 16)][i] <= 2.2, ('about twice', i)
chk.text('about twice what truncation does on both collections')
# site: B minus A in reciprocal rank (0.008); judged-only differences against BM25F (+0.028, +0.038)
chk(sp['A|B|rr']['diff'], '0.008'); chk(sp['BM25F|A|cond']['diff'], '0.028'); chk(sp['BM25F|B|cond']['diff'], '0.038')
chk.text('MRR difference 0.008'); chk.text('+0.028'); chk.text('+0.038')
# BM25F's topical lead "by more than 0.11"; judged shares "61%" and "98%"; "four in ten" never judged
assert -sp['BM25F|A|ndcg']['diff'] > 0.11 and -sp['BM25F|B|ndcg']['diff'] > 0.11
chk.text('by more than 0.11')
chk(100 * OUT['site']['A']['j10'], '61'); chk(100 * OUT['site']['B']['j10'], '61'); chk(100 * OUT['site']['BM25F']['j10'], '98')
chk.text('61%'); chk.text('98%')
assert all(0.35 <= 1 - OUT['site'][k]['j10'] <= 0.45 for k in ('A', 'B')); chk.text('four in ten')
# site, first coordinates against the random orthogonal projection: "about the same from 128 up"
assert all(abs(short[('A', m)][1] - short[('A-orth', m)][1][0]) < 0.01 for m in (128, 256)); chk.text('about the same from 128 up')
# "lose about a quarter" / "keep about three quarters" at 64 dimensions, both models, both collections
assert all(0.70 <= short[(k, 64)][i] / short[(k, 384)][i] <= 0.78 for k in ('A', 'B') for i in (0, 1))
chk.text('about a quarter'); chk.text('about three quarters')
# Problem 3's other gigabyte figures; recall@10 of query 185
chk(1e7 * 256 * 4 / 1e9, '10.24'); chk(1e7 * 64 * 4 / 1e9, '2.56')
chk(len(set(rel) & set(RUNS['A'][q][:10])) / len(rel), '0.333')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'evaluating.json').write_text(json.dumps(OUT, indent=1, sort_keys=True, default=str) + '\n', encoding='utf-8')
print(f'\nwrote data/evaluating.json; {time.perf_counter() - T0:.0f} s')
chk.done(SLUG)
