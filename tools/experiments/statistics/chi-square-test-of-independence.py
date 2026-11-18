"""Numbers for the library article 'The Chi-Square Test of Independence' (chi-square-test-of-independence).

System Python (pandas for the NHANES loaders, NumPy, SciPy). About one minute.

1. The running sample: 300 of the 5,242 NHANES 2017-2018 adults with a self-rated health answer
   (seed 52001), cross-classified by health (5 rows) and age group (3 columns): expected counts,
   X^2, G^2 = 2n I, residuals, adjusted residuals, Cramer's V; the whole population for
   comparison.
2. The decomposition used in the proof, checked exactly on the sample: the scaled deviations
   from the fitted expected counts equal (I - w w') Z for any column shares.
3. The conditional (permutation) test: 30 seeds 5,500,000 + s, 10,000 shuffles each.
4. The exact conditional mean and variance of one cell (hypergeometric), checked by scipy.
5. Size under independence: multinomial tables with probabilities equal to the product of the
   population margins, n = 300 and n = 40 (30 seeds 5,600,000 + s and 5,650,000 + s, 10,000).
6. Worked problems: smoking by diabetes (seed 52101, n = 400); a small table (seed 52201,
   n = 40) by the permutation test; the bound on X^2 and when it is attained.
"""
import sys
from fractions import Fraction
from math import sqrt
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.stats import contingency

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdadata as cd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('chi-square-test-of-independence', allow_missing='--draft' in sys.argv)
show = page.show

h, a = cd.health_age()
pop = cd.crosstab(h, a, 5, 3)
N = int(pop.sum())

# ---- 1. the running sample ---------------------------------------------------------------
print('1. running sample')
n = 300
idx = cd.sample_rows(N, n, 52001)
t = cd.crosstab(h[idx], a[idx], 5, 3)
assert t.tolist() == [[21, 15, 14], [39, 17, 16], [46, 28, 37], [14, 21, 24], [1, 1, 6]]
E = cd.expected_independence(t)
X2 = cd.pearson(t, E)
G2 = cd.g2(t, E)
df = (5 - 1) * (3 - 1)
for i in range(5):
    for j in range(3):
        show(f'E[{i},{j}]', E[i, j], 2, section='The expected counts')
show('X2', X2, 3)
show('p X2', stats.chi2.sf(X2, df), 4)
show('G2', G2, 3)
show('p G2', stats.chi2.sf(G2, df), 4)
show('crit 8', stats.chi2.ppf(0.95, df), 3)
res = cd.pearson_residuals(t)
adj = cd.adjusted_residuals(t)
for i in range(5):
    for j in range(3):
        if (i, j) in ((1, 0), (3, 0)):
            show(f'res[{i},{j}]', res[i, j], 2, section='Where the dependence lies: residuals')
        show(f'adj[{i},{j}]', adj[i, j], 2, section='Where the dependence lies: residuals')
# mutual information in nats and G2 = 2 n I
P = t / n
pr, pc = P.sum(1), P.sum(0)
with np.errstate(divide='ignore', invalid='ignore'):
    I = float(np.nansum(np.where(P > 0, P * np.log(P / np.outer(pr, pc)), 0)))
assert abs(2 * n * I - G2) < 1e-9
show('MI nats', I, 4)
V = sqrt(X2 / (n * (min(5, 3) - 1)))
assert abs(V - contingency.association(t, method='cramer')) < 1e-12
show('V sample', V, 3)
# population
Ep = cd.expected_independence(pop)
X2p = cd.pearson(pop, Ep)
show('X2 population', X2p, 2)
Vp = sqrt(X2p / (N * 2))
show('V population', Vp, 3)
for j in range(3):
    show(f'pop col share excellent {j}', pop[0, j] / pop[:, j].sum(), 3)
    show(f'pop col share poor {j}', pop[4, j] / pop[:, j].sum(), 3)
print('  column totals', t.sum(0).tolist(), 'row totals', t.sum(1).tolist())
assert t.sum(0).tolist() == [121, 82, 97] and t.sum(1).tolist() == [50, 72, 111, 59, 8]
show('limiting var good x young', (1 - 111 / 300) * (1 - 121 / 300), 2, near='limiting variance about')

# ---- 2. the decomposition in the proof ---------------------------------------------------
print('2. decomposition check (rows of the theorem = age groups, the transposed table)')
T = t.T.astype(float)                                   # 3 x 5: age groups x health
ni = T.sum(1)
pi_any = pop.sum(1) / N                                 # any positive column shares will do
Zs = (T - np.outer(ni, pi_any)) / np.sqrt(np.outer(ni, pi_any))
w = np.sqrt(ni / n)
Dfit = (T - np.outer(ni, T.sum(0) / n)) / np.sqrt(np.outer(ni, pi_any))
assert np.allclose(Dfit, (np.eye(3) - np.outer(w, w)) @ Zs)
# X2 equals sum Dfit^2 * pi/pihat
pihat = T.sum(0) / n
assert abs(np.sum(Dfit ** 2 * pi_any / pihat) - X2) < 1e-9

