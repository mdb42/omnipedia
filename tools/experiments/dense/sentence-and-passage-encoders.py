"""Numbers for the library article sentence-and-passage-encoders.

From token vectors to one vector per text, on Cranfield, with two pinned models:

    tuned     sentence-transformers/all-MiniLM-L6-v2 (encode.SPEC): MiniLM after contrastive training
    untuned   nreimers/MiniLM-L6-H384-uncased at revision 3276f0fa...: the same six-layer network before
              that training (the checkpoint the tuned model's card names as its starting point)
    bert      google-bert/bert-base-uncased at revision 86b5e093...: the original 12-layer model

1. Query 185 token by token: word pieces, token vectors, mean pooling by hand, agreement with encode.py.
2. Pooling (mean, [CLS], max, and the mean of the layer-0 vectors) for both models as retrievers on
   Cranfield: nDCG@10 and recall@100 against BM25, with paired tests.
3. The geometry: the mean cosine between two different abstracts, and between a query and its relevant and
   nonrelevant abstracts; the effect of subtracting the collection's mean vector.
4. Cost: a bi-encoder against a cross-encoder in encoder passes (Reimers and Gurevych's count and this
   site's), and measured throughput (printed, not asserted).
5. Length: word pieces per text, truncation, and what the vector of two abstracts joined together is.
6. Worked problems (exact arithmetic): masked mean pooling of a padded batch.

Deterministic. Every number shown on the page is asserted here, and the last line checks that each
appears on the page. Writes data/sentence-and-passage-encoders.json for the figure script.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): PyTorch,
transformers, SciPy, ir_datasets, NLTK. Run from this directory. Token vectors are pooled once per model
and cached in <system temp>/dense-retrieval-cache/pooled/ (about 90 s per model the first time; the
untuned checkpoint, 91 MB, is downloaded on first use with no token and no telemetry).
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

TUNED = encode.SPEC
UNTUNED = {'model': 'nreimers/MiniLM-L6-H384-uncased', 'revision': '3276f0fac9d818781d7a1327b3ff818fc4e643c0',
           'dim': 384, 'max_len': 256, 'query_prefix': '', 'weights_file': 'pytorch_model.bin',
           'weights_sha256': 'ab5048f3effe06bccb318ee923df90cba4e918b309a0ac6b00c654ede0768b87',
           'files': ['config.json', 'pytorch_model.bin', 'special_tokens_map.json', 'tokenizer_config.json',
                     'vocab.txt']}
BERT = {'model': 'google-bert/bert-base-uncased', 'revision': '86b5e0934494bd15c9632b12f734a8a67f723594',
        'dim': 768, 'max_len': 256, 'query_prefix': '', 'weights_sha256': None,
        'files': ['config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json', 'vocab.txt']}
SPECS = (('tuned', TUNED), ('untuned', UNTUNED), ('bert', BERT))
MAX_LEN = 256
_loaded = {}


def show(title):
    print(f'\n== {title} ==')


def mean(xs):
    return R.fmean(xs)


def load(spec):
    """(tokenizer, transformer) of a spec, straight from transformers: no pooling layer, token vectors out."""
    key = spec['revision']
    if key not in _loaded:
        import torch
        torch.set_num_threads(encode.THREADS)
        from transformers import AutoModel, AutoTokenizer
        path = encode.model_dir(spec)
        tok = AutoTokenizer.from_pretrained(path)
        mdl = AutoModel.from_pretrained(path)
        mdl.eval()
        _loaded[key] = (tok, mdl)
    return _loaded[key]


def token_vectors(text, spec):
    """(word pieces, L x 384 last-layer token vectors, L x 384 layer-0 vectors) of one text."""
    import torch
    tok, mdl = load(spec)
    enc = tok([text], truncation=True, max_length=MAX_LEN, return_tensors='pt')
    with torch.no_grad():
        o = mdl(**enc, output_hidden_states=True)
    return (tok.convert_ids_to_tokens(enc['input_ids'][0]), o.last_hidden_state[0].numpy().astype(np.float64),
            o.hidden_states[0][0].numpy().astype(np.float64))


def pooled(texts, spec):
    """{'mean', 'cls', 'max', 'mean0', 'ntok'}: one row per text, not normalized. mean, cls and max pool the
    last layer's token vectors over the real tokens ([CLS] and [SEP] included, padding excluded); mean0 is the
    mean of the layer-0 vectors (word piece + position embeddings, before any attention). Cached."""
    import torch
    texts = list(texts)
    path = encode.CACHE / 'pooled' / f'{spec["revision"][:12]}-L{MAX_LEN}-{encode.texts_key(texts)}.npz'
    if path.exists():
        z = np.load(path)
        return {k: z[k] for k in z.files}
    tok, mdl = load(spec)
    order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
    res = {k: np.zeros((len(texts), spec['dim']), dtype=np.float32) for k in ('mean', 'cls', 'max', 'mean0')}
    res['ntok'] = np.zeros(len(texts), dtype=np.int32)
    t0 = time.perf_counter()
    for a in range(0, len(texts), 32):
        idx = order[a:a + 32]
        enc = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=MAX_LEN, return_tensors='pt')
        with torch.no_grad():
            o = mdl(**enc, output_hidden_states=True)
        h, h0 = o.last_hidden_state, o.hidden_states[0]
        m = enc['attention_mask'].unsqueeze(-1).to(h.dtype)
        n = m.sum(1)
        res['mean'][idx] = ((h * m).sum(1) / n).numpy()
        res['mean0'][idx] = ((h0 * m).sum(1) / n).numpy()
        res['cls'][idx] = h[:, 0].numpy()
        res['max'][idx] = h.masked_fill(m == 0, -1e9).max(1).values.numpy()
        res['ntok'][idx] = n[:, 0].numpy().astype(np.int32)
    print(f'   pooled {len(texts)} texts with {spec["model"]} in {time.perf_counter() - t0:.1f} s', file=sys.stderr)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp.npz')
    np.savez(tmp, **res)
    tmp.replace(path)
    return res


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


# ---- data --------------------------------------------------------------------------------------------------
C = R.cran()
ct = encode.cranfield_texts()
doc_ids, qid_list = ct['doc_ids'], ct['query_ids']
qids = sorted(C.queries, key=int)
qrow = {q: i for i, q in enumerate(qid_list)}
drow = {d: i for i, d in enumerate(doc_ids)}
print('untuned weights sha256', encode.weights_sha256(UNTUNED))
assert encode.weights_sha256(UNTUNED) == 'ab5048f3effe06bccb318ee923df90cba4e918b309a0ac6b00c654ede0768b87'
assert encode.weights_sha256(BERT) == '68d45e234eb4a928074dfd868cead0219ab85354cc53d20e772753c6bb9169d3'
P = {name: {'docs': pooled(ct['doc_texts'], spec), 'queries': pooled(ct['query_texts'], spec)}
     for name, spec in SPECS}

# ---- 1. Query 185 ------------------------------------------------------------------------------------------
show('1. Query 185 token by token (tuned model)')
q185 = ct['query_texts'][qrow['185']]
chk.text('experimental studies on panel flutter')
pieces, H, H0 = token_vectors(q185, TUNED)
print('   text:', repr(q185), '\n   word pieces:', pieces)
assert pieces == ['[CLS]', 'experimental', 'studies', 'on', 'panel', 'flutter', '.', '[SEP]']
L = len(pieces)
chk(L, '8', 'tokens of query 185')
chk(H.shape[1], '384', 'dimension')
mean_vec = H.mean(axis=0)
q_unit = mean_vec / np.linalg.norm(mean_vec)
ref = encode.encode([q185])[0].astype(np.float64)
print('   max |by hand - encode.py|:', float(np.abs(q_unit - ref).max()))
assert np.abs(q_unit - ref).max() < 1e-5
assert np.abs(q_unit - encode.cranfield_vectors()['queries'][qrow['185']]).max() < 1e-5
d856 = encode.cranfield_vectors()['docs'][drow['856']].astype(np.float64)
print(f'   {"token":14s} |h|     cos(h, mean)  cos(h, abstract 856)')
tokrows = []
for t, h in zip(pieces, H):
    r = (t, float(np.linalg.norm(h)), float(h @ mean_vec / np.linalg.norm(h) / np.linalg.norm(mean_vec)),
         float(h @ d856 / np.linalg.norm(h)))
    tokrows.append(r)
    print(f'   {t:14s} {r[1]:.3f}   {r[2]:.3f}         {r[3]:.3f}')
for (t, n, c1, c2), (sn, s1, s2) in zip(tokrows, [('7.98', '0.575', '0.446'), ('4.04', '0.750', '0.540'),
                                                   ('3.68', '0.735', '0.539'), ('7.97', '0.908', '0.691'),
                                                   ('11.86', '0.660', '0.513'), ('12.31', '0.768', '0.556'),
                                                   ('8.92', '0.932', '0.690'), ('10.51', '0.927', '0.703')]):
    chk(n, sn, f'norm of token {t}')
    chk(c1, s1, f'cos of token {t} with the mean')
    chk(c2, s2, f'cos of token {t} with abstract 856')
chk(float(np.linalg.norm(mean_vec)), '6.61', 'norm of the mean vector')
chk(mean([r[1] for r in tokrows]), '8.41', 'mean norm of the token vectors')
chk(float(q_unit @ d856), '0.751', 'cosine of query 185 and abstract 856')
cls_unit = H[0] / np.linalg.norm(H[0])
chk(float(cls_unit @ q_unit), '0.575', 'cosine of the [CLS] vector and the mean-pooled vector')
# pairwise cosines of the token vectors of this one text
G = unit(H) @ unit(H).T
offdiag = G[~np.eye(L, dtype=bool)]
chk(float(offdiag.mean()), '0.570', 'mean cosine between two token vectors of query 185')
# the identity |mean|^2 = (1/L^2) sum_ij h_i . h_j, on this text
assert abs(np.linalg.norm(mean_vec) ** 2 - (H @ H.T).sum() / L ** 2) < 1e-9
out['q185'] = {'pieces': pieces, 'rows': tokrows}

# ---- 2. Pooling, tuned and untuned, as retrievers ------------------------------------------------------------
show('2. Pooling and training, as retrievers on Cranfield')


def evaluate(Dv, Qv):
    Dv, Qv = unit(Dv.astype(np.float64)), unit(Qv.astype(np.float64))
    rows = []
    for q in qids:
        s = Dv @ Qv[qrow[q]]
        rank = [doc_ids[i] for i in np.argsort(-s, kind='stable')[:1000]]
        rows.append((R.ndcg_cran(rank, C.qrels[q], 10), R.recall_cran(rank, C.qrels[q], 100)))
    return [r[0] for r in rows], [r[1] for r in rows]


bm = [C.bm25(C.queries[q])[:1000] for q in qids]
bm_n = [R.ndcg_cran(r, C.qrels[q], 10) for r, q in zip(bm, qids)]
bm_r = [R.recall_cran(r, C.qrels[q], 100) for r, q in zip(bm, qids)]
chk(mean(bm_n), '0.368', 'BM25 nDCG@10')
chk(mean(bm_r), '0.737', 'BM25 recall@100')
res = {}
for name in ('tuned', 'untuned', 'bert'):
    for pool in ('mean', 'cls', 'max', 'mean0'):
        res[name, pool] = evaluate(P[name]['docs'][pool], P[name]['queries'][pool])
        print(f'   {name:8s} {pool:6s} nDCG@10 {mean(res[name, pool][0]):.4f}  recall@100 {mean(res[name, pool][1]):.4f}')
shown = {('tuned', 'mean'): ('0.382', '0.772'), ('tuned', 'cls'): ('0.316', '0.695'), ('tuned', 'max'): ('0.286', '0.658'),
         ('tuned', 'mean0'): ('0.115', '0.383'), ('untuned', 'mean'): ('0.034', '0.168'),
         ('untuned', 'cls'): ('0.017', '0.088'), ('untuned', 'max'): ('0.031', '0.126'),
         ('untuned', 'mean0'): ('0.053', '0.267'), ('bert', 'mean'): ('0.110', '0.409'),
         ('bert', 'cls'): ('0.015', '0.114'), ('bert', 'max'): ('0.093', '0.353'), ('bert', 'mean0'): ('0.117', '0.369')}
for key, (a, b) in shown.items():
    chk(mean(res[key][0]), a, f'nDCG@10 {key}')
    chk(mean(res[key][1]), b, f'recall@100 {key}')


def paired(a, b, label):
    d = [y - x for x, y in zip(a, b)]
    n = len(d)
    dbar = mean(d)
    s = math.sqrt(math.fsum((x - dbar) ** 2 for x in d) / (n - 1))
    t = dbar / (s / math.sqrt(n))
    p = 2 * stats.t.sf(abs(t), n - 1)
    wins, losses = sum(x > 0 for x in d), sum(x < 0 for x in d)
    print(f'   {label}: diff {dbar:+.4f}, t({n - 1}) = {t:.2f}, p = {p:.2g}, wins/losses {wins}/{losses}, '
          f'randomization p = {R.randtest(a, b):.4f}')
    return dbar, t, p, wins, losses


t1 = paired(res['untuned', 'mean'][0], res['tuned', 'mean'][0], 'tuned mean - untuned mean, nDCG@10')
t2 = paired(res['tuned', 'cls'][0], res['tuned', 'mean'][0], 'tuned mean - tuned [CLS], nDCG@10')
t3 = paired(res['untuned', 'mean'][0], bm_n, 'BM25 - untuned mean, nDCG@10')
t4 = paired(res['untuned', 'cls'][0], res['untuned', 'mean'][0], 'untuned mean - untuned [CLS], nDCG@10')
ta = paired(res['untuned', 'mean'][0], res['untuned', 'mean0'][0], 'input-vector mean - output mean, MiniLM, nDCG@10')
tb = paired(res['bert', 'mean'][0], res['bert', 'mean0'][0], 'input-vector mean - output mean, BERT, nDCG@10')
chk(ta[1], '3.44', 't of input against output vectors, MiniLM')
chk(tb[1], '0.67', 't of input against output vectors, BERT')
chk(tb[2], '0.50', 'p of that')
chk(t1[0], '0.348', 'tuned - untuned (mean pooling) nDCG@10')
chk(t1[1], '19.7', 't of that')
chk(t1[3], '193', 'wins of tuned over untuned')
chk(t1[4], '3', 'losses')
chk(t2[0], '0.065', 'mean - [CLS] in the tuned model')
chk(t2[1], '5.58', 't of that')
# agreement of the pooled 'mean' with encode.py's vectors (the model's own pipeline)
assert np.abs(unit(P['tuned']['docs']['mean'].astype(np.float64)) - encode.cranfield_vectors()['docs']).max() < 1e-4
out['retrieval'] = {f'{a}/{b}': {'ndcg10': mean(v[0]), 'r100': mean(v[1])} for (a, b), v in res.items()}
out['retrieval']['BM25'] = {'ndcg10': mean(bm_n), 'r100': mean(bm_r)}

# ---- 3. Geometry ---------------------------------------------------------------------------------------------
show('3. Geometry: how alike are two unrelated texts?')
rel_pairs = [(q, d) for q in qids for d, g in C.qrels[q].items() if g > 0]
geo = {}
for name in ('tuned', 'untuned', 'bert'):
    for pool in ('mean', 'cls'):
        Dv, Qv = unit(P[name]['docs'][pool].astype(np.float64)), unit(P[name]['queries'][pool].astype(np.float64))
        n = len(Dv)
        tot = Dv.sum(axis=0)
        pair_mean = (tot @ tot - n) / (n * (n - 1))               # mean cosine over all ordered pairs i != j
        S = Qv[[qrow[q] for q in qids]] @ Dv.T                    # 225 x 1400
        relmask = np.zeros_like(S, dtype=bool)
        for i, q in enumerate(qids):
            for d, g in C.qrels[q].items():
                if g > 0:
                    relmask[i, drow[d]] = True
        geo[name, pool] = {'pair_mean': float(pair_mean), 'rel': float(S[relmask].mean()),
                           'nonrel': float(S[~relmask].mean()), 'sd_nonrel': float(S[~relmask].std()),
                           'min': float((Dv @ Dv.T).min())}
        g = geo[name, pool]
        print(f'   {name:8s} {pool:5s} mean cosine of two abstracts {g["pair_mean"]:.3f} (smallest {g["min"]:.3f}); '
              f'query-relevant {g["rel"]:.3f}; query-nonrelevant {g["nonrel"]:.3f} (sd {g["sd_nonrel"]:.3f}); '
              f'gap in sd units {(g["rel"] - g["nonrel"]) / g["sd_nonrel"]:.2f}')
gshown = {('tuned', 'mean'): ('0.288', '0.485', '0.217', '0.127', '2.12'),
          ('untuned', 'mean'): ('0.948', '0.835', '0.832', '0.054', '0.05'),
          ('tuned', 'cls'): ('0.768', '0.806', '0.699', '0.061', '1.77'),
          ('untuned', 'cls'): ('0.998', '0.994', '0.994', '0.002', '-0.05'),
          ('bert', 'mean'): ('0.881', '0.788', '0.757', '0.065', '0.46'),
          ('bert', 'cls'): ('0.809', '0.651', '0.641', '0.092', '0.11')}
for key, (a, b, c, d, e) in gshown.items():
    g = geo[key]
    chk(g['pair_mean'], a, f'mean cosine of two abstracts {key}')
    chk(g['rel'], b, f'mean query-relevant cosine {key}')
    chk(g['nonrel'], c, f'mean query-nonrelevant cosine {key}')
    chk(g['sd_nonrel'], d, f'sd of query-nonrelevant cosine {key}')
    if e.startswith('-'):                       # the page writes a true minus sign
        assert R.half_up((g['rel'] - g['nonrel']) / g['sd_nonrel'], 2) == e
        chk.text(chr(0x2212) + e[1:], f'gap in sd units {key}')
    else:
        chk((g['rel'] - g['nonrel']) / g['sd_nonrel'], e, f'gap in sd units {key}')
chk(len(rel_pairs), '1,612', 'relevant pairs')
chk(1400 * 1399 // 2, '979,300', 'pairs of abstracts')
chk(geo['untuned', 'cls']['min'], '0.970', 'smallest cosine between two abstracts, untuned [CLS]')
# subtracting the collection mean (centering), then cosine
cen = {}
for name in ('tuned', 'untuned', 'bert'):
    for pool in ('mean', 'cls'):
        Dv, Qv = P[name]['docs'][pool].astype(np.float64), P[name]['queries'][pool].astype(np.float64)
        mu = Dv.mean(axis=0)
        cen[name, pool] = evaluate(Dv - mu, Qv - mu)
        print(f'   centered {name:8s} {pool:5s} nDCG@10 {mean(cen[name, pool][0]):.4f}  recall@100 {mean(cen[name, pool][1]):.4f}')
cshown = {('tuned', 'mean'): '0.375', ('untuned', 'mean'): '0.033', ('bert', 'mean'): '0.109'}
for key, a in cshown.items():
    chk(mean(cen[key][0]), a, f'centered nDCG@10 {key}')
t5 = paired(res['untuned', 'mean'][0], cen['untuned', 'mean'][0], 'centered - raw, untuned mean, nDCG@10')
t6 = paired(res['bert', 'mean'][0], cen['bert', 'mean'][0], 'centered - raw, bert mean, nDCG@10')
t7 = paired(res['bert', 'mean'][0], res['tuned', 'mean'][0], 'tuned mean - bert mean, nDCG@10')
t8 = paired(res['bert', 'cls'][0], res['bert', 'mean'][0], 'bert mean - bert [CLS], nDCG@10')
t9 = paired(res['bert', 'mean'][0], bm_n, 'BM25 - bert mean, nDCG@10')
chk(t5[1], '-0.56', 't of centering, untuned mean')
chk(t6[1], '-0.27', 't of centering, bert mean')
chk(t9[0], '0.258', 'BM25 - bert mean')
chk(t9[1], '15.6', 't of that')
out['geometry'] = {f'{a}/{b}': v for (a, b), v in geo.items()}
out['centered'] = {f'{a}/{b}': {'ndcg10': mean(v[0]), 'r100': mean(v[1])} for (a, b), v in cen.items()}
# cosine histograms for the figure: query to relevant and nonrelevant, mean pooling, both models
hist = {}
bins = np.linspace(-0.2, 1.0, 61)
for name in ('tuned', 'untuned', 'bert'):
    Dv, Qv = unit(P[name]['docs']['mean'].astype(np.float64)), unit(P[name]['queries']['mean'].astype(np.float64))
    S = Qv[[qrow[q] for q in qids]] @ Dv.T
    relmask = np.zeros_like(S, dtype=bool)
    for i, q in enumerate(qids):
        for d, g in C.qrels[q].items():
            if g > 0:
                relmask[i, drow[d]] = True
    hist[name] = {'rel': np.histogram(S[relmask], bins=bins, density=True)[0].tolist(),
                  'nonrel': np.histogram(S[~relmask], bins=bins, density=True)[0].tolist()}
out['hist'] = {'bins': bins.tolist(), **hist}

# ---- 4. Cost -------------------------------------------------------------------------------------------------
show('4. Cost: bi-encoder against cross-encoder')
n = 10_000
chk(n * (n - 1) // 2, '49,995,000', 'pairs among 10,000 sentences (Reimers and Gurevych)')
sp = encode.site_passages()
chk(len(sp), '11,264', 'site passages')
chk(60 * len(sp), '675,840', 'query-passage pairs for 60 queries')
chk(60 + len(sp), '11,324', 'texts a bi-encoder encodes')
chk(Fraction(60 * len(sp), 60 + len(sp)), '59.7', 'ratio of the two counts')
chk(225 * 1400, '315,000', 'Cranfield query-abstract pairs')
chk(225 + 1400, '1,625', 'Cranfield texts')
# throughput, measured (not asserted): 200 abstracts, no cache
t0 = time.perf_counter()
encode.encode(ct['doc_texts'][:200], cache=False)
dt = time.perf_counter() - t0
print(f'   200 abstracts encoded in {dt:.1f} s: {200 / dt:.0f} per second on this machine (4 threads)')
D = encode.cranfield_vectors()['docs']
qv = encode.cranfield_vectors()['queries']
t0 = time.perf_counter()
for _ in range(50):
    S = qv @ D.T
print(f'   all 315,000 cosines: {1000 * (time.perf_counter() - t0) / 50:.2f} ms')

# ---- 5. Length ------------------------------------------------------------------------------------------------
show('5. Length: word pieces, truncation, and joined texts')
tok, _ = load(TUNED)
ntok = [len(tok(t, truncation=False)['input_ids']) for t in ct['doc_texts']]
nq = [len(tok(t, truncation=False)['input_ids']) for t in ct['query_texts']]
print('   abstracts: median', np.median(ntok), 'max', max(ntok), 'over 256:', sum(x > 256 for x in ntok),
      '; queries: median', np.median(nq), 'max', max(nq))
chk(int(np.median(ntok)), '192', 'median word pieces per abstract')
chk(max(ntok), '807', 'longest abstract in word pieces')
chk(sum(x > 256 for x in ntok), '413', 'abstracts over 256 word pieces')
chk(int(np.median(nq)), '22', 'median word pieces per query')
chk(max(nq), '59', 'longest query in word pieces')
# two abstracts joined: is the vector of the joined text the average of the two vectors?
short = [i for i, x in enumerate(ntok) if 40 <= x <= 120]
pairs = [(short[i], short[i + len(short) // 2]) for i in range(len(short) // 2)]
joined = [ct['doc_texts'][a] + ' ' + ct['doc_texts'][b] for a, b in pairs]
J = encode.encode(joined).astype(np.float64)
Dn = encode.cranfield_vectors()['docs'].astype(np.float64)
A, Bv = Dn[[a for a, _ in pairs]], Dn[[b for _, b in pairs]]
avg = unit(A + Bv)
c_avg = np.sum(J * avg, axis=1)
c_a, c_b, c_ab = np.sum(J * A, axis=1), np.sum(J * Bv, axis=1), np.sum(A * Bv, axis=1)
print(f'   {len(pairs)} pairs of short abstracts: cos(joined, normalized sum) mean {c_avg.mean():.3f} min {c_avg.min():.3f}; '
      f'cos(joined, first) {c_a.mean():.3f}; cos(joined, second) {c_b.mean():.3f}; cos(first, second) {c_ab.mean():.3f}')
chk(len(pairs), '133', 'pairs of short abstracts')
chk(2 * len(pairs), '266', 'short abstracts used')
chk(float(c_avg.mean()), '0.952', 'mean cosine of the joined text with the normalized sum')
chk(float(c_a.mean()), '0.755', 'mean cosine of the joined text with its first abstract')
chk(float(c_b.mean()), '0.732', 'mean cosine of the joined text with its second abstract')
chk(float(c_ab.mean()), '0.223', 'mean cosine of the two abstracts')
# what joining does to a query that one of the two abstracts answers
Qn = encode.cranfield_vectors()['queries'].astype(np.float64)
drop = []
for k, (a, b) in enumerate(pairs):
    for q in qids:
        for side, i in ((0, a), (1, b)):
            if C.qrels[q].get(doc_ids[i], 0) > 0:
                drop.append((float(Qn[qrow[q]] @ Dn[i]), float(Qn[qrow[q]] @ J[k])))
drop = np.array(drop)
print(f'   {len(drop)} (query, relevant abstract) cases among the pairs: cosine alone {drop[:, 0].mean():.3f}, '
      f'joined {drop[:, 1].mean():.3f}; lower when joined in {int((drop[:, 1] < drop[:, 0]).sum())}')
chk(len(drop), '276', 'query-relevant cases among the joined pairs')
chk(float(drop[:, 0].mean()), '0.501', 'mean cosine of query and relevant abstract alone')
chk(float(drop[:, 1].mean()), '0.421', 'mean cosine of query and the joined text')
chk(int((drop[:, 1] < drop[:, 0]).sum()), '235', 'cases in which joining lowers the cosine')
out['joined'] = {'cos_avg': c_avg.tolist(), 'alone': drop[:, 0].tolist(), 'joined': drop[:, 1].tolist()}

# ---- 6. Worked problems -----------------------------------------------------------------------------------------
show('6. Worked problems')
# Problem 1: masked mean pooling of a padded batch, exact. Two texts; token vectors in 2 dimensions.
F = Fraction
t1v = [(F(1), F(2)), (F(3), F(0)), (F(2), F(4))]             # 3 tokens
t2v = [(F(4), F(-2)), (F(0), F(6))]                          # 2 tokens, then one padding position
pad = (F(5), F(5))                                           # whatever the network emits at the padding position
m1 = tuple(sum(v[i] for v in t1v) / 3 for i in range(2))
m2 = tuple(sum(v[i] for v in t2v) / 2 for i in range(2))
wrong = tuple(sum(v[i] for v in t2v + [pad]) / 3 for i in range(2))
print('   means:', m1, m2, 'unmasked mean of text 2:', wrong)
assert m1 == (2, 2) and m2 == (2, 2) and wrong == (3, 3)
cos_right = F(m1[0] * m2[0] + m1[1] * m2[1]) ** 2 / ((m1[0] ** 2 + m1[1] ** 2) * (m2[0] ** 2 + m2[1] ** 2))
assert cos_right == 1
# a second pair where the padding changes the direction
t3v = [(F(4), F(0)), (F(0), F(2))]
m3 = tuple(sum(v[i] for v in t3v) / 2 for i in range(2))                      # (2, 1)
w3 = tuple(sum(v[i] for v in t3v + [pad]) / 3 for i in range(2))              # (3, 7/3)
print('   text 3 mean', m3, 'unmasked', w3)
assert m3 == (2, 1) and w3 == (3, F(7, 3))
cos_m = (m1[0] * m3[0] + m1[1] * m3[1]) / math.sqrt(float((m1[0] ** 2 + m1[1] ** 2) * (m3[0] ** 2 + m3[1] ** 2)))
cos_w = float(m1[0] * w3[0] + m1[1] * w3[1]) / math.sqrt(float((m1[0] ** 2 + m1[1] ** 2) * (w3[0] ** 2 + w3[1] ** 2)))
chk(cos_m, '0.949', 'cosine with masked pooling (3/sqrt(10))')
chk(cos_w, '0.992', 'cosine with the padding averaged in (8/sqrt(65))')
assert abs(cos_m - 3 / math.sqrt(10)) < 1e-12 and abs(cos_w - 8 / math.sqrt(65)) < 1e-12
# Problem 2: the norm of a mean of L unit vectors with common pairwise cosine c: sqrt(1/L + (1 - 1/L) c)
for Lx, c, s in ((8, F(3, 5), '0.806'), (256, F(3, 5), '0.776'), (8, F(0), '0.354'), (256, F(0), '0.063')):
    chk(math.sqrt(float(F(1, Lx) + (1 - F(1, Lx)) * c)), s, f'norm of the mean of {Lx} unit vectors with cosine {c}')
# Problem 3: counts (asserted in part 4); time at a measured rate is printed above.
chk(Fraction(49_995_000, 10_000), '4,999.5', 'cross-encoder passes per bi-encoder pass, 10,000 sentences')
# Problem 4: a triplet loss
dp, dn = math.sqrt(0.4 ** 2 + 0.8 ** 2), math.sqrt(2)
chk(dp, '0.894', 'distance anchor-positive')
chk(dn, '1.414', 'distance anchor-negative')
chk(dn - dp, '0.520', 'gap')
chk(max(dp - dn + 1, 0), '0.480', 'triplet loss, margin 1')
assert max(dp - dn + 0.5, 0) == 0
chk(math.sqrt(0.65), '0.806', 'sqrt 0.65')
# the other centring, of the unit vectors (evaluating-embedding-models.py: principal components at full length)
_ev = HERE / 'data' / 'evaluating.json'
if _ev.exists():
    chk(json.loads(_ev.read_text(encoding='utf-8'))['short']['A-pca|384'][0], '0.364', 'trained model, unit vectors centred')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'sentence-and-passage-encoders.json').write_text(json.dumps(out, indent=0), encoding='utf-8')
print(f'\nwrote data/sentence-and-passage-encoders.json; {time.perf_counter() - T0:.0f} s')
# ---- statements on the page that rest on the numbers above (added in review, December 2026) -------------
# by-hand mean pooling of query 185 against the model's pipeline: largest coordinate difference, in units of 1e-8
chk(float(np.abs(q_unit - ref).max()) * 1e8, '1.6', 'largest by-hand vs pipeline difference, x 1e-8')
# no joined text of two short abstracts is cut at 256 word pieces
assert max(len(tok(j)['input_ids']) for j in joined) <= 256
# pair training moved nDCG@10 (mean pooling) more than switching among mean, [CLS] and max did for any network
for _k in ('tuned', 'untuned', 'bert'):
    _v = [mean(res[_k, _p][0]) for _p in ('mean', 'cls', 'max')]
    assert max(_v) - min(_v) < t1[0], (_k, _v, t1[0])
# every output-vector row of the pair-trained network is above every row of the other two, in both columns
for _c in (0, 1):
    _lo = min(mean(res['tuned', _p][_c]) for _p in ('mean', 'cls', 'max'))
    _hi = max(mean(res[_k, _p][_c]) for _k in ('untuned', 'bert') for _p in ('mean', 'cls', 'max', 'mean0'))
    assert _lo > _hi, (_c, _lo, _hi)
# the [CLS] rows of the two networks not pair-trained are the two lowest values of the table, in both columns
for _c in (0, 1):
    _all = sorted(res, key=lambda key: mean(res[key][_c]))
    assert set(_all[:2]) == {('untuned', 'cls'), ('bert', 'cls')}, (_c, _all[:3])
# ---- cross-page checks: numbers computed here that pages of Neural Ranking and Hybrid Retrieval print ---------
# (one new output line before the summary; built from the values above)
def _cross(slug, strings):
    text = (R.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_n = _cross('cross-encoder-reranking', [f'{60 * len(sp):,} cross-encoder passes to score every site passage',
                                        f'against {60 + len(sp):,} bi-encoder passes'])
print(f'cross-page checks passed: {_n}')
chk.done('sentence-and-passage-encoders')
