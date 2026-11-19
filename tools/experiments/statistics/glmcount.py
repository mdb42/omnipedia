"""Fitting helpers for three articles of the Generalized Linear Models unit (writer B):
deviance-and-inference-for-glms, poisson-regression, overdispersion-and-quasi-likelihood.

System Python (NumPy, SciPy). Notation follows the unit: prior weights w, variance function V,
working weights W, dispersion phi, deviance D = 2 phi [l(y; y) - l(mu-hat; y)].

Families (canonical links unless said):
- 'binomial': y is the proportion of successes in w trials (w = 1 for 0/1 data), logit link.
- 'poisson': counts, log link, optional offset.
- negbin(k): negative binomial with mean mu and shape k (variance mu + mu^2/k), log link
  (not canonical); fitted for fixed k by Fisher scoring, and jointly with k by nb_fit().

fit(X, y, family, w=None, offset=None) returns a dict with beta, mu, eta, cov (the inverse expected
information with phi = 1), loglik, deviance, pearson, iterations and converged. A fit that has not
converged after maxit iterations (as under separation) is returned with converged=False.
"""
import math

import numpy as np
from scipy import optimize, special, stats


# ---- families ---------------------------------------------------------------------------------

def _xlogy(x, y):
    """x ln y with 0 ln 0 = 0."""
    return special.xlogy(x, y)


class Binomial:
    name = 'binomial'

    @staticmethod
    def linkinv(eta):
        return special.expit(eta)

    @staticmethod
    def dmu_deta(mu):
        return mu * (1 - mu)

    @staticmethod
    def V(mu):
        return mu * (1 - mu)

    @staticmethod
    def unit_deviance(y, mu):
        """d(y; mu) for a proportion y, per trial."""
        return 2 * (_xlogy(y, y) - _xlogy(y, mu) + _xlogy(1 - y, 1 - y) - _xlogy(1 - y, 1 - mu))

    @staticmethod
    def loglik(y, mu, w):
        """Log-likelihood including the binomial coefficients (w = number of trials)."""
        s = np.rint(y * w)
        lc = special.gammaln(w + 1) - special.gammaln(s + 1) - special.gammaln(w - s + 1)
        return float(math.fsum(lc + _xlogy(s, mu) + _xlogy(w - s, 1 - mu)))

    @staticmethod
    def start(y, w):
        return np.log((y * w + 0.5) / (w - y * w + 0.5))


class Poisson:
    name = 'poisson'

    @staticmethod
    def linkinv(eta):
        return np.exp(eta)

    @staticmethod
    def dmu_deta(mu):
        return mu

    @staticmethod
    def V(mu):
        return mu

    @staticmethod
    def unit_deviance(y, mu):
        return 2 * (_xlogy(y, y) - _xlogy(y, mu) - (y - mu))

    @staticmethod
    def loglik(y, mu, w):
        return float(math.fsum(w * (_xlogy(y, mu) - mu - special.gammaln(y + 1))))

    @staticmethod
    def start(y, w):
        return np.log(y + 0.5)


class NegBin:
    """Negative binomial with shape k, log link."""
    name = 'negbin'

    def __init__(self, k):
        self.k = float(k)

    @staticmethod
    def linkinv(eta):
        return np.exp(eta)

    @staticmethod
    def dmu_deta(mu):
        return mu

    def V(self, mu):
        return mu + mu * mu / self.k

    def unit_deviance(self, y, mu):
        k = self.k
        return 2 * (_xlogy(y, y / mu) - (y + k) * np.log((y + k) / (mu + k)))

    def loglik(self, y, mu, w):
        k = self.k
        t = (special.gammaln(y + k) - special.gammaln(k) - special.gammaln(y + 1)
             + k * np.log(k / (k + mu)) + _xlogy(y, mu / (k + mu)))
        return float(math.fsum(w * t))

    @staticmethod
    def start(y, w):
        return np.log(y + 0.5)


FAMILIES = {'binomial': Binomial(), 'poisson': Poisson()}


def family_of(f):
    return FAMILIES[f] if isinstance(f, str) else f


# ---- iteratively reweighted least squares (Fisher scoring) --------------------------------

def fit(X, y, family, w=None, offset=None, maxit=100, tol=1e-12, beta0=None):
    fam = family_of(family)
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    n, p = X.shape
    w = np.ones(n) if w is None else np.asarray(w, float)
    o = np.zeros(n) if offset is None else np.asarray(offset, float)
    if beta0 is None:
        eta = fam.start(y, w)
        mu = fam.linkinv(eta)
    else:
        eta = o + X @ beta0
        mu = fam.linkinv(eta)
    dev_old = math.inf
    converged = False
    beta = np.zeros(p) if beta0 is None else np.asarray(beta0, float)
    for it in range(1, maxit + 1):
        d = fam.dmu_deta(mu)
        W = w * d * d / fam.V(mu)
        z = (eta - o) + (y - mu) / d
        XtW = X.T * W
        beta = np.linalg.solve(XtW @ X, XtW @ z)
        eta = o + X @ beta
        mu = fam.linkinv(eta)
        dev = float(math.fsum(w * fam.unit_deviance(y, mu)))
        if abs(dev - dev_old) <= tol * (abs(dev) + 0.1):
            converged = True
            break
        dev_old = dev
    d = fam.dmu_deta(mu)
    with np.errstate(divide='ignore', invalid='ignore'):     # fitted probabilities of 0 under separation
        W = w * d * d / fam.V(mu)
        info = (X.T * W) @ X
        cov = np.linalg.inv(info)
        pearson = float(math.fsum(w * (y - mu) ** 2 / fam.V(mu)))
    return dict(beta=beta, mu=mu, eta=eta, W=W, info=info, cov=cov, se=np.sqrt(np.diag(cov)),
                loglik=fam.loglik(y, mu, w), deviance=dev, pearson=pearson, iterations=it,
                converged=converged, n=n, p=p)


