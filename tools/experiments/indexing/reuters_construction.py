"""Index construction simulated on Reuters-21578 (numbers in /library/index-construction).

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python reuters_construction.py

1. Blocked construction: the collection is cut into blocks of B postings (one posting = one
   distinct (term, docID) pair). For each block we report the number of distinct terms, which is
   the size of SPIMI's per-block dictionary, against BSBI's global term-to-termID map.
2. Dynamic indexing: documents arrive in docID order; an in-memory index holds up to n postings.
   'Auxiliary' merges it into one main index each time it fills; 'logarithmic' keeps indexes of
   sizes n, 2n, 4n, ... and merges like binary carries. Cost = postings written to disk by merges
   (writing the in-memory index out counts as well). Also records how many on-disk indexes exist.
"""
import math

from reuters_data import documents

docs = documents()
doc_terms = [sorted(set(toks)) for _, toks in docs]
P = sum(len(t) for t in doc_terms)
print(f"{len(docs)} documents, {P} postings")

# ---- 1. blocks ----
B = 100_000
blocks, cur, cur_terms = [], 0, set()
global_terms = set()
growth = []
for terms in doc_terms:
    cur += len(terms)
    cur_terms.update(terms)
    global_terms.update(terms)
    if cur >= B:
        blocks.append((cur, len(cur_terms), len(global_terms)))
        cur, cur_terms = 0, set()
if cur:
    blocks.append((cur, len(cur_terms), len(global_terms)))
print(f"\nblocks of about {B} postings: {len(blocks)}")
print("block | postings | distinct terms in block (SPIMI dictionary) | global terms so far (BSBI map)")
for i, (p, t, g) in enumerate(blocks, 1):
    print(f"{i} | {p} | {t} | {g}")
tot_block_terms = sum(t for _, t, _ in blocks)
print(f"sum of block dictionaries: {tot_block_terms} entries vs {len(global_terms)} distinct terms "
      f"({tot_block_terms / len(global_terms):.2f} x)")
print(f"merge: {len(blocks)}-way; heap of {len(blocks)} entries; each pop costs about log2({len(blocks)}) = "
      f"{math.log2(len(blocks)):.1f} comparisons")


# ---- 2. dynamic indexing ----
def simulate(n):
    aux_main, aux_cost, aux_series = 0, 0, []
    log_idx, log_cost, log_series, log_count = [], 0, [], []
    mem = 0
    added = 0
    for d, terms in enumerate(doc_terms, 1):
        mem += len(terms)
        added += len(terms)
        if mem >= n:
            # auxiliary scheme: rewrite main + aux
            aux_main += mem
            aux_cost += aux_main
            # logarithmic merging: carry
            # every merge writes its whole result; with no merge, the memory index is written as I_0
            size, level = mem, 0
            if not (log_idx and log_idx[0]):
                log_cost += size
            while level < len(log_idx) and log_idx[level]:
                size += log_idx[level]
                log_cost += size
                log_idx[level] = 0
                level += 1
            if level == len(log_idx):
                log_idx.append(0)
            log_idx[level] = size
            mem = 0
        aux_series.append(aux_cost)
        log_series.append(log_cost)
        log_count.append(sum(1 for x in log_idx if x))
    return aux_series, log_series, log_count, log_idx


for n in (10_000, 50_000):
    a, lg, cnt, final = simulate(n)
    flushes = P // n
    print(f"\nn={n}: flushes ~{flushes}; auxiliary writes {a[-1]} postings ({a[-1] / P:.1f} x P); "
          f"logarithmic writes {lg[-1]} ({lg[-1] / P:.1f} x P); final on-disk indexes {cnt[-1]} "
          f"sizes {[x for x in final if x]}; max indexes at once {max(cnt)}; "
          f"log2(P/n) = {math.log2(P / n):.1f}")
    print(f"   theory: aux ~ P^2/(2n) = {P * P / (2 * n):.0f}; log ~ P log2(P/n) = {P * math.log2(P / n):.0f}")

print('\n== Reference pass (Nov 2026)')
# -- disk arithmetic: the article's illustrative disk and the textbook's Table 4.1
def disk_seconds(n_bytes, n_seeks, seek_s, bytes_per_s):
    return n_seeks * seek_s + n_bytes / bytes_per_s


PAIRS, PAIR_BYTES = 10 ** 8, 8                         # RCV1: 100 million pairs of 8 bytes
seq_article = disk_seconds(PAIRS * PAIR_BYTES, 0, 5e-3, 100e6)
seq_text = disk_seconds(PAIRS * PAIR_BYTES, 0, 5e-3, 1 / 2e-8)        # Table 4.1: 0.02 microseconds per byte
rand = disk_seconds(0, PAIRS, 5e-3, 100e6)
print(f"sequential {seq_article:.0f} s (article's disk), {seq_text:.0f} s (Table 4.1); random {rand:.0f} s "
      f"= {rand / 86400:.2f} days")
assert (round(seq_article), round(seq_text), round(rand)) == (8, 16, 500000) and round(rand / 86400, 2) == 5.79

# -- cost of BSBI and SPIMI on the Reuters blocks above
assert len(blocks) == 8 and sum(p for p, _, _ in blocks) == P == 725793
E = tot_block_terms                                   # (term, block) entries = dictionary entries written
assert E == 80987 and len(global_terms) == 29187
sort_pairs = sum(p * math.log2(p) for p, _, _ in blocks)          # BSBI: n log2 n per block of pairs
sort_terms = sum(t * math.log2(t) for _, t, _ in blocks)          # SPIMI: m log2 m per block of terms
heap = E * math.log2(len(blocks))                                 # merge: one pop per entry, 8-way
print(f"BSBI pair sorts ~ {sort_pairs / 1e6:.2f} M comparisons; SPIMI term sorts ~ {sort_terms / 1e6:.2f} M; "
      f"merge heap ~ {heap / 1e6:.2f} M; ratio of the sorts {sort_pairs / sort_terms:.1f}")
