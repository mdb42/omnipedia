"""Shared pieces for the Bayesian Inference articles markov-chain-monte-carlo and variational-inference.
Not run on its own. System Python (NumPy, SciPy; pandas through the NHANES loaders of ../applied-statistics).

Data (no new downloads; NHANES files pinned by SHA-256 in ../applied-statistics/statdata.py and probdata.py):
- sbp_sample(): 25 NHANES 2017-2018 adults' systolic pressures (mean of the readings, mm Hg), drawn without
  replacement from the 5,247 of statdata.nhanes_sbp() with numpy default_rng(1): the sample of 25 of
  conjugate-priors (mean 128.69), so that the unit's articles share it.
- logistic_data(): the GLM unit's 5,107 adults (glmdata.adults()): design X = [1, age in years, obese], y = diabetes.

Models:
- Normal model with unknown mean mu and precision tau = 1/sigma^2, conjugate normal-gamma prior
  mu | tau ~ normal(mu0, precision kappa0 tau), tau ~ gamma(shape a0, RATE b0). normal_gamma_posterior()
  gives the exact posterior (kappa_n, mu_n, a_n, b_n) and the log evidence; gibbs_normal_gamma() samples it.
- Bayesian logistic regression with independent normal(0, PRIOR_SD) priors on the three coefficients;
  log_post(), map_and_laplace(), rwm_batch() (random-walk Metropolis for many chains at once), grid_moments().

Diagnostics, as defined in Gelman et al. (2013), Bayesian Data Analysis, 3rd ed., Sections 11.4-11.5:
- split_rhat(draws): draws has shape (N, M) (N iterations of M chains, warm-up already removed); each chain is
  split in half, giving m = 2M sequences of length n = N // 2; B, W, var+ = (n-1)/n W + B/n, R = sqrt(var+/W)
  (their eqs. 11.3 and 11.4).
- ess(draws): their eq. 11.8 on the split sequences: variogram V_t, rho_t = 1 - V_t / (2 var+), summed for
  t = 1..T, T the first odd positive integer with rho_{T+1} + rho_{T+2} < 0; ESS = m n / (1 + 2 sum rho_t).
"""
import math
import os
import sys

import numpy as np
from scipy.special import gammaln, digamma

HERE = os.path.dirname(os.path.abspath(__file__))
APPLIED = os.path.join(os.path.dirname(HERE), 'applied-statistics')
for p in (HERE, APPLIED):
    if p not in sys.path:
        sys.path.insert(0, p)

SAMPLE_SEED = 1
SAMPLE_N = 25
# normal-gamma prior: mu0 = 120 mm Hg, kappa0 = 1 (worth one observation), tau ~ gamma(2, rate 800), that is
# sigma^2 inverse gamma (2, 800): in the notation of conjugate-priors nu0 = 4, sigma0^2 = 400
MU0, KAPPA0, A0, B0 = 120.0, 1.0, 2.0, 800.0
PRIOR_SD = 10.0     # logistic regression: each coefficient normal with mean 0 and standard deviation 10


# ---------------------------------------------------------------- data

def sbp_population():
    import statdata
    sbp, _age = statdata.nhanes_sbp()
    assert len(sbp) == 5247
    return np.asarray(sbp, dtype=float)


def sbp_sample(n=SAMPLE_N, seed=SAMPLE_SEED):
    pop = sbp_population()
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(pop), n, replace=False)
    return pop[idx]


def logistic_data():
    import glmdata
    a = glmdata.adults()
    X = np.column_stack([np.ones(len(a['age'])), a['age'].astype(float), a['obese'].astype(float)])
    y = a['diabetes'].astype(float)
    return X, y


# ---------------------------------------------------------------- normal-gamma model

def normal_gamma_posterior(x, mu0=MU0, kappa0=KAPPA0, a0=A0, b0=B0):
    x = np.asarray(x, dtype=float)
    n = len(x)
    xbar = math.fsum(x) / n
    S = math.fsum((x - xbar) ** 2)
    kn = kappa0 + n
    mun = (kappa0 * mu0 + n * xbar) / kn
    an = a0 + n / 2
    bn = b0 + 0.5 * (S + kappa0 * n * (xbar - mu0) ** 2 / kn)
    logev = (gammaln(an) - gammaln(a0) + a0 * math.log(b0) - an * math.log(bn)
             + 0.5 * math.log(kappa0 / kn) - 0.5 * n * math.log(2 * math.pi))
    return dict(n=n, xbar=xbar, S=S, kn=kn, mun=mun, an=an, bn=bn, logev=logev)


