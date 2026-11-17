"""Checks of hnsw.py against a literal transcription of the paper's Algorithms 1 to 5.

`Literal` below follows the listings of Malkov and Yashunin (2020) line by line with Python sets and
no optimization: no heaps, no vectorized distances, no visited-tag array. Both implementations break
ties by the smaller id. On points with small integer coordinates every squared distance is an exact
integer in float32 and in Python arithmetic, so the two must build exactly the same graph and return
exactly the same search results; the script asserts that for every combination of the options
(neighbor selection by Algorithm 3 or 4, extendCandidates, keepPrunedConnections, several M, mL and
efConstruction), in 2, 3 and 8 dimensions, with many tied distances. It then checks properties that
follow from the listings: degree bounds, no self-loops, the enter point on the top layer, nested
layers, and that a search with ef = N returns the exact neighbors among the elements reachable on
layer 0 (it also prints how many elements are unreachable).

Run: python tools/experiments/vectors/hnsw_check.py      (NumPy only; about a minute)
"""
import itertools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hnsw  # noqa: E402


class Literal:
    """Algorithms 1 to 5 as printed. Elements are ids; self.pts[id] is a tuple of integers."""

    def __init__(self, M, ef_construction, M_max, M_max0, mL, heuristic, extend, keep):
        self.M, self.efc, self.M_max, self.M_max0, self.mL = M, ef_construction, M_max, M_max0, mL
        self.heuristic, self.extend, self.keep = heuristic, extend, keep
        self.pts = []
        self.nb = []          # nb[lc][id] -> set
        self.ep, self.L = None, -1
        self.log = None       # a list collects trace lines when set

    def dist(self, a, b):
        return sum((x - y) ** 2 for x, y in zip(a, b))

    def d(self, q, e):
        return self.dist(q, self.pts[e])

    def search_layer(self, q, ep, ef, lc):
        v = set(ep)                                                   # 1
        C = set(ep)                                                   # 2
        W = set(ep)                                                   # 3
        while len(C) > 0:                                             # 4
            c = min(C, key=lambda e: (self.d(q, e), e))               # 5
            C.remove(c)
            f = max(W, key=lambda e: (self.d(q, e), e))               # 6
            if self.d(q, c) > self.d(q, f):                           # 7
                if self.log is not None:
                    self.log.append(('stop', lc, c, f))
                break                                                 # 8
            added = []
            for e in sorted(self.nb[lc][c]):                          # 9
                if e not in v:                                        # 10
                    v.add(e)                                          # 11
                    f = max(W, key=lambda x: (self.d(q, x), x))       # 12
                    if self.d(q, e) < self.d(q, f) or len(W) < ef:    # 13
                        C.add(e)                                      # 14
                        W.add(e)                                      # 15
                        added.append(e)
                        if len(W) > ef:                               # 16
                            W.remove(max(W, key=lambda x: (self.d(q, x), x)))   # 17
            if self.log is not None:
                self.log.append(('expand', lc, c, sorted(self.nb[lc][c]), added,
                                 sorted(W, key=lambda e: (self.d(q, e), e))))
        return W                                                      # 18

    def select_simple(self, q, C, M):
        return set(sorted(C, key=lambda e: (self.d(q, e), e))[:M])

    def select_heuristic(self, q, C, M, lc):
        R = []                                                        # 1
        W = set(C)                                                    # 2
        if self.extend:                                               # 3
            for e in sorted(C):                                       # 4
                for eadj in sorted(self.nb[lc][e]):                   # 5
                    if eadj not in W:                                 # 6
                        W.add(eadj)                                   # 7
        W.discard(self._base_id)
        Wd = []                                                       # 8
        while len(W) > 0 and len(R) < M:                              # 9
            e = min(W, key=lambda x: (self.d(q, x), x))               # 10
            W.remove(e)
            if all(self.d(q, e) < self.dist(self.pts[e], self.pts[r]) for r in R):   # 11
                R.append(e)                                           # 12
            else:
                Wd.append(e)                                          # 14
        if self.keep:                                                 # 15
            while len(Wd) > 0 and len(R) < M:                         # 16
                R.append(Wd.pop(0))                                   # 17  (Wd is in nearest-first order)
        return set(R)                                                 # 18

    def select(self, q, C, M, lc, base_id):
        self._base_id = base_id
        return self.select_heuristic(q, C, M, lc) if self.heuristic else self.select_simple(q, C, M)

    def insert(self, point, l):
        q = tuple(point)
        qid = len(self.pts)
        self.pts.append(q)
        while len(self.nb) <= l:
            self.nb.append(dict())
        for lc in range(l + 1):
            self.nb[lc][qid] = set()
        if self.ep is None:
            self.ep, self.L = qid, l
            return
        ep = {self.ep}                                                # 2
        L = self.L                                                    # 3
        for lc in range(L, l, -1):                                    # 5
            W = self.search_layer(q, ep, 1, lc)                       # 6
            ep = {min(W, key=lambda e: (self.d(q, e), e))}            # 7
        for lc in range(min(L, l), -1, -1):                           # 8
            W = self.search_layer(q, ep, self.efc, lc)                # 9
            neighbors = self.select(q, W, self.M, lc, qid)            # 10
            for e in neighbors:                                       # 11
                self.nb[lc][qid].add(e)
                self.nb[lc][e].add(qid)
            m_max = self.M_max0 if lc == 0 else self.M_max
            for e in sorted(neighbors, key=lambda x: (self.d(q, x), x)):   # 12
                e_conn = self.nb[lc][e]                               # 13
                if len(e_conn) > m_max:                               # 14
                    self.nb[lc][e] = self.select(self.pts[e], e_conn, m_max, lc, e)   # 15, 16
            ep = W                                                    # 17
        if l > L:                                                     # 18
            self.ep, self.L = qid, l                                  # 19

    def knn(self, q, K, ef):
        q = tuple(q)
        ep = {self.ep}                                                # 2
        for lc in range(self.L, 0, -1):                               # 4
            W = self.search_layer(q, ep, 1, lc)                       # 5
            ep = {min(W, key=lambda e: (self.d(q, e), e))}            # 6
        W = self.search_layer(q, ep, max(ef, K), 0)                   # 7
        return sorted(W, key=lambda e: (self.d(q, e), e))[:K]         # 8


