"""Numbers for the library article `least-squares-geometry` (The Geometry of Least Squares).

System Python (pandas for the NHANES loader through lmdata.py, NumPy). About 30 seconds.
No simulation: everything is computed from the data, much of it in exact rational arithmetic.

Sections
1. The twelve adults: least squares for pressure on age, female and BMI; hat matrix (symmetry,
   idempotence, trace, leverages), the Pythagorean split, R^2 as a squared cosine.
2. The 5,176 adults: the same fit; nested fits; the extra sums of squares.
3. Frisch-Waugh-Lovell: the age coefficient from residualized vectors; partial correlation; the
   simple slope as the multiple slope plus omitted-variable terms.
4. Reparametrization and rank deficiency: centered age, male coding, both indicators.
5. Normal equations against QR for a polynomial in age, against the exact rational solution.
6. Worked problems.
"""
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lmdata  # noqa: E402
from pagecheck import Page  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('least-squares-geometry', allow_missing=DRAFT)

F = Fraction


def frac_matrix(A):
    return [[F(v) for v in row] for row in A]


def solve_exact(A, b):
    """Gaussian elimination in Fractions; A square nonsingular (lists), b list."""
    n = len(A)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for c in range(n):
        piv = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def exact_ls(Xf, yf):
    p = len(Xf[0])
    XtX = [[sum(r[i] * r[j] for r in Xf) for j in range(p)] for i in range(p)]
    Xty = [sum(r[i] * v for r, v in zip(Xf, yf)) for i in range(p)]
    return solve_exact(XtX, Xty)


def sbp_frac(v):
    return F(v).limit_denominator(6)   # means of up to three readings, readings even integers


# ---------------------------------------------------------------- 1. twelve adults
pop = lmdata.nhanes_lm()
sm = lmdata.small_sample(pop)
n = len(sm)
X = lmdata.design(sm, ['age', 'female', 'bmi'])
y = sm.sbp.to_numpy(float)
Xf = [[F(1), F(int(a)), F(int(f)), F(b).limit_denominator(10)] for a, f, b in zip(sm.age, sm.female, sm.bmi)]
yf = [sbp_frac(v) for v in y]
assert all(abs(float(v) - w) < 1e-9 for v, w in zip(yf, y))
bex = exact_ls(Xf, yf)
b = np.linalg.lstsq(X, y, rcond=None)[0]
assert np.allclose(b, [float(v) for v in bex])
print('1. twelve', [float(v) for v in bex])
for name, v in zip(['b0', 'age', 'female', 'bmi'], bex):
    page.show(f'twelve {name}', v, 3, near='twelve')
H = X @ np.linalg.inv(X.T @ X) @ X.T
assert np.allclose(H, H.T) and np.allclose(H @ H, H)
page.show('trace H', np.trace(H), 3, near='trace')
lev = np.diag(H)
page.show('max leverage', lev.max(), 3, near='leverage')
page.show('min leverage', lev.min(), 3, near='leverage')
imax = int(lev.argmax())
page.text('max leverage adult', str(imax + 1), near='leverage')
print('  leverages', np.round(lev, 3), 'adult', imax + 1, sm.iloc[imax].to_dict())
yhat = H @ y; e = y - yhat
ybar = y.mean()
TSS = float(np.sum((y - ybar) ** 2)); ESS = float(np.sum((yhat - ybar) ** 2)); RSS = float(np.sum(e ** 2))
assert abs(TSS - ESS - RSS) < 1e-8
page.show('TSS', TSS, 2, near='TSS')
page.show('ESS', ESS, 2, near='ESS')
page.show('RSS', RSS, 2, near='RSS')
R2 = ESS / TSS
page.show('R2 twelve', R2, 4, near='R^2')
cyy = np.corrcoef(y, yhat)[0, 1]
assert abs(cyy ** 2 - R2) < 1e-12
page.show('corr y yhat', cyy, 4, near='correlation')
assert abs(e.sum()) < 1e-9 and np.allclose(X.T @ e, 0)

# ---------------------------------------------------------------- 2. population
Xp = lmdata.design(pop, ['age', 'female', 'bmi'])
yp = pop.sbp.to_numpy(float)
Xpf = [[F(1), F(int(a)), F(int(f)), F(bb).limit_denominator(10)] for a, f, bb in zip(pop.age, pop.female, pop.bmi)]
ypf = [sbp_frac(v) for v in yp]
assert max(abs(float(v) - w) for v, w in zip(ypf, yp)) < 1e-9
assert max(abs(float(r[3]) - w) for r, w in zip(Xpf, pop.bmi)) < 1e-9
bp_ex = exact_ls(Xpf, ypf)
print('2. population', [float(v) for v in bp_ex])
for name, v, pl in zip(['b0', 'age', 'female', 'bmi'], bp_ex, [2, 3, 2, 3]):
    page.show(f'pop {name}', abs(v), pl, near='full fit for all 5,176')


