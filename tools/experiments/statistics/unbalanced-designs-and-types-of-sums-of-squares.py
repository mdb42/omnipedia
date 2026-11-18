"""Numbers for the library article unbalanced-designs-and-types-of-sums-of-squares (Linear Models unit).

System Python (NumPy, SciPy, pandas through statdata.py). About 1 minute.

Data: the rat genotype data of Scheffe (1959, p. 140, from Bailey, 1953) as distributed with the R
package MASS (data set `genotype`), from the Rdatasets archive, downloaded once into the system
temp folder and checked by SHA-256: 61 litters, litter genotype (A, B, I, J), foster mother's
genotype (A, B, I, J), average weight gain of the litter (g at 28 days).

Part 1: cell counts and means; the sequential (Type I) sums of squares in both orders, Type II, and
  Type III (as the general linear hypothesis of equal unweighted means, and as the sum-to-zero
  coding's drop-one sums of squares); the interaction; checks against Venables (1998/2000).
Part 2: each type as a projection: the spans of the hypothesis matrices; the hypotheses on cell means
  (weights of the weighted means) for Litter.
Part 3: proportional frequencies: orthogonality check; a constructed proportional design.
Part 4: a cell-means vector with equal unweighted Litter means: noncentralities of Types I, II, III.
Part 5: power of Types II and III for a Litter effect under an additive model (exact noncentral F
  and an experiment, 30 seeds 3000 + seed, 2,000 data sets each, normal errors).
Worked problems: SAS's unbalanced 2 x 2 (cell counts 2, 2, 2, 1); the course's balanced two-way
  sample (5 per cell, default_rng(1) as in applied-statistics/one-way-anova.py); an unbalanced
  NHANES sample of 40 (default_rng(7)).
"""
import hashlib
import itertools
import math
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import statdata as sd  # noqa: E402
from fractions import Fraction  # noqa: E402

from pagecheck import Page, fmt  # noqa: E402

page = Page('unbalanced-designs-and-types-of-sums-of-squares')

URL = 'https://vincentarelbundock.github.io/Rdatasets/csv/MASS/genotype.csv'
SHA = '6c8440d25ec00cc5a3e9a66150fbddab71d67666167f525120c2527f0abe1941'


def genotype():
    path = Path(tempfile.gettempdir()) / 'rdatasets-MASS-genotype.csv'
    if not path.exists():
        urllib.request.urlretrieve(URL, path)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != SHA:
        raise RuntimeError(f'genotype.csv: SHA-256 {got} does not match {SHA}')
    rows = [ln.split(',') for ln in path.read_text().strip().splitlines()[1:]]
    lit = [r[1].strip('"') for r in rows]
    mot = [r[2].strip('"') for r in rows]
    wt = np.array([float(r[3]) for r in rows])
    global WTF
    WTF = [Fraction(r[3].strip('"')) for r in rows]
    return lit, mot, wt


def exact_quantile(v, q):
    """numpy's default (linear) quantile in exact arithmetic on Fractions."""
    v = sorted(v)
    pos = Fraction(q) * (len(v) - 1)
    i = int(pos)
    frac = pos - i
    return v[i] if frac == 0 else v[i] + frac * (v[i + 1] - v[i])


def proj(Z):
    """Projection matrix onto the column space of Z (any rank)."""
    U, s, _ = np.linalg.svd(Z, full_matrices=False)
    U = U[:, s > 1e-9 * s.max()]
    return U @ U.T


def ind(labels, levels):
    return np.column_stack([[1.0 if x == lv else 0.0 for x in labels] for lv in levels])


def rss(Z, y):
    P = proj(Z)
    e = y - P @ y
    return float(e @ e)


lit, mot, y = genotype()
n = len(y)
LV = ['A', 'B', 'I', 'J']
a = b = 4
page.show('n', n, 0, near='litters')
one = np.ones((n, 1))
L = ind(lit, LV)
M = ind(mot, LV)
cells = list(itertools.product(range(4), range(4)))
LM = np.column_stack([L[:, i] * M[:, j] for i, j in cells])
N = np.array([[int((L[:, i] * M[:, j]).sum()) for j in range(4)] for i in range(4)])
print('cell counts (rows litter A B I J, columns mother A B I J):')
print(N)
for i in range(4):
    page.text(f'counts row {LV[i]}', f'| {LV[i]} | ' + ' | '.join(str(v) for v in N[i]) + f' | {N[i].sum()} |')
