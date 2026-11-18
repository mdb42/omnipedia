"""Two pinned pretrained models for the articles late-interaction-and-colbert and learned-sparse-retrieval, with
cached encodings of Cranfield. Written for the unit Neural Ranking and Hybrid Retrieval (writer 2).

    COLBERT   colbert-ir/colbertv2.0 at c1e84128e85ef755c096a95bdb06b47793b13acf
              model.safetensors SHA-256 3f58890b...9017 (MIT licence, model card). BERT-base, a bias-free linear
              layer from 768 to 128 dimensions, unit-length token vectors.
    SPLADE    naver/splade-cocondenser-ensembledistil at 49cf4c7b0db5b870a401ddf5e2669993ef3699c7
              pytorch_model.bin SHA-256 c16fced8...0c (CC BY-NC-SA 4.0, model card). BERT-base with its masked
              language model head; weights w_j = max_i ln(1 + ReLU(logit_ij)) over the input's tokens.

The ColBERT encoder is our transcription of the reference implementation (github.com/stanford-futuredata/ColBERT
at commit cc4f3dc91c0b45d2d08c251d9d95178285c65f1c: modeling/colbert.py, modeling/tokenization/*.py) with the
checkpoint's own settings from its artifact.metadata (query_maxlen 32, doc_maxlen 180, attend_to_mask_tokens false,
mask_punctuation true, dim 128):

    query    [CLS] [Q] tokens [SEP] then [MASK] up to 32 positions; [Q] is the vocabulary entry [unused0]. The
             [MASK] positions get attention mask 0 (no token attends to them) but still produce output vectors,
             and all 32 vectors are kept.
    document [CLS] [D] tokens [SEP], at most 180 positions; [D] is [unused1]. Vectors at punctuation tokens
             (string.punctuation) are dropped.
    both     BERT -> linear (no bias) -> L2 normalization of every vector.

The SPLADE encoder follows the model card's architecture (BertForMaskedLM, then max pooling of ReLU-activated,
log-saturated logits over the real tokens) with 256 word pieces, the length the card gives for reproducing the
evaluation.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: PyTorch CPU, transformers,
huggingface_hub, ir_datasets). Downloads go to <system temp>/dense-retrieval-cache/models (the unit 1 cache) with
no token and telemetry off; nothing is committed. Torch is limited to 4 threads.

    cran_colbert()   -> {'doc_ids', 'docs': list of (n_i x 128) float16 arrays, 'doc_tokens': list of token lists,
                         'query_ids', 'queries': list of (32 x 128) float16 arrays, 'query_tokens'}
    cran_splade()    -> {'doc_ids', 'docs': list of {token_id: weight}, 'query_ids', 'queries': [...], 'vocab': [...]}
    colbert_encode_queries(texts), colbert_encode_docs(texts), splade_encode(texts)   (no cache)
"""
import hashlib
import json
import os
import string
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = Path(tempfile.gettempdir()) / 'dense-retrieval-cache'
THREADS = 4

COLBERT = {'model': 'colbert-ir/colbertv2.0', 'revision': 'c1e84128e85ef755c096a95bdb06b47793b13acf',
           'files': ['config.json', 'model.safetensors', 'tokenizer.json', 'tokenizer_config.json',
                     'special_tokens_map.json', 'vocab.txt', 'artifact.metadata'],
           'weights': 'model.safetensors',
           'sha256': '3f58890b1dfdfec066ef12ba431fa9d56992da9e30a53489242c4156e37e9017'}
SPLADE = {'model': 'naver/splade-cocondenser-ensembledistil', 'revision': '49cf4c7b0db5b870a401ddf5e2669993ef3699c7',
          'files': ['config.json', 'pytorch_model.bin', 'tokenizer.json', 'tokenizer_config.json',
                    'special_tokens_map.json', 'vocab.txt', 'modules.json', '1_SpladePooling/config.json'],
          'weights': 'pytorch_model.bin',
          'sha256': 'c16fced81589f81555499208ff7626ee28870c6dc7d4d053c552ff20f3363b0c'}
QUERY_MAXLEN, DOC_MAXLEN, DIM = 32, 180, 128
SPLADE_MAXLEN = 256
_log = lambda *a: print(*a, file=sys.stderr, flush=True)


def model_dir(spec):
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    from huggingface_hub import snapshot_download
    kw = dict(repo_id=spec['model'], revision=spec['revision'], allow_patterns=spec['files'],
              cache_dir=str(CACHE / 'models'), token=False)
    try:
        path = snapshot_download(local_files_only=True, **kw)
        if not (Path(path) / spec['weights']).exists():
            raise FileNotFoundError(path)
    except Exception:
        _log(f'downloading {spec["model"]}@{spec["revision"][:12]}')
        path = snapshot_download(**kw)
    got = hashlib.sha256((Path(path) / spec['weights']).read_bytes()).hexdigest()
    if got != spec['sha256']:
        raise RuntimeError(f'{spec["model"]}: {spec["weights"]} SHA-256 {got} != {spec["sha256"]}')
    return Path(path)