def rss_of(cols, df=pop, yy=yp):
    A = lmdata.design(df, cols)
    bb = np.linalg.lstsq(A, yy, rcond=None)[0]
    r = yy - A @ bb
    return float(r @ r), bb


TSSp = float(np.sum((yp - yp.mean()) ** 2))
nested = [[], ['age'], ['age', 'female'], ['age', 'female', 'bmi']]
prev = None
for cols in nested:
    rs, bb = rss_of(cols)
    page.show(f'R2 {cols}', 1 - rs / TSSp, 4, near='R^2')
    if prev is not None:
        page.show(f'extra SS {cols[-1]}', prev - rs, 0, near='extra sum')
    prev = rs
page.show('TSS pop', TSSp, 0, near='TSS')
rs_full, _ = rss_of(['age', 'female', 'bmi'])
page.show('ESS full', TSSp - rs_full, 0, section='Worked problems')

# ---------------------------------------------------------------- 3. Frisch-Waugh-Lovell
print('3. FWL')
X1 = lmdata.design(pop, ['female', 'bmi'])
P1 = lambda v: X1 @ np.linalg.lstsq(X1, v, rcond=None)[0]  # noqa: E731
age = pop.age.to_numpy(float)
ra = age - P1(age); ry = yp - P1(yp)
fwl = float(ra @ ry / (ra @ ra))
assert abs(fwl - float(bp_ex[1])) < 1e-10
page.show('fwl slope', fwl, 4, near='residual')
page.show('partial corr', float(ra @ ry / np.sqrt((ra @ ra) * (ry @ ry))), 3, near='partial correlation')
# simple slope and omitted-variable identity
bs = float(np.cov(age, yp, bias=True)[0, 1] / np.var(age))
page.show('simple slope', bs, 4, near='simple')
d_f = float(np.cov(age, pop.female, bias=True)[0, 1] / np.var(age))
d_b = float(np.cov(age, pop.bmi, bias=True)[0, 1] / np.var(age))
assert abs(bs - (float(bp_ex[1]) + float(bp_ex[2]) * d_f + float(bp_ex[3]) * d_b)) < 1e-10
page.show('delta female', d_f, 5, near='delta')
page.show('delta bmi', d_b, 5, near='delta')
page.show('bmi term', float(bp_ex[3]) * d_b, 4, near='delta')
page.show('female term', float(bp_ex[2]) * d_f, 4, near='delta')
page.show('age multiple 4dp', bp_ex[1], 4, near='delta')

# ---------------------------------------------------------------- 4. reparametrization, rank deficiency
print('4. reparametrization')
sm2 = sm.copy(); sm2['age50'] = sm2.age - 50; sm2['male'] = 1 - sm2.female
Xc = lmdata.design(sm2, ['age50', 'male', 'bmi'])
bc = np.linalg.lstsq(Xc, y, rcond=None)[0]
Hc = Xc @ np.linalg.inv(Xc.T @ Xc) @ Xc.T
assert np.allclose(Hc, H)
page.show('recoded intercept', bc[0], 3, near='intercept')
page.show('recoded male', bc[2], 3, near='male')
Xd = lmdata.design(sm2, ['age', 'female', 'male', 'bmi'])
assert np.linalg.matrix_rank(Xd) == 4
bmn = np.linalg.pinv(Xd) @ y
assert np.allclose(Xd @ bmn, yhat)
for name, v in zip(['b0', 'age', 'female', 'male', 'bmi'], bmn):
    page.show(f'min norm {name}', v, 3, near='minimum')
page.show('min-norm female-male', bmn[2] - bmn[3], 3, near='difference')
assert abs(bmn @ np.array([1, 0, -1, -1, 0])) < 1e-9   # orthogonal to the null space
assert abs((bmn[2] - bmn[3]) - float(bex[2])) < 1e-9

# ---------------------------------------------------------------- 5. normal equations vs QR
print('5. conditioning')
deg = 4
Xpoly = np.column_stack([age ** k for k in range(deg + 1)])
Xpoly_f = [[F(int(a)) ** k for k in range(deg + 1)] for a in pop.age]
bpoly = exact_ls(Xpoly_f, ypf)
bp_true = np.array([float(v) for v in bpoly])
G = Xpoly.T @ Xpoly
b_ne = np.linalg.solve(G, Xpoly.T @ yp)
Q, R = np.linalg.qr(Xpoly)
b_qr = np.linalg.solve(R, Q.T @ yp)
rel = lambda bb: float(np.max(np.abs(bb - bp_true) / np.abs(bp_true)))  # noqa: E731
sv = np.linalg.svd(Xpoly, compute_uv=False)
kX = sv[0] / sv[-1]
page.show('cond X', kX, 0, near='condition number')
assert f'{kX ** 2:.1e}' == '7.3e+17'
page.text('cond XtX', r'7.3 \times 10^{17}', near='condition number')
assert f'{rel(b_ne):.1e}' == '3.6e-10' and f'{rel(b_qr):.1e}' == '2.7e-13'
page.text('rel err NE', r'3.6 \times 10^{-10}', near='normal equations')
page.text('rel err QR', r'2.7 \times 10^{-13}', near='QR')
print('  cond X', kX, 'cond XtX', kX ** 2, np.linalg.cond(G))
print('  rel err NE', rel(b_ne), 'QR', rel(b_qr))
# centered and scaled age
u = (age - age.mean()) / age.std()
Xu = np.column_stack([u ** k for k in range(deg + 1)])
su = np.linalg.svd(Xu, compute_uv=False)
page.show('cond centered', su[0] / su[-1], 1, near='centered')

