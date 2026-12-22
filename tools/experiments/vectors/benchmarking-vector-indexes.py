"""Numbers for the library article benchmarking-vector-indexes.

Six vector indexes on the GloVe vectors of vecdata.py, recall@10 against distance
computations per query, 1,000 queries, seeds 0 to 29 for every randomized index.

  --part n5000   the 5,000 most frequent base words: exact scan; k-d tree (kdtree.py, deterministic) with
                 a leaf budget; hyperplane LSH (lsh.py; r = 6 and 8, 1 to 64 tables); IVF-Flat (ivf.py,
                 K = 71); product quantization with re-ranking (pq.py, M = 10, k* = 256, the R best by
                 asymmetric distance re-ranked exactly); IVFADC with re-ranking (K = 71, M = 10, k* = 256
                 on the residuals; w cells, R re-ranked). HNSW is not run here: its counts are read from
                 data/hnsw-runs-base.json, written by hnsw_runs.py for the article hnsw (M = 16,
                 efConstruction = 100, the same 5,000 vectors, the same queries, 30 seeds).
  --part n50000  the 50,000 most frequent base words: LSH (r = 12), IVF-Flat (K = 224), product
                 quantization with re-ranking. HNSW from
                 data/hnsw-runs-big.json if that file exists (one build, seed 0).
  --part lsh     recompute the LSH rows of both sizes with the current lsh.py and count the changes.
  --part small   this site's passage vectors and Cranfield's abstracts (tools/experiments/dense/encode.py;
                 needs the repository environment): IVF-Flat with K = floor(sqrt(N)) cells, 30 seeds,
                 recall@10 against exact search of the same vectors.
  --part timing  wall-clock time of one query at a time on this machine, exact scan against IVF-Flat at
                 the smallest w whose recall@10 is at least 0.9 (seed 0), for GloVe subsets of 5,000 to
                 399,000 vectors and for the two small sets (the latter need the repository environment).
                 Scan and index are timed alternately, 9 rounds per run; every run APPENDS one session
                 to the results (the page uses three), and the page reports the median and the range
                 of the per-round ratio over all rounds. The page states the ranges; its checks assert
                 the stored values, which another run on another day will not reproduce.
  (no part)      reads data/benchmarking-vector-indexes.json and the JSON files of the other articles
                 and checks every number on the page.

Cost accounting: a distance computation is one full m-dimensional distance or dot product.
  scan N; k-d tree: vectors compared; LSH: candidates + r * tables hyperplane dot products;
  IVF-Flat: K + vectors on the probed lists; PQ with re-ranking: k* (the M tables of k* entries are
  the arithmetic of k* full distances) + R, and N codes scanned (M table look-ups each), reported
  separately; IVFADC with re-ranking: K + w k* + min(R, codes scanned), and the codes scanned;
  HNSW: as hnsw.py counts them.
  For the two compressed indexes the page also gives "distance-computation equivalents": distance
  computations plus codes scanned times M/m = 1/10 (a scanned code costs M look-ups and adds where a
  distance costs m multiplications and adds); the cheapest-point table is ranked by that figure.
Recall counts for the two compressed indexes are computed from the identity "estimate = distance to the
reconstruction" with one matrix product per batch of queries, and checked against real searches of
pq.IVFADC and pq.PQIndex on 20 queries per build (seed 0).

Every part saves after each seed and resumes. NumPy only, either Python, except where noted.
"""
import vecdata  # first: caps the BLAS threads

import json
import math
import os
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ivf  # noqa: E402
import kdtree  # noqa: E402
import lsh  # noqa: E402
import pq  # noqa: E402

SLUG = 'benchmarking-vector-indexes'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / f'{SLUG}.json'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
SEEDS = list(range(30))
if os.environ.get('VEC_QUICK'):
    SEEDS = [0, 1]
    OUT = Path(os.environ['VEC_QUICK']) / f'{SLUG}.quick.json'
RS = [10, 20, 50, 100, 200, 500, 1000]
WS = [1, 2, 4, 8, 16, 32, 64]
TABLES = [1, 2, 4, 8, 16, 32, 64]
TARGETS = (0.5, 0.8, 0.9, 0.95, 0.99)


def half_up(value, places):
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def quantile(values, qq):
    c = sorted(Fr(v) for v in values)
    pos = Fr(len(c) - 1) * qq
    lo = math.floor(pos)
    hi = min(lo + 1, len(c) - 1)
    return c[lo] + (c[hi] - c[lo]) * (pos - lo)


def med_iqr(values):
    return quantile(values, Fr(1, 2)), quantile(values, Fr(1, 4)), quantile(values, Fr(3, 4))


OWN = None      # the part this process computes; other parts are taken from the file when saving


def save(data):
    OUT.parent.mkdir(exist_ok=True)
    if OWN and OUT.exists():        # another process may be writing another part
        for k, v in json.loads(OUT.read_text(encoding='utf-8')).items():
            if k not in (OWN, 'meta'):
                data[k] = v
    OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


def hits_of(found, truth10):
    return int(sum(len(set(map(int, found[i])) & set(map(int, truth10[i]))) for i in range(len(truth10))))


# ---------------------------------------------------------------- the indexes, one seed each

def run_ivf(ds, truth10, K, seed):
    t = time.perf_counter()
    C, assign, _ = ivf.kmeans(ds.base, K, seed, iters=20)
    index = ivf.IVFFlat(ds.base, C, assign)
    secs = time.perf_counter() - t
    passes = ivf.LAST_PASSES
    order = index.cell_order(ds.queries)
    rank = np.empty_like(order)
    r = np.arange(len(order))[:, None]
    rank[r, order] = np.arange(K)[None, :]
    tr_rank = rank[r, assign[truth10]]
    hits = np.cumsum(np.bincount(tr_rank.ravel(), minlength=K))
    scanned = np.cumsum(index.sizes[order], axis=1).sum(axis=0)
    if seed == 0:                                           # the count is what a real search returns
        ids = index.search(ds.queries[:50], 10, nprobe=4)
        assert hits_of(ids, truth10[:50]) == int((tr_rank[:50] < 4).sum())
    return dict(seed=seed, hits=[int(v) for v in hits], dist=[int(K * len(order) + v) for v in scanned],
                build_dist=int(passes * ds.n * K), build_seconds=secs, nbytes=index.nbytes(),
                sum_sq=int((index.sizes.astype(np.int64) ** 2).sum())), index, rank


def estimate_matrix(rec, Q):
    """Squared distances from each query to each reconstruction (float32, one matrix product)."""
    rec = np.ascontiguousarray(rec, dtype=np.float32)
    Q = np.asarray(Q, dtype=np.float32)
    g = Q @ np.ascontiguousarray(rec.T)
    g *= -2.0
    g += ivf.sq_norms(rec).astype(np.float32)[None, :]
    g += ivf.sq_norms(Q).astype(np.float32)[:, None]
    return g


