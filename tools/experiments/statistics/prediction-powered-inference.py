"""Numbers for the library article prediction-powered-inference (Statistics / Statistics of Model Evaluation).

NumPy only (plus the standard library and git); runs under either Python and prints the same results.
About two minutes (Python 3.13).

Data
- The site's search evaluation: tools/search/eval/qrels.tsv. The 150 calibration pairs carry the owner's grade
  (judge `mdb`, the human label Y) and the skim model judge's grade (judge `claude-sonnet-5-5-skim`, the
  judge's label f), 0-3 each. Only grades are read; no query text is read or shown.
- The pool as it stood when the calibration pairs were chosen (`git show 7f5ee41:tools/search/eval/pool.tsv`),
  to record the baseline ranks of the calibration pairs.

What is computed
1. The joint table of owner and skim grades; exact means, variances, covariance, the rectifier (Fractions).
2. Exact asymptotic variances of the classical, PPI and PPI++ estimators under the distribution P that puts
   mass 1/150 on each pair (the "site judge"), and under a weakened judge (f kept with probability 1/2, else
   replaced by an independent draw from its own marginal); the condition for PPI to beat the classical
   interval; the optimal lambda.
3. Simulation from P: n = 10, 25, 50, 100 human labels, N = 1,199 judge-only items; 30 runs (seeds 20261123 + k,
   k = 0..29), each of 2,000 replications; coverage and mean width of 95% intervals: classical, imputation,
   PPI, PPI++. Median and interquartile range over the 30 runs.
4. The 150 pairs as a finite population: simple random samples of n = 20 and 40 human labels; classical (with
   the finite population correction), difference estimator (PPI), regression estimator (finite-population
   PPI++), and stratified by the judge's grade with proportional allocation; 30 runs (seeds 20261123 + 1000 + k),
   2,000 samples each. Exact standard errors where they exist.
5. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/prediction-powered-inference.py   (add --draft before the page exists)
"""
import csv
import math
import subprocess
import sys
from collections import defaultdict
from fractions import Fraction as Fr
from pathlib import Path
from statistics import NormalDist

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
from pagecheck import Page  # noqa: E402
from moeval import median_iqr  # noqa: E402

page = Page('prediction-powered-inference', allow_missing='--draft' in sys.argv)
LIB_PATH = ROOT / 'app' / 'content' / 'library' / 'prediction-powered-inference.md'
Z = NormalDist().inv_cdf(0.975)
OWNER, SKIM = 'mdb', 'claude-sonnet-5-5-skim'
SEED = 20261123
RUNS, REPS = 30, 2000


def show(label, value, places, **kw):
    return page.show(label, value, places, **kw)


# ---- 1. data ------------------------------------------------------------------------------------------
print('1. data')
rows = [r for r in csv.DictReader(open(ROOT / 'tools/search/eval/qrels.tsv', encoding='utf-8'), delimiter='\t')
        if not r['qid'].startswith('#')]
grades = defaultdict(dict)
for r in rows:
    grades[(r['qid'], r['slug'])][r['judge']] = int(r['grade'])
cal = sorted(k for k, v in grades.items() if OWNER in v)
assert len(cal) == 150 and all(SKIM in grades[k] for k in cal)
y = np.array([grades[k][OWNER] for k in cal])
f = np.array([grades[k][SKIM] for k in cal])
NPOP = len(cal)
T = np.zeros((4, 4), dtype=int)
np.add.at(T, (y, f), 1)
print(T)
assert list(T.sum(1)) == [31, 32, 37, 50]
skim_all = [v[SKIM] for v in grades.values() if SKIM in v]
assert len(skim_all) == 1199
mean_skim_all = Fr(sum(skim_all), len(skim_all))

# the baseline ranks of the calibration pairs in the pool of 2026-11-14
old = subprocess.run(['git', 'show', '7f5ee41:tools/search/eval/pool.tsv'], cwd=ROOT, capture_output=True,
                     text=True, encoding='utf-8', check=True).stdout.splitlines()
ranks = {}
for line in old:
    if line.startswith('#') or line.startswith('qid\t'):
        continue
    p = line.split('\t')
    ranks[(p[0], p[2])] = p[6]
calranks = defaultdict(list)
for k in cal:
    assert ranks[k].startswith('baseline:'), ranks[k]
    calranks[k[0]].append(int(ranks[k].split(':')[1]))
