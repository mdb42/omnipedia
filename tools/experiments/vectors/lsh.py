"""Random-hyperplane locality-sensitive hashing for angular (cosine) nearest neighbor search, in NumPy.

Follows Charikar (2002), "Similarity estimation techniques from rounding algorithms" (the hash
h(x) = 1 if g.x >= 0 else 0 for a direction g with independent standard normal coordinates, which
collides with probability 1 - theta/pi) and the table construction of Indyk and Motwani (1998) as
set out by Har-Peled, Indyk and Motwani (2012, section 3.2): b tables, each keyed by r concatenated
hash bits; a query is compared with every vector that shares its key in at least one table.

In the papers r is called k and b is called L; the names here are those of the course article
`near-duplicate-detection` (b bands of r rows).

Common interface of the unit's index modules:

    index = build(vectors, r=16, b=32, seed=0)
    ids = index.search(queries, k, tables=None)   # int array nq x k, nearest first, -1 where short
    index.candidates    # after a search: distinct vectors compared with the query, per query
    index.hash_evals    # after a search: hyperplane dot products per query (r * tables used)
    index.dist_comps    # candidates + hash_evals: the unit's count of m-dimensional evaluations
    index.nbytes()      # bytes of the tables and hyperplanes, raw vectors excluded
    index.stores_vectors  # True

`tables=t` uses only the first t of the b tables. Because NumPy fills the hyperplane array in order,
the first t tables of build(..., b=B, seed=s) are exactly the tables of build(..., b=t, seed=s), so
one build serves every smaller b.

Other functions: hash_bits(vectors, planes) and bucket_ids(...) for the experiments that count
collisions directly. Candidates are re-ranked by exact squared Euclidean distance in float64, ties
by lower id. Needs NumPy only (either the system Python or the repository environment).
"""
import numpy as np

CHUNK = 20000


def draw_planes(m, r, b, seed):
    """b * r hyperplane normals with independent standard normal coordinates, shape (b, r, m)."""
    return np.random.default_rng(seed).standard_normal((b, r, m)).astype(np.float32)


def hash_bits(vectors, planes):
    """Bits of each vector under each hyperplane: bool array (n, number of planes); planes (p, m).
    A bit is 1 when the dot product is >= 0 (Charikar's convention)."""
    X = np.asarray(vectors, dtype=np.float32)
    P = np.ascontiguousarray(planes.T)
    out = np.empty((len(X), planes.shape[0]), dtype=bool)
    for s in range(0, len(X), CHUNK):
        out[s:s + CHUNK] = (X[s:s + CHUNK] @ P) >= 0
    return out


