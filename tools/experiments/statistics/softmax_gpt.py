"""The output layer of a small character GPT, studied as a softmax (multinomial logistic) regression,
for the library article `multinomial-and-softmax-regression`.

Repository environment only (Python 3.11 with CPU PyTorch; tested with torch 2.15.0+cpu, NumPy 2.4,
SciPy 1.17). Uses 4 CPU threads.

    python softmax_gpt.py SEED [SEED ...]     # train and analyse the given seeds (median 3 min per seed, up to 14 min under load)
    python softmax_gpt.py collect             # gather the per-seed files into data/multinomial-and-softmax-regression-gpt.json

For each seed s the script
 1. trains a small character-level GPT on the first 90% of Tiny Shakespeare (the architecture of the
    library walkthrough `language-models-from-scratch`, at reduced size so that it trains on a CPU:
    C = 64 dimensions, 4 heads, 3 pre-norm blocks, context 32, final LayerNorm, LM head with bias;
    Adam, learning rate 1e-3, batch 32, 2,500 steps, no dropout), with torch.manual_seed(s);
 2. computes the final features h (the output of the final LayerNorm, the input of the LM head) at a fixed
    set of 16,384 training positions (512 windows of 32) (seed 0 for every model, so all models see the same positions) and at
    every position of non-overlapping 32-character windows of the validation split;
 3. treats the LM head as a softmax regression on [h, 1] and checks: the gradient of the mean cross-entropy
    computed by autograd equals X^T (P - Y) / N; the score equations at the trained head (fitted minus
    observed character counts); the unidentified direction (the mean of the 65 rows of the head);
    the convex refit of the head alone on the fixed features with L2 penalties lam = 1e-3 and 1e-5 on the mean
    loss (Newton's method with the exact Hessian and step halving, full parametrization, started from the
    trained head), its training and validation losses and the column sums; the Hessian's eigenvalues in the
    full and the reference parametrization at the trained head, against Bohning's bound; the null vector
    of the design that the final LayerNorm creates.
Per-seed results are written to <system temp>/softmax-gpt/seed-<s>.json; model weights are cached there
and never committed. Only the small JSON summary is committed.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '4')
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CACHE = Path(tempfile.gettempdir()) / 'softmax-gpt'
OUT = HERE / 'data' / 'multinomial-and-softmax-regression-gpt.json'

CFG = dict(C=64, heads=4, layers=3, block=32, batch=32, steps=2500, lr=1e-3,
           n_feat=16_384, feat_seed=0)
LAMS = (1e-3, 1e-5)


def data():
    from infotheory import shakespeare
    text = shakespeare()
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    ids = np.array([stoi[c] for c in text], dtype=np.int64)
    n = int(0.9 * len(ids))
    return chars, ids[:n], ids[n:]


def build(V):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    C, H, L, T = CFG['C'], CFG['heads'], CFG['layers'], CFG['block']

    class Attn(nn.Module):
        def __init__(self):
            super().__init__()
            self.qkv = nn.Linear(C, 3 * C, bias=False)
            self.proj = nn.Linear(C, C)
            self.register_buffer('mask', torch.tril(torch.ones(T, T)))

        def forward(self, x):
            B, t, _ = x.shape
            q, k, v = self.qkv(x).split(C, dim=2)
            q = q.view(B, t, H, C // H).transpose(1, 2)
            k = k.view(B, t, H, C // H).transpose(1, 2)
            v = v.view(B, t, H, C // H).transpose(1, 2)
            w = (q @ k.transpose(-2, -1)) * (C // H) ** -0.5
            w = w.masked_fill(self.mask[:t, :t] == 0, float('-inf'))
            w = F.softmax(w, dim=-1)
            y = (w @ v).transpose(1, 2).contiguous().view(B, t, C)
            return self.proj(y)

    class Block(nn.Module):
        def __init__(self):
            super().__init__()
            self.ln1, self.ln2 = nn.LayerNorm(C), nn.LayerNorm(C)
            self.attn = Attn()
            self.ff = nn.Sequential(nn.Linear(C, 4 * C), nn.ReLU(), nn.Linear(4 * C, C))

        def forward(self, x):
            x = x + self.attn(self.ln1(x))
            return x + self.ff(self.ln2(x))

    class GPT(nn.Module):
        def __init__(self):
            super().__init__()
            self.tok = nn.Embedding(V, C)
            self.pos = nn.Embedding(T, C)
            self.blocks = nn.Sequential(*[Block() for _ in range(L)])
            self.ln_f = nn.LayerNorm(C)
            self.head = nn.Linear(C, V)

        def features(self, idx):
            t = idx.shape[1]
            x = self.tok(idx) + self.pos(torch.arange(t))
            return self.ln_f(self.blocks(x))

        def forward(self, idx):
            return self.head(self.features(idx))

    return GPT()


def windows(ids, starts, T):
    return np.stack([ids[s:s + T + 1] for s in starts])


def train(seed, train_ids, V):
    import torch
    import torch.nn.functional as F
    torch.manual_seed(seed)
    model = build(V)
    opt = torch.optim.Adam(model.parameters(), lr=CFG['lr'])
    rng = np.random.default_rng(seed)
    T, B = CFG['block'], CFG['batch']
    for step in range(CFG['steps']):
        starts = rng.integers(0, len(train_ids) - T - 1, size=B)
        w = torch.from_numpy(windows(train_ids, starts, T))
        logits = model(w[:, :-1])
        loss = F.cross_entropy(logits.reshape(-1, V), w[:, 1:].reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    return model


def feats(model, ids, starts):
    import torch
    T = CFG['block']
    H, Y = [], []
    with torch.no_grad():
        for i in range(0, len(starts), 512):
            w = torch.from_numpy(windows(ids, starts[i:i + 512], T))
            H.append(model.features(w[:, :-1]).reshape(-1, CFG['C']).double().numpy())
            Y.append(w[:, 1:].reshape(-1).numpy())
    return np.concatenate(H), np.concatenate(Y)


def softmax_rows(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(axis=1, keepdims=True)


def mean_ce(X, y, B):
    """mean cross-entropy (nats) of logits X @ B (B is p x K) at labels y; exact log-sum-exp."""
    Z = X @ B
    m = Z.max(axis=1, keepdims=True)
    lse = (m[:, 0] + np.log(np.exp(Z - m).sum(axis=1)))
    return float(np.mean(lse - Z[np.arange(len(y)), y]))


def refit(X, y, K, B0, lam):
    """The unique minimizer of the mean cross-entropy plus (lam/2) * (sum of squares of all K columns), in the
    full parametrization (Theorem 4: strictly convex for lam > 0). Newton's method with the exact Hessian and
    step halving, from B0, until the gradient or the step is negligible."""
    N, p = X.shape
    Y = np.zeros((N, K))
    Y[np.arange(N), y] = 1.0

    def f(Bm):
        Z = X @ Bm
        m = Z.max(axis=1, keepdims=True)
        E = np.exp(Z - m)
        S = E.sum(axis=1, keepdims=True)
        P = E / S
        ce = float(np.mean(m[:, 0] + np.log(S[:, 0]) - Z[np.arange(N), y]))
        G = X.T @ (P - Y) / N + lam * Bm
        return ce + lam / 2 * float(np.sum(Bm ** 2)), ce, G, P

    Bm = B0.copy()
    val, ce, G, P = f(Bm)
    trace = []                                           # (objective, cross-entropy, largest |gradient|, halvings)
    for it in range(30):
        Hm = hessian(X, P) / N + lam * np.eye(K * p)     # class-major order: column k of Bm is block k
        step = np.linalg.solve(Hm, G.T.ravel()).reshape(K, p).T
        t, halv = 1.0, 0
        while True:
            v2, c2, G2, P2 = f(Bm - t * step)
            if v2 <= val + 1e-15 or halv > 40:
                break
            t, halv = t / 2, halv + 1
        Bm, val, ce, G, P = Bm - t * step, v2, c2, G2, P2
        trace.append([val, ce, float(np.max(np.abs(G))), halv])
        if np.max(np.abs(G)) < 1e-12 or float(np.max(np.abs(t * step))) < 1e-12:
            break
    return Bm, ce, float(np.max(np.abs(G))), trace


def hessian(X, P):
    """sum_i (diag(p_i) - p_i p_i^T) (x) x_i x_i^T for probability columns P (N x J), ordered class-major
    (block (k, l) is p x p). Chunked so that memory stays small."""
    N, p = X.shape
    J = P.shape[1]
    Hm = np.zeros((J * p, J * p))
    for k in range(J):
        Hm[k * p:(k + 1) * p, k * p:(k + 1) * p] = (X * P[:, [k]]).T @ X
    for i in range(0, N, 2000):
        Xc, Pc = X[i:i + 2000], P[i:i + 2000]
        M = (Pc[:, :, None] * Xc[:, None, :]).reshape(len(Xc), J * p)
        Hm -= M.T @ M
    return Hm


def run(seed):
    import torch
    torch.set_num_threads(4)
    CACHE.mkdir(exist_ok=True)
    chars, tr, va = data()
    V = len(chars)
    t0 = time.time()
    wpath = CACHE / f'model-{seed}.pt'
    if wpath.exists():
        model = build(V)
        model.load_state_dict(torch.load(wpath))
    else:
        model = train(seed, tr, V)
        torch.save(model.state_dict(), wpath)
    model.eval()
    t_train = time.time() - t0
    print('trained', round(t_train, 1), flush=True)
    T = CFG['block']
    frng = np.random.default_rng(CFG['feat_seed'])
    starts = frng.integers(0, len(tr) - T - 1, size=CFG['n_feat'] // T)
    Htr, ytr = feats(model, tr, starts)
    vstarts = np.arange(0, len(va) - T - 1, T)
    Hva, yva = feats(model, va, vstarts)
    W = model.head.weight.detach().double().numpy()      # V x C
    b = model.head.bias.detach().double().numpy()        # V
    Xtr = np.hstack([Htr, np.ones((len(Htr), 1))])
    Xva = np.hstack([Hva, np.ones((len(Hva), 1))])
    B = np.vstack([W.T, b[None, :]])                      # (C+1) x V
    N, p = Xtr.shape
    out = dict(seed=seed, train_seconds=round(t_train, 1), n_train=N, n_val=len(yva))

    # 1. the gradient identity, against autograd, on the first 4,096 positions (float64)
    Xt = torch.from_numpy(Xtr[:4096])
    Bt = torch.from_numpy(B.copy()).requires_grad_(True)
    loss = torch.nn.functional.cross_entropy(Xt @ Bt, torch.from_numpy(ytr[:4096]))
    loss.backward()
    P4 = softmax_rows(Xtr[:4096] @ B)
    Y4 = np.zeros_like(P4)
    Y4[np.arange(4096), ytr[:4096]] = 1
    G4 = Xtr[:4096].T @ (P4 - Y4) / 4096
    out['grad_maxabs_diff'] = float(np.max(np.abs(Bt.grad.numpy() - G4)))
    out['grad_maxabs'] = float(np.max(np.abs(G4)))
    # the column sums of the gradient over classes vanish (the unidentified direction)
    out['grad_classsum_maxabs'] = float(np.max(np.abs(G4.sum(axis=1))))

    # 2. trained head: losses and the score equations
    out['trained_train_ce'] = mean_ce(Xtr, ytr, B)
    out['trained_val_ce'] = mean_ce(Xva, yva, B)
    P = softmax_rows(Xtr @ B)
    Y = np.zeros_like(P)
    Y[np.arange(N), ytr] = 1
    G = Xtr.T @ (P - Y) / N
    out['trained_grad_maxabs'] = float(np.max(np.abs(G)))
    fitted, observed = P.sum(axis=0), Y.sum(axis=0)
    out['trained_count_maxabs_diff'] = float(np.max(np.abs(fitted - observed)))
    out['classes_present_train'] = int((observed > 0).sum())
    # 2b. the same on the whole training split (non-overlapping windows of 32): the score equations of the
    # trained head, scaled per position, and calibration in the large (fitted vs observed character counts)
    fstarts = np.arange(0, len(tr) - T - 1, T)
    Hf, yf = feats(model, tr, fstarts)
    Xf = np.hstack([Hf, np.ones((len(Hf), 1))])
    del Hf
    Pf = softmax_rows(Xf @ B)
    Yf_counts = np.bincount(yf, minlength=V).astype(float)
    Gf = Xf.T @ Pf
    np.subtract.at(Gf.T, yf, Xf)                           # Gf = X^T (P - Y), without forming Y
    out['full_n'] = int(len(yf))
    out['full_train_ce'] = mean_ce(Xf, yf, B)
    out['full_grad_maxabs'] = float(np.max(np.abs(Gf))) / len(yf)
    fitted = Pf.sum(axis=0)
    out['full_count_maxabs_diff'] = float(np.max(np.abs(fitted - Yf_counts)))
    out['full_count_maxrel_diff'] = float(np.max(np.abs(fitted - Yf_counts) / np.maximum(Yf_counts, 1)))
    j = int(np.argmax(np.abs(fitted - Yf_counts)))
    out['full_count_worst'] = [int(j), float(fitted[j]), float(Yf_counts[j])]
    del Xf, Pf
    # 3. the unidentified direction: mean row of the head
    rowmean = B.mean(axis=1)                               # length C+1: mean over the 65 classes
    out['rowmean_norm'] = float(np.linalg.norm(rowmean))
    out['row_norm_median'] = float(np.median(np.linalg.norm(B, axis=0)))
    Bc = B - rowmean[:, None]
    out['centered_val_ce_diff'] = abs(mean_ce(Xva, yva, Bc) - out['trained_val_ce'])

    # 4. the convex refit of the head alone, with two small L2 penalties (the unpenalized estimate need not
    # exist: classes seen a handful of times can be separated from the rest, Theorem 8)
    counts = np.bincount(ytr, minlength=V)
    out['classes_absent'] = int((counts == 0).sum())
    out['classes_le5'] = int(((counts > 0) & (counts <= 5)).sum())
    t1 = time.time()
    Bstart = B
    for lam in LAMS:
        Bl, ce, gmax, trace = refit(Xtr, ytr, V, Bstart, lam)
        Bstart = Bl
        key = f'lam{lam:g}'
        colsum = Bl.sum(axis=1)
        absmax_class = int(np.argmax(np.max(np.abs(Bl), axis=0)))
        out[key] = dict(train_ce=ce, val_ce=mean_ce(Xva, yva, Bl), grad_maxabs=gmax, iters=len(trace),
                        trace=trace, colsum_norm=float(np.linalg.norm(colsum)),
                        coef_maxabs=float(np.max(np.abs(Bl))), coef_maxabs_class_count=int(counts[absmax_class]),
                        norm=float(np.linalg.norm(Bl)),
                        val_prob_maxabs_diff=float(np.max(np.abs(softmax_rows(Xva @ Bl) - softmax_rows(Xva @ B)))))
    out['trained_norm'] = float(np.linalg.norm(B))
    out['refit_seconds'] = round(time.time() - t1, 1)

    # 5. the final LayerNorm makes the design rank-deficient: with gain g and bias b, every feature vector
    # satisfies sum_j (h_j - b_j) / g_j = 0, so X a = 0 for a = (1/g, -sum_j b_j / g_j).
    g = model.ln_f.weight.detach().double().numpy()
    bb = model.ln_f.bias.detach().double().numpy()
    a = np.concatenate([1 / g, [-np.sum(bb / g)]])
    out['ln_null_rel'] = float(np.max(np.abs(Xtr @ a)) / (np.max(np.linalg.norm(Xtr, axis=1)) * np.linalg.norm(a)))
    sv = np.linalg.svd(Xtr / np.sqrt(N), compute_uv=False)
    out['x_singular_smallest'] = [float(v) for v in sv[-3:]]
    out['x_singular_largest'] = float(sv[0])
    t = np.random.default_rng(seed).normal(size=V)
    out['ln_shift_val_ce_diff'] = abs(mean_ce(Xva, yva, B + np.outer(a, t)) - out['trained_val_ce'])
    # curvature of the unpenalized log-likelihood at the trained head, on the same positions. The
    # reference-class Hessian is the principal submatrix without the last class.
    Ph = softmax_rows(Xtr @ B)
    Hfull = hessian(Xtr, Ph) / N                          # all K classes: (K p) x (K p)
    ev = np.linalg.eigvalsh(Hfull)
    out['hess_full_dim'] = int(Hfull.shape[0])
    out['hess_full_smallest'] = [float(v) for v in ev[:140]]
    out['hess_full_largest'] = float(ev[-1])
    m = (V - 1) * p
    evr = np.linalg.eigvalsh(Hfull[:m, :m])
    out['hess_ref_dim'] = m
    out['hess_ref_smallest'] = [float(v) for v in evr[:70]]
    out['hess_ref_largest'] = float(evr[-1])
    xtx = np.linalg.eigvalsh(Xtr.T @ Xtr / N)
    out['bohning_bound'] = float(0.5 * xtx[-1])           # 1/2 lambda_max(I - 11'/K) lambda_max(X'X/n), lambda_max(I - 11'/K) = 1
    out['seconds'] = round(time.time() - t0, 1)
    (CACHE / f'seed-{seed}.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('seed', 'trained_train_ce', 'trained_val_ce', 'rowmean_norm',
                                          'refit_seconds', 'seconds')}), flush=True)
    for lam in LAMS:
        d = out[f'lam{lam:g}']
        print(lam, {k: d[k] for k in d if k != 'trace'}, flush=True)


def collect():
    rows = []
    for s in range(1, 31):
        f = CACHE / f'seed-{s}.json'
        if not f.exists():
            raise SystemExit(f'missing {f}')
        rows.append(json.loads(f.read_text()))
    import torch
    # the head at initialization (train() calls torch.manual_seed(s) and then build(V), so this is the same
    # draw): the norm of the mean of its 65 class vectors before training
    for r in rows:
        torch.manual_seed(r['seed'])
        m = build(65)
        B0 = np.vstack([m.head.weight.detach().double().numpy().T, m.head.bias.detach().double().numpy()[None, :]])
        r['init_rowmean_norm'] = float(np.linalg.norm(B0.mean(axis=1)))
        r['init_row_norm_median'] = float(np.median(np.linalg.norm(B0, axis=0)))
    OUT.write_text(json.dumps(dict(config=CFG, torch=torch.__version__, seeds=rows), indent=1))
    print('wrote', OUT)


if __name__ == '__main__':
    if sys.argv[1] == 'collect':
        collect()
    else:
        for s in sys.argv[1:]:
            run(int(s))
