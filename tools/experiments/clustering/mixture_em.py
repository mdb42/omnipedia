"""Model-based clustering with the EM algorithm (model-based-clustering.md).

1. Gaussian mixture on the six points of k-means.md (K = 2): one E step and one M step by
   hand-checkable numbers, EM with a fixed common variance for several variances, the
   k-means limit as that variance goes to zero, and the unbounded likelihood when each
   component has its own variance.
2. Bernoulli mixture on the eleven documents of Table 16.3 of Manning, Raghavan and
   Schutze (2008): the textbook's own procedure (with its epsilon smoothing), exact EM
   from 30 seeded soft starts (local maxima), and k-means on the same documents.
3. With --reuters: a Bernoulli mixture (K = 6) on the six-category Reuters collection of
   reuters_kmeans.py, 30 seeds, compared with the 30 random-seed k-means runs stored in
   reuters_restarts.json. Writes mixture_em.json. Needs the NLTK Reuters corpus.

Every EM run asserts that its objective (the log-likelihood, or the log-posterior where a
prior is used) never decreases.
Run: python mixture_em.py            (parts 1 and 2, a few seconds)
     NLTK_DATA_DIR=... python mixture_em.py --reuters   (adds part 3, several minutes)
"""
import json, math, os, sys
from itertools import combinations
import numpy as np

TOL = 1e-9   # slack for floating-point noise when checking that an objective did not fall


def logsumexp(a, axis=1):
    m = a.max(axis=axis, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.0)
    with np.errstate(divide="ignore"):
        return (m + np.log(np.exp(a - m).sum(axis=axis, keepdims=True))).squeeze(axis)


# ---------------------------------------------------------------- Gaussian mixtures
PTS = {"A": (1, 1), "B": (1.5, 2), "C": (3, 4), "D": (5, 7), "E": (3.5, 5), "F": (4.5, 5)}
P = np.array(list(PTS.values()), float)
NAMES = list(PTS)


def sqdist(X, mu):
    return ((X[:, None, :] - mu[None, :, :]) ** 2).sum(2)


def gauss_logjoint(X, alpha, mu, var):
    """log alpha_k + log N(x_n | mu_k, var_k I); var is a scalar or one value per component."""
    M = X.shape[1]
    var = np.broadcast_to(np.asarray(var, float), (len(alpha),))
    return np.log(alpha)[None] - 0.5 * M * np.log(2 * math.pi * var)[None] - sqdist(X, mu) / (2 * var)[None]


def gauss_loglik(X, alpha, mu, var):
    return float(logsumexp(gauss_logjoint(X, alpha, mu, var)).sum())


def gauss_em(X, mu, var, alpha=None, fit_var=None, iters=500, floor=1e-12):
    """EM for a mixture of spherical Gaussians.
    fit_var None: the variance stays fixed at `var` (means and weights are fitted);
    'common': one variance for all components is fitted; 'each': one per component.
    Returns the history [(loglik, alpha, mu, var, r)], one entry per iteration, and a flag
    saying whether a component's variance fell below `floor` (the degenerate case)."""
    K, M = len(mu), X.shape[1]
    alpha = np.full(K, 1.0 / K) if alpha is None else np.asarray(alpha, float)
    mu = np.array(mu, float)
    var = np.full(K, float(var)) if np.ndim(var) == 0 else np.array(var, float)
    hist, last = [], -math.inf
    for it in range(iters):
        lj = gauss_logjoint(X, alpha, mu, var)
        ll = float(logsumexp(lj).sum())
        assert ll >= last - TOL, (it, last, ll)          # the log-likelihood never decreases
        r = np.exp(lj - logsumexp(lj)[:, None])           # E step
        hist.append((ll, alpha.copy(), mu.copy(), var.copy(), r))
        if ll - last < 1e-13 and it > 0:
            break
        last = ll
        nk = r.sum(0)                                     # M step
        alpha = nk / len(X)
        mu = (r.T @ X) / nk[:, None]
        if fit_var:
            s = (r * sqdist(X, mu)).sum(0)
            var = np.full(K, s.sum() / (M * len(X))) if fit_var == "common" else s / (M * nk)
            if var.min() < floor:
                return hist, True
    return hist, False


def lloyd(X, mu, iters=100):
    mu = np.array(mu, float); seq = [mu.copy()]; a = None
    for _ in range(iters):
        na = sqdist(X, mu).argmin(1)
        if a is not None and (na == a).all():
            break
        a = na
        mu = np.array([X[a == k].mean(0) for k in range(len(mu))]); seq.append(mu.copy())
    return a, seq


