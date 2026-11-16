"""Worked numbers for the natural evolution strategies article.

Article: natural-evolution-strategies. Complements nes.py.

Part A. The search gradient in one dimension. Minimize f(z) = z^2 with z ~ N(mu, sigma^2), so
  J(mu, sigma) = E f = mu^2 + sigma^2 and the exact gradient is (2 mu, 2 sigma). At
  (mu, sigma) = (1, 0.5), estimate it from lambda = 10 samples with the log-likelihood trick,
  (1/lambda) sum f(z_k) grad log pi(z_k), grad log pi = (s / sigma, (s^2 - 1) / sigma),
  s = (z - mu) / sigma; and with the batch mean of f subtracted as a baseline. 100,000 repeats
  (np.random.default_rng(1)): mean and standard deviation of each component. Also the Fisher
  matrix diag(1/sigma^2, 2/sigma^2) estimated from the same scores, and the natural gradient
  F^-1 grad J = (2 mu sigma^2, sigma^3).
Part B. Plain against natural search gradients in one dimension (in the spirit of Wierstra et
  al. 2014, Fig. 1). Minimize z^2 from (mu, sigma) = (1, 1), lambda = 10, NES utilities (the
  best sample gets the largest), 30 seeds, 1,000 iterations, learning rate eta = 0.1 for both:
    plain:   mu += eta sum u_k s_k / sigma,     sigma += eta sum u_k (s_k^2 - 1) / sigma
    natural: mu += eta sigma sum u_k s_k,       sigma += eta (sigma / 2) sum u_k (s_k^2 - 1)
  A plain run fails if sigma becomes <= 0. Reported: failures, the iteration at which
  mu^2 + sigma^2 <= 1e-8, and the final values. The (mu, sigma) path of seed 0 is returned by
  path_1d for the figure.
Part C. Variance of OpenAI-style gradient estimates. F(theta) = -|theta|^2 in d = 10 at
  theta = (1, 0, ..., 0), sigma = 0.1, 20 evaluations per estimate. The gradient of the
  smoothed objective E F(theta + sigma eps) is -2 theta exactly. Estimators:
    plain:       (1 / (20 sigma)) sum_{i<=20} F(theta + sigma eps_i) eps_i
    baseline:    the same with F(theta) subtracted from every F_i (F(theta) assumed known)
    antithetic:  (1 / (2 * 10 sigma)) sum_{p<=10} (F(theta + sigma eps_p) - F(theta - sigma eps_p)) eps_p
  100,000 estimates each (np.random.default_rng(3)): mean squared error |g_hat - g|^2 and mean
  cosine between g_hat and g; analytic values for the per-sample terms are printed alongside.

Run: python tools/experiments/evolution/nes_worked.py   (under a minute)
"""
import math

import numpy as np


def utilities(lam):
    raw = np.maximum(0, math.log(lam / 2 + 1) - np.log(np.arange(1, lam + 1)))
    return raw / raw.sum() - 1 / lam


def part_a():
    rng = np.random.default_rng(1)
    mu, sigma, lam, reps = 1.0, 0.5, 10, 100_000
    s = rng.standard_normal((reps, lam))
    z = mu + sigma * s
    f = z * z
    gm = s / sigma
    gs = (s * s - 1) / sigma
    est = np.stack([(f * gm).mean(1), (f * gs).mean(1)], 1)
    fb = f - f.mean(1, keepdims=True)
    estb = np.stack([(fb * gm).mean(1), (fb * gs).mean(1)], 1)
    print(f"A. f = z^2 at mu = {mu}, sigma = {sigma}: exact gradient of J = ({2 * mu}, {2 * sigma})")
    for name, e in (("raw f", est), ("f minus batch mean", estb)):
        print(f"   {name:20s} mean ({e[:, 0].mean():.3f}, {e[:, 1].mean():.3f}), sd ({e[:, 0].std():.3f}, {e[:, 1].std():.3f})")
    F = np.array([[np.mean(gm * gm), np.mean(gm * gs)], [np.mean(gm * gs), np.mean(gs * gs)]])
    print(f"   Fisher estimate [[{F[0, 0]:.3f}, {F[0, 1]:.3f}], [{F[1, 0]:.3f}, {F[1, 1]:.3f}]]; exact diag "
          f"({1 / sigma ** 2:.3f}, {2 / sigma ** 2:.3f})")
    print(f"   natural gradient F^-1 grad J = ({2 * mu * sigma ** 2:.4f}, {sigma ** 3:.4f})")
    # one concrete batch, for a worked line
    s1 = np.random.default_rng(7).standard_normal(lam)
    z1 = mu + sigma * s1
    f1 = z1 * z1
    print("   one batch (seed 7): s =", " ".join(f"{v:+.3f}" for v in s1))
    print("                       f =", " ".join(f"{v:.3f}" for v in f1))
    g = ((f1 * s1 / sigma).mean(), (f1 * (s1 * s1 - 1) / sigma).mean())
    print(f"   estimate = ({g[0]:.3f}, {g[1]:.3f})")


