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

print('\n== Reference pass (Nov 2026)')
import math  # noqa: E402
from collections import Counter  # noqa: E402

from codes import ungaps, vb_bytes  # noqa: E402


def vb_bits(g):
    return 8 * vb_bytes(g)


# -- exact lengths: VB is 8 * ceil((floor(log2 G) + 1) / 7) bits, gamma is 2 floor(log2 G) + 1
for g in list(range(1, 5000)) + [16383, 16384, 214577, 2 ** 21 - 1, 2 ** 21]:
    k = g.bit_length() - 1                     # floor(log2 G)
    assert vb_bits(g) == 8 * math.ceil((k + 1) / 7)
    assert gamma_bits(g) == 2 * k + 1 == len(gamma_encode_number(g))
# where each code is shorter (the article's table of ranges)
sign = lambda g: (gamma_bits(g) > vb_bits(g)) - (gamma_bits(g) < vb_bits(g))  # noqa: E731
assert all(sign(g) == -1 for g in range(1, 16))            # gamma shorter: 1..15
assert all(sign(g) == 1 for g in range(16, 128))           # VB shorter: 16..127
assert all(sign(g) == -1 for g in range(128, 256))         # gamma shorter again: 128..255 (15 against 16)
assert all(sign(g) == 1 for g in range(256, 2 ** 22))      # VB shorter from 256 on
assert all(gamma_bits(g) != vb_bits(g) for g in range(1, 2 ** 22))  # never equal: odd against even
print("gamma shorter than VB exactly for gaps 1-15 and 128-255 (checked to 2^22)")

# -- the first VB table, bit by bit
for g, binary, groups, code in [
        (1, "1", ["0000001"], "10000001"),
        (5, "101", ["0000101"], "10000101"),
        (130, "10000010", ["0000001", "0000010"], "00000001 10000010"),
        (824, "1100111000", ["0000110", "0111000"], "00000110 10111000"),
        (214577, "110100011000110001", ["0001101", "0001100", "0110001"], "00001101 00001100 10110001")]:
    assert f"{g:b}" == binary
    padded = binary.zfill(7 * len(groups))
    assert [padded[i:i + 7] for i in range(0, len(padded), 7)] == groups
    assert " ".join(f"{b:08b}" for b in vb_encode_number(g)) == code
assert vb_bytes(16383) == 2 and vb_bytes(16384) == 3 and 16384 == 2 ** 14

# -- examples in the text
assert gamma_encode_number(6) == "11010" and gamma_encode_number(1) == "0"
assert gamma_decode("10111111000100") == [3, 36]
assert gamma_encode_number(3) + gamma_encode_number(36) == "10111111000100"
# prefix-free: no gamma code is a proper prefix of another (checked on 1..4096)
cs = [gamma_encode_number(g) for g in range(1, 4097)]
cset = set(cs)
assert all(c[:i] not in cset for c in cs for i in range(1, len(c)))
# complete: every bit string that contains a 0 followed by enough bits begins with exactly one gamma
# code (checked on every string of 12 bits whose first 0 leaves room for the offset), and the Kraft
# sum over the actual codes of 1 .. 2^K - 1 is 1 - 2^-K
import itertools  # noqa: E402
for bits in map("".join, itertools.product("01", repeat=12)):
    k = bits.find("0")
    if k == -1 or 2 * k + 1 > 12:
        continue
    starts = [c for c in cs if bits.startswith(c)]
    assert starts == [bits[:2 * k + 1]] and gamma_decode(starts[0]) == [int("1" + bits[k + 1:2 * k + 1], 2)]
for K in (5, 10, 12):
    assert abs(sum(2.0 ** -len(gamma_encode_number(g)) for g in range(1, 2 ** K)) - (1 - 2.0 ** -K)) < 1e-12


# -- delta codes: gamma code of the number of binary digits, then the offset
def delta_encode_number(g):
    return gamma_encode_number(g.bit_length()) + bin(g)[3:]


