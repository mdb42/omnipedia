"""Numbers for the library article svd-in-statistics (Statistics / Multivariate Statistics).

Data:
- NHANES 2017-2018 adults (age 18 and over with at least one systolic reading, the 5,247 of statdata), with all
  seven body measurements of BMX_J present: height (BMXHT), weight (BMXWT), upper leg length (BMXLEG), upper arm
  length (BMXARML), arm circumference (BMXARMC), waist circumference (BMXWAIST), hip circumference (BMXHIP); sex
  from DEMO_J. Files fetched and checked by SHA-256 through applied-statistics/statdata.py and descdata.py.
- The Cranfield term-document matrix: the results written by svd_cranfield.py to
  data/svd-in-statistics-cranfield.json (run that script first, in an environment with ir_datasets).

What is computed, and asserted:
 1. PCA of the seven standardized measurements by the SVD of the centered matrix: singular values, eigenvalues,
    shares of variance, loadings; the scores U D against X V; eigenvalues against those of S.
 2. The trace maximum: tr(W^T S W) for the leading two eigenvectors equals lambda_1 + lambda_2, and 30 seeded random
    orthonormal pairs (seeds 1-30) stay below it.
 3. The closest affine plane: residual sum of squares of the rank-k reconstruction of the centered matrix equals
    the sum of the discarded squared singular values; centered (affine) against uncentered (through the origin) on
    the raw measurements, with the interlacing sigma_{k+1}(X) <= sigma_k(X_c) <= sigma_k(X).
 4. Stability: 30 bootstrap resamples (seeds 1-30): angles between the resampled and the full-data directions.
 5. Least squares through the SVD: weight on the other six measurements plus height in inches (an exactly
    dependent column); rank, condition number, the minimum-length solution X^+ y checked against numpy.linalg.lstsq
    and the four Penrose equations; ridge solutions approaching X^+ y as the penalty falls; truncated SVD.
 6. The Cranfield numbers from the JSON (checked against the page).
 7. Worked problems in exact arithmetic (fractions and square roots by sympy-free hand formulas).

Run with the system Python (NumPy, pandas), about 10 seconds:
    python tools/experiments/statistics/svd-in-statistics.py
"""
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import descdata  # noqa: E402,F401  (registers BMX_J with statdata)
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('svd-in-statistics', allow_missing='--draft' in sys.argv)
S = page.show

# ---- data ------------------------------------------------------------------------------------
demo = sd.read_xpt('DEMO_J.xpt')
bpx = sd.read_xpt('BPX_J.xpt')
bmx = sd.read_xpt('BMX_J.xpt')
m = bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR']], on='SEQN').merge(bmx, on='SEQN', how='left')
m = m[m.RIDAGEYR >= 18]
m = m[m[['BPXSY1', 'BPXSY2', 'BPXSY3']].notna().any(axis=1)]
assert len(m) == 5247
COLS = ['BMXHT', 'BMXWT', 'BMXLEG', 'BMXARML', 'BMXARMC', 'BMXWAIST', 'BMXHIP']
NAMES = ['height', 'weight', 'leg length', 'arm length', 'arm circumference', 'waist', 'hip']
m = m.dropna(subset=COLS).reset_index(drop=True)
X = m[COLS].to_numpy(float)
male = m.RIAGENDR.to_numpy() == 1
n, p = X.shape
print('adults with all seven measurements:', n)
page.text('adults', f'{n:,}', near='seven')
print('means', X.mean(axis=0).round(1), 'sds', X.std(axis=0, ddof=1).round(1))

# ---- 1. PCA by the SVD -------------------------------------------------------------------------
mean, sdv = X.mean(axis=0), X.std(axis=0, ddof=1)
Z = (X - mean) / sdv
U, d, Vt = np.linalg.svd(Z, full_matrices=False)
V = Vt.T
# sign convention: height loads positively on PC1 and PC2
for j in range(p):
    if V[0, j] < 0:
        V[:, j] *= -1
        U[:, j] *= -1
