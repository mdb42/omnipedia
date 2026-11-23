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

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(OUT['var_explained'], 3) == 0.894
assert rnd(OUT['classify']['generative']['median'], 3) == 0.981 and rnd(OUT['classify']['logistic']['median'], 3) == 0.961
assert OUT['classify']['gen_wins'] == 30 and rnd(OUT['classify']['diff']['median'], 3) == 0.019
assert rnd(OUT['loglik']['real'], 1) == -54.9 and rnd(OUT['loglik']['noise'], 1) == -105.2
assert rnd(OUT['nearest']['sample_median'], 1) == 17.4 and rnd(OUT['nearest']['real_median'], 1) == 16.1
assert rnd(OUT['kaplan']['double'], 3) == 0.949 and rnd(OUT['kaplan']['ten'], 3) == 0.839  # the page said 0.840; 10^-0.076 = 0.83946
assert [rnd(OUT['kaplan']['L'][k], 2) for k in ('1e+06', '1e+09', '1e+10')] == [4.02, 2.38, 1.99]

# Worked problem 1: the optimal discriminator and the Jensen-Shannon form of the GAN value,
# checked on a three-point distribution.
print('Problem 1: optimal discriminator D*(x) = p_data / (p_data + p_g)')
pd_ = [0.5, 0.3, 0.2]
pg_ = [0.2, 0.3, 0.5]


def value(D):
    return math.fsum(a * math.log(d) + b * math.log(1 - d) for a, b, d in zip(pd_, pg_, D))


Dstar = [a / (a + b) for a, b in zip(pd_, pg_)]
Vstar = value(Dstar)
m = [(a + b) / 2 for a, b in zip(pd_, pg_)]
kl = lambda p, q: math.fsum(x * math.log(x / y) for x, y in zip(p, q) if x > 0)
jsd = (kl(pd_, m) + kl(pg_, m)) / 2
print(f'  D* = {[round(x, 4) for x in Dstar]}, V(D*) = {Vstar:.4f}, -log 4 + 2 JSD = {-math.log(4) + 2 * jsd:.4f}, JSD = {jsd:.4f}')
assert abs(Vstar - (-math.log(4) + 2 * jsd)) < 1e-12
grid = [k / 1000 for k in range(1, 1000)]
for i in range(3):  # each coordinate maximized separately, as in the proof
    best = max(grid, key=lambda d: pd_[i] * math.log(d) + pg_[i] * math.log(1 - d))
    assert abs(best - Dstar[i]) < 1e-3
assert abs(value([0.5] * 3) - (-math.log(4))) < 1e-12
P1 = dict(Dstar=Dstar, V=Vstar, jsd=jsd)

# Worked problem 2: the number of principal components in the generative classifier.
print('Problem 2: accuracy of the Gaussian generative classifier by number of components')
KS = [5, 10, 20, 30, 40]
accK = {k: [] for k in KS}
varK = {}
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(X, Y))
    for k in KS:
        K = k
        gg = GaussGen().fit(X[tr], Y[tr])
        accK[k].append(np.mean(gg.predict(X[te]) == Y[te]))
K = 20
for k in KS:
    varK[k] = PCA(n_components=k, random_state=0).fit(X).explained_variance_ratio_.sum()
    s = mi(accK[k])
    print(f'  K={k:2d}: variance kept {varK[k]:.3f}; accuracy median {s["median"]:.3f} (IQR {s["iqr"]:.3f}) '
          f'min {min(accK[k]):.3f}')
