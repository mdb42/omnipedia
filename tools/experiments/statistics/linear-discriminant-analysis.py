"""Numbers for the library article linear-discriminant-analysis (Multivariate Statistics unit).

System Python (NumPy, SciPy, pandas, scikit-learn for logistic regression only). Data: NHANES 2017-2018
adults through mvbdata.adults() (pinned CDC files). Classes: sex (RIAGENDR). Runs in a few minutes.

Part 1  The population: the 5,176 adults with height and weight (the same adults as lmdata.nhanes_lm()),
        class proportions, means, covariance matrices, the pooled (within-class) covariance with divisor
        N; Mahalanobis distance between the class means; the normal-theory error of the population LDA
        rule (Theorem 2 of the article) against its actual error in the population; the same for QDA.
Part 2  The running sample: 20 men and 20 women drawn without replacement (default_rng(1)): plug-in
        estimates (divisor n - K for the pooled covariance), the discriminant direction and threshold,
        Fisher's criterion, the two-sample T^2 = 10 D^2, training error and error on the other 5,136
        adults; QDA on the same sample; least squares on a +-1 class code (direction and rule).
Part 3  Ten-fold cross-validation on the whole population, 30 seeds (StratifiedKFold(shuffle=True,
        random_state=seed)): LDA, QDA, logistic regression (unpenalized), Gaussian naive Bayes, on (a)
        height and weight, (b) six body measures (height, weight, waist, arm circumference, upper leg
        length, arm length; 4,919 adults with all six). Median and IQR of the CV error over the seeds.
Part 4  Learning curves: training sets of n = 10, 20, 40, 100, 400 adults (n/2 of each sex, drawn without
        replacement), tested on all the other adults of the same dataset; for each of 30 seeds
        (default_rng(50_000 + 10_000 * dataset + 100 * n + seed), dataset 0 or 1) 20 training sets, whose mean error is
        the seed's value; median and IQR over the seeds. Counts training sets that are linearly separable
        (logistic estimate does not exist), by a linear program.
Part 5  Worked problems.
Writes data/linear-discriminant-analysis.json for the figure. Checks every shown value against the
article (pass --draft to print without checking while the article is missing).
"""
import json
import math
import os
import sys
import warnings
from fractions import Fraction

import numpy as np
from scipy import stats
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import mvbdata  # noqa: E402
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import StratifiedKFold  # noqa: E402

SLUG = 'linear-discriminant-analysis'
page = Page(SLUG, allow_missing='--draft' in sys.argv)
SEEDS = range(30)
out = {}


def show(label, value, places, **kw):
    return page.show(label, value, places, **kw)


# ------------------------------------------------------------------ classifiers (numpy)
def lda_fit(X, y, divisor='n-K'):
    """Plug-in LDA. y in {0, 1}. Returns (w, c): classify 1 when w.x + c > 0."""
    m0, m1 = X[y == 0].mean(0), X[y == 1].mean(0)
    n0, n1 = (y == 0).sum(), (y == 1).sum()
    W = (X[y == 0] - m0).T @ (X[y == 0] - m0) + (X[y == 1] - m1).T @ (X[y == 1] - m1)
    S = W / ((n0 + n1 - 2) if divisor == 'n-K' else (n0 + n1))
    w = np.linalg.solve(S, m1 - m0)
    c = -w @ (m0 + m1) / 2 + math.log(n1 / n0)
    return w, c


def lda_err(model, X, y):
    w, c = model
    return np.mean(((X @ w + c) > 0).astype(int) != y)


def qda_fit(X, y):
    par = []
    for k in (0, 1):
        Xk = X[y == k]
        S = np.cov(Xk.T)
        par.append((Xk.mean(0), np.linalg.inv(S), np.linalg.slogdet(S)[1], math.log(len(Xk) / len(X))))
    return par


def qda_score(par, X):
    sc = []
    for m, Si, ld, lp in par:
        D = X - m
        sc.append(-0.5 * ld - 0.5 * np.einsum('ij,jk,ik->i', D, Si, D) + lp)
    return sc[1] - sc[0]


