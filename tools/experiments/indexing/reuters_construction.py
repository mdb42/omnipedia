"""Index construction simulated on Reuters-21578 (numbers in /wiki/index-construction).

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
