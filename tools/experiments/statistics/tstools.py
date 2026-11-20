"""Shared time-series tools for the Stochastic Processes and Time Series unit (articles
autocorrelation-and-stationarity and arma-models).

NumPy and SciPy only; runs under the system Python (3.13) or the repository's Python (3.11), except
iowa(), which needs pandas (system Python) through ledata/distdata.

    iowa()                      Iowa's 313 weekly death counts 2014-2019 (NCHS 3yf8-kanr): dict with
                                year, week, allc, cancer (MMWR weeks; 2014 has 53)
    harmonic_design(t)          columns 1, (t - 156)/P, cos/sin(2 pi h t / P), h = 1..3, P = 365.25/7,
                                the trend and cycle of overdispersion-and-quasi-likelihood (t = 0..312)
    acvf(x, H), acf(x, H)       sample autocovariances (divisor n, about the mean) and autocorrelations
    box_pierce(r, n, H), ljung_box(r, n, H)
    arma_psi(phi, theta, N)     causal MA(infinity) weights psi_0..psi_{N-1}
    arma_acvf(phi, theta, s2, H) autocovariances gamma(0..H) of a causal ARMA (psi weights summed to
                                machine precision)
    durbin_levinson(g)          coefficients phi_{n,j}, prediction variances v_n and PACF from gamma(0..m)
    pacf_to_coef(r)             AR coefficients from partial autocorrelations in (-1, 1) (a stationary AR)
    RegArma                     regression with ARMA errors: exact Gaussian likelihood (sigma^2 and beta
                                profiled out), fit by Nelder-Mead over transformed PACFs, forecasts
"""
import math
import os
import sys

import numpy as np
from scipy import linalg, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
P_YEAR = 365.25 / 7


def iowa():
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
    import distdata as dd
    w = dd.weekly_deaths()
    io = w[w.state == 'Iowa']
    out = {'year': io.year.to_numpy().astype(int), 'week': io.week.to_numpy().astype(int),
           'allc': io.allcause.to_numpy().astype(float), 'cancer': io.cancer.to_numpy().astype(float)}
    assert len(out['allc']) == 313 and list(np.bincount(out['year'] - 2014)) == [53, 52, 52, 52, 52, 52]
    return out


def harmonic_design(t, K=3, P=P_YEAR, center=156.0):
    t = np.asarray(t, float)
    cols = [np.ones_like(t), (t - center) / P]
    for h in range(1, K + 1):
        cols += [np.cos(2 * np.pi * h * t / P), np.sin(2 * np.pi * h * t / P)]
    return np.column_stack(cols)


def acvf(x, H):
    x = np.asarray(x, float)
    d = x - x.mean()
    n = len(x)
    return np.array([np.dot(d[:n - h], d[h:]) / n for h in range(H + 1)])


def acf(x, H):
    g = acvf(x, H)
    return g / g[0]


def box_pierce(r, n, H):
    """r = acf array with r[0] = 1."""
    return n * math.fsum(float(r[h]) ** 2 for h in range(1, H + 1))


def ljung_box(r, n, H):
    return n * (n + 2) * math.fsum(float(r[h]) ** 2 / (n - h) for h in range(1, H + 1))


def arma_psi(phi, theta, N):
    """psi_0..psi_{N-1}: impulse response of theta(B)/phi(B) (scipy.signal.lfilter)."""
    from scipy.signal import lfilter
    imp = np.zeros(N)
    imp[0] = 1.0
    return lfilter(np.r_[1.0, np.asarray(theta, float)], np.r_[1.0, -np.asarray(phi, float)], imp)


def arma_acvf(phi, theta, s2, H):
    """gamma(0..H) of the causal ARMA phi(B)X = theta(B)Z, Var Z = s2, by summing psi weights until
    they are negligible (the AR part must be causal)."""
    roots = np.roots(np.r_[-np.array(phi, float)[::-1], 1.0]) if len(phi) else np.zeros(0)
    if len(roots):
        assert np.all(np.abs(roots) > 1.0), 'AR part not causal'
        rmin = float(np.min(np.abs(roots)))
        N = int(min(400000, max(2000, 40 / math.log(rmin) + H + 50)))
    else:
        N = len(theta) + H + 2
    psi = arma_psi(phi, theta, N + H + 1)
    return np.array([s2 * float(np.dot(psi[:N], psi[h:N + h])) for h in range(H + 1)])


