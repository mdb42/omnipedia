"""Numbers for the Library article "Probability Fundamentals" (probability-fundamentals).

Data: the 5,182 eligible NHANES 2017-2018 adults of psdata.population(), treated as a finite
population in which a probability is a share of people (choosing one adult at random).
Prints: event probabilities from Boolean masks (hypertension H, obesity O = BMI >= 30, age 60
and over), the NaN trap in masks, the addition rule, independence, conditional probabilities
from crosstab, Bayes' theorem checked against the direct count; NumPy Generator behaviour
(legacy seeding, choice with and without replacement, SeedSequence.spawn); simulations with
30 seeds: the birthday problem, a hypergeometric probability, a rare event and its relative
Monte Carlo error.
Run with the system Python.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psdata as ps  # noqa: E402
import dsdata  # noqa: E402

out = {}
E = ps.population()
N = len(E)
print('== events as masks; N =', N)
H = E.htn == 1
O_nan = E.bmi >= 30
print('BMI missing', int(E.bmi.isna().sum()))
print(f'P(O) with NaN BMI counted as not obese {O_nan.mean():.4f}; among adults with BMI {(E.bmi[E.bmi.notna()] >= 30).mean():.4f}')
F = E[E.bmi.notna()].reset_index(drop=True)
nF = len(F)
H = F.htn == 1
O = F.bmi >= 30
OLD = F.age >= 60
pH, pO, pHO = H.mean(), O.mean(), (H & O).mean()
print(f'n with BMI {nF}; P(H) {pH:.4f}  P(O) {pO:.4f}  P(H and O) {pHO:.4f}  P(H)P(O) {pH * pO:.4f}')
print(f'P(H or O) direct {(H | O).mean():.4f}; addition rule {pH + pO - pHO:.4f}; P(not H) {(~H).mean():.4f}')
print(f'counts: H {int(H.sum())}, O {int(O.sum())}, both {int((H & O).sum())}, either {int((H | O).sum())}')
pHgO = pHO / pO
pHgnO = (H & ~O).mean() / (~O).mean()
print(f'P(H | O) {pHgO:.4f}; P(H | not O) {pHgnO:.4f}; ratio P(H|O)/P(H) {pHgO / pH:.4f}')
ct = pd.crosstab(O.map({True: 'obese', False: 'not obese'}), H.map({True: 'htn', False: 'no htn'}), normalize='index')
print(ct.round(4).to_string())
print(pd.crosstab(O, H, margins=True).to_string())
# Bayes: P(age group | H) from P(H | age group) and P(age group)
pa = F.age_group.value_counts(normalize=True).sort_index()
pha = F.groupby('age_group', observed=True).htn.mean()
tot = float((pa * pha).sum())
post = pa * pha / tot
direct = F[H].age_group.value_counts(normalize=True).sort_index()
print('P(age group)', pa.round(4).to_dict())
print('P(H | age group)', pha.round(4).to_dict())
print(f'total probability {tot:.4f}')
print('Bayes P(age group | H)', post.round(4).to_dict(), ' direct', direct.round(4).to_dict())
print(f'P(60+ and H) {(OLD & H).mean():.4f}; P(60+)P(H) {OLD.mean() * pH:.4f}')
# a subtle one: independence within groups need not survive pooling (obesity and age)
for g in ps.AGE_LABELS:
    s = F[F.age_group == g]
    print(f'  {g}: P(O) {(s.bmi >= 30).mean():.4f}, P(H|O) {s[s.bmi >= 30].htn.mean():.4f}, P(H|not O) {s[s.bmi < 30].htn.mean():.4f}')

print('== generators')
np.random.seed(0)
legacy = np.random.random(3)
g0 = np.random.default_rng(0).random(3)
print('legacy seed 0', np.round(legacy, 6).tolist(), ' default_rng(0)', np.round(g0, 6).tolist())
print('bit generator', type(np.random.default_rng(0).bit_generator).__name__)
dups, distinct = [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(seed)
    s = rng.choice(N, 100)
    dups.append(100 - len(np.unique(s)))
    b = rng.choice(N, N)
    distinct.append(len(np.unique(b)) / N)
print('choice(N, 100) default replace=True: repeated draws', ps.fmt(ps.median_iqr(dups)),
      f'expected about {100 * 99 / 2 / N:.3f} pairs')
print('choice(N, N): distinct share', ps.fmt(ps.median_iqr(distinct)), f'1 - 1/e = {1 - math.exp(-1):.4f}')
s1 = E.sample(n=5, random_state=np.random.default_rng(1)).seqn.tolist()
s2 = E.sample(n=5, random_state=np.random.default_rng(1)).seqn.tolist()
print('pandas sample with a Generator, twice', s1 == s2, s1)
ss = np.random.SeedSequence(2026)
kids = [np.random.default_rng(c) for c in ss.spawn(3)]
print('spawned streams first values', [round(k.random(), 6) for k in kids])

print('== birthday problem')
k = 23
exact = 1 - np.prod((365 - np.arange(k)) / 365)
print(f'exact P(shared birthday among {k}) {exact:.4f}')
for kk in (10, 30, 50, 57, 70):
    print('  k', kk, round(1 - np.prod((365 - np.arange(kk)) / 365), 4))
m = 100_000
est, traces = [], []
for seed in ps.SEEDS:
    rng = np.random.default_rng(seed)
    b = np.sort(rng.integers(0, 365, size=(m, k)), axis=1)
    hit = (np.diff(b, axis=1) == 0).any(axis=1)
    est.append(hit.mean())
    traces.append(np.cumsum(hit)[np.unique(np.logspace(1, 5, 120).astype(int)) - 1]
                  / np.unique(np.logspace(1, 5, 120).astype(int)))
mc = math.sqrt(exact * (1 - exact) / m)
print('simulated, 100,000 groups', ps.fmt(ps.median_iqr(est)), f'Monte Carlo SE {mc:.5f}')
print('min, max over seeds', round(min(est), 4), round(max(est), 4),
      'within 2 SE', int(sum(abs(e - exact) <= 2 * mc for e in est)), 'of 30')
out['birthday'] = {'exact': exact, 'grid': np.unique(np.logspace(1, 5, 120).astype(int)).tolist(),
                   'traces': [t.tolist() for t in traces]}
print('loop-free: integers array of shape', (m, k))

print('== a sample of 20 adults: P(at least 15 with hypertension)')
yH = E.htn.to_numpy()
K_ = int(yH.sum())
hg = stats.hypergeom(N, K_, 20)
bn = stats.binom(20, K_ / N)
print(f'hypertension count {K_} of {N}; exact hypergeometric P(X >= 15) {hg.sf(14):.4f}; binomial {bn.sf(14):.4f}')
reps = 20_000
sim = []
for seed in ps.SEEDS:
    rng = np.random.default_rng(100 + seed)
    c = np.array([yH[rng.choice(N, 20, replace=False)].sum() for _ in range(reps)])
    sim.append((c >= 15).mean())
print('simulated, 20,000 samples', ps.fmt(ps.median_iqr(sim)),
      f'MC SE {math.sqrt(hg.sf(14) * (1 - hg.sf(14)) / reps):.4f}')

print('== a rare event: all 10 of 10 hypertensive')
p10 = stats.hypergeom(N, K_, 10).pmf(10)
print(f'exact {p10:.6f}; binomial approximation {(K_ / N) ** 10:.6f}')
for reps in (10_000, 1_000_000):
    sim = []
    for seed in ps.SEEDS:
        rng = np.random.default_rng(200 + seed)
        # draws with replacement are independent Bernoulli(K/N); used here for speed
        c = rng.binomial(10, K_ / N, size=reps)
        sim.append((c == 10).mean())
    rel = math.sqrt((1 - (K_ / N) ** 10) / (reps * (K_ / N) ** 10))
    print(f'  {reps:,} simulations (binomial draws): estimate {ps.median_iqr(sim)[0]:.6f} (IQR {ps.median_iqr(sim)[1]:.6f} to {ps.median_iqr(sim)[2]:.6f}); '
          f'relative SE {rel:.3f}; zero hits in {sum(s == 0 for s in sim)} seeds')

dsdata.save('probability-fundamentals', dsdata.jsonable(out))

print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction  # noqa: E402


def rhu(v, nd):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Problem 1: the bound 1 - x <= exp(-x) proves that 23 people suffice and 22 do not
def exact_bday(k):
    q = Fraction(1)
    for i in range(k):
        q *= Fraction(365 - i, 365)
    return 1 - q


for k_, lo_expected in ((22, 0.4689), (23, 0.5000)):
    expo = k_ * (k_ - 1) / 2 / 365
    lo = 1 - math.exp(-expo)
    ex = float(exact_bday(k_))
    print(f'P1: k {k_}: pairs {k_ * (k_ - 1) // 2}, exponent {expo:.6f} (ln 2 = {math.log(2):.6f}), '
          f'lower bound {lo:.6f}, exact {ex:.4f}')
    assert lo <= ex and rhu(lo, 4) == lo_expected
assert 253 / 365 > math.log(2) > 231 / 365
assert 1 - math.exp(-253 / 365) > 0.5 and exact_bday(22) < Fraction(1, 2) < exact_bday(23)
assert rhu(float(exact_bday(22)), 4) == 0.4757 and rhu(float(exact_bday(23)), 4) == 0.5073
assert rhu(253 / 365, 6) == 0.693151 and rhu(231 / 365, 4) == 0.6329

# Problem 2: draws with replacement, exactly
pairs_expected = Fraction(100 * 99, 2) / N
p_repeat = 1 - math.prod((N - i) / N for i in range(100))
share_distinct = 1 - (1 - 1 / N) ** N
print(f'P2: expected repeated pairs {float(pairs_expected):.4f}; P(at least one repeat) {p_repeat:.4f}; '
      f'expected distinct share for N draws {share_distinct:.5f} (1 - 1/e = {1 - math.exp(-1):.5f})')
assert rhu(float(pairs_expected), 4) == 0.9552 and rhu(p_repeat, 4) == 0.6176
assert rhu(share_distinct, 5) == 0.63216 and rhu(1 - math.exp(-1), 5) == 0.63212
seeds_with_repeat = sum(dd > 0 for dd in dups)
print(f'    seeds whose 100 draws repeated someone: {seeds_with_repeat} of 30')
assert seeds_with_repeat == 16

# Problem 3: how many simulations a target precision needs
p_rare = (K_ / N) ** 10
m_rel5 = (1 - p_rare) / (p_rare * 0.05 ** 2)
events_rel5 = m_rel5 * p_rare
pb = float(exact_bday(23))
m_bday = 1.959963984540054 ** 2 * pb * (1 - pb) / 0.001 ** 2
print(f'P3: rare event p {p_rare:.6f}: m for 5% relative SE {m_rel5:,.0f} ({events_rel5:.0f} expected events); '
      f'birthday to +-0.001 at 95%: m {m_bday:,.0f}; events behind 10,000 simulations {10_000 * p_rare:.1f}')
assert rhu(m_rel5, -3) == 165_000 and rhu(events_rel5, 0) == 399
assert rhu(m_bday, -3) == 960_000 and rhu(10_000 * p_rare, 0) == 24
assert rhu(1 / math.sqrt(10_000 * p_rare), 3) == 0.203
# Can a million simulations tell 0.002419 (with replacement) from 0.002402 (without)? No: the relative
# gap is 0.7%, while the relative SE at a million is 2%; separating them by two SEs needs about 32 million.
rel_gap = (p_rare - p10) / p_rare
m_sep = (1 - p_rare) / (p_rare * (rel_gap / 2) ** 2)
rel_se_1m = math.sqrt((1 - p_rare) / (1_000_000 * p_rare))
print(f'    relative gap {rel_gap:.4f}; relative SE at 1,000,000: {rel_se_1m:.4f} ({rel_gap / rel_se_1m:.2f} SE); '
      f'simulations to separate them by two SEs {m_sep:,.0f}')
assert rhu(rel_gap, 3) == 0.007 and rhu(rel_se_1m, 3) == 0.020 and rhu(rel_gap / rel_se_1m, 2) == 0.35
assert rhu(m_sep, -6) == 32_000_000
assert 0.002372 <= p10 <= 0.002440 and 0.002372 <= p_rare <= 0.002440  # both inside the table's IQR
assert rhu(1.959963984540054, 6) == 1.959964
assert rhu(1.96 ** 2 * pb * (1 - pb) / 0.001 ** 2, 0) == 960_195
print('review pass: all assertions passed')