lam = d ** 2 / (n - 1)
Smat = Z.T @ Z / (n - 1)
ev = np.linalg.eigvalsh(Smat)[::-1]
assert np.allclose(ev, lam, atol=1e-12)
assert abs(lam.sum() - p) < 1e-10
T = Z @ V
assert np.max(np.abs(T - U * d)) < 1e-10
pve = lam / p
print('singular values', d.round(3))
print('eigenvalues', lam.round(4), 'PVE', pve.round(4), 'cumulative', np.cumsum(pve).round(4))
for j in range(p):
    S(f'sigma_{j + 1}', d[j], 2)
    S(f'lambda_{j + 1}', lam[j], 3)
    S(f'PVE_{j + 1}', pve[j] * 100, 1)
S('cum2', np.cumsum(pve)[1] * 100, 1)
print('loadings PC1', dict(zip(NAMES, V[:, 0].round(3))))
print('loadings PC2', dict(zip(NAMES, V[:, 1].round(3))))
for j in range(2):
    for name, v in zip(NAMES, V[:, j]):
        S(f'loading PC{j + 1} {name}', v, 3)
corr = np.corrcoef(Z, rowvar=False)
S('corr height weight', corr[0, 1], 2, near='correlation')
S('corr waist hip', corr[5, 6], 2, near='correlation')
S('corr height waist', corr[0, 5], 2, near='correlation')
# scores by sex
for j in range(2):
    mm, mf = T[male, j].mean(), T[~male, j].mean()
    print(f'PC{j + 1} mean score: men {mm:.3f} women {mf:.3f}')
    S(f'PC{j + 1} mean men', mm, 2)
    S(f'PC{j + 1} mean women', mf, 2)
acc2 = Fr(int(np.sum((T[:, 1] > 0) == male)), n)
print('sign of PC2 as a rule for sex: share correct', float(acc2))
S('PC2 sign accuracy', acc2 * 100, 1)

# ---- 2. the trace maximum ---------------------------------------------------------------------
top = np.trace(V[:, :2].T @ Smat @ V[:, :2])
assert abs(top - lam[0] - lam[1]) < 1e-10
worst_gap = math.inf
vals = []
for seed in range(1, 31):
    W, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(p, 2)))
    t = float(np.trace(W.T @ Smat @ W))
    assert t <= top + 1e-12
    vals.append(t)
q1, med, q3 = np.percentile(vals, [25, 50, 75])
print(f'random planes: tr(W^T S W) median {med:.3f} (IQR {q1:.3f} to {q3:.3f}), max {max(vals):.3f}; top two {top:.3f}')
S('lambda1 4dp', lam[0], 4)
S('lambda2 4dp', lam[1], 4)
S('top two', top, 4)
S('random plane median', med, 2)
S('random plane q1', q1, 2)
S('random plane q3', q3, 2)
S('random plane max', max(vals), 2)

# ---- 3. closest plane; centered against uncentered -----------------------------------------------
for k in range(1, p):
    Zk = (U[:, :k] * d[:k]) @ V[:, :k].T
    rss = float(np.sum((Z - Zk) ** 2))
    assert abs(rss - float(np.sum(d[k:] ** 2))) < 1e-8 * rss
rss2 = float(np.sum(d[2:] ** 2))
S('rss2', rss2, 1)
S('total ss', float(np.sum(d ** 2)), 1)
# raw measurements (cm, kg): affine k-plane vs k-dim subspace through the origin
Xc = X - mean
sr = np.linalg.svd(X, compute_uv=False)
sc = np.linalg.svd(Xc, compute_uv=False)
assert np.all(sc <= sr + 1e-9) and np.all(sr[1:] <= sc[:-1] + 1e-9)
print('raw sigma', sr.round(1), 'centered sigma', sc.round(1))
for k in (1, 2):
    lin = float(np.sum(sr[k:] ** 2))
    aff = float(np.sum(sc[k:] ** 2))
    lin_next = float(np.sum(sr[k + 1:] ** 2))
    print(f'k={k}: best k-dim subspace RSS {lin:.0f}, best affine k-plane RSS {aff:.0f}, best (k+1)-dim subspace {lin_next:.0f}')
    assert lin_next <= aff <= lin
    page.text(f'raw rss k={k} linear', f'{round(lin):,}')
    page.text(f'raw rss k={k} affine', f'{round(aff):,}')
    page.text(f'raw rss k={k} linear next', f'{round(lin_next):,}')
