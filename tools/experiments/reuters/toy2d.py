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


if __name__ == "__main__":
    main()
