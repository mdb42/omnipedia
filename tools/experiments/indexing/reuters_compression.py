"""Postings compression measured on Reuters-21578 (numbers in /library/index-compression).
The dictionary layouts are measured in dictionary_compression.py (/library/dictionary-compression).

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python reuters_compression.py
DocIDs are assigned in Reuters-ID order (chronological). The docID-reassignment experiment
shuffles the docIDs with seeds 0..29 and reports median and IQR.
"""
import math
import random
import statistics
import zlib
from array import array

from codes import delta_bits, gamma_bits, gaps, vb_bytes, vb_encode, gamma_encode
from reuters_data import build_index, documents

docs = documents()
N = len(docs)
index = build_index(docs)
terms = sorted(index)
M = len(terms)
P = sum(len(v) for v in index.values())
print(f"N={N} documents, M={M} terms, P={P} postings (docIDs)")
cells = M * N
print(f"incidence matrix: {cells} cells, {P / cells:.4%} ones, {cells / 8 / 1e6:.2f} MB as bits")
T = sum(len(toks) for _, toks in docs)
print(f"tokens (= positions in a positional index): {T}; average postings per term {P / M:.1f}; "
      f"median df {sorted(len(v) for v in index.values())[M // 2]}")
low = sum(len(v) <= 2 for v in index.values())
assert (low, round(100 * low / M, 1)) == (17100, 58.6), (low, M)


def sizes(idx):
    vb = gam = dlt = raw_vb = raw_gam = 0
    for plist in idx.values():
        gs = gaps(plist)
        vb += sum(vb_bytes(g) for g in gs)
        gam += sum(gamma_bits(g) for g in gs)
        dlt += sum(delta_bits(g) for g in gs)
        raw_vb += sum(vb_bytes(d) for d in plist)
        raw_gam += sum(gamma_bits(d) for d in plist)
    return dict(vb=vb, gamma=gam / 8, delta=dlt / 8, raw_vb=raw_vb, raw_gamma=raw_gam / 8)


s = sizes(index)
u32 = 4 * P
print(f"32-bit docIDs: {u32} bytes = {u32 / 1e6:.3f} MB  (32.00 bits/posting)")
print(f"min fixed width: {math.ceil(math.log2(N))} bits/posting = {P * math.ceil(math.log2(N)) / 8 / 1e6:.3f} MB")
for k in ("raw_vb", "raw_gamma", "vb", "gamma", "delta"):
    print(f"{k:10s}: {s[k] / 1e6:.3f} MB  {8 * s[k] / P:.2f} bits/posting  {s[k] / u32:.1%} of 32-bit")

# general-purpose compressor on the 32-bit gap array, for reference
buf = array("I")
for t in terms:
    buf.extend(gaps(index[t]))
print(f"zlib -9 on 32-bit gaps: {len(zlib.compress(buf.tobytes(), 9)) / 1e6:.3f} MB")

# gap distribution
allg = [g for plist in index.values() for g in gaps(plist)]
G = len(allg)
print(f"gaps == 1: {sum(g == 1 for g in allg) / G:.1%}; < 128: {sum(g < 128 for g in allg) / G:.1%}; "
      f"< 16384: {sum(g < 16384 for g in allg) / G:.1%}")

# bits per posting by document-frequency band
bands = [(1, 1), (2, 9), (10, 99), (100, 999), (1000, N)]
print("df band | terms | postings | VB bits/posting | gamma bits/posting")
for lo, hi in bands:
    sel = [index[t] for t in terms if lo <= len(index[t]) <= hi]
    pp = sum(len(p) for p in sel)
    vbb = sum(vb_bytes(g) for p in sel for g in gaps(p)) * 8
    gb = sum(gamma_bits(g) for p in sel for g in gaps(p))
    print(f"{lo}-{hi} | {len(sel)} | {pp} ({pp / P:.1%}) | {vbb / pp:.2f} | {gb / pp:.2f}")

# docID reassignment: random orders vs chronological
vb_r, ga_r = [], []
ids = list(range(1, N + 1))
for seed in range(30):
    perm = ids[:]
    random.Random(seed).shuffle(perm)
    m = {d: perm[d - 1] for d in ids}
    shuffled = {t: sorted(m[d] for d in p) for t, p in index.items()}
    r = sizes(shuffled)
    vb_r.append(r["vb"] / 1e6)
    ga_r.append(r["gamma"] / 1e6)


def miq(xs):
    q = statistics.quantiles(xs, n=4)
    return f"median {statistics.median(xs):.3f} MB (IQR {q[0]:.3f} to {q[2]:.3f})"


print("random docID order, 30 seeds: VB", miq(vb_r), "; gamma", miq(ga_r))

# ---- a real postings list for the worked example ----
print("\nterms with df 5..7 and a mix of gap sizes:")
cands = [t for t in terms if 5 <= len(index[t]) <= 7 and len(t) >= 5
         and any(g >= 128 for g in gaps(index[t])[1:]) and any(g < 128 for g in gaps(index[t])[1:])]
for t in cands[:400:20]:
    print(" ", t, index[t])
for t in ("zinc", "copra", "cocoa", "rubber", "palladium", "sorghum", "jet"):
    if t in index:
        p = index[t]
        print(f"{t}: df {len(p)}  VB {sum(vb_bytes(g) for g in gaps(p))} B  gamma {sum(gamma_bits(g) for g in gaps(p))} bits")

# zlib bits per posting, and gap sizes in the most frequent band
zl = len(zlib.compress(buf.tobytes(), 9))
print(f"\nzlib: {zl} bytes, {8 * zl / P:.2f} bits/posting")
big = [g for t in terms if len(index[t]) >= 1000 for g in gaps(index[t])]
print(f"df>=1000 gaps: {len(big)}; <=3: {sum(g <= 3 for g in big) / len(big):.1%}; ==1: "
      f"{sum(g == 1 for g in big) / len(big):.1%}; median {statistics.median(big)}")