def keys_from_bits(bits, r):
    """Pack consecutive groups of r bits (r <= 62) into integer keys: (n, p) bool -> (n, p // r) int64."""
    n, p = bits.shape
    assert p % r == 0 and 1 <= r <= 62
    weights = (np.int64(1) << np.arange(r, dtype=np.int64))
    out = np.empty((n, p // r), dtype=np.int64)
    for t in range(p // r):
        out[:, t] = bits[:, t * r:(t + 1) * r].astype(np.int64) @ weights
    return out


def table_keys(vectors, planes_t):
    """Keys of the vectors in one table: planes_t is (r, m); returns (n,) int64."""
    return keys_from_bits(hash_bits(vectors, planes_t), planes_t.shape[0])[:, 0]


def block_keys(vectors, planes_block):
    """Keys of the vectors in several tables at once: planes_block is (t, r, m) with r <= 24; returns
    (n, t) int32. One float32 matrix product for the dot products and one for the packing: a key below
    2^24 is an integer that float32 holds exactly, and so is every partial sum of its bits. Equal to
    table_keys() table by table (asserted in the self-check); several times faster."""
    t, r, m = planes_block.shape
    assert r <= 24
    X = np.asarray(vectors, dtype=np.float32)
    P = np.ascontiguousarray(planes_block.reshape(t * r, m).T)
    Wt = np.zeros((t * r, t), dtype=np.float32)
    for j in range(t):
        Wt[j * r:(j + 1) * r, j] = 2.0 ** np.arange(r)
    out = np.empty((len(X), t), dtype=np.int32)
    for s in range(0, len(X), 100000):
        bits = ((X[s:s + 100000] @ P) >= 0).astype(np.float32)
        out[s:s + 100000] = bits @ Wt
    return out


class HyperplaneLSH:
    stores_vectors = True

    def __init__(self, vectors, r, b, seed):
        self.X = np.ascontiguousarray(vectors, dtype=np.float32)
        self.n, self.m = self.X.shape
        self.r, self.b, self.seed = int(r), int(b), seed
        self.planes = draw_planes(self.m, self.r, self.b, seed)              # (b, r, m)
        # one table = the ids sorted by key, the distinct keys, and where each key's run starts
        self.order, self.ukeys, self.starts = [], [], []
        for t in range(self.b):
            if self.r <= 24:
                if t % 8 == 0:
                    block = block_keys(self.X, self.planes[t:t + 8])
                keys = np.ascontiguousarray(block[:, t % 8]).astype(np.int64)
            else:
                keys = table_keys(self.X, self.planes[t])
            o = np.argsort(keys, kind='stable').astype(np.int32)
            u, first = np.unique(keys[o], return_index=True)
            self.order.append(o)
            self.ukeys.append(u)
            self.starts.append(np.append(first, self.n).astype(np.int64))
        self.candidates = self.hash_evals = self.dist_comps = None

    def nbytes(self, tables=None):
        t = self.b if tables is None else tables
        return int(sum(self.order[i].nbytes + self.ukeys[i].nbytes + self.starts[i].nbytes
                       for i in range(t)) + self.planes[:t].nbytes)

    def n_buckets(self, tables=None):
        t = self.b if tables is None else tables
        return [len(self.ukeys[i]) for i in range(t)]

    def query_keys(self, queries, tables=None):
        t = self.b if tables is None else tables
        if self.r <= 24:
            return np.concatenate([block_keys(queries, self.planes[s:min(s + 8, t)])
                                   for s in range(0, t, 8)], axis=1).astype(np.int64)
        bits = hash_bits(queries, self.planes[:t].reshape(t * self.r, self.m))
        return keys_from_bits(bits, self.r)                                  # (nq, t)

    def bucket(self, table, key):
        """Ids stored under key in the given table (an int32 view; empty if the key is absent)."""
        u = self.ukeys[table]
        pos = np.searchsorted(u, key)
        if pos == len(u) or u[pos] != key:
            return self.order[table][:0]
        return self.order[table][self.starts[table][pos]:self.starts[table][pos + 1]]

    def candidate_ids(self, qkeys):
        """Distinct ids sharing a key with the query in at least one table, sorted."""
        parts = [self.bucket(t, key) for t, key in enumerate(qkeys.tolist())]
        return np.unique(np.concatenate(parts)) if parts else np.empty(0, dtype=np.int32)

    def search(self, queries, k, tables=None):
        t = self.b if tables is None else int(tables)
        assert 1 <= t <= self.b
        Q = np.asarray(queries, dtype=np.float32)
        qkeys = self.query_keys(Q, t)
        out = np.full((len(Q), k), -1, dtype=np.int64)
        self.candidates = np.zeros(len(Q), dtype=np.int64)
        for i in range(len(Q)):
            cand = self.candidate_ids(qkeys[i])
            self.candidates[i] = len(cand)
            if len(cand) == 0:
                continue
            d = self.X[cand].astype(np.float64) - Q[i].astype(np.float64)
            d2 = np.einsum('ij,ij->i', d, d)
            top = np.lexsort((cand, d2))[:k]
            out[i, :len(top)] = cand[top]
        self.hash_evals = np.full(len(Q), self.r * t, dtype=np.int64)
        self.dist_comps = self.candidates + self.hash_evals
        return out


def build(vectors, r=16, b=32, seed=0):
    return HyperplaneLSH(vectors, r=r, b=b, seed=seed)


if __name__ == '__main__':
    # self-checks on small random unit vectors
    rng = np.random.default_rng(1)
    X = rng.standard_normal((5000, 30)).astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    Q = X[:20] + 0.05 * rng.standard_normal((20, 30)).astype(np.float32)
    big = build(X, r=6, b=12, seed=3)
    small = build(X, r=6, b=5, seed=3)
    assert np.array_equal(big.planes[:5], small.planes)                      # the prefix property
    assert np.array_equal(big.search(Q, 5, tables=5), small.search(Q, 5))
    # candidates are exactly the vectors that agree with the query on all r bits of some table
    bits_x = hash_bits(X, big.planes.reshape(-1, 30)).reshape(len(X), 12, 6)
    bits_q = hash_bits(Q, big.planes.reshape(-1, 30)).reshape(len(Q), 12, 6)
    got = big.search(Q, 5)
    for i in range(len(Q)):
        match = (bits_x == bits_q[i]).all(axis=2).any(axis=1)
        assert big.candidates[i] == match.sum()
        ids = np.flatnonzero(match)
        d2 = ((X[ids].astype(np.float64) - Q[i].astype(np.float64)) ** 2).sum(1)
        want = ids[np.lexsort((ids, d2))[:5]]
        assert np.array_equal(got[i, :len(want)], want)
    for rr in (1, 7, 16, 24):
        pl = draw_planes(30, rr, 5, 9)
        bk = block_keys(X, pl)
        for t in range(5):
            assert np.array_equal(bk[:, t], table_keys(X, pl[t]))
    # r = 1, b = 1: a bucket is a half-space
    one = build(X, r=1, b=1, seed=0)
    one.search(Q, 1)
    assert sum(one.n_buckets()) == 2
    print('lsh.py self-checks pass;', 'mean candidates (r=6, b=12):', big.candidates.mean())