def score_stat(X0, X1, y, family, w=None, offset=None):
    """Score statistic for the extra columns of X1 (which contains the columns of X0), evaluated
    at the fit of the smaller model, with phi = 1: U^T I^{-1} U."""
    fam = family_of(family)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    f0 = fit(X0, y, fam, w=w, offset=offset)
    mu = f0['mu']
    d = fam.dmu_deta(mu)
    U = X1.T @ (w * d / fam.V(mu) * (y - mu))
    I = (X1.T * f0['W']) @ X1
    return float(U @ np.linalg.solve(I, U))


# ---- negative binomial with unknown shape ------------------------------------------------------

def nb_profile_k(y, mu, w=None):
    """MLE of the shape k for fixed means mu: root of the profile score in k."""
    y = np.asarray(y, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)

    def U(lk):
        k = math.exp(lk)
        s = special.digamma(y + k) - special.digamma(k) + np.log(k / (k + mu)) + 1 - (y + k) / (k + mu)
        return float(math.fsum(w * s))
    lo, hi = math.log(1e-3), math.log(1e9)
    if U(hi) > 0:
        return math.inf
    return math.exp(optimize.brentq(U, lo, hi, xtol=1e-14, rtol=1e-14))


def nb_fit(X, y, offset=None, maxit=200, tol=1e-12):
    """Joint MLE of beta and k: alternate scoring in beta for fixed k and the profile root in k."""
    p0 = fit(X, y, 'poisson', offset=offset)
    k = nb_profile_k(y, p0['mu'])
    beta = p0['beta']
    ll_old = -math.inf
    if math.isinf(k):                     # no overdispersion: the profile in k rises to the Poisson limit
        p0['k'] = k
        p0['outer_iterations'] = 0
        return p0
    for it in range(1, maxit + 1):
        f = fit(X, y, NegBin(k), offset=offset, beta0=beta)
        beta = f['beta']
        k = nb_profile_k(y, f['mu'])
        if math.isinf(k):
            p0['k'] = k
            p0['outer_iterations'] = it
            return p0
        f = fit(X, y, NegBin(k), offset=offset, beta0=beta)
        if abs(f['loglik'] - ll_old) < tol * abs(f['loglik']):
            break
        ll_old = f['loglik']
    f['k'] = k
    f['outer_iterations'] = it
    return f


# ---- separation in binary regression -------------------------------------------------------

def separated(X, y):
    """True when some nonzero b has s_i x_i^T b >= 0 for all i (s_i = 2y_i - 1), so that the
    logistic MLE does not exist (X of full column rank assumed). Linear program: maximize
    sum_i s_i x_i^T b subject to s_i x_i^T b >= 0 and -1 <= b_j <= 1; the optimum is positive
    exactly when such a b exists (a b with s_i x_i^T b >= 0 for all i and Xb != 0 has a positive
    sum, and the box only rescales it)."""
    X = np.asarray(X, float)
    s = 2 * np.asarray(y, float) - 1
    A = s[:, None] * X
    res = optimize.linprog(-A.sum(axis=0), A_ub=-A, b_ub=np.zeros(len(s)),
                           bounds=[(-1, 1)] * X.shape[1], method='highs')
    assert res.status == 0, res.message
    return -res.fun > 1e-9, res.x


def firth_logistic(X, y, maxit=200, tol=1e-12):
    """Firth's (1993) penalized maximum likelihood for 0/1 logistic regression: maximize
    l(beta) + (1/2) ln det I(beta). Modified score X^T (y - mu + h (1/2 - mu)), h the leverages."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    beta = np.zeros(X.shape[1])

    def pen(b):
        mu = special.expit(X @ b)
        W = mu * (1 - mu)
        sign, ld = np.linalg.slogdet((X.T * W) @ X)
        return float(math.fsum(_xlogy(y, mu) + _xlogy(1 - y, 1 - mu))) + 0.5 * ld
    for it in range(1, maxit + 1):
        mu = special.expit(X @ beta)
        W = mu * (1 - mu)
        info = (X.T * W) @ X
        inv = np.linalg.inv(info)
        h = np.einsum('ij,jk,ik->i', X * np.sqrt(W)[:, None], inv, X * np.sqrt(W)[:, None])
        U = X.T @ (y - mu + h * (0.5 - mu))
        step = inv @ U
        lp = pen(beta)
        t = 1.0
        while pen(beta + t * step) < lp - 1e-12 and t > 1e-8:
            t /= 2
        beta = beta + t * step
        if np.max(np.abs(t * step)) < tol:
            break
    mu = special.expit(X @ beta)
    W = mu * (1 - mu)
    cov = np.linalg.inv((X.T * W) @ X)
    return dict(beta=beta, cov=cov, se=np.sqrt(np.diag(cov)), iterations=it, penloglik=pen(beta))


# ---- small helpers ------------------------------------------------------------------------------

def chi2_sf(x, df):
    return float(stats.chi2.sf(x, df))


def norm_sf2(z):
    return float(2 * stats.norm.sf(abs(z)))


def median_iqr(values):
    """Median and quartiles of a list (NumPy's default linear interpolation)."""
    v = np.sort(np.asarray(values, float))
    return float(np.median(v)), float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))
