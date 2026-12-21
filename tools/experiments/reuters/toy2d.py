"""Two-dimensional examples for the Vector Space Classification page of the library.

1. A fixed toy training set (the same points as the classifier-boundaries demo): class A is
   one cloud, class B two clouds on either side of it. Rocchio (nearest centroid, Euclidean)
   and kNN (unweighted majority, Euclidean) are worked out on it.
2. A bias-variance experiment: 30 seeded training sets drawn from each of two distributions,
   test error of Rocchio and kNN (k = 1, 5, 15) on 4,000 fresh points; median and IQR.
Writes data/toy2d.json.  Run: python toy2d.py
"""
import json
from pathlib import Path

import numpy as np

A = [(4.2, 6.0), (5.0, 6.6), (5.8, 6.1), (4.6, 5.2), (5.4, 5.4), (5.0, 7.4)]
B = [(1.2, 5.2), (2.0, 6.4), (1.6, 4.0), (2.6, 5.0), (8.0, 4.4), (8.8, 5.6), (7.6, 5.8), (8.4, 3.4)]
TEST_POINT = (2.4, 5.8)


def rocchio_fit(XA, XB):
    mA, mB = np.mean(XA, 0), np.mean(XB, 0)
    # ||x - mA||^2 < ||x - mB||^2  <=>  w . x > b with w = 2 (mA - mB), b = ||mA||^2 - ||mB||^2
    w = 2 * (mA - mB); b = mA @ mA - mB @ mB
    return mA, mB, w, b


def rocchio_predict(fit, X):
    _, _, w, b = fit
    return np.asarray(X) @ w > b            # True = class A


def knn_predict(XA, XB, X, k):
    P = np.vstack([XA, XB]); y = np.r_[np.ones(len(XA), bool), np.zeros(len(XB), bool)]
    X = np.atleast_2d(X)
    d = ((X[:, None, :] - P[None, :, :]) ** 2).sum(-1)
    nn = np.argsort(d, axis=1, kind="stable")[:, :k]
    return y[nn].sum(1) * 2 > k             # majority is A (k odd)


def sample(rng, kind, n):
    a = rng.normal([5.0, 6.0], 0.8, size=(n, 2))
    if kind == "one-cloud":           # B is one cloud below A: a straight boundary suits it
        b_ = rng.normal([5.0, 4.2], 0.8, size=(n, 2))
    else:                             # B is two clouds on either side of A
        side = rng.random(n) < 0.5
        b_ = np.where(side[:, None], rng.normal([1.8, 5.2], 0.9, size=(n, 2)), rng.normal([8.2, 5.2], 0.9, size=(n, 2)))
    return a, b_


