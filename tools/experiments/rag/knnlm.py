"""Module of nearest-neighbor-language-models.py: a small character-level GPT of the design of Karpathy's GPT
walkthrough (language-models-from-scratch: token and position embeddings, pre-LayerNorm blocks of masked multi-head
attention and a 4x ReLU feedforward layer with dropout, a final LayerNorm and a linear head), trained on
tiny-shakespeare, and a kNN-LM datastore built from its training text.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: PyTorch CPU).

    train(seed)            -> model (trained on CONFIG; cached per seed in CACHE as a state dict)
    hidden(model, ids)     -> (keys float32 (n, C), log-probs float32 (n, 65)) for every position of ids
                              that has a target, each position read with STRIDE context (see below)
    neighbors(keys, queries, k) -> (squared L2 distances, indices), exact, nearest first

Context. A position is read inside a window of BLOCK characters; windows start every BLOCK/2 characters and
each position is taken from the window in which it has the most context (at least BLOCK/2 characters,
except in the first half of the first window). Keys and evaluation are read the same way.
"""
import hashlib
import math
import tempfile
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

THREADS = 2   # two threads ran as fast as four on the loaded machine, and leave room for others
torch.set_num_threads(THREADS)

TEXT = Path(tempfile.gettempdir()) / 'tinyshakespeare-input.txt'
URL = 'https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt'
TEXT_SHA256 = '86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed'
CACHE = Path(tempfile.gettempdir()) / 'knnlm-cache'

# Much reduced from the walkthrough's final model (C = 384, 6 layers, 6 heads, block 256, batch 64), so that
# 30 seeds train on a shared CPU: 600 AdamW steps of 64 windows of 32 characters, cosine-decayed rate.
CONFIG = dict(C=64, n_layer=2, n_head=4, block=32, batch=64, steps=600, lr=3e-3, dropout=0.1,
              train_frac=1.0)
BLOCK = CONFIG['block']


def text():
    if not TEXT.exists():
        import urllib.request
        urllib.request.urlretrieve(URL, TEXT)
    raw = TEXT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == TEXT_SHA256, 'tiny-shakespeare file does not match the pinned hash'
    return raw.decode('utf-8')


_data = None


def data():
    """(chars, train ids, val ids) with the walkthrough's split: the first 90% for training."""
    global _data
    if _data is None:
        t = text()
        chars = sorted(set(t))
        stoi = {c: i for i, c in enumerate(chars)}
        ids = np.array([stoi[c] for c in t], dtype=np.int64)
        n = int(0.9 * len(ids))
        _data = (chars, ids[:n], ids[n:])
    return _data


