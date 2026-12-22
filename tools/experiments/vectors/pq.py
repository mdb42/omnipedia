"""Product quantization in NumPy: codebooks, codes, symmetric and asymmetric distance computation,
the inverted file with compressed lists (IVFADC), and the optimized rotation (OPQ).

Follows Jegou, Douze and Schmid (2011), "Product quantization for nearest neighbor search", IEEE TPAMI
33(1), sections II to IV (equations 8 to 13 and 28 to 31), and Ge, He, Ke and Sun (2013), "Optimized
product quantization for approximate nearest neighbor search", CVPR, section 3 (Algorithm 1 and the
eigenvalue allocation of section 3.2.4).

Common interface of the Vector Search index modules (see ivf.py):

    index = build(vectors, M=8, ks=256, seed=0, train=None, iters=20, rotation=None)      # exhaustive ADC
    index = build_ivfadc(vectors, n_cells=..., M=8, ks=256, seed=0, train=None, iters=20) # IVFADC
    ids = index.search(queries, k, ...)       # nq x k, nearest (by estimated distance) first
    index.dist_comps                          # full-vector distance evaluations per query (see below)
    index.code_comps                          # codes scanned per query (each costs M table look-ups and adds)
    index.nbytes(), index.stores_vectors

Cost accounting. Building the M look-up tables for one query (or one probed cell) computes ks distances
in each of M subspaces of dimension dim/M, which is the arithmetic of ks full-vector distances; that is
what dist_comps counts for the tables, plus n_cells for the coarse quantizer and R for a re-ranked
short-list of R exact distances. Scanning a code is not a distance evaluation: it is M look-ups and M - 1
additions, counted in code_comps.

Sub-quantizer j is trained by ivf.kmeans with seed 1000 * seed + j. Distances are squared Euclidean.
Needs NumPy only.
"""
import numpy as np

import ivf


class ProductQuantizer:
    def __init__(self, M, ks):
        self.M, self.ks = M, ks
        self.codebooks = None        # M x ks x dsub, float32
        self.R = None                # optional orthogonal matrix applied first: x -> R x

    def rotate(self, X):
        X = np.asarray(X, dtype=np.float32)
        return X if self.R is None else (X @ self.R.T.astype(np.float32))

    def train(self, X, seed=0, iters=20):
        X = self.rotate(X)
        n, dim = X.shape
        assert dim % self.M == 0
        self.dim, self.dsub = dim, dim // self.M
        self.codebooks = np.empty((self.M, self.ks, self.dsub), dtype=np.float32)
        self.train_mse = np.empty(self.M)
        for j in range(self.M):
            sub = X[:, j * self.dsub:(j + 1) * self.dsub]
            C, _, rss = ivf.kmeans(sub, self.ks, 1000 * seed + j, iters=iters)
            self.codebooks[j] = C
            self.train_mse[j] = rss / n
        return self

    def encode(self, X, rotated=False):
        X = np.asarray(X, dtype=np.float32) if rotated else self.rotate(X)
        dtype = np.uint8 if self.ks <= 256 else np.uint16
        codes = np.empty((len(X), self.M), dtype=dtype)
        for j in range(self.M):
            codes[:, j] = ivf.nearest_centroid(X[:, j * self.dsub:(j + 1) * self.dsub], self.codebooks[j])
        return codes

    def decode(self, codes, rotated=False):
        """Reconstruction q(y): the concatenated centroids, rotated back unless rotated=True."""
        out = np.concatenate([self.codebooks[j][codes[:, j]] for j in range(self.M)], axis=1)
        if self.R is not None and not rotated:
            out = out @ self.R.astype(np.float32)
        return out

    def adc_table(self, q, rotated=False):
        """T[j, i] = squared distance from the j-th sub-vector of q to centroid i of sub-codebook j."""
        q = np.asarray(q, dtype=np.float32)
        if self.R is not None and not rotated:
            q = self.R.astype(np.float32) @ q
        sub = q.reshape(self.M, 1, self.dsub).astype(np.float64)
        diff = self.codebooks.astype(np.float64) - sub
        return np.einsum('jid,jid->ji', diff, diff)

    def sdc_tables(self):
        """S[j, a, b] = squared distance between centroids a and b of sub-codebook j."""
        C = self.codebooks.astype(np.float64)
        diff = C[:, :, None, :] - C[:, None, :, :]
        return np.einsum('jabd,jabd->jab', diff, diff)

    def mse(self, X, codes=None):
        """Mean squared reconstruction error on X, and its M per-subspace parts (codes: those of X, if
        already computed)."""
        Xr = self.rotate(X)
        rec = self.decode(self.encode(Xr, rotated=True) if codes is None else codes, rotated=True)
        diff = Xr.astype(np.float64) - rec.astype(np.float64)
        parts = [float(np.einsum('ij,ij->', diff[:, j * self.dsub:(j + 1) * self.dsub],
                                 diff[:, j * self.dsub:(j + 1) * self.dsub]) / len(X)) for j in range(self.M)]
        return float(np.sum(parts)), parts

    def codebook_nbytes(self):
        return self.codebooks.size * 4 + (0 if self.R is None else self.R.size * 4)


