"""Numbers for the Library article introduction-to-supervised-learning.

1. The simulated two-class mixture of dsdata.MIXTURE: the Bayes error rate by numerical
   integration of min(pi0 f0, pi1 f1) on a fine grid, checked by Monte Carlo; one training set of
   100 cases per class (seed 742) and a test set of 20,000 (seed 743); the Bayes classifier,
   logistic regression, 15-nearest neighbors and Gaussian naive Bayes fitted to it, with training
   and test error; then mean and standard deviation of the test error over 100 training sets.
2. The regression function: for one input value of the mixture, the expected squared error of
   predicting a constant c is smallest at c = Pr(Y = 1 | X = x).
3. Gaussian naive Bayes worked by hand on the wine data (Aeberhard and Forina; scikit-learn's
   load_wine), two inputs (alcohol, flavanoids), stratified 70/30 split (seed 742): class means and
   standard deviations, the densities and posterior for one test wine, checked against GaussianNB;
   within-class correlation of the two inputs; test accuracy; and 10-fold cross-validated accuracy
   of naive Bayes, logistic regression and 15-nearest neighbors on all 13 inputs.
4. Review pass (Nov 2026), after the JSON is written: the worked problems. The naive Bayes log
   scores and boundary coefficients for the test wine, and the same classifier with pooled
   variances; QDA, LDA and a three-component spherical mixture per class on the 100 training sets;
   the exact error of the best straight line, against logistic regression fitted to 200,000
   instances and the exact error of the 100 fitted logistic lines. The review pass asserts the numbers it adds.
5. Fix round (Dec 2026), appended: paired t-tests over the 100 training sets with Holm's step-down correction,
   and asserts for the page's other numbers (wine estimates, densities, correlations, accuracies, the
   cross-validation, the one-set errors and the page's arithmetic on printed values).
Writes data/introduction-to-supervised-learning.json for tools/figures/introduction-to-supervised-learning.py.

Run: python tools/experiments/data-science/introduction-to-supervised-learning.py
"""
import os
import sys
import warnings

import numpy as np
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import mixture_density, mixture_posterior, mixture_sample, save  # noqa: E402

warnings.filterwarnings('ignore')
out = {}

# ---------------------------------------------------------------- 1. Bayes classifier
print('== 1. Simulated mixture: the Bayes classifier')
g = np.linspace(-4.5, 5.5, 1001)
h = g[1] - g[0]
GX, GY = np.meshgrid(g, g)
P = np.c_[GX.ravel(), GY.ravel()]
f0, f1 = mixture_density(P, 0), mixture_density(P, 1)
bayes_err = np.sum(np.minimum(0.5 * f0, 0.5 * f1)) * h * h
print(f'probability mass on grid {np.sum(0.5 * f0 + 0.5 * f1) * h * h:.6f}')
print(f'Bayes error rate (integration) {bayes_err:.4f}')
Xmc, ymc = mixture_sample(500_000, np.random.default_rng(1))
pmc = mixture_posterior(Xmc)
print(f'Bayes error rate (Monte Carlo, 1,000,000 cases) {np.mean((pmc > 0.5) != ymc):.4f}; '
      f'mean of 1 - max posterior {np.mean(np.minimum(pmc, 1 - pmc)):.4f}')
out['bayes_err'] = bayes_err

rng = np.random.default_rng(742)
Xtr, ytr = mixture_sample(100, rng)
Xte, yte = mixture_sample(10_000, np.random.default_rng(743))


def models():
    return {
        'logistic': LogisticRegression(),
        '15-NN': KNeighborsClassifier(15),
        'naive Bayes': GaussianNB(),
    }


print(f'one training set: {len(ytr)} cases; test set {len(yte)} cases')
bayes_tr = np.mean((mixture_posterior(Xtr) > 0.5) != ytr)
bayes_te = np.mean((mixture_posterior(Xte) > 0.5) != yte)
print(f'  Bayes classifier: training error {bayes_tr:.3f}, test error {bayes_te:.4f}')
one = {'Bayes': [bayes_tr, bayes_te]}
fitted = {}
for name, m in models().items():
    m.fit(Xtr, ytr)
    fitted[name] = m
    a, b = np.mean(m.predict(Xtr) != ytr), np.mean(m.predict(Xte) != yte)
    one[name] = [a, b]
    print(f'  {name:12s}: training error {a:.3f}, test error {b:.4f}')
