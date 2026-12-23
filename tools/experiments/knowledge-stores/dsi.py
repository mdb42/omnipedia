"""A small differentiable search index (Tay et al., 2022) on Cranfield, for the library article generative-retrieval.

Module of generative-retrieval.py (and run directly to train): a pretrained T5 is fine-tuned to map an input text
(a document's first tokens, or a query) to the identifier of a Cranfield abstract, and retrieval is decoding.

    MODEL      google-t5/t5-small at revision df1b051c49625cf57a3d0d8d3863ed4d13564fe4 (60,506,624 parameters)
    QGEN       doc2query/msmarco-t5-small-v1 at revision eb04306040c87ff35caa4c87078dfd94a6b7b64e (query generator)
    ENCODER    the pinned MiniLM bi-encoder, through tools/experiments/dense/encode.py (document vectors for the
               semantic identifiers; the dense baseline)

Identifier designs (Tay et al., 2022, Section 3.2):
    atomic     one new output token per document; a ranking is one decoding step, sorted by the logits
    naive      a random integer 0..1399 per document (a permutation drawn from the run's seed), written in decimal
               and split by T5's own tokenizer
    semantic   hierarchical k-means (k = 10 branches, leaves of at most c = 10 documents) over the encoder's
               document vectors, one digit per level, each digit one token ('0'..'9', T5's pieces without the
               word-start mark)

Training data, the same for every design ("zero-shot" in Tay et al.'s sense: no Cranfield query is seen):
    indexing   each abstract's first 32 T5 tokens (title, then text) -> its identifier
    generated  QPD queries per abstract from the query generator (top-k sampling with k = 10, as Zhuang et al.
               2022 do; seeded per abstract), each -> the abstract's identifier (DSI-QG's indexing by queries)
The variant 'docs' (original DSI without generated queries) keeps only the indexing examples.

Decoding: constrained beam search over a prefix trie of the valid identifiers (each followed by the end token),
scoring a hypothesis by the sum of its tokens' log-probabilities under the full softmax (masking, not
renormalizing, as De Cao et al. 2021 do); and an exact best-first search for the top k, used to check beam search.

Needs the repository environment (PyTorch CPU, transformers, sentence-transformers, scikit-learn, ir_datasets):
c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe or the copy at C:/Users/mdelb/AppData/Local/Temp/rag-venv.
Run with PYTHONIOENCODING=utf-8 on Windows. Four torch threads.

    python dsi.py train SCHEME VARIANT SEED [SEED ...]    # e.g. train semantic qg 0 1 2; cached per run
    python dsi.py queries                                 # generate (or check) the pseudo-queries
    python dsi.py train-d0                                # the atomic index of 1,300 abstracts (forgetting test)
    python dsi.py eval SCHEME SEED [EPOCH]                # evaluate a cached run (never trains)
    DSI_THREADS=2 sets the torch threads (default 4); DSI_SAVE_AT=4,8 saves checkpoints after those epochs

Cache: <system temp>/generative-retrieval-cache/ (models/, runs/<run>.pt state dicts, about 250 MB each). Never
committed. The pseudo-queries are committed in data/generated-queries.json.gz (and regenerated only when absent).
"""
import gzip
import hashlib
import heapq
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'
DENSE = HERE.parent / 'dense'
if str(DENSE) not in sys.path:
    sys.path.insert(0, str(DENSE))
CACHE = Path(tempfile.gettempdir()) / 'generative-retrieval-cache'
THREADS = int(os.environ.get('DSI_THREADS', '4'))   # evaluation may run with fewer beside training

T5 = {'repo': 'google-t5/t5-small', 'revision': 'df1b051c49625cf57a3d0d8d3863ed4d13564fe4',
      'files': ['config.json', 'generation_config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json'],
      'weights': 'model.safetensors'}
QGEN = {'repo': 'doc2query/msmarco-t5-small-v1', 'revision': 'eb04306040c87ff35caa4c87078dfd94a6b7b64e',
        'files': ['config.json', 'pytorch_model.bin', 'tokenizer.json', 'tokenizer_config.json',
                  'special_tokens_map.json', 'spiece.model'],
        'weights': 'pytorch_model.bin'}