# ---- 3. permutation test -----------------------------------------------------------------
print('3. permutation test')
reps = 10_000
hs, as_ = h[idx], a[idx]
cnt = []
for s in range(30):
    rng = np.random.default_rng(5_500_000 + s)
    k = 0
    for _ in range(reps):
        tt = cd.crosstab(hs, rng.permutation(as_), 5, 3)
        if cd.pearson(tt, E) >= X2 - 1e-9:
            k += 1
    cnt.append(k)
m, q1, q3 = cd.median_iqr(cnt, reps)
show('perm p median', m, 4)
show('perm p q1', q1, 4)
show('perm p q3', q3, 4)

# ---- 4. exact conditional moments of one cell --------------------------------------------
print('4. one cell: poor and 60 and over')
r_, c_ = int(t[4].sum()), int(t[:, 2].sum())
var_exact = r_ * c_ * (n - r_) * (n - c_) / (n ** 2 * (n - 1))
hg = stats.hypergeom(n, c_, r_)
assert abs(hg.mean() - E[4, 2]) < 1e-12 and abs(hg.var() - var_exact) < 1e-12
show('poor total', r_, 0, near='poor')
show('60+ total', c_, 0, near='60 and over')
show('var exact', var_exact, 4)
show('var asymptotic', E[4, 2] * (1 - r_ / n) * (1 - c_ / n), 4)
show('E poor 60+', E[4, 2], 2)
show('sd exact', sqrt(var_exact), 3)
assert (n - r_, n - c_) == (292, 203)
show('exact standardized poor 60+', (t[4, 2] - E[4, 2]) / sqrt(var_exact), 2)
show('ratio n/(n-1)', Fraction(n, n - 1), 4)

# ---- 5. size under independence ----------------------------------------------------------
print('5. size under independence')
pi_ind = np.outer(pop.sum(1) / N, pop.sum(0) / N).ravel()
crit = stats.chi2.ppf(0.95, df)
for m_, base in ((300, 5_600_000), (40, 5_650_000)):
    rx, rg, undefined = [], [], []
    for s in range(30):
        rng = np.random.default_rng(base + s)
        tabs = rng.multinomial(m_, pi_ind, size=reps).reshape(reps, 5, 3).astype(float)
        R = tabs.sum(2)
        C = tabs.sum(1)
        Ex = R[:, :, None] * C[:, None, :] / m_
        ok = (R > 0).all(1) & (C > 0).all(1)
        with np.errstate(divide='ignore', invalid='ignore'):
            xs = np.where(Ex > 0, (tabs - Ex) ** 2 / Ex, 0).sum((1, 2))
            gs = 2 * np.where(tabs > 0, tabs * np.log(tabs / Ex), 0).sum((1, 2))
        dfs = ((R > 0).sum(1) - 1) * ((C > 0).sum(1) - 1)
        cr = stats.chi2.ppf(0.95, np.maximum(dfs, 1))
        rx.append(int(((xs > cr) & (dfs > 0)).sum()))
        rg.append(int(((gs > cr) & (dfs > 0)).sum()))
        undefined.append(int((~ok).sum()))
    for name, rr in (('X2', rx), ('G2', rg)):
        mm, a1, a3 = cd.median_iqr(rr, reps)
        show(f'size {name} n={m_} median', mm, 4)
        show(f'size {name} n={m_} q1', a1, 4)
        show(f'size {name} n={m_} q3', a3, 4)
    print(f'  tables with an empty row or column (n={m_}): median {np.median(undefined)} of {reps}')
    if m_ == 40:
        emp = cd.median_iqr(undefined, reps)[0]
        show('share with empty row n=40', emp, 3)
show('smallest expected n=40', 40 * pi_ind.min(), 2)
show('smallest pi_ind', pi_ind.min(), 4)

# ---- 6. worked problems ------------------------------------------------------------------
print('6. worked problems')
r = cd.risk()
i4 = cd.sample_rows(5107, 400, 52101)
ts = cd.crosstab(r['smoke'][i4], r['diabetes'][i4], 3, 2)
assert ts.tolist() == [[200, 20], [75, 25], [66, 14]]
Es = cd.expected_independence(ts)
for i in range(3):
    for j in range(2):
        show(f'Es[{i},{j}]', Es[i, j], 2)
