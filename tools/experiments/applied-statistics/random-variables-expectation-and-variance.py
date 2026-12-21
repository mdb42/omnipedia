"""Numbers for the worked problems of the MTH 645 article random-variables-expectation-and-variance.

The numbers of the article's body (the count K of an adult's three systolic readings of at least
130 mm Hg) are computed by binomial-distribution.py, Part 1. This script checks the "Worked
problems" section, with exact fractions throughout (no simulation, so no seeds):

Problem 1: the first two readings of the 4,730 NHANES 2017-2018 adults (descdata) with all three
  readings, as a 2 x 2 table of counts; S = number of the two that are >= 130: pmf, distribution
  function, mean and variance by the definition and by the computing formula; 2 - S.
Problem 2: the indicators Y1, Y2 of the two readings: linearity, Cov(Y1, Y2) > 0, and
  Var(Y1 + Y2) = Var(Y1) + Var(Y2) + 2 Cov(Y1, Y2) against Problem 1.
Problem 3: two of five patients (two with hypertension) drawn without replacement: joint pmf,
  Cov(X1, X2) = -3/50 < 0, Var(X1 + X2) = 9/25 and Var(X1 - X2) = 3/5, each also from its own pmf.
Problem 4: K by age group (18-39, 40-59, 60 and over): the law of total expectation, and the law
  of total variance with its within and between parts.
Problem 5: X uniform on {-1, 0, 1} and Y = X^2: covariance 0 without independence.

Every number typed in the section is recomputed here and asserted, and the script also reads the
article's Markdown and asserts that each checked value appears in the section as printed.

Run: python tools/experiments/applied-statistics/random-variables-expectation-and-variance.py
"""
import math
import os
import sys
from fractions import Fraction as Fr
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descdata  # noqa: E402

SLUG = 'random-variables-expectation-and-variance'
PAGE = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / f'{SLUG}.md'
text = PAGE.read_text(encoding='utf-8')
assert text.count('\n## Worked problems') == 1
section = text.split('\n## Worked problems', 1)[1].split('\n## ', 1)[0]
missing = []


