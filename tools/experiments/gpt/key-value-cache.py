"""Every number and code block of the library article key-value-cache (The Key-Value Cache).

The walkthrough's character-level GPT (github.com/mdb42/ml-demos, gpt_text_model/train_gpt.py at commit 2ae9305)
with a key-value cache added. The model classes below mirror train_gpt.py line for line, so that the article can show
the change as a diff generated from the two files; the experiment code follows them. Design preregistered in
prereg/key-value-cache.md (its SHA-256 is asserted before anything runs).

    python key-value-cache.py --run [--ckpt PATH] [--train-gpt PATH] [--text PATH]
        run the experiments on the CPU (about 2 hours on 8 threads of an i9-9900K) and write data/key-value-cache.json
    python key-value-cache.py [--train-gpt PATH]
        read the JSON, print and assert every number, check them and the code blocks against the page
    KVC_DRAFT=1 python key-value-cache.py   # list strings missing from the page instead of failing

Needs torch (the repository venv: torch 2.15.0+cpu), numpy, scipy and psutil. Inputs, none committed:
the final character-level checkpoint checkpoints_v1/model_epoch_10000.pth of the ml-demos training run (139 MB);
train_gpt.py fetched from https://raw.githubusercontent.com/mdb42/ml-demos/2ae9305465ba71eab5ecb8c10b492e2a8c71057a/gpt_text_model/train_gpt.py ;
and tiny-shakespeare (karpathy/char-rnn data/tinyshakespeare/input.txt, any line endings). Each is checked by SHA-256.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

# Updated Hyperparameters
batch_size = 64  # Increased batch size
block_size = 256  # Increased block size for more context
C = 384  # Increased embedding dimension
learning_rate = 3e-4  # Lowered learning rate for stable training
n_layer = 6  # Increased number of layers
num_heads = 6  # Increased number of attention heads
dropout_rate = 0.2  # Dropout rate for regularization
eval_interval = 100
eval_iters = 100
num_train_steps = 10000
head_size = C // num_heads  # Size of each head (C is the total embedding dimension)

####################################################################################################
# The Self-Attention Head with Dropout

class SelfAttentionHead(nn.Module):
    def __init__(self, head_size, dropout_rate):
        super().__init__()
        self.head_size = head_size
        self.query = nn.Linear(C, head_size, bias=False)
        self.key = nn.Linear(C, head_size, bias=False)
        self.value = nn.Linear(C, head_size, bias=False)
        self.dropout = nn.Dropout(dropout_rate)  # Dropout after attention weights

        mask = torch.tril(torch.ones(block_size, block_size))
        self.register_buffer('mask', mask)

    def forward(self, x, cache=None):
        B, T, C = x.shape

        Q = self.query(x)
        K = self.key(x)
        V = self.value(x)

        if cache is not None:
            # Prepend the keys and values of the earlier positions, and keep them all for the next call
            if cache:
                K = torch.cat([cache['K'], K], dim=1)
                V = torch.cat([cache['V'], V], dim=1)
            cache['K'], cache['V'] = K, V
        S = K.shape[1]  # Positions attended to: the cached ones, then the T new ones

        affinities = Q @ K.transpose(-2, -1) / (self.head_size ** 0.5)
        affinities = affinities.masked_fill(self.mask[S - T:S, :S] == 0, float('-inf'))

        attention_weights = F.softmax(affinities, dim=-1)
        attention_weights = self.dropout(attention_weights)  # Apply dropout to attention weights

        out = attention_weights @ V
        return out

####################################################################################################
# Multi-Head Self-Attention with Dropout

class MultiHeadAttention(nn.Module):
    def __init__(self, num_heads, head_size, dropout_rate):
        super().__init__()
        self.heads = nn.ModuleList([SelfAttentionHead(head_size, dropout_rate) for _ in range(num_heads)])
        self.projection = nn.Linear(num_heads * head_size, C)
        self.dropout = nn.Dropout(dropout_rate)  # Dropout after projection

    def forward(self, x, cache=None):
        # Concatenate the outputs of all heads (each head keeps its own keys and values)
        out = torch.cat([head(x, None if cache is None else cache[i]) for i, head in enumerate(self.heads)], dim=-1)
        # Apply dropout before projecting back to original size
        return self.dropout(self.projection(out))

####################################################################################################
# Feedforward Layer with Dropout
class FeedForwardLayer(nn.Module):
    def __init__(self, C, dropout_rate):
        super().__init__()
        self.fc1 = nn.Linear(C, 4 * C)  # Expand to 4x the embedding size
        self.fc2 = nn.Linear(4 * C, C)  # Project back down to embedding size
        self.relu = nn.ReLU()  # ReLU non-linearity
        self.dropout = nn.Dropout(dropout_rate)  # Dropout for regularization

    def forward(self, x):
        x = self.fc1(x)  # First linear transformation
        x = self.relu(x)  # Apply ReLU
        x = self.dropout(x)  # Apply dropout after ReLU
        return self.fc2(x)  # Project back to original dimension

####################################################################################################
# Transformer Block with Dropout

class TransformerBlock(nn.Module):
    def __init__(self, num_heads, head_size, dropout_rate):
        super().__init__()
        self.multi_head_attention = MultiHeadAttention(num_heads, head_size, dropout_rate)
        self.feed_forward = FeedForwardLayer(C, dropout_rate)
        self.ln1 = nn.LayerNorm(C)
        self.ln2 = nn.LayerNorm(C)
        self.dropout = nn.Dropout(dropout_rate)  # Apply dropout with the given rate

    def forward(self, x, cache=None):
        # Multi-head attention with dropout
        x = x + self.dropout(self.multi_head_attention(self.ln1(x), cache))
        # Feedforward layer with dropout
        x = x + self.dropout(self.feed_forward(self.ln2(x)))
        return x

####################################################################################################
# The Bigram Language Model with Dynamic Hyperparameters

class BigramLanguageModel(nn.Module):
    def __init__(self, vocab_size, block_size, C, n_layer, num_heads, dropout_rate):
        super().__init__()
        self.token_embedding_table = nn.Embedding(vocab_size, C)
        self.position_embedding_table = nn.Embedding(block_size, C)

        head_size = C // num_heads  # Calculate head size based on embedding dimension and number of heads

        # Stack Transformer Blocks
        self.transformer_blocks = nn.Sequential(
            *[TransformerBlock(num_heads, head_size, dropout_rate) for _ in range(n_layer)]
        )

        self.final_layer_norm = nn.LayerNorm(C)  # Final LayerNorm before output
        self.LM_head = nn.Linear(C, vocab_size)  # Language Modeling Head

    def forward(self, idx, targets=None, cache=None, start=0):
        B, T = idx.shape  # B: Batch size, T: Time steps

        # Token embeddings (B x T -> B x T x C)
        token_embeddings = self.token_embedding_table(idx)  # Shape (B, T, C)

        # Positional embeddings (T -> T x C), counted from position start, the first new one
        position_idx = (start + torch.arange(T, device=idx.device)) % block_size  # Use modulo to wrap around
        positional_embeddings = self.position_embedding_table(position_idx)  # Shape (T, C)

        # Combine token and positional embeddings
        x = token_embeddings + positional_embeddings  # Shape (B, T, C)

        # Pass through stacked Transformer Blocks, each with its own part of the cache
        for i, block in enumerate(self.transformer_blocks):
            x = block(x, None if cache is None else cache[i])  # Shape (B, T, C)

        # Final LayerNorm before the output projection
        x = self.final_layer_norm(x)  # Normalize before output

        # Pass the embeddings through the LM head to get logits
        logits = self.LM_head(x)  # Shape (B, T, vocab_size)

        return logits


    def generate(self, idx, max_new_tokens):
        # Without the crop the whole text must fit the position table
        assert idx.size(1) + max_new_tokens <= block_size
        # One store of keys and values for each head of each block, filled as the text grows
        cache = [[{} for _ in range(num_heads)] for _ in range(n_layer)]
        logits = self(idx, cache=cache)  # The whole prompt in one pass
        for i in range(max_new_tokens):
            if i > 0:  # Only the newest character goes through the model; the cache holds the rest
                logits = self(idx[:, -1:], cache=cache, start=idx.size(1) - 1)
            logits = logits[:, -1, :]
            probs = F.softmax(logits, dim=-1)
            idx_next = torch.multinomial(probs, num_samples=1)
            idx = torch.cat([idx, idx_next], dim=1)
        return idx

####################################################################################################
# Everything below is the experiment and the page check; nothing below is shown on the page.

import argparse  # noqa: E402
import ast  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SLUG = 'key-value-cache'
JSON_PATH = HERE / 'data' / f'{SLUG}.json'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
PREREG = HERE / 'prereg' / f'{SLUG}.md'
PREREG_SHA = '6401a1f00add97deead7104edc32f7b8b3c4a0bf1fa67061f94f11dc4d412c54'
CKPT_SHA = '4af413c547ae77f0297f7ed32841b8595ed1484f98d3d800a644f2c468466b9e'
TRAIN_GPT_SHA = 'b58134fc788e8c2a299b8dfa14b999a94f02375d59dcc1ff455ffa868bfec7d3'  # train_gpt.py at 2ae9305
TEXT_CHARS = 1115394
VAL_CHARS = 111540
VOCAB = 65
DEFAULT_CKPT = 'C:/Dropbox/ml-demos/checkpoints_v1/model_epoch_10000.pth'
DEFAULT_TEXT = 'C:/Dropbox/ml-demos/data/local/text/shakespeare.txt'
DEFAULT_TRAIN_GPT = str(HERE / 'train_gpt.py')
THREADS = 8
REPS = 30
SEEDS = list(range(30))
E1_PROMPTS = [('A', None), ('The', None), ('To be, or not to be, that is the ', None),
              ('val0', (0, 1)), ('val10000', (10000, 64)), ('val50000', (50000, 200))]
E2_LENGTHS = [1, 32, 64, 128, 192, 255]
SEG = 384
SCORED = 128
KS = [64, 128, 192, 240]
LOAD_LIMIT = 25.0
LOAD_WAIT_S = 600

DRAFT = os.environ.get('KVC_DRAFT') == '1'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []
n_checked = 0


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ loading

def file_classes(path):
    """The model classes of train_gpt.py itself: its hyperparameter lines and class definitions, executed without the
    rest of the file (which reads or downloads the text and builds an optimizer at import)."""
    hyper = {'batch_size', 'block_size', 'C', 'learning_rate', 'n_layer', 'num_heads', 'dropout_rate',
             'eval_interval', 'eval_iters', 'num_train_steps', 'head_size'}
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    keep = [n for n in tree.body if isinstance(n, ast.ClassDef)
            or (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in hyper)]
    assert sum(isinstance(n, ast.ClassDef) for n in keep) == 5
    ns = {'torch': torch, 'nn': nn, 'F': F}
    exec(compile(ast.Module(body=keep, type_ignores=[]), 'train_gpt.py', 'exec'), ns)
    return ns


def load_text(path):
    with open(path, 'r', encoding='utf-8', newline=None) as f:  # universal newlines
        text = f.read()
    assert len(text) == TEXT_CHARS, len(text)
    chars = sorted(set(text))
    assert len(chars) == VOCAB
    stoi = {ch: i for i, ch in enumerate(chars)}
    data = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    n = int(0.9 * len(data))
    val = data[n:]
    assert len(val) == VAL_CHARS
    return text, chars, stoi, val, hashlib.sha256(text.encode('utf-8')).hexdigest()


def build(cls_model, state):
    m = cls_model(VOCAB, block_size, C, n_layer, num_heads, dropout_rate)
    m.load_state_dict(state)
    m.eval()
    return m


def new_cache():
    return [[{} for _ in range(num_heads)] for _ in range(n_layer)]


def copy_cache(cache):
    return [[dict(h) for h in layer] for layer in cache]


def cache_len(cache):
    return cache[0][0]['K'].shape[1]


def drop_oldest(cache):
    for layer in cache:
        for h in layer:
            h['K'], h['V'] = h['K'][:, 1:], h['V'][:, 1:]


# ------------------------------------------------------------------ machine conditions

def cpu_load():
    import psutil
    return psutil.cpu_percent(interval=2.0)


def wait_for_quiet(label):
    """Registered rule: if the load before a timed block exceeds 25%, wait up to 10 minutes for it to fall."""
    before = cpu_load()
    rec = {'block': label, 'load_before': before, 'waited_s': 0.0, 'fell_below': before <= LOAD_LIMIT}
    t0 = time.time()
    while rec['load_before'] > LOAD_LIMIT and time.time() - t0 < LOAD_WAIT_S:
        time.sleep(10)
        rec['load_before'] = cpu_load()
        rec['waited_s'] = round(time.time() - t0, 1)
        rec['fell_below'] = rec['load_before'] <= LOAD_LIMIT
    rec['first_load'] = before
    return rec


# ------------------------------------------------------------------ exact operation counts

def arch_counts(model):
    """Matrix-multiply weights in the blocks (one multiply-add each per position), and the LM head's."""
    p_mm = sum(m.weight.numel() for blk in model.transformer_blocks for m in blk.modules() if isinstance(m, nn.Linear))
    head = model.LM_head.weight.numel()
    d_attn = num_heads * head_size
    return p_mm, head, d_attn


