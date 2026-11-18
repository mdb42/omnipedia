"""Shared encoding module of the Text Embeddings and Dense Retrieval unit (and the Vector Search unit).

One small pretrained bi-encoder, pinned by name and revision, run on the CPU; every script of the unit
imports this module, so that every article uses the same vectors.

    MODEL      sentence-transformers/all-MiniLM-L6-v2
    REVISION   1110a243fdf4706b3f48f1d95db1a4f5529b4d41   (the hub's commit of the model repository)
    DIM        384; vectors are L2-normalized by the model's own last module, so a dot product is a cosine
    MAX_LEN    256 word pieces (the model's shipped setting; longer input is truncated)

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: PyTorch CPU,
sentence-transformers, ir_datasets). Functions that only read cached vectors still import NumPy only, but
the texts must be rebuilt to find the cache key, so ir_datasets (Cranfield) or the site's Markdown package
is needed either way.

What other scripts call (put this folder on sys.path, then `import encode`):

    encode.encode(texts)                    -> float32 array (len(texts), 384), unit rows; cached
    encode.cranfield_vectors()              -> dict: doc_ids, docs (1400 x 384), query_ids, queries (225 x 384)
    encode.cranfield_texts()                -> dict: doc_ids, doc_texts, query_ids, query_texts
    encode.site_vectors()                   -> dict: passages (list of dicts), vectors (n x 384),
                                               queries (list of dicts), query_vectors (60 x 384)
    encode.site_passages()                  -> the passages alone (no model needed)
    encode.site_pages()                     -> the site's pages as of the snapshot (for app.search.SearchIndex)
    encode.site_topical()                   -> (the 60 topical queries, {qid: {slug: grade}})
    encode.pages_from_passages(scores, passages) -> page ranking by each page's best passage (MaxP)
    encode.model()                          -> the SentenceTransformer itself (for token counts, fine-tuning)

Every function that encodes takes max_len= (default the spec's 256) and spec= (default encode.SPEC, the
pinned MiniLM). A second pinned model is a dict with SPEC's keys (model, revision, dim, max_len, files,
weights_sha256 or None, query_prefix, and optionally weights_file when the repository's weights are not
model.safetensors); it shares the cache, whose file names carry the revision.

Cache. Everything large lives in <system temp>/dense-retrieval-cache/ and is never committed:
    models/                 the hub snapshot (model.safetensors, tokenizer, configs; about 91 MB)
    passages/<sha16>.json   the site's passages (cut and cleaned), keyed by the pages' contents
    vectors/<rev12>-L<max_len>-<sha16>.npy   one file per distinct list of texts; sha16 is the first 16 hex
                            digits of the SHA-256 of the texts (each UTF-8, length-prefixed)
Delete the folder to start over. The download sends no token and no identifying header (token=False,
telemetry off); the weights file is checked against SPEC['weights_sha256'].

The site's passages are the warehouse's: tools/db/chunker.py cuts each page at its h2/h3 headings and
then into runs of whole Markdown blocks of about 150 to 400 words (CHUNKER_VERSION 'md-blocks-1 150-400'),
exactly as tools/db/load.py does, but from the working tree's files, with no database. Passage ids are
'<slug>#<ordinal>' with the loader's 1-based ordinal. The text that is encoded is not the raw Markdown: it
is 'page title. section heading. ' followed by the passage as app/search.py's plain_text() reads it (wiki
links replaced by their text, markup and code removed, mathematics dropped). Passages that hold no words
after that (a display equation alone, a figure line) are left out.

The pages are fixed by data/site_snapshot.json (slug -> SHA-256 of the body, taken at the commit named
there): pages added to the working tree later (this unit's own articles, for one) are ignored, and the
snapshot pages are read as they were at that commit (extracted from git into the cache and checked against
the recorded hashes), so the passage set and every number computed from it stay the same while the library
grows and old pages are edited.

Run this file to build or refresh every cache and print the timings:

    python encode.py            # build what is missing
    python encode.py --snapshot # rewrite data/site_snapshot.json from the working tree (deliberate act)
"""
import hashlib
import importlib
import json
import os
import sys
import tempfile
import time
import types
from pathlib import Path

