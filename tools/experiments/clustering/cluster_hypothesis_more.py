"""More tests of the cluster hypothesis on Cranfield, extending cluster_hypothesis.py
(same documents, vectors and queries).

  1. The nearest-neighbour test for k = 1, 5, 10, 20, with the chance expectation.
  2. The distribution of the number of relevant documents among the five nearest neighbours,
     observed and expected by chance (hypergeometric, per relevant document).
  3. Van Rijsbergen's (1979, ch. 3) test: the distributions of cosine similarity for
     relevant-relevant and relevant-nonrelevant pairs, pooled over queries.
  4. One query traced in full.
  5. Do co-relevant documents land in the same K-means cluster? For K = 10, 25, 50,
     30 k-means++ seeds each: the fraction of co-relevant pairs that share a cluster versus the
     fraction of all document pairs that do (median and IQR).
Writes cluster_hypothesis_more.json for the figure script. Run: python cluster_hypothesis_more.py
"""
import collections, json, math, os
import numpy as np
from scipy.stats import hypergeom
from cranexp import docs, queries, qrels, postings, df, N, ds

ids = sorted(docs, key=int); pos = {d: i for i, d in enumerate(ids)}
vocab = sorted(postings); vi = {t: i for i, t in enumerate(vocab)}
X = np.zeros((len(ids), len(vocab)))
for d in ids:
    for t, c in collections.Counter(docs[d]).items():
        X[pos[d], vi[t]] = (1 + math.log10(c)) * math.log10(N / df[t])
X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
S = X @ X.T
np.fill_diagonal(S, -1)
order = np.argsort(-S, axis=1, kind="stable")
n = len(ids)

relsets = {}
for q in sorted(queries, key=int):
    rel = sorted(pos[d] for d, g in qrels[q].items() if g > 0 and d in pos)
    if len(rel) >= 2:
        relsets[q] = rel
out = {}

# 1. k sweep
out["ksweep"] = []
for k in (1, 5, 10, 20):
    obs, exp, any_ = [], [], []
    for q, rel in relsets.items():
        rs = set(rel)
        for r in rel:
            c = sum(1 for j in order[r, :k] if j in rs)
            obs.append(c); any_.append(c > 0)
            exp.append(k * (len(rel) - 1) / (n - 1))
    row = dict(k=k, observed=float(np.mean(obs)), chance=float(np.mean(exp)),
               precision=float(np.mean(obs)) / k, any=float(np.mean(any_)))
    out["ksweep"].append(row)
    print(f"k={k:2d}: relevant among k nearest {row['observed']:.3f} (precision {row['precision']:.3f}), "
          f"chance {row['chance']:.4f}, ratio {row['observed'] / row['chance']:.1f}, at least one {row['any']:.3f}")

# 2. distribution of the count among the 5 nearest neighbours
hist = np.zeros(6); chance = np.zeros(6)
for q, rel in relsets.items():
    rs = set(rel)
    for r in rel:
        hist[sum(1 for j in order[r, :5] if j in rs)] += 1
        chance += hypergeom(n - 1, len(rel) - 1, 5).pmf(np.arange(6))
out["count5"] = dict(observed=hist.tolist(), chance=chance.tolist())
print("count of relevant among 5 NN, observed:", hist.astype(int).tolist())
print("expected by chance:", np.round(chance, 1).tolist())

# 3. similarity distributions (pooled pairs)
rr, rn = [], []
for q, rel in relsets.items():
    rs = set(rel)
    sub = S[np.ix_(rel, rel)]
    rr.extend(sub[np.triu_indices(len(rel), 1)].tolist())
    non = [i for i in range(n) if i not in rs]
    rn.extend(S[np.ix_(rel, non)].ravel().tolist())
rr, rn = np.array(rr), np.array(rn)
bins = np.linspace(0, 1, 41)
out["simdist"] = dict(bins=bins.tolist(), rr=np.histogram(rr, bins)[0].tolist(), rn=np.histogram(rn, bins)[0].tolist(),
                      rr_n=len(rr), rn_n=len(rn), rr_mean=float(rr.mean()), rn_mean=float(rn.mean()),
                      rr_median=float(np.median(rr)), rn_median=float(np.median(rn)),
                      rr_zero=float((rr <= 1e-12).mean()), rn_zero=float((rn <= 1e-12).mean()),
                      rr_above02=float((rr > 0.2).mean()), rn_above02=float((rn > 0.2).mean()))