def positions(D, truth10, mask_rank=None, ws=None):
    """For each query and each true neighbor: its 0-based position among the vectors ordered by
    (estimate, id); with mask_rank (nq x N cell ranks) and ws, its position among the vectors whose cell
    rank is below w, for each w (or -1 when its own cell is not probed), and the number of such vectors."""
    nq = len(D)
    if mask_rank is None:
        pos = np.empty((nq, truth10.shape[1]), dtype=np.int64)
        for i in range(nq):
            order = np.lexsort((np.arange(D.shape[1]), D[i]))
            where = np.empty(D.shape[1], dtype=np.int64)
            where[order] = np.arange(D.shape[1])
            pos[i] = where[truth10[i]]
        return pos
    pos = np.full((len(ws), nq, truth10.shape[1]), -1, dtype=np.int64)
    scanned = np.zeros((len(ws), nq), dtype=np.int64)
    for i in range(nq):
        order = np.lexsort((np.arange(D.shape[1]), D[i]))
        where = np.empty(D.shape[1], dtype=np.int64)
        where[order] = np.arange(D.shape[1])
        rs = mask_rank[i][order]                             # cell ranks in estimate order
        for a, w in enumerate(ws):
            inside = rs < w
            cum = np.cumsum(inside)
            scanned[a, i] = int(cum[-1])
            p = where[truth10[i]]
            ok = inside[p]
            pos[a, i] = np.where(ok, cum[p] - 1, -1)
    return pos, scanned


def run_pq(ds, truth10, seed, M=10, ks=256):
    t = time.perf_counter()
    index = pq.build(ds.base, M=M, ks=ks, seed=seed, keep_vectors=True)
    secs = time.perf_counter() - t
    hits = {R: 0 for R in RS}
    for s in range(0, len(ds.queries), 100):
        D = estimate_matrix(index.pq.decode(index.codes), ds.queries[s:s + 100])
        pos = positions(D, truth10[s:s + 100])
        for R in RS:
            hits[R] += int((pos < R).sum())
    if seed == 0:
        ids = index.search(ds.queries[:20], 10, rerank=100)
        D = estimate_matrix(index.pq.decode(index.codes), ds.queries[:20])
        assert abs(hits_of(ids, truth10[:20]) - int((positions(D, truth10[:20]) < 100).sum())) <= 1
    mse, _ = index.pq.mse(ds.base, index.codes)
    return dict(seed=seed, hits={str(R): v for R, v in hits.items()}, mse=mse,
                build_dist=int(21 * ds.n * ks), build_seconds=secs, nbytes=index.nbytes())


def run_ivfadc(ds, truth10, seed, K, flat, rank, M=10, ks=256, ws=WS, rs=(20, 50, 100, 200, 500)):
    ws = [w for w in ws if w <= K]
    t = time.perf_counter()
    index = pq.build_ivfadc(ds.base, K, M=M, ks=ks, seed=seed, keep_vectors=True, flat=flat)
    secs = time.perf_counter() - t
    rec = flat.centroids[flat.assign] + index.pq.decode(index.pq.encode(ds.base - flat.centroids[flat.assign]))
    hits = {f'{w},{R}': 0 for w in ws for R in rs}
    codes = {w: 0 for w in ws}
    for s in range(0, len(ds.queries), 100):
        D = estimate_matrix(rec, ds.queries[s:s + 100])
        pos, scanned = positions(D, truth10[s:s + 100], rank[s:s + 100][:, flat.assign], ws)
        for a, w in enumerate(ws):
            codes[w] += int(scanned[a].sum())
            for R in rs:
                hits[f'{w},{R}'] += int(((pos[a] >= 0) & (pos[a] < R)).sum())
    if seed == 0:
        ids = index.search(ds.queries[:20], 10, nprobe=4, rerank=100)
        D = estimate_matrix(rec, ds.queries[:20])
        pos, _ = positions(D, truth10[:20], rank[:20][:, flat.assign], [4])
        assert abs(hits_of(ids, truth10[:20]) - int(((pos[0] >= 0) & (pos[0] < 100)).sum())) <= 1
    return dict(seed=seed, hits=hits, codes={str(w): v for w, v in codes.items()},
                build_seconds=secs, nbytes=index.nbytes())


def run_lsh(ds, truth10, seed, r):
    t = time.perf_counter()
    index = lsh.build(ds.base, r=r, b=max(TABLES), seed=seed)
    secs = time.perf_counter() - t
    row = dict(seed=seed, hits={}, dist={}, cands={}, build_seconds=secs, nbytes={})
    for tb in TABLES:
        ids = index.search(ds.queries, 10, tables=tb)
        row['hits'][str(tb)] = hits_of(ids, truth10)
        row['dist'][str(tb)] = int(index.dist_comps.sum())
        row['cands'][str(tb)] = int(index.candidates.sum())
        row['nbytes'][str(tb)] = int(index.nbytes(tb))
    return row


def run_kdtree(ds, truth10, nq=200):
    t = time.perf_counter()
    index = kdtree.build(ds.base, leaf_size=16)
    secs = time.perf_counter() - t
    out = dict(build_seconds=secs, nbytes=int(index.nbytes()), queries=nq, points={})
    for leaves in (1, 4, 16, 64, 128, None):
        ids = index.search(ds.queries[:nq], 10, max_leaves=leaves)
        out['points'][str(leaves)] = dict(hits=hits_of(ids, truth10[:nq]), dist=int(index.dist_comps.sum()),
                                          leaves=int(index.leaves_visited.sum()))
    return out


def part_lsh(data):
    """Recompute every LSH row of both sizes with the current lsh.py (its sign rule became exact after the
    first runs) and report how many stored counts change."""
    changed = total = 0
    for key, n_base in (('n5000', 5000), ('n50000', 50000)):
        ds = vecdata.dataset(n_base=n_base)
        truth10 = ds.gt_ids[:, :10].astype(np.int64)
        block = data[key]
        for r in block['lsh_rs']:
            runs = block[f'lsh{r}']['runs']
            for i, old in enumerate(runs):
                row = run_lsh(ds, truth10, old['seed'], r)
                for field in ('hits', 'dist', 'cands'):
                    for tb in old[field]:
                        total += 1
                        changed += int(old[field][tb] != row[field][tb])
                runs[i] = row
            save(data)
            print(f'lsh {key} r={r}: recomputed {len(runs)} seeds; counts changed so far {changed} of {total}', flush=True)
    data.setdefault('meta', {})['lsh_rerun'] = dict(changed=changed, total=total)


def resume(block, name):
    return block.setdefault(name, dict(runs=[]))['runs']


