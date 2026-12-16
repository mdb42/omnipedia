"""Dense retrieval for the site search: the query side of the hybrid ranking (app/hybrid.py).

The encoder is the pinned bi-encoder of the library's dense-retrieval units, run without PyTorch:

    MODEL      sentence-transformers/all-MiniLM-L6-v2 at REVISION (the hub's ONNX export of the same
               weights, onnx/model.onnx, checked by SHA-256), run by onnxruntime on one thread
    TOKENIZER  BERT WordPiece, uncased (vocab.txt of the same revision), written out below in plain Python
               (the `tokenizers` package would bring the Hugging Face Hub client and its dependencies into
               production); tools/search/test_hybrid.py checks it token for token against `tokenizers`
    POOLING    mean of the last hidden states over the real tokens, then L2-normalized, as the model's own
               Pooling and Normalize modules do; inputs are cut to MAX_LEN = 256 word pieces with [CLS] and [SEP]

Passages are encoded offline, in the build (tools/search/dense_build.py), with this same encoder and
written with the page key to VECTORS_PATH; the site only encodes the query. A page's dense score is its
best passage's cosine with the query (MaxP), as in tools/experiments/neural-ranking/sitedense.py.

The model files and the vectors are gitignored and built at deploy, like the render cache. When any is
missing or the vectors were built from other pages, load() returns None with one line of explanation and
the site searches with BM25F alone.
"""
import hashlib
import os
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path

# NumPy is imported for this module alone. One BLAS thread: the site has one CPU, and each OpenBLAS thread
# commits its own buffers (on a local machine, about 480 MB of commit charge with the default thread count).
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

APP_DIR = Path(__file__).resolve().parent
DENSE_DIR = APP_DIR / 'content' / '.dense'
VECTORS_PATH = DENSE_DIR / 'vectors.npz'

MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
# The files the site needs, with their SHA-256 (tools/search/dense_build.py downloads and checks them).
FILES = {
    'model.onnx': ('onnx/model.onnx', '6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452'),
    'vocab.txt': ('vocab.txt', '07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'),
}
DIM = 384
MAX_LEN = 256
# What the stored vectors depend on besides the pages: the model, and the passage recipe of
# tools/experiments/neural-ranking/sitedense.py (cut by app/chunker.py; 'title. heading. ' + plain text).
RECIPE = f'{MODEL}@{REVISION[:12]} L{MAX_LEN} onnx-fp32 sitedense passages 1'


# ---- tokenizer: BERT uncased WordPiece, as the model's tokenizer.json specifies --------------------------
# Normalizer: BertNormalizer(clean_text, handle_chinese_chars, strip_accents=None -> follows lowercase,
# lowercase); pre-tokenizer: BertPreTokenizer (split on whitespace, each punctuation character alone);
# model: WordPiece ('##' continuations, max_input_chars_per_word 100, [UNK]).
_WHITESPACE = frozenset('\t\n\x0b\x0c\r \x85\xa0         '
                        '       　')   # Rust char::is_whitespace