def ng_exact_summaries(post):
    """Exact posterior summaries: mu is Student t with 2 a_n df, centre mu_n, scale^2 b_n / (a_n kappa_n)."""
    from scipy import stats
    an, bn, kn, mun = post['an'], post['bn'], post['kn'], post['mun']
    scale = math.sqrt(bn / (an * kn))
    t = stats.t(df=2 * an, loc=mun, scale=scale)
    sd_mu = math.sqrt(bn / (kn * (an - 1)))
    e_tau = an / bn
    sd_tau = math.sqrt(an) / bn
    e_sigma = math.sqrt(bn) * math.exp(gammaln(an - 0.5) - gammaln(an))
    return dict(mean_mu=mun, sd_mu=sd_mu, q025_mu=t.ppf(0.025), q975_mu=t.ppf(0.975),
                e_tau=e_tau, sd_tau=sd_tau, e_sigma=e_sigma)


def ng_log_joint(mu, tau, x, mu0=MU0, kappa0=KAPPA0, a0=A0, b0=B0):
    """ln p(x, mu, tau), vectorized over mu, tau arrays of the same shape."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    xbar = x.mean()
    S = ((x - xbar) ** 2).sum()
    ss = S + n * (xbar - mu) ** 2
    ll = 0.5 * n * np.log(tau) - 0.5 * n * math.log(2 * math.pi) - 0.5 * tau * ss
    lp_mu = 0.5 * np.log(kappa0 * tau) - 0.5 * math.log(2 * math.pi) - 0.5 * kappa0 * tau * (mu - mu0) ** 2
    lp_tau = a0 * math.log(b0) - gammaln(a0) + (a0 - 1) * np.log(tau) - b0 * tau
    return ll + lp_mu + lp_tau


def gibbs_normal_gamma(x, iters, chains, rng, starts, mu0=MU0, kappa0=KAPPA0, a0=A0, b0=B0):
    """Two-block Gibbs sampler; starts: array (chains,) of initial mu. Returns mu, tau arrays (iters, chains).
    Each iteration draws tau | mu, then mu | tau."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    xbar = x.mean()
    S = ((x - xbar) ** 2).sum()
    kn = kappa0 + n
    mun = (kappa0 * mu0 + n * xbar) / kn
    shape = a0 + (n + 1) / 2
    mu = np.array(starts, dtype=float)
    out_mu = np.empty((iters, chains))
    out_tau = np.empty((iters, chains))
    for t in range(iters):
        rate = b0 + 0.5 * (S + n * (xbar - mu) ** 2 + kappa0 * (mu - mu0) ** 2)
        tau = rng.gamma(shape, 1.0 / rate)
        mu = mun + rng.standard_normal(chains) / np.sqrt(kn * tau)
        out_mu[t] = mu
        out_tau[t] = tau
    return out_mu, out_tau


# ---------------------------------------------------------------- logistic regression

def log_post(B, X, y, prior_sd=PRIOR_SD):
    """Log posterior (up to a constant) at coefficient columns B (3 x K); returns length-K array."""
    eta = X @ B
    ll = (y @ eta) - np.logaddexp(0.0, eta).sum(axis=0)
    return ll - 0.5 * (B ** 2).sum(axis=0) / prior_sd ** 2


def map_and_laplace(X, y, prior_sd=PRIOR_SD, tol=1e-12):
    b = np.zeros(X.shape[1])
    for _ in range(100):
        eta = X @ b
        p = 1.0 / (1.0 + np.exp(-eta))
        g = X.T @ (y - p) - b / prior_sd ** 2
        H = -(X.T * (p * (1 - p))) @ X - np.eye(len(b)) / prior_sd ** 2
        step = np.linalg.solve(H, g)
        b = b - step
        if np.max(np.abs(step)) < tol:
            break
    eta = X @ b
    p = 1.0 / (1.0 + np.exp(-eta))
    H = -(X.T * (p * (1 - p))) @ X - np.eye(len(b)) / prior_sd ** 2
    cov = np.linalg.inv(-H)
    return b, cov


