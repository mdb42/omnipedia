"""K-means and hierarchical clustering on single-label Reuters-21578 stories.
Local only; not deployed. Requires nltk (with the reuters corpus) and numpy.

Run as a script, it prints the ten-run tables (random and k-means++ seeding), RSS by K, the contingency table of the
lowest-RSS k-means++ run and the seed-0 600-story HAC comparison, then asserts every number the library pages
k-means-in-practice, clustering-evaluation, hierarchical-clustering and text-clustering take from that output
(about 20 minutes). The other scripts import it for the vectors only."""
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
N_SINGLE_LABEL = len(ids)   # 7,496 stories before those with no feature term are set aside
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
    r3 = lambda x: round(float(x), 3)
    print("docs", N, "classes", collections.Counter(CATS[g] for g in gold), "features", X.shape[1])
    print("single-label stories in the six categories", N_SINGLE_LABEL, "set aside (no feature term)", N_SINGLE_LABEL - N,
          "stop words", len(STOP))
    ten = {}
    for init in ("random", "kmeans++"):
        rows = []
        for seed in range(10):
            a, rss, it = kmeans(X, 6, np.random.default_rng(seed), init)
            rows.append((rss, purity(a, gold), nmi(a, gold), rand_index(a, gold), it))
        rs = np.array(rows)
        best = rows[int(rs[:, 0].argmin())]
        ten[init] = (rs, best)
        print(f"{init:9s} RSS min {rs[:,0].min():.1f} max {rs[:,0].max():.1f} | purity {rs[:,1].min():.3f}-{rs[:,1].max():.3f} | NMI {rs[:,2].min():.3f}-{rs[:,2].max():.3f} | RI {rs[:,3].min():.3f}-{rs[:,3].max():.3f} | iters {int(rs[:,4].min())}-{int(rs[:,4].max())} | best-RSS run purity {best[1]:.3f} NMI {best[2]:.3f} RI {best[3]:.3f}")
    print("RSS by K (best of 5 k-means++ runs):")
    rss_by_k = {}
    for K in (2, 3, 4, 5, 6, 8, 10, 12, 15, 20):
        best = min(kmeans(X, K, np.random.default_rng(s), "kmeans++")[1] for s in range(5))
        rss_by_k[K] = best
        print(f"  K={K:2d} RSS {best:.1f}")
    a, rss, _ = min((kmeans(X, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    best_a, best_rss = a, rss
    print("contingency (rows clusters, cols classes):", CATS)
    table, top_terms = [], []
    for k in range(6):
        top = np.argsort(-X[a == k].mean(0))[:10]
        table.append([int(v) for v in np.bincount(gold[a == k], minlength=6)]); top_terms.append([vocab[i] for i in top])
        print(k, table[-1], top_terms[-1])
    # hierarchical on a sample
    rng = np.random.default_rng(0); idx = rng.choice(N, 600, replace=False); S = X[idx]; G = gold[idx]
    sim = S @ S.T
    hac = {}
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
        hac[method] = (purity(a, G), nmi(a, G), rand_index(a, G), sizes, zero, len(merge_sims))
        print(f"HAC {method:8s} purity {purity(a, G):.3f} NMI {nmi(a, G):.3f} RI {rand_index(a, G):.3f} sizes {sizes} merges at similarity 0: {zero} of {len(merge_sims)}")
    a, _, _ = min((kmeans(S, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    km_sample = (purity(a, G), nmi(a, G), rand_index(a, G))
    print(f"K-means on same sample purity {purity(a, G):.3f} NMI {nmi(a, G):.3f} RI {rand_index(a, G):.3f}")

    # --- every number the pages take from this output, rounded as printed (Dec 2026)
    # the collection (k-means-in-practice, text-clustering)
    counts = collections.Counter(CATS[g] for g in gold)
    assert dict(counts) == {"earn": 3918, "acq": 2292, "crude": 373, "trade": 326, "money-fx": 307, "interest": 271}
    assert N == 7487 and N_SINGLE_LABEL == 7496 and N_SINGLE_LABEL - N == 9 and X.shape[1] == 3000 and len(STOP) == 34
    assert min(counts[c] for c in CATS[2:]) == 271 and max(counts[c] for c in CATS[2:]) == 373
    # ten runs from random starts
    rs, best = ten["random"]
    assert (round(float(rs[:, 0].min()), 1), round(float(rs[:, 0].max()), 1)) == (6532.6, 6594.7)
    assert (r3(rs[:, 1].min()), r3(rs[:, 1].max())) == (0.703, 0.803)
    assert (r3(rs[:, 2].min()), r3(rs[:, 2].max())) == (0.372, 0.496)
    assert (r3(rs[:, 3].min()), r3(rs[:, 3].max())) == (0.659, 0.721)
    assert (int(rs[:, 4].min()), int(rs[:, 4].max())) == (16, 69)
    assert (r3(best[1]), r3(best[2]), r3(best[3])) == (0.788, 0.466, 0.702)
    assert best[1] < rs[:, 1].max()                                   # "high but not the highest of the ten"
    rnd_spread = rs[:, 0].max() / rs[:, 0].min() - 1
    print(f"random starts: RSS spread {100 * rnd_spread:.2f}%, purity range {np.ptp(rs[:, 1]):.3f}, NMI range {np.ptp(rs[:, 2]):.3f}")
    assert 0.009 < rnd_spread < 0.011                                 # "about one percent" (0.95%)
    assert round(float(np.ptp(rs[:, 1])), 2) == 0.10 and round(float(np.ptp(rs[:, 2])), 2) == 0.12   # "ten points", "twelve"
    # ten runs seeded by k-means++
    rp, bestp = ten["kmeans++"]
    assert (round(float(rp[:, 0].min()), 1), round(float(rp[:, 0].max()), 1)) == (6528.7, 6582.7)
    assert (r3(rp[:, 1].min()), r3(rp[:, 1].max())) == (0.713, 0.839)
    assert (r3(rp[:, 2].min()), r3(rp[:, 2].max())) == (0.352, 0.586)
    assert (r3(rp[:, 3].min()), r3(rp[:, 3].max())) == (0.652, 0.778)
    assert (int(rp[:, 4].min()), int(rp[:, 4].max())) == (15, 54)
    assert (r3(bestp[1]), r3(bestp[2]), r3(bestp[3])) == (0.744, 0.382, 0.652)
    assert round(bestp[0], 1) == 6528.7 and abs(bestp[0] - best_rss) < 1e-9
    # k-means++ lower at best and at worst; its purity and NMI ranges at least as wide; its best run lower on all three
    assert rp[:, 0].min() < rs[:, 0].min() and rp[:, 0].max() < rs[:, 0].max()
    assert np.ptp(rp[:, 1]) > np.ptp(rs[:, 1]) and np.ptp(rp[:, 2]) > np.ptp(rs[:, 2])
    assert bestp[1] < best[1] and bestp[2] < best[2] and bestp[3] < best[3]
    # RSS by K, best of five k-means++ runs, rounded once to whole numbers (K = 15 is 6283.48, so 6,283), as
    # k-means-in-practice prints them; lloyd_worked.py's Problem 2 uses the same table.
    print("RSS by K, unrounded:", {K: round(v, 3) for K, v in rss_by_k.items()})
    assert {K: round(v) for K, v in rss_by_k.items()} == {2: 6848, 3: 6684, 4: 6639, 5: 6591, 6: 6529, 8: 6474,
                                                         10: 6399, 12: 6354, 15: 6283, 20: 6199}
    ks = sorted(rss_by_k)
    per_cluster = [(rss_by_k[k0] - rss_by_k[k1]) / (k1 - k0) for k0, k1 in zip(ks, ks[1:])]
    print("RSS drop per added cluster:", [round(d, 1) for d in per_cluster])
    assert per_cluster[0] == max(per_cluster)                         # the largest drop is from two clusters to three
    assert all(15 <= d <= 65 for d in per_cluster[1:])               # "roughly 15 to 60 per added cluster"
    assert all(rss_by_k[k0] - rss_by_k[k1] < 6000 for k0, k1 in zip(ks, ks[1:]))   # no step near AIC's 6,000
    # the contingency table of the lowest-RSS k-means++ run, and its centroids' top terms
    assert table == [[413, 2069, 94, 0, 2, 3], [515, 0, 0, 0, 0, 0], [835, 0, 0, 0, 0, 0],
                     [866, 1, 0, 0, 0, 0], [777, 222, 279, 326, 305, 268], [512, 0, 0, 0, 0, 0]]
    assert {"qtly", "div"} <= set(top_terms[1]) and "loss" in top_terms[2]
    assert {"st", "qtr"} <= set(top_terms[3]) and {"nine", "mth"} <= set(top_terms[5])
    assert {"rate", "billion", "bank", "trade", "market"} <= set(top_terms[4])
    assert round(279 / 373, 2) == 0.75 and table[4][4] == 305 and table[4][5] == 268   # "three quarters of crude"
    print(f"lowest-RSS run: purity {sum(max(r) for r in table)}/{N}, mixed cluster outside earn {sum(table[4]) - table[4][0]}")
    assert sum(max(r) for r in table) == 5574 and sum(table[4]) - table[4][0] == 1400
    # seed-0 sample of 600 stories (hierarchical-clustering)
    print(f"seed-0 sample: earn share {np.mean(G == 0):.3f}")
    assert r3(np.mean(G == 0)) == 0.517
    pages_hac = {"single": (0.523, 0.018, 0.379, [595, 1, 1, 1, 1, 1], 0),
                 "complete": (0.532, 0.036, 0.394, [577, 9, 5, 4, 3, 2], 27),
                 "average": (0.725, 0.369, 0.689, [308, 261, 9, 9, 8, 5], 0)}
    for method, (p_, n_, ri_, sizes_, zero_) in pages_hac.items():
        pu, nm, ri, sizes, zero, merges = hac[method]
        assert (r3(pu), r3(nm), r3(ri), sizes, zero, merges) == (p_, n_, ri_, sizes_, zero_, 594), method
    assert tuple(r3(v) for v in km_sample) == (0.753, 0.409, 0.691)
    assert all(km_sample[i] > hac["average"][i] for i in range(3))   # k-means slightly better on all three
    print("all reuters_kmeans asserts passed")