def delta_decode(bits):
    out, i = [], 0
    while i < len(bits):
        k = 0
        while bits[i] == "1":
            k += 1
            i += 1
        i += 1
        L = int("1" + bits[i:i + k], 2)          # number of binary digits of the gap
        i += k
        out.append(int("1" + bits[i:i + L - 1], 2))
        i += L - 1
    return out


for g in range(1, 5000):
    assert len(delta_encode_number(g)) == delta_bits(g)
    assert delta_decode(delta_encode_number(g)) == [g]
assert delta_encode_number(1467) == "1110011" + "0110111011" and delta_bits(1467) == 17
assert delta_encode_number(2) == "1000" and gamma_encode_number(2) == "100"
pall = gaps(index["palladium"])
assert pall == [1467, 54, 271, 3, 6284]
dcodes = [delta_encode_number(g) for g in pall]
print("delta codes of palladium's gaps:", dcodes, [len(c) for c in dcodes], sum(len(c) for c in dcodes))
assert dcodes == ["11100110110111011", "1101010110", "1110001" + "00001111", "1001", "11101011" + "00010001100"]
assert [len(c) for c in dcodes] == [17, 10, 15, 4, 19] and sum(len(c) for c in dcodes) == 65
assert delta_decode("".join(dcodes)) == pall
# delta against gamma: shorter from 32 on, equal or longer below
assert all(delta_bits(g) < gamma_bits(g) for g in range(32, 2 ** 20))
assert [g for g in range(1, 32) if delta_bits(g) > gamma_bits(g)] == [2, 3, 8, 9, 10, 11, 12, 13, 14, 15]
assert [g for g in range(1, 32) if delta_bits(g) == gamma_bits(g)] == [1, 4, 5, 6, 7] + list(range(16, 32))


# -- Rice codes (Golomb codes whose parameter is a power of two, b = 2^k)
def rice_encode_number(g, k):
    q, r = (g - 1) >> k, (g - 1) & ((1 << k) - 1)
    return "1" * q + "0" + (f"{r:0{k}b}" if k else "")


def rice_decode(bits, k):
    out, i = [], 0
    while i < len(bits):
        q = 0
        while bits[i] == "1":
            q += 1
            i += 1
        i += 1
        r = int(bits[i:i + k], 2) if k else 0
        i += k
        out.append((q << k) + r + 1)
    return out


assert rice_encode_number(54, 5) == "10" + "10101" and 53 == 1 * 32 + 21
rc = [rice_encode_number(g, 10) for g in pall]
print("Rice k=10 on palladium:", rc, [len(c) for c in rc], sum(len(c) for c in rc))
assert [len(c) for c in rc] == [12, 11, 11, 11, 17] and sum(len(c) for c in rc) == 62
assert rc[0] == "10" + "0110111010" and 1466 == 1024 + 442 and rc[4] == "1111110" + "0010001011" and 6283 == 6 * 1024 + 139
assert rice_decode("".join(rc), 10) == pall
assert round(0.69 * 8079 / 5) == 1115                       # 0.69 x mean gap, nearest power of two 1024 = 2^10
oil = gaps(index["oil"])
assert len(oil) == 1038 and len(gamma_encode(oil)) == 5728
mean_oil = index["oil"][-1] / len(oil)
rice_oil = {k: sum(len(rice_encode_number(g, k)) for g in oil) for k in range(0, 7)}
print(f"oil: mean gap {mean_oil:.2f}, 0.69 x mean = {0.69 * mean_oil:.2f}; Rice bits by k: {rice_oil}; "
      f"delta {sum(delta_bits(g) for g in oil)}; VB {8 * len(oil)}")
assert round(mean_oil, 1) == 10.4 and round(0.69 * mean_oil, 1) == 7.2
assert rice_oil[3] == 5000 and min(rice_oil, key=rice_oil.get) == 3 and sum(delta_bits(g) for g in oil) == 6085
assert round(rice_oil[3] / len(oil), 2) == 4.82 and round(5728 / len(oil), 2) == 5.52
assert rice_decode("".join(rice_encode_number(g, 3) for g in oil), 3) == oil

