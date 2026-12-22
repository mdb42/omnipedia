"""A k-d tree for exact nearest neighbor search, in NumPy.

Follows Friedman, Bentley and Finkel (1977), "An algorithm for finding best matches in logarithmic
expected time", ACM TOMS 3(3) (their "optimized k-d tree", built on Bentley 1975):

- Build. Each internal node splits its vectors on the coordinate with the largest spread (largest
  range, max - min) at the median value of that coordinate; a tie in spread goes to the lowest
  coordinate. A node with at most `leaf_size` vectors is a leaf (a "bucket").
- Search. Depth first, the child on the query's side of the split first. The other child is searched
  only if its cell (the box cut out by the splits above it) comes within the distance of the current
  k-th best vector: the paper's "bounds-overlap-ball" test. The squared distance from the query to a
  cell is kept incrementally, one offset per split coordinate.

The search is exact unless `max_leaves` stops it early (then it returns the best found in the first
`max_leaves` leaves visited).

Common interface of the Vector Search index modules:

    index = build(vectors, leaf_size=16)
    ids = index.search(queries, k, max_leaves=None)   # int array nq x k, nearest first, -1 where short
    index.dist_comps      # after a search: vectors whose distance to the query was computed, per query
    index.leaves_visited  # after a search: leaves opened, per query
    index.nbytes()        # bytes of the tree, raw vectors excluded
    index.stores_vectors  # True

Distances are squared Euclidean, computed in float64. Deterministic: no randomness.
Needs NumPy only (either the system Python or the repository environment).
"""
import heapq

import numpy as np


