"""Seeded runs for the article `vector-search-on-disk-and-with-filters`: filtered search six ways
(before, after and during the graph search), beam search as DiskANN reads a disk, and anisotropic vector
quantization, all on the shared GloVe vectors (vecdata.py) at n_base = 5,000 (the 5,000 most frequent base
words) with every tenth of the 1,000 shared queries (100 queries), k = 10.

    python tools/experiments/vectors/filters_runs.py            # seeds 0 to 29, resumable
    python tools/experiments/vectors/filters_runs.py 0 1        # only these seeds
    python tools/experiments/vectors/filters_runs.py --check 0  # recompute seed 0 and compare with the file

Per seed the script takes the HNSW graph of hnsw_runs.py's 'base' configuration for that seed (M = 16,
efConstruction = 100; loaded from the temp cache, rebuilt if missing) and writes integer counts to
data/filters-runs.json. The article script computes medians and quartiles from them.

1. FILTERS. A filter is a set of base ids that pass. Two kinds, each at selectivity
   s in {0.5, 0.2, 0.1, 0.05, 0.02, 0.01} (s N passing vectors):
     random     a subset drawn uniformly by default_rng(5000 + seed);
     clustered  the s N base vectors nearest to an anchor, a base vector drawn by default_rng(6000 + seed)
                (the same anchor for every s, so the sets are nested).
   The truth for a filtered query is the 10 nearest PASSING base vectors (exact scan, ties by lower id).
   Strategies:
     pre        scan the passing vectors: exact, s N distance computations;
     post-100   unfiltered HNSW search with efSearch = 100, keep the first 10 results that pass;
     post-2k/s  the same with efSearch = ceil(2 k / s) (40, 100, 200, 400, 1,000, 2,000);
     during-a   one search of layer 0 in which every element is traversed but only passing elements
                enter the result list W (size 20); it runs until W is full and no closer candidate is left;
     during-b   the same, but links to elements that fail the filter are not followed at all (the
                enter element of layer 0 is expanded whatever its label);
     during-c   as during-b, with the neighbor lookup of ACORN-1 (Patel et al. 2024, section 5.3 and
                Fig. 4c) applied to this HNSW graph: the neighbors of an element are its one-hop and
                two-hop neighbors that pass the filter, lists taken nearest first (each neighbor, then that
                neighbor's passing neighbors), truncated to M = 16. This is the lookup rule only: ACORN builds its
                own, denser index, which is not reproduced here.
   The upper layers are searched as usual in every graph strategy. A filter check costs nothing here;
   the cost reported is distance computations.
2. BEAM SEARCH. DiskANN's search (Subramanya et al. 2019, Algorithm 1 with the beam of section 3.3) on
   layer 0 of the same graph, starting from the element the upper layers lead to: list size L = 50,
   beam width W in {1, 2, 4, 8}. Counts: rounds (one round = one round trip to the disk), elements read,
   distance computations, hits.
3. ANISOTROPIC VECTOR QUANTIZATION (Guo et al. 2020, section 4). One codebook of 256 codewords for the
   5,000 unit vectors: k-means (Lloyd, initial codewords = datapoints drawn by default_rng(7000 + seed),
   25 iterations), then the anisotropic iteration (assignment by the anisotropic loss with
   eta = 4.125, the paper's value for T = 0.2 in 100 dimensions, and the closed-form codeword update of
   Theorem 4.2; 10 iterations, started from the k-means codebook). For each codebook: sums of squared
   residuals (parallel, orthogonal), the squared error of the quantized dot product on the 100
   queries' true top-10 neighbors, on their pairs with dot product at least T = 0.2 and on all pairs, how
   many of the true top 10 are among the 100 highest quantized dot products (ties by lower id), and the
   same squared error for 2,000 queries drawn uniformly on the unit sphere (default_rng(8000 + seed)),
   the query distribution the paper's analysis assumes, on their pairs with dot product at least T. The script asserts that the anisotropic loss
   never increases from one step to the next, as the paper states.

NumPy only; either Python. About 1 to 2 minutes per seed on the shared machine.
"""
import heapq
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vecdata  # noqa: E402  (before numpy)

