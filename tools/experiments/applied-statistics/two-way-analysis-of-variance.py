"""Numbers for the MTH 645 article two-way-analysis-of-variance.

Part 1: the eight NHANES 2017-2018 cell populations (four age groups by sex): size, mean, SD;
  the population cell means split into grand mean, age effects, sex effects and interaction
  effects (unweighted means, as in a balanced layout); the gap between men and women by age.
Part 2: the worked two-way layout: 5 adults per cell (seed 1, the same seed as one-way-anova.py, a different draw).
  Cell means and variances, marginal means, each sum of squares term by term, the interaction
  residuals, the ANOVA table, critical values; the one-way analysis of age that ignores sex.
Part 3: the five projection matrices of the 4 x 2 x 5 layout: symmetric, idempotent, mutually
  orthogonal, ranks (traces) 1, 3, 1, 3, 32, summing to the identity; the sums of squares of the
  sample are the squared lengths of the projections.
Part 4: expected mean squares and power. With the population cell means and the pooled within-cell
  SD: the noncentralities and exact power (noncentral F as a Poisson mixture of beta functions) for
  r = 5, 10, 20, 40, 80 per cell; checked by simulation from normal populations (30 seeds x 10,000)
  and compared with sampling from the NHANES cells themselves.
Part 5: Type I error of the three tests when every null hypothesis holds: normal populations with a
  common SD, normal populations with the eight NHANES cell SDs, and the NHANES cells themselves
  shifted to a common mean (30 seeds x 10,000, 5 per cell).
Worked problems: (1) a 2 x 2 layout with 3 per cell, by hand, and the interaction F as the square of
  a t statistic; (2) SS_AB = 0 exactly when the cell means are additive; (3) the one-way analysis of
  age group and the two-way analysis compared; (4) cells needed for 80% power on the interaction.

Run: python tools/experiments/applied-statistics/two-way-analysis-of-variance.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402

SEEDS = range(30)
REPS = 10_000
GROUPS = [('18-29', 18, 29), ('30-44', 30, 44), ('45-59', 45, 59), ('60+', 60, 200)]
SEXES = [('men', 1), ('women', 2)]


def r2(x, d=2):
    return [round(float(v), d) for v in np.ravel(x)]


def close(x, want, tol):
    assert abs(float(x) - want) <= tol, (float(x), want)


def two_way(Y):
    """Balanced two-way ANOVA of an array of shape (a, b, r). Returns a dict of everything."""
    a, b, r = Y.shape
    cm = Y.mean(axis=2)
    am, bm, gm = cm.mean(axis=1), cm.mean(axis=0), cm.mean()
    inter = cm - am[:, None] - bm[None, :] + gm
    ss = dict(A=b * r * ((am - gm) ** 2).sum(), B=a * r * ((bm - gm) ** 2).sum(),
              AB=r * (inter ** 2).sum(), E=((Y - cm[:, :, None]) ** 2).sum())
    df = dict(A=a - 1, B=b - 1, AB=(a - 1) * (b - 1), E=a * b * (r - 1))
    ms = {k: ss[k] / df[k] for k in ss}
    F = {k: ms[k] / ms['E'] for k in ('A', 'B', 'AB')}
    p = {k: 1 - sd.f_cdf(F[k], df[k], df['E']) for k in F}
    return dict(cm=cm, am=am, bm=bm, gm=gm, inter=inter, ss=ss, df=df, ms=ms, F=F, p=p,
                sst=((Y - gm) ** 2).sum(), cells=r * ((cm - gm) ** 2).sum())


def batch_two_way(X):
    """F statistics of the three tests for a batch, X of shape (reps, a, b, r)."""
    _, a, b, r = X.shape
    cm = X.mean(axis=3)
    am, bm = cm.mean(axis=2), cm.mean(axis=1)
    gm = cm.mean(axis=(1, 2))
    ssA = b * r * ((am - gm[:, None]) ** 2).sum(axis=1)
    ssB = a * r * ((bm - gm[:, None]) ** 2).sum(axis=1)
    ssAB = r * ((cm - am[:, :, None] - bm[:, None, :] + gm[:, None, None]) ** 2).sum(axis=(1, 2))
    msE = ((X - cm[..., None]) ** 2).sum(axis=(1, 2, 3)) / (a * b * (r - 1))
    return ssA / (a - 1) / msE, ssB / (b - 1) / msE, ssAB / ((a - 1) * (b - 1)) / msE, msE, \
        ssA / (a - 1), ssB / (b - 1), ssAB / ((a - 1) * (b - 1))


def ncf_cdf(x, d1, d2, lam):
    """CDF of the noncentral F with noncentrality lam: a Poisson(lam/2) mixture of beta CDFs."""
    if x <= 0:
        return 0.0
    y = d1 * x / (d1 * x + d2)
    total, k, w = 0.0, 0, math.exp(-lam / 2)
    while True:
        total += w * sd.betainc(d1 / 2 + k, d2 / 2, y)
        k += 1
        w *= (lam / 2) / k
        if k > lam / 2 + 10 and w < 1e-14:
            return total


def power(d1, d2, lam, alpha=0.05):
    return 1 - ncf_cdf(sd.f(1 - alpha, d1, d2), d1, d2, lam)


# ---------------------------------------------------------------------------------------------
print('=== Part 1: the eight cell populations ===')
A = sd.nhanes_adults()
pops = [[A[(A.age >= lo) & (A.age <= hi) & (A.sex == s)].sbp.to_numpy() for _, s in SEXES]
        for _, lo, hi in GROUPS]
N = np.array([[len(p) for p in row] for row in pops])
MU = np.array([[p.mean() for p in row] for row in pops])
SDP = np.array([[p.std() for p in row] for row in pops])
for (name, _, _), n_, m_, s_ in zip(GROUPS, N, MU, SDP):
    print(f'{name}: men N {n_[0]} mean {m_[0]:.2f} SD {s_[0]:.2f}; women N {n_[1]} mean {m_[1]:.2f} SD {s_[1]:.2f};'
          f' gap {m_[0] - m_[1]:.2f}')
mu0 = MU.mean()
alpha_ = MU.mean(axis=1) - mu0
beta_ = MU.mean(axis=0) - mu0
gamma_ = MU - mu0 - alpha_[:, None] - beta_[None, :]
SIGMA = math.sqrt((SDP ** 2).mean())
print(f'grand mean (unweighted) {mu0:.2f}; age effects {r2(alpha_)}; sex effects {r2(beta_)}')
print(f'interaction effects (rows age; men, women) {r2(gamma_)}')
print(f'pooled within-cell SD (root mean cell variance) {SIGMA:.2f}')
assert N.sum() == 5247
assert r2(MU) == [117.26, 109.31, 123.18, 115.02, 126.88, 128.17, 134.93, 138.85]
assert r2(SDP) == [11.45, 9.72, 14.17, 15.33, 18.28, 19.44, 19.90, 21.95]
assert r2(MU[:, 0] - MU[:, 1]) == [7.95, 8.16, -1.29, -3.92]
close(mu0, 124.20, 0.005)
assert r2(alpha_) == [-10.92, -5.10, 3.33, 12.69] and r2(beta_) == [1.36, -1.36]
assert r2(gamma_) == [2.61, -2.61, 2.72, -2.72, -2.01, 2.01, -3.32, 3.32]
close(SIGMA, 16.78, 0.005)
close((MU[:, 0] - MU[:, 1]).mean(), 2.73, 0.005); close(2 * beta_[0], 2.73, 0.005)
close((SDP.max() / SDP.min()) ** 2, 5.10, 0.005)

# ---------------------------------------------------------------------------------------------
print('\n=== Part 2: the worked layout, 5 per cell (seed 1) ===')
g = np.random.default_rng(1)
Y = np.array([[g.choice(pops[i][j], 5, replace=False) for j in range(2)] for i in range(4)])
R = two_way(Y)
V = Y.var(axis=2, ddof=1)
print('values:', np.round(Y, 1).tolist())
print('cell means', r2(R['cm']), '; cell variances', r2(V), '; cell SDs', r2(np.sqrt(V)))
print('age means', r2(R['am']), '; sex means', r2(R['bm']), f'; grand {R["gm"]:.3f}')
print('SS_A terms 10 (row - grand)^2:', r2(10 * (R['am'] - R['gm']) ** 2))
print('SS_B terms 20 (col - grand)^2:', r2(20 * (R['bm'] - R['gm']) ** 2))
print('interaction residuals:', r2(R['inter'], 3), '; squared x5:', r2(5 * R['inter'] ** 2))
print('SS_E terms 4 s^2 by cell:', r2(4 * V))
for k in ('A', 'B', 'AB'):
    print(f'{k}: SS {R["ss"][k]:.2f} df {R["df"][k]} MS {R["ms"][k]:.2f} F {R["F"][k]:.3f} p {R["p"][k]:.4f}'
          f' crit {sd.f(0.95, R["df"][k], 32):.3f}')
print(f'E: SS {R["ss"]["E"]:.2f} MS {R["ms"]["E"]:.2f}; total {R["sst"]:.2f}; between cells {R["cells"]:.2f}')
assert r2(R['cm']) == [110.93, 111.33, 122.27, 110.13, 126.13, 121.60, 138.80, 136.93]
assert r2(V) == [47.24, 97.11, 62.36, 150.09, 485.64, 130.36, 302.76, 109.91]
assert r2(R['am']) == [111.13, 116.20, 123.87, 137.87] and r2(R['bm']) == [124.53, 120.00]
close(R['gm'], 122.267, 0.0005)
assert r2(10 * (R['am'] - R['gm']) ** 2) == [1239.51, 368.04, 25.60, 2433.60]
assert r2(20 * (R['bm'] - R['gm']) ** 2) == [102.76, 102.76]
assert [abs(v) for v in r2(R['inter'], 3)] == [2.467, 2.467, 3.8, 3.8, 0.0, 0.0, 1.333, 1.333]
assert np.sign(r2(R['inter'], 3)).tolist()[:4] == [-1, 1, 1, -1] and np.sign(r2(R['inter'], 3)).tolist()[6:] == [-1, 1]
assert r2(5 * R['inter'] ** 2) == [30.42, 30.42, 72.20, 72.20, 0.0, 0.0, 8.89, 8.89]
assert r2(4 * V) == [188.98, 388.44, 249.42, 600.36, 1942.58, 521.42, 1211.02, 439.64]
close(R['ss']['A'], 4066.76, 0.005); close(R['ss']['B'], 205.51, 0.005)
close(R['ss']['AB'], 223.02, 0.005); close(R['ss']['E'], 5541.87, 0.005)
close(R['sst'], 10037.16, 0.005); close(R['cells'], 4495.29, 0.005); close(R['ms']['E'], 173.18, 0.005)
close(R['F']['A'], 7.827, 5e-4); close(R['p']['A'], 0.0005, 5e-5)
close(R['F']['B'], 1.187, 5e-4); close(R['p']['B'], 0.2841, 5e-5)
close(R['F']['AB'], 0.429, 5e-4); close(R['p']['AB'], 0.7334, 5e-5)
close(sd.f(0.95, 3, 32), 2.901, 5e-4); close(sd.f(0.95, 1, 32), 4.149, 5e-4)
assert r2(R['am'], 3) == [111.133, 116.2, 123.867, 137.867] and r2(R['am'] - R['gm'], 3) == [-11.133, -6.067, 1.6, 15.6]
assert r2(R['bm'] - R['gm'], 3) == [2.267, -2.267]
assert r2(R['cm'][:, 0] - R['cm'][:, 1]) == [-0.40, 12.13, 4.53, 1.87]
# the interaction residuals in a balanced layout sum to zero along every row and column
assert np.allclose(R['inter'].sum(axis=0), 0) and np.allclose(R['inter'].sum(axis=1), 0)

# the one-way analysis of age group on the same 40 values (sex ignored)
Z = Y.reshape(4, 10)
zm = Z.mean(axis=1)
ssb1 = 10 * ((zm - Z.mean()) ** 2).sum()
ssw1 = ((Z - zm[:, None]) ** 2).sum()
F1 = ssb1 / 3 / (ssw1 / 36)
p1 = 1 - sd.f_cdf(F1, 3, 36)
print(f'one-way on age: SSB {ssb1:.2f} SSW {ssw1:.2f} s_W^2 {ssw1 / 36:.2f} F {F1:.3f} p {p1:.4f}')
close(ssb1, 4066.76, 0.005); close(ssw1, 5970.40, 0.005); close(ssw1 / 36, 165.84, 0.005)
close(F1, 8.174, 5e-4); close(p1, 0.0003, 5e-5)
assert abs(ssw1 - (R['ss']['B'] + R['ss']['AB'] + R['ss']['E'])) < 1e-6

# ---------------------------------------------------------------------------------------------
print('\n=== Part 3: the projections of the 4 x 2 x 5 layout ===')
a, b, r = 4, 2, 5
n = a * b * r
idx = [(i, j, l) for i in range(a) for j in range(b) for l in range(r)]


def averaging(key):
    """The matrix that replaces each observation by the mean of the observations sharing key."""
    M = np.zeros((n, n))
    for u, s in enumerate(idx):
        same = [v for v, t in enumerate(idx) if key(t) == key(s)]
        M[u, same] = 1 / len(same)
    return M


P1 = averaging(lambda t: 0)
PR = averaging(lambda t: t[0])
PC = averaging(lambda t: t[1])
PCell = averaging(lambda t: (t[0], t[1]))
Ps = dict(mean=P1, A=PR - P1, B=PC - P1, AB=PCell - PR - PC + P1, E=np.eye(n) - PCell)
for k, P in Ps.items():
    assert np.allclose(P, P.T) and np.allclose(P @ P, P)
for k1 in Ps:
    for k2 in Ps:
        if k1 < k2:
            assert np.allclose(Ps[k1] @ Ps[k2], 0)
ranks = {k: round(float(np.trace(P))) for k, P in Ps.items()}
print('ranks (traces):', ranks)
assert ranks == dict(mean=1, A=3, B=1, AB=3, E=32)
assert np.allclose(sum(Ps.values()), np.eye(n))
y = Y.reshape(-1)
for k in ('A', 'B', 'AB', 'E'):
    assert abs(y @ Ps[k] @ y - R['ss'][k]) < 1e-6
# the projections of the mean vector give the noncentralities' numerators
m = np.repeat(MU.reshape(-1), r)
assert abs(m @ Ps['A'] @ m - b * r * (alpha_ ** 2).sum()) < 1e-6
assert abs(m @ Ps['B'] @ m - a * r * (beta_ ** 2).sum()) < 1e-6
assert abs(m @ Ps['AB'] @ m - r * (gamma_ ** 2).sum()) < 1e-6
print('projections checked')

# ---------------------------------------------------------------------------------------------
print('\n=== Part 4: expected mean squares and power, population cell means, common SD ===')
sumA, sumB, sumG = (alpha_ ** 2).sum(), (beta_ ** 2).sum(), (gamma_ ** 2).sum()
print(f'sum alpha^2 {sumA:.2f}, sum beta^2 {sumB:.2f}, sum gamma^2 {sumG:.2f}, sigma^2 {SIGMA ** 2:.2f}')
close(sumA, 317.23, 0.005); close(sumB, 3.72, 0.005); close(sumG, 58.58, 0.005); close(SIGMA ** 2, 281.45, 0.005)
POW = {}
for rr in (5, 10, 20, 40, 80):
    dfe = a * b * (rr - 1)
    lams = dict(A=b * rr * sumA / SIGMA ** 2, B=a * rr * sumB / SIGMA ** 2, AB=rr * sumG / SIGMA ** 2)
    ems = dict(A=SIGMA ** 2 + b * rr * sumA / 3, B=SIGMA ** 2 + a * rr * sumB, AB=SIGMA ** 2 + rr * sumG / 3)
    pw = {k: power(d, dfe, lams[k]) for k, d in (('A', 3), ('B', 1), ('AB', 3))}
    POW[rr] = pw
    print(f'r {rr}: lambda {{A {lams["A"]:.2f}, B {lams["B"]:.3f}, AB {lams["AB"]:.3f}}}; '
          f'E[MS] A {ems["A"]:.1f} B {ems["B"]:.1f} AB {ems["AB"]:.1f}; power A {pw["A"]:.3f} B {pw["B"]:.3f} AB {pw["AB"]:.3f}')
close(POW[5]['A'], 0.760, 5e-4); close(POW[5]['B'], 0.079, 5e-4); close(POW[5]['AB'], 0.110, 5e-4)
close(POW[10]['AB'], 0.190, 5e-4); close(POW[20]['AB'], 0.363, 5e-4); close(POW[40]['AB'], 0.667, 5e-4)
close(POW[80]['AB'], 0.942, 5e-4); close(POW[80]['B'], 0.537, 5e-4)
# smallest r per cell with power at least 0.8 for the interaction and for sex
r_ab = next(k for k in range(2, 400) if power(3, 8 * (k - 1), k * sumG / SIGMA ** 2) >= 0.8)
r_b = next(k for k in range(2, 400) if power(1, 8 * (k - 1), 4 * k * sumB / SIGMA ** 2) >= 0.8)
print(f'smallest r with power >= 0.8: interaction {r_ab} ({8 * r_ab} adults), sex {r_b} ({8 * r_b} adults)')
assert r_ab == 53 and r_b == 149
print(f'   power at r = 52: {power(3, 8 * 51, 52 * sumG / SIGMA ** 2):.4f}; at r = 53: {power(3, 8 * 52, 53 * sumG / SIGMA ** 2):.4f}')

# simulation check at r = 5: normal populations with the cell means and common SD; then the NHANES
# cells themselves (drawn with replacement)
crit = {k: sd.f(0.95, d, 32) for k, d in (('A', 3), ('B', 1), ('AB', 3))}
simN = {k: [] for k in ('A', 'B', 'AB', 'msE', 'msA', 'msB', 'msAB')}
simP = {k: [] for k in ('A', 'B', 'AB')}
for seed in SEEDS:
    rng = np.random.default_rng(1000 + seed)
    X = MU[None, :, :, None] + rng.normal(0, SIGMA, (REPS, 4, 2, 5))
    FA, FB, FAB, msE, msA, msB, msAB = batch_two_way(X)
    simN['A'].append(sd.share(FA > crit['A'])); simN['B'].append(sd.share(FB > crit['B']))
    simN['AB'].append(sd.share(FAB > crit['AB']))
    for k, v in (('msE', msE), ('msA', msA), ('msB', msB), ('msAB', msAB)):
        simN[k].append(float(v.mean()))
    rng = np.random.default_rng(2000 + seed)
    X = np.empty((REPS, 4, 2, 5))
    for i in range(4):
        for j in range(2):
            X[:, i, j, :] = rng.choice(pops[i][j], (REPS, 5))
    FA, FB, FAB = batch_two_way(X)[:3]
    simP['A'].append(sd.share(FA > crit['A'])); simP['B'].append(sd.share(FB > crit['B']))
    simP['AB'].append(sd.share(FAB > crit['AB']))
for k in ('A', 'B', 'AB'):
    med, q1, q3 = sd.median_iqr(simN[k])
    pm, pq1, pq3 = sd.median_iqr(simP[k])
    print(f'power {k}: exact {POW[5][k]:.3f}; normal sim median {float(med):.4f} [{float(q1):.4f}, {float(q3):.4f}];'
          f' NHANES cells median {float(pm):.4f} [{float(pq1):.4f}, {float(pq3):.4f}]')
    assert abs(float(med) - POW[5][k]) < 0.006
for k, want in (('msE', SIGMA ** 2), ('msA', SIGMA ** 2 + 10 * sumA / 3), ('msB', SIGMA ** 2 + 20 * sumB),
                ('msAB', SIGMA ** 2 + 5 * sumG / 3)):
    avg = float(np.mean(simN[k]))
    print(f'{k}: simulated mean {avg:.2f}, formula {want:.2f}')
    assert abs(avg / want - 1) < 0.01
PM = {k: float(sd.median_iqr(simP[k])[0]) for k in simP}
assert [round(float(sd.median_iqr(simN[k])[0]), 4) for k in ('A', 'B', 'AB')] == [0.7598, 0.0798, 0.1096]
assert [round(PM[k], 4) for k in ('A', 'B', 'AB')] == [0.7692, 0.0846, 0.1195]
assert [tuple(round(float(x), 4) for x in sd.median_iqr(simN[k])[1:]) for k in ('A', 'B', 'AB')] ==     [(0.758, 0.7632), (0.0781, 0.081), (0.1084, 0.1135)]
assert [tuple(round(float(x), 4) for x in sd.median_iqr(simP[k])[1:]) for k in ('A', 'B', 'AB')] ==     [(0.7676, 0.7724), (0.0804, 0.0863), (0.1173, 0.1219)]
assert [round(float(np.mean(simN[k])), 2) for k in ('msE', 'msA', 'msB', 'msAB')] == [281.29, 1338.55, 356.00, 379.03]

# ---------------------------------------------------------------------------------------------
print('\n=== Part 5: Type I error with every null hypothesis true, 5 per cell ===')
TYPE1 = {}
TYPE1_IQR = {}
settings = [('normal, common SD', None), ('normal, NHANES cell SDs', 'sd'), ('NHANES cells, common mean', 'pop')]
for label, kind in settings:
    res = {k: [] for k in ('A', 'B', 'AB')}
    for seed in SEEDS:
        rng = np.random.default_rng(3000 + seed)
        if kind is None:
            X = rng.normal(0, SIGMA, (REPS, 4, 2, 5))
        elif kind == 'sd':
            X = rng.normal(0, 1, (REPS, 4, 2, 5)) * SDP[None, :, :, None]
        else:
            X = np.empty((REPS, 4, 2, 5))
            for i in range(4):
                for j in range(2):
                    X[:, i, j, :] = rng.choice(pops[i][j] - MU[i, j], (REPS, 5))
        FA, FB, FAB = batch_two_way(X)[:3]
        res['A'].append(sd.share(FA > crit['A'])); res['B'].append(sd.share(FB > crit['B']))
        res['AB'].append(sd.share(FAB > crit['AB']))
    TYPE1[label] = {k: float(sd.median_iqr(v)[0]) for k, v in res.items()}
    TYPE1_IQR[label] = {k: tuple(round(float(x), 4) for x in sd.median_iqr(v)[1:]) for k, v in res.items()}
    print('   IQR', TYPE1_IQR[label])
    print(label, {k: f'{v:.4f}' for k, v in TYPE1[label].items()})
for label in TYPE1:
    for k in ('A', 'B', 'AB'):
        assert abs(TYPE1[label][k] - 0.05) < 0.01
assert [round(TYPE1[lb][k], 4) for lb, _ in settings for k in ('A', 'B', 'AB')] ==     [0.0491, 0.0496, 0.0495, 0.0581, 0.0510, 0.0582, 0.0565, 0.0497, 0.0558]
assert [TYPE1_IQR[lb][k] for lb, _ in settings for k in ('A', 'B', 'AB')] == [
    (0.0484, 0.051), (0.0481, 0.052), (0.0484, 0.0512), (0.0568, 0.0597), (0.05, 0.0524), (0.0565, 0.0595),
    (0.0552, 0.059), (0.0488, 0.0512), (0.0545, 0.0566)]

# ---------------------------------------------------------------------------------------------
print('\n=== Worked problems ===')
# Problem 1: a 2 x 2 layout by hand. Three men and three women from the youngest and the oldest age
# groups (seed 1), each rounded to a whole mm Hg; the analysis uses the rounded values.
g5 = np.random.default_rng(1)
W = np.array([[np.round(g5.choice(pops[i][j], 3, replace=False)) for j in range(2)] for i in (0, 3)])
P = two_way(W)
print('P1 values (rows 18-29, 60+; men, women):', W.astype(int).tolist())
print('   cell means', r2(P['cm'], 3), 'row', r2(P['am'], 3), 'col', r2(P['bm'], 3), f'grand {P["gm"]:.3f}')
print('   deviations within cells:', (W - P['cm'][:, :, None]).round(3).tolist())
print('   cell SS:', r2(((W - P['cm'][:, :, None]) ** 2).sum(axis=2), 3))
for k in ('A', 'B', 'AB', 'E'):
    extra = f' F {P["F"][k]:.3f} p {P["p"][k]:.4f}' if k != 'E' else ''
    print(f'   {k}: SS {P["ss"][k]:.3f} df {P["df"][k]} MS {P["ms"][k]:.3f}{extra}')
print(f'   total {P["sst"]:.3f}; crit F(1, 8) {sd.f(0.95, 1, 8):.3f}')
# the interaction contrast and its t statistic
c = P['cm'][0, 0] - P['cm'][0, 1] - P['cm'][1, 0] + P['cm'][1, 1]
se = math.sqrt(P['ms']['E'] * 4 / 3)
t_ = c / se
print(f'   interaction contrast {c:.3f}, SE {se:.3f}, t {t_:.3f}, t^2 {t_ ** 2:.3f}; 3 c^2 / 4 = {3 * c * c / 4:.3f}')
assert abs(t_ ** 2 - P['F']['AB']) < 1e-9 and abs(3 * c * c / 4 - P['ss']['AB']) < 1e-9
PROB1 = dict(W=W.astype(int).tolist(), cm=r2(P['cm'], 3), am=r2(P['am'], 3), bm=r2(P['bm'], 3),
             gm=round(float(P['gm']), 3), ss={k: round(float(v), 3) for k, v in P['ss'].items()},
             F={k: round(float(v), 3) for k, v in P['F'].items()}, p={k: round(float(v), 4) for k, v in P['p'].items()},
             c=round(c, 3), se=round(se, 3), t=round(t_, 3))
print('   PROB1', PROB1)
assert PROB1['W'] == [[[95, 122, 107], [103, 107, 97]], [[153, 125, 122], [125, 121, 149]]]
assert PROB1['cm'] == [108.0, 102.333, 133.333, 131.667] and PROB1['am'] == [105.167, 132.5]
assert PROB1['bm'] == [120.667, 117.0] and PROB1['gm'] == 118.833
assert r2(((W - P['cm'][:, :, None]) ** 2).sum(axis=2), 3) == [366.0, 50.667, 584.667, 458.667]
assert PROB1['ss'] == dict(A=2241.333, B=40.333, AB=12.0, E=1460.0) and round(float(P['sst']), 3) == 3753.667
assert PROB1['F'] == dict(A=12.281, B=0.221, AB=0.066) and PROB1['p'] == dict(A=0.008, B=0.6508, AB=0.8041)
assert PROB1['c'] == 4.0 and PROB1['se'] == 15.599 and PROB1['t'] == 0.256
close(P['ms']['E'], 182.5, 1e-9); close(sd.f(0.95, 1, 8), 5.318, 5e-4)

# Problem 2: SS_AB = 0 exactly when the cell means are additive. An additive table has zero
# interaction residuals; changing one cell by d changes SS_AB by r d^2 (a - 1)(b - 1) / (a b).
add = np.array([[110., 104.], [116., 110.], [125., 119.], [137., 131.]])
Ya = np.repeat(add[:, :, None], 5, axis=2) + np.array([-2., -1., 0., 1., 2.])
Ra = two_way(Ya)
assert abs(Ra['ss']['AB']) < 1e-9
add2 = add.copy(); add2[0, 0] += 8
Rb = two_way(np.repeat(add2[:, :, None], 5, axis=2) + np.array([-2., -1., 0., 1., 2.]))
print(f'P2: additive table SS_AB {Ra["ss"]["AB"]:.3f}; one cell +8: SS_AB {Rb["ss"]["AB"]:.3f}'
      f' = 5 * 64 * 3 / 8 = {5 * 64 * 3 / 8:.3f}; residuals {r2(Rb["inter"], 3)}')
assert abs(Rb['ss']['AB'] - 5 * 64 * 3 / 8) < 1e-9
assert r2(Rb['inter'], 3) == [3.0, -3.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0]

# Problem 3 is the one-way comparison of Part 2. Problem 4 is r_ab of Part 4.
print('\nall assertions passed')
