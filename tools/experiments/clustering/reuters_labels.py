"""Reference pass (Nov 2026) additions to the Reuters experiments of k-means-in-practice.md.

1. RSS with a single cluster, for the AIC comparison of K = 1 with K = 2.
2. Cluster labeling (Manning, Raghavan and Schutze 2008, section 17.7) of the lowest-RSS k-means++
   clustering of reuters_kmeans.py: the highest centroid weights, the terms with the highest mutual
   information and chi-square between term presence and cluster membership, and the opening line
   of the story nearest each centroid.
3. Spherical k-means against standard k-means from the same 30 random starts (seeds 0, 5, ..., 145,
   the runs behind the 30-seed table), median and interquartile range.
4. A confidence interval for the rank correlation of RSS with NMI over the 300 stored runs.

Needs the NLTK Reuters corpus (see ../reuters/README.md) and reuters_restarts.json.
Run (about ten minutes): NLTK_DATA_DIR=... python reuters_labels.py
"""
import collections, json, math, os
import numpy as np
import reuters_restarts as RR

R = RR.R
X, gold, vocab, CATS = R.X, R.gold, R.vocab, R.CATS
N, M = X.shape
HERE = os.path.dirname(os.path.abspath(__file__))
q3 = lambda vs: [float(np.percentile(vs, p)) for p in (50, 25, 75)]
fmt = lambda v, d=3: f"{v[0]:.{d}f} ({v[1]:.{d}f} to {v[2]:.{d}f})"


def part_aic():
    print("== 1. One cluster ==")
    mu = X.mean(0)
    rss1 = float(((X - mu) ** 2).sum())
    print(f"   RSS(1) = {rss1:.1f} = N (1 - |mean|^2) = {N * (1 - float(mu @ mu)):.1f}; |mean| = {math.sqrt(float(mu @ mu)):.4f}")
    assert abs(rss1 - N * (1 - float(mu @ mu))) < 1e-6 and rss1 < N
    assert round(rss1, 1) == 7135.7 and round(rss1 - 6848.3) == 287 and N < 2 * 2 * M
    rss2 = 6848.3                                          # the lowest RSS found for K = 2 (reuters_kmeans.py)
    print(f"   AIC with lambda = 2M = {2 * M}: K = 1 scores {rss1 + 2 * M:.0f}, K = 2 scores {rss2 + 4 * M:.0f}")
    assert rss1 + 2 * M < rss2 + 4 * M and rss1 - rss2 < 2 * M
    return rss1


