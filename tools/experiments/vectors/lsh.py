"""Random-hyperplane locality-sensitive hashing for angular (cosine) nearest neighbor search, in NumPy.

Follows Charikar (2002), "Similarity estimation techniques from rounding algorithms" (the hash
h(x) = 1 if g.x >= 0 else 0 for a direction g with independent standard normal coordinates, which
collides with probability 1 - theta/pi) and the table construction of Indyk and Motwani (1998) as
set out by Har-Peled, Indyk and Motwani (2012, section 3.2): b tables, each keyed by r concatenated
hash bits; a query is compared with every vector that shares its key in at least one table.

In the papers r is called k and b is called L; the names here are those of the library article
`near-duplicate-detection` (b bands of r rows).

Common interface of the Vector Search index modules:

    index = build(vectors, r=16, b=32, seed=0)
    ids = index.search(queries, k, tables=None)   # int array nq x k, nearest first, -1 where short
    index.candidates    # after a search: distinct vectors compared with the query, per query
    index.hash_evals    # after a search: hyperplane dot products per query (r * tables used)
    index.dist_comps    # candidates + hash_evals: the common count of m-dimensional evaluations
    index.nbytes()      # bytes of the tables and hyperplanes, raw vectors excluded
    index.stores_vectors  # True

`tables=t` uses only the first t of the b tables. Because NumPy fills the hyperplane array in order,
the first t tables of build(..., b=B, seed=s) are exactly the tables of build(..., b=t, seed=s), so
one build serves every smaller b.

Other functions: hash_bits(vectors, planes) and bucket_ids(...) for the experiments that count
collisions directly. Candidates are re-ranked by exact squared Euclidean distance in float64, ties
by lower id. Needs NumPy only (either the system Python or the repository environment).
"""
import math

import numpy as np

CHUNK = 20000


def draw_planes(m, r, b, seed):
    """b * r hyperplane normals with independent standard normal coordinates, shape (b, r, m)."""
    return np.random.default_rng(seed).standard_normal((b, r, m)).astype(np.float32)


def sign_bits(X, P, exact_count=None):
    """Exact signs of the dot products of float32 rows X (n, m) with float32 hyperplanes P (p, m):
    bool (n, p), True where the exact value of sum_i x_i g_i is >= 0 (Charikar's convention).

    The products are formed in float64, where each x_i * g_i of two float32 numbers is exact. The
    float64 sum has a rounding error of at most about m * 2^-53 * |x| |g|; wherever the computed sum
    is within 64 times that bound of zero, the sign is settled by math.fsum over the exact products,
    which is correctly rounded and so has the sign of the exact sum. The result therefore does not
    depend on the BLAS library, its thread count or the batch shape, and is the same rule for base
    vectors and queries. exact_count: a list that receives the number of entries settled by fsum
    (for the self-check; it does not affect the result)."""
    X = np.asarray(X, dtype=np.float32)
    P = np.asarray(P, dtype=np.float32)
    X64, P64 = X.astype(np.float64), P.astype(np.float64)
    S = X64 @ P64.T
    bits = S >= 0
    bound = 64 * X.shape[1] * 2.0 ** -53
    thr = bound * np.sqrt(np.einsum('ij,ij->i', X64, X64))[:, None] * np.sqrt(np.einsum('ij,ij->i', P64, P64))[None, :]
    near = np.nonzero(np.abs(S) <= thr)
    for i, j in zip(*near):
        bits[i, j] = math.fsum((X64[i] * P64[j]).tolist()) >= 0
    if exact_count is not None:
        exact_count.append(len(near[0]))
    return bits