assert len(calranks) == 25 and all(sorted(v) == [1, 2, 3, 6, 10, 18] for v in calranks.values())
nqueries_old = len({k[0] for k in ranks})
assert nqueries_old == 60 and len(ranks) == 1199 + 1  # 1,200 pooled pairs; T44's one pair was left for the owner
print('  calibration pairs: ranks 1, 2, 3, 6, 10, 18 of', len(calranks), 'queries of', nqueries_old)


# ---- exact moments of a joint table ----------------------------------------------------------------------
def moments(P):
    """P: 4 x 4 Fractions summing to 1 (rows Y, columns f). Exact moments."""
    EY = sum(i * P[i][j] for i in range(4) for j in range(4))
    Ef = sum(j * P[i][j] for i in range(4) for j in range(4))
    EYY = sum(i * i * P[i][j] for i in range(4) for j in range(4))
    Eff = sum(j * j * P[i][j] for i in range(4) for j in range(4))
    EYf = sum(i * j * P[i][j] for i in range(4) for j in range(4))
    vY, vf, c = EYY - EY ** 2, Eff - Ef ** 2, EYf - EY * Ef
    return dict(EY=EY, Ef=Ef, vY=vY, vf=vf, c=c, ve=vY + vf - 2 * c, Delta=Ef - EY)


P1 = [[Fr(int(T[i][j]), NPOP) for j in range(4)] for i in range(4)]
row = [sum(P1[i]) for i in range(4)]
col = [sum(P1[i][j] for i in range(4)) for j in range(4)]
P2 = [[Fr(1, 2) * P1[i][j] + Fr(1, 2) * row[i] * col[j] for j in range(4)] for i in range(4)]
M1, M2 = moments(P1), moments(P2)
for M in (M1, M2):
    M['rho'] = float(M['c']) / math.sqrt(float(M['vY'] * M['vf']))
assert M1['EY'] == Fr(128, 75) and M1['Ef'] == Fr(79, 50) and M1['Delta'] == Fr(-19, 150)
assert M2['c'] == M1['c'] / 2 and M2['vf'] == M1['vf'] and M2['EY'] == M1['EY']
print('  site judge:', {k: (float(v) if isinstance(v, Fr) else v) for k, v in M1.items()})
print('  weak judge:', {k: (float(v) if isinstance(v, Fr) else v) for k, v in M2.items()})

# finite-population quantities (divisor N - 1)
def S2(v):
    """Exact variance with divisor len(v) - 1 of integer values."""
    m = len(v)
    return Fr(int(np.sum((v * m - v.sum()) ** 2)), m * m * (m - 1))
S2y, S2f, S2e = S2(y), S2(f), S2(y - f)
assert S2y == M1['vY'] * Fr(NPOP, NPOP - 1)


# ---- 2. asymptotic variances -------------------------------------------------------------------------------
NUN = 1199     # judge-only items in the simulation: the size of the skim-judged pool


def avar(M, n, N=NUN):
    """Exact variances (times n) of classical, PPI (lambda = 1) and PPI++ (optimal lambda) at n, N."""
    r = Fr(n, N)
    cls = M['vY']
    ppi = M['ve'] + r * M['vf']
    lam = M['c'] / ((1 + r) * M['vf'])
    opt = M['vY'] - M['c'] ** 2 / ((1 + r) * M['vf'])
    return dict(cls=cls, ppi=ppi, opt=opt, lam=lam, r=r)


def width(v, n):
    return 2 * Z * math.sqrt(float(v) / n)


NS = [10, 25, 50, 100]
for name, M in (('site', M1), ('weak', M2)):
    for n in NS:
        a = avar(M, n)
        print(f'  {name} n={n}: ratio PPI {float(a["ppi"] / a["cls"]):.4f} PPI++ {float(a["opt"] / a["cls"]):.4f} '
              f'lambda* {float(a["lam"]):.4f} widths {width(a["cls"], n):.3f} {width(a["ppi"], n):.3f} {width(a["opt"], n):.3f}')
# the threshold for PPI to beat the classical interval: rho > (1 + r) sigma_f / (2 sigma_Y)
def threshold(M, r):
    return (1 + float(r)) * math.sqrt(float(M['vf'] / M['vY'])) / 2


