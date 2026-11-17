"""The 2-Poisson mixture and its EM algorithm, for em-algorithm.py and tools/figures/em-algorithm.py.

Data are histograms: ks (distinct counts, ascending) and ms (number of documents with each count),
as NumPy arrays. A parameter vector is theta = (pi, lam_e, lam_n): the weight of the first
(elite) component and the two Poisson means. Every sum is a NumPy dot product over the histogram
in its fixed order, so results do not depend on the Python version.

Runs under either Python (NumPy only).
"""
import json
import math
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / 'data' / 'cranfield-term-counts.json'


def load(term):
    """Histogram of a stemmed Cranfield term: (ks, ms) as float arrays."""
    rows = json.loads(DATA.read_text(encoding='utf-8'))['terms'][term]
    ks = np.array([r[0] for r in rows], dtype=float)
    ms = np.array([r[1] for r in rows], dtype=float)
    return ks, ms


LGAMMA = np.vectorize(math.lgamma)


def logpois(ks, lam):
    return -lam + ks * math.log(lam) - LGAMMA(ks + 1.0)


def parts(theta, ks):
    """a = pi * Pois(k; lam_e), b = (1 - pi) * Pois(k; lam_n): the two joint probabilities."""
    pi, le, ln_ = theta
    return pi * np.exp(logpois(ks, le)), (1.0 - pi) * np.exp(logpois(ks, ln_))


def loglik(theta, ks, ms):
    a, b = parts(theta, ks)
    return float(np.dot(ms, np.log(a + b)))


def resp(theta, ks):
    """Posterior probability of the first component at each count."""
    a, b = parts(theta, ks)
    return a / (a + b)


def m_step(r, ks, ms):
    n = float(np.dot(ms, np.ones_like(ms)))
    w1 = float(np.dot(ms, r))
    w0 = n - w1
    return np.array([w1 / n, float(np.dot(ms, r * ks)) / w1, float(np.dot(ms, (1.0 - r) * ks)) / w0])


def em_map(theta, ks, ms):
    return m_step(resp(theta, ks), ks, ms)


def Q(theta, theta_old, ks, ms):
    """Expected complete-data log-likelihood at theta, the expectation taken at theta_old."""
    r = resp(theta_old, ks)
    pi, le, ln_ = theta
    return float(np.dot(ms, r * (math.log(pi) + logpois(ks, le))
                        + (1.0 - r) * (math.log(1.0 - pi) + logpois(ks, ln_))))


def log_resp(theta, ks):
    """Logarithms of the two posterior probabilities, computed in log space so that a posterior
    that rounds to 0 or 1 still has a finite logarithm."""
    pi, le, ln_ = theta
    la = math.log(pi) + logpois(ks, le)
    lb = math.log(1.0 - pi) + logpois(ks, ln_)
    lp = np.logaddexp(la, lb)
    return la - lp, lb - lp


def H(theta, theta_old, ks, ms):
    """Expected log of the conditional probability of the hidden labels at theta, expectation at theta_old."""
    r_old = resp(theta_old, ks)
    l1, l0 = log_resp(theta, ks)
    return float(np.dot(ms, r_old * l1 + (1.0 - r_old) * l0))


def run(theta0, ks, ms, tol=1e-13, max_iter=1_000_000):
    """Iterate EM from theta0 until no parameter changes by more than tol. Returns (theta, iterations)."""
    th = np.array(theta0, dtype=float)
    for it in range(1, max_iter + 1):
        new = em_map(th, ks, ms)
        if float(np.max(np.abs(new - th))) <= tol:
            return new, it
        th = new
    raise RuntimeError('EM did not converge')


def hessian(theta, ks, ms):
    """Matrix of second derivatives of the observed log-likelihood, from the formulas in the script's docstring."""
    pi, le, ln_ = theta
    pe = np.exp(logpois(ks, le))
    pn = np.exp(logpois(ks, ln_))
    p = pi * pe + (1.0 - pi) * pn
    se = ks / le - 1.0
    sn = ks / ln_ - 1.0
    g = [pe - pn, pi * pe * se, (1.0 - pi) * pn * sn]
    zero = np.zeros_like(ks)
    h = [[zero, pe * se, -pn * sn],
         [pe * se, pi * pe * (se * se - ks / le ** 2), zero],
         [-pn * sn, zero, (1.0 - pi) * pn * (sn * sn - ks / ln_ ** 2)]]
    out = np.empty((3, 3))
    for i in range(3):
        for j in range(3):
            out[i, j] = float(np.dot(ms, h[i][j] / p - g[i] * g[j] / p ** 2))
    return out


def score(theta, ks, ms):
    pi, le, ln_ = theta
    pe = np.exp(logpois(ks, le))
    pn = np.exp(logpois(ks, ln_))
    p = pi * pe + (1.0 - pi) * pn
    g = [pe - pn, pi * pe * (ks / le - 1.0), (1.0 - pi) * pn * (ks / ln_ - 1.0)]
    return np.array([float(np.dot(ms, gi / p)) for gi in g])


def complete_information(theta, ks, ms):
    """Minus the second derivatives of Q(.; theta) at theta: a diagonal matrix."""
    pi, le, ln_ = theta
    r = resp(theta, ks)
    n = float(np.dot(ms, np.ones_like(ms)))
    w1 = float(np.dot(ms, r))
    return np.diag([w1 / pi ** 2 + (n - w1) / (1.0 - pi) ** 2,
                    float(np.dot(ms, r * ks)) / le ** 2,
                    float(np.dot(ms, (1.0 - r) * ks)) / ln_ ** 2])


def start(ks, ms):
    """The starting point of tools/experiments/cranfield/twopois.py."""
    n = float(np.dot(ms, np.ones_like(ms)))
    mean = float(np.dot(ms, ks)) / n
    return np.array([0.1, max(5.0 * mean, 1.0), 0.3 * mean + 1e-3])
