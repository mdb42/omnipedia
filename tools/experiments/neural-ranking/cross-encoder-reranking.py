"""Numbers for the library article cross-encoder-reranking.

1. The input: query 185 and abstract 856 of Cranfield as the cross-encoder reads them (word pieces, segment
   ids); token counts of every pair the article scores.
2. The pointwise loss in exact arithmetic: the two-output head equals a one-output head on the difference
   of logits; the gradient sigma(z) - y; the constant shift of the logit under class-balanced training.
3. Cost: the parameter count of the pinned cross-encoder derived from its configuration and checked
   against the loaded model; multiply-adds per pair; measured seconds per pair (printed, not asserted).
4. Cranfield: BM25's top 50 re-ranked by the cross-encoder (and the bi-encoder's top 50, for comparison);
   nDCG@10, recall@10, paired t and randomization tests; query 185 traced.
5. This site: BM25F's top 20 pages re-ranked by the cross-encoder, the page scored by its best passage
   (MaxP) or its first passage (FirstP); nDCG@10 on the 60 topical queries (every page re-ranked lies in
   the judged pool); the known-item queries with BM25F's top 10 pages, three passages per page chosen by
   the bi-encoder.
6. Worked problems.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe). Cross-encoder
scores come from xenc.py's cache; a cold cache costs about an hour and a half of scoring on four threads.
Deterministic apart from the seeded randomization tests and the timings (printed, not asserted). Every
number on the page is asserted below and checked to appear on the page; NR_DRAFT=1 reports mismatches
instead of failing. Writes data/cross-encoder-reranking.json (per-query values).
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr_common as nr  # noqa: E402
import xenc  # noqa: E402

SLUG = 'cross-encoder-reranking'
chk = nr.Checks()
OUT = {}
R = {}          # every value the page shows, by name; the checks at the end compare them with the page
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title} ==', flush=True)


# =========================================================================================================
show('1. The input')
C = nr.cran()
Q185 = '185'
qtext = nr.CRAN['qtext'][Q185]
tok = xenc.model().tokenizer
enc = tok(qtext, nr.CRAN['dtext']['856'], truncation=False)
pieces = tok.convert_ids_to_tokens(enc['input_ids'])
segs = enc['token_type_ids']
nq = segs.index(1) if 1 in segs else len(segs)
print('query 185:', qtext)
print('first 14 pieces:', pieces[:14])
print('query segment (incl. [CLS] and first [SEP]):', nq, 'pieces; total', len(pieces))
R['q185_pieces_total'] = len(pieces)
R['q185_query_segment'] = nq
R['q185_query_pieces'] = pieces[1:nq - 1]

# Why the passage side cannot be precomputed: the passage's token vectors after block 1 already depend on
# the query. Take another Cranfield query with the same number of word pieces as query 185, so that the
# passage tokens sit at the same positions with the same segment id; their input vectors are then
# identical, and any difference after block 1 comes from attending to the query.
import torch  # noqa: E402
qlen = len(tok(qtext)['input_ids'])
other = next(q for q in nr.CRAN['qids'] if q != Q185 and len(tok(nr.CRAN['qtext'][q])['input_ids']) == qlen)
hs = {}
for q in (Q185, other):
    f = tok(nr.CRAN['qtext'][q], nr.CRAN['dtext']['856'], truncation=True, max_length=512, return_tensors='pt')
    with torch.no_grad():
        o = xenc.model().model(**f, output_hidden_states=True)
    hs[q] = [h[0].numpy().astype(np.float64) for h in o.hidden_states]
psl = slice(nq, R['q185_pieces_total'])
d0 = np.abs(hs[Q185][0][psl] - hs[other][0][psl]).max()
rel1 = np.linalg.norm(hs[Q185][1][psl] - hs[other][1][psl], axis=1) / np.linalg.norm(hs[Q185][1][psl], axis=1)
rel6 = np.linalg.norm(hs[Q185][6][psl] - hs[other][6][psl], axis=1) / np.linalg.norm(hs[Q185][6][psl], axis=1)
assert d0 == 0.0
R['other_query'] = other
R['dep_block1_median'] = float(np.median(rel1))
R['dep_block6_median'] = float(np.median(rel6))
print(f'query {other} has {qlen} pieces like 185; passage token inputs identical (max diff {d0}); relative change of '
      f'passage token vectors after block 1: median {np.median(rel1):.4f}, after block 6: median {np.median(rel6):.4f}')


# =========================================================================================================
show('2. The pointwise loss')
# Two logits (z0 for "not relevant", z1 for "relevant") through a softmax give the same probability as
# one logit z = z1 - z0 through the logistic function: e^z1/(e^z0+e^z1) = 1/(1+e^-(z1-z0)).
# Exact check at rational points with a high-precision exponential is pointless; the identity is algebra.
# The gradient of -[y ln s + (1-y) ln(1-s)], s = sigma(z), with respect to z is s - y. Check by finite
# differences in floating point at a few points.
def sig(z):
    return 1 / (1 + math.exp(-z))


def bce(z, y):
    s = sig(z)
    return -(y * math.log(s) + (1 - y) * math.log(1 - s))


for z, y in ((2.0, 1), (2.0, 0), (-1.5, 1), (0.3, 0)):
    h = 1e-6
    fd = (bce(z + h, y) - bce(z - h, y)) / (2 * h)
    assert abs(fd - (sig(z) - y)) < 1e-8
# Worked numbers: a relevant pair scored z = 2 and a non-relevant pair scored z = 2.
R['loss_rel_z2'] = bce(2.0, 1)
R['loss_non_z2'] = bce(2.0, 0)
R['grad_rel_z2'] = sig(2.0) - 1
R['grad_non_z2'] = sig(2.0)
R['sig2'] = sig(2.0)
print('z=2: sigma', R['sig2'], 'loss rel', R['loss_rel_z2'], 'non', R['loss_non_z2'],
      'grad rel', R['grad_rel_z2'], 'non', R['grad_non_z2'])

# Class balance. If the training data has relevant share pi_t and the population pi, a calibrated model of
# the training data has logit z_t(x) = z(x) + ln[pi_t/(1-pi_t)] - ln[pi/(1-pi)]; the shift is the same for
# every pair. MS MARCO-style numbers: balanced batches (pi_t = 1/2) and one relevant passage in 1,000
# candidates (pi = 1/1000).
pi_t, pi = Fr(1, 2), Fr(1, 1000)
shift = math.log(pi_t / (1 - pi_t)) - math.log(pi / (1 - pi))
R['shift_balanced'] = shift
# A pair whose true probability in the candidate pool is 0.01 reads, under balanced training, as
p_true = Fr(1, 100)
z_true = math.log(p_true / (1 - p_true))
R['p_read_balanced'] = sig(z_true + shift)
print('logit shift', shift, '; true 0.01 reads as', R['p_read_balanced'])


# =========================================================================================================
show('3. Cost')
cfg = xenc.model().model.config
V, m, P, ell, F = cfg.vocab_size, cfg.hidden_size, cfg.max_position_embeddings, cfg.num_hidden_layers, cfg.intermediate_size
emb = V * m + P * m + cfg.type_vocab_size * m + 2 * m
block = 4 * (m * m + m) + 2 * m + (m * F + F) + (F * m + m) + 2 * m
pooler = m * m + m
head = m + 1
total = emb + ell * block + pooler + head
loaded = sum(p.numel() for p in xenc.model().model.parameters())
assert total == loaded, (total, loaded)
R.update(params_total=total, params_emb=emb, params_block=block, params_blocks=ell * block, params_pooler=pooler,
         params_head=head, V=V, m=m, ell=ell, F=F)
print('parameters', total, 'embeddings', emb, 'per block', block, 'pooler', pooler, 'head', head)


def macs(L):
    """Multiply-adds of the blocks for one input of L tokens: projections 4 L m^2, attention 2 L^2 m,
    feed-forward 2 L m F (= 8 L m^2 when F = 4m)."""
    return ell * (4 * L * m * m + 2 * L * L * m + 2 * L * m * F)


# token counts of the pairs this article scores
cran_lens = []
for q in nr.CRAN['qids']:
    for d in nr.bm25_run(q)[:50]:
        cran_lens.append(xenc.n_tokens(nr.CRAN['qtext'][q], nr.CRAN['dtext'][d]))
cran_lens = np.array(cran_lens)
R['cran_pairs50'] = len(cran_lens)
R['cran_len_median'] = float(np.median(cran_lens))
R['cran_over512'] = int((cran_lens > 512).sum())
print('Cranfield pairs at depth 50:', len(cran_lens), 'median pieces', R['cran_len_median'], 'over 512:', R['cran_over512'])
for L in (256, 512):
    R[f'macs_{L}'] = macs(L)
    R[f'attn_share_{L}'] = Fr(2 * L * L * m, 4 * L * m * m + 2 * L * L * m + 2 * L * m * F)
    print(f'L={L}: {macs(L):,} multiply-adds; attention share {float(R[f"attn_share_{L}"]):.3f}')
L_c = int(R['cran_len_median'])
R['macs_cran_median'] = macs(L_c)
R['macs_ratio_256'] = Fr(macs(256), m)             # against one bi-encoder dot product
print('median Cranfield pair', L_c, 'pieces:', f'{macs(L_c):,}', 'multiply-adds')

# timings (printed only)
pairs_t = [(nr.CRAN['qtext'][q], nr.CRAN['dtext'][d]) for q in nr.CRAN['qids'][:8] for d in nr.bm25_run(q)[:32]]
try:
    spp = xenc.timing(pairs_t)
    print(f'timing: {spp * 1000:.1f} ms per Cranfield pair on this machine, batch 32, 4 threads')
    OUT['seconds_per_pair_cranfield'] = spp
except Exception as e:   # timings are not part of the asserted results
    print('timing skipped:', e)


# =========================================================================================================
show('4. Cranfield: BM25 top 50 re-ranked')
qids = nr.CRAN['qids']
J = nr.CRAN['judged']
DEPTH = 50
runs = {'bm25': {}, 'bm25+ce': {}, 'dense': {}, 'dense+ce': {}}
ce_all = {}
for q in qids:
    b = nr.bm25_run(q)
    dn = nr.dense_run(q)
    cand_b, cand_d = b[:DEPTH], dn[:DEPTH]
    s = nr.cran_ce(q, list(dict.fromkeys(cand_b + cand_d)))
    ce_all[q] = s
    runs['bm25'][q] = b
    runs['dense'][q] = dn
    runs['bm25+ce'][q] = nr.rerank(cand_b, s) + b[DEPTH:]
    runs['dense+ce'][q] = nr.rerank(cand_d, s) + dn[DEPTH:]

met = {}
for name, run in runs.items():
    met[name] = {'ndcg10': [nr.ndcg_cran(run[q], J[q], 10) for q in qids],
                 'r10': [nr.recall_cran(run[q], J[q], 10) for q in qids],
                 'r50': [nr.recall_cran(run[q], J[q], 50) for q in qids]}
    print(f'{name:9s} nDCG@10 {nr.fmean(met[name]["ndcg10"]):.4f}  R@10 {nr.fmean(met[name]["r10"]):.4f}  R@50 {nr.fmean(met[name]["r50"]):.4f}')
    for k in ('ndcg10', 'r10', 'r50'):
        R[f'cran_{name}_{k}'] = nr.fmean(met[name][k])
for a, b_ in (('bm25', 'bm25+ce'), ('dense', 'dense+ce'), ('dense+ce', 'bm25+ce')):
    t = nr.paired_t(met[a]['ndcg10'], met[b_]['ndcg10'])
    t['p_rand'] = nr.randtest(met[a]['ndcg10'], met[b_]['ndcg10'])
    R[f'cran_t_{a}_vs_{b_}'] = t
    print(f'{b_} - {a}: mean {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} '
          f'[{t["lo"]:.3f}, {t["hi"]:.3f}] W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')
OUT['cranfield'] = {name: {k: v for k, v in m_.items()} for name, m_ in met.items()}

# query 185 traced
s185 = ce_all[Q185]
top5 = runs['bm25+ce'][Q185][:5]
R['q185_ce_top5'] = [(d, s185[d], nr.bm25_run(Q185).index(d) + 1, J[Q185].get(d, 0)) for d in top5]
for d, sc, br, g in R['q185_ce_top5']:
    print(f'  185: abstract {d:5s} logit {sc:7.3f}  BM25 rank {br:3d}  grade {g}')
rel185 = [d for d, g in J[Q185].items() if g > 0]
R['q185_rel_ranks_bm25'] = sorted(runs['bm25'][Q185].index(d) + 1 for d in rel185)
R['q185_rel_ranks_ce'] = sorted(runs['bm25+ce'][Q185].index(d) + 1 for d in rel185)
R['q185_ce_6to10'] = [(d, s185[d], nr.bm25_run(Q185).index(d) + 1, J[Q185].get(d, 0)) for d in runs['bm25+ce'][Q185][5:10]]
print('185 relevant at BM25 ranks', R['q185_rel_ranks_bm25'], '; after re-ranking', R['q185_rel_ranks_ce'])
for d, sc, br, g in R['q185_ce_6to10']:
    print(f'  185 (6-10): abstract {d:5s} logit {sc:7.3f}  BM25 rank {br:3d}  grade {g}')
R['q185_ndcg_bm25'] = nr.ndcg_cran(runs['bm25'][Q185], J[Q185], 10)
R['q185_ndcg_ce'] = nr.ndcg_cran(runs['bm25+ce'][Q185], J[Q185], 10)
print('185 nDCG@10 BM25', R['q185_ndcg_bm25'], 'CE', R['q185_ndcg_ce'])

# the logit as a probability: relevant and non-relevant pairs among BM25's top 50
rel_s = [ce_all[q][d] for q in qids for d in nr.bm25_run(q)[:DEPTH] if J[q].get(d, 0) > 0]
non_s = [ce_all[q][d] for q in qids for d in nr.bm25_run(q)[:DEPTH] if J[q].get(d, 0) <= 0]
R['cran_rel_pairs'] = len(rel_s)
R['cran_non_pairs'] = len(non_s)
R['cran_rel_median_logit'] = float(np.median(rel_s))
R['cran_non_median_logit'] = float(np.median(non_s))
R['cran_rel_share'] = Fr(len(rel_s), len(rel_s) + len(non_s))
R['cran_mean_sigma'] = float(np.mean(xenc.sigma(rel_s + non_s)))
# AUC of the logit for relevant against non-relevant pairs (pooled over queries)
gt =sum(int((np.array(rel_s) > x).sum()) for x in non_s)
eq = sum(int((np.array(rel_s) == x).sum()) for x in non_s)
R['cran_auc'] = (gt + 0.5 * eq) / (len(rel_s) * len(non_s))
print('relevant pairs', len(rel_s), 'non', len(non_s), 'median logit', R['cran_rel_median_logit'], R['cran_non_median_logit'],
      'mean sigma', R['cran_mean_sigma'], 'share relevant', float(R['cran_rel_share']), 'AUC', R['cran_auc'])


# =========================================================================================================
show('5. This site')
S = nr.site()
qrels = S['qrels']
top = [q for q in S['topical']]
site = {'bm25f': [], 'maxp': [], 'firstp': [], 'j10_bm25f': [], 'j10_maxp': []}
per_q = {}
n_pairs = 0
for q in top:
    qid = q['qid']
    judged = qrels.get(qid, {})
    slugs = nr.bm25f(q['query'], 20)
    sc = nr.site_ce(q['query'], slugs)
    n_pairs += sum(len(v) for v in sc.values())
    maxp = {s: (max(v) if v else -1e9) for s, v in sc.items()}
    firstp = {s: (v[0] if v else -1e9) for s, v in sc.items()}
    r_max = nr.rerank(slugs, maxp)
    r_first = nr.rerank(slugs, firstp)
    site['bm25f'].append(nr.ndcg10_site(slugs, judged))
    site['maxp'].append(nr.ndcg10_site(r_max, judged))
    site['firstp'].append(nr.ndcg10_site(r_first, judged))
    site['j10_bm25f'].append(sum(1 for s in slugs[:10] if s in judged) / 10)
    site['j10_maxp'].append(sum(1 for s in r_max[:10] if s in judged) / 10)
    per_q[qid] = {'bm25f': site['bm25f'][-1], 'maxp': site['maxp'][-1], 'firstp': site['firstp'][-1],
                  'n20': len(slugs), 'unjudged20': sum(1 for s in slugs if s not in judged)}
R['site_pairs'] = n_pairs
R['site_unjudged20'] = sum(v['unjudged20'] for v in per_q.values())
R['site_short'] = sum(1 for v in per_q.values() if v['n20'] < 20)
for k in ('bm25f', 'maxp', 'firstp', 'j10_bm25f', 'j10_maxp'):
    R[f'site_{k}'] = nr.fmean(site[k])
    print(f'{k:10s} {R[f"site_{k}"]:.4f}')
print('pairs scored', n_pairs, 'unjudged among the top 20s', R['site_unjudged20'], 'queries with fewer than 20 pages', R['site_short'])
for a, b_ in (('bm25f', 'maxp'), ('bm25f', 'firstp'), ('firstp', 'maxp')):
    t = nr.paired_t(site[a], site[b_])
    t['p_rand'] = nr.randtest(site[a], site[b_])
    R[f'site_t_{a}_vs_{b_}'] = t
    print(f'{b_} - {a}: mean {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} '
          f'[{t["lo"]:.3f}, {t["hi"]:.3f}] W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')
# by split (tune / held): nothing was tuned here, but report the held half as the convention asks
for split in ('tune', 'held'):
    idx = [i for i, q in enumerate(top) if q.get('split') == split]
    R[f'site_{split}_n'] = len(idx)
    for k in ('bm25f', 'maxp'):
        R[f'site_{split}_{k}'] = nr.fmean(site[k][i] for i in idx)
    print(split, len(idx), R[f'site_{split}_bm25f'], R[f'site_{split}_maxp'])
OUT['site_topical'] = per_q

# known items: BM25F's top 10 pages; three passages per page chosen by the bi-encoder; MaxP over those three
sv = nr.encode.site_vectors()
pid_row = {p['pid']: i for i, p in enumerate(sv['passages'])}
Vp = sv['vectors'].astype(np.float64)
known = S['known']
kq_vecs = nr.encode.encode([k['query'] for k in known]).astype(np.float64)
rr = {'bm25f': [], 'ce3': []}
KN_PAGES, KN_PASS = 10, 3
n_kpairs = 0
for k, qv in zip(known, kq_vecs):
    slugs = nr.bm25f(k['query'], KN_PAGES)
    sel = {}
    pairs, owner = [], []
    for s in slugs:
        ps = S['by_slug'].get(s, [])
        cos = [float(Vp[pid_row[p['pid']]] @ qv) for p in ps]
        best = [ps[i] for i in sorted(range(len(ps)), key=lambda i: (-cos[i], i))[:KN_PASS]]
        for p in best:
            pairs.append((k['query'], p['text']))
            owner.append(s)
    sc = xenc.score(pairs, progress=False) if pairs else []
    n_kpairs += len(pairs)
    best = {}
    for s, v in zip(owner, sc):
        best[s] = max(best.get(s, -1e9), float(v))
    r_ce = nr.rerank(slugs, {s: best.get(s, -1e9) for s in slugs})
    for name, r in (('bm25f', slugs), ('ce3', r_ce)):
        rr[name].append(1 / (r.index(k['slug']) + 1) if k['slug'] in r else 0.0)
R['known_n'] = len(known)
R['known_pairs'] = n_kpairs
for name in rr:
    R[f'known_mrr_{name}'] = nr.fmean(rr[name])
    R[f'known_s1_{name}'] = Fr(sum(1 for x in rr[name] if x == 1.0), len(known))
    print(f'known {name}: MRR {R[f"known_mrr_{name}"]:.4f}  S@1 {float(R[f"known_s1_{name}"]):.3f}')
t = nr.paired_t(rr['bm25f'], rr['ce3'])
t['p_rand'] = nr.randtest(rr['bm25f'], rr['ce3'])
R['known_t'] = t
print(f'known ce3 - bm25f: {t["mean"]:+.4f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')
R['known_target_in10'] = sum(1 for x in rr['bm25f'] if x > 0)
OUT['known'] = rr

# =========================================================================================================
show('6. Worked problems')
# Problem 1: the loss and gradients of a batch of three candidates
batch = [(2.0, 1), (2.0, 0), (-3.0, 0)]
R['p1_losses'] = [bce(z, y) for z, y in batch]
R['p1_total'] = math.fsum(R['p1_losses'])
R['p1_grads'] = [sig(z) - y for z, y in batch]
print('P1 losses', R['p1_losses'], 'total', R['p1_total'], 'grads', R['p1_grads'])
# Problem 2: the same count for a cross-encoder built on BERT-base (V 30,522, P 512, m 768, F 3,072, 12 blocks)
def count(V, P, m, F, ell):
    e = V * m + P * m + 2 * m + 2 * m
    b = 4 * (m * m + m) + 2 * m + (m * F + F) + (F * m + m) + 2 * m
    return e, b, e + ell * b + (m * m + m) + (m + 1)
R['p2_base'] = count(30522, 512, 768, 3072, 12)
assert count(V, P, m, F, ell)[2] == total
print('P2 BERT-base cross-encoder: embeddings, block, total', R['p2_base'])
# Problem 3: scoring every passage of the site for one query
site_lens = []
for q in S['topical']:
    for s in nr.bm25f(q['query'], 20):
        for p in S['by_slug'].get(s, []):
            site_lens.append(xenc.n_tokens(q['query'], p['text']))
R['site_len_median'] = float(np.median(site_lens))
R['site_len_n'] = len(site_lens)
L_s = min(int(R['site_len_median']), 512)
R['macs_site_median'] = macs(L_s)
R['macs_site_all'] = 11264 * macs(L_s)
print('P3 site pairs:', len(site_lens), 'median pieces', R['site_len_median'], 'multiply-adds per pair', f'{macs(L_s):,}',
      'all passages', f'{11264 * macs(L_s):,}')
# Problem 4: page scores from passage logits
pa, pb = [-2.0, 5.1, 0.3], [3.2, 3.0]
R['p4'] = {'maxp': (max(pa), max(pb)), 'firstp': (pa[0], pb[0]), 'sump': (math.fsum(pa), math.fsum(pb)),
           'sumsig': (math.fsum(sig(x) for x in pa), math.fsum(sig(x) for x in pb)),
           'sig': ([sig(x) for x in pa], [sig(x) for x in pb])}
print('P4', R['p4'])

print(f'\n{time.perf_counter() - T0:.0f} s')
(HERE / 'data').mkdir(exist_ok=True)


def jsonable(x):
    if isinstance(x, Fr):
        return float(x)
    if isinstance(x, dict):
        return {k: jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x


OUT['values'] = jsonable(R)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(OUT, indent=0), encoding='utf-8')

# =========================================================================================================
# Checks: value against the string the page shows (filled in after the page is written)
def tex(n):
    """An integer as the page writes it inside mathematics: 22{,}713{,}601."""
    return f'{n:,}'.replace(',', '{,}')


def exact(n, shown, what=''):
    """An exact integer shown in mathematics."""
    assert tex(n) == shown, (what, tex(n), shown)
    chk.text(shown, what)


# the pool behind the site's judgments, at the pinned commit
assert nr.pinned_pool_rankers() == {'baseline': 1200}
assert sum(len(v) for v in qrels.values()) == 1199
# known-item passes if every passage of BM25F's top 20 pages were read
R['known_pass20'] = sum(len(S['by_slug'].get(s, [])) for k in known for s in nr.bm25f(k['query'], 20))
assert 75_000 <= R['known_pass20'] <= 85_000, R['known_pass20']
# abstract 390 lacks the query's stem 'experiment' and has the other three
assert [w in C.docs['390'] for w in C.queries[Q185]] == [False, True, True, True]

T = R
c = R['cran_t_bm25_vs_bm25+ce']
cd = R['cran_t_dense_vs_dense+ce']
cx = R['cran_t_dense+ce_vs_bm25+ce']
sm = R['site_t_bm25f_vs_maxp']
sf = R['site_t_bm25f_vs_firstp']
sx = R['site_t_firstp_vs_maxp']
kt = R['known_t']
assert R['site_unjudged20'] == 49
import subprocess  # noqa: E402
def _show(rev, rel):
    return subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=nr.ROOT, capture_output=True, check=True).stdout.decode('utf-8')
assert len([l for l in _show('82a5d2f', 'tools/search/eval/pool.tsv').splitlines() if l.strip() and not l.startswith('#')]) - 1 == 1200
assert 'quadratic-weighted kappa 0.85' in _show('c057efe', 'tools/search/eval/judgment-sets.tsv')
assert _show('82a5d2f', 'tools/search/eval/pool.tsv') != _show('7cbca24', 'tools/search/eval/pool.tsv')
PM = nr.pool_membership(20)
assert PM['pairs'] == 1200 and PM['in_pool_unjudged'] == 1 and PM['judged_outside_pool'] == 0 and PM['pool_size'] == 1200
MS = json.loads((HERE / 'data' / 'multi-stage-ranking.json').read_text(encoding='utf-8'))['values']
R['len_ratio'] = R['macs_site_median'] / R['macs_cran_median']
CHECKS = [
    (R['len_ratio'], '1.44', 'site pair cost / Cranfield pair cost'),
    (PM['judged'], '1,151', 'pairs judged at c057efe'), (PM['pairs'] - PM['judged'], '49', 'pairs without judgment'),
    (PM['not_in_pool'], '48', 'pairs outside the 13 November pool'), (nr.skim_kappa(), '0.85', 'kappa read from judgment-sets.tsv'),
    (MS['site_10_3'], '0.752', 'from data/multi-stage-ranking.json'), (MS['site_10_None'], '0.755', ''),
    (R['q185_pieces_total'], '296', 'pieces of query 185 + abstract 856'),
    (R['q185_query_segment'], '8', 'first segment'),
    (100 * R['dep_block1_median'], '0.65', 'block 1 change, percent'),
    (100 * R['dep_block6_median'], '51', 'block 6 change, percent'),
    (R['sig2'], '0.881', 'sigma(2)'),
    (R['loss_rel_z2'], '0.127', 'loss rel'), (R['loss_non_z2'], '2.127', 'loss non'),
    (R['grad_rel_z2'], '-0.119', 'grad rel'),
    (R['shift_balanced'], '6.907', 'ln 999'), (R['p_read_balanced'], '0.910', '999/1098'),
    (100 * R['attn_share_256'], '10.0', 'attention share 256'), (100 * R['attn_share_512'], '18.2', 'attention share 512'),
    (R['macs_512'] / 1e9, '6.6', 'macs 512'), (R['cran_len_median'], '240', 'median Cranfield pair'),
    (R['macs_cran_median'] / 1e9, '2.8', 'macs median Cranfield'),
    (R['cran_over512'], '383', 'pairs over 512'), (R['cran_pairs50'], '11,250', 'pairs at depth 50'),
    (R['cran_bm25_ndcg10'], '0.368', ''), (R['cran_bm25_r10'], '0.397', ''), (R['cran_bm25_r50'], '0.642', ''),
    (R['cran_bm25+ce_ndcg10'], '0.383', ''), (R['cran_bm25+ce_r10'], '0.411', ''),
    (R['cran_dense_ndcg10'], '0.382', ''), (R['cran_dense_r10'], '0.416', ''), (R['cran_dense_r50'], '0.686', ''),
    (R['cran_dense+ce_ndcg10'], '0.396', ''), (R['cran_dense+ce_r10'], '0.430', ''),
    (c['mean'], '0.015', 'gain'), (c['t'], '1.50', 't'), (c['p'], '0.14', 'p'), (c['lo'], '-0.005', 'lo'), (c['hi'], '0.035', 'hi'),
    (c['p_rand'], '0.14', 'p rand'), (c['wins'], '103', ''), (c['losses'], '85', ''), (c['ties'], '37', ''),
    (cd['mean'], '0.014', 'dense gain'), (cd['p'], '0.26', ''),
    (-cx['mean'], '0.012', 'dense+ce over bm25+ce'), (-cx['t'], '2.63', ''), (cx['p'], '0.009', ''),
    (R['cran_rel_pairs'], '938', ''), (100 * R['cran_rel_share'], '8.3', ''),
    (R['cran_rel_median_logit'], '1.31', ''), (-R['cran_non_median_logit'], '3.64', ''),
    (R['cran_auc'], '0.781', 'AUC'), (R['cran_mean_sigma'], '0.259', 'mean sigma'),
    (R['q185_ndcg_bm25'], '0.807', ''), (R['q185_ndcg_ce'], '0.759', ''),
    (R['site_pairs'], '23,851', ''), (R['site_unjudged20'], '49', ''),
    (R['site_bm25f'], '0.753', ''), (R['site_maxp'], '0.783', ''), (R['site_firstp'], '0.765', ''),
    (R['site_j10_bm25f'], '0.978', ''), (R['site_j10_maxp'], '0.968', ''),
    (sm['mean'], '0.030', ''), (sm['t'], '1.45', ''), (sm['p'], '0.15', ''), (sm['lo'], '-0.011', ''), (sm['hi'], '0.070', ''),
    (sm['wins'], '35', ''), (sm['losses'], '25', ''),
    (sf['mean'], '0.011', ''), (sf['p'], '0.59', ''), (sx['mean'], '0.018', ''), (sx['p'], '0.26', ''),
    (R['site_held_n'], '31', ''), (R['site_held_bm25f'], '0.771', ''), (R['site_held_maxp'], '0.781', ''),
    (R['known_pairs'], '5,973', ''), (R['known_target_in10'], '200', ''),
    (R['known_mrr_bm25f'], '0.942', ''), (R['known_mrr_ce3'], '0.779', ''),
    (R['known_s1_bm25f'], '0.905', ''), (R['known_s1_ce3'], '0.615', ''),
    (kt['mean'], '-0.163', ''), (kt['t'], '-7.85', ''), (kt['wins'], '9', ''), (kt['losses'], '66', ''), (kt['ties'], '125', ''),
    (R['known_pass20'] / 1000, '80', 'about 80,000 passes'),
    (R['p1_losses'][2], '0.049', ''), (R['p1_total'], '2.302', ''), (R['p1_grads'][2], '0.047', ''),
    (R['p2_base'][2] / 1e6, '109.5', ''), (R['p2_base'][2] / total, '4.8', ''),
    (R['site_len_median'], '334', ''), (R['macs_site_median'] / 1e9, '4.1', ''), (R['macs_site_all'] / 1e13, '4.6', ''),
    (R['p4']['sumsig'][0], '1.688', ''), (R['p4']['sumsig'][1], '1.913', ''),
]
for value, shown, what in CHECKS:
    chk(value, shown, what)
# p < 0.001 on the known items
assert kt['p'] < 0.001 and kt['p_rand'] < 0.001
assert abs(R['q185_ce_6to10'][0][1] - 2.27) > 0   # (390 is sixth)
assert R['q185_ce_6to10'][0][0] == '390' and [d for d, *_ in R['q185_ce_top5']] == ['856', '857', '1008', '766', '858']
s859 = s185['859']
chk(s859, '2.27', 'logit of 859')
assert '859' not in runs['bm25+ce'][Q185][:10] and '948' in runs['bm25+ce'][Q185][:10]
for n, shown in ((total, '22{,}713{,}601'), (emb, '11{,}918{,}592'), (block, '1{,}774{,}464'), (ell * block, '10{,}646{,}784'),
                 (pooler, '147{,}840'), (R['macs_256'], '3{,}019{,}898{,}880'), (R['macs_256'] // m, '7{,}864{,}320'),
                 (R['p2_base'][0], '23{,}837{,}184'), (R['p2_base'][1], '7{,}087{,}872'), (12 * R['p2_base'][1], '85{,}054{,}464'),
                 (R['p2_base'][2], '109{,}483{,}009'), (12 * 334 * m * m, '591{,}003{,}648'), (2 * 334 * 334 * m, '85{,}675{,}008'),
                 (12 * 334 * m * m + 2 * 334 * 334 * m, '676{,}678{,}656'), (R['macs_site_median'], '4{,}060{,}071{,}936'),
                 (6 * (12 * 16 * m * m + 2 * 16 * 16 * m), '171{,}048{,}960'), (11264 * m, '4{,}325{,}376')):
    exact(n, shown)
assert R['macs_256'] % m == 0
assert round(R['macs_site_all'] / (6 * (12 * 16 * m * m + 2 * 16 * 16 * m) + 11264 * m), -4) == 260000
# ---- fix round (appended; earlier output unchanged) -------------------------------------------------------
# The query of the same length as query 185, used to show that passage vectors depend on the query's words.
assert R['other_query'] == '106'
chk.text('Query 106', 'query of the same length as 185')
# Query 185: abstract 15 (grade 4, BM25 rank 14) is the re-ranker's seventh; both top tens hold six relevant.
d15 = R['q185_ce_6to10'][1]
assert d15[0] == '15' and d15[2] == 14 and d15[3] == 4 and runs['bm25+ce'][Q185].index('15') + 1 == 7
rel10 = {name: sum(1 for d in runs[name][Q185][:10] if J[Q185].get(d, 0) > 0) for name in ('bm25', 'bm25+ce')}
assert rel10 == {'bm25': 6, 'bm25+ce': 6}, rel10
chk.text('abstract 15, relevant at the lowest grade, 4, up from BM25\'s rank 14 to seventh', 'abstract 15')
chk.text('Both top tens hold six relevant abstracts', 'six relevant in both top tens')
# About 400 cross-encoder passes per topical query on the site (23,851 pairs over 60 queries).
per_q_pairs = Fr(R['site_pairs'], len(top))
assert len(top) == 60 and 350 <= per_q_pairs < 450, per_q_pairs
chk.text('about 400 passes per topical query', 'site pairs per query')
# What can be done before the query: block 1's Q, K, V projections at the passage positions (3 L_p m^2) and the
# passage-to-passage part of its attention (scores and weighted sums, 2 L_p^2 m). With L_p < L the share of
# ell (12 L m^2 + 2 L^2 m) is below (3m + 2L) / (72m + 12L) (ell = 6, F = 4m); at L = 256, exactly 13/240.
assert ell == 6 and F == 4 * m
bound = Fr(3 * m + 2 * 256, 12 * ell * m + 2 * ell * 256)
assert bound == Fr(13, 240), bound
for Lp in range(1, 256):
    assert Fr(3 * Lp * m * m + 2 * Lp * Lp * m, macs(256)) < bound
chk.text('13/240', 'precomputable share bound at L = 256')
chk(100 * bound, '5.4', 'precomputable share, percent')
print(f'fix round: other query {R["other_query"]}; abstract 15 at CE rank 7 (BM25 rank 14, grade 4); relevant in top 10 '
      f'{rel10}; site pairs per topical query {float(per_q_pairs):.1f}; precomputable share bound at L=256 {bound} '
      f'({float(bound):.4f})')
chk.done(SLUG)