Xs = cd.pearson(ts, Es)
show('X2 smoke', Xs, 3)
show('p smoke', stats.chi2.sf(Xs, 2), 4)
show('G2 smoke', cd.g2(ts, Es), 3)
adjs = cd.adjusted_residuals(ts)
ress = cd.pearson_residuals(ts)
for i in range(3):
    show(f'adj smoke {i}', adjs[i, 1], 2)
    show(f'res smoke {i}', ress[i, 1], 2)
for i in range(3):
    show(f'diabetes share {i}', ts[i, 1] / ts[i].sum(), 4)
show('pooled diabetes share', ts[:, 1].sum() / 400, 4)
# population shares
tp = cd.crosstab(r['smoke'], r['diabetes'], 3, 2)
for i in range(3):
    show(f'pop diabetes share {i}', tp[i, 1] / tp[i].sum(), 3)
# r x 2 formula check: X2 = sum n_i (phat_i - pbar)^2 / (pbar(1-pbar))
pb = ts[:, 1].sum() / 400
alt = float(np.sum(ts.sum(1) * (ts[:, 1] / ts.sum(1) - pb) ** 2) / (pb * (1 - pb)))
assert abs(alt - Xs) < 1e-9
show('V smoke', contingency.association(ts, method='cramer'), 3)

# small table, permutation
i40 = cd.sample_rows(N, 40, 52201)
t40 = cd.crosstab(h[i40], a[i40], 5, 3)
print('  small table', t40.tolist())
E40 = cd.expected_independence(t40)
keep = t40.sum(1) > 0
X40 = cd.pearson(t40[keep], E40[keep])
df40 = (keep.sum() - 1) * 2
show('df small', df40, 0, near='degrees of freedom')
show('X2 small', X40, 3)
show('p small asymptotic', stats.chi2.sf(X40, df40), 4)
show('fair row contribution small', cd.pearson(t40[3], E40[3]), 2)
assert cd.pearson(t40[3], E40[3]) > X40 / 2
show('E40 min', E40[keep].min(), 2)
show('E40 below 5 count', int((E40[keep] < 5).sum()), 0, near='below 5')
cnt = []
h40, a40 = h[i40], a[i40]
for s in range(30):
    rng = np.random.default_rng(5_700_000 + s)
    k = 0
    for _ in range(reps):
        tt = cd.crosstab(h40, rng.permutation(a40), 5, 3)[keep]
        if cd.pearson(tt, E40[keep]) >= X40 - 1e-9:
            k += 1
    cnt.append(k)
m, q1, q3 = cd.median_iqr(cnt, reps)
show('perm small median', m, 4)
show('perm small q1', q1, 4)
show('perm small q3', q3, 4)
# exact conditional p-value by listing every table with these margins (integer weights, exact sum)
from math import factorial  # noqa: E402
rows = t40[keep].sum(1).tolist()
cols = t40.sum(0).tolist()
const_num = 1
for v in rows + cols:
    const_num *= factorial(v)
n40 = sum(rows)
E40k = E40[keep]


def tables(i, colrem):
    if i == len(rows) - 1:
        yield [list(colrem)] if sum(colrem) == rows[i] else []
        return
    for a0 in range(min(rows[i], colrem[0]) + 1):
        for a1 in range(min(rows[i] - a0, colrem[1]) + 1):
            a2 = rows[i] - a0 - a1
            if a2 <= colrem[2]:
                for rest in tables(i + 1, [colrem[0] - a0, colrem[1] - a1, colrem[2] - a2]):
                    yield [[a0, a1, a2]] + rest


count = 0
tail = 0                      # sum of 1 / prod n_ij! over tables at least as extreme (exact integers below)
total = 0
den_all = factorial(n40)
for tb in tables(0, cols):
    if not tb:
        continue
    count += 1
    arr = np.array(tb)
    inv = 1
    for v in arr.ravel():
        inv *= factorial(int(v))
    w = Fraction(const_num, den_all * inv)
    total += w
    if cd.pearson(arr, E40k) >= X40 - 1e-9:
        tail += w
assert total == 1
show('tables with these margins', count, 0, near='The margins admit')
show('exact conditional p small', tail, 4)
print('  small totals rows', t40.sum(1).tolist(), 'cols', t40.sum(0).tolist())

# bound attained: a table with each row concentrated in one column
tb = np.array([[30, 0, 0], [0, 50, 0], [0, 0, 20], [0, 0, 0]])[:3]
Eb = cd.expected_independence(tb)
show('bound example X2', cd.pearson(tb, Eb), 1)
assert abs(cd.pearson(tb, Eb) - 100 * 2) < 1e-9

page.done()
