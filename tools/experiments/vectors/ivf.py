"""k-means and the inverted file index for vectors (IVF with uncompressed vectors), in NumPy.

Follows section IV of Jegou, Douze and Schmid (2011), "Product quantization for nearest neighbor search",
IEEE TPAMI 33(1): a coarse quantizer learned by k-means partitions the vectors into K cells, each cell
keeps the list of the vectors assigned to it, and a query scans the lists of the w cells whose centroids
are nearest to it. Here the lists hold the vectors themselves (exact distances inside the probed cells);
pq.py adds the compressed lists of the paper (IVFADC).

Common interface of the Vector Search index modules:

    index = build(vectors, n_cells=..., seed=..., train=..., iters=...)
    ids = index.search(queries, k, nprobe=...)     # int array nq x k, nearest first, -1 where short
    index.dist_comps                               # after a search: full-vector distance evaluations per query
    index.nbytes()                                 # bytes of the structure, raw vectors excluded
    index.stores_vectors                           # True: the raw float32 vectors are needed as well

Distances are squared Euclidean. On unit vectors the order by squared Euclidean distance is the order by
cosine, so the same code serves an angular dataset once its rows are normalized.

k-means here is Lloyd's algorithm as the library article `k-means` states it: seeds are distinct training
vectors drawn at random (numpy.random.default_rng(seed)), a tie goes to the lowest-numbered centroid
(numpy.argmin), and an empty cluster keeps its old centroid. Sums are accumulated in float64.

Needs NumPy only (either the system Python or the repository environment).
"""
import numpy as np

CHUNK = 4096
LAST_PASSES = 0       # set by kmeans(): number of assignment passes of its last call


def sq_norms(X):
    X = np.asarray(X)
    return np.einsum('ij,ij->i', X, X, dtype=np.float64)


def nearest_centroid(X, C, c2=None, with_dist=False):
    """Index of the nearest row of C for each row of X (squared Euclidean), in chunks; a tie goes to the
    lowest index. With with_dist, also the squared distance to it, recomputed in float64."""
    C = np.ascontiguousarray(C, dtype=np.float32)
    if c2 is None:
        c2 = sq_norms(C)
    c2f = c2.astype(np.float32)
    Ct = np.ascontiguousarray(C.T)
    out = np.empty(len(X), dtype=np.int64)
    dist = np.empty(len(X), dtype=np.float64) if with_dist else None
    for s in range(0, len(X), CHUNK):
        x = np.asarray(X[s:s + CHUNK], dtype=np.float32)
        g = x @ Ct
        g *= -2.0
        g += c2f[None, :]
        a = np.argmin(g, axis=1)
        out[s:s + CHUNK] = a
        if with_dist:
            diff = x.astype(np.float64) - C[a].astype(np.float64)
            dist[s:s + CHUNK] = np.einsum('ij,ij->i', diff, diff)
    return (out, dist) if with_dist else out


def kmeans(X, K, seed, iters=20, return_history=False):
    """Lloyd's algorithm. Returns (centroids float32 K x dim, assignment, rss) where rss is the residual
    sum of squares of the final assignment measured from the final centroids. With return_history, a
    fourth value lists the RSS after each assignment step, measured from the centroids of that step."""
    X = np.asarray(X, dtype=np.float32)
    n, dim = X.shape
    assert K <= n
    rng = np.random.default_rng(seed)
    C = X[np.sort(rng.choice(n, size=K, replace=False))].copy()
    global LAST_PASSES
    LAST_PASSES = 1                      # assignment passes over X, counting the final one
    history = []
    assign = None
    for _ in range(iters):
        LAST_PASSES += 1
        if return_history:
            new, d = nearest_centroid(X, C, with_dist=True)
            history.append(float(d.sum()))
        else:
            new = nearest_centroid(X, C)
        if assign is not None and np.array_equal(new, assign):
            break
        assign = new
        sums = np.zeros((K, dim), dtype=np.float64)
        _accumulate(sums, assign, X)
        counts = np.bincount(assign, minlength=K)
        nz = counts > 0
        C[nz] = (sums[nz] / counts[nz, None]).astype(np.float32)
    assign, d = nearest_centroid(X, C, with_dist=True)
    rss = float(d.sum())
    if return_history:
        return C, assign, rss, history
    return C, assign, rss