# ---- 3. simulation from P --------------------------------------------------------------------------------------
def simulate(P, n, rng, N=NUN, reps=REPS):
    probs = np.array([float(P[i][j]) for i in range(4) for j in range(4)])
    probs = probs / probs.sum()
    cells = rng.choice(16, size=(reps, n + N), p=probs)
    Y, Fp = cells // 4, cells % 4
    Yl, fl, fu = Y[:, :n].astype(float), Fp[:, :n].astype(float), Fp[:, n:].astype(float)
    theta = float(P_theta)
    out = {}
    # classical
    m = Yl.mean(1); s = Yl.std(1, ddof=1)
    out['classical'] = (m, Z * s / math.sqrt(n))
    # imputation: the judge's mean over the N items as if the grades were the owner's
    m = fu.mean(1); s = fu.std(1, ddof=1)
    out['imputation'] = (m, Z * s / math.sqrt(N))
    # PPI
    e = fl - Yl
    m = fu.mean(1) - e.mean(1)
    v = e.var(1, ddof=1) / n + fu.var(1, ddof=1) / N
    out['PPI'] = (m, Z * np.sqrt(v))
    # PPI++ (power tuning, plug-in lambda of Angelopoulos, Duchi and Zrnic, Example 6.1)
    fall = np.concatenate([fl, fu], axis=1)
    cov = ((Yl - Yl.mean(1, keepdims=True)) * (fl - fl.mean(1, keepdims=True))).sum(1) / (n - 1)
    vall = fall.var(1, ddof=1)
    lam = np.where(vall > 0, cov / ((1 + n / N) * np.where(vall > 0, vall, 1)), 0.0)
    m = Yl.mean(1) + lam * (fu.mean(1) - fl.mean(1))
    d = Yl - lam[:, None] * fl
    v = d.var(1, ddof=1) / n + lam ** 2 * vall / N
    out['PPI++'] = (m, Z * np.sqrt(v))
    res = {}
    for k, (m, h) in out.items():
        cover = int(np.count_nonzero((m - h <= theta) & (theta <= m + h)))
        res[k] = (Fr(cover, reps), float(np.mean(2 * h)))
    return res


P_theta = M1['EY']
METHODS = ['classical', 'imputation', 'PPI', 'PPI++']
sim = {}
for k in range(RUNS):
    rng = np.random.default_rng(SEED + k)
    for name, P in (('site', P1), ('weak', P2)):
        for n in NS:
            res = simulate(P, n, rng)
            for meth, (cv, w) in res.items():
                sim.setdefault((name, n, meth), []).append((cv, w))
SIM = {}
for key, vals in sim.items():
    cov = median_iqr([c for c, _ in vals])
    wid = median_iqr([Fr(w) for _, w in vals])
    SIM[key] = (cov, wid)
print('3. simulation (median coverage [IQR], median width [IQR])')
for name in ('site', 'weak'):
    for n in NS:
        for meth in METHODS:
            (c, c1, c3), (w, w1, w3) = SIM[(name, n, meth)]
            print(f'  {name} n={n:3d} {meth:10s} cover {float(c):.3f} [{float(c1):.3f}, {float(c3):.3f}] '
                  f'width {float(w):.3f} [{float(w1):.3f}, {float(w3):.3f}]')


# ---- 4. the 150 pairs as a finite population ------------------------------------------------------------------------
FN = [20, 40]
strata = [np.flatnonzero(f == h) for h in range(4)]
Nh = [len(s) for s in strata]
assert Nh == [34, 35, 41, 40]


def allocate(n):
    """Proportional allocation by largest remainder."""
    q = [Fr(n * N_, NPOP) for N_ in Nh]
    base = [math.floor(x) for x in q]
    left = n - sum(base)
    order = sorted(range(4), key=lambda h: (-(q[h] - base[h]), h))
    for h in order[:left]:
        base[h] += 1
    return base