def part_gaussian():
    print("== 1. Gaussian mixture on the six points, K = 2 ==")
    mu0 = P[[0, 1]]                                   # seeds A and B, as in k-means.md
    # one E step by hand: common variance 1, equal weights
    r = gauss_em(P, mu0, 1.0, iters=1)[0][0][4]
    d = sqdist(P, mu0)
    print("   squared distances to A and B:", d.tolist())
    print("   responsibilities of the first component (variance 1, weights 1/2):", np.round(r[:, 0], 4).tolist())
    rC = 1 / (1 + math.exp((13 - 6.25) / 2))
    assert abs(r[2, 0] - rC) < 1e-12 and round(rC, 4) == 0.0331
    assert abs(r[0, 0] - 1 / (1 + math.exp(-1.25 / 2))) < 1e-12 and round(r[0, 0], 4) == 0.6514
    assert [round(v, 4) for v in r[:, 0]] == [0.6514, 0.3486, 0.0331, 0.0006, 0.0097, 0.0059]
    nk = r.sum(0); mu1 = (r.T @ P) / nk[:, None]
    print("   M step: effective sizes", np.round(nk, 4).tolist(), "weights", np.round(nk / 6, 4).tolist(),
          "means", np.round(mu1, 4).tolist())
    assert [round(v, 4) for v in nk] == [1.0493, 4.9507]
    assert [round(v, 4) for v in nk / 6] == [0.1749, 0.8251]
    assert np.round(mu1, 3).tolist() == [[1.274, 1.49], [3.467, 4.532]]
    l0 = gauss_loglik(P, [.5, .5], mu0, 1.0); l1 = gauss_loglik(P, nk / 6, mu1, 1.0)
    print(f"   log-likelihood before {l0:.4f} and after this iteration {l1:.4f}")
    assert round(l0, 2) == -51.53 and round(l1, 2) == -20.79 and l1 > l0

    # EM to convergence with the variance held fixed
    a_km, seq_km = lloyd(P, mu0)
    rss_km = float(sqdist(P, seq_km[-1]).min(1).sum())
    assert abs(rss_km - 7.875) < 1e-12
    print("   Lloyd's centroid sequence:", [np.round(m, 4).tolist() for m in seq_km])
    out = {}
    for var in (9.0, 4.0, 1.0, 0.25, 0.04, 0.01):
        hist, _ = gauss_em(P, mu0, var)
        ll, alpha, mu, _, r = hist[-1]
        out[var] = hist
        print(f"   variance {var:5.2f}: {len(hist):3d} iterations, log-likelihood {hist[0][0]:9.3f} -> {ll:9.3f}, "
              f"weights {np.round(alpha, 3).tolist()}, means {np.round(mu, 3).tolist()}, "
              f"r(C, 1) {r[2, 0]:.4f}, largest min(r, 1 - r) {np.minimum(r[:, 0], 1 - r[:, 0]).max():.2e}")
    # variance 1: a soft clustering close to the k-means optimum
    ll, alpha, mu, _, r = out[1.0][-1]
    assert np.round(mu, 3).tolist() == [[1.266, 1.523], [4.004, 5.255]] and round(ll, 2) == -18.77
    assert round(r[2, 0], 4) == 0.0188 and [round(v, 3) for v in alpha] == [0.336, 0.664] and len(out[1.0]) == 10
    assert np.round(out[4.0][-1][2], 3).tolist() == [[1.732, 2.157], [3.868, 5.07]] and round(out[4.0][-1][4][2, 0], 3) == 0.282
    # a large variance: both means end at the mean of all six points (one cluster in effect)
    for var in (9.0, 4.0):
        mu = out[var][-1][2]
        print(f"   variance {var}: distance between the two fitted means {np.linalg.norm(mu[0] - mu[1]):.2e}")
    assert np.allclose(out[9.0][-1][2], P.mean(0), atol=1e-4)
    assert np.round(P.mean(0), 4).tolist() == [3.0833, 4.0]
    assert np.linalg.norm(out[4.0][-1][2][0] - out[4.0][-1][2][1]) > 1
    # the k-means limit, iteration by iteration: for a small variance the EM means follow Lloyd's
    for var, tol in ((0.04, 1e-3), (0.01, 1e-6)):
        hist = out[var]
        for i, m in enumerate(seq_km):
            assert np.abs(hist[i][2] - m).max() < tol, (var, i)
        assert np.abs(hist[-1][2] - seq_km[-1]).max() < tol
    print("   variance 0.01: EM means equal Lloyd's centroids at every iteration to within 1e-6")
    # the E step at fixed parameters: responsibilities tend to the nearest-centroid indicator
    mu_fix = np.array([[1, 1], [3.5, 4.6]])            # the centroids of Lloyd's second iteration
    dB = sqdist(P, mu_fix)[1]
    assert np.allclose(dB, [1.25, 10.76])
    print("   responsibility of the first component for B at centroids (1,1), (3.5,4.6):")
    for var, want in ((9.0, 0.629), (4.0, 0.767), (1.0, 0.991), (0.25, 1.0)):
        rB = 1 / (1 + math.exp(-(10.76 - 1.25) / (2 * var)))
        print(f"      variance {var}: {rB:.6f}")
        assert round(rB, 3) == want
    # the objective: -2 var log L tends to the sum of squared distances to the nearest centroid
    mu_opt = seq_km[-1]
    prev = None; gtab = []
    for var in (1.0, 0.1, 0.01, 0.001, 0.0001):
        v = -2 * var * gauss_loglik(P, [.5, .5], mu_opt, var)
        corr = v - 2 * 6 * var * math.log(2 * math.pi * var)   # remove N M var log(2 pi var), M = 2
        print(f"   variance {var:7.4f}: -2 var log L = {v:8.4f}; without the normalizing term {corr:8.4f}")
        lo, hi = 7.875, 7.875 + 2 * var * 6 * math.log(2)        # the bounds proved in the article
        assert lo - 1e-9 <= corr <= hi + 1e-9
        prev = v; gtab.append(corr)
    # the table of G in the article, at its printed rounding, and the bound's slope 2 N log 2 = 8.32
    assert [round(g, d) for g, d in zip(gtab, (2, 2, 3, 3, 3))] == [16.12, 8.71, 7.958, 7.883, 7.876]
    assert round(2 * 6 * math.log(2), 2) == 8.32
    assert abs(prev - 7.875) < 0.01
    # a tie: C is equally far from A and D, so its limiting responsibility is the weight ratio, not 0 or 1
    for w in (0.5, 0.2):
        lj = gauss_logjoint(P, np.array([w, 1 - w]), P[[0, 3]], 1e-3)
        rC = math.exp(lj[2, 0] - logsumexp(lj)[2])
        assert abs(rC - w) < 1e-12
    print("   tie at C between centroids A and D: responsibility equals the mixing weight for any variance")

    # per-component variances: the likelihood is unbounded
    print("   one component centered on A with variance s, the other fitted to all six points:")
    mu_d = np.array([P[0], P.mean(0)]); v2 = float(((P - P.mean(0)) ** 2).sum() / (2 * 6))
    vals = []
    for s in (1.0, 1e-2, 1e-4, 1e-8, 1e-16, 1e-32):
        ll = gauss_loglik(P, [.5, .5], mu_d, [s, v2]); vals.append(ll)
        print(f"      s = {s:7.0e}: log-likelihood {ll:9.3f}")
    assert all(b > a for a, b in zip(vals[1:], vals[2:])) and vals[-1] > 40
    print(f'      variance of the second component {v2:.4f}')
    assert all(abs(v - w) < 0.006 for v, w in zip(vals, [-22.81, -19.99, -15.39, -6.18, 12.25, 49.09]))
    # each further factor of 10^-2 in s adds log(100) = 4.605 once the other terms have settled
    assert abs((vals[-1] - vals[-2]) / 16 - math.log(100) / 2) < 1e-6
    collapsed, finite = [], []
    for i, j in combinations(range(6), 2):
        hist, deg = gauss_em(P, P[[i, j]], 1.0, fit_var="each")
        (collapsed if deg else finite).append((NAMES[i] + NAMES[j], len(hist), round(hist[-1][0], 3),
                                                np.round(hist[-1][3], 4).tolist()))
    print(f"   EM with a variance per component from the 15 seed pairs (initial variance 1): "
          f"{len(collapsed)} runs collapse, {len(finite)} converge")
    for row in collapsed: print("      collapsed:", row)
    for row in finite: print("      converged:", row)
    assert sorted(c[0] for c in collapsed) == ["DE", "DF"] and len(finite) == 13
    assert all(f[2] == -16.74 and f[3] == [0.1562, 0.9064] for f in finite)
    hist, deg = gauss_em(P, P[[3, 4]], 1.0, fit_var="each")
    assert deg and hist[-1][4][3, 0] > 0.999 and hist[-1][4][:, 0].sum() < 1.01   # the component sits on D alone
    hist, deg = gauss_em(P, P[[3, 5]], 1.0, fit_var="each")
    assert deg and hist[-1][4][3, 0] > 0.999 and hist[-1][4][:, 0].sum() < 1.01   # seeds D and F: again on D alone
    r_fit = out[1.0][-1][4]                                     # responsibilities of the variance-1 fit
    assert int(np.minimum(r_fit[:, 0], r_fit[:, 1]).argmax()) == 2      # C is the least decided point
    r_first = gauss_em(P, mu0, 1.0, iters=1)[0][0][4]
    assert abs(r_first[1, 0] / r_first[:, 0].sum() - 1 / 3) < 0.002     # B supplies a third of the first mean's weight
    # with one common fitted variance the likelihood is bounded and no run collapses
    common = [gauss_em(P, P[[i, j]], 1.0, fit_var="common") for i, j in combinations(range(6), 2)]
    assert not any(deg for _, deg in common)
    finals = sorted({(round(h[-1][0], 3), round(float(h[-1][3][0]), 4)) for h, _ in common})
    print("   EM with one fitted common variance from the 15 seed pairs: (log-likelihood, variance) reached", finals)
    assert finals == [(-18.316, 0.658)] and round(finals[0][0], 2) == -18.32   # every seed pair reaches the same fit
    return dict(collapsed=len(collapsed), finite=finite)