def _accumulate(sums, assign, X):
    """sums[assign[i]] += X[i], by sorting once (faster than add.at on large inputs; same float64 sums up
    to the order of addition within a cluster, which is fixed: increasing row number)."""
    order = np.argsort(assign, kind='stable')
    a = assign[order]
    starts = np.flatnonzero(np.r_[True, a[1:] != a[:-1]])
    Xs = X[order].astype(np.float64)
    sums[a[starts]] = np.add.reduceat(Xs, starts, axis=0)


def topk_exact(q, cand_vecs, cand_ids, k):
    """The k nearest of the candidate vectors to q, nearest first, ties by lower id. Float64 distances."""
    diff = cand_vecs.astype(np.float64) - q.astype(np.float64)[None, :]
    d = np.einsum('ij,ij->i', diff, diff)
    order = np.lexsort((cand_ids, d))[:k]
    return cand_ids[order], d[order]


class IVFFlat:
    """Inverted file with uncompressed vectors."""
    stores_vectors = True

    def __init__(self, vectors, centroids, assign):
        self.vectors = vectors
        self.centroids = np.asarray(centroids, dtype=np.float32)
        self.c2 = sq_norms(self.centroids).astype(np.float32)
        self.assign = np.asarray(assign)
        K = len(self.centroids)
        self.order = np.argsort(self.assign, kind='stable')          # ids grouped by cell, increasing id inside
        self.sizes = np.bincount(self.assign, minlength=K)
        self.offsets = np.r_[0, np.cumsum(self.sizes)]
        self.dist_comps = None

    @property
    def n_cells(self):
        return len(self.centroids)

    def cell_order(self, queries):
        """For each query, all cells from nearest centroid to farthest (ties by lower cell number)."""
        Q = np.asarray(queries, dtype=np.float32)
        g = self.c2[None, :] - 2.0 * (Q @ self.centroids.T)
        return np.argsort(g, axis=1, kind='stable')

    def candidates(self, cells):
        return np.concatenate([self.order[self.offsets[c]:self.offsets[c + 1]] for c in cells])

    def search(self, queries, k, nprobe=1):
        Q = np.asarray(queries, dtype=np.float32)
        order = self.cell_order(Q)[:, :nprobe]
        out = np.full((len(Q), k), -1, dtype=np.int64)
        comps = np.empty(len(Q), dtype=np.int64)
        for i in range(len(Q)):
            ids = self.candidates(order[i])
            comps[i] = self.n_cells + len(ids)
            if len(ids):
                top, _ = topk_exact(Q[i], self.vectors[ids], ids, k)
                out[i, :len(top)] = top
        self.dist_comps = comps
        return out

    def nbytes(self):
        """Centroids as float32, one 4-byte id per vector, one 8-byte offset per cell boundary."""
        return self.centroids.size * 4 + len(self.order) * 4 + len(self.offsets) * 8


def build(vectors, n_cells, seed=0, train=None, iters=20):
    """Learn the coarse quantizer on `train` (default: all the vectors) and assign every vector."""
    vectors = np.asarray(vectors, dtype=np.float32)
    C, assign, _ = kmeans(vectors if train is None else train, n_cells, seed, iters=iters)
    if train is not None:
        assign = nearest_centroid(vectors, C)
    return IVFFlat(vectors, C, assign)


def recall_by_probes(index, queries, truth):
    """recall@k of IVF search for every number of probed cells at once.

    truth: nq x k ids of the exact k nearest neighbors. A true neighbor is returned by a search that probes
    w cells exactly when its cell is among the w nearest cells of the query (distances inside probed cells
    are exact), so the rank of each true neighbor's cell in the query's cell order decides everything.
    Returns (recall, scanned): recall[w-1] = mean over queries of the share of the k true neighbors found
    with w probes; scanned[w-1] = mean number of vectors in the w probed lists.
    """
    order = index.cell_order(queries)                               # nq x K
    K = index.n_cells
    rank = np.empty_like(order)
    rows = np.arange(len(order))[:, None]
    rank[rows, order] = np.arange(K)[None, :]                       # rank[q, cell] = position of cell
    true_rank = rank[rows, index.assign[truth]]                     # nq x k
    hits = np.zeros(K, dtype=np.int64)
    np.add.at(hits, true_rank.ravel(), 1)
    recall = np.cumsum(hits) / truth.size
    scanned = np.cumsum(index.sizes[order], axis=1).mean(axis=0)
    return recall, scanned, true_rank