out['one'] = one

# decision boundaries on a coarse grid for the figure
gx = np.linspace(-3, 4.5, 121)
gy = np.linspace(-3, 4.5, 121)
FX, FY = np.meshgrid(gx, gy)
FP = np.c_[FX.ravel(), FY.ravel()]
out['grid'] = {'x': gx.tolist(), 'y': gy.tolist(),
               'bayes': mixture_posterior(FP).reshape(FX.shape).round(3).tolist(),
               'logistic': fitted['logistic'].predict_proba(FP)[:, 1].reshape(FX.shape).round(3).tolist(),
               'knn': fitted['15-NN'].predict_proba(FP)[:, 1].reshape(FX.shape).round(3).tolist()}
out['train'] = {'x': Xtr.round(3).tolist(), 'y': ytr.tolist()}

print('100 training sets of 200 cases (seeds 1000-1099), same test set:')
reps = {k: [] for k in ['logistic', '15-NN', 'naive Bayes']}
for r in range(100):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    for name, m in models().items():
        reps[name].append(np.mean(m.fit(Xr, yr).predict(Xte) != yte))
out['reps'] = {}
for name, v in reps.items():
    v = np.array(v)
    out['reps'][name] = [v.mean(), v.std(ddof=1), v.min()]
    print(f'  {name:12s}: mean test error {v.mean():.4f}, SD {v.std(ddof=1):.4f}, '
          f'min {v.min():.4f}, max {v.max():.4f}')

# ---------------------------------------------------------------- 2. regression function
print('\n== 2. The regression function at one point')
x0 = np.array([[0.5, 0.5]])
p0 = mixture_posterior(x0)[0]
cs = np.linspace(0, 1, 101)
risk = p0 * (1 - cs) ** 2 + (1 - p0) * cs ** 2
print(f'Pr(Y=1 | x = (0.5, 0.5)) = {p0:.4f}; expected squared error of predicting c is smallest at '
      f'c = {cs[np.argmin(risk)]:.2f} (grid of 0.01), value {risk.min():.4f} = p(1-p) = {p0 * (1 - p0):.4f}')
for c in (0, 0.5, 1):
    print(f'  c = {c}: expected squared error {p0 * (1 - c) ** 2 + (1 - p0) * c ** 2:.4f}')
out['x0'] = [p0, p0 * (1 - p0)]

# ---------------------------------------------------------------- 3. Gaussian naive Bayes on wine
print('\n== 3. Gaussian naive Bayes on the wine data')
w = load_wine()
X, y = w.data, w.target
names = list(w.feature_names)
print('classes', np.bincount(y), 'features', names)
j = [names.index('alcohol'), names.index('flavanoids')]
Xa_tr, Xa_te, ya_tr, ya_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=742)
print(f'training {len(ya_tr)} ({np.bincount(ya_tr)}), test {len(ya_te)} ({np.bincount(ya_te)})')
Xtr2, Xte2 = Xa_tr[:, j], Xa_te[:, j]
nb = GaussianNB().fit(Xtr2, ya_tr)
prior = np.bincount(ya_tr) / len(ya_tr)
mu = np.array([Xtr2[ya_tr == k].mean(0) for k in range(3)])
sd = np.array([Xtr2[ya_tr == k].std(0, ddof=0) for k in range(3)])     # maximum likelihood (divide by n_k)
print('priors', prior.round(4))
for k in range(3):
    print(f'  cultivar {k + 1}: alcohol mean {mu[k, 0]:.3f} sd {sd[k, 0]:.3f}; flavanoids mean {mu[k, 1]:.3f} '
          f'sd {sd[k, 1]:.3f}')
print('GaussianNB var_smoothing adds', nb.epsilon_, 'to every variance (negligible here)')
# a test wine whose cultivar is not obvious from either input alone
post_all = nb.predict_proba(Xte2)
amb = np.argsort(post_all.max(1))
pick = None
for i in amb:
    if nb.predict(Xte2[i:i + 1])[0] == ya_te[i]:
        pick = i
        break
x = Xte2[pick]
print(f'test wine #{pick}: alcohol {x[0]}, flavanoids {x[1]}, true cultivar {ya_te[pick] + 1}')


def npdf(v, m, s):
    return np.exp(-(v - m) ** 2 / (2 * s ** 2)) / (np.sqrt(2 * np.pi) * s)