def scan(table, code_cols):
    """Sum of table[j, code_j] over j for every code: the M look-ups and adds of equation 13."""
    d = table[0][code_cols[0]].copy()
    for j in range(1, len(code_cols)):
        d += table[j][code_cols[j]]
    return d


def smallest(d, ids, k):
    """The k entries with the smallest d, ties broken by lower id; returns (ids, d) nearest first."""
    if len(d) > k:
        kth = np.partition(d, k - 1)[k - 1]
        keep = np.flatnonzero(d <= kth)
    else:
        keep = np.arange(len(d))
    order = np.lexsort((ids[keep], d[keep]))[:k]
    return ids[keep][order], d[keep][order]


class PQIndex:
    """Exhaustive search over product-quantizer codes (ADC or SDC), with optional exact re-ranking."""

    def __init__(self, pq, codes, vectors=None):
        self.pq, self.codes = pq, codes
        self.cols = [np.ascontiguousarray(codes[:, j]).astype(np.intp) for j in range(pq.M)]
        self.vectors = vectors
        self.stores_vectors = False
        self.ids = np.arange(len(codes))
        self.dist_comps = self.code_comps = None

    def estimates(self, q, mode='adc'):
        if mode == 'adc':
            return scan(self.pq.adc_table(q), self.cols)
        S = self.pq.sdc_tables() if not hasattr(self, '_sdc') else self._sdc
        self._sdc = S
        qc = self.pq.encode(np.asarray(q, dtype=np.float32)[None, :])[0]
        return scan(S[np.arange(self.pq.M), qc], self.cols)

    def search(self, queries, k, mode='adc', rerank=0):
        """rerank=R > 0: take the R best by estimated distance, order them by exact distance (needs the
        raw vectors, given at build time with keep_vectors=True)."""
        Q = np.asarray(queries, dtype=np.float32)
        out = np.full((len(Q), k), -1, dtype=np.int64)
        for i in range(len(Q)):
            d = self.estimates(Q[i], mode)
            if rerank:
                short, _ = smallest(d, self.ids, rerank)
                top, _ = ivf.topk_exact(Q[i], self.vectors[short], short, k)
            else:
                top, _ = smallest(d, self.ids, k)
            out[i, :len(top)] = top
        self.dist_comps = np.full(len(Q), self.pq.ks + rerank, dtype=np.int64)
        self.code_comps = np.full(len(Q), len(self.codes), dtype=np.int64)
        return out

    def nbytes(self):
        bits = int(np.ceil(np.log2(self.pq.ks)))
        return self.pq.codebook_nbytes() + (len(self.codes) * self.pq.M * bits + 7) // 8


def build(vectors, M=8, ks=256, seed=0, train=None, iters=20, rotation=None, keep_vectors=False):
    """rotation: None, or an orthogonal matrix R (for instance from opq_parametric or opq_nonparametric)."""
    vectors = np.asarray(vectors, dtype=np.float32)
    pq = ProductQuantizer(M, ks)
    pq.R = rotation
    pq.train(vectors if train is None else train, seed=seed, iters=iters)
    index = PQIndex(pq, pq.encode(vectors), vectors if keep_vectors else None)
    index.stores_vectors = keep_vectors
    return index


class IVFADC:
    """Inverted file whose lists hold product-quantizer codes of the residuals y - q_c(y)."""

    def __init__(self, flat, pq, codes, keep_vectors):
        self.flat, self.pq = flat, pq
        self.codes = codes[flat.order]                       # grouped by cell
        self.cols = [np.ascontiguousarray(self.codes[:, j]).astype(np.intp) for j in range(pq.M)]
        self.stores_vectors = keep_vectors
        self.dist_comps = self.code_comps = None

    def search(self, queries, k, nprobe=1, rerank=0):
        Q = np.asarray(queries, dtype=np.float32)
        f = self.flat
        order = f.cell_order(Q)[:, :nprobe]
        out = np.full((len(Q), k), -1, dtype=np.int64)
        dist = np.empty(len(Q), dtype=np.int64)
        code = np.empty(len(Q), dtype=np.int64)
        for i in range(len(Q)):
            ds, idl = [], []
            for c in order[i]:
                a, b = f.offsets[c], f.offsets[c + 1]
                if a == b:
                    continue
                table = self.pq.adc_table(Q[i] - f.centroids[c])
                ds.append(scan(table, [col[a:b] for col in self.cols]))
                idl.append(f.order[a:b])
            code[i] = sum(len(x) for x in idl)
            dist[i] = f.n_cells + nprobe * self.pq.ks + (min(rerank, code[i]) if rerank else 0)
            if not idl:
                continue
            d, ids = np.concatenate(ds), np.concatenate(idl)
            if rerank:
                short, _ = smallest(d, ids, rerank)
                top, _ = ivf.topk_exact(Q[i], f.vectors[short], short, k)
            else:
                top, _ = smallest(d, ids, k)
            out[i, :len(top)] = top
        self.dist_comps, self.code_comps = dist, code
        return out

    def nbytes(self):
        bits = int(np.ceil(np.log2(self.pq.ks)))
        return self.flat.nbytes() + self.pq.codebook_nbytes() + (len(self.codes) * self.pq.M * bits + 7) // 8


