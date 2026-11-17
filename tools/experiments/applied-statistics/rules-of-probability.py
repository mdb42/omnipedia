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

print('\n== Reference pass (Nov 2026)')
from math import comb, log, ceil  # noqa: E402

# the law-of-large-numbers remark: the numbers already on the page
assert [round(float(np.median(errs[n])), 4) for n in (100, 1000, 10000)] == [0.0349, 0.0085, 0.0030]

# a zero-probability intersection that is not empty: S = {a, b, c} with P = 1/2, 1/2, 0
w = {'a': Fraction(1, 2), 'b': Fraction(1, 2), 'c': Fraction(0)}
PA = lambda ev: sum(w[k] for k in ev)  # noqa: E731
Aev, Bev = {'a', 'c'}, {'b', 'c'}
assert sum(w.values()) == 1 and Aev & Bev == {'c'} and PA(Aev & Bev) == 0
assert PA(Aev | Bev) == PA(Aev) + PA(Bev) == 1
print('S = {a, b, c}, P = 1/2, 1/2, 0: A = {a, c}, B = {b, c} share c, P(A and B) = 0, '
      f'P(A or B) = {PA(Aev | Bev)} = P(A) + P(B)')

# inclusion-exclusion for n events: the alternating binomial sum, and five events of the NHANES adults
for mm in range(1, 13):
    assert sum((-1) ** (k + 1) * comb(mm, k) for k in range(1, mm + 1)) == 1
F = (A.smoke == 'former').to_numpy()
E60 = (A.age >= 60).to_numpy()
evs = [H, O, D, F, E60]


def incl_excl(events):
    tot, terms = 0, {}
    for k in range(1, len(events) + 1):
        s = 0
        for idx in itertools.combinations(range(len(events)), k):
            m = np.ones(N, bool)
            for i in idx:
                m &= events[i]
            s += int(m.sum())
        terms[k] = s
        tot += (-1) ** (k + 1) * s
    return tot, terms


for nev in range(1, 6):
    tot, _ = incl_excl(evs[:nev])
    u = np.zeros(N, bool)
    for e in evs[:nev]:
        u |= e
    assert tot == int(u.sum())
print('inclusion-exclusion checked for 1 to 5 events (H, O, D, former smoker, aged 60 and over)')

print('-- Worked problems')
# Problem 1: exactly one, two, three conditions
k = H.astype(int) + O.astype(int) + D.astype(int)
ex = [int((k == j).sum()) for j in range(4)]
two = (cnt['HO'] - cnt['HOD']) + (cnt['HD'] - cnt['HOD']) + (cnt['OD'] - cnt['HOD'])
only = [cnt['H'] - cnt['HO'] - cnt['HD'] + cnt['HOD'], cnt['O'] - cnt['HO'] - cnt['OD'] + cnt['HOD'],
        cnt['D'] - cnt['HD'] - cnt['OD'] + cnt['HOD']]
print(f'P1: exactly 0, 1, 2, 3 conditions: {ex}; pairs less triple {cnt["HO"] - cnt["HOD"]}, '
      f'{cnt["HD"] - cnt["HOD"]}, {cnt["OD"] - cnt["HOD"]} sum {two}; H only, O only, D only {only}; '
      f'shares {[round(e / N, 4) for e in ex]}')
assert ex == [1490, 1936, 1320, 361] and two == 1320 and only == [1173, 672, 91] and sum(only) == 1936
assert int((H & ~O & ~D).sum()) == 1173 and int((~H & O & ~D).sum()) == 672 and int((~H & ~O & D).sum()) == 91
assert [round(e / N, 4) for e in ex] == [0.2918, 0.3791, 0.2585, 0.0707]

# Problem 2: bounds from singles and pairs
s1 = cnt['H'] + cnt['O'] + cnt['D']
s2 = cnt['HO'] + cnt['HD'] + cnt['OD']
print(f'P2: S1 = {s1} ({s1 / N:.4f}), S2 = {s2} ({s2 / N:.4f}), S1 - S2 = {s1 - s2} ({(s1 - s2) / N:.4f}), '
      f'union {cnt["HuOuD"]} ({cnt["HuOuD"] / N:.4f}); gap = triple {cnt["HOD"]}')