def qda_err(par, X, y):
    return np.mean((qda_score(par, X) > 0).astype(int) != y)


def gnb_fit(X, y):
    par = []
    for k in (0, 1):
        Xk = X[y == k]
        par.append((Xk.mean(0), Xk.var(0, ddof=1), math.log(len(Xk) / len(X))))
    return par


def gnb_err(par, X, y):
    sc = []
    for m, v, lp in par:
        sc.append(-0.5 * np.log(v).sum() - 0.5 * (((X - m) ** 2) / v).sum(1) + lp)
    return np.mean(((sc[1] - sc[0]) > 0).astype(int) != y)


def logit_fit(X, y):
    mu, sdv = X.mean(0), X.std(0)
    m = LogisticRegression(penalty=None, max_iter=20_000, tol=1e-10).fit((X - mu) / sdv, y)
    return m, mu, sdv


def logit_err(model, X, y):
    m, mu, sdv = model
    return np.mean(m.predict((X - mu) / sdv) != y)


def separable(X, y):
    """True if some (w, b) has s_i (w.x_i + b) >= 1 for all i (s = +-1): a linear program."""
    s = 2 * y - 1
    n, p = X.shape
    Z = (X - X.mean(0)) / X.std(0)
    A_ub = -s[:, None] * np.column_stack([Z, np.ones(n)])
    r = linprog(np.zeros(p + 1), A_ub=A_ub, b_ub=-np.ones(n), bounds=[(None, None)] * (p + 1), method='highs')
    return r.status == 0


FITS = {'LDA': (lda_fit, lda_err), 'QDA': (qda_fit, qda_err), 'logistic': (logit_fit, logit_err),
        'naive Bayes': (gnb_fit, gnb_err)}

# ------------------------------------------------------------------ Part 1
print('=== Part 1: the population ===')
A = mvbdata.adults()
H = A.dropna(subset=['height', 'weight']).reset_index(drop=True)
assert len(H) == 5176
show('N', len(H), 0, near='height and weight')
X2 = H[['height', 'weight']].to_numpy()
y2 = (H.sex.to_numpy() == 2).astype(int)        # 1 = woman, 0 = man
Nm, Nw = (y2 == 0).sum(), (y2 == 1).sum()
show('N men', Nm, 0, section='The running example')
show('N women', Nw, 0, section='The running example')
pop = {}
for k, nm in ((0, 'men'), (1, 'women')):
    Xk = X2[y2 == k]
    m = Xk.mean(0)
    C = (Xk - m).T @ (Xk - m) / len(Xk)
    pop[k] = (m, C)
    show(f'{nm} mean height', m[0], 1, section='The running example')
    show(f'{nm} mean weight', m[1], 1, section='The running example')
    show(f'{nm} sd height', math.sqrt(C[0, 0]), 2, section='The running example')
    show(f'{nm} sd weight', math.sqrt(C[1, 1]), 2, section='The running example')
    show(f'{nm} corr', C[0, 1] / math.sqrt(C[0, 0] * C[1, 1]), 3, section='The running example')
Sw_pop = (Nm * pop[0][1] + Nw * pop[1][1]) / len(H)
dpop = pop[1][0] - pop[0][0]
D2pop = dpop @ np.linalg.solve(Sw_pop, dpop)
Dpop = math.sqrt(D2pop)
show('pop Delta', Dpop, 3)
pi_w = Nw / len(H)
cth = math.log((1 - pi_w) / pi_w)
err_theory = (pi_w * stats.norm.cdf((cth - D2pop / 2) / Dpop)
              + (1 - pi_w) * stats.norm.cdf((-cth - D2pop / 2) / Dpop))
show('normal-theory error', err_theory, 3)
show('Phi(-Delta/2)', stats.norm.cdf(-Dpop / 2), 3)
wpop = np.linalg.solve(Sw_pop, dpop)
cpop = -wpop @ (pop[0][0] + pop[1][0]) / 2 + math.log(pi_w / (1 - pi_w))
err_pop_lda = np.mean(((X2 @ wpop + cpop) > 0).astype(int) != y2)
show('pop LDA actual error', err_pop_lda, 3)
qpar_pop = [(pop[k][0], np.linalg.inv(pop[k][1]), np.linalg.slogdet(pop[k][1])[1],
             math.log((Nw if k else Nm) / len(H))) for k in (0, 1)]
