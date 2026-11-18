"""Numbers for the library article `regression-diagnostics` (Leverage, Influence and Residual
Diagnostics), statistics collection, Linear Models unit.

System Python (NumPy, SciPy, pandas through lmdata.py and ../applied-statistics). About 1 minute.
Run from the repository root:

    python tools/experiments/statistics/regression-diagnostics.py

Sections:
1. The 12 adults of lmdata.small_sample(), in exact rational arithmetic: hat matrix, leverages,
   residuals, internally and externally studentized residuals, Cook's distances, and every
   identity the article proves (Sherman-Morrison, the deleted coefficients, the deleted residual
   sum of squares, the mean-shift outlier model, the Mahalanobis form of leverage), each checked
   against an explicit refit without the case.
2. The 5,176 adults of lmdata.nhanes_lm(): leverages, studentized residuals, Cook's distances,
   the Bonferroni outlier test, refits without flagged cases.
3. Two seeded simulations on the population's own design matrix, 30 seeds (16,000,000 + s), 200
   datasets per seed: (a) normal errors, how often the Bonferroni test flags at least one case;
   (b) errors resampled from the population's own residuals, how many cases it flags.
4. A masking example in exact arithmetic.
5. Worked problems.
Writes data/regression-diagnostics.json for tools/figures/regression-diagnostics.py.
"""
import json
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lmdata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('regression-diagnostics', allow_missing=('--draft' in sys.argv))
COLS = ['age', 'female', 'bmi']


# ---------- exact linear algebra over the rationals ----------
def mat_mul(A, B):
    return [[sum((A[i][k] * B[k][j] for k in range(len(B))), F(0)) for j in range(len(B[0]))]
            for i in range(len(A))]


def transpose(A):
    return [list(r) for r in zip(*A)]