class Block(nn.Module):
    def __init__(self, C, n_head, block, dropout):
        super().__init__()
        self.n_head = n_head
        self.ln1, self.ln2 = nn.LayerNorm(C), nn.LayerNorm(C)
        self.qkv = nn.Linear(C, 3 * C, bias=False)
        self.proj = nn.Linear(C, C)
        self.fc1, self.fc2 = nn.Linear(C, 4 * C), nn.Linear(4 * C, C)
        self.drop = nn.Dropout(dropout)
        self.register_buffer('mask', torch.tril(torch.ones(block, block, dtype=torch.bool)))

    def attn(self, x):
        Bn, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=2)
        h = self.n_head
        q, k, v = (z.view(Bn, T, h, C // h).transpose(1, 2) for z in (q, k, v))
        w = (q @ k.transpose(-2, -1)) * (C // h) ** -0.5
        w = w.masked_fill(~self.mask[:T, :T], float('-inf')).softmax(-1)
        w = self.drop(w)
        y = (w @ v).transpose(1, 2).reshape(Bn, T, C)
        return self.proj(y)

    def forward(self, x, keep=None):
        x = x + self.drop(self.attn(self.ln1(x)))
        z = self.ln2(x)                  # the feedforward layer's input after LayerNorm
        if keep is not None:
            keep.append(z)
        x = x + self.drop(self.fc2(self.drop(F.relu(self.fc1(z)))))
        return x


class GPT(nn.Module):
    def __init__(self, V, C, n_layer, n_head, block, dropout, **_):
        super().__init__()
        self.tok = nn.Embedding(V, C)
        self.pos = nn.Embedding(block, C)
        self.blocks = nn.Sequential(*[Block(C, n_head, block, dropout) for _ in range(n_layer)])
        self.ln_f = nn.LayerNorm(C)
        self.head = nn.Linear(C, V)

    def features(self, idx):
        """(h, key): h is the final LayerNorm's output, the vector the output layer reads; key is the input of
        the last block's feedforward layer after its LayerNorm, the kNN-LM key (Khandelwal et al. 2020, sec. 3
        and Table 5, where this choice gave the lowest perplexity)."""
        T = idx.shape[1]
        x = self.tok(idx) + self.pos(torch.arange(T))
        for i, b in enumerate(self.blocks):
            keep = [] if i == len(self.blocks) - 1 else None
            x = b(x, keep)
        return self.ln_f(x), keep[0]

    def forward(self, idx):
        return self.head(self.features(idx)[0])


def _path(seed, cfg):
    tag = hashlib.sha256(repr(sorted(cfg.items())).encode()).hexdigest()[:10]
    return CACHE / f'gpt-{tag}-seed{seed}.pt'


def train(seed, cfg=None, log=print):
    cfg = dict(cfg or CONFIG)
    chars, tr, _ = data()
    tr = tr[:int(len(tr) * cfg['train_frac'])]
    path = _path(seed, cfg)
    torch.manual_seed(seed)
    model = GPT(len(chars), **cfg)
    if path.exists():
        model.load_state_dict(torch.load(path, map_location='cpu'))
        model.eval()
        return model
    rng = np.random.default_rng(seed)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg['lr'], weight_decay=0.0)
    T, Bn, steps = cfg['block'], cfg['batch'], cfg['steps']
    data_t = torch.from_numpy(tr)
    t0 = time.time()
    model.train()
    for step in range(steps):
        lr = cfg['lr'] * 0.5 * (1 + math.cos(math.pi * step / steps))   # cosine decay to 0
        for g in opt.param_groups:
            g['lr'] = lr
        ix = torch.from_numpy(rng.integers(0, len(tr) - T - 1, size=Bn))
        x = torch.stack([data_t[i:i + T] for i in ix])
        y = torch.stack([data_t[i + 1:i + T + 1] for i in ix])
        loss = F.cross_entropy(model(x).reshape(-1, model.head.out_features), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    model.eval()
    CACHE.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), path)
    log(f'  seed {seed}: trained {steps} steps in {time.time() - t0:.0f} s, last batch loss {loss.item():.3f}')
    return model


@torch.no_grad()
def hidden(model, ids, positions=None, batch=64, want_logp=True):
    """Keys (n, C) and log-probabilities (n, V) for predicting ids[t + 1] from ids[..t], for t in positions
    (default: every t from 0 to len(ids) - 2). Each t is read in the window, among those starting at multiples
    of BLOCK // 2, that ends after t and gives it the most context. want_logp=False returns (keys, None)."""
    n = len(ids)
    if positions is None:
        positions = np.arange(n - 1)
    positions = np.asarray(positions)
    half = BLOCK // 2
    # window start for position t: the largest multiple of half that is <= t - half + 1 ... clipped to 0
    starts = np.maximum(0, ((positions - BLOCK + 1 + half - 1) // half) * half)
    starts = np.minimum(starts, max(0, n - 1 - BLOCK))
    starts = np.where(positions - starts >= BLOCK, starts + half, starts)
    assert np.all(positions - starts < BLOCK) and np.all(starts >= 0)
    uniq, inv = np.unique(starts, return_inverse=True)
    ids_t = torch.from_numpy(np.asarray(ids, dtype=np.int64))
    C = model.ln_f.normalized_shape[0]
    keys = np.zeros((len(positions), C), dtype=np.float32)
    logp = np.zeros((len(positions), model.head.out_features), dtype=np.float32) if want_logp else None
    order = np.argsort(inv, kind='stable')
    bounds = np.searchsorted(inv[order], np.arange(0, len(uniq) + batch, batch))
    for j, b0 in enumerate(range(0, len(uniq), batch)):
        ws = uniq[b0:b0 + batch]
        x = torch.stack([ids_t[s:s + BLOCK] if s + BLOCK <= n - 1 else
                         F.pad(ids_t[s:n - 1], (0, BLOCK - (n - 1 - s))) for s in ws])
        h, kv = model.features(x)
        sel = order[bounds[j]:bounds[j + 1]]
        w_idx = torch.from_numpy(inv[sel] - b0)
        off = torch.from_numpy(positions[sel] - starts[sel])
        keys[sel] = kv[w_idx, off].numpy()
        if want_logp:
            logp[sel] = F.log_softmax(model.head(h[w_idx, off]), dim=-1).numpy()
    return keys, logp


def neighbors(keys, queries, k, chunk=64):
    """Exact k nearest keys by squared Euclidean distance: (dist float32 (m, k), idx int64 (m, k))."""
    K = torch.from_numpy(keys)
    kn = (K * K).sum(1)
    D = np.zeros((len(queries), k), dtype=np.float32)
    I = np.zeros((len(queries), k), dtype=np.int64)
    for a in range(0, len(queries), chunk):
        Q = torch.from_numpy(queries[a:a + chunk])
        d = (Q * Q).sum(1, keepdim=True) - 2 * Q @ K.T + kn[None, :]
        v, i = torch.topk(d, k, dim=1, largest=False, sorted=True)
        D[a:a + chunk] = v.clamp_min(0).numpy()
        I[a:a + chunk] = i.numpy()
    return D, I