def finite(n, rng, reps=REPS):
    theta = float(M1['EY'])
    fpc = 1 - n / NPOP
    U = rng.random((reps, NPOP))
    idx = np.argsort(U, axis=1)[:, :n]
    ys, fs = y[idx].astype(float), f[idx].astype(float)
    out = {}
    m = ys.mean(1)
    out['classical'] = (m, Z * np.sqrt(fpc * ys.var(1, ddof=1) / n))
    e = ys - fs
    m = float(f.mean()) + e.mean(1)
    out['PPI'] = (m, Z * np.sqrt(fpc * e.var(1, ddof=1) / n))
    sf2 = fs.var(1, ddof=1)
    syf = ((ys - ys.mean(1, keepdims=True)) * (fs - fs.mean(1, keepdims=True))).sum(1) / (n - 1)
    b = np.where(sf2 > 0, syf / np.where(sf2 > 0, sf2, 1), 0.0)
    m = ys.mean(1) + b * (float(f.mean()) - fs.mean(1))
    d = ys - b[:, None] * fs
    out['PPI++'] = (m, Z * np.sqrt(fpc * d.var(1, ddof=1) / n))
    # stratified by the judge's grade: a simple random sample of n_h within stratum h
    nh = allocate(n)
    m = np.zeros(reps); v = np.zeros(reps)
    for h in range(4):
        U = rng.random((reps, Nh[h]))
        ii = strata[h][np.argsort(U, axis=1)[:, :nh[h]]]
        yh = y[ii].astype(float)
        w = Nh[h] / NPOP
        m += w * yh.mean(1)
        v += w * w * (1 - nh[h] / Nh[h]) * yh.var(1, ddof=1) / nh[h]
    out['stratified'] = (m, Z * np.sqrt(v))
    res = {}
    for k, (m, h) in out.items():
        cover = int(np.count_nonzero((m - h <= theta) & (theta <= m + h)))
        res[k] = (Fr(cover, reps), float(np.mean(2 * h)), float(np.std(m)))
    return res


FMETH = ['classical', 'PPI', 'PPI++', 'stratified']
fin = {}
for k in range(RUNS):
    rng = np.random.default_rng(SEED + 1000 + k)
    for n in FN:
        for meth, val in finite(n, rng).items():
            fin.setdefault((n, meth), []).append(val)
FIN = {}
for key, vals in fin.items():
    FIN[key] = tuple(median_iqr([Fr(v[i]) for v in vals]) for i in range(3))


def exact_se(n, meth):
    fpc = 1 - Fr(n, NPOP)
    if meth == 'classical':
        return math.sqrt(float(fpc * S2y / n))
    if meth == 'PPI':
        return math.sqrt(float(fpc * S2e / n))
    if meth == 'stratified':
        nh = allocate(n)
        tot = Fr(0)
        for h in range(4):
            Sh = S2(y[strata[h]])
            tot += Fr(Nh[h], NPOP) ** 2 * (1 - Fr(nh[h], Nh[h])) * Sh / nh[h]
        return math.sqrt(float(tot))
    return None


print('4. finite population (median coverage [IQR], median width, median SD of estimates; exact SE)')
for n in FN:
    print('  allocation', allocate(n))
    for meth in FMETH:
        (c, c1, c3), (w, w1, w3), (sd, s1, s3) = FIN[(n, meth)]
        print(f'  n={n} {meth:10s} cover {float(c):.3f} [{float(c1):.3f}, {float(c3):.3f}] width {float(w):.3f} '
              f'[{float(w1):.3f}, {float(w3):.3f}] sd {float(sd):.4f} exact SE {exact_se(n, meth)}')
# within-stratum variances (exact) and E Var(Y | f) against Var(Y - lambda f)
Sh = [S2(y[s]) for s in strata]
print('  strata means of Y', [float(Fr(int(y[s].sum()), len(s))) for s in strata], 'S_h^2', [float(x) for x in Sh])
EvarYf = sum(Fr(Nh[h], NPOP) * Fr(int(np.sum((y[strata[h]] * Nh[h] - y[strata[h]].sum()) ** 2)), Nh[h] ** 3)
             for h in range(4))   # E Var(Y | f) under P (divisor N_h)
print('  E Var(Y|f) =', float(EvarYf), ' Var(Y - f) =', float(M1['ve']), ' min_lambda Var(Y - lambda f) =',
      float(M1['vY'] - M1['c'] ** 2 / M1['vf']))

