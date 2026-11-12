"""Numbers for the MTH 645 article likelihood-ratios-for-diagnostic-tests.

Index test HbA1c, reference FPG >= 126 mg/dL, 1,975 NHANES 2017-2018 adults without diagnosed
diabetes (screendata).
Part 1: LR+ and LR- of HbA1c >= 6.5% with log-scale (Katz) intervals; the course notes' variance
  formula evaluated for comparison.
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
notes = np.sqrt((1 - se) / (se * n1) + sp / ((1 - sp) * n0))
print(f'notes formula sqrt((1-se)/(se n1) + sp/((1-sp) n0)) = {notes:.4f}')
print(f'diagnostic odds ratio LR+/LR- = {lrp[0] / lrn[0]:.1f} = (TP TN)/(FP FN) = {tp * tn / (fp * fn):.1f}')
print(f'ln LR+ {np.log(lrp[0]):.3f}, ln LR- {np.log(lrn[0]):.3f}')
for s1, p1 in [(0.9, 0.6), (0.6, 0.9)]:
    print(f'DOR for Se {s1}, Sp {p1}: {(s1 / (1 - s1)) / ((1 - p1) / p1):.2f}')
pi = m['prev']
print(f"PPV from LR+: pi LR+/(pi LR+ + 1 - pi) = {pi * lrp[0] / (pi * lrp[0] + 1 - pi):.4f} (table {m['ppv']:.4f}); "
      f"NPV (1-pi)/((1-pi) + pi LR-) = {(1 - pi) / ((1 - pi) + pi * lrn[0]):.4f} (table {m['npv']:.4f}); "
      f"notes' spec/(LR- pi + spec) = {sp / (lrn[0] * pi + sp):.4f}")
for p in (0.2, 0.5):
    print(f"  at prevalence {p}: NPV {(1 - p) / ((1 - p) + p * lrn[0]):.4f}, notes' form {sp / (lrn[0] * p + sp):.4f}")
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
