"""Fitting the Cox proportional hazards model and parametric survival models, written for the Survival
Analysis unit of the statistics collection (cox-proportional-hazards-model, parametric-survival-models).

NumPy only; runs under the system Python and the repository environment alike.

Cox model, h(t | x) = h0(t) exp(x' beta). Data: stop times `time`, event indicators `event` (1 = event,
0 = censored), covariates `X` (n x p), optional entry times `start` (an observation is at risk at t when
start < t <= time; default: at risk from time 0), optional `strata` (separate baselines).
Convention for ties between an event and a censoring at the same time: the censored observation is at
risk at that time (the unit's convention).

    fit = cox_fit(time, event, X, ties='efron')     # ties: 'breslow', 'efron', 'exact' (Cox's discrete)
    fit['beta'], fit['se'], fit['loglik'], fit['loglik0'], fit['score_test'], fit['lr'], fit['wald']
    ll, U, I = cox_loglik(beta, time, event, X, ties)   # log partial likelihood, score, information
    t, dH = breslow_baseline(beta, time, event, X)       # jumps of the Breslow cumulative baseline hazard
    res = schoenfeld(beta, time, event, X, ties)         # event times and Schoenfeld residuals
    zph = ph_score_test(beta, time, event, X, ties, g)   # score test of beta(t) = beta + theta g(t)

Parametric (no covariates unless stated): exponential and Weibull with right censoring,
    weibull_fit(y, d) -> dict(k=shape, lam=scale rate: S(t) = exp(-(lam t)^k), loglik, cov of (log k, log lam))
"""
import math

import numpy as np


def _as2d(X):
    X = np.asarray(X, dtype=float)
    return X.reshape(-1, 1) if X.ndim == 1 else X


def _event_groups(time, event, start, strata):
    """Yield (risk mask, death mask) for each distinct event time within each stratum, in time order."""
    time = np.asarray(time, dtype=float)
    event = np.asarray(event).astype(bool)
    n = len(time)
    start = np.full(n, -np.inf) if start is None else np.asarray(start, dtype=float)
    strata = np.zeros(n, dtype=int) if strata is None else np.asarray(strata)
    for s in np.unique(strata):
        ins = strata == s
        for t in np.unique(time[event & ins]):
            risk = ins & (start < t) & (time >= t)
            dead = ins & event & (time == t)
            yield risk, dead


def _esp_derivs(r, x, dmax):
    """Elementary symmetric polynomials e_0..e_dmax of the risk scores r (length m), with gradients and
    Hessians in beta, where r_i = exp(x_i' beta). Returns arrays B[d], G[d] (p), Hh[d] (p x p).
    Recursion e_d(1..j) = e_d(1..j-1) + r_j e_{d-1}(1..j-1) (Gail, Lubin and Rubinstein, 1981).
    The scores are rescaled by their mean first (e_d scales by c^d), so that nothing overflows."""
    m, p = x.shape
    xx = x[:, :, None] * x[:, None, :]
    # prefix values: b[j] = e_k(first j scores), j = 0..m; for k = 0, b = 1, g = 0, h = 0
    b = np.ones(m + 1)
    g = np.zeros((m + 1, p))
    h = np.zeros((m + 1, p, p))
    B, G, Hh = [1.0], [np.zeros(p)], [np.zeros((p, p))]
    for _ in range(dmax):
        # e_k(1..j) = sum_{i <= j} r_i e_{k-1}(1..i-1), and the same for the derivatives
        tb = r * b[:-1]
        tg = r[:, None] * (g[:-1] + x * b[:-1, None])
        th = r[:, None, None] * (h[:-1] + x[:, :, None] * g[:-1, None, :] + g[:-1, :, None] * x[:, None, :]
                                 + xx * b[:-1, None, None])
        b = np.concatenate([[0.0], np.cumsum(tb)])
        g = np.concatenate([np.zeros((1, p)), np.cumsum(tg, axis=0)])
        h = np.concatenate([np.zeros((1, p, p)), np.cumsum(th, axis=0)])
        B.append(b[-1])
        G.append(g[-1])
        Hh.append(h[-1])
    return np.array(B), np.array(G), np.array(Hh)