def hash_bits(vectors, planes):
    """Bits of each vector under each hyperplane: bool array (n, number of planes); planes (p, m).
    A bit is 1 when the dot product is >= 0, decided exactly (see sign_bits)."""
    X = np.asarray(vectors, dtype=np.float32)
    out = np.empty((len(X), planes.shape[0]), dtype=bool)
    for s in range(0, len(X), CHUNK):
        out[s:s + CHUNK] = sign_bits(X[s:s + CHUNK], planes)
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
    (n, t) int32. The bits are the exact signs of sign_bits(); they are packed by one float32 matrix
    product: a key below 2^24 is an integer that float32 holds exactly, and so is every partial sum
    of its bits. Equal to table_keys() table by table (asserted in the self-check)."""
    t, r, m = planes_block.shape
    assert r <= 24
    X = np.asarray(vectors, dtype=np.float32)
    P = planes_block.reshape(t * r, m)
    Wt = np.zeros((t * r, t), dtype=np.float32)
    for j in range(t):
        Wt[j * r:(j + 1) * r, j] = 2.0 ** np.arange(r)
    out = np.empty((len(X), t), dtype=np.int32)
    for s in range(0, len(X), 50000):
        out[s:s + 50000] = sign_bits(X[s:s + 50000], P).astype(np.float32) @ Wt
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
    from fractions import Fraction

    def exact_sign(x, gg):
        return sum(Fraction(float(a_)) * Fraction(float(b_)) for a_, b_ in zip(x, gg)) >= 0

    # exact signs: a vector orthogonal to a hyperplane up to float32 rounding, and its negative (their dot
    # products, near 1e-7, are still far outside the threshold of the exact branch, so the plain sum
    # decides them), and the zero vector (which takes the exact branch); all against rational arithmetic
    g = rng.standard_normal((1, 30)).astype(np.float32)
    y = rng.standard_normal(30).astype(np.float32)
    g64, y64 = g[0].astype(np.float64), y.astype(np.float64)
    y_perp = (y64 - (y64 @ g64) / (g64 @ g64) * g64).astype(np.float32)
    for v in (y_perp, -y_perp, np.zeros(30, dtype=np.float32)):
        assert sign_bits(v[None, :], g)[0, 0] == exact_sign(v, g[0])

    # Cases that DO reach the fsum branch, checked against rational arithmetic. Fifteen pairs of
    # coordinates cancel exactly (x_2k = a g_2k+1, x_2k+1 = -a g_2k, all integers that float32 holds),
    # with products near 2^30; the last coordinate adds a nonzero term of size about 2^-40 (or zero),
    # so the exact dot product is tiny or zero while the partial sums are huge. A plain float64 sum
    # can lose the last term entirely; the rule must still return the exact sign.
    taken = naive_wrong = negatives = 0
    for trial in range(600):
        gg = rng.integers(1, 2 ** 11, size=31) * rng.choice([-1, 1], size=31)
        x = np.zeros(31)
        for k_ in range(15):
            a_ = int(rng.integers(1, 2 ** 10)) * int(rng.choice([-1, 1]))
            x[2 * k_], x[2 * k_ + 1] = a_ * gg[2 * k_ + 1], -a_ * gg[2 * k_]
        x[30] = 0.0 if trial % 6 == 0 else float(rng.choice([-1, 1])) * float(rng.integers(1, 9)) * 2.0 ** -40
        perm = rng.permutation(31)                     # so the tiny term is not always added last
        x32, g32 = x[perm].astype(np.float32), gg[perm].astype(np.float32)
        assert np.array_equal(x32.astype(np.float64), x[perm]) and np.array_equal(g32.astype(np.float64), gg[perm])
        want = exact_sign(x32, g32)
        cnt = []
        got = sign_bits(x32[None, :], g32[None, :], exact_count=cnt)[0, 0]
        assert cnt == [1], 'the exact branch was not taken'
        assert got == want, (trial, got, want)
        taken += cnt[0]
        negatives += not want
        naive_wrong += ((x32.astype(np.float64) @ g32.astype(np.float64)) >= 0) != want
    assert taken == 600 and negatives > 100
    print(f'exact-sign branch: 600 constructed near-zero cases, all settled by fsum and equal to rational '
          f'arithmetic ({negatives} negative); a plain float64 dot product had the wrong sign in {naive_wrong}')
    for i in range(200):          # against rational arithmetic on random rows (far from zero)
        want = exact_sign(X[i], g[0])
        assert sign_bits(X[i:i + 1], g)[0, 0] == want
    # r = 1, b = 1: a bucket is a half-space
    one = build(X, r=1, b=1, seed=0)
    one.search(Q, 1)
    assert sum(one.n_buckets()) == 2
    print('lsh.py self-checks pass;', 'mean candidates (r=6, b=12):', big.candidates.mean())
