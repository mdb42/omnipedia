"""Numbers of the library article hard-negatives-and-distillation.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, PyTorch
(CPU), sentence-transformers, ir_datasets, NLTK. The bi-encoder is the site's pinned model through
encode.py. The teacher of parts 4 and 5 is a cross-encoder, which is not a bi-encoder and so does not go
through encode.py; it is pinned here by name and revision and cached beside the pinned bi-encoder:

    TEACHER   cross-encoder/ms-marco-MiniLM-L6-v2
    REVISION  233902d25c440f23af6f7d6e94d2946bac0bee0a
    its scores for the pairs of part 4 are cached in <system temp>/dense-retrieval-cache/teacher/

Run from the repository root or from this folder:

    python tools/experiments/dense/hard-negatives-and-distillation.py

Parts
  1. The contrastive loss on query 185 with random and with mined negatives, by hand.
  2. Gradient size with respect to the encoder's parameters for random, BM25-mined and model-mined
     negatives: 30 seeds of 4 Cranfield queries each (reduced scale: 360 backward passes, cached per seed).
     NOTE: once computed, these values are READ from <system temp>/dense-retrieval-cache/gradnorm/ and are
     not recomputed; a rerun therefore checks the summary statistics, not the backward passes. Delete that
     file to recompute them (tens of minutes). The teacher's scores (parts 4 and 5) are cached the same way.
  3. False negatives when only one relevant abstract per query is labelled: 30 seeds.
  4. A cross-encoder teacher on the mined negatives: margins for true and for false negatives, filtering.
  5. A toy training run: a linear layer on the frozen vectors, trained with random, BM25-mined, statically
     mined and refreshed (ANCE-like) negatives, with full and with one-per-query labels, and with the
     margin-MSE loss against the teacher; 30 seeds each.
  6. Margin-MSE: the loss and its gradient on three triples in exact arithmetic; the two-candidate
     distillation limit; worked problems.

Seeded throughout. Parts 2 and 5 run PyTorch on four threads, in single precision (part 2, the model's own)
and double precision (part 5); their results are quoted to three decimals, and a different machine or
thread count may change a last digit, in which case the asserts at the end say which. Writes data/hard-negatives.json.
"""
import hashlib
import json
import math
import os
import sys
import tempfile
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode    # noqa: E402
import siteruns  # noqa: E402
from siteruns import fmean, median_iqr  # noqa: E402

SLUG = 'hard-negatives-and-distillation'
chk = siteruns.Checks()
OUT = {}
T0 = time.perf_counter()
SEEDS = list(range(1, 31))
TAU = 0.05            # the temperature the pinned model was trained with (scale 20 in its train_script.py)
N_NEG = 7
TEACHER = 'cross-encoder/ms-marco-MiniLM-L6-v2'
TEACHER_REV = '233902d25c440f23af6f7d6e94d2946bac0bee0a'

C = siteruns.cran()
cv = encode.cranfield_vectors()
texts = encode.cranfield_texts()
doc_ids, X = cv['doc_ids'], cv['docs'].astype(np.float64)
qid_list, QV = cv['query_ids'], cv['queries'].astype(np.float64)
dpos = {d: i for i, d in enumerate(doc_ids)}
qpos = {q: i for i, q in enumerate(qid_list)}
N = len(doc_ids)
qids = sorted(C.queries, key=int)
assert set(qids) == set(qid_list)
REL = {q: sorted((d for d, g in C.qrels[q].items() if g > 0), key=int) for q in qids}
dev, test = siteruns.cran_split()
SIM = QV @ X.T                                             # cosine of every query with every abstract
DENSE_RANK = {q: [doc_ids[j] for j in np.lexsort((np.arange(N), -SIM[qpos[q]]))] for q in qids}
BM25_RANK = {q: C.bm25(C.queries[q]) for q in qids}


def softmax_loss(pos, negs, tau=TAU):
    """-ln of the softmax probability of the positive among itself and the negatives; also the probabilities."""
    z = np.array([pos] + list(negs)) / tau
    z -= z.max()
    p = np.exp(z) / np.exp(z).sum()
    return -math.log(p[0]), p


# ======================================================================================================
print('1. The contrastive loss on query 185')
q = '185'
print('   query:', texts['query_texts'][qpos[q]])
pos = REL[q][0]                                            # lowest-numbered relevant abstract
rng = np.random.default_rng(185)
nonrel = [d for d in doc_ids if d not in REL[q]]
rand_negs = sorted(rng.choice(nonrel, N_NEG, replace=False), key=int)
mined = [d for d in DENSE_RANK[q] if d not in REL[q]][:N_NEG]
s_pos = SIM[qpos[q], dpos[pos]]
s_rand = [SIM[qpos[q], dpos[d]] for d in rand_negs]
s_mined = [SIM[qpos[q], dpos[d]] for d in mined]
l_rand, p_rand = softmax_loss(s_pos, s_rand)
l_mined, p_mined = softmax_loss(s_pos, s_mined)
print(f'   positive: abstract {pos}, cosine {s_pos:.3f}; {len(REL[q])} relevant abstracts; rank of the positive in the dense run '
      f'{DENSE_RANK[q].index(pos) + 1}')
print('   random negatives (seed 185):', ', '.join(f'{d} ({s:.3f})' for d, s in zip(rand_negs, s_rand)))
print(f'     loss {l_rand:.5f}; probability of the positive {p_rand[0]:.5f}; total weight on the negatives {1 - p_rand[0]:.5f}')
print('   mined negatives (top non-relevant of the dense run):', ', '.join(f'{d} ({s:.3f})' for d, s in zip(mined, s_mined)))
print(f'     loss {l_mined:.4f}; probability of the positive {p_mined[0]:.4f}; total weight on the negatives {1 - p_mined[0]:.4f}')
print(f'     gradient of the loss with respect to the positive score: random {-(1 - p_rand[0]) / TAU:.4f}, mined {-(1 - p_mined[0]) / TAU:.3f}; '
      f'ratio {(1 - p_mined[0]) / (1 - p_rand[0]):.0f}')