# ---------------------------------------------------------------- Bernoulli mixtures
DOCS = ["hot chocolate cocoa beans", "cocoa ghana africa", "beans harvest ghana", "cocoa butter",
        "butter truffles", "sweet chocolate", "sweet sugar", "sugar cane brazil", "sweet sugar beet",
        "sweet cake icing", "cake black forest"]
VOCAB = sorted({t for d in DOCS for t in d.split()})
XB = np.array([[1.0 if t in d.split() else 0.0 for t in VOCAB] for d in DOCS])


def bern_logjoint(X, alpha, q):
    """log alpha_k + log P(d_n | cluster k), with 0 log 0 = 0 and log 0 = -inf."""
    with np.errstate(divide="ignore", invalid="ignore"):
        lq, l1q = np.log(q), np.log1p(-q)                     # K x M
        lp = np.where(X[:, None, :] > 0, lq[None], l1q[None]).sum(2)
        return np.log(alpha)[None] + lp


def bern_loglik(X, alpha, q):
    return float(logsumexp(bern_logjoint(X, alpha, q)).sum())


def bern_mstep(X, r, eps=0.0, prior=0.0):
    """eps: the textbook's smoothing (r + eps). prior: a Beta(1 + prior, 1 + prior) prior on every q,
    which gives q = (sum r x + prior) / (sum r + 2 prior); prior = 1 is add-one smoothing."""
    w = r + eps
    nk = w.sum(0)
    q = (w.T @ X + prior) / (nk[:, None] + 2 * prior)
    return nk / nk.sum(), q


