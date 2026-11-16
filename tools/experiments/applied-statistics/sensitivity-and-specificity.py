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

print('\n== Reference pass (Nov 2026)')
N = len(T)
# accuracy as the prevalence-weighted average of sensitivity and specificity
assert abs(m['prev'] * m['sens'] + (1 - m['prev']) * m['spec'] - m['acc']) < 1e-12
assert round(m['acc'], 4) == 0.9565 and tp + tn == 1889
assert (round(m['prev'], 4), round(m['sens'], 4), round(m['spec'], 4)) == (0.0582, 0.4696, 0.9866)
# sensitivity as an average over the case mix (FPG bands)
bands = [(59, 15), (39, 24), (17, 15)]
assert [(d_['n'], d_['x']) for d_ in out['fpg']] == bands and sum(n_ for n_, _ in bands) == tp + fn
mix = sum(n_ / 115 * x_ / n_ for n_, x_ in bands)
print(f'case mix: {" + ".join(f"({n_}/115)({x_}/{n_})" for n_, x_ in bands)} = {mix:.4f} = 54/115; '
      f'band shares {[round(n_ / 115, 3) for n_, _ in bands]}')
assert abs(mix - 54 / 115) < 1e-12 and [round(n_ / 115, 3) for n_, _ in bands] == [0.513, 0.339, 0.148]
# verification bias in expected counts: every positive verified, a tenth of the negatives
e_se = tp / (tp + 0.1 * fn)
e_sp = 0.1 * tn / (0.1 * tn + fp)
print(f'expected counts under the verification rule: sens {tp}/({tp} + {0.1 * fn:.1f}) = {e_se:.3f}; '
      f'spec {0.1 * tn:.1f}/({0.1 * tn:.1f} + {fp}) = {e_sp:.3f}; verified negatives about {0.1 * (fn + tn):.0f}')
assert (round(e_se, 3), round(e_sp, 3)) == (0.899, 0.880) and round(0.1 * (fn + tn)) == 190
# the sample-size formula n = z^2 p (1 - p) / h^2
assert int(np.ceil(1.96 ** 2 * m['sens'] * (1 - m['sens']) / 0.05 ** 2)) == 383
assert int(np.ceil(1.96 ** 2 * m['sens'] * (1 - m['sens']) / 0.10 ** 2)) == 96

print('-- Worked problems')
# Problem 1: the cut-off 6.0%
T6 = A1 >= 6.0 - 1e-9
c6 = sc.cells(T6, D)
m6 = sc.measures(*c6)
w_se, w_sp = pr.wilson(c6[0], c6[0] + c6[2]), pr.wilson(c6[3], c6[3] + c6[1])
print(f'P1: HbA1c >= 6.0: TP {c6[0]} FP {c6[1]} FN {c6[2]} TN {c6[3]}; test+ {c6[0] + c6[1]}, test- {c6[2] + c6[3]}; '
      f'sens {m6["sens"]:.4f} ({w_se[0]:.3f}, {w_se[1]:.3f}), spec {m6["spec"]:.4f} ({w_sp[0]:.3f}, {w_sp[1]:.3f}), '
      f'FNR {1 - m6["sens"]:.4f}, FPR {1 - m6["spec"]:.4f}, accuracy {m6["acc"]:.4f} ({c6[0] + c6[3]}/{N}); '
      f'weighted {m["prev"]:.4f} x {m6["sens"]:.4f} + {1 - m["prev"]:.4f} x {m6["spec"]:.4f} = '
      f'{m["prev"] * m6["sens"] + (1 - m["prev"]) * m6["spec"]:.4f}')
assert c6 == (86, 217, 29, 1643) and c6[0] + c6[3] == 1729 and c6[0] + c6[1] == 303 and c6[2] + c6[3] == 1672
assert (round(m6['sens'], 4), round(m6['spec'], 4), round(m6['acc'], 4)) == (0.7478, 0.8833, 0.8754)
assert (round(1 - m6['sens'], 4), round(1 - m6['spec'], 4)) == (0.2522, 0.1167)
assert (round(w_se[0], 3), round(w_se[1], 3), round(w_sp[0], 3), round(w_sp[1], 3)) == (0.661, 0.818, 0.868, 0.897)
assert abs(m['prev'] * m6['sens'] + (1 - m['prev']) * m6['spec'] - m6['acc']) < 1e-12
assert c6[0] - tp == 32 and c6[1] - fp == 192

# Problem 2: numbers of cases and non-cases for a given margin
z2 = 1.96 ** 2
n_sp = z2 * m['spec'] * (1 - m['spec']) / 0.005 ** 2
n_se6 = z2 * m6['sens'] * (1 - m6['sens']) / 0.05 ** 2
print(f'P2: spec {m["spec"]:.4f} within 0.005: p(1-p) = {m["spec"] * (1 - m["spec"]):.5f}, n = {n_sp:.1f} -> {int(np.ceil(n_sp))} '
      f'non-cases, {int(np.ceil(np.ceil(n_sp) / (1 - m["prev"])))} adults; sens {m6["sens"]:.4f} within 0.05: p(1-p) = '
      f'{m6["sens"] * (1 - m6["sens"]):.4f}, n = {n_se6:.1f} -> {int(np.ceil(n_se6))} cases, '
      f'{int(np.ceil(np.ceil(n_se6) / m["prev"]))} adults; half-width of spec with 1860: '
      f'{1.96 * np.sqrt(m["spec"] * (1 - m["spec"]) / 1860):.4f}')
assert (int(np.ceil(n_sp)), int(np.ceil(np.ceil(n_sp) / (1 - m['prev'])))) == (2038, 2165)
assert (int(np.ceil(n_se6)), int(np.ceil(np.ceil(n_se6) / m['prev']))) == (290, 4981)
assert round(1.96 * np.sqrt(m['spec'] * (1 - m['spec']) / 1860), 4) == 0.0052