OUT['q185'] = {'pos': pos, 's_pos': s_pos, 'rand': [(d, float(v)) for d, v in zip(rand_negs, s_rand)],
               'mined': [(d, float(v)) for d, v in zip(mined, s_mined)], 'l_rand': l_rand, 'l_mined': l_mined,
               'sorted': [float(v) for v in np.sort(SIM[qpos[q]])[::-1]],
               'rel_ranks': [DENSE_RANK[q].index(d) + 1 for d in REL[q]],
               'rand_ranks': [DENSE_RANK[q].index(d) + 1 for d in rand_negs],
               'mined_ranks': [DENSE_RANK[q].index(d) + 1 for d in mined]}
# informative negatives: non-relevant abstracts the encoder scores at least as high as the positive
h185 = sum(SIM[qpos[q], dpos[d]] >= s_pos for d in nonrel)
M185 = len(nonrel)


def p_any(M, h, n):
    """Chance that n draws without replacement from M candidates include at least one of h marked ones."""
    return 1 - math.exp(math.lgamma(M - h + 1) - math.lgamma(M - h - n + 1) - math.lgamma(M + 1) + math.lgamma(M - n + 1))


p185 = p_any(M185, h185, N_NEG)
assert abs(p185 - (1 - Fr(math.comb(M185 - h185, N_NEG), math.comb(M185, N_NEG)))) < 1e-9
pmarco = p_any(8_800_000, 200, 127)
print(f'   informative negatives for this pair: {h185} of {M185} non-relevant abstracts; chance that 7 random draws hold one: {p185:.4f} '
      f'(n h / M = {N_NEG * h185 / M185:.4f})')
print(f'   8.8 million passages, 127 negatives, 200 informative: {pmarco:.5f} (n h / M = {127 * 200 / 8.8e6:.5f}), one example in {1 / pmarco:.0f}')
p4 = p_any(10 ** 6, 50, 31)
print(f'   Problem 4: one million passages, 50 informative, 31 negatives: {p4:.5f}; (1 - 0.00005)^31 = {(1 - 5e-5) ** 31:.5f}; '
      f'negatives for a chance of one half: {math.log(0.5) / math.log(1 - 5e-5):.1f}')
OUT['informative'] = {'h185': int(h185), 'M185': M185, 'p185': p185, 'pmarco': pmarco, 'p4': p4}

# ======================================================================================================
print('\n2. Gradient size with respect to the encoder\'s parameters (30 seeds x 4 queries x 3 kinds of negatives)')
import torch  # noqa: E402

torch.set_num_threads(4)
st = encode.model()
st.eval()
params = [p for p in st.parameters() if p.requires_grad]


def grad_norm(query_text, pos_text, neg_texts):
    for p in params:
        p.grad = None
    batch = [query_text, pos_text] + neg_texts
    feats = st.preprocess(batch) if hasattr(st, 'preprocess') else st.tokenize(batch)
    emb = st(feats)['sentence_embedding']
    emb = torch.nn.functional.normalize(emb, dim=1)
    scores = (emb[1:] @ emb[0]) / TAU
    loss = -torch.log_softmax(scores, dim=0)[0]
    loss.backward()
    g2 = 0.0
    for p in params:
        if p.grad is not None:
            g2 += float((p.grad.double() ** 2).sum())
    return float(loss.detach()), math.sqrt(g2)


doc_text = dict(zip(texts['doc_ids'], texts['doc_texts']))
q_text = dict(zip(texts['query_ids'], texts['query_texts']))
Q_PER_SEED = 4
grad = {k: [] for k in ('random', 'bm25', 'dense')}
loss_s = {k: [] for k in grad}
t2 = time.perf_counter()
# The 360 backward passes take tens of minutes on a shared CPU, so each seed's result is kept in the cache
# folder (keyed by the model revision and the settings) and recomputed only when missing.
gcache = encode.CACHE / 'gradnorm' / f'{encode.REVISION[:12]}-q{Q_PER_SEED}-n{N_NEG}-tau{TAU}.json'
done_seeds = json.loads(gcache.read_text(encoding='utf-8')) if gcache.exists() else {}
for seed in SEEDS:
    if str(seed) not in done_seeds:
        rng = np.random.default_rng([2, seed])
        qs = list(rng.choice(qids, Q_PER_SEED, replace=False))
        g = {k: [] for k in grad}
        ls = {k: [] for k in grad}
        for q in qs:
            pos = str(rng.choice(REL[q]))
            nonrel = [d for d in doc_ids if d not in REL[q]]
            negs = {'random': [str(d) for d in rng.choice(nonrel, N_NEG, replace=False)],
                    'bm25': [d for d in BM25_RANK[q] if d not in REL[q]][:N_NEG],
                    'dense': [d for d in DENSE_RANK[q] if d not in REL[q]][:N_NEG]}
            for k, ns in negs.items():
                l, gn = grad_norm(q_text[q], doc_text[pos], [doc_text[d] for d in ns])
                g[k].append(gn)
                ls[k].append(l)
        done_seeds[str(seed)] = {'grad': g, 'loss': ls}
        gcache.parent.mkdir(parents=True, exist_ok=True)
        gcache.write_text(json.dumps(done_seeds), encoding='utf-8')
        print(f'     seed {seed} done at {time.perf_counter() - t2:.0f} s', file=sys.stderr, flush=True)
    for k in grad:
        grad[k].append(float(np.median(done_seeds[str(seed)]['grad'][k])))
        loss_s[k].append(float(np.median(done_seeds[str(seed)]['loss'][k])))
ratio_seed = [a_ / b_ for a_, b_ in zip(grad['dense'], grad['random'])]
print(f'   ({time.perf_counter() - t2:.0f} s) per seed: the median over its {Q_PER_SEED} queries; then median [quartiles] over 30 seeds')
for k in grad:
    a, b = median_iqr(grad[k]), median_iqr(loss_s[k])
    print(f'     {k:7s} negatives: gradient norm {a[0]:.2f} [{a[1]:.2f}, {a[2]:.2f}]   loss {b[0]:.4f} [{b[1]:.4f}, {b[2]:.4f}]')
