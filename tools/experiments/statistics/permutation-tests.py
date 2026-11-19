"""Numbers for the library article permutation-tests (statistics collection, unit Resampling Methods).

System Python (NumPy, pandas for the NHANES loader in ../applied-statistics/statdata.py). Runs in
about four minutes, almost all of it Part 6.

Part 1: Darwin's fifteen maize differences (as quoted by Wilcoxon from Fisher, the course page
  sign-and-signed-rank-tests): the exact sign-flip test of the sum over all 2^15 patterns; the same
  test with the one-sample t statistic (identical counts); the signed-rank and sign tests recovered
  as sign-flip tests of ranks and of signs.
Part 2: Student's ten sleep differences: exact sign-flip test of the mean, and the 95% interval for
  a shift obtained by inverting it, against the t interval.
Part 3: the Monte Carlo p-value: the exact distribution of b under the null and the level of b/B.
Part 4: the course's Welch sample (10 NHANES adults aged 60+ and 30 aged 18-39, drawn with
  numpy default_rng(1) as in applied-statistics/two-sample-t-test.py): the permutation variance of
  the difference in means, the Welch standard error, and Monte Carlo permutation p-values for the
  difference in means, the pooled t (identical decisions) and Welch's t; 30 seeds x 99,999.
Part 5: a hand-sized two-sample case (the first 4 of the older and first 6 of the younger adults):
  all 210 splits enumerated; the permutation mean and variance formula checked exactly; Fisher's
  exact test as a permutation test of a 0/1 outcome.
Part 6: Type I error. NHANES populations aged 60+ and 18-39, the older shifted to the younger
  mean; designs (10 old, 30 young), (30 old, 10 young), (20, 20); per design 30 seeds x 1,000
  samples, each tested by 499 random permutations; median and IQR of the rejection rates at 0.05.
  The large-sample rate predicted for the unstudentized test from Chung and Romano (2013).

Run: python tools/experiments/statistics/permutation-tests.py
"""
import itertools
import math
import os
import sys
import time
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

T0 = time.time()
page = Page('permutation-tests', allow_missing='--draft' in sys.argv)


def chk(label, value, places, **kw):
    return page.show(label, value, places, **kw)


def signs(n):
    """All 2^n sign vectors as an int array (2^n, n)."""
    b = (np.arange(2 ** n)[:, None] >> np.arange(n)) & 1
    return 1 - 2 * b