def main():
    out = {"A": A, "B": B, "test": TEST_POINT}
    XA, XB = np.array(A), np.array(B)
    fit = rocchio_fit(XA, XB)
    mA, mB, w, b = fit
    print(f"centroid A ({mA[0]:.3f}, {mA[1]:.3f}), centroid B ({mB[0]:.3f}, {mB[1]:.3f})")
    print(f"Rocchio boundary: {w[0]:.3f} x + {w[1]:.3f} y = {b:.3f}  (A above)")
    out.update(mA=mA.tolist(), mB=mB.tolist(), w=w.tolist(), b=float(b))
    X = np.vstack([XA, XB]); y = np.r_[np.ones(len(A), bool), np.zeros(len(B), bool)]
    r = rocchio_predict(fit, X)
    wrong = [tuple(p) for p, a, t in zip(X.tolist(), r, y) if a != t]
    print(f"Rocchio training errors: {len(wrong)} of {len(X)}: {wrong}")
    out["rocchio_train_errors"] = wrong
    # kNN resubstitution includes the point itself as its own nearest neighbour; leave-one-out does not
    for k in (1, 3, 5, 7):
        loo = 0
        for i in range(len(X)):
            keepA = [j for j in range(len(A)) if j != i]; keepB = [j for j in range(len(B)) if j + len(A) != i]
            loo += knn_predict(XA[keepA], XB[keepB], X[i], k)[0] != y[i]
        print(f"kNN k={k}: leave-one-out errors {loo} of {len(X)}")
        out[f"knn_loo_{k}"] = int(loo)
    loo_r = 0
    for i in range(len(X)):
        keepA = [j for j in range(len(A)) if j != i]; keepB = [j for j in range(len(B)) if j + len(A) != i]
        loo_r += rocchio_predict(rocchio_fit(XA[keepA], XB[keepB]), X[i:i + 1])[0] != y[i]
    print(f"Rocchio: leave-one-out errors {loo_r} of {len(X)}")
    out["rocchio_loo"] = int(loo_r)
    t = np.array(TEST_POINT)
    dA, dB = np.linalg.norm(t - mA), np.linalg.norm(t - mB)
    print(f"test point {TEST_POINT}: distance to centroid A {dA:.3f}, to B {dB:.3f} -> Rocchio {'A' if dA < dB else 'B'}")
    dists = sorted([(float(np.linalg.norm(t - p)), "A", tuple(p)) for p in A] + [(float(np.linalg.norm(t - p)), "B", tuple(p)) for p in B])
    for d, c, p in dists[:7]:
        print(f"   neighbour {c} {p} at {d:.3f}")
    for k in (1, 3, 5, 7):
        print(f"   kNN k={k}: {'A' if knn_predict(XA, XB, t, k)[0] else 'B'}")
    out["test_dist"] = [dA, dB]; out["test_neighbours"] = dists[:7]

    # bias-variance experiment
    res = {}
    for kind in ("one-cloud", "two-clouds"):
        ta, tb = sample(np.random.default_rng(10_000), kind, 2000)
        TX = np.vstack([ta, tb]); Ty = np.r_[np.ones(2000, bool), np.zeros(2000, bool)]
        errs = {m: [] for m in ("Rocchio", "1NN", "5NN", "15NN")}
        for run in range(30):
            a, b_ = sample(np.random.default_rng(run), kind, 20)
            errs["Rocchio"].append(float((rocchio_predict(rocchio_fit(a, b_), TX) != Ty).mean()))
            for k in (1, 5, 15):
                errs[f"{k}NN"].append(float((knn_predict(a, b_, TX, k) != Ty).mean()))
        res[kind] = {}
        for m, e in errs.items():
            q1, med, q3 = np.percentile(e, [25, 50, 75])
            res[kind][m] = [med, q1, q3]
            print(f"{kind:10s} {m:8s} test error median {med:.3f}  IQR {q1:.3f}-{q3:.3f}")
    out["bias_variance"] = res
    import math
    bayes = 0.5 * (1 + math.erf(-0.9 / 0.8 / math.sqrt(2)))
    print(f"one-cloud Bayes error (boundary y = 5.1): {bayes:.3f}")
    out["bayes_one_cloud"] = bayes
    Path(__file__).with_name("data").mkdir(exist_ok=True)
    json.dump(out, open(Path(__file__).with_name("data") / "toy2d.json", "w"), indent=1)


