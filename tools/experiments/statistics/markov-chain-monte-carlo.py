"""Numbers for the library article markov-chain-monte-carlo (Bayesian Inference unit, statistics collection).

System Python (NumPy, SciPy; pandas for the NHANES loaders). About 12 to 15 minutes, almost all of it the
step-size study (section 5). Writes data/markov-chain-monte-carlo.json for tools/figures/markov-chain-monte-carlo.py.
Every number the article shows is recomputed here and checked against the page (pagecheck.Page).

Seeds: numpy default_rng(s) for s = 1..30 in every seeded section (the seed is the run number); the NHANES sample
of 25 adults is drawn with default_rng(1) (mcmc_vi_core.sbp_sample, the sample of conjugate-priors).

Sections
1. Exact Metropolis-Hastings on three states (Worked problem 1), detailed balance and stationarity in fractions.
2. A systematic-scan Gibbs sampler on two binary variables: invariant but not reversible; the random scan is.
3. The normal model with unknown mean and precision on 25 NHANES adults: exact normal-gamma posterior,
   two-block Gibbs sampler, 30 seeds of 4 chains, against the exact answer.
4. Gibbs on a bivariate normal with correlation 0.9: the chain of x is autoregressive with coefficient 0.81;
   the estimated effective sample size against the exact one, 30 seeds.
5. Bayesian logistic regression of diabetes on age and obesity (5,107 adults): mode, Laplace approximation, grid
   quadrature; random-walk Metropolis with proposal c^2 times the Laplace covariance, eight values of c and three
   isotropic proposals, 30 seeds of 4 chains each.
6. Warm-up: four chains started far out, split R-hat on early and late iterations, 30 seeds.
7. Worked problem on split R-hat by hand.
"""
import json
import math
import os
import sys
import time
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcmc_vi_core as mc  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402


def stats_norm_cdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))

T0 = time.time()
DRAFT = '--draft' in sys.argv
page = Page('markov-chain-monte-carlo', allow_missing=DRAFT)
SEEDS = range(1, 31)
RESULTS = {}


def mi(v):
    return mc.median_iqr(v)


# =============================================================== 1. three states
print('1. Metropolis-Hastings on three states')
pi = [F(1, 6), F(2, 6), F(3, 6)]
S3 = range(3)
P = [[F(0)] * 3 for _ in S3]
for i in S3:
    for j in S3:
        if i != j:
            P[i][j] = F(1, 2) * min(F(1), pi[j] / pi[i])
    P[i][i] = 1 - sum(P[i][j] for j in S3 if j != i)
for i in S3:
    for j in S3:
        assert pi[i] * P[i][j] == pi[j] * P[j][i]
for j in S3:
    assert sum(pi[i] * P[i][j] for i in S3) == pi[j]
# shown entries
page.show('P(1,2)', P[0][1], 3, section='Worked problems')
assert P[0][1] == F(1, 2) and P[0][2] == F(1, 2) and P[0][0] == 0
assert P[1][0] == F(1, 4) and P[1][2] == F(1, 2) and P[1][1] == F(1, 4)
assert P[2][0] == F(1, 6) and P[2][1] == F(1, 3) and P[2][2] == F(1, 2)
acc_rate = sum(pi[i] * (1 - P[i][i]) for i in S3)
assert acc_rate == F(1, 6) * 1 + F(2, 6) * F(3, 4) + F(3, 6) * F(1, 2)
assert acc_rate == F(2, 3)
page.ctx('overall move rate', '2/3') if hasattr(page, 'ctx') else page.text('overall move rate', '2/3', section='Worked problems')
# two steps from state 1
P2 = [[sum(P[i][k] * P[k][j] for k in S3) for j in S3] for i in S3]
assert P2[0] == [F(5, 24), F(7, 24), F(1, 2)]
# distance to pi after n steps from state 1, total variation
row = [F(1), F(0), F(0)]
tv = []
for n in range(1, 11):
    row = [sum(row[k] * P[k][j] for k in S3) for j in S3]
    tv.append(sum(abs(row[j] - pi[j]) for j in S3) / 2)