def bern_estep(X, alpha, q):
    lj = bern_logjoint(X, alpha, q)
    lse = logsumexp(lj)
    return np.exp(lj - lse[:, None]), float(lse.sum())


def bern_em(X, r, prior=0.0, iters=1000, rel=1e-12):
    """Exact EM (maximum likelihood, or maximum a posteriori when prior > 0) from responsibilities r.
    Asserts that the objective never decreases. Returns (history of objective, alpha, q, r)."""
    hist, last = [], -math.inf
    for it in range(iters):
        alpha, q = bern_mstep(X, r, prior=prior)
        r, ll = bern_estep(X, alpha, q)
        obj = ll
        if prior:
            with np.errstate(divide="ignore"):
                obj += prior * float((np.log(q) + np.log1p(-q)).sum())
        assert obj >= last - TOL * max(1.0, abs(last)) if math.isfinite(last) else True, (it, last, obj)
        hist.append(obj)
        if it > 0 and obj - last <= rel * abs(obj):
            break
        last = obj
    return hist, alpha, q, r


def kmeans_docs(X, seeds):
    mu = X[seeds].copy(); a = None
    for it in range(1, 100):
        d = sqdist(X, mu)
        na = d.argmin(1)                                    # ties go to the lower index
        if a is not None and (na == a).all():
            return a, it, float(d.min(1).sum())
        a = na
        mu = np.array([X[a == k].mean(0) for k in range(len(mu))])