def ops_uncached(n, p_mm, head, d_attn):
    """The file's forward on n characters (head applied at every position), multiply-add = 2 operations."""
    return 2 * n * p_mm + 2 * n * head + 2 * n_layer * d_attn * n * (n + 1)


def ops_cached(n, p_mm, head, d_attn):
    """One cached step computing position n (1-based: n positions attended to, including itself)."""
    return 2 * p_mm + 2 * head + 4 * n_layer * d_attn * n


def ops_prefill(p, p_mm, head, d_attn):
    """The cached model's forward on p new characters with an empty cache (head applied at every position, as coded)."""
    return ops_uncached(p, p_mm, head, d_attn)


def ops_other_per_position(n):
    """Element-wise work left out of the counts above, under a stated convention: per position and layer, two
    LayerNorms of 7C operations, two residual additions of C, biases of the projection and both feed-forward layers
    (C + 4C + C), the ReLU (4C); per head, scaling, softmax (3 per score) and masking of n scores; final LayerNorm and
    the head's bias once."""
    per_layer = 2 * 7 * C + 2 * C + 6 * C + 4 * C + num_heads * 5 * n
    return n_layer * per_layer + 7 * C + VOCAB


# ------------------------------------------------------------------ experiments

@torch.inference_mode()
def check_classes(fm, mm, val):
    """The script's classes against the file's own: identical logits without a cache."""
    worst = 0.0
    for off in (0, 25000, 50000, 100000):
        x = val[off:off + block_size][None]
        worst = max(worst, (fm(x) - mm(x)).abs().max().item())
    assert worst == 0.0, worst
    return worst


