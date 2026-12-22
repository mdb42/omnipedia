"""late-interaction-and-colbert: MaxSim by hand, exhaustive late-interaction ranking of Cranfield, inference-time
ablations, index sizes, and ColBERTv2's residual compression reimplemented and measured.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, SciPy,
PyTorch, transformers, sentence-transformers, ir_datasets. Models (pinned in lsr_models.py and encode.py):
colbert-ir/colbertv2.0 at c1e84128e85ef755c096a95bdb06b47793b13acf and sentence-transformers/all-MiniLM-L6-v2 at
1110a243fdf4706b3f48f1d95db1a4f5529b4d41. Token vectors are cached in <system temp>/dense-retrieval-cache.

Compression runs: k-means with 30 seeds (0..29), on a sample of 65,536 vectors, 10 iterations each, cached per
seed in <system temp>/dense-retrieval-cache/neural-ranking/; `python late-interaction-and-colbert.py --kmeans A B`
fills seeds A..B-1 (one process per pair of arguments). Medians and interquartile ranges over the 30 seeds.

Writes data/late-interaction-and-colbert.json. DENSE_DRAFT=1 reports page mismatches instead of stopping.
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr2common as N  # noqa: E402
import lsr_models as LM  # noqa: E402

SLUG = 'late-interaction-and-colbert'
DATA = HERE / 'data'
OUT = DATA / f'{SLUG}.json'
KCACHE = LM.CACHE / 'neural-ranking' / 'kmeans'
chk = N.Checks()
res = {}
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title}')


C = N.cran()
cb = LM.cran_colbert()
doc_ids = cb['doc_ids']
qids = sorted(C.queries, key=int)
qpos = {q: i for i, q in enumerate(cb['query_ids'])}
docnum = np.array([int(d) for d in doc_ids])
judged = [C.qrels[q] for q in qids]
DV = np.concatenate([d.astype(np.float32) for d in cb['docs']])      # all document token vectors
lens = np.array([len(d) for d in cb['docs']])
starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
owner = np.repeat(np.arange(len(lens)), lens)
QV = [cb['queries'][qpos[q]].astype(np.float32) for q in qids]
QT = [cb['query_tokens'][qpos[q]] for q in qids]


# ---- residual compression: definitions (runs below) ----------------------------------------------------------
# The reference indexer (collection_indexer.py at cc4f3dc) picks 2^floor(log2(16 sqrt(n))) centroids, trains k-means
# on sampled passages (for a collection this small, all of them) minus a 5% held-out share of the vectors, and sets
# the residual buckets from the held-out residuals. REDUCED HERE for time: k-means on a random sample of 65,536 of
# the vectors, 10 iterations (the checkpoint's setting is 20), then every vector assigned to its nearest centroid;
# the held-out share is 5% of the vectors outside the sample. Seeds 0..29.
def n_centroids(n):
    return int(2 ** math.floor(math.log2(16 * math.sqrt(n))))


n_vec = int(lens.sum())
K = n_centroids(n_vec)
SAMPLE, ITERS = 65536, 10


def _assign(X, Cn):
    out = np.empty(len(X), np.int64)
    c2 = (Cn * Cn).sum(1)[None, :]
    for s in range(0, len(X), 16384):
        blk = X[s:s + 16384]
        out[s:s + 16384] = (c2 - 2 * blk @ Cn.T).argmin(1)
    return out


def kmeans(seed):
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(DV))
    sample, rest = perm[:SAMPLE], perm[SAMPLE:]
    heldout = rest[:int(0.05 * len(DV))]
    X = DV[sample]
    Cn = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(ITERS):
        a = _assign(X, Cn)
        sums = np.zeros_like(Cn)
        np.add.at(sums, a, X)
        cnt = np.bincount(a, minlength=K)
        nz = cnt > 0
        Cn[nz] = sums[nz] / cnt[nz, None]
    return Cn.astype(np.float32), _assign(DV, Cn), heldout


def seed_file(seed):
    return KCACHE / f'cran-K{K}-s{SAMPLE}-i{ITERS}-seed{seed}.npz'


if '--kmeans' in sys.argv:
    a, b = int(sys.argv[sys.argv.index('--kmeans') + 1]), int(sys.argv[sys.argv.index('--kmeans') + 2])
    KCACHE.mkdir(parents=True, exist_ok=True)
    for seed in range(a, b):
        f = seed_file(seed)
        if f.exists():
            continue
        t = time.perf_counter()
        Cn, assign, heldout = kmeans(seed)
        tmp = f.with_name(f.stem + f'.{os.getpid()}.tmp.npz')
        np.savez(tmp, C=Cn, assign=assign, heldout=heldout)
        os.replace(tmp, f)
        print(f'seed {seed}: {time.perf_counter() - t:.0f} s', flush=True)
    sys.exit()


def reference_codec(Cn):
    """As the reference code does after k-means (collection_indexer._train_kmeans; residual.compress_into_codes):
    centroids scaled to unit length, each vector assigned to the centroid of largest dot product."""
    Cu = (Cn / np.linalg.norm(Cn, axis=1, keepdims=True)).astype(np.float32)
    assign = np.empty(len(DV), np.int64)
    for s in range(0, len(DV), 16384):
        assign[s:s + 16384] = (DV[s:s + 16384] @ Cu.T).argmax(1)
    return Cu, assign


def compress(Cu, assign, heldout, bits):
    """Centroid plus a residual quantized to 2^bits values per dimension: cutoffs at the quantiles i/2^bits of
    the held-out residual values (all dimensions pooled) and reconstruction values at (i + 0.5)/2^bits; the
    reconstruction is scaled back to unit length (residual.decompress). bits = 0: the unit centroid alone."""
    if bits == 0:
        return Cu[assign]
    R = DV - Cu[assign]
    nb = 2 ** bits
    flat = R[heldout].ravel()
    cutoffs = np.quantile(flat, np.arange(1, nb) / nb)
    values = np.quantile(flat, (np.arange(nb) + 0.5) / nb)
    codes = np.searchsorted(cutoffs, R, side='left')      # torch.bucketize(x, cutoffs) with right=False
    V = Cu[assign] + values[codes].astype(np.float32)
    return (V / np.linalg.norm(V, axis=1, keepdims=True)).astype(np.float32)


def maxsim_all(Q, V=DV, how='max'):
    """Late-interaction scores of every abstract: sum over query vectors of the best (or mean) similarity."""
    sim = Q @ V.T                                         # (nq, n_vectors)
    if how == 'max':
        per = np.maximum.reduceat(sim, starts, axis=1)     # (nq, n_docs)
    else:
        per = np.add.reduceat(sim, starts, axis=1) / lens
    return per.sum(axis=0)


def ranking(sc):
    o = np.lexsort((docnum, -sc))
    return [doc_ids[i] for i in o]


def run(score_fn):
    return [ranking(score_fn(i)) for i in range(225)]


def measures(runs):
    return [N.measure(runs[i], judged[i]) for i in range(225)]


def mean(rows, k='ndcg10'):
    return N.fmean([r[k] for r in rows])


# ---- the collection as token vectors -------------------------------------------------------------------
show('index size')
n_vec = int(lens.sum())
res['n_vectors'] = n_vec
res['mean_len'] = float(lens.mean())
res['max_len'] = int(lens.max())
tok = LM.colbert()[0]
full = [len(tok.encode(t, add_special_tokens=False)) for t in LM._cran_texts()['doc_texts']]
res['truncated'] = sum(1 for x in full if x > LM.DOC_MAXLEN - 3)     # [CLS], [D], [SEP] take 3 of the 180 positions
res['truncated_512'] = sum(1 for x in full if x > 512 - 3)
print('document vectors', n_vec, 'mean per abstract', lens.mean(), 'max', lens.max(),
      'abstracts longer than 177 word pieces (cut):', res['truncated'], '; longer than 509:', res['truncated_512'])
res['bytes16'] = n_vec * 128 * 2
res['bytes_single'] = 1400 * 384 * 4
print('16-bit storage', res['bytes16'], 'bytes; one 384-float vector per abstract', res['bytes_single'])

# ---- worked MaxSim: query 185 against abstracts 856 (relevant) and 658 (not judged relevant) ------------
show('query 185 by hand')
i185 = qids.index('185')
Q185 = QV[i185]
print('query tokens', QT[i185])
res['q185_tokens'] = QT[i185]
for d in ('856', '658', '864'):
    j = doc_ids.index(d)
    Dm = cb['docs'][j].astype(np.float32)
    sim = Q185 @ Dm.T
    best = sim.argmax(axis=1)
    rows = [(QT[i185][i], cb['doc_tokens'][j][best[i]], float(sim[i, best[i]])) for i in range(32)]
    total = math.fsum(r[2] for r in rows)
    real = [r for i, r in enumerate(rows) if QT[i185][i] != '[MASK]']
    masks = [r for i, r in enumerate(rows) if QT[i185][i] == '[MASK]']
    res[f'q185_{d}'] = {'rows': rows, 'total': total, 'real': math.fsum(r[2] for r in real),
                        'masks': math.fsum(r[2] for r in masks), 'n_doc_vectors': len(Dm)}
    print(d, 'vectors', len(Dm), 'score', round(total, 4), 'real-token part', round(res[f'q185_{d}']['real'], 4),
          'mask part', round(res[f'q185_{d}']['masks'], 4))
    for r in rows[:9]:
        print('   ', r[0], '->', r[1], round(r[2], 4))
    from collections import Counter
    print('    mask vectors matched to', Counter(r[1] for r in masks).most_common(6))
    res[f'q185_{d}']['mask_targets'] = Counter(r[1] for r in masks).most_common(8)
    if d == '856':   # for the figure
        res['q185_856_sim'] = [[round(float(x), 4) for x in row] for row in sim]
        res['d856_tokens'] = cb['doc_tokens'][j]

# where the gap between 856 and 658 comes from: each query vector's best-match difference, grouped by what it
# matches in 856 (the two words "experimental" and "studies", directly or through [Q] and the mask vectors)
r856, r658 = res['q185_856']['rows'], res['q185_658']['rows']
diffs = [a[2] - b[2] for a, b in zip(r856, r658)]
gap_total = math.fsum(diffs)
two = math.fsum(d for d, a in zip(diffs, r856) if a[1] in ('experimental', 'studies'))
words = math.fsum(d for d, a in zip(diffs, r856) if a[0] in ('experimental', 'studies'))
qmark = math.fsum(d for d, a in zip(diffs, r856) if a[0] == '[unused0]' and a[1] in ('experimental', 'studies'))
masks2 = math.fsum(d for d, a in zip(diffs, r856) if a[0] == '[MASK]' and a[1] in ('experimental', 'studies'))
res['gap_856_658'] = {'total': gap_total, 'two_words': two, 'words': words, 'qmark': qmark, 'masks': masks2}
print('gap 856 - 658:', res['gap_856_658'])

# ---- exhaustive ranking ---------------------------------------------------------------------------------
show('Cranfield, exhaustive late interaction (225 queries)')
t = time.perf_counter()
colbert_scores = [maxsim_all(QV[i]) for i in range(225)]
res['score_time_s'] = time.perf_counter() - t
runs = {'ColBERTv2': [ranking(s) for s in colbert_scores]}
L = {q: N.bm25_scores(C.queries[q]) for q in qids}
runs['BM25'] = [N.rank_of_scores(L[q])[:1000] for q in qids]
d_ids, d_qids, S = N.dense_scores()
assert d_ids == doc_ids
runs['dense'] = [ranking(S[d_qids.index(q)]) for q in qids]
M = {k: measures(v) for k, v in runs.items()}
for k in M:
    print(k, {m: round(mean(M[k], m), 4) for m in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')})
res['main'] = {k: {m: mean(M[k], m) for m in ('ndcg10', 'r10', 'r100', 'r1000', 'ap')} for k in M}
for a, b in (('BM25', 'ColBERTv2'), ('dense', 'ColBERTv2')):
    for m in ('ndcg10', 'r100'):
        p = N.paired([r[m] for r in M[a]], [r[m] for r in M[b]])
        res[f'{b}_vs_{a}_{m}'] = p
        print(f'{b} - {a} {m}: {p["diff"]:+.4f} t {p["t"]:.2f} p {p["p"]:.4f} rand {p["p_rand"]:.4f} '
              f'[{p["lo"]:+.4f}, {p["hi"]:+.4f}] +{p["wins"]} -{p["losses"]}')
print('scoring all 225 queries exhaustively took', round(res['score_time_s'], 1), 's on this machine')
r185 = runs['ColBERTv2'][i185]
res['q185_top10'] = r185[:10]
res['q185_ndcg'] = N.SR.ndcg_cran(r185, judged[i185])
print('query 185 top 10', r185[:10], 'nDCG@10', res['q185_ndcg'])

# ---- inference-time variants of the scoring rule ---------------------------------------------------------
show('variants (same trained model, changed at query time)')
var = {}
# (a) only the vectors of the real query tokens ([CLS], [Q], words, [SEP]); the [MASK] vectors dropped
var['no mask vectors in the sum'] = [ranking(maxsim_all(QV[i][[k for k, t in enumerate(QT[i]) if t != '[MASK]']]))
                                     for i in range(225)]
# (b) queries encoded without [MASK] padding at all (input [CLS] [Q] words [SEP])
t = time.perf_counter()
torch = LM._torch()
qtexts = [LM._cran_texts()['query_texts'][qpos[q]] for q in qids]
tq = LM.colbert()[0]
nomask = []
for text in qtexts:
    ids = tq(text, add_special_tokens=True, truncation=True, max_length=31)['input_ids']
    ids = torch.tensor([ids[:1] + [tq.convert_tokens_to_ids('[unused0]')] + ids[1:]])
    V = LM._colbert_forward(ids, torch.ones_like(ids)).numpy()[0]
    nomask.append(V.astype(np.float16).astype(np.float32))
var['queries encoded without [MASK] padding'] = [ranking(maxsim_all(nomask[i])) for i in range(225)]
# (c) mean in place of max (the paper's ablation [B] changed the training; here only the scoring)
var['average similarity in place of MaxSim'] = [ranking(maxsim_all(QV[i], how='mean')) for i in range(225)]
# Since the [MASK] positions are masked out of attention, the real tokens' vectors cannot depend on them: (a) and
# (b) must give the same vectors (up to the float16 storage) and the same rankings.
for i in range(225):
    real = QV[i][[k for k, t in enumerate(QT[i]) if t != '[MASK]']]
    assert real.shape == nomask[i].shape and np.abs(real - nomask[i]).max() < 2e-3
res['nomask_same_rankings'] = sum(1 for i in range(225) if var['no mask vectors in the sum'][i][:10] ==
                                  var['queries encoded without [MASK] padding'][i][:10])
print('identical top 10 with and without padding:', res['nomask_same_rankings'], 'of 225')
# (d) whole abstracts: encoded with up to 512 positions in place of the checkpoint's 180
cbl = LM.cran_colbert(512)
DVl = np.concatenate([d.astype(np.float32) for d in cbl['docs']])
lens_l = np.array([len(d) for d in cbl['docs']])
starts_l = np.concatenate([[0], np.cumsum(lens_l)[:-1]])
res['long_vectors'] = int(lens_l.sum())
res['long_max'] = int(lens_l.max())


def maxsim_long(Q):
    return np.maximum.reduceat(Q @ DVl.T, starts_l, axis=1).sum(axis=0)


var['abstracts read up to 512 word pieces'] = [ranking(maxsim_long(QV[i])) for i in range(225)]
for k, v in var.items():
    M[k] = measures(v)
    p = N.paired([r['ndcg10'] for r in M['ColBERTv2']], [r['ndcg10'] for r in M[k]])
    p100 = N.paired([r['r100'] for r in M['ColBERTv2']], [r['r100'] for r in M[k]])
    res[f'var_{k}'] = {'ndcg10': mean(M[k]), 'r100': mean(M[k], 'r100'), 'p': p, 'p100': p100}
    print(f'    R@100 diff {p100["diff"]:+.4f} p {p100["p"]:.4f}')
    print(f'{k:42s} nDCG@10 {mean(M[k]):.4f} R@100 {mean(M[k], "r100"):.4f}  vs full: {p["diff"]:+.4f} p {p["p"]:.4f}')

# ---- MaxSim on vectors never trained for it: the pair-trained MiniLM bi-encoder's token vectors ------------
show('MaxSim over the pair-trained MiniLM (all-MiniLM-L6-v2) token vectors')
cache = LM.CACHE / 'neural-ranking' / 'minilm-token-vectors.npz'
texts = LM._cran_texts()
if not cache.exists():
    m = N.encode.model()
    def toks(xs):
        out = m.encode(xs, output_value='token_embeddings', batch_size=32, convert_to_numpy=False,
                       show_progress_bar=False)
        return [np.asarray(o.cpu().numpy(), dtype=np.float32) for o in out]
    dv = toks(texts['doc_texts'])
    qv = toks(texts['query_texts'])
    np.savez(cache, dvec=np.concatenate(dv), dlen=np.array([len(x) for x in dv]),
             qvec=np.concatenate(qv), qlen=np.array([len(x) for x in qv]))
z = np.load(cache)
mdv, mql = z['dvec'], z['qlen']
mdl = z['dlen']
mdv = mdv / np.linalg.norm(mdv, axis=1, keepdims=True)
mqv = z['qvec'] / np.linalg.norm(z['qvec'], axis=1, keepdims=True)
qcut = np.concatenate([[0], np.cumsum(mql)])
mstarts = np.concatenate([[0], np.cumsum(mdl)[:-1]])
order_q = [texts['query_ids'].index(q) for q in qids]


def minilm_maxsim(i, how='max'):
    j = order_q[i]
    Q = mqv[qcut[j]:qcut[j + 1]]
    sim = Q @ mdv.T
    per = np.maximum.reduceat(sim, mstarts, axis=1) if how == 'max' else np.add.reduceat(sim, mstarts, axis=1) / mdl
    return per.sum(axis=0)


runs['MiniLM MaxSim'] = [ranking(minilm_maxsim(i)) for i in range(225)]
M['MiniLM MaxSim'] = measures(runs['MiniLM MaxSim'])
res['minilm_maxsim'] = {m: mean(M['MiniLM MaxSim'], m) for m in ('ndcg10', 'r100')}
res['minilm_vectors'] = int(mdl.sum())
p = N.paired([r['ndcg10'] for r in M['dense']], [r['ndcg10'] for r in M['MiniLM MaxSim']])
res['minilm_maxsim_vs_dense'] = p
print('MiniLM token MaxSim', res['minilm_maxsim'], 'vs its pooled vector: diff', round(p['diff'], 4), 'p', round(p['p'], 4))

# ---- propositions checked on the data -----------------------------------------------------------------------
show('propositions')
# P2: sum_i max_j >= sum_i mean_j = L_q * (mean query vector . mean document vector)
worst = 0.0
for i in range(0, 225, 5):
    Q = QV[i]
    for j in range(0, 1400, 7):
        Dm = cb['docs'][j].astype(np.float32)
        sim = Q @ Dm.T
        lhs = sim.max(axis=1).sum()
        avg = sim.mean(axis=1).sum()
        assert lhs >= avg - 1e-5
        assert abs(avg - len(Q) * float(Q.mean(axis=0) @ Dm.mean(axis=0))) < 1e-3
        assert lhs <= len(Q) + 1e-3
print('P2/P3 checked on 45 x 200 query-abstract pairs')
# the average-similarity rule is a single-vector model: it ranks by (mean query vector) . (mean document vector)
dmean = np.add.reduceat(DV, starts, axis=0) / lens[:, None]
same = 0
for i in range(225):
    a = maxsim_all(QV[i], how='mean')
    b = len(QV[i]) * (dmean @ QV[i].mean(axis=0))
    assert np.abs(a - b).max() < 1e-3
    same += ranking(b)[:10] == var['average similarity in place of MaxSim'][i][:10]
res['avg_equiv_same_top10'] = same
print('average similarity = L_q x dot of mean vectors (all 225 queries); identical top 10:', same)


# ---- residual compression: runs ------------------------------------------------------------------------------
res['K'] = K
print('\ncentroids by the indexer rule 2^floor(log2(16 sqrt(n))):', K)
show('residual compression, 30 seeds')
seeds = [s for s in range(30) if seed_file(s).exists()]
print('seeds available', len(seeds))
comp = {b: {'ndcg10': [], 'r100': [], 'err': [], 'top10_same': [], 'max_err': []} for b in (0, 1, 2)}
base_top = [r[:10] for r in runs['ColBERTv2']]
bound_checked = 0
# --reuse-compression: take the 30 seeds' results from the last full run's JSON (drafting only; the 13-minute
# loop below is what produced them, and a normal run repeats it)
CODEC = 'reference: unit centroids, dot-product assignment, renormalized reconstruction'
_old = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
if '--reuse-compression' in sys.argv and _old.get('compression_seeds') == seeds and _old.get('codec') == CODEC:
    comp = {int(k): v for k, v in _old['compression_raw'].items()}
    bound_checked = _old.get('bound_checked', 45)
    seeds_to_run = []
else:
    seeds_to_run = seeds
for seed in seeds_to_run:
    z = np.load(seed_file(seed))
    Cu, assign = reference_codec(z['C'])
    heldout = z['heldout']
    for bits in (0, 1, 2):
        Vr = compress(Cu, assign, heldout, bits)
        dist = np.linalg.norm(DV - Vr, axis=1)
        scores = [maxsim_all(QV[i], V=Vr) for i in range(225)]
        if seed == seeds[0]:   # Proposition: |S - S~| <= sum_i max_j |q_i . (d_j - d~_j)| <= L_q * max_j |d_j - d~_j|
            for i in range(0, 225, 15):
                per_doc_max = np.maximum.reduceat(dist, starts)
                gap = np.abs(scores[i] - colbert_scores[i])
                assert (gap <= len(QV[i]) * per_doc_max + 1e-3).all()
                bound_checked += 1
        rr = [ranking(s) for s in scores]
        mm = measures(rr)
        comp[bits]['ndcg10'].append(mean(mm))
        comp[bits]['r100'].append(mean(mm, 'r100'))
        comp[bits]['err'].append(float(dist.mean()))
        comp[bits]['max_err'].append(float(dist.max()))
        comp[bits]['top10_same'].append(sum(1 for i in range(225) if rr[i][:10] == base_top[i]))
    print('seed', seed, {b: round(comp[b]['ndcg10'][-1], 4) for b in comp}, flush=True)
print('error bound checked for', bound_checked, 'query x compression cases')
res['bound_checked'] = bound_checked
res['compression'] = {b: {k: (N.SR.median_iqr(v) if v else None) for k, v in comp[b].items()} for b in comp}
res['compression_raw'] = comp
res['compression_seeds'] = seeds
res['codec'] = CODEC
for b in comp:
    print(b, 'bits:', {k: tuple(round(x, 4) for x in v) if v else None for k, v in res['compression'][b].items()})
res['bytes_per_vector'] = {0: 4, 1: 4 + 16, 2: 4 + 32, 'fp16': 256}
# worked problem 5: query 185 and abstract 856, seed 0, 2 bits
z = np.load(seed_file(0))
_Cu, _as = reference_codec(z['C'])
Vr = compress(_Cu, _as, z['heldout'], 2)
j856 = doc_ids.index('856')
sl = slice(starts[j856], starts[j856] + lens[j856])
maxerr = float(np.linalg.norm(DV[sl] - Vr[sl], axis=1).max())
s_new = float((Q185 @ Vr[sl].T).max(axis=1).sum())
s_old = float((Q185 @ DV[sl].T).max(axis=1).sum())
E = DV[sl] - Vr[sl]                                    # the errors of the abstract's vectors
proj = np.abs(Q185 @ E.T)                              # |q_i . e_j|
first = float(proj.max(axis=1).sum())                  # sum_i max_j |q_i . e_j|, the first bound
m_old, m_new = (Q185 @ DV[sl].T).max(axis=1), (Q185 @ Vr[sl].T).max(axis=1)
moved = float(np.abs(m_old - m_new).sum())             # sum_i |change of the i-th best match|
fell = int((m_new < m_old).sum())
cosabs = float((proj / np.linalg.norm(E, axis=1)[None, :]).mean())
res['wp5'] = {'maxerr': maxerr, 'bound': 32 * maxerr, 'old': s_old, 'new': s_new, 'first': first,
              'moved': moved, 'fell': fell, 'cosabs': cosabs, 'n_vec': int(lens[j856])}
print('worked problem 5:', res['wp5'])
r2 = res['compression_raw'][2]['r100']
res['r100_2bit_range'] = (min(r2), max(r2))
print('2-bit recall@100 over the 30 seeds: min', min(r2), 'max', max(r2))
DATA.mkdir(exist_ok=True)   # written before the page checks too, so a failed check does not lose a long run
OUT.write_text(json.dumps(res, indent=0, default=float) + '\n', encoding='utf-8')

# ---- page checks ---------------------------------------------------------------------------------------------
show('page checks')


def eq(value, shown, what='', m=False):
    """An integer shown on the page; m=True: written inside mathematics with {,} as the thousands separator."""
    assert f'{value:,}'.replace(',', '{,}' if m else ',') == shown, (what, value, shown)
    chk.text(shown, what)


masks = [sum(1 for t in x if t == '[MASK]') for x in QT]
print('mask vectors per query: min', min(masks), 'median', float(np.median(masks)), 'max', max(masks),
      '; queries with none', sum(1 for x in masks if x == 0))
qlen = [len(tok.encode(t, add_special_tokens=False)) for t in qtexts]
cutq = sum(1 for x in qlen if x > LM.QUERY_MAXLEN - 3)
print('queries longer than 29 word pieces (cut):', cutq)
eq(max(masks), '23'); eq(int(np.median(masks)), '9'); eq(sum(1 for x in masks if x == 0), '43'); eq(cutq, '38')
eq(n_vec, '198,189'); chk(res['mean_len'], '141.6'); eq(res['truncated'], '756'); eq(res['truncated_512'], '23')
eq(res['bytes16'], '50,736,384'.replace(',', '{,}'), m=True); eq(res['bytes_single'], '2,150,400'); chk(res['bytes16'] / res['bytes_single'], '23.6')
eq(32 * n_vec * 128, '811{,}782{,}144', m=True); eq(1400 * 384, '537{,}600', m=True); chk(32 * n_vec * 128 / (1400 * 384), '1,510')
chk(32 * res['mean_len'] * 128 / 1000, '580', 'thousand MACs per pair')
for d, rows_shown in (('856', [('[CLS]', '[CLS]', '0.706'), ('[unused0]', 'experimental', '0.902'),
                              ('experimental', 'experimental', '0.914'), ('studies', 'studies', '0.910'),
                              ('on', 'the', '0.697'), ('panel', 'panel', '0.904'), ('flutter', 'flutter', '0.902'),
                              ('.', 'flutter', '0.883'), ('[SEP]', '[CLS]', '0.698')]),):
    rows = res[f'q185_{d}']['rows']
    for r, (qt, dt, shown) in zip(rows, rows_shown):
        assert (r[0], r[1]) == (qt, dt), (r, qt, dt)
        chk(r[2], shown, qt)
assert sum(1 for row in res['q185_856_sim'] if int(np.argmax(row)) < 27) == 31   # figure caption
chk(res['q185_856']['real'], '7.516'); chk(res['q185_856']['masks'], '20.369'); chk(res['q185_856']['total'], '27.885')
eq(res['q185_856']['n_doc_vectors'], '159'); eq(res['q185_658']['n_doc_vectors'], '164'); eq(res['q185_864']['n_doc_vectors'], '58')
assert dict(res['q185_856']['mask_targets'][:4]) == {'flutter': 9, 'panel': 6, 'studies': 4, 'experimental': 4}
r658 = res['q185_658']['rows']
chk(r658[5][2], '0.910'); chk(r658[6][2], '0.881'); chk(r658[2][2], '0.707'); assert r658[3][1] == 'review'
chk(r658[3][2], '0.342'); chk(res['q185_658']['total'], '23.203')
r864 = res['q185_864']['rows']
assert r864[2][1] == r864[3][1] == 'results'
chk(r864[2][2], '0.226'); chk(r864[3][2], '0.390'); chk(res['q185_864']['total'], '21.037')
assert res['q185_top10'] == ['856', '857', '1008', '390', '766', '15', '858', '627', '658', '948']
chk(res['q185_ndcg'], '0.732')
for name, key in (('BM25', 'BM25'), ('dense', 'dense'), ('ColBERTv2', 'ColBERTv2')):
    for m in ('ndcg10', 'r10', 'r100', 'r1000'):
        chk(res['main'][key][m], N.half_up(res['main'][key][m], 3), f'{key} {m}')
p = res['ColBERTv2_vs_BM25_ndcg10']
chk(p['diff'], '-0.001'); chk(p['t'], '-0.11'); chk(p['p'], '0.91'); eq(p['wins'], '99'); eq(p['losses'], '91')
p = res['ColBERTv2_vs_BM25_r100']; chk(p['diff'], '0.012'); chk(p['p'], '0.28')
p = res['ColBERTv2_vs_dense_ndcg10']; chk(p['diff'], '-0.015'); chk(p['p'], '0.26')
p = res['ColBERTv2_vs_dense_r100']; chk(p['diff'], '-0.024'); chk(p['p'], '0.065')
eq(res['long_vectors'], '270,397')
v = res['var_abstracts read up to 512 word pieces']
chk(v['ndcg10'], '0.380'); chk(v['p']['diff'], '0.013'); chk(v['p']['p'], '0.035'); chk(v['r100'], '0.752')
chk(v['p100']['p'], '0.62')
v = res['var_no mask vectors in the sum']
chk(v['ndcg10'], '0.348'); chk(-v['p']['diff'], '0.019'); chk(v['p']['p'], '0.0003')
eq(res['nomask_same_rankings'], '225')
v = res['var_average similarity in place of MaxSim']
chk(v['ndcg10'], '0.219'); chk(-v['p']['diff'], '0.148'); assert v['p']['p'] < 0.0001
eq(res['avg_equiv_same_top10'], '225')
chk(res['minilm_maxsim']['ndcg10'], '0.383'); chk(res['minilm_maxsim_vs_dense']['p'], '0.89')
eq(res['K'], '4{,}096', m=True)
cm = res['compression']
for b, nd, r100, err, same in ((0, ('0.343', '0.340', '0.345'), ('0.754', '0.752', '0.757'), '0.448', (0, 0, 0)),
                               (1, ('0.363', '0.361', '0.364'), ('0.755', '0.753', '0.758'), '0.296', (1, 0, 1)),
                               (2, ('0.368', '0.366', '0.369'), ('0.754', '0.752', '0.755'), '0.192', (8.5, 7, 10))):
    for x, s in zip(cm[b]['ndcg10'], nd):
        chk(x, s, f'{b} ndcg')
    for x, s in zip(cm[b]['r100'], r100):
        chk(x, s, f'{b} r100')
    chk(cm[b]['err'][0], err)
    assert tuple(cm[b]['top10_same']) == same
chk(res['main']['ColBERTv2']['ndcg10'] - cm[0]['ndcg10'][0], '0.024')
chk(cm[2]['max_err'][0], '0.870'); chk(32 * cm[2]['max_err'][0], '27.8')
chk(res['r100_2bit_range'][0], '0.750'); chk(res['r100_2bit_range'][1], '0.759')
assert res['r100_2bit_range'][0] > res['main']['ColBERTv2']['r100']
g = res['gap_856_658']
chk(g['total'], '4.682'); chk(g['two_words'], '4.042'); chk(g['words'], '0.775'); chk(g['qmark'], '0.228'); chk(g['masks'], '3.039')
assert len(res['compression_seeds']) == 30 and res['bound_checked'] == 45
chk(res['wp5']['maxerr'], '0.391'); chk(res['wp5']['bound'], '12.5'); assert res['wp5']['n_vec'] == 159
w5 = res['wp5']; print('WP5', w5)
chk(w5['cosabs'], '0.094'); chk(w5['first'], '3.30'); chk(w5['moved'], '0.282'); eq(w5['fell'], '29')
r2all = res['compression_raw'][2]['r100']
assert all(x > res['main']['ColBERTv2']['r100'] for x in r2all); chk(float(np.median(r2all)), '0.754')
chk(res['wp5']['old'], '27.885')
chk(res['wp5']['new'], '27.623'); chk(res['wp5']['old'] - res['wp5']['new'], '0.263')
# worked problems 1 to 3, exact
from fractions import Fraction as Fr
q1, q2 = (Fr(1), Fr(0)), (Fr(3, 5), Fr(4, 5))
A = [(Fr(4, 5), Fr(3, 5)), (Fr(0), Fr(1))]
Bv = [(Fr(24, 25), Fr(7, 25))]
dot = lambda u, v: u[0] * v[0] + u[1] * v[1]
SA = max(dot(q1, a) for a in A) + max(dot(q2, a) for a in A)
SB = dot(q1, Bv[0]) + dot(q2, Bv[0])
assert SA == SB == Fr(44, 25)
avgA = sum(dot(q1, a) for a in A) / 2 + sum(dot(q2, a) for a in A) / 2
assert avgA == Fr(32, 25) and avgA == 2 * dot(((q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2), ((A[0][0] + A[1][0]) / 2, (A[0][1] + A[1][1]) / 2))
chk(float(Fr(88, 100)) / math.sqrt(0.8), '0.984')
assert 32 * 10000 * 60 * 128 == 2_457_600_000 and 10000 * 60 * 128 * 2 == 153_600_000 and 10000 * 768 * 2 == 15_360_000
assert dot(q1, A[1]) + dot(q2, A[0]) == Fr(24, 25)
# ---- added in the fix round (no output): values on the page that the checks above did not cover -----------
p = res['ColBERTv2_vs_BM25_ndcg10']; chk(p['lo'], '-0.024'); chk(p['hi'], '0.021')
p = res['ColBERTv2_vs_dense_ndcg10']; chk(p['lo'], '-0.041'); chk(p['hi'], '0.011')
_full = res['main']['ColBERTv2']['ndcg10']
_n0, _n2 = res['compression_raw'][0]['ndcg10'], res['compression_raw'][2]['ndcg10']
assert len(_n0) == len(_n2) == 30
assert all(x < _full for x in _n0); chk(max(_n0), '0.353')
chk(min(_n2), '0.361'); chk(max(_n2), '0.372')
assert sum(1 for x in _n2 if x > _full) == 20 and sum(1 for x in _n2 if x < _full) == 10
_t658 = dict(res['q185_658']['mask_targets'])
assert _t658.get('review') == 2 and 'review' not in QT[i185]
_t856 = dict(res['q185_856']['mask_targets'])
assert sum(_t856.values()) == 23 and set(_t856) <= {'experimental', 'studies', 'panel', 'flutter'}
# worked problems 1 to 4: the remaining values, exact or from exact values
chk(math.sqrt(0.8), '0.894')
qbar, Abar = ((q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2), ((A[0][0] + A[1][0]) / 2, (A[0][1] + A[1][1]) / 2)
assert dot(qbar, Abar) / dot(qbar, qbar) == Fr(4, 5)                    # cos(q bar, A bar) = 0.8 (equal lengths)
assert dot(qbar, Abar) == Fr(16, 25)                                     # 0.64 in problem 3
avgB = dot(q1, Bv[0]) + dot(q2, Bv[0])
assert avgB == Fr(44, 25) and 2 * dot(qbar, Bv[0]) == Fr(44, 25)         # 1.76 for B in problem 3
assert 10000 * 768 == 7_680_000 and 2_457_600_000 // 7_680_000 == 320 and 60 * 128 // 768 == 10
assert SA - (dot(q1, A[1]) + dot(q2, A[0])) == Fr(4, 5)                  # problem 4: short by 0.8
chk(res['wp5']['old'] - res['wp5']['new'], '0.263'); assert 45 <= res['wp5']['bound'] / (res['wp5']['old'] - res['wp5']['new']) <= 55
for _s in ('0.894', '7{,}680{,}000', '320', '1.28', '0.64', '0.8.', 'review'):
    chk.text(_s, 'worked problems and query 185')
chk.done(SLUG)

DATA.mkdir(exist_ok=True)
OUT.write_text(json.dumps(res, indent=0, default=float) + '\n', encoding='utf-8')
print(f'\nwrote {OUT.name}; {time.perf_counter() - T0:.0f} s')