r_ = median_iqr(ratio_seed)
print(f'     gradient norm, encoder-mined over random, per seed: {r_[0]:.1f} [{r_[1]:.1f}, {r_[2]:.1f}]')
OUT['grad'] = {k: {'grad': median_iqr(grad[k]), 'loss': median_iqr(loss_s[k])} for k in grad}
OUT['grad_ratio'] = r_
# the same 120 draws (30 seeds x 4 queries) taken one by one, not as seed medians
draws = {k: [v for seed in SEEDS for v in done_seeds[str(seed)]['grad'][k]] for k in grad}
OUT['grad_draws'] = {k: median_iqr(draws[k]) for k in grad}
for k in grad:
    d_ = OUT['grad_draws'][k]
    print(f'     {k:7s} negatives, all {len(draws[k])} draws: gradient norm median {d_[0]:.1f}, quartiles {d_[1]:.1f} and {d_[2]:.1f}, '
          f'range {min(draws[k]):.1f} to {max(draws[k]):.1f}; share of draws below 10: {float(np.mean(np.array(draws[k]) < 10)):.3f}')
# What makes a random draw long or short: replay the seeds' generators (the same calls in the same order as the loop
# above, without the backward passes) to recover each random draw's negatives, and take the cosine of the draw's
# closest negative to the query minus the positive's (cached vectors).
from scipy import stats as _st  # noqa: E402
margin_r, loss_r = [], []
for seed in SEEDS:
    rng = np.random.default_rng([2, seed])
    qs = list(rng.choice(qids, Q_PER_SEED, replace=False))
    for q in qs:
        pos = str(rng.choice(REL[q]))
        nonrel = [d for d in doc_ids if d not in REL[q]]
        ns = [str(d) for d in rng.choice(nonrel, N_NEG, replace=False)]
        margin_r.append(max(SIM[qpos[q], dpos[d]] for d in ns) - SIM[qpos[q], dpos[pos]])
    loss_r.extend(done_seeds[str(seed)]['loss']['random'])
margin_r, loss_r, g_r = np.array(margin_r), np.array(loss_r), np.array(draws['random'])
OUT['random_draws'] = {'rho_margin': float(_st.spearmanr(g_r, margin_r)[0]), 'rho_loss': float(_st.spearmanr(g_r, loss_r)[0]),
                       'n_above': int((margin_r > 0).sum()), 'med_above': float(np.median(g_r[margin_r > 0])),
                       'med_below': float(np.median(g_r[margin_r <= 0]))}
print('     random draws: rank correlation of gradient length with (closest negative - positive cosine) '
      f'{OUT["random_draws"]["rho_margin"]:.3f}, with the loss {OUT["random_draws"]["rho_loss"]:.3f}; draws with a negative above '
      f'the positive {OUT["random_draws"]["n_above"]}, median gradient {OUT["random_draws"]["med_above"]:.1f}; the others '
      f'{OUT["random_draws"]["med_below"]:.1f}')

# ======================================================================================================
print('\n3. False negatives when one relevant abstract per query is labelled (30 seeds)')
multi = [q for q in qids if len(REL[q]) >= 2]
print(f'   {len(multi)} of {len(qids)} queries have at least two relevant abstracts; mean relevant per query '
      f'{fmean(len(REL[q]) for q in qids):.2f}')
DEPTHS = (1, 5, 10, 20, 50)
fn = {(src, k): [] for src in ('dense', 'bm25') for k in DEPTHS}
fn_any = {(src, k): [] for src in ('dense', 'bm25') for k in DEPTHS}
fn_rand = []
labelled = {}
for seed in SEEDS:
    rng = np.random.default_rng([3, seed])
    lab = {q: str(rng.choice(REL[q])) for q in multi}
    labelled[seed] = lab
    fn_rand.append(fmean((len(REL[q]) - 1) / (N - 1) for q in multi))
    for src, runs in (('dense', DENSE_RANK), ('bm25', BM25_RANK)):
        for k in DEPTHS:
            shares, anyq = [], []
            for q in multi:
                cand = [d for d in runs[q] if d != lab[q]][:k]
                hidden = sum(d in REL[q] for d in cand)
                shares.append(hidden / k)
                anyq.append(hidden > 0)
            fn[(src, k)].append(fmean(shares))
            fn_any[(src, k)].append(fmean(anyq))
for src in ('dense', 'bm25'):
    for k in DEPTHS:
        a, b = median_iqr(fn[(src, k)]), median_iqr(fn_any[(src, k)])
        print(f'     {src:5s} top {k:2d} unlabelled: share relevant {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]; '
              f'queries with at least one {b[0]:.3f} [{b[1]:.3f}, {b[2]:.3f}]')
r_ = median_iqr(fn_rand)
print(f'     random unlabelled abstract: share relevant {r_[0]:.4f} (the same for every seed: {r_[1] == r_[2]})')
OUT['false_negatives'] = {f'{s}|{k}': median_iqr(v) for (s, k), v in fn.items()}
OUT['false_negatives_any'] = {f'{s}|{k}': median_iqr(v) for (s, k), v in fn_any.items()}
OUT['false_negatives_random'] = r_[0]

# ======================================================================================================
print('\n4. A cross-encoder teacher on the mined negatives (labels of seed 1; top 10 unlabelled of the dense run)')


def teacher_scores(pairs):
    """Scores of (query id, abstract id) pairs by the pinned cross-encoder, cached by the list of pairs."""
    key = hashlib.sha256(json.dumps(pairs).encode()).hexdigest()[:16]
    path = encode.CACHE / 'teacher' / f'{TEACHER_REV[:12]}-{key}.npy'
    if path.exists():
        return np.load(path)
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    from huggingface_hub import snapshot_download
    from sentence_transformers import CrossEncoder
    d = snapshot_download(repo_id=TEACHER, revision=TEACHER_REV, cache_dir=str(encode.CACHE / 'models'), token=False,
                          allow_patterns=['config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json',
                                          'special_tokens_map.json', 'vocab.txt'])
    sha = hashlib.sha256((Path(d) / 'model.safetensors').read_bytes()).hexdigest()
    print('     teacher weights sha256', sha, file=sys.stderr)
    ce = CrossEncoder(d, device='cpu', max_length=512, activation_fn=torch.nn.Identity())
    t = time.perf_counter()
    s = np.asarray(ce.predict([(q_text[q], doc_text[d]) for q, d in pairs], batch_size=32, show_progress_bar=False), dtype=np.float64)
    print(f'     teacher scored {len(pairs)} pairs in {time.perf_counter() - t:.0f} s', file=sys.stderr)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, s)
    return s


