"""Numbers for the library article similarity-measures-for-embeddings.

Running example: the 10,000 Brown-corpus word vectors of the explicit factorization in
word-embeddings (brown_sgns.Corpus; shifted positive PMI with k = 5, truncated SVD of rank 100,
word vectors W = U sqrt(S), context vectors C = V sqrt(S); svd_vectors() below). The vectors are
deterministic: no seed enters them. Each word vector serves as a passage vector, and the vector
of a query word as the query.

Sections (each prints its numbers, records them in data/similarity-measures-for-embeddings.json,
and checks that every number shown on the page is the number computed here):
 1. lengths of the vectors and their relation to word frequency;
 2. neighbours of a query word by dot product, cosine and Euclidean distance;
 3. agreement of the three top-10 lists over all 10,000 queries, before and after normalization;
 4. words that are not their own best dot-product match; k-occurrences (hubness);
 5. the reductions between maximum inner product, nearest neighbour and cosine search, checked
    with explicitly transformed vectors on 200 sampled queries (one draw, seed 2026); over all
    10,000 queries, the contrast of distances before and after the reduction (query word left
    out both times) and the asymmetric transformation of Shrivastava and Li (2014);
 6. the distance ranking as the query is scaled, over all 10,000 queries;
 7. rescaling the coordinates (same dot products w.c, different cosines), 30 random rescalings
    (seeds 1 to 30), median and quartiles; centring;
 8. the worked problems (exact arithmetic).

Needs NumPy and SciPy. Run under the system Python 3.13; about four minutes on the shared machine
it was written on (the truncated SVD is cached in the system temporary directory).
Run: python tools/experiments/dense/similarity-measures-for-embeddings.py
"""
import io
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import svds

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brown_sgns as bs  # noqa: E402

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / 'similarity-measures-for-embeddings.md'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
OUT = {}
missing = []


def show(name, value, places=3):
    """Format a computed number as the page shows it, record it, and require it on the page."""
    s = f'{value:,.{places}f}' if places else f'{int(round(value)):,}'
    OUT[name] = float(value)
    if s not in page and s.replace('-', '−') not in page:       # the page may print a minus sign
        missing.append((name, s))
    return s


def svd_vectors(corpus, k=5, m=100):
    """W = U sqrt(S), C = V sqrt(S) from the rank-m truncated SVD of the shifted positive PMI
    matrix (ARPACK through scipy.sparse.linalg.svds, fixed start vector, machine tolerance).
    Each column pair is sign-fixed so that the largest entry of the U column is positive."""
    path = bs.TMP / f'brown-sppmi-svd-v2-t{corpus.t}-k{k}-m{m}.npz'
    if path.exists():
        z = np.load(path)
        return z['W'], z['C'], z['s']
    S = corpus.counts.sppmi(k)
    U, s, Vt = svds(S, k=m, v0=np.ones(corpus.n) / math.sqrt(corpus.n), tol=0)
    order = np.argsort(-s)
    U, s, V = U[:, order], s[order], Vt[order].T
    sign = np.sign(U[np.abs(U).argmax(0), np.arange(m)])
    U, V = U * sign, V * sign
    W, C = U * np.sqrt(s), V * np.sqrt(s)
    buf = io.BytesIO()
    np.savez(buf, W=W, C=C, s=s)
    path.write_bytes(buf.getvalue())
    return W, C, s


def top(scores, exclude, kk=10):
    """Indices of the kk largest scores, largest first, ties by index, leaving out `exclude`."""
    s = scores.copy()
    if exclude is not None:
        s[exclude] = -np.inf
    cand = np.argpartition(-s, kk - 1)[:kk]
    return cand[np.lexsort((cand, -s[cand]))]


