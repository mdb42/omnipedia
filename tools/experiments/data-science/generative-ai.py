"""Numbers for the Library article generative-ai.

1. A small generative model of images: the scikit-learn handwritten digits (load_digits; 1,797
   images of 8 x 8 pixels, gray levels 0-16; Alpaydin and Kaynak, 1998). Pixels are projected onto
   the first 20 principal components of the training images; each class is modelled as a
   multivariate normal distribution (mean and full covariance) in those 20 coordinates, and the
   class prior is its training share. This is a generative classifier: it models p(x | y) p(y).
   a. Sampling: fitted to all 1,797 images; 8 samples per class drawn with seed 0, mapped back
      to pixels and clipped to [0, 16]. For each sample, the distance to the nearest of the
      1,797 real images; for comparison, each real image's distance to its nearest other image.
   b. Density: the average log-density (natural log, in the 20 PCA coordinates, under the
      mixture over classes) of the real images and of 1,797 noise images whose pixels are
      drawn uniformly from 0-16 (seed 1).
   c. Classification, 30 stratified half splits (seeds 0-29; PCA and Gaussians fitted to the
      training half): accuracy of the generative classifier by Bayes' rule against multinomial
      logistic regression on the 64 pixels (L2, C = 1). Median and IQR.
2. Scaling-law arithmetic from Kaplan et al. (2020, eq. 1.1): L(N) = (N_c / N)^alpha_N with
   alpha_N = 0.076 and N_c = 8.8e13 non-embedding parameters; the loss ratio for a doubling and a
   tenfold increase of N, and L(N) at a few sizes (nats per token, their WebText2 test set).
Writes data/generative-ai.json for tools/figures/generative-ai.py.

Run: python tools/experiments/data-science/generative-ai.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedShuffleSplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

OUT = {}
d = load_digits()
X, Y = d.data.astype(float), d.target
K = 20


class GaussGen:
    def fit(self, X, y):
        self.pca = PCA(n_components=K, random_state=0).fit(X)
        Z = self.pca.transform(X)
        self.cls = np.unique(y)
        self.mu = [Z[y == c].mean(0) for c in self.cls]
        self.cov = [np.cov(Z[y == c], rowvar=False) for c in self.cls]
        self.logprior = np.log([np.mean(y == c) for c in self.cls])
        return self

    def joint_logpdf(self, X):
        Z = self.pca.transform(X)
        return np.column_stack([multivariate_normal(self.mu[i], self.cov[i]).logpdf(Z) + self.logprior[i]
                                for i in range(len(self.cls))])

    def predict(self, X):
        return self.cls[self.joint_logpdf(X).argmax(1)]

    def sample(self, c, n, rng):
        z = rng.multivariate_normal(self.mu[c], self.cov[c], size=n)
        return np.clip(self.pca.inverse_transform(z), 0, 16)


g = GaussGen().fit(X, Y)
print('variance explained by 20 components', round(g.pca.explained_variance_ratio_.sum(), 4))
rng = np.random.default_rng(0)
samples = np.stack([g.sample(c, 8, rng) for c in range(10)])       # (10, 8, 64)
flat = samples.reshape(-1, 64)
dist_s = np.sqrt(((flat[:, None, :] - X[None, :, :]) ** 2).sum(-1)).min(1)
D = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(-1))
np.fill_diagonal(D, np.inf)
dist_r = D.min(1)
print('nearest real image: samples median %.1f [%.1f, %.1f]; real-to-real median %.1f [%.1f, %.1f]; min sample distance %.1f'
      % (np.median(dist_s), *np.percentile(dist_s, [25, 75]), np.median(dist_r), *np.percentile(dist_r, [25, 75]), dist_s.min()))
noise = np.random.default_rng(1).uniform(0, 16, X.shape)
ll_real = logsumexp(g.joint_logpdf(X), axis=1)
ll_noise = logsumexp(g.joint_logpdf(noise), axis=1)
print('mean log-density: real %.1f, noise %.1f' % (ll_real.mean(), ll_noise.mean()))
OUT['samples'] = samples
OUT['nearest'] = dict(sample_median=np.median(dist_s), sample_q=np.percentile(dist_s, [25, 75]),
                      real_median=np.median(dist_r), real_q=np.percentile(dist_r, [25, 75]), sample_min=dist_s.min())
OUT['loglik'] = dict(real=ll_real.mean(), noise=ll_noise.mean())
OUT['var_explained'] = g.pca.explained_variance_ratio_.sum()

acc_g, acc_l = [], []
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(X, Y))
    gg = GaussGen().fit(X[tr], Y[tr])
    acc_g.append(np.mean(gg.predict(X[te]) == Y[te]))
    lr = LogisticRegression(max_iter=5000).fit(X[tr] / 16, Y[tr])
    acc_l.append(np.mean(lr.predict(X[te] / 16) == Y[te]))


def mi(v):
    q1, q2, q3 = np.percentile(np.asarray(v), [25, 50, 75])
    return dict(median=q2, q1=q1, q3=q3, iqr=q3 - q1)


OUT['classify'] = dict(generative=mi(acc_g), logistic=mi(acc_l),
                       diff=mi(np.asarray(acc_g) - np.asarray(acc_l)), gen_wins=int(np.sum(np.asarray(acc_g) > np.asarray(acc_l))))
print('generative classifier', OUT['classify']['generative'])
print('logistic regression  ', OUT['classify']['logistic'])
print('paired difference    ', OUT['classify']['diff'], 'generative better in', OUT['classify']['gen_wins'], 'of 30')

# ---------------------------------------------------------------- 2. scaling arithmetic
a, Nc = 0.076, 8.8e13
OUT['kaplan'] = dict(double=2 ** -a, ten=10 ** -a,
                     L={f'{n:.0e}': (Nc / n) ** a for n in (1e6, 1e8, 1e9, 1e10)})
print('Kaplan: doubling N multiplies loss by %.4f; tenfold by %.4f' % (2 ** -a, 10 ** -a))
print('L(N):', {k: round(v, 3) for k, v in OUT['kaplan']['L'].items()})
save('generative-ai', jsonable(OUT))
