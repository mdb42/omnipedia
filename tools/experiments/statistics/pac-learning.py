"""Numbers for the library article `pac-learning` (PAC Learning and Finite Hypothesis Classes),
statistics collection, unit Statistical Learning Theory.

Needs the system Python (NumPy, pandas for the NHANES loader). About 10 seconds (Python 3.13).
Run from the repository root:

    python tools/experiments/statistics/pac-learning.py [--draft]

Data: sltdata.nhanes_a1c(), the unit's 5,210 NHANES 2017-2018 adults with an HbA1c result and an answer
to the diabetes question (806 diagnosed). The adults are a finite population and D is the uniform
distribution on them, so every risk L_D(h) is an exact fraction; a sample S ~ D^m is m draws with
replacement. HbA1c is reported in tenths of a percent, below 20% for everyone, so the threshold class
H = {h_t : t = 0, 1, ..., 200}, h_t(x) = 1{10 x >= t}, is a finite class of 201 classifiers fixed before
any data are seen.

Sections
1. The population: counts, risks of every threshold, the best threshold.
2. Realizable case: labels made by the ADA rule 1{x >= 6.5}. ERM = the smallest consistent threshold.
   Exact distribution of its risk for every m; the bound ln(|H|/delta)/epsilon, the one-threshold bound
   ln(1/delta)/epsilon; 30 seeded runs (116,000,001-116,000,030) at m = 30, 100, 300, 1,000.
3. Agnostic case: the diagnosed labels. Uniform convergence bound sqrt(ln(2|H|/delta)/(2m)) and the ERM
   guarantee; sample sizes; 30 seeded runs (same seeds; one generator per seed, the sample sizes drawn in
   increasing order) of the largest deviation over H and of the ERM's excess risk.
4. Discretization: 64-bit thresholds, d parameters of b bits.
5. Occam bound with a prefix-free code (Elias gamma of the zigzag distance from 6.5%); Kraft's sum.
6. No-free-lunch theorem: exact enumeration on a domain of four points with m = 2.
7. Worked problems.
Writes data/pac-learning.json for the figure.
"""
import itertools
import json
import math
import os
import sys
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402
import sltdata  # noqa: E402

DRAFT = '--draft' in sys.argv
page = Page('pac-learning', allow_missing=DRAFT)
show, text = page.show, page.text

DELTA = Fr(1, 20)
T_MAX = 200                       # thresholds t = 0..200 (tenths of a percent)
H_SIZE = T_MAX + 1
SEEDS = [116_000_000 + s for s in range(1, 31)]


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


# ---------------------------------------------------------------- 1. population
d = sltdata.nhanes_a1c()
codes = sltdata.grid_codes(d.a1c)
y = d.y.to_numpy().astype(int)
N = len(y)
P = int(y.sum())
assert N == 5210 and P == 806
assert codes.min() >= 0 and codes.max() < T_MAX
pos_cnt = np.bincount(codes[y == 1], minlength=T_MAX + 1)
neg_cnt = np.bincount(codes[y == 0], minlength=T_MAX + 1)
all_cnt = pos_cnt + neg_cnt


def risks_counts(pos, neg):
    """errors of h_t for t = 0..200: positives with code < t plus negatives with code >= t."""
    fn = np.concatenate([[0], np.cumsum(pos)])[:T_MAX + 1]
    fp = int(neg.sum()) - np.concatenate([[0], np.cumsum(neg)])[:T_MAX + 1]
    return fn + fp


pop_err = risks_counts(pos_cnt, neg_cnt)              # integers, risk = err / N
t_best = int(np.argmin(pop_err))
err_best = int(pop_err[t_best])
L_best = Fr(err_best, N)
print('population', N, P, 'distinct a1c', len(np.unique(codes)), 'best t', t_best, err_best, float(L_best))
assert t_best == 67 and err_best == 437
L_ada = Fr(int(pop_err[65]), N)
print('risk of the ADA cut 6.5 on diagnosed labels', float(L_ada))

# ---------------------------------------------------------------- 2. realizable case
CUT = 65
yr = (codes >= CUT).astype(int)                        # labels made by the ADA rule
n_below = int((codes < CUT).sum())
n_meet = N - n_below
print('ADA rule: meet', n_meet, 'below', n_below, 'at 6.4:', int(all_cnt[64]), 'at 6.3:', int(all_cnt[63]),
      'at 6.2:', int(all_cnt[62]))


