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
    p = randtest(A, B)
    print(f"{name:40s} MAP {mean(A):.4f} -> {mean(B):.4f}  improved {w} harmed {l}  p {p:.4f}")
    return mean(A), mean(B), w, l, p


if __name__ == "__main__" and "reference" not in __import__("sys").argv:   # `reference`: only the last block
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
    # asserts: query 2's table and expansion, as the pseudo-relevance-feedback article prints them
    assert sum(1 for d in top if qrels[q].get(d, 0) > 0) == 5 and f"{base[q]:.3f}" == "0.223" and f"{ap(r2, qrels[q]):.3f}" == "0.249"
    q2_rows = [(t, t in queries[q], f"{v:.4f}", f"{i:.3f}", f"{s:.3f}", sum(1 for d in top if d in postings[t]))
               for t, (v, i, s) in order[:17]]
    assert q2_rows == [
        ("aircraft", True, "0.2236", "2.975", "0.665", 8), ("aeroelast", True, "0.1351", "4.327", "0.585", 5),
        ("structur", True, "0.1721", "2.567", "0.442", 4), ("flight", True, "0.1788", "2.336", "0.418", 8),
        ("high", True, "0.1585", "1.779", "0.282", 6), ("aerodynam", False, "0.1272", "2.055", "0.261", 6),
        ("speed", True, "0.1666", "1.566", "0.261", 6), ("thermo", False, "0.0426", "5.992", "0.255", 1),
        ("dure", False, "0.0721", "3.323", "0.240", 3), ("model", False, "0.1043", "2.066", "0.215", 5),
        ("problem", True, "0.1419", "1.466", "0.208", 7), ("research", False, "0.0647", "3.176", "0.206", 4),
        ("plant", False, "0.0329", "5.741", "0.189", 1), ("angular", False, "0.0323", "5.741", "0.185", 1),
        ("airplan", False, "0.0459", "3.827", "0.176", 2), ("wing", False, "0.0938", "1.822", "0.171", 3),
        ("control", False, "0.0537", "3.126", "0.168", 5)], q2_rows
    assert e2 == ["aerodynam", "thermo", "dure", "model", "research", "plant", "angular", "airplan", "wing", "control"]

    # 2. per-query changes for the first setting
    after = {q: ap(prf(queries[q])[0], qrels[q]) for q in qids}
    B = [after[q] for q in qids]
    first = summary("PRF k=10, 10 terms, weight 0.5", A, B)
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
    # BM25's precision by rank band over all queries (the article's reading of the weight-0.25 grid)
    prec = lambda a, b: mean([sum(1 for d in bm25(queries[q])[a:b] if qrels[q].get(d, 0) > 0) / (b - a) for q in qids])
    p13, p110, p1120 = prec(0, 3), prec(0, 10), prec(10, 20)
    print(f"  BM25 precision over {len(qids)} queries: ranks 1-3 {p13:.4f}, 1-10 {p110:.4f}, 11-20 {p1120:.4f}")
    # asserts: the results paragraph, the grouping table and the precision bands, as the article prints them
    assert len(qids) == 225 and [f"{x:.4f}" for x in first[:2]] == ["0.3066", "0.3243"] and first[2:4] == (128, 91)
    assert [f"{x:.3f}" for x in first[:2]] == ["0.307", "0.324"] and f"{first[4]:.4f}" == "0.0208" and f"{first[4]:.3f}" == "0.021"
    grouping = {g: (len(v), f"{mean(v):+.3f}", sum(1 for x in v if x > 1e-9), sum(1 for x in v if x < -1e-9)) for g, v in groups.items()}
    assert grouping == {0: (32, "+0.004", 18, 14), 1: (50, "+0.013", 28, 20), 2: (51, "+0.003", 22, 25),
                        3: (44, "+0.030", 29, 15), 4: (21, "+0.051", 16, 5), 5: (27, "+0.025", 15, 12)}, grouping
    assert sorted(groups, key=lambda g: -mean(groups[g]))[:2] == [4, 3]          # 3 or 4 relevant gain the most
    assert f"{deltas[0]:.3f}" == "-0.436" and min(qids, key=lambda q: after[q] - base[q]) == "134"
    assert sum(1 for x in deltas if abs(x) <= 1e-9) == 6
    assert (f"{p13:.3f}", f"{p110:.3f}", f"{p1120:.3f}") == ("0.370", "0.234", "0.078")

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
    held = summary("  test queries, chosen setting", [base[q] for q in test], [grid[best][q] for q in test])
    # asserts: both grids cell by cell, the claims read from them, and the held-out choice, as the article prints them
    g05 = [[f"{mean(list(grid[(k, n, 0.5)].values())):.3f}" for n in ns] for k in ks]
    g025 = [[f"{mean(list(grid[(k, n, 0.25)].values())):.3f}" for n in ns] for k in ks]
    assert g05 == [["0.314", "0.335", "0.329", "0.328"], ["0.327", "0.328", "0.328", "0.325"],
                   ["0.318", "0.324", "0.317", "0.313"], ["0.316", "0.304", "0.299", "0.293"]], g05
    assert g025 == [["0.312", "0.322", "0.322", "0.324"], ["0.321", "0.317", "0.323", "0.322"],
                    ["0.315", "0.324", "0.319", "0.317"], ["0.319", "0.317", "0.317", "0.317"]], g025
    gm = {s: mean(list(v.values())) for s, v in grid.items()}
    assert max((s for s in gm if s[2] in (0.25, 0.5)), key=gm.get)[0] <= 5 and max(gm, key=gm.get) == (3, 10, 0.5)
    assert all(gm[(k, n, 0.5)] > gm[(k, n, 0.25)] for k in (3, 5) for n in ns)          # all eight cells
    assert all(gm[(20, n, 0.25)] > gm[(20, n, 0.5)] for n in ns)                        # all four cells
    assert all(gm[(20, a, 0.5)] > gm[(20, b, 0.5)] for a, b in zip(ns, ns[1:]))         # k = 20 falls at each step
    assert gm[(10, 5, 0.5)] > gm[(10, 5, 0.25)] and gm[(10, 30, 0.25)] > gm[(10, 30, 0.5)]
    assert [s[:2] for s in gm if s[2] == 0.5 and gm[s] < mean(A)] == [(20, 10), (20, 20), (20, 30)]
    assert (len(dev), len(test)) == (112, 113) and best == (3, 10, 0.5)
    assert f"{mean([base[q] for q in dev]):.3f}" == "0.316" and f"{mean([grid[best][q] for q in dev]):.3f}" == "0.354"
    assert [f"{x:.4f}" for x in held[:2]] == ["0.2974", "0.3166"] and held[2:4] == (59, 49)
    assert f"{held[4]:.4f}" == "0.0599" and f"{held[4]:.3f}" == "0.060"
    assert f"{mean([grid[(10, 10, 0.5)][q] for q in test]):.3f}" == "0.306"

    # 4. Croft and Harper
    ch = {}
    for k in (5, 10):
        ch[k] = summary(f"Croft-Harper on BM25, top {k}", A, [ap(croft_harper(queries[q], k), qrels[q]) for q in qids])
    Abim = [ap(bim(queries[q]), qrels[q]) for q in qids]
    ch["bim"] = summary("Croft-Harper on BIM, top 10", Abim, [ap(croft_harper(queries[q], 10, "bim"), qrels[q]) for q in qids])
    # asserts: the reweighting table, as the article prints it
    assert [f"{x:.3f}" for x in ch[5][:2]] == ["0.307", "0.318"] and ch[5][2:4] == (126, 83) and f"{ch[5][4]:.3f}" == "0.024"
    assert [f"{x:.3f}" for x in ch[10][:2]] == ["0.307", "0.315"] and ch[10][2:4] == (125, 86) and f"{ch[10][4]:.2f}" == "0.12"
    assert [f"{x:.3f}" for x in ch["bim"][:2]] == ["0.220", "0.243"] and ch["bim"][2:4] == (137, 75) and ch["bim"][4] < 0.001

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
    # asserts: query 134 as the article prints it
    assert [(d, qrels[q].get(d, 0)) for d in top] == [("1028", 3), ("951", 0), ("1012", 0), ("866", 0), ("1015", 0),
                                                      ("1035", 0), ("1017", 0), ("1013", 0), ("1014", 0), ("195", 0)]
    assert r1[:10] == ["1012", "1013", "1015", "951", "1016", "1014", "1017", "1028", "1035", "1024"]
    assert all(qrels[q].get(d, 0) <= 0 for d in r1[:7])                                 # the top 7 all nonrelevant
    assert [(t, sum(1 for d in top if d in postings[t]), t in docs["1028"]) for t in e1] == [
        ("column", 8, True), ("imperfect", 3, False), ("principl", 4, False), ("weight", 4, False), ("hoop", 1, False),
        ("strength", 4, False), ("initi", 4, False), ("load", 5, False), ("analysi", 5, False), ("transient", 3, True)]
    assert [(d, r0.index(d) + 1, r1.index(d) + 1) for d in rel] == [("1027", 42, 39), ("1028", 1, 8)]
    assert f"{ap(r0, qrels[q]):.3f}" == "0.524" and f"{ap(r1, qrels[q]):.3f}" == "0.088"
    assert f"{(1 / 1 + 2 / 42) / 2:.3f}" == "0.524" and f"{(1 / 8 + 2 / 39) / 2:.3f}" == "0.088"
    assert f"{ap(r1, qrels[q]) - ap(r0, qrels[q]):.3f}" == "-0.436"

    # 6. the two queries traced in the article: 185 (panel flutter) and 180 (scale height, the query of the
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
        # asserts: the traces of queries 180 and 185, as the article prints them
        exp_rows = [(t, f"{sc[t][2]:.3f}", sum(1 for d in top if d in postings[t]),
                     sum(1 for d in top if d in postings[t] and qrels[q].get(d, 0) > 0)) for t in e1]
        moves = [(d, r0.index(d) + 1, r1.index(d) + 1) for d in rel]
        aps = (f"{ap(r0, qrels[q]):.3f}", f"{ap(r1, qrels[q]):.3f}")
        if q == "180":
            assert [d for d in top if qrels[q].get(d, 0) > 0] == ["616", "617", "622"]
            assert {"548", "613", "614"} <= {d for d in top if qrels[q].get(d, 0) <= 0}
            assert exp_rows == [("orbit", "0.806", 6, 3), ("satellit", "0.732", 6, 3), ("perige", "0.659", 6, 3),
                                ("h", "0.649", 4, 2), ("densiti", "0.428", 7, 3), ("air", "0.419", 6, 3),
                                ("eccentr", "0.359", 4, 1), ("km", "0.324", 3, 3), ("oblat", "0.312", 3, 1),
                                ("contract", "0.281", 3, 0)], exp_rows
            assert moves == [("616", 2, 2), ("617", 3, 6), ("619", 63, 14), ("620", 16, 9), ("621", 30, 8),
                             ("622", 4, 3), ("1150", 19, 10)] and aps == ("0.392", "0.546")
        else:
            assert len(rel) == 9 and sum(1 for d in top if qrels[q].get(d, 0) > 0) == 6
            assert e1 == ["statu", "buckl", "width", "rectangular", "bai", "midplan", "length", "piston", "unstiffen", "aerodynam"]
            assert [(t, s, r) for t, _, s, r in exp_rows if t in ("buckl", "width", "length")] == [
                ("buckl", 7, 5), ("width", 4, 4), ("length", 5, 5)]                 # in most of the 6 relevant
            # statu: 3 times in the 35 tokens of nonrelevant 864, once in the 58 of relevant 1008 (largely from 864)
            statu = [(d, docs[d].count("statu"), len(docs[d]), qrels[q].get(d, 0)) for d in top if "statu" in docs[d]]
            print("  statu in the top 10 (doc, count, tokens, grade):", statu, "share from 864",
                  f"{3 / 35:.4f} of {sc['statu'][0]:.4f}")
            assert sorted(statu, key=lambda x: int(x[0])) == [("864", 3, 35, 0), ("1008", 1, 58, 3)]
            assert f"{sc['statu'][0]:.4f}" == "0.1030" and 3 / 35 > 0.8 * sc["statu"][0]
            # piston: only in nonrelevant 390, 5 times in its 90 tokens
            piston = [(d, docs[d].count("piston"), len(docs[d]), qrels[q].get(d, 0)) for d in top if "piston" in docs[d]]
            print("  piston in the top 10 (doc, count, tokens, grade):", piston)
            assert piston == [("390", 5, 90, 0)]
            assert moves == [("15", 14, 16), ("285", 12, 18), ("766", 3, 2), ("856", 1, 7), ("857", 2, 4),
                             ("858", 5, 1), ("859", 9, 6), ("894", 15, 11), ("1008", 6, 5)] and aps == ("0.784", "0.764")
            below = [m for m in moves if m[1] > 10]
            assert len(below) == 3 and sum(1 for m in below if m[2] > m[1]) == 2      # two of three below drift down

    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "prf.json").write_text(json.dumps({
        "qids": qids, "before": [round(base[q], 10) for q in qids], "after": [round(after[q], 10) for q in qids],
        "rel_in_top10": [relk[q] for q in qids],
        "grid_k": ks, "grid_n": ns,
        "grid_w05": [[round(mean(list(grid[(k, n, 0.5)].values())), 5) for n in ns] for k in ks]}, indent=0),
        encoding="utf-8")