def part_glove(data, n_base, K, lsh_rs, with_ivfadc=True):
    key = f'n{n_base}'
    ds = vecdata.dataset(n_base=n_base)
    truth10 = ds.gt_ids[:, :10].astype(np.int64)
    block = data.setdefault(key, dict(n=ds.n, K=K, lsh_rs=lsh_rs))
    assert block['K'] == K
    t0 = time.time()
    if n_base <= 5000 and 'kdtree' not in block:
        block['kdtree'] = run_kdtree(ds, truth10)
        save(data)
        print(f'{key} kdtree {time.time() - t0:.0f} s', flush=True)
    names = ['ivf', 'pq'] + (['ivfadc'] if with_ivfadc else []) + [f'lsh{r}' for r in lsh_rs]
    for seed in SEEDS:
        if all(any(row['seed'] == seed for row in resume(block, nm)) for nm in names):
            continue
        row, flat, rank = run_ivf(ds, truth10, K, seed)
        rows = {'ivf': row, 'pq': run_pq(ds, truth10, seed)}
        if with_ivfadc:
            rows['ivfadc'] = run_ivfadc(ds, truth10, seed, K, flat, rank)
        for r in lsh_rs:
            rows[f'lsh{r}'] = run_lsh(ds, truth10, seed, r)
        for nm, row in rows.items():
            runs = resume(block, nm)
            runs[:] = sorted([x for x in runs if x['seed'] != seed] + [row], key=lambda x: x['seed'])
        save(data)
        print(f'{key} seed {seed}: ivf w=8 {rows["ivf"]["hits"][7] / 10000:.3f}, pq R=100 '
              f'{rows["pq"]["hits"]["100"] / 10000:.3f}, {time.time() - t0:.0f} s', flush=True)


# ---------------------------------------------------------------- small real sets

def small_sets():
    sys.path.insert(0, str(HERE.parent / 'dense'))
    import encode
    c = encode.cranfield_vectors()
    s = encode.site_vectors()
    return {'cranfield': (np.ascontiguousarray(c['docs']), np.ascontiguousarray(c['queries'])),
            'site': (np.ascontiguousarray(s['vectors']), np.ascontiguousarray(s['query_vectors']))}, encode


def part_small(data):
    sets, encode = small_sets()
    block = data.setdefault('small', dict(model=encode.MODEL, revision=encode.REVISION))
    for name, (base, queries) in sets.items():
        truth, _ = vecdata.exact_search(base, queries, 10)
        truth = truth.astype(np.int64)
        N, K = len(base), math.isqrt(len(base))
        b = block.setdefault(name, dict(n=N, m=int(base.shape[1]), queries=len(queries), K=K, runs=[]))
        for seed in SEEDS:
            if any(r['seed'] == seed for r in b['runs']):
                continue
            C, assign, _ = ivf.kmeans(base, K, seed, iters=20)
            index = ivf.IVFFlat(base, C, assign)
            order = index.cell_order(queries)
            rank = np.empty_like(order)
            r = np.arange(len(order))[:, None]
            rank[r, order] = np.arange(K)[None, :]
            tr_rank = rank[r, assign[truth]]
            hits = np.cumsum(np.bincount(tr_rank.ravel(), minlength=K))
            scanned = np.cumsum(index.sizes[order], axis=1).sum(axis=0)
            b['runs'].append(dict(seed=seed, hits=[int(v) for v in hits],
                                  dist=[int(K * len(queries) + v) for v in scanned]))
            b['runs'].sort(key=lambda x: x['seed'])
        save(data)
        print(f'small {name}: N {N}, K {K}', flush=True)


# ---------------------------------------------------------------- wall-clock

def scan_one(base, b2, q, k=10):
    d = b2 - 2.0 * (base @ q)
    top = np.argpartition(d, k - 1)[:k]
    return top[np.argsort(d[top], kind='stable')]


class LeanIVF:
    """IVF-Flat with the vectors stored grouped by cell (one contiguous block per list) and float32
    arithmetic throughout: the same answer as ivf.IVFFlat up to float32 ties, written to be timed."""

    def __init__(self, flat):
        self.C = np.ascontiguousarray(flat.centroids)
        self.c2 = ivf.sq_norms(self.C).astype(np.float32)
        self.ids = flat.order
        self.X = np.ascontiguousarray(flat.vectors[flat.order])
        self.x2 = ivf.sq_norms(self.X).astype(np.float32)
        self.off = flat.offsets

    def one(self, q, w, k=10):
        g = self.c2 - 2.0 * (self.C @ q)
        cells = np.argpartition(g, w - 1)[:w] if w < len(g) else np.arange(len(g))
        if w == 1:
            a, b = self.off[cells[0]], self.off[cells[0] + 1]
            d = self.x2[a:b] - 2.0 * (self.X[a:b] @ q)
            ids = self.ids[a:b]
        else:
            sl = [slice(self.off[c], self.off[c + 1]) for c in cells]
            d = np.concatenate([self.x2[s] - 2.0 * (self.X[s] @ q) for s in sl])
            ids = np.concatenate([self.ids[s] for s in sl])
        if len(d) > k:
            top = np.argpartition(d, k - 1)[:k]
        else:
            top = np.arange(len(d))
        return ids[top[np.argsort(d[top], kind='stable')]]


def one_pass(fn, queries):
    t = time.perf_counter()
    for q in queries:
        fn(q)
    return (time.perf_counter() - t) / len(queries)


TIMING_ROUNDS = 9


def python_processes():
    """A crude indicator of the load of the shared machine: the number of python processes running."""
    try:
        import subprocess
        out = subprocess.run(['ps', '-W'], capture_output=True, text=True, timeout=60).stdout
        return sum(1 for line in out.splitlines() if 'python' in line.lower())
    except Exception:
        return None


def part_timing(data):
    """Scan against IVF-Flat (seed 0, K = isqrt(N), the smallest w whose recall@10 over all the queries is
    at least 0.9), one query at a time. The two are timed alternately: TIMING_ROUNDS rounds, and in each
    round, for every collection in turn, one pass of the scan over the queries and then one pass of the
    index. Stored per collection: the mean time per query of every pass, so that the page can give the
    median and the range of the ratio index/scan over the rounds."""
    sets = {}
    for n in (5000, 10000, 20000, 50000, 100000, 399000):
        ds = vecdata.dataset(n_base=n) if n < 399000 else vecdata.dataset()
        sets[f'glove-{n}'] = (ds.base, ds.queries, ds.gt_ids[:, :10].astype(np.int64))
    try:
        small, _ = small_sets()
        for name, (base, queries) in small.items():
            truth, _ = vecdata.exact_search(base, queries, 10)
            sets[name] = (base, queries, truth.astype(np.int64))
    except Exception as e:                                   # the system Python has no encoder
        print('small sets skipped:', type(e).__name__, e)
    block = dict(rounds=TIMING_ROUNDS, python_processes_start=python_processes(), started=time.strftime('%H:%M'), sets={})
    prepared = {}
    for name, (base, queries, truth) in sets.items():
        N, K = len(base), math.isqrt(len(base))
        base = np.ascontiguousarray(base, dtype=np.float32)
        b2 = ivf.sq_norms(base).astype(np.float32)
        t = time.perf_counter()
        C, assign, _ = ivf.kmeans(base, K, 0, iters=20)
        flat = ivf.IVFFlat(base, C, assign)
        build = time.perf_counter() - t
        order = flat.cell_order(queries)
        rank = np.empty_like(order)
        r = np.arange(len(order))[:, None]
        rank[r, order] = np.arange(K)[None, :]
        tr_rank = rank[r, assign[truth]]
        hits = np.cumsum(np.bincount(tr_rank.ravel(), minlength=K))
        scanned = np.cumsum(flat.sizes[order], axis=1).mean(axis=0)
        w = int(np.searchsorted(hits, math.ceil(0.9 * truth.size - 1e-9)) + 1)
        lean = LeanIVF(flat)
        Q = np.ascontiguousarray(queries[:200], dtype=np.float32)
        got_scan = np.array([scan_one(base, b2, q) for q in Q])
        got = np.array([np.pad(lean.one(q, w), (0, 10))[:10] for q in Q])
        block['sets'][name] = dict(
            n=N, m=int(base.shape[1]), K=K, build_seconds=build, queries=len(Q), w=w,
            recall_all=int(hits[w - 1]), n_truth=int(truth.size), dist=float(K + scanned[w - 1]),
            scan_hits=hits_of(got_scan, truth[:len(Q)]), hits=hits_of(got, truth[:len(Q)]),
            expected_hits=int((tr_rank[:len(Q)] < w).sum()), scan=[], index=[])
        prepared[name] = (base, b2, lean, Q, w)
        print(f'timing {name}: built, K {K}, w {w}', flush=True)
    for rnd in range(TIMING_ROUNDS):
        for name, (base, b2, lean, Q, w) in prepared.items():
            block['sets'][name]['scan'].append(one_pass(lambda q: scan_one(base, b2, q), Q))
            block['sets'][name]['index'].append(one_pass(lambda q: lean.one(q, w), Q))
        print(f'timing round {rnd}: ' + '; '.join(
            f'{name} {1e3 * s["scan"][-1]:.3f}/{1e3 * s["index"][-1]:.3f}' for name, s in block['sets'].items()),
            flush=True)
    block['python_processes_end'] = python_processes()
    block['when'] = 'measured 2026-11-17 on the shared machine, BLAS capped at 4 threads'
    data.setdefault('timing', {'sessions': []})['sessions'].append(block)   # one more session
    save(data)