dens = npdf(x[None, :], mu, sd)
score = prior * dens.prod(1)
post = score / score.sum()
rows = []
for k in range(3):
    rows.append([prior[k], dens[k, 0], dens[k, 1], score[k], post[k]])
    print(f'  cultivar {k + 1}: prior {prior[k]:.4f}  f(alcohol) {dens[k, 0]:.4f}  f(flav) {dens[k, 1]:.4f}  '
          f'product {score[k]:.5f}  posterior {post[k]:.4f}')
print('  GaussianNB predict_proba', nb.predict_proba(x[None, :]).round(4))
out['wine_example'] = {'x': x.tolist(), 'true': int(ya_te[pick]), 'mu': mu.tolist(), 'sd': sd.tolist(),
                       'rows': rows}
for k in range(3):
    r = np.corrcoef(Xtr2[ya_tr == k].T)[0, 1]
    print(f'  within-class correlation of alcohol and flavanoids, cultivar {k + 1}: {r:.3f}')
print(f'2-input naive Bayes: training accuracy {nb.score(Xtr2, ya_tr):.3f}, test accuracy {nb.score(Xte2, ya_te):.3f}')
nb13 = GaussianNB().fit(Xa_tr, ya_tr)
print(f'13-input naive Bayes: test accuracy {nb13.score(Xa_te, ya_te):.3f} ({np.sum(nb13.predict(Xa_te) != ya_te)} errors)')
cc = np.array([np.corrcoef(Xa_tr[ya_tr == k].T) for k in range(3)])
iu = np.triu_indices(13, 1)
absr = np.abs(cc[:, iu[0], iu[1]])
print(f'within-class |correlations| among the 13 inputs: median {np.median(absr):.3f}, max {absr.max():.3f}; '
      f'share above 0.5: {np.mean(absr > 0.5):.3f}')
skf = StratifiedKFold(10, shuffle=True, random_state=0)
cvres = {}
for name, m in [('naive Bayes', GaussianNB()),
                ('logistic', make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))),
                ('15-NN', make_pipeline(StandardScaler(), KNeighborsClassifier(15))),
                ('15-NN, unscaled', KNeighborsClassifier(15))]:
    s = cross_val_score(m, X, y, cv=skf)
    cvres[name] = [s.mean(), s.std(ddof=1)]
    print(f'  10-fold CV accuracy, 13 inputs, {name:16s}: {s.mean():.3f} (fold SD {s.std(ddof=1):.3f})')
out['wine_cv'] = cvres

save('introduction-to-supervised-learning', out)

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402

from scipy.optimize import minimize  # noqa: E402
from scipy.stats import norm  # noqa: E402
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis  # noqa: E402
from sklearn.mixture import GaussianMixture  # noqa: E402

from dsdata import MIXTURE  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(bayes_err, 4) == 0.1816
assert [rnd(v, 4) for v in post] == [0.4045, 0.5569, 0.0386]
assert rnd(out['x0'][0], 4) == 0.8126 and rnd(out['x0'][1], 4) == 0.1523
assert rnd(out['reps']['logistic'][0], 4) == 0.2928 and rnd(out['reps']['naive Bayes'][0], 4) == 0.2820
assert rnd(out['reps']['15-NN'][0], 4) == 0.1997

