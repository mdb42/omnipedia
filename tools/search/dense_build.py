"""Build the dense half of the site search (app/dense.py): the model files and the passage vectors.

    python tools/search/dense_build.py            # into app/content/.dense/ (gitignored)

1. The model: onnx/model.onnx and vocab.txt of sentence-transformers/all-MiniLM-L6-v2 at the pinned revision
   (app/dense.py FILES), downloaded from the Hugging Face Hub (no token, no identifying header) unless the
   cache already holds them, and checked against their SHA-256; a mismatch stops the build.
2. The passages: the site's pages cut and cleaned by app/passages.py, as tools/experiments/neural-ranking/sitedense.py
   cuts them for the evaluated ranker 'hybrid-rrf' (app/chunker.py; 'title. heading. ' + plain text).
3. The vectors: each passage encoded alone by app/dense.py's encoder (onnxruntime, no PyTorch), written with
   the pages' key to app/content/.dense/vectors.npz, which the site checks at startup, and each passage's text
   hash (`keys`), from which the builder reuses vectors for a published content state (app/dense.py, build).

Encoded passages are kept in the cache by the SHA-256 of their text, so a build encodes only passages that
are new or changed. The cache is DENSE_CACHE (env), by default <system temp>/omnipedia-dense; CI keeps it
between runs with actions/cache (.github/workflows/main_omniverse.yml).
"""
import hashlib
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'neural-ranking'))

import importlib  # noqa: E402
import types  # noqa: E402

import numpy as np  # noqa: E402

# app/<module>.py without app/__init__.py, which would build the whole site (as tools/db/load.py does).
if 'app' not in sys.modules:
    _package = types.ModuleType('app')
    _package.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _package
dense = importlib.import_module('app.dense')

CACHE = Path(os.path.expanduser(os.environ.get('DENSE_CACHE') or Path(tempfile.gettempdir()) / 'omnipedia-dense'))
HUB = 'https://huggingface.co/{model}/resolve/{revision}/{path}'


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _atomic_copy(src, dst):
    tmp = Path(str(dst) + f'.{os.getpid()}.tmp')
    with open(src, 'rb') as a, open(tmp, 'wb') as b:
        for block in iter(lambda: a.read(1 << 20), b''):
            b.write(block)
    os.replace(tmp, dst)


def model_files(out=dense.DENSE_DIR):
    """Put the pinned model files in `out`, from the cache or the hub, each checked by SHA-256."""
    out.mkdir(parents=True, exist_ok=True)
    cached_dir = CACHE / 'model' / dense.REVISION[:12]
    cached_dir.mkdir(parents=True, exist_ok=True)
    for name, (path, want) in dense.FILES.items():
        dst = out / name
        if dst.exists() and _sha256(dst) == want:
            continue
        cached = cached_dir / name
        if not (cached.exists() and _sha256(cached) == want):
            url = HUB.format(model=dense.MODEL, revision=dense.REVISION, path=path)
            print(f'dense: downloading {url}', file=sys.stderr, flush=True)
            req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
            tmp = Path(str(cached) + f'.{os.getpid()}.tmp')
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, 'wb') as f:
                for block in iter(lambda: r.read(1 << 20), b''):
                    f.write(block)
            got = _sha256(tmp)
            if got != want:
                tmp.unlink()
                raise SystemExit(f'dense: {name} has SHA-256 {got}, expected {want}; not used')
            os.replace(tmp, cached)
        _atomic_copy(cached, dst)
    print(f'dense: model files checked in {out}', file=sys.stderr)


def _text_hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def build(articles=None, out=dense.DENSE_DIR, threads=None):
    """Write out/vectors.npz for the site's pages (default: app.wiki.Wiki().all())."""
    t0 = time.perf_counter()
    model_files(out)
    if articles is None:
        from app.wiki import Wiki
        articles = Wiki().all()
    passages = importlib.import_module('app.passages').passages_of(articles)
    # Keyed by the recipe and by app/dense.py itself (its tokenizer and pooling are not in RECIPE), so a code change
    # never reuses vectors encoded by the code before it.
    code = Path(dense.__file__).read_bytes().replace(b'\r\n', b'\n')
    store = CACHE / f'vectors-{hashlib.sha256(dense.RECIPE.encode() + code).hexdigest()[:12]}.npz'
    known = {}
    if store.exists():
        try:
            with np.load(store, allow_pickle=False) as z:
                known = {str(k): v for k, v in zip(z['keys'], z['vecs'])}
        except Exception as e:
            print(f'dense: cache {store} unreadable ({type(e).__name__}); encoding everything', file=sys.stderr)
    keys = [_text_hash(p['text']) for p in passages]
    need = {k: p['text'] for k, p in zip(keys, passages) if k not in known}
    if need:
        t1 = time.perf_counter()
        enc = dense.Encoder(out, threads=threads or os.cpu_count() or 1)
        V = enc.encode(list(need.values()))
        known.update(zip(need, V))
        print(f'dense: encoded {len(need)} new or changed passages in {time.perf_counter() - t1:.1f} s',
              file=sys.stderr)
    vectors = np.stack([known[k] for k in keys]).astype(np.float32)
    # The cache keeps the current passages only (it would otherwise grow with every edit).
    current = sorted(set(keys))
    store.parent.mkdir(parents=True, exist_ok=True)
    tmp = store.with_name(store.stem + f'.{os.getpid()}.tmp.npz')
    np.savez(tmp, keys=np.array(current), vecs=np.stack([known[k] for k in current]))
    os.replace(tmp, store)
    path = out / 'vectors.npz'
    tmp = out / f'vectors.{os.getpid()}.tmp.npz'
    np.savez(tmp, key=np.array(dense.page_key(articles)), recipe=np.array(dense.RECIPE),
             slugs=np.array([p['slug'] for p in passages]), pids=np.array([p['pid'] for p in passages]),
             vectors=vectors, keys=np.array(keys))   # keys: each passage's text hash, so a build can reuse it
    os.replace(tmp, path)
    print(f'dense: {len(passages)} passages of {len({p["slug"] for p in passages})} pages in {path} '
          f'({path.stat().st_size // 1024} KB, {len(passages) - len(need)} from the cache, '
          f'{time.perf_counter() - t0:.1f} s)', file=sys.stderr)
    return path


if __name__ == '__main__':
    build()
