"""Experiments and page checks for the library article locality-sensitive-hashing.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): NumPy, plus
the dense-retrieval experiments' encoder cache for the two small sets (tools/experiments/dense/encode.py).
Data: the shared GloVe set through vecdata.py (399,000 unit vectors, 100 dimensions, 1,000 queries, exact truth).

Parts (each prints its results; all are saved to data/locality-sensitive-hashing.json):

  example   The running query "neighborhood": its ten nearest words, their angles, the collision
            probability 1 - theta/pi of each, and what 64 hash bits (seed 0) show.
  bits      Bit agreement against 1 - theta/pi on 200,000 pairs (each query with its 100 nearest and
            100 random base vectors), 30 seeds x 256 hyperplanes = 7,680 bits per pair; and the
            banding curve 1 - (1 - p^r)^b against the observed share of pairs that become
            candidates, for (r, b) = (8, 8), (8, 32), (16, 16).
  grid      The index: b tables of r bits, r in RS, b in BS, 30 seeds (0..29). For each: recall@1,
            @10, @100 and the mean number of distinct candidates per query, with the values the
            theory predicts from the angles alone. Recall is computed from bucket membership (a true
            neighbor is returned exactly when it is a candidate, because candidates are re-ranked
            exactly); this is asserted against lsh.py's search for one configuration.
  small     The same grid on the site's passage vectors and on Cranfield (exact search wins).
  timing    Wall-clock time per query on this machine: exact scan and two LSH configurations.
  theorem   The construction in the proof of the query-time theorem (Har-Peled, Indyk and Motwani
            2012, Theorem 3.4) run on the 100,000 most frequent words: r = ceil(log_{1/p2} N),
            b = ceil(N^rho / p1), stop after 3b points; 30 seeds.
  pstable   The collision probability of the Euclidean family of Datar et al. (2004), closed form
            against numerical integration and against simulation (30 seeds).
  worked    The numbers of the Worked problems section.

Run:  .venv python tools/experiments/vectors/locality-sensitive-hashing.py            (everything)
      ... locality-sensitive-hashing.py --reuse    (skip grid/theorem: read them from the JSON; the
                                                    page checks still run on the stored values)
Runtime of a full run is printed at the end.
"""
import vecdata  # noqa: I001  (first: caps BLAS threads before NumPy loads)

import json
import math
import sys
import time
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

import lsh
import vsx
from vsx import med_iqr

T0 = time.time()
SLUG = 'locality-sensitive-hashing'
HERE = Path(__file__).resolve().parent
OUT = HERE / 'data' / f'{SLUG}.json'
REUSE = '--reuse' in sys.argv
SEEDS = list(vsx.SEEDS)
RS = (8, 12, 16, 20)
BS = (1, 2, 4, 8, 16, 32, 64)
PI = math.pi
ck = vsx.Checker(SLUG)
chk = ck.chk
R = json.loads(OUT.read_text(encoding='utf-8')) if (REUSE and OUT.exists()) else {}


def save():
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(R, separators=(',', ':')), encoding='utf-8', newline='\n')


def f_band(p, r, b):
    """Probability of sharing all r bits in at least one of b tables, when one bit agrees w.p. p."""
    return 1.0 - (1.0 - p ** r) ** b


def angle(dist):
    """Angle (radians) between unit vectors at Euclidean distance dist: cos = 1 - dist^2 / 2."""
    return np.arccos(np.clip(1.0 - np.asarray(dist, dtype=np.float64) ** 2 / 2.0, -1.0, 1.0))


ds = vecdata.dataset()
N, M = ds.base.shape
NQ = len(ds.queries)
th_gt = angle(ds.gt_dist)                                    # (1000, 100) radians
deg = np.degrees
print(f'{ds.name}: N = {N:,}, m = {M}, {NQ} queries')

# ---- angles between every query and every base vector, as a fine histogram ------------------------
NB = 36000                                                   # bins of 0.005 degrees over [0, 180]
hist = np.zeros(NB, dtype=np.int64)
edges = np.linspace(0.0, PI, NB + 1)
for s in range(0, NQ, 100):
    c = ds.queries[s:s + 100].astype(np.float64) @ ds.base[: N].T.astype(np.float64)
    hist += np.histogram(np.arccos(np.clip(c, -1.0, 1.0)), bins=edges)[0]
assert hist.sum() == NQ * N
mid = (edges[:-1] + edges[1:]) / 2
cum = np.cumsum(hist) / hist.sum()


def pair_quantile(q):
    return float(deg(mid[np.searchsorted(cum, q)]))


print('angle between a query and a base vector (all 399 million pairs), degrees: '
      + ', '.join(f'{int(q * 100)}%: {pair_quantile(q):.1f}' for q in (0.01, 0.25, 0.5, 0.75, 0.99)))
print(f'  share of pairs within 60 degrees: {hist[:12000].sum() / hist.sum():.6f}; '
      f'within 75 degrees: {hist[:15000].sum() / hist.sum():.4f}')
print('angle to the true neighbors, degrees (median over queries): '
      f'1st {np.median(deg(th_gt[:, 0])):.1f}, 10th {np.median(deg(th_gt[:, 9])):.1f}, '
      f'100th {np.median(deg(th_gt[:, 99])):.1f}')


def predicted(r, b, k=10):
    """(expected recall@k, expected candidates per query) from the angles alone."""
    rec = float(np.mean(f_band(1.0 - th_gt[:, :k] / PI, r, b)))
    cand = float(np.sum(hist * f_band(1.0 - mid / PI, r, b)) / NQ)
    return rec, cand


# ---- example: the running query ---------------------------------------------------------------------
QW = 'neighborhood'
qi = ds.query_words.index(QW)
ex_ids = ds.gt_ids[qi, :10]
ex_words = [ds.base_words[i] for i in ex_ids]
ex_deg = deg(th_gt[qi, :10])
ex_p = 1.0 - th_gt[qi, :10] / PI
print(f'\nexample query "{QW}" (query {qi}):')
for w, a, p in zip(ex_words, ex_deg, ex_p):
    print(f'  {w:15s} angle {a:5.1f} deg  1 - theta/pi = {p:.3f}  p^16 = {p ** 16:.4f}  '
          f'f(16, 32) = {f_band(p, 16, 32):.3f}')
planes0 = lsh.draw_planes(M, 16, 4, 0)                       # 64 hyperplanes, 4 tables of 16 bits
bq = lsh.hash_bits(ds.queries[qi:qi + 1], planes0.reshape(64, M))[0]
far_word = 'cheese'
far_id = ds.base_words.index(far_word)
far_deg = float(deg(np.arccos(np.clip(float(ds.queries[qi].astype(np.float64)
                                             @ ds.base[far_id].astype(np.float64)), -1, 1))))
