"""Numbers and tables for the library article `vector-search-on-disk-and-with-filters`
(app/content/library/vector-search-on-disk-and-with-filters.md).

Parts
  1. RobustPrune (Subramanya et al. 2019, Algorithm 2) on the twelve points of the `hnsw` article, and
     the convergence property proved in the article: on a graph in which every point's out-neighbors
     are RobustPrune(p, all other points, alpha, no degree bound), a greedy walk towards a base point
     reaches a neighbor at most 1/alpha times as far at every step. Checked on the twelve points and on
     300 random points in 8 dimensions.
  2. Disk arithmetic for the worked problems.
  3. The anisotropic loss of Guo et al. (2020): h_par and h_orth of Theorem 3.2 by numerical
     integration, eta = h_par / h_orth against the limit of Theorem 3.4, a Monte Carlo check of the
     decomposition in 3 and 100 dimensions, and the two-codeword example of the article.
  4. Tables from the seeded runs of filters_runs.py (data/filters-runs.json): 30 seeds, median and
     interquartile range in exact fractions for the integer counts. Seed 0 is recomputed and must
     reproduce its stored record (skipped with --no-rebuild).
  5. The filtered example of the opening (query "epidemic", seed-0 graph and filters).
  6. Further page checks on values printed above (the example's distances and results, walk lengths and bounds,
     the Monte Carlo ratios), and worked problem 4 (two codewords) in exact fractions.

Every table row and every value passed to shown() is asserted to appear in the article.

Run: python tools/experiments/vectors/vector-search-on-disk-and-with-filters.py
Either Python; NumPy only. About two minutes.
"""
import json
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vecdata  # noqa: E402  (before numpy)

import numpy as np  # noqa: E402

import filters_runs as fr  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SLUG = 'vector-search-on-disk-and-with-filters'
PAGE = ROOT / 'app' / 'content' / 'library' / f'{SLUG}.md'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else None
missing = []


CHECKED = []


def shown(*strings):
    for s in strings:
        CHECKED.append(s)
        if page is not None and s not in page:
            missing.append(s)


def half_up(value, places):
    value = Fr(value)
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return ('-' if value < 0 else '') + f'{whole:,}' + (f'.{part:0{places}d}' if places else '')