err_pop_qda = np.mean((qda_score(qpar_pop, X2) > 0).astype(int) != y2)
show('pop QDA actual error', err_pop_qda, 3)
# per-class errors of the population LDA rule
pred = ((X2 @ wpop + cpop) > 0).astype(int)
show('pop LDA men misclassified', np.mean(pred[y2 == 0] != 0), 3)
show('pop LDA women misclassified', np.mean(pred[y2 == 1] != 1), 3)
out['pop'] = dict(m0=pop[0][0].tolist(), m1=pop[1][0].tolist(), S0=pop[0][1].tolist(), S1=pop[1][1].tolist())

# ------------------------------------------------------------------ Part 2
print('\n=== Part 2: 20 men and 20 women ===')
g = np.random.default_rng(1)
im = np.flatnonzero(y2 == 0)[g.choice(Nm, 20, replace=False)]
iw = np.flatnonzero(y2 == 1)[g.choice(Nw, 20, replace=False)]
idx = np.r_[im, iw]
Xs, ys = X2[idx], y2[idx]
rest = np.setdiff1d(np.arange(len(H)), idx)
m0, m1 = Xs[ys == 0].mean(0), Xs[ys == 1].mean(0)
W = (Xs[ys == 0] - m0).T @ (Xs[ys == 0] - m0) + (Xs[ys == 1] - m1).T @ (Xs[ys == 1] - m1)
Sp = W / 38
for nm, v in (('m0 h', m0[0]), ('m0 w', m0[1]), ('m1 h', m1[0]), ('m1 w', m1[1])):
    show(nm, v, 2, section='The running sample')
show('Sp11', Sp[0, 0], 2, section='The running sample')
show('Sp12', Sp[0, 1], 2, section='The running sample')
show('Sp22', Sp[1, 1], 2, section='The running sample')
w_s, c_s = lda_fit(Xs, ys)
assert abs(c_s - (-w_s @ (m0 + m1) / 2)) < 1e-9          # equal class sizes: log(n1/n0) = 0
show('w height', -w_s[0], 4, section='The running sample')
show('w weight', -w_s[1], 4, section='The running sample')
mid = (m0 + m1) / 2
show('mid h', mid[0], 2, section='The running sample')
show('mid w', mid[1], 2, section='The running sample')
show('threshold', c_s, 2, section='The running sample')
show('weight per cm', w_s[0] / w_s[1], 2, section='The running sample')
D2s = (m1 - m0) @ np.linalg.solve(Sp, m1 - m0)
show('D2 sample', D2s, 3, section='The running sample')
show('D sample', math.sqrt(D2s), 3, section='The running sample')
show('T2 sample', 10 * D2s, 2, section='The running sample')
Fs = (40 - 2 - 1) / (2 * 38) * 10 * D2s
show('F sample', Fs, 2, section='The running sample')
show('train err LDA', Fraction(int(round(40 * lda_err((w_s, c_s), Xs, ys))), 40), 3, section='The running sample')
show('test err LDA', lda_err((w_s, c_s), X2[rest], y2[rest]), 3, section='The running sample')
show('N rest', len(rest), 0, section='The running sample')
qs = qda_fit(Xs, ys)
show('test err QDA', qda_err(qs, X2[rest], y2[rest]), 3, section='The running sample')
show('train err QDA', Fraction(int(round(40 * qda_err(qs, Xs, ys))), 40), 3, section='The running sample')
# Fisher criterion: J(a) = (a.d)^2 / a'Sp a; check the maximum on a grid of directions
d_s = m1 - m0
ang = np.linspace(0, np.pi, 100001)
G = np.column_stack([np.cos(ang), np.sin(ang)])
J = (G @ d_s) ** 2 / np.einsum('ij,jk,ik->i', G, Sp, G)
assert abs(J.max() - D2s) < 1e-6 * D2s
a_best = G[np.argmax(J)]
assert abs(a_best[1] / a_best[0] - w_s[1] / w_s[0]) < 1e-3 * abs(w_s[1] / w_s[0])
# the Euclidean nearest-centroid rule (Rocchio) on the same sample
w_r = m1 - m0
c_r = -w_r @ mid
show('rocchio test err', np.mean(((X2[rest] @ w_r + c_r) > 0).astype(int) != y2[rest]), 3,
     section='The running sample')