ex64 = {}
for w, i in list(zip(ex_words[:3], ex_ids[:3])) + [(far_word, far_id)]:
    bx = lsh.hash_bits(ds.base[i:i + 1], planes0.reshape(64, M))[0]
    agree = int((bx == bq).sum())
    per_table = [int((bx[t * 16:(t + 1) * 16] == bq[t * 16:(t + 1) * 16]).sum()) for t in range(4)]
    ex64[w] = (agree, per_table)
    print(f'  64 bits, seed 0: "{w}" agrees with the query in {agree} bits; per table of 16: {per_table}')
print(f'  "{far_word}": angle {far_deg:.1f} deg, 1 - theta/pi = {1 - far_deg / 180:.3f}')
code = ''.join('1' if v else '0' for v in bq[:16])
code_nn = ''.join('1' if v else '0' for v in
                  lsh.hash_bits(ds.base[ex_ids[0]:ex_ids[0] + 1], planes0[0])[0])
print(f'  first table, 16 bits: query {code}, "{ex_words[0]}" {code_nn}')

# ---- bits: agreement and banding on 200,000 pairs ---------------------------------------------------
if 'bits' not in R:
    rng = np.random.default_rng(12345)
    pq = np.repeat(np.arange(NQ), 200)
    px = np.concatenate([ds.gt_ids, rng.integers(0, N, size=(NQ, 100))], axis=1).reshape(-1)
    cosp = np.einsum('ij,ij->i', ds.queries[pq].astype(np.float64), ds.base[px].astype(np.float64))
    thp = np.arccos(np.clip(cosp, -1.0, 1.0))
    pp = 1.0 - thp / PI
    BANDS = ((8, 8), (8, 32), (16, 16))
    agree = np.zeros(len(pq), dtype=np.int64)
    cand = {rb: np.zeros(len(pq), dtype=np.int64) for rb in BANDS}
    bins10 = np.arange(0, 131, 10)
    which = np.digitize(deg(thp), bins10) - 1
    z_seed, dev_seed = [], []        # per seed: mean standardized deviation; deviation in each 10-degree bin
    for seed in SEEDS:
        a_seed = np.zeros(len(pq), dtype=np.int64)
        planes = lsh.draw_planes(M, 8, 32, seed).reshape(256, M)
        bx = lsh.hash_bits(ds.base, planes)
        bqs = lsh.hash_bits(ds.queries, planes)
        for s in range(0, len(pq), 20000):
            eq = bx[px[s:s + 20000]] == bqs[pq[s:s + 20000]]
            a_seed[s:s + 20000] = eq.sum(axis=1)
            for (r, b) in BANDS:
                cand[(r, b)][s:s + 20000] += eq[:, :r * b].reshape(-1, b, r).all(axis=2).any(axis=1)
        del bx
        agree += a_seed
        z_seed.append(float(((a_seed - 256 * pp) / np.sqrt(256 * pp * (1 - pp))).mean()))
        dev_seed.append([float(a_seed[which == j].sum() / (256 * max(1, (which == j).sum())) - pp[which == j].mean())
                         if (which == j).sum() >= 50 else 0.0 for j in range(len(bins10) - 1)])
    nbits = 256 * len(SEEDS)
    z = (agree - nbits * pp) / np.sqrt(nbits * pp * (1 - pp))
    rows = []
    dev_seed = np.array(dev_seed)
    for j in range(len(bins10) - 1):
        sel = which == j
        if sel.sum() >= 50:
            # standard error of the bin's deviation from the spread of its 30 per-seed deviations
            se = float(dev_seed[:, j].std(ddof=1) / math.sqrt(len(SEEDS)))
            rows.append((int(bins10[j]), int(sel.sum()), float(agree[sel].sum() / (nbits * sel.sum())),
                         float(pp[sel].mean()), int(len(np.unique(pq[sel]))), se))
    bins5 = np.arange(15, 126, 5)
    which5 = np.digitize(deg(thp), bins5) - 1
    curves = {}
    for (r, b) in BANDS:
        pts = []
        for j in range(len(bins5) - 1):
            sel = which5 == j
            if sel.sum() >= 50:
                pts.append((float(deg(thp[sel]).mean()), int(sel.sum()),
                            float(cand[(r, b)][sel].sum() / (len(SEEDS) * sel.sum())),
                            float(f_band(pp[sel], r, b).mean())))
        curves[f'{r},{b}'] = pts
    R['bits'] = {'pairs': len(pq), 'nbits': nbits, 'z_mean': float(z.mean()), 'z_sd': float(z.std()),
                 'max_abs_dev_pair': float(np.abs(agree / nbits - pp).max()),
                 'z_seed_sd': float(np.std(z_seed, ddof=1)), 'agree_bins': rows, 'curves': curves}
    save()
B = R['bits']
print(f'\nbit agreement on {B["pairs"]:,} pairs, {B["nbits"]:,} bits each:')
print(f'  standardized deviation from 1 - theta/pi: mean {B["z_mean"]:+.4f}, sd {B["z_sd"]:.4f}; '
      f'largest |observed - predicted| for a pair {B["max_abs_dev_pair"]:.4f}')
# The overall mean z is (1/sqrt(30)) times the sum of the 30 per-seed means, so its standard error is the
# standard deviation of the per-seed means.
Z_SE = B['z_mean'] / B['z_seed_sd']
print(f'  per-seed means of the standardized deviation: sd {B["z_seed_sd"]:.4f}; the overall mean is '
      f'{Z_SE:.2f} standard errors from 0')
BIN_SE = {}
for lo, cnt, obs, pred, nqs, se in B['agree_bins']:
    BIN_SE[lo] = (obs - pred) / se
    print(f'  angle {lo:3d}-{lo + 10:3d} deg: {cnt:6d} pairs from {nqs:4d} queries, observed {obs:.4f}, '
          f'1 - theta/pi {pred:.4f}, difference {obs - pred:+.5f} = {BIN_SE[lo]:+.2f} standard errors')
assert abs(Z_SE) < 3 and max(abs(v_) for v_ in BIN_SE.values()) < 3.5
worst = {}
for key, pts in B['curves'].items():
    worst[key] = max(abs(o - p) for _, _, o, p in pts)
    print(f'  banding (r, b) = ({key}): largest |observed - predicted| over 5-degree bins {worst[key]:.4f}')
assert abs(B['z_mean']) < 0.15 and abs(B['z_sd'] - 1) < 0.02     # pairs share hyperplanes: see the page
assert max(worst.values()) < 0.01