page.show('tv after 1', tv[0], 3, section='Worked problems')
page.show('tv after 2', tv[1], 3, section='Worked problems')
assert all(tv[k] == F(1, 6) * F(1, 4) ** k for k in range(10))   # tv_n = (1/6)(1/4)^(n-1)
# eigenvalues 1, -1/4 and 0: check with exact left eigenvectors
for lam, vec in ((F(-1, 4), [F(1), F(-1), F(0)]), (F(0), [F(-1), F(-2), F(3)])):
    assert [sum(vec[i] * P[i][j] for i in S3) for j in S3] == [lam * v for v in vec]
detP = (P[0][0] * (P[1][1] * P[2][2] - P[1][2] * P[2][1]) - P[0][1] * (P[1][0] * P[2][2] - P[1][2] * P[2][0])
        + P[0][2] * (P[1][0] * P[2][1] - P[1][1] * P[2][0]))
assert detP == 0 and sum(P[i][i] for i in S3) == 1 + F(-1, 4) + 0
evals = [1.0, -0.25, 0.0]
RESULTS['three_state_eigs'] = evals

# =============================================================== 2. systematic vs random scan
print('2. Systematic-scan Gibbs on two binary variables')
joint = {(0, 0): F(4, 10), (0, 1): F(1, 10), (1, 0): F(2, 10), (1, 1): F(3, 10)}
states = list(joint)


def cond1(a, b):  # P(z1 = a | z2 = b)
    return joint[(a, b)] / (joint[(0, b)] + joint[(1, b)])


def cond2(a, b):  # P(z2 = b | z1 = a)
    return joint[(a, b)] / (joint[(a, 0)] + joint[(a, 1)])


def K1(s, t):  # update z1
    return cond1(t[0], s[1]) if t[1] == s[1] else F(0)


def K2(s, t):
    return cond2(t[0], t[1]) if t[0] == s[0] else F(0)


def compose(A, B):
    return lambda s, t: sum(A(s, u) * B(u, t) for u in states)


Ksys = compose(K1, K2)
Krand = lambda s, t: (K1(s, t) + K2(s, t)) / 2  # noqa: E731
for K in (K1, K2, Ksys, Krand):
    for t in states:
        assert sum(joint[s] * K(s, t) for s in states) == joint[t]
for K in (K1, K2, Krand):
    for s in states:
        for t in states:
            assert joint[s] * K(s, t) == joint[t] * K(t, s)
flow_a = joint[(0, 0)] * Ksys((0, 0), (1, 1))
flow_b = joint[(1, 1)] * Ksys((1, 1), (0, 0))
assert flow_a != flow_b
page.show('flow 00->11', flow_a, 3, section='Gibbs sampling')
page.show('flow 11->00', flow_b, 3, section='Gibbs sampling')
page.show('K(00,11)', Ksys((0, 0), (1, 1)), 3, section='Gibbs sampling')
page.show('K(11,00)', Ksys((1, 1), (0, 0)), 3, section='Gibbs sampling')

# =============================================================== 3. normal model, Gibbs vs exact
print('3. Normal model with unknown mean and precision')
x = mc.sbp_sample()
post = mc.normal_gamma_posterior(x)
ex = mc.ng_exact_summaries(post)
n = post['n']
assert n == 25
page.show('xbar', post['xbar'], 2)
page.show('s', math.sqrt(post['S'] / (n - 1)), 2)
page.show('min', x.min(), 2, near='pressures from')
page.show('max', x.max(), 2, near='pressures from')
page.show('S', post['S'], 1)
page.show('mu_n', post['mun'], 2)
page.show('a_n', post['an'], 1, near='a_n')
page.show('b_n', post['bn'], 1)
page.show('sd mu', ex['sd_mu'], 2)
page.show('q025', ex['q025_mu'], 2)
page.show('q975', ex['q975_mu'], 2)
page.show('E sigma', ex['e_sigma'], 2)
page.show('E tau x 1000', ex['e_tau'] * 1000, 3)
RESULTS['ng'] = dict(post={k: float(v) for k, v in post.items()}, exact={k: float(v) for k, v in ex.items()})