# least squares on a +-1 code with intercept
code = np.where(ys == 1, 1.0, -1.0)
Xd = np.column_stack([np.ones(40), Xs])
beta = np.linalg.lstsq(Xd, code, rcond=None)[0]
ratio = beta[1:] / w_s
assert abs(ratio[0] - ratio[1]) < 1e-9 * abs(ratio[0]) and ratio[0] > 0
pred_ls = (Xd @ beta > 0).astype(int)
pred_lda = ((Xs @ w_s + c_s) > 0).astype(int)
assert np.array_equal(pred_ls, pred_lda)
assert np.array_equal((np.column_stack([np.ones(len(rest)), X2[rest]]) @ beta > 0).astype(int),
                      ((X2[rest] @ w_s + c_s) > 0).astype(int))
show('ls slope h', beta[1], 5, section='Worked problems')
show('ls slope w', beta[2], 5, section='Worked problems')
show('ls/lda ratio', ratio[0], 4, section='Worked problems')
Tssp = (Xs - Xs.mean(0)).T @ (Xs - Xs.mean(0))
cc = 20 * 20 / 40
show('scale 1 + c D2', 1 + cc * (d_s @ np.linalg.solve(W, d_s)), 4, section='Worked problems')
assert abs(ratio[0] - (cc * 2 / (1 + cc * (d_s @ np.linalg.solve(W, d_s)))) / 38) < 1e-9
out['sample'] = dict(X=Xs.tolist(), y=ys.tolist(), w=w_s.tolist(), c=c_s,
                     qda=[(m.tolist(), Si.tolist(), ld, lp) for m, Si, ld, lp in qs])

# ------------------------------------------------------------------ Part 3
print('\n=== Part 3: ten-fold cross-validation, 30 seeds ===')
SIX = ['height', 'weight', 'waist', 'arm_circ', 'leg', 'arm_len']
H6 = A.dropna(subset=SIX).reset_index(drop=True)
show('N six', len(H6), 0)
X6 = H6[SIX].to_numpy()
y6 = (H6.sex.to_numpy() == 2).astype(int)
DATA = {'two': (X2, y2), 'six': (X6, y6)}
cv = {}
for dname, (X, y) in DATA.items():
    for mname, (fit, err) in FITS.items():
        vals = []
        for s in SEEDS:
            wrong = 0
            for tr, te in StratifiedKFold(10, shuffle=True, random_state=s).split(X, y):
                wrong += int(round(err(fit(X[tr], y[tr]), X[te], y[te]) * len(te)))
            vals.append(sd.share(wrong, len(y)))
        med, q1, q3 = sd.median_iqr(vals)
        cv[(dname, mname)] = (med, q1, q3)
        print(f'{dname:4s} {mname:12s} {med:.4f} ({q1:.4f}-{q3:.4f})')
        page.text(f'cv {dname} {mname}', f'{med:.4f} ({q1:.4f} to {q3:.4f})', section='Cross-validated error')
out['cv'] = {f'{a} {b}': [float(v) for v in t] for (a, b), t in cv.items()}

