"""Worked examples for hierarchical-clustering.md.

1. Six points on a line, a=0, b=1, c=2.5, d=4.5, e=5.7, f=9.5, clustered by single, complete,
   average (mean of cross-pair distances) and centroid linkage. Prints the distance matrix, and for
   each merge the candidate cluster distances, so every step can be checked by hand. The merge
   heights are checked against scipy.cluster.hierarchy.linkage.
2. The centroid-linkage inversion with three points (0, 0), (4, 0), (2, 3.6), and a numerical
   check of the update formula for squared centroid distances used in the derivation.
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
