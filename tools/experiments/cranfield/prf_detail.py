"""Further numbers for the pseudo-relevance-feedback article (cranfb.py has the main table).

- the expansion-term scoring for query 2, every intermediate value;
- per-query change in AP for the article's first setting, and how it depends on the number of
  relevant documents among the top k (data/prf.json, for the figure);
- a grid over k and the number of expansion terms, with the setting chosen on the development
  queries of cranexp.py's split and reported on the test queries;
- Croft and Harper's probabilistic feedback (RSJ weights from the top k, no expansion);
- query 134 in detail: which top documents the expansion terms come from, and where the
  relevant documents rank before and after.

Run from this directory: python prf_detail.py
"""
import collections
import json
import math
import random
from pathlib import Path

from cranexp import queries, qrels, postings, df, N, docs, dlen, avgdl, bm25, bim, ap, mean, randtest

qids = sorted(queries, key=int)


def idf(t):
    return math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))


def rank(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def expansion_scores(q, top):
    """Summed length-normalized frequency in the top documents, times IDF (as cranfb.prf)."""
    tf = collections.Counter()
    for d in top:
        L = len(docs[d])
        for t, x in collections.Counter(docs[d]).items():
            tf[t] += x / L
    return {t: (v, idf(t), v * idf(t)) for t, v in tf.items()}


def prf(q, k=10, nterms=10, weight=0.5):
    """Identical to cranfb.prf; returns the ranking and the expansion terms."""
    top = bm25(q)[:k]
    cand = expansion_scores(q, top)
    qset = set(q)
    exp = [t for t, _ in sorted(cand.items(), key=lambda x: -x[1][2]) if t not in qset][:nterms]
    sc = collections.defaultdict(float)
    for terms, wt in ((q, 1.0), (exp, weight)):
        for t in terms:
            if t not in postings:
                continue
            w = idf(t)
            for d, c in postings[t].items():
                sc[d] += wt * w * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[d] / avgdl))
    return rank(sc), exp


def croft_harper(q, k=10, base="bm25"):
    """RSJ weights estimated from the top k as if they were relevant; no expansion."""
    first = bm25(q) if base == "bm25" else bim(q)
    top = set(first[:k])
    S = len(top)
    w = {}
    for t in set(q):
        if t not in postings:
            continue
        s = sum(1 for d in top if d in postings[t])
        w[t] = math.log(((s + .5) / (S - s + .5)) / ((df[t] - s + .5) / (N - df[t] - S + s + .5)))
    sc = collections.defaultdict(float)
    if base == "bim":
        for t, wt in w.items():
            for d in postings[t]:
                sc[d] += wt
    else:
        for t in q:
            if t not in w:
                continue
            for d, c in postings[t].items():
                sc[d] += w[t] * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[d] / avgdl))
    return rank(sc)


def summary(name, A, B):
    w = sum(1 for x, y in zip(A, B) if y > x + 1e-9)
    l = sum(1 for x, y in zip(A, B) if y < x - 1e-9)
    print(f"{name:40s} MAP {mean(A):.4f} -> {mean(B):.4f}  improved {w} harmed {l}  p {randtest(A, B):.4f}")