lab = labelled[1]
pairs, kinds = [], []
for q in multi:
    pairs.append((q, lab[q])); kinds.append('pos')
    for d in [d for d in DENSE_RANK[q] if d != lab[q]][:10]:
        pairs.append((q, d)); kinds.append('false' if d in REL[q] else 'true')
ts = teacher_scores(pairs)
tscore = {p: s for p, s in zip(map(tuple, pairs), ts)}
kinds = np.array(kinds)
print(f'   {len(pairs):,} pairs: {int((kinds == "pos").sum())} labelled positives, {int((kinds == "true").sum()):,} true negatives, '
      f'{int((kinds == "false").sum())} false negatives (relevant but unlabelled)')
for k in ('pos', 'false', 'true'):
    v = ts[kinds == k]
    print(f'     teacher score, {k:5s}: median {np.median(v):6.2f}, quartiles {np.percentile(v, 25):6.2f} to {np.percentile(v, 75):6.2f}')
print(f'     teacher score range {ts.min():.2f} to {ts.max():.2f}; student cosine range over the same pairs '
      f'{min(SIM[qpos[q], dpos[d]] for q, d in pairs):.3f} to {max(SIM[qpos[q], dpos[d]] for q, d in pairs):.3f}')
dT = {'true': [], 'false': []}
dS = {'true': [], 'false': []}
for (q, d), k in zip(pairs, kinds):
    if k == 'pos':
        continue
    dT[k].append(tscore[(q, lab[q])] - tscore[(q, d)])
    dS[k].append(SIM[qpos[q], dpos[lab[q]]] - SIM[qpos[q], dpos[d]])
for k in ('true', 'false'):
    v = np.array(dT[k])
    print(f'     teacher margin Delta_T, {k:5s} negatives: median {np.median(v):5.2f}, quartiles {np.percentile(v, 25):5.2f} to '
          f'{np.percentile(v, 75):5.2f}; share with Delta_T <= 0: {float((v <= 0).mean()):.3f}; '
          f'student margin (cosine) median {np.median(dS[k]):.3f}, share <= 0: {float((np.array(dS[k]) <= 0).mean()):.3f}')
# how well does the teacher's score separate hidden positives from true negatives? (probability that a random
# false negative outscores a random true negative: the area under the ROC curve)
tf, tt = ts[kinds == 'false'], ts[kinds == 'true']
auc_t = float((tf[:, None] > tt[None, :]).mean() + 0.5 * (tf[:, None] == tt[None, :]).mean())
sf = np.array([SIM[qpos[q], dpos[d]] for (q, d), k in zip(pairs, kinds) if k == 'false'])
stn = np.array([SIM[qpos[q], dpos[d]] for (q, d), k in zip(pairs, kinds) if k == 'true'])
auc_s = float((sf[:, None] > stn[None, :]).mean() + 0.5 * (sf[:, None] == stn[None, :]).mean())
print(f'     AUC for telling false from true negatives: teacher score {auc_t:.3f}, student cosine {auc_s:.3f}')
# denoising in the manner of RocketQA: keep a mined negative only if the teacher's score is low
sig = 1 / (1 + np.exp(-ts))
for thr in (0.1, 0.5):
    kept = sig < thr
    kt, kf = int((kept & (kinds == 'true')).sum()), int((kept & (kinds == 'false')).sum())
    nt, nf = int((kinds == 'true').sum()), int((kinds == 'false').sum())
    print(f'     keep negatives with logistic(teacher score) < {thr}: keeps {kt:,} of {nt:,} true negatives ({kt / nt:.3f}) and '
          f'{kf} of {nf} false negatives ({kf / nf:.3f}); false-negative share falls from {nf / (nt + nf):.3f} to {kf / (kt + kf):.3f}')
OUT['teacher'] = {'auc_teacher': auc_t, 'auc_student': auc_s,
                  'median_dT_true': float(np.median(dT['true'])), 'median_dT_false': float(np.median(dT['false']))}
# the same two areas for each of the 30 labellings of part 3 (the figures above are for seed 1 alone)
union = sorted({(q, d) for seed in SEEDS for q in multi for d in [d for d in DENSE_RANK[q] if d != labelled[seed][q]][:10]},
               key=lambda p: (int(p[0]), int(p[1])))
tu = dict(zip(union, teacher_scores([list(p) for p in union])))
auc30 = {'teacher': [], 'student': []}
for seed in SEEDS:
    f_t, t_t, f_s, t_s = [], [], [], []
    for q in multi:
        for d in [d for d in DENSE_RANK[q] if d != labelled[seed][q]][:10]:
            (f_t if d in REL[q] else t_t).append(tu[(q, d)])
            (f_s if d in REL[q] else t_s).append(SIM[qpos[q], dpos[d]])
    for name, f_, t_ in (('teacher', np.array(f_t), np.array(t_t)), ('student', np.array(f_s), np.array(t_s))):
        auc30[name].append(float((f_[:, None] > t_[None, :]).mean() + 0.5 * (f_[:, None] == t_[None, :]).mean()))
assert abs(auc30['teacher'][0] - auc_t) < 1e-12 and abs(auc30['student'][0] - auc_s) < 1e-12     # seed 1 is the case above
for name in auc30:
    a_ = median_iqr(auc30[name])
    print(f'     AUC over the 30 labellings, {name}: median {a_[0]:.3f} [{a_[1]:.3f}, {a_[2]:.3f}], range {min(auc30[name]):.3f} to {max(auc30[name]):.3f}')
OUT['teacher_auc30'] = {k: median_iqr(v) for k, v in auc30.items()}
print(f'     ({len(union):,} distinct mined pairs scored by the teacher over the 30 labellings)')

# ======================================================================================================
print('\n5. Toy training: a linear layer on the frozen vectors (30 seeds per condition)')
torch.set_num_threads(4)
Xt = torch.tensor(X)
Qt = torch.tensor(QV)
STEPS, LR, POOL, REFRESH = 60, 2e-4, 30, 10
bm25_pool_full = {q: [d for d in BM25_RANK[q] if d not in REL[q]][:POOL] for q in dev}
teacher_all = None


