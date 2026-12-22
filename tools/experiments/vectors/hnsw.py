"""Hierarchical Navigable Small World graphs in NumPy, written from the paper's algorithm listings.

Source: Malkov and Yashunin (2020), "Efficient and robust approximate nearest neighbor search using
hierarchical navigable small world graphs", IEEE TPAMI 42(4); the listings are Algorithms 1 to 5 of the
arXiv version 1603.09320v4. The line numbers in the comments below are the paper's.

    Algorithm 1  INSERT                      -> HNSW.insert
    Algorithm 2  SEARCH-LAYER                -> HNSW.search_layer
    Algorithm 3  SELECT-NEIGHBORS-SIMPLE     -> HNSW._select_simple
    Algorithm 4  SELECT-NEIGHBORS-HEURISTIC  -> HNSW._select_heuristic
    Algorithm 5  K-NN-SEARCH                 -> HNSW.knn

Interface for the other Vector Search scripts:

    import hnsw
    index = hnsw.build(vectors, M=16, ef_construction=100, seed=0)   # vectors: (N, m) float32, row = id
    ids = index.search(queries, k=10, ef=50)     # (number of queries, k) int array, nearest first, -1 pads
    index.dist_comps     # after a search: distance computations per query (the common cost measure)
    index.hops           # after a search: elements whose neighborhood was evaluated, per query
    index.nbytes()       # bytes of the graph links, vectors excluded; index.stores_vectors is True
    index.build_dist_comps   # distance computations made by the build

Distances are squared Euclidean distances (the ranking is that of the Euclidean distance). For cosine
similarity, normalize the vectors and the queries to unit length first (metric='cosine' does it).
Ties are broken by the smaller id, so a build is a deterministic function of the vectors, the
insertion order and the seed.

Readings of the paper where the listing leaves a choice (also stated in the article):
  * line 4 of Algorithm 1 draws the level as floor(-ln(unif(0..1)) * mL); the uniform number is taken
    in (0, 1], so the logarithm is finite.
  * Algorithm 4, line 11, "e is closer to q compared to any element from R", is read as: the distance
    from e to q is strictly smaller than the distance from e to every element already in R.
  * Neighborhoods are stored and scanned in increasing id; line 12 of Algorithm 1 visits the new
    neighbors nearest first; with extendCandidates the base element is not added to its own candidates.
  * K-NN-SEARCH is run with ef >= K (ef is raised to K if smaller), since SEARCH-LAYER returns at
    most ef elements.
  * M_max0 defaults to 2M and mL to 1/ln(M), the paper's suggested values (section 4.1). M_max defaults
    to M, which is this module's choice: the paper gives no value for it.

Needs only NumPy; runs under the system Python and the repository environment alike.
"""
import heapq
import math

import numpy as np

__all__ = ['HNSW', 'build', 'search', 'save', 'load', 'exact_knn', 'recall_at_k']


