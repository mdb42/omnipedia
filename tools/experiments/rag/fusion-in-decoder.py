"""Numbers for the library article `fusion-in-decoder` (Fusion-in-Decoder and Reading Many Passages).

Standard library only; runs under the system Python (3.13) or the repository's .venv (3.11) with identical output.
No model is run. Integer arithmetic for every cost count; exact fractions for the distillation example; one small
floating-point check of the order-invariance proposition (seed 20261118), compared with a tolerance.

What it computes, each value shown on the page asserted against the page:
  1. multiply-adds of a T5 encoder reading k passages separately (FiD) and as one concatenated input, for T5-Base
     and T5-Large shapes (Raffel et al. 2020) and FiD's input length of 250 word pieces;
  2. the decoder's multiply-adds for a short answer, and its share of the total, compared with the 86/14 split
     that de Jong et al. (2023, Figure 1) report;
  3. the attention-matrix sizes and the bytes of cross-attention keys and values a decoder step must read;
  4. operational intensity (multiply-adds per number read) of cross-attention and of the feed-forward layer;
  5. a numerical check that FiD's cross-attention ignores the order of the passages and counts a duplicated one
     twice;
  6. arithmetic on published results (FiD, FiD-KD, Atlas) and the likelihood-distillation (LDist) target on the RAG
     page's running example.
Writes data/fusion-in-decoder.json.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qaeval as Q  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'fusion-in-decoder.md')
OUT = os.path.join(HERE, 'data', 'fusion-in-decoder.json')

# Shapes from Raffel et al. (2020): Base section 3.1.1, Large section 3.7. Each has l blocks in the encoder and l in
# the decoder.
BASE = dict(m=768, ff=3072, l=12, h=12)
LARGE = dict(m=1024, ff=4096, l=24, h=16)
L = 250        # FiD truncates each question + passage input to 250 word pieces (Izacard and Grave 2021, section 4)


def enc_block(n, m, ff):
    """Multiply-adds of one encoder block on n positions: 4nm^2 projections, n^2 m scores + n^2 m weighted sums,
    2 n m ff feed-forward (the counting of the Cross-Encoder Re-ranking page)."""
    return 4 * n * m * m + 2 * n * n * m + 2 * n * m * ff


def encoder_fid(k, cfg):
    return cfg['l'] * k * enc_block(L, cfg['m'], cfg['ff'])


def encoder_concat(k, cfg):
    return cfg['l'] * enc_block(k * L, cfg['m'], cfg['ff'])


def decoder(n, T, cfg):
    """Multiply-adds of the decoder generating T tokens while cross-attending to n encoder outputs.
    Per block: cross-attention keys and values of the n encoder outputs, 2 n m^2 (once per input);
    per step t: self-attention projections 4m^2, self-attention over t positions 2tm, cross-attention query and
    output projections 2m^2, cross-attention scores and weighted sum over n positions 2nm, feed-forward 2 m ff."""
    m, ff = cfg['m'], cfg['ff']
    per_block = 2 * n * m * m + sum(4 * m * m + 2 * t * m + 2 * m * m + 2 * n * m + 2 * m * ff for t in range(1, T + 1))
    return cfg['l'] * per_block


def cross_attend(u, K, V):
    s = [sum(a * b for a, b in zip(u, kr)) for kr in K]
    mx = max(s)
    w = [math.exp(x - mx) for x in s]
    z = math.fsum(w)
    return [math.fsum(wi * vr[d] for wi, vr in zip(w, V)) / z for d in range(len(V[0]))]


def main():
    page = Q.Page(PAGE)
    chk, has = page.chk, page.has
    res = {}

    # ---- 1. encoder cost ---------------------------------------------------------------------------------------
    b = BASE
    blk = enc_block(L, b['m'], b['ff'])
    assert blk == 12 * L * b['m'] ** 2 + 2 * L * L * b['m'] == 1_865_472_000
    has('1{,}865{,}472{,}000')
    rows = {}
    for k in (1, 10, 25, 50, 100):
        f, c = encoder_fid(k, b), encoder_concat(k, b)
        assert c - f == b['l'] * 2 * k * (k - 1) * L * L * b['m']        # the identity proved on the page
        rows[k] = (f, c, Fr(c, f))
        print(f'base k={k:3}: FiD {f:.4e}  concat {c:.4e}  ratio {c / f:.2f}')
    chk(Fr(rows[100][0], 10 ** 12), '2.24')
    chk(Fr(rows[100][1], 10 ** 12), '13.64')
    chk(rows[10][2], '1.46')
    chk(rows[25][2], '2.24')
    chk(rows[50][2], '3.52')
    chk(rows[100][2], '6.09')
    chk(Fr(rows[10][0], 10 ** 12), '0.22')
    chk(Fr(rows[10][1], 10 ** 12), '0.33')
    chk(Fr(rows[25][0], 10 ** 12), '0.56')
    chk(Fr(rows[25][1], 10 ** 12), '1.25')
    chk(Fr(rows[50][0], 10 ** 12), '1.12')
    chk(Fr(rows[50][1], 10 ** 12), '3.94')
    # attention share inside one FiD block and inside the concatenated block at k = 100
    chk(Fr(100 * 2 * L * L * b['m'], blk), '5.1')
    big = enc_block(100 * L, b['m'], b['ff'])
    chk(Fr(100 * 2 * (100 * L) ** 2 * b['m'], big), '84.4')
    # large
    lg = LARGE
    fl, cl = encoder_fid(100, lg), encoder_concat(100, lg)
    chk(Fr(fl, 10 ** 12), '7.86')
    chk(Fr(cl, 10 ** 12), '38.27')
    chk(Fr(cl, fl), '4.87')
    # attention matrices: entries per head per block
    chk(100 * L * L, '6{,}250{,}000')
    chk((100 * L) ** 2, '625{,}000{,}000')
    res['encoder_base'] = {k: [v[0], v[1]] for k, v in rows.items()}

    # ---- 2. decoder cost and the encoder/decoder split -----------------------------------------------------------
    T = 10
    n = 100 * L
    dec = decoder(n, T, b)
    kv = b['l'] * 2 * n * b['m'] ** 2
    chk(Fr(dec, 10 ** 12), '0.359')
    chk(Fr(kv, 10 ** 12), '0.354')
    chk(Fr(100 * kv, dec), '98.4')
    enc = rows[100][0]
    chk(Fr(100 * dec, enc + dec), '13.8')
    chk(Fr(dec, enc), '0.161')
    # de Jong et al.'s setting: 40 passages
    enc40, dec40 = encoder_fid(40, b), decoder(40 * L, T, b)
    # de Jong et al.'s own setting (section 5): 40 passages of 256 tokens, 32 output tokens; T5-Base sizes
    enc_dj = b['l'] * 40 * enc_block(256, b['m'], b['ff'])
    dec_dj = decoder(40 * 256, 32, b)
    chk(Fr(enc_dj, 10 ** 11), '9.18')
    chk(Fr(dec_dj, 10 ** 11), '1.54')
    chk(Fr(100 * dec_dj, enc_dj + dec_dj), '14.4')
    enc_djl = LARGE['l'] * 40 * enc_block(256, LARGE['m'], LARGE['ff'])
    dec_djl = decoder(40 * 256, 32, LARGE)
    assert Q.half_up(Fr(100 * dec_djl, enc_djl + dec_djl), 1) == '14.4'
    # Atlas: 37 million 768-dimensional vectors at 2 bytes
    chk(Fr(37 * 10 ** 6 * 768 * 2, 10 ** 9), '56.8')
    chk(Fr(100 * dec40, enc40 + dec40), '13.9')
    # the leading-term ratio 2nm^2 / 12nm^2 = 1/6
    assert Fr(2, 12) == Fr(1, 6)
    res['decoder_base_T10'] = dec

    # ---- 3. bytes of keys and values read at each decoding step ---------------------------------------------------
    bytes_per_layer = 2 * n * b['m'] * 2          # keys and values, 16-bit numbers
    chk(Fr(bytes_per_layer, 10 ** 6), '76.8')
    chk(Fr(bytes_per_layer * b['l'], 10 ** 6), '921.6')
    w_bytes = (4 * b['m'] ** 2 + 2 * b['m'] ** 2 + 2 * b['m'] * b['ff']) * 2 * b['l']   # decoder weights used per step
    print('decoder weights touched per step (MB)', w_bytes / 1e6)
    assert w_bytes == 198_180_864
    vocab_bytes = 32128 * b['m'] * 2           # output projection to T5's vocabulary
    chk(Fr(vocab_bytes, 10 ** 6), '49')
    chk(Fr(w_bytes + vocab_bytes, 10 ** 6), '248')
    has('32,128')
    chk(24 * Fr(bytes_per_layer * b['l'], 10 ** 6), '22{,}118')
    has('103{,}680{,}000{,}000')
    has('198{,}180{,}864')                       # decoder weights touched per step, in bytes (Problem 3)
    has('adds about 49 MB')                      # the full page context of the '49' check above
    assert 2 * 12 * 10 * 9 * L * L * b['m'] == 103_680_000_000 == 12 * (2 * 2500 ** 2 * 768 - 10 * 2 * L * L * 768)
    assert 12 * 2500 * 768 ** 2 == 17_694_720_000 and 12 * L * 768 ** 2 == 1_769_472_000

    # ---- 4. operational intensity -----------------------------------------------------------------------------
    # cross-attention, one query vector, one example: 2nm multiply-adds; reads 2nm numbers (K and V) + m (query)
    ops, reads = 2 * n * b['m'], 2 * n * b['m'] + b['m']
    assert Fr(ops, reads) < 1
    # feed-forward for a batch of B: 2 m ff B multiply-adds, reads 2 m ff weights + 2 m B activations (in and out)
    for B, shown in ((1, '0.999'), (24, '23.54')):
        o, r = 2 * b['m'] * b['ff'] * B, 2 * b['m'] * b['ff'] + b['m'] * B + b['ff'] * B
        print('FFN intensity B=', B, f'{float(Fr(o, r)):.6f}')
        chk(Fr(o, r), shown)                     # the feed-forward ratio with activations, as the page prints it

    # ---- 5. order invariance and duplication ------------------------------------------------------------------
    rng = random.Random(20261118)
    m_small, Lp, kk = 4, 3, 3
    blocks = [[[rng.uniform(-1, 1) for _ in range(m_small)] for _ in range(Lp)] for _ in range(kk)]
    vals = [[[rng.uniform(-1, 1) for _ in range(m_small)] for _ in range(Lp)] for _ in range(kk)]
    u = [rng.uniform(-1, 1) for _ in range(m_small)]
    flat = lambda bl: [r for blk_ in bl for r in blk_]
    o1 = cross_attend(u, flat(blocks), flat(vals))
    perm = [2, 0, 1]
    o2 = cross_attend(u, flat([blocks[i] for i in perm]), flat([vals[i] for i in perm]))
    assert max(abs(x - y) for x, y in zip(o1, o2)) < 1e-12
    o3 = cross_attend(u, flat(blocks + [blocks[0]]), flat(vals + [vals[0]]))
    diff = max(abs(x - y) for x, y in zip(o1, o3))
    print('duplicating a passage changes the cross-attention output by up to', f'{diff:.6f}')
    assert diff > 1e-3
    chk(diff, '0.098')
    # exact form: duplicating block j doubles its share of the attention mass
    s = [sum(a * b_ for a, b_ in zip(u, r)) for r in flat(blocks)]
    mass = [math.fsum(math.exp(x) for x in s[j * Lp:(j + 1) * Lp]) for j in range(kk)]
    share0 = mass[0] / math.fsum(mass)
    share0_dup = 2 * mass[0] / (math.fsum(mass) + mass[0])
    assert share0_dup > share0

    # ---- 6. published results ---------------------------------------------------------------------------------
    # FiD Table 2 and section 4 (147 vs 425 GPU hours)
    chk(Fr(147, 425), '0.35')
    chk(Fr('46.5') - Fr('37.8'), '8.7')
    chk(Fr('46.5') - Fr('46.0'), '0.5')
    has('all but 0.5 points')                    # full page context of '0.5'
    # FiD-large NQ 51.4 against DPR's top-100 accuracy (Karpukhin et al. Table 2: 85.4 single, 86.0 multi)
    chk(Fr('51.4') / Fr('86.0'), '0.598')
    chk(Fr('51.4') / Fr('85.4'), '0.602')
    # FiD-KD section 3.2: attention-selected top 10 recovers most of the loss
    chk(100 * (Fr('46.8') - Fr('42.9')) / (Fr('48.2') - Fr('42.9')), '74')
    has('about 74% of the loss')                 # full page context of '74'
    # FiD-KD Table 1 (BM25 start, NQ): iterations 0..3
    chk(Fr('47.9') - Fr('41.2'), '6.7')
    has('a gain of 6.7 points of exact match')   # full page context of '6.7'
    # Atlas: index compression
    chk(Fr(49, 4), '12.3')
    chk(Fr(587, 50), '11.7')
    # Atlas Table 8 vs PaLM 64-shot
    chk(Fr('42.4') - Fr('39.6'), '2.8')
    has('42.4, 2.8 points above the 39.6')       # full page context of '2.8'
    # Likelihood-distillation (LDist) target on the RAG page's running example (G = 0.072, 0.486; prior 3/4, 1/4)
    G = [Fr(9, 125), Fr(243, 500)]
    prior = [Fr(3, 4), Fr(1, 4)]
    target = [g / sum(G) for g in G]
    assert target == [Fr(4, 31), Fr(27, 31)]
    chk(target[1], '0.871')
    grad = [p - t for p, t in zip(prior, target)]            # d KL(target || retriever) / d s_j
    chk(-grad[1], '0.621')
    post = [p * g / sum(pp * gg for pp, gg in zip(prior, G)) for p, g in zip(prior, G)]
    assert post[1] - prior[1] == Fr(23, 52)
    chk(post[1] - prior[1], '0.442')
    res['pdist_example'] = {'target': [str(x) for x in target], 'kl_grad': [str(x) for x in grad]}

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, sort_keys=True)
    page.done('fusion-in-decoder')


if __name__ == '__main__':
    main()