def timing_all(data):
    """Per collection, over all rounds of all sessions: median scan and index time (seconds), the median,
    smallest and largest per-round ratio index/scan, each session's median ratio, and in how many rounds
    the index was the faster."""
    out = {}
    sessions = data['timing']['sessions']
    for name in sessions[0]['sets']:
        sets = [t['sets'][name] for t in sessions]
        assert all((s['n'], s['K'], s['w'], s['hits'], s['dist']) == (sets[0]['n'], sets[0]['K'], sets[0]['w'],
                                                                        sets[0]['hits'], sets[0]['dist']) for s in sets)
        assert all(s['hits'] == s['expected_hits'] and s['scan_hits'] == 10 * s['queries'] for s in sets)
        scan = [v for s in sets for v in s['scan']]
        index = [v for s in sets for v in s['index']]
        ratios = sorted(i / c for i, c in zip(index, scan))
        out[name] = dict(n=sets[0]['n'], K=sets[0]['K'], w=sets[0]['w'], dist=sets[0]['dist'], m=sets[0]['m'],
                         queries=sets[0]['queries'], hits=sets[0]['hits'],
                         scan=float(np.median(scan)), index=float(np.median(index)),
                         ratio=float(np.median(ratios)), lo=ratios[0], hi=ratios[-1],
                         session_ratios=[timing_summary(s)[2] for s in sets],
                         faster=sum(i < c for i, c in zip(index, scan)), rounds=len(scan),
                         build=float(np.median([s['build_seconds'] for s in sets])))
    return out


def timing_summary(s):
    """Median time of the scan and of the index over the rounds (seconds), and the median, smallest and
    largest of the per-round ratio index/scan."""
    ratios = sorted(i / c for i, c in zip(s['index'], s['scan']))
    return (float(np.median(s['scan'])), float(np.median(s['index'])),
            float(np.median(ratios)), ratios[0], ratios[-1])


# ---------------------------------------------------------------- summaries, report, page checks

def frontier(points):
    """points: list of (recall Fraction, cost Fraction, label). Keeps those not dominated (no other point
    with recall >= and cost <=, one of them strict), sorted by cost."""
    keep = []
    for p in points:
        if not any((o[0] >= p[0] and o[1] <= p[1]) and (o[0] > p[0] or o[1] < p[1]) for o in points):
            keep.append(p)
    return sorted(set(keep), key=lambda p: (p[1], p[0]))


def summarize(data):
    S = {}
    for key in ('n5000', 'n50000'):
        if key not in data:
            continue
        b = data[key]
        N, K, nq = b['n'], b['K'], 1000
        out = {}
        if b.get('ivf', {}).get('runs'):
            runs = b['ivf']['runs']
            out['ivf'] = {w: dict(recall=med_iqr([Fr(r['hits'][w - 1], nq * 10) for r in runs]),
                                  dist=med_iqr([Fr(r['dist'][w - 1], nq) for r in runs]))
                          for w in range(1, K + 1)}
            out['ivf_imbalance'] = med_iqr([Fr(K * r['sum_sq'], N * N) for r in runs])
        if b.get('pq', {}).get('runs'):
            runs = b['pq']['runs']
            out['pq'] = {R: dict(recall=med_iqr([Fr(r['hits'][str(R)], nq * 10) for r in runs]),
                                 dist=(Fr(256 + R),) * 3, codes=(Fr(N),) * 3,
                                 equiv=(Fr(256 + R) + Fr(N, 10),) * 3) for R in RS}
        if b.get('ivfadc', {}).get('runs'):
            runs = b['ivfadc']['runs']
            out['ivfadc'] = {}
            for name in runs[0]['hits']:
                w, R = (int(v) for v in name.split(','))
                out['ivfadc'][(w, R)] = dict(
                    recall=med_iqr([Fr(r['hits'][name], nq * 10) for r in runs]),
                    dist=med_iqr([K + w * 256 + Fr(min(R * nq, r['codes'][str(w)]), nq) for r in runs]),
                    codes=med_iqr([Fr(r['codes'][str(w)], nq) for r in runs]),
                    equiv=med_iqr([K + w * 256 + Fr(min(R * nq, r['codes'][str(w)]), nq)
                                   + Fr(r['codes'][str(w)], nq * 10) for r in runs]))
        for r_ in b['lsh_rs']:
            runs = b.get(f'lsh{r_}', {}).get('runs')
            if runs:
                out[f'lsh{r_}'] = {tb: dict(recall=med_iqr([Fr(r['hits'][str(tb)], nq * 10) for r in runs]),
                                            dist=med_iqr([Fr(r['dist'][str(tb)], nq) for r in runs]),
                                            cands=med_iqr([Fr(r['cands'][str(tb)], nq) for r in runs]))
                                   for tb in TABLES}
        if 'kdtree' in b:
            q = b['kdtree']['queries']
            out['kdtree'] = {lv: dict(recall=(Fr(p['hits'], q * 10),) * 3, dist=(Fr(p['dist'], q),) * 3)
                             for lv, p in b['kdtree']['points'].items()}
        h = hnsw_runs('base' if key == 'n5000' else 'big')
        if h:
            out['hnsw'] = {ef: dict(recall=med_iqr([Fr(s['searches'][str(ef)]['hits'], nq * 10) for s in h]),
                                    dist=med_iqr([Fr(s['searches'][str(ef)]['dist_comps'], nq) for s in h]))
                           for ef in sorted(int(e) for e in h[0]['searches'])}
            out['hnsw_seeds'] = len(h)
            out['hnsw_build'] = med_iqr([s['build_dist_comps'] for s in h])
            out['hnsw_nbytes'] = med_iqr([s['nbytes'] for s in h])
            out['hnsw_build_seconds'] = med_iqr([Fr(s['seconds_build']) for s in h])
        # cheapest operating point reaching each target recall (median recall), per index
        out['cheapest'] = {}
        for name in ('kdtree', 'ivf', 'pq', 'ivfadc', 'hnsw') + tuple(f'lsh{r_}' for r_ in b['lsh_rs']):
            if name in out:
                for t in TARGETS:
                    ok = [(v.get('equiv', v['dist'])[0], p, v['recall'][0]) for p, v in out[name].items()
                          if v['recall'][0] >= Fr(t)]
                    if ok:
                        out['cheapest'][(name, t)] = min(ok, key=lambda x: (x[0], str(x[1])))
        S[key] = out
    if 'small' in data:
        S['small'] = {}
        for name in ('cranfield', 'site'):
            b = data['small'].get(name)
            if b and b['runs']:
                nq, K = b['queries'], b['K']
                per = {w: dict(recall=med_iqr([Fr(r['hits'][w - 1], nq * 10) for r in b['runs']]),
                               dist=med_iqr([Fr(r['dist'][w - 1], nq) for r in b['runs']]))
                       for w in range(1, K + 1)}
                cheapest = {}
                for t in TARGETS:
                    ok = [(v['dist'][0], w, v['recall'][0]) for w, v in per.items() if v['recall'][0] >= Fr(t)]
                    if ok:
                        cheapest[t] = min(ok)
                S['small'][name] = dict(per=per, cheapest=cheapest, n=b['n'], K=K)
    return S


