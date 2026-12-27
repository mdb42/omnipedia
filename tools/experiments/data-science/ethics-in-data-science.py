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

# ---- Review pass (Nov 2026): worked problems ------------------------------------------------
print('\n== Review pass (Nov 2026)')
from fractions import Fraction as F  # noqa: E402
import math  # noqa: E402
rev = {}

# Problem 1: Kleinberg et al.'s identity (1 - p) x = p (1 - y) for a calibrated score, where x and
# y are the mean scores of people without and with the outcome. For a score equal to the true
# risk S ~ Beta(a, b): E[(1-Y) S] = E[S(1-S)] = E[Y (1-S)] = ab / ((a+b)(a+b+1)), exactly.
exact_bal = {}
for g, (a, b) in GROUPS.items():
    p = F(a, a + b)
    v = F(a * b, (a + b) * (a + b + 1))
    x, y = v / (1 - p), 1 - v / p
    exact_bal[g] = {'p': p, 'E_s1ms': v, 'x': x, 'y': y}
    print(f'group {g}: p = {p}, E[S(1-S)] = {v}, mean score without outcome x = {x} = {float(x):.4f}, '
          f'with outcome y = {y} = {float(y):.4f}')
assert exact_bal['A']['x'] == F(1, 4) and exact_bal['A']['y'] == F(3, 8)
assert exact_bal['B']['x'] == F(4, 9) and exact_bal['B']['y'] == F(5, 9)
for g in GROUPS:   # the simulated medians agree with the exact values to three decimals
    f_ = out['fairness'][g]
    assert round(f_['mean_score_neg']['median'], 3) == round(float(exact_bal[g]['x']), 3)
    assert round(f_['mean_score_pos']['median'], 3) == round(float(exact_bal[g]['y']), 3)
rev['balance_exact'] = {g: {k: float(v) for k, v in d.items()} for g, d in exact_bal.items()}

# Problem 2: Chouldechova's identity on integer counts. 1,000 people per group, base rates 0.3 and
# 0.5, the same PPV (0.6) and FNR (0.4) in both.
cnt = {}
for g, pos in (('A', 300), ('B', 500)):
    tp = pos * 6 // 10; fn = pos - tp
    fp = tp * 4 // 6                     # PPV = tp / (tp + fp) = 0.6
    tn = 1000 - pos - fp
    ppv, fnr, fpr = F(tp, tp + fp), F(fn, pos), F(fp, fp + tn)
    pr = F(pos, 1000)
    assert ppv == F(3, 5) and fnr == F(2, 5)
    assert fpr == pr / (1 - pr) * (1 - ppv) / ppv * (1 - fnr)       # the identity, exactly
    cnt[g] = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'fpr': fpr, 'flagged': F(tp + fp, 1000)}
    print(f'group {g}: TP {tp} FP {fp} FN {fn} TN {tn}; FPR {fpr} = {float(fpr):.4f}; flagged {float(cnt[g]["flagged"]):.2f}')
assert cnt['A']['fpr'] == F(12, 70) and cnt['B']['fpr'] == F(2, 5)
assert (cnt['A']['tp'], cnt['A']['fp'], cnt['A']['tn']) == (180, 120, 580)
assert (cnt['B']['tp'], cnt['B']['fp'], cnt['B']['tn']) == (300, 200, 300)
assert round(float(cnt['B']['fpr'] / cnt['A']['fpr']), 2) == 2.33
# equal FPR instead: keep A's counts, give B the FPR 12/70 with its FNR 0.4 -> B's PPV
fp_b = F(12, 70) * 500
ppv_b = F(300) / (300 + fp_b)
print(f'equal FPR at FNR 0.4: group B FP {float(fp_b):.2f}, PPV {float(ppv_b):.4f}')
assert round(float(fp_b), 2) == 85.71 and round(float(ppv_b), 3) == 0.778
rev['chouldechova_counts'] = {g: {k: float(v) for k, v in d.items()} for g, d in cnt.items()}
rev['chouldechova_counts']['B_equal_fpr_ppv'] = float(ppv_b)

# Problem 3: unequal ZIP codes. Shares q_z (an illustration, not Cambridge's), N = 54,805 people,
# 73,000 sex-by-date cells per ZIP. A person in ZIP z is unique when none of the other N - 1 falls
# in the same cell, which has probability (1 - q_z/73,000)^(N-1); overall = sum_z q_z P(unique | z).
Q = [F(40, 100), F(25, 100), F(15, 100), F(12, 100), F(8, 100)]
C = 73000
per_zip = [(1 - float(q) / C) ** (N - 1) for q in Q]   # a given cell holds a random person with probability q/C
overall = math.fsum(float(q) * u for q, u in zip(Q, per_zip))
uniform = (1 - 1 / (5 * C)) ** (N - 1)
print('unequal ZIPs: unique share by ZIP ' + ', '.join(f'{float(q):.2f}: {u:.4f}' for q, u in zip(Q, per_zip))
      + f'; overall {overall:.4f} against {uniform:.4f} with equal ZIPs')
# simulation check, 30 seeds
sim = []
for seed in SEEDS:
    rng = np.random.default_rng(500 + seed)
    zc = rng.choice(5, N, p=[float(q) for q in Q])
    sex = rng.integers(0, 2, N); dob = rng.integers(0, DAYS * YEARS, N)
    code = (zc * 2 + sex) * (DAYS * YEARS) + dob
    _, inv, counts = np.unique(code, return_inverse=True, return_counts=True)
    u = counts[inv] == 1
    sim.append([u[zc == z].mean() for z in range(5)] + [u.mean()])
