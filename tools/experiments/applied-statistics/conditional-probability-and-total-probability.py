"""Numbers for the MTH 645 article conditional-probability-and-total-probability.

All on the 5,107 NHANES 2017-2018 adults of probdata (one adult drawn at random).
Part 1: conditional probability: P(D | O), P(D | not O), P(O | D), from counts; the
  multiplication rule P(O and D) = P(O) P(D | O); P(H | D) and P(D | H).
Part 2: the chain rule: three adults drawn without replacement, P(all three diagnosed with
  diabetes) and P(none of the three), against the with-replacement values; a 30-seed
  simulation (100,000 triples each) of the first.
Part 3: total probability over three age groups: P(age group), P(D | age group), the sum; Bayes'
  theorem for P(age group | D).
Part 4: confounding by age: former versus never smokers, P(D | smoking status) crude and by age
  group; the age distribution of each; the total probability decomposition; the diabetes
  probability former smokers would have with the never smokers' age distribution.
Writes data/conditional-probability-and-total-probability.json for the figure script.

Run: python tools/experiments/applied-statistics/conditional-probability-and-total-probability.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import probdata as pdat  # noqa: E402

SLUG = 'conditional-probability-and-total-probability'
out = {}
A = pdat.nhanes_risk()
N = len(A)
H, O, D = (A[c].to_numpy().astype(bool) for c in ('htn', 'obese', 'diabetes'))

print('=== Part 1: conditional probability ===')
nO, nD, nOD = O.sum(), D.sum(), (O & D).sum()
print(f'N = {N}; n(O) = {nO}, n(D) = {nD}, n(O and D) = {nOD}, n(not O) = {N - nO}, '
      f'n(D and not O) = {(D & ~O).sum()}')
print(f'P(D | O) = {nOD}/{nO} = {nOD / nO:.4f}; P(D | not O) = {(D & ~O).sum()}/{N - nO} = '
      f'{(D & ~O).sum() / (N - nO):.4f}; P(D) = {nD / N:.4f}')
print(f'P(O | D) = {nOD}/{nD} = {nOD / nD:.4f}; P(O) = {nO / N:.4f}; P(O)/P(D) = {nO / nD:.3f}')
print(f'P(O) P(D | O) = {nO / N:.4f} x {nOD / nO:.4f} = {nO / N * nOD / nO:.4f} = P(O and D) = {nOD / N:.4f}')
nH, nHD = H.sum(), (H & D).sum()
print(f'P(H | D) = {nHD}/{nD} = {nHD / nD:.4f}; P(D | H) = {nHD}/{nH} = {nHD / nH:.4f}; '
      f'P(D | not H) = {(D & ~H).sum()}/{N - nH} = {(D & ~H).sum() / (N - nH):.4f}')

print('\n=== Part 2: chain rule, three draws without replacement ===')
p3 = nD / N * (nD - 1) / (N - 1) * (nD - 2) / (N - 2)
q3 = (N - nD) / N * (N - nD - 1) / (N - 1) * (N - nD - 2) / (N - 2)
print(f'P(all three D) = ({nD}/{N})({nD - 1}/{N - 1})({nD - 2}/{N - 2}) = {p3:.6f}; '
      f'with replacement {(nD / N) ** 3:.6f}')
print(f'P(none D) = {q3:.5f}; with replacement {((N - nD) / N) ** 3:.5f}; '
      f'P(at least one) = {1 - q3:.5f}')
sims = []
for seed in range(30):
    g = np.random.default_rng(seed)
    # 100,000 triples drawn without replacement: the second index is uniform over the other
    # N - 1 adults, the third over the remaining N - 2 (skipping the two already drawn)
    r = g.integers(0, N, (100_000, 3))
    r[:, 1] = (r[:, 0] + 1 + g.integers(0, N - 1, 100_000)) % N
    third = g.integers(0, N - 2, 100_000)
    lo, hi = np.minimum(r[:, 0], r[:, 1]), np.maximum(r[:, 0], r[:, 1])
    third = third + (third >= lo)
    third = third + (third >= hi)
    r[:, 2] = third
    assert (r[:, 0] != r[:, 1]).all() and (r[:, 2] != r[:, 0]).all() and (r[:, 2] != r[:, 1]).all()
    sims.append(sd.share(D[r].all(axis=1)))
med, q1, q3s = sd.median_iqr(sims)
print(f'simulation, 30 seeds x 100,000 triples: median {med:.6f} (IQR {q1:.6f} to {q3s:.6f})')

print('\n=== Part 3: total probability over age groups ===')
rows = []
tot = 0.0
for k, (lo, hi, lab) in enumerate(pdat.AGE_GROUPS):
    g = A.agegrp == k
    pa = g.mean()
    pda = A.diabetes[g].mean()
    tot += pa * pda
    rows.append((lab, int(g.sum()), pa, int(A.diabetes[g].sum()), pda, pa * pda))
    print(f'  {lab:12s} n = {g.sum():5d}  P(A) = {pa:.4f}  diabetic {A.diabetes[g].sum():4d}  '
          f'P(D | A) = {pda:.4f}  product {pa * pda:.4f}')
print(f'sum = {tot:.4f}; P(D) = {nD / N:.4f}')
for lab, n, pa, d, pda, prod in rows:
    print(f'  Bayes: P({lab} | D) = {prod:.4f} / {tot:.4f} = {prod / tot:.4f} (count {d}/{nD})')
out['age'] = [dict(label=r[0], n=r[1], pa=r[2], d=r[3], pda=r[4]) for r in rows]
out['pD'] = nD / N

print('\n=== Part 4: former versus never smokers ===')
res = {}
for s in ['never', 'former', 'current']:
    S = A[A.smoke == s]
    crude = S.diabetes.mean()
    dist = [(S.agegrp == k).mean() for k in range(3)]
    spec = [S.diabetes[S.agegrp == k].mean() for k in range(3)]
    cnts = [(int(S.diabetes[S.agegrp == k].sum()), int((S.agegrp == k).sum())) for k in range(3)]
    res[s] = dict(n=len(S), d=int(S.diabetes.sum()), crude=crude, dist=dist, spec=spec, cnts=cnts,
                  mean_age=float(S.age.mean()))
    print(f'  {s:8s} n = {len(S)}, diabetic {S.diabetes.sum()}, P(D | {s}) = {crude:.4f}, '
          f'mean age {S.age.mean():.1f}')
    for k in range(3):
        print(f'     {pdat.AGE_GROUPS[k][2]:12s} P(age | {s}) = {dist[k]:.4f}  P(D | {s}, age) = '
              f'{spec[k]:.4f} ({cnts[k][0]}/{cnts[k][1]})  product {dist[k] * spec[k]:.4f}')
f, nv = res['former'], res['never']
print(f"crude ratio former/never = {f['crude']:.4f}/{nv['crude']:.4f} = {f['crude'] / nv['crude']:.3f}")
for k in range(3):
    print(f"  ratio in {pdat.AGE_GROUPS[k][2]}: {f['spec'][k] / nv['spec'][k]:.3f}")
swap = sum(f['spec'][k] * nv['dist'][k] for k in range(3))
print(f"former smokers' age-specific probabilities with never smokers' ages: {swap:.4f}; "
      f"ratio to never {swap / nv['crude']:.3f}")
crude_ex, adj_ex = f['crude'] / nv['crude'] - 1, swap / nv['crude'] - 1
print(f'excess over never smokers: crude {crude_ex:.3f}, age-adjusted {adj_ex:.3f}; '
      f'share of the crude excess removed by the adjustment {1 - adj_ex / crude_ex:.3f}')
swap2 = sum(nv['spec'][k] * f['dist'][k] for k in range(3))
print(f"never smokers' age-specific probabilities with former smokers' ages: {swap2:.4f}; "
      f"ratio former/that {f['crude'] / swap2:.3f}")
out['smoke'] = res
sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
from fractions import Fraction  # noqa: E402

nD, nO, nH, nOD, nHD = int(nD), int(nO), int(nH), int(nOD), int(nHD)
# the chain rule for "none of three"
assert N - nD == 4330 and round(q3, 5) == 0.60943
# total probability without the weights (a common misstatement)
unw = sum(r[4] for r in rows)
print(f'unweighted sum of P(D | A_i): {" + ".join(f"{r[4]:.4f}" for r in rows)} = {unw:.4f} (P(D) = {nD / N:.4f})')
assert round(unw, 4) == 0.4400 and round(sum(round(r[4], 4) for r in rows), 4) == 0.4400
# Bayes for the youngest and middle groups, as quoted
assert [round(r[5] / tot, 4) for r in rows] == [0.0438, 0.2690, 0.6873]
# an invented two-hospital table for the reversal
hA = dict(severe=(630, 900), mild=(95, 100))
hB = dict(severe=(60, 100), mild=(810, 900))
ra = {k: v[0] / v[1] for k, v in hA.items()}
rb = {k: v[0] / v[1] for k, v in hB.items()}
oa = sum(v[0] for v in hA.values()) / sum(v[1] for v in hA.values())
ob = sum(v[0] for v in hB.values()) / sum(v[1] for v in hB.values())
print(f'hospitals (invented): A severe {ra["severe"]:.2f}, mild {ra["mild"]:.2f}, overall {oa:.3f}; '
      f'B severe {rb["severe"]:.2f}, mild {rb["mild"]:.2f}, overall {ob:.3f}')
assert ra['severe'] > rb['severe'] and ra['mild'] > rb['mild'] and oa < ob
assert (round(ra['severe'], 2), round(ra['mild'], 2), round(rb['severe'], 2), round(rb['mild'], 2)) == (0.70, 0.95, 0.60, 0.90)
assert (round(oa, 3), round(ob, 3)) == (0.725, 0.870)
for hosp, rates, overall in ((hA, ra, oa), (hB, rb, ob)):       # each overall rate is the weighted mean of its two group rates
    tot_h = sum(v[1] for v in hosp.values())
    assert abs(sum(hosp[k][1] / tot_h * rates[k] for k in hosp) - overall) < 1e-12
assert (hA['severe'][1] / 1000, hB['severe'][1] / 1000) == (0.9, 0.1)

print('-- Worked problems')
# Problem 1: diabetes given the four combinations of hypertension and obesity; chain rule
nHO, nHOD = int((H & O).sum()), int((H & O & D).sum())
combos = [('H and O', H & O), ('H, not O', H & ~O), ('O, not H', ~H & O), ('neither', ~H & ~O)]
tp_sum = 0.0
dsum = 0
for lab, g in combos:
    n_g, d_g = int(g.sum()), int((g & D).sum())
    tp_sum += n_g / N * d_g / n_g
    dsum += d_g
    print(f'P1: {lab:9s} n = {n_g}, diabetic {d_g}, P(D | .) = {d_g / n_g:.4f}, share {n_g / N:.4f}, '
          f'product {n_g / N * d_g / n_g:.4f}')
assert [(int(g.sum()), int((g & D).sum())) for _, g in combos] == [(1356, 361), (1427, 254), (743, 71), (1581, 91)]
assert [round(int((g & D).sum()) / int(g.sum()), 4) for _, g in combos] == [0.2662, 0.1780, 0.0956, 0.0576]
assert [round(int(g.sum()) / N, 4) for _, g in combos] == [0.2655, 0.2794, 0.1455, 0.3096]
assert [round(int((g & D).sum()) / N, 4) for _, g in combos] == [0.0707, 0.0497, 0.0139, 0.0178]
assert dsum == nD == 777 and abs(tp_sum - nD / N) < 1e-12
chain = Fraction(nH, N) * Fraction(nHO, nH) * Fraction(nHOD, nHO)
assert chain == Fraction(nHOD, N) and round(float(chain), 4) == 0.0707
print(f'P1: chain rule ({nH}/{N})({nHO}/{nH})({nHOD}/{nHO}) = {float(chain):.4f}; P(O | H) = {nHO / nH:.4f}')
assert round(nHO / nH, 4) == 0.4872 and round(nH / N, 4) == 0.5449
assert round((nHOD / nHO) / (int((~H & ~O & D).sum()) / int((~H & ~O).sum())), 1) == 4.6

# Problem 2: Bayes, P(H | D) from P(H), P(D | H), P(D | not H)
pH, pDH, pDnH = nH / N, nHD / nH, (nD - nHD) / (N - nH)
num, den2 = pH * pDH, (1 - pH) * pDnH
print(f'P2: P(H) P(D|H) = {pH:.4f} x {pDH:.4f} = {num:.4f}; P(not H) P(D|not H) = {1 - pH:.4f} x {pDnH:.4f} = '
      f'{den2:.4f}; P(D) = {num + den2:.4f}; P(H | D) = {num / (num + den2):.4f}; count {nHD}/{nD} = {nHD / nD:.4f}')
assert (round(pH, 4), round(pDH, 4), round(pDnH, 4)) == (0.5449, 0.2210, 0.0697)
assert (round(num, 4), round(den2, 4), round(num + den2, 4)) == (0.1204, 0.0317, 0.1521)
assert round(num / (num + den2), 4) == round(nHD / nD, 4) == 0.7915
assert N - nH == 2324 and nD - nHD == 162
# the same terms to five decimals, as the page shows them
assert (round(num, 5), round(den2, 5), round(num + den2, 5)) == (0.12042, 0.03172, 0.15214)

# Problem 3: two draws without replacement
p_first = Fraction(nD, N)
p_second = Fraction(nD, N) * Fraction(nD - 1, N - 1) + Fraction(N - nD, N) * Fraction(nD, N - 1)
p_one = Fraction(nD, N) * Fraction(N - nD, N - 1) + Fraction(N - nD, N) * Fraction(nD, N - 1)
p_both = Fraction(nD, N) * Fraction(nD - 1, N - 1)
p_none = Fraction(N - nD, N) * Fraction(N - nD - 1, N - 1)
print(f'P3: P(second D) = {float(p_second):.4f} = P(first D) {float(p_first):.4f}; exactly one {float(p_one):.4f}; '
      f'both {float(p_both):.4f}; none {float(p_none):.4f}; P(D2 | D1) = {776 / 5106:.4f}')
assert p_second == p_first and p_one + p_both + p_none == 1
assert (round(float(p_one), 4), round(float(p_both), 4), round(float(p_none), 4)) == (0.2580, 0.0231, 0.7188)
assert (nD - 1, N - 1) == (776, 5106) and round((nD - 1) / (N - 1), 4) == 0.1520 and round(float(p_first), 4) == 0.1521
assert round(float(Fraction(nD, N) * Fraction(N - nD, N - 1)), 4) == 0.1290

# Problem 4: the adjustment the other way; an adjusted ratio is a weighted mean of the group ratios
print(f"P4: never smokers' age-specific probabilities with former smokers' ages: "
      f"{' + '.join(f'{f_:.4f} x {s_:.4f}' for f_, s_ in zip(f['dist'], nv['spec']))} = {swap2:.4f}; "
      f"ratio {f['crude']:.4f}/{swap2:.4f} = {f['crude'] / swap2:.3f}")
assert round(swap2, 4) == 0.1911 and round(f['crude'] / swap2, 3) == 1.200
assert round(swap / nv['crude'], 3) == 1.235 and round(swap, 4) == 0.1612
ratios = [f['spec'][k] / nv['spec'][k] for k in range(3)]
for wts in (f['dist'], nv['dist']):
    adj = sum(wts[k] * f['spec'][k] for k in range(3)) / sum(wts[k] * nv['spec'][k] for k in range(3))
    wmean = sum(wts[k] * nv['spec'][k] * ratios[k] for k in range(3)) / sum(wts[k] * nv['spec'][k] for k in range(3))
    assert abs(adj - wmean) < 1e-12 and min(ratios) <= adj <= max(ratios)
assert [round(r, 3) for r in ratios] == [1.596, 1.319, 1.167]
assert not (min(ratios) <= f['crude'] / nv['crude'] <= max(ratios))
w_f = [f['dist'][k] * nv['spec'][k] for k in range(3)]
print(f"P4: weights (former ages x never probabilities): {[round(x, 4) for x in w_f]}, "
      f"shares {[round(x / sum(w_f), 3) for x in w_f]}")
assert [round(x, 4) for x in w_f] == [0.0032, 0.0314, 0.1565]
assert [round(x / sum(w_f), 3) for x in w_f] == [0.017, 0.164, 0.819]
