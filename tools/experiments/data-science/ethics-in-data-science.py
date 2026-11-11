"""Numbers for the Library article ethics-in-data-science. Synthetic data only.

1. Re-identification by quasi-identifiers, after Sweeney (2000). A synthetic town of 54,805
   people (the number of voters on the 1997 Cambridge, Massachusetts list that Sweeney bought),
   with five ZIP codes, two sexes and dates of birth spread uniformly over 100 years of 365 days
   (the ranges Sweeney gives for that list), all independent. For several combinations of fields,
   the share of people whose combination is unique in the town. 30 seeds; median and IQR, and the
   value expected under the same assumptions, exp(-(N - 1)/K) for K equally likely combinations.
   Real populations are not uniform, so the numbers illustrate the arithmetic, not Cambridge.
2. Fairness criteria under different base rates, after Kleinberg, Mullainathan and Raghavan (2016)
   and Chouldechova (2017). Two groups, A and B, of 50,000 people each. Each person's true risk
   s is drawn from Beta(2, 5) in group A (mean 2/7) and Beta(4, 4) in group B (mean 1/2); the
   outcome is Bernoulli(s); the score given to the decision maker is s itself, so it is
   calibrated within each group by construction. Flag people with score >= 0.5. Per group: base
   rate, share flagged, PPV, false positive rate (FPR), false negative rate (FNR), the mean score
   of people without and with the outcome (Kleinberg et al.'s balance conditions), the largest
   calibration gap over ten score bins, and Chouldechova's identity
   FPR = p/(1-p) * (1-PPV)/PPV * (1-FNR) checked on the counts. Then group-specific thresholds
   that give group B the FPR of group A at 0.5, and what that does to PPV and FNR.
   30 seeds; median and IQR.

Run: python tools/experiments/data-science/ethics-in-data-science.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

SEEDS = range(30)
out = {}


def miqr(v):
    v = np.asarray(v, float)
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    return {'median': med, 'q1': q1, 'q3': q3}


# ---- 1. uniqueness ------------------------------------------------------------------------
N, ZIPS, DAYS, YEARS = 54805, 5, 365, 100
keys = {
    'ZIP, sex, date of birth': ('zip', 'sex', 'dob'),
    'sex, date of birth': ('sex', 'dob'),
    'ZIP, sex, year of birth': ('zip', 'sex', 'year'),
    'ZIP, date of birth': ('zip', 'dob'),
}
sizes = {'zip': ZIPS, 'sex': 2, 'dob': DAYS * YEARS, 'year': YEARS}
uniq = {k: [] for k in keys}
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    cols = {'zip': rng.integers(0, ZIPS, N), 'sex': rng.integers(0, 2, N),
            'dob': rng.integers(0, DAYS * YEARS, N)}
    cols['year'] = cols['dob'] // DAYS
    for k, fields in keys.items():
        code = np.zeros(N, dtype=np.int64)
        for f in fields:
            code = code * sizes[f] + cols[f]
        _, inv, counts = np.unique(code, return_inverse=True, return_counts=True)
        uniq[k].append((counts[inv] == 1).mean())
out['uniqueness'] = {}
for k, fields in keys.items():
    K = int(np.prod([sizes[f] for f in fields]))
    expected = float(np.exp(-(N - 1) / K))
    rec = miqr(uniq[k]) | {'combinations': K, 'expected': expected}
    out['uniqueness'][k] = rec
    print(f"unique on {k:26s}: K = {K:>9,d}, median {rec['median']:.4f} "
          f"(IQR {rec['q1']:.4f} to {rec['q3']:.4f}), expected {expected:.4f}")


# ---- 2. fairness ----------------------------------------------------------------------------
def rates(score, y, t):
    flag = score >= t
    tp = np.sum(flag & y); fp = np.sum(flag & ~y)
    fn = np.sum(~flag & y); tn = np.sum(~flag & ~y)
    return {'base': y.mean(), 'flagged': flag.mean(), 'ppv': tp / (tp + fp),
            'fpr': fp / (fp + tn), 'fnr': fn / (fn + tp)}


def calib_gap(score, y, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(score, edges) - 1, 0, bins - 1)
    gaps = [abs(y[idx == b].mean() - score[idx == b].mean()) for b in range(bins) if np.sum(idx == b) >= 200]
    return max(gaps)


GROUPS = {'A': (2, 5), 'B': (4, 4)}
M = 50000
res = {g: {k: [] for k in ('base', 'flagged', 'ppv', 'fpr', 'fnr', 'mean_score_neg', 'mean_score_pos',
                             'calib_gap', 'identity_gap')} for g in GROUPS}
eq = {k: [] for k in ('t_B', 'ppv_B', 'fnr_B', 'fpr_B', 'flagged_B')}
for seed in SEEDS:
    rng = np.random.default_rng(1000 + seed)
    data = {}
    for g, (a, b) in GROUPS.items():
        s = rng.beta(a, b, M)
        y = rng.random(M) < s
        data[g] = (s, y)
        r = rates(s, y, 0.5)
        p = r['base']
        identity = p / (1 - p) * (1 - r['ppv']) / r['ppv'] * (1 - r['fnr'])
        for k in ('base', 'flagged', 'ppv', 'fpr', 'fnr'):
            res[g][k].append(r[k])
        res[g]['mean_score_neg'].append(s[~y].mean())
        res[g]['mean_score_pos'].append(s[y].mean())
        res[g]['calib_gap'].append(calib_gap(s, y))
        res[g]['identity_gap'].append(abs(identity - r['fpr']))
    # threshold for group B giving the FPR group A has at 0.5
    target = rates(*data['A'], 0.5)['fpr']
    sB, yB = data['B']
    neg = np.sort(sB[~yB])
    k = int(np.ceil((1 - target) * len(neg)))       # flag the top share `target` of negatives
    tB = neg[min(k, len(neg) - 1)]
    r = rates(sB, yB, tB)
    eq['t_B'].append(tB)
    for kk in ('ppv', 'fnr', 'fpr', 'flagged'):
        eq[kk + '_B'].append(r[kk])

out['fairness'] = {g: {k: miqr(v) for k, v in res[g].items()} for g in GROUPS}
out['equal_fpr'] = {k: miqr(v) for k, v in eq.items()}
for g in GROUPS:
    f = out['fairness'][g]
    print(f"group {g}: base rate {f['base']['median']:.3f}, flagged {f['flagged']['median']:.3f}, "
          f"PPV {f['ppv']['median']:.3f} (IQR {f['ppv']['q1']:.3f}-{f['ppv']['q3']:.3f}), "
          f"FPR {f['fpr']['median']:.3f} (IQR {f['fpr']['q1']:.3f}-{f['fpr']['q3']:.3f}), "
          f"FNR {f['fnr']['median']:.3f} (IQR {f['fnr']['q1']:.3f}-{f['fnr']['q3']:.3f}); "
          f"mean score of negatives {f['mean_score_neg']['median']:.3f}, of positives "
          f"{f['mean_score_pos']['median']:.3f}; largest calibration gap {f['calib_gap']['median']:.4f}; "
          f"identity gap {f['identity_gap']['median']:.1e}")
e = out['equal_fpr']
print(f"equal FPR: group B threshold {e['t_B']['median']:.3f} (IQR {e['t_B']['q1']:.3f}-{e['t_B']['q3']:.3f}), "
      f"FPR {e['fpr_B']['median']:.3f}, PPV {e['ppv_B']['median']:.3f}, FNR {e['fnr_B']['median']:.3f}, "
      f"flagged {e['flagged_B']['median']:.3f}")

# exact population values for the two Beta distributions at threshold 0.5 (numerical integration)
xs = np.linspace(0, 1, 200001)


def beta_pdf(x, a, b):
    from math import gamma
    return gamma(a + b) / (gamma(a) * gamma(b)) * x ** (a - 1) * (1 - x) ** (b - 1)


exact = {}
for g, (a, b) in GROUPS.items():
    f = beta_pdf(xs, a, b)
    hi = xs >= 0.5
    base = np.trapezoid(xs * f, xs)
    tp = np.trapezoid(np.where(hi, xs * f, 0), xs)
    fp = np.trapezoid(np.where(hi, (1 - xs) * f, 0), xs)
    exact[g] = {'base': base, 'ppv': tp / (tp + fp), 'fpr': fp / (1 - base), 'fnr': 1 - tp / base}
    print(f"exact {g}: base {base:.4f}, PPV {exact[g]['ppv']:.4f}, FPR {exact[g]['fpr']:.4f}, FNR {exact[g]['fnr']:.4f}")
out['exact'] = exact

save('ethics-in-data-science', out)
