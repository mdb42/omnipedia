"""Shared data for the Vector Search unit: one public vector set, a fixed query set, exact
ground truth, and the unit's definition of recall.

Runs under either Python (system 3.13 or the repository .venv 3.11); needs only NumPy.
Import this module BEFORE numpy in a script, so that the thread limit below takes effect
(the machine is shared: at most four BLAS threads).

The vector set
    GloVe word vectors, "Wikipedia 2014 + Gigaword 5" (6B tokens, 400,000 uncased words),
    100 dimensions (Pennington, Socher and Manning 2014). The authors release the pretrained
    vectors under the Open Data Commons Public Domain Dedication and License (stated in the
    README of github.com/stanfordnlp/GloVe). The copy used is the single 100-dimensional file
    of the gensim-data collection (134,300,434 bytes, word2vec text format), whose MD5 that
    collection publishes in its list.json; the SHA-256 below was recorded on 2026-11-17 from a
    download whose MD5 matched. The file is downloaded once to
    <system temp>/vector-search-cache/ and checked by SHA-256 on every parse.

Preparation (fixed for the whole unit)
    1. Every vector is scaled to unit Euclidean length (computed in float64, stored float32).
       On unit vectors squared Euclidean distance, cosine and inner product rank identically:
       ||x - q||^2 = 2 - 2 x.q. Distances reported by this module are Euclidean distances
       between unit vectors.
    2. Queries: N_QUERIES = 1,000 rows drawn without replacement by
       numpy.random.default_rng(QUERY_SEED).choice(400000, 1000, replace=False), sorted.
       They are REMOVED from the base set, so no query is its own neighbor.
    3. Base: the remaining 399,000 vectors in file order (the file lists words by decreasing
       corpus frequency). dataset(n_base=m) keeps the first m base vectors (the m most frequent
       words) for experiments that cannot afford the full set; the queries stay the same and
       the ground truth is recomputed for that base.
    4. Ground truth: for each query the GT_K = 100 nearest base vectors by exact scan in
       float64, ordered by (distance, base index), so ties are broken by the lower index.
       Cached in the same temp folder, keyed by n_base.

Recall (the unit's one definition)
    recall@k of an answer list A(q) (the first k ids an index returns, fewer if it returns
    fewer) is |A(q) intersect N_k(q)| / k, where N_k(q) is the set of the k true nearest base
    ids from the ground truth; a method's recall@k is the mean over the 1,000 queries. The
    denominator is always k. Use recall_at_k() so that every article computes it the same way.

Use
    import vecdata                      # before numpy
    ds = vecdata.dataset()              # 399,000 x 100 base, 1,000 queries, truth
    ds = vecdata.dataset(n_base=100000) # the 100,000 most frequent base words
    ds.base, ds.queries                 # float32, unit rows, C-contiguous
    ds.gt_ids, ds.gt_dist               # (1000, 100) int32 / float64
    ds.base_words, ds.query_words       # lists of str
    ids, dist = vecdata.exact_search(ds.base, ds.queries, k=10)   # the brute-force baseline
    vecdata.recall_at_k(found_ids, ds.gt_ids, k=10)               # mean over queries
    vecdata.recall_per_query(found_ids, ds.gt_ids, k=10)          # one value per query

Run this file to download, parse, build the caches and run the self-checks:
    python tools/experiments/vectors/vecdata.py
"""
import os

for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '4')

import gzip
import hashlib
import tempfile
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import numpy as np

GLOVE_URL = ('https://github.com/RaRe-Technologies/gensim-data/releases/download/'
             'glove-wiki-gigaword-100/glove-wiki-gigaword-100.gz')
GLOVE_BYTES = 134300434
GLOVE_MD5 = '40ec481866001177b8cd4cb0df92924f'          # published in gensim-data's list.json
GLOVE_SHA256 = '4934d4708bf3d65f28fc984dbbfa18af9cbd2505d166a7258a1a957808559b43'
N_ALL, DIM = 400000, 100
# SHA-256 of the parsed float32 matrix (400000 x 100, C order, little-endian), before scaling
RAW_SHA256 = '68f3f8739f41298d050749674d568b9a7ada6e1c8f1c9a3a9d3ab7ea15eac18d'

QUERY_SEED = 20261117
N_QUERIES = 1000
GT_K = 100
# SHA-256 of the int32 ground-truth id arrays (C order), by n_base; checked when present
GT_SHA256 = {
    399000: '440c3f601636aeee3ac67b72daf5094e0a2541ede6b9c4fd4edfb98158238e52',
    100000: '24fbbf7f804a0e1817f4e3eff24d1675a7745fee90d73e12fc534f8dff91bf17',
}

