"""The four-document example of /wiki/inverted-index and /wiki/index-construction.

The documents are the thesis student's four Arctic sentences from /wiki/search-engine-architecture,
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
