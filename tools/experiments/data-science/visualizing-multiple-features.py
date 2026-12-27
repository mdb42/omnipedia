"""Numbers for the Library article visualizing-multiple-features.

Data: NHANES 2017-2018 adults (exploredata.adults(), 5,533 examined adults) and the wine data
(scikit-learn load_wine; Aeberhard and Forina, UCI). Deterministic except the jitter and the
display sample, which use seed 645.

1. A scatterplot matrix of five measurements: the complete cases and the pairwise correlations.
2. Overplotting: systolic pressure against age; how many adults share an exact (age, pressure)
   position with someone else, and the largest count in one hexagon.
3. A correlation matrix of twelve measurements (Pearson, pairwise complete), its ordering by
   hierarchical clustering of 1 - |r|, and the pairs where Pearson and Spearman disagree most.
4. Correlation pitfalls: diastolic pressure against age (curved), HDL against height (pooled
   across sexes and within each), CRP against BMI on the raw and the log scale.
5. Small multiples: mean systolic pressure by age group, sex and race and Hispanic origin.
6. Parallel coordinates for the wine data: the 13 measurements standardized, means by cultivar.
Writes data/visualizing-multiple-features.json for tools/figures/visualizing-multiple-features.py.

Run: python tools/experiments/data-science/visualizing-multiple-features.py
"""
import os
import sys

import numpy as np
from scipy import stats
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}
A = ed.adults()
rng = np.random.default_rng(645)

# ------------------------------------------------------------------ 1. scatterplot matrix
print('== 1. Scatterplot matrix')
V = ['age', 'sbp', 'bmi', 'waist', 'hdl']
S = A[V].dropna()
print(f'  complete cases for {V}: {len(S)} of {len(A)}')
R = S.corr()
for i in range(len(V)):
    for j in range(i + 1, len(V)):
        print(f'  r({V[i]}, {V[j]}) = {R.iloc[i, j]:.3f}')
idx = rng.choice(len(S), 1500, replace=False)
out['splom'] = dict(vars=V, n=len(S), sample=S.iloc[np.sort(idx)].to_numpy(), r=R.to_numpy())

# ------------------------------------------------------------------ 2. overplotting
print('== 2. Overplotting: systolic pressure against age')
P = A[['age', 'sbp']].dropna()
pos = P.round(3).value_counts()
shared = int(pos[pos > 1].sum())
print(f'  adults {len(P)}; distinct (age, sbp) positions {len(pos)}; adults sharing a position with '
      f'someone else {shared} ({shared / len(P):.4f}); most at one position {pos.max()} '
      f'({pos.index[0]})')
print(f'  distinct ages {P.age.nunique()}; distinct pressures {P.sbp.round(3).nunique()}; '
      f'adults recorded as 80 {int((P.age == 80).sum())}')
# hexbin counts with gridsize matching the figure (40 across)
import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots()
hb = ax.hexbin(P.age, P.sbp, gridsize=(31, 20), extent=(17, 81, 70, 240), mincnt=1)
cnts = hb.get_array()
plt.close(fig)
print(f'  hexbin (31 x 20 grid): occupied cells {len(cnts)}, max count {int(cnts.max())}, '
      f'median count {np.median(cnts):.0f}')
for k in (1, 10, 20, 30):
    print(f'  opacity of {k} overlapping points at alpha 0.12: {1 - 0.88 ** k:.3f}')
out['overplot'] = dict(age=P.age.to_numpy(), sbp=P.sbp.to_numpy(), jitter=rng.uniform(-0.45, 0.45, len(P)),
                       shared=shared, n=len(P))

# ------------------------------------------------------------------ 3. correlation matrix
print('== 3. Correlation matrix')
W = ['age', 'sbp', 'dbp', 'height', 'weight', 'bmi', 'waist', 'hba1c', 'chol', 'hdl', 'crp', 'cadmium']
M = A[W]
pear = M.corr(method='pearson')
spear = M.corr(method='spearman')
cnt = M.notna().astype(int).T @ M.notna().astype(int)
print(f'  pairwise n ranges from {int(cnt.values[np.triu_indices(len(W), 1)].min())} to '
      f'{int(cnt.values[np.triu_indices(len(W), 1)].max())}; complete cases for all {len(M.dropna())}')
