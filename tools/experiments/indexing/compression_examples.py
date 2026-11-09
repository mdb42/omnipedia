"""Worked examples for /wiki/index-compression: real postings lists from Reuters-21578 encoded
bit by bit, and the front-coded dictionary block.

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python compression_examples.py
"""
from codes import (delta_bits, gamma_bits, gamma_decode, gamma_encode, gamma_encode_number, gaps,
                   vb_decode, vb_encode, vb_encode_number)
from reuters_data import build_index, documents

index = build_index(documents())


def show(term, k=None):
    p = index[term][:k] if k else index[term]
    gs = gaps(p)
    print(f"\n{term}: df {len(index[term])}; docIDs {p}")
    print("docID | gap | binary | VB bytes | gamma length | gamma offset | gamma | bits")
    for d, g in zip(p, gs):
        vb = " ".join(f"{b:08b}" for b in vb_encode_number(g))
        code = gamma_encode_number(g)
        L = g.bit_length() - 1
        print(f"{d} | {g} | {g:b} | {vb} | {code[:L + 1]} | {code[L + 1:]} | {code} | {len(code)}")
    vbs = vb_encode(gs)
    gb = gamma_encode(gs)
    print(f"VB total {len(vbs)} bytes = {8 * len(vbs)} bits; gamma total {len(gb)} bits "
          f"(= {(len(gb) + 7) // 8} bytes when padded); delta total {sum(delta_bits(g) for g in gs)} bits; "
          f"32-bit total {32 * len(p)} bits")
    print("VB stream:", " ".join(f"{b:08b}" for b in vbs))
    print("gamma stream:", gb)
    assert vb_decode(vbs) == gs and gamma_decode(gb) == gs
    return gs


show("palladium")
show("oil", 10)
print(f"oil, whole list: {len(index['oil'])} postings, VB {len(vb_encode(gaps(index['oil'])))} bytes, "
      f"gamma {len(gamma_encode(gaps(index['oil'])))} bits")

# VB decode trace of palladium's first gap
bs = vb_encode_number(1467)
n = 0
for b in bs:
    if b < 128:
        n = 128 * n + b
        print(f"byte {b:08b}: high bit 0, n = {n}")
    else:
        n = 128 * n + b - 128
        print(f"byte {b:08b}: high bit 1, last byte, n = {n}")

# gamma bit counts and delta examples
for g in (1, 2, 3, 4, 7, 8, 1467, 6284, 10788, 10 ** 6):
    print(f"G={g}: gamma {gamma_bits(g)} bits, delta {delta_bits(g)} bits, binary {g.bit_length()} bits")
L = 1467 .bit_length()
print(f"delta(1467): length {L} -> gamma({L}) = {gamma_encode_number(L)}, offset {bin(1467)[3:]}")

# front coding of the real block computer..computerized, in the article's notation
blk = ["computer", "computerised", "computerization", "computerized"]
p = "computer"
s = f"{len(blk[0])}{p}*{blk[0][len(p):]}" + "".join(f"{len(t) - len(p)}◊{t[len(p):]}" for t in blk[1:])
plain = "".join(f"{len(t)}{t}" for t in blk)
print(f"\nblocked: {plain} ({sum(1 + len(t) for t in blk)} bytes: one length byte per term)")
print(f"front coded: {s}")
print("bytes (layout of reuters_compression.front_coded): prefix-length 1 + first term (1 + 8) + "
      f"{' + '.join(f'(1 + {len(t) - len(p)})' for t in blk[1:])} = "
      f"{1 + 1 + 8 + sum(1 + len(t) - len(p) for t in blk[1:])}")
