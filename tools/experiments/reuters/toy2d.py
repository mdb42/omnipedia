"""Two-dimensional examples for the vector space classification article.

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
    def sample(rng, kind, n):
        a = rng.normal([5.0, 6.0], 0.8, size=(n, 2))
        if kind == "one-cloud":           # B is one cloud below A: a straight boundary suits it
            b_ = rng.normal([5.0, 4.2], 0.8, size=(n, 2))
        else:                             # B is two clouds on either side of A
            side = rng.random(n) < 0.5
            b_ = np.where(side[:, None], rng.normal([1.8, 5.2], 0.9, size=(n, 2)), rng.normal([8.2, 5.2], 0.9, size=(n, 2)))
        return a, b_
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

    # Problem 1 (Exercise 14.6)
    x, vs = np.array([2.0, 2.0]), {"a": np.array([0.5, 1.5]), "b": np.array([4.0, 4.0]), "c": np.array([8.0, 6.0])}
    dot = {k: float(v @ x) for k, v in vs.items()}
    cos = {k: float(v @ x / np.linalg.norm(v) / np.linalg.norm(x)) for k, v in vs.items()}
    dist = {k: float(np.linalg.norm(v - x)) for k, v in vs.items()}
    print("Ex 14.6: dot", dot, "cosine", {k: round(v, 3) for k, v in cos.items()}, "distance", {k: round(v, 3) for k, v in dist.items()})
    assert dot == {"a": 4.0, "b": 16.0, "c": 28.0}
    assert [round(cos[k], 3) for k in "abc"] == [0.894, 1.0, 0.99] and [round(dist[k], 3) for k in "abc"] == [1.581, 2.828, 7.211]
    assert max(dot, key=dot.get) == "c" and max(cos, key=cos.get) == "b" and min(dist, key=dist.get) == "a"
    assert close(np.linalg.norm(x), 2.828) and close(np.linalg.norm(vs["b"]), 5.657) and np.linalg.norm(vs["c"]) == 10

    # Problem 2 (Exercise 14.2): a training point Rocchio relabels
    p = np.array([4.6, 5.2])
    dA, dB = np.linalg.norm(p - mA), np.linalg.norm(p - mB)
    print(f"Ex 14.2: (4.6, 5.2) labeled A is {dA:.3f} from A's centroid and {dB:.3f} from B's")
    assert close(dA, 1.000) and close(dB, 0.481) and dB < dA
    X = np.vstack([XA, XB]); y = np.r_[np.ones(len(A), bool), np.zeros(len(B), bool)]
    assert int((rocchio_predict((mA, mB, w, b), X) != y).sum()) == 4

    # Problem 3 (Exercise 14.3): B's centroid is far from every B point
    dBB = np.sort(np.linalg.norm(XB - mB, axis=1)); dAB = np.sort(np.linalg.norm(XA - mB, axis=1))
    print(f"Ex 14.3: B points are {dBB[0]:.3f} to {dBB[-1]:.3f} from B's centroid; A points {dAB[0]:.3f} to {dAB[-1]:.3f}")
    assert close(dBB[0], 2.425) and close(dAB[0], 0.481) and int((dAB < dBB[0] - 1e-9).sum()) == 5
    assert all(not knn_predict(XA, XB, t, k)[0] for k in (1, 3, 5, 7))

    # Problem 4 (the text's worked example of section 15.1, Exercises 15.1 and 15.2)
    pts = np.array([(1.0, 1.0), (2.0, 0.0), (2.0, 3.0)]); lab = np.array([-1, -1, 1])
    ws, bs = np.array([2 / 5, 4 / 5]), -11 / 5
    f = pts @ ws + bs
    print("SVM example: w.x + b at the three points", [round(float(v), 3) for v in f], "margin", round(2 / float(np.linalg.norm(ws)), 3))
    assert np.allclose(f, [-1, -7 / 5, 1]) and (lab * f >= 1 - 1e-12).all()
    assert close(2 / np.linalg.norm(ws), math.sqrt(5), 1e-12) and close(math.sqrt(5), 2.236)
    assert close(np.linalg.norm(pts[2] - pts[0]), math.sqrt(5), 1e-12)
    # no direction gives a wider band: for a unit normal u the widest separating band has width
    # min over the positive class of u.x minus max over the negative class of u.x
    best = max((float((pts[lab == 1] @ u).min() - (pts[lab == -1] @ u).max()), ang)
               for ang in np.linspace(0, 2 * math.pi, 720001) for u in [np.array([math.cos(ang), math.sin(ang)])])
    print(f"  widest band over 720,000 directions: {best[0]:.6f} at angle {best[1]:.4f} (atan2(2, 1) = {math.atan2(2, 1):.4f})")
    assert best[0] <= math.sqrt(5) + 1e-12 and close(best[0], math.sqrt(5), 1e-6) and close(best[1], math.atan2(2, 1), 1e-4)
    alpha = np.array([2 / 5, 0.0, 2 / 5])
    assert np.allclose((alpha * lab) @ pts, ws) and close(float(alpha @ lab), 0, 1e-12)
    dual = alpha.sum() - 0.5 * float(ws @ ws)
    assert close(dual, 2 / 5, 1e-12) and close(0.5 * float(ws @ ws), 2 / 5, 1e-12)
    # the dual form, built from alpha alone, reproduces the three constraint values and the intercept
    g = lambda q: float(sum(alpha[i] * lab[i] * (pts[i] @ q) for i in range(3)))
    assert close(lab[0] - g(pts[0]), bs, 1e-12) and close(lab[2] - g(pts[2]), bs, 1e-12)
    assert np.allclose([g(p) + bs for p in pts], [-1, -7 / 5, 1])
    # 1NN with 20 points per class against the Cover-Hart limit of twice the Bayes error (one-cloud problem)
    saved = json.load(open(Path(__file__).with_name("data") / "toy2d.json"))
    bayes, nn1 = saved["bayes_one_cloud"], saved["bias_variance"]["one-cloud"]["1NN"][0]
    print(f"one cloud: Bayes error {bayes:.3f}, twice it {2 * bayes:.3f}, 1NN median error {nn1:.3f}")
    assert close(bayes, 0.130) and close(2 * bayes, 0.261) and close(nn1, 0.188) and bayes < nn1 < 2 * bayes
    print("reference pass: all checks passed")


if __name__ == "__main__":
    main()
    reference_pass()
