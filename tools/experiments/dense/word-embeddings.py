"""Numbers for the library article word-embeddings.

Corpus, pairs, subsampling and the trainer are in brown_sgns.py (read its docstring first).

 0. The gradient of the negative-sampling objective, checked against finite differences.
 1. The Brown corpus as a collection of (word, context) pairs, and a few of its cells.
 2. A three-word collection small enough to maximize the objective exactly: with three
    dimensions the dot products converge to PMI - ln k; with one dimension they cannot; with an
    unobserved cell that cell's dot product falls without bound.
 3. Skip-gram with negative sampling on the 2,000 most frequent words, 50 dimensions, k = 5,
    seeds 1 to 30 (brown_sgns.train_sgns: 80 steps of Adam, one epoch of sampled negatives per
    step). Per seed: the exact expected objective and its deviation from the optimum, the fit
    of w.c to PMI - ln k by count, and Spearman correlation with WordSim-353 and SimLex-999.
    The same for the explicit methods on the same 2,000 words: shifted positive PMI and its
    truncated SVD (scipy.sparse.linalg.svds, ARPACK, fixed start vector).
 4. The explicit methods on the full 10,000-word vocabulary, 100 dimensions, and the
    configuration of the natural-language-processing article (raw counts, PPMI, U S).
 5. The worked problems.

Median and quartiles over the 30 seeds are numpy.percentile's (linear interpolation).
Every number shown on the page is recomputed here and the script fails if the page does not
show it. Writes data/word-embeddings.json.

Needs NumPy and SciPy. The reference run is the system Python (3.13, NumPy 2.2): the trained
vectors come from float32 matrix products, so another NumPy or BLAS build can change them in the
last digits and the 30-seed summaries with them; the deterministic sections do not depend on it.
Trained vectors are cached per seed in the system temporary directory; a second process started
as `word-embeddings.py --train 16 30` fills part of the cache in parallel.
Run: python tools/experiments/dense/word-embeddings.py
Time, as measured on the heavily shared machine this was written on (system Python 3.13): 70 to
150 seconds of training per seed, so about 35 minutes for the 30 seeds in two processes, a few
minutes more for the one 240-step run, and 4.5 minutes for everything else once the vectors are
cached. `--cached-only` reports on the seeds trained so far.
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import svds

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brown_sgns as bs  # noqa: E402

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / 'word-embeddings.md'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
OUT = {}
missing = []
SEEDS = list(range(1, 31))
N_SUB, M_SUB, K = 2000, 50, 5


def show(name, value, places=3):
    """Format a computed number as the page shows it, record it, and require it on the page."""
    s = f'{value:,.{places}f}' if places else f'{int(round(value)):,}'
    OUT[name] = float(value)
    variants = (s, s.replace('-', '−'), s.replace(',', '{,}'), s.replace(',', '{,}').replace('-', '−'))
    if not any(v in page for v in variants):                 # the page may print a minus sign or a TeX thousands comma
        missing.append((name, s))
    return s


def mq(name, values, places=3):
    """Median [first quartile, third quartile] over the seeds."""
    med, q1, q3 = (float(np.percentile(values, p)) for p in (50, 25, 75))
    OUT[name + '_all'] = [float(v) for v in values]
    return f"{show(name + '_med', med, places)} [{show(name + '_q1', q1, places)}, {show(name + '_q3', q3, places)}]"


def svd_factors(S, m):
    """U, s, V of the rank-m truncated SVD of a sparse matrix, singular values descending,
    each column pair sign-fixed so that the largest entry of the U column is positive."""
    n = S.shape[0]
    U, s, Vt = svds(S, k=m, v0=np.ones(n) / math.sqrt(n), tol=0)
    order = np.argsort(-s)
    U, s, V = U[:, order], s[order], Vt[order].T
    sign = np.sign(U[np.abs(U).argmax(0), np.arange(m)])
    return U * sign, s, V * sign


def exact_ascent(A, k, m, steps, eta=0.05, seed=0, trace=()):
    """Plain gradient ascent on the exact expected objective of a small dense count matrix A
    (float64). Returns the matrix of dot products W C^T, and its values at the steps in trace."""
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    nw, nc, D = A.sum(1), A.sum(0), A.sum()
    Bm = k * np.outer(nw, nc) / D
    W = rng.uniform(-0.5, 0.5, (n, m))
    C = rng.uniform(-0.5, 0.5, (n, m))
    seen = {}
    for s in range(1, steps + 1):
        X = W @ C.T
        G = A * bs.sigmoid(-X) - Bm * bs.sigmoid(X)
        W, C = W + eta * G @ C, C + eta * G.T @ W
        if s in trace:
            seen[s] = (W @ C.T).copy()
    return W @ C.T, seen


def small_objective(A, k, X):
    nw, nc, D = A.sum(1), A.sum(0), A.sum()
    Bm = k * np.outer(nw, nc) / D
    return float((A * bs.log_sigmoid(X) + Bm * bs.log_sigmoid(-X)).sum())


def neighbours(E, V, idx, w, kk=5):
    U = bs.unit_rows(E)
    sims = U @ U[idx[w]]
    order = [i for i in np.argsort(-sims, kind='stable') if i != idx[w]][:kk]
    return [(V[i], float(sims[i])) for i in order]


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--train':      # fill the cache for a range of seeds
        cts = bs.Corpus().counts.sub(N_SUB)
        for seed in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
            bs.sgns_cached(cts, seed, m=M_SUB, k=K)
            print('trained seed', seed, flush=True)
        return

    # ------------------------------------------------------------ 0. gradient check
    print('0. Gradient of ln s(w.c) + sum_j ln s(-w.c_j) against central differences')
    rng = np.random.default_rng(0)
    w, c, cn = rng.normal(size=4), rng.normal(size=4), rng.normal(size=(3, 4))

    def ell(w_, c_, cn_):
        return float(bs.log_sigmoid(w_ @ c_) + bs.log_sigmoid(-(cn_ @ w_)).sum())

    gw = bs.sigmoid(-(w @ c)) * c - (bs.sigmoid(cn @ w)[:, None] * cn).sum(0)
    gc = bs.sigmoid(-(w @ c)) * w
    gcn = -bs.sigmoid(cn @ w)[:, None] * w[None, :]
    h = 1e-6
    for i in range(4):
        e = np.zeros(4)
        e[i] = h
        assert abs((ell(w + e, c, cn) - ell(w - e, c, cn)) / (2 * h) - gw[i]) < 1e-8
        assert abs((ell(w, c + e, cn) - ell(w, c - e, cn)) / (2 * h) - gc[i]) < 1e-8
        for j in range(3):
            E = np.zeros((3, 4))
            E[j, i] = h
            assert abs((ell(w, c, cn + E) - ell(w, c, cn - E)) / (2 * h) - gcn[j, i]) < 1e-8
    print('  the three derived gradients agree with finite differences to 1e-8')

    # ------------------------------------------------------------ 1. corpus
    corpus = bs.Corpus()
    V, idx, full = corpus.V, corpus.idx, corpus.counts
    print('\n1. Corpus')
    print('  sentences', show('sentences', corpus.n_sentences, 0), 'words', show('words', corpus.n_words, 0),
          'types', show('types', len(corpus.freq), 0), 'vocabulary', show('vocab', corpus.n, 0),
          'least frequent kept:', V[-1], corpus.freq[V[-1]])
    show('least_count', corpus.freq[V[-1]], 0)
    print('  raw pairs', show('raw_pairs', corpus.n_raw_pairs, 0), 'cells', show('cells', corpus.raw.A.nnz, 0),
          'expected pairs after subsampling |D|', show('D', full.D, 0))
    print('  words subsampled', show('n_subsampled', int((corpus.keep < 1).sum()), 0),
          'count threshold', show('sub_threshold', corpus.t * corpus.n_words, 1),
          'survival of the:', show('keep_the', corpus.keep[idx['the']], 3),
          'count of the', show('count_the', corpus.freq['the'], 0))
    OUT['cells_example'] = {}
    lnk = math.log(K)
    for a, b in (('united', 'states'), ('new', 'york'), ('of', 'the'), ('money', 'pay'), ('monday', 'night')):
        i, j = idx[a], idx[b]
        raw, exp = corpus.raw.A[i, j], full.A[i, j]
        pmi = math.log(exp * full.D / (full.nw[i] * full.nc[j]))
        OUT['cells_example'][f'{a} {b}'] = dict(raw=float(raw), expected=float(exp), nw=float(full.nw[i]), nc=float(full.nc[j]), pmi=pmi)
        print(f'  ({a}, {b}): raw {raw:.0f}, expected {exp:.2f}, #(w) {full.nw[i]:.1f}, #(c) {full.nc[j]:.1f}, '
              f'PMI {pmi:.3f}, PMI - ln 5 {pmi - lnk:.3f}; ranks {i + 1}, {j + 1}')
    ex = OUT['cells_example']
    us, ot = ex['united states'], ex['of the']
    print('  shown:', show('us_raw', us['raw'], 0), show('us_exp', us['expected'], 1), show('us_nw', us['nw'], 1),
          show('us_nc', us['nc'], 1), show('us_pmi', us['pmi'], 2), show('us_target', us['pmi'] - lnk, 2),
          '|', show('ot_raw', ot['raw'], 0), show('ot_exp', ot['expected'], 1), show('ot_nw', ot['nw'], 1),
          show('ot_nc', ot['nc'], 1), show('ot_pmi', ot['pmi'], 2), show('ot_target', ot['pmi'] - lnk, 2))
    print('  ln 5 =', show('ln5', lnk, 3))
    b_ot, b_us = K * ot['nw'] * ot['nc'] / full.D, K * us['nw'] * us['nc'] / full.D
    print('  expected negatives b: (of, the)', show('ot_b', b_ot, 1), '(united, states)', show('us_b', b_us, 2),
          ' share real:', show('ot_share', ot['expected'] / (ot['expected'] + b_ot), 2),
          ' sigma(targets):', show('ot_sig', float(bs.sigmoid(ot['pmi'] - lnk)), 2), show('us_sig', float(bs.sigmoid(us['pmi'] - lnk)), 2),
          ' ratios to chance:', round(math.exp(us['pmi'])), round(math.exp(ot['pmi']), 1))
    assert round(math.exp(us['pmi'])) == 570 and round(math.exp(ot['pmi']), 1) == 1.4

    # ------------------------------------------------------------ 2. three words
    print('\n2. A three-word collection, k = 2')
    A3 = np.array([[4., 8., 2.], [8., 2., 4.], [2., 4., 6.]])
    k3 = 2
    nw3, D3 = A3.sum(1), A3.sum()
    assert list(nw3) == [14, 14, 12] and D3 == 40
    target = np.log(A3 * D3 / np.outer(nw3, nw3)) - math.log(k3)
    X3, _ = exact_ascent(A3, k3, 3, 60000)
    err3 = float(np.abs(X3 - target).max())
    print('  PMI - ln 2:', np.round(target, 3).tolist())
    print('  three dimensions, 60,000 steps: largest |w.c - (PMI - ln 2)| =', f'{err3:.2e}')
    assert err3 < 1e-6
    for (i, j), nm in (((0, 1), 'ab'), ((0, 0), 'aa'), ((0, 2), 'ac'), ((1, 1), 'bb'), ((1, 2), 'bc'), ((2, 2), 'cc')):
        show(f'toy_pmi_{nm}', target[i, j] + math.log(k3), 3)
        show(f'toy_t_{nm}', target[i, j], 3)
    opt3 = small_objective(A3, k3, target)
    X1, _ = exact_ascent(A3, k3, 1, 60000)
    ob1 = small_objective(A3, k3, X1)
    print('  optimum', show('toy_opt', opt3, 3), ' one dimension:', np.round(X1, 3).tolist(), 'objective', show('toy_ob1', ob1, 3),
          'deviation', show('toy_dev1', 100 * (ob1 - opt3) / opt3, 1), '%')
    for s2 in range(5):                                          # the rank-one optimum does not depend on the start
        X1b, _ = exact_ascent(A3, k3, 1, 60000, seed=s2 + 1)
        assert abs(small_objective(A3, k3, X1b) - ob1) < 1e-9
    show('toy_x1_ab', X1[0, 1], 3), show('toy_x1_cc', X1[2, 2], 3), show('toy_x1_aa', X1[0, 0], 3)
    A0 = A3.copy()
    A0[2, 2] = 0.0                                               # the pair (c, c) never observed
    trace = (100, 1000, 10000, 100000)
    X0, seen = exact_ascent(A0, k3, 3, 100000, trace=trace)
    nw0, D0 = A0.sum(1), A0.sum()
    t0 = np.log(np.where(A0 > 0, A0, 1) * D0 / np.outer(nw0, nw0)) - math.log(k3)
    sup0 = float((A0 * bs.log_sigmoid(t0) + k3 * np.outer(nw0, nw0) / D0 * bs.log_sigmoid(-t0))[A0 > 0].sum())
    print('  with (c, c) unobserved: its dot product after', ', '.join(f'{s2:,} steps {seen[s2][2, 2]:.2f}' for s2 in trace))
    for s2 in trace:
        show(f'toy_zero_{s2}', seen[s2][2, 2], 2)
    assert seen[100][2, 2] > seen[1000][2, 2] > seen[10000][2, 2] > seen[100000][2, 2]
    ob0 = small_objective(A0, k3, X0)
    print('  objective after 100,000 steps', show('toy_zero_ob', ob0, 4), 'supremum', show('toy_zero_sup', sup0, 4))
    assert ob0 < sup0 and sup0 - ob0 < 1e-3
    assert float(np.abs((X0 - t0)[A0 > 0]).max()) < 0.05

    # ------------------------------------------------------------ 3. the 2,000-word collection
    print(f'\n3. The {N_SUB:,} most frequent words, {M_SUB} dimensions, k = {K}')
    cts = full.sub(N_SUB)
    n = cts.n
    A = np.asarray(cts.A.todense())
    obs = A > 0
    Bm = K * np.outer(cts.nw, cts.nc) / cts.D
    target = np.zeros_like(A)
    target[obs] = np.log(A[obs] * cts.D / np.outer(cts.nw, cts.nc)[obs]) - lnk
    hweight = np.zeros_like(A)
    hweight[obs] = A[obs] * Bm[obs] / (A[obs] + Bm[obs])
    opt = bs.objective_optimum(cts, K)
    sub_idx = {w_: i for i, w_ in enumerate(V[:n])}
    ws, sl = bs.covered(bs.wordsim353(), sub_idx), bs.covered(bs.simlex999(), sub_idx)
    print('  |D|', show('sub_D', cts.D, 0), 'observed cells', show('sub_cells', int(obs.sum()), 0),
          'of', show('sub_all_cells', n * n, 0), '=', show('sub_cells_pct', 100 * obs.mean(), 1), '%',
          ' least frequent word:', V[n - 1], corpus.freq[V[n - 1]])
    show('sub_least_count', corpus.freq[V[n - 1]], 0)
    print('  WordSim-353 pairs covered', show('sub_ws_pairs', len(ws), 0), ' SimLex-999 pairs covered', show('sub_sl_pairs', len(sl), 0))
    print('  optimum of the objective', show('sub_opt', opt, 0))
    bins = (('a >= 10', A >= 10), ('1 <= a < 10', (A >= 1) & (A < 10)), ('a < 1', obs & (A < 1)))
    for nm, mask in bins:
        print(f'  cells with {nm}: {int(mask.sum()):,}')
    show('bin_hi_cells', int(bins[0][1].sum()), 0), show('bin_mid_cells', int(bins[1][1].sum()), 0), show('bin_lo_cells', int(bins[2][1].sum()), 0)

    def deviation(X):
        ob = float((A * bs.log_sigmoid(X))[obs].sum() + (Bm * bs.log_sigmoid(-X)).sum())
        return (ob - opt) / opt

    def fit(X):
        out = {}
        for (nm, mask), key in zip(bins, ('hi', 'mid', 'lo')):
            x, t = X[mask], target[mask]
            out['r_' + key] = float(np.corrcoef(x, t)[0, 1])
            out['bias_' + key] = float((x - t).mean())
        out['wrms'] = float(math.sqrt((hweight * (X - target) ** 2)[obs].sum() / hweight[obs].sum()))
        out['unobs_mean'] = float(X[~obs].mean())
        return out

    rows, Ws = [], []
    seeds = SEEDS
    if '--cached-only' in sys.argv:                           # a partial look while training is under way
        seeds = [s_ for s_ in SEEDS if list(bs.TMP.glob(f'brown-sgns-v3-n{n}-*-seed{s_}-*.npz'))]
        print('  CACHED SEEDS ONLY:', seeds)
    for seed in seeds:
        W, C = bs.sgns_cached(cts, seed, m=M_SUB, k=K)
        X = W.astype(np.float64) @ C.T.astype(np.float64)
        r = dict(seed=seed, dev=deviation(X), ws_w=bs.similarity_score(W, sub_idx, ws), ws_wc=bs.similarity_score(W + C, sub_idx, ws),
                 sl_w=bs.similarity_score(W, sub_idx, sl), sl_wc=bs.similarity_score(W + C, sub_idx, sl))
        r.update(fit(X))
        norms = np.sqrt((W.astype(np.float64) ** 2).sum(1))
        r['norm_freq'] = bs.spearman(norms, np.log(corpus.word_count[:n]))
        i, j = sub_idx['united'], sub_idx['states']
        r['us_x'] = float(X[i, j])
        i, j = sub_idx['of'], sub_idx['the']
        r['ot_x'] = float(X[i, j])
        rows.append(r)
        Ws.append(bs.unit_rows(W))
        print(f"  seed {seed:2d}: deviation {r['dev']:.4f}  WS353 w {r['ws_w']:.3f} w+c {r['ws_wc']:.3f}  SimLex w {r['sl_w']:.3f} w+c {r['sl_wc']:.3f}"
              f"  r(a>=10) {r['r_hi']:.3f}  wrms {r['wrms']:.3f}", flush=True)
    OUT['seeds'] = rows

    def col(key):
        return [r[key] for r in rows]

    print('  SGNS over 30 seeds, median [quartiles]:')
    print('   deviation from the optimum, %:', mq('sgns_dev', [100 * v for v in col('dev')], 1))
    print('   WordSim-353: w', mq('sgns_ws_w', col('ws_w')), ' w + c', mq('sgns_ws_wc', col('ws_wc')))
    print('   SimLex-999:  w', mq('sgns_sl_w', col('sl_w')), ' w + c', mq('sgns_sl_wc', col('sl_wc')))
    print('   correlation of w.c with PMI - ln k: a >= 10', mq('sgns_r_hi', col('r_hi')), ' 1 <= a < 10', mq('sgns_r_mid', col('r_mid')),
          ' a < 1', mq('sgns_r_lo', col('r_lo')))
    print('   mean of w.c - (PMI - ln k):        a >= 10', mq('sgns_bias_hi', col('bias_hi'), 2), ' 1 <= a < 10', mq('sgns_bias_mid', col('bias_mid'), 2),
          ' a < 1', mq('sgns_bias_lo', col('bias_lo'), 2))
    print('   weighted root mean square error', mq('sgns_wrms', col('wrms'), 2), ' mean w.c on unobserved cells', mq('sgns_unobs', col('unobs_mean'), 2))
    print('   Spearman of vector length with log count', mq('sgns_norm_freq', col('norm_freq'), 2))
    print('   (united, states): w.c', mq('sgns_us_x', col('us_x'), 2), ' (of, the): w.c', mq('sgns_ot_x', col('ot_x'), 2))
    i, j = sub_idx['united'], sub_idx['states']
    print('    targets in this collection:', show('sub_us_target', target[i, j], 2), show('sub_ot_target', target[sub_idx['of'], sub_idx['the']], 2),
          ' expected counts', show('sub_us_a', A[i, j], 1), show('sub_ot_a', A[sub_idx['of'], sub_idx['the']], 1))
    # stability of neighbours across seeds: top-10 cosine neighbours of every word, seed s against seed 1
    def top10(U):
        S = U @ U.T
        np.fill_diagonal(S, -np.inf)
        return np.argsort(-S, axis=1, kind='stable')[:, :10]

    base = top10(Ws[0])
    stab = []
    for U in Ws[1:]:
        t = top10(U)
        stab.append(float(np.mean([len(set(x) & set(y)) for x, y in zip(base, t)])))
    print('   top-10 neighbours shared with seed 1 (of 10), over seeds 2 to 30:', mq('sgns_stab', stab, 2))

    print('  Explicit methods on the same 2,000 words:')
    OUT['explicit_sub'] = {}
    for k in (1, 5, 15):
        S = cts.sppmi(k)
        U, s, Vv = svd_factors(S, M_SUB)
        res = dict(sppmi_ws=bs.similarity_score(S, sub_idx, ws), sppmi_sl=bs.similarity_score(S, sub_idx, sl),
                   svd_half_ws=bs.similarity_score(U * np.sqrt(s), sub_idx, ws), svd_half_sl=bs.similarity_score(U * np.sqrt(s), sub_idx, sl),
                   svd_full_ws=bs.similarity_score(U * s, sub_idx, ws), svd_full_sl=bs.similarity_score(U * s, sub_idx, sl))
        OUT['explicit_sub'][k] = res
        print(f'   k = {k:2d}: SPPMI WS', show(f'sub_sppmi_ws_{k}', res['sppmi_ws']), 'SL', show(f'sub_sppmi_sl_{k}', res['sppmi_sl']),
              '| SVD U sqrt(S) WS', show(f'sub_svdh_ws_{k}', res['svd_half_ws']), 'SL', show(f'sub_svdh_sl_{k}', res['svd_half_sl']),
              '| SVD U S WS', show(f'sub_svdf_ws_{k}', res['svd_full_ws']), 'SL', show(f'sub_svdf_sl_{k}', res['svd_full_sl']),
              f' (nonzero cells {S.nnz:,})')
        if k == K:
            Xs = np.asarray(S.todense())
            Xv = (U * s) @ Vv.T
            print('   deviation from the optimum, %: SPPMI', show('sppmi_dev', 100 * deviation(Xs), 1), ' SVD', show('svd_dev', 100 * deviation(Xv), 1))
            f_svd = fit(Xv)
            print('   SVD fit: r', {k_: round(v, 3) for k_, v in f_svd.items()})
            show('svd_r_hi', f_svd['r_hi']), show('svd_r_mid', f_svd['r_mid']), show('svd_r_lo', f_svd['r_lo'])
            show('svd_unobs', f_svd['unobs_mean'], 2)
            show('sub_sppmi_nnz', S.nnz, 0)
    W1, C1 = bs.sgns_cached(cts, 1, m=M_SUB, k=K)
    U5, s5, _ = svd_factors(cts.sppmi(K), M_SUB)
    # how much the SVD's WordSim-353 score moves when the 81 pairs are resampled (1,000 resamples, seed 2026)
    brng = np.random.default_rng(2026)
    E5 = U5 * np.sqrt(s5)
    boot = []
    for _ in range(1000):
        pick = brng.integers(0, len(ws), len(ws))
        boot.append(bs.similarity_score(E5, sub_idx, [ws[i_] for i_ in pick]))
    print('  bootstrap standard deviation of the SVD WordSim-353 score:', show('boot_sd', float(np.std(boot)), 2))
    OUT['neighbours_sub'] = {}
    for w_ in ('monday', 'money', 'church', 'red'):
        res = {}
        for nm, E in (('sgns w', W1), ('sgns w+c', W1 + C1), ('svd', U5 * np.sqrt(s5))):
            nb = neighbours(E, V[:n], sub_idx, w_)
            res[nm] = nb
            print(f'   {nm:9s} neighbours of {w_} (count {corpus.freq[w_]}):', ', '.join(f'{x} {s_:.2f}' for x, s_ in nb))
            for x, s_ in nb:
                if f'{x} {s_:.2f}' not in page:
                    missing.append((nm + ' neighbour of ' + w_, f'{x} {s_:.2f}'))
        OUT['neighbours_sub'][w_] = res
    # one longer run of seed 1 (three times the steps), to see how far the 80-step runs are from converged
    Wl, Cl = bs.sgns_cached(cts, 1, m=M_SUB, k=K, steps=240)
    Xl = Wl.astype(np.float64) @ Cl.T.astype(np.float64)
    fl = fit(Xl)
    print('  seed 1 with 240 steps: deviation %', show('long_dev', 100 * deviation(Xl), 1), ' (80 steps:', show('seed1_dev', 100 * rows[0]['dev'], 1), ')',
          ' r(a>=10)', show('long_r_hi', fl['r_hi']), ' bias(a>=10)', show('long_bias_hi', fl['bias_hi'], 2),
          ' WS w', show('long_ws_w', bs.similarity_score(Wl, sub_idx, ws)), ' w+c', show('long_ws_wc', bs.similarity_score(Wl + Cl, sub_idx, ws)))
    assert rows[0]['seed'] == 1

    print('  seed 1 at 80 steps: WS w', show('seed1_ws_w', rows[0]['ws_w']), ' w+c', show('seed1_ws_wc', rows[0]['ws_wc']))
    # where the objective's gain between 80 and 240 steps of seed 1 came from, by count group
    X80 = W1.astype(np.float64) @ C1.T.astype(np.float64)

    def cellwise(X):
        return A * bs.log_sigmoid(X) + Bm * bs.log_sigmoid(-X)

    gain = cellwise(Xl) - cellwise(X80)
    parts = [float(gain[mask].sum()) for _, mask in bins] + [float(gain[~obs].sum())]
    print('  gain in the objective from 80 to 240 steps:', show('gain_total', float(gain.sum()), 0), ' a>=10', show('gain_hi', parts[0], 0),
          ' 1<=a<10', show('gain_mid', parts[1], 0), ' a<1', show('gain_lo', parts[2], 0), ' empty', show('gain_empty', parts[3], 0))
    assert abs(sum(parts) - float(gain.sum())) < 1e-6 and parts[0] < 0 < min(parts[1:])

    # agreement of the dot products between seeds, and neighbours after removing the freedom W -> W A
    def canonical(W_, C_):
        """U sqrt(S) of the SVD of X = W C^T: depends on X only (up to signs fixed below)."""
        Qw, Rw = np.linalg.qr(W_.astype(np.float64))
        Qc, Rc = np.linalg.qr(C_.astype(np.float64))
        U_, s_, _ = np.linalg.svd(Rw @ Rc.T)
        E = (Qw @ U_) * np.sqrt(s_)
        return E * np.sign(E[np.abs(E).argmax(0), np.arange(E.shape[1])])

    hi = bins[0][1]
    base_can = top10(bs.unit_rows(canonical(W1, C1)))
    assert float(np.abs(canonical(W1, C1) @ canonical(W1, C1).T - canonical(W1 * 2, C1 / 2) @ canonical(W1 * 2, C1 / 2).T).max()) < 1e-8
    c_all, c_obs, c_hi, can_ov = [], [], [], []
    for seed in SEEDS[1:]:
        Ws_, Cs_ = bs.sgns_cached(cts, seed, m=M_SUB, k=K)
        Xs_ = Ws_.astype(np.float64) @ Cs_.T.astype(np.float64)
        c_all.append(float(np.corrcoef(X80.ravel(), Xs_.ravel())[0, 1]))
        c_obs.append(float(np.corrcoef(X80[obs], Xs_[obs])[0, 1]))
        c_hi.append(float(np.corrcoef(X80[hi], Xs_[hi])[0, 1]))
        t_ = top10(bs.unit_rows(canonical(Ws_, Cs_)))
        can_ov.append(float(np.mean([len(set(x_) & set(y_)) for x_, y_ in zip(base_can, t_)])))
    print('  dot products of seed 1 against seeds 2 to 30, correlation: all cells', mq('xseed_all', c_all, 2), ' observed', mq('xseed_obs', c_obs, 2),
          ' a >= 10', mq('xseed_hi', c_hi, 2))
    print('  top-10 neighbours shared with seed 1 after the canonical form:', mq('canon_stab', can_ov, 2))

    # SPPMI's deviation under three readings of the definition in Levy and Goldberg (2014, section 5.1)
    outer = np.outer(cts.nw, cts.nc) / cts.D
    pmi_obs = np.log(A[obs] / outer[obs])
    readings = {}
    for k_ in (1, 5, 15):
        Bk = k_ * outer
        t_ = pmi_obs - math.log(k_)
        S_ = np.zeros_like(A)
        S_[obs] = np.maximum(t_, 0.0)
        opt_obs = float((A[obs] * bs.log_sigmoid(t_) + Bk[obs] * bs.log_sigmoid(-t_)).sum())      # reading A: the least upper bound
        ell_obs = float((A[obs] * bs.log_sigmoid(S_[obs]) + Bk[obs] * bs.log_sigmoid(-S_[obs])).sum())
        empty_cost = float(Bk[~obs].sum()) * math.log(0.5)                                         # empty cells valued 0
        readings[k_] = (100 * (ell_obs + empty_cost - opt_obs) / opt_obs,                           # A: empty cells -> -infinity in the optimum
                        100 * (ell_obs - opt_obs) / (opt_obs + empty_cost),                         # B: empty cells valued 0 in both
                        100 * (ell_obs - opt_obs) / opt_obs)                                        # C: empty cells left out of both
    OUT['sppmi_readings'] = {str(k_): v for k_, v in readings.items()}
    print('  SPPMI deviation, %, readings A, B, C:', {k_: [round(v, 2) for v in r_] for k_, r_ in readings.items()})
    assert abs(readings[K][0] - 100 * deviation(np.asarray(cts.sppmi(K).todense()))) < 1e-6
    for i_ in range(3):
        assert readings[1][i_] < readings[5][i_] < readings[15][i_]                                # grows with k in every reading
    share_empty = float(Bm[~obs].sum() / Bm.sum())
    floor = 100 * math.log(2) * float(Bm[~obs].sum()) / abs(opt)
    print('  shown:', show('readA_1', readings[1][0], 1), show('readA_15', readings[15][0], 1), show('readB_5', readings[5][1], 1),
          show('readC_5', readings[5][2], 1), ' share of the negative term on empty cells %', show('share_empty', 100 * share_empty, 0),
          ' floor %', show('sppmi_floor', floor, 0))
    assert floor < readings[K][0]

    # ------------------------------------------------------------ 4. full vocabulary
    print('\n4. Explicit methods on all 10,000 words, 100 dimensions')
    wsF, slF = bs.covered(bs.wordsim353(), idx), bs.covered(bs.simlex999(), idx)
    print('  pairs covered: WordSim-353', show('full_ws_pairs', len(wsF), 0), ' SimLex-999', show('full_sl_pairs', len(slF), 0))
    OUT['explicit_full'] = {}
    for k in (1, 5, 15):
        S = full.sppmi(k)
        U, s, Vv = svd_factors(S, 100)
        res = dict(sppmi_ws=bs.similarity_score(S, idx, wsF), sppmi_sl=bs.similarity_score(S, idx, slF),
                   svd_half_ws=bs.similarity_score(U * np.sqrt(s), idx, wsF), svd_half_sl=bs.similarity_score(U * np.sqrt(s), idx, slF),
                   svd_full_ws=bs.similarity_score(U * s, idx, wsF), svd_full_sl=bs.similarity_score(U * s, idx, slF))
        OUT['explicit_full'][k] = res
        print(f'   k = {k:2d}: SPPMI WS', show(f'full_sppmi_ws_{k}', res['sppmi_ws']), 'SL', show(f'full_sppmi_sl_{k}', res['sppmi_sl']),
              '| SVD U sqrt(S) WS', show(f'full_svdh_ws_{k}', res['svd_half_ws']), 'SL', show(f'full_svdh_sl_{k}', res['svd_half_sl']),
              '| SVD U S WS', show(f'full_svdf_ws_{k}', res['svd_full_ws']), 'SL', show(f'full_svdf_sl_{k}', res['svd_full_sl']),
              f' (nonzero cells {S.nnz:,})')
        if k == K:
            show('full_sppmi_nnz', S.nnz, 0)
    S = corpus.raw.sppmi(1)                                   # the natural-language-processing article
    U, s, Vv = svd_factors(S, 100)
    print('  raw counts, PPMI, U S (the natural-language-processing article): WS', show('nlp_ws', bs.similarity_score(U * s, idx, wsF)),
          'SL', show('nlp_sl', bs.similarity_score(U * s, idx, slF)))
    nb = neighbours(U * s, V, idx, 'monday')
    print('   its neighbours of monday:', ', '.join(f'{x} {s_:.2f}' for x, s_ in nb))
    assert [x for x, _ in nb] == ['friday', 'tuesday', 'wednesday', 'sunday', 'night']   # as that article reports

    # ------------------------------------------------------------ 5. worked problems
    print('\n5. Worked problems')
    w = np.array([1.0, 0.0])
    c = np.array([0.5, 0.5])
    cN = np.array([1.0, -1.0])
    lr = 0.1
    x, xN = float(w @ c), float(w @ cN)
    assert (x, xN) == (0.5, 1.0)
    sp, sn = float(bs.sigmoid(-x)), float(bs.sigmoid(xN))
    gw = sp * c - sn * cN
    w2, c2, cN2 = w + lr * gw, c + lr * sp * w, cN - lr * sn * w
    before = float(bs.log_sigmoid(x) + bs.log_sigmoid(-xN))
    after = float(bs.log_sigmoid(w2 @ c2) + bs.log_sigmoid(-(w2 @ cN2)))
    print('  P1: s(-0.5)', show('wp1_sp', sp, 4), 's(1)', show('wp1_sn', sn, 4), 'gradient w', show('wp1_gw0', gw[0], 4), show('wp1_gw1', gw[1], 4))
    print('      w', show('wp1_w0', w2[0], 4), show('wp1_w1', w2[1], 4), ' c', show('wp1_c0', c2[0], 4), show('wp1_c1', c2[1], 4),
          ' cN', show('wp1_n0', cN2[0], 4), show('wp1_n1', cN2[1], 4))
    print('      new dot products', show('wp1_x2', float(w2 @ c2), 4), show('wp1_xn2', float(w2 @ cN2), 4),
          ' objective', show('wp1_before', before, 4), '->', show('wp1_after', after, 4))
    assert after > before
    show('wp1_ls_x', float(bs.log_sigmoid(x)), 4)
    assert f'{-float(bs.log_sigmoid(-xN)):.4f}' == '1.3133' and '1.3133' in page
    # P2 uses section 2's three-word collection (probabilities as fractions)
    assert Fr(8 * 40, 14 * 14) == Fr(80, 49) and Fr(4 * 40, 14 * 14) == Fr(40, 49) and Fr(2 * 40, 14 * 12) == Fr(10, 21)
    assert Fr(2 * 40, 14 * 14) == Fr(20, 49) and Fr(4 * 40, 14 * 12) == Fr(20, 21) and Fr(6 * 40, 12 * 12) == Fr(5, 3)
    print('  P2: ln 2 =', show('ln2', math.log(2), 3))
    # P3: the constant matrix -ln k is a stationary point of the rank-one problem for any counts; evidence that it is the optimum
    from scipy.optimize import minimize
    prng = np.random.default_rng(2026)
    for Atest, ktest in ((A3, k3), (prng.integers(1, 50, (6, 6)).astype(float), 5)):
        nwt, nct, Dt = Atest.sum(1), Atest.sum(0), Atest.sum()
        Bt = ktest * np.outer(nwt, nct) / Dt
        X0 = np.full_like(Atest, -math.log(ktest))
        G0 = Atest * bs.sigmoid(-X0) - Bt * bs.sigmoid(X0)
        assert np.abs(G0.sum(1)).max() < 1e-10 and np.abs(G0.sum(0)).max() < 1e-10    # so G0 1 = 0 and G0^T 1 = 0
    B3 = k3 * np.outer(nw3, nw3) / D3

    def neg_obj(v):
        w_, c_ = v[:3], v[3:]
        X = np.outer(w_, c_)
        G = A3 * bs.sigmoid(-X) - B3 * bs.sigmoid(X)
        return -float((A3 * bs.log_sigmoid(X) + B3 * bs.log_sigmoid(-X)).sum()), -np.concatenate([G @ c_, G.T @ w_])

    finals, runs = [], []
    for scale in (0.1, 1.0, 3.0):
        for _ in range(100):
            r_ = minimize(neg_obj, prng.normal(scale=scale, size=6), jac=True, method='L-BFGS-B', options=dict(maxiter=5000, ftol=1e-15, gtol=1e-10))
            finals.append(-r_.fun)
            runs.append(r_)
    finals = np.array(finals)
    assert finals.max() < ob1 + 1e-8                                                  # no start does better than the constant matrix
    n_at = int((np.abs(finals - ob1) < 1e-6).sum())
    print('  P3: of 300 L-BFGS starts,', show('p3_starts_at', n_at, 0), 'end at the constant matrix; best objective', f'{finals.max():.6f}')
    # the starts that do not end at it: where they stopped and why (unfinished runs close to the constant matrix)
    out_X = []
    for r_ in (r_ for r_, f_ in zip(runs, finals) if abs(f_ - ob1) >= 1e-6):
        X_ = np.outer(r_.x[:3], r_.x[3:])
        gn = float(np.abs(r_.jac).max())
        # the same products with words and contexts rescaled to equal length (w t, c / t), and the optimizer restarted
        t_ = math.sqrt(np.linalg.norm(r_.x[3:]) / np.linalg.norm(r_.x[:3]))
        r2 = minimize(neg_obj, np.concatenate([r_.x[:3] * t_, r_.x[3:] / t_]), jac=True, method='L-BFGS-B',
                      options=dict(maxiter=5000, ftol=1e-15, gtol=1e-10))
        X2 = np.outer(r2.x[:3], r2.x[3:])
        print(f'      stopped at {-r_.fun:.4f} (constant {ob1:.4f}), word numbers {np.abs(r_.x[:3]).min():,.0f} to {np.abs(r_.x[:3]).max():,.0f} '
              f'in size, context numbers {np.abs(r_.x[3:]).min():.1e} to {np.abs(r_.x[3:]).max():.1e}, products {X_.min():.3f} to {X_.max():.3f}, '
              f'largest gradient {gn:.1e}, iterations {r_.nit}, message: {r_.message}; rebalanced and restarted: {-r2.fun:.6f}')
        assert 0 < ob1 + r_.fun < 0.1                                                 # a little below the constant's objective
        out_X.extend([X_.min(), X_.max()])
        assert np.abs(r_.x[:3]).min() > 1400 and np.abs(r_.x[3:]).max() < 5e-4      # "above 1,400", "below 0.0005"
        assert 'RELATIVE REDUCTION' in str(r_.message).upper()                        # stopped on the relative-reduction test
        assert abs(-r2.fun - ob1) < 1e-6 and np.abs(X2 + math.log(k3)).max() < 1e-3  # rebalanced, it reaches the constant matrix
    assert n_at == 298
    show('p3_out_lo', min(out_X), 2); show('p3_out_hi', max(out_X), 2)              # "between -0.83 and -0.52"
    def hess_ev(v0):
        H = np.empty((6, 6))
        for i_ in range(6):
            e_ = np.zeros(6)
            e_[i_] = 1e-5
            H[:, i_] = -(neg_obj(v0 + e_)[1] - neg_obj(v0 - e_)[1]) / 2e-5          # Hessian of the objective
        return np.sort(np.linalg.eigvalsh((H + H.T) / 2))

    # the point where every word has the number 1 and every context -ln 2
    ev = hess_ev(np.concatenate([np.ones(3), np.full(3, -math.log(k3))]))
    print('  P3: Hessian eigenvalues at w = 1, c = -ln 2:', np.round(ev, 3).tolist())
    assert abs(ev[-1]) < 1e-5 and ev[-2] < -0.1                                       # one zero (rescaling w, c), the rest negative
    show('p3_ev', ev[-2], 2)
    # other points of the same rescaling family (w = t, c = -ln 2 / t): the size changes, the signs do not
    for t_ in (0.5, math.sqrt(math.log(2)), 2.0, 4.0):
        ev_t = hess_ev(np.concatenate([np.full(3, t_), np.full(3, -math.log(k3) / t_)]))
        print(f'      at w = {t_:.3f}: largest nonzero eigenvalue {ev_t[-2]:.3f}')
        assert abs(ev_t[-1]) < 1e-5 and ev_t[-2] < -0.01
    show('p3_ev_w2', hess_ev(np.concatenate([np.full(3, 2.0), np.full(3, -math.log(k3) / 2)]))[-2], 2)
    # P4: weights of the factorization for two cells of the 2,000-word collection
    for (a_, b_), nm in ((('united', 'states'), 'us'), (('of', 'the'), 'ot')):
        i, j = sub_idx[a_], sub_idx[b_]
        print(f'  P4 ({a_}, {b_}): a', show(f'wp4_a_{nm}', A[i, j], 2), 'b', show(f'wp4_b_{nm}', Bm[i, j], 2),
              'weight ab/(a+b)', show(f'wp4_h_{nm}', hweight[i, j], 2), 'target', show(f'wp4_t_{nm}', target[i, j], 2))
    i, j = sub_idx['united'], sub_idx['states']
    a_, b_, xs_ = A[i, j], Bm[i, j], target[i, j]
    xm = round(float(np.percentile(col('us_x'), 50)), 2)

    def fcell(x_):
        return float(a_ * bs.log_sigmoid(x_) + b_ * bs.log_sigmoid(-x_))

    exact = fcell(xs_) - fcell(xm)
    quad = 0.5 * round(hweight[i, j], 2) * (round(xs_, 2) - xm) ** 2
    print('  P4 loss of (united, states) at', xm, ': exact', show('wp4_exact', exact, 2), 'quadratic', show('wp4_quad', quad, 2))
    assert exact < 1
    # P5: GloVe's weighting function
    def f(x_):
        return (x_ / 100) ** 0.75 if x_ < 100 else 1.0

    print('  P5: f(1)', show('glove_f1', f(1), 4), 'f(10)', show('glove_f10', f(10), 4), 'f(50)', show('glove_f50', f(50), 4), 'f(100) =', f(100), 'f(1000) =', f(1000))
    assert f(100) == 1.0 and f(1000) == 1.0

    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data' / 'word-embeddings.json').write_text(json.dumps(OUT, indent=1, sort_keys=True), encoding='utf-8')
    if missing:
        print('\nNOT ON THE PAGE:')
        for name, s_ in missing:
            print('  ', name, s_)
        raise SystemExit(1)
    print('\nall numbers shown on the page are the numbers computed here')


if __name__ == '__main__':
    main()
