"""nearest-neighbor-language-models: a kNN-LM (Khandelwal et al., 2020) on a small character-level GPT of the
language-models-from-scratch design, trained on tiny-shakespeare (knnlm.py), 30 seeds.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: PyTorch CPU).

    python nearest-neighbor-language-models.py --run A B   # seeds A..B-1: train, build the datastore, search;
                                                           # per-seed results cached in <temp>/knnlm-cache/ (about
                                                           # 4 to 6 minutes a seed on the loaded machine)
    python nearest-neighbor-language-models.py             # every number of the page from the cache (all 30 seeds
                                                           # must be there); writes data/nearest-neighbor-language-models.json

Per seed s (0..29): the GPT is trained with seed s (knnlm.CONFIG). The datastore holds one entry per
training position t (1,003,853 of them): key = the input of the last block's feedforward layer after its
LayerNorm at t (Khandelwal et al.'s best key), value = the character at t + 1. Evaluation positions: every 55th position of the validation text
(EVAL_STEP), 2,028 positions, the same for every seed. For each, the exact 1,024 nearest keys by squared
Euclidean distance are kept (distances and whether the value equals the true next character), for the full
datastore and for datastores made of the first 10% and 30% of the training text.

p_kNN(y) = sum over the k nearest of 1[v_i = y] exp(-d_i / T) / sum over the k nearest of exp(-d_i / T);
T = 1 is the paper's formula. p = lam p_kNN + (1 - lam) p_LM. Perplexity = exp(mean negative log-likelihood).
"""
import argparse
import json
import math
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import knnlm  # noqa: E402

SEEDS = range(30)
EVAL_STEP = 55
KMAX = 1024
FRACTIONS = (0.1, 0.3, 1.0)
LAMS = [Fraction(i, 20) for i in range(0, 20)]          # 0, 0.05, ..., 0.95
KS = (1, 4, 16, 64, 256, 1024)
TEMPS = (Fraction(1, 4), Fraction(1, 2), 1, 2, 4, 8, 16)
OUT = HERE / 'data' / 'nearest-neighbor-language-models.json'
# per-seed results that are checked on the page but not written to the JSON (so the JSON stays unchanged):
# whether every setting tried beats the model alone, and the split-half choice of the weight
EXTRA = {}
SLUG = 'nearest-neighbor-language-models'


def seed_file(seed):
    return knnlm.CACHE / f'run-{knnlm._path(seed, knnlm.CONFIG).stem}-step{EVAL_STEP}.npz'


def run_seed(seed):
    path = seed_file(seed)
    if path.exists():
        return
    t0 = time.time()
    chars, tr, va = knnlm.data()
    model = knnlm.train(seed)
    t1 = time.time()
    keys, _ = knnlm.hidden(model, tr, want_logp=False)                     # positions 0 .. len(tr) - 2
    values = tr[1:]
    # the model's own loss on the whole validation text
    _, lp_all = knnlm.hidden(model, va)
    val_nll_all = -float(np.mean(lp_all[np.arange(len(va) - 1), va[1:]], dtype=np.float64))
    pos = np.arange(0, len(va) - 1, EVAL_STEP)
    qk, lp = knnlm.hidden(model, va, pos)
    target = va[pos + 1]
    lp_target = lp[np.arange(len(pos)), target].astype(np.float64)
    t2 = time.time()
    out = {'pos': pos, 'target': target, 'lp_lm': lp_target, 'val_nll_all': val_nll_all,
           'lp_argmax': lp.argmax(1)}
    for f in FRACTIONS:
        n = int(round(len(keys) * f))
        D, I = knnlm.neighbors(keys[:n], qk, KMAX)
        out[f'D{f}'] = D
        out[f'M{f}'] = values[I] == target[:, None]
        if f == 1.0 and seed == 0:
            out['I1.0'] = I[:, :16]
            out['V1.0'] = values[I[:, :16]]
    t3 = time.time()
    knnlm.CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp.npz')
    np.savez_compressed(tmp, **out)
    tmp.replace(path)
    print(f'seed {seed}: train {t1 - t0:.0f} s, forward passes {t2 - t1:.0f} s, search {t3 - t2:.0f} s; '
          f'val loss (all positions) {val_nll_all:.4f}', flush=True)