# parameters per class: mean K + covariance K(K+1)/2; training images per class in a half split ~ 90
print('  parameters per class:', {k: k + k * (k + 1) // 2 for k in KS})

# Worked problem 3: Kaplan's and Hoffmann's fitted laws for Gopher and Chinchilla.
print('Problem 3: Gopher (280B, 300B tokens) against Chinchilla (70B, 1.4T tokens)')
aN, aD, Nc, Dc = 0.076, 0.103, 6.4e13, 1.8e13   # Kaplan et al. (2020), Table 2: the joint fit of eq. 1.5
models = {'Gopher': (280e9, 300e9), 'Chinchilla': (70e9, 1.4e12)}
P3 = {}
for name, (N, Dt) in models.items():
    C6 = 6 * N * Dt
    Lk = ((Nc / N) ** (aN / aD) + Dc / Dt) ** aD
    Lh = 1.69 + 406.4 / N ** 0.34 + 410.7 / Dt ** 0.28
    P3[name] = dict(C6=C6, kaplan=Lk, hoffmann=Lh, tpp=Dt / N, hN=406.4 / N ** 0.34, hD=410.7 / Dt ** 0.28,
                    kN=(Nc / N) ** (aN / aD), kD=Dc / Dt)
    print(f'  {name}: 6ND = {C6:.3e} FLOPs, tokens/parameter {Dt / N:.1f}, Kaplan L(N,D) = {Lk:.4f} '
          f'[{P3[name]["kN"]:.1f} + {P3[name]["kD"]:.1f}], Hoffmann L = {Lh:.4f} '
          f'[1.69 + {P3[name]["hN"]:.4f} + {P3[name]["hD"]:.4f}]')
print('  parameter factor to halve L(N):', 2 ** (1 / aN), ' to cut it by 10%:', (1 / 0.9) ** (1 / aN))

assert [rnd(x, 4) for x in P1['Dstar']] == [0.7143, 0.5, 0.2857] and rnd(P1['V'], 4) == -1.2535 and rnd(P1['jsd'], 4) == 0.0664
assert rnd(-math.log(4), 4) == -1.3863
assert [rnd(varK[k], 3) for k in KS] == [0.545, 0.738, 0.894, 0.959, 0.988]
assert [rnd(mi(accK[k])['median'], 3) for k in KS] == [0.895, 0.964, 0.981, 0.978, 0.970]
assert accK[20] == acc_g  # K = 20 reproduces the main experiment split by split
assert rnd(P3['Gopher']['C6'] / 1e23, 2) == 5.04 and rnd(P3['Chinchilla']['C6'] / 1e23, 2) == 5.88
assert rnd(P3['Gopher']['kaplan'], 3) == 1.630 and rnd(P3['Chinchilla']['kaplan'], 3) == 1.693
assert rnd(P3['Gopher']['kN'], 1) == 55.0 and rnd(P3['Gopher']['kD'], 1) == 60.0
assert rnd(P3['Chinchilla']['kN'], 1) == 153.1 and rnd(P3['Chinchilla']['kD'], 1) == 12.9
assert rnd(P3['Gopher']['hoffmann'], 3) == 1.993 and rnd(P3['Chinchilla']['hoffmann'], 3) == 1.937
assert rnd(P3['Gopher']['hN'], 4) == 0.0521 and rnd(P3['Gopher']['hD'], 4) == 0.2511
assert rnd(P3['Chinchilla']['hN'], 4) == 0.0835 and rnd(P3['Chinchilla']['hD'], 4) == 0.1632
assert rnd(P3['Gopher']['hD'] - P3['Chinchilla']['hD'], 3) == 0.088 and rnd(P3['Chinchilla']['hN'] - P3['Gopher']['hN'], 3) == 0.031
assert rnd(aN / aD, 3) == 0.738 and rnd(4 ** (aN / aD), 2) == 2.78 and rnd(P3['Gopher']['tpp'], 1) == 1.1 and rnd(P3['Chinchilla']['tpp'], 1) == 20.0
assert round(2 ** (1 / aN)) == 9139 and rnd(4 ** -aN, 3) == 0.900
# Independent review follow-up: is the fall above 20 components covariance noise? Shrink each class's
# covariance at K = 40 with the Ledoit-Wolf estimator and compare.
from sklearn.covariance import LedoitWolf  # noqa: E402


class GaussGenLW(GaussGen):
    def fit(self, X, y):
        super().fit(X, y)
        Z = self.pca.transform(X)
        self.cov = [LedoitWolf().fit(Z[y == c]).covariance_ for c in self.cls]
        return self


K = 40
acc_lw = []
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(X, Y))
    acc_lw.append(np.mean(GaussGenLW().fit(X[tr], Y[tr]).predict(X[te]) == Y[te]))
K = 20
LW = mi(acc_lw)
assert rnd(LW['median'], 3) == 0.986 and rnd(LW['iqr'], 3) == 0.004
print(f"  K = 40 with Ledoit-Wolf covariances: median {LW['median']:.3f} (IQR {LW['iqr']:.3f})")
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'generative-ai.md').read_text(encoding='utf-8')
for _s in ['$10^{-0.076} = 0.839$', '$D^* = (0.7143, 0.5, 0.2857)$', 'The value is $-1.2535$', 'divergence is 0.0664', 'minimum $-1.3863$', '| 5 | 0.545 | 0.895 (0.021) | 20 |', '| 20 | 0.894 | 0.981 (0.006) | 230 |', '| 40 | 0.988 | 0.970 (0.006) | 860 |', '0.986 (IQR 0.004)', '$5.04 \\times 10^{23}$', '$5.88 \\times 10^{23}$', '$55.0 + 60.0$ and the loss 1.630', '$153.1 + 12.9$ and 1.693', '$4^{0.738} = 2.78$', '$1.69 + 0.0521 + 0.2511 = 1.993$', '$1.69 + 0.0835 + 0.1632 = 1.937$', 'by 0.088 at a cost of 0.031']:
    assert _s in _page, _s
print('Page strings checked.')