def evaluate(W, qs):
    with torch.no_grad():
        P = torch.nn.functional.normalize(Xt @ W.T, dim=1)
        Qn = torch.nn.functional.normalize(Qt @ W.T, dim=1)
        S = (Qn @ P.T).numpy()
    nd, rc = [], []
    for q in qs:
        rank = [doc_ids[j] for j in np.lexsort((np.arange(N), -S[qpos[q]]))[:100]]
        nd.append(siteruns.ndcg_cran(rank, C.qrels[q]))
        rc.append(siteruns.recall_cran(rank, C.qrels[q], 100))
    return (fmean(nd), fmean(rc), S) if qs else (float('nan'), float('nan'), S)


DEVROW = {q: i for i, q in enumerate(dev)}
RELM = np.zeros((len(dev), N), dtype=bool)                        # which abstracts are relevant by the full judgments
for q in dev:
    RELM[DEVROW[q], [dpos[d] for d in REL[q]]] = True
TEACH = np.full((len(dev), N), np.nan)                            # teacher scores, filled in below


def train(kind, labels, seed, loss='contrastive', denoise=None):
    """labels: {query: [labelled relevant abstracts]} for the development queries. Returns test nDCG@10, recall@100
    and the share of the negatives used that were in fact relevant."""
    rng = np.random.default_rng([5, seed])
    W = torch.eye(X.shape[1], dtype=torch.float64, requires_grad=True)
    opt = torch.optim.Adam([W], lr=LR)
    pairs = [(q, d) for q in dev for d in labels[q]]
    qi = torch.tensor([qpos[q] for q, _ in pairs])
    pi = torch.tensor([dpos[d] for _, d in pairs])
    pq = np.array([DEVROW[q] for q, _ in pairs])                  # row of each pair's query among the development queries
    pools = None
    hidden, used = 0, 0

    def as_matrix(pool_lists):
        """Pools of different lengths as one padded matrix of abstract rows, with the lengths."""
        lens = np.array([len(pool_lists[q]) for q in dev])
        M = np.zeros((len(dev), lens.max()), dtype=np.int64)
        for q in dev:
            M[DEVROW[q], :len(pool_lists[q])] = [dpos[d] for d in pool_lists[q]]
        return M, lens

    for step in range(STEPS):
        if kind == 'random' and pools is None:
            pools = as_matrix({q: [d for d in doc_ids if d not in labels[q]] for q in dev})
        if kind == 'bm25' and pools is None:
            pools = as_matrix({q: [d for d in BM25_RANK[q] if d not in labels[q]][:POOL] for q in dev})
        if kind in ('static', 'refresh') and (pools is None or (kind == 'refresh' and step % REFRESH == 0)):
            _, _, S = evaluate(W.detach(), [])
            pl = {q: [doc_ids[j] for j in np.lexsort((np.arange(N), -S[qpos[q]]))[:POOL + len(labels[q])]
                      if doc_ids[j] not in labels[q]][:POOL] for q in dev}
            if denoise is not None:
                pl = {q: [d for d in pl[q] if denoise(q, d)] or pl[q] for q in dev}
            pools = as_matrix(pl)
        PM, PL = pools
        # seven draws per pair, uniformly and with replacement, from the pair's pool
        pick = np.floor(rng.random((len(pairs), N_NEG)) * PL[pq][:, None]).astype(np.int64)
        negs = PM[pq[:, None], pick]
        hidden += int(RELM[pq[:, None], negs].sum())
        used += negs.size
        ni = torch.tensor(negs)
        P_all = torch.nn.functional.normalize(Xt @ W.T, dim=1)      # every abstract once, then indexed
        Q_all = torch.nn.functional.normalize(Qt @ W.T, dim=1)
        Qn, Pn, Nn = Q_all[qi], P_all[pi], P_all[ni]
        sp = (Qn * Pn).sum(1)
        sn = torch.einsum('bd,bnd->bn', Qn, Nn)
        if loss == 'contrastive':
            logits = torch.cat([sp[:, None], sn], dim=1) / TAU
            L = -torch.log_softmax(logits, dim=1)[:, 0].mean()
        else:                                   # margin-MSE against the teacher, student score = cosine / TAU
            tq = torch.tensor(TEACH[pq[:, None], negs])
            tp = torch.tensor(TEACH[pq, pi.numpy()])
            assert not (torch.isnan(tq).any() or torch.isnan(tp).any())   # every pair used has a teacher score
            L = (((sp[:, None] - sn) / TAU - (tp[:, None] - tq)) ** 2).mean()
        opt.zero_grad()
        L.backward()
        opt.step()
    nd, rc, _ = evaluate(W.detach(), test)
    return nd, rc, hidden / used


base_nd, base_rc, _ = evaluate(torch.eye(X.shape[1], dtype=torch.float64), test)
print(f'   frozen model on the {len(test)} test queries: nDCG@10 {base_nd:.3f}, recall@100 {base_rc:.3f}')
print(f'   {STEPS} full-batch Adam steps, learning rate {LR}, {N_NEG} negatives per pair drawn from a pool of {POOL}, '
      f'temperature {TAU}; refreshed pools are rebuilt every {REFRESH} steps')
full = {q: REL[q] for q in dev}
toy = {}
t5 = time.perf_counter()
for regime in ('full', 'one'):
    for kind in ('random', 'bm25', 'static', 'refresh'):
        res = []
        for seed in SEEDS:
            labels = full if regime == 'full' else {q: [str(np.random.default_rng([55, seed]).choice(REL[q]))] for q in dev}
            res.append(train(kind, labels, seed))
        toy[(regime, kind)] = res
        a, b, h = median_iqr([r[0] for r in res]), median_iqr([r[1] for r in res]), median_iqr([r[2] for r in res])
        print(f'     labels {regime:4s} negatives {kind:8s} nDCG@10 {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]  recall@100 {b[0]:.3f} '
              f'[{b[1]:.3f}, {b[2]:.3f}]  negatives that were relevant {h[0]:.3f}')
print(f'   ({time.perf_counter() - t5:.0f} s)')

# teacher scores for the one-label regime: every development query with its relevant abstracts and its top 40 dense
# (a static pool of 30 drawn from the frozen run's top results never reaches past rank 31 plus the labelled abstract)
need_pairs = sorted({(q, d) for q in dev for d in set(REL[q]) | set(DENSE_RANK[q][:40])},
                    key=lambda p: (int(p[0]), int(p[1])))
