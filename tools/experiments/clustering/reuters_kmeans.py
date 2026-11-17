"""K-means and hierarchical clustering on single-label Reuters-21578 stories.
Local only; not deployed. Requires nltk (with the reuters corpus) and numpy."""
import collections, math, os, re, sys
import numpy as np
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from nltk.stem import PorterStemmer

CATS = ["earn", "acq", "crude", "trade", "money-fx", "interest"]
STOP = set("a an and are as at be but by for if in into is it no not of on or such that the their then there these they this to was will with said".split())
stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
def analyze(t): return [stem(w) for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 1]

ids = [f for f in reuters.fileids() if len(reuters.categories(f)) == 1 and reuters.categories(f)[0] in CATS]
gold = np.array([CATS.index(reuters.categories(f)[0]) for f in ids])
toks = [analyze(reuters.raw(f)) for f in ids]
df = collections.Counter(t for d in toks for t in set(d))
# Deterministic feature order (Nov 2026). Counter.most_common() keeps terms of equal document frequency in
# insertion order, and the insertion order came from iterating set(d), which changes with Python's string-hash
# seed from one process to the next. 201 terms share the cut-off frequency (df = 9) and 159 of them are kept,
# so the order matters. Ties are now broken by the first story that contains the term (the old insertion
# order, up to the order within one story) and then alphabetically, which does not depend on the hash seed.
first_doc = {}
for _i, _d in enumerate(toks):
    for _t in _d: first_doc.setdefault(_t, _i)
vocab = [t for t, c in sorted(df.items(), key=lambda kv: (-kv[1], first_doc[kv[0]], kv[0])) if c >= 3][:3000]
vi = {t: i for i, t in enumerate(vocab)}
N = len(ids)
X = np.zeros((N, len(vocab)))
for r, d in enumerate(toks):
    for t, c in collections.Counter(d).items():
        if t in vi: X[r, vi[t]] = (1 + math.log10(c)) * math.log10(N / df[t])
norms = np.linalg.norm(X, axis=1); keep = norms > 0
X, gold, ids = X[keep] / norms[keep, None], gold[keep], [i for i, k in zip(ids, keep) if k]
N = len(ids)

def kmeans(X, K, rng, init="random", iters=100):
    if init == "random":
        C = X[rng.choice(len(X), K, replace=False)].copy()
    else:  # k-means++: each new center chosen with probability proportional to squared distance
        C = [X[rng.integers(len(X))]]
        d2 = ((X - C[0]) ** 2).sum(1)
        for _ in range(K - 1):
            C.append(X[rng.choice(len(X), p=d2 / d2.sum())])
            d2 = np.minimum(d2, ((X - C[-1]) ** 2).sum(1))
        C = np.array(C)
    for it in range(iters):
        d2 = (X ** 2).sum(1)[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]
        a = d2.argmin(1)
        newC = np.array([X[a == k].mean(0) if np.any(a == k) else C[k] for k in range(K)])
        if np.allclose(newC, C): break
        C = newC
    rss = float(((X - C[a]) ** 2).sum())
    return a, rss, it + 1

def purity(a, g): return sum(np.bincount(g[a == k]).max() for k in set(a)) / len(g)
def nmi(a, g):
    n = len(g); I = 0.0
    ca, cg = collections.Counter(a), collections.Counter(g); joint = collections.Counter(zip(a, g))
    for (k, j), nkj in joint.items(): I += nkj / n * math.log(n * nkj / (ca[k] * cg[j]))
    H = lambda c: -sum(v / n * math.log(v / n) for v in c.values())
    return I / ((H(ca) + H(cg)) / 2)
def rand_index(a, g):
    pairs = lambda c: sum(v * (v - 1) // 2 for v in c.values())
    n = len(g); tp_fp = pairs(collections.Counter(a)); tp = pairs(collections.Counter(zip(a, g)))
    tp_fn = pairs(collections.Counter(g)); total = n * (n - 1) // 2
    fp, fn = tp_fp - tp, tp_fn - tp; tn = total - tp - fp - fn
    return (tp + tn) / total

if __name__ == "__main__":
    print("docs", N, "classes", collections.Counter(CATS[g] for g in gold), "features", X.shape[1])
    for init in ("random", "kmeans++"):
        rows = []
        for seed in range(10):
            a, rss, it = kmeans(X, 6, np.random.default_rng(seed), init)
            rows.append((rss, purity(a, gold), nmi(a, gold), rand_index(a, gold), it))
        rs = np.array(rows)
        best = rows[int(rs[:, 0].argmin())]
        print(f"{init:9s} RSS min {rs[:,0].min():.1f} max {rs[:,0].max():.1f} | purity {rs[:,1].min():.3f}-{rs[:,1].max():.3f} | NMI {rs[:,2].min():.3f}-{rs[:,2].max():.3f} | RI {rs[:,3].min():.3f}-{rs[:,3].max():.3f} | iters {int(rs[:,4].min())}-{int(rs[:,4].max())} | best-RSS run purity {best[1]:.3f} NMI {best[2]:.3f} RI {best[3]:.3f}")
    print("RSS by K (best of 5 k-means++ runs):")
    for K in (2, 3, 4, 5, 6, 8, 10, 12, 15, 20):
        best = min(kmeans(X, K, np.random.default_rng(s), "kmeans++")[1] for s in range(5))
        print(f"  K={K:2d} RSS {best:.1f}")
    a, rss, _ = min((kmeans(X, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    print("contingency (rows clusters, cols classes):", CATS)
    for k in range(6):
        top = np.argsort(-X[a == k].mean(0))[:10]
        print(k, [int(v) for v in np.bincount(gold[a == k], minlength=6)], [vocab[i] for i in top])
    # hierarchical on a sample
    rng = np.random.default_rng(0); idx = rng.choice(N, 600, replace=False); S = X[idx]; G = gold[idx]
    sim = S @ S.T
    for method in ("single", "complete", "average"):
        n = len(S); M = sim.copy(); np.fill_diagonal(M, -np.inf)
        merge_sims = []
        size = np.ones(n); members = {i: [i] for i in range(n)}; alive = np.ones(n, bool)
        while alive.sum() > 6:
            i, j = np.unravel_index(np.argmax(M), M.shape)
            merge_sims.append(M[i, j])
            if method == "single": new = np.maximum(M[i], M[j])
            elif method == "complete": new = np.minimum(M[i], M[j])
            else: new = (size[i] * M[i] + size[j] * M[j]) / (size[i] + size[j])
            M[i, :] = new; M[:, i] = new; M[i, i] = -np.inf
            M[j, :] = -np.inf; M[:, j] = -np.inf
            size[i] += size[j]; members[i] += members.pop(j); alive[j] = False
        a = np.empty(n, int)
        for c, mem in enumerate(members.values()): a[mem] = c
        sizes = sorted((len(m) for m in members.values()), reverse=True)
        zero = sum(1 for v in merge_sims if v <= 1e-12)
        print(f"HAC {method:8s} purity {purity(a, G):.3f} NMI {nmi(a, G):.3f} RI {rand_index(a, G):.3f} sizes {sizes} merges at similarity 0: {zero} of {len(merge_sims)}")
    a, _, _ = min((kmeans(S, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    print(f"K-means on same sample purity {purity(a, G):.3f} NMI {nmi(a, G):.3f} RI {rand_index(a, G):.3f}")
