"""Numbers for the library article measures-of-agreement (Statistics / Categorical Data Analysis).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loader). About 30 seconds (Python 3.13).

Data
- NHANES 2017-2018: the first and third systolic readings of the 4,782 adults of statdata.nhanes_adults() with
  both, in four bands (<120, 120-129, 130-139, >=140) and at 130 mm Hg (as in mcnemars-test).
- The site's search evaluation: tools/search/eval/qrels.tsv, the 150 calibration pairs graded 0-3 by the owner
  (judge mdb) and by the full-read and skim model judges. Only grades are used; no query text is read or shown.
- Shankar and Bangdiwala (2014), Table 2: fourteen 2 x 2 scenarios, kappa from their Table 3.

What is computed (exact rational arithmetic where marked)
1. Kappa, maximum kappa, linear and quadratic weighted kappa for the bands; the disagreement form; the
   concordance-correlation identity for quadratic weights (exact).
2. The delta-method variance (closed form, and against a numerical gradient); bootstrap standard errors
   (30 seeds 20,000,000 + seed; 1,000 resamples each for the bands, 2,000 for the judges; median and
   interquartile range).
3. The 2 x 2 table at 130: prevalence and bias indices, PABAK and the identity kappa = (PABAK - PI^2 + BI^2) /
   (1 - PI^2 + BI^2) (exact); Shankar and Bangdiwala's scenarios.
4. Warrens's (2012) center-cell property of quadratic kappa, on a 3 x 3 example.
5. The search judges: tables, exact agreement, unweighted, linear and quadratic kappa (checked against
   tools/search/eval/metrics.py), standard errors, and the direction of disagreements.
6. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/measures-of-agreement.py
"""
import csv
import math
import sys
from collections import defaultdict
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'tools' / 'search' / 'eval'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402
import metrics as M  # noqa: E402

page = Page('measures-of-agreement', allow_missing='--draft' in sys.argv)
z975 = sd.z(0.975)


def weights(k, kind):
    i, j = np.indices((k, k))
    if kind == 'none':
        return (i == j).astype(float)
    if kind == 'linear':
        return 1 - np.abs(i - j) / (k - 1)
    return 1 - (i - j) ** 2 / (k - 1) ** 2


def kappa(T, w):
    P = np.asarray(T, float) / np.sum(T)
    r, c = P.sum(1), P.sum(0)
    po = (w * P).sum(); pe = (w * np.outer(r, c)).sum()
    return (po - pe) / (1 - pe), po, pe


def kappa_exact(T, w):
    """Exact kappa with Fraction weights."""
    n = sum(sum(row) for row in T)
    k = len(T)
    P = [[Fr(T[i][j], n) for j in range(k)] for i in range(k)]
    r = [sum(P[i]) for i in range(k)]; c = [sum(P[i][j] for i in range(k)) for j in range(k)]
    po = sum(w[i][j] * P[i][j] for i in range(k) for j in range(k))
    pe = sum(w[i][j] * r[i] * c[j] for i in range(k) for j in range(k))
    return (po - pe) / (1 - pe)


def var_delta(T, w):
    """Delta-method variance of weighted kappa (the closed form derived on the page)."""
    n = np.sum(T)
    P = np.asarray(T, float) / n
    r, c = P.sum(1), P.sum(0)
    k_, po, pe = kappa(T, w)
    wi = w @ c            # wbar_i. = sum_l w_il p_+l
    wj = r @ w            # wbar_.j = sum_l w_lj p_l+
    g = w - (wi[:, None] + wj[None, :]) * (1 - k_)
    num = (P * g ** 2).sum() - (k_ - pe * (1 - k_)) ** 2
    return num / (n * (1 - pe) ** 2)


def var_numeric(T, w, h=1e-7):
    n = np.sum(T)
    P = np.asarray(T, float) / n
    f = lambda Q: kappa(Q, w)[0]
    g = np.zeros_like(P)
    for i in range(P.shape[0]):
        for j in range(P.shape[1]):
            Qp = P.copy(); Qp[i, j] += h
            Qm = P.copy(); Qm[i, j] -= h
            g[i, j] = (f(Qp) - f(Qm)) / (2 * h)
    pv = P.ravel(); gv = g.ravel()
    return (pv @ gv ** 2 - (pv @ gv) ** 2) / n