def part_bernoulli():
    print("\n== 2. Bernoulli mixture on the eleven documents of Table 16.3 ==")
    N, M = XB.shape
    t = {v: i for i, v in enumerate(VOCAB)}
    print(f"   {N} documents, {M} terms")
    assert (N, M) == (11, 18)
    # The first computed column of the text's table: documents 1 and 6 in cluster 1, documents 7, 8, 9
    # in cluster 2, the other six split evenly.
    r1 = np.array([[1, 0], [.5, .5], [.5, .5], [.5, .5], [.5, .5], [1, 0], [0, 1], [0, 1], [0, 1], [.5, .5], [.5, .5]], float)
    terms = ("africa", "brazil", "cocoa", "sugar", "sweet")

    def run(eps, iters):
        r, rows = r1, {}
        for it in range(2, iters + 1):             # parameters of iteration `it` come from r of iteration it - 1
            alpha, q = bern_mstep(XB, r, eps=eps)
            r, ll = bern_estep(XB, alpha, q)
            rows[it] = dict(alpha1=float(alpha[0]), r=r[:, 0].copy(), ll=ll,
                            q={w: (float(q[0][t[w]]), float(q[1][t[w]])) for w in terms})
        return rows

    # (a) the text's smoothing, eps = 0.0001 added to every r in the M step
    sm = run(1e-4, 40)
    for it in (2, 3, 4, 5, 14, 15, 25, 40):
        row = sm[it]
        print(f"   smoothed, iteration {it:2d}: alpha1 {row['alpha1']:.2f} r_n1 {np.round(row['r'], 2).tolist()} logL {row['ll']:.4f} "
              + " ".join(f"{w} {row['q'][w][0]:.3f}/{row['q'][w][1]:.3f}" for w in terms))
    # the text's printed values (Table 16.3) for iterations 2 to 5 and 25
    book_r = {2: [1, .79, .84, .75, .52, 1, 0, 0, 0, .40, .57], 3: [1, .99, 1, .94, .66, 1, 0, 0, 0, .14, .58],
              4: [1, 1, 1, 1, .91, 1, 0, 0, 0, .01, .41], 5: [1, 1, 1, 1, 1, 1, 0, 0, 0, 0, .07],
              25: [1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0]}
    book_alpha = {2: .45, 3: .53, 4: .57, 5: .58, 25: .45}
    book_q = {2: {"africa": (.100, .083), "brazil": (0, .167), "cocoa": (.400, .167), "sugar": (0, .500), "sweet": (.300, .417)},
              3: {"africa": (.134, .042), "brazil": (0, .195), "cocoa": (.432, .090), "sugar": (0, .585), "sweet": (.238, .507)},
              4: {"africa": (.158, .001), "brazil": (0, .213), "cocoa": (.465, .014), "sugar": (0, .640), "sweet": (.180, .610)},
              5: {"africa": (.158, .000), "brazil": (0, .214), "cocoa": (.474, .001), "sugar": (0, .642), "sweet": (.159, .640)},
              25: {"africa": (.200, .000), "brazil": (0, .167), "cocoa": (.600, .000), "sugar": (0, .500), "sweet": (.000, .667)}}
    worst = 0.0
    for it in book_r:
        assert np.abs(np.round(sm[it]["r"], 2) - book_r[it]).max() < 1e-9, it
        assert round(sm[it]["alpha1"], 2) == book_alpha[it], it
        for w in terms:
            for k in (0, 1):
                worst = max(worst, abs(sm[it]["q"][w][k] - book_q[it][w][k]))
    print(f"   iterations 2-5 and 25 agree with the text's table; largest difference in a printed q: {worst:.4f}")
    assert worst < 0.0011        # one printed value differs in the last digit (sugar, cluster 2, iteration 4: 0.639 against 0.640)
    # iteration 15 of the text (r_6,1 = 0.83) falls between our iterations 13 and 14: the slow stretch
    assert sm[13]["r"][5] > 0.83 > sm[14]["r"][5]
    lls = [sm[it]["ll"] for it in sorted(sm)]
    assert all(b >= a - 1e-9 for a, b in zip(lls, lls[1:]))    # observed here, not guaranteed with smoothing
    print(f"   smoothed run: log-likelihood (unsmoothed formula) {lls[0]:.4f} -> {lls[-1]:.4f}, never decreased in this run")
    assert [round(sm[it]["ll"], 2) for it in (2, 3, 4, 5, 7, 14, 20, 40)] == [-74.54, -71.58, -68.98, -67.34, -65.64, -65.54, -64.27, -64.27]
    assert sm[40]["r"][:5].min() > 0.999 and sm[40]["r"][5:].max() < 0.001
    # the rows of the table in the article: alpha1, r for documents 2, 5, 6, 10, 11, log-likelihood
    rows = {2: (.45, .79, .52, 1.00, .40, .57, -74.54), 3: (.53, .99, .66, 1.00, .14, .58, -71.58),
            4: (.57, 1.00, .91, 1.00, .01, .41, -68.98), 5: (.58, 1.00, 1.00, 1.00, .00, .07, -67.34),
            7: (.55, 1.00, 1.00, .99, .00, .00, -65.64), 14: (.53, 1.00, 1.00, .78, .00, .00, -65.54),
            17: (.48, 1.00, 1.00, .08, .00, .00, -64.68), 20: (.45, 1.00, 1.00, .00, .00, .00, -64.27)}
    for it, want in rows.items():
        got = (sm[it]["alpha1"],) + tuple(sm[it]["r"][i] for i in (1, 4, 5, 9, 10)) + (sm[it]["ll"],)
        assert all(abs(g - w) <= 0.005 + 1e-9 for g, w in zip(got, want)), (it, got)

    # (b) exact EM (no smoothing) from the same start
    hist, alpha, q, r = bern_em(XB, r1)
    print(f"   exact EM from the same start: {len(hist)} iterations, log-likelihood {hist[0]:.4f} -> {hist[-1]:.4f}, "
          f"hard clusters {''.join(str(k + 1) for k in r.argmax(1))}")
    assert "".join(str(k + 1) for k in r.argmax(1)) == "11111122222" and round(hist[-1], 4) == -65.6384
    assert [round(v, 4) for v in hist[:4]] == [-74.5397, -71.5736, -68.9731, -67.3373]
    assert q[1][t["chocolate"]] == 0 and r[5, 1] == 0        # document 6 has probability zero under cluster 2
    # the two hard clusterings as models: maximum-likelihood parameters and their log-likelihoods
    def hard_ll(labels):
        rr = np.eye(2)[np.array(labels)]
        a_, q_ = bern_mstep(XB, rr)
        return bern_loglik(XB, a_, q_), a_, q_
    ll56, a56, q56 = hard_ll([0] * 5 + [1] * 6)
    ll65, _, _ = hard_ll([0] * 6 + [1] * 5)
    print(f"   hard clustering 1-5 | 6-11: log-likelihood {ll56:.4f}; 1-6 | 7-11: {ll65:.4f}")
    assert round(ll56, 4) == -64.2700 and round(ll65, 4) == -65.6384
    exact = {"africa": (1 / 5, 0), "brazil": (0, 1 / 6), "cocoa": (3 / 5, 0), "sugar": (0, 1 / 2), "sweet": (0, 2 / 3)}
    for w, (v1, v2) in exact.items():
        assert abs(q56[0][t[w]] - v1) < 1e-12 and abs(q56[1][t[w]] - v2) < 1e-12
    assert abs(a56[0] - 5 / 11) < 1e-12
    # Bernoulli likelihood of document 6 ("sweet chocolate") under each cluster of the 1-5 | 6-11 model
    lj = bern_logjoint(XB, a56, q56)
    assert lj[5, 0] == -math.inf and math.isfinite(lj[5, 1])
    # every document has probability zero under the other cluster, so the hard clustering is a fixed point of exact EM
    assert all(lj[n, 1] == -math.inf for n in range(5)) and all(lj[n, 0] == -math.inf for n in range(5, 11))
    h_fix, _, _, r_fix = bern_em(XB, np.eye(2)[np.array([0] * 5 + [1] * 6)])
    assert len(h_fix) == 2 and (r_fix.argmax(1) == np.array([0] * 5 + [1] * 6)).all()
    assert len(hist) == 8

    # The exact-EM stopping point (alpha, q) is on the boundary q_chocolate,2 = 0 and is not a stationary point:
    # raise that one parameter to eta and the log-likelihood has a positive derivative at eta = 0.
    c = t["chocolate"]
    assert q[1, c] == 0 and abs(alpha[0] - 6 / 11) < 1e-12
    lj_fix = bern_logjoint(XB, alpha, q)
    q_wo = q.copy(); q_wo[1, c] = 1.0                 # cluster-2 factors of each document without the chocolate factor
    lj_wo = bern_logjoint(XB, alpha, q_wo)
    assert all(lj_wo[n, 1] == -math.inf for n in range(5))       # documents 1-5: zero under cluster 2 for other reasons
    gain = math.exp(lj_wo[5, 1] - lj_fix[5, 0])        # alpha_2 P~_2(d6) / (alpha_1 P_1(d6))
    loss = float(sum(r[n, 1] for n in range(N) if XB[n, c] == 0))
    def ll_eta(eta):
        q2 = q.copy(); q2[1, c] = eta
        return bern_loglik(XB, alpha, q2)
    fd = (ll_eta(1e-6) - ll_eta(0.0)) / 1e-6
    etas = np.linspace(0, 0.5, 5001); best_eta = max(etas, key=ll_eta)
    print(f"   boundary point: dL/d q_chocolate,2 at 0 = {gain:.4f} - {loss:.4f} = {gain - loss:.4f} (finite difference {fd:.4f}); "
          f"best eta {best_eta:.4f} gives L = {ll_eta(best_eta):.4f} against {ll_eta(0.0):.4f}")
    assert round(gain, 2) == 7.93 and loss == 5.0 and round(gain - loss, 2) == 2.93 and abs(fd - (gain - loss)) < 1e-3
    assert round(ll_eta(best_eta), 2) == -65.56 and ll_eta(best_eta) > ll_eta(0.0) + 0.05

    # (c) exact EM from 30 seeded soft starts: local maxima
    fin = []
    for seed in range(30):
        r0 = np.random.default_rng(seed).dirichlet([1, 1], size=N)
        hist, alpha, q, r = bern_em(XB, r0)
        lab = r.argmax(1); lab = lab if lab[0] == 0 else 1 - lab
        fin.append((round(hist[-1], 4), len(hist), "".join(str(k + 1) for k in lab)))
    vals = sorted({f[0] for f in fin}, reverse=True)
    best = [f for f in fin if f[0] == vals[0]]
    print(f"   30 soft starts: {len(vals)} distinct final log-likelihoods from {vals[0]} down to {vals[-1]}; "
          f"{len(best)} runs reach the highest, with clusters {sorted({f[2] for f in best})}; "
          f"median {np.median([f[0] for f in fin]):.2f}; iterations {min(f[1] for f in fin)} to {max(f[1] for f in fin)}")
    assert vals[0] == -64.27 and len(best) == 7 and {f[2] for f in best} == {"11111222222"}
    assert len(vals) == 20 and vals[-1] == -72.3801 and round(float(np.median([f[0] for f in fin])), 2) == -67.04

    # (d) k-means on the same documents (binary term vectors, seeds documents 6 and 7)
    a, its, rss = kmeans_docs(XB, [5, 6])
    print(f"   k-means, seeds documents 6 and 7: clusters {''.join(str(k + 1) for k in a)}, RSS {rss:.4f}, "
          f"stops at assignment step {its}")
    a2, its2, rss2 = kmeans_docs(XB, [0, 6])
    print(f"   k-means, seeds documents 1 and 7: clusters {''.join(str(k + 1) for k in a2)}, RSS {rss2:.4f}, step {its2}")
    best_rss = min((float(sum(((XB[np.array(lab) == k] - XB[np.array(lab) == k].mean(0)) ** 2).sum() for k in (0, 1))), lab)
                   for lab in ([(m >> i) & 1 for i in range(N)] for m in range(1, 2 ** (N - 1))))
    print(f"   lowest RSS over all 1,023 two-way splits: {best_rss[0]:.4f} with labels {''.join(str(k + 1) for k in best_rss[1])}")
    rss56 = float(sum(((XB[i:j] - XB[i:j].mean(0)) ** 2).sum() for i, j in ((0, 5), (5, 11))))
    print(f"   RSS of 1-5 | 6-11: {rss56:.4f}")
    assert "".join(str(k + 1) for k in a) == "11111122211" and its == 2 and round(rss, 4) == 19.6667
    assert "".join(str(k + 1) for k in a2) == "11112222222" and round(rss2, 4) == 19.0714
    assert round(best_rss[0], 4) == 18.8 == round(rss56, 4) and best_rss[1] == [1] * 5 + [0] * 6
    # the first k-means step from seeds 6 and 7: squared distances of documents 10, 11 and 9 to the two seeds
    dd = sqdist(XB, XB[[5, 6]])
    assert dd[9].tolist() == [3, 3] and dd[10].tolist() == [5, 5] and dd[8].tolist() == [3, 1] and dd[0].tolist() == [4, 6]
    assert [int(v) for v in dd[1]] == [5, 5] and [int(v) for v in dd[7]] == [5, 3]
    # documents 2, 3, 4, 5, 10 and 11 are tied between the seeds in the first step (3, 4, 5 at 5, 4, 4)
    assert all(dd[n, 0] == dd[n, 1] for n in (1, 2, 3, 4, 9, 10)) and [int(dd[n, 0]) for n in (2, 3, 4)] == [5, 4, 4]
    assert sorted(n + 1 for n in range(N) if dd[n, 0] == dd[n, 1]) == [2, 3, 4, 5, 10, 11]

    # Worked problems: document 6 in the smoothed run, and AIC for one and two clusters
    assert round(1 - sm[7]["r"][5], 3) == 0.006 and round(sm[7]["q"]["sweet"][1], 3) == 0.600 and round(sm[7]["q"]["sweet"][0], 3) == 0.166
    alpha7, q7 = bern_mstep(XB, np.column_stack([sm[6]["r"], 1 - sm[6]["r"]]), eps=1e-4)
    print(f"   smoothed run, iteration 7: q_chocolate {q7[0][t['chocolate']]:.4f} / {q7[1][t['chocolate']]:.2e}, "
          f"q_sweet {q7[0][t['sweet']]:.4f} / {q7[1][t['sweet']]:.4f}, r_6,2 {1 - sm[7]['r'][5]:.4f}")
    assert round(q7[0][t["chocolate"]], 3) == 0.333 and q7[1][t["chocolate"]] < 1e-3
    assert round(q7[1][t["chocolate"]], 4) == 0.0008                     # "about 8 x 10^-4" in the article
    df = XB.sum(0)
    ll1 = float((df * np.log(df / N) + (N - df) * np.log(1 - df / N)).sum())
    par = lambda K: K * M + K - 1
    aic = {1: -2 * ll1 + 2 * par(1), 2: -2 * ll56 + 2 * par(2)}
    bic = {1: -2 * ll1 + par(1) * math.log(N), 2: -2 * ll56 + par(2) * math.log(N)}
    print(f"   one cluster: log-likelihood {ll1:.4f}; parameters {par(1)} and {par(2)}; "
          f"AIC {aic[1]:.2f} (K = 1) against {aic[2]:.2f} (K = 2); BIC {bic[1]:.2f} against {bic[2]:.2f}")
    assert par(1) == 18 and par(2) == 37 and round(ll1, 2) == -79.69
    assert round(aic[1], 2) == 195.38 and round(aic[2], 2) == 202.54 and round(bic[1], 2) == 202.54 and round(bic[2], 2) == 217.26
    return dict(kmeans=(a, its, rss), best_rss=best_rss, rss56=rss56)


