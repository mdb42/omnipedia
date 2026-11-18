"""Numbers for the library article normal-sampling-theory (Statistics / Probability Theory).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 1 minute.

Data
- The worked sample of the course page one-way-anova: 10 adults from each of four NHANES age groups
  (seed 1), read from tools/experiments/applied-statistics/data/one-way-anova.json ('worked'), with the
  four age-group populations ('pops').
- Student's ten sleep differences (statdata.sleep_differences).
- NHANES 2017-2018 systolic blood pressure (statdata.nhanes_sbp, 5,247 adults) and high-sensitivity
  C-reactive protein (HSCRP_J, registered exactly as central-limit-theorem.py registers it; 5,146 adults).

What is computed
1. The three projections of the one-way layout (grand mean, between groups, within groups): symmetry,
   idempotence, mutual orthogonality, ranks, and the quadratic forms of the worked sample; Cochran's
   theorem checked through the spectral decomposition.
2. The F distribution: the derived density against scipy, the mean and variance, the reciprocal rule,
   the beta form (eta squared), t squared, and the chi-squared limit.
3. The noncentral chi-squared distribution: the Poisson mixture against scipy's density and tail, its mean
   and variance; the power of the F test of the worked design from the mixture, against scipy's
   noncentral F and against a simulation (30 seeds 15,000,000 + seed, 10,000 sets of four normal samples).
4. What depends on normality: Cov(mean, s^2) = mu_3/n and Var(s^2) = (mu_4 - (n-3)/(n-1) sigma^4)/n,
   checked exactly on a three-point population by enumeration; the correlation of the mean and the
   variance in samples of 10 from a normal population, the blood pressures and C-reactive protein
   (30 seeds 14,000,000 + 1,000 * population + seed, 10,000 samples each, with replacement).
5. Worked problems.

Every number typed on the page is recomputed here and asserted by chk, which also asserts that the
string appears on the page.

Run: python tools/experiments/statistics/normal-sampling-theory.py
"""
import itertools
import json
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
APPLIED = HERE.parent / 'applied-statistics'
sys.path.insert(0, str(APPLIED))
import statdata as sd  # noqa: E402
from pagecheck import plain as pc_fmt  # noqa: E402  (half up from the exact value; a float as its repr)

SLUG = 'normal-sampling-theory'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing, shown_all = [], []
SEEDS, REPS = range(30), 10_000