def _torch():
    import torch
    torch.set_num_threads(THREADS)
    os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
    return torch


# ---- ColBERTv2 -------------------------------------------------------------------------------------------
_colbert = None


def colbert():
    """(tokenizer, bert, linear weight W (128 x 768), skip ids)."""
    global _colbert
    if _colbert is None:
        torch = _torch()
        from safetensors.torch import load_file
        from transformers import AutoTokenizer, BertConfig, BertModel
        path = model_dir(COLBERT)
        meta = json.loads((path / 'artifact.metadata').read_text(encoding='utf-8'))
        assert (meta['query_maxlen'], meta['doc_maxlen'], meta['dim'], meta['attend_to_mask_tokens'],
                meta['mask_punctuation'], meta['similarity']) == (QUERY_MAXLEN, DOC_MAXLEN, DIM, False, True, 'cosine')
        tok = AutoTokenizer.from_pretrained(str(path))
        state = load_file(str(path / 'model.safetensors'))
        W = state.pop('linear.weight')
        bert = BertModel(BertConfig.from_pretrained(str(path)), add_pooling_layer=False)
        prefix = 'bert.'
        missing, unexpected = bert.load_state_dict({k[len(prefix):]: v for k, v in state.items()
                                                    if k.startswith(prefix)}, strict=False)
        assert not [m for m in missing if 'position_ids' not in m], missing
        bert.eval()
        skip = set()
        for sym in string.punctuation:
            skip.add(tok.encode(sym, add_special_tokens=False)[0])
        _colbert = (tok, bert, W, skip)
    return _colbert


def _colbert_forward(ids, mask):
    torch = _torch()
    tok, bert, W, _ = colbert()
    with torch.inference_mode():
        H = bert(input_ids=ids, attention_mask=mask)[0]
        V = H @ W.T
        return torch.nn.functional.normalize(V, p=2, dim=2)


def colbert_query_ids(texts):
    """Token ids and attention mask exactly as QueryTokenizer.tensorize builds them."""
    torch = _torch()
    tok = colbert()[0]
    obj = tok(list(texts), padding='max_length', truncation=True, return_tensors='pt', max_length=QUERY_MAXLEN - 1)
    q = tok.convert_tokens_to_ids('[unused0]')
    ids = torch.cat([obj['input_ids'][:, :1], torch.full((len(texts), 1), q), obj['input_ids'][:, 1:]], 1)
    mask = torch.cat([obj['attention_mask'][:, :1], torch.ones((len(texts), 1), dtype=torch.long),
                      obj['attention_mask'][:, 1:]], 1)
    ids[ids == tok.pad_token_id] = tok.mask_token_id
    return ids, mask


def colbert_encode_queries(texts, batch=32):
    tok = colbert()[0]
    out, toks = [], []
    for i in range(0, len(texts), batch):
        ids, mask = colbert_query_ids(texts[i:i + batch])
        V = _colbert_forward(ids, mask).numpy()
        for r in range(len(ids)):
            out.append(V[r].astype(np.float16))
            toks.append(tok.convert_ids_to_tokens(ids[r].tolist()))
    return out, toks


def colbert_encode_docs(texts, batch=16, maxlen=DOC_MAXLEN):
    torch = _torch()
    tok, _, _, skip = colbert()
    d = tok.convert_tokens_to_ids('[unused1]')
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))   # length bucketing, as the indexer does
    out, toks = [None] * len(texts), [None] * len(texts)
    for s in range(0, len(order), batch):
        idx = order[s:s + batch]
        obj = tok([texts[i] for i in idx], padding='longest', truncation='longest_first', return_tensors='pt',
                  max_length=maxlen - 1)
        ids = torch.cat([obj['input_ids'][:, :1], torch.full((len(idx), 1), d), obj['input_ids'][:, 1:]], 1)
        mask = torch.cat([obj['attention_mask'][:, :1], torch.ones((len(idx), 1), dtype=torch.long),
                          obj['attention_mask'][:, 1:]], 1)
        V = _colbert_forward(ids, mask).numpy()
        for r, i in enumerate(idx):
            keep = [j for j, (t, m) in enumerate(zip(ids[r].tolist(), mask[r].tolist()))
                    if m and t not in skip and t != tok.pad_token_id]
            out[i] = V[r, keep].astype(np.float16)
            toks[i] = tok.convert_ids_to_tokens([ids[r, j].item() for j in keep])
    return out, toks


# ---- SPLADE ----------------------------------------------------------------------------------------------
_splade = None