import numpy as np  # noqa: E402

import hnsw  # noqa: E402
import hnsw_runs  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, 'data', 'filters-runs.json')
N_BASE = 5000
K = 10
SELECTIVITIES = (0.5, 0.2, 0.1, 0.05, 0.02, 0.01)
EF_DURING = 20
BEAMS = (1, 2, 4, 8)
BEAM_L = 50
ETA = 4.125
THRESHOLD = 0.2
CODEWORDS = 256
SEEDS = list(range(30))

_ds = None


def data():
    global _ds
    if _ds is None:
        ds = vecdata.dataset(n_base=N_BASE)
        ds.q200 = np.ascontiguousarray(ds.queries[::10])      # the 100 queries used here
        ds.gt200 = ds.gt_ids[::10, :K]
        _ds = ds
    return _ds


def get_index(seed):
    ds = data()
    path = hnsw_runs.graph_path('base', seed)
    index = hnsw.load(path, ds.base) if os.path.exists(path) else hnsw_runs.build('base', seed)[1]
    # layer-0 neighbor lists ordered nearest first (ACORN stores its lists in that order); made once per
    # index, so these distance computations are not charged to any query
    index.ordered0 = {}
    for a, nb in index.nbrs[0].items():
        diff = index.X[nb] - index.X[a]
        index.ordered0[a] = nb[np.lexsort((nb, np.einsum('ij,ij->i', diff, diff)))]
    index.n_dist = index.n_hops = 0
    return index


# ---- filters --------------------------------------------------------------------------------------
def make_filters(seed):
    """{(kind, s): boolean mask over the base}."""
    ds = data()
    n = ds.n
    out = {}
    perm = np.random.default_rng(5000 + seed).permutation(n)
    anchor = int(np.random.default_rng(6000 + seed).integers(0, n))
    d = ((ds.base.astype(np.float64) - ds.base[anchor].astype(np.float64)) ** 2).sum(axis=1)
    near = np.lexsort((np.arange(n), d))                  # the anchor itself first
    for s in SELECTIVITIES:
        m = int(round(s * n))
        a = np.zeros(n, dtype=bool)
        a[perm[:m]] = True
        out[('random', s)] = a
        b = np.zeros(n, dtype=bool)
        b[near[:m]] = True
        out[('clustered', s)] = b
    return out, anchor


def filtered_truth(passes):
    ds = data()
    rows = np.flatnonzero(passes)
    ids, _ = vecdata.exact_search(ds.base[rows], ds.q200, K)
    return rows[ids]


def hits(found, truth):
    """Total number of true neighbors found, over the queries (found: list of id lists)."""
    return int(sum(len(set(f[:K]) & set(t.tolist())) for f, t in zip(found, truth)))


def descend(index, q):
    """The upper layers of Algorithm 5: the element at which layer 0 is entered, as [(distance, id)]."""
    ep = [(float(index._dist(q, np.array([index.ep]))[0]), index.ep)]
    for lc in range(index.L, 0, -1):
        ep = [index.search_layer(q, ep, 1, lc)[0]]
    return ep


