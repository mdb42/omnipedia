"""Figures for the library article variational-inference.

normal-gamma.svg: the exact posterior of the mean mu and standard deviation sigma = tau^(-1/2) for the 25 NHANES
systolic pressures (normal-gamma prior of mcmc_vi_core), and the mean-field approximation q(mu) q(tau) at the
fixed point of coordinate ascent; contours of each density at the levels holding 50% and 90% of its probability.
two-directions.svg: an equal mixture of two unit normals at -3 and 3, the normal that minimizes D(q || p)
(started on the right) and the normal that minimizes D(p || q).

Run with the system Python (matplotlib, SciPy; pandas for the NHANES loader):
    python tools/figures/variational-inference.py
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats, optimize

from wikifig import C, new, save

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'))
import mcmc_vi_core as mc  # noqa: E402

SLUG = 'variational-inference'

# ---------------------------------------------------------------- normal-gamma
x = mc.sbp_sample()
post = mc.normal_gamma_posterior(x)
kn, mun, an, bn = post['kn'], post['mun'], post['an'], post['bn']
alpha = an + 0.5
beta = bn * alpha / an
lam = kn * an / bn
mu = np.linspace(mun - 17, mun + 17, 401)
sig = np.linspace(12, 30, 401)
M, Sg = np.meshgrid(mu, sig)
T = Sg ** -2.0
jac = 2 * Sg ** -3.0          # density of sigma from the density of tau
p = np.exp(mc.ng_log_joint(M, T, x) - post['logev']) * jac
q = stats.norm.pdf(M, mun, 1 / math.sqrt(lam)) * stats.gamma.pdf(T, alpha, scale=1 / beta) * jac


def levels(d, probs):
    flat = np.sort(d.ravel())[::-1]
    cum = np.cumsum(flat)
    cum /= cum[-1]
    return sorted(float(flat[np.searchsorted(cum, pr)]) for pr in probs)


fig, ax = new(width=6.4, height=4.0)
ax.contour(M, Sg, p, levels=levels(p, [0.5, 0.9]), colors=C.series[0], linewidths=2)
ax.contour(M, Sg, q, levels=levels(q, [0.5, 0.9]), colors=C.series[1], linewidths=1.6, linestyles='--')
ax.annotate('exact posterior (solid)', (mun + 4.0, 28.6), color=C.series[0], fontsize=11)
ax.annotate('mean-field q (dashed)', (mun + 4.0, 27.3), color=C.series[1], fontsize=11)
ax.set_xlabel('mean μ (mm Hg)')
ax.set_ylabel('standard deviation σ (mm Hg)')
ax.set_title('50% and 90% contours for the 25 adults')
save(fig, SLUG, 'normal-gamma.svg')

# ---------------------------------------------------------------- two directions
grid = np.linspace(-30, 30, 600001)
dg = grid[1] - grid[0]
logpt = np.logaddexp(stats.norm.logpdf(grid, -3, 1), stats.norm.logpdf(grid, 3, 1)) - math.log(2)


def kl_rev(par):
    m_, ls = par
    s_ = math.exp(ls)
    qq = stats.norm.pdf(grid, m_, s_)
    return float((qq * (stats.norm.logpdf(grid, m_, s_) - logpt)).sum() * dg)


r = optimize.minimize(kl_rev, [4.0, 0.0], method='Nelder-Mead', options=dict(xatol=1e-9, fatol=1e-13))
m_r, s_r = r.x[0], math.exp(r.x[1])
t = np.linspace(-8, 8, 801)
fig, ax = new(width=6.4, height=3.4)
ax.plot(t, np.exp(np.logaddexp(stats.norm.logpdf(t, -3, 1), stats.norm.logpdf(t, 3, 1)) - math.log(2)),
        color=C.series[0], label='target p')
ax.plot(t, stats.norm.pdf(t, m_r, s_r), color=C.series[1], linestyle='--', label='minimizes D(q || p)')
ax.plot(t, stats.norm.pdf(t, 0, math.sqrt(10)), color=C.series[2], linestyle=':', label='minimizes D(p || q)')
ax.annotate('target p', (-7.9, 0.37), color=C.series[0], fontsize=11)
ax.annotate('D(q || p): one mode', (3.7, 0.33), color=C.series[1], fontsize=11)
ax.annotate('D(p || q): covers both', (-7.9, 0.33), color=C.series[2], fontsize=11)
ax.set_xlabel('t')
ax.set_ylabel('density')
ax.set_ylim(0, 0.42)
save(fig, SLUG, 'two-directions.svg')