def hnsw_runs(name):
    f = HERE / 'data' / f'hnsw-runs-{name}.json'
    if not f.exists():
        return None
    d = json.loads(f.read_text(encoding='utf-8'))
    seeds = d['seeds']
    return [seeds[k] for k in sorted(seeds, key=int)]


def fq(t, places=3):
    m, a, b = t
    if a == b == m:
        return half_up(Fr(m), places)
    return f'{half_up(Fr(m), places)} ({half_up(Fr(a), places)} to {half_up(Fr(b), places)})'


def report(data, S):
    for key in ('n5000', 'n50000'):
        if key not in S:
            continue
        s = S[key]
        N = data[key]['n']
        print(f'\n=== {key} (N = {N}, K = {data[key]["K"]})')
        for name, pts in s.items():
            if name in ('cheapest', 'hnsw_seeds') or not isinstance(pts, dict):
                if name != 'cheapest':
                    print(f'  {name}: {fq(pts, 2) if isinstance(pts, tuple) else pts}')
                continue
            print(f'  -- {name}')
            for p, v in pts.items():
                if name == 'ivf' and p not in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, data[key]['K']):
                    continue
                extra = f' codes {fq(v["codes"], 0)} equiv {fq(v["equiv"], 0)}' if 'codes' in v else ''
                extra += f' cands {fq(v["cands"], 0)}' if 'cands' in v else ''
                print(f'     {p}: recall {fq(v["recall"])} dist {fq(v["dist"], 0)} '
                      f'({float(v["dist"][0]) / N:.1%} of N){extra}')
        print('  -- cheapest point reaching a recall (median recall, median distance computations)')
        for (name, t), (dist, p, rec) in s['cheapest'].items():
            print(f'     {name} >= {t}: {p} recall {half_up(Fr(rec), 3)} dist {half_up(Fr(dist), 0)} ({float(dist) / N:.1%})')
        for name in ('ivf', 'pq', 'ivfadc') + tuple(f'lsh{r}' for r in data[key]['lsh_rs']):
            runs = data[key].get(name, {}).get('runs')
            if runs:
                r0 = runs[0]
                print(f'  build {name} ({len(runs)} seeds): seconds median '
                      f'{np.median([r["build_seconds"] for r in runs]):.2f}, nbytes {r0["nbytes"]}, '
                      f'build dist {r0.get("build_dist")}')
        if 'kdtree' in data[key]:
            print('  kdtree build', data[key]['kdtree']['build_seconds'], data[key]['kdtree']['nbytes'])
    for name, s in S.get('small', {}).items():
        print(f'\n=== small {name}: N {s["n"]}, K {s["K"]}')
        for w in (1, 2, 4, 8, 16, 32):
            if w in s['per']:
                v = s['per'][w]
                print(f'     w={w}: recall {fq(v["recall"])} dist {fq(v["dist"], 0)} ({float(v["dist"][0]) / s["n"]:.1%})')
        for t, (dist, w, rec) in s['cheapest'].items():
            print(f'     >= {t}: w={w} dist {half_up(Fr(dist), 0)} ({float(dist) / s["n"]:.1%})')
    if 'timing' in data:
        ss = data['timing']['sessions']
        print(f'\n=== timing ({len(ss)} sessions of {ss[0]["rounds"]} alternating rounds; python processes at '
              f'start/end of each: {[(t.get("python_processes_start"), t.get("python_processes_end")) for t in ss]})')
        for name, r in timing_all(data).items():
            print(f'  {name}: N {r["n"]} K {r["K"]} w {r["w"]} dist {r["dist"]:.0f} scan {1e3 * r["scan"]:.3f} ms '
                  f'index {1e3 * r["index"]:.3f} ms ratio median {r["ratio"]:.2f} range {r["lo"]:.2f} to {r["hi"]:.2f}; '
                  f'session medians {[round(v, 2) for v in r["session_ratios"]]}; index faster in '
                  f'{r["faster"]} of {r["rounds"]} rounds; build {r["build"]:.1f} s')


def check_page(data, S):
    if not PAGE.exists():
        print('page not written yet: no page checks')
        return
    text = PAGE.read_text(encoding='utf-8')
    missing = []

    def chk(value, shown, where=text):
        if isinstance(value, Fr):
            places = len(shown.replace('%', '').split('.')[1]) if '.' in shown else 0
            got = half_up(value, places)
        elif isinstance(value, int):
            got = f'{value:,}'
        else:
            places = len(shown.split('.')[1]) if '.' in shown else 0
            got = f'{value:,.{places}f}'
        assert got == shown.replace('%', ''), (got, shown)
        if shown not in where and shown.replace(',', '{,}') not in where:
            missing.append(shown)

    PAGE_CHECKS(chk, data, S)
    assert not missing, f'computed but not on the page: {missing}'
    print(f'cross-page checks passed: {CROSS_PAGE_CHECKS(data, S)}')
    print('page checks passed')