def chk(value, shown):
    """Assert that value, rounded as the page rounds it, is the string shown, and that the page shows it."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = f'{float(value):,.{places}f}'
    assert got == shown, (got, shown)
    if shown not in section:
        missing.append(shown)


def frac(value, shown):
    """Assert that the exact fraction value is the one the page shows as a/b (or a whole number)."""
    a, _, b = shown.partition('/')
    assert value == Fr(int(a), int(b or 1)), (value, shown)


def tex(s):
    if s not in section:
        missing.append(s)


def E(pmf, g=lambda v: v):
    """Expected value of g(X) for a pmf given as {value: probability}."""
    return sum(g(v) * p for v, p in pmf.items())


def var(pmf):
    m = E(pmf)
    return E(pmf, lambda v: (v - m) ** 2)


print('=== NHANES adults with three systolic readings ===')
D = descdata.nhanes_describe()
T = D[['sbp1', 'sbp2', 'sbp3', 'age']].dropna(subset=['sbp1', 'sbp2', 'sbp3'])
Y = (T[['sbp1', 'sbp2', 'sbp3']].to_numpy() >= 130).astype(int)
age = T.age.to_numpy()
N = len(Y)
K = Y.sum(axis=1)
assert N == 4730 and np.bincount(K, minlength=4).tolist() == [2778, 269, 268, 1415]   # the body's table
EK = Fr(int(K.sum()), N)
VK = Fr(int((K ** 2).sum()), N) - EK ** 2
print(f'N = {N}; E[K] = {float(EK):.4f}; Var(K) = {float(VK):.4f}')
assert f'{float(EK):.4f}' == '1.0677' and f'{float(VK):.4f}' == '1.8360'              # the body's values

print('\n-- Worked problems')
# Problem 1: S = number of the first two readings >= 130.
n11 = int(((Y[:, 0] == 1) & (Y[:, 1] == 1)).sum())
n10 = int(((Y[:, 0] == 1) & (Y[:, 1] == 0)).sum())
n01 = int(((Y[:, 0] == 0) & (Y[:, 1] == 1)).sum())
n00 = int(((Y[:, 0] == 0) & (Y[:, 1] == 0)).sum())
print(f'P1: both {n11}; first only {n10}; second only {n01}; neither {n00}')
assert (n11, n10, n01, n00) == (1525, 172, 184, 2849) and n11 + n10 + n01 + n00 == N
assert (n11 + n10, n01 + n00, n11 + n01, n10 + n00) == (1697, 3033, 1709, 3021)     # the table's margins
for s in ('1,525', '172', '184', '2,849', '4,730', '356', '1,697', '3,033', '1,709', '3,021'):
    tex(s)
assert n10 + n01 == 356
pS = {0: Fr(n00, N), 1: Fr(n10 + n01, N), 2: Fr(n11, N)}
assert sum(pS.values()) == 1
F = {0: pS[0], 1: pS[0] + pS[1], 2: pS[0] + pS[1] + pS[2]}
print('P1: pmf ' + ', '.join(f'{float(v):.4f}' for v in pS.values())
      + '; F ' + ', '.join(f'{float(v):.4f}' for v in F.values()))
chk(pS[0], '0.6023'); chk(pS[1], '0.0753'); chk(pS[2], '0.3224')
chk(F[1], '0.6776'); chk(F[2], '1.0000')
assert F[2] == 1
chk(1 - F[0], '0.3977')                                     # P(S >= 1) = 1 - F(0)
assert 1 - F[0] == pS[1] + pS[2]
ES, ES2 = E(pS), E(pS, lambda v: v * v)
VS = ES2 - ES ** 2
assert ES == Fr(n10 + n01 + 2 * n11, N) == Fr(3406, N) and ES2 == Fr(n10 + n01 + 4 * n11, N) == Fr(6456, N)
tex('3{,}406'); tex('6{,}456')
assert VS == var(pS)                                        # computing formula = definition, exactly
dev = [(v - ES) ** 2 * p for v, p in pS.items()]
print(f'P1: E[S] = {float(ES):.4f}; E[S^2] = {float(ES2):.4f}; mu^2 = {float(ES ** 2):.4f}; Var = {float(VS):.4f}; '
      f'SD = {math.sqrt(VS):.4f}; definition terms ' + ', '.join(f'{float(v):.4f}' for v in dev)
      + '; squared distances ' + ', '.join(f'{float((v - ES) ** 2):.4f}' for v in pS))
chk(ES, '0.7201'); chk(ES2, '1.3649'); chk(ES ** 2, '0.5185'); chk(VS, '0.8464'); chk(math.sqrt(VS), '0.9200')
for v, shown in zip(pS, ('0.5185', '0.0784', '1.6382')):
    chk((v - ES) ** 2, shown)
for v, shown in zip(dev, ('0.3123', '0.0059', '0.5282')):
    chk(v, shown)
# 2 - S: the number of the two readings below 130.
pR = {2 - v: p for v, p in pS.items()}
assert E(pR) == 2 - ES and var(pR) == VS
print(f'P1: E[2 - S] = {float(E(pR)):.4f}; Var(2 - S) = {float(var(pR)):.4f}')
chk(E(pR), '1.2799')

# Problem 2: the two indicators.
p1, p2, p12 = Fr(n11 + n10, N), Fr(n11 + n01, N), Fr(n11, N)
assert (n11 + n10, n11 + n01) == (1697, 1709)
tex('1,697'); tex('1,709')
cov12 = p12 - p1 * p2
v1, v2 = p1 * (1 - p1), p2 * (1 - p2)
print(f'P2: p1 = {float(p1):.4f}; p2 = {float(p2):.4f}; E[Y1 Y2] = {float(p12):.4f}; p1 p2 = {float(p1 * p2):.4f}; '
      f'Cov = {float(cov12):.4f}; Var(Y1) = {float(v1):.4f}; Var(Y2) = {float(v2):.4f}; sum {float(v1 + v2):.4f}; '
      f'2 Cov = {float(2 * cov12):.4f}; ratio {float(VS / (v1 + v2)):.3f}; '
      f'correlation {float(cov12) / math.sqrt(v1 * v2):.3f}')
assert p1 + p2 == ES                                        # linearity, exactly
assert v1 + v2 + 2 * cov12 == VS                            # variance of a sum with its covariances, exactly
# covariance by the definition E[(Y1 - mu1)(Y2 - mu2)] over the four cells
joint = {(1, 1): Fr(n11, N), (1, 0): Fr(n10, N), (0, 1): Fr(n01, N), (0, 0): Fr(n00, N)}
assert sum((a - p1) * (b - p2) * p for (a, b), p in joint.items()) == cov12
chk(p1, '0.3588'); chk(p2, '0.3613'); chk(p12, '0.3224'); chk(p1 * p2, '0.1296'); chk(cov12, '0.1928')
chk(1 - p1, '0.6412'); chk(1 - p2, '0.6387')
chk(v1, '0.2301'); chk(v2, '0.2308'); chk(v1 + v2, '0.4608'); chk(2 * cov12, '0.3856')
chk(VS / (v1 + v2), '1.84')
# the two conditional shares behind the positive covariance
chk(Fr(n11, n11 + n10), '0.8986'); chk(Fr(n01, n01 + n00), '0.0607')
assert Fr(n11, n11 + n10) > Fr(n01, n01 + n00)
assert cov12 > 0

# Problem 3: two of five patients, two of them with hypertension, without replacement.
people = [1, 1, 0, 0, 0]
pairs = [(people[i], people[j]) for i in range(5) for j in range(5) if i != j]      # 20 ordered pairs
J = {}
for pr_ in pairs:
    J[pr_] = J.get(pr_, 0) + Fr(1, len(pairs))
frac(J[(1, 1)], '1/10'); frac(J[(1, 0)], '3/10'); frac(J[(0, 1)], '3/10'); frac(J[(0, 0)], '3/10')
assert J[(1, 1)] == Fr(2, 5) * Fr(1, 4) and J[(1, 0)] == Fr(2, 5) * Fr(3, 4)        # multiplication rule
assert J[(0, 1)] == Fr(3, 5) * Fr(2, 4) and J[(0, 0)] == Fr(3, 5) * Fr(2, 4)
m1 = sum(a * p for (a, b), p in J.items())
m2 = sum(b * p for (a, b), p in J.items())
e12 = sum(a * b * p for (a, b), p in J.items())
c3 = e12 - m1 * m2
vx = m1 * (1 - m1)
frac(m1, '2/5'); frac(m2, '2/5'); frac(vx, '6/25'); frac(e12, '1/10'); frac(m1 * m2, '4/25'); frac(c3, '-3/50')
assert J[(1, 1)] != m1 * m2                                                         # dependent
pT, pD = {}, {}
for (a, b), p in J.items():
    pT[a + b] = pT.get(a + b, 0) + p
    pD[a - b] = pD.get(a - b, 0) + p
frac(pT[0], '3/10'); frac(pT[1], '3/5'); frac(pT[2], '1/10')
frac(E(pT), '4/5'); frac(E(pT, lambda v: v * v), '1/1'); frac(var(pT), '9/25')
assert var(pT) == vx + vx + 2 * c3 and vx + vx == Fr(12, 25) and 2 * c3 == Fr(-3, 25)
frac(pD[-1], '3/10'); frac(pD[0], '2/5'); frac(pD[1], '3/10')
frac(E(pD), '0/1'); frac(var(pD), '3/5')
assert var(pD) == vx + vx - 2 * c3 and vx + vx - 2 * c3 == Fr(15, 25)
frac(Fr(2, 5) ** 2, '4/25'); frac(Fr(4, 5) ** 2, '16/25')
print(f'P3: joint {dict((k, str(v)) for k, v in J.items())}; Cov = {c3}; Var(X1 + X2) = {var(pT)}; Var(X1 - X2) = {var(pD)}')
for s in (r'-\frac{3}{50}', r'\frac{9}{25}', r'\frac{3}{5}', r'\frac{12}{25}', r'\frac{6}{25}', r'\frac{1}{10}',
          r'\frac{3}{10}', r'\frac{4}{25}', r'\frac{16}{25}', r'\frac{4}{5}', r'\frac{2}{5}', r'\frac{15}{25}',
          r'\frac{3}{25}'):
    tex(s)

# Problem 4: K by age group.
grp = np.select([age < 40, age < 60], [0, 1], 2)
shown_counts = [[1366, 65, 46, 134], [817, 80, 100, 415], [595, 124, 122, 866]]
shown_n = ['1,611', '1,412', '1,707']
shown_w = ['0.3406', '0.2985', '0.3609']
shown_m = ['0.3470', '1.0800', '1.7376']
shown_v = ['0.7828', '1.8187', '1.9053']
w, cm, cv = [], [], []
for j in range(3):
    c = np.bincount(K[grp == j], minlength=4).tolist()
    assert c == shown_counts[j], c
    nj = sum(c)
    pj = {k: Fr(c[k], nj) for k in range(4)}
    w.append(Fr(nj, N)); cm.append(E(pj)); cv.append(var(pj))
    assert var(pj) == E(pj, lambda v: v * v) - E(pj) ** 2
    print(f'P4: group {j}: counts {c}; n = {nj}; P(G) = {float(w[j]):.4f}; E[K|G] = {float(cm[j]):.4f}; '
          f'Var(K|G) = {float(cv[j]):.4f}')
    chk(nj, shown_n[j]); chk(w[j], shown_w[j]); chk(cm[j], shown_m[j]); chk(cv[j], shown_v[j])
    for k in c:
        tex(f'{k:,}')
assert sum(w) == 1
# the arithmetic of the conditional means and variances, as the solution's table writes it
shown_num = [('559', '1,455'), ('1,525', '4,215'), ('2,966', '8,406')]
shown_e2 = [('0.9032', '0.1204'), ('2.9851', '1.1665'), ('4.9244', '3.0191')]
for j in range(3):
    c = shown_counts[j]
    s1, s2 = c[1] + 2 * c[2] + 3 * c[3], c[1] + 4 * c[2] + 9 * c[3]
    assert (f'{s1:,}', f'{s2:,}') == shown_num[j], (s1, s2)
    assert cm[j] == Fr(s1, sum(c)) and cv[j] == Fr(s2, sum(c)) - cm[j] ** 2
    print(f'P4: group {j}: sum k N = {s1}; sum k^2 N = {s2}; E[K^2|G] = {s2 / sum(c):.4f}; '
          f'(E[K|G])^2 = {float(cm[j] ** 2):.4f}')
    chk(Fr(s2, sum(c)), shown_e2[j][0]); chk(cm[j] ** 2, shown_e2[j][1])
    tex(shown_num[j][0]); tex(shown_num[j][1])
tot_e = sum(wj * mj for wj, mj in zip(w, cm))
within = sum(wj * vj for wj, vj in zip(w, cv))
between = sum(wj * (mj - tot_e) ** 2 for wj, mj in zip(w, cm))
between2 = sum(wj * mj ** 2 for wj, mj in zip(w, cm)) - tot_e ** 2
assert tot_e == EK                                          # law of total expectation, exactly
assert within + between == VK and between == between2      # law of total variance, exactly
te = [wj * mj for wj, mj in zip(w, cm)]
tw = [wj * vj for wj, vj in zip(w, cv)]
tb = [wj * (mj - tot_e) ** 2 for wj, mj in zip(w, cm)]
print('P4: terms of E[E[K|G]] ' + ', '.join(f'{float(v):.4f}' for v in te) + f'; sum {float(tot_e):.4f}')
print('P4: terms of the within part ' + ', '.join(f'{float(v):.4f}' for v in tw) + f'; sum {float(within):.4f}')
print('P4: deviations ' + ', '.join(f'{float(mj - tot_e):.4f}' for mj in cm)
      + '; terms of the between part ' + ', '.join(f'{float(v):.4f}' for v in tb) + f'; sum {float(between):.4f}')
print(f'P4: between share of the variance {float(between / VK):.3f}; SD within {math.sqrt(within):.4f}')
for v, shown in zip(te, ('0.1182', '0.3224', '0.6271')):
    chk(v, shown)
for v, shown in zip(tw, ('0.2666', '0.5429', '0.6876')):
    chk(v, shown)
for mj, shown in zip(cm, ('-0.7207', '0.0124', '0.6699')):
    chk(mj - tot_e, shown)
print('P4: squared deviations ' + ', '.join(f'{float((mj - tot_e) ** 2):.4f}' for mj in cm))
for mj, shown in zip(cm, ('0.5194', '0.000153', '0.4488')):
    chk((mj - tot_e) ** 2, shown)
chk(tb[1], '0.00005')
for v, shown in zip(tb, ('0.1769', '0.0000', '0.1620')):
    chk(v, shown)
chk(tot_e, '1.0677'); chk(within, '1.4971'); chk(between, '0.3389'); chk(within + between, '1.8360')
chk(100 * between / VK, '18.5')

# Problem 5: zero covariance without independence.
pX = {-1: Fr(1, 3), 0: Fr(1, 3), 1: Fr(1, 3)}
JXY = {(x, x * x): p for x, p in pX.items()}
pY = {}
for (x, y), p in JXY.items():
    pY[y] = pY.get(y, 0) + p
exy = sum(x * y * p for (x, y), p in JXY.items())
frac(E(pX), '0/1'); frac(E(pY), '2/3'); frac(exy, '0/1'); frac(exy - E(pX) * E(pY), '0/1')
frac(pY[0], '1/3'); frac(pY[1], '2/3')
frac(JXY.get((0, 0), 0), '1/3'); frac(pX[0] * pY[0], '1/9')
assert JXY.get((0, 0), 0) != pX[0] * pY[0]                  # not independent
assert any(JXY.get((x, y), 0) != pX[x] * pY[y] for x, y in product(pX, pY))
frac(var(pX), '2/3'); frac(var(pY), '2/9')
pW = {}
for (x, y), p in JXY.items():
    pW[x + y] = pW.get(x + y, 0) + p
frac(pW[0], '2/3'); frac(pW[2], '1/3'); frac(E(pW), '2/3'); frac(E(pW, lambda v: v * v), '4/3'); frac(var(pW), '8/9')
assert var(pW) == var(pX) + var(pY)                         # variances still add: only Cov = 0 is needed
print(f'P5: Cov(X, Y) = {exy - E(pX) * E(pY)}; P(X=0, Y=0) = {JXY[(0, 0)]} against {pX[0] * pY[0]}; '
      f'Var(X) = {var(pX)}; Var(Y) = {var(pY)}; Var(X + Y) = {var(pW)}')
for s in (r'\frac{1}{9}', r'\frac{2}{9}', r'\frac{8}{9}', r'\frac{2}{3}', r'\frac{1}{3}', r'\frac{4}{3}', r'\frac{4}{9}'):
    tex(s)

# The closing section repeats five of these values.
closing = text.split('\n## What we have learned', 1)[1].split('\n## ', 1)[0]
for s in ('0.1928', r'-\frac{3}{50}', '1.8360', '1.4971', '0.3389'):
    assert s in closing, s
# The frontmatter summary repeats one of them.
assert '0.1928' in text.split('\n---', 1)[0]

assert not missing, f'values checked here but not found in the Worked problems section: {missing}'
print('worked problems checks passed')