import numpy as np

MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
DIM = 384
MAX_LEN = 256
THREADS = 4
BATCH = 32

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = HERE / 'data'
CACHE = Path(tempfile.gettempdir()) / 'dense-retrieval-cache'
SNAPSHOT = DATA / 'site_snapshot.json'
PASSAGE_VERSION = 'title. heading. plain_text 1'   # change when the encoded text's recipe changes
SNAPSHOT_COMMIT = '643484d'   # the commit the library units were branched from
EVAL_COMMIT = 'b5416d8'       # the search judgments these pages report (before the 2026-11-17 re-pool)
_FILES = ['config.json', 'config_sentence_transformers.json', 'modules.json', 'sentence_bert_config.json',
          'model.safetensors', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json',
          'vocab.txt', '1_Pooling/config.json', '2_Normalize/*']

# A model is described by a spec; every function below takes spec=None, meaning this one. Another pinned
# model (for the model-choice article) is a dict of the same keys; query_prefix is put before each query
# by cranfield_vectors() and site_vectors() (some models' cards ask for one), never by encode() itself.
SPEC = {'model': MODEL, 'revision': REVISION, 'dim': DIM, 'max_len': MAX_LEN, 'files': _FILES,
        'weights_sha256': '53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db', 'query_prefix': ''}

_models = {}
_log = lambda *a: print(*a, file=sys.stderr, flush=True)


# ---- the model ----------------------------------------------------------------------------------------
def model_dir(spec=None):
    """The local folder of the pinned snapshot, downloading it on first use (no token, no telemetry)."""
    spec = spec or SPEC
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    from huggingface_hub import snapshot_download
    weights = spec.get('weights_file', 'model.safetensors')
    kw = dict(repo_id=spec['model'], revision=spec['revision'], allow_patterns=spec['files'],
              cache_dir=str(CACHE / 'models'), token=False)
    try:
        path = snapshot_download(local_files_only=True, **kw)
        if not (Path(path) / weights).exists():
            raise FileNotFoundError(path)
    except Exception:
        _log(f'encode: downloading {spec["model"]}@{spec["revision"][:12]} to {CACHE / "models"}')
        path = snapshot_download(**kw)
    got = hashlib.sha256((Path(path) / weights).read_bytes()).hexdigest()
    want = spec.get('weights_sha256')
    if want and got != want:
        raise RuntimeError(f'{spec["model"]}: {weights} SHA-256 {got} does not match {want}')
    return path


def weights_sha256(spec=None):
    spec = spec or SPEC
    return hashlib.sha256((Path(model_dir(spec)) / spec.get('weights_file', 'model.safetensors')).read_bytes()).hexdigest()


def model(max_len=None, spec=None):
    """The pinned SentenceTransformer on the CPU with torch limited to THREADS threads."""
    spec = spec or SPEC
    max_len = max_len or spec['max_len']
    key = (spec['revision'], max_len)
    if key not in _models:
        import torch
        torch.set_num_threads(THREADS)
        os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer(model_dir(spec), device='cpu')
        m.max_seq_length = max_len
        m.eval()
        _models[key] = m
    return _models[key]


# ---- encoding with a cache ----------------------------------------------------------------------------
def texts_key(texts):
    h = hashlib.sha256()
    for t in texts:
        b = t.encode('utf-8')
        h.update(len(b).to_bytes(8, 'little'))
        h.update(b)
    return h.hexdigest()[:16]


def cache_path(texts, max_len=None, spec=None):
    spec = spec or SPEC
    return CACHE / 'vectors' / f'{spec["revision"][:12]}-L{max_len or spec["max_len"]}-{texts_key(texts)}.npy'