if __name__ == "__main__":
    print('\n== Held-out test, round-by-round estimate, two-document rule, worked problems')
    close = lambda a, b, tol=5e-4: abs(a - b) < tol
    base = {q: ap(bm25(queries[q]), qrels[q]) for q in qids}

    # --- the held-out test: unrounded values behind "0.297 to 0.317, a gain of 0.019" ---
    rng = random.Random(7)
    sh = qids[:]
    rng.shuffle(sh)
    dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    tuned = {q: ap(prf(queries[q], 3, 10, 0.5)[0], qrels[q]) for q in qids}
    first = {q: ap(prf(queries[q], 10, 10, 0.5)[0], qrels[q]) for q in test}
    tb, tt, tf_ = mean([base[q] for q in test]), mean([tuned[q] for q in test]), mean([first[q] for q in test])
    db, dt = mean([base[q] for q in dev]), mean([tuned[q] for q in dev])
    print(f"test: baseline {tb:.5f}, tuned {tt:.5f}, gain {tt - tb:.5f}; first setting {tf_:.5f}, gain {tf_ - tb:.5f}")
    print(f"dev:  baseline {db:.5f}, tuned {dt:.5f}, gain {dt - db:.5f}")
    assert f"{tb:.4f}" == "0.2974" and f"{tt:.4f}" == "0.3166" and f"{tt - tb:.4f}" == "0.0191"
    assert f"{tb:.3f}" == "0.297" and f"{tt:.3f}" == "0.317" and f"{tt - tb:.3f}" == "0.019"
    assert f"{db:.4f}" == "0.3159" and f"{dt:.4f}" == "0.3536" and f"{dt - db:.3f}" == "0.038"
    assert f"{tf_:.4f}" == "0.3056" and f"{tf_ - tb:.4f}" == "0.0081" and (tt - tb) / (tf_ - tb) > 2

    # --- iterative estimation of p_t without a searcher (Manning, Raghavan and Schutze 2008, section 11.3.4), query 185 ---
    q = "185"
    terms = sorted(set(queries[q]))
    u = {t: df[t] / N for t in terms}                    # u_t = df_t / N, kept fixed
    kappa, V = 5.0, 10

    def bim_rank(p):
        sc = collections.defaultdict(float)
        for t in terms:
            w = math.log(p[t] / (1 - p[t])) + math.log((1 - u[t]) / u[t])
            for d in postings[t]:
                sc[d] += w
        return rank(sc), {t: math.log(p[t] / (1 - p[t])) + math.log((1 - u[t]) / u[t]) for t in terms}

    p = {t: 0.5 for t in terms}
    trace = []
    for rnd in range(4):
        r, w = bim_rank(p)
        top = r[:V]
        vt = {t: sum(1 for d in top if d in postings[t]) for t in terms}
        relv = sum(1 for d in top if qrels[q].get(d, 0) > 0)
        trace.append((dict(p), dict(w), dict(vt), relv, ap(r, qrels[q])))
        rel_ranks = sorted(r.index(d) + 1 for d, g in qrels[q].items() if g > 0)
        print(f"round {rnd}: AP {ap(r, qrels[q]):.3f}, relevant in top {V}: {relv}, relevant at ranks {rel_ranks}")
        assert rel_ranks == ([1, 2, 6, 7, 8, 10, 11, 16, 18] if rnd == 0 else [1, 2, 4, 5, 6, 10, 11, 16, 18])
        for t in terms:
            print(f"   {t:10s} df {df[t]:4d}  p {p[t]:.4f}  c_t {w[t]:.3f}  |V_t| {vt[t]}")
        p = {t: (vt[t] + kappa * p[t]) / (V + kappa) for t in terms}
    assert [f"{x[4]:.3f}" for x in trace] == ["0.659", "0.736", "0.736", "0.736"] and all(x[3] == 6 for x in trace)
    assert all(x[2] == {"experiment": 6, "flutter": 10, "panel": 10, "studi": 4} for x in trace)
    assert close(trace[1][0]["flutter"], 0.8333, 5e-5) and close(trace[2][0]["flutter"], 0.9444, 5e-5)
    assert close(trace[1][0]["experiment"], 0.5667, 5e-5) and close(trace[2][0]["experiment"], 0.5889, 5e-5)
    assert close(trace[1][0]["studi"], 0.4333, 5e-5) and close(trace[2][0]["studi"], 0.4111, 5e-5)
    assert [f"{trace[k][1]['panel']:.3f}" for k in range(3)] == ["3.405", "5.014", "6.238"]
    assert [f"{trace[k][1]['flutter']:.3f}" for k in range(3)] == ["3.178", "4.787", "6.011"]
    assert [f"{trace[k][1]['experiment']:.3f}" for k in range(3)] == ["1.141", "1.409", "1.500"]
    assert [f"{trace[k][1]['studi']:.3f}" for k in range(3)] == ["1.576", "1.307", "1.216"]
    # closed form of the update with a fixed top 10: p_k = v + (p_0 - v) (kappa / (V + kappa))^k, v = |V_t| / |V|
    for t, v in (("flutter", 1.0), ("experiment", 0.6), ("studi", 0.4)):
        for k in range(4):
            assert abs(trace[k][0][t] - (v + (0.5 - v) * (kappa / (V + kappa)) ** k)) < 1e-12
    assert close(math.log(trace[1][0]["flutter"] / (1 - trace[1][0]["flutter"])), 1.609) and close(math.log((N - df["flutter"]) / df["flutter"]), 3.178)
    assert (N, df["flutter"], df["panel"], df["experiment"], df["studi"]) == (1400, 56, 45, 339, 240)
    assert N - df["flutter"] == 1344 and f"{(10 + 5 * 0.5) / 15:.4f}" == "0.8333" and f"{(10 + 5 * 0.8333) / 15:.4f}" == "0.9444"

    # --- query 2 with the rule "an expansion term must occur in at least two of the top 10" ---
    q = "2"
    top = bm25(queries[q])[:10]
    sc = expansion_scores(queries[q], top)
    indocs = lambda t: sum(1 for d in top if d in postings[t])
    order = [t for t, _ in sorted(sc.items(), key=lambda x: -x[1][2]) if t not in set(queries[q])]
    plain = order[:10]
    ruled = [t for t in order if indocs(t) >= 2][:10]

    def score_with(q_terms, exp, weight=0.5):
        s = collections.defaultdict(float)
        for ts, wt in ((q_terms, 1.0), (exp, weight)):
            for t in ts:
                if t not in postings:
                    continue
                for d, c in postings[t].items():
                    s[d] += wt * idf(t) * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[d] / avgdl))
        return rank(s)

    ap_plain, ap_ruled = ap(score_with(queries[q], plain), qrels[q]), ap(score_with(queries[q], ruled), qrels[q])
    print(f"query 2: expansion {plain} AP {ap_plain:.3f}")
    print(f"   with the two-document rule {ruled} AP {ap_ruled:.3f}; removed {[t for t in plain if t not in ruled]}, "
          f"added {[(t, indocs(t), round(sc[t][2], 3)) for t in ruled if t not in plain]}")
    assert plain == prf(queries[q])[1] and close(ap_plain, ap(prf(queries[q])[0], qrels[q]), 1e-12)
    assert [t for t in plain if t not in ruled] == ["thermo", "plant", "angular"]
    assert ruled[-3:] == ["engin", "tunnel", "load"] and [indocs(t) for t in ruled[-3:]] == [2, 3, 4]
    assert f"{ap_plain:.3f}" == "0.249" and f"{ap_ruled:.3f}" == "0.210" and f"{base[q]:.3f}" == "0.223"

    print("\nWorked problems")
    # 1. the expansion score of orbit for query 180
    q = "180"
    top = bm25(queries[q])[:10]
    sc = expansion_scores(queries[q], top)
    print(f"1. orbit: df {df['orbit']}, idf {idf('orbit'):.3f}, summed tf/L {sc['orbit'][0]:.4f}, score {sc['orbit'][2]:.3f}; "
          f"per document {[(d, collections.Counter(docs[d])['orbit'], len(docs[d])) for d in top if 'orbit' in docs[d]]}")
    assert df["orbit"] == 17 and close(idf("orbit"), 4.383) and close(sc["orbit"][2], 0.806)
    per_doc = [(collections.Counter(docs[d])["orbit"], len(docs[d])) for d in top if "orbit" in docs[d]]
    assert per_doc == [(6, 220), (1, 102), (2, 70), (5, 166), (5, 94), (5, 143)]
    assert close(sc["orbit"][0], 0.1839, 5e-5) and close(sum(c / L for c, L in per_doc), sc["orbit"][0], 1e-12)
    # the solution's intermediate values, as the article prints them
    print(f"   fractions {[f'{c / L:.4f}' for c, L in per_doc]}; IDF argument 1 + {(N - 17 + 0.5) / (17 + 0.5):.2f}")
    assert [f"{c / L:.4f}" for c, L in per_doc] == ["0.0273", "0.0098", "0.0286", "0.0301", "0.0532", "0.0350"]
    assert f"{(N - 17 + 0.5) / (17 + 0.5):.2f}" == "79.06" and max(per_doc, key=lambda x: x[0] / x[1]) == (5, 94)
    assert f"{0.1839 * 4.383:.3f}" == "0.806"
    # 2. average precision of query 180 before and after, from the ranks of its seven relevant documents
    r0, (r1, e1) = bm25(queries[q]), prf(queries[q])
    rel = [d for d, g in qrels[q].items() if g > 0]
    rb, ra = sorted(r0.index(d) + 1 for d in rel), sorted(r1.index(d) + 1 for d in rel)
    apb = sum((i + 1) / r for i, r in enumerate(rb)) / len(rb)
    apa = sum((i + 1) / r for i, r in enumerate(ra)) / len(ra)
    print(f"2. ranks before {rb} AP {apb:.4f}; after {ra} AP {apa:.4f}")
    assert rb == [2, 3, 4, 16, 19, 30, 63] and ra == [2, 3, 6, 8, 9, 10, 14]
    assert close(apb, 0.3916, 5e-5) and close(apa, 0.5460, 5e-5)
    print(f"   sums of precisions: before {apb * 7:.4f}, after {apa * 7:.4f}")
    assert f"{apb * 7:.4f}" == "2.7409" and f"{apa * 7:.4f}" == "3.8222" and f"{apb:.3f}" == "0.392" and f"{apa:.3f}" == "0.546"
    # 3. Croft and Harper's reweighting of query 185 from the BM25 top 10
    q = "185"
    top = bm25(queries[q])[:10]
    S = len(top)
    print("3. query 185, top 10 as the relevant set (S = 10):")
    for t in sorted(set(queries[q])):
        s = sum(1 for d in top if d in postings[t])
        w = math.log(((s + .5) / (S - s + .5)) / ((df[t] - s + .5) / (N - df[t] - S + s + .5)))
        print(f"   {t:10s} df {df[t]:4d} s {s:2d}  IDF {idf(t):.3f}  RSJ from the top 10 {w:.3f}")
        assert (s, f"{w:.3f}", f"{idf(t):.3f}") == {"experiment": (6, "1.522", "1.417"), "flutter": (10, "6.409", "3.211"),
                                                   "panel": (10, "6.687", "3.427"), "studi": (3, "0.818", "1.762")}[t]
        # the solution table's odds and log arguments, as the article prints them
        ro, no = (s + .5) / (S - s + .5), (df[t] - s + .5) / (N - df[t] - S + s + .5)
        print(f"      relevant odds {ro:.4f}, nonrelevant odds {no:.5f}, ratio {ro / no:.3f}")
        shown = {"panel": (f"{ro:g}", f"{no:.5f}", f"{ro / no:.1f}"), "flutter": (f"{ro:g}", f"{no:.5f}", f"{ro / no:.1f}"),
                 "experiment": (f"{ro:.3f}", f"{no:.4f}", f"{ro / no:.3f}"), "studi": (f"{ro:.4f}", f"{no:.4f}", f"{ro / no:.3f}")}[t]
        assert shown == {"panel": ("21", "0.02619", "801.8"), "flutter": ("21", "0.03459", "607.2"),
                         "experiment": ("1.444", "0.3154", "4.580"), "studi": ("0.4667", "0.2059", "2.267")}[t], (t, shown)
    r_ch = croft_harper(queries[q], 10)
    print(f"   AP {ap(bm25(queries[q]), qrels[q]):.3f} -> {ap(r_ch, qrels[q]):.3f}")
    assert f"{ap(bm25(queries[q]), qrels[q]):.3f}" == "0.784" and f"{ap(r_ch, qrels[q]):.3f}" == "0.825"
    # 4. the update in closed form for a term in 6 of the top 10: p_k = 0.6 - 0.1 (1/3)^k
    pk = [0.5]
    for _ in range(3):
        pk.append((6 + 5 * pk[-1]) / 15)
    print(f"4. p_1 {pk[1]:.4f}, p_2 {pk[2]:.4f}, p_3 {pk[3]:.4f}; 0.1/3 {0.1 / 3:.4f}, 0.1/9 {0.1 / 9:.4f}; "
          f"distance after three rounds {0.6 - pk[3]:.4f}")
    assert [f"{x:.4f}" for x in pk[1:3]] == ["0.5667", "0.5889"] and f"{6 + 5 * pk[1]:.4f}" == "8.8333"
    assert all(abs(pk[k] - (0.6 - 0.1 * (1 / 3) ** k)) < 1e-12 for k in range(4))
    assert f"{0.1 / 3:.4f}" == "0.0333" and f"{0.1 / 9:.4f}" == "0.0111" and 0.6 - pk[3] < 0.004
    assert [f"{x:.4f}" for x in pk[1:3]] == [f"{trace[1][0]['experiment']:.4f}", f"{trace[2][0]['experiment']:.4f}"]
    print("all asserts passed")
