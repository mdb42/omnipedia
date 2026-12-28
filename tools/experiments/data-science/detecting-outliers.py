"""Numbers for the Library article detecting-outliers.

Data: NHANES 2017-2018 adults (exploredata.adults()); the raw diastolic readings from BPX_J.
Seeds: 645 for the small sample, the isolation forest and the robust covariance estimate.

1. Masking of z-scores: twenty systolic pressures drawn at random (seed 645) from the adults,
   with one and then two recording errors (a slipped decimal point: the values nearest 128 and
   132 multiplied by ten).
   z-scores, the bound (n - 1)/sqrt(n) on the largest |z|, modified z-scores (Iglewicz and
   Hoaglin) and Tukey's fences on each version.
2. The three univariate rules on whole columns: how many adults each flags for systolic
   pressure, BMI, HDL and CRP (raw and log), against what a normal distribution would give.
3. Two variables: waist circumference against BMI. z-scores on each, Mahalanobis distances with
   the classical and the minimum covariance determinant (MCD) estimates, chi-squared cutoffs,
   and the adults flagged by distance but not by either variable alone.
4. Isolation forest (100 trees, 256-point subsamples) and local outlier factor (20 neighbours)
   on the standardized pair; overlap of their top 10 with the Mahalanobis top 10.
5. An outlier made in processing: diastolic readings of 0, which the survey allows, treated as
   missing, leaving a mean of 8 mm Hg; and what the most extreme values do to a mean.
Writes data/detecting-outliers.json for tools/figures/detecting-outliers.py.

Run: python tools/experiments/data-science/detecting-outliers.py
"""
import os
import sys
import warnings

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

warnings.filterwarnings('ignore')
out = {}
A = ed.adults()


def zs(x):
    return (x - x.mean()) / x.std(ddof=1)


def modz(x):
    med = np.median(x)
    mad = np.median(np.abs(x - med))
    return 0.6745 * (x - med) / mad, med, mad


def fences(x, k=1.5):
    q1, q3 = np.percentile(x, [25, 75])
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


# ------------------------------------------------------------------ 1. masking
print('== 1. Masking: twenty systolic pressures')
rng = np.random.default_rng(645)
pool = A.sbp.dropna().to_numpy()
x0 = np.round(rng.choice(pool, 20, replace=False), 1)
print('  sample:', sorted(x0.tolist()))
print(f'  mean {x0.mean():.2f}, sd {x0.std(ddof=1):.2f}, median {np.median(x0):.2f}, '
      f'MAD {np.median(np.abs(x0 - np.median(x0))):.2f}; bound (n-1)/sqrt(n) = {19 / np.sqrt(20):.3f}')
# choose two values to corrupt: the ones nearest 128 and 132
i1, i2 = int(np.argmin(np.abs(x0 - 128))), int(np.argmin(np.abs(x0 - 132)))
print(f'  values corrupted: {x0[i1]} and {x0[i2]}')
versions = {}
x1 = x0.copy()
x1[i1] = x0[i1] * 10
x2 = x1.copy()
x2[i2] = x0[i2] * 10
for name, x in (('clean', x0), ('one error', x1), ('two errors', x2)):
    z = zs(x)
    m, med, mad = modz(x)
    lo, hi = fences(x)
    zmax = np.abs(z).max()
    versions[name] = dict(x=x, z=z, m=m, fences=[lo, hi])
    print(f'  {name:10s}: mean {x.mean():8.2f} sd {x.std(ddof=1):8.2f} median {med:.2f} MAD {mad:.2f}; '
          f'max |z| {zmax:.3f}; flagged |z|>3: {(np.abs(z) > 3).sum()}, |z|>2.5: {(np.abs(z) > 2.5).sum()}; '
          f'modified |M|>3.5: {(np.abs(m) > 3.5).sum()}; fences ({lo:.2f}, {hi:.2f}) flag {((x < lo) | (x > hi)).sum()}')
    if name != 'clean':
        for i in ((i1,) if name == 'one error' else (i1, i2)):
            print(f'     value {x[i]:.1f}: z {z[i]:.3f}, modified z {m[i]:.2f}')
out['masking'] = versions
out['masking_idx'] = [i1, i2]

# ------------------------------------------------------------------ 2. whole columns
print('== 2. Three rules on whole columns')
cols = {'sbp': A.sbp, 'bmi': A.bmi, 'hdl': A.hdl, 'crp': A.crp, 'log10 crp': np.log10(A.crp)}
rules = {}
for name, s in cols.items():
    x = s.dropna().to_numpy()
    z = zs(x)
    m, _, _ = modz(x)
    lo, hi = fences(x)
    r = dict(n=len(x), z3=int((np.abs(z) > 3).sum()), m35=int((np.abs(m) > 3.5).sum()),
             iqr=int(((x < lo) | (x > hi)).sum()), iqr_hi=int((x > hi).sum()), iqr3=int(((x < fences(x, 3)[0]) | (x > fences(x, 3)[1])).sum()),
             skew=float(stats.skew(x)))
    rules[name] = r
    print(f'  {name:10s} n {len(x)} skew {r["skew"]:.2f}: |z|>3 {r["z3"]}, |M|>3.5 {r["m35"]}, '
          f'1.5 IQR fences {r["iqr"]} ({r["iqr_hi"]} above), 3 IQR fences {r["iqr3"]}')
