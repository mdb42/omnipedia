"""kNN for many values of k, and Rocchio, on the reuters_vector.py setup, with sparse matrices.

Checks that it reproduces reuters_vector.py at k = 1, 5, 10, 30, then sweeps k and reports
how often the nearest neighbour of a test story shares its label set. Writes data/reuters_knn.json.
    python reuters_knn.py      (set NLTK_DATA_DIR if the data is elsewhere)
"""
import collections
import json
import math
from pathlib import Path

import numpy as np
from scipy import sparse

from reuters_nb import TOP10, labels, test_ids, tokens, train_ids

N = len(train_ids)
df = collections.Counter(t for f in train_ids for t in set(tokens[f]))
vocab = sorted(df); idx = {t: i for i, t in enumerate(vocab)}


def matrix(ids):
    rows, cols, vals = [], [], []
    for r, f in enumerate(ids):
        c = collections.Counter(t for t in tokens[f] if t in df)
        v = {t: (1 + math.log10(x)) * math.log10(N / df[t]) for t, x in c.items()}
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        for t, x in v.items():
            rows.append(r); cols.append(idx[t]); vals.append(x / n)
    return sparse.csr_matrix((vals, (rows, cols)), shape=(len(ids), len(vocab)))


Xtr, Xte = matrix(train_ids), matrix(test_ids)
S = (Xte @ Xtr.T).toarray()                    # cosine similarities, test x train
Ytr = {c: np.array([c in labels[f] for f in train_ids]) for c in TOP10}
Yte = {c: np.array([c in labels[f] for f in test_ids]) for c in TOP10}
KMAX = 100
# order by similarity, ties broken by training-set position (as the stable sort in reuters_vector.py)
order = np.argsort(-S, axis=1, kind="stable")[:, :KMAX]
simk = np.take_along_axis(S, order, axis=1)


def evaluate(pred):
    TP = FP = FN = 0; per = {}
    for c in TOP10:
        p, y = pred(c), Yte[c]
        tp = int((p & y).sum()); fp = int((p & ~y).sum()); fn = int((~p & y).sum())
        pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
        per[c] = 2 * pr * rc / (pr + rc) if pr + rc else 0
        TP += tp; FP += fp; FN += fn
    return 2 * TP / (2 * TP + FP + FN), sum(per.values()) / len(per), per


def knn(k):
    s = simk[:, :k]
    tot = s.sum(1); tot[tot == 0] = 1
    return evaluate(lambda c: (s * Ytr[c][order[:, :k]]).sum(1) / tot > 0.5)


def centroid(rows):
    c = np.asarray(Xtr[rows].mean(0)).ravel()
    return c / np.linalg.norm(c)


cents = {c: (centroid(Ytr[c]), centroid(~Ytr[c])) for c in TOP10}
roc = evaluate(lambda c: Xte @ cents[c][0] > Xte @ cents[c][1])
print(f"Rocchio micro {roc[0]:.3f} macro {roc[1]:.3f} (reuters_vector: 0.715 / 0.593)")
ref = {1: (0.745, 0.703), 5: (0.819, 0.763), 10: (0.846, 0.786), 30: (0.875, 0.793)}
for k, (a, b) in ref.items():
    m = knn(k)
    print(f"check kNN k={k}: micro {m[0]:.3f} macro {m[1]:.3f} (reuters_vector: {a} / {b})")
KS = [1, 2, 3, 5, 7, 10, 15, 20, 30, 40, 50, 75, 100]
sweep = []
for k in KS:
    m = knn(k)
    sweep.append((k, m[0], m[1]))
print("kNN sweep:", "  ".join(f"{k}:{a:.3f}/{b:.3f}" for k, a, b in sweep))
best = max(sweep, key=lambda x: x[1])
print("best micro at k =", best[0])
# per-category F1 for Rocchio, kNN k=30
k30 = knn(30)
print("per-category F1  Rocchio / kNN30:", {c: (round(roc[2][c], 3), round(k30[2][c], 3)) for c in TOP10})
# Rocchio's negative centroid: how similar is it to the positive one, and to typical stories
for c in ("grain", "earn"):
    p, n = cents[c]
    print(f"{c}: cosine between positive and negative centroids {p @ n:.3f}")
# nearest neighbour shares the same top-10 label set
same = np.mean([labels[test_ids[i]] & set(TOP10) == labels[train_ids[order[i, 0]]] & set(TOP10) for i in range(len(test_ids))])
print(f"1-NN has the same top-10 label set as the test story for {same:.3f} of test stories")
json.dump({"rocchio": roc[:2], "sweep": sweep, "per_rocchio": roc[2], "per_knn30": k30[2]},
          open(Path(__file__).with_name("data") / "reuters_knn.json", "w"))