def reference_pass():
    """Checks for the derivations and worked problems added to the vector space classification article."""
    import math
    print('\n== Reference pass (Nov 2026)')
    close = lambda x, y, tol=5e-4: abs(x - y) < tol
    XA, XB = np.array(A), np.array(B)
    mA, mB, w, b = rocchio_fit(XA, XB)
    t = np.array(TEST_POINT)

    # Rocchio hyperplane: w.x > b is the nearest-centroid rule (checked on 5,000 seeded random points),
    # the midpoint of the centroids lies on the boundary, and halving w and b leaves the rule unchanged.
    rng = np.random.default_rng(790)
    P = rng.uniform(0, 10, size=(5000, 2))
    nearer_A = np.linalg.norm(P - mA, axis=1) < np.linalg.norm(P - mB, axis=1)
    assert (rocchio_predict((mA, mB, w, b), P) == nearer_A).all()
    assert ((P @ (w / 2) > b / 2) == nearer_A).all()
    mid = (mA + mB) / 2
    print(f"midpoint ({mid[0]:.4f}, {mid[1]:.3f}): w.m = {w @ mid:.3f}, b = {b:.3f}; star: w.x = {w @ t:.3f}")
    assert close(w @ mid, b, 1e-9) and close(b, 12.412) and close(w @ t, 13.123) and w @ t > b
    assert close(mid[0], 5.0125, 1e-9) and close(mid[1], 5.546)
    assert close(w[0], -0.050) and close(w[1], 2.283) and close(mA[1], 6.117) and close(mB[0], 5.025) and close(mB[1], 4.975)
    # cosine version: for unit vectors, squared distance = 2 - 2 cos, so the two rules agree
    U = P / np.linalg.norm(P, axis=1, keepdims=True)
    hA, hB = mA / np.linalg.norm(mA), mB / np.linalg.norm(mB)
    assert np.allclose(((U - hA) ** 2).sum(1), 2 - 2 * U @ hA)
    assert ((U @ hA > U @ hB) == (np.linalg.norm(U - hA, axis=1) < np.linalg.norm(U - hB, axis=1))).all()

    # SVM margin: the distance from x to the hyperplane w.x + b = 0 is |w.x + b| / ||w|| (seeded random check
    # against the foot of the perpendicular), so the planes w.x + b = +1 and -1 are 2 / ||w|| apart.
    for _ in range(200):
        ww, bb, x = rng.normal(size=2), rng.normal(), rng.normal(size=2)
        r = (ww @ x + bb) / np.linalg.norm(ww)
        foot = x - r * ww / np.linalg.norm(ww)
        assert close(ww @ foot + bb, 0, 1e-9) and close(np.linalg.norm(x - foot), abs(r), 1e-9)

    # ---- Worked problems (the page's own numbers) ----
    # Problem 1 (adapted from Exercise 14.6, new numbers): three measures, three answers
    x, vs = np.array([3.0, 4.0]), {"a": np.array([4.0, 3.0]), "b": np.array([6.0, 8.0]), "c": np.array([12.0, 5.0])}
    dot = {k: float(v @ x) for k, v in vs.items()}
    cos = {k: float(v @ x / np.linalg.norm(v) / np.linalg.norm(x)) for k, v in vs.items()}
    dist = {k: float(np.linalg.norm(v - x)) for k, v in vs.items()}
    print("Problem 1: dot", dot, "cosine", {k: round(v, 3) for k, v in cos.items()}, "distance", {k: round(v, 3) for k, v in dist.items()})
    assert [float(np.linalg.norm(v)) for v in (x, vs["a"], vs["b"], vs["c"])] == [5.0, 5.0, 10.0, 13.0]
    assert dot == {"a": 24.0, "b": 50.0, "c": 56.0}
    assert [round(cos[k], 3) for k in "abc"] == [0.960, 1.0, 0.862] and close(cos["c"], 56 / 65, 1e-12)
    assert [round(dist[k], 3) for k in "abc"] == [1.414, 5.0, 9.055]
    assert close(dist["a"], math.sqrt(2), 1e-12) and close(dist["c"], math.sqrt(82), 1e-12)
    assert max(dot, key=dot.get) == "c" and max(cos, key=cos.get) == "b" and min(dist, key=dist.get) == "a"

    # Problem 4 (adapted from Example 15.1 and Exercises 15.1 and 15.2, new numbers)
    pts = np.array([(1.0, 2.0), (2.0, -1.0), (3.0, 4.0)]); lab = np.array([-1, -1, 1])
    ws, bs = np.array([1 / 2, 1 / 2]), -5 / 2
    f = pts @ ws + bs
    print("Problem 4: w.x + b at the three points", [round(float(v), 3) for v in f], "margin", round(2 / float(np.linalg.norm(ws)), 3))
    assert np.allclose(f, [-1, -2, 1]) and (lab * f >= 1 - 1e-12).all()
    assert close(2 / np.linalg.norm(ws), 2 * math.sqrt(2), 1e-12) and round(2 * math.sqrt(2), 3) == 2.828
    assert close(np.linalg.norm(pts[2] - pts[0]), math.sqrt(8), 1e-12) and close(np.linalg.norm(pts[2] - pts[1]), math.sqrt(26), 1e-12)
    # no direction gives a wider band: for a unit normal u the widest separating band has width
    # min over the positive class of u.x minus max over the negative class of u.x
    best = max((float((pts[lab == 1] @ u).min() - (pts[lab == -1] @ u).max()), ang)
               for ang in np.linspace(0, 2 * math.pi, 720001) for u in [np.array([math.cos(ang), math.sin(ang)])])
    print(f"  widest band over 720,000 directions: {best[0]:.6f} at angle {best[1]:.4f} (pi/4 = {math.pi / 4:.4f})")
    assert best[0] <= 2 * math.sqrt(2) + 1e-12 and close(best[0], 2 * math.sqrt(2), 1e-6) and close(best[1], math.pi / 4, 1e-4)
    alpha = np.array([1 / 4, 0.0, 1 / 4])
    assert np.allclose((alpha * lab) @ pts, ws) and close(float(alpha @ lab), 0, 1e-12)
    dual = alpha.sum() - 0.5 * float(ws @ ws)
    assert close(dual, 1 / 4, 1e-12) and close(0.5 * float(ws @ ws), 1 / 4, 1e-12)
    # the dual form, built from alpha alone, reproduces the three constraint values and the intercept
    g = lambda q: float(sum(alpha[i] * lab[i] * (pts[i] @ q) for i in range(3)))
    assert close(lab[0] - g(pts[0]), bs, 1e-12) and close(lab[2] - g(pts[2]), bs, 1e-12)
    assert np.allclose([g(p) + bs for p in pts], [-1, -2, 1])

    # 1NN with 20 points per class against the Cover-Hart limit of twice the Bayes error (one-cloud problem)
    saved = json.load(open(Path(__file__).with_name("data") / "toy2d.json"))
    bayes, nn1 = saved["bayes_one_cloud"], saved["bias_variance"]["one-cloud"]["1NN"][0]
    print(f"one cloud: Bayes error {bayes:.3f}, twice it {2 * bayes:.3f}, 1NN median error {nn1:.3f}")
    assert close(bayes, 0.130) and close(2 * bayes, 0.261) and close(nn1, 0.188) and bayes < nn1 < 2 * bayes
    # ---- The fourteen-point example, as the page prints it ----
    assert round(float(mA[0]), 3) == 5.000
    dA_t, dB_t = np.linalg.norm(t - mA), np.linalg.norm(t - mB)
    assert round(float(dA_t), 3) == 2.619 and round(float(dB_t), 3) == 2.752 and dA_t < dB_t
    P = np.vstack([XA, XB]); y = np.r_[np.ones(len(A), bool), np.zeros(len(B), bool)]
    dt = np.linalg.norm(P - t, axis=1); o = np.argsort(dt, kind="stable")
    assert not y[o[:3]].any() and [round(float(v), 3) for v in dt[o[:3]]] == [0.721, 0.825, 1.342]
    icpt, slope = b / w[1], -w[0] / w[1]   # the boundary as y = icpt + slope * x
    print(f"boundary as y = {icpt:.5f} + {slope:.6f} x")
    assert round(float(icpt), 2) == 5.44 and round(float(slope), 3) == 0.022
    loo = {}
    for k in (1, 3, 5, 7):
        wrong = []
        for i in range(len(P)):
            keep = np.arange(len(P)) != i
            d = np.linalg.norm(P[keep] - P[i], axis=1); nn = np.argsort(d, kind="stable")[:k]
            labs = y[keep][nn]
            if (labs.sum() * 2 > k) != y[i]:
                wrong.append(i)
            if k == 7 and not y[i]:
                # each held-out B point: 3 B neighbours (its own cloud) and 4 A neighbours among its 7
                same_cloud = [j for j in range(len(A), len(P)) if j != i and (P[j][0] < 5) == (P[i][0] < 5)]
                assert int((~labs).sum()) == 3 and int(labs.sum()) == 4
                assert set(np.arange(len(P))[keep][nn][~labs]) == set(same_cloud)
        loo[k] = wrong
    assert [len(loo[k]) for k in (1, 3, 5, 7)] == [0, 0, 0, 8] and all(i >= len(A) for i in loo[7])
    loo_r = sum(rocchio_predict(rocchio_fit(XA[[j for j in range(len(A)) if j != i]], XB[[j for j in range(len(B)) if j + len(A) != i]]), P[i:i + 1])[0] != y[i]
                for i in range(len(P)))
    assert loo_r == 9

    # ---- The simulation, as the page prints it (median (IQR), and the one-cloud best rule) ----
    bv = saved["bias_variance"]
    table = {("one-cloud", "Rocchio"): (0.129, 0.127, 0.136), ("one-cloud", "1NN"): (0.188, 0.174, 0.204),
             ("one-cloud", "5NN"): (0.146, 0.139, 0.158), ("one-cloud", "15NN"): (0.135, 0.131, 0.143),
             ("two-clouds", "Rocchio"): (0.356, 0.335, 0.373), ("two-clouds", "1NN"): (0.054, 0.047, 0.069),
             ("two-clouds", "5NN"): (0.043, 0.039, 0.048), ("two-clouds", "15NN"): (0.072, 0.060, 0.110)}
    for (kind, m), vals in table.items():
        assert tuple(round(v, 3) for v in bv[kind][m]) == vals, (kind, m, bv[kind][m])
    widths = {(kind, m): bv[kind][m][2] - bv[kind][m][1] for kind in bv for m in bv[kind]}
    narrowest = min(widths, key=widths.get)
    print(f"narrowest IQR: {narrowest} {widths[narrowest]:.5f}; next {sorted(widths.values())[1]:.5f}")
    assert narrowest == ("one-cloud", "Rocchio") and round(widths[narrowest], 4) == 0.0091
    assert round(widths[("two-clouds", "5NN")], 4) == 0.0094 and sorted(widths.values())[1] == widths[("two-clouds", "5NN")]
    assert round(100 * bayes, 1) == 13.0
    ta, tb = sample(np.random.default_rng(10_000), "one-cloud", 2000)
    best_rule = float(((ta[:, 1] <= 5.1).sum() + (tb[:, 1] > 5.1).sum()) / 4000)
    print(f"one cloud: the best rule y = 5.1 errs on {best_rule:.4f} of the 4,000 test points; Rocchio median {bv['one-cloud']['Rocchio'][0]:.4f}")
    assert round(best_rule, 4) == 0.1245 and best_rule < bv["one-cloud"]["Rocchio"][0]
    assert 0.3 < bv["two-clouds"]["Rocchio"][0] < 0.37   # "about a third"
    print("reference pass: all checks passed")


if __name__ == "__main__":
    main()
    reference_pass()