print(f"pooled pairs: R-R {len(rr)}, mean {rr.mean():.3f}, median {np.median(rr):.3f}, zero {(rr <= 1e-12).mean():.3f}, >0.2 {(rr > 0.2).mean():.3f}")
print(f"              R-N {len(rn)}, mean {rn.mean():.3f}, median {np.median(rn):.3f}, zero {(rn <= 1e-12).mean():.3f}, >0.2 {(rn > 0.2).mean():.3f}")

# 4. one query in full: the query whose relevant set has between 4 and 6 documents and the
#    median nearest-neighbour count among such queries
qtext = {x.query_id: x.text for x in ds.queries_iter()}
dtitle = {x.doc_id: x.title for x in ds.docs_iter()}
cands = []
for q, rel in relsets.items():
    if 4 <= len(rel) <= 6:
        rs = set(rel)
        cands.append((sum(sum(1 for j in order[r, :5] if j in rs) for r in rel) / len(rel), int(q), q))
cands.sort()
_, _, qsel = cands[len(cands) // 2]
rel = relsets[qsel]; rs = set(rel)
print(f"\nquery {qsel}: {qtext[qsel].strip()}  ({len(rel)} relevant)")
trace = []
for r in rel:
    nn = [(ids[j], round(float(S[r, j]), 3), j in rs) for j in order[r, :5]]
    trace.append(dict(doc=ids[r], title=dtitle[ids[r]].strip(), nn=nn))
    print(f"  doc {ids[r]} ({dtitle[ids[r]].strip()[:70]}): " + ", ".join(f"{d}{'*' if x else ''} {s}" for d, s, x in nn))
out["example"] = dict(query=qsel, text=qtext[qsel].strip(), trace=trace)

# 5. K-means: do co-relevant pairs share clusters?
X2 = (X ** 2).sum(1)
def kmeanspp(K, rng, iters=100):
    C = [X[rng.integers(n)]]
    d2 = ((X - C[0]) ** 2).sum(1)
    for _ in range(K - 1):
        C.append(X[rng.choice(n, p=d2 / d2.sum())])
        d2 = np.minimum(d2, ((X - C[-1]) ** 2).sum(1))
    C = np.array(C)
    for it in range(iters):
        a = (X2[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]).argmin(1)
        cnt = np.bincount(a, minlength=K)
        newC = np.where(cnt[:, None] > 0, (np.eye(K)[a].T @ X) / np.maximum(cnt, 1)[:, None], C)
        if np.allclose(newC, C):
            break
        C = newC
    return a
copairs = set()
for q, rel in relsets.items():
    for i in range(len(rel)):
        for j in range(i + 1, len(rel)):
            copairs.add((rel[i], rel[j]))
copairs = np.array(sorted(copairs))
out["kmeans"] = []
for K in (10, 25, 50):
    same_rel, same_all = [], []
    for seed in range(30):
        a = kmeanspp(K, np.random.default_rng(seed))
        same_rel.append(float((a[copairs[:, 0]] == a[copairs[:, 1]]).mean()))
        sizes = np.bincount(a, minlength=K)
        same_all.append(float((sizes * (sizes - 1)).sum() / (n * (n - 1))))
    qq = lambda v: [float(np.percentile(v, p)) for p in (50, 25, 75)]
    row = dict(K=K, corelevant=qq(same_rel), allpairs=qq(same_all), ratio=qq(np.array(same_rel) / np.array(same_all)))
    out["kmeans"].append(row)
    print(f"K={K}: co-relevant pairs in same cluster {row['corelevant']}, all pairs {row['allpairs']}, ratio {row['ratio']}")
print("distinct co-relevant pairs", len(copairs))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cluster_hypothesis_more.json"), "w"), indent=1)
