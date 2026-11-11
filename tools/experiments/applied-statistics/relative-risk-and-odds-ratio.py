"""Numbers for the MTH 645 article relative-risk-and-odds-ratio.

All on the 5,121 NHANES 2017-2018 adults of probdata; exposure obesity (BMI >= 30), outcome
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
