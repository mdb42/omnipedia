"""Shared survival-analysis functions for the Survival Analysis unit (statistics collection).

NumPy and SciPy only; runs under the system Python or the repository environment.

Conventions (as the unit's notation): observed times y >= 0, event indicators delta (1 = event seen,
0 = censored); distinct event times t_(1) < ... < t_(k); n_j = number with y >= t_(j) (an observation
censored at t_(j) is at risk there); d_j = events at t_(j).

    from survtools import risk_table, km, nelson_aalen, km_ci, km_at, median_bc, logrank
    tab = risk_table(y, delta)            # dict t, n, d (NumPy arrays over the distinct event times)
    S, gw = km(tab)                       # Kaplan-Meier at each t_(j) and Greenwood's sum
                                          #   sum_{l <= j} d_l / (n_l (n_l - d_l))
    H, v_aalen, v_binom = nelson_aalen(tab)
    lo, hi = km_ci(S, gw, kind='loglog')  # 'plain', 'log' or 'loglog'; 95% by default
    s_t, gw_t = km_at(tab, S, gw, t)      # step functions evaluated at times t (right-continuous)
    med, lo, hi = median_bc(tab, S, gw)   # median, Brookmeyer-Crowley interval (plain Greenwood)
    res = logrank(y, delta, group, strata=None, weight='logrank')
        # weight: 'logrank' (1), 'gehan' (n_j), 'peto' (pooled KM S(t-)), ('fh', rho, gamma)
        # returns dict U, V, z, chi2, p, O1, E1 (group 1 observed and expected events)
"""
import math

import numpy as np
from scipy import stats

Z975 = float(stats.norm.ppf(0.975))


def risk_table(y, delta):
    y = np.asarray(y, dtype=float)
    delta = np.asarray(delta, dtype=int)
    t = np.unique(y[delta == 1])
    ys = np.sort(y)
    n = len(y) - np.searchsorted(ys, t, side='left')            # number with y >= t
    ye = np.sort(y[delta == 1])
    d = np.searchsorted(ye, t, side='right') - np.searchsorted(ye, t, side='left')
    return {'t': t, 'n': n.astype(np.int64), 'd': d.astype(np.int64)}


def km(tab):
    n = tab['n'].astype(float)
    d = tab['d'].astype(float)
    S = np.cumprod(1.0 - d / n)
    with np.errstate(divide='ignore'):
        term = np.where(n > d, d / (n * (n - d)), np.inf)
    gw = np.cumsum(term)
    return S, gw


def nelson_aalen(tab):
    n = tab['n'].astype(float)
    d = tab['d'].astype(float)
    H = np.cumsum(d / n)
    v_aalen = np.cumsum(d / n ** 2)
    v_binom = np.cumsum(d * (n - d) / n ** 3)
    return H, v_aalen, v_binom


def km_ci(S, gw, kind='loglog', z=Z975):
    """Pointwise intervals for S(t) from the Kaplan-Meier estimate and Greenwood's sum gw
    (the estimated variance of ln S-hat). 'plain': S +- z S sqrt(gw), clipped to [0, 1];
    'log': S exp(+-z sqrt(gw)), upper end clipped at 1; 'loglog': S^exp(+-z sqrt(gw)/ln S)."""
    S = np.asarray(S, dtype=float)
    gw = np.asarray(gw, dtype=float)
    se = np.sqrt(gw)
    with np.errstate(divide='ignore', invalid='ignore'):
        if kind == 'plain':
            lo, hi = S - z * S * se, S + z * S * se
        elif kind == 'log':
            lo, hi = S * np.exp(-z * se), S * np.exp(z * se)
        elif kind == 'loglog':
            a = z * se / np.log(S)                 # ln S < 0, so a < 0
            lo, hi = S ** np.exp(-a), S ** np.exp(a)
        else:
            raise ValueError(kind)
    return np.clip(lo, 0.0, 1.0), np.clip(hi, 0.0, 1.0)


