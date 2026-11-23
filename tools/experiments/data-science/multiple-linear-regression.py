"""Numbers for the Library article multiple-linear-regression.

Data: the diabetes study (Efron et al., 2004; scikit-learn's load_diabetes, original units) and
Anscombe's (1973) second data set.

1. Progression on BMI alone, BMI + BP, BMI + BP + S5: coefficients, R squared, adjusted R squared,
   and the omitted-variable identity that links the simple and multiple BMI slopes.
2. The normal equations solved directly versus scikit-learn.
3. All ten variables: coefficients with standard errors and t statistics, R squared, adjusted R
   squared, and variance inflation factors (S1 and S2, total cholesterol and LDL, are collinear).
4. The sex variable (coded 1 and 2) as an indicator, and one-hot columns.
5. An interaction, BMI x BP.
6. Polynomial terms: Anscombe set 2 with a quadratic; the number of columns PolynomialFeatures
   makes; and 10-fold cross-validated R squared (KFold shuffled with random_state=0) for degrees 1
   to 3 on three and on ten variables.
Writes data/multiple-linear-regression.json for tools/figures/multiple-linear-regression.py.

Run: python tools/experiments/data-science/multiple-linear-regression.py
"""
import os
import sys
from math import comb

import numpy as np
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import diabetes, anscombe_sets, save  # noqa: E402

X, y, names = diabetes()
n = len(y)
col = {nm: X[:, j] for j, nm in enumerate(names)}
tss = ((y - y.mean()) ** 2).sum()


def fit(cols, extra=None, label=None):
    """OLS of y on the named columns (plus optional extra columns). Prints a table."""
    parts = [col[c] for c in cols] + ([] if extra is None else list(extra.values()))
    labels = list(cols) + ([] if extra is None else list(extra.keys()))
    A = np.column_stack([np.ones(n)] + parts)
    AtA = A.T @ A
    b = np.linalg.solve(AtA, A.T @ y)
    e = y - A @ b
    p = A.shape[1] - 1
    s2 = (e @ e) / (n - p - 1)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(AtA)))
    r2 = 1 - (e @ e) / tss
    adj = 1 - (1 - r2) * (n - 1) / (n - p - 1)
    print(f'\n{label or " + ".join(labels)}: R2 {r2:.4f}, adjusted R2 {adj:.4f}, RSE {np.sqrt(s2):.2f}')
    for nm, bi, si in zip(['intercept'] + labels, b, se):
        t = bi / si
        pv = 2 * stats.t.sf(abs(t), n - p - 1)
        print(f'   {nm:10s} {bi:10.4f}  SE {si:8.4f}  t {t:6.2f}  p {pv:.2g}')
    return b, se, r2, adj, e


print('=== 1. Adding variables ===')
b1, _, r2_1, adj_1, _ = fit(['bmi'])
b2, _, r2_2, adj_2, _ = fit(['bmi', 'bp'])
b3, se3, r2_3, adj_3, e3 = fit(['bmi', 'bp', 's5'])

# omitted-variable identity: simple slope = multiple slope + b_bp * (slope of bp on bmi)
xb = col['bmi'] - col['bmi'].mean()
d = (xb * (col['bp'] - col['bp'].mean())).sum() / (xb ** 2).sum()
print(f'\nslope of BP on BMI: {d:.4f}')
print(f'identity: {b2[1]:.4f} + {b2[2]:.4f} * {d:.4f} = {b2[1] + b2[2] * d:.4f} (simple slope {b1[1]:.4f})')
print(f'correlation BMI-BP {np.corrcoef(col["bmi"], col["bp"])[0, 1]:.3f}, '
      f'BMI-S5 {np.corrcoef(col["bmi"], col["s5"])[0, 1]:.3f}, BP-S5 {np.corrcoef(col["bp"], col["s5"])[0, 1]:.3f}')

pt = dict(bmi=30.0, bp=100.0, s5=5.0)
pred3 = b3[0] + b3[1] * pt['bmi'] + b3[2] * pt['bp'] + b3[3] * pt['s5']
print(f'prediction at BMI 30, BP 100, S5 5.0: {pred3:.1f}')
print(f'S5 range {col["s5"].min():.3f} to {col["s5"].max():.3f}, mean {col["s5"].mean():.3f}; '
      f'BP mean {col["bp"].mean():.2f}')

