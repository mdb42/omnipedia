"""Shared cross-encoder module of the experiments for the part Neural Ranking and Hybrid Retrieval.

One small pretrained cross-encoder, pinned by name, revision and weights hash, run on the CPU. It is the
same checkpoint that the part Text Embeddings and Dense Retrieval used as a distillation teacher
(tools/experiments/dense/hard-negatives-and-distillation.py), so the two parts agree on what "the cross-encoder" is:

    MODEL      cross-encoder/ms-marco-MiniLM-L6-v2
    REVISION   233902d25c440f23af6f7d6e94d2946bac0bee0a
    WEIGHTS    model.safetensors, SHA-256 821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae
    ARCH       BertForSequenceClassification: 6 blocks, hidden width 384, 12 heads, feed-forward 1536,
               one output (a logit); input [CLS] query [SEP] passage [SEP], at most 512 word pieces

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: PyTorch CPU,
sentence-transformers, ir_datasets). Run any script from its own folder or put this folder on sys.path:

    import xenc
    s = xenc.score([(query_text, passage_text), ...])   # float64 array of logits, cached per pair
    xenc.n_tokens(query_text, passage_text)              # word pieces of the joined input, before truncation
    xenc.model()                                         # the sentence_transformers CrossEncoder itself
    xenc.timing(pairs)                                   # seconds per pair for a fresh (uncached) scoring run

Scores are the raw logit of the classification head (the model's default activation is the identity);
sigma(score) = 1 / (1 + exp(-score)) reads it as a probability of relevance. Texts longer than 512 word
pieces are truncated from the end of the passage (the tokenizer's 'longest_first' rule takes tokens from
the longer of the two texts, which is the passage for every pair in these experiments).

Cache. <system temp>/dense-retrieval-cache/xenc/scores-<rev12>.sqlite, one row per (max_len, query,
passage), keyed by a SHA-256 of the three. The first computation of a pair is kept, so later runs read the
same float even though batching with padding can move a logit in the sixth decimal. Safe for two processes
at once (SQLite with a busy timeout). The model files are in the cache of tools/experiments/dense (encode.CACHE / 'models').
Downloads send no token and no identifying header (token=False, telemetry off).
"""
import hashlib
import os
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DENSE = HERE.parent / 'dense'
if str(DENSE) not in sys.path:
    sys.path.insert(0, str(DENSE))
import encode  # noqa: E402  (tools/experiments/dense/encode.py: cache folder, Cranfield and site texts)

MODEL = 'cross-encoder/ms-marco-MiniLM-L6-v2'
REVISION = '233902d25c440f23af6f7d6e94d2946bac0bee0a'
WEIGHTS_SHA256 = '821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae'
MAX_LEN = 512
THREADS = 4
BATCH = 32
FILES = ['config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json',
         'special_tokens_map.json', 'vocab.txt']
CACHE = encode.CACHE / 'xenc'
DB = CACHE / f'scores-{REVISION[:12]}.sqlite'

_model = None
_log = lambda *a: print(*a, file=sys.stderr, flush=True)


def model_dir():
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    from huggingface_hub import snapshot_download
    kw = dict(repo_id=MODEL, revision=REVISION, allow_patterns=FILES, cache_dir=str(encode.CACHE / 'models'), token=False)
    try:
        path = snapshot_download(local_files_only=True, **kw)
        if not (Path(path) / 'model.safetensors').exists():
            raise FileNotFoundError(path)
    except Exception:
        _log(f'xenc: downloading {MODEL}@{REVISION[:12]}')
        path = snapshot_download(**kw)
    got = hashlib.sha256((Path(path) / 'model.safetensors').read_bytes()).hexdigest()
    if got != WEIGHTS_SHA256:
        raise RuntimeError(f'{MODEL}: weights SHA-256 {got} does not match {WEIGHTS_SHA256}')
    return path


def model():
    global _model
    if _model is None:
        import torch
        torch.set_num_threads(THREADS)
        os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
        from sentence_transformers import CrossEncoder
        _model = CrossEncoder(model_dir(), device='cpu', max_length=MAX_LEN, activation_fn=torch.nn.Identity())
        _model.model.eval()
    return _model