def encode(texts, max_len=None, batch_size=BATCH, cache=True, spec=None):
    """Unit vectors of the texts, float32 (len(texts), dim), in the order given. Read from the cache when
    this exact list was encoded before with the same revision and max_len."""
    spec = spec or SPEC
    max_len = max_len or spec['max_len']
    texts = list(texts)
    path = cache_path(texts, max_len, spec)
    if cache and path.exists():
        v = np.load(path)
        if v.shape == (len(texts), spec['dim']):
            return v
    t0 = time.perf_counter()
    v = model(max_len, spec).encode(texts, batch_size=batch_size, normalize_embeddings=True,
                              convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
    assert v.shape == (len(texts), spec['dim'])
    _log(f'encode: {len(texts)} texts in {time.perf_counter() - t0:.1f} s (max_len {max_len})')
    if cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f'.{os.getpid()}.tmp.npy')
        np.save(tmp, v)
        os.replace(tmp, path)
    return v


# ---- Cranfield ----------------------------------------------------------------------------------------
_cran = None


def cranfield_texts():
    """Cranfield as tools/experiments/cranfield/cranexp.py reads it: document text = title + ' ' + text,
    ids as strings in the collection's order (documents 1..1400, queries by ir_datasets' query_id)."""
    global _cran
    if _cran is None:
        import ir_datasets
        ds = ir_datasets.load('cranfield')
        docs = [(d.doc_id, (d.title + ' ' + d.text).strip()) for d in ds.docs_iter()]
        qs = [(q.query_id, q.text.strip()) for q in ds.queries_iter()]
        _cran = {'doc_ids': [i for i, _ in docs], 'doc_texts': [t for _, t in docs],
                 'query_ids': [i for i, _ in qs], 'query_texts': [t for _, t in qs]}
    return _cran


def cranfield_vectors(max_len=None, spec=None):
    c = cranfield_texts()
    pre = (spec or SPEC).get('query_prefix', '')
    return {'doc_ids': c['doc_ids'], 'docs': encode(c['doc_texts'], max_len, spec=spec),
            'query_ids': c['query_ids'], 'queries': encode([pre + t for t in c['query_texts']], max_len, spec=spec)}


# ---- this site ----------------------------------------------------------------------------------------
def _app(name):
    """app/<name>.py of this checkout without running app/__init__.py (which builds the whole site), by the
    same stand-in package trick as tools/db/load.py."""
    if 'app' not in sys.modules:
        package = types.ModuleType('app')
        package.__path__ = [str(ROOT / 'app')]
        sys.modules['app'] = package
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.import_module(f'app.{name}')


def _chunker():
    p = str(ROOT / 'tools' / 'db')
    if p not in sys.path:
        sys.path.insert(0, p)
    return importlib.import_module('chunker')


_pages = None
_passages = None


def _body_sha(body):
    return hashlib.sha256(body.encode('utf-8')).hexdigest()


_snapshot_pages = None


def _snapshot_dirs():
    """{section: folder} holding the snapshot pages exactly as they were at SNAPSHOT_COMMIT, extracted from
    git once into the cache. Later edits to the site (links added to old pages, new pages) therefore never
    change the passage set or any number computed from it. Each body is checked against site_snapshot.json;
    git stores text with LF line ends, so a page whose snapshot hash was taken with CRLF is written back so."""
    import subprocess
    W = _app('wiki')
    snap = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    pages = snap['pages']
    commit = snap.get('commit', SNAPSHOT_COMMIT)
    base = CACHE / f'snapshot-{commit[:12]}'
    dirs = {section: base / section for section in W.SECTIONS}
    done = base / 'complete'
    if not done.exists():
        for section, directory in W.SECTIONS.items():
            rel = Path(directory).resolve().relative_to(ROOT.resolve()).as_posix()
            dirs[section].mkdir(parents=True, exist_ok=True)
            names = subprocess.run(['git', 'ls-tree', '--name-only', f'{commit}:{rel}'], cwd=ROOT,
                                   capture_output=True, text=True, check=True).stdout.split()
            for name in names:
                slug = name[:-3]
                if not name.endswith('.md') or slug not in pages:
                    continue
                raw = subprocess.run(['git', 'show', f'{commit}:{rel}/{name}'], cwd=ROOT,
                                     capture_output=True, check=True).stdout.decode('utf-8')
                lf = raw.replace('\r\n', '\n')
                for text in (lf, lf.replace('\n', '\r\n')):
                    if _body_sha(W._parse(text)[1]) == pages[slug]:
                        (dirs[section] / name).write_bytes(text.encode('utf-8'))
                        break
                else:
                    raise RuntimeError(f'snapshot page {slug} at {commit} does not match site_snapshot.json')
        found = {p.stem for d in dirs.values() for p in d.glob('*.md')}
        if set(pages) - found:
            raise RuntimeError(f'snapshot pages missing at {commit}: {sorted(set(pages) - found)[:5]}')
        done.write_text(commit, encoding='utf-8')
    return dirs


