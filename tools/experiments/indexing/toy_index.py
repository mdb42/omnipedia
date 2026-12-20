"""The four-document example of /library/inverted-index and /library/index-construction.

The documents are the thesis student's four Arctic sentences from /library/search-engine-architecture,
analyzed as there: lowercase, runs of letters, that article's stop list, original Porter stemmer.

Prints the (term, docID) pairs, the index with term frequencies and positions, a binary-search
trace in the sorted dictionary, and BSBI and SPIMI traces with two blocks of two documents.
Run from the repository root or anywhere:  python toy_index.py
"""
import heapq
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "app"))
from porter import stem  # noqa: E402  (original Porter algorithm)

DOCS = {
    1: "Arctic sea ice is declining as the climate warms.",
    2: "A warming climate threatens Arctic seabirds and their food.",
    3: "Climate models predict warmer winters in Europe.",
    4: "Seabirds of the Arctic: a field guide.",
}
STOP = {"a", "and", "as", "in", "is", "of", "the", "their"}


def analyze(text):
    """(term, position) pairs; positions count every token, including removed stop words."""
    out = []
    for pos, tok in enumerate(re.findall(r"[a-z]+", text.lower()), 1):
        if tok not in STOP:
            out.append((stem(tok), pos))
    return out


pairs = [(t, d) for d in DOCS for t, _ in analyze(DOCS[d])]
print("pairs in document order:", pairs)
print("sorted:", sorted(set(pairs)))

index = {}
for d in DOCS:
    for t, pos in analyze(DOCS[d]):
        index.setdefault(t, {}).setdefault(d, []).append(pos)
print("\nterm | df | docIDs | (docID: tf) | (docID: positions)")
for t in sorted(index):
    p = index[t]
    print(t, len(p), list(p), [(d, len(v)) for d, v in p.items()], [(d, v) for d, v in p.items()])

# incidence-matrix density, and the effect of a repeated word on pairs and postings
print(f"\nincidence matrix: {len(index)} terms x {len(DOCS)} docs = {len(index) * len(DOCS)} cells, "
      f"{len(set(pairs))} ones ({len(set(pairs)) / (len(index) * len(DOCS)):.1%})")
VARIANT = {**DOCS, 1: "Arctic sea ice is declining as the sea warms."}
vpairs = [(t, d) for d in VARIANT for t, _ in analyze(VARIANT[d])]
print(f"variant d1 {VARIANT[1]!r}: {len(vpairs)} pairs, {len(set(vpairs))} postings")
print("phrase 'warming climate' (warm then climat at the next position):",
      [d for d in DOCS if any(p + 1 in index['climat'].get(d, []) for p in index['warm'].get(d, []))])

# binary search in the sorted dictionary
terms = sorted(index)
for q in ("warm", "ocean", "sea"):
    lo, hi, steps = 0, len(terms) - 1, []
    found = None
    while lo <= hi:
        mid = (lo + hi) // 2
        steps.append((lo, hi, mid, terms[mid]))
        if terms[mid] == q:
            found = mid
            break
        if terms[mid] < q:
            lo = mid + 1
        else:
            hi = mid - 1
    print(f"\nbinary search for {q!r}: {steps} -> {found}")

# Reuters-style sizes of the incidence matrix vs postings are in reuters_compression.py

# ---- BSBI: global termIDs in order of first appearance, blocks of two documents ----
print("\n=== BSBI ===")
tid = {}
for t, _ in pairs:
    tid.setdefault(t, len(tid) + 1)
print("termIDs:", tid)
blocks = [[1, 2], [3, 4]]
runs = []
for b, ds in enumerate(blocks, 1):
    bp = [(tid[t], d) for t, d in pairs if d in ds]
    print(f"block {b} pairs in parse order: {bp}")
    bp = sorted(set(bp))
    print(f"block {b} sorted: {bp}")
    run = {}
    for t, d in bp:
        run.setdefault(t, []).append(d)
    print(f"block {b} postings by termID: {sorted(run.items())}")
    runs.append(sorted(run.items()))

print("merge (priority queue of each block's next termID):")
heap = [(run[0][0], b, 0) for b, run in enumerate(runs)]
heapq.heapify(heap)
merged = {}
step = 0
while heap:
    t, b, i = heapq.heappop(heap)
    step += 1
    merged.setdefault(t, []).extend(runs[b][i][1])
    print(f"  step {step}: pop termID {t} from block {b + 1} -> {merged[t]}")
    if i + 1 < len(runs[b]):
        heapq.heappush(heap, (runs[b][i + 1][0], b, i + 1))
