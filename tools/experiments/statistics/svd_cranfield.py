"""Cranfield term-document matrix for the library article svd-in-statistics; writes data/svd-in-statistics-cranfield.json.

The matrix is the one of tools/experiments/topics/cranfield_lsi.py (the wiki article latent-semantic-indexing):
the 1,400 Cranfield abstracts analyzed by tools/experiments/cranfield/cranexp.py (title and text, lowercased,
split on non-alphanumerics, 31 stop words removed, Porter-stemmed), weighted ltc ((1 + log10 tf) * log10(N/df))
and each document column scaled to unit length. vec() below is cranfield_lsi.vec, copied because importing that
script runs its whole retrieval experiment.

What is computed (and asserted):
 1. The SVD, the rank, the singular values at the kept ranks, and the squared Frobenius norm (= 1,400, since every
    column has unit length).
 2. For k = 10, 50, 100, 200, 300, 500: ||D - D_k||_F^2 computed entry by entry against the sum of the discarded
    squared singular values (asserted equal to a relative 1e-10), and ||D - D_k||_2 against sigma_{k+1}.
 3. Centering: the mean document, the share of ||D||_F^2 it accounts for, the angle between the first left singular
    vector of D and the mean, and the singular values of the centered matrix (the principal components of the
    documents), with the identity ||D||_F^2 = ||D - 1 m^T||_F^2 + N ||m||^2.
 4. Weyl's inequality |sigma_i(D + E) - sigma_i(D)| <= ||E||_2 for a Gaussian E of entry sd 0.001, seeds 1-30.
 5. Randomized range finding (Halko, Martinsson and Tropp, 2011, Algorithm 4.1 with oversampling 10, no power
    iterations, and with q = 1 power iteration): the Frobenius error of the rank-100 approximation from
    Q Q^T D truncated to rank 100, against the optimum of the Eckart-Young theorem, seeds 1-30.

Needs ir_datasets and NLTK (the repository environment, or C:/Users/mdelb/AppData/Local/Temp/rag-venv), about 1 min:
    .venv/Scripts/python.exe tools/experiments/statistics/svd_cranfield.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cranfield'))
from cranexp import docs, df, N  # noqa: E402

doc_ids = sorted(docs, key=int)
vocab = sorted(df)
vi = {t: i for i, t in enumerate(vocab)}
idf = np.array([math.log10(N / df[t]) for t in vocab])


def vec(terms):
    v = np.zeros(len(vocab))
    for t in terms:
        if t in vi:
            v[vi[t]] += 1
    nz = v > 0
    v[nz] = (1 + np.log10(v[nz])) * idf[nz]
    nrm = np.linalg.norm(v)
    return v / nrm if nrm else v


D = np.array([vec(docs[d]) for d in doc_ids]).T          # terms x documents, unit columns
M, Nd = D.shape
U, s, Vt = np.linalg.svd(D, full_matrices=False)
rank = int((s > 1e-10 * s[0]).sum())
fro2 = float(np.sum(D * D))
zero_cols = int(np.sum(np.linalg.norm(D, axis=0) == 0))
print(f'D: {M} x {Nd}, rank {rank}, ||D||_F^2 = {fro2:.6f}, empty columns {zero_cols}')
assert abs(fro2 - (Nd - zero_cols)) < 1e-8
assert abs(float(np.sum(s ** 2)) - fro2) < 1e-8

out = {'terms': M, 'documents': Nd, 'rank': rank, 'fro2': fro2, 'sigma_head': [float(x) for x in s[:10]],
       'sigma': {}, 'errors': []}
for k in (10, 50, 100, 200, 300, 500):
    Dk = (U[:, :k] * s[:k]) @ Vt[:k]
    E = D - Dk
    err_entries = float(np.sum(E * E))
    tail = float(np.sum(s[k:] ** 2))
    assert abs(err_entries - tail) <= 1e-10 * tail, (k, err_entries, tail)
    spec = float(np.linalg.norm(E, 2))
    assert abs(spec - s[k]) < 1e-9
    out['errors'].append({'k': k, 'entrywise': err_entries, 'tail': tail, 'share_kept': 1 - tail / fro2,
                          'spectral': spec, 'sigma_k': float(s[k - 1]), 'sigma_k1': float(s[k]),
                          'gap': float(s[k - 1] - s[k])})
    print(f'k={k}: ||D-D_k||_F^2 {err_entries:.6f} = tail {tail:.6f}; share kept {1 - tail / fro2:.4f};'
          f' ||D-D_k||_2 {spec:.6f} = sigma_k+1 {s[k]:.6f}; gap {s[k - 1] - s[k]:.2e}')

# 3. centering
m = D.mean(axis=1)
Dc = D - m[:, None]
sc = np.linalg.svd(Dc, compute_uv=False)
lhs = fro2
rhs = float(np.sum(Dc * Dc)) + Nd * float(m @ m)
assert abs(lhs - rhs) < 1e-8
cos_u1_m = abs(float(U[:, 0] @ m) / np.linalg.norm(m))
share_mean = Nd * float(m @ m) / fro2
print(f'mean document: N||m||^2 / ||D||^2 = {share_mean:.4f}; sigma1^2 / ||D||^2 = {s[0] ** 2 / fro2:.4f};'
      f' |cos(u1, m)| = {cos_u1_m:.4f}; centered sigma_1..3 = {sc[:3]}; uncentered sigma_2..4 = {s[1:4]}')
out.update(share_mean=share_mean, share_sigma1=float(s[0] ** 2 / fro2), cos_u1_m=cos_u1_m,
           centered_sigma_head=[float(x) for x in sc[:5]], centered_fro2=float(np.sum(Dc * Dc)))
# interlacing check of the kind proved on the page: sigma_{i+1}(D) <= sigma_i(Dc) <= sigma_i(D)? (rank-one update)
inter = bool(np.all(sc[:200] <= s[:200] + 1e-12) and np.all(s[1:201] <= sc[:200] + 1e-12))
print('rank-one interlacing sigma_{i+1}(D) <= sigma_i(D_c) <= sigma_i(D) for i <= 200:', inter)
out['interlacing'] = inter
assert inter

# 4. Weyl
weyl = []
for seed in range(1, 31):
    E = np.random.default_rng(seed).normal(0, 0.001, size=D.shape)
    sp = np.linalg.svd(D + E, compute_uv=False)
    e2 = float(np.linalg.norm(E, 2))
    worst = float(np.max(np.abs(sp - s)))
    assert worst <= e2 + 1e-12
    weyl.append((worst, e2))
ratios = [w / e for w, e in weyl]
q1, med, q3 = np.percentile(ratios, [25, 50, 75])
e2s = [e for _, e in weyl]
print(f'Weyl: max |change| / ||E||_2 median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); ||E||_2 median {np.median(e2s):.4f}')
out['weyl'] = {'ratio_med': med, 'ratio_q1': q1, 'ratio_q3': q3, 'norm_med': float(np.median(e2s)),
               'norm_q1': float(np.percentile(e2s, 25)), 'norm_q3': float(np.percentile(e2s, 75))}

# 5. randomized range finder
k, over = 100, 10
opt = math.sqrt(float(np.sum(s[k:] ** 2)))
res = {0: [], 1: []}
for seed in range(1, 31):
    G = np.random.default_rng(seed).normal(size=(Nd, k + over))
    for q in (0, 1):
        Y = D @ G
        for _ in range(q):
            Y = D @ (D.T @ Y)
        Q, _ = np.linalg.qr(Y)
        Bm = Q.T @ D
        Ub, sb, Vbt = np.linalg.svd(Bm, full_matrices=False)
        Ak = (Q @ Ub[:, :k] * sb[:k]) @ Vbt[:k]
        err = float(np.linalg.norm(D - Ak, 'fro'))
        assert err >= opt - 1e-9
        res[q].append(err / opt)
out['randomized'] = {'k': k, 'oversampling': over, 'optimum': opt}
for q in (0, 1):
    q1, med, q3 = np.percentile(res[q], [25, 50, 75])
    out['randomized'][f'q{q}'] = {'med': med, 'q1': q1, 'q3': q3, 'min': min(res[q]), 'max': max(res[q])}
    print(f'randomized rank-{k}, q={q}: error / optimum median {med:.4f} (IQR {q1:.4f} to {q3:.4f}), range {min(res[q]):.4f}-{max(res[q]):.4f}')
print('optimum Frobenius error at k=100:', opt)

(HERE / 'data').mkdir(exist_ok=True)
path = HERE / 'data' / 'svd-in-statistics-cranfield.json'
path.write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
print('wrote', path)
