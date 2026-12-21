"""Linkage criteria against k-means on 30 random samples of 600 Reuters stories (hierarchical-clustering.md).

reuters_kmeans.py compares single, complete and average (cross-pair) linkage with k-means on one sample of 600
stories, drawn with seed 0. This script repeats that comparison on 30 samples (seeds 0 to 29; seed 0 is the
sample of reuters_kmeans.py) with the same HAC loop, the same tie rule (np.argmax takes the first maximum in
row order) and the same k-means reference (lowest RSS of ten k-means++ runs on the sample), and reports the
median and interquartile range. Writes reuters_hac_samples.json.

Needs the NLTK Reuters corpus (see ../reuters/README.md).
Run (a few minutes): NLTK_DATA_DIR=... python reuters_hac_samples.py
     python reuters_hac_samples.py --check   re-asserts the published numbers from the stored JSON (no corpus)
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "reuters_hac_samples.json")
METHODS = ("single", "complete", "average")


def hac(sim, method, k=6):
    """The loop of reuters_kmeans.py. Returns the assignment at k clusters and the merge similarities."""
    n = len(sim); M = sim.copy(); np.fill_diagonal(M, -np.inf)
    merge_sims = []; size = np.ones(n); members = {i: [i] for i in range(n)}
    while len(members) > k:
        i, j = np.unravel_index(np.argmax(M), M.shape)
        merge_sims.append(float(M[i, j]))
        if method == "single": new = np.maximum(M[i], M[j])
        elif method == "complete": new = np.minimum(M[i], M[j])
        else: new = (size[i] * M[i] + size[j] * M[j]) / (size[i] + size[j])
        M[i, :] = new; M[:, i] = new; M[i, i] = -np.inf
        M[j, :] = -np.inf; M[:, j] = -np.inf
        size[i] += size[j]; members[i] += members.pop(j)
    a = np.empty(n, int)
    for c, mem in enumerate(members.values()): a[mem] = c
    return a, merge_sims


def run():
    import reuters_restarts as RR
    R = RR.R
    rows = []
    for seed in range(30):
        rng = np.random.default_rng(seed); idx = rng.choice(R.N, 600, replace=False); S = R.X[idx]; G = R.gold[idx]
        sim = S @ S.T
        row = dict(seed=seed, earn=float((G == 0).mean()))
        for method in METHODS:
            a, ms = hac(sim, method)
            sizes = sorted(np.bincount(a).tolist(), reverse=True)
            row[method] = dict(sizes=sizes, largest=sizes[0], zero_merges=sum(1 for v in ms if v <= 1e-12),
                               monotone=all(b <= a_ + 1e-9 for a_, b in zip(ms, ms[1:])), **RR.score(a, G))
        a, _, _ = min((R.kmeans(S, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
        row["kmeans"] = dict(sizes=sorted(np.bincount(a, minlength=6).tolist(), reverse=True), **RR.score(a, G))
        row["kmeans"]["largest"] = row["kmeans"]["sizes"][0]
        rows.append(row)
        print(f"sample {seed:2d}: " + " | ".join(f"{m} NMI {row[m]['nmi']:.3f} largest {row[m]['largest']}" for m in METHODS + ("kmeans",)), flush=True)
    json.dump(rows, open(OUT, "w"), indent=0)
    return rows


def report(rows):
    q = lambda vs: [float(np.percentile(vs, p)) for p in (50, 25, 75)]
    fmt = lambda v, d=3: f"{v[0]:.{d}f} ({v[1]:.{d}f} to {v[2]:.{d}f})"
    tab = {}
    print("median (IQR) over 30 samples of 600")
    for m in METHODS + ("kmeans",):
        tab[m] = {k: q([r[m][k] for r in rows]) for k in ("purity", "nmi", "ri", "ari", "largest")}
        print(f"   {m:9s} purity {fmt(tab[m]['purity'])}  NMI {fmt(tab[m]['nmi'])}  RI {fmt(tab[m]['ri'])}  "
              f"ARI {fmt(tab[m]['ari'])}  largest cluster {fmt(tab[m]['largest'], 0)}")
    zero = [r["complete"]["zero_merges"] for r in rows]
    print(f"   complete linkage: merges at similarity zero before the six-cluster cut, median {np.median(zero):.0f}, "
          f"range {min(zero)} to {max(zero)}; samples with at least one: {sum(z > 0 for z in zero)}")
    wins = {m: sum(r[m]["nmi"] > r["kmeans"]["nmi"] for r in rows) for m in METHODS}
    wins_ari = {m: sum(r[m]["ari"] > r["kmeans"]["ari"] for r in rows) for m in METHODS}
    print(f"   samples in which the linkage has the higher NMI than k-means: {wins}; the higher ARI: {wins_ari}")
    print(f"   single linkage: samples whose largest cluster has at least 590 stories: {sum(r['single']['largest'] >= 590 for r in rows)}")
    print(f"   every merge sequence monotone: {all(r[m]['monotone'] for r in rows for m in METHODS)}")
    big = [(r["seed"], r["average"]["largest"], round(r["average"]["nmi"], 3)) for r in rows if r["average"]["largest"] >= 450]
    print(f"   average linkage with one cluster of 450 or more stories: {big}; "
          f"largest k-means cluster over all samples: {max(r['kmeans']['largest'] for r in rows)}")
    earn_n = [round(r["earn"] * 600) for r in rows]
    km_below_earn = sum(r["kmeans"]["largest"] < e for r, e in zip(rows, earn_n))
    print(f"   earn stories per sample: min {min(earn_n)}, median {np.median(earn_n):.0f}, max {max(earn_n)}; "
          f"samples whose largest k-means cluster is smaller than earn: {km_below_earn}")

    # --- the numbers as published in hierarchical-clustering.md
    r3 = lambda v: [round(x, 3) for x in v]
    s0 = rows[0]                                             # the single-sample table (seed 0)
    assert s0["seed"] == 0 and round(s0["earn"], 3) == 0.517
    assert [(round(s0[m]["purity"], 3), round(s0[m]["nmi"], 3), round(s0[m]["ri"], 3)) for m in METHODS + ("kmeans",)] == [
        (0.523, 0.018, 0.379), (0.532, 0.036, 0.394), (0.725, 0.369, 0.689), (0.753, 0.409, 0.691)]
    assert s0["single"]["sizes"] == [595, 1, 1, 1, 1, 1] and s0["complete"]["sizes"] == [577, 9, 5, 4, 3, 2]
    assert s0["average"]["sizes"] == [308, 261, 9, 9, 8, 5] and s0["complete"]["zero_merges"] == 27
    want = {"single": ([0.525, 0.515, 0.541], [0.023, 0.017, 0.025], [0.379, 0.373, 0.391], [595, 594, 595]),
            "complete": ([0.536, 0.525, 0.551], [0.051, 0.039, 0.066], [0.399, 0.392, 0.409], [581, 577, 585]),
            "average": ([0.738, 0.720, 0.753], [0.394, 0.368, 0.442], [0.720, 0.690, 0.736], [307, 297, 316]),
            "kmeans": ([0.729, 0.710, 0.761], [0.384, 0.358, 0.447], [0.672, 0.648, 0.689], [193, 182, 221])}
    for m, (pu, nm, ri, lg) in want.items():
        assert r3(tab[m]["purity"]) == pu and r3(tab[m]["nmi"]) == nm and r3(tab[m]["ri"]) == ri, (m, tab[m])
        assert [round(x) for x in tab[m]["largest"]] == lg, (m, tab[m]["largest"])
    assert len(rows) == 30 and all(r["single"]["largest"] >= 590 for r in rows)
    assert (min(zero), int(np.median(zero)), max(zero)) == (21, 28, 32)
    assert wins["average"] == 16 and sum(r["average"]["ri"] > r["kmeans"]["ri"] for r in rows) == 22
    assert wins["single"] == wins["complete"] == 0
    assert [b[0] for b in big] == [3, 6, 28] and min(b[1] for b in big) == 569 and max(b[1] for b in big) == 590
    assert min(b[2] for b in big) >= 0.035 and max(b[2] for b in big) <= 0.19
    assert max(r["kmeans"]["largest"] for r in rows) < 450
    assert all(r[m]["monotone"] for r in rows for m in METHODS)
    # adjusted Rand index (Dec 2026): average linkage ahead of k-means
    assert r3(tab["average"]["ari"]) == [0.422, 0.371, 0.460] and r3(tab["kmeans"]["ari"]) == [0.222, 0.166, 0.283]
    assert wins_ari["average"] == 28 and wins_ari["single"] == wins_ari["complete"] == 0
    assert max(r["kmeans"]["largest"] for r in rows) == 301
    # earn stories per sample, and k-means's largest cluster below the earn count in every sample
    assert (min(earn_n), max(earn_n)) == (285, 343) and km_below_earn == 30
    return tab, zero, wins, wins_ari


if __name__ == "__main__":
    rows = json.load(open(OUT)) if "--check" in sys.argv else run()
    report(rows)