def build_ivfadc(vectors, n_cells, M=8, ks=256, seed=0, train=None, iters=20, keep_vectors=False, flat=None):
    """Coarse quantizer by k-means (seed), then one product quantizer trained on the residuals of the
    training vectors (sub-quantizer seeds 1000 * seed + j). An existing ivf.IVFFlat may be passed as flat."""
    vectors = np.asarray(vectors, dtype=np.float32)
    tr = vectors if train is None else np.asarray(train, dtype=np.float32)
    if flat is None:
        flat = ivf.build(vectors, n_cells, seed=seed, train=train, iters=iters)
    tr_assign = flat.assign if train is None else ivf.nearest_centroid(tr, flat.centroids)
    pq = ProductQuantizer(M, ks).train(tr - flat.centroids[tr_assign], seed=seed, iters=iters)
    codes = pq.encode(vectors - flat.centroids[flat.assign])
    return IVFADC(flat, pq, codes, keep_vectors)


# ---- optimized product quantization (Ge, He, Ke and Sun, 2013) ----

def procrustes(A, B):
    """The orthogonal R minimizing sum_i |R a_i - b_i|^2 over rows a_i of A and b_i of B:
    with A^T B = U S V^T, R = V U^T (the paper's equation 7 and the lines after it)."""
    U, _, Vt = np.linalg.svd(A.astype(np.float64).T @ B.astype(np.float64))
    return Vt.T @ U.T


def eigenvalue_allocation(X, M):
    """Parametric OPQ (section 3.2.4): principal directions, sorted by decreasing eigenvalue, are dealt one
    at a time to the bucket (subspace) with the smallest product of eigenvalues so far that is not full.
    Returns (R, eigenvalues in bucket order); row i of R is the direction of coordinate i of R x.
    The data are not centered by R; the covariance is computed about the mean.

    A reading of the paper: the products are formed from the eigenvalues divided by the smallest
    eigenvalue, so that every factor is at least 1 and an empty bucket (product 1) has the smallest
    product. With raw eigenvalues below 1, as unit vectors have, the rule as printed would keep adding
    to the bucket that already has the most; the final criterion (equal products over buckets of equal
    size) does not depend on the scale, only the greedy path does."""
    X = np.asarray(X, dtype=np.float64)
    dim = X.shape[1]
    cap = dim // M
    w, V = np.linalg.eigh(np.cov(X, rowvar=False))
    order = np.argsort(-w, kind='stable')
    w, V = np.maximum(w[order], 1e-30), V[:, order]
    logw = np.log(w / w.min())
    buckets = [[] for _ in range(M)]
    logprod = np.zeros(M)
    for i in range(dim):
        open_b = [b for b in range(M) if len(buckets[b]) < cap]
        b = min(open_b, key=lambda t: (logprod[t], t))
        buckets[b].append(i)
        logprod[b] += logw[i]
    idx = [i for b in buckets for i in b]
    return V[:, idx].T.copy(), w[idx]


def opq_nonparametric(X, M, ks, seed=0, outer=30, init=None, kmeans_iters=20):
    """Algorithm 1 of the paper: alternate one k-means iteration per subspace on the rotated data with a
    Procrustes solve for R. Starts from `init` (default the identity) and a product quantizer trained on
    the rotated data. Returns (pq with pq.R set, list of distortions per outer iteration)."""
    X = np.asarray(X, dtype=np.float32)
    dim = X.shape[1]
    R = np.eye(dim) if init is None else np.asarray(init, dtype=np.float64)
    pq = ProductQuantizer(M, ks)
    pq.R = R
    pq.train(X, seed=seed, iters=kmeans_iters)
    history = []
    Xd = X.astype(np.float64)
    Xr = (Xd @ pq.R.T).astype(np.float32)
    codes = pq.encode(Xr, rotated=True)
    for _ in range(outer):
        Y = pq.decode(codes, rotated=True)
        pq.R = procrustes(Xd, Y)                             # step (ii), line 8: best rotation for these codewords
        Xr = (Xd @ pq.R.T).astype(np.float32)                # line 3
        for j in range(M):                                   # line 5: centroids = means of their members
            sub = Xr[:, j * pq.dsub:(j + 1) * pq.dsub].astype(np.float64)
            sums = np.zeros((ks, pq.dsub))
            np.add.at(sums, codes[:, j], sub)
            cnt = np.bincount(codes[:, j], minlength=ks)
            nz = cnt > 0
            pq.codebooks[j][nz] = (sums[nz] / cnt[nz, None]).astype(np.float32)
        codes = pq.encode(Xr, rotated=True)                  # line 6: reassignment
        diff = Xr.astype(np.float64) - pq.decode(codes, rotated=True)
        history.append(float(np.einsum('ij,ij->', diff, diff) / len(X)))
    return pq, history