print('\n=== 2. Normal equations ===')
A = np.column_stack([np.ones(n), col['bmi'], col['bp'], col['s5']])
AtA = A.T @ A
Aty = A.T @ y
print('X^T X =\n', np.round(AtA, 2))
print('X^T y =', np.round(Aty, 1))
bn = np.linalg.solve(AtA, Aty)
m = LinearRegression().fit(np.column_stack([col['bmi'], col['bp'], col['s5']]), y)
print('solve:', np.round(bn, 4), ' scikit-learn:', round(m.intercept_, 4), np.round(m.coef_, 4))
print(f'residuals orthogonal to columns: max |X^T e| = {np.abs(A.T @ e3).max():.2e}')

print('\n=== 3. All ten variables ===')
ball, seall, r2_all, adj_all, _ = fit(names, label='all ten')
vif = {}
for j, nm in enumerate(names):
    others = np.column_stack([np.ones(n)] + [X[:, k] for k in range(10) if k != j])
    c = np.linalg.lstsq(others, X[:, j], rcond=None)[0]
    res = X[:, j] - others @ c
    r2j = 1 - (res @ res) / ((X[:, j] - X[:, j].mean()) ** 2).sum()
    vif[nm] = 1 / (1 - r2j)
print('VIF:', {k: round(v, 2) for k, v in vif.items()})
print(f'correlation S1-S2 {np.corrcoef(col["s1"], col["s2"])[0, 1]:.3f}')
print('S1 alone with BMI, BP, S5:', end='')
fit(['bmi', 'bp', 's5', 's1'])
print(f'S2 alone with BMI, BP, S5: ', end='')
fit(['bmi', 'bp', 's5', 's2'])

print('\n=== 4. Sex as an indicator ===')
sex2 = (col['sex'] == 2).astype(float)
print(f'sex = 1: {(col["sex"] == 1).sum()} patients, mean progression {y[col["sex"] == 1].mean():.2f}; '
      f'sex = 2: {(col["sex"] == 2).sum()}, mean {y[col["sex"] == 2].mean():.2f}')
for v in ('bmi', 'bp', 's5'):
    print(f'   mean {v}: sex 1 {col[v][col["sex"] == 1].mean():.3f}, sex 2 {col[v][col["sex"] == 2].mean():.3f}')
fit([], extra={'sex2': sex2}, label='indicator for sex = 2 only')
fit(['bmi', 'bp', 's5'], extra={'sex2': sex2}, label='BMI + BP + S5 + indicator')
fit(['bmi', 'bp'], extra={'sex2': sex2}, label='BMI + BP + indicator')

print('\n=== 5. Interaction BMI x BP ===')
bi_, sei_, r2i, adji, _ = fit(['bmi', 'bp'], extra={'bmi*bp': col['bmi'] * col['bp']})
for bpv in (80, 95, 110):
    print(f'   BMI slope at BP {bpv}: {bi_[1] + bi_[3] * bpv:.3f}')
print(f'   BP 10th, 90th percentiles: {np.percentile(col["bp"], 10):.1f}, {np.percentile(col["bp"], 90):.1f}')

print('\n=== 6. Polynomial terms ===')
ax, ay = anscombe_sets()[1]
for deg in (1, 2):
    pf = PolynomialFeatures(deg)
    mm = LinearRegression().fit(pf.fit_transform(ax[:, None]), ay)
    print(f'Anscombe set 2, degree {deg}: intercept {mm.intercept_:.4f}, coef {np.round(mm.coef_, 5).tolist()}, '
          f'R2 {mm.score(pf.transform(ax[:, None]), ay):.5f}')
pf = PolynomialFeatures(2)
pf.fit(np.zeros((1, 2)))
print('degree 2 on two inputs:', list(pf.get_feature_names_out(['x1', 'x2'])))
for p in (2, 3, 10):
    print(f'p = {p}: columns with bias for degree 2: {comb(p + 2, 2)}, degree 3: {comb(p + 3, 3)}')
kf = KFold(10, shuffle=True, random_state=0)
cv = {}
for label, cols in (('three', [2, 3, 8]), ('ten', list(range(10)))):
    for deg in (1, 2, 3):
        mdl = make_pipeline(PolynomialFeatures(deg, include_bias=False), LinearRegression())
        s = cross_val_score(mdl, X[:, cols], y, cv=kf, scoring='r2')
        mdl.fit(X[:, cols], y)
        tr = mdl.score(X[:, cols], y)
        k = mdl[0].n_output_features_
        cv[f'{label}-{deg}'] = dict(features=int(k), train=float(tr), cv_mean=float(s.mean()),
                                    cv_median=float(np.median(s)), folds=s.tolist())
        print(f'{label:5s} variables, degree {deg}: {k:3d} features, training R2 {tr:.3f}, '
              f'10-fold R2 mean {s.mean():.3f}, median {np.median(s):.3f}, min {s.min():.3f}')