tall = teacher_scores([list(p) for p in need_pairs])
teacher_all = dict(zip(need_pairs, tall))
for (q_, d_), v_ in teacher_all.items():
    TEACH[DEVROW[q_], dpos[d_]] = v_
print(f'   teacher scores for {len(need_pairs):,} development pairs (relevant abstracts and the top 40 of the frozen dense run)')


def low_teacher(q, d):
    return teacher_all.get((q, d), -99.0) < 0.0          # logistic(score) < 0.5


for name, kw in (('static + denoised', dict(kind='static', denoise=low_teacher)),):
    res = []
    for seed in SEEDS:
        labels = {q: [str(np.random.default_rng([55, seed]).choice(REL[q]))] for q in dev}
        res.append(train(kw['kind'], labels, seed, denoise=kw['denoise']))
    toy[('one', name)] = res
    a, b, h = median_iqr([r[0] for r in res]), median_iqr([r[1] for r in res]), median_iqr([r[2] for r in res])
    print(f'     labels one  negatives {name:18s} nDCG@10 {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]  recall@100 {b[0]:.3f} '
          f'[{b[1]:.3f}, {b[2]:.3f}]  negatives that were relevant {h[0]:.3f}')
res = []
for seed in SEEDS:
    labels = {q: [str(np.random.default_rng([55, seed]).choice(REL[q]))] for q in dev}
    res.append(train('static', labels, seed, loss='margin-mse'))
toy[('one', 'static, margin-MSE')] = res
a, b, h = median_iqr([r[0] for r in res]), median_iqr([r[1] for r in res]), median_iqr([r[2] for r in res])
print(f'     labels one  negatives static, margin-MSE  nDCG@10 {a[0]:.3f} [{a[1]:.3f}, {a[2]:.3f}]  recall@100 {b[0]:.3f} '
      f'[{b[1]:.3f}, {b[2]:.3f}]  negatives that were relevant {h[0]:.3f}')
OUT['toy'] = {f'{k[0]}|{k[1]}': {'ndcg': median_iqr([r[0] for r in v]), 'recall': median_iqr([r[1] for r in v]),
                                 'hidden': median_iqr([r[2] for r in v])} for k, v in toy.items()}
OUT['toy_base'] = {'ndcg': base_nd, 'recall': base_rc}

# ======================================================================================================
print('\n6. Margin-MSE in exact arithmetic')
# three triples: (student s+, student s-, teacher s+, teacher s-)
TRI = [(Fr(8), Fr(5), Fr(9), Fr(-3)), (Fr(7), Fr(6), Fr(6), Fr(5)), (Fr(4), Fr(6), Fr(2), Fr(7))]
loss = Fr(0)
for i, (sp, sn, tp, tn) in enumerate(TRI, 1):
    dS_, dT_ = sp - sn, tp - tn
    e = dS_ - dT_
    loss += e * e
    print(f'   triple {i}: Delta_S = {dS_}, Delta_T = {dT_}, error {e}, squared {e * e}; dL/ds+ = {Fr(2, 3) * e}, dL/ds- = {-Fr(2, 3) * e}')
loss /= 3
print(f'   loss = {loss} = {float(loss):.4f}')
assert loss == 30
# gradient check by finite differences on the first triple
def L3(vals):
    return sum(((sp - sn) - (tp - tn)) ** 2 for sp, sn, tp, tn in vals) / 3
h = Fr(1, 10 ** 6)
bumped = [(TRI[0][0] + h, *TRI[0][1:])] + TRI[1:]
assert abs((L3(bumped) - L3(TRI)) / h - Fr(2, 3) * (-9)) < Fr(1, 10 ** 5)
# pointwise MSE on the same triples for contrast
pw = sum((sp - tp) ** 2 + (sn - tn) ** 2 for sp, sn, tp, tn in TRI) / 3
print(f'   pointwise MSE on the same scores: {pw} = {float(pw):.4f}')
# adding a constant to every student score: margin-MSE unchanged, pointwise changed
shift = [(sp + 100, sn + 100, tp, tn) for sp, sn, tp, tn in TRI]
assert L3(shift) == L3(TRI)
pw_shift = sum((sp - tp) ** 2 + (sn - tn) ** 2 for sp, sn, tp, tn in shift) / 3
print(f'   after adding 100 to every student score: margin-MSE {L3(shift)}, pointwise MSE {pw_shift}')

assert pw == 24 and pw_shift == Fr(62072, 3)
print(f'   pointwise after the shift: sum of squares {pw_shift * 3} over 3 = {float(pw_shift):.2f}')
# Problem 1: two small softmax cases
for name, negs in (('a', (0.20, 0.10)), ('b', (0.58, 0.55))):
    l, p = softmax_loss(0.60, negs)
    print(f'   Problem 1({name}): pi+ = {p[0]:.6f}, loss = {l:.6f}, gradients: positive {-(1 - p[0]) / TAU:.5f}, '
          f'negatives {p[1] / TAU:.5f} and {p[2] / TAU:.5f}')
    OUT[f'p1{name}'] = {'loss': l, 'pi': float(p[0]), 'gpos': -(1 - float(p[0])) / TAU}
print(f"   Problem 1: loss ratio {OUT['p1b']['loss'] / OUT['p1a']['loss']:.0f}, pull ratio {OUT['p1b']['gpos'] / OUT['p1a']['gpos']:.0f}")
# two-candidate distillation: gradient (1/T)(sigma(Delta_S/T) - sigma(Delta_T/T)) against (Delta_S - Delta_T)/(4 T^2)
sg = lambda x: 1 / (1 + math.exp(-x))
print('   two-candidate distillation at temperature T, Delta_S = 3, Delta_T = 12:')
for T in (1, 4, 16, 64, 256):
    exact = (sg(3 / T) - sg(12 / T)) / T
    lim = (3 - 12) / (4 * T * T)
    print(f'     T = {T:3d}: gradient {exact:.6f}; (Delta_S - Delta_T)/(4 T^2) = {lim:.6f}; ratio {exact / lim:.4f}')
OUT['distill_limit'] = {str(T): (sg(3 / T) - sg(12 / T)) / T / ((3 - 12) / (4 * T * T)) for T in (1, 4, 16, 64, 256)}

# ---- the numbers as the page shows them ------------------------------------------------------------------
from siteruns import half_up  # noqa: E402


