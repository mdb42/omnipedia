"""Data and a reference fitter shared by the Generalized Linear Models unit of the statistics collection.
Not run on its own. System Python (pandas for the NHANES loaders in ../applied-statistics; NumPy, SciPy).

Data (no new downloads; the NHANES files are pinned by SHA-256 in ../applied-statistics/statdata.py and
probdata.py and cached in the system temp folder):
- adults(): the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk() (777 with diagnosed diabetes),
  as a dict of NumPy arrays: diabetes (0/1), age (years, top-coded at 80), obese (BMI >= 30), bmi,
  agegrp (0: 18-39, 1: 40-59, 2: 60 and over), sex (1 male, 2 female). The survey weights are ignored:
  the adults are a finite population, as in the other units.
- grouped(): the unit's hand-sized data, diabetes by age group x obesity, six binomial rows:
  dict with agegrp, obese, cases, total (in the order 18-39 not obese, 18-39 obese, 40-59 ..., 60+ obese).

Families use the exponential dispersion form of the unit,
    f(y; theta, phi) = exp{ w [y theta - b(theta)] / phi + c(y, phi / w) },
mean mu = b'(theta), variance phi V(mu) / w. For the binomial, y is the PROPORTION of successes in
m trials and the prior weight is w = m.

fit(X, y, family, link, w=None, offset=None, method='scoring' | 'newton', beta0=None, mu0=None,
    halving=True, tol=1e-12, maxit=100, phi=1.0)
returns a dict: beta, history (list of (beta, loglik) from the start), iterations, loglik, cov
(phi (X' W X)^{-1} at the estimate), mu, eta, W.
"""
import math
import os
import sys

import numpy as np
from scipy.special import expit, gammaln, ndtr, ndtri

HERE = os.path.dirname(os.path.abspath(__file__))
APPLIED = os.path.join(os.path.dirname(HERE), 'applied-statistics')
if APPLIED not in sys.path:
    sys.path.insert(0, APPLIED)

N_ADULTS = 5107
GROUP_LABELS = ['18-39, not obese', '18-39, obese', '40-59, not obese', '40-59, obese',
                '60+, not obese', '60+, obese']
GROUP_CASES = [12, 22, 69, 140, 264, 270]
GROUP_TOTALS = [1040, 640, 860, 697, 1108, 762]


def adults():
    import probdata
    r = probdata.nhanes_risk()
    assert len(r) == N_ADULTS
    out = {k: r[k].to_numpy() for k in ['diabetes', 'age', 'obese', 'bmi', 'agegrp', 'sex']}
    out['diabetes'] = out['diabetes'].astype(int)
    assert int(out['diabetes'].sum()) == 777
    return out


def grouped(a=None):
    a = adults() if a is None else a
    cases, total, ag, ob = [], [], [], []
    for g in range(3):
        for o in range(2):
            sel = (a['agegrp'] == g) & (a['obese'] == o)
            cases.append(int(a['diabetes'][sel].sum()))
            total.append(int(sel.sum()))
            ag.append(g)
            ob.append(o)
    assert cases == GROUP_CASES and total == GROUP_TOTALS, (cases, total)
    return {'agegrp': np.array(ag), 'obese': np.array(ob), 'cases': np.array(cases), 'total': np.array(total)}


# ---------------------------------------------------------------- families: V(mu), V'(mu), log-likelihood

def phi_pdf(x):
    return np.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


FAMILIES = {
    # name: (V, V', canonical link name)
    'normal': (lambda m: np.ones_like(m), lambda m: np.zeros_like(m), 'identity'),
    'poisson': (lambda m: m, lambda m: np.ones_like(m), 'log'),
    'binomial': (lambda m: m * (1 - m), lambda m: 1 - 2 * m, 'logit'),
    'gamma': (lambda m: m * m, lambda m: 2 * m, 'inverse'),
    'inverse_gaussian': (lambda m: m ** 3, lambda m: 3 * m * m, 'inverse_squared'),
}


def loglik(family, y, mu, w, phi=1.0):
    """Full log-likelihood, constants included (binomial: y proportion, w = trials)."""
    y, mu, w = (np.asarray(v, dtype=float) for v in (y, mu, w))
    if family == 'binomial':
        s = w * y
        with np.errstate(divide='ignore', invalid='ignore'):
            t1 = np.where(s > 0, s * np.log(mu), 0.0)
            t2 = np.where(w - s > 0, (w - s) * np.log1p(-mu), 0.0)
        return math.fsum(gammaln(w + 1) - gammaln(s + 1) - gammaln(w - s + 1) + t1 + t2)
    if family == 'poisson':
        return math.fsum(w * (y * np.log(mu) - mu) - gammaln(y + 1))
    if family == 'normal':
        return math.fsum(-0.5 * np.log(2 * math.pi * phi / w) - w * (y - mu) ** 2 / (2 * phi))
    if family == 'gamma':  # shape nu = w / phi
        nu = w / phi
        return math.fsum(nu * np.log(nu * y / mu) - nu * y / mu - np.log(y) - gammaln(nu))
    raise ValueError(family)


# ---------------------------------------------------------------- links: g, g^{-1}, dmu/deta, d2mu/deta2