@torch.inference_mode()
def e1(fm, mm, prompts, dtype_name):
    """Exactness: cached against uncached logits, greedy and seeded sampled continuations."""
    out = {'max_abs_logit_diff': {}, 'greedy_identical': {}, 'sampled_identical': {}, 'max_abs_logit': {}}
    for name, idx in prompts:
        n_new = block_size - idx.size(1)
        # uncached greedy, step by step as generate does it (no crop needed inside the window)
        seq = idx.clone()
        ref_logits = []
        for _ in range(n_new):
            lg = fm(seq)[:, -1, :]
            ref_logits.append(lg)
            seq = torch.cat([seq, lg.argmax(-1, keepdim=True)], dim=1)
        # cached, fed the uncached path's characters
        cache = new_cache()
        lg = mm(idx, cache=cache)[:, -1, :]
        diffs = [(lg - ref_logits[0]).abs().max().item()]
        for k in range(1, n_new):
            pos = idx.size(1) + k - 1
            lg = mm(seq[:, pos:pos + 1], cache=cache, start=pos)[:, -1, :]
            diffs.append((lg - ref_logits[k]).abs().max().item())
        out['max_abs_logit_diff'][name] = max(diffs)
        out['max_abs_logit'][name] = max(r.abs().max().item() for r in ref_logits)
        # cached greedy on its own
        cache = new_cache()
        cseq = idx.clone()
        lg = mm(idx, cache=cache)[:, -1, :]
        for k in range(n_new):
            if k > 0:
                lg = mm(cseq[:, -1:], cache=cache, start=cseq.size(1) - 1)[:, -1, :]
            cseq = torch.cat([cseq, lg.argmax(-1, keepdim=True)], dim=1)
        out['greedy_identical'][name] = bool(torch.equal(seq, cseq))
        same = []
        for s in SEEDS:
            torch.manual_seed(s)
            a = fm.generate(idx, n_new)
            torch.manual_seed(s)
            b = mm.generate(idx, n_new)
            same.append(bool(torch.equal(a, b)))
        out['sampled_identical'][name] = same
        print(f'  E1 {dtype_name} {name!r}: max |dlogit| {max(diffs):.3g}, greedy same {out["greedy_identical"][name]},'
              f' sampled same {sum(same)}/{len(same)}', flush=True)
    return out


@torch.inference_mode()
def e2(fm, mm, val, conditions):
    """Wall-clock time per step, uncached (the file's forward) against cached, 30 interleaved repetitions."""
    res = {'lengths': E2_LENGTHS, 'uncached_s': {}, 'cached_s': {}, 'order_first': {}}
    window = val[:block_size][None]
    for n in E2_LENGTHS:
        x = window[:, :n]
        base = new_cache()
        if n > 1:
            mm(window[:, :n - 1], cache=base)
        tok = window[:, n - 1:n]

        def run_u():
            t = time.perf_counter()
            fm(x)[:, -1, :]
            return time.perf_counter() - t

        def run_c():
            c = copy_cache(base)
            t = time.perf_counter()
            mm(tok, cache=c, start=n - 1)[:, -1, :]
            return time.perf_counter() - t

        for _ in range(3):
            run_u(), run_c()
        rec = wait_for_quiet(f'E2 n={n}')
        us, cs, first = [], [], []
        for r in range(REPS):
            if r % 2 == 0:
                us.append(run_u()); cs.append(run_c()); first.append('uncached')
            else:
                cs.append(run_c()); us.append(run_u()); first.append('cached')
        rec['load_after'] = cpu_load()
        conditions.append(rec)
        res['uncached_s'][str(n)] = us
        res['cached_s'][str(n)] = cs
        res['order_first'][str(n)] = first
        print(f'  E2 n={n}: uncached {np.median(us) * 1e3:.2f} ms, cached {np.median(cs) * 1e3:.2f} ms', flush=True)

    # whole generation from "A": 255 new characters, greedy
    a_idx = torch.tensor([[STOI['A']]])

    def gen_u():
        t = time.perf_counter()
        seq = a_idx
        for _ in range(block_size - 1):
            seq = torch.cat([seq, fm(seq)[:, -1, :].argmax(-1, keepdim=True)], dim=1)
        return time.perf_counter() - t, seq

    def gen_c():
        t = time.perf_counter()
        cache = new_cache()
        seq = a_idx
        lg = mm(seq, cache=cache)
        for k in range(block_size - 1):
            if k > 0:
                lg = mm(seq[:, -1:], cache=cache, start=seq.size(1) - 1)
            seq = torch.cat([seq, lg[:, -1, :].argmax(-1, keepdim=True)], dim=1)
        return time.perf_counter() - t, seq

    gen_u(), gen_c()
    rec = wait_for_quiet('E2 whole generation')
    gu, gc = [], []
    for r in range(REPS):
        if r % 2 == 0:
            tu, su = gen_u(); tc, sc = gen_c()
        else:
            tc, sc = gen_c(); tu, su = gen_u()
        assert torch.equal(su, sc)
        gu.append(tu); gc.append(tc)
    rec['load_after'] = cpu_load()
    conditions.append(rec)
    res['generation_uncached_s'] = gu
    res['generation_cached_s'] = gc
    print(f'  E2 generation: uncached {np.median(gu):.3f} s, cached {np.median(gc):.3f} s', flush=True)
    return res


