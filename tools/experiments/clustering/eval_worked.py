"""Step-by-step evaluation measures for clustering-evaluation.md.

The 17-document example of Manning, Raghavan and Schuetze (2008, section 16.3):
entropies and mutual information term by term, pair counts, the adjusted Rand index,
the same measures for the two degenerate clusterings (all singletons, one cluster),
and the distribution of every measure under random clusterings with the same cluster
sizes (30 seeded shuffles, median and IQR). Cross-checked against scikit-learn when it
is installed. Run: python eval_worked.py
"""
import collections, math, random

CLUSTERS = [["x"] * 5 + ["o"], ["x"] + ["o"] * 4 + ["d"], ["x"] * 2 + ["d"] * 3]


def flatten(clusters):
    a, g = [], []
    for k, c in enumerate(clusters):
        for lab in c:
            a.append(k); g.append(lab)
    return a, g


def C2(n):
    return n * (n - 1) // 2


def measures(a, g):
    n = len(g)
    ca, cg, joint = collections.Counter(a), collections.Counter(g), collections.Counter(zip(a, g))
    purity = sum(max(v for (k2, _), v in joint.items() if k2 == k) for k in ca) / n
    I = sum(v / n * math.log(n * v / (ca[k] * cg[j])) for (k, j), v in joint.items())
    H = lambda c: -sum(v / n * math.log(v / n) for v in c.values())
    Ha, Hg = H(ca), H(cg)
    nmi = I / ((Ha + Hg) / 2) if Ha + Hg > 0 else 1.0
    same_cluster, tp, same_class, total = sum(map(C2, ca.values())), sum(map(C2, joint.values())), sum(map(C2, cg.values())), C2(n)
    fp, fn = same_cluster - tp, same_class - tp
    tn = total - tp - fp - fn
    ri = (tp + tn) / total
    expected = same_cluster * same_class / total
    ari = (tp - expected) / ((same_cluster + same_class) / 2 - expected) if (same_cluster + same_class) / 2 != expected else 0.0
    P = tp / same_cluster if same_cluster else 0.0
    R = tp / same_class
    f1 = 2 * P * R / (P + R) if P + R else 0.0
    f5 = 26 * P * R / (25 * P + R) if P + R else 0.0
    return dict(purity=purity, I=I, Hclu=Ha, Hcls=Hg, NMI=nmi, TP=tp, FP=fp, FN=fn, TN=tn,
                RI=ri, ARI=ari, expTP=expected, P=P, R=R, F1=f1, F5=f5)


def show(name, m):
    print(f"{name}: " + ", ".join(f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}" for k, v in m.items()))


if __name__ == "__main__":
    a, g = flatten(CLUSTERS)
    n = len(g)
    ca, cg, joint = collections.Counter(a), collections.Counter(g), collections.Counter(zip(a, g))
    print("cluster sizes", dict(ca), "class sizes", dict(cg), "N", n)
    print("mutual information terms (natural log): n_kj/N * log(N n_kj / (n_k n_j))")
    for (k, j), v in sorted(joint.items()):
        t = v / n * math.log(n * v / (ca[k] * cg[j]))
        print(f"   cluster {k + 1}, class {j}: {v}/{n} * ln({n}*{v}/({ca[k]}*{cg[j]})) = {v / n:.4f} * {math.log(n * v / (ca[k] * cg[j])):.4f} = {t:.4f}")
    for name, c in (("clusters", ca), ("classes", cg)):
        print(f"   H({name}) terms:", [f"-{v}/{n} ln({v}/{n}) = {-v / n * math.log(v / n):.4f}" for v in c.values()])
    show("example", measures(a, g))
    print("   in bits: I", measures(a, g)["I"] / math.log(2), "H(clusters)", measures(a, g)["Hclu"] / math.log(2), "H(classes)", measures(a, g)["Hcls"] / math.log(2))
    show("singletons", measures(list(range(n)), g))
    show("one cluster", measures([0] * n, g))
    # random clusterings with the same cluster sizes: shuffle the class labels
    rows = []
    for seed in range(30):
        gg = g[:]; random.Random(seed).shuffle(gg)
        rows.append(measures(a, gg))
    print("random clusterings, same sizes, 30 seeds: median [Q1, Q3]")
    for key in ("purity", "NMI", "RI", "ARI", "F1"):
        vs = sorted(r[key] for r in rows)
        q = lambda p: vs[0] + 0 if False else float(__import__('numpy').percentile(vs, p))
        print(f"   {key:6s} {q(50):.3f} [{q(25):.3f}, {q(75):.3f}]  min {vs[0]:.3f} max {vs[-1]:.3f}")
    # doubled collection (Exercise 16.3 of the textbook): every point copied
    a2, g2 = flatten([c + c for c in CLUSTERS])
    show("every point doubled", measures(a2, g2))
    try:
        from sklearn import metrics
        print("sklearn ARI", metrics.adjusted_rand_score(g, a), "RI", metrics.rand_score(g, a),
              "NMI(arithmetic)", metrics.normalized_mutual_info_score(g, a, average_method="arithmetic"),
              "NMI(geometric)", metrics.normalized_mutual_info_score(g, a, average_method="geometric"))
    except ImportError:
        pass