if __name__ == "__main__":
    base = {q: ap(bm25(queries[q]), qrels[q]) for q in qids}
    A = [base[q] for q in qids]

    # 1. query 2 trace
    q = "2"
    top = bm25(queries[q])[:10]
    sc = expansion_scores(queries[q], top)
    print(f"query 2: {' '.join(queries[q])}; top 10 {top}; relevant in top 10:",
          sum(1 for d in top if qrels[q].get(d, 0) > 0), "AP before", round(base[q], 3))
    print("  lengths of top 10:", [len(docs[d]) for d in top])
    order = sorted(sc.items(), key=lambda x: -x[1][2])
    print("  top candidates (term, in query?, summed tf/L, idf, score, docs containing):")
    for t, (v, i, s) in order[:22]:
        print(f"   {t:10s} {'Q' if t in queries[q] else ' '} {v:.4f} {i:.3f} {s:.4f} {sum(1 for d in top if t in postings and d in postings[t])}")
    r2, e2 = prf(queries[q])
    print("  expansion", e2, "AP after", round(ap(r2, qrels[q]), 3))

    # 2. per-query changes for the first setting
    after = {q: ap(prf(queries[q])[0], qrels[q]) for q in qids}
    B = [after[q] for q in qids]
    summary("PRF k=10, 10 terms, weight 0.5", A, B)
    relk = {q: sum(1 for d in bm25(queries[q])[:10] if qrels[q].get(d, 0) > 0) for q in qids}
    groups = collections.defaultdict(list)
    for q in qids:
        groups[min(relk[q], 5)].append(after[q] - base[q])
    for g in sorted(groups):
        v = groups[g]
        print(f"  relevant in top 10 = {g}{'+' if g == 5 else ''}: {len(v)} queries, mean change {mean(v):+.4f}, "
              f"improved {sum(1 for x in v if x > 1e-9)}, harmed {sum(1 for x in v if x < -1e-9)}")
    deltas = sorted(after[q] - base[q] for q in qids)
    print("  largest loss", round(deltas[0], 3), "largest gain", round(deltas[-1], 3),
          "unchanged", sum(1 for x in deltas if abs(x) <= 1e-9))

    # 3. grid, dev/test (same split as cranexp.py)
    rng = random.Random(7)
    sh = qids[:]
    rng.shuffle(sh)
    dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    ks, ns, ws = [3, 5, 10, 20], [5, 10, 20, 30], [0.25, 0.5, 1.0]
    grid = {}
    cache = {}
    for k in ks:
        for n in ns:
            for w in ws:
                grid[(k, n, w)] = {q: ap(prf(queries[q], k, n, w)[0], qrels[q]) for q in qids}
    print("  grid, all queries, weight 0.5 (rows k, columns n terms):")
    for k in ks:
        print("   k", k, " ".join(f"{mean(list(grid[(k, n, 0.5)].values())):.3f}" for n in ns))
    print("  grid, all queries, weight 0.25:")
    for k in ks:
        print("   k", k, " ".join(f"{mean(list(grid[(k, n, 0.25)].values())):.3f}" for n in ns))
    best = max(grid, key=lambda s: mean([grid[s][q] for q in dev]))
    print("  chosen on dev:", best, "dev MAP", round(mean([grid[best][q] for q in dev]), 4),
          "dev baseline", round(mean([base[q] for q in dev]), 4))
    print("  test: baseline", round(mean([base[q] for q in test]), 4), "first setting",
          round(mean([grid[(10, 10, 0.5)][q] for q in test]), 4), "chosen", round(mean([grid[best][q] for q in test]), 4))
    summary("  test queries, chosen setting", [base[q] for q in test], [grid[best][q] for q in test])

    # 4. Croft and Harper
    for k in (5, 10):
        summary(f"Croft-Harper on BM25, top {k}", A, [ap(croft_harper(queries[q], k), qrels[q]) for q in qids])
    Abim = [ap(bim(queries[q]), qrels[q]) for q in qids]
    summary("Croft-Harper on BIM, top 10", Abim, [ap(croft_harper(queries[q], 10, "bim"), qrels[q]) for q in qids])

    # 5. query 134
    q = "134"
    r0 = bm25(queries[q])
    r1, e1 = prf(queries[q])
    top = r0[:10]
    print(f"\nquery 134: {' '.join(queries[q])}")
    print("  top 10 before:", [(d, qrels[q].get(d, 0)) for d in top])
    print("  top 10 after: ", [(d, qrels[q].get(d, 0)) for d in r1[:10]])
    for t in e1:
        print(f"   {t:10s} in {sum(1 for d in top if d in postings[t])} of top 10; in the relevant one: "
              f"{any(d in postings[t] for d in top if qrels[q].get(d, 0) > 0)}")
    rel = sorted((d for d, g in qrels[q].items() if g > 0), key=int)
    print("  relevant ranks before -> after:", [(d, r0.index(d) + 1, r1.index(d) + 1) for d in rel])
    print("  AP", round(ap(r0, qrels[q]), 3), "->", round(ap(r1, qrels[q]), 3))

    # 6. the unit's running queries: 185 (panel flutter) and 180 (scale height, the query of the
    #    relevance-feedback article), with the first setting
    for q in ("180", "185"):
        r0 = bm25(queries[q])
        r1, e1 = prf(queries[q])
        top = r0[:10]
        print(f"\nquery {q}: {' '.join(queries[q])}")
        print("  top 10 before (doc, grade):", [(d, qrels[q].get(d, 0)) for d in top],
              "relevant:", sum(1 for d in top if qrels[q].get(d, 0) > 0))
        sc = expansion_scores(queries[q], top)
        print("  expansion terms (term, summed tf/L, idf, score, in top 10, in relevant of top 10):")
        for t in e1:
            v, i, s = sc[t]
            print(f"   {t:12s} {v:.4f} {i:.3f} {s:.3f} {sum(1 for d in top if d in postings[t])} "
                  f"{sum(1 for d in top if d in postings[t] and qrels[q].get(d, 0) > 0)}")
        rel = sorted((d for d, g in qrels[q].items() if g > 0), key=int)
        print("  relevant ranks (doc, before, after):", [(d, r0.index(d) + 1, r1.index(d) + 1) for d in rel])
        print("  AP", round(ap(r0, qrels[q]), 3), "->", round(ap(r1, qrels[q]), 3))

    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "prf.json").write_text(json.dumps({
        "qids": qids, "before": [round(base[q], 10) for q in qids], "after": [round(after[q], 10) for q in qids],
        "rel_in_top10": [relk[q] for q in qids],
        "grid_k": ks, "grid_n": ns,
        "grid_w05": [[round(mean(list(grid[(k, n, 0.5)].values())), 5) for n in ns] for k in ks]}, indent=0),
        encoding="utf-8")