# ---------------------------------------------------------------- 6. worked problems
print('6. worked problems')
# Problem 1: four adults (7-10 of the twelve), simple regression of pressure on age, exact hat matrix
idx = [6, 7, 8, 9]
xa = [F(int(sm.age[i])) for i in idx]; ya = [sbp_frac(sm.sbp[i]) for i in idx]
xb = sum(xa) / 4; Sxx = sum((v - xb) ** 2 for v in xa)
Hx = [[F(1, 4) + (xa[i] - xb) * (xa[j] - xb) / Sxx for j in range(4)] for i in range(4)]
print('  P1 ages', xa, 'ybar', sum(ya) / 4, 'xbar', xb, 'Sxx', Sxx)
print('  P1 H', [[str(v) for v in row] for row in Hx])
for i in range(4):
    page.show(f'P1 h{i+1}', Hx[i][i], 3, section='Worked problems')
page.show('P1 Sxx', Sxx, 2, section='Worked problems')
page.show('P1 xbar', xb, 2, section='Worked problems')
yh = [sum(Hx[i][j] * ya[j] for j in range(4)) for i in range(4)]
for i in range(4):
    page.show(f'P1 yhat{i+1}', yh[i], 2, section='Worked problems')
slope = F(32, 3) / Sxx
assert slope == F(128, 705)
page.show('P1 slope', slope, 4, section='Worked problems')
page.show('P1 intercept', sum(ya) / 4 - slope * xb, 3, section='Worked problems')
page.text('max leverage bmi', '45.1', near='leverage')
# ---- review round
# sex coefficients of the minimum-length solution to four places, and the shown difference
f5, m5 = round(float(bmn[2]), 5), round(float(bmn[3]), 5)
page.show('min norm female 5dp', bmn[2], 5, near='difference')
page.show('min norm male 5dp', bmn[3], 5, near='difference')
page.show('difference 5dp', bmn[2] - bmn[3], 5, near='difference')
assert abs(round(f5 - m5, 5) - round(float(bmn[2] - bmn[3]), 5)) < 1e-9   # the shown parts give the shown result
# condition number of the quartic's X with each column scaled to unit length
Xs = Xpoly / np.linalg.norm(Xpoly, axis=0)
ss = np.linalg.svd(Xs, compute_uv=False)
k_s = ss[0] / ss[-1]
page.show('cond scaled X', k_s, 0, near='unit length')
assert f'{k_s ** 2:.1e}' == '3.5e+06'
page.text('cond scaled XtX', r'3.5 \times 10^{6}', near='unit length')
u = np.finfo(float).eps / 2                   # unit roundoff of double precision
assert f'{u:.1e}' == '1.1e-16'
assert f'{k_s ** 2 * u:.0e}' == '4e-10', k_s ** 2 * u
page.text('k^2 u', r'4 \times 10^{-10}', near='unit length')
page.text('u', r'1.1 \times 10^{-16}', near='unit length')
print('  scaled cond', k_s, 'k^2 u', k_s ** 2 * u)
# classical Gram-Schmidt on the raw quartic columns: loss of orthogonality, against numpy's QR
Qc = np.zeros_like(Xpoly)
for j in range(Xpoly.shape[1]):
    v = Xpoly[:, j].copy()
    for i in range(j):
        v -= (Qc[:, i] @ Xpoly[:, j]) * Qc[:, i]
    Qc[:, j] = v / np.linalg.norm(v)
I5 = np.eye(Xpoly.shape[1])
loss_cgs = float(np.max(np.abs(Qc.T @ Qc - I5)))
loss_qr = float(np.max(np.abs(Q.T @ Q - I5)))
print('  CGS loss', loss_cgs, 'QR loss', loss_qr)
assert f'{loss_cgs:.1e}' == '3.1e-11' and f'{loss_qr:.1e}' == '6.8e-15'
page.text('CGS loss', r'3.1 \times 10^{-11}', near='orthonormal set')
page.text('QR loss', r'6.8 \times 10^{-15}', near='orthonormal set')
page.done()