save('multiple-linear-regression', dict(
    bmi=col['bmi'].tolist(), bp=col['bp'].tolist(), s5=col['s5'].tolist(), y=y.tolist(),
    b1=b1.tolist(), b2=b2.tolist(), b3=b3.tolist(), interaction=bi_.tolist(),
    anscombe2=dict(x=ax.tolist(), y=ay.tolist()), cv=cv,
    coef_all=dict(zip(['intercept'] + names, ball.tolist())), se_all=dict(zip(['intercept'] + names, seall.tolist())),
    vif=vif))


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402


def rhu(v, d):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# X^T X is positive definite: b^T X^T X b = ||X b||^2, and the columns are independent (full rank)
assert np.linalg.matrix_rank(A) == 4 and np.all(np.linalg.eigvalsh(AtA) > 0)

# Number of polynomial columns: C(p + d, d) by stars and bars
assert all(PolynomialFeatures(d).fit(np.zeros((1, p))).n_output_features_ == comb(p + d, d)
           for p in (2, 3, 10) for d in (2, 3))

# Problem 1: the variance inflation factor read off the standard error of S1
e_all = y - np.column_stack([np.ones(n), X]) @ ball
rse_all = np.sqrt((e_all @ e_all) / (n - 11))
s1c = col['s1'] - col['s1'].mean()
S11 = (s1c ** 2).sum()
se_s1 = rse_all / np.sqrt(S11 * (1 - (1 - 1 / vif['s1'])))
se_s1_alone = rse_all / np.sqrt(S11)
print(f'P1: RSE {rse_all:.2f}, S11 {S11:,.0f}, R^2 of S1 on the others {1 - 1 / vif["s1"]:.4f}, '
      f'SE(S1) = RSE / sqrt(S11 (1 - R^2)) = {se_s1:.4f}; without collinearity it would be {se_s1_alone:.4f}; '
      f'ratio {se_s1 / se_s1_alone:.2f} = sqrt(VIF) = {np.sqrt(vif["s1"]):.2f}')
assert abs(se_s1 - seall[5]) < 1e-9 and rhu(se_s1, 4) == 0.5733
assert rhu(rse_all, 2) == 54.15 and rhu(S11, 0) == 528193 and rhu(1 - 1 / vif['s1'], 4) == 0.9831
assert rhu(se_s1_alone, 4) == 0.0745 and rhu(np.sqrt(vif['s1']), 2) == 7.69

# Problem 2: the omitted-variable identity with two omitted inputs
d_bp = (xb * col['bp']).sum() / (xb ** 2).sum()
d_s5 = (xb * col['s5']).sum() / (xb ** 2).sum()
rebuilt = b3[1] + b3[2] * d_bp + b3[3] * d_s5
print(f'P2: slopes on BMI: BP {d_bp:.4f}, S5 {d_s5:.5f}; {b3[1]:.4f} + {b3[2]:.4f} x {d_bp:.4f} + '
      f'{b3[3]:.4f} x {d_s5:.5f} = {rebuilt:.4f}; parts {b3[2] * d_bp:.4f} and {b3[3] * d_s5:.4f}')
assert abs(rebuilt - b1[1]) < 1e-10
assert rhu(d_bp, 4) == 1.2379 and rhu(d_s5, 5) == 0.05275
assert rhu(b3[2] * d_bp, 4) == 1.1177 and rhu(b3[3] * d_s5, 4) == 2.6153

# Problem 3: the degree-3 model on ten inputs has 11 exactly redundant columns (revised after review)
import scipy.linalg as sla  # noqa: E402
Z = PolynomialFeatures(3).fit_transform(X)
rank_raw = np.linalg.matrix_rank(Z)
sexv = col['sex']
assert np.array_equal(sexv ** 2, 3 * sexv - 2) and np.array_equal(sexv ** 3, 7 * sexv - 6)
fnames = PolynomialFeatures(3, include_bias=False).fit(X).get_feature_names_out(names)
keep3 = np.array([('sex^2' not in f and 'sex^3' not in f) for f in fnames])
assert Z.shape[1] == 286 and rank_raw == 275 and len(fnames) - keep3.sum() == 11