def realizable_risk_dist(m):
    """Exact distribution of the risk of ERM (smallest consistent threshold) at sample size m.
    The ERM threshold is M + 1, M the largest code below 65 in the sample (t = 0 if none), and its risk is
    w(M) = #{population: M < code < 65}/N. P(M <= c) = (1 - w(c))^m."""
    below = [c for c in range(0, CUT) if all_cnt[c] > 0]
    out = {}                                           # risk (Fraction) -> probability (float)
    prev = 0.0
    for c in below:                                    # increasing codes
        w = Fr(int(all_cnt[c + 1:CUT].sum()), N)
        cdf = float((1 - w)) ** m
        p = cdf - prev
        prev = cdf
        out[w] = out.get(w, 0.0) + p
    # no point below 65 in the sample: t = 0, risk = all below / N
    w0 = Fr(n_below, N)
    out[w0] = out.get(w0, 0.0) + (float(1 - w0) ** m)
    return sorted(out.items())


def quantile(dist, q):
    acc = 0.0
    for v, p in dist:
        acc += p
        if acc >= q - 1e-15:
            return v
    return dist[-1][0]


def tail(dist, eps):
    return math.fsum(p for v, p in dist if v > eps)


LN_H_DELTA = math.log(H_SIZE / float(DELTA))           # ln(|H|/delta)
LN_1_DELTA = math.log(1 / float(DELTA))
real_rows = []
for m in (30, 100, 300, 1000):
    dist = realizable_risk_dist(m)
    assert abs(math.fsum(p for _, p in dist) - 1) < 1e-12
    eps_H = LN_H_DELTA / m
    eps_1 = LN_1_DELTA / m
    q95 = quantile(dist, 0.95)
    med = quantile(dist, 0.5)
    pfail = tail(dist, eps_H)
    mean = math.fsum(float(v) * p for v, p in dist)
    rng_risks = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, N, size=m)
        cs = codes[idx]
        below = cs[cs < CUT]
        t = int(below.max()) + 1 if below.size else 0
        rng_risks.append(int(all_cnt[t:CUT].sum()) / N)
    rmed, rq1, rq3 = med_iqr(rng_risks)
    real_rows.append(dict(m=m, eps_H=eps_H, eps_1=eps_1, q95=float(q95), med=float(med), pfail=pfail,
                          mean=mean, sim_med=rmed, sim_q1=rq1, sim_q3=rq3))
    print(f'realizable m={m}: bound {eps_H:.4f} one-threshold {eps_1:.4f} exact mean {mean:.4f} median {float(med):.4f} '
          f'95% {float(q95):.4f} P(risk>bound) {pfail:.2e}; sim median {rmed:.4f} IQR {rq1:.4f}-{rq3:.4f}')
real_curve = []
for m in sorted({int(round(10 ** (1 + k / 20))) for k in range(0, 41)}):
    dist = realizable_risk_dist(m)
    real_curve.append(dict(m=m, eps_H=LN_H_DELTA / m, eps_1=LN_1_DELTA / m, q95=float(quantile(dist, 0.95)),
                           mean=math.fsum(float(v) * p for v, p in dist)))
m_real_eps = Fr(1, 100)
m_real = math.ceil(LN_H_DELTA / float(m_real_eps))
dist_mr = realizable_risk_dist(m_real)
q95_mr = quantile(dist_mr, 0.95)
print('realizable sample size for eps 0.01', m_real, 'exact 95% risk there', float(q95_mr))
# smallest m whose exact 95% quantile is <= 0.01
m_need = next(m for m in range(1, 5000) if quantile(realizable_risk_dist(m), 0.95) <= m_real_eps)
print('smallest m with exact P(risk <= 0.01) >= 0.95:', m_need)