Dm = 1 - pear.abs().to_numpy()
np.fill_diagonal(Dm, 0)
order = leaves_list(linkage(squareform(Dm, checks=False), 'average'))
print('  clustered order:', [W[i] for i in order])
iu = np.triu_indices(len(W), 1)
pairs = sorted(((pear.values[i, j], W[i], W[j]) for i, j in zip(*iu)), key=lambda t: -abs(t[0]))
print('  strongest Pearson pairs:', [(a, b, round(r, 3)) for r, a, b in pairs[:8]])
diff = sorted(((spear.values[i, j] - pear.values[i, j], W[i], W[j], pear.values[i, j], spear.values[i, j])
               for i, j in zip(*iu)), key=lambda t: -abs(t[0]))
print('  largest Spearman - Pearson:', [(a, b, round(p, 3), round(s, 3)) for _, a, b, p, s in diff[:6]])
print(f'  pairs with |r| < 0.1: {sum(abs(r) < 0.1 for r, _, _ in pairs)} of {len(pairs)}')
out['corr'] = dict(vars=W, pearson=pear.to_numpy(), spearman=spear.to_numpy(), order=order)

# ------------------------------------------------------------------ 4. pitfalls
print('== 4. Correlation pitfalls')
Q = A[['age', 'dbp']].dropna()
r_ad = stats.pearsonr(Q.age, Q.dbp)[0]
grp = Q.groupby((Q.age // 10 * 10).clip(upper=70)).dbp.agg(['mean', 'size'])
print(f'  dbp vs age: Pearson {r_ad:.3f}, Spearman {stats.spearmanr(Q.age, Q.dbp)[0]:.3f}; mean dbp by decade:',
      {int(k): (round(v, 2), int(nn)) for k, (v, nn) in grp.iterrows()})
b2 = np.polyfit(Q.age, Q.dbp, 2)
fit2 = np.polyval(b2, Q.age)
r2q = 1 - ((Q.dbp - fit2) ** 2).sum() / ((Q.dbp - Q.dbp.mean()) ** 2).sum()
print(f'  quadratic fit dbp = {b2[0]:.5f} age^2 + {b2[1]:.4f} age + {b2[2]:.2f}; R^2 {r2q:.4f}, '
      f'vs linear r^2 {r_ad ** 2:.4f}; peak at age {-b2[1] / (2 * b2[0]):.1f}')
H = A[['height', 'hdl', 'sex']].dropna()
r_pool = stats.pearsonr(H.height, H.hdl)[0]
r_m = stats.pearsonr(H.height[H.sex == 1], H.hdl[H.sex == 1])[0]
r_w = stats.pearsonr(H.height[H.sex == 2], H.hdl[H.sex == 2])[0]
print(f'  hdl vs height: pooled r {r_pool:.3f} (n {len(H)}); men {r_m:.3f} (n {(H.sex == 1).sum()}); '
      f'women {r_w:.3f} (n {(H.sex == 2).sum()}); mean hdl men {H.hdl[H.sex == 1].mean():.2f}, '
      f'women {H.hdl[H.sex == 2].mean():.2f}')
C_ = A[['bmi', 'crp']].dropna()
print(f'  crp vs bmi: Pearson raw {stats.pearsonr(C_.bmi, C_.crp)[0]:.3f}, Pearson log10 crp '
      f'{stats.pearsonr(C_.bmi, np.log10(C_.crp))[0]:.3f}, Spearman {stats.spearmanr(C_.bmi, C_.crp)[0]:.3f} (n {len(C_)})')
top = C_.crp.nlargest(10)
keep = ~C_.index.isin(top.index)
print(f'  Pearson raw without the 10 largest CRP values: {stats.pearsonr(C_.bmi[keep], C_.crp[keep])[0]:.3f}')
out['pitfalls'] = dict(age=Q.age.to_numpy(), dbp=Q.dbp.to_numpy(), dbp_fit=b2, r_ad=r_ad,
                       h_height=H.height.to_numpy(), h_hdl=H.hdl.to_numpy(), h_sex=H.sex.to_numpy(),
                       r_pool=r_pool, r_m=r_m, r_w=r_w, bmi=C_.bmi.to_numpy(), crp=C_.crp.to_numpy(),
                       jit=rng.uniform(-0.45, 0.45, len(Q)))

# ------------------------------------------------------------------ 5. small multiples
print('== 5. Small multiples: mean systolic pressure by age group, sex and race')
T = A[['sbp', 'age', 'sex', 'race']].dropna().copy()
T['ag'] = (T.age // 10 * 10).clip(upper=70)
tab = T.groupby(['race', 'sex', 'ag']).sbp.agg(['mean', 'size']).reset_index()
races = [3, 4, 1, 6, 2, 7]
for rc in races:
    sub = tab[tab.race == rc]
    print(f'  {ed.RACE[rc]:22s} n={int(sub["size"].sum())}: ' + '; '.join(
        f'{"M" if s == 1 else "F"}' + ' '.join(f'{int(r.ag)}:{r["mean"]:.1f}({int(r["size"])})'
                                                for _, r in sub[sub.sex == s].iterrows()) for s in (1, 2)))
over = T.groupby(['sex', 'ag']).sbp.mean().unstack(0)
print('  all races, men minus women by age group:', {int(k): round(v, 2) for k, v in (over[1] - over[2]).items()})
out['multiples'] = dict(table=tab.to_numpy(), races=races, names={str(k): v for k, v in ed.RACE.items()})

# ------------------------------------------------------------------ 6. parallel coordinates
print('== 6. Parallel coordinates: wine')
from sklearn.datasets import load_wine  # noqa: E402
w = load_wine()
Xw = (w.data - w.data.mean(0)) / w.data.std(0, ddof=1)
means = np.array([Xw[w.target == k].mean(0) for k in range(3)])
print('  n by cultivar', np.bincount(w.target).tolist())
for j, name in enumerate(w.feature_names):
    print(f'  {name:30s} ' + ' '.join(f'{means[k, j]:+.2f}' for k in range(3)))
sep = np.abs(means[:, None, :] - means[None, :, :]).max((0, 1))
print('  largest gap between cultivar means (sd units), top 4:',
      [(w.feature_names[j], round(sep[j], 2)) for j in np.argsort(-sep)[:4]])
out['wine'] = dict(X=Xw, y=w.target, names=list(w.feature_names), means=means)

save('visualizing-multiple-features', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
import math  # noqa: E402
import pandas as pd  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted.
assert len(P) == 5247 and len(pos) == 3352 and shared == 3105 and rh(shared / len(P), 3) == 0.592
assert len(cnts) == 628 and int(cnts.max()) == 37
assert rh(r_pool, 3) == -0.194 and rh(r_m, 3) == 0.006 and rh(r_w, 3) == 0.035

# Worked problem 1: transparency. Opacity after k overlapping marks of opacity alpha: 1 - (1 - alpha)^k.
alpha = 0.12
op = 0.0
for k in range(1, 9):
    op = op + alpha * (1 - op)          # "over" compositing of one more mark
    assert abs(op - (1 - (1 - alpha) ** k)) < 1e-12
k95 = math.ceil(math.log(0.05) / math.log(1 - alpha))
a90 = 1 - 0.1 ** (1 / 37)
print(f'  WP1: 8 overlapping marks at alpha 0.12 reach {1 - 0.88 ** 8:.3f}; 95% needs k = {k95}; '
      f'alpha for 90% at 37 marks = {a90:.4f}')
assert rh(1 - 0.88 ** 8, 3) == 0.640 and k95 == 24 and rh(a90, 4) == 0.0603
# at that alpha a single mark is nearly invisible and 6 marks (the median hexagon) reach:
print(f'    at alpha {a90:.4f}: 1 mark {a90:.3f}, 6 marks {1 - (1 - a90) ** 6:.3f}')
assert rh(1 - (1 - a90) ** 6, 3) == 0.312

# Worked problem 2: pairwise-complete correlations need not form a correlation matrix.
toy = pd.DataFrame({
    'x': [1, 2, 3, np.nan, np.nan, np.nan, 1, 2, 3],
    'y': [1, 2, 3, 1, 2, 3, np.nan, np.nan, np.nan],
    'z': [np.nan, np.nan, np.nan, 1, 2, 3, 3, 2, 1],
}, dtype=float)
Rt = toy.corr()
ev = np.linalg.eigvalsh(Rt.to_numpy())
print('  WP2: pairwise correlations of the toy table:', Rt.round(3).to_numpy().tolist(),
      'eigenvalues', np.round(ev, 6).tolist(), 'det', round(float(np.linalg.det(Rt.to_numpy())), 6))
assert np.allclose(Rt.to_numpy(), [[1, 1, -1], [1, 1, 1], [-1, 1, 1]])
assert np.allclose(ev, [-1, 2, 2]) and abs(np.linalg.det(Rt.to_numpy()) + 4) < 1e-9
# the vector a = (1, -1, 1) gives a'Ra = -3: a "variance" below zero
av = np.array([1, -1, 1.0])
assert abs(av @ Rt.to_numpy() @ av + 3) < 1e-12
# the NHANES twelve-variable pairwise matrix: smallest eigenvalue, and the complete-case matrix
ev_p = np.linalg.eigvalsh(pear.to_numpy())
ev_c = np.linalg.eigvalsh(M.dropna().corr().to_numpy())
dmax = np.abs(pear.to_numpy() - M.dropna().corr().to_numpy()).max()
print(f'    NHANES pairwise matrix: smallest eigenvalue {ev_p.min():.4f}; complete-case matrix {ev_c.min():.4f}; '
      f'largest difference between the two matrices {dmax:.4f}')
assert ev_p.min() > 0 and ev_c.min() > 0
mins = (rh(ev_p.min(), 4), rh(ev_c.min(), 4), rh(dmax, 3))

# Worked problem 3: HDL and height, the pooled covariance split into within and between sexes
# (law of total covariance with divisor n: cov = sum_g w_g cov_g + sum_g w_g (mx_g - mx)(my_g - my)).
x_, y_, s_ = H.height.to_numpy(), H.hdl.to_numpy(), H.sex.to_numpy()
cov_t = np.mean((x_ - x_.mean()) * (y_ - y_.mean()))
within = between = 0.0
parts = {}
for g_ in (1, 2):
    xm, ym = x_[s_ == g_], y_[s_ == g_]
    w_ = len(xm) / len(x_)
    cg = np.mean((xm - xm.mean()) * (ym - ym.mean()))
    bg = (xm.mean() - x_.mean()) * (ym.mean() - y_.mean())
    within += w_ * cg
    between += w_ * bg
    parts[g_] = (w_, xm.mean(), ym.mean(), cg)
print(f'  WP3: total covariance {cov_t:.3f} cm mg/dL = within {within:.3f} + between {between:.3f}; '
      f'between share {between / cov_t:.3f}')
for g_, (w_, mx_, my_, cg) in parts.items():
    print(f'    sex {g_}: weight {w_:.4f}, mean height {mx_:.2f}, mean HDL {my_:.2f}, covariance {cg:.3f}')
assert abs(cov_t - (within + between)) < 1e-9
# two-group between term = w1 w2 (mx1 - mx2)(my1 - my2)
w1, w2 = parts[1][0], parts[2][0]
alt = w1 * w2 * (parts[1][1] - parts[2][1]) * (parts[1][2] - parts[2][2])
assert abs(alt - between) < 1e-9
print(f'    between term = w1 w2 (13.x cm)(-9.x mg/dL) = {alt:.3f}')
wp3 = (rh(cov_t, 2), rh(within, 2), rh(between, 2), rh(between / cov_t, 3), rh(parts[1][1] - parts[2][1], 2),
       rh(parts[1][2] - parts[2][2], 2), rh(w1, 4))
print('    rounded:', wp3)
assert mins == (0.0055, 0.0055, 0.016)
assert wp3 == (-30.34, 2.32, -32.66, 1.077, 13.71, -9.54, 0.4817)
# the near-zero eigenvalue belongs to a direction made of height, weight and BMI
w_e, V_e = np.linalg.eigh(pear.to_numpy())
v0 = V_e[:, 0]
share_hwb = float(v0[W.index('height')] ** 2 + v0[W.index('weight')] ** 2 + v0[W.index('bmi')] ** 2)
print(f'    eigenvector of the smallest eigenvalue: height {v0[W.index("height")]:+.3f}, weight '
      f'{v0[W.index("weight")]:+.3f}, BMI {v0[W.index("bmi")]:+.3f}; their share of its squared length {share_hwb:.4f}')
assert share_hwb > 0.999
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
hm, hw = H.hdl[H.sex == 1].mean(), H.hdl[H.sex == 2].mean()
print(f'  HDL means on the {len(H)} adults with height: men {hm:.4f}, women {hw:.4f}')
assert len(H) == 5099 and rh(hm, 1) == 48.2 and rh(hw, 1) == 57.7 and rh(hm - hw, 2) == -9.54
print('  correction asserts passed')

# ------------------------------------------------------------------ rewrite checks (Dec 2026)
# Each display on the page hides something; each block computes the hidden thing and asserts it.
print('== Rewrite checks (Dec 2026)')

# The correlation of diastolic pressure with age is near zero but is not the smallest in the matrix.
absr = sorted((abs(r), a, b) for r, a, b in pairs)
rank_ad = [(a, b) for _, a, b in absr].index(('age', 'dbp')) + 1
print(f'  |r(age, dbp)| ranks {rank_ad} of {len(absr)} from the smallest; smallest: '
      + ', '.join(f'{a}-{b} {r:.4f}' for r, a, b in absr[:3]))
assert rank_ad == 16 and absr[0][1:] == ('height', 'bmi')

# Scatterplot matrix: spread of systolic pressure by age group, skewness on the diagonal, the 80 bar.
sd_by = S.groupby((S.age // 10 * 10).clip(upper=70)).sbp.std()
print('  splom: sd of systolic by age group', {int(k): round(v, 1) for k, v in sd_by.items()})
sk = {v: float(stats.skew(S[v])) for v in V}
print('  splom: skewness', {k: round(v, 2) for k, v in sk.items()}, f'; recorded as 80: {int((S.age == 80).sum())}')
assert rh(sd_by.loc[10], 1) == 9.8 and rh(sd_by.loc[70], 1) == 20.9 and sd_by.is_monotonic_increasing
assert (rh(sk['bmi'], 2), rh(sk['waist'], 2), rh(sk['hdl'], 2), rh(sk['sbp'], 2)) == (1.05, 0.48, 1.24, 1.0)
assert int((S.age == 80).sum()) == 282
print(f'  splom figure labels: r(age, sbp) {R.loc["age", "sbp"]:.2f}, r(bmi, waist) {R.loc["bmi", "waist"]:.2f}, '
      f'r(age, bmi) {R.loc["age", "bmi"]:.2f}')
assert f'{R.loc["age", "sbp"]:.2f}' == '0.48' and rh(R.loc['age', 'sbp'], 3) == 0.485

# Binning hides individual points, and its counts depend on the cell size.
hexes = {}
for gs in ((16, 10), (31, 20), (62, 40)):
    fig, ax = plt.subplots()
    c_ = ax.hexbin(P.age, P.sbp, gridsize=gs, extent=(17, 81, 70, 240), mincnt=1).get_array()
    plt.close(fig)
    hexes[gs] = (len(c_), int(c_.max()), float(np.median(c_)))
print('  hexbin by grid (cells, max, median):', hexes)
assert hexes == {(16, 10): (210, 112, 12.0), (31, 20): (628, 37, 6.0), (62, 40): (1712, 21, 2.0)}
# center-to-boundary distance: largest over smallest, square against regular hexagon
sq, hx = math.sqrt(2), 2 / math.sqrt(3)
print(f'  boundary distance ratio: square {sq:.3f}, hexagon {hx:.3f}')
assert rh(sq, 3) == 1.414 and rh(hx, 3) == 1.155

# CRP: the ten largest values, the fill below the detection limit, skewness of the variables involved.
print(f'  CRP: median {C_.crp.median():.2f}; ten largest {top.min():.1f} to {top.max():.1f} mg/L, '
      f'their BMI {C_.bmi[top.index].min():.1f} to {C_.bmi[top.index].max():.1f}')
assert rh(C_.crp.median(), 2) == 1.94 and rh(top.min(), 1) == 82.9 and rh(top.max(), 1) == 182.8
assert rh(C_.bmi[top.index].min(), 1) == 17.5 and rh(C_.bmi[top.index].max(), 1) == 49.2
CB = A[['bmi', 'crp', 'crp_below']].dropna()
below = CB.crp_below.astype(bool)
r_log_fills = {}
for fill in (0.01, 0.15 / 2, 0.11, 0.15):   # 0.11: the file's fill, 0.15/sqrt(2) rounded
    r_log_fills[round(fill, 4)] = stats.pearsonr(CB.bmi, np.log(CB.crp.where(~below, fill)))[0]
r_log_nofill = stats.pearsonr(CB.bmi[~below], np.log(CB.crp[~below]))[0]
print(f'  CRP below detection limit (0.15 mg/L, filled as 0.15/sqrt 2): {int(below.sum())} of {len(CB)}; '
      f'log r by fill {({k: round(v, 4) for k, v in r_log_fills.items()})}; without them {r_log_nofill:.4f}')
assert int(below.sum()) == 12 and len(CB) == 5063
assert np.allclose(CB.crp[below], 0.11) and rh(0.15 / math.sqrt(2), 2) == 0.11
assert max(r_log_fills.values()) - min(r_log_fills.values()) < 0.004 and rh(r_log_nofill, 3) == 0.477
skw = {v: float(stats.skew(A[v].dropna())) for v in ('crp', 'hba1c', 'cadmium', 'waist', 'bmi', 'weight', 'age', 'sbp')}
print('  skewness:', {k: round(v, 2) for k, v in skw.items()})
assert skw['crp'] > 5 and skw['cadmium'] > 3 and skw['hba1c'] > 2

# Many looks: how many of the 66 pairwise coefficients pass a test at 0.05, alone and Bonferroni-corrected.
pv = []
for i, j in zip(*iu):
    sub = M[[W[i], W[j]]].dropna()
    pv.append(stats.pearsonr(sub.iloc[:, 0], sub.iloc[:, 1])[1])
pv = np.array(pv)
n_min = int(cnt.values[iu].min())
tcrit = stats.t.ppf(0.975, n_min - 2)
r_crit = tcrit / math.sqrt(n_min - 2 + tcrit ** 2)
print(f'  of 66 pairs, p < 0.05: {(pv < 0.05).sum()}; p < 0.05/66: {(pv < 0.05 / 66).sum()}; '
      f'smallest |r| significant at 0.05 with n = {n_min}: {r_crit:.4f}')
assert (pv < 0.05).sum() == 55 and (pv < 0.05 / 66).sum() == 46 and n_min == 4875 and rh(r_crit, 3) == 0.028

# Small multiples: men minus women per panel and age group; the smallest cell and its standard error.
gap = {}
for rc in races:
    sub = tab[tab.race == rc].pivot(index='ag', columns='sex', values='mean')
    gap[rc] = (sub[1] - sub[2])
men_higher = {int(a): sum(gap[rc].loc[a] > 0 for rc in races) for a in (10, 20, 30, 40, 50, 60, 70)}
print('  panels (of 6) where men have the higher mean, by age group:', men_higher)
assert men_higher == {10: 6, 20: 6, 30: 6, 40: 5, 50: 3, 60: 2, 70: 0}
mx70 = gap[1].loc[70]
print(f'  Mexican American, 70 and over, men minus women: {mx70:.4f}')
assert rh(mx70, 1) == -0.2
cell = T.groupby(['race', 'sex', 'ag']).sbp.agg(['mean', 'size', 'std'])
small = cell.sort_values('size').iloc[0]
se_small = small['std'] / math.sqrt(small['size'])
print(f'  smallest cell: n {int(small["size"])}, sd {small["std"]:.1f}, standard error {se_small:.1f} mm Hg')
assert int(small['size']) == 8 and rh(small['std'], 1) == 11.0 and rh(se_small, 1) == 3.9

# Parallel coordinates: midway between two standardized axes the lines' spread is sqrt((1 + r)/2),
# so r = -1 sends every line through one point and r = 1 leaves them parallel.
ordw = np.argsort(-(means[0] - means[2]))
adj = []
for a_, b_ in zip(ordw[:-1], ordw[1:]):
    r_ab = np.corrcoef(Xw[:, a_], Xw[:, b_])[0, 1]
    mid = (Xw[:, a_] + Xw[:, b_]) / 2
    assert abs(mid.std(ddof=1) - math.sqrt((1 + r_ab) / 2)) < 1e-12
    adj.append((w.feature_names[a_], w.feature_names[b_], r_ab, mid.std(ddof=1)))
print('  adjacent axes in the figure (r, midway spread):', [(a, b, round(r, 3), round(s, 3)) for a, b, r, s in adj])
lo = min(adj, key=lambda t: t[2])
print(f'  adjacent pairs {len(adj)} of {13 * 12 // 2}; most negative adjacent r {lo[0]}-{lo[1]} {lo[2]:.3f}')
assert len(adj) == 12 and min(t[2] for t in adj) > 0 and rh(lo[2], 3) == 0.137
rw = np.corrcoef(Xw, rowvar=False)
iw = np.triu_indices(13, 1)
kneg = int(np.argmin(rw[iw]))
na, nb, rneg = w.feature_names[iw[0][kneg]], w.feature_names[iw[1][kneg]], rw[iw][kneg]
print(f'  most negative pair of all 78: {na}-{nb} r {rneg:.3f}, midway spread {math.sqrt((1 + rneg) / 2):.3f}; '
      f'negative pairs {(rw[iw] < 0).sum()} of 78')
assert rh(max(t[2] for t in adj), 3) == 0.787 and (na, nb) == ('malic_acid', 'hue') and rh(rneg, 3) == -0.561
assert rh(math.sqrt((1 + rneg) / 2), 3) == 0.468 and int((rw[iw] < 0).sum()) == 30
assert rh(r_ad, 3) == 0.035 and rh(r2q, 3) == 0.137 and rh(-b2[1] / (2 * b2[0]), 1) == 50.0
print(f'  Pearson range in the twelve-variable matrix: {pear.values[iu].min():.3f} to {pear.values[iu].max():.3f}')
assert (rh(pear.values[iu].min(), 3), rh(pear.values[iu].max(), 3)) == (-0.330, 0.905)
d_cells = pear.loc['age', 'sbp'] - pear.loc['sbp', 'dbp']
print(f'  heatmap: r(age, sbp) - r(sbp, dbp) = {d_cells:.4f}, {d_cells / 2:.4f} of the color range; '
      f'cadmium filled below its detection limit: {int(A.cd_below.sum())} of {len(A)} adults')
assert rh(d_cells, 3) == 0.034 and d_cells / 2 < 0.02 and int(A.cd_below.sum()) == 357
assert rh(r_crit, 4) == 0.0281
print('  rewrite asserts passed')

# ------------------------------------------------------------------ page numbers printed above, asserted (Dec 2026)
print('== Page numbers asserted (Dec 2026)')
assert len(A) == 5533 and len(S) == 4722 and len(idx) == 1500
assert [rh(R.loc[a, b], 3) for a, b in (('bmi', 'waist'), ('age', 'sbp'), ('age', 'bmi'), ('waist', 'hdl'))] == \
    [0.904, 0.485, 0.022, -0.331]
assert P.age.nunique() == 63 and P.sbp.round(3).nunique() == 237 and int(pos.max()) == 8
assert pos.index[0] == (18, 111.333) and int((P.age == 80).sum()) == 350 and np.median(cnts) == 6
assert [rh(1 - 0.88 ** k, 3) for k in (1, 10, 20, 30)] == [0.12, 0.721, 0.922, 0.978]
assert (int(cnt.values[iu].min()), int(cnt.values[iu].max()), len(M.dropna())) == (4875, 5444, 4674)
assert [W[i] for i in order] == ['cadmium', 'chol', 'dbp', 'hba1c', 'age', 'sbp', 'crp', 'height', 'hdl',
                                 'weight', 'bmi', 'waist']
assert [rh(r, 3) for r, _, _ in pairs[:8]] == [0.905, 0.896, 0.894, 0.487, 0.453, 0.436, -0.330, -0.329]
assert sum(abs(r) < 0.1 for r, _, _ in pairs) == 33
assert len(Q) == 5232 and rh(stats.spearmanr(Q.age, Q.dbp)[0], 3) == 0.040 and rh(r_ad ** 2, 3) == 0.001
assert [rh(v, 1) for v in grp['mean']] == [63.8, 68.0, 73.4, 77.1, 77.7, 73.9, 67.4] and int(grp['size'].iloc[0]) == 250
assert ((H.sex == 1).sum(), (H.sex == 2).sum()) == (2456, 2643)
assert len(C_) == 5063 and rh(stats.pearsonr(C_.bmi, C_.crp)[0], 3) == 0.265
assert rh(stats.pearsonr(C_.bmi, np.log10(C_.crp))[0], 3) == 0.479 and rh(stats.spearmanr(C_.bmi, C_.crp)[0], 3) == 0.491
assert rh(stats.pearsonr(C_.bmi[keep], C_.crp[keep])[0], 3) == 0.307
assert [(a, b) for _, a, b, _, _ in diff[:6]] == [('waist', 'crp'), ('bmi', 'crp'), ('weight', 'crp'), ('age', 'hba1c'),
                                                  ('age', 'cadmium'), ('sbp', 'hba1c')]
assert [(rh(p, 3), rh(s, 3)) for _, a, b, p, s in diff[:4] if (a, b) in (('waist', 'crp'), ('age', 'hba1c'))] == \
    [(0.241, 0.481), (0.32, 0.491)]
assert (rh(skw['crp'], 2), rh(skw['hba1c'], 2), rh(skw['cadmium'], 2)) == (7.89, 3.19, 5.3)
assert [rh(v, 1) for v in (over[1] - over[2])] == [6.5, 8.4, 9.5, 2.7, -1.6, -1.2, -7.0]
assert int(cell.loc[(2, 1, 70), 'size']) == 23
assert np.bincount(w.target).tolist() == [59, 71, 48]
assert [(w.feature_names[j], rh(sep[j], 2)) for j in np.argsort(-sep)[:4]] == [
    ('flavanoids', 2.2), ('od280/od315_of_diluted_wines', 2.08), ('proline', 1.89), ('color_intensity', 1.86)]
print('  page-number asserts passed')

# ------------------------------------------------------------------ fix round (Dec 2026)
print('== Fix round (Dec 2026)')
# Worked problem 1: ln 0.05 / ln 0.88 before rounding up
assert rh(math.log(0.05) / math.log(0.88), 1) == 23.4
# Worked problem 2: the eigenvector of the smallest eigenvalue (sign as eigh returns it) and its share
comp = (rh(v0[W.index('height')], 3), rh(v0[W.index('weight')], 3), rh(v0[W.index('bmi')], 3))
assert comp in ((0.309, -0.705, 0.638), (-0.309, 0.705, -0.638)) and rh(share_hwb, 4) == 0.9999
# Worked problem 3: the within-sex covariances
assert (rh(parts[1][3], 2), rh(parts[2][3], 2)) == (0.61, 3.92)
# Transparency and draw order: over-compositing gives the mark with j marks drawn over it the weight
# alpha (1 - alpha)^j in the final color, so the last mark drawn weighs most (checked on 8 marks).
cols_ = np.eye(8)
col = np.zeros(8)
for c_k in cols_:
    col = alpha * c_k + (1 - alpha) * col
assert np.allclose(col, [alpha * (1 - alpha) ** (7 - k) for k in range(8)]) and col.argmax() == 7
print(f'  WP1 ratio {math.log(0.05) / math.log(0.88):.2f}; eigenvector {comp}, share {share_hwb:.5f}; within-sex '
      f'covariances {parts[1][3]:.3f}, {parts[2][3]:.3f}; draw-order weights of 8 marks at alpha 0.12 '
      f'{np.round(col, 4).tolist()}')
print('  fix-round asserts passed')