def CROSS_PAGE_CHECKS(data, S):
    """Numbers from these runs that other pages of the part quote: each is computed here from the unrounded
    values, rounded half up as the other page shows it, and asserted in its sentence on that page (read from
    the library folder of this checkout). Returns the number of checks."""
    pq_text = (PAGE.parent / 'product-quantization.md').read_text(encoding='utf-8')
    n = 0
    b, s = data['n5000'], S['n5000']
    N, K = b['n'], b['K']
    # Product Quantization: IVFADC on 5,000 GloVe vectors in 71 cells, about 70 vectors to a cell
    assert half_up(Fr(N), 0) == '5,000' and half_up(Fr(K), 0) == '71'
    assert 'on 5,000 GloVe vectors in 71 cells' in pq_text
    n += 1
    assert half_up(Fr(N, K), 0) == '70' and 'where a cell holds about 70 vectors' in pq_text
    n += 1
    # ... where IVFADC with re-ranking, at the median over 30 seeds, needs more work than a full scan to reach a
    # recall of 0.9: its cheapest point there is 8,574 distance-computation equivalents, 171.5% of a scan
    d, p, rec = s['cheapest'][('ivfadc', 0.9)]
    assert half_up(Fr(d), 0) == '8,574' and half_up(Fr(d) / N * 100, 1) == '171.5' and d > N
    assert len(b['ivfadc']['runs']) == 30
    assert ('IVFADC with re-ranking needed, at the median over 30 seeds, more work than a full scan to reach a '
            'recall of 0.9') in pq_text
    n += 1
    return n


def PAGE_CHECKS(chk, data, S):
    s = S['n5000']
    N = 5000
    b = data['n5000']
    assert b['n'] == N and b['K'] == 71 and math.isqrt(N) == 70 and s['hnsw_seeds'] == 30
    assert all(len(b[nm]['runs']) == 30 for nm in ('ivf', 'pq', 'ivfadc', 'lsh6', 'lsh8'))
    assert b['kdtree']['queries'] == 200

    def pct(x, shown):
        chk(Fr(x) * 100, shown)

    # the table of cheapest points
    table = {
        'hnsw': {0.5: ('157', '3.1%'), 0.8: ('430', '8.6%'), 0.9: ('716', '14.3%'), 0.95: ('1,227', '24.5%')},
        'ivf': {0.5: ('254', '5.1%'), 0.8: ('634', '12.7%'), 0.9: ('1,157', '23.1%'), 0.95: ('1,766', '35.3%')},
        'pq': {0.5: ('776', '15.5%'), 0.8: ('856', '17.1%'), 0.9: ('956', '19.1%'), 0.95: ('1,256', '25.1%')},
        'lsh6': {0.5: ('1,396', '27.9%'), 0.8: ('2,418', '48.4%')},
        'ivfadc': {0.5: ('1,140', '22.8%'), 0.8: ('4,369', '87.4%'), 0.9: ('8,574', '171.5%'),
                   0.95: ('8,974', '179.5%')},
    }
    for name, row in table.items():
        for t, (dist, share) in row.items():
            d, p, rec = s['cheapest'][(name, t)]
            chk(Fr(d), dist)
            pct(Fr(d) / N, share)
    assert ('lsh6', 0.9) not in s['cheapest'] and ('lsh8', 0.5) not in s['cheapest']
    assert all(s['cheapest'][('kdtree', t)][0] == N for t in (0.5, 0.8, 0.9, 0.95))
    d, p, rec = s['cheapest'][('hnsw', 0.9)]
    assert p == 100
    chk(rec, '0.919')
    d, p, rec = s['cheapest'][('ivf', 0.9)]
    assert p == 17
    chk(rec, '0.907')
    d, p, rec = s['cheapest'][('pq', 0.9)]
    assert p == 200
    chk(rec, '0.947')
    # readings
    chk(s['ivf'][1]['recall'][0], '0.342')
    chk(s['ivf'][1]['dist'][0], '131')
    chk(s['ivf'][16]['dist'][0], '1,091')
    assert 256 + 200 + N // 10 == 956 and 256 + N // 10 == 756
    assert s['pq'][50]['recall'][0] < Fr(8, 10) and s['pq'][50]['equiv'][0] > s['cheapest'][('ivf', 0.8)][0]
    chk(s['lsh6'][64]['recall'][0], '0.831')
    chk(s['lsh6'][64]['dist'][0], '2,418')
    chk(s['lsh8'][64]['recall'][0], '0.466')
    kd = s['kdtree']
    chk(kd['128']['recall'][0], '0.479')
    chk(kd['128']['dist'][0], '1,250')
    assert kd['None']['recall'][0] == 1 and kd['None']['dist'][0] == N
    assert 32 * 256 == 8192 and 256 / 70 > 3
    v = s['ivfadc'][(16, 500)]
    chk(v['recall'][0], '0.899')
    chk(v['equiv'][0], '4,769')
    v = s['ivfadc'][(16, 200)]
    chk(v['recall'][0], '0.892')
    chk(v['equiv'][0], '4,469')
    # build cost and memory
    r0 = b['ivf']['runs'][0]
    assert r0['nbytes'] == 48_976 and r0['build_dist'] == 21 * N * 71 == 7_455_000
    assert all(r['build_dist'] == 7_455_000 for r in b['ivf']['runs'])
    chk(48_976, '48,976')
    chk(7_455_000 / 1e6, '7.5')
    chk(100 * 48_976 / 2_000_000, '2.4')
    assert b['pq']['runs'][0]['nbytes'] == 152_400 and b['pq']['runs'][0]['build_dist'] == 26_880_000
    chk(152_400, '152,400')
    chk(26_880_000 / 1e6, '26.9')
    assert b['ivfadc']['runs'][0]['nbytes'] == 201_376
    chk(201_376, '201,376')
    assert b['lsh6']['runs'][0]['nbytes']['64'] == 1_498_928 and 64 * 6 * N == 1_920_000
    chk(1_498_928, '1,498,928')
    assert b['kdtree']['nbytes'] == 56_828
    chk(56_828, '56,828')
    chk(float(s['hnsw_build'][0]) / 1e6, '6.8')
    chk(Fr(s['hnsw_nbytes'][0]), '661,376')
    chk(float(s['hnsw_build_seconds'][0]), '36')
    chk(float(np.median([r['build_seconds'] for r in b['ivf']['runs']])), '0.7')
    assert abs(661_376 / 2_000_000 - 1 / 3) < 0.01 and abs(1_498_928 / 2_000_000 - 0.75) < 0.01
    pqj = json.loads((HERE / 'data' / 'product-quantization.json').read_text(encoding='utf-8'))
    assert pqj['main']['nbytes'] == 4_092_400
    chk(4_092_400 / 1e6, '4.1')
    PAGE_CHECKS_REST(chk, pct, data, S)