# ---------------------------------------------------------------- Part 1: Darwin
print('=== Part 1: Darwin maize differences (eighths of an inch) ===')
maize = np.array([6, 8, 14, 16, 23, 24, 28, 29, 41, -48, 49, 56, 60, -67, 75])
n = len(maize)
S = signs(n)
sums = S @ np.abs(maize)
obs = int(maize.sum())
two = int((np.abs(sums) >= abs(obs)).sum())
one = int((sums >= obs).sum())
print(f'sum {obs}, mean {obs / n}, patterns {2 ** n}; one-sided count {one}, two-sided count {two}')
chk('maize sum', obs, 0, near='sum of the fifteen')
chk('maize patterns', 2 ** n, 0, thousands=True, near='sign patterns')
chk('maize one-sided count', one, 0, thousands=True, near='at least as large')
chk('maize one-sided p', Fr(one, 2 ** n), 4, near='one-sided')
chk('maize two-sided count', two, 0, thousands=True, near='in absolute value')
chk('maize two-sided p', Fr(two, 2 ** n), 4, near='two-sided')
# t statistic gives identical counts (Theorem 2)
sq = int((maize ** 2).sum())
tvals = (sums / n) / np.sqrt(np.maximum(sq - n * (sums / n) ** 2, 1e-300) / (n - 1) / n)
t_obs = (obs / n) / math.sqrt((sq - n * (obs / n) ** 2) / (n - 1) / n)
assert int((np.abs(tvals) >= abs(t_obs) - 1e-9).sum()) == two and int((tvals >= t_obs - 1e-9).sum()) == one
p_t = 2 * (1 - sd.t_cdf(abs(t_obs), n - 1))
print(f't = {t_obs:.3f}, t-test p = {p_t:.4f}')
chk('maize t', t_obs, 3, near='t =')
chk('maize t p', p_t, 4, near='-test gives')
# signed ranks: |d| all distinct
assert len(set(np.abs(maize))) == n
rk = np.argsort(np.argsort(np.abs(maize))) + 1
wplus = (S > 0) @ rk
w_obs = int(rk[maize > 0].sum())
wminus_obs = int(rk[maize < 0].sum())
small = np.minimum(wplus, n * (n + 1) // 2 - wplus)
p_sr = Fr(int((small <= min(w_obs, n * (n + 1) // 2 - w_obs)).sum()), 2 ** n)
print(f'signed rank: W- = {wminus_obs}, exact two-sided p = {float(p_sr):.4f}')
assert wminus_obs == 24
chk('maize signed rank p', p_sr, 4, near='smaller rank sum')
npos = (S > 0).sum(1)
k_obs = int((maize > 0).sum())
p_sign = Fr(int((np.maximum(npos, n - npos) >= max(k_obs, n - k_obs)).sum()), 2 ** n)
print(f'sign test: {k_obs} positive, p = {float(p_sign):.4f}')
chk('maize sign p', p_sign, 4, near='sign test')
# the observed statistic's rank, for the text: patterns strictly above and equal
print(f'patterns with sum > obs: {int((sums > obs).sum())}, equal: {int((sums == obs).sum())}')

# ---------------------------------------------------------------- Part 2: sleep
print('\n=== Part 2: sleep differences ===')
d = sd.sleep_differences()
d10 = np.rint(d * 10).astype(int)          # tenths of an hour, exact
S10 = signs(10)
s_all = S10 @ np.abs(d10)
o = int(d10.sum())
c2 = int((np.abs(s_all) >= abs(o)).sum())
print(f'differences {d.tolist()}, sum {o / 10}, mean {o / 100}; count |sum*| >= |sum| = {c2} of 1024')
chk('sleep mean', Fr(o, 100), 2, near='1.58')
chk('sleep count', c2, 0, near='of the 1,024')
chk('sleep perm p', Fr(c2, 1024), 4, near='sign-flip')
tt = (d.mean()) / (d.std(ddof=1) / math.sqrt(10))
print(f't = {tt:.3f}, p = {2 * (1 - sd.t_cdf(tt, 9)):.4f}')


def pval_shift(delta):
    """Two-sided exact sign-flip p-value for H0: differences symmetric about delta (delta in hours)."""
    e = d - delta
    st = S10 @ np.abs(e)
    return float(np.mean(np.abs(st) >= abs(e.sum()) - 1e-12))


grid = np.round(np.arange(0.0, 3.2, 0.001), 3)
pv = np.array([pval_shift(x) for x in grid])
inside = grid[pv > 0.05]
idx_in = np.nonzero(pv > 0.05)[0]
assert (np.diff(idx_in) == 1).all()           # the accepted set on the grid is one interval
wide = np.round(np.arange(-1.0, 4.0, 0.001), 3)
pw = np.array([pval_shift(v) for v in wide])
iw = np.nonzero(pw > 0.05)[0]
assert (np.diff(iw) == 1).all() and wide[iw].min() == inside.min() and wide[iw].max() == inside.max()
lo_g, hi_g = inside.min(), inside.max()


def edge(a, b, inside_at_a):
    for _ in range(60):
        m = (a + b) / 2
        if (pval_shift(m) > 0.05) == inside_at_a:
            a = m
        else:
            b = m
    return (a + b) / 2


lo = edge(lo_g, lo_g - 0.001, True)
hi = edge(hi_g, hi_g + 0.001, True)
tc = sd.t(0.975, 9)
se = d.std(ddof=1) / math.sqrt(10)
print(f'permutation interval [{lo:.4f}, {hi:.4f}] ; t interval [{d.mean() - tc * se:.4f}, {d.mean() + tc * se:.4f}]')
chk('perm CI lo', lo, 2, near='nverting')
chk('perm CI hi', hi, 2, near='nverting')
chk('t CI lo', d.mean() - tc * se, 2, near='interval, which assumes')
chk('t CI hi', d.mean() + tc * se, 2, near='interval, which assumes')
# Exact accepted set. The p-value can change only at means of subsets of the differences (see the page);
# evaluate it exactly, in integers, at every such breakpoint and at the midpoints between them.
SCALE = 10 * 2520                     # differences are in tenths; subset sizes 1..10 divide 2520
bps = set()
for mask in range(1, 1024):
    idxs = [i for i in range(10) if mask >> i & 1]
    bps.add(Fr(int(d10[idxs].sum()), 10 * len(idxs)))
bps = sorted(bps)
gaps = [b - a for a, b in zip(bps, bps[1:])]
print(f'{len(bps)} breakpoints from {bps[0]} to {bps[-1]}; smallest gap {float(min(gaps)):.5f}')
assert bps[0] == 0 and bps[-1] == Fr(46, 10)
assert min(gaps) > Fr(1, 1000)


def p_exact(delta):
    """Two-sided sign-flip p-value at a rational delta, in exact integer arithmetic."""
    sc = [v * SCALE * 4 for v in (Fr(int(t), 10) - delta for t in d10)]
    assert all(v.denominator == 1 for v in sc)
    e = np.array([int(v) for v in sc], dtype=np.int64)
    st = S10 @ np.abs(e)
    return Fr(int((np.abs(st) >= abs(int(e.sum()))).sum()), 1024)


pts = bps + [(a + b) / 2 for a, b in zip(bps, bps[1:])]
acc = sorted(t for t in pts if p_exact(t) > Fr(5, 100))
assert acc[0] == Fr(5, 6) and acc[-1] == Fr(37, 15)
assert all(p_exact(t) > Fr(5, 100) for t in pts if acc[0] <= t <= acc[-1])   # connected
assert p_exact(Fr(-1)) <= Fr(5, 100) and p_exact(Fr(5)) <= Fr(5, 100)   # constant beyond the extreme breakpoints
print(f'exact accepted set [{acc[0]}, {acc[-1]}]')
page.text('exact lo', '5/6', near='exact accepted set')
page.text('exact hi', '37/15', near='exact accepted set')
chk('min gap', min(gaps), 4, near='apart')
chk('n breakpoints', len(bps), 0, near='distinct subset means')

# ---------------------------------------------------------------- Part 3: Monte Carlo p-value
print('\n=== Part 3: level of b/B ===')
for B, a in ((1000, Fr(5, 100)), (99, Fr(5, 100)), (999, Fr(1, 100))):
    k_naive = math.floor(a * B)              # b/B <= a  iff  b <= floor(aB)
    lev_naive = Fr(k_naive + 1, B + 1)
    k_ok = math.floor(a * (B + 1) - 1)       # (b+1)/(B+1) <= a  iff  b <= a(B+1) - 1
    lev_ok = Fr(k_ok + 1, B + 1)
    print(f'B = {B}, alpha = {float(a)}: P(b/B <= a) = {lev_naive} = {float(lev_naive):.5f}; '
          f'P((b+1)/(B+1) <= a) = {lev_ok} = {float(lev_ok):.5f}')
    assert lev_ok <= a
lev1000 = Fr(51, 1001)
chk('naive level B=1000', lev1000, 4, near='51')
chk('valid level B=1000', Fr(50, 1001), 4, near='50/1')

# ---------------------------------------------------------------- Part 4: Welch sample
print('\n=== Part 4: the Welch sample ===')
A = sd.nhanes_adults()
young = A[(A.age >= 18) & (A.age <= 39)].sbp.to_numpy()
old = A[A.age >= 60].sbp.to_numpy()
g = np.random.default_rng(1)
a = g.choice(old, 10, replace=False)
b = g.choice(young, 30, replace=False)
n1, n2 = len(a), len(b)
N = n1 + n2
z = np.concatenate([a, b])
D = a.mean() - b.mean()
s1, s2 = a.var(ddof=1), b.var(ddof=1)
sp2 = ((n1 - 1) * s1 + (n2 - 1) * s2) / (N - 2)
t_pool = D / math.sqrt(sp2 * (1 / n1 + 1 / n2))
se_w = math.sqrt(s1 / n1 + s2 / n2)
t_w = D / se_w
S2tot = z.var(ddof=1)
sd_perm = math.sqrt(S2tot * (1 / n1 + 1 / n2))
print(f'means {a.mean():.3f} {b.mean():.3f}, D = {D:.3f}; s1 = {math.sqrt(s1):.3f}, s2 = {math.sqrt(s2):.3f}')
print(f'pooled t {t_pool:.3f}; Welch SE {se_w:.3f}, t {t_w:.3f}; total SD {math.sqrt(S2tot):.3f}; '
      f'permutation SD of D {sd_perm:.3f}; D / perm SD = {D / sd_perm:.3f}')
chk('D', D, 3, near='difference in means')
chk('s old', math.sqrt(s1), 2, near='standard deviation')
chk('s young', math.sqrt(s2), 2, near='standard deviation')
chk('total SD', math.sqrt(S2tot), 2, near='all 40')
chk('perm SD', sd_perm, 3, near='permutation standard deviation')
chk('Welch SE', se_w, 3, near='Welch')
chk('ratio SD', sd_perm / se_w, 3, near='ratio')
between = n1 * n2 / N * D ** 2 / (N - 1)                      # part of S^2 due to the observed difference
assert abs((N - 1) * S2tot - (((n1 - 1) * s1 + (n2 - 1) * s2) + n1 * n2 / N * D ** 2)) < 1e-6
sd_within_only = math.sqrt((S2tot - between) * (1 / n1 + 1 / n2))
print(f'S^2 = {S2tot:.1f}, of which {between:.1f} from the observed difference; permutation SD without it {sd_within_only:.2f}')
chk('S2 total', S2tot, 1, near='observed difference')
chk('S2 between', between, 1, near='observed difference')
chk('sd without', sd_within_only, 2, near='observed difference')
chk('pooled t', t_pool, 3, near='pooled')
chk('Welch t', t_w, 3, near='Welch')

Bp = 99_999
res = {'D': [], 't': [], 'w': []}
for seed in range(30):
    r = np.random.default_rng(10_000 + seed)
    cntD = cntT = cntW = 0
    for chunk in range(10):
        m = 10_000 if chunk < 9 else Bp - 90_000
        idx = r.permuted(np.tile(np.arange(N), (m, 1)), axis=1)
        Z = z[idx]
        x1, x2 = Z[:, :n1], Z[:, n1:]
        Dp = x1.mean(1) - x2.mean(1)
        v1, v2 = x1.var(1, ddof=1), x2.var(1, ddof=1)
        tp = Dp / np.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (N - 2) * (1 / n1 + 1 / n2))
        tw = Dp / np.sqrt(v1 / n1 + v2 / n2)
        eD = np.abs(Dp) >= abs(D) - 1e-9
        eT = np.abs(tp) >= abs(t_pool) - 1e-9
        assert (eD == eT).all()                # Theorem 2: identical decisions, permutation by permutation
        cntD += int(eD.sum())
        cntT += int(eT.sum())
        cntW += int((np.abs(tw) >= abs(t_w) - 1e-9).sum())
    res['D'].append(sd.share(cntD + 1, Bp + 1))
    res['t'].append(sd.share(cntT + 1, Bp + 1))
    res['w'].append(sd.share(cntW + 1, Bp + 1))
for k, v in res.items():
    med, q1, q3 = sd.median_iqr(v)
    print(f'{k}: median p {float(med):.6f}, IQR {float(q1):.6f} to {float(q3):.6f}; counts b {sorted(int(x.exact * (Bp + 1)) - 1 for x in v)}')
medD = sd.median_iqr(res['D'])
medW = sd.median_iqr(res['w'])
chk('perm p D median', medD[0], 5, near='difference in means')
chk('perm p W median', medW[0], 5, near="Welch's")
chk('perm p W q1', medW[1], 5, near="Welch's")
chk('perm p W q3', medW[2], 5, near="Welch's")
p_pool = 2 * (1 - sd.t_cdf(abs(t_pool), N - 2))
nu = (s1 / n1 + s2 / n2) ** 2 / ((s1 / n1) ** 2 / (n1 - 1) + (s2 / n2) ** 2 / (n2 - 1))
p_welch = 2 * (1 - sd.t_cdf(abs(t_w), nu))
p_norm_perm = 2 * (1 - sd.N01.cdf(abs(D) / sd_perm))
print(f'pooled t-test p {p_pool:.2e}; Welch p {p_welch:.4f}; normal approx with permutation SD {p_norm_perm:.2e}')
chk('Welch p', p_welch, 4, near='Welch')
chk('binom 40 10', math.comb(40, 10), 0, near='847')
bs = sorted(int(x.exact * (Bp + 1)) - 1 for x in res['D'])
chk('b min', bs[0], 0, near='between')
chk('b max', bs[-1], 0, near='between')
chk('p min', Fr(bs[0] + 1, Bp + 1), 5, near='ranged')
chk('p max', Fr(bs[-1] + 1, Bp + 1), 5, near='ranged')
assert 60 <= float(medW[0]) / float(medD[0]) <= 80          # 'a factor of about 70'

# ---------------------------------------------------------------- Part 5: small exact case
print('\n=== Part 5: four older and six younger adults ===')
a4, b6 = a[:4], b[:6]
z10 = np.concatenate([a4, b6])
print('older', np.round(a4, 3).tolist(), 'younger', np.round(b6, 3).tolist())
D_small = a4.mean() - b6.mean()
splits = list(itertools.combinations(range(10), 4))
Ds = []
for c in splits:
    mask = np.zeros(10, bool)
    mask[list(c)] = True
    Ds.append(z10[mask].mean() - z10[~mask].mean())
Ds = np.array(Ds)
cnt_small = int((np.abs(Ds) >= abs(D_small) - 1e-9).sum())
cnt_one = int((Ds >= D_small - 1e-9).sum())
print(f'D = {D_small:.3f}; splits {len(splits)}; two-sided count {cnt_small} p {cnt_small / 210:.4f}; one-sided count {cnt_one}')
# exact moment check (Theorem 4): mean 0, variance S^2 (1/n1 + 1/n2)
assert abs(Ds.mean()) < 1e-9
assert abs(Ds.var() - z10.var(ddof=1) * (1 / 4 + 1 / 6)) < 1e-9
print(f'variance over splits {Ds.var():.4f} = S^2 (1/4 + 1/6) = {z10.var(ddof=1) * (1 / 4 + 1 / 6):.4f}')
chk('small D', D_small, 3, section='Worked problems')
chk('most negative split', Ds.min(), 3, section='Worked problems')
chk('small count', cnt_small, 0, section='Worked problems', near='of the 210')
chk('small p', Fr(cnt_small, 210), 4, section='Worked problems')
chk('small perm var', Ds.var(), 2, section='Worked problems')
chk('small total var', z10.var(ddof=1), 2, section='Worked problems')
# Fisher's exact test: 0/1 outcome "systolic at least 130"
y = (z10 >= 130).astype(int)
k_old = int(y[:4].sum())
k_all = int(y.sum())
counts = np.array([int(y[list(c)].sum()) for c in splits])
p_fisher_one = Fr(int((counts >= k_old).sum()), 210)
hyper = [Fr(math.comb(k_all, j) * math.comb(10 - k_all, 4 - j), 210) for j in range(0, 5)]
assert all(Fr(int((counts == j).sum()), 210) == hyper[j] for j in range(5))
print(f'>=130: old {k_old} of 4, all {k_all} of 10; one-sided Fisher p {p_fisher_one} = {float(p_fisher_one):.4f}; '
      f'hypergeometric {[str(h) for h in hyper]}')
chk('fisher k old', k_old, 0, section='Worked problems', near='of the four')
assert k_all == 5
page.text('fisher k all', 'five of the ten are high', section='Worked problems')
chk('fisher p', p_fisher_one, 4, section='Worked problems')

# ---------------------------------------------------------------- Part 6: Type I error
print('\n=== Part 6: Type I error, populations shifted to a common mean ===')
old_c = old - old.mean() + young.mean()
var_o, var_y = old.var(), young.var()
print(f'population SDs: 60+ {math.sqrt(var_o):.2f}, 18-39 {math.sqrt(var_y):.2f}; variance ratio {var_o / var_y:.3f}')
chk('var ratio', var_o / var_y, 2, near='variance ratio')


def predicted(nA, nB, vA, vB):
    """Large-sample two-sided rejection rate at 0.05 of the unstudentized permutation test
    (Chung and Romano 2013, Theorem 2.1 and Remark 2.1, with p = nA/N)."""
    p = nA / (nA + nB)
    perm = (p * vA + (1 - p) * vB) / (p * (1 - p))
    true = vA / p + vB / (1 - p)
    c = 1.959963984540054 * math.sqrt(perm / true)
    return 2 * (1 - sd.N01.cdf(c)), math.sqrt(perm / true)


P, R = 499, 1000
designs = [(10, 30), (30, 10), (20, 20)]
table = {}
for (nA, nB) in designs:
    rates = {'perm D': [], 'perm Welch t': [], 'Welch t-test': [], 'pooled t-test': []}
    for seed in range(30):
        r = np.random.default_rng(20_261_118 + 100 * nA + seed)
        rej = {k: 0 for k in rates}
        Nn = nA + nB
        crit_p = sd.t(0.975, Nn - 2)
        for _ in range(R):
            x = r.choice(old_c, nA)
            yv = r.choice(young, nB)
            zz = np.concatenate([x, yv])
            idx = r.permuted(np.tile(np.arange(Nn), (P + 1, 1)), axis=1)
            idx[0] = np.arange(Nn)                       # row 0: the observed split
            Z = zz[idx]
            x1, x2 = Z[:, :nA], Z[:, nA:]
            Dp = x1.mean(1) - x2.mean(1)
            v1, v2 = x1.var(1, ddof=1), x2.var(1, ddof=1)
            tw = Dp / np.sqrt(v1 / nA + v2 / nB)
            bD = int((np.abs(Dp[1:]) >= abs(Dp[0]) - 1e-9).sum())
            bW = int((np.abs(tw[1:]) >= abs(tw[0]) - 1e-9).sum())
            rej['perm D'] += (bD + 1) / (P + 1) <= 0.05
            rej['perm Welch t'] += (bW + 1) / (P + 1) <= 0.05
            nu_ = (v1[0] / nA + v2[0] / nB) ** 2 / ((v1[0] / nA) ** 2 / (nA - 1) + (v2[0] / nB) ** 2 / (nB - 1))
            rej['Welch t-test'] += abs(tw[0]) > sd.t(0.975, nu_)
            sp = ((nA - 1) * v1[0] + (nB - 1) * v2[0]) / (Nn - 2)
            rej['pooled t-test'] += abs(Dp[0]) / math.sqrt(sp * (1 / nA + 1 / nB)) > crit_p
        for k in rates:
            rates[k].append(sd.share(int(rej[k]), R))
    pred, ratio = predicted(nA, nB, var_o, var_y)
    table[(nA, nB)] = {k: sd.median_iqr(v) for k, v in rates.items()}
    print(f'design {nA} old, {nB} young: predicted large-sample rate of perm D {pred:.3f} (SD ratio {ratio:.3f})')
    for k, (med, q1, q3) in table[(nA, nB)].items():
        print(f'   {k:14s} {med:.3f} (IQR {q1:.3f} to {q3:.3f})')
    tag = f'| {nA} older, {nB} younger |'
    row = table[(nA, nB)]
    page.text(f'row {nA},{nB}', f'{tag} {row["perm D"][0]:.3f} | {row["perm Welch t"][0]:.3f} | '
              f'{row["Welch t-test"][0]:.3f} | {row["pooled t-test"][0]:.3f} | {pred:.3f} |')
    if (nA, nB) == (10, 30):
        chk('pred ratio 10,30', ratio, 3, near='times')
        chk('pD q1', row['perm D'][1], 3, near='interquartile')
        chk('pD q3', row['perm D'][2], 3, near='interquartile')

print(f'\n[{time.time() - T0:.0f} s]')
page.done()