def main():
    corpus = bs.Corpus()
    V, idx, n = corpus.V, corpus.idx, corpus.n
    W, C, sv = svd_vectors(corpus)
    m = W.shape[1]
    norms = np.sqrt(np.einsum('ij,ij->i', W, W))
    U = W / norms[:, None]
    print(f'{n:,} word vectors, {m} dimensions')

    # ------------------------------------------------------------ 1. lengths
    print('\n1. Lengths')
    order = np.argsort(norms)
    print('  shortest:', [(V[i], round(float(norms[i]), 3), int(corpus.word_count[i])) for i in order[:5]])
    print('  longest: ', [(V[i], round(float(norms[i]), 3), int(corpus.word_count[i])) for i in order[::-1][:5]])
    rho = bs.spearman(norms, np.log(corpus.word_count))
    print('  min', show('norm_min', norms.min()), 'median', show('norm_median', float(np.median(norms))),
          'max', show('norm_max', norms.max()), 'max/min', show('norm_ratio', norms.max() / norms.min(), 1))
    print('  Spearman of length with log count', show('norm_freq_spearman', rho))
    OUT['shortest'] = [V[i] for i in order[:5]]
    OUT['longest'] = [V[i] for i in order[::-1][:5]]
    for w in OUT['shortest'][:3] + OUT['longest'][:3]:
        if f'*{w}*' not in page:
            missing.append(('word', w))
    show('norm_shortest_count', corpus.word_count[order[0]], 0)
    show('norm_longest_count', corpus.word_count[order[-1]], 0)

    # ------------------------------------------------------------ 2. one query
    print('\n2. Neighbours of a query word (the word itself left out)')
    OUT['neighbours'] = {}
    for qw in ('money', 'monday'):
        q = idx[qw]
        dot = W @ W[q]
        cos = U @ U[q]
        dist = np.sqrt(((W - W[q]) ** 2).sum(1))
        res = {}
        for name, sc in (('dot', dot), ('cos', cos), ('dist', -dist)):
            t5 = top(sc, q, 5)
            vals = dot if name == 'dot' else cos if name == 'cos' else dist
            res[name] = [(V[i], float(vals[i]), float(norms[i])) for i in t5]
            print(f'  {qw:7s} {name:4s}', ', '.join(f'{V[i]} {vals[i]:.2f} (len {norms[i]:.2f})' for i in t5))
            for i in t5:
                if qw == 'money' and f'*{V[i]}* {vals[i]:.2f}' not in page:
                    missing.append((qw + ' ' + name, f'*{V[i]}* {vals[i]:.2f}'))
                if qw == 'money' and name != 'cos' and f'*{V[i]}* {norms[i]:.2f}' not in page:
                    missing.append((qw + ' ' + name + ' length', f'*{V[i]}* {norms[i]:.2f}'))
        OUT['neighbours'][qw] = res
        print(f'  length of {qw}:', show(f'norm_{qw}', norms[q], 2), 'count', int(corpus.word_count[q]))

    # ------------------------------------------------------------ 3, 4. all queries
    print('\n3. Top-10 lists over all queries (query word left out)')
    T = {name: np.empty((n, 10), dtype=np.int64) for name in ('dot', 'cos', 'dist', 'udist')}
    self_beaten = 0
    n2 = norms ** 2
    for s in range(0, n, 500):
        e = min(n, s + 500)
        Sd = W[s:e] @ W.T
        Sc = U[s:e] @ U.T
        diag = Sd[np.arange(e - s), np.arange(s, e)].copy()
        Dd = -(n2[s:e, None] + n2[None, :] - 2 * Sd)           # minus squared distance
        Du = -(2 - 2 * Sc)                                     # the same for the unit vectors
        for name, M_ in (('dot', Sd), ('cos', Sc), ('dist', Dd), ('udist', Du)):
            for i in range(e - s):
                T[name][s + i] = top(M_[i], s + i)
        Sd[np.arange(e - s), np.arange(s, e)] = -np.inf
        self_beaten += int((Sd.max(1) > diag).sum())

    def overlap(a, b):
        return np.array([len(set(x) & set(y)) for x, y in zip(a, b)])

    for a, b in (('dot', 'cos'), ('cos', 'dist'), ('dot', 'dist')):
        ov = overlap(T[a], T[b])
        print(f'  mean overlap of top-10 lists, {a} and {b}:', show(f'overlap_{a}_{b}', ov.mean(), 2),
              ' identical lists:', show(f'identical_{a}_{b}', int((T[a] == T[b]).all(1).sum()), 0))
    same_top1 = int(((T['dot'][:, 0] == T['cos'][:, 0]) & (T['cos'][:, 0] == T['dist'][:, 0])).sum())
    print('  queries whose first neighbour is the same under all three:', show('same_top1', same_top1, 0))
    ident_unit = int((T['cos'] == T['udist']).all(1).sum())
    print('  after normalization, identical top-10 lists (cosine and distance):', ident_unit, 'of', n)
    assert ident_unit == n
    # explicit distances between unit vectors on a sample, no use of the expansion
    rng = np.random.default_rng(2026)
    sample = np.sort(rng.choice(n, 200, replace=False))
    for q in sample:
        d = np.sqrt(((U - U[q]) ** 2).sum(1))
        chord = math.sqrt(2 * (1 - float(U[top(U @ U[q], q, 1)[0]] @ U[q])))
        assert list(top(-d, q)) == list(T['cos'][q]) and abs(d[T['cos'][q][0]] - chord) < 1e-9
    print('  explicit distances between unit vectors give the cosine order on all 200 sampled queries')

    print('\n4. Self-match and k-occurrences')
    print('  words with a larger dot product with another word than with themselves:',
          show('self_beaten', self_beaten, 0), 'of', n, '=', show('self_beaten_pct', 100 * self_beaten / n, 1), '%')
    for name in ('dot', 'cos', 'dist'):
        N10 = np.bincount(T[name].ravel(), minlength=n)
        mu, sd_ = N10.mean(), N10.std()
        skew = float(((N10 - mu) ** 3).mean() / sd_ ** 3)
        hub = int(N10.argmax())
        print(f'  {name:4s} N10: max', show(f'n10_max_{name}', N10.max(), 0), f'({V[hub]}, length {norms[hub]:.2f})',
              'never retrieved', show(f'n10_zero_{name}', int((N10 == 0).sum()), 0),
              'skewness', show(f'n10_skew_{name}', skew, 1),
              'Spearman with length', show(f'n10_len_{name}', bs.spearman(N10, norms), 2))
        OUT[f'hub_{name}'] = V[hub]
        if f'*{V[hub]}*' not in page:
            missing.append(('hub', V[hub]))
    assert abs(np.bincount(T['dot'].ravel(), minlength=n).mean() - 10) < 1e-12

    # ------------------------------------------------------------ 5. reductions
    print('\n5. Reductions, on 200 sampled queries (all 10,000 vectors searched, the query word included)')
    Mx = float(norms.max())
    aug = np.sqrt(np.maximum(Mx ** 2 - n2, 0.0))
    What = np.hstack([W, aug[:, None]])                         # every row has length Mx
    assert np.allclose(np.sqrt((What ** 2).sum(1)), Mx)
    Wtil = np.hstack([W, -n2[:, None] / 2])
    ratio_before, ratio_after, sl_top1 = [], [], {1: 0, 2: 0, 3: 0}
    Usl = 0.83
    Ws = W * (Usl / Mx)
    ns = np.sqrt((Ws ** 2).sum(1))
    for q in sample:
        dot = W @ W[q]
        d = np.sqrt(((W - W[q]) ** 2).sum(1))
        qhat = np.append(W[q], 0.0)
        dhat = np.sqrt(((What - qhat) ** 2).sum(1))
        assert list(top(-dhat, None)) == list(top(dot, None))                       # MIPS -> NN
        assert list(top(Wtil @ np.append(W[q], 1.0), None)) == list(top(-d, None))  # NN -> MIPS
        coshat = (What @ qhat) / (Mx * norms[q])
        assert list(top(coshat, None)) == list(top(dot, None))                      # MIPS -> cosine
        assert list(top(U @ W[q], None)) == list(top(dot / norms / norms[q], None))  # cosine -> MIPS
        qn = W[q] / norms[q]
        for t in (1, 2, 3):                                      # the identity of Shrivastava and Li, eq. 17, explicitly
            P = np.hstack([Ws] + [(ns ** (2 ** i))[:, None] for i in range(1, t + 1)])
            Q = np.concatenate([qn, np.full(t, 0.5)])
            d2 = ((P - Q) ** 2).sum(1)
            assert np.allclose(d2, 1 + t / 4 - 2 * (Ws @ qn) + ns ** (2 ** (t + 1)), atol=1e-9)
    print('  all four exact reductions reproduce the top-10 lists on every sampled query')
    # statistics over ALL 10,000 queries (no sampling): contrast with the query word left out before and after,
    # and the asymmetric transformation's first place (all vectors searched)
    for q in range(n):
        dot = W @ W[q]
        others = np.arange(n) != q
        d2_before = np.maximum(n2[q] + n2 - 2 * dot, 0.0)[others]
        d2_after = (n2[q] + Mx ** 2 - 2 * dot)[others]
        ratio_before.append(math.sqrt(d2_before.max() / d2_before.min()))
        ratio_after.append(math.sqrt(d2_after.max() / d2_after.min()))
        sc = (Usl / Mx) * dot / norms[q]                         # Ws @ qn
        best = int(np.argmax(sc))
        for t in (1, 2, 3):
            sl_top1[t] += int(np.argmin(-2 * sc + ns ** (2 ** (t + 1))) == best)
    assert min(ratio_before) > 1 and np.isfinite(ratio_before).all()
    print('  largest length M =', show('M', Mx, 3))
    print('  farthest / nearest distance over the other 9,999 vectors, median over all queries: before', show('contrast_before', float(np.median(ratio_before)), 2),
          'after the reduction', show('contrast_after', float(np.median(ratio_after)), 3))
    half = float(np.median(ratio_after))
    for t in (1, 2, 3):
        print(f'  Shrivastava-Li with {t} appended coordinate(s), U = {Usl}: nearest point is the true maximum for',
              show(f'sl_top1_{t}', sl_top1[t], 0), 'of 10,000 queries; error term at most', f'{Usl ** (2 ** (t + 1)):.4f}')
    show('sl_err_1', Usl ** 4, 3), show('sl_err_2', Usl ** 8, 3), show('sl_err_3', Usl ** 16, 3)

    # ------------------------------------------------------------ 6. scaling the query
    print('\n6. Distance ranking as the query is scaled by lambda (mean overlap of top-10 with the dot-product list)')
    OUT['scaling'] = {}
    by_len = np.argsort(norms, kind='stable')[:11]
    for lam in (0.01, 0.25, 0.5, 1, 2, 4, 8, 16, 64):
        ov, ov_short = [], []
        for q in range(n):
            key = lam * (W @ W[q]) - n2 / 2                 # minus half the squared distance, up to a constant
            t10 = top(key, q)
            ov.append(len(set(t10) & set(T['dot'][q])))
            ov_short.append(len(set(t10) & set([i for i in by_len if i != q][:10])))
        places = 2
        print(f'  lambda {lam:>5}:', show(f'scale_{lam}', float(np.mean(ov)), places), ' with the ten shortest vectors:',
              f'{np.mean(ov_short):.2f}')
        OUT['scaling'][str(lam)] = [float(np.mean(ov)), float(np.mean(ov_short))]
    show('scale_short_0.01', OUT['scaling']['0.01'][1], 2)

    # ------------------------------------------------------------ 7. rescaling, centring
    print('\n7. Rescaling the coordinates; centring')
    ws = bs.covered(bs.wordsim353(), idx)
    ovs, wss = [], []
    for seed in range(1, 31):                                # 30 random rescalings, seeds 1 to 30
        g = np.exp(np.random.default_rng(seed).uniform(-math.log(3), math.log(3), m))
        W2, C2 = W * g, C / g
        err = float(np.abs(W2[sample] @ C2.T - W[sample] @ C.T).max())
        assert err < 1e-12                                   # every w.c unchanged (sampled rows, all contexts)
        U2 = W2 / np.sqrt((W2 ** 2).sum(1))[:, None]
        ovs.append(float(np.mean([len(set(top(U2 @ U2[q], q)) & set(T['cos'][q])) for q in sample])))
        wss.append(bs.similarity_score(W2, idx, ws))

    def mq(name, values, places):
        med, q1, q3 = (float(np.percentile(values, pc)) for pc in (50, 25, 75))
        return f"{show(name + '_med', med, places)} [{show(name + '_q1', q1, places)}, {show(name + '_q3', q3, places)}]"

    print('  cosine top-10 lists shared before and after a rescaling (200 sampled queries), over 30 rescalings:', mq('rescale_overlap', ovs, 2))
    print(f'  WordSim-353 ({len(ws)} pairs) Spearman: before', show('ws_before', bs.similarity_score(W, idx, ws)),
          'after, over 30 rescalings:', mq('ws_after', wss, 3))
    show('ws_pairs', len(ws), 0)
    mean = W.mean(0)
    pa, pb = rng.integers(0, n, 100000), rng.integers(0, n, 100000)
    keep = pa != pb
    pa, pb = pa[keep], pb[keep]
    Wc = W - mean
    Uc = Wc / np.sqrt((Wc ** 2).sum(1))[:, None]
    print('  length of the mean vector:', show('mean_norm', float(np.linalg.norm(mean)), 3),
          ' mean cosine of random pairs: before', show('meancos_before', float(np.einsum('ij,ij->i', U[pa], U[pb]).mean()), 3),
          'after centring', show('meancos_after', float(np.einsum('ij,ij->i', Uc[pa], Uc[pb]).mean()), 3))
    print('  WordSim-353 Spearman after centring:', show('ws_centred', bs.similarity_score(Wc, idx, ws)))

    # ------------------------------------------------------------ 8. worked problems
    print('\n8. Worked problems')
    q = (2, 1)
    P = {'p1': (4, 2), 'p2': (8, 1), 'p3': (2, 2)}
    dot = {k_: q[0] * v[0] + q[1] * v[1] for k_, v in P.items()}
    n2p = {k_: v[0] ** 2 + v[1] ** 2 for k_, v in P.items()}
    d2 = {k_: (q[0] - v[0]) ** 2 + (q[1] - v[1]) ** 2 for k_, v in P.items()}
    cos_ = {k_: dot[k_] / math.sqrt(5 * n2p[k_]) for k_ in P}
    assert dot == {'p1': 10, 'p2': 17, 'p3': 6} and n2p == {'p1': 20, 'p2': 65, 'p3': 8}
    assert d2 == {'p1': 5, 'p2': 36, 'p3': 1}
    assert sorted(P, key=lambda k_: -dot[k_]) == ['p2', 'p1', 'p3']
    assert sorted(P, key=lambda k_: -cos_[k_]) == ['p1', 'p3', 'p2']
    assert sorted(P, key=lambda k_: d2[k_]) == ['p3', 'p1', 'p2']
    print('  P1 cosines', {k_: show(f'wp1_cos_{k_}', v) for k_, v in cos_.items()},
          'distances', {k_: show(f'wp1_d_{k_}', math.sqrt(v)) for k_, v in d2.items()})
    ud = {k_: math.sqrt(2 * (1 - cos_[k_])) for k_ in P}
    print('  P1 unit-vector distances', {k_: show(f'wp1_ud_{k_}', v) for k_, v in ud.items()})
    assert sorted(P, key=lambda k_: ud[k_]) == ['p1', 'p3', 'p2']
    # P2: both reductions
    M2 = max(n2p.values())
    assert M2 == 65 and {k_: M2 - n2p[k_] for k_ in P} == {'p1': 45, 'p2': 0, 'p3': 57}
    dh = {k_: 5 + M2 - 2 * dot[k_] for k_ in P}
    assert dh == {'p1': 50, 'p2': 36, 'p3': 58}
    for k_, v in P.items():   # the expansion against the explicit squared distance in three dimensions
        assert abs((q[0] - v[0]) ** 2 + (q[1] - v[1]) ** 2 + (M2 - n2p[k_]) - dh[k_]) < 1e-12
    print('  P2 appended coordinates', show('wp2_a1', math.sqrt(45)), show('wp2_a3', math.sqrt(57)),
          'distances', show('wp2_d1', math.sqrt(50)), show('wp2_d3', math.sqrt(58)))
    til = {k_: Fr(dot[k_]) - Fr(n2p[k_], 2) for k_ in P}
    assert til == {'p1': 0, 'p2': Fr(-31, 2), 'p3': 2}
    assert all(til[k_] == Fr(5 - d2[k_], 2) for k_ in P)
    # P3: the converse construction
    r_, c_ = Fr(1, 2), Fr(0)
    delta = (1 + c_) * (1 - r_) / (2 * (1 - r_ * c_))
    assert delta == Fr(1, 4)
    qq = (Fr(1), 1 - delta)
    assert qq == (1, Fr(3, 4))
    lq = math.sqrt(float(qq[0] ** 2 + qq[1] ** 2))
    assert abs(lq - 1.25) < 1e-15
    assert (qq[0] * 1 + qq[1] * 0, qq[0] * 0 + qq[1] * 2) == (1, Fr(3, 2))
    assert abs(1 / lq - 0.8) < 1e-15 and abs(1.5 / (lq * 2) - 0.6) < 1e-15
    # P4: the query scale beyond which distance ranks as the dot product does
    lam0 = max(Fr(65 - 20, 2 * (17 - 10)), Fr(20 - 8, 2 * (10 - 6)))
    assert lam0 == Fr(45, 14)
    print('  P4 threshold 45/14 =', show('wp4_lam0', float(lam0)))

    def order_at(lam):
        return sorted(P, key=lambda k_: (lam * q[0] - P[k_][0]) ** 2 + (lam * q[1] - P[k_][1]) ** 2)

    assert order_at(4) == ['p2', 'p1', 'p3'] and order_at(3) == ['p1', 'p2', 'p3']
    assert [(4 * q[0] - v[0]) ** 2 + (4 * q[1] - v[1]) ** 2 for v in P.values()] == [20, 9, 40]
    assert [(3 * q[0] - v[0]) ** 2 + (3 * q[1] - v[1]) ** 2 for v in P.values()] == [5, 8, 17]
    # P5: rescaled coordinates
    a, b, c3, ctx = (1, 1), (2, 1), (1, 3), (1, 2)

    def cosv(x, y):
        return (x[0] * y[0] + x[1] * y[1]) / math.sqrt((x[0] ** 2 + x[1] ** 2) * (y[0] ** 2 + y[1] ** 2))

    def sc(x, g0):
        return (x[0] * g0, x[1])

    g0 = Fr(1, 4)
    print('  P5 cosines before', show('wp5_ab', cosv(a, b)), show('wp5_ac', cosv(a, c3)),
          'after', show('wp5_ab2', cosv(sc(a, g0), sc(b, g0))), show('wp5_ac2', cosv(sc(a, g0), sc(c3, g0))))
    ctx2 = (ctx[0] / g0, ctx[1])
    for x in (a, b, c3):
        assert x[0] * ctx[0] + x[1] * ctx[1] == sc(x, g0)[0] * ctx2[0] + sc(x, g0)[1] * ctx2[1]
    assert cosv(a, b) > cosv(a, c3) and cosv(sc(a, g0), sc(b, g0)) < cosv(sc(a, g0), sc(c3, g0))
    # the example for the table of invariances
    def d2v(x, y):
        return (x[0] - y[0]) ** 2 + (x[1] - y[1]) ** 2

    def dotv(x, y):
        return x[0] * y[0] + x[1] * y[1]

    eq, e1, e2, et = (1, 0), (0, 1), (1, 2), (-2, -2)
    f1, f2, fq = (e1[0] + et[0], e1[1] + et[1]), (e2[0] + et[0], e2[1] + et[1]), (eq[0] + et[0], eq[1] + et[1])
    assert (dotv(eq, e1), dotv(eq, e2), d2v(eq, e1), d2v(eq, e2)) == (0, 1, 2, 4)
    assert (f1, f2, fq) == ((-2, -1), (-1, 0), (-1, -2))
    assert (dotv(eq, f1), dotv(eq, f2), d2v(eq, f1), d2v(eq, f2)) == (-2, -1, 10, 4)
    assert (dotv(fq, f1), dotv(fq, f2), d2v(fq, f1), d2v(fq, f2)) == (4, 1, 2, 4)
    assert d2v(eq, (0.5, 1)) == 1.25
    print('  invariance example cosines:', show('inv_c0', cosv(eq, e2)), show('inv_c1', cosv(eq, f1)), cosv(eq, f2),
          show('inv_c2', cosv(fq, f1)), show('inv_c3', cosv(fq, f2)))
    assert cosv(eq, e1) == 0 and cosv(eq, f2) == -1
    # the triangle inequality fails for 1 - cosine
    x0, x45, x90 = (1.0, 0.0), (math.sqrt(0.5), math.sqrt(0.5)), (0.0, 1.0)
    lhs = (1 - cosv(x0, x45)) + (1 - cosv(x45, x90))
    assert lhs < 1 - cosv(x0, x90)
    print('  1 - cos: 0 to 45 to 90 degrees', show('tri_leg', 1 - cosv(x0, x45)), show('tri_sum', lhs), 'against', 1 - cosv(x0, x90))

    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data' / 'similarity-measures-for-embeddings.json').write_text(
        json.dumps(OUT, indent=1, sort_keys=True), encoding='utf-8')
    if missing:
        print('\nNOT ON THE PAGE:')
        for name, s in missing:
            print('  ', name, s)
        raise SystemExit(1)
    print('\nall numbers shown on the page are the numbers computed here')


if __name__ == '__main__':
    main()