page.text('counts col totals', '| All | ' + ' | '.join(str(v) for v in N.sum(axis=0)) + f' | {n} |')
assert N.min() >= 1
CM = np.array([[y[(L[:, i] * M[:, j]) > 0].mean() for j in range(4)] for i in range(4)])
print('cell means:')
print(np.round(CM, 2))
CMF = [[sum((WTF[k] for k in range(n) if L[k, i] > 0 and M[k, j] > 0), Fraction(0)) / int(N[i, j])
        for j in range(4)] for i in range(4)]
for i in range(4):
    page.text(f'means row {LV[i]}', f'| {LV[i]} | ' + ' | '.join(fmt(v, 2) for v in CMF[i]))

# sums of squares by reduction (R notation)
R = {}
R['1'] = rss(one, y)
R['L'] = rss(np.hstack([one, L]), y)
R['M'] = rss(np.hstack([one, M]), y)
R['LM'] = rss(np.hstack([one, L, M]), y)
R['full'] = rss(LM, y)
dfE = n - 16
msE = R['full'] / dfE
ss = {
    'L first': R['1'] - R['L'], 'M after L': R['L'] - R['LM'],
    'M first': R['1'] - R['M'], 'L after M': R['M'] - R['LM'],
    'int': R['LM'] - R['full'],
}
for k, v in ss.items():
    print(f'{k}: {v:.4f}')
page.show('SS L first', ss['L first'], 2)
page.show('SS M after L', ss['M after L'], 2)
page.show('SS M first', ss['M first'], 2)
page.show('SS L after M', ss['L after M'], 2)
page.show('SS int', ss['int'], 2)
page.show('RSS full', R['full'], 2)
page.show('msE', msE, 2)
page.show('dfE', dfE, 0, near='degrees of freedom')
page.show('TSS', R['1'], 2)
# Venables (2000), Exegeses, section 5.2: printed values
assert abs(ss['L first'] - 60.2) < 0.05 and abs(ss['M after L'] - 775.1) < 0.05
assert abs(ss['int'] - 824.0725) < 1e-3 and abs(R['full'] - 2440.816) < 1e-3
assert abs(ss['M first'] - 771.6) < 0.05 and abs(ss['L after M'] - 63.6) < 0.05


def Fp(s, df):
    F = s / df / msE
    return F, stats.f.sf(F, df, dfE)


for k in ('L first', 'M after L', 'M first', 'L after M'):
    F, p = Fp(ss[k], 3)
    print(f'{k}: F {F:.4f} p {p:.5f}')
    page.show('F ' + k, F, 3)
    page.show('p ' + k, p, 4)
F, p = Fp(ss['int'], 9)
page.show('F int', F, 3)
page.show('p int', p, 3)
assert abs(F - 1.688108) < 1e-5 and abs(p - 0.1200530) < 1e-6

# Type III by the general linear hypothesis on cell means (equal unweighted row means)
XtXi = np.diag(1 / N.flatten())
mu_hat = CM.flatten()


def glh_ss(C):
    Mm = C @ XtXi @ C.T
    r = C @ mu_hat
    return float(r @ np.linalg.solve(Mm, r))


def row_contrasts(wts):
    """Rows (w_1 - w_k) for k = 2..4 where w_i is a 16-vector of weights on row i's cells."""
    return np.array([wts[0] - wts[k] for k in range(1, 4)])