def site_pages(snapshot=True):
    """The site's pages (app.wiki.Wiki().all(), rendered fresh). With snapshot=True (the default): the
    snapshot's pages exactly as they were at the snapshot commit (see _snapshot_dirs), whatever the working
    tree now holds; with snapshot=False: the working tree's pages."""
    global _pages, _snapshot_pages
    W = _app('wiki')
    if not snapshot:
        if _pages is None:
            _pages = W.Wiki(cache=None).all()
        return _pages
    if _snapshot_pages is None:
        saved, dirs = dict(W.SECTIONS), _snapshot_dirs()   # dirs first: _snapshot_dirs reads W.SECTIONS
        try:
            W.SECTIONS.clear()
            W.SECTIONS.update(dirs)
            _snapshot_pages = W.Wiki(cache=None).all()
        finally:
            W.SECTIONS.clear()
            W.SECTIONS.update(saved)
        snap = json.loads(SNAPSHOT.read_text(encoding='utf-8'))['pages']
        assert {a['slug'] for a in _snapshot_pages} == set(snap)
        assert all(_body_sha(a['body']) == snap[a['slug']] for a in _snapshot_pages)
    return _snapshot_pages


def site_passages():
    """[{'pid', 'slug', 'section', 'title', 'ordinal', 'section_ordinal', 'heading', 'markdown',
    'words', 'text'}]: 'markdown' is the passage as the warehouse stores it, 'text' what is encoded."""
    global _passages
    if _passages is not None:
        return _passages
    W, S, chunker = _app('wiki'), _app('search'), _chunker()
    # The passages are cached too (rendering 679 pages takes half a minute), keyed by the snapshot pages'
    # current bodies and titles (link text) and the code that cuts and cleans them.
    snap = json.loads(SNAPSHOT.read_text(encoding='utf-8'))['pages']
    h = hashlib.sha256((PASSAGE_VERSION + chunker.CHUNKER_VERSION).encode())
    for section, directory in sorted(_snapshot_dirs().items()):
        for path in sorted(Path(directory).glob('*.md')):
            meta, body = W._parse(path.read_text(encoding='utf-8'))
            if path.stem in snap:
                h.update(f"{path.stem}|{meta.get('title', '')}|{_body_sha(body)}|".encode('utf-8'))
    for f in (ROOT / 'app' / 'wiki.py', ROOT / 'app' / 'search.py', ROOT / 'tools' / 'db' / 'chunker.py'):
        h.update(hashlib.sha256(b''.join(f.read_bytes().split(bytes([13])))).digest())   # CR-insensitive
    cached = CACHE / 'passages' / f'{h.hexdigest()[:16]}.json'
    if cached.exists():
        _passages = json.loads(cached.read_text(encoding='utf-8'))
        return _passages
    pages = site_pages()
    titles = {a['slug']: a['title'] for a in pages}   # links to pages outside the snapshot keep their slug as text
    out = []
    for a in sorted(pages, key=lambda a: a['slug']):
        html = str(a['html'])
        headings = [None] + [W.htmllib.unescape(W._TAG.sub('', m.group(3))).strip()
                             for m in W._HEADING.finditer(html)]
        cuts = chunker.chunk(a['body'], len(headings))
        for i, c in enumerate(cuts, start=1):
            md = a['body'][c['start']:c['end']]
            heads, paragraphs = S.plain_text(md, titles)
            plain = ' '.join(heads + paragraphs).replace('…', ' ')
            plain = ' '.join(plain.split())
            if not any(ch.isalpha() for ch in plain):
                continue
            heading = headings[c['section_ordinal']]
            prefix = a['title'] + '. ' + (heading + '. ' if heading else '')
            out.append({'pid': f"{a['slug']}#{i}", 'slug': a['slug'], 'section': a['section'],
                        'title': a['title'], 'ordinal': i, 'section_ordinal': c['section_ordinal'],
                        'heading': heading, 'markdown': md, 'words': c['word_count'], 'text': prefix + plain})
    cached.parent.mkdir(parents=True, exist_ok=True)
    tmp = cached.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, cached)
    _passages = out
    return out