def p_knn(D, Mt, k, T):
    """p_kNN of the true next character from the k nearest (float64, exact softmax with the max subtracted)."""
    d = D[:, :k].astype(np.float64) / float(T)
    w = np.exp(-(d - d[:, :1]))
    return (w * Mt[:, :k]).sum(1) / w.sum(1)


def nll(lp_lm, pk, lam):
    lam = float(lam)
    p = lam * pk + (1 - lam) * np.exp(lp_lm)
    return -math.fsum(np.log(p).tolist()) / len(p)


def worked(chk):
    """The worked problems: small exact cases (floats only where exp() is needed, rounded half up)."""
    # Problem 1: four neighbors, values e, e, a, e at squared distances 1, 1.5, 2, 4; LM P(e) = 0.3, P(a) = 0.05
    d = [1.0, 1.5, 2.0, 4.0]
    v = ['e', 'e', 'a', 'e']
    w = [math.exp(-x) for x in d]
    Z = math.fsum(w)
    pe = math.fsum(wi for wi, vi in zip(w, v) if vi == 'e') / Z
    pa = 1 - pe
    for x, s in zip(w, ('0.3679', '0.2231', '0.1353', '0.0183')):
        chk(x, s, 'P1 weight')
    chk(Z, '0.7447', 'P1 sum')
    chk(pe, '0.8183', 'P1 P(e)')
    chk(pa, '0.1817', 'P1 P(a)')
    chk(0.25 * pe + 0.75 * 0.3, '0.4296', 'P1 mix e')
    chk(0.25 * pa + 0.75 * 0.05, '0.0829', 'P1 mix a')
    chk(-math.log(0.3), '1.204', 'P1 loss LM')
    chk(-math.log(0.25 * pe + 0.75 * 0.3), '0.845', 'P1 loss mix')
    chk(-math.log(0.05), '2.996', 'P1 loss LM a')
    chk(-math.log(0.25 * pa + 0.75 * 0.05), '2.490', 'P1 loss mix a')
    # Problem 4: temperature limits and T = 4, T = 0.5 on the same neighbors
    w4 = [math.exp(-x / 4) for x in d]
    chk(math.fsum(w4), '2.4405', 'P4 sum T=4')
    chk(math.fsum(wi for wi, vi in zip(w4, v) if vi == 'e') / math.fsum(w4), '0.7515', 'P4 T=4')
    w05 = [math.exp(-x / 0.5) for x in d]
    chk(math.fsum(wi for wi, vi in zip(w05, v) if vi == 'e') / math.fsum(w05), '0.9101', 'P4 T=0.5')
    # Problem 2: a = (0.9, 0), b = (0.3, 0.5): the optimum is exactly 1/4
    from fractions import Fraction as Fr
    a, b = (Fr(9, 10), Fr(0)), (Fr(3, 10), Fr(1, 2))
    lam = Fr(1, 4)
    slope = -sum((ai - bi) / (bi + lam * (ai - bi)) for ai, bi in zip(a, b)) / 2
    assert slope == 0
    assert sum(ai / bi for ai, bi in zip(a, b)) / 2 == Fr(3, 2)
    L = -(math.log(0.3 + 0.25 * 0.6) + math.log(0.5 - 0.25 * 0.5)) / 2
    chk(L, '0.8897', 'P2 loss at 1/4')
    chk(math.exp(L), '2.434', 'P2 ppl at 1/4')
    L0 = -(math.log(0.3) + math.log(0.5)) / 2
    chk(L0, '0.9486', 'P2 loss at 0')
    chk(math.exp(L0), '2.582', 'P2 ppl at 0')
    # Problem 3: sizes
    chars, tr, va = knnlm.data()
    nkeys = len(tr) - 1
    assert nkeys == 1_003_853 and len(va) - 1 == 111_539
    chk(nkeys * 64 * 4 / 1e6, '257.0', 'P3 MB')
    chk(103e6 * 1024 * 4 / 1e9, '421.9', 'P3 WT103 GB')
    chk(103e6 * 64 / 1e9, '6.592', 'P3 WT103 PQ GB')
    chk(nkeys * 64 / 1e6, '64.2', 'P3 madds per char (millions)')
    chk(nkeys * 64 * (len(va) - 1) / 1e12, '7.166', 'P3 total madds (trillions)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', nargs=2, type=int)
    args = ap.parse_args()
    if args.run:
        for s in range(*args.run):
            run_seed(s)
        return
    import os
    seeds = [s for s in SEEDS if seed_file(s).exists()] if os.environ.get('KNN_PARTIAL') else list(SEEDS)
    missing = [s for s in seeds if not seed_file(s).exists()]
    if missing:
        raise SystemExit(f'seeds not run yet: {missing}')
    runs = [dict(np.load(seed_file(s))) for s in seeds]
    print('seeds', len(seeds), 'evaluation positions', len(runs[0]['pos']))
    res = {'config': knnlm.CONFIG, 'eval_step': EVAL_STEP, 'n_eval': int(len(runs[0]['pos'])), 'seeds': {}}
    chars, tr, va = knnlm.data()
    text_tr = ''.join(chars[i] for i in tr)
    text_va = ''.join(chars[i] for i in va)
    pos = runs[0]['pos']
    # position classes: inside a speaker line (a line that ends with ':'), and verbatim continuation
    # the target is the character at t + 1; it is in a speaker line if its line (without the newline) ends
    # with ':' and the target is one of that line's characters
    def in_speaker_line(tt):
        if text_va[tt] == '\n':
            return False
        a = text_va.rfind('\n', 0, tt) + 1
        b = text_va.find('\n', tt)
        return text_va[a:b if b >= 0 else None].endswith(':')
    speaker = np.array([in_speaker_line(int(t) + 1) for t in pos])
    # longest string ending at the target (context characters then the target) that occurs in the training
    # text; it is monotone in the length, so a binary search finds it
    def match_len(t):
        end = int(t) + 2
        lo, hi = 0, min(end, 64)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if text_va[end - mid:end] in text_tr:
                lo = mid
            else:
                hi = mid - 1
        return lo
    mlen = np.array([match_len(t) for t in pos])
    bins = [('m1-6', mlen <= 6), ('m7-9', (mlen >= 7) & (mlen <= 9)), ('m10-12', (mlen >= 10) & (mlen <= 12)),
            ('m13+', mlen >= 13)]
    seen = mlen >= 17
    res['classes'] = {'speaker': int(speaker.sum()), 'seen17': int(seen.sum()),
                      **{n: int(m.sum()) for n, m in bins},
                      'mlen_median': float(np.median(mlen))}
    for s, r in zip(seeds, runs):
        lp = r['lp_lm']
        row = {'val_nll_all': float(r['val_nll_all']), 'nll_lm': -math.fsum(lp.tolist()) / len(lp)}
        # typical gaps among the neighbors, and how many neighbors carry the weight at T = 1, 1/2 and 2
        D = r['D1.0'].astype(np.float64)
        row['gap2'] = float(np.median(D[:, 1] - D[:, 0]))
        row['gap8'] = float(np.median(D[:, 7] - D[:, 0]))
        row['gap_ge_8.65'] = int((D[:, 1] - D[:, 0] >= 8.65).sum())
        for T in (1, 0.5, 2):
            w = np.exp(-(D - D[:, :1]) / T)
            w = w / w.sum(1, keepdims=True)
            ent = -(w * np.log(np.where(w > 0, w, 1))).sum(1)
            row[f'eff_T{T}'] = float(np.median(np.exp(ent)))
        curves, best = {}, {}
        extra = EXTRA.setdefault(str(s), {'settings': 0, 'all_below': True, 'all_lam_pos': True})
        for f in FRACTIONS:
            for k in KS:
                for T in TEMPS:
                    pk = p_knn(r[f'D{f}'], r[f'M{f}'], k, T)
                    c = [nll(lp, pk, lam) for lam in LAMS]
                    curves[f'{f}|{k}|{T}'] = c
                    extra['settings'] += 1
                    extra['all_below'] &= min(c) < c[0]
                    extra['all_lam_pos'] &= int(np.argmin(c)) > 0
                    if f == 1.0 and k == KMAX and T == 1:
                        a, b = pk, np.exp(lp.astype(np.float64))
                        row['mean_ratio'] = math.fsum((a / b).tolist()) / len(a)
                        row['zero_knn'] = int((a == 0).sum())
                        j = int(np.argmin(c))
                        lam = float(LAMS[j])
                        mix = -np.log(lam * a + (1 - lam) * b)
                        # split-half choice of the weight: chosen on the even-numbered evaluation positions and
                        # scored on the odd-numbered, and the reverse; pooled over both halves
                        Lm = np.array([-np.log(float(l) * a + (1 - float(l)) * b) for l in LAMS])
                        idx = np.arange(Lm.shape[1])
                        held = 0.0
                        for tr_, te_ in ((idx % 2 == 0, idx % 2 == 1), (idx % 2 == 1, idx % 2 == 0)):
                            jj_ = int(np.argmin(Lm[:, tr_].mean(1)))
                            held += math.fsum(Lm[jj_, te_].tolist())
                        extra['split_half_ppl'] = math.exp(held / Lm.shape[1])
                        extra['in_sample_ppl'] = math.exp(min(c))
                        row['by_class'] = {name: [-math.fsum(lp[m].tolist()) / m.sum(),
                                                  math.fsum(mix[m].tolist()) / m.sum()]
                                           for name, m in (('speaker', speaker), ('other', ~speaker),
                                                           ('seen17', seen), ('unseen17', ~seen), *bins)}
        keep = {'1.0|1|1', '1.0|1|1/4', '1.0|1|16', '1.0|4|1', '1.0|16|1', '1.0|64|1', '1.0|256|1', '1.0|1024|1',
                '1.0|1024|1/2', '1.0|1024|1/4', '1.0|1024|2', '1.0|1024|4', '1.0|1024|8', '1.0|1024|16',
                '0.1|1024|1', '0.3|1024|1', '0.1|1024|4', '0.3|1024|4'}
        row['curves'] = {k: [round(x, 6) for x in v] for k, v in curves.items() if k in keep}
        res['seeds'][str(s)] = row
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, default=str), encoding='utf-8')
    report(res, runs[0], text_tr, text_va)
    if len(seeds) == len(SEEDS):
        page(res, runs[0], text_tr, text_va)