uw_rows = [np.array([(1 / 4 if ci == i else 0.0) for ci, cj in cells]) for i in range(4)]
uw_cols = [np.array([(1 / 4 if cj == j else 0.0) for ci, cj in cells]) for j in range(4)]
ss3L = glh_ss(row_contrasts(uw_rows))
ss3M = glh_ss(row_contrasts(uw_cols))
page.show('SS III L', ss3L, 2)
page.show('SS III M', ss3M, 2)
assert abs(ss3L - 27.6559) < 1e-3 and abs(ss3M - 671.7376) < 1e-3
F3L, p3L = Fp(ss3L, 3)
F3M, p3M = Fp(ss3M, 3)
page.show('F III L', F3L, 3)
page.show('p III L', p3L, 3)
page.show('F III M', F3M, 3)
page.show('p III M', p3M, 4)
assert abs(F3L - 0.169959) < 1e-5 and abs(p3M - 0.0114165) < 1e-6
# Type III by the sum-to-zero coding, dropping the main-effect columns
S = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, -1, -1.0]])
Ls = L @ S
Ms = M @ S
LMs = np.column_stack([Ls[:, i] * Ms[:, j] for i in range(3) for j in range(3)])
full_s = np.hstack([one, Ls, Ms, LMs])
assert abs(rss(full_s, y) - R['full']) < 1e-6
dropL = rss(np.hstack([one, Ms, LMs]), y) - R['full']
assert abs(dropL - ss3L) < 1e-6
# and the treatment coding, dropping the main-effect columns, gives something else
Tt = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.0]])
Lt, Mt = L @ Tt, M @ Tt
LMt = np.column_stack([Lt[:, i] * Mt[:, j] for i in range(3) for j in range(3)])
dropL_t = rss(np.hstack([one, Mt, LMt]), y) - R['full']
print(f'drop Litter columns, treatment coding: {dropL_t:.4f}')
page.show('drop L treatment', dropL_t, 2)
# the hypothesis that drop under treatment coding tests: litter means equal in mother column A
first_col = [np.array([(1.0 if (ci == i and cj == 0) else 0.0) for ci, cj in cells]) for i in range(4)]
assert abs(glh_ss(row_contrasts(first_col)) - dropL_t) < 1e-6
# Type I and II as GLH on cell means
w1 = [np.array([(N[ci, cj] / N[i].sum() if ci == i else 0.0) for ci, cj in cells]) for i in range(4)]
assert abs(glh_ss(row_contrasts(w1)) - ss['L first']) < 1e-6
nj = N.sum(axis=0)


def typeII_row(i):
    """sum_j n_ij (mu_ij - sum_i' n_i'j mu_i'j / n_.j) as a 16-vector of coefficients."""
    c = np.zeros(16)
    for k, (ci, cj) in enumerate(cells):
        c[k] = N[i, cj] * ((1.0 if ci == i else 0.0) - N[ci, cj] / nj[cj])
    return c


C2 = np.array([typeII_row(i) for i in range(3)])     # the fourth row is minus the sum of the others
assert abs(glh_ss(C2) - ss['L after M']) < 1e-6
assert np.allclose(sum(typeII_row(i) for i in range(4)), 0)

print('\n=== Part 2: weights of the Litter hypotheses ===')
ni = N.sum(axis=1)
print('row totals', ni, 'column totals', nj)
# Type I weights for litter A: n_Aj / n_A.
page.text('row totals', ', '.join(str(v) for v in ni[:-1]) + ' and ' + str(ni[-1]))
page.text('col totals', ', '.join(str(v) for v in nj[:-1]) + ' and ' + str(nj[-1]))
wtd = (N * CM).sum(axis=1) / ni
unw = CM.mean(axis=1)
for i in range(4):
    wf = sum((int(N[i, j]) * CMF[i][j] for j in range(4)), Fraction(0)) / int(ni[i])
    uf = sum(CMF[i], Fraction(0)) / 4
    print(f'litter {LV[i]}: weighted mean {fmt(wf, 2)} unweighted {fmt(uf, 2)}')
    page.show(f'wtd {LV[i]}', wf, 2)
    page.show(f'unw {LV[i]}', uf, 2)
mwtd = (N * CM).sum(axis=0) / nj
unwM = CM.mean(axis=0)
for j in range(4):
    wf = sum((int(N[i, j]) * CMF[i][j] for i in range(4)), Fraction(0)) / int(nj[j])
    uf = sum((CMF[i][j] for i in range(4)), Fraction(0)) / 4
    print(f'mother {LV[j]}: weighted mean {fmt(wf, 2)} unweighted {fmt(uf, 2)}')
    page.show(f'mwtd {LV[j]}', wf, 2)
    page.show(f'munw {LV[j]}', uf, 2)
# Type II row for litter A: adjusted means: sum_j n_ij (ybar_ij - colmean_j) / n_i.
adj = np.array([(N[i] * (CM[i] - mwtd)).sum() / ni[i] for i in range(4)])
diffs = [abs(sum((int(N[i, j]) * CMF[i][j] for j in range(4)), Fraction(0)) / int(ni[i]) - sum(CMF[i], Fraction(0)) / 4)
         for i in range(4)]