# ---------------------------------------------------------------- 3. agnostic case
LN_2H_DELTA = math.log(2 * H_SIZE / float(DELTA))
EPS = 0.05
m_uc = math.ceil(LN_2H_DELTA / (2 * EPS ** 2))
m_ag = math.ceil(2 * LN_2H_DELTA / EPS ** 2)
print('ln(2|H|/delta)', LN_2H_DELTA, 'm_UC(0.05, 0.05)', m_uc, 'agnostic m(0.05, 0.05)', m_ag)
pop_L = pop_err / N
M_LIST = (100, 200, 300, 500, 1000, m_uc, 3000, 5000, 10000)
ag = {m: dict(sup=[], excess=[], gap=[]) for m in M_LIST}
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    for m in M_LIST:
        idx = rng.integers(0, N, size=m)
        cs, ys = codes[idx], y[idx]
        e = risks_counts(np.bincount(cs[ys == 1], minlength=T_MAX + 1),
                         np.bincount(cs[ys == 0], minlength=T_MAX + 1))
        LS = e / m
        ag[m]['sup'].append(float(np.max(np.abs(LS - pop_L))))
        t_s = int(np.argmin(e))                        # smallest t attaining the fewest errors
        ag[m]['excess'].append(float(pop_L[t_s] - float(L_best)))
        ag[m]['gap'].append(float(pop_L[t_s] - LS[t_s]))
ag_rows = []
for m in M_LIST:
    eps_uc = math.sqrt(LN_2H_DELTA / (2 * m))
    s = med_iqr(ag[m]['sup'])
    x = med_iqr(ag[m]['excess'])
    row = dict(m=m, eps_uc=eps_uc, sup_med=s[0], sup_q1=s[1], sup_q3=s[2], sup_max=max(ag[m]['sup']),
               ex_med=x[0], ex_q1=x[1], ex_q3=x[2], ex_max=max(ag[m]['excess']))
    ag_rows.append(row)
    print(f'agnostic m={m}: eps {eps_uc:.4f}; sup med {s[0]:.4f} IQR {s[1]:.4f}-{s[2]:.4f} max {row["sup_max"]:.4f};'
          f' excess med {x[0]:.4f} IQR {x[1]:.4f}-{x[2]:.4f} max {row["ex_max"]:.4f}; ratio {eps_uc / s[0]:.1f}')

# ---------------------------------------------------------------- 4. discretization
LN_2_64 = 64 * math.log(2)
LN_2D = math.log(2 / float(DELTA))
m_uc64 = math.ceil((LN_2_64 + LN_2D) / (2 * EPS ** 2))
print('64-bit thresholds: ln|H| =', LN_2_64, 'm_UC', m_uc64, 'vs grid', m_uc, 'ratio', m_uc64 / m_uc)
# intervals stored as two 64-bit numbers: |H| <= 2^128
m_uc128 = math.ceil((2 * LN_2_64 + LN_2D) / (2 * EPS ** 2))
print('two 64-bit parameters: m_UC', m_uc128)

# ---------------------------------------------------------------- 5. Occam bound


def zigzag(k):
    return 2 * k if k > 0 else 2 * (-k) + 1


def gamma_len(n):
    return 2 * (n.bit_length() - 1) + 1


def gamma_code(n):
    b = bin(n)[2:]
    return '0' * (len(b) - 1) + b


# prefix-freeness and Kraft on all thresholds t = 0..1000 (the code covers every integer t)
codes_g = {t: gamma_code(zigzag(t - CUT)) for t in range(0, 1001)}
words = sorted(codes_g.values())
for a, b in zip(words, words[1:]):
    assert not b.startswith(a)
kraft = sum(Fr(1, 2 ** len(w)) for w in codes_g.values())
assert kraft < 1
assert all(len(codes_g[t]) == gamma_len(zigzag(t - CUT)) for t in codes_g)
print('Kraft sum over t = 0..1000:', float(kraft))
M_OCC = 1000


def occam_eps(bits, m):
    return math.sqrt((bits * math.log(2) + LN_2D) / (2 * m))


occ = {}
for t in (65, 67, 70, 80, 100):
    bits = gamma_len(zigzag(t - CUT))
    occ[t] = (bits, occam_eps(bits, M_OCC))
    print(f'Occam: t={t} code {codes_g[t]} bits {bits} eps {occ[t][1]:.4f}')
eps_grid_1000 = math.sqrt(LN_2H_DELTA / (2 * M_OCC))
print('grid class eps at m=1000:', eps_grid_1000)
# bit count at which the Occam term equals the grid term
bits_equal = (LN_2H_DELTA - LN_2D) / math.log(2)
print('Occam term equals grid term at', bits_equal, 'bits')