def run_1d(seed, natural, eta=0.1, iters=1000, lam=10, keep_path=False):
    rng = np.random.default_rng(seed)
    u = utilities(lam)
    mu, sigma = 1.0, 1.0
    path = [(mu, sigma)]
    hit = None
    for t in range(1, iters + 1):
        s = rng.standard_normal(lam)
        z = mu + sigma * s
        order = np.argsort(z * z, kind="stable")
        uk = np.empty(lam)
        uk[order] = u
        gm = np.sum(uk * s)
        gs = np.sum(uk * (s * s - 1))
        if natural:
            mu, sigma = mu + eta * sigma * gm, sigma + eta * sigma / 2 * gs
        else:
            mu, sigma = mu + eta * gm / sigma, sigma + eta * gs / sigma
        if keep_path:
            path.append((mu, sigma))
        if sigma <= 0:
            return {"fail": t, "path": path, "mu": mu, "sigma": sigma, "hit": None}
        if hit is None and mu * mu + sigma * sigma <= 1e-8:
            hit = t
    return {"fail": None, "path": path, "mu": mu, "sigma": sigma, "hit": hit}


def path_1d(natural, seed=0, iters=200):
    return np.array(run_1d(seed, natural, iters=iters, keep_path=True)["path"])


def part_b():
    print("\nB. Minimize z^2 from (1, 1), lambda = 10, eta = 0.1, 30 seeds, 1,000 iterations")
    for name, nat in (("plain", False), ("natural", True)):
        rs = [run_1d(s, nat) for s in range(30)]
        fails = [r["fail"] for r in rs if r["fail"] is not None]
        hits = [r["hit"] for r in rs if r["hit"] is not None]
        line = f"   {name:8s} sigma <= 0 in {len(fails)}/30 runs"
        if fails:
            line += f" (iterations: median {np.median(fails):.0f}, range {min(fails)} to {max(fails)})"
        line += f"; reached mu^2 + sigma^2 <= 1e-8 in {len(hits)}/30"
        if hits:
            line += f", median iteration {np.median(hits):.0f} [{np.percentile(hits, 25):.0f}, {np.percentile(hits, 75):.0f}]"
        ok = [r for r in rs if r["fail"] is None]
        if ok:
            v = [math.log10(r["mu"] ** 2 + r["sigma"] ** 2) for r in ok]
            line += f"; final log10(mu^2 + sigma^2) median {np.median(v):.1f}"
        print(line)
    p = path_1d(False)
    q = path_1d(True)
    print("   seed 0 plain, first 6 (mu, sigma):", " ".join(f"({a:.3f}, {b:.3f})" for a, b in p[:6]))
    print("   seed 0 natural, first 6 (mu, sigma):", " ".join(f"({a:.3f}, {b:.3f})" for a, b in q[:6]))


def part_c():
    rng = np.random.default_rng(3)
    d, sigma, reps = 10, 0.1, 100_000
    theta = np.zeros(d)
    theta[0] = 1.0
    g = -2 * theta

    def F(x):
        return -np.sum(x * x, axis=-1)

    eps = rng.standard_normal((reps, 20, d))
    Fi = F(theta + sigma * eps)
    plain = (Fi[:, :, None] * eps).sum(1) / (20 * sigma)
    base = ((Fi - F(theta))[:, :, None] * eps).sum(1) / (20 * sigma)
    e2 = rng.standard_normal((reps, 10, d))
    anti = ((F(theta + sigma * e2) - F(theta - sigma * e2))[:, :, None] * e2).sum(1) / (2 * 10 * sigma)
    print(f"\nC. d = {d}, |theta| = 1, sigma = {sigma}, 20 evaluations per estimate; true gradient -2 theta, |g| = 2")
    for name, e in (("plain", plain), ("baseline F(theta)", base), ("antithetic, 10 pairs", anti)):
        mse = np.mean(np.sum((e - g) ** 2, axis=1))
        cos = np.mean((e @ g) / (np.linalg.norm(e, axis=1) * np.linalg.norm(g)))
        bias = np.linalg.norm(e.mean(0) - g)
        print(f"   {name:22s} mean squared error {mse:9.2f}, mean cosine {cos:.3f}, |bias| {bias:.3f}")
    # Analytic pieces (see the article). For a quadratic F the antithetic difference is exactly
    # 2 sigma (g . eps), so its error is that of (g . eps) eps, whose mean squared error is
    # (d + 1) |g|^2 per pair. In the plain estimator the term F(theta) eps / sigma alone has
    # mean squared length d F(theta)^2 / sigma^2 per sample.
    print(f"   analytic: plain, term F(theta) eps / sigma alone: d F^2 / sigma^2 / 20 = {d * 1 / sigma ** 2 / 20:.1f}; "
          f"antithetic exactly (d + 1) |g|^2 / 10 = {(d + 1) * 4 / 10:.1f}")