assert round(sort_pairs / 1e6, 1) == 12.0 and round(sort_terms / 1e6, 2) == 1.08 and round(heap / 1e6, 2) == 0.24
assert round(sort_pairs / sort_terms) == 11 and round(P * math.log2(P) / 1e6, 1) == 14.1
assert max(t for _, t, _ in blocks) == 11342


# -- logarithmic merging with flushes of exactly n postings (unit n = 1)
def flush_costs(j_max):
    """Postings written at each flush (in units of n), and the set of index levels afterwards."""
    levels, out = set(), []
    for j in range(1, j_max + 1):
        size, level, cost = 1, 0, 0
        if 0 not in levels:
            cost += 1                       # written as I_0
        while level in levels:
            size += 2 ** level
            cost += size                    # each merge writes its whole result
            levels.remove(level)
            level += 1
        levels.add(level)
        out.append((cost, sorted(levels)))
    return out


fc = flush_costs(2 ** 12)
assert [c for c, _ in fc[:8]] == [1, 2, 1, 6, 1, 2, 1, 14] and sum(c for c, _ in fc[:8]) == 28
assert sum(range(1, 9)) == 36 == 8 * 9 // 2
for j, (c, lv) in enumerate(fc, 1):
    v = (j & -j).bit_length() - 1                      # trailing zeros of j
    assert c == (1 if v == 0 else 2 ** (v + 1) - 2)
    assert lv == [i for i in range(j.bit_length()) if j >> i & 1]      # binary digits of j
    assert len(lv) == bin(j).count("1") <= j.bit_length()
for k in range(1, 13):
    tot = sum(c for c, _ in fc[:2 ** k])
    assert 2 * tot == 2 ** k * (2 * k + 1)             # total = n 2^k (k + 1/2)
    assert 2 ** k * (2 ** k + 1) // 2 == sum(range(1, 2 ** k + 1))     # auxiliary: n j (j + 1) / 2
run = 0
for j, (c, _) in enumerate(fc, 1):                     # upper bound for every j: at most floor(log2 j) + 1 writes each
    run += c
    assert run <= j * j.bit_length()
assert fc[10][1] == [0, 1, 3] and fc[5][1] == [1, 2]   # after flushes 11 and 6
# Reuters: 72 flushes, each posting written at most floor(log2 72) + 1 = 7 times
a10, l10, c10, _ = simulate(10_000)
assert (a10[-1], l10[-1]) == (26446888, 4468908) and max(c10) == 6
assert l10[-1] <= P * 7 and (72).bit_length() == 7 and round(P * 7 / 1e6, 2) == 5.08

print('\n== Worked problems')
# 1. adapted from Exercise 4.1 of the textbook, with new numbers: T log2 T comparisons, two seeks each,
#    4 ms per seek, T = 10^9
T1 = 10 ** 9
comps = T1 * math.log2(T1)
secs = comps * 2 * 4e-3
print(f"Problem 1: log2 T = {math.log2(T1):.2f}; {comps:.3g} comparisons; {secs:.3g} s = {secs / 86400:.0f} days")
assert round(math.log2(T1), 2) == 29.90 and round(comps / 1e10, 2) == 2.99 and round(secs / 1e8, 2) == 2.39
assert round(secs / 86400) == 2768 and round(secs / 86400 / 365.25, 1) == 7.6
assert round(comps * 1e-8) == 299                                  # in memory at 10^-8 s per operation
# 2. the Arctic sentences indexed dynamically with room for n = 6 postings
arctic = {1: "arctic sea ic declin climat warm".split(), 2: "warm climat threaten arctic seabird food".split(),
          3: "climat model predict warmer winter europ".split(), 4: "seabird arctic field guid".split()}
assert [len(set(t)) for t in arctic.values()] == [6, 6, 6, 4]


def idx(ds):
    out = {}
    for d in ds:
        for t in arctic[d]:
            out.setdefault(t, []).append(d)
    return out


I1, I0, mem = idx([1, 2]), idx([3]), idx([4])         # after flush 3 (binary 11) and document 4 in memory
per_index = [sorted(set(i.get("arctic", [])) & set(i.get("seabird", []))) for i in (I1, I0, mem)]
assert per_index == [[2], [], [4]]
assert I1["arctic"] == [1, 2] and I1["seabird"] == [2] and mem["arctic"] == [4] and mem["seabird"] == [4]
assert "arctic" not in I0 and "seabird" not in I0
result = sorted(d for r in per_index for d in r)
assert result == [2, 4]
invalid = [0, 1, 0, 0]                                 # document 2 deleted
assert [d for d in result if not invalid[d - 1]] == [4]
assert sum(len(i.get("arctic", [])) for i in (I1, I0, mem)) == 3    # df still counts the deleted posting
assert [6 * c for c, _ in fc[:3]] == [6, 12, 6] and 6 + 12 + 6 == 24     # postings written at flushes 1 to 3
# 3. sixteen flushes
assert sum(c for c, _ in fc[:16]) == 72 and sum(range(1, 17)) == 136     # logarithmic; auxiliary n + 2n + ... + 16n
assert fc[12][1] == [0, 2, 3] and fc[11][0] == 6 and fc[15][0] == 30
print("reference-pass checks ok")
