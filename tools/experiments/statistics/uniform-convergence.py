"""Numbers for the library article `uniform-convergence` (Why Classical Bounds Do Not Explain Deep
Networks), statistics collection, unit Statistical Learning Theory.

System Python 3.13 (NumPy, scikit-learn 1.6 for the bundled digits data and MLPClassifier). About five
minutes, most of it Part C. No download: the digits data (1,797 images of 8 x 8 pixels, UCI optical
recognition of handwritten digits, test part) ships with scikit-learn. Run from the repository root:

    python tools/experiments/statistics/uniform-convergence.py [--draft]

Parts
A. The Gaussian weak-features model of Belkin, Hsu and Xu (2020, Theorem 1), in the setting of their
   Figure 1: D = 100 features, n = 40 observations, beta_j = 1/10 (||beta||^2 = 1), noise variance 1/25;
   the minimum-norm least squares fit on the first p features. Exact risk from the formula derived on the
   page; simulation: 30 seeds (16,002,001 to 16,002,030), each the mean conditional risk
   sigma^2 + ||beta_hat - beta||^2 over 200 independent training sets; median and IQR of the 30 means.
B. Random Fourier features on the digits (10 classes, one-hot targets, squared loss), n = 300 training
   images, N features phi_j(x) = sqrt(2) cos(<w_j, x> + b_j), w_j ~ N(0, 0.2^2 I), b_j ~ U(0, 2 pi);
   minimum-norm least squares; test squared loss and error on the other 1,497 images. 30 seeds
   (16,003,001 to 16,003,030) draw the split and the features.
C. The randomization test (Zhang et al., 2017) on a binary version of the digits (0 to 4 against 5 to 9,
   as Dziugaite and Roy, 2017, did for MNIST): 1,000 training and 797 test images; an MLP with one hidden
   layer of 512 ReLU units (33,793 parameters), Adam, batch size 100, no weight decay, trained epoch by
   epoch until every training label is fitted (at most 3,000 epochs); true labels and labels replaced by
   fair coin flips. 30 seeds (16,004,001 to 16,004,030) draw the split, the initialization and the coins.
D. Norms of minimum-norm interpolators in the random-features model (N = 4,000) on the same binary task,
   true against random labels, and the margin bound of rademacher-complexity (radius chosen after the fit,
   Corollary there) evaluated at them; the lower bound 1/4 - 1/(2 sqrt m) on the expected uniform
   deviation for a class that realizes every labeling.
Writes data/uniform-convergence.json for the figure script.
"""
import json
import math
import os
import sys
import time
import warnings
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page, fmt  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('uniform-convergence', allow_missing=DRAFT)
OUT = {}


