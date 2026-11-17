"""kNN for many values of k, and Rocchio, on the reuters_vector.py setup, with sparse matrices.

The categories are VS10 from reuters_nb.py (earn, acq, grain and the categories ranked 11 to 17),
deliberately not the ten largest. Multinomial Naive Bayes (all features, as in reuters_nb.py) is
evaluated on the same categories for comparison. Checks that it reproduces reuters_vector.py at
k = 1, 5, 10, 30, then sweeps k and reports how often the nearest neighbour of a test story shares
its label set. Writes data/reuters_knn.json.
    python reuters_knn.py      (set NLTK_DATA_DIR if the data is elsewhere)
"""
import collections
import json
import math
from pathlib import Path

import numpy as np
from scipy import sparse

from reuters_nb import VS10 as TOP10, labels, predict_multinomial, test_ids, tokens, train_ids, train_multinomial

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
    # A category is assigned when its neighbours hold more than half the similarity weight. The two weights
    # are summed exactly (math.fsum), so that an exact tie stays a tie: two test stories have ten identical
    # training stories as their nearest neighbours, five in earn and five not, and a rounded sum put their
    # share at 0.5000000000000001 (micro-F1 0.860 at k = 10 where the rule gives 0.859).
    s = simk[:, :k]
    def pred(c):
        inc = Ytr[c][order[:, :k]]
        return np.array([math.fsum(r[m]) > math.fsum(r[~m]) for r, m in zip(s, inc)])
    return evaluate(pred)


def centroid(rows):
    c = np.asarray(Xtr[rows].mean(0)).ravel()
    return c / np.linalg.norm(c)


print("training stories per category:", {c: int(Ytr[c].sum()) for c in TOP10}, "of", N)
print(f"earn and acq hold {(Ytr['earn'] | Ytr['acq']).mean():.3f} of the training stories")
full_vocab = {t for f in train_ids for t in tokens[f]}
nb_models = {c: train_multinomial(train_ids, c, full_vocab) for c in TOP10}
nb = evaluate(lambda c: np.array([predict_multinomial(nb_models[c], f, full_vocab) for f in test_ids]))
print(f"Multinomial NB micro {nb[0]:.3f} macro {nb[1]:.3f}")
cents = {c: (centroid(Ytr[c]), centroid(~Ytr[c])) for c in TOP10}
roc = evaluate(lambda c: Xte @ cents[c][0] > Xte @ cents[c][1])
print(f"Rocchio micro {roc[0]:.3f} macro {roc[1]:.3f} (reuters_vector: 0.724 / 0.485)")
# reuters_vector.py prints the same values: both scripts sum the votes exactly (see knn above).
ref = {1: (0.752, 0.678), 5: (0.829, 0.749), 10: (0.859, 0.755), 30: (0.894, 0.745)}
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
print("best micro at k =", best[0], " best macro at k =", max(sweep, key=lambda x: x[2])[0])
# per-category F1 for Rocchio, kNN k=30, Naive Bayes
k30 = knn(30)
print("per-category F1  Rocchio / kNN30 / NB:",
      {c: (round(roc[2][c], 3), round(k30[2][c], 3), round(nb[2][c], 3)) for c in TOP10})
# what the 100 nearest neighbours of the oilseed test stories are labelled
oil = np.where(Yte["oilseed"])[0]
for k in (5, 30, 100):
    nbrs = [train_ids[j] for i in oil for j in order[i, :k]]
    share = collections.Counter(c for g in nbrs for c in labels[g])
    print(f"oilseed test stories, {k} nearest neighbours: share labelled oilseed {share['oilseed'] / len(nbrs):.3f}, "
          f"grain {share['grain'] / len(nbrs):.3f}, veg-oil {share['veg-oil'] / len(nbrs):.3f}, "
          f"soybean {share['soybean'] / len(nbrs):.3f}")
print("oilseed kNN F1 by k:", {k: round(knn(k)[2]["oilseed"], 3) for k in (5, 10, 30, 100)})
# Rocchio's negative centroid: how similar is it to the positive one, and to typical stories
for c in ("grain", "earn"):
    p, n = cents[c]
    print(f"{c}: cosine between positive and negative centroids {p @ n:.3f}")
# nearest neighbour shares the same top-10 label set
same = np.mean([labels[test_ids[i]] & set(TOP10) == labels[train_ids[order[i, 0]]] & set(TOP10) for i in range(len(test_ids))])
print(f"1-NN has the same top-10 label set as the test story for {same:.3f} of test stories")
json.dump({"categories": TOP10, "rocchio": roc[:2], "nb": nb[:2], "sweep": sweep, "per_rocchio": roc[2],
           "per_knn30": k30[2], "per_nb": nb[2]},
          open(Path(__file__).with_name("data") / "reuters_knn.json", "w"))