def page(res, r0, text_tr, text_va):
    """Every number on the page: computed here and found on the page (siteruns.Checks)."""
    sys.path.insert(0, str(HERE.parents[0] / 'dense'))
    import siteruns
    chk = siteruns.Checks()
    S = res['seeds']
    seeds = sorted(S, key=int)

    def q(xs):
        return np.percentile(np.asarray(xs, dtype=float), [50, 25, 75])

    def mq(xs, places, what, quartiles=True):
        m, a, b = q(xs)
        chk(m, siteruns.half_up(m, places), what)
        if quartiles:
            chk(a, siteruns.half_up(a, places), what + ' q1')
            chk(b, siteruns.half_up(b, places), what + ' q3')
        return siteruns.half_up(m, places), siteruns.half_up(a, places), siteruns.half_up(b, places)

    # the model
    model = knnlm.GPT(65, **knnlm.CONFIG)
    n_params = sum(p.numel() for p in model.parameters())
    assert n_params == 110_145
    chk.text('110,145')
    chars, tr, va = knnlm.data()
    assert len(chars) == 65 and len(tr) == 1_003_854 and len(va) == 111_540 and res['n_eval'] == 2028
    for s in ('1,003,854', '111,540', '1,003,853', '2,028', '111,539'):
        chk.text(s)
    print('val loss', mq([S[s]['val_nll_all'] for s in seeds], 3, 'val loss all'))
    print('val ppl', mq([math.exp(S[s]['val_nll_all']) for s in seeds], 2, 'val ppl all'))
    print('eval ppl', mq([math.exp(S[s]['nll_lm']) for s in seeds], 2, 'eval ppl'))
    lam_of = lambda key, s: float(LAMS[int(np.argmin(S[s]['curves'][key]))])  # noqa: E731
    table = {}
    for key in ('1.0|1|1', '1.0|4|1', '1.0|16|1', '1.0|64|1', '1.0|256|1', '1.0|1024|1', '1.0|1024|1/2',
                '1.0|1024|1/4', '1.0|1024|2', '1.0|1024|4', '0.1|1024|1', '0.3|1024|1'):
        ppl = mq([math.exp(min(S[s]['curves'][key])) for s in seeds], 2, key)
        lam = q([lam_of(key, s) for s in seeds])
        table[key] = (ppl, lam)
        print(key, ppl, lam)
    # medians of the best weight shown on the page
    assert table['1.0|1024|1'][1][0] == 0.65 and table['1.0|1024|1/2'][1][0] == 0.55
    assert table['0.1|1024|1'][1][0] == 0.15 and table['0.3|1024|1'][1][0] == 0.30
    assert table['1.0|1|1'][1][0] == 0.15 and table['1.0|1024|4'][1][0] == 0.80
    shown = {'1.0|4|1': 0.30, '1.0|16|1': 0.45, '1.0|64|1': 0.60, '1.0|256|1': 0.60, '1.0|1024|1/4': 0.40,
             '1.0|1024|2': 0.70}
    for key, lam in shown.items():
        assert abs(table[key][1][0] - lam) < 1e-12, key
    assert table['1.0|1024|1'][1][1] == 0.6125
    # with one neighbor the temperature cannot matter
    assert all(S[s]['curves']['1.0|1|1/4'] == S[s]['curves']['1.0|1|16'] for s in seeds)
    assert (int(round(1_003_853 * 0.1)), int(round(1_003_853 * 0.3))) == (100_385, 301_156)
    chk.text('100,385')
    chk.text('301,156')
    # the eight nearest neighbors of the example (seed 0)
    want = [('0.279', 'more than any other.\n\nKATHARIN', 'A'), ('8.947', 'But hear you.\n\nBARNARDIN', 'E'),
            ('9.140', 'and it shall be so.\n\nCOMIN', 'I'), ('9.178', "back'd with France.\n\nHASTIN", 'G'),
            ('9.333', 'men are best inclined.\n\nCOMIN', 'I'), ('9.437', "I'll ha' thee burnt.\n\nPAULIN", 'A'),
            ('9.491', "'Why to me?'\n\nPAULIN", 'A'), ('9.544', 'What news? what news?\n\nCOMIN', 'I')]
    jj = int(np.nonzero(r0['pos'] == 60335)[0][0])
    for (dist, ctx, val), i, d in zip(want, r0['I1.0'][jj][:8], r0['D1.0'][jj][:8]):
        chk(float(d), dist, 'neighbor distance')
        assert text_tr[i - len(ctx) + 1:i + 1] == ctx and text_tr[i + 1] == val, (ctx, val)
    print('typical gaps', [mq([S[s][k] for s in seeds], 3, k, False) for k in ('gap2',)],
          mq([S[s]['gap8'] for s in seeds], 2, 'gap8', False), mq([S[s]['eff_T1'] for s in seeds], 0, 'eff T=1', False),
          'eff T=1/2', np.median([S[s]['eff_T0.5'] for s in seeds]), 'eff T=2', np.median([S[s]['eff_T2'] for s in seeds]),
          'gap>=8.65 positions (median)', np.median([S[s]['gap_ge_8.65'] for s in seeds]))
    chk(float(np.median([S[s]['eff_T0.5'] for s in seeds])), '30', 'eff T=1/2')
    chk(float(np.median([S[s]['eff_T2'] for s in seeds])), '184', 'eff T=2')
    assert np.median([S[s]['gap_ge_8.65'] for s in seeds]) == 1
    gap = float(r0['D1.0'][jj][1] - r0['D1.0'][jj][0])
    chk(gap, '8.7', 'gap exponent')
    chk(float(r0['D1.0'][jj][7] - r0['D1.0'][jj][0]), '9.3', 'largest gap among the eight')
    assert all(float(r0['D1.0'][jj][i] - r0['D1.0'][jj][0]) >= 8.65 for i in range(1, 8))
    # the median curve (figure) and its minimum
    curve = np.median([S[s]['curves']['1.0|1024|1'] for s in seeds], axis=0)
    chk(math.exp(curve[int(np.argmin(curve))]), '6.38', 'median curve min')
    chk(math.exp(curve[5]), '6.73', 'curve at 0.25')
    # Proposition 2 on the data: the mean ratio exceeds 1 for every seed, and the best weight is positive
    ratios = [S[s]['mean_ratio'] for s in seeds]
    assert min(ratios) > 1 and all(lam_of('1.0|1024|1', s) > 0 for s in seeds)
    mq(ratios, 2, 'mean ratio')
    print('zero', mq([S[s]['zero_knn'] for s in seeds], 0, 'zero kNN'))
    # classes
    cl = res['classes']
    for k in ('speaker', 'm1-6', 'm7-9', 'm10-12', 'm13+'):
        chk.text(f'{cl[k]:,}')
    assert cl['mlen_median'] == 8.0
    for c in ('m1-6', 'm7-9', 'm10-12', 'm13+', 'speaker', 'other'):
        print(c, mq([S[s]['by_class'][c][0] for s in seeds], 3, c + ' LM', False),
              mq([S[s]['by_class'][c][1] for s in seeds], 3, c + ' kNN-LM', False))
    # the example, seed 0: position 60335 of the validation text
    j = int(np.nonzero(r0['pos'] == 60335)[0][0])
    assert text_va[60328:60336] == 'KATHARIN' and text_va[60336] == 'A'
    a = float(p_knn(r0['D1.0'], r0['M1.0'], KMAX, 1)[j])
    b = math.exp(float(r0['lp_lm'][j]))
    lam0 = lam_of('1.0|1024|1', '0')
    chk(lam0, '0.65', 'seed 0 lambda')
    chk(b, '0.0091', 'example P_LM')
    chk(a, '0.9993', 'example P_kNN')
    chk(float(r0['D1.0'][j][0]), '0.279', 'example d1')
    chk(float(r0['D1.0'][j][1]), '8.947', 'example d2')
    mix = lam0 * a + (1 - lam0) * b
    chk(mix, '0.6527', 'example mix')
    chk(-math.log(b), '4.70', 'example loss LM')
    chk(-math.log(mix), '0.427', 'example loss mix')
    i0 = int(r0['I1.0'][j][0])
    assert text_tr[i0 - 7:i0 + 2] == 'KATHARINA'
    # Padua and Prospero
    j2 = int(np.nonzero(r0['pos'] == 44165)[0][0])
    chk(math.exp(float(r0['lp_lm'][j2])), '0.0063', 'Padua P_LM')
    chk(float(p_knn(r0['D1.0'], r0['M1.0'], KMAX, 1)[j2]), '0.9890', 'Padua P_kNN')
    assert text_va[44152:44166] == 'To come to Pad' and 'To see fair Padua' in text_tr
    j3 = int(np.nonzero(r0['pos'] == 91135)[0][0])
    assert text_va[91132:91138] == 'PROSPE' and 'PROSPERO' not in text_tr
    assert p_knn(r0['D1.0'], r0['M1.0'], KMAX, 1)[j3] == 0
    worked(chk)
    extra_checks(chk, S, seeds, r0, text_tr)
    chk.done(SLUG)