def durbin_levinson(g):
    """g = gamma(0..m). Returns (Phi, v, alpha): Phi[n] = [phi_{n,1}, ..., phi_{n,n}] for n = 1..m,
    v[n] = E(X_{n+1} - P_n X_{n+1})^2 for n = 0..m, alpha[h] = phi_{h,h} (PACF), alpha[0] = 1."""
    m = len(g) - 1
    v = [float(g[0])]
    Phi = {0: np.zeros(0)}
    alpha = [1.0]
    for n in range(1, m + 1):
        prev = Phi[n - 1]
        a = (g[n] - math.fsum(float(prev[j - 1] * g[n - j]) for j in range(1, n))) / v[n - 1]
        cur = np.empty(n)
        for j in range(1, n):
            cur[j - 1] = prev[j - 1] - a * prev[n - j - 1]
        cur[n - 1] = a
        Phi[n] = cur
        v.append(v[n - 1] * (1 - a * a))
        alpha.append(a)
    return Phi, np.array(v), np.array(alpha)


def pacf_to_coef(r):
    """Stationary AR coefficients phi_1..phi_p from partial autocorrelations r_1..r_p in (-1, 1)."""
    cur = np.zeros(0)
    for k, a in enumerate(r, start=1):
        new = np.empty(k)
        for j in range(1, k):
            new[j - 1] = cur[j - 1] - a * cur[k - j - 1]
        new[k - 1] = a
        cur = new
    return cur