def PAGE_CHECKS_REST(chk, pct, data, S):
    # 50,000 vectors
    s = S['n50000']
    b = data['n50000']
    N = 50_000
    assert b['n'] == N and b['K'] == 224 and all(len(b[nm]['runs']) == 30 for nm in ('ivf', 'pq', 'lsh12'))
    d, p, rec = s['cheapest'][('ivf', 0.9)]
    assert p == 24
    chk(Fr(d), '5,770')
    pct(Fr(d) / N, '11.5%')
    d, p, rec = s['cheapest'][('pq', 0.9)]
    assert p == 500
    chk(Fr(d), '5,756')
    pct(Fr(d) / N, '11.5%')
    chk(s['lsh12'][64]['recall'][0], '0.333')
    chk(s['lsh12'][64]['dist'][0], '1,619')
    chk(s['ivf'][6]['recall'][0], '0.701')
    chk(s['ivf'][6]['dist'][0], '1,639')
    # 399,000 vectors, from the two other articles' results
    ivfj = json.loads((HERE / 'data' / 'inverted-file-indexes-for-vectors.json').read_text(encoding='utf-8'))
    runs = ivfj['glove']['kmeans-632']['runs']
    assert med_iqr([r['need']['0.9'] for r in runs])[0] == 19
    c399 = med_iqr([632 + Fr(r['need_scanned']['0.9'], 1000) for r in runs])[0]
    chk(c399, '15,259')
    pct(c399 / 399_000, '3.8%')
    j = ivfj['glove']['kmeans-632']['ws'].index(32)
    c32 = med_iqr([632 + Fr(r['scanned'][j], 1000) for r in runs])[0]
    chk(c32, '24,902')
    pct(c32 / 399_000, '6.2')
    chk(med_iqr([Fr(r['hits10'][j], 10000) for r in runs])[0], '0.942')
    pqj = json.loads((HERE / 'data' / 'product-quantization.json').read_text(encoding='utf-8'))['main']['runs']
    chk(med_iqr([Fr(r['hits']['1000'], 10000) for r in pqj])[0], '0.942')
    chk(med_iqr([Fr(r['hits']['500'], 10000) for r in pqj])[0], '0.890')
    assert 256 + 1000 + 399_000 // 10 == 41_156
    chk(41_156, '41,156')
    chk(100 * 41_156 / 399_000, '10.3')
    chk(float(c32) / 41_156, '0.6')
    c5 = S['n5000']['cheapest'][('ivf', 0.9)][0]
    assert round(399_000 / 5000) == 80 and round(float(c399 / c5)) == 13 and round(math.sqrt(399_000 / 5000)) == 9
    assert round(631 / 10) == 63 and 70 // 10 == 7
    # small sets, 30 seeds
    sm = S['small']
    d, w, rec = sm['cranfield']['cheapest'][0.9]
    assert w == 6
    chk(Fr(d), '288')
    pct(Fr(d) / 1400, '20.5%')
    d, w, rec = sm['site']['cheapest'][0.9]
    assert w == 4 and sm['site']['n'] == 11_264 and sm['site']['K'] == 106 and sm['cranfield']['K'] == 37
    chk(Fr(d), '616')
    pct(Fr(d) / 11_264, '5.5%')
    chk(rec, '0.908')
    chk(sm['site']['per'][8]['recall'][0], '0.957')
    assert abs(float(sm['site']['per'][8]['dist'][0]) / 11_264 - 0.1) < 0.01
    assert data['small']['site']['queries'] == 60 and data['small']['cranfield']['queries'] == 225
    # wall-clock table: seed-0 index, K = isqrt(N); three sessions of nine alternating rounds
    T = timing_all(data)
    ss = data['timing']['sessions']
    assert len(ss) == 3 and all(t['rounds'] == 9 for t in ss)
    procs = [v for t in ss for v in (t['python_processes_start'], t['python_processes_end'])]
    assert min(procs) == 12 and max(procs) == 17
    rows = {'cranfield': (1400, 5, '250', '0.068', '0.061', '0.91', '0.69', '1.81', 20),
            'glove-5000': (5000, 17, '1,140', '0.085', '0.128', '1.46', '0.87', '2.51', 1),
            'glove-10000': (10_000, 21, '2,039', '0.143', '0.194', '1.33', '0.99', '2.21', 1),
            'site': (11_264, 4, '627', '0.955', '0.112', '0.12', '0.08', '0.19', 27),
            'glove-20000': (20_000, 18, '2,641', '0.320', '0.227', '0.67', '0.47', '1.47', 24),
            'glove-50000': (50_000, 24, '5,656', '1.241', '0.393', '0.33', '0.24', '0.43', 27),
            'glove-100000': (100_000, 30, '10,561', '2.780', '0.764', '0.26', '0.19', '0.38', 27),
            'glove-399000': (399_000, 18, '14,336', '15.230', '0.643', '0.04', '0.03', '0.06', 27)}
    for name, (n, w, dist, scan, ms, ratio, lo, hi, won) in rows.items():
        r = T[name]
        assert (r['n'], r['w'], r['faster'], r['rounds']) == (n, w, won, 27), (name, r['faster'])
        assert r['K'] == math.isqrt(n)
        chk(r['dist'], dist)
        chk(1e3 * r['scan'], scan)
        chk(1e3 * r['index'], ms)
        chk(r['ratio'], ratio)
        chk(r['lo'], lo)
        chk(r['hi'], hi)
    chk(100 * T['glove-5000']['dist'] / 5000, '23')
    chk(100 * T['glove-10000']['dist'] / 10_000, '20')
    assert T['site']['build'] > 1 and T['site']['queries'] == 60 and T['glove-5000']['queries'] == 200
    assert 1e3 * T['glove-5000']['scan'] < 0.1 and T['glove-399000']['scan'] / T['glove-399000']['index'] > 20
    pq0 = json.loads((HERE / 'data' / 'product-quantization.json').read_text(encoding='utf-8'))['main']['seed0']
    assert 140 < pq0['table_ms_per_query'] < 160
    chk(1e3 * T['glove-399000']['scan'], '15')
    assert 9 < pq0['table_ms_per_query'] / (1e3 * T['glove-399000']['scan']) < 11
    assert 30 < 10_000 / 324 < 31 and 61 < 20_000 / 324 < 62
    # the 1/10 convention and its break-even values at 5,000 vectors
    c5 = S['n5000']['cheapest']
    ivf9, hnsw95 = c5[('ivf', 0.9)][0], c5[('hnsw', 0.95)][0]
    assert c5[('pq', 0.9)][1] == 200 and c5[('pq', 0.95)][1] == 500 and 256 + 200 == 456 and 256 + 500 == 756
    chk((ivf9 - 456) / 5000, '0.14')            # PQ at recall 0.9 beats IVF-Flat while c is below this
    chk((hnsw95 - 756) / 5000, '0.094')         # HNSW at recall 0.95 beats PQ while c is above this
    assert (ivf9 - 456) / 5000 > Fr(1, 10) > (hnsw95 - 756) / 5000
    # break-even c at every target of the table: PQ's cheapest setting R costs 256 + R + 5,000 c
    shown_be = {0.8: ('356', '0.015', '0.056'), 0.9: ('456', '0.052', '0.140'), 0.95: ('756', '0.094', '0.202')}
    for t in (0.5, 0.8, 0.9, 0.95):
        R = c5[('pq', t)][1]
        h, i = c5[('hnsw', t)][0], c5[('ivf', t)][0]
        if t == 0.5:
            assert R == 20 and h < 256 + R and i < 256 + R          # both cheaper than the quantizer for every c >= 0
            continue
        fixed, bh, bi = shown_be[t]
        chk(256 + R, fixed)
        chk((h - 256 - R) / 5000, bh)
        chk((i - 256 - R) / 5000, bi)
        assert (h - 256 - R) / 5000 < Fr(1, 10)                      # c = 0.1: HNSW ahead at every target
        assert ((i - 256 - R) / 5000 < Fr(1, 10)) == (t == 0.8)      # quantizer behind IVF-Flat at 0.8 only
    # which index has the cheapest tested setting for each target recall (c = 1/10), over every index run
    pts5 = [(v['recall'][0], v.get('equiv', v['dist'])[0], name) for name in ('hnsw', 'ivf', 'pq', 'ivfadc', 'lsh6', 'lsh8', 'kdtree')
            for v in S['n5000'][name].values()]
    levels = sorted({r for r, _, _ in pts5 if r > 0})
    segs, lo = [], Fr(0)
    for t in levels:                                                  # targets in (lo, t] share one winner
        win = min((c, n) for r, c, n in pts5 if r >= t)[1]
        if segs and segs[-1][2] == win:
            segs[-1][1] = t
        else:
            segs.append([lo, t, win])
        lo = t
    got = [(half_up(a, 3), half_up(b, 3), n) for a, b, n in segs]
    print('cheapest tested index by target recall (c = 1/10):', got)
    # below 0.069 the winners are stopped k-d tree and LSH settings that return almost nothing ("a cheaper
    # setting of another index for the lowest targets"); the page states the segments from 0.342 up
    assert [n for _, _, n in got[:4]] == ['kdtree', 'lsh8', 'kdtree', 'lsh6']
    assert got[4:] == [('0.069', '0.342', 'ivf'), ('0.342', '0.547', 'hnsw'), ('0.547', '0.592', 'ivf'),
                       ('0.592', '0.919', 'hnsw'), ('0.919', '0.947', 'pq'), ('0.947', '0.959', 'hnsw'),
                       ('0.959', '0.998', 'pq'), ('0.998', '1.000', 'ivf')], got
    for a, b, n in got[5:-1]:
        chk(Fr(a), a)
        chk(Fr(b), b)
    hn, ivn = S['n5000']['hnsw'], S['n5000']['ivf']
    assert max(hn) == 200 and half_up(hn[200]['recall'][0], 3) == '0.959'
    assert half_up(ivn[1]['recall'][0], 3) == '0.342' and half_up(ivn[3]['recall'][0], 3) == '0.592'
    chk(ivn[1]['dist'][0], '131')
    chk(ivn[3]['dist'][0], '254')
    chk(hn[25]['dist'][0], '270')
    chk(hn[200]['dist'][0], '1,227')
    chk(Fr(956), '956')
    iv5 = S['n5000']['ivf']
    assert iv5[16]['recall'][0] == Fr(8995, 10000) and iv5[16]['recall'][0] < Fr(9, 10) <= iv5[17]['recall'][0]
    chk(iv5[16]['recall'][0], '0.8995')
    chk(iv5[17]['recall'][0], '0.907')
    chk(iv5[17]['dist'][0], '1,157')
    for key in ((16, 500), (16, 200)):                       # IVF-Flat at w = 17 dominates both IVFADC points
        assert iv5[17]['recall'][0] > S['n5000']['ivfadc'][key]['recall'][0]
        assert iv5[17]['dist'][0] < S['n5000']['ivfadc'][key]['equiv'][0]
    chk(iv5[12]['recall'][0], '0.86')
    chk(iv5[12]['dist'][0], '830')
    pq5 = S['n5000']['pq']
    assert iv5[12]['dist'][0] < pq5[100]['equiv'][0] < iv5[13]['dist'][0] and pq5[100]['recall'][0] > iv5[13]['recall'][0]
    assert all(pq5[R]['recall'][0] < iv5[12]['recall'][0] for R in (10, 20, 50))
    h5 = S['n5000']['hnsw']
    assert h5[100]['dist'][0] < pq5[10]['equiv'][0] and h5[100]['recall'][0] > pq5[100]['recall'][0]
    # HNSW at 50,000: one build (seed 0) from the hnsw article's results
    hb = S['n50000']['hnsw']
    assert S['n50000']['hnsw_seeds'] == 1
    chk(hb[200]['recall'][0], '0.919')
    chk(hb[200]['dist'][0], '2,347')
    pct(hb[200]['dist'][0] / 50_000, '4.7%')
    assert hb[100]['recall'][0] < Fr(9, 10) and 2 * hb[200]['dist'][0] < S['n50000']['cheapest'][('ivf', 0.9)][0]
    # opening, worked problems
    assert (1 + 4) ** 2 == 25 and (1 + 17) ** 2 == 324
    iv = S['n5000']['ivfadc']
    for key, rec, cost in (((8, 100), '0.781', '2,269'), ((8, 200), '0.795', '2,369'), ((16, 20), '0.615', '4,289'),
                           ((16, 50), '0.787', '4,319'), ((16, 100), '0.861', '4,369')):
        chk(iv[key]['recall'][0], rec)
        chk(iv[key]['equiv'][0], cost)
    # fix round: numbers printed on the page and not checked above (no output)
    chk(float(S['n50000']['hnsw_build_seconds'][0]), '393')          # the one HNSW build of 50,000 vectors
    chk(256 * 100 * 4, '102,400')                                      # PQ codebooks: 10 x 256 centroids of 10 float32
    assert data['n5000']['pq']['runs'][0]['nbytes'] - 256 * 100 * 4 == 50_000   # the rest: 5,000 codes of 10 bytes
    chk(5000 * 100 * 4, '2,000,000')                                   # the 5,000 vectors, float32
    chk(399_000 * 400 / 1e6, '159.6')                                  # the 399,000 vectors, megabytes
    chk((632 * 100 * 4 + 399_000 * 4 + 633 * 8) / 1e6, '1.85')         # IVF-Flat, K = 632, as its own script counts it
    pb, pc, pd = (iv[k]['equiv'][0] for k in ((8, 200), (16, 20), (16, 50)))
    assert Fr(1, 2) < pb / pc < Fr(6, 10) and Fr(1, 2) < pb / pd < Fr(6, 10)   # problem 1: B costs "a little over half"
    assert 384 / 100 > 3.8                                             # "nearly four times the arithmetic per vector"


if __name__ == '__main__':
    data = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    if '--part' in sys.argv:
        part = sys.argv[sys.argv.index('--part') + 1]
        OWN = part
        t = time.time()
        if part == 'n5000':
            part_glove(data, 5000, 71, [6, 8])
        elif part == 'n50000':
            part_glove(data, 50000, 224, [12], with_ivfadc=False)
        elif part == 'lsh':
            OWN = None
            part_lsh(data)
        elif part == 'small':
            part_small(data)
        elif part == 'timing':
            part_timing(data)
        data.setdefault('meta', {})[part] = dict(numpy=np.__version__, python=sys.version.split()[0])
        save(data)
        print(f'part {part}: {time.time() - t:.0f} s')
    S = summarize(data)
    report(data, S)
    check_page(data, S)