def part_labels():
    print("\n== 2. Cluster labels ==")
    a, rss, _ = min((R.kmeans(X, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    table = np.array([np.bincount(gold[a == k], minlength=6) for k in range(6)])
    print(f"   lowest RSS of 10 k-means++ runs: {rss:.1f}")
    # the published contingency table (k-means-in-practice.md); a few borderline stories can move with
    # the floating-point library, so compare cell by cell with a tolerance of five stories
    published = [[412, 2070, 94, 0, 2, 3], [515, 0, 0, 0, 0, 0], [836, 0, 0, 0, 0, 0],
                 [863, 1, 0, 0, 0, 0], [513, 0, 0, 0, 0, 0], [779, 221, 279, 326, 305, 268]]
    order = []
    for row in published:
        k = min(range(6), key=lambda k: np.abs(table[k] - row).sum())
        assert np.abs(table[k] - row).max() <= 5, (row, table[k].tolist())
        order.append(k)
    assert sorted(order) == list(range(6)) and abs(rss - 6528.7) < 0.1
    B = X > 0                                               # term presence
    df = B.sum(0).astype(float)
    out = []
    for num, k in enumerate(order, 1):
        mem = a == k
        n1 = float(mem.sum())
        cen = X[mem].mean(0)
        top_c = [vocab[i] for i in np.argsort(-cen)[:8]]
        n11 = B[mem].sum(0).astype(float); n10 = df - n11           # term present: in / out of the cluster
        n01 = n1 - n11; n00 = N - n1 - n10                          # term absent
        def term(nij, row, col):
            with np.errstate(divide="ignore", invalid="ignore"):
                v = nij / N * np.log2(N * nij / (row * col))
            return np.where(nij > 0, v, 0.0)
        mi = (term(n11, df, n1) + term(n01, N - df, n1) + term(n10, df, N - n1) + term(n00, N - df, N - n1))
        chi = N * (n11 * n00 - n10 * n01) ** 2 / ((n11 + n01) * (n11 + n10) * (n10 + n00) * (n01 + n00))
        positive = n11 / n1 > n10 / (N - n1)                         # more frequent inside the cluster than outside
        mark = lambda i: vocab[i] + ("" if positive[i] else " (-)")
        top_mi = [mark(i) for i in np.argsort(-mi)[:8]]
        top_chi = [mark(i) for i in np.argsort(-chi)[:8]]
        top_mi_pos = [vocab[i] for i in np.argsort(-np.where(positive, mi, -1))[:8]]
        near = int(np.argmax(np.where(mem, X @ cen, -np.inf)))       # nearest member: unit vectors, so largest dot product
        title = R.reuters.raw(R.ids[near]).strip().split("\n")[0].strip()
        out.append(dict(cluster=num, size=int(n1), table=table[k].tolist(), centroid=top_c, mi=top_mi, chi=top_chi,
                        mi_pos=top_mi_pos, title=title, title_cat=CATS[gold[near]]))
        print(f"   cluster {num} ({int(n1)} stories, {table[k].tolist()}):")
        print(f"      centroid:   {' '.join(top_c)}")
        print(f"      MI:         {', '.join(top_mi)}")
        print(f"      MI (terms more frequent inside only): {' '.join(top_mi_pos)}")
        print(f"      chi-square: {', '.join(top_chi)}")
        print(f"      overlap of the top eight: MI and chi-square {len(set(top_mi) & set(top_chi))}, "
              f"MI and centroid {len({t.split()[0] for t in top_mi} & set(top_c))}")
        print(f"      nearest story ({CATS[gold[near]]}): {title}")
        # one term spelled out for the hand check on the page
        if num == 2:
            i = vocab.index("qtly")
            cells = [int(n11[i]), int(n10[i]), int(n01[i]), int(n00[i])]
            print(f"      qtly: N11 {cells[0]} N10 {cells[1]} N01 {cells[2]} N00 {cells[3]}; MI {mi[i]:.4f} bits; chi-square {chi[i]:.0f}; "
                  f"centroid weight {cen[i]:.4f}")
            j = vocab.index("ct")
            print(f"      ct:   N11 {int(n11[j])} N10 {int(n10[j])} N01 {int(n01[j])} N00 {int(n00[j])}; MI {mi[j]:.4f} bits; "
                  f"chi-square {chi[j]:.0f}; centroid weight {cen[j]:.4f}")
    json.dump(out, open(os.path.join(HERE, "reuters_labels.json"), "w"), indent=1)
    check_labels(out)
    return out


def check_labels(out):
    """The label table as published in k-means-in-practice.md."""
    want = {1: ("share stock acquir it compani ha common inc", "v (-), net (-), shr (-), qtr (-), ct (-), rev (-), acquir, note (-)",
                "acquir it common compani stock sharehold acquisit share"),
            2: ("qtly div pai record prior april ct set", "div, qtly, record, pai, prior, april, v, ct", "div qtly record pai prior april v ct"),
            3: ("loss v profit shr rev net th ct", "loss, shr, v, net, th, rev, ct, qtr", "loss shr v net th rev ct qtr"),
            4: ("v shr net st ct qtr rev avg", "shr, v, net, qtr, st, ct, rev, it (-)", "shr v net qtr st ct rev avg"),
            5: ("rd nine mth v shr net qtr ct", "rd, nine, mth, qtr, shr, v, net, ct", "rd nine mth qtr shr v net ct"),
            6: ("rate billion bank pct he trade from market", "lt (-), he, ct (-), v (-), shr (-), rate, last, rev (-)",
                "he rate last market trade report see would")}
    chi = {1: "v (-), net (-), shr (-), ct (-), qtr (-), acquir, rev (-), common", 2: "qtly, div, pai, prior, record, payout, april, quarterli",
           3: "loss, th, shr, rev, net, v, profit, note", 4: "shr, st, qtr, v, net, rev, ct, it (-)",
           5: "rd, mth, nine, qtr, shr, net, v, ct", 6: "lt (-), he, ct (-), v (-), rate, last, market, trade"}
    for row in out:
        c, mi, pos = want[row["cluster"]]
        assert " ".join(row["centroid"]) == c and ", ".join(row["mi"]) == mi and " ".join(row["mi_pos"]) == pos, row["cluster"]
        assert ", ".join(row["chi"]) == chi[row["cluster"]], row["cluster"]
    assert [r["size"] for r in out] == [2581, 515, 836, 864, 513, 2178]
    assert [len(set(r["mi"]) & set(r["chi"])) for r in out] == [7, 6, 6, 8, 8, 6]
    assert [r["title_cat"] for r in out] == ["acq", "earn", "earn", "earn", "earn", "trade"]
    assert out[1]["title"].startswith("SHAWMUT CORP") and out[5]["title"].startswith("IMF, WORLD BANK TO MEET")
    # mutual information of qtly with cluster 2, from its four counts (hand check on the page)
    n11, n10, n01, n00, n = 426, 28, 89, 6944, 7487
    t = lambda nij, row, col: nij / n * math.log2(n * nij / (row * col))
    mi = t(n11, n11 + n10, n11 + n01) + t(n01, n01 + n00, n11 + n01) + t(n10, n11 + n10, n10 + n00) + t(n00, n01 + n00, n10 + n00)
    chi2 = n * (n11 * n00 - n10 * n01) ** 2 / ((n11 + n01) * (n11 + n10) * (n10 + n00) * (n01 + n00))
    assert n11 + n10 + n01 + n00 == n and n11 + n01 == 515 and round(mi, 4) == 0.2491 and round(chi2) == 5705
    assert [round(v, 4) for v in (t(n11, 454, 515), t(n01, 7033, 515), t(n10, 454, 6972), t(n00, 7033, 6972))] == [0.2145, -0.0290, -0.0146, 0.0783]
    n11, n10, n01, n00 = 509, 2519, 6, 4453
    mi_ct = t(n11, n11 + n10, n11 + n01) + t(n01, n01 + n00, n11 + n01) + t(n10, n11 + n10, n10 + n00) + t(n00, n01 + n00, n10 + n00)
    assert round(mi_ct, 4) == 0.0883 and round(509 / 515, 3) == 0.988 and round(2519 / 6972, 3) == 0.361 and round(426 / 515, 3) == 0.827


def spherical(X, K, rng, iters=100):
    """Spherical k-means: centroids are normalized sums; assignment by largest cosine; random seeds drawn
    exactly as reuters_kmeans.kmeans draws them. Asserts that the total cosine never decreases."""
    C = X[rng.choice(len(X), K, replace=False)].copy()
    a, last = None, -math.inf
    for it in range(iters):
        S = X @ C.T
        na = S.argmax(1)
        obj = float(S.max(1).sum())
        assert obj >= last - 1e-9, (it, last, obj)
        if a is not None and (na == a).all():
            break
        a, last = na, obj
        sums = np.array([X[a == k].sum(0) if np.any(a == k) else C[k] for k in range(K)])
        C = sums / np.linalg.norm(sums, axis=1, keepdims=True)
        obj2 = float((X * C[a]).sum())
        assert obj2 >= obj - 1e-9
        last = obj2
    means = np.array([X[a == k].mean(0) if np.any(a == k) else C[k] for k in range(K)])
    rss = float(((X - means[a]) ** 2).sum())
    return a, obj, rss, it + 1


def part_spherical():
    print("\n== 3. Spherical against standard k-means, 30 random starts ==")
    stored = json.load(open(os.path.join(HERE, "reuters_restarts.json")))["runs"]["random"]
    rows = []
    for i in range(30):
        seed = 5 * i
        a, obj, rss, it = spherical(X, 6, np.random.default_rng(seed))
        s = RR.score(a, gold)
        std = stored[seed]
        assert std["seed"] == seed
        rows.append(dict(seed=seed, cos=obj, rss=rss, iters=it, std_rss=std["rss"], **s))
        print(f"   seed {seed:3d}: total cosine {obj:.1f}, RSS of its clustering {rss:.1f} (standard run {std['rss']:.1f}), "
              f"purity {s['purity']:.3f} NMI {s['nmi']:.3f} ARI {s['ari']:.3f}, {it} iterations", flush=True)
    std30 = [stored[5 * i] for i in range(30)]
    print("   median (IQR)        standard k-means          spherical k-means")
    for key, d in (("rss", 0), ("purity", 3), ("nmi", 3), ("ri", 3), ("ari", 3), ("iters", 1)):
        print(f"   {key:7s} {fmt(q3([r[key] for r in std30]), d):>28s}   {fmt(q3([r[key] for r in rows]), d):>28s}")
    print(f"   total cosine of the spherical runs: {fmt(q3([r['cos'] for r in rows]), 1)}")
    lower = sum(r["rss"] < r["std_rss"] for r in rows)
    print(f"   spherical clustering has the lower RSS in {lower} of 30 paired starts; "
          f"higher NMI in {sum(r['nmi'] > s['nmi'] for r, s in zip(rows, std30))}, "
          f"higher ARI in {sum(r['ari'] > s['ari'] for r, s in zip(rows, std30))}")
    json.dump(rows, open(os.path.join(HERE, "reuters_spherical.json"), "w"), indent=0)
    check_spherical(rows, std30)
    return rows


def check_spherical(rows, std30):
    """The comparison as published in k-means-in-practice.md."""
    r3 = lambda key, src, d=3: [round(v, d) for v in q3([r[key] for r in src])]
    assert r3("purity", rows) == [0.807, 0.783, 0.825] and r3("nmi", rows) == [0.505, 0.471, 0.543]
    assert r3("ri", rows) == [0.737, 0.703, 0.752] and r3("ari", rows) == [0.381, 0.306, 0.414]
    assert r3("rss", rows, 0) == [6585, 6578, 6600] and r3("iters", rows, 1) == [22.5, 17.2, 29.2]
    assert r3("rss", std30, 0) == [6559, 6549, 6575] and r3("nmi", std30) == [0.459, 0.401, 0.509]
    assert sum(r["rss"] < r["std_rss"] for r in rows) == 0
    assert sum(r["nmi"] > s["nmi"] for r, s in zip(rows, std30)) == 27 and sum(r["ari"] > s["ari"] for r, s in zip(rows, std30)) == 25


def part_rho():
    print("\n== 4. RSS and NMI over the 300 stored runs ==")
    runs = json.load(open(os.path.join(HERE, "reuters_restarts.json")))["runs"]
    allr = runs["random"] + runs["kmeans++"]
    rank = lambda v: np.argsort(np.argsort(v)).astype(float)
    rho = float(np.corrcoef(rank([r["rss"] for r in allr]), rank([r["nmi"] for r in allr]))[0, 1])
    n = len(allr)
    z = math.atanh(rho); half = 1.96 / math.sqrt(n - 3)
    lo, hi = math.tanh(z - half), math.tanh(z + half)
    t = rho * math.sqrt((n - 2) / (1 - rho ** 2))
    print(f"   n = {n}, Spearman rho = {rho:.3f}, 95% interval by Fisher's z {lo:.2f} to {hi:.2f}, t = {t:.2f}")
    try:
        from scipy.stats import spearmanr
        res = spearmanr([r["rss"] for r in allr], [r["nmi"] for r in allr])
        print(f"   scipy: rho {res.statistic:.3f}, two-sided p = {res.pvalue:.1e}")
        assert abs(res.statistic - rho) < 0.005
    except ImportError:
        pass
    assert n == 300 and round(rho, 2) == 0.30 and (round(lo, 2), round(hi, 2)) == (0.20, 0.40)
    return rho, lo, hi


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:        # re-assert the published numbers from the stored JSON files (no clustering runs)
        part_rho()
        part_aic()
        check_labels(json.load(open(os.path.join(HERE, "reuters_labels.json"))))
        stored = json.load(open(os.path.join(HERE, "reuters_restarts.json")))["runs"]["random"]
        check_spherical(json.load(open(os.path.join(HERE, "reuters_spherical.json"))), [stored[5 * i] for i in range(30)])
        print("stored label and spherical results agree with the published numbers")
        sys.exit(0)
    part_rho()
    part_aic()
    part_labels()
    part_spherical()