n_ = 5000
print(f'  normal reference for n = {n_}: |z|>3 expected {n_ * 2 * stats.norm.sf(3):.1f}; '
      f'1.5 IQR fences {n_ * 2 * stats.norm.sf(stats.norm.ppf(0.75) * 4):.1f} '
      f'(share {2 * stats.norm.sf(stats.norm.ppf(0.75) * 4):.5f}); 3 IQR fences {n_ * 2 * stats.norm.sf(stats.norm.ppf(0.75) * 7):.3f}; '
      f'|M|>3.5 {n_ * 2 * stats.norm.sf(3.5):.1f}')
print(f'  0.6745 = Phi^-1(0.75) = {stats.norm.ppf(0.75):.4f}')
out['rules'] = rules

# ------------------------------------------------------------------ 3. Mahalanobis
print('== 3. Waist against BMI')
W = A[['seqn', 'bmi', 'waist', 'sex', 'age', 'height', 'weight']].dropna()
X = W[['bmi', 'waist']].to_numpy()
n = len(X)
mu = X.mean(0)
S = np.cov(X, rowvar=False)
Si = np.linalg.inv(S)
d2 = np.einsum('ij,jk,ik->i', X - mu, Si, X - mu)
r = np.corrcoef(X.T)[0, 1]
print(f'  n {n}; means {mu.round(3)}; sds {np.sqrt(np.diag(S)).round(3)}; r {r:.4f}')
c975, c999 = stats.chi2.ppf(0.975, 2), stats.chi2.ppf(0.999, 2)
print(f'  chi2(2) 0.975 quantile {c975:.3f}, 0.999 quantile {c999:.3f}')
zb, zw = zs(X[:, 0]), zs(X[:, 1])
print(f'  flagged d2 > {c975:.2f}: {(d2 > c975).sum()} ({(d2 > c975).mean():.4f}); d2 > {c999:.2f}: {(d2 > c999).sum()} '
      f'({(d2 > c999).mean():.4f}); expected shares 0.025 and 0.001 under bivariate normality')
quiet = (d2 > c999) & (np.abs(zb) < 2) & (np.abs(zw) < 2)
print(f'  d2 > {c999:.2f} while |z| < 2 on both variables: {quiet.sum()}')
print(f'  mean d2 {d2.mean():.4f} (always p(n-1)/n = {2 * (n - 1) / n:.4f})')
tops = W.assign(d2=d2, zb=zb, zw=zw).sort_values('d2', ascending=False)
print('  ten largest d2:')
for _, rr in tops.head(10).iterrows():
    print(f'    seqn {int(rr.seqn)} sex {int(rr.sex)} age {int(rr.age)} bmi {rr.bmi:.1f} waist {rr.waist:.1f} '
          f'height {rr.height:.1f} weight {rr.weight:.1f}: d2 {rr.d2:.2f}, z_bmi {rr.zb:.2f}, z_waist {rr.zw:.2f}')
qq = W.assign(d2=d2, zb=zb, zw=zw)[quiet].sort_values('d2', ascending=False)
print('  the quiet ones (largest d2 with both |z| < 2):')
for _, rr in qq.head(5).iterrows():
    print(f'    seqn {int(rr.seqn)} sex {int(rr.sex)} age {int(rr.age)} bmi {rr.bmi:.1f} waist {rr.waist:.1f} '
          f'height {rr.height:.1f}: d2 {rr.d2:.2f}, z_bmi {rr.zb:.2f}, z_waist {rr.zw:.2f}')
# residual-from-line view of the same pairs
b = np.polyfit(X[:, 0], X[:, 1], 1)
print(f'  least-squares line waist = {b[0]:.3f} bmi + {b[1]:.2f}; at BMI 43.7 it predicts {np.polyval(b, 43.7):.1f} cm; '
      f'residual sd {np.std(X[:, 1] - np.polyval(b, X[:, 0]), ddof=2):.2f}')
for t in (2, 3, 3.5):
    print(f'  normal two-sided tail beyond {t} sd: {2 * stats.norm.sf(t):.6f}')
from sklearn.covariance import MinCovDet  # noqa: E402
mcd = MinCovDet(random_state=645).fit(X)
d2r = mcd.mahalanobis(X)
print(f'  MCD: location {mcd.location_.round(3)}, sds {np.sqrt(np.diag(mcd.covariance_)).round(3)}, '
      f'r {mcd.covariance_[0, 1] / np.sqrt(mcd.covariance_[0, 0] * mcd.covariance_[1, 1]):.4f}; '
      f'support {mcd.support_.sum()} points')