# the conditional of tau at mu = mu_n has rate b_n (Worked problem)
rate_at_mun = mc.B0 + 0.5 * (post['S'] + n * (post['xbar'] - post['mun']) ** 2 + mc.KAPPA0 * (post['mun'] - mc.MU0) ** 2)
assert abs(rate_at_mun - post['bn']) < 1e-9
page.show('n (xbar - mu_n)^2', n * (post['xbar'] - post['mun']) ** 2, 2, section='Worked problems')
page.show('bracket', post['S'] + n * (post['xbar'] - post['mun']) ** 2 + mc.KAPPA0 * (post['mun'] - mc.MU0) ** 2, 1, section='Worked problems')
page.show('half bracket', 0.5 * (post['S'] + n * (post['xbar'] - post['mun']) ** 2 + mc.KAPPA0 * (post['mun'] - mc.MU0) ** 2), 1, section='Worked problems')
page.show('kappa0 (mu_n - mu0)^2', mc.KAPPA0 * (post['mun'] - mc.MU0) ** 2, 2, section='Worked problems')

# first iterations of one chain started at mu = 200 (seed 1)
rng = np.random.default_rng(1)
starts = np.array([80.0, 100.0, 160.0, 200.0])
mu1, tau1 = mc.gibbs_normal_gamma(x, 3, 4, rng, starts)
trace = [(float(1 / math.sqrt(tau1[t, 3])), float(mu1[t, 3])) for t in range(3)]
for t, (sg, m) in enumerate(trace):
    page.show(f'trace sigma {t+1}', sg, 1, section='Gibbs sampling on the blood pressures')
    page.show(f'trace mu {t+1}', m, 1, section='Gibbs sampling on the blood pressures')

G_ITERS, G_WARM = 2000, 1000
gib = dict(mean=[], sd=[], lo=[], hi=[], esig=[], ess=[], rhat=[], z=[], mcse=[], lag1=[])
for s in SEEDS:
    rng = np.random.default_rng(s)
    m_, t_ = mc.gibbs_normal_gamma(x, G_ITERS, 4, rng, starts)
    d = m_[G_WARM:]
    flat = d.ravel()
    e = mc.ess(d)
    sd_ = flat.std(ddof=1)
    mcse = sd_ / math.sqrt(e)
    gib['mean'].append(flat.mean())
    gib['sd'].append(sd_)
    gib['lo'].append(np.percentile(flat, 2.5))
    gib['hi'].append(np.percentile(flat, 97.5))
    gib['esig'].append((1 / np.sqrt(t_[G_WARM:])).mean())
    gib['ess'].append(e)
    gib['rhat'].append(mc.split_rhat(d))
    gib['mcse'].append(mcse)
    gib['z'].append((flat.mean() - ex['mean_mu']) / mcse)
    cd = d - d.mean(axis=0)
    gib['lag1'].append(float((cd[1:] * cd[:-1]).sum() / (cd * cd).sum()))
for k in ('mean', 'sd', 'lo', 'hi', 'esig'):
    med, q1, q3 = mi(gib[k])
    page.show(f'gibbs {k} median', med, 2, section='Gibbs sampling on the blood pressures')
    page.show(f'gibbs {k} q1', q1, 2, section='Gibbs sampling on the blood pressures')
    page.show(f'gibbs {k} q3', q3, 2, section='Gibbs sampling on the blood pressures')
