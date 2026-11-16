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

print('\n== Reference pass (Nov 2026)')
N = len(T)
# the NPV written out: P(T-) by total probability, then Bayes
pTneg = prev * (1 - se) + (1 - prev) * sp
print(f'P(T-) = {prev:.4f} x {1 - se:.4f} + {1 - prev:.4f} x {sp:.4f} = {prev * (1 - se):.5f} + {(1 - prev) * sp:.5f} = '
      f'{pTneg:.5f} = {(fn + tn) / N:.5f}; NPV = {(1 - prev) * sp / pTneg:.4f}')
assert abs(pTneg - (fn + tn) / N) < 1e-12 and abs((1 - prev) * sp / pTneg - m['npv']) < 1e-12
assert (round(prev * (1 - se), 5), round((1 - prev) * sp, 5), round(pTneg, 5)) == (0.03089, 0.92911, 0.96000)
# the prevalence at which the PPV equals t: pi = t(1 - Sp) / ((1 - t) Se + t (1 - Sp))
for t_ in (0.5, 0.8, 0.9):
    pi_t = t_ * (1 - sp) / ((1 - t_) * se + t_ * (1 - sp))
    assert abs(sc.ppv(pi_t, se, sp) - t_) < 1e-12
    print(f'PPV = {t_} at prevalence {pi_t:.4f}')
# the PPV rises and the NPV falls with prevalence (checked on a grid)
gp = np.linspace(0.001, 0.999, 999)
pv, nv = np.array([sc.ppv(p_, se, sp) for p_ in gp]), np.array([sc.npv(p_, se, sp) for p_ in gp])
assert (np.diff(pv) > 0).all() and (np.diff(nv) < 0).all()
for p_ in (0.005, 0.0582, 0.5):
    assert abs(sc.ppv(p_, se, sp) - 1 / (1 + (1 - p_) / p_ * (1 - sp) / se)) < 1e-12
    assert abs(sc.npv(p_, se, sp) - 1 / (1 + p_ / (1 - p_) * (1 - se) / sp)) < 1e-12
# Rogan-Gladen: Youden's index and the false positive rate
print(f'Se + Sp - 1 = {se + sp - 1:.4f}; 1/(Se + Sp - 1) = {1 / (se + sp - 1):.2f}; 1 - Sp = {1 - sp:.4f}; '
      f'young adults before rounding {((10 / 743) + sp - 1) / (se + sp - 1):.5f}')
assert round(se + sp - 1, 4) == 0.4561 and round(1 / (se + sp - 1), 1) == 2.2
assert abs(((tp + fp) / N + sp - 1) / (se + sp - 1) - prev) < 1e-12

print('-- Worked problems')
A1 = U.a1c.to_numpy()
# Problem 1: predictive values at the cut-off 6.0%
T6 = A1 >= 6.0 - 1e-9
c6 = sc.cells(T6, D)
m6 = sc.measures(*c6)
w6p, w6n = pr.wilson(c6[0], c6[0] + c6[1]), pr.wilson(c6[3], c6[3] + c6[2])
print(f'P1: cells {c6}; PPV {c6[0]}/{c6[0] + c6[1]} = {m6["ppv"]:.4f} ({w6p[0]:.3f}, {w6p[1]:.3f}); NPV '
      f'{c6[3]}/{c6[2] + c6[3]} = {m6["npv"]:.4f} ({w6n[0]:.4f}, {w6n[1]:.4f}); Bayes: {prev:.4f} x {m6["sens"]:.4f} = '
      f'{prev * m6["sens"]:.5f}, {1 - prev:.4f} x {1 - m6["spec"]:.4f} = {(1 - prev) * (1 - m6["spec"]):.5f}, '
      f'P(T+) = {prev * m6["sens"] + (1 - prev) * (1 - m6["spec"]):.5f} = {(c6[0] + c6[1]) / N:.5f}; '
      f'PPV {sc.ppv(prev, m6["sens"], m6["spec"]):.4f}; 1 - NPV = {1 - m6["npv"]:.4f}')