class RegArma:
    """y = X beta + e, e a causal invertible Gaussian ARMA(p, q) with innovation variance s2.
    Exact likelihood: e ~ N(0, s2 R(phi, theta)). beta (GLS) and s2 are profiled out."""

    def __init__(self, y, X, p, q):
        self.y = np.asarray(y, float)
        self.X = np.asarray(X, float)
        self.n = len(y)
        self.p, self.q = p, q

    def unpack(self, u):
        p, q = self.p, self.q
        phi = pacf_to_coef(np.tanh(u[:p])) if p else np.zeros(0)
        theta = -pacf_to_coef(np.tanh(u[p:p + q])) if q else np.zeros(0)
        return phi, theta

    def profile(self, phi, theta):
        n = self.n
        R = linalg.toeplitz(arma_acvf(phi, theta, 1.0, n - 1))
        c = linalg.cho_factor(R, lower=True)
        Ri_X = linalg.cho_solve(c, self.X)
        Ri_y = linalg.cho_solve(c, self.y)
        beta = np.linalg.solve(self.X.T @ Ri_X, self.X.T @ Ri_y)
        e = self.y - self.X @ beta
        s2 = float(e @ linalg.cho_solve(c, e)) / n
        logdet = 2.0 * math.fsum(np.log(np.diag(c[0])))
        m2ll = n * math.log(2 * math.pi * s2) + logdet + n
        return m2ll, beta, s2, R

    def fit(self, starts=None, n_random=12, seed=0, min_root=1.01):
        """Nelder-Mead from three fixed starts (0, +0.5, -0.5 in the transformed coordinates) plus n_random
        seeded starts uniform on (-2, 2); keeps the best. self.start_values holds every start's -2 ln L.
        Only parameters whose AR and MA polynomial roots all have modulus >= min_root are searched (a margin
        from the unit circle; min_root=1.0 removes it)."""
        k = self.p + self.q
        self.start_values = []
        if k == 0:
            m2ll, beta, s2, R = self.profile(np.zeros(0), np.zeros(0))
            self.phi, self.theta = np.zeros(0), np.zeros(0)
        else:
            best = None
            if starts is None:
                rng = np.random.default_rng(seed)
                starts = [np.zeros(k), np.full(k, 0.5), np.full(k, -0.5)] + \
                    [rng.uniform(-2, 2, k) for _ in range(n_random)]
            def f(u):
                # |partial autocorrelation| <= tanh(4) = 0.99933: keeps the psi sums short; an
                # ill-conditioned covariance matrix scores +inf
                try:
                    ph, th = self.unpack(np.clip(u, -4, 4))
                    for poly in (np.r_[-ph[::-1], 1.0], np.r_[th[::-1], 1.0]):
                        rts = np.roots(poly) if len(poly) > 1 else np.zeros(0)
                        if len(rts) and np.min(np.abs(rts)) < min_root:
                            return np.inf
                    return self.profile(ph, th)[0]
                except (np.linalg.LinAlgError, ValueError, AssertionError):
                    return np.inf

            for u0 in starts:
                r = optimize.minimize(f, u0, method='Nelder-Mead',
                                      options={'xatol': 1e-6, 'fatol': 1e-8, 'maxiter': 20000, 'maxfev': 20000})
                self.start_values.append(float(r.fun))
                if best is None or r.fun < best.fun:
                    best = r
            self.phi, self.theta = self.unpack(np.clip(best.x, -4, 4))
            m2ll, beta, s2, R = self.profile(self.phi, self.theta)
        self.m2ll, self.beta, self.s2, self.R = m2ll, beta, s2, R
        self.npar = self.X.shape[1] + self.p + self.q + 1
        K = self.npar
        self.aic = m2ll + 2 * K
        self.aicc = self.aic + 2 * K * (K + 1) / (self.n - K - 1)
        return self

    def innovations(self):
        """Standardized one-step prediction errors of the fitted errors e (exact, from the Cholesky
        factor of R): L^{-1} e / sqrt(s2), uncorrelated N(0, 1) under the model."""
        e = self.y - self.X @ self.beta
        L = linalg.cholesky(self.R, lower=True)
        return linalg.solve_triangular(L, e, lower=True) / math.sqrt(self.s2)

    def forecast(self, Xf, include_beta=True):
        """Forecasts of y at rows Xf following the n observed times (horizons 1..m), with standard
        deviations: the error part from the Gaussian conditional distribution given all n errors,
        plus (include_beta) the variance of the GLS estimate of beta, with the ARMA parameters fixed."""
        n, m = self.n, Xf.shape[0]
        g = self.s2 * arma_acvf(self.phi, self.theta, 1.0, n + m - 1)
        G = linalg.toeplitz(g)
        Gtt, Gft, Gff = G[:n, :n], G[n:, :n], G[n:, n:]
        c = linalg.cho_factor(Gtt, lower=True)
        e = self.y - self.X @ self.beta
        A = linalg.cho_solve(c, Gft.T).T             # Gft Gtt^{-1}
        mean = Xf @ self.beta + A @ e
        V = Gff - A @ Gft.T
        if include_beta:
            Cb = np.linalg.inv(self.X.T @ linalg.cho_solve(c, self.X))
            D = Xf - A @ self.X
            V = V + D @ Cb @ D.T
        return mean, np.sqrt(np.diag(V)), V

    def one_step(self, yfull, Xfull):
        """One-step-ahead predictions of yfull[t] for t = n..N-1 from y_1..y_{t-1}, with beta, phi,
        theta, s2 fixed at the fitted values: the exact Gaussian conditional mean and standard deviation
        of each error given all earlier errors (Cholesky factor of the N x N covariance)."""
        N = len(yfull)
        g = self.s2 * arma_acvf(self.phi, self.theta, 1.0, N - 1)
        L = linalg.cholesky(linalg.toeplitz(g), lower=True)
        e = np.asarray(yfull, float) - Xfull @ self.beta
        u = linalg.solve_triangular(L, e, lower=True)
        idx = np.arange(self.n, N)
        d = np.diag(L)[idx]
        pred = yfull[idx] - d * u[idx]
        return pred, d