# ---- 5. extra quantities for the text ------------------------------------------------------------------------------
print('5. extras')
# imputation: normal approximation to its coverage at N = 1,199
se_imp = math.sqrt(float(M1['vf']) / NUN)
shift = float(M1['Delta']) / se_imp
cov_imp = NormalDist().cdf(Z - abs(shift)) - NormalDist().cdf(-Z - abs(shift))
print(f'  imputation: SE {se_imp:.5f}, bias/SE {shift:.3f}, normal coverage {cov_imp:.4f}')
# thresholds for PPI to beat classical
for name, M in (('site', M1), ('weak', M2)):
    for n in (25,):
        r = Fr(n, NUN)
        print(f'  {name}: rho {M["rho"]:.4f} threshold (n={n}) {threshold(M, r):.4f} '
              f'sd ratio {math.sqrt(float(M["vf"] / M["vY"])):.4f}')
# labels needed for a half-width h at N = 1,199 (and N infinite)
H = Fr(1, 5)
target = (float(H) / Z) ** 2       # the variance a half-width of 0.2 allows


def n_needed(M, kind):
    # smallest integer n with variance <= target; at N = NUN
    for n in range(2, 5000):
        a = avar(M, n)
        v = float(a[kind]) / n
        if v <= target:
            return n
    raise RuntimeError


need = {k: n_needed(M1, k) for k in ('cls', 'ppi', 'opt')}
need_inf = {'cls': float(M1['vY']) / target, 'ppi': float(M1['ve']) / target,
            'opt': float(M1['vY'] - M1['c'] ** 2 / M1['vf']) / target}
print('  labels for half-width 0.2 at N = 1,199:', need, ' with N infinite (real):', need_inf)
# the variance ratio at n = 25 and the label equivalent
a25 = avar(M1, 25)
print(f'  n = 25: PPI variance ratio {float(a25["ppi"] / a25["cls"]):.4f}; classical labels equivalent '
      f'{25 * float(a25["cls"] / a25["ppi"]):.1f}; PPI++ ratio {float(a25["opt"] / a25["cls"]):.4f}')
print(f'  ratio sigma_e^2 / sigma_Y^2 = {float(M1["ve"] / M1["vY"]):.4f}; 1 - rho^2 = {1 - M1["rho"] ** 2:.4f}')
# AIPW weight 1/(1 + r) at n = 25
print(f'  1/(1 + r) at n = 25: {1 / (1 + 25 / NUN):.4f}')
# the pool: the 150 pairs are not a random sample
print(f'  skim mean over the 1,199 pairs {float(mean_skim_all):.4f}; on the 150 pairs {float(M1["Ef"]):.4f}')

# a six-pair population: every sample of two
pop_y = [0, 1, 1, 2, 3, 3]
pop_f = [0, 0, 1, 1, 2, 3]
from itertools import combinations  # noqa: E402
thetas = Fr(sum(pop_y), 6)
fbar = Fr(sum(pop_f), 6)
dif, cls = [], []
for s in combinations(range(6), 2):
    cls.append(Fr(sum(pop_y[i] for i in s), 2))
    dif.append(fbar + Fr(sum(pop_y[i] - pop_f[i] for i in s), 2))
mean = lambda v: sum(v, Fr(0)) / len(v)
var = lambda v: mean([(x - mean(v)) ** 2 for x in v])
assert len(dif) == 15 and mean(dif) == thetas and mean(cls) == thetas
Se2 = S2(np.array(pop_y) - np.array(pop_f)); Sy2 = S2(np.array(pop_y))
assert var(dif) == (1 - Fr(2, 6)) * Se2 / 2 and var(cls) == (1 - Fr(2, 6)) * Sy2 / 2
print(f'  six pairs: theta {thetas}, fbar {fbar}, S_e^2 {Se2}, S_y^2 {Sy2}, Var dif {var(dif)}, Var cls {var(cls)}')
print('  difference estimates over the 15 samples:', sorted(dif))

# ---- 6. the tables of the page, built here and checked row by row ------------------------------------------------
from pagecheck import fmt  # noqa: E402
DASH = '–'


def ci(t):
    m, lo, hi = t
    return f'{fmt(m, 3)} ({fmt(lo, 3)}{DASH}{fmt(hi, 3)})'


TABLES = []
for name in ('site', 'weak'):
    rows_c = ['| $n$ | Classical | PPI | PPI++ |', '|---|---|---|---|']
    rows_w = ['| $n$ | Classical | PPI | PPI++ |', '|---|---|---|---|']
    for n in NS:
        a = avar(M1 if name == 'site' else M2, n)
        rows_c.append(f'| {n} | ' + ' | '.join(ci(SIM[(name, n, m)][0]) for m in ('classical', 'PPI', 'PPI++')) + ' |')
        cells = []
        for m, kk in (('classical', 'cls'), ('PPI', 'ppi'), ('PPI++', 'opt')):
            cells.append(f'{fmt(SIM[(name, n, m)][1][0], 3)} ({fmt(width(a[kk], n), 3)})')
        rows_w.append(f'| {n} | ' + ' | '.join(cells) + ' |')
    TABLES.append((name, rows_c, rows_w))