DOC_LEN = 32          # Tay et al.: direct indexing with L = 32
QUERY_LEN = 32        # Zhuang et al.: inputs of at most 32 tokens
QPD = 5               # generated queries per abstract
QGEN_IN = 320         # the generator's card: inputs truncated to 320 word pieces
QGEN_TOPK = 10
QGEN_SEED = 20261122
K_BRANCH, C_LEAF = 10, 10
CONFIG = {'epochs': 12, 'batch': 64, 'lr': 1e-3, 'warmup': 200, 'weight_decay': 0.0}
DIGITS = '0123456789'

_log = lambda *a: print(*a, file=sys.stderr, flush=True)


# ---- models ---------------------------------------------------------------------------------------------
def model_dir(spec):
    from huggingface_hub import snapshot_download
    kw = dict(repo_id=spec['repo'], revision=spec['revision'], allow_patterns=spec['files'],
              cache_dir=str(CACHE / 'models'), token=False)
    try:
        p = snapshot_download(local_files_only=True, **kw)
        if not (Path(p) / spec['weights']).exists():
            raise FileNotFoundError(p)
    except Exception:
        _log(f'dsi: downloading {spec["repo"]}@{spec["revision"][:12]}')
        p = snapshot_download(**kw)
    return p


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


_tok = None


def tokenizer():
    global _tok
    if _tok is None:
        from transformers import AutoTokenizer
        _tok = AutoTokenizer.from_pretrained(model_dir(T5))
    return _tok


def base_model():
    import torch
    torch.set_num_threads(THREADS)
    from transformers import T5ForConditionalGeneration
    return T5ForConditionalGeneration.from_pretrained(model_dir(T5))


# ---- the collection -------------------------------------------------------------------------------------
_c = None


def corpus():
    """Cranfield as tools/experiments/dense reads it: doc_ids '1'..'1400', doc_texts (title + ' ' + text)."""
    global _c
    if _c is None:
        import encode
        _c = encode.cranfield_texts()
    return _c


def doc_inputs():
    """Each abstract's first DOC_LEN T5 tokens (without the end token), as token-id lists."""
    tok = tokenizer()
    return [tok(t, add_special_tokens=False).input_ids[:DOC_LEN] for t in corpus()['doc_texts']]


QFILE = DATA / 'generated-queries.json.gz'


def generated_queries():
    """{doc_id: [QPD queries]} from the pinned generator, top-k sampling (k = 10), seed QGEN_SEED + document
    index. Read from data/ when present; generating all 7,000 takes some minutes on the CPU."""
    if QFILE.exists():
        d = json.loads(gzip.decompress(QFILE.read_bytes()).decode('utf-8'))
        assert d['qgen'] == QGEN['revision'] and d['per_doc'] == QPD
        return d['queries']
    import torch
    torch.set_num_threads(THREADS)
    from transformers import AutoTokenizer, T5ForConditionalGeneration
    p = model_dir(QGEN)
    qt = AutoTokenizer.from_pretrained(p)
    qm = T5ForConditionalGeneration.from_pretrained(p).eval()
    c = corpus()
    out = {}
    t0 = time.perf_counter()
    for i, (did, text) in enumerate(zip(c['doc_ids'], c['doc_texts'])):
        enc = qt(text, return_tensors='pt', truncation=True, max_length=QGEN_IN)
        torch.manual_seed(QGEN_SEED + i)
        with torch.no_grad():
            g = qm.generate(**enc, do_sample=True, top_k=QGEN_TOPK, max_length=64, num_return_sequences=QPD)
        out[did] = [qt.decode(x, skip_special_tokens=True).strip() for x in g]
        if i % 200 == 0:
            _log(f'dsi: queries for {i + 1} abstracts, {time.perf_counter() - t0:.0f} s')
    DATA.mkdir(exist_ok=True)
    blob = json.dumps({'qgen': QGEN['revision'], 'per_doc': QPD, 'top_k': QGEN_TOPK, 'seed': QGEN_SEED,
                       'weights_sha256': sha256(Path(p) / QGEN['weights']), 'queries': out},
                      ensure_ascii=False, sort_keys=True).encode('utf-8')
    QFILE.write_bytes(gzip.compress(blob, mtime=0))
    return out


