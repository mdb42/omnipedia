"""Numbers for the Library article data-science-lifecycle.

The worked walk-through maps the Applied Statistics unit Screening and Diagnostic Tests (HbA1c as
a screen for a diabetic fasting glucose in NHANES 2017-2018 adults) onto the phases of CRISP-DM.
It reuses that unit's data code, tools/experiments/applied-statistics/screendata.py, which
downloads the CDC files once and checks each against a pinned SHA-256 hash.

1. Data understanding and preparation: the rows kept at each step from the raw files to the
   1,975 adults of the screening population (the steps of screendata.nhanes_glycemia, counted one
   at a time).
2. Modeling: the HbA1c cut-off as the model; the empirical AUC (Mann-Whitney) and the cut-off
   that maximizes Youden's index, beside the ADA's diagnostic cut-off of 6.5%.
3. Evaluation at 6.5%: the 2 x 2 table, sensitivity, specificity, PPV and NPV.
4. Deployment and monitoring under a change of population. The screen is applied to two age
   groups of the same survey as if each were a new clinic: the share of positive results (which
   a deployed system can monitor without knowing anyone's fasting glucose), the apparent and the
   Rogan-Gladen corrected prevalence, and the PPV observed against the PPV that Bayes' theorem
   predicts from the overall sensitivity and specificity. Then a pure label shift, computed
   exactly: the positive rate and PPV at prevalences of 2%, 5.8% (the survey) and 15%.

Run: python tools/experiments/data-science/data-science-lifecycle.py
"""
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
from dsdata import save  # noqa: E402
import screendata as scd  # noqa: E402
import statdata as sd  # noqa: E402

out = {}

# ---- 1. rows kept at each preparation step ---------------------------------------------------
demo = sd.read_xpt('DEMO_J.xpt')
glu = sd.read_xpt('GLU_J.xpt')
ghb = sd.read_xpt('GHB_J.xpt')
diq = sd.read_xpt('DIQ_J.xpt')
steps = [('participants in the demographics file', len(demo))]
m = demo[['SEQN', 'RIDAGEYR', 'RIDEXPRG']].merge(glu, on='SEQN')
steps.append(('in the fasting glucose file', len(m)))
m = m[m.WTSAF2YR > 0]
steps.append(('fasted 8 to 24 hours (fasting weight above zero)', len(m)))
m = m[m.LBXGLU.notna()]
steps.append(('with a fasting glucose result', len(m)))
m = m[m.RIDAGEYR >= 18]
steps.append(('aged 18 or over', len(m)))
m = m[m.RIDEXPRG != 1]
steps.append(('not pregnant', len(m)))
m = m.merge(ghb, on='SEQN')
m = m[m.LBXGH.notna()]
steps.append(('with an HbA1c result', len(m)))
m = m.merge(diq[['SEQN', 'DIQ010']], on='SEQN', how='left')
m = m[m.DIQ010.isin([1, 2, 3])]
steps.append(('answered the diabetes question (yes, no or borderline)', len(m)))
m = m[m.DIQ010.isin([2, 3])]
steps.append(('never told they have diabetes', len(m)))
out['steps'] = steps
for lab, n in steps:
    print(f'{n:6,d}  {lab}')

u = scd.screening_population()
assert len(u) == steps[-1][1], (len(u), steps[-1][1])
n = len(u)
D = u.dis.to_numpy().astype(bool)
P = u.pos.to_numpy().astype(bool)
out['n'] = n
out['diabetic_fpg'] = int(D.sum())
out['prevalence'] = D.mean()
out['hashes'] = {k: v[1] for k, v in sd.NHANES.items() if k in
                 ('DEMO_J.xpt', 'GLU_J.xpt', 'GHB_J.xpt', 'DIQ_J.xpt')}
print(f'screening population {n}, FPG >= 126: {D.sum()} ({D.mean():.4f})')

# ---- 2. the cut-off as a model -------------------------------------------------------------
a1c = u.a1c.to_numpy()
auc = scd.auc_mw(a1c, D)[0]
cuts = np.unique(a1c)
best = None
for c in cuts:
    pos = a1c >= c - 1e-9
    se = (pos & D).sum() / D.sum()
    sp = (~pos & ~D).sum() / (~D).sum()
    j = se + sp - 1
    if best is None or j > best[0]:
        best = (j, c, se, sp)