def filtered_layer0(index, q, ep, ef, passes, restrict):
    """SEARCH-LAYER on layer 0 with a filter. Only passing elements enter W. With restrict=False every
    element is a candidate for traversal (during-a); with restrict=True links to failing elements are
    skipped before any distance is computed (during-b); with restrict='expand' the passing one-hop and
    two-hop neighbors are used, truncated to M (during-c). The search stops when W holds ef elements and
    the nearest candidate is farther than the furthest of them, or when the candidates run out."""
    index._epoch += 1
    epoch, tag, nb_of = index._epoch, index._tag, index.nbrs[0]
    for _, i in ep:
        tag[i] = epoch
    C = list(ep)
    heapq.heapify(C)
    W = [(-d, -i) for d, i in ep if passes[i]]
    heapq.heapify(W)
    while C:
        dc, c = heapq.heappop(C)
        if len(W) >= ef and dc > -W[0][0]:
            break
        nb = nb_of[c]
        index.n_hops += 1
        if restrict != 'expand':
            nb = nb[tag[nb] != epoch]
            if nb.size == 0:
                continue
            tag[nb] = epoch
        if restrict == 'expand':
            parts = []
            for x in index.ordered0[c].tolist():           # one-hop neighbors, nearest to c first
                if passes[x]:
                    parts.append(np.array([x]))            # the neighbor itself, if it passes,
                nx = index.ordered0[x]
                parts.append(nx[passes[nx]])               # then its passing neighbors (two hops from c)
            cat = np.concatenate(parts) if parts else np.empty(0, dtype=np.int64)
            _, first = np.unique(cat, return_index=True)
            cat = cat[np.sort(first)]                      # first occurrences, order kept
            cat = cat[cat != c][:index.M]                  # truncated to M, as ACORN bounds the degree in search
            nb = cat[tag[cat] != epoch]
            if nb.size == 0:
                continue
            tag[nb] = epoch
        elif restrict:
            nb = nb[passes[nb]]
            if nb.size == 0:
                continue
        d = index._dist(q, nb)
        for de, e in zip(d.tolist(), nb.tolist()):
            if len(W) < ef or de < -W[0][0]:
                heapq.heappush(C, (de, e))
                if passes[e]:
                    heapq.heappush(W, (-de, -e))
                    if len(W) > ef:
                        heapq.heappop(W)
    return [i for _, i in sorted((-nd, -ni) for nd, ni in W)]


def run_filters(index, seed):
    ds = data()
    filters, anchor = make_filters(seed)
    out = {'anchor': anchor}
    # unfiltered searches, shared by the post-filter strategies
    efs = sorted({100} | {int(math.ceil(2 * K / s)) for s in SELECTIVITIES})
    plain = {}
    for ef in efs:
        found = index.search(ds.q200, ef, ef=ef)
        plain[ef] = (found, int(index.dist_comps.sum()))
    for (kind, s), passes in filters.items():
        truth = filtered_truth(passes)
        rec = {'passing': int(passes.sum())}
        rec['pre'] = {'hits': K * len(truth), 'dist_comps': int(passes.sum()) * len(truth)}
        for label, ef in (('post-100', 100), ('post-2k/s', int(math.ceil(2 * K / s)))):
            found, cost = plain[ef]
            kept = [[i for i in row.tolist() if i >= 0 and passes[i]][:K] for row in found]
            rec[label] = {'ef': ef, 'hits': hits(kept, truth), 'dist_comps': cost,
                          'short': int(sum(len(r) < K for r in kept))}       # queries with fewer than k results
        for label, restrict in (('during-a', False), ('during-b', True), ('during-c', 'expand')):
            d0 = index.n_dist
            found = []
            for q in ds.q200:
                found.append(filtered_layer0(index, q, descend(index, q), EF_DURING, passes, restrict)[:K])
            rec[label] = {'hits': hits(found, truth), 'dist_comps': int(index.n_dist - d0),
                          'short': int(sum(len(r) < K for r in found))}
        out[f'{kind}|{s}'] = rec
    return out


# ---- beam search ----------------------------------------------------------------------------------
def beam_search(index, q, start, L, W):
    """GreedySearch of DiskANN (Algorithm 1) on layer 0 with beam width W. start: [(distance, id)].
    Returns (ids nearest first, rounds, elements read)."""
    nb_of = index.nbrs[0]
    dist = {i: d for d, i in start}
    cand = sorted(start)                # the list, at most L entries, nearest first
    expanded = set()
    rounds = reads = 0
    while True:
        front = [i for _, i in cand if i not in expanded][:W]
        if not front:
            break
        rounds += 1
        reads += len(front)
        new = []
        for p in front:
            expanded.add(p)
            for e in nb_of[p].tolist():
                if e not in dist:
                    dist[e] = None
                    new.append(e)
        if new:
            d = index._dist(q, np.array(new))
            for e, de in zip(new, d.tolist()):
                dist[e] = de
            cand = sorted(cand + list(zip(d.tolist(), new)))[:L]
    return [i for _, i in cand], rounds, reads