CACHE = Path(tempfile.gettempdir()) / 'vector-search-cache'


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()


def _fetch():
    CACHE.mkdir(exist_ok=True)
    path = CACHE / 'glove-wiki-gigaword-100.gz'
    if not path.exists():
        req = urllib.request.Request(GLOVE_URL, headers={'User-Agent': 'python-urllib'})
        tmp = path.with_suffix('.part')
        with urllib.request.urlopen(req) as r, open(tmp, 'wb') as f:
            for block in iter(lambda: r.read(1 << 22), b''):
                f.write(block)
        tmp.replace(path)
    got = _sha256_file(path)
    if got != GLOVE_SHA256:
        raise RuntimeError(f'{path}: SHA-256 {got} does not match {GLOVE_SHA256}')
    return path


def load_raw():
    """Return (words, X): the 400,000 words in file order and their vectors as float32
    (400000, 100), exactly as printed in the file (not scaled). Parsed once and cached."""
    fx, fw = CACHE / 'glove-100-raw.npy', CACHE / 'glove-100-words.txt'
    if fx.exists() and fw.exists():
        X = np.load(fx)
        words = fw.read_text(encoding='utf-8').split('\n')
    else:
        path = _fetch()
        words, X = [], np.empty((N_ALL, DIM), dtype=np.float32)
        with gzip.open(path, 'rt', encoding='utf-8', newline='\n') as f:
            header = f.readline().split()
            assert header == [str(N_ALL), str(DIM)], header
            for i, line in enumerate(f):
                parts = line.rstrip('\n').split(' ')
                assert len(parts) == DIM + 1, (i, len(parts))
                words.append(parts[0])
                X[i] = [float(v) for v in parts[1:]]
        assert len(words) == N_ALL
        assert not any('\n' in w for w in words)
        tmp = CACHE / f'glove-100-raw.{os.getpid()}.tmp.npy'
        np.save(tmp, X)
        tmp.replace(fx)
        fw.write_text('\n'.join(words), encoding='utf-8', newline='\n')
    assert X.shape == (N_ALL, DIM) and X.dtype == np.float32 and len(words) == N_ALL
    got = hashlib.sha256(np.ascontiguousarray(X).astype('<f4').tobytes()).hexdigest()
    if got != RAW_SHA256:
        raise RuntimeError(f'parsed GloVe matrix: SHA-256 {got} does not match {RAW_SHA256}')
    return words, X


def unit_rows(X):
    """Scale each row to unit Euclidean length: float64 arithmetic, float32 result."""
    X64 = np.asarray(X, dtype=np.float64)
    norms = np.sqrt(np.einsum('ij,ij->i', X64, X64))
    assert norms.min() > 0
    return np.ascontiguousarray((X64 / norms[:, None]).astype(np.float32))


def query_rows():
    """The 1,000 row numbers (of the 400,000) used as queries, sorted."""
    rng = np.random.default_rng(QUERY_SEED)
    return np.sort(rng.choice(N_ALL, size=N_QUERIES, replace=False))


def exact_search(base, queries, k, block=100):
    """Exact k nearest neighbors by a full scan. Returns (ids, dist): ids (nq, k) int32 into
    base, dist (nq, k) float64 Euclidean distances, each row ordered by (distance, id).

    Distances are computed in float64 as sqrt(||x||^2 + ||q||^2 - 2 x.q), clipped at 0."""
    B = np.asarray(base, dtype=np.float64)
    Q = np.asarray(queries, dtype=np.float64)
    bn = np.einsum('ij,ij->i', B, B)
    ids = np.empty((len(Q), k), dtype=np.int32)
    dist = np.empty((len(Q), k), dtype=np.float64)
    for s in range(0, len(Q), block):
        q = Q[s:s + block]
        d2 = bn[None, :] + np.einsum('ij,ij->i', q, q)[:, None] - 2.0 * (q @ B.T)
        np.maximum(d2, 0.0, out=d2)
        for r in range(len(q)):
            row = d2[r]
            kth = np.partition(row, k - 1)[k - 1]
            cand = np.flatnonzero(row <= kth)
            order = np.lexsort((cand, row[cand]))[:k]
            ids[s + r] = cand[order]
            dist[s + r] = np.sqrt(row[cand[order]])
    return ids, dist


