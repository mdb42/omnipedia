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