page.show('largest weighted-unweighted gap', max(diffs), 2, near='differ by up to')
page.show('min count', int(N.min()), 0, near='between')
page.show('max count', int(N.max()), 0, near='litters each')

print('\n=== Part 3: proportional frequencies ===')
Lc = L - L.mean(axis=0)
Mc = M - M.mean(axis=0)
G = Lc.T @ M
assert np.allclose(G, N - np.outer(ni, nj) / n)
print('max |n_ij - n_i. n_.j / n| =', np.abs(G).max())
page.show('max dev', np.abs(G).max(), 2)
# the proportional design n_ij = (2, 1) x (1, 2, 3): check R(A) = R(A | B) for random y
Np = np.outer([2, 1], [1, 2, 3])
labA, labB = [], []
for i in range(2):
    for j in range(3):
        labA += [i] * Np[i, j]
        labB += [j] * Np[i, j]
A2, B2 = ind(labA, [0, 1]), ind(labB, [0, 1, 2])
o2 = np.ones((len(labA), 1))
PA = proj(np.hstack([o2, A2])) - proj(o2)
PAB = proj(np.hstack([o2, A2, B2])) - proj(np.hstack([o2, B2]))
assert np.allclose(PA, PAB)
page.show('prop n', len(labA), 0, near='observations')

print('\n=== Part 4: equal unweighted means, unequal weighted means ===')
# cell means mu_ij = 0 except an interaction pattern chosen so that the unweighted litter means are
# equal; noncentralities of the three tests of Litter with sigma^2 = 1 per unit
gam = np.zeros((4, 4))
gam[0, 0], gam[0, 1], gam[1, 0], gam[1, 1] = 1, -1, -1, 1      # a pure interaction in the A,B corner
mu = 10 * gam                                                  # 10 g
mvec = np.array([mu[[LV.index(x) for x in lit][k], [LV.index(x) for x in mot][k]] for k in range(n)])
sig2 = msE
P1 = proj(np.hstack([one, L])) - proj(one)
P2 = proj(np.hstack([one, L, M])) - proj(np.hstack([one, M]))
lam1 = float(mvec @ P1 @ mvec) / sig2
lam2 = float(mvec @ P2 @ mvec) / sig2
C3 = row_contrasts(uw_rows)
r3 = C3 @ mu.flatten()
lam3 = float(r3 @ np.linalg.solve(C3 @ XtXi @ C3.T, r3)) / sig2
print(f'noncentralities: I {lam1:.3f} II {lam2:.3f} III {lam3:.3f}')
assert abs(lam3) < 1e-12
Fc3 = stats.f.ppf(0.95, 3, dfE)
page.show('lam I', lam1, 2)
page.show('lam II', lam2, 2)
page.show('pow I', stats.ncf.sf(Fc3, 3, dfE, lam1), 3)
page.show('pow II', stats.ncf.sf(Fc3, 3, dfE, lam2), 3)
page.show('Fc 3,45', Fc3, 4)
page.show('wtd A pattern', (N[0] * mu[0]).sum() / ni[0], 2)
page.show('wtd B pattern', (N[1] * mu[1]).sum() / ni[1], 2)