class KDTree:
    stores_vectors = True

    def __init__(self, vectors, leaf_size=16):
        self.X = np.ascontiguousarray(vectors, dtype=np.float32)
        self.X64 = self.X.astype(np.float64)
        self.leaf_size = int(leaf_size)
        n = len(self.X)
        self.perm = np.arange(n, dtype=np.int32)
        dim, val, left, right, start, end = [], [], [], [], [], []

        def new(s, e):
            dim.append(-1), val.append(0.0), left.append(-1), right.append(-1)
            start.append(s), end.append(e)
            return len(dim) - 1

        stack = [new(0, n)]
        self.depth = 0
        depth_of = {0: 0}
        while stack:
            node = stack.pop()
            s, e = start[node], end[node]
            if e - s <= self.leaf_size:
                continue
            ids = self.perm[s:e]
            P = self.X[ids]
            spread = P.max(axis=0) - P.min(axis=0)
            j = int(np.argmax(spread))
            if spread[j] == 0:          # all vectors identical: keep as one leaf
                continue
            mid = (e - s) // 2
            col = P[:, j]
            order = np.argpartition(col, mid)
            self.perm[s:e] = ids[order]
            # the split value: the smallest value on the right; vectors < value go left. Values
            # equal to the split value may sit on either side, which the search allows for (<=)
            v = float(col[order[mid]])
            dim[node], val[node] = j, v
            left[node], right[node] = new(s, s + mid), new(s + mid, e)
            depth_of[left[node]] = depth_of[right[node]] = depth_of[node] + 1
            self.depth = max(self.depth, depth_of[node] + 1)
            stack.extend((left[node], right[node]))
        self.dim = np.array(dim, dtype=np.int32)
        self.val = np.array(val, dtype=np.float64)
        self.left = np.array(left, dtype=np.int32)
        self.right = np.array(right, dtype=np.int32)
        self.start = np.array(start, dtype=np.int64)
        self.end = np.array(end, dtype=np.int64)
        self.n_leaves = int((self.dim < 0).sum())
        self.dist_comps = self.leaves_visited = None

    def nbytes(self):
        return int(self.perm.nbytes + self.dim.nbytes + self.val.nbytes + self.left.nbytes
                   + self.right.nbytes + self.start.nbytes + self.end.nbytes)

    def _one(self, q, k, max_leaves, trace=None):
        dim, val, left, right = self.dim, self.val, self.left, self.right
        heap = []                 # (-squared distance, -id): the worst of the best k on top
        comps = leaves = 0
        # stack entries: (node, squared distance from q to the node's cell, offsets). The offsets
        # are the distances from q to the cell along each coordinate that has pushed the cell away
        # (a dict: at most `depth` coordinates are non-zero); their squares sum to the cell distance.
        stack = [(0, 0.0, {})]
        while stack:
            node, rd, off = stack.pop()
            if len(heap) == k and rd > -heap[0][0]:
                if trace is not None:
                    trace.append(('prune', int(node), float(rd), float(-heap[0][0])))
                continue                       # bounds-overlap-ball test fails
            while dim[node] >= 0:
                j = dim[node]
                diff = q[j] - val[node]
                near, far = (left[node], right[node]) if diff < 0 else (right[node], left[node])
                old = off.get(j, 0.0)
                new = abs(diff)
                # the far cell is at least |diff| away along coordinate j (never less than before)
                if new > old:
                    frd = rd - old * old + new * new
                    foff = dict(off)
                    foff[j] = new
                else:
                    frd, foff = rd, off
                stack.append((far, frd, foff))
                node = near
            ids = self.perm[self.start[node]:self.end[node]]
            d = self.X64[ids] - q
            d2 = np.einsum('ij,ij->i', d, d)
            comps += len(ids)
            leaves += 1
            if trace is not None:
                trace.append(('leaf', int(node), float(rd), [int(i) for i in ids],
                              [float(v) for v in d2]))
            if len(heap) == k:
                # only vectors at least as near as the current k-th best can enter the heap
                keep = np.flatnonzero(d2 <= -heap[0][0])
                if len(keep) == 0:
                    if max_leaves is not None and leaves >= max_leaves:
                        break
                    continue
                d2, ids = d2[keep], ids[keep]
            for dist, i in zip(d2.tolist(), ids.tolist()):
                if len(heap) < k:
                    heapq.heappush(heap, (-dist, -i))
                elif (-dist, -i) > heap[0]:
                    heapq.heapreplace(heap, (-dist, -i))
            if max_leaves is not None and leaves >= max_leaves:
                break
        best = sorted((-a, -b) for a, b in heap)
        return [i for _, i in best], comps, leaves

    def cell_distances(self, q):
        """Euclidean distance from q to the cell of every leaf (0 for the leaf that contains q), in
        the order the leaves are numbered. No vectors are examined."""
        q = np.asarray(q, dtype=np.float64)
        out = []
        stack = [(0, 0.0, {})]
        while stack:
            node, rd, off = stack.pop()
            if self.dim[node] < 0:
                out.append((node, rd))
                continue
            j = self.dim[node]
            diff = q[j] - self.val[node]
            near, far = ((self.left[node], self.right[node]) if diff < 0
                         else (self.right[node], self.left[node]))
            old, new = off.get(j, 0.0), abs(diff)
            if new > old:
                foff = dict(off)
                foff[j] = new
                stack.append((far, rd - old * old + new * new, foff))
            else:
                stack.append((far, rd, off))
            stack.append((near, rd, off))
        out.sort()
        return np.sqrt(np.array([rd for _, rd in out]))

    def search(self, queries, k, max_leaves=None, trace=None):
        """trace: a list that receives, for the LAST query, ('leaf', node, squared cell distance, ids,
        squared distances) for each leaf opened and ('prune', node, squared cell distance, squared
        distance of the current k-th best) for each subtree skipped, in order."""
        Q = np.asarray(queries, dtype=np.float64)
        out = np.full((len(Q), k), -1, dtype=np.int64)
        self.dist_comps = np.zeros(len(Q), dtype=np.int64)
        self.leaves_visited = np.zeros(len(Q), dtype=np.int64)
        for t in range(len(Q)):
            if trace is not None:
                del trace[:]
            ids, comps, leaves = self._one(Q[t], k, max_leaves, trace)
            out[t, :len(ids)] = ids
            self.dist_comps[t], self.leaves_visited[t] = comps, leaves
        return out


def build(vectors, leaf_size=16):
    return KDTree(vectors, leaf_size=leaf_size)


if __name__ == '__main__':
    # self-check: exact answers on small random data in several dimensions, against a full scan
    for m in (1, 2, 3, 8, 20):
        rng = np.random.default_rng(m)
        X = rng.random((3000, m)).astype(np.float32)
        Q = rng.random((50, m)).astype(np.float32)
        tree = build(X, leaf_size=8)
        got = tree.search(Q, 5)
        d2 = ((Q[:, None, :].astype(np.float64) - X[None].astype(np.float64)) ** 2).sum(-1)
        want = np.array([np.lexsort((np.arange(len(X)), row))[:5] for row in d2])
        assert np.array_equal(got, want), m
        print(f'm={m:2d}: exact; depth {tree.depth}, leaves {tree.n_leaves}, '
              f'mean vectors examined {tree.dist_comps.mean():.0f} of {len(X)}')
    # duplicates and a split with many equal values
    X = np.repeat(np.arange(40, dtype=np.float32)[:, None] % 5, 3, axis=1)
    tree = build(X, leaf_size=4)
    got = tree.search(X[:5], 3)
    d2 = ((X[:5, None, :] - X[None]) ** 2).sum(-1)
    want = np.array([np.lexsort((np.arange(len(X)), row))[:3] for row in d2])
    assert np.array_equal(got, want)
    print('duplicates: exact')