r1 = np.linalg.svd(X, full_matrices=False)[2][0]
cosm = abs(float(r1 @ mean) / np.linalg.norm(mean))
print('cos(first right singular vector of raw X, mean vector)', cosm)
S('cos raw v1 mean', cosm, 5)

# ---- 4. bootstrap stability -------------------------------------------------------------------
angles = {0: [], 1: [], 2: []}
for seed in range(1, 31):
    idx = np.random.default_rng(seed).integers(0, n, n)
    Xb = X[idx]
    Zb = (Xb - Xb.mean(axis=0)) / Xb.std(axis=0, ddof=1)
    Vb = np.linalg.svd(Zb, full_matrices=False)[2].T
    for j in range(3):
        c = min(1.0, abs(float(Vb[:, j] @ V[:, j])))
        angles[j].append(math.degrees(math.acos(c)))
for j in range(3):
    q1, med, q3 = np.percentile(angles[j], [25, 50, 75])
    print(f'bootstrap angle PC{j + 1}: median {med:.2f} deg (IQR {q1:.2f} to {q3:.2f}), max {max(angles[j]):.2f}')
    S(f'angle PC{j + 1} median', med, 2)
    S(f'angle PC{j + 1} q1', q1, 2)
    S(f'angle PC{j + 1} q3', q3, 2)
print('eigen gaps', np.diff(-lam).round(4))
S('gap 1-2', lam[0] - lam[1], 3)
S('gap 2-3', lam[1] - lam[2], 3)
S('gap 3-4', lam[2] - lam[3], 3)

# ---- 5. least squares through the SVD ------------------------------------------------------------
# weight on height (cm), leg, arm length, arm circumference, waist, hip, and height in inches
Hin = X[:, 0] / 2.54
A = np.column_stack([np.ones(n), X[:, 0], X[:, 2], X[:, 3], X[:, 4], X[:, 5], X[:, 6], Hin])
y = X[:, 1]
Ua, da, Vat = np.linalg.svd(A, full_matrices=False)
tol = da[0] * max(A.shape) * np.finfo(float).eps
r = int(np.sum(da > tol))
print('design', A.shape, 'rank', r, 'singular values', da)
assert r == A.shape[1] - 1
Apinv = (Vat[:r].T / da[:r]) @ Ua[:, :r].T
bplus = Apinv @ y
blst = np.linalg.lstsq(A, y, rcond=None)[0]
assert np.max(np.abs(bplus - blst)) < 1e-6 * np.max(np.abs(bplus))
for lhs, rhs in ((A @ Apinv @ A, A), (Apinv @ A @ Apinv, Apinv)):
    assert np.max(np.abs(lhs - rhs)) < 1e-8 * max(1, np.max(np.abs(rhs)))