assert c6 == (86, 217, 29, 1643)
assert (round(m6['ppv'], 4), round(m6['npv'], 4), round(1 - m6['npv'], 4)) == (0.2838, 0.9827, 0.0173)
assert (round(prev * m6['sens'], 5), round((1 - prev) * (1 - m6['spec']), 5)) == (0.04354, 0.10987)
assert round(prev * m6['sens'] + (1 - prev) * (1 - m6['spec']), 5) == 0.15342 == round(303 / N, 5)
assert abs(sc.ppv(prev, m6['sens'], m6['spec']) - m6['ppv']) < 1e-12
assert (round(w6p[0], 3), round(w6p[1], 3)) == (0.236, 0.337)

# Problem 2: a prevalence of 10%
p10 = 0.10
tpk, fnk = 10000 * p10 * se, 10000 * p10 * (1 - se)
fpk, tnk = 10000 * (1 - p10) * (1 - sp), 10000 * (1 - p10) * sp
print(f'P2: prevalence 0.10: per 10,000: TP {tpk:.0f}, FN {fnk:.0f}, FP {fpk:.0f}, TN {tnk:.0f}; PPV '
      f'{sc.ppv(p10, se, sp):.4f} ({tpk:.0f}/{tpk + fpk:.0f} = {round(tpk) / (round(tpk) + round(fpk)):.4f}), NPV '
      f'{sc.npv(p10, se, sp):.4f} ({tnk:.0f}/{tnk + fnk:.0f} = {round(tnk) / (round(tnk) + round(fnk)):.4f}); '
      f'terms {p10 * se:.5f}, {(1 - p10) * (1 - sp):.5f}, {(1 - p10) * sp:.5f}, {p10 * (1 - se):.5f}')
assert (round(tpk), round(fnk), round(fpk), round(tnk)) == (470, 530, 121, 8879)
assert (round(sc.ppv(p10, se, sp), 4), round(sc.npv(p10, se, sp), 4)) == (0.7952, 0.9436)
assert (round(p10 * se, 5), round((1 - p10) * (1 - sp), 5), round((1 - p10) * sp, 5), round(p10 * (1 - se), 5)) == (0.04696, 0.01210, 0.88790, 0.05304)
assert (round(round(tpk) / (round(tpk) + round(fpk)), 3), round(round(tnk) / (round(tnk) + round(fnk)), 4)) == (0.795, 0.9437)

# Problem 3: the prevalence needed for a PPV of 0.8
pi8 = 0.8 * (1 - sp) / (0.2 * se + 0.8 * (1 - sp))
print(f'P3: 0.8 (1 - Sp) = {0.8 * (1 - sp):.5f}; 0.2 Se = {0.2 * se:.5f}; prevalence {pi8:.4f}; '
      f'4 (1 - Sp)/(Se + 4 (1 - Sp)) = {4 * (1 - sp) / (se + 4 * (1 - sp)):.4f}')
assert (round(0.8 * (1 - sp), 5), round(0.2 * se, 5), round(pi8, 4)) == (0.01075, 0.09391, 0.1027)
assert round(0.5 * (1 - sp) / (0.5 * se + 0.5 * (1 - sp)), 4) == 0.0278
assert round(0.9 * (1 - sp) / (0.1 * se + 0.9 * (1 - sp)), 4) == 0.2048
# which age groups reach a PPV of 0.8 with the overall sensitivity and specificity: none
age_prev = [d_['prev'] for d_ in out['age']]
age_ppv = [sc.ppv(p_, se, sp) for p_ in age_prev]
print(f'P3: threshold {pi8:.5f}; age-group prevalences {[round(p_, 5) for p_ in age_prev]}; Bayes PPVs '
      f'{[round(v_, 4) for v_ in age_ppv]}')
assert round(pi8, 5) == 0.10273 and [round(p_, 5) for p_ in age_prev] == [0.01615, 0.06529, 0.10265]
assert all(p_ < pi8 for p_ in age_prev) and all(v_ < 0.8 for v_ in age_ppv)
assert round(age_ppv[2], 4) == 0.7999 and round(age_ppv[2], 3) == 0.800 and out['age'][2]['ppv'] == 0.75