med, q1, q3 = mi(gib['ess'])
page.show('gibbs ess median', med, 0, section='Gibbs sampling on the blood pressures')
page.show('gibbs ess q1', q1, 0, section='Gibbs sampling on the blood pressures')
page.show('gibbs ess q3', q3, 0, section='Gibbs sampling on the blood pressures')
page.show('gibbs rhat max', max(gib['rhat']), 3, section='Gibbs sampling on the blood pressures')
page.show('gibbs lag1 median', mi(gib['lag1'])[0], 3, near='lag-1 sample autocorrelation')
assert abs(mi(gib['lag1'])[0]) < 0.02
# the ESS estimator on independent draws of the same shape (4 chains x 1,000), seeds 2001-2030: its bias
iid_ess = [mc.ess(np.random.default_rng(2000 + s).standard_normal((G_ITERS - G_WARM, 4))) for s in SEEDS]
med, q1, q3 = mi(iid_ess)
SEC = 'Gibbs sampling on the blood pressures'
page.show('iid ess median', med, 0, section=SEC)
page.show('iid ess q1', q1, 0, section=SEC)
page.show('iid ess q3', q3, 0, section=SEC)
below = sum(v < 4000 for v in iid_ess)
page.show('iid below 4000', below, 0, section=SEC, near='below 4,000')
assert sum(v < 4000 for v in gib['ess']) >= 20
page.show('gibbs below 4000', sum(v < 4000 for v in gib['ess']), 0, section=SEC, near='below 4,000')
RESULTS['iid_ess'] = [float(v) for v in iid_ess]
page.show('gibbs mcse median', mi(gib['mcse'])[0], 3, section='Gibbs sampling on the blood pressures')
within2 = sum(abs(z) <= 2 for z in gib['z'])
page.show('within 2 mcse', within2, 0, near='of the 30 runs')
page.show('expected within 2', 30 * (2 * stats_norm_cdf(2) - 1), 1, section='Gibbs sampling on the blood pressures')
RESULTS['gibbs'] = {k: [float(v) for v in vals] for k, vals in gib.items()}

# =============================================================== 4. AR(1) Gibbs, ESS check
print('4. Gibbs on a bivariate normal, rho = 0.9')
RHO = 0.9
AR_N, AR_M = 5000, 4
theory = AR_M * AR_N * (1 - RHO ** 2) / (1 + RHO ** 2)
page.show('ESS theory', theory, 0)
page.show('ESS ratio', (1 - RHO ** 2) / (1 + RHO ** 2), 3)
r10 = RHO ** 20   # thinned by 10: autocorrelations (rho^2)^(10 t)
page.show('thinned ESS', (AR_M * AR_N / 10) * (1 - r10) / (1 + r10), 0, near='every tenth')
ar_ess, ar_lag1 = [], []
for s in SEEDS:
    rng = np.random.default_rng(s)
    xx = rng.standard_normal(AR_M)  # start in stationarity: x ~ N(0,1)
    out = np.empty((AR_N, AR_M))
    for t in range(AR_N):
        yy = RHO * xx + math.sqrt(1 - RHO ** 2) * rng.standard_normal(AR_M)
        xx = RHO * yy + math.sqrt(1 - RHO ** 2) * rng.standard_normal(AR_M)
        out[t] = xx
    ar_ess.append(mc.ess(out))
    c = out - out.mean(axis=0)
    ar_lag1.append(float((c[1:] * c[:-1]).sum() / (c * c).sum()))
med, q1, q3 = mi(ar_ess)
page.show('AR ess median', med, 0, near='median')
page.show('AR ess q1', q1, 0, near='interquartile')
page.show('AR ess q3', q3, 0, near='interquartile')
page.show('AR lag1 median', mi(ar_lag1)[0], 3)
RESULTS['ar'] = dict(ess=[float(v) for v in ar_ess], theory=theory)