assert np.max(np.abs((A @ Apinv) - (A @ Apinv).T)) < 1e-8
assert np.max(np.abs((Apinv @ A) - (Apinv @ A).T)) < 1e-8
null = Vat[r:].T[:, 0]
null = null / null[np.argmax(np.abs(null))]
print('null direction (scaled)', null.round(6))
assert abs(bplus @ Vat[r]) < 1e-8
# the height coefficients: in the min-norm solution, cm and inch coefficients split the effect
eff = bplus[1] + bplus[7] / 2.54          # effect of one cm of height
print('min-norm coefs: height cm', bplus[1], 'height in', bplus[7], '-> per cm', eff)
# fit without the inches column
A6 = A[:, :7]
b6 = np.linalg.lstsq(A6, y, rcond=None)[0]
print('full-rank fit height coef per cm', b6[1])
assert abs(b6[1] - eff) < 1e-6
S('height per cm', eff, 4)
S('cm coef min-norm', bplus[1], 4)
S('inch coef min-norm', bplus[7], 4)
res = y - A @ bplus
R2 = 1 - float(res @ res) / float(((y - y.mean()) ** 2).sum())
S('R2', R2, 3)
# condition numbers: raw design (rank-deficient: of the first r), and the full-rank design A6
d6 = np.linalg.svd(A6, compute_uv=False)
kappa6 = d6[0] / d6[-1]
Z6 = np.column_stack([np.ones(n), (A6[:, 1:] - A6[:, 1:].mean(axis=0)) / A6[:, 1:].std(axis=0, ddof=1)])
dz6 = np.linalg.svd(Z6, compute_uv=False)
kz6 = dz6[0] / dz6[-1]
print('condition number of the six-measurement design', kappa6, 'standardized', kz6)
S('kappa raw', kappa6, 0)
S('kappa std', kz6, 1)
# ridge approaching the pseudo-inverse (no intercept penalty is irrelevant here: penalize everything)
ridge = []
for lam_r in (1.0, 1e-2, 1e-4, 1e-6):
    br = np.linalg.solve(A.T @ A + lam_r * np.eye(A.shape[1]), A.T @ y)
    # through the SVD with filter factors
    br2 = Vat[:r].T @ ((da[:r] / (da[:r] ** 2 + lam_r)) * (Ua[:, :r].T @ y))
    dist = float(np.linalg.norm(br2 - bplus))
    if lam_r >= 1e-2:     # the direct solve is well conditioned here; it must agree with the filter form
        assert np.max(np.abs(br - br2)) < 1e-6 * max(1.0, float(np.max(np.abs(br2)))), (lam_r, np.max(np.abs(br - br2)))
    ridge.append((lam_r, dist))
    print(f'ridge lambda {lam_r:g}: ||b_lambda - b+|| = {dist:.3e}; along null direction {float(br2 @ Vat[r]):.1e}')
    assert abs(float(br2 @ Vat[r])) < 1e-9
# the bound ||b_lambda - b+|| <= lambda ||y|| / d_r^3
for lam_r, dist in ridge:
    assert dist <= lam_r * float(np.linalg.norm(y)) / da[r - 1] ** 3 * (1 + 1e-9)
print('d_r', da[r - 1])

page.text('largest singular value of the design', f'{round(da[0]):,}', near='largest of')
page.text('smallest singular value of the design', f'{da[-1]:.1e}'.replace('e-12', ' \\times 10^{-12}'), near='rounding')
for lam_r, dist in ridge[1:]:
    e = int(math.floor(math.log10(lam_r)))
    mant, ex = f'{dist:.1e}'.split('e')
    page.text(f'ridge distance at {lam_r:g}', f'{mant} \\times 10^{{{int(ex)}}}$ at $\\lambda = 10^{{{e}}}', near='at the rate of Theorem 6')

# ---- 6. Cranfield --------------------------------------------------------------------------------
cj = json.loads((HERE / 'data' / 'svd-in-statistics-cranfield.json').read_text(encoding='utf-8'))
page.text('cranfield terms', f"{cj['terms']:,}")
page.text('cranfield rank', f"{cj['rank']:,}", near='rank')
for e in cj['errors']:
    k = e['k']
    S(f'cran k={k} error', e['tail'], 1)
    S(f'cran k={k} share kept', e['share_kept'] * 100, 1)
    S(f'cran k={k} spectral', e['sigma_k1'], 3)
    assert e['gap'] > 1e-8 and e['sigma_k1'] > 0     # d_k > d_{k+1} > 0: C_k is the unique best approximation