def splade():
    global _splade
    if _splade is None:
        _torch()
        from transformers import AutoModelForMaskedLM, AutoTokenizer
        path = model_dir(SPLADE)
        tok = AutoTokenizer.from_pretrained(str(path))
        m = AutoModelForMaskedLM.from_pretrained(str(path))
        m.eval()
        _splade = (tok, m)
    return _splade


def splade_encode(texts, batch=8):
    """[{token_id: weight}] with weight = max over real tokens of ln(1 + ReLU(logit)), nonzero entries only."""
    torch = _torch()
    tok, m = splade()
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    out = [None] * len(texts)
    for s in range(0, len(order), batch):
        idx = order[s:s + batch]
        enc = tok([texts[i] for i in idx], padding=True, truncation=True, max_length=SPLADE_MAXLEN,
                  return_tensors='pt')
        with torch.inference_mode():
            logits = m(**enc).logits
            w = torch.log1p(torch.relu(logits)) * enc['attention_mask'].unsqueeze(-1)
            w = w.max(dim=1).values
        for r, i in enumerate(idx):
            nz = torch.nonzero(w[r]).flatten()
            out[i] = {int(j): float(w[r, j]) for j in nz}
    return out


def splade_vocab():
    return splade()[0].convert_ids_to_tokens(list(range(splade()[0].vocab_size)))


# ---- Cranfield with a cache --------------------------------------------------------------------------------
def _key(name, texts):
    h = hashlib.sha256(name.encode())
    for t in texts:
        b = t.encode('utf-8')
        h.update(len(b).to_bytes(8, 'little'))
        h.update(b)
    return h.hexdigest()[:16]


def _cran_texts():
    sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'dense'))
    import encode
    return encode.cranfield_texts()


def cran_colbert(doc_maxlen=DOC_MAXLEN):
    """doc_maxlen: the checkpoint's 180 by default; a larger value (up to BERT's 512) reads more of each abstract."""
    c = _cran_texts()
    tag = '' if doc_maxlen == DOC_MAXLEN else f'-D{doc_maxlen}'
    path = CACHE / 'neural-ranking' / f'colbert-{COLBERT["revision"][:12]}{tag}-{_key("cran", c["doc_texts"] + c["query_texts"])}.npz'
    if path.exists():
        z = np.load(path, allow_pickle=False)
        lens = z['doc_lens']
        flat = z['doc_vecs']
        cuts = np.concatenate([[0], np.cumsum(lens)])
        docs = [flat[cuts[i]:cuts[i + 1]] for i in range(len(lens))]
        meta = json.loads(str(z['meta']))
        return {'doc_ids': c['doc_ids'], 'docs': docs, 'doc_tokens': meta['doc_tokens'],
                'query_ids': c['query_ids'], 'queries': list(z['queries']), 'query_tokens': meta['query_tokens']}
    t0 = time.perf_counter()
    q, qt = colbert_encode_queries(c['query_texts'])
    d, dt = colbert_encode_docs(c['doc_texts'], maxlen=doc_maxlen)
    _log(f'colbert: Cranfield encoded in {time.perf_counter() - t0:.0f} s')
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f'.{os.getpid()}.tmp.npz')
    np.savez(tmp, doc_vecs=np.concatenate(d), doc_lens=np.array([len(x) for x in d]), queries=np.stack(q),
             meta=json.dumps({'doc_tokens': dt, 'query_tokens': qt}))
    os.replace(tmp, path)
    return cran_colbert(doc_maxlen)


def cran_splade():
    c = _cran_texts()
    path = CACHE / 'neural-ranking' / f'splade-{SPLADE["revision"][:12]}-{_key("cran", c["doc_texts"] + c["query_texts"])}.json'
    if not path.exists():
        t0 = time.perf_counter()
        q = splade_encode(c['query_texts'])
        d = splade_encode(c['doc_texts'])
        _log(f'splade: Cranfield encoded in {time.perf_counter() - t0:.0f} s')
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps({'docs': [sorted(x.items()) for x in d], 'queries': [sorted(x.items()) for x in q]}),
                       encoding='utf-8')
        os.replace(tmp, path)
    z = json.loads(path.read_text(encoding='utf-8'))
    return {'doc_ids': c['doc_ids'], 'docs': [dict((int(k), v) for k, v in x) for x in z['docs']],
            'query_ids': c['query_ids'], 'queries': [dict((int(k), v) for k, v in x) for x in z['queries']]}


if __name__ == '__main__':
    t = time.perf_counter()
    cc = cran_colbert()
    print('colbert', len(cc['docs']), sum(len(x) for x in cc['docs']), 'doc vectors', round(time.perf_counter() - t), 's')
    t = time.perf_counter()
    cs = cran_splade()
    print('splade', len(cs['docs']), round(time.perf_counter() - t), 's')