# =============================================================== 5. logistic regression
print('5. Bayesian logistic regression')
X, y = mc.logistic_data()
assert X.shape == (5107, 3) and int(y.sum()) == 777
bhat, cov = mc.map_and_laplace(X, y)
bmle, cov_mle = mc.map_and_laplace(X, y, prior_sd=1e12)
sdl = np.sqrt(np.diag(cov))
corr01 = cov[0, 1] / math.sqrt(cov[0, 0] * cov[1, 1])
corr02 = cov[0, 2] / math.sqrt(cov[0, 0] * cov[2, 2])
corr12 = cov[1, 2] / math.sqrt(cov[1, 1] * cov[2, 2])
page.show('MLE b0', bmle[0], 4)
page.show('MLE b1', bmle[1], 5)
page.show('MLE b2', bmle[2], 4)
page.show('MAP b0', bhat[0], 4)
page.show('MAP b1', bhat[1], 5)
page.show('MAP b2', bhat[2], 4)
page.show('Laplace sd b0', sdl[0], 4)
page.show('Laplace sd b1', sdl[1], 5)
page.show('Laplace sd b2', sdl[2], 4)
page.show('corr b0 b1', corr01, 3)
page.show('corr b0 b2', corr02, 3)
page.show('corr b1 b2', corr12, 3)
gmean, gsd, gq, _Bm, _w = mc.grid_moments(X, y, bhat, cov)
gmean2, gsd2, gq2, _, _ = mc.grid_moments(X, y, bhat, cov, half=7.0, step=0.35)
assert np.max(np.abs(gmean2 - gmean) / gsd) < 1e-6 and np.max(np.abs(gsd2 / gsd - 1)) < 1e-6
page.show('grid mean b0', gmean[0], 4)
page.show('grid mean b1', gmean[1], 5)
page.show('grid mean b2', gmean[2], 4)
page.show('grid sd b0', gsd[0], 4)
page.show('grid sd b1', gsd[1], 5)
page.show('grid sd b2', gsd[2], 4)
page.show('grid q025 b2', gq[2][0], 3)
page.show('grid q975 b2', gq[2][1], 3)
lap_q = (bhat[2] - 1.959963984540054 * sdl[2], bhat[2] + 1.959963984540054 * sdl[2])
page.show('laplace q025 b2', lap_q[0], 3)
page.show('laplace q975 b2', lap_q[1], 3)
# shift of mean from mode in posterior sd units
shift = (gmean - bhat) / gsd
for j in range(3):
    page.show(f'shift {j}', abs(shift[j]), 3, near='posterior standard deviation')
page.show('odds ratio obese', math.exp(gmean[2]), 2, near='e^{0.8057}')
e_or = float(np.exp(_Bm[2]) @ _w)
assert abs(e_or - math.exp(gmean[2] + gsd[2] ** 2 / 2)) < 2e-3
page.show('posterior mean of the odds ratio', e_or, 2, near='posterior mean of the odds ratio itself')
RESULTS['logistic'] = dict(map=bhat.tolist(), mle=bmle.tolist(), laplace_sd=sdl.tolist(), grid_mean=gmean.tolist(),
                           grid_sd=gsd.tolist(), grid_q=[list(map(float, q)) for q in gq])

L = np.linalg.cholesky(cov)
CS = [0.1, 0.3, 0.6, 1.0, 2.4 / math.sqrt(3), 2.0, 3.0, 5.0]
ISO = [0.003, 0.01, 0.03]
R_WARM, R_KEEP = 1000, 4000
R_ITERS = R_WARM + R_KEEP
K = 4 * len(SEEDS)
# per-seed random numbers, reused for every proposal so that the comparisons are paired
rand = {}
for s in SEEDS:
    rng = np.random.default_rng(s)
    z0 = rng.standard_normal((3, 4))
    nz = rng.standard_normal((R_ITERS, 3, 4))
    un = rng.random((R_ITERS, 4))
    rand[s] = (z0, nz, un)
starts = np.concatenate([bhat[:, None] + 2.0 * L @ rand[s][0] for s in SEEDS], axis=1)
normals = np.concatenate([rand[s][1] for s in SEEDS], axis=2)
uniforms = np.concatenate([rand[s][2] for s in SEEDS], axis=1)