# ---------------------------------------------------------------- Reuters
def reuters_em(X, K, seed, prior=1.0, iters=500, rel=1e-9):
    """Bernoulli mixture by EM with add-one smoothing (a Beta(2, 2) prior on every q), from Dirichlet(1,...,1)
    responsibilities. The objective is the log-posterior; asserts it never decreases."""
    rng = np.random.default_rng(seed)
    r = rng.dirichlet(np.ones(K), size=len(X)); last = -math.inf; hist = []
    for it in range(iters):
        nk = r.sum(0); alpha = nk / nk.sum(); q = (r.T @ X + prior) / (nk[:, None] + 2 * prior)
        lq, l1 = np.log(q), np.log1p(-q)
        lj = np.log(alpha)[None] + X @ (lq - l1).T + l1.sum(1)[None]
        lse = logsumexp(lj); r = np.exp(lj - lse[:, None])
        ll = float(lse.sum()); obj = ll + prior * float((lq + l1).sum())
        assert obj >= last - 1e-9 * abs(obj) if math.isfinite(last) else True, (seed, it, last, obj)
        hist.append(obj)
        if it > 0 and obj - last <= rel * abs(obj):
            break
        last = obj
    return dict(obj=obj, loglik=ll, iters=it + 1, first=hist[0]), r