def half_up(value, places):
    assert isinstance(value, Fr) and value >= 0
    k = math.floor(value * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    return f'{whole:,}.{part:0{places}d}' if places else f'{whole:,}'


def chk(value, shown):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page shows it."""
    plain = shown.replace(',', '')
    places = len(plain.split('.')[1]) if '.' in plain else 0
    got = half_up(value, places) if isinstance(value, Fr) else pc_fmt(value, places)   # pagecheck's rule
    if os.environ.get('DISCOVER') and got != shown:  # drafting aid: list the values instead of stopping
        print('   DIFFERS: computed', got, 'typed', shown)
        return
    assert got == shown, (got, shown)
    shown_all.append(shown)
    if shown not in text and shown.replace(',', '{,}') not in text:   # 1{,}000 inside math
        missing.append(shown)


def exact_q(counts, reps):
    c = sorted(int(v) for v in counts)

    def q(qq):
        pos = Fr(len(c) - 1) * qq
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return (Fr(c[lo]) + (pos - lo) * (c[hi] - c[lo])) / reps

    return q(Fr(1, 2)), q(Fr(1, 4)), q(Fr(3, 4))


# ---- 1. the projections of the one-way layout ---------------------------------------------------
saved = json.loads((APPLIED / 'data' / 'one-way-anova.json').read_text(encoding='utf-8'))
groups = [np.array(g) for g in saved['worked']]
pops = [np.array(p) for p in saved['pops']]
assert [len(g) for g in groups] == [10, 10, 10, 10] and [len(p) for p in pops] == [986, 1132, 1206, 1923]
x = np.concatenate(groups)
n, k = len(x), len(groups)
J = np.ones((n, n))
P0 = J / n
G = np.zeros((n, n))
start = 0
for g in groups:
    G[start:start + len(g), start:start + len(g)] = 1.0 / len(g)
    start += len(g)
PB, PW = G - P0, np.eye(n) - G
for name, P, r in (('P0', P0, 1), ('PB', PB, k - 1), ('PW', PW, n - k)):
    assert np.abs(P - P.T).max() < 1e-14 and np.abs(P @ P - P).max() < 1e-13
    assert abs(np.trace(P) - r) < 1e-12 and np.linalg.matrix_rank(P) == r
for A, B in ((P0, PB), (P0, PW), (PB, PW)):
    assert np.abs(A @ B).max() < 1e-13
assert np.abs(P0 + PB + PW - np.eye(n)).max() < 1e-14
q0, qb, qw = float(x @ P0 @ x), float(x @ PB @ x), float(x @ PW @ x)
print('quadratic forms:', q0, qb, qw, 'sum', q0 + qb + qw, 'x.x', float(x @ x))
assert abs(q0 + qb + qw - float(x @ x)) < 1e-6
chk(float(x.mean()), '116.350')
chk(q0, '541,492.90')
chk(qb, '2,850.01')
chk(qw, '5,983.09')
chk(float(x @ x), '550,326.00')
chk(qb + qw, '8,833.10')
Fobs = (qb / (k - 1)) / (qw / (n - k))
chk(Fobs, '5.716')
chk(qb / (k - 1), '950.00')
chk(qw / (n - k), '166.20')
assert abs(Fobs - saved['worked_F']) < 1e-9
# Cochran: spectral pieces U_i D_i U_i' of the three matrices; stacked U is orthogonal and every D is I
Us, Ds = [], []
for P in (P0, PB, PW):
    val, vec = np.linalg.eigh(P)
    keep = np.abs(val) > 1e-9
    Us.append(vec[:, keep])
    Ds.append(val[keep])
U = np.hstack(Us)
assert U.shape == (n, n) and np.abs(U.T @ U - np.eye(n)).max() < 1e-12 and np.abs(np.concatenate(Ds) - 1).max() < 1e-12

# ---- 2. the F distribution --------------------------------------------------------------------
def f_pdf(xx, d1, d2):
    """The density derived on the page."""
    lg = math.lgamma((d1 + d2) / 2) - math.lgamma(d1 / 2) - math.lgamma(d2 / 2)
    return math.exp(lg + (d1 / 2) * math.log(d1 / d2) + (d1 / 2 - 1) * math.log(xx)
                    - ((d1 + d2) / 2) * math.log1p(d1 * xx / d2))


for d1, d2 in ((3, 36), (1, 9), (9, 29), (36, 3)):
    for xx in (0.2, 1.0, 2.8663, 7.5):
        assert abs(f_pdf(xx, d1, d2) - stats.f.pdf(xx, d1, d2)) < 1e-12
d1, d2 = 3, 36
mean_f = Fr(d2, d2 - 2)
var_f = Fr(2 * d2 ** 2 * (d1 + d2 - 2), d1 * (d2 - 2) ** 2 * (d2 - 4))
m_s, v_s = stats.f.stats(d1, d2, moments='mv')
assert abs(float(mean_f) - m_s) < 1e-12 and abs(float(var_f) - v_s) < 1e-12
chk(mean_f, '1.0588')
chk(var_f, '0.8642')
chk(math.sqrt(var_f), '0.9296')
assert 2 * d2 ** 2 * (d1 + d2 - 2) == 95904 and d1 * (d2 - 2) ** 2 * (d2 - 4) == 110976
chk(95904, '95,904')
chk(110976, '110,976')
crit = sd.f(0.95, 3, 36)
chk(crit, '2.8663')
p_obs = 1 - sd.f_cdf(Fobs, 3, 36)
chk(p_obs, '0.0026')
chk(f_pdf(1.0, 3, 36), '0.4442')
# reciprocal rule
lo5 = sd.f(0.05, 3, 36)
up_rev = sd.f(0.95, 36, 3)
assert abs(lo5 - 1 / up_rev) < 1e-9
chk(up_rev, '8.6018')
chk(lo5, '0.1163')
# beta form
eta2 = qb / (qb + qw)
chk(eta2, '0.3227')
p_beta = 1 - sd.betainc(1.5, 18.0, eta2)
assert abs(p_beta - p_obs) < 1e-12
chk(p_beta, '0.0026')
chk(1.5 / (1.5 + 18), '0.0769')
beta_crit = 3 * crit / (36 + 3 * crit)
chk(beta_crit, '0.1928')
# t squared and the chi-squared limit
t36 = sd.t(0.975, 36)
chk(t36, '2.0281')
chk(t36 ** 2, '4.1132')
assert abs(t36 ** 2 - sd.f(0.95, 1, 36)) < 1e-8
chi3 = stats.chi2.ppf(0.95, 3)
chk(chi3, '7.815')
for dd, s in {36: '8.599', 360: '7.889', 3600: '7.822'}.items():
    chk(3 * sd.f(0.95, 3, dd), s)

# ---- 3. noncentral distributions --------------------------------------------------------------
mus = np.array([p.mean() for p in pops])
sig2 = float(np.mean([p.var() for p in pops]))
mubar = float(mus.mean())                      # equal group sizes: the plain average
lam = 10 * float(((mus - mubar) ** 2).sum()) / sig2
chk(sig2, '290.94')
chk(10 * float(((mus - mubar) ** 2).sum()) / 3, '1,074.96')
chk(lam, '11.084')
chk(lam / 2, '5.542')


def weights(lam_, jmax=400):
    return np.array([math.exp(-lam_ / 2 + j * math.log(lam_ / 2) - math.lgamma(j + 1)) for j in range(jmax)])


w = weights(lam)
assert abs(w.sum() - 1) < 1e-12
for xx in (1.0, 7.815, 20.0):
    mix = sum(w[j] * stats.chi2.pdf(xx, 3 + 2 * j) for j in range(len(w)))
    assert abs(mix - stats.ncx2.pdf(xx, 3, lam)) < 1e-12
tails = np.array([1 - sd.chi2_cdf(chi3, 3 + 2 * j) for j in range(len(w))])
power_chi = float(np.dot(w, tails))
assert abs(power_chi - stats.ncx2.sf(chi3, 3, lam)) < 1e-10
chk(power_chi, '0.8072')
print('noncentral chi-squared: j, weight, tail, partial sum')
partial = np.cumsum(w * tails)
rows = {0: ('0.0039', '0.0500', '0.0002'), 1: ('0.0217', '0.1667', '0.0038'), 2: ('0.0602', '0.3492', '0.0248'),
        3: ('0.1112', '0.5529', '0.0863'), 4: ('0.1540', '0.7298', '0.1987'), 5: ('0.1707', '0.8555', '0.3447'), 10: ('0.0295', '0.9986', '0.7807'),
        20: ('0.0000', '1.0000', '0.8072')}
for j, strs in rows.items():
    print(j, f'{w[j]:.4f} {tails[j]:.4f} {partial[j]:.4f}')
    for v, s in zip((w[j], tails[j], partial[j]), strs):
        chk(v, s)
chk(3 + lam, '14.084')
chk(2 * 3 + 4 * lam, '50.337')
m_s, v_s = stats.ncx2.stats(3, lam, moments='mv')
assert abs(m_s - (3 + lam)) < 1e-9 and abs(v_s - (6 + 4 * lam)) < 1e-9
# the F test of the worked design: sigma unknown
tails_f = np.array([1 - sd.f_cdf(3 * crit / (3 + 2 * j), 3 + 2 * j, 36) for j in range(len(w))])
power_f = float(np.dot(w, tails_f))
assert abs(power_f - stats.ncf.sf(crit, 3, 36, lam)) < 1e-9
chk(power_f, '0.7583')
chk(power_chi - power_f, '0.05')
assert abs(3 * crit / chi3 - 1.10) < 0.005          # 'raises the critical value by a tenth'
counts = []
sigma = math.sqrt(sig2)
for seed in SEEDS:
    rng = np.random.default_rng(15_000_000 + seed)
    data = mus[None, :, None] + sigma * rng.standard_normal((REPS, 4, 10))
    gm = data.mean(axis=2)
    ssb = 10 * ((gm - gm.mean(axis=1, keepdims=True)) ** 2).sum(axis=1)
    ssw = ((data - gm[:, :, None]) ** 2).sum(axis=(1, 2))
    counts.append(int(((ssb / 3) / (ssw / 36) > crit).sum()))
med, q1, q3 = exact_q(counts, REPS)
print('simulated power of the F test: median, IQR', float(med), float(q1), float(q3))
chk(med, '0.7594')
chk(q1, '0.7561')
chk(q3, '0.7612')

# ---- 4. what depends on normality --------------------------------------------------------------
# exact check of the two moment formulas on the population {0, 1, 3}, samples of 3 with replacement
pop3 = [Fr(0), Fr(1), Fr(3)]
m1 = sum(pop3) / 3
s2p = sum((v - m1) ** 2 for v in pop3) / 3
m3 = sum((v - m1) ** 3 for v in pop3) / 3
m4 = sum((v - m1) ** 4 for v in pop3) / 3
nn = 3
means, variances = [], []
for sample in itertools.product(pop3, repeat=nn):
    mb = sum(sample) / nn
    means.append(mb)
    variances.append(sum((v - mb) ** 2 for v in sample) / (nn - 1))
N3 = len(means)
e_m, e_v = sum(means) / N3, sum(variances) / N3
cov = sum(a * b for a, b in zip(means, variances)) / N3 - e_m * e_v
var_v = sum(b * b for b in variances) / N3 - e_v ** 2
assert e_v == s2p and cov == m3 / nn and var_v == (m4 - Fr(nn - 3, nn - 1) * s2p ** 2) / nn
print('three-point population: sigma^2', s2p, 'mu3', m3, 'mu4', m4, 'Cov', cov, 'Var(s^2)', var_v)
chk(s2p, '1.5556')
chk(m3, '0.7407')
chk(m4, '3.6296')
chk(cov, '0.2469')
chk(var_v, '1.2099')

sbp, _ = sd.nhanes_sbp()
sd.NHANES['HSCRP_J.xpt'] = (
    'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/HSCRP_J.xpt',
    '19109fab0661ba23352bdf17dd9828bbd5dd8be34759888a2a64d9e33397bfe6')
demo = sd.read_xpt('DEMO_J.xpt')
crp_t = sd.read_xpt('HSCRP_J.xpt').merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
crp = crp_t[(crp_t.RIDAGEYR >= 18) & crp_t.LBXHSCRP.notna()].LBXHSCRP.to_numpy()
assert len(sbp) == 5247 and len(crp) == 5146


def shape(p):
    d = p - p.mean()
    s2 = float((d ** 2).mean())
    return float((d ** 3).mean()) / s2 ** 1.5, float((d ** 4).mean()) / s2 ** 2


def corr_formula(gamma, kappa, n_):
    return gamma / math.sqrt(kappa - (n_ - 3) / (n_ - 1))


n10 = 10
print('correlation of the sample mean and variance, n = 10: formula, simulated median and IQR')
expect = {'normal': ('0.000', '0.000', '-0.008', '0.007'), 'sbp': ('0.525', '0.524', '0.519', '0.531'),
          'crp': ('0.790', '0.790', '0.786', '0.796')}
for idx, (name, strs) in enumerate(expect.items()):
    if name == 'normal':
        gamma, kappa = 0.0, 3.0
    else:
        gamma, kappa = shape(sbp if name == 'sbp' else crp)
    cs = []
    for seed in SEEDS:
        rng = np.random.default_rng(14_000_000 + 1000 * idx + seed)
        if name == 'normal':
            smp = 126.36 + 20.125 * rng.standard_normal((REPS, n10))
        else:
            p = sbp if name == 'sbp' else crp
            smp = p[rng.integers(0, len(p), size=(REPS, n10))]
        cs.append(float(np.corrcoef(smp.mean(axis=1), smp.var(axis=1, ddof=1))[0, 1]))
    med_, a_, b_ = np.percentile(cs, [50, 25, 75])
    f_ = corr_formula(gamma, kappa, n10)
    print(name, f'gamma {gamma:.3f} kappa {kappa:.3f} formula {f_:.3f} median {med_:.3f} IQR {a_:.3f} {b_:.3f}')
    for v, s in zip((f_, med_, a_, b_), strs):
        chk(abs(v) if s == '0.000' else v, s)
    if name == 'sbp':
        chk(gamma, '1.038')
        chk(kappa, '4.680')
        chk(2 * sd.N01.cdf(1.959963984540054 / math.sqrt((kappa - 1) / 2)) - 1, '0.852')   # quoted from delta-method
        chk(gamma / math.sqrt(kappa - 1), '0.541')
    if name == 'crp':
        chk(gamma, '7.892')
        chk(kappa, '100.5')

rng = np.random.default_rng(14_999_999)
fig_n = 126.36 + 20.125 * rng.standard_normal((1500, n10))
fig_c = crp[rng.integers(0, len(crp), size=(1500, n10))]
DATA = HERE / 'data'
DATA.mkdir(exist_ok=True)
(DATA / f'{SLUG}.json').write_text(json.dumps({
    'normal_mean': np.round(fig_n.mean(axis=1), 3).tolist(), 'normal_sd': np.round(fig_n.std(axis=1, ddof=1), 3).tolist(),
    'crp_mean': np.round(fig_c.mean(axis=1), 4).tolist(), 'crp_sd': np.round(fig_c.std(axis=1, ddof=1), 4).tolist(),
}), encoding='utf-8')
print('wrote', DATA / f'{SLUG}.json')

# ---- 5. worked problems -----------------------------------------------------------------------
print('\nWorked problems')
dz = sd.sleep_differences()
x4 = dz[:4]
assert list(x4) == [1.2, 2.4, 1.3, 1.3]
a1 = 4 * float(x4.mean()) ** 2
a2 = float(x4[0] + x4[1] - x4[2] - x4[3]) ** 2 / 4
a3 = float(x4[0] - x4[1]) ** 2 / 2 + float(x4[2] - x4[3]) ** 2 / 2
assert abs(a1 + a2 + a3 - float(x4 @ x4)) < 1e-12
chk(float(x4.mean()), '1.55')
chk(a1, '9.61')
chk(a2, '0.25')
chk(a3, '0.72')
chk(float(x4 @ x4), '10.58')
f12 = a2 / (a3 / 2)
chk(f12, '0.694')
chk(a3 / 2, '0.36')
chk(a2 + a3, '0.97')
chk(1 - sd.f_cdf(f12, 1, 2), '0.492')
# the same by matrices
c = np.array([1, 1, -1, -1]) / 2
A1, A2 = np.ones((4, 4)) / 4, np.outer(c, c)
A3 = np.eye(4) - A1 - A2
assert [np.linalg.matrix_rank(M) for M in (A1, A2, A3)] == [1, 1, 2]
assert abs(x4 @ A3 @ x4 - a3) < 1e-12 and np.abs(A3 @ A3 - A3).max() < 1e-14
chk(float(x4.var(ddof=1)), '0.3233')
chk((a2 + a3) / 3, '0.3233')

print('\nchecked', len(shown_all), 'values')
if missing:
    print('NOT ON THE PAGE:', missing)
assert not missing, missing
print('all asserts passed')