# -- how close gamma is to optimal: the entropy of the collection's gap distribution
allg = [g for plist in index.values() for g in gaps(plist)]
n = len(allg)
cnt = Counter(allg)
H = -sum(v / n * math.log2(v / n) for v in cnt.values())
Eg = sum(gamma_bits(g) for g in allg) / n
Ed = sum(delta_bits(g) for g in allg) / n
Ev = sum(vb_bits(g) for g in allg) / n
print(f"gap distribution: {n} gaps, {len(cnt)} distinct values, entropy {H:.3f} bits; mean code length "
      f"gamma {Eg:.3f}, delta {Ed:.3f}, VB {Ev:.3f}; gamma/H = {Eg / H:.3f}; bound 2H+1 = {2 * H + 1:.2f}; "
      f"max G*P(G) = {max(g * v / n for g, v in cnt.items()):.3f}")
assert n == 725793 and len(cnt) == 8911
assert round(H, 2) == 7.19 and round(Eg, 2) == 8.63 and round(Ed, 2) == 8.08 and round(Ev, 2) == 9.57
assert round(Eg / H, 2) == 1.20 and round(2 * H + 1, 2) == 15.37
assert H <= Ed <= Eg <= 2 * H + 1
# the hypothesis of the proof, P(G) <= 1/G, holds for every gap value here although the
# empirical distribution is not exactly nonincreasing
assert max(g * v / n for g, v in cnt.items()) <= 1
assert round(max(g * v / n for g, v in cnt.items()), 3) == 0.308
assert sum(1 for g in range(1, max(cnt)) if cnt.get(g, 0) < cnt.get(g + 1, 0)) > 0
# a distribution that is not nonincreasing: uniform on 4 values near 2^20 has entropy 2 bits,
# gamma spends 41 bits on each, so the ratio is 20.5, far above 3
vals = [2 ** 20 + i for i in range(4)]
pv = {v: 1 / len(vals) for v in vals}
Hv = -sum(p * math.log2(p) for p in pv.values())
Ev = sum(p * len(gamma_encode_number(v)) for v, p in pv.items())
assert (Hv, Ev, Ev / Hv) == (2, 41, 20.5)
# the bound itself, checked on Zipf-like nonincreasing distributions P(G) proportional to 1/G^s
for s_, top in ((1.0, 10 ** 4), (1.5, 10 ** 4), (2.0, 10 ** 4), (1.0, 50)):
    w = [1 / g ** s_ for g in range(1, top + 1)]
    z = sum(w)
    Hs = -sum(x / z * math.log2(x / z) for x in w)
    Es = sum(x / z * gamma_bits(g) for g, x in enumerate(w, 1))
    assert Hs <= Es <= 2 * Hs + 1, (s_, top)


# -- the Zipf-based size estimate of section 5.3.2 of the course text
def zipf_estimate(N, Lc, blocks, exact=False):
    """Bits for the postings: block j holds Lc terms, each with N/j gaps of size j."""
    if exact:
        return sum(Lc * (N / j) * (2 * math.floor(math.log2(j)) + 1) for j in range(1, blocks + 1))
    return sum(2 * N * Lc * math.log2(j) / j for j in range(1, blocks + 1))


H400k = sum(1 / i for i in range(1, 400001))
print(f"RCV1: H_M = {H400k:.2f} (ln M = {math.log(400000):.2f}); the text rounds c to 1/13 and Lc to 15")
assert round(math.log(400000), 1) == 12.9 and round(H400k, 2) == 13.48
assert round(H400k - math.log(400000), 3) == 0.577          # H_M is about ln M + 0.577
rcv = zipf_estimate(800_000, 15, 26667) / 8 / 1e6
rcv27 = zipf_estimate(800_000, 15, 27000) / 8 / 1e6
print(f"RCV1 estimate: {rcv:.1f} MB with 26,667 blocks, {rcv27:.1f} MB with 27,000")
assert round(rcv, 1) == 224.4 and round(rcv27, 1) == 225.0
docs_ = documents()
N_, M_ = len(docs_), len(index)
T_ = sum(len(t) for _, t in docs_)
L_ = T_ / N_
HM_ = sum(1 / i for i in range(1, M_ + 1))
Lc_ = L_ / HM_
J_ = round(M_ / Lc_)
est = zipf_estimate(N_, Lc_, J_) / 8 / 1e6
est_exact = zipf_estimate(N_, Lc_, J_, exact=True) / 8 / 1e6
pred_postings = sum(Lc_ * N_ / j for j in range(1, J_ + 1))
actual = sum(gamma_bits(g) for g in allg) / 8 / 1e6
print(f"Reuters-21578: N={N_}, M={M_}, T={T_}, L={L_:.1f}, H_M={HM_:.2f}, Lc={Lc_:.2f}, blocks={J_}; "
      f"estimate {est:.3f} MB (with exact code lengths {est_exact:.3f}); predicted postings {pred_postings:.0f}; "
      f"measured {actual:.3f} MB, {n} postings")