# ---- identifiers ----------------------------------------------------------------------------------------
def hierarchical_kmeans(X, idx, k=K_BRANCH, c=C_LEAF, seed=0, prefix=()):
    """Tay et al.'s Algorithm 1: cluster into k groups; a group of more than c documents is clustered again,
    otherwise its members get the digits 0..size-1 in index order. Returns {row index: tuple of digits}."""
    from sklearn.cluster import KMeans
    out = {}
    if len(idx) <= c:
        for j, i in enumerate(sorted(idx)):
            out[i] = prefix + (j,)
        return out
    lab = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(X[idx])
    assert len(set(lab.tolist())) >= 2, 'a split produced a single cluster (Proposition 3 needs at least two)'
    for g in range(k):
        members = [i for i, l in zip(idx, lab) if l == g]
        if members:
            out.update(hierarchical_kmeans(X, members, k, c, seed, prefix + (g,)))
    return out


def identifiers(scheme, seed, doc_ids=None):
    """{doc_id: target token ids, end token included for the string designs} and, for 'atomic', the token
    ids are new rows 32128 + position. doc_ids defaults to all 1,400."""
    tok = tokenizer()
    allids = corpus()['doc_ids']
    doc_ids = list(doc_ids or allids)
    if scheme == 'atomic':
        return {d: [ATOMIC_BASE + allids.index(d)] for d in doc_ids}, None
    if scheme == 'naive':
        perm = np.random.default_rng(seed).permutation(len(allids))
        strings = {d: str(int(perm[allids.index(d)])) for d in doc_ids}
        return {d: tok(s, add_special_tokens=False).input_ids + [tok.eos_token_id] for d, s in strings.items()}, strings
    if scheme == 'semantic':
        import encode
        X = encode.cranfield_vectors()['docs']
        rows = [allids.index(d) for d in doc_ids]
        paths = hierarchical_kmeans(X, rows, seed=seed)
        digit = [tok.convert_tokens_to_ids(ch) for ch in DIGITS]
        strings = {allids[r]: ''.join(str(x) for x in paths[r]) for r in rows}
        return {d: [digit[int(ch)] for ch in s] + [tok.eos_token_id] for d, s in strings.items()}, strings
    raise ValueError(scheme)


ATOMIC_BASE = 32128   # t5-small's embedding rows (the tokenizer has 32,100 tokens; the matrix is padded)


class Trie:
    """Prefix tree of token sequences; node = dict token -> child; a leaf is reached through the end token
    and stores the document id."""

    def __init__(self, seqs):
        self.root = {}
        self.nodes = 1
        for doc, seq in seqs.items():
            node = self.root
            for t in seq[:-1]:
                if t not in node:
                    node[t] = {}
                    self.nodes += 1
                node = node[t]
            assert seq[-1] not in node, f'duplicate identifier for {doc}'
            node[seq[-1]] = doc            # the end token's child is the document itself
            self.nodes += 1

    def children(self, prefix):
        node = self.root
        for t in prefix:
            node = node[t]
        return node


# ---- training -------------------------------------------------------------------------------------------
def examples(scheme, variant, seed, doc_ids=None, targets=None):
    """[(input token ids, target token ids, kind)] for the run."""
    tok = tokenizer()
    c = corpus()
    targets = targets or identifiers(scheme, seed, doc_ids)[0]
    di = doc_inputs()
    rows = {d: i for i, d in enumerate(c['doc_ids'])}
    ex = []
    for d in targets:
        ex.append((di[rows[d]] + [tok.eos_token_id], targets[d], 'doc'))
    if variant == 'qg':
        gq = generated_queries()
        for d in targets:
            for q in gq[d]:
                ex.append((tok(q, add_special_tokens=False).input_ids[:QUERY_LEN] + [tok.eos_token_id], targets[d], 'gen'))
    return ex


def batches(ex, batch, rng):
    """Shuffled batches of similar input length (length buckets of 50 batches), in shuffled order."""
    order = rng.permutation(len(ex)).tolist()
    out = []
    span = batch * 50
    for s in range(0, len(order), span):
        chunk = sorted(order[s:s + span], key=lambda i: len(ex[i][0]))
        out += [chunk[j:j + batch] for j in range(0, len(chunk), batch)]
    rng.shuffle(out)
    return out


