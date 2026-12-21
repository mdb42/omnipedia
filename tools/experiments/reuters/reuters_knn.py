"""kNN for many values of k, and Rocchio, on the reuters_vector.py setup, with sparse matrices
(the numbers of the library page Vector Space Classification).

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

# ---- Checks of every number the Vector Space Classification page takes from this script ----
# Each is rounded as the page prints it and compared with the unrounded value.
r3 = lambda v: round(float(v), 3)
cats_by_size = collections.Counter(c for f in train_ids for c in labels[f]).most_common()
rank = {c: i + 1 for i, (c, _) in enumerate(cats_by_size)}
print("ranks by training size:", {c: rank[c] for c in TOP10}, "next:", cats_by_size[17])
assert [rank[c] for c in TOP10] == [1, 2, 4, 11, 12, 13, 14, 15, 16, 17]
oil_grain = sum("grain" in labels[f] for f in train_ids if "oilseed" in labels[f])
print(f"oilseed training stories also labeled grain: {oil_grain} of {int(Ytr['oilseed'].sum())}")
assert oil_grain == 60 and int(Ytr["oilseed"].sum()) == 124
sizes = {c: int(Ytr[c].sum()) for c in TOP10}
assert N == 7769 and len(test_ids) == 3019 and min(sizes[c] for c in TOP10[3:]) == 94 and max(sizes[c] for c in TOP10[3:]) == 140
assert r3((Ytr["earn"] | Ytr["acq"]).mean()) == 0.581
# the results table and the opening
assert (r3(roc[0]), r3(roc[1])) == (0.724, 0.485) and (r3(nb[0]), r3(nb[1])) == (0.884, 0.703)
sw = {k: (a, b) for k, a, b in sweep}
for k, (a, b) in {1: (0.752, 0.678), 5: (0.829, 0.749), 10: (0.859, 0.755), 30: (0.894, 0.745)}.items():
    assert (r3(sw[k][0]), r3(sw[k][1])) == (a, b), k
# the sweep as the page and the figure caption describe it
assert max(sw, key=lambda k: sw[k][0]) == 75 and r3(sw[75][0]) == 0.898
assert max(sw, key=lambda k: sw[k][1]) == 7 and r3(sw[7][1]) == 0.758 and r3(sw[100][1]) == 0.641 and sw[100][1] < nb[1]
assert all(0.894 <= r3(sw[k][0]) <= 0.898 for k in (30, 40, 50, 75, 100))
assert all(r3(sw[k][1]) >= 0.745 for k in (7, 10, 15, 20, 30))        # "stays near 0.75 up to k = 30"
assert round(sw[75][0] - sw[40][0], 3) == 0.001                         # "0.001 higher"
assert sw[5][1] > nb[1] and sw[5][0] < nb[0] and sw[30][0] > nb[0] and sw[30][1] > nb[1]
assert sw[1][0] < nb[0] and sw[1][1] < nb[1]
# per-category F1 (Rocchio, kNN k = 30, Naive Bayes)
per = {"earn": (0.949, 0.962, 0.948), "acq": (0.907, 0.863, 0.953), "grain": (0.599, 0.818, 0.710),
       "money-supply": (0.307, 0.737, 0.698), "dlr": (0.335, 0.648, 0.476), "sugar": (0.270, 0.746, 0.619),
       "oilseed": (0.285, 0.413, 0.512), "coffee": (0.418, 0.857, 0.807), "gnp": (0.188, 0.759, 0.643),
       "gold": (0.589, 0.653, 0.667)}
for c, v in per.items():
    assert (r3(roc[2][c]), r3(k30[2][c]), r3(nb[2][c])) == v, c
small = TOP10[3:]
assert all(roc[2][c] < 0.6 for c in small)
assert {c for c in small if roc[2][c] < k30[2][c] / 2} == {"money-supply", "sugar", "coffee", "gnp"}
assert {c for c in small if k30[2][c] > nb[2][c]} == {"money-supply", "dlr", "sugar", "coffee", "gnp"}
lead_small = sum(k30[2][c] - nb[2][c] for c in small); lead_large = sum(k30[2][c] - nb[2][c] for c in TOP10[:3])
print(f"kNN30 lead over NB: small {lead_small:.5f}, large {lead_large:.5f}, /10 {(lead_small + lead_large) / 10:.3f}")
assert r3(lead_small) == 0.390 and r3(lead_large) == 0.031 and r3((lead_small + lead_large) / 10) == r3(k30[1] - nb[1]) == 0.042
# oilseed neighbourhoods and F1
def oil_share(k, c):
    nbrs = [train_ids[j] for i in oil for j in order[i, :k]]
    return sum(c in labels[g] for g in nbrs) / len(nbrs)
assert r3(oil_share(5, "oilseed")) == 0.489 and r3(oil_share(100, "oilseed")) == 0.241 and r3(oil_share(100, "grain")) == 0.500
assert r3(knn(5)[2]["oilseed"]) == 0.568 and r3(knn(100)[2]["oilseed"]) == 0.118
# Rocchio's two centroids
assert r3(cents["grain"][0] @ cents["grain"][1]) == 0.448 and r3(cents["earn"][0] @ cents["earn"][1]) == 0.343
print("reuters_knn checks: all passed")