def quartiles(values):
    c = sorted(Fr(v) for v in values)

    def at(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (c[hi] - c[lo]) * (pos - lo)
    return at(Fr(1, 4)), at(Fr(1, 2)), at(Fr(3, 4))


def miqr(values, places, scale=1):
    q1, m, q3 = quartiles([Fr(v) / scale for v in values])
    return f'{half_up(m, places)} ({half_up(q1, places)} to {half_up(q3, places)})'


def med(values, places, scale=1):
    return half_up(quartiles([Fr(v) / scale for v in values])[1], places)


def fmed(values, places):
    """Median of floats (quantization errors), formatted."""
    return f'{float(np.median(np.array(values, dtype=np.float64))):,.{places}f}'


def table(header, rows):
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    for r in rows:
        line = '| ' + ' | '.join(str(c) for c in r) + ' |'
        lines.append(line)
        shown(line)
    print('\n'.join(lines) + '\n')


# ==== 1. RobustPrune ================================================================================
print('== 1. RobustPrune ==')
PTS = [[15, 0], [14, 15], [17, 6], [10, 19], [7, 2], [2, 13], [15, 17], [4, 14], [15, 20], [16, 16], [13, 6], [20, 6]]
assert PTS == json.loads((HERE / 'data' / 'hnsw-example.json').read_text(encoding='utf-8'))['points']


def d2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def robust_prune(points, p, cand, alpha, R, log=None):
    """Algorithm 2 with squared distances: alpha * d(p*, p') <= d(p, p') becomes
    alpha^2 * d2(p*, p') <= d2(p, p'). Ties in the arg min go to the smaller index."""
    V = set(cand) - {p}
    out = []
    while V:
        star = min(V, key=lambda v: (d2(points[p], points[v]), v))
        out.append(star)
        if len(out) == R:
            break
        removed = sorted(v for v in V if alpha * alpha * d2(points[star], points[v]) <= d2(points[p], points[v]))
        if log is not None:
            log.append((star, d2(points[p], points[star]), [v for v in removed if v != star]))
        V -= set(removed)
    return out


for alpha, want in ((1, None), (2, None)):
    log = []
    nb = robust_prune(PTS, 1, range(12), alpha, 11, log)
    print(f'element 1, alpha = {alpha}: out-neighbors {nb}')
    for star, dist, removed in log:
        print(f'   keep {star} (squared distance {dist}); remove {removed}')
P1 = robust_prune(PTS, 1, range(12), 1, 11)
P2 = robust_prune(PTS, 1, range(12), 2, 11)
assert set(P1) <= set(P2) and len(P2) > len(P1)
shown('out-neighbors ' + ', '.join(map(str, P1)), 'out-neighbors ' + ', '.join(map(str, P2)))


def full_graph(points, alpha):
    n = len(points)
    return [robust_prune(points, p, range(n), alpha, n - 1) for p in range(n)]


def greedy_to(points, graph, s, target):
    """GreedySearch(s, x_target, 1, 1): squared distances to the target along the walk."""
    cur, path = s, [d2(points[s], points[target])]
    while cur != target:
        nxt = min(graph[cur], key=lambda v: (d2(points[v], points[target]), v))
        if d2(points[nxt], points[target]) >= path[-1]:
            return path, False
        cur = nxt
        path.append(d2(points[cur], points[target]))
    return path, True


def check_convergence(points, alpha):
    """Every walk reaches its target, and each step divides the distance by at least alpha
    (the squared distance by alpha^2), except that the last step may jump straight to the target."""
    graph = full_graph(points, alpha)
    n, longest, stalled = len(points), 0, 0
    for s in range(n):
        for t in range(n):
            path, ok = greedy_to(points, graph, s, t)
            if alpha > 1:
                assert ok
                assert all(alpha * alpha * b <= a for a, b in zip(path, path[1:])), (s, t, path)
            stalled += not ok          # possible only for alpha = 1, at a tie in distance
            longest = max(longest, len(path) - 1)
    return longest, sum(len(g) for g in graph) / n, stalled


LONG12, LONG300, MC = {}, {}, {}
for alpha in (1, 1.5, 2):
    longest, deg, stalled = check_convergence(PTS, alpha)
    LONG12[alpha] = longest
    print(f'twelve points, alpha = {alpha}: {132 - stalled} of the 132 greedy walks between distinct points reach '
          f'their target; longest walk {longest} steps; mean out-degree {deg:.2f}')
    shown(f'{132 - stalled} of the 132' if stalled else 'all 132')
    shown(f'{deg:.2f}')
rng = np.random.default_rng(3)
R300 = rng.integers(0, 1000, size=(300, 8)).tolist()
dmin = min(d2(a, b) for i, a in enumerate(R300) for b in R300[:i])
dmax = max(d2(a, b) for i, a in enumerate(R300) for b in R300[:i])
aspect = math.sqrt(dmax / dmin)
# ties among the 300 points (their coordinates are whole numbers): points with two others at one distance
# from them (the ties that matter for a walk toward that point), and pairs of pairs at equal distances
tied_points = 0
for i, a in enumerate(R300):
    dists = [d2(a, b) for j, b in enumerate(R300) if j != i]
    tied_points += len(set(dists)) < len(dists)
pair_d = {}
for i, a in enumerate(R300):
    for b in R300[:i]:
        pair_d[d2(a, b)] = pair_d.get(d2(a, b), 0) + 1
equal_pairs = sum(c * (c - 1) // 2 for c in pair_d.values())
print(f'300 random points: {tied_points} have two other points at the same distance; '
      f'{equal_pairs} pairs of pairs at equal distances')
# 538 = C(c, 2) summed over the distance values held by c > 1 pairs (520 values held by two pairs, 6 by
# three); the second review's 532 is the sum of c - 1, which counts a triple as two coincidences, not three
assert (tied_points, equal_pairs) == (11, 538)
assert sorted({c for c in pair_d.values() if c > 1}) == [2, 3] and sum(c == 3 for c in pair_d.values()) == 6
shown(f'{tied_points} of the 300 points', f'{equal_pairs} pairs of pairs', f'all {300 * 299:,} between distinct points')
for alpha in (1, 1.2, 2):
    longest, deg, stalled = check_convergence(R300, alpha)
    LONG300[alpha] = longest
    assert stalled == 0
    bound = '' if alpha == 1 else f'; bound log_alpha(aspect ratio) + 1 = {math.log(aspect, alpha) + 1:.1f}'
    assert alpha == 1 or longest <= math.log(aspect, alpha) + 1
    print(f'300 random points in 8 dimensions (aspect ratio {aspect:.1f}), alpha = {alpha}: longest walk {longest} steps, '
          f'mean out-degree {deg:.1f}{bound}')
    shown(f'{deg:.1f}')

# ==== 2. Disk arithmetic ============================================================================
print('\n== 2. Disk arithmetic ==')
N, DIM, R = 399000, 100, 32
record = DIM * 4 + 4 + R * 4
per_sector = 4096 // record
# megabytes rounded half-up from exact arithmetic: 399,000 x 25 bytes is exactly 9.975 MB
MB_FILE, MB_CODES, MB_VEC = (half_up(Fr(b, 10 ** 6), places) for b, places in ((N * record, 1), (N * 25, 2), (N * DIM * 4, 1)))
print(f'record: {DIM * 4} + 4 + {R * 4} = {record} bytes; {per_sector} whole records per 4,096-byte sector; file '
      f'{N * record:,} bytes ({MB_FILE} MB); 25-byte codes in memory {MB_CODES} MB; full vectors {MB_VEC} MB')
assert MB_CODES == '9.98'
shown(f'= {record}$ bytes', f'{MB_FILE} MB', f'{MB_CODES} MB', f'{MB_VEC} MB')
assert per_sector == 7
# the paper's billion-point case: 32 bytes per point of product-quantization codes
print(f'10^9 points: 128-byte vectors {1e9 * 128 / 1e9:.0f} GB; 32-byte codes {1e9 * 32 / 1e9:.0f} GB')

# ==== 3. The anisotropic loss =======================================================================
print('\n== 3. Anisotropic loss ==')


def h_parts(dim, T, steps=200000):
    """h_par and h_orth of Theorem 3.2 for w(t) = 1(t >= T) and a unit datapoint (section 3.2):
    h_par = (d - 1) int_0^arccos(T) (sin^(d-2) - sin^d),  h_orth = int_0^arccos(T) sin^d  (midpoint rule)."""
    top = math.acos(T)
    th = (np.arange(steps) + 0.5) * (top / steps)
    s = np.sin(th)
    w = top / steps
    return (dim - 1) * float(np.sum(s ** (dim - 2) - s ** dim)) * w, float(np.sum(s ** dim)) * w


def eta(dim, T):
    a, b = h_parts(dim, T)
    return a / b


T = 0.2
limit = T * T / (1 - T * T)
assert abs(99 * limit - 4.125) < 1e-12
print(f'T = 0.2: limit T^2/(1 - T^2) = {limit:.6f}; times (d - 1) = 99: {99 * limit:.3f}')
for dim in (3, 10, 100, 300):
    print(f'   d = {dim}: eta = {eta(dim, T):.3f}; eta / (d - 1) = {eta(dim, T) / (dim - 1):.4f}')
shown(f'{eta(100, T):.3f}', f'{eta(3, T):.3f}', '4.125')
assert abs(eta(3, 0.0) - 1.0) < 1e-6          # T = 0: parallel and orthogonal weighted equally


def monte_carlo(dim, T, n, seed):
    """E[1(q.x >= T) (q.r)^2] over uniform unit q, for r = x (parallel), r = u (orthogonal), r = 0.6 x + 0.8 u."""
    rng = np.random.default_rng(seed)
    acc = np.zeros(3)
    for _ in range(n // 200000):
        q = rng.standard_normal((200000, dim))
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        par, orth = q[:, 0], q[:, 1]                 # x = e_1, u = e_2
        w = par >= T
        acc += np.array([(par[w] ** 2).sum(), (orth[w] ** 2).sum(), ((0.6 * par[w] + 0.8 * orth[w]) ** 2).sum()])
    return acc / n


for dim, n in ((3, 4_000_000), (100, 4_000_000)):
    lp, lo, lm = monte_carlo(dim, T, n, 5)
    MC[dim] = lp / lo
    e = eta(dim, T)
    print(f'   d = {dim}: Monte Carlo loss ratio parallel/orthogonal {lp / lo:.3f} (eta {e:.3f}); mixed residual '
          f'{lm:.6f} against 0.36 L_par + 0.64 L_orth = {0.36 * lp + 0.64 * lo:.6f}')
    assert abs(lp / lo - e) / e < 0.03
    assert abs(lm - (0.36 * lp + 0.64 * lo)) / lm < 0.03

# the two-codeword example: x = (1, 0), codewords a = (0.8, 0), b = (1, 0.3)
x, ca, cb = np.array([1.0, 0.0]), np.array([0.8, 0.0]), np.array([1.0, 0.3])
for name, c in (('a', ca), ('b', cb)):
    r = x - c
    par = float(r @ x) ** 2
    orth = float(r @ r) - par
    print(f'   codeword {name}: squared residual {float(r @ r):.2f} (parallel {par:.2f}, orthogonal {orth:.2f}); '
          f'anisotropic loss with eta = 4.125: {4.125 * par + orth:.3f}')
for deg in (10, 30, 90):
    q = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
    print(f'   query at {deg} degrees: true dot product {float(q @ x):.3f}; with a {float(q @ ca):.3f} '
          f'(error {float(q @ (x - ca)):+.3f}); with b {float(q @ cb):.3f} (error {float(q @ (x - cb)):+.3f})')
shown('0.165', '0.985', '0.788', '1.037', '+0.197', '-0.052')

# ==== 4. The seeded runs ============================================================================
print('\n== 4. Seeded runs ==')
have = os.path.exists(fr.PATH)
RUNS = fr.load()['seeds'] if have else {}
print('seeds present:', len(RUNS))
FULL = len(RUNS) == 30
NQ = 100


def col(*keys):
    out = []
    for seed in sorted(RUNS, key=int):
        v = RUNS[seed]
        for k in keys:
            v = v[k]
        out.append(v)
    return out


STRATS = ('post-100', 'post-2k/s', 'during-a', 'during-b', 'during-c')
if FULL:
    summary = {}
    for kind in ('random', 'clustered'):
        rows_r, rows_c = [], []
        summary[kind] = {}
        for s in fr.SELECTIVITIES:
            key = f'{kind}|{s}'
            passing = col('filters', key, 'passing')
            assert len(set(passing)) == 1
            rows_r.append([s, f'{passing[0]:,}', '1.000'] +
                          [miqr(col('filters', key, st, 'hits'), 3, NQ * 10) for st in STRATS])
            rows_c.append([s, f'{passing[0]:,}'] +
                          [med(col('filters', key, st, 'dist_comps'), 0, NQ) for st in STRATS])
            summary[kind][str(s)] = {st: {'recall': float(quartiles([Fr(v, NQ * 10) for v in col('filters', key, st, 'hits')])[1]),
                                          'dist': float(quartiles([Fr(v, NQ) for v in col('filters', key, st, 'dist_comps')])[1])}
                                     for st in STRATS}
            summary[kind][str(s)]['pre'] = {'recall': 1.0, 'dist': passing[0]}
        print(f'{kind} filter: recall@10')
        table(['$s$', 'Passing', 'Filter first', 'After, list 100', 'After, list $2k/s$', 'During (a)', 'During (b)', 'During (c)'],
              rows_r)
        print(f'{kind} filter: distance computations per query (filter first: the number passing)')
        table(['$s$', 'Filter first', 'After, list 100', 'After, list $2k/s$', 'During (a)', 'During (b)', 'During (c)'], rows_c)
    key = 'random|0.05'
    print('random, s = 0.05: queries (of 100) with fewer than ten results, median: post-100',
          med(col('filters', key, 'post-100', 'short'), 1), 'during-b', med(col('filters', key, 'during-b', 'short'), 1),
          'during-c', med(col('filters', key, 'during-c', 'short'), 1))
    key = 'clustered|0.05'
    print('clustered, s = 0.05: queries with fewer than ten results, median: post-100',
          med(col('filters', key, 'post-100', 'short'), 1), 'during-b', med(col('filters', key, 'during-b', 'short'), 1))

    print('beam search, L = 50')
    table(['Beam width $W$', 'Round trips per query', 'Elements read per query', 'Distance computations per query', 'Recall@10'],
          [[W, miqr(col('beam', str(W), 'rounds'), 1, NQ), med(col('beam', str(W), 'reads'), 1, NQ),
            med(col('beam', str(W), 'dist_comps'), 0, NQ), miqr(col('beam', str(W), 'hits'), 3, NQ * 10)] for W in fr.BEAMS])
    r1 = quartiles([Fr(v, NQ) for v in col('beam', '1', 'rounds')])[1]
    r8 = quartiles([Fr(v, NQ) for v in col('beam', '8', 'rounds')])[1]
    print(f'at an assumed 0.2 ms per round trip: W = 1 {float(r1) * 0.2:.1f} ms, W = 8 {float(r8) * 0.2:.1f} ms')
    shown(f'{float(r1) * 0.2:.1f} ms', f'{float(r8) * 0.2:.1f} ms')

    print('quantization: 256 codewords for 5,000 vectors')
    rows = []
    for label, name in (('k-means', 'kmeans'), ('Anisotropic, $\\eta = 4.125$', 'anisotropic')):
        rows.append([label,
                     fmed([v / 5000 for v in col('quantization', name, 'parallel')], 4),
                     fmed([v / 5000 for v in col('quantization', name, 'orthogonal')], 4),
                     fmed(col('quantization', name, 'codeword_norm_mean'), 3)])
    table(['Codebook', 'Parallel residual, mean square', 'Orthogonal residual, mean square', "Mean length of a vector's codeword"], rows)
    rows = []
    for label, name in (('k-means', 'kmeans'), ('Anisotropic, $\\eta = 4.125$', 'anisotropic')):
        rows.append([label,
                     fmed([a / b for a, b in zip(col('quantization', name, 'ip_error_uniform_T'),
                                                 col('quantization', 'pairs_uniform_T'))], 5),
                     fmed([a / b for a, b in zip(col('quantization', name, 'ip_error_real_T'),
                                                 col('quantization', 'pairs_real_T'))], 5),
                     fmed([v / 1000 for v in col('quantization', name, 'ip_error_top10')], 5),
                     miqr(col('quantization', name, 'top10_in_100'), 3, NQ * 10)])
    table(['Codebook', 'Uniform queries, dot product at least 0.2', 'GloVe queries, dot product at least 0.2',
           'GloVe queries, true ten nearest', 'True ten among the 100 best quantized scores'], rows)
    wins = sum(a < k for a, k in zip(col('quantization', 'anisotropic', 'ip_error_uniform_T'),
                                     col('quantization', 'kmeans', 'ip_error_uniform_T')))
    wins_real = sum(a < k for a, k in zip(col('quantization', 'anisotropic', 'ip_error_top10'),
                                          col('quantization', 'kmeans', 'ip_error_top10')))
    wins_rec = sum(a > k for a, k in zip(col('quantization', 'anisotropic', 'top10_in_100'),
                                         col('quantization', 'kmeans', 'top10_in_100')))
    print(f'anisotropic better than k-means: uniform queries in {wins} of 30 seeds; true ten nearest in {wins_real} of 30; '
          f'recall in {wins_rec} of 30')
    shown(f'in {wins} of the 30', f'in {wins_real} of the 30', f'in {wins_rec} of the 30')
    lf, ll = col('quantization', 'aniso_loss_first'), col('quantization', 'aniso_loss_last')
    trained = [(fr.ETA * a + b) / 5000 for a, b in zip(col('quantization', 'kmeans', 'parallel'),
                                                       col('quantization', 'kmeans', 'orthogonal'))]
    print(f'anisotropic loss, per vector: {fmed(trained, 4)} for the k-means codebook as trained, '
          f'{fmed([v / 5000 for v in lf], 4)} once its vectors are reassigned under the anisotropic loss, '
          f'{fmed([v / 5000 for v in ll], 4)} after the anisotropic iterations')
    shown(fmed(trained, 4), fmed([v / 5000 for v in lf], 4), fmed([v / 5000 for v in ll], 4))
    # Problem 4: the selectivity at which the scan and during-a cost the same, from the model cost = c / s
    ca = quartiles([Fr(v, NQ) for v in col('filters', 'random|0.1', 'during-a', 'dist_comps')])[1]
    c_exact = ca / 10                                  # the median cost at s = 0.1 times 0.1, exactly
    assert ca == Fr(119851, 100) and c_exact == Fr(119851, 1000)
    c = float(c_exact)
    s5, s399 = math.sqrt(c / 5000), math.sqrt(c / 399000)
    print(f'Problem 4: during-a at s = 0.1 costs {half_up(ca, 2)} (median; {half_up(ca, 0)} in the table); c = '
          f'{half_up(c_exact, 3)}; s* = sqrt(c / N): {s5:.3f} for N = 5,000 ({5000 * s5:.0f} passing), {s399:.4f} for '
          f'N = 399,000 ({399000 * s399:,.0f} passing)')
    assert abs(5000 * s5 - 774.1) < 0.05 and abs(399000 * s399 - 6915.2) < 0.05      # not near a half
    shown(f'c = {half_up(c_exact, 3)}$', half_up(ca, 2), f'{s5:.3f}', f'{s399:.4f}', f'{5000 * s5:.0f}', f'{399000 * s399:,.0f}',
          half_up(c_exact * 100, 0))
    for sv in (0.5, 0.2, 0.05, 0.02, 0.01):
        print(f'   s = {sv}: model c/s = {half_up(c_exact / Fr(str(sv)), 0)}; measured',
              med(col('filters', f'random|{sv}', 'during-a', 'dist_comps'), 0, NQ))
    # deletes as a filter: half the vectors deleted
    print('lazy deletion of half the vectors = during-a, random, s = 0.5: recall',
          miqr(col('filters', 'random|0.5', 'during-a', 'hits'), 3, NQ * 10), 'cost',
          med(col('filters', 'random|0.5', 'during-a', 'dist_comps'), 0, NQ))
    (HERE / 'data' / 'filters-summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n',
                                                        encoding='utf-8', newline='\n')
    if '--no-rebuild' not in sys.argv:
        assert fr.close(json.loads(json.dumps(fr.measure(0))), RUNS['0'])
        print('seed 0: recomputed, reproduces the stored record')

# ==== 5. The opening example ========================================================================
print('\n== 5. The filtered query "epidemic" (seed 0) ==')
ds = fr.data()
index = fr.get_index(0)
filters, anchor = fr.make_filters(0)
qi = 9
assert ds.query_words[qi] == 'epidemic'
q = ds.queries[qi]
passes = filters[('random', 0.01)]
rows = np.flatnonzero(passes)
ids, dist = vecdata.exact_search(ds.base[rows], ds.queries[qi:qi + 1], 10)
truth = rows[ids[0]]
print('passing:', int(passes.sum()), '; true ten among them:', [ds.base_words[i] for i in truth],
      [round(float(d) ** 2, 3) for d in dist[0]])
found = index.search(ds.queries[qi:qi + 1], 100, ef=100)[0]
kept = [i for i in found.tolist() if passes[i]]
cost_post = int(index.dist_comps[0])
print(f'post-filter, list 100: {cost_post} distance computations; passing among the 100: {[ds.base_words[i] for i in kept]}')
RES = {}
for label, mode in (('during-a', False), ('during-b', True), ('during-c', 'expand')):
    d0 = index.n_dist
    got = fr.filtered_layer0(index, q, fr.descend(index, q), fr.EF_DURING, passes, mode)[:10]
    print(f'{label}: {index.n_dist - d0} distance computations; {len(got)} results, '
          f'{len(set(got) & set(truth.tolist()))} of the true ten: {[ds.base_words[i] for i in got]}')
    RES[label] = (index.n_dist - d0, len(got), len(set(got) & set(truth.tolist())))
    if label == 'during-a':
        assert set(got) == set(truth.tolist())
        shown(f'{index.n_dist - d0:,} distance computations')
shown(', '.join(ds.base_words[i] for i in truth[:3]), f'{cost_post} distance computations')
EXAMPLE = {'kept_post': len(kept)}

# ==== 6. Checks added in the 2026-12-22 revision (values printed above, now asserted on the page) =====
print('\n== 6. Further page checks ==')
n_before = len(CHECKED)
d_problem = float(dist[0][0]) ** 2                     # squared distance of the nearest passing word
assert half_up(Fr(d_problem), 3) == '0.919'
shown(f'squared distance {half_up(Fr(d_problem), 3)}')
assert RES['during-c'] == (73, 10, 7) and RES['during-b'][1] == 0 and EXAMPLE['kept_post'] == 1
shown(f"for {RES['during-c'][0]} distance", 'seven of them correct', 'During (b) returns nothing', 'returns one word')
if FULL:
    short = quartiles([Fr(v) for v in col('filters', 'random|0.05', 'post-100', 'short')])[1]
    assert short == 97
    shown(f'{short} of the 100 queries')
assert f'{aspect:.1f}' == '8.2'
shown(f'{aspect:.1f} times the smallest')
assert (LONG12[1.5], LONG12[2]) == (4, 3) and (LONG300[1], LONG300[1.2], LONG300[2]) == (10, 6, 3)
shown(f'in at most {LONG12[1.5]} and {LONG12[2]} steps',
      f'The longest walk takes {LONG300[1]} steps with $\\alpha = 1$, {LONG300[1.2]} with $\\alpha = 1.2$ and '
      f'{LONG300[2]} with $\\alpha = 2$')
b12, b2 = math.log(aspect, 1.2) + 1, math.log(aspect, 2) + 1
shown(f'bounds of {b12:.1f} and {b2:.1f}')
shown(f'is {MC[3]:.3f}', f'simulation {MC[100]:.3f}')
assert (f'{MC[3]:.3f}', f'{MC[100]:.3f}') == ('1.407', '6.030')
shown(f'{10 ** 9 * 128 // 10 ** 9} GB')
# Worked problem 4: two codewords under the anisotropic loss (exact fractions)
r1, p1, r2, p2, ETA4 = Fr('0.30'), Fr('0.12'), Fr('0.34'), Fr('0.03'), Fr('4.125')
o1, o2 = r1 - p1, r2 - p2
l1, l2 = ETA4 * p1 + o1, ETA4 * p2 + o2
assert (o1, o2, l1, l2) == (Fr('0.18'), Fr('0.31'), Fr('0.675'), Fr('0.43375')) and r1 < r2 and l2 < l1
print(f'Problem 4: orthogonal parts {half_up(o1, 2)} and {half_up(o2, 2)}; anisotropic loss {half_up(l1, 3)} and '
      f'{half_up(l2, 3)} (exactly {float(l2)}); reconstruction error chooses the first, the anisotropic loss the second')
shown(f'0.30 - 0.12 = {half_up(o1, 2)}', f'0.34 - 0.03 = {half_up(o2, 2)}', f'= {half_up(l1, 3)}$', f'= {half_up(l2, 3)}$',
      f'from {float(l2)}')
print(f'checked values: {n_before} before this section, {len(CHECKED)} after')

if missing:
    print('\nNOT ON THE PAGE:')
    for s in missing:
        print('   ', s)
    raise SystemExit(1)
print('\nall checks passed' + ('' if page is not None else ' (no article yet: page checks skipped)'))