def site_topical():
    """(queries, qrels): the 60 topical queries of tools/search/eval/topical.tsv as dicts (qid, split,
    section, source, query, need) and {qid: {slug: grade}} with grades averaged over judges, as
    tools/search/eval/metrics.py reads them, as they were at EVAL_COMMIT (1,199 pooled pairs, all from the
    live ranker's top 20): later judgments of pages added since do not move the pages' numbers."""
    p = str(ROOT / 'tools' / 'search' / 'eval')
    if p not in sys.path:
        sys.path.insert(0, p)
    M = importlib.import_module('metrics')
    return M.topical_set(), M.qrels(at=EVAL_COMMIT)


def site_vectors(max_len=None, spec=None):
    ps = site_passages()
    qs, _ = site_topical()
    pre = (spec or SPEC).get('query_prefix', '')
    return {'passages': ps, 'vectors': encode([p['text'] for p in ps], max_len, spec=spec),
            'queries': qs, 'query_vectors': encode([pre + q['query'] for q in qs], max_len, spec=spec)}


def pages_from_passages(scores, passages, limit=100):
    """Page ranking from passage scores by each page's best passage (MaxP): [(slug, score, pid)], best
    first; ties broken by slug."""
    best = {}
    for s, p in zip(scores, passages):
        s = float(s)
        if p['slug'] not in best or s > best[p['slug']][0]:
            best[p['slug']] = (s, p['pid'])
    ranked = sorted(best.items(), key=lambda kv: (-kv[1][0], kv[0]))[:limit]
    return [(slug, s, pid) for slug, (s, pid) in ranked]


def write_snapshot():
    import subprocess
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', SNAPSHOT_COMMIT], capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '-r', '--name-only', commit,
                              'app/content/wiki', 'app/content/library'], capture_output=True, text=True).stdout.split()
    slugs = {Path(t).stem for t in tracked if t.endswith('.md')}
    pages = {a['slug']: _body_sha(a['body']) for a in site_pages(snapshot=False) if a['slug'] in slugs}
    DATA.mkdir(exist_ok=True)
    SNAPSHOT.write_text(json.dumps({'commit': commit, 'note': 'slug -> SHA-256 of the Markdown body (after '
                                    'the frontmatter) of every page tracked at this commit', 'pages': pages},
                                   indent=0, sort_keys=True) + '\n', encoding='utf-8')
    print(f'snapshot: {len(pages)} pages at {commit[:12]}')


if __name__ == '__main__':
    if '--snapshot' in sys.argv:
        write_snapshot()
        sys.exit()
    t0 = time.perf_counter()
    print('weights sha256', weights_sha256())
    m = model()
    print('model loaded', round(time.perf_counter() - t0, 1), 's; dim', m.get_embedding_dimension(),
          'max_seq_length', m.max_seq_length, 'modules', [type(x).__name__ for x in m])
    t = time.perf_counter()
    c = cranfield_vectors()
    print('cranfield', c['docs'].shape, c['queries'].shape, round(time.perf_counter() - t, 1), 's')
    t = time.perf_counter()
    ps = site_passages()
    print('site passages', len(ps), 'from', len({p['slug'] for p in ps}), 'pages', round(time.perf_counter() - t, 1), 's')
    t = time.perf_counter()
    s = site_vectors()
    print('site', s['vectors'].shape, s['query_vectors'].shape, round(time.perf_counter() - t, 1), 's')
    norms = np.linalg.norm(s['vectors'], axis=1)
    print('norm range', float(norms.min()), float(norms.max()))
    print('cache', CACHE)