fin_rows = ['| $n$ | Estimator | Coverage | Width | SD of estimates | Exact SE |', '|---|---|---|---|---|---|']
for n in FN:
    for meth in FMETH:
        c, w, sd = FIN[(n, meth)]
        se = exact_se(n, meth)
        label = {'classical': 'Classical', 'PPI': 'Difference (PPI)', 'PPI++': 'Regression (PPI++)',
                 'stratified': 'Stratified by judge grade'}[meth]
        fin_rows.append(f'| {n} | {label} | {ci(c)} | {fmt(w[0], 3)} | {fmt(sd[0], 4)} | '
                        f'{fmt(se, 4) if se is not None else "none"} |')
maxspan = max(float(SIM[k][1][2] - SIM[k][1][1]) for k in SIM)
print('6. tables (max IQR span of a simulated width:', round(maxspan, 4), ')')
for name, rc, rw in TABLES:
    print(name, 'coverage'); print('\n'.join(rc)); print(name, 'width'); print('\n'.join(rw))
print('finite'); print('\n'.join(fin_rows))

# ---- 7. binary labels (Problem 1) -----------------------------------------------------------------------------------------
yb, fb = (y >= 2).astype(int), (f >= 2).astype(int)
Mb = moments([[Fr(int(np.sum((yb == i) & (fb == j))), NPOP) if i < 2 and j < 2 else Fr(0) for j in range(4)]
              for i in range(4)])
assert Mb['EY'] == Fr(87, 150) and Mb['Ef'] == Fr(81, 150) and Mb['Delta'] == Fr(-6, 150)
up, down = int(np.sum((fb == 1) & (yb == 0))), int(np.sum((fb == 0) & (yb == 1)))
assert (up, down) == (9, 15)
rho_b = float(Mb['c']) / math.sqrt(float(Mb['vY'] * Mb['vf']))
# the graded judge label as predictor of the binary owner label
Pg = [[Fr(int(np.sum((yb == i) & (f == j))), NPOP) if i < 2 else Fr(0) for j in range(4)] for i in range(4)]
Mg = moments(Pg)
rho_g = float(Mg['c']) / math.sqrt(float(Mg['vY'] * Mg['vf']))
pk = [Fr(int(yb[strata[h]].sum()), Nh[h]) for h in range(4)]
EvarB = sum(Fr(Nh[h], NPOP) * pk[h] * (1 - pk[h]) for h in range(4))
print('7. binary', float(Mb['ve']), float(Mb['vY']), float(Mb['vf']), float(Mb['c']), rho_b,
      float(Mb['ve'] / Mb['vY']), 1 - rho_b ** 2, rho_g, 1 - rho_g ** 2, [float(x) for x in pk], float(EvarB / Mb['vY']))

# small-sample coverage range quoted in the open questions
small = [SIM[(nm, 10, m)][0][0] for nm in ('site', 'weak') for m in ('classical', 'PPI', 'PPI++')] + \
        [FIN[(20, m)][0][0] for m in FMETH]