def extra_checks(chk, S, seeds, r0, text_tr):
    """Paired tests over the seeds, the split-half choice of the weight, every setting against the model alone,
    and the nearest neighbor of the Pad example (added after the first version of the page)."""
    from scipy import stats

    def best(key):
        return [math.exp(min(S[s]['curves'][key])) for s in seeds]

    def paired(a, b):
        d = [y - x for x, y in zip(a, b)]
        n = len(d)
        m = math.fsum(d) / n
        sd = math.sqrt(math.fsum((x - m) ** 2 for x in d) / (n - 1))
        t = m / (sd / math.sqrt(n))
        return m, t, 2 * stats.t.sf(abs(t), n - 1), sum(x < 0 for x in d), sum(x > 0 for x in d)

    # T = 1/2 against T = 1 (k = 1,024, full datastore)
    m, t, p, lower, higher = paired(best('1.0|1024|1'), best('1.0|1024|1/2'))
    print(f'T=1/2 vs T=1: mean difference {m:.5f}, t {t:.3f}, p {p:.3g}, T=1/2 lower for {lower} seeds, higher for {higher}')
    assert lower == 26 and higher == 4 and p < 0.001
    chk(-m, '0.040', 'T=1/2 mean gain')
    chk.text('26 of the 30 seeds')
    chk.text('$p < 0.001$')
    # k = 256 against k = 1,024 (T = 1)
    m, t, p, lower, higher = paired(best('1.0|1024|1'), best('1.0|256|1'))
    print(f'k=256 vs k=1024: mean difference {m:.5f}, t {t:.3f}, p {p:.4f}, 1,024 lower for {higher} seeds, higher for {lower}')
    assert higher == 17 and lower == 13
    chk.text('17 of the 30 seeds')
    chk(p, '0.09', 'k=256 vs 1,024 p')
    # the split-half choice of the weight
    sh = [EXTRA[s]['split_half_ppl'] for s in seeds]
    ins = [EXTRA[s]['in_sample_ppl'] for s in seeds]
    inc = [x - y for x, y in zip(sh, ins)]
    print(f'split-half weight: median perplexity {np.median(sh):.4f} (in-sample {np.median(ins):.4f}), '
          f'largest increase {max(inc):.5f}, smallest {min(inc):.5f}')
    chk(float(np.median(sh)), '6.38', 'split-half median')
    assert max(inc) < 0.007 and min(inc) > -1e-9
    chk.text('as much as 0.007')
    # every setting tried, every seed: below the model alone, with a positive best weight
    n_set = {EXTRA[s]['settings'] for s in seeds}
    assert n_set == {len(FRACTIONS) * len(KS) * len(TEMPS)} == {126}
    assert all(EXTRA[s]['all_below'] and EXTRA[s]['all_lam_pos'] for s in seeds)
    print(f'every one of the 126 settings tried is below the model alone, with a positive best weight, for all {len(seeds)} seeds')
    chk.text('at every setting tried')
    chk.text('at every setting in the tables below')
    # the Pad example (seed 0, position 44165): the nearest training context and the gap to the next
    j2 = int(np.nonzero(r0['pos'] == 44165)[0][0])
    i0 = int(r0['I1.0'][j2][0])
    assert text_tr[i0 - 14:i0 + 1] == 'To see fair Pad' and text_tr[i0 + 1] == 'u'
    d1, d2 = float(r0['D1.0'][j2][0]), float(r0['D1.0'][j2][1])
    print(f'Pad: nearest {d1:.3f} ({text_tr[i0 - 14:i0 + 1]!r} -> {text_tr[i0 + 1]!r}), next {d2:.3f}')
    assert d2 - d1 >= 5
    chk(d1, '1.826', 'Pad nearest')
    chk(d2, '7.461', 'Pad second')
    # the figure: each median curve (10%, 30%, all of the training text; k = 1,024, T = 1) has one minimum
    for f in ('0.1', '0.3', '1.0'):
        med = np.median([S[s]['curves'][f'{f}|1024|1'] for s in seeds], axis=0)
        sg = np.sign(np.diff(med))
        assert (np.diff(sg) != 0).sum() == 1 and sg[0] < 0, f


