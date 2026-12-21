"""Step-by-step evaluation measures for the library pages clustering-evaluation (Evaluating Clusterings)
and chance-adjusted-clustering-measures (Clustering Measures Corrected for Chance).

The 17-document example of Manning, Raghavan and Schuetze (2008, section 16.3):
entropies and mutual information term by term, pair counts, the adjusted Rand index,
the same measures for the two degenerate clusterings (all singletons, one cluster),
and the distribution of every measure under random clusterings with the same cluster
sizes (30 seeded shuffles, median and IQR). Cross-checked against scikit-learn when it
is installed. Run: python eval_worked.py

The "Reference pass (Nov 2026)" block at the end asserts every number the reference pass
added to the article: conditional entropies and the bounds on NMI, homogeneity,
completeness and the V-measure, the expected true positives and expected Rand index
under fixed cluster and class sizes, adjusted mutual information (exact expected mutual
information under the hypergeometric model), the silhouette on the six points of the
k-means article, and the four worked problems. The "Part 8 rewrite (Dec 2026)" block asserts what the
rewritten pages added: the mutual-information terms, the F measures of the degenerate clusterings, the random
clusterings' medians and quartiles, the copies problem for any m (worked for m = 3), the pair-count form of the
ARI and the AMI with the maximum as denominator.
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
    try:
        from sklearn import metrics
        print("sklearn ARI", metrics.adjusted_rand_score(g, a), "RI", metrics.rand_score(g, a),
              "NMI(arithmetic)", metrics.normalized_mutual_info_score(g, a, average_method="arithmetic"),
              "NMI(geometric)", metrics.normalized_mutual_info_score(g, a, average_method="geometric"))
    except ImportError:
        pass

    print('\n== Reference pass (Nov 2026)')
    # Every number the reference pass added to clustering-evaluation. Pure Python;
    # scikit-learn, when installed, is used only as a cross-check at the end.
    close = lambda x, y, tol=1e-9: abs(x - y) <= tol
    r3 = lambda x: round(x, 3)
    r4 = lambda x: round(x, 4)
    N = n
    m = measures(a, g)

    def cond_entropy(a_, g_):
        """H(classes | clusters) = -sum n_kj/N log(n_kj/n_k)."""
        n_ = len(g_)
        ca_, joint_ = collections.Counter(a_), collections.Counter(zip(a_, g_))
        return -sum(v / n_ * math.log(v / ca_[k]) for (k, j), v in joint_.items())

    def hyp(x, total, n_class, n_cluster):
        """P(a cluster of n_cluster documents holds x of the n_class documents of a class)."""
        return math.comb(n_class, x) * math.comb(total - n_class, n_cluster - x) / math.comb(total, n_cluster)

    def expected_mi(a_, g_):
        """Expected mutual information with both sets of sizes fixed (Vinh, Epps and Bailey, 2010)."""
        n_ = len(g_)
        ca_, cg_ = collections.Counter(a_), collections.Counter(g_)
        e = 0.0
        for nk in ca_.values():
            for nj in cg_.values():
                for x in range(max(1, nk + nj - n_), min(nk, nj) + 1):
                    e += x / n_ * math.log(n_ * x / (nk * nj)) * hyp(x, n_, nj, nk)
        return e

    def ami(a_, g_):
        mm = measures(a_, g_)
        e = expected_mi(a_, g_)
        return (mm["I"] - e) / ((mm["Hclu"] + mm["Hcls"]) / 2 - e)

    def hcv(a_, g_, beta=1.0):
        """Homogeneity, completeness and V-measure (Rosenberg and Hirschberg, 2007)."""
        mm = measures(a_, g_)
        h = mm["I"] / mm["Hcls"] if mm["Hcls"] > 1e-12 else 1.0
        c = mm["I"] / mm["Hclu"] if mm["Hclu"] > 1e-12 else 1.0
        v = (1 + beta) * h * c / (beta * h + c) if h + c > 0 else 0.0
        return h, c, v

    # --- mutual information as a difference of entropies; the bounds on NMI
    HCgO, HOgC = cond_entropy(a, g), cond_entropy(g, a)
    print(f"H(C|Omega) {HCgO:.4f}  H(Omega|C) {HOgC:.4f}")
    assert close(m["I"], m["Hcls"] - HCgO) and close(m["I"], m["Hclu"] - HOgC)
    assert m["I"] <= min(m["Hclu"], m["Hcls"]) <= (m["Hclu"] + m["Hcls"]) / 2
    assert r4(HCgO) == 0.6632 and r4(HOgC) == 0.7031
    assert r4(m["I"]) == 0.3919 and r4(m["Hclu"]) == 1.0951 and r4(m["Hcls"]) == 1.0551
    # singletons: I = H(C), H(Omega) = log N, NMI = 2 H(C) / (H(C) + log N)
    ms = measures(list(range(N)), g)
    assert close(ms["I"], m["Hcls"]) and close(ms["Hclu"], math.log(N))
    assert close(ms["NMI"], 2 * m["Hcls"] / (m["Hcls"] + math.log(N)))
    print(f"singletons: log N {math.log(N):.4f}, NMI = 2*{m['Hcls']:.4f}/({m['Hcls']:.4f}+{math.log(N):.4f}) = {ms['NMI']:.4f}")
    assert r4(math.log(N)) == 2.8332 and r3(ms["NMI"]) == 0.543
    assert r4(2 * m["Hcls"]) == 2.1102 and r4(m["Hcls"] + math.log(N)) == 3.8883

    # --- homogeneity, completeness, V-measure
    h, c, v = hcv(a, g)
    print(f"homogeneity {h:.4f} completeness {c:.4f} V_1 {v:.4f}  NMI {m['NMI']:.4f}")
    assert close(h, 1 - HCgO / m["Hcls"]) and close(c, 1 - HOgC / m["Hclu"])
    assert close(v, m["NMI"]) and close(v, 2 * h * c / (h + c))
    assert r3(h) == 0.371 and r3(c) == 0.358 and r3(v) == 0.365
    hs, cs, vs_ = hcv(list(range(N)), g)
    ho, co, vo = hcv([0] * N, g)
    print(f"singletons h {hs:.4f} c {cs:.4f} V {vs_:.4f}; one cluster h {ho:.4f} c {co:.4f} V {vo:.4f}")
    assert close(hs, 1) and r3(cs) == 0.372 and r3(vs_) == 0.543 and close(cs, m["Hcls"] / math.log(N))
    assert close(ho, 0) and close(co, 1) and close(vo, 0)
    # V_beta for random tables equals the weighted form (1+beta) I / (beta H(Omega) + H(C))
    for seed in range(30):
        gg = g[:]; random.Random(seed).shuffle(gg)
        mm = measures(a, gg)
        for beta in (0.5, 1.0, 2.0):
            assert close(hcv(a, gg, beta)[2], (1 + beta) * mm["I"] / (beta * mm["Hclu"] + mm["Hcls"]))
        assert close(hcv(a, gg)[2], mm["NMI"])

    # --- adjusted Rand index: the expectation under fixed cluster and class sizes
    A_, B_, T_ = m["TP"] + m["FP"], m["TP"] + m["FN"], C2(N)
    exact = sum(C2(x) * hyp(x, N, nj, nk) for nk in ca.values() for nj in cg.values() for x in range(0, min(nk, nj) + 1))
    print(f"E[TP] exact from the hypergeometric cells {exact:.4f}; formula {A_}*{B_}/{T_} = {A_ * B_ / T_:.4f}")
    assert (A_, B_, T_) == (40, 44, 136) and close(exact, A_ * B_ / T_) and round(exact, 2) == 12.94
    # brute force on a small table: all arrangements of class labels, cluster sizes 3 and 2, class sizes 3 and 2
    import itertools
    small_a, small_g = [0, 0, 0, 1, 1], ["x", "x", "x", "o", "o"]
    perms = list(itertools.permutations(small_g))
    mean_tp = sum(measures(small_a, list(p))["TP"] for p in perms) / len(perms)
    assert close(mean_tp, (C2(3) + C2(2)) * (C2(3) + C2(2)) / C2(5))
    assert close(sum(measures(small_a, list(p))["ARI"] for p in perms) / len(perms), 0)
    # ARI is the Rand index corrected for chance: (RI - E[RI]) / (1 - E[RI])
    e_ri = 1 - (A_ + B_ - 2 * exact) / T_
    print(f"E[RI] {e_ri:.4f}; (RI - E[RI])/(1 - E[RI]) = {(m['RI'] - e_ri) / (1 - e_ri):.4f}; ARI {m['ARI']:.4f}")
    assert close(m["RI"], 1 - (A_ + B_ - 2 * m["TP"]) / T_)
    assert close((m["RI"] - e_ri) / (1 - e_ri), m["ARI"]) and r3(e_ri) == 0.573 and r3(m["ARI"]) == 0.243
    assert round(m["TP"] - exact, 2) == 7.06 and round((A_ + B_) / 2 - exact, 2) == 29.06
    assert round(A_ + B_ - 2 * exact, 2) == 58.12 and r3(m["RI"] - e_ri) == 0.104 and r3(1 - e_ri) == 0.427

    # --- adjusted mutual information
    emi = expected_mi(a, g)
    ami_ex = ami(a, g)
    print(f"E[I] {emi:.4f}  AMI = ({m['I']:.4f} - {emi:.4f}) / ({(m['Hclu'] + m['Hcls']) / 2:.4f} - {emi:.4f}) = {ami_ex:.4f}")
    print(f"   numerator {m['I'] - emi:.4f} denominator {(m['Hclu'] + m['Hcls']) / 2 - emi:.4f}")
    assert close(expected_mi(list(range(N)), g), m["Hcls"]) and close(expected_mi([0] * N, g), 0)
    assert close(ami(list(range(N)), g), 0) and close(ami([0] * N, g), 0)
    # brute force on the small table: the mean of I over all arrangements is the expected MI
    assert close(sum(measures(small_a, list(p))["I"] for p in perms) / len(perms), expected_mi(small_a, small_g))
    amis, mis = [], []
    for seed in range(30):
        gg = g[:]; random.Random(seed).shuffle(gg)
        amis.append(ami(a, gg)); mis.append(measures(a, gg)["I"])
        assert close(expected_mi(a, gg), emi)
    np_ = __import__("numpy")
    print(f"random, 30 seeds: AMI median {np_.percentile(amis, 50):.3f} [{np_.percentile(amis, 25):.3f}, {np_.percentile(amis, 75):.3f}]; "
          f"mean I {sum(mis) / 30:.4f}; E[I]/mean entropy {emi / ((m['Hclu'] + m['Hcls']) / 2):.4f}")

    # --- silhouette on the six points of the k-means article
    PTS = dict(A=(1, 1), B=(1.5, 2), C=(3, 4), D=(5, 7), E=(3.5, 5), F=(4.5, 5))
    dist = lambda p, q: math.dist(PTS[p], PTS[q])

    def silhouette(clusters):
        out = {}
        for ci, cl in enumerate(clusters):
            for p in cl:
                if len(cl) == 1:
                    out[p] = (0.0, None, 0.0); continue
                a_p = sum(dist(p, q) for q in cl if q != p) / (len(cl) - 1)
                b_p = min(sum(dist(p, q) for q in other) / len(other) for cj, other in enumerate(clusters) if cj != ci)
                out[p] = (a_p, b_p, (b_p - a_p) / max(a_p, b_p))
        return out

    sil = {}
    for name, cl in (("optimum", ["AB", "CDEF"]), ("local minimum", ["ABC", "DEF"])):
        s = silhouette(cl)
        sil[name] = s
        print(f"silhouette, {name} {cl}:")
        for p in "ABCDEF":
            print(f"   {p}: a {s[p][0]:.3f} b {s[p][1]:.3f} s {s[p][2]:.3f}")
        print(f"   mean {sum(v_[2] for v_ in s.values()) / 6:.4f}")
    mean_s = {k_: sum(v_[2] for v_ in s.values()) / 6 for k_, s in sil.items()}
    print("   distances:", {p + q: round(dist(p, q), 3) for p, q in itertools.combinations("ABCDEF", 2)})

    # --- Worked problems
    print("\n-- Worked problems")
    # Problem 1 (the exercise of section 16.3): every document doubled
    a2, g2 = a + a, g + g
    m2 = measures(a2, g2)
    show("doubled", m2)
    assert close(m2["purity"], m["purity"]) and close(m2["I"], m["I"]) and close(m2["NMI"], m["NMI"])
    assert (m2["TP"], m2["FP"], m2["FN"], m2["TN"]) == (97, 80, 96, 288) and C2(34) == 561
    # the pair counts as the page derives them, from the sizes in the doubled data
    assert sorted(collections.Counter(a2).values()) == [10, 12, 12] and sorted(collections.Counter(g2).values()) == [8, 10, 16]
    assert sum(map(C2, collections.Counter(a2).values())) == 177 == m2["TP"] + m2["FP"]
    assert sum(map(C2, collections.Counter(g2).values())) == 193 == m2["TP"] + m2["FN"]
    assert sorted(collections.Counter(zip(a2, g2)).values()) == [2, 2, 2, 4, 6, 8, 10]
    assert sum(map(C2, collections.Counter(zip(a2, g2)).values())) == 97
    print(f"   doubled: P {m2['P']:.4f} R {m2['R']:.4f} RI {m2['RI']:.4f} F5 {m2['F5']:.4f} F1 {m2['F1']:.4f} ARI {m2['ARI']:.4f} "
          f"AMI {ami(a2, g2):.4f} E[TP] {m2['expTP']:.2f}")
    assert m2["RI"] > m["RI"] and m2["F5"] > m["F5"]
    # Problem 2: subdividing a clustering that reproduces the classes leaves I at H(C)
    cls_id = {"x": 0, "o": 1, "d": 2}
    exact_a = [cls_id[x] for x in g]
    sub_a, seen = [], 0
    for x in g:
        if x == "x":
            sub_a.append(0 if seen < 5 else 3); seen += 1
        else:
            sub_a.append(cls_id[x])
    me, msub = measures(exact_a, g), measures(sub_a, g)
    show("exact", me); show("x split 5+3", msub)
    assert close(me["I"], m["Hcls"]) and close(msub["I"], m["Hcls"]) and close(me["NMI"], 1)
    assert sorted(collections.Counter(sub_a).values()) == [3, 4, 5, 5]
    assert close(cond_entropy(sub_a, g), 0) and close(cond_entropy(exact_a, g), 0)
    print(f"   split: H(Omega) {msub['Hclu']:.4f} NMI {msub['NMI']:.4f} purity {msub['purity']:.3f} RI {msub['RI']:.4f} ARI {msub['ARI']:.4f}")
    # Problem 3: which measures are unchanged when clusters and classes swap roles
    one = [0] * N
    sw_ex, sw_one, m_one = measures(g, a), measures(g, one), measures(one, g)
    print(f"   swapped example: purity {sw_ex['purity']:.4f} RI {sw_ex['RI']:.4f} F1 {sw_ex['F1']:.4f} F5 {sw_ex['F5']:.4f} P {sw_ex['P']:.4f} R {sw_ex['R']:.4f}")
    print(f"   one cluster purity {m_one['purity']:.4f}; swapped {sw_one['purity']:.4f}")
    assert close(sw_ex["I"], m["I"]) and close(sw_ex["NMI"], m["NMI"]) and close(sw_ex["RI"], m["RI"]) and close(sw_ex["ARI"], m["ARI"])
    assert close(sw_ex["F1"], m["F1"]) and (sw_ex["TP"], sw_ex["FP"], sw_ex["FN"], sw_ex["TN"]) == (20, 24, 20, 72)
    assert close(sw_ex["P"], m["R"]) and close(sw_ex["R"], m["P"])
    assert r3(sw_ex["F5"]) == 0.498 and r3(m["F5"]) == 0.456
    assert close(m_one["purity"], 8 / 17) and close(sw_one["purity"], 1)
    assert close(sw_ex["purity"], m["purity"])       # equal here only because the column maxima are also 5, 4, 3
    # Problem 4: the ARI of the two degenerate clusterings is exactly 0
    mo = measures(one, g)
    assert (mo["TP"], mo["FP"], mo["FN"], mo["TN"]) == (44, 92, 0, 0) and close(mo["expTP"], 44) and mo["ARI"] == 0
    assert (ms["TP"], ms["FP"], ms["FN"], ms["TN"]) == (0, 0, 44, 92) and ms["expTP"] == 0 and ms["ARI"] == 0
    ari_den = lambda mm: ((mm["TP"] + mm["FP"]) + (mm["TP"] + mm["FN"])) / 2 - mm["expTP"]
    assert close(ari_den(mo), 46) and close(ari_den(ms), 22)

    # --- the numbers as the article prints them
    # silhouette table (a, b, s for the two clusterings), means, and the distances quoted in the text
    page_sil = {
        "optimum": dict(A=(1.118, 5.212, 0.785), B=(1.118, 4.113, 0.728), C=(2.175, 3.053, 0.287),
                        D=(2.722, 6.657, 0.591), E=(1.539, 4.161, 0.630), F=(1.621, 4.779, 0.661)),
        "local minimum": dict(A=(2.362, 5.748, 0.589), B=(1.809, 4.650, 0.611), C=(3.053, 2.175, -0.287),
                              D=(2.281, 5.640, 0.596), E=(1.750, 3.147, 0.444), F=(1.531, 3.787, 0.596)),
    }
    for name, tab in page_sil.items():
        for p, vals in tab.items():
            assert tuple(r3(x) for x in sil[name][p]) == vals, (name, p, sil[name][p])
    assert r3(mean_s["optimum"]) == 0.614 and r3(mean_s["local minimum"]) == 0.425
    assert [r3(dist("A", q)) for q in "BCDEF"] == [1.118, 3.606, 7.211, 4.717, 5.315]
    assert [r3(dist("C", q)) for q in "DEFAB"] == [3.606, 1.118, 1.803, 3.606, 2.5]

    def rss(clusters):
        t = 0.0
        for cl in clusters:
            cx = sum(PTS[p][0] for p in cl) / len(cl); cy = sum(PTS[p][1] for p in cl) / len(cl)
            t += sum((PTS[p][0] - cx) ** 2 + (PTS[p][1] - cy) ** 2 for p in cl)
        return t

    mean_sil = lambda cl: sum(v_[2] for v_ in silhouette(cl).values()) / 6
    assert close(rss(["AB", "CDEF"]), 7.875) and round(rss(["ABC", "DEF"]), 2) == 10.67
    # a pair of clusterings that RSS and the mean silhouette rank in opposite orders
    assert close(rss(["ABE", "CDF"]), 19.0) and close(rss(["A", "BCDEF"]), 20.7)
    assert r3(mean_sil(["ABE", "CDF"])) == 0.180 and r3(mean_sil(["A", "BCDEF"])) == 0.215
    # splitting one point off a cluster never raises RSS (all 2-way splits of the six points against one cluster)
    assert all(rss([p, "".join(q for q in "ABCDEF" if q != p)]) <= rss(["ABCDEF"]) for p in "ABCDEF")
    # entropy identities and V-measure as printed
    assert r4(m["Hcls"] - HCgO) == 0.3919 and round(1.0951 - 0.7031, 4) == 0.3920
    assert r4(h) == 0.3715 and r4(c) == 0.3579 and r4(cs) == 0.3724 and r3(2 * cs / (1 + cs)) == 0.543
    assert close(m["I"] / math.sqrt(m["Hclu"] * m["Hcls"]), math.sqrt(h * c))
    # ARI as printed
    assert r4(e_ri) == 0.5727 and r4(m["RI"]) == 0.6765 and round(2 * exact, 2) == 25.88 and round(e_ri, 2) == 0.57
    # AMI as printed
    assert r4(emi) == 0.1517 and r3(ami_ex) == 0.260 and r3(emi / ((m["Hclu"] + m["Hcls"]) / 2)) == 0.141
    assert emi / ((m["Hclu"] + m["Hcls"]) / 2) / m["NMI"] > 1 / 3
    assert r3(float(np_.percentile(amis, 50))) == -0.032
    assert r3(float(np_.percentile(amis, 25))) == -0.106 and r3(float(np_.percentile(amis, 75))) == 0.101
    # Problem 1 as printed
    assert r3(m2["purity"]) == 0.706 and r3(m2["NMI"]) == 0.365 and r3(m2["RI"]) == 0.686 and r3(m2["F5"]) == 0.504
    assert r4(m2["P"]) == 0.5480 and r4(m2["R"]) == 0.5026 and r3(m2["ARI"]) == 0.291 and r3(ami(a2, g2)) == 0.323
    assert (4 * 20 + 17, 4 * 20, 4 * 24, 4 * 72) == (m2["TP"], m2["FP"], m2["FN"], m2["TN"])
    # Problem 2 as printed
    assert r4(msub["Hclu"]) == 1.3664 and r3(msub["NMI"]) == 0.871 and r3(msub["RI"]) == 0.890 and r3(msub["ARI"]) == 0.723
    assert (msub["TP"], msub["FN"], msub["TN"], msub["FP"]) == (29, 15, 92, 0) and close(msub["purity"], 1)
    # Reuters singleton formula: ln 7487 (one-line arithmetic shown on the page)
    assert round(math.log(7487), 2) == 8.92

    # --- Review of the reference pass (Nov 2026)
    ent = lambda sizes: -sum(s / sum(sizes) * math.log(s / sum(sizes)) for s in sizes)
    # the entropy need not grow with the number of clusters; splitting a cluster never lowers it; log N is the maximum
    assert r3(ent([15, 1, 1])) == 0.444 and r3(ent([9, 8])) == 0.691 and ent([15, 1, 1]) < ent([9, 8])
    rnd_ = random.Random(7)
    for _ in range(2000):
        sizes = [rnd_.randint(1, 9) for _ in range(rnd_.randint(1, 6))]
        i_ = rnd_.randrange(len(sizes))
        if sizes[i_] >= 2:
            a_part = rnd_.randint(1, sizes[i_] - 1)
            split = sizes[:i_] + [a_part, sizes[i_] - a_part] + sizes[i_ + 1:]
            gain = sizes[i_] / sum(sizes) * ent([a_part, sizes[i_] - a_part])
            assert close(ent(split) - ent(sizes), gain, 1e-12) and ent(split) >= ent(sizes)
        assert ent(sizes) <= math.log(sum(sizes)) + 1e-12
    assert close(ent([1] * 17), math.log(17))
    # the doubled collection: why the AMI and the ARI rise
    T1, T2 = C2(17), C2(34)
    eri = lambda mm, T: 1 - ((mm["TP"] + mm["FP"]) + (mm["TP"] + mm["FN"]) - 2 * mm["expTP"]) / T
    e1, e2 = eri(m, T1), eri(m2, T2)
    emi2 = expected_mi(a2, g2)
    print(f"   doubled: E[RI] {e1:.4f} -> {e2:.4f}; RI {m['RI']:.4f} -> {m2['RI']:.4f}; E[I] {emi:.4f} -> {emi2:.4f}; "
          f"ARI with the new RI only {(m2['RI'] - e1) / (1 - e1):.3f}, with the new E[RI] only {(m['RI'] - e2) / (1 - e2):.3f}")
    assert r3(e1) == 0.573 and r3(e2) == 0.558 and r3(m["RI"]) == 0.676 and r3(m2["RI"]) == 0.686
    assert r3(emi) == 0.152 and r3(emi2) == 0.066
    assert round((m2["RI"] - e1) / (1 - e1), 2) == 0.27 and round((m["RI"] - e2) / (1 - e2), 2) == 0.27
    assert close((m2["RI"] - e2) / (1 - e2), m2["ARI"])
    # the ARI's denominator (A + B)/2 - AB/T is positive unless A = B = 0 or A = B = T
    for _ in range(3000):
        n_ = rnd_.randint(2, 12)
        aa = [rnd_.randrange(rnd_.randint(1, n_)) for _ in range(n_)]
        gg = [rnd_.randrange(rnd_.randint(1, n_)) for _ in range(n_)]
        A_ = sum(map(C2, collections.Counter(aa).values())); B_ = sum(map(C2, collections.Counter(gg).values())); T_ = C2(n_)
        den = (A_ + B_) / 2 - A_ * B_ / T_
        degenerate = (A_ == B_ == 0) or (A_ == B_ == T_)
        assert (abs(den) < 1e-12) == degenerate and den > -1e-12, (aa, gg)
    # the F measure of the singletons: no same-cluster pair, so precision is 0/0; the script's convention is 0
    assert ms["TP"] + ms["FP"] == 0 and ms["R"] == 0 and ms["F1"] == 0 and ms["F5"] == 0

    # --- Part 8 rewrite (Dec 2026): every further number the two pages print, rounded as printed
    print("\n== Part 8 rewrite (Dec 2026)")
    # the seven mutual-information terms (clustering-evaluation, table): ln(N n_kj/(n_k n_j)) and the term
    terms = {(k + 1, j): (v, n * v, ca[k] * cg[j], math.log(n * v / (ca[k] * cg[j])), v / n * math.log(n * v / (ca[k] * cg[j])))
             for (k, j), v in joint.items()}
    page_terms = {(1, "x"): (85, 48, 0.5715, 0.1681), (1, "o"): (17, 30, -0.5680, -0.0334), (2, "x"): (17, 48, -1.0380, -0.0611),
                  (2, "o"): (68, 30, 0.8183, 0.1925), (2, "d"): (17, 24, -0.3448, -0.0203), (3, "x"): (34, 40, -0.1625, -0.0191),
                  (3, "d"): (51, 20, 0.9361, 0.1652)}
    assert set(terms) == set(page_terms)
    for cell, (num, den, lg, tm) in page_terms.items():
        _, num_, den_, lg_, tm_ = terms[cell]
        assert (num_, den_, r4(lg_), r4(tm_)) == (num, den, lg, tm), (cell, terms[cell])
    assert close(sum(t[4] for t in terms.values()), m["I"])
    # NMI = I / mean entropy; the geometric-mean normalization agrees to three decimals
    print(f"mean entropy {(m['Hclu'] + m['Hcls']) / 2:.4f}; NMI arithmetic {m['NMI']:.4f}, geometric {m['I'] / math.sqrt(m['Hclu'] * m['Hcls']):.4f}")
    assert r4((m["Hclu"] + m["Hcls"]) / 2) == 1.0751 and r3(m["NMI"]) == 0.365
    assert r3(m["I"] / math.sqrt(m["Hclu"] * m["Hcls"])) == r3(m["NMI"])
    assert r3(m["purity"]) == 0.706 and close(m["purity"], 12 / 17)
    # the singletons' completeness and V as printed: 0.7448 / 1.3724
    assert r4(2 * cs) == 0.7448 and r4(1 + cs) == 1.3724
    # pair counts step by step (both pages)
    assert [C2(6), C2(6), C2(5)] == [15, 15, 10] and [C2(5), C2(4), C2(3), C2(2)] == [10, 6, 3, 1]
    assert [C2(8), C2(5), C2(4)] == [28, 10, 6] and C2(17) - (m["TP"] + m["FN"]) == 92   # 92 pairs of different classes
    A0, B0 = m["TP"] + m["FP"], m["TP"] + m["FN"]
    assert (A0, B0, A0 + B0, (A0 + B0) / 2) == (40, 44, 84, 42) and len(perms) == 120
    # F measures: the example, the singletons and the single cluster
    print(f"example P {m['P']:.4f} R {m['R']:.4f} F1 {m['F1']:.4f} F5 {m['F5']:.4f}; one cluster P {mo['P']:.4f} "
          f"F1 {mo['F1']:.4f} F5 {mo['F5']:.4f}; RI singletons {ms['RI']:.4f} one cluster {mo['RI']:.4f}")
    assert close(m["P"], 0.5) and r3(m["R"]) == 0.455 and r4(m["R"]) == 0.4545 and r4(m["P"]) == 0.5000
    assert r3(m["F1"]) == 0.476 and close(m["F1"], 40 / 84) and close(m["F5"], 520 / 1140)
    assert close(mo["P"], 44 / 136) and close(mo["R"], 1) and close(mo["F1"], 88 / 180) and close(mo["F5"], 1144 / 1236)
    assert r3(mo["F1"]) == 0.489 and r3(mo["F5"]) == 0.926 and round(mo["F5"] / m["F5"]) == 2 and mo["F1"] > m["F1"]
    assert r3(ms["RI"]) == 0.676 and close(ms["RI"], m["RI"]) and r3(mo["RI"]) == 0.324 and close(mo["RI"], 44 / 136)
    assert close(ms["purity"], 1) and r3(ms["NMI"]) == 0.543 and r3(mo["purity"]) == 0.471 and mo["NMI"] == 0
    # random clusterings with the same sizes, 30 seeds: medians and interquartile ranges (chance-adjusted page)
    pct = lambda key, p: float(np_.percentile([r[key] for r in rows], p))
    page_random = {"purity": (0.529, 0.471, 0.632), "NMI": (0.114, 0.050, 0.228), "RI": (0.574, 0.544, 0.618),
                   "ARI": (0.002, -0.067, 0.105)}
    for key, vals in page_random.items():
        assert (r3(pct(key, 50)), r3(pct(key, 25)), r3(pct(key, 75))) == vals, (key, pct(key, 50), pct(key, 25), pct(key, 75))
    assert round(r3(pct("RI", 50)) - r3(e_ri), 3) == 0.001                     # the median 0.574 sits at the expected 0.573
    assert pct("NMI", 50) < emi / ((m["Hclu"] + m["Hcls"]) / 2)         # median 0.114 below the exact expectation 0.141
    assert sum(1 for x in amis if x < 0) >= 15                            # at least half of the 30 AMIs below 0
    # the ARI from the four pair counts (Vinh, Epps and Bailey's form)
    TP, FP, FN, TN = m["TP"], m["FP"], m["FN"], m["TN"]
    num, den = 2 * (TP * TN - FP * FN), (TN + FP) * (TP + FP) + (TN + FN) * (TP + FN)
    print(f"pair-count ARI {num}/{den} = {num / den:.6f}")
    assert (num, den) == (1920, 7904) and (TN + FP, TN + FN) == (92, 96) and close(num / den, m["ARI"]) and r3(num / den) == 0.243
    # no cell of the table can take the count independence predicts (6 x 8 / 17 and the eight others)
    assert all((nk * nj) % n != 0 for nk in ca.values() for nj in cg.values())
    # the large-sample approximation of the bias, (r - 1)(c - 1)/(2N) = 4/34
    assert (len(ca) - 1) * (len(cg) - 1) == 4 and r3(4 / (2 * N)) == 0.118
    # the AMI with the maximum of the two entropies as denominator
    ami_max = (m["I"] - emi) / (max(m["Hclu"], m["Hcls"]) - emi)
    print(f"AMI (max) {m['I'] - emi:.4f}/({max(m['Hclu'], m['Hcls']):.4f} - {emi:.4f}) = {ami_max:.6f}")
    assert r4(m["I"] - emi) == 0.2403 and r4(max(m["Hclu"], m["Hcls"])) == 1.0951 and r3(ami_max) == 0.255
    # Problem 1 with m copies of every document (clustering-evaluation): the general formula for m = 1..5
    for mult in range(1, 6):
        am, gm = a * mult, g * mult
        mm = measures(am, gm)
        assert (mm["TP"], mm["FP"], mm["FN"], mm["TN"]) == (mult * mult * 20 + 17 * C2(mult), mult * mult * 20, mult * mult * 24, mult * mult * 72)
        assert mm["TP"] + mm["FP"] + mm["FN"] + mm["TN"] == C2(17 * mult)
        assert close(mm["purity"], m["purity"]) and close(mm["NMI"], m["NMI"]) and close(mm["I"], m["I"])
        hm, cm_, vm = hcv(am, gm)
        assert close(hm, h) and close(cm_, c) and close(vm, v)
    m3 = measures(a * 3, g * 3)
    show("tripled", m3)
    assert (m3["TP"], m3["FP"], m3["FN"], m3["TN"]) == (231, 180, 216, 648) and C2(51) == 1275 and len(g * 3) == 51
    assert r3(m3["purity"]) == 0.706 and close(m3["purity"], 36 / 51) and r3(m3["NMI"]) == 0.365 and r4(m3["I"]) == 0.3919
    assert r3(m3["RI"]) == 0.689 and r4(m3["P"]) == 0.5620 and r4(m3["R"]) == 0.5168 and r3(m3["F5"]) == 0.518
    assert sorted(collections.Counter(zip(a * 3, g * 3)).values()) == [3, 3, 3, 6, 9, 12, 15]
    assert sorted(collections.Counter(a * 3).values()) == [15, 18, 18] and sorted(collections.Counter(g * 3).values()) == [12, 15, 24]
    # the direct counts for m = 3
    assert C2(18) * 2 + C2(15) == 153 + 153 + 105 == 411 == m3["TP"] + m3["FP"]
    assert [C2(15), C2(12), C2(9), C2(6)] == [105, 66, 36, 15] and sum([105, 66, 36, 15]) == 222 and 3 * C2(3) == 9
    assert 222 + 9 == 231 == 9 * 20 + 51 and 411 - 231 == 180
    assert [C2(24), C2(15), C2(12)] == [276, 105, 66] and C2(24) + C2(15) + C2(12) == 447 == m3["TP"] + m3["FN"]
    assert 447 - 231 == 216 and 1275 - 231 - 180 - 216 == 648 and 231 + 648 == 879 and close(m3["RI"], 879 / 1275)
    assert 26 * 231 == 6006 and 26 * 231 + 25 * 216 + 180 == 11586 and close(m3["F5"], 6006 / 11586)
    # the table's rows for m = 1 and m = 2 (pairs, counts, RI, P, R, F5 as printed)
    row = lambda mm: (mm["TP"] + mm["FP"] + mm["FN"] + mm["TN"], mm["TP"], mm["FP"], mm["FN"], mm["TN"], r3(mm["RI"]), r4(mm["P"]), r4(mm["R"]), r3(mm["F5"]))
    assert row(m) == (136, 20, 20, 24, 72, 0.676, 0.5, 0.4545, 0.456)
    assert row(m2) == (561, 97, 80, 96, 288, 0.686, 0.548, 0.5026, 0.504)
    assert row(m3) == (1275, 231, 180, 216, 648, 0.689, 0.562, 0.5168, 0.518)
    assert m["RI"] < m2["RI"] < m3["RI"] and m["F5"] < m2["F5"] < m3["F5"]
    # the limit as m grows: TP/m^2 -> TP + N/2 = 28.5, pairs/m^2 -> 136 + 8.5, RI -> 100.5/144.5 = 201/289
    from fractions import Fraction as Fr
    lim = (Fr(20) + Fr(17, 2) + 72) / (Fr(136) + Fr(17, 2))
    assert 20 + 17 / 2 == 28.5 and 136 + 8.5 == 144.5 and lim == Fr(201, 289) and r3(float(lim)) == 0.696
    big = 10 ** 6
    assert abs((big * big * 20 + 17 * C2(big) + big * big * 72) / C2(17 * big) - float(lim)) < 1e-6
    assert all(measures(a * k_, g * k_)["RI"] < float(lim) for k_ in (1, 2, 3, 5))
    print("part 8 asserts passed")

    try:
        from sklearn import metrics
        import numpy as np
        assert close(metrics.adjusted_mutual_info_score(g, a), ami_ex, 1e-9)
        assert close(metrics.adjusted_mutual_info_score(g2, a2), ami(a2, g2), 1e-9)
        hh, cc, vv = metrics.homogeneity_completeness_v_measure(g, a)
        assert close(hh, h) and close(cc, c) and close(vv, v)
        X = np.array([PTS[p] for p in "ABCDEF"], dtype=float)
        for name, labels in (("optimum", [0, 0, 1, 1, 1, 1]), ("local minimum", [0, 0, 0, 1, 1, 1])):
            assert close(metrics.silhouette_score(X, labels), mean_s[name])
            ss = metrics.silhouette_samples(X, labels)
            assert all(close(ss[i], sil[name][p][2]) for i, p in enumerate("ABCDEF"))
        assert close(metrics.adjusted_rand_score(g2, a2), m2["ARI"])
        assert close(metrics.adjusted_mutual_info_score(g, a, average_method="max"), ami_max, 1e-9)
        print("scikit-learn agrees: AMI (arithmetic and max), homogeneity, completeness, V-measure, silhouette, ARI of the doubled table")
    except ImportError:
        print("scikit-learn not installed: cross-checks skipped")
    print("reference-pass asserts passed")