def boot_se(x, y, k, w, seeds, reps=2000):
    out = []
    n = len(x)
    for s in seeds:
        rng = np.random.default_rng(20_000_000 + s)
        idx = rng.integers(0, n, size=(reps, n))
        vals = []
        for row in idx:
            T = np.zeros((k, k)); np.add.at(T, (x[row], y[row]), 1)
            vals.append(kappa(T, w)[0])
        out.append(np.std(vals, ddof=1))
    return np.percentile(out, [25, 50, 75])


# ---- 1. the bands ---------------------------------------------------------------------------------
print('1. bands')
d = sd.nhanes_adults()
b = d.dropna(subset=['sbp1', 'sbp3']).reset_index(drop=True)
band = lambda s: np.select([s < 120, s < 130, s < 140], [0, 1, 2], 3)
x = band(b.sbp1.to_numpy()); y = band(b.sbp3.to_numpy())
n = len(x)
T = np.zeros((4, 4), dtype=int); np.add.at(T, (x, y), 1)
assert T[1, 3] == 2 and T[3, 1] == 18 and n == 4782
Ti = T.tolist()
sec = 'Agreement beyond chance with several categories'
k0, po, pe = kappa(T, weights(4, 'none'))
page.show('po', po, 3, section=sec); page.show('pe', pe, 3, section=sec); page.show('kappa', k0, 3, section=sec)
page.show('po %', 100 * po, 1, near='same band')
r, c = T.sum(1) / n, T.sum(0) / n
pmax = np.minimum(r, c).sum()
kmax = (pmax - pe) / (1 - pe)
page.show('pmax', pmax, 3, section=sec); page.show('kmax', kmax, 3, section=sec)
page.show('kappa/kmax', k0 / kmax, 3, section=sec)
diag = np.diag(T)
for i in range(4):
    page.text(f'diag {i}', f'{diag[i]:,}', section=sec)
page.text('diag sum', f'{diag.sum():,}', section=sec)
# chance expected agreements in each band
for i in range(4):
    page.show(f'expected diag {i}', n * r[i] * c[i], 1, section=sec)

sec = 'Weighted kappa for ordered categories'
kl = kappa(T, weights(4, 'linear')); kq = kappa(T, weights(4, 'quadratic'))
page.show('linear kappa', kl[0], 3, section=sec); page.show('quadratic kappa', kq[0], 3, section=sec)
page.show('linear po', kl[1], 3, section=sec); page.show('linear pe', kl[2], 3, section=sec)
page.show('quad po', kq[1], 3, section=sec); page.show('quad pe', kq[2], 3, section=sec)
# disagreement form, exactly
for kind in ('none', 'linear', 'quadratic'):
    k = 4
    W = [[Fr(1) if i == j else (Fr(0) if kind == 'none' else (1 - Fr(abs(i - j), k - 1) if kind == 'linear'
          else 1 - Fr((i - j) ** 2, (k - 1) ** 2))) for j in range(k)] for i in range(k)]
    kex = kappa_exact(Ti, W)
    P = [[Fr(Ti[i][j], n) for j in range(k)] for i in range(k)]
    rr = [sum(P[i]) for i in range(k)]; cc = [sum(P[i][j] for i in range(k)) for j in range(k)]
    num = sum((1 - W[i][j]) * P[i][j] for i in range(k) for j in range(k))
    den = sum((1 - W[i][j]) * rr[i] * cc[j] for i in range(k) for j in range(k))
    assert kex == 1 - num / den
    if kind == 'quadratic':
        Kq_exact = kex

# ---- concordance correlation ----------------------------------------------------------------------
sec = 'Quadratic weights and the concordance correlation'
X = [Fr(int(v)) for v in x]; Y = [Fr(int(v)) for v in y]
mx = sum(X) / n; my = sum(Y) / n
sxx = sum((v - mx) ** 2 for v in X) / n; syy = sum((v - my) ** 2 for v in Y) / n
sxy = sum((u - mx) * (v - my) for u, v in zip(X, Y)) / n
ccc = 2 * sxy / (sxx + syy + (mx - my) ** 2)
assert ccc == Kq_exact
rp = float(sxy) / math.sqrt(float(sxx * syy))
for lab, v, pl in [('mean x', mx, 3), ('mean y', my, 3), ('var x', sxx, 3), ('var y', syy, 3), ('cov', sxy, 3),
                   ('pearson r', rp, 3)]:
    page.show(lab, v, pl, section=sec)