print('\n=== Part 5: power of Types II and III under an additive model ===')
alpha = np.array([-3.0, 0.0, 0.0, 3.0])      # litter effects (g)
madd = np.array([alpha[LV.index(x)] for x in lit])
# under additivity the mother effects do not affect either noncentrality; check with the fitted ones
bet = np.array([0.0, 3.0, -1.0, -4.0])
madd2 = madd + np.array([bet[LV.index(x)] for x in mot])
lamII = float(madd2 @ P2 @ madd2) / sig2
cm_add = (alpha[:, None] + bet[None, :]).flatten()
r3a = C3 @ cm_add
lamIII = float(r3a @ np.linalg.solve(C3 @ XtXi @ C3.T, r3a)) / sig2
assert abs(float(madd @ P2 @ madd) / sig2 - lamII) < 1e-9
pureM = np.array([bet[LV.index(x)] for x in mot])         # mother effects only, no litter effect
lamI_pureM = float(pureM @ P1 @ pureM) / sig2
lamII_pureM = float(pureM @ P2 @ pureM) / sig2
assert abs(lamII_pureM) < 1e-12
page.show('lamI pureM', lamI_pureM, 3)
page.show('powI pureM', stats.ncf.sf(Fc3, 3, dfE, lamI_pureM), 3)
powII = stats.ncf.sf(Fc3, 3, dfE, lamII)
powIII = stats.ncf.sf(Fc3, 3, dfE, lamIII)
page.show('lamII', lamII, 2)
page.show('lamIII', lamIII, 2)
page.show('powII', powII, 3)
page.show('powIII', powIII, 3)
page.show('sigma', math.sqrt(sig2), 2)
Pfull = proj(LM)
P3 = None
# Type III SS as a projection: span of A = X (X'X)^{-1} C3'
Amat = LM @ XtXi @ C3.T
P3 = proj(Amat)
Fc = Fc3
rejII, rejIII = [], []
for seed in range(30):
    r = np.random.default_rng(3000 + seed)
    E = r.normal(0, math.sqrt(sig2), (2000, n))
    Y = madd2[None, :] + E
    res = Y - Y @ Pfull
    mse = (res ** 2).sum(axis=1) / dfE
    s2_ = ((Y @ P2) ** 2).sum(axis=1)
    s3_ = ((Y @ P3) ** 2).sum(axis=1)
    rejII.append(Fraction(int(np.sum(s2_ / 3 / mse > Fc)), 2000))
    rejIII.append(Fraction(int(np.sum(s3_ / 3 / mse > Fc)), 2000))
for lab, v in (('sim II', rejII), ('sim III', rejIII)):
    m, q1, q3 = (exact_quantile(v, Fraction(k_, 4)) for k_ in (2, 1, 3))
    print(f'{lab}: median {float(m):.5f} IQR ({float(q1):.5f}, {float(q3):.5f})')
    page.show(lab + ' median', m, 3)
    page.show(lab + ' q1', q1, 3)
    page.show(lab + ' q3', q3, 3)
# check that the projection form of Type III reproduces the GLH value on the real data
assert abs(float(y @ P3 @ y) - ss3L) < 1e-6

print('\n=== Worked problem 1: SAS unbalanced 2 x 2 ===')
Ns = np.array([[2, 2], [2, 1]])
nsj = Ns.sum(axis=0)
row1 = np.array([Ns[0, j] * ((1.0 if ci == 0 else 0.0) - Ns[ci, j] / nsj[j]) for ci in range(2) for j in range(2)])
row1n = row1 / row1[0] * 0.6     # scale so that the first coefficient is 0.6
print('Type II coefficients on (mu11, mu12, mu21, mu22):', row1, 'scaled', row1n)
assert np.allclose(row1 / row1[:2].sum(), [0.6, 0.4, -0.6, -0.4])
page.show('SAS w1', 0.6, 1, near='0.6')

print('\n=== Worked problem 2: the course balanced sample ===')
A = sd.nhanes_adults()
GROUPS = [('18-29', 18, 29), ('30-44', 30, 44), ('45-59', 45, 59), ('60+', 60, 200)]
g = np.random.default_rng(1)
Yc = []
for _, lo, hi in GROUPS:
    row = []
    for sx in (1, 2):
        pp = A[(A.age >= lo) & (A.age <= hi) & (A.sex == sx)].sbp.to_numpy()
        row.append(g.choice(pp, 5, replace=False))
    Yc.append(row)
Yc = np.array(Yc)
yb = Yc.flatten()
ag = np.repeat(np.arange(4), 10)
sx = np.tile(np.repeat(np.arange(2), 5), 4)
Ab, Sb = ind(list(ag), range(4)), ind(list(sx), range(2))
ob = np.ones((40, 1))
cellsb = np.column_stack([Ab[:, i] * Sb[:, j] for i in range(4) for j in range(2)])
RR = {k: rss(Z, yb) for k, Z in [('1', ob), ('A', np.hstack([ob, Ab])), ('S', np.hstack([ob, Sb])),
                                  ('AS', np.hstack([ob, Ab, Sb])), ('full', cellsb)]}
