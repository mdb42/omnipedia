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


if __name__ == "__main__":
    print('\n== Reference pass (Nov 2026)')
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

    # --- iterative estimation of p_t without a searcher (course text, section 11.3.4), query 185 ---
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
    # 2. average precision of query 180 before and after, from the ranks of its seven relevant documents
    r0, (r1, e1) = bm25(queries[q]), prf(queries[q])
    rel = [d for d, g in qrels[q].items() if g > 0]
    rb, ra = sorted(r0.index(d) + 1 for d in rel), sorted(r1.index(d) + 1 for d in rel)
    apb = sum((i + 1) / r for i, r in enumerate(rb)) / len(rb)
    apa = sum((i + 1) / r for i, r in enumerate(ra)) / len(ra)
    print(f"2. ranks before {rb} AP {apb:.4f}; after {ra} AP {apa:.4f}")
    assert rb == [2, 3, 4, 16, 19, 30, 63] and ra == [2, 3, 6, 8, 9, 10, 14]
    assert close(apb, 0.3916, 5e-5) and close(apa, 0.5460, 5e-5)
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
    r_ch = croft_harper(queries[q], 10)
    print(f"   AP {ap(bm25(queries[q]), qrels[q]):.3f} -> {ap(r_ch, qrels[q]):.3f}")
    assert f"{ap(bm25(queries[q]), qrels[q]):.3f}" == "0.784" and f"{ap(r_ch, qrels[q]):.3f}" == "0.825"