page.show('mean diff sq', (mx - my) ** 2, 5, section=sec)
# a constant shift of one rater: kappa_q falls, r does not
# Warrens (2012): center cell
print('4. Warrens center cell')
W3 = weights(3, 'quadratic')
base = np.array([[20, 5, 1], [4, 30, 6], [2, 7, 25]])
vals = []
for t_ in (0, 30, 300):
    Tc = base.copy(); Tc[1, 1] += t_
    # make the column (second rater) base rates for categories 1 and 3 equal: col sums 26 and 32 -> adjust
    vals.append(kappa(Tc, W3)[0])
print('   no symmetry:', vals)
sym = np.array([[20, 5, 1], [4, 30, 6], [2, 7, 25]])
sym = np.array([[20, 4, 2], [5, 30, 7], [1, 6, 25]]).T   # transpose so that ...
# choose a table whose row sums for categories 1 and 3 are equal
S0 = np.array([[18, 6, 2], [5, 30, 4], [3, 5, 18]])
assert S0[0].sum() == S0[2].sum()
vals_sym = []
for t_ in (0, 10, 100, 1000):
    Tc = S0.copy(); Tc[1, 1] += t_
    vals_sym.append(Fr(0) + kappa_exact(Tc.tolist(), [[1 - Fr((i - j) ** 2, 4) for j in range(3)] for i in range(3)]))
print('   rows 1 and 3 equal:', [float(v) for v in vals_sym])
assert len(set(vals_sym)) == 1
page.show('warrens kappa', vals_sym[0], 3, section=sec)
page.show('warrens kappa unweighted 0', kappa(S0, weights(3, 'none'))[0], 3, section=sec)
Tc = S0.copy(); Tc[1, 1] += 100
page.show('warrens kappa unweighted 100', kappa(Tc, weights(3, 'none'))[0], 3, section=sec)
for i in range(3):
    for j in range(3):
        page.text(f'S0 {i}{j}', f'{S0[i, j]}', section=sec)

# ---- 2. standard errors ----------------------------------------------------------------------------
print('2. standard errors')
sec = 'Kappa from a sample: the standard error'
seeds = range(30)
for kind in ('none', 'linear', 'quadratic'):
    w = weights(4, kind)
    v = var_delta(T, w); vn = var_numeric(T, w)
    assert abs(v - vn) < 1e-9 * max(1, v), (kind, v, vn)
    se = math.sqrt(v)
    kk = kappa(T, w)[0]
    page.show(f'SE {kind}', se, 4, section=sec)
    page.show(f'lo {kind}', kk - z975 * se, 3, section=sec)
    page.show(f'hi {kind}', kk + z975 * se, 3, section=sec)
    if kind == 'none':
        q = boot_se(x, y, 4, w, seeds, reps=1000)
        print('   bootstrap', kind, q, 'delta', se)
        page.show('boot med none', q[1], 4, section=sec)
        page.show('boot q1 none', q[0], 4, section=sec)
        page.show('boot q3 none', q[2], 4, section=sec)

# ---- 3. the 2 x 2 table, prevalence and bias ---------------------------------------------------------
print('3. 2 x 2')
sec = 'Prevalence, bias and the two paradoxes'
x2 = (b.sbp1.to_numpy() >= 130).astype(int); y2 = (b.sbp3.to_numpy() >= 130).astype(int)
B2 = [[int(((x2 == 1) & (y2 == 1)).sum()), int(((x2 == 1) & (y2 == 0)).sum())],
      [int(((x2 == 0) & (y2 == 1)).sum()), int(((x2 == 0) & (y2 == 0)).sum())]]
assert B2 == [[1496, 227], [173, 2886]]