print(f'  robust d2 > {c975:.2f}: {(d2r > c975).sum()}; > {c999:.2f}: {(d2r > c999).sum()}; '
      f'flagged by robust but not classical at 0.999: {((d2r > c999) & (d2 <= c999)).sum()}; '
      f'by classical but not robust: {((d2 > c999) & (d2r <= c999)).sum()}')
Lx = np.log(X)
Lm, LS = Lx.mean(0), np.cov(Lx, rowvar=False)
d2l = np.einsum('ij,jk,ik->i', Lx - Lm, np.linalg.inv(LS), Lx - Lm)
mcdl = MinCovDet(random_state=645).fit(Lx)
d2lr = mcdl.mahalanobis(Lx)
print(f'  on the log scale: skew of log bmi {stats.skew(Lx[:, 0]):.3f}, log waist {stats.skew(Lx[:, 1]):.3f}; '
      f'classical d2 > {c999:.2f}: {(d2l > c999).sum()} ({(d2l > c999).mean():.4f}); robust: {(d2lr > c999).sum()}; '
      f'97450 classical d2 {d2l[np.where(W.seqn.to_numpy() == 97450)[0][0]]:.2f}, rank {int((d2l > d2l[np.where(W.seqn.to_numpy() == 97450)[0][0]]).sum()) + 1}')
out['maha'] = dict(X=X, d2=d2, d2r=d2r, mu=mu, S=S, mcd_mu=mcd.location_, mcd_S=mcd.covariance_,
                   c975=c975, c999=c999, quiet=np.where(quiet)[0], line=b)

# ------------------------------------------------------------------ 4. iForest and LOF
print('== 4. Isolation forest and LOF on the standardized pair')
from sklearn.ensemble import IsolationForest  # noqa: E402
from sklearn.neighbors import LocalOutlierFactor  # noqa: E402
Z = (X - mu) / np.sqrt(np.diag(S))
iso = IsolationForest(n_estimators=100, max_samples=256, random_state=645).fit(Z)
s_iso = -iso.score_samples(Z)        # the paper's s(x, n): higher = more anomalous
lof = LocalOutlierFactor(n_neighbors=20)
lof.fit(Z)
s_lof = -lof.negative_outlier_factor_
cn = 2 * (np.log(255) + 0.5772156649) - 2 * 255 / 256
print(f'  c(256) = {cn:.3f}')
print(f'  iForest score: median {np.median(s_iso):.3f}, max {s_iso.max():.3f}; above 0.6: {(s_iso > 0.6).sum()}')
print(f'  LOF: median {np.median(s_lof):.3f}, max {s_lof.max():.3f}; above 1.5: {(s_lof > 1.5).sum()}, above 2: {(s_lof > 2).sum()}')
top = {k: set(np.argsort(-v)[:10]) for k, v in (('maha', d2), ('robust', d2r), ('iso', s_iso), ('lof', s_lof))}
for a in top:
    for b_ in top:
        if a < b_:
            print(f'  top-10 overlap {a} & {b_}: {len(top[a] & top[b_])}')
print('  rank correlations of the four scores (Spearman):')
sc = np.vstack([d2, d2r, s_iso, s_lof])
rho = stats.spearmanr(sc.T)[0]
print('   ', np.round(rho, 3).tolist())
for seed in (1, 2, 3, 4, 5):   # robustness of the isolation forest to its seed
    s_k = -IsolationForest(n_estimators=100, max_samples=256, random_state=seed).fit(Z).score_samples(Z)
    print(f'  iForest seed {seed}: Spearman with d2 {stats.spearmanr(s_k, d2)[0]:.3f}, '
          f'top-10 overlap with maha {len(set(np.argsort(-s_k)[:10]) & top["maha"])}, with lof {len(set(np.argsort(-s_k)[:10]) & top["lof"])}')
lof_only = np.argsort(-s_lof)[:10]
print('  LOF top 10 (bmi, waist, d2 rank):', [(round(X[i, 0], 1), round(X[i, 1], 1), int((d2 > d2[i]).sum()) + 1) for i in lof_only])
out['scores'] = dict(iso=s_iso, lof=s_lof, top={k: sorted(int(i) for i in v) for k, v in top.items()})

# ------------------------------------------------------------------ 5. processing and influence
print('== 5. An outlier made in processing')
b0 = ed.sd.read_xpt('BPX_J.xpt')
b0 = b0[b0.SEQN.isin(A.seqn)]
di = b0[['BPXDI1', 'BPXDI2', 'BPXDI3']]
zero = (di == 0)
print(f'  adults with at least one diastolic reading of 0: {int(zero.any(axis=1).sum())}; readings of 0: {int(zero.sum().sum())}; '
      f'adults whose every recorded diastolic reading is 0: {int((zero | di.isna()).all(axis=1).sum() - di.isna().all(axis=1).sum())}')