def sh(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def med_iqr(vals):
    q1, med, q3 = np.percentile(np.asarray(vals, float), [25, 50, 75])
    return med, q1, q3


def show_miq(label, vals, places, **kw):
    med, q1, q3 = med_iqr(vals)
    print(f'  {label}: median {med:.6f} IQR {q1:.6f} to {q3:.6f}')
    for nm, v in (('median', med), ('q1', q1), ('q3', q3)):
        sh(f'{label} {nm}', v, places, **kw)
    return med, q1, q3


# ---- A. Gaussian weak-features model ----------------------------------------------------------------
print('=== A. Gaussian model ===')
D, n = 100, 40
SIG2 = F(1, 25)
beta = np.full(D, 0.1)


def risk_exact(p):
    """Exact prediction risk E[(y - x beta_hat)^2] (Fraction), or None where it is infinite."""
    bT = F(p, D)                     # ||beta_T||^2 with beta_j^2 = 1/100
    rest = 1 - bT + SIG2             # ||beta_Tc||^2 + sigma^2
    if p <= n - 2:
        return rest * (1 + F(p, n - p - 1))
    if p >= n + 2:
        return bT * (1 - F(n, p)) + rest * (1 + F(n, p - n - 1))
    return None


SECA = 'An exact double descent'
for p in (0, 10, 20, 30, 38, 42, 50, 60, 100):
    r = risk_exact(p)
    print(f'p={p}: exact risk {float(r):.4f}')
sh('null risk', risk_exact(0), 2, section=SECA)
sh('risk p=10', risk_exact(10), 3, section=SECA)
sh('risk p=30', risk_exact(30), 3, section=SECA)
sh('risk p=38', risk_exact(38), 2, section=SECA)
sh('risk p=42', risk_exact(42), 2, section=SECA)
sh('risk p=60', risk_exact(60), 3, section=SECA)
sh('risk p=100', risk_exact(100), 3, section=SECA)
# the smallest risk over p <= n-2 and its argmin
under = {p: risk_exact(p) for p in range(0, n - 1)}
p_under = min(under, key=under.get)
print('min over p <= 38 at', p_under, float(under[p_under]))
assert p_under == 0
over = {p: risk_exact(p) for p in range(n + 2, D + 1)}
p_over = min(over, key=over.get)
print('min over p >= 42 at', p_over, float(over[p_over]))
assert p_over == D
# BHX condition for the minimum at p = D: SNR > D/(D - n - 1)
snr = F(1) / SIG2
thr = F(D, D - n - 1)
sh('BHX threshold', thr, 2, section=SECA)
assert snr > thr

P_GRID = [1, 5, 10, 15, 20, 25, 30, 33, 35, 36, 37, 38, 42, 43, 44, 45, 47, 50] + list(range(55, 101, 5))
SEEDS_A = [16_002_001 + k for k in range(30)]
REPS = 200
sim = {p: [] for p in P_GRID}
t0 = time.time()
for seed in SEEDS_A:
    rng = np.random.default_rng(seed)
    X = rng.standard_normal((REPS, n, D))
    eps = rng.standard_normal((REPS, n)) * math.sqrt(float(SIG2))
    Y = X @ beta + eps
    for p in P_GRID:
        Xp = X[:, :, :p]
        bh = np.einsum('rpn,rn->rp', np.linalg.pinv(Xp), Y)          # min-norm least squares
        err = np.sum((bh - beta[:p]) ** 2, axis=1) + np.sum(beta[p:] ** 2) + float(SIG2)
        sim[p].append(float(np.mean(err)))
print(f'simulation {time.time() - t0:.1f}s')
for p in P_GRID:
    med, q1, q3 = med_iqr(sim[p])
    print(f'p={p:3d}: exact {float(risk_exact(p)):.4f}  sim median {med:.4f} IQR {q1:.4f}-{q3:.4f}')
for p in (10, 30, 60, 100):
    show_miq(f'sim p={p}', sim[p], 3, section='An exact double descent, checked')
    sh(f'exact table p={p}', risk_exact(p), 3, section='An exact double descent, checked')
# the table rows: the exact risk lies inside the IQR of the 30 simulated means
for p in (10, 30, 60, 100):
    med, q1, q3 = med_iqr(sim[p])
    assert q1 <= float(risk_exact(p)) <= q3, p
# next to the threshold it does not: p = 42, median of the means below the exact risk, outside the IQR
med42, q142, q342 = med_iqr(sim[42])
assert q342 < float(risk_exact(42))
for nm, v in (('median', med42), ('q1', q142), ('q3', q342)):
    sh(f'sim p=42 {nm}', v, 2, section='An exact double descent, checked')
sh('exact p=42 checked', risk_exact(42), 2, section='An exact double descent, checked')
# p = 38, the same 3 degrees of freedom on the other side: exact inside the IQR, median above it
med38, q138, q338 = med_iqr(sim[38])
assert q138 <= float(risk_exact(38)) <= q338 and med38 > float(risk_exact(38))
for nm, v in (('median', med38), ('q1', q138), ('q3', q338)):
    sh(f'sim p=38 {nm}', v, 2, section='An exact double descent, checked')
sh('exact p=38 checked', risk_exact(38), 2, section='An exact double descent, checked')
# "beats it by more than a third": risk at p = 100 below two thirds of the null risk
assert risk_exact(100) < F(2, 3) * risk_exact(0)
# VC term sqrt(2 r (1 - ln r)) with r = d/m: exceeds 1 from r about 0.19; values at r = 1/4 and r = 1
vc_term = lambda r: math.sqrt(2 * r * (1 - math.log(r)))  # noqa: E731
r_cross = 0.01
while vc_term(r_cross) < 1:
    r_cross += 0.0001
print('VC term reaches 1 at r =', round(r_cross, 4))
assert 0.18 < r_cross < 0.2
sh('vc term r=1/4', vc_term(0.25), 2, section='What the classical bounds predict')
sh('vc term r=1', vc_term(1.0), 2, section='What the classical bounds predict')
# the variance formula's ingredient: E[1/chi2_k] = 1/(k-2), checked by simulation for k = 5
rng = np.random.default_rng(16_002_999)
chi = rng.chisquare(5, size=2_000_000)
print('E[1/chi2_5] simulated', np.mean(1 / chi), 'exact 1/3')
OUT['gauss'] = dict(D=D, n=n, sigma2=float(SIG2),
                    exact={str(p): (float(risk_exact(p)) if risk_exact(p) is not None else None)
                           for p in range(0, D + 1)},
                    sim={str(p): sim[p] for p in P_GRID})

# ---- B. random Fourier features on the digits ---------------------------------------------------------
print('=== B. random features, digits ===')
from sklearn.datasets import load_digits  # noqa: E402

Xd, td = load_digits(return_X_y=True)
Xd = Xd / 16.0
Yd = np.eye(10)[td]
page.text('digits n', f'{len(Xd):,}', near='images')
NB = 300
N_GRID = [10, 30, 60, 100, 150, 200, 250, 280, 290, 300, 310, 320, 350, 400, 500, 700, 1000, 1500, 2000,
          3000, 4000]
SEEDS_B = [16_003_001 + k for k in range(30)]
rf = {N: {'mse': [], 'err': [], 'train': [], 'norm': []} for N in N_GRID}
t0 = time.time()
for seed in SEEDS_B:
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(Xd))
    tr, te = perm[:NB], perm[NB:]
    W = rng.normal(size=(64, max(N_GRID))) * 0.2
    b = rng.uniform(0, 2 * np.pi, size=max(N_GRID))
    for N in N_GRID:
        Phi = math.sqrt(2) * np.cos(Xd @ W[:, :N] + b[:N])
        a = np.linalg.pinv(Phi[tr]) @ Yd[tr]
        P = Phi[te] @ a
        rf[N]['mse'].append(float(np.mean(np.sum((P - Yd[te]) ** 2, axis=1))))
        rf[N]['err'].append(float(np.mean(P.argmax(1) != td[te])))
        rf[N]['train'].append(float(np.mean(np.sum((Phi[tr] @ a - Yd[tr]) ** 2, axis=1))))
        rf[N]['norm'].append(float(np.linalg.norm(a)))