def two(T2):
    n_ = sum(map(sum, T2))
    p11, p12, p21, p22 = (Fr(v, n_) for v in (T2[0][0], T2[0][1], T2[1][0], T2[1][1]))
    po_ = p11 + p22; PI = p11 - p22; BI = p12 - p21
    g1, f1 = p11 + p12, p11 + p21
    pe_ = g1 * f1 + (1 - g1) * (1 - f1)
    k_ = (po_ - pe_) / (1 - pe_)
    pabak = 2 * po_ - 1
    assert k_ == (pabak - PI ** 2 + BI ** 2) / (1 - PI ** 2 + BI ** 2)
    assert pe_ == (1 + PI ** 2 - BI ** 2) / 2
    return k_, po_, pe_, PI, BI, pabak


k2, po2, pe2, PI2, BI2, pab2 = two(B2)
for lab, v, pl in [('k2', k2, 3), ('po2', po2, 3), ('pe2', pe2, 3), ('PI2', PI2, 3), ('BI2', BI2, 4), ('pabak2', pab2, 3)]:
    page.show(lab, v, pl, section=sec)
# Shankar and Bangdiwala (2014) Tables 2 and 3
SB = {1: (40, 9, 6, 45, '.70'), 2: (80, 10, 5, 5, '.32'), 3: (90, 5, 5, 0, '-.05'), 4: (45, 15, 25, 15, '.13'),
      5: (25, 35, 5, 35, '.26'), 6: (40, 20, 20, 20, '.17'), 7: (40, 35, 5, 20, '.24'), 8: (30, 30, 10, 30, '.23'),
      9: (85, 5, 5, 5, '.44'), 10: (70, 10, 0, 20, '.74')}
for s_, (a_, b_, c_, d_, want) in SB.items():
    kk = float(two([[a_, b_], [c_, d_]])[0])
    got = f'{kk:.2f}'.replace('0.', '.')
    assert got == want, (s_, got, want)
    print('   scenario', s_, round(kk, 3))
for s_ in (2, 3, 4, 5, 9, 10):
    a_, b_, c_, d_, want = SB[s_]
    k_, po_, pe_, PI, BI, pab = two([[a_, b_], [c_, d_]])
    page.show(f'S{s_} kappa', k_, 3, section=sec)
    page.show(f'S{s_} PI', PI, 2, section=sec)
    page.show(f'S{s_} BI', abs(BI), 2, section=sec)
    page.show(f'S{s_} po', po_, 2, section=sec)
# the readings' table under the McNemar view
page.text('BI numerator', '54', section='Agreement and bias are different questions')

# ---- 5. the search judges ------------------------------------------------------------------------------
print('5. search judges')
grades = defaultdict(dict)
with open(ROOT / 'tools' / 'search' / 'eval' / 'qrels.tsv', encoding='utf-8') as f:
    for row in csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'):
        grades[(row['qid'], row['slug'])][row['judge']] = int(round(float(row['grade'])))