class HNSW:
    def __init__(self, dim, capacity, M=16, ef_construction=100, M_max=None, M_max0=None, mL=None,
                 heuristic=True, extend_candidates=False, keep_pruned=False, seed=0):
        assert M >= 2
        self.dim = dim
        self.M = M
        self.ef_construction = ef_construction
        self.M_max = M if M_max is None else M_max
        self.M_max0 = 2 * M if M_max0 is None else M_max0
        self.mL = 1.0 / math.log(M) if mL is None else mL
        self.heuristic = heuristic
        self.extend_candidates = extend_candidates
        self.keep_pruned = keep_pruned
        self.rng = np.random.default_rng(seed)
        self.X = np.zeros((capacity, dim), dtype=np.float32)
        self.n = 0
        self.levels = []            # level of each element
        self.nbrs = [dict()]        # nbrs[lc][node] -> int32 array of neighbors at layer lc
        self.ep = -1                # enter point
        self.L = -1                 # its level, the top layer
        self._tag = np.zeros(capacity, dtype=np.int64)
        self._epoch = 0
        self.n_dist = 0             # distance computations since the counter was last reset
        self.n_hops = 0             # nodes whose neighborhood was evaluated (line 9 of Algorithm 2)
        self.dist_comps = self.hops = None
        self.metric, self.ids = 'l2', None

    # ---- distances -------------------------------------------------------------------------------
    def _dist(self, q, ids):
        diff = self.X[ids]
        diff -= q
        self.n_dist += len(ids)
        return np.einsum('ij,ij->i', diff, diff)

    # ---- Algorithm 2 -----------------------------------------------------------------------------
    def search_layer(self, q, eps, ef, lc):
        """eps: list of (distance, id). Returns the ef closest found elements as a list of
        (distance, id), nearest first."""
        self._epoch += 1
        epoch, tag, nb_of = self._epoch, self._tag, self.nbrs[lc]
        for _, i in eps:                                     # 1  v <- ep
            tag[i] = epoch
        C = list(eps)                                        # 2  C <- ep   (min-heap on distance)
        heapq.heapify(C)
        W = [(-d, -i) for d, i in eps]                       # 3  W <- ep   (max-heap on distance)
        heapq.heapify(W)
        while C:                                             # 4
            dc, c = heapq.heappop(C)                         # 5  nearest element of C
            if dc > -W[0][0]:                                # 6, 7  farther than the furthest of W
                break                                        # 8
            nb = nb_of[c]                                    # 9
            nb = nb[tag[nb] != epoch]                        # 10
            self.n_hops += 1
            if nb.size == 0:
                continue
            tag[nb] = epoch                                  # 11
            d = self._dist(q, nb)
            if len(W) >= ef:
                # W is full, so line 13 can only accept an element closer than the current furthest,
                # and that bound only tightens: dropping the others now changes nothing.
                keep = d < -W[0][0]
                d, nb = d[keep], nb[keep]
            for de, e in zip(d.tolist(), nb.tolist()):
                if len(W) < ef or de < -W[0][0]:             # 12, 13
                    heapq.heappush(C, (de, e))               # 14
                    heapq.heappush(W, (-de, -e))             # 15
                    if len(W) > ef:                          # 16
                        heapq.heappop(W)                     # 17
        return sorted((-nd, -ni) for nd, ni in W)            # 18

    # ---- Algorithm 3 -----------------------------------------------------------------------------
    @staticmethod
    def _select_simple(cands, M):
        return sorted(cands)[:M]

    # ---- Algorithm 4 -----------------------------------------------------------------------------
    def _select_heuristic(self, base, cands, M, lc, base_id):
        """base: vector of the base element; cands: list of (distance to base, id)."""
        if self.extend_candidates:                           # 3 to 7
            have = {i for _, i in cands}
            have.add(base_id)                                # the base is not its own neighbor
            extra = []
            for _, e in cands:
                for a in self.nbrs[lc][e].tolist():
                    if a not in have:
                        have.add(a)
                        extra.append(a)
            if extra:
                extra = np.array(extra, dtype=np.int64)
                cands = list(cands) + list(zip(self._dist(base, extra).tolist(), extra.tolist()))
        W = sorted(cands)                                    # 2  working queue, nearest first
        ids = np.array([i for _, i in W], dtype=np.int64)
        dq = [d for d, _ in W]
        V = self.X[ids]
        near_R = np.full(len(W), np.inf)                     # distance to the closest element of R
        R, Wd = [], []                                       # 1, 8
        for j in range(len(W)):                              # 9
            if len(R) >= M:
                break
            if dq[j] < near_R[j]:                            # 11  closer to q than to any element of R
                R.append(W[j])                               # 12
                diff = V - V[j]
                self.n_dist += len(W)
                np.minimum(near_R, np.einsum('ij,ij->i', diff, diff), out=near_R)
            else:
                Wd.append(W[j])                              # 14
        if self.keep_pruned:                                 # 15 to 17
            R.extend(Wd[:M - len(R)])
        return R

    def _select(self, base, cands, M, lc, base_id):
        if self.heuristic:
            return self._select_heuristic(base, cands, M, lc, base_id)
        return self._select_simple(cands, M)

    # ---- Algorithm 1 -----------------------------------------------------------------------------
    def draw_level(self):
        u = 1.0 - self.rng.random()                          # in (0, 1]
        return int(math.floor(-math.log(u) * self.mL))       # 4

    def insert(self, x, level=None):
        q_id = self.n
        q = np.asarray(x, dtype=np.float32)
        self.X[q_id] = q
        self.n += 1
        l = self.draw_level() if level is None else level    # 4
        self.levels.append(l)
        while len(self.nbrs) <= l:
            self.nbrs.append(dict())
        for lc in range(l + 1):
            self.nbrs[lc][q_id] = np.empty(0, dtype=np.int64)
        if self.ep < 0:                                      # the first element
            self.ep, self.L = q_id, l
            return q_id
        L = self.L                                           # 3
        ep = [(float(self._dist(q, np.array([self.ep]))[0]), self.ep)]   # 2
        for lc in range(L, l, -1):                           # 5
            W = self.search_layer(q, ep, 1, lc)              # 6
            ep = [W[0]]                                      # 7
        for lc in range(min(L, l), -1, -1):                  # 8
            W = self.search_layer(q, ep, self.ef_construction, lc)       # 9
            neighbors = self._select(q, W, self.M, lc, q_id)             # 10
            nb_of = self.nbrs[lc]
            nb_of[q_id] = np.sort(np.array([i for _, i in neighbors], dtype=np.int64))   # 11
            for _, e in neighbors:
                nb_of[e] = np.sort(np.append(nb_of[e], q_id))            # 11
            m_max = self.M_max0 if lc == 0 else self.M_max
            for _, e in sorted(neighbors):                               # 12  (nearest to q first)
                e_conn = nb_of[e]                                        # 13
                if len(e_conn) > m_max:                                  # 14
                    d = self._dist(self.X[e], e_conn)
                    new = self._select(self.X[e], list(zip(d.tolist(), e_conn.tolist())), m_max, lc, e)   # 15
                    nb_of[e] = np.sort(np.array([i for _, i in new], dtype=np.int64))                     # 16
            ep = W                                           # 17
        if l > L:                                            # 18
            self.ep, self.L = q_id, l                        # 19
        return q_id

    # ---- Algorithm 5 -----------------------------------------------------------------------------
    def knn(self, q, k, ef):
        """The k nearest found elements as a list of (distance, id), nearest first."""
        q = np.asarray(q, dtype=np.float32)
        ep = [(float(self._dist(q, np.array([self.ep]))[0]), self.ep)]   # 2
        for lc in range(self.L, 0, -1):                      # 4
            W = self.search_layer(q, ep, 1, lc)              # 5
            ep = [W[0]]                                      # 6
        W = self.search_layer(q, ep, max(ef, k), 0)          # 7
        return W[:k]                                         # 8

    def search(self, queries, k, ef=50, ef_search=None):
        """Row numbers of the k nearest found vectors for each query, nearest first: an int array
        (number of queries, k); -1 pads a row if fewer than k elements were reached. Afterwards
        self.dist_comps holds the number of distance computations made for each query and self.hops
        the number of elements whose neighborhood was evaluated. ef (alias ef_search) is the paper's ef."""
        if ef_search is not None:
            ef = ef_search
        queries = _prepare(queries, self.metric)
        out = np.full((len(queries), k), -1, dtype=np.int64)
        nd = np.zeros(len(queries), dtype=np.int64)
        nh = np.zeros(len(queries), dtype=np.int64)
        for j, q in enumerate(queries):
            d0, h0 = self.n_dist, self.n_hops
            res = self.knn(q, k, ef)
            out[j, :len(res)] = [i for _, i in res]
            nd[j], nh[j] = self.n_dist - d0, self.n_hops - h0
        self.dist_comps, self.hops = nd, nh
        if self.ids is not None:
            out = np.where(out >= 0, self.ids[np.maximum(out, 0)], -1)
        return out

    stores_vectors = True       # the raw vectors are needed at search time

    def nbytes(self):
        """Bytes of the graph as the paper counts them (section 4.2.3): M_max0 four-byte link slots
        per element on layer 0 and M_max slots per element on each higher layer it belongs to.
        The vectors themselves are not included."""
        upper = sum(len(layer) for layer in self.nbrs[1:])
        return 4 * (self.n * self.M_max0 + upper * self.M_max)

    # ---- inspection ------------------------------------------------------------------------------
    def degree(self, lc=0):
        return np.array([len(v) for v in self.nbrs[lc].values()])

    def n_links(self):
        return int(sum(len(v) for layer in self.nbrs for v in layer.values()))

    def edges(self, lc=0):
        """Directed edges (a, b) of layer lc, sorted."""
        return sorted((a, int(b)) for a, v in self.nbrs[lc].items() for b in v)