print(f'random features {time.time() - t0:.1f}s')
for N in N_GRID:
    print(f'N={N:5d}: ' + '  '.join(f'{k} {med_iqr(rf[N][k])[0]:.4g}' for k in rf[N]))
SECB = 'The same curve with random features'
page.text('test images', f'{len(Xd) - NB:,}', section=SECB)
for N in (100, 300, 4000):
    show_miq(f'rf N={N} mse', rf[N]['mse'], 3 if N != 300 else 0, section=SECB)
    show_miq(f'rf N={N} err', rf[N]['err'], 3, section=SECB)
show_miq('rf N=300 norm', rf[300]['norm'], 0, section=SECB)
show_miq('rf N=4000 norm', rf[4000]['norm'], 2, section=SECB)
# the peak: the largest median test loss on the grid is at N = 300; its neighbors
meds = {N: med_iqr(rf[N]['mse'])[0] for N in N_GRID}
assert max(meds, key=meds.get) == NB
sh('rf N=290 mse', meds[290], 2, section=SECB)
sh('rf N=310 mse', meds[310], 2, section=SECB)
# 4,000 features: lower median loss and error than every size below the threshold
for key in ('mse', 'err'):
    assert all(med_iqr(rf[4000][key])[0] < med_iqr(rf[N][key])[0] for N in N_GRID if N < NB), key
best_under = min((N for N in N_GRID if N < NB), key=lambda N: med_iqr(rf[N]['mse'])[0])
print('best N below n:', best_under)
page.text('best N under', f'{best_under}', section=SECB)
# training loss is zero (to rounding) from N = 300 on
assert all(med_iqr(rf[N]['train'])[0] < 1e-12 for N in N_GRID if N >= NB)
OUT['rff'] = dict(n=NB, grid=N_GRID, **{k: {str(N): rf[N][k] for N in N_GRID} for k in ('mse', 'err', 'norm')})

# ---- C. the randomization test --------------------------------------------------------------------------
print('=== C. randomization test ===')
from sklearn.neural_network import MLPClassifier  # noqa: E402