def nll(logits, targets):
    return F.cross_entropy(logits, targets, reduction='none')


@torch.inference_mode()
def e3(fm, mm, val):
    """The window's edge, on 290 validation segments of 384 characters; predictions of characters 256..383."""
    nseg = VAL_CHARS // SEG
    S = val[:nseg * SEG].view(nseg, SEG)
    out = {'segments': nseg}
    t0 = time.time()
    # (i) loss against context length, fresh windows
    lg = fm(S[:, :block_size])
    curve = nll(lg.reshape(-1, VOCAB), S[:, 1:block_size + 1].reshape(-1)).view(nseg, block_size)
    out['loss_by_context'] = curve.mean(0).tolist()  # index c-1 = context of c characters
    # (iii) key drift under one crop shift
    drift = {}
    c1, c2 = new_cache(), new_cache()
    mm(S[:, 0:block_size], cache=c1)
    mm(S[:, 1:block_size + 1], cache=c2)
    for layer in (0, n_layer - 1):
        rel = []
        for h in range(num_heads):
            k_old = c1[layer][h]['K'][:, 1:]
            k_new = c2[layer][h]['K'][:, :block_size - 1]
            rel.append(((k_new - k_old).norm(dim=-1) / k_old.norm(dim=-1)).reshape(-1))
        drift[str(layer + 1)] = torch.cat(rel).numpy()
    out['key_drift'] = {k: {'q25': float(np.percentile(v, 25)), 'median': float(np.median(v)),
                            'q75': float(np.percentile(v, 75)), 'n': int(v.size)} for k, v in drift.items()}
    del c1, c2
    targets = S[:, block_size:block_size + SCORED]  # (nseg, 128): characters 256..383
    # A: crop and recompute
    a_logits = []
    for j in range(SCORED):
        i = block_size + j
        a_logits.append(fm(S[:, i - block_size:i])[:, -1, :])
    a_logits = torch.stack(a_logits, 1)
    loss = {'A': nll(a_logits.reshape(-1, VOCAB), targets.reshape(-1)).view(nseg, SCORED)}
    print(f'  E3 A done ({time.time() - t0:.0f} s)', flush=True)
    # B and B-mod: stale rolling cache
    for name in ('B', 'B-mod'):
        cache = new_cache()
        lgs = [mm(S[:, :block_size], cache=cache)[:, -1, :]]
        for j in range(1, SCORED):
            i = block_size + j  # predicting character i, feeding character i - 1
            drop_oldest(cache)
            start = block_size - 1 if name == 'B' else (i - 1) % block_size
            lgs.append(mm(S[:, i - 1:i], cache=cache, start=start)[:, -1, :])
        lgs = torch.stack(lgs, 1)
        loss[name] = nll(lgs.reshape(-1, VOCAB), targets.reshape(-1)).view(nseg, SCORED)
    # C_k: refill from the last k characters whenever the cache is full; identity check against the file's model
    ident, contexts = {}, {}
    for k in KS:
        cache = new_cache()
        lgs = [mm(S[:, :block_size], cache=cache)[:, -1, :]]
        ctx = [block_size]
        worst = (lgs[0] - a_logits[:, 0]).abs().max().item()
        for j in range(1, SCORED):
            i = block_size + j
            if cache_len(cache) == block_size:
                cache = new_cache()
                lg = mm(S[:, i - k:i], cache=cache)[:, -1, :]
            else:
                n_have = cache_len(cache)
                lg = mm(S[:, i - 1:i], cache=cache, start=n_have)[:, -1, :]
            c = cache_len(cache)
            ref = fm(S[:, i - c:i])[:, -1, :]
            worst = max(worst, (lg - ref).abs().max().item())
            lgs.append(lg)
            ctx.append(c)
        lgs = torch.stack(lgs, 1)
        loss[f'C{k}'] = nll(lgs.reshape(-1, VOCAB), targets.reshape(-1)).view(nseg, SCORED)
        ident[f'C{k}'] = worst
        contexts[f'C{k}'] = ctx
        print(f'  E3 C{k} done ({time.time() - t0:.0f} s), identity max |dlogit| {worst:.3g}', flush=True)
    out['per_segment_mean_loss'] = {k: v.mean(1).tolist() for k, v in loss.items()}
    out['mean_loss'] = {k: v.mean().item() for k, v in loss.items()}
    out['identity_max_abs_logit_diff'] = ident
    out['contexts'] = contexts
    out['seconds'] = time.time() - t0
    return out


@torch.inference_mode()
def e0(fm, val):
    nwin = (VAL_CHARS - 1) // block_size
    X = torch.stack([val[j * block_size:(j + 1) * block_size] for j in range(nwin)])
    Y = torch.stack([val[j * block_size + 1:(j + 1) * block_size + 1] for j in range(nwin)])
    losses = []
    for b in range(0, nwin, 64):
        lg = fm(X[b:b + 64])
        losses.append(nll(lg.reshape(-1, VOCAB), Y[b:b + 64].reshape(-1)).view(-1, block_size))
    L = torch.cat(losses)
    return {'windows': nwin, 'mean_all_positions': L.mean().item(), 'mean_last_position': L[:, -1].mean().item()}