out['auc'] = auc
out['youden'] = {'J': best[0], 'cut': best[1], 'se': best[2], 'sp': best[3]}
print(f'AUC of HbA1c = {auc:.3f}; Youden-best cut-off {best[1]:.1f}% '
      f'(sensitivity {best[2]:.3f}, specificity {best[3]:.3f}, J {best[0]:.3f})')

# ---- 3. evaluation at the ADA cut-off ------------------------------------------------------
tp = int((P & D).sum()); fp = int((P & ~D).sum())
fn = int((~P & D).sum()); tn = int((~P & ~D).sum())
se, sp = tp / (tp + fn), tn / (tn + fp)
ppv_, npv_ = tp / (tp + fp), tn / (tn + fn)
out['table'] = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'se': se, 'sp': sp, 'ppv': ppv_,
                'npv': npv_, 'pos_rate': P.mean()}
print(f'2x2 at 6.5%: TP {tp} FP {fp} FN {fn} TN {tn}; sensitivity {se:.3f}, specificity {sp:.4f}, '
      f'PPV {ppv_:.3f}, NPV {npv_:.4f}; positive rate {P.mean():.4f}')


# ---- 4. deployment to a different population ----------------------------------------------
def rogan_gladen(apparent, se, sp):
    return (apparent + sp - 1) / (se + sp - 1)


groups = {}
for lo, hi, lab in [(18, 39, '18-39'), (60, 80, '60 and over')]:
    g = (u.age >= lo) & (u.age <= hi)
    d, p = D[g], P[g]
    prev = d.mean()
    obs_ppv = (p & d).sum() / p.sum()
    pred_ppv = scd.ppv(prev, se, sp)
    rec = {'n': int(g.sum()), 'cases': int(d.sum()), 'prevalence': prev, 'positives': int(p.sum()),
           'pos_rate': p.mean(), 'true_pos': int((p & d).sum()),
           'rogan_gladen': rogan_gladen(p.mean(), se, sp), 'ppv_observed': obs_ppv,
           'ppv_predicted': pred_ppv, 'se_group': (p & d).sum() / d.sum(),
           'sp_group': (~p & ~d).sum() / (~d).sum()}
    groups[lab] = rec
    print(f"age {lab}: n {rec['n']}, cases {rec['cases']} (prevalence {prev:.4f}); positives "
          f"{rec['positives']} (rate {rec['pos_rate']:.4f}); Rogan-Gladen prevalence "
          f"{rec['rogan_gladen']:.4f}; PPV observed {obs_ppv:.3f}, predicted {pred_ppv:.3f}; "
          f"group sensitivity {rec['se_group']:.3f}, specificity {rec['sp_group']:.4f}")
out['groups'] = groups

shift = []
for prev in (0.02, D.mean(), 0.15):
    pos_rate = se * prev + (1 - sp) * (1 - prev)
    shift.append({'prevalence': prev, 'pos_rate': pos_rate, 'ppv': scd.ppv(prev, se, sp),
                  'npv': scd.npv(prev, se, sp)})
    print(f'label shift: prevalence {prev:.4f} -> positive rate {pos_rate:.4f}, '
          f'PPV {scd.ppv(prev, se, sp):.3f}, NPV {scd.npv(prev, se, sp):.4f}')
out['label_shift'] = shift

# ---- Review pass (Nov 2026): worked problems ------------------------------------------------
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from fractions import Fraction as F  # noqa: E402
Z975, Z95, Z80 = 1.959964, 1.644854, 0.841621
rev = {}


def wilson(k, n, z=Z975):
    ph = k / n
    c = (ph + z * z / (2 * n)) / (1 + z * z / n)
    h = z / (1 + z * z / n) * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n))
    return c - h, c + h


# Problem 1: how sure is the evaluation? Wilson 95% intervals for the four rates at 6.5%.
w = {'se': wilson(tp, tp + fn), 'sp': wilson(tn, tn + fp), 'ppv': wilson(tp, tp + fp), 'npv': wilson(tn, tn + fn)}
rev['wilson'] = w
print('Wilson 95%: ' + '; '.join(f'{k} {lo:.3f} to {hi:.3f}' for k, (lo, hi) in w.items()))
assert [round(v, 3) for v in w['se']] == [0.381, 0.560]
assert [round(v, 3) for v in w['sp']] == [0.980, 0.991]
assert [round(v, 3) for v in w['ppv']] == [0.575, 0.776]
assert [round(v, 3) for v in w['npv']] == [0.959, 0.975]