def collate(ex, ids):
    import torch
    L = max(len(ex[i][0]) for i in ids)
    T = max(len(ex[i][1]) for i in ids)
    x = torch.zeros((len(ids), L), dtype=torch.long)
    m = torch.zeros((len(ids), L), dtype=torch.long)
    y = torch.full((len(ids), T), -100, dtype=torch.long)
    for r, i in enumerate(ids):
        a, b = ex[i][0], ex[i][1]
        x[r, :len(a)] = torch.tensor(a)
        m[r, :len(a)] = 1
        y[r, :len(b)] = torch.tensor(b)
    return x, m, y


def run_name(scheme, variant, seed, tag=''):
    h = hashlib.sha256(json.dumps([CONFIG, QPD, DOC_LEN, QUERY_LEN, K_BRANCH, C_LEAF, T5['revision']],
                                  sort_keys=True).encode()).hexdigest()[:8]
    return f'{scheme}-{variant}{tag}-{h}-seed{seed}'


def new_model(scheme, n_atomic):
    m = base_model()
    if scheme == 'atomic':
        import torch
        torch.manual_seed(12345)
        m.resize_token_embeddings(ATOMIC_BASE + n_atomic, mean_resizing=False)
    return m


def fit(m, ex, seed, epochs, lr, log_every=50, name='', save_at=(), save_path=None):
    """AdamW, linear warm-up then linear decay to 0, batch CONFIG['batch']. Returns per-epoch mean losses."""
    import torch
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=CONFIG['weight_decay'])
    nb = math.ceil(len(ex) / CONFIG['batch'])
    total = nb * epochs
    warm = min(CONFIG['warmup'], total // 10)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else max(0.0, (total - s) / max(1, total - warm)))
    m.train()
    losses = []
    t0 = time.perf_counter()
    step = 0
    for ep in range(epochs):
        tot = []
        for ids in batches(ex, CONFIG['batch'], rng):
            x, msk, y = collate(ex, ids)
            loss = m(input_ids=x, attention_mask=msk, labels=y).loss
            loss.backward()
            opt.step()
            sched.step()
            opt.zero_grad()
            tot.append(float(loss))
            step += 1
            if step % log_every == 0:
                _log(f'{name}: epoch {ep + 1} step {step}/{total} loss {np.mean(tot[-log_every:]):.4f} '
                     f'{time.perf_counter() - t0:.0f} s')
        losses.append(math.fsum(tot) / len(tot))
        if save_path is not None and (ep + 1) in save_at and (ep + 1) < epochs:
            import torch as _t
            _t.save({'state': m.state_dict(), 'info': {'epoch': ep + 1, 'losses': list(losses)}},
                    save_path.with_name(save_path.stem + f'-ep{ep + 1}.pt'))
    m.eval()
    return losses, time.perf_counter() - t0


def train(scheme, variant, seed, doc_ids=None, tag='', epochs=None, save_at=()):
    """Train (or load from the cache) one run. Returns (model, targets, strings, info)."""
    import torch
    torch.set_num_threads(THREADS)
    name = run_name(scheme, variant, seed, tag)
    path = CACHE / 'runs' / f'{name}.pt'
    targets, strings = identifiers(scheme, seed, doc_ids)
    n_atomic = len(corpus()['doc_ids'])
    m = new_model(scheme, n_atomic)
    if path.exists():
        blob = torch.load(path, map_location='cpu', weights_only=False)
        m.load_state_dict(blob['state'])
        m.eval()
        return m, targets, strings, blob['info']
    ex = examples(scheme, variant, seed, doc_ids, targets)
    _log(f'{name}: {len(ex)} examples')
    path.parent.mkdir(parents=True, exist_ok=True)
    losses, secs = fit(m, ex, seed, epochs or CONFIG['epochs'], CONFIG['lr'], name=name,
                       save_at=save_at, save_path=path)
    info = {'name': name, 'examples': len(ex), 'losses': losses, 'seconds': secs, 'threads': THREADS}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    torch.save({'state': m.state_dict(), 'info': info}, tmp)
    os.replace(tmp, path)
    return m, targets, strings, info


# ---- decoding -------------------------------------------------------------------------------------------
def encode_inputs(m, texts_or_ids):
    import torch
    tok = tokenizer()
    ids = [t if isinstance(t, list) else tok(t, add_special_tokens=False).input_ids[:QUERY_LEN] + [tok.eos_token_id]
           for t in texts_or_ids]
    L = max(len(a) for a in ids)
    x = torch.zeros((len(ids), L), dtype=torch.long)
    msk = torch.zeros((len(ids), L), dtype=torch.long)
    for r, a in enumerate(ids):
        x[r, :len(a)] = torch.tensor(a)
        msk[r, :len(a)] = 1
    with torch.no_grad():
        h = m.encoder(input_ids=x, attention_mask=msk).last_hidden_state
    return h, msk


def next_logprobs(m, h, msk, rows, prefixes):
    """log p(next token | input row, prefix) under the full softmax, for each (row, prefix) pair."""
    import torch
    t = len(prefixes[0])
    dec = torch.zeros((len(rows), t + 1), dtype=torch.long)       # decoder start token = pad = 0
    for r, p in enumerate(prefixes):
        if t:
            dec[r, 1:] = torch.tensor(p)
    idx = torch.tensor(rows)
    with torch.no_grad():
        out = m(encoder_outputs=(h[idx],), attention_mask=msk[idx], decoder_input_ids=dec)
        return torch.log_softmax(out.logits[:, -1, :].float(), dim=-1)


def atomic_rank(m, inputs, doc_ids, batch=64):
    """Every document ranked by its token's logit at the first decoding step (ties to the smaller row)."""
    import torch
    out = []
    for s in range(0, len(inputs), batch):
        h, msk = encode_inputs(m, inputs[s:s + batch])
        lp = next_logprobs(m, h, msk, list(range(h.shape[0])), [()] * h.shape[0])
        sc = lp[:, ATOMIC_BASE:ATOMIC_BASE + len(doc_ids)].numpy()
        for row in sc:
            order = np.argsort(-row, kind='stable')
            out.append([(doc_ids[i], float(row[i])) for i in order])
    return out


def beam_search(m, inputs, trie, beam, batch=32):
    """Constrained beam search. For each input: the finished hypotheses, best first, as (doc_id, log-prob).
    At each step every unfinished hypothesis is extended by each child of its trie node; finished hypotheses
    (those that took the end token) stay in the pool with their score; the best `beam` of the pool are kept;
    the search stops when all kept hypotheses are finished. Ties break on the token sequence."""
    results = []
    for s in range(0, len(inputs), batch):
        h, msk = encode_inputs(m, inputs[s:s + batch])
        n = h.shape[0]
        pools = [[(0.0, (), None)] for _ in range(n)]          # (score, prefix, doc or None)
        while True:
            live = [(q, p) for q in range(n) for (sc, p, d) in pools[q] if d is None]
            if not live:
                break
            lp = next_logprobs(m, h, msk, [q for q, _ in live], [p for _, p in live])
            base = {(q, p): sc for q in range(n) for (sc, p, d) in pools[q] if d is None}
            new = [[x for x in pools[q] if x[2] is not None] for q in range(n)]
            for r, (q, p) in enumerate(live):
                node = trie.children(p)
                row = lp[r]
                for t, child in node.items():
                    sc = base[(q, p)] + float(row[t])
                    new[q].append((sc, p + (t,), child if isinstance(child, str) else None))
            pools = [sorted(c, key=lambda x: (-x[0], x[1]))[:beam] for c in new]
        for q in range(n):
            results.append([(d, sc) for sc, p, d in pools[q]])
    return results


def best_first(m, inp, trie, k, max_pops=5000):
    """Exact top-k identifiers by best-first search: a prefix's log-probability bounds every completion of it
    from above (adding a token adds a log-probability <= 0), so the first k completed hypotheses popped from
    a max-heap are the k most probable valid identifiers. Returns (list of (doc_id, log-prob), pops)."""
    h, msk = encode_inputs(m, [inp])
    heap = [(0.0, (), '')]                 # (minus log-probability, prefix, document id or '' if unfinished)
    out, pops = [], 0
    while heap and len(out) < k and pops < max_pops:
        negsc, p, doc = heapq.heappop(heap)
        if doc:
            out.append((doc, -negsc))
            continue
        pops += 1
        row = next_logprobs(m, h, msk, [0], [p])[0]
        for t, child in trie.children(p).items():
            heapq.heappush(heap, (negsc - float(row[t]), p + (t,), child if isinstance(child, str) else ''))
    return out, pops


# ---- evaluation on the 225 Cranfield queries -------------------------------------------------------------
ECACHE = CACHE / 'evals'


def evaluate(m, scheme, targets, key, beam=20):
    """Rankings of the 225 queries (top `beam`), their scores, and the indexing accuracy of every document in
    `targets` (its own first tokens decode to its identifier at rank 1; beam 10 for string identifiers).
    Cached as JSON in ECACHE under `key`."""
    path = ECACHE / f'{key}.json'
    if path.exists():
        return json.loads(path.read_text())
    import encode
    t0 = time.perf_counter()
    ct = encode.cranfield_texts()
    qids = sorted(ct['query_ids'], key=int)
    qtext = dict(zip(ct['query_ids'], ct['query_texts']))
    doc_ids = corpus()['doc_ids']
    qs = [qtext[q] for q in qids]
    ins = [a + [tokenizer().eos_token_id] for a in doc_inputs()]
    own = [d for d in doc_ids if d in targets]
    rows = [doc_ids.index(d) for d in own]
    if scheme == 'atomic':
        ranked = atomic_rank(m, qs, doc_ids)
        runs = {q: [d for d, _ in r[:beam]] for q, r in zip(qids, ranked)}
        scores = {q: [s for _, s in r[:beam]] for q, r in zip(qids, ranked)}
        top = atomic_rank(m, [ins[i] for i in rows], doc_ids)
    else:
        trie = Trie(targets)
        res = beam_search(m, qs, trie, beam)
        runs = {q: [d for d, _ in r] for q, r in zip(qids, res)}
        scores = {q: [s for _, s in r] for q, r in zip(qids, res)}
        top = beam_search(m, [ins[i] for i in rows], trie, 10)
    acc = {d: float(t[0][0] == d) for d, t in zip(own, top)}
    out = {'runs': runs, 'scores': scores, 'indexing': acc, 'seconds': time.perf_counter() - t0}
    ECACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    _log(f'evaluated {key} in {out["seconds"]:.0f} s')
    return out


def load_run(scheme, variant, seed, tag='', epoch=None):
    """A trained run from the cache, or None if it has not been trained (never trains)."""
    import torch
    torch.set_num_threads(THREADS)
    name = run_name(scheme, variant, seed, tag)
    p = CACHE / 'runs' / (f'{name}-ep{epoch}.pt' if epoch else f'{name}.pt')
    if not p.exists():
        return None, name
    m = new_model(scheme, len(corpus()['doc_ids']))
    m.load_state_dict(torch.load(p, map_location='cpu', weights_only=False)['state'])
    m.eval()
    return m, name + (f'-ep{epoch}' if epoch else '')


def split_new(n_new=100, seed=0):
    """(D0, D1): n_new abstracts drawn at random (NumPy seed `seed`) to be added later, and the rest."""
    ids = corpus()['doc_ids']
    rows = sorted(np.random.default_rng(seed).choice(len(ids), n_new, replace=False).tolist())
    d1 = [ids[i] for i in rows]
    s1 = set(d1)
    return [d for d in ids if d not in s1], d1


if __name__ == '__main__':
    if sys.argv[1] == 'queries':
        q = generated_queries()
        print(len(q), sum(len(v) for v in q.values()))
    elif sys.argv[1] == 'eval':           # eval SCHEME SEED [EPOCH]: evaluate a cached run, without training
        ep = int(sys.argv[4]) if len(sys.argv) > 4 else None
        m, key = load_run(sys.argv[2], 'qg', int(sys.argv[3]), epoch=ep)
        if m is not None:
            ev = evaluate(m, sys.argv[2], identifiers(sys.argv[2], int(sys.argv[3]))[0], key)
            print(key, 'indexing', sum(ev['indexing'].values()) / len(ev['indexing']))
    elif sys.argv[1] == 'train-d0':
        d0, _ = split_new()
        _, _, _, info = train('atomic', 'qg', 0, doc_ids=d0, tag='-d0')
        print(json.dumps(info))
    elif sys.argv[1] == 'train':
        scheme, variant = sys.argv[2], sys.argv[3]
        for seed in map(int, sys.argv[4:]):
            _, _, _, info = train(scheme, variant, seed, save_at=tuple(int(x) for x in
                                                              os.environ.get('DSI_SAVE_AT', '').split(',') if x))
            print(json.dumps({k: v for k, v in info.items()}))