warnings.filterwarnings('ignore')
yb = (td >= 5).astype(int)
MTR = 1000
SEEDS_C = [16_004_001 + k for k in range(30)]
mlp = {lab: {'epochs': [], 'train': [], 'test': []} for lab in ('true', 'random')}
nparams = None
t0 = time.time()
for seed in SEEDS_C:
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(Xd))
    tr, te = perm[:MTR], perm[MTR:]
    coins = rng.integers(0, 2, size=MTR)
    for lab in ('true', 'random'):
        ytr = yb[tr] if lab == 'true' else coins
        clf = MLPClassifier(hidden_layer_sizes=(512,), alpha=0.0, solver='adam', learning_rate_init=1e-3,
                            batch_size=100, random_state=seed % (2 ** 31), shuffle=True)
        ep = 0
        while True:
            clf.partial_fit(Xd[tr], ytr, classes=[0, 1])
            ep += 1
            acc = float(np.mean(clf.predict(Xd[tr]) == ytr))
            if acc == 1.0 or ep >= 3000:
                break
        if nparams is None:
            nparams = sum(c.size for c in clf.coefs_) + sum(c.size for c in clf.intercepts_)
        mlp[lab]['epochs'].append(ep)
        mlp[lab]['train'].append(acc)
        mlp[lab]['test'].append(float(np.mean(clf.predict(Xd[te]) == yb[te])))
print(f'MLP {time.time() - t0:.1f}s, parameters {nparams}')
for lab in mlp:
    print(lab, {k: tuple(round(v, 4) for v in med_iqr(mlp[lab][k])) for k in mlp[lab]},
          'min train acc', min(mlp[lab]['train']))
SECC = 'A small randomization test'
page.text('mlp params', f'{nparams:,}', section=SECC)
page.text('train m', f'{MTR:,}', section=SECC)
page.text('test m', f'{len(Xd) - MTR}', section=SECC)
fitted = {lab: sum(1 for a in mlp[lab]['train'] if a == 1.0) for lab in mlp}
print('runs fitting every label:', fitted)
page.text('fitted true', f'{fitted["true"]}', section=SECC)
page.text('fitted random', f'{fitted["random"]}', section=SECC)
for lab in mlp:
    show_miq(f'mlp {lab} test', mlp[lab]['test'], 3, section=SECC)
    med, q1, q3 = med_iqr(mlp[lab]['epochs'])
    for nm, v in (('median', med), ('q1', q1), ('q3', q3)):
        page.text(f'mlp {lab} epochs {nm}', fmt(v, 0 if float(v).is_integer() else 1), section=SECC)
ratio = [a / b for a, b in zip(mlp['random']['epochs'], mlp['true']['epochs'])]
show_miq('epoch ratio', ratio, 1, section=SECC)
OUT['mlp'] = dict(params=nparams, **mlp)

# ---- D. norms and bounds ------------------------------------------------------------------------------------
print('=== D. norms of interpolators, bounds ===')
ND = 4000
DELTA = 0.05
nrm = {'true': [], 'random': []}
bnd = {'true': [], 'random': []}
tst = {'true': [], 'random': []}
for seed in SEEDS_C:
    rng = np.random.default_rng(seed + 500)
    perm = rng.permutation(len(Xd))
    tr, te = perm[:MTR], perm[MTR:]
    coins = rng.integers(0, 2, size=MTR)
    W = rng.normal(size=(64, ND)) * 0.2
    b = rng.uniform(0, 2 * np.pi, size=ND)
    Phi = math.sqrt(2) * np.cos(Xd @ W + b)
    Pinv = np.linalg.pinv(Phi[tr])
    for lab in ('true', 'random'):
        ys = 2 * (yb[tr] if lab == 'true' else coins) - 1.0
        a = Pinv @ ys
        assert np.max(np.abs(Phi[tr] @ a - ys)) < 1e-6           # every training margin equals 1
        na = float(np.linalg.norm(a))
        k = max(1, math.ceil(math.log2(na)))                       # radius 2^k >= ||a||
        R = math.sqrt(2 * ND)                                      # ||phi(x)|| <= sqrt(2N) for every x
        bound = 2 * 2 ** k * R / math.sqrt(MTR) + math.sqrt(math.log(k * (k + 1) / DELTA) / (2 * MTR))
        nrm[lab].append(na)
        bnd[lab].append(bound)
        tst[lab].append(float(np.mean(np.sign(Phi[te] @ a) == 2 * yb[te] - 1)))