def cox_loglik(beta, time, event, X, ties='efron', start=None, strata=None, weights_offset=None):
    """Log partial likelihood, score vector and observed information at beta."""
    X = _as2d(X)
    beta = np.atleast_1d(np.asarray(beta, dtype=float))
    p = X.shape[1]
    eta = X @ beta
    if weights_offset is not None:
        eta = eta + weights_offset
    ll = 0.0
    U = np.zeros(p)
    I = np.zeros((p, p))
    for risk, dead in _event_groups(time, event, start, strata):
        d = int(dead.sum())
        xr, er = X[risk], eta[risk]
        c = er.max()
        r = np.exp(er - c)                          # scaled risk scores (the scale cancels)
        xd = X[dead]
        sx = xd.sum(axis=0)
        ll += float(eta[dead].sum())
        U += sx
        if ties == 'breslow' or d == 1:
            S0 = r.sum()
            S1 = r @ xr
            S2 = (xr * r[:, None]).T @ xr
            m = S1 / S0
            ll -= d * (math.log(S0) + c)
            U -= d * m
            I += d * (S2 / S0 - np.outer(m, m))
        elif ties == 'efron':
            rd = np.exp(eta[dead] - c)
            S0, S1, S2 = r.sum(), r @ xr, (xr * r[:, None]).T @ xr
            D0, D1, D2 = rd.sum(), rd @ xd, (xd * rd[:, None]).T @ xd
            for k in range(d):
                f = k / d
                a0, a1, a2 = S0 - f * D0, S1 - f * D1, S2 - f * D2
                m = a1 / a0
                ll -= math.log(a0) + c
                U -= m
                I += a2 / a0 - np.outer(m, m)
        elif ties == 'exact':
            c2 = math.log(float(r.mean()))           # rescale the scores to mean 1
            r = r / math.exp(c2)
            c += c2
            B, G, Hh = _esp_derivs(r, xr, d)
            e, g, h = B[d], G[d], Hh[d]
            ll -= math.log(e) + d * c
            U -= g / e
            I += h / e - np.outer(g, g) / e ** 2
        else:
            raise ValueError(ties)
    return ll, U, I


def cox_fit(time, event, X, ties='efron', start=None, strata=None, beta0=None, max_iter=60, tol=1e-11,
            max_beta=40.0):
    """Newton-Raphson for the partial likelihood, with step halving. Returns a dict."""
    X = _as2d(X)
    p = X.shape[1]
    beta = np.zeros(p) if beta0 is None else np.array(beta0, dtype=float)
    ll0, U0, I0 = cox_loglik(np.zeros(p), time, event, X, ties, start, strata)
    ll, U, I = cox_loglik(beta, time, event, X, ties, start, strata)
    it = 0
    diverged = False
    for it in range(1, max_iter + 1):
        if np.linalg.cond(I) > 1e12 or np.max(np.abs(beta)) > max_beta:
            diverged = True                        # the maximum is at infinity (monotone likelihood)
            break
        step = np.linalg.solve(I, U)
        new = beta + step
        llnew, Unew, Inew = cox_loglik(new, time, event, X, ties, start, strata)
        halves = 0
        while llnew < ll - 1e-12 and halves < 30:
            step /= 2
            new = beta + step
            llnew, Unew, Inew = cox_loglik(new, time, event, X, ties, start, strata)
            halves += 1
        done = abs(llnew - ll) < tol * (1 + abs(ll)) and np.max(np.abs(step)) < 1e-8
        beta, ll, U, I = new, llnew, Unew, Inew
        if done:
            break
    score = float(U0 @ np.linalg.solve(I0, U0))
    if diverged:
        return dict(beta=beta, diverged=True, loglik=ll, loglik0=ll0, U0=U0, I0=I0, info=I, iterations=it,
                    score_test=score)
    cov = np.linalg.inv(I)
    se = np.sqrt(np.diag(cov))
    return dict(beta=beta, se=se, cov=cov, loglik=ll, loglik0=ll0, U0=U0, I0=I0, info=I, iterations=it,
                diverged=False,
                score_test=score, lr=2 * (ll - ll0), wald=float(beta @ np.linalg.solve(cov, beta)),
                n=len(np.asarray(time)), events=int(np.asarray(event).sum()))