# Problem 3: the Begg-Greenes correction on one verified sample (seed 0)
g = np.random.default_rng(0)
V = T | (g.random(len(T)) < 0.10)
a, b, c, d = sc.cells(T[V], D[V])
pT = (tp + fp) / N
pD_T, pD_nT = a / (a + b), c / (c + d)
num_se, den_se = pT * pD_T, pT * pD_T + (1 - pT) * pD_nT
num_sp, den_sp = (1 - pT) * (1 - pD_nT), (1 - pT) * (1 - pD_nT) + pT * (1 - pD_T)
print(f'P3: verified {a + b + c + d}: TP {a}, FP {b}, FN {c}, TN {d}; naive sens {a}/{a + c} = {a / (a + c):.3f}, '
      f'spec {d}/{d + b} = {d / (d + b):.4f}; P(T+) = {tp + fp}/{N} = {pT:.4f}; P(D|T+) = {a}/{a + b} = {pD_T:.4f}; '
      f'P(D|T-) = {c}/{c + d} = {pD_nT:.4f}; sens = {num_se:.5f}/{den_se:.5f} = {num_se / den_se:.4f}; '
      f'spec = {num_sp:.5f}/{den_sp:.5f} = {num_sp / den_sp:.4f}; (1-pT) P(D|T-) = {(1 - pT) * pD_nT:.5f}; '
      f'pT (1 - P(D|T+)) = {pT * (1 - pD_T):.5f}; estimated cases per 1,975: {N * den_se:.1f}')
assert (a, b, c, d) == (54, 25, 6, 192)
assert (round(a / (a + c), 3), round(d / (d + b), 4)) == (0.900, 0.8848)
assert (round(pT, 4), round(pD_T, 4), round(pD_nT, 4)) == (0.0400, 0.6835, 0.0303)
assert (round(num_se, 5), round((1 - pT) * pD_nT, 5), round(den_se, 5), round(num_se / den_se, 4)) == (0.02734, 0.02909, 0.05643, 0.4845)
assert (round(num_sp, 5), round(pT * (1 - pD_T), 5), round(den_sp, 5), round(num_sp / den_sp, 4)) == (0.93091, 0.01266, 0.94357, 0.9866)
assert round(N * den_se, 1) == 111.5

# Problem 4: the sensitivity under another case mix
alt = [0.2, 0.3, 0.5]
alt_se = sum(w_ * x_ / n_ for w_, (n_, x_) in zip(alt, bands))
print(f'P4: band sensitivities {[round(x_ / n_, 4) for n_, x_ in bands]}; mix {alt}: '
      f'{" + ".join(f"{w_} x {x_ / n_:.4f}" for w_, (n_, x_) in zip(alt, bands))} = {alt_se:.4f}; '
      f'terms {[round(w_ * x_ / n_, 4) for w_, (n_, x_) in zip(alt, bands)]}')
assert [round(x_ / n_, 4) for n_, x_ in bands] == [0.2542, 0.6154, 0.8824]
assert [round(w_ * x_ / n_, 4) for w_, (n_, x_) in zip(alt, bands)] == [0.0508, 0.1846, 0.4412]
assert round(alt_se, 4) == 0.6766 and round(100 * (alt_se - 54 / 115)) == 21
# further hand arithmetic shown on the page
n_dis, n_hea = tp + fn, fp + tn
assert (n_dis, n_hea, N) == (115, 1860, 1975) and round(n_dis / (N + n_hea), 4) == 0.0300 and N + n_hea == 3835
assert round(np.ceil(n_sp) * N / n_hea, 2) == 2164.01 and round(np.ceil(n_se6) * N / n_dis, 1) == 4980.4
assert round(z2 * m['spec'] * (1 - m['spec']), 5) == 0.05094 and round(z2 * m6['sens'] * (1 - m6['sens']), 4) == 0.7245
assert round(m['spec'] * (1 - m['spec']), 5) == 0.01326 and round(m6['sens'] * (1 - m6['sens']), 4) == 0.1886
assert round(round(pD_nT, 4) * (fn + tn), 1) == 57.4 and (round(1 - pD_nT, 4), round(1 - pD_T, 4)) == (0.9697, 0.3165)
assert round(tp / (tp + fp), 4) == 0.6835 and round(tn / (tn + fn), 4) == 0.9678

print('-- Independent review (Nov 2026)')
# the direction of verification bias: apparent sensitivity TP v+/(TP v+ + FN v-) and apparent
# specificity TN v-/(TN v- + FP v+), for verification rates v+ > v- (expected counts)
for vp, vm in [(1.0, 0.1), (0.9, 0.5), (0.6, 0.59), (0.3, 0.01)]:
    ap_se = tp * vp / (tp * vp + fn * vm)
    ap_sp = tn * vm / (tn * vm + fp * vp)
    assert ap_se > m['sens'] and ap_sp < m['spec']
    print(f'  v+ = {vp}, v- = {vm}: apparent sens {ap_se:.3f} (true {m["sens"]:.3f}), apparent spec {ap_sp:.3f} (true {m["spec"]:.3f})')
assert abs(tp * 1.0 / (tp * 1.0 + fn * 0.1) - e_se) < 1e-12 and abs(tn * 0.1 / (tn * 0.1 + fp * 1.0) - e_sp) < 1e-12
# equal rates give no bias; reversed rates reverse it
assert abs(tp * 0.4 / (tp * 0.4 + fn * 0.4) - m['sens']) < 1e-12
assert tp * 0.2 / (tp * 0.2 + fn * 0.8) < m['sens'] and tn * 0.8 / (tn * 0.8 + fp * 0.2) > m['spec']