# Worked problem 1: the naive Bayes boundary is quadratic, and linear when variances are shared.
# log(pi_k f_k(x)) = log pi_k - sum_j [log(sqrt(2 pi) s_jk) + (x_j - m_jk)^2 / (2 s_jk^2)].
print('Problem 1: log scores, quadratic coefficients, pooled variances')
var = sd ** 2
logs = np.log(prior) - np.sum(np.log(np.sqrt(2 * np.pi) * sd) + (x[None, :] - mu) ** 2 / (2 * var), axis=1)
print('  log(pi_k f_k(x)) =', logs.round(4))
assert np.allclose(np.exp(logs), score)
assert [rnd(v, 4) for v in logs] == [-5.7316, -5.4119, -8.0817]
d21 = logs[1] - logs[0]
assert rnd(d21, 4) == 0.3197 and rnd(math.exp(d21), 4) == rnd(post[1] / post[0], 4) == 1.3767
a21 = 1 / (2 * var[0]) - 1 / (2 * var[1])          # coefficient of x_j^2 in log(pi_2 f_2 / pi_1 f_1)
print('  coefficient of x_j^2 in the cultivar 2 vs 1 log ratio:', a21.round(4))
assert [rnd(v, 3) for v in a21] == [0.460, 2.382]
pooled = (np.bincount(ya_tr)[:, None] * var).sum(0) / len(ya_tr)  # ML pooled within-class variance
psd = np.sqrt(pooled)
print('  pooled within-class SDs (alcohol, flavanoids):', psd.round(3))
assert [rnd(v, 3) for v in psd] == [0.477, 0.537]
logs_p = np.log(prior) - np.sum(np.log(np.sqrt(2 * np.pi) * psd) + (x[None, :] - mu) ** 2 / (2 * pooled), axis=1)
post_p = np.exp(logs_p - logs_p.max())
post_p = post_p / math.fsum(post_p)
print('  shared-variance posterior for the test wine:', post_p.round(4))
assert [rnd(v, 3) for v in post_p] == [0.422, 0.112, 0.466] and int(np.argmax(post_p)) == 2
zs = (x[None, :] - mu) / psd
print('  standardized distances with pooled SDs:', zs.round(2))
assert rnd(zs[2, 1], 2) == 1.97 and rnd(zs[1, 0], 2) == 2.78
zsep = (x[None, :] - mu) / sd
print("  standardized distances with separate SDs:", zsep.round(2))
assert rnd(zsep[2, 1], 2) == 3.66 and rnd(zsep[1, 0], 2) == 2.69
lin21 = (mu[1] - mu[0]) / pooled
assert [rnd(v, 2) for v in lin21] == [-6.93, -3.12]


def nb_predict(Z, v):
    s = np.log(prior)[None, :] - np.sum(np.log(np.sqrt(2 * np.pi * v))[None, :, :]
                                        + (Z[:, None, :] - mu[None, :, :]) ** 2 / (2 * v[None, :, :]), axis=2)
    return np.argmax(s, axis=1)


acc_sep = np.mean(nb_predict(Xte2, var) == ya_te)
acc_pool = np.mean(nb_predict(Xte2, np.tile(pooled, (3, 1))) == ya_te)
print(f'  test accuracy on 54 wines: separate variances {acc_sep:.3f}, shared {acc_pool:.3f}')
assert int(round(acc_sep * 54)) == 50 and int(round(acc_pool * 54)) == 49

# Worked problem 2: what hurts naive Bayes on the mixture. Same 100 training sets and test set as
# section 1: QDA (one normal per class, full covariance), LDA, and a three-component spherical
# normal mixture per class fitted by EM (the true form).
print('Problem 2: naive Bayes, QDA, LDA and a three-component mixture per class, 100 training sets')
p2 = {'QDA': [], 'LDA': [], 'mixture': []}
for r in range(100):
    Xr, yr = mixture_sample(100, np.random.default_rng(1000 + r))
    p2['QDA'].append(np.mean(QuadraticDiscriminantAnalysis().fit(Xr, yr).predict(Xte) != yte))
    p2['LDA'].append(np.mean(LinearDiscriminantAnalysis().fit(Xr, yr).predict(Xte) != yte))
    ll = [GaussianMixture(3, covariance_type='spherical', n_init=5, random_state=0).fit(Xr[yr == k])
          .score_samples(Xte) for k in (0, 1)]
    p2['mixture'].append(np.mean((ll[1] > ll[0]).astype(int) != yte))   # equal class sizes, equal priors
p2s = {k: (float(np.mean(v)), float(np.std(v, ddof=1))) for k, v in p2.items()}
for k, (m_, s_) in p2s.items():
    print(f'  {k:8s}: mean test error {m_:.4f} (SD {s_:.4f})')
assert rnd(p2s['QDA'][0], 4) == 0.2748 and rnd(p2s['QDA'][1], 4) == 0.0082
assert rnd(p2s['LDA'][0], 4) == 0.2895 and rnd(p2s['LDA'][1], 4) == 0.0085
assert rnd(p2s['mixture'][0], 4) == 0.1903 and rnd(p2s['mixture'][1], 4) == 0.0058
assert rnd(out['reps']['naive Bayes'][0] - p2s['QDA'][0], 4) == 0.0072

# Worked problem 3: the best straight line. For a unit vector u, u.X is normal with mean u.c and
# SD 0.6 within each round component, so the error of "class 1 when u.x > t" is exact.
print('Problem 3: the best straight line, exactly')
C0, C1 = np.array(MIXTURE['centres'][0]), np.array(MIXTURE['centres'][1])
S = MIXTURE['sd']


