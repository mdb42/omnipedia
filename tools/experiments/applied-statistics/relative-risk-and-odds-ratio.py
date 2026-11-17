"""Numbers for the MTH 645 articles relative-risk-and-odds-ratio and
intervals-and-adjustment-for-relative-risk-and-odds-ratio (split from it in November 2026; the
checks share tables and samples, so the script stays whole). Parts 3, 5 and 6, the limit-theorem
and Mantel-Haenszel checks, and the worked problems printed as P2, P4 and P5 belong to the second
article, where they are Problems 1, 2 and 3; P1 and P3 are Problems 1 and 2 of the first.

All on the 5,107 NHANES 2017-2018 adults of probdata; exposure obesity (BMI >= 30), outcome
diagnosed diabetes unless stated.
Part 1: the population 2 x 2 table: risks, risk difference, relative risk, odds, odds ratio; the
  identity OR = RR (1 - p2)/(1 - p1); the exposure odds ratio (odds of obesity in diabetic
  against non-diabetic adults) equal to the disease odds ratio.
Part 2: rare and common outcomes: RR and OR for obesity and diabetes by age group, obesity and
  hypertension, diabetes and hypertension; OR for a fixed RR of 2 across baseline risks.
Part 3: a study sampling 200 obese and 200 non-obese adults (seed 7): the table, RR with the
  Katz log interval, OR with Woolf's log interval, every step.
Part 4: a case-control study: 150 diabetic and 150 non-diabetic adults (seed 7), and the same
  with 450 controls: exposure odds ratio, Woolf interval, and the "relative risk" computed
  naively from the table; 30 seeds each, median and IQR.
Part 5: exact coverage of the Katz and Woolf 95% intervals for independent binomial samples of n
  per group (0.5 added to every cell of a table with a zero), at the population risks and at
  the risks of adults aged 18-39.
Part 6: confounding by age: former against never smokers, diabetes: crude and age-specific RR
  and OR, and the Mantel-Haenszel summary RR and OR.
Writes data/relative-risk-and-odds-ratio.json for the figure script.

Run: python tools/experiments/applied-statistics/relative-risk-and-odds-ratio.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402
import probdata as pdat  # noqa: E402

SLUG = 'relative-risk-and-odds-ratio'
out = {}
z975 = sd.z(0.975)
A = pdat.nhanes_risk()
O = A.obese.to_numpy().astype(bool)
D = A.diabetes.to_numpy().astype(bool)
H = A.htn.to_numpy().astype(bool)

print('=== Part 1: population table, obesity and diabetes ===')
a, b, c, d = pdat.table(O, D)
p1, p2 = a / (a + b), c / (c + d)
rr, orr = pdat.rr_or(a, b, c, d)
print(f'a = {a}, b = {b}, c = {c}, d = {d}; N = {a + b + c + d}')
print(f'p1 = {a}/{a + b} = {p1:.4f}; p2 = {c}/{c + d} = {p2:.4f}; difference {p1 - p2:.4f}')
print(f'odds1 = {a}/{b} = {a / b:.4f}; odds2 = {c}/{d} = {c / d:.4f}')
print(f'RR = {rr:.4f}; OR = {orr:.4f}; RR (1-p2)/(1-p1) = {rr * (1 - p2) / (1 - p1):.4f}; '
      f'(1-p2)/(1-p1) = {(1 - p2) / (1 - p1):.4f}')
print(f'exposure odds: diabetic {a}/{c} = {a / c:.4f}; non-diabetic {b}/{d} = {b / d:.4f}; '
      f'ratio {(a / c) / (b / d):.4f}')
print(f'"RR" of obesity given diabetes: {a / (a + c):.4f}/{b / (b + d):.4f} = {(a / (a + c)) / (b / (b + d)):.4f}')
print(f'outcome reversed (no diabetes): RR = {(1 - p1) / (1 - p2):.4f} (1/RR = {1 / rr:.4f}); '
      f'OR = {(b / a) / (d / c):.4f} (1/OR = {1 / orr:.4f}); upper limit of RR, 1/p2 = {1 / p2:.3f}')
out['pop'] = dict(a=a, b=b, c=c, d=d, rr=rr, orr=orr)

print('\n=== Part 2: rare and common outcomes ===')
pts = []
for lab, ex, oc, mask in [('obesity, diabetes, 18-39', O, D, A.agegrp == 0),
                          ('obesity, diabetes, 40-59', O, D, A.agegrp == 1),
                          ('obesity, diabetes, 60+', O, D, A.agegrp == 2),
                          ('obesity, diabetes, all', O, D, np.ones(len(A), bool)),
                          ('obesity, hypertension, all', O, H, np.ones(len(A), bool)),
                          ('diabetes, hypertension, all', D, H, np.ones(len(A), bool))]:
    m = np.asarray(mask)
    t = pdat.table(ex[m], oc[m])
    r, o = pdat.rr_or(*t)
    q2 = t[2] / (t[2] + t[3])
    q1 = t[0] / (t[0] + t[1])
    print(f'  {lab:28s} {t}  p1 = {q1:.4f} p2 = {q2:.4f}  RR = {r:.3f}  OR = {o:.3f}  OR/RR = {o / r:.3f}')
    pts.append(dict(label=lab, p2=q2, rr=r, orr=o))
out['points'] = pts
for base in [0.01, 0.05, 0.10, 0.20, 0.30, 0.40]:
    print(f'  RR = 2, p2 = {base:.2f}: p1 = {2 * base:.2f}, OR = {2 * (1 - base) / (1 - 2 * base):.3f}')

print('\n=== Part 3: 200 obese and 200 non-obese adults (seed 7) ===')
g = np.random.default_rng(7)
iO, iN = np.flatnonzero(O), np.flatnonzero(~O)
sO = g.choice(iO, 200, replace=False)
sN = g.choice(iN, 200, replace=False)
a3, c3 = int(D[sO].sum()), int(D[sN].sum())
b3, d3 = 200 - a3, 200 - c3
rr3, se_r, lo_r, hi_r = pdat.katz_rr(a3, b3, c3, d3)
or3, se_o, lo_o, hi_o = pdat.woolf_or(a3, b3, c3, d3)
print(f'a = {a3}, b = {b3}, c = {c3}, d = {d3}')
print(f'p1 = {a3 / 200:.4f}, p2 = {c3 / 200:.4f}, difference {(a3 - c3) / 200:.4f}')
print(f'RR = {rr3:.4f}, ln RR = {math.log(rr3):.4f}, SE = sqrt(1/{a3} - 1/200 + 1/{c3} - 1/200) = {se_r:.4f}')
print(f'  ln-scale interval {math.log(rr3) - z975 * se_r:.4f} to {math.log(rr3) + z975 * se_r:.4f}; '
      f'RR interval ({lo_r:.3f}, {hi_r:.3f})')
print(f'OR = {or3:.4f}, ln OR = {math.log(or3):.4f}, SE = sqrt(1/{a3} + 1/{b3} + 1/{c3} + 1/{d3}) = {se_o:.4f}')
print(f'  ln-scale interval {math.log(or3) - z975 * se_o:.4f} to {math.log(or3) + z975 * se_o:.4f}; '
      f'OR interval ({lo_o:.3f}, {hi_o:.3f})')
zv, pp, _ = pr.pooled_z(a3, 200, c3, 200)
print(f'pooled z = {zv:.3f}, two-sided p = {pr.p_two_sided_z(zv):.4f}; '
      f'z for ln RR = {math.log(rr3) / se_r:.3f}; z for ln OR = {math.log(or3) / se_o:.3f}')
out['cohort'] = dict(a=a3, b=b3, c=c3, d=d3)

print('\n=== Part 4: case-control samples ===')
iD, iC = np.flatnonzero(D), np.flatnonzero(~D)
for ncase, nctl in [(150, 150), (150, 450)]:
    g = np.random.default_rng(7)
    cs = g.choice(iD, ncase, replace=False)
    ct = g.choice(iC, nctl, replace=False)
    a4, c4 = int(O[cs].sum()), int(O[ct].sum())     # exposed cases, exposed controls
    b4, d4 = ncase - a4, nctl - c4                  # unexposed cases, unexposed controls
    # in the exposure-by-outcome layout: exposed (a4 cases, c4 controls), unexposed (b4, d4)
    o4, se4, lo4, hi4 = pdat.woolf_or(a4, c4, b4, d4)
    naive = (a4 / (a4 + c4)) / (b4 / (b4 + d4))
    print(f'  {ncase} cases, {nctl} controls (seed 7): obese cases {a4}, non-obese cases {b4}, '
          f'obese controls {c4}, non-obese controls {d4}')
    print(f'    exposure odds: cases {a4}/{b4} = {a4 / b4:.4f}, controls {c4}/{d4} = {c4 / d4:.4f}; '
          f'OR = {o4:.4f}, SE ln OR = {se4:.4f}, 95% ({lo4:.3f}, {hi4:.3f}); '
          f'naive "RR" = {naive:.3f}; share of cases among obese {a4 / (a4 + c4):.4f}')
    ors, rrs = [], []
    for seed in range(30):
        g = np.random.default_rng(seed)
        cs = g.choice(iD, ncase, replace=False)
        ct = g.choice(iC, nctl, replace=False)
        x, y = int(O[cs].sum()), int(O[ct].sum())
        ors.append((x * (nctl - y)) / ((ncase - x) * y))
        rrs.append((x / (x + y)) / ((ncase - x) / (ncase - x + nctl - y)))
    m1, q1, q3 = sd.median_iqr(ors)
    m2, r1, r3 = sd.median_iqr(rrs)
    print(f'    30 seeds: OR median {m1:.3f} (IQR {q1:.3f} to {q3:.3f}); naive "RR" median {m2:.3f} '
          f'(IQR {r1:.3f} to {r3:.3f})')
    out[f'cc_{nctl}'] = dict(ors=ors, rrs=rrs)
# population value of the naive ratio when sampling fractions differ: cases all, controls f
for ratio in [1, 3]:
    nD, nC = int(D.sum()), int((~D).sum())
    f_case, f_ctl = 150 / nD, 150 * ratio / nC
    ea, eb = a * f_case, c * f_case          # expected obese and non-obese cases
    ec, ed = b * f_ctl, d * f_ctl           # expected obese and non-obese controls
    print(f'  expected tables, 1:{ratio}: naive "RR" {(ea / (ea + ec)) / (eb / (eb + ed)):.3f}, '
          f'OR {(ea * ed) / (eb * ec):.4f}')

print('\n=== Part 5: exact coverage of the log intervals ===')


def coverage(n, q1, q2):
    pm1, pm2 = pr.binom_pmf(n, q1), pr.binom_pmf(n, q2)
    true_rr, true_or = q1 / q2, q1 / (1 - q1) / (q2 / (1 - q2))
    x = np.arange(n + 1)
    X1, X2 = np.meshgrid(x, x, indexing='ij')
    aa, bb, cc, dd = X1.astype(float), (n - X1).astype(float), X2.astype(float), (n - X2).astype(float)
    zero = (aa == 0) | (bb == 0) | (cc == 0) | (dd == 0)
    aa, bb, cc, dd = (np.where(zero, v + 0.5, v) for v in (aa, bb, cc, dd))
    W = np.outer(pm1, pm2)
    lrr = np.log((aa / (aa + bb)) / (cc / (cc + dd)))
    ser = np.sqrt(1 / aa - 1 / (aa + bb) + 1 / cc - 1 / (cc + dd))
    lor = np.log(aa * dd / (bb * cc))
    seo = np.sqrt(1 / aa + 1 / bb + 1 / cc + 1 / dd)
    cr = W[np.abs(lrr - math.log(true_rr)) <= z975 * ser].sum()
    co = W[np.abs(lor - math.log(true_or)) <= z975 * seo].sum()
    pz = W[zero].sum()
    return cr, co, pz


cov = []
for lab, q1, q2 in [('all ages', p1, p2), ('18-39', pts[0]['rr'] * pts[0]['p2'], pts[0]['p2'])]:
    for n in [25, 50, 100, 200, 400, 1000]:
        cr, co, pz = coverage(n, q1, q2)
        print(f'  {lab:8s} p1 = {q1:.4f} p2 = {q2:.4f} n = {n:4d}: Katz {cr:.4f}  Woolf {co:.4f}  '
              f'P(a zero cell) {pz:.4f}')
        cov.append(dict(label=lab, n=n, katz=cr, woolf=co, pzero=pz))
out['coverage'] = cov
# a common outcome with no association, where the intervals can fall below 95%
for n in [25, 50, 100, 200]:
    cr, co, pz = coverage(n, 0.5, 0.5)
    print(f'  both risks 0.5, n = {n:4d}: Katz {cr:.4f}  Woolf {co:.4f}')

print('\n=== Part 6: former against never smokers, diabetes, by age ===')
S = A[A.smoke.isin(['former', 'never'])]
E = (S.smoke == 'former').to_numpy()
Y = S.diabetes.to_numpy().astype(bool)
t = pdat.table(E, Y)
r, o = pdat.rr_or(*t)
_, _, lr, hr = pdat.katz_rr(*t)
_, _, lo_, ho_ = pdat.woolf_or(*t)
print(f'crude: {t}; RR {r:.3f} ({lr:.3f}, {hr:.3f}); OR {o:.3f} ({lo_:.3f}, {ho_:.3f})')
num_r = den_r = num_o = den_o = 0.0
strata = []
for k in range(3):
    m = (S.agegrp == k).to_numpy()
    ta, tb, tc, td = pdat.table(E[m], Y[m])
    n = ta + tb + tc + td
    r_k, o_k = pdat.rr_or(ta, tb, tc, td)
    print(f'  {pdat.AGE_GROUPS[k][2]:12s} {(ta, tb, tc, td)} n = {n}: RR {r_k:.3f}  OR {o_k:.3f}  '
          f'MH weights RR {tc * (ta + tb) / n:.3f}, OR {tb * tc / n:.3f}')
    num_r += ta * (tc + td) / n
    den_r += tc * (ta + tb) / n
    num_o += ta * td / n
    den_o += tb * tc / n
    strata.append((ta, tb, tc, td))
print(f'Mantel-Haenszel RR = {num_r:.4f}/{den_r:.4f} = {num_r / den_r:.3f}; '
      f'OR = {num_o:.4f}/{den_o:.4f} = {num_o / den_o:.3f}')
out['mh'] = dict(strata=strata, rr=num_r / den_r, orr=num_o / den_o)
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')


def mh(tables):
    """Mantel-Haenszel summaries of a list of (a, b, c, d) tables.

    OR_MH with the Robins-Breslow-Greenland (1986) standard error of its log; RR_MH with the
    Greenland-Robins (1985) standard error of its log; the Mantel-Haenszel statistic
    (sum a - sum E)/sqrt(sum V), E and V the hypergeometric mean and variance of a given the
    margins, without and with the continuity correction of 1/2."""
    T = np.array(tables, float)
    aa, bb, cc, dd = T.T
    nn = aa + bb + cc + dd
    Rk, Sk = aa * dd / nn, bb * cc / nn
    Pk, Qk = (aa + dd) / nn, (bb + cc) / nn
    R, S_ = Rk.sum(), Sk.sum()
    v_or = (Pk * Rk).sum() / (2 * R * R) + (Pk * Sk + Qk * Rk).sum() / (2 * R * S_) + (Qk * Sk).sum() / (2 * S_ * S_)
    Rr, Sr = (aa * (cc + dd) / nn).sum(), (cc * (aa + bb) / nn).sum()
    v_rr = (((aa + bb) * (cc + dd) * (aa + cc) - aa * cc * nn) / nn ** 2).sum() / (Rr * Sr)
    E = (aa + bb) * (aa + cc) / nn
    V = (aa + bb) * (cc + dd) * (aa + cc) * (bb + dd) / (nn ** 2 * (nn - 1))
    z_ = (aa.sum() - E.sum()) / np.sqrt(V.sum())
    zc = (abs(aa.sum() - E.sum()) - 0.5) / np.sqrt(V.sum())
    return dict(orr=R / S_, se_or=np.sqrt(v_or), rr=Rr / Sr, se_rr=np.sqrt(v_rr), R=R, S=S_, Rr=Rr, Sr=Sr,
                E=E, V=V, a=aa.sum(), z=z_, zc=zc, Rk=Rk, Sk=Sk, Pk=Pk, Qk=Qk)


# one table: the two variances reduce to Woolf's and Katz's, the statistic to the pooled z
# times sqrt((n - 1)/n)
for tb in [(a, b, c, d), (a3, b3, c3, d3), t]:
    one = mh([tb])
    assert abs(one['se_or'] - pdat.woolf_or(*tb)[1]) < 1e-12
    assert abs(one['se_rr'] - pdat.katz_rr(*tb)[1]) < 1e-12
    zz = pr.pooled_z(tb[0], tb[0] + tb[1], tb[2], tb[2] + tb[3])[0]
    assert abs(one['z'] - zz * math.sqrt((sum(tb) - 1) / sum(tb))) < 1e-9
print('one table: RBG SE = Woolf SE, Greenland-Robins SE = Katz SE, MH z = pooled z sqrt((n-1)/n): checked')

# the delta method on the running example: ln of a binomial proportion, n = 200, p = p1
for nn_, pp_ in [(200, p1), (200, p2), (1000, p1)]:
    pm = pr.binom_pmf(nn_, pp_)
    xs = np.arange(nn_ + 1)
    keep = xs > 0
    wts = pm[keep] / pm[keep].sum()
    lp = np.log(xs[keep] / nn_)
    mean_l = (wts * lp).sum()
    var_l = (wts * (lp - mean_l) ** 2).sum()
    print(f'  ln p-hat, n = {nn_}, p = {pp_:.4f}: delta variance (1-p)/(np) = {(1 - pp_) / (nn_ * pp_):.5f}; '
          f'exact variance given x > 0: {var_l:.5f}; ratio {var_l / ((1 - pp_) / (nn_ * pp_)):.3f}; '
          f'P(x = 0) = {pm[0]:.2e}')
pm = pr.binom_pmf(200, p1)
xs = np.arange(201)
lp = np.log(xs[1:] / 200)
wts = pm[1:] / pm[1:].sum()
var200 = (wts * (lp - (wts * lp).sum()) ** 2).sum()
assert round((1 - p1) / (200 * p1), 4) == 0.0193 and round(var200, 4) == 0.0200
assert round((1 - p1) / (1000 * p1), 5) == 0.00386
assert pm[0] < 1e-19

# the smoking strata: weights, variances, intervals, test
M = mh(strata)
ors_k = [s_[0] * s_[3] / (s_[1] * s_[2]) for s_ in strata]
assert abs(sum(w_ * o_ for w_, o_ in zip(M['Sk'], ors_k)) / M['S'] - M['orr']) < 1e-12
print(f"smoking: OR_MH {M['orr']:.3f}, RBG SE(ln) {M['se_or']:.4f}, 95% "
      f"({M['orr'] * math.exp(-z975 * M['se_or']):.3f}, {M['orr'] * math.exp(z975 * M['se_or']):.3f})")
print(f"smoking: RR_MH {M['rr']:.3f}, Greenland-Robins SE(ln) {M['se_rr']:.4f}, 95% "
      f"({M['rr'] * math.exp(-z975 * M['se_rr']):.3f}, {M['rr'] * math.exp(z975 * M['se_rr']):.3f})")
print(f"smoking: sum a = {M['a']:.0f}, E = {[round(float(e), 2) for e in M['E']]} sum {M['E'].sum():.2f}, "
      f"V = {[round(float(v), 2) for v in M['V']]} sum {M['V'].sum():.2f}; z = {M['z']:.2f}, with correction {M['zc']:.2f}; "
      f"two-sided p = {2 * (1 - sd.N01.cdf(M['z'])):.4f} and {2 * (1 - sd.N01.cdf(M['zc'])):.4f}")
assert (round(M['orr'], 3), round(M['rr'], 3)) == (1.289, 1.208)
assert (round(M['se_or'], 4), round(M['se_rr'], 4)) == (0.0930, 0.0686)
assert (round(M['orr'] * math.exp(-z975 * M['se_or']), 3), round(M['orr'] * math.exp(z975 * M['se_or']), 3)) == (1.074, 1.547)
assert (round(M['rr'] * math.exp(-z975 * M['se_rr']), 3), round(M['rr'] * math.exp(z975 * M['se_rr']), 3)) == (1.056, 1.382)
assert [round(float(e), 2) for e in M['E']] == [4.10, 40.03, 197.96] and round(M['E'].sum(), 2) == 242.10
assert [round(float(v), 2) for v in M['V']] == [3.41, 26.24, 81.62] and round(M['V'].sum(), 2) == 111.28
assert (round(M['z'], 2), round(M['zc'], 2)) == (2.74, 2.69)
assert (round(2 * (1 - sd.N01.cdf(M['z'])), 4), round(2 * (1 - sd.N01.cdf(M['zc'])), 4)) == (0.0061, 0.0071)
assert [round(float(w_), 3) for w_ in M['Sk']] == [3.096, 23.487, 73.373]

# a seeded check of the two variance formulas: binomial resampling of each row of each stratum
g = np.random.default_rng(2026)
S3 = np.array(strata, float)
n1k, n0k = S3[:, 0] + S3[:, 1], S3[:, 2] + S3[:, 3]
A_ = g.binomial(n1k.astype(int), S3[:, 0] / n1k, (20000, 3)).astype(float)
C_ = g.binomial(n0k.astype(int), S3[:, 2] / n0k, (20000, 3)).astype(float)
B_, D_ = n1k - A_, n0k - C_
nk = n1k + n0k
lor = np.log((A_ * D_ / nk).sum(1) / (B_ * C_ / nk).sum(1))
lrr = np.log((A_ * n0k / nk).sum(1) / (C_ * n1k / nk).sum(1))
print(f'resampling (20,000 tables): SD ln OR_MH {lor.std(ddof=1):.4f} (formula {M["se_or"]:.4f}); '
      f'SD ln RR_MH {lrr.std(ddof=1):.4f} (formula {M["se_rr"]:.4f})')
assert abs(lor.std(ddof=1) / M['se_or'] - 1) < 0.02 and abs(lrr.std(ddof=1) / M['se_rr'] - 1) < 0.02

# the hypergeometric mean and variance of a given the margins, exactly, for the youngest stratum
ha, hb, hc, hd = strata[0]
hn, hrow, hcol = ha + hb + hc + hd, ha + hb, ha + hc
from fractions import Fraction  # noqa: E402
tot_ways = math.comb(hn, hcol)
pmf_h = [Fraction(math.comb(hrow, x_) * math.comb(hn - hrow, hcol - x_), tot_ways) for x_ in range(0, min(hrow, hcol) + 1)]
assert sum(pmf_h) == 1
mean_h = sum(x_ * p_ for x_, p_ in enumerate(pmf_h))
var_h = sum((x_ - mean_h) ** 2 * p_ for x_, p_ in enumerate(pmf_h))
assert mean_h == Fraction(hrow * hcol, hn)
assert var_h == Fraction(hrow * (hn - hrow) * hcol * (hn - hcol), hn * hn * (hn - 1))
assert abs(float(mean_h) - M['E'][0]) < 1e-9 and abs(float(var_h) - M['V'][0]) < 1e-9
print(f'hypergeometric, youngest stratum {strata[0]}: exact mean {float(mean_h):.2f}, variance {float(var_h):.2f}')
assert [round(float(w_), 3) for w_ in (strata[k_][2] * (strata[k_][0] + strata[k_][1]) / sum(strata[k_]) for k_ in range(3))] == [3.189, 28.072, 107.752]

print('-- Worked problems')
# Problem 1: hypertension (exposure) and diabetes (outcome)
ta = pdat.table(H, D)
q1, q2 = ta[0] / (ta[0] + ta[1]), ta[2] / (ta[2] + ta[3])
r1, o1 = pdat.rr_or(*ta)
print(f'P1: {ta}; p1 = {q1:.4f}, p2 = {q2:.4f}, RD = {q1 - q2:.4f}, RR = {r1:.3f}, odds {ta[0] / ta[1]:.4f} and '
      f'{ta[2] / ta[3]:.4f}, OR = {o1:.3f}; (1-p2)/(1-p1) = {(1 - q2) / (1 - q1):.4f}; RR x that = '
      f'{r1 * (1 - q2) / (1 - q1):.3f}; no diabetes: RR {(1 - q1) / (1 - q2):.4f}, OR {1 / o1:.4f}; 1/RR {1 / r1:.4f}')
assert ta == (615, 2168, 162, 2162)
assert (round(q1, 4), round(q2, 4), round(q1 - q2, 4), round(r1, 3), round(o1, 3)) == (0.2210, 0.0697, 0.1513, 3.170, 3.786)
assert (round(ta[0] / ta[1], 4), round(ta[2] / ta[3], 4), round((1 - q2) / (1 - q1), 4)) == (0.2837, 0.0749, 1.1942)
assert (round((1 - q1) / (1 - q2), 4), round(1 / o1, 4), round(1 / r1, 4)) == (0.8374, 0.2641, 0.3154)

# Problem 2: the case-control sample with 450 controls (seed 7)
g = np.random.default_rng(7)
cs = g.choice(iD, 150, replace=False)
ct = g.choice(iC, 450, replace=False)
x_, y_ = int(O[cs].sum()), int(O[ct].sum())
o5, se5, lo5, hi5 = pdat.woolf_or(x_, y_, 150 - x_, 450 - y_)
nv5 = (x_ / (x_ + y_)) / ((150 - x_) / (150 - x_ + 450 - y_))
print(f'P2: obese cases {x_}, non-obese cases {150 - x_}, obese controls {y_}, non-obese controls {450 - y_}; '
      f'odds {x_ / (150 - x_):.4f}, {y_ / (450 - y_):.4f}; OR {o5:.3f}, ln {math.log(o5):.4f}, SE {se5:.4f}, '
      f'ln interval ({math.log(o5) - z975 * se5:.4f}, {math.log(o5) + z975 * se5:.4f}), 95% ({lo5:.3f}, {hi5:.3f}); '
      f'naive {x_}/{x_ + y_} = {x_ / (x_ + y_):.4f} over {150 - x_}/{600 - x_ - y_} = '
      f'{(150 - x_) / (600 - x_ - y_):.4f} = {nv5:.3f}')
assert (x_, y_) == (86, 181)
assert (round(o5, 3), round(se5, 4), round(lo5, 3), round(hi5, 3), round(nv5, 3)) == (1.997, 0.1910, 1.373, 2.904, 1.676)

# Problem 3: from an odds ratio and a baseline risk to a relative risk
rr_from = lambda o_, base: o_ / (1 - base + base * o_)  # noqa: E731
print(f'P3: OR {orr:.4f}, p2 {p2:.4f}: 1 - p2 + p2 OR = {1 - p2 + p2 * orr:.4f}; RR = {rr_from(orr, p2):.4f}; '
      f'OR 2.256 (case-control sample) with p2: RR = {rr_from(86 * 94 / (64 * 56), p2):.3f}; '
      f'denominator {1 - p2 + p2 * 86 * 94 / (64 * 56):.4f}')
assert abs(rr_from(orr, p2) - rr) < 1e-12
for base in [0.01, 0.05, 0.10, 0.20, 0.30, 0.40]:
    assert abs(rr_from(2 * (1 - base) / (1 - 2 * base), base) - 2) < 1e-12
assert round(1 - p2 + p2 * orr, 4) == 1.1147
g = np.random.default_rng(7)                      # the article's first case-control sample again
cs1 = g.choice(iD, 150, replace=False)
ct1 = g.choice(iC, 150, replace=False)
xa, ya = int(O[cs1].sum()), int(O[ct1].sum())
or_cc1 = xa * (150 - ya) / ((150 - xa) * ya)
assert (xa, 150 - xa, ya, 150 - ya) == (86, 64, 56, 94) and round(or_cc1, 3) == 2.256
assert round(rr_from(or_cc1, p2), 3) == 1.972 and round(1 - p2 + p2 * or_cc1, 4) == 1.1440

# Problem 4: the crude smoking table, Katz and Woolf step by step
rr4, se4r, lo4r, hi4r = pdat.katz_rr(*t)
or4, se4o, lo4o, hi4o = pdat.woolf_or(*t)
print(f'P4: {t}: p1 {t[0] / (t[0] + t[1]):.4f}, p2 {t[2] / (t[2] + t[3]):.4f}; RR {rr4:.4f}, ln {math.log(rr4):.4f}, '
      f'SE {se4r:.4f}, ln interval ({math.log(rr4) - z975 * se4r:.4f}, {math.log(rr4) + z975 * se4r:.4f}), '
      f'({lo4r:.3f}, {hi4r:.3f}); OR {or4:.4f}, ln {math.log(or4):.4f}, SE {se4o:.4f}, ln interval '
      f'({math.log(or4) - z975 * se4o:.4f}, {math.log(or4) + z975 * se4o:.4f}), ({lo4o:.3f}, {hi4o:.3f}); '
      f'z {math.log(rr4) / se4r:.2f}, {math.log(or4) / se4o:.2f}')
assert t == (271, 911, 394, 2624)
assert (round(rr4, 3), round(lo4r, 3), round(hi4r, 3)) == (1.756, 1.528, 2.019)
assert (round(or4, 3), round(lo4o, 3), round(hi4o, 3)) == (1.981, 1.668, 2.353)

# Problem 5: obesity and diabetes within three age groups
st5 = [pdat.table(O[(A.agegrp == k_).to_numpy()], D[(A.agegrp == k_).to_numpy()]) for k_ in range(3)]
M5 = mh(st5)
for k_, s_ in enumerate(st5):
    n_ = sum(s_)
    print(f'P5: {pdat.AGE_GROUPS[k_][2]:12s} {s_} n = {n_}: ad/n = {s_[0] * s_[3] / n_:.3f}, bc/n = {s_[1] * s_[2] / n_:.3f}, '
          f'a(c+d)/n = {s_[0] * (s_[2] + s_[3]) / n_:.3f}, c(a+b)/n = {s_[2] * (s_[0] + s_[1]) / n_:.3f}, '
          f'E = {M5["E"][k_]:.2f}, V = {M5["V"][k_]:.2f}, P = {M5["Pk"][k_]:.4f}, Q = {M5["Qk"][k_]:.4f}')
print(f"P5: OR_MH = {M5['R']:.3f}/{M5['S']:.3f} = {M5['orr']:.3f}; RR_MH = {M5['Rr']:.3f}/{M5['Sr']:.3f} = {M5['rr']:.3f}; "
      f"SE ln OR_MH {M5['se_or']:.4f}, 95% ({M5['orr'] * math.exp(-z975 * M5['se_or']):.3f}, "
      f"{M5['orr'] * math.exp(z975 * M5['se_or']):.3f}); SE ln RR_MH {M5['se_rr']:.4f}, 95% "
      f"({M5['rr'] * math.exp(-z975 * M5['se_rr']):.3f}, {M5['rr'] * math.exp(z975 * M5['se_rr']):.3f}); "
      f"sum a {M5['a']:.0f}, sum E {M5['E'].sum():.2f}, sum V {M5['V'].sum():.2f}, z = {M5['z']:.2f}, corrected {M5['zc']:.2f}")
assert st5 == [(22, 618, 12, 1028), (140, 557, 69, 791), (270, 492, 264, 844)]
ors5 = [s_[0] * s_[3] / (s_[1] * s_[2]) for s_ in st5]
rrs5 = [pdat.rr_or(*s_)[0] for s_ in st5]
assert min(ors5) <= M5['orr'] <= max(ors5) and min(rrs5) <= M5['rr'] <= max(rrs5)
assert (round(M5['R'], 3), round(M5['S'], 3), round(M5['orr'], 3)) == (206.447, 98.557, 2.095)
assert (round(M5['Rr'], 3), round(M5['Sr'], 3), round(M5['rr'], 3)) == (250.926, 143.036, 1.754)
assert (round(M5['se_or'], 4), round(M5['se_rr'], 4)) == (0.0835, 0.0634)
assert (round(M5['orr'] * math.exp(-z975 * M5['se_or']), 3), round(M5['orr'] * math.exp(z975 * M5['se_or']), 3)) == (1.778, 2.467)
assert (round(M5['rr'] * math.exp(-z975 * M5['se_rr']), 3), round(M5['rr'] * math.exp(z975 * M5['se_rr']), 3)) == (1.549, 1.986)
assert (round(M5['E'].sum(), 2), round(M5['V'].sum(), 2), round(M5['z'], 2)) == (324.11, 144.79, 8.97)
assert [round(o_, 3) for o_ in ors5] == [3.050, 2.881, 1.754] and [round(r_, 3) for r_ in rrs5] == [2.979, 2.503, 1.487]
print(f'P5: stratum ORs {[round(o_, 3) for o_ in ors5]}, RRs {[round(r_, 3) for r_ in rrs5]}; crude OR {orr:.3f}, RR {rr:.3f}')
# the hand arithmetic shown in the problems
assert ta[0] * ta[3] == 1329630 and ta[1] * ta[2] == 351216 and round(o1 / r1, 2) == 1.19
assert (round(1 - q2, 4), round(1 - q1, 4)) == (0.9303, 0.7790)
assert x_ * (450 - y_) == 23134 and (150 - x_) * y_ == 11584 and round(math.log(o5), 4) == 0.6917
assert round(1 / x_ + 1 / (150 - x_) + 1 / y_ + 1 / (450 - y_), 4) == 0.0365
assert (round(math.log(o5) - z975 * se5, 4), round(math.log(o5) + z975 * se5, 4)) == (0.3173, 1.0661)
assert (round(x_ / (x_ + y_), 4), round((150 - x_) / (600 - x_ - y_), 4)) == (0.3221, 0.1922)
assert t[0] * t[3] == 711104 and t[1] * t[2] == 358934
assert round(1 / t[0] - 1 / (t[0] + t[1]) + 1 / t[2] - 1 / (t[2] + t[3]), 6) == 0.005051 and round(se4r, 4) == 0.0711
assert round(sum(1 / v_ for v_ in t), 6) == 0.007707 and round(se4o, 4) == 0.0878
assert (round(math.log(rr4), 4), round(math.log(or4), 4)) == (0.5632, 0.6837)
assert (round(math.log(rr4) - z975 * se4r, 4), round(math.log(rr4) + z975 * se4r, 4)) == (0.4239, 0.7024)
assert (round(math.log(or4) - z975 * se4o, 4), round(math.log(or4) + z975 * se4o, 4)) == (0.5116, 0.8557)
assert (round(math.log(rr4) / se4r, 2), round(math.log(or4) / se4o, 2)) == (7.92, 7.79)
assert (round(t[0] / (t[0] + t[1]), 4), round(t[2] / (t[2] + t[3]), 4)) == (0.2293, 0.1306)
for k_, s_ in enumerate(st5):
    n_ = sum(s_)
    row = (n_, round(s_[0] * s_[3] / n_, 3), round(s_[1] * s_[2] / n_, 3), round(s_[0] * (s_[2] + s_[3]) / n_, 3),
           round(s_[2] * (s_[0] + s_[1]) / n_, 3), round(float(M5['E'][k_]), 2), round(float(M5['V'][k_]), 2))
    assert row == [(1680, 13.462, 4.414, 13.619, 4.571, 12.95, 7.86), (1557, 71.124, 24.684, 77.328, 30.888, 93.56, 44.77),
                   (1870, 121.861, 69.459, 159.979, 107.576, 217.60, 92.16)][k_]
assert st5[0][0] + st5[0][2] == 34 and round(M5['a'] - M5['E'].sum(), 2) == 107.89 and round(math.sqrt(M5['V'].sum()), 2) == 12.03
assert [round(100 * (s_[0] + s_[1]) / sum(s_), 1) for s_ in st5] == [38.1, 44.8, 40.7]
assert [(s_[0] + s_[1], s_[2] + s_[3]) for s_ in st5] == [(640, 1040), (697, 860), (762, 1108)]

print('-- Independent review (Nov 2026)')
# the relative risk is not identifiable from a case-control design: the same exposure
# probabilities among cases (alpha) and controls (beta), with different prevalences
alpha, beta = a / (a + c), b / (b + d)
or_ab = alpha * (1 - beta) / ((1 - alpha) * beta)
assert (a + c, b + d) == (777, 4330) and abs(or_ab - orr) < 1e-12
rr_pi = []
for pi_ in [0.01, 0.05, (a + c) / (a + b + c + d), 0.30]:
    r1_ = alpha * pi_ / (alpha * pi_ + beta * (1 - pi_))
    r2_ = (1 - alpha) * pi_ / ((1 - alpha) * pi_ + (1 - beta) * (1 - pi_))
    assert abs((r1_ / (1 - r1_)) / (r2_ / (1 - r2_)) - orr) < 1e-9          # the odds ratio never moves
    rr_pi.append(round(r1_ / r2_, 3))
    print(f'  alpha = {alpha:.4f}, beta = {beta:.4f}, prevalence {pi_:.4f}: p1 = {r1_:.4f}, p2 = {r2_:.4f}, '
          f'RR = {r1_ / r2_:.3f}, OR = {(r1_ / (1 - r1_)) / (r2_ / (1 - r2_)):.3f}')
assert rr_pi == [1.986, 1.930, 1.794, 1.618] and (round(alpha, 4), round(beta, 4)) == (0.5560, 0.3850)
tiny = 1e-9
assert abs((alpha * tiny / (alpha * tiny + beta)) / ((1 - alpha) * tiny / ((1 - alpha) * tiny + 1 - beta)) - orr) < 1e-6
# coverage with both risks one half: Woolf and Katz, 50 to 200 per group
cov_half = {n_: coverage(n_, 0.5, 0.5) for n_ in (50, 100, 200)}
print('  both risks 0.5: ' + '; '.join(f'n = {n_}: Katz {v_[0]:.4f}, Woolf {v_[1]:.4f}' for n_, v_ in cov_half.items()))
assert [round(cov_half[n_][1], 3) for n_ in (50, 100, 200)] == [0.943, 0.944, 0.949]
assert [round(cov_half[n_][0], 3) for n_ in (50, 100, 200)] == [0.960, 0.956, 0.949]
# P(x = 0) for the delta-method remark: (1 - p)^n
assert abs(pr.binom_pmf(200, p1)[0] - (1 - p1) ** 200) < 1e-30