ssA1, ssA2 = RR['1'] - RR['A'], RR['S'] - RR['AS']
ssS1, ssS2 = RR['1'] - RR['S'], RR['A'] - RR['AS']
assert abs(ssA1 - ssA2) < 1e-6 and abs(ssS1 - ssS2) < 1e-6
# Type III for age and for sex on the balanced sample (general linear hypothesis of equal unweighted
# means in the cell-means model) equals Types I and II (Lemma 2)
cmb = np.array([yb[(ag == i) & (sx == j)].mean() for i in range(4) for j in range(2)])
XtXb = np.eye(8) / 5
CA = np.array([[(0.5 if i == 0 else 0) - (0.5 if i == k else 0) for i in range(4) for j in range(2)] for k in (1, 2, 3)])
CS = np.array([[(0.25 if j == 0 else -0.25) for i in range(4) for j in range(2)]])
for Cb, ref in ((CA, ssA1), (CS, ssS1)):
    rb = Cb @ cmb
    assert abs(float(rb @ np.linalg.solve(Cb @ XtXb @ Cb.T, rb)) - ref) < 1e-6
page.show('bal SS age', ssA1, 2)
page.show('bal SS sex', ssS1, 2)
page.show('bal SS int', RR['AS'] - RR['full'], 2)
page.show('bal SS E', RR['full'], 2)

print('\n=== Worked problem 3: an unbalanced NHANES sample ===')
pop = A[(A.age >= 18)]
g7 = np.random.default_rng(7)
idx = g7.choice(len(pop), 40, replace=False)
sub = pop.iloc[idx]
agl = [next(k for k, (_, lo, hi) in enumerate(GROUPS) if lo <= a_ <= hi) for a_ in sub.age]
sxl = list((sub.sex == 2).astype(int))
Nu = np.array([[sum(1 for p_, q_ in zip(agl, sxl) if p_ == i and q_ == j) for j in range(2)] for i in range(4)])
print('counts (age group x men, women):\n', Nu)
yu = sub.sbp.to_numpy()
Au, Su = ind(agl, range(4)), ind(sxl, range(2))
ou = np.ones((40, 1))
cellsu = np.column_stack([Au[:, i] * Su[:, j] for i in range(4) for j in range(2)])
cellsu = cellsu[:, cellsu.sum(axis=0) > 0]
RU = {k: rss(Z, yu) for k, Z in [('1', ou), ('A', np.hstack([ou, Au])), ('S', np.hstack([ou, Su])),
                                  ('AS', np.hstack([ou, Au, Su])), ('full', cellsu)]}
dfu = 40 - cellsu.shape[1]
msu = RU['full'] / dfu
for i in range(4):
    page.text(f'nh row {i}', f'| {GROUPS[i][0].replace("-", "–").replace("60+", "60 and over")} | {Nu[i, 0]} | {Nu[i, 1]} |')
vals = {'S first': RU['1'] - RU['S'], 'S after A': RU['A'] - RU['AS'],
        'A first': RU['1'] - RU['A'], 'A after S': RU['S'] - RU['AS'], 'int': RU['AS'] - RU['full']}
for k, v in vals.items():
    df_ = 1 if k.startswith('S') else (3 if k.startswith('A') else 3)
    Fv = v / df_ / msu
    print(f'{k}: SS {v:.2f} F {Fv:.3f} p {stats.f.sf(Fv, df_, dfu):.4f}')
    page.show('NH SS ' + k, v, 2)
    page.show('NH F ' + k, Fv, 3)
    pv_ = stats.f.sf(Fv, df_, dfu)
    if k.startswith('A'):
        assert pv_ < 0.001          # shown as 'p-values below 0.001'
    else:
        page.show('NH p ' + k, pv_, 3)
page.show('NH dfE', dfu, 0, near='degrees of freedom')
page.show('NH msE', msu, 2)
# Type III for sex: equal unweighted mean over age groups (cells all nonempty?)
assert Nu.min() >= 1
mu_u = np.array([[yu[(np.array(agl) == i) & (np.array(sxl) == j)].mean() for j in range(2)] for i in range(4)])
XtXu = np.diag(1 / Nu.flatten())
Cs = np.array([[(1 / 4 if j == 0 else -1 / 4) for i in range(4) for j in range(2)]])
rs = Cs @ mu_u.flatten()
ss3s = float(rs @ np.linalg.solve(Cs @ XtXu @ Cs.T, rs))
page.show('NH SS III sex', ss3s, 2)
page.show('NH F III sex', ss3s / msu, 3)
page.show('NH p III sex', stats.f.sf(ss3s / msu, 1, dfu), 3)

page.done()