def line_error(theta, t):
    u = np.array([math.cos(theta), math.sin(theta)])
    e0 = math.fsum(norm.sf((t - C0 @ u) / S)) / 3        # class 0 predicted as 1
    e1 = math.fsum(norm.cdf((t - C1 @ u) / S)) / 3       # class 1 predicted as 0
    return 0.5 * (e0 + e1)


def fitted_line_error(wv, b):
    nw = math.hypot(wv[0], wv[1])
    return line_error(math.atan2(wv[1], wv[0]), -b / nw)


best = (2.0, None)
for th in np.linspace(0, 2 * np.pi, 721):
    for t in np.linspace(-4, 4, 401):
        e = line_error(th, t)
        if e < best[0]:
            best = (e, (th, t))
opt = minimize(lambda v: line_error(v[0], v[1]), best[1], method='Nelder-Mead',
               options={'xatol': 1e-10, 'fatol': 1e-13})
best_line = opt.fun
ang = math.degrees(opt.x[0]) % 360
print(f'  best line: error {best_line:.4f}, normal at {ang:.1f} degrees, offset {opt.x[1]:.3f}')
assert rnd(best_line, 4) == 0.2337 and rnd(ang, 1) == 317.2 and rnd(opt.x[1], 2) == -0.72
# check the closed form against simulation on the 20,000 test instances
u = np.array([math.cos(opt.x[0]), math.sin(opt.x[0])])
assert abs(np.mean((Xte @ u > opt.x[1]).astype(int) != yte) - best_line) < 0.01
Xbig, ybig = mixture_sample(100_000, np.random.default_rng(99))
lr_big = LogisticRegression(C=1e6, max_iter=1000).fit(Xbig, ybig)
pop_lr = fitted_line_error(lr_big.coef_[0], lr_big.intercept_[0])
ex_lr = [fitted_line_error(m.coef_[0], m.intercept_[0]) for m in
         (LogisticRegression().fit(*mixture_sample(100, np.random.default_rng(1000 + r))) for r in range(100))]
mean_ex_lr = math.fsum(ex_lr) / len(ex_lr)
print(f'  logistic regression: line fitted to 200,000 instances errs at {pop_lr:.4f}; exact error of the '
      f'100 fitted lines averages {mean_ex_lr:.4f}')
assert rnd(pop_lr, 4) == 0.2927 and rnd(mean_ex_lr, 4) == 0.2947
assert rnd(best_line - bayes_err, 4) == 0.0521 and rnd(pop_lr - best_line, 4) == 0.0590
assert rnd(mean_ex_lr - pop_lr, 4) == 0.0020
assert rnd(mean_ex_lr - out['reps']['logistic'][0], 4) == 0.0019   # the shared test set's sampling error

# Review fixes: sampling variation of the large-sample line, medians and IQRs of the simulations.
lr_other = []
for sd_ in (100, 101):
    Xo, yo = mixture_sample(100_000, np.random.default_rng(sd_))
    mo = LogisticRegression(C=1e6, max_iter=1000).fit(Xo, yo)
    lr_other.append(fitted_line_error(mo.coef_[0], mo.intercept_[0]))
print('  logistic line from 200,000 instances, seeds 99, 100, 101:', [round(v, 4) for v in [pop_lr] + lr_other])


def med_iqr(v):
    q1, md, q3 = np.percentile(np.asarray(v, float), [25, 50, 75])   # quartiles by linear interpolation
    return md, q3 - q1


for name in ('15-NN', 'naive Bayes', 'logistic'):
    md, iq = med_iqr(reps[name])
    print(f'  {name:12s}: median {md:.4f}, IQR {iq:.4f}')
for name in ('QDA', 'LDA', 'mixture'):
    md, iq = med_iqr(p2[name])
    print(f'  {name:12s}: median {md:.4f}, IQR {iq:.4f}')
assert [rnd(v, 4) for v in lr_other] == [0.2926, 0.2926] and max(abs(v - pop_lr) for v in lr_other) < 0.001
mi = {k: med_iqr(reps[k]) for k in ('15-NN', 'naive Bayes', 'logistic')}
mi.update({k: med_iqr(p2[k]) for k in ('QDA', 'LDA', 'mixture')})
expect = {'15-NN': (0.1973, 0.0090), 'naive Bayes': (0.2809, 0.0103), 'logistic': (0.2926, 0.0107),
          'QDA': (0.2752, 0.0110), 'LDA': (0.2893, 0.0093), 'mixture': (0.1890, 0.0053)}