_ASCII_PUNCT = frozenset('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
_CJK = ((0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0x20000, 0x2A6DF), (0x2A700, 0x2B73F), (0x2B740, 0x2B81F),
        (0x2B820, 0x2CEAF), (0xF900, 0xFAFF), (0x2F800, 0x2FA1F))


def _is_cjk(cp):
    return any(lo <= cp <= hi for lo, hi in _CJK)


def normalize(text):
    out = []
    for c in text:
        if c in '\t\n\r':
            out.append(' ')
            continue
        cp = ord(c)
        if cp == 0 or cp == 0xFFFD or unicodedata.category(c)[0] == 'C':
            continue
        if c in _WHITESPACE:
            out.append(' ')
        elif cp >= 0x3400 and _is_cjk(cp):
            out.append(' ' + c + ' ')
        else:
            out.append(c)
    text = unicodedata.normalize('NFD', ''.join(out))
    # Character by character, as the Rust normalizer does (str.lower() would write a final sigma as ς).
    return ''.join(c.lower() for c in text if unicodedata.category(c) != 'Mn')


def pre_tokenize(text):
    words, cur = [], []
    for c in text:
        if c in _WHITESPACE:
            if cur:
                words.append(''.join(cur))
                cur = []
        elif c in _ASCII_PUNCT or unicodedata.category(c)[0] == 'P':
            if cur:
                words.append(''.join(cur))
                cur = []
            words.append(c)
        else:
            cur.append(c)
    if cur:
        words.append(''.join(cur))
    return words


_SPECIAL = re.compile(r'(\[PAD\]|\[UNK\]|\[CLS\]|\[SEP\]|\[MASK\])')


class WordPiece:
    def __init__(self, vocab_path):
        tokens = Path(vocab_path).read_text(encoding='utf-8').split('\n')
        if tokens and tokens[-1] == '':
            tokens.pop()
        self.vocab = {t: i for i, t in enumerate(tokens)}
        self.unk, self.cls, self.sep = self.vocab['[UNK]'], self.vocab['[CLS]'], self.vocab['[SEP]']

    def _word(self, word):
        if len(word) > 100:
            return [self.unk]
        ids, start = [], 0
        while start < len(word):
            end = len(word)
            while end > start:
                piece = word[start:end] if start == 0 else '##' + word[start:end]
                if piece in self.vocab:
                    ids.append(self.vocab[piece])
                    break
                end -= 1
            else:
                return [self.unk]
            start = end
        return ids

    def encode(self, text, max_len=MAX_LEN):
        """Token ids of a text with [CLS] and [SEP], at most max_len in all. The special tokens written
        literally in the text ("[CLS]", as an article about BERT writes it) are those tokens, matched before
        normalizing, as in the tokenizer's added_tokens (normalized: false)."""
        ids = []
        for k, part in enumerate(_SPECIAL.split(text)):
            if k % 2:
                ids.append(self.vocab[part])
                continue
            for w in pre_tokenize(normalize(part)):
                ids.extend(self._word(w))
            if len(ids) >= max_len - 2:
                break
        return [self.cls] + ids[:max_len - 2] + [self.sep]


# ---- the encoder ----------------------------------------------------------------------------------------
class Encoder:
    """The pinned MiniLM as an ONNX model: texts -> unit vectors (float32, DIM)."""

    def __init__(self, model_dir=DENSE_DIR, threads=1):
        import numpy as np
        import onnxruntime as ort
        self.np = np
        self.tokenizer = WordPiece(Path(model_dir) / 'vocab.txt')
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False     # the arena keeps the largest batch's buffers for good
        opts.log_severity_level = 3
        self.session = ort.InferenceSession(str(Path(model_dir) / 'model.onnx'), opts,
                                            providers=['CPUExecutionProvider'])
        self.inputs = {i.name for i in self.session.get_inputs()}
        self._run = threading.Lock()   # one inference at a time: the builder, a reload and requests share it

    def encode_ids(self, batch):
        """Unit vectors for lists of token ids (padded to the longest; the mask keeps padding out)."""
        np = self.np
        n = max(len(ids) for ids in batch)
        input_ids = np.zeros((len(batch), n), dtype=np.int64)
        mask = np.zeros((len(batch), n), dtype=np.int64)
        for i, ids in enumerate(batch):
            input_ids[i, :len(ids)] = ids
            mask[i, :len(ids)] = 1
        feed = {'input_ids': input_ids, 'attention_mask': mask}
        if 'token_type_ids' in self.inputs:
            feed['token_type_ids'] = np.zeros_like(input_ids)
        with self._run:
            hidden = self.session.run(None, feed)[0]                  # (batch, n, DIM)
        m = mask[:, :, None].astype(np.float32)
        pooled = (hidden * m).sum(axis=1) / np.clip(m.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.clip(norms, 1e-12, None)).astype(np.float32)

    def encode(self, texts, batch_size=1):
        """Unit vectors of the texts. batch_size 1 (the default) encodes each text alone, without padding."""
        np = self.np
        ids = [self.tokenizer.encode(t) for t in texts]
        if not ids:
            return np.zeros((0, DIM), dtype=np.float32)
        order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
        out = np.zeros((len(ids), DIM), dtype=np.float32)
        for k in range(0, len(order), batch_size):
            part = order[k:k + batch_size]
            out[part] = self.encode_ids([ids[i] for i in part])
        return out


# ---- the stored passage vectors -------------------------------------------------------------------------
def page_key(articles):
    """A hash of everything the passages are cut from: each page's slug, section, title and body (the titles
    also give the text of links), with the recipe. The build stores it; startup compares."""
    h = hashlib.sha256(RECIPE.encode('utf-8'))
    for a in sorted(articles, key=lambda a: a['slug']):
        for part in (a['slug'], a.get('section', 'wiki'), a['title'], a['body']):
            b = part.encode('utf-8')
            h.update(len(b).to_bytes(8, 'little'))
            h.update(b)
    return h.hexdigest()


class DenseIndex:
    """Passage vectors and the query encoder. search(query, limit, section) -> [(slug, score)], best first."""

    def __init__(self, path, articles, model_dir=DENSE_DIR):
        import numpy as np
        self.np = np
        t0 = time.perf_counter()
        with np.load(path, allow_pickle=False) as z:
            if str(z['key']) != page_key(articles):
                raise ValueError(f'{path} was built from other pages or another recipe')
            self.vectors = np.ascontiguousarray(z['vectors'], dtype=np.float32)
            slugs = [str(s) for s in z['slugs']]
        # Pages by index, and each passage's page; the slug order breaks ties as sitedense does.
        self.slugs = sorted(set(slugs))
        num = {s: i for i, s in enumerate(self.slugs)}
        self.page_of = np.array([num[s] for s in slugs], dtype=np.int32)
        section = {a['slug']: a.get('section', 'wiki') for a in articles}
        missing = set(self.slugs) - set(section)
        if missing:
            raise ValueError(f'{path} holds pages the site does not: {sorted(missing)[:3]}')
        self.section = [section[s] for s in self.slugs]
        self.encoder = shared_encoder(model_dir)   # one session for every generation of the process (warmed)
        self.load_ms = (time.perf_counter() - t0) * 1000

    def encode(self, texts):
        return self.encoder.encode(texts)

    def page_scores(self, query):
        """Every page's best passage cosine with the query (pages in self.slugs order)."""
        np = self.np
        q = self.encode([query])[0]
        scores = self.vectors @ q
        best = np.full(len(self.slugs), -np.inf, dtype=np.float32)
        np.maximum.at(best, self.page_of, scores)
        return best

    def search(self, query, limit=100, section=None):
        """[(slug, score)] by best passage, best first; ties by slug (encode.pages_from_passages)."""
        best = self.page_scores(query)
        ranked = sorted(((float(s), slug) for s, slug, sec in zip(best, self.slugs, self.section)
                         if section is None or sec == section), key=lambda x: (-x[0], x[1]))
        return [(slug, s) for s, slug in ranked[:limit]]


_encoders = {}
_encoders_lock = threading.Lock()


def shared_encoder(model_dir=DENSE_DIR, threads=1):
    """One Encoder per model directory and thread count, kept for the process (about 90 MB each): a new generation
    loads its vectors without a second copy of the model. Its first run (which allocates) happens here, once."""
    key = (str(Path(model_dir).resolve()), threads)
    with _encoders_lock:
        if key not in _encoders:
            enc = Encoder(model_dir, threads=threads)
            enc.encode([''])
            _encoders[key] = enc
        return _encoders[key]


class OverBudget(Exception):
    """build_vectors stopped at its deadline (the builder then serves BM25F alone for that generation)."""


ENCODE_CHUNK = 64


def build_vectors(articles, out, sources=(), model_dir=DENSE_DIR, threads=1, deadline=None, before_encoding=None):
    """Write the passage vectors of `articles` to `out` (the format of tools/search/dense_build.py), reusing the
    vector of every passage whose text a source file (vectors.npz with `keys`, of this RECIPE) already holds and
    encoding the rest. Sources are tried in order; one that is unreadable or malformed is skipped. A source must
    come from this code (the tokenizer is not in RECIPE): the deploy's, or a generation of the same build identity.
    Used by the builder for a published content state (content store step 4, part 2b).
    deadline: a time.monotonic() value; past it, OverBudget is raised (checked between chunks of passages).
    before_encoding(n): called before the encoder is loaded for n passages; may raise to refuse.
    Returns {'passages', 'pages', 'encoded'}."""
    import zipfile
    import zlib

    import numpy as np
    from app import passages as P
    passages = P.passages_of(articles)
    keys = [P.text_key(p['text']) for p in passages]
    rows = {}
    for i, k in enumerate(keys):
        rows.setdefault(k, []).append(i)
    vectors = np.zeros((len(keys), DIM), dtype=np.float32)
    filled = set()
    for src in sources:
        try:
            with np.load(src, allow_pickle=False) as z:
                if 'keys' not in z.files or str(z['recipe']) != RECIPE:
                    continue
                skeys, svecs = z['keys'], z['vectors']
            if svecs.ndim != 2 or svecs.shape != (len(skeys), DIM):
                continue
            for k, v in zip(skeys, svecs):
                k = str(k)
                if k in rows and k not in filled:
                    vectors[rows[k]] = v
                    filled.add(k)
            del skeys, svecs
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile, zlib.error):
            continue
    need = [k for k in rows if k not in filled]
    if need:
        if before_encoding:
            before_encoding(len(need))
        text = {k: passages[rows[k][0]]['text'] for k in need}
        enc = shared_encoder(model_dir, threads)
        for c in range(0, len(need), ENCODE_CHUNK):
            if deadline is not None and time.monotonic() > deadline:
                raise OverBudget(f'{c} of {len(need)} passages encoded by the deadline')
            part = need[c:c + ENCODE_CHUNK]
            for k, v in zip(part, enc.encode([text[k] for k in part])):
                vectors[rows[k]] = v
    out = Path(out)
    tmp = out.with_name(f'{out.stem}.{os.getpid()}.tmp.npz')
    np.savez(tmp, key=np.array(page_key(articles)), recipe=np.array(RECIPE),
             slugs=np.array([p['slug'] for p in passages]), pids=np.array([p['pid'] for p in passages]),
             vectors=vectors, keys=np.array(keys))
    os.replace(tmp, out)
    return {'passages': len(passages), 'pages': len({p['slug'] for p in passages}), 'encoded': len(need)}


def load(articles, path=VECTORS_PATH, model_dir=DENSE_DIR):
    """The dense index, or None (with one line on stderr) if the model or the vectors are missing or stale."""
    try:
        missing = [str(p) for p in [Path(path)] + [Path(model_dir) / f for f in FILES] if not Path(p).exists()]
        if missing:
            raise FileNotFoundError('missing ' + ', '.join(missing))
        index = DenseIndex(path, articles, model_dir)
        print(f'search: hybrid on; {len(index.page_of)} passage vectors of {len(index.slugs)} pages '
              f'({index.load_ms:.0f} ms)', file=sys.stderr)
        return index
    except Exception as e:   # never fail the app: search falls back to BM25F
        print(f'search: BM25F only, the dense index is unavailable ({type(e).__name__}: {e})', file=sys.stderr)
        return None