J = {'owner': 'mdb', 'full': 'claude-sonnet-5-5-full', 'skim': 'claude-sonnet-5-5-skim'}
sec = "Judges of this site's search"
tabs = {}
for p_, (j1, j2) in {'owner-full': ('owner', 'full'), 'owner-skim': ('owner', 'skim'), 'full-skim': ('full', 'skim')}.items():
    pairs = [(g[J[j1]], g[J[j2]]) for g in grades.values() if J[j1] in g and J[j2] in g]
    assert len(pairs) == 150
    Tj = np.zeros((4, 4), dtype=int)
    for u, v in pairs:
        Tj[u, v] += 1
    tabs[p_] = (Tj, pairs)
    exact = np.trace(Tj) / 150
    kq_ = kappa(Tj, weights(4, 'quadratic'))[0]
    assert abs(kq_ - M.weighted_kappa(pairs)) < 1e-12
    kn_ = kappa(Tj, weights(4, 'none'))[0]; kl_ = kappa(Tj, weights(4, 'linear'))[0]
    se_q = math.sqrt(var_delta(Tj, weights(4, 'quadratic'))); se_n = math.sqrt(var_delta(Tj, weights(4, 'none')))
    hi_ = sum(1 for u, v in pairs if u > v); lo_ = sum(1 for u, v in pairs if u < v)
    far = sum(1 for u, v in pairs if abs(u - v) >= 2)
    print(f'   {p_}: exact {exact:.3f} k {kn_:.3f} lin {kl_:.3f} quad {kq_:.3f} se_q {se_q:.4f} se_n {se_n:.4f} first>second {hi_} first<second {lo_} far {far}')
    page.show(f'{p_} exact', exact, 2, section=sec)
    page.show(f'{p_} kappa', kn_, 2, section=sec)
    page.show(f'{p_} linear', kl_, 2, section=sec)
    page.show(f'{p_} quad', kq_, 2, section=sec)
    page.show(f'{p_} se quad', se_q, 3, section=sec)
    if p_ == 'owner-full':
        page.text('owner higher', f'{hi_}', section=sec); page.text('owner lower', f'{lo_}', section=sec)
        ps = 2 * stats.binom.cdf(min(hi_, lo_), hi_ + lo_, 0.5)
        page.show('sign test p', ps, 4, section=sec)
        page.show('se none owner-full', se_n, 3, section=sec)
        page.text('far', f'{far}', section=sec)
        q = boot_se(np.array([u for u, v in pairs]), np.array([v for u, v in pairs]), 4, weights(4, 'quadratic'), seeds)
        print('   bootstrap quad owner-full', q)
        page.show('boot quad med', q[1], 3, section=sec)
        page.show('boot quad q1', q[0], 3, section=sec)
        page.show('boot quad q3', q[2], 3, section=sec)
        for i in range(4):
            for j in range(4):
                page.text(f'OF {i}{j}', f'{Tj[i, j]}', section=sec)
        rs, cs = Tj.sum(1), Tj.sum(0)
        for i in range(4):
            page.text(f'owner grade {i} count', f'{rs[i]}', section=sec)
            page.text(f'full grade {i} count', f'{cs[i]}', section=sec)
        Xo = [Fr(u) for u, v in pairs]; Yf = [Fr(v) for u, v in pairs]
        mo = sum(Xo) / 150; mf = sum(Yf) / 150
        so = sum((v - mo) ** 2 for v in Xo) / 150; sf = sum((v - mf) ** 2 for v in Yf) / 150
        sof = sum((u - mo) * (v - mf) for u, v in zip(Xo, Yf)) / 150
        assert 2 * sof / (so + sf + (mo - mf) ** 2) == kappa_exact(Tj.tolist(), [[1 - Fr((i - j) ** 2, 9) for j in range(4)] for i in range(4)])
        OFm = (mo, mf, so, sf, sof)
        rr_ = float(sof) / math.sqrt(float(so * sf))
        page.show('owner-full pearson', rr_, 3, section=sec)

# ---- 6. worked problems ----------------------------------------------------------------------------------
print('6. worked problems')
sec = 'Worked problems'
# Problem 1: scenario 3 by hand
k_, po_, pe_, PI, BI, pab = two([[90, 5], [5, 0]])
page.show('P1 pe', pe_, 3, section=sec)
page.show('P1 kappa', k_, 4, section=sec)
page.show('P1 pabak', pab, 2, section=sec)
page.show('P1 PI', PI, 2, section=sec)
page.show('P1 identity numerator', pab - PI ** 2, 2, section=sec)
page.show('P1 identity denominator', 1 - PI ** 2, 2, section=sec)
# Problem 2: kappa max for the 2 x 2 readings table
g1 = Fr(1723, n); f1 = Fr(1669, n)
pmax2 = min(g1, f1) + min(1 - g1, 1 - f1)
kmax2 = (pmax2 - pe2) / (1 - pe2)
page.show('P2 pmax', pmax2, 4, section=sec)
page.show('P2 kmax', kmax2, 3, section=sec)
page.show('P2 kappa/kmax', k2 / kmax2, 3, section=sec)
page.show('P2 pe', pe2, 4, section=sec)
page.show('P2 po', po2, 4, section=sec)
page.show('P2 kappa', k2, 4, section=sec)
# Problem 3: delta-method SE for the 2 x 2 readings table, by the closed form
w2 = weights(2, 'none')
v2 = var_delta(np.array(B2), w2)
page.show('P3 SE', math.sqrt(v2), 4, section=sec)
P = np.array(B2) / n
r2, c2 = P.sum(1), P.sum(0)
kk = float(k2)
gdiag = [1 - (r2[0] + c2[0]) * (1 - kk), 1 - (r2[1] + c2[1]) * (1 - kk)]
goff = [(r2[1] + c2[0]) * (1 - kk), (r2[0] + c2[1]) * (1 - kk)]     # cells (1,2): row 1 col 2 -> p_+1? see page
page.show('P3 g11', gdiag[0], 4, section=sec)
page.show('P3 g22', gdiag[1], 4, section=sec)
page.show('P3 1-kappa', 1 - kk, 4, section=sec)
page.show('P3 term', kk - float(pe2) * (1 - kk), 4, section=sec)
for lab, v in [('P3 r1', r2[0]), ('P3 c1', c2[0])]:
    page.show(lab, v, 4, section=sec)