for k, (md, iq) in expect.items():
    assert rnd(mi[k][0], 4) == md and rnd(mi[k][1], 4) == iq, k

# ---------------------------------------------------------------- fix round (Dec 2026)
# Appended: paired tests over the 100 training sets with Holm's step-down correction, and asserts for numbers the
# page shows that were printed above but not yet asserted, or computed on the page from printed values. New output
# lines only; nothing above changes.
print('\n== Fix round (Dec 2026): paired tests and further checks')
from scipy.stats import ttest_rel  # noqa: E402

nchk = 0


def chk(cond, what):
    global nchk
    assert cond, what
    nchk += 1


# Paired t-tests over the 100 training sets (unit: training set, seeds 1000-1099); every set is scored on the same
# 20,000 test instances (seed 743), so the tests measure variation over training sets only.
E = {'15-NN': np.array(reps['15-NN']), 'naive Bayes': np.array(reps['naive Bayes']),
     'logistic': np.array(reps['logistic']), 'QDA': np.array(p2['QDA']), 'LDA': np.array(p2['LDA'])}
family = [('15-NN', 'naive Bayes'), ('naive Bayes', 'logistic'), ('QDA', 'naive Bayes'), ('LDA', 'logistic')]
raw = []
for a_, b_ in family:
    raw.append(ttest_rel(E[a_], E[b_]).pvalue)
order = np.argsort(raw)
holm = [0.0] * len(raw)
running = 0.0
for i, j in enumerate(order):                       # Holm step-down: running maximum of (m - i) p_(i)
    running = max(running, min(1.0, (len(raw) - i) * raw[j]))
    holm[j] = running
for (a_, b_), pr, ph in zip(family, raw, holm):
    d = E[a_] - E[b_]
    print(f'  {a_} - {b_}: mean {d.mean():.4f}, lower {int((d < 0).sum())}, higher {int((d > 0).sum())}, '
          f'tied {int((d == 0).sum())}; paired t p = {pr:.2e}, Holm p = {ph:.2e}')
D = {k: E[a_] - E[b_] for k, (a_, b_) in zip(['knn_nb', 'nb_lr', 'qda_nb', 'lda_lr'], family)}
chk(int((D['knn_nb'] < 0).sum()) == 100 and holm[0] < 1e-40, '15-NN below NB on all 100')
chk(int((D['nb_lr'] < 0).sum()) == 100 and holm[1] < 1e-40, 'NB below logistic on all 100')
chk(rnd(-D['nb_lr'].mean(), 4) == 0.0109, 'NB - logistic 0.0109')
chk([int((D['qda_nb'] < 0).sum()), int((D['qda_nb'] > 0).sum()), int((D['qda_nb'] == 0).sum())] == [86, 13, 1]
    and holm[2] < 1e-13, 'QDA vs NB 86/13/1')
chk(int((D['lda_lr'] < 0).sum()) == 98 and rnd(-D['lda_lr'].mean(), 4) == 0.0033 and holm[3] < 1e-33,
    'LDA vs logistic 98 of 100, 0.0033')

# Page arithmetic on the test wine.
chk(rnd(score.sum(), 5) == 0.00801, 'products sum 0.00801')
chk(rnd(dens[1, 1] / dens[0, 1], 0) == 40, 'flavanoid density ratio about 40')
chk(rnd(dens[0, 0] / dens[1, 0], 0) == 35, 'alcohol density ratio about 1/35')
chk(rnd(prior[1] / prior[0], 2) == 1.22, 'prior ratio 1.22')
chk(rnd(prior[1] / prior[0] * dens[1].prod() / dens[0].prod(), 4) == 1.3767, 'ratios multiply to 1.3767')
chk([rnd(post[1], 3), rnd(post[0], 3)] == [0.557, 0.405], '0.557 to 0.405')
chk([rnd(v, 2) for v in zsep[0]] == [-0.57, -2.96], 'z for cultivar 1')
chk(nb.epsilon_ < 2e-9 and rnd(nb.epsilon_ * 1e9, 4) == 1.0083, 'GaussianNB epsilon about 1e-9')

