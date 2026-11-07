"""Cluster hypothesis tests on Cranfield: Voorhees-style nearest-neighbor test and
mean similarity of relevant-relevant versus relevant-nonrelevant pairs."""
from cranexp import *
import numpy as np
ids = sorted(docs, key=int); pos = {d: i for i, d in enumerate(ids)}
vocab = sorted(postings); vi = {t: i for i, t in enumerate(vocab)}
X = np.zeros((len(ids), len(vocab)))
for d in ids:
    for t, c in collections.Counter(docs[d]).items():
        X[pos[d], vi[t]] = (1 + math.log10(c)) * math.log10(N / df[t])
X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
S = X @ X.T; np.fill_diagonal(S, -1)
nn5 = np.argsort(-S, axis=1)[:, :5]
obs, exp, rr, rn = [], [], [], []
for q in sorted(queries, key=int):
    rel = [pos[d] for d, g in qrels[q].items() if g > 0 and d in pos]
    if len(rel) < 2: continue
    rs = set(rel)
    for r in rel:
        obs.append(sum(1 for j in nn5[r] if j in rs))
        exp.append(5 * (len(rel) - 1) / (len(ids) - 1))
    sub = S[np.ix_(rel, rel)]; rr.append(sub[np.triu_indices(len(rel), 1)].mean())
    non = [i for i in range(len(ids)) if i not in rs]
    rn.append(S[np.ix_(rel, non)].mean())
print("relevant docs tested", len(obs))
print("mean relevant among 5 nearest neighbors:", round(np.mean(obs), 3), "expected by chance:", round(np.mean(exp), 3), "ratio", round(np.mean(obs) / np.mean(exp), 1))
print("fraction with at least one relevant neighbor:", round(np.mean([o > 0 for o in obs]), 3))
print("mean cosine relevant-relevant:", round(np.mean(rr), 3), "relevant-nonrelevant:", round(np.mean(rn), 3))