for lab in nrm:
    print(lab, 'norm', tuple(round(v, 3) for v in med_iqr(nrm[lab])), 'bound',
          tuple(round(v, 2) for v in med_iqr(bnd[lab])), 'test acc', tuple(round(v, 4) for v in med_iqr(tst[lab])))
SECD = 'Norm-based bounds'
for lab in nrm:
    show_miq(f'rfnorm {lab}', nrm[lab], 1, section=SECD)
    show_miq(f'rfbound {lab}', bnd[lab], 0, section=SECD)
    show_miq(f'rftest {lab}', tst[lab], 3, section=SECD)
norm_ratio = med_iqr(nrm['random'])[0] / med_iqr(nrm['true'])[0]
bound_ratio = med_iqr(bnd['random'])[0] / med_iqr(bnd['true'])[0]
print('norm ratio', norm_ratio, 'bound ratio', bound_ratio)
sh('norm ratio', norm_ratio, 1, section=SECD)
assert 3.9 < bound_ratio < 4.1
low = 0.25 - 1 / (2 * math.sqrt(MTR))
sh('lower bound m=1000', low, 3, near='lower bound')
OUT['norms'] = dict(norm=nrm, bound=bnd, test=tst)

# ---- worked problems ----------------------------------------------------------------------------------------
print('=== worked problems ===')
WP = 'Worked problems'


def risk_small(p, n_=10, D_=20, sig2=F(0)):
    bT = F(p, D_)
    rest = 1 - bT + sig2
    if p <= n_ - 2:
        return rest * (1 + F(p, n_ - p - 1))
    if p >= n_ + 2:
        return bT * (1 - F(n_, p)) + rest * (1 + F(n_, p - n_ - 1))
    return None


assert all(risk_small(p) > 1 for p in range(1, 9))          # every p from 1 to 8 worse than predicting 0
for p in (0, 5, 8, 12, 15, 20):
    r = risk_small(p)
    print(f'WP1 p={p}: {r} = {float(r):.4f}')
for p, places in ((5, 4), (8, 1), (12, 1), (15, 3), (20, 1)):
    r = risk_small(p)
    if p in (5, 12, 15):
        page.text(f'wp1 p={p} fraction', f'{r.numerator}/{r.denominator}', section=WP)
    sh(f'wp1 p={p}', r, places, section=WP)
# simulation check of two of them (noise-free, so the risk is ||beta - beta_hat||^2)
rng = np.random.default_rng(16_005_001)
b20 = np.full(20, math.sqrt(1 / 20))
for p in (5, 15):
    X = rng.standard_normal((50_000, 10, 20))
    Y = X @ b20
    bh = np.einsum('rpn,rn->rp', np.linalg.pinv(X[:, :, :p]), Y)
    est = float(np.mean(np.sum((bh - b20[:p]) ** 2, axis=1)) + np.sum(b20[p:] ** 2))
    print(f'WP1 simulated p={p}: {est:.4f} (50,000 training sets)')
    sh(f'wp1 sim p={p}', est, 2, section=WP)
# Problem 2: E tr((X^T X)^{-1}) for n = 10, p = 3 and E tr((X X^T)^{-1}) for n = 10, p = 20
sh('wp2 under', F(3, 10 - 3 - 1), 2, section=WP)
sh('wp2 over', F(10, 20 - 10 - 1), 3, section=WP)
# Problem 4: the radius-union bound at ||a|| = 5.3 (the median norm), N = 4,000 features, m = 1,000
a_norm = 5.3
k4 = max(1, math.ceil(math.log2(a_norm)))
term1 = 2 * 2 ** k4 * math.sqrt(2 * ND) / math.sqrt(MTR)
term2 = math.sqrt(math.log(k4 * (k4 + 1) / DELTA) / (2 * MTR))
print('WP4', k4, term1, term2, term1 + term2)
page.text('wp4 k', f'{k4}', section=WP)
sh('wp4 term1', term1, 2, section=WP)
sh('wp4 term2', term2, 3, section=WP)
sh('wp4 total', term1 + term2, 2, section=WP)
m_need = (2 * 2 ** k4 * 10) ** 2 * 2 * ND            # (2 * 2^k * sqrt(2N) / 0.1)^2, exactly
print('WP4 m needed', m_need)
page.text('wp4 m needed', f'{m_need:,}', section=WP)

if not DRAFT or page.body is not None:
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(os.path.join(HERE, 'data', 'uniform-convergence.json'), 'w', encoding='utf-8') as f:
        json.dump(OUT, f, indent=1)
page.done()