def run_beam(index):
    ds = data()
    out = {}
    for W in BEAMS:
        d0 = index.n_dist
        found, rounds, reads = [], 0, 0
        for q in ds.q200:
            ids, r, n = beam_search(index, q, descend(index, q), BEAM_L, W)
            found.append(ids[:K])
            rounds += r
            reads += n
        out[str(W)] = {'hits': hits(found, ds.gt200), 'rounds': rounds, 'reads': reads,
                       'dist_comps': int(index.n_dist - d0)}
    return out


# ---- anisotropic vector quantization --------------------------------------------------------------
def kmeans(X, k, seed, iters=25):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), size=k, replace=False)].copy()
    for _ in range(iters):
        d = (C * C).sum(axis=1)[None, :] - 2.0 * (X @ C.T)
        a = d.argmin(axis=1)
        for j in range(k):
            members = X[a == j]
            if len(members):
                C[j] = members.mean(axis=0)
    d = (C * C).sum(axis=1)[None, :] - 2.0 * (X @ C.T)
    return C, d.argmin(axis=1)


def aniso_parts(X, C):
    """For unit rows X and codewords C: matrices (N, k) of the squared parallel and orthogonal residuals
    of x - c. The parallel residual is ((x - c).x) x, so its square is (1 - c.x)^2."""
    G = X @ C.T
    par = (1.0 - G) ** 2
    tot = 1.0 - 2.0 * G + (C * C).sum(axis=1)[None, :]
    return par, np.maximum(tot - par, 0.0)


def aniso_loss(X, C, a, eta):
    par, orth = aniso_parts(X, C)
    idx = np.arange(len(X))
    return float(math.fsum((eta * par[idx, a] + orth[idx, a]).tolist()))


def anisotropic_vq(X, C0, eta, iters=10):
    """Guo et al. (2020), section 4: alternate the assignment by the anisotropic loss and the update of
    Theorem 4.2, which for unit vectors with h_par = eta and h_orth = 1 reads
        c_j = (n_j I + (eta - 1) sum x x^T)^(-1) eta sum x      (sums over the datapoints assigned to j)."""
    C = C0.copy()
    dim = X.shape[1]
    losses = []
    a = None
    for _ in range(iters):
        par, orth = aniso_parts(X, C)
        a = (eta * par + orth).argmin(axis=1)                      # partition assignment step
        losses.append(aniso_loss(X, C, a, eta))
        for j in range(len(C)):                                    # codebook update step
            members = X[a == j]
            if len(members):
                A = len(members) * np.eye(dim) + (eta - 1.0) * (members.T @ members)
                C[j] = np.linalg.solve(A, eta * members.sum(axis=0))
        losses.append(aniso_loss(X, C, a, eta))
    par, orth = aniso_parts(X, C)
    a = (eta * par + orth).argmin(axis=1)
    losses.append(aniso_loss(X, C, a, eta))
    return C, a, losses