def recall_per_query(found_ids, gt_ids, k):
    """recall@k for each query: |first k found ids  intersect  true k nearest| / k.

    found_ids: a (nq, >=k) integer array (pad short answers with -1) or a list of id lists,
    one per query, each of any length (only its first k entries count)."""
    out = np.empty(len(gt_ids), dtype=np.float64)
    for i in range(len(gt_ids)):
        truth = set(int(t) for t in gt_ids[i][:k])
        found = set(int(t) for t in list(found_ids[i])[:k])
        out[i] = len(truth & found) / k
    return out


def recall_at_k(found_ids, gt_ids, k):
    """Mean recall@k over the queries (see recall_per_query)."""
    r = recall_per_query(found_ids, gt_ids, k)
    return float(np.sum(r * k, dtype=np.float64)) / (k * len(r))


def dataset(n_base=None):
    """The unit's dataset: unit-length base vectors, the 1,000 queries and exact ground truth.

    n_base=None uses all 399,000 base vectors; n_base=m the first m (most frequent words)."""
    words, X = load_raw()
    U = unit_rows(X)
    qrows = query_rows()
    is_query = np.zeros(N_ALL, dtype=bool)
    is_query[qrows] = True
    brows = np.flatnonzero(~is_query)
    if n_base is not None:
        assert 0 < n_base <= len(brows)
        brows = brows[:n_base]
    base = np.ascontiguousarray(U[brows])
    queries = np.ascontiguousarray(U[qrows])
    f = CACHE / f'glove-100-gt-n{len(brows)}-q{N_QUERIES}-s{QUERY_SEED}-k{GT_K}.npz'
    if f.exists():
        z = np.load(f)
        gt_ids, gt_dist = z['ids'], z['dist']
    else:
        gt_ids, gt_dist = exact_search(base, queries, GT_K)
        tmp = CACHE / f'gt.{os.getpid()}.tmp.npz'
        np.savez(tmp, ids=gt_ids, dist=gt_dist)
        tmp.replace(f)
    assert gt_ids.shape == (N_QUERIES, GT_K)
    want = GT_SHA256.get(len(brows))
    if want is not None:
        got = hashlib.sha256(gt_ids.astype('<i4').tobytes()).hexdigest()
        if got != want:
            raise RuntimeError(f'ground truth for n_base={len(brows)}: SHA-256 {got} != {want}')
    return SimpleNamespace(
        base=base, queries=queries, gt_ids=gt_ids, gt_dist=gt_dist,
        base_rows=brows, query_rows=qrows,
        base_words=[words[i] for i in brows], query_words=[words[i] for i in qrows],
        n=len(brows), d=DIM, name=f'GloVe-100 ({len(brows):,} base vectors)')


if __name__ == '__main__':
    import time
    t = time.time()
    words, X = load_raw()
    print(f'raw: {X.shape} {X.dtype}, parsed/loaded in {time.time() - t:.1f} s')
    print('raw sha256:', hashlib.sha256(X.astype('<f4').tobytes()).hexdigest())
    norms = np.sqrt(np.einsum('ij,ij->i', X.astype(np.float64), X.astype(np.float64)))
    print(f'raw norms: min {norms.min():.4f} median {np.median(norms):.4f} max {norms.max():.4f}')
    for m in (None, 100000):
        t = time.time()
        ds = dataset(m)
        print(f'{ds.name}: queries {ds.queries.shape}, truth {ds.gt_ids.shape}, '
              f'{time.time() - t:.1f} s')
        print('  gt sha256:', hashlib.sha256(ds.gt_ids.astype('<i4').tobytes()).hexdigest())
        # self-checks: truth reproduces by a fresh scan of the first 20 queries; recall of the
        # truth against itself is 1; distances are sorted; the smallest gap between successive
        # true distances shows how far the ordering is from a tie
        ids, dist = exact_search(ds.base, ds.queries[:20], GT_K)
        assert np.array_equal(ids, ds.gt_ids[:20]) and np.allclose(dist, ds.gt_dist[:20])
        assert recall_at_k(ds.gt_ids, ds.gt_ids, 10) == 1.0
        assert recall_at_k(ds.gt_ids[:, ::-1], ds.gt_ids, 10) == 0.0
        assert np.all(np.diff(ds.gt_dist, axis=1) >= 0)
        gaps = np.diff(ds.gt_dist, axis=1)
        print(f'  nearest distance: median {np.median(ds.gt_dist[:, 0]):.4f}; '
              f'100th: median {np.median(ds.gt_dist[:, -1]):.4f}; '
              f'exact ties among the top 100: {int((gaps == 0).sum())}; '
              f'smallest positive gap {gaps[gaps > 0].min():.2e}')
        q = 0
        print(f'  query "{ds.query_words[q]}":',
              ', '.join(ds.base_words[i] for i in ds.gt_ids[q, :8]))
