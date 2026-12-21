"""Worked examples for the library pages hierarchical-clustering (Hierarchical Clustering) and
hac-linkage-properties (Linkage Properties of Agglomerative Clustering).

1. Six points on a line, a=0, b=1, c=2.5, d=4.5, e=5.7, f=9.5, clustered by single, complete,
   average (mean of cross-pair distances) and centroid linkage. Prints the distance matrix, and for
   each merge the candidate cluster distances, so every step can be checked by hand. The merge
   heights are checked against scipy.cluster.hierarchy.linkage.
2. The centroid-linkage inversion with three points (0, 0), (4, 0), (2, 3.6), and a numerical
   check of the update formula for squared centroid distances used in the derivation.
The "Part 8 rewrite (Dec 2026)" block at the end asserts the numbers the rewritten pages added or had only
printed: the fourth-merge table, the largest-gap cuts, chaining, the update rule on the six points (25/3, 4.4),
the inversion formula (12.96) and c's priority queue.
Run: python hac_toy.py
"""
import itertools
import numpy as np
from scipy.cluster.hierarchy import linkage

NAMES = "abcdef"
POS = [0.0, 1.0, 2.5, 4.5, 5.7, 9.5]


def dist(p, q):
    return abs(p - q)


def cluster_distance(A, B, method):
    pa, pb = [POS[i] for i in A], [POS[i] for i in B]
    cross = [dist(x, y) for x in pa for y in pb]
    if method == "single":
        return min(cross)
    if method == "complete":
        return max(cross)
    if method == "average":
        return sum(cross) / len(cross)
    if method == "centroid":
        return abs(sum(pa) / len(pa) - sum(pb) / len(pb))
    raise ValueError(method)


def label(C):
    return "".join(NAMES[i] for i in sorted(C))


def hac(method, verbose=True):
    clusters = [frozenset([i]) for i in range(len(POS))]
    merges = []
    while len(clusters) > 1:
        cand = sorted(((cluster_distance(A, B, method), label(A), label(B), A, B)
                       for A, B in itertools.combinations(clusters, 2)), key=lambda t: (t[0], t[1], t[2]))
        h, la, lb, A, B = cand[0]
        if verbose:
            print(f"   step {len(merges) + 1}: " + ", ".join(f"{x}-{y} {d:.3f}" for d, x, y, _, _ in cand))
            print(f"      merge {la} + {lb} at {h:.4f}")
        clusters = [c for c in clusters if c not in (A, B)] + [A | B]
        merges.append((label(A | B), h, sorted(label(c) for c in clusters)))
    return merges


