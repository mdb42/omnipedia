"""Zipf's law and Heaps' law fitted on Reuters-21578 (numbers in /library/term-statistics).

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python reuters_laws.py
The figure script tools/figures/term-statistics.py recomputes the same quantities.
"""
import math
from collections import Counter

import numpy as np

from reuters_data import documents

docs = documents()
stream = [t for _, toks in docs for t in toks]
T = len(stream)
cf = Counter(stream)
df = Counter(t for _, toks in docs for t in set(toks))
M = len(cf)
print(f"documents {len(docs)}  tokens T={T}  vocabulary M={M}")

# ---- Zipf ----
ranked = cf.most_common()
freqs = np.array([c for _, c in ranked], dtype=float)
ranks = np.arange(1, M + 1)
print("top 12:", [(w, c) for w, c in ranked[:12]])
share1 = freqs[0] / T
print(f"rank-1 share {share1:.4f}; top-10 {freqs[:10].sum() / T:.4f}; top-100 {freqs[:100].sum() / T:.4f}; "
      f"top-1000 {freqs[:1000].sum() / T:.4f}")
half = int(np.searchsorted(np.cumsum(freqs), T / 2) + 1)
print(f"half of all tokens reached at rank {half} ({half / M:.4%} of vocabulary)")
# ideal Zipf with the same M
H = np.cumsum(1.0 / ranks)
print(f"ideal Zipf with M={M}: H_M={H[-1]:.3f}; rank-1 share {1 / H[-1]:.4f}; top-10 {H[9] / H[-1]:.4f}; "
      f"top-100 {H[99] / H[-1]:.4f}; top-1000 {H[999] / H[-1]:.4f}")

slope_all, icpt_all = np.polyfit(np.log10(ranks), np.log10(freqs), 1)
mid = (ranks >= 10) & (ranks <= 1000)
slope_mid, icpt_mid = np.polyfit(np.log10(ranks[mid]), np.log10(freqs[mid]), 1)
print(f"Zipf slope, all ranks: {slope_all:.3f} (intercept 10^{icpt_all:.3f} = {10 ** icpt_all:.0f})")
print(f"Zipf slope, ranks 10-1000: {slope_mid:.3f} (intercept {10 ** icpt_mid:.0f})")

# frequency spectrum
spec = Counter(cf.values())
for f in (1, 2, 3, 4, 5):
    print(f"terms with cf={f}: {spec[f]} ({spec[f] / M:.3f}); Zipf ideal 1/(f(f+1)) = {1 / (f * (f + 1)):.3f}")
print(f"tokens that are hapax: {spec[1]} of {T} ({spec[1] / T:.4%})")
for w in ("the", "of", "said", "mln", "dlrs", "pct", "oil", "trade", "zinc"):
    r = [i for i, (x, _) in enumerate(ranked, 1) if x == w][0]
    print(f"  {w}: rank {r} cf {cf[w]} df {df[w]}  r*cf/T = {r * cf[w] / T:.4f}")

# ---- Heaps ----
seen, xs, ys = set(), [], []
for i, tok in enumerate(stream, 1):
    seen.add(tok)
    if i % 1000 == 0:
        xs.append(i)
        ys.append(len(seen))
xs, ys = np.array(xs, float), np.array(ys, float)
b, log_k = np.polyfit(np.log10(xs), np.log10(ys), 1)
k = 10 ** log_k
print(f"Heaps fit, all checkpoints every 1000 tokens: k={k:.2f} b={b:.3f}")
pred_T = k * T ** b
print(f"  predicted M at T={T}: {pred_T:.0f} (actual {M})")

# fit on the first 10 percent only, then extrapolate
cut = xs <= T / 10
b10, lk10 = np.polyfit(np.log10(xs[cut]), np.log10(ys[cut]), 1)
k10 = 10 ** lk10
print(f"Heaps fit, first 10% ({int(xs[cut][-1])} tokens): k={k10:.2f} b={b10:.3f}; "
      f"predicts M at T={T}: {k10 * T ** b10:.0f} (actual {M})")
# what the full fit predicts for larger collections
for mult in (2, 10, 100):
    print(f"  full fit predicts M at {mult}x ({mult * T} tokens): {k * (mult * T) ** b:.0f}; "
          f"factor {mult ** b:.2f}")
# vocabulary at fractions
for frac in (0.1, 0.25, 0.5, 1.0):
    i = int(round(frac * len(xs))) - 1
    print(f"  after {int(xs[i])} tokens: {int(ys[i])} terms")