def run(args):
    global STOI
    assert sha256_file(PREREG) == PREREG_SHA, 'the preregistration changed'
    assert sha256_file(args.ckpt) == CKPT_SHA, 'not the registered checkpoint'
    assert sha256_file(args.train_gpt) == TRAIN_GPT_SHA, 'not train_gpt.py at 2ae9305'
    torch.set_num_threads(THREADS)
    text, chars, STOI, val, text_sha = load_text(args.text)
    ck = torch.load(args.ckpt, map_location='cpu', weights_only=True)
    state = ck['model_state_dict']
    ns = file_classes(args.train_gpt)
    fm = build(ns['BigramLanguageModel'], state)
    mm = build(BigramLanguageModel, state)
    n_state = sum(v.numel() for v in state.values())
    n_mask = sum(v.numel() for k, v in state.items() if k.endswith('mask'))
    import psutil
    try:
        import cpuinfo  # noqa: F401
        cpu_name = cpuinfo.get_cpu_info()['brand_raw']
    except Exception:
        cpu_name = platform.processor()
    meta = {'torch': torch.__version__, 'python': platform.python_version(), 'numpy': np.__version__,
            'threads': torch.get_num_threads(), 'cpu': cpu_name, 'logical_cpus': psutil.cpu_count(),
            'physical_cpus': psutil.cpu_count(logical=False), 'platform': platform.platform(),
            'checkpoint_sha256': CKPT_SHA, 'train_gpt_sha256': TRAIN_GPT_SHA, 'text_sha256': text_sha,
            'prereg_sha256': PREREG_SHA, 'epoch': ck['epoch'], 'state_numbers': n_state, 'mask_numbers': n_mask,
            'started': time.strftime('%Y-%m-%d %H:%M:%S')}
    print(meta, flush=True)
    res = {'meta': meta, 'class_check_max_abs_diff': check_classes(fm, mm, val)}
    conditions = []
    t = time.time()
    res['E0'] = e0(fm, val)
    print('  E0', res['E0'], flush=True)
    # cache bytes, measured on a full window
    cache = new_cache()
    with torch.inference_mode():
        mm(val[:block_size][None], cache=cache)
    res['cache_bytes_256'] = sum(h['K'].nbytes + h['V'].nbytes for layer in cache for h in layer)
    res['weight_bytes'] = sum(v.nbytes for k, v in state.items() if not k.endswith('mask'))
    # E2 first, while the machine is freshest
    res['E2'] = e2(fm, mm, val, conditions)
    res['E2_seconds'] = time.time() - t
    # E1
    prompts = []
    for name, spec in E1_PROMPTS:
        if spec is None:
            prompts.append((name, torch.tensor([[STOI[c] for c in name]])))
        else:
            off, ln = spec
            prompts.append((name, val[off:off + ln][None].clone()))
    t = time.time()
    res['E1'] = {'float32': e1(fm, mm, prompts, 'float32')}
    fm64, mm64 = build(ns['BigramLanguageModel'], state).double(), build(BigramLanguageModel, state).double()
    res['E1']['float64'] = e1(fm64, mm64, prompts, 'float64')
    res['E1']['prompt_lengths'] = {n: int(p.size(1)) for n, p in prompts}
    res['E1_seconds'] = time.time() - t
    del fm64, mm64
    # E3
    res['E3'] = e3(fm, mm, val)
    res['conditions'] = conditions
    res['meta']['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    JSON_PATH.parent.mkdir(exist_ok=True)
    JSON_PATH.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print('wrote', JSON_PATH)


# ------------------------------------------------------------------ the page

def half_up(x, places):
    x = Fr(repr(float(x))) if isinstance(x, float) else Fr(x)
    q = Fr(10) ** places
    v = abs(x) * q
    r = int(v)
    if v - r >= Fr(1, 2):
        r += 1
    s = str(r).rjust(places + 1, '0')
    out = (s[:-places] + '.' + s[-places:]) if places else s
    return ('-' if x < 0 and r else '') + out


def fmt(x, places=0, commas=True):
    s = half_up(x, places)
    if commas:
        head, _, tail = s.partition('.')
        sign = '-' if head.startswith('-') else ''
        head = head.lstrip('-')
        if len(head) > 3:
            head = f'{int(head):,}'
        s = sign + head + ('.' + tail if tail else '')
    return s


def show(label, x, places=0, commas=True, on_page=True):
    global n_checked
    s = fmt(x, places, commas)
    print(f'  {label}: {s}')
    if on_page:
        n_checked += 1
        if s not in page and s.replace(',', '{,}') not in page:
            missing.append((label, s))
    return s


def has(s):
    global n_checked
    n_checked += 1
    if s not in page:
        missing.append(('text', s))


def quart(xs):
    a = np.asarray(xs, dtype=float)
    return np.percentile(a, 25), np.median(a), np.percentile(a, 75)


def sci(x, digits=1):
    """x as m \\times 10^{e} with one decimal in m, as the page writes it."""
    e = int(np.floor(np.log10(abs(x))))
    m = half_up(Fr(repr(float(x))) / Fr(10) ** e, digits)
    if m.startswith('10'):
        e += 1
        m = half_up(Fr(repr(float(x))) / Fr(10) ** e, digits)
    return f'{m} \\times 10^{{{e}}}'


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def check_code_blocks(train_gpt):
    """Every ```diff block on the page must be made of hunks of the diff from train_gpt.py to this file, generated by
    snippets.py's own diff function (any context size 0 to 3)."""
    sys.path.insert(0, str(HERE))
    import re
    import snippets
    tmp = Path(tempfile.mkdtemp())
    try:
        shutil.copy(train_gpt, tmp / 'train_gpt.py')
        shutil.copy(Path(__file__), tmp / 'key-value-cache.py')
        blocks = list(re.finditer(r'^```diff\n(.*?)^```', page, re.S | re.M))
        for m in blocks:
            bl = m.group(1).rstrip('\n').splitlines()
            a, b = bl[0][4:].strip(), bl[1][4:].strip()
            assert (a, b) == ('train_gpt.py', 'key-value-cache.py'), (a, b)
            shown = snippets.hunks(bl)
            ok = any(all(h in snippets.hunks(snippets.diff(tmp, a, b, n)) for h in shown) for n in range(4))
            if not ok:
                missing.append(('diff block', bl[2][:60]))
        print(f'  {len(blocks)} diff blocks checked')
        return len(blocks)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def report(args):
    from scipy.stats import wilcoxon
    assert sha256_file(PREREG) == PREREG_SHA
    res = json.loads(JSON_PATH.read_text(encoding='utf-8'))
    meta = res['meta']
    print('== Conditions')
    print(' ', {k: meta[k] for k in ('torch', 'python', 'threads', 'cpu', 'logical_cpus', 'physical_cpus')})
    for c in res['conditions']:
        print('   ', c)
    m = BigramLanguageModel(VOCAB, block_size, C, n_layer, num_heads, dropout_rate)
    p_mm, head, d_attn = arch_counts(m)
    n_params = sum(p.numel() for p in m.parameters())
    assert n_params == 10788929 == meta['state_numbers'] - meta['mask_numbers']
    assert meta['mask_numbers'] == 2359296 and meta['epoch'] == 10000

    print('\n== Model and the class check')
    show('parameters', n_params)
    assert res['class_check_max_abs_diff'] == 0.0

    print('\n== E0, validation loss of the checkpoint (the site\'s measurement)')
    e0r = res['E0']
    show('E0 windows', e0r['windows'])
    show('E0 mean loss, all positions (nats)', e0r['mean_all_positions'], 2)
    show('E0 mean loss, last position (nats)', e0r['mean_last_position'], 2, on_page=False)

    print('\n== Proposition 2, cache size')
    per_tok = 2 * n_layer * num_heads * head_size * 4
    show('bytes per position, float32', per_tok)
    assert res['cache_bytes_256'] == per_tok * block_size
    show('cache bytes at 256', res['cache_bytes_256'])
    show('weight bytes', res['weight_bytes'])
    assert res['weight_bytes'] == 4 * n_params
    show('cache share of weights at 256 (percent)', 100 * Fr(res['cache_bytes_256'], res['weight_bytes']), 1)
    show('positions at which one sequence cache equals the weights', Fr(res['weight_bytes'], per_tok))

    show('cache bytes of a batch of ten full windows exceed the weights', 10, on_page=False)
    assert 10 * res['cache_bytes_256'] > res['weight_bytes'] > 9 * res['cache_bytes_256']
    show('OPT-13B bytes per token (Kwon et al.)', 2 * 5120 * 40 * 2)

    print('\n== Operations (the first section and Proposition 3 of the page)')
    show('matrix-multiply weights in the blocks', p_mm)
    assert p_mm == 10616832 and head == 24960 and d_attn == 384
    show('head weights', head)
    U = lambda n: ops_uncached(n, p_mm, head, d_attn)  # noqa: E731
    S_ = lambda n: ops_cached(n, p_mm, head, d_attn)  # noqa: E731
    assert all(U(n) - U(n - 1) == S_(n) for n in range(2, 400))  # the identity U(n) - U(n-1) = S(n)
    show('U(255)', U(255))
    show('U(255) in billions', Fr(U(255), 10 ** 9), 2)
    show('S(255)', S_(255))
    show('S(255) share of U(255) (percent)', 100 * Fr(S_(255), U(255)), 2)
    other = ops_other_per_position(255)
    show('element-wise work left out, share of a cached step at 255 (percent)', 100 * Fr(other, S_(255)), 1)
    show('ratio U(255)/S(255)', Fr(U(255), S_(255)))
    for n in E2_LENGTHS:
        print(f'    n={n}: U {U(n):,} S {S_(n):,} ratio {U(n) / S_(n):.1f}')
    tot_u = sum(U(n) for n in range(1, 256))
    tot_c = ops_prefill(1, p_mm, head, d_attn) + sum(S_(n) for n in range(2, 256))
    assert tot_c == U(255)
    show('generation to 256 from one character, uncached total', tot_u)
    show('generation ratio', Fr(tot_u, tot_c), 1)
    u256, c256 = U(256), S_(256)
    show('U(256)', u256)
    show('S(256)', c256)

    print('\n== Worked problems')
    show('P1 characters per token', Fr(TEXT_CHARS, 306651), 2)
    show('P1 characters covered by 256 tokens', Fr(256 * TEXT_CHARS, 306651))
    show('P1 cache bytes per character', Fr(per_tok * 306651, TEXT_CHARS))
    show('P1 ratio to the character model', Fr(306651, TEXT_CHARS), 2)
    show('P1 reach factor', Fr(TEXT_CHARS, 306651), 1)
    show('P2 bytes per position', n_layer * C * 4)
    show('P2 operations per position per layer', 2 * 2 * C * C)
    extra = 255 * n_layer * 4 * C * C
    show('P2 extra operations', extra)
    show('P2 times as many', Fr(c256 + extra, c256))
    mis = 2 * 32 * 8 * 128 * 2
    show('P3 bytes per token', mis)
    show('P3 batch bytes', mis * 16 * 8192)
    show('P3 batch GB', Fr(mis * 16 * 8192, 10 ** 9), 1)
    show('P3 multi-head GB', Fr(4 * mis * 16 * 8192, 10 ** 9), 1)
    show('P3 rolling buffer GB', Fr(mis * 16 * 4096, 10 ** 9), 1)
    show('P4 crop operations (10^12)', Fr(1000 * u256, 10 ** 12), 2)
    show('P4 refill operations (10^10)', Fr(1000 * u256, 129 * 10 ** 10), 2)
    show('P4 refill share (percent)', Fr(100, 129), 2)
    mla, mha = (512 + 64) * 60, 2 * 128 * 128 * 60
    show('MLA numbers per token', mla)
    show('MHA numbers per token', mha)
    show('MLA share (percent)', 100 * Fr(mla, mha), 2)

    print('\n== PyTorch: is_causal with one query')
    torch.manual_seed(0)
    q, k_, v = torch.randn(1, 1, 1, 8), torch.randn(1, 1, 5, 8), torch.randn(1, 1, 5, 8)
    a = F.scaled_dot_product_attention(q, k_, v, is_causal=True)
    assert torch.allclose(a, v[..., :1, :]) and not torch.allclose(a, F.scaled_dot_product_attention(q, k_, v))
    print('  torch', torch.__version__, ': is_causal=True with 1 query and 5 keys returns the first value vector')
    has('PyTorch 2.15.0')

    print('\n== E1, exactness')
    e1r = res['E1']
    assert e1r['prompt_lengths'] == {'A': 1, 'The': 3, 'To be, or not to be, that is the ': 33,
                                     'val0': 1, 'val10000': 64, 'val50000': 200}
    for dt in ('float32', 'float64'):
        r = e1r[dt]
        for nm in r['max_abs_logit_diff']:
            print(f'  {dt} {nm!r}: max |dlogit| {r["max_abs_logit_diff"][nm]:.3g}, greedy {r["greedy_identical"][nm]},'
                  f' sampled {sum(r["sampled_identical"][nm])}/{len(r["sampled_identical"][nm])}')
    w32 = max(e1r['float32']['max_abs_logit_diff'].values())
    w64 = max(e1r['float64']['max_abs_logit_diff'].values())
    p1a, p1b = w32 <= 1e-3, w64 <= 1e-9
    p1c = all(e1r['float32']['greedy_identical'].values())
    g64 = all(e1r['float64']['greedy_identical'].values())
    s32 = sum(sum(v) for v in e1r['float32']['sampled_identical'].values())
    s64 = sum(sum(v) for v in e1r['float64']['sampled_identical'].values())
    p1d = s32 >= 179 and s64 == 180
    print(f'  predictions P1a {p1a} P1b {p1b} P1c {p1c} P1d {p1d} (float64 greedy all same {g64})')
    has(sci(w32))
    has(sci(w64))
    show('largest logit magnitude', max(e1r['float32']['max_abs_logit'].values()), 1)
    show('sampled runs identical, float32', s32)
    show('sampled runs identical, float64', s64, on_page=False)
    assert p1c and g64 and s32 == 180 and s64 == 180  # the page says every run agreed

    print('\n== E2, time per step (ms), median [quartiles]')
    e2r = res['E2']
    ps, rows = [], {}
    for n in E2_LENGTHS:
        us, cs = np.array(e2r['uncached_s'][str(n)]) * 1e3, np.array(e2r['cached_s'][str(n)]) * 1e3
        assert len(us) == len(cs) == REPS
        ps.append(wilcoxon(us, cs).pvalue)
        rows[n] = (quart(us), quart(cs))
    adj = holm(ps)
    for n, p, pa in zip(E2_LENGTHS, ps, adj):
        qu, qc = rows[n]
        print(f'  n={n}: uncached {qu[1]:.2f} [{qu[0]:.2f}, {qu[2]:.2f}]  cached {qc[1]:.2f} [{qc[0]:.2f}, {qc[2]:.2f}]'
              f'  ratio {qu[1] / qc[1]:.2f}  ops ratio {U(n) / S_(n):.1f}  p {p:.3g} Holm {pa:.3g}')
        has(f'| {n} | {fmt(qu[1], 1)} [{fmt(qu[0], 1)}, {fmt(qu[2], 1)}] | {fmt(qc[1], 1)} [{fmt(qc[0], 1)},'
            f' {fmt(qc[2], 1)}] | {fmt(qu[1] / qc[1], 1)} | {fmt(Fr(U(n), S_(n)), 1)} |')
    p2a = rows[255][1][1] <= 2 * rows[1][1][1]
    p2b = rows[255][0][1] >= 4 * rows[32][0][1]
    tr = rows[255][0][1] / rows[255][1][1]
    p2c = 10 < tr < float(Fr(U(255), S_(255)))
    p2d = all(rows[n][0][1] > rows[n][1][1] and pa < 0.05 for n, pa in zip(E2_LENGTHS, adj) if n >= 32)
    print(f'  predictions P2a {p2a} P2b {p2b} (ratio {rows[255][0][1] / rows[32][0][1]:.2f}) P2c {p2c}'
          f' (time ratio {tr:.2f}) P2d {p2d}')
    holm_big = max(pa for n, pa in zip(E2_LENGTHS, adj) if n >= 32)
    print(f'  largest Holm-corrected p for n >= 32: {holm_big:.3g}; at n = 1: {adj[0]:.3g}')
    show('Holm-corrected p at n = 1', adj[0], 2)
    assert holm_big < 0.001
    has('p < 0.001')
    show('uncached 255 over uncached 32', rows[255][0][1] / rows[32][0][1], 1)
    show('cached 255 over cached 1', rows[255][1][1] / rows[1][1][1], 2)
    show('cached operations growth from 1 to 255 (percent)', 100 * (Fr(S_(255), S_(1)) - 1))
    show('uncached operations, 255 over 32', Fr(U(255), U(32)), 1)
    show('uncached minus cached at 255 (ms)', rows[255][0][1] - rows[255][1][1], 1)
    show('U(255) - S(255) in billions', Fr(U(255) - S_(255), 10 ** 9), 2)
    rate = Fr(U(255) - S_(255)) / Fr(repr(float(rows[255][0][1] - rows[255][1][1]) / 1e3)) / 10 ** 9
    show('implied rate of the extra operations at 255 (billions per second)', rate)
    gu, gc = quart(e2r['generation_uncached_s']), quart(e2r['generation_cached_s'])
    print(f'  generation from "A": uncached {gu[1]:.3f} s [{gu[0]:.3f}, {gu[2]:.3f}], cached {gc[1]:.3f} s'
          f' [{gc[0]:.3f}, {gc[2]:.3f}], ratio {gu[1] / gc[1]:.2f}')
    show('generation uncached median s', gu[1], 2)
    show('generation cached median s', gc[1], 2)
    show('generation time ratio', gu[1] / gc[1], 1)
    pg = wilcoxon(e2r['generation_uncached_s'], e2r['generation_cached_s']).pvalue
    print(f'  generation Wilcoxon p {pg:.3g} (outside the registered family; not on the page)')
    loads = [c['load_before'] for c in res['conditions']] + [c['load_after'] for c in res['conditions']]
    waited = [c for c in res['conditions'] if c.get('waited_s', 0) > 0]
    print(f'  CPU load around timed blocks: {min(loads):.1f} to {max(loads):.1f} percent; blocks that waited: {waited}')
    show('lowest load', min(loads), 0)
    show('highest load', max(loads), 0)

    print('\n== E3, the window\'s edge')
    e3r = res['E3']
    assert e3r['segments'] == 290
    curve = e3r['loss_by_context']
    for c in (1, 8, 32, 64, 128, 192, 240, 256):
        print(f'    L({c}) = {curve[c - 1]:.4f}')
    # not on the page: the position-by-position curve mixes context length with which characters sit at each position
    ml = e3r['mean_loss']
    seg = {k: np.array(v) for k, v in e3r['per_segment_mean_loss'].items()}
    names = ['B', 'B-mod', 'C64', 'C128', 'C192', 'C240']
    ps = [wilcoxon(seg[n_], seg['A']).pvalue for n_ in names]
    adj = holm(ps)
    ident = e3r['identity_max_abs_logit_diff']
    print('  identity', ident)
    print('  key drift', e3r['key_drift'])
    has(sci(max(ident.values())))
    labels = {'A': 'The crop (recompute)', 'B': 'Stale rolling cache', 'B-mod': 'The file\'s modulo',
              'C64': 'Refill from 64', 'C128': 'Refill from 128', 'C192': 'Refill from 192', 'C240': 'Refill from 240'}
    a_ops = U(256)
    for n_, p, pa in zip(['A'] + names, [None] + ps, [None] + adj):
        if n_ == 'A':
            ops, ctx = a_ops, 256
            row = f'| {labels[n_]} | {fmt(ctx)} | {fmt(ml[n_], 3)} | | | | 100 |'
        else:
            d = seg[n_] - seg['A']
            if n_.startswith('C'):
                k = int(n_[1:])
                cyc = ops_prefill(k, p_mm, head, d_attn) + sum(S_(n) for n in range(k + 1, 257))
                assert cyc == U(256)
                ops = Fr(cyc, 257 - k)
                ctx = Fr(sum(e3r['contexts'][n_]), SCORED)
            else:
                ops, ctx = S_(256), 256  # 255 kept after the drop, plus the new character
            dd = ml[n_] - ml['A']
            pstr = '< 0.001' if pa < 0.001 else fmt(pa, 2)
            row = (f'| {labels[n_]} | {fmt(ctx)} | {fmt(ml[n_], 3)} | {"+" if dd > 0 else "−"}{fmt(abs(dd), 4)} |'
                   f' {int((d > 0).sum())} | {pstr} | {fmt(100 * Fr(ops, a_ops), 2)} |')
            print(f'  {n_}: {ml[n_]:.4f} diff {ml[n_] - ml["A"]:+.4f} worse {int((d > 0).sum())}/290'
                  f' p {p:.3g} Holm {pa:.3g}')
        has(row)
    p3a = ml['B-mod'] - ml['A'] >= 0.5 and adj[1] < 0.05
    p3b = ml['B'] - ml['A'] >= 0.05 and adj[0] < 0.05
    cks = [ml[f'C{k}'] for k in KS]
    p3c = all(cks[i] > cks[i + 1] for i in range(3)) and all(x - ml['A'] <= 0.10 for x in cks) \
        and ml['C240'] - ml['A'] <= 0.02
    p3d = all(v <= 1e-3 for v in ident.values())
    p3e = e3r['key_drift']['1']['median'] >= 0.1
    print(f'  predictions P3a {p3a} P3b {p3b} P3c {p3c} P3d {p3d} P3e {p3e}')
    print(f'  largest Holm-corrected p over the six rules: {max(adj):.3g}')
    for lay in ('1', '6'):
        show(f'key drift layer {lay} median', e3r['key_drift'][lay]['median'], 2)
    assert e3r['key_drift']['1']['n'] == 255 * num_heads * 290
    show('key vectors per layer', e3r['key_drift']['1']['n'])
    show('C64 cost share of the crop (percent)', 100 * Fr(U(256), (257 - 64) * U(256)), 2)
    show('C240 cost share of the crop (percent)', 100 * Fr(U(256), (257 - 240) * U(256)), 1)
    show('C128 difference from the crop', ml['C128'] - ml['A'], 4)
    print(f'  E3 ran {e3r["seconds"]:.0f} s; whole run {meta["started"]} to {meta["finished"]}')

    print('\n== Code blocks')
    check_code_blocks(args.train_gpt)

    print('\n== Fix round (appended checks)')
    masked = sum(4 * d_attn * 255 * 255 - 2 * d_attn * 255 * 256 for _ in range(n_layer))
    assert masked == 2 * n_layer * d_attn * 255 * 254 == 298460160
    show('masked half computed by the file at 255 (billions)', Fr(masked, 10 ** 9), 2)
    r_prec = w32 / w64
    print(f'  float32 over float64 largest difference: {r_prec:.3g}; machine epsilons'
          f' {torch.finfo(torch.float32).eps / torch.finfo(torch.float64).eps:.3g}')
    assert 1e8 < r_prec < 1e9
    has('more than eight orders of magnitude')
    rise = rows[255][1][1] - rows[1][1][1]
    show('cached step rise from 1 to 255 (ms)', rise, 1)
    assert rows[255][1][0] > rows[1][1][2]  # the quartile ranges do not overlap
    show('time of the cached step\'s extra operations at the uncached rate (ms)',
         Fr(S_(255) - S_(1)) / rate / 10 ** 9 * 1000, 2)
    for lab, q in (('uncached', gu), ('cached', gc)):
        show(f'generation {lab} lower quartile s', q[0], 2)
        show(f'generation {lab} upper quartile s', q[2], 2)
    has(sci(pg))
    show('P2 operations per byte saved, 32-bit', Fr(4 * C, 4))
    show('P2 operations per byte saved, 16-bit', Fr(4 * C, 2))
    adj_pairs = [wilcoxon(seg[f'C{a_}'], seg[f'C{b_}']).pvalue for a_, b_ in ((64, 128), (128, 192), (192, 240))]
    print('  refill neighbours, unadjusted paired p (not registered, not on the page):', [f'{x:.2g}' for x in adj_pairs])
    if DRAFT:
        print(f'\nDRAFT: {len(missing)} of {n_checked} strings not on the page')
        for lab, s in missing:
            print('   ', lab, s)
    else:
        assert not missing, missing
        print(f'\n{n_checked} values checked against the page')


STOI = None

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--ckpt', default=DEFAULT_CKPT)
    ap.add_argument('--text', default=DEFAULT_TEXT)
    ap.add_argument('--train-gpt', default=DEFAULT_TRAIN_GPT)
    args = ap.parse_args()
    if args.run:
        run(args)
    else:
        report(args)
