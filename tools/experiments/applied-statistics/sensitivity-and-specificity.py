"""Numbers for the MTH 645 article sensitivity-and-specificity.

Index test HbA1c >= 6.5%, reference standard FPG >= 126 mg/dL, on the 1,975 NHANES 2017-2018
adults without diagnosed diabetes (screendata.screening_population()).
Part 1: the population; the 2 x 2 table; sensitivity, specificity, error rates, accuracy.
Part 2: the same table read with FPG as the test and HbA1c as the reference.
Part 3: Wald and Wilson intervals for sensitivity and specificity; the number of cases needed
  for a given precision.
Part 4: sensitivity and specificity by age group and by FPG level (spectrum within the cases).
Part 5: a "diagnostic case-control" design: diagnosed adults with FPG >= 126 against adults aged
  18-39 with FPG < 100.
Part 6: verification bias, simulated: the reference is obtained for every test positive and a
  random 10% of test negatives (30 seeds); naive and Begg-Greenes corrected estimates.
Writes data/sensitivity-and-specificity.json for the figure script.

Run: python tools/experiments/applied-statistics/sensitivity-and-specificity.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402
import screendata as sc  # noqa: E402

SLUG = 'sensitivity-and-specificity'
out = {}
G = sc.nhanes_glycemia()
U = sc.screening_population()
D, T = U.dis.to_numpy().astype(bool), U.pos.to_numpy().astype(bool)
A1, FPG = U.a1c.to_numpy(), U.fpg.to_numpy()

print('=== Part 1: population and 2 x 2 table ===')
print(f'fasting adults with FPG, HbA1c and a diabetes answer: {len(G)}; diagnosed {G.diagnosed.sum()}; '
      f'not diagnosed {len(U)}; age median {np.median(U.age):.0f}, range {U.age.min()}-{U.age.max()}')
tp, fp, fn, tn = sc.cells(T, D)
m = sc.measures(tp, fp, fn, tn)
print(f'TP {tp} FP {fp} FN {fn} TN {tn}; diseased {tp + fn}, healthy {fp + tn}, test+ {tp + fp}, '
      f'test- {fn + tn}')
print(f"prevalence {m['prev']:.4f}; sens {tp}/{tp + fn} = {m['sens']:.4f}; spec {tn}/{tn + fp} = "
      f"{m['spec']:.4f}; FNR {1 - m['sens']:.4f}; FPR {1 - m['spec']:.4f}; accuracy {m['acc']:.4f}; "
      f"all-negative accuracy {1 - m['prev']:.4f}")
print(f'median HbA1c: diseased {np.median(A1[D]):.1f}, healthy {np.median(A1[~D]):.1f}; '
      f'median FPG diseased {np.median(FPG[D]):.0f}')
print(f'either criterion {int((D | T).sum())}, both {int((D & T).sum())}, FPG only {fn}, HbA1c only {fp}')
out['table'] = dict(tp=tp, fp=fp, fn=fn, tn=tn, **m)

print('\n=== Part 2: the table read the other way (FPG test, HbA1c reference) ===')
print(f'sens of FPG >= 126 against HbA1c >= 6.5: {tp}/{tp + fp} = {tp / (tp + fp):.4f}; '
      f'spec {tn}/{tn + fn} = {tn / (tn + fn):.4f}')

print('\n=== Part 3: intervals ===')
for name, x, n in [('sens', tp, tp + fn), ('spec', tn, tn + fp)]:
    w = pr.wald(x, n)
    s = pr.wilson(x, n)
    print(f'{name} {x}/{n} = {x / n:.4f}: Wald ({w[0]:.4f}, {w[1]:.4f}); Wilson ({s[0]:.4f}, {s[1]:.4f})')
    out[name + '_ci'] = [float(s[0]), float(s[1])]
z = sd.z(0.975)
for p, h in [(m['sens'], 0.05), (m['sens'], 0.10)]:
    ncases = int(np.ceil(z * z * p * (1 - p) / h ** 2))
    print(f'cases for +-{h} at sens {p:.3f}: {ncases}; adults to screen at prevalence '
          f"{m['prev']:.4f}: {int(np.ceil(ncases / m['prev']))}")

print('\n=== Part 4: by age group and by FPG level ===')
out['age'] = []
for lo, hi, lab in sc.AGE_GROUPS:
    s = (U.age >= lo).to_numpy() & (U.age <= hi).to_numpy()
    a, b, c, d = sc.cells(T[s], D[s])
    mm = sc.measures(a, b, c, d)
    ws = pr.wilson(a, a + c)
    wd = pr.wald(a, a + c)
    wp = pr.wilson(d, d + b)
    print(f'{lab}: n {s.sum()}, cases {a + c} (prev {mm["prev"]:.4f}); sens {a}/{a + c} = {mm["sens"]:.3f} '
          f'Wilson ({ws[0]:.3f}, {ws[1]:.3f}) Wald ({wd[0]:.3f}, {wd[1]:.3f}); spec {d}/{d + b} = '
          f'{mm["spec"]:.4f} Wilson ({wp[0]:.4f}, {wp[1]:.4f})')
    out['age'].append(dict(label=lab, n=int(s.sum()), tp=a, fp=b, fn=c, tn=d, sens=mm['sens'],
                           sens_ci=[float(ws[0]), float(ws[1])], spec=mm['spec'],
                           spec_ci=[float(wp[0]), float(wp[1])]))
out['fpg'] = []
for lo, hi, lab in [(126, 140, '126-139'), (140, 180, '140-179'), (180, 1e9, '180 and over')]:
    s = D & (FPG >= lo) & (FPG < hi)
    x, n = int((s & T).sum()), int(s.sum())
    w = pr.wilson(x, n)
    print(f'FPG {lab}: {x}/{n} = {x / n:.3f} Wilson ({w[0]:.3f}, {w[1]:.3f}); median HbA1c {np.median(A1[s]):.1f}')
    out['fpg'].append(dict(label=lab, x=x, n=n, sens=x / n, ci=[float(w[0]), float(w[1])]))

print('\n=== Part 5: severe cases and healthy controls ===')
cases = G[(G.diagnosed == 1) & (G.fpg >= sc.FPG_CUT)]
ctrls = U[(U.age <= 39) & (U.fpg < 100)]
xc, nc = int((cases.a1c >= 6.5 - 1e-9).sum()), len(cases)
xh, nh = int((ctrls.a1c < 6.5 - 1e-9).sum()), len(ctrls)
wc, wh = pr.wilson(xc, nc), pr.wilson(xh, nh)
print(f'cases (diagnosed, FPG >= 126): {nc}, HbA1c >= 6.5: {xc}, sens {xc / nc:.3f} '
      f'({wc[0]:.3f}, {wc[1]:.3f}); median HbA1c {cases.a1c.median():.1f}, median FPG {cases.fpg.median():.0f}')
print(f'controls (18-39, FPG < 100, undiagnosed): {nh}, HbA1c < 6.5: {xh}, spec {xh / nh:.4f} '
      f'({wh[0]:.4f}, {wh[1]:.4f})')
out['spectrum'] = dict(xc=xc, nc=nc, sens=xc / nc, sens_ci=[float(wc[0]), float(wc[1])], xh=xh, nh=nh,
                       spec=xh / nh, spec_ci=[float(wh[0]), float(wh[1])])

print('\n=== Part 6: verification bias (all positives verified, 10% of negatives; 30 seeds) ===')
naive_se, naive_sp, bg_se, bg_sp = [], [], [], []
for seed in range(30):
    g = np.random.default_rng(seed)
    V = T | (g.random(len(T)) < 0.10)          # verified: every positive, ~10% of negatives
    a, b, c, d = sc.cells(T[V], D[V])
    naive_se.append(a / (a + c))
    naive_sp.append(d / (d + b))
    # Begg-Greenes: P(D | T) from the verified, P(T) from everyone
    pT = T.mean()
    pD_T, pD_nT = a / (a + b), c / (c + d)
    se = pT * pD_T / (pT * pD_T + (1 - pT) * pD_nT)
    sp = (1 - pT) * (1 - pD_nT) / ((1 - pT) * (1 - pD_nT) + pT * (1 - pD_T))
    bg_se.append(se)
    bg_sp.append(sp)
    if seed == 0:
        print(f'seed 0: verified {V.sum()} ({a} TP, {b} FP, {c} FN, {d} TN); naive sens {a / (a + c):.3f}, '
              f'spec {d / (d + b):.4f}; corrected sens {se:.3f}, spec {sp:.4f}')
for name, v in [('naive sens', naive_se), ('naive spec', naive_sp), ('B-G sens', bg_se), ('B-G spec', bg_sp)]:
    med, q1, q3 = sd.median_iqr(v)
    print(f'{name}: median {med:.4f} (IQR {q1:.4f} to {q3:.4f})')

# histogram data
out['hist'] = {'bins': [round(x, 2) for x in np.arange(3.75, 10.06, 0.1)],
               'diseased': A1[D].tolist(), 'healthy': A1[~D].tolist()}
sd.save(SLUG, out)