def part_reuters():
    print("\n== 3. Bernoulli mixture on the six Reuters categories, K = 6, 30 seeds ==")
    import reuters_restarts as RR          # imports reuters_kmeans: builds the vectors (needs the NLTK corpus)
    R = RR.R
    X = (R.X > 0).astype(float); gold = R.gold
    print(f"   {X.shape[0]} stories, {X.shape[1]} terms, {X.mean() * X.shape[1]:.1f} distinct terms per story on average")
    assert X.shape == (7487, 3000) and round(float(X.sum(1).mean()), 1) == 41.8
    here = os.path.dirname(os.path.abspath(__file__))
    runs = []
    for seed in range(30):
        info, r = reuters_em(X, 6, seed)
        a = r.argmax(1)
        info.update(seed=seed, sizes=sorted(np.bincount(a, minlength=6).tolist(), reverse=True),
                    sure=float((r.max(1) > 0.99).mean()), **RR.score(a, gold))
        runs.append(info)
        print(f"   seed {seed:2d}: {info['iters']:3d} iterations, log-likelihood {info['loglik']:.0f}, purity {info['purity']:.3f} "
              f"NMI {info['nmi']:.3f} RI {info['ri']:.3f} ARI {info['ari']:.3f} sizes {info['sizes']} max r > 0.99: {info['sure']:.3f}", flush=True)
    json.dump(dict(N=int(X.shape[0]), K=6, prior=1.0, runs=runs), open(os.path.join(here, "mixture_em.json"), "w"), indent=0)
    report_reuters()


