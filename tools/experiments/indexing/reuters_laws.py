"""Zipf's law and Heaps' law fitted on Reuters-21578 (numbers in /wiki/term-statistics).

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
