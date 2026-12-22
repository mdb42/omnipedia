"""Latent semantic indexing for retrieval on Cranfield, against plain TF-IDF cosine.

Local only; not deployed. Requires numpy, nltk, and ir_datasets; reuses ../cranfield/cranexp.py.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cranfield"))
from cranexp import docs, queries, qrels, df, N, ap, p_at, mean, randtest, run, tfidf

doc_ids = sorted(docs, key=int)
vocab = sorted(df); vi = {t: i for i, t in enumerate(vocab)}
idf = np.array([math.log10(N / df[t]) for t in vocab])


def vec(terms):
    v = np.zeros(len(vocab))
    for t in terms:
        if t in vi: v[vi[t]] += 1
    nz = v > 0
    v[nz] = (1 + np.log10(v[nz])) * idf[nz]
    n = np.linalg.norm(v)
    return v / n if n else v


D = np.array([vec(docs[d]) for d in doc_ids]).T          # terms x documents, unit columns
U, s, Vt = np.linalg.svd(D, full_matrices=False)
print(f"term-document matrix {D.shape[0]} x {D.shape[1]}, rank {int((s > 1e-10).sum())}")
energy = np.cumsum(s ** 2) / (s ** 2).sum()
for k in (50, 100, 200, 300, 500):
    print(f"  share of squared Frobenius norm in top {k} dimensions: {energy[k - 1]:.3f}")

qids = sorted(queries, key=int)
Q = np.array([vec(queries[q]) for q in qids]).T


def evaluate(scores):
    aps, p10 = [], []
    for j, q in enumerate(qids):
        order = np.lexsort((np.array([int(d) for d in doc_ids]), -scores[:, j]))[:1000]
        rank = [doc_ids[i] for i in order]
        aps.append(ap(rank, qrels[q])); p10.append(p_at(rank, qrels[q]))
    return aps, p10


def unit_rows(X):
    n = np.linalg.norm(X, axis=1, keepdims=True); n[n == 0] = 1
    return X / n


full = D.T @ Q
base_ap, base_p10 = evaluate(full)
print(f"cosine, full space (ltc.ltc): MAP {mean(base_ap):.3f}  P@10 {mean(base_p10):.3f}")
ref = run(tfidf, qids)
print(f"reference TF-IDF from cranexp (lnc.ltc): MAP {mean([ref[q][0] for q in qids]):.3f}")

results = {}
for k in (50, 100, 200, 300, 500, 800):
    Uk, sk = U[:, :k], s[:k]
    for name, scale in (("U_k^T x", np.ones(k)), ("Sigma_k^-1 U_k^T x", 1 / sk)):
        dk = unit_rows((Uk.T @ D).T * scale)
        qk = unit_rows((Uk.T @ Q).T * scale)
        sc = dk @ qk.T
        a, p = evaluate(sc)
        results[(k, name)] = (a, sc)
        print(f"LSI k={k:3d} {name:18s} MAP {mean(a):.3f}  P@10 {mean(p):.3f}")

best = max(results, key=lambda key: mean(results[key][0]))
print("best LSI setting:", best, f"MAP {mean(results[best][0]):.3f}, randomization p vs full-space cosine = {randtest(base_ap, results[best][0]):.4f}")
for lam in (0.3, 0.5, 0.7):
    a, p = evaluate(lam * full + (1 - lam) * results[best][1])
    print(f"blend {lam:.1f} x full + {1 - lam:.1f} x LSI({best[0]}): MAP {mean(a):.3f}  P@10 {mean(p):.3f}  p = {randtest(base_ap, a):.4f}")

# Where the gain comes from: relevant documents that share no term with the query.
from cranexp import bm25
a100, sc100 = results[(100, "U_k^T x")]
bm = run(bm25, qids)
bm_ap = [bm[q][0] for q in qids]
print(f"BM25 MAP {mean(bm_ap):.3f}; LSI(100) vs BM25 randomization p = {randtest(bm_ap, a100):.4f}; LSI better on {sum(x > y for x, y in zip(a100, bm_ap))} of {len(qids)} queries")
nomatch_top10 = nomatch_rel = matched_rel = 0
for j, q in enumerate(qids):
    qt = set(t for t in queries[q] if t in vi)
    order = np.lexsort((np.array([int(d) for d in doc_ids]), -sc100[:, j]))[:10]
    for i in order:
        d = doc_ids[i]
        if not qt & set(docs[d]):
            nomatch_top10 += 1
            if qrels[q].get(d, 0) > 0: nomatch_rel += 1
        elif qrels[q].get(d, 0) > 0: matched_rel += 1
print(f"LSI(100) top 10s: {nomatch_top10} of {10 * len(qids)} results share no term with the query; {nomatch_rel} of those are relevant; relevant results sharing a term: {matched_rel}")
rel_nomatch = sum(1 for q in qids for d, g in qrels[q].items() if g > 0 and not (set(t for t in queries[q] if t in vi) & set(docs.get(d, []))))
rel_total = sum(1 for q in qids for d, g in qrels[q].items() if g > 0)
print(f"relevant judgments whose document shares no term with the query: {rel_nomatch} of {rel_total}")

# Article numbers (fix round, 21 December 2026), from unrounded values rounded as the page prints them.
# These recompute evaluations and tests already printed above; no printed line depends on them.
r3 = lambda x: f"{x:.3f}"
assert D.shape == (4803, 1400) and int((s > 1e-10).sum()) == 1398
assert int((np.linalg.norm(D, axis=0) == 0).sum()) == 2
assert r3(energy[99]) == "0.308" and r3(energy[499]) == "0.725"
assert r3(mean(base_ap)) == "0.265" and r3(mean(base_p10)) == "0.211"
assert r3(mean([ref[q][0] for q in qids])) == "0.294"
pages = {50: ("0.321", "0.247"), 100: ("0.354", "0.261"), 200: ("0.353", "0.270"),
         300: ("0.334", "0.257"), 500: ("0.310", "0.240"), 800: ("0.287", "0.228")}
mapU = {k: mean(results[(k, "U_k^T x")][0]) for k in pages}
mapS = {k: mean(results[(k, "Sigma_k^-1 U_k^T x")][0]) for k in pages}
for k, (m, p10) in pages.items():
    assert r3(mapU[k]) == m and r3(mean(evaluate(results[(k, "U_k^T x")][1])[1])) == p10
assert r3(mapS[100]) == "0.327" and r3(mapS[800]) == "0.170"
gaps = [mapU[k] - mapS[k] for k in sorted(pages)]
assert all(g > 0 for g in gaps) and all(b > a for a, b in zip(gaps, gaps[1:]))   # scaled lower at every k, gap widening
assert best == (100, "U_k^T x")
assert all(mapU[k] > mean(base_ap) for k in pages)                                # every unscaled run beats full-space cosine
assert all(mapU[k] > mean(bm_ap) for k in (50, 100, 200, 300, 500)) and mapU[800] < mean(bm_ap)
assert all(r3(mapU[k]) >= "0.321" for k in (50, 100, 200, 300))
assert r3(mean(bm_ap)) == "0.307" and sum(x > y for x, y in zip(a100, bm_ap)) == 142 and len(qids) == 225
assert randtest(bm_ap, a100) == randtest(base_ap, results[best][0]) == 1 / 20001   # p < 0.0001, both comparisons
blends = {lam: evaluate(lam * full + (1 - lam) * results[best][1]) for lam in (0.3, 0.5, 0.7)}
assert [r3(mean(blends[l][0])) for l in (0.3, 0.5, 0.7)] == ["0.351", "0.342", "0.334"]
assert [r3(mean(blends[l][1])) for l in (0.3, 0.5, 0.7)] == ["0.264", "0.268", "0.254"]
assert all(mean(blends[l][0]) < mapU[100] for l in blends)
assert sum(mean(blends[l][1]) > mean(evaluate(sc100)[1]) for l in blends) == 2
assert nomatch_top10 == 1 and nomatch_rel == 0 and 10 * len(qids) == 2250
assert rel_nomatch == 61 and rel_total == 1612