# ---- grid --------------------------------------------------------------------------------------------
def run_grid(base, queries, gt, rs, bs, seeds, track=None):
    """Counts for every (r, b, seed): candidates summed over queries, true neighbors found at ranks
    1, 1..10 and 1..100. track=(query, r, b): also, per seed, which of that query's ten nearest were
    candidates."""
    n, m = base.shape
    nq = len(queries)
    bmax = max(bs)
    out = {}
    tracked = []
    for r in rs:
        sort_type = np.uint16 if r <= 16 else np.int32      # NumPy sorts 16-bit keys by radix
        for seed in seeds:
            planes = lsh.draw_planes(m, r, bmax, seed)
            seen = np.zeros((nq, n), dtype=bool)
            found = np.zeros(gt.shape, dtype=bool)
            ncand = np.zeros(nq, dtype=np.int64)
            for t in range(bmax):
                if t % 8 == 0:
                    kb = lsh.block_keys(base, planes[t:t + 8])
                    qb = lsh.block_keys(queries, planes[t:t + 8])
                keys = np.ascontiguousarray(kb[:, t % 8]).astype(sort_type)
                qk = qb[:, t % 8].astype(sort_type)
                found |= keys[gt] == qk[:, None]
                o = np.argsort(keys, kind='stable')
                ks = keys[o]
                lo = np.searchsorted(ks, qk, 'left')
                hi = np.searchsorted(ks, qk, 'right')
                for i in range(nq):
                    ids = o[lo[i]:hi[i]]
                    row = seen[i]
                    ncand[i] += len(ids) - int(row[ids].sum())
                    row[ids] = True
                if t + 1 in bs:
                    out.setdefault(f'{r},{t + 1}', []).append(
                        (int(ncand.sum()), int(found[:, 0].sum()), int(found[:, :10].sum()),
                         int(found.sum())))
                    if track is not None and (r, t + 1) == track[1:]:
                        tracked.append([int(v) for v in found[track[0], :10]])
            del seen
    return (out, tracked) if track is not None else out


def summarize(counts, nq, kmax=100):
    """Exact medians and quartiles over seeds of mean candidates and recall@1, @10, @kmax."""
    s = {}
    for key, rows in counts.items():
        s[key] = {'cand': med_iqr([Fr(c, nq) for c, _, _, _ in rows]),
                  'r1': med_iqr([Fr(a, nq) for _, a, _, _ in rows]),
                  'r10': med_iqr([Fr(a, 10 * nq) for _, _, a, _ in rows]),
                  'r100': med_iqr([Fr(a, kmax * nq) for _, _, _, a in rows])}
    return s


if 'grid' not in R:
    t = time.time()
    counts, tracked = run_grid(ds.base, ds.queries, ds.gt_ids, RS, BS, SEEDS, track=(qi, 16, 32))
    R['grid'] = counts
    R['tracked'] = tracked
    R['grid_seconds'] = time.time() - t
    save()
    print(f'\ngrid computed in {R["grid_seconds"]:.0f} s')
G = summarize(R['grid'], NQ)

# the membership shortcut agrees with the index's own search (one configuration, seed 0)
ix = lsh.build(ds.base, r=16, b=8, seed=0)
ids = ix.search(ds.queries, 10)
assert Fr(int(round(vecdata.recall_at_k(ids, ds.gt_ids, 10) * 10 * NQ)), 10 * NQ) == \
    Fr(R['grid']['16,8'][0][2], 10 * NQ)
assert int(ix.candidates.sum()) == R['grid']['16,8'][0][0]
mem_16_8 = ix.nbytes()
del ix

print('\nindex on GloVe: median over 30 seeds (interquartile range); predicted = from the angles alone')
print('   r    b   recall@10 (IQR)            predicted   candidates (IQR)                predicted   '
      'recall@1  recall@100')
PRED, MEAN = {}, {}
for r in RS:
    for b in BS:
        g = G[f'{r},{b}']
        PRED[(r, b)] = predicted(r, b)
        print(f'  {r:2d}  {b:3d}   {float(g["r10"][0]):.4f} ({float(g["r10"][1]):.4f}-{float(g["r10"][2]):.4f})   '
              f'{PRED[(r, b)][0]:.4f}     {float(g["cand"][0]):10.1f} ({float(g["cand"][1]):.1f}-'
              f'{float(g["cand"][2]):.1f})   {PRED[(r, b)][1]:10.1f}   {float(g["r1"][0]):.4f}    '
              f'{float(g["r100"][0]):.4f}')
        # theory against experiment. The proposition is about expectations, so the MEAN over the 30
        # seeds is compared (with one table the count of candidates is skewed and its median is low)
        rows_ = R['grid'][f'{r},{b}']
        MEAN[(r, b)] = (math.fsum(a for _, _, a, _ in rows_) / (len(rows_) * 10 * NQ),
                        math.fsum(c for c, _, _, _ in rows_) / (len(rows_) * NQ))
DEV_REC = max(abs(MEAN[key][0] - PRED[key][0]) for key in PRED)
DEV_CAND = max(abs(MEAN[key][1] / PRED[key][1] - 1) for key in PRED)
DEV_CAND8 = max(abs(MEAN[key][1] / PRED[key][1] - 1) for key in PRED if key[1] >= 8)
print(f'mean over seeds against prediction, all {len(PRED)} settings: largest |recall - predicted| '
      f'{DEV_REC:.4f}; largest relative difference in candidates {DEV_CAND:.4f} (settings with b >= 8: '
      f'{DEV_CAND8:.4f})')
assert DEV_REC < 0.01 and DEV_CAND < 0.15 and DEV_CAND8 < 0.05

print('\ncheapest grid configuration reaching a median recall@10:')
BEST = {}
for target in (Fr(1, 2), Fr(3, 4), Fr(9, 10), Fr(19, 20)):
    ok = [(G[f'{r},{b}']['cand'][0], r, b) for r in RS for b in BS if G[f'{r},{b}']['r10'][0] >= target]
    if ok:
        c, r, b = min(ok)
        BEST[target] = (r, b)
        print(f'  recall >= {float(target):.2f}: r = {r}, b = {b}: recall {float(G[f"{r},{b}"]["r10"][0]):.4f}, '
              f'{float(c):.1f} candidates = {float(c) / N:.4f} of N, plus {r * b} hyperplane dot products; '
              f'tables {b * (N * 4 + 0) / 1e6:.1f} MB of ids')
    else:
        print(f'  recall >= {float(target):.2f}: not reached on the grid')

tr = np.array(R['tracked'])                                   # (30 seeds, 10 neighbors) for (16, 32)
print(f'\nquery "{QW}", r = 16, b = 32: seeds (of 30) in which each of its ten nearest is a candidate:')
print('  ' + ', '.join(f'{w} {int(c)}' for w, c in zip(ex_words, tr.sum(axis=0))))
print(f'  expected by the formula: ' + ', '.join(f'{30 * f_band(p, 16, 32):.1f}' for p in ex_p))
print(f'  recall@10 of this query: mean over seeds {tr.sum() / 300:.3f}; formula {f_band(ex_p, 16, 32).mean():.3f}')