# RCV1 textbook check
print(f"RCV1 check: 44 * 1000020^0.49 = {44 * 1000020 ** 0.49:.0f};  44 * 1e8^0.49 = {44 * 1e8 ** 0.49:.0f}")


# ---- Heaps' law from Zipf's law: i.i.d. samples, and Reuters with its token order shuffled ----
import random  # noqa: E402
import statistics  # noqa: E402


def heaps_b(seq, every=1000):
    seen, hx, hy = set(), [], []
    for i, tok in enumerate(seq, 1):
        seen.add(tok)
        if i % every == 0:
            hx.append(i)
            hy.append(len(seen))
    bb, _ = np.polyfit(np.log10(hx), np.log10(hy), 1)
    return bb, hy


def miq(v):
    q = statistics.quantiles(v, n=4)
    return f"median {statistics.median(v):.3f} (IQR {q[0]:.3f} to {q[2]:.3f})"


bs, mid_m = [], []
for seed in range(30):
    sh = stream[:]
    random.Random(seed).shuffle(sh)
    bb, hy = heaps_b(sh)
    bs.append(bb)
    mid_m.append(hy[len(hy) // 2 - 1])
print(f"Reuters tokens shuffled, 30 seeds: b {miq(bs)}; terms after {len(stream) // 2000 * 1000} tokens "
      f"median {statistics.median(mid_m):.0f} (original order {int(ys[len(ys) // 2 - 1])})")

# i.i.d. Zipf sampling: P(rank r) proportional to r^-s over 2,000,000 ranks, 1,000,000 tokens
R = 2_000_000
for s_exp in (1.5, 2.0):
    p = np.arange(1, R + 1, dtype=float) ** -s_exp
    p /= p.sum()
    cdf = np.cumsum(p)
    bz = []
    for seed in range(30):
        rng = np.random.default_rng(seed)
        draws = np.searchsorted(cdf, rng.random(1_000_000))
        bb, _ = heaps_b(draws.tolist())
        bz.append(bb)
    print(f"i.i.d. Zipf s={s_exp}: fitted Heaps b {miq(bz)}; 1/s = {1 / s_exp:.3f}")

# local Zipf slopes over rank ranges
for lo, hi in [(10, 100), (100, 1000), (1000, 3000), (3000, 10000), (10000, M)]:
    sel = (ranks >= lo) & (ranks <= hi)
    print(f"Zipf slope over ranks {lo}-{hi}: {np.polyfit(np.log10(ranks[sel]), np.log10(freqs[sel]), 1)[0]:.3f}")
print(f"H_400000 exact {sum(1 / i for i in range(1, 400001)):.4f}; ln(400000) + 0.5772 = {math.log(400000) + 0.5772:.4f}")
hapax = sorted(t for t, c in cf.items() if c == 1)
print("25 hapax legomena (seed 0):", sorted(random.Random(0).sample(hapax, 25)))

def half_ideal_check(harmonic, total):
    """Smallest k with H_k >= H_M / 2: the rank at which an ideal Zipf law reaches half the tokens."""
    return int(np.searchsorted(harmonic, total / 2) + 1)


if __name__ == "__main__":
    print('\n== Reference pass (Nov 2026)')
    # -- numbers already on the page, pinned
    assert (len(docs), T, M) == (10788, 1330267, 29187)
    rank_of = {w: i for i, (w, _) in enumerate(ranked, 1)}
    assert (rank_of["said"], cf["said"]) == (6, 25383)
    prod = {w: rank_of[w] * cf[w] / T for w in ("said", "mln", "oil", "zinc")}
    print("rank * cf / T:", {w: round(v, 4) for w, v in prod.items()})
    assert [f"{prod[w]:.3f}" for w in ("said", "oil", "zinc")] == ["0.114", "0.116", "0.114"]
    assert f"{prod['mln']:.3f}" == "0.112"          # the figure the page used to give for 'said'

    # -- the Zipf fit: least squares of log10 cf on log10 rank
    print(f"mid-range fit (ranks 10-1000): slope {slope_mid:.3f}, intercept c = {10 ** icpt_mid:.0f}, "
          f"c/T = {10 ** icpt_mid / T:.3f}")
    assert f"{slope_mid:.3f}" == "-0.974" and f"{slope_all:.3f}" == "-1.557"
    assert round(10 ** icpt_mid, -3) == 149000 and f"{10 ** icpt_mid / T:.3f}" == "0.112"
    c_mid = 0.114 * T
    print(f"0.114 * T = {c_mid:.0f}; an exact Zipf law with that constant ends at rank {c_mid:.0f}, "
          f"{c_mid / M:.1f} times the real vocabulary")
    assert round(c_mid, -3) == 152000 and f"{c_mid / M:.1f}" == "5.2"

    # -- the long tail: c = M when the last rank has frequency 1, so T = M * H_M
    H_M = float(H[-1])
    print(f"exact Zipf with c = M: T = M * H_M = {M * H_M:.0f} tokens ({T / (M * H_M):.1f} times fewer than Reuters has)")
    assert round(M * H_M, -3) == 317000 and f"{T / (M * H_M):.1f}" == "4.2"
    floor_total = sum(M // i for i in range(1, M + 1))      # whole-number frequencies floor(M/i)
    print(f"whole-number Zipf with c = M: {floor_total} tokens ({T / floor_total:.1f} times fewer than Reuters has)")
    assert floor_total == 304602 and f"{T / floor_total:.1f}" == "4.4"
    spectrum_model = Counter(M // i for i in range(1, M + 1))       # the long-tail model, counted
    for f in (1, 2, 3, 10):
        print(f"  model terms with frequency {f}: {spectrum_model[f]} ({spectrum_model[f] / M:.3f}); "
              f"1/(f(f+1)) = {1 / (f * (f + 1)):.3f}")
        assert abs(spectrum_model[f] - M / (f * (f + 1))) <= 1         # 'to within 1 at each end'
    low5 = sum(spec[f] for f in range(1, 6))
    print(f"terms with cf <= 5: {low5} ({low5 / M:.3f}); ideal 1 - 1/6 = {5 / 6:.3f}")
    assert low5 == 10559 + 4212 + 2347 + 1639 + 1081 == 19838 and f"{low5 / M:.3f}" == "0.680"
    print(f"terms with cf = 10: {spec[10]} ({spec[10] / M:.4f}); ideal M/110 = {M / 110:.0f} ({1 / 110:.4f})")

    # -- the Heaps fit with more digits, and what rounded parameters predict
    print(f"Heaps fit: k = {k:.4f}, b = {b:.5f}; log10 k = {log_k:.4f}")
    assert f"{k:.2f}" == "17.62" and f"{b:.3f}" == "0.527" and round(pred_T) == 29550
    for kk, bb_ in ((17.62, 0.527), (17.62, 0.5267), (17.6, 0.527), (round(k, 2), round(b, 4))):
        print(f"  k={kk} b={bb_}: {kk * T ** bb_:.0f}")
    r3 = 17.62 * T ** 0.527
    print(f"  rounded to the digits the page prints (17.62, 0.527): {r3:.0f}, {r3 / pred_T - 1:+.2%} from unrounded")
    assert f"{k:.4f}" == "17.6163" and f"{b:.5f}" == "0.52656"
    assert round(17.6 * T ** 0.527) == 29705 and round(17.62 * T ** 0.5267) == 29613
    assert abs(17.6163 * T ** 0.52656 - 29550) < 3      # six and five digits reproduce the prediction
    print(f"  ln T = {math.log(T):.2f}: a change of 0.0004 in b moves the prediction by {math.expm1(0.0004 * math.log(T)):.2%}")
    assert f"{math.log(T):.1f}" == "14.1" and f"{math.expm1(0.00044 * math.log(T)):.1%}" == "0.6%"
    assert round(pred_T) - M == 363 and f"{pred_T / M - 1:.1%}" == "1.2%"
    assert [round(k * (m * T) ** b) for m in (2, 10, 100)] == [42567, 99341, 333959]
    assert [f"{m ** b:.2f}" for m in (2, 10, 100)] == ["1.44", "3.36", "11.30"]

    # -- Heaps' law from Zipf's law: exact expectation and the two bounds of the proof
    for s_exp in (1.5, 2.0):
        p = np.arange(1, R + 1, dtype=float) ** -s_exp
        Z = p.sum()
        p /= Z
        Tn = 1_000_000
        r_star = (Tn / Z) ** (1 / s_exp)
        expected = float(-np.expm1(Tn * np.log1p(-p)).sum())          # sum of 1 - (1 - p_r)^T
        lower = (1 - math.exp(-1)) * math.floor(r_star)
        upper = r_star * s_exp / (s_exp - 1) + 1
        print(f"s={s_exp}: Z={Z:.4f} r*={r_star:.1f}  bounds {lower:.0f} <= E[M] = {expected:.0f} <= {upper:.0f}")
        assert lower <= expected <= upper
        assert (round(r_star), round(lower), round(expected), round(upper)) == \
            {1.5: (5274, 3333, 13586, 15823), 2.0: (780, 492, 1381, 1560)}[s_exp]
    tail = (ranks >= 3000) & (ranks <= 10000)
    slope_tail = np.polyfit(np.log10(ranks[tail]), np.log10(freqs[tail]), 1)[0]
    print(f"tail slope (ranks 3,000-10,000) {slope_tail:.3f}: b = 1/s would be {-1 / slope_tail:.2f}, fitted b {b:.3f}")
    assert f"{slope_tail:.2f}" == "-1.69" and f"{-1 / slope_tail:.2f}" == "0.59"
    # the page's misstatement example: b times the tail's s, with the printed digits and unrounded
    assert f"{0.527 * 1.69:.2f}" == "0.89" and f"{b * -slope_tail:.3f}" == "0.887"
    # the RCV1 extrapolation with the textbook's parameters and Table 5.1's token count (case-folding line)
    rcv1_tokens, rcv1_terms = 179158204, 391523
    rcv1_pred = 44 * rcv1_tokens ** 0.49
    print(f"RCV1: 44 * {rcv1_tokens}^0.49 = {rcv1_pred:.0f} against {rcv1_terms} terms ({rcv1_pred / rcv1_terms - 1:+.0%}); "
          f"at 100 times the tokens {44 * (100 * rcv1_tokens) ** 0.49:.0f}")
    assert round(rcv1_pred, -3) == 487000 and f"{rcv1_pred / rcv1_terms - 1:.0%}" == "24%"
    assert 4e6 < 44 * (100 * rcv1_tokens) ** 0.49 < 5e6
    assert spec[10] == 369 and round(M / 110) == 265
    assert half_ideal_check(H, H_M) == 128

    # -- Worked problems
    print("\n-- Worked problems")
    # two-point Heaps fit from the checkpoints at 133,000 and 1,330,000 tokens
    (t1, m1), (t2, m2) = (int(xs[132]), int(ys[132])), (int(xs[-1]), int(ys[-1]))
    assert (t1, m1, t2, m2) == (133000, 9084, 1330000, 29185)
    b2 = math.log10(m2 / m1) / math.log10(t2 / t1)
    k2 = m1 / t1 ** b2
    mid_t, mid_m = int(xs[664]), int(ys[664])
    print(f"two-point fit: ratio {m2 / m1:.4f}, b = {b2:.4f}, k = {k2:.2f}; predicts {k2 * mid_t ** b2:.0f} at "
          f"{mid_t} tokens (actual {mid_m}); at 10x Reuters {k2 * (10 * T) ** b2:.0f}")
    assert (mid_t, mid_m) == (665000, 20553)
    assert f"{m2 / m1:.4f}" == "3.2128" and f"{b2:.4f}" == "0.5069" and f"{k2:.1f}" == "23.0"
    # ideal Zipf with M = 29,187: rank at which the cumulative share first reaches one half
    half_ideal = int(np.searchsorted(H, H_M / 2) + 1)
    print(f"ideal Zipf, M={M}: H_M/2 = {H_M / 2:.4f}; H_{half_ideal - 1} = {H[half_ideal - 2]:.4f}, "
          f"H_{half_ideal} = {H[half_ideal - 1]:.4f}; ln estimate exp(H_M/2 - 0.5772) = {math.exp(H_M / 2 - 0.5772):.1f}")
    assert H[half_ideal - 2] < H_M / 2 <= H[half_ideal - 1] and half_ideal == 128
    assert f"{H_M / 2:.4f}" == "5.4294" and f"{H[126]:.4f}" == "5.4253" and f"{H[127]:.4f}" == "5.4331"
    assert f"{math.exp(H_M / 2 - 0.5772):.0f}" == "128" and half == 109
    assert round(k2 * mid_t ** b2) == 20539 and f"{k2:.2f}" == "22.97"
    # the two-point fit carried to ten times the collection, against the least-squares fit's 99,341
    print(f"two-point fit at 10x: {k2 * (10 * T) ** b2:.0f}; least-squares fit: {k * (10 * T) ** b:.0f}")
    assert round(k2 * (10 * T) ** b2, -2) == 93800
    print(f"least-squares fit at {mid_t} tokens: {k * mid_t ** b:.0f} (actual {mid_m})")
    assert round(k * mid_t ** b, -1) == 20510 and mid_m - round(k2 * mid_t ** b2) == 14
    assert f"{128 / M:.2%}" == "0.44%" and f"{spec[10] / M:.2%}" == "1.26%" and f"{spec[10] / (M / 110):.1f}" == "1.4"
    print(f"top-30 share of tokens: {freqs[:30].sum() / T:.3f}")
    assert f"{freqs[:30].sum() / T:.3f}" == "0.346" and f"{freqs[:25].sum() / T:.3f}" == "0.323"
