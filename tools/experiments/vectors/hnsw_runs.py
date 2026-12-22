"""Seeded HNSW runs on the shared GloVe vectors (vecdata.py), for the article `hnsw` (and reused by
`vector-search-on-disk-and-with-filters`).

Each named configuration builds the index of hnsw.py on vecdata.dataset(n_base=5000) (the 5,000 most
frequent base words; a pure-Python build of the full 399,000 is out of range for 30 seeds) once per seed
(seeds 0 to 29; the seed drives the level draws, and for 'shuffled' also the insertion order) and
searches the 1,000 shared queries for k = 10 at several values of efSearch. Results are integer counts
per seed, written to data/hnsw-runs-<config>.json after every seed, so a run can be resumed and the
article script (hnsw_article.py) can compute exact medians and quartiles from them.

    python tools/experiments/vectors/hnsw_runs.py base            # one configuration, all 30 seeds
    python tools/experiments/vectors/hnsw_runs.py base 0 1        # only seeds 0 and 1
    python tools/experiments/vectors/hnsw_runs.py --check base 0  # rebuild seed 0 and compare with the file

Configurations (M, efConstruction; everything else at the paper's suggested values unless named):
    base      16, 100     heuristic neighbor selection (Algorithm 4), mL = 1/ln M, file order
    m4, m8                M = 4, 8 at efConstruction 100
    efc25, efc50          efConstruction 25, 50 at M = 16
    simple                Algorithm 3 (the M nearest) in place of the heuristic
    flat                  mL = 0: every element on layer 0 only, no hierarchy
    shuffled              base with the insertion order shuffled by default_rng(1000 + seed)
    n1000                 base on the 1,000 most frequent base words
    flat1000              flat on the same
    clusters-simple, clusters-heuristic, clusters-extend
                          a synthetic set of 50 isolated clusters of 40 points in 8 dimensions (clustered_set),
                          M = 8, efConstruction 100, shuffled insertion order, 500 queries: Algorithm 3,
                          Algorithm 4, and Algorithm 4 with extendCandidates
    big, bigflat          base and flat on n_base = 50,000: ONE build each, seed 0 (several minutes each)

The 'base' graphs are also saved to <system temp>/vector-search-cache/hnsw-graphs/ for the filter
experiment of the other article, which rebuilds any that are missing.

Runtime on the shared machine (system Python 3.13): 20 to 40 s per seed for base at n_base = 5,000
depending on the load, so 10 to 20 minutes per configuration. NumPy only; either Python.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vecdata  # noqa: E402  (before numpy: caps BLAS threads)

import numpy as np  # noqa: E402

import hnsw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
GRAPHS = vecdata.CACHE / 'hnsw-graphs'
K = 10
EFS = (10, 25, 50, 100, 200)
SEEDS = list(range(30))

CONFIGS = {
    'base': dict(n_base=5000, M=16, ef_construction=100),
    'm4': dict(n_base=5000, M=4, ef_construction=100),
    'm8': dict(n_base=5000, M=8, ef_construction=100),
    'efc25': dict(n_base=5000, M=16, ef_construction=25),
    'efc50': dict(n_base=5000, M=16, ef_construction=50),
    'simple': dict(n_base=5000, M=16, ef_construction=100, heuristic=False),
    'flat': dict(n_base=5000, M=16, ef_construction=100, mL=0.0),
    'shuffled': dict(n_base=5000, M=16, ef_construction=100, shuffle=True),
    'n1000': dict(n_base=1000, M=16, ef_construction=100),
    'flat1000': dict(n_base=1000, M=16, ef_construction=100, mL=0.0),
    'clusters-simple': dict(n_base='clusters', M=8, ef_construction=100, heuristic=False, shuffle=True),
    'clusters-heuristic': dict(n_base='clusters', M=8, ef_construction=100, shuffle=True),
    'clusters-extend': dict(n_base='clusters', M=8, ef_construction=100, extend_candidates=True, shuffle=True),
    'big': dict(n_base=50000, M=16, ef_construction=100, seeds=[0]),
    'bigflat': dict(n_base=50000, M=16, ef_construction=100, mL=0.0, seeds=[0]),
}

_DS = {}


def clustered_set():
    """A synthetic set with isolated clusters, in the manner of the paper's Fig. 7: 50 centers uniform in
    [0, 100]^8, 40 base points around each (center plus standard normal noise), 500 queries drawn the same
    way around centers chosen at random; exact truth by a full scan. Fixed by one seed."""
    from types import SimpleNamespace
    rng = np.random.default_rng(20261117)
    centers = rng.uniform(0.0, 100.0, size=(50, 8))
    base = (np.repeat(centers, 40, axis=0) + rng.standard_normal((2000, 8))).astype(np.float32)
    queries = (centers[rng.integers(0, 50, size=500)] + rng.standard_normal((500, 8))).astype(np.float32)
    gt_ids, _ = vecdata.exact_search(base, queries, K)
    return SimpleNamespace(base=base, queries=queries, gt_ids=gt_ids, n=len(base))


def dataset(n_base):
    if n_base not in _DS:
        _DS[n_base] = clustered_set() if n_base == 'clusters' else vecdata.dataset(n_base=n_base)
    return _DS[n_base]


def graph_path(name, seed):
    return GRAPHS / f'{name}-seed{seed}.npz'


def build(name, seed):
    cfg = dict(CONFIGS[name])
    ds = dataset(cfg.pop('n_base'))
    cfg.pop('seeds', None)
    if cfg.pop('shuffle', False):
        cfg['order'] = np.random.default_rng(1000 + seed).permutation(ds.n)
    return ds, hnsw.build(ds.base, seed=seed, **cfg)


def graph_stats(index):
    """Counts that describe the built graph (internal ids)."""
    n = index.n
    indeg = np.zeros(n, dtype=np.int64)
    for a, v in index.nbrs[0].items():
        indeg[v] += 1
    seen, stack = {index.ep}, [index.ep]          # reachable from the enter point through any layer
    while stack:
        a = stack.pop()
        for lc in range(index.levels[a] + 1):
            for b in index.nbrs[lc][a].tolist():
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
    reach = np.zeros(n, dtype=bool)
    reach[list(seen)] = True
    return {
        'top_layer': int(index.L),
        'layer_sizes': [len(layer) for layer in index.nbrs],
        'links_layer0': int(index.degree(0).sum()),
        'links_upper': int(sum(len(v) for layer in index.nbrs[1:] for v in layer.values())),
        'max_degree0': int(index.degree(0).max()),
        'no_incoming_layer0': int((indeg == 0).sum()),
        'unreachable': int(n - reach.sum()),
        'nbytes': int(index.nbytes()),
        'build_dist_comps': int(index.build_dist_comps),
    }, reach


def measure(name, seed):
    t0 = time.time()
    ds, index = build(name, seed)
    t_build = time.time() - t0
    rec, reach = graph_stats(index)
    truth = ds.gt_ids[:, :K]
    rows_reach = reach if index.ids is None else reach[np.argsort(index.ids)]   # by row number
    rec['truth_unreachable'] = int((~rows_reach[truth]).sum())                # of the 1,000 x 10 true neighbors
    rec['searches'] = {}
    t0 = time.time()
    for ef in EFS + ((400,) if name.startswith('big') else ()):
        found = index.search(ds.queries, K, ef=ef)
        hits = np.rint(vecdata.recall_per_query(found, ds.gt_ids, K) * K).astype(np.int64)
        rec['searches'][str(ef)] = {
            'hits': int(hits.sum()),                                   # recall@10 = hits / (10 x number of queries)
            'hits_histogram': np.bincount(hits, minlength=K + 1).tolist(),   # queries with 0..10 found
            'top1': int((found[:, 0] == ds.gt_ids[:, 0]).sum()),       # queries whose first answer is the true nearest
            'dist_comps': int(index.dist_comps.sum()),
            'hops': int(index.hops.sum()),
        }
    rec['seconds_build'] = round(t_build, 1)
    rec['seconds_search'] = round(time.time() - t0, 1)
    if name == 'base':
        GRAPHS.mkdir(parents=True, exist_ok=True)
        hnsw.save(index, graph_path(name, seed))
    return rec


def comparable(rec):
    return {k: v for k, v in rec.items() if not k.startswith('seconds')}


def result_path(name):
    return os.path.join(DATA, f'hnsw-runs-{name}.json')


def load(name):
    with open(result_path(name), encoding='utf-8') as f:
        return json.load(f)


def main(argv):
    check = argv[:1] == ['--check']
    if check:
        argv = argv[1:]
    name = argv[0]
    seeds = [int(s) for s in argv[1:]] or CONFIGS[name].get('seeds', SEEDS)
    os.makedirs(DATA, exist_ok=True)
    path = result_path(name)
    out = load(name) if os.path.exists(path) else {'config': {k: v for k, v in CONFIGS[name].items()},
                                                   'k': K, 'seeds': {}}
    for seed in seeds:
        if check:
            rec = measure(name, seed)
            assert comparable(rec) == comparable(out['seeds'][str(seed)]), (name, seed)
            print(f'{name} seed {seed}: reproduces the stored counts')
            continue
        if str(seed) in out['seeds']:
            continue
        rec = measure(name, seed)
        if os.path.exists(path):                 # another process may have added seeds meanwhile
            out['seeds'].update(load(name)['seeds'])
        out['seeds'][str(seed)] = rec
        tmp = path + f'.{os.getpid()}.tmp'
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(out, f, sort_keys=True, separators=(',', ':'))
        for attempt in range(50):                # on Windows the target may be open for reading for a moment
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                time.sleep(0.2)
        else:
            raise PermissionError(path)
        s50 = rec['searches']['50']
        print(f"{name} seed {seed}: build {rec['seconds_build']} s, hits at ef 50 = {s50['hits']}, "
              f"distance computations {s50['dist_comps']}, unreachable {rec['unreachable']}",
              flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