inv = {v: k for k, v in tid.items()}
print("final:", [(t, inv[t], merged[t]) for t in sorted(merged)])

# ---- SPIMI: per-block dictionaries of terms, no termIDs, no sort of pairs ----
print("\n=== SPIMI ===")
sruns = []
for b, ds in enumerate(blocks, 1):
    dic = {}
    log = []
    for d in ds:
        for t, _ in analyze(DOCS[d]):
            if t not in dic:
                dic[t] = [d]
                log.append(f"{t}: new list [{d}]")
            elif dic[t][-1] != d:
                dic[t].append(d)
                log.append(f"{t}: append {d}")
            else:
                log.append(f"{t}: already ends with {d}")
    print(f"block {b} trace: {log}")
    print(f"block {b} dictionary in insertion order: {list(dic.items())}")
    print(f"block {b} written in term order: {sorted(dic.items())}")
    sruns.append(sorted(dic.items()))
heap = [(run[0][0], b, 0) for b, run in enumerate(sruns)]
heapq.heapify(heap)
sm = {}
while heap:
    t, b, i = heapq.heappop(heap)
    sm.setdefault(t, []).extend(sruns[b][i][1])
    if i + 1 < len(sruns[b]):
        heapq.heappush(heap, (sruns[b][i + 1][0], b, i + 1))
print("final:", sorted(sm.items()))
assert {inv[t]: v for t, v in merged.items()} == sm == {t: list(p) for t, p in index.items()}

# ---- MapReduce partition by term range a-f, g-p, q-z, two parsers (docs 1-2 and 3-4) ----
print("\n=== MapReduce ===")
parts = [("a-f", "a", "f"), ("g-p", "g", "p"), ("q-z", "q", "z")]
for p, ds in enumerate(blocks, 1):
    for name, lo, hi in parts:
        seg = [(t, d) for t, d in pairs if d in ds and lo <= t[0] <= hi]
        print(f"parser {p} segment {name}: {seg}")
for name, lo, hi in parts:
    print(f"inverter {name}: {sorted((t, sm[t]) for t in sm if lo <= t[0] <= hi)}")