def breslow_baseline(beta, time, event, X, start=None, ties='breslow'):
    """Distinct event times and the jumps of the cumulative baseline hazard at x = 0:
    dH0(t) = d(t) / sum_{risk set} exp(x' beta) (Breslow), or Efron's version for ties."""
    X = _as2d(X)
    eta = X @ np.atleast_1d(beta)
    times, jumps = [], []
    t_all = np.asarray(time, dtype=float)
    for risk, dead in _event_groups(time, event, start, None):
        t = t_all[dead][0]
        d = int(dead.sum())
        S0 = float(np.exp(eta[risk]).sum())
        if ties == 'efron' and d > 1:
            D0 = float(np.exp(eta[dead]).sum())
            jumps.append(sum(1.0 / (S0 - k / d * D0) for k in range(d)))
        else:
            jumps.append(d / S0)
        times.append(t)
    return np.array(times), np.array(jumps)


def schoenfeld(beta, time, event, X, ties='breslow', start=None):
    """Schoenfeld residuals x_i - xbar(t_i) for every event (Efron: the mean averaged over the d drawings).
    Returns (event times, residual matrix (events x p))."""
    X = _as2d(X)
    eta = X @ np.atleast_1d(beta)
    t_all = np.asarray(time, dtype=float)
    ts, rs = [], []
    for risk, dead in _event_groups(time, event, start, None):
        xr, r = X[risk], np.exp(eta[risk] - eta[risk].max())
        d = int(dead.sum())
        if ties == 'efron' and d > 1:
            rd = np.exp(eta[dead] - eta[risk].max())
            xd = X[dead]
            ms = [((r @ xr) - k / d * (rd @ xd)) / (r.sum() - k / d * rd.sum()) for k in range(d)]
            m = np.mean(ms, axis=0)
        else:
            m = (r @ xr) / r.sum()
        for x in X[dead]:
            ts.append(t_all[dead][0])
            rs.append(x - m)
    return np.array(ts), np.array(rs)


def ph_score_test(beta, time, event, X, g_of_t, ties='breslow', start=None):
    """Score test of theta = 0 in the model with coefficients beta + theta * g(t) (one theta per covariate),
    at (beta_hat, 0). Exact score and information of the extended model, with beta profiled (the efficient
    score). g_of_t: function of the event time. Returns (global chi-squared, df, per-covariate chi-squared)."""
    X = _as2d(X)
    p = X.shape[1]
    eta = X @ np.atleast_1d(beta)
    Ub = np.zeros(p)
    Ut = np.zeros(p)
    I = np.zeros((2 * p, 2 * p))
    for risk, dead in _event_groups(time, event, start, None):
        t = np.asarray(time, dtype=float)[dead][0]
        gt = g_of_t(t)
        d = int(dead.sum())
        xr = X[risk]
        r = np.exp(eta[risk] - eta[risk].max())
        z = np.hstack([xr, gt * xr])               # covariates of the extended model at time t
        zd = np.hstack([X[dead], gt * X[dead]])
        if ties == 'efron' and d > 1:
            rd = np.exp(eta[dead] - eta[risk].max())
            mats = [(r.sum() - k / d * rd.sum(), r @ z - k / d * (rd @ zd),
                     (z * r[:, None]).T @ z - k / d * (zd * rd[:, None]).T @ zd) for k in range(d)]
        else:
            mats = [(r.sum(), r @ z, (z * r[:, None]).T @ z)] * d
        u = zd.sum(axis=0)
        for a0, a1, a2 in mats:
            m = a1 / a0
            u = u - m
            I += a2 / a0 - np.outer(m, m)
        Ub += u[:p]
        Ut += u[p:]
    Ibb, Ibt, Itt = I[:p, :p], I[:p, p:], I[p:, p:]
    V = Itt - Ibt.T @ np.linalg.solve(Ibb, Ibt)
    glob = float(Ut @ np.linalg.solve(V, Ut))
    single = [float(Ut[j] ** 2 / V[j, j]) for j in range(p)]
    return glob, p, single, Ub