def cell(t, places=3):
    return f'{half_up(t[0], places)} [{half_up(t[1], places)}, {half_up(t[2], places)}]'


def page(got, shown):
    """A formatted cell must equal the string the page shows (reported, not enforced, when drafting)."""
    if got != shown:
        assert os.environ.get('DENSE_DRAFT'), (got, shown)
        print(f'      [draft] computed {got}, script says {shown}')
    chk.text(shown)


q185 = OUT['q185']
chk(q185['s_pos'], '0.602'); chk(q185['l_rand'], '0.064'); chk(q185['l_mined'], '4.268')
chk(float(p_rand[0]), '0.938'); chk(1 - float(p_rand[0]), '0.062'); chk(float(p_mined[0]), '0.014'); chk(1 - float(p_mined[0]), '0.986')
chk((1 - float(p_rand[0])) / TAU, '1.24'); chk((1 - float(p_mined[0])) / TAU, '19.72')
chk((1 - float(p_mined[0])) / (1 - float(p_rand[0])), '16')
page(', '.join(half_up(v) for _, v in q185['rand']), '0.226, 0.135, 0.108, 0.200, 0.464, 0.257, 0.160')
page(', '.join(half_up(v) for _, v in q185['mined']), '0.773, 0.760, 0.671, 0.664, 0.662, 0.657, 0.648')
page(', '.join(d for d, _ in q185['rand']), '41, 307, 395, 504, 747, 1243, 1260')
page(', '.join(d for d, _ in q185['mined']), '658, 864, 878, 390, 627, 948, 391')
chk(h185, '9'); chk(M185, '1,391'); chk(p185, '0.0445'); chk(1 / p185, '22'); chk(pmarco, '0.00288'); chk(1 / pmarco, '347')
for k, (lshown, gshown) in {'random': ('0.326 [0.122, 1.094]', '24.98 [10.78, 49.93]'),
                            'bm25': ('3.844 [2.804, 4.854]', '85.70 [79.43, 90.31]'),
                            'dense': ('4.579 [3.419, 5.818]', '84.39 [79.78, 88.61]')}.items():
    page(cell(OUT['grad'][k]['loss']), lshown)
    page(cell(OUT['grad'][k]['grad'], 2), gshown)
chk(OUT['grad_ratio'][0], '3.6'); chk(OUT['grad_ratio'][1], '1.8'); chk(OUT['grad_ratio'][2], '7.8')
chk(len(multi), '219'); chk(fmean(len(REL[q]) for q in qids), '7.16'); chk(OUT['false_negatives_random'], '0.0045')
for (src, k), (a_, b_) in {('dense', 1): ('0.311 [0.301, 0.320]', '0.311 [0.301, 0.320]'),
                           ('dense', 5): ('0.280 [0.279, 0.282]', '0.744 [0.727, 0.749]'),
                           ('dense', 10): ('0.214 [0.213, 0.215]', '0.836 [0.831, 0.845]'),
                           ('dense', 50): ('0.078 [0.078, 0.079]', '0.963 [0.959, 0.968]'),
                           ('bm25', 1): ('0.281 [0.269, 0.291]', '0.281 [0.269, 0.291]'),
                           ('bm25', 10): ('0.205 [0.203, 0.205]', '0.826 [0.817, 0.836]'),
                           ('bm25', 50): ('0.072 [0.072, 0.073]', '0.945 [0.941, 0.953]')}.items():
    page(cell(median_iqr(fn[(src, k)])), a_)
    page(cell(median_iqr(fn_any[(src, k)])), b_)
chk(len(pairs), '2,409'); chk(int((kinds == 'true').sum()), '1,724'); chk(int((kinds == 'false').sum()), '466')
chk(int((kinds != 'pos').sum()), '2,190')
page(half_up(float(ts.min()), 2).replace('-', '−'), '−11.41'); chk(float(ts.max()), '9.59')   # the page writes a true minus sign
chk(min(SIM[qpos[q], dpos[d]] for q, d in pairs), '0.078'); chk(max(SIM[qpos[q], dpos[d]] for q, d in pairs), '0.940')
for k, shown, neg in (('true', '−0.24 [−3.76, 3.28]', '0.524'), ('false', '−1.82 [−5.74, 1.19]', '0.655')):
    v = np.array(dT[k])
    page(cell((float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))), 2).replace('-', '−'), shown)
    chk(float((v <= 0).mean()), neg)
chk(auc_t, '0.687'); chk(auc_s, '0.615')
a_t, a_s = OUT['teacher_auc30']['teacher'], OUT['teacher_auc30']['student']
chk(a_t[0], '0.690'); chk(a_t[1], '0.688'); chk(a_t[2], '0.693'); chk(min(auc30['teacher']), '0.684'); chk(max(auc30['teacher']), '0.701')
chk(a_s[0], '0.619'); chk(a_s[1], '0.617'); chk(a_s[2], '0.622')
for k, (med, q1, q3, low) in {'random': ('18.2', '1.6', '69.2', '0.400'), 'bm25': ('85.8', '73.2', '98.1', '0.008'),
                              'dense': ('84.9', '73.0', '95.0', '0.000')}.items():
    d_ = OUT['grad_draws'][k]
    chk(d_[0], med); chk(d_[1], q1); chk(d_[2], q3); chk(float(np.mean(np.array(draws[k]) < 10)), low)