def study(chol, label):
    t0 = time.time()
    draws, acc = mc.rwm_batch(X, y, starts, chol, R_ITERS, normals, uniforms)
    res = dict(acc=[], ess=[[], [], []], rhat=[], z=[[], [], []])
    for i, s in enumerate(SEEDS):
        sl = slice(4 * i, 4 * i + 4)
        kept = draws[R_WARM:, :, sl]
        res['acc'].append(float(acc[R_WARM:, sl].mean()))
        rh = []
        for j in range(3):
            d = kept[:, j, :]
            e = mc.ess(d)
            res['ess'][j].append(e)
            rh.append(mc.split_rhat(d))
            flat = d.ravel()
            res['z'][j].append(float((flat.mean() - gmean[j]) / (flat.std(ddof=1) / math.sqrt(e))))
        res['rhat'].append(max(rh))
    res['min_ess'] = [min(res['ess'][j][i] for j in range(3)) for i in range(len(SEEDS))]
    print(f'   {label}: acc {mi(res["acc"])[0]:.3f}  min ESS {mi(res["min_ess"])[0]:.0f}  '
          f'max Rhat {max(res["rhat"]):.3f}  ({time.time() - t0:.0f} s)')
    return res


scaled = {c: study(c * L, f'c = {c:.3f}') for c in CS}
iso = {s_: study(s_ * np.eye(3), f'isotropic s = {s_}') for s_ in ISO}

total_draws = 4 * R_KEEP
page.show('draws per run', total_draws, 0, near='draws')
TABLE = 'step-size table'
for c in CS:
    r = scaled[c]
    a = mi(r['acc'])
    e = mi(r['min_ess'])
    eo = mi(r['ess'][2])
    lab = fmt(c, 2)
    row = (f'| {lab} | {fmt(a[0], 3)} ({fmt(a[1], 3)} to {fmt(a[2], 3)}) | {fmt(e[0], 0)} ({fmt(e[1], 0)} to '
           f'{fmt(e[2], 0)}) | {fmt(eo[0], 0)} |')
    page.text(f'row c={lab}', row, section='How large a step')
best_c = max(CS, key=lambda c: mi(scaled[c]['min_ess'])[0])
assert best_c == CS[4]
page.show('best c', best_c, 2, section='How large a step')
best_ess = mi(scaled[best_c]['min_ess'])[0]
page.show('efficiency', best_ess / total_draws, 3, section='How large a step')
loss = max(1 - mi(scaled[c]['min_ess'])[0] / best_ess for c in (1.0, 2.0))
assert loss < 0.12
page.text('loss below 12%', 'lost less than 12% of it', section='How large a step')
for s_ in ISO:
    r = iso[s_]
    a = mi(r['acc'])
    e = [mi(r['ess'][j])[0] for j in range(3)]
    rh = mi(r['rhat'])[0]
    row = f'| {s_} | {fmt(a[0], 3)} | {fmt(e[0], 0)}, {fmt(e[1], 0)}, {fmt(e[2], 0)} | {fmt(rh, 2)} |'
    page.text(f'iso row {s_}', row, section='How large a step')
# coverage of +-2 MCSE at the 2.4/sqrt(d) scale, all three coefficients
copt = CS[4]
inside = sum(abs(z) <= 2 for j in range(3) for z in scaled[copt]['z'][j])
page.show('inside 2 mcse (of 90)', inside, 0, near='of the 90')
page.show('expected inside', 90 * (2 * stats_norm_cdf(2) - 1), 1, near='expected')
page.show('max rhat scaled', max(max(scaled[c]['rhat']) for c in CS[2:]), 3, section='How large a step')
page.show('max rhat c=0.1', max(scaled[0.1]['rhat']), 3, section='How large a step')
page.show('max rhat best c', max(scaled[copt]['rhat']), 3, section='Warm-up and the split R-hat')
RESULTS['steps'] = {f'{c:.4f}': {k: v for k, v in scaled[c].items()} for c in CS}
RESULTS['iso'] = {str(s_): {k: v for k, v in iso[s_].items()} for s_ in ISO}

# =============================================================== 6. warm-up and R-hat
print('6. Warm-up: chains started far out')
W_ITERS = 2000
w_rand = {}
for s in SEEDS:
    rng = np.random.default_rng(1000 + s)
    w_rand[s] = (rng.standard_normal((3, 4)), rng.standard_normal((W_ITERS, 3, 4)), rng.random((W_ITERS, 4)))