def run_quantization(seed):
    ds = data()
    X = ds.base.astype(np.float64)
    Q = ds.q200.astype(np.float64)
    exact = Q @ X.T
    U = np.random.default_rng(8000 + seed).standard_normal((2000, X.shape[1]))
    U /= np.linalg.norm(U, axis=1, keepdims=True)
    exact_u = U @ X.T
    high, high_u = exact >= THRESHOLD, exact_u >= THRESHOLD
    out_pairs = {'pairs_real_T': int(high.sum()), 'pairs_uniform_T': int(high_u.sum())}
    Ck, ak = kmeans(X, CODEWORDS, 7000 + seed)
    Ca, aa, losses = anisotropic_vq(X, Ck, ETA)
    assert all(b <= a * (1 + 1e-12) for a, b in zip(losses, losses[1:])), losses
    out = {'aniso_loss_first': losses[0], 'aniso_loss_last': losses[-1], **out_pairs}
    idx = np.arange(len(X))
    rows = np.arange(len(Q))[:, None]
    for label, C, a in (('kmeans', Ck, ak), ('anisotropic', Ca, aa)):
        par, orth = aniso_parts(X, C)
        approx = Q @ C[a].T
        err = (exact - approx) ** 2
        err_u = (exact_u - U @ C[a].T) ** 2
        order = np.lexsort((np.broadcast_to(idx, approx.shape), -approx), axis=1)[:, :100]
        top = [set(r.tolist()) for r in order]
        out[label] = {
            'parallel': float(math.fsum(par[idx, a].tolist())),
            'orthogonal': float(math.fsum(orth[idx, a].tolist())),
            'ip_error_top10': float(math.fsum(err[rows, ds.gt200].ravel().tolist())),     # 1,000 pairs
            'ip_error_all': float(math.fsum(err.ravel().tolist())),                       # 500,000 pairs
            'ip_error_real_T': float(math.fsum(err[high].tolist())),
            'ip_error_uniform_T': float(math.fsum(err_u[high_u].tolist())),
            'ip_error_uniform_all': float(math.fsum(err_u.ravel().tolist())),
            'top10_in_100': int(sum(len(t & set(g.tolist())) for t, g in zip(top, ds.gt200))),
            'codeword_norm_mean': float(np.sqrt((C[a] ** 2).sum(axis=1)).mean()),
        }
    return out


def measure(seed):
    index = get_index(seed)
    t = time.time()
    rec = {'filters': run_filters(index, seed), 'beam': run_beam(index), 'quantization': run_quantization(seed)}
    rec['seconds'] = round(time.time() - t, 1)
    return rec


def close(a, b):
    """Equality of two records: integers exactly, floats to 1e-9 relative (BLAS builds differ in the last bits)."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a if k != 'seconds')
    if isinstance(a, float) or isinstance(b, float):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


def load():
    with open(PATH, encoding='utf-8') as f:
        return json.load(f)


def main(argv):
    check = argv[:1] == ['--check']
    if check:
        argv = argv[1:]
    seeds = [int(s) for s in argv] or SEEDS
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    out = load() if os.path.exists(PATH) else {'seeds': {}}
    for seed in seeds:
        if check:
            assert close(json.loads(json.dumps(measure(seed))), out['seeds'][str(seed)]), seed
            print(f'seed {seed}: reproduces the stored record')
            continue
        if str(seed) in out['seeds']:
            continue
        rec = measure(seed)
        out['seeds'][str(seed)] = rec
        tmp = PATH + f'.{os.getpid()}.tmp'
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(out, f, sort_keys=True, separators=(',', ':'))
        for attempt in range(50):                # on Windows the target may be open for reading for a moment
            try:
                os.replace(tmp, PATH)
                break
            except PermissionError:
                time.sleep(0.2)
        else:
            raise PermissionError(PATH)
        f = rec['filters']
        print(f"seed {seed}: {rec['seconds']} s; random s=0.05: post-100 {f['random|0.05']['post-100']['hits']}, "
              f"during-a {f['random|0.05']['during-a']['hits']}, during-b {f['random|0.05']['during-b']['hits']}, during-c {f['random|0.05']['during-c']['hits']} of 1000; "
              f"clustered s=0.05: post-100 {f['clustered|0.05']['post-100']['hits']}, during-a "
              f"{f['clustered|0.05']['during-a']['hits']}, during-b {f['clustered|0.05']['during-b']['hits']}", flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