def rwm_batch(X, y, starts, prop_chol, iters, normals, uniforms, prior_sd=PRIOR_SD):
    """Random-walk Metropolis for K chains at once.
    starts: (3, K); prop_chol: (3, 3) Cholesky factor of the proposal covariance (shared);
    normals: (iters, 3, K) standard normals; uniforms: (iters, K). Returns draws (iters, 3, K), accept (iters, K)."""
    cur = starts.copy()
    lp = log_post(cur, X, y, prior_sd)
    K = cur.shape[1]
    out = np.empty((iters, 3, K))
    acc = np.zeros((iters, K), dtype=bool)
    for t in range(iters):
        prop = cur + prop_chol @ normals[t]
        lpp = log_post(prop, X, y, prior_sd)
        a = np.log(uniforms[t]) < (lpp - lp)
        cur[:, a] = prop[:, a]
        lp[a] = lpp[a]
        out[t] = cur
        acc[t] = a
    return out, acc


def grid_moments(X, y, bhat, cov, half=6.0, step=0.25, prior_sd=PRIOR_SD, chunk=4000):
    """Posterior means, standard deviations and 2.5%/97.5% quantiles of each coefficient by quadrature on a
    grid z in [-half, half]^3 with spacing `step`, beta = bhat + L z (L the Cholesky factor of cov).
    The Jacobian is constant, so trapezoid-free equal weights are the rectangle rule on that grid."""
    L = np.linalg.cholesky(cov)
    g = np.arange(-half, half + step / 2, step)
    Z = np.array(np.meshgrid(g, g, g, indexing='ij')).reshape(3, -1)
    Bm = bhat[:, None] + L @ Z
    lp = np.empty(Bm.shape[1])
    for s in range(0, Bm.shape[1], chunk):
        lp[s:s + chunk] = log_post(Bm[:, s:s + chunk], X, y, prior_sd)
    w = np.exp(lp - lp.max())
    w /= w.sum()
    mean = Bm @ w
    sd = np.sqrt(((Bm - mean[:, None]) ** 2) @ w)
    q = []
    for j in range(3):
        o = np.argsort(Bm[j])
        cw = np.cumsum(w[o])
        q.append((np.interp(0.025, cw, Bm[j][o]), np.interp(0.975, cw, Bm[j][o])))
    return mean, sd, q, Bm, w


# ---------------------------------------------------------------- diagnostics (BDA3 11.4-11.5)

def _split(draws):
    draws = np.asarray(draws, dtype=float)
    if draws.ndim == 1:
        draws = draws[:, None]
    N, M = draws.shape
    n = N // 2
    return np.concatenate([draws[:n], draws[N - n:]], axis=1)  # (n, 2M)


def _bw(psi):
    n, m = psi.shape
    means = psi.mean(axis=0)
    B = n * ((means - means.mean()) ** 2).sum() / (m - 1)
    W = psi.var(axis=0, ddof=1).mean()
    varplus = (n - 1) / n * W + B / n
    return B, W, varplus


def split_rhat(draws):
    psi = _split(draws)
    B, W, varplus = _bw(psi)
    return math.sqrt(varplus / W)


def ess(draws):
    psi = _split(draws)
    n, m = psi.shape
    _B, _W, varplus = _bw(psi)

    def rho(t):
        d = psi[t:] - psi[:-t]
        V = (d ** 2).sum() / (m * (n - t))
        return 1.0 - V / (2.0 * varplus)

    rhos = [None]  # index 0 unused
    total = 0.0
    T = 1
    # T is the first odd positive integer with rho_{T+1} + rho_{T+2} < 0
    while True:
        while len(rhos) <= T + 2 and len(rhos) < n:
            rhos.append(rho(len(rhos)))
        if T + 2 >= n:
            break
        if rhos[T + 1] + rhos[T + 2] < 0:
            break
        T += 2
    total = math.fsum(rhos[1:T + 1])
    return m * n / (1.0 + 2.0 * total)


def median_iqr(v):
    v = np.sort(np.asarray(v, dtype=float))
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))
