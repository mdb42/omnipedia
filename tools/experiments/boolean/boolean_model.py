"""Worked examples for the boolean-model wiki article. Standard library only.

The incidence matrix is Figure 1.1 of Manning, Raghavan, and Schuetze (2008).
Run: python boolean_model.py
"""
from itertools import product

PLAYS = ['Antony and Cleopatra', 'Julius Caesar', 'The Tempest', 'Hamlet', 'Othello', 'Macbeth']
ROWS = {  # IIR Figure 1.1
    'Antony':    '110001',
    'Brutus':    '110100',
    'Caesar':    '110111',
    'Calpurnia': '010000',
    'Cleopatra': '100000',
    'mercy':     '101111',
    'worser':    '101110',
}
N = len(PLAYS)
FULL = (1 << N) - 1


def vec(term):
    return int(ROWS[term], 2)


def bits(v):
    return format(v, f'0{N}b')


def plays(v):
    return [PLAYS[i] for i, b in enumerate(bits(v)) if b == '1']


def show(label, v):
    print(f'  {label:32s} {bits(v)}')


print('== Columns: each play as a set of terms')
for i, p in enumerate(PLAYS):
    print(f'  {p:22s}', sorted(t for t, r in ROWS.items() if r[i] == '1'))

print('\n== Q1: Brutus AND Caesar AND NOT Calpurnia')
b, c, cal = vec('Brutus'), vec('Caesar'), vec('Calpurnia')
show('Brutus', b)
show('Caesar', c)
show('Calpurnia', cal)
show('NOT Calpurnia', FULL & ~cal)
show('Brutus AND Caesar', b & c)
q1 = b & c & (FULL & ~cal)
show('(Brutus AND Caesar) AND NOT Calp.', q1)
print('  ->', plays(q1))

print('\n== Q2: (Brutus OR Caesar) AND NOT Calpurnia (IIR section 1.3)')
show('Brutus OR Caesar', b | c)
q2 = (b | c) & (FULL & ~cal)
show('... AND NOT Calpurnia', q2)
print('  ->', plays(q2))

print('\n== Q3: (Brutus OR Caesar) AND NOT (Antony OR Cleopatra) (IIR Exercise 1.5)')
a, cl = vec('Antony'), vec('Cleopatra')
show('Brutus OR Caesar', b | c)
show('Antony OR Cleopatra', a | cl)
show('NOT (Antony OR Cleopatra)', FULL & ~(a | cl))
q3 = (b | c) & (FULL & ~(a | cl))
show('result', q3)
print('  ->', plays(q3))
# DNF of Q3: (B AND NOT A AND NOT Cl) OR (C AND NOT A AND NOT Cl)
d1 = b & ~a & ~cl & FULL
d2 = c & ~a & ~cl & FULL
show('B AND NOT A AND NOT Cl', d1)
show('C AND NOT A AND NOT Cl', d2)
show('DNF union', d1 | d2)
assert d1 | d2 == q3

print('\n== Regions of the Venn diagram for Brutus, Caesar, Calpurnia')
for sig in product([1, 0], repeat=3):
    members = [PLAYS[i] for i in range(N)
               if tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia')) == sig]
    sat = sig == (1, 1, 0)
    print(f'  B={sig[0]} C={sig[1]} Cal={sig[2]}  Q1={"T" if sat else "F"}  {members}')

print('\n== CNF to DNF blow-up: (a1 OR b1) AND ... AND (an OR bn)')
print('  n  CNF literals  DNF clauses  DNF literals')
for n in range(1, 7):
    print(f'  {n}  {2 * n:12d}  {2 ** n:11d}  {n * 2 ** n:12d}')

print('\n== Every Boolean query on 3 terms is a union of the 8 regions: 2^8 =', 2 ** 8, 'distinct queries')