def cv_cubic(cols, solver, standardize=False):
    """Ten-fold CV R^2 (same folds as the table) of the cubic model on the given columns."""
    out = []
    for tr, te in kf.split(X):
        Xtr, Xte = X[tr], X[te]
        if standardize:
            sc = StandardScaler().fit(Xtr)
            Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
        pfk = PolynomialFeatures(3, include_bias=False).fit(Xtr)
        Atr = np.column_stack([np.ones(len(tr)), pfk.transform(Xtr)[:, cols]])
        Ate = np.column_stack([np.ones(len(te)), pfk.transform(Xte)[:, cols]])
        bk = solver(Atr, y[tr])
        ek = y[te] - Ate @ bk
        out.append(1 - (ek @ ek) / ((y[te] - y[te].mean()) ** 2).sum())
    return float(np.mean(out)), float(np.median(out))


def qr_solve(A_, b_):
    Q, R = np.linalg.qr(A_)
    return sla.solve_triangular(R, Q.T @ b_)


solvers = {'QR': qr_solve, 'numpy lstsq': lambda A_, b_: np.linalg.lstsq(A_, b_, rcond=None)[0],
           'scipy gelsd': lambda A_, b_: sla.lstsq(A_, b_)[0],
           'scipy gelsy': lambda A_, b_: sla.lstsq(A_, b_, lapack_driver='gelsy')[0]}
reduced = {}
for nm, fsolve in solvers.items():
    for stdz in (False, True):
        reduced[(nm, stdz)] = cv_cubic(keep3, fsolve, stdz)
print('P3: redundant columns removed (275 columns with the constant, full rank):')
for k_, v_ in reduced.items():
    print(f'    {k_[0]:12s} {"standardized" if k_[1] else "raw         "}: mean {v_[0]:.4f}, median {v_[1]:.4f}')
    assert rhu(v_[0], 3) == -14.792 and rhu(v_[1], 3) == -3.740
allcols = np.ones(len(fnames), bool)
full = {nm: cv_cubic(allcols, solvers[nm]) for nm in ('numpy lstsq', 'scipy gelsd', 'scipy gelsy')}
loose = cv_cubic(allcols, lambda A_, b_: sla.lstsq(A_, b_, cond=1e-12)[0])
print('    all 286 columns: ' + ', '.join(f'{k_} {v_[0]:.3f}' for k_, v_ in full.items())
      + f', scikit-learn {cv["ten-3"]["cv_mean"]:.3f}; gelsd with cutoff 1e-12: {loose[0]:.2f}')
# On the rank-deficient design the third decimal depends on the solver and library version; the values quoted on
# the page are those of NumPy 2.4.6, SciPy 1.17.1 and scikit-learn 1.5.2 (-14.796, -14.779, -14.792, -14.800).
for v_ in [full[k_][0] for k_ in full] + [cv['ten-3']['cv_mean']]:
    assert -14.81 < v_ < -14.77
assert rhu(loose[0], 1) == -12.8
# singular values in the first training fold, columns scaled to unit length
tr0, _ = next(kf.split(X))
A0 = np.column_stack([np.ones(len(tr0)), PolynomialFeatures(3, include_bias=False).fit_transform(X[tr0])])
sv0 = np.linalg.svd(A0 / np.linalg.norm(A0, axis=0), compute_uv=False)
rel = sv0 / sv0[0]
print(f'    fold 1: 275th relative singular value {rel[274]:.1e}; the 11 smallest {rel[-11:].min():.1e} '
      f'to {rel[-11:].max():.1e}')
assert 1e-10 < rel[274] < 1e-8 and rel[-11:].max() < 1e-15
assert rhu(cv['ten-3']['train'], 3) == 0.798

# Problem 4: centering before forming the interaction
bc, pc = col['bmi'] - col['bmi'].mean(), col['bp'] - col['bp'].mean()
Ac = np.column_stack([np.ones(n), bc, pc, bc * pc])
bcen = np.linalg.solve(Ac.T @ Ac, Ac.T @ y)
print(f'P4: centered: {bcen[0]:.2f} + {bcen[1]:.3f} BMIc + {bcen[2]:.3f} BPc + {bcen[3]:.4f} BMIc x BPc; '
      f'means BMI {col["bmi"].mean():.2f}, BP {col["bp"].mean():.2f}; uncentered BMI slope at mean BP '
      f'{bi_[1] + bi_[3] * col["bp"].mean():.3f}')
assert abs(bcen[3] - bi_[3]) < 1e-10 and abs(bcen[1] - (bi_[1] + bi_[3] * col['bp'].mean())) < 1e-9
assert abs(bcen[2] - (bi_[2] + bi_[3] * col['bmi'].mean())) < 1e-9
assert rhu(bcen[0], 2) == 149.56 and rhu(bcen[1], 3) == 8.495 and rhu(bcen[2], 3) == 1.329