def _tokenizer():
    return model().tokenizer


def n_tokens(query, passage):
    """Word pieces of [CLS] query [SEP] passage [SEP], before any truncation."""
    return len(_tokenizer()(query, passage, truncation=False)['input_ids'])


def _key(query, passage, max_len):
    h = hashlib.sha256()
    for part in (str(max_len), query, passage):
        b = part.encode('utf-8')
        h.update(len(b).to_bytes(8, 'little'))
        h.update(b)
    return h.hexdigest()[:32]


def _db():
    CACHE.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB), timeout=120)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('CREATE TABLE IF NOT EXISTS s (k TEXT PRIMARY KEY, v REAL)')
    return con


def cached(pairs, max_len=MAX_LEN):
    """{index: score} for the pairs already in the cache (no model needed)."""
    keys = [_key(q, p, max_len) for q, p in pairs]
    con = _db()
    found = {}
    for i in range(0, len(keys), 900):
        chunk = keys[i:i + 900]
        rows = con.execute(f'SELECT k, v FROM s WHERE k IN ({",".join("?" * len(chunk))})', chunk).fetchall()
        found.update(rows)
    con.close()
    return {i: found[k] for i, k in enumerate(keys) if k in found}


def score(pairs, max_len=MAX_LEN, batch_size=BATCH, progress=True):
    """Logits for (query text, passage text) pairs, float64, in the order given; computed only for pairs not
    yet in the cache, in chunks of 512 pairs that are committed as they finish (an interrupted run resumes)."""
    pairs = [(str(q), str(p)) for q, p in pairs]
    out = np.full(len(pairs), np.nan)
    have = cached(pairs, max_len)
    for i, v in have.items():
        out[i] = v
    todo = [i for i in range(len(pairs)) if i not in have]
    if todo:
        m = model()
        m.max_length = max_len
        uniq = {}
        for i in todo:
            uniq.setdefault(pairs[i], []).append(i)
        items = list(uniq.items())
        t0 = time.perf_counter()
        done = 0
        for c in range(0, len(items), 512):
            chunk = items[c:c + 512]
            s = np.asarray(m.predict([pq for pq, _ in chunk], batch_size=batch_size, show_progress_bar=False),
                           dtype=np.float64).reshape(-1)
            con = _db()
            con.executemany('INSERT OR IGNORE INTO s VALUES (?, ?)',
                            [(_key(q, p, max_len), float(v)) for ((q, p), _), v in zip(chunk, s)])
            con.commit()
            con.close()
            for (_, idx), v in zip(chunk, s):
                out[idx] = v
            done += len(chunk)
            if progress:
                el = time.perf_counter() - t0
                _log(f'xenc: {done:,} / {len(items):,} new pairs, {el:.0f} s ({done / el:.1f} pairs/s)')
        # reread so that a pair another process stored first gets that process's value
        for i, v in cached(pairs, max_len).items():
            out[i] = v
    assert not np.isnan(out).any()
    return out


def timing(pairs, batch_size=BATCH, max_len=MAX_LEN):
    """Seconds per pair to score these pairs afresh (no cache), single process, THREADS threads."""
    m = model()
    m.max_length = max_len
    m.predict(pairs[:batch_size], batch_size=batch_size, show_progress_bar=False)   # warm-up
    t0 = time.perf_counter()
    m.predict(list(pairs), batch_size=batch_size, show_progress_bar=False)
    return (time.perf_counter() - t0) / len(pairs)


def sigma(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=np.float64)))


if __name__ == '__main__':
    print('weights', hashlib.sha256((Path(model_dir()) / 'model.safetensors').read_bytes()).hexdigest())
    m = model()
    n = sum(p.numel() for p in m.model.parameters())
    print('parameters', n)
    print(score([('what is panel flutter', 'panel flutter is a self-excited oscillation of a thin plate in a flow'),
                 ('what is panel flutter', 'the boundary layer on a flat plate')], progress=False))
