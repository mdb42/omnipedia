"""Cauchy location samples and their likelihood, for asymptotics-of-the-mle.py and
tools/figures/asymptotics-of-the-mle.py. Runs under either Python (NumPy only).

Model: density 1 / (pi (1 + (x - theta)^2)); the samples are drawn with theta = 0.
"""
import math

import numpy as np

SIZES = (5, 20, 80, 320)
REPS = 2000
SEEDS = range(30)


def samples(size_index, seed, n, reps=REPS):
    """reps samples of size n, from uniform numbers by the quantile transform tan(pi (u - 1/2))
    (Generator.random is stable across NumPy versions)."""
    rng = np.random.default_rng(8_310_000 + 1000 * size_index + seed)
    return np.tan(math.pi * (rng.random((reps, n)) - 0.5))


def loglik(theta, xs):
    """Log-likelihood without the constant -n ln(pi); theta has one entry per row of xs."""
    d = xs - np.asarray(theta)[:, None]
    return -np.log1p(d * d).sum(axis=1)


def score(theta, xs):
    d = xs - np.asarray(theta)[:, None]
    return (2 * d / (1 + d * d)).sum(axis=1)


def observed_information(theta, xs):
    d = xs - np.asarray(theta)[:, None]
    return (2 * (1 - d * d) / (1 + d * d) ** 2).sum(axis=1)


def local_root(xs, steps=1000):
    """The root of the likelihood equation reached from the sample median by the iteration
    theta <- sum_i w_i x_i / sum_i w_i with w_i = 1 / (1 + (x_i - theta)^2), whose fixed points
    are exactly the roots (sum_i w_i (x_i - theta) = U(theta) / 2).
    Returns the final values and the largest remaining |U| / n."""
    n = xs.shape[1]
    theta = np.median(xs, axis=1)
    for _ in range(steps):
        w = 1.0 / (1.0 + (xs - theta[:, None]) ** 2)
        new = (w * xs).sum(axis=1) / w.sum(axis=1)
        done = float(np.max(np.abs(new - theta))) < 1e-13
        theta = new
        if done:
            break
    # the few samples whose iteration is slow (a nearly flat likelihood at the root) are continued alone
    slow = np.flatnonzero(np.abs(score(theta, xs)) / n > 1e-12)
    for r in slow:
        t, x = theta[r], xs[r]
        for _ in range(200_000):
            w = 1.0 / (1.0 + (x - t) ** 2)
            t_new = float((w * x).sum() / w.sum())
            if abs(t_new - t) < 1e-15:
                break
            t = t_new
        theta[r] = t
    return theta, float(np.max(np.abs(score(theta, xs)))) / n


def real_roots(x):
    """All real roots of the likelihood equation for one sample x, from the polynomial
    sum_i 2 (x_i - t) prod_{j != i} (1 + (x_j - t)^2) of degree 2n - 1, polished by Newton steps."""
    n = len(x)
    c = float(np.median(x))
    s = max(1.0, float(np.median(np.abs(x - c))))
    z = (x - c) / s                                   # roots in t' = (t - c) / s
    P = np.polynomial.polynomial
    total = np.zeros(1)
    for i in range(n):
        term = np.array([2 * z[i], -2.0])            # 2 (z_i - t)
        for j in range(n):
            if j != i:
                term = P.polymul(term, np.array([1 / s ** 2 + z[j] ** 2, -2 * z[j], 1.0]))   # 1/s^2 + (z_j - t)^2
        total = P.polyadd(total, term)
    roots = P.polyroots(total)
    out = []
    for r in roots:
        if abs(r.imag) < 1e-6 * max(1.0, abs(r.real)):
            t = c + s * r.real
            for _ in range(50):
                d = x - t
                u = float((2 * d / (1 + d * d)).sum())
                j = float((2 * (1 - d * d) / (1 + d * d) ** 2).sum())
                if j == 0:
                    break
                t = t + u / j                          # Newton step on U(t) = 0 (U' = -J)
            d = x - t
            if abs(float((2 * d / (1 + d * d)).sum())) < 1e-9:
                out.append(t)
    out.sort()
    merged = []
    for t in out:
        if not merged or abs(t - merged[-1]) > 1e-7 * max(1.0, abs(t)):
            merged.append(t)
    return merged