assert (N_, M_, T_) == (10788, 29187, 1330267)
assert round(L_, 1) == 123.3 and round(HM_, 2) == 10.86 and round(Lc_, 2) == 11.36 and J_ == 2570
assert round(est, 2) == 1.36 and round(est_exact, 2) == 1.39 and round(actual, 3) == 0.783
assert round(est / actual, 1) == 1.7 and round(rcv / 101, 1) == 2.2        # 101 MB: the text's measured size
assert round(pred_postings / 1e6, 2) == 1.03 and round(pred_postings / n, 2) == 1.42
S_ = sum(math.log2(j) / j for j in range(1, 26668))
assert round(S_, 1) == 74.8 and round(2 * 800_000 * 15 * S_ / 1e9, 2) == 1.80
assert round(T_ / n, 2) == 1.83 and round(Ed - H, 2) == 0.90

print('\n== Worked problems')
# 1. Exercise 5.2 of the course text: blocked storage with k = 8 and k = 16 on RCV1 (400,000 terms)
base = 400_000 * 19                        # dictionary as a string, bytes
for k, saved, total in ((4, 5, 7.1), (8, 13, 6.95), (16, 29, 6.875)):
    assert 3 * (k - 1) - k == saved == 2 * k - 3
    assert (base - 400_000 // k * saved) / 1e6 == total
# 2. Exercise 5.5: VB and gamma codes for the list 777, 17743, 294068, 31251336
ex = [777, 17743, 294068, 31251336]
g54 = gaps(ex)
assert g54 == [777, 16966, 276325, 30957268]
vb54 = [" ".join(f"{b:08b}" for b in vb_encode_number(g)) for g in g54]
gm54 = [gamma_encode_number(g) for g in g54]
print("Ex 5.5 binary:", [f"{g:b}" for g in g54])
print("Ex 5.5 VB:", vb54)
print("Ex 5.5 gamma:", gm54, [len(c) for c in gm54])
assert [f"{g:b}" for g in g54] == ["1100001001", "100001001000110", "1000011011101100101",
                                   "1110110000101111011010100"]
assert vb54 == ["00000110 10001001", "00000001 00000100 11000110", "00010000 01101110 11100101",
                "00001110 01100001 00111101 11010100"]
assert gm54 == ["1111111110" + "100001001", "11111111111111" + "0" + "00001001000110",
                "1" * 18 + "0" + "000011011101100101", "1" * 24 + "0" + "110110000101111011010100"]
assert [len(c) for c in gm54] == [19, 29, 37, 49] and sum(len(c) for c in gm54) == 134
assert sum(len(vb_encode_number(g)) for g in g54) == 12
bytestr = "".join(gm54)
assert len(bytestr) == 134 and math.ceil(len(bytestr) / 8) == 17 and 17 * 8 - len(bytestr) == 2   # two padding bits
padded = bytestr + "0" * (17 * 8 - len(bytestr))
blocks = [padded[i:i + 8] for i in range(0, len(padded), 8)]
assert blocks[-1] == "01010000" and blocks[0] == "11111111" and len(blocks) == 17
assert vb_decode(vb_encode(g54)) == g54 and gamma_decode("".join(gm54)) == g54
# 3. Exercise 5.6: the list 4, 10, 11, 12, 15, 62, 63, 265, 268, 270, 400
p55 = [4, 10, 11, 12, 15, 62, 63, 265, 268, 270, 400]
g55 = gaps(p55)
assert g55 == [4, 6, 1, 1, 3, 47, 1, 202, 3, 2, 130]
assert (vb_bytes(127), vb_bytes(128), vb_bytes(16383), vb_bytes(16384)) == (1, 2, 2, 3)
assert [vb_bytes(g) for g in g55] == [1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2] and sum(vb_bytes(g) for g in g55) == 13
assert sum(gamma_bits(g) for g in g55) == 63 and [gamma_bits(g) for g in g55] == [5, 5, 1, 1, 3, 11, 1, 15, 3, 3, 15]
# 4. Exercise 5.8: decode a gamma-coded gap sequence
s57 = "1110001110101011111101101111011"
d57 = gamma_decode(s57)
print("Ex 5.8:", d57, ungaps(d57))
assert d57 == [9, 6, 3, 59, 7] and ungaps(d57) == [9, 15, 18, 77, 84]
assert [gamma_encode_number(g) for g in d57] == ["1110001", "11010", "101", "11111011011", "11011"]
# 5. decoding a front-coded block and palladium's delta stream
def front_decode(s):
    n = int(s[0])
    first, rest = s[1:].split("*", 1)[0], s.split("*", 1)[1]
    head, _, tail = rest.partition("◊")
    # head = remaining characters of the first term followed by the next count
    extra = n - len(first)
    out = [first + head[:extra]]
    count, body = head[extra:], tail
    while True:
        k = int(count)
        out.append(first + body[:k])
        nxt = body[k:]
        if not nxt:
            return out
        count, _, body = nxt.partition("◊")


assert front_decode("8automat*a1◊e2◊ic3◊ion") == ["automata", "automate", "automatic", "automation"]
assert front_decode("8computer*4◊ised7◊ization4◊ized") == blk
assert ungaps(delta_decode("".join(dcodes))) == [1467, 1521, 1792, 1795, 8079]
# the textbook's example block: 40 characters as printed (39 bytes with one-byte lengths), 22 front coded
auto = ["automata", "automate", "automatic", "automation"]
assert len("".join(f"{len(t)}{t}" for t in auto)) == 40 and sum(1 + len(t) for t in auto) == 39
assert len("8automat*a1◊e2◊ic3◊ion") == 22                     # characters as printed
assert 1 + (1 + 8) + sum(1 + len(t) - 7 for t in auto[1:]) == 19     # bytes in the layout of front_coded()


# Golomb codes with any parameter b: quotient in unary, remainder in truncated binary
def golomb_encode_number(g, b):
    q, r = divmod(g - 1, b)
    c = (b - 1).bit_length()                 # ceil(log2 b)
    short = 2 ** c - b                       # this many remainders take c - 1 bits
    if b == 1:
        rem = ""                             # no remainder: the code is unary
    elif r < short:
        rem = f"{r:0{c - 1}b}" if c > 1 else ""
    else:
        rem = f"{r + short:0{c}b}"
    return "1" * q + "0" + rem


def golomb_decode(bits, b):
    out, i = [], 0
    c = (b - 1).bit_length()
    short = 2 ** c - b
    while i < len(bits):
        q = 0
        while bits[i] == "1":
            q += 1
            i += 1
        i += 1
        r = int(bits[i:i + c - 1], 2) if c > 1 else 0
        i += max(c - 1, 0)
        if b > 1 and r >= short:
            r = 2 * r + int(bits[i]) - short
            i += 1
        out.append(q * b + r + 1)
    return out


for b in range(1, 40):
    gs_ = list(range(1, 200))
    assert golomb_decode("".join(golomb_encode_number(g, b) for g in gs_), b) == gs_, b
for k in range(0, 6):                         # a power of two gives the Rice code
    assert all(golomb_encode_number(g, 2 ** k) == rice_encode_number(g, k) for g in range(1, 300))
g7 = [golomb_encode_number(g, 7) for g in (54, 6, 7, 8)]
print("Golomb b=7:", g7)
assert g7 == ["1111111" + "0" + "101", "0" + "110", "0" + "111", "10" + "00"] and 53 == 7 * 7 + 4
print("reference-pass checks ok")