# Problem 4: the Rogan-Gladen correction in two groups defined by body mass index
ok = U.bmi.notna().to_numpy()
ob = (U.bmi.to_numpy() >= 30) & ok
no = (U.bmi.to_numpy() < 30) & ok
for lab, s in [('BMI >= 30', ob), ('BMI < 30', no)]:
    ap = T[s].mean()
    rg = (ap + sp - 1) / (se + sp - 1)
    a_, b_, c_, d_ = sc.cells(T[s], D[s])
    print(f'P4: {lab}: n {s.sum()}, positives {T[s].sum()}, apparent {ap:.4f}; corrected ({ap:.4f} - {1 - sp:.4f})/'
          f'{se + sp - 1:.4f} = {rg:.4f}; true {D[s].sum()}/{s.sum()} = {D[s].mean():.4f}; own sens {a_}/{a_ + c_} = '
          f'{a_ / (a_ + c_):.4f}, own spec {d_}/{d_ + b_} = {d_ / (d_ + b_):.4f}')
out_p4 = [(int(s.sum()), int(T[s].sum()), int(D[s].sum())) for s in (ob, no)]
print('P4 counts (n, positives, cases):', out_p4)
assert out_p4 == [(731, 51, 71), (1211, 26, 42)] and int(ok.sum()) == 1942
rg_vals = []
for s in (ob, no):
    ap = T[s].mean()
    a_, b_, c_, d_ = sc.cells(T[s], D[s])
    own_se, own_sp = a_ / (a_ + c_), d_ / (d_ + b_)
    rg_vals.append((round(ap, 4), round((ap + sp - 1) / (se + sp - 1), 4), round(D[s].mean(), 4),
                    round(own_se, 4), round(own_sp, 4)))
    # with the group's own sensitivity and specificity the correction returns the truth
    assert abs((ap + own_sp - 1) / (own_se + own_sp - 1) - D[s].mean()) < 1e-12
assert rg_vals == [(0.0698, 0.1235, 0.0971, 0.5070, 0.9773), (0.0215, 0.0176, 0.0347, 0.3810, 0.9914)]
assert [sc.cells(T[s], D[s]) for s in (ob, no)] == [(36, 15, 35, 645), (16, 10, 26, 1159)]
fpr_own = [b_ / (b_ + d_) for (_, b_, _, d_) in (sc.cells(T[s], D[s]) for s in (ob, no))]
assert [round(v_, 4) for v_ in fpr_own] == [0.0227, 0.0086] and round(1 - sp, 4) == 0.0134

print('-- Independent review (Nov 2026)')
# Problem 4: each cause alone. The correction with one of the group's own two values and one overall value
alone = []
for s in (ob, no):
    ap = T[s].mean()
    a_, b_, c_, d_ = sc.cells(T[s], D[s])
    own_se, own_sp = a_ / (a_ + c_), d_ / (d_ + b_)
    only_sp = (ap + own_sp - 1) / (se + own_sp - 1)       # the group's false positive rate, overall sensitivity
    only_se = (ap + sp - 1) / (own_se + sp - 1)           # the group's sensitivity, overall specificity
    alone.append((round(only_sp, 4), round(only_se, 4)))
    print(f'  apparent {ap:.4f}: own false positive rate alone {only_sp:.4f}; own sensitivity alone {only_se:.4f}; '
          f'both overall {(ap + sp - 1) / (se + sp - 1):.4f}; truth {D[s].mean():.4f}')
assert alone == [(0.1053, 0.1141), (0.0280, 0.0218)]
# the correction lowers an apparent prevalence exactly when it is below (1 - Sp)/(2 - Se - Sp)
fixed = (1 - sp) / (2 - se - sp)
assert round(fixed, 4) == 0.0247 and abs((fixed + sp - 1) / (se + sp - 1) - fixed) < 1e-12
for ap_ in (0.0215, 0.0240, 0.0250, 0.0698):
    assert ((ap_ + sp - 1) / (se + sp - 1) < ap_) == (ap_ < fixed)
print(f'  the correction leaves {fixed:.4f} unchanged, lowers smaller apparent prevalences and raises larger ones')