# Wine table, densities and products.
chk([rnd(v, 4) for v in prior] == [0.3306, 0.4032, 0.2661], 'priors')
chk([[rnd(v, 3) for v in row] for row in mu] == [[13.743, 2.990], [12.166, 2.089], [13.201, 0.783]], 'means')
chk([[rnd(v, 3) for v in row] for row in sd] == [[0.445, 0.389], [0.491, 0.733], [0.494, 0.289]], 'SDs')
chk([[rnd(v, 4) for v in row] for row in dens] == [[0.7631, 0.0128], [0.0215, 0.5139], [0.6809, 0.0017]], 'densities')
chk([rnd(v, 5) for v in score] == [0.00324, 0.00446, 0.00031], 'products')
chk(list(np.bincount(ya_tr)) == [41, 50, 33] and len(ya_te) == 54, 'split 124 (41/50/33) and 54')
chk(list(np.bincount(y)) == [59, 71, 48], 'wine classes 59/71/48')
chk(list(x) == [13.49, 1.84] and int(ya_te[pick]) == 1, 'test wine 13.49, 1.84, cultivar 2')

# Correlations, accuracies and cross-validation.
cors = [np.corrcoef(Xtr2[ya_tr == k].T)[0, 1] for k in range(3)]
chk([rnd(v, 3) for v in cors] == [0.489, -0.118, -0.131], 'within-cultivar correlations')
chk(rnd(np.median(absr), 3) == 0.184 and rnd(absr.max(), 3) == 0.790, 'median |r| 0.184, max 0.790')
chk(int(np.sum(nb.predict(Xte2) == ya_te)) == 50 and rnd(nb.score(Xte2, ya_te), 3) == 0.926, '0.926, 50 of 54')
chk(int(np.sum(nb13.predict(Xa_te) == ya_te)) == 52 and rnd(nb13.score(Xa_te, ya_te), 3) == 0.963, '0.963, 52 of 54')
chk([rnd(cvres[k][0], 3) for k in ('naive Bayes', 'logistic', '15-NN')] == [0.972, 0.983, 0.978], 'CV means')
chk(sorted(rnd(cvres[k][1], 3) for k in ('naive Bayes', 'logistic', '15-NN')) == [0.027, 0.029, 0.030], 'fold SDs')

# Simulated problem: Monte Carlo, one-set errors, gaps, standard error, differences from the Bayes rate.
chk(rnd(np.mean((pmc > 0.5) != ymc), 4) == 0.1810, 'Monte Carlo 0.1810')
chk(rnd(np.sum(0.5 * f0 + 0.5 * f1) * h * h, 6) == 1.0 and rnd(h, 4) == 0.01, 'grid mass and spacing')
chk([rnd(one['Bayes'][0], 3), rnd(one['Bayes'][1], 4)] == [0.185, 0.1832], 'Bayes one-set errors')
chk([rnd(one['15-NN'][0], 3), rnd(one['15-NN'][1], 4)] == [0.190, 0.2006], '15-NN one-set errors')
chk([rnd(one['naive Bayes'][0], 3), rnd(one['naive Bayes'][1], 4)] == [0.290, 0.2941], 'NB one-set errors')
chk([rnd(one['logistic'][0], 3), rnd(one['logistic'][1], 4)] == [0.290, 0.2992], 'logistic one-set errors')
chk(max(abs(a_ - b_) for a_, b_ in one.values()) < 0.02, 'training and test agree within 0.02')
chk([rnd(np.std(reps[k], ddof=1), 4) for k in ('15-NN', 'naive Bayes', 'logistic')] == [0.0090, 0.0093, 0.0094],
    'SDs over 100 sets')
chk([rnd(p0 * (1 - c) ** 2 + (1 - p0) * c ** 2, 4) for c in (0.5, 1, 0)] == [0.2500, 0.1874, 0.8126],
    'squared error at c = 0.5, 1, 0')
chk(rnd(math.sqrt(0.29 * 0.71 / 20_000), 4) == 0.0032, 'test-set sampling error 0.0032')
chk(p2s['mixture'][0] - bayes_err < 0.009, 'mixture within 0.009 of Bayes')
chk(rnd(out['reps']['15-NN'][0] - bayes_err, 3) == 0.018, '15-NN about 0.018 above Bayes')
chk(rnd(opt.x[1], 3) == -0.720, 'offset -0.720 at three decimals')
print(f'  fix round: {nchk} further checks passed')
