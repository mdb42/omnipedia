"""Dictionary layouts measured on the Reuters-21578 vocabulary (numbers in /wiki/dictionary-compression).

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python dictionary_compression.py

Moved here from reuters_compression.py and compression_examples.py when the article
"Dictionary Compression" was split out of /wiki/index-compression: the fixed-width, string,
blocked and front-coded layouts, the real block computer..computerized, the textbook's
automat block, decoding a front-coded block, and Exercise 5.2 of the course text.
"""
import math

from reuters_data import build_index, documents

index = build_index(documents())
terms = sorted(index)
M = len(terms)

# ---- dictionary ----
L = sum(len(t) for t in terms)
avg = L / M
ptr = math.ceil(math.log2(L) / 8)
longest = max(len(t) for t in terms)
print(f"\ndictionary: M={M}, total chars {L}, average {avg:.2f}, longest {longest}, "
      f"term pointer needs {math.log2(L):.1f} bits -> {ptr} bytes")
fixed = M * (20 + 4 + 4)
over20 = sum(len(t) > 20 for t in terms)
string = M * (4 + 4 + ptr) + L
print(f"fixed width 28 B/term: {fixed} B = {fixed / 1e3:.1f} kB  ({over20} terms longer than 20 chars)")
print(f"as a string: {string} B = {string / 1e3:.1f} kB  ({string / M:.2f} B/term)")


def blocked(k):
    nblocks = math.ceil(M / k)
    return M * (4 + 4) + nblocks * ptr + M * 1 + L


def front_coded(k):
    """Blocks of k sorted terms. Per block: 1 byte prefix length p, then the first term as
    1 length byte + its characters; each later term as 1 byte for its suffix length + the
    characters after the block's common prefix. Plus 4 B df and 4 B postings pointer per term
    and one term pointer per block."""
    total = M * 8 + math.ceil(M / k) * ptr
    for i in range(0, M, k):
        blk = terms[i:i + k]
        p = len(_lcp(blk))
        total += 1 + 1 + len(blk[0])
        total += sum(1 + len(t) - p for t in blk[1:])
    return total


def _lcp(ws):
    a, b = min(ws), max(ws)
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[:i]


for k in (2, 4, 8, 16):
    print(f"blocking k={k}: {blocked(k)} B = {blocked(k) / 1e3:.1f} kB;  "
          f"with front coding: {front_coded(k)} B = {front_coded(k) / 1e3:.1f} kB")
print(f"the textbook's 4-term example block: {_lcp(['automata', 'automate', 'automatic', 'automation'])}")

# a real block from the dictionary
for i in range(0, M, 4):
    blk = terms[i:i + 4]
    if blk[0].startswith("comput"):
        print("block", i // 4, blk, "common prefix", _lcp(blk))

# front coding of the real block computer..computerized, in the article's notation
blk = ["computer", "computerised", "computerization", "computerized"]
p = "computer"
s = f"{len(blk[0])}{p}*{blk[0][len(p):]}" + "".join(f"{len(t) - len(p)}◊{t[len(p):]}" for t in blk[1:])
plain = "".join(f"{len(t)}{t}" for t in blk)
print(f"\nblocked: {plain} ({sum(1 + len(t) for t in blk)} bytes: one length byte per term)")
print(f"front coded: {s}")
print("bytes (layout of front_coded): prefix-length 1 + first term (1 + 8) + "
      f"{' + '.join(f'(1 + {len(t) - len(p)})' for t in blk[1:])} = "
      f"{1 + 1 + 8 + sum(1 + len(t) - len(p) for t in blk[1:])}")

print('\n== Reference pass (Nov 2026)')
# the numbers of the article, from the computations above
assert (M, L, round(avg, 2), ptr, over20) == (29187, 203992, 6.99, 3, 4) and math.ceil(math.log2(L)) == 18
assert [round(x / 1e3, 1) for x in (fixed, string, blocked(4), front_coded(4))] == [817.2, 525.0, 488.6, 422.5]
assert string == 525049 and round(string / M, 2) == 17.99
assert (round(front_coded(8) / 1e3, 1), round(front_coded(16) / 1e3, 1)) == (412.1, 412.3)
i0 = terms.index("computer")
assert i0 % 4 == 0 and terms[i0:i0 + 4] == blk and _lcp(blk) == "computer"
assert sum(1 + len(t) for t in blk) == 51 and 1 + 1 + 8 + sum(1 + len(t) - len(p) for t in blk[1:]) == 28
assert s == "8computer*4◊ised7◊ization4◊ized"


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
# the textbook's example block: 40 characters as printed (39 bytes with one-byte lengths), 22 front coded
auto = ["automata", "automate", "automatic", "automation"]
assert len("".join(f"{len(t)}{t}" for t in auto)) == 40 and sum(1 + len(t) for t in auto) == 39
assert len("8automat*a1◊e2◊ic3◊ion") == 22                     # characters as printed
assert 1 + (1 + 8) + sum(1 + len(t) - 7 for t in auto[1:]) == 19     # bytes in the layout of front_coded()

print('\n== Worked problems')
# 1. Exercise 5.2 of the course text: blocked storage with k = 8 and k = 16 on RCV1 (400,000 terms)
base = 400_000 * 19                        # dictionary as a string, bytes
for k, saved, total in ((4, 5, 7.1), (8, 13, 6.95), (16, 29, 6.875)):
    assert 3 * (k - 1) - k == saved == 2 * k - 3
    assert (base - 400_000 // k * saved) / 1e6 == total
print("reference-pass checks ok")