w_starts = np.concatenate([bhat[:, None] + 30.0 * L @ w_rand[s][0] for s in SEEDS], axis=1)
w_draws, _ = mc.rwm_batch(X, y, w_starts, copt * L, W_ITERS,
                          np.concatenate([w_rand[s][1] for s in SEEDS], axis=2),
                          np.concatenate([w_rand[s][2] for s in SEEDS], axis=1))
lp_map = mc.log_post(bhat[:, None], X, y)[0]
lp_start = mc.log_post(w_starts, X, y)
gap_start = lp_map - lp_start
# iterations until the log posterior is within 10 of its maximum, for every chain
reach = []
for k in range(w_draws.shape[2]):
    lp_path = mc.log_post(w_draws[:, :, k].T, X, y)
    hit = np.nonzero(lp_map - lp_path < 10)[0]
    reach.append(int(hit[0]) + 1 if len(hit) else W_ITERS + 1)
assert max(reach) <= W_ITERS
med, q1, q3 = mi(gap_start)
page.show('start gap median', med, 0, near='below its maximum')
med, q1, q3 = mi(reach)
page.show('reach median', med, 0, near='iterations')
page.show('reach max', max(reach), 0, near='iterations')
early, late = [], []
for i, s in enumerate(SEEDS):
    sl = slice(4 * i, 4 * i + 4)
    early.append(max(mc.split_rhat(w_draws[:200, j, sl]) for j in range(3)))
    late.append(max(mc.split_rhat(w_draws[1000:, j, sl]) for j in range(3)))
e = mi(early)
page.show('rhat early median', e[0], 2, section='Warm-up and the split R-hat')
page.show('rhat early min', min(early), 2, section='Warm-up and the split R-hat')
l_ = mi(late)
page.show('rhat late median', l_[0], 3, section='Warm-up and the split R-hat')
page.show('rhat late max', max(late), 3, section='Warm-up and the split R-hat')
assert sum(v > 1.01 for v in late) == 17
page.text('late above 1.01', 'Seventeen of the 30 runs were above 1.01', section='Warm-up and the split R-hat')
RESULTS['warmup'] = dict(reach=reach, early=early, late=late)

# =============================================================== 7. split R-hat by hand
print('7. Split R-hat by hand')
chains = [[1, 2, 3, 4], [3, 4, 5, 6]]
seqs = [c[:2] for c in chains] + [c[2:] for c in chains]
seqs = [[F(v) for v in sq] for sq in [chains[0][:2], chains[0][2:], chains[1][:2], chains[1][2:]]]
nn, mm = 2, 4
means = [sum(sq) / nn for sq in seqs]
grand = sum(means) / mm
Bv = nn * sum((mu_ - grand) ** 2 for mu_ in means) / (mm - 1)
Wv = sum(sum((v - mu_) ** 2 for v in sq) / (nn - 1) for sq, mu_ in zip(seqs, means)) / mm
vp = F(nn - 1, nn) * Wv + Bv / nn
assert Bv == F(16, 3) and Wv == F(1, 2) and vp == F(35, 12)
R = math.sqrt(vp / Wv)
assert abs(R - mc.split_rhat(np.array(chains, dtype=float).T)) < 1e-12
page.show('R by hand', R, 2, section='Worked problems')
# unsplit: two chains of four
cm = [F(sum(c), 4) for c in chains]
gm = sum(cm) / 2
Bu = 4 * sum((v - gm) ** 2 for v in cm) / 1
Wu = sum(sum((F(v) - mu_) ** 2 for v in c) / 3 for c, mu_ in zip(chains, cm)) / 2
vpu = F(3, 4) * Wu + Bu / 4
assert Bu == 8 and Wu == F(5, 3) and vpu == F(13, 4)
page.show('R unsplit', math.sqrt(vpu / Wu), 2, section='Worked problems')

# =============================================================== done
with open(os.path.join(HERE, 'data', 'markov-chain-monte-carlo.json'), 'w') as fh:
    json.dump(RESULTS, fh, indent=1, default=float)
page.done()
print(f'done in {time.time() - T0:.0f} s')