def report(res, r0, text_tr, text_va):
    S = res['seeds']
    seeds = list(S)

    def mq(xs):
        q1, m, q3 = np.percentile(np.asarray(xs, dtype=float), [25, 50, 75])
        return f'{m:.4f} ({q1:.4f}-{q3:.4f})'
    print('LM val loss all positions', mq([S[s]['val_nll_all'] for s in seeds]),
          'ppl', mq([math.exp(S[s]['val_nll_all']) for s in seeds]))
    print('LM nll on eval positions', mq([S[s]['nll_lm'] for s in seeds]),
          'ppl', mq([math.exp(S[s]['nll_lm']) for s in seeds]))
    print('classes', res['classes'])
    for f in FRACTIONS:
        for k in KS:
            for T in TEMPS:
                key = f'{f}|{k}|{T}'
                if key not in S[seeds[0]]['curves']:
                    continue
                bestv = [min(S[s]['curves'][key]) for s in seeds]
                bestl = [float(LAMS[int(np.argmin(S[s]['curves'][key]))]) for s in seeds]
                print(f'  f={f} k={k:5} T={str(T):4} best ppl {mq([math.exp(v) for v in bestv])}  lam {mq(bestl)}')
    print('mean ratio a/b at k=1024,T=1', mq([S[s]['mean_ratio'] for s in seeds]),
          'zero kNN', mq([S[s]['zero_knn'] for s in seeds]))
    for c in ('speaker', 'other', 'seen17', 'unseen17', 'm1-6', 'm7-9', 'm10-12', 'm13+'):
        print(' class', c, 'LM', mq([S[s]['by_class'][c][0] for s in seeds]),
              'kNN-LM', mq([S[s]['by_class'][c][1] for s in seeds]))
    # seed 0: the positions where the neighbors gain most, with their nearest training contexts
    if '0' in S:
        a = p_knn(r0['D1.0'], r0['M1.0'], KMAX, 1)
        b = np.exp(r0['lp_lm'].astype(np.float64))
        lam = 0.25
        gain = np.log(lam * a + (1 - lam) * b) - np.log(b)
        for j in list(np.argsort(-gain, kind='stable')[:6]) + [int(np.argmin(gain))]:
            t = int(r0['pos'][j])
            print(f'\n pos {t} gain {gain[j]:.3f} P_LM {b[j]:.4f} P_kNN {a[j]:.4f} target {text_va[t + 1]!r} '
                  f'context {text_va[max(0, t - 40):t + 1]!r}')
            for i, d, v in zip(r0['I1.0'][j][:8], r0['D1.0'][j][:8], r0['V1.0'][j][:8]):
                print(f'    d {d:.3f} value {text_tr[i + 1]!r} train context {text_tr[max(0, i - 30):i + 1]!r}')
    curve = np.median([S[s]['curves']['1.0|1024|1'] for s in seeds], axis=0)
    print('median curve k=1024 T=1:', ' '.join(f'{float(l):.2f}:{math.exp(v):.3f}' for l, v in zip(LAMS, curve)))


if __name__ == '__main__':
    main()