def _prepare(vectors, metric):
    v = np.ascontiguousarray(vectors, dtype=np.float32)
    if metric == 'cosine':
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
    else:
        assert metric == 'l2', metric
    return v


def build(vectors, order=None, levels=None, metric='l2', **params):
    """Insert the rows of `vectors` one at a time (in the given order of row numbers, default 0..N-1)
    and return the index. The id of a vector is its row number in `vectors`, whatever the order.
    `levels` (optional) fixes each row's level in place of the random draw.
    Parameters: M, ef_construction, M_max, M_max0, mL, heuristic, extend_candidates, keep_pruned, seed."""
    v = _prepare(vectors, metric)
    n = len(v)
    index = HNSW(v.shape[1], n, **params)
    index.metric = metric
    if order is None:
        for i in range(n):
            index.insert(v[i], None if levels is None else int(levels[i]))
        index.ids = None
    else:
        order = np.asarray(order)
        assert sorted(order.tolist()) == list(range(n))
        for i in order.tolist():
            index.insert(v[i], None if levels is None else int(levels[i]))
        index.ids = order.copy()      # internal id -> row number
    index.build_dist_comps = index.n_dist
    index.n_dist = index.n_hops = 0
    return index


def search(index, queries, k, **params):
    """index.search(queries, k, **params), for callers that prefer a function."""
    return index.search(queries, k, **params)


