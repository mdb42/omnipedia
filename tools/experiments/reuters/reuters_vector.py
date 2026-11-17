"""Rocchio and kNN classification on the reuters_nb.py text processing, for the VS10 categories."""
from reuters_nb import *
TOP10 = VS10  # the category set for the vector space experiments (see reuters_nb.py)
N = len(train_ids)
df = collections.Counter(t for f in train_ids for t in set(tokens[f]))
def vec(f):
    c = collections.Counter(t for t in tokens[f] if t in df)
    v = {t: (1 + math.log10(x)) * math.log10(N / df[t]) for t, x in c.items()}
    n = math.sqrt(sum(x * x for x in v.values())) or 1
    return {t: x / n for t, x in v.items()}
V = {f: vec(f) for f in train_ids + test_ids}
inv = collections.defaultdict(list)
for f in train_ids:
    for t, x in V[f].items(): inv[t].append((f, x))
def neighbors(f, k):
    s = collections.defaultdict(float)
    for t, x in V[f].items():
        for g, y in inv[t]: s[g] += x * y
    return sorted(s.items(), key=lambda z: -z[1])[:k]
def centroid(ids):
    c = collections.defaultdict(float)
    for f in ids:
        for t, x in V[f].items(): c[t] += x / len(ids)
    n = math.sqrt(sum(x * x for x in c.values())); return {t: x / n for t, x in c.items()}
def cos(a, b): return sum(x * b.get(t, 0) for t, x in a.items())
def run(name, predict):
    TP = FP = FN = 0; per = {}
    for cls in TOP10:
        tp = fp = fn = 0
        for f in test_ids:
            p = predict(cls, f); y = cls in labels[f]
            tp += p and y; fp += p and not y; fn += (not p) and y
        pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
        per[cls] = 2 * pr * rc / (pr + rc) if pr + rc else 0; TP += tp; FP += fp; FN += fn
    print(f"{name:14s} micro {2*TP/(2*TP+FP+FN):.3f} macro {sum(per.values())/10:.3f}")
cents = {c: (centroid([f for f in train_ids if c in labels[f]]), centroid([f for f in train_ids if c not in labels[f]])) for c in TOP10}
run("Rocchio", lambda c, f: cos(V[f], cents[c][0]) > cos(V[f], cents[c][1]))
cache = {}
for k in (1, 5, 10, 30):
    def knn(c, f, k=k):
        if (f, k) not in cache: cache[(f, k)] = neighbors(f, k)
        nb = cache[(f, k)]  # exact sums, so that an exact tie between the two sides stays a tie (see reuters_knn.py)
        return math.fsum(s for g, s in nb if c in labels[g]) > math.fsum(s for g, s in nb if c not in labels[g])
    run(f"kNN k={k}", knn)
