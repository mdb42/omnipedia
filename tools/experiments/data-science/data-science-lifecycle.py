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

save('data-science-lifecycle', out)