def compare(seed, n, dim, side, M, efc, mL, heuristic, extend, keep):
    rng = np.random.default_rng(seed)
    pts = rng.integers(0, side, size=(n, dim))
    levels = [int(math.floor(-math.log(1.0 - u) * mL)) for u in rng.random(n)]
    fast = hnsw.build(pts, levels=levels, M=M, ef_construction=efc, mL=mL, heuristic=heuristic,
                      extend_candidates=extend, keep_pruned=keep)
    lit = Literal(M, efc, M, 2 * M, mL, heuristic, extend, keep)
    for p, l in zip(pts.tolist(), levels):
        lit.insert(p, l)
    assert fast.ep == lit.ep and fast.L == lit.L
    assert len(fast.nbrs) == len(lit.nb)
    for lc in range(len(lit.nb)):
        assert set(fast.nbrs[lc]) == set(lit.nb[lc])
        for node, s in lit.nb[lc].items():
            assert set(fast.nbrs[lc][node].tolist()) == s, (lc, node)
            assert node not in s
            assert len(s) <= (2 * M if lc == 0 else M)
            if lc > 0:
                assert node in lit.nb[lc - 1]                 # layers are nested
    assert max(levels) == fast.L and levels[fast.ep] == fast.L
    queries = rng.integers(0, side, size=(20, dim))
    for k, ef in ((1, 1), (3, 3), (5, 20)):
        got = fast.search(queries, k, ef=ef)
        for q, row in zip(queries.tolist(), got.tolist()):
            want = lit.knn(q, k, ef)
            assert [r for r in row if r >= 0] == want, (k, ef, row, want)
    return fast


def reachable_layer0(index):
    """Internal ids that a traversal of layer 0 from the enter point can reach."""
    seen, stack = {index.ep}, [index.ep]
    while stack:
        for b in index.nbrs[0][stack.pop()].tolist():
            if b not in seen:
                seen.add(b)
                stack.append(b)
    return seen


def main():
    cases = 0
    for (dim, side), M, efc, heuristic in itertools.product(((2, 12), (3, 6), (8, 3)), (2, 3, 5), (1, 4, 12),
                                                            (False, True)):
        for extend, keep in (((False, False), (False, True), (True, False), (True, True)) if heuristic
                             else ((False, False),)):
            for mL in (0.0, 1.0 / math.log(M), 1.5):
                compare(cases, 80, dim, side, M, efc, mL, heuristic, extend, keep)
                cases += 1
    print(f'{cases} configurations: the NumPy implementation and the literal transcription build identical '
          f'graphs and return identical results')

    # With ef = N the search on layer 0 evaluates every element reachable from where it enters, so its
    # answer is the exact answer among the reachable elements. (Links are directed and Algorithm 1 may
    # remove the link back to an element when a neighbor's list is shrunk, so some elements can be
    # unreachable: the count is printed.)
    rng = np.random.default_rng(7)
    data = rng.standard_normal((2000, 16)).astype(np.float32)
    queries = rng.standard_normal((50, 16)).astype(np.float32)
    k = 10
    for label, kw in (('default order', {}), ('explicit order', {'order': rng.permutation(len(data))}),
                      ('cosine', {'metric': 'cosine'})):
        index = hnsw.build(data, M=8, ef_construction=40, seed=1, **kw)
        base = hnsw._prepare(data, index.metric).astype(np.float64)
        qs = hnsw._prepare(queries, index.metric).astype(np.float64)
        reach = sorted(reachable_layer0(index))
        rows = np.array(reach) if index.ids is None else np.sort(index.ids[reach])
        d = ((qs[:, None, :] - base[rows][None, :, :]) ** 2).sum(axis=2)
        want = rows[np.argsort(d, axis=1, kind='stable')[:, :k]]
        full = index.search(queries, k, ef=len(data))
        assert np.array_equal(full, want), label
        r10 = hnsw.recall_at_k(index.search(queries, k, ef=10), want)[0]
        r100 = hnsw.recall_at_k(index.search(queries, k, ef=100), want)[0]
        assert r10 <= r100 <= 1.0
        assert index.dist_comps.shape == (50,) and (index.dist_comps > 0).all()
        assert index.nbytes() == 4 * (2000 * 16 + sum(len(x) for x in index.nbrs[1:]) * 8)
        print(f'2,000 Gaussian vectors, 16 dimensions, M = 8, efConstruction = 40, {label}: '
              f'{len(data) - len(reach)} elements unreachable on layer 0; ef = N returns the exact neighbors among '
              f'the reachable; recall@10 {r10:.3f} at ef = 10, {r100:.3f} at ef = 100')
    print('all checks passed')


if __name__ == '__main__':
    main()