def reference_pass():
    """Numbers and identities added to the article by the reference pass."""
    print('\n== Reference pass (Nov 2026)')
    # utilities for lambda = 10: numerators ln 6 - ln k, their sum, zero total
    lam = 10
    raw = np.maximum(0, math.log(lam / 2 + 1) - np.log(np.arange(1, lam + 1)))
    u = utilities(lam)
    print("   numerators:", " ".join(f"{v:.3f}" for v in raw), f"sum {raw.sum():.3f}")
    assert [f"{v:.3f}" for v in raw[:5]] == ["1.792", "1.099", "0.693", "0.405", "0.182"]
    assert np.all(raw[5:] == 0) and f"{raw.sum():.3f}" == "4.171" and abs(u.sum()) < 1e-12
    assert [f"{v:.3f}" for v in u[:6]] == ["0.330", "0.163", "0.066", "-0.003", "-0.056", "-0.100"]
    # the batch-mean baseline scales the expected estimate by exactly (lambda - 1) / lambda
    rng = np.random.default_rng(11)
    mu, sigma, reps = 1.0, 0.5, 400_000
    s = rng.standard_normal((reps, lam))
    f = (mu + sigma * s) ** 2
    fb = f - f.mean(1, keepdims=True)
    e = np.array([(fb * s / sigma).mean(), (fb * (s * s - 1) / sigma).mean()])
    print(f"   baseline estimate mean ({e[0]:.3f}, {e[1]:.3f}); (1 - 1/lambda) (2, 1) = (1.8, 0.9)")
    assert abs(e[0] - 1.8) < 0.01 and abs(e[1] - 0.9) < 0.02
    # KL divergence between N(mu, sigma^2) and N(mu + dmu, sigma^2) is dmu^2 / (2 sigma^2):
    # closed form against numerical integration, for the two cases of the figure
    for sg, want in ((1.0, "0.02"), (0.1, "2.00")):
        z = np.linspace(1.0 - 12 * sg, 1.0 + 12 * sg, 400_001)
        p = np.exp(-(z - 1.0) ** 2 / (2 * sg * sg)) / (sg * math.sqrt(2 * math.pi))
        dlog = ((z - 1.2) ** 2 - (z - 1.0) ** 2) / (2 * sg * sg)
        y = p * dlog
        kl = float(np.sum((y[1:] + y[:-1]) / 2) * (z[1] - z[0]))
        assert abs(kl - 0.2 ** 2 / (2 * sg * sg)) < 1e-6 and f"{kl:.2f}" == want, (sg, kl)
    # natural gradient at (1, 0.5) from a Fisher matrix estimated from scores (not the closed form):
    # F^-1 (2 mu, 2 sigma) should be close to (2 mu sigma^2, sigma^3) = (0.5, 0.125)
    sc = rng.standard_normal(2_000_000)
    G = np.stack([sc / 0.5, (sc * sc - 1) / 0.5])
    Fhat = G @ G.T / sc.size
    nat = np.linalg.solve(Fhat, np.array([2.0, 1.0]))
    print(f"   natural gradient from the estimated Fisher matrix: ({nat[0]:.3f}, {nat[1]:.3f}); exact (0.5, 0.125)")
    assert abs(nat[0] - 0.5) < 0.01 and abs(nat[1] - 0.125) < 0.005
    # xNES matrix order. Column convention of the article: Sigma = sigma^2 B B^T, z = mu + sigma B s,
    # sigma <- sigma exp(eta/2 grad_sigma), B <- B exp(eta/2 grad_B). Its new covariance must equal the
    # first-order form (1 - U eta) Sigma + eta sum u_k (z_k - mu)(z_k - mu)^T up to O(eta^2). The mixed
    # form printed in Wierstra et al. (2014, Algorithm 5), Sigma = sigma^2 B^T B, z = mu + sigma B^T s with
    # the same right multiplication, misses it at O(eta); left multiplication repairs that convention.
    def expm_sym(S):
        w_, V = np.linalg.eigh((S + S.T) / 2)
        return (V * np.exp(w_)) @ V.T

    rx = np.random.default_rng(21)
    dd, lam_x = 3, 7
    B = rx.standard_normal((dd, dd))
    B = B / abs(np.linalg.det(B)) ** (1 / dd)
    sig = 0.7
    S = rx.standard_normal((lam_x, dd))
    ux = utilities(lam_x)
    U = ux.sum()
    GM = sum(ux[k] * (np.outer(S[k], S[k]) - np.eye(dd)) for k in range(lam_x))
    gs = np.trace(GM) / dd
    GB = GM - gs * np.eye(dd)
    assert abs(abs(np.linalg.det(B)) - 1) < 1e-12 and abs(np.trace(GB)) < 1e-12

    def errors(eta):
        s_new = sig * math.exp(eta / 2 * gs)
        E = expm_sym(eta / 2 * GB)
        out = {}
        # column convention, right multiplication (the article)
        Zc = sig * S @ B.T                                  # rows are z_k - mu = sigma B s_k
        first = (1 - U * eta) * sig ** 2 * B @ B.T + eta * sum(ux[k] * np.outer(Zc[k], Zc[k]) for k in range(lam_x))
        Bn = B @ E
        out["column, right"] = np.linalg.norm(s_new ** 2 * Bn @ Bn.T - first)
        # transposed convention: z_k - mu = sigma B^T s_k, Sigma = sigma^2 B^T B
        Zr = sig * S @ B
        first_r = (1 - U * eta) * sig ** 2 * B.T @ B + eta * sum(ux[k] * np.outer(Zr[k], Zr[k]) for k in range(lam_x))
        Bn = B @ E
        out["transposed, right"] = np.linalg.norm(s_new ** 2 * Bn.T @ Bn - first_r)
        Bn = E @ B
        out["transposed, left"] = np.linalg.norm(s_new ** 2 * Bn.T @ Bn - first_r)
        return out

    e1, e2 = errors(1e-3), errors(1e-4)
    for name in e1:
        print(f"   xNES {name:18s}: error of the first-order form {e1[name]:.2e} at eta = 1e-3, {e2[name]:.2e} at 1e-4 "
              f"(ratio {e1[name] / e2[name]:.0f})")
    # O(eta^2): ten times smaller eta, a hundred times smaller error; O(eta): ten times smaller
    assert 80 < e1["column, right"] / e2["column, right"] < 120
    assert 80 < e1["transposed, left"] / e2["transposed, left"] < 120
    assert 8 < e1["transposed, right"] / e2["transposed, right"] < 12
    assert e2["transposed, right"] > 100 * e2["column, right"]
    # E[(g.eps)^2 |eps|^2] = (d + 2) |g|^2 and the error (d + 1) |g|^2 of (g.eps) eps, d = 10, |g| = 2
    d = 10
    gvec = np.zeros(d)
    gvec[0] = -2.0
    eps = np.random.default_rng(12).standard_normal((1_000_000, d))
    ge = eps @ gvec
    m4 = np.mean(ge ** 2 * np.sum(eps ** 2, axis=1))
    mse = np.mean(np.sum((ge[:, None] * eps - gvec) ** 2, axis=1))
    print(f"   E[(g.eps)^2 |eps|^2] = {m4:.2f} (exact {(d + 2) * 4}); error of (g.eps) eps = {mse:.2f} (exact {(d + 1) * 4})")
    assert abs(m4 - (d + 2) * 4) < 0.5 and abs(mse - (d + 1) * 4) < 0.5
    # the F(theta) eps / sigma term (F(theta) = -1, sigma = 0.1): mean squared length per sample, by Monte Carlo
    term = np.mean(np.sum((-1.0 * eps / 0.1) ** 2, axis=1))
    print(f"   |F(theta) eps / sigma|^2 per sample = {term:.1f} (exact 1000); over 20 samples {term / 20:.1f}")
    assert abs(term - 1000) < 5
    print("   all reference-pass checks passed")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    reference_pass()