# ---- small sets --------------------------------------------------------------------------------------
small = vsx.small_sets()
print(f'\nsmall sets, encoder {small["model"]}')
SM = {}
for name in ('site', 'cranfield'):
    base_s, q_s = small[name]
    key = f'small_{name}'
    gt_s, gd_s = vecdata.exact_search(base_s, q_s, 100)
    if key not in R:
        R[key] = run_grid(base_s, q_s, gt_s, (8, 12, 16), (1, 2, 4, 8, 16, 32, 64), SEEDS)
        save()
    SM[name] = (base_s, q_s, gt_s, summarize(R[key], len(q_s)))
    a = deg(angle(gd_s))
    print(f'  {name}: N = {len(base_s):,}, m = {base_s.shape[1]}, {len(q_s)} queries; angle to the 1st '
          f'neighbor (median) {np.median(a[:, 0]):.1f} deg, 10th {np.median(a[:, 9]):.1f} deg')
    for r in (8, 12, 16):
        for b in (1, 2, 4, 8, 16, 32, 64):
            g = SM[name][3][f'{r},{b}']
            print(f'    r = {r:2d}, b = {b:2d}: recall@10 {float(g["r10"][0]):.4f} '
                  f'({float(g["r10"][1]):.4f}-{float(g["r10"][2]):.4f}), candidates {float(g["cand"][0]):8.1f}, '
                  f'hash dot products {r * b}, total {float(g["cand"][0]) + r * b:8.1f} of N = {len(base_s)}')

# ---- timing (this machine; not asserted exactly) -----------------------------------------------------
def time_scan(base, queries, k=10, reps=3):
    best = float('inf')
    for _ in range(reps):
        t = time.perf_counter()
        for q in queries:
            s = base @ q
            top = np.argpartition(-s, k)[:k]
            top[np.argsort(-s[top])]
        best = min(best, (time.perf_counter() - t) / len(queries))
    return best * 1000


# Timings are measured in a full run and STORED; --reuse reads them back, so that the page states exactly
# what the committed JSON holds (they are not reproducible, and the page says how far other runs differed).
if 'timing' not in R:
    TIM = {}
    TIM['scan_glove'] = time_scan(ds.base, ds.queries[:200])
    TIM['scan_site'] = time_scan(SM['site'][0], SM['site'][1])
    TIM['scan_cranfield'] = time_scan(SM['cranfield'][0], SM['cranfield'][1][:60])
    for (r, b) in ((16, 32), (12, 64)):
        ix = lsh.build(ds.base, r=r, b=b, seed=0)
        t = time.perf_counter()
        ix.search(ds.queries[:200], 10)
        TIM[f'lsh_{r}_{b}'] = (time.perf_counter() - t) / 200 * 1000
        TIM[f'lsh_{r}_{b}_mb'] = ix.nbytes() / 1e6
        del ix
    R['timing'] = TIM
    save()
TIM = R['timing']
print('\ntiming on this machine, milliseconds per query (one query at a time, float32, 4 threads):')
for k_, v in TIM.items():
    print(f'  {k_}: {v:.3f}')

# ---- theorem: the construction of the proof on 100,000 vectors --------------------------------------
TH1, TH2 = 45.0, 80.0
ds1 = vecdata.dataset(n_base=100000)
N1 = ds1.n
p1, p2 = 1 - TH1 / 180, 1 - TH2 / 180
r_th = math.ceil(math.log(N1) / math.log(1 / p2))
rho = math.log(1 / p1) / math.log(1 / p2)
b_th = math.ceil(N1 ** rho / p1)
cap = 3 * b_th
th1 = angle(ds1.gt_dist[:, 0])
prom = np.flatnonzero(deg(th1) <= TH1)
print(f'\ntheorem construction on N = {N1:,}: theta1 = {TH1:.0f}, theta2 = {TH2:.0f} degrees; p1 = {p1:.4f}, '
      f'p2 = {p2:.4f}; rho = {rho:.4f}; r = {r_th}, b = {b_th}; stop after {cap} points; '
      f'{len(prom)} queries have a base vector within theta1')
print(f'  N p2^r = {N1 * p2 ** r_th:.3f} (expected far collisions per table, at most 1); '
      f'p1^r = {p1 ** r_th:.6f}; 1 - (1 - p1^r)^b = {1 - (1 - p1 ** r_th) ** b_th:.4f}; '
      f'hash evaluations r b = {r_th * b_th:,}')
if 'theorem' not in R:
    t = time.time()
    Cq = ds1.queries[prom].astype(np.float64) @ ds1.base.T.astype(np.float64)
    near1 = Cq >= math.cos(math.radians(TH1))
    near2 = Cq >= math.cos(math.radians(TH2))
    rows, ans1 = [], []
    for seed in SEEDS:
        planes = lsh.draw_planes(M, r_th, b_th, seed)
        npq = len(prom)
        enc = np.zeros(npq, dtype=np.int64)
        farc = np.zeros(npq, dtype=np.int64)
        e1 = np.zeros(npq, dtype=bool)
        succ = np.zeros(npq, dtype=bool)
        dist_done = np.zeros(npq, dtype=np.int64)       # points examined until the first answer
        first1 = np.zeros(npq, dtype=bool)              # the answer returned is within theta1
        for tbl in range(b_th):
            if tbl % 8 == 0:
                kb = lsh.block_keys(ds1.base, planes[tbl:tbl + 8])
                qb = lsh.block_keys(ds1.queries[prom], planes[tbl:tbl + 8])
            keys = np.ascontiguousarray(kb[:, tbl % 8])
            qk = qb[:, tbl % 8]
            o = np.argsort(keys, kind='stable')
            ks = keys[o]
            lo = np.searchsorted(ks, qk, 'left')
            hi = np.searchsorted(ks, qk, 'right')
            for i in range(npq):
                if hi[i] == lo[i]:
                    continue
                idx = o[lo[i]:hi[i]]
                n2 = near2[i, idx]
                farc[i] += len(idx) - int(n2.sum())
                if not e1[i] and near1[i, idx].any():
                    e1[i] = True
                if enc[i] < cap:
                    take = min(len(idx), cap - enc[i])
                    if not succ[i]:
                        hit = np.flatnonzero(n2[:take])
                        if len(hit):
                            succ[i] = True
                            first1[i] = bool(near1[i, idx[hit[0]]])
                            dist_done[i] = enc[i] + int(hit[0]) + 1
                    enc[i] += take
        dist_done[~succ] = enc[~succ]
        rows.append((int(succ.sum()), int(e1.sum()), int((farc < cap).sum()), int(farc.sum()),
                     int(enc.sum()), int(dist_done.sum())))
        ans1.append(int(first1.sum()))
    R['theorem'] = {'rows': rows, 'npq': int(len(prom)), 'ans1': ans1,
                    'within2': int(near2.sum()), 'within1': int(near1.sum()), 'seconds': time.time() - t}
    save()
    print(f'  computed in {R["theorem"]["seconds"]:.0f} s')
