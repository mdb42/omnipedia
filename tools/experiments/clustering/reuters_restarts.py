"""Seeded K-means experiments on the six-category Reuters collection of reuters_kmeans.py,
reported as median and interquartile range over 30 runs (repository convention).

  1. K = 6, 30 seeds each for random and k-means++ seeding: RSS, purity, NMI, Rand index,
     adjusted Rand index, iterations.
  2. Restarts: 30 replicates; replicate i keeps the lowest-RSS of r runs (seeds 5i .. 5i+r-1)
     for r = 1, 3, 5.
  3. K from 2 to 50 (nine values), 30 k-means++ seeds each: RSS and the external measures, plus the same
     measures for random clusterings of the same sizes (a chance baseline).

The K-means here is the algorithm of reuters_kmeans.kmeans, with the same random-number use,
written to avoid recomputing |x|^2 every iteration; check_same() confirms it reproduces the
original's RSS and iteration count. Output: reuters_restarts.json next to this script.
Run (one to several hours, depending on the machine): NLTK_DATA_DIR=... python reuters_restarts.py
"""
import json, math, os, sys, time, collections
import numpy as np
import reuters_kmeans as R

X, gold = R.X, R.gold
X2 = (X ** 2).sum(1)


def kmeans(X, K, rng, init="random", iters=100):
    if init == "random":
        C = X[rng.choice(len(X), K, replace=False)].copy()
    else:
        C = [X[rng.integers(len(X))]]
        d2 = ((X - C[0]) ** 2).sum(1)
        for _ in range(K - 1):
            C.append(X[rng.choice(len(X), p=d2 / d2.sum())])
            d2 = np.minimum(d2, ((X - C[-1]) ** 2).sum(1))
        C = np.array(C)
    for it in range(iters):
        d2 = X2[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]
        a = d2.argmin(1)
        counts = np.bincount(a, minlength=K)
        sums = np.eye(K)[a].T @ X
        newC = np.where(counts[:, None] > 0, sums / np.maximum(counts, 1)[:, None], C)
        if np.allclose(newC, C):
            break
        C = newC
    rss = float(((X - C[a]) ** 2).sum())
    return a, rss, it + 1


def ari(a, g):
    pairs = lambda c: sum(v * (v - 1) // 2 for v in c.values())
    n = len(g)
    sc, cl, tp = pairs(collections.Counter(a)), pairs(collections.Counter(g)), pairs(collections.Counter(zip(a, g)))
    exp = sc * cl / (n * (n - 1) // 2)
    return (tp - exp) / ((sc + cl) / 2 - exp)


def score(a, g):
    a = list(map(int, a)); g = list(map(int, g))
    return dict(purity=R.purity(np.array(a), np.array(g)), nmi=R.nmi(a, g), ri=R.rand_index(a, g), ari=ari(a, g))


def check_same():
    for seed in range(2):
        for init in ("random", "kmeans++"):
            a1, r1, i1 = R.kmeans(X, 6, np.random.default_rng(seed), init)
            a2, r2, i2 = kmeans(X, 6, np.random.default_rng(seed), init)
            print("check", init, seed, round(r1, 6), round(r2, 6), i1, i2, "same assignment", bool((a1 == a2).all()))


def q(vs):
    vs = np.asarray(vs, float)
    return [float(np.percentile(vs, 50)), float(np.percentile(vs, 25)), float(np.percentile(vs, 75))]


if __name__ == "__main__":
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reuters_restarts.json")
    t0 = time.time()
    check_same()
    out = {"N": int(len(X)), "runs": {}, "restarts": {}, "byK": {}}
    # 1 and 2: 150 runs per seeding method, seeds 0..149
    for init in ("random", "kmeans++"):
        runs = []
        for seed in range(150):
            a, rss, it = kmeans(X, 6, np.random.default_rng(seed), init)
            runs.append(dict(seed=seed, rss=rss, iters=it, **score(a, gold)))
            if seed % 25 == 24:
                print(init, seed + 1, 'runs', f'{time.time() - t0:.0f}s', flush=True)
        out["runs"][init] = runs
        first = [runs[5 * i] for i in range(30)]
        print(init, {k: [round(x, 4) for x in q([r[k] for r in first])] for k in ("rss", "purity", "nmi", "ri", "ari", "iters")},
              f"{time.time() - t0:.0f}s", flush=True)
        for r in (1, 3, 5):
            best = [min(runs[5 * i: 5 * i + r], key=lambda x: x["rss"]) for i in range(30)]
            out["restarts"].setdefault(init, {})[r] = best
            print("  best of", r, {k: [round(x, 4) for x in q([b[k] for b in best])] for k in ("rss", "purity", "nmi", "ari")}, flush=True)
    # 3: K sweep with k-means++
    json.dump(out, open(out_path, "w"))
    for K in (2, 3, 4, 6, 8, 12, 20, 30, 50):
        rows = []
        for seed in range(30):
            a, rss, it = kmeans(X, K, np.random.default_rng(seed), "kmeans++")
            s = score(a, gold)
            perm = np.random.default_rng(1000 + seed).permutation(len(a))
            s_rand = score(a[perm], gold)     # same cluster sizes, membership shuffled
            rows.append(dict(seed=seed, rss=rss, iters=it, **s, **{"chance_" + k: v for k, v in s_rand.items()}))
        out["byK"][K] = rows
        print("K", K, {k: [round(x, 4) for x in q([r[k] for r in rows])] for k in ("rss", "purity", "nmi", "ari", "chance_purity", "chance_nmi", "chance_ari")},
              f"{time.time() - t0:.0f}s", flush=True)
        json.dump(out, open(out_path, "w"))
    # singletons, for reference
    single = list(range(len(gold)))
    out["singletons"] = dict(nmi=R.nmi(single, list(map(int, gold))))
    print("singletons NMI", out["singletons"])
    json.dump(out, open(out_path, "w"))