def km(time, event):
    """Kaplan-Meier: distinct event times and S just after each."""
    time = np.asarray(time, dtype=float)
    event = np.asarray(event).astype(bool)
    ts = np.unique(time[event])
    s = 1.0
    out = []
    for t in ts:
        n = int((time >= t).sum())
        d = int((event & (time == t)).sum())
        s *= 1 - d / n
        out.append(s)
    return ts, np.array(out)


def km_median(time, event):
    """Smallest event time at which the Kaplan-Meier estimate is at most 1/2 (nan if never)."""
    ts, s = km(time, event)
    idx = np.nonzero(s <= 0.5 + 1e-12)[0]
    return float(ts[idx[0]]) if len(idx) else float('nan')


# ---------------------------------------------------------------- parametric models

def exponential_fit(y, d):
    """MLE of the rate: events over total time at risk."""
    y = np.asarray(y, dtype=float)
    d = np.asarray(d, dtype=float)
    D, T = float(d.sum()), math.fsum(y.tolist())
    return dict(lam=D / T, D=D, T=T, loglik=D * math.log(D / T) - D)


def weibull_profile(k, y, d):
    """For shape k, the MLE of lam^k is D / sum y^k; returns (profile log-likelihood, lam)."""
    y = np.asarray(y, dtype=float)
    d = np.asarray(d, dtype=float)
    D = d.sum()
    sk = float(np.sum(y ** k))
    rho = D / sk                                       # rho = lam^k
    ll = D * math.log(k) + D * math.log(rho) + (k - 1) * float(d @ np.log(y)) - D
    return ll, rho ** (1 / k)


def weibull_fit(y, d):
    """Weibull S(t) = exp(-(lam t)^k), h(t) = k lam^k t^(k-1), right-censored MLE via the profile in k.
    The profile score in k: D/k + sum d log y - D sum y^k log y / sum y^k = 0 (unique root)."""
    y = np.asarray(y, dtype=float)
    d = np.asarray(d, dtype=float)
    D = d.sum()
    ly = np.log(y)
    sdl = float(d @ ly)

    def score(k):
        w = y ** k
        return D / k + sdl - D * float(w @ ly) / float(w.sum())

    lo, hi = 1e-3, 1.0
    while score(hi) > 0:
        hi *= 2
    for _ in range(200):
        if hi - lo < 1e-13 * hi:
            break
        mid = (lo + hi) / 2
        if score(mid) > 0:
            lo = mid
        else:
            hi = mid
    k = (lo + hi) / 2
    ll, lam = weibull_profile(k, y, d)
    # observed information in (log k, log lam) by exact second derivatives
    a, b = math.log(k), math.log(lam)
    H = _weibull_hessian(a, b, y, d)
    cov = np.linalg.inv(-H)
    return dict(k=k, lam=lam, loglik=ll, cov_loglog=cov, D=D)


def weibull_loglik(a, b, y, d):
    """log-likelihood in a = log k, b = log lam."""
    k, lam = math.exp(a), math.exp(b)
    z = (lam * y) ** k
    return float(d @ (a + k * b + (k - 1) * np.log(y)) - z.sum())


def _weibull_hessian(a, b, y, d):
    k = math.exp(a)
    lz = k * (b + np.log(y))                           # log z, z = (lam y)^k
    z = np.exp(lz)
    D = d.sum()
    # l = D a + D k b + (k-1) sum d log y - sum z ;  dz/da = z lz, dz/db = k z
    # d2l/da2 = D k b + k sum d log y - sum z lz (1 + lz)   [since d(k b)/da = k b]
    laa = k * (D * b + float(d @ np.log(y))) - float(np.sum(z * lz * (1 + lz)))
    lab = D * k - float(np.sum(k * z * (1 + lz)))
    lbb = -float(np.sum(k * k * z))
    return np.array([[laa, lab], [lab, lbb]])