# ---- 8. checks on the page ------------------------------------------------------------------------------------------------
if True:
    S = show
    S('pairs', 1199, 0, near='pooled')
    S('owner mean short', M1['EY'], 2, near="owner's is")
    S('judge mean', M1['Ef'], 2, near="judge's mean grade")
    page.text('table row 3', '| **3** | 0 | 1 | 12 | 37 | 50 |')
    page.text('table row 2', '| **2** | 2 | 12 | 20 | 3 | 37 |')
    page.text('table total', '| **Total** | 34 | 35 | 41 | 40 | 150 |')
    S('theta', M1['EY'], 4, near='256/150')
    S('Delta', -M1['Delta'], 4, near='19/150')
    above = int(np.sum(f > y)); below = int(np.sum(f < y)); two = int(np.sum(np.abs(f - y) == 2))
    page.text('above/below', f'{above} pairs sit above the diagonal of the table (judge higher) and {below} below it')
    page.text('two apart', f'{two} of the {below} differ by two grades')
    S('skim pool mean', mean_skim_all, 2, near='1,199 pairs is')
    page.text('ranks', "ranks 1, 2, 3, 6, 10 and 18 of the `baseline` ranker (the live search at the time) for 25 of "
                       "the 60 topical queries")
    page.text('pool size', f'held {len(ranks):,} query–page pairs')
    page.text('graded', f'graded {len(skim_all):,} of the {len(ranks):,} pairs pooled at the time')
    for lab, key, pl in (('vY', 'vY', 4), ('vf', 'vf', 4), ('c', 'c', 4), ('ve', 've', 4)):
        S('table ' + lab, M1[key], pl, section='The running example: two judges of the same 150 pairs')
    S('rho', M1['rho'], 3, near='$\\rho$ |')
    a25 = avar(M1, 25)
    S('classical width 25', width(a25['cls'], 25), 3, near='expected width')
    S('imp se', se_imp, 4, near='standard error is')
    S('imp shift', abs(shift), 2, near='standard errors')
    S('imp normal cov', cov_imp, 3, near='normal approximation gives')
    ci25 = SIM[('site', 25, 'imputation')]
    page.text('imp sim', f'median {fmt(ci25[0][0], 3)} of 2,000 replications (interquartile range over 30 runs '
                         f'{fmt(ci25[0][1], 3)} to {fmt(ci25[0][2], 3)}, at $n = 25$), with width {fmt(ci25[1][0], 3)}')
    imp_all = [SIM[(nm, n, 'imputation')][0][0] for nm in ('site', 'weak') for n in NS]
    assert all(Fr(1, 50) - Fr(5, 1000) <= v <= Fr(1, 50) + Fr(5, 1000) for v in imp_all)
    S('ratio 25', a25['ppi'] / a25['cls'], 4, near='The ratio is')
    S('equiv', 25 * a25['cls'] / a25['ppi'], 1, near='owner grades used alone')
    for nm, rc, rw in TABLES:
        for rr in rc[2:] + rw[2:]:
            page.text(f'{nm} row', rr)
    for rr in fin_rows[2:]:
        page.text('finite row', rr)
    S('max span', Fr(14, 1000), 3, near='interquartile range spanned')
    assert maxspan <= 0.014
    ratios = [SIM[('site', n, 'PPI')][1][0] / SIM[('site', n, 'classical')][1][0] for n in NS]
    print('  width ratios', [float(x) for x in ratios])
    assert fmt(min(ratios), 2) == '0.52' and fmt(max(ratios), 2) == '0.60'
    S('thr', threshold(M1, Fr(25, NUN)), 3, near='the threshold is')
    S('sd ratio', math.sqrt(float(M1['vf'] / M1['vY'])), 4, near='(0.9776)')
    S('ve/vY', M1['ve'] / M1['vY'], 4, near='as $N$ grows')
    S('worth', 1 / (M1['ve'] / M1['vY']), 1, near='each owner grade is worth')
    S('weak c', M2['c'], 4, near='half as large'); S('weak rho', M2['rho'], 3, near='its correlation is')
    a25w = avar(M2, 25)
    S('weak ratio', a25w['ppi'] / a25w['cls'], 4, near='variance ratio at $n = 25$ is')
    S('aipw', 1 / (1 + Fr(25, NUN)), 4, near='that weight is')
    S('lam site', a25['lam'], 4, near='$\\lambda^*$ is'); S('opt ratio', a25['opt'] / a25['cls'], 4, near='falls from')
    S('1-rho2', 1 - M1['rho'] ** 2, 4, near='limiting ratio is')
    S('lam weak', a25w['lam'], 4, near='the gain is the whole point')
    S('opt weak', a25w['opt'] / a25w['cls'], 4, near='instead of PPI')
    S('ppp weak 25', SIM[('weak', 25, 'PPI++')][1][0], 3, near='against 0.886')
    S('cls weak 25', SIM[('weak', 25, 'classical')][1][0], 3, near='narrower than the classical one at every')
    S('ppp weak cov', SIM[('weak', 25, 'PPI++')][0][0], 3, near='coverage is a little lower')
    sp = [max(SIM[(nm, 100, m)][0][0] for m in ('classical', 'PPI', 'PPI++')) -
          min(SIM[(nm, 100, m)][0][0] for m in ('classical', 'PPI', 'PPI++')) for nm in ('weak',)]
    assert sp[0] <= Fr(3, 1000)
    S('se20 dif', exact_se(20, 'PPI'), 4, near='difference estimator\'s standard error')
    S('se40 cls', exact_se(40, 'classical'), 4, near='classical one with 40')
    for h, v in enumerate([Fr(int(y[s].sum()), len(s)) for s in strata]):
        S(f'stratum mean {h}', v, 3, near='within the judge\'s grades 0, 1, 2 and 3')
    S('EVar', EvarYf, 4, near='gains little over PPI++'); S('minvar', M1['vY'] - M1['c'] ** 2 / M1['vf'], 4, near='gains little')
    page.text('alloc', f'allocations {", ".join(map(str, allocate(20)))} for $n = 20$ and {", ".join(map(str, allocate(40)))} for $n = 40$')
    S('str se 20', exact_se(20, 'stratified'), 4, near='smallest exact standard errors')
    S('str se 40', exact_se(40, 'stratified'), 4, near='smallest exact standard errors')
    # Problem 1
    sec = 'Worked problems'
    page.text('p1 counts', f'calls $37 + 50 = {int(yb.sum())}$ pairs relevant (share {fmt(Mb["EY"], 2)}) and the judge '
                           f'$41 + 40 = {int(fb.sum())}$ (share {fmt(Mb["Ef"], 2)})')
    page.text('p1 err', f'$-1$ on the {down} pairs'); page.text('p1 err2', f'$+1$ on the {up} pairs')
    S('p1 ve', Mb['ve'], 4, section=sec); S('p1 vY', Mb['vY'], 4, section=sec); S('p1 vf', Mb['vf'], 4, section=sec)
    S('p1 c', Mb['c'], 4, section=sec); S('p1 rho', rho_b, 3, section=sec)
    S('p1 ratio', Mb['ve'] / Mb['vY'], 3, section=sec); S('p1 1-rho2', 1 - rho_b ** 2, 3, section=sec)
    S('p1 worth', Mb['vY'] / Mb['ve'], 1, near='about $1/0.650')
    S('p1 rho g', rho_g, 3, section=sec); S('p1 ratio g', 1 - rho_g ** 2, 3, section=sec)
    for h in range(4):
        page.text(f'p1 pk{h}', fmt(pk[h], 3) if h < 3 else '1')
    S('p1 strat', EvarB / Mb['vY'], 3, section=sec)
    # Problem 2
    S('p2 cls', need_inf['cls'], 1, section=sec); S('p2 ppi inf', need_inf['ppi'], 1, section=sec)
    S('p2 opt inf', need_inf['opt'], 1, section=sec)
    page.text('p2 n', f'so {need["cls"]}'); S('p2 ppi', need['ppi'], 0, near='smallest whole $n$ is')
    S('p2 opt', need['opt'], 0, near='smallest whole $n$ is')
    assert abs(float(M1['vf']) / NUN / target - 0.1) < 0.01
    S('p2 saved', need['cls'] - need['ppi'], 0, near='saves about')
    # Problem 3
    S('p3 thr', threshold(M2, Fr(25, NUN)), 3, section=sec)
    S('p3 rho', M2['rho'], 4, section=sec)
    c20 = FIN[(20, 'PPI++')]
    S('reg se from width', c20[1][0] / (2 * Z), 3, near='corresponds to a standard error of')
    S('reg sd', c20[2][0], 4, near='a spread of')
    # open questions
    page.text('small range', f'between {fmt(min(small), 3)} and {fmt(max(small), 3)} (medians)')

# ---- 9. damage from lost escapes: a LaTeX command whose backslash was eaten, or a control character --------------
import re  # noqa: E402
_body = (LIB_PATH).read_text(encoding='utf-8') if LIB_PATH.exists() else ''
_bad = re.findall(r'(?<![\\A-Za-z])(ho\^|ho =|rac\{|athrm\{|peratorname|ilde [A-Za-z]|ambda|igma_|heta|qrt\{|xrightarrow)', _body)
_ctrl = [c for c in _body if ord(c) < 32 and c != chr(10)]
print('9. escape damage:', _bad[:5], ' control characters:', len(_ctrl))
assert not _bad and not _ctrl

page.done()