S('cran sigma1', cj['sigma_head'][0], 3)
S('cran sigma2', cj['sigma_head'][1], 3)
S('cran centered sigma1', cj['centered_sigma_head'][0], 3)
S('cran centered sigma2', cj['centered_sigma_head'][1], 3)
S('cran share mean', cj['share_mean'] * 100, 1)
S('cran share sigma1', cj['share_sigma1'] * 100, 1)
S('cran cos u1 m', cj['cos_u1_m'], 4)
w = cj['weyl']
S('weyl ratio median', w['ratio_med'], 3)
S('weyl ratio q1', w['ratio_q1'], 3)
S('weyl ratio q3', w['ratio_q3'], 3)
S('weyl norm median', w['norm_med'], 3)
rz = cj['randomized']
S('randomized optimum', rz['optimum'], 2)
for q in (0, 1):
    S(f'randomized q{q} median', rz[f'q{q}']['med'], 4)
    S(f'randomized q{q} q1', rz[f'q{q}']['q1'], 4)
    S(f'randomized q{q} q3', rz[f'q{q}']['q3'], 4)

# ---- 7. worked problems ---------------------------------------------------------------------------
# Problem 1: A = [[3, 0], [4, 5]]
A1 = np.array([[3.0, 0.0], [4.0, 5.0]])
u, dd, vt = np.linalg.svd(A1)
assert abs(dd[0] - 3 * math.sqrt(5)) < 1e-12 and abs(dd[1] - math.sqrt(5)) < 1e-12
AtA = [[Fr(25), Fr(20)], [Fr(20), Fr(25)]]
assert AtA == [[sum(Fr(A1[k, i] * A1[k, j]) for k in range(2)) for j in range(2)] for i in range(2)]
A1r = [[Fr(3, 2), Fr(3, 2)], [Fr(9, 2), Fr(9, 2)]]
best1 = dd[0] * np.outer(u[:, 0], vt[0])
assert np.max(np.abs(best1 - np.array(A1r, dtype=float))) < 1e-12
err = sum((Fr(int(A1[i, j])) - A1r[i][j]) ** 2 for i in range(2) for j in range(2))
assert err == 5
S('P1 d1', 3 * math.sqrt(5), 3)
S('P1 d2', math.sqrt(5), 3)
# Problem 2: X = a a^T, a = (1, 2), y = (1, 1)
X2 = np.array([[1.0, 2.0], [2.0, 4.0]])
y2 = np.array([1.0, 1.0])
Xp = np.linalg.pinv(X2)
assert np.max(np.abs(Xp - X2 / 25)) < 1e-14
assert np.max(np.abs(Xp @ y2 - np.array([3, 6]) / 25)) < 1e-14
rss2p = (Fr(1) - Fr(3, 5)) ** 2 + (Fr(1) - Fr(6, 5)) ** 2
assert rss2p == Fr(1, 5)
for lam_r in (0.5, 1.0, 7.0):
    br = np.linalg.solve(X2.T @ X2 + lam_r * np.eye(2), X2.T @ y2)
    assert np.max(np.abs(br - 3 / (25 + lam_r) * np.array([1, 2]))) < 1e-12
    assert abs(np.linalg.norm(br - Xp @ y2) - 3 * math.sqrt(5) * lam_r / (25 * (25 + lam_r))) < 1e-12
S('P2 slope coef', 3 * math.sqrt(5) / 625, 4)
S('P2 bound coef', math.sqrt(2) / 125, 4)
# Problem 3: points (1, 2), (2, 1), (3, 3)
P3 = np.array([[1.0, 2.0], [2.0, 1.0], [3.0, 3.0]])
ev_u = np.linalg.eigvalsh(P3.T @ P3)
P3c = P3 - P3.mean(axis=0)
ev_c = np.linalg.eigvalsh(P3c.T @ P3c)
assert np.allclose(ev_u, [1, 27]) and np.allclose(ev_c, [1, 3])

page.done()