TH = R['theorem']
npq = TH['npq']
assert npq == len(prom)
th_succ = med_iqr([Fr(a, npq) for a, *_ in TH['rows']])
th_e1 = med_iqr([Fr(a, npq) for _, a, *_ in TH['rows']])
th_e2 = med_iqr([Fr(a, npq) for _, _, a, *_ in TH['rows']])
th_far = med_iqr([Fr(a, npq * b_th) for _, _, _, a, _, _ in TH['rows']])
th_enc = med_iqr([Fr(a, npq) for _, _, _, _, a, _ in TH['rows']])
th_first = med_iqr([Fr(a, npq) for *_, a in TH['rows']])
th_ans1 = med_iqr([Fr(a, npq) for a in TH['ans1']])
TH_SHARE2 = TH['within2'] / (npq * N1)          # mean share of the base within theta2 of a promise query
TH_CNT1 = TH['within1'] / npq                   # mean number of base vectors within theta1
print(f'  answers that are within theta1: {float(th_ans1[0]):.4f}; base vectors within theta2 of a promise query: '
      f'{TH_SHARE2:.4f} of the base on average; within theta1: {TH_CNT1:.1f} vectors on average')
bound = 1 - 1 / 3 - 1 / math.e
print(f'  success (a vector within theta2 among the first {cap} points): median {float(th_succ[0]):.4f} '
      f'(IQR {float(th_succ[1]):.4f}-{float(th_succ[2]):.4f}); the theorem guarantees at least {bound:.4f}')
print(f'  E1 (a vector within theta1 shares a bucket): {float(th_e1[0]):.4f}; bound 1 - 1/e = {1 - 1 / math.e:.4f}')
print(f'  E2 (fewer than {cap} far collisions): {float(th_e2[0]):.4f}; bound 2/3')
print(f'  far collisions per table per query: {float(th_far[0]):.4f} (at most 1 expected)')
print(f'  points taken from the buckets before the cap: {float(th_enc[0]):.1f}; examined up to the first '
      f'answer: {float(th_first[0]):.1f}')
assert th_succ[1] > bound and th_e1[1] > 1 - 1 / math.e and th_e2[1] > Fr(2, 3) and th_far[2] <= 1

# ---- pstable ----------------------------------------------------------------------------------------
from statistics import NormalDist  # noqa: E402

PHI = NormalDist().cdf


def p_stable(c, w):
    """Collision probability of h(x) = floor((a.x + u) / w) for two points at Euclidean distance c."""
    return 1 - 2 * PHI(-w / c) - (2 * c / (math.sqrt(2 * PI) * w)) * (1 - math.exp(-w * w / (2 * c * c)))


def p_stable_numeric(c, w, steps=200000):
    """The integral int_0^w (2/c) phi(t/c) (1 - t/w) dt by the midpoint rule."""
    h = w / steps
    tt = (np.arange(steps) + 0.5) * h
    dens = (2 / c) * np.exp(-(tt / c) ** 2 / 2) / math.sqrt(2 * PI)
    return float(np.sum(dens * (1 - tt / w)) * h)


W = 2.0
PST = []
print(f'\nEuclidean family of Datar et al., bucket width w = {W:g}:')
for label, x in ((ex_words[0], ds.base[ex_ids[0]]), (ex_words[9], ds.base[ex_ids[9]]),
                 (far_word, ds.base[far_id])):
    c = float(np.linalg.norm(x.astype(np.float64) - ds.queries[qi].astype(np.float64)))
    closed, numeric = p_stable(c, W), p_stable_numeric(c, W)
    assert abs(closed - numeric) < 1e-9
    sims = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        a = rng.standard_normal((200000, M))
        u = rng.random(200000) * W
        hq = np.floor((a @ ds.queries[qi].astype(np.float64) + u) / W)
        hx = np.floor((a @ x.astype(np.float64) + u) / W)
        sims.append(Fr(int((hq == hx).sum()), 200000))
    med = med_iqr(sims)
    PST.append((label, c, closed, med))
    print(f'  "{QW}" and "{label}": distance {c:.4f}; closed form {closed:.4f}; simulated median '
          f'{float(med[0]):.4f} (IQR {float(med[1]):.4f}-{float(med[2]):.4f})')
    assert abs(float(med[0]) - closed) < 0.003
rho_e = math.log(1 / p_stable(1.0, 4.0)) / math.log(1 / p_stable(2.0, 4.0))
print(f'  rho for R = 1, c = 2, w = 4: p1 = {p_stable(1, 4):.4f}, p2 = {p_stable(2, 4):.4f}, rho = {rho_e:.4f} '
      f'(1/c = 0.5)')

save()

# ---- worked problems ---------------------------------------------------------------------------------
# Problems 1 and 2 and the example of the 32 tables start from the angles as the page prints them (one
# decimal), so that a reader can reproduce every later figure from the input shown.
EXR_DEG = [round(float(a_), 1) for a_ in ex_deg]
EXR_P = [1 - a_ / 180 for a_ in EXR_DEG]
EXR_PRED = sum(f_band(p_, 16, 32) for p_ in EXR_P) / 10
W2_DEG = round(float(np.median(deg(th_gt[:, 9]))), 1)
W2_P = 1 - W2_DEG / 180
W2_BRAW = math.log(0.1) / math.log(1 - W2_P ** 16)
W2_B = math.ceil(W2_BRAW)
W2_REC, W2_CAND = predicted(16, W2_B)
print(f'\nworked 2: tenth neighbor at {W2_DEG:.1f} deg, p = {W2_P:.4f}, p^16 = {W2_P ** 16:.5f}, b >= {W2_BRAW:.1f} '
      f'-> {W2_B}; predicted recall@10 {W2_REC:.3f}, candidates {W2_CAND:,.0f} ({W2_CAND / N:.3f} of N)')
W3_P2 = 1 - 75 / 180
W3_L1, W3_L2, W3_LNN = math.log(1 / 0.75), math.log(1 / W3_P2), math.log(N)
W3_RHO = W3_L1 / W3_L2
W3_R = math.ceil(W3_LNN / W3_L2)
W3_NRHO = N ** W3_RHO
W3_B = math.ceil(W3_NRHO / 0.75)
print(f'worked 3: rho = {W3_RHO:.4f}, r = {W3_R}, N^rho = {W3_NRHO:.1f}, b = {W3_B}, 3b = {3 * W3_B}, '
      f'rb = {W3_R * W3_B}')
W4_C = round(PST[0][1], 4)
# problem 5: 1 - cos fails the triangle inequality at 0, 45, 90 degrees; theta/pi holds with equality
assert 1 - math.cos(math.pi / 2) > 2 * (1 - math.cos(math.pi / 4))
assert abs(0.5 - (0.25 + 0.25)) < 1e-15