def inverse(A):
    n = len(A)
    M = [list(A[i]) + [F(int(i == j)) for j in range(n)] for i in range(n)]
    for c in range(n):
        piv = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[piv] = M[piv], M[c]
        pv = M[c][c]
        M[c] = [v / pv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def ols_exact(X, y):
    Xt = transpose(X)
    Minv = inverse(mat_mul(Xt, X))
    b = [row[0] for row in mat_mul(Minv, mat_mul(Xt, [[v] for v in y]))]
    fit = [sum((xi * bi for xi, bi in zip(row, b)), F(0)) for row in X]
    e = [yi - fi for yi, fi in zip(y, fit)]
    return Minv, b, fit, e


def quad(x, M, z):
    return sum((x[i] * M[i][j] * z[j] for i in range(len(x)) for j in range(len(z))), F(0))


def frac_sbp(v):
    f = F(v).limit_denominator(6)
    assert abs(float(f) - v) < 1e-9
    return f


def frac_bmi(v):
    f = F(str(round(v, 1)))
    assert abs(float(f) - v) < 1e-9
    return f


# ======================= 1. the twelve adults =======================
pop = lmdata.nhanes_lm()
small = lmdata.small_sample(pop)
n12 = len(small)
X12 = [[F(1), F(int(r.age)), F(int(r.female)), frac_bmi(r.bmi)] for r in small.itertuples()]
y12 = [frac_sbp(r.sbp) for r in small.itertuples()]
p = 4
Minv, b, fit, e = ols_exact(X12, y12)
h = [quad(x, Minv, x) for x in X12]
RSS = sum((v * v for v in e), F(0))
s2 = RSS / (n12 - p)
assert sum(h) == p
print('1. Twelve adults')
print('  data:', [(int(r.age), int(r.female), float(frac_bmi(r.bmi)), float(frac_sbp(r.sbp))) for r in small.itertuples()])

# canonical identities, exact
H = [[quad(xi, Minv, xj) for xj in X12] for xi in X12]
for i in range(n12):
    assert sum((H[i][j] ** 2 for j in range(n12)), F(0)) == h[i]          # h_ii = sum_j h_ij^2
    assert h[i] >= F(1, n12)                                                # with an intercept
    assert e[i] ** 2 <= (1 - h[i]) * RSS                                    # r_i^2 <= n - p
# Mahalanobis form: h_ii = 1/n + (z_i - zbar)' (Zc'Zc)^{-1} (z_i - zbar)
Z = [row[1:] for row in X12]
zbar = [sum(col, F(0)) / n12 for col in zip(*Z)]
Zc = [[v - m for v, m in zip(row, zbar)] for row in Z]
Sinv = inverse(mat_mul(transpose(Zc), Zc))
for i in range(n12):
    assert h[i] == F(1, n12) + quad(Zc[i], Sinv, Zc[i])

r = [e[i] / math.sqrt(s2 * (1 - h[i])) for i in range(n12)]   # floats from here for roots
# deletion identities, each against an explicit refit
D = []
tt = []
for i in range(n12):
    Xi = X12[:i] + X12[i + 1:]
    yi = y12[:i] + y12[i + 1:]
    Mi, bi, fiti, ei = ols_exact(Xi, yi)
    # Sherman-Morrison: (X'X - x x')^{-1} = M + M x x' M / (1 - h)
    Mx = [sum((Minv[a][c] * X12[i][c] for c in range(p)), F(0)) for a in range(p)]
    SM = [[Minv[a][c] + Mx[a] * Mx[c] / (1 - h[i]) for c in range(p)] for a in range(p)]
    assert SM == Mi
    # b - b_(i) = M x_i e_i / (1 - h_ii)
    assert all(b[a] - bi[a] == Mx[a] * e[i] / (1 - h[i]) for a in range(p))
    # deleted residual
    pred_i = sum((X12[i][a] * bi[a] for a in range(p)), F(0))
    assert y12[i] - pred_i == e[i] / (1 - h[i])
    # deleted RSS
    RSSi = sum((v * v for v in ei), F(0))
    assert RSSi == RSS - e[i] ** 2 / (1 - h[i])
    s2i = RSSi / (n12 - p - 1)
    ti = float(e[i]) / math.sqrt(float(s2i) * float(1 - h[i]))
    ri = r[i]
    assert abs(ti - ri * math.sqrt((n12 - p - 1) / (n12 - p - ri ** 2))) < 1e-12
    # Cook's distance three ways
    db = [b[a] - bi[a] for a in range(p)]
    XtX = mat_mul(transpose(X12), X12)
    Dq = quad(db, XtX, db) / (p * s2)
    fit_del = [sum((row[a] * bi[a] for a in range(p)), F(0)) for row in X12]
    Df = sum(((u - v) ** 2 for u, v in zip(fit, fit_del)), F(0)) / (p * s2)
    Dr = e[i] ** 2 / (s2 * (1 - h[i])) / p * h[i] / (1 - h[i])
    assert Dq == Df == Dr
    D.append(Dq)
    tt.append(ti)
    # mean-shift outlier model: add the indicator of case i
    Xa = [row + [F(int(j == i))] for j, row in enumerate(X12)]
    Ma, ba, fita, ea = ols_exact(Xa, y12)
    assert ba[-1] == e[i] / (1 - h[i])
    assert sum((v * v for v in ea), F(0)) == RSSi
    assert ba[:p] == bi
    se_gamma = math.sqrt(float(RSSi / (n12 - p - 1)) * float(Ma[p][p]))
    assert Ma[p][p] == 1 / (1 - h[i])
    assert abs(float(ba[-1]) / se_gamma - ti) < 1e-12
    # DFFITS
    dffits = float(fit[i] - fit_del[i]) / math.sqrt(float(s2i) * float(h[i]))
    assert abs(dffits - ti * math.sqrt(float(h[i] / (1 - h[i])))) < 1e-12

k = max(range(n12), key=lambda i: D[i])       # the most influential adult
assert k == 1
row = small.iloc[k]
page.show('k age', int(row.age), 0, near='39-year-old')
page.show('k bmi', float(row.bmi), 1, near='39-year-old')
page.show('k sbp', float(row.sbp), 0, near='39-year-old')
page.show('n12 coef b0', b[0], 2, near='twelve adults')
page.show('n12 coef age', b[1], 3, near='twelve adults')
page.show('n12 coef female', abs(b[2]), 2, near='twelve adults')
page.show('n12 coef bmi', b[3], 3, near='twelve adults')
page.show('s12', math.sqrt(s2), 2, near='twelve adults')
page.show('h_k', h[k], 3, near='leverage')
page.show('e_k/s', abs(float(e[k])) / math.sqrt(float(s2)), 2, near='naive scale')
page.show('sqrt(1-h_k)', math.sqrt(float(1 - h[k])), 2, near='naive scale')
page.show('e_k', e[k], 2, near='residual')
page.show('r_k', r[k], 2, near='studentized')
page.show('r_k^2', float(e[k] ** 2 / (s2 * (1 - h[k]))), 4, section='Worked problems')
page.show('t_k', tt[k], 2, near='studentized')
page.show('D_k', D[k], 2, near='Cook')
Mk, bk, _, _ = ols_exact(X12[:k] + X12[k + 1:], y12[:k] + y12[k + 1:])
for nm, v, pl in zip(['b0', 'age', 'female', 'bmi'], bk, [2, 3, 2, 3]):
    page.show(f'without k {nm}', abs(v) if nm == 'female' else v, pl, near='without her')
srt = sorted(range(n12), key=lambda i: -h[i])
print('  leverages, sorted:', [(i, round(float(h[i]), 4)) for i in srt])
print('  D sorted:', sorted([(round(float(D[i]), 4), i) for i in range(n12)], reverse=True))
print('  t:', [round(x, 3) for x in tt])
page.show('second h', h[srt[1]], 3, near='67-year-old')
page.show('second D', D[srt[1]], 3, near='67-year-old')
second_D = sorted(D, reverse=True)[1]
page.show('second largest D', second_D, 2, near='next largest')
page.show('2p/n small', F(2 * p, n12), 3, near='2p/n')
page.show('mean h small', F(p, n12), 3, near='p/n')
bonf12 = stats.t.ppf(1 - 0.05 / (2 * n12), n12 - p - 1)
page.show('bonf12', bonf12, 2, near='Bonferroni')
pk = 2 * stats.t.sf(abs(tt[k]), n12 - p - 1)
page.show('p unadjusted', pk, 4, near='unadjusted')
page.show('p bonferroni', min(1, n12 * pk), 3, near='unadjusted')
F50_12 = stats.f.ppf(0.5, p, n12 - p)
page.show('F50 small', F50_12, 2, near='median')
Fcdf_k = stats.f.cdf(float(D[k]), p, n12 - p)
page.show('F cdf at D_k', Fcdf_k, 3, near='75th percentile')
page.show('deleted resid k', abs(float(e[k] / (1 - h[k]))), 1, near='estimated shift')
# change in each coefficient in standard-error units (deleted s)
s2k = (RSS - e[k] ** 2 / (1 - h[k])) / (n12 - p - 1)
dfbetas = [float(b[a] - bk[a]) / math.sqrt(float(s2k * Minv[a][a])) for a in range(p)]
print('  dfbetas k:', [round(v, 3) for v in dfbetas])
page.show('dfbetas bmi', dfbetas[3], 2, near='standard errors')
page.show('dfbetas female', dfbetas[2], 2, near='standard errors')
page.show('s_(k)', math.sqrt(float(s2k)), 2, near='deleted')

# ======================= 2. the population =======================
print('2. The 5,176 adults')
X = lmdata.design(pop, COLS)
y = pop.sbp.to_numpy(float)
n = len(y)
Q, R = np.linalg.qr(X)
bP = np.linalg.solve(R, Q.T @ y)
hP = np.einsum('ij,ij->i', Q, Q)
eP = y - X @ bP
RSSP = math.fsum(eP * eP)
s2P = RSSP / (n - p)
rP = eP / np.sqrt(s2P * (1 - hP))
tP = rP * np.sqrt((n - p - 1) / (n - p - rP ** 2))
DP = rP ** 2 / p * hP / (1 - hP)
assert abs(math.fsum(hP) - p) < 1e-9
page.text('n', '5,176')
page.show('pop mean h', p / n, 5, near='p/n')
page.show('pop 2p/n', 2 * p / n, 5, near='2p/n')
iH = int(np.argmax(hP))
page.show('pop max h', hP[iH], 4, near='largest leverage')
page.show('pop max h bmi', pop.bmi[iH], 1, near='largest leverage')
page.show('pop max h ratio', hP[iH] / (p / n), 1, near='times the average')
page.show('pop count >2p/n', int((hP > 2 * p / n).sum()), 0, near='2p/n')
page.show('pop count >3p/n', int((hP > 3 * p / n).sum()), 0, near='3p/n')
# Mahalanobis check in floats
Zp = X[:, 1:] - X[:, 1:].mean(0)
mah = 1 / n + np.einsum('ij,jk,ik->i', Zp, np.linalg.inv(Zp.T @ Zp), Zp)
assert np.allclose(mah, hP, atol=1e-13)
bonf = stats.t.ppf(1 - 0.05 / (2 * n), n - p - 1)
page.show('pop bonf', bonf, 2, near='Bonferroni')
flag = np.where(np.abs(tP) > bonf)[0]
page.show('pop flagged', len(flag), 0, near='Bonferroni')
print('  flagged sbp:', sorted(np.round(y[flag], 1)), 'signs', np.sign(eP[flag]))
page.show('pop flagged all positive', int((eP[flag] > 0).sum()), 0, near='above')
page.show('pop max t', np.max(tP), 2, near='largest')
page.show('pop |r|>3', int((np.abs(rP) > 3).sum()), 0, near='beyond 3')
exp3 = n * 2 * stats.norm.sf(3)
page.show('pop expected |r|>3', exp3, 0, near='beyond 3')
page.show('pop r>3 positive', int((rP > 3).sum()), 0, near='beyond 3')
skew = float(np.mean((eP - eP.mean()) ** 3) / np.mean((eP - eP.mean()) ** 2) ** 1.5)
page.show('pop resid skewness', skew, 2, near='skewness')
iD = int(np.argmax(DP))
page.show('pop max D', DP[iD], 4, near='largest Cook')
page.show('pop max D h', hP[iD], 4, near='largest Cook')
page.show('pop max D t', tP[iD], 2, near='largest Cook')
page.show('pop max D sbp', y[iD], 0, near='largest Cook')
page.show('pop max D bmi', pop.bmi[iD], 1, near='largest Cook')
page.show('pop max D age', int(pop.age[iD]), 0, near='largest Cook')
F50 = stats.f.ppf(0.5, p, n - p)
page.show('pop F50', F50, 2, near='median')
# leverage-only point: the largest leverage, what is its D?
page.show('pop D at max h', DP[iH], 4, near='largest leverage')
page.show('pop t at max h', tP[iH], 2, near='largest leverage')
# refit without the flagged cases
keep = np.ones(n, bool)
keep[flag] = False
bF = np.linalg.lstsq(X[keep], y[keep], rcond=None)[0]
seP = np.sqrt(s2P * np.diag(np.linalg.inv(X.T @ X)))
for j, nm in enumerate(['b0', 'age', 'female', 'bmi']):
    print(f'  {nm}: all {bP[j]:.4f} (se {seP[j]:.4f}); without flagged {bF[j]:.4f}; change/se {(bP[j]-bF[j])/seP[j]:.3f}')
page.show('pop b age', bP[1], 3, near='5,176')
page.show('pop b female', abs(bP[2]), 2, near='90.05')
page.show('pop b bmi', bP[3], 3, near='5,176')
page.show('pop b0', bP[0], 2, near='5,176')
page.show('noflag age', bF[1], 3, near='without the')
page.show('noflag female', bF[2], 2, near='without the')
page.show('noflag bmi', bF[3], 3, near='without the')
maxshift = max(abs(bP[j] - bF[j]) / seP[j] for j in range(1, p))
page.show('noflag max shift in se', maxshift, 2, near='standard error')
# the single case with largest D: how far does it move b?
bD = np.linalg.lstsq(np.delete(X, iD, 0), np.delete(y, iD), rcond=None)[0]
shiftD = max(abs(bP[j] - bD[j]) / seP[j] for j in range(p))
page.show('maxD shift in se', shiftD, 2, near='standard error')

# ======================= 3. simulations =======================
print('3. Simulations (30 seeds, 200 datasets each)')
REPS = 200
SEEDS = [16_000_000 + s for s in range(30)]


def ext_t(E):
    """Externally studentized residuals for each column of errors E (n x reps)."""
    Res = E - Q @ (Q.T @ E)
    rss = np.einsum('ij,ij->j', Res, Res)
    s2_ = rss / (n - p)
    rr = Res / np.sqrt(np.outer(1 - hP, s2_))
    return rr * np.sqrt((n - p - 1) / (n - p - rr ** 2))


normal_rate, resid_count, resid_any = [], [], []
bulk_count, bulk_any = [], []
std_resid = (eP - eP.mean()) / eP.std()
bulk = np.delete(eP, flag)                     # the residuals without the ten flagged adults
std_bulk = (bulk - bulk.mean()) / bulk.std()
bulk_skew = float(np.mean(std_bulk ** 3))
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    T = ext_t(rng.standard_normal((n, REPS)))
    normal_rate.append(F(int((np.abs(T).max(0) > bonf).sum()), REPS))
    E = std_resid[rng.integers(0, n, size=(n, REPS))]
    T = ext_t(E)
    counts = (np.abs(T) > bonf).sum(0)
    resid_count.append(F(int(counts.sum()), REPS))
    resid_any.append(F(int((counts > 0).sum()), REPS))
    E = std_bulk[rng.integers(0, len(std_bulk), size=(n, REPS))]
    counts = (np.abs(ext_t(E)) > bonf).sum(0)
    bulk_count.append(F(int(counts.sum()), REPS))
    bulk_any.append(F(int((counts > 0).sum()), REPS))


def med_iqr(vals):
    v = sorted(vals)
    m = (v[14] + v[15]) / 2
    # quartiles by linear interpolation at (n - 1) q, exact for fractions
    def q(frac):
        pos = F(29) * frac
        lo = int(pos)
        return v[lo] + (v[min(lo + 1, 29)] - v[lo]) * (pos - lo)
    return m, q(F(1, 4)), q(F(3, 4))


m, q1, q3 = med_iqr(normal_rate)
print('  normal errors, share of datasets with a flag:', float(m), float(q1), float(q3))
page.show('sim normal median', 100 * m, 1, near='normal errors')
page.show('sim normal q1', 100 * q1, 1, near='normal errors')
page.show('sim normal q3', 100 * q3, 1, near='normal errors')
exact_level = 1 - (1 - 0.05 / n) ** n
page.show('independent level', 100 * exact_level, 2, near='independent')
m2, a2, c2 = med_iqr(resid_count)
print('  resampled residuals, mean flagged count per seed (median, q1, q3):', float(m2), float(a2), float(c2))
page.show('sim resid median', m2, 1, near='resampled')
page.show('sim resid q1', a2, 1, near='resampled')
page.show('sim resid q3', c2, 1, near='interquartile range 9.8')
m3, a3, c3 = med_iqr(resid_any)
page.show('sim resid any', 100 * m3, 0, near='resampled')
m4, a4, c4 = med_iqr(bulk_count)
m5, a5, c5 = med_iqr(bulk_any)
print('  bulk residuals (ten excluded): mean flags per seed', float(m4), float(a4), float(c4), 'any', float(m5), float(a5), float(c5), 'skew', bulk_skew)
page.show('bulk skew', bulk_skew, 2, near='without the ten')
page.show('sim bulk median', m4, 1, near='without the ten')
page.show('sim bulk q1', a4, 1, near='without the ten')
page.show('sim bulk q3', c4, 1, near='without the ten')
page.show('sim bulk any', 100 * m5, 0, near='without the ten')
page.show('sim bulk any q1', 100 * a5, 0, near='without the ten')
page.show('sim bulk any q3', 100 * c5, 0, near='without the ten')

# ======================= 4. masking =======================
print('4. Masking')
xm = [F(v) for v in range(1, 11)] + [F(20), F(20)]
noise = [F(1, 2), F(-1, 2)] * 5
ym = [x + d for x, d in zip(xm[:10], noise)] + [F(4), F(4)]
Xm = [[F(1), x] for x in xm]
nm_ = len(xm)
Mm, bm, fm, em = ols_exact(Xm, ym)
hm = [quad(x, Mm, x) for x in Xm]
RSSm = sum((v * v for v in em), F(0))
s2m = RSSm / (nm_ - 2)
Dm = [em[i] ** 2 / (s2m * (1 - hm[i])) / 2 * hm[i] / (1 - hm[i]) for i in range(nm_)]
tm = []
for i in range(nm_):
    s2i = (RSSm - em[i] ** 2 / (1 - hm[i])) / (nm_ - 3)
    tm.append(float(em[i]) / math.sqrt(float(s2i * (1 - hm[i]))))
_, b10, _, _ = ols_exact(Xm[:10], ym[:10])
_, b11, _, _ = ols_exact(Xm[:11], ym[:11])
print('  fit all:', [float(v) for v in bm], 'h(20):', float(hm[-1]), 't(20):', tm[-1], 'D(20):', float(Dm[-1]))
print('  fit first 10:', [float(v) for v in b10], 'first 11:', [float(v) for v in b11])
page.show('mask slope all', bm[1], 3, near='twelve points')
page.show('mask intercept all', bm[0], 2, near='twelve points')
page.show('mask slope 10', b10[1], 3, near='ten points')
page.show('mask slope 11', b11[1], 3, near='either one')
page.show('mask h', hm[-1], 3, near='each of the two')
page.show('mask t', tm[-1], 2, near='each of the two')
page.show('mask D', Dm[-1], 2, near='each of the two')
max_abs_t_first10 = max(abs(v) for v in tm[:10])
page.show('mask max t others', max_abs_t_first10, 2, near='largest')
# delete both: generalization, change in fitted slope
s2_10 = sum(((ym[i] - b10[0] - b10[1] * xm[i]) ** 2 for i in range(10)), F(0)) / 8
pred20 = b10[0] + b10[1] * 20
page.show('mask pred at 20 from ten', pred20, 2, near='predict')
z20 = (F(4) - pred20) / F(math.sqrt(s2_10)) if False else (4 - float(pred20)) / math.sqrt(float(s2_10))
page.show('mask z at 20', abs(z20), 1, near='predict')

# ======================= 5. worked problems =======================
print('5. Worked problems')
# Problem 1: simple regression leverage, x = 1, 2, 3, 4, 10
xs = [F(v) for v in (1, 2, 3, 4, 10)]
xb = sum(xs) / 5
Sxx = sum(((v - xb) ** 2 for v in xs), F(0))
hs = [F(1, 5) + (v - xb) ** 2 / Sxx for v in xs]
assert sum(hs) == 2
for v, hv in zip(xs, hs):
    print('   x', v, 'h', hv, float(hv))
page.show('wp1 xbar', xb, 0, near='x = 10')
page.show('wp1 Sxx', Sxx, 0, near='x = 10')
page.show('wp1 h10', hs[-1], 3, near='x = 10')
page.show('wp1 h1', hs[0], 3, near='x = 10')
page.text('wp1 h10 frac', f'{hs[-1].numerator}/{hs[-1].denominator}')
page.text('wp1 h1 frac', f'{hs[0].numerator}/{hs[0].denominator}')
# Problem 2: y = 2, 3, 5, 4, 7 at these x
ys = [F(v) for v in (2, 3, 5, 4, 7)]
Xs = [[F(1), v] for v in xs]
Ms, bs, fs, es = ols_exact(Xs, ys)
RSSs = sum((v * v for v in es), F(0))
s2s = RSSs / 3
print('   wp2 b', bs, 'e', es, 'RSS', RSSs)
page.text('wp2 slope', f'{bs[1].numerator}/{bs[1].denominator}')
page.text('wp2 intercept', f'{bs[0].numerator}/{bs[0].denominator}')
page.text('wp2 RSS', f'{RSSs.numerator}/{RSSs.denominator}')
i5 = 4
page.text('wp2 e5', f'{es[i5].numerator}/{es[i5].denominator}')
d5 = es[i5] / (1 - hs[i5])
page.text('wp2 deleted resid', f'{d5.numerator}/{d5.denominator}')
_, b4, _, _ = ols_exact(Xs[:4], ys[:4])
page.text('wp2 b without slope', f'{b4[1].numerator}/{b4[1].denominator}')
page.text('wp2 b without intercept', f'{b4[0].numerator}/{b4[0].denominator}')
assert ys[i5] - (b4[0] + b4[1] * xs[i5]) == d5
RSS4 = RSSs - es[i5] ** 2 / (1 - hs[i5])
page.text('wp2 RSS without', f'{RSS4.numerator}/{RSS4.denominator}')
D5 = es[i5] ** 2 / (s2s * (1 - hs[i5])) / 2 * hs[i5] / (1 - hs[i5])
page.text('wp2 D5', f'{D5.numerator}/{D5.denominator}')
page.show('wp2 D5 dec', D5, 2, near='Cook')
t5 = float(es[i5]) / math.sqrt(float(RSS4 / 2 * (1 - hs[i5])))
r5 = float(es[i5]) / math.sqrt(float(s2s * (1 - hs[i5])))
page.show('wp2 r5', r5, 3, near='internally')
page.show('wp2 t5', t5, 3, near='externally')
# Problem 3: the bound r_i^2 <= n - p attained
page.show('wp3 bound', math.sqrt(n12 - p), 2, near='sqrt')

json.dump({
    'pop': {'h': hP.round(7).tolist(), 'r': rP.round(5).tolist(), 'D': DP.round(8).tolist(),
            'p': p, 'n': n},
    'small': {'h': [float(v) for v in h], 'r': [float(v) for v in r], 'D': [float(v) for v in D],
              'p': p, 'n': n12, 'k': k},
}, open(os.path.join(HERE, 'data', 'regression-diagnostics.json'), 'w'))
page.done()
