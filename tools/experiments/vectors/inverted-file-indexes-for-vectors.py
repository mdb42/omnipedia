"""Numbers for the library article inverted-file-indexes-for-vectors.

What it computes
  1. The small cases of the article, exactly (fractions): the six documents on a line of the library
     page cluster-hypothesis (its worked problem 2) read as an inverted file with K = 2, the bisector bound on
     them, and the cost model K + wN/K with its minimum.
  2. GloVe-100 (vecdata.dataset(): 399,000 unit vectors, 1,000 queries, exact truth), inverted files
     with K = 158, 632 and 2,528 cells: the coarse quantizer is learned by ivf.kmeans (up to 20 iterations) on
     100,000 base vectors drawn by numpy.random.default_rng(10_000 + seed), every base vector is then
     assigned to its nearest centroid; 30 seeds (0 to 29). For every number of probed cells w:
     recall@10, recall@1, vectors scanned, distance computations K + scanned. Also "leaders": K = 632
     centroids that are 632 base vectors drawn at random and never moved (cluster pruning as in Manning,
     Raghavan and Schuetze 2008, section 7.1.6), same 30 seeds.
  3. For K = 632, seed 0: the running query "neighborhood" traced; the cell rank of every true neighbor;
     the bisector certificate (smallest w at which the bound of the article proves the answer exact)
     against the smallest w at which the answer is in fact exact.
  4. Cranfield (1,400 abstracts, 225 queries, the MiniLM vectors of tools/experiments/dense/encode.py):
     K = 37 random leaders and K = 37 k-means cells, w = 1, 2, 4, 8, 30 seeds, recall@10 against exact
     search of the same vectors.

Medians and quartiles over the 30 seeds are computed as exact fractions from integer counts (the linear
interpolation of numpy.percentile) and rounded half up.

Run (the Cranfield part needs the repository environment):
    c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe tools/experiments/vectors/inverted-file-indexes-for-vectors.py
        computes whatever data/inverted-file-indexes-for-vectors.json does not hold yet (it saves after
        every seed and resumes; --fresh starts over), then checks the page. A full run took about two
        hours on the shared machine on 2026-11-17 under heavy load (25 to 140 s per seed, by K); the
        committed results were produced by the repository environment (Python 3.11, NumPy 2.4.6).
    ... inverted-file-indexes-for-vectors.py --check
        (either Python, NumPy only) recomputes part 1, reads the JSON and checks every number on the page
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

SLUG = 'inverted-file-indexes-for-vectors'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / f'{SLUG}.json'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
SEEDS = list(range(30))
KS = [158, 632, 2528]
TRAIN = 100_000
ITERS = 20
RUN_QUERY = 'neighborhood'
if os.environ.get('VEC_QUICK'):          # a two-seed smoke run that does not touch the results file
    SEEDS = [0, 1]
    OUT = Path(os.environ['VEC_QUICK']) / f'{SLUG}.quick.json'


def grid(K):
    """Numbers of probes reported: every w up to 16, then a geometric grid, then K."""
    g = set(range(1, min(K, 16) + 1))
    w = 16.0
    while w < K:
        g.add(int(round(w)))
        w *= 2 ** 0.25
    g.add(K)
    return sorted(g)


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


# ---------------------------------------------------------------- part 1: exact small cases

def small_cases():
    out = {}
    docs = [Fr(0), Fr(1), Fr(2), Fr(4), Fr(5), Fr(9)]
    cells = [[0, 1, 2], [3, 4, 5]]
    cent = [sum(docs[i] for i in c) / len(c) for c in cells]
    assert cent == [1, 6]
    # every document is in the cell of its nearer centroid (a k-means fixed point)
    for ci, c in enumerate(cells):
        for i in c:
            assert abs(docs[i] - cent[ci]) < abs(docs[i] - cent[1 - ci])

    def probe(q, w):
        order = sorted(range(2), key=lambda c: (abs(q - cent[c]), c))[:w]
        cand = [i for c in order for i in cells[c]]
        best = min(cand, key=lambda i: (abs(q - docs[i]), i))
        return order, best, abs(q - docs[best])

    def bisector(q):
        """Distance from q to the bisector of its nearest centroid c1 and the other centroid c2:
        (|q - c2|^2 - |q - c1|^2) / (2 |c1 - c2|)."""
        d = sorted(abs(q - c) for c in cent)
        return (d[1] ** 2 - d[0] ** 2) / (2 * abs(cent[0] - cent[1]))

    q = Fr(34, 10)
    order, best, dist = probe(q, 1)
    assert order == [0] and docs[best] == 2 and dist == Fr(14, 10)
    assert abs(q - cent[0]) == Fr(24, 10) and abs(q - cent[1]) == Fr(26, 10)
    order, best, dist = probe(q, 2)
    assert docs[best] == 4 and dist == Fr(6, 10)
    assert bisector(q) == Fr(1, 10)                      # (6.76 - 5.76) / 10
    assert Fr(26, 10) ** 2 == Fr(676, 100) and Fr(24, 10) ** 2 == Fr(576, 100)
    out['line_q34'] = dict(bisector=float(bisector(q)))
    q = Fr(25, 10)
    order, best, dist = probe(q, 1)
    assert docs[best] == 2 and dist == Fr(1, 2)
    assert bisector(q) == 1                               # (12.25 - 2.25) / 10
    assert dist <= bisector(q)                            # certified exact with one probe
    # the certificate holds for a query in cell A exactly when its nearest document in A is no farther
    # than 3.5 - q; checked on a grid of queries, together with the truth of the certified answer
    certified = []
    for t in range(-200, 1200):
        q = Fr(t, 100)
        order, best, dist = probe(q, 1)
        true = min(range(6), key=lambda i: (abs(q - docs[i]), i))
        if dist <= bisector(q):
            assert abs(q - docs[true]) == dist            # a certified answer is exact
            certified.append(q)
        if order == [0] and q >= 0:
            assert bisector(q) == Fr(7, 2) - q            # distance to the boundary at 3.5
    assert Fr(11, 4) in certified and Fr(276, 100) not in certified
    # in cell A (q < 3.5) the certificate holds up to q = 2.75: distance to 2 is q - 2 <= 3.5 - q
    # wrong answers with one probe: exactly the queries above 3 up to 3.5 (as on the page cluster-hypothesis)
    wrong = [Fr(t, 100) for t in range(-200, 1200)
             if abs(Fr(t, 100) - docs[probe(Fr(t, 100), 1)[1]])
             != min(abs(Fr(t, 100) - d) for d in docs)]
    # (at 3.5 itself the two centroids tie; the tie goes to cell A here, and the answer is wrong there too)
    assert min(wrong) == Fr(301, 100) and max(wrong) == Fr(350, 100)

    # cost model: K + wN/K is minimized at K = sqrt(wN), with value 2 sqrt(wN)
    N = 399_000
    out['sqrtN'] = math.sqrt(N)
    assert round(math.sqrt(N), 1) == 631.7
    for w in (1, 4, 16):
        ks = math.sqrt(w * N)
        f = lambda K: K + w * N / K                         # noqa: E731
        assert all(f(ks) <= f(ks * s) for s in (0.5, 0.9, 1.1, 2.0))
        assert abs(f(ks) - 2 * ks) < 1e-9
    out['cost_w1'] = {str(K): K + N / K for K in KS}
    out['two_sqrtN'] = 2 * math.sqrt(N)
    # integers K minimizing K + N/K for w = 1
    best = min(range(1, 5000), key=lambda K: (Fr(K) + Fr(N, K), K))
    out['best_int_K'] = best
    return out


# ---------------------------------------------------------------- part 2: GloVe

CONFIGS = [(632, 'kmeans'), (632, 'leaders'), (158, 'kmeans'), (2528, 'kmeans')]


def glove_runs(ds, data):
    """Fills data['glove'] one (configuration, seed) at a time and saves after each, so that an
    interrupted run resumes where it stopped (the machine is shared; --fresh starts over)."""
    truth10 = ds.gt_ids[:, :10].astype(np.int64)
    res = data.setdefault('glove', {})
    for K, kind in CONFIGS:
        key = f'{kind}-{K}'
        ws = grid(K)
        block = res.setdefault(key, dict(K=K, kind=kind, ws=ws, runs=[]))
        assert block['ws'] == ws
        rows = block['runs']
        done = {r['seed'] for r in rows}
        t0 = time.time()
        for seed in SEEDS:
            if seed in done:
                continue
            rng = np.random.default_rng(10_000 + seed)
            tr = ds.base[np.sort(rng.choice(ds.n, TRAIN, replace=False))]
            C, _, _ = ivf.kmeans(tr, K, seed, iters=ITERS if kind == 'kmeans' else 0)
            assign, d = ivf.nearest_centroid(ds.base, C, with_dist=True)
            index = ivf.IVFFlat(ds.base, C, assign)
            order = index.cell_order(ds.queries)
            rank = np.empty_like(order)
            r = np.arange(len(order))[:, None]
            rank[r, order] = np.arange(K)[None, :]
            tr_rank = rank[r, assign[truth10]]                       # 1000 x 10 cell ranks of true neighbors
            hits10 = np.cumsum(np.bincount(tr_rank.ravel(), minlength=K))
            hits1 = np.cumsum(np.bincount(tr_rank[:, 0], minlength=K))
            scanned = np.cumsum(index.sizes[order], axis=1).sum(axis=0)   # summed over queries, per w
            sizes = index.sizes
            need = {str(t): int(np.searchsorted(hits10, math.ceil(t * truth10.size - 1e-9)) + 1)
                    for t in (0.5, 0.8, 0.9, 0.95, 0.99)}
            rows.append(dict(
                seed=seed,
                hits10=[int(hits10[w - 1]) for w in ws],
                hits1=[int(hits1[w - 1]) for w in ws],
                scanned=[int(scanned[w - 1]) for w in ws],
                need=need,
                need_scanned={t: int(scanned[w - 1]) for t, w in need.items()},
                sum_sq=int((sizes.astype(np.int64) ** 2).sum()),
                max_size=int(sizes.max()), min_size=int(sizes.min()), empty=int((sizes == 0).sum()),
                rss=float(d.sum()),
                exact_w=float(np.percentile(tr_rank.max(axis=1) + 1, 50)),
            ))
            rows.sort(key=lambda r: r['seed'])
            save(data)
            print(f'{key} seed {seed}: w=1 {hits10[0] / truth10.size:.3f}, w=8 {hits10[7] / truth10.size:.3f}, '
                  f'{time.time() - t0:.0f} s', flush=True)
        assert [r['seed'] for r in rows] == SEEDS


def trace_and_certificate(ds):
    """K = 632, seed 0: the running query, cell ranks of true neighbors, and the bisector certificate."""
    K, seed = 632, 0
    rng = np.random.default_rng(10_000 + seed)
    tr = ds.base[np.sort(rng.choice(ds.n, TRAIN, replace=False))]
    C, _, _ = ivf.kmeans(tr, K, seed, iters=ITERS)
    assign = ivf.nearest_centroid(ds.base, C)
    index = ivf.IVFFlat(ds.base, C, assign)
    truth10 = ds.gt_ids[:, :10].astype(np.int64)
    order = index.cell_order(ds.queries)
    rank = np.empty_like(order)
    r = np.arange(len(order))[:, None]
    rank[r, order] = np.arange(K)[None, :]
    tr_rank = rank[r, assign[truth10]]
    out = {}

    # search agrees with the rank argument (the proposition of the article), on real searches
    for w in (1, 8, 64):
        ids = index.search(ds.queries[:200], 10, nprobe=w)
        got = sum(len(set(ids[i]) & set(truth10[i])) for i in range(200))
        assert got == int((tr_rank[:200] < w).sum()), (w, got)
        assert np.array_equal(index.dist_comps, K + np.cumsum(index.sizes[order[:200]], axis=1)[:, w - 1])
    ids = index.search(ds.queries[:50], 10, nprobe=K)
    assert np.array_equal(ids, truth10[:50])               # probing every cell is exact search

    def cell_words(c, n=6):
        ids = index.order[index.offsets[c]:index.offsets[c + 1]]
        dd = ((ds.base[ids].astype(np.float64) - C[c].astype(np.float64)) ** 2).sum(axis=1)
        return [ds.base_words[i] for i in ids[np.argsort(dd, kind='stable')[:n]]]

    def trace(qi):
        q = ds.queries[qi].astype(np.float64)
        cd = np.sqrt(np.maximum(((C.astype(np.float64) - q) ** 2).sum(axis=1), 0))
        cells = order[qi]
        wlist = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 64, 128)
        t = dict(
            word=ds.query_words[qi], index=qi,
            neighbors=[dict(word=ds.base_words[i], dist=float(ds.gt_dist[qi, j]), cell=int(assign[i]),
                            cell_rank=int(rank[qi, assign[i]]) + 1) for j, i in enumerate(truth10[qi])],
            nearest_cells=[dict(cell=int(c), dist=float(cd[c]), size=int(index.sizes[c]), words=cell_words(c))
                           for c in cells[:8]],
            found_by_w={str(w): int((tr_rank[qi] < w).sum()) for w in wlist},
            scanned_by_w={str(w): int(index.sizes[cells[:w]].sum()) for w in wlist},
            exact_w=int(tr_rank[qi].max()) + 1,
            scanned_at_exact=int(index.sizes[cells[:int(tr_rank[qi].max()) + 1]].sum()),
        )
        ids = index.search(ds.queries[qi:qi + 1], 10, nprobe=1)[0]
        t['w1_answer'] = [ds.base_words[i] for i in ids]
        t['w1_dist_comps'] = int(index.dist_comps[0])
        return t

    # the running query, and the first query of the set none of whose ten neighbors is in its nearest cell
    out['query'] = trace(ds.query_words.index(RUN_QUERY))
    out['hard'] = trace(int(np.flatnonzero((tr_rank == 0).sum(axis=1) == 0)[0]))

    # where the true neighbors are: share of the 10,000 (query, neighbor) pairs by cell rank
    flat = tr_rank.ravel()
    out['rank_share'] = {str(w): int((flat < w).sum()) for w in (1, 2, 4, 8, 16, 32, 64, 128, 632)}
    out['rank_hist'] = np.bincount(np.minimum(flat, 64), minlength=65).tolist()
    out['nn_in_first'] = int((tr_rank[:, 0] == 0).sum())
    out['all10_in_first'] = int((tr_rank.max(axis=1) == 0).sum())
    out['none_in_first'] = int(((tr_rank == 0).sum(axis=1) == 0).sum())
    exact_w = tr_rank.max(axis=1) + 1                       # smallest w with an exact top 10
    out['exact_w'] = dict(median=float(np.median(exact_w)), q1=float(np.percentile(exact_w, 25)),
                          q3=float(np.percentile(exact_w, 75)), max=int(exact_w.max()),
                          le8=int((exact_w <= 8).sum()), le64=int((exact_w <= 64).sum()))

    # bisector certificate: with c1 the nearest centroid, every vector of cell j is at distance at least
    # b_j = (|q - c_j|^2 - |q - c_1|^2) / (2 |c_1 - c_j|) from q. After w probes that return the exact
    # top 10 (w >= exact_w), the answer is proved exact when r_10 <= min of b_j over unprobed cells.
    Q = ds.queries.astype(np.float64)
    C64 = C.astype(np.float64)
    cert_w = np.empty(len(Q), dtype=np.int64)
    b2 = np.empty(len(Q))
    for i in range(len(Q)):
        d2 = ((C64 - Q[i]) ** 2).sum(axis=1)
        o = order[i]
        c1 = o[0]
        sep = np.sqrt(((C64[o[1:]] - C64[c1]) ** 2).sum(axis=1))
        b = (d2[o[1:]] - d2[c1]) / (2 * sep)                 # for cells ranked 2..K
        assert b.min() >= -1e-6
        b2[i] = b[0]
        suf = np.minimum.accumulate(b[::-1])[::-1]           # suf[t] = min of b over cells ranked t+2..K
        r10 = ds.gt_dist[i, 9]
        w = int(exact_w[i])
        while w < K and suf[w - 1] < r10:                    # unprobed cells are ranks w+1..K: b[w-1:]
            w += 1
        cert_w[i] = w
    out['cert'] = dict(
        median=float(np.median(cert_w)), q1=float(np.percentile(cert_w, 25)), q3=float(np.percentile(cert_w, 75)),
        min=int(cert_w.min()), eqK=int((cert_w == K).sum()), le64=int((cert_w <= 64).sum()),
        le316=int((cert_w <= K // 2).sum()),
        b2_median=float(np.median(b2)), r10_median=float(np.median(ds.gt_dist[:, 9])),
        r1_median=float(np.median(ds.gt_dist[:, 0])),
        b2_ge_r1=int((b2 >= ds.gt_dist[:, 0]).sum()),
    )
    # the certificate never lies: wherever it holds at w, the search with w probes is exact
    assert (cert_w >= exact_w).all()
    sizes = index.sizes
    out['seed0'] = dict(max_size=int(sizes.max()), min_size=int(sizes.min()),
                        median_size=float(np.median(sizes)),
                        sizes_hist=np.histogram(sizes, bins=[0, 200, 400, 600, 800, 1000, 1500, 2000, 10 ** 6])[0].tolist(),
                        imbalance=float(K * (sizes.astype(np.float64) ** 2).sum() / ds.n ** 2))
    return out


# ---------------------------------------------------------------- part 4: Cranfield

def cranfield():
    sys.path.insert(0, str(HERE.parent / 'dense'))
    import encode
    c = encode.cranfield_vectors()
    docs, queries = c['docs'], c['queries']
    assert docs.shape == (1400, 384) and queries.shape == (225, 384)
    truth, _ = vecdata.exact_search(docs, queries, 10)
    truth = truth.astype(np.int64)
    K = 37
    assert math.isqrt(1400) == 37
    res = dict(K=K, model=encode.MODEL, revision=encode.REVISION, ws=[1, 2, 4, 8, 37])
    for kind in ('leaders', 'kmeans'):
        rows = []
        for seed in SEEDS:
            C, assign, _ = ivf.kmeans(docs, K, seed, iters=ITERS if kind == 'kmeans' else 0)
            index = ivf.IVFFlat(docs, C, assign)
            order = index.cell_order(queries)
            rank = np.empty_like(order)
            r = np.arange(len(order))[:, None]
            rank[r, order] = np.arange(K)[None, :]
            tr_rank = rank[r, assign[truth]]
            hits = np.cumsum(np.bincount(tr_rank.ravel(), minlength=K))
            hits1 = np.cumsum(np.bincount(tr_rank[:, 0], minlength=K))
            scanned = np.cumsum(index.sizes[order], axis=1).sum(axis=0)
            rows.append(dict(seed=seed, hits10=[int(hits[w - 1]) for w in res['ws']],
                             hits1=[int(hits1[w - 1]) for w in res['ws']],
                             scanned=[int(scanned[w - 1]) for w in res['ws']]))
        res[kind] = rows
    assert all(r['hits10'][-1] == truth.size for kind in ('leaders', 'kmeans') for r in res[kind])
    return res


# ---------------------------------------------------------------- summaries and page checks

def summarize(data):
    """Exact medians and quartiles (as Fractions) of everything the page shows."""
    S = {}
    nq, k = 1000, 10
    N = 399_000
    for K_, kind_ in CONFIGS:
        key = f'{kind_}-{K_}'
        block = data['glove'][key]
        K, ws, runs = block['K'], block['ws'], block['runs']
        per_w = {}
        for j, w in enumerate(ws):
            per_w[w] = dict(
                recall10=med_iqr([Fr(r['hits10'][j], nq * k) for r in runs]),
                recall1=med_iqr([Fr(r['hits1'][j], nq) for r in runs]),
                comps=med_iqr([K + Fr(r['scanned'][j], nq) for r in runs]),
                share=med_iqr([(K + Fr(r['scanned'][j], nq)) / N for r in runs]),
            )
        need = {t: med_iqr([r['need'][t] for r in runs]) for t in runs[0]['need']}
        need_comps = {t: med_iqr([K + Fr(r['need_scanned'][t], nq) for r in runs]) for t in runs[0]['need']}
        imb = med_iqr([Fr(K * r['sum_sq'], N * N) for r in runs])
        S[key] = dict(per_w=per_w, need=need, need_comps=need_comps, imbalance=imb,
                      max_size=med_iqr([r['max_size'] for r in runs]),
                      min_size=med_iqr([r['min_size'] for r in runs]),
                      empty=max(r['empty'] for r in runs),
                      exact_w=med_iqr([Fr(r['exact_w']) for r in runs]))
    c = data['cranfield']
    S['cranfield'] = {}
    for kind in ('leaders', 'kmeans'):
        S['cranfield'][kind] = {
            w: dict(recall10=med_iqr([Fr(r['hits10'][j], 225 * 10) for r in c[kind]]),
                    recall1=med_iqr([Fr(r['hits1'][j], 225) for r in c[kind]]),
                    share=med_iqr([(c['K'] + Fr(r['scanned'][j], 225)) / 1400 for r in c[kind]]))
            for j, w in enumerate(c['ws'])}
    return S


def report(data, S):
    def f(t, places=3, pct=False):
        m, a, b = t
        if pct:
            return f'{half_up(m * 100, places)}% ({half_up(a * 100, places)} to {half_up(b * 100, places)})'
        return f'{half_up(Fr(m), places)} ({half_up(Fr(a), places)} to {half_up(Fr(b), places)})'
    for key in S:
        if key == 'cranfield':
            continue
        s = S[key]
        print(f'\n== {key}: imbalance {f(s["imbalance"], 2)}, largest list {f(s["max_size"], 0)}, '
              f'smallest {f(s["min_size"], 0)}, empty cells (max over seeds) {s["empty"]}, '
              f'median w for an exact top 10: {f(s["exact_w"], 1)}')
        for w, v in s['per_w'].items():
            if w in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512) or w == data['glove'][key]['K']:
                print(f'  w={w:5d} recall@10 {f(v["recall10"])}  recall@1 {f(v["recall1"])}  '
                      f'comps {f(v["comps"], 0)}  share {f(v["share"], 1, pct=True)}')
        for t in s['need']:
            print(f'  recall@10 >= {t}: w {f(s["need"][t], 1)}, comps {f(s["need_comps"][t], 0)}')
    for kind in ('leaders', 'kmeans'):
        print(f'\n== Cranfield {kind}')
        for w, v in S['cranfield'][kind].items():
            print(f'  w={w:3d} recall@10 {f(v["recall10"], 1, pct=True)} recall@1 {f(v["recall1"], 1, pct=True)} '
                  f'scored {f(v["share"], 1, pct=True)}')
    print('\ntrace:', json.dumps(data['trace'], indent=1)[:6000])
    print('small:', data['small'])


def check_page(data, S):
    """Every number the page shows, asserted against the results. Filled in with the article."""
    if not PAGE.exists():
        print('page not written yet: no page checks')
        return
    text = PAGE.read_text(encoding='utf-8')
    missing = []

    def chk(value, shown, places=None, where=text):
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
        counted[0] += 1

    counted = [0]
    PAGE_CHECKS(chk, data, S)
    before = counted[0]
    EXTRA_CHECKS(chk, data, S, text)
    assert not missing, f'computed but not on the page: {missing}'
    print(f'{before} values checked by chk before the fix round, {counted[0]} with its additions')
    print(f'cross-page checks passed: {CROSS_PAGE_CHECKS(data, S)}')
    print('page checks passed')


def CROSS_PAGE_CHECKS(data, S):
    """Numbers from these runs that other pages of the part quote: each is computed here from the unrounded
    values, rounded half up as the other page shows it, and asserted in its sentence on that page (read from
    the library folder of this checkout). Returns the number of checks."""
    n = [0]

    def on(slug, value, shown, phrase):
        """`shown` is value rounded half up to its places ('%' and thousands separators as shown); `phrase`,
        containing it, must be on the page `slug`."""
        text = (PAGE.parent / f'{slug}.md').read_text(encoding='utf-8')
        plain = shown.replace('%', '')
        got = half_up(Fr(value), len(plain.split('.')[1]) if '.' in plain else 0)
        assert got == plain, (slug, got, shown)
        assert shown in phrase and phrase in text, (slug, phrase)
        n[0] += 1

    N, nq = 399_000, 1000
    km = S['kmeans-632']
    assert data['glove']['kmeans-632']['K'] == 632 and len(data['glove']['kmeans-632']['runs']) == 30
    # Nearest Neighbor Search in High Dimensions: K = 632 k-means cells, w = 8, all 1,000 queries, 30 seeds
    nns = 'nearest-neighbor-search-in-high-dimensions'
    v = km['per_w'][8]
    on(nns, v['recall10'][0], '0.808', 'measures a recall@10 of 0.808 (over all 1,000 queries')
    on(nns, v['comps'][0], '7,011', 'with 7,011 distance computations per query, centroids included')
    on(nns, v['comps'][0] / N * 100, '1.8%', '1.8% of the base')
    on(nns, 632, '632', 'an index of 632 k-means cells of which eight are searched (medians over 30 seeds)')
    on(nns, nq, '1,000', 'over all 1,000 queries')
    # Locality-Sensitive Hashing: the cost of a recall@10 of 0.9 with K = 632 (median of 30 seeds)
    on('locality-sensitive-hashing', km['need_comps']['0.9'][0], '15,259',
       'with 632 cells, it reaches a recall@10 of 0.9 with 15,259 distance computations, the 632 comparisons '
       'with cell centers included (median of 30 seeds)')
    # Product Quantization: the median distance of a query's nearest and tenth nearest neighbor
    cert = data['trace']['cert']
    on('product-quantization', cert['r1_median'], '0.737',
       'the nearest neighbor of a typical query is at distance 0.737 and its tenth at about 0.85')
    on('product-quantization', cert['r10_median'], '0.85',
       'the nearest neighbor of a typical query is at distance 0.737 and its tenth at about 0.85')
    return n[0]


def EXTRA_CHECKS(chk, data, S, text):
    """Fix-round additions (22 December 2026): claims the revised page makes from the stored runs."""
    N = 399_000
    km, ld = S['kmeans-632'], S['leaders-632']
    rows = (1, 2, 4, 8, 16, 32, 64, 128)

    def on_page(phrase):
        assert phrase in text, phrase
    # quartile spreads of the table's other columns (rows 1 to 128)
    assert max(km['per_w'][w]['recall1'][2] - km['per_w'][w]['recall1'][1] for w in rows) < Fr(2, 100)
    on_page('less than 0.02 apart')
    assert max(max(v['comps'][0] - v['comps'][1], v['comps'][2] - v['comps'][0]) / v['comps'][0]
               for v in (km['per_w'][w] for w in rows)) < Fr(12, 1000)
    on_page('within 1.2 percent of the median')
    # recall@1 above recall@10 in the table's rows (and not at every w: it fails beyond 256)
    assert all(km['per_w'][w]['recall1'][0] > km['per_w'][w]['recall10'][0] for w in rows)
    assert any(v['recall1'][0] <= v['recall10'][0] for w, v in km['per_w'].items() if w < 632)
    on_page('in every row of the table below 632 probes')
    # paired by seed: the leaders' first probe finds fewer neighbors than the k-means cells', every seed
    rk, rl = data['glove']['kmeans-632']['runs'], data['glove']['leaders-632']['runs']
    assert [r['seed'] for r in rk] == [r['seed'] for r in rl] == SEEDS
    assert all(l['hits10'][0] < k['hits10'][0] for k, l in zip(rk, rl))
    # ... and k-means lowered the residual sum of squares over all stored vectors, every seed
    assert all(k['rss'] < l['rss'] for k, l in zip(rk, rl))
    on_page('in every seed (on the training sample')
    ck, cl = data['cranfield']['kmeans'], data['cranfield']['leaders']
    assert all(k['hits10'][0] > l['hits10'][0] for k, l in zip(ck, cl))
    on_page('k-means cells did better than the leaders in every one of the 30 seeds')
    # "a little over two and a half times" at a recall of 0.95; "three times the distance computations" at 0.9
    r95 = ld['need_comps']['0.95'][0] / km['need_comps']['0.95'][0]
    assert Fr(5, 2) < r95 < Fr(275, 100), float(r95)
    on_page('a little over two and a half times')
    on_page('three times the distance computations')
    # the running query: about a four-hundredth of a scan's work
    assert 380 < Fr(N, data['trace']['query']['w1_dist_comps']) < 420
    on_page('about a four-hundredth')
    # memory of the vectors, 400 bytes each; the finest index has four times sqrt(N) cells
    chk(Fr(N * 100 * 4, 10 ** 6), '159.6')
    assert 100 * 4 == 400
    on_page('400 bytes each')
    assert 2528 == 4 * 632 and data['small']['best_int_K'] == 632
    on_page('four times $\\sqrt{N}$')


def PAGE_CHECKS(chk, data, S):
    N = 399_000
    small, t = data['small'], data['trace']
    km, ld, k158 = S['kmeans-632'], S['leaders-632'], S['kmeans-158']

    def pct(x, shown):                       # a Fraction share shown as a percentage
        chk(Fr(x) * 100, shown)

    # opening, the structure, the cost model
    q = t['query']
    assert q['word'] == 'neighborhood' and [n['word'] for n in q['neighbors']] == [
        'neighborhoods', 'neighbourhood', 'suburb', 'downtown', 'residential', 'area', 'suburban', 'city',
        'town', 'apartment']
    assert [n['cell_rank'] for n in q['neighbors']] == [1] * 9 + [2]
    for n, shown in zip(q['neighbors'], ['0.582', '0.635', '0.731', '0.742', '0.754', '0.770', '0.773', '0.780',
                                          '0.784', '0.798']):
        chk(n['dist'], shown)
    chk(q['w1_dist_comps'], '1,019')
    cells = q['nearest_cells']
    assert cells[0]['size'] == 387 and cells[1]['size'] == 448 and 632 + 387 + 448 == 1467
    chk(632 + 387 + 448, '1,467')
    assert cells[0]['words'] == ['downtown', 'city', 'york', 'philadelphia', 'boston', 'richmond']
    assert cells[1]['words'][:3] == ['room', 'empty', 'bathroom'] and 'kitchen' in cells[1]['words']
    assert q['w1_answer'][-1] == 'suburbs' and q['found_by_w']['1'] == 9 and q['found_by_w']['2'] == 10
    h = t['hard']
    assert h['word'] == 'epidemic' and [n['word'] for n in h['neighbors']] == [
        'outbreak', 'cholera', 'pandemic', 'epidemics', 'disease', 'plague', 'flu', 'outbreaks', 'hiv', 'influenza']
    assert [n['cell_rank'] for n in h['neighbors']] == [2, 2, 2, 2, 3, 2, 2, 2, 3, 2]
    assert [c['size'] for c in h['nearest_cells'][:3]] == [385, 368, 560]
    chk(h['nearest_cells'][0]['dist'], '0.860')
    chk(h['nearest_cells'][1]['dist'], '0.863')
    chk(h['nearest_cells'][1]['dist'] - h['nearest_cells'][0]['dist'], '0.003')
    assert h['nearest_cells'][0]['words'][:4] == ['exacerbated', 'upheaval', 'hardship', 'cutbacks']
    assert h['w1_answer'][:4] == ['famine', 'alarming', 'scourge', 'crisis']
    assert h['found_by_w']['1'] == 0 and h['found_by_w']['2'] == 8 and h['found_by_w']['3'] == 10
    chk(632 + 385, '1,017')
    chk(632 + 385 + 368, '1,385')
    chk(632 + 385 + 368 + 560, '1,945')
    assert h['w1_dist_comps'] == 1017
    chk((632 * 100 * 4 + N * 4 + 633 * 8) / 1e6, '1.85')
    chk(small['sqrtN'], '631.7')
    assert small['best_int_K'] == 632
    chk(small['cost_w1']['632'], '1,263')
    chk(small['cost_w1']['158'], '2,683')
    chk(small['cost_w1']['2528'], '2,686')
    pct(Fr(small['cost_w1']['632']) / N, '0.32%')
    chk(N / 158, '2,525')
    # Jegou et al., Table V: 1,947 codes scanned with one probe of 1,024 cells over 1,000,991 vectors
    chk(1_000_991 / 1024, '978')

    # the table for K = 632
    rows = {1: ('0.436', '0.432', '0.437', '0.494', '1,438', '0.36%'),
            2: ('0.575', '0.570', '0.579', '0.637', '2,249', '0.56%'),
            4: ('0.702', '0.699', '0.705', '0.757', '3,858', '0.97%'),
            8: ('0.808', '0.805', '0.812', '0.847', '7,011', '1.76%'),
            16: ('0.888', '0.886', '0.890', '0.914', '13,117', '3.29%'),
            32: ('0.942', '0.940', '0.944', '0.958', '24,902', '6.24%'),
            64: ('0.976', '0.975', '0.977', '0.983', '47,772', '11.97%'),
            128: ('0.992', '0.992', '0.993', '0.994', '92,185', '23.10%')}
    for w, (r, a, b, r1, comps, share) in rows.items():
        v = km['per_w'][w]
        chk(v['recall10'][0], r)
        chk(v['recall10'][1], a)
        chk(v['recall10'][2], b)
        chk(v['recall1'][0], r1)
        chk(v['comps'][0], comps)
        pct(v['comps'][0] / N, share)
    v = km['per_w'][632]
    assert v['recall10'][1] == 1 and v['recall1'][1] == 1
    chk(v['comps'][0], '399,632')
    pct(v['comps'][0] / N, '100.16%')
    assert max(v['recall10'][2] - v['recall10'][1] for v in km['per_w'].values()) <= Fr(9, 1000)
    assert all(km['per_w'][w]['recall1'][0] > km['per_w'][w]['recall10'][0] for w in rows)
    # readings
    chk(km['imbalance'][0], '1.29')
    chk(km['imbalance'][1], '1.27')
    chk(km['imbalance'][2], '1.29')
    chk(632 + 1.29 * 631, '1,446')
    assert abs(1446 / float(km['per_w'][1]['comps'][0]) - 1) < 0.01
    chk(km['max_size'][0], '2,216')
    chk(km['min_size'][0], '74')
    assert km['empty'] == 0
    chk(km['per_w'][8]['recall10'][0] - km['per_w'][1]['recall10'][0], '0.372')
    chk(km['per_w'][64]['recall10'][0] - km['per_w'][8]['recall10'][0], '0.168')
    assert (km['need']['0.9'][0], km['need']['0.9'][1], km['need']['0.9'][2]) == (19, 18, 19)
    chk(km['need_comps']['0.9'][0], '15,259')
    pct(km['need_comps']['0.9'][0] / N, '3.8')
    assert (km['need']['0.95'][0], km['need']['0.95'][1], km['need']['0.95'][2]) == (37, 36, 38)
    chk(km['need_comps']['0.95'][0], '28,478')
    pct(km['need_comps']['0.95'][0] / N, '7.1')
    chk(km['need']['0.99'][0], '110.5')
    assert (km['need']['0.99'][1], km['need']['0.99'][2]) == (107, 113)
    chk(km['need_comps']['0.99'][0], '79,173')
    assert abs(float(km['need_comps']['0.99'][0]) / N - 0.2) < 0.005
    chk(km['need_comps']['0.99'][0] / km['need_comps']['0.95'][0], '2.8')

    # leaders
    chk(ld['per_w'][1]['recall10'][0], '0.279')
    chk(ld['per_w'][1]['recall10'][1], '0.273')
    chk(ld['per_w'][1]['recall10'][2], '0.285')
    chk(ld['per_w'][1]['comps'][0], '2,263')
    chk(ld['imbalance'][0], '2.63')
    chk(ld['imbalance'][1], '2.38')
    chk(ld['imbalance'][2], '2.74')
    chk(ld['max_size'][0], '9,027')
    chk(N / float(ld['max_size'][0]), '44')
    chk(ld['need']['0.9'][0], '37.5')
    chk(ld['need_comps']['0.9'][0], '45,398')
    chk(ld['need_comps']['0.95'][0], '74,906')
    assert abs(float(ld['need_comps']['0.9'][0] / km['need_comps']['0.9'][0]) - 3) < 0.05

    # Cranfield
    c = S['cranfield']
    cr = {1: (('40.7%', '38.9', '41.9', '6.2%'), ('57.3%', '55.6', '58.4', '5.9%')),
          2: (('57.9%', '57.2', '59.3', '9.6%'), ('73.9%', '73.1', '74.4', '8.9%')),
          4: (('74.7%', '73.8', '76.3', '16.0%'), ('86.6%', '85.7', '87.2', '14.9%')),
          8: (('88.2%', '87.4', '89.0', '28.7%'), ('95.0%', '94.4', '95.3', '26.1%'))}
    for w, pair in cr.items():
        for kind, (r, a, b, share) in zip(('leaders', 'kmeans'), pair):
            v = c[kind][w]
            pct(v['recall10'][0], r)
            pct(v['recall10'][1], a)
            pct(v['recall10'][2], b)
            pct(v['share'][0], share)
    assert data['cranfield']['model'] == 'sentence-transformers/all-MiniLM-L6-v2'

    # where the neighbors are (seed 0)
    rs = t['rank_share']
    for w, shown in (('1', '4,408'), ('4', '7,014'), ('8', '8,073'), ('16', '8,934'), ('32', '9,455'), ('64', '9,773')):
        chk(rs[w], shown)
    chk(rs['2'] - rs['1'], '1,425')
    chk(10000 - rs['64'], '227')
    chk(10000 - rs['128'], '86')
    assert t['all10_in_first'] == 127 and t['none_in_first'] == 137 and t['nn_in_first'] == 502
    e = t['exact_w']
    assert (e['median'], e['q1'], e['q3'], e['max']) == (13, 4, 39, 366)
    assert round(100 * (1 - rs['1'] / 10000)) == 56 and round(100 * rs['1'] / 10000) == 44
    chk(100 * (1 - rs['64'] / 10000), '2.3')
    # the certificate
    cert = t['cert']
    assert cert['eqK'] == 840 and cert['le64'] == 11 and cert['le316'] == 22 and cert['b2_ge_r1'] == 6
    assert cert['median'] == 632
    chk(cert['b2_median'], '0.045')
    chk(cert['r10_median'], '0.850')
    chk(cert['r1_median'], '0.737')
    chk(small['line_q34']['bisector'], '0.1')
    # worked problems
    chk(2 * math.sqrt(N), '1,263')
    chk(math.sqrt(4 * N), '1,263')
    chk(2 * math.sqrt(4 * N), '2,527')
    chk(math.sqrt(16 * N), '2,527')
    chk(2 * math.sqrt(16 * N), '5,053')
    chk(100 * 2 * math.sqrt(4 * N) / N, '0.63')
    chk(100 * 2 * math.sqrt(16 * N) / N, '1.27')
    chk(16 * N / 632, '10,101')
    chk(632 + 16 * N / 632, '10,733')
    assert round(N / 2527) == 158 and round(N / 632) == 631
    assert 700 ** 2 + 3 * 100 ** 2 == 520_000 and Fr(4 * 520_000, 1_000_000) == Fr(208, 100)
    assert Fr(7, 10) * 700 + Fr(3, 10) * 100 == 520 and Fr(208, 100) * 250 == 520

    # K = 158 against K = 632
    PAGE_CHECKS_158(chk, pct, km, k158, N, S['kmeans-2528'])


def PAGE_CHECKS_158(chk, pct, km, k158, N, k2528=None):
    for s, r1, c1, imb, need9, c8, c9, c95, c99 in (
            (k158, '0.509', '3,240', '1.24', 9, '12,828', '27,714', '46,088', '116,835'),
            (km, '0.436', '1,438', '1.29', 19, '7,011', '15,259', '28,478', '79,173'),
            (k2528, '0.359', '2,786', '1.64', 40, '6,251', '11,709', '21,171', '60,102')):
        chk(s['per_w'][1]['recall10'][0], r1)
        chk(s['per_w'][1]['comps'][0], c1)
        chk(s['imbalance'][0], imb)
        assert s['need']['0.9'][0] == need9
        chk(s['need_comps']['0.8'][0], c8)
        chk(s['need_comps']['0.9'][0], c9)
        chk(s['need_comps']['0.95'][0], c95)
        chk(s['need_comps']['0.99'][0], c99)
    chk(k2528['max_size'][0], '962')
    assert k2528['min_size'][0] == 1 and k2528['min_size'][2] == 1 and k2528['empty'] == 0
    assert round(N / 2528) == 158 and abs(N / 158 - 2500) < 30
    # the figure's caption: the K = 2,528 curve crosses the K = 632 curve near a recall of 0.75
    # (at about 5,000 comparisons K = 632 has the higher recall, at about 6,300 K = 2,528 has)
    assert km['per_w'][4]['recall10'][0] > k2528['per_w'][4]['recall10'][0]
    a = [(float(v['comps'][0]), float(v['recall10'][0])) for v in km['per_w'].values()]
    b = [(float(v['comps'][0]), float(v['recall10'][0])) for v in k2528['per_w'].values()]

    def at(curve, cost):                     # recall interpolated on log cost
        import bisect
        xs = [math.log(c) for c, _ in curve]
        i = min(max(bisect.bisect_left(xs, math.log(cost)), 1), len(xs) - 1)
        t = (math.log(cost) - xs[i - 1]) / (xs[i] - xs[i - 1])
        return curve[i - 1][1] + t * (curve[i][1] - curve[i - 1][1])
    cross = [c for c in range(3000, 12000, 50) if at(b, c) >= at(a, c)]
    assert 0.70 < at(a, cross[0]) < 0.80, (cross[0], at(a, cross[0]))
    # the counterexample to "unequal lists always cost more": the benchmark article's index over the 5,000
    # most frequent words (its results file; 30 seeds), whose queries are not distributed like its base
    bj = json.loads((HERE / 'data' / 'benchmarking-vector-indexes.json').read_text(encoding='utf-8'))['n5000']
    runs5 = bj['ivf']['runs']
    assert bj['K'] == 71 and bj['n'] == 5000 and len(runs5) == 30
    imb5 = med_iqr([Fr(71 * r['sum_sq'], 5000 * 5000) for r in runs5])[0]
    chk(imb5, '1.17')
    chk(Fr(5000, 71), '70.4')
    chk(imb5 * Fr(5000, 71), '82.6')
    chk(med_iqr([Fr(r['dist'][0], 1000) - 71 for r in runs5])[0], '60.1')


def save(data):
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    small = small_cases()
    data = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() and '--fresh' not in sys.argv else {}
    data['small'] = small
    if '--check' not in sys.argv:
        t = time.time()
        data['meta'] = dict(n=399_000, d=100, train=TRAIN, iters=ITERS, seeds=SEEDS,
                            numpy=np.__version__, python=sys.version.split()[0])
        if 'cranfield' not in data:
            data['cranfield'] = cranfield()
            save(data)
        ds = vecdata.dataset()
        assert ds.n == 399_000 and ds.d == 100
        if 'trace' not in data:
            data['trace'] = trace_and_certificate(ds)
            save(data)
        glove_runs(ds, data)
        save(data)
        print(f'wrote {OUT} in {time.time() - t:.0f} s')
    S = summarize(data)
    report(data, S)
    check_page(data, S)