def km_at(tab, S, gw, times):
    """S-hat(t) and Greenwood's sum at the given times (right-continuous step functions; 1 and 0 before the
    first event time)."""
    idx = np.searchsorted(tab['t'], np.asarray(times, dtype=float), side='right') - 1
    s = np.where(idx >= 0, S[np.maximum(idx, 0)], 1.0)
    g = np.where(idx >= 0, gw[np.maximum(idx, 0)], 0.0)
    return s, g


def km_median(tab, S, p=0.5):
    """inf{t : S-hat(t) <= p} (None if S-hat never reaches p)."""
    k = np.nonzero(S <= p + 1e-12)[0]
    return float(tab['t'][k[0]]) if len(k) else None


def median_bc(tab, S, gw, z=Z975, kind='plain'):
    """Median and the Brookmeyer-Crowley interval: the event times t at which the test of S(t) = 1/2,
    (S-hat(t) - 1/2)^2 <= z^2 Var-hat(S-hat(t)), does not reject, with Greenwood's variance (kind='plain'),
    or the same set from the log-log interval (kind='loglog'). Returns (median, lower, upper); an end that
    the data do not reach is None. The interval runs from the first accepted event time to the first event
    time after the last accepted one (the step function stays at the accepted value until then)."""
    t = tab['t']
    if kind == 'plain':
        ok = (S - 0.5) ** 2 <= z ** 2 * S ** 2 * gw
    else:
        lo, hi = km_ci(S, gw, 'loglog', z)
        ok = (lo <= 0.5) & (hi >= 0.5)
    med = km_median(tab, S)
    idx = np.nonzero(ok)[0]
    if len(idx) == 0:
        return med, None, None
    lower = float(t[idx[0]])
    last = idx[-1]
    upper = float(t[last + 1]) if last + 1 < len(t) else None
    return med, lower, upper


def logrank(y, delta, group, strata=None, weight='logrank'):
    """Two-sample (weighted, optionally stratified) log-rank test of group 1 against group 0.
    U = sum_j w_j (d_1j - n_1j d_j / n_j), V = sum_j w_j^2 n_1j n_0j d_j (n_j - d_j) / (n_j^2 (n_j - 1)),
    z = U / sqrt(V). Strata: U and V are summed over strata, each with its own risk sets and weights."""
    y = np.asarray(y, dtype=float)
    delta = np.asarray(delta, dtype=int)
    group = np.asarray(group, dtype=int)
    if strata is None:
        strata = np.zeros(len(y), dtype=int)
    strata = np.asarray(strata)
    U = V = O1 = E1 = 0.0
    for s in np.unique(strata):
        m = strata == s
        ys, ds, gs = y[m], delta[m], group[m]
        tab = risk_table(ys, ds)
        t, n, d = tab['t'], tab['n'].astype(float), tab['d'].astype(float)
        if len(t) == 0:
            continue
        y1 = np.sort(ys[gs == 1])
        n1 = (len(y1) - np.searchsorted(y1, t, side='left')).astype(float)
        e1 = np.sort(ys[(gs == 1) & (ds == 1)])
        d1 = (np.searchsorted(e1, t, side='right') - np.searchsorted(e1, t, side='left')).astype(float)
        n0 = n - n1
        if weight == 'logrank':
            w = np.ones_like(n)
        elif weight == 'gehan':
            w = n
        else:
            S = np.cumprod(1.0 - d / n)
            Sm = np.concatenate([[1.0], S[:-1]])          # pooled KM just before t_(j)
            if weight == 'peto':
                w = Sm
            elif isinstance(weight, tuple) and weight[0] == 'fh':
                w = Sm ** weight[1] * (1.0 - Sm) ** weight[2]
            else:
                raise ValueError(weight)
        e = n1 * d / n
        with np.errstate(invalid='ignore', divide='ignore'):
            v = np.where(n > 1, n1 * n0 * d * (n - d) / (n ** 2 * (n - 1)), 0.0)
        U += math.fsum(w * (d1 - e))
        V += math.fsum(w ** 2 * v)
        O1 += math.fsum(d1)
        E1 += math.fsum(e)
    z = U / math.sqrt(V) if V > 0 else float('nan')
    return {'U': U, 'V': V, 'z': z, 'chi2': z * z, 'p': float(2 * stats.norm.sf(abs(z))), 'O1': O1, 'E1': E1}
