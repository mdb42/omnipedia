"""A toy contrastive training run, for the article contrastive-training-for-retrieval.

What is trained. The six-layer MiniLM checkpoint that has had no sentence training
(nreimers/MiniLM-L6-H384-uncased at revision 3276f0fac9d818781d7a1327b3ff818fc4e643c0: the starting point
of the unit's pinned encoder), all of its weights, end to end, with mean pooling, length normalization and
the in-batch contrastive loss of the article: cross-entropy over cosine / tau, positives on the diagonal.

On what. (title, body) pairs made from the Cranfield abstracts: the title is the "query", the abstract
without its title is the "passage". 1,392 of the 1,400 abstracts give a pair (title of at least 3 words,
body of at least 20). No Cranfield query and no relevance judgment is used in training.

How it is scored. The trained network embeds the 1,400 abstracts (title and text, as everywhere in the
unit) and Cranfield's 225 queries, and abstracts are ranked by cosine: nDCG@10 and recall@100 over all 225
queries, with the unit's metric functions (siteruns.py).

Scale. This is a laptop-processor experiment and is sized to match: batches of 16 pairs, 20 steps (320
pairs seen, less than a quarter of the pairs), titles cut at 32 word pieces and bodies at 64 in training,
abstracts and queries cut at 64 word pieces at evaluation, AdamW at a learning rate of 5e-5, dropout as the
checkpoint configures it. Three conditions, 30 seeds each (seeds 0 to 29; a seed fixes the batches drawn,
the same in all three conditions, and PyTorch's generator, which drives dropout):

    all    tau = 0.05, every other passage of the batch is a negative (15 negatives per query)
    one    tau = 0.05, one negative per query, drawn at random from the other passages of the batch
    tau1   tau = 1,    15 negatives per query

A run takes one to two minutes on four threads of a busy machine, so the 90 runs take about two hours.
Each finished run is appended to data/toytrain.json (small, committed), and results() reads that file, so
the article's script does not retrain. To retrain from nothing, delete data/toytrain.json and run

    python toytrain.py                  # trains every missing run
    python toytrain.py --max-runs 20    # or a slice at a time
    python toytrain.py --reverse        # a second process, working from the last seed down

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe). Run from this
directory. The checkpoint is downloaded on first use (no token, no telemetry) into the unit's cache.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode  # noqa: E402
import siteruns as R  # noqa: E402

UNTUNED = {'model': 'nreimers/MiniLM-L6-H384-uncased', 'revision': '3276f0fac9d818781d7a1327b3ff818fc4e643c0',
           'dim': 384, 'max_len': 256, 'query_prefix': '', 'weights_file': 'pytorch_model.bin',
           'weights_sha256': 'ab5048f3effe06bccb318ee923df90cba4e918b309a0ac6b00c654ede0768b87',
           'files': ['config.json', 'pytorch_model.bin', 'special_tokens_map.json', 'tokenizer_config.json',
                     'vocab.txt']}
RESULTS = HERE / 'data' / 'toytrain.json'
BATCH, STEPS, LR = 16, 20, 5e-5
LEN_TITLE, LEN_BODY, LEN_EVAL = 32, 64, 64
SEEDS = list(range(30))
CONDITIONS = {'all': {'tau': 0.05, 'negatives': None}, 'one': {'tau': 0.05, 'negatives': 1},
              'tau1': {'tau': 1.0, 'negatives': None}}
CONFIG = {'batch': BATCH, 'steps': STEPS, 'lr': LR, 'len_title': LEN_TITLE, 'len_body': LEN_BODY,
          'len_eval': LEN_EVAL, 'model': UNTUNED['model'], 'revision': UNTUNED['revision']}

_state = {}


def setup():
    if _state:
        return _state
    import ir_datasets
    import torch
    from transformers import AutoTokenizer
    torch.set_num_threads(encode.THREADS)
    pairs = []
    for d in ir_datasets.load('cranfield').docs_iter():
        title, text = d.title.strip(), d.text.strip()
        body = text[len(title):].strip() if text.startswith(title) else text
        if len(title.split()) >= 3 and len(body.split()) >= 20:
            pairs.append((title, body))
    C = R.cran()
    _state.update(torch=torch, pairs=pairs, C=C, qids=sorted(C.queries, key=int), ct=encode.cranfield_texts(),
                  path=encode.model_dir(UNTUNED))
    _state['tok'] = AutoTokenizer.from_pretrained(_state['path'])
    return _state


def embed(mdl, texts, max_len, grad=False):
    """Mean-pooled (padding masked), length-normalized vectors of the texts, as a tensor."""
    st = setup()
    torch = st['torch']
    e = st['tok'](texts, padding=True, truncation=True, max_length=max_len, return_tensors='pt')
    with torch.set_grad_enabled(grad):
        h = mdl(**e).last_hidden_state
    m = e['attention_mask'].unsqueeze(-1).to(h.dtype)
    return torch.nn.functional.normalize((h * m).sum(1) / m.sum(1), dim=1)


def evaluate(mdl):
    """(nDCG@10, recall@100) over the 225 Cranfield queries, abstracts ranked by cosine."""
    st = setup()
    ct, C = st['ct'], st['C']
    mdl.eval()
    order = sorted(range(len(ct['doc_texts'])), key=lambda i: -len(ct['doc_texts'][i]))
    D = np.zeros((len(order), UNTUNED['dim']), dtype=np.float32)
    for a in range(0, len(order), 64):
        idx = order[a:a + 64]
        D[idx] = embed(mdl, [ct['doc_texts'][i] for i in idx], LEN_EVAL).numpy()
    Q = embed(mdl, ct['query_texts'], LEN_EVAL).numpy()
    qrow = {q: i for i, q in enumerate(ct['query_ids'])}
    nd, rc = [], []
    for q in st['qids']:
        rank = [ct['doc_ids'][i] for i in np.argsort(-(D @ Q[qrow[q]]), kind='stable')[:1000]]
        nd.append(R.ndcg_cran(rank, C.qrels[q], 10))
        rc.append(R.recall_cran(rank, C.qrels[q], 100))
    return R.fmean(nd), R.fmean(rc)


def fresh_model():
    from transformers import AutoModel
    return AutoModel.from_pretrained(setup()['path'])


def train(seed, tau, negatives):
    """One run. Returns its record: losses at the first step and averaged over the last five, and the scores."""
    st = setup()
    torch, pairs = st['torch'], st['pairs']
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)                    # draws the batches: the same in every condition
    rng_mask = np.random.default_rng(10_000 + seed)      # draws which negatives are kept
    mdl = fresh_model()
    mdl.train()
    opt = torch.optim.AdamW(mdl.parameters(), lr=LR)
    losses = []
    t0 = time.perf_counter()
    for _ in range(STEPS):
        idx = rng.choice(len(pairs), size=BATCH, replace=False)
        q = embed(mdl, [pairs[i][0] for i in idx], LEN_TITLE, grad=True)
        p = embed(mdl, [pairs[i][1] for i in idx], LEN_BODY, grad=True)
        S = q @ p.T / tau
        if negatives is not None:                        # keep the positive and `negatives` other columns per row
            mask = torch.full((BATCH, BATCH), float('-inf'))
            for i in range(BATCH):
                keep = rng_mask.choice([j for j in range(BATCH) if j != i], size=negatives, replace=False)
                mask[i, keep] = 0.0
                mask[i, i] = 0.0
            S = S + mask
        loss = torch.nn.functional.cross_entropy(S, torch.arange(BATCH))
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(float(loss.detach()))
    t_train = time.perf_counter() - t0
    nd, rc = evaluate(mdl)
    return {'seed': seed, 'loss_first': losses[0], 'loss_last5': R.fmean(losses[-5:]), 'ndcg10': nd, 'r100': rc,
            'seconds': round(t_train, 1)}


def load():
    if RESULTS.exists():
        data = json.loads(RESULTS.read_text(encoding='utf-8'))
        if data.get('config') == CONFIG:
            return data
    return {'config': CONFIG, 'pairs': None, 'baseline': None, 'runs': {c: [] for c in CONDITIONS}}


def save(data):
    RESULTS.parent.mkdir(exist_ok=True)
    tmp = RESULTS.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=0), encoding='utf-8')
    os.replace(tmp, RESULTS)


def missing(data):
    return [(c, s) for s in SEEDS for c in CONDITIONS if s not in {r['seed'] for r in data['runs'][c]}]


def run(max_runs=None, reverse=False):
    data = load()
    if data['baseline'] is None:
        st = setup()
        nd, rc = evaluate(fresh_model())
        data['baseline'] = {'ndcg10': nd, 'r100': rc}
        data['pairs'] = len(st['pairs'])
        save(data)
        print(f'baseline (no training): nDCG@10 {nd:.4f}, recall@100 {rc:.4f}; {len(st["pairs"])} pairs', flush=True)
    todo = (missing(data)[::-1] if reverse else missing(data))[:max_runs]
    for c, s in todo:
        if s in {r['seed'] for r in load()['runs'][c]}:     # finished meanwhile by another process
            continue
        rec = train(s, **CONDITIONS[c])
        data = load()                                       # another process may have added runs meanwhile
        if s not in {r['seed'] for r in data['runs'][c]}:
            data['runs'][c].append(rec)
            data['runs'][c].sort(key=lambda r: r['seed'])
            save(data)
        print(f'{c:5s} seed {s:2d}: loss {rec["loss_first"]:.3f} -> {rec["loss_last5"]:.3f}, nDCG@10 {rec["ndcg10"]:.4f}, '
              f'recall@100 {rec["r100"]:.4f}, {rec["seconds"]} s', flush=True)
    return data


def results():
    """The finished experiment (training whatever is missing first)."""
    data = load()
    if data['baseline'] is None or missing(data):
        data = run()
    return data


if __name__ == '__main__':
    n = int(sys.argv[sys.argv.index('--max-runs') + 1]) if '--max-runs' in sys.argv else None
    d = run(n, reverse='--reverse' in sys.argv)
    for c in CONDITIONS:
        v = [r['ndcg10'] for r in d['runs'][c]]
        if v:
            print(c, len(v), 'runs; nDCG@10 median [IQR]:', [round(x, 4) for x in R.median_iqr(v)])
    print('missing:', len(missing(d)))