assert (s1, s2, s1 - s2) == (5659, 2403, 3256) and s1 - s2 + cnt['HOD'] == cnt['HuOuD'] == 3617
assert round(s1 / N, 4) == 1.1081 and round((s1 - s2) / N, 4) == 0.6376 and round(s2 / N, 4) == 0.4705

# Problem 3: dice
first3 = lambda w: w[0] == 3  # noqa: E731
eight = lambda w: w[0] + w[1] == 8  # noqa: E731
assert P(lambda w: first3(w) and seven(w)) == Fraction(1, 36) == P(first3) * P(seven)
assert P(eight) == Fraction(5, 36) and P(lambda w: first3(w) and eight(w)) == Fraction(1, 36)
assert P(first3) * P(eight) == Fraction(5, 216)
assert P(lambda w: w[0] == 1 and eight(w)) == 0
o1 = lambda w: w[0] % 2 == 1  # noqa: E731
o2 = lambda w: w[1] % 2 == 1  # noqa: E731
os_ = lambda w: (w[0] + w[1]) % 2 == 1  # noqa: E731
assert P(o1) == P(o2) == P(os_) == Fraction(1, 2)
assert P(lambda w: o1(w) and o2(w)) == P(lambda w: o1(w) and os_(w)) == P(lambda w: o2(w) and os_(w)) == Fraction(1, 4)
assert P(lambda w: o1(w) and o2(w) and os_(w)) == 0
print('P3: first 3 and sum 7 independent (1/36 = 1/6 x 1/6); first 3 and sum 8: 1/36 against 5/216; '
      'first odd, second odd, sum odd: pairs 1/4, triple 0')

# Problem 4: at least one diabetic adult in n draws with replacement
q = Fraction(N - cnt['D'], N)
p5 = 1 - q ** 5
nmin = ceil(log(0.05) / log(float(q)))
print(f'P4: no diabetes {N - cnt["D"]}/{N} = {float(q):.4f}; at least one in 5 draws {float(p5):.4f} '
      f'(none {float(q ** 5):.4f}); ln 0.05 / ln q = {log(0.05) / log(float(q)):.2f}, smallest n = {nmin}; '
      f'n = 18: {1 - float(q) ** 18:.4f}, n = 19: {1 - float(q) ** 19:.4f}; Boole bound for 5: {5 * cnt["D"] / N:.4f}')
assert N - cnt['D'] == 4330 and round(float(q), 4) == 0.8479 and round(float(q ** 5), 4) == 0.4381
assert round(float(p5), 4) == 0.5619 and nmin == 19
assert 1 - float(q) ** 18 < 0.95 <= 1 - float(q) ** 19
assert round(1 - float(q) ** 18, 4) == 0.9487 and round(1 - float(q) ** 19, 4) == 0.9565
assert round(5 * cnt['D'] / N, 4) == 0.7607

# Problem 5: four events, H, O, D and former smoker F
tot4, terms4 = incl_excl([H, O, D, F])
names4 = ['H', 'O', 'D', 'F']
ev4 = dict(zip(names4, [H, O, D, F]))
for kk in range(1, 5):
    parts = []
    for idx in itertools.combinations(names4, kk):
        m = np.ones(N, bool)
        for nm in idx:
            m &= ev4[nm]
        parts.append(f'{"".join(idx)} {int(m.sum())}')
    print(f'P5: k = {kk}: ' + ', '.join(parts) + f'; sum {terms4[kk]}')
u4 = int((H | O | D | F).sum())
print(f'P5: {terms4[1]} - {terms4[2]} + {terms4[3]} - {terms4[4]} = {tot4}; union by direct count {u4} '
      f'({u4 / N:.4f}); none of the four {N - u4} ({(N - u4) / N:.4f})')
assert tot4 == u4 == terms4[1] - terms4[2] + terms4[3] - terms4[4] == 3843
assert [terms4[i] for i in (1, 2, 3, 4)] == [6841, 4003, 1150, 145] and N - u4 == 1264
assert round(u4 / N, 4) == 0.7525 and round((N - u4) / N, 4) == 0.2475
assert cnt['HuOuD'] + int((F & ~(H | O | D)).sum()) == u4 and int((F & ~(H | O | D)).sum()) == 226
