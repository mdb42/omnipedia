"""Numbers for the MTH 645 article likelihood-ratios-for-diagnostic-tests.

Index test HbA1c, reference FPG >= 126 mg/dL, 1,975 NHANES 2017-2018 adults without diagnosed
diabetes (screendata).
Part 1: LR+ and LR- of HbA1c >= 6.5% with log-scale (Katz) intervals; the variance written in terms
  of sensitivity and specificity, evaluated for comparison.
Part 2: pre-test to post-test odds for the age groups, against the observed proportions.
Part 3: interval likelihood ratios for five HbA1c bands, with intervals and post-test
  probabilities at the overall prevalence; LR+ as the weighted average of the bands' LRs.
Part 4: two tests together, HbA1c >= 5.7% and BMI >= 30 (adults with a BMI): each LR, the
  product, the joint LR of each combination; the odds ratio between the two tests within the
  cases and within the non-cases; serial and parallel rules against the independence formulas.
Writes data/likelihood-ratios-for-diagnostic-tests.json for the figure script.

Run: python tools/experiments/applied-statistics/likelihood-ratios-for-diagnostic-tests.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import screendata as sc  # noqa: E402

SLUG = 'likelihood-ratios-for-diagnostic-tests'
out = {}
U = sc.screening_population()
D, T = U.dis.to_numpy().astype(bool), U.pos.to_numpy().astype(bool)
A1 = U.a1c.to_numpy()
n1, n0 = int(D.sum()), int((~D).sum())
tp, fp, fn, tn = sc.cells(T, D)
m = sc.measures(tp, fp, fn, tn)
odds = lambda p: p / (1 - p)  # noqa: E731
prob = lambda o: o / (1 + o)  # noqa: E731

print('=== Part 1: LR+ and LR- ===')
lrp = sc.katz_lr(tp, n1, fp, n0)
lrn = sc.katz_lr(fn, n1, tn, n0)
print(f'LR+ = ({tp}/{n1})/({fp}/{n0}) = {lrp[0]:.2f}, SE(ln) {lrp[1]:.4f}, 95% ({lrp[2]:.1f}, {lrp[3]:.1f})')
print(f'LR- = ({fn}/{n1})/({tn}/{n0}) = {lrn[0]:.4f}, SE(ln) {lrn[1]:.4f}, 95% ({lrn[2]:.3f}, {lrn[3]:.3f})')
se, sp = m['sens'], m['spec']
se_form = np.sqrt((1 - se) / (se * n1) + sp / ((1 - sp) * n0))
print(f'the form sqrt((1-se)/(se n1) + sp/((1-sp) n0)) = {se_form:.4f}')
print(f'diagnostic odds ratio LR+/LR- = {lrp[0] / lrn[0]:.1f} = (TP TN)/(FP FN) = {tp * tn / (fp * fn):.1f}')
print(f'ln LR+ {np.log(lrp[0]):.3f}, ln LR- {np.log(lrn[0]):.3f}')
for s1, p1 in [(0.9, 0.6), (0.6, 0.9)]:
    print(f'DOR for Se {s1}, Sp {p1}: {(s1 / (1 - s1)) / ((1 - p1) / p1):.2f}')
pi = m['prev']
print(f"PPV from LR+: pi LR+/(pi LR+ + 1 - pi) = {pi * lrp[0] / (pi * lrp[0] + 1 - pi):.4f} (table {m['ppv']:.4f}); "
      f"NPV (1-pi)/((1-pi) + pi LR-) = {(1 - pi) / ((1 - pi) + pi * lrn[0]):.4f} (table {m['npv']:.4f}); "
      f"the misstated form spec/(LR- pi + spec) = {sp / (lrn[0] * pi + sp):.4f}")
for p in (0.2, 0.5):
    print(f"  at prevalence {p}: NPV {(1 - p) / ((1 - p) + p * lrn[0]):.4f}, misstated form {sp / (lrn[0] * p + sp):.4f}")
out.update(lrp=lrp[0], lrn=lrn[0], lrp_ci=[lrp[2], lrp[3]], lrn_ci=[lrn[2], lrn[3]])

print('\n=== Part 2: pre-test to post-test ===')
out['age'] = []
for lo, hi, lab in sc.AGE_GROUPS:
    s = (U.age >= lo).to_numpy() & (U.age <= hi).to_numpy()
    a, b, c, d = sc.cells(T[s], D[s])
    p0 = (a + c) / s.sum()
    o0 = odds(p0)
    pp, pn = prob(o0 * lrp[0]), prob(o0 * lrn[0])
    print(f'{lab}: pre-test {p0:.4f}, odds {o0:.4f}; positive: odds {o0 * lrp[0]:.3f}, prob {pp:.3f} '
          f'(observed {a}/{a + b} = {a / (a + b):.3f}); negative: odds {o0 * lrn[0]:.4f}, prob {pn:.4f} '
          f'(observed {c}/{c + d} = {c / (c + d):.4f})')
    out['age'].append(dict(label=lab, pre=p0, post_pos=pp, post_neg=pn))
    print(f'  own LR+ {(a / (a + c)) / (b / (b + d)):.1f} = {a / (a + c):.3f}/{b / (b + d):.4f}; own LR- {(c / (a + c)) / (d / (b + d)):.3f}')
    print(f'  after a positive: probability gain {pp - p0:.3f}, probability ratio {pp / p0:.2f} (odds ratio {lrp[0]:.2f})')

print('\n=== Part 3: interval likelihood ratios ===')
bands = [(0, 5.7, 'below 5.7'), (5.7, 6.0, '5.7-5.9'), (6.0, 6.5, '6.0-6.4'), (6.5, 7.0, '6.5-6.9'),
         (7.0, 99, '7.0 and over')]
out['bands'] = []
prev = m['prev']
check = 0.0
for lo, hi, lab in bands:
    s = (A1 >= lo - 1e-9) & (A1 < hi - 1e-9)
    x1, x0 = int((s & D).sum()), int((s & ~D).sum())
    r = sc.katz_lr(x1, n1, x0, n0)
    post = prob(odds(prev) * r[0])
    print(f'{lab}: cases {x1} ({x1 / n1:.3f}), non-cases {x0} ({x0 / n0:.4f}); LR {r[0]:.3f} '
          f'({r[2]:.3f}, {r[3]:.3f}); post-test at prevalence {prev:.4f}: {post:.3f}')
    out['bands'].append(dict(label=lab, x1=x1, x0=x0, lr=r[0], ci=[r[2], r[3]], post=post))
    if lo >= 6.5:
        check += (x0 / fp) * r[0]
print(f"band LR / LR+: 6.5-6.9 {out['bands'][3]['lr'] / lrp[0]:.3f}, 7.0+ {out['bands'][4]['lr'] / lrp[0]:.3f}")
print(f'LR+ as weighted average of the two upper bands (weights = share of false positives): {check:.2f}')

print('\n=== Part 4: two tests ===')
ok = U.bmi.notna().to_numpy()
Dk, Ak, Bk = D[ok], A1[ok] >= 5.7 - 1e-9, U.bmi.to_numpy()[ok] >= 30
k1, k0 = int(Dk.sum()), int((~Dk).sum())
print(f'adults with BMI: {ok.sum()} ({k1} cases, {k0} non-cases)')


def lr(t):
    return ((t & Dk).sum() / k1) / ((t & ~Dk).sum() / k0)


la_p, la_n, lb_p, lb_n = lr(Ak), lr(~Ak), lr(Bk), lr(~Bk)
print(f'HbA1c >= 5.7: LR+ {la_p:.3f}, LR- {la_n:.3f}; BMI >= 30: LR+ {lb_p:.3f}, LR- {lb_n:.3f}')
out['combo'] = []
for name, t, prod in [('both positive', Ak & Bk, la_p * lb_p), ('HbA1c only', Ak & ~Bk, la_p * lb_n),
                      ('BMI only', ~Ak & Bk, la_n * lb_p), ('both negative', ~Ak & ~Bk, la_n * lb_n)]:
    print(f'{name}: cases {(t & Dk).sum()}, non-cases {(t & ~Dk).sum()}; joint LR {lr(t):.3f}; product {prod:.3f}')
    out['combo'].append(dict(name=name, joint=lr(t), product=prod))
print(f"product/joint: both positive {out['combo'][0]['product'] / out['combo'][0]['joint']:.3f}, "
      f"both negative {out['combo'][3]['product'] / out['combo'][3]['joint']:.3f}")
for lab, g in [('cases', Dk), ('non-cases', ~Dk)]:
    a = (Ak & Bk & g).sum(); b = (Ak & ~Bk & g).sum(); c = (~Ak & Bk & g).sum(); d = (~Ak & ~Bk & g).sum()
    print(f'within {lab}: {a} {b} {c} {d}; odds ratio between the tests {a * d / (b * c):.3f}')
sa, sb = (Ak & Dk).sum() / k1, (Bk & Dk).sum() / k1
pa, pb = (~Ak & ~Dk).sum() / k0, (~Bk & ~Dk).sum() / k0
both, either = Ak & Bk, Ak | Bk
print(f'serial (both positive): sens {(both & Dk).sum() / k1:.3f} (independence {sa * sb:.3f}), '
      f'spec {(~both & ~Dk).sum() / k0:.3f} (independence {1 - (1 - pa) * (1 - pb):.3f})')
print(f'parallel (either positive): sens {(either & Dk).sum() / k1:.3f} (independence {1 - (1 - sa) * (1 - sb):.3f}), '
      f'spec {(~either & ~Dk).sum() / k0:.3f} (independence {pa * pb:.3f})')
print(f'single tests: HbA1c>=5.7 sens {sa:.3f} spec {pa:.3f}; BMI>=30 sens {sb:.3f} spec {pb:.3f}')
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
# the two forms of the variance of ln LR+ agree term by term
assert abs((1 - se) / (se * n1) - (1 / tp - 1 / n1)) < 1e-15 and abs(sp / ((1 - sp) * n0) - (1 / fp - 1 / n0)) < 1e-15
assert round(se_form, 4) == round(lrp[1], 4) == 0.2220
# LR+ as the weighted mean of the upper bands' ratios, weights 21/25 and 4/25
b65, b70 = out['bands'][3], out['bands'][4]
assert (b65['x0'], b70['x0']) == (21, 4) and abs(21 / 25 * b65['lr'] + 4 / 25 * b70['lr'] - lrp[0]) < 1e-9
print(f'(21/25) x {b65["lr"]:.2f} + (4/25) x {b70["lr"]:.1f} = {21 / 25 * b65["lr"]:.2f} + {4 / 25 * b70["lr"]:.2f} = '
      f'{21 / 25 * b65["lr"] + 4 / 25 * b70["lr"]:.2f}')
assert (round(21 / 25 * b65['lr'], 2), round(4 / 25 * b70['lr'], 2)) == (16.82, 18.11)
# the two forms of the NPV at the NHANES prevalence and at 0.5 (a common misstatement)
assert (round(sp / (lrn[0] * pi + sp), 4), round((1 - pi) / ((1 - pi) + pi * lrn[0]), 4)) == (0.9692, 0.9678)
assert (round(sp / (lrn[0] * 0.5 + sp), 4), round(0.5 / (0.5 + 0.5 * lrn[0]), 4)) == (0.7859, 0.6503)
# serial and parallel rules under conditional independence
assert (round(sa * sb, 3), round(1 - (1 - pa) * (1 - pb), 3), round(1 - (1 - sa) * (1 - sb), 3), round(pa * pb, 3)) == (0.534, 0.884, 0.944, 0.434)

print('-- Worked problems')
# Problem 1: likelihood ratios at the cut-off 6.0%
T6 = A1 >= 6.0 - 1e-9
c6 = sc.cells(T6, D)
l6p = sc.katz_lr(c6[0], n1, c6[1], n0)
l6n = sc.katz_lr(c6[2], n1, c6[3], n0)
dor6 = c6[0] * c6[3] / (c6[1] * c6[2])
se_dor = np.sqrt(sum(1 / x for x in c6))
print(f'P1: cells {c6}; LR+ = {c6[0] / n1:.4f}/{c6[1] / n0:.4f} = {l6p[0]:.3f}, SE {l6p[1]:.4f}, ({l6p[2]:.2f}, {l6p[3]:.2f}); '
      f'LR- = {c6[2] / n1:.4f}/{c6[3] / n0:.4f} = {l6n[0]:.4f}, SE {l6n[1]:.4f}, ({l6n[2]:.3f}, {l6n[3]:.3f}); DOR {dor6:.2f}, '
      f'SE ln {se_dor:.4f}, ({dor6 * np.exp(-1.96 * se_dor):.1f}, {dor6 * np.exp(1.96 * se_dor):.1f}); '
      f'LR+/LR- = {l6p[0] / l6n[0]:.2f}; variance terms {1 / c6[0] - 1 / n1:.5f} + {1 / c6[1] - 1 / n0:.5f}; '
      f'ln LR+ {np.log(l6p[0]):.4f}, ln interval ({np.log(l6p[0]) - 1.96 * l6p[1]:.4f}, {np.log(l6p[0]) + 1.96 * l6p[1]:.4f})')
assert c6 == (86, 217, 29, 1643)
assert (round(l6p[0], 3), round(l6p[1], 4), round(l6p[2], 2), round(l6p[3], 2)) == (6.410, 0.0837, 5.44, 7.55)
assert (round(l6n[0], 4), round(l6n[1], 4), round(l6n[2], 3), round(l6n[3], 3)) == (0.2855, 0.1608, 0.208, 0.391)
assert round(dor6, 2) == 22.45 and round(l6p[0] / l6n[0], 2) == 22.45
assert (round(se_dor, 4), round(dor6 * np.exp(-1.96 * se_dor), 1), round(dor6 * np.exp(1.96 * se_dor), 1)) == (0.2266, 14.4, 35.0)
assert (round(1 / c6[0] - 1 / n1, 5), round(1 / c6[1] - 1 / n0, 5)) == (0.00293, 0.00407)
assert (round(np.log(l6p[0]), 4), round(np.log(l6p[0]) - 1.96 * l6p[1], 4), round(np.log(l6p[0]) + 1.96 * l6p[1], 4)) == (1.8578, 1.6938, 2.0219)
assert (round(c6[0] / n1, 4), round(c6[1] / n0, 4), round(c6[2] / n1, 4), round(c6[3] / n0, 4)) == (0.7478, 0.1167, 0.2522, 0.8833)

# Problem 2: one patient, three possible results
pre = 41 / 628
o_pre = odds(pre)
for lab, band in [('below 5.7', out['bands'][0]), ('6.0-6.4', out['bands'][2]), ('7.0 and over', out['bands'][4])]:
    o_post = o_pre * band['lr']
    print(f'P2: pre-test {pre:.4f}, odds {o_pre:.5f}; HbA1c {lab}: LR {band["lr"]:.3f}, post-test odds {o_post:.4f}, '
          f'probability {prob(o_post):.4f}')
assert round(o_pre, 5) == 0.06985
assert [round(prob(o_pre * out['bands'][k]['lr']), 4) for k in (0, 2, 4)] == [0.0150, 0.1584, 0.8877]
assert [round(o_pre * out['bands'][k]['lr'], 4) for k in (0, 2, 4)] == [0.0152, 0.1883, 7.9079]

# Problem 3: the likelihood ratio needed to reach a target probability
need_up = odds(0.5) / odds(pi)
need_dn = odds(0.01) / odds(pi)
print(f'P3: pre-test odds {odds(pi):.5f}; LR for post-test 0.5: {need_up:.2f}; for post-test 0.01: odds {odds(0.01):.5f}, '
      f'LR {need_dn:.4f}; below 5.7: LR {out["bands"][0]["lr"]:.3f} gives {out["bands"][0]["post"]:.4f}; '
      f'LR- gives {prob(odds(pi) * lrn[0]):.4f}')
assert (round(odds(pi), 5), round(need_up, 2), round(odds(0.01), 5), round(need_dn, 4)) == (0.06183, 16.17, 0.01010, 0.1634)
assert round(out['bands'][0]['post'], 4) == 0.0133 and round(prob(odds(pi) * lrn[0]), 4) == 0.0322

# Problem 4: two positive results, joint ratio against the product
pre4 = k1 / (k1 + k0)
jl = out['combo'][0]['joint']
pl = out['combo'][0]['product']
both_d, both_n = int((Ak & Bk & Dk).sum()), int((Ak & Bk & ~Dk).sum())
print(f'P4: pre-test {k1}/{k1 + k0} = {pre4:.4f}, odds {odds(pre4):.5f}; joint LR ({both_d}/{k1})/({both_n}/{k0}) = {jl:.3f}: '
      f'odds {odds(pre4) * jl:.4f}, probability {prob(odds(pre4) * jl):.4f}; observed {both_d}/{both_d + both_n} = '
      f'{both_d / (both_d + both_n):.4f}; product {la_p:.3f} x {lb_p:.3f} = {pl:.3f}: odds {odds(pre4) * pl:.4f}, '
      f'probability {prob(odds(pre4) * pl):.4f}; shares {both_d / k1:.4f}, {both_n / k0:.4f}')
assert abs(prob(odds(pre4) * jl) - both_d / (both_d + both_n)) < 1e-12
assert (round(pre4, 4), round(odds(pre4), 5), round(prob(odds(pre4) * jl), 4), round(prob(odds(pre4) * pl), 4)) == (0.0582, 0.06178, 0.1900, 0.2219)
assert (both_d, both_n) == (61, 260) and (round(odds(pre4) * jl, 4), round(odds(pre4) * pl, 4)) == (0.2346, 0.2852)
assert (round(both_d / k1, 4), round(both_n / k0, 4)) == (0.5398, 0.1422)
# further hand arithmetic shown on the page
assert c6[0] * c6[3] == 141298 and c6[1] * c6[2] == 6293 and round(dor6, 1) == 22.5
assert both_d * k0 == 111569 and k1 * both_n == 29380 and round(jl, 3) == 3.797
assert round(l6n[0], 3) == 0.285 and round(l6p[0], 2) == 6.41 and round(l6p[1] ** 2, 5) == 0.00700
assert round(o_pre * out['bands'][4]['lr'], 2) == 7.91 and (round(la_p, 3), round(lb_p, 3), round(pl, 3)) == (2.652, 1.741, 4.617)
assert round(prob(o_pre * lrn[0]), 3) == 0.036 and (c6[2], c6[3]) == (29, 1643)

print('-- Independent review (Nov 2026)')
# Problem 3(b): the five bands do not bring the probability below 0.01, but finer low bands do
assert all(b_['lr'] > need_dn for b_ in out['bands']) and lrn[0] > need_dn
fine = []
for cut in (5.4, 5.2, 5.0):
    s_ = A1 < cut - 1e-9
    x1_, x0_ = int((s_ & D).sum()), int((s_ & ~D).sum())
    lr_ = (x1_ / n1) / (x0_ / n0)
    post_ = prob(odds(pi) * lr_)
    fine.append((x1_, x0_, round(lr_, 3), round(post_, 4)))
    print(f'  HbA1c below {cut}: cases {x1_}, non-cases {x0_}, LR {lr_:.3f}, post-test odds {odds(pi) * lr_:.4f}, '
          f'probability {post_:.4f} (observed {x1_}/{x1_ + x0_} = {x1_ / (x1_ + x0_):.4f})')
    assert lr_ < need_dn and post_ < 0.01 and abs(post_ - x1_ / (x1_ + x0_)) < 1e-12
assert [f_[:2] for f_ in fine] == [(3, 700), (2, 381), (1, 158)] and fine[0][2:] == (0.069, 0.0043)

# conditional independence is sufficient, not necessary: a pair of binary tests, dependent within each
# group, whose ++ ratio is still the product of the single ratios (and whose +- ratio is not)
from fractions import Fraction as Fr  # noqa: E402
jD = {'++': Fr(72, 100), '+-': Fr(8, 100), '-+': Fr(8, 100), '--': Fr(12, 100)}
jN = {'++': Fr(45, 1000), '+-': Fr(155, 1000), '-+': Fr(155, 1000), '--': Fr(645, 1000)}
assert sum(jD.values()) == 1 and sum(jN.values()) == 1
se1, se2 = jD['++'] + jD['+-'], jD['++'] + jD['-+']
fp1, fp2 = jN['++'] + jN['+-'], jN['++'] + jN['-+']
assert (se1, se2, fp1, fp2) == (Fr(4, 5), Fr(4, 5), Fr(1, 5), Fr(1, 5))
assert se1 / fp1 == 4 and (1 - se2) / (1 - fp2) == Fr(1, 4)
assert jD['++'] / jN['++'] == 16 == (se1 / fp1) * (se2 / fp2)
assert jD['++'] != se1 * se2 and jN['++'] != fp1 * fp2 and (se1 * se2, fp1 * fp2) == (Fr(16, 25), Fr(1, 25))
assert jD['+-'] / jN['+-'] == Fr(16, 31) and (se1 / fp1) * ((1 - se2) / (1 - fp2)) == 1
print(f"  dependent tests: ++ ratio {jD['++'] / jN['++']} = 4 x 4; +- ratio {float(jD['+-'] / jN['+-']):.2f} against the product 1")

# conditionally independent, informative tests are positively associated in the population:
# P(T1 and T2) - P(T1) P(T2) = pi (1 - pi) (a1 - b1)(a2 - b2)
for pi_, a1_, b1_, a2_, b2_ in [(Fr(1, 10), Fr(4, 5), Fr(1, 5), Fr(3, 5), Fr(1, 10)), (Fr(1, 2), Fr(9, 10), Fr(3, 10), Fr(7, 10), Fr(1, 2)),
                                (Fr(3, 10), Fr(2, 5), Fr(1, 5), Fr(1, 5), Fr(3, 5))]:
    both_ = pi_ * a1_ * a2_ + (1 - pi_) * b1_ * b2_
    m1_, m2_ = pi_ * a1_ + (1 - pi_) * b1_, pi_ * a2_ + (1 - pi_) * b2_
    assert both_ - m1_ * m2_ == pi_ * (1 - pi_) * (a1_ - b1_) * (a2_ - b2_)
# the converse: independent in the population, dependent within each group (prevalence 1/2)
kD = {'++': Fr(5, 10), '+-': Fr(1, 10), '-+': Fr(1, 10), '--': Fr(3, 10)}
kN = {'++': Fr(0), '+-': Fr(4, 10), '-+': Fr(4, 10), '--': Fr(2, 10)}
mix = {k_: Fr(1, 2) * kD[k_] + Fr(1, 2) * kN[k_] for k_ in kD}
assert all(v_ == Fr(1, 4) for v_ in mix.values())                      # independent, each test positive in half
assert kD['++'] != (kD['++'] + kD['+-']) * (kD['++'] + kD['-+']) and (kD['++'] + kD['+-']) == Fr(3, 5)
assert kN['++'] != (kN['++'] + kN['+-']) * (kN['++'] + kN['-+']) and (kN['++'] + kN['+-']) == Fr(2, 5)
print('  converse example: mixture cells all 1/4 (independent); within groups 0.5 against 0.36 and 0 against 0.16')
assert [round(b_['lr'], 3) for b_ in out['bands']] == [0.217, 0.513, 2.696, 20.025, 113.217]