row = b0[b0.SEQN == 102054][['BPXSY1', 'BPXSY2', 'BPXSY3', 'BPXDI1', 'BPXDI2', 'BPXDI3']]
print('  seqn 102054 readings:', row.to_dict('records'))
mixed = (zero.any(axis=1) & (di > 0).any(axis=1)).sum()
print(f'  adults with both zero and nonzero diastolic readings: {int(mixed)}')
c = A.crp.dropna().sort_values().to_numpy()
k = int(round(0.01 * len(c)))
print(f'  CRP: mean {c.mean():.3f}; without the largest 1% ({k} values) {c[:-k].mean():.3f}; median {np.median(c):.3f} '
      f'and {np.median(c[:-k]):.3f}; geometric mean {10 ** np.log10(c).mean():.3f} and {10 ** np.log10(c[:-k]).mean():.3f}')
w = A.weight.dropna().to_numpy()
print(f'  weight: mean {w.mean():.3f}; without the heaviest ({w.max()}) {np.sort(w)[:-1].mean():.3f}')

save('detecting-outliers', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted.
assert rh(19 / np.sqrt(20), 2) == 4.25 and rh(9 / np.sqrt(10), 2) == 2.85
assert n == 5175 and rh(c975, 3) == 7.378 and rh(c999, 3) == 13.816
assert rh(d2.mean(), 4) == 1.9996 and abs(d2.mean() - 2 * (n - 1) / n) < 1e-9


# Worked problem 1: k equal gross errors. As the error value E grows, each error's z-score tends to
# sqrt((n - k)(n - 1) / (n k)).
def zlim(n_, k_):
    return math.sqrt((n_ - k_) * (n_ - 1) / (n_ * k_))


for k_ in (1, 2, 3):
    xe = x0.copy()
    xe[:k_] = 1e9                      # k equal, enormous errors
    ze = zs(xe)[:k_]
    print(f'  WP1: n = 20, k = {k_}: limit {zlim(20, k_):.3f}; z of the errors at E = 1e9: {ze[0]:.3f}')
    assert abs(ze[0] - zlim(20, k_)) < 1e-6
n_two = next(m_ for m_ in range(3, 100) if zlim(m_, 2) > 3)
print(f'    smallest n at which two equal errors can exceed z = 3: {n_two} (limit {zlim(n_two, 2):.3f}); '
      f'at n = 20: {zlim(20, 2):.3f}')
assert n_two == 21 and rh(zlim(21, 2), 3) == 3.008 and rh(zlim(20, 2), 3) == 2.924 and rh(zlim(20, 3), 3) == 2.320
# the largest k that can still be flagged at 3 for n = 100 and n = 1000
for n_big in (100, 1000):
    kmax = max(k_ for k_ in range(1, n_big) if zlim(n_big, k_) > 3)
    print(f'    n = {n_big}: at most {kmax} equal errors can each have z > 3 (share {kmax / n_big:.3f})')
kmax100 = max(k_ for k_ in range(1, 100) if zlim(100, k_) > 3)
kmax1000 = max(k_ for k_ in range(1, 1000) if zlim(1000, k_) > 3)
assert kmax100 == 9 and kmax1000 == 99

# Worked problem 2: the quiet adult's Mahalanobis distance from two z-scores and one correlation.
iq = int(np.where(W.seqn.to_numpy() == 97450)[0][0])
sd_ = np.sqrt(np.diag(S))
z1, z2 = (X[iq] - mu) / sd_
d2_formula = (z1 ** 2 - 2 * r * z1 * z2 + z2 ** 2) / (1 - r ** 2)
print(f'  WP2: z_bmi {z1:.4f}, z_waist {z2:.4f}, r {r:.4f}; (z1^2 - 2 r z1 z2 + z2^2)/(1 - r^2) = '
      f'{z1 ** 2:.4f} + {-2 * r * z1 * z2:.4f} + {z2 ** 2:.4f} over {1 - r ** 2:.5f} = {d2_formula:.3f}; '
      f'matrix form {d2[iq]:.3f}; with r = 0: {z1 ** 2 + z2 ** 2:.3f}')
assert abs(d2_formula - d2[iq]) < 1e-9
wp2 = (rh(z1, 2), rh(z2, 2), rh(r, 4), rh(z1 ** 2, 3), rh(-2 * r * z1 * z2, 3), rh(z2 ** 2, 3), rh(1 - r ** 2, 4),
       rh(d2_formula, 2), rh(z1 ** 2 + z2 ** 2, 2))
print('    rounded', wp2)
# the residual from the waist-on-BMI line, in residual sds, squared, plus the BMI z-score squared
b_ = S[0, 1] / S[0, 0]
res_ = (X[iq, 1] - mu[1]) - b_ * (X[iq, 0] - mu[0])
s_res = math.sqrt(S[1, 1] - S[0, 1] ** 2 / S[0, 0])
print(f'    residual {res_:.2f} cm, residual sd (n-1 divisor) {s_res:.3f}; (res/s)^2 + z1^2 = '
      f'{(res_ / s_res) ** 2 + z1 ** 2:.3f}')
assert abs((res_ / s_res) ** 2 + z1 ** 2 - d2[iq]) < 1e-9
wp2b = (rh(res_, 1), rh(s_res, 2), rh((res_ / s_res) ** 2, 2), rh(z1 ** 2, 2))
print('    rounded', wp2b)

# Worked problem 3: how many errors each rule withstands (the twenty pressures, k values times ten).
order = np.random.default_rng(645).permutation(20)
print('  WP3: k errors (values times ten, chosen in a seeded order):')
tab3 = []
for k_ in range(1, 11):
    xe = x0.copy()
    idx = order[:k_]
    xe[idx] = x0[idx] * 10
    z = zs(xe)
    m, med, mad = modz(xe)
    lo, hi = fences(xe)
    row = (k_, int((np.abs(z[idx]) > 3).sum()), int((np.abs(m[idx]) > 3.5).sum()),
           int(((xe[idx] < lo) | (xe[idx] > hi)).sum()), float(med), float(mad))
    tab3.append(row)
    print(f'    k {k_:2d}: errors flagged by |z|>3 {row[1]:2d}, |M|>3.5 {row[2]:2d}, fences {row[3]:2d}; '
          f'median {med:.2f}, MAD {mad:.2f}')
assert wp2 == (1.97, -0.26, 0.9052, 3.867, 0.923, 0.067, 0.1806, 26.91, 3.93)
assert wp2b == (-35.1, 7.32, 23.04, 3.87)
assert [(t_[1], t_[2], t_[3]) for t_ in tab3] == [(1, 1, 1), (1, 2, 2), (0, 3, 3), (0, 4, 4), (0, 5, 5), (0, 6, 0),
                                                 (0, 7, 0), (0, 8, 0), (0, 9, 0), (0, 0, 0)]
assert rh(tab3[8][4], 2) == 147.3 and rh(tab3[8][5], 2) == 43.65 and rh(tab3[9][4], 2) == 590.15
assert rh(1 / (1 - r ** 2), 2) == 5.54 and rh(zlim(11, 1), 2) == 3.02
assert rh(z1 ** 2 + (-2 * r * z1 * z2) + z2 ** 2, 3) == 4.858
assert rh(zlim(100, 9), 3) > 3 and zlim(100, 10) < 3
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
sk_b, sk_w = stats.skew(Lx[:, 0]), stats.skew(Lx[:, 1])
print(f'  log BMI skewness {sk_b:.4f}, log waist {sk_w:.4f}')
assert rh(sk_b, 2) == 0.28 and rh(sk_w, 2) == 0.01
# the exact expression for z^2 of k equal errors at value E, and its limit
for k_ in (1, 2, 3):
    rest = x0[k_:]
    m0, Q0 = rest.mean(), ((rest - rest.mean()) ** 2).sum()
    for E_ in (1e3, 1e6):
        xe = np.concatenate([np.full(k_, E_), rest])
        z_exact = zs(xe)[0] ** 2
        formula = (19 * (20 - k_) ** 2 * (E_ - m0) ** 2 / 400) / (Q0 + k_ * (20 - k_) * (E_ - m0) ** 2 / 20)
        assert abs(z_exact - formula) < 1e-9 * formula
print('  correction asserts passed')

# ------------------------------------------------------------------ page values (Dec 2026)
# Every number the revised page prints that the blocks above print without asserting, asserted here
# (rounded half up from the unrounded value, as the page prints it), and the counts added in the
# revision: the next-lowest diastolic means, the fourth reading column, and how many of the means
# that the zero rule distorted any univariate rule can see.
print('== Page values (Dec 2026)')
# 1. the twenty pressures
v0, v1, v2 = versions['clean'], versions['one error'], versions['two errors']
assert (x0.min(), x0.max()) == (99.3, 188.0)
assert (rh(x0.mean(), 1), rh(x0.std(ddof=1), 1), rh(np.median(x0), 1)) == (127.6, 20.7, 125.3)
assert rh(np.median(np.abs(x0 - np.median(x0))), 1) == 13.7
assert rh(np.abs(v0['z']).max(), 2) == 2.91 and int(np.argmax(v0['z'])) == int(np.argmax(x0))
assert (rh(x1.mean(), 1), rh(x1.std(ddof=1), 1), rh(v1['z'][i1], 2)) == (185.8, 261.4, 4.24)
assert (rh(x2.mean(), 1), rh(x2.std(ddof=1), 1)) == (244.9, 362.5)
assert (rh(v2['z'][i1], 2), rh(v2['z'][i2], 2)) == (2.89, 2.95)
assert (rh(v1['m'][i1], 1), rh(v2['m'][i1], 1), rh(v2['m'][i2], 1)) == (46.3, 46.2, 47.0)
assert (rh(np.median(x1), 1), rh(np.median(x2), 1)) == (126.3, 128.0)
assert rh(modz(x1)[2], 1) == 17.0 and rh(modz(x2)[2], 1) == 17.0
i188 = int(np.argmax(x0))
assert rh(v0['m'][i188], 2) == 3.09 and abs(v0['m']).max() == v0['m'][i188]
assert rh(v0['fences'][1], 1) == 175.9 and ((x0 < v0['fences'][0]) | (x0 > v0['fences'][1])).sum() == 1
assert rh(v2['fences'][1], 1) == 190.7 and x2[i188] < v2['fences'][1]
assert (x2 > v2['fences'][1]).sum() == 2 and (x2[[i1, i2]] > v2['fences'][1]).all()
print('  twenty pressures: asserted')
# 2. whole columns
tab2 = {'sbp': (5247, 1.04, 60, 66, 149, 11, 147), 'bmi': (5434, 1.26, 72, 78, 156, 21, 156),
        'hdl': (5176, 1.31, 44, 36, 128, 19, 126), 'crp': (5146, 7.89, 104, 510, 422, 181, 422),
        'log10 crp': (5146, 0.35, 23, 2, 32, 0, 32)}
for name_, t_ in tab2.items():
    r_ = rules[name_]
    assert (r_['n'], rh(r_['skew'], 2), r_['z3'], r_['m35'], r_['iqr'], r_['iqr3'], r_['iqr_hi']) == t_, name_
sh15 = 2 * stats.norm.sf(stats.norm.ppf(0.75) * 4)
assert (rh(5000 * 2 * stats.norm.sf(3), 1), rh(5000 * 2 * stats.norm.sf(3.5), 1), rh(5000 * sh15, 1),
        rh(5000 * 2 * stats.norm.sf(stats.norm.ppf(0.75) * 7), 1)) == (13.5, 2.3, 34.9, 0.0)
assert rh(100 * sh15, 2) == 0.70 and rh(100 * 2 * stats.norm.sf(3), 2) == 0.27
assert (rh(100 * 510 / 5146, 1), rh(100 * 422 / 5146, 1)) == (9.9, 8.2)
assert rh(rules['crp']['skew'], 1) == 7.9
print('  whole-column table: asserted')
# 3. waist and BMI
assert rh(r, 3) == 0.905 and (rh(b[0], 3), rh(b[1], 2)) == (2.170, 35.99)
assert rh(np.polyval(b, 43.7), 1) == 130.8
res_sd = np.std(X[:, 1] - np.polyval(b, X[:, 0]), ddof=2)
assert rh(res_sd, 2) == 7.32 and rh(res_sd, 1) == 7.3
assert (d2 > c975).sum() == 184 and (d2 > c999).sum() == 47
assert (rh(100 * (d2 > c975).mean(), 1), rh(100 * (d2 > c999).mean(), 2)) == (3.6, 0.91)
assert quiet.sum() == 1 and int((d2 > d2[iq]).sum()) + 1 == 8 and rh(d2[iq], 1) == 26.9
top10 = tops.head(10)
assert (top10.sex == 2).all() and int(top10.bmi.between(58, 68).sum()) == 8
assert (top10.waist.to_numpy() < np.polyval(b, top10.bmi.to_numpy())).all()     # all ten below the line
assert (d2l > c999).sum() == 10 and rh(100 * (d2l > c999).mean(), 2) == 0.19
assert int((d2l > d2l[iq]).sum()) + 1 == 2
mcd_sd = np.sqrt(np.diag(mcd.covariance_))
assert (rh(mcd.location_[0], 1), rh(mcd.location_[1], 1), rh(mcd_sd[0], 1), rh(mcd_sd[1], 1)) == (28.1, 97.5, 5.3, 14.8)
assert (rh(np.sqrt(S[0, 0]), 1), rh(np.sqrt(S[1, 1]), 1)) == (7.2, 17.2) and mcd.support_.sum() == 4700
assert (d2r > c999).sum() == 207 and ((d2 > c999) & (d2r <= c999)).sum() == 0 and (d2lr > c999).sum() == 31
ang = [np.degrees(np.arctan2(*np.linalg.eigh(M_)[1][:, -1][::-1])) % 180 for M_ in (S, mcd.covariance_)]
print(f'  major-axis angle: classical {ang[0]:.1f} degrees, MCD {ang[1]:.1f} degrees')
assert 1 < ang[1] - ang[0] < 5           # the MCD ellipse is turned slightly (about 3 degrees)
print('  waist and BMI: asserted')
# 4. isolation forest and LOF
assert rh(cn, 3) == 10.245
assert (rh(np.median(s_iso), 3), rh(s_iso.max(), 3), rh(np.median(s_lof), 3), rh(s_lof.max(), 2)) == (0.446, 0.770, 1.013, 3.42)
assert rh(rho[0, 2], 3) == 0.923 and len(top['iso'] & top['maha']) == 3 and len(top['iso'] & top['lof']) == 0
assert (rh(rho[0, 3], 3), rh(rho[1, 3], 3), rh(rho[2, 3], 3)) == (0.363, 0.366, 0.320)
seed_rho, seed_ov, seed_lof = [], [], []
for seed in (1, 2, 3, 4, 5):
    s_k = -IsolationForest(n_estimators=100, max_samples=256, random_state=seed).fit(Z).score_samples(Z)
    tk = set(np.argsort(-s_k)[:10])
    seed_rho.append(stats.spearmanr(s_k, d2)[0])
    seed_ov.append(len(tk & top['maha']))
    seed_lof.append(len(tk & top['lof']))
assert (rh(min(seed_rho), 3), rh(max(seed_rho), 3)) == (0.918, 0.928)
assert (min(seed_ov), max(seed_ov), max(seed_lof)) == (2, 3, 0)
lof10 = np.argsort(-s_lof)[:10]
assert int(lof10[1]) == iq and int((X[lof10, 0] < 18).sum()) == 3
assert any(rh(X[i, 0], 1) == 14.9 and rh(X[i, 1], 1) == 80.0 for i in lof10)
assert rh(min(X[i, 0] for i in top['iso']), 1) == 57.7
print(f'  iForest top 10: lowest BMI {min(X[i, 0] for i in top["iso"]):.1f}; LOF top 10 with BMI < 18: '
      f'{int((X[lof10, 0] < 18).sum())}')
print('  detectors: asserted')
# 5. the diastolic zeros (first three reading columns), and what the rules see of them
assert int(zero.any(axis=1).sum()) == 53 and int(zero.sum().sum()) == 83 and int(mixed) == 38
assert int((zero | di.isna()).all(axis=1).sum() - di.isna().all(axis=1).sum()) == 15
r102054 = b0[b0.SEQN == 102054]
assert r102054[['BPXDI1', 'BPXDI2', 'BPXDI3']].to_numpy().tolist() == [[0.0, 0.0, 8.0]]
assert r102054[['BPXSY4', 'BPXDI4']].isna().all(axis=None)        # no fourth reading
n4 = int(b0.BPXDI4.notna().sum())
dbp = A.dbp.dropna().to_numpy()
low3 = np.sort(dbp)[:3]
print(f'  diastolic means: {len(dbp)}; lowest three {low3.tolist()}; adults with a fourth diastolic reading: {n4}')
assert len(dbp) == 5232 and low3.tolist() == [8.0, 12.0, 27.0] and n4 == 454
mixed_seqn = b0.SEQN[zero.any(axis=1) & (di > 0).any(axis=1)]
mv = A.set_index('seqn').dbp.loc[mixed_seqn].to_numpy()
zd = zs(dbp)
md_, med_d, mad_d = modz(dbp)
lo_d, hi_d = fences(dbp)
lab = dict(z=int((np.abs((mv - dbp.mean()) / dbp.std(ddof=1)) > 3).sum()),
           m=int((np.abs(0.6745 * (mv - med_d) / mad_d) > 3.5).sum()),
           f=int(((mv < lo_d) | (mv > hi_d)).sum()))
allab = dict(z=int((np.abs(zd) > 3).sum()), m=int((np.abs(md_) > 3.5).sum()), f=int(((dbp < lo_d) | (dbp > hi_d)).sum()))
one_rd = int((zero.any(axis=1) & ((di > 0).sum(axis=1) == 1)).sum())
print(f'  of the 38 adults with zero and nonzero readings, labeled by |z|>3 {lab["z"]}, |M|>3.5 {lab["m"]}, '
      f'fences {lab["f"]}; resting on one nonzero reading {one_rd}; whole column {allab}')
assert lab == dict(z=6, m=4, f=8) and allab == dict(z=33, m=22, f=85) and one_rd == 11
# influence of extremes on a mean
assert len(w) == 5444 and w.max() == 242.6 and (rh(w.mean(), 3), rh(np.sort(w)[:-1].mean(), 3)) == (82.469, 82.440)
assert k == 51 and (rh(c.mean(), 3), rh(c[:-k].mean(), 3)) == (4.170, 3.554)
assert (rh(np.median(c), 3), rh(np.median(c[:-k]), 3)) == (1.940, 1.910)
assert (rh(10 ** np.log10(c).mean(), 3), rh(10 ** np.log10(c[:-k]).mean(), 3)) == (2.050, 1.982)
assert rh(100 * (c.mean() - c[:-k].mean()) / c.mean(), 0) == 15
# worked problem 3: the MAD at k = 10
assert rh(tab3[9][5], 1) == 486.0
print('  page-values asserts passed')
# the three lowest diastolic means (8, 12, 27) all belong to adults with a zero among their first three readings
assert set(low3.tolist()) <= set(mv.tolist()) and sorted(mv.tolist())[:3] == [8.0, 12.0, 27.0]
print('  lowest three diastolic means all from adults with zero readings: asserted')
# no rule labels 30 of the 38 changed means (the union of the three rules labels 8); the mean of 8 mm Hg is
# labeled by all three; the quiet adult's height and weight; worked problem 2's z-scores at four decimals
union = (np.abs((mv - dbp.mean()) / dbp.std(ddof=1)) > 3) | (np.abs(0.6745 * (mv - med_d) / mad_d) > 3.5) | (mv < lo_d) | (mv > hi_d)
assert int(union.sum()) == 8 and int((~union).sum()) == 30
assert abs((8 - dbp.mean()) / dbp.std(ddof=1)) > 3 and abs(0.6745 * (8 - med_d) / mad_d) > 3.5 and 8 < lo_d
assert (rh(W.height.to_numpy()[iq], 1), rh(W.weight.to_numpy()[iq], 1)) == (165.1, 119.0)
assert (rh(z1, 4), rh(z2, 4)) == (1.9665, -0.2593)
print('  union, 8 mm Hg, quiet adult, WP2 z-scores: asserted')
# Standardizing matters only for LOF: the Mahalanobis distance and the isolation forest's scores are the same
# on the raw and the standardized pair; LOF's ranking changes.
d2z = np.einsum('ij,jk,ik->i', Z - Z.mean(0), np.linalg.inv(np.cov(Z, rowvar=False)), Z - Z.mean(0))
assert np.allclose(d2z, d2, rtol=1e-9, atol=1e-9)
s_iso_raw = -IsolationForest(n_estimators=100, max_samples=256, random_state=645).fit(X).score_samples(X)
assert np.abs(s_iso_raw - s_iso).max() < 1e-12
s_lof_raw = -LocalOutlierFactor(n_neighbors=20).fit(X).negative_outlier_factor_
rho_lof_raw = stats.spearmanr(s_lof_raw, s_lof)[0]
ov_lof_raw = len(set(np.argsort(-s_lof_raw)[:10]) & top['lof'])
print(f'  raw against standardized: Mahalanobis and iForest unchanged; LOF Spearman {rho_lof_raw:.3f}, top-10 overlap {ov_lof_raw}')
assert rh(rho_lof_raw, 3) == 0.799 and ov_lof_raw == 9
print('  scaling asserts passed')

# ------------------------------------------------------------------ fix round (Dec 2026)
# scikit-learn 1.6.1's MinCovDet returns the plain mean and divisor-n covariance of the reweighted support,
# with no final consistency factor. The factor of Hubert, Debruyne and Rousseeuw's c0 formula at alpha = 0.975,
# c1 = 0.975 / F_{chi2(p+2)}(chi2_{p,0.975}), gives the consistent version's counts.
print('== Fix round (Dec 2026)')
sup_ = mcd.support_
assert np.allclose(mcd.covariance_, np.cov(X[sup_], rowvar=False, bias=True)) and np.allclose(mcd.location_, X[sup_].mean(0))
c1 = 0.975 / stats.chi2.cdf(c975, 4)
n_c1, n_c1_log = int((d2r / c1 > c999).sum()), int((d2lr / c1 > c999).sum())
print(f'  c1 = {c1:.4f}; 0.999 contour with c1: {n_c1} (raw scale), {n_c1_log} (log scale); '
      f'without: {(d2r > c999).sum()}, {(d2lr > c999).sum()}; sds with c1 {mcd_sd[0] * np.sqrt(c1):.2f}, {mcd_sd[1] * np.sqrt(c1):.2f}')
assert rh(c1, 3) == 1.104 and n_c1 == 178 and n_c1_log == 18 and (d2r > c999).sum() == 207 and (d2lr > c999).sum() == 31
assert ((d2 > c999) & (d2r / c1 <= c999)).sum() == 0        # still includes all 47 classical labels
assert (rh(mcd_sd[0] * np.sqrt(c1), 1), rh(mcd_sd[1] * np.sqrt(c1), 1)) == (5.6, 15.6)
# adult 97450's BMI and waist; the expected count beyond the 0.999 contour; the 15 adults with only zeros
assert (rh(X[iq, 0], 1), rh(X[iq, 1], 1)) == (43.7, 95.7)
assert rh(0.001 * n, 1) == 5.2
only0 = b0.SEQN[(zero | di.isna()).all(axis=1) & ~di.isna().all(axis=1)]
Ai = A.set_index('seqn')
assert len(only0) == 15 and Ai.sbp.loc[only0].notna().all() and Ai.dbp.loc[only0].isna().all()
# worked problem 2 displayed inputs, unrounded: residual -35.12, residual sd 7.318, ratio squared 23.04
assert (rh(res_, 2), rh(s_res, 3), rh((res_ / s_res) ** 2, 2)) == (-35.12, 7.318, 23.04)
print('  fix-round asserts passed')
assert rh(1 - r ** 2, 5) == 0.18055 and (rh(res_, 3), rh(s_res, 4)) == (-35.123, 7.3176)
assert rh(abs(rh(res_, 3)) / rh(s_res, 4), 6) > 0 and rh((rh(res_, 3) / rh(s_res, 4)) ** 2, 2) == 23.04   # displayed inputs give the result
assert rh(rh(z1 ** 2 - 2 * r * z1 * z2 + z2 ** 2, 3) / rh(1 - r ** 2, 5), 2) == 26.91
print('  worked problem 2 displayed values: asserted')