if __name__ == "__main__":
    print("points", dict(zip(NAMES, POS)))
    print("distance matrix")
    for i, n in enumerate(NAMES):
        print("  ", n, [round(dist(POS[i], POS[j]), 2) for j in range(len(POS))])
    for m in ("single", "complete", "average", "centroid"):
        print(f"\n== {m} ==")
        merges = hac(m)
        ref = linkage(np.array(POS)[:, None], m)[:, 2]
        assert np.allclose(sorted(h for _, h, _ in merges), sorted(ref)), (m, ref)
        for k in (3, 2):
            print(f"   cut at K={k}:", merges[len(POS) - k - 1][2])
        print("   heights match scipy:", [round(x, 4) for x in ref])

    print("\n== Centroid inversion ==")
    P = np.array([[0, 0], [4, 0], [2, 3.6]])
    d = lambda u, v: float(np.linalg.norm(u - v))
    print("   d12 %.4f d13 %.4f d23 %.4f" % (d(P[0], P[1]), d(P[0], P[2]), d(P[1], P[2])))
    m = P[:2].mean(0)
    print("   first merge d1+d2 at %.4f; centroid %s; distance to d3 %.4f" % (d(P[0], P[1]), m, d(m, P[2])))
    print("   scipy centroid heights:", linkage(P, "centroid")[:, 2].round(4))
    # squared-distance update: |mu_k - m|^2 = (ni D_ki + nj D_kj)/n - ni nj D_ij / n^2
    rng = np.random.default_rng(0)
    for _ in range(3):
        Xi, Xj, Xk = rng.normal(size=(3, 2)), rng.normal(size=(5, 2)), rng.normal(size=(2, 2))
        mi, mj, mk = Xi.mean(0), Xj.mean(0), Xk.mean(0)
        ni, nj = len(Xi), len(Xj); n = ni + nj
        lhs = ((mk - np.vstack([Xi, Xj]).mean(0)) ** 2).sum()
        rhs = (ni * ((mk - mi) ** 2).sum() + nj * ((mk - mj) ** 2).sum()) / n - ni * nj * ((mi - mj) ** 2).sum() / n ** 2
        print("   update formula check: %.10f %.10f" % (lhs, rhs))
    print("   formula on the inversion example: (16.96 + 16.96)/2 - 16/4 =", (16.96 + 16.96) / 2 - 16 / 4)

    print('\n== Reference pass (Nov 2026)')
    import math
    from scipy.sparse.csgraph import minimum_spanning_tree
    close = lambda x, y: abs(x - y) < 1e-9
    IDX = {n: i for i, n in enumerate(NAMES)}
    cl = lambda s: frozenset(IDX[ch] for ch in s)
    cd = lambda s, t, m: cluster_distance(cl(s), cl(t), m)

    # -- examples that replaced the checks
    assert close(cd("abc", "de", "complete"), 5.7) and close(cd("de", "f", "complete"), 5.0)
    assert close(cd("abc", "f", "complete"), 9.5)
    for m in ("single", "complete", "average"):
        assert hac(m, verbose=False)[2][2] == ["abc", "de", "f"], m          # cut at three clusters
    assert hac("complete", verbose=False)[3][2] == ["abc", "def"]
    assert hac("single", verbose=False)[3][2] == ["abcde", "f"] == hac("average", verbose=False)[3][2]
    d13 = math.hypot(2, 3.6)
    assert close(d13 ** 2, 16.96) and round(d13, 2) == 4.12
    for m in ("single", "complete", "average"):                            # no inversion on the three points
        h = linkage(P, m)[:, 2]
        assert close(h[0], 4.0) and close(h[1], d13) and h[1] > h[0], m
    hc = linkage(P, "centroid")[:, 2]
    assert close(hc[0], 4.0) and close(hc[1], 3.6)
    print("   examples (former checks): ok")

    # -- centroid dot product = average of cross-pair dot products (any vectors)
    for _ in range(5):
        A, B = rng.normal(size=(4, 7)), rng.normal(size=(6, 7))
        assert close(float(A.mean(0) @ B.mean(0)), float((A @ B.T).mean()))
    print("   centroid dot product equals the cross-pair average of dot products: ok")

    # -- on a line, centroid distance = average cross distance when one cluster is left of the other
    for s, t in (("ab", "c"), ("abc", "de"), ("abcde", "f"), ("de", "f"), ("abc", "f")):
        assert close(cd(s, t, "centroid"), cd(s, t, "average")), (s, t)
    # an interleaved pair, {0, 5} against {2.5}: centroid distance 0, average cross distance 2.5 (both computed)
    left_, right_ = [0.0, 5.0], [2.5]
    cen_d = abs(np.mean(left_) - np.mean(right_)); avg_d = np.mean([abs(x_ - y_) for x_ in left_ for y_ in right_])
    assert close(cen_d, 0.0) and close(avg_d, 2.5)
    assert close(cd("abc", "de", "average"), 23.6 / 6) and round(23.6 / 6, 2) == 3.93
    assert close(cd("abcde", "f", "average"), 33.8 / 5) and close(33.8 / 5, 6.76)
    print("   centroid = average linkage on a line for separated clusters: ok")

    # -- monotonicity of single, complete and cross-pair average linkage
    for m in ("single", "complete", "average"):
        hs = [h for _, h, _ in hac(m, verbose=False)]
        assert all(x <= y + 1e-12 for x, y in zip(hs, hs[1:])), (m, hs)
        for seed in range(30):
            Y = np.random.default_rng(seed).normal(size=(25, 3))
            h = linkage(Y, m)[:, 2]
            assert np.all(np.diff(h) >= -1e-12), (m, seed)
    assert [round(h, 2) for _, h, _ in hac("single", verbose=False)] == [1, 1.2, 1.5, 2, 3.8]
    assert [round(h, 2) for _, h, _ in hac("complete", verbose=False)] == [1, 1.2, 2.5, 5, 9.5]
    assert [round(h, 2) for _, h, _ in hac("average", verbose=False)] == [1, 1.2, 2, 3.93, 6.76]
    print("   merge heights never decrease (six points; 30 random sets of 25 points per linkage): ok")
    # The same with the page's own update rules instead of SciPy: run HAC on a distance table kept by the rules,
    # check every updated distance against the definition computed from the points, and check the heights.
    def rule(m, dki, dkj, ni, nj):
        return min(dki, dkj) if m == "single" else max(dki, dkj) if m == "complete" else (ni * dki + nj * dkj) / (ni + nj)
    def brute(m, A, B, Y):
        ds = [float(np.linalg.norm(Y[x_] - Y[y_])) for x_ in A for y_ in B]
        return min(ds) if m == "single" else max(ds) if m == "complete" else sum(ds) / len(ds)
    for m in ("single", "complete", "average"):
        for seed in range(30):
            Y = np.random.default_rng(100 + seed).normal(size=(12, 3))
            clu = {i_: [i_] for i_ in range(12)}
            D = {(i_, j_): float(np.linalg.norm(Y[i_] - Y[j_])) for i_ in range(12) for j_ in range(i_ + 1, 12)}
            key = lambda x_, y_: (min(x_, y_), max(x_, y_))
            heights = []
            while len(clu) > 1:
                (i_, j_), h_ = min(D.items(), key=lambda kv: kv[1])
                heights.append(h_)
                for k_ in clu:
                    if k_ not in (i_, j_):
                        D[key(i_, k_)] = rule(m, D[key(i_, k_)], D[key(j_, k_)], len(clu[i_]), len(clu[j_]))
                        del D[key(j_, k_)]
                del D[(i_, j_)]
                clu[i_] = clu[i_] + clu.pop(j_)
                for k_ in clu:
                    if k_ != i_:
                        assert abs(D[key(i_, k_)] - brute(m, clu[i_], clu[k_], Y)) < 1e-9, (m, seed)
            assert all(x_ <= y_ + 1e-12 for x_, y_ in zip(heights, heights[1:])), (m, seed)
    print("   the three update rules reproduce the definitions and give non-decreasing heights (30 random sets each): ok")

    # -- group-average similarity from the vector sum (unit vectors, self-similarities excluded)
    U = np.array([[1, 0], [0.6, 0.8], [0, 1]])
    assert np.allclose((U ** 2).sum(1), 1)
    dots = [float(U[i] @ U[j]) for i, j in itertools.combinations(range(3), 2)]
    s = U.sum(0)
    assert np.allclose(sorted(dots), [0, 0.6, 0.8]) and close(sum(dots), 1.4)
    assert np.allclose(s, [1.6, 1.8]) and close(float(s @ s), 5.8)
    assert close((float(s @ s) - 3) / (3 * 2), 1.4 / 3) and round(1.4 / 3, 3) == 0.467
    assert close(float(s @ s) / 9, float(np.mean(U @ U.T))) and round(5.8 / 9, 3) == 0.644   # with self-similarities
    for seed in range(5):
        r = np.random.default_rng(seed)
        A, B = r.random((4, 6)), r.random((3, 6))
        A /= np.linalg.norm(A, axis=1)[:, None]; B /= np.linalg.norm(B, axis=1)[:, None]
        Z = np.vstack([A, B]); n = len(Z); G = Z @ Z.T
        direct = (G.sum() - np.trace(G)) / (n * (n - 1))
        vs = A.sum(0) + B.sum(0)
        assert close(direct, (float(vs @ vs) - n) / (n * (n - 1)))
    print("   group-average vector-sum formula: (5.8 - 3)/6 = %.4f = 1.4/3: ok" % ((5.8 - 3) / 6))

    # -- single linkage and the minimum spanning tree
    Dm = np.array([[dist(p, q) for q in POS] for p in POS])
    T = minimum_spanning_tree(Dm).toarray()
    mst = sorted((float(T[i, j]), NAMES[i] + NAMES[j]) for i in range(6) for j in range(6) if T[i, j] > 0)
    print("   minimum spanning tree edges:", mst)
    assert [e for _, e in mst] == ["ab", "de", "bc", "cd", "ef"]
    assert np.allclose([w for w, _ in mst], [1, 1.2, 1.5, 2, 3.8]) and close(sum(w for w, _ in mst), 9.5)
    assert np.allclose([w for w, _ in mst], [h for _, h, _ in hac("single", verbose=False)])
    for seed in range(30):                                                  # general position, 30 random sets
        Y = np.random.default_rng(seed).normal(size=(20, 3))
        DY = np.linalg.norm(Y[:, None] - Y[None], axis=2)
        w = np.sort(minimum_spanning_tree(DY).toarray().ravel()); w = w[w > 0]
        assert np.allclose(w, linkage(Y, "single")[:, 2]), seed
    print("   single-link merge heights = minimum-spanning-tree edge weights (six points, 30 random sets): ok")

    # -- best-merge persistence: single linkage keeps it, complete linkage does not (points a, b, c, d)
    assert close(dist(POS[2], POS[1]), 1.5) and close(dist(POS[2], POS[3]), 2.0)      # c's nearest is b
    assert min("abdef", key=lambda ch: cd("c", ch, "single")) == "b"
    assert close(cd("c", "ab", "single"), 1.5) and cd("c", "ab", "single") < cd("c", "d", "single")
    assert close(cd("c", "ab", "complete"), 2.5) and cd("c", "ab", "complete") > cd("c", "d", "complete") == 2.0
    for seed in range(30):                                                  # single linkage on random matrices
        r = np.random.default_rng(seed); n = 9
        Dr = r.random((n, n)); Dr = (Dr + Dr.T) / 2; np.fill_diagonal(Dr, np.inf)
        alive = list(range(n))
        while len(alive) > 2:
            sub = Dr[np.ix_(alive, alive)]
            i, j = (alive[t] for t in np.unravel_index(np.argmin(sub), sub.shape))
            best = {k: min((x for x in alive if x != k), key=lambda x: Dr[k, x]) for k in alive}
            new = np.minimum(Dr[i], Dr[j]); Dr[i, :] = new; Dr[:, i] = new; Dr[i, i] = np.inf
            alive.remove(j)
            for k in alive:
                if k != i and best[k] in (i, j):
                    assert min((x for x in alive if x != k), key=lambda x: Dr[k, x]) == i
    print("   best-merge persistence: single yes (30 random matrices); complete no (c: {a,b} at 2.5, d at 2): ok")

    # -- divisive clustering: bisecting with the exact lowest-RSS split of the cluster with the largest RSS
    def rss(C):
        m = sum(POS[i] for i in C) / len(C)
        return sum((POS[i] - m) ** 2 for i in C)

    def splits(C):
        C = sorted(C); out = []
        for r in range(1, len(C)):
            for A in itertools.combinations(C, r):
                if C[0] in A:
                    B = [x for x in C if x not in A]
                    out.append((rss(A) + rss(B), label(A), label(B)))
        return sorted(out)

    assert len(splits(range(6))) == 31
    top = splits(range(6))
    print("   two-way splits of all six points, best first:", [(round(v, 2), x, y) for v, x, y in top[:4]])
    assert round(rss(range(6)), 2) == 60.53
    assert [(round(v, 2), x, y) for v, x, y in top[:3]] == [(16.79, "abc", "def"), (18.72, "abcd", "ef"), (22.45, "abcde", "f")]
    clusters = [tuple(range(6))]; trace = []
    while any(len(C) > 1 for C in clusters):
        C = max(clusters, key=rss)
        v, x, y = splits(C)[0]
        clusters = [c for c in clusters if c != C] + [tuple(sorted(cl(x))), tuple(sorted(cl(y)))]
        trace.append((label(C), round(rss(C), 2), x, y, round(sum(rss(c) for c in clusters), 2)))
        print("   split", trace[-1])
    assert trace == [("abcdef", 60.53, "abc", "def", 16.79), ("def", 13.63, "de", "f", 3.89),
                     ("abc", 3.17, "ab", "c", 1.22), ("de", 0.72, "d", "e", 0.5), ("ab", 0.5, "a", "b", 0.0)]
    assert [(round(v, 2), x, y) for v, x, y in splits(cl("def"))] == [(0.72, "de", "f"), (7.22, "d", "ef"), (12.5, "df", "e")]
    assert [(round(v, 3), x, y) for v, x, y in splits(cl("abc"))] == [(0.5, "ab", "c"), (1.125, "a", "bc"), (3.125, "ac", "b")]
    # the divisive tree has the same clusters as the complete-link tree
    assert {x for t in trace for x in t[2:4]} | {"abcdef"} == {m[0] for m in hac("complete", verbose=False)} | set(NAMES)

    def lloyd2(c0, c1):                       # 2-means on the line; ties go to the first centroid
        C = [c0, c1]; hist = []
        while True:
            a = [0 if abs(p - C[0]) <= abs(p - C[1]) else 1 for p in POS]
            new = [float(np.mean([p for p, k in zip(POS, a) if k == t])) for t in (0, 1)]
            hist.append(("".join(n for n, k in zip(NAMES, a) if k == 0), [round(x, 4) for x in new]))
            if np.allclose(new, C):
                return hist
            C = new

    ha, hb = lloyd2(0.0, 9.5), lloyd2(0.0, 1.0)
    print("   2-means from seeds a, f:", ha); print("   2-means from seeds a, b:", hb)
    assert ha[-1] == ("abcd", [2.0, 7.6]) and len(ha) == 2
    assert [h[0] for h in hb] == ["a", "ab", "abc", "abc"] and hb[0][1] == [0.0, 4.64] and hb[1][1] == [0.5, 5.55]
    assert hb[-1][1] == [1.1667, 6.5667]
    print("   divisive trace and the two 2-means runs: ok")

    print("\n-- Worked problems")
    # Problem 1 (Exercise 17.11): group-average clustering (all pairs, no self-similarities) is monotonic
    def gaac(Z):
        clusters = [[i] for i in range(len(Z))]; G = Z @ Z.T; sims = []
        def ga(A, B):
            M = A + B; n = len(M); sub = G[np.ix_(M, M)]
            return (sub.sum() - np.trace(sub)) / (n * (n - 1))
        while len(clusters) > 1:
            # the invariant (*) of the proof: every cluster's internal sum of dot products is at least
            # t times its number of pairs, for every similarity t between two clusters present
            offers = [ga(A, B) for A, B in itertools.combinations(clusters, 2)]
            for C_ in clusters:
                if len(C_) > 1:
                    sub = G[np.ix_(C_, C_)]; sigma = (sub.sum() - np.trace(sub)) / 2; pairs = len(C_) * (len(C_) - 1) // 2
                    assert sigma >= max(offers) * pairs - 1e-9
            v, x, y = max(((ga(A, B), x, y) for (x, A), (y, B) in itertools.combinations(enumerate(clusters), 2)),
                          key=lambda t: t[0])
            sims.append(v)
            clusters = [c for t, c in enumerate(clusters) if t not in (x, y)] + [clusters[x] + clusters[y]]
        return sims

    for seed in range(30):
        Z = np.random.default_rng(seed).random((12, 5))
        if seed % 2:                                   # half the sets have negative coordinates, so negative dot products
            Z = Z - 0.5
        Z /= np.linalg.norm(Z, axis=1)[:, None]
        sims = gaac(Z)
        assert all(x >= y - 1e-12 for x, y in zip(sims, sims[1:])), seed
    # the identity the proof rests on, for the sums of dot products (not only for the pair counts):
    # Sigma(i+j+k) = Sigma(i+j) + Sigma(i+k) + Sigma(j+k) - Sigma(i) - Sigma(j) - Sigma(k), on random vector sets
    rng_id = np.random.default_rng(11)
    for _ in range(200):
        sizes_ = rng_id.integers(1, 6, size=3)
        Zs = [rng_id.normal(size=(int(s_), 4)) for s_ in sizes_]
        def Sig(*parts):
            Mx = np.vstack(parts); Gx = Mx @ Mx.T
            return (Gx.sum() - np.trace(Gx)) / 2
        i_, j_, k_ = Zs
        assert abs(Sig(i_, j_, k_) - (Sig(i_, j_) + Sig(i_, k_) + Sig(j_, k_) - Sig(i_) - Sig(j_) - Sig(k_))) < 1e-9
    print("   Problem 1: group-average merge similarities never increase and the invariant holds at every stage "
          "(30 random sets of 12 unit vectors, half with negative coordinates): ok")

    # Problem 2 (Exercise 17.6): four unit vectors at 0, 28, 58 and 89 degrees
    ang = [0, 28, 58, 89]
    V = np.array([[math.cos(math.radians(t)), math.sin(math.radians(t))] for t in ang]); Sm = V @ V.T
    r4 = lambda x: round(float(x), 4)
    assert [r4(Sm[0, 1]), r4(Sm[1, 2]), r4(Sm[2, 3]), r4(Sm[0, 2]), r4(Sm[1, 3]), r4(Sm[0, 3])] == \
        [0.8829, 0.8660, 0.8572, 0.5299, 0.4848, 0.0175]
    off = Sm - np.eye(4) * 2
    assert np.unravel_index(np.argmax(off), off.shape) in ((0, 1), (1, 0))   # v1, v2 merge first
    assert int(np.argmax(off[2])) == 1                                       # v3's best partner is v2
    ga3 = (Sm[0, 1] + Sm[0, 2] + Sm[1, 2]) / 3
    ce3 = (Sm[2, 0] + Sm[2, 1]) / 2
    assert round(Sm[0, 1] + Sm[0, 2] + Sm[1, 2], 4) == 2.2789 and r4(ga3) == 0.7596 and r4(ce3) == 0.6980
    assert round(Sm[2, 0] + Sm[2, 1], 4) == 1.3959
    assert close(ce3, float(V[2] @ V[:2].mean(0)))
    assert ga3 < Sm[2, 3] and ce3 < Sm[2, 3] and max(Sm[2, 0], Sm[2, 1]) > Sm[2, 3]
    print("   Problem 2: after v1+v2, v3 to the merged cluster: single %.4f, group-average %.4f, centroid %.4f; v3 to v4 %.4f"
          % (max(Sm[2, 0], Sm[2, 1]), ga3, ce3, Sm[2, 3]))

    # Problem 3 (Exercise 17.10): single linkage on a line needs only the N - 1 gaps between neighbors
    gaps = [round(q - p, 10) for p, q in zip(POS, POS[1:])]
    assert gaps == [1, 1.5, 2, 1.2, 3.8] and sorted(gaps) == [1, 1.2, 1.5, 2, 3.8]
    assert np.allclose(sorted(gaps), [h for _, h, _ in hac("single", verbose=False)])
    for seed in range(30):
        x = np.sort(np.random.default_rng(seed).random(40) * 100)
        assert np.allclose(np.sort(np.diff(x)), linkage(x[:, None], "single")[:, 2]), seed
    assert 6 * 5 // 2 == 15
    print("   Problem 3: sorted gaps = single-link heights (six points; 30 random sets of 40 points): ok")

    # Problem 4 (Exercise 17.9): the cut of an HAC tree need not be the best clustering of its size
    # (complete linkage on four points at 0, 3, 4 and 6.5; the page's own points since December 2026)
    Q = [0.0, 3.0, 4.0, 6.5]
    hq = linkage(np.array(Q)[:, None], "complete")
    assert np.allclose(hq[:, 2], [1, 3.5, 6.5]) and {int(hq[0, 0]), int(hq[0, 1])} == {1, 2}   # 3 and 4 first
    assert np.allclose(np.diff(Q), [3, 1, 2.5])
    assert max(4 - 0, 4 - 3) == 4 and 6.5 - 3 == 3.5 and 6.5 - 0 == 6.5                       # the three candidates
    assert min(max(abs(x_ - y_) for x_ in A_ for y_ in B_) for A_, B_ in (([3, 4], [6.5]), ([3, 4], [0]), ([0], [6.5]))) == 3.5
    diam = lambda C: max(C) - min(C)
    assert max(diam([0]), diam([3, 4, 6.5])) == 3.5
    assert (diam([0, 3]), diam([4, 6.5])) == (3, 2.5) and max(3, 2.5) < 3.5
    assert round(rss(cl("abcde")) + rss(cl("f")), 2) == 22.45 and round(rss(cl("abc")) + rss(cl("def")), 2) == 16.79
    assert close(sum(POS[:5]) / 5, 2.74) and close(sum(POS[:5]), 13.7)
    print("   Problem 4: complete link on 0, 3, 4, 6.5 gives diameter 3.5 at two clusters, {0,3},{4,6.5} has 3 and 2.5;")
    print("              RSS of the two-cluster cuts on the six points: single/average 22.45, best 16.79: ok")

    print("\n== Part 8 rewrite (Dec 2026)")
    # -- the fourth-merge table (hierarchical-clustering): single, complete and average for the three candidate pairs
    pairs4 = (("abc", "de"), ("de", "f"), ("abc", "f"))
    table4 = {pq: tuple(round(cd(pq[0], pq[1], m), 2) for m in ("single", "complete", "average")) for pq in pairs4}
    print("   fourth merge, single/complete/average:", table4)
    assert table4 == {("abc", "de"): (2, 5.7, 3.93), ("de", "f"): (3.8, 5, 4.4), ("abc", "f"): (7, 9.5, 8.33)}
    assert sorted(round(abs(POS[IDX[x_]] - POS[IDX[y_]]), 2) for x_ in "abc" for y_ in "de") == [2, 3.2, 3.5, 4.5, 4.7, 5.7]
    assert close(cd("abc", "de", "average") * 6, 23.6) and cd("abc", "de", "average") < cd("de", "f", "average")
    for m, pick in (("single", ("abc", "de")), ("complete", ("de", "f")), ("average", ("abc", "de"))):
        assert min(pairs4, key=lambda pq: cd(pq[0], pq[1], m)) == pick, m
    # the update rule on the six points (hac-linkage-properties): 25/3, 4.4 and (25 + 8.8)/5 = 6.76
    assert close(cd("abc", "f", "average"), 25 / 3) and round(25 / 3, 2) == 8.33 and close(cd("de", "f", "average"), 4.4)
    assert close((3 * cd("abc", "f", "average") + 2 * cd("de", "f", "average")) / 5, cd("abcde", "f", "average"))
    assert close(3 * 25 / 3 + 2 * 4.4, 33.8) and close(33.8 / 5, 6.76)
    # -- the largest gap between successive merge heights comes before the last merge in all three trees
    for m, gap in (("single", (2, 3.8)), ("complete", (5, 9.5)), ("average", (3.93, 6.76))):
        hs = [h for _, h, _ in hac(m, verbose=False)]
        g_ = [y_ - x_ for x_, y_ in zip(hs, hs[1:])]
        assert g_.index(max(g_)) == len(g_) - 1 and (round(hs[-2], 2), round(hs[-1], 2)) == gap, m
    assert hac("complete", verbose=False)[3][2] == ["abc", "def"]
    # -- chaining: a and e are 5.7 apart, farther than e from f (3.8), yet joined by links of at most 2
    assert close(cd("a", "e", "single"), 5.7) and close(cd("e", "f", "single"), 3.8) and cd("a", "e", "single") > cd("e", "f", "single")
    assert close(max(cd(x_, y_, "single") for x_, y_ in ("ab", "bc", "cd", "de")), 2)
    assert hac("single", verbose=False)[3][0] == "abcde"                    # a ... e together before f joins
    # -- the inversion formula on the three points: (16.96 + 16.96)/2 - 16/4 = 12.96 = 3.6^2
    assert close((16.96 + 16.96) / 2 - 16 / 4, 12.96) and close(12.96, 3.6 ** 2)
    assert close(float(((P[:2].mean(0) - P[2]) ** 2).sum()), 12.96) and np.allclose(P[:2].mean(0), [2, 0])
    for m in ("single", "complete", "average"):                             # 4.12 under the other three linkages
        assert round(float(linkage(P, m)[1, 2]), 2) == 4.12
    # -- the group-average example: squared length 2.56 + 3.24 = 5.8, (5.8 - 3)/6 = 2.8/6
    assert close(1.6 ** 2, 2.56) and close(1.8 ** 2, 3.24) and close(2.56 + 3.24, 5.8) and close((5.8 - 3) / 6, 2.8 / 6)
    # -- c's priority queue: b 1.5, d 2, a 2.5, e 3.2, f 7; after a + b merge, single puts {a, b} first, complete behind d
    queue = sorted("abdef", key=lambda ch: cd("c", ch, "single"))
    assert queue == list("bdaef") and [round(cd("c", ch, "single"), 2) for ch in queue] == [1.5, 2, 2.5, 3.2, 7]
    after = lambda m: sorted(["ab", "d", "e", "f"], key=lambda ch: cd("c", ch, m))
    assert after("single")[0] == "ab" and after("complete")[:2] == ["d", "ab"]
    # -- the 2-means run from seeds a and f: d is 4.5 from a and 5 from f, e is 5.7 from a and 3.8 from f
    assert (dist(POS[3], POS[0]), dist(POS[3], POS[5])) == (4.5, 5.0) and close(dist(POS[4], POS[0]), 5.7) and close(dist(POS[4], POS[5]), 3.8)
    assert round(rss(cl("abcd")) + rss(cl("ef")), 2) == 18.72
    # -- naive HAC scans about N^3/6 pairs: sum over m = 2..N of m^2/2
    for N_ in (100, 1000):
        assert abs(sum(m_ * m_ / 2 for m_ in range(2, N_ + 1)) / (N_ ** 3 / 6) - 1) < 0.02
    # -- cost (hierarchical-clustering): 600 documents, about 180,000 pairs; a million, 5 x 10^11 pairs, 2 TB at 4 bytes
    assert 600 * 599 // 2 == 179_700 and round(600 * 599 // 2, -4) == 180_000
    n6 = 10 ** 6
    assert round(n6 * (n6 - 1) // 2 / 1e11) == 5 and round(n6 * (n6 - 1) // 2 * 4 / 1e12) == 2
    print("   part 8 asserts passed")