# ---- page checks -------------------------------------------------------------------------------------
chks, chk_time = ck.chks, ck.chk_time
# Every number the page shows: the value recomputed above, rounded as the page rounds it, must equal the
# string in the second argument, and the page must contain that string.
chk(float(ex_deg[0]), '33.8')
chk(float(ex_deg[2]), '42.9')
chk(float(ex_deg[9]), '47.0')
chk(far_deg, '84.1')
chk(float(ex_deg[0]) / 180, '0.188')
chk(far_deg / 180, '0.467')
chks(ex64['neighborhoods'][0], '51')
chks(ex64['neighbourhood'][0], '50')
chks(ex64['suburb'][0], '50')
chks(ex64['cheese'][0], '37')
assert BEST[Fr(9, 10)] == (8, 32) and BEST[Fr(1, 2)] == (12, 32)
chk(G['8,32']['r10'][0], '0.91')
chk(100 * G['8,32']['cand'][0] / N, '25')
chk(100 * G['12,32']['cand'][0] / N, '3.8')
chk(G['8,64']['r10'][0], '0.985')
chk(100 * G['8,64']['cand'][0] / N, '42')
chk(float(ex_p[0]), '0.812')
chk(float(ex_deg[1]), '37.0')
chk(float(ex_p[1]), '0.794')
chk(float(ex_p[2]), '0.762')
chk(float(ex_deg[3]), '43.5')
chk(float(ex_p[3]), '0.758')
chk(float(ex_deg[4]), '44.3')
chk(float(ex_p[4]), '0.754')
chk(float(ex_deg[5]), '45.3')
chk(float(ex_p[5]), '0.748')
chk(float(ex_deg[6]), '45.4')
chk(float(ex_p[6]), '0.748')
chk(float(ex_deg[7]), '45.9')
chk(float(ex_p[7]), '0.745')
chk(float(ex_deg[8]), '46.1')
chk(float(ex_p[8]), '0.744')
chk(float(ex_p[9]), '0.739')
chk(1 - far_deg / 180, '0.533')
chk(float(ex_p[9]), '0.74')
chk(float(ex_p[0]), '0.81')
chk(64 * float(ex_p[0]), '52.0')
chk(64 * (1 - far_deg / 180), '34.1')
chks(code, '0101001001010110')
chks(code_nn, '0111001011010110')
chks(sum(a_ != b_ for a_, b_ in zip(code, code_nn)), '2')
chk(B['agree_bins'][0][1], '286')
chk(B['agree_bins'][0][2], '0.8997')
chk(B['agree_bins'][0][3], '0.9022')
chk(B['agree_bins'][1][1], '1,633')
chk(B['agree_bins'][1][2], '0.8537')
chk(B['agree_bins'][1][3], '0.8538')
chk(B['agree_bins'][2][1], '7,347')
chk(B['agree_bins'][2][2], '0.8014')
chk(B['agree_bins'][2][3], '0.8017')
chk(B['agree_bins'][3][1], '28,015')
chk(B['agree_bins'][3][2], '0.7456')
chk(B['agree_bins'][3][3], '0.7447')
chk(B['agree_bins'][4][1], '44,506')
chk(B['agree_bins'][4][2], '0.6940')
chk(B['agree_bins'][4][3], '0.6936')
chk(B['agree_bins'][5][1], '30,066')
chk(B['agree_bins'][5][2], '0.6458')
chk(B['agree_bins'][5][3], '0.6454')
chk(B['agree_bins'][6][1], '28,372')
chk(B['agree_bins'][6][2], '0.5812')
chk(B['agree_bins'][6][3], '0.5804')
chk(B['agree_bins'][7][1], '37,857')
chk(B['agree_bins'][7][2], '0.5285')
chk(B['agree_bins'][7][3], '0.5281')
chk(B['agree_bins'][8][1], '18,912')
chk(B['agree_bins'][8][2], '0.4787')
chk(B['agree_bins'][8][3], '0.4786')
chk(B['agree_bins'][9][1], '2,824')
chk(B['agree_bins'][9][2], '0.4270')
chk(B['agree_bins'][9][3], '0.4271')
chk(B['agree_bins'][10][1], '170')
chk(B['agree_bins'][10][2], '0.3729')
chk(B['agree_bins'][10][3], '0.3741')
chk(B['z_sd'], '0.995')
chk(B['z_mean'], '0.08')
chk(B['max_abs_dev_pair'], '0.027')
chk((1 / 8) ** (1 / 8), '0.771')
chk(180 * (1 - (1 / 8) ** (1 / 8)), '41.2')
chk((1 / 32) ** (1 / 8), '0.648')
chk(180 * (1 - (1 / 32) ** (1 / 8)), '63.3')
chk((1 / 64) ** (1 / 12), '0.707')
chk(180 * (1 - (1 / 64) ** (1 / 12)), '52.7')
chk((1 / 16) ** (1 / 16), '0.841')
chk(180 * (1 - (1 / 16) ** (1 / 16)), '28.6')
chk((1 / 32) ** (1 / 16), '0.805')
chk(180 * (1 - (1 / 32) ** (1 / 16)), '35.1')
chk((1 / 64) ** (1 / 20), '0.812')
chk(180 * (1 - (1 / 64) ** (1 / 20)), '33.8')
chk(max(worst.values()), '0.007')
chk(EXR_P[0] ** 16, '0.0359')
chk(f_band(EXR_P[0], 16, 32), '0.689')
chk(f_band(EXR_P[9], 16, 32), '0.224')
chks(int(tr[:, 0].sum()), '23')
chks(int(tr[:, 9].sum()), '6')
chk(30 * f_band(EXR_P[0], 16, 32), '20.7')
chk(30 * f_band(EXR_P[9], 16, 32), '6.7')
chk(tr.sum() / 300, '0.30')
chk(EXR_PRED, '0.35')
chk(pair_quantile(0.5), '82.6')
chk(100 * hist[:12000].sum() / hist.sum(), '1.6')
chk(N * hist[:12000].sum() / hist.sum(), '6,261')
chk(100 * hist[:15000].sum() / hist.sum(), '24')
chk(float(np.median(deg(th_gt[:, 0]))), '43.2')
chk(float(np.median(deg(th_gt[:, 9]))), '50.3')
chk(G['8,1']['r10'][0], '0.091')
chk(G['8,1']['r10'][1], '0.086')
chk(G['8,1']['r10'][2], '0.105')
chk(PRED[(8, 1)][0], '0.100')
chk(G['8,1']['cand'][0], '3,261')
chk(PRED[(8, 1)][1], '4,031')
chk(G['8,4']['r10'][0], '0.328')
chk(G['8,4']['r10'][1], '0.308')
chk(G['8,4']['r10'][2], '0.347')
chk(PRED[(8, 4)][0], '0.327')
chk(G['8,4']['cand'][0], '15,838')
chk(PRED[(8, 4)][1], '15,688')
chk(G['8,16']['r10'][0], '0.743')
chk(G['8,16']['r10'][1], '0.738')
chk(G['8,16']['r10'][2], '0.749')
chk(PRED[(8, 16)][0], '0.744')
chk(G['8,16']['cand'][0], '56,202')
chk(PRED[(8, 16)][1], '56,739')
chk(G['8,64']['r10'][1], '0.984')
chk(G['8,64']['r10'][2], '0.985')
chk(PRED[(8, 64)][0], '0.985')
chk(G['8,64']['cand'][0], '165,828')
chk(PRED[(8, 64)][1], '165,089')
chk(G['12,1']['r10'][0], '0.036')
chk(G['12,1']['r10'][1], '0.030')
chk(G['12,1']['r10'][2], '0.040')
chk(PRED[(12, 1)][0], '0.036')
chk(G['12,1']['cand'][0], '419')
chk(PRED[(12, 1)][1], '509')
chk(G['12,4']['r10'][0], '0.126')
chk(G['12,4']['r10'][1], '0.119')
chk(G['12,4']['r10'][2], '0.134')
chk(PRED[(12, 4)][0], '0.128')
chk(G['12,4']['cand'][0], '1,969')
chk(PRED[(12, 4)][1], '2,021')
chk(G['12,16']['r10'][0], '0.372')
chk(G['12,16']['r10'][1], '0.365')
chk(G['12,16']['r10'][2], '0.381')
chk(PRED[(12, 16)][0], '0.373')
chk(G['12,16']['cand'][0], '7,763')
chk(PRED[(12, 16)][1], '7,880')
chk(G['12,64']['r10'][0], '0.757')
chk(G['12,64']['r10'][1], '0.752')
chk(G['12,64']['r10'][2], '0.762')
chk(PRED[(12, 64)][0], '0.757')
chk(G['12,64']['cand'][0], '28,422')
chk(PRED[(12, 64)][1], '28,845')
chk(G['16,1']['r10'][0], '0.015')
chk(G['16,1']['r10'][1], '0.011')
chk(G['16,1']['r10'][2], '0.017')
chk(PRED[(16, 1)][0], '0.014')
chk(G['16,1']['cand'][0], '52')
chk(PRED[(16, 1)][1], '74')
chk(G['16,4']['r10'][0], '0.052')
chk(G['16,4']['r10'][1], '0.049')
chk(G['16,4']['r10'][2], '0.057')
chk(PRED[(16, 4)][0], '0.052')
chk(G['16,4']['cand'][0], '281')
chk(PRED[(16, 4)][1], '295')
chk(G['16,16']['r10'][0], '0.167')
chk(G['16,16']['r10'][1], '0.163')
chk(G['16,16']['r10'][2], '0.173')
chk(PRED[(16, 16)][0], '0.166')
chk(G['16,16']['cand'][0], '1,179')
chk(PRED[(16, 16)][1], '1,167')
chk(G['16,64']['r10'][0], '0.420')
chk(G['16,64']['r10'][1], '0.416')
chk(G['16,64']['r10'][2], '0.425')
chk(PRED[(16, 64)][0], '0.420')
chk(G['16,64']['cand'][0], '4,447')
chk(PRED[(16, 64)][1], '4,515')
chk(G['20,1']['r10'][0], '0.006')
chk(G['20,1']['r10'][1], '0.006')
chk(G['20,1']['r10'][2], '0.007')
chk(PRED[(20, 1)][0], '0.006')
chk(G['20,1']['cand'][0], '10')
chk(PRED[(20, 1)][1], '12')
chk(G['20,4']['r10'][0], '0.023')
chk(G['20,4']['r10'][1], '0.022')
chk(G['20,4']['r10'][2], '0.024')
chk(PRED[(20, 4)][0], '0.023')
chk(G['20,4']['cand'][0], '45')
chk(PRED[(20, 4)][1], '49')
chk(G['20,16']['r10'][0], '0.077')
chk(G['20,16']['r10'][1], '0.074')
chk(G['20,16']['r10'][2], '0.079')
chk(PRED[(20, 16)][0], '0.076')
chk(G['20,16']['cand'][0], '193')
chk(PRED[(20, 16)][1], '195')
chk(G['20,64']['r10'][0], '0.207')
chk(G['20,64']['r10'][1], '0.205')
chk(G['20,64']['r10'][2], '0.212')
chk(PRED[(20, 64)][0], '0.208')
chk(G['20,64']['cand'][0], '742')
chk(PRED[(20, 64)][1], '763')
chk(DEV_REC, '0.002')
chks(len(PRED), '28')
chk(100 * DEV_CAND8, '2.5')
chk(100 * DEV_CAND, '8.1')
assert BEST[Fr(1, 2)] == (12, 32)
chk(G['12,32']['r10'][0], '0.564')
chk(G['12,32']['cand'][0], '15,154')
assert BEST[Fr(3, 4)] == (12, 64)
chk(100 * G['12,64']['cand'][0] / N, '7.1')
assert BEST[Fr(9, 10)] == (8, 32)
chk(G['8,32']['r10'][0], '0.913')
chk(G['8,32']['cand'][0], '101,111')
chk(100 * G['8,32']['cand'][0] / N, '25.3')
assert BEST[Fr(19, 20)] == (8, 64)
chk(100 * G['8,64']['cand'][0] / N, '41.6')
chk(TIM['scan_glove'], '12.5')                    # the stored run (timings are not recomputed by --reuse)
chk(TIM['lsh_16_32'], '0.50')
chk(TIM['scan_glove'] / TIM['lsh_16_32'], '25')
# the one earlier run whose timings were committed (data/locality-sensitive-hashing.json at commit 41dcf99,
# made with the machine fully loaded); the page gives the range over the two stored runs
EARLIER = {'scan_glove': 56.20438099998864, 'lsh_16_32': 2.5161809999553952}
chk(EARLIER['scan_glove'], '56.2')
chk(EARLIER['lsh_16_32'], '2.52')
chk(EARLIER['scan_glove'] / EARLIER['lsh_16_32'], '22')
planes_mb = lsh.draw_planes(M, 16, 32, 0).nbytes / 1e6           # float32 hyperplanes, 204,800 bytes
assert planes_mb == 32 * 16 * M * 4 / 1e6
chk(planes_mb, '0.2')
chk(TIM['lsh_16_32_mb'] - 4 * 32 * N / 1e6 - planes_mb, '26.3')  # bucket directories alone
chk(G['16,32']['r10'][0], '0.27')
chk(TIM['lsh_16_32_mb'], '78')
chk(len(SM['site'][0]), '11,264')
chk(SM['site'][3]['8,4']['r10'][0], '0.228')
chk(SM['site'][3]['8,4']['cand'][0], '320')
chk(100 * (SM['site'][3]['8,4']['cand'][0] + 32) / len(SM['site'][0]), '3')
chk(SM['site'][3]['8,16']['r10'][0], '0.617')
chk(SM['site'][3]['8,16']['cand'][0], '1,291')
chk(100 * (SM['site'][3]['8,16']['cand'][0] + 128) / len(SM['site'][0]), '13')
chk(SM['site'][3]['8,64']['r10'][0], '0.965')
chk(SM['site'][3]['8,64']['cand'][0], '4,113')
chk(100 * (SM['site'][3]['8,64']['cand'][0] + 512) / len(SM['site'][0]), '41')
chk(SM['site'][3]['12,64']['r10'][0], '0.598')
chk(SM['site'][3]['12,64']['cand'][0], '522')
chk(100 * (SM['site'][3]['12,64']['cand'][0] + 768) / len(SM['site'][0]), '11')
chk(SM['site'][3]['16,64']['r10'][0], '0.225')
chk(SM['site'][3]['16,64']['cand'][0], '62')
chk(100 * (SM['site'][3]['16,64']['cand'][0] + 1024) / len(SM['site'][0]), '10')
chk(SM['site'][3]['8,64']['cand'][0] + 512, '4,625')
chk(SM['cranfield'][3]['8,64']['r10'][0], '0.952')
chk(SM['cranfield'][3]['8,64']['cand'][0] + 512, '1,240')
chk(p1, '0.75')
chk(p2, '0.5556')
chk(rho, '0.4894')
chk(rho, '0.49')
chks(r_th, '20')
chks(b_th, '374')
chks(npq, '170')
chk(th_succ[0], '1.000')
chk(th_e1[0], '0.941')
chk(th_e2[0], '1.000')
chk(th_far[0], '0.146')
chk(th_first[0], '1.7')
chk(cap, '1,122')
chk(r_th * b_th, '7,480')
chk(N1 / (r_th * b_th + float(th_first[0])), '13')
chk(N1 * p2 ** r_th, '0.78')
chk(p_stable(1.0, 4.0), '0.8005')
chk(p_stable(2.0, 4.0), '0.6095')
chk(rho_e, '0.4494')
chk(PST[0][1], '0.5820')
chk(PST[0][2], '0.7679')
chk(PST[0][3][0], '0.7684')
chk(PST[1][1], '0.7979')
chk(PST[1][2], '0.6832')
chk(PST[1][3][0], '0.6837')
chk(PST[2][1], '1.3393')
chk(PST[2][2], '0.5056')
chk(PST[2][3][0], '0.5053')
chk(EXR_P[2], '0.7617')
chk(EXR_P[2] ** 16, '0.01283')
chk((1 - EXR_P[2] ** 16) ** 32, '0.6615')
chk(f_band(EXR_P[2], 16, 32), '0.3385')
chk(30 * f_band(EXR_P[2], 16, 32), '10.2')
chks(int(tr[:, 2].sum()), '6')
chk(W2_P, '0.7206')
chk(W2_P ** 16, '0.0052806')
chk(W2_P ** 16, '0.00528')
chk(W2_BRAW, '434.9')
chks(W2_B, '435')
chk(4 * W2_B * N / 1e9, '0.69')
chk(16 * W2_B, '6,960')
chk(W2_REC, '0.87')
chk(W2_CAND, '25,944')
chk(100 * W2_CAND / N, '7')
chk(W3_P2, '0.5833')
chk(W3_L1, '0.2877')
chk(W3_L2, '0.5390')
chk(W3_RHO, '0.5337')
chk(W3_LNN, '12.897')
chk(W3_LNN / W3_L2, '23.93')
chks(W3_R, '24')
chk(W3_NRHO, '976')
chk(W3_B, '1,302')
chk(3 * W3_B, '3,906')
chk(W3_R * W3_B, '31,248')
chk(3 * W3_B + W3_R * W3_B, '35,154')
chk(N / (3 * W3_B + W3_R * W3_B), '11.4')
chk(4 * W3_B * N / 1e9, '2.1')
chk(W4_C, '0.5820')
chk(W / W4_C, '3.4364')
chk(PHI(-W / W4_C), '0.000295')
chk(1 - 2 * PHI(-W / W4_C), '0.99941')
chk(2 * W4_C / (math.sqrt(2 * PI) * W), '0.23218')
chk(1 - math.exp(-(W / W4_C) ** 2 / 2), '0.99727')
chk(2 * W4_C / (math.sqrt(2 * PI) * W) * (1 - math.exp(-(W / W4_C) ** 2 / 2)), '0.23155')
chk(p_stable(W4_C, W), '0.76786')
chk(p_stable(W4_C, W), '0.7679')
# numbers typed by hand in the text and the worked problems
chk(1 - 1 / 3 - 1 / math.e, '0.299')
chk(1 - 1 / math.e, '0.632')
chk(2 / 3, '0.667')
chk(1 / 3 + 1 / math.e, '0.70')
assert 0.701 < 1 / 3 + 1 / math.e < 0.702 and '0.702^' in ck.text
chk(100 * th_ans1[0], '19')
chk(100 * TH_SHARE2, '8.5')
chk(TH_CNT1, '49')
chk(B['z_seed_sd'], '0.064')
chk(Z_SE, '1.2')
chk(abs(BIN_SE[10]), '2.0')
chk(abs(BIN_SE[110]), '1.4')
chks(B['agree_bins'][0][4], '12')
chks(B['agree_bins'][-1][4], '112')
assert max(BIN_SE, key=lambda k_: abs(BIN_SE[k_])) == 10 and len(BIN_SE) == 11
chk(4 * 32 * N / 1e6, '51')
chk(TIM['lsh_16_32_mb'] - 4 * 32 * N / 1e6, '27')
chk(1 - math.cos(math.pi / 4), '0.2929')
chk(2 * (1 - math.cos(math.pi / 4)), '0.5858')
chk(ds.base.nbytes / 1e9, '0.16')
_f3 = f_band(EXR_P[2], 16, 32)
chk(math.sqrt(30 * _f3 * (1 - _f3)), '2.6')
chk((30 * _f3 - 6) / math.sqrt(30 * _f3 * (1 - _f3)), '1.6')
assert int(tr[:, 2].sum()) == 6 and min(r_[0] for r_ in TH['rows']) == npq
assert th_succ[1] == 1 and W3_R * W3_B + 3 * W3_B < N
# fix round: numbers added to the page in the revision (values asserted, not only found on the page)
chk(f_band(1 - 50.3 / 180, 8, 32), '0.91')      # a vector at the median tenth-neighbor angle, r = 8, b = 32
chk(f_band(1 - 75 / 180, 8, 32), '0.35')        # a vector at 75 degrees, same setting
chk(3 / 64 * 180, '8.4')                        # 3 of 64 simhash bits expected to differ (Near-Duplicate Detection)
chk(f_band(1 - 8.4 / 180, 16, 4), '0.92')       # 4 tables of 16 bits, a pair 8.4 degrees apart
chk(f_band(0.75, 16, 4), '0.04')                # the same at 45 degrees
chks(len(SM['site'][1]), '60')                  # the site's test queries
chks(len(SM['cranfield'][1]), '225')            # Cranfield's queries
assert 'all-MiniLM-L6-v2' in ck.text
# Cross-page checks: numbers from this script that other pages of the part quote, computed here from the
# unrounded values, rounded half up, and asserted in their sentences on that page.
_hnsw = (ck.path.parent / 'hnsw.md').read_text(encoding='utf-8')
_a1 = vsx.half_up(Fr(float(np.median(deg(th_gt[:, 0])))), 1)   # median angle to the nearest of 399,000
assert ds.n == 399_000 and _a1 == '43.2', _a1
assert f'in the full set the nearest base vector of a typical query is at an angle of {_a1} degrees' in _hnsw
print('cross-page checks passed: 1')
ck.done()
print(f'total runtime {time.time() - T0:.0f} s')
