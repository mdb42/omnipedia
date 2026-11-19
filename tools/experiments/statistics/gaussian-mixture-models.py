"""Numbers for the library article gaussian-mixture-models (Statistics / Multivariate Statistics).

Data: the 5,176 adults of NHANES 2017-2018 (age 18 and over, at least one systolic reading, as
statdata.nhanes_sbp()) with both height (BMXHT, cm) and weight (BMXWT, kg) measured, from
applied-statistics/descdata.nhanes_describe(); sex (RIAGENDR) is the known truth.
Model: mixtures of K bivariate normals with free means, covariance matrices and weights, fitted by
EM. Every run starts from K distinct adults drawn by numpy.random.default_rng(seed) as the means,
the overall maximum likelihood covariance for every component and equal weights; it stops when
the log-likelihood rises by less than 1e-9 (or after 5,000 iterations).

What is computed, and asserted:
 1. The two sexes' means and covariances, and the mixture with those parameters ("the labeled
    fit"): its log-likelihood and the accuracy of its Bayes rule for sex.
 2. EM with K = 2 from seeds 1-30: the log-likelihood never falls; final log-likelihood, accuracy
    for sex (better of the two labelings), adjusted Rand index, iterations; distinct optima; which
    label the taller component received (label switching across runs).
 3. Affine equivariance: EM on the standardized data from the same starts gives the same
    responsibilities (asserted to 1e-8).
 4. k-means (Lloyd's algorithm) from the same starting adults, on the raw and on the standardized
    measurements: accuracy and adjusted Rand index.
 5. EM started from the labeled fit: where it goes.
 6. BIC for K = 1..6, best of seeds 1-30 for each K; degenerate runs counted.
 7. The unbounded likelihood: one component on the first adult with covariance s I, the other at
    the one-normal fit; the log-likelihood as s falls, against the lower bound of the proof.
 8. The small-variance limit: shared fixed covariance eps * Sigma0, means at the k-means centroids
    (Sigma0 = I) or at the Mahalanobis k-means centroids (Sigma0 = pooled within-cluster
    covariance); the largest 1 - r against the bound of the theorem.
 9. Label switching in a Gibbs sampler: 40 heights drawn by default_rng(seed), seeds 1-30, two
    components with known standard deviation and equal weights, normal priors on the means;
    switches counted; the exact posterior on a grid for seed 1.
10. Worked problems (exact fractions where possible).

Run with the system Python (NumPy, pandas for the NHANES files), about 2 minutes:
    python tools/experiments/statistics/gaussian-mixture-models.py
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import descdata as dd  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('gaussian-mixture-models', allow_missing='--draft' in sys.argv)
S = page.show
LOG2PI = math.log(2 * math.pi)
SEEDS = range(1, 31)
FAST = '--fast' in sys.argv          # debugging only: K <= 2 in the BIC loop, no page check


# ---- data ------------------------------------------------------------------------------------
d = dd.nhanes_describe()
d = d[d.height.notna() & d.weight.notna()].reset_index(drop=True)
X = d[['height', 'weight']].to_numpy(float)
male = (d.sex.to_numpy() == 1)
n, p = X.shape
assert n == 5176
page.text('adults', '5,176')
n_m, n_f = int(male.sum()), int((~male).sum())
print('men', n_m, 'women', n_f)
page.text('men', f'{n_m:,}', near='men')
page.text('women', f'{n_f:,}', near='women')


# ---- the mixture ------------------------------------------------------------------------------
def log_dens(X, mu, Sig):
    """n x K matrix of log N_p(x_i; mu_k, Sig_k)."""
    out = np.empty((X.shape[0], len(mu)))
    for k in range(len(mu)):
        L = np.linalg.cholesky(Sig[k])
        z = np.linalg.solve(L, (X - mu[k]).T)
        maha = np.einsum('ij,ij->j', z, z)
        logdet = 2 * np.log(np.diag(L)).sum()
        out[:, k] = -0.5 * (X.shape[1] * LOG2PI + logdet + maha)
    return out


def e_step(X, alpha, mu, Sig):
    a = np.log(alpha) + log_dens(X, mu, Sig)
    m = a.max(axis=1, keepdims=True)
    lse = m[:, 0] + np.log(np.exp(a - m).sum(axis=1))
    r = np.exp(a - lse[:, None])
    return r, float(np.sum(lse))


def m_step(X, r):
    Nk = r.sum(axis=0)
    alpha = Nk / X.shape[0]
    mu = (r.T @ X) / Nk[:, None]
    Sig = []
    for k in range(r.shape[1]):
        D = X - mu[k]
        Sig.append((D * r[:, k:k + 1]).T @ D / Nk[k])
    return alpha, mu, np.array(Sig)


def mle_cov(X):
    D = X - X.mean(axis=0)
    return D.T @ D / X.shape[0]


def start(X, K, seed):
    idx = np.random.default_rng(seed).choice(X.shape[0], K, replace=False)
    return np.full(K, 1 / K), X[idx].copy(), np.array([mle_cov(X)] * K), idx


FALLS = []          # L_old - L_new at every iteration of every run (positive = a fall)


def em(X, alpha, mu, Sig, tol=1e-9, maxit=5000, trace=False):
    """Returns (alpha, mu, Sig, r, loglik, iterations, degenerate, path)."""
    r, L = e_step(X, alpha, mu, Sig)
    path = [L]
    for it in range(1, maxit + 1):
        alpha, mu, Sig = m_step(X, r)
        if min(np.linalg.eigvalsh(S_)[0] for S_ in Sig) < 1e-8 or alpha.min() * X.shape[0] < X.shape[1] + 0.5:
            return alpha, mu, Sig, r, math.inf, it, True, path
        r, Lnew = e_step(X, alpha, mu, Sig)
        FALLS.append(L - Lnew)
        assert Lnew >= L - 1e-8, (L, Lnew)     # G10: absolute tolerance near rounding
        path.append(Lnew)
        if Lnew - L < tol:
            return alpha, mu, Sig, r, Lnew, it, False, path
        L = Lnew
    return alpha, mu, Sig, r, L, maxit, False, path


def ari(a, b):
    """Adjusted Rand index of two labelings, exact (Fraction)."""
    a, b = np.asarray(a), np.asarray(b)
    ua, ub = np.unique(a), np.unique(b)
    c = [[int(np.sum((a == i) & (b == j))) for j in ub] for i in ua]
    comb = lambda m: Fr(m * (m - 1), 2)  # noqa: E731
    sij = sum((comb(x) for row in c for x in row), Fr(0))
    sa = sum((comb(sum(row)) for row in c), Fr(0))
    sb = sum((comb(sum(row[j] for row in c)) for j in range(len(ub))), Fr(0))
    tot = comb(len(a))
    exp = sa * sb / tot
    return (sij - exp) / ((sa + sb) / 2 - exp)


def accuracy(lab, truth):
    """Share of adults whose cluster matches sex, under the better of the two labelings (Fraction)."""
    agree = int(np.sum((lab == 1) == truth))
    return Fr(max(agree, len(lab) - agree), len(lab))


# ---- 1. the labeled fit -----------------------------------------------------------------------
mu_s = np.array([X[male].mean(axis=0), X[~male].mean(axis=0)])
Sig_s = np.array([mle_cov(X[male]), mle_cov(X[~male])])
alpha_s = np.array([n_m / n, n_f / n])
r_s, L_s = e_step(X, alpha_s, mu_s, Sig_s)
lab_s = (r_s[:, 0] > 0.5).astype(int)
acc_s = Fr(int(np.sum(lab_s == male)), n)
corr = [Sig_s[k][0, 1] / math.sqrt(Sig_s[k][0, 0] * Sig_s[k][1, 1]) for k in range(2)]
print('labeled fit: means', mu_s.round(2), 'sds', [np.sqrt(np.diag(s)).round(2) for s in Sig_s], 'corr', np.round(corr, 3))
print('labeled fit: loglik', round(L_s, 2), 'Bayes-rule accuracy', float(acc_s))
S('men mean height', mu_s[0, 0], 1)
S('men mean weight', mu_s[0, 1], 1)
S('women mean height', mu_s[1, 0], 1)
S('women mean weight', mu_s[1, 1], 1)
S('men sd height', math.sqrt(Sig_s[0][0, 0]), 1, near='standard deviation')
S('women sd height', math.sqrt(Sig_s[1][0, 0]), 1, near='standard deviation')
S('men sd weight', math.sqrt(Sig_s[0][1, 1]), 1, near='standard deviation')
S('women sd weight', math.sqrt(Sig_s[1][1, 1]), 1, near='standard deviation')
S('men corr', corr[0], 2, near='correlation')
S('women corr', corr[1], 2, near='correlation')
S('labeled fit loglik', L_s, 1)
S('labeled fit accuracy', acc_s * 100, 1)


# ---- 2. EM, K = 2, seeds 1-30 -----------------------------------------------------------------
Z = (X - X.mean(axis=0)) / X.std(axis=0)
runs = []
for seed in SEEDS:
    a0, m0, S0, idx = start(X, 2, seed)
    a, m, Sg, r, L, it, deg, path = em(X, a0, m0, S0)
    assert not deg
    lab = (r[:, 0] > 0.5).astype(int)
    # 3. affine equivariance: same starting adults on the standardized scale
    a0z, m0z, S0z = np.full(2, 0.5), Z[idx].copy(), np.array([mle_cov(Z)] * 2)
    # (the same 50 iterations on both scales; a stopping rule can differ by one iteration in floating point)
    rx50 = em(X, a0, m0, S0, tol=-math.inf, maxit=50)
    rz50 = em(Z, a0z, m0z, S0z, tol=-math.inf, maxit=50)
    assert np.max(np.abs(rz50[3] - rx50[3])) < 1e-8, (seed, np.max(np.abs(rz50[3] - rx50[3])))
    assert abs((rz50[4] - n * np.log(X.std(axis=0)).sum()) - rx50[4]) < 1e-6
    # 4. k-means from the same adults, raw and standardized
    km = {}
    for name, Y in (('raw', X), ('std', Z)):
        cen = Y[idx].copy()
        lab_k = None
        for _ in range(1000):
            dist = ((Y[:, None, :] - cen[None, :, :]) ** 2).sum(axis=2)
            new = np.argmin(dist, axis=1)
            if lab_k is not None and np.array_equal(new, lab_k):
                break
            lab_k = new
            cen = np.array([Y[lab_k == k].mean(axis=0) for k in range(2)])
        km[name] = (accuracy(lab_k, male), ari(lab_k, male), cen)
    taller = int(np.argmax(m[:, 0]))
    runs.append(dict(seed=seed, L=L, it=it, acc=accuracy(lab, male), ari=ari(lab, male), alpha=a, mu=m,
                     Sig=Sg, taller=taller, km=km, lab=lab, path=path))
    print(f'seed {seed:2d}: L {L:.4f} it {it:4d} acc {float(runs[-1]["acc"]):.4f} ari {float(runs[-1]["ari"]):.4f}'
          f' taller={taller} km raw {float(km["raw"][0]):.4f} km std {float(km["std"][0]):.4f}')

Ls = np.array([u['L'] for u in runs])
best = int(np.argmax(Ls))
Lbest = Ls[best]
at_best = [u for u in runs if Lbest - u['L'] < 1e-4]
print('distinct optima (to 1e-4):', sorted({round(x, 4) for x in Ls}))
n_at_best = len(at_best)
other = sorted({round(u['L'], 2) for u in runs if Lbest - u['L'] >= 1e-4})
print('runs at best', n_at_best, 'others', other)

B = runs[best]
mB, SB, aB = B['mu'], B['Sig'], B['alpha']
print('best fit: alpha', aB.round(4), 'means', mB.round(2), 'sds', [np.sqrt(np.diag(s)).round(2) for s in SB],
      'corr', [round(s[0, 1] / math.sqrt(s[0, 0] * s[1, 1]), 3) for s in SB])
S('best loglik', Lbest, 1)
S('runs at best', n_at_best, 0, near='of the 30')


def med_iqr(vals, places):
    vals = sorted(vals)
    if all(isinstance(v, Fr) for v in vals):
        q = [sd.exact_quantile([sd.Share(v) for v in vals], Fr(k, 4)) for k in (2, 1, 3)]
        return [x.exact for x in q]
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return med, q1, q3


acc_em = med_iqr([u['acc'] for u in runs], 3)
ari_em = med_iqr([u['ari'] for u in runs], 3)
it_em = med_iqr([u['it'] for u in runs], 0)
acc_kr = med_iqr([u['km']['raw'][0] for u in runs], 3)
ari_kr = med_iqr([u['km']['raw'][1] for u in runs], 3)
acc_ks = med_iqr([u['km']['std'][0] for u in runs], 3)
ari_ks = med_iqr([u['km']['std'][1] for u in runs], 3)
for name, t in (('EM acc', acc_em), ('EM ari', ari_em), ('EM it', it_em), ('km raw acc', acc_kr),
                ('km raw ari', ari_kr), ('km std acc', acc_ks), ('km std ari', ari_ks)):
    print(name, [float(x) for x in t])

taller_first = sum(1 for u in runs if u['taller'] == 0)
print('runs where component 1 is the taller one:', taller_first)
page.text('taller first', str(taller_first), near='labeled 1 in')
page.text('taller second', str(30 - taller_first), near='labeled 1 in')

# components of the best fit, ordered with the taller first
order = np.argsort(-mB[:, 0])
for j, k in enumerate(order):
    S(f'best comp{j} weight', aB[k], 3)
    S(f'best comp{j} mean height', mB[k, 0], 1)
    S(f'best comp{j} mean weight', mB[k, 1], 1)
    S(f'best comp{j} sd height', math.sqrt(SB[k][0, 0]), 1)
    S(f'best comp{j} sd weight', math.sqrt(SB[k][1, 1]), 1)
    S(f'best comp{j} corr', SB[k][0, 1] / math.sqrt(SB[k][0, 0] * SB[k][1, 1]), 2)
labB = B['lab']
# cross-tabulation of the best fit's hard clusters with sex
taller_lab = (labB == 1) if order[0] == 0 else (labB == 0)
tab = {('taller', 'men'): int(np.sum(taller_lab & male)), ('taller', 'women'): int(np.sum(taller_lab & ~male)),
       ('shorter', 'men'): int(np.sum(~taller_lab & male)), ('shorter', 'women'): int(np.sum(~taller_lab & ~male))}
print('cross-tab best fit:', tab)
for key, v in tab.items():
    page.text(f'tab {key}', f'{v:,}')
acc_best = accuracy(labB, male)
S('everyone a woman', Fr(n_f, n) * 100, 1, near='calling everyone')
S('mean height difference', mB[order[0], 0] - mB[order[1], 0], 0, near='differ by')
S('mean weight difference', mB[order[0], 1] - mB[order[1], 1], 0, near='differ by')
S('best accuracy', acc_best * 100, 1)
S('best ari', B['ari'], 3)
S('labeled ari', ari(lab_s, male), 3)

# ---- 4b. why: skewness of weight within each sex; the same fit on (height, ln weight) ----------
def skew(v):
    c = v - v.mean()
    return float(np.mean(c ** 3) / np.mean(c ** 2) ** 1.5)


for name, mask in (('men', male), ('women', ~male)):
    print(f'skewness within {name}: height {skew(X[mask, 0]):.3f}, weight {skew(X[mask, 1]):.3f},'
          f' ln weight {skew(np.log(X[mask, 1])):.3f}')
    S(f'skew weight {name}', skew(X[mask, 1]), 2, near='skewness')
    S(f'skew ln weight {name}', skew(np.log(X[mask, 1])), 2, near='skewness')
XL = np.column_stack([X[:, 0], np.log(X[:, 1])])
logruns = []
for seed in SEEDS:
    a0, m0, S0, idx = start(XL, 2, seed)
    out = em(XL, a0, m0, S0)
    assert not out[6]
    labL = (out[3][:, 0] > 0.5).astype(int)
    logruns.append((out[4], accuracy(labL, male), ari(labL, male)))
accL = med_iqr([u[1] for u in logruns], 3)
ariL = med_iqr([u[2] for u in logruns], 3)
LL = [u[0] for u in logruns]
print('ln weight: distinct optima', sorted({round(v, 2) for v in LL}), 'accuracy', [float(v) for v in accL],
      'ari', [float(v) for v in ariL])
for name, v in zip(('median', 'q1', 'q3'), accL):
    S(f'ln weight accuracy {name}', v * 100, 1)
for name, v in zip(('median', 'q1', 'q3'), ariL):
    S(f'ln weight ari {name}', v, 3)
page.text('ln weight optima', str(len({round(v, 2) for v in LL})), near='ln weight')
bestLL = max(LL)
at_bestL = [u for u in logruns if bestLL - u[0] < 0.005]
print('ln weight: runs at the best', len(at_bestL), 'accuracy there', sorted({float(u[1]) for u in at_bestL}),
      'other optimum accuracy', sorted({float(u[1]) for u in logruns if bestLL - u[0] >= 0.005}),
      'gap', bestLL - min(LL))
page.text('ln weight runs at best', str(len(at_bestL)), near='ln weight')
S('ln weight best accuracy', at_bestL[0][1] * 100, 1)
other_acc = [u[1] for u in logruns if bestLL - u[0] >= 0.005]
S('ln weight other accuracy', other_acc[0] * 100, 1)
S('ln weight gap', bestLL - min(LL), 1)

# k-means and EM summaries over the 30 seeds
for name, t in (('EM acc', acc_em), ('km raw acc', acc_kr), ('km std acc', acc_ks)):
    for lab_, v in zip(('median', 'q1', 'q3'), t):
        S(f'{name} {lab_}', v * 100, 1)
for name, t in (('EM ari', ari_em), ('km raw ari', ari_kr), ('km std ari', ari_ks)):
    for lab_, v in zip(('median', 'q1', 'q3'), t):
        S(f'{name} {lab_}', v, 3)
for lab_, v in zip(('median', 'q1', 'q3'), it_em):
    S(f'EM iterations {lab_}', v, 1 if v != int(v) else 0, near='iterations')

# ---- 5. EM from the labeled fit ----------------------------------------------------------------
a5, m5, S5, r5, L5, it5, deg5, _ = em(X, alpha_s, mu_s, Sig_s)
lab5 = (r5[:, 0] > 0.5).astype(int)
print('EM from labeled fit: L', round(L5, 4), 'it', it5, 'acc', float(accuracy(lab5, male)), 'same as best:', abs(L5 - Lbest) < 1e-4)
assert abs(L5 - Lbest) < 1e-4
S('from labeled: iterations', it5, 0, near='iterations')
S('from labeled: accuracy', accuracy(lab5, male) * 100, 1)
S('gap labeled vs best', Lbest - L_s, 1)
# the labeled fit is not a stationary point: d l / d mu_k = Sigma_k^{-1} sum_i r_ik (x_i - mu_k)
g_men = np.linalg.solve(Sig_s[0], (r_s[:, :1] * (X - mu_s[0])).sum(axis=0))
h = 1e-4
mu_p, mu_m = mu_s.copy(), mu_s.copy()
mu_p[0, 0] += h
mu_m[0, 0] -= h
fd = (e_step(X, alpha_s, mu_p, Sig_s)[1] - e_step(X, alpha_s, mu_m, Sig_s)[1]) / (2 * h)
assert abs(fd - g_men[0]) < 1e-4
print('score in the mean of the men at the labeled fit', g_men)
S('score men mean height', g_men[0], 2, near='per centimeter')

# ---- 6. BIC for K = 1..6 -----------------------------------------------------------------------
bic = {}
deg_count = {}
sens = {}
for K in range(1, 3 if FAST else 7):
    bestL, nd = -math.inf, 0
    Lk, itk = [], []
    for seed in SEEDS:
        a0, m0, S0, _ = start(X, K, seed)
        out = em(X, a0, m0, S0)
        if out[6]:
            nd += 1
            continue
        bestL = max(bestL, out[4])
        Lk.append(out[4])
        itk.append(out[5])
    q = (K - 1) + K * p + K * p * (p + 1) // 2
    bic[K] = (bestL, q, -2 * bestL + q * math.log(n))
    deg_count[K] = nd
    assert nd == 0, (K, nd)
    # sensitivity to the start: distinct end points (log-likelihoods rounded to 0.01), runs at the best,
    # median and IQR of the shortfall from the best and of the iterations
    short = [bestL - x for x in Lk]
    sens[K] = dict(distinct=len({round(x, 2) for x in Lk}), at_best=sum(1 for s_ in short if s_ < 0.005),
                   short=np.percentile(short, [50, 25, 75]), worst=max(short), it=np.percentile(itk, [50, 25, 75]),
                   capped=sum(1 for t in itk if t >= 5000))
    print(f'K={K}: best L {bestL:.2f} q {q} BIC {bic[K][2]:.1f} degenerate runs {nd}; distinct ends {sens[K]["distinct"]},'
          f' at best {sens[K]["at_best"]}, shortfall median/IQR {sens[K]["short"].round(2)}, worst {sens[K]["worst"]:.2f},'
          f' iterations {sens[K]["it"]}, stopped at the cap {sens[K]["capped"]}')
for K in range(2, 3 if FAST else 7):
    page.text(f'K={K} distinct ends', str(sens[K]['distinct']), near=f'| {K} |')
    page.text(f'K={K} runs at best', str(sens[K]['at_best']), near=f'| {K} |')
    S(f'K={K} shortfall median', sens[K]['short'][0], 1, near=f'| {K} |')
    S(f'K={K} worst shortfall', sens[K]['worst'], 1, near=f'| {K} |')
    S(f'K={K} iterations median', sens[K]['it'][0], 1 if sens[K]['it'][0] != int(sens[K]['it'][0]) else 0, near=f'| {K} |')
if not FAST:
    assert sens[6]['capped'] == 9 and all(sens[K]['capped'] == 0 for K in range(1, 6))
    page.text('capped K=6', str(sens[6]['capped']), near='cap of 5,000')
    page.text('runs in all', str(sum(30 for K in range(1, 7))), near='degenerate')
print('largest fall of the log-likelihood in any iteration:', max(FALLS))
assert max(FALLS) <= 1e-8
Kbic = min(bic, key=lambda k: bic[k][2])
print('BIC chooses K =', Kbic)
for K in range(1, 3 if FAST else 7):
    S(f'BIC K={K}', bic[K][2], 1)
    S(f'loglik K={K}', bic[K][0], 1)
page.text('BIC choice', str(Kbic), near='BIC')
S('ln n', math.log(n), 3)

# ---- 7. the unbounded likelihood ---------------------------------------------------------------
mu1 = X.mean(axis=0)
Sig1 = mle_cov(X)
L1 = float(np.sum(log_dens(X, mu1[None], Sig1[None])[:, 0]))
print('one-normal loglik', round(L1, 2))
assert abs(L1 - bic[1][0]) < 1e-6
coll = []
for e in (-2, -8, -32, -128, -256):
    s = 10.0 ** e
    al = np.array([0.5, 0.5])
    mu = np.array([X[0], mu1])
    Sg = np.array([s * np.eye(2), Sig1])
    _, L = e_step(X, al, mu, Sg)
    # the bound of the proof: log(a1 phi(x_1; x_1, sI)) + sum_{i>1} log(a2 f2(x_i))
    ld2 = log_dens(X, mu1[None], Sig1[None])[:, 0]
    bound = math.log(0.5) - LOG2PI - math.log(s) + float(np.sum(np.log(0.5) + ld2[1:]))
    assert L >= bound - 1e-6
    coll.append((e, L, bound))
    print(f's = 1e{e}: L {L:.2f} bound {bound:.2f}')
for e, L, bound in coll:
    S(f'collapse L at 1e{e}', L, 1)
    if e <= -8:
        assert abs(L - bound) < 0.005
# per factor 10^-8 the bound rises by (p/2) * 8 ln 10; where would it pass the best finite fit?
S('rise per 1e-8', (p / 2) * 8 * math.log(10), 2)
L256 = coll[-1][1]
pass_exp = -256 - (Lbest - L256) / ((p / 2) * math.log(10))
print('the collapsing fit passes the best two-component fit near s = 10^', pass_exp)
page.text('passing exponent', f'{round(pass_exp):,}'.replace('-', '-'), near='passes')
print('first adult', X[0])
S('first adult height', X[0, 0], 1)
S('first adult weight', X[0, 1], 1)

# ---- 8. the small-variance limit ---------------------------------------------------------------
# k-means centroids on the raw data from seed 1
best_km = runs[0]['km']['raw'][2]
dist = ((X[:, None, :] - best_km[None]) ** 2).sum(axis=2)
near = np.argmin(dist, axis=1)
gap = np.abs(dist[:, 0] - dist[:, 1])
print('k-means (raw) centroids', best_km.round(2), 'min gap', gap.min())
lim = []
for eps in (100.0, 10.0, 1.0, 0.1):
    al = np.array([0.5, 0.5])
    r, _ = e_step(X, al, best_km, np.array([eps * np.eye(2)] * 2))
    rn = r[np.arange(n), near]
    other = r[np.arange(n), 1 - near]     # = 1 - rn, without the cancellation of computing 1 - rn
    worst = float(np.max(other))
    bound = np.exp(-gap / (2 * eps))      # alpha_j / alpha_k = 1
    assert np.all(other <= bound * (1 + 1e-6))
    soft = int(np.sum(rn < 0.99))
    lim.append((eps, worst, soft))
    print(f'eps {eps}: max 1-r {worst:.3g}, adults with r < 0.99: {soft}')
for eps, worst, soft in lim:
    page.text(f'eps {eps}: adults with r<0.99', f'{soft:,}')

# Mahalanobis version: Sigma0 = pooled within-cluster covariance of the best EM fit's clusters
W = np.zeros((2, 2))
for k in range(2):
    D = X[labB == k] - X[labB == k].mean(axis=0)
    W += D.T @ D
W /= n
Wi = np.linalg.inv(W)
# Lloyd in the metric of W, from seed 1's starting adults
_, m0, _, idx = start(X, 2, 1)
cen = X[idx].copy()
labm = None
for _ in range(1000):
    dm = np.stack([np.einsum('ij,jk,ik->i', X - c, Wi, X - c) for c in cen], axis=1)
    new = np.argmin(dm, axis=1)
    if labm is not None and np.array_equal(new, labm):
        break
    labm = new
    cen = np.array([X[labm == k].mean(axis=0) for k in range(2)])
r, _ = e_step(X, np.array([0.5, 0.5]), cen, np.array([0.01 * W] * 2))
assert np.array_equal(np.argmax(r, axis=1), labm)
gm = np.abs(dm[:, 0] - dm[:, 1])
assert np.all(r[np.arange(n), 1 - labm] <= np.exp(-gm / 0.02) * (1 + 1e-6))
soft_m = int(np.sum(r[np.arange(n), labm] < 0.99))
print('Mahalanobis, eps 0.01: adults with r < 0.99:', soft_m)
page.text('mahalanobis soft count', f'{soft_m:,}', near='for their nearer mean')
acc_mah = accuracy(labm, male)
print('Mahalanobis k-means accuracy', float(acc_mah), 'ari', float(ari(labm, male)))
S('mahalanobis k-means accuracy', acc_mah * 100, 1)

# ---- 9. label switching in a Gibbs sampler ------------------------------------------------------
heights = X[:, 0]
sigma = math.sqrt((np.sum((heights[male] - heights[male].mean()) ** 2)
                   + np.sum((heights[~male] - heights[~male].mean()) ** 2)) / n)
m0p, s0p = float(heights.mean()), 20.0
print('pooled within-sex sd of height', round(sigma, 2), 'prior mean', round(m0p, 1))
S('pooled sd', sigma, 1, near='standard deviation')
S('prior mean', m0p, 1, near='prior')
NS, NSWEEP = 40, 5000


def gibbs(x, seed):
    rng = np.random.default_rng(1000 + seed)
    mu = rng.normal(m0p, s0p, size=2)
    out = np.empty((NSWEEP, 2))
    for t in range(NSWEEP):
        l0 = -0.5 * ((x - mu[0]) / sigma) ** 2
        l1 = -0.5 * ((x - mu[1]) / sigma) ** 2
        p1 = 1 / (1 + np.exp(l0 - l1))
        z = rng.random(len(x)) < p1
        for k, mask in ((0, ~z), (1, z)):
            prec = 1 / s0p ** 2 + mask.sum() / sigma ** 2
            mean = (m0p / s0p ** 2 + x[mask].sum() / sigma ** 2) / prec
            mu[k] = rng.normal(mean, 1 / math.sqrt(prec))
        out[t] = mu
    return out


switches, share_lo, pm1_raw = [], [], []
for seed in SEEDS:
    x = heights[np.random.default_rng(seed).choice(n, NS, replace=False)]
    out = gibbs(x, seed)
    lo = out[:, 0] < out[:, 1]
    switches.append(int(np.sum(lo[1:] != lo[:-1])))
    share_lo.append(Fr(int(lo.sum()), NSWEEP))
    pm1_raw.append(float(out[:, 0].mean()) - float(out[:, 1].mean()))
sw = med_iqr(switches, 0)
sl = med_iqr(share_lo, 3)
print('Gibbs: switches median/IQR', sw, 'share mu1<mu2', [float(v) for v in sl])
print('Gibbs: seeds with no switch', sum(1 for s in switches if s == 0), 'min/max switches', min(switches), max(switches))
page.text('gibbs no-switch seeds', str(sum(1 for s in switches if s == 0)), near='never switched')
for name, v in zip(('median', 'q1', 'q3'), sw):
    S(f'switches {name}', v, 1 if v != int(v) else 0, near='switch')
for name, v in zip(('median', 'q1', 'q3'), sl):
    S(f'share {name}', v, 3)

# exact posterior on a grid for seed 1
x1 = heights[np.random.default_rng(1).choice(n, NS, replace=False)]
g = np.linspace(120, 210, 721)
G1, G2 = np.meshgrid(g, g, indexing='ij')
logpost = -0.5 * ((G1 - m0p) ** 2 + (G2 - m0p) ** 2) / s0p ** 2
for xi in x1:
    a1 = -0.5 * ((xi - G1) / sigma) ** 2
    a2 = -0.5 * ((xi - G2) / sigma) ** 2
    mx = np.maximum(a1, a2)
    logpost += mx + np.log(0.5 * np.exp(a1 - mx) + 0.5 * np.exp(a2 - mx))
post = np.exp(logpost - logpost.max())
post /= post.sum()
e1, e2 = float((post * G1).sum()), float((post * G2).sum())
assert abs(e1 - e2) < 1e-9
p_lo = float(post[G1 < G2].sum())
p_hi = float(post[G1 > G2].sum())
assert abs(p_lo - p_hi) < 1e-9
# ordered summary: the posterior mean of the smaller and of the larger mean
lo_mean = float((post * np.minimum(G1, G2)).sum())
hi_mean = float((post * np.maximum(G1, G2)).sum())
print('seed 1 sample mean', round(float(x1.mean()), 2), 'posterior means', round(e1, 2), round(e2, 2),
      'ordered', round(lo_mean, 2), round(hi_mean, 2))
S('seed1 sample mean', float(x1.mean()), 1)
S('posterior mean each', e1, 1)
S('ordered low', lo_mean, 1)
S('ordered high', hi_mean, 1)

# ---- 10. worked problems -----------------------------------------------------------------------
# Problem 1: one EM iteration on x = 1, 2, 4, 5 from means 1 and 5, variances 1, equal weights
x = np.array([1.0, 2.0, 4.0, 5.0])
r1 = 1 / (1 + np.exp(((x - 1) ** 2 - (x - 5) ** 2) / 2))
for xi, ri in zip(x, r1):
    print(f'P1: x = {xi:g}: r1 = {ri:.5f}')
    S(f'P1 r1 at {xi:g}', ri, 5)
N1 = float(r1.sum())
assert abs(N1 - 2) < 1e-15
mu1 = float(r1 @ x) / N1
v1 = float(r1 @ (x - mu1) ** 2) / N1
print('P1: N1', N1, 'mu1', mu1, 'var1', v1, 'mu2', 6 - mu1)
S('P1 mu1', mu1, 4)
S('P1 mu2', 6 - mu1, 4)
S('P1 var', v1, 4)


def ll1(x, a, m, v):
    dens = np.add(*[a[k] * np.exp(-(x - m[k]) ** 2 / (2 * v[k])) / np.sqrt(2 * np.pi * v[k]) for k in range(2)])
    return float(np.sum(np.log(dens)))


L0 = ll1(x, [0.5, 0.5], [1.0, 5.0], [1.0, 1.0])
Lnew = ll1(x, [0.5, 0.5], [mu1, 6 - mu1], [v1, v1])
print('P1: loglik', L0, '->', Lnew)
assert Lnew > L0
S('P1 L0', L0, 3)
S('P1 L1', Lnew, 3)
# Problem 2: k-means is not equivariant; four points
pts = [(0, 0), (0, 1), (10, 0), (10, 1)]


def rss(groups, scale):
    tot = Fr(0)
    for g in groups:
        cx = sum(Fr(pts[i][0]) for i in g) / len(g)
        cy = sum(Fr(pts[i][1]) * scale for i in g) / len(g)
        tot += sum((Fr(pts[i][0]) - cx) ** 2 + (Fr(pts[i][1]) * scale - cy) ** 2 for i in g)
    return tot


by_x, by_y = [(0, 1), (2, 3)], [(0, 2), (1, 3)]
for scale in (1, 100):
    print(f'P2: y scaled by {scale}: RSS split by x {rss(by_x, scale)}, split by y {rss(by_y, scale)}')
assert rss(by_x, 1) == 1 and rss(by_y, 1) == 100 and rss(by_x, 100) == 10000 and rss(by_y, 100) == 100
diag = [(0, 3), (1, 2)]
assert rss(diag, 1) == 101 and rss(diag, 100) == 10100
for lone in range(4):
    rest = tuple(i for i in range(4) if i != lone)
    assert rss([(lone,), rest], 1) == Fr(202, 3) and rss([(lone,), rest], 100) == Fr(20200, 3)
# Problem 3: parameter counts and the BIC comparison of K = 4 and 5
for K in (4, 5):
    full, diag, sph = (K - 1) + K * p + K * p * (p + 1) // 2, (K - 1) + 2 * K * p, (K - 1) + K * (p + 1)
    print(f'P3: K={K}: full {full}, diagonal {diag}, spherical {sph}')
dB = bic[4][2] - bic[5][2]
print('P3: BIC(4) - BIC(5) =', dB, 'exp(diff/2) =', math.exp(dB / 2))
S('P3 BIC diff', dB, 1)
S('P3 BIC diff 2dp', dB, 2)
S('P3 half diff', dB / 2, 3)
S('P3 odds', math.exp(dB / 2), 2)
dL = bic[5][0] - bic[4][0]
S('P3 loglik gain', dL, 1)
S('P3 penalty', 6 * math.log(n) / 2, 1)

page.done()
