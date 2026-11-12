"""Numbers for the MTH 645 article rules-of-probability.

Part 1: two fair dice (36 equally likely outcomes): P(sum 7), P(doubles), complement of
  "at least one six", the addition rule for "sum 7 or doubles" (mutually exclusive) and
  "first die even or sum 7"; independence of "first die even" and "sum 7".
Part 2: one adult drawn at random from the 5,107 NHANES 2017-2018 adults of probdata: events
  H (hypertension), O (obese), D (diagnosed diabetes); single, pairwise and triple
  intersections; unions by direct count and by inclusion-exclusion; complement (none of the
  three); Bonferroni's bound; products P(A)P(B) beside P(A and B) for each pair.
Part 3: smoking status as a partition: P(never), P(former), P(current); never and current are
  mutually exclusive, and so not independent.
Part 4: relative frequency: draws with replacement, the running share with hypertension after
  10, 100, 1,000 and 10,000 draws; 30 seeds, median and IQR of the absolute error.
Writes data/rules-of-probability.json for the figure script.

Run: python tools/experiments/applied-statistics/rules-of-probability.py
"""
import itertools
import os
import sys
from fractions import Fraction

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import probdata as pdat  # noqa: E402

SLUG = 'rules-of-probability'
out = {}

print('=== Part 1: two dice ===')
S = list(itertools.product(range(1, 7), repeat=2))


def P(ev):
    return Fraction(sum(1 for w in S if ev(w)), len(S))


seven = lambda w: w[0] + w[1] == 7  # noqa: E731
dbl = lambda w: w[0] == w[1]  # noqa: E731
even1 = lambda w: w[0] % 2 == 0  # noqa: E731
six = lambda w: 6 in w  # noqa: E731
print(f'|S| = {len(S)}; P(sum 7) = {P(seven)}; P(doubles) = {P(dbl)}; P(first even) = {P(even1)}')
print(f'P(at least one six) = {P(six)} = 1 - P(no six) = 1 - {P(lambda w: 6 not in w)}')
print(f'P(sum 7 or doubles) = {P(lambda w: seven(w) or dbl(w))} = {P(seven)} + {P(dbl)}')
pe7 = P(lambda w: even1(w) and seven(w))
print(f'P(first even and sum 7) = {pe7}; P(first even) P(sum 7) = {P(even1) * P(seven)}')
print(f'P(first even or sum 7) = {P(lambda w: even1(w) or seven(w))} = '
      f'{P(even1)} + {P(seven)} - {pe7}')
dbl6 = P(lambda w: dbl(w) and six(w))
print(f'P(doubles and a six) = {dbl6}; P(doubles) P(a six) = {P(dbl) * P(six)}')
coins = list(itertools.product('HT', repeat=2))
pc = lambda ev: Fraction(sum(1 for w in coins if ev(w)), 4)  # noqa: E731
print(f"coins: P(first H and second H and agree) = {pc(lambda w: w == ('H', 'H'))}; "
      f"product of the three = {pc(lambda w: w[0] == 'H') * pc(lambda w: w[1] == 'H') * pc(lambda w: w[0] == w[1])}; "
      f"pair (first H, agree) = {pc(lambda w: w[0] == 'H' and w[0] == w[1])}")
print(f'three independent tests, each 0.95 without a false alarm: none {0.95 ** 3:.6f}, '
      f'at least one {1 - 0.95 ** 3:.6f}; Boole bound 3 x 0.05 = {3 * 0.05:.2f}')

print('\n=== Part 2: NHANES adults, events H, O, D ===')
A = pdat.nhanes_risk()
N = len(A)
H, O, D = A.htn.to_numpy().astype(bool), A.obese.to_numpy().astype(bool), A.diabetes.to_numpy().astype(bool)
print(f'N = {N}')
cnt = {}
for name, ev in [('H', H), ('O', O), ('D', D), ('HO', H & O), ('HD', H & D), ('OD', O & D),
                 ('HOD', H & O & D), ('HuO', H | O), ('HuD', H | D), ('OuD', O | D),
                 ('HuOuD', H | O | D), ('none', ~(H | O | D))]:
    cnt[name] = int(ev.sum())
    print(f'  {name:6s} count {cnt[name]:5d}  P = {cnt[name] / N:.4f}')
p = {k: v / N for k, v in cnt.items()}
ie = p['H'] + p['O'] + p['D'] - p['HO'] - p['HD'] - p['OD'] + p['HOD']
print(f"inclusion-exclusion: {p['H']:.4f} + {p['O']:.4f} + {p['D']:.4f} - {p['HO']:.4f} - {p['HD']:.4f} "
      f"- {p['OD']:.4f} + {p['HOD']:.4f} = {ie:.4f} (direct {p['HuOuD']:.4f}); "
      f"count form {cnt['H'] + cnt['O'] + cnt['D'] - cnt['HO'] - cnt['HD'] - cnt['OD'] + cnt['HOD']}")
print(f"two-event: P(H or O) = {p['H']:.4f} + {p['O']:.4f} - {p['HO']:.4f} = {p['H'] + p['O'] - p['HO']:.4f}")
print(f"bounds on P(H or O) from P(H), P(O) alone: at least max = {max(p['H'], p['O']):.4f}, "
      f"at most min(1, sum) = {min(1.0, p['H'] + p['O']):.4f}")
print(f"none of the three: 1 - {p['HuOuD']:.4f} = {1 - p['HuOuD']:.4f}")
print(f"Bonferroni bound: P(H or O or D) <= {p['H'] + p['O'] + p['D']:.4f}")
print(f"pairwise-only (Bonferroni lower): {p['H'] + p['O'] + p['D'] - p['HO'] - p['HD'] - p['OD']:.4f}")
for a, b in [('H', 'O'), ('H', 'D'), ('O', 'D')]:
    print(f'  P({a} and {b}) = {p[a + b]:.4f}; P({a}) P({b}) = {p[a] * p[b]:.4f}; '
          f'ratio {p[a + b] / (p[a] * p[b]):.3f}')
out['events'] = cnt
out['N'] = N

print('\n=== Part 3: smoking status ===')
for s in ['never', 'former', 'current']:
    k = int((A.smoke == s).sum())
    print(f'  {s:8s} {k:5d}  {k / N:.4f}')
pn, pc = (A.smoke == 'never').mean(), (A.smoke == 'current').mean()
print(f'P(never and current) = 0; P(never) P(current) = {pn * pc:.4f}')

print('\n=== Part 4: relative frequency, draws with replacement ===')
checkpoints = [10, 100, 1000, 10000]
errs = {n: [] for n in checkpoints}
paths = []
for seed in range(30):
    g = np.random.default_rng(seed)
    draws = H[g.integers(0, N, 10000)]
    run = np.cumsum(draws) / np.arange(1, 10001)
    for n in checkpoints:
        errs[n].append(abs(run[n - 1] - p['H']))
    if seed < 5:
        paths.append(run.tolist())
for n in checkpoints:
    med, q1, q3 = sd.median_iqr(errs[n])
    print(f'  n = {n:6d}: |share - {p["H"]:.4f}| median {med:.4f} (IQR {q1:.4f} to {q3:.4f}); '
          f'sqrt(p(1-p)/n) = {np.sqrt(p["H"] * (1 - p["H"]) / n):.4f}')
out['paths'] = paths
out['pH'] = p['H']
sd.save(SLUG, out)