# ---------------------------------------------------------------- 6. no free lunch, exact
C4 = (0, 1, 2, 3)
M_NFL = 2
targets = list(itertools.product((0, 1), repeat=4))
seqs = list(itertools.product(C4, repeat=M_NFL))


def learner_zero(sample):
    seen = dict(sample)
    return tuple(seen.get(c, 0) for c in C4)


def learner_majority(sample):
    seen = dict(sample)
    ones = sum(v for _, v in sample)
    guess = 1 if 2 * ones > len(sample) else 0
    return tuple(seen.get(c, guess) for c in C4)


def learner_flip(sample):
    """memorize, and predict the opposite of the first seen label elsewhere"""
    seen = dict(sample)
    guess = 1 - sample[0][1]
    return tuple(seen.get(c, guess) for c in C4)


nfl = {}
for name, A in (('zero', learner_zero), ('majority', learner_majority), ('flip', learner_flip)):
    exp_err = []
    for f in targets:
        tot = Fr(0)
        for s in seqs:
            h = A([(c, f[c]) for c in s])
            tot += Fr(sum(h[c] != f[c] for c in C4), 4)
        exp_err.append(tot / len(seqs))
    avg = sum(exp_err) / len(targets)
    worst = max(exp_err)
    fw = targets[exp_err.index(worst)]
    # P(L >= 1/8) under the worst target
    pbig = Fr(sum(1 for s in seqs if Fr(sum(A([(c, fw[c]) for c in s])[c] != fw[c] for c in C4), 4) >= Fr(1, 8)),
              len(seqs))
    nfl[name] = (avg, worst, pbig)
    print('NFL', name, 'average', avg, 'worst', worst, 'P(L>=1/8) under worst', pbig, 'worst target', fw)
    assert avg == Fr(9, 32) and worst >= Fr(1, 4) and pbig >= Fr(1, 7)
exp_unseen = Fr(4) * Fr(3, 4) ** 2
assert exp_unseen / 4 / 2 == Fr(9, 32)

# ---------------------------------------------------------------- 7. worked problems
# P1: realizable sample size for eps = 0.02, delta = 0.01 with |H| = 201
p1 = math.log(H_SIZE / 0.01) / 0.02
p1n = math.ceil(p1)
print('P1', p1, p1n)
# P2: agnostic: m = 500 adults, delta = 0.05: uniform deviation and excess-risk guarantee
p2 = math.sqrt(LN_2H_DELTA / (2 * 500))
print('P2 eps', p2, '2 eps', 2 * p2)
# P3: Occam bound at t = 67 with m = 1000, L_S = 0.085: bound
p3 = 0.085 + occ[67][1]
print('P3 bound', p3)
# P4: NFL on 4 points, learner zero: the target 1111 gives expected error
f1 = (1, 1, 1, 1)
e1111 = sum(Fr(sum(learner_zero([(c, f1[c]) for c in s])[c] != f1[c] for c in C4), 4) for s in seqs) / len(seqs)
print('P4 zero learner on all-ones target', e1111)

json.dump({'realizable': real_rows, 'real_curve': real_curve, 'agnostic': ag_rows, 'H': H_SIZE, 'delta': float(DELTA)},
          open(os.path.join(HERE, 'data', 'pac-learning.json'), 'w', encoding='utf-8'), indent=1)