# Problem 2: the Rogan-Gladen estimate in the young group, with the binomial uncertainty of its
# positive rate only (sensitivity and specificity treated as known).
SE, SP = F(tp, tp + fn), F(tn, tn + fp)
g = groups['18-39']
a = F(g['positives'], g['n'])
rg = (a + SP - 1) / (SE + SP - 1)
lo_a, hi_a = wilson(g['positives'], g['n'])
rg_lo = (lo_a + float(SP) - 1) / float(SE + SP - 1)
rg_hi = (hi_a + float(SP) - 1) / float(SE + SP - 1)
rev['rg_young'] = {'apparent': float(a), 'fpr_overall': float(1 - SP), 'rg': float(rg), 'apparent_ci': (lo_a, hi_a),
                   'rg_ci': (rg_lo, rg_hi)}
print(f'young: apparent {float(a):.5f} vs overall FPR {float(1 - SP):.5f}; RG {float(rg):.5f}; '
      f'apparent 95% {lo_a:.4f} to {hi_a:.4f}; RG {rg_lo:.4f} to {rg_hi:.4f}')
assert round(float(a), 4) == 0.0135 and round(float(1 - SP), 4) == 0.0134 and round(float(rg), 4) == 0.0000 and rg > 0
slope = 1 / (SE + SP - 1)
neg_young = g['n'] - g['cases']; fp_young = g['positives'] - g['true_pos']
print(f'RG slope {float(slope):.3f}; a - (1 - Sp) = {float(a - (1 - SP)):.6f}; young non-cases {neg_young}, false positives '
      f'{fp_young}, expected at the overall rate {float(neg_young * (1 - SP)):.2f}')
assert round(float(slope), 2) == 2.19 and round(float(a - (1 - SP)), 5) == 0.00002
assert (neg_young, fp_young) == (731, 4) and round(float(neg_young * (1 - SP)), 2) == 9.83
assert round(lo_a, 4) == 0.0073 and round(hi_a, 4) == 0.0246 and round(rg_lo, 3) == -0.013 and round(rg_hi, 4) == 0.0245

# Problem 3: how many screened people per period does the monitor need? One-sided test of the
# positive rate against the known baseline 79/1,975, 5% level, 80% power, under label shift.
p0 = float(F(tp + fp, n))
need = {}
slope_prev = float(SE + SP - 1)
prev0 = float(D.mean())
for prev in (0.10, 0.15, 0.03, 2 * prev0 - 0.03, 0.0):
    p1 = float(SE) * prev + float(1 - SP) * (1 - prev)
    nn = ((Z95 * math.sqrt(p0 * (1 - p0)) + Z80 * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2
    need[prev] = {'p1': p1, 'n': math.ceil(nn)}
    print(f'label shift to prevalence {prev:.2f}: positive rate {p1:.4f} against {p0:.4f}; n = {math.ceil(nn)}')
rev['monitor_n'] = {str(k): v for k, v in need.items()}
assert round(need[0.10]['p1'], 4) == 0.0591 and need[0.10]['n'] == 747
assert round(need[0.15]['p1'], 4) == 0.0819 and need[0.15]['n'] == 175
assert round(need[0.03]['p1'], 4) == 0.0271 and need[0.03]['n'] == 1272
assert round(need[0.15]['p1'] / p0, 2) == 2.05 and round(need[0.03]['n'] / need[0.15]['n'], 1) == 7.3
# equal-size changes: the rate moves (Se + Sp - 1) times the change in prevalence in either direction
up = 2 * prev0 - 0.03
print(f'slope {slope_prev:.3f}; rise to {up:.4f}: rate {need[up]["p1"]:.4f}, n {need[up]["n"]}; '
      f'prevalence 0: rate {need[0.0]["p1"]:.4f}, n {need[0.0]["n"]}')
assert round(slope_prev, 3) == 0.456 and round(up * 100, 2) == 8.65
assert round(need[up]['p1'] * 100, 2) == 5.29 and need[up]['n'] == 1574
assert round(need[0.0]['p1'] * 100, 2) == 1.34 and need[0.0]['n'] == 250
assert round((need[0.15]['p1'] - p0) * 100, 1) == 4.2 and round((0.15 - prev0) * 100, 1) == 9.2
assert round((prev0 - 0.03) * 100, 1) == 2.8 and round((p0 - need[0.0]['p1']) * 100, 2) == 2.66
assert round((p0 - need[0.03]['p1']) * 100, 1) == 1.3
out['review'] = rev

save('data-science-lifecycle', out)