def _cloglog_inv(e):
    return -np.expm1(-np.exp(e))


LINKS = {
    'identity': (lambda m: m, lambda e: e, lambda e: np.ones_like(e), lambda e: np.zeros_like(e)),
    'log': (np.log, np.exp, np.exp, np.exp),
    'logit': (lambda m: np.log(m / (1 - m)), expit,
              lambda e: expit(e) * expit(-e),
              lambda e: expit(e) * expit(-e) * (1 - 2 * expit(e))),
    'probit': (ndtri, ndtr, phi_pdf,
               lambda e: -e * phi_pdf(e)),
    'cloglog': (lambda m: np.log(-np.log1p(-m)), _cloglog_inv,
                lambda e: np.exp(e - np.exp(e)), lambda e: np.exp(e - np.exp(e)) * (1 - np.exp(e))),
    'inverse': (lambda m: 1 / m, lambda e: 1 / e, lambda e: -1 / e ** 2, lambda e: 2 / e ** 3),
}


def valid_mu(family, mu):
    if family == 'binomial':
        return bool(np.all((mu > 0) & (mu < 1)))
    if family in ('poisson', 'gamma', 'inverse_gaussian'):
        return bool(np.all(mu > 0))
    return bool(np.all(np.isfinite(mu)))


def pieces(X, beta, family, link, w, offset, y, phi=1.0):
    """eta, mu, working weights W, score U, expected information X'WX/phi, observed information."""
    g, ginv, d1, d2 = LINKS[link]
    V, dV, _ = FAMILIES[family]
    eta = offset + X @ beta
    mu = ginv(eta)
    m1, m2 = d1(eta), d2(eta)
    v = V(mu)
    W = w * m1 * m1 / v                         # w / (V g'^2), since g' = 1 / (dmu/deta)
    s = w * m1 / v                              # d ell_i / d eta_i = s (y - mu) / phi
    U = X.T @ (s * (y - mu)) / phi
    info = (X.T * W) @ X / phi
    ds = w * (m2 / v - m1 * m1 * dV(mu) / v ** 2)  # derivative of s in eta
    J = info - (X.T * (ds * (y - mu))) @ X / phi
    return eta, mu, W, U, info, J


def fit(X, y, family, link, w=None, offset=None, method='scoring', beta0=None, mu0=None,
        halving=True, tol=1e-12, maxit=100, phi=1.0, record=True):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape
    w = np.ones(n) if w is None else np.asarray(w, dtype=float)
    offset = np.zeros(n) if offset is None else np.asarray(offset, dtype=float)
    g, ginv, d1, d2 = LINKS[link]
    history = []
    if beta0 is None:
        # start from a mean: one weighted least squares fit of the working response at mu0
        if mu0 is None:
            if family == 'binomial':
                mu0 = (w * y + 0.5) / (w + 1)
            elif family in ('poisson', 'gamma', 'inverse_gaussian'):
                mu0 = y + 0.1
            else:
                mu0 = y.copy()
        mu0 = np.asarray(mu0, dtype=float)
        eta0 = g(mu0)
        m1 = d1(eta0)
        W0 = w * m1 * m1 / FAMILIES[family][0](mu0)
        z0 = eta0 - offset + (y - mu0) / m1
        sw = np.sqrt(W0)
        beta = np.linalg.lstsq(X * sw[:, None], z0 * sw, rcond=None)[0]
    else:
        beta = np.asarray(beta0, dtype=float)
    eta, mu, W, U, info, J = pieces(X, beta, family, link, w, offset, y, phi)
    ll = loglik(family, y, mu, w, phi) if valid_mu(family, mu) else -math.inf
    history.append((beta.copy(), ll))
    halvings = []
    for it in range(1, maxit + 1):
        M = info if method == 'scoring' else J
        step = np.linalg.solve(M, U)
        t = 1.0
        nh = 0
        while True:
            nb = beta + t * step
            e2 = offset + X @ nb
            m2_ = ginv(e2)
            ok = valid_mu(family, m2_)
            nll = loglik(family, y, m2_, w, phi) if ok else -math.inf
            if not halving or (ok and nll >= ll - 1e-12 * abs(ll)) or nh >= 60:
                break
            t /= 2
            nh += 1
        halvings.append(nh)
        delta = np.max(np.abs(nb - beta))
        beta, ll = nb, nll
        eta, mu, W, U, info, J = pieces(X, beta, family, link, w, offset, y, phi)
        history.append((beta.copy(), ll))
        if delta < tol * (1 + np.max(np.abs(beta))):
            break
    cov = phi * np.linalg.inv((X.T * W) @ X)
    return {'beta': beta, 'history': history, 'iterations': len(history) - 1, 'loglik': ll,
            'cov': cov, 'mu': mu, 'eta': eta, 'W': W, 'U': U, 'J': J, 'info': info,
            'halvings': halvings}


def median_iqr(values):
    """Median and quartiles (linear interpolation, numpy default) of a list of floats."""
    a = np.sort(np.asarray(values, dtype=float))
    return float(np.median(a)), float(np.percentile(a, 25)), float(np.percentile(a, 75))