def save(index, path):
    """Write the graph (not the vectors) to an .npz file: levels, enter point and every neighbor list."""
    arrays = {'levels': np.array(index.levels, dtype=np.int64), 'ep': np.array([index.ep, index.L]),
              'params': np.array([index.M, index.M_max, index.M_max0, index.ef_construction])}
    if index.ids is not None:
        arrays['ids'] = index.ids
    for lc, layer in enumerate(index.nbrs):
        nodes = sorted(layer)
        arrays[f'nodes{lc}'] = np.array(nodes, dtype=np.int64)
        arrays[f'counts{lc}'] = np.array([len(layer[a]) for a in nodes], dtype=np.int64)
        arrays[f'links{lc}'] = (np.concatenate([layer[a] for a in nodes]) if nodes else np.empty(0, np.int64))
    np.savez_compressed(path, **arrays)


def load(path, vectors, metric='l2'):
    """Rebuild an index saved by save(); `vectors` are the rows it was built from."""
    z = np.load(path)
    v = _prepare(vectors, metric)
    M, M_max, M_max0, efc = (int(t) for t in z['params'])
    index = HNSW(v.shape[1], len(v), M=M, ef_construction=efc, M_max=M_max, M_max0=M_max0)
    index.metric = metric
    index.ids = z['ids'] if 'ids' in z else None
    index.X[:] = v if index.ids is None else v[index.ids]
    index.n = len(v)
    index.levels = z['levels'].tolist()
    index.ep, index.L = (int(t) for t in z['ep'])
    index.nbrs = []
    lc = 0
    while f'nodes{lc}' in z:
        nodes, counts, links = z[f'nodes{lc}'], z[f'counts{lc}'], z[f'links{lc}']
        ends = np.cumsum(counts)
        index.nbrs.append({int(a): links[e - c:e].copy() for a, c, e in zip(nodes, counts, ends)})
        lc += 1
    index.build_dist_comps = None
    return index


def exact_knn(vectors, queries, k, metric='l2', block=256):
    """Exact k nearest neighbors by a full scan (ties by smaller id): ids (queries, k)."""
    v = _prepare(vectors, metric).astype(np.float64)
    qs = _prepare(queries, metric).astype(np.float64)
    vn = np.einsum('ij,ij->i', v, v)
    out = np.empty((len(qs), k), dtype=np.int64)
    for s in range(0, len(qs), block):
        q = qs[s:s + block]
        d = vn[None, :] - 2.0 * (q @ v.T) + np.einsum('ij,ij->i', q, q)[:, None]
        part = np.argpartition(d, k - 1, axis=1)[:, :k]
        for r in range(len(q)):
            ids = part[r]
            out[s + r] = ids[np.lexsort((ids, d[r, ids]))]
    return out


def recall_at_k(found, truth):
    """Mean over the queries of |found row intersect truth row| / k, and the per-query values."""
    k = truth.shape[1]
    per = np.array([len(set(f.tolist()) & set(t.tolist())) / k for f, t in zip(found, truth)])
    return float(per.mean()), per