sim_med = np.median(np.array(sim), axis=0)
print('simulated medians by ZIP and overall: ' + ', '.join(f'{v:.4f}' for v in sim_med))
assert [round(u, 3) for u in per_zip] == [0.741, 0.829, 0.893, 0.914, 0.942]
assert round(overall, 3) == 0.822 and round(uniform, 3) == 0.861
assert all(abs(s - e) < 0.005 for s, e in zip(sim_med, per_zip + [overall]))
# k-anonymity of the year-of-birth release: the smallest cell in each simulated equal-ZIP town
kmin = []
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    zc = rng.integers(0, ZIPS, N); sex = rng.integers(0, 2, N); dob = rng.integers(0, DAYS * YEARS, N)
    code = (zc * 2 + sex) * YEARS + dob // DAYS
    kmin.append(np.bincount(code, minlength=ZIPS * 2 * YEARS).min())
kq1, kmed, kq3 = np.percentile(kmin, [25, 50, 75])
print(f'year-of-birth release: smallest cell median {kmed:.1f} (IQR {kq1:.1f} to {kq3:.1f}), range {min(kmin)} to {max(kmin)}')
assert kmed == 33 and (min(kmin), max(kmin)) == (27, 36)
rev['unequal_zips'] = {'shares': [float(q) for q in Q], 'per_zip': per_zip, 'overall': overall,
                       'uniform': uniform, 'sim_median': sim_med.tolist()}
rev['k_year_release'] = {'median': kmed, 'q1': kq1, 'q3': kq3, 'min': int(min(kmin)), 'max': int(max(kmin))}
out['review'] = rev

# ---- Fix round (Dec 2026): asserts for page values printed above but not yet checked -----------
print('\n== Fix round (Dec 2026): page values asserted')
def r(v, n):
    return round(float(v), n)
U = out['uniqueness']
assert [r(U[k]['median'], 3) for k in ('ZIP, sex, date of birth', 'ZIP, date of birth', 'sex, date of birth',
                                       'ZIP, sex, year of birth')] == [0.861, 0.741, 0.472, 0.0]
assert [r(U[k]['expected'], 3) for k in ('ZIP, sex, date of birth', 'ZIP, date of birth', 'sex, date of birth',
                                         'ZIP, sex, year of birth')] == [0.861, 0.741, 0.472, 0.0]
assert r(N / (ZIPS * 2 * YEARS), 0) == 55                     # "about 55 per combination"
# single fields: date of birth alone, ZIP alone, sex alone (expected share unique, same formula as `expected`)
dob_only = float(np.exp(-(N - 1) / (DAYS * YEARS)))
dob_only_exact = (1 - 1 / (DAYS * YEARS)) ** (N - 1)
assert r(dob_only, 3) == 0.223 and r(dob_only_exact, 3) == 0.223
assert np.exp(-(N - 1) / ZIPS) == 0.0 and np.exp(-(N - 1) / 2) == 0.0
print(f'date of birth alone: expected unique {dob_only_exact:.4f}; ZIP or sex alone: 0')
# e^-1 bound: rows with K >= N have expected share > 1/e, and (1 - 1/K)^(K-1) > 1/e
for k, rec in U.items():
    K = rec['combinations']
    if K >= N:
        assert (1 - 1 / K) ** (N - 1) > math.exp(-1) and (1 - 1 / K) ** (K - 1) > math.exp(-1)
print('e^-1 bound holds for every row with K >= N')
# fairness table medians (also in the opening)
FA, FB = out['fairness']['A'], out['fairness']['B']
tab = {'A': [0.286, 0.109, 0.594, 0.062, 0.774, 0.250, 0.375], 'B': [0.500, 0.500, 0.637, 0.363, 0.364, 0.444, 0.556]}
keys6 = ('base', 'flagged', 'ppv', 'fpr', 'fnr', 'mean_score_neg', 'mean_score_pos')
for g, vals in tab.items():
    assert [r(out['fairness'][g][k]['median'], 3) for k in keys6] == vals
    assert all(out['fairness'][g][k]['q3'] - out['fairness'][g][k]['q1'] <= 0.01 for k in keys6)   # IQR <= 0.01
    assert out['fairness'][g]['identity_gap']['median'] < 1e-12
ratio = FB['fpr']['median'] / FA['fpr']['median']
assert r(ratio, 1) == 5.8 and ratio < 6                         # "almost six times"
gap = max(abs(exact[g][k] - out['fairness'][g][k]['median']) for g in GROUPS for k in ('ppv', 'fpr', 'fnr'))
assert gap < 0.003
assert (r(exact['A']['ppv'], 3), r(exact['A']['fpr'], 4), r(exact['A']['fnr'], 3)) == (0.592, 0.0625, 0.773)
E = out['equal_fpr']
assert (r(E['t_B']['median'], 3), r(E['ppv_B']['median'], 3), r(E['fnr_B']['median'], 3),
        r(E['flagged_B']['median'], 3)) == (0.694, 0.767, 0.794, 0.135)
assert (r(E['ppv_B']['median'], 2), r(FA['ppv']['median'], 2), r(E['fnr_B']['median'], 2)) == (0.77, 0.59, 0.79)  # caption
assert (r(cnt['A']['flagged'], 2), r(cnt['B']['flagged'], 2)) == (0.30, 0.50)                    # Problem 2
assert r(2 * C / N, 2) == 2.66                                  # Problem 3: 2C/(M + 1) with M = N - 1
print(f'fairness table, IQRs, ratio {ratio:.2f}, exact gap {gap:.4f}, equal-FPR line, Problem 2 and 3 values asserted')

save('ethics-in-data-science', out)
