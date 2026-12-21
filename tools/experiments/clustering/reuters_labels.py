"""Reference pass (Nov 2026) additions to the Reuters experiments of the library page k-means-in-practice
(K-means in Practice); --check also asserts what clustering-evaluation, chance-adjusted-clustering-measures and
model-based-clustering take from the stored results.

1. RSS with a single cluster, for the AIC comparison of K = 1 with K = 2.
2. Cluster labeling (Manning, Raghavan and Schutze 2008, section 17.7) of the lowest-RSS k-means++
   clustering of reuters_kmeans.py: the highest centroid weights, the terms with the highest mutual
   information and chi-square between term presence and cluster membership, and the opening line
   of the story nearest each centroid.
3. Spherical k-means against standard k-means from the same 30 random starts (seeds 0, 5, ..., 145,
   the runs behind the 30-seed table), median and interquartile range.
4. A confidence interval for the rank correlation of RSS with NMI over the 300 stored runs.
5. (--check and full run) Every number the pages take from reuters_restarts.json, and the NMI, Rand index and
   purity of the published contingency table (Dec 2026).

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
    # the penalty 2M assumes variance 1 per coordinate; the vectors' variance around the single mean is far smaller
    var = rss1 / (N * M)
    print(f"   variance per coordinate around the single mean: {var:.3e}; a variance of 1 overstates the penalty {1 / var:.0f} times")
    assert abs(var - float(((X - mu) ** 2).mean())) < 1e-12 and round(var * 1e4, 1) == 3.2 and 3000 < 1 / var < 3300
    # 7,496 stories have exactly one of the six categories; 9 contain none of the 3,000 feature terms
    assert len(R.keep) == 7496 and int(R.keep.sum()) == N == 7487
    return rss1


def part_labels():
    print("\n== 2. Cluster labels ==")
    a, rss, _ = min((R.kmeans(X, 6, np.random.default_rng(s), "kmeans++") for s in range(10)), key=lambda r: r[1])
    table = np.array([np.bincount(gold[a == k], minlength=6) for k in range(6)])
    print(f"   lowest RSS of 10 k-means++ runs: {rss:.1f}")
    # the published contingency table (k-means-in-practice). The feature order is deterministic since
    # November 2026 (see reuters_kmeans.py), so the table must match exactly.
    published = [[413, 2069, 94, 0, 2, 3], [515, 0, 0, 0, 0, 0], [835, 0, 0, 0, 0, 0],
                 [866, 1, 0, 0, 0, 0], [512, 0, 0, 0, 0, 0], [777, 222, 279, 326, 305, 268]]
    order = []
    for row in published:
        k = min(range(6), key=lambda k: np.abs(table[k] - row).sum())
        assert table[k].tolist() == row, (row, table[k].tolist())
        order.append(k)
    assert round(sum(int(table[k].max()) for k in range(6)) / N, 3) == 0.744        # purity of this clustering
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
    """The label table as published in k-means-in-practice."""
    want = {1: ("share stock acquir it compani ha common inc", "v (-), net (-), shr (-), qtr (-), ct (-), rev (-), acquir, note (-)",
                "acquir it common compani stock sharehold acquisit share"),
            2: ("qtly div pai record prior april ct set", "div, qtly, record, pai, prior, april, v, ct", "div qtly record pai prior april v ct"),
            3: ("loss v profit shr rev net th ct", "loss, shr, v, net, th, rev, ct, qtr", "loss shr v net th rev ct qtr"),
            4: ("v shr net st ct qtr rev avg", "shr, v, net, qtr, st, ct, rev, it (-)", "shr v net qtr st ct rev avg"),
            5: ("rd nine mth v shr net qtr ct", "rd, nine, mth, qtr, shr, v, net, ct", "rd nine mth qtr shr v net ct"),
            6: ("rate billion bank pct he trade from market", "lt (-), he, ct (-), v (-), shr (-), rate, last, rev (-)",
                "he rate last market trade report see would")}
    chi = {1: "v (-), net (-), shr (-), ct (-), qtr (-), acquir, rev (-), common", 2: "qtly, div, pai, prior, record, payout, april, quarterli",
           3: "loss, th, shr, rev, net, v, profit, note", 4: "shr, st, qtr, v, net, ct, rev, it (-)",
           5: "rd, mth, nine, qtr, shr, net, v, ct", 6: "lt (-), he, ct (-), v (-), rate, last, market, trade"}
    for row in out:
        c, mi, pos = want[row["cluster"]]
        assert " ".join(row["centroid"]) == c and ", ".join(row["mi"]) == mi and " ".join(row["mi_pos"]) == pos, row["cluster"]
        assert ", ".join(row["chi"]) == chi[row["cluster"]], row["cluster"]
    assert [r["size"] for r in out] == [2581, 515, 835, 867, 512, 2177]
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
    """The comparison as published in k-means-in-practice."""
    r3 = lambda key, src, d=3: [round(v, d) for v in q3([r[key] for r in src])]
    assert r3("purity", rows) == [0.807, 0.783, 0.825] and r3("nmi", rows) == [0.505, 0.471, 0.543]
    assert r3("ri", rows) == [0.737, 0.703, 0.752] and r3("ari", rows) == [0.381, 0.306, 0.414]
    assert r3("rss", rows, 0) == [6585, 6578, 6600] and r3("iters", rows, 1) == [22.5, 17.2, 29.2]
    assert r3("rss", std30, 0) == [6559, 6549, 6575] and r3("nmi", std30) == [0.459, 0.401, 0.509] and r3("purity", std30) == [0.784, 0.740, 0.803]
    assert sum(r["rss"] < s_["rss"] for r, s_ in zip(rows, std30)) == 0 and all(r["seed"] == s_["seed"] for r, s_ in zip(rows, std30))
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


# ---------------------------------------------------------------------------------------------------------
# Every number that k-means-in-practice, clustering-evaluation, chance-adjusted-clustering-measures and
# model-based-clustering take from reuters_restarts.json, recomputed in page order and compared with the lines
# below (the published values).
import collections
def _q(vs):
    vs = np.asarray(vs, float)
    return [float(np.percentile(vs, p)) for p in (50, 25, 75)]
def _fmt(v, d): return f"{v[0]:.{d}f} ({v[1]:.{d}f} to {v[2]:.{d}f})"
def restart_tables(path):
    d = json.load(open(path)); out = []
    P = out.append
    P("== 30 seeds (runs 0, 5, ..., 145)")
    for init in ("random", "kmeans++"):
        first = [d["runs"][init][5 * i] for i in range(30)]
        for k, dd in (("rss", 0), ("purity", 3), ("nmi", 3), ("ri", 3), ("ari", 3), ("iters", 1)):
            P(f"{init:9s} {k:7s} {_fmt(_q([r[k] for r in first]), dd)}")
    P("== 150 runs")
    a = [r["rss"] for r in d["runs"]["random"]]; b = [r["rss"] for r in d["runs"]["kmeans++"]]
    P(f"median rss random {np.median(a):.1f} kmeans++ {np.median(b):.1f}; min {min(a):.1f} {min(b):.1f}")
    try:
        from scipy.stats import mannwhitneyu, spearmanr
        P(f"mann-whitney p {mannwhitneyu(a, b, alternative='two-sided').pvalue:.2f}")
        for k in ("nmi", "ari"):           # NMI and ARI: 150 runs against the 30 seeds (Dec 2026)
            a_ = [r[k] for r in d["runs"]["random"]]; b_ = [r[k] for r in d["runs"]["kmeans++"]]
            P(f"150 runs {k} median random {np.median(a_):.3f} kmeans++ {np.median(b_):.3f} "
              f"mann-whitney p {mannwhitneyu(a_, b_, alternative='two-sided').pvalue:.2f}")
            a30 = [d["runs"]["random"][5 * i][k] for i in range(30)]; b30 = [d["runs"]["kmeans++"][5 * i][k] for i in range(30)]
            P(f"30 seeds {k} mann-whitney p {mannwhitneyu(a30, b30, alternative='two-sided').pvalue:.2f}")
        allr = d["runs"]["random"] + d["runs"]["kmeans++"]
        res = spearmanr([r["rss"] for r in allr], [r["nmi"] for r in allr])
        import math
        z = math.atanh(res.statistic); h = 1.96 / math.sqrt(len(allr) - 3)
        P(f"spearman rho {res.statistic:.3f} p {res.pvalue:.1e} CI {math.tanh(z-h):.2f} {math.tanh(z+h):.2f}")
    except ImportError: P("scipy not installed")
    P("== restarts")
    for init in ("random", "kmeans++"):
        for r_ in ("1", "3", "5"):
            best = d["restarts"][init][r_]
            P(f"{init:9s} r={r_} rss {_fmt(_q([x['rss'] for x in best]), 0)} nmi {_fmt(_q([x['nmi'] for x in best]), 3)} ari {_fmt(_q([x['ari'] for x in best]), 3)}")
    one = {i: _q([x['rss'] for x in d['restarts'][i]['1']])[0] for i in ('random', 'kmeans++')}
    five = {i: _q([x['rss'] for x in d['restarts'][i]['5']])[0] for i in ('random', 'kmeans++')}
    P(f"best-of-5 lowers median rss by {one['random']-five['random']:.1f} (random) {one['kmeans++']-five['kmeans++']:.1f} (kmeans++)")
    P("== by K")
    for K, rows in d["byK"].items():
        rs = sorted(r["rss"] for r in rows); c = collections.Counter(round(r["rss"], 1) for r in rows)
        P(f"K={K:>2s} rss min {rs[0]:.1f} median {np.median(rs):.1f} max {rs[-1]:.1f} median-min {np.median(rs)-rs[0]:.1f} distinct(1dp) {len(c)} "
          f"distinct(rss,nmi) {len({(round(r['rss'],3), round(r['nmi'],4)) for r in rows})} {dict(c) if len(c) < 4 else ''}")
        P(f"      purity {np.median([r['purity'] for r in rows]):.3f} nmi {np.median([r['nmi'] for r in rows]):.3f} ri {np.median([r['ri'] for r in rows]):.3f} "
          f"ari {np.median([r['ari'] for r in rows]):.3f} | chance purity {np.median([r['chance_purity'] for r in rows]):.3f} "
          f"nmi {np.median([r['chance_nmi'] for r in rows]):.4f} ari {np.median([r['chance_ari'] for r in rows]):.4f}")
    P(f"singleton nmi {d['singletons']['nmi']:.4f}")
    return out

PUBLISHED_RESTART_TABLES = [
    '== 30 seeds (runs 0, 5, ..., 145)',
    'random    rss     6559 (6549 to 6575)',
    'random    purity  0.784 (0.740 to 0.803)',
    'random    nmi     0.459 (0.401 to 0.509)',
    'random    ri      0.703 (0.662 to 0.737)',
    'random    ari     0.305 (0.215 to 0.395)',
    'random    iters   28.5 (21.2 to 39.0)',
    'kmeans++  rss     6571 (6563 to 6583)',
    'kmeans++  purity  0.782 (0.741 to 0.828)',
    'kmeans++  nmi     0.486 (0.433 to 0.553)',
    'kmeans++  ri      0.730 (0.700 to 0.763)',
    'kmeans++  ari     0.374 (0.301 to 0.455)',
    'kmeans++  iters   26.5 (21.2 to 46.8)',
    '== 150 runs',
    'median rss random 6566.7 kmeans++ 6567.7; min 6526.9 6526.9',
    'mann-whitney p 0.72',
    '150 runs nmi median random 0.461 kmeans++ 0.464 mann-whitney p 0.49',
    '30 seeds nmi mann-whitney p 0.08',
    '150 runs ari median random 0.324 kmeans++ 0.336 mann-whitney p 0.40',
    '30 seeds ari mann-whitney p 0.04',
    'spearman rho 0.302 p 9.4e-08 CI 0.20 0.40',
    '== restarts',
    'random    r=1 rss 6559 (6549 to 6575) nmi 0.459 (0.401 to 0.509) ari 0.305 (0.215 to 0.395)',
    'random    r=3 rss 6548 (6533 to 6554) nmi 0.425 (0.397 to 0.490) ari 0.276 (0.205 to 0.337)',
    'random    r=5 rss 6544 (6533 to 6550) nmi 0.425 (0.397 to 0.479) ari 0.273 (0.205 to 0.328)',
    'kmeans++  r=1 rss 6571 (6563 to 6583) nmi 0.486 (0.433 to 0.553) ari 0.374 (0.301 to 0.455)',
    'kmeans++  r=3 rss 6549 (6541 to 6556) nmi 0.457 (0.404 to 0.503) ari 0.293 (0.243 to 0.365)',
    'kmeans++  r=5 rss 6542 (6533 to 6547) nmi 0.435 (0.397 to 0.474) ari 0.286 (0.207 to 0.341)',
    'best-of-5 lowers median rss by 15.5 (random) 28.6 (kmeans++)',
    '== by K',
    'K= 2 rss min 6848.3 median 6848.3 max 6848.3 median-min 0.0 distinct(1dp) 1 distinct(rss,nmi) 2 {6848.3: 30}',
    '      purity 0.601 nmi 0.268 ri 0.521 ari 0.081 | chance purity 0.523 nmi 0.0002 ari 0.0003',
    'K= 3 rss min 6683.6 median 6683.6 max 6825.1 median-min 0.0 distinct(1dp) 2 distinct(rss,nmi) 5 {6683.6: 29, 6825.1: 1}',
    '      purity 0.669 nmi 0.320 ri 0.563 ari 0.124 | chance purity 0.523 nmi 0.0006 ari 0.0007',
    'K= 4 rss min 6618.5 median 6638.9 max 6660.3 median-min 20.4 distinct(1dp) 14 distinct(rss,nmi) 29 ',
    '      purity 0.744 nmi 0.439 ri 0.706 ari 0.347 | chance purity 0.523 nmi 0.0008 ari -0.0000',
    'K= 6 rss min 6528.7 median 6569.2 max 6590.8 median-min 40.4 distinct(1dp) 28 distinct(rss,nmi) 30 ',
    '      purity 0.796 nmi 0.496 ri 0.736 ari 0.388 | chance purity 0.523 nmi 0.0011 ari 0.0001',
    'K= 8 rss min 6458.0 median 6488.9 max 6549.2 median-min 30.9 distinct(1dp) 30 distinct(rss,nmi) 30 ',
    '      purity 0.826 nmi 0.492 ri 0.716 ari 0.325 | chance purity 0.523 nmi 0.0014 ari -0.0003',
    'K=12 rss min 6353.8 median 6380.9 max 6451.0 median-min 27.1 distinct(1dp) 28 distinct(rss,nmi) 30 ',
    '      purity 0.863 nmi 0.493 ri 0.697 ari 0.249 | chance purity 0.523 nmi 0.0019 ari -0.0001',
    'K=20 rss min 6198.9 median 6229.5 max 6275.0 median-min 30.5 distinct(1dp) 29 distinct(rss,nmi) 30 ',
    '      purity 0.885 nmi 0.454 ri 0.670 ari 0.160 | chance purity 0.523 nmi 0.0032 ari -0.0003',
    'K=30 rss min 6065.9 median 6101.9 max 6145.9 median-min 35.9 distinct(1dp) 29 distinct(rss,nmi) 30 ',
    '      purity 0.907 nmi 0.441 ri 0.659 ari 0.116 | chance purity 0.523 nmi 0.0046 ari -0.0000',
    'K=50 rss min 5909.2 median 5941.4 max 5998.5 median-min 32.2 distinct(1dp) 29 distinct(rss,nmi) 30 ',
    '      purity 0.912 nmi 0.402 ri 0.647 ari 0.078 | chance purity 0.524 nmi 0.0072 ari -0.0000',
    'singleton nmi 0.2438',
]


def part_published():
    print("== 5. Page numbers from reuters_restarts.json ==")
    got = restart_tables(os.path.join(HERE, "reuters_restarts.json"))
    have_scipy = "scipy not installed" not in got
    want = PUBLISHED_RESTART_TABLES if have_scipy else [l for l in PUBLISHED_RESTART_TABLES
                                                         if not (l.startswith(("mann-whitney", "spearman")) or "mann-whitney" in l)]
    got = [l for l in got if l != "scipy not installed"]
    for g, w in zip(got, want):
        assert g == w, (g, w)
    assert len(got) == len(want)
    d = json.load(open(os.path.join(HERE, "reuters_restarts.json")))
    # the K sweep ran nine values of K, 30 runs each
    assert list(d["byK"]) == ["2", "3", "4", "6", "8", "12", "20", "30", "50"] and all(len(v) == 30 for v in d["byK"].values())
    r1 = lambda K: collections.Counter(round(r["rss"], 1) for r in d["byK"][K])
    assert r1("2") == {6848.3: 30} and r1("3") == {6683.6: 29, 6825.1: 1}
    gaps = [float(np.median([r["rss"] for r in d["byK"][K]]) - min(r["rss"] for r in d["byK"][K])) for K in ("4", "6", "8", "12", "20", "30", "50")]
    assert 20 <= min(gaps) and max(gaps) <= 40.5, gaps
    med = {K: float(np.median([r["ari"] for r in d["byK"][K]])) for K in d["byK"]}
    assert max(med, key=med.get) == "6"                       # the adjusted Rand index peaks at six clusters
    # chance-adjusted-clustering-measures and k-means-in-practice (Dec 2026): the other medians by K
    medk = lambda key: {K: float(np.median([r[key] for r in d["byK"][K]])) for K in d["byK"]}
    m_ri, m_nmi, m_pur, m_ari = medk("ri"), medk("nmi"), medk("purity"), medk("ari")
    assert max(m_ri, key=m_ri.get) == "6" and max(m_nmi, key=m_nmi.get) == "6"   # RI and NMI also highest at six
    ks = list(d["byK"])
    assert all(m_pur[k0] < m_pur[k1] for k0, k1 in zip(ks, ks[1:]))                  # purity rises at every step
    assert (round(m_pur["2"], 2), round(m_pur["50"], 2)) == (0.60, 0.91) and round(m_ari["6"], 3) == 0.388
    assert round(m_ari["50"], 2) == 0.08 and m_ari["50"] < 0.1                     # less than a tenth of the way
    assert round(m_nmi["6"], 3) == 0.496 and round(m_nmi["12"], 3) == 0.493 and round(m_ri["6"], 3) == 0.736
    assert all(m_ari[k0] > m_ari[k1] for k0, k1 in zip(ks[ks.index("6"):], ks[ks.index("6") + 1:]))   # falls after six
    ch_nmi, ch_pur, ch_ari = medk("chance_nmi"), medk("chance_purity"), medk("chance_ari")
    assert max(ch_nmi.values()) < 0.01 and (round(ch_nmi["2"], 4), round(ch_nmi["50"], 3)) == (0.0002, 0.007)
    assert all(round(v, 2) == 0.52 for v in ch_pur.values()) and all(abs(v) < 0.001 for v in ch_ari.values())
    assert all(ch_nmi[k0] <= ch_nmi[k1] for k0, k1 in zip(ks, ks[1:]))                # random NMI rises slightly with K
    assert round(d["singletons"]["nmi"], 2) == 0.24 and round(math.log(7487), 2) == 8.92
    assert round(7487 / 50) == 150 and 7487 / 50 >= 100                              # N/K at fifty clusters
    # restarts: the best of five narrows the RSS spread and lowers median NMI and ARI under both seedings
    for init in ("random", "kmeans++"):
        q1, q5 = ({k: _q([x[k] for x in d["restarts"][init][r_]]) for k in ("rss", "nmi", "ari")} for r_ in ("1", "5"))
        assert q5["rss"][2] - q5["rss"][1] < q1["rss"][2] - q1["rss"][1] and q5["rss"][0] < q1["rss"][0]
        assert q5["nmi"][0] < q1["nmi"][0] and q5["ari"][0] < q1["ari"][0], init
    # the 30-seed table: k-means++ has the slightly higher median RSS
    q30 = {i: _q([d["runs"][i][5 * j]["rss"] for j in range(30)])[0] for i in ("random", "kmeans++")}
    assert q30["kmeans++"] > q30["random"]
    check_table()
    print(f"   {len(got)} lines agree with the published values")


def check_table():
    """The published contingency table: its purity, NMI and Rand index, and the category sizes (Dec 2026)."""
    table = np.array([[413, 2069, 94, 0, 2, 3], [515, 0, 0, 0, 0, 0], [835, 0, 0, 0, 0, 0],
                      [866, 1, 0, 0, 0, 0], [512, 0, 0, 0, 0, 0], [777, 222, 279, 326, 305, 268]])
    n = int(table.sum()); nk, nj = table.sum(1), table.sum(0)
    nz = table > 0
    I = float((table[nz] / n * np.log(n * table[nz] / np.outer(nk, nj)[nz])).sum())
    H = lambda c: float(-(c / n * np.log(c / n)).sum())
    nmi_t = I / ((H(nk) + H(nj)) / 2)
    C2 = lambda v: v * (v - 1) // 2
    tp, same_clu, same_cls, total = int(C2(table).sum()), int(C2(nk).sum()), int(C2(nj).sum()), C2(n)
    ri_t = (total - same_clu - same_cls + 2 * tp) / total
    pur = int(table.max(1).sum())
    print(f"   published table: N {n}, purity {pur}/{n} = {pur / n:.4f}, NMI {nmi_t:.4f}, RI {ri_t:.4f}")
    assert n == N == 7487 and pur == 5574 and round(pur / n, 3) == 0.744 and round(100 * pur / n, 1) == 74.4
    assert round(nmi_t, 3) == 0.382 and round(nmi_t, 2) == 0.38 and round(ri_t, 3) == 0.652
    assert int(nk[5] - table[5, 0]) == 1400 and nk.tolist() == [2581, 515, 835, 867, 512, 2177]
    assert nj.tolist() == [3918, 2292, 373, 326, 307, 271] and np.bincount(gold).tolist() == nj.tolist()
    assert round(3918 / 7487, 2) == 0.52 and round(100 * 2292 / 7487) == 31 and 2069 + 1 + 222 == 2292


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:        # re-assert the published numbers from the stored JSON files (no clustering runs)
        part_rho()
        part_aic()
        check_labels(json.load(open(os.path.join(HERE, "reuters_labels.json"))))
        stored = json.load(open(os.path.join(HERE, "reuters_restarts.json")))["runs"]["random"]
        check_spherical(json.load(open(os.path.join(HERE, "reuters_spherical.json"))), [stored[5 * i] for i in range(30)])
        part_published()
        print("stored label and spherical results agree with the published numbers")
        sys.exit(0)
    part_rho()
    part_aic()
    part_labels()
    part_spherical()
    part_published()