# ================================================================ checks against the page
SEC_DATA = 'Notation and the running data'
SEC_ADA = 'The ADA rule learned from its own labels'
SEC_AG = 'Diagnosed diabetes: the guarantee against what happens'
SEC_DISC = 'The discretization trick'
SEC_OCC = "Occam's razor: paying for description length"
SEC_NFL = 'Why the class matters: the no-free-lunch theorem'
SEC_WP = 'Worked problems'
show('N', N, 0, near='adults', section=SEC_DATA)
show('P', P, 0, near='adults have it', section=SEC_DATA)
show('distinct', len(np.unique(codes)), 0, near='distinct values', section=SEC_DATA)
text('min a1c', '3.8%', section=SEC_DATA)
text('max a1c', '16.2%', section=SEC_DATA)
show('H size', H_SIZE, 0, near='rules', section=SEC_DATA)
show('best errors', err_best, 0, near='errors', section=SEC_DATA)
show('best risk', L_best, 4, section=SEC_DATA)
text('best theta', '6.7\\%', section=SEC_DATA)
# realizable
show('meet', n_meet, 0, near='meet the criterion', section=SEC_ADA)
show('below', n_below, 0, near='do not', section=SEC_ADA)
show('ln 4020', LN_H_DELTA, 3, section=SEC_ADA)
assert H_SIZE / float(DELTA) == 4020
show('m real', m_real, 0, near='examples on', section=SEC_ADA)
show('m need', m_need, 0, near='against the 830', section=SEC_ADA)
show('at 6.4', int(all_cnt[64]), 0, near='exactly 6.4', section=SEC_ADA)
show('68/5210', Fr(int(all_cnt[64]), N), 4, near='a risk of at least', section=SEC_ADA)
for r_ in real_rows:
    mm = r_['m']
    row_anchor = f'| {mm:,} |'
    show(f'real eps_H {mm}', r_['eps_H'], 4, near=row_anchor, section=SEC_ADA, window=120)
    show(f'real eps_1 {mm}', r_['eps_1'], 4, near=row_anchor, section=SEC_ADA, window=120)
    if r_['mean'] >= 0.0001:
        show(f'real mean {mm}', r_['mean'], 4, near=row_anchor, section=SEC_ADA, window=120)
    else:
        assert mm == 1000
    if r_['q95'] > 0:
        show(f'real q95 {mm}', r_['q95'], 4, near=row_anchor, section=SEC_ADA, window=120)
    assert r_['pfail'] < 0.0002 + 5e-5
    pf_txt = {30: '0.00002', 100: '0.0002', 300: '0.0001', 1000: '0.000002'}[mm]
    assert abs(r_['pfail'] - float(pf_txt)) <= 0.5 * 10 ** -(len(pf_txt) - 2)
    text(f'real pfail {mm}', pf_txt, near=row_anchor, section=SEC_ADA, window=120)
    if r_['sim_q3'] > 0:
        show(f'sim q3 {mm}', r_['sim_q3'], 4, near=row_anchor, section=SEC_ADA, window=120)
    if r_['sim_med'] > 0:
        show(f'sim med {mm}', r_['sim_med'], 4, near=row_anchor, section=SEC_ADA, window=120)
assert real_rows[0]['sim_q1'] == real_rows[0]['sim_med']
assert all(r_['sim_med'] == float(r_['med']) for r_ in real_rows)
show('ln 20', LN_1_DELTA, 3, near='2.996/m', section=SEC_ADA, window=40)
show('prop1 m', math.ceil(LN_1_DELTA / 0.01), 0, near='asks for', section=SEC_ADA)
show('ratio ln', LN_H_DELTA / LN_1_DELTA, 2, near='looser by the factor', section=SEC_ADA)
show('ratio union', LN_H_DELTA / LN_2D, 2, near='price of the union bound', section=SEC_ADA)
show('ratio tie', LN_2D / LN_1_DELTA, 2, near='tie-break', section=SEC_ADA)
# agnostic
show('ln 8040', LN_2H_DELTA, 3, section=SEC_AG)
assert 2 * H_SIZE / float(DELTA) == 8040
show('m_uc', m_uc, 0, near='every one of the 201', section=SEC_AG)
show('m_ag', m_ag, 0, near='within 0.05 of the best one', section=SEC_AG)
for r_ in ag_rows:
    mm = r_['m']
    row_anchor = f'| {mm:,} |'
    if mm in (200, 500, 5000):
        continue
    for key in ('eps_uc', 'sup_med', 'sup_q1', 'sup_q3', 'sup_max', 'ex_q3'):
        show(f'ag {key} {mm}', r_[key], 4, near=row_anchor, section=SEC_AG, window=140)
    if r_['ex_med'] > 0:
        show(f'ag ex_med {mm}', r_['ex_med'], 4, near=row_anchor, section=SEC_AG, window=140)
    else:
        assert r_['ex_q1'] == 0
        text(f'ag ex_med0 {mm}', '| 0 (0 to', near=row_anchor, section=SEC_AG, window=140)
    if r_['ex_q1'] > 0:
        show(f'ag ex_q1 {mm}', r_['ex_q1'], 4, near=row_anchor, section=SEC_AG, window=140)