def report_reuters():
    here = os.path.dirname(os.path.abspath(__file__))
    em = json.load(open(os.path.join(here, "mixture_em.json")))["runs"]
    km_all = json.load(open(os.path.join(here, "reuters_restarts.json")))["runs"]["random"]
    km = [km_all[5 * i] for i in range(30)]          # the 30 random-seed runs behind the table in k-means-in-practice.md
    q = lambda vs: [float(np.percentile(vs, p)) for p in (50, 25, 75)]
    print("   median (IQR) over 30 runs:           k-means on TF-IDF        Bernoulli mixture by EM")
    table = {}
    for key in ("purity", "nmi", "ri", "ari", "iters"):
        a, b = q([r_[key] for r_ in km]), q([r_[key] for r_ in em])
        table[key] = (a, b)
        print(f"   {key:7s} {a[0]:8.3f} ({a[1]:.3f} to {a[2]:.3f})   {b[0]:8.3f} ({b[1]:.3f} to {b[2]:.3f})")
    ll = q([r_["loglik"] for r_ in em]); sure = q([r_["sure"] for r_ in em])
    lls = [r_["loglik"] for r_ in em]
    print(f"   EM log-likelihood: median {ll[0]:.0f} (IQR {ll[1]:.0f} to {ll[2]:.0f}), lowest {min(lls):.0f}, highest {max(lls):.0f}, "
          f"{len({round(v) for v in lls})} distinct values")
    print(f"   share of stories with a responsibility above 0.99: median {sure[0]:.3f} (IQR {sure[1]:.3f} to {sure[2]:.3f})")
    rho_rank = lambda x: np.argsort(np.argsort(x)).astype(float)
    rho = float(np.corrcoef(rho_rank(lls), rho_rank([r_["nmi"] for r_ in em]))[0, 1])
    print(f"   Spearman correlation of log-likelihood with NMI over the 30 runs: {rho:.2f}")
    p_rho = None
    try:
        from scipy.stats import spearmanr
        p_rho = float(spearmanr(lls, [r_["nmi"] for r_ in em]).pvalue)
        print(f"   two-sided p-value (scipy): {p_rho:.2f}")
    except ImportError:
        pass
    # the k-means column must be the one already published
    assert [round(v, 3) for v in table["purity"][0]] == [0.784, 0.740, 0.803]
    assert p_rho is None or round(p_rho, 2) == 0.52
    assert [round(v, 3) for v in table["nmi"][0]] == [0.459, 0.401, 0.509]
    assert [round(v, 3) for v in table["ri"][0]] == [0.703, 0.662, 0.737]
    assert [round(v, 3) for v in table["ari"][0]] == [0.305, 0.215, 0.395]
    # the mixture column as published in model-based-clustering.md
    assert [round(v, 3) for v in table["purity"][1]] == [0.773, 0.762, 0.784]
    assert [round(v, 3) for v in table["nmi"][1]] == [0.418, 0.393, 0.440]
    assert [round(v, 3) for v in table["ri"][1]] == [0.772, 0.756, 0.779]
    assert [round(v, 3) for v in table["ari"][1]] == [0.495, 0.435, 0.504]
    assert [round(v, 1) for v in table["iters"][1]] == [114.5, 78.2, 152.8] and round(table["iters"][0][0], 1) == 28.5
    assert [round(v) for v in ll] == [-1057810, -1059255, -1056822] and round(min(lls)) == -1063317 and round(max(lls)) == -1051200
    assert [round(v, 3) for v in sure] == [0.967, 0.965, 0.969] and round(rho, 2) == -0.12 and len({round(v) for v in lls}) == 30
    assert all(r_["iters"] < 500 for r_ in em)          # every run met the stopping rule before the cap
    return table, ll, sure, rho


if __name__ == "__main__":
    part_gaussian()
    part_bernoulli()
    if "--reuters" in sys.argv:
        part_reuters()
    elif os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mixture_em.json")):
        print("\n== 3. Bernoulli mixture on Reuters (stored runs; rerun with --reuters) ==")
        report_reuters()