# ------------------------------------------------------------------ Part 4
print('\n=== Part 4: learning curves ===')
NS = (10, 20, 40, 100, 400)
DRAWS = 20
lc = {}
for di, (dname, (X, y)) in enumerate(DATA.items()):
    i0, i1 = np.flatnonzero(y == 0), np.flatnonzero(y == 1)
    for n in NS:
        per_seed = {'LDA': [], 'logistic': []}
        sep_count = 0
        for s in SEEDS:
            rng = np.random.default_rng(50_000 + 10_000 * di + 100 * n + s)
            e = {'LDA': [], 'logistic': []}
            for _ in range(DRAWS):
                tr = np.r_[rng.choice(i0, n // 2, replace=False), rng.choice(i1, n // 2, replace=False)]
                te = np.setdiff1d(np.arange(len(y)), tr)
                for mname in e:
                    fit, err = FITS[mname]
                    e[mname].append(err(fit(X[tr], y[tr]), X[te], y[te]))
                sep_count += separable(X[tr], y[tr])
            for mname in e:
                per_seed[mname].append(float(np.mean(e[mname])))
        lc[(dname, n)] = {k: sd.median_iqr(v) for k, v in per_seed.items()}
        lc[(dname, n)]['sep'] = sep_count
        r = lc[(dname, n)]
        print(f'{dname:4s} n {n:4d}  LDA {r["LDA"][0]:.4f} ({r["LDA"][1]:.4f}-{r["LDA"][2]:.4f})  '
              f'logistic {r["logistic"][0]:.4f} ({r["logistic"][1]:.4f}-{r["logistic"][2]:.4f})  '
              f'separable {sep_count} of {30 * DRAWS}')
        page.text(f'lc {dname} {n}',
                  f'| {n} | {r["LDA"][0]:.3f} ({r["LDA"][1]:.3f} to {r["LDA"][2]:.3f}) | '
                  f'{r["logistic"][0]:.3f} ({r["logistic"][1]:.3f} to {r["logistic"][2]:.3f}) | {sep_count} |',
                  section='Learning curves')
out['lc'] = {f'{a} {b}': {k: (v if k == 'sep' else [float(x) for x in v]) for k, v in t.items()}
             for (a, b), t in lc.items()}

# ------------------------------------------------------------------ Part 5
print('\n=== Part 5: worked problems ===')
# Problem 1: mu1 = (0, 0), mu2 = (2, 0), Sigma = [[2, 1], [1, 2]], equal priors
Sig = [[Fraction(2), Fraction(1)], [Fraction(1), Fraction(2)]]
detS = Sig[0][0] * Sig[1][1] - Sig[0][1] ** 2
Sinv = [[Sig[1][1] / detS, -Sig[0][1] / detS], [-Sig[1][0] / detS, Sig[0][0] / detS]]
dd = [Fraction(2), Fraction(0)]
wv = [Sinv[0][0] * dd[0] + Sinv[0][1] * dd[1], Sinv[1][0] * dd[0] + Sinv[1][1] * dd[1]]
D2 = wv[0] * dd[0] + wv[1] * dd[1]
page.text('P1 w', f'({wv[0]}, {wv[1]})', section='Worked problems')
page.text('P1 D2', str(D2), section='Worked problems')
show('P1 Delta', math.sqrt(D2), 4, section='Worked problems')
show('P1 err', stats.norm.cdf(-math.sqrt(D2) / 2), 4, section='Worked problems')
show('P1 rocchio err', stats.norm.cdf(-1 / math.sqrt(2)), 4, section='Worked problems')
show('P1 rocchio z', 1 / math.sqrt(2), 4, section='Worked problems')
show('P1 Delta/2', math.sqrt(D2) / 2, 4, section='Worked problems')
# with prior 0.8 on class 1: threshold shifts by ln(0.8/0.2) = ln 4
cpr = math.log(4)
e1 = stats.norm.cdf((-cpr - float(D2) / 2) / math.sqrt(D2))     # class 1 misclassified
e2 = stats.norm.cdf((cpr - float(D2) / 2) / math.sqrt(D2))      # class 2 misclassified
show('P1 ln4', cpr, 4, section='Worked problems')
show('P1 e1', e1, 4, section='Worked problems')
show('P1 e2', e2, 4, section='Worked problems')
show('P1 total', 0.8 * e1 + 0.2 * e2, 4, section='Worked problems')
show('P1 equal-prior rule under 0.8', stats.norm.cdf(-math.sqrt(D2) / 2), 4, section='Worked problems')
# Problem 3: QDA in one dimension: height, population moments (divisor N), priors = population shares
(mm, Cm), (mw, Cw) = pop[0], pop[1]
mu_m, s2_m, mu_w, s2_w = mm[0], Cm[0, 0], mw[0], Cw[0, 0]
pm, pw = Nm / len(H), Nw / len(H)
# woman when ln(pw) - 0.5 ln s2_w - (x - mu_w)^2/(2 s2_w) > ln(pm) - 0.5 ln s2_m - (x - mu_m)^2/(2 s2_m)
a2 = -1 / (2 * s2_w) + 1 / (2 * s2_m)
a1 = mu_w / s2_w - mu_m / s2_m
a0 = (-mu_w ** 2 / (2 * s2_w) + mu_m ** 2 / (2 * s2_m) + math.log(pw / pm) - 0.5 * math.log(s2_w / s2_m))
roots = np.sort(np.roots([a2, a1, a0]).real)
show('P3 mu_m', mu_m, 2, section='Worked problems')
show('P3 sd_m', math.sqrt(s2_m), 3, section='Worked problems')
show('P3 mu_w', mu_w, 2, section='Worked problems')
show('P3 sd_w', math.sqrt(s2_w), 3, section='Worked problems')
show('P3 pw', pw, 4, section='Worked problems')
show('P3 a2', a2, 6, section='Worked problems')
show('P3 a1', a1, 5, section='Worked problems')
show('P3 a0', a0, 3, section='Worked problems')
show('P3 root lo', roots[0], 1, section='Worked problems')
show('P3 root hi', roots[1], 2, section='Worked problems')
h = H.height.to_numpy()
show('P3 min height', h.min(), 1, section='Worked problems')
# LDA in one dimension (pooled variance) for comparison
s2p = (Nm * s2_m + Nw * s2_w) / len(H)
cut = (mu_m + mu_w) / 2 + s2p * math.log(pw / pm) / (mu_w - mu_m) * -1
# woman when x < cut: check by direct comparison
lw = lambda x: math.log(pw) - (x - mu_w) ** 2 / (2 * s2p)   # noqa: E731
lm = lambda x: math.log(pm) - (x - mu_m) ** 2 / (2 * s2p)   # noqa: E731
assert lw(cut - 1e-6) > lm(cut - 1e-6) and lw(cut + 1e-6) < lm(cut + 1e-6)
show('P3 LDA cut', cut, 2, section='Worked problems')
show('P3 err QDA 1d', np.mean(((h > roots[0]) & (h < roots[1])).astype(int) != y2), 4, section='Worked problems')
show('P3 err LDA 1d', np.mean((h < cut).astype(int) != y2), 4, section='Worked problems')

# claims made in the text about the experiments
show('pop Delta/2', Dpop / 2, 2, near='whose means differ')
for dn in ('two', 'six'):
    assert abs(float(cv[(dn, 'LDA')][0]) - float(cv[(dn, 'logistic')][0])) < 0.0015   # "about a thousandth"
    assert min(cv, key=lambda k: float(cv[k][0]) if k[0] == dn else 9)[1] == 'QDA'      # QDA best
    assert max(cv, key=lambda k: float(cv[k][0]) if k[0] == dn else -9)[1] == 'naive Bayes'
    for n in (20, 40, 100):                                                             # LDA ahead, 20 to 100
        assert lc[(dn, n)]['LDA'][0] < lc[(dn, n)]['logistic'][0]
    assert abs(lc[(dn, 400)]['LDA'][0] - lc[(dn, 400)]['logistic'][0]) < 0.001         # within a thousandth
assert float(cv[('six', 'naive Bayes')][0]) > float(cv[('two', 'naive Bayes')][0])
gap = max(lc[(dn, n)]['logistic'][0] - lc[(dn, n)]['LDA'][0] for dn in ('two', 'six') for n in (20, 40, 100))
show('largest LDA advantage (points)', 100 * gap, 1, near='percentage points')
assert lc[('six', 10)]['LDA'][0] > lc[('six', 10)]['logistic'][0]

path = os.path.join(HERE, 'data', f'{SLUG}.json')
with open(path, 'w', encoding='utf-8') as fh:
    json.dump(out, fh, indent=1)
print('wrote', path)
page.done()