ratios = [r_['eps_uc'] / r_['sup_med'] for r_ in ag_rows]
show('ratio min', min(ratios), 1, near='between', section=SEC_AG)
show('ratio max', max(ratios), 1, near='times the median largest deviation', section=SEC_AG)
base = Fr(P, N)
var_max = max(Fr(int(e), N) * (1 - Fr(int(e), N)) for e in pop_err if Fr(int(e), N) <= base)
show('var max', var_max, 3, near='indicator variance', section=SEC_AG)
show('base AG', base, 4, near='predicting no diabetes', section=SEC_AG)
assert all(r_['sup_max'] < r_['eps_uc'] for r_ in ag_rows)
ex1799 = [r_ for r_ in ag_rows if r_['m'] == m_uc][0]
assert round(ex1799['ex_med'] * N) == 5
show('fall ratio', ag_rows[0]['sup_med'] / ag_rows[-1]['sup_med'], 1, near='median deviation by a factor', section=SEC_AG)
assert ag_rows[0]['m'] == 100 and ag_rows[-1]['m'] == 10000
# discretization
show('ln 2^64', LN_2_64, 2, section=SEC_DISC)
show('m_uc64', m_uc64, 0, near='needs', section=SEC_DISC)
show('m_uc grid', m_uc, 0, near='requirement to', section=SEC_DISC)
show('ratio 64', m_uc64 / m_uc, 1, near='a factor of', section=SEC_DISC)
show('m_uc128', m_uc128, 0, near='would need', section=SEC_DISC)
show('behaviors', len(np.unique(codes)) + 1, 0, near='different labelings', section=SEC_DISC)
# Occam
show('kraft', kraft, 3, near='Kraft sum', section=SEC_OCC)
for t, (bits, eps_t) in occ.items():
    anchor = f'| {t / 10:.1f}% |'
    text(f'code {t}', codes_g[t], near=anchor, section=SEC_OCC, window=80)
    show(f'bits {t}', bits, 0, near=anchor, section=SEC_OCC, window=60)
    show(f'occ {t}', eps_t, 4, near=anchor, section=SEC_OCC, window=80)
show('grid eps 1000', eps_grid_1000, 4, near='same', section=SEC_OCC)
show('bits equal', bits_equal, 2, near='description length of', section=SEC_OCC)
# no free lunch
text('nfl avg', '9/32', section=SEC_NFL)
text('nfl worst zero', '9/16 (all labels 1)', section=SEC_NFL)
text('nfl worst maj', '3/8', section=SEC_NFL)
text('nfl worst flip', '9/16 (all labels 0)', section=SEC_NFL)
assert nfl['zero'][1] == Fr(9, 16) and nfl['majority'][1] == Fr(3, 8) and nfl['flip'][1] == Fr(9, 16)
assert exp_unseen == Fr(9, 4)
text('unseen', '4(3/4)^2 = 9/4', section=SEC_NFL)
# worked problems
show('P1 ln', math.log(H_SIZE / 0.01), 3, near='20{,}100', section=SEC_WP)
show('P1 m', p1, 1, section=SEC_WP)
show('P1 n', p1n, 0, near='so $m', section=SEC_WP)
show('P1 prop', math.log(100) / 0.02, 1, section=SEC_WP)
show('P1 prop n', math.ceil(math.log(100) / 0.02), 0, near='examples', section=SEC_WP)
show('P2 eps', p2, 4, section=SEC_WP)
show('P2 2eps', 2 * p2, 4, section=SEC_WP)
show('P2 total', float(L_best) + 2 * p2, 4, section=SEC_WP)
show('P2 base', Fr(P, N), 4, section=SEC_WP)
r500 = [r_ for r_ in ag_rows if r_['m'] == 500][0]
show('P2 sup500', r500['sup_med'], 4, section=SEC_WP)
show('P2 ex500', r500['ex_med'], 4, section=SEC_WP)
show('P3 5ln2', 5 * math.log(2), 3, section=SEC_WP)
show('P3 ln40', LN_2D, 3, section=SEC_WP)
show('P3 occ', occ[67][1], 4, section=SEC_WP)
show('P3 bound', p3, 4, section=SEC_WP)
assert e1111 == Fr(9, 16)
page.done()
