"""Numbers for the MTH 645 article predictive-values-and-bayes-theorem.

Index test HbA1c >= 6.5%, reference FPG >= 126 mg/dL, 1,975 NHANES 2017-2018 adults without
diagnosed diabetes (screendata).
Part 1: PPV and NPV read from the table, with Wilson intervals; the same from Bayes' theorem.
Part 2: by age group: observed PPV and NPV against Bayes' theorem with the overall sensitivity
  and specificity and the group's prevalence.
Part 3: PPV and NPV at hypothetical prevalences, and per 10,000 adults screened; the prevalence
  at which PPV = 1/2.
Part 4: apparent prevalence and the Rogan-Gladen correction, overall and by age group.
Part 5: the predictive value read naively from the case-control sample of
  sensitivity-and-specificity (Part 5 there).
Writes data/predictive-values-and-bayes-theorem.json for the figure script.

Run: python tools/experiments/applied-statistics/predictive-values-and-bayes-theorem.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402
import screendata as sc  # noqa: E402

SLUG = 'predictive-values-and-bayes-theorem'
out = {}
U = sc.screening_population()
D, T = U.dis.to_numpy().astype(bool), U.pos.to_numpy().astype(bool)
tp, fp, fn, tn = sc.cells(T, D)
m = sc.measures(tp, fp, fn, tn)
se, sp, prev = m['sens'], m['spec'], m['prev']

print('=== Part 1: PPV and NPV ===')
w1, w2 = pr.wilson(tp, tp + fp), pr.wilson(tn, tn + fn)
print(f'PPV {tp}/{tp + fp} = {m["ppv"]:.4f} Wilson ({w1[0]:.3f}, {w1[1]:.3f}); '
      f'NPV {tn}/{tn + fn} = {m["npv"]:.4f} Wilson ({w2[0]:.4f}, {w2[1]:.4f})')
print(f'prev {prev:.4f}, sens {se:.4f}, spec {sp:.4f}; Bayes PPV {sc.ppv(prev, se, sp):.4f}, '
      f'NPV {sc.npv(prev, se, sp):.4f}')
print(f'numerator prev*sens = {prev * se:.5f}; (1-prev)(1-spec) = {(1 - prev) * (1 - sp):.5f}; '
      f'P(T+) = {prev * se + (1 - prev) * (1 - sp):.5f} = {(tp + fp) / len(T):.5f}')
print(f'1 - NPV = P(D | T-) = {fn}/{fn + tn} = {fn / (fn + tn):.4f} against prevalence {prev:.4f}')
out.update(se=se, sp=sp, prev=prev, ppv=m['ppv'], npv=m['npv'])
print(f'risk after a negative result {fn / (fn + tn):.4f} = {fn / (fn + tn) / prev:.3f} x prevalence; '
      f'cases among negatives {fn} of {tp + fn}')
print(f"second, conditionally independent test with the same Se, Sp after a positive: "
      f"{sc.ppv(m['ppv'], se, sp):.4f}")

print('\n=== Part 2: by age group ===')
out['age'] = []
for lo, hi, lab in sc.AGE_GROUPS:
    s = (U.age >= lo).to_numpy() & (U.age <= hi).to_numpy()
    a, b, c, d = sc.cells(T[s], D[s])
    p = (a + c) / s.sum()
    wp = pr.wilson(a, a + b)
    print(f'{lab}: prev {a + c}/{s.sum()} = {p:.4f}; observed PPV {a}/{a + b} = {a / (a + b):.3f} '
          f'({wp[0]:.3f}, {wp[1]:.3f}), Bayes {sc.ppv(p, se, sp):.3f}; observed NPV {d}/{d + c} = '
          f'{d / (d + c):.4f}, Bayes {sc.npv(p, se, sp):.4f}')
    print(f"  with the group's own sens {a / (a + c):.4f} and spec {d / (d + b):.4f}: Bayes PPV "
          f'{sc.ppv(p, a / (a + c), d / (d + b)):.4f}')
    out['age'].append(dict(label=lab, prev=p, ppv=a / (a + b), npv=d / (d + c), tp=a, fp=b, fn=c, tn=d,
                           ppv_ci=[float(wp[0]), float(wp[1])]))

print('\n=== Part 3: hypothetical prevalences, per 10,000 ===')
for p in [0.005, 0.02, prev, 0.20, 0.50]:
    TPk, FNk = 10000 * p * se, 10000 * p * (1 - se)
    FPk, TNk = 10000 * (1 - p) * (1 - sp), 10000 * (1 - p) * sp
    print(f'prev {p:.4f}: PPV {sc.ppv(p, se, sp):.3f}, NPV {sc.npv(p, se, sp):.4f}; per 10,000: '
          f'diseased {10000 * p:.0f}, TP {TPk:.0f}, FN {FNk:.0f}, FP {FPk:.0f}, TN {TNk:.0f}')
half = (1 - sp) / (se + 1 - sp)
print(f'PPV = 1/2 at prevalence {half:.4f}; PPV = 0.9 at {9 * (1 - sp) / (se + 9 * (1 - sp)):.4f}')
grid = np.linspace(0.001, 0.999, 999)
out['grid'] = grid.tolist()
out['ppv_curve'] = [sc.ppv(p, se, sp) for p in grid]
out['npv_curve'] = [sc.npv(p, se, sp) for p in grid]

print('\n=== Part 4: apparent prevalence and the Rogan-Gladen correction ===')
for lab, s in [('all', np.ones(len(T), bool))] + [
        (g[2], (U.age >= g[0]).to_numpy() & (U.age <= g[1]).to_numpy()) for g in sc.AGE_GROUPS]:
    ap = T[s].mean()
    rg = (ap + sp - 1) / (se + sp - 1)
    print(f'{lab}: apparent {T[s].sum()}/{s.sum()} = {ap:.4f}; corrected {rg:.4f}; true {D[s].mean():.4f}')

print('\n=== Part 5: predictive value from a case-control sample ===')
G = sc.nhanes_glycemia()
cases = G[(G.diagnosed == 1) & (G.fpg >= sc.FPG_CUT)]
ctrls = U[(U.age <= 39) & (U.fpg < 100)]
a = int((cases.a1c >= 6.5 - 1e-9).sum())
b = int((ctrls.a1c >= 6.5 - 1e-9).sum())
print(f'cases {len(cases)}, controls {len(ctrls)}; sample "prevalence" {len(cases) / (len(cases) + len(ctrls)):.3f}; '
      f'positives {a} + {b}; naive PPV {a / (a + b):.4f}')
sd.save(SLUG, out)