rd_ = OUT['random_draws']
chk(rd_['rho_margin'], '0.991'); chk(rd_['rho_loss'], '0.993'); chk(rd_['n_above'], '35')
chk(rd_['med_above'], '93.7'); chk(rd_['med_below'], '4.0'); chk(120 - rd_['n_above'], '85')
page(half_up(float(np.median(ts[kinds == 'pos'])), 2).replace('-', '−'), '−0.76'); chk(float(np.median(ts[kinds == 'false'])), '2.04')
page(half_up(float(np.median(ts[kinds == 'true'])), 2).replace('-', '−'), '−1.09')
kept5, kept1 = sig < 0.5, sig < 0.1
chk(int((kept5 & (kinds == 'true')).sum()), '1,017'); chk(int((kept5 & (kinds == 'false')).sum()), '147')
nt_, nf_ = int((kinds == 'true').sum()), int((kinds == 'false').sum())
chk(nf_ / (nt_ + nf_), '0.213')
chk(int((kept5 & (kinds == 'false')).sum()) / int((kept5 & (kinds != 'pos')).sum()), '0.126')
chk(int((kept1 & (kinds == 'false')).sum()) / int((kept1 & (kinds != 'pos')).sum()), '0.101')
chk(100 * (1 - int((kept1 & (kinds == 'true')).sum()) / nt_), '58')
chk(base_nd, '0.362'); chk(base_rc, '0.763')
TOY_PAGE = {   # (labels, negatives) -> (nDCG@10 cell, recall@100 cell, share of the negatives used that were relevant)
    ('full', 'random'): ('0.360 [0.358, 0.361]', '0.794 [0.793, 0.795]', '0.000'),
    ('full', 'bm25'): ('0.346 [0.346, 0.347]', '0.768 [0.767, 0.769]', '0.000'),
    ('full', 'static'): ('0.356 [0.354, 0.357]', '0.767 [0.766, 0.768]', '0.000'),
    ('full', 'refresh'): ('0.359 [0.358, 0.359]', '0.776 [0.773, 0.777]', '0.000'),
    ('one', 'random'): ('0.357 [0.352, 0.360]', '0.781 [0.776, 0.788]', '0.004'),
    ('one', 'bm25'): ('0.345 [0.336, 0.350]', '0.751 [0.744, 0.759]', '0.099'),
    ('one', 'static'): ('0.348 [0.343, 0.356]', '0.757 [0.749, 0.766]', '0.108'),
    ('one', 'refresh'): ('0.351 [0.345, 0.359]', '0.762 [0.758, 0.771]', '0.111'),
    ('one', 'static + denoised'): ('0.351 [0.348, 0.353]', '0.770 [0.762, 0.775]', '0.059'),
    ('one', 'static, margin-MSE'): ('0.359 [0.357, 0.362]', '0.793 [0.787, 0.798]', '0.108')}
for key, (a_, b_, c_) in TOY_PAGE.items():
    v = toy[key]
    page(cell(median_iqr([r[0] for r in v])), a_)
    page(cell(median_iqr([r[1] for r in v])), b_)
    page(half_up(float(np.median([r[2] for r in v]))), c_)
chk(float(loss), '30'); chk(float(pw), '24'); chk(float(pw_shift), '20,690.7')
for T, shown in ((1, '0.0211'), (16, '0.9418'), (256, '0.9998')):
    chk(OUT['distill_limit'][str(T)], shown)
chk(OUT['p1a']['loss'], '0.000381'); chk(OUT['p1b']['loss'], '0.7121'); chk(-OUT['p1a']['gpos'], '0.00761'); chk(-OUT['p1b']['gpos'], '10.19')
chk(OUT['p1b']['loss'] / OUT['p1a']['loss'], '1,870'); chk(OUT['p1b']['gpos'] / OUT['p1a']['gpos'], '1,338')
chk(p4, '0.00155'); chk(math.log(0.5) / math.log(1 - 5e-5), '13,863')

# ---- fix-round asserts (appended; they print nothing, so earlier output is unchanged) ------------------------------
# toy run: median recall@100 lost when labels are thinned to one per query, from unrounded medians
for k_, shown in (('static', '0.010'), ('refresh', '0.014'), ('bm25', '0.016')):
    chk(OUT['toy'][f'full|{k_}']['recall'][0] - OUT['toy'][f'one|{k_}']['recall'][0], shown)
# figure caption: abstract 747, one of the random negatives of query 185, is at rank 38 of the dense run
assert '747' in rand_negs
chk(q185['rand_ranks'][list(rand_negs).index('747')], '38')
# query 185 has nine relevant abstracts (a different 9 from the nine informative negatives)
assert len(REL['185']) == 9
chk.text('one of the nine abstracts judged relevant')
# mining from the encoder's top ten raises the false-negative rate by a factor of nearly fifty over a random abstract
fifty = OUT['false_negatives']['dense|10'][0] / OUT['false_negatives_random']
assert 45 < fifty < 50, fifty
chk.text('a factor of nearly fifty')
# Problem 1 intermediates
e8, e10 = math.exp(-8), math.exp(-10)
sa = 1 + e8 + e10
chk(e8, '0.000335'); chk(e10, '0.0000454'); chk(sa, '1.000381'); chk(1 / sa, '0.999619')
chk(e8 / sa / TAU, '0.00671'); chk(e10 / sa / TAU, '0.00091')
e04, e1 = math.exp(-0.4), math.exp(-1)
sb = 1 + e04 + e1
chk(e04, '0.6703'); chk(e1, '0.3679'); chk(sb, '2.0382'); chk(1 / sb, '0.4906'); chk(1 - 1 / sb, '0.5094')
chk(e04 / sb, '0.3289'); chk(e04 / sb / TAU, '6.58'); chk(e1 / sb, '0.1805'); chk(e1 / sb / TAU, '3.61')
assert abs(1 / sa - OUT['p1a']['pi']) < 1e-12 and abs(1 / sb - OUT['p1b']['pi']) < 1e-12
# Problem 2: the pointwise sums before division by 3
assert pw * 3 == 72 and pw_shift * 3 == 62072
chk(float(pw * 3), '72'); chk.text('62{,}072')
# Problem 4: (1 - 50/10^6)^31
chk((1 - 5e-5) ** 31, '0.99845')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'hard-negatives.json').write_text(json.dumps(OUT, indent=1, sort_keys=True, default=str) + '\n', encoding='utf-8')
print(f'\nwrote data/hard-negatives.json; {time.perf_counter() - T0:.0f} s')
# ---- cross-page checks: numbers computed here that pages of Neural Ranking and Hybrid Retrieval print ---------
# (one new output line before the summary; the page writes a true minus sign)
def _cross(slug, strings):
    text = (siteruns.LIBRARY / f'{slug}.md').read_text(encoding='utf-8')
    missing = [s for s in strings if s not in text]
    assert not missing, f'not on the page {slug}.md: {missing}'
    return len(strings)


_n = _cross('cross-encoder-reranking',
             [f"a median score of {half_up(float(np.median(ts[kinds == 'pos'])), 2).replace('-', '−')}, below zero"])
print(f'cross-page checks passed: {_n}')
chk.done(SLUG)