if __name__ == "__main__":
    print('\n== Reference pass (Nov 2026)')
    import math

    # -- examples on the page, pinned
    assert len(index) == 16 and len(set(pairs)) == 22 and len(pairs) == 22
    assert (len(vpairs), len(set(vpairs))) == (22, 21)
    assert sum(1 for t in index if len(index[t]) == 1) == 12

    def probes(sorted_terms, q):
        """Positions inspected by the binary search above, and the position found (or None)."""
        lo_, hi_, seen = 0, len(sorted_terms) - 1, []
        while lo_ <= hi_:
            mid_ = (lo_ + hi_) // 2
            seen.append(mid_)
            if sorted_terms[mid_] == q:
                return seen, mid_
            if sorted_terms[mid_] < q:
                lo_ = mid_ + 1
            else:
                hi_ = mid_ - 1
        return seen, None

    assert probes(terms, "warm") == ([7, 11, 13], 13)
    assert probes(terms, "ocean") == ([7, 11, 9, 8], None)
    # the bound floor(log2 M) + 1 on probes, checked for every dictionary size up to 2,000
    for m in range(1, 2001):
        words = list(range(m))
        worst = max(len(probes(words, q)[0]) for q in list(words) + [-1, m, 0.5])
        assert worst == math.floor(math.log2(m)) + 1, m
    worst16 = max(len(probes(terms, q)[0]) for q in terms)
    print("most probes for a term among the 16:", worst16, "; bounds for 16, 29,187 and 400,000 terms:",
          [math.floor(math.log2(m)) + 1 for m in (16, 29187, 400000)])
    assert worst16 == 5 and [math.floor(math.log2(m)) + 1 for m in (16, 29187, 400000)] == [5, 15, 19]

    print("\n-- Worked problems")

    def build(docs):
        ix = {}
        for d, text in docs.items():
            for w in text.split():
                ix.setdefault(w, set()).add(d)
        return {t: sorted(ix[t]) for t in sorted(ix)}

    # Exercise 1.1 of Manning, Raghavan and Schütze (2008)
    ex11 = build({1: "new home sales top forecasts", 2: "home sales rise in july",
                  3: "increase in home sales in july", 4: "july new home sales rise"})
    print("Exercise 1.1:", ex11)
    assert ex11 == {"forecasts": [1], "home": [1, 2, 3, 4], "in": [2, 3], "increase": [3], "july": [2, 3, 4],
                    "new": [1, 4], "rise": [2, 4], "sales": [1, 2, 3, 4], "top": [1]}
    n_pairs = sum(len(t.split()) for t in ("new home sales top forecasts", "home sales rise in july",
                                           "increase in home sales in july", "july new home sales rise"))
    assert (n_pairs, sum(map(len, ex11.values())), len(ex11)) == (21, 20, 9)

    # Exercises 1.2 and 1.3
    ex12 = build({1: "breakthrough drug for schizophrenia", 2: "new schizophrenia drug",
                  3: "new approach for treatment of schizophrenia", 4: "new hopes for schizophrenia patients"})
    print("Exercise 1.2:", ex12)
    for t, p in ex12.items():
        print(f"  {t:14s}", " ".join("1" if d in p else "0" for d in (1, 2, 3, 4)))
    assert ex12 == {"approach": [3], "breakthrough": [1], "drug": [1, 2], "for": [1, 3, 4], "hopes": [4],
                    "new": [2, 3, 4], "of": [3], "patients": [4], "schizophrenia": [1, 2, 3, 4], "treatment": [3]}
    ones = sum(map(len, ex12.values()))
    assert (len(ex12), ones, f"{ones / 40:.0%}") == (10, 18, "45%")
    a = sorted(set(ex12["schizophrenia"]) & set(ex12["drug"]))
    b_ = sorted(set(ex12["for"]) - (set(ex12["drug"]) | set(ex12["approach"])))
    print("Exercise 1.3: a", a, " b", b_)
    assert a == [1, 2] and b_ == [4]

    # Matrix against postings: sizes and the break-even density
    Mr, Nr, Pr = 29187, 10788, 725793
    cells = Mr * Nr
    print(f"Reuters: {cells:,} cells; matrix {cells / 8 / 1e6:.1f} MB; postings at 4 bytes {Pr * 4 / 1e6:.1f} MB; "
          f"ratio {cells / 8 / (Pr * 4):.1f}; density {Pr / cells:.4%}; break-even 1/32 = {1 / 32:.3%}")
    assert cells == 314869356 and f"{cells / 8 / 1e6:.1f}" == "39.4" and f"{Pr * 4 / 1e6:.1f}" == "2.9"
    assert f"{cells / 8 / (Pr * 4):.1f}" == "13.6" and f"{Pr / cells:.2%}" == "0.23%"
    toy_cells, toy_ones = len(index) * len(DOCS), len(set(pairs))
    print(f"Arctic: matrix {toy_cells} bits = {toy_cells // 8} bytes; postings {toy_ones * 4} bytes; density {toy_ones / toy_cells:.1%}")
    assert (toy_cells // 8, toy_ones * 4, f"{toy_ones / toy_cells:.1%}") == (8, 88, "34.4%")
    # the article's million-document collection: these three figures are arithmetic on its stated sizes
    big_m, big_n, big_tokens = 500_000, 1_000_000, 1_000_000 * 1_000
    print(f"million documents: matrix {big_m * big_n / 8 / 1e9:.1f} GB; postings at most {big_tokens * 4 / 1e9:.0f} GB; "
          f"density at most {big_tokens / (big_m * big_n):.1%}")
    # break-even: postings (32 bits each) are smaller than the matrix exactly when density < 1/32, on random sizes
    import random
    rng = random.Random(0)
    for _ in range(10000):
        m_, n_ = rng.randint(1, 400), rng.randint(1, 400)
        p_ = rng.randint(0, m_ * n_)
        assert (32 * p_ < m_ * n_) == (p_ / (m_ * n_) < 1 / 32)
    assert (32 * Pr < cells) and not (32 * toy_ones < toy_cells)

    # Binary search traces
    for q in ("field", "winter", "zebra"):
        seen, found = probes(terms, q)
        print(f"binary search for {q!r}: probes {[(i, terms[i]) for i in seen]} -> {found}")
    assert probes(terms, "field") == ([7, 3, 5, 4], 4)
    assert probes(terms, "winter") == ([7, 11, 13, 14, 15], 15)
    assert probes(terms, "zebra") == ([7, 11, 13, 14, 15], None)
    prefix = [t for t in terms if t.startswith("sea")]
    assert prefix == ["sea", "seabird"] and terms.index("sea") == 10