h12, h21 = -goff[0], -goff[1]
page.show('P3 h12', abs(h12), 4, section=sec)
page.show('P3 h21', abs(h21), 4, section=sec)
sum_ph2 = P[0, 0] * gdiag[0] ** 2 + P[1, 1] * gdiag[1] ** 2 + P[0, 1] * h12 ** 2 + P[1, 0] * h21 ** 2
page.show('P3 sum p h^2', sum_ph2, 4, section=sec)
num3 = sum_ph2 - (kk - float(pe2) * (1 - kk)) ** 2
page.show('P3 numerator', num3, 4, section=sec)
assert abs(num3 / (n * (1 - float(pe2)) ** 2) - v2) < 1e-15
# Problem 4: quadratic kappa of owner vs full read from means and variances
mo, mf, so, sf, sof = OFm
for lab, v, pl in [('P4 mean owner', mo, 3), ('P4 mean full', mf, 3), ('P4 var owner', so, 3), ('P4 var full', sf, 3),
                   ('P4 cov', sof, 3)]:
    page.show(lab, v, pl, section=sec)
page.show('P4 kappa', 2 * sof / (so + sf + (mo - mf) ** 2), 3, section=sec)
page.show('P4 shift', (mo - mf) ** 2, 4, section=sec)
page.show('P4 kappa no shift', 2 * sof / (so + sf), 3, section=sec)

# further values typed in the text
page.text('disagreements owner-full', f'{30 + 13}', section="Judges of this site's search")
assert sum(tabs['owner-full'][0].ravel()) - np.trace(tabs['owner-full'][0]) == 43
page.text('owner threes', '50', section="Judges of this site's search")
assert tabs['owner-full'][0].sum(1)[3] == 50 and tabs['owner-full'][0].sum(0)[3] == 41
page.show('P3 subtracted square', (kk - float(pe2) * (1 - kk)) ** 2, 4, section='Worked problems')
page.show('P3 half-width', z975 * math.sqrt(v2), 3, section='Worked problems')
page.show('P4 mean difference', mo - mf, 2, section='Worked problems')
page.show('P4 cost', 2 * sof / (so + sf) - 2 * sof / (so + sf + (mo - mf) ** 2), 3, section='Worked problems')
page.show('P1 numerator direct', Fr(-5, 1000), 3, section='Worked problems')
page.show('P1 denominator direct', Fr(95, 1000), 3, section='Worked problems')

# review fixes: a table with kappa 0 that is not independent; the cost of a whole-grade shift
Z = [[Fr(1, 9), Fr(2, 9), 0], [0, Fr(1, 9), Fr(2, 9)], [Fr(2, 9), 0, Fr(1, 9)]]
rZ = [sum(row) for row in Z]; cZ = [sum(Z[i][j] for i in range(3)) for j in range(3)]
assert rZ == cZ == [Fr(1, 3)] * 3
poZ = sum(Z[i][i] for i in range(3)); peZ = sum(rZ[i] * cZ[i] for i in range(3))
assert poZ == peZ == Fr(1, 3) and any(Z[i][j] != rZ[i] * cZ[j] for i in range(3) for j in range(3))
page.show('shift of one grade', 2 * sof / (so + sf + 1), 3, section='Worked problems')
assert two([[0, 1], [1, 0]])[0] == -1

page.done()
